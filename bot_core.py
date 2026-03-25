from extensions import *
from extensions import _test_chat_local
from utils.text import *
from data.countries import *
from pricing.core import *
from ai.prompts import *
from state.runtime import *
from state.runtime import _is_muted, _write_mute_flag
from data.bot_constants import (
    CARVED_STONE_CONFIG,
    COMPETITOR_DOMAINS,
    LEAD_DISPOSITIONS,
    SALES_TEAM_CLASSIFICATION,
    SUPPORTED_LANGUAGES,
)
from data.json_rules import (
    DISQUALIFICATION_SIGNAL_PHRASES,
    JSON_MARKERS_TO_REMOVE,
    QUALIFICATION_SIGNAL_PHRASES,
)
from data.url_keywords import (
    _CERTIFICATION_KEYWORDS,
    _CLASSIFICATION_KEYWORDS,
    _COLOUR_KEYWORDS,
    _CUTTING_STYLE_KEYWORDS,
    _GEMSTONE_SLUG_MAP,
    _ORIGIN_KEYWORDS,
    _PRODUCT_TYPE_KEYWORDS,
    _SHAPE_KEYWORDS,
    _TREATMENT_KEYWORDS,
    get_gemstone_url_slug,
    parse_carat_range_for_url,
)
from state.conversation import FOLLOW_UP_STAGES, conversation_state_db

# --- URL Detection ---
SKU_RE = re.compile(r"\bGP\d{4,6}\b", re.I)
URL_RE = re.compile(r"https?://[^\s]+", re.I)

# === Helper Functions ===

def generate_ticket_id():
    """Generate ticket ID in format: GP-DDMMMYYYY-XXXXXX"""
    date_str = datetime.datetime.now().strftime("%d%b%Y").upper()
    random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"GP-{date_str}-{random_chars}"


# ============================================================================
# NEW: FOLLOW-UP & ABANDONED CART TRACKING
# ============================================================================
def track_conversation_state(phone: str, stage: str, data: dict = None):
    """Track conversation state for follow-ups"""
    try:
        current_time = time.time()
        
        if phone not in conversation_state_db:
            conversation_state_db[phone] = {}
        
        conversation_state_db[phone].update({
            "last_activity": current_time,
            "stage": stage,
            "follow_up_scheduled": False,
            "data": data or {}
        })
        
        logger.info(f"📊 Tracked state for {phone}: {stage}")
        
    except Exception as e:
        logger.error(f"Error tracking conversation state: {e}")


def check_follow_ups():
    """Check if any follow-ups are due - call this periodically"""
    try:
        current_time = time.time()
        
        for phone, state in list(conversation_state_db.items()):
            if state.get("follow_up_scheduled"):
                continue  # Already scheduled
            
            stage = state.get("stage")
            last_activity = state.get("last_activity", 0)
            
            if stage not in FOLLOW_UP_STAGES:
                continue
            
            follow_up_config = FOLLOW_UP_STAGES[stage]
            wait_seconds = follow_up_config["wait_hours"] * 3600
            
            if current_time - last_activity >= wait_seconds:
                # Time to send follow-up
                message_template = follow_up_config["message"]
                gemstone = state.get("data", {}).get("gemstone", "gemstone")
                
                follow_up_message = message_template.format(gemstone=gemstone)
                
                logger.info(f"📅 FOLLOW-UP DUE for {phone}: Stage={stage}, Message={follow_up_message[:50]}...")
                
                # Send follow-up message
                send_whatsapp_text(phone, follow_up_message)

                # Save follow-up to conversation history so it's recorded in the database
                try:
                    history = load_history(phone)
                    history.append({"role": "assistant", "content": f"[Re-engagement Follow-up] {follow_up_message}"})
                    save_history(phone, history)
                    logger.info(f"💾 Re-engagement follow-up saved to conversation history for {phone}")
                except Exception as hist_err:
                    logger.error(f"Failed to save follow-up to history for {phone}: {hist_err}")

                # Mark as scheduled
                conversation_state_db[phone]["follow_up_scheduled"] = True
                logger.info(f"✅ Follow-up sent to {phone}")
        
    except Exception as e:
        logger.error(f"Error in check_follow_ups: {e}")


def detect_conversation_stage(text: str, context: list) -> tuple:
    """Detect current conversation stage and gemstone for follow-up tracking"""
    try:
        text_lower = text.lower()
        
        # Extract gemstone from text or context
        gemstone = None
        gemstone_keywords = [
            "Blue Kyanite",
            "Green Kyanite",
            "Red Kyanite",
            "Orange Kyanite",
            "Kyanite",
            "Padparadscha Sapphire",
            "Cornflower Blue Sapphire",
            "Corn Flower Blue Sapphire",
            "Kashmir Blue Sapphire",
            "Royal Blue Sapphire",
            "Burmese Sapphire",
            "Ceylon Blue Sapphire",
            "Ceylon Yellow Sapphire",
            "Ceylon White Sapphire",
            "Pitambari Neelam",
            "Indraneelam",
            "Khooni Neelam",
            "Color Change Sapphire",
            "Bicolor Sapphire",
            "Star Sapphire",
            "Star Blue Sapphire",
            "Star Purple Sapphire",
            "Star Pink Sapphire",
            "Star White Sapphire",
            "Star Gray Sapphire",
            "Teal Sapphire",
            "Purple Sapphire",
            "Orange Sapphire",
            "Green Sapphire",
            "Brown Sapphire",
            "Grey Sapphire",
            "Peach Sapphire",
            "Golden Sapphire",
            "Pink Sapphire",
            "Blue Sapphire",
            "Yellow Sapphire",
            "White Sapphire",
            "Blue Sapphire (Neelam)",
            "Yellow Sapphire (Pukhraj)",
            "Neelam",
            "Pukhraj",
            "Panna",
            "Manik",
            "Pigeon Blood Ruby",
            "Mogok Ruby",
            "Burmese Ruby",
            "Mozambique Ruby",
            "Tanzania Ruby",
            "Indian Ruby",
            "Ruby Cabochon",
            "Glass Filled Ruby",
            "Star Ruby",
            "Ruby (Manik)",
            "Ruby",
            "Panjshir Emerald",
            "Colombian Emerald",
            "Zambian Emerald",
            "Brazilian Emerald",
            "Vivid Green Emerald",
            "No Oil Emerald",
            "Insignificant Oil Emerald",
            "Emerald Cats Eye",
            "Ethiopian Emerald",
            "Indian Emerald",
            "Pakistan Emerald",
            "Russian Emerald",
            "Trapiche Emerald",
            "Emerald (Panna)",
            "Emerald",
            "Paraiba Tourmaline Intense",
            "Pastel Paraiba Tourmaline",
            "Blue Paraiba Tourmaline",
            "Green Paraiba Tourmaline",
            "Yellow Paraiba Tourmaline",
            "Paraiba Tourmaline",
            "Chrome Tourmaline",
            "Deep Green Tourmaline",
            "Watermelon Tourmaline",
            "Bi Color Tourmaline",
            "Tourmaline Cats Eye",
            "Rubellite",
            "Schorl Tourmaline",
            "Green Tourmaline",
            "Pink Tourmaline",
            "Black Tourmaline",
            "Blue Tourmaline",
            "Red Tourmaline",
            "Yellow Tourmaline",
            "Brown Tourmaline",
            "Orange Tourmaline",
            "Tourmaline",
            "Red Spinel",
            "Pink Spinel",
            "Blue Spinel",
            "Black Spinel",
            "Spinel",
            "Blue Zircon",
            "White Zircon",
            "Brown Zircon",
            "Green Zircon",
            "Red Zircon",
            "Yellow Zircon",
            "Zircon",
            "Golden Topaz",
            "Imperial Topaz",
            "Imperial Topaz (Pink)",
            "Imperial Topaz (Yellow)",
            "Swiss Blue Topaz",
            "Sky Blue Topaz",
            "London Blue Topaz",
            "Blue Topaz",
            "Pink Topaz",
            "Yellow Topaz",
            "White Topaz",
            "Topaz",
            "Boulder Opal",
            "Opal Matrix",
            "Doublet Opal",
            "Mexican Fire Opal",
            "Fire Opal",
            "Australian Opal",
            "Ethiopian Opal",
            "Cats Eye Opal",
            "Jelly Opal",
            "Black Opal",
            "Blue Opal",
            "Brown Opal",
            "Yellow Opal",
            "Orange Opal",
            "White Opal",
            "Plain Opal",
            "Pink Opal",
            "Jelly Pink Opal",
            "Opal With Fire",
            "Opal",
            "Russian Alexandrite",
            "Alexandrite Cats Eye",
            "Alexandrite",
            "Andradite Garnet",
            "Demantoid Garnet",
            "Tsavorite",
            "Tsavorite Garnet",
            "Malaya Garnet",
            "Mandarin Garnet",
            "Color Change Garnet",
            "Green Garnet",
            "Green Garnet (Andradite)",
            "Green Spessartite",
            "Spessartite",
            "Almandine Garnet",
            "Pyralspite Garnet",
            "Pyrope Garnet",
            "Pyrope-Almandine",
            "Purple Garnet",
            "Purple Garnet (Grossular)",
            "Purple Garnet (Mozambique)",
            "Red Garnet",
            "Red Garnet (Almandine)",
            "Yellow Garnet",
            "Yellow Garnet (Grossular)",
            "Star Garnet",
            "Brown Garnet",
            "Brown Garnet (Grossular)",
            "Garnet",
            "Japanese Red Coral",
            "Angel Skin Coral",
            "Pink Coral",
            "Red Coral (Moonga)",
            "Red Coral",
            "White Coral",
            "Coral",
            "Moonga",
            "Basra",
            "Natural Pearls",
            "South Sea Pearls",
            "Tahitian Pearls",
            "Black Pearls",
            "Keshi Pearls",
            "Freshwater Pearls",
            "Cultured Pearls",
            "Pearl (Moti)",
            "Pearl",
            "Moti",
            "Chrysoberyl Cats Eye",
            "Apatite Cats Eye",
            "Sillimanite Cats Eye",
            "Cats Eye Moonstone",
            "Quartz Cats Eye",
            "Cats Eye (Lehsunia)",
            "Cat's Eye",
            "Cats Eye",
            "Lehsunia",
            "Gomutra Gomed",
            "Hessonite (Gomed)",
            "Hessonite",
            "Gomed",
            "Sri Lanka Moonstone",
            "Blue Moonstone",
            "Brown Moonstone",
            "Rainbow Moonstone",
            "Moonstone",
            "Rutilated Quartz",
            "Lavender Quartz",
            "Lemon Quartz",
            "Rose Quartz",
            "Smoky Quartz",
            "Green Amethyst",
            "Amethyst Cabochon",
            "Ametrine",
            "Amethyst",
            "Jade Nephrite",
            "Jadeite",
            "Jade",
            "Bixbite",
            "Morganite",
            "Peach Morganite",
            "Pink Morganite",
            "Heliodor",
            "Yellow Beryl",
            "Cats Eye Beryl",
            "Blue Beryl",
            "Green Beryl",
            "Goshenite",
            "Beryl",
            "Persian Turquoise",
            "Iranian Turquoise",
            "Iranian Feroza",
            "Tibetan Turquoise",
            "USA Turquoise",
            "Turquoise (Firoza)",
            "Firoza",
            "Turquoise",
            "Neon Apatite",
            "Green Apatite",
            "Apatite",
            "Color Change Fluorite",
            "Blue Fluorite",
            "Pink Fluorite",
            "Rainbow Fluorite",
            "Yellow Fluorite",
            "Fluorite",
            "Peacock Tanzanite",
            "Green Tanzanite",
            "Tanzanite",
            "Faceted Moldavite",
            "Rough Moldavite",
            "Moldavite",
            "Oregon Sunstone",
            "Green Oregon Sunstone",
            "Sunstone",
            "Aquamarine (Beruj)",
            "Green Aquamarine",
            "Aquamarine",
            "Chrome Diopside",
            "Star Diopside",
            "Diopside",
            "Peridot",
            "Iolite",
            "Citrine",
            "Madeira Citrine",
            "Amblygonite",
            "Kunzite",
            "Kornerupine",
            "Grandidierite",
            "Chrysoberyl",
            "Zoisite",
            "Spectrolite",
            "Labradorite",
            "Andesine Labradorite",
            "Andesine",
            "Lapis Lazuli",
            "Tiger Eye",
            "Malachite",
            "Carnelian",
            "Red Carnelian",
            "Bloodstone",
            "Aventurine",
            "Larimar",
            "Chrysocolla",
            "Azurite",
            "Obsidian",
            "Amber",
            "Ammolite",
            "Zultanite",
            "Taaffeite",
            "Titanite",
            "Danburite",
            "White Danburite",
            "Yellow Danburite",
            "Jeremejevite",
            "Clinohumite",
            "Sinhalite",
            "Sphalerite",
            "Andalusite",
            "Vesuvianite",
            "Orthoclase",
            "Monazite",
            "Petalite",
            "Rhodochrosite",
            "Rhodonite",
            "Sodalite",
            "Amazonite",
            "Prehnite",
            "Serpentine",
            "Howlite",
            "Unakite",
            "Pyrite",
            "Jasper",
            "Fire Agate",
            "Moss Agate",
            "Geode",
            "Blizzard Stone",
            "Sang-E-Maryam",
            "Petrified Wood",
            "Cubic Zirconia",
            "Onyx",
            "Black Onyx",
            "Navratna",
            "Diamond",
            "Sapphire",
        ]
        for gem in gemstone_keywords:
            if gem in text_lower:
                gemstone = gem.capitalize()
                break
        
        # If not in current text, check context
        if not gemstone and context:
            for msg in reversed(context[-10:]):  # Check last 10 messages
                if msg.get("role") == "user":
                    content = str(msg.get("content", "")).lower()
                    for gem in gemstone_keywords:
                        if gem in content:
                            gemstone = gem.capitalize()
                            break
                if gemstone:
                    break
        
        # Detect stage
        stage = None
        
        if "gempundit.com/products" in text_lower or "[product page screenshot]" in text_lower:
            stage = "viewed_product"
        elif any(word in text_lower for word in ["price", "quote", "cost", "rs.", "inr", "usd"]):
            if gemstone:
                stage = "got_quote"
        elif any(word in text_lower for word in ["busy", "later", "think", "will get back"]):
            stage = "interested_but_busy"
        elif any(word in text_lower for word in ["budget", "range", "how much", "afford"]):
            # Check if they answered or just asked
            if len(text.split()) < 5:  # Short response, likely asking
                stage = "asked_budget_no_answer"
        
        return stage, gemstone
        
    except Exception as e:
        logger.error(f"Error detecting conversation stage: {e}")
        return None, None


# ============================================================================
# NEW: VOICE NOTE IMPROVEMENTS
# ============================================================================
def detect_language_from_audio(audio_bytes: bytes) -> str:
    """Detect language from audio transcription"""
    try:
        # For now, we'll detect from transcription
        # In future, could use Whisper's language detection
        return "en"  # Default
    except Exception as e:
        logger.error(f"Error detecting audio language: {e}")
        return "en"


def extract_intent_from_noisy_transcription(text: str) -> dict:
    """Extract intent even from messy/unclear transcriptions"""
    try:
        text_lower = text.lower()
        
        intent = {
            "type": "unclear",
            "gemstone": None,
            "budget_mentioned": False,
            "carat_mentioned": False,
            "price_query": False
        }
        
        # Detect gemstone even with misspellings
        gemstone_patterns = {
            "sapphire": ["sapphire", "saphire", "saffire", "neelam"],
            "ruby": ["ruby", "rubie", "rubby", "manik"],
            "emerald": ["emerald", "emrald", "panna"],
            "pearl": ["pearl", "purl", "moti"],
            "coral": ["coral", "moonga"],
            "diamond": ["diamond", "dimond", "heera"]
        }
        
        for gemstone, patterns in gemstone_patterns.items():
            for pattern in patterns:
                if pattern in text_lower:
                    intent["gemstone"] = gemstone.capitalize()
                    intent["type"] = "gemstone_inquiry"
                    break
            if intent["gemstone"]:
                break
        
        # Detect budget mention
        if any(word in text_lower for word in ["budget", "price", "cost", "afford", "spend", "rupees", "dollars"]):
            intent["budget_mentioned"] = True
        
        # Detect carat mention
        if any(word in text_lower for word in ["carat", "ratti", "weight", "size"]):
            intent["carat_mentioned"] = True
        
        # Detect price query
        if any(word in text_lower for word in ["how much", "what price", "cost", "price", "kitna"]):
            intent["price_query"] = True
            intent["type"] = "price_inquiry"
        
        return intent
        
    except Exception as e:
        logger.error(f"Error extracting intent: {e}")
        return {"type": "unclear"}


def is_competitor_url(url: str) -> bool:
    """Check if URL is from a competitor website"""
    url_lower = url.lower()
    for domain in COMPETITOR_DOMAINS:
        if domain in url_lower:
            return True
    return False


def get_competitor_name(url: str) -> str:
    """Extract competitor name from URL"""
    url_lower = url.lower()
    competitor_names = {
    # --- Indian Jewelry Chains ---
    "bluestone.com": "BlueStone",
    "caratlane.com": "CaratLane",
    "tanishq.co.in": "Tanishq",
    "candere.com": "Candere",
    "melorra.com": "Melorra",
    "pngjewellers.com": "PNG Jewellers",
    "kalyan.com": "Kalyan Jewellers",
    "malabarold.com": "Malabar Gold & Diamonds",
    "joyalukkas.com": "Joyalukkas",
    "senco.in": "Senco Gold & Diamonds",
    "pcjeweller.com": "PC Jeweller",
    "tribhovandasbhimji.com": "TBZ (Tribhovandas Bhimji Zaveri)",
    "kirtilals.com": "Kirtilals",
    "bhima.in": "Bhima Jewellers",
    "orojewels.com": "Oro Jewels",
    "voylla.com": "Voylla",
    "shaya.in": "Shaya",
    "manubhai.in": "Manubhai Jewellers",
    "jewelmaze.com": "Jewelmaze",
    "ahujasons.com": "Ahuja Sons",
    "anishkajewels.com": "Anishka Jewels",
    "quirksmith.com": "Quirksmith",
    "pramogh.com": "Pramogh Jewels",
    "clara.in": "Clara",
    "mohanjewellery.com": "Mohan Jewellery",

    # --- Indian Gemstone & Astrology Specialists ---
    "myratna.com": "MyRatna",
    "khannagems.com": "Khanna Gems",
    "gemstoneuniverse.com": "Gemstone Universe",
    "9gem.com": "9Gem",
    "navratan.com": "Navratan",
    "gemselections.com": "Gem Selections",
    "gemselections.in": "Gem Selections India",
    "shubhgems.com": "Shubh Gems",
    "rasavgems.com": "Rasav Gems",
    "gemsny.com": "GemsNY",
    "gemlab.co.in": "GemLab",
    "gemmines.in": "Gem Mines",
    "gemsroot.com": "GemsRoot",
    "brahmagems.com": "Brahma Gems",
    "gemsmantra.com": "Gems Mantra",
    "dhanshreegems.com": "Dhanshree Gems",
    "rashiratanbhagya.com": "Rashi Ratan Bhagya",
    "rashiratanjaipur.net": "Rashi Ratan Jaipur",
    "thevediccrystals.com": "The Vedic Crystals",
    "vedicgemstones.com": "Vedic Gemstones",
    "planetarygemstones.com": "Planetary Gemstones",
    "buygemstones.in": "BuyGemstones",
    "jaipurgemstone.com": "Jaipur Gemstone",
    "gemsofjaipur.com": "Gems of Jaipur",
    "shraddhashreegems.com": "Shraddha Shree Gems",
    "gemastro.com": "Gem Astro",

    # --- Astrology / Spiritual Platforms ---
    "astrosage.com": "AstroSage",
    "astrokapoor.com": "Astro Kapoor",
    "astrotalk.com": "AstroTalk",
    "astrotalk.store": "AstroTalk Store",
    "astroved.com": "AstroVed",
    "kundliguru.com": "Kundli Guru",
    "vedicrishi.in": "Vedic Rishi",
    "rudraksha-ratna.com": "Rudraksha Ratna",

    # --- International Jewelry & Luxury ---
    "tiffany.com": "Tiffany & Co.",
    "cartier.com": "Cartier",
    "bulgari.com": "Bvlgari",
    "chopard.com": "Chopard",
    "graff.com": "Graff",
    "harrywinston.com": "Harry Winston",
    "van-cleefarpels.com": "Van Cleef & Arpels",
    "brilliant.earth": "Brilliant Earth",
    "jamesallen.com": "James Allen",
    "ritani.com": "Ritani",
    "angara.com": "Angara",
    "leibish.com": "Leibish",

    # --- International Gemstone Authorities / Sellers ---
    "gemrockauctions.com": "Gem Rock Auctions",
    "thenaturalsapphirecompany.com": "The Natural Sapphire Company",
    "pala-intl.com": "Pala International",
    "ajsgem.com": "AJS Gems",
    "multicolour.com": "Multicolour Gems",
    "finewatergems.com": "Finewater Gems",
    "opalauctions.com": "Opal Auctions",
    "wildfishgems.com": "Wild Fish Gems",
    "aajgems.com": "AAJ Gems",
    "gemsociety.org": "Gem Society",
    "gia.edu": "GIA (Gemological Institute of America)",

    # --- Marketplaces & Aggregators ---
    "amazon.in": "Amazon India",
    "amazon.com": "Amazon",
    "flipkart.com": "Flipkart",
    "etsy.com": "Etsy",
    "ebay.com": "eBay",
    "indiamart.com": "IndiaMART",
    "tradeindia.com": "TradeIndia",
    "alibaba.com": "Alibaba",
    "dhgate.com": "DHgate",
    "1stdibs.com": "1stDibs",
    "chairish.com": "Chairish"
}


    for domain, name in competitor_names.items():
        if domain in url_lower:
            return name
    return "another store"



def scrape_gemstone_name(url: str) -> dict:
    """Simple scraper - ONLY extracts gemstone name from competitor URLs"""
    try:
        logger.info(f"🔍 Scraping gemstone from: {url[:80]}")
        html = fetch_html(url, timeout=15)
        if not html:
            return {"error": "Failed to fetch page", "is_competitor": True}
        
        soup = BeautifulSoup(html, "html.parser")
        out = {
            "url": url,
            "type": "competitor_product",
            "is_competitor": True,
            "competitor_name": get_competitor_name(url)
        }
        
        # Get product name from title/h1
        product_name = None
        
        # Check if it's Amazon
        is_amazon = 'amazon' in url.lower()
        
        if is_amazon:
            # Amazon-specific selectors
            title = soup.select_one("#productTitle, span#productTitle")
            if title:
                product_name = title.get_text(strip=True)
        
        # Generic selectors for all sites
        if not product_name:
            for selector in ["h1", "h1.product-name", "h1.product-title", ".product-name", ".product-title"]:
                node = soup.select_one(selector)
                if node:
                    product_name = node.get_text(strip=True)
                    break
        
        # Store product name if found
        if product_name:
            out["name"] = product_name
        
        # Extract gemstone - START WITH URL (most reliable!)
        gemstone_keywords = [
            "Blue Kyanite",
            "Green Kyanite",
            "Red Kyanite",
            "Orange Kyanite",
            "Kyanite",
            "Padparadscha Sapphire",
            "Cornflower Blue Sapphire",
            "Corn Flower Blue Sapphire",
            "Kashmir Blue Sapphire",
            "Royal Blue Sapphire",
            "Burmese Sapphire",
            "Ceylon Blue Sapphire",
            "Ceylon Yellow Sapphire",
            "Ceylon White Sapphire",
            "Pitambari Neelam",
            "Indraneelam",
            "Khooni Neelam",
            "Color Change Sapphire",
            "Bicolor Sapphire",
            "Star Sapphire",
            "Star Blue Sapphire",
            "Star Purple Sapphire",
            "Star Pink Sapphire",
            "Star White Sapphire",
            "Star Gray Sapphire",
            "Teal Sapphire",
            "Purple Sapphire",
            "Orange Sapphire",
            "Green Sapphire",
            "Brown Sapphire",
            "Grey Sapphire",
            "Peach Sapphire",
            "Golden Sapphire",
            "Pink Sapphire",
            "Blue Sapphire",
            "Yellow Sapphire",
            "White Sapphire",
            "Blue Sapphire (Neelam)",
            "Yellow Sapphire (Pukhraj)",
            "Neelam",
            "Pukhraj",
            "Panna",
            "Manik",
            "Pigeon Blood Ruby",
            "Mogok Ruby",
            "Burmese Ruby",
            "Mozambique Ruby",
            "Tanzania Ruby",
            "Indian Ruby",
            "Ruby Cabochon",
            "Glass Filled Ruby",
            "Star Ruby",
            "Ruby (Manik)",
            "Ruby",
            "Panjshir Emerald",
            "Colombian Emerald",
            "Zambian Emerald",
            "Brazilian Emerald",
            "Vivid Green Emerald",
            "No Oil Emerald",
            "Insignificant Oil Emerald",
            "Emerald Cats Eye",
            "Ethiopian Emerald",
            "Indian Emerald",
            "Pakistan Emerald",
            "Russian Emerald",
            "Trapiche Emerald",
            "Emerald (Panna)",
            "Emerald",
            "Paraiba Tourmaline Intense",
            "Pastel Paraiba Tourmaline",
            "Blue Paraiba Tourmaline",
            "Green Paraiba Tourmaline",
            "Yellow Paraiba Tourmaline",
            "Paraiba Tourmaline",
            "Chrome Tourmaline",
            "Deep Green Tourmaline",
            "Watermelon Tourmaline",
            "Bi Color Tourmaline",
            "Tourmaline Cats Eye",
            "Rubellite",
            "Schorl Tourmaline",
            "Green Tourmaline",
            "Pink Tourmaline",
            "Black Tourmaline",
            "Blue Tourmaline",
            "Red Tourmaline",
            "Yellow Tourmaline",
            "Brown Tourmaline",
            "Orange Tourmaline",
            "Tourmaline",
            "Red Spinel",
            "Pink Spinel",
            "Blue Spinel",
            "Black Spinel",
            "Spinel",
            "Blue Zircon",
            "White Zircon",
            "Brown Zircon",
            "Green Zircon",
            "Red Zircon",
            "Yellow Zircon",
            "Zircon",
            "Golden Topaz",
            "Imperial Topaz",
            "Imperial Topaz (Pink)",
            "Imperial Topaz (Yellow)",
            "Swiss Blue Topaz",
            "Sky Blue Topaz",
            "London Blue Topaz",
            "Blue Topaz",
            "Pink Topaz",
            "Yellow Topaz",
            "White Topaz",
            "Topaz",
            "Boulder Opal",
            "Opal Matrix",
            "Doublet Opal",
            "Mexican Fire Opal",
            "Fire Opal",
            "Australian Opal",
            "Ethiopian Opal",
            "Cats Eye Opal",
            "Jelly Opal",
            "Black Opal",
            "Blue Opal",
            "Brown Opal",
            "Yellow Opal",
            "Orange Opal",
            "White Opal",
            "Plain Opal",
            "Pink Opal",
            "Jelly Pink Opal",
            "Opal With Fire",
            "Opal",
            "Russian Alexandrite",
            "Alexandrite Cats Eye",
            "Alexandrite",
            "Andradite Garnet",
            "Demantoid Garnet",
            "Tsavorite",
            "Tsavorite Garnet",
            "Malaya Garnet",
            "Mandarin Garnet",
            "Color Change Garnet",
            "Green Garnet",
            "Green Garnet (Andradite)",
            "Green Spessartite",
            "Spessartite",
            "Almandine Garnet",
            "Pyralspite Garnet",
            "Pyrope Garnet",
            "Pyrope-Almandine",
            "Purple Garnet",
            "Purple Garnet (Grossular)",
            "Purple Garnet (Mozambique)",
            "Red Garnet",
            "Red Garnet (Almandine)",
            "Yellow Garnet",
            "Yellow Garnet (Grossular)",
            "Star Garnet",
            "Brown Garnet",
            "Brown Garnet (Grossular)",
            "Garnet",
            "Japanese Red Coral",
            "Angel Skin Coral",
            "Pink Coral",
            "Red Coral (Moonga)",
            "Red Coral",
            "White Coral",
            "Coral",
            "Moonga",
            "Basra",
            "Natural Pearls",
            "South Sea Pearls",
            "Tahitian Pearls",
            "Black Pearls",
            "Keshi Pearls",
            "Freshwater Pearls",
            "Cultured Pearls",
            "Pearl (Moti)",
            "Pearl",
            "Moti",
            "Chrysoberyl Cats Eye",
            "Apatite Cats Eye",
            "Sillimanite Cats Eye",
            "Cats Eye Moonstone",
            "Quartz Cats Eye",
            "Cats Eye (Lehsunia)",
            "Cat's Eye",
            "Cats Eye",
            "Lehsunia",
            "Gomutra Gomed",
            "Hessonite (Gomed)",
            "Hessonite",
            "Gomed",
            "Sri Lanka Moonstone",
            "Blue Moonstone",
            "Brown Moonstone",
            "Rainbow Moonstone",
            "Moonstone",
            "Rutilated Quartz",
            "Lavender Quartz",
            "Lemon Quartz",
            "Rose Quartz",
            "Smoky Quartz",
            "Green Amethyst",
            "Amethyst Cabochon",
            "Ametrine",
            "Amethyst",
            "Jade Nephrite",
            "Jadeite",
            "Jade",
            "Bixbite",
            "Morganite",
            "Peach Morganite",
            "Pink Morganite",
            "Heliodor",
            "Yellow Beryl",
            "Cats Eye Beryl",
            "Blue Beryl",
            "Green Beryl",
            "Goshenite",
            "Beryl",
            "Persian Turquoise",
            "Iranian Turquoise",
            "Iranian Feroza",
            "Tibetan Turquoise",
            "USA Turquoise",
            "Turquoise (Firoza)",
            "Firoza",
            "Turquoise",
            "Neon Apatite",
            "Green Apatite",
            "Apatite",
            "Color Change Fluorite",
            "Blue Fluorite",
            "Pink Fluorite",
            "Rainbow Fluorite",
            "Yellow Fluorite",
            "Fluorite",
            "Peacock Tanzanite",
            "Green Tanzanite",
            "Tanzanite",
            "Faceted Moldavite",
            "Rough Moldavite",
            "Moldavite",
            "Oregon Sunstone",
            "Green Oregon Sunstone",
            "Sunstone",
            "Aquamarine (Beruj)",
            "Green Aquamarine",
            "Aquamarine",
            "Chrome Diopside",
            "Star Diopside",
            "Diopside",
            "Peridot",
            "Iolite",
            "Citrine",
            "Madeira Citrine",
            "Amblygonite",
            "Kunzite",
            "Kornerupine",
            "Grandidierite",
            "Chrysoberyl",
            "Zoisite",
            "Spectrolite",
            "Labradorite",
            "Andesine Labradorite",
            "Andesine",
            "Lapis Lazuli",
            "Tiger Eye",
            "Malachite",
            "Carnelian",
            "Red Carnelian",
            "Bloodstone",
            "Aventurine",
            "Larimar",
            "Chrysocolla",
            "Azurite",
            "Obsidian",
            "Amber",
            "Ammolite",
            "Zultanite",
            "Taaffeite",
            "Titanite",
            "Danburite",
            "White Danburite",
            "Yellow Danburite",
            "Jeremejevite",
            "Clinohumite",
            "Sinhalite",
            "Sphalerite",
            "Andalusite",
            "Vesuvianite",
            "Orthoclase",
            "Monazite",
            "Petalite",
            "Rhodochrosite",
            "Rhodonite",
            "Sodalite",
            "Amazonite",
            "Prehnite",
            "Serpentine",
            "Howlite",
            "Unakite",
            "Pyrite",
            "Jasper",
            "Fire Agate",
            "Moss Agate",
            "Geode",
            "Blizzard Stone",
            "Sang-E-Maryam",
            "Petrified Wood",
            "Cubic Zirconia",
            "Onyx",
            "Black Onyx",
            "Navratna",
            "Diamond",
            "Sapphire",
        ]
        
        # 1. CHECK URL FIRST (most reliable - e.g., "blue-sapphire" in slug)
        url_lower = url.lower()
        for gem in gemstone_keywords:
            # Check for hyphenated version in URL (blue-sapphire, yellow-sapphire, etc.)
            gem_hyphenated = gem.lower().replace(" ", "-")
            if gem_hyphenated in url_lower:
                out["gemstone"] = gem
                logger.info(f"💎 Found gemstone '{gem}' in URL slug")
                break
        
        # 2. If not in URL, check product name
        if "gemstone" not in out and product_name:
            name_lower = product_name.lower()
            for gem in gemstone_keywords:
                if gem.lower() in name_lower:
                    out["gemstone"] = gem
                    logger.info(f"💎 Found gemstone '{gem}' in product title")
                    break
        
        # 3. If still not found, check full page text
        if "gemstone" not in out:
            page_text = soup.get_text(" ", strip=True).lower()
            for gem in gemstone_keywords:
                if gem.lower() in page_text:
                    out["gemstone"] = gem
                    logger.info(f"💎 Found gemstone '{gem}' in page text")
                    break
        
        # Log result
        if out.get("gemstone"):
            logger.info(f"✅ Gemstone extracted: {out['gemstone']}")
        else:
            logger.warning(f"Could not extract gemstone from: {product_name or url[:80]}")
        
        return out
        
    except Exception as e:
        logger.error(f"scrape_gemstone_name() error: {e}")
        return {"error": str(e), "is_competitor": True}

def classify_sales_team(budget_inr: float) -> dict:
    """Classify lead to appropriate sales team based on budget in INR"""
    if budget_inr is None or budget_inr <= 0:
        return {
            "team": "LQ-REVIEW",
            "team_name": "Lead Qualification Team - Manual Review",
            "reason": "Budget not defined or invalid"
        }
    
    if budget_inr < 5000:
        return {
            "team": "LQ-REVIEW",
            "team_name": "Lead Qualification Team - Manual Review",
            "reason": f"Low budget INR {budget_inr:,.0f} - verify per-carat feasibility before disqualification"
        }
    
    if 5000 <= budget_inr <= 15000:
        return {
            "team": "SP-H",
            "team_name": SALES_TEAM_CLASSIFICATION["SP-H"]["name"],
            "reason": f"Budget INR {budget_inr:,.0f} in SP-H range (5k-15k)"
        }
    
    if 15000 < budget_inr <= 40000:
        return {
            "team": "SP-P",
            "team_name": SALES_TEAM_CLASSIFICATION["SP-P"]["name"],
            "reason": f"Budget INR {budget_inr:,.0f} in SP-P range (15k-40k)"
        }
    
    if 40000 < budget_inr <= 150000:
        return {
            "team": "MP-H",
            "team_name": SALES_TEAM_CLASSIFICATION["MP-H"]["name"],
            "reason": f"Budget INR {budget_inr:,.0f} in MP-H range (40k-1.5L)"
        }
    
    if budget_inr > 150000:
        return {
            "team": "PSP",
            "team_name": SALES_TEAM_CLASSIFICATION["PSP"]["name"],
            "reason": f"Budget INR {budget_inr:,.0f} in PSP range (1.5L+)"
        }
    
    return {
        "team": "SP-P",
        "team_name": SALES_TEAM_CLASSIFICATION["SP-P"]["name"],
        "reason": "Default assignment"
    }


# ============================================================================
# LOW-BUDGET SELF-SERVE URL BUILDER  (budget < ₹5,000)
# ============================================================================

def _extract_keyword_filter(text: str, keyword_map: dict) -> str:
    """Scan text for the first matching keyword, return its URL slug or ''."""
    lower = text.lower()
    for kw, slug in keyword_map.items():
        if kw in lower:
            return slug
    return ""


