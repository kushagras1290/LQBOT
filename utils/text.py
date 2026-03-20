from extensions import *
from data.text_keywords import (
    BODY_WEIGHT_PATTERNS,
    BUDGET_CONCERN_KEYWORDS,
    CORRECTION_INTENT_KEYWORDS,
    HINGLISH_WORDS,
    PRODUCT_QUESTION_PHRASES,
    SARCASM_MARKERS,
    SELLING_KEYWORDS,
    STATIC_PREFILL_MARKERS,
    SUPPLIER_KEYWORDS,
    SUPPORT_KEYWORDS,
)

def sanitize_website_prefill(text: str) -> str:
    """
    Reduce website widget/prefill marketing blocks so the bot receives:
      1) All customer-written content (e.g., "I'm interested in Yellow Topaz", "I want 5 carat")
      2) ALL product URLs (not just first one)

    Removes known static marker lines from website prefill blocks.
    Only processes if a message contains one of the known marker lines.
    """
    if not text:
        return text

    raw_lines = [l.strip() for l in text.splitlines() if l.strip()]
    def normalize_prefill_line(line: str) -> str:
        normalized = re.sub(r"\s+", " ", line.lower()).strip()
        normalized = re.sub(r"^[^a-z0-9]+", "", normalized)
        normalized = re.sub(r"[^a-z0-9]+$", "", normalized)
        return normalized

    def is_prefill_marker_line(line: str) -> bool:
        line_without_url = re.sub(r'https?://\S+', '', line).strip()
        return normalize_prefill_line(line_without_url) in STATIC_PREFILL_MARKERS

    # Only sanitize if message contains known marker lines.
    has_prefill_markers = any(is_prefill_marker_line(line) for line in raw_lines)

    # If no prefill markers, return original text COMPLETELY UNCHANGED
    # This preserves normal multi-line customer messages like:
    # "Hi\nFor astrology\nWhich is better\nYellow Topaz or Citrine?"
    if not has_prefill_markers:
        return text

    # Capture ALL URLs (not just first one)
    all_urls = []
    for l in raw_lines:
        m = re.search(r'(https?://\S+)', l)
        if m:
            all_urls.append(m.group(1))

    cleaned_lines = []
    for l in raw_lines:
        # Skip URLs inside main text block (we'll append clean URLs at the end)
        if re.search(r'https?://\S+', l):
            continue

        # Skip isolated symbol-only lines.
        if len(l) <= 3 and not re.search(r"[A-Za-z0-9]", l):
            continue

        # Drop static prefill marker lines.
        if is_prefill_marker_line(l):
            continue

        # Keep this line - it's customer content
        cleaned_lines.append(l)

    # Join all customer content lines
    customer_content = "\n".join(cleaned_lines) if cleaned_lines else ""

    if not customer_content:
        # Fallback: try to get first non-marketing line
        for l in raw_lines:
            if len(l) <= 3 and not re.search(r"[A-Za-z0-9]", l):
                continue
            if is_prefill_marker_line(l):
                continue
            customer_content = re.sub(r'https?://\S+', '', l).strip()
            if customer_content:
                break

    # Return customer content + ALL URLs (not just one)
    if all_urls:
        urls_text = "\n".join(all_urls)
        return f"{customer_content}\n{urls_text}" if customer_content else urls_text
    return customer_content if customer_content else text



def extract_weight_info(text: str) -> dict:
    """
    Extract weight information from text and convert between ratti/carat
    Handles: "7 ratti", "5.5 carat", "3-4 ratti", etc.
    
    Returns dict with:
        - original_unit: 'ratti' or 'carat' or None
        - original_value: float or None
        - ratti: float or None
        - carat: float or None
        - is_range: bool
    """
    # Patterns for weight extraction
    ratti_pattern = r'(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?)\s*)?ratt?i'
    carat_pattern = r'(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?)\s*)?(?:carat|ct|carats)'
    
    ratti_match = re.search(ratti_pattern, text, re.IGNORECASE)
    carat_match = re.search(carat_pattern, text, re.IGNORECASE)
    
    result = {
        "original_unit": None,
        "original_value": None,
        "ratti": None,
        "carat": None,
        "is_range": False
    }
    
    if ratti_match:
        ratti_val = float(ratti_match.group(1))
        result["original_unit"] = "ratti"
        result["original_value"] = ratti_val
        result["ratti"] = ratti_val
        # 1 ratti = 0.91 carat (standard conversion)
        result["carat"] = round(ratti_val * 0.91, 2)
        if ratti_match.group(2):
            result["is_range"] = True
    elif carat_match:
        carat_val = float(carat_match.group(1))
        result["original_unit"] = "carat"
        result["original_value"] = carat_val
        result["carat"] = carat_val
        # 1 carat = 1.1 ratti
        result["ratti"] = round(carat_val * 1.1, 2)
        if carat_match.group(2):
            result["is_range"] = True
    
    return result


