"""Custom exception hierarchy for the Exotel call-verification subsystem."""
from __future__ import annotations


class ExotelBotError(Exception):
    """Base class for all Exotel bot errors.  Never raise this directly."""


class ConfigurationError(ExotelBotError):
    """Required env-var configuration is missing or invalid at startup."""


class SessionNotFoundError(ExotelBotError):
    def __init__(self, session_id: str) -> None:
        super().__init__(f"Session not found: {session_id!r}")
        self.session_id = session_id


class SessionAlreadyCompletedError(ExotelBotError):
    def __init__(self, session_id: str) -> None:
        super().__init__(f"Session already completed: {session_id!r}")
        self.session_id = session_id


class ExotelApiError(ExotelBotError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LeadValidationError(ExotelBotError):
    def __init__(self, missing_fields: list[str]) -> None:
        super().__init__(
            f"Lead validation failed — missing required fields: {', '.join(missing_fields)}"
        )
        self.missing_fields = missing_fields


class WebhookDeliveryError(ExotelBotError):
    """Post-call notification to WAP_bot failed after all retries."""