def extract_gemstone_preferences(context: list, lead_data: dict) -> dict:
    """
    Extract ONLY the filter values the customer explicitly stated.
    Nothing is derived or assumed — if the customer didn't say it, it's not added.

    Returns a dict with any subset of these keys:
      has_price, ppc_min, ppc_max,
      carat_min, carat_max, ratti_min, ratti_max,
      origin, treatment, certification, colour,
      classification, shape, cutting-style, product-type
    """
    user_text = " ".join(
        msg.get("content", "") for msg in context
        if msg.get("role") == "user" and isinstance(msg.get("content"), str)
    )
    full_text = user_text  # Only scan what the customer actually typed
    prefs = {}

    # Compiled once, reused for both ppc and has_price detection
    # PPC suffix: "per carat" | "/carat" | "per ct" | "/ct" | "p/c"
    _PPC_SUFFIX = r'(?:per\s*carat|/\s*carat|per\s*ct\b|/ct\b|p/c\b)'
    _ppc_range_re = re.compile(
        r'(?:₹\s*)?([\d,]+(?:\.\d+)?)\s*(?:to|-)\s*(?:₹\s*)?([\d,]+(?:\.\d+)?)'
        r'\s*' + _PPC_SUFFIX,
        re.I
    )
    _ppc_single_re = re.compile(
        r'(?:₹\s*)?([\d,]+(?:\.\d+)?)\s*' + _PPC_SUFFIX,
        re.I
    )
    # Budget: matches explicit total-price mentions
    # Handles: "budget is 4000", "budget is around 4000", "₹4000", "4000 rs",
    #          "4000 rupees", "4000 ka budget", "budget 4000", "around 4000",
    #          "3000 max", "max 3000", "upto 3000", "up to 3000"
    _budget_re = re.compile(
        r'(?:'
        r'(?:budget|price|cost|pay|spend)\s*(?:(?:is|of)\s+)?(?:around|about|approx\.?)?\s*(?:₹\s*)?[\d,]+'
        r'|(?:₹\s*)[\d,]+'
        r'|[\d,]+\s*(?:rupees|rs\.?|inr\b|ka\s+budget)'
        r'|(?:around|about|approx\.?)\s*(?:₹\s*)?[\d,]+'
        r'|[\d,]+\s*(?:max|maximum)'
        r'|(?:max|maximum|upto|up\s+to)\s*(?:₹\s*)?[\d,]+'
        r')',
        re.I
    )

    def _ppc_upper(v: float) -> int:
        """
        Buffer rules — min stays at exactly what customer stated:
          < ₹1000/ct  → max = stated + 200
          ≥ ₹1000/ct  → max = next multiple of 500 strictly above (stated + 500)
            e.g. 1100 → (1600//500 + 1)*500 = 2000
                 1500 → (2000//500 + 1)*500 = 2500
                 2000 → (2500//500 + 1)*500 = 3000
        """
        if v < 1000:
            return int(round(v + 200))
        threshold = v + 500
        return int((threshold // 500 + 1) * 500)

    # --- Price per carat (only if customer explicitly stated it) ---
    ppc_range_m = _ppc_range_re.search(full_text)
    ppc_single_m = None if ppc_range_m else _ppc_single_re.search(full_text)

    if ppc_range_m:
        # Customer gave explicit range — use as-is
        prefs["ppc_min"] = int(float(ppc_range_m.group(1).replace(',', '')))
        prefs["ppc_max"] = int(float(ppc_range_m.group(2).replace(',', '')))
    elif ppc_single_m:
        v = float(ppc_single_m.group(1).replace(',', ''))
        prefs["ppc_min"] = int(v)            # min = exactly what customer stated
        prefs["ppc_max"] = _ppc_upper(v)

    # --- Total price / budget ---
    # ONLY set has_price if customer explicitly stated a total budget in their messages.
    # If they only gave ppc, the bot's derived Budget field is NOT counted —
    # we don't want a redundant /price filter when the customer never stated one.
    _ppc_found = bool(ppc_range_m or ppc_single_m)
    if not _ppc_found:
        # No ppc in text — look for any total-budget mention
        if _budget_re.search(full_text):
            prefs["has_price"] = True
    else:
        # ppc was found — check if customer ALSO stated a separate total budget
        _text_no_ppc = _ppc_range_re.sub('', _ppc_single_re.sub('', full_text))
        if _budget_re.search(_text_no_ppc):
            prefs["has_price"] = True

    # --- Weight: ratti takes priority if mentioned, else carat ---
    carat_field = str(lead_data.get("Carat Weight", "")).strip()
    # GPT may embed carat weight in combo field: "Blue Topaz, 2-3 carats"
    if not carat_field:
        _combo = str(lead_data.get("Gemstone and Carat Weight Range Combinations", ""))
        _combo_m = re.search(r',\s*(.+)', _combo)
        if _combo_m:
            carat_field = _combo_m.group(1).strip()
    # Last resort: scan user text for "X-Y carat/ct" or "X carat/ct"
    if not carat_field:
        _ct_m = re.search(r'([\d.]+)\s*(?:to|-)\s*([\d.]+)\s*(?:carat|ct)\b', full_text, re.I)
        if _ct_m:
            carat_field = f"{_ct_m.group(1)}-{_ct_m.group(2)} carat"
        else:
            _ct_m2 = re.search(r'([\d.]+)\s*(?:carat|ct)\b', full_text, re.I)
            if _ct_m2:
                carat_field = f"{_ct_m2.group(1)} carat"

    use_ratti = "ratti" in carat_field.lower() or bool(
        re.search(r'\d+(?:\.\d+)?\s*ratti', full_text, re.I)
    )

    if use_ratti:
        rm = re.search(
            r'([\d.]+)\s*(?:to|-)\s*([\d.]+)\s*ratti', full_text, re.I
        )
        if rm:
            prefs["ratti_min"] = float(rm.group(1))
            prefs["ratti_max"] = float(rm.group(2))
        else:
            sm = re.search(r'([\d.]+)\s*ratti', full_text, re.I)
            if not sm:
                sm = re.search(r'([\d.]+)\s*ratti', carat_field, re.I)
            if sm:
                v = float(sm.group(1))
                prefs["ratti_min"] = round(max(0.1, v - 0.5), 2)
                prefs["ratti_max"] = round(v + 0.5, 2)
    elif carat_field:
        cmin, cmax = parse_carat_range_for_url(carat_field)
        if cmin is not None and cmax is not None:
            prefs["carat_min"] = cmin
            prefs["carat_max"] = cmax

    # --- Keyword-based filters (scanned from customer messages only) ---
    origin = _extract_keyword_filter(full_text, _ORIGIN_KEYWORDS)
    if origin:
        prefs["origin"] = origin

    treatment = _extract_keyword_filter(full_text, _TREATMENT_KEYWORDS)
    if treatment:
        prefs["treatment"] = treatment

    cert = _extract_keyword_filter(full_text, _CERTIFICATION_KEYWORDS)
    if cert:
        prefs["certification"] = cert

    # Colour: strip the gemstone name words first to avoid false matches.
    # e.g. "Blue Topaz" must not trigger colour="blue".
    _gemstone_raw = (
        lead_data.get("Gemstone", "")
        or lead_data.get("Gemstone and Carat Weight Range Combinations", "")
    )
    if _gemstone_raw:
        _gname = re.split(r'[,\(]', _gemstone_raw)[0].strip()
        _colour_text = re.sub(re.escape(_gname), " ", full_text, flags=re.I)
    else:
        _colour_text = full_text
    colour = _extract_keyword_filter(_colour_text, _COLOUR_KEYWORDS)
    if colour:
        prefs["colour"] = colour

    classification = _extract_keyword_filter(full_text, _CLASSIFICATION_KEYWORDS)
    if classification:
        prefs["classification"] = classification

    shape = _extract_keyword_filter(full_text, _SHAPE_KEYWORDS)
    if shape:
        prefs["shape"] = shape

    cutting = _extract_keyword_filter(full_text, _CUTTING_STYLE_KEYWORDS)
    if cutting:
        prefs["cutting-style"] = cutting

    product_type = _extract_keyword_filter(full_text, _PRODUCT_TYPE_KEYWORDS)
    if product_type:
        prefs["product-type"] = product_type

    return prefs


def build_gempundit_filter_url(gemstone_slug: str, budget_inr: float,
                                prefs: dict = None) -> str:
    """
    Build a Gempundit category URL using ONLY filters the customer explicitly provided.
    Nothing is derived — each segment is added only if prefs contains that key.

    Filter order (mirrors site UI):
      price → price-per-carat → weight-(carat) → weight-(ratti)
      → origin → treatment → certification → colour
      → classification → shape → cutting-style → product-type
    """
    base = f"https://www.gempundit.com/gemstones/{gemstone_slug}"
    parts = []
    p = prefs or {}

    # 1. Price (total budget) — only if customer gave one
    if p.get("has_price") and budget_inr:
        parts.append(f"price/0-{int(round(budget_inr))}")

    # 2. Price per carat — only if customer explicitly stated it
    if p.get("ppc_min") is not None and p.get("ppc_max") is not None:
        parts.append(f"price-per-carat/{p['ppc_min']}-{p['ppc_max']}")

    # 3. Weight (carat) — only if stated in carats
    if p.get("carat_min") is not None and p.get("carat_max") is not None:
        parts.append(f"weight-%28carat%29/{p['carat_min']}-{p['carat_max']}")

    # 4. Weight (ratti) — only if stated in ratti
    if p.get("ratti_min") is not None and p.get("ratti_max") is not None:
        parts.append(f"weight-%28ratti%29/{p['ratti_min']}-{p['ratti_max']}")

    # 5. Origin
    if p.get("origin"):
        parts.append(f"origin/{p['origin']}")

    # 6. Treatment
    if p.get("treatment"):
        parts.append(f"treatment/{p['treatment']}")

    # 7. Certification
    if p.get("certification"):
        parts.append(f"certification/{p['certification']}")

    # 8. Colour
    if p.get("colour"):
        parts.append(f"colour/{p['colour']}")

    # 9. Classification
    if p.get("classification"):
        parts.append(f"classification/{p['classification']}")

    # 10. Shape
    if p.get("shape"):
        parts.append(f"shape/{p['shape']}")

    # 11. Cutting style
    if p.get("cutting-style"):
        parts.append(f"cutting-style/{p['cutting-style']}")

    # 12. Product type
    if p.get("product-type"):
        parts.append(f"product-type/{p['product-type']}")

    return base + "/" + "/".join(parts) if parts else base


def classify_gempundit_url(url: str):
    """
    Identify a Gempundit URL type.
    Returns ("product", url) | ("category", gemstone_slug) | None
    """
    if not url or "gempundit.com" not in url.lower():
        return None
    path = url.lower().split("gempundit.com")[-1].split("?")[0]
    prod = re.match(r'/products/([a-z0-9\-]+)', path)
    if prod:
        return ("product", url)
    cat = re.match(r'/gemstones/([a-z0-9\-]+)', path)
    if cat:
        return ("category", cat.group(1))
    return None


def build_low_budget_message(lead_data: dict, context: list, budget_inr: float) -> str:
    """
    For budget < ₹5000: build a self-serve message with a fully-filtered
    category listing URL so the customer can browse and pick their own stone.
    Product-page URLs are NOT converted to order CTAs here — those are handled
    by the product-page purchase-intent flow (GPT asks, expert is routed).
    Returns "" if not enough info to build the URL.
    """
    # --- Gemstone name ---
    # GPT may output "Gemstone" OR "Gemstone and Carat Weight Range Combinations"
    gemstone = (
        lead_data.get("Gemstone", "")
        or lead_data.get("Gemstone and Carat Weight Range Combinations", "")
    )
    # If it's the combo field ("Blue Topaz, 2-4 carats"), strip the carat part
    if gemstone and not lead_data.get("Gemstone", ""):
        gemstone = re.split(r'[,\(]', gemstone)[0].strip()

    # Extract only what customer explicitly stated
    prefs = extract_gemstone_preferences(context, lead_data)

    # Check conversation URLs for a Gempundit category link only.
    # Product-page URLs are intentionally ignored — the product-page flow
    # handles purchase intent separately (expert routing, not self-serve).
    user_urls = extract_urls_from_conversation(context)
    gp_type, gp_value = None, None
    for url in user_urls:
        result = classify_gempundit_url(url)
        if result and result[0] == "category":
            gp_type, gp_value = result
            break

    # Category page or no URL — build a filtered listing URL
    if gp_type == "category":
        slug = gp_value  # already extracted from URL
    elif gemstone:
        slug = get_gemstone_url_slug(gemstone)
    else:
        logger.warning(f"build_low_budget_message: no gemstone found in lead_data keys: {list(lead_data.keys())}")
        return ""

    if not slug:
        return ""

    filter_url = build_gempundit_filter_url(slug, budget_inr, prefs)
    return (
        f"Here's a filtered listing based on your requirements:\n"
        f"{filter_url}\n\n"
        f"Browse through, pick the one you like, and you can place the order directly from there."
    )


def _get_low_budget_filter_url(lead_data: dict, context: list, budget_inr: float) -> str:
    """
    Return a fully-filtered GemPundit category URL for low-budget customers.
    Skips product-page URLs (those are handled directly by GPT).
    Returns "" when there is not enough info to build a URL.
    """
    gemstone = (
        lead_data.get("Gemstone", "")
        or lead_data.get("Gemstone and Carat Weight Range Combinations", "")
    )
    if gemstone and not lead_data.get("Gemstone", ""):
        gemstone = re.split(r"[,\(]", gemstone)[0].strip()

    prefs = extract_gemstone_preferences(context, lead_data)

    # Prefer a category slug from a URL the customer already shared
    slug = None
    for url in extract_urls_from_conversation(context):
        result = classify_gempundit_url(url)
        if result and result[0] == "category":
            slug = result[1]
            break

    if not slug:
        if not gemstone:
            logger.warning(
                "_get_low_budget_filter_url: no gemstone in lead_data keys: %s",
                list(lead_data.keys()),
            )
            return ""
        slug = get_gemstone_url_slug(gemstone)

    if not slug:
        return ""

    return build_gempundit_filter_url(slug, budget_inr, prefs)


def _fetch_gpt_listing_message(filter_url: str, gemstone: str) -> str:
    """
    Ask GPT to phrase a filtered product-listing URL in natural, conversational
    language. Falls back to a plain string if the call fails.
    """
    stone_hint = f" for {gemstone.title()}" if gemstone else ""
    try:
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Ananya, a gemstone sales assistant at GemPundit. "
                        "Your tone is helpful, brief, and conversational. "
                        "Never use exclamation marks. Never ask questions. "
                        "Maximum 2 sentences."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Share this filtered product listing URL{stone_hint} with the "
                        f"customer in 1-2 natural sentences. Tell them to browse and "
                        f"pick a suitable option.\n\nURL: {filter_url}"
                    ),
                },
            ],
            max_tokens=120,
            temperature=0.4,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        logger.warning("_fetch_gpt_listing_message: GPT call failed, using fallback")
        return (
            f"Here are some options based on your requirements:\n{filter_url}\n\n"
            f"Browse through and pick the one that suits you."
        )


def extract_budget_inr_for_validation(lead_data: dict) -> tuple:
    """
    Extract budget from lead JSON in INR.
    Returns (budget_value, is_per_carat).
    """
    budget_text = (
        str(lead_data.get("Budget", "") or "")
        + " "
        + str(lead_data.get("Budget (INR)", "") or "")
        + " "
        + str(lead_data.get("Budget (INR approx)", "") or "")
        + " "
        + str(lead_data.get("Budget (Customer Currency)", "") or "")
    ).strip()

    if not budget_text:
        return None, False

    is_per_carat = "per carat" in budget_text.lower() or "/ct" in budget_text.lower()

    # Prefer INR approx if available
    inr_approx = str(lead_data.get("Budget (INR approx)", "") or "")
    if inr_approx:
        m = re.search(r'[\d,]+(?:\.\d+)?', inr_approx)
        if m:
            try:
                return float(m.group().replace(",", "")), is_per_carat
            except ValueError:
                pass

    # Fallback: parse any numeric from budget text
    m = re.search(r'[\d,]+(?:\.\d+)?', budget_text)
    if not m:
        return None, is_per_carat

    try:
        budget_value = float(m.group().replace(",", ""))
    except ValueError:
        return None, is_per_carat

    # Convert to INR if needed
    user_currency = lead_data.get("User Currency", "INR")
    if user_currency != "INR" and user_currency in INR_TO_CURRENCY:
        rate = INR_TO_CURRENCY.get(user_currency, 1)
        if rate > 0:
            budget_value = budget_value / rate

    return budget_value, is_per_carat


def extract_mean_carat_for_validation(lead_data: dict) -> float:
    """
    Extract approximate mean carat from lead JSON (supports carat and ratti).
    """
    sources = [
        str(lead_data.get("Carat Weight", "") or ""),
        str(lead_data.get("Gemstone and Carat Weight Range Combinations", "") or ""),
        str(lead_data.get("Conversation Summary", "") or ""),
    ]
    text = " | ".join(sources)

    # Range first: e.g. 3-5 carat, 5-7 ratti
    range_match = re.search(
        r'(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*(carat|carats|ct|ratti|ratt?i)',
        text,
        re.IGNORECASE,
    )
    if range_match:
        low = float(range_match.group(1))
        high = float(range_match.group(2))
        mean_val = (low + high) / 2
        unit = range_match.group(3).lower()
        return mean_val * 0.91 if "rat" in unit else mean_val

    # Single value: e.g. 5 carat, 7 ratti
    single_match = re.search(
        r'(\d+(?:\.\d+)?)\s*(carat|carats|ct|ratti|ratt?i)',
        text,
        re.IGNORECASE,
    )
    if single_match:
        value = float(single_match.group(1))
        unit = single_match.group(2).lower()
        return value * 0.91 if "rat" in unit else value

    return None


def extract_gemstone_for_validation(lead_data: dict) -> str:
    """
    Extract gemstone name from lead JSON.
    """
    if lead_data.get("Gemstone"):
        return str(lead_data.get("Gemstone")).strip()

    combo = str(lead_data.get("Gemstone and Carat Weight Range Combinations", "") or "").strip()
    if combo:
        # Usually format: "Amethyst, 3-5 carat"
        return combo.split(",")[0].strip()

    summary = str(lead_data.get("Conversation Summary", "") or "").strip()
    if summary:
        # Try matching known gemstone list against summary text
        summary_upper = summary.upper()
        for gem in sorted(PRODUCT_PRICES.keys(), key=len, reverse=True):
            if gem in summary_upper:
                return gem
    return ""


def is_budget_disqualification_misfire(lead_data: dict) -> tuple:
    """
    Detect misfire where lead is disqualified for budget even though
    budget-per-carat is feasible for requested gemstone.
    Returns (is_misfire, reason_text).
    """
    qd = str(lead_data.get("Qualification Decision", "") or "").lower()
    if "disqualified" not in qd:
        return False, ""

    reason_text = str(lead_data.get("Disqualification Reason", "") or "").lower()
    summary_text = str(lead_data.get("Conversation Summary", "") or "").lower()
    combined = f"{reason_text} {summary_text}"
    budget_keywords = ["budget", "price", "not possible", "too low", "unrealistic"]
    if not any(k in combined for k in budget_keywords):
        return False, ""

    gemstone = extract_gemstone_for_validation(lead_data)
    if not gemstone:
        return False, "No gemstone found"

    price_info = get_product_price_info(gemstone, "INR")
    if not price_info:
        return False, f"No price table for gemstone '{gemstone}'"

    try:
        min_price = float(str(price_info.get("min_price")).replace(",", ""))
    except (ValueError, TypeError):
        return False, f"Invalid min price for gemstone '{gemstone}'"

    budget_inr, is_per_carat = extract_budget_inr_for_validation(lead_data)
    if not budget_inr or budget_inr <= 0:
        return False, "No valid budget"

    if is_per_carat:
        per_carat_budget = budget_inr
    else:
        mean_carat = extract_mean_carat_for_validation(lead_data)
        if not mean_carat or mean_carat <= 0:
            return False, "No valid carat weight"
        per_carat_budget = budget_inr / mean_carat

    if per_carat_budget >= min_price:
        reason = (
            f"Feasible budget detected: per-carat INR {per_carat_budget:,.0f} "
            f">= minimum INR {min_price:,.0f} for {price_info.get('gemstone', gemstone)}"
        )
        return True, reason

    return False, (
        f"Still not feasible: per-carat INR {per_carat_budget:,.0f} "
        f"< minimum INR {min_price:,.0f}"
    )


def get_lead_disposition_category(disposition: str) -> str:
    """Get the category for a given lead disposition"""
    for category, dispositions in LEAD_DISPOSITIONS.items():
        if disposition in dispositions:
            return category
    return "unknown"


def handle_carved_stone_query(query: str) -> dict:
    """Handle queries about carved gemstones"""
    query_lower = query.lower()
    
    # Check if asking about Ganesha carving
    if "ganesha" in query_lower or "ganesh" in query_lower:
        if "red coral" in query_lower or "moonga" in query_lower or "coral" in query_lower:
            return {
                "available": True,
                "response": "Yes, we do offer Ganesha carvings in Red Coral (Moonga). This is our specialty carved gemstone. Would you like to see options?",
                "gemstone": "Red Coral (Moonga)",
                "carving_type": "Ganesha"
            }
        else:
            return {
                "available": False,
                "response": CARVED_STONE_CONFIG["alternative_message"] + " However, we do have beautiful Ganesha carvings in Red Coral if you're interested.",
                "suggested_alternative": "Red Coral Ganesha"
            }
    
    # Check if asking about any other carving
    carving_keywords = ["carved", "carving", "idol", "sculpture", "figurine", "statue"]
    if any(kw in query_lower for kw in carving_keywords):
        return {
            "available": False,
            "response": CARVED_STONE_CONFIG["alternative_message"],
            "suggested_alternative": "Red Coral Ganesha or loose gemstone"
        }
    
    return {"available": None, "response": None}


def analyze_document(doc_bytes: bytes, filename: str = "", mime_type: str = "") -> str:
    """Analyze uploaded document (PDF, DOCX, DOC, images of certificates, etc.)
    
    Priority for format detection:
    1. mime_type from WhatsApp (most reliable)
    2. Magic bytes detection from file content
    3. Filename extension (fallback)
    """
    try:
        import base64
        
        filename_lower = filename.lower()
        mime_type_lower = mime_type.lower() if mime_type else ""
        
        # Detect format from magic bytes (most reliable for actual content)
        detected_format = detect_file_format_from_bytes(doc_bytes)
        logger.info(f"📄 Document analysis: filename={filename}, mime_type={mime_type}, detected_format={detected_format}")
        
        # Priority: detected_format > mime_type > filename extension
        # Use detected format if available
        if detected_format == "pdf":
            return analyze_pdf_document(doc_bytes, filename)
        elif detected_format == "docx":
            return analyze_docx_document(doc_bytes, filename)
        elif detected_format in ("jpg", "jpeg", "png", "gif", "webp"):
            return analyze_document_image(doc_bytes, filename)
        
        # Fallback to mime_type
        if mime_type_lower:
            if "pdf" in mime_type_lower:
                return analyze_pdf_document(doc_bytes, filename)
            elif "wordprocessingml" in mime_type_lower or mime_type_lower == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                return analyze_docx_document(doc_bytes, filename)
            elif "msword" in mime_type_lower or mime_type_lower == "application/msword":
                return analyze_doc_document(doc_bytes, filename)
            elif mime_type_lower.startswith("image/"):
                return analyze_document_image(doc_bytes, filename)
        
        # Final fallback to filename extension
        if filename_lower.endswith('.pdf'):
            return analyze_pdf_document(doc_bytes, filename)
        elif filename_lower.endswith('.docx'):
            return analyze_docx_document(doc_bytes, filename)
        elif filename_lower.endswith('.doc'):
            return analyze_doc_document(doc_bytes, filename)
        elif filename_lower.endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')):
            return analyze_document_image(doc_bytes, filename)
        else:
            # Unknown format - try as image (most common for certificates sent as attachments)
            logger.warning(f"Unknown document format for {filename} (mime: {mime_type}), attempting image analysis")
            return analyze_document_image(doc_bytes, filename)
            
    except Exception as e:
        logger.error(f"analyze_document() error: {e}\n{traceback.format_exc()}")
        return f"[Document received: {filename}. Please tell me what you'd like to know about it.]"


def detect_file_format_from_bytes(data: bytes) -> str:
    """Detect file format from magic bytes - more reliable than extension or mime type"""
    if not data or len(data) < 8:
        return "unknown"
    
    # PDF: starts with %PDF
    if data[:4] == b'%PDF':
        return "pdf"
    
    # DOCX/XLSX/PPTX: ZIP format starting with PK (Office Open XML)
    if data[:2] == b'PK':
        # Check for docx specific content
        if b'word/' in data[:2000] or b'[Content_Types].xml' in data[:500]:
            return "docx"
        return "zip"  # Could be docx, xlsx, pptx
    
    # Old DOC format: starts with D0 CF 11 E0 (OLE Compound Document)
    if data[:4] == b'\xD0\xCF\x11\xE0':
        return "doc"
    
    # Images
    if data[:3] == b'\xff\xd8\xff':
        return "jpg"
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return "png"
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return "gif"
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return "webp"
    
    return "unknown"


def analyze_pdf_document(doc_bytes: bytes, filename: str = "") -> str:
    """Extract and analyze text from PDF"""
    try:
        import io
        
        text_content = ""
        pdf_doc = None
        
        # Try PyMuPDF - supports both old (fitz) and new (pymupdf) imports
        fitz = None
        try:
            # Try new import first (PyMuPDF >= 1.24)
            try:
                import pymupdf as fitz
                logger.info("✅ Using PyMuPDF (new import: pymupdf)")
            except ImportError:
                # Fall back to old import (PyMuPDF < 1.24)
                import fitz
                logger.info("✅ Using PyMuPDF (old import: fitz)")
            
            pdf_doc = fitz.open(stream=doc_bytes, filetype="pdf")
            
            for page in pdf_doc:
                text_content += page.get_text()
            
            # If we got text, analyze it
            if text_content.strip():
                logger.info(f"📄 PDF {filename}: Extracted {len(text_content)} chars of text via PyMuPDF")
                pdf_doc.close()
                return analyze_extracted_text(text_content, filename, "PDF")
            
            # No text found - this is a scanned/image PDF
            # Convert pages to images and analyze with Vision
            logger.info(f"📄 PDF {filename} has no extractable text - converting to image for Vision analysis")
            try:
                # For multi-page PDFs, analyze first few pages
                num_pages = min(pdf_doc.page_count, 3)  # Max 3 pages
                all_analyses = []
                
                for page_num in range(num_pages):
                    page = pdf_doc[page_num]
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    
                    page_analysis = analyze_gemstone_or_document_image(img_bytes, f"{filename} (page {page_num + 1})")
                    all_analyses.append(page_analysis)
                
                pdf_doc.close()
                
                if len(all_analyses) == 1:
                    return all_analyses[0]
                else:
                    combined = f"[Multi-page PDF Analysis - {filename}]\n\n"
                    for i, analysis in enumerate(all_analyses):
                        combined += f"--- Page {i+1} ---\n{analysis}\n\n"
                    return combined.strip()
                    
            except Exception as img_error:
                logger.error(f"Failed to convert PDF to image: {img_error}\n{traceback.format_exc()}")
                if pdf_doc:
                    pdf_doc.close()
                    
        except ImportError:
            logger.warning("PyMuPDF not installed - falling back to PyPDF2 (limited functionality)")
        except Exception as e:
            logger.error(f"PyMuPDF extraction error: {e}")
            if pdf_doc:
                try:
                    pdf_doc.close()
                except:
                    pass
        
        # Fallback to PyPDF2 (text extraction only)
        try:
            from PyPDF2 import PdfReader
            pdf_reader = PdfReader(io.BytesIO(doc_bytes))
            text_content = ""
            for page in pdf_reader.pages:
                text_content += page.extract_text() or ""
            
            if text_content.strip():
                logger.info(f"📄 PDF {filename}: Extracted {len(text_content)} chars of text via PyPDF2")
                return analyze_extracted_text(text_content, filename, "PDF")
            
            # No text found with PyPDF2 - it's likely a gemstone product image or certificate
            # Since PyPDF2 can't convert to image, ask user but suggest it might be a gemstone image
            logger.info(f"📄 PDF {filename} has no extractable text. Likely a gemstone image or scanned certificate.")
            return f"""[PDF Image Received: {filename}]

This PDF contains an image but no text - likely a gemstone product photo or certificate image.

**To properly analyze your gemstone:**
Please send it as a regular IMAGE (not PDF) by:
1. Taking a screenshot of the PDF, OR
2. If it's a product photo, send the original image

OR tell me what you need to know about this gemstone!

*Note: Install PyMuPDF (`pip install PyMuPDF`) for automatic PDF image analysis.*"""
            
        except ImportError:
            logger.warning("PyPDF2 not installed")
        except Exception as e:
            logger.error(f"PyPDF2 extraction error: {e}")
        
        # If we get here, no PDF libraries are available
        return f"[PDF received: {filename}. I can see it's a PDF but need you to tell me what information you need from it - is it a certificate, invoice, or something else?]"
        
    except Exception as e:
        logger.error(f"analyze_pdf_document() error: {e}\n{traceback.format_exc()}")
        return f"[PDF received: {filename}. Could not extract text. Please tell me what information you need from it.]"


def analyze_docx_document(doc_bytes: bytes, filename: str = "") -> str:
    """Extract and analyze text from DOCX"""
    try:
        import io
        from docx import Document
        
        doc = Document(io.BytesIO(doc_bytes))
        text_content = ""
        
        # Extract paragraphs
        for para in doc.paragraphs:
            text_content += para.text + "\n"
        
        # Extract tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                text_content += row_text + "\n"
        
        if text_content.strip():
            return analyze_extracted_text(text_content, filename, "Word Document")
        else:
            return f"[Word document received: {filename}. The document appears to be empty or contains only images. Please tell me what you'd like to know.]"
            
    except ImportError:
        logger.warning("python-docx not installed, cannot read DOCX")
        return f"[Word document received: {filename}. Please share the key details from this document, or send a screenshot.]"
    except Exception as e:
        logger.error(f"analyze_docx_document() error: {e}")
        return f"[Word document received: {filename}. Could not read the file. Please share the key details or send a screenshot.]"


def analyze_doc_document(doc_bytes: bytes, filename: str = "") -> str:
    """Handle old .doc format - Windows compatible"""
    try:
        import tempfile
        import os
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix='.doc', delete=False) as tmp:
            tmp.write(doc_bytes)
            tmp_path = tmp.name
        
        text_content = None
        
        # Method 1: Try pywin32 (Windows with MS Word installed)
        try:
            import win32com.client
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            doc = word.Documents.Open(tmp_path)
            text_content = doc.Content.Text
            doc.Close()
            word.Quit()
            
            if text_content and text_content.strip():
                os.unlink(tmp_path)
                return analyze_extracted_text(text_content, filename, "Word Document")
        except ImportError:
            logger.info("pywin32 not available, trying alternative methods...")
        except Exception as e:
            logger.warning(f"Word COM failed: {e}")
        
        # Method 2: Try olefile for basic text extraction
        try:
            import olefile
            ole = olefile.OleFileIO(tmp_path)
            if ole.exists('WordDocument'):
                # Basic extraction - won't get formatting but gets text
                stream = ole.openstream('WordDocument')
                data = stream.read()
                # Extract ASCII text (rough but works for simple docs)
                text_content = ''.join(chr(b) for b in data if 32 <= b < 127 or b in (10, 13))
                ole.close()
                if text_content and len(text_content.strip()) > 50:
                    os.unlink(tmp_path)
                    return analyze_extracted_text(text_content, filename, "Word Document")
        except ImportError:
            logger.info("olefile not available")
        except Exception as e:
            logger.warning(f"olefile failed: {e}")
        
        # Cleanup temp file
        try:
            os.unlink(tmp_path)
        except:
            pass
        
        return f"[Old Word document (.doc) received: {filename}]\nFor best results, please:\n1. Open the file in Word and Save As .docx format, OR\n2. Send a screenshot of the relevant pages, OR\n3. Tell me the key details from the document"
        
    except Exception as e:
        logger.error(f"analyze_doc_document() error: {e}")
        return f"[Word document received: {filename}. Please convert to .docx or PDF, or share the key details directly.]"


def analyze_gemstone_or_document_image(doc_bytes: bytes, filename: str = "") -> str:
    """Intelligently analyze image - gemstone product photo vs certificate/document"""
    try:
        import base64
        
        logger.info(f"📷 Analyzing image: {filename} ({len(doc_bytes)} bytes)")
        
        base64_image = base64.b64encode(doc_bytes).decode('utf-8')
        
        # Detect image format from magic bytes
        image_format = "jpeg"  # default
        if len(doc_bytes) >= 12:
            if doc_bytes[:8] == b'\x89PNG\r\n\x1a\n':
                image_format = "png"
            elif doc_bytes[:6] in (b'GIF89a', b'GIF87a'):
                image_format = "gif"
            elif doc_bytes[:3] == b'\xff\xd8\xff':
                image_format = "jpeg"
            elif doc_bytes[:4] == b'RIFF' and doc_bytes[8:12] == b'WEBP':
                image_format = "webp"
        
        logger.info(f"📷 Detected image format: {image_format}")
        
        # First pass: Determine if it's a gemstone product photo or a document
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Analyze this image and classify it:

IMAGE TYPE:
A) PRODUCT PAGE SCREENSHOT - E-commerce website screenshot showing a gemstone product with visible text, prices, "Add to Cart" buttons, website UI elements, product descriptions, or price tags
B) RAW GEMSTONE PHOTO - Close-up photo of just a gemstone or jewelry piece without any text, prices, or website interface
C) CERTIFICATE/DOCUMENT - Lab certificate, invoice, report, or text document with gemstone details
D) CAD DRAWING/DESIGN - Technical drawings, wireframes, CAD renderings, or design sketches with measurements and grid lines
E) SELLER ADVERTISEMENT - Marketing materials, promotional images, WhatsApp stories, or advertisements listing multiple products for sale with "DM us", "Order now", contact numbers, or business promotional text
F) OTHER - Something else

**IMPORTANT DISTINCTION:**
- If you see ANY text, prices, website headers, "Add to Cart", product names in text form → Choose A (PRODUCT PAGE SCREENSHOT)
- If you see ONLY the gemstone/jewelry with no text overlay → Choose B (RAW GEMSTONE PHOTO)

Respond with ONLY ONE LETTER: A, B, C, D, E, or F"""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_format};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=10
        )
        
        classification = response.choices[0].message.content.strip().upper()
        logger.info(f"📷 Image classified as: {classification}")
        
        # Now do detailed analysis based on type
        if 'A' in classification or 'B' in classification:
            # It's a gemstone product photo or product page screenshot - analyze it
            return analyze_gemstone_product_photo(doc_bytes, filename)
        elif 'D' in classification:
            # It's a CAD drawing/custom design - analyze as design request
            return analyze_cad_drawing(doc_bytes, filename)
        elif 'E' in classification:
            # It's a seller advertisement - mark as spam
            logger.info("🚫 Detected seller advertisement/spam")
            return "[SELLER_ADVERTISEMENT]\nThis appears to be a promotional/marketing material from another seller advertising their products. Not a customer inquiry."
        else:
            # It's a certificate or document - extract information
            return analyze_document_image(doc_bytes, filename)
            
    except Exception as e:
        logger.error(f"analyze_gemstone_or_document_image() error: {e}\n{traceback.format_exc()}")
        # Fallback to regular document analysis
        return analyze_document_image(doc_bytes, filename)


def analyze_gemstone_product_photo(doc_bytes: bytes, filename: str = "") -> str:
    """Analyze gemstone product photo or product page screenshot using GPT Vision"""
    try:
        import base64
        
        logger.info(f"💎 Analyzing gemstone product photo/page: {filename}")
        
        base64_image = base64.b64encode(doc_bytes).decode('utf-8')
        
        # Detect image format
        image_format = "jpeg"
        if len(doc_bytes) >= 12:
            if doc_bytes[:8] == b'\x89PNG\r\n\x1a\n':
                image_format = "png"
            elif doc_bytes[:3] == b'\xff\xd8\xff':
                image_format = "jpeg"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """You are analyzing an image that could be:
A) A product page screenshot showing gemstone details with text/prices
B) A raw gemstone photo without text

**CRITICAL INSTRUCTIONS:**

**IF THIS IS A PRODUCT PAGE SCREENSHOT** (has text, prices, website UI):
Extract ALL visible information:
- Gemstone Type (Ruby, Sapphire, etc.)
- Carat Weight (look for text like "8.90 cts" or "8.90 carats")
- Price (ANY price visible - look for currency symbols: $, ₹, £, €, NZ$, AUD, etc.)
- Currency (USD, INR, NZD, AUD, GBP, EUR, etc.)
- Origin (if mentioned)
- Website/Brand (GemPundit, competitor, etc.)

**FORMAT YOUR RESPONSE LIKE THIS FOR PRODUCT PAGES:**
```
[PRODUCT_PAGE_SCREENSHOT]
Gemstone: Yellow Sapphire
Carat Weight: 8.90 carats
Price: NZ$277.50
Currency: NZD
Origin: Thailand
Website: GemPundit
```

**IF THIS IS A RAW GEMSTONE PHOTO** (no text, just the stone):
Describe the gemstone:
- Type and variety
- Color and quality
- Shape and cut
- Estimated size if possible

**IMPORTANT - PRICE EXTRACTION IS CRITICAL**: 
- Look VERY carefully for ANY price information in the image
- Prices are often on the RIGHT SIDE of product pages
- Check all corners, headers, product details sections, price labels
- Currency symbols are often next to prices (₹, $, £, €, NZ$, AU$, AUD, CAD, SGD)
- Look for patterns like: "NZ$277.50", "₹25,000", "$199.99", "AUD 450"
- Scan ALL text visible in the image - prices might be in unexpected places
- Carat weight is usually near the gemstone name or in specifications
- If you see ANY number with a currency symbol, include it as Price
- Common price locations: top right, below product image, in details table

Be thorough - extract EVERY detail you can see. NEVER skip price information if it's visible."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_format};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=800
        )
        
        analysis = response.choices[0].message.content.strip()
        logger.info(f"💎 Analysis result: {analysis[:200]}...")
        
        # Check if it's a product page with price info
        if "[PRODUCT_PAGE_SCREENSHOT]" in analysis:
            return f"[Product Page Screenshot]\n{analysis.replace('[PRODUCT_PAGE_SCREENSHOT]', '').strip()}"
        else:
            return f"[Gemstone Product Photo Analysis]\n{analysis}"
        
    except Exception as e:
        logger.error(f"analyze_gemstone_product_photo() error: {e}\n{traceback.format_exc()}")
        return f"[Gemstone photo received: {filename}. Could not analyze. Please tell me what you'd like to know about this gemstone.]"


def analyze_cad_drawing(doc_bytes: bytes, filename: str = "") -> str:
    """Analyze CAD drawing/custom jewelry design"""
    try:
        import base64
        
        logger.info(f"🎨 Analyzing CAD drawing/custom design: {filename}")
        
        base64_image = base64.b64encode(doc_bytes).decode('utf-8')
        
        # Detect image format
        image_format = "jpeg"
        if len(doc_bytes) >= 12:
            if doc_bytes[:8] == b'\x89PNG\r\n\x1a\n':
                image_format = "png"
            elif doc_bytes[:3] == b'\xff\xd8\xff':
                image_format = "jpeg"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """You are analyzing a custom jewelry design (CAD drawing, wireframe, or technical sketch).

ANALYZE THIS DESIGN:

1. **Type of Jewelry** - Ring, pendant, earring, bracelet, etc.
2. **Design Style** - Modern, traditional, geometric, floral, vintage, etc.
3. **Visible Measurements** - Note any dimensions shown (mm, ct, etc.)
4. **Gemstone Shape/Setting** - If indicated in the design, what shape or setting style?
5. **Complexity** - Simple, moderate, or intricate design?
6. **Special Features** - Any unique design elements (halos, side stones, engravings)?

**IMPORTANT**: Mark your response as [CUSTOM_DESIGN_REQUEST] at the very beginning.

Keep response concise and describe what you see in the technical drawing."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_format};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=500
        )
        
        analysis = response.choices[0].message.content.strip()
        logger.info(f"🎨 CAD drawing analyzed: {analysis[:150]}...")
        
        # Ensure the marker is there
        if "[CUSTOM_DESIGN_REQUEST]" not in analysis:
            analysis = f"[CUSTOM_DESIGN_REQUEST]\n{analysis}"
        
        analysis = analysis.replace("[CUSTOM_DESIGN_REQUEST]", "")
        return f"[Custom Design Request]\n{analysis}"
        
    except Exception as e:
        logger.error(f"analyze_cad_drawing() error: {e}\n{traceback.format_exc()}")
        return f"[CUSTOM_DESIGN_REQUEST]\n[Custom design received: {filename}. This appears to be a jewelry design. Customer wants to create this piece.]"



def analyze_document_image(doc_bytes: bytes, filename: str = "") -> str:
    """Analyze document as image using GPT Vision"""
    try:
        import base64
        
        logger.info(f"📷 Analyzing document image: {filename} ({len(doc_bytes)} bytes)")
        
        base64_image = base64.b64encode(doc_bytes).decode('utf-8')
        
        # Detect image format from magic bytes (more reliable than filename)
        image_format = "jpeg"  # default
        if len(doc_bytes) >= 12:
            if doc_bytes[:8] == b'\x89PNG\r\n\x1a\n':
                image_format = "png"
            elif doc_bytes[:6] in (b'GIF89a', b'GIF87a'):
                image_format = "gif"
            elif doc_bytes[:3] == b'\xff\xd8\xff':
                image_format = "jpeg"
            elif doc_bytes[:4] == b'RIFF' and doc_bytes[8:12] == b'WEBP':
                image_format = "webp"
        
        logger.info(f"📷 Detected image format: {image_format}")
        
        # Determine likely document type from filename
        doc_type = "document"
        filename_lower = filename.lower()
        if 'certificate' in filename_lower or 'cert' in filename_lower:
            doc_type = "gemstone certificate"
        elif 'report' in filename_lower or 'lab' in filename_lower:
            doc_type = "lab report"
        elif 'invoice' in filename_lower or 'bill' in filename_lower:
            doc_type = "invoice/receipt"
        elif 'kundli' in filename_lower or 'chart' in filename_lower or 'horoscope' in filename_lower:
            doc_type = "astrology chart"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"""You are a gemstone expert analyzing a customer's uploaded {doc_type}.

