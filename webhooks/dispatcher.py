"""Dispatcher — dedup, mute check, static greeting, merge queue.

Matches ``app4.py`` behaviour exactly. Zero abstraction layers — all
bot_core functions called directly via ``_bot`` module reference, all
runtime state accessed via module-level references set once at init.

**Meta pipeline:** dedup → mark_as_read(id) → extract text → sinku94 → mute check → merge queue
**Green pipeline:** dedup → mark_as_read(id, phone) → extract text → sinku94 → greeting → merge queue
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Optional

from webhooks.payload import (
    IncomingMessage,
    parse_green_payload,
    parse_meta_payload,
)
from webhooks.media import MediaResult, extract_text_from_message

logger = logging.getLogger(__name__)

STATIC_GREETING = "Hello, I'm Ananya from GemPundit."

# ---------------------------------------------------------------------------
# Module-level references — set once by init(), used on every request.
# Same speed as app4.py's global access.  Zero per-request allocation.
# ---------------------------------------------------------------------------
_bot = None          # bot_core module
_state = None        # dict of runtime state dicts (set once, refs are stable)


def init(bot_core_module, runtime_state: dict):
    """Called once at import time from routes/webhooks.py."""
    global _bot, _state
    _bot = bot_core_module
    _state = runtime_state

    # Also wire up media.py
    from webhooks.media import init_bot_core
    init_bot_core(bot_core_module)


# ---------------------------------------------------------------------------
# Top-level processors — called from routes/webhooks.py
# ---------------------------------------------------------------------------

def process_meta_webhook(data: dict) -> tuple[dict, int]:
    """Process a Meta Cloud API webhook payload.  No auto-detect.  Matches app4.py."""
    if not data.get("entry"):
        return {"status": "no entry"}, 200

    for msg in parse_meta_payload(data):
        _process_meta_message(msg)

    return {"status": "ok"}, 200


def process_green_webhook(data: dict) -> tuple[dict, int]:
    """Process a Green API webhook payload."""
    msg = parse_green_payload(data)
    if msg is None:
        return {"status": "ignored"}, 200

    status = _process_green_message(msg)
    return {"status": status or "ok"}, 200


# ---------------------------------------------------------------------------
# Meta handler pipeline — mirrors app4.py webhook_handler()
# ---------------------------------------------------------------------------

def _process_meta_message(msg: IncomingMessage) -> Optional[str]:
    phone = msg.phone
    msg_id = msg.message_id
    s = _state  # local alias for speed

    # 1. Dedup
    if msg_id in s["processed_message_ids"]:
        logger.info("Skipping already processed message %s from %s", msg_id, phone)
        return "duplicate"
    s["processed_message_ids"].add(msg_id)

    # 2. Mark as read + timestamp
    _bot.mark_as_read(msg_id)
    s["last_msg_time"][phone] = time.time()

    # 3. Extract text
    result: MediaResult = extract_text_from_message(
        msg=msg,
        pending_confirmations=s["pending_confirmations"],
        pending_messages=s["pending_messages"],
        processed_media_ids=s["processed_media_ids"],
        pending_images=s["pending_images"],
    )

    if result.pending_image_data:
        s["pending_images"][phone] = result.pending_image_data
    if result.skip_dispatch:
        return "confirmation_sent"

    text = result.text
    if not text:
        return "no_text"

    # 4. Admin command bypass
    if text.strip().lower() == "sinku94":
        _bot.handle_combined_message(phone, text)
        return "admin"

    logger.info("%s: %s", phone, text[:100])

    # 5. Mute check (Meta only)
    phone_clean = phone.strip().lstrip("+")
    if phone_clean in s["muted_chats"]:
        logger.info("MUTED chat %s - skipping bot response (manual takeover)", phone_clean)
        return "muted"

    # 6. Merge queue (no static greeting for Meta)
    _enqueue(phone, text)
    return "ok"


# ---------------------------------------------------------------------------
# Green API handler pipeline — mirrors app4.py green_api_webhook_handler()
# ---------------------------------------------------------------------------

def _process_green_message(msg: IncomingMessage) -> Optional[str]:
    phone = msg.phone
    msg_id = msg.message_id
    s = _state

    # 1. Dedup
    if msg_id in s["processed_message_ids"]:
        logger.info("Skipping already processed message %s from %s", msg_id, phone)
        return "duplicate"
    s["processed_message_ids"].add(msg_id)

    # 2. Mark as read + timestamp (Green passes phone too)
    _bot.mark_as_read(msg_id, phone)
    s["last_msg_time"][phone] = time.time()

    # 3. Extract text
    result: MediaResult = extract_text_from_message(
        msg=msg,
        pending_confirmations=s["pending_confirmations"],
        pending_messages=s["pending_messages"],
        processed_media_ids=s["processed_media_ids"],
        pending_images=s["pending_images"],
    )

    if result.pending_image_data:
        s["pending_images"][phone] = result.pending_image_data
    if result.skip_dispatch:
        return "confirmation_sent"

    text = result.text
    if not text:
        logger.warning("[GREEN] No text extracted from %s for %s", msg.message_type.value, phone)
        return "no_text"

    # 4. Admin command bypass
    if text.strip().lower() == "sinku94":
        _bot.handle_combined_message(phone, text)
        return "admin"

    logger.info("[GREEN] %s: %s", phone, text[:100])

    # 5. NO mute check (app4.py Green handler does not have one)

    # 6. Static greeting on first-ever message (Green only)
    history = _bot.load_history(phone)
    if len(history) == 0:
        logger.info("FIRST MESSAGE EVER from %s - Sending greeting immediately", phone)
        _bot.send_whatsapp_text(phone, STATIC_GREETING)
        _bot.save_history(phone, [{"role": "assistant", "content": STATIC_GREETING}])
        logger.info("Saved greeting to history for %s", phone)

    # 7. Merge queue
    _enqueue(phone, text)
    return "ok"


# ---------------------------------------------------------------------------
# Merge queue helper
# ---------------------------------------------------------------------------

def _enqueue(phone: str, text: str) -> None:
    """Add to file-based merge queue and start watcher thread if needed."""
    _bot.add_to_merge_queue(phone, text)
    _, msg_count = _bot.check_merge_queue_ready(phone)

    if msg_count == 1:
        logger.info("Starting merge watcher for %s (first message)", phone)
        t = threading.Thread(target=_bot.combine_pending_messages, args=(phone,), daemon=True)
        t.start()
    else:
        logger.info("Added message #%d to merge queue for %s", msg_count, phone)
