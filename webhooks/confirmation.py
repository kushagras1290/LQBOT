"""Gemstone confirmation flow — pending state + i18n messages.

When a user sends an image of a loose gemstone, the bot identifies it and
asks "Is this a *Ruby*? Yes/No?" before proceeding.  This module owns:

1. The confirmation prompt templates (all supported languages).
2. Resolution of the user's reply (yes / no / implicit-yes).
3. Building the enriched text that gets fed into the GPT pipeline.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# User reply classification
# ---------------------------------------------------------------------------

class ConfirmationReply(Enum):
    CONFIRMED = "confirmed"
    CORRECTED = "corrected"
    IMPLICIT_YES = "implicit_yes"       # User sent unrelated text → treat as confirmed


_POSITIVE_WORDS = frozenset([
    "yes", "yeah", "yep", "correct", "right", "exactly",
    "yup", "sure", "ok", "okay", "ha", "haan",
])

_NEGATIVE_WORDS = frozenset([
    "no", "nope", "not", "nah", "wrong", "different", "actually", "it's",
])


def classify_confirmation_reply(text: str) -> ConfirmationReply:
    """Decide whether the user's text confirms, corrects, or implicitly confirms."""
    text_lower = text.lower()
    if any(w in text_lower for w in _POSITIVE_WORDS):
        return ConfirmationReply.CONFIRMED
    if any(w in text_lower for w in _NEGATIVE_WORDS):
        return ConfirmationReply.CORRECTED
    return ConfirmationReply.IMPLICIT_YES


# ---------------------------------------------------------------------------
# Resolve a pending confirmation into enriched text for GPT
# ---------------------------------------------------------------------------

def resolve_confirmation(
    reply_text: str,
    gemstone_name: str,
    full_analysis: str,
    original_caption: str = "",
) -> str:
    """Given the user's reply and the pending confirmation data, return the
    enriched text string that should be sent into the GPT pipeline.
    """
    reply = classify_confirmation_reply(reply_text)
    caption_note = f"\n\n[User's Original Caption with Image:] {original_caption}" if original_caption else ""

    if reply == ConfirmationReply.CONFIRMED:
        logger.info("User confirmed gemstone: %s", gemstone_name)
        return f"[Image Analysis - Confirmed {gemstone_name}]\n{full_analysis}{caption_note}"

    if reply == ConfirmationReply.CORRECTED:
        logger.info("User corrected gemstone identification (was %s)", gemstone_name)
        return (
            f"[User Correction - Not {gemstone_name}]\n"
            f"User says: {reply_text}\n\n"
            f"Original analysis was: {full_analysis}{caption_note}"
        )

    # IMPLICIT_YES — user sent something unrelated; treat image as confirmed
    logger.info("Treating reply as implicit confirmation for %s", gemstone_name)
    return (
        f"[Image Analysis - Confirmed {gemstone_name}]\n"
        f"{full_analysis}{caption_note}\n\n"
        f"[User also asked:] {reply_text}"
    )


# ---------------------------------------------------------------------------
# i18n confirmation prompt
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _ConfirmationTemplate:
    ongoing: str    # Template when conversation already in progress
    greeting: str   # Template for first interaction (includes greeting)


