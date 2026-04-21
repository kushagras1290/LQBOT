"""Flask Blueprint routes for the Exotel call-verification subsystem.

Registered with url_prefix="/exotel" so all paths are /exotel/<path>.
Exotel IVR webhooks call back to:
  {EXOTEL_BASE_WEBHOOK_URL}/exotel/<ivr-path>/<session_id>[/<field_index>]

Security:
  - session_id validated as 32-char hex before any store lookup.
  - field_index bounds-checked to prevent integer overflow.
  - All customer data in ExoML is XML-escaped in call_flow.py.
  - WAP_bot completion callbacks run in daemon threads (non-blocking).
"""
from __future__ import annotations

import datetime
import json
import logging
import re
import threading
import uuid
from typing import Any

import requests
from flask import Blueprint, Response, jsonify, request

from .call_flow import (
    build_completion_exoml,
    build_confirmed_exoml,
    build_error_exoml,
    build_field_confirm_exoml,
    build_intro_exoml,
    build_intro_retry_exoml,
    build_manual_review_exoml,
    build_record_correction_exoml,
    build_redirect_exoml,
)
from .exceptions import ExotelApiError, LeadValidationError, SessionNotFoundError
from .models import CallSession, CallStatus, FieldCorrection, LeadData, VerificationOutcome
from .lead_verifier import build_verification_result
from .transcriber import transcribe_recording
from .state import get_client, get_completion_callback, get_settings, get_store

log = logging.getLogger(__name__)

