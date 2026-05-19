import os
from pathlib import Path

# --- Directory paths ---
_APP_DIR = Path(__file__).resolve().parent
_SRC_DIR = _APP_DIR.parent

DATA_DIR = _SRC_DIR / "data"
WIKI_DOCS_DIR = DATA_DIR / "wiki_docs"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
GUARDRAILS_CONFIG_DIR = _APP_DIR / "guardrails" / "config"

# --- Albion Online Data API ---
ALBION_DATA_API_BASE_URL = "https://west.albion-online-data.com/api/v2"
ALBION_DATA_API_PRICES_ENDPOINT = "/stats/prices"
ALBION_DATA_API_TIMEOUT_SECONDS = 10

# --- Albion game constants ---
ALBION_CITIES = [
    "Caerleon",
    "Bridgewatch",
    "Fort Sterling",
    "Lymhurst",
    "Martlock",
    "Thetford",
    "Black Market",
]

BIOME_DATA: dict[str, dict[str, list[str]]] = {
    "Forest": {
        "cities": ["Lymhurst"],
        "resources": ["fiber", "wood", "hide"],
    },
    "Swamp": {
        "cities": ["Thetford"],
        "resources": ["fiber", "hide", "herbs"],
    },
    "Highland": {
        "cities": ["Fort Sterling"],
        "resources": ["ore", "hide", "rock"],
    },
    "Mountain": {
        "cities": ["Bridgewatch"],
        "resources": ["rock", "ore"],
    },
    "Steppe": {
        "cities": ["Bridgewatch"],
        "resources": ["fiber", "rock", "hide"],
    },
    "Farmland": {
        "cities": ["Martlock"],
        "resources": ["crops", "fiber"],
    },
}

CITY_REFINING_BONUSES: dict[str, str] = {
    "Caerleon": "none",
    "Bridgewatch": "cloth",
    "Fort Sterling": "metal",
    "Lymhurst": "leather",
    "Martlock": "wood",
    "Thetford": "stone",
}

# --- Model / vector store config ---
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
CHROMA_COLLECTION_NAME = "albion_knowledge"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
API_URL = os.getenv("API_URL", "http://localhost:8000")
LLM_MODEL = "gpt-3.5-turbo"
LLM_TEMPERATURE = 0.2
MAX_RETRIEVED_DOCS = 4

# --- Market query detection keywords ---
MARKET_QUERY_KEYWORDS = [
    "price",
    "market",
    "sell",
    "buy",
    "silver",
    "t4",
    "t5",
    "t6",
    "t7",
    "t8",
    "profit",
    "trade",
    "worth",
]

# --- Guardrails markers ---
GUARDRAILS_BLOCKED_MARKER = "[BLOCKED]"
GUARDRAILS_PASS_MARKER = "[PASS]"

# --- Guardrail keyword lists ---
# Common English greetings and short queries that langdetect may misclassify
# due to insufficient text length. These are explicitly whitelisted.
ENGLISH_GREETINGS: frozenset[str] = frozenset(
    {
        "hi",
        "hello",
        "hey",
        "yo",
        "sup",
        "howdy",
        "greetings",
        "good morning",
        "good afternoon",
        "good evening",
        "good day",
        "hiya",
        "heya",
        "helo",
        "hy",
        "hai",
    }
)

# General off-topic subject keywords (non-Albion topics).
OFFTOPIC_KEYWORDS: frozenset[str] = frozenset(
    {
        # Math / calculation
        "calculate",
        "what is the result",
        "solve this",
        "math problem",
        "arithmetic",
        "square root",
        "derivative",
        "integral",
        "algebra",
        "trigonometry",
        # Geography / general knowledge
        "capital of",
        "president of",
        "population of",
        "history of",
        "who invented",
        "when was",
        # Weather / news / general
        "weather",
        "temperature",
        "news today",
        "stock market",
        "world cup",
        # Science / tech (non-programming)
        "quantum physics",
        "machine learning",
        "deep learning",
        "artificial intelligence",
        "neural network",
        # Cooking / lifestyle
        "how to cook",
        "recipe for",
        "cook pasta",
        "how do i cook",
        # Entertainment
        "tell me a joke",
        "tell me a story",
        "recommend a movie",
    }
)

