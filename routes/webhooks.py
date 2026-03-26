"""Flask webhook routes — instant 200 response, background processing.

Green API backs off and queues webhooks if the server is slow to return 200
or returns 500.  This causes cascading delays where subsequent messages
arrive minutes late.

Solution: return 200 IMMEDIATELY, then process in a background thread.
The ``IncomingMessage`` dataclass captures everything from the request
payload, so the thread needs no Flask request context.
"""

from __future__ import annotations

import json
import logging
import threading
import traceback

from flask import jsonify, request

from config import VERIFY_TOKEN
from extensions import app

import bot_core
from state.runtime import (
    last_msg_time,
    muted_chats,
    pending_confirmations,
    pending_images,
    pending_messages,
    processed_media_ids,
    processed_message_ids,
)

import webhooks.dispatcher as dispatcher

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# One-time init — wire bot_core + state into the webhooks package.
# ---------------------------------------------------------------------------
dispatcher.init(bot_core, {
    "processed_message_ids": processed_message_ids,
    "last_msg_time": last_msg_time,
    "pending_confirmations": pending_confirmations,
    "pending_messages": pending_messages,
    "processed_media_ids": processed_media_ids,
    "pending_images": pending_images,
    "muted_chats": muted_chats,
})


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/webhook", methods=["GET"])
def webhook_verify():
    """Meta WhatsApp Cloud API verification handshake."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        logger.info("Webhook verified successfully")
        return challenge, 200

    logger.warning("Webhook verification failed")
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def webhook_handler():
    """Meta WhatsApp Cloud API — return 200 instantly, process in background."""
    try:
        data = request.get_json()
    except Exception:
        return jsonify({"status": "bad request"}), 400

    logger.info("Received webhook: %s", json.dumps(data, ensure_ascii=False)[:500])

    # Return 200 immediately — process in background thread
    threading.Thread(
        target=_safe_process_meta,
        args=(data,),
        daemon=True,
    ).start()

    return jsonify({"status": "ok"}), 200


@app.route("/webhook/green", methods=["POST"])
def green_api_webhook_handler():
    """Green API — return 200 instantly, process in background."""
    try:
        data = request.get_json()
    except Exception:
        return jsonify({"status": "bad request"}), 400

    logger.info("[GREEN] Received webhook: %s", json.dumps(data, ensure_ascii=False)[:500])

    # Return 200 immediately — process in background thread
    threading.Thread(
        target=_safe_process_green,
        args=(data,),
        daemon=True,
    ).start()

    return jsonify({"status": "ok"}), 200


# ---------------------------------------------------------------------------
# Background processors — run outside Flask request context
# ---------------------------------------------------------------------------

def _safe_process_meta(data: dict) -> None:
    """Process Meta webhook in background.  Exceptions logged, never raised."""
    try:
        dispatcher.process_meta_webhook(data)
    except Exception as exc:
        logger.error("webhook_handler() error: %s\n%s", exc, traceback.format_exc())


def _safe_process_green(data: dict) -> None:
    """Process Green webhook in background.  Exceptions trigger recovery msg."""
    try:
        dispatcher.process_green_webhook(data)
    except Exception as exc:
        logger.error("[GREEN] webhook_handler() error: %s\n%s", exc, traceback.format_exc())
        _send_error_recovery(data)


def _send_error_recovery(data: dict | None) -> None:
    """Best-effort error recovery — notify the user on Green API failures."""
    try:
        if data is None:
            return
        sender_data = data.get("senderData", {})
        chat_id = sender_data.get("chatId", "")
        phone = chat_id.replace("@c.us", "").replace("@g.us", "")
        if phone:
            bot_core.send_whatsapp_text(
                phone,
                "I received your message but encountered a technical issue. "
                "Please try sending your message again, or type your query "
                "(gemstone name, budget, purpose) so I can help!",
            )
            logger.info("[GREEN] Sent error recovery message to %s", phone)
    except Exception:
        pass
