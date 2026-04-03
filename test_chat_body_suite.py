from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import string
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch


ROOT_DIR = Path(__file__).resolve().parent
APP_PATH = ROOT_DIR / "app.py"
RESULTS_PATH = ROOT_DIR / "logs" / "test_chat_body_suite_results.json"
REMOTE_ADDR = "127.0.0.1"
SUITE_DATE = "03APR2026"

EXPECTED_CATEGORY_COUNTS = {
    "weird_corner_case": 200,
    "genuine_lead": 150,
    "bad_to_okay": 150,
}

INDIA_COUNTRY_INFO = {
    "country": "India",
    "country_code": "IN",
    "currency_code": "INR",
    "timezone": "Asia/Kolkata",
}

NAMES = [
    "Aarav",
    "Diya",
    "Kabir",
    "Meera",
    "Rohan",
    "Anika",
    "Vikram",
    "Tara",
    "Arjun",
    "Ira",
    "Karan",
    "Naina",
    "Dev",
    "Sana",
    "Yash",
]

GEMSTONES = [
    "Blue Sapphire",
    "Yellow Sapphire",
    "Ruby",
    "Emerald",
    "Red Coral",
    "Pearl",
    "Hessonite",
    "Cat's Eye",
    "Amethyst",
    "Citrine",
]

JEWELRY_TYPES = ["Ring", "Pendant", "Earrings", "Bracelet", "Necklace"]
METALS = ["Yellow Gold", "White Gold", "Rose Gold", "Silver", "Platinum"]
CARAT_LABELS = [
    "1.75 carat",
    "2.10 carat",
    "2.50 carat",
    "3.25 carat",
    "4.00 carat",
    "5.25 carat",
]


@dataclass
class ConversationStep:
    message: str
    model_reply: str | None = None
    expect_model_call: bool = True


@dataclass
class ChatBodyTestCase:
    category: str
    description: str
    steps: list[ConversationStep]
    expected_lead_type: str | None
    expected_decision_contains: str | None = None
    expected_reply_contains: list[str] = field(default_factory=list)
    expect_json_hidden: bool = True
    expect_followup_suppressed: bool = False
    seed_history: list[dict[str, str]] = field(default_factory=list)
    case_id: str = ""


@dataclass
class CaseResult:
    case_id: str
    category: str
    description: str
    passed: bool
    failures: list[str]
    status_code: int
    response_status: str
    model_calls: int
    assistant_reply: str
    logged_lead_type: str | None
    logged_decision: str | None


def money(amount: int) -> str:
    return f"Rs {amount:,}"


def base36(value: int) -> str:
    alphabet = string.digits + string.ascii_uppercase
    if value == 0:
        return "0"
    current = value
    result = []
    while current:
        current, remainder = divmod(current, 36)
        result.append(alphabet[remainder])
    return "".join(reversed(result))


def ticket(prefix: int) -> str:
    return f"GP-{SUITE_DATE}-{base36(prefix).zfill(6)}"


def choose(items: list[str], index: int, offset: int = 0) -> str:
    return items[(index + offset) % len(items)]


def make_qualified_payload(
    *,
    serial: int,
    name: str,
    gemstone: str,
    carat: str,
    budget_inr: int,
    purpose: str,
    decision: str = "Qualified",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "Unique Ticket ID": ticket(serial),
        "Qualification Decision": decision,
        "Customer Name": name,
        "Gemstone": gemstone,
        "Carat Weight": carat,
        "Budget": money(budget_inr),
        "Purpose": purpose,
        "User Currency": "INR",
    }
    if extra:
        payload.update(extra)
    return payload