# {gemstone} is the placeholder for the gemstone name
_CONFIRMATION_TEMPLATES: dict[str, _ConfirmationTemplate] = {
    "ru": _ConfirmationTemplate(
        ongoing="Вижу, вы отправили изображение камня. Похоже, это *{gemstone}*.\n\nВерно?",
        greeting="Привет, я Ананья из GemPundit.\n\nВижу, вы отправили изображение камня. Похоже, это *{gemstone}*.\n\nВерно?",
    ),
    "hinglish": _ConfirmationTemplate(
        ongoing="Aapne ek stone ki photo bheji hai. Yeh *{gemstone}* jaisa dikhta hai.\n\nKya yeh sahi hai?",
        greeting="Namaste, main GemPundit se Ananya hoon.\n\nMain dekh sakti hoon aapne ek stone ki photo bheji hai. Yeh *{gemstone}* jaisa dikhta hai.\n\nKya yeh sahi hai?",
    ),
    "hi": _ConfirmationTemplate(
        ongoing="आपने एक रत्न की तस्वीर भेजी है। यह *{gemstone}* जैसा दिखता है।\n\nक्या यह सही है?",
        greeting="नमस्ते, मैं GemPundit से अनन्या हूँ।\n\nमैं देख सकती हूँ कि आपने एक रत्न की तस्वीर भेजी है। यह *{gemstone}* जैसा दिखता है।\n\nक्या यह सही है?",
    ),
    "ar": _ConfirmationTemplate(
        ongoing="أرى أنك أرسلت صورة لحجر كريم. يبدو أنه *{gemstone}*.\n\nهل هذا صحيح؟",
        greeting="مرحباً، أنا أنانيا من GemPundit.\n\nأرى أنك أرسلت صورة لحجر كريم. يبدو أنه *{gemstone}*.\n\nهل هذا صحيح؟",
    ),
    "zh": _ConfirmationTemplate(
        ongoing="我看到您发送了一张宝石图片。看起来像是*{gemstone}*。\n\n对吗？",
        greeting="您好，我是GemPundit的Ananya。\n\n我看到您发送了一张宝石图片。看起来像是*{gemstone}*。\n\n对吗？",
    ),
    "es": _ConfirmationTemplate(
        ongoing="Veo que has enviado una imagen de una gema. Parece ser *{gemstone}*.\n\n¿Es correcto?",
        greeting="Hola, soy Ananya de GemPundit.\n\nVeo que has enviado una imagen de una gema. Parece ser *{gemstone}*.\n\n¿Es correcto?",
    ),
    "fr": _ConfirmationTemplate(
        ongoing="Je vois que vous avez envoyé une image d'une pierre précieuse. Cela ressemble à *{gemstone}*.\n\nEst-ce correct?",
        greeting="Bonjour, je suis Ananya de GemPundit.\n\nJe vois que vous avez envoyé une image d'une pierre précieuse. Cela ressemble à *{gemstone}*.\n\nEst-ce correct?",
    ),
    "pt": _ConfirmationTemplate(
        ongoing="Vejo que você enviou uma imagem de uma pedra preciosa. Parece ser *{gemstone}*.\n\nEstá correto?",
        greeting="Olá, sou Ananya da GemPundit.\n\nVejo que você enviou uma imagem de uma pedra preciosa. Parece ser *{gemstone}*.\n\nEstá correto?",
    ),
    "de": _ConfirmationTemplate(
        ongoing="Ich sehe, dass Sie ein Bild eines Edelsteins gesendet haben. Es sieht aus wie *{gemstone}*.\n\nIst das richtig?",
        greeting="Hallo, ich bin Ananya von GemPundit.\n\nIch sehe, dass Sie ein Bild eines Edelsteins gesendet haben. Es sieht aus wie *{gemstone}*.\n\nIst das richtig?",
    ),
    "it": _ConfirmationTemplate(
        ongoing="Vedo che hai inviato un'immagine di una pietra preziosa. Sembra essere *{gemstone}*.\n\nÈ corretto?",
        greeting="Ciao, sono Ananya di GemPundit.\n\nVedo che hai inviato un'immagine di una pietra preziosa. Sembra essere *{gemstone}*.\n\nÈ corretto?",
    ),
    # English is the default fallback
    "en": _ConfirmationTemplate(
        ongoing="I can see you've sent an image of a gemstone. It looks like a *{gemstone}*.\n\nIs that correct?",
        greeting="Hello, I'm Ananya from GemPundit.\n\nI can see you've sent an image of a gemstone. It looks like a *{gemstone}*.\n\nIs that correct?",
    ),
}


def build_confirmation_message(
    gemstone_type: str,
    user_language: str,
    is_ongoing: bool,
) -> str:
    """Return the localised confirmation prompt for the identified gemstone.

    Parameters
    ----------
    gemstone_type:
        The name the vision model identified (e.g. "Ruby", "Blue Sapphire").
    user_language:
        Language code from ``detect_user_language`` (e.g. "en", "hi", "ru").
    is_ongoing:
        True when the conversation already has >2 messages (skip greeting).
    """
    template = _CONFIRMATION_TEMPLATES.get(user_language, _CONFIRMATION_TEMPLATES["en"])
    fmt = template.ongoing if is_ongoing else template.greeting
    return fmt.format(gemstone=gemstone_type)
