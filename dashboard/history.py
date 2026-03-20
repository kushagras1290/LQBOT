import json

from extensions import logger, supabase


def _phone_variants(phone):
    raw_phone = str(phone or "").strip()
    stripped = raw_phone.lstrip("+")
    variants = []
    for candidate in (raw_phone, stripped, f"+{stripped}" if stripped else ""):
        if candidate and candidate not in variants:
            variants.append(candidate)
    return variants


def _coerce_history(history_value):
    if isinstance(history_value, str):
        return json.loads(history_value) if history_value else []
    return history_value or []


def fetch_conversation_history(phone):
    """Return one phone history from Supabase, trying normalized phone variants."""
    if not supabase:
        return [], str(phone or "").strip(), ""

    for candidate in _phone_variants(phone):
        result = supabase.table("conversation_history").select("phone, last_message_time, history").eq("phone", candidate).execute()
        if result.data:
            row = result.data[0]
            return (
                _coerce_history(row.get("history", [])),
                row.get("phone", candidate),
                row.get("last_message_time", ""),
            )

    return [], str(phone or "").strip(), ""


def fetch_all_conversation_rows():
    """Return all conversation history rows from Supabase."""
    if not supabase:
        return []

    try:
        result = supabase.table("conversation_history").select("*").execute()
        rows = []
        for row in (result.data or []):
            rows.append({
                "phone": str(row.get("phone", "")).strip(),
                "last_message_time": row.get("last_message_time", ""),
                "history": _coerce_history(row.get("history", [])),
            })
        return rows
    except Exception as e:
        logger.error(f"Error loading conversation history rows from Supabase: {e}")
        return []
