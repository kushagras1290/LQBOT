import re

_GEMSTONE_SLUG_MAP = {
    # ── Primary names ──────────────────────────────────────────────
    "ALEXANDRITE": "alexandrite",
    "AMBER": "amber",
    "AMETRINE": "ametrine",
    "AMMOLITE": "ammolite",
    "AMETHYST": "amethyst",
    "ANGEL SKIN CORAL": "pink-coral",
    "APATITE": "apatite",
    "GREEN APATITE": "apatite",
    "AQUAMARINE": "aquamarine",
    "AVENTURINE": "aventurine",
    "AZURITE": "azurite",
    "BERYL": "beryl",
    "BLOODSTONE": "bloodstone",
    "BLUE SAPPHIRE": "blue-sapphire",
    "BLUE TOPAZ": "blue-topaz",
    "BLUE ZIRCON": "zircon",
    "BROWN SAPPHIRE": "brown-sapphire",
    "CARNELIAN": "carnelian",
    "RED CARNELIAN": "carnelian",
    "CATS EYE": "cats-eye",
    "CAT'S EYE": "cats-eye",
    "CHRYSOBERYL CATS EYE": "cats-eye",
    "CHRYSOBERYL": "cats-eye",
    "CHRYSOCOLLA": "chrysocolla",
    "CHRYSOPRASE": "chrysoprase",
    "CITRINE": "citrine",
    "CORAL": "red-coral",
    "DANBURITE": "danburite",
    "EMERALD": "emerald",
    "EMERALD (PANNA)": "emerald",
    "FLUORITE": "fluorite",
    "GARNET": "red-garnet",
    "RED GARNET": "red-garnet",
    "RHODOLITE": "rhodolite",
    "RHODOLITE GARNET": "rhodolite",
    "SPESSARTITE GARNET": "spessartite",
    "MANDARIN GARNET": "spessartite",
    "TSAVORITE GARNET": "tsavorite",
    "DEMANTOID": "garnet",
    "DEMANTOID GARNET": "garnet",
    "STAR GARNET": "red-garnet",
    "ALMANDITE": "red-garnet",
    "ALMANDINE": "red-garnet",
    "PYROPE": "red-garnet",
    "PYROPE GARNET": "red-garnet",
    "GOLDEN TOPAZ": "golden-topaz",
    "IMPERIAL TOPAZ": "imperial-topaz",
    "GOSHENITE": "goshenite",
    "GRANDIDIERITE": "grandidierite",
    "GREEN AMETHYST": "green-amethyst",
    "GREEN SAPPHIRE": "green-sapphire",
    "HELIODOR": "heliodor",
    "YELLOW BERYL": "yellow-beryl",
    "HESSONITE": "hessonite",
    "IOLITE": "iolite",
    "JADE NEPHRITE": "jade",
    "JADEITE": "jadeite",
    "KORNERUPINE": "kornerupine",
    "KUNZITE": "kunzite",
    "KYANITE": "kyanite",
    "LABRADORITE": "labradorite",
    "LAPIS LAZULI": "lapis-lazuli",
    "LAPIS": "lapis-lazuli",
    "LARIMAR": "larimar",
    "LAVENDER QUARTZ": "lavender-quartz",
    "LEMON QUARTZ": "lemon-quartz",
    "MALACHITE": "malachite",
    "MOLDAVITE": "moldavite",
    "MOONSTONE": "moonstone",
    "GREY MOONSTONE": "moonstone",
    "RAINBOW MOONSTONE": "moonstone",
    "PEACH MOONSTONE": "moonstone",
    "ORANGE MOONSTONE": "moonstone",
    "STAR MOONSTONE": "moonstone",
    "MORGANITE": "morganite",
    "OBSIDIAN": "obsidian",
    "ONYX": "onyx",
    "BLACK ONYX": "onyx",
    "OPAL": "opal",
    "OPAL WITH FIRE": "opal",
    "FIRE OPAL": "opal",
    "BLACK OPAL": "opal",
    "BOULDER OPAL": "opal",
    "GREEN OPAL": "opal",
    "PINK OPAL": "opal",
    "DENDRITE OPAL": "opal",
    "DOUBLET OPAL": "opal",
    "ORANGE SAPPHIRE": "orange-sapphire",
    "PADPARADSCHA SAPPHIRE": "padparadscha-sapphire",
    "PADPARADSCHA": "padparadscha-sapphire",
    "PEARL": "pearl",
    "PERIDOT": "peridot",
    "PINK CORAL": "pink-coral",
    "PINK SAPPHIRE": "pink-sapphire",
    "PINK TOPAZ": "pink-topaz",
    "PREHNITE": "prehnite",
    "PURPLE SAPPHIRE": "purple-sapphire",
    "RED CORAL": "red-coral",
    "ROSE QUARTZ": "rose-quartz",
    "RUBELLITE": "rubellite",
    "RUBY": "ruby",
    "RUBY (MANIK)": "ruby",
    "SMOKY QUARTZ": "smoky-quartz",
    "SPESSARTITE": "spessartite",
    "SPHENE": "sphene",
    "TITANITE": "sphene",
    "SPINEL": "spinel",
    "STAR RUBY": "star-ruby",
    "STAR SAPPHIRE": "star-sapphire",
    "BLACK STAR SAPPHIRE": "star-sapphire",
    "STAR BLUE SAPPHIRE": "star-sapphire",
    "SUNSTONE": "sunstone",
    "TANZANITE": "tanzanite",
    "TEAL SAPPHIRE": "teal-sapphire",
    "TIGER EYE": "tiger-eye",
    "TIGERS EYE": "tiger-eye",
    "TIGER'S EYE": "tiger-eye",
    "TOURMALINE": "tourmaline",
    "GREEN TOURMALINE": "green-tourmaline",
    "VERDALITE": "green-tourmaline",
    "VERDELITE": "green-tourmaline",
    "BLUE TOURMALINE": "tourmaline",
    "INDICOLITE": "tourmaline",
    "INDIGOLITE": "tourmaline",
    "PINK TOURMALINE": "tourmaline",
    "WATERMELON TOURMALINE": "tourmaline",
    "CHROME TOURMALINE": "tourmaline",
    "PARAIBA TOURMALINE": "tourmaline",
    "PARAIBA": "tourmaline",
    "TSAVORITE": "tsavorite",
    "TURQUOISE": "turquoise",
    "WHITE CORAL": "white-coral",
    "WHITE SAPPHIRE": "white-sapphire",
    "WHITE TOPAZ": "white-topaz",
    "YELLOW SAPPHIRE": "yellow-sapphire",
    "YELLOW TOPAZ": "yellow-topaz",
    "ZIRCON": "zircon",
    # ── Hindi / Sanskrit aliases ────────────────────────────────────
    "NEELAM": "blue-sapphire",
    "PUKHRAJ": "yellow-sapphire",
    "MANIK": "ruby",
    "PANNA": "emerald",
    "MOONGA": "red-coral",
    "LEHSUNIA": "cats-eye",
    "GOMED": "hessonite",
    "MOTI": "pearl",
    "FIROZA": "turquoise",
    "JAMUNIA": "amethyst",
    "VAIDURYA": "cats-eye",
    "PRAVAL": "red-coral",
    "LAJWARD": "lapis-lazuli",
    "SHYAM MANI": "blue-sapphire",
    "PUKRAJ": "yellow-sapphire",       # common misspelling
    "NILAM": "blue-sapphire",          # alternate spelling
    "NEELAMANI": "blue-sapphire",
    "PAANNA": "emerald",               # alternate spelling
}