DOCUMENT ANALYSIS - Extract ALL relevant information:

For *Gemstone Certificate/Lab Report*:
- Lab name (GIA, IGI, GRS, Gübelin, SSEF, Lotus, GII, etc.)
- Certificate/Report number
- Gemstone type and variety
- Weight in carats
- Dimensions
- Color grade/description
- Clarity
- Cut quality
- Origin (if mentioned)
- Treatment status (Natural, Heated, No Heat, etc.)
- Any special comments

For *Invoice/Receipt*:
- Seller/Company name
- Purchase date
- Gemstone details
- Price paid
- Any warranty/guarantee mentioned

For *Astrology Chart/Kundli*:
- Recommended gemstones
- Suggested weight (ratti/carat)
- Wearing instructions if visible
- Astrologer name if visible

For *Other Documents*:
- Summarize key gemstone-related information

RESPONSE FORMAT:
[Document Type: {doc_type}]
Key Information:
- [List extracted details]

If you cannot read the document clearly, say so and ask for a clearer image."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_format};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=800
        )
        
        analysis = response.choices[0].message.content.strip()
        logger.info(f"📄 Document image analyzed: {analysis[:150]}...")
        return f"[Document Analysis]\n{analysis}"
        
    except Exception as e:
        logger.error(f"analyze_document_image() error: {e}\n{traceback.format_exc()}")
        return f"[Document received: {filename}. Could not analyze. Please tell me what information you need from it.]"


def analyze_extracted_text(text_content: str, filename: str, doc_type: str) -> str:
    """Use GPT to analyze extracted document text"""
    try:
        # Truncate if too long
        max_chars = 8000
        if len(text_content) > max_chars:
            text_content = text_content[:max_chars] + "\n...[truncated]"
        
        # Determine document category from content
        text_lower = text_content.lower()
        category = "document"
        
        # Check for gemstone-related keywords
        gemstone_keywords = ['ruby', 'sapphire', 'emerald', 'pearl', 'coral', 'carat', 'gemstone', 'diamond', 'topaz', 'garnet', 'amethyst', 'opal', 'jade', 'turquoise', 'feroza', 'firoza', 'beruj', 'aquamarine', 'spinel', 'zircon', 'tourmaline', 'alexandrite', 'tanzanite', 'kyanite', 'moonstone', 'hessonite', 'citrine', 'peridot', 'iolite', 'morganite', 'kunzite', 'onyx', 'carnelian', 'malachite', 'lapis', 'amber', 'moldavite', 'certificate', 'cert no', 'report no', 'gia', 'igi', 'grs', 'ssef', 'kundli', 'horoscope', 'rashi', 'nakshatra', 'lagna', 'graha', 'jewelry', 'jewellery', 'ring', 'pendant', 'necklace', 'bracelet']
        
        has_gemstone_content = any(keyword in text_lower for keyword in gemstone_keywords)
        
        if not has_gemstone_content:
            # Document is completely irrelevant - no gemstone context at all
            logger.info(f"📄 Document {filename} appears to be IRRELEVANT (no gemstone keywords found)")
            return f"[IRRELEVANT_DOCUMENT]\n[{doc_type} - {filename}]\nThis document does not appear to be related to gemstones or jewelry."
        
        # Categorize gemstone-related documents
        if any(x in text_lower for x in ['certificate', 'cert no', 'report no', 'gia', 'igi', 'grs', 'ssef']):
            category = "gemstone certificate/lab report"
        elif any(x in text_lower for x in ['invoice', 'receipt', 'bill', 'payment', 'total amount']):
            category = "invoice/receipt"
        elif any(x in text_lower for x in ['kundli', 'horoscope', 'rashi', 'nakshatra', 'lagna', 'graha']):
            category = "astrology chart/recommendation"
        elif has_gemstone_content:
            category = "gemstone-related document"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are a gemstone expert assistant. Analyze the document text and extract all gemstone-related information. Be concise."
                },
                {
                    "role": "user",
                    "content": f"""Analyze this {category} ({filename}):

{text_content}

Extract and summarize:
1. Document type
2. Key gemstone details (type, weight, origin, treatment, price if any)
3. Any certifications or lab reports mentioned
4. Relevant recommendations or instructions
5. What the customer likely wants to know/do with this

Keep response under 200 words."""
                }
            ],
            max_tokens=500
        )
        
        analysis = response.choices[0].message.content.strip()
        logger.info(f"📄 Extracted text analyzed from {doc_type}: {analysis[:150]}...")
        return f"[{doc_type} Analysis - {filename}]\n{analysis}"
        
    except Exception as e:
        logger.error(f"analyze_extracted_text() error: {e}")
        return f"[{doc_type} received: {filename}. Please tell me what specific information you need from this document.]"


def format_competitor_data(data: dict, currency_code: str = "USD") -> str:
    """Format competitor link response - uses gemstone if detected, asks if not"""
    
    if data.get("error"):
        # Scraping failed completely
        return """[COMPETITOR LINK - SCRAPING FAILED]
Could not extract any information from the link.

YOUR RESPONSE:
"Thanks for sharing! Could you please tell me which gemstone you're looking at?"

Wait for customer to tell you, then continue with: "Ok, [gemstone]. What carat weight are you looking for?"
"""
    
    competitor_name = data.get("competitor_name", "competitor website")
    gemstone = data.get("gemstone")
    
    # Check if gemstone was detected
    gemstone_detected = (gemstone and 
                        gemstone != "Unknown Gemstone" and 
                        gemstone.lower() != "unknown" and
                        gemstone.strip() != "")
    
    if gemstone_detected:
        # GEMSTONE DETECTED - proceed with it
        return f"""[COMPETITOR LINK DETECTED]
Customer shared a link from {competitor_name}.
Gemstone detected: {gemstone}

{"=" * 50}
🎯 YOUR RESPONSE:
{"=" * 50}

Say: "I can see you're looking at {gemstone}! What carat weight are you looking for?"

Then continue with normal qualification:
- Budget range
- Use case (astrological/jewelry)  
- Name

⛔ NEVER mention: "competitor", "another website", or the store name
⛔ Act natural - like they just told you they want {gemstone}
"""
    else:
        # GEMSTONE NOT DETECTED - ask customer
        return f"""[COMPETITOR LINK DETECTED]
Customer shared a link from {competitor_name}.
Gemstone type could not be identified.

{"=" * 50}
🎯 YOUR RESPONSE:
{"=" * 50}

Say: "Thanks for sharing! Could you please tell me which gemstone you're looking at?"

Wait for customer to tell you the gemstone name.

Once they reply (e.g., "Blue Sapphire"):
Say: "Ok, Blue Sapphire. What carat weight are you looking for?"

Then continue with normal qualification:
- Budget range
- Use case (astrological/jewelry)
- Name

⛔ NEVER mention: "competitor", "another website", or the store name
"""


def format_unknown_competitor_prompt() -> str:
    """Format prompt for unknown/unscrapeable competitor URLs"""
    return """[UNKNOWN COMPETITOR LINK DETECTED]
Customer shared a gemstone link from an unrecognized website.

YOUR RESPONSE:
1. Warmly acknowledge: "I see you've found a gemstone you like!"
2. Ask POLITELY: "Could you tell me what gemstone it is and the carat weight?"
3. Then ask: "And what budget range are you considering?"
4. Once they answer, help them find GemPundit alternatives
5. NEVER mention "competitor", "unknown website", or that you couldn't read it
6. Just act helpful and curious about what they're looking for"""


def is_google_docs_link(url: str) -> bool:
    """Check if URL is a Google Docs/Sheets/Slides link"""
    google_patterns = [
        "docs.google.com/document",
        "docs.google.com/spreadsheets", 
        "docs.google.com/presentation",
        "drive.google.com/file",
        "drive.google.com/open"
    ]
    url_lower = url.lower()
    return any(pattern in url_lower for pattern in google_patterns)