def extract_urls_from_conversation(context: list) -> list:
    """
    Extract all URLs sent by the user in the conversation
    Returns list of unique URLs in chronological order
    """
    urls = []
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+[^\s.,;:!?\'"<>(){}\[\]]'
    
    for msg in context:
        if msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, str):
                # Find all URLs in this message
                found_urls = re.findall(url_pattern, content)
                for url in found_urls:
                    # Clean up trailing punctuation and backslashes
                    url = url.rstrip('.,;:!?)\\/')
                    if url not in urls:  # Avoid duplicates
                        urls.append(url)
    
    return urls


def save_image_to_disk(image_bytes: bytes, phone: str) -> str:
    """
    Save image bytes to disk and return the filename
    
    Args:
        image_bytes: Raw image data
        phone: Customer phone number
        
    Returns:
        Filename where image was saved (without directory path)
    """
    try:
        # Generate filename: phone_timestamp.jpg
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        phone_clean = phone.strip().lstrip('+').replace(' ', '')
        filename = f"{phone_clean}_{timestamp}.jpg"
        filepath = os.path.join(IMAGES_DIR, filename)
        
        # Save image to disk
        with open(filepath, 'wb') as f:
            f.write(image_bytes)
        
        logger.info(f"💾 Saved image to {filepath}")
        return filename
    except Exception as e:
        logger.error(f"❌ Error saving image to disk: {e}")
        return None


def extract_and_save_images_from_conversation(context: list, phone: str, lead_id: str) -> list:
    """
    Extract all images from conversation history, save them to disk,
    and return list of filenames
    
    Args:
        context: Conversation history
        phone: Customer phone number
        lead_id: Lead ticket ID for naming
        
    Returns:
        List of filenames where images were saved
    """
    saved_images = []
    image_counter = 1
    
    try:
        for msg in context:
            if msg.get("role") == "user" and "image_base64" in msg:
                # Get base64 image data
                image_data = msg["image_base64"]
                
                # Handle both old format (string) and new format (dict)
                if isinstance(image_data, dict):
                    image_base64 = image_data.get("base64", "")
                else:
                    image_base64 = image_data
                
                if image_base64:
                    try:
                        # Decode base64 to bytes
                        import base64
                        image_bytes = base64.b64decode(image_base64)
                        
                        # Generate filename with lead ID
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        phone_clean = phone.strip().lstrip('+').replace(' ', '')
                        filename = f"{lead_id}_{phone_clean}_image_{image_counter}.jpg"
                        filepath = os.path.join(IMAGES_DIR, filename)
                        
                        # Save to disk
                        with open(filepath, 'wb') as f:
                            f.write(image_bytes)
                        
                        saved_images.append(filename)
                        logger.info(f"💾 Saved image {image_counter} to {filepath}")
                        image_counter += 1
                    except Exception as e:
                        logger.error(f"❌ Error saving image {image_counter}: {e}")
        
        return saved_images
    except Exception as e:
        logger.error(f"❌ Error extracting images from conversation: {e}")
        return []


