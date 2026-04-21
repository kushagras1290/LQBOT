"""Derives a VerificationResult from a completed CallSession."""
from __future__ import annotations

import datetime
import logging

from .models import (
    CallSession,
    CallStatus,
    ChangeEntry,
    VerificationOutcome,
    VerificationResult,
)

log = logging.getLogger(__name__)

_FAILED_STATUSES: frozenset[CallStatus] = frozenset(
    {CallStatus.FAILED, CallStatus.NO_ANSWER, CallStatus.BUSY}
)


def build_verification_result(
    session: CallSession,
    call_duration_seconds: int = 0,
) -> VerificationResult:
    changes = tuple(
        ChangeEntry(
            field=correction.field_name,
            original_value=correction.original_value,
            recording_url=correction.recording_url,
            customer_stated_value=correction.customer_stated_value,
        )
        for correction in session.corrections
    )

    outcome = _determine_outcome(session, changes)
    completed_at = datetime.datetime.now(tz=datetime.timezone.utc).isoformat()

    result = VerificationResult(
        session_id=session.session_id,
        exotel_call_sid=session.exotel_call_sid,
        lead_phone=session.lead.phone,
        customer_name=session.lead.customer_name,
        ticket_id=session.lead.ticket_id,
        outcome=outcome,
        changes=changes,
        completed_at=completed_at,
        call_duration_seconds=call_duration_seconds,
    )

    log.info(
        "Verification result built",
        extra={
            "session_id":   session.session_id,
            "outcome":      outcome.value,
            "changes_count": len(changes),
            "duration_s":   call_duration_seconds,
        },
    )
    return result


def _determine_outcome(
    session: CallSession,
    changes: tuple[ChangeEntry, ...],
) -> VerificationOutcome:
    if session.status in _FAILED_STATUSES:
        return VerificationOutcome.CALL_FAILED
    if changes:
        return VerificationOutcome.CHANGES_REPORTED
    if session.confirmed_fields:
        return VerificationOutcome.CONFIRMED
    return VerificationOutcome.MANUAL_REVIEW
