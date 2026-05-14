"""
Fetches COUNTRY_CURRENCY_MAP from the CountryCurrency Google Sheet with a 10-minute TTL cache.

Fallback chain (most preferred → last resort):
  1. In-memory cache (still within TTL)
  2. Fresh fetch from Google Sheet → persists to currency_fallback.json
  3. currency_fallback.json (sheet unreachable but file exists from a previous run)
  4. RuntimeError (first-ever startup with no connectivity)

Usage in app.py:
    from sheet_currency import get_country_currency_map
    COUNTRY_CURRENCY_MAP = get_country_currency_map()
"""
import json
import logging
import os
import threading
import time
from typing import Optional

import gspread
from google.oauth2.service_account import Credentials

logger = logging.getLogger(__name__)

_SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
_CREDS_FILE = os.path.join(os.path.dirname(__file__), "gen-lang-client-0139523867-33be1ab667bd.json")
_SHEET_ID = "1L9B_Y0CG_o-cCzgvwgIijg_EQ0Cq0sP8uFhJbRAQH6w"
_FALLBACK_FILE = os.path.join(os.path.dirname(__file__), "currency_fallback.json")
_RATES_FALLBACK_FILE = os.path.join(os.path.dirname(__file__), "rates_fallback.json")
_TTL_SECONDS = 600  # 10 minutes

# Currencies used only for phone-prefix display paths — not in the sheet.
# These rarely change; update here if needed.
_SUPPLEMENTAL_RATES: dict[str, float] = {
    "AFN": 0.75,  "ALL": 0.94,  "AMD": 4.30,  "AZN": 0.019, "BOB": 0.041,
    "BAM": 0.022, "BGN": 0.021, "KHR": 49.3,  "XAF": 6.7774,"CNY": 0.087,
    "HRK": 0.093, "ISK": 1.66,  "IRR": 518,   "IQD": 15.8,  "ILS": 0.048,
    "LAK": 244,   "MMK": 23.67, "PKR": 3.39,  "QAR": 0.044, "RSD": 1.15,
    "LKR": 3.45,  "UGX": 45.27, "VES": 0.41,  "ZMW": 0.20,  "ZWL": 3.23,
    "BYN": 343.26,  # alias for BYR
}

_cache_lock = threading.Lock()
_cached_map: Optional[dict] = None
_cache_expires_at: float = 0.0
_cached_rates: Optional[dict] = None
_rates_expires_at: float = 0.0


# ---------------------------------------------------------------------------
# Row → country entry conversion
# ---------------------------------------------------------------------------

def _row_to_entry(row: dict) -> tuple[str, dict]:
    """Convert a sheet row (header-keyed dict) back into a COUNTRY_CURRENCY_MAP entry."""
    country = str(row.get("country") or "").strip()
    entry = {
        "calling_code": str(row.get("calling_code") or "").strip(),
        "currency_code": str(row.get("currency_code") or "").strip(),
        "currency":      str(row.get("currency") or "").strip(),
        "timezone":      str(row.get("timezone") or "").strip(),
    }
    return country, entry


# ---------------------------------------------------------------------------
# Sheet fetch + fallback files
# ---------------------------------------------------------------------------

def _fetch_rates_from_sheet() -> dict:
    creds = Credentials.from_service_account_file(_CREDS_FILE, scopes=_SCOPES)
    gc = gspread.authorize(creds)
    ws = gc.open_by_key(_SHEET_ID).worksheet("Values")
    rows = ws.get_all_values()
    rates: dict = {}
    for row in rows:
        if len(row) >= 2 and row[0].strip():
            code = row[0].strip().upper()
            try:
                rates[code] = float(row[1])
            except (ValueError, TypeError):
                logger.warning("Invalid rate for %s: %r", code, row[1])
    # Sheet takes priority; supplement with rarely-changing extras
    return {**_SUPPLEMENTAL_RATES, **rates}


