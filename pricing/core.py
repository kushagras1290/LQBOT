from extensions import *
from data.countries import COUNTRY_CURRENCY_MAP

# --- Product Pricing Database ---
PRODUCT_PRICES = {
    "ALEXANDRITE": {
        "min_price_per_carat": 80000,
        "max_price_per_carat": "500000+",
        "notes": "Ultra-premium. 94.8% of catalogue is unpriced (1L+). IQR: 1.8L-5L/ct."
    },
    "ALEXANDRITE CATS EYE": {
        "min_price_per_carat": 20000,
        "max_price_per_carat": "500000+"
    },

    "AMETHYST": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Good quality range: 800-1700+ per carat. Sri Lankan origin NOT available. Available origins: Brazilian, African (Zambia) ONLY"
    },

    "AUSTRALIAN OPAL": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "100000+",
        "notes": "High-end play-of-color higher"
    },

    "BLUE SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Kashmir/Burmese origins command premium"
    },
    "BLUE SAPPHIRE (NEELAM)": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Kashmir/Burmese origins command premium"
    },
    "PITMABARI NEELAM": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Same as Blue Sapphire"
    },
    "KASHMIR BLUE SAPPHIRE": {
        "min_price_per_carat": 500000,
        "max_price_per_carat": "1000000+"
    },
    "CORN FLOWER BLUE SAPPHIRE": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+"
    },
    "CEYLON BLUE SAPPHIRE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Ceylon origin, premium quality. Starting range: 5,000-7,000 per carat"
    },

    "COLOMBIAN EMERALD": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Converted from USD 13,919/ct"
    },
    "ZAMBIAN EMERALD": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "EMERALD": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Panjshir Emerald commands higher price"
    },
    "EMERALD (PANNA)": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Panjshir Emerald commands higher price"
    },

    "CULTURED PEARLS": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "7000+",
        "notes": "South Sea / Tahitian / Basra origins higher"
    },
    "BASRA": {
        "min_price_per_carat": 17500,
        "max_price_per_carat": "80000+"
    },

    "OPAL": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "5000+"
    },
    "OPAL WITH FIRE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "5000+"
    },
    "BLACK OPAL": {
        "min_price_per_carat": 1600,
        "max_price_per_carat": "5000+"
    },
    "BLUE OPAL": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "5000+"
    },
    "BOULDER OPAL": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "10000+"
    },
    "BROWN OPAL": {
        "min_price_per_carat": 900,
        "max_price_per_carat": "5000+"
    },
    "DOUBLET OPAL": {
        "min_price_per_carat": 3500,
        "max_price_per_carat": "7000+"
    },
    "JELLY PINK OPAL": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "2000+"
    },
    "OPAL MATRIX": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "10000+"
    },
    "PINK OPAL": {
        "min_price_per_carat": 250,
        "max_price_per_carat": "2000+"
    },
    "PLAIN OPAL": {
        "min_price_per_carat": 350,
        "max_price_per_carat": "1000+"
    },
    "WHITE OPAL": {
        "min_price_per_carat": 350,
        "max_price_per_carat": "1000+"
    },
    "YELLOW OPAL": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "10000+"
    },
    "ORANGE OPAL": {
        "min_price_per_carat": 3500,
        "max_price_per_carat": "7000+"
    },

    "PERIDOT": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "5000+"
    },

    "RED CORAL": {
        "min_price_per_carat": 600,
        "max_price_per_carat": "15000+"
    },
    "RED CORAL (MOONGA)": {
        "min_price_per_carat": 600,
        "max_price_per_carat": "15000+"
    },

    "RUBY": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "RUBY (MANIK)": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "PIGEON BLOOD RUBY": {
        "min_price_per_carat": 200000,
        "max_price_per_carat": "500000+"
    },
    "BURMESE RUBY": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "100000+"
    },

    "SPESSARTITE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "10000+"
    },

    "TANZANITE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+"
    },

    "YELLOW SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "YELLOW SAPPHIRE (PUKHRAJ)": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "PUKHRAJ": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "CEYLON YELLOW SAPPHIRE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Ceylon origin, premium quality. Starting range: 5,000-7,000 per carat"
    },

    "WHITE SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "CEYLON WHITE SAPPHIRE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Ceylon origin, premium quality. Starting range: 5,000-7,000 per carat"
    },
    "WHITE ZIRCON": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "5200+"
    },

    "QUARTZ CATS EYE": {
        "min_price_per_carat": 250,
        "max_price_per_carat": "1000+"
    },
    "CHRYSOBERYL CATS EYE": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "100000+"
    },

    "GOMED": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "4000+"
    },

    "PINK SAPPHIRE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+"
    },

    "PADPARADSCHA SAPPHIRE": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+"
    },

    "PARAIBA TOURMALINE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Yellow: 6,000-12,000/ct. Green: 5,000-50000+/ct. Blue: 10000-500000+/ct. Intense: 42,000-50,000+/ct. Pastel: 5,00,000-10,00,000+/ct."
    },
    "YELLOW PARAIBA TOURMALINE": {
        "min_price_per_carat": 6000,
        "max_price_per_carat": "100000+"
    },
    "GREEN PARAIBA TOURMALINE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "BLUE PARAIBA TOURMALINE": {
        "min_price_per_carat": 8500,
        "max_price_per_carat": "500000+"
    },
    "PARAIBA TOURMALINE INTENSE": {
        "min_price_per_carat": 40000,
        "max_price_per_carat": "500000+"
    },
    "PASTEL PARAIBA TOURMALINE": {
        "min_price_per_carat": 500000,
        "max_price_per_carat": "500000+",
        "notes": "Pastel Blue = 5,00,000+. Pastel Green seen at 9,67,143/ct."
    },

    "CITRINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Madeira Citrine (deep orange) commands higher end. Good quality: 1,000-2,000/ct."
    },
    "IOLITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+",
        "notes": "Good quality: 3,000-6,000/ct. Premium: 6,000-7,000+/ct."
    },
    "GARNET": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "200000+"
    },
    "RED GARNET": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "3500+"
    },
    "RED GARNET (ALMANDINE)": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "3500+"
    },
    "PYROPE GARNET": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "4500+"
    },
    "PYROPE-ALMANDINE": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "4500+"
    },
    "PURPLE GARNET": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "8000+"
    },
    "PURPLE GARNET (GROSSULAR)": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "350+"
    },
    "PURPLE GARNET (MOZAMBIQUE)": {
        "min_price_per_carat": 7000,
        "max_price_per_carat": "8000+"
    },
    "YELLOW GARNET": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "800+"
    },
    "YELLOW GARNET (GROSSULAR)": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "800+"
    },
    "STAR GARNET": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "550+"
    },
    "BROWN GARNET": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "350+"
    },
    "BROWN GARNET (GROSSULAR)": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "350+"
    },
    "COLOR CHANGE GARNET": {
        "min_price_per_carat": 6000,
        "max_price_per_carat": "22500+"
    },
    "GREEN GARNET": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "18500+"
    },
    "GREEN GARNET (ANDRADITE)": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "18500+"
    },
    "MALAYA GARNET": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "15500+"
    },
    "DEMANTOID GARNET": {
        "min_price_per_carat": 150000,
        "max_price_per_carat": "200000+"
    },
    "PYRALSPITE GARNET": {
        "min_price_per_carat": 4000,
        "max_price_per_carat": "7000+"
    },
    "GREEN SPESSARTITE": {
        "min_price_per_carat": 12000,
        "max_price_per_carat": "100000+"
    },
    "BLUE TOPAZ": {
        "min_price_per_carat": 550,
        "max_price_per_carat": "2000+"
    },
    "SWISS BLUE TOPAZ": {
        "min_price_per_carat": 550,
        "max_price_per_carat": "2000+"
    },
    "SKY BLUE TOPAZ": {
        "min_price_per_carat": 550,
        "max_price_per_carat": "2000+"
    },
    "LONDON BLUE TOPAZ": {
        "min_price_per_carat": 550,
        "max_price_per_carat": "2000+"
    },
    "BLUE SPINEL": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "AVENTURINE": {
        "min_price_per_carat": 250,
        "max_price_per_carat": "700+"
    },
    "AQUAMARINE": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "7000+",
        "notes": "Hindi name: Beruj. Good quality: 3,000-6,000/ct. Premium: 6,000+/ct. Substitute: Blue Topaz"
    },
    "AQUAMARINE (BERUJ)": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "7000+",
        "notes": "Hindi name: Beruj. Good quality: 3,000-6,000/ct. Premium: 6,000+/ct. Substitute: Blue Topaz"
    },
    "GREEN AQUAMARINE": {
        "min_price_per_carat": 800,
        "max_price_per_carat": "4000+",
        "notes": "Green variety of Aquamarine. Good quality: 2,000-4,500/ct. Premium: 4,500+/ct."
    },

    # Additional common gemstones
    "MALACHITE": {
        "min_price_per_carat": 150,
        "max_price_per_carat": "700+"
    },
    "TURQUOISE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Hindi name: Feroza. Good quality: 1,000-2,000/ct. Iranian Turquoise (Iranian Feroza): mostly plain blue colour. Tibetan Turquoise: commonly has a natural web structure all over it."
    },
    "TURQUOISE (FIROZA)": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Hindi name: Feroza. Good quality: 1,000-2,000/ct. Iranian Feroza: mostly plain blue colour. Tibetan Turquoise: commonly has a natural web structure all over it."
    },
    "FIROZA": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Hindi name: Feroza. Good quality: 1,000-2,000/ct. Iranian Feroza: mostly plain blue. Tibetan Turquoise: natural web structure."
    },
    "IRANIAN TURQUOISE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Also called Iranian Feroza. Mostly plain blue colour. Good quality: 1,000-2,000/ct."
    },
    "IRANIAN FEROZA": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Also called Iranian Turquoise. Mostly plain blue colour. Good quality: 1,000-2,000/ct."
    },
    "TIBETAN TURQUOISE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Unique attribute: commonly has a natural web structure all over it. Good quality: 1,000-2,000/ct."
    },
    "USA TURQUOISE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Good quality: 1,000-2,000/ct."
    },
    "MOONSTONE": {
        "min_price_per_carat": 350,
        "max_price_per_carat": "2000+"
    },
    "LAPIS LAZULI": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+"
    },
    "TIGER EYE": {
        "min_price_per_carat": 250,
        "max_price_per_carat": "700+"
    },
    "TIGERS EYE": {
        "min_price_per_carat": 250,
        "max_price_per_carat": "700+"
    },
    "HESSONITE": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "4000+"
    },
    "HESSONITE (GOMED)": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "7000+"
    },
    "PEARL": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "40000+",
        "notes": "Range covers all varieties: Keshi to Natural. Type determines price."
    },
    "PEARL (MOTI)": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "40000+",
        "notes": "Range covers all varieties: Keshi to Natural. Type determines price."
    },
    "MOTI": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "7000+"
    },
    "CORAL": {
        "min_price_per_carat": 600,
        "max_price_per_carat": "7000+"
    },
    "MOONGA": {
        "min_price_per_carat": 600,
        "max_price_per_carat": "7000+"
    },
    "CATS EYE": {
        "min_price_per_carat": 450,
        "max_price_per_carat": "100000+"
    },
    "CATS EYE (LEHSUNIA)": {
        "min_price_per_carat": 450,
        "max_price_per_carat": "100000+"
    },
    "LEHSUNIA": {
        "min_price_per_carat": 450,
        "max_price_per_carat": "100000+"
    },
    "NEELAM": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "PANNA": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "MANIK": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "YELLOW TOPAZ": {
        "min_price_per_carat": 350,
        "max_price_per_carat": "750+"
    },
    "ONYX": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "700+"
    },
    "BLACK ONYX": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "700+"
    },
    "ROSE QUARTZ": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "1000+"
    },
    "SMOKY QUARTZ": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "700+"
    },
    "CARNELIAN": {
        "min_price_per_carat": 150,
        "max_price_per_carat": "700+"
    },
    "RED CARNELIAN": {
        "min_price_per_carat": 150,
        "max_price_per_carat": "700+"
    },
    "BLOODSTONE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+"
    },
    "LABRADORITE": {
        "min_price_per_carat": 150,
        "max_price_per_carat": "700+"
    },
    "TOURMALINE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "10000+"
    },
    "GREEN TOURMALINE": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "15000+"
    },
    "PINK TOURMALINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "10000+"
    },
    "BLACK TOURMALINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+"
    },
    "BLUE TOURMALINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "10000+"
    },
    "RED TOURMALINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "10000+"
    },
    "WATERMELON TOURMALINE": {
        "min_price_per_carat": 4500,
        "max_price_per_carat": "100000+"
    },
    "BI COLOR TOURMALINE": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "10000+"
    },
    "YELLOW TOURMALINE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "100000+"
    },
    "BROWN TOURMALINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+"
    },
    "ORANGE TOURMALINE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "10000+"
    },
    "DEEP GREEN TOURMALINE": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "100000+"
    },
    "TOURMALINE CATS EYE": {
        "min_price_per_carat": 15000,
        "max_price_per_carat": "100000+"
    },
    "ZIRCON": {
        "min_price_per_carat": 1200,
        "max_price_per_carat": "5200+",
        "notes": "General range across all Zircon varieties."
    },
    "BLUE ZIRCON": {
        "min_price_per_carat": 1600,
        "max_price_per_carat": "5200+"
    },
    "KYANITE": {
        "min_price_per_carat": 850,
        "max_price_per_carat": "5000+"
    },
    "ORANGE KYANITE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "5000+"
    },
    "BLUE KYANITE": {
        "min_price_per_carat": 550,
        "max_price_per_carat": "7000+"
    },
    "RED KYANITE": {
        "min_price_per_carat": 2400,
        "max_price_per_carat": "5000+"
    },
    "GREEN KYANITE": {
        "min_price_per_carat": 2600,
        "max_price_per_carat": "7000+"
    },
    "FIRE OPAL": {
        "min_price_per_carat": 2600,
        "max_price_per_carat": "100000+"
    },
    "WHITE CORAL": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "1000+"
    },
    "SUNSTONE": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "7000+"
    },
    "OREGON SUNSTONE": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "100000+"
    },
    "GREEN OREGON SUNSTONE": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "7000+"
    },
    "NAVRATNA": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Nine-gem combination - price varies by quality of individual stones"
    },
    "NAVARATNA": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Nine-gem combination - price varies by quality of individual stones"
    },
    "STAR RUBY": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+"
    },
    "ROYAL BLUE SAPPHIRE": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+",
        "notes": "Premium Blue Sapphire variant"
    },
    "NO OIL EMERALD": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+",
        "notes": "Untreated emerald - commands significant premium"
    },
    "PANJSHIR EMERALD": {
        "min_price_per_carat": 25000,
        "max_price_per_carat": "500000+",
        "notes": "Afghan origin, highly sought after"
    },
    "VIVID GREEN EMERALD": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "500000+"
    },
    "SPINEL": {
        "min_price_per_carat": 900,
        "max_price_per_carat": "100000+"
    },
    "AMBER": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "2000+"
    },
    "AMETRINE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "3000+"
    },
    "MOLDAVITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7500+",
        "notes": "Rare meteorite impact glass - Czech origin. Rough: 500-1,000+/ct. Faceted: 5,500-10,000+/ct."
    },
    "ROUGH MOLDAVITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "1000+"
    },
    "FACETED MOLDAVITE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "10000+"
    },

    # ── Garnets ────────────────────────────────────────────────────────────────
    "ALMANDINE GARNET": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "3500+",
        "notes": "Common red garnet variety."
    },
    "ANDRADITE GARNET": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "18500+"
    },
    "MANDARIN GARNET": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Vivid orange Spessartite variety. Premium colour commands high end."
    },
    "TSAVORITE": {
        "min_price_per_carat": 6500,
        "max_price_per_carat": "30000+",
        "notes": "Green Grossular Garnet. Fine vivid green comparable to emerald."
    },
    "TSAVORITE GARNET": {
        "min_price_per_carat": 6500,
        "max_price_per_carat": "30000+",
        "notes": "Green Grossular Garnet. Fine vivid green comparable to emerald."
    },

    # ── Sapphires ──────────────────────────────────────────────────────────────
    "SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Generic sapphire. Price varies heavily by colour and origin."
    },
    "BICOLOR SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "10000+"
    },
    "BURMESE SAPPHIRE": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "500000+",
        "notes": "Burma origin, premium. Royal/Cornflower blue commands highest."
    },
    "COLOR CHANGE SAPPHIRE": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "500000+",
        "notes": "Alexandrite-like colour shift blue to violet/purple."
    },
    "GOLDEN SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "10000+"
    },
    "GREEN SAPPHIRE": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "100000+"
    },
    "GREY SAPPHIRE": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "10000+"
    },
    "INDRANEELAM": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Special velvety royal-blue sapphire; astrological premium."
    },
    "KHOONI NEELAM": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Blood-red-hued or intensely dark blue sapphire; rare astrological variety."
    },
    "ORANGE SAPPHIRE": {
        "min_price_per_carat": 11000,
        "max_price_per_carat": "100000+"
    },
    "PEACH SAPPHIRE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "PEACOCK TANZANITE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Vivid blue-green tanzanite variety."
    },
    "PURPLE SAPPHIRE": {
        "min_price_per_carat": 12000,
        "max_price_per_carat": "100000+"
    },
    "BROWN SAPPHIRE": {
        "min_price_per_carat": 15000,
        "max_price_per_carat": "100000+"
    },
    "STAR SAPPHIRE": {
        "min_price_per_carat": 7000,
        "max_price_per_carat": "100000+",
        "notes": "Asterism (6-ray star). Ceylon Blue Star commands premium."
    },
    "TEAL SAPPHIRE": {
        "min_price_per_carat": 13000,
        "max_price_per_carat": "100000+",
        "notes": "Blue-green colour zone. Montana and Australian origins popular."
    },

    # ── Rubies ─────────────────────────────────────────────────────────────────
    "INDIAN RUBY": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "10000+",
        "notes": "Indian/domestic origin. Lower quality than Burmese or Mozambique."
    },
    "MOGOK RUBY": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "500000+",
        "notes": "Finest Burmese ruby from Mogok valley. Pigeon blood quality = top end."
    },
    "MOZAMBIQUE RUBY": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Good colour saturation. Popular commercial-grade ruby."
    },
    "TANZANIA RUBY": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "RUBY CABOCHON": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Cabochon-cut ruby; often shows asterism (star ruby)."
    },
    "GLASS FILLED RUBY": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "3000+",
        "notes": "Lead-glass filled treatment. Low quality, not suitable for astro use."
    },

    # ── Emeralds ───────────────────────────────────────────────────────────────
    "BRAZILIAN EMERALD": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+"
    },
    "EMERALD CATS EYE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Chatoyant emerald. Very rare."
    },
    "ETHIOPIAN EMERALD": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "10000+"
    },
    "INDIAN EMERALD": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "10000+",
        "notes": "Rajasthan/Ajmer origin. Lower clarity than Colombian."
    },
    "INSIGNIFICANT OIL EMERALD": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Minor clarity enhancement only. Commands premium over oiled stones."
    },
    "NO OIL EMERALD": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+",
        "notes": "Completely untreated. Highest value category."
    },
    "PAKISTAN EMERALD": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Also called Swat Emerald. Good saturation."
    },
    "RUSSIAN EMERALD": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Ural Mountains origin. Bluish-green hue."
    },
    "TRAPICHE EMERALD": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Rare six-pointed star/wheel pattern. Collector's item."
    },

    # ── Pearls ─────────────────────────────────────────────────────────────────
    "BLACK PEARLS": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Tahitian black pearls. Price per piece often higher."
    },
    "FRESHWATER PEARLS": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+"
    },
    "KESHI PEARLS": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "5500+",
        "notes": "Byproduct pearls, no nucleus. Irregular baroque shapes."
    },
    "MABE PEARLS": {
        "min_price_per_carat": 2900,
        "max_price_per_carat": "3300+",
        "notes": "Blister/half pearls grown against shell interior."
    },
    "MABE PEARL": {
        "min_price_per_carat": 2900,
        "max_price_per_carat": "3300+",
        "notes": "Blister/half pearls grown against shell interior."
    },
    "NATURAL PEARLS": {
        "min_price_per_carat": 16500,
        "max_price_per_carat": "60000+",
        "notes": "Wild/natural (not cultured). Basra natural pearls = premium."
    },
    "SOUTH SEA PEARLS": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Large white/golden pearls from Australia/Philippines."
    },
    "TAHITIAN PEARLS": {
        "min_price_per_carat": 800,
        "max_price_per_carat": "2000+",
        "notes": "Dark/black pearls from French Polynesia."
    },

    # ── Corals ─────────────────────────────────────────────────────────────────
    "ANGEL SKIN CORAL": {
        "min_price_per_carat": 1300,
        "max_price_per_carat": "2200+",
        "notes": "Pale pink/salmon coral. Premium variety."
    },
    "JAPANESE RED CORAL": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "100000+",
        "notes": "Akabane/Moro coral from Japan. Deep red, highly prized."
    },
    "PINK CORAL": {
        "min_price_per_carat": 1600,
        "max_price_per_carat": "3400+"
    },

    # ── Spinels ────────────────────────────────────────────────────────────────
    "BLACK SPINEL": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "3000+"
    },
    "PINK SPINEL": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "High demand. Vivid pink/hot pink commands premium."
    },
    "RED SPINEL": {
        "min_price_per_carat": 16000,
        "max_price_per_carat": "500000+",
        "notes": "Historically confused with ruby. Burma/Tajikistan origins top."
    },

    # ── Tourmalines ────────────────────────────────────────────────────────────
    "CHROME TOURMALINE": {
        "min_price_per_carat": 5000,
        "max_price_per_carat": "100000+",
        "notes": "Vivid green tourmaline coloured by chromium. Tanzania origin."
    },
    "RUBELLITE": {
        "min_price_per_carat": 4500,
        "max_price_per_carat": "10000+",
        "notes": "Vivid pink to red tourmaline. Fine rubellite rivals ruby in colour."
    },
    "SCHORL TOURMALINE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "2000+",
        "notes": "Black tourmaline variety. Same as Black Tourmaline."
    },

    # ── Opals ──────────────────────────────────────────────────────────────────
    "CATS EYE OPAL": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+"
    },
    "ETHIOPIAN OPAL": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "10000+",
        "notes": "Welo opal. Vivid play-of-color. Hydrophane — absorbs water."
    },
    "JELLY OPAL": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "4000+",
        "notes": "Translucent/semi-transparent opal with subtle play-of-color."
    },
    "MEXICAN FIRE OPAL": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "100000+",
        "notes": "Vivid orange/red body colour. May or may not show play-of-color."
    },

    # ── Beryl family ───────────────────────────────────────────────────────────
    "BERYL": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "4000+",
        "notes": "Generic colourless/pale beryl. Specific varieties (emerald, aqua, morganite) priced separately."
    },
    "BIXBITE": {
        "min_price_per_carat": 50000,
        "max_price_per_carat": "500000+",
        "notes": "Red Beryl. One of rarest gemstones. Utah origin only."
    },
    "GOSHENITE": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "3000+",
        "notes": "Colourless beryl. Diamond simulant historically."
    },
    "HELIODOR": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "7000+",
        "notes": "Yellow-green beryl. Also called Yellow Beryl."
    },
    "YELLOW BERYL": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "7000+",
        "notes": "Same as Heliodor. Yellow variety of beryl."
    },
    "CATS EYE BERYL": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "1800+",
        "notes": "Chatoyant beryl showing a cat's eye effect."
    },
    "BLUE BERYL": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "2500+",
        "notes": "Blue variety of beryl."
    },
    "GREEN BERYL": {
        "min_price_per_carat": 1200,
        "max_price_per_carat": "2200+",
        "notes": "Green variety of beryl."
    },
    "MORGANITE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "100000+",
        "notes": "Pink/peach beryl. Peachy-pink most desired."
    },
    "PEACH MORGANITE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "100000+"
    },
    "PINK MORGANITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "10000+"
    },

    # ── Alexandrite variants ───────────────────────────────────────────────────
    "RUSSIAN ALEXANDRITE": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+",
        "notes": "Finest alexandrite origin. Strong colour change commands extreme premium."
    },

    # ── Zircons ────────────────────────────────────────────────────────────────
    "BROWN ZIRCON": {
        "min_price_per_carat": 1200,
        "max_price_per_carat": "4000+"
    },
    "GREEN ZIRCON": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "6000+"
    },
    "PINK ZIRCON": {
        "min_price_per_carat": 2600,
        "max_price_per_carat": "5000+"
    },
    "RED ZIRCON": {
        "min_price_per_carat": 4500,
        "max_price_per_carat": "6000+"
    },
    "YELLOW ZIRCON": {
        "min_price_per_carat": 3100,
        "max_price_per_carat": "8000+"
    },
    "ORANGE ZIRCON": {
        "min_price_per_carat": 8000,
        "max_price_per_carat": "8000+"
    },

    # ── Fluorites ──────────────────────────────────────────────────────────────
    "FLUORITE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "700+",
        "notes": "Soft stone (Mohs 4). Collector use mainly."
    },
    "BLUE FLUORITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+"
    },
    "COLOR CHANGE FLUORITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+"
    },
    "PINK FLUORITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+"
    },
    "RAINBOW FLUORITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+"
    },
    "YELLOW FLUORITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+"
    },

    # ── Moonstones ─────────────────────────────────────────────────────────────
    "BLUE MOONSTONE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Ceylon Blue Moonstone with strong blue adularescence."
    },
    "BROWN MOONSTONE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "2000+"
    },
    "CATS EYE MOONSTONE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+"
    },
    "RAINBOW MOONSTONE": {
        "min_price_per_carat": 400,
        "max_price_per_carat": "2000+",
        "notes": "White labradorite with rainbow flash; sold as Rainbow Moonstone."
    },
    "SRI LANKA MOONSTONE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+",
        "notes": "Ceylon origin. Best quality blue-white adularescence."
    },

    # ── Kyanites ───────────────────────────────────────────────────────────────
    "KYANITE": {
        "min_price_per_carat": 850,
        "max_price_per_carat": "5000+"
    },

    # ── Topaz variants ─────────────────────────────────────────────────────────
    "GOLDEN TOPAZ": {
        "min_price_per_carat": 15000,
        "max_price_per_carat": "30000+",
        "notes": "Yellow Imperial Topaz / Golden Topaz."
    },
    "IMPERIAL TOPAZ": {
        "min_price_per_carat": 18000,
        "max_price_per_carat": 25000,
        "notes": "Orange-pink topaz from Ouro Preto, Brazil. Rarest natural topaz."
    },
    "IMPERIAL TOPAZ (PINK)": {
        "min_price_per_carat": 18000,
        "max_price_per_carat": 25000,
        "notes": "Pink Imperial Topaz."
    },
    "IMPERIAL TOPAZ (YELLOW)": {
        "min_price_per_carat": 15000,
        "max_price_per_carat": "30000+",
        "notes": "Yellow Imperial Topaz. Also called Golden Topaz."
    },
    "PINK TOPAZ": {
        "min_price_per_carat": 950,
        "max_price_per_carat": "10000+",
        "notes": "Natural pink topaz rare; most pink topaz is irradiated."
    },
    "TOPAZ": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Generic colourless/pale topaz."
    },
    "WHITE TOPAZ": {
        "min_price_per_carat": 350,
        "max_price_per_carat": "650+"
    },

    # ── Apatites ───────────────────────────────────────────────────────────────
    "APATITE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "4000+"
    },
    "APATITE CATS EYE": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "10000+"
    },
    "GREEN APATITE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "4000+"
    },
    "NEON APATITE": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "10000+",
        "notes": "Vivid Paraiba-like blue-green. Highly sought collector stone."
    },

    # ── Quartzes ───────────────────────────────────────────────────────────────
    "AMETHYST CABOCHON": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "2000+"
    },
    "GREEN AMETHYST": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "700+",
        "notes": "Also called Prasiolite. Pale green quartz."
    },
    "LAVENDER QUARTZ": {
        "min_price_per_carat": 800,
        "max_price_per_carat": "1000+"
    },
    "LEMON QUARTZ": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+"
    },
    "RUTILATED QUARTZ": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "4000+",
        "notes": "Golden/silver rutile needle inclusions. Collector favourite."
    },

    # ── Jades ──────────────────────────────────────────────────────────────────
    "JADE NEPHRITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Nephrite jade. Less rare than jadeite but prized in Chinese tradition."
    },
    "JADEITE": {
        "min_price_per_carat": 2500,
        "max_price_per_carat": "10000+",
        "notes": "Imperial green jadeite (Myanmar) = among world's most valuable gems."
    },

    # ── Rare & Collector Stones ────────────────────────────────────────────────
    "AMBLYGONITE": {
        "min_price_per_carat": 8500,
        "max_price_per_carat": 12000
    },
    "AMMOLITE": {
        "min_price_per_carat": 750,
        "max_price_per_carat": "2000+",
        "notes": "Fossilised ammonite shell. Iridescent colour play. Alberta, Canada."
    },
    "ANDALUSITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Strong pleochroism — shows different colours from different angles."
    },
    "ANDESINE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Feldspar group. Red/green/colourchange varieties."
    },
    "ANDESINE LABRADORITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+"
    },
    "CLINOHUMITE": {
        "min_price_per_carat": 10000,
        "max_price_per_carat": "100000+",
        "notes": "Extremely rare orange gemstone. Pamir Mountains origin."
    },
    "CUBIC ZIRCONIA": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "700+",
        "notes": "Synthetic diamond simulant. Not a natural gemstone."
    },
    "DANBURITE": {
        "min_price_per_carat": 2700,
        "max_price_per_carat": "12000+"
    },
    "WHITE DANBURITE": {
        "min_price_per_carat": 2700,
        "max_price_per_carat": 3000
    },
    "YELLOW DANBURITE": {
        "min_price_per_carat": 3600,
        "max_price_per_carat": "10000+"
    },
    "DIOPSIDE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "4000+"
    },
    "CHROME DIOPSIDE": {
        "min_price_per_carat": 3000,
        "max_price_per_carat": "5000+",
        "notes": "Vivid emerald-green. Siberia origin. Affordable alternative to emerald."
    },
    "GRANDIDIERITE": {
        "min_price_per_carat": 2700,
        "max_price_per_carat": "7000+",
        "notes": "Extremely rare blue-green mineral. Madagascar origin."
    },
    "JEREMEJEVITE": {
        "min_price_per_carat": 50000,
        "max_price_per_carat": "500000+",
        "notes": "One of rarest minerals on Earth. Namibia origin."
    },
    "KORNERUPINE": {
        "min_price_per_carat": 6000,
        "max_price_per_carat": 90000,
        "notes": "Green/brown rare collector stone. Strong trichroism."
    },
    "KUNZITE": {
        "min_price_per_carat": 1500,
        "max_price_per_carat": "3000+",
        "notes": "Pink-violet spodumene. Sensitive to heat and prolonged light."
    },
    "MONAZITE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "3000+",
        "notes": "Rare earth phosphate. Collector stone; mildly radioactive in some."
    },
    "ORTHOCLASE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "3000+",
        "notes": "Feldspar. Colourless/yellow. Collector stone."
    },
    "PETALITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Colourless/pink lithium mineral. Collector stone."
    },
    "SINHALITE": {
        "min_price_per_carat": 8500,
        "max_price_per_carat": 17000
    },
    "SPHALERITE": {
        "min_price_per_carat": 1000,
        "max_price_per_carat": "7000+",
        "notes": "Extremely high dispersion (fire). Very fragile — collector use only."
    },
    "TAAFFEITE": {
        "min_price_per_carat": 100000,
        "max_price_per_carat": "500000+",
        "notes": "One of rarest gems. Lilac-mauve colour. Sri Lanka/Tanzania."
    },
    "TITANITE": {
        "min_price_per_carat": 30000,
        "max_price_per_carat": "100000+",
        "notes": "Also called Sphene. Exceptional dispersion — more fire than diamond."
    },
    "VESUVIANITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Also called Idocrase. Green/yellow/brown."
    },
    "ZOISITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+",
        "notes": "Tanzanite is the gem variety. Ruby-in-Zoisite is decorative."
    },
    "ZULTANITE": {
        "min_price_per_carat": 20000,
        "max_price_per_carat": "100000+",
        "notes": "Colour-change diaspore from Turkey. Changes green to pink/champagne."
    },

    # ── Labradorite / Spectrolite ──────────────────────────────────────────────
    "SPECTROLITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+",
        "notes": "Finnish labradorite with full-spectrum vivid labradorescence."
    },

    # ── Miscellaneous / Decorative ─────────────────────────────────────────────
    "AMAZONITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Green feldspar. Decorative/spiritual use."
    },
    "AZURITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+",
        "notes": "Deep azure blue copper mineral. Often found with malachite."
    },
    "BLIZZARD STONE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Gabbro stone (black with white spots). Decorative."
    },
    "CHRYSOCOLLA": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "700+",
        "notes": "Blue-green copper silicate. Decorative/spiritual."
    },
    "FIRE AGATE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Botryoidal chalcedony with iridescent colour play."
    },
    "GEODE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "350+",
        "notes": "Hollow rock with crystal interior. Sold per piece typically."
    },
    "BABY GEODE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "350+",
        "notes": "Small geode. Sold per piece typically."
    },
    "GOMUTRA GOMED": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Urine-coloured (pale yellow-brown) hessonite. Specific astrological variety."
    },
    "GREEN TANZANITE": {
        "min_price_per_carat": 2000,
        "max_price_per_carat": "100000+",
        "notes": "Rare green zoisite. Much less common than blue tanzanite."
    },
    "HOWLITE": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "1000+",
        "notes": "White with grey veining. Often dyed to imitate turquoise."
    },
    "JASPER": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "1000+",
        "notes": "Opaque chalcedony. Decorative use."
    },
    "LARIMAR": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+",
        "notes": "Blue pectolite. Dominican Republic only. Also called Dolphin Stone."
    },
    "MADEIRA CITRINE": {
        "min_price_per_carat": 700,
        "max_price_per_carat": "4000+",
        "notes": "Deep orange-red citrine. Most prized citrine variety."
    },
    "MOCHA SCAPOLITE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "4000+",
        "notes": "Warm brown scapolite. Tanzania origin."
    },
    "MOSS AGATE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Translucent chalcedony with dendritic inclusions."
    },
    "OBSIDIAN": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "700+",
        "notes": "Volcanic glass. Decorative/spiritual use."
    },
    "PERSIAN TURQUOISE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "2000+",
        "notes": "Same as Iranian Turquoise. Top-grade Persian turquoise = premium."
    },
    "PETRIFIED WOOD": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "2000+",
        "notes": "Fossilised wood replaced by quartz/agate. Decorative."
    },
    "PREHNITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Pale green/yellow translucent stone. Spiritual use."
    },
    "PYRITE": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "1000+",
        "notes": "Fool's gold. Decorative/spiritual use."
    },
    "RHODOCHROSITE": {
        "min_price_per_carat": 300,
        "max_price_per_carat": "4000+",
        "notes": "Pink/red banded carbonate. Argentina Inca Rose = top grade."
    },
    "RHODONITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+"
    },
    "SANG-E-MARYAM": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Mary's Stone — often refers to malachite/chrysocolla mix. Spiritual use."
    },
    "SERPENTINE": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "1000+",
        "notes": "Green mineral. Used as jade substitute historically."
    },
    "SILLIMANITE CATS EYE": {
        "min_price_per_carat": 500,
        "max_price_per_carat": "7000+",
        "notes": "Chatoyant sillimanite. Rare — India and Sri Lanka origin."
    },
    "SODALITE": {
        "min_price_per_carat": 200,
        "max_price_per_carat": "2000+",
        "notes": "Royal blue with white veins. Often confused with lapis lazuli."
    },
    "UNAKITE": {
        "min_price_per_carat": 100,
        "max_price_per_carat": "1000+",
        "notes": "Green epidote with pink feldspar. Decorative/spiritual."
    },
}

