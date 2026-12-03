"""Konfigurasi tampilan, palet warna dasar, dan data awal POS Kopi Nako."""
from pathlib import Path

try:
    from kivy.config import Config
    Config.set("graphics", "minimum_width", "360")
    Config.set("graphics", "minimum_height", "600")
    from kivy.core.window import Window
except ImportError:
    Window = None

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo_kopi_nako.jpg"
BARCODE_PATH = ASSETS_DIR / "barcode_ewallet.png"
PRODUCT_IMAGE_DIR = ASSETS_DIR / "products"

PRODUCT_IMAGES = {
    "Es Kopi Nako": "es_kopi_nako.jpg",
    "Kopi Susu Gula Aren": "kopi_susu_gula_aren.jpg",
    "Americano": "americano.jpg",
    "Cappuccino": "cappuccino.jpg",
    "Matcha Latte": "matcha_latte.jpg",
    "Cokelat": "cokelat.jpg",
    "Roti Bakar": "roti_bakar.jpg",
    "Pisang Goreng": "pisang_goreng.jpg",
}

if Window is not None:
    Window.title = "POS Kopi Nako"
    if LOGO_PATH.exists():
        Window.icon = str(LOGO_PATH)
    Window.size = (1180, 780)
    Window.clearcolor = (0.965, 0.961, 0.949, 1.0)

# Warm Stone & Espresso neutral tokens (RGBA 0-1)
COFFEE = (0.094, 0.090, 0.082, 1.0)
BROWN = (0.341, 0.325, 0.306, 1.0)
CREAM = (0.937, 0.925, 0.902, 1.0)
WHITE = (1.000, 1.000, 1.000, 1.0)
MUTED = (0.471, 0.443, 0.424, 1.0)
GREEN = (0.118, 0.478, 0.298, 1.0)
TEAL = (0.086, 0.357, 0.298, 1.0)
CORAL = (0.761, 0.231, 0.231, 1.0)
PURPLE = (0.337, 0.271, 0.494, 1.0)
BLUE = (0.141, 0.322, 0.541, 1.0)
GOLD = (0.706, 0.325, 0.035, 1.0)
MINT = (0.925, 0.945, 0.933, 1.0)
PEACH = (0.957, 0.929, 0.902, 1.0)
LILAC = (0.937, 0.929, 0.949, 1.0)
SKY = (0.961, 0.957, 0.941, 1.0)

PASTEL_BY_CATEGORY = {
    "Kopi": (0.945, 0.937, 0.922, 1.0),
    "Non Kopi": (0.929, 0.945, 0.937, 1.0),
    "Makanan": (0.953, 0.937, 0.918, 1.0),
}
ART_BY_CATEGORY = {
    "Kopi": (0.220, 0.196, 0.176, 1.0),
    "Non Kopi": (0.145, 0.345, 0.290, 1.0),
    "Makanan": (0.455, 0.325, 0.220, 1.0),
}
STAT_CARD_COLORS = [WHITE, WHITE, WHITE, WHITE]
NAV_COLORS = {
    "home": COFFEE,
    "products": COFFEE,
    "cart": COFFEE,
    "reports": COFFEE,
}
BUTTON_STYLES = {
    "YA, HAPUS": CORAL,
    "Ya, hapus": CORAL,
}

SEED_PRODUCTS = [
    {"name": "Es Kopi Nako", "category": "Kopi", "price": 18000, "stok": 100},
    {"name": "Kopi Susu Gula Aren", "category": "Kopi", "price": 22000, "stok": 100},
    {"name": "Americano", "category": "Kopi", "price": 16000, "stok": 100},
    {"name": "Cappuccino", "category": "Kopi", "price": 20000, "stok": 100},
    {"name": "Matcha Latte", "category": "Non Kopi", "price": 22000, "stok": 100},
    {"name": "Cokelat", "category": "Non Kopi", "price": 21000, "stok": 100},
    {"name": "Roti Bakar", "category": "Makanan", "price": 15000, "stok": 100},
    {"name": "Pisang Goreng", "category": "Makanan", "price": 14000, "stok": 100},
]

VOUCHER_CODES = {
    "HEMAT10": {
        "type": "percent",
        "value": 10,
        "max_discount": 15000,
        "min_subtotal": 0,
        "label": "Diskon 10% (Maks. Rp 15.000)",
    },
    "NAKO5K": {
        "type": "fixed",
        "value": 5000,
        "max_discount": 5000,
        "min_subtotal": 25000,
        "label": "Potongan Rp 5.000 (Min. Rp 25.000)",
    },
    "KOPI20": {
        "type": "percent",
        "value": 20,
        "max_discount": 20000,
        "min_subtotal": 40000,
        "label": "Diskon 20% (Min. Rp 40.000)",
    },
}

BEST_SELLER_PRODUCTS = frozenset({
    "Es Kopi Nako",
    "Kopi Susu Gula Aren",
    "Matcha Latte",
})
SUGAR_LEVELS = ("Normal Sugar", "Less Sugar", "No Sugar")
ICE_LEVELS = ("Normal Ice", "Less Ice", "Hangat / Hot")