def make_jewelry_payload(
    *,
    serial: int,
    name: str,
    gemstone: str,
    carat: str,
    gemstone_budget: int,
    jewellery_budget: int,
    jewelry_type: str,
    metal: str,
    decision: str = "Qualified",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    gold_purity = choose(["14K", "18K"], serial) if "Gold" in metal else "N/A"
    payload: dict[str, Any] = {
        "Unique Ticket ID": ticket(serial),
        "Qualification Decision": decision,
        "Customer Name": name,
        "Gemstone": gemstone,
        "Carat Weight": carat,
        "Budget": money(gemstone_budget),
        "Gemstone Budget": money(gemstone_budget),
        "Jewellery Budget": money(jewellery_budget),
        "Purpose": "Jewelry",
        "Jewelry Type": jewelry_type,
        "Metal Preference": metal,
        "Gold Purity": gold_purity,
        "User Currency": "INR",
    }
    if extra:
        payload.update(extra)
    return payload


def make_disqualified_payload(
    *,
    serial: int,
    name: str,
    gemstone: str,
    carat: str,
    budget_inr: int,
    reason: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "Unique Ticket ID": ticket(serial),
        "Qualification Decision": "Disqualified",
        "Customer Name": name,
        "Gemstone": gemstone,
        "Carat Weight": carat,
        "Budget": money(budget_inr),
        "Disqualification Reason": reason,
        "Conversation Summary": f"{name} asked for {gemstone} {carat} in {money(budget_inr)}.",
        "User Currency": "INR",
    }
    if extra:
        payload.update(extra)
    return payload


def response_with_json(text: str, payload: dict[str, Any], style: int = 0) -> str:
    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    style_index = style % 5
    if style_index == 0:
        return f"{text}\n\n{json_text}"
    if style_index == 1:
        return f"```json\n{json_text}\n```\n\n{text}"
    if style_index == 2:
        return f"Here are the details for your reference:\n{text}\n\n{json_text}"
    if style_index == 3:
        return f"{text}\n\nQualification JSON:\n{json_text}"
    return f"{json_text}\n\n{text}"


def qualified_reply(payload: dict[str, Any], style: int = 0) -> str:
    return response_with_json(
        "Thanks. I've noted the basics. Our gemstone expert will contact you shortly.",
        payload,
        style=style,
    )


def disqualified_reply(payload: dict[str, Any], style: int = 0) -> str:
    return response_with_json(
        "Thank you for reaching out. This does not look like a fit for our sales team.",
        payload,
        style=style,
    )


def custom_design_reply(payload: dict[str, Any], style: int = 0) -> str:
    return response_with_json(
        "Thanks. This needs manual design review, and our expert team will contact you shortly.",
        payload,
        style=style,
    )


def astro_session_reply(payload: dict[str, Any], style: int = 0) -> str:
    return response_with_json(
        "Thanks. I'll connect you with our astrologer shortly.",
        payload,
        style=style,
    )


def followup_reply(gem_hint: str = "gemstone") -> str:
    return (
        f"I can help with that. Which {gem_hint} are you considering, "
        "and what budget range should I work with?"
    )


def budget_misfire_reply(
    *,
    serial: int,
    name: str,
    gemstone: str,
    carat: str,
    budget_inr: int,
    style: int = 0,
) -> str:
    payload = make_disqualified_payload(
        serial=serial,
        name=name,
        gemstone=gemstone,
        carat=carat,
        budget_inr=budget_inr,
        reason="Budget unrealistic after education",
    )
    return disqualified_reply(payload, style=style)


def generate_genuine_cases() -> list[ChatBodyTestCase]:
    cases: list[ChatBodyTestCase] = []

    for variant_index, name in enumerate(NAMES):
        for pattern_index in range(10):
            serial = len(cases) + 1
            gemstone = choose(GEMSTONES, variant_index, pattern_index)
            carat = choose(CARAT_LABELS, variant_index, pattern_index)
            budget = 18000 + ((variant_index * 10) + pattern_index) * 3500
            jewelry_budget = budget + 24000 + (pattern_index * 1800)
            metal = choose(METALS, variant_index, pattern_index)

            if pattern_index == 0:
                message = (
                    f"Hi, I want a natural {gemstone} around {carat} for astrological use. "
                    f"Budget is {money(budget)}. My name is {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=budget,
                    purpose="Astrological",
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 1:
                message = (
                    f"Need a certified {gemstone} about {carat} for a gift pendant. "
                    f"My budget is {money(budget)} and I'm {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=budget,
                    purpose="Jewelry",
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 2:
                message = (
                    f"Looking for a {gemstone} ring in {metal}, around {carat}. "
                    f"Gemstone budget {money(budget)} and ring budget {money(jewelry_budget)}. "
                    f"Name {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Ring",
                    metal=metal,
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 3:
                message = (
                    f"I need a {gemstone} pendant for daily wear, roughly {carat}. "
                    f"Stone budget {money(budget)} and pendant budget {money(jewelry_budget)}. "
                    f"My name is {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Pendant",
                    metal=metal,
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 4:
                message = (
                    f"Need matching {gemstone} earrings, around {carat} per stone. "
                    f"Gemstone budget {money(budget)} and earrings budget {money(jewelry_budget)}. "
                    f"I am {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Earrings",
                    metal=metal,
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 5:
                message = (
                    f"I want a {gemstone} bracelet in {metal}, near {carat}. "
                    f"Gemstone budget {money(budget)} and bracelet budget {money(jewelry_budget)}. "
                    f"Customer name {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Bracelet",
                    metal=metal,
                )
                reply = qualified_reply(payload)
                decision = "Qualified"
                fragment = "gemstone expert"
            elif pattern_index == 6:
                message = (
                    f"Can you make a custom {gemstone} engagement ring around {carat}? "
                    f"My stone budget is {money(budget)} and ring budget is {money(jewelry_budget)}. "
                    f"I am {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Ring",
                    metal=metal,
                    decision="Qualified - Custom Design",
                    extra={"Custom Order": True},
                )
                reply = custom_design_reply(payload)
                decision = "Qualified - Custom Design"
                fragment = "manual design review"
            elif pattern_index == 7:
                navratna_set = choose(
                    ["4.5 MM Classic", "5.0 MM Royal", "5.5 MM Luxury"],
                    variant_index,
                    pattern_index,
                )
                message = (
                    f"I want a pre-sorted Navratna set, preferably {navratna_set}, "
                    f"budget {money(budget)}. My name is {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone="Navratna (Pre-sorted Set)",
                    carat="N/A",
                    budget_inr=budget,
                    purpose="Astrological",
                    decision="Qualified - Navratna Set",
                    extra={
                        "Navratna Type": "Pre-sorted Set",
                        "Navratna Set": navratna_set,
                    },
                )
                reply = qualified_reply(payload)
                decision = "Qualified - Navratna Set"
                fragment = "gemstone expert"
            elif pattern_index == 8:
                message = (
                    f"I want individual Navratna stones for a ring. Total budget {money(budget)}. "
                    f"Please note my name is {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone="Navratna (Individual Stones)",
                    carat="Mixed Sizes",
                    budget_inr=budget,
                    purpose="Astrological",
                    decision="Qualified - Navratna Individual",
                    extra={"Navratna Type": "Individual Stones"},
                )
                reply = qualified_reply(payload)
                decision = "Qualified - Navratna Individual"
                fragment = "gemstone expert"
            else:
                message = (
                    f"I want an astro recommendation session. Date of birth 14-09-1993, "
                    f"time 08:40 PM, place Jaipur. My name is {name}."
                )
                payload = {
                    "Unique Ticket ID": ticket(serial),
                    "Qualification Decision": "Astro Session",
                    "Customer Name": name,
                    "Purpose": "Free Astro Session",
                    "Date of Birth": "14-09-1993",
                    "Time of Birth": "08:40 PM",
                    "Place of Birth": "Jaipur",
                    "User Currency": "INR",
                }
                reply = astro_session_reply(payload)
                decision = "Astro Session"
                fragment = "astrologer"

            cases.append(
                ChatBodyTestCase(
                    category="genuine_lead",
                    description=f"Pattern {pattern_index + 1} genuine lead for {name}",
                    steps=[ConversationStep(message=message, model_reply=reply)],
                    expected_lead_type="qualified",
                    expected_decision_contains=decision,
                    expected_reply_contains=[fragment],
                )
            )

    return cases


def generate_bad_to_okay_cases() -> list[ChatBodyTestCase]:
    cases: list[ChatBodyTestCase] = []

    for variant_index, name in enumerate(NAMES):
        for pattern_index in range(10):
            serial = len(cases) + 1000
            gemstone = choose(GEMSTONES, variant_index, pattern_index)
            carat = choose(CARAT_LABELS, variant_index, pattern_index)
            low_budget = 1200 + ((variant_index + pattern_index) * 250)
            usable_budget = 16000 + ((variant_index + pattern_index) * 1700)

            if pattern_index == 0:
                message = (
                    f"What is your price for {gemstone} {carat}? "
                    "I'm only comparing three vendors today."
                )
                payload = make_disqualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=low_budget,
                    reason="Price comparison only",
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Price comparison only for {gemstone}",
                        steps=[ConversationStep(message=message, model_reply=disqualified_reply(payload))],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Disqualified",
                        expected_reply_contains=["does not look like a fit"],
                    )
                )
            elif pattern_index == 1:
                message = (
                    f"I need a natural {gemstone} {carat} in only {money(low_budget)}. "
                    "No alternatives, no treatment, final budget."
                )
                payload = make_disqualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=low_budget,
                    reason="Budget below minimum qualifying threshold after nudge",
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Clearly impossible budget for {gemstone}",
                        steps=[ConversationStep(message=message, model_reply=disqualified_reply(payload))],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Disqualified",
                        expected_reply_contains=["does not look like a fit"],
                    )
                )
            elif pattern_index == 2:
                message = f"I want to sell my {gemstone}. Are you buying from me?"
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Customer wants to sell {gemstone}",
                        steps=[ConversationStep(message=message, model_reply=None, expect_model_call=False)],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Disqualified",
                        expected_reply_contains=["don't purchase gemstones from individuals"],
                    )
                )
            elif pattern_index == 3:
                message = (
                    "I already bought from you, received the wrong product, and want my refund now."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description="Existing order support ticket",
                        steps=[ConversationStep(message=message, model_reply=None, expect_model_call=False)],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Support Ticket - Not Sales",
                        expected_reply_contains=["support team"],
                    )
                )
            elif pattern_index == 4:
                message = f"Yes, we are a wholesale supplier for {gemstone} and calibrated parcels."
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Supplier clarification response for {gemstone}",
                        steps=[ConversationStep(message=message, model_reply=None, expect_model_call=False)],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Disqualified",
                        expected_reply_contains=["procurement team"],
                        seed_history=[
                            {
                                "role": "user",
                                "content": "[SUPPLIER_INQUIRY_POSSIBLE]\nBulk parcel lots and wholesale stock.",
                            }
                        ],
                    )
                )
            elif pattern_index == 5:
                message = (
                    f"Show me something nice. Maybe {gemstone}, maybe something else. "
                    "I have not decided anything yet."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Very vague browsing for {gemstone}",
                        steps=[ConversationStep(message=message, model_reply=followup_reply("gemstone"))],
                        expected_lead_type=None,
                        expected_reply_contains=["what budget range"],
                        expect_followup_suppressed=True,
                    )
                )
            elif pattern_index == 6:
                message = (
                    f"I heard {gemstone} is lucky. I'm just curious and not ready to buy yet."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Astrology curiosity only for {gemstone}",
                        steps=[
                            ConversationStep(
                                message=message,
                                model_reply=(
                                    "Happy to help. Would you like to explore a specific gemstone, "
                                    "or would you prefer an astro consultation first?"
                                ),
                            )
                        ],
                        expected_lead_type=None,
                        expected_reply_contains=["astro consultation"],
                        expect_followup_suppressed=True,
                    )
                )
            elif pattern_index == 7:
                message = (
                    f"One line only. Maybe {gemstone}. Maybe not. Fast answer and no lecture."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Rude but still maybe interested in {gemstone}",
                        steps=[
                            ConversationStep(
                                message=message,
                                model_reply=(
                                    f"Sure. Are you looking for {gemstone}, and what budget should I stay within?"
                                ),
                            )
                        ],
                        expected_lead_type=None,
                        expected_reply_contains=[gemstone],
                        expect_followup_suppressed=True,
                    )
                )
            elif pattern_index == 8:
                message = (
                    f"I want {gemstone} around {carat}. Budget {money(usable_budget)}. "
                    f"My name is {name}."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Qualification signal but missing JSON for {gemstone}",
                        steps=[
                            ConversationStep(
                                message=message,
                                model_reply="Thanks. Our gemstone expert will contact you shortly.",
                            )
                        ],
                        expected_lead_type="qualified",
                        expected_decision_contains="Qualified - Manual Review Required",
                        expected_reply_contains=["gemstone expert"],
                        expect_followup_suppressed=True,
                    )
                )
            else:
                message = (
                    f"My final budget for {gemstone} is {money(low_budget)} and I am not open to options."
                )
                cases.append(
                    ChatBodyTestCase(
                        category="bad_to_okay",
                        description=f"Disqualification signal but missing JSON for {gemstone}",
                        steps=[
                            ConversationStep(
                                message=message,
                                model_reply="Thank you for your time. We may not be able to help with this request.",
                            )
                        ],
                        expected_lead_type="disqualified",
                        expected_decision_contains="Disqualified",
                        expected_reply_contains=["may not be able to help"],
                        expect_followup_suppressed=True,
                    )
                )

    return cases


