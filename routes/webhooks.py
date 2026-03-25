"""Flask webhook routes — thin layer that delegates to the webhooks package.

Each route does three things:
1. Parse the raw JSON from the request.
2. Call the appropriate processor from ``webhooks``.
3. Return the HTTP response.

All business logic lives in ``webhooks/``.
"""

from __future__ import annotations

import json
import logging
import traceback

from flask import jsonify, request

from config import VERIFY_TOKEN
from extensions import app

# --- bot_core provides the service functions and runtime state -------------
import bot_core
from state.runtime import (
    add_to_merge_queue,
    check_merge_queue_ready,
    last_msg_time,
    muted_chats,
    pending_confirmations,
    pending_images,
    pending_messages,
    processed_media_ids,
    processed_message_ids,
    set_wa_name,
)

from webhooks.dispatcher import process_green_webhook, process_meta_webhook

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Service adapter — adapts module-level bot_core functions to the protocol
# expected by the webhooks package.
# ---------------------------------------------------------------------------

class _BotServiceAdapter:
    """Wraps bot_core module functions into the ``BotServices`` protocol."""

    @staticmethod
    def download_whatsapp_media(media_id, download_url=None):
        return bot_core.download_whatsapp_media(media_id, download_url)

    @staticmethod
    def analyze_image(image_bytes):
        return bot_core.analyze_image(image_bytes)

    @staticmethod
    def transcribe_audio(audio_bytes):
        return bot_core.transcribe_audio(audio_bytes)

    @staticmethod
    def extract_first_video_frame(video_bytes):
        return bot_core.extract_first_video_frame(video_bytes)

    @staticmethod
    def analyze_document(doc_bytes, filename="", mime_type=""):
        return bot_core.analyze_document(doc_bytes, filename, mime_type)

    @staticmethod
    def extract_gemstone_type(analysis):
        return bot_core.extract_gemstone_type(analysis)

    @staticmethod
    def extract_intent_from_noisy_transcription(text):
        return bot_core.extract_intent_from_noisy_transcription(text)

    @staticmethod
    def save_image_to_disk(image_bytes, phone):
        return bot_core.save_image_to_disk(image_bytes, phone)

    @staticmethod
    def detect_user_language(context):
        return bot_core.detect_user_language(context)

    @staticmethod
    def load_history(phone):
        return bot_core.load_history(phone)

    @staticmethod
    def save_history(phone, history):
        return bot_core.save_history(phone, history)

    @staticmethod
    def send_whatsapp_text(to, text):
        return bot_core.send_whatsapp_text(to, text)

    @staticmethod
    def sanitize_website_prefill(text):
        return bot_core.sanitize_website_prefill(text)


_svc = _BotServiceAdapter()


def _runtime_state() -> dict:
    """Bundle all runtime state dicts + callables the dispatcher needs."""
    return {
        "processed_message_ids": processed_message_ids,
        "last_msg_time": last_msg_time,
        "pending_confirmations": pending_confirmations,
        "pending_messages": pending_messages,
        "processed_media_ids": processed_media_ids,
        "pending_images": pending_images,
        "muted_chats": muted_chats,
        "add_to_merge_queue": add_to_merge_queue,
        "check_merge_queue_ready": check_merge_queue_ready,
        "combine_pending_messages": bot_core.combine_pending_messages,
        "handle_combined_message": bot_core.handle_combined_message,
        "set_wa_name": set_wa_name,
        "mark_as_read": bot_core.mark_as_read,
    }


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

        body, status = process_meta_webhook(data, _svc, **_runtime_state())
        return jsonify(body), status

    except Exception as exc:
        logger.error("webhook_handler() error: %s\n%s", exc, traceback.format_exc())
        return jsonify({"status": "error"}), 500


@app.route("/webhook/green", methods=["POST"])
def green_api_webhook_handler():
    """Green API incoming messages."""
    try:
        data = request.get_json()
        logger.info("[GREEN] Received webhook: %s", json.dumps(data, ensure_ascii=False)[:500])

        body, status = process_green_webhook(data, _svc, **_runtime_state())
        return jsonify(body), status

    except Exception as exc:
        logger.error("[GREEN] webhook_handler() error: %s\n%s", exc, traceback.format_exc())

        # Best-effort error recovery: notify the user
        _send_error_recovery(data if "data" in dir() else None)

        return jsonify({"status": "error"}), 500


def _send_error_recovery(data: dict | None) -> None:
    """Try to send an error-recovery message to the user on Green API failures."""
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
