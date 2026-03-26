"""Media processing — download, analyse, and convert media messages to text.

Handles images, audio, video, documents, and stickers.  Each function
returns a text string ready for the GPT pipeline, or ``None`` when the
media could not be processed.

All heavy-lifting functions are accessed directly from ``bot_core`` via
module-level import — zero indirection, same speed as app4.py.
"""

from __future__ import annotations

import base64
import logging
from typing import Optional

from webhooks.image_classifier import (
    ImageCategory,
    classify_image_analysis,
    format_classified_image,
)
from webhooks.confirmation import build_confirmation_message
from webhooks.payload import IncomingMessage, MessageType, WebhookSource

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Late-bound bot_core reference — set once at import time from routes/webhooks.py
# Avoids circular imports while giving direct function access (no adapter).
# ---------------------------------------------------------------------------
_bot = None  # type: module  # set by init_bot_core()


def init_bot_core(bot_core_module):
    """Called once at import time to wire up bot_core without circular imports."""
    global _bot
    _bot = bot_core_module


# ---------------------------------------------------------------------------
# Result model
# ---------------------------------------------------------------------------

class MediaResult:
    """Outcome of processing a single message's media / text content."""

    __slots__ = ("text", "skip_dispatch", "pending_image_data")

    def __init__(
        self,
        text: Optional[str] = None,
        skip_dispatch: bool = False,
        pending_image_data: Optional[dict] = None,
    ):
        self.text = text
        self.skip_dispatch = skip_dispatch
        self.pending_image_data = pending_image_data


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_text_from_message(
    msg: IncomingMessage,
    pending_confirmations: dict,
    pending_messages: dict,
    processed_media_ids: dict,
    pending_images: dict,
) -> MediaResult:
    """Convert *any* incoming message into text for the GPT pipeline."""
    handlers = {
        MessageType.TEXT: _handle_text,
        MessageType.EXTENDED_TEXT: _handle_extended_text,
        MessageType.QUOTED: _handle_extended_text,
        MessageType.IMAGE: _handle_image,
        MessageType.AUDIO: _handle_audio,
        MessageType.VIDEO: _handle_video,
        MessageType.DOCUMENT: _handle_document,
        MessageType.STICKER: _handle_sticker,
        MessageType.LOCATION: _handle_location,
        MessageType.REACTION: _handle_reaction,
    }

    handler = handlers.get(msg.message_type, _handle_unknown)
    return handler(
        msg=msg,
        pending_confirmations=pending_confirmations,
        pending_messages=pending_messages,
        processed_media_ids=processed_media_ids,
        pending_images=pending_images,
    )


# ---------------------------------------------------------------------------
# Type-specific handlers — call bot_core directly via _bot
# ---------------------------------------------------------------------------

def _handle_text(msg, pending_confirmations, pending_messages, **_kw) -> MediaResult:
    text = _bot.sanitize_website_prefill(msg.text or "")
    if not text:
        return MediaResult()

    if msg.phone in pending_confirmations:
        return _resolve_pending_confirmation(text, msg.phone, pending_confirmations)

    return MediaResult(text=text)


def _handle_extended_text(msg, pending_confirmations, **_kw) -> MediaResult:
    text = _bot.sanitize_website_prefill(msg.text or "")
    if not text:
        return MediaResult()

    if msg.phone in pending_confirmations:
        return _resolve_pending_confirmation(text, msg.phone, pending_confirmations)

    return MediaResult(text=text)


def _handle_image(msg, pending_confirmations, pending_messages, processed_media_ids, pending_images, **_kw) -> MediaResult:
    phone = msg.phone
    media_key = msg.media_id or msg.message_id
    caption = msg.caption or ""

    image_bytes = _download_media(msg)
    if not image_bytes:
        return MediaResult(
            text="[Image received]\n\nI received your image but couldn't download it. "
                 "Please try sending it again, or type your query so I can help!"
        )

    # Dedup
    if phone not in processed_media_ids:
        processed_media_ids[phone] = set()

    if media_key in processed_media_ids[phone]:
        logger.info("Skipping image re-analysis for already processed media %s from %s", media_key, phone)
        return MediaResult(text=caption if caption else "[Repeated image received]")
    processed_media_ids[phone].add(media_key)

    # Save to disk + base64
    image_filename = _bot.save_image_to_disk(image_bytes, phone)
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    image_data = {"filename": image_filename, "base64": image_base64}
    pending_images[phone] = image_data
    logger.info("Saved image for %s: %s", phone, image_filename)

    # Analyse
    analysis = _bot.analyze_image(image_bytes)
    if not analysis or not analysis.strip():
        return MediaResult(
            text="[Image received]\n\nI received your image but couldn't analyze it. "
                 "Please send a clear photo of the gemstone (or certificate/screenshot), "
                 "or type your query so I can help!",
            pending_image_data=image_data,
        )

    # Classify
    classification = classify_image_analysis(analysis, _bot.extract_gemstone_type)

    # Gemstone → ask for confirmation (unless jewelry)
    if classification.category == ImageCategory.GEMSTONE and classification.gemstone_type:
        return _start_gemstone_confirmation(
            phone=phone,
            gemstone_type=classification.gemstone_type,
            analysis=analysis,
            caption=caption,
            source=msg.source,
            pending_confirmations=pending_confirmations,
            pending_messages=pending_messages,
            pending_image_data=image_data,
        )

    # Everything else — format and return
    text = format_classified_image(classification, caption=caption or None)
    return MediaResult(text=text, pending_image_data=image_data)