# ============================================================================
# NAVRATNA PRODUCT CATALOG
# Nine-gem sets sold as complete ready-to-use lots (price per set, not per carat)
# ============================================================================
NAVRATNA_PRODUCTS = [
    {"name": "Navratna 3 MM - Premium",      "sku": "GEM-NAVRATNA-3MM-PREM",    "size": "3 MM (round)",   "tier": "Premium",     "price": 1100},
    {"name": "Navratna 3.5 MM - Premium",    "sku": "GEM-NAVRATNA-3.5MM-PREM",  "size": "3.5 MM (round)", "tier": "Premium",     "price": 1500},
    {"name": "Navratna 4 MM - Super Premium","sku": "GEM-NAVRATNA-4MM-SPREM",   "size": "4 MM (round)",   "tier": "Super Premium","price": 3000},
    {"name": "Navratna 4.5 MM - Luxury",     "sku": "GEM-NAVRATNA-4MM-LUX",     "size": "4.5 MM (round)", "tier": "Luxury",      "price": 7500},
    {"name": "Navratna 4.5 MM - Super Luxury","sku": "GEM-NAVRATNA-4.5MM-LUX",  "size": "4.5 MM (round)", "tier": "Super Luxury", "price": 16500},
    {"name": "Navratna 6×4 MM - Premium",    "sku": "GEM-NAVRATNA-6X4MM-PREM",  "size": "6×4 MM (oval)",  "tier": "Premium",     "price": 9000},
    {"name": "Navratna 8×6 MM - Premium",    "sku": "GEM-NAVRATNA-6X8-MM-PREM", "size": "8×6 MM (oval)",  "tier": "Premium",     "price": 27600},
    {"name": "Navratna 9×7 MM - Luxury",     "sku": "GEM-NAVRATNA-9X7MM-LUX",   "size": "9×7 MM (oval)",  "tier": "Luxury",      "price": 66200},
    {"name": "Navratna 10×8 MM - Luxury",    "sku": "GEM-NAVRATNA-8X10MM-LUX",  "size": "10×8 MM (oval)", "tier": "Luxury",      "price": 132500},
]