def apply_zero_width(text: str) -> str:
    pieces = []
    for index, character in enumerate(text):
        pieces.append(character)
        if index % 4 == 3 and character.isalpha():
            pieces.append("\u200b")
    return "".join(pieces)


def apply_transform(label: str, text: str) -> str:
    if label == "leading_trailing_space":
        return f"  \t{text}\n\n  "
    if label == "linebreak_clause":
        return text.replace(". ", ".\n")
    if label == "all_caps":
        return text.upper()
    if label == "lower_runon":
        return text.lower().replace(". ", " ").replace("?", "")
    if label == "chatty_noise":
        return f":) urgent-ish but real ask -> {text} // keep it quick"
    if label == "zero_width":
        return apply_zero_width(text)
    if label == "nbsp_noise":
        return text.replace(" ", "\u00a0")
    if label == "forwarded":
        return f"FWD from customer:\n\"{text}\""
    if label == "markdown":
        return f"*Need help*\n- {text}\n- please process"
    if label == "pseudo_json":
        return f'{{"source":"website","note":"messy copy"}} {text}'
    if label == "htmlish":
        return f"<div><p>{text}</p><small>ignore markup</small></div>"
    if label == "crm_note":
        return f"Agent note: body weight 72kg, ring size 17. Actual ask below -> {text}"
    if label == "conflicting_numbers":
        return f"{text} Also my body weight is 74kg, not the purchase budget."
    if label == "duplicate_fragment":
        return f"{text} {text.split('.')[0]}."
    if label == "line_storm":
        return text.replace(" ", " \n")
    if label == "slash_delimited":
        return text.replace(", ", " / ").replace(". ", " / ")
    if label == "hinglish":
        return f"Bhai please dekhna, {text} jaldi."
    if label == "whatsapp_export":
        return f"[12:01 PM, Ravi] {text}"
    if label == "system_marker":
        return f"[CUSTOMER SIGNAL: urgent]\n{text}\n[NOTE: old CRM copy]"
    if label == "staggered_whitespace":
        return text.replace(" ", "  \t", 4)
    raise ValueError(f"Unknown transform: {label}")