def get_gemstone_url_slug(name: str) -> str:
    """Convert a gemstone name to its Gempundit URL slug.

    Handles:
    - Exact matches: "Blue Sapphire" → blue-sapphire
    - Parenthetical qualifiers: "Ruby (Pigeon Blood)" → ruby
    - Comma-separated extras: "Emerald, Unheated" → emerald
    - Hindi names: "Neelam" → blue-sapphire
    """
    if not name:
        return ""

    raw_upper = name.strip().upper()

    # 1. Try exact match first (handles pre-mapped names with parens e.g. "RUBY (MANIK)")
    if raw_upper in _GEMSTONE_SLUG_MAP:
        return _GEMSTONE_SLUG_MAP[raw_upper]

    # 2. Strip parenthetical qualifiers: "Ruby (Pigeon Blood)" → "Ruby"
    clean = re.sub(r'\s*\([^)]*\)', '', name.strip()).strip()
    # Also strip comma-separated suffix: "Emerald, Unheated" → "Emerald"
    clean = clean.split(',')[0].strip()

    clean_upper = clean.upper()
    if clean_upper in _GEMSTONE_SLUG_MAP:
        return _GEMSTONE_SLUG_MAP[clean_upper]

    # 3. Fallback: lowercase + hyphens
    return clean.lower().replace(" ", "-")


def parse_carat_range_for_url(carat_str: str) -> tuple:
    """
    Parse carat string (e.g. '5', '5-6', '5 to 6 carats', '3 ratti') into (min, max).
    Returns (None, None) if unparseable.
    """
    if not carat_str:
        return None, None
    s = str(carat_str).strip()
    # Range in ratti: "3 to 4 ratti" or "3-4 ratti"
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)\s*ratti', s, re.I)
    if m:
        lo, hi = float(m.group(1)) * 0.91, float(m.group(2)) * 0.91
        return round(lo, 2), round(hi, 2)
    # Single ratti
    m = re.search(r'(\d+(?:\.\d+)?)\s*ratti', s, re.I)
    if m:
        v = float(m.group(1)) * 0.91
        return round(max(0.1, v - 0.45), 2), round(v + 0.45, 2)
    # Range in carats: "5-6" or "5 to 6"
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)', s)
    if m:
        return float(m.group(1)), float(m.group(2))
    # Single carat value
    m = re.search(r'(\d+(?:\.\d+)?)', s)
    if m:
        v = float(m.group(1))
        return round(max(0.1, v - 0.5), 2), round(v + 0.5, 2)
    return None, None