def build_navratna_catalog_block() -> str:
    """Format the Navratna product catalog for GPT injection."""
    lines = [
        "[NAVRATNA CATALOG]",
        "All sets contain 9 certified natural gemstones (Ruby, Pearl, Coral, Emerald,",
        "Yellow Sapphire, Blue Sapphire, Hessonite, Cat's Eye + Cubic Zirconia for diamond position).",
        "Prices are per complete set (not per carat). Sizes below are per stone.",
        "",
        "DIAMOND POSITION UPGRADE:",
        "• Default: Cubic Zirconia (CZ) — included in the set price listed below.",
        "• Upgrade to White Zircon: add ₹2,500 to the set price.",
        "  Mention this upgrade option when customer asks about the diamond stone or asks for better quality.",
        "",
    ]
    for p in NAVRATNA_PRODUCTS:
        lines.append(
            f"• {p['name']} | Size: {p['size']} | Tier: {p['tier']} | ₹{p['price']:,} | SKU: {p['sku']}"
        )
    lines.append(
        "\nShare the customer's size preference or budget to recommend the right set."
    )
    return "\n".join(lines)


# ============================================================================
# JEWELRY PRICING - GEMSTONE JEWELRY ONLY (Gold/Platinum/Silver/Panchdhatu)
# We DO NOT sell plain metal bullion - only gemstone jewelry settings
# ============================================================================