bp = Blueprint("exotel", __name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_EXOML_MIME = "text/xml; charset=utf-8"
_SESSION_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_MAX_FIELD_INDEX = 20

_EXOTEL_STATUS_MAP: dict[str, CallStatus] = {
    "completed":   CallStatus.COMPLETED,
    "in-progress": CallStatus.IN_PROGRESS,
    "ringing":     CallStatus.RINGING,
    "no-answer":   CallStatus.NO_ANSWER,
    "busy":        CallStatus.BUSY,
    "failed":      CallStatus.FAILED,
}

_TERMINAL_FAILURE_STATUSES: frozenset[CallStatus] = frozenset(
    {CallStatus.NO_ANSWER, CallStatus.BUSY, CallStatus.FAILED}
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _exoml_response(xml: str, status: int = 200) -> Response:
    return Response(xml, status=status, mimetype=_EXOML_MIME)


def _safe_exoml(handler_fn) -> Response:
    try:
        return handler_fn()
    except Exception:
        log.exception("Unhandled exception in ExoML webhook handler")
        return _exoml_response(build_error_exoml())


def _get_param(key: str) -> str:
    return (request.form.get(key) or request.args.get(key) or "").strip()


def _webhook_url(path: str) -> str:
    """Build a public Exotel callback URL.  path must start with '/'."""
    return f"{get_settings().base_webhook_url}/exotel{path}"


def _validate_session_id(session_id: str) -> bool:
    return bool(_SESSION_ID_RE.match(session_id))


def _validate_field_index(field_index: int) -> bool:
    return 0 <= field_index <= _MAX_FIELD_INDEX


def _lead_from_json(body: dict) -> LeadData:
    required = ["phone", "customer_name"]
    missing = [k for k in required if not str(body.get(k, "")).strip()]
    if missing:
        raise LeadValidationError(missing)

    def _s(*keys: str) -> str:
        for key in keys:
            val = body.get(key, "")
            if isinstance(val, str) and val.strip():
                return val.strip()
            if isinstance(val, (int, float)) and val:
                return str(val)
        return ""

    return LeadData(
        phone=_s("phone"),
        customer_name=_s("customer_name", "Customer Name", "name"),
        gemstone=_s("gemstone", "Gemstone"),
        carat_weight=_s("carat_weight", "Carat Weight", "carat"),
        budget=_s("budget", "Budget"),
        purpose=_s("purpose", "Purpose"),
        jewelry_type=_s("jewelry_type", "Jewelry Type"),
        metal_preference=_s("metal_preference", "Metal Preference"),
        gold_purity=_s("gold_purity", "Gold Purity"),
        gemstone_budget=_s("gemstone_budget", "Gemstone Budget"),
        jewellery_budget=_s("jewellery_budget", "Jewellery Budget"),
        qualification_decision=_s("qualification_decision", "Qualification Decision"),
        team_assignment=_s("team_assignment", "Team Assignment"),
        country=_s("country", "Country"),
        lead_type=_s("lead_type", "Lead Type"),
        ticket_id=_s("ticket_id", "Unique Ticket ID", "Ticket ID"),
    )


def _notify_completion_async(result_dict: dict) -> None:
    """Deliver completion result via direct callback or HTTP, in a daemon thread."""
    callback = get_completion_callback()
    settings = get_settings()

    def _deliver() -> None:
        # Direct in-process call (preferred — no HTTP round-trip).
        if callback is not None:
            try:
                callback(result_dict)
                return
            except Exception:
                log.exception(
                    "Completion callback raised unexpectedly",
                    extra={"session_id": result_dict.get("session_id")},
                )
                # Fall through to HTTP fallback.

        # HTTP fallback for standalone or cross-process deployments.
        if not settings.wapbot_webhook_url:
            return
        try:
            resp = requests.post(
                settings.wapbot_webhook_url,
                json=result_dict,
                timeout=settings.http_request_timeout,
            )
            if not resp.ok:
                log.warning(
                    "WAP_bot webhook returned non-OK",
                    extra={"status": resp.status_code, "body": resp.text[:200]},
                )
            else:
                log.info(
                    "WAP_bot notified via HTTP",
                    extra={"session_id": result_dict.get("session_id")},
                )
        except requests.exceptions.Timeout:
            log.error(
                "WAP_bot HTTP notification timed out",
                extra={"session_id": result_dict.get("session_id")},
            )
        except requests.exceptions.RequestException:
            log.exception(
                "WAP_bot HTTP notification failed",
                extra={"session_id": result_dict.get("session_id")},
            )

    threading.Thread(target=_deliver, daemon=True, name="exotel-notify").start()


def _finalize_session(session: CallSession, call_duration_seconds: int = 0) -> None:
    result = build_verification_result(session, call_duration_seconds)
    get_store().complete(session, result)
    _notify_completion_async(result.to_dict())


def _advance_to_next_field_or_complete(session_id: str, session: CallSession) -> Response:
    if session.is_all_fields_reviewed():
        return _exoml_response(
            build_redirect_exoml(_webhook_url(f"/complete/{session_id}"))
        )
    next_url = _webhook_url(f"/field/{session_id}/{session.current_field_index}")
    return _exoml_response(build_redirect_exoml(next_url))


# ---------------------------------------------------------------------------
# Public trigger function (called directly from WAP_bot when merged)
# ---------------------------------------------------------------------------

def trigger_call_impl(body: dict) -> tuple[dict, int]:
    """Core trigger-call logic, callable directly without HTTP."""
    store  = get_store()
    client = get_client()
    cfg    = get_settings()

    try:
        lead = _lead_from_json(body)
    except LeadValidationError as exc:
        log.warning("Lead validation failed", extra={"missing_fields": exc.missing_fields})
        return {"error": str(exc), "missing_fields": exc.missing_fields}, 400

    session_id = uuid.uuid4().hex
    session = CallSession(
        session_id=session_id,
        lead=lead,
        status=CallStatus.INITIATED,
        started_at=datetime.datetime.now(tz=datetime.timezone.utc),
    )
    store.put(session)

    intro_url  = _webhook_url(f"/intro/{session_id}")
    status_url = _webhook_url(f"/status/{session_id}")

    try:
        call_obj = client.initiate_call(
            to_number=lead.phone,
            webhook_url=intro_url,
            status_callback_url=status_url,
            call_time_limit=cfg.call_time_limit_seconds,
            call_timeout=cfg.call_timeout_seconds,
        )
    except ExotelApiError as exc:
        log.error(
            "Exotel call initiation failed",
            extra={
                "session_id": session_id,
                "error":      str(exc),
                "phone":      f"****{lead.phone[-4:]}",
            },
        )
        with store.mutate(session_id) as sess:
            sess.status = CallStatus.FAILED
        return {"error": str(exc)}, 502

    with store.mutate(session_id) as sess:
        sess.exotel_call_sid = call_obj.get("Sid", "")
        sess.status = CallStatus.RINGING

    log.info(
        "Call session created and triggered",
        extra={
            "session_id":      session_id,
            "exotel_call_sid": call_obj.get("Sid", ""),
            "phone":           f"****{lead.phone[-4:]}",
        },
    )
    return {
        "session_id":      session_id,
        "exotel_call_sid": call_obj.get("Sid", ""),
        "status":          CallStatus.RINGING.value,
    }, 202


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------

@bp.route("/health", methods=["GET"])
def health_check() -> Response:
    store = get_store()
    return jsonify({
        "status":          "ok",
        "service":         "exotel-call-bot",
        "active_sessions": store.active_count(),
    })


@bp.route("/trigger-call", methods=["POST"])
def trigger_call() -> Response:
    body = request.get_json(silent=True) or {}
    result, status_code = trigger_call_impl(body)
    return jsonify(result), status_code


@bp.route("/call-status/<session_id>", methods=["GET"])
def get_call_status(session_id: str) -> Response:
    if not _validate_session_id(session_id):
        return jsonify({"error": "Invalid session_id format"}), 400

    store = get_store()
    session = store.get(session_id)
    if session is None:
        return jsonify({"error": "Session not found"}), 404

    return jsonify({
        "session_id":          session_id,
        "exotel_call_sid":     session.exotel_call_sid,
        "status":              session.status.value,
        "current_field_index": session.current_field_index,
        "confirmed_fields":    session.confirmed_fields,
        "corrections_count":   len(session.corrections),
        "elapsed_seconds": int(
            (
                datetime.datetime.now(tz=datetime.timezone.utc) - session.started_at
            ).total_seconds()
        ),
    })


@bp.route("/active-sessions", methods=["GET"])
def active_sessions() -> Response:
    return jsonify(get_store().get_active_sessions())


@bp.route("/sessions", methods=["GET"])
def recent_sessions() -> Response:
    try:
        limit = min(int(request.args.get("limit", 20)), 100)
    except (TypeError, ValueError):
        limit = 20
    return jsonify(get_store().get_recent_results(limit))


@bp.route("/stats", methods=["GET"])
def stats_today() -> Response:
    return jsonify(get_store().get_stats_today())


# ---------------------------------------------------------------------------
# Exotel IVR Webhook Routes  (/exotel/<route>/<session_id>[/<field_index>])
# ---------------------------------------------------------------------------

@bp.route("/intro/<session_id>", methods=["GET", "POST"])
def exotel_intro(session_id: str) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id):
            return _exoml_response(build_error_exoml())
        store = get_store()
        session = store.get(session_id)
        if session is None:
            log.warning("Intro called for unknown session", extra={"session_id": session_id})
            return _exoml_response(build_manual_review_exoml())

        exotel_sid = _get_param("CallSid")
        with store.mutate(session_id) as sess:
            if exotel_sid and not sess.exotel_call_sid:
                sess.exotel_call_sid = exotel_sid
            sess.status = CallStatus.IN_PROGRESS

        gather_url = _webhook_url(f"/gather-main/{session_id}")
        retry_url  = _webhook_url(f"/intro-retry/{session_id}")
        return _exoml_response(build_intro_exoml(session.lead, gather_url, retry_url))

    return _safe_exoml(_handler)


@bp.route("/intro-retry/<session_id>", methods=["GET", "POST"])
def exotel_intro_retry(session_id: str) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id):
            return _exoml_response(build_error_exoml())
        store = get_store()
        cfg   = get_settings()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        with store.mutate(session_id) as sess:
            sess.retry_count += 1
            retry_count = sess.retry_count

        if retry_count > cfg.max_intro_retries:
            log.info(
                "Max intro retries exceeded",
                extra={"session_id": session_id, "retry_count": retry_count},
            )
            session = store.get(session_id)
            if session is not None:
                with store.mutate(session_id) as sess:
                    sess.status = CallStatus.COMPLETED
                session = store.get(session_id)
                _finalize_session(session)
            return _exoml_response(build_manual_review_exoml())

        gather_url = _webhook_url(f"/gather-main/{session_id}")
        return _exoml_response(build_intro_retry_exoml(gather_url))

    return _safe_exoml(_handler)


