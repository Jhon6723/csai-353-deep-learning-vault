"""Albion Online game constants."""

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