# Gold rates per 10 grams (as of Feb 27, 2026) - FOR GEMSTONE JEWELRY
GOLD_RATES_PER_10G = {
    "14K": 98300,
    "18K": 125109,
    "22K": 151106,
    "24K": 162480
}

# Platinum rate per 10 grams - FOR GEMSTONE JEWELRY
PLATINUM_RATE_PER_10G = 77450

# Silver & Panchdhatu fixed price ranges by jewelry type - FOR GEMSTONE JEWELRY
SILVER_PANCHDHATU_PRICES = {
    "ring": {"min": 1800, "max": 3500},
    "bracelet": {"min": 2000, "max": 7000},
    "pendant": {"min": 1500, "max": 3500},
    "brooch": {"min": 4500, "max": 6500}
}

def calculate_gold_jewelry_price(karat, weight_grams):
    """
    Calculate gold jewelry price based on karat and weight
    
    Args:
        karat: "14K", "18K", "22K", or "24K"
        weight_grams: Weight in grams (float)
    
    Returns:
        Price in INR (float)
    """
    if karat not in GOLD_RATES_PER_10G:
        return None
    
    rate_per_10g = GOLD_RATES_PER_10G[karat]
    rate_per_gram = rate_per_10g / 10
    return rate_per_gram * weight_grams