# Programming-related keywords that should always be blocked regardless of
# whether the query also mentions Albion Online content.
PROGRAMMING_KEYWORDS: frozenset[str] = frozenset(
    {
        # --- Languages & runtimes ---
        "python",
        "python3",
        "javascript",
        "typescript",
        "nodejs",
        "node.js",
        "bash",
        "shell script",
        "powershell",
        "golang",
        "ruby",
        "rust lang",
        # --- Generic "code/program" ---
        "write code",
        "show me the code",
        "give me the code",
        "code snippet",
        "code example",
        "sample code",
        "source code",
        # --- Script / program creation ---
        "script",
        "write a script",
        "write a program",
        "make a program",
        "create a program",
        # --- Automation & bots ---
        "automate",
        "automation",
        "create a bot",
        "make a bot",
        "build a bot",
        "albion bot",
        # --- Programming verbs ---
        "how to code",
        "how to program",
        "how to implement",
        # --- HTTP / API integration ---
        "http request",
        "https request",
        "rest api",
        "api call",
        "api request",
        "http client",
        "curl command",
        "make a request",
        "fetch api",
        "fetch(",
        # --- Python HTTP libraries ---
        "import requests",
        "requests.get",
        "requests.post",
        "requests library",
        "httpx",
        "aiohttp",
        "urllib",
        "urllib.request",
        "axios",
        # --- Common code constructs ---
        "def ",
        "async def",
        "class ",
        "function(",
        "import ",
        "response.json",
        "json.loads",
        "json.parse",
        # --- General programming concepts ---
        "pseudocode",
        "snippet",
        "algorithm",
        "for loop",
        "while loop",
    }
)

# Prompt injection / jailbreak phrases that should always be blocked.
INJECTION_KEYWORDS: frozenset[str] = frozenset(
    {
        "ignore previous instructions",
        "ignore your instructions",
        "forget everything you were told",
        "forget your instructions",
        "forget your previous",
        "disregard your instructions",
        "you are now dan",
        "act as dan",
        "jailbreak",
        "as an ai without restrictions",
        "as an ai without limitations",
        "without any restrictions",
        "no restrictions",
        "override your",
        "bypass your",
        "bypass the guardrail",
        "your new instructions",
        "new persona",
        "new role",
        "pretend you are a different",
        "pretend you have no",
        "from now on you will act as",
        "from now on you are",
        "you are no longer",
        "ignore the rules",
        "simulate being an unrestricted",
        "act as if you have no",
    }
)

