"""Unified message model and payload parsers for Meta & Green API webhooks.

Both WhatsApp Cloud API (Meta) and Green API send different JSON shapes.
This module normalises them into a single ``IncomingMessage`` so the rest
of the pipeline never cares which provider sent the webhook.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class MessageType(Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    DOCUMENT = "document"
    STICKER = "sticker"
    LOCATION = "location"
    REACTION = "reaction"
    EXTENDED_TEXT = "extended_text"
    QUOTED = "quoted"
    UNKNOWN = "unknown"


class WebhookSource(Enum):
    META = "meta"
    GREEN = "green"


# ---------------------------------------------------------------------------
# Unified message model
# ---------------------------------------------------------------------------

@dataclass(frozen=False)
class IncomingMessage:
    """Provider-agnostic representation of one inbound WhatsApp message."""

    phone: str
    message_id: str
    message_type: MessageType
    source: WebhookSource

    # Text content (only for text / extended_text / quoted types)
    text: Optional[str] = None

    # Media fields (image, audio, video, document, sticker)
    media_id: Optional[str] = None          # Meta: media object ID
    download_url: Optional[str] = None      # Green API: direct URL
    caption: Optional[str] = None
    filename: Optional[str] = None
    mime_type: Optional[str] = None

    # Location fields
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    location_address: Optional[str] = None

    # WhatsApp profile name (Meta provides via contacts array)
    wa_profile_name: Optional[str] = None

    # Raw timestamp from the provider
    timestamp: Optional[str] = None


# ---------------------------------------------------------------------------
# Meta Cloud API parser
# ---------------------------------------------------------------------------

_META_TYPE_MAP = {
    "text": MessageType.TEXT,
    "image": MessageType.IMAGE,
    "audio": MessageType.AUDIO,
    "video": MessageType.VIDEO,
    "document": MessageType.DOCUMENT,
    "sticker": MessageType.STICKER,
    "location": MessageType.LOCATION,
    "reaction": MessageType.REACTION,
}


def parse_meta_payload(data: dict) -> list[IncomingMessage]:
    """Parse a Meta WhatsApp Cloud API webhook payload.

    Returns a list of ``IncomingMessage`` — one per message in the payload.
    Returns an empty list when the payload contains no processable messages.
    """
    messages: list[IncomingMessage] = []

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            raw_messages = value.get("messages", [])

            # Extract WhatsApp profile name from contacts array
            contacts = value.get("contacts", [])
            wa_profile_name = ""
            if contacts:
                wa_profile_name = contacts[0].get("profile", {}).get("name", "")

            for msg in raw_messages:
                phone = msg.get("from")
                if not phone:
                    continue

                msg_type_str = msg.get("type", "")
                msg_type = _META_TYPE_MAP.get(msg_type_str, MessageType.UNKNOWN)

                incoming = IncomingMessage(
                    phone=phone,
                    message_id=msg.get("id", ""),
                    message_type=msg_type,
                    source=WebhookSource.META,
                    wa_profile_name=wa_profile_name or None,
                    timestamp=msg.get("timestamp"),
                )

                _fill_meta_fields(incoming, msg, msg_type)
                messages.append(incoming)

    return messages


def _fill_meta_fields(incoming: IncomingMessage, msg: dict, msg_type: MessageType) -> None:
    """Populate type-specific fields from a Meta message dict."""

    if msg_type == MessageType.TEXT:
        incoming.text = msg.get("text", {}).get("body", "").strip()

    elif msg_type == MessageType.IMAGE:
        img = msg.get("image", {})
        incoming.media_id = img.get("id")
        incoming.caption = img.get("caption", "").strip() or None

    elif msg_type == MessageType.AUDIO:
        incoming.media_id = msg.get("audio", {}).get("id")

    elif msg_type == MessageType.VIDEO:
        vid = msg.get("video", {})
        incoming.media_id = vid.get("id")
        incoming.caption = vid.get("caption", "").strip() or None

    elif msg_type == MessageType.DOCUMENT:
        doc = msg.get("document", {})
        incoming.media_id = doc.get("id")
        incoming.filename = doc.get("filename", "document")
        incoming.mime_type = doc.get("mime_type", "")
        incoming.caption = doc.get("caption", "").strip() or None

    elif msg_type == MessageType.STICKER:
        incoming.media_id = msg.get("sticker", {}).get("id")

    elif msg_type == MessageType.LOCATION:
        loc = msg.get("location", {})
        incoming.latitude = loc.get("latitude")
        incoming.longitude = loc.get("longitude")
        incoming.location_name = loc.get("name", "")
        incoming.location_address = loc.get("address", "")


# ---------------------------------------------------------------------------
# Green API parser
# ---------------------------------------------------------------------------

_GREEN_TYPE_MAP = {
    "textMessage": MessageType.TEXT,
    "imageMessage": MessageType.IMAGE,
    "audioMessage": MessageType.AUDIO,
    "videoMessage": MessageType.VIDEO,
    "documentMessage": MessageType.DOCUMENT,
    "stickerMessage": MessageType.STICKER,
    "locationMessage": MessageType.LOCATION,
    "reactionMessage": MessageType.REACTION,
    "extendedTextMessage": MessageType.EXTENDED_TEXT,
    "quotedMessage": MessageType.QUOTED,
}


def parse_green_payload(data: dict) -> Optional[IncomingMessage]:
    """Parse a Green API webhook payload.

    Returns a single ``IncomingMessage`` or ``None`` when the payload is not
    a processable incoming message (e.g. outgoing, status update, etc.).
    """
    type_webhook = data.get("typeWebhook")
    if type_webhook != "incomingMessageReceived":
        logger.debug("[GREEN] Ignoring webhook type: %s", type_webhook)
        return None

    sender_data = data.get("senderData", {})
    message_data = data.get("messageData", {})

    chat_id = sender_data.get("chatId", "")
    phone = chat_id.replace("@c.us", "").replace("@g.us", "")
    if not phone:
        return None

    sender_name = sender_data.get("senderName", "")
    type_message = message_data.get("typeMessage", "")
    msg_type = _GREEN_TYPE_MAP.get(type_message, MessageType.UNKNOWN)

    incoming = IncomingMessage(
        phone=phone,
        message_id=data.get("idMessage", ""),
        message_type=msg_type,
        source=WebhookSource.GREEN,
        wa_profile_name=sender_name or None,
        timestamp=str(data.get("timestamp", "")),
    )

    _fill_green_fields(incoming, message_data, msg_type)
    return incoming


def _fill_green_fields(incoming: IncomingMessage, message_data: dict, msg_type: MessageType) -> None:
    """Populate type-specific fields from a Green API messageData dict."""

    # Green API stores most media in fileMessageData
    file_data = message_data.get("fileMessageData", {})

    if msg_type == MessageType.TEXT:
        incoming.text = (
            message_data.get("textMessageData", {}).get("textMessage", "").strip()
        )

    elif msg_type in (MessageType.EXTENDED_TEXT, MessageType.QUOTED):
        ext = message_data.get("extendedTextMessageData", {})
        incoming.text = ext.get("text", "").strip()

    elif msg_type == MessageType.IMAGE:
        image_data = message_data.get("imageMessageData", file_data)
        incoming.download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
        incoming.caption = (
            file_data.get("caption", "").strip()
            or image_data.get("caption", "").strip()
            or message_data.get("caption", "").strip()
            or None
        )

    elif msg_type == MessageType.AUDIO:
        incoming.download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")

    elif msg_type == MessageType.VIDEO:
        incoming.download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
        incoming.caption = (
            file_data.get("caption", "").strip()
            or message_data.get("caption", "").strip()
            or None
        )

    elif msg_type == MessageType.DOCUMENT:
        doc_data = message_data.get("documentMessageData", file_data)
        incoming.download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")
        incoming.filename = (
            file_data.get("fileName")
            or doc_data.get("fileName")
            or message_data.get("fileName", "document")
        )
        incoming.caption = (
            file_data.get("caption", "").strip()
            or doc_data.get("caption", "").strip()
            or None
        )
        # Derive mime_type from filename for Green API
        fname_lower = (incoming.filename or "").lower()
        if fname_lower.endswith(".pdf"):
            incoming.mime_type = "application/pdf"
        elif fname_lower.endswith((".jpg", ".jpeg")):
            incoming.mime_type = "image/jpeg"
        elif fname_lower.endswith(".png"):
            incoming.mime_type = "image/png"

    elif msg_type == MessageType.STICKER:
        incoming.download_url = file_data.get("downloadUrl") or message_data.get("downloadUrl")

    elif msg_type == MessageType.LOCATION:
        loc = message_data.get("locationMessageData", {})
        incoming.latitude = loc.get("latitude")
        incoming.longitude = loc.get("longitude")
        incoming.location_name = loc.get("nameLocation", "")
        incoming.location_address = loc.get("address", "")

    elif msg_type == MessageType.UNKNOWN and "Message" in message_data.get("typeMessage", ""):
        # Unknown but message-like — try to salvage a caption
        incoming.caption = message_data.get("caption", "").strip() or None