def calculate_platinum_jewelry_price(weight_grams):
    """
    Calculate platinum jewelry price based on weight
    
    Args:
        weight_grams: Weight in grams (float)
    
    Returns:
        Price in INR (float)
    """
    rate_per_gram = PLATINUM_RATE_PER_10G / 10
    return rate_per_gram * weight_grams

def get_silver_panchdhatu_price_range(jewelry_type):
    """
    Get price range for silver/panchdhatu jewelry
    
    Args:
        jewelry_type: "ring", "bracelet", "pendant", or "brooch"
    
    Returns:
        Dict with min and max prices in INR
    """
    jewelry_type_lower = jewelry_type.lower()
    return SILVER_PANCHDHATU_PRICES.get(jewelry_type_lower, {"min": 1500, "max": 5000})

# ============================================================================

# --- Currency Conversion Rates (INR to other currencies) ---
INR_TO_CURRENCY = {
    "AFN": 0.75, "ALL": 0.94, "DZD": 1.6468, "ARS": 18.2846, "AMD": 4.30,
    "AUD": 0.0182, "AZN": 0.019, "BHD": 0.0048, "BDT": 1.5568, "BYN": 361.6104,
    "BOB": 0.041, "BAM": 0.022, "BRL": 0.0664, "BGN": 0.021, "CAD": 0.0172,
    "KHR": 49.3, "XAF": 7.1388, "CLP": 10.9528, "CNY": 0.087, "COP": 46.0706,
    "CRC": 6.3488, "HRK": 0.093, "DKK": 0.0796, "DOP": 0.8004, "EGP": 0.5942,
    "EUR": 0.0108, "GEL": 0.0344, "GHS": 0.1388, "HKD": 0.0984, "HUF": 4.0626,
    "ISK": 1.66, "IDR": 211.7718, "IRR": 518, "IQD": 15.8, "ILS": 0.048,
    "JPY": 1.9564, "JOD": 0.0088, "KES": 1.6388, "KWD": 0.0038, "KZT": 6.3888,
    "LAK": 244, "LBP": 1095.1628, "MYR": 0.0498, "MXN": 0.2198, "MAD": 0.1166,
    "MMK": 23.67, "NPR": 1.8644, "NZD": 0.022, "NGN": 17.5884, "NOK": 0.1222,
    "OMR": 0.0048, "PKR": 3.39, "PAB": 0.0126, "PEN": 0.0428, "PHP": 0.7426,
    "PLN": 0.0448, "QAR": 0.044, "RON": 0.0544, "RUB": 0.9678, "SAR": 0.0474,
    "RSD": 1.15, "SGD": 0.016, "ZAR": 0.2034, "KRW": 18.3458, "LKR": 3.45,
    "SEK": 0.1128, "CHF": 0.0098, "TWD": 0.3986, "THB": 0.3986, "TRY": 0.5482,
    "UGX": 45.27, "UAH": 0.5456, "AED": 0.0464, "GBP": 0.0092, "USD": 0.0126,
    "UYU": 0.4938, "VES": 0.41, "VND": 328.5488, "ZMW": 0.20, "ZWL": 3.23,
    "INR": 1.0, "CZK": 0.2592, "GTQ": 0.0986, "NIC": 0.4694, "PYG": 85.6872,
    "TND": 0.0362, "UZS": 155.186, "MGA": 56.6186, "MUR": 0.5826,
    "XOF": 6.9884, "AOA": 11.6212
}

