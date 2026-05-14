"""
Fetches PRODUCT_PRICES from the GemPrices Google Sheet with a 10-minute TTL cache.

Fallback chain (most preferred → last resort):
  1. In-memory cache (still within TTL)
  2. Fresh fetch from Google Sheet → persists to prices_fallback.json
  3. prices_fallback.json (sheet unreachable but file exists from a previous run)
  4. RuntimeError (first-ever startup with no connectivity — should not happen in prod)

Usage in app.py:
    from sheet_prices import get_product_prices
    prices = get_product_prices()   # dict identical in shape to old PRODUCT_PRICES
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
_SHEET_ID = "1vjoaRxgMmIykVHCl6EvsZXOAashiKpRmaHL_RlQn-d8"
_FALLBACK_FILE = os.path.join(os.path.dirname(__file__), "prices_fallback.json")
_TTL_SECONDS = 600  # 10 minutes

_cache_lock = threading.Lock()
_cached_prices: Optional[dict] = None
_cache_expires_at: float = 0.0


# ---------------------------------------------------------------------------
# Row → gem dict conversion
# ---------------------------------------------------------------------------

def _row_to_gem(row: dict) -> tuple[str, dict]:
    """Convert a sheet row (header-keyed dict) back into a PRODUCT_PRICES entry."""
    key = (row.get("gem_key") or "").strip()

    def safe_int(val) -> int:
        try:
            return int(str(val).replace(",", "").strip())
        except (ValueError, TypeError):
            return 0

    gem: dict = {
        "min_price_per_carat": safe_int(row.get("min_price_per_carat", 0)),
        "max_price_per_carat": str(row.get("max_price_per_carat", "")).strip(),
    }

    notes = str(row.get("notes", "")).strip()
    if notes:
        gem["notes"] = notes

    if str(row.get("luxury_only", "")).strip().upper() == "TRUE":
        gem["luxury_only"] = True

    qt: dict = {}
    basic_range  = str(row.get("basic_range",   "")).strip()
    basic_label  = str(row.get("basic_label",   "")).strip()
    good_range   = str(row.get("good_range",    "")).strip()
    good_label   = str(row.get("good_label",    "")).strip()
    premium_range = str(row.get("premium_range", "")).strip()
    premium_label = str(row.get("premium_label", "")).strip()

    if basic_range or basic_label:
        qt["basic"]   = {"range": basic_range,   "label": basic_label}
    if good_range or good_label:
        qt["good"]    = {"range": good_range,    "label": good_label}
    if premium_range or premium_label:
        qt["premium"] = {"range": premium_range, "label": premium_label}

    extra_json = str(row.get("extra_tiers_json", "")).strip()
    if extra_json:
        try:
            extra = json.loads(extra_json)
            if "carat_weight_tiers" in extra:
                gem["carat_weight_tiers"] = extra["carat_weight_tiers"]
            if "grade_carat_tiers" in extra:
                gem["grade_carat_tiers"] = extra["grade_carat_tiers"]
            if "Luxury" in extra:
                qt["Luxury"] = extra["Luxury"]
        except json.JSONDecodeError:
            logger.warning("Invalid extra_tiers_json for gem %s", key)

    if qt:
        gem["quality_tiers"] = qt

    return key, gem


# ---------------------------------------------------------------------------
# Sheet fetch + fallback file
# ---------------------------------------------------------------------------

def _fetch_from_sheet() -> dict:
    creds = Credentials.from_service_account_file(_CREDS_FILE, scopes=_SCOPES)
    gc = gspread.authorize(creds)
    ws = gc.open_by_key(_SHEET_ID).sheet1
    records = ws.get_all_records()
    prices: dict = {}
    for record in records:
        key, gem = _row_to_gem(record)
        if key:
            prices[key] = gem
    return prices


def _save_fallback(prices: dict) -> None:
    try:
        with open(_FALLBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(prices, f, ensure_ascii=False)
    except OSError as exc:
        logger.warning("Could not write prices fallback file: %s", exc)


def _load_fallback() -> Optional[dict]:
    if not os.path.exists(_FALLBACK_FILE):
        return None
    try:
        with open(_FALLBACK_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if data:
            logger.warning("Sheet unreachable — loaded %d gems from fallback file.", len(data))
            return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Fallback file unreadable: %s", exc)
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_product_prices() -> dict:
    """
    Return PRODUCT_PRICES dict. Refresh from sheet when TTL expires.
    Falls back to the local JSON snapshot if the sheet is unreachable.
    """
    global _cached_prices, _cache_expires_at

    now = time.monotonic()
    with _cache_lock:
        if _cached_prices is not None and now < _cache_expires_at:
            return _cached_prices

    try:
        fresh = _fetch_from_sheet()
        if not fresh:
            raise ValueError("Sheet returned empty dataset")
        _save_fallback(fresh)
        with _cache_lock:
            _cached_prices = fresh
            _cache_expires_at = time.monotonic() + _TTL_SECONDS
        logger.info("Refreshed gem prices from sheet (%d entries).", len(fresh))
        return fresh

    except Exception as exc:
        logger.error("Failed to fetch gem prices from sheet: %s", exc)

        # Prefer stale in-memory cache over disk (already deserialized)
        with _cache_lock:
            if _cached_prices is not None:
                logger.warning("Using stale in-memory prices (%d entries).", len(_cached_prices))
                return _cached_prices

        # Last resort: prices_fallback.json written by the last successful fetch
        fallback = _load_fallback()
        if fallback:
            with _cache_lock:
                _cached_prices = fallback
                # Don't extend TTL — retry sheet on next request
                _cache_expires_at = 0.0
            return fallback

        raise RuntimeError(
            "Gem prices unavailable: sheet unreachable, no in-memory cache, "
            "and no fallback file found. Start the app with network access at "
            "least once to generate prices_fallback.json."
        ) from exc