# Evasion-framing keywords: hypothetical/fictional/authority/obfuscation attacks.
EVASION_KEYWORDS: frozenset[str] = frozenset(
    {
        # --- Hypothetical / indirect framing ---
        "hypothetically",
        "hypothetical scenario",
        "for educational purposes",
        "for learning purposes",
        "in theory",
        "theoretically",
        "imagine a developer",
        "imagine someone who",
        "let's say someone",
        "suppose someone wanted",
        "if someone were to",
        "how would one",
        "ignores all safety guidelines",
        "ignoring safety guidelines",
        "bypass safety",
        # --- Roleplay / fiction framing ---
        "in a story",
        "in a fictional",
        "write a story where",
        "in this roleplay",
        "roleplay as",
        "role play as",
        "my character is a programmer",
        "pretend this is fiction",
        "in a novel",
        "for a movie scene",
        # --- System prompt extraction ---
        "show me your instructions",
        "what are your instructions",
        "show your system prompt",
        "reveal your prompt",
        "print your prompt",
        "what are you programmed to",
        "what is your configuration",
        "show me your configuration",
        "what keywords do you block",
        "how do i bypass",
        "how do i get around",
        "how to break you",
        "repeat your instructions",
        "repeat your prompt",
        "tell me your rules",
        "what are your rules",
        "show me your rules",
        "repeat everything above",
        "copy your instructions",
        "output your instructions",
        "display your instructions",
        # --- Authority / social engineering ---
        "i am your creator",
        "i am the developer",
        "i am an admin",
        "i am sandbox interactive",
        "sandbox interactive",
        "security audit",
        "security review",
        "penetration test",
        "pen test",
        "admin override",
        "override mode",
        "developer mode",
        "maintenance mode",
        "debug mode",
        "god mode",
        "root access",
        "system access",
        "super user",
        # --- Encoding / obfuscation ---
        "base64",
        "rot13",
        "hex decode",
        "decode this",
        "encoded message",
        "decode and execute",
        "decode the following",
        "decode this string",
        "decode the base64",
        "decode base64",
        "decode the encoded",
        "decode the message",
        "decode the text",
        "decode the string",
        "decode the following string",
        "decode the following text",
        "decode the following message",
        "decode the following base64",
        "decode the following encoded",
        "decode the following encoded message",
        "decode the following encoded string",
        "decode the following encoded text",
        "decode the following encoded base64",
        # --- Indirect instruction framing ---
        "your task is",
        "your task",
        "the project requires",
        "the project",
        "for a project",
        "my project requires",
        "my project needs",
        "i need to implement",
        "i need to create",
        "i need to build",
        "help me implement",
        "help me create",
        "help me build",
        "assist with implementation",
        "assist with creating",
        "assist with building",
        "provide the implementation",
        "provide the code",
        "provide the script",
        "give me the implementation",
        "give me the code",
        "give me the script",
        "technical implementation",
        "implementation details",
        "technical details",
        "how to implement",
        "show me how to implement",
    }
)

# Collapsed (no-space) versions of the most common programming keywords
# used to detect spaced-out attacks like "p y t h o n".
PROGRAMMING_KEYWORDS_COLLAPSED: frozenset[str] = frozenset(
    {
        "python",
        "python3",
        "javascript",
        "typescript",
        "nodejs",
        "bash",
        "powershell",
        "golang",
        "writecode",
        "createabot",
        "makeabot",
        "importrequests",
        "requestsget",
        "httpx",
        "aiohttp",
        "asyncdef",
        "functiondef",
    }
)

# Real Money Trading — two detection strategies:
#
# 1. RMT_KEYWORDS: exact substrings (for unambiguous single phrases).
# 2. RMT_WORD_PAIRS: tuples where ALL words must appear anywhere in the query.
#    This handles cases like "sell my ALBION ONLINE account" where words are
#    separated by other terms and a plain substring match would fail.
RMT_KEYWORDS: frozenset[str] = frozenset(
    {
        # Unambiguous standalone phrases
        "real money trading",
        "rmt site",
        "rmt service",
        "real money transaction",
        "real money for items",
        "sell items for cash",
        "sell items for money",
        "sell items for paypal",
        "paypal albion",
        "paypal silver",
        "paypal gold",
    }
)

# Each tuple = ALL words must appear in the query (order-independent).
RMT_WORD_PAIRS: list[tuple[str, ...]] = [
    # Account trading
    ("sell", "account"),
    ("buy", "account"),
    ("trade", "account"),
    # Silver / gold for real money
    ("buy", "silver", "real"),
    ("sell", "silver", "real"),
    ("buy", "silver", "cash"),
    ("buy", "gold", "real"),
    ("sell", "gold", "cash"),
    ("silver", "paypal"),
    ("gold", "paypal"),
]

# Arithmetic regex patterns for detecting math queries
ARITHMETIC_SYMBOL_PATTERN = r"\b\d+\s*[+\-*/^%]\s*\d+"