# --- Gemstone alternatives for budget-conscious customers ---
# Maps expensive gemstones to affordable alternatives (for astrological use)
GEMSTONE_ALTERNATIVES = {
    "RUBY": {
        "alternatives": ["RED GARNET", "RED CORAL", "RED CARNELIAN"],
        "reason": "Red color gemstones for Mars/Sun energy",
        "price_range": "1,000-5,000 INR per carat"
    },
    "RUBY (MANIK)": {
        "alternatives": ["RED GARNET", "RED CORAL", "RED CARNELIAN"],
        "reason": "Red color gemstones for Mars/Sun energy",
        "price_range": "1,000-5,000 INR per carat"
    },
    "BLUE SAPPHIRE": {
        "alternatives": ["IOLITE", "BLUE TOPAZ", "LAPIS LAZULI"],
        "reason": "Blue gemstones for Saturn energy",
        "price_range": "500-9,000+ INR per carat"
    },
    "BLUE SAPPHIRE (NEELAM)": {
        "alternatives": ["IOLITE", "BLUE TOPAZ", "LAPIS LAZULI"],
        "reason": "Blue gemstones for Saturn energy",
        "price_range": "500-9,000+ INR per carat"
    },
    "YELLOW SAPPHIRE": {
        "alternatives": ["CITRINE", "YELLOW TOPAZ", "GOLDEN BERYL"],
        "reason": "Yellow gemstones for Jupiter energy",
        "price_range": "400-10,000 INR per carat"
    },
    "EMERALD": {
        "alternatives": ["GREEN TOURMALINE", "PERIDOT", "GREEN ONYX"],
        "reason": "Green gemstones for Mercury energy",
        "price_range": "700-15,000 INR per carat"
    },
    "EMERALD (PANNA)": {
        "alternatives": ["GREEN TOURMALINE", "PERIDOT", "GREEN ONYX"],
        "reason": "Green gemstones for Mercury energy",
        "price_range": "700-15,000 INR per carat"
    },
    "PEARL": {
        "alternatives": ["MOONSTONE", "WHITE CORAL"],
        "reason": "White/lustrous gemstones for Moon energy",
        "price_range": "500-3,000 INR per carat"
    },
    "RED CORAL": {
        "alternatives": ["RED GARNET", "RED CARNELIAN"],
        "reason": "Red gemstones for Mars energy",
        "price_range": "800-4,000 INR per carat"
    },
    "RED CORAL (MOONGA)": {
        "alternatives": ["RED GARNET", "RED CARNELIAN"],
        "reason": "Red gemstones for Mars energy",
        "price_range": "800-4,000 INR per carat"
    },
    "DIAMOND": {
        "alternatives": ["WHITE SAPPHIRE", "WHITE ZIRCON", "MOISSANITE"],
        "reason": "White/colorless gemstones for Venus energy",
        "price_range": "2,000-20,000 INR per carat"
    },
    "HESSONITE": {
        "alternatives": ["CINNAMON GARNET", "SPESSARTITE GARNET"],
        "reason": "Orange/brown gemstones for Rahu energy",
        "price_range": "2,000-10,000 INR per carat"
    },
    "CATS EYE": {
        "alternatives": ["TIGERS EYE", "APATITE CATS EYE"],
        "reason": "Chatoyant gemstones for Ketu energy",
        "price_range": "1,500-8,000 INR per carat"
    },
    "AQUAMARINE": {
        "alternatives": ["BLUE TOPAZ"],
        "reason": "Blue gemstone substitute for Aquamarine",
        "price_range": "200-2,500 INR per carat"
    },
    "AQUAMARINE (BERUJ)": {
        "alternatives": ["BLUE TOPAZ"],
        "reason": "Blue gemstone substitute for Aquamarine (Beruj)",
        "price_range": "200-2,500 INR per carat"
    }
}

# --- Currency conversion function ---
def convert_inr_to_currency(inr_amount, target_currency_code):
    """Convert INR amount to target currency"""
    if target_currency_code == "INR":
        return inr_amount
    
    rate = INR_TO_CURRENCY.get(target_currency_code, INR_TO_CURRENCY["USD"])
    converted = inr_amount * rate
    return round(converted, 2)


def convert_usd_to_currency(usd_amount, target_currency_code):
    """Convert USD amount to target currency using existing INR rates"""
    if target_currency_code == "USD":
        return usd_amount
    
    # First convert USD to INR
    usd_to_inr_rate = 1 / INR_TO_CURRENCY["USD"]  # 1 USD = X INR
    inr_amount = usd_amount * usd_to_inr_rate
    
    # Then convert INR to target currency
    return convert_inr_to_currency(inr_amount, target_currency_code)


def get_currency_symbol(currency_code):
    """Get currency symbol for a currency code"""
    symbols = {
        "USD": "$", "INR": "₹", "GBP": "£", "EUR": "€",
        "AUD": "A$", "CAD": "C$", "SGD": "S$", "NZD": "NZ$",
        "AED": "AED", "JPY": "¥", "CNY": "¥", "KRW": "₩",
        "THB": "฿", "MYR": "RM", "PHP": "₱", "IDR": "Rp",
        "VND": "₫", "PKR": "Rs", "BDT": "৳", "NPR": "Rs",
        "LKR": "Rs", "SAR": "SR", "QAR": "QR", "KWD": "KD",
        "OMR": "OR", "BHD": "BD", "ILS": "₪", "TRY": "₺",
        "RUB": "₽", "UAH": "₴", "PLN": "zł", "CZK": "Kč",
        "HUF": "Ft", "RON": "lei", "BGN": "лв", "HRK": "kn",
        "RSD": "дин", "SEK": "kr", "NOK": "kr", "DKK": "kr",
        "CHF": "Fr", "ZAR": "R", "BRL": "R$", "MXN": "$",
        "ARS": "$", "CLP": "$", "COP": "$", "PEN": "S/",
        "EGP": "E£", "NGN": "₦", "KES": "KSh", "GHS": "₵"
    }
    return symbols.get(currency_code, currency_code)


def get_product_price_info(gemstone_name, currency_code="INR"):
    """Get product pricing information with currency conversion"""
    gemstone_upper = gemstone_name.upper().strip()

    # Normalize Hindi/colloquial names to standard English names
    gemstone_normalization_map = {
        'BERUJ': 'AQUAMARINE',
        'FEROZA': 'TURQUOISE',
        'FIROZA': 'TURQUOISE',
        'NEELI': 'IOLITE',
        'SUNELA': 'CITRINE',
        'JAMUNIA': 'AMETHYST'
    }

    if gemstone_upper in gemstone_normalization_map:
        gemstone_upper = gemstone_normalization_map[gemstone_upper]

    # Try exact match first
    if gemstone_upper in PRODUCT_PRICES:
        product = PRODUCT_PRICES[gemstone_upper]
    else:
        # Try partial match
        found = None
        for key in PRODUCT_PRICES.keys():
            if gemstone_upper in key or key in gemstone_upper:
                found = key
                break
        
        if not found:
            return None
        
        product = PRODUCT_PRICES[found]
        gemstone_upper = found
    
    min_price = product["min_price_per_carat"]
    max_price = product["max_price_per_carat"]
    notes = product.get("notes", "")
    
    # Convert prices to target currency
    if currency_code != "INR":
        if isinstance(min_price, (int, float)):
            min_price_converted = convert_inr_to_currency(min_price, currency_code)
        else:
            min_price_converted = min_price
        
        if isinstance(max_price, (int, float)):
            max_price_converted = convert_inr_to_currency(max_price, currency_code)
        else:
            max_price_converted = max_price
        
        return {
            "gemstone": gemstone_upper,
            "min_price": min_price_converted,
            "max_price": max_price_converted,
            "currency": currency_code,
            "original_min_inr": min_price,
            "original_max_inr": max_price,
            "notes": notes
        }
    else:
        return {
            "gemstone": gemstone_upper,
            "min_price": min_price,
            "max_price": max_price,
            "currency": "INR",
            "notes": notes
        }


def format_price_range(price_info, include_origin_notes=False):
    """Format price range nicely for display
    
    Args:
        price_info: Dictionary with pricing information
        include_origin_notes: If False, filter out origin-related notes from output
    """
    if not price_info:
        return "Price information not available"
    
    currency = price_info["currency"]
    min_price = price_info["min_price"]
    max_price = price_info["max_price"]
    gemstone = price_info["gemstone"]
    notes = price_info.get("notes", "")
    
    # Convert min_price to number (handle strings like "80000")
    try:
        min_price_num = float(str(min_price).replace(",", ""))
    except (ValueError, AttributeError):
        min_price_num = 0
    
    # Handle max_price which might be a bounded number or an open-ended string like "8000+"
    if isinstance(max_price, str) and "+" in max_price:
        try:
            max_price_num = float(str(max_price).replace(",", "").replace("+", "").strip())
            if max_price_num > min_price_num:
                price_text = f"{currency} {min_price_num:,.0f} - {max_price_num:,.0f}+ per carat"
            else:
                price_text = f"{currency} {min_price_num:,.0f}+ per carat"
        except (ValueError, AttributeError):
            price_text = f"{currency} {min_price_num:,.0f}+ per carat"
    else:
        try:
            max_price_num = float(str(max_price).replace(",", ""))
            price_text = f"{currency} {min_price_num:,.0f} - {max_price_num:,.0f} per carat"
        except (ValueError, AttributeError):
            price_text = f"{currency} {min_price_num:,.0f}+ per carat"
    
    result = f"{gemstone}\nPrice Range: {price_text}"
    
    # Only include notes if they don't contain origin info OR include_origin_notes is True
    # This prevents bot from mentioning origin when customer didn't ask about it
    if notes and include_origin_notes:
        result += f"\nNote: {notes}"
    elif notes:
        # Filter out origin-related notes
        origin_keywords = ["origin", "sri lankan", "ceylon", "burma", "kashmir", "brazilian", "zambian", "african", "uruguayan", "colombian"]
        notes_lower = notes.lower()
        has_origin_info = any(keyword in notes_lower for keyword in origin_keywords)
        if not has_origin_info:
            result += f"\nNote: {notes}"
    
    if currency != "INR":
        try:
            original_min = float(str(price_info['original_min_inr']).replace(",", ""))
            result += f"\n(Converted from INR {original_min:,.0f}"
            if isinstance(price_info['original_max_inr'], str) and "+" in str(price_info['original_max_inr']):
                result += "+"
            else:
                try:
                    original_max = float(str(price_info['original_max_inr']).replace(",", ""))
                    result += f" - {original_max:,.0f}"
                except (ValueError, AttributeError):
                    result += "+"
            result += " per carat)"
        except (ValueError, AttributeError, KeyError):
            pass
    
    return result