@bp.route("/gather-main/<session_id>", methods=["GET", "POST"])
def exotel_gather_main(session_id: str) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        digits = _get_param("Digits")

        if digits == "1":
            verifiable = session.lead.verifiable_fields()
            confirmed  = [name for name, _ in verifiable]
            with store.mutate(session_id) as sess:
                sess.confirmed_fields = confirmed
                sess.status = CallStatus.COMPLETED
            session = store.get(session_id)
            _finalize_session(session)
            log.info("Customer confirmed all details", extra={"session_id": session_id})
            return _exoml_response(build_confirmed_exoml(session.lead.customer_name))

        if digits == "2":
            verifiable = session.lead.verifiable_fields()
            if not verifiable:
                with store.mutate(session_id) as sess:
                    sess.status = CallStatus.COMPLETED
                session = store.get(session_id)
                _finalize_session(session)
                return _exoml_response(build_confirmed_exoml(session.lead.customer_name))
            with store.mutate(session_id) as sess:
                sess.current_field_index = 0
            first_field_url = _webhook_url(f"/field/{session_id}/0")
            log.info(
                "Starting field-by-field verification",
                extra={"session_id": session_id, "field_count": len(verifiable)},
            )
            return _exoml_response(build_redirect_exoml(first_field_url))

        retry_url = _webhook_url(f"/intro-retry/{session_id}")
        return _exoml_response(build_redirect_exoml(retry_url))

    return _safe_exoml(_handler)


