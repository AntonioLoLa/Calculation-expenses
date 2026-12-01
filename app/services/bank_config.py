"""Bank-specific configurations for keyword matching and categorization.

Each bank has its own keywords and patterns for identifying transactions.
"""

from typing import Any

BANK_CONFIGS: dict[str, dict[str, Any]] = {
    "caixabank": {
        "name": "CaixaBank",
        "income_keywords": [
            "bizum recibido",
            "nomina",
            "nomina (trf)",
            "ingreso",
            "salary",
            "ingreso cajero",
            "traspaso",
            "transferencia",
            "devolucion",
            "ok mobility",
        ],
        "expense_keywords": [
            "bizum enviado",
            "transferencia ent",
            "trf.",
            "trf.internacional",
        ],
        "categories": {
            "rent": ["rent", "alquiler", "hipoteca"],
            "groceries": [
                "supermarket",
                "grocery",
                "mercadona",
                "lidl",
                "carrefour",
                "aldi",
                "alcampo",
                "condis",
                "la tahona",
            ],
            "transport": [
                "uber",
                "cabify",
                "metro",
                "bus",
                "renfe",
                "gasolina",
                "repsol",
                "shell",
                "parking",
                "estacionamiento",
                "peaje",
                "ok mobility",
            ],
            "restaurants": [
                "restaurant",
                "bar",
                "cafe",
                "glovo",
                "just eat",
                "deliveroo",
                "kebab",
                "mcdonalds",
                "mc donald",
                "pizza",
                "burger",
                "burger king",
                "kfc",
                "prince",
                "paris",
                "boheme",
            ],
            "subscriptions": [
                "netflix",
                "spotify",
                "prime",
                "hbo",
                "icloud",
                "apple.com",
                "apple",
                "steam",
                "openai",
                "chatgpt",
            ],
            "utilities": [
                "electric",
                "luz",
                "agua",
                "gas",
                "internet",
                "telefon",
                "vodafone",
                "orange",
                "movistar",
            ],
            "health": [
                "pharmacy",
                "farmacia",
                "doctor",
                "dentist",
                "seguro",
                "hospital",
                "hemadis",
            ],
            "shopping": [
                "amazon",
                "aliexpress",
                "zalando",
                "decathlon",
                "corte ingles",
                "zara",
                "h&m",
                "lefties",
                "nike",
                "adidas",
                "media markt",
                "el corte",
                "dismoda",
            ],
            "entertainment": [
                "cine",
                "cinema",
                "concert",
                "concierto",
                "teatro",
                "musical",
                "hotel",
                "airbnb",
                "viaje",
                "travel",
                "boletos",
                "entradas",
                "palladium",
                "palace",
                "expo",
            ],
            "services": ["peluqueria", "barberia", "salon", "tatuaje", "gym", "fitness", "barber"],
            "clothing": ["ropa", "clothing", "vestido", "zapatos", "shoes"],
        },
    },
    "bbva": {
        "name": "BBVA",
        "income_keywords": [
            "transferencia recibida",
            "traspaso recibido",
            "nomina",
            "ingreso",
            "bizum recibido",
        ],
        "expense_keywords": [
            "transferencia emitida",
            "traspaso emitido",
            "bizum enviado",
        ],
        "categories": {
            "rent": ["alquiler", "hipoteca", "rent"],
            "groceries": ["supermercado", "mercadona", "carrefour", "lidl", "aldi"],
            "transport": ["gasolina", "combustible", "uber", "taxi", "autobús", "renfe"],
            "restaurants": ["restaurante", "bar", "café", "comida"],
            "subscriptions": ["suscripción", "netflix", "spotify"],
            "utilities": ["luz", "agua", "gas", "teléfono"],
            "health": ["farmacia", "médico", "dentista"],
            "shopping": ["compra", "tienda"],
            "entertainment": ["ocio", "entretenimiento"],
            "services": ["servicios"],
        },
    },
    "santander": {
        "name": "Santander",
        "income_keywords": [
            "abono",
            "ingreso",
            "nomina",
            "bizum",
        ],
        "expense_keywords": [
            "cargo",
            "pago",
            "transferencia",
        ],
        "categories": {
            "rent": ["alquiler", "hipoteca"],
            "groceries": ["supermercado", "mercadona"],
            "transport": ["gasolina", "taxi"],
            "restaurants": ["restaurante", "bar"],
            "subscriptions": ["suscripción"],
            "utilities": ["luz", "agua"],
            "health": ["farmacia"],
            "shopping": ["compra"],
            "entertainment": ["ocio"],
            "services": ["servicios"],
        },
    },
    "ing": {
        "name": "ING",
        "income_keywords": [
            "ingreso",
            "nómina",
            "transferencia recibida",
        ],
        "expense_keywords": [
            "pago",
            "transferencia emitida",
            "compra",
        ],
        "categories": {
            "rent": ["alquiler"],
            "groceries": ["supermercado"],
            "transport": ["gasolina"],
            "restaurants": ["restaurante"],
            "subscriptions": ["suscripción"],
            "utilities": ["servicios"],
            "health": ["farmacia"],
            "shopping": ["tienda"],
            "entertainment": ["ocio"],
            "services": ["servicios"],
        },
    },
    "generic": {
        "name": "Genérico",
        "income_keywords": [
            "ingreso",
            "recibido",
            "transfer",
            "nomina",
            "nómina",
            "salary",
            "payroll",
            "refund",
        ],
        "expense_keywords": [
            "pago",
            "cargo",
            "enviado",
        ],
        # "categories" is filled in below from the CaixaBank rules plus English terms.
    },
}


def get_bank_config(bank_key: str) -> dict[str, Any]:
    """Get configuration for a specific bank."""
    return BANK_CONFIGS.get(bank_key, BANK_CONFIGS["generic"])


def get_available_banks() -> list[tuple[str, str]]:
    """Return list of (key, name) tuples for all available banks."""
    return [(key, str(config["name"])) for key, config in BANK_CONFIGS.items()]


# The generic parser handles any bank, so it gets the broadest (ES + EN) category rules.
_GENERIC_EXTRA = {
    "rent": ["rent", "mortgage"],
    "groceries": ["mercado", "supermercado", "supermarket"],
    "transport": ["transporte", "taxi", "fuel", "train"],
    "restaurants": ["restaurante", "comida", "coffee"],
    "subscriptions": ["suscripción", "subscription"],
    "health": ["salud", "medical"],
    "shopping": ["compras", "tienda", "shop"],
    "entertainment": ["ocio"],
}
BANK_CONFIGS["generic"]["categories"] = {
    category: [*keywords, *_GENERIC_EXTRA.get(category, [])]
    for category, keywords in BANK_CONFIGS["caixabank"]["categories"].items()
}