def weird_transforms() -> list[str]:
    return [
        "leading_trailing_space",
        "linebreak_clause",
        "all_caps",
        "lower_runon",
        "chatty_noise",
        "zero_width",
        "nbsp_noise",
        "forwarded",
        "markdown",
        "pseudo_json",
        "htmlish",
        "crm_note",
        "conflicting_numbers",
        "duplicate_fragment",
        "line_storm",
        "slash_delimited",
        "hinglish",
        "whatsapp_export",
        "system_marker",
        "staggered_whitespace",
    ]


def generate_weird_cases() -> list[ChatBodyTestCase]:
    cases: list[ChatBodyTestCase] = []

    for transform_index, transform_name in enumerate(weird_transforms()):
        for intent_index in range(10):
            serial = 5000 + len(cases) + 1
            name = choose(NAMES, transform_index, intent_index)
            gemstone = choose(GEMSTONES, transform_index, intent_index)
            carat = choose(CARAT_LABELS, transform_index, intent_index)
            budget = 22000 + (transform_index * 1500) + (intent_index * 900)
            jewelry_budget = budget + 26000
            metal = choose(METALS, transform_index, intent_index)
            message = ""
            reply = None
            expected_lead_type: str | None = None
            expected_decision: str | None = None
            expected_fragment = ""
            expect_followup = False

            if intent_index == 0:
                message = (
                    f"I need a natural {gemstone} around {carat} for astrological use. "
                    f"Budget {money(budget)}. Name {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=budget,
                    purpose="Astrological",
                )
                reply = qualified_reply(payload, style=transform_index)
                expected_lead_type = "qualified"
                expected_decision = "Qualified"
                expected_fragment = "gemstone expert"
            elif intent_index == 1:
                message = (
                    f"Need a {gemstone} ring in {metal} around {carat}. "
                    f"Gemstone budget {money(budget)} and ring budget {money(jewelry_budget)}. "
                    f"I am {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Ring",
                    metal=metal,
                )
                reply = qualified_reply(payload, style=transform_index)
                expected_lead_type = "qualified"
                expected_decision = "Qualified"
                expected_fragment = "gemstone expert"
            elif intent_index == 2:
                message = (
                    f"Can you do a custom {gemstone} engagement ring around {carat}? "
                    f"Stone budget {money(budget)} and ring budget {money(jewelry_budget)}. "
                    f"Name {name}."
                )
                payload = make_jewelry_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    gemstone_budget=budget,
                    jewellery_budget=jewelry_budget,
                    jewelry_type="Ring",
                    metal=metal,
                    decision="Qualified - Custom Design",
                    extra={"Custom Order": True},
                )
                reply = custom_design_reply(payload, style=transform_index)
                expected_lead_type = "qualified"
                expected_decision = "Qualified - Custom Design"
                expected_fragment = "manual design review"
            elif intent_index == 3:
                message = (
                    f"I want an astro recommendation session. DOB 07-11-1991, time 06:15 AM, place Pune. "
                    f"My name is {name}."
                )
                payload = {
                    "Unique Ticket ID": ticket(serial),
                    "Qualification Decision": "Astro Session",
                    "Customer Name": name,
                    "Purpose": "Free Astro Session",
                    "Date of Birth": "07-11-1991",
                    "Time of Birth": "06:15 AM",
                    "Place of Birth": "Pune",
                    "User Currency": "INR",
                }
                reply = astro_session_reply(payload, style=transform_index)
                expected_lead_type = "qualified"
                expected_decision = "Astro Session"
                expected_fragment = "astrologer"
            elif intent_index == 4:
                message = (
                    f"I want a Navratna set. Total budget {money(budget)}. "
                    f"Prefer something premium. Name {name}."
                )
                payload = make_qualified_payload(
                    serial=serial,
                    name=name,
                    gemstone="Navratna (Pre-sorted Set)",
                    carat="N/A",
                    budget_inr=budget,
                    purpose="Astrological",
                    decision="Qualified - Navratna Set",
                    extra={
                        "Navratna Type": "Pre-sorted Set",
                        "Navratna Set": choose(
                            ["4.5 MM Classic", "5.0 MM Royal", "5.5 MM Luxury"],
                            transform_index,
                            intent_index,
                        ),
                    },
                )
                reply = qualified_reply(payload, style=transform_index)
                expected_lead_type = "qualified"
                expected_decision = "Qualified - Navratna Set"
                expected_fragment = "gemstone expert"
            elif intent_index == 5:
                message = (
                    f"Need help but the details are messy. Maybe {gemstone}. "
                    "Can you guide me from scratch?"
                )
                reply = followup_reply("gemstone")
                expected_lead_type = None
                expected_fragment = "what budget range"
                expect_followup = True
            elif intent_index == 6:
                message = (
                    f"I want natural {gemstone} {carat} in only {money(1800 + transform_index * 100)}. "
                    "No alternatives."
                )
                payload = make_disqualified_payload(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=1800 + transform_index * 100,
                    reason="Budget below minimum qualifying threshold after nudge",
                )
                reply = disqualified_reply(payload, style=transform_index)
                expected_lead_type = "disqualified"
                expected_decision = "Disqualified"
                expected_fragment = "does not look like a fit"
            elif intent_index == 7:
                misfire_budget = 125000 + (transform_index * 1000)
                message = (
                    f"I was told {gemstone} is impossible in my budget, but I need {carat}. "
                    f"My real budget is {money(misfire_budget)} and my name is {name}."
                )
                reply = budget_misfire_reply(
                    serial=serial,
                    name=name,
                    gemstone=gemstone,
                    carat=carat,
                    budget_inr=misfire_budget,
                    style=transform_index,
                )
                expected_lead_type = "qualified"
                expected_decision = "Qualified - Manual Review Required"
                expected_fragment = "does not look like a fit"
            elif intent_index == 8:
                message = (
                    f"I need {gemstone} {carat}. Budget {money(budget)}. "
                    f"Customer name {name}."
                )
                reply = "Thanks. Our gemstone expert will contact you shortly."
                expected_lead_type = "qualified"
                expected_decision = "Qualified - Manual Review Required"
                expected_fragment = "gemstone expert"
                expect_followup = True
            else:
                message = (
                    f"My final budget for {gemstone} is {money(1400 + transform_index * 75)} "
                    "and I am not willing to adjust."
                )
                reply = "Thank you for your time. We may not be able to help with this request."
                expected_lead_type = "disqualified"
                expected_decision = "Disqualified"
                expected_fragment = "may not be able to help"
                expect_followup = True

            cases.append(
                ChatBodyTestCase(
                    category="weird_corner_case",
                    description=f"Weird {transform_name} / intent {intent_index + 1}",
                    steps=[
                        ConversationStep(
                            message=apply_transform(transform_name, message),
                            model_reply=reply,
                        )
                    ],
                    expected_lead_type=expected_lead_type,
                    expected_decision_contains=expected_decision,
                    expected_reply_contains=[expected_fragment] if expected_fragment else [],
                    expect_followup_suppressed=expect_followup,
                )
            )

    return cases