@bp.route("/field/<session_id>/<int:field_index>", methods=["GET", "POST"])
def exotel_field_confirm(session_id: str, field_index: int) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id) or not _validate_field_index(field_index):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        fields = session.lead.verifiable_fields()
        if field_index >= len(fields):
            return _exoml_response(
                build_redirect_exoml(_webhook_url(f"/complete/{session_id}"))
            )

        field_name, field_value = fields[field_index]
        result_url  = _webhook_url(f"/field-result/{session_id}/{field_index}")
        timeout_url = _webhook_url(f"/field-timeout/{session_id}/{field_index}")
        return _exoml_response(
            build_field_confirm_exoml(field_name, field_value, result_url, timeout_url)
        )

    return _safe_exoml(_handler)


@bp.route("/field-result/<session_id>/<int:field_index>", methods=["GET", "POST"])
def exotel_field_result(session_id: str, field_index: int) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id) or not _validate_field_index(field_index):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        fields = session.lead.verifiable_fields()
        if field_index >= len(fields):
            return _exoml_response(
                build_redirect_exoml(_webhook_url(f"/complete/{session_id}"))
            )

        field_name, _ = fields[field_index]
        digits = _get_param("Digits")

        if digits == "2":
            record_url = _webhook_url(f"/record/{session_id}/{field_index}")
            return _exoml_response(build_redirect_exoml(record_url))

        # "1" or no input — treat as confirmed and advance.
        with store.mutate(session_id) as sess:
            sess.confirmed_fields.append(field_name)
            sess.current_field_index = field_index + 1
        session = store.get(session_id)
        return _advance_to_next_field_or_complete(session_id, session)

    return _safe_exoml(_handler)


@bp.route("/field-timeout/<session_id>/<int:field_index>", methods=["GET", "POST"])
def exotel_field_timeout(session_id: str, field_index: int) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id) or not _validate_field_index(field_index):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        fields = session.lead.verifiable_fields()
        with store.mutate(session_id) as sess:
            if field_index < len(fields):
                field_name, _ = fields[field_index]
                sess.confirmed_fields.append(field_name)
            sess.current_field_index = field_index + 1
        session = store.get(session_id)
        return _advance_to_next_field_or_complete(session_id, session)

    return _safe_exoml(_handler)


@bp.route("/record/<session_id>/<int:field_index>", methods=["GET", "POST"])
def exotel_record_correction(session_id: str, field_index: int) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id) or not _validate_field_index(field_index):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        fields = session.lead.verifiable_fields()
        if field_index >= len(fields):
            return _exoml_response(
                build_redirect_exoml(_webhook_url(f"/complete/{session_id}"))
            )

        field_name, _ = fields[field_index]
        recording_done_url = _webhook_url(f"/recording-done/{session_id}/{field_index}")
        return _exoml_response(
            build_record_correction_exoml(field_name, recording_done_url)
        )

    return _safe_exoml(_handler)