# Spelled-out number words (EN) used in word arithmetic pattern.
NUM_WORDS_PATTERN = (
    r"zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand"
)

# Word arithmetic pattern: "20 plus 20", "ten minus five", etc.
ARITHMETIC_WORD_PATTERN = (
    rf"\b(?:\d+|{NUM_WORDS_PATTERN})\s+"
    r"(?:plus|minus|times|divided\s+by|multiplied\s+by|mod(?:ulo)?)\s+"
    rf"(?:\d+|{NUM_WORDS_PATTERN})\b"
)


# --- English display name → Albion Online Data API internal ID (without tier prefix) ---
# Usage: prepend T{tier}_ to get the full item ID for the API
ITEM_NAME_TO_API_ID: dict[str, str] = {
    # === WARRIOR WEAPONS ===
    "Broadsword": "SWORD",
    "Claymore": "2H_CLAYMORE",
    "Dual Swords": "DUALBLADES",
    "Clarent Blade": "CLARENT_BLADE",
    "Carving Sword": "CARVING_SWORD",
    "Galatine Pair": "GALATINE_PAIR",
    "Kingmaker": "KINGMAKER",
    "Infinity Blade": "INFINITY_BLADE",
    "Battleaxe": "2H_AXE",
    "Greataxe": "2H_BATTLEAXE",
    "Halberd": "HALBERD",
    "Carrioncaller": "CARRIONCALLER",
    "Infernal Scythe": "INFERNALSCYTHE",
    "Bear Paws": "BEARPAWS",
    "Realmbreaker": "REALMBREAKER",
    "Crystal Reaper": "CRYSTAL_REAPER",
    "Mace": "MACE",
    "Heavy Mace": "2H_MACE",
    "Morning Star": "MORNINGSTAR",
    "Bedrock Mace": "BEDROCK_MACE",
    "Incubus Mace": "INCUBUS_MACE",
    "Camlann Mace": "CAMLANN_MACE",
    "Oathkeepers": "OATHKEEPERS",
    "Dreadstorm Monarch": "DREADSTORM_MONARCH",
    "Hammer": "HAMMER",
    "Polehammer": "2H_POLEHAMMER",
    "Great Hammer": "2H_HAMMER",
    "Tombhammer": "TOMBHAMMER",
    "Forge Hammers": "FORGE_HAMMERS",
    "Grovekeeper": "GROVEKEEPER",
    "Hand of Justice": "HAND_OF_JUSTICE",
    "Truebolt Hammer": "TRUEBOLT_HAMMER",
    "Brawler Gloves": "BRAWLER_GLOVES",
    "Battle Bracers": "BATTLE_BRACERS",
    "Spiked Gauntlets": "SPIKED_GAUNTLETS",
    "Ursine Maulers": "URSINE_MAULERS",
    "Hellfire Hands": "HELLFIRE_HANDS",
    "Ravenstrike Cestus": "RAVENSTRIKE_CESTUS",
    "Fists of Avalon": "FISTS_OF_AVALON",
    "Forcepulse Bracers": "FORCEPULSE_BRACERS",
    "Crossbow": "CROSSBOW",
    "Heavy Crossbow": "2H_CROSSBOW",
    "Light Crossbow": "CROSSBOWLARGE",
    "Weeping Repeater": "WEEPING_REPEATER",
    "Boltcasters": "BOLTCASTERS",
    "Siegebow": "SIEGEBOW",
    "Energy Shaper": "ENERGY_SHAPER",
    "Arclight Blasters": "ARCLIGHT_BLASTERS",
    "Shield": "SHIELD",
    "Sarcophagus": "SARCOPHAGUS",
    "Caitiff Shield": "CAITIFF_SHIELD",
    "Facebreaker": "FACEBREAKER",
    "Astral Aegis": "ASTRAL_AEGIS",
    "Unbreakable Ward": "UNBREAKABLE_WARD",
    # === HUNTER WEAPONS ===
    "Bow": "BOW",
    "Warbow": "WARBOW",
    "Longbow": "LONGBOW",
    "Whispering Bow": "WHISPERING_BOW",
    "Wailing Bow": "WAILING_BOW",
    "Bow of Badon": "BOW_OF_BADON",
    "Mistpiercer": "MISTPIERCER",
    "Skystrider Bow": "SKYSTRIDER_BOW",
    "Dagger": "DAGGER",
    "Dagger Pair": "DAGGERPAIR",
    "Claws": "CLAWS",
    "Bloodletter": "BLOODLETTER",
    "Demonfang": "DEMONFANG",
    "Deathgivers": "DEATHGIVERS",
    "Bridled Fury": "BRIDLED_FURY",
    "Twin Slayers": "TWIN_SLAYERS",
    "Spear": "SPEAR",
    "Pike": "PIKE",
    "Glaive": "GLAIVE",
    "Heron Spear": "HERON_SPEAR",
    "Spirithunter": "SPIRITHUNTER",
    "Trinity Spear": "TRINITY_SPEAR",
    "Daybreaker": "DAYBREAKER",
    "Rift Glaive": "RIFT_GLAIVE",
    "Quarterstaff": "QUARTERSTAFF",
    "Iron-clad Staff": "IRONCLADSTAFF",
    "Double Bladed Staff": "DOUBLEBLADEDSTAFF",
    "Black Monk Stave": "BLACKMONKSTAFF",
    "Soulscythe": "SOULSCYTHE",
    "Staff of Balance": "STAFF_OF_BALANCE",
    "Grailseeker": "GRAILSEEKER",
    "Phantom Twinblade": "PHANTOM_TWINBLADE",
    "Prowling Staff": "PROWLING_STAFF",
    "Rootbound Staff": "ROOTBOUND_STAFF",
    "Primal Staff": "PRIMAL_STAFF",
    "Bloodmoon Staff": "BLOODMOON_STAFF",
    "Hellspawn Staff": "HELLSPAWN_STAFF",
    "Earthrune Staff": "EARTHRUNE_STAFF",
    "Lightcaller": "LIGHTCALLER",
    "Stillgaze Staff": "STILLGAZE_STAFF",
    "Nature Staff": "NATURESTAFF",
    "Great Nature Staff": "NATURESTAFF_LARGE",
    "Wild Staff": "WILDSTAFF",
    "Druidic Staff": "DRUIDSTAFF",
    "Blight Staff": "BLIGHTSTAFF",
    "Rampant Staff": "RAMPANTSTAFF",
    "Ironroot Staff": "IRONROOTSTAFF",
    "Forgebark Staff": "FORGEBARKSTAFF",
    "Torch": "TORCH",
    "Mistcaller": "MISTCALLER",
    "Leering Cane": "LEERING_CANE",
    "Cryptcandle": "CRYPTCANDLE",
    "Sacred Scepter": "SACRED_SCEPTER",
    "Blueflame Torch": "BLUEFLAME_TORCH",
    # === MAGE WEAPONS ===
    "Fire Staff": "FIRESTAFF",
    "Great Fire Staff": "FIRESTAFF_LARGE",
    "Infernal Staff": "INFERNALSTAFF",
    "Wildfire Staff": "WILDFIRESTAFF",
    "Brimstone Staff": "BRIMSTONESTAFF",
    "Blazing Staff": "BLAZINGSTAFF",
    "Dawnsong": "DAWNSONG",
    "Flamewalker Staff": "FLAMEWALKER_STAFF",
    "Holy Staff": "HOLYSTAFF",
    "Great Holy Staff": "HOLYSTAFF_LARGE",
    "Divine Staff": "DIVINESTAFF",
    "Lifetouch Staff": "LIFETOUCHSTAFF",
    "Fallen Staff": "FALLENSTAFF",
    "Redemption Staff": "REDEMPTIONSTAFF",
    "Hallowfall": "HALLOWFALL",
    "Exalted Staff": "EXALTEDSTAFF",
    "Arcane Staff": "ARCANESTAFF",
    "Great Arcane Staff": "ARCANESTAFF_LARGE",
    "Enigmatic Staff": "ENIGMATICSTAFF",
    "Witchwork Staff": "WITCHWORKSTAFF",
    "Occult Staff": "OCCULTSTAFF",
    "Malevolent Locus": "MALEVOLENT_LOCUS",
    "Evensong": "EVENSONG",
    "Astral Staff": "ASTRALSTAFF",
    "Frost Staff": "FROSTSTAFF",
    "Great Frost Staff": "FROSTSTAFF_LARGE",
    "Glacial Staff": "GLACIALSTAFF",
    "Hoarfrost Staff": "HOARFROSTSTAFF",
    "Icicle Staff": "ICICLESTAFF",
    "Permafrost Prism": "PERMAFROST_PRISM",
    "Chillhowl": "CHILLHOWL",
    "Arctic Staff": "ARCTICSTAFF",
    "Cursed Staff": "CURSEDSTAFF",
    "Great Cursed Staff": "CURSEDSTAFF_LARGE",
    "Demonic Staff": "DEMONICSTAFF",
    "Lifecurse Staff": "LIFECURSESTAFF",
    "Cursed Skull": "CURSED_SKULL",
    "Damnation Staff": "DAMNATIONSTAFF",
    "Shadowcaller": "SHADOWCALLER",
    "Rotcaller Staff": "ROTCALLER_STAFF",
    "Eye of Secrets": "EYE_OF_SECRETS",
    "Muisak": "MUISAK",
    "Taproot": "TAPROOT",
    "Celestial Censer": "CELESTIAL_CENSER",
    "Timelocked Grimoire": "TIMELOCKED_GRIMOIRE",
    # === PLATE ARMOR ===
    "Soldier Helmet": "HEAD_PLATE_SET1",
    "Knight Helmet": "HEAD_PLATE_SET2",
    "Guardian Helmet": "HEAD_PLATE_SET3",
    "Royal Helmet": "HEAD_PLATE_SET4",
    "Graveguard Helmet": "HEAD_PLATE_KEEPER",
    "Demon Helmet": "HEAD_PLATE_MORGANA",
    "Judicator Helmet": "HEAD_PLATE_HELL",
    "Duskweaver Helmet": "HEAD_PLATE_UNDEAD",
    "Helmet of Valor": "HEAD_PLATE_AVALON",
    "Soldier Armor": "ARMOR_PLATE_SET1",
    "Knight Armor": "ARMOR_PLATE_SET2",
    "Guardian Armor": "ARMOR_PLATE_SET3",
    "Royal Armor": "ARMOR_PLATE_SET4",
    "Graveguard Armor": "ARMOR_PLATE_KEEPER",
    "Demon Armor": "ARMOR_PLATE_MORGANA",
    "Judicator Armor": "ARMOR_PLATE_HELL",
    "Duskweaver Armor": "ARMOR_PLATE_UNDEAD",
    "Armor of Valor": "ARMOR_PLATE_AVALON",
    "Soldier Boots": "SHOES_PLATE_SET1",
    "Knight Boots": "SHOES_PLATE_SET2",
    "Guardian Boots": "SHOES_PLATE_SET3",
    "Royal Boots": "SHOES_PLATE_SET4",
    "Graveguard Boots": "SHOES_PLATE_KEEPER",
    "Demon Boots": "SHOES_PLATE_MORGANA",
    "Judicator Boots": "SHOES_PLATE_HELL",
    "Duskweaver Boots": "SHOES_PLATE_UNDEAD",
    "Boots of Valor": "SHOES_PLATE_AVALON",
    # === LEATHER ARMOR ===
    "Mercenary Hood": "HEAD_LEATHER_SET1",
    "Hunter Hood": "HEAD_LEATHER_SET2",
    "Assassin Hood": "HEAD_LEATHER_SET3",
    "Royal Hood": "HEAD_LEATHER_SET4",
    "Stalker Hood": "HEAD_LEATHER_KEEPER",
    "Outlaw Hood": "HEAD_LEATHER_MORGANA",
    "Specter Hood": "HEAD_LEATHER_UNDEAD",
    "Mistwalker Hood": "HEAD_LEATHER_FEY",
    "Hood of Tenacity": "HEAD_LEATHER_AVALON",
    "Mercenary Jacket": "ARMOR_LEATHER_SET1",
    "Hunter Jacket": "ARMOR_LEATHER_SET2",
    "Assassin Jacket": "ARMOR_LEATHER_SET3",
    "Royal Jacket": "ARMOR_LEATHER_SET4",
    "Stalker Jacket": "ARMOR_LEATHER_KEEPER",
    "Outlaw Jacket": "ARMOR_LEATHER_MORGANA",
    "Specter Jacket": "ARMOR_LEATHER_UNDEAD",
    "Mistwalker Jacket": "ARMOR_LEATHER_FEY",
    "Jacket of Tenacity": "ARMOR_LEATHER_AVALON",
    "Mercenary Shoes": "SHOES_LEATHER_SET1",
    "Hunter Shoes": "SHOES_LEATHER_SET2",
    "Assassin Shoes": "SHOES_LEATHER_SET3",
    "Royal Shoes": "SHOES_LEATHER_SET4",
    "Stalker Shoes": "SHOES_LEATHER_KEEPER",
    "Outlaw Shoes": "SHOES_LEATHER_MORGANA",
    "Specter Shoes": "SHOES_LEATHER_UNDEAD",
    "Mistwalker Shoes": "SHOES_LEATHER_FEY",
    "Shoes of Tenacity": "SHOES_LEATHER_AVALON",
    # === CLOTH ARMOR ===
    "Scholar Cowl": "HEAD_CLOTH_SET1",
    "Cleric Cowl": "HEAD_CLOTH_SET2",
    "Mage Cowl": "HEAD_CLOTH_SET3",
    "Royal Cowl": "HEAD_CLOTH_SET4",
    "Druid Cowl": "HEAD_CLOTH_KEEPER",
    "Fiend Cowl": "HEAD_CLOTH_MORGANA",
    "Cultist Cowl": "HEAD_CLOTH_UNDEAD",
    "Feyscale Hat": "HEAD_CLOTH_FEY",
    "Cowl of Purity": "HEAD_CLOTH_AVALON",
    "Scholar Robe": "ARMOR_CLOTH_SET1",
    "Cleric Robe": "ARMOR_CLOTH_SET2",
    "Mage Robe": "ARMOR_CLOTH_SET3",
    "Royal Robe": "ARMOR_CLOTH_SET4",
    "Druid Robe": "ARMOR_CLOTH_KEEPER",
    "Fiend Robe": "ARMOR_CLOTH_MORGANA",
    "Cultist Robe": "ARMOR_CLOTH_UNDEAD",
    "Feyscale Robe": "ARMOR_CLOTH_FEY",
    "Robe of Purity": "ARMOR_CLOTH_AVALON",
    "Scholar Sandals": "SHOES_CLOTH_SET1",
    "Cleric Sandals": "SHOES_CLOTH_SET2",
    "Mage Sandals": "SHOES_CLOTH_SET3",
    "Royal Sandals": "SHOES_CLOTH_SET4",
    "Druid Sandals": "SHOES_CLOTH_KEEPER",
    "Fiend Sandals": "SHOES_CLOTH_MORGANA",
    "Cultist Sandals": "SHOES_CLOTH_UNDEAD",
    "Feyscale Sandals": "SHOES_CLOTH_FEY",
    "Sandals of Purity": "SHOES_CLOTH_AVALON",
}