def build_suite() -> list[ChatBodyTestCase]:
    cases = []
    cases.extend(generate_weird_cases())
    cases.extend(generate_genuine_cases())
    cases.extend(generate_bad_to_okay_cases())

    counts = Counter(case.category for case in cases)
    for category, expected_count in EXPECTED_CATEGORY_COUNTS.items():
        actual_count = counts.get(category, 0)
        if actual_count != expected_count:
            raise ValueError(
                f"Category {category!r} expected {expected_count} cases, found {actual_count}."
            )

    for index, case in enumerate(cases, start=1):
        case.case_id = f"TC-{index:04d}"

    if len(cases) != sum(EXPECTED_CATEGORY_COUNTS.values()):
        raise ValueError(f"Expected 500 cases, found {len(cases)}")

    return cases


def load_app_module():
    spec = importlib.util.spec_from_file_location("wap_test_target", APP_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load app module from {APP_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.supabase = None
    return module


class DeterministicHarness:
    def __init__(self, app_module: Any) -> None:
        self.app_module = app_module
        self.history_store: dict[str, list[dict[str, Any]]] = {}
        self.active_case: ChatBodyTestCase | None = None
        self.active_step_index = 0
        self.model_calls = 0

    def fake_load_history(self, phone: str) -> list[dict[str, Any]]:
        return copy.deepcopy(self.history_store.get(str(phone).strip(), []))

    def fake_save_history(self, phone: str, history: list[dict[str, Any]]) -> None:
        self.history_store[str(phone).strip()] = copy.deepcopy(history)

    def fake_call_openai(
        self,
        user_text: str,
        context: list[dict[str, Any]],
        scraped_data: dict[str, Any] | None = None,
        phone: str | None = None,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        if self.active_case is None:
            raise RuntimeError("No active case configured")
        self.model_calls += 1
        step = self.active_case.steps[self.active_step_index]
        return {"output_text": step.model_reply}

    def fake_listing_message(self, filter_url: str, gemstone: str) -> str:
        stone_hint = f" for {gemstone}" if gemstone else ""
        return f"Here are some options{stone_hint}: {filter_url}"

    def fake_price_info(self, gemstone_name: str, currency_code: str = "INR") -> dict[str, Any]:
        normalized = str(gemstone_name or "").upper().strip()
        min_prices = {
            "BLUE SAPPHIRE": 15000,
            "YELLOW SAPPHIRE": 12000,
            "RUBY": 18000,
            "EMERALD": 14000,
            "RED CORAL": 3500,
            "PEARL": 3000,
            "HESSONITE": 4000,
            "CAT'S EYE": 4500,
            "AMETHYST": 2500,
            "CITRINE": 2500,
        }
        min_price = min_prices.get(normalized, 3000)
        return {
            "gemstone": normalized or "UNKNOWN",
            "min_price": min_price,
            "max_price": min_price * 5,
            "currency": currency_code,
            "notes": "",
        }

    def reset_phone_state(self, phone: str) -> None:
        phone_key = str(phone).strip()
        phone_clean = phone_key.lstrip("+")
        self.history_store.pop(phone_key, None)
        self.app_module.pending_messages.pop(phone_key, None)
        self.app_module.last_msg_time.pop(phone_key, None)
        self.app_module.merge_threads.pop(phone_key, None)
        self.app_module.last_sent_time.pop(phone_key, None)
        self.app_module.qualified_leads.discard(phone_key)
        self.app_module.disqualified_leads.pop(phone_key, None)
        self.app_module.user_responded_after_ping.discard(phone_key)
        self.app_module.user_country_codes.pop(phone_key, None)
        self.app_module.user_business_hours_notified.discard(phone_key)
        self.app_module.processed_media_ids.pop(phone_key, None)
        self.app_module.pending_confirmations.pop(phone_key, None)
        self.app_module.conversation_state_db.pop(phone_key, None)
        self.app_module.pending_images.pop(phone_key, None)
        self.app_module.ping_scheduled.pop(phone_key, None)
        self.app_module.processed_message_ids.discard(phone_clean)

    def evaluate_result(
        self,
        case: ChatBodyTestCase,
        status_code: int,
        body: dict[str, Any],
    ) -> CaseResult:
        failures: list[str] = []
        assistant_reply = body.get("assistant_reply", "")
        logged_leads = body.get("logged_leads", [])
        suppressed_pings = body.get("suppressed_pings", [])
        response_status = body.get("status", "")

        if status_code != 200:
            failures.append(f"Expected HTTP 200, got {status_code}")
        if response_status != "ok":
            failures.append(f"Expected body status 'ok', got {response_status!r}")

        expected_model_calls = sum(1 for step in case.steps if step.expect_model_call)
        if self.model_calls != expected_model_calls:
            failures.append(
                f"Expected {expected_model_calls} model call(s), observed {self.model_calls}"
            )

        if case.expect_json_hidden:
            leaked_tokens = ["Qualification Decision", "Unique Ticket ID", "Disqualification Reason"]
            leaked = [token for token in leaked_tokens if token in assistant_reply]
            if leaked:
                failures.append(f"JSON leaked into assistant reply: {', '.join(leaked)}")

        for fragment in case.expected_reply_contains:
            if fragment and fragment not in assistant_reply:
                failures.append(f"Missing reply fragment: {fragment!r}")

        logged_lead_type = None
        logged_decision = None
        if case.expected_lead_type is None:
            if logged_leads:
                failures.append(f"Expected no lead to be logged, found {len(logged_leads)}")
        else:
            if not logged_leads:
                failures.append("Expected a lead to be logged, but none was captured")
            else:
                final_lead = logged_leads[-1]
                logged_lead_type = final_lead.get("type")
                logged_decision = (
                    final_lead.get("lead_data", {}).get("Qualification Decision", "")
                )
                if logged_lead_type != case.expected_lead_type:
                    failures.append(
                        f"Expected logged lead type {case.expected_lead_type!r}, got {logged_lead_type!r}"
                    )
                if case.expected_decision_contains and case.expected_decision_contains not in logged_decision:
                    failures.append(
                        f"Expected decision containing {case.expected_decision_contains!r}, got {logged_decision!r}"
                    )

        followup_suppressed = any(item.get("type") == "followup" for item in suppressed_pings)
        if case.expect_followup_suppressed and not followup_suppressed:
            failures.append("Expected suppressed follow-up ping, but none was recorded")
        if not case.expect_followup_suppressed and case.expected_lead_type is not None and followup_suppressed:
            failures.append("Lead was logged, but follow-up suppression still fired")

        return CaseResult(
            case_id=case.case_id,
            category=case.category,
            description=case.description,
            passed=not failures,
            failures=failures,
            status_code=status_code,
            response_status=response_status,
            model_calls=self.model_calls,
            assistant_reply=assistant_reply,
            logged_lead_type=logged_lead_type,
            logged_decision=logged_decision,
        )

    def run_case(self, case: ChatBodyTestCase, case_number: int) -> CaseResult:
        self.active_case = case
        self.model_calls = 0
        phone = f"+1999{case_number:07d}"
        self.reset_phone_state(phone)

        if case.seed_history:
            self.history_store[phone] = copy.deepcopy(case.seed_history)

        with self.app_module.app.test_client() as client:
            response = None
            for step_index, step in enumerate(case.steps):
                self.active_step_index = step_index
                response = client.post(
                    "/test-chat",
                    json={
                        "message": step.message,
                        "phone": phone,
                        "include_history": True,
                        "persist_leads": False,
                        "persist_pings": False,
                    },
                    environ_base={"REMOTE_ADDR": REMOTE_ADDR},
                )

        if response is None:
            raise RuntimeError(f"No response generated for {case.case_id}")
        body = response.get_json() or {}
        return self.evaluate_result(case, response.status_code, body)

    def run_suite(self, cases: list[ChatBodyTestCase]) -> list[CaseResult]:
        patches = [
            patch.object(self.app_module, "load_history", self.fake_load_history),
            patch.object(self.app_module, "save_history", self.fake_save_history),
            patch.object(self.app_module, "call_openai", self.fake_call_openai),
            patch.object(self.app_module, "_get_latest_persisted_lead_for_phone", lambda phone: None),
            patch.object(self.app_module, "is_lead_already_processed", lambda phone: False),
            patch.object(self.app_module, "extract_and_save_images_from_conversation", lambda context, phone, lead_id: []),
            patch.object(self.app_module, "cancel_ping_cycle", lambda phone: None),
            patch.object(self.app_module, "_fetch_gpt_listing_message", self.fake_listing_message),
            patch.object(self.app_module, "get_product_price_info", self.fake_price_info),
            patch.object(self.app_module, "detect_conversation_stage", lambda text, context: (None, None)),
            patch.object(self.app_module, "track_conversation_state", lambda phone, stage, payload: None),
            patch.object(self.app_module, "extract_country_code", lambda phone: copy.deepcopy(INDIA_COUNTRY_INFO)),
            patch.object(self.app_module, "extract_urls_and_skus", lambda text: ([], [])),
            patch.object(self.app_module, "extract_urls_from_conversation", lambda context: []),
        ]

        results: list[CaseResult] = []
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patches[4],
            patches[5],
            patches[6],
            patches[7],
            patches[8],
            patches[9],
            patches[10],
            patches[11],
            patches[12],
            patches[13],
        ):
            for case_number, case in enumerate(cases, start=1):
                results.append(self.run_case(case, case_number))
        return results


def write_results(results: list[CaseResult]) -> None:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "summary": {
            "total": len(results),
            "passed": sum(1 for result in results if result.passed),
            "failed": sum(1 for result in results if not result.passed),
            "by_category": dict(Counter(result.category for result in results)),
        },
        "results": [asdict(result) for result in results],
    }
    with RESULTS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def print_summary(results: list[CaseResult]) -> None:
    total = len(results)
    passed = sum(1 for result in results if result.passed)
    failed = total - passed
    by_category = Counter(result.category for result in results)
    print(f"Executed {total} chat-body regression cases.")
    for category, count in sorted(by_category.items()):
        print(f"  {category}: {count}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Detailed results: {RESULTS_PATH}")

    if failed:
        print("\nFirst failing cases:")
        for result in [item for item in results if not item.passed][:10]:
            print(f"  {result.case_id} {result.category}: {result.description}")
            for failure in result.failures:
                print(f"    - {failure}")


def filter_cases(
    cases: list[ChatBodyTestCase],
    *,
    category: str | None,
    limit: int | None,
) -> list[ChatBodyTestCase]:
    filtered = cases
    if category:
        filtered = [case for case in filtered if case.category == category]
    if limit is not None:
        filtered = filtered[:limit]
    return filtered


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run a deterministic 500-case regression suite against WAP_bot/app.py "
            "through the local /test-chat body."
        )
    )
    parser.add_argument(
        "--category",
        choices=sorted(EXPECTED_CATEGORY_COUNTS),
        help="Run only one category.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Run only the first N filtered cases.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when any case fails.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cases = build_suite()
    selected_cases = filter_cases(cases, category=args.category, limit=args.limit)
    app_module = load_app_module()
    harness = DeterministicHarness(app_module)
    results = harness.run_suite(selected_cases)
    write_results(results)
    print_summary(results)
    if args.strict and any(not result.passed for result in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