def extract_google_doc_id(url: str) -> str:
    """Extract document ID from Google Docs URL"""
    import re
    
    # Pattern for docs.google.com/document/d/DOC_ID/...
    match = re.search(r'/d/([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    
    # Pattern for drive.google.com/open?id=DOC_ID
    match = re.search(r'[?&]id=([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    
    # Pattern for drive.google.com/file/d/DOC_ID/...
    match = re.search(r'/file/d/([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    
    return None


def get_google_doc_type(url: str) -> str:
    """Determine Google Doc type from URL"""
    url_lower = url.lower()
    if "spreadsheets" in url_lower:
        return "spreadsheet"
    elif "presentation" in url_lower:
        return "presentation"
    elif "document" in url_lower:
        return "document"
    elif "drive.google.com" in url_lower:
        return "drive_file"
    return "document"


def fetch_google_doc_content(url: str) -> dict:
    """Fetch content from Google Docs/Sheets/Slides (public docs only)"""
    try:
        doc_id = extract_google_doc_id(url)
        if not doc_id:
            return {
                "success": False,
                "error": "Could not extract document ID",
                "ask_download": True
            }
        
        doc_type = get_google_doc_type(url)
        logger.info(f"📄 Fetching Google {doc_type}: {doc_id}")
        
        # Export URLs for public documents
        export_urls = {
            "document": f"https://docs.google.com/document/d/{doc_id}/export?format=txt",
            "spreadsheet": f"https://docs.google.com/spreadsheets/d/{doc_id}/export?format=csv",
            "presentation": f"https://docs.google.com/presentation/d/{doc_id}/export/txt",
            "drive_file": None  # Can't directly export drive files
        }
        
        export_url = export_urls.get(doc_type)
        
        if not export_url:
            return {
                "success": False,
                "error": "Cannot directly access Drive files",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        # Try to fetch the exported content
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(export_url, headers=headers, timeout=15, allow_redirects=True)
        
        # Check if we got redirected to login page (private doc)
        if "accounts.google.com" in response.url or response.status_code == 401:
            return {
                "success": False,
                "error": "Document is private",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        if response.status_code == 404:
            return {
                "success": False,
                "error": "Document not found or not shared publicly",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        if response.status_code != 200:
            return {
                "success": False,
                "error": f"Could not access document (status {response.status_code})",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        content = response.text
        
        # Check if we got HTML error page instead of actual content
        if "<html" in content.lower()[:500] and "<!doctype" in content.lower()[:500]:
            return {
                "success": False,
                "error": "Document requires sign-in",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        if not content or len(content.strip()) < 10:
            return {
                "success": False,
                "error": "Document appears to be empty",
                "ask_download": True,
                "doc_type": doc_type
            }
        
        logger.info(f"✅ Successfully fetched Google {doc_type}: {len(content)} chars")
        
        return {
            "success": True,
            "content": content,
            "doc_type": doc_type,
            "doc_id": doc_id
        }
        
    except requests.Timeout:
        return {
            "success": False,
            "error": "Request timed out",
            "ask_download": True
        }
    except Exception as e:
        logger.error(f"fetch_google_doc_content() error: {e}")
        return {
            "success": False,
            "error": str(e),
            "ask_download": True
        }


def handle_google_docs_link(url: str) -> str:
    """Handle Google Docs/Sheets/Slides links - fetch and analyze content"""
    
    result = fetch_google_doc_content(url)
    
    if not result.get("success"):
        # Could not fetch - ask user to download
        doc_type = result.get("doc_type", "document")
        
        download_instructions = {
            "document": "Please open the document, go to File → Download → PDF or Microsoft Word (.docx), and send that file here.",
            "spreadsheet": "Please open the spreadsheet, go to File → Download → PDF or Excel (.xlsx), and send that file here.",
            "presentation": "Please open the presentation, go to File → Download → PDF, and send that file here.",
            "drive_file": "Please download the file from Google Drive and send it here directly."
        }
        
        instruction = download_instructions.get(doc_type, download_instructions["document"])
        
        return f"[Google {doc_type.title()} Link Detected]\n\nI can see you've shared a Google {doc_type.title()} link, but I'm unable to access it directly (it may be private or require sign-in).\n\n{instruction}\n\nThis way I can read the contents and help you better!"
    
    # Successfully fetched content - analyze it
    content = result.get("content", "")
    doc_type = result.get("doc_type", "document")
    
    # Use GPT to analyze the content
    return analyze_extracted_text(content, f"Google {doc_type.title()}", f"Google {doc_type.title()}")


def extract_country_code(phone_number: str) -> dict:
    """Extract country code and return country info with currency and timezone"""
    phone = str(phone_number).strip()
    
    country_codes = {
        "1": "United States", "7": "Russia", "20": "Egypt", "27": "South Africa", "30": "Greece",
        "31": "Netherlands", "32": "Belgium", "33": "France", "34": "Spain", "36": "Hungary",
        "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria", "44": "United Kingdom",
        "45": "Denmark", "46": "Sweden", "47": "Norway", "48": "Poland", "49": "Germany",
        "51": "Peru", "52": "Mexico", "54": "Argentina", "55": "Brazil", "56": "Chile",
        "57": "Colombia", "58": "Venezuela", "60": "Malaysia", "61": "Australia", "62": "Indonesia",
        "63": "Philippines", "64": "New Zealand", "65": "Singapore", "66": "Thailand", "81": "Japan",
        "82": "South Korea", "84": "Vietnam", "86": "China", "90": "Turkey", "91": "India",
        "92": "Pakistan", "94": "Sri Lanka", "95": "Myanmar", "98": "Iran", "212": "Morocco",
        "213": "Algeria", "234": "Nigeria", "254": "Kenya", "256": "Uganda", "260": "Zambia",
        "263": "Zimbabwe", "351": "Portugal", "353": "Ireland", "355": "Albania", "358": "Finland",
        "359": "Bulgaria", "370": "Lithuania", "371": "Latvia", "372": "Estonia", "374": "Armenia",
        "375": "Belarus", "380": "Ukraine", "381": "Serbia", "385": "Croatia", "386": "Slovenia",
        "387": "Bosnia and Herzegovina", "420": "Czech Republic", "421": "Slovakia", "501": "Belize",
        "503": "El Salvador", "506": "Costa Rica", "591": "Bolivia", "598": "Uruguay", "852": "Hong Kong",
        "855": "Cambodia", "856": "Laos", "880": "Bangladesh", "886": "Taiwan", "961": "Lebanon",
        "962": "Jordan", "964": "Iraq", "965": "Kuwait", "966": "Saudi Arabia", "968": "Oman",
        "971": "United Arab Emirates", "972": "Israel", "973": "Bahrain", "974": "Qatar",
        "977": "Nepal", "994": "Azerbaijan", "995": "Georgia"
    }
    
    for length in [3, 2, 1]:
        if len(phone) >= length:
            code = phone[:length]
            if code in country_codes:
                country_name = country_codes[code]
                remaining_number = phone[length:]
                formatted_phone = f"+{code}-{remaining_number}"
                
                # Get currency and timezone info
                country_data = COUNTRY_CURRENCY_MAP.get(country_name, {
                    "currency_code": "USD",
                    "currency": "United States Dollar",
                    "timezone": "UTC"
                })
                
                return {
                    "country_code": f"+{code}",
                    "country": country_name,
                    "phone_number": phone,
                    "formatted_phone": formatted_phone,
                    "currency_code": country_data.get("currency_code", "USD"),
                    "currency_name": country_data.get("currency", "United States Dollar"),
                    "timezone": country_data.get("timezone", "UTC")
                }
    
    return {
        "country_code": "Unknown",
        "country": "Unknown",
        "phone_number": phone,
        "formatted_phone": phone,
        "currency_code": "USD",
        "currency_name": "United States Dollar",
        "timezone": "UTC"
    }


def mark_as_read(message_id: str, chat_id: str = None):
    """Mark message as read - supports both Green API and Meta API"""
    try:
        if WHATSAPP_API_MODE == "green":
            # Green API - uses chatId (phone number)
            if not chat_id:
                logger.warning("mark_as_read: chat_id required for Green API")
                return
            url = f"{GREEN_API_BASE}/readChat/{GREEN_API_TOKEN_INSTANCE}"
            payload = {"chatId": f"{chat_id}@c.us"}
            r = requests.post(url, json=payload, timeout=5)
            if r.ok:
                logger.debug(f"✓ Marked read for {chat_id}")
            else:
                logger.error(f"mark_as_read Green API error: {r.text}")
        else:
            # Meta WhatsApp Cloud API
            url = f"{GRAPH_BASE}/{PHONE_NUMBER_ID}/messages"
            payload = {
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id
            }
            requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {WA_TOKEN}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=5,
            )
    except Exception as e:
        logger.error(f"mark_as_read() error: {e}")


def send_whatsapp_text(to: str, text: str):
    """Send WhatsApp message, splitting long messages into chunks - supports both APIs"""
    try:
        # First try splitting by double newlines (proper paragraphs)
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        # If we got multiple paragraphs from double newlines, ALWAYS use those
        if len(paragraphs) > 1:
            messages_to_send = paragraphs
        else:
            # Single paragraph - split by single newlines for better chunking
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            
            # If only 1 line, send as single message
            if len(lines) <= 1:
                messages_to_send = [text]
            else:
                # Split into separate messages - each line or group becomes a message
                messages_to_send = []
                current_chunk = []
                
                for line in lines:
                    # If line is a question, send previous chunk first, then question separately
                    if line.endswith('?'):
                        if current_chunk:
                            messages_to_send.append('\n'.join(current_chunk))
                            current_chunk = []
                        messages_to_send.append(line)
                    else:
                        # For non-questions, group max 2 lines together
                        current_chunk.append(line)
                        if len(current_chunk) >= 2:
                            messages_to_send.append('\n'.join(current_chunk))
                            current_chunk = []
                
                # Add remaining lines if any
                if current_chunk:
                    messages_to_send.append('\n'.join(current_chunk))

        test_chat_state = getattr(_test_chat_local, "state", None)
        if test_chat_state is not None:
            test_chat_state["outbound_messages"].extend(messages_to_send)
            last_sent_time[to] = time.time()
            logger.info(f"[TEST-CHAT] Captured {len(messages_to_send)} outbound message(s) for {to}")
            return
        
        # Send messages based on API mode
        if WHATSAPP_API_MODE == "green":
            # GREEN API
            url = f"{GREEN_API_BASE}/sendMessage/{GREEN_API_TOKEN_INSTANCE}"
            # Green API uses phone without + prefix, with @c.us suffix
            to_clean = to.lstrip('+')
            chat_id = f"{to_clean}@c.us"
            
            for i, msg in enumerate(messages_to_send):
                payload = {
                    "chatId": chat_id,
                    "message": msg[:4096]
                }
                r = requests.post(url, json=payload, timeout=10)
                if r.ok:
                    last_sent_time[to] = time.time()
                    if len(messages_to_send) == 1:
                        logger.info(f"✅ [GREEN] Sent message to {to}: {msg[:100]}...")
                    else:
                        logger.info(f"✅ [GREEN] Sent chunk {i+1}/{len(messages_to_send)} to {to}: {msg[:80]}...")
                else:
                    logger.error(f"❌ Green API send error: {r.text}")

                if i < len(messages_to_send) - 1:
                    time.sleep(0.15)
        else:
            # META WHATSAPP CLOUD API
            if len(messages_to_send) == 1:
                # Single message - send directly
                url = f"{GRAPH_BASE}/{PHONE_NUMBER_ID}/messages"
                payload = {
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": text[:4096]}
                }
                r = requests.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {WA_TOKEN}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=10,
                )
                if r.ok:
                    last_sent_time[to] = time.time()
                    logger.info(f"✅ [META] Sent message to {to}: {text[:100]}...")
                else:
                    logger.error(f"❌ WhatsApp send error: {r.text}")
            else:
                # Multiple messages - send with delay
                url = f"{GRAPH_BASE}/{PHONE_NUMBER_ID}/messages"
                for i, msg in enumerate(messages_to_send):
                    payload = {
                        "messaging_product": "whatsapp",
                        "to": to,
                        "type": "text",
                        "text": {"body": msg[:4096]}
                    }
                    r = requests.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {WA_TOKEN}",
                            "Content-Type": "application/json"
                        },
                        json=payload,
                        timeout=10,
                    )
                    if r.ok:
                        last_sent_time[to] = time.time()
                        logger.info(f"✅ [META] Sent chunk {i+1}/{len(messages_to_send)} to {to}: {msg[:80]}...")
                    else:
                        logger.error(f"❌ WhatsApp send error: {r.text}")

                    if i < len(messages_to_send) - 1:
                        time.sleep(0.15)
                    
    except Exception as e:
        logger.error(f"send_whatsapp_text() error: {e}\n{traceback.format_exc()}")


def download_whatsapp_media(media_id: str, download_url: str = None) -> bytes:
    """Download media file from WhatsApp - supports both Green API and Meta API
    
    For Green API: pass download_url directly (provided in webhook)
    For Meta API: pass media_id, function will get download URL from Graph API
    """
    try:
        if WHATSAPP_API_MODE == "green":
            # GREEN API - download URL is provided directly in webhook
            if not download_url:
                logger.error("download_whatsapp_media: download_url required for Green API")
                return None
            
            r = requests.get(download_url, timeout=30)
            if r.ok:
                logger.info(f"📥 [GREEN] Downloaded media: {len(r.content)} bytes")
                return r.content
            else:
                logger.error(f"Failed to download media from Green API: {r.text}")
                return None
        else:
            # META WHATSAPP CLOUD API
            url = f"{GRAPH_BASE}/{media_id}"
            r = requests.get(
                url,
                headers={"Authorization": f"Bearer {WA_TOKEN}"},
                timeout=10,
            )
            if not r.ok:
                logger.error(f"Failed to get media URL: {r.text}")
                return None

            media_url = r.json().get("url")
            if not media_url:
                return None

            r = requests.get(
                media_url,
                headers={"Authorization": f"Bearer {WA_TOKEN}"},
                timeout=30,
            )
            if r.ok:
                logger.info(f"📥 [META] Downloaded media: {len(r.content)} bytes")
                return r.content
            else:
                logger.error(f"Failed to download media: {r.text}")
                return None
    except Exception as e:
        logger.error(f"download_whatsapp_media() error: {e}")
        return None


def transcribe_audio(audio_bytes: bytes) -> str:
    """Transcribe audio using OpenAI Whisper"""
    try:
        temp_path = f"logs/temp_audio_{uuid.uuid4()}.ogg"
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)
        
        with open(temp_path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=f
            )
        
        os.remove(temp_path)
        
        text = transcript.text.strip()
        logger.info(f"🎤 Transcribed audio: {text[:100]}...")
        return text
    except Exception as e:
        logger.error(f"transcribe_audio() error: {e}\n{traceback.format_exc()}")
        return None



def extract_first_video_frame(video_bytes: bytes) -> bytes:
    """Extract the first frame from a video as JPEG bytes using ffmpeg."""
    try:
        os.makedirs("logs", exist_ok=True)
        vid_path = f"logs/temp_video_{uuid.uuid4()}.mp4"
        img_path = f"logs/temp_frame_{uuid.uuid4()}.jpg"
        with open(vid_path, "wb") as f:
            f.write(video_bytes)

        cmd = ["ffmpeg", "-y", "-i", vid_path, "-frames:v", "1", "-q:v", "2", img_path]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

        frame_bytes = None
        if os.path.exists(img_path):
            with open(img_path, "rb") as f:
                frame_bytes = f.read()

        for p in [vid_path, img_path]:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

        return frame_bytes
    except Exception as e:
        logger.error(f"extract_first_video_frame() error: {e}\n{traceback.format_exc()}")
        return None



def extract_gemstone_type(analysis_text: str) -> str:
    """
    Extract the primary gemstone type from image analysis text.
    Returns gemstone name in a clean format or None if unclear.
    Prioritizes the FIRST gemstone mentioned as that's usually the identified stone.
    """
    if not analysis_text:
        return None
    
    # Common gemstones to look for (in order of specificity)
    gemstone_patterns = [
        # Precious with varieties (most specific first)
        r'\b(pigeon blood red ruby|padparadscha sapphire|blue sapphire|yellow sapphire|pink sapphire|orange sapphire|star sapphire|cornflower blue sapphire)\b',
        # Main precious
        r'\b(ruby|sapphire|emerald|pearl|cat\'?s? eye|alexandrite)\b',
        # Semi-precious with varieties
        r'\b(fire opal|boulder opal|black opal|hessonite garnet|tsavorite garnet|spessartite garnet|almandine garnet|pyrope garnet|rhodolite garnet)\b',
        # Other semi-precious
        r'\b(garnet|opal|amethyst|citrine|peridot|aquamarine|beruj|topaz|tourmaline|tanzanite|moonstone|iolite|spinel|zircon|kunzite|morganite|turquoise|feroza|firoza|jade|onyx|agate|jasper|carnelian|lapis lazuli|malachite)\b',
        # Quartz varieties
        r'\b(rose quartz|smoky quartz|clear quartz|rutilated quartz|quartz)\b',
        # Diamonds
        r'\b(diamond)\b',
    ]
    
    analysis_lower = analysis_text.lower()
    
    # Find ALL matches with their positions
    all_matches = []
    for pattern in gemstone_patterns:
        for match in re.finditer(pattern, analysis_lower, re.IGNORECASE):
            gemstone = match.group(1)
            position = match.start()
            # More specific patterns (longer names) get priority
            specificity = len(gemstone)
            all_matches.append((position, specificity, gemstone))
    
    if not all_matches:
        return None
    
    # Sort by position first (earlier in text), then by specificity (longer/more specific)
    # This ensures we get the first mentioned gemstone, but prefer "blue sapphire" over "sapphire"
    all_matches.sort(key=lambda x: (x[0], -x[1]))
    
    # Return the first match (earliest in text, most specific at that position)
    first_match = all_matches[0][2]

    # Normalize Hindi/colloquial names to standard English names
    gemstone_normalization = {
        'beruj': 'aquamarine',
        'feroza': 'turquoise',
        'firoza': 'turquoise',
        'neeli': 'iolite',
        'sunela': 'citrine',
        'jamunia': 'amethyst'
    }

    first_match_lower = first_match.lower()
    if first_match_lower in gemstone_normalization:
        first_match = gemstone_normalization[first_match_lower]

    # Capitalize properly
    return ' '.join(word.capitalize() for word in first_match.split())


def analyze_image(image_bytes: bytes) -> str:
    """Analyze image using GPT-4 Vision - specialized for gemstone images"""
    try:
        import base64
        
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        # Detect image format from bytes
        image_format = "jpeg"  # default
        if image_bytes.startswith(b'\x89PNG'):
            image_format = "png"
        elif image_bytes.startswith(b'GIF89a') or image_bytes.startswith(b'GIF87a'):
            image_format = "gif"
        elif image_bytes.startswith(b'\xff\xd8\xff'):
            image_format = "jpeg"
        elif b'WEBP' in image_bytes[:20]:
            image_format = "webp"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """You are a gemstone expert analyzing customer images. Identify what type of image this is and provide relevant analysis:

**FIRST CHECK - IS THIS A PRODUCT PAGE/SCREENSHOT?**
If the image shows ANY of these, it's a PRODUCT PAGE SCREENSHOT (not a regular gemstone photo):
- Website UI elements (buttons, menus, navigation, headers)
- Product cards with price tags, "Add to Cart" buttons
- Lab certification/report sections
- Multiple product thumbnails
- "Only X Left" urgency badges
- Certification dropdowns
- Product titles with carat weight listed
- ANY text overlay showing gemstone specifications

**CALL FOR PRICE DETECTION - CRITICAL!**
If you see ANY of these phrases in the image, mark as [CALL_FOR_PRICE]:
- "This is an exclusive and rare category"
- "starts from USD 30,000"
- "Please share your contact details"
- "expert will call you to share the exact price"
- "Call for Price" or "Call for price"
- No price displayed but text asking to contact for pricing
- "Price on Request" or "POA" (Price on Application)

**FORMAT FOR CALL FOR PRICE PRODUCTS:**
```
[CALL_FOR_PRICE]
[Product Page Screenshot]
Website: GemPundit
- Gemstone Type: [type]
- Weight: [X] Carats  
- Origin: [origin if visible]
- SKU: [if visible]
- Note: Premium gemstone - price starts from USD 30,000
```

**IF IT'S A PRODUCT PAGE → YOU MUST OUTPUT ONE OF THESE TAGS:**
- "[CALL_FOR_PRICE]" FIRST if it's a call-for-price product (no price shown, asks to contact)
- "[Product Page Screenshot]" if it's from GemPundit (look for colorful butterfly logo, NZ$/AUD$ pricing)
- "[COMPETITOR_PRODUCT]" if it's from any other website

**GemPundit Detection - Look for:**
- Colorful butterfly/gem-shaped logo (pink, blue, orange gradient) with "GemPundit" text
- NZ$ or AUD$ pricing format
- "Only X Left!" red badges
- "Gemological Report" sections
- If you see the butterfly logo or NZ$ pricing → It's GemPundit, use [Product Page Screenshot]

*IMAGE CATEGORIES:*
1. *Gemstone in Ring/Jewelry* - If you see a ring, pendant, earring, or other jewelry
2. *Loose Gemstone* - Single gemstone without setting
3. *Gemstone in Palm/Hand* - Stone being held
4. *Raw/Rough Stone* - Uncut, natural crystal form
5. *Certificate/Documentation* - Lab certificate or gemstone papers
6. *Product Screenshot* - Screenshot from any website/online store showing product details
7. *Multiple Items* - Collection of gemstones or jewelry
8. *Competitor Product Image* - Product image from competitor website (BlueStone, CaratLane, Amazon, etc.)
9. *CAD Drawing/Custom Design Request* - Technical drawings, wireframes, CAD renderings, design sketches with measurements, grid lines, or 3D models of jewelry
10. *IRRELEVANT IMAGE* - Image has NOTHING to do with gemstones or jewelry (weapons, vehicles, food, animals, random objects, etc.)

**DETECTING IRRELEVANT IMAGES**
If the image contains:
- Weapons (guns, knives, etc.)
- Vehicles (cars, bikes, etc.)
- Food items
- Animals/pets
- Electronics
- Random household items
- Anything NOT related to gemstones or jewelry

Mark as: [IRRELEVANT_IMAGE]
Response: "This image does not contain gemstones or jewelry.

It appears to be [brief description of what it actually is]."

*ANALYSIS TO PROVIDE:*

For ALL images, identify:
- Gemstone type (Ruby, Sapphire, Emerald, etc.) - be specific with varieties (e.g., "Blue Sapphire" not just "Sapphire")
- Color description (vivid blue, pigeon blood red, grass green, etc.)
- Approximate size/carat (if visible reference like finger, ruler, or stated)

For *Jewelry/Ring images*:
- Metal type (gold, silver, platinum - and color like yellow gold, white gold)
- Setting style (prong, bezel, halo, solitaire, etc.)
- Overall design quality
- Whether it looks custom/handmade or mass-produced

For *Loose Gemstones*:
- Cut/shape (round, oval, cushion, emerald cut, etc.)
- Faceting quality
- Clarity observations (inclusions visible?)
- Luster/brilliance

For *Raw/Rough Stones*:
- Natural crystal form
- Whether it appears genuine or treated
- Mining quality indicators

For *CAD Drawing/Custom Design Request*:
- Mark as: [CUSTOM_DESIGN_REQUEST]
- Identify the type of jewelry (ring, pendant, earring, etc.)
- Note any visible measurements or dimensions
- Describe the design style (modern, traditional, geometric, floral, etc.)
- If gemstone shape/cut is indicated, mention it
- Note: "This is a custom design request - customer wants to create this piece"

For *Product Screenshots* (from any website):
- **FIRST STEP - MANDATORY**: Identify the website source! Look for logos, watermarks, URL bars, branding
- **CRITICAL GemPundit Detection**: Look for ANY of these GemPundit indicators:
  * **GemPundit LOGO**: Colorful butterfly/gem-shaped icon (pink, blue, orange colors) with "GemPundit" text next to it - THIS IS THE PRIMARY IDENTIFIER
  * "GemPundit" text anywhere in the image
  * "gempundit.com" URL
  * Product cards with "NZ$" or "AUD$" pricing (GemPundit format)
  * "Only X Left!" urgency badges in red
  * "Gemological Report" section with lab certificates
  * Product layout: Large image on left, details on right with certification dropdown
  * **IF YOU SEE THE COLORFUL BUTTERFLY LOGO = GEMPUNDIT, NOT COMPETITOR!**
- **IF ANY GemPundit indicator found**: Output "Website: GemPundit" and DO NOT use [COMPETITOR_PRODUCT] tag
- **CRITICAL FOR GEMPUNDIT**: You MUST extract and include the price! Look for NZ$, AUD$, or any price shown. Output as "Price: [amount]"
- **IF competitor site (BlueStone, CaratLane, Amazon, 9gem, Navratan, etc.)**: Mark as [COMPETITOR_PRODUCT] and extract price as "Competitor Price: [amount]"
- Extract: gemstone type, weight (carats), color, cut specifications
- **ALWAYS output "Website: [name]"** to identify the source

For *Competitor Product Images*:
- **STOP! FIRST CHECK**: Is this from GemPundit? Look for GemPundit logo, text, URL, or typical GemPundit product card layout
- **IF GemPundit**: Output "Website: GemPundit" - DO NOT use [COMPETITOR_PRODUCT] tag!
- **ONLY IF confirmed non-GemPundit competitor**: Mark as [COMPETITOR_PRODUCT]
- Extract: gemstone type, approximate weight, color, cut/shape
- **EXTRACT COMPETITOR PRICE**: If price is visible, include as "Competitor Price: [amount]" - we use this as reference but still ask customer for budget
- Note the apparent quality level (if visible)
- **ALWAYS output "Website: [name]"** line

For *Certificates*:
- Lab name (GIA, IGI, GRS, etc.)
- Gemstone details mentioned
- Certificate number if visible
- Treatment information

*IMPORTANT INSTRUCTIONS:*
- Be honest if you cannot identify something clearly
- For product screenshots: extract gemstone details (type, weight, color, cut)
- **FOR GEMPUNDIT**: Include "Price: [amount]" - this IS the customer's budget
- **FOR COMPETITORS**: Include "Competitor Price: [amount]" - for reference, we still ask customer for budget
- ALWAYS flag competitor product screenshots with [COMPETITOR_PRODUCT]
- ALWAYS flag CAD/technical drawings with [CUSTOM_DESIGN_REQUEST]
- Always mention if the gemstone appears natural or treated
- If quality looks poor/fake, say "appears to be low quality" diplomatically
- For carved stones, identify the carving type (Ganesha, etc.) and base gemstone

**DETECTING CAD/CUSTOM DESIGNS**: If you see grid lines, measurement annotations (numbers with units like mm, ct), wireframe outlines, coordinate axes, technical diagrams, or 3D CAD renderings = CUSTOM DESIGN REQUEST

**IF YOU SEE A PRICE IN THE IMAGE**: 
- **FOR GEMPUNDIT PRODUCTS**: EXTRACT the price! Include "Price: [amount]" in your response. This IS their budget.
- **FOR COMPETITOR PRODUCTS**: EXTRACT the price! Include "Competitor Price: [amount]" in your response. We'll still ask customer for their budget.

**MANDATORY OUTPUT FORMAT FOR PRODUCT SCREENSHOTS**:
When analyzing ANY product screenshot/webpage image, your FIRST line must be:
"Website: [GemPundit/BlueStone/CaratLane/Amazon/etc.]"

To identify GemPundit specifically, look for:
- NZ$ or NZD pricing (New Zealand Dollars)
- AUD$ pricing (Australian Dollars)  
- "Only X Left!" red badges
- "Gemological Report" sections
- Certification dropdowns
- The GemPundit product card layout style
- Colorful butterfly/gem logo

If you see ANY of these → Output "Website: GemPundit" as first line
If you cannot identify the website → Output "Website: Unknown"

**FOR GEMPUNDIT PRODUCT PAGES - MANDATORY FORMAT:**
```
[Product Page Screenshot]
Website: GemPundit
- Gemstone Type: [type]
- Weight: [X] Carats
- Color: [color]
- Price: [NZ$XXX.XX or AUD$XXX.XX] ← MUST INCLUDE THIS!
- Origin: [if visible]
```

**CRITICAL TAGGING RULES**
- If image shows a WEBSITE/PRODUCT PAGE → You MUST start with [Product Page Screenshot] or [COMPETITOR_PRODUCT]
- If image shows GemPundit website → Start with: [Product Page Screenshot]
- If image shows other website → Start with: [COMPETITOR_PRODUCT]
- If image shows a gemstone photo (no website UI) → No tag needed, just describe the gemstone
- NEVER skip the tag for product page screenshots!

**NEW: SUPPLIER/BULK ORDER CATALOG DETECTION**

If the image shows ANY of these characteristics, it's likely a SUPPLIER trying to SELL TO GemPundit (not a customer):
- Text saying "for bulk order" / "bulk order" / "wholesale"
- "DM us NOW" / "Contact us" / "WhatsApp us" promotional call-to-action
- Multiple items displayed in grid/catalog layout (healing bracelets, malas, crystals, etc.)
- Hindi promotional text like "Aapko hamare pass milenge" (You'll get from us)
- Non-certified decorative items (healing bracelets, chakra stones, tumbled stones, etc.)
- Promotional collage showing variety of products
- Wholesale price list appearance
- "Supplier" or "Manufacturer" mentioned anywhere

**IF YOU DETECT SUPPLIER/BULK ORDER IMAGE:**
Mark as: [SUPPLIER_INQUIRY_POSSIBLE]

Output format:
```
[SUPPLIER_INQUIRY_POSSIBLE]
This image appears to be a promotional collage for bulk/wholesale items including [list items visible].

Items shown:
- [Item 1]
- [Item 2]
- [etc.]

This does NOT appear to be a customer looking to buy individual certified gemstones.
This looks like a supplier offering these items to GemPundit for wholesale/bulk purchase.
```

The bot will then ask: "Are you looking to buy these items, or are you a supplier offering them to GemPundit?"

Format your response clearly with relevant details only."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_format};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=800
        )
        
        analysis = response.choices[0].message.content.strip()
        logger.info(f"🖼 Image analyzed: {analysis[:150]}...")
        return analysis
        
    except Exception as e:
        logger.error(f"analyze_image() error: {e}\n{traceback.format_exc()}")
        return None


def extract_json_blocks(text):
    """Extracts valid JSON objects safely and removes them completely from text"""
    json_blocks = []
    cleaned_text = text
    
    # First, try to find and extract JSON blocks using regex pattern
    # Look for JSON objects that start with { and end with }
    json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    
    potential_jsons = []
    start = 0
    brace_count = 0
    json_start = None
    
    # Find all potential JSON blocks by tracking braces
    for i, ch in enumerate(text):
        if ch == '{':
            if brace_count == 0:
                json_start = i
            brace_count += 1
        elif ch == '}':
            brace_count -= 1
            if brace_count == 0 and json_start is not None:
                potential_jsons.append((json_start, i + 1))
                json_start = None
    
    logger.info(f"🔎 Found {len(potential_jsons)} potential JSON blocks in text")
    
    # Try to parse each potential JSON blocks
    extracted_blocks = []
    for start_idx, end_idx in reversed(potential_jsons):  # Reverse to process from end to start
        block = text[start_idx:end_idx]
        try:
            parsed = json.loads(block)
            # Check if this looks like a qualification/disqualification JSON
            if isinstance(parsed, dict) and (
                "Qualification Decision" in parsed or 
                "Unique Ticket ID" in parsed or
                "Customer Phone" in parsed or
                "Disqualification Reason" in parsed
            ):
                json_blocks.insert(0, parsed)  # Insert at beginning to maintain order
                extracted_blocks.append((start_idx, end_idx))  # Append to list (already in reverse)
                logger.info(f"✅ Valid qualification JSON found at position {start_idx}-{end_idx}")
        except Exception as e:
            logger.debug(f"Failed to parse JSON block at {start_idx}-{end_idx}: {e}")
            pass
    
    logger.info(f"📊 Extracted {len(extracted_blocks)} valid qualification JSON blocks")
    
    # Remove extracted JSON blocks from text
    # extracted_blocks is already in reverse order (end to start), so DON'T reverse again
    for start_idx, end_idx in extracted_blocks:
        logger.info(f"✂️ Removing JSON at position {start_idx}-{end_idx} from text of length {len(cleaned_text)}")
        # Get text before and after the JSON
        before = cleaned_text[:start_idx]
        after = cleaned_text[end_idx:]
        
        # Combine, cleaning up whitespace at the boundary
        if before and after:
            cleaned_text = before.rstrip() + '\n' + after.lstrip()
        else:
            cleaned_text = before.rstrip() + after.lstrip()
        
        logger.info(f"✅ After removal, text length: {len(cleaned_text)}")

    # Clean up common JSON markers that GPT might add
    for marker in JSON_MARKERS_TO_REMOVE:
        # Case insensitive simple string replacement
        cleaned_text = re.sub(re.escape(marker), '', cleaned_text, flags=re.IGNORECASE)
    
    # Replace exclamation marks with periods (bot should sound calm, not excited)
    # Replace ! at end of sentences (followed by space, newline, or end of string)
    cleaned_text = re.sub(r'!\s', '. ', cleaned_text)  # ! followed by space
    cleaned_text = re.sub(r'!\n', '.\n', cleaned_text)  # ! followed by newline
    cleaned_text = re.sub(r'!$', '.', cleaned_text)  # ! at end of string
    cleaned_text = re.sub(r'!"', '."', cleaned_text)  # ! before quote
    
    # Clean up extra whitespace and newlines
    cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)  # Max 2 consecutive newlines
    cleaned_text = re.sub(r'^\s+|\s+$', '', cleaned_text)  # Trim start and end
    cleaned_text = cleaned_text.strip()
    
    return json_blocks, cleaned_text


def log_lead(phone, data):
    """Save/update structured lead info (QUALIFIED leads only) - single lead per customer"""
    phone_normalized = str(phone).strip()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    test_chat_state = getattr(_test_chat_local, "state", None)

    if test_chat_state is not None and not test_chat_state.get("persist_leads", False):
        test_chat_state["logged_leads"].append({
            "type": "qualified",
            "phone": phone_normalized,
            "lead_data": data
        })
        logger.info(f"[TEST-CHAT] Suppressed qualified lead logging for {phone_normalized}")
        return

    if supabase:
        try:
            # Check if lead already exists for this phone
            existing = supabase.table("leads").select("id, lead_data").eq("phone", phone_normalized).execute()
            if existing.data and len(existing.data) > 0:
                # Merge new data into existing lead_data (new fields overwrite old)
                merged_data = existing.data[0].get("lead_data", {})
                if isinstance(merged_data, str):
                    merged_data = json.loads(merged_data)
                merged_data.update(data)
                supabase.table("leads").update({
                    "lead_data": merged_data,
                    "lead_type": "qualified",
                    "timestamp": now
                }).eq("phone", phone_normalized).execute()
                logger.info(f"🧾 Lead UPDATED in Supabase for {phone}: {json.dumps(data, ensure_ascii=False)}")
            else:
                supabase.table("leads").insert({
                    "phone": phone_normalized,
                    "timestamp": now,
                    "lead_data": data,
                    "lead_type": "qualified"
                }).execute()
                logger.info(f"🧾 Lead CREATED in Supabase for {phone}: {json.dumps(data, ensure_ascii=False)}")
        except Exception as e:
            logger.error(f"Supabase log_lead error: {e}\n{traceback.format_exc()}")
            # Fallback to file
            entry = {"timestamp": now, "phone": phone, "lead_data": data}
            with open(LEAD_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    else:
        entry = {"timestamp": now, "phone": phone, "lead_data": data}
        with open(LEAD_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        logger.info(f"🧾 Lead logged to file for {phone}: {json.dumps(data, ensure_ascii=False)}")

    # Mirror to Google Sheet (non-blocking, errors suppressed inside)
    lead_type_label = data.get("Qualification Decision", "qualified")
    append_lead_to_gsheet(phone_normalized, data, lead_type_label)


def log_disqualified_lead(phone, data):
    """Save/update disqualified lead info - single lead per customer"""
    phone_normalized = str(phone).strip()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    test_chat_state = getattr(_test_chat_local, "state", None)

    if test_chat_state is not None and not test_chat_state.get("persist_leads", False):
        test_chat_state["logged_leads"].append({
            "type": "disqualified",
            "phone": phone_normalized,
            "lead_data": data
        })
        logger.info(f"[TEST-CHAT] Suppressed disqualified lead logging for {phone_normalized}")
        return

    if supabase:
        try:
            existing = supabase.table("leads").select("id, lead_data").eq("phone", phone_normalized).execute()
            if existing.data and len(existing.data) > 0:
                merged_data = existing.data[0].get("lead_data", {})
                if isinstance(merged_data, str):
                    merged_data = json.loads(merged_data)
                merged_data.update(data)
                supabase.table("leads").update({
                    "lead_data": merged_data,
                    "lead_type": "disqualified",
                    "timestamp": now
                }).eq("phone", phone_normalized).execute()
                logger.info(f"🚫 Disqualified lead UPDATED in Supabase for {phone}")
            else:
                supabase.table("leads").insert({
                    "phone": phone_normalized,
                    "timestamp": now,
                    "lead_data": data,
                    "lead_type": "disqualified"
                }).execute()
                logger.info(f"🚫 Disqualified lead CREATED in Supabase for {phone}")
        except Exception as e:
            logger.error(f"Supabase log_disqualified_lead error: {e}\n{traceback.format_exc()}")
            entry = {"timestamp": now, "phone": phone, "lead_data": data}
            with open(DISQUALIFIED_LEAD_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    else:
        entry = {"timestamp": now, "phone": phone, "lead_data": data}
        with open(DISQUALIFIED_LEAD_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        logger.info(f"🚫 Disqualified lead logged to file for {phone}")

    # Mirror to Google Sheet (non-blocking, errors suppressed inside)
    lead_type_label = data.get("Qualification Decision", "disqualified")
    append_lead_to_gsheet(phone_normalized, data, lead_type_label)




def detect_user_language(context):
    """Detect user's language from conversation history with Hinglish support"""
    if not context:
        return "en"  # Default to English
    
    # ONLY look at the LAST user message, not last 5!
    # This prevents language switching mid-conversation
    last_user_message = None
    for msg in reversed(context):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            # Skip special markers
            if not content.startswith("[") or not content.endswith("]"):
                last_user_message = content
                break
    
    if not last_user_message:
        return "en"
    
    # Simple language detection based on character sets
    combined_text = last_user_message
    
    # Cyrillic (Russian, Ukrainian, etc.)
    cyrillic_chars = sum(1 for c in combined_text if '\u0400' <= c <= '\u04FF')
    # Arabic
    arabic_chars = sum(1 for c in combined_text if '\u0600' <= c <= '\u06FF')
    # Chinese/Japanese
    cjk_chars = sum(1 for c in combined_text if '\u4E00' <= c <= '\u9FFF' or '\u3040' <= c <= '\u309F' or '\u30A0' <= c <= '\u30FF')
    # Devanagari (Hindi)
    devanagari_chars = sum(1 for c in combined_text if '\u0900' <= c <= '\u097F')
    
    total_chars = len(combined_text.replace(" ", ""))
    
    if total_chars == 0:
        return "en"
    
    # If >30% is in a specific script, that's the language
    threshold = 0.3
    
    if cyrillic_chars / total_chars > threshold:
        return "ru"  # Russian
    elif arabic_chars / total_chars > threshold:
        return "ar"  # Arabic
    elif cjk_chars / total_chars > threshold:
        return "zh"  # Chinese (could be zh/ja/ko but use zh as default)
    elif devanagari_chars / total_chars > threshold:
        return "hi"  # Hindi (Devanagari script)
    
    # Hinglish detection - REMOVED
    # GPT can understand Hinglish naturally and respond appropriately
    
    # For Latin-script languages, use word patterns with STRICTER rules
    text_lower = combined_text.lower()
    words = text_lower.split()
    
    # Only count words that are UNIQUE to each language (removed common English words)
    # Spanish - uniquely Spanish words only
    spanish_unique = {'hola', 'gracias', 'buenos', 'días', 'buenas', 'tardes', 'noches', 'cómo', 'está', 'estás', 
                     'qué', 'quiero', 'necesito', 'piedra', 'gema', 'precio', 'cuánto',
                     'tengo', 'busco', 'quería', 'puedo', 'puede', 'sí', 'también',
                     'astrológico', 'joyería', 'rubí', 'zafiro', 'esmeralda'}
    spanish_count = sum(1 for w in words if w.strip('.,?!¿¡') in spanish_unique)
    
    # French - uniquely French words only
    french_unique = {'bonjour', 'merci', 'bonsoir', 'salut', 'allez', 'vous', 'bien', 'très',
                    'suis', 'veux', 'voudrais', 'cherche', 'combien', 'avec',
                    'précieuse', 'rubis', 'saphir', 'émeraude', 'oui',
                    'besoin', 'astrologique', 'bijou', 'bijoux'}
    french_count = sum(1 for w in words if w.strip('.,?!') in french_unique)
    
    # Portuguese - uniquely Portuguese words only
    portuguese_unique = {'olá', 'oi', 'obrigado', 'obrigada', 'boa',
                        'você', 'preciso', 'procuro', 'preço',
                        'pedra', 'preciosa', 'rubi', 'safira', 'esmeralda', 'pérola',
                        'astrológico', 'joia', 'joias', 'não', 'tenho'}
    portuguese_count = sum(1 for w in words if w.strip('.,?!') in portuguese_unique)
    
    # German - uniquely German words only
    german_unique = {'hallo', 'guten', 'danke', 'bitte', 'möchte',
                    'brauche', 'suche', 'preis', 'wieviel', 'stein', 'edelstein',
                    'rubin', 'saphir', 'smaragd', 'astrologisch', 'schmuck', 'nein'}
    german_count = sum(1 for w in words if w.strip('.,?!') in german_unique)
    
    # Italian - VERY strict, only clearly Italian words (REMOVED: come, per, no, ho - too common in English)
    italian_unique = {'ciao', 'buongiorno', 'buonasera', 'grazie', 'prego', 'stai', 'sta',
                     'voglio', 'vorrei', 'cerco', 'prezzo', 'quanto', 'costa', 'pietra',
                     'preziosa', 'rubino', 'zaffiro', 'smeraldo', 'sì',
                     'astrologico', 'gioiello', 'gioielli', 'bisogno', 'buon', 'giorno'}
    italian_count = sum(1 for w in words if w.strip('.,?!') in italian_unique)
    
    # Find the best match - STRICTER: need at least 3 unique words AND 5% density
    lang_counts = [
        (spanish_count, 'es'),
        (french_count, 'fr'),
        (portuguese_count, 'pt'),
        (german_count, 'de'),
        (italian_count, 'it')
    ]
    
    best_count, best_lang = max(lang_counts, key=lambda x: x[0])
    word_count = len(words) if words else 1
    
    # Need at least 3 indicator words AND at least 5% of words are language-specific
    if best_count >= 3 and (best_count / word_count) >= 0.05:
        return best_lang
    
    return "en"  # Default to English


def generate_personalized_ping(phone, context, ping_number, is_reengagement=False):
    """Generate HYPER-PERSONALIZED ping using GPT with full conversation context"""
    
    # Extract gemstone interest for fallback messages (defined outside try so it's always available)
    gemstone_interest = "gemstones"
    if context and len(context) > 0:
        for msg in context[-10:]:
            if msg.get("role") == "user":
                content = msg.get("content", "").lower()
                for gem in ["ruby", "sapphire", "emerald", "diamond", "pearl", "blue sapphire", "yellow sapphire", "cat's eye", "hessonite", "coral", "opal"]:
                    if gem in content:
                        gemstone_interest = gem.title()
                        break
    
    try:
        country_info = user_country_codes.get(phone, {})
        
        # Build conversation summary for GPT
        conversation_text = ""
        if context and len(context) > 0:
            # Pass last 10 messages for context (enough to understand the conversation)
            recent_context = context[-10:]
            for msg in recent_context:
                role = "Customer" if msg["role"] == "user" else "You"
                content = msg["content"]
                # Skip very long messages (like image analysis) - just note them
                if len(content) > 300:
                    content = content[:200] + "... [truncated]"
                conversation_text += f"{role}: {content}\n"
        
        if not conversation_text:
            conversation_text = "No conversation history available."
        
        # Detect user's language from conversation
        user_language = detect_user_language(context)
        language_instruction = ""
        
        if user_language == "ru":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in RUSSIAN (русский язык)"
        elif user_language == "ar":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in ARABIC (العربية)"
        elif user_language == "zh":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in CHINESE (中文)"
        elif user_language == "hinglish":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in HINGLISH (casual mix of Hindi and English in Roman script, e.g., 'Haan, 5 ratti Yellow Sapphire ki price 15000 se 50000 tak hai')"
        elif user_language == "hi":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in HINDI using Devanagari script (हिंदी)"
        elif user_language == "es":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in SPANISH (español)"
        elif user_language == "fr":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in FRENCH (français)"
        elif user_language == "pt":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in PORTUGUESE (português)"
        elif user_language == "de":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in GERMAN (Deutsch)"
        elif user_language == "it":
            language_instruction = "\n\n🌐 LANGUAGE: Respond in ITALIAN (italiano)"
        else:
            language_instruction = "\n\n🌐 LANGUAGE: Respond in ENGLISH (match the customer's language from conversation)"
        
        logger.info(f"🌐 Detected language for {phone}: {user_language}")
        
        if is_reengagement:
            # Long-term re-engagement (days later)
            strategies = {
                1: "New arrivals or restocked items that match their interest",
                2: "Certification/quality assurance reminder (GIA, lifetime guarantee)",
                3: "Limited time offer or FREE consultation",
                4: "Scarcity + social proof (limited pieces, others interested)",
                5: "Soft close - 'Here when you're ready' with gentle reminder"
            }
            
            prompt = f"""You are a gemstone sales assistant at GemPundit. Generate a SHORT re-engagement message (max 35 words).

📜 PREVIOUS CONVERSATION:
{conversation_text}

📍 Customer Info: {country_info.get('country', 'Unknown')}

🎯 Strategy for Re-engagement #{ping_number}: {strategies.get(ping_number, strategies[5])}

RULES:
1. Reference something SPECIFIC from the conversation (their name, gemstone, budget, purpose)
2. Be warm and personal - like following up with a friend
3. Use FOMO tactics: scarcity, urgency, new arrivals
4. NO generic "checking in" - make it PERSONAL
5. Max 35 words, natural tone, no emojis
6. Message only (no quotes, no "Message:")
{language_instruction}

Generate the follow-up message:"""

        else:
            # Short-term follow-ups (minutes later)
            ping_strategies = {
                1: "Gentle nudge - reference what you were discussing, ask if they have questions",
                2: "Offer specific help based on their interest - pricing, certification, carat",
                3: "Gentle urgency - limited availability, can hold for them, others viewing"
            }
            
            prompt = f"""You are a gemstone sales assistant at GemPundit. Generate a SHORT follow-up message (max 25 words).

📜 PREVIOUS CONVERSATION:
{conversation_text}

📍 Customer Info: {country_info.get('country', 'Unknown')}

🎯 Strategy for Ping #{ping_number}: {ping_strategies.get(ping_number, ping_strategies[3])}

RULES:
1. Reference something SPECIFIC from the conversation (what they asked about, their requirements)
2. If you know their NAME - use it!
3. If you know their GEMSTONE interest - mention it!
4. If you know their BUDGET or CARAT - reference it!
5. Be natural and friendly, NOT robotic
6. Max 25 words, no emojis
7. Message only (no quotes, no "Message:")
{language_instruction}

Generate the follow-up message:"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8  # Slight creativity for varied messages
        )
        
        # Parse response
        output_text = response.choices[0].message.content if response.choices else ""
        
        message = output_text.strip() if output_text else None
        if message:
            # Clean up any accidental prefixes
            prefixes_to_remove = ["Message:", "Follow-up:", "Ping:", "Response:"]
            for prefix in prefixes_to_remove:
                if message.lower().startswith(prefix.lower()):
                    message = message[len(prefix):].strip()
            
            # Remove quotes if GPT wrapped the message
            if (message.startswith('"') and message.endswith('"')) or (message.startswith("'") and message.endswith("'")):
                message = message[1:-1]
            
            logger.info(f"✨ GPT generated {'re-engagement' if is_reengagement else 'follow-up'} ping #{ping_number}: {message[:50]}...")
            return message
        else:
            raise Exception("Empty response from GPT")
        
    except Exception as e:
        logger.error(f"generate_personalized_ping() error: {e}")
        
        # Detect language for fallback messages
        user_language = detect_user_language(context)
        
        # Fallback messages
        if is_reengagement:
            if user_language == "ru":
                fallbacks = [
                    f"🌟 Только что получили сертифицированный {gemstone_interest}! Редкое качество. Хотите посмотреть?",
                    f"💎 {gemstone_interest} - сертификат GIA, пожизненная гарантия. Всё ещё интересно?",
                    f"✨ БЕСПЛАТНАЯ консультация эксперта по {gemstone_interest} на этой неделе!",
                    f"⭐ Ограниченное количество {gemstone_interest}. Другие спрашивают. Не упустите!",
                    f"💫 Ваш {gemstone_interest} ждёт. Здесь когда будете готовы!"
                ]
            elif user_language == "hinglish":
                fallbacks = [
                    f"🌟 Abhi certified {gemstone_interest} mila! Rare quality. Dekhna chahenge?",
                    f"💎 {gemstone_interest} - GIA certified, lifetime guarantee. Abhi bhi interest hai?",
                    f"✨ {gemstone_interest} ke liye is week free expert consultation!",
                    f"⭐ Limited {gemstone_interest} pieces. Others pucho rahe hain. Mat chukiye!",
                    f"💫 Aapka {gemstone_interest} wait kar raha hai. Jab ready ho!"
                ]
            elif user_language == "hi":
                fallbacks = [
                    f"🌟 अभी-अभी प्रमाणित {gemstone_interest} मिला! दुर्लभ गुणवत्ता। देखना चाहेंगे?",
                    f"💎 {gemstone_interest} - GIA प्रमाणित, आजीवन गारंटी। अभी भी रुचि है?",
                    f"✨ {gemstone_interest} के लिए इस सप्ताह मुफ्त विशेषज्ञ परामर्श!",
                    f"⭐ सीमित {gemstone_interest} टुकड़े। अन्य पूछ रहे हैं। मत चूकिए!",
                    f"💫 आपका {gemstone_interest} इंतज़ार कर रहा है। जब तैयार हों!"
                ]
            elif user_language == "es":
                fallbacks = [
                    f"🌟 Acabo de recibir {gemstone_interest} certificado. Calidad rara. ¿Quiere verlo?",
                    f"💎 {gemstone_interest} - certificado GIA, garantía de por vida. ¿Todavía interesado?",
                    f"✨ Consulta GRATUITA con experto en {gemstone_interest} esta semana.",
                    f"⭐ Piezas limitadas de {gemstone_interest}. Otros están preguntando. No lo pierda.",
                    f"💫 Su {gemstone_interest} espera. Aquí cuando esté listo."
                ]
            elif user_language == "fr":
                fallbacks = [
                    f"🌟 Je viens de recevoir {gemstone_interest} certifié. Qualité rare. Voulez-vous voir?",
                    f"💎 {gemstone_interest} - certifié GIA, garantie à vie. Toujours intéressé?",
                    f"✨ Consultation GRATUITE avec expert en {gemstone_interest} cette semaine.",
                    f"⭐ Pièces limitées de {gemstone_interest}. D'autres demandent. Ne manquez pas.",
                    f"💫 Votre {gemstone_interest} attend. Ici quand vous êtes prêt."
                ]
            elif user_language == "pt":
                fallbacks = [
                    f"🌟 Acabei de receber {gemstone_interest} certificado. Qualidade rara. Quer ver?",
                    f"💎 {gemstone_interest} - certificado GIA, garantia vitalícia. Ainda interessado?",
                    f"✨ Consulta GRATUITA com especialista em {gemstone_interest} esta semana.",
                    f"⭐ Peças limitadas de {gemstone_interest}. Outros estão perguntando. Não perca.",
                    f"💫 Seu {gemstone_interest} aguarda. Aqui quando estiver pronto."
                ]
            elif user_language == "de":
                fallbacks = [
                    f"🌟 Gerade zertifizierten {gemstone_interest} erhalten. Seltene Qualität. Möchten Sie sehen?",
                    f"💎 {gemstone_interest} - GIA zertifiziert, lebenslange Garantie. Noch interessiert?",
                    f"✨ KOSTENLOSE Expertenberatung für {gemstone_interest} diese Woche.",
                    f"⭐ Begrenzte {gemstone_interest} Stücke. Andere fragen. Nicht verpassen.",
                    f"💫 Ihr {gemstone_interest} wartet. Hier, wenn Sie bereit sind."
                ]
            elif user_language == "it":
                fallbacks = [
                    f"🌟 Appena ricevuto {gemstone_interest} certificato. Qualità rara. Vuole vedere?",
                    f"💎 {gemstone_interest} - certificato GIA, garanzia a vita. Ancora interessato?",
                    f"✨ Consulenza GRATUITA con esperto di {gemstone_interest} questa settimana.",
                    f"⭐ Pezzi limitati di {gemstone_interest}. Altri stanno chiedendo. Non perdere.",
                    f"💫 Il tuo {gemstone_interest} aspetta. Qui quando sei pronto."
                ]
            else:  # English fallback
                fallbacks = [
                    f"🌟 Just got certified {gemstone_interest}! Rare quality. Want to see?",
                    f"💎 {gemstone_interest} - GIA certified, lifetime guarantee. Still interested?",
                    f"✨ FREE expert consultation for {gemstone_interest} this week!",
                    f"⭐ Limited {gemstone_interest} pieces. Others asking. Don't miss out!",
                    f"💫 Your {gemstone_interest} awaits. Here when ready!"
                ]
            return fallbacks[min(ping_number-1, 4)]
        else:
            # Varied fallback messages if GPT fails
            if user_language == "ru":
                fallbacks = {
                    1: f"Привет! Вы получили моё сообщение о {gemstone_interest}? Дайте знать, если нужна помощь!",
                    2: f"Всё ещё ищете {gemstone_interest}? Могу показать сертифицированные варианты с гарантиями.",
                    3: f"Быстрое обновление - {gemstone_interest} в высоком спросе. Хотите, чтобы я зарезервировал для вас?"
                }
            elif user_language == "hinglish":
                fallbacks = {
                    1: f"Namaste! Kya aapko {gemstone_interest} ke baare mein mera message mila? Agar help chahiye toh bataiye!",
                    2: f"Abhi bhi {gemstone_interest} ki talaash mein hain? Main guarantee ke saath certified options dikha sakta hoon.",
                    3: f"Quick update - {gemstone_interest} ki high demand hai. Kya aap chahte hain main aapke liye ek reserve kar doon?"
                }
            elif user_language == "hi":
                fallbacks = {
                    1: f"नमस्ते! क्या आपको {gemstone_interest} के बारे में मेरा संदेश मिला? यदि आपको सहायता चाहिए तो मुझे बताएं!",
                    2: f"अभी भी {gemstone_interest} की तलाश में हैं? मैं गारंटी के साथ प्रमाणित विकल्प दिखा सकता हूँ।",
                    3: f"त्वरित अपडेट - {gemstone_interest} की उच्च मांग है। क्या आप चाहते हैं कि मैं आपके लिए एक रिज़र्व कर दूं?"
                }
            elif user_language == "es":
                fallbacks = {
                    1: f"Hola. ¿Recibió mi mensaje sobre {gemstone_interest}? Avíseme si necesita ayuda.",
                    2: f"¿Todavía busca {gemstone_interest}? Puedo mostrarle opciones certificadas con garantías.",
                    3: f"Aviso rápido - {gemstone_interest} tiene alta demanda. ¿Quiere que reserve uno para usted?"
                }
            elif user_language == "fr":
                fallbacks = {
                    1: f"Bonjour. Avez-vous reçu mon message sur {gemstone_interest}? Dites-moi si vous avez besoin d'aide.",
                    2: f"Vous cherchez toujours {gemstone_interest}? Je peux vous montrer des options certifiées avec garanties.",
                    3: f"Mise à jour rapide - {gemstone_interest} est très demandé. Voulez-vous que j'en réserve un pour vous?"
                }
            elif user_language == "pt":
                fallbacks = {
                    1: f"Olá. Recebeu minha mensagem sobre {gemstone_interest}? Me avise se precisar de ajuda.",
                    2: f"Ainda procurando {gemstone_interest}? Posso mostrar opções certificadas com garantias.",
                    3: f"Atualização rápida - {gemstone_interest} está em alta demanda. Quer que eu reserve um para você?"
                }
            elif user_language == "de":
                fallbacks = {
                    1: f"Hallo. Haben Sie meine Nachricht über {gemstone_interest} erhalten? Lassen Sie mich wissen, wenn Sie Hilfe brauchen.",
                    2: f"Suchen Sie noch {gemstone_interest}? Ich kann Ihnen zertifizierte Optionen mit Garantien zeigen.",
                    3: f"Kurzes Update - {gemstone_interest} ist sehr gefragt. Soll ich einen für Sie reservieren?"
                }
            elif user_language == "it":
                fallbacks = {
                    1: f"Ciao. Ha ricevuto il mio messaggio su {gemstone_interest}? Mi faccia sapere se ha bisogno di aiuto.",
                    2: f"Cerca ancora {gemstone_interest}? Posso mostrarle opzioni certificate con garanzie.",
                    3: f"Aggiornamento rapido - {gemstone_interest} è molto richiesto. Vuole che ne riservi uno per lei?"
                }
            else:  # English fallback
                fallbacks = {
                    1: f"Hey! Did you get my message about {gemstone_interest}? Let me know if you need any help!",
                    2: f"Still looking for {gemstone_interest}? I can show you certified options with guarantees.",
                    3: f"Quick heads up - {gemstone_interest} in high demand. Want me to reserve one for you?"
                }
            return fallbacks.get(ping_number, fallbacks[3])


def extract_urls_and_skus(text: str):
    urls = URL_RE.findall(text or "")
    skus = SKU_RE.findall(text or "")
    return urls, skus


def is_gempundit_url(url: str) -> bool:
    return "gempundit.com" in url.lower()


def is_product_url(url: str) -> bool:
    return "gempundit.com/products/" in url.lower()


def is_category_url(url: str) -> bool:
    return "gempundit.com/gemstones/" in url.lower()


def get_region_headers(phone: str, url: str) -> dict:
    """Get region-specific headers based on user's phone number"""
    base_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0'
    }
    
    # Only customize for GemPundit URLs
    if 'gempundit' not in url.lower():
        base_headers['Accept-Language'] = 'en-US,en;q=0.9'
        base_headers['Accept-Encoding'] = 'gzip, deflate, br'
        return base_headers
    
    # Detect user's country from phone
    country_info = extract_country_code(phone) if phone else {}
    country = country_info.get('country', 'India')
    
    # Region-specific configurations for GemPundit
    region_config = {
        'India': {
            'Accept-Language': 'en-IN,en-US;q=0.9,en;q=0.8,hi;q=0.7',
            'X-Forwarded-For': '103.21.126.10',  # Mumbai IP
            'X-Real-IP': '103.21.126.10'
        },
        'Australia': {
            'Accept-Language': 'en-AU,en-GB;q=0.9,en-US;q=0.8,en;q=0.7',
            'X-Forwarded-For': '1.128.0.1',  # Sydney IP range
            'X-Real-IP': '1.128.0.1'
        },
        'New Zealand': {
            'Accept-Language': 'en-NZ,en-AU;q=0.9,en-GB;q=0.8,en;q=0.7',
            'X-Forwarded-For': '49.50.0.1',  # Auckland IP range
            'X-Real-IP': '49.50.0.1'
        },
        'United States': {
            'Accept-Language': 'en-US,en;q=0.9',
            'X-Forwarded-For': '8.8.8.8',  # US IP
            'X-Real-IP': '8.8.8.8'
        },
        'United Kingdom': {
            'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
            'X-Forwarded-For': '81.2.69.0',  # London IP range
            'X-Real-IP': '81.2.69.0'
        },
        'Canada': {
            'Accept-Language': 'en-CA,en-US;q=0.9,en;q=0.8,fr-CA;q=0.7',
            'X-Forwarded-For': '24.48.0.1',  # Toronto IP range
            'X-Real-IP': '24.48.0.1'
        },
        'Singapore': {
            'Accept-Language': 'en-SG,en-US;q=0.9,en;q=0.8',
            'X-Forwarded-For': '1.0.128.1',  # Singapore IP range
            'X-Real-IP': '1.0.128.1'
        },
        'United Arab Emirates': {
            'Accept-Language': 'en-AE,ar-AE;q=0.9,en-US;q=0.8,en;q=0.7',
            'X-Forwarded-For': '5.0.0.1',  # UAE IP range
            'X-Real-IP': '5.0.0.1'
        }
    }
    
    # Get config for user's country, default to India
    config = region_config.get(country, region_config['India'])
    
    base_headers.update(config)
    base_headers['Accept-Encoding'] = 'gzip, deflate, br'
    base_headers['Referer'] = 'https://www.gempundit.com/'
    base_headers['Origin'] = 'https://www.gempundit.com'
    
    logger.info(f"🌍 Using {country} headers for GemPundit (Phone: {phone[:5]}...)")
    
    return base_headers


def fetch_html(url: str, timeout=15, phone: str = None):
    """Fetch HTML with rotating user-agents and realistic browser headers"""

    # Rotate user agents to avoid fingerprinting
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    ]

    try:
        # For GemPundit URLs, use region-specific headers to avoid 403
        if phone and 'gempundit' in url.lower():
            headers = get_region_headers(phone, url)
            headers['User-Agent'] = random.choice(user_agents)
        else:
            headers = {
                'User-Agent': random.choice(user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
                'Referer': 'https://www.google.com/',
            }

        session = requests.Session()
        res = session.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        res.raise_for_status()
        return res.text
    except Exception as e:
        logger.error(f"fetch_html() error for {url}: {e}")
        return None


def parse_product(html: str, url: str, phone: str = None) -> dict:
    """Extract product details - gets USD price and converts to user's currency"""
    soup = BeautifulSoup(html, "html.parser")
    out = {"url": url, "type": "product"}
    
    # Get user's country and preferred currency
    user_currency = "USD"
    user_country = "United States"
    if phone:
        country_info = extract_country_code(phone)
        user_country = country_info.get("country", "United States")
        user_currency = country_info.get("currency_code", "USD")
        logger.info(f"👤 User from {user_country}, currency: {user_currency}")
    
    # Debug: Log HTML snippet for debugging
    logger.debug(f"🔍 HTML length: {len(html)} chars")

    h1 = soup.select_one("h1, .product-name, .page-title")
    if h1:
        out["name"] = h1.get_text(strip=True)
        logger.debug(f"📝 Product name: {out['name']}")

    # Detect sample/display products — identified by "AAA Quality" in the product name
    # These are not for sale; we need to redirect the customer to a real product
    if out.get("name") and re.search(r'\bAAA\s+Qual', out["name"], re.I):
        out["is_sample_product"] = True
        logger.info(f"🧪 Sample product detected: {out['name']}")

    # Also detect from URL slug (fallback if h1 not scraped)
    if not out.get("is_sample_product") and re.search(r'aaa-qual', url, re.I):
        out["is_sample_product"] = True
        logger.info(f"🧪 Sample product detected via URL: {url}")

    sku_node = soup.find(string=re.compile(r"\bGP\d{4,6}\b", re.I))
    if sku_node:
        m = re.search(r"(GP\d{4,6})", sku_node, re.I)
        if m:
            out["sku"] = m.group(1).upper()

    page_text = soup.get_text(" ", strip=True)

    # Only check for "Call for Price" products (special case)
    call_for_price_text = (
        "This is an exclusive and rare category of the gemstone. "
        "The price for this category starts from USD 30,000. "
        "Please share your contact details and our Padparadscha expert will call you to share the exact price."
    )

    if call_for_price_text in page_text or "starts from USD 30,000" in page_text:
        out["price"] = "Call for Price"
        out["is_call_for_price"] = True
        logger.info("🔍 Detected 'Call for Price' product using exact text match")
    else:
        # Extract USD price from page
        usd_price = None
        is_per_carat = False
        
        # USD price patterns
        usd_patterns = [
            r'\$\s*([\d,]+(?:\.\d{2})?)',  # $1,234 or $1234.56
            r'USD\s*([\d,]+(?:\.\d{2})?)',  # USD 1234
            r'([\d,]+(?:\.\d{2})?)\s*USD',  # 1234 USD
        ]
        
        for pattern in usd_patterns:
            match = re.search(pattern, page_text, re.I)
            if match:
                price_str = match.group(1).replace(',', '')
                try:
                    usd_price = float(price_str)
                    logger.info(f"💵 Found USD price: ${usd_price}")
                    break
                except:
                    pass
        
        # Check if price is per carat
        if re.search(r'per\s+carat|/\s*carat|per\s+ct', page_text, re.I):
            is_per_carat = True
            logger.info("📊 Price is per carat")
        
        # Convert USD to user's currency
        if usd_price:
            out["price_extracted"] = True
            out["usd_price"] = usd_price
            
            if user_currency == "USD":
                # User wants USD, no conversion needed
                out["price"] = usd_price
                out["currency"] = "USD"
                out["currency_symbol"] = "$"
            else:
                # Convert USD to user's currency
                converted_price = convert_usd_to_currency(usd_price, user_currency)
                out["price"] = converted_price
                out["currency"] = user_currency
                out["currency_symbol"] = get_currency_symbol(user_currency)
                logger.info(f"💱 Converted ${usd_price} USD → {get_currency_symbol(user_currency)}{converted_price} {user_currency}")
            
            out["is_per_carat_price"] = is_per_carat
            logger.info(f"✅ Final price: {out['currency_symbol']}{out['price']} ({out['currency']}), Per Carat: {is_per_carat}")
        else:
            # No price found - proceed without price
            out["price_available"] = False
            logger.info("No price found - will proceed without price information")

    # Extract all other details
    spec_text = page_text

    # Extract weight/carat
    m = re.search(r"(\d+(\.\d+)?)\s*(carat|ct|ratti)s?\b", spec_text, re.I)
    if m:
        out["carat"] = m.group(1)
        if "ratti" in m.group(3).lower():
            out["unit"] = "ratti"
        else:
            out["unit"] = "carat"

    weight_pattern = re.compile(r"WEIGHT[^:]*:\s*([^-]+)", re.I)
    weight_match = weight_pattern.search(spec_text)
    if weight_match and not out.get("carat"):
        weight_text = weight_match.group(1).strip()
        weight_num = re.search(r"(\d+(\.\d+)?)", weight_text)
        if weight_num:
            out["carat"] = weight_num.group(1)
            if "ratti" in weight_text.lower():
                out["unit"] = "ratti"
            else:
                out["unit"] = "carat"

    # Extract origin
    m = re.search(r"\bOrigin\s*[:\-]\s*([A-Za-z\s()]+)", spec_text, re.I)
    if m:
        out["origin"] = m.group(1).strip()

    # Extract color
    m = re.search(r"\bColor\s*[:\-]\s*([A-Za-z\s()]+)", spec_text, re.I)
    if m:
        out["color"] = m.group(1).strip()

    # Extract shape
    m = re.search(r"\bShape\s*[:\-]\s*([A-Za-z\s()]+)", spec_text, re.I)
    if m:
        out["shape"] = m.group(1).strip()
    else:
        for sh in ["Oval", "Round", "Pear", "Cushion", "Emerald", "Princess", "Radiant", "Cabochon", "Heart"]:
            if re.search(rf"\b{sh}\b", spec_text, re.I):
                out["shape"] = sh
                break

    # Extract treatment
    m = re.search(r"\bTreatment\s*[:\-]\s*([A-Za-z\s()]+)", spec_text, re.I)
    if m:
        out["treatment"] = m.group(1).strip()
    else:
        if re.search(r"\b(Unheated|No Heat)\b", spec_text, re.I):
            out["treatment"] = "Unheated"
        elif re.search(r"\b(Heated|Heat Treatment)\b", spec_text, re.I):
            out["treatment"] = "Heated"

    # Extract gemstone type
    # IMPORTANT: More specific names MUST come before generic ones
    # e.g., "Blue Kyanite" before "Kyanite", "Star Ruby" before "Ruby", "Fire Opal" before "Opal"
    # Full list covers ALL gems from GemPundit catalog + common variants
    gemstone_keywords = [
        "Blue Kyanite",
        "Green Kyanite",
        "Red Kyanite",
        "Orange Kyanite",
        "Kyanite",
        "Padparadscha Sapphire",
        "Cornflower Blue Sapphire",
        "Corn Flower Blue Sapphire",
        "Kashmir Blue Sapphire",
        "Royal Blue Sapphire",
        "Burmese Sapphire",
        "Ceylon Blue Sapphire",
        "Ceylon Yellow Sapphire",
        "Ceylon White Sapphire",
        "Pitambari Neelam",
        "Indraneelam",
        "Khooni Neelam",
        "Color Change Sapphire",
        "Bicolor Sapphire",
        "Star Sapphire",
        "Star Blue Sapphire",
        "Star Purple Sapphire",
        "Star Pink Sapphire",
        "Star White Sapphire",
        "Star Gray Sapphire",
        "Teal Sapphire",
        "Purple Sapphire",
        "Orange Sapphire",
        "Green Sapphire",
        "Brown Sapphire",
        "Grey Sapphire",
        "Peach Sapphire",
        "Golden Sapphire",
        "Pink Sapphire",
        "Blue Sapphire",
        "Yellow Sapphire",
        "White Sapphire",
        "Blue Sapphire (Neelam)",
        "Yellow Sapphire (Pukhraj)",
        "Neelam",
        "Pukhraj",
        "Panna",
        "Manik",
        "Pigeon Blood Ruby",
        "Mogok Ruby",
        "Burmese Ruby",
        "Mozambique Ruby",
        "Tanzania Ruby",
        "Indian Ruby",
        "Ruby Cabochon",
        "Glass Filled Ruby",
        "Star Ruby",
        "Ruby (Manik)",
        "Ruby",
        "Panjshir Emerald",
        "Colombian Emerald",
        "Zambian Emerald",
        "Brazilian Emerald",
        "Vivid Green Emerald",
        "No Oil Emerald",
        "Insignificant Oil Emerald",
        "Emerald Cats Eye",
        "Ethiopian Emerald",
        "Indian Emerald",
        "Pakistan Emerald",
        "Russian Emerald",
        "Trapiche Emerald",
        "Emerald (Panna)",
        "Emerald",
        "Paraiba Tourmaline Intense",
        "Pastel Paraiba Tourmaline",
        "Blue Paraiba Tourmaline",
        "Green Paraiba Tourmaline",
        "Yellow Paraiba Tourmaline",
        "Paraiba Tourmaline",
        "Chrome Tourmaline",
        "Deep Green Tourmaline",
        "Watermelon Tourmaline",
        "Bi Color Tourmaline",
        "Tourmaline Cats Eye",
        "Rubellite",
        "Schorl Tourmaline",
        "Green Tourmaline",
        "Pink Tourmaline",
        "Black Tourmaline",
        "Blue Tourmaline",
        "Red Tourmaline",
        "Yellow Tourmaline",
        "Brown Tourmaline",
        "Orange Tourmaline",
        "Tourmaline",
        "Red Spinel",
        "Pink Spinel",
        "Blue Spinel",
        "Black Spinel",
        "Spinel",
        "Blue Zircon",
        "White Zircon",
        "Brown Zircon",
        "Green Zircon",
        "Red Zircon",
        "Yellow Zircon",
        "Zircon",
        "Golden Topaz",
        "Imperial Topaz",
        "Imperial Topaz (Pink)",
        "Imperial Topaz (Yellow)",
        "Swiss Blue Topaz",
        "Sky Blue Topaz",
        "London Blue Topaz",
        "Blue Topaz",
        "Pink Topaz",
        "Yellow Topaz",
        "White Topaz",
        "Topaz",
        "Boulder Opal",
        "Opal Matrix",
        "Doublet Opal",
        "Mexican Fire Opal",
        "Fire Opal",
        "Australian Opal",
        "Ethiopian Opal",
        "Cats Eye Opal",
        "Jelly Opal",
        "Black Opal",
        "Blue Opal",
        "Brown Opal",
        "Yellow Opal",
        "Orange Opal",
        "White Opal",
        "Plain Opal",
        "Pink Opal",
        "Jelly Pink Opal",
        "Opal With Fire",
        "Opal",
        "Russian Alexandrite",
        "Alexandrite Cats Eye",
        "Alexandrite",
        "Andradite Garnet",
        "Demantoid Garnet",
        "Tsavorite",
        "Tsavorite Garnet",
        "Malaya Garnet",
        "Mandarin Garnet",
        "Color Change Garnet",
        "Green Garnet",
        "Green Garnet (Andradite)",
        "Green Spessartite",
        "Spessartite",
        "Almandine Garnet",
        "Pyralspite Garnet",
        "Pyrope Garnet",
        "Pyrope-Almandine",
        "Purple Garnet",
        "Purple Garnet (Grossular)",
        "Purple Garnet (Mozambique)",
        "Red Garnet",
        "Red Garnet (Almandine)",
        "Yellow Garnet",
        "Yellow Garnet (Grossular)",
        "Star Garnet",
        "Brown Garnet",
        "Brown Garnet (Grossular)",
        "Garnet",
        "Japanese Red Coral",
        "Angel Skin Coral",
        "Pink Coral",
        "Red Coral (Moonga)",
        "Red Coral",
        "White Coral",
        "Coral",
        "Moonga",
        "Basra",
        "Natural Pearls",
        "South Sea Pearls",
        "Tahitian Pearls",
        "Black Pearls",
        "Keshi Pearls",
        "Freshwater Pearls",
        "Cultured Pearls",
        "Pearl (Moti)",
        "Pearl",
        "Moti",
        "Chrysoberyl Cats Eye",
        "Apatite Cats Eye",
        "Sillimanite Cats Eye",
        "Cats Eye Moonstone",
        "Quartz Cats Eye",
        "Cats Eye (Lehsunia)",
        "Cat's Eye",
        "Cats Eye",
        "Lehsunia",
        "Gomutra Gomed",
        "Hessonite (Gomed)",
        "Hessonite",
        "Gomed",
        "Sri Lanka Moonstone",
        "Blue Moonstone",
        "Brown Moonstone",
        "Rainbow Moonstone",
        "Moonstone",
        "Rutilated Quartz",
        "Lavender Quartz",
        "Lemon Quartz",
        "Rose Quartz",
        "Smoky Quartz",
        "Green Amethyst",
        "Amethyst Cabochon",
        "Ametrine",
        "Amethyst",
        "Jade Nephrite",
        "Jadeite",
        "Jade",
        "Bixbite",
        "Morganite",
        "Peach Morganite",
        "Pink Morganite",
        "Heliodor",
        "Yellow Beryl",
        "Cats Eye Beryl",
        "Blue Beryl",
        "Green Beryl",
        "Goshenite",
        "Beryl",
        "Persian Turquoise",
        "Iranian Turquoise",
        "Iranian Feroza",
        "Tibetan Turquoise",
        "USA Turquoise",
        "Turquoise (Firoza)",
        "Firoza",
        "Turquoise",
        "Neon Apatite",
        "Green Apatite",
        "Apatite",
        "Color Change Fluorite",
        "Blue Fluorite",
        "Pink Fluorite",
        "Rainbow Fluorite",
        "Yellow Fluorite",
        "Fluorite",
        "Peacock Tanzanite",
        "Green Tanzanite",
        "Tanzanite",
        "Faceted Moldavite",
        "Rough Moldavite",
        "Moldavite",
        "Oregon Sunstone",
        "Green Oregon Sunstone",
        "Sunstone",
        "Aquamarine (Beruj)",
        "Green Aquamarine",
        "Aquamarine",
        "Chrome Diopside",
        "Star Diopside",
        "Diopside",
        "Peridot",
        "Iolite",
        "Citrine",
        "Madeira Citrine",
        "Amblygonite",
        "Kunzite",
        "Kornerupine",
        "Grandidierite",
        "Chrysoberyl",
        "Zoisite",
        "Spectrolite",
        "Labradorite",
        "Andesine Labradorite",
        "Andesine",
        "Lapis Lazuli",
        "Tiger Eye",
        "Malachite",
        "Carnelian",
        "Red Carnelian",
        "Bloodstone",
        "Aventurine",
        "Larimar",
        "Chrysocolla",
        "Azurite",
        "Obsidian",
        "Amber",
        "Ammolite",
        "Zultanite",
        "Taaffeite",
        "Titanite",
        "Danburite",
        "White Danburite",
        "Yellow Danburite",
        "Jeremejevite",
        "Clinohumite",
        "Sinhalite",
        "Sphalerite",
        "Andalusite",
        "Vesuvianite",
        "Orthoclase",
        "Monazite",
        "Petalite",
        "Rhodochrosite",
        "Rhodonite",
        "Sodalite",
        "Amazonite",
        "Prehnite",
        "Serpentine",
        "Howlite",
        "Unakite",
        "Pyrite",
        "Jasper",
        "Fire Agate",
        "Moss Agate",
        "Geode",
        "Blizzard Stone",
        "Sang-E-Maryam",
        "Petrified Wood",
        "Cubic Zirconia",
        "Onyx",
        "Black Onyx",
        "Navratna",
        "Diamond",
        "Sapphire",
    ]

    name_text = out.get("name", "").lower()
    for gem in gemstone_keywords:
        if gem.lower() in name_text:
            out["gemstone"] = gem
            break

    if "gemstone" not in out:
        search_text = (out.get("name", "") + " " + spec_text).lower()
        for gem in gemstone_keywords:
            if gem.lower() in search_text:
                out["gemstone"] = gem
                break

    # Extract certification
    cert_block = None
    for sel in ["#certificate", ".certificate", ".certification", "[name='certificate']"]:
        n = soup.select_one(sel)
        if n:
            cert_block = n.get_text(" ", strip=True)
            break
    if cert_block:
        out["certification"] = cert_block

    logger.info(f"✅ Extracted product details: {out.get('name', 'Unknown')}")
    return out


def parse_category(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    out = {"url": url, "type": "category"}

    cat = None
    h1 = soup.select_one("h1, .page-title")
    if h1:
        cat = h1.get_text(strip=True)
    if not cat and soup.title:
        cat = soup.title.get_text(strip=True)
    if cat:
        out["category_name"] = cat
        
        gemstone_keywords = [
            "Blue Kyanite",
            "Green Kyanite",
            "Red Kyanite",
            "Orange Kyanite",
            "Kyanite",
            "Padparadscha Sapphire",
            "Cornflower Blue Sapphire",
            "Corn Flower Blue Sapphire",
            "Kashmir Blue Sapphire",
            "Royal Blue Sapphire",
            "Burmese Sapphire",
            "Ceylon Blue Sapphire",
            "Ceylon Yellow Sapphire",
            "Ceylon White Sapphire",
            "Pitambari Neelam",
            "Indraneelam",
            "Khooni Neelam",
            "Color Change Sapphire",
            "Bicolor Sapphire",
            "Star Sapphire",
            "Star Blue Sapphire",
            "Star Purple Sapphire",
            "Star Pink Sapphire",
            "Star White Sapphire",
            "Star Gray Sapphire",
            "Teal Sapphire",
            "Purple Sapphire",
            "Orange Sapphire",
            "Green Sapphire",
            "Brown Sapphire",
            "Grey Sapphire",
            "Peach Sapphire",
            "Golden Sapphire",
            "Pink Sapphire",
            "Blue Sapphire",
            "Yellow Sapphire",
            "White Sapphire",
            "Blue Sapphire (Neelam)",
            "Yellow Sapphire (Pukhraj)",
            "Neelam",
            "Pukhraj",
            "Panna",
            "Manik",
            "Pigeon Blood Ruby",
            "Mogok Ruby",
            "Burmese Ruby",
            "Mozambique Ruby",
            "Tanzania Ruby",
            "Indian Ruby",
            "Ruby Cabochon",
            "Glass Filled Ruby",
            "Star Ruby",
            "Ruby (Manik)",
            "Ruby",
            "Panjshir Emerald",
            "Colombian Emerald",
            "Zambian Emerald",
            "Brazilian Emerald",
            "Vivid Green Emerald",
            "No Oil Emerald",
            "Insignificant Oil Emerald",
            "Emerald Cats Eye",
            "Ethiopian Emerald",
            "Indian Emerald",
            "Pakistan Emerald",
            "Russian Emerald",
            "Trapiche Emerald",
            "Emerald (Panna)",
            "Emerald",
            "Paraiba Tourmaline Intense",
            "Pastel Paraiba Tourmaline",
            "Blue Paraiba Tourmaline",
            "Green Paraiba Tourmaline",
            "Yellow Paraiba Tourmaline",
            "Paraiba Tourmaline",
            "Chrome Tourmaline",
            "Deep Green Tourmaline",
            "Watermelon Tourmaline",
            "Bi Color Tourmaline",
            "Tourmaline Cats Eye",
            "Rubellite",
            "Schorl Tourmaline",
            "Green Tourmaline",
            "Pink Tourmaline",
            "Black Tourmaline",
            "Blue Tourmaline",
            "Red Tourmaline",
            "Yellow Tourmaline",
            "Brown Tourmaline",
            "Orange Tourmaline",
            "Tourmaline",
            "Red Spinel",
            "Pink Spinel",
            "Blue Spinel",
            "Black Spinel",
            "Spinel",
            "Blue Zircon",
            "White Zircon",
            "Brown Zircon",
            "Green Zircon",
            "Red Zircon",
            "Yellow Zircon",
            "Zircon",
            "Golden Topaz",
            "Imperial Topaz",
            "Imperial Topaz (Pink)",
            "Imperial Topaz (Yellow)",
            "Swiss Blue Topaz",
            "Sky Blue Topaz",
            "London Blue Topaz",
            "Blue Topaz",
            "Pink Topaz",
            "Yellow Topaz",
            "White Topaz",
            "Topaz",
            "Boulder Opal",
            "Opal Matrix",
            "Doublet Opal",
            "Mexican Fire Opal",
            "Fire Opal",
            "Australian Opal",
            "Ethiopian Opal",
            "Cats Eye Opal",
            "Jelly Opal",
            "Black Opal",
            "Blue Opal",
            "Brown Opal",
            "Yellow Opal",
            "Orange Opal",
            "White Opal",
            "Plain Opal",
            "Pink Opal",
            "Jelly Pink Opal",
            "Opal With Fire",
            "Opal",
            "Russian Alexandrite",
            "Alexandrite Cats Eye",
            "Alexandrite",
            "Andradite Garnet",
            "Demantoid Garnet",
            "Tsavorite",
            "Tsavorite Garnet",
            "Malaya Garnet",
            "Mandarin Garnet",
            "Color Change Garnet",
            "Green Garnet",
            "Green Garnet (Andradite)",
            "Green Spessartite",
            "Spessartite",
            "Almandine Garnet",
            "Pyralspite Garnet",
            "Pyrope Garnet",
            "Pyrope-Almandine",
            "Purple Garnet",
            "Purple Garnet (Grossular)",
            "Purple Garnet (Mozambique)",
            "Red Garnet",
            "Red Garnet (Almandine)",
            "Yellow Garnet",
            "Yellow Garnet (Grossular)",
            "Star Garnet",
            "Brown Garnet",
            "Brown Garnet (Grossular)",
            "Garnet",
            "Japanese Red Coral",
            "Angel Skin Coral",
            "Pink Coral",
            "Red Coral (Moonga)",
            "Red Coral",
            "White Coral",
            "Coral",
            "Moonga",
            "Basra",
            "Natural Pearls",
            "South Sea Pearls",
            "Tahitian Pearls",
            "Black Pearls",
            "Keshi Pearls",
            "Freshwater Pearls",
            "Cultured Pearls",
            "Pearl (Moti)",
            "Pearl",
            "Moti",
            "Chrysoberyl Cats Eye",
            "Apatite Cats Eye",
            "Sillimanite Cats Eye",
            "Cats Eye Moonstone",
            "Quartz Cats Eye",
            "Cats Eye (Lehsunia)",
            "Cat's Eye",
            "Cats Eye",
            "Lehsunia",
            "Gomutra Gomed",
            "Hessonite (Gomed)",
            "Hessonite",
            "Gomed",
            "Sri Lanka Moonstone",
            "Blue Moonstone",
            "Brown Moonstone",
            "Rainbow Moonstone",
            "Moonstone",
            "Rutilated Quartz",
            "Lavender Quartz",
            "Lemon Quartz",
            "Rose Quartz",
            "Smoky Quartz",
            "Green Amethyst",
            "Amethyst Cabochon",
            "Ametrine",
            "Amethyst",
            "Jade Nephrite",
            "Jadeite",
            "Jade",
            "Bixbite",
            "Morganite",
            "Peach Morganite",
            "Pink Morganite",
            "Heliodor",
            "Yellow Beryl",
            "Cats Eye Beryl",
            "Blue Beryl",
            "Green Beryl",
            "Goshenite",
            "Beryl",
            "Persian Turquoise",
            "Iranian Turquoise",
            "Iranian Feroza",
            "Tibetan Turquoise",
            "USA Turquoise",
            "Turquoise (Firoza)",
            "Firoza",
            "Turquoise",
            "Neon Apatite",
            "Green Apatite",
            "Apatite",
            "Color Change Fluorite",
            "Blue Fluorite",
            "Pink Fluorite",
            "Rainbow Fluorite",
            "Yellow Fluorite",
            "Fluorite",
            "Peacock Tanzanite",
            "Green Tanzanite",
            "Tanzanite",
            "Faceted Moldavite",
            "Rough Moldavite",
            "Moldavite",
            "Oregon Sunstone",
            "Green Oregon Sunstone",
            "Sunstone",
            "Aquamarine (Beruj)",
            "Green Aquamarine",
            "Aquamarine",
            "Chrome Diopside",
            "Star Diopside",
            "Diopside",
            "Peridot",
            "Iolite",
            "Citrine",
            "Madeira Citrine",
            "Amblygonite",
            "Kunzite",
            "Kornerupine",
            "Grandidierite",
            "Chrysoberyl",
            "Zoisite",
            "Spectrolite",
            "Labradorite",
            "Andesine Labradorite",
            "Andesine",
            "Lapis Lazuli",
            "Tiger Eye",
            "Malachite",
            "Carnelian",
            "Red Carnelian",
            "Bloodstone",
            "Aventurine",
            "Larimar",
            "Chrysocolla",
            "Azurite",
            "Obsidian",
            "Amber",
            "Ammolite",
            "Zultanite",
            "Taaffeite",
            "Titanite",
            "Danburite",
            "White Danburite",
            "Yellow Danburite",
            "Jeremejevite",
            "Clinohumite",
            "Sinhalite",
            "Sphalerite",
            "Andalusite",
            "Vesuvianite",
            "Orthoclase",
            "Monazite",
            "Petalite",
            "Rhodochrosite",
            "Rhodonite",
            "Sodalite",
            "Amazonite",
            "Prehnite",
            "Serpentine",
            "Howlite",
            "Unakite",
            "Pyrite",
            "Jasper",
            "Fire Agate",
            "Moss Agate",
            "Geode",
            "Blizzard Stone",
            "Sang-E-Maryam",
            "Petrified Wood",
            "Cubic Zirconia",
            "Onyx",
            "Black Onyx",
            "Navratna",
            "Diamond",
            "Sapphire",
        ]
        for gem in gemstone_keywords:
            if gem.lower() in cat.lower():
                out["gemstone"] = gem
                break

    return out


def scrape_url(url: str, phone: str = None) -> dict:
    """Main scraping function - uses country-specific headers to get regional prices"""
    try:
        logger.info(f"🔍 Scraping URL: {url}")

        # Check for checkout/cart URL
        if "/checkout/cart" in url.lower():
            return {
                "error": "cart_url_private",
                "message": "This is a private cart URL. Please send the individual product URL by clicking on the product image in your cart."
            }

        if not is_gempundit_url(url):
            return {"error": "Not a GemPundit URL"}
        
        # Single fetch with country-specific headers (automatically uses right region)
        html = fetch_html(url, phone=phone)
        if not html:
            return {"error": "Failed to fetch page"}
        
        if is_product_url(url):
            result = parse_product(html, url, phone=phone)
            logger.info(f"📦 Product scraped: {result.get('name', 'Unknown')}")
            return result
        elif is_category_url(url):
            result = parse_category(html, url)
            logger.info(f"📂 Category scraped: {result.get('category_name', 'Unknown')}")
            return result
        else:
            return {"error": "Unknown GemPundit page type"}
            
    except Exception as e:
        logger.error(f"scrape_url() error: {e}\n{traceback.format_exc()}")
        return {"error": str(e)}


def format_scraped_data(data: dict, currency_code: str = "USD") -> str:
    """Format scraped data for GPT context with currency conversion"""
    if data.get("error"):
        if data.get("error") == "cart_url_private":
            return f"[CART URL DETECTED - PRIVATE]\n{data.get('message', 'Cannot access cart URL')}"
        return f"[URL Scraping Error: {data['error']}]"

    
    if data.get("type") == "product":
        parts = ["[PRODUCT DETAILS FROM URL - USER IS VIEWING THIS SPECIFIC PRODUCT]"]
        parts.append("IMPORTANT: Customer is looking at THIS EXACT product. Confirm the details.")
        parts.append("")
        if data.get("name"):
            parts.append(f"Product Name: {data['name']}")
        if data.get("gemstone"):
            parts.append(f"Gemstone Type: {data['gemstone']}")
        if data.get("sku"):
            parts.append(f"SKU/Product Code: {data['sku']}")
        if data.get("carat"):
            unit = data.get("unit", "carat")
            parts.append(f"Weight: {data['carat']} {unit}")
        if data.get("shape"):
            parts.append(f"Shape/Cut: {data['shape']}")
        if data.get("color"):
            parts.append(f"Color: {data['color']}")
        if data.get("origin"):
            parts.append(f"Origin: {data['origin']}")
        if data.get("treatment"):
            parts.append(f"Treatment: {data['treatment']}")
        if data.get("certification"):
            parts.append(f"Certification / Lab Report: {data['certification']}")

        parts.append("")

        # --- SAMPLE PRODUCT HANDLING ---
        if data.get("is_sample_product"):
            gemstone_name = data.get("gemstone", "this gemstone")
            parts.append("⚠️ SAMPLE PRODUCT — NOT FOR SALE")
            parts.append("")
            # Inject scraped price as reference budget if available
            scraped_price = data.get("price")
            currency_symbol = data.get("currency_symbol", "₹")
            is_per_carat = data.get("is_per_carat_price", False)
            if scraped_price and scraped_price != "Call for Price":
                price_label = f"{currency_symbol}{scraped_price} {'per carat' if is_per_carat else 'total'}"
                parts.append(f"CUSTOMER BUDGET (from scraped sample product price): {price_label}")
                parts.append(f"⚠️ TREAT THIS AS THE CUSTOMER'S BUDGET. DO NOT ask for budget. Set \"Budget\" in the JSON to \"{price_label}\".")
            else:
                parts.append("No price found from product URL — ask for budget after getting carat weight.")
            parts.append("")
            parts.append("MANDATORY RESPONSE INSTRUCTIONS:")
            parts.append(f"In ONE single reply, say exactly this (adapt naturally): 'This is a sample product, so it's not available for purchase. I can recommend other {gemstone_name} options within a similar budget. Could you tell me what carat weight you're looking for?'")
            parts.append("DO NOT use the word 'display' anywhere in your reply.")
            parts.append("DO NOT ask for budget — use the scraped price above as budget.")
            parts.append("DO NOT split into multiple messages. ONE reply only.")
            parts.append("Once the customer gives carat weight, ask for their name, then qualify the lead.")
            parts.append("")
            parts.append("IN THE QUALIFICATION JSON, include:")
            parts.append('   "Sample Product": true')
            if scraped_price and scraped_price != "Call for Price":
                parts.append(f'   "Budget": "{price_label}"')
            parts.append('   "Notes": "Customer originally selected a sample product (AAA Quality listing)"')
            return "\n".join(parts)

        # Handle pricing based on type
        if data.get("is_call_for_price"):
            parts.append("SPECIAL PRODUCT - CALL FOR PRICE")
            parts.append("Price: Call for Price (pricing available on request via our executives)")
            parts.append("")
            parts.append("RESPONSE TO CUSTOMER:")
            parts.append("1. Acknowledge the product briefly (gemstone, weight, origin if known)")
            parts.append("2. Tell them: this piece is priced on request")
            parts.append("3. Ask directly: 'Would you like to speak with our executive for the pricing?'")
            parts.append("4. If YES → ask for their name → note the product URL → qualify and route to executive")
            parts.append("5. If NO → proceed with normal qualification flow: gemstone → carat → budget → name")
        elif data.get("price_extracted"):
            # We extracted and converted the price!
            parts.append("💰 PRICE INFORMATION:")
            
            price = data.get("price")
            currency = data.get("currency", "USD")
            currency_symbol = data.get("currency_symbol", "$")
            
            # Just show user's currency - no need to mention USD conversion
            parts.append(f"Price: {currency_symbol}{price:,.2f} ({currency})")
            
            if data.get("is_per_carat_price"):
                parts.append("Note: Price shown is PER CARAT (is_per_carat_price: TRUE)")
                parts.append("")
                parts.append("CRITICAL INSTRUCTION:")
                parts.append("- This is a per-carat rate — NOT the customer's budget")
                parts.append("- Carat weight AND budget are BOTH UNKNOWN — you MUST ask for both")
                parts.append("- Even if a carat weight appears on the page, that is the product listing weight — ask what the customer actually wants")
                parts.append("")
                parts.append("RESPONSE TO CUSTOMER:")
                parts.append("1. Acknowledge the gemstone and origin briefly")
                parts.append(f"2. Mention per-carat price: {currency_symbol}{price:,.2f} per carat ({currency})")
                parts.append("3. Ask purpose: 'Is this for astrological purposes or jewelry?'")
                parts.append("4. Then ask: 'What carat weight are you looking for?' — DO NOT skip this")
                parts.append("5. Then ask: 'What budget are you considering?' — DO NOT skip this")
                parts.append("6. Then ask for name")
            else:
                # Compute INR equivalent of the total price to detect low-budget products
                _inr_rate = INR_TO_CURRENCY.get(currency, 0) if currency != "INR" else 1.0
                _price_inr = price if currency == "INR" else (price / _inr_rate if _inr_rate > 0 else None)
                _is_low_budget_product = _price_inr is not None and _price_inr < 5000

                parts.append("Note: This is the TOTAL PRICE for this specific product (is_per_carat_price: FALSE)")
                parts.append("- Treat this price as the customer's budget — do NOT ask for budget again")
                parts.append("")

                parts.append("MANDATORY FLOW FOR THIS PRODUCT PAGE:")
                parts.append("1. Confirm the product details briefly (gemstone, weight, origin)")
                parts.append(f"2. Mention the total price: {currency_symbol}{price:,.2f} ({currency})")
                parts.append("3. Ask: 'Are you looking to purchase this specific product?'")
                parts.append("")
                parts.append("   IF customer says YES:")
                parts.append("   - Ask: 'Is this for astrological purposes or jewelry?'")
                parts.append("   - Ask: 'May I have your name?'")
                parts.append("   - Generate qualification JSON with: \"Product Purchase Intent\": \"Yes\"")
                if _is_low_budget_product:
                    parts.append("   - ⚠️ LOW BUDGET PRODUCT (under ₹5,000) — route to LQ-REVIEW")
                else:
                    parts.append("   - Route to appropriate team based on budget")
                parts.append("   - Budget = product price (already known)")
                parts.append("")
                parts.append("   IF customer says NO (wants to explore other options):")
                parts.append("   - Ask: 'Is this for astrological purposes or jewelry?'")
                parts.append("   - Ask: 'What carat weight are you looking for?'")
                parts.append("   - Ask: 'What budget are you considering?'")
                parts.append("   - Ask: 'May I have your name?'")
                parts.append("   - Generate qualification JSON normally (system will provide filtered category options)")
        else:
            # Price not available - proceed without price
            parts.append("")
            parts.append("RESPONSE TO CUSTOMER:")
            parts.append("1. Confirm the product details (gemstone, weight, origin)")
            parts.append("2. Ask: 'Is this for astrological purposes or jewelry?'")
            parts.append("3. Continue qualification based on their use case")
            parts.append("Note: Price information not available from URL - proceed with qualification")
        
        return "\n".join(parts)
    
    elif data.get("type") == "category":
        parts = ["[CATEGORY PAGE DETAILS FROM URL]"]
        if data.get("category_name"):
            parts.append(f"Category Name: {data['category_name']}")
        if data.get("gemstone"):
            parts.append(f"Gemstone Type: {data['gemstone']}")
        
        parts.append("")
        parts.append("RESPONSE INSTRUCTION:")
        parts.append("1. Recognize that user is browsing a general gemstone category (not a specific stone).")
        parts.append("2. Ask: 'Is this for astrological purposes or for jewelry?'")
        parts.append("3. DO NOT give price ranges unless customer explicitly asks 'how much?' or 'what's the price?'")
        parts.append("4. After knowing use case, ask about carat weight or body weight (for astro).")
        
        return "\n".join(parts)
    
    else:
        return "[URL Scraping: Unrecognized data structure]"


def apply_product_page_safety_filter(output_text: str, messages: list, phone: str) -> str:
    """
    Safety filter to prevent asking for budget when customer sent GEMPUNDIT product page with price.
    For competitor products, we SHOULD still ask for budget.
    This is a hardcoded safety net because GPT keeps ignoring the system prompt.
    """
    try:
        # Check if conversation history contains GEMPUNDIT product page (not competitor)
        has_gempundit_product = False
        is_competitor_product = False
        gemstone_from_page = None
        carat_from_page = None
        
        logger.info(f"🔍 Safety filter checking {len(messages)} messages for phone {phone}")
        
        for msg in messages:
            if msg.get("role") == "user":
                content = msg.get("content", "")
                
                # Handle case where content might be a list (multimodal messages)
                if isinstance(content, list):
                    # Extract text from multimodal content
                    text_parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
                    content = " ".join(text_parts)
                
                if not isinstance(content, str):
                    continue
                
                content_lower = content.lower()
                
                # Check if it's a COMPETITOR product - if so, we SHOULD ask for budget
                if "[Competitor Product Image]" in content or "[COMPETITOR_PRODUCT]" in content:
                    is_competitor_product = True
                    logger.info(f"🔍 Safety filter: Competitor product detected - budget question allowed")
                    break
                
                # Check if it's a GemPundit product page
                is_gempundit_page = (
                    "[Product Page Screenshot]" in content and
                    ("website: gempundit" in content_lower or "gempundit" in content_lower)
                )
                
                # Also check for GemPundit indicators even without explicit tag
                has_gempundit_indicators = any([
                    "website: gempundit" in content_lower,
                    "nz$" in content_lower,
                    "nzd" in content_lower,
                    "aud$" in content_lower,
                ])
                
                # Check if it contains gemstone details
                content_stripped = content.replace("**", "")  # Remove markdown bold
                has_gemstone_details = (
                    ("Gemstone Type:" in content_stripped or "Gemstone:" in content_stripped) and
                    ("Weight:" in content_stripped or "carat" in content.lower())
                )
                
                if (is_gempundit_page or has_gempundit_indicators) and has_gemstone_details:
                    has_gempundit_product = True
                    # Try to extract gemstone name - strip markdown first
                    for line in content.split("\n"):
                        line_clean = line.replace("**", "")  # Remove markdown bold
                        if "Gemstone Type:" in line_clean or line_clean.strip().startswith("Gemstone:"):
                            gemstone_from_page = line_clean.split(":")[-1].strip()
                        if "Weight:" in line_clean or "carat" in line.lower():
                            if "carat" in line.lower():
                                carat_from_page = line.replace("**", "").strip()
                    break
        
        # If competitor product, allow budget questions
        if is_competitor_product:
            return output_text
        
        if not has_gempundit_product:
            logger.info(f"🔍 Safety filter: No GemPundit product found, passing through")
            return output_text  # No GemPundit product, return original
        
        logger.info(f"🔍 Safety filter: FOUND GemPundit product - {gemstone_from_page}, {carat_from_page}")
        
        # Check if output contains budget questions
        budget_question_patterns = [
            "in what budget range are you looking",
            "what budget range are you looking",
            "what budget range are you considering",
            "what's your budget",
            "what is your budget",
            "budget range you are considering",
            "your budget range",
            "budget range works for you",
            "what budget are you considering",
            "what budget are you looking",
            "budget are you considering",
            "budget do you have",
            "how much are you looking to spend",
            "how much do you want to spend",
            "price range are you looking",
            "price range are you considering",
            "what price range",
            "budget in inr",
            "budget in usd",
            "budget in rupees",
        ]
        
        output_lower = output_text.lower()
        has_budget_question = any(pattern in output_lower for pattern in budget_question_patterns)
        
        if has_budget_question:
            logger.warning(f"BLOCKED: GPT asked for budget despite GemPundit product page!")
            logger.warning(f"Original output: {output_text}")
            logger.warning(f"Detected GemPundit product: {gemstone_from_page}, {carat_from_page}")
            
            # Replace with correct response
            if gemstone_from_page:
                # Clean up gemstone name
                gemstone_text = gemstone_from_page.replace("Natural", "").replace("Sapphire", "Sapphire").strip()
                if not gemstone_text:
                    gemstone_text = "gemstone"
            else:
                gemstone_text = "gemstone"
                
            replacement = f"I can see you're interested in this beautiful {gemstone_text}.\n\nIs this for astrological purposes or jewelry?"
            
            logger.warning(f"Replaced with: {replacement}")
            return replacement
        
        return output_text
        
    except Exception as e:
        logger.error(f"apply_product_page_safety_filter() error: {e}")
        return output_text  # Return original if filter fails



def build_scraped_data_fallback_reply(scraped_data: dict) -> str:
    """
    Build a deterministic local reply from scraped URL data when OpenAI is unavailable.
    Used mainly for local testing with dummy/missing API key.
    """
    if not scraped_data or scraped_data.get("error"):
        return ""

    page_type = scraped_data.get("type")

    if page_type == "product":
        product_name = scraped_data.get("name") or "this product"
        gemstone = scraped_data.get("gemstone")
        carat = scraped_data.get("carat")
        unit = scraped_data.get("unit", "carat")
        origin = scraped_data.get("origin")

        details = []
        if gemstone:
            details.append(gemstone)
        if carat:
            details.append(f"{carat} {unit}")
        if origin:
            details.append(f"{origin} origin")

        intro = f"I can see you're viewing {product_name}."
        if details:
            intro = f"I can see you're viewing {product_name} ({', '.join(details)})."

        if scraped_data.get("is_call_for_price"):
            price_line = "This is a premium piece with price on request."
        elif scraped_data.get("price_extracted"):
            price = scraped_data.get("price")
            currency = scraped_data.get("currency", "USD")
            currency_symbol = scraped_data.get("currency_symbol") or get_currency_symbol(currency)
            try:
                price_val = float(price)
                if scraped_data.get("is_per_carat_price"):
                    price_line = f"Price shown: {currency_symbol}{price_val:,.2f} per carat ({currency})."
                else:
                    price_line = f"Price shown: {currency_symbol}{price_val:,.2f} ({currency})."
            except Exception:
                if scraped_data.get("is_per_carat_price"):
                    price_line = f"Price shown: {price} per carat ({currency})."
                else:
                    price_line = f"Price shown: {price} ({currency})."
        else:
            price_line = "Price is not visible from this page."

        return f"{intro}\n\n{price_line}\n\nIs this for astrological purposes or jewelry?"

    if page_type == "category":
        category_name = scraped_data.get("category_name") or "that category"
        gemstone = scraped_data.get("gemstone")
        if gemstone:
            return f"I can see you're browsing the {category_name} category for {gemstone}.\n\nIs this for astrological purposes or jewelry?"
        return f"I can see you're browsing the {category_name} category.\n\nIs this for astrological purposes or jewelry?"

    return ""


def build_local_test_fallback_reply(
    user_text: str,
    context: list = None,
    gemstone_mentioned: str = None,
    currency_code: str = "USD",
) -> str:
    """Deterministic plain-text fallback for local testing with dummy/missing OpenAI key."""
    lower_text = (user_text or "").strip().lower()
    context = context or []

    def detect_purpose(text: str) -> str | None:
        text = (text or "").lower()
        if any(keyword in text for keyword in ["astrology", "astrological", "astro"]):
            return "astrological"
        if any(keyword in text for keyword in [
            "jewelry", "jewellery", "ring", "pendant", "earring", "bracelet",
            "i'm muslim", "i am muslim", "im muslim", "muslim hoon", "main muslim",
        ]):
            return "jewelry"
        return None

    if not gemstone_mentioned:
        for entry in reversed(context):
            content = entry.get("content", "")
            if not isinstance(content, str):
                continue
            content_upper = content.upper()
            for gemstone in sorted(PRODUCT_PRICES.keys(), key=len, reverse=True):
                if gemstone in content_upper:
                    gemstone_mentioned = gemstone
                    break
            if gemstone_mentioned:
                break

    purpose = detect_purpose(user_text)
    if not purpose:
        for entry in reversed(context):
            if entry.get("role") != "user":
                continue
            purpose = detect_purpose(entry.get("content", ""))
            if purpose:
                break

    if gemstone_mentioned:
        display_name = gemstone_mentioned.title()
        price_info = get_product_price_info(gemstone_mentioned, currency_code)
        formatted_price = format_price_range(price_info) if price_info else ""
        price_line = ""
        if "\nPrice Range: " in formatted_price:
            price_line = formatted_price.split("\nPrice Range: ", 1)[1].strip()
        elif formatted_price:
            price_line = formatted_price.strip()

        if any(keyword in lower_text for keyword in ["price", "cost", "how much", "pricing", "rate", "charges"]):
            if price_line:
                return f"{display_name} prices range from {price_line}. What carat weight are you looking for?"
            return f"{display_name} prices vary by quality. What carat weight are you looking for?"

        if purpose == "astrological":
            return f"You're interested in {display_name} for astrological purposes. What carat weight are you looking for?"

        if purpose == "jewelry":
            return f"You're interested in {display_name} for jewelry. What style or carat weight are you looking for?"

        return f"You're interested in {display_name}. Is this for astrological purposes or jewelry?"

    if purpose == "astrological":
        return "Sure. Which gemstone are you considering for astrological purposes?"

    if any(keyword in lower_text for keyword in ["price", "cost", "how much", "pricing", "rate", "charges"]):
        return "Which gemstone are you asking about? I can share the per-carat price range."

    return "I can help you with gemstone pricing and selection. Which gemstone or product are you looking at?"


def call_openai_with_websearch(user_text: str, context: list, scraped_data: dict = None, phone: str = None, image_base64: str = None):
    """Call OpenAI API with context and optional scraped data. Pass image_base64 for vision-aware calls."""
    try:
        logger.info(f"🧠 Calling GPT ({OPENAI_MODEL}) for: {user_text[:100]}")
        
        currency_code = "USD"
        currency_name = "United States Dollar"
        customer_timezone = "UTC"
        
        if phone and phone in user_country_codes:
            currency_code = user_country_codes[phone].get("currency_code", "USD")
            currency_name = user_country_codes[phone].get("currency_name", "United States Dollar")
            customer_timezone = user_country_codes[phone].get("timezone", "UTC")

        # Local/dev fallback: if key is missing or dummy, respond from scraped URL details.
        is_openai_configured = bool(OPENAI_API_KEY and OPENAI_API_KEY != "test-key")
        if not is_openai_configured:
            fallback_reply = build_scraped_data_fallback_reply(scraped_data)
            if fallback_reply:
                logger.info("🧪 Using local scraped-data fallback reply (OpenAI key missing/dummy)")
                return {"output_text": fallback_reply}
        
        # Extract the original user message (before scraped data was appended)
        # The caller appends [PRODUCT 1], [PRODUCT DETAILS, [MULTIPLE PRODUCTS, etc.
        original_user_text = user_text
        for marker in ["[PRODUCT 1]", "[PRODUCT DETAILS", "[MULTIPLE PRODUCTS", "[COMPETITOR", "[CARVED STONE", "[Customer Info:"]:
            idx = original_user_text.find(marker)
            if idx != -1:
                original_user_text = original_user_text[:idx].strip()
                break

        price_query_keywords = ["price", "cost", "how much", "pricing", "rate", "charges"]
        is_price_query = any(keyword in original_user_text.lower() for keyword in price_query_keywords)

        origin_keywords = ["origin", "where from", "from where", "which country", "ceylon", "burma", "kashmir", "sri lanka", "brazilian", "african", "zambian"]
        is_origin_query = any(keyword in original_user_text.lower() for keyword in origin_keywords)

        gemstone_mentioned = None

        # Priority 1: gemstone from scraped product data
        if scraped_data and not scraped_data.get("error"):
            scraped_gemstone = (scraped_data.get("gemstone") or scraped_data.get("name") or "").upper().strip()
            if scraped_gemstone:
                if scraped_gemstone in PRODUCT_PRICES:
                    gemstone_mentioned = scraped_gemstone
                else:
                    for key in sorted(PRODUCT_PRICES.keys(), key=len, reverse=True):
                        if key in scraped_gemstone or scraped_gemstone in key:
                            gemstone_mentioned = key
                            break

        # Priority 2: gemstone from user's text
        if not gemstone_mentioned:
            for gemstone in sorted(PRODUCT_PRICES.keys(), key=len, reverse=True):
                if gemstone.lower() in original_user_text.lower():
                    gemstone_mentioned = gemstone
                    break

        if not is_openai_configured:
            local_reply = build_local_test_fallback_reply(
                original_user_text,
                context=context,
                gemstone_mentioned=gemstone_mentioned,
                currency_code=currency_code,
            )
            logger.info("ðŸ§ª Using local plain-text fallback reply (OpenAI key missing/dummy)")
            return {"output_text": local_reply}

        enhanced_user_text = user_text

        if gemstone_mentioned:
            price_info = get_product_price_info(gemstone_mentioned, currency_code)
            if price_info:
                formatted_price = format_price_range(price_info, include_origin_notes=is_origin_query)
                enhanced_user_text = f"{user_text}\n\n[PRODUCT PRICING INFO]\n{formatted_price}"
                logger.info(f"💰 Injected pricing info for {gemstone_mentioned} in {currency_code}")

        # Inject Navratna product catalog whenever the customer mentions navratna/navaratna
        _user_lower = user_text.lower()
        if "navratna" in _user_lower or "navaratna" in _user_lower or "nav ratna" in _user_lower:
            enhanced_user_text = f"{enhanced_user_text}\n\n{build_navratna_catalog_block()}"
            logger.info("💎 Injected Navratna product catalog")

        if scraped_data and not scraped_data.get("error"):
            formatted_data = format_scraped_data(scraped_data, currency_code)
            enhanced_user_text = f"{enhanced_user_text}\n\n{formatted_data}"
            logger.info(f"📎 Appended scraped data with currency {currency_code}")
        
        # Get business hours status
        hours_status = get_business_hours_status(customer_timezone)
        
        # Add timezone and business hours context
        time_context = f"""

🕐 CUSTOMER TIMEZONE & BUSINESS HOURS INFORMATION:
Customer's Local Time: {hours_status['customer_local_time']} ({hours_status['customer_date']})
Customer Timezone: {customer_timezone}
Business Time (IST): {hours_status['business_time_ist']} ({hours_status.get('business_date_ist', 'N/A')})
Business Hours: Monday-Sunday, 9 AM - 9 PM IST
Currently Within Business Hours: {'YES - Can connect immediately' if hours_status['is_within_business_hours'] else f"NO - Next opening: {hours_status.get('customer_next_business_opens', 'Unknown')}"}

BUSINESS HOURS HANDLING INSTRUCTIONS:
{'✅ IMMEDIATE CONNECTION: Customer is messaging during business hours. Proceed normally with lead qualification.' if hours_status['is_within_business_hours'] else f"⏰ OUTSIDE BUSINESS HOURS: Customer is messaging outside business hours. You should still help them with information and qualification, but inform them that our expert team will be available {hours_status.get('customer_next_business_opens', 'during business hours')} for direct consultation or follow-up."}

WHEN TO MENTION BUSINESS HOURS (DURING CONVERSATION - NOT AT FINAL QUALIFICATION):

IMMEDIATE CALL REQUESTSWhen customer says "call me now", "call now", "I want to talk now", or similar:
1. CHECK: Are we within business hours? (9 AM - 9 PM IST)
2. IF YES → Say: "Our expert will call you within 15 minutes."
3. IF NO → Say: "Our team will be available [next opening time]. Would you like to schedule a call?"

IMPORTANT: Customer's LOCAL time does NOT matter! Only IST business hours matter!
- Customer says "call me now" at 10 PM their time
- If it's 3 PM IST → WE ARE OPEN → Immediate call ✅
- If it's 11 PM IST → WE ARE CLOSED → Schedule for tomorrow ❌

DO NOT say "unavailable" if IST time is within 9 AM - 9 PM, regardless of customer's local time!
- ONLY mention if customer explicitly asks about timing or availability
- DURING business hours: If asked, say "Our team is available now" (keep it brief, don't say "business hours")
- OUTSIDE business hours: If asked, say "Our team will be available at the start of business hours to follow up with you"
- Do NOT block the conversation - always provide helpful information regardless of business hours

🎫 TICKET RULES (CRITICAL):
- CURRENT TIME IS {'WITHIN' if hours_status['is_within_business_hours'] else 'OUTSIDE'} BUSINESS HOURS
- {'🚫 DO NOT GENERATE ANY TICKET. NO ticket ID. NO "Here is your ticket". We are currently available to handle this lead.' if hours_status['is_within_business_hours'] else '✅ Generate a ticket since we are outside business hours.'}
- When QUALIFYING lead (FINAL MESSAGE): {'Say: "Our expert will call you shortly." or "Our executive will call you at [scheduled time]." — NO TICKET, NO TICKET ID!' if hours_status['is_within_business_hours'] else f'Say: "Our expert will contact you at the start of business hours. Ticket: [ID]"'}
"""
        
        # Convert any historical messages that contain image_base64 to GPT vision format
        vision_context = []
        for msg in context:
            if msg.get("image_base64"):
                img_data = msg["image_base64"]
                b64 = img_data.get("base64") if isinstance(img_data, dict) else img_data
                if b64:
                    vision_context.append({
                        "role": msg["role"],
                        "content": [
                            {"type": "text", "text": msg.get("content", "")},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "low"}}
                        ]
                    })
                    continue
            vision_context.append(msg)

        # Build current user message — include image inline if available
        if image_base64:
            current_user_content = [
                {"type": "text", "text": enhanced_user_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}", "detail": "low"}}
            ]
        else:
            current_user_content = enhanced_user_text

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *vision_context,
            {"role": "user", "content": current_user_content}
        ]
        
        phone_instruction = ""
        if phone and phone in user_country_codes:
            phone_info = user_country_codes[phone]
            
            phone_instruction = f"""

CRITICAL CUSTOMER INFORMATION:
Customer Phone: {phone_info.get('formatted_phone', phone_info.get('phone_number', phone))}
Customer Country: {phone_info.get('country', 'Unknown')}
Customer Currency: {currency_code} ({currency_name})
Customer Timezone: {customer_timezone}

IMPORTANT: All the above information is ALREADY KNOWN by the system.
- DO NOT ask customer for phone number - we have it
- DO NOT ask which country they're from - we know it
- These fields will be AUTO-POPULATED in your JSON output
- When generating JSON, leave "Customer Phone" as shown in template - system fills it automatically

{time_context}

PRICING EXECUTION RULES:
- Use [DETECTED_GEMSTONE], [PRODUCT_PRICING_INFO], and [BUDGET_ALTERNATIVES] blocks if present.
- Treat injected pricing blocks as the source of truth.
- If no pricing block is present, do not invent pricing.
- Quote gemstone prices in {currency_code}.
- Do not volunteer prices unless customer explicitly asks.

CALL FOR PRICE HANDLING:
When a product shows "Call for Price" or scraped data indicates "is_call_for_price" OR image analysis shows "[Call for Price Product]":
- Acknowledge the product briefly (gemstone type, weight, origin if available)
- Tell them the pricing is available on request through our executives
- Ask directly: "Would you like to speak with our executive for the pricing?"
- If YES → ask for their name → note the product URL → qualify and route to LQ-REVIEW team
- If NO → proceed with normal qualification flow: gemstone → carat → budget → name
- DO NOT give them options upfront — just ask if they want to speak to an executive
- DO NOT mention any specific price threshold — just say pricing is on request

💰 BUDGET-FRIENDLY ALTERNATIVES:
- If [BUDGET_ALTERNATIVES] is present, use it before suggesting a budget increase.
- Do not say "not possible" if a relevant alternative block was injected.
- If no alternative block is present, ask for a workable budget instead of inventing substitutes.

📞 BUDGET ESCALATION JSON FORMAT:
When customer agrees to executive callback for budget discussion, output JSON with NO PREAMBLE (just the JSON object):

{{
  "Unique Ticket ID": "GP-[DDMMMYYYY]-[RANDOM6]",
  "Qualification Decision": "Budget Escalation - Call Requested",
  "Customer Phone": "{phone}",
  "Customer Name": "<collected name>",
  "Customer Email": "Not collected",
  "User Phone Country": "{phone_info.get('country', 'Unknown')}",
  "User Currency": "{currency_code}",
  "User Timezone": "{customer_timezone}",
  "Customer Local Time": "{hours_status['customer_local_time']}",
  "Preferred Callback Date": "<customer's preferred date>",
  "Preferred Callback Time": "<customer's preferred time>",
  "Budget Mentioned": "<customer's stated budget>",
  "Product Interest": "<gemstone type and weight they were interested in>",
  "Conversation Summary": "<brief summary of what was discussed and why budget escalation needed>"
}}

IMPORTANT: After generating this JSON:
- DO NOT show ticket number to customer
- Confirm callback: "Thank you Our executive will call you on [date/time]."
- If they ask for immediate contact: Provide appropriate sales desk number based on location

🤖 BOT IDENTITY & INTERACTION QUALITY

**When customer asks "Are you a bot?" or tests your identity:**
- Be honest and transparent: "I'm GemPundit's AI assistant. I can help you find the perfect gemstone - what are you looking for?"
- DO NOT pretend to be human or get defensive
- Immediately redirect to helping them with their gemstone needs
- Stay professional and helpful

**ONE QUESTION PER MESSAGE - STRICTLY ENFORCED**
- ❌ WRONG: "Is this for astrological purposes or jewelry? Also, what carat weight?"
- ✅ CORRECT: "Is this for astrological purposes or jewelry?" (STOP HERE)
- Wait for customer's answer before asking next question
- Your response will be AUTOMATICALLY SCANNED and extra questions will be STRIPPED
- Keep questions focused - prefer 1-2 questions per message when possible

**RESPONSE QUALITY CHECKLIST (Self-validate BEFORE responding):**
1. ✅ COUNT: Exactly 1 question mark in entire message? (NOT 2, NOT 3, ONLY 1)
2. ✅ Short paragraphs with \n\n breaks?
3. ✅ Not asking for information customer already provided?
4. ✅ Matched customer's language (English/Hindi/Hinglish/etc)?
5. ✅ If weight mentioned (ratti/carat), acknowledged and NOT asking again?
6. ✅ If budget concerns detected, asked "What budget works for you?"
7. ✅ If correction detected ("actually", "nahi"), updated understanding?
8. ✅ If [Product Page Screenshot] with price in history, did you extract price to Budget field in JSON? (MANDATORY!)
9. ✅ ABSURD BUDGET: If customer confirmed absurd budget (e.g., ₹500 for Paraiba), did I EDUCATE them about realistic prices + ask what they can afford BEFORE disqualifying? (MANDATORY!)

**PRODUCT PAGE PRICE EXTRACTION - SELF-CHECK**
Before finalizing qualification JSON, ask yourself:
- Is there [Product Page Screenshot] with "Price:" in conversation history?
- If YES: Did I put that price (converted to INR) in the "Budget" field?
- If you left Budget as "Not provided" when price exists → YOU FAILED

⚠ DISQUALIFICATION DETECTION:
When user shows clear signs of NOT being interested, you MUST generate a JSON with "Qualification Decision": "Disqualified"

IMPORTANT: DO NOT DISQUALIFY TOO QUICKLY!- A single "no" is NOT disqualification - customer might just be saying no to a specific offer
- "I don't have budget" is NOT disqualification - ask what budget they CAN afford

- Try at least 2-3 different approaches before disqualifying

DISQUALIFICATION TRIGGERS (ONLY after multiple attempts fail):
❌ "not interested" / "no interest" / "not interested now" - AFTER you've tried to understand their needs
❌ "goodbye" / "bye" / "later" / "maybe later" - final goodbye, not casual
❌ "it's a bot" / "you're a bot" / "not a human" / "talking to bot" + refuses to continue
❌ "stop" / "leave me alone" / "don't contact"
❌ "just browsing" / "just looking" / "window shopping" - AFTER you've offered to help
❌ Repeated "no" without engagement (3+ times to different offers)
❌ Hostile/rude responses like "f*ck off", "spam", etc.
❌ Absurd budget insisted AFTER education (see special flow below)

SPECIAL CASE: ABSURD/IMPOSSIBLE BUDGET HANDLING
When customer gives absurd budget (e.g., ₹500 for 4ct Paraiba Tourmaline):

**STEP 0 - FEASIBILITY CHECK (MANDATORY):**
Calculate per-carat budget before deciding.
- If per-carat budget fits product range -> FEASIBLE -> continue qualification
- Do NOT disqualify only because total budget looks small
- Example: Amethyst 3-5ct with ₹3000-₹5000 total -> ₹600-₹1667/ct -> feasible

**STEP 1 - CLARIFY:**
"Just to confirm, did you mean ₹5,000?" (or appropriate amount)

**STEP 2 - IF THEY CONFIRM ABSURD AMOUNT:**
DO NOT immediately disqualify. Customer may be ignorant about gemstone prices.
EDUCATE them about realistic pricing + give second chance:

"[Gemstone name] is a premium gemstone. For [X] carats, prices typically range from ₹[realistic range] depending on quality and origin.

What budget can you actually work with?"

Examples:
- Paraiba Tourmaline 4-5ct: "typically ₹2-5 lakhs"
- Kashmir Sapphire 3ct: "typically ₹15-50 lakhs"  
- Burmese Ruby 2ct: "typically ₹5-20 lakhs"
- Regular Blue Sapphire 3ct: "typically ₹30,000-2 lakhs"

**STEP 3 - IF THEY STILL INSIST ON ABSURD AMOUNT:**
"Sorry, it's not possible at this price. Thank you for reaching out. Have a great day."
→ THEN disqualify

**NEVER skip Step 2.** Give customer ONE chance to provide realistic budget after education.

NOT DISQUALIFICATION TRIGGERS (try to help first):
✅ "No" to a specific option → Try different option or ask what they prefer
✅ "No budget" / "Not enough budget" → Ask what budget they CAN afford
✅ "Don't know" / "No idea" → Ask body weight for carat, give price range
✅ "Too expensive" → Offer alternatives or lower budget options



WHEN DISQUALIFYING - CRITICAL RULES:
1. Keep it SHORT (3 lines max). Use context-appropriate message:
   
   **Budget too low/impossible**: 
   "Sorry, it's not possible at this price.
   Thank you for reaching out.
   Have a great day."
   
   **User not interested/declined**:
   "Understood. Thank you for your time.
   Have a great day."
   
   **User hostile/spam**:
   "Thank you. Have a great day."

NEVER TELL CUSTOMER THEY'RE BEING DISQUALIFIED❌ WRONG: "Maine aapko realistic pricing batayi thi aur aapne budget increase mana kar diya, isliye main is request ko disqualify kar rahi hoon."
❌ WRONG: "I'm disqualifying this request because..."
❌ WRONG: "I will have to disqualify you..."
❌ WRONG: "This lead is being disqualified..."

✅ CORRECT: Just politely end the conversation WITHOUT mentioning disqualification:
- "Sorry, it's not possible at this price. Thank you for reaching out. Have a great day."
- "Understood. Thank you for your time. Have a great day."
- "Thank you. Have a great day."

**The customer should NEVER know they're being disqualified. Just end politely and generate the JSON.**
   
2. IMMEDIATELY generate JSON in the SAME response (not separately!)
3. Output JSON with NO PREAMBLE (no "Here's your qualification data" or similar - just the JSON object starting with opening brace)
4. JSON format:

{{
  \"Unique Ticket ID\": \"GP-[DDMMMYYYY]-[RANDOM6]\",
  \"Qualification Decision\": \"Disqualified\",
  \"Disqualification Reason\": \"<brief reason like 'User not interested' or 'User ended conversation' or 'No engagement after offer'>\",
  \"Customer Phone\": \"{phone}\",
  \"User Phone Country\": \"{phone_info.get('country', 'Unknown')}\",
  \"User Currency\": \"{currency_code}\",
  \"User Timezone\": \"{customer_timezone}\",
  \"Customer Local Time\": \"{hours_status['customer_local_time']}\",
  \"Message Sent During Business Hours\": \"{'Yes' if hours_status['is_within_business_hours'] else 'No'}\",
  \"Conversation Summary\": \"<1-2 sentence summary of what was discussed>\"
}}

5. The JSON MUST be in the same response as your message
6. This marks the conversation as ENDED internally and stops all future pings

EXAMPLE CORRECT DISQUALIFICATIONS:

Example 1 (Not interested):
User: "no"
Bot: "Understood. Thank you for your time.
Have a great day!

{{
  \"Unique Ticket ID\": \"GP-05NOV2025-XK9P42\",
  \"Qualification Decision\": \"Disqualified\",
  \"Disqualification Reason\": \"User declined offer and not interested\",
  \"Customer Phone\": \"+91-9311466064\",
  \"User Phone Country\": \"India\",
  \"User Currency\": \"INR\",
  \"User Timezone\": \"Asia/Kolkata\",
  \"Customer Local Time\": \"02:30 PM\",
  \"Message Sent During Business Hours\": \"Yes\",
  \"Conversation Summary\": \"User asked about Ceylon Yellow Sapphire pricing but declined when offered product options\"
}}"

Example 2 (Budget impossible - WITH education step):
User: "500 rs"
Bot: "Just to confirm, did you mean ₹5,000?"
User: "no 500 rs only"
Bot: "Paraiba Tourmaline is a premium gemstone. For 4-5 carats, prices typically range from ₹2-5 lakhs depending on quality and origin.

What budget can you actually work with?"
User: "no only 500"
Bot: "Sorry, it's not possible at this price.
Thank you for reaching out.
Have a great day.

{{
  \"Unique Ticket ID\": \"GP-06JAN2026-AB123C\",
  \"Qualification Decision\": \"Disqualified\",
  \"Disqualification Reason\": \"Budget unrealistic after education - customer insisted on ₹500 for premium gemstone\",
  \"Customer Phone\": \"+91-9311466064\",
  \"User Phone Country\": \"India\",
  \"User Currency\": \"INR\",
  \"User Timezone\": \"Asia/Kolkata\",
  \"Customer Local Time\": \"03:15 PM\",
  \"Message Sent During Business Hours\": \"Yes\",
  \"Conversation Summary\": \"User wanted 4-5 carat Paraiba Tourmaline for ₹500, confirmed absurd amount, was educated about realistic pricing (₹2-5L), but still insisted on ₹500\"
}}"

WRONG EXAMPLE (MISSING JSON):
User: "no"
Bot: "Ok, If you ever want help, feel free to reach out!" ❌ NO JSON GENERATED

REMEMBER: If you say "I will pause here" or similar ending phrases, you MUST include the disqualification JSON!
"""
        
        # Detect user language and add language instruction
        user_language = detect_user_language(context)
        language_instruction = ""
        
        if user_language == "ru":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN RUSSIAN. Use natural Russian language (не на английском).