def extract_budget_advanced(text: str, currency_hint: str = "INR") -> dict:
    """
    Advanced budget extraction handling multiple formats:
    - "50-60"
    - "around 1 lac"
    - "under 25"
    - "not more than fifty thousand"
    - "25k-30k max 35"
    - "50000"
    - "1 lakh", "2 lac"
    
    Excludes body weight patterns (e.g., "80 KG", "65 kilograms")
    
    Returns dict with:
        - min_amount: float or None
        - max_amount: float or None
        - currency: str
        - confidence: 'high', 'medium', 'low'
        - original_text: str
    """
    text_lower = text.lower()
    
    # Exclude body weight patterns - DO NOT extract budget from these
    # If ANY body weight pattern detected, return empty result
    for pattern in BODY_WEIGHT_PATTERNS:
        if re.search(pattern, text_lower):
            return {
                "min_amount": None,
                "max_amount": None,
                "currency": currency_hint,
                "confidence": "low",
                "original_text": text
            }
    
    # Handle "lac", "lakh" → 100,000
    text_normalized = re.sub(r'\b(\d+(?:\.\d+)?)\s*(?:lac|lakh)s?\b', lambda m: str(float(m.group(1)) * 100000), text_lower, flags=re.IGNORECASE)
    
    # Handle "k" → 1,000
    text_normalized = re.sub(r'\b(\d+(?:\.\d+)?)\s*k\b', lambda m: str(float(m.group(1)) * 1000), text_normalized, flags=re.IGNORECASE)
    
    # Handle "thousand"
    text_normalized = re.sub(r'\b(\d+(?:\.\d+)?)\s*thousand\b', lambda m: str(float(m.group(1)) * 1000), text_normalized, flags=re.IGNORECASE)
    
    # Extract numeric ranges
    range_patterns = [
        r'(\d+(?:\.\d+)?)\s*(?:to|-|till)\s*(\d+(?:\.\d+)?)',  # 50-60, 50 to 60
        r'around\s*(\d+(?:\.\d+)?)',  # around 50
        r'under\s*(\d+(?:\.\d+)?)',  # under 25
        r'below\s*(\d+(?:\.\d+)?)',  # below 30
        r'not\s+more\s+than\s*(\d+(?:\.\d+)?)',  # not more than 50
        r'max(?:imum)?\s*(\d+(?:\.\d+)?)',  # max 35
        r'\b(\d+(?:\.\d+)?)\+?\b',  # standalone number
    ]
    
    result = {
        "min_amount": None,
        "max_amount": None,
        "currency": currency_hint,
        "confidence": "low",
        "original_text": text
    }
    
    # Try patterns in order of specificity
    for pattern in range_patterns[:6]:  # Range patterns first
        match = re.search(pattern, text_normalized)
        if match:
            if len(match.groups()) == 2:
                # Range pattern
                result["min_amount"] = float(match.group(1))
                result["max_amount"] = float(match.group(2))
                result["confidence"] = "high"
            else:
                # Single value pattern
                val = float(match.group(1))
                if "under" in pattern or "below" in pattern or "not\\s+more" in pattern or "max" in pattern:
                    result["max_amount"] = val
                    result["confidence"] = "medium"
                elif "around" in pattern:
                    result["min_amount"] = val * 0.9
                    result["max_amount"] = val * 1.1
                    result["confidence"] = "medium"
                else:
                    result["min_amount"] = val
                    result["max_amount"] = val
                    result["confidence"] = "high"
            return result
    
    # Fallback: look for standalone numbers
    numbers = re.findall(r'\b\d+(?:\.\d+)?\b', text_normalized)
    if numbers:
        nums = [float(n) for n in numbers]
        if len(nums) >= 2:
            result["min_amount"] = min(nums)
            result["max_amount"] = max(nums)
            result["confidence"] = "medium"
        elif len(nums) == 1:
            result["min_amount"] = nums[0]
            result["max_amount"] = nums[0]
            result["confidence"] = "medium"
    
    return result


def extract_name_email_smart(text: str) -> dict:
    """
    Smart extraction of name with GPT-like cleanup
    Handles:
    - "Rahul, rahul123 at gmail"
    - "call me sandy, mail is s.kumar_99@yahoo.co.in"
    - "my name ravi kumar singh from delhi email ravi dot kumar at hotmail dot com"
    
    Returns dict with:
        - name: str or None
        - email: str or None
        - confidence: 'high', 'medium', 'low'
    """
    result = {"name": None, "email": None, "confidence": "low"}
    
    # Email cleanup: "dot" → ".", "at" → "@"
    text_cleaned = text.replace(" dot ", ".").replace(" at ", "@")
    text_cleaned = text_cleaned.replace(" AT ", "@").replace(" DOT ", ".")
    
    # Email pattern
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, text_cleaned)
    
    if email_match:
        result["email"] = email_match.group(0)
        result["confidence"] = "high"
    
    # Name extraction (very basic - GPT will do better)
    name_patterns = [
        r'(?:my name is|i am|call me|name:)\s+([A-Za-z\s]{2,30})',
        r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3})',  # Capitalized words at start
    ]
    
    for pattern in name_patterns:
        name_match = re.search(pattern, text, re.IGNORECASE)
        if name_match:
            potential_name = name_match.group(1).strip()
            # Filter out common non-names
            if potential_name.lower() not in ['customer', 'user', 'sir', 'madam', 'hello', 'hi']:
                result["name"] = potential_name
                break
    
    return result


