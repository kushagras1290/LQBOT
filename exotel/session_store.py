"""Thread-safe in-memory session store with JSONL persistence.

Active sessions live in a dict guarded by an RLock.  Completed sessions
are evicted and appended to JSONL logs.  A TTL cleanup runs periodically
to evict sessions that never received a terminal status callback.
"""
from __future__ import annotations

import datetime
import json
import logging
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from .exceptions import SessionNotFoundError
from .models import CallSession, CallStatus, VerificationResult

log = logging.getLogger(__name__)

_SESSION_TTL_SECONDS: int   = 7200   # Evict sessions older than 2 h
_CLEANUP_INTERVAL_SECONDS: int = 600 # Check every 10 min


class SessionStore:
    """Thread-safe store for active call sessions with JSONL persistence."""

    def __init__(self, logs_dir: Path) -> None:
        self._sessions: dict[str, CallSession] = {}
        self._lock = threading.RLock()
        self._completed_log = logs_dir / "call_sessions.jsonl"
        self._results_log   = logs_dir / "verification_results.jsonl"
        self._last_cleanup_ts: float = time.monotonic()

    # ------------------------------------------------------------------
    # Active-session CRUD
    # ------------------------------------------------------------------

    def put(self, session: CallSession) -> None:
        with self._lock:
            self._sessions[session.session_id] = session
            self._cleanup_if_due()

    def get(self, session_id: str) -> Optional[CallSession]:
        with self._lock:
            return self._sessions.get(session_id)

    def require(self, session_id: str) -> CallSession:
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session

    @contextmanager
    def mutate(self, session_id: str) -> Generator[CallSession, None, None]:
        """Yield the session under the RLock for atomic mutation."""
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise SessionNotFoundError(session_id)
            yield session

    def complete(self, session: CallSession, result: VerificationResult) -> None:
        """Remove from active store and persist both objects to JSONL."""
        with self._lock:
            self._sessions.pop(session.session_id, None)
        self._persist_session(session)
        self._persist_result(result)

    def active_count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def get_active_sessions(self) -> list[dict]:
        """Return all active sessions as serialisable dicts (newest first)."""
        now = datetime.datetime.now(tz=datetime.timezone.utc)
        with self._lock:
            result: list[dict] = []
            for sess in self._sessions.values():
                elapsed = int((now - sess.started_at).total_seconds())
                result.append({
                    "session_id":         sess.session_id,
                    "exotel_call_sid":    sess.exotel_call_sid,
                    "lead_phone":         f"****{sess.lead.phone[-4:]}",
                    "customer_name":      sess.lead.customer_name,
                    "gemstone":           sess.lead.gemstone,
                    "status":             sess.status.value,
                    "current_field_index": sess.current_field_index,
                    "confirmed_fields":   sess.confirmed_fields,
                    "corrections_count":  len(sess.corrections),
                    "elapsed_seconds":    elapsed,
                    "started_at":         sess.started_at.isoformat(),
                    "fields_total":       len(sess.lead.verifiable_fields()),
                    "current_field_name": (
                        sess.lead.verifiable_fields()[sess.current_field_index][0]
                        if sess.current_field_index < len(sess.lead.verifiable_fields())
                        else None
                    ),
                })
            result.sort(key=lambda s: s["started_at"], reverse=True)
            return result

    # ------------------------------------------------------------------
    # Historical data (reads from JSONL logs)
    # ------------------------------------------------------------------

    def get_recent_results(self, limit: int = 20) -> list[dict]:
        """Return the last `limit` verification results, most recent first."""
        try:
            with self._results_log.open("r", encoding="utf-8") as fh:
                lines = fh.readlines()
        except FileNotFoundError:
            return []
        except OSError:
            log.warning("Failed to read verification_results.jsonl")
            return []

        results: list[dict] = []
        for raw_line in reversed(lines):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                results.append(json.loads(stripped))
            except json.JSONDecodeError:
                continue
            if len(results) >= limit:
                break
        return results

    def get_stats_today(self) -> dict:
        """Aggregate today's outcome counts and avg call duration."""
        today = datetime.date.today().isoformat()
        counts: dict[str, int] = {
            "confirmed":        0,
            "changes_reported": 0,
            "call_failed":      0,
            "manual_review":    0,
        }
        total_duration = 0
        n_with_duration = 0

        try:
            with self._results_log.open("r", encoding="utf-8") as fh:
                for raw_line in fh:
                    stripped = raw_line.strip()
                    if not stripped:
                        continue
                    try:
                        record = json.loads(stripped)
                    except json.JSONDecodeError:
                        continue
                    if not record.get("completed_at", "").startswith(today):
                        continue
                    outcome = record.get("outcome", "")
                    if outcome in counts:
                        counts[outcome] += 1
                    dur = record.get("call_duration_seconds", 0)
                    if isinstance(dur, int) and dur > 0:
                        total_duration += dur
                        n_with_duration += 1
        except FileNotFoundError:
            pass
        except OSError:
            log.warning("Failed to read results JSONL for stats")

        total = sum(counts.values())
        avg_duration = round(total_duration / n_with_duration) if n_with_duration else 0

        return {
            **counts,
            "total_today":          total,
            "active":               self.active_count(),
            "avg_duration_seconds": avg_duration,
        }

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def _persist_session(self, session: CallSession) -> None:
        record = {
            "session_id":       session.session_id,
            "exotel_call_sid":  session.exotel_call_sid,
            "lead_phone":       f"****{session.lead.phone[-4:]}",
            "ticket_id":        session.lead.ticket_id,
            "status":           session.status.value,
            "started_at":       session.started_at.isoformat(),
            "ended_at":         session.ended_at.isoformat() if session.ended_at else None,
            "confirmed_fields": session.confirmed_fields,
            "corrections": [
                {
                    "field_name":            c.field_name,
                    "original_value":        c.original_value,
                    "has_recording":         bool(c.recording_url),
                    "customer_stated_value": c.customer_stated_value,
                }
                for c in session.corrections
            ],
        }
        self._append_jsonl(self._completed_log, record, session.session_id)

    def _persist_result(self, result: VerificationResult) -> None:
        sanitized = result.to_dict()
        for change in sanitized.get("changes", []):
            change["recording_url"] = "[redacted from log]"
        self._append_jsonl(self._results_log, sanitized, result.session_id)

    def _append_jsonl(self, path: Path, record: dict, session_id: str) -> None:
        try:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        except OSError:
            log.exception(
                "Failed to persist record to JSONL",
                extra={"path": str(path), "session_id": session_id},
            )

    def _cleanup_if_due(self) -> None:
        """Evict TTL-expired sessions.  Must be called while holding self._lock."""
        now_mono = time.monotonic()
        if now_mono - self._last_cleanup_ts < _CLEANUP_INTERVAL_SECONDS:
            return
        self._last_cleanup_ts = now_mono
        cutoff = time.time() - _SESSION_TTL_SECONDS
        expired = [
            sid
            for sid, sess in self._sessions.items()
            if sess.started_at.timestamp() < cutoff
        ]
        for sid in expired:
            log.warning("Evicting TTL-expired session", extra={"session_id": sid})
            del self._sessions[sid]