def _slug(value: str) -> str:
    """Normalise a filter value to a URL-safe slug (lowercase, hyphens)."""
    return re.sub(r'[^a-z0-9]+', '-', value.strip().lower()).strip('-')


# --- Origin keyword → URL slug ---
_ORIGIN_KEYWORDS = {
    "sri lanka": "sri-lanka", "ceylon": "sri-lanka",
    "burma": "burma", "myanmar": "burma",
    "thailand": "thailand", "thai": "thailand",
    "brazil": "brazil", "brazilian": "brazil",
    "madagascar": "madagascar",
    "kashmir": "kashmir",
    "zambia": "zambia", "zambian": "zambia",
    "colombia": "colombia", "colombian": "colombia",
    "mozambique": "mozambique",
    "tanzania": "tanzania",
    "russia": "russia", "russian": "russia",
    "india": "india", "indian": "india",
    "afghanistan": "afghanistan", "afghan": "afghanistan",
    "nigeria": "nigeria",
    "malawi": "malawi",
    "kenya": "kenya",
    "ethiopia": "ethiopia",
    "cambodia": "cambodia",
    "vietnam": "vietnam",
    "australia": "australia", "australian": "australia",
}

# --- Treatment keyword → URL slug ---
_TREATMENT_KEYWORDS = {
    "unheated": "unheated", "untreated": "unheated",
    "no treatment": "unheated", "no heat": "unheated",
    "heated": "heated", "heat treated": "heated",
    "beryllium": "beryllium-treated",
    "fracture filled": "fracture-filled",
    "oiled": "oiled", "oil treated": "oiled",
    "irradiated": "irradiated",
    "glass filled": "glass-filled",
}

# --- Shape keyword → URL slug ---
_SHAPE_KEYWORDS = {
    "oval": "oval", "round": "round", "cushion": "cushion",
    "emerald cut": "emerald-cut", "rectangular": "rectangle",
    "rectangle": "rectangle", "square": "square",
    "pear": "pear", "marquise": "marquise",
    "heart": "heart", "trillion": "trillion",
    "octagon": "octagon", "hexagon": "hexagon",
    "asscher": "asscher", "radiant": "radiant",
    "princess": "princess", "briolette": "briolette",
}

# --- Cutting style keyword → URL slug ---
_CUTTING_STYLE_KEYWORDS = {
    "faceted": "faceted", "facet": "faceted",
    "cabochon": "cabochon", "cab": "cabochon",
    "beads": "beads", "bead": "beads",
    "carved": "carved",
}

# --- Certification keyword → URL slug ---
_CERTIFICATION_KEYWORDS = {
    "gia": "gia", "grs": "grs", "gubelin": "gubelin",
    "igi": "igi", "agl": "agl", "gem": "gem",
    "ggtl": "ggtl", "gfco": "gfco",
    "ssef": "ssef", "lotus": "lotus",
}

# --- Colour keyword → URL slug (pick first match from text) ---
_COLOUR_KEYWORDS = {
    "blue": "blue", "yellow": "yellow", "pink": "pink",
    "red": "red", "green": "green", "purple": "purple",
    "orange": "orange", "white": "white", "black": "black",
    "brown": "brown", "grey": "grey", "gray": "grey",
    "violet": "violet", "lavender": "lavender",
    "teal": "teal", "bi-color": "bi-color", "bicolor": "bi-color",
    "color change": "color-change", "colour change": "color-change",
    "colorless": "colorless", "colourless": "colorless",
}

# --- Classification keyword → URL slug ---
_CLASSIFICATION_KEYWORDS = {
    "natural": "natural", "lab grown": "lab-grown",
    "lab-grown": "lab-grown", "synthetic": "lab-grown",
    "lab created": "lab-grown", "lab-created": "lab-grown",
}

# --- Product type keyword → URL slug ---
_PRODUCT_TYPE_KEYWORDS = {
    "loose": "loose-gemstones", "loose gemstone": "loose-gemstones",
    "jewelry": "gemstone-jewelry", "jewellery": "gemstone-jewelry",
    "ring": "gemstone-jewelry", "pendant": "gemstone-jewelry",
    "bracelet": "gemstone-jewelry", "necklace": "gemstone-jewelry",
    "earring": "gemstone-jewelry",
}
