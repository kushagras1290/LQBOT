STATIC_PREFILL_MARKERS = {
    "deaddiction", "remove negativity",
    "advancement in fine arts", "luxurious life",
    "self expression", "truthfulness",
    "growth in business", "oratorship",
    "improves financial level", "enthusiasm", "positivity",
    "good health", "success in business", "popularity",
    "courageous behaviour", "improves leadership qualities",
    "financial growth", "professional and academic success",
    "affectionate tendency", "mental stability",
    "stimulates creativity", "intellect",
    "good in litigations", "spiritual growth",
    "provides balance ", "stability",
    "ideal for writers & artists",
    "sudden gain", "growth in politics",
    "good for married life",
    "inspires creativity", "improves health",
    "improves confidence and thinking abilities",
    "luxurious life", "wealth improvement",
    "strengthens determination",
    "growth in speculation", "singing ability",
    "promotes financial & personal growth",
}

BODY_WEIGHT_PATTERNS = [
    r'\d+\s*kg\b',
    r'\d+\s*kilograms?\b',
    r'\d+\s*kgs?\b',
    r'\d+\s*pounds?\b',
    r'\d+\s*lbs?\b',
]

HINGLISH_WORDS = {
    'kya', 'hai', 'hain', 'ka', 'ki', 'ke', 'ko', 'se', 'me', 'mein', 'par', 'pe',
    'aur', 'ya', 'nahi', 'nahin', 'nai', 'haan', 'ha', 'ji', 'kaise', 'kaisa', 'kaisi',
    'kab', 'kahan', 'kahaan', 'kyun', 'kyu', 'kyunki', 'kyuki',
    'chahiye', 'chaiye', 'chahte', 'chahta', 'chahti', 'ho', 'hu', 'hoon', 'hoga', 'hogi',
    'tha', 'thi', 'the', 'thii', 'acha', 'accha', 'achha',
    'aap', 'apka', 'apki', 'apke', 'mujhe', 'mere', 'mera', 'meri', 'humko', 'hamara',
    'kitna', 'kitni', 'kitne', 'jitna', 'jitni', 'jitne', 'thoda', 'thodi', 'jyada', 'zyada',
    'kaunsa', 'kaunsi', 'kaunse', 'kaun',
    'theek', 'thik', 'sahi', 'galat', 'bahut', 'bohat', 'bilkul', 'ekdum',
}

BUDGET_CONCERN_KEYWORDS = [
    'kam', 'zyada', 'jyada', 'expensive', 'costly', 'pricey', 'affordable',
    'cheap', 'cheaper', 'thoda kam', 'bahut zyada', 'beyond budget',
    'out of budget', 'cant afford', "can't afford", 'too much', 'too high',
    'nahi hoga', 'nhi hoga',
]

CORRECTION_INTENT_KEYWORDS = [
    'actually', 'no wait', 'wait no', 'i meant', 'correction',
    'sorry i mean', 'no i mean', 'i mean', 'nahi', 'nahin',
    'galat', 'wrong', 'mistake', 'change', 'update',
]

SUPPORT_KEYWORDS = [
    'refund', 'return my order', 'return my stone', 'complaint',
    'fraud', 'fake stone', 'fake gemstone', 'scam', 'defective',
    'broken stone', 'damaged stone', 'order issue', 'delivery problem',
    'already bought', 'already purchased', 'received wrong',
    'not delivered', 'certificate issue', 'certificate fake',
    'want my money back', 'cancel my order', 'wrong product',
    'not as described', 'poor quality received',
]

PRODUCT_QUESTION_PHRASES = [
    'can', 'help with', 'benefits', 'properties', 'how to wear',
    'which stone', 'what stone', 'sleep problems', 'stress',
    'addiction', 'rashi', 'zodiac', 'price', 'looking for',
    'want to buy', 'interested in',
]

SELLING_KEYWORDS = [
    # Direct English — explicit sell intent
    'want to sell', 'wanna sell', 'i am selling', 'i need to sell',
    'looking to sell', 'trying to sell', 'interested in selling',
    'sell my', 'selling my', 'sell this stone', 'sell this gem',
    'sell these stones', 'sell these gems', 'sell some stones',
    'buy from me', 'purchase from me', 'buy my', 'purchase my',

    # Ownership signals with offer context
    'i have a stone', 'i have some stones', 'i have a gem', 'i have some gems',
    'i have a ruby', 'i have a sapphire', 'i have an emerald', 'i have a diamond',
    'i have a pearl', 'i have a coral', 'i have a topaz', 'i have an opal',
    'i have a gemstone', 'i have gemstones', 'i own a stone', 'i own some stones',
    'i own a gemstone', 'i own gemstones', 'i have inherited', 'inherited gemstone',
    'inherited stone', 'inherited gem',

    # Offer / availability phrasing
    'stone available', 'stones available', 'gem available', 'gems available',
    'gemstone available', 'available for sale', 'looking for a buyer',
    'need a buyer', 'find a buyer', 'want to dispose', 'want to liquidate',
    'get rid of', 'stone for sale', 'gems for sale', 'gemstone for sale',
    'i have stock', 'stock available', 'i have lot', 'i have lots',
    'stones to offer', 'gems to offer', 'gemstones to offer',

    # Hindi / Hinglish
    'bechna hai', 'bechna chahta', 'bechna chahti', 'bech dena',
    'bikri karna', 'bikri', 'mera panna', 'mera neelam', 'mera manik',
    'mera pukhraj', 'mera ratan', 'mera ratna', 'mere paas stone hai',
    'mere paas gems hai', 'kharid lo', 'khareed lo', 'le lo mujhse',
    'mujhse kharido', 'main bech raha', 'main bech rahi',
]

SUPPLIER_KEYWORDS = [
    'supplier', 'supply', 'supplying', 'wholesale', 'wholesaler',
    'manufacturer', 'vendor', 'distributor', 'bulk seller',
    'i am supplier', 'we are supplier', 'we supply', 'i supply',
]

SARCASM_MARKERS = ['haha', 'hehe', 'lol', 'lmao', 'yeah right', 'sure sure']