def detect_hinglish(text: str) -> bool:
    """
    Detect Hinglish (Hindi words in Roman script)
    Returns True if text is likely Hinglish
    """
    # Hindi stopwords/common words in Roman script
    words = text.lower().split()
    hinglish_count = sum(1 for w in words if w.strip('.,?!') in HINGLISH_WORDS)
    
    # If 2+ Hinglish words OR 10%+ of words are Hinglish → it's Hinglish
    return hinglish_count >= 2 or (len(words) > 0 and hinglish_count / len(words) >= 0.10)


def detect_budget_clarification_needed(text: str) -> bool:
    """
    Detect if customer is signaling budget concerns
    Keywords: "kam", "zyada", "expensive", "affordable", "thoda kam"
    NOTE: 'budget' removed - providing budget is not expressing concerns!
    """
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in BUDGET_CONCERN_KEYWORDS)


def detect_correction_intent(text: str) -> bool:
    """
    Detect if customer is correcting a previous answer
    Keywords: "actually", "no wait", "I meant", "correction"
    """
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in CORRECTION_INTENT_KEYWORDS)


def was_previously_disqualified(context_messages: list) -> bool:
    """
    Check if the conversation history contains a previous disqualification JSON.
    Used to detect when a disqualified customer is re-engaging / correcting themselves.
    """
    for msg in context_messages:
        if msg.get("role") == "assistant":
            content = msg.get("content", "")
            if '"Qualification Decision": "Disqualified"' in content:
                return True
    return False


def detect_support_ticket_intent(text: str) -> bool:
    """
    Detect if customer needs support (not sales)
    Must be VERY specific to avoid false positives on product questions
    Keywords: "refund", "fake", "complaint", "already bought"
    """
    # STRICT support keywords - only match ACTUAL support issues
    text_lower = text.lower().strip()

    # If ANY product question phrase is present, DO NOT route to support
    if any(phrase in text_lower for phrase in PRODUCT_QUESTION_PHRASES):
        return False
    
    # Only return True if support keyword is present AND no product question phrases
    return any(keyword in text_lower for keyword in SUPPORT_KEYWORDS)


def detect_selling_intent(text: str) -> bool:
    """
    Detect if customer wants to SELL gemstones to us
    """
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in SELLING_KEYWORDS)


def detect_supplier_response(text: str) -> bool:
    """
    Detect if customer indicates they are a SUPPLIER (after being asked clarification)
    This is for responses to: "Are you buying or supplying?"
    """
    text_lower = text.lower().strip()
    return any(keyword in text_lower for keyword in SUPPLIER_KEYWORDS)


def detect_sarcasm(text: str) -> bool:
    """
    Detect sarcasm/joke intent
    Markers: "haha", "yeah right", extreme numbers, "lol"
    """
    text_lower = text.lower()
    
    # Check for markers
    if any(marker in text_lower for marker in SARCASM_MARKERS):
        return True
    
    # Check for extreme budget numbers (>10 lakh for single stone without context)
    if 'lakh' in text_lower or 'lac' in text_lower:
        numbers = re.findall(r'(\d+)\s*(?:lakh|lac)', text_lower)
        if numbers and int(numbers[0]) >= 10:
            # Might be sarcastic
            return True
    
    return False


def count_question_marks(text: str) -> int:
    """Count question marks in text"""
    return text.count('?')


def strip_extra_questions(text: str) -> tuple:
    """
    Enforce single question rule - keep only the first question, remove the rest
    Returns: (cleaned_text, was_modified, removed_text)
    """
    if text.count('?') <= 1:
        return (text, False, "")
    
    # Find position of first question mark
    first_q_pos = text.index('?')
    
    # Keep everything up to and including the first question
    # Find end of sentence after first question (next line break or end of text)
    search_start = first_q_pos + 1
    
    # Look for double line break (paragraph end) after first question
    next_para_break = text.find('\n\n', search_start)
    
    if next_para_break != -1:
        # Keep up to the paragraph break
        cleaned = text[:next_para_break].strip()
        removed = text[next_para_break:].strip()
    else:
        # Just keep the first question sentence
        cleaned = text[:first_q_pos + 1].strip()
        removed = text[first_q_pos + 1:].strip()
    
    return (cleaned, True, removed)