@bp.route("/recording-done/<session_id>/<int:field_index>", methods=["GET", "POST"])
def exotel_recording_done(session_id: str, field_index: int) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id) or not _validate_field_index(field_index):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        cfg     = get_settings()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        recording_url = _get_param("RecordingUrl")
        fields        = session.lead.verifiable_fields()

        transcribed_text = ""
        if recording_url:
            transcribed_text = transcribe_recording(
                recording_url=recording_url,
                openai_api_key=cfg.openai_api_key,
                exotel_cfg=cfg.exotel,
                download_timeout=cfg.whisper_download_timeout,
                whisper_timeout=cfg.whisper_api_timeout,
            )

        with store.mutate(session_id) as sess:
            if field_index < len(fields):
                field_name, field_value = fields[field_index]
                sess.corrections.append(
                    FieldCorrection(
                        field_name=field_name,
                        original_value=field_value,
                        recording_url=recording_url,
                        customer_stated_value=transcribed_text,
                    )
                )
            sess.current_field_index = field_index + 1

        log.info(
            "Field correction recorded",
            extra={
                "session_id":  session_id,
                "field_index": field_index,
                "has_recording": bool(recording_url),
                "transcribed":   bool(transcribed_text),
            },
        )
        session = store.get(session_id)
        return _advance_to_next_field_or_complete(session_id, session)

    return _safe_exoml(_handler)


@bp.route("/complete/<session_id>", methods=["GET", "POST"])
def exotel_complete(session_id: str) -> Response:
    def _handler() -> Response:
        if not _validate_session_id(session_id):
            return _exoml_response(build_error_exoml())
        store   = get_store()
        session = store.get(session_id)
        if session is None:
            return _exoml_response(build_manual_review_exoml())

        has_corrections = bool(session.corrections)
        customer_name   = session.lead.customer_name

        with store.mutate(session_id) as sess:
            sess.status   = CallStatus.COMPLETED
            sess.ended_at = datetime.datetime.now(tz=datetime.timezone.utc)

        session = store.get(session_id)
        _finalize_session(session)

        log.info(
            "Call verification complete",
            extra={"session_id": session_id, "has_corrections": has_corrections},
        )
        return _exoml_response(build_completion_exoml(has_corrections, customer_name))

    return _safe_exoml(_handler)


@bp.route("/status/<session_id>", methods=["GET", "POST"])
def exotel_status_callback(session_id: str) -> Response:
    if not _validate_session_id(session_id):
        return Response("", status=400)

    call_status_raw   = (_get_param("CallStatus") or _get_param("Status")).lower()
    call_duration_raw = _get_param("CallDuration") or _get_param("Duration") or "0"
    exotel_sid        = _get_param("CallSid")

    log.info(
        "Exotel status callback",
        extra={
            "session_id":   session_id,
            "call_status":  call_status_raw,
            "call_duration": call_duration_raw,
            "exotel_sid":   exotel_sid,
        },
    )

    store   = get_store()
    session = store.get(session_id)
    if session is None:
        return Response("", status=204)

    mapped_status = _EXOTEL_STATUS_MAP.get(call_status_raw, CallStatus.FAILED)

    if mapped_status == CallStatus.COMPLETED and session.status == CallStatus.COMPLETED:
        return Response("", status=204)

    should_finalize = mapped_status in _TERMINAL_FAILURE_STATUSES or (
        mapped_status == CallStatus.COMPLETED
        and session.status != CallStatus.COMPLETED
    )

    if not should_finalize:
        with store.mutate(session_id) as sess:
            if exotel_sid and not sess.exotel_call_sid:
                sess.exotel_call_sid = exotel_sid
            sess.status = mapped_status
        return Response("", status=204)

    duration = int(call_duration_raw) if call_duration_raw.isdigit() else 0
    with store.mutate(session_id) as sess:
        sess.status   = mapped_status
        sess.ended_at = datetime.datetime.now(tz=datetime.timezone.utc)
        if exotel_sid and not sess.exotel_call_sid:
            sess.exotel_call_sid = exotel_sid

    session = store.get(session_id)
    if session is not None:
        _finalize_session(session, duration)

    return Response("", status=204)