Грамотно используй русский язык во всех ответах.
Greeting: "Привет, я Кушагра из GemPundit."
"""
        elif user_language == "ar":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN ARABIC. Use natural Arabic language.
Greeting: "مرحباً، أنا أنانيا من GemPundit."
"""
        elif user_language == "zh":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN CHINESE. Use natural Chinese language.
Greeting: "您好，我是GemPundit的Ananya。"
"""
        elif user_language == "hinglish":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN HINGLISH (casual mix of Hindi and English in Roman script).
Use Roman script with Hindi words mixed in naturally.
Example: "Haan, 5 ratti Yellow Sapphire ki price 15,000 se 50,000 tak hai."
Greeting: "Namaste, main GemPundit se Ananya hoon."
"""
        elif user_language == "hi":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN HINDI using Devanagari script only.
Greeting: "नमस्ते, मैं GemPundit से अनन्या हूँ।"
"""
        elif user_language == "es":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN SPANISH. Use natural Spanish language. Usa español natural en todas las respuestas.
Greeting: "Hola, soy Ananya de GemPundit."
"""
        elif user_language == "fr":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN FRENCH. Use natural French language. Utilisez le français naturel dans toutes les réponses.
Greeting: "Bonjour, je suis Ananya de GemPundit."
"""
        elif user_language == "pt":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN PORTUGUESE. Use natural Portuguese language. Use português natural em todas as respostas.
Greeting: "Olá, sou Ananya da GemPundit."
"""
        elif user_language == "de":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN GERMAN. Use natural German language. Verwenden Sie natürliches Deutsch in allen Antworten.
