"""Exotel REST API client — HTTP communication only, no business logic."""
from __future__ import annotations

import logging
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import ExotelConfig
from .exceptions import ExotelApiError

log = logging.getLogger(__name__)

_CALLS_URL_TEMPLATE = "https://{subdomain}/v1/Accounts/{account_sid}/Calls.json"
_RETRY_STATUS_CODES: frozenset[int] = frozenset({500, 502, 503, 504})


def _build_http_session(timeout: int) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=_RETRY_STATUS_CODES,
        allowed_methods={"POST", "GET"},
        raise_on_status=False,
    )
    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=5,
        pool_maxsize=20,
    )
    session.mount("https://", adapter)
    return session


class ExotelClient:
    def __init__(self, config: ExotelConfig, request_timeout_seconds: int = 15) -> None:
        self._config  = config
        self._timeout = request_timeout_seconds
        self._session = _build_http_session(request_timeout_seconds)
        self._calls_url = _CALLS_URL_TEMPLATE.format(
            subdomain=config.subdomain,
            account_sid=config.account_sid,
        )

    def initiate_call(
        self,
        to_number: str,
        webhook_url: str,
        status_callback_url: str,
        call_time_limit: int = 300,
        call_timeout: int = 30,
    ) -> dict[str, Any]:
        payload = {
            "From":           self._config.from_number,
            "To":             to_number,
            "Url":            webhook_url,
            "StatusCallback": status_callback_url,
            "CallType":       "trans",
            "TimeLimit":      str(call_time_limit),
            "TimeOut":        str(call_timeout),
        }

        log.info(
            "Initiating Exotel outbound call",
            extra={
                "to":          f"****{to_number[-4:]}",
                "from":        self._config.from_number,
                "webhook_url": webhook_url,
            },
        )

        try:
            response = self._session.post(
                self._calls_url,
                data=payload,
                auth=(self._config.api_key, self._config.api_token),
                timeout=self._timeout,
            )
        except requests.exceptions.Timeout as exc:
            raise ExotelApiError(
                f"Exotel API request timed out after {self._timeout}s"
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            raise ExotelApiError(f"Exotel API connection failed: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            raise ExotelApiError(f"Exotel API request error: {exc}") from exc

        if not response.ok:
            raise ExotelApiError(
                f"Exotel API returned HTTP {response.status_code}: "
                f"{response.text[:500]}",
                status_code=response.status_code,
            )

        try:
            data: dict[str, Any] = response.json()
        except ValueError as exc:
            raise ExotelApiError(
                f"Exotel API returned non-JSON body: {response.text[:200]}"
            ) from exc

        call_obj = data.get("Call", {})
        if not call_obj.get("Sid"):
            raise ExotelApiError(f"Exotel response missing Call.Sid: {data}")

        log.info(
            "Exotel call initiated successfully",
            extra={
                "exotel_call_sid": call_obj["Sid"],
                "exotel_status":   call_obj.get("Status", "unknown"),
                "to":              f"****{to_number[-4:]}",
            },
        )
        return call_obj
