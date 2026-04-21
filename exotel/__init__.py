"""Exotel call-verification subsystem — Flask Blueprint package.

Usage in WAP_bot/app.py:

    from exotel import init_exotel, trigger_call_direct

    if EXOTEL_ENABLED:
        init_exotel(app, completion_callback=_handle_verification_result)
"""
from __future__ import annotations

from typing import Callable, TYPE_CHECKING


def init_exotel(
    app,
    completion_callback: "Callable[[dict], None] | None" = None,
) -> None:
    """Initialise the Exotel subsystem and register its Blueprint with *app*.

    Must be called after load_dotenv() so that env vars are available.
    Exits the process if required EXOTEL_* env vars are missing.

    Args:
        app:                 The Flask application instance.
        completion_callback: Optional function called with the VerificationResult
                             dict when a call completes.  In merged mode this is
                             WAP_bot's _handle_verification_result; it replaces
                             the HTTP round-trip to /exotel-verification-result.
    """
    from .config import load_exotel_settings
    from .session_store import SessionStore
    from .exotel_client import ExotelClient
    from . import state
    from .routes import bp

    settings = load_exotel_settings()
    store    = SessionStore(settings.logs_dir)
    client   = ExotelClient(settings.exotel, settings.http_request_timeout)

    state.initialize(settings, store, client, completion_callback)

    app.register_blueprint(bp, url_prefix="/exotel")


def trigger_call_direct(data: dict) -> tuple[dict, int]:
    """Trigger a verification call without an HTTP round-trip.

    Returns (response_dict, http_status_code) matching the /exotel/trigger-call
    endpoint contract.  Safe to call from a daemon thread.
    """
    from .routes import trigger_call_impl
    return trigger_call_impl(data)
