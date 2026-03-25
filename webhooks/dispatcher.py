"""Dispatcher — dedup, mute check, static greeting, merge queue.

After ``media.extract_text_from_message`` turns every message into text,
this module handles the shared tail of the pipeline that both Meta and
Green API handlers use:

1. Dedup by message ID.
2. Mark as read.
3. Track last-message timestamp.
4. Store WhatsApp profile name.
5. Skip reactions / empty text.
6. Admin command bypass (``sinku94``).
7. Mute check (manual takeover).
8. Static greeting on first-ever message.
9. File-based merge queue dispatch.
"""

from __future__ import annotations

import logging
import threading
import time
import traceback
from typing import Optional

from webhooks.payload import IncomingMessage, MessageType, WebhookSource
from webhooks.media import BotServices, MediaResult, extract_text_from_message

logger = logging.getLogger(__name__)

STATIC_GREETING = "Hello, I'm Ananya from GemPundit."


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def process_incoming_message(
    msg: IncomingMessage,
    svc: BotServices,
    *,
    # Runtime state dicts (shared across workers via module-level globals)
    processed_message_ids: set,
    last_msg_time: dict,
    pending_confirmations: dict,
    pending_messages: dict,
    processed_media_ids: dict,
    pending_images: dict,
    muted_chats: dict,
    # Merge queue callables
    add_to_merge_queue: callable,
    check_merge_queue_ready: callable,
    combine_pending_messages: callable,
    handle_combined_message: callable,
    set_wa_name: callable,
    mark_as_read: callable,
) -> Optional[str]:
    """Process one incoming message through the full pipeline.

    Returns a short status string for the HTTP response body,
    or ``None`` when the message was silently dropped.
    """

    phone = msg.phone
    msg_id = msg.message_id

    # --- 1. Dedup --------------------------------------------------------
    if msg_id in processed_message_ids:
        logger.info("Skipping already processed message %s from %s", msg_id, phone)
        return "duplicate"
    processed_message_ids.add(msg_id)

    # --- 2. Mark as read -------------------------------------------------
    if msg.source == WebhookSource.GREEN:
        mark_as_read(msg_id, phone)
    else:
        mark_as_read(msg_id)

    # --- 3. Timestamp + profile name -------------------------------------
    last_msg_time[phone] = time.time()

    if msg.wa_profile_name:
        set_wa_name(phone, msg.wa_profile_name)

    # --- 4. Extract text from media / message type -----------------------
    result: MediaResult = extract_text_from_message(
        msg=msg,
        svc=svc,
        pending_confirmations=pending_confirmations,
        pending_messages=pending_messages,
        processed_media_ids=processed_media_ids,
        pending_images=pending_images,
    )

    # Store pending image data if produced
    if result.pending_image_data:
        pending_images[phone] = result.pending_image_data

    # Confirmation prompt sent — do not enqueue
    if result.skip_dispatch:
        return "confirmation_sent"

    text = result.text
    if not text:
        return "no_text"

    # --- 5. Admin command bypass -----------------------------------------
    if text.strip().lower() == "sinku94":
        handle_combined_message(phone, text)
        return "admin"

    logger.info("%s: %s", phone, text[:100])

    # --- 6. Mute check ---------------------------------------------------
    phone_clean = phone.strip().lstrip("+")
    if phone_clean in muted_chats:
        logger.info("MUTED chat %s - skipping bot response (manual takeover)", phone_clean)
        return "muted"

    # --- 7. Static greeting on first-ever message ------------------------
    history = svc.load_history(phone)
    if len(history) == 0:
        logger.info("FIRST MESSAGE EVER from %s - Sending greeting immediately", phone)
        svc.send_whatsapp_text(phone, STATIC_GREETING)
        svc.save_history(phone, [{"role": "assistant", "content": STATIC_GREETING}])
        logger.info("Saved greeting to history for %s", phone)

    # --- 8. File-based merge queue ---------------------------------------
    add_to_merge_queue(phone, text)
    _ready, msg_count = check_merge_queue_ready(phone)

    if msg_count == 1:
        logger.info("Starting merge watcher for %s (first message)", phone)
        t = threading.Thread(target=combine_pending_messages, args=(phone,), daemon=True)
        t.start()
    else:
        logger.info("Added message #%d to merge queue for %s", msg_count, phone)

    return "ok"


# ---------------------------------------------------------------------------
# Batch processor — handles the full payload for each provider
# ---------------------------------------------------------------------------

def process_meta_webhook(
    data: dict,
    svc: BotServices,
    **runtime_state,
) -> tuple[dict, int]:
    """Process a Meta Cloud API webhook payload.

    Returns ``(response_body, status_code)`` for Flask.
    """
    from webhooks.payload import parse_meta_payload

    # Auto-detect Green API payload hitting /webhook
    if data.get("typeWebhook"):
        logger.info("Green API payload detected on /webhook - routing to Green handler")
        return process_green_webhook(data, svc, **runtime_state)

    if not data.get("entry"):
        return {"status": "no entry"}, 200

    messages = parse_meta_payload(data)
    for msg in messages:
        process_incoming_message(msg, svc, **runtime_state)

    return {"status": "ok"}, 200


def process_green_webhook(
    data: dict,
    svc: BotServices,
    **runtime_state,
) -> tuple[dict, int]:
    """Process a Green API webhook payload.

    Returns ``(response_body, status_code)`` for Flask.
    """
    from webhooks.payload import parse_green_payload

    msg = parse_green_payload(data)
    if msg is None:
        return {"status": "ignored"}, 200

    status = process_incoming_message(msg, svc, **runtime_state)
    return {"status": status or "ok"}, 200
