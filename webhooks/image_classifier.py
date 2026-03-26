"""Classify image analysis text into a tagged category.

The vision model returns free-text analysis with optional tags like
``[CALL_FOR_PRICE]``, ``[Product Page Screenshot]``, etc.  This module
reads those tags (plus fallback heuristics) and returns a clean
``ImageClassification`` so callers never touch raw string matching.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Classification enum
# ---------------------------------------------------------------------------

class ImageCategory(Enum):
    CALL_FOR_PRICE = "call_for_price"
    PRODUCT_PAGE = "product_page"
    SELLER_ADVERTISEMENT = "seller_advertisement"
    IRRELEVANT = "irrelevant"
    CUSTOM_DESIGN = "custom_design"
    SUPPLIER_INQUIRY = "supplier_inquiry"
    COMPETITOR_PRODUCT = "competitor_product"
    GEMSTONE = "gemstone"               # Regular loose gemstone image
    JEWELRY = "jewelry"                 # Ring / pendant / necklace etc.
    UNIDENTIFIED = "unidentified"       # Could not determine gemstone type


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_CALL_FOR_PRICE_PATTERNS = [
    "exclusive and rare category",
    "starts from usd 30,000",
    "starts from usd 30000",
    "call for price",
    "price on request",
    "expert will call you to share the exact price",
]

_GEMPUNDIT_INDICATORS = [
    "website: gempundit",
    "gempundit.com",
    "gempundit",
    "nz$",
    "nzd",
    "aud$",
    "only 1 left",
    "only left",
]

_JEWELRY_KEYWORDS = [
    "ring", "pendant", "necklace", "earring", "bracelet", "bangle",
    "setting", "mounted", "set in", "gemstone in ring",
    "gemstone in jewelry", "jewelry", "jewellery",
]

# Tags the vision model may embed in its analysis
_TAG_MAP = {
    "[CALL_FOR_PRICE]": ImageCategory.CALL_FOR_PRICE,
    "[Product Page Screenshot]": ImageCategory.PRODUCT_PAGE,
    "[SELLER_ADVERTISEMENT]": ImageCategory.SELLER_ADVERTISEMENT,
    "[IRRELEVANT_IMAGE]": ImageCategory.IRRELEVANT,
    "[CUSTOM_DESIGN_REQUEST]": ImageCategory.CUSTOM_DESIGN,
    "[COMPETITOR_PRODUCT]": ImageCategory.COMPETITOR_PRODUCT,
    "[SUPPLIER_INQUIRY_POSSIBLE]": ImageCategory.SUPPLIER_INQUIRY,
}


# ---------------------------------------------------------------------------
# Result model
# ---------------------------------------------------------------------------

@dataclass
class ImageClassification:
    category: ImageCategory
    cleaned_analysis: str       # Analysis text with tags stripped
    gemstone_type: Optional[str] = None
    is_gempundit: bool = False  # True when the image is from GemPundit's site
    sku: Optional[str] = None   # SKU code if visible


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def classify_image_analysis(
    analysis: str,
    extract_gemstone_fn: callable,
) -> ImageClassification:
    """Classify an image analysis string into a structured result.

    Parameters
    ----------
    analysis:
        Raw text returned by the vision model.
    extract_gemstone_fn:
        A callable ``(str) -> Optional[str]`` that extracts the gemstone
        type name from the analysis text.  Injected so this module stays
        decoupled from bot_core.
    """
    analysis_lower = analysis.lower()

    # --- 1. Detect explicit tags from the vision model -----------------
    detected_tag: Optional[str] = None
    detected_category: Optional[ImageCategory] = None
    for tag, category in _TAG_MAP.items():
        if tag in analysis:
            detected_tag = tag
            detected_category = category
            break  # first match wins

    # --- 2. Fallback heuristics when no tag present --------------------
    if detected_category is None:
        # Call-for-price text patterns
        has_cfp = any(p in analysis_lower for p in _CALL_FOR_PRICE_PATTERNS)
        if "please share your contact details" in analysis_lower and "price" in analysis_lower:
            has_cfp = True
        if has_cfp:
            detected_category = ImageCategory.CALL_FOR_PRICE
            logger.info("Detected Call for Price patterns via fallback")

    if detected_category is None:
        # Website mention without any tag
        has_website = "website:" in analysis_lower
        if has_website:
            is_gp = _is_gempundit(analysis_lower)
            if is_gp:
                detected_category = ImageCategory.PRODUCT_PAGE
                logger.info("Detected GemPundit website mention via fallback")
            else:
                detected_category = ImageCategory.COMPETITOR_PRODUCT
                logger.info("Detected competitor website mention via fallback")

    # --- 3. Strip tags from analysis -----------------------------------
    cleaned = analysis
    for tag in _TAG_MAP:
        cleaned = cleaned.replace(tag, "")
    cleaned = cleaned.strip()

    # --- 4. Build result by category -----------------------------------
    is_gp = _is_gempundit(analysis_lower)
    sku = _extract_sku(analysis)

    if detected_category == ImageCategory.CALL_FOR_PRICE:
        return ImageClassification(
            category=ImageCategory.CALL_FOR_PRICE,
            cleaned_analysis=cleaned,
            is_gempundit=True,
            sku=sku,
        )

    if detected_category == ImageCategory.PRODUCT_PAGE:
        return ImageClassification(
            category=ImageCategory.PRODUCT_PAGE,
            cleaned_analysis=cleaned,
            is_gempundit=is_gp,
        )

    if detected_category == ImageCategory.SELLER_ADVERTISEMENT:
        return ImageClassification(
            category=ImageCategory.SELLER_ADVERTISEMENT,
            cleaned_analysis=cleaned,
        )

    if detected_category == ImageCategory.IRRELEVANT:
        return ImageClassification(
            category=ImageCategory.IRRELEVANT,
            cleaned_analysis=cleaned,
        )

    if detected_category == ImageCategory.CUSTOM_DESIGN:
        return ImageClassification(
            category=ImageCategory.CUSTOM_DESIGN,
            cleaned_analysis=cleaned,
        )

    if detected_category == ImageCategory.SUPPLIER_INQUIRY:
        return ImageClassification(
            category=ImageCategory.SUPPLIER_INQUIRY,
            cleaned_analysis=cleaned,
        )

    if detected_category == ImageCategory.COMPETITOR_PRODUCT:
        # Check if it's actually GemPundit misclassified as competitor
        if is_gp:
            logger.info("Reclassified [COMPETITOR_PRODUCT] as GemPundit product page")
            return ImageClassification(
                category=ImageCategory.PRODUCT_PAGE,
                cleaned_analysis=cleaned,
                is_gempundit=True,
            )
        return ImageClassification(
            category=ImageCategory.COMPETITOR_PRODUCT,
            cleaned_analysis=cleaned,
        )

    # --- 5. No special tag — regular gemstone or jewelry ---------------
    is_jewelry = any(kw in analysis_lower for kw in _JEWELRY_KEYWORDS)
    gemstone_type = extract_gemstone_fn(analysis)

    if is_jewelry:
        return ImageClassification(
            category=ImageCategory.JEWELRY,
            cleaned_analysis=cleaned,
            gemstone_type=gemstone_type,
        )

    if gemstone_type:
        return ImageClassification(
            category=ImageCategory.GEMSTONE,
            cleaned_analysis=cleaned,
            gemstone_type=gemstone_type,
        )

    return ImageClassification(
        category=ImageCategory.UNIDENTIFIED,
        cleaned_analysis=cleaned,
    )


# ---------------------------------------------------------------------------
# Formatting — convert classification back into the text string the bot
# pipeline expects as input to GPT.
# ---------------------------------------------------------------------------

def format_classified_image(
    classification: ImageClassification,
    caption: Optional[str] = None,
) -> str:
    """Turn an ``ImageClassification`` into the tagged text the bot pipeline expects."""

    caption_suffix = f"\n\nUser Caption: {caption}" if caption else ""
    analysis = classification.cleaned_analysis

    if classification.category == ImageCategory.CALL_FOR_PRICE:
        sku_line = f"\nSKU: {classification.sku}" if classification.sku else ""
        return (
            f"[Call for Price Product]\n"
            f"Website: GemPundit{sku_line}\n"
            f"Price: Call for Price (Premium gemstone - starts from USD 30,000)\n"
            f"{analysis}{caption_suffix}"
        )

    if classification.category == ImageCategory.PRODUCT_PAGE:
        website_line = "\nWebsite: GemPundit" if classification.is_gempundit else ""
        return f"[Product Page Screenshot]{website_line}\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.SELLER_ADVERTISEMENT:
        return f"[Seller Advertisement]\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.IRRELEVANT:
        return f"[Irrelevant Image - Not Gemstone Related]\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.CUSTOM_DESIGN:
        return f"[Custom Design Request]\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.SUPPLIER_INQUIRY:
        return f"[SUPPLIER_INQUIRY_POSSIBLE]\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.COMPETITOR_PRODUCT:
        return f"[Competitor Product Image]\n{analysis}{caption_suffix}"

    if classification.category == ImageCategory.JEWELRY:
        return (
            f"[Image Analysis - Jewelry/Ring Image]\n{analysis}{caption_suffix}\n\n"
            f"[NOTE: Customer sent image of jewelry/ring. If gemstone is already "
            f"established in conversation, they are likely showing the setting style "
            f"they want. Ask about metal preference and jewelry type if not already known.]"
        )

    # GEMSTONE or UNIDENTIFIED — plain analysis
    return f"[Image Analysis]\n{analysis}{caption_suffix}"


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _is_gempundit(analysis_lower: str) -> bool:
    """Return True if the analysis mentions GemPundit indicators.

    Includes a compound check: "gemological report" + "certification" together
    is a GemPundit-specific pattern (matches app4.py behaviour).
    """
    if any(indicator in analysis_lower for indicator in _GEMPUNDIT_INDICATORS):
        return True
    # Compound check — both must appear together
    if "gemological report" in analysis_lower and "certification" in analysis_lower:
        return True
    return False


def _extract_sku(analysis: str) -> Optional[str]:
    match = re.search(r"SKU[:\s]*([A-Z0-9-]+)", analysis, re.IGNORECASE)
    return match.group(1) if match else None