def _save_rates_fallback(data: dict) -> None:
    try:
        with open(_RATES_FALLBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError as exc:
        logger.warning("Could not write rates fallback file: %s", exc)


def _load_rates_fallback() -> Optional[dict]:
    if not os.path.exists(_RATES_FALLBACK_FILE):
        return None
    try:
        with open(_RATES_FALLBACK_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if data:
            logger.warning("Sheet unreachable — loaded %d rates from fallback file.", len(data))
            return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Rates fallback file unreadable: %s", exc)
    return None


def _fetch_from_sheet() -> dict:
    creds = Credentials.from_service_account_file(_CREDS_FILE, scopes=_SCOPES)
    gc = gspread.authorize(creds)
    ws = gc.open_by_key(_SHEET_ID).worksheet("Values")
    rows = ws.get_all_values()
    rates: dict = {}
    for row in rows:
        if len(row) >= 2 and row[0].strip():
            code = row[0].strip().upper()
            try:
                rates[code] = float(row[1])
            except (ValueError, TypeError):
                logger.warning("Invalid rate for %s: %r", code, row[1])
    # Merge supplemental currencies (sheet takes priority)
    merged = {**_SUPPLEMENTAL_RATES, **rates}
    return merged


def _save_rates_fallback(data: dict) -> None:
    try:
        with open(_RATES_FALLBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError as exc:
        logger.warning("Could not write rates fallback file: %s", exc)


def _load_rates_fallback() -> Optional[dict]:
    if not os.path.exists(_RATES_FALLBACK_FILE):
        return None
    try:
        with open(_RATES_FALLBACK_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if data:
            logger.warning("Sheet unreachable — loaded %d rates from fallback file.", len(data))
            return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Rates fallback file unreadable: %s", exc)
    return None


def _fetch_from_sheet() -> dict:
    creds = Credentials.from_service_account_file(_CREDS_FILE, scopes=_SCOPES)
    gc = gspread.authorize(creds)
    ws = gc.open_by_key(_SHEET_ID).sheet1
    # numericise_ignore preserves "+91" as a string instead of converting to int 91
    records = ws.get_all_records(numericise_ignore=["all"])
    result: dict = {}
    for record in records:
        country, entry = _row_to_entry(record)
        if country:
            result[country] = entry
    return result


def _save_fallback(data: dict) -> None:
    try:
        with open(_FALLBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        logger.warning("Could not write currency fallback file: %s", exc)


def _load_fallback() -> Optional[dict]:
    if not os.path.exists(_FALLBACK_FILE):
        return None
    try:
        with open(_FALLBACK_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if data:
            logger.warning("Sheet unreachable — loaded %d countries from fallback file.", len(data))
            return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Currency fallback file unreadable: %s", exc)
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_inr_to_currency() -> dict:
    """
    Return INR_TO_CURRENCY dict. Refreshes from 'Values' sheet when TTL expires.
    Falls back to rates_fallback.json if the sheet is unreachable.
    """
    global _cached_rates, _rates_expires_at

    now = time.monotonic()
    with _cache_lock:
        if _cached_rates is not None and now < _rates_expires_at:
            return _cached_rates

    try:
        fresh = _fetch_rates_from_sheet()
        if not fresh:
            raise ValueError("Values sheet returned empty dataset")
        _save_rates_fallback(fresh)
        with _cache_lock:
            _cached_rates = fresh
            _rates_expires_at = time.monotonic() + _TTL_SECONDS
        logger.info("Refreshed INR conversion rates from sheet (%d currencies).", len(fresh))
        return fresh

    except Exception as exc:
        logger.error("Failed to fetch INR rates from sheet: %s", exc)

        with _cache_lock:
            if _cached_rates is not None:
                logger.warning("Using stale in-memory rates (%d currencies).", len(_cached_rates))
                return _cached_rates

        fallback = _load_rates_fallback()
        if fallback:
            with _cache_lock:
                _cached_rates = fallback
                _rates_expires_at = 0.0
            return fallback

        raise RuntimeError(
            "INR conversion rates unavailable: sheet unreachable, no in-memory cache, "
            "and no fallback file found."
        ) from exc


def get_country_currency_map() -> dict:
    """
    Return COUNTRY_CURRENCY_MAP dict. Refreshes from sheet when TTL expires.
    Falls back to local JSON snapshot if the sheet is unreachable.
    """
    global _cached_map, _cache_expires_at

    now = time.monotonic()
    with _cache_lock:
        if _cached_map is not None and now < _cache_expires_at:
            return _cached_map

    try:
        fresh = _fetch_from_sheet()
        if not fresh:
            raise ValueError("Sheet returned empty dataset")
        _save_fallback(fresh)
        with _cache_lock:
            _cached_map = fresh
            _cache_expires_at = time.monotonic() + _TTL_SECONDS
        logger.info("Refreshed country/currency map from sheet (%d entries).", len(fresh))
        return fresh

    except Exception as exc:
        logger.error("Failed to fetch country/currency map from sheet: %s", exc)

        with _cache_lock:
            if _cached_map is not None:
                logger.warning("Using stale in-memory currency map (%d entries).", len(_cached_map))
                return _cached_map

        fallback = _load_fallback()
        if fallback:
            with _cache_lock:
                _cached_map = fallback
                _cache_expires_at = 0.0  # retry sheet on next request
            return fallback

        raise RuntimeError(
            "Country/currency map unavailable: sheet unreachable, no in-memory cache, "
            "and no fallback file found. Start the app with network access at least once "
            "to generate currency_fallback.json."
        ) from exc