def _handle_audio(msg, **_kw) -> MediaResult:
    audio_bytes = _download_media(msg)
    if not audio_bytes:
        return MediaResult(
            text="[Voice note received]\n\nI heard your message but couldn't "
                 "transcribe it clearly. Could you please type a short message?"
        )

    transcript = _bot.transcribe_audio(audio_bytes)
    if not transcript:
        return MediaResult(
            text="[Voice note received]\n\nI heard your message but couldn't "
                 "transcribe it clearly. Could you please type a short message "
                 "(gemstone name, budget, and purpose), or send a clear image/screenshot?"
        )

    # Green API: extract intent markers from noisy transcription
    if msg.source == WebhookSource.GREEN:
        intent = _bot.extract_intent_from_noisy_transcription(transcript)
        logger.info("Voice intent extracted: %s", intent)
        intent_markers = []
        if intent.get("gemstone"):
            intent_markers.append(f"Gemstone mentioned: {intent['gemstone']}")
        if intent.get("budget_mentioned"):
            intent_markers.append("Budget/price mentioned")
        if intent.get("price_query"):
            intent_markers.append("Asking about price")
        intent_str = " | ".join(intent_markers) if intent_markers else "General inquiry"
        return MediaResult(text=f"[Voice Message - Intent: {intent_str}]\n{transcript}")

    # Meta: simpler tag
    return MediaResult(text=f"[Voice Message] {transcript}")


def _handle_video(msg, **_kw) -> MediaResult:
    caption = msg.caption or ""
    video_bytes = _download_media(msg)

    text = None
    if video_bytes:
        frame = _bot.extract_first_video_frame(video_bytes)
        if frame:
            analysis = _bot.analyze_image(frame)
            if analysis:
                caption_suffix = f"\nUser Caption: {caption}" if caption else ""
                text = f"[Video Frame Analysis]\n{analysis}{caption_suffix}"

    if not text:
        if caption:
            text = (
                f"[Video received]\nCaption: {caption}\n\n"
                "If you can, please send a clear photo/screenshot of the gemstone "
                "(or the certificate) for accurate help."
            )
        else:
            text = (
                "[Video received]\n\nPlease send a clear photo/screenshot of "
                "the gemstone (or certificate) for accurate help."
            )

    return MediaResult(text=text)


def _handle_document(msg, processed_media_ids, **_kw) -> MediaResult:
    phone = msg.phone
    media_key = msg.media_id or msg.message_id
    filename = msg.filename or "document"
    mime_type = msg.mime_type or ""
    caption = msg.caption or ""

    doc_bytes = _download_media(msg)
    if not doc_bytes:
        return MediaResult(
            text=f"[Document received: {filename}]\n\nI couldn't download the document. "
                 "Please try sending it again, or describe what you need help with."
        )

    # Dedup
    if phone not in processed_media_ids:
        processed_media_ids[phone] = set()
    if media_key in processed_media_ids[phone]:
        return MediaResult(text=f"[Document: {filename}] - Already received")
    processed_media_ids[phone].add(media_key)

    analysis = _bot.analyze_document(doc_bytes, filename, mime_type)
    if analysis:
        text = analysis + (f"\n\nUser Caption: {caption}" if caption else "")
    else:
        text = (
            f"[Document received: {filename}]\n\nI received your document but "
            "couldn't analyze it. Please tell me what you'd like to know about it."
        )
    return MediaResult(text=text)