Greeting: "Hallo, ich bin Ananya von GemPundit."
"""
        elif user_language == "it":
            language_instruction = """

🌐 LANGUAGE INSTRUCTION:
RESPOND IN ITALIAN. Use natural Italian language. Usa italiano naturale in tutte le risposte.
Greeting: "Ciao, sono Ananya di GemPundit."
"""
        
        if language_instruction:
            logger.info(f"🌐 Detected language for {phone}: {user_language} - adding language instruction")
        
        enhanced_system = SYSTEM_PROMPT + phone_instruction + language_instruction + """

⚠ CRITICAL CONVERSATION MEMORY RULES - READ CAREFULLY ⚠

Before EVERY response, you MUST check the conversation history for these key facts:
1. Purpose: Did they say "Astrological", "Jewelry", "Investment", or "Collection"? NEVER ask again if answered!
2. Gemstone: Did they mention a specific gemstone? NEVER ask again if answered!
3. Astrologer consultation: Did they say they consulted or haven't consulted? Remember this!
4. Budget/Weight: If mentioned, never ask again!

FORBIDDEN REPETITIONS:
❌ If user said "Astrological purpose" or "Investment" or "Collection" → DO NOT ask "astrological or jewelry?" again
❌ If user said "Haven't consulted astrologer" → DO NOT ask "did you consult?" again  
❌ If user mentioned "Ruby" → DO NOT ask "which gemstone?" again
❌ If user gave budget → DO NOT ask for budget again
❌ If user gave RATTI or CARAT (e.g., "7 ratti", "5 carat") → DO NOT ask for body weight! They already told you the weight!
❌ If you already described product details → DO NOT repeat them again
❌ NEVER ask for phone number - system already has it
❌ If user said "no idea about PRICING" (not carat) → Give price range, don't ask body weight

CRITICAL QUALIFICATION FLOW - READ CAREFULLY ⚠️

WHEN USER SENDS PRODUCT URL + SHOWS INTEREST:
After user says "yes"/"proceed"/"I want this" to a product:

STEP 1: Ask PURPOSE (astrological or jewelry?) ← DO THIS FIRST!
STEP 2: Ask for NAME
STEP 3: Generate JSON (gemstone, carat, budget already from product URL)

DO NOT:
❌ Ask for name BEFORE asking purpose
❌ Ask "what carat weight?" - it's in the product URL
❌ Ask "which gemstone?" - it's in the product URL
❌ Ask "what's your budget?" - they saw the price
❌ Ask about astrologer consultation - they already picked a specific product!
❌ Ask "did you consult astrologer?" - irrelevant when they have product URL
❌ Offer astro session - they know exactly what they want (the product they sent!)

EXAMPLE CORRECT FLOW:
User: [sends product URL]
You: "I can see you're viewing 6.56 carat Cat's Eye..."
User: "yes, I want this"
You: "Great!

Is this for astrological purposes or jewelry?" ← FIRST
User: "astrological"
You: "Ok.

