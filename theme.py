"""Palet warna runtime POS Kopi Nako — Modern Minimalist (Warm Stone & Graphite)."""
from kivy.core.window import Window


THEME_MODES = ("light", "dark")
ACCENT_THEMES = {
    "black": "#1E1D1B",
    "cyan": "#165B4C",
    "orange": "#B4532A",
    "blue": "#24528A",
    "purple": "#56457E",
    "red": "#A63636",
}


def _rgba(value):
    value = value.lstrip("#")
    return [
        int(value[index:index + 2], 16) / 255
        for index in (0, 2, 4)
    ] + [1.0]


def _blend(foreground, background, amount):
    return [
        foreground[index] * (1 - amount) + background[index] * amount
        for index in range(3)
    ] + [1.0]


def accent_color(name):
    """Mengembalikan warna preview aksen tanpa mengubah tema aktif."""
    return _rgba(ACCENT_THEMES.get(name, ACCENT_THEMES["black"]))


# Mutable lists keep imported references live when the user switches theme.
BACKGROUND = _rgba("#F6F5F2")
SURFACE = _rgba("#FFFFFF")
SURFACE_ALT = _rgba("#EFECE6")
SIDEBAR_BG = _rgba("#F2F0EC")
TEXT = _rgba("#181715")
TEXT_SECONDARY = _rgba("#57534E")
ON_ACCENT = _rgba("#FFFFFF")
MUTED_TEXT = _rgba("#78716C")
BORDER = _rgba("#E4E1DA")
BORDER_STRONG = _rgba("#C7C2B8")
INPUT = _rgba("#F5F4F0")
ACCENT = _rgba(ACCENT_THEMES["black"])
ACCENT_TEXT = _rgba(ACCENT_THEMES["black"])
ACCENT_DARK = _rgba("#111110")
ACCENT_SOFT = _rgba("#EAE8E3")
ACCENT_ALT = _rgba(ACCENT_THEMES["black"])
SUCCESS = _rgba("#1E7A4C")
SUCCESS_TEXT = _rgba("#186840")
DANGER = _rgba("#C23B3B")
DANGER_TEXT = _rgba("#B42318")
WARNING = _rgba("#B45309")
WARNING_TEXT = _rgba("#9A4406")
INFO = _rgba("#24528A")
RECEIPT_PAPER = _rgba("#FFFFFF")
RECEIPT_TEXT = _rgba("#141413")

# Compatibility aliases used across screens and controllers.
COFFEE = TEXT
BROWN = TEXT_SECONDARY
WHITE = SURFACE
CREAM = SURFACE_ALT
MUTED = MUTED_TEXT
GREEN = SUCCESS
TEAL = ACCENT_TEXT
CORAL = DANGER
PURPLE = ACCENT_ALT
BLUE = INFO
GOLD = WARNING
MINT = SURFACE_ALT
PEACH = SURFACE_ALT
LILAC = SURFACE_ALT
SKY = INPUT

NAV_COLORS = {
    "home": ACCENT,
    "products": ACCENT,
    "cart": ACCENT,
    "reports": ACCENT,
}

# Only destructive confirmations carry semantic red; primary actions use ACCENT.
BUTTON_STYLES = {
    "YA, HAPUS": DANGER,
    "Ya, hapus": DANGER,
}


def _update(target, value):
    target[:] = value


def apply_theme(mode="light", accent="black"):
    """Menerapkan palet aktif (Warm Stone / Graphite) ke seluruh aplikasi."""
    if mode not in THEME_MODES:
        mode = "light"
    if accent not in ACCENT_THEMES:
        accent = "black"

    if mode == "dark":
        background = _rgba("#121211")
        surface = _rgba("#1A1A18")
        surface_alt = _rgba("#242320")
        sidebar_bg = _rgba("#151513")
        text = _rgba("#EDEDEB")
        text_sec = _rgba("#A8A29E")
        muted = _rgba("#8A847D")
        border = _rgba("#2C2A27")
        border_strong = _rgba("#44403B")
        input_color = _rgba("#201F1D")
    else:
        background = _rgba("#F6F5F2")
        surface = _rgba("#FFFFFF")
        surface_alt = _rgba("#EFECE6")
        sidebar_bg = _rgba("#F2F0EC")
        text = _rgba("#181715")
        text_sec = _rgba("#57534E")
        muted = _rgba("#78716C")
        border = _rgba("#E4E1DA")
        border_strong = _rgba("#C7C2B8")
        input_color = _rgba("#F5F4F0")

    if mode == "dark" and accent == "black":
        # Off-white primary action on dark graphite ramp for crisp 12:1 contrast
        chosen_accent = _rgba("#EDEDEB")
        on_accent = _rgba("#141413")
        accent_dark = _rgba("#D6D3CD")
        accent_text = _rgba("#EDEDEB")
        accent_soft = _rgba("#282724")
    else:
        chosen_accent = _rgba(ACCENT_THEMES[accent])
        on_accent = _rgba("#FFFFFF")
        accent_dark = _blend(chosen_accent, _rgba("#000000"), 0.16)
        accent_soft = _blend(chosen_accent, surface, 0.88)
        if mode == "dark":
            accent_text = _blend(chosen_accent, _rgba("#FFFFFF"), 0.48)
        else:
            accent_text = chosen_accent

    if mode == "dark":
        success_text = _rgba("#4CC38A")
        danger_text = _rgba("#E5484D")
        warning_text = _rgba("#F09E38")
    else:
        success_text = _rgba("#186840")
        danger_text = _rgba("#B42318")
        warning_text = _rgba("#9A4406")

    _update(BACKGROUND, background)
    _update(SURFACE, surface)
    _update(SURFACE_ALT, surface_alt)
    _update(SIDEBAR_BG, sidebar_bg)
    _update(TEXT, text)
    _update(TEXT_SECONDARY, text_sec)
    _update(ON_ACCENT, on_accent)
    _update(MUTED_TEXT, muted)
    _update(BORDER, border)
    _update(BORDER_STRONG, border_strong)
    _update(INPUT, input_color)
    _update(ACCENT, chosen_accent)
    _update(ACCENT_TEXT, accent_text)
    _update(ACCENT_DARK, accent_dark)
    _update(ACCENT_SOFT, accent_soft)
    _update(ACCENT_ALT, chosen_accent)
    _update(SUCCESS_TEXT, success_text)
    _update(DANGER_TEXT, danger_text)
    _update(WARNING_TEXT, warning_text)
    _update(RECEIPT_PAPER, _rgba("#FFFFFF"))
    _update(RECEIPT_TEXT, _rgba("#141413"))

    if Window is not None:
        Window.clearcolor = BACKGROUND

    return {"mode": mode, "accent": accent}


apply_theme()
