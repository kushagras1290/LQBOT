"""Flask webhook routes — thin layer, zero indirection.

Wires bot_core and runtime state into the webhooks package ONCE at import
time.  Each request just calls the processor and returns — same speed as
the inline code in app4.py.
"""

from __future__ import annotations

import json
import logging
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
# All references are stable module-level dicts/sets; zero per-request alloc.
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
    """Meta WhatsApp Cloud API incoming messages."""
    try:
        data = request.get_json()
        logger.info("Received webhook: %s", json.dumps(data, ensure_ascii=False)[:500])

        body, status = dispatcher.process_meta_webhook(data)
        return jsonify(body), status

    except Exception as exc:
        logger.error("webhook_handler() error: %s\n%s", exc, traceback.format_exc())
        return jsonify({"status": "error"}), 500


@app.route("/webhook/green", methods=["POST"])
def green_api_webhook_handler():
    """Green API incoming messages."""
    data = None
    try:
        data = request.get_json()
        logger.info("[GREEN] Received webhook: %s", json.dumps(data, ensure_ascii=False)[:500])

        body, status = dispatcher.process_green_webhook(data)
        return jsonify(body), status

    except Exception as exc:
        logger.error("[GREEN] webhook_handler() error: %s\n%s", exc, traceback.format_exc())
        _send_error_recovery(data)
        return jsonify({"status": "error"}), 500


def _send_error_recovery(data: dict | None) -> None:
    """Best-effort error recovery — notify the user on Green API failures."""
    try:
        if data is None:
            data = request.get_json()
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