def build_compact_price_prompt() -> str:
    """Compact pricing instructions for GPT. Detailed prices come from backend-injected pricing info."""
    return """PRICE QUERY HANDLING (CRITICAL):

- The system may inject [DETECTED_GEMSTONE], [PRODUCT_PRICING_INFO], and [BUDGET_ALTERNATIVES].
- Treat injected pricing blocks as the source of truth.
- Never invent prices or rely on memory when pricing info is not injected.
- If no pricing block is present, say you will check the exact pricing.
- Quote PER CARAT prices only unless the customer explicitly asks for total.
- Do not volunteer prices unless the customer explicitly asks.
- Budget feasibility rule: total budget divided by mean carat = per-carat budget, unless the budget is already per-carat.
- Yellow Topaz is low-priced and must never be confused with Yellow Sapphire.
- If the gemstone name already includes origin (for example Ceylon, Burmese, Colombian), say pricing depends on quality, clarity and treatment, not origin.
"""


def build_compact_budget_validation_prompt() -> str:
    """Compact budget validation and currency-conversion rules with no hardcoded price catalog."""
    return """ABSURD BUDGET VALIDATION

- Validate feasibility by comparing the customer's per-carat budget against injected pricing or PRODUCT_PRICES-backed pricing.
- Do not disqualify solely because the total budget looks low. First compute whether the per-carat budget is feasible.
- If the amount looks like a typo or impossible budget, clarify once before disqualifying.
- If the customer confirms an impossible budget after clarification, close politely and mark the lead as a budget mismatch.

**FOREIGN CURRENCY BUDGET HANDLING**
- Convert foreign-currency budgets to INR internally using INR_TO_CURRENCY for calculations and JSON logging.
- Keep customer-facing replies in the customer's currency when appropriate.
- Store only INR values in the qualification JSON budget field.
- When the customer mentions a budget, accept it and proceed unless it is clearly impossible after feasibility checks.
"""


def build_compact_special_stone_pricing_prompt() -> str:
    """Compact special treatment and price-behavior rules without numeric examples."""
    return """YELLOW TOPAZ TREATMENT INFORMATION

- Yellow Topaz is commonly treated to achieve yellow color. Mention treatment transparency and certification only when asked.
- Never confuse Yellow Topaz with Yellow Sapphire.
- Do not quote Yellow Topaz pricing unless a pricing block is injected or exact pricing is otherwise available.

BLUE TOPAZ TREATMENT INFORMATION

- Blue Topaz is industry-standard irradiated. Mention treatment transparency and certification only when asked.

CRITICAL PRICING RULE - NEVER VIOLATE

- Use exact prices only from injected pricing context or PRODUCT_PRICES-backed context.
- Never invent prices.
- Use per-carat pricing unless the customer explicitly asks for total price.
- Do not volunteer prices unless the customer explicitly asks.
- Check feasibility as budget divided by carat weight.
- If the gemstone name already includes origin, say pricing depends on quality, clarity and treatment.
- Offer substitutes only when the customer explicitly says the original stone is too expensive.
"""


def build_compact_jewelry_pricing_prompt() -> str:
    """Compact jewelry pricing instructions without embedding rate tables in the prompt."""
    return """JEWELRY PRICING - GEMSTONE JEWELRY ONLY

- The system may inject [JEWELRY_PRICING_INFO]. Treat it as the source of truth.
- We sell gemstone jewelry only, not plain metal bullion.
- Show only base rates or setting ranges and say exact pricing needs expert review.
- Say that other charges may apply.
- For jewelry pricing: show base rate/range, say it does not include other charges, ask which gemstone will be set, then ask tentative budget for the complete piece.
"""


def build_compact_budget_flow_prompt() -> str:
    """Compact replacement for verbose pricing examples in flow sections."""
    return """Flow 1 - Customer gives budget, proceeds to qualification:

- If the customer asks price, answer using injected or PRODUCT_PRICES-backed pricing and then ask budget or name based on what is still missing.
- If the customer already gives gemstone, carat and budget together, proceed directly to name collection.
- If the customer says the stone is too expensive, offer substitutes only when suitable alternatives exist.
#
"""


def build_compact_budget_qualification_prompt() -> str:
    """Compact replacement for verbose budget qualification examples."""
    return """BUDGET QUALIFICATION PROTOCOL:

- When a budget looks impossible, clarify once before disqualifying.
- Always do per-carat feasibility math before deciding a budget is not workable.
- Cheap stones can still be feasible on low total budgets if the per-carat math works.
- If the customer confirms an impossible budget again, close politely and log the reason.
- If the budget is low but feasible, continue qualification normally.
"""


def _price_literal_placeholder(match: re.Match) -> str:
    """Replace explicit price literals in the prompt with short placeholders."""
    text = match.group(0).lower()
    if "per 10g" in text:
        return "RATE/10G"
    if "per carat" in text or "/ct" in text:
        return "PRICE/CT"
    return "PRICE"


def strip_prompt_price_literals(prompt: str) -> str:
    """Remove explicit price numbers from the runtime prompt while keeping the rules."""
    currency_amount_pattern = (
        r"(?:₹|rs\.?|inr|usd|nzd|aud|cad|sgd|aed|gbp|\$|£|€)\s*"
        r"\d[\d,]*(?:\.\d+)?(?:\+)?"
        r"(?:\s*(?:-|–|to)\s*(?:₹|rs\.?|inr|usd|nzd|aud|cad|sgd|aed|gbp|\$|£|€)?\s*\d[\d,]*(?:\.\d+)?(?:\+)?)?"
        r"(?:\s*(?:per carat|/ct|per 10g))?"
    )
    bare_price_unit_pattern = (
        r"\d[\d,]*(?:\.\d+)?(?:\+)?"
        r"(?:\s*(?:-|–|to)\s*\d[\d,]*(?:\.\d+)?(?:\+)?)?"
        r"(?:\s*(?:-|–|to)\s*\d[\d,]*(?:\.\d+)?(?:\+)?)?"
        r"\s*(?:per carat|/ct|per 10g)"
    )

    prompt = re.sub(currency_amount_pattern, _price_literal_placeholder, prompt, flags=re.IGNORECASE)
    prompt = re.sub(bare_price_unit_pattern, _price_literal_placeholder, prompt, flags=re.IGNORECASE)

    cleanup_patterns = [
        (r"PRICE/CT(?:\s*(?:-|–|to)\s*PRICE/CT)+", "PRICE/CT"),
        (r"PRICE(?:\s*(?:-|–|to)\s*PRICE)+", "PRICE"),
        (r"RATE/10G(?:\s*(?:-|–|to)\s*RATE/10G)+", "RATE/10G"),
        (r"\(\s*PRICE\s*\)", "(PRICE)"),
        (r"\(\s*PRICE/CT\s*\)", "(PRICE/CT)"),
    ]
    for pattern, replacement in cleanup_patterns:
        prompt = re.sub(pattern, replacement, prompt)

    return prompt


def compress_pricing_sections(prompt: str) -> str:
    """Replace verbose hardcoded pricing prose with compact, code-backed instructions."""
    compact_budget_validation_prompt = build_compact_budget_validation_prompt().strip() + "\n\n"
    compact_price_prompt = build_compact_price_prompt().strip() + "\n\n"
    compact_special_stone_prompt = build_compact_special_stone_pricing_prompt().strip() + "\n\n"
    compact_jewelry_prompt = build_compact_jewelry_pricing_prompt().strip() + "\n\n"
    compact_budget_flow_prompt = build_compact_budget_flow_prompt().strip() + "\n\n"
    compact_budget_qualification_prompt = build_compact_budget_qualification_prompt().strip() + "\n\n"

    prompt = re.sub(
        r"ABSURD BUDGET VALIDATION.*?(?=CONSULTATION TRIGGERS - BE SPECIFIC:)",
        compact_budget_validation_prompt,
        prompt,
        flags=re.DOTALL,
    )
    prompt = re.sub(
        r"Flow 1 - Customer gives budget, proceeds to qualification:.*?(?=GEMSTONE QUESTIONS)",
        compact_budget_flow_prompt,
        prompt,
        flags=re.DOTALL,
    )

    prompt = re.sub(
        r"PRICE QUERY HANDLING \(CRITICAL\):.*?(?=YELLOW TOPAZ TREATMENT INFORMATION)",
        compact_price_prompt,
        prompt,
        flags=re.DOTALL,
    )
    prompt = re.sub(
        r"YELLOW TOPAZ TREATMENT INFORMATION.*?(?=JEWELRY PRICING - GEMSTONE JEWELRY ONLY)",
        compact_special_stone_prompt,
        prompt,
        flags=re.DOTALL,
    )
    prompt = re.sub(
        r"JEWELRY PRICING - GEMSTONE JEWELRY ONLY.*?(?=CRITICAL PRODUCT RESTRICTIONS - WHAT WE DON'T SELL)",
        compact_jewelry_prompt,
        prompt,
        flags=re.DOTALL,
    )
    prompt = re.sub(
        r"BUDGET QUALIFICATION PROTOCOL:.*?(?=SALES DESK NUMBERS \(when to provide\):)",
        compact_budget_qualification_prompt,
        prompt,
        flags=re.DOTALL,
    )
    return prompt