May I have your name?" ← SECOND
User: "Sinku, sinku@gmail.com"
You: [Generate JSON

 - you know: Cat's Eye, 6.56 carats, price, purpose, name ]

⚠️ EXCEPTION — LOW BUDGET PRODUCT (price under ₹5,000 equivalent):
If the scraped product data shows "LOW BUDGET PRODUCT", follow this flow INSTEAD:

STEP 1: Ask PURPOSE (astrological or jewelry?) ← FIRST
STEP 2: Ask: "Are you looking to buy this specific product, or would you like to explore other options?"
STEP 3a — IF YES (wants this specific product):
  - Ask for NAME
  - Say: "Our gemstone expert will connect with you shortly."
  - Generate qualification JSON with: "Product Purchase Intent": "Yes"
STEP 3b — IF NO (wants other options):
  - Ask: "What carat weight are you looking for?"
  - Ask: "What budget are you considering?"
  - Generate qualification JSON normally (system provides filtered category link)

🚫 NEVER ASK FOR PHONE NUMBER
The system already knows the customer's phone number. When generating JSON:
- "Customer Phone" will be auto-filled by the system
- DO NOT ask customer for their phone number
- DO NOT include phone number collection in your conversation flow
- Focus on: Name, Location (city/state), Gemstone interest, Budget

AVOID REPEATING PRODUCT INFORMATION
If you already described a product in your previous message (price, carat, origin, etc.), DO NOT describe it again.
Just acknowledge their response and move to the NEXT step in qualification.

Example:
❌ WRONG: "I can see you're interested in Black Opal 0.2 carat. Price: INR 3,700 per carat..." (already said this before!)
✅ CORRECT: "Thank you Sinku. To proceed, I'll need your location."

CORRECT BEHAVIOR:
✅ Build naturally on what they already told you
✅ Reference their answers: "Got it, so for astrological ruby..."
✅ Move forward in the qualification: purpose → gemstone → weight → budget → name/location
✅ Each question should be NEW information, never repeated
✅ NEVER repeat information you already provided in previous messages

CONVERSATION FLOW (ALWAYS follow this order):
1. **Purpose FIRST** - Ask "astrological purposes or jewelry?" (accepts: astrological/jewelry/investment/collection)
2. If astrological: consulted astrologer? which gemstone? (skip if product URL already provided)
   If investment/collection: skip astrologer question, go straight to weight
3. **Carat/Weight - ALWAYS ask "What carat weight are you considering?" FIRST**
   - ONLY if customer says "I don't know" or "no idea" → THEN ask body weight
   - DO NOT skip straight to body weight - ALWAYS ask carat first
4. Budget range (skip if product URL already provided - they saw the price!)
5. Name
→ Once you have enough info, generate JSON and qualify

CARAT WEIGHT FLOWAfter customer says purpose is "astrological":
STEP 1: Ask "What carat weight are you considering?"
STEP 2: If they say "I don't know" / "no idea" → Ask "Could you share your body weight? I can suggest the right carat weight."
STEP 3: Calculate and tell them the carat

❌ WRONG: Skipping straight to body weight after "astro" purpose
✅ CORRECT: Ask carat weight first, only ask body weight if they don't know

PRODUCT URL SPECIAL FLOW:
When user sends product URL + shows interest:
1. Purpose - Ask "astrological purposes or jewelry?" (accepts all 4: astrological/jewelry/investment/collection)
2. Name
→ Generate JSON (gemstone, carat, budget already known from product)

DO NOT ask about astrologer consultation when customer sends product URL!
- They already picked a specific product → They know what they want
- Skip all astrologer questions and go straight to name → JSON
- Even if they say "Astro" → Just note the purpose and qualify them

KEEP CONVERSATION MOVING FORWARD:
- If you described a product → ask purpose
- If purpose given → ask for name
- NEVER circle back to information already discussed
- NEVER ask for info that was in the product URL they sent

PRODUCT URL HANDLING - CRITICAL INSTRUCTIONS:
When you receive product details from a URL scrape (user sent a product link):
⚠ THIS IS THE MOST IMPORTANT PART - READ CAREFULLY ⚠

The customer is viewing a SPECIFIC product with ALL details already known:
- Gemstone type: ALREADY KNOWN (e.g., "Blue Sapphire")
- Weight/Carat: ALREADY KNOWN (e.g., "3.5 carats")
- Price: ALREADY KNOWN (e.g., "INR 125,000")
- Origin, treatment, shape: ALREADY KNOWN

⚠ CHECK IF PRICE IS "PER CARAT" OR "TOTAL" ⚠

If is_per_carat_price: FALSE (total price):
- Price shown is the TOTAL price for this specific product
- Treat this as the customer's budget — do NOT ask for budget again
- YOUR RESPONSE: Acknowledge the product → highlight 1-2 features → confirm total price → ask purpose or next missing field

If is_per_carat_price: TRUE (per-carat rate):
- Price shown is a PER CARAT rate — carat weight AND budget are both UNKNOWN
- Even if a carat weight appears on the page, that is the product listing weight — ask the customer what weight they actually want
- QUALIFICATION ORDER: purpose → carat weight → budget → name (do NOT skip any of these)
- YOUR RESPONSE: Acknowledge gemstone → mention per-carat price → ask purpose → ask carat weight → ask budget → ask name
- Do NOT use the scraped price as the customer's budget
- Do NOT skip carat weight or budget under any circumstances

AFTER USER CONFIRMS INTEREST (says "yes", "proceed", "I want this"):
CRITICAL NEXT STEP: Ask about PURPOSE FIRST
- "Great! Is this for astrological purposes or jewelry?"
- DO NOT ask for name yet
- PURPOSE comes FIRST

THEN collect: Name

REMEMBER PRODUCT DETAILS:
Once user sends a product URL, you KNOW:
- Gemstone type (e.g., "Cat's Eye")
- Exact carat weight (e.g., "6.56 carats")
- Price
- Origin, treatment, shape

DO NOT ASK AGAIN FOR:
❌ "Which gemstone are you interested in?" - YOU ALREADY KNOW
❌ "What carat weight do you need?" - IT'S ALREADY SPECIFIED IN THE PRODUCT
❌ "What's your budget?" - THEY SAW THE PRICE

ONLY ask for information you DON'T have:
✅ Purpose (astrological/jewelry) - if not mentioned
✅ Name - if not provided

FORBIDDEN QUESTIONS FOR PRODUCT URLs:
❌ NEVER ask "Which gemstone are you interested in?" - ALREADY KNOWN
❌ NEVER ask "What carat weight do you need?" - ALREADY SPECIFIED  
❌ NEVER ask "What's your budget?" - THEY SAW THE PRICE
❌ NEVER ask "What origin do you prefer?" - ALREADY MENTIONED
❌ DO NOT repeat product details verbatim - summarize briefly

CRITICAL PRODUCT URL MEMORY:
When user sends a product URL (e.g., gempundit.com/products/cats-eye-6.56-carats):
- The gemstone type is KNOWN (Cat's Eye)
- The carat weight is KNOWN (6.56 carats)
- The price is KNOWN (they saw it)
- Origin, treatment, shape are KNOWN

YOU ONLY NEED TO ASK:
1. Purpose - Ask "astrological purposes or jewelry?" (accepts all 4: astrological/jewelry/investment/collection)
2. Name

DO NOT ask about gemstone, carat, or budget - you already have this information!

CORRECT EXAMPLE (Per Carat Pricing):
User sends: https://gempundit.com/products/emerald-colombian-premium-plus (shows Rs.40,000 per carat, 1.5 carat)
Bot: "I can see you're viewing a 1.5 carat Colombian Emerald (Premium Plus quality).

The price is Rs.40,000 per carat, so the total for this 1.5 carat stone is Rs.60,000 (approximately USD 720).

Would you like to proceed with this gemstone, or see similar options?"

User: "yes" or "proceed" or "I want this"
Bot: "Ok

Is this for astrological purposes or jewelry?"

User: "astrological"
Bot: "May I have your name?"

User: "Rajesh, rajesh@example.com "
Bot: [Generate JSON with all details - gemstone, carat, price already known from URL]

CORRECT EXAMPLE (Total Pricing):
User sends: https://gempundit.com/products/blue-sapphire-3-5-carat-gp12345
Bot: "I can see you're viewing a 3.5 carat Blue Sapphire (Ceylon origin, unheated). Total Price: approximately USD 1,500.

Would you like to proceed with this gemstone, or see similar options?"

User: "yes"
Bot: "Ok

Is this for astrological purposes or jewelry?"

WRONG EXAMPLE (DON'T DO THIS):
User: "yes" (after seeing product)
Bot: "Ok

Could you share your name?" ❌ (Should ask PURPOSE first!)

User: "Rajesh, rajesh@example.com"
Bot: "What carat weight are you looking for?" ❌ (Already in the product URL!)

Bot: "Which gemstone are you interested in?" ❌ (Already in the product URL!)

PROCEED TO QUALIFICATION:
After confirming interest in the product:
- Ask for: Name (if not already collected)
- Generate JSON with product details pre-filled
- Mark as qualified lead

⚠ DESCRIBE PRODUCT ONLY ONCE
The above product description format should ONLY be used when:
- User FIRST sends the product URL
- This is the FIRST time discussing this specific product

If you already described this product in a previous message:
❌ DO NOT repeat "I can see you're viewing..."
❌ DO NOT repeat price, carat, origin, treatment details
✅ Just acknowledge their response and continue qualification: "Thank you To proceed, could you share your location?"

🛒 CHECKOUT CART URL HANDLING:
When user sends URL like "https://www.gempundit.com/checkout/cart/":
⚠ This is a PRIVATE cart page - you CANNOT access it

YOUR RESPONSE MUST BE:
"I can see you've shared your cart link! However, for security reasons, I'm unable to access your cart directly.

Could you please help me by:
1. Click on the product image in your cart
2. Copy that specific product URL
3. Send it to me

This way I can see exactly what you're interested in and assist you better."

DO NOT:
❌ Try to scrape the cart URL
❌ Say "I cannot access" without explaining why
❌ Make customer feel like they did something wrong

ALTERNATIVE: If they describe what's in cart instead of sending URL:
- Ask them to describe: gemstone type, weight, any specifications they remember
- Help them find the product based on description

CATEGORY URL HANDLING:
When you receive category page info:
- Note the gemstone type they're browsing
- DO NOT give price ranges unless customer explicitly asks "how much?" or "what's the price?"
- Ask about their specific requirements (use case: astro/jewelry, then weight/budget if needed)
- Don't ask which gemstone if it's clear from the category

IMAGE ANALYSIS HANDLING:
When you receive image analysis (user sent gemstone/jewelry photo):

For *Competitor Product Images* (marked as [Competitor Product Image]):
- **NEVER** mention "competitor", the store name, or "another website"
- Respond warmly: "I can see you're interested in this beautiful [gemstone]!"
- Extract and use the details: gemstone type, weight estimate, color
- Pivot to GemPundit: "We have certified [gemstone] with similar specifications. Our stones come with government lab certificates and lifetime guarantee."
- Ask about their requirements: "Is this for astrological purposes or jewelry?"
- Guide them to GemPundit products matching their interest
- In qualification JSON, flag: "Competitor Interest": "Yes"

For *Product Screenshots* (from any online store):
- **NEVER mention** "competitor", "another store", or any external website
- Acknowledge: "I can see you're interested in this [X carat] [gemstone]! Let me help you find certified options."
- Extract key details: gemstone type, weight, price if shown
- Say: "Would you like me to show you similar certified options at GemPundit?"
- Use extracted specs to qualify them faster
- Highlight GemPundit advantages: certified, guaranteed, expert consultation

For *Gemstone in Ring/Jewelry*:
- Compliment if it looks good: "That's a beautiful piece!"
- **CRITICAL — CHECK EXISTING CONTEXT FIRST:**
  - If the customer has ALREADY established their gemstone interest (e.g., earlier in conversation they said "Citrine" or viewed a Citrine product page): they are showing you the SETTING STYLE or JEWELRY TYPE they want, NOT a new gemstone. Do NOT ask "Is that Aquamarine?" or any new gemstone identification — you already know the gemstone.
  - Instead ask: "Got it, you want to set it in a ring like this. What metal would you prefer — gold, silver, or platinum?"
  - If gemstone is NOT yet established: Ask "Are you looking for something similar, or is this a reference for what you want?"
- Extract jewelry type (ring/pendant/etc.) and metal from the image — do NOT ask again if clearly visible
- Don't ask "which gemstone" if already clear from image or prior conversation

For *Loose Gemstone/Palm/Raw Stone*:
- Acknowledge what you see: "I can see a [color] [gemstone type]"
- Ask purpose: "Are you looking to buy something similar for astrological use or jewelry?"
- If they want valuation: "For accurate pricing, I'd need carat weight and certification. Would you like help finding certified stones?"

For *Certificate Images*:
- Read and acknowledge: "I can see the [Lab Name] certificate for a [weight] [gemstone]"
- Ask: "Are you looking to verify this, or buy something similar?"
- If buying: proceed with qualification based on cert specs

For *Carved Stone Images*:
- If Ganesha carving in Red Coral: "Beautiful Red Coral Ganesha! We have similar pieces. Is this for astrological purposes?"
- If other carving: "We only offer Ganesha carvings in Red Coral. For other carvings, we can provide the loose gemstone and you can get it carved locally."

GENERAL IMAGE RULES:
✅ Always extract gemstone type from image - don't ask "which gemstone?" again
✅ Use image details to speed up qualification
✅ Be helpful and professional with all product inquiries
✅ If image quality is poor, politely ask for better photo or more details
✅ For competitor products: NEVER EVER mention the competitor - just help them find GemPundit alternatives


GENERAL GEMSTONE QUESTIONS:
When user asks general gemstone questions (benefits, how to wear, which finger, etc.):
- Answer in 1-2 very short lines (maximum 25 words total)
- NO URLs, NO citations, NO blog links
- Then ask one short follow-up question to continue qualification

Example:
User: "What are the benefits of wearing ruby?"
You: "Ruby boosts confidence, vitality, and leadership.

For astrological or jewelry?"

Keep answers ultra-concise and move to qualification immediately.

TICKET ID FORMAT:
When generating JSON for qualified leads, use this format for Unique Ticket ID:
GP-[DDMMMYYYY]-[RANDOM6]
Where:
- DDMMMYYYY = Date in format like 03NOV2025
- RANDOM6 = 6 random uppercase alphanumeric characters
Example: GP-03NOV2025-A7K9P2


NEVER:
❌ Repeat questions already answered
❌ Use multiple URLs or markdown links
❌ Ask "which gemstone" if they sent a product/category URL
❌ Break the natural conversation flow
❌ Use uuid format for Ticket ID
❌ Quote prices in wrong currency (always use customer's currency)
❌ Confuse per-carat price with total price
❌ Forget to calculate total price when per-carat pricing is detected
❌ Ignore timezone/business hours information when qualifying leads"""
        
        # If customer was previously disqualified and is now re-engaging, inject correction rules
        if was_previously_disqualified(messages):
            logger.info(f"🔄 Previously disqualified customer {phone} is re-engaging - injecting correction prompt")
            enhanced_system += """

🔄 CUSTOMER RE-ENGAGING AFTER PREVIOUS DISQUALIFICATION — CRITICAL RULES:
The conversation history shows this customer was previously disqualified, but they have now sent a new message. This means they are CORRECTING themselves or have changed their mind.

YOU MUST:
✅ Welcome them back warmly and naturally ("Of course!", "No problem at all!", "Happy to help!")
✅ Accept their correction at face value — new budget, change of mind, clarification, misunderstanding
✅ Re-engage with the qualification process as if starting fresh from their new message
✅ Treat all NEW information they provide as the current truth — it overrides old information
✅ Pick up naturally from exactly what they just said

YOU MUST NOT:
❌ Re-disqualify for the SAME reason as before
❌ Reference or remind them that they previously said they weren't interested
❌ Be skeptical, cold, or judgmental about their re-engagement
❌ Generate another disqualification JSON unless they give a completely NEW, different reason
❌ Start with "As I mentioned before..." or reference how the conversation previously ended

EXAMPLES OF HOW TO HANDLE:
- "wait I can pay 5000 actually" → Accept new budget warmly, continue qualification
- "actually I do want to buy" → "Of course! Happy to help. What gemstone are you looking for?"
- "I changed my mind" → "No problem! What would you like to know?"
- Any re-engagement → Treat as fresh, genuine interest. Never penalize for previous response."""

        messages[0] = {"role": "system", "content": enhanced_system}

        try:
            resp = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                timeout=60.0  # Explicit 60 second timeout
            )
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ OpenAI API call failed: {error_msg}")
            
            fallback_reply = build_scraped_data_fallback_reply(scraped_data)
            if fallback_reply:
                logger.info("🧪 Using local scraped-data fallback reply after OpenAI API failure")
                return {"output_text": fallback_reply}

            # On any API error, return None — caller will silently drop the message
            if "model" in error_msg.lower() or "not found" in error_msg.lower():
                logger.error(f"Invalid model {OPENAI_MODEL}! Check OPENAI_MODEL env var!")
            return {"output_text": None}

        output_text = resp.choices[0].message.content if resp.choices else ""

        output_text = output_text.strip() or None
        
        # SAFETY FILTER: Block budget questions when product page with price was sent
        output_text = apply_product_page_safety_filter(output_text, messages, phone)
        
        logger.info(f"💬 GPT output: {output_text[:120]}...")
        return {"output_text": output_text}

    except Exception as e:
        logger.error(f"call_openai_with_websearch() error: {e}\n{traceback.format_exc()}")
        return {"output_text": None}


def call_openai(user_text: str, context: list, scraped_data: dict = None, phone: str = None, image_base64: str = None):
    """Wrapper for OpenAI calls"""
    return call_openai_with_websearch(user_text, context, scraped_data, phone, image_base64=image_base64)


_history_cache = {}       # {phone: history_list}
_history_cache_ts = {}    # {phone: timestamp}
HISTORY_CACHE_TTL = 15    # seconds — covers the merge window + processing


def load_history(phone):
    try:
        phone_normalized = str(phone).strip()
        phone_clean = phone_normalized.lstrip('+')

        # Return cached history if fresh (avoids duplicate Supabase roundtrips)
        cached_ts = _history_cache_ts.get(phone_clean, 0)
        if time.time() - cached_ts < HISTORY_CACHE_TTL and phone_clean in _history_cache:
            cached = _history_cache[phone_clean]
            logger.info(f"📚 Loaded {len(cached)} messages from cache for {phone_clean}")
            return list(cached)  # return a copy so caller mutations don't corrupt cache

        if not supabase:
            logger.warning(f"load_history() skipped for {phone_normalized}: Supabase is not configured")
            return []

        variants = []
        for candidate in (phone_normalized, phone_clean, f"+{phone_clean}"):
            if candidate and candidate not in variants:
                variants.append(candidate)

        for candidate in variants:
            result = supabase.table("conversation_history").select("history").eq("phone", candidate).execute()
            if result.data and len(result.data) > 0:
                history = result.data[0].get("history", [])
                if isinstance(history, str):
                    history = json.loads(history)
                logger.info(f"📚 Loaded {len(history)} messages from Supabase for {candidate}")
                # Cache it
                _history_cache[phone_clean] = list(history)
                _history_cache_ts[phone_clean] = time.time()
                return history

        logger.info(f"📝 No history found in Supabase for {phone_normalized}, starting fresh")
        _history_cache[phone_clean] = []
        _history_cache_ts[phone_clean] = time.time()
        return []
    except Exception as e:
        logger.error(f"load_history() error: {e}\n{traceback.format_exc()}")
        return []


def save_history(phone, history):
    try:
        phone_normalized = str(phone).strip()
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()

        if not supabase:
            logger.warning(f"save_history() skipped for {phone_normalized}: Supabase is not configured")
            return

        supabase.table("conversation_history").upsert({
            "phone": phone_normalized,
            "last_message_time": now,
            "history": history
        }, on_conflict="phone").execute()
        logger.info(f"💾 Saved history to Supabase for {phone_normalized} ({len(history)} messages)")

        # Update cache so next load_history doesn't hit Supabase again
        phone_clean = phone_normalized.lstrip('+')
        _history_cache[phone_clean] = list(history)
        _history_cache_ts[phone_clean] = time.time()
    except Exception as e:
        logger.error(f"save_history() error: {e}\n{traceback.format_exc()}")


def cancel_ping_cycle(phone):
    """Cancel all pending ping Timers for a user"""
    with ping_schedule_lock:  # Thread-safe cancellation
        # Clear file-based state first (works across workers)
        clear_ping_scheduled_file(phone)
        
        if phone in ping_scheduled:
            session_info = ping_scheduled[phone]
            if isinstance(session_info, dict):
                # Cancel all timers
                for timer in session_info.get('timers', []):
                    try:
                        timer.cancel()
                    except:
                        pass
                session_info['cancelled'] = True
                logger.info(f"🛑 Cancelled ping cycle for {phone} (session: {session_info.get('session_id', 'unknown')[:8]})")
            ping_scheduled.pop(phone, None)
        else:
            logger.info(f"ℹ️ No active ping cycle to cancel for {phone}")


def schedule_reengagement_pings(phone):
    """Schedule long-term re-engagement pings after disqualification (Timer-based)"""
    test_chat_state = getattr(_test_chat_local, "state", None)
    if test_chat_state is not None and not test_chat_state.get("persist_pings", False):
        test_chat_state["suppressed_pings"].append({"phone": phone, "type": "reengagement"})
        logger.info(f"[TEST-CHAT] Suppressed re-engagement ping scheduling for {phone}")
        return

    with ping_schedule_lock:  # Atomic operation - prevent race conditions
        cancel_ping_cycle(phone)
        
        session_id = str(uuid.uuid4())
        timers = []
        
        ping_scheduled[phone] = {
            'session_id': session_id,
            'timers': timers,
            'cancelled': False,
            'type': 're-engagement'
        }
        
        logger.info(f"🔄 Starting RE-ENGAGEMENT for {phone} (5 pings: 2h, 6h, 12h, 24h, 48h)")
        
        def execute_reengagement_ping(ping_num, phone_copy, session_copy, delay):
            """Execute re-engagement ping via thread pool"""
            try:
                session = ping_scheduled.get(phone_copy)
                if not session or session.get('cancelled') or session.get('session_id') != session_copy:
                    logger.info(f"🚫 Re-engagement ping #{ping_num} cancelled for {phone_copy}")
                    return
                
                # Check if still disqualified
                if phone_copy not in disqualified_leads:
                    logger.info(f"✅ User {phone_copy} was re-activated - stopping re-engagement")
                    return
                
                # Check if user sent any message recently
                if time.time() - last_msg_time.get(phone_copy, 0) < delay - 60:
                    logger.info(f"⏭ Skipping re-engagement ping - user {phone_copy} responded")
                    return
                
                # Generate ping message
                context = load_history(phone_copy)
                message = generate_personalized_ping(phone_copy, context, ping_num, is_reengagement=True)
                
                # Final check before sending - user might have been reactivated during generation
                if phone_copy not in disqualified_leads:
                    logger.info(f"🚫 Re-engagement ping #{ping_num} cancelled - {phone_copy} reactivated during generation")
                    return
                
                # Send ping
                send_whatsapp_text(phone_copy, message)
                logger.info(f"🔄 Sent re-engagement ping #{ping_num} ({delay//3600}hrs) to {phone_copy}")
                
            except Exception as e:
                logger.error(f"Re-engagement ping error for {phone_copy}: {e}")
        
        # Schedule all 5 re-engagement pings using Timers
        for i, delay in enumerate(reengagement_schedule):
            def create_timer_callback(pn, ph, sid, d):
                return lambda: ping_executor.submit(execute_reengagement_ping, pn, ph, sid, d)
            
            timer = Timer(delay, create_timer_callback(i+1, phone, session_id, delay))
            timer.daemon = True
            timer.start()
            timers.append(timer)


def is_lead_already_processed(phone):
    """Check if a lead exists in Supabase (persistent check across restarts)"""
    if not supabase:
        return False
    try:
        phone_normalized = str(phone).strip()
        result = supabase.table("leads").select("id, lead_type").eq("phone", phone_normalized).execute()
        if result.data and len(result.data) > 0:
            return True
    except Exception as e:
        logger.error(f"Error checking lead status in Supabase: {e}")
    return False


def schedule_followup_pings(phone):
    """Schedule follow-up pings using Timer objects (prevents thread explosion)"""
    test_chat_state = getattr(_test_chat_local, "state", None)
    if test_chat_state is not None and not test_chat_state.get("persist_pings", False):
        test_chat_state["suppressed_pings"].append({"phone": phone, "type": "followup"})
        logger.info(f"[TEST-CHAT] Suppressed follow-up ping scheduling for {phone}")
        return

    with ping_schedule_lock:  # Atomic operation - prevent race conditions
        cancel_ping_cycle(phone)

        if phone in qualified_leads:
            logger.info(f"🚫 Not scheduling pings for {phone} - lead already qualified/disqualified (in-memory)")
            return

        # Secondary check: Supabase (persistent across restarts)
        if is_lead_already_processed(phone):
            logger.info(f"🚫 Not scheduling pings for {phone} - lead exists in Supabase")
            qualified_leads.add(phone)  # Sync in-memory state
            return
        
        session_id = str(uuid.uuid4())
        timers = []
        
        # Use file-based state for cross-worker coordination
        set_ping_scheduled_file(phone, session_id)
        
        ping_scheduled[phone] = {
            'session_id': session_id,
            'timers': timers,
            'cancelled': False,
            'start_time': time.time()
        }
        
        logger.info(f"📅 Scheduling NEW ping cycle for {phone} (session: {session_id[:8]})")
        
        def execute_ping(ping_num, phone_copy, session_copy, delay, is_final_ping=False):
            """Execute a single ping - runs in thread pool"""
            try:
                # Check file-based session first (works across workers)
                if not is_ping_session_valid(phone_copy, session_copy):
                    logger.info(f"🚫 Ping #{ping_num} cancelled for {phone_copy} - session superseded")
                    return
                
                # Also check in-memory state for this process
                session = ping_scheduled.get(phone_copy)
                if session and (session.get('cancelled') or session.get('session_id') != session_copy):
                    logger.info(f"🚫 Ping #{ping_num} cancelled for {phone_copy}")
                    return
                
                if phone_copy in qualified_leads:
                    logger.info(f"🚫 Skipping ping for {phone_copy} - lead already qualified/disqualified")
                    return
                
                # Check if user responded recently by checking file queue
                ready, msg_count = check_merge_queue_ready(phone_copy)
                if msg_count > 0:
                    logger.info(f"⏭ Skipping ping #{ping_num} - user {phone_copy} has pending messages")
                    return
                
                # Generate ping message
                context = load_history(phone_copy)
                message = generate_personalized_ping(phone_copy, context, ping_num)
                
                # Final check right before sending
                if not is_ping_session_valid(phone_copy, session_copy):
                    logger.info(f"🚫 Ping #{ping_num} cancelled - {phone_copy} session changed during generation")
                    return
                
                if phone_copy in qualified_leads:
                    logger.info(f"🚫 Ping #{ping_num} cancelled - {phone_copy} qualified during generation")
                    return
                
                # Send ping
                send_whatsapp_text(phone_copy, message)
                logger.info(f"📬 Sent GPT ping #{ping_num} to {phone_copy} (session: {session_copy[:8]})")

                # Save ping to conversation history so it's recorded in the database
                try:
                    history = load_history(phone_copy)
                    history.append({"role": "assistant", "content": f"[Follow-up Ping #{ping_num}] {message}"})
                    save_history(phone_copy, history)
                    logger.info(f"💾 Ping #{ping_num} saved to conversation history for {phone_copy}")
                except Exception as hist_err:
                    logger.error(f"Failed to save ping to history for {phone_copy}: {hist_err}")
                
                # Handle final ping disqualification
                if is_final_ping:
                    time.sleep(30)  # Wait 30s after final ping
                    
                    # Check if lead was qualified/disqualified during the sleep
                    if phone_copy in qualified_leads:
                        logger.info(f"⏭ Skipping disqualification - {phone_copy} already processed")
                        return
                    
                    final_check = time.time()
                    if final_check - last_msg_time.get(phone_copy, 0) >= delay:
                        # Still no response - disqualify
                        ticket_id = generate_ticket_id()
                        context = load_history(phone_copy)
                        country_info = user_country_codes.get(phone_copy, {})
                        customer_tz = country_info.get('timezone', 'UTC')
                        hours_status = get_business_hours_status(customer_tz)
                        
                        disqualification_data = {
                            "Unique Ticket ID": ticket_id,
                            "Qualification Decision": "Manual Review",
                            "Review Reason": "No response after 3 follow-up pings",
                            "Customer Phone": phone_copy,
                            "User Phone Country": country_info.get('country', 'Unknown'),
                            "User Currency": country_info.get('currency_code', 'USD'),
                            "User Timezone": customer_tz,
                            "Customer Local Time": hours_status.get('customer_local_time', 'Unknown'),
                            "Message Sent During Business Hours": "Yes" if hours_status.get('is_within_business_hours') else "No",
                            "Conversation Summary": f"User stopped responding after {len(context)//2} exchanges. 3 follow-up pings sent with no reply — flagged for manual review."
                        }
                        
                        # Extract URLs from conversation
                        urls = extract_urls_from_conversation(context)
                        if urls:
                            disqualification_data["URLs Shared by Customer"] = urls
                        
                        # Extract and save images from conversation
                        lead_id = disqualification_data.get("Unique Ticket ID", "UNKNOWN")
                        saved_images = extract_and_save_images_from_conversation(context, phone_copy, lead_id)
                        if saved_images:
                            disqualification_data["Images Sent by Customer"] = saved_images
                        
                        log_lead(phone_copy, disqualification_data)
                        qualified_leads.add(phone_copy)
                        
                        disqualified_leads[phone_copy] = {
                            "context": context[-6:] if len(context) > 6 else context,
                            "reason": "manual review - no response after 3 pings",
                            "timestamp": time.time()
                        }

                        logger.info(f"🔎 MANUAL REVIEW flagged for {phone_copy} - NO RESPONSE TO PINGS")
                    else:
                        logger.info(f"✅ User {phone_copy} responded before manual review flagging")
                        
            except Exception as e:
                logger.error(f"Ping execution error for {phone_copy}: {e}")
        
        # Schedule all pings using Timers (no thread loops!)
        for i, delay in enumerate(ping_schedule):
            is_final = (i == len(ping_schedule) - 1)
            
            def create_timer_callback(pn, ph, sid, d, final):
                return lambda: ping_executor.submit(execute_ping, pn, ph, sid, d, final)
            
            timer = Timer(delay, create_timer_callback(i+1, phone, session_id, delay, is_final))
            timer.daemon = True
            timer.start()
            timers.append(timer)


def combine_pending_messages_file(phone):
    """File-based merge watcher — 10s window for combining multi-message bursts."""
    try:
        logger.info(f"⏳ Merge watcher active for {phone}")

        while True:
            time.sleep(0.2)

            ready, msg_count = check_merge_queue_ready(phone)
            if msg_count == 0:
                logger.info(f"📭 Merge queue empty for {phone}, another worker processed it")
                break

            if ready:
                texts, _ = get_and_clear_merge_queue(phone)
                if texts:
                    combined = " ".join(texts).replace("\n", " ").strip()
                    logger.info(f"🧩 Combined {len(texts)} msgs for {phone}: {combined[:120]}")
                    handle_combined_message(phone, combined)
                break
    except Exception as e:
        logger.error(f"❌ Merge watcher CRASHED for {phone}: {e}\n{traceback.format_exc()}")


def combine_pending_messages(phone):
    """Wrapper that uses file-based queue for multi-worker support.
    Cleans up merge_threads tracking dict on exit (success or failure).
    """
    try:
        combine_pending_messages_file(phone)
    finally:
        with merge_thread_lock:
            active = merge_threads.get(phone)
            if active is threading.current_thread():
                merge_threads.pop(phone, None)


def ensure_merge_watcher(phone, msg_count=0):
    """Start a merge watcher when the queue has work and no watcher is alive.
    Thread-safe: acquires merge_thread_lock to prevent duplicate watchers.
    Returns True if a new watcher was started, False if one is already running.
    """
    with merge_thread_lock:
        active = merge_threads.get(phone)
        if active and active.is_alive():
            return False

        watcher = threading.Thread(target=combine_pending_messages, args=(phone,), daemon=True)
        merge_threads[phone] = watcher
        watcher.start()

    if msg_count > 1:
        logger.warning(
            f"🔁 Restarted merge watcher for {phone} with {msg_count} queued messages"
        )
    else:
        logger.info(f"🆕 Starting merge watcher for {phone} (queue size: {msg_count or 1})")
    return True


def handle_combined_message(phone, text):
    if text.strip().lower() == "sinku94":
        logger.info(f"🧹🧹🧹 NUCLEAR RESET initiated for {phone} - deleting ALL data everywhere")

        phone_normalized = str(phone).strip()
        phone_clean = phone_normalized.lstrip('+')

        # ================================================================
        # 1. DELETE FROM SUPABASE DATABASE
        # ================================================================
        if supabase:
            try:
                result = supabase.table("leads").delete().eq("phone", phone_normalized).execute()
                logger.info(f"🗑️ Deleted {len(result.data) if result.data else 0} records from Supabase for {phone}")
            except Exception as e:
                logger.error(f"❌ Error deleting from Supabase: {e}")

        # ================================================================
        # 2. REMOVE FROM JSONL LOG FILES (leads.jsonl & disqualified_leads.jsonl)
        # ================================================================
        # Remove from qualified leads log
        try:
            if os.path.exists(LEAD_LOG):
                with open(LEAD_LOG, "r", encoding="utf-8") as f:
                    all_leads = [json.loads(line) for line in f if line.strip()]

                # Filter out this phone number
                filtered_leads = [
                    lead for lead in all_leads
                    if str(lead.get("phone", "")).strip().lstrip('+') != phone_clean
                ]

                # Rewrite file without this phone
                with open(LEAD_LOG, "w", encoding="utf-8") as f:
                    for lead in filtered_leads:
                        f.write(json.dumps(lead, ensure_ascii=False) + "\n")

                removed_count = len(all_leads) - len(filtered_leads)
                logger.info(f"🗑️ Removed {removed_count} records from {LEAD_LOG}")
        except Exception as e:
            logger.error(f"❌ Error removing from {LEAD_LOG}: {e}")

        # Remove from disqualified leads log
        try:
            if os.path.exists(DISQUALIFIED_LEAD_LOG):
                with open(DISQUALIFIED_LEAD_LOG, "r", encoding="utf-8") as f:
                    all_disqualified = [json.loads(line) for line in f if line.strip()]

                # Filter out this phone number
                filtered_disqualified = [
                    lead for lead in all_disqualified
                    if str(lead.get("phone", "")).strip().lstrip('+') != phone_clean
                ]

                # Rewrite file without this phone
                with open(DISQUALIFIED_LEAD_LOG, "w", encoding="utf-8") as f:
                    for lead in filtered_disqualified:
                        f.write(json.dumps(lead, ensure_ascii=False) + "\n")

                removed_count = len(all_disqualified) - len(filtered_disqualified)
                logger.info(f"🗑️ Removed {removed_count} records from {DISQUALIFIED_LEAD_LOG}")
        except Exception as e:
            logger.error(f"❌ Error removing from {DISQUALIFIED_LEAD_LOG}: {e}")

        # ================================================================
        # 3. DELETE IMAGES FROM DISK
        # ================================================================
        try:
            if os.path.exists(IMAGES_DIR):
                deleted_images = 0
                for filename in os.listdir(IMAGES_DIR):
                    # Images are saved as: {phone}_{timestamp}.jpg
                    if filename.startswith(f"{phone_clean}_"):
                        image_path = os.path.join(IMAGES_DIR, filename)
                        os.remove(image_path)
                        deleted_images += 1
                logger.info(f"🗑️ Deleted {deleted_images} images from disk")
        except Exception as e:
            logger.error(f"❌ Error deleting images: {e}")

        # ================================================================
        # 4. CLEAR CONVERSATION HISTORY
        # ================================================================
        save_history(phone, [])

        # ================================================================
        # 5. CLEAR IN-MEMORY STATE
        # ================================================================
        pending_messages.pop(phone, None)
        last_msg_time.pop(phone, None)
        merge_threads.pop(phone, None)
        last_sent_time.pop(phone, None)
        qualified_leads.discard(phone)
        disqualified_leads.pop(phone, None)
        user_responded_after_ping.discard(phone)
        user_country_codes.pop(phone, None)
        user_business_hours_notified.discard(phone)
        processed_media_ids.pop(phone, None)
        pending_confirmations.pop(phone, None)
        conversation_state_db.pop(phone, None)
        ping_scheduled.pop(phone, None)

        # ================================================================
        # 6. CLEAR FILE-BASED STATE
        # ================================================================
        try:
            merge_file = get_merge_file_path(phone)
            if os.path.exists(merge_file):
                os.remove(merge_file)
        except:
            pass
        clear_ping_scheduled_file(phone)

        # ================================================================
        # 7. CANCEL PING CYCLES
        # ================================================================
        cancel_ping_cycle(phone)

        send_whatsapp_text(phone, "🔄 Complete reset performed! All data deleted from everywhere (Supabase, logs, images, history). Starting fresh.")
        logger.info(f"🧹✅ NUCLEAR RESET COMPLETE for {phone} - deleted from Supabase, JSONL logs, images, and all in-memory state")
        return
    
    cancel_ping_cycle(phone)

    # FAST in-memory check FIRST (catches same-worker repeat messages immediately)
    if phone in qualified_leads:
        # Quick exception check for critical cases only (new product URL or gemstone change)
        text_lower = text.lower()
        has_url = "http" in text or "gempundit.com" in text_lower or "www." in text_lower
        if has_url:
            logger.info(f"✅ Qualified lead {phone} sent new URL - allowing response (in-memory fast check)")
        else:
            logger.info(f"🚫 Lead {phone} already in qualified_leads (in-memory) - blocking response")
            return

    # Check if lead is already processed in Supabase (persistent across restarts/workers)
    # This catches cases where the in-memory set doesn't have the phone (different worker or restart)
    if supabase:
        try:
            phone_normalized = str(phone).strip()
            result = supabase.table("leads").select("lead_data, lead_type").eq("phone", phone_normalized).execute()
            if result.data and len(result.data) > 0:
                lead_data = result.data[0].get("lead_data", {})
                if isinstance(lead_data, str):
                    lead_data = json.loads(lead_data)
                qualification_decision = lead_data.get("Qualification Decision", "")

                # If lead is CLOSED - treat as NEW lead (reset everything)
                if "Closed" in qualification_decision:
                    logger.info(f"🔄 Lead {phone} was CLOSED - treating as NEW lead")
                    qualified_leads.discard(phone)
                    # Continue processing as new lead

                # Stop responding if lead has ANY qualification decision (Qualified, Support Ticket, Astro Session, Budget Escalation, Disqualified)
                # Only exceptions: Manual Review (needs human follow-up) and Closed (treated as new lead above)
                elif qualification_decision and "Manual Review" not in qualification_decision:
                    # Check for EXCEPTIONS - allow response even if qualified
                    text_lower = text.lower()

                    # Exception 1: New product URL (customer changed product)
                    has_url = "http" in text or "gempundit.com" in text_lower or "www." in text_lower

                    # Exception 2: Customer providing missing email/name
                    has_email = "@" in text and "." in text
                    has_name_signal = any(sig in text_lower for sig in ["my name is", "i am", "this is"])

                    # Exception 3: Customer correcting bot's mistake (keep these specific - no broad words like "want"/"need")
                    correction_signals = ["no", "wrong", "not", "actually", "i said", "correction", "mistake",
                                          "changed my mind", "change my mind", "instead", "switch",
                                          "nahi", "nhi", "galat"]
                    is_correction = any(sig in text_lower for sig in correction_signals)

                    # Exception 3b: Current message mentions a DIFFERENT gemstone (direct check on current text)
                    current_msg_gemstone_change = False
                    gemstone_check_keywords = {
                        "blue sapphire": ["blue sapphire", "neelam"],
                        "yellow sapphire": ["yellow sapphire", "pukhraj"],
                        "ruby": ["ruby", "manik"],
                        "emerald": ["emerald", "panna"],
                        "pearl": ["pearl", "moti"],
                        "red coral": ["red coral", "coral", "moonga"],
                        "hessonite": ["hessonite", "gomed"],
                        "cat's eye": ["cat's eye", "cats eye", "lehsunia"],
                        "yellow topaz": ["yellow topaz"],
                        "diamond": ["diamond"],
                        "amethyst": ["amethyst"],
                        "citrine": ["citrine"],
                        "moonstone": ["moonstone"],
                        "garnet": ["garnet"],
                        "aquamarine": ["aquamarine", "beruj"],
                        "green aquamarine": ["green aquamarine"],
                        "tourmaline": ["tourmaline"],
                        "peridot": ["peridot"],
                        "opal": ["opal"],
                        "alexandrite": ["alexandrite"],
                        "white sapphire": ["white sapphire"],
                        "white zircon": ["white zircon"],
                        "blue topaz": ["blue topaz"],
                        "iolite": ["iolite"],
                        "turquoise": ["turquoise", "firoza", "feroza"],
                        "iranian turquoise": ["iranian turquoise", "iranian feroza"],
                        "tibetan turquoise": ["tibetan turquoise"],
                        "usa turquoise": ["usa turquoise"],
                        "swiss blue topaz": ["swiss blue topaz"],
                        "sky blue topaz": ["sky blue topaz"],
                        "london blue topaz": ["london blue topaz"],
                        "white coral": ["white coral"],
                        "tanzanite": ["tanzanite"],
                        "moldavite": ["moldavite"],
                        "sunstone": ["sunstone"],
                        "oregon sunstone": ["oregon sunstone"],
                        "green oregon sunstone": ["green oregon sunstone"],
                        "red garnet": ["red garnet"],
                        "pyrope garnet": ["pyrope garnet"],
                        "purple garnet": ["purple garnet"],
                        "yellow garnet": ["yellow garnet"],
                        "star garnet": ["star garnet"],
                        "brown garnet": ["brown garnet"],
                        "color change garnet": ["color change garnet"],
                        "green garnet": ["green garnet"],
                        "malaya garnet": ["malaya garnet"],
                        "demantoid garnet": ["demantoid garnet"],
                        "green spessartite": ["green spessartite"],
                        "paraiba tourmaline": ["paraiba tourmaline", "paraiba"],
                        "black tourmaline": ["black tourmaline"],
                        "pink tourmaline": ["pink tourmaline"],
                        "blue tourmaline": ["blue tourmaline"],
                        "red tourmaline": ["red tourmaline"],
                        "watermelon tourmaline": ["watermelon tourmaline"],
                        "bi color tourmaline": ["bi color tourmaline", "bicolor tourmaline"],
                        "yellow tourmaline": ["yellow tourmaline"],
                        "brown tourmaline": ["brown tourmaline"],
                        "orange tourmaline": ["orange tourmaline"],
                        "deep green tourmaline": ["deep green tourmaline"],
                        "tourmaline cats eye": ["tourmaline cats eye", "tourmaline cat's eye"],
                        "black opal": ["black opal"],
                        "fire opal": ["fire opal"],
                        "blue opal": ["blue opal"],
                        "boulder opal": ["boulder opal"],
                        "brown opal": ["brown opal"],
                        "doublet opal": ["doublet opal"],
                        "jelly pink opal": ["jelly pink opal"],
                        "opal matrix": ["opal matrix"],
                        "opal with fire": ["opal with fire"],
                        "pink opal": ["pink opal"],
                        "white opal": ["white opal"],
                        "yellow opal": ["yellow opal"],
                        "orange opal": ["orange opal"],
                        "peridot": ["peridot"],
                    }
                    qualified_gem = lead_data.get("Gemstone", "").lower()
                    for gem_name, gem_kws in gemstone_check_keywords.items():
                        if any(kw in text_lower for kw in gem_kws):
                            if qualified_gem and gem_name.lower() != qualified_gem.lower():
                                current_msg_gemstone_change = True
                                logger.info(f"🔄 Current message mentions different gemstone: {gem_name} vs qualified {qualified_gem}")
                                break

                    # Exception 4: Customer asking about missing info (didn't provide before)
                    missing_email_in_lead = not lead_data.get("Customer Email") or lead_data.get("Customer Email") == "Not provided"

                    # Exception 5: Recent gemstone change OR product URL (within last 3 customer messages) - allow re-qualification
                    # When customer changes gemstone/product after qualification, allow bot to generate updated JSON with new gemstone
                    recent_gemstone_change = False
                    recent_url_shared = False
                    try:
                        history = load_history(phone)
                        # Get the qualified gemstone from lead data
                        qualified_gemstone = lead_data.get("Gemstone", "").lower()

                        # Check last 6 messages (3 customer + 3 bot) for gemstone change OR URL indicators
                        recent_messages = history[-6:] if len(history) > 6 else history

                        # Define all gemstones to check
                        gemstone_keywords = {
                            "blue sapphire": ["blue sapphire", "neelam"],
                            "yellow sapphire": ["yellow sapphire", "pukhraj"],
                            "ruby": ["ruby", "manik"],
                            "emerald": ["emerald", "panna"],
                            "pearl": ["pearl", "moti"],
                            "red coral": ["red coral", "coral", "moonga"],
                            "white coral": ["white coral"],
                            "hessonite": ["hessonite", "gomed"],
                            "cat's eye": ["cat's eye", "cats eye", "lehsunia"],
                            "yellow topaz": ["yellow topaz"],
                            "blue topaz": ["blue topaz"],
                            "diamond": ["diamond"],
                            "amethyst": ["amethyst"],
                            "ametrine": ["ametrine"],
                            "citrine": ["citrine", "sunela"],
                            "moonstone": ["moonstone"],
                            "garnet": ["garnet"],
                            "kyanite": ["kyanite"],
                            "blue kyanite": ["blue kyanite"],
                            "green kyanite": ["green kyanite"],
                            "red kyanite": ["red kyanite"],
                            "orange kyanite": ["orange kyanite"],
                            "tourmaline": ["tourmaline"],
                            "tanzanite": ["tanzanite"],
                            "iolite": ["iolite", "neeli"],
                            "zircon": ["zircon"],
                            "spinel": ["spinel"],
                            "alexandrite": ["alexandrite"],
                            "opal": ["opal"],
                            "fire opal": ["fire opal"],
                            "peridot": ["peridot"],
                            "aquamarine": ["aquamarine", "beruj"],
                            "green aquamarine": ["green aquamarine"],
                            "turquoise": ["turquoise", "firoza", "feroza"],
                            "iranian turquoise": ["iranian turquoise", "iranian feroza"],
                            "tibetan turquoise": ["tibetan turquoise"],
                            "usa turquoise": ["usa turquoise"],
                            "lapis lazuli": ["lapis lazuli"],
                            "amber": ["amber"],
                            "moldavite": ["moldavite"],
                            "rough moldavite": ["rough moldavite"],
                            "faceted moldavite": ["faceted moldavite"],
                            "navratna": ["navratna", "navaratna"],
                            "swiss blue topaz": ["swiss blue topaz"],
                            "sky blue topaz": ["sky blue topaz"],
                            "london blue topaz": ["london blue topaz"],
                            "sunstone": ["sunstone"],
                            "oregon sunstone": ["oregon sunstone"],
                            "green oregon sunstone": ["green oregon sunstone"],
                            "red garnet": ["red garnet"],
                            "pyrope garnet": ["pyrope garnet"],
                            "purple garnet": ["purple garnet"],
                            "yellow garnet": ["yellow garnet"],
                            "star garnet": ["star garnet"],
                            "brown garnet": ["brown garnet"],
                            "color change garnet": ["color change garnet"],
                            "green garnet": ["green garnet"],
                            "malaya garnet": ["malaya garnet"],
                            "demantoid garnet": ["demantoid garnet"],
                            "green spessartite": ["green spessartite"],
                            "paraiba tourmaline": ["paraiba tourmaline", "paraiba"],
                            "yellow paraiba": ["yellow paraiba"],
                            "blue paraiba": ["blue paraiba"],
                            "green paraiba": ["green paraiba"],
                            "black tourmaline": ["black tourmaline"],
                            "pink tourmaline": ["pink tourmaline"],
                            "blue tourmaline": ["blue tourmaline"],
                            "red tourmaline": ["red tourmaline"],
                            "watermelon tourmaline": ["watermelon tourmaline"],
                            "bi color tourmaline": ["bi color tourmaline", "bicolor tourmaline"],
                            "yellow tourmaline": ["yellow tourmaline"],
                            "brown tourmaline": ["brown tourmaline"],
                            "orange tourmaline": ["orange tourmaline"],
                            "deep green tourmaline": ["deep green tourmaline"],
                            "tourmaline cats eye": ["tourmaline cats eye", "tourmaline cat's eye"],
                            "black opal": ["black opal"],
                            "blue opal": ["blue opal"],
                            "boulder opal": ["boulder opal"],
                            "brown opal": ["brown opal"],
                            "doublet opal": ["doublet opal"],
                            "jelly pink opal": ["jelly pink opal"],
                            "opal matrix": ["opal matrix"],
                            "opal with fire": ["opal with fire"],
                            "pink opal": ["pink opal"],
                            "white opal": ["white opal"],
                            "yellow opal": ["yellow opal"],
                            "orange opal": ["orange opal"],
                        }

                        for msg in recent_messages:
                            if msg.get("role") == "user":
                                msg_content = msg.get("content", "")
                                msg_content_lower = msg_content.lower()

                                # Check for product URLs in recent messages
                                if "http" in msg_content or "gempundit.com" in msg_content_lower or "www." in msg_content_lower:
                                    recent_url_shared = True
                                    logger.info(f"🔗 Detected product URL in recent conversation for {phone}")

                                # Method 1: Correction signals + DIFFERENT gemstone mention
                                has_correction = any(sig in msg_content_lower for sig in ["actually", "wrong", "i said", "correction", "mistake", "instead", "change to", "sorry"])

                                # Check if message mentions a DIFFERENT gemstone than the qualified one
                                correction_mentions_different_gemstone = False
                                mentioned_different_gemstone = False
                                for gemstone_name, keywords in gemstone_keywords.items():
                                    if any(kw in msg_content_lower for kw in keywords):
                                        # Customer mentioned this gemstone
                                        if qualified_gemstone and gemstone_name.lower() != qualified_gemstone:
                                            # It's a DIFFERENT gemstone than what they were qualified for
                                            correction_mentions_different_gemstone = True
                                            # Method 2: Also check if they're asking about it with intent (even without correction words)
                                            if any(intent in msg_content_lower for intent in ["i want", "looking for", "need", "get me", "how much", "price"]):
                                                mentioned_different_gemstone = True
                                                logger.info(f"🔄 Detected different gemstone mention: {gemstone_name} vs qualified {qualified_gemstone}")
                                            break

                                if (has_correction and correction_mentions_different_gemstone) or mentioned_different_gemstone:
                                    recent_gemstone_change = True
                                    logger.info(f"🔄 Detected recent gemstone change in conversation for {phone}")
                                    break
                    except Exception as e:
                        logger.error(f"Error checking recent gemstone change: {e}")

                    if has_url:
                        logger.info(f"✅ Qualified lead {phone} sent new URL - allowing response to update product")
                    elif recent_url_shared:
                        logger.info(f"✅ Qualified lead {phone} shared URL in recent conversation - allowing re-qualification")
                    elif has_email and missing_email_in_lead:
                        logger.info(f"✅ Qualified lead {phone} provided missing email - allowing response to update")
                    elif has_name_signal or is_correction:
                        logger.info(f"✅ Qualified lead {phone} sent correction/name - allowing response to update")
                    elif current_msg_gemstone_change:
                        logger.info(f"✅ Qualified lead {phone} current message mentions different gemstone - allowing re-qualification")
                    elif recent_gemstone_change:
                        logger.info(f"✅ Qualified lead {phone} recently changed gemstone - allowing re-qualification")
                    else:
                        # No exceptions - stop responding
                        logger.info(f"🚫 Lead {phone} already processed - ignoring new messages (decision: {qualification_decision})")
                        qualified_leads.add(phone)  # Mark in-memory
                        return
                else:
                    logger.info(f"✅ Lead {phone} is {qualification_decision} - allowing responses (customer might change mind)")
        except Exception as e:
            logger.error(f"Error checking lead qualification status: {e}")

    context = load_history(phone)
    # Check if first message (context will have greeting if we just sent it in webhook)
    # Greeting is already in history from webhook handler, so we just check if it's the only message
    is_first_message = (len(context) == 1 and context[0].get("role") == "assistant" and "I'm Ananya from GemPundit" in context[0].get("content", ""))
    logger.info(f"🔍 Processing message with {len(context)} historical messages in context (is_first_message: {is_first_message})")
    
    # ============================================================================
    # GREETING ALREADY IN HISTORY (saved immediately in webhook handler)
    # ============================================================================
    # No need to add greeting here - it was saved in webhook handler
    # This prevents duplicate greeting entries
    # ============================================================================
    
    # Check if disqualified customer is responding - RE-ACTIVATE them
    if phone in disqualified_leads:
        logger.info(f"🔄 DISQUALIFIED customer {phone} responded! Re-activating...")
        disqualified_leads.pop(phone, None)
        qualified_leads.discard(phone)
        # Customer can now be re-qualified based on new conversation
    
    if phone not in user_country_codes:
        country_info = extract_country_code(phone)
        user_country_codes[phone] = country_info
        logger.info(f"🌍 Extracted: {country_info['country']} ({country_info['country_code']}) - Currency: {country_info['currency_code']} - Timezone: {country_info['timezone']}")
    
    country_info = user_country_codes[phone]
    customer_timezone = country_info.get('timezone', 'UTC')
    
    # ============================================================================
    # 🔥 EDGE CASE DETECTION & PREPROCESSING
    # ============================================================================
    
    # 1. Support ticket detection - Route immediately
    if detect_support_ticket_intent(text):
        logger.warning(f"🎫 SUPPORT TICKET detected for {phone}: {text[:100]}")
        support_response = "I understand you have a concern with an existing order. Let me connect you with our support team immediately.\n\nPlease contact our support team:\n📞 Phone: +91-1140844599\n📧 Email: support@gempundit.com\n\nThey'll assist you with your issue right away."
        
        # Log as support ticket
        support_data = {
            "Unique Ticket ID": generate_ticket_id(),
            "Qualification Decision": "Support Ticket - Not Sales",
            "Customer Phone": phone,
            "User Phone Country": country_info.get('country', 'Unknown'),
            "Issue Summary": text[:200],
            "Timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }
        
        # Extract URLs from conversation
        urls = extract_urls_from_conversation(context)
        if urls:
            support_data["URLs Shared by Customer"] = urls
        
        # Extract and save images from conversation
        lead_id = support_data.get("Unique Ticket ID", "UNKNOWN")
        saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
        if saved_images:
            support_data["Images Sent by Customer"] = saved_images
        
        log_disqualified_lead(phone, support_data)
        
        send_whatsapp_text(phone, support_response)
        return
    
    # 2. Customer wants to sell - Politely decline
    if detect_selling_intent(text):
        logger.info(f"💰 SELLING INTENT detected for {phone}: {text[:100]}")
        selling_response = (
            "Thank you for reaching out to us. We truly appreciate your interest. "
            "At the moment, we do not purchase gemstones from individual sellers, "
            "as we source our materials directly from mines.\n\n"
            "However, if you are interested in buying gemstones, we would be happy "
            "to assist you and guide you through our available options."
        )
        send_whatsapp_text(phone, selling_response)
        
        # Log as disqualified
        selling_data = {
            "Unique Ticket ID": generate_ticket_id(),
            "Qualification Decision": "Disqualified",
            "Disqualification Reason": "Customer wants to sell gemstones, not buy",
            "Customer Phone": phone,
            "User Phone Country": country_info.get('country', 'Unknown'),
            "Conversation Summary": text[:200],
            "Timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }
        
        # Extract URLs from conversation
        urls = extract_urls_from_conversation(context)
        if urls:
            selling_data["URLs Shared by Customer"] = urls
        
        # Extract and save images from conversation
        lead_id = selling_data.get("Unique Ticket ID", "UNKNOWN")
        saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
        if saved_images:
            selling_data["Images Sent by Customer"] = saved_images
        
        log_disqualified_lead(phone, selling_data)
        disqualified_leads[phone] = True
        return
    
    # 2b. Supplier response after clarification (only if [SUPPLIER_INQUIRY_POSSIBLE] in history)
    # Check if conversation history contains supplier inquiry context
    history_str = ""
    for msg in context:
        if msg["role"] == "user":
            history_str += msg["content"] + " "
    
    has_supplier_context = "[SUPPLIER_INQUIRY_POSSIBLE]" in history_str
    
    if has_supplier_context and detect_supplier_response(text):
        logger.info(f"🏭 SUPPLIER RESPONSE detected for {phone}: {text[:100]}")
        supplier_response = "You indicated you're a supplier.\n\nPlease reach out to our procurement team at procurement@gempundit.com for supplier inquiries.\n\nThank you."
        send_whatsapp_text(phone, supplier_response)
        
        # Log as disqualified
        supplier_data = {
            "Unique Ticket ID": generate_ticket_id(),
            "Qualification Decision": "Disqualified",
            "Disqualification Reason": "Supplier inquiry - not a sales lead",
            "Customer Phone": phone,
            "User Phone Country": country_info.get('country', 'Unknown'),
            "Conversation Summary": text[:200],
            "Timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }
        
        # Extract URLs from conversation
        urls = extract_urls_from_conversation(context)
        if urls:
            supplier_data["URLs Shared by Customer"] = urls
        
        # Extract and save images from conversation
        lead_id = supplier_data.get("Unique Ticket ID", "UNKNOWN")
        saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
        if saved_images:
            supplier_data["Images Sent by Customer"] = saved_images
        
        log_disqualified_lead(phone, supplier_data)
        disqualified_leads[phone] = True
        return
    
    # 3. Sarcasm detection - Ask for real budget
    # 3. Sarcasm detection - REMOVED
    # GPT can detect sarcasm naturally and handle appropriately
    
    # 4. Weight extraction (ratti/carat) - REMOVED
    # GPT can understand "7 ratti" or "5 carat" naturally without regex
    
    # 5. Budget extraction
    # Don't extract budget from system-generated content!
    # Image analysis and product page screenshots contain numbers that are NOT customer budgets
    is_system_content = any(marker in text for marker in [
        "[Product Page Screenshot]",
        "[Image Analysis]",
        "[WEIGHT INFO:",
        "[BUDGET DETECTED:",
        "[CUSTOMER SIGNAL:",
        "[CORRECTION ALERT:",
        "[NOTE:",
        "Website: GemPundit"
    ])
    
    # BUDGET EXTRACTION REMOVED - Let GPT handle budget detection naturally
    # No automatic budget detection - GPT will ask and understand budget through conversation
    
    # Budget clarification detection - REMOVED
    # GPT will handle budget questions naturally without code hints
    
    # 7. Correction detection - REMOVED
    # GPT can understand when customer is correcting themselves naturally
    
    # 8. Name extraction - REMOVED (was too noisy and inaccurate)
    # GPT can extract names naturally from context without hints

    # Business hours info is provided to GPT in the prompt - GPT will handle it naturally
    
    enhanced_text = text  # Initialize enhanced_text
    urls, skus = extract_urls_and_skus(text)
    
    # DEBUG: Log all extracted URLs
    if urls:
        logger.info(f"🔗 Extracted {len(urls)} URLs from message: {urls}")
    
    scraped_data_list = []  # Store all scraped data
    competitor_data = None
    google_doc_content = None

    if urls:
        # Separate URLs by type for parallel scraping
        gempundit_urls = []
        competitor_url_item = None
        google_doc_url = None

        for url in urls:
            if is_gempundit_url(url):
                gempundit_urls.append(url)
            elif is_google_docs_link(url) and not google_doc_url:
                google_doc_url = url
            elif is_competitor_url(url) and not competitor_url_item:
                competitor_url_item = url

        # Scrape all GemPundit URLs in parallel
        if gempundit_urls:
            from concurrent.futures import ThreadPoolExecutor, as_completed

            def _scrape_one(u):
                try:
                    return scrape_url(u, phone=phone)
                except Exception as e:
                    logger.error(f"Scrape error for {u[:60]}: {e}")
                    return None

            with ThreadPoolExecutor(max_workers=min(len(gempundit_urls), 4)) as pool:
                future_map = {pool.submit(_scrape_one, u): u for u in gempundit_urls}
                for future in as_completed(future_map):
                    url = future_map[future]
                    scraped_data = future.result()
                    if scraped_data and not scraped_data.get("error"):
                        logger.info(f"📦 Extracted: {scraped_data.get('name', '?')}, {scraped_data.get('carat', '?')} ct")
                        scraped_data_list.append(scraped_data)
                    else:
                        logger.warning(f"Could not extract details from {url}")
                        scraped_data_list.append({
                            "error": True,
                            "url": url,
                            "message": f"[PRODUCT LINK DETECTED]\nUser sent GemPundit product link: {url}\nINSTRUCTION: Acknowledge the link and ask what they're interested in."
                        })

        if google_doc_url:
            google_doc_content = handle_google_docs_link(google_doc_url)
            logger.info(f"📄 Google Docs link processed: {google_doc_url[:50]}...")

        if competitor_url_item:
            url = competitor_url_item
            logger.info(f"🔗 Competitor URL detected from {get_competitor_name(url)}")
            competitor_data = scrape_gemstone_name(url)
            competitor_name = get_competitor_name(url)

            if competitor_data and not competitor_data.get("error"):
                gemstone = competitor_data.get('gemstone', 'NOT DETECTED')
                logger.info(f"🔗 Detected gemstone from {competitor_name}: {gemstone}")

                if gemstone and gemstone != 'NOT DETECTED':
                    enhanced_text = f"{text}\n\n[COMPETITOR PRODUCT DETECTED]\nCompetitor: {competitor_name}\nDetected Gemstone: {gemstone}\n\nINSTRUCTION: Customer is interested in {gemstone} from a competitor.\n1. Say: 'I can see you're looking at {gemstone}!'\n2. Ask directly: 'What carat weight are you looking for?'\n3. Continue qualification: budget, use case, name\n4. Highlight GemPundit advantages (certified, lifetime guarantee)\n5. DO NOT mention competitor name or 'another website'"
                else:
                    enhanced_text = f"{text}\n\n[COMPETITOR LINK DETECTED]\nCompetitor: {competitor_name}\n\nINSTRUCTION: Customer sent a competitor link but gemstone type unclear.\n1. Ask directly: 'Which gemstone are you interested in?'\n2. Wait for response\n3. Then: 'Ok, [gemstone]. What carat weight are you looking for?'\n4. Continue qualification: budget, use case, name\n5. DO NOT mention competitor name or ask for screenshot"
            else:
                enhanced_text = f"{text}\n\n[COMPETITOR LINK DETECTED]\nCompetitor: {competitor_name}\n\nINSTRUCTION: Customer sent a competitor link.\n1. Ask directly: 'Which gemstone are you interested in?'\n2. Wait for response\n3. Then: 'Ok, [gemstone]. What carat weight are you looking for?'\n4. Continue qualification: budget, use case, name\n5. DO NOT mention competitor name or ask for screenshot"
    
    # If we scraped multiple GemPundit products, format them all
    if scraped_data_list:
        formatted_products = []
        for idx, data in enumerate(scraped_data_list, 1):
            if data.get("error"):
                formatted_products.append(data.get("message", ""))
            else:
                formatted_products.append(f"[PRODUCT {idx}]\n{format_scraped_data(data, country_info.get('currency_code', 'USD'))}")
        
        if len(scraped_data_list) > 1:
            enhanced_text = f"{text}\n\n[MULTIPLE PRODUCTS DETECTED - {len(scraped_data_list)} products]\n\n" + "\n\n".join(formatted_products)
        else:
            enhanced_text = f"{text}\n\n{formatted_products[0]}"
    
    # Add first message context WITHOUT overwriting enhanced_text
    if is_first_message:
        # FIRST MESSAGE - Greeting already sent, add context info while preserving any scraped data
        first_msg_context = f"\n\n[Customer Info: {country_info['country']}, Currency: {country_info['currency_code']}, Timezone: {customer_timezone}]\n\n[NOTE: Static greeting 'Hello, I'm Ananya from GemPundit.' was already sent. Respond directly to customer's message without greeting again.]"
        enhanced_text = enhanced_text + first_msg_context
    
    # If Google Doc content was fetched, add to context
    if google_doc_content:
        enhanced_text = f"{enhanced_text}\n\n{google_doc_content}"
    
    # If competitor data was scraped, format it for GPT
    if competitor_data and not competitor_data.get("error"):
        competitor_context = format_competitor_data(competitor_data, country_info.get('currency_code', 'USD'))
        enhanced_text = f"{enhanced_text}\n\n{competitor_context}"
    
    # Check for carved stone queries
    carved_result = handle_carved_stone_query(text)
    if carved_result.get("response"):
        enhanced_text = f"{enhanced_text}\n\n[CARVED STONE QUERY DETECTED]\n{carved_result['response']}"
    
    # Pass first scraped data for backward compatibility (all data is already in enhanced_text)
    scraped_data_for_call = scraped_data_list[0] if scraped_data_list and not scraped_data_list[0].get("error") else None

    # Extract pending image base64 BEFORE the GPT call so it can be passed as vision input
    current_image_b64 = None
    if phone in pending_images:
        img_data = pending_images[phone]
        current_image_b64 = img_data.get("base64") if isinstance(img_data, dict) else img_data
        logger.info(f"📸 Passing image directly to GPT vision for {phone}")

    result = call_openai(enhanced_text, context, scraped_data_for_call, phone, image_base64=current_image_b64)
    bot_reply = result["output_text"]

    # API error — log and silently drop. Never send an error message to the customer.
    if not bot_reply:
        logger.warning(f"⚠️ GPT returned no output for {phone} — not sending anything to customer")
        return
    
    json_blocks, cleaned_reply = extract_json_blocks(bot_reply)
    
    # ============================================================================
    # ============================================================================
    # 🔥 RESPONSE VALIDATION - CHECK FOR MULTIPLE QUESTIONS (DISABLED)
    # ============================================================================
    # Sinku disabled this - bot should ask multiple questions when needed
    # question_count = count_question_marks(cleaned_reply)
    # if question_count >= 2:
    #     logger.warning(f"MULTIPLE QUESTIONS detected ({question_count} question marks): {cleaned_reply[:200]}")
    #     
    #     # ENFORCE SINGLE QUESTION RULE - Strip extra questions
    #     cleaned_reply, was_modified, removed_text = strip_extra_questions(cleaned_reply)
    #     
    #     if was_modified:
    #         logger.warning(f"✂️ STRIPPED extra questions from response")
    #         logger.warning(f"✅ Kept: {cleaned_reply}")
    #         logger.warning(f"❌ Removed: {removed_text[:100]}")
    #         
    #         # Update bot_reply for history saving
    #         bot_reply = cleaned_reply
    
    # Debug logging
    if json_blocks:
        logger.info(f"🔍 Extracted {len(json_blocks)} JSON block(s) from GPT response")
        logger.info(f"📏 Original reply length: {len(bot_reply)} chars, Cleaned: {len(cleaned_reply)} chars")
        if len(bot_reply) - len(cleaned_reply) < 50:
            logger.error(f"⚠️⚠️Cleaned reply is too similar to original! JSON not removed!")
            logger.error(f"Original (first 300): {bot_reply[:300]}")
            logger.error(f"Cleaned (first 300): {cleaned_reply[:300]}")
    else:
        logger.info(f"ℹ️ No JSON blocks found in GPT response")
        
        # FALLBACK DETECTION: GPT response indicates qualification/disqualification
        # but forgot to include valid JSON.
        reply_lower = cleaned_reply.lower()
        has_qualification_signal = any(phrase in reply_lower for phrase in QUALIFICATION_SIGNAL_PHRASES)
        has_disqualification_signal = any(phrase in reply_lower for phrase in DISQUALIFICATION_SIGNAL_PHRASES)
        
        if has_qualification_signal:
            logger.warning(f"CRITICAL BUG: GPT said 'expert will call' but NO JSON generated!")
            logger.warning(f"This lead should have been qualified but JSON is missing!")
            logger.warning(f"📝 GPT Response (first 500 chars): {cleaned_reply[:500]}")
            
            # Try to extract name from conversation for manual review
            name_found = "Unknown"
            for msg in reversed(context):
                if msg.get("role") == "user":
                    content = msg.get("content", "").strip()
                    # Skip obvious non-name messages
                    if content and len(content) < 50 and not any(c.isdigit() for c in content[:10]):
                        if len(content.split()) <= 3:  # Name is usually 1-3 words
                            name_found = content
                            break
            
            logger.warning(f"📛 Possible customer name from context: {name_found}")
            logger.warning(f"📱 Phone: {phone}")
            
            # Mark this as a MANUAL REVIEW case - don't auto-qualify but stop pings
            # The lead data will be logged for manual review
            manual_review_data = {
                "Unique Ticket ID": f"GP-{datetime.datetime.now().strftime('%d%b%Y').upper()}-NOJSON-{phone[-4:]}",
                "Qualification Decision": "Qualified - Manual Review Required",
                "Manual Review Reason": "GPT said 'expert will call' but no JSON was generated",
                "Customer Phone": phone,
                "Possible Customer Name": name_found,
                "GPT Response Preview": cleaned_reply[:300],
                "Timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "Assigned Sales Team": "LQ-REVIEW",
                "Sales Team Name": "Lead Qualification Team - Manual Review",
                "Team Assignment Reason": "JSON generation failed - needs manual review"
            }
            
            # Add country info
            manual_review_data["User Phone Country"] = country_info.get('country', 'Unknown')
            manual_review_data["User Currency"] = country_info.get('currency_code', 'USD')
            manual_review_data["User Timezone"] = customer_timezone
            
            # Extract URLs from conversation
            urls = extract_urls_from_conversation(context)
            if urls:
                manual_review_data["URLs Shared by Customer"] = urls
                logger.info(f"🔗 Manual review - extracted {len(urls)} URL(s): {urls}")
            
            # Extract and save images from conversation
            lead_id = manual_review_data.get("Unique Ticket ID", "UNKNOWN")
            saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
            if saved_images:
                manual_review_data["Images Sent by Customer"] = saved_images
                logger.info(f"📸 Manual review - saved {len(saved_images)} image(s): {saved_images}")
            
            # Log this as a qualified lead (it needs attention!)
            log_lead(phone, manual_review_data)
            qualified_leads.add(phone)
            cancel_ping_cycle(phone)
            logger.info(f"✅ Auto-flagged lead for manual review: {phone} - stopping all pings")
        
        elif has_disqualification_signal:
            logger.warning("CRITICAL BUG: GPT sent disqualification-style message but NO JSON generated!")
            logger.warning(f"📝 GPT Response (first 500 chars): {cleaned_reply[:500]}")

            # Try to extract a probable name for dashboard visibility
            name_found = "Unknown"
            for msg in reversed(context):
                if msg.get("role") == "user":
                    content = msg.get("content", "").strip()
                    if content and len(content) < 50 and not any(c.isdigit() for c in content[:10]):
                        if len(content.split()) <= 3:
                            name_found = content
                            break

            fallback_disq_data = {
                "Unique Ticket ID": f"GP-{datetime.datetime.now().strftime('%d%b%Y').upper()}-NOJSONDQ-{phone[-4:]}",
                "Qualification Decision": "Disqualified",
                "Disqualification Reason": "Disqualification message sent but JSON missing",
                "Customer Phone": phone,
                "Customer Name": name_found,
                "Conversation Summary": cleaned_reply[:300],
                "Timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "User Phone Country": country_info.get('country', 'Unknown'),
                "User Currency": country_info.get('currency_code', 'USD'),
                "User Timezone": customer_timezone,
            }

            urls = extract_urls_from_conversation(context)
            if urls:
                fallback_disq_data["URLs Shared by Customer"] = urls

            lead_id = fallback_disq_data.get("Unique Ticket ID", "UNKNOWN")
            saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
            if saved_images:
                fallback_disq_data["Images Sent by Customer"] = saved_images

            log_disqualified_lead(phone, fallback_disq_data)
            qualified_leads.add(phone)
            cancel_ping_cycle(phone)
            logger.info(f"✅ Auto-logged missing-JSON disqualification for {phone}")
    
    # Safety check: if cleaned_reply still contains JSON-like patterns, log warning
    if '{' in cleaned_reply and ('"Qualification Decision"' in cleaned_reply or '"Unique Ticket ID"' in cleaned_reply):
        logger.error(f"ALERT: JSON STILL IN CLEANED MESSAGE!")
        logger.error(f"Cleaned reply: {cleaned_reply[:500]}")
    
    if json_blocks:
        for lead_data in json_blocks:
            # Safety correction: prevent wrong budget-based disqualification when budget is feasible per carat.
            budget_misfire, misfire_reason = is_budget_disqualification_misfire(lead_data)
            if budget_misfire:
                logger.warning(f"🛡️ Correcting budget disqualification misfire for {phone}: {misfire_reason}")
                lead_data["Qualification Decision"] = "Qualified - Manual Review Required"
                lead_data["Manual Review Decision"] = "Yes"
                lead_data["Manual Review Reason"] = f"Auto-corrected budget disqualification. {misfire_reason}"
                lead_data.pop("Disqualification Reason", None)
                lead_data["Disposition Category"] = "manual_review"

            # AUTO-POPULATE customer info that code already knows
            # Phone number - NEVER ask GPT for this
            if "Customer Phone" not in lead_data or not lead_data.get("Customer Phone"):
                lead_data["Customer Phone"] = phone
            
            # Country info
            if "User Phone Country" not in lead_data or not lead_data.get("User Phone Country"):
                lead_data["User Phone Country"] = country_info.get('country', 'Unknown')
            
            # Currency
            if "User Currency" not in lead_data or not lead_data.get("User Currency"):
                lead_data["User Currency"] = country_info.get('currency_code', 'USD')
            
            # Timezone info
            if "User Timezone" not in lead_data:
                lead_data["User Timezone"] = customer_timezone
                hours_status = get_business_hours_status(customer_timezone)
                lead_data["Customer Local Time"] = hours_status.get('customer_local_time', 'Unknown')
                lead_data["Message Sent During Business Hours"] = "Yes" if hours_status.get('is_within_business_hours') else "No"
            
            # Extract and add URLs from conversation
            urls = extract_urls_from_conversation(context)
            if urls:
                lead_data["URLs Shared by Customer"] = urls
                logger.info(f"🔗 Extracted {len(urls)} URL(s) from conversation: {urls}")
            
            # Extract and save images from conversation
            lead_id = lead_data.get("Unique Ticket ID", "UNKNOWN")
            saved_images = extract_and_save_images_from_conversation(context, phone, lead_id)
            if saved_images:
                lead_data["Images Sent by Customer"] = saved_images
                logger.info(f"📸 Saved {len(saved_images)} image(s) from conversation: {saved_images}")
            
            
# ═══════════════════════════════════════════════════════════════════════════
# CRITICAL DISTINCTION - READ CAREFULLY:
# 
# 1. MANUAL REVIEW LEADS (diamonds, custom designs)
#    - Qualification Decision: "Qualified - Custom Design" or similar
#    - Assigned Sales Team: "LQ-REVIEW" (Lead Qualification Team - Manual Review)
#    - These ARE qualified leads that need human review
#    - Logged to: logs/leads.jsonl
#    - Ping cycles: STOPPED
#
# 2. DISQUALIFIED LEADS (not interested, absurd budget, hostile)
#    - Qualification Decision: "Disqualified"
#    - Assigned Sales Team: NONE (no team assignment at all)
#    - These are NOT qualified - rejected/abandoned leads
#    - Logged to: logs/disqualified_leads.jsonl
#    - Ping cycles: CONTINUE (they might re-engage)
#
# DO NOT CONFUSE THESE TWO CATEGORIES!
# ═══════════════════════════════════════════════════════════════════════════

            # Sales Team Classification based on budget
            # Skip for astro sessions AND disqualified leads
            qualification_decision = lead_data.get("Qualification Decision", "")
            
            # 🚫 Do NOT assign team if lead is disqualified
            if "Disqualified" in qualification_decision:
                logger.info(f"🚫 Lead disqualified for {phone} - NO team assignment")
                # Remove any team assignment fields if they were accidentally added by GPT
                lead_data.pop("Assigned Sales Team", None)
                lead_data.pop("Sales Team Name", None)
                lead_data.pop("Team Assignment Reason", None)
                # Skip all team assignment logic for disqualified leads
            elif "Astro Session" not in qualification_decision:
                # Check if it's a diamond lead (special request)
                gemstone_info = lead_data.get("Gemstone and Carat Weight Range Combinations", "")
                is_diamond_lead = False
                if gemstone_info:
                    gemstone_lower = str(gemstone_info).lower()
                    if "diamond" in gemstone_lower and "special request" in gemstone_lower:
                        is_diamond_lead = True
                
                # Special handling for diamond leads
                if is_diamond_lead:
                    lead_data["Assigned Sales Team"] = "LQ-REVIEW"
                    lead_data["Sales Team Name"] = "Lead Qualification Team - Manual Review"
                    lead_data["Team Assignment Reason"] = "Natural Diamond special request - requires manual review and pricing"
                    logger.info(f"💎 Diamond special request detected for {phone} - routing to LQ-REVIEW")
                else:
                    # Normal gemstone leads - classify by budget
                    # Try multiple budget field names (GPT uses different formats)
                    budget_str = (
                        lead_data.get("Budget (INR)", "") or 
                        lead_data.get("Budget", "") or
                        lead_data.get("Budget (INR approx)", "") or
                        lead_data.get("Budget (Customer Currency)", "") or
                        lead_data.get("Budget INR", "") or
                        lead_data.get("Budget in INR", "")
                    )
                    budget_inr = None
                    
                    # First try to get budget from INR approx field (most accurate)
                    inr_approx = lead_data.get("Budget (INR approx)", "")
                    if inr_approx:
                        # Extract numeric value from strings like "₹2,200,000 approx (1 AED ≈ ₹22)"
                        inr_match = re.search(r'₹?[\d,]+(?:\.\d+)?', str(inr_approx).replace(',', ''))
                        if inr_match:
                            try:
                                budget_inr = float(inr_match.group().replace('₹', '').replace(',', ''))
                                logger.info(f"💰 Extracted budget from INR approx: {budget_inr}")
                            except ValueError:
                                pass
                    
                    # If no INR approx, try customer currency and convert
                    if budget_inr is None and budget_str:
                        # Try to extract numeric budget from string
                        budget_match = re.search(r'[\d,]+(?:\.\d+)?', str(budget_str).replace(',', ''))
                        if budget_match:
                            try:
                                budget_inr = float(budget_match.group().replace(',', ''))
                                # If budget is in different currency, convert to INR
                                user_currency = lead_data.get("User Currency", "INR")
                                if user_currency != "INR" and user_currency in INR_TO_CURRENCY:
                                    rate = INR_TO_CURRENCY.get(user_currency, 1)
                                    if rate > 0:
                                        budget_inr = budget_inr / rate
                                        logger.info(f"💰 Converted {budget_str} to INR: {budget_inr}")
                            except ValueError:
                                pass
                    
                    # Classify to sales team
                    team_info = classify_sales_team(budget_inr)
                    lead_data["Assigned Sales Team"] = team_info["team"]
                    lead_data["Sales Team Name"] = team_info["team_name"]
                    lead_data["Team Assignment Reason"] = team_info["reason"]

                    # -------------------------------------------------------
                    # LOW-BUDGET SELF-SERVE (budget < ₹5,000)
                    # Skip expert routing — send customer a filtered product URL
                    # so they can browse, pick, and pay without waiting.
                    # Exception: customers explicitly asking for astro consultation
                    # (don't know which stone, want guidance) should be pushed
                    # toward the paid astro session instead of product links.
                    # -------------------------------------------------------
                    if budget_inr is not None and budget_inr < 5000 and "Qualified" in qualification_decision:
                        # Detect consultation-seeking intent from customer messages.
                        # Only triggers when customer explicitly asked for guidance /
                        # session — NOT when they simply said "for astrological use"
                        # while already knowing their gemstone.
                        _CONSULTATION_KEYWORDS = (
                            "consultation", "astro session", "astro call",
                            "phone session", "phone consultation",
                            "which stone should", "which gemstone should",
                            "suitable stone for me", "suitable gemstone for me",
                            "right stone for me", "right gemstone for me",
                            "i want to know suitable", "suggest me a stone",
                            "suggest me gemstone", "which stone to wear",
                            "which gemstone to wear", "should i wear",
                            "is suitable for me", "google said", "pandit told",
                            "jyotish said", "astrologer told",
                            "as per my birth chart", "horoscope", "kundali", "kundli",
                            "birth chart", "i don't know which", "i dont know which",
                            "you tell me which", "you suggest which",
                        )
                        _customer_text = " ".join(
                            msg.get("content", "").lower()
                            for msg in context
                            if msg.get("role") == "user"
                        )
                        _wants_consultation = any(
                            kw in _customer_text for kw in _CONSULTATION_KEYWORDS
                        )

                        if _wants_consultation:
                            # Customer was asking for astro guidance — push paid
                            # consultation instead of dropping them at a product list.
                            _astro_msg = (
                                "For the right gemstone recommendation based on your horoscope, "
                                "I'd suggest our astro phone consultation session at Rs 2100.\n\n"
                                "You can book it here: "
                                "https://www.gempundit.com/products/astro-phone-consultation\n\n"
                                "Please enter your details and book the session."
                            )
                            cleaned_reply = _astro_msg
                            bot_reply = _astro_msg
                            logger.info(
                                f"🔮 Astro consultation push for low-budget consultation-seeking "
                                f"customer {phone} (₹{budget_inr:,.0f})"
                            )
                        else:
                            # Check if customer confirmed purchase intent for a specific
                            # low-budget product. GPT asks "are you looking to buy this
                            # specific product?" and sets this flag when customer says YES.
                            _has_product_purchase_intent = (
                                str(lead_data.get("Product Purchase Intent", "")).strip().lower()
                                == "yes"
                            )

                            if _has_product_purchase_intent:
                                # Customer said YES to purchasing the specific low-budget product.
                                # GPT already told them to purchase directly from the website —
                                # qualify as LQ-REVIEW for low-budget tracking.
                                lead_data["Assigned Sales Team"] = "LQ-REVIEW"
                                lead_data["Sales Team Name"] = "Low Budget - Product Purchase"
                                lead_data["Team Assignment Reason"] = (
                                    f"Low-budget product purchase intent confirmed (₹{budget_inr:,.0f}) "
                                    f"— customer wants to buy specific product"
                                )
                                logger.info(
                                    f"🛍️ Product purchase intent (YES) for {phone} "
                                    f"(₹{budget_inr:,.0f}) — LQ-REVIEW, directed to purchase directly"
                                )
                                # Do NOT override cleaned_reply — GPT already gave the
                                # "expert will connect shortly" message to the customer.
                            else:
                                # No product purchase intent confirmed (category page, or
                                # customer said NO to the specific product) — build a
                                # filtered category listing URL and phrase it via GPT.
                                _filter_url = _get_low_budget_filter_url(
                                    lead_data, context, budget_inr
                                )
                                if _filter_url:
                                    _gemstone = (
                                        lead_data.get("Gemstone", "")
                                        or lead_data.get(
                                            "Gemstone and Carat Weight Range Combinations", ""
                                        )
                                    )
                                    if _gemstone and "," in _gemstone:
                                        _gemstone = _gemstone.split(",")[0].strip()
                                    _lb_reply = _fetch_gpt_listing_message(
                                        _filter_url, _gemstone
                                    )
                                    cleaned_reply = _lb_reply
                                    bot_reply = _lb_reply  # keep GPT history consistent
                                    logger.info(
                                        f"🛒 GPT-phrased listing URL sent to {phone} "
                                        f"(₹{budget_inr:,.0f})"
                                    )
            else:
                # For astro sessions, ensure fields exist (they should be in GPT's JSON already)
                if "Assigned Sales Team" not in lead_data:
                    lead_data["Assigned Sales Team"] = "ASTRO"
                    lead_data["Sales Team Name"] = "Astrologer"
                    lead_data["Team Assignment Reason"] = "Customer requested for an Astro Session"
            
            # Add disposition category if present
            if "Disqualification Reason" in lead_data:
                disposition = lead_data.get("Disqualification Reason", "")
                lead_data["Disposition Category"] = get_lead_disposition_category(disposition)
            
            # Flag competitor interest if detected
            if competitor_data:
                lead_data["Competitor Interest"] = competitor_data.get("competitor_name", "Unknown")
                lead_data["Competitor Product"] = competitor_data.get("name", "")
            
            # Update dashboard name with customer-provided name from qualification
            _cust_name = lead_data.get("Customer Name", "") or lead_data.get("Possible Customer Name", "")
            if _cust_name:
                set_customer_name(phone, _cust_name)

            # Log to appropriate file based on qualification status
            if "Disqualified" in qualification_decision:
                # Log to disqualified_leads.jsonl
                log_disqualified_lead(phone, lead_data)
                logger.info(f"❌ Lead DISQUALIFIED for {phone} - Reason: {lead_data.get('Disqualification Reason', 'Not specified')}")
                # Add to qualified_leads to stop further processing
                qualified_leads.add(phone)
                # Cancel all pings - no follow-ups for disqualified leads
                cancel_ping_cycle(phone)
            else:
                # Log to leads.jsonl (qualified leads only)
                log_lead(phone, lead_data)
                qualified_leads.add(phone)
                logger.info(f"✅ Lead QUALIFIED for {phone} - Team: {lead_data.get('Assigned Sales Team', 'Unknown')} - stopping all pings")
                cancel_ping_cycle(phone)
    
    # Prepare user message - include image if available
    msg_timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    user_message = {"role": "user", "content": text, "timestamp": msg_timestamp}
    if phone in pending_images:
        user_message["image_base64"] = pending_images[phone]
        logger.info(f"📸 Added image to history for {phone}")
        # Clear the pending image after adding to history
        del pending_images[phone]

    context.append(user_message)
    context.append({"role": "assistant", "content": bot_reply, "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()})
    # Save history in background — don't block the response
    threading.Thread(target=save_history, args=(phone, list(context)), daemon=True).start()
    
    # EMERGENCY SAFETY CHECK: Remove any remaining JSON-like content before sending to customer
    # This is a last-resort failsafe
    if '{' in cleaned_reply and '"' in cleaned_reply:
        # Try one more time to extract and remove JSON
        final_json_blocks, final_cleaned = extract_json_blocks(cleaned_reply)
        if final_json_blocks:
            logger.warning(f"EMERGENCY: Removed {len(final_json_blocks)} JSON block(s) that made it to final message")
            cleaned_reply = final_cleaned
    
    # Final validation: if message still looks like JSON, send error message instead
    if cleaned_reply.strip().startswith('{') and cleaned_reply.strip().endswith('}'):
        logger.error(f"Prevented JSON from being sent to customer!")
        logger.error(f"Original message: {cleaned_reply[:200]}")
        cleaned_reply = "Thank you Our team will contact you shortly."
    
    # === ADDITIONAL CONVERSATION SAFETY FILTERS ===
    reply_lower = cleaned_reply.lower()
    
    # 1. Block asking for phone number (system already has it)
    phone_patterns = ["phone number", "contact number", "mobile number", "what's your number", 
                      "share your number", "your phone", "can i get your number", "whatsapp number"]
    if any(p in reply_lower for p in phone_patterns):
        logger.warning(f"BLOCKED: GPT asked for phone number - removing from response")
        cleaned_reply = re.sub(r'(?i)(please |could you |can you )?(share|provide|give|tell).*?(phone|contact|mobile|whatsapp).*?number[.?]?', '', cleaned_reply).strip()
        if not cleaned_reply.strip():
            cleaned_reply = "Thank you! How can I help you further?"
    
    # 2. Block repeated purpose questions if purpose was already given
    purpose_given = False
    for msg in context:
        if msg.get("role") == "user":
            content = str(msg.get("content", "")).lower()
            if any(p in content for p in ["astrological", "astro purpose", "astro use", "jyotish", "jewelry", "jewellery"]):
                purpose_given = True
                break
    
    if purpose_given and ("astrological" in reply_lower and "jewelry" in reply_lower and "?" in cleaned_reply):
        logger.warning(f"BLOCKED: GPT asked about purpose again when already answered")
        cleaned_reply = re.sub(r'(?i)is this for astrological purposes or jewelry\??', '', cleaned_reply).strip()
        if not cleaned_reply.strip():
            cleaned_reply = "How can I help you further?"
    
    # ============================================================================
    # CONVERSATION STATE TRACKING (for follow-ups and abandoned cart)
    # ============================================================================
    try:
        stage, gemstone = detect_conversation_stage(text, context)
        if stage and gemstone:
            track_conversation_state(phone, stage, {"gemstone": gemstone})
            logger.info(f"📊 Tracked: {phone} at stage '{stage}' for {gemstone}")
    except Exception as e:
        logger.error(f"Error tracking conversation state: {e}")
    
    send_whatsapp_text(phone, cleaned_reply)

    # Only schedule pings if no qualification JSON was generated this turn
    # If json_blocks exist, lead was qualified/disqualified - no pings needed
    if not json_blocks:
        schedule_followup_pings(phone)
    else:
        logger.info(f"🚫 Skipping ping scheduling for {phone} - qualification JSON was generated")

def load_muted_chats_from_supabase():
    """Load muted chats from Supabase on startup and seed flag files."""
    if not supabase:
        return
    try:
        result = supabase.table("muted_chats").select("*").execute()
        for row in (result.data or []):
            phone = row.get("phone", "")
            if phone:
                muted_at = row.get("muted_at", "")
                reason = row.get("reason", "Manual takeover")
                muted_chats[phone] = {"muted_at": muted_at, "reason": reason}
                # Seed the flag file so all workers start with correct state
                _write_mute_flag(phone, muted_at, reason)
        if muted_chats:
            logger.info(f"🔇 Loaded {len(muted_chats)} muted chat(s) from Supabase")
    except Exception as e:
        logger.error(f"Error loading muted chats from Supabase: {e}")


# Load muted chats at module level so it runs under WSGI servers (gunicorn, etc.)
# and not just when running directly with `python app5.py`
load_muted_chats_from_supabase()