def _handle_sticker(msg, **_kw) -> MediaResult:
    sticker_bytes = _download_media(msg)
    text = None
    if sticker_bytes:
        analysis = _bot.analyze_image(sticker_bytes)
        if analysis:
            text = f"[Sticker Image Analysis]\n{analysis}"
    if not text:
        text = (
            "[Sticker received]\n\nIf you're sharing a gemstone photo, please resend "
            "it as an image (not sticker), or type your query so I can help."
        )
    return MediaResult(text=text)


def _handle_location(msg, **_kw) -> MediaResult:
    label = msg.location_name or msg.location_address or f"{msg.latitude}, {msg.longitude}"
    return MediaResult(
        text=f"[Location received: {label}]\n\nThanks for sharing your location. "
             "What gemstone are you interested in?"
    )


def _handle_reaction(msg, **_kw) -> MediaResult:
    logger.info("Reaction received from %s - ignoring", msg.phone)
    return MediaResult()


def _handle_unknown(msg, **_kw) -> MediaResult:
    logger.warning("Unknown message type %s from %s", msg.message_type, msg.phone)
    if msg.caption:
        return MediaResult(text=f"[{msg.message_type.value}]\n{msg.caption}")
    return MediaResult(
        text=f"[{msg.message_type.value} received]\n\nI received your message "
             "but couldn't process this type. Please send text, image, or document."
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _download_media(msg: IncomingMessage) -> Optional[bytes]:
    """Download media bytes — direct call to bot_core, zero indirection."""
    if msg.source == WebhookSource.META and msg.media_id:
        return _bot.download_whatsapp_media(msg.media_id)
    if msg.source == WebhookSource.GREEN and msg.download_url:
        return _bot.download_whatsapp_media(None, msg.download_url)
    return None


def _resolve_pending_confirmation(text, phone, pending_confirmations) -> MediaResult:
    """Handle a text message when a gemstone confirmation is pending."""
    from webhooks.confirmation import resolve_confirmation

    conf = pending_confirmations[phone]
    enriched = resolve_confirmation(
        reply_text=text,
        gemstone_name=conf["gemstone"],
        full_analysis=conf["full_analysis"],
        original_caption=conf.get("caption", ""),
    )
    del pending_confirmations[phone]
    return MediaResult(text=enriched)


def _start_gemstone_confirmation(
    phone, gemstone_type, analysis, caption, source,
    pending_confirmations, pending_messages, pending_image_data,
) -> MediaResult:
    """Store pending confirmation and send the localised prompt to the user.

    app4.py behaviour:
    - Meta: full i18n (10 languages) based on detect_user_language
    - Green: English only (is_ongoing logic still applies)
    """

    # app4.py: Meta stores only gemstone + analysis; Green also stores caption
    conf_data = {"gemstone": gemstone_type, "full_analysis": analysis}
    if source == WebhookSource.GREEN:
        conf_data["caption"] = caption
    pending_confirmations[phone] = conf_data

    # Clear merge queue — user must reply to confirmation first
    if phone in pending_messages:
        logger.info(
            "Clearing %d pending messages for %s - waiting for gemstone confirmation",
            len(pending_messages[phone]), phone,
        )
        pending_messages.pop(phone, None)

    # Build confirmation prompt
    history = _bot.load_history(phone)
    is_ongoing = len(history) > 2

    if source == WebhookSource.META:
        user_language = _bot.detect_user_language(history)
        confirmation_msg = build_confirmation_message(gemstone_type, user_language, is_ongoing)
    else:
        confirmation_msg = build_confirmation_message(gemstone_type, "en", is_ongoing)

    try:
        _bot.send_whatsapp_text(phone, confirmation_msg)

        # Persist to history so GPT knows we already greeted
        # app4.py: Meta stores NO caption in history; Green includes caption
        if source == WebhookSource.GREEN and caption:
            user_content = f"[Image of {gemstone_type}]\n\nUser Caption: {caption}"
        else:
            user_content = f"[Image of {gemstone_type}]"
        history.append({"role": "user", "content": user_content})
        history.append({"role": "assistant", "content": confirmation_msg})
        _bot.save_history(phone, history)
        logger.info("Added confirmation to conversation history for %s", phone)

        return MediaResult(skip_dispatch=True, pending_image_data=pending_image_data)

    except Exception as send_err:
        logger.error("Failed to send gemstone confirmation to %s: %s", phone, send_err)
        del pending_confirmations[phone]
        return MediaResult(
            text=f"[Image Analysis]\n{analysis}" + (f"\n\nUser Caption: {caption}" if caption else ""),
            pending_image_data=pending_image_data,
        )
