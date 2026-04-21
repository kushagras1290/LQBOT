"""ExoML response builders for every step of the call-verification IVR flow.

All customer data is XML-escaped before insertion into TTS text.
Budget values are formatted as natural Indian English for TTS clarity.
"""
from __future__ import annotations

import re
from xml.sax.saxutils import escape

from .models import LeadData

_VOICE = "woman"
_LANGUAGE = "en-IN"
_GATHER_MAIN_TIMEOUT  = "12"
_GATHER_FIELD_TIMEOUT = "10"
_RECORD_MAX_LENGTH    = "20"

_XML_HEADER = '<?xml version="1.0" encoding="UTF-8"?>'


def _say(text: str) -> str:
    return (
        f'<Say voice="{_VOICE}" language="{_LANGUAGE}">'
        f"{escape(text)}"
        f"</Say>"
    )


def _gather(action_url: str, num_digits: int, timeout: str, inner_say: str) -> str:
    safe_url = escape(action_url)
    return (
        f'<Gather action="{safe_url}" numDigits="{num_digits}" '
        f'timeout="{timeout}" finishOnKey="">'
        f"{inner_say}"
        f"</Gather>"
    )


def _redirect(url: str) -> str:
    return f'<Redirect method="POST">{escape(url)}</Redirect>'


def _record(action_url: str) -> str:
    safe_url = escape(action_url)
    return (
        f'<Record action="{safe_url}" maxLength="{_RECORD_MAX_LENGTH}" '
        f'finishOnKey="#" playBeep="true" trim="trim-silence"/>'
    )


def _response(*elements: str) -> str:
    body = "\n  ".join(elements)
    return f"{_XML_HEADER}\n<Response>\n  {body}\n</Response>"


def _format_budget(raw: str) -> str:
    digits_only = re.sub(r"[^\d.]", "", raw)
    if not digits_only:
        return raw
    try:
        amount = float(digits_only)
    except ValueError:
        return raw

    if amount >= 10_00_000:
        return f"{amount / 1_00_000:.1f} lakh rupees"
    if amount >= 1_00_000:
        return f"{amount / 1_00_000:.2g} lakh rupees"
    if amount >= 1_000:
        return f"{int(amount):,} rupees"
    return f"{int(amount)} rupees"


def build_intro_exoml(lead: LeadData, gather_url: str, retry_url: str) -> str:
    budget_spoken = _format_budget(lead.budget) if lead.budget.strip() else "not specified"
    intro_text = (
        f"Hello {lead.customer_name}, this is GemPundit calling to confirm "
        f"your enquiry details. "
        f"You have asked for a {lead.gemstone} of {lead.carat_weight} carats, "
        f"with a budget of {budget_spoken}, "
        f"for {lead.purpose}. "
        f"Press 1 to confirm all details are correct. "
        f"Press 2 if any detail needs to be corrected."
    )
    return _response(
        _gather(gather_url, 1, _GATHER_MAIN_TIMEOUT, _say(intro_text)),
        _redirect(retry_url),
    )


def build_intro_retry_exoml(gather_url: str) -> str:
    retry_text = (
        "Sorry, we did not receive your input. "
        "Press 1 to confirm your details are correct. "
        "Press 2 if any detail needs correction."
    )
    fallthrough_text = (
        "We were unable to capture your confirmation. "
        "Our expert team will contact you shortly."
    )
    return _response(
        _gather(gather_url, 1, _GATHER_MAIN_TIMEOUT, _say(retry_text)),
        _say(fallthrough_text),
        "<Hangup/>",
    )


def build_confirmed_exoml(customer_name: str) -> str:
    text = (
        f"Thank you, {customer_name}. All your details have been confirmed. "
        "Our expert team will contact you shortly to assist with your order. "
        "Have a great day. Goodbye."
    )
    return _response(_say(text), "<Hangup/>")


def build_redirect_exoml(url: str) -> str:
    return _response(_redirect(url))


def build_field_confirm_exoml(
    field_name: str,
    field_value: str,
    result_url: str,
    timeout_url: str,
) -> str:
    text = (
        f"Is {field_name} {field_value} correct? "
        "Press 1 for yes. Press 2 to provide a correction."
    )
    return _response(
        _gather(result_url, 1, _GATHER_FIELD_TIMEOUT, _say(text)),
        _redirect(timeout_url),
    )


def build_record_correction_exoml(field_name: str, recording_done_url: str) -> str:
    prompt_text = (
        f"Please state the correct {field_name} after the beep. "
        "Press hash when you are done."
    )
    return _response(
        _say(prompt_text),
        _record(recording_done_url),
    )


def build_completion_exoml(has_corrections: bool, customer_name: str) -> str:
    if has_corrections:
        text = (
            f"Thank you, {customer_name}. We have noted your corrections. "
            "Our expert team will review them and contact you shortly "
            "with the updated details. Have a great day. Goodbye."
        )
    else:
        text = (
            f"Thank you, {customer_name}. All your details have been verified. "
            "Our expert team will contact you shortly. Have a great day. Goodbye."
        )
    return _response(_say(text), "<Hangup/>")


def build_manual_review_exoml() -> str:
    text = (
        "We were unable to confirm your details at this time. "
        "Our expert team will contact you shortly. "
        "Have a great day. Goodbye."
    )
    return _response(_say(text), "<Hangup/>")


def build_error_exoml() -> str:
    text = (
        "We encountered a technical issue. "
        "Our team will contact you shortly. Goodbye."
    )
    return _response(_say(text), "<Hangup/>")
