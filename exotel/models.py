"""Data models for the Exotel call-verification subsystem."""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class CallStatus(str, Enum):
    INITIATED  = "initiated"
    RINGING    = "ringing"
    IN_PROGRESS = "in-progress"
    COMPLETED  = "completed"
    FAILED     = "failed"
    NO_ANSWER  = "no-answer"
    BUSY       = "busy"


class VerificationOutcome(str, Enum):
    CONFIRMED        = "confirmed"
    CHANGES_REPORTED = "changes_reported"
    MANUAL_REVIEW    = "manual_review"
    CALL_FAILED      = "call_failed"


_EMPTY_VALUES: frozenset[str] = frozenset({"", "n/a", "N/A", "NA", "na", "none", "None"})


@dataclass(frozen=True)
class LeadData:
    phone: str
    customer_name: str
    gemstone: str
    carat_weight: str
    budget: str
    purpose: str
    jewelry_type: str
    metal_preference: str
    gold_purity: str
    gemstone_budget: str
    jewellery_budget: str
    qualification_decision: str
    team_assignment: str
    country: str
    lead_type: str = ""
    ticket_id: str = ""

    def verifiable_fields(self) -> list[tuple[str, str]]:
        candidates: list[tuple[str, str]] = [
            ("Gemstone",         self.gemstone),
            ("Carat Weight",     self.carat_weight),
            ("Budget",           self.budget),
            ("Purpose",          self.purpose),
            ("Jewelry Type",     self.jewelry_type),
            ("Metal Preference", self.metal_preference),
        ]
        return [
            (name, val)
            for name, val in candidates
            if val.strip() and val.strip() not in _EMPTY_VALUES
        ]


@dataclass(frozen=True)
class ChangeEntry:
    field: str
    original_value: str
    recording_url: str
    customer_stated_value: str

    def format_highlight(self) -> str:
        if self.customer_stated_value:
            return (
                f"⚠️ Changed: {self.field}: "
                f"{self.original_value!r} → {self.customer_stated_value!r}"
            )
        return (
            f"⚠️ Correction recorded for {self.field} "
            f"(was: {self.original_value!r}) — "
            f"recording: {self.recording_url or '[not captured]'}"
        )


@dataclass(frozen=True)
class VerificationResult:
    session_id: str
    exotel_call_sid: str
    lead_phone: str
    customer_name: str
    ticket_id: str
    outcome: VerificationOutcome
    changes: tuple[ChangeEntry, ...]
    completed_at: str
    call_duration_seconds: int

    def has_changes(self) -> bool:
        return bool(self.changes)

    def format_diff_report(self) -> str:
        if not self.has_changes():
            return (
                f"✅ All lead details confirmed by {self.customer_name} "
                f"(****{self.lead_phone[-4:]})"
            )
        lines: list[str] = [
            f"📋 Verification Report — {self.customer_name} "
            f"(****{self.lead_phone[-4:]})",
            f"Outcome: {self.outcome.value}",
            "",
        ]
        lines.extend(entry.format_highlight() for entry in self.changes)
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "session_id":            self.session_id,
            "exotel_call_sid":       self.exotel_call_sid,
            "lead_phone":            self.lead_phone,
            "customer_name":         self.customer_name,
            "ticket_id":             self.ticket_id,
            "outcome":               self.outcome.value,
            "changes": [
                {
                    "field":                 c.field,
                    "original_value":        c.original_value,
                    "recording_url":         c.recording_url,
                    "customer_stated_value": c.customer_stated_value,
                }
                for c in self.changes
            ],
            "completed_at":          self.completed_at,
            "call_duration_seconds": self.call_duration_seconds,
            "diff_report":           self.format_diff_report(),
        }


@dataclass
class FieldCorrection:
    field_name: str
    original_value: str
    recording_url: str = ""
    customer_stated_value: str = ""


@dataclass
class CallSession:
    session_id: str
    lead: LeadData
    status: CallStatus
    started_at: datetime.datetime
    exotel_call_sid: str = ""
    current_field_index: int = 0
    confirmed_fields: list[str] = field(default_factory=list)
    corrections: list[FieldCorrection] = field(default_factory=list)
    retry_count: int = 0
    ended_at: Optional[datetime.datetime] = None

    def current_verifiable_field(self) -> tuple[str, str] | None:
        fields = self.lead.verifiable_fields()
        if self.current_field_index < len(fields):
            return fields[self.current_field_index]
        return None

    def is_all_fields_reviewed(self) -> bool:
        return self.current_field_index >= len(self.lead.verifiable_fields())