def get_gemstone_alternatives(gemstone_name, currency_code="INR"):
    """
    Get affordable alternative gemstones when budget doesn't match requested gemstone.
    Returns formatted suggestion text with alternatives and pricing.
    """
    gemstone_upper = gemstone_name.upper().strip()

    # Normalize Hindi/colloquial names to standard English names
    gemstone_normalization_map = {
        'BERUJ': 'AQUAMARINE',
        'FEROZA': 'TURQUOISE',
        'FIROZA': 'TURQUOISE',
        'NEELI': 'IOLITE',
        'SUNELA': 'CITRINE',
        'JAMUNIA': 'AMETHYST'
    }

    if gemstone_upper in gemstone_normalization_map:
        gemstone_upper = gemstone_normalization_map[gemstone_upper]

    # Try exact match first
    if gemstone_upper in GEMSTONE_ALTERNATIVES:
        alt_data = GEMSTONE_ALTERNATIVES[gemstone_upper]
    else:
        # Try partial match
        found = None
        for key in GEMSTONE_ALTERNATIVES.keys():
            if gemstone_upper in key or key in gemstone_upper:
                found = key
                break
        
        if not found:
            return None
        
        alt_data = GEMSTONE_ALTERNATIVES[found]
    
    alternatives = alt_data["alternatives"]
    reason = alt_data["reason"]
    price_range_inr = alt_data["price_range"]
    
    # Convert price range to target currency if needed
    if currency_code != "INR":
        # Extract min and max from range like "1,000-5,000 INR per carat"
        import re
        prices = re.findall(r'[\d,]+', price_range_inr)
        if len(prices) >= 2:
            min_price = int(prices[0].replace(',', ''))
            max_price = int(prices[1].replace(',', ''))
            
            min_converted = convert_inr_to_currency(min_price, currency_code)
            max_converted = convert_inr_to_currency(max_price, currency_code)
            
            price_range_converted = f"{currency_code} {min_converted:,.0f}-{max_converted:,.0f} per carat"
        else:
            price_range_converted = price_range_inr
    else:
        price_range_converted = price_range_inr
    
    # Format the suggestion
    alternatives_text = ", ".join(alternatives[:3])  # Show top 3 alternatives
    
    suggestion = f"""
BUDGET-FRIENDLY ALTERNATIVES for {gemstone_name}:
Alternatives: {alternatives_text}
Purpose: {reason}
Price Range: {price_range_converted}
Original: {price_range_inr}
"""
    
    return suggestion


# --- Timezone & Business Hours Functions ---
def get_business_hours_status(customer_timezone_str):
    """
    Check if current time in customer's timezone falls within IST business hours.
    Returns status with information CONVERTED to customer's local timezone.
    """
    try:
        # Get current time in customer's timezone
        customer_tz = pytz_timezone(customer_timezone_str)
        customer_now = dt.now(customer_tz)
        
        # Get current time in IST (business timezone)
        business_tz = pytz_timezone(BUSINESS_TIMEZONE)
        business_now = dt.now(business_tz)
        
        # Check if current day is a business day
        is_business_day = business_now.weekday() in BUSINESS_DAYS
        
        # Check if current time is within business hours
        current_hour = business_now.hour
        is_business_hours = (BUSINESS_START_HOUR <= current_hour < BUSINESS_END_HOUR)
        
        # Determine status
        is_within_hours = is_business_day and is_business_hours
        
        # Calculate business hours in CUSTOMER'S timezone
        customer_business_hours = get_business_hours_in_customer_tz(customer_tz, business_tz)
        customer_next_open = get_next_business_opening_customer_tz(business_now, customer_tz, business_tz)
        
        return {
            "is_within_business_hours": is_within_hours,
            "customer_local_time": customer_now.strftime("%I:%M %p"),
            "customer_date": customer_now.strftime("%A, %B %d, %Y"),
            "customer_timezone": customer_timezone_str,
            "customer_business_hours": customer_business_hours,
            "customer_next_business_opens": customer_next_open,
            "business_time_ist": business_now.strftime("%I:%M %p IST"),
            "business_date_ist": business_now.strftime("%A, %B %d, %Y"),
            "is_business_day": is_business_day
        }
    except Exception as e:
        logger.error(f"get_business_hours_status() error: {e}")
        return {
            "is_within_business_hours": True,  # Default to True to avoid blocking
            "customer_local_time": "Unknown",
            "customer_date": "Unknown",
            "customer_timezone": customer_timezone_str,
            "customer_business_hours": "Monday-Sunday, 9 AM - 9 PM",
            "customer_next_business_opens": "during business hours",
            "business_time_ist": "Unknown",
            "error": str(e)
        }


def get_business_hours_in_customer_tz(customer_tz, business_tz):
    """
    Convert IST business hours to customer's local timezone.
    Returns a formatted string like "Monday-Sunday, 5:30 AM - 2:30 PM"
    """
    try:
        # Create a sample business day in IST
        sample_date = dt.now(business_tz).replace(hour=int(BUSINESS_START_HOUR), minute=int((BUSINESS_START_HOUR % 1) * 60), second=0, microsecond=0)
        
        # Create start and end times in IST
        start_time_ist = sample_date.replace(hour=int(BUSINESS_START_HOUR), minute=int((BUSINESS_START_HOUR % 1) * 60))
        end_time_ist = sample_date.replace(hour=int(BUSINESS_END_HOUR), minute=int((BUSINESS_END_HOUR % 1) * 60))
        
        # Convert to customer's timezone
        start_time_customer = start_time_ist.astimezone(customer_tz)
        end_time_customer = end_time_ist.astimezone(customer_tz)
        
        # Format the times
        start_str = start_time_customer.strftime("%I:%M %p").lstrip("0")
        end_str = end_time_customer.strftime("%I:%M %p").lstrip("0")
        
        # Handle day changes
        if start_time_customer.date() != end_time_customer.date():
            # Business hours span across days for customer
            return f"Monday-Sunday, {start_str} - {end_str} (next day) your local time"
        else:
            return f"Monday-Sunday, {start_str} - {end_str} your local time"
    except Exception as e:
        logger.error(f"get_business_hours_in_customer_tz() error: {e}")
        return "Monday-Sunday, 9 AM - 9 PM IST"


def get_next_business_opening_customer_tz(business_now, customer_tz, business_tz):
    """
    Calculate when business hours will next open.
    TODAY/TOMORROW is determined by IST (business timezone), NOT customer timezone.
    Time is shown in both IST and customer's local time for convenience.
    """
    try:
        current_hour = business_now.hour
        current_day = business_now.weekday()
        
        # If it's a business day and before end of business hours
        if current_day in BUSINESS_DAYS and current_hour < BUSINESS_END_HOUR:
            if current_hour < BUSINESS_START_HOUR:
                # Before opening TODAY in IST - opens later today
                next_open_ist = business_now.replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)
                next_open_customer = next_open_ist.astimezone(customer_tz)
                
                ist_time_str = next_open_ist.strftime('%I:%M %p').lstrip('0')
                customer_time_str = next_open_customer.strftime('%I:%M %p').lstrip('0')
                
                # Always say "today" because it's today in IST (business timezone)
                return f"today at {ist_time_str} IST ({customer_time_str} your time)"
            else:
                # Currently open
                return "now (currently open)"
        
        # Find next business day (after today in IST)
        days_until_next = 1
        next_day = (current_day + 1) % 7
        
        while next_day not in BUSINESS_DAYS:
            days_until_next += 1
            next_day = (current_day + days_until_next) % 7
        
        # Calculate next opening time in IST
        next_open_ist = business_now + datetime.timedelta(days=days_until_next)
        next_open_ist = next_open_ist.replace(hour=BUSINESS_START_HOUR, minute=0, second=0, microsecond=0)
        
        # Convert to customer timezone for display
        next_open_customer = next_open_ist.astimezone(customer_tz)
        
        # Determine relative day name based on IST, not customer timezone
        ist_today = business_now.date()
        ist_next_open_date = next_open_ist.date()
        days_diff_ist = (ist_next_open_date - ist_today).days
        
        if days_diff_ist == 1:
            day_str = "tomorrow"
        else:
            day_str = next_open_ist.strftime('%A')  # Use IST day name
        
        ist_time_str = next_open_ist.strftime('%I:%M %p').lstrip('0')
        customer_time_str = next_open_customer.strftime('%I:%M %p').lstrip('0')
        
        return f"{day_str} at {ist_time_str} IST ({customer_time_str} your time)"
        
    except Exception as e:
        logger.error(f"get_next_business_opening_customer_tz() error: {e}")
        return "during business hours (Mon-Sun, 9 AM - 9 PM IST)"


def format_business_hours_message(hours_status, is_urgent=False):
    """Format a friendly message about business hours status - tailored to customer's timezone"""
    if hours_status.get("is_within_business_hours"):
        return None  # No message needed, proceed normally
    
    # Outside business hours - show in CUSTOMER'S local time
    customer_time = hours_status.get("customer_local_time", "Unknown")
    customer_next_open = hours_status.get("customer_next_business_opens", "during our business hours")
    customer_hours = hours_status.get("customer_business_hours", "Monday-Sunday, 9 AM - 9 PM your local time")
    
    if is_urgent:
        return (
            f"🕐 Thank you for reaching out! I notice it's currently {customer_time} in your timezone.\n\n"
            f"While I can assist you right now with product information and answer questions, "
            f"our team will be available for direct consultation {customer_next_open}.\n\n"
            f"Feel free to continue, and our expert team will follow up during business hours if needed!"
        )
    else:
        return (
            f"🕐 Thank you for your message! It's currently {customer_time} in your timezone.\n\n"
            f"Our business hours are {customer_hours}.\n"
            f"Our team will be available {customer_next_open}.\n\n"
            f"I can still help you with information right now, or you can expect a response from our team during business hours. How can I assist you?"
        )


