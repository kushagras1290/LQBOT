# --- Competitor Domains ---
COMPETITOR_DOMAINS = [
    # --- Indian Jewelry Chains ---
    "bluestone.com", "caratlane.com", "tanishq.co.in", "candere.com", "melorra.com",
    "pngjewellers.com", "kalyan.com", "malabarold.com", "joyalukkas.com", "senco.in",
    "pcjeweller.com", "tribhovandasbhimji.com", "kirtilals.com", "bhima.in",
    "orojewels.com", "voylla.com", "shaya.in", "manubhai.in", "jewelmaze.com",
    "ahujasons.com", "anishkajewels.com", "quirksmith.com", "mohanjewellery.com",

    # --- Indian Gemstone & Astrology Specialists ---
    "myratna.com", "khannagems.com", "gemstoneuniverse.com", "9gem.com",
    "navratan.com", "pramogh.com", "gemmines.in", "gemsroot.com",
    "rashiratanbhagya.com", "shubhgems.com", "brahmagems.com", "gemsmantra.com",
    "dhanshreegems.com", "rashiratanjaipur.net", "thevediccrystals.com",
    "gemselections.com", "gemselections.in", "shraddhashreegems.com",
    "clara.in", "gemastro.com", "gemsofjaipur.com", "jaipurgemstone.com",
    "rudraksha-ratna.com", "astrosage.com", "astrokapoor.com", "gemlab.co.in",
    "vedicgemstones.com", "planetarygemstones.com", "buygemstones.in",
    "kundliguru.com", "vedicrishi.in", "astrotalk.com", "astroved.com",

    # --- Educational / Certification / Reference ---
    "gemsociety.org", "gia.edu",

    # --- International Jewelry & Luxury ---
    "tiffany.com", "cartier.com", "bulgari.com", "chopard.com", "graff.com",
    "harrywinston.com", "van-cleefarpels.com", "brilliant.earth",
    "jamesallen.com", "ritani.com", "angara.com", "leibish.com",

    # --- International Gemstone Specialists ---
    "gemrockauctions.com", "thenaturalsapphirecompany.com", "pala-intl.com",
    "ajsgem.com", "multicolour.com", "finewatergems.com", "opalauctions.com",
    "wildfishgems.com", "aajgems.com",

    # --- Marketplaces & Aggregators ---
    "amazon.in", "amazon.com", "flipkart.com", "etsy.com", "ebay.com",
    "indiamart.com", "tradeindia.com", "alibaba.com", "dhgate.com",
    "1stdibs.com", "chairish.com", "astrotalk.store"
]



# --- Sales Team Classification based on Budget ---
SALES_TEAM_CLASSIFICATION = {
    "SP-P": {
        "name": "Standard Premium - Priority",
        "budget_ranges": ["5000-10000", "15000-20000", "20000-30000", "30000-40000", "Flexible"],
        "min_budget": 5000,
        "max_budget": 40000,
        "description": "Entry to mid-level gemstones"
    },
    "SP-H": {
        "name": "Standard Premium - High",
        "budget_ranges": ["5000-10000", "10000-15000"],
        "min_budget": 5000,
        "max_budget": 15000,
        "description": "Entry-level to quality stones at accessible price points"
    },
    "MP-H": {
        "name": "Mid Premium - High",
        "budget_ranges": ["40000-50000", "50000-75000", "75000-100000", "100000-150000", "Flexible"],
        "min_budget": 40000,
        "max_budget": 150000,
        "description": "Mid-to-high value gemstones"
    },
    "PSP": {
        "name": "Premium Sapphire Premium",
        "budget_ranges": ["150000-200000", "200000-300000", "300000-500000", "500000+"],
        "min_budget": 150000,
        "max_budget": float('inf'),
        "description": "Premium quality stones, rare origins, high-value consultations"
    }
}

# --- Lead Disposition Categories ---
LEAD_DISPOSITIONS = {
    "bot_handled": [
        "Price Evaluation", "Gemstone Recommendation", "Looking for something else",
        "Lack of Trust in ecommerce", "Lack of trust in online Payment", "Language Issue",
        "Looking for job", "Looking for raw stone", "Low budget", "Free Astro",
        "Order Status Enquiry", "Product not Available", "Product Out of Stock",
        "Reseller", "Too Expensive", "Transfer chat", "Urgent Request", "Want Discount",
        "Want to see person", "Want to visit Office", "Window shopping",
        "Could not follow up on time"
    ],
    "manual_review": [
        "Astrologer denied", "COD Pin code not Available", "Delay Request Untenable",
        "Duplicate Ticket", "Existing Customer", "Maybe later", "No response",
        "Option not Arranged", "Option not Arranged From Backoffice",
        "Payment method not convenience", "Product Details not Available",
        "Refusing Advance", "Technical problem in online payment", "Unable to contact",
        "Vender information delay"
    ],
    "disqualified": [
        "Bad Data", "Bought Elsewhere", "Created by Mistake", "Created for Testing",
        "Duplicate Lead", "Fake Customer", "Family Denied", "Future Prospects",
        "None", "No reason Given", "not Interested", "Spam", "Want to free",
        "Wants to sell to us"
    ],
    "transfer": ["ongoing ticket with someone else", "Support chat"]
}

# --- Supported Languages (Full Multi-Language Support) ---
SUPPORTED_LANGUAGES = {
    "en": "English", "hi": "Hindi", "es": "Spanish", "fr": "French", "de": "German",
    "it": "Italian", "pt": "Portuguese", "ru": "Russian", "ar": "Arabic", "zh": "Chinese",
    "ja": "Japanese", "ko": "Korean", "th": "Thai", "vi": "Vietnamese", "id": "Indonesian",
    "ms": "Malay", "tl": "Filipino", "bn": "Bengali", "ta": "Tamil", "te": "Telugu",
    "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi",
    "ur": "Urdu", "ne": "Nepali", "si": "Sinhala", "tr": "Turkish", "pl": "Polish",
    "nl": "Dutch", "sv": "Swedish", "da": "Danish", "no": "Norwegian", "fi": "Finnish",
    "cs": "Czech", "hu": "Hungarian", "ro": "Romanian", "el": "Greek", "he": "Hebrew",
    "uk": "Ukrainian", "sw": "Swahili", "my": "Burmese", "km": "Khmer"
}

# --- Carved Stone Configuration ---
CARVED_STONE_CONFIG = {
    "available": {
        "ganesha": {
            "gemstone": "Red Coral (Moonga)",
            "description": "Lord Ganesha carved in natural Red Coral",
            "note": "GemPundit specializes exclusively in Ganesha carvings on Red Coral."
        }
    },
    "not_available": [
        "Blue Sapphire carving", "Ruby carving", "Emerald carving", "Yellow Sapphire carving",
        "Pearl carving", "Cat's Eye carving", "Hessonite carving", "Diamond carving",
        "Other deity carvings", "Animal carvings", "Custom carvings"
    ],
    "alternative_message": "We only offer Ganesha carvings in Red Coral. For other gemstones or carvings, we can provide you with a loose certified gemstone, and you can get it carved from a local craftsman of your choice."
}
