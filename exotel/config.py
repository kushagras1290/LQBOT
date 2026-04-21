"""Configuration loader for the Exotel call-verification subsystem.

Reads settings from environment variables.  Missing required vars cause
sys.exit(1) at startup — fail-fast, never silently continue incomplete.

Uses EXOTEL_LOGS_DIR (not LOGS_DIR) to avoid clashing with the WAP_bot
main log directory setting.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExotelConfig:
    account_sid: str
    api_key: str
    api_token: str
    from_number: str
    subdomain: str  # e.g. "api.exotel.com" or "api.in.exotel.com"


@dataclass(frozen=True)
class ExotelSettings:
    exotel: ExotelConfig
    base_webhook_url: str        # Public HTTPS URL Exotel can reach
    wapbot_webhook_url: str      # Optional HTTP fallback for out-of-process notify
    openai_api_key: str          # Optional — empty disables Whisper STT
    logs_dir: Path
    call_timeout_seconds: int
    call_time_limit_seconds: int
    max_intro_retries: int
    http_request_timeout: int
    whisper_download_timeout: int
    whisper_api_timeout: int


def load_exotel_settings() -> ExotelSettings:
    import os

    missing: list[str] = []

    def _require(key: str) -> str:
        val = os.environ.get(key, "").strip()
        if not val:
            missing.append(key)
        return val

    def _optional(key: str, default: str = "") -> str:
        val = os.environ.get(key, "").strip()
        return val if val else default

    def _int(key: str, default: int) -> int:
        raw = _optional(key, str(default))
        try:
            return int(raw)
        except ValueError:
            print(f"FATAL: {key} must be an integer, got {raw!r}", file=sys.stderr)
            sys.exit(1)

    account_sid      = _require("EXOTEL_ACCOUNT_SID")
    api_key          = _require("EXOTEL_API_KEY")
    api_token        = _require("EXOTEL_API_TOKEN")
    from_number      = _require("EXOTEL_FROM_NUMBER")
    base_webhook_url = _require("EXOTEL_BASE_WEBHOOK_URL")

    if missing:
        print(
            f"FATAL: EXOTEL_ENABLED=true but missing required vars: {', '.join(missing)}\n"
            "Set them in .env and restart.",
            file=sys.stderr,
        )
        sys.exit(1)

    logs_dir = Path(_optional("EXOTEL_LOGS_DIR", "logs/exotel"))
    try:
        logs_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"FATAL: Cannot create exotel logs dir {logs_dir}: {exc}", file=sys.stderr)
        sys.exit(1)

    return ExotelSettings(
        exotel=ExotelConfig(
            account_sid=account_sid,
            api_key=api_key,
            api_token=api_token,
            from_number=from_number,
            subdomain=_optional("EXOTEL_SUBDOMAIN", "api.exotel.com"),
        ),
        base_webhook_url=base_webhook_url.rstrip("/"),
        wapbot_webhook_url=_optional("WAPBOT_WEBHOOK_URL", ""),
        openai_api_key=_optional("OPENAI_API_KEY", ""),
        logs_dir=logs_dir,
        call_timeout_seconds=_int("CALL_TIMEOUT_SECONDS", 30),
        call_time_limit_seconds=_int("CALL_TIME_LIMIT_SECONDS", 300),
        max_intro_retries=_int("MAX_INTRO_RETRIES", 1),
        http_request_timeout=_int("HTTP_REQUEST_TIMEOUT", 15),
        whisper_download_timeout=_int("WHISPER_DOWNLOAD_TIMEOUT", 5),
        whisper_api_timeout=_int("WHISPER_API_TIMEOUT", 8),
    )
