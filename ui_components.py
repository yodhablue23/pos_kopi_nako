"""Komponen antarmuka (UI Components) POS Kopi Nako — Modern Minimalist."""
from pathlib import Path
from kivy.core.text import LabelBase
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.uix.image import Image

from config import ASSETS_DIR
from theme import (
    ACCENT, BORDER, BUTTON_STYLES, COFFEE, CORAL, INPUT, MUTED, ON_ACCENT,
    SURFACE, SURFACE_ALT, TEXT, TEXT_SECONDARY, WHITE,
)


# Register clean system UI font (Regular 400 + Semibold 600) and Monospace for figures
UI_FONT = None
for _reg, _semi in (
    (Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/seguisb.ttf")),
    (Path("/System/Library/Fonts/SFNS.ttf"), Path("/System/Library/Fonts/SFNS.ttf")),
):
    if _reg.exists():
        try:
            LabelBase.register(
                name="SansUI",
                fn_regular=str(_reg),
                fn_bold=str(_semi if _semi.exists() else _reg),
            )
            UI_FONT = "SansUI"
            break
        except Exception:
            pass

MONO_FONT = None
for _mono_reg, _mono_bold in (
    (Path("C:/Windows/Fonts/consola.ttf"), Path("C:/Windows/Fonts/consolab.ttf")),
    (Path("C:/Windows/Fonts/cour.ttf"), Path("C:/Windows/Fonts/courbd.ttf")),
):
    if _mono_reg.exists():
        try:
            LabelBase.register(
                name="MonoUI",
                fn_regular=str(_mono_reg),
                fn_bold=str(_mono_bold if _mono_bold.exists() else _mono_reg),
            )
            MONO_FONT = "MonoUI"
            break
        except Exception:
            pass


# Focused dark graphite ramp for card/EDC checkout modal
PAYMENT_BG = (0.09, 0.09, 0.085, 1)
PAYMENT_SURFACE = (0.13, 0.13, 0.12, 1)
PAYMENT_FIELD = (0.16, 0.16, 0.15, 1)
PAYMENT_BORDER = (0.24, 0.24, 0.22, 1)
PAYMENT_TEXT = (0.95, 0.95, 0.94, 1)
PAYMENT_MUTED = (0.64, 0.63, 0.60, 1)
PAYMENT_BLUE = (0.93, 0.93, 0.91, 1)
PAYMENT_ON_PRIMARY = (0.09, 0.09, 0.085, 1)
PAYMENT_ERROR = (0.90, 0.35, 0.35, 1)


def rp(number):
    """Memformat angka menjadi format mata uang Rupiah (contoh: Rp 18.000)."""
    return "Rp " + f"{int(round(float(number))):,}".replace(",", ".")


def background(widget, color, radius=12, border_color=None, border_width=1.0):
    """Menggambar latar belakang rounded dengan opsi hairline border 1px."""
    rad = dp(radius)
    with widget.canvas.before:
        widget._bg_color = Color(*color)
        shape = RoundedRectangle(
            pos=widget.pos,
            size=widget.size,
            radius=[rad] if rad > 0 else [0],
        )
        outline = None
        if border_color is not None:
            widget._outline_color = Color(*border_color)
            if rad > 0:
                outline = Line(
                    rounded_rectangle=(
                        widget.x, widget.y, widget.width, widget.height, rad
                    ),
                    width=border_width,
                )
            else:
                outline = Line(
                    rectangle=(widget.x, widget.y, widget.width, widget.height),
                    width=border_width,
                )

    def update(*_):
        shape.pos = widget.pos
        shape.size = widget.size
        if outline is not None:
            if rad > 0:
                outline.rounded_rectangle = (
                    widget.x, widget.y, widget.width, widget.height, rad
                )
            else:
                outline.rectangle = (
                    widget.x, widget.y, widget.width, widget.height
                )

    widget.bind(pos=update, size=update)


class Text(Label):
    """Label dengan text-wrap otomatis dan tipografi bersih (Regular / Semibold)."""

    def __init__(self, text="", size=14, color=None,
                 bold=False, align="left", mono=False, **kwargs):
        color = TEXT if color is None else color
        if "font_name" not in kwargs:
            chosen_font = MONO_FONT if (mono and MONO_FONT) else UI_FONT
            if chosen_font:
                kwargs["font_name"] = chosen_font
        super().__init__(
            text=str(text), font_size=dp(size), color=color,
            bold=bold, halign=align, valign="middle", **kwargs
        )
        self.bind(size=self.update_text)
        self.update_text()

    def update_text(self, *_):
        self.text_size = (max(0, self.width), None)


class Card(BoxLayout):
    """Permukaan kontainer datar dengan sudut presisi dan opsi garis tepi 1px."""

    def __init__(self, color=None, radius=12, border_color=None, border_width=1.0, **kwargs):
        color = SURFACE if color is None else color
        super().__init__(**kwargs)
        background(
            self, color, radius=radius,
            border_color=border_color, border_width=border_width,
        )


def metric_badge(
    label, fill_color=None, text_color=None,
    width=52, height=22, font_size=10,
):
    """Tag teks tenang untuk penanda status/kategori tanpa blok warna mencolok."""
    badge = Card(
        orientation="vertical", size_hint=(None, None),
        size=(dp(width), dp(height)),
        padding=[dp(6), 0, dp(6), 0],
        color=SURFACE_ALT if fill_color is None else fill_color,
        radius=6,
    )
    badge.add_widget(Text(
        label, size=font_size, bold=True,
        color=TEXT_SECONDARY if text_color is None else text_color,
        align="center",
    ))
    return badge


def metric_card(
    title, value, note, accent_color=None, badge_label="",
    growth_text="", growth_color=None, color=None, border_color=None,
    height=116, compact=False,
):
    """Kartu angka metrik minimalis: label tenang, angka utama, dan pembanding."""
    pad = [dp(14), dp(12), dp(14), dp(12)] if compact else [dp(20), dp(16), dp(20), dp(16)]
    card = Card(
        orientation="vertical",
        padding=pad,
        spacing=dp(4),
        size_hint_y=None,
        height=dp(height),
        color=SURFACE if color is None else color,
        radius=12,
        border_color=BORDER if border_color is None else border_color,
    )
    card.add_widget(Text(
        title, size=11 if compact else 12, color=MUTED,
        size_hint_y=None, height=dp(18),
    ))
    card.add_widget(Text(
        value, size=20 if compact else 24, bold=True, color=TEXT,
        size_hint_y=None, height=dp(32),
    ))
    ref_line = growth_text if growth_text else note
    ref_color = growth_color if (growth_text and growth_color) else MUTED
    card.add_widget(Text(
        ref_line, size=11, color=ref_color,
        size_hint_y=None, height=dp(18),
    ))
    return card


def payment_surface(**kwargs):
    """Permukaan modal pembayaran EDC/QRIS dengan kontras fokus yang bersih."""
    kwargs.setdefault("orientation", "vertical")
    kwargs.setdefault("padding", [dp(24), dp(20), dp(24), dp(20)])
    kwargs.setdefault("spacing", dp(12))
    kwargs.setdefault("color", PAYMENT_BG)
    kwargs.setdefault("radius", 16)
    kwargs.setdefault("border_color", PAYMENT_BORDER)
    kwargs.setdefault("border_width", 1.0)
    return Card(**kwargs)


def text_input(
    hint_text="", text="", height=40, font_size=13,
    input_filter=None, password=False, **kwargs
):
    """Input teks minimalis dengan garis tepi 1px dan indikator fokus aktif."""
    bg_color = kwargs.pop("background_color", INPUT)
    fg_color = kwargs.pop("foreground_color", TEXT)
    hint_color = kwargs.pop("hint_text_color", MUTED)
    cur_color = kwargs.pop("cursor_color", ACCENT)
    draw_border = kwargs.pop("bordered", bg_color[3] > 0)
    if "font_name" not in kwargs and UI_FONT:
        kwargs["font_name"] = UI_FONT

    v_pad = max(dp(8), (dp(height) - dp(font_size + 6)) / 2)
    field = TextInput(
        hint_text=hint_text,
        text=text,
        password=password,
        multiline=False,
        size_hint_y=None,
        height=dp(height),
        font_size=dp(font_size),
        padding=[dp(12), v_pad, dp(12), v_pad],
        background_normal="",
        background_active="",
        background_color=bg_color,
        foreground_color=fg_color,
        hint_text_color=hint_color,
        cursor_color=cur_color,
        input_filter=input_filter,
        **kwargs
    )

    if draw_border:
        with field.canvas.after:
            field._border_color_instr = Color(*BORDER)
            field._border_line = Line(
                rounded_rectangle=(
                    field.x, field.y, field.width, field.height, dp(6)
                ),
                width=1.0,
            )

        def _sync_border(*_):
            field._border_line.rounded_rectangle = (
                field.x, field.y, field.width, field.height, dp(6)
            )
            field._border_color_instr.rgba = ACCENT if field.focus else BORDER

        field.bind(pos=_sync_border, size=_sync_border, focus=_sync_border)

    return field


def payment_field(
    label, hint_text="", right_widget=None, height=44, font_size=13,
    input_filter=None, password=False, max_length=None, **kwargs
):
    """Label dan input untuk modal pembayaran kartu/EDC."""
    wrapper = BoxLayout(
        orientation="vertical", spacing=dp(6), size_hint_y=None,
        height=dp(height + 22),
    )
    wrapper.add_widget(Text(
        label, size=12, color=PAYMENT_MUTED,
        size_hint_y=None, height=dp(16),
    ))

    field_shell = Card(
        orientation="horizontal", spacing=dp(6), padding=[dp(4), 0, dp(8), 0],
        size_hint=(1, None), height=dp(height),
        color=PAYMENT_FIELD, radius=8, border_color=PAYMENT_BORDER,
    )
    field = text_input(
        hint_text=hint_text,
        height=height,
        font_size=font_size,
        input_filter=input_filter,
        password=password,
        background_color=(0, 0, 0, 0),
        bordered=False,
        foreground_color=PAYMENT_TEXT,
        hint_text_color=PAYMENT_MUTED,
        cursor_color=PAYMENT_TEXT,
        **kwargs,
    )
    if max_length is not None:
        def limit_length(_instance, value):
            if len(value) > max_length:
                field.text = value[:max_length]

        field.bind(text=limit_length)
    field_shell.add_widget(field)
    if right_widget is not None:
        field_shell.add_widget(right_widget)
    wrapper.add_widget(field_shell)
    return wrapper, field


def payment_brand_badges():
    """Logo bank pendukung pada input kartu EDC."""
    badges = GridLayout(
        cols=2, spacing=[dp(4), dp(4)],
        size_hint=(None, 1), width=dp(148),
        padding=[0, dp(4), 0, dp(4)],
    )
    bank_logos = (
        "Bank_Central_Asia.svg.webp",
        "Bank_Mandiri_logo_2016.svg.webp",
        "BANK_BRI_logo.svg.webp",
        "Bank_Negara_Indonesia_logo_(2004).svg.webp",
    )
    for logo_name in bank_logos:
        badge = Card(
            orientation="vertical", padding=dp(3),
            color=WHITE, radius=4,
        )
        badge.add_widget(Image(
            source=str(ASSETS_DIR / logo_name),
            fit_mode="contain",
        ))
        badges.add_widget(badge)
    return badges


def payment_tab(label, callback, active=False, height=38):
    """Tab pemilihan metode pada modal pembayaran."""
    font_kw = {"font_name": UI_FONT} if UI_FONT else {}
    tab = Button(
        text=label,
        size_hint_y=None,
        height=dp(height),
        font_size=dp(13),
        bold=True,
        color=PAYMENT_ON_PRIMARY if active else PAYMENT_MUTED,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        padding=[dp(12), dp(6)],
        **font_kw,
    )
    with tab.canvas.before:
        tab._payment_bg = Color(*(PAYMENT_BLUE if active else PAYMENT_FIELD))
        tab._payment_shape = RoundedRectangle(
            pos=tab.pos, size=tab.size, radius=[dp(8)]
        )

    def update_shape(*_):
        tab._payment_shape.pos = tab.pos
        tab._payment_shape.size = tab.size

    def set_active(is_active):
        tab._payment_active = is_active
        tab._payment_bg.rgba = PAYMENT_BLUE if is_active else PAYMENT_FIELD
        tab.color = PAYMENT_ON_PRIMARY if is_active else PAYMENT_MUTED

    def pressed_state(_instance, state):
        if state == "down":
            fill = PAYMENT_BLUE if tab._payment_active else PAYMENT_FIELD
            tab._payment_bg.rgba = tuple(max(0, value * 0.88) for value in fill[:3]) + (1,)
        else:
            set_active(tab._payment_active)

    tab.set_active = set_active
    tab.bind(pos=update_shape, size=update_shape, state=pressed_state)
    tab.bind(on_release=lambda *_: callback() if callback else None)
    set_active(active)
    return tab


def payment_popup(content, **kwargs):
    """Popup pembayaran bersih tanpa dekorasi bawaan Kivy."""
    popup_options = {
        "title": "",
        "background": "atlas://data/images/defaulttheme/modalview-background",
        "background_color": (0, 0, 0, 0),
        "separator_height": 0,
        "title_size": 0,
        "content": content,
    }
    popup_options.update(kwargs)
    return Popup(**popup_options)


def button(
    label, callback, primary=False, height=40, outline=False,
    outline_color=None, fill_color=None, text_color=None, radius=8,
):
    """Tombol modern minimalis: primary solid aksen, secondary permukaan + hairline 1px."""
    is_destructive_label = str(label).strip().upper() in ("HAPUS", "HAPUS PRODUK")
    is_outline = outline or is_destructive_label

    if is_outline:
        edge_col = outline_color or (CORAL if is_destructive_label else BORDER)
        bg_default = fill_color if fill_color is not None else SURFACE
        bg_pressed = SURFACE_ALT
        text_default = text_color or (CORAL if (outline_color is CORAL or is_destructive_label) else TEXT)
        text_pressed = text_default
        has_border = bg_default[3] > 0 or outline
    elif fill_color is not None:
        bg_default = fill_color
        if fill_color[3] == 0:
            bg_pressed = (0.5, 0.5, 0.5, 0.08)
            has_border = False
        else:
            bg_pressed = tuple(max(0, c * 0.90) for c in fill_color[:3]) + (fill_color[3],)
            has_border = (fill_color is SURFACE or fill_color is WHITE)
        edge_col = BORDER
        text_default = text_color or (ON_ACCENT if primary else TEXT)
        text_pressed = text_default
    elif primary or label in BUTTON_STYLES:
        bg_default = BUTTON_STYLES.get(label, ACCENT)
        bg_pressed = tuple(max(0, c * 0.88) for c in bg_default[:3]) + (bg_default[3],)
        edge_col = bg_default
        text_default = text_color or ON_ACCENT
        text_pressed = text_default
        has_border = False
    else:
        # Quiet secondary button: surface + 1px hairline border
        bg_default = SURFACE
        bg_pressed = SURFACE_ALT
        edge_col = BORDER
        text_default = text_color or TEXT
        text_pressed = TEXT
        has_border = True

    font_kw = {"font_name": UI_FONT} if UI_FONT else {}
    btn = Button(
        text=label,
        size_hint_y=None,
        height=dp(height),
        font_size=dp(13),
        bold=True,
        color=text_default,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        padding=[dp(14), dp(8)],
        **font_kw,
    )

    btn._bg_default = bg_default
    btn._bg_pressed = bg_pressed
    btn._text_default = text_default
    btn._text_pressed = text_pressed
    rad = dp(radius)

    with btn.canvas.before:
        btn._bg_color = Color(*bg_default)
        btn._bg_shape = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[rad])
        if has_border:
            btn._line_color = Color(*edge_col)
            btn._line_shape = Line(
                rounded_rectangle=(btn.x, btn.y, btn.width, btn.height, rad),
                width=1.0,
            )

    def update_shape(*_):
        btn._bg_shape.pos = btn.pos
        btn._bg_shape.size = btn.size
        if has_border and hasattr(btn, "_line_shape"):
            btn._line_shape.rounded_rectangle = (
                btn.pos[0], btn.pos[1], btn.size[0], btn.size[1], rad
            )

    btn.bind(pos=update_shape, size=update_shape)

    def pressed_state(_instance, state):
        if state == "down":
            btn._bg_color.rgba = btn._bg_pressed
            btn.color = btn._text_pressed
        else:
            btn._bg_color.rgba = btn._bg_default
            btn.color = btn._text_default

    btn.bind(state=pressed_state)
    btn.bind(on_release=lambda *_: callback() if callback else None)
    return btn


def status_chip(label, color=None, width=116, height=26):
    """Label status minimalis di atas permukaan netral halus."""
    chip = Card(
        orientation="vertical",
        size_hint=(None, None),
        size=(dp(width), dp(height)),
        padding=[dp(8), 0, dp(8), 0],
        color=SURFACE_ALT,
        radius=6,
        border_color=BORDER,
    )
    chip.add_widget(Text(
        str(label), size=11, bold=True,
        color=TEXT_SECONDARY if color is None else TEXT,
        align="center",
    ))
    return chip


def themed_popup(title, content, **kwargs):
    """Modal bersih dengan permukaan tema aktif dan garis tepi hairline 1px."""
    popup_options = {
        "background": "atlas://data/images/defaulttheme/modalview-background",
        "background_color": SURFACE,
        "title_color": TEXT,
        "separator_color": BORDER,
        "separator_height": dp(1) if title else 0,
        "title_size": dp(16) if title else 0,
    }
    if UI_FONT:
        popup_options["title_font"] = UI_FONT
    popup_options.update(kwargs)
    surface_color = tuple(popup_options["background_color"])
    popup_options["background_color"] = (0, 0, 0, 0)
    popup = Popup(title=title, content=content, **popup_options)

    if surface_color[3] > 0:
        panel = popup.children[0]
        with panel.canvas.before:
            Color(*surface_color)
            panel._surface_shape = RoundedRectangle(
                pos=panel.pos, size=panel.size, radius=[dp(16)]
            )
            Color(*BORDER)
            panel._surface_border = Line(
                rounded_rectangle=(
                    panel.x, panel.y, panel.width, panel.height, dp(16)
                ),
                width=1.0,
            )

        def update_surface(*_):
            panel._surface_shape.pos = panel.pos
            panel._surface_shape.size = panel.size
            panel._surface_border.rounded_rectangle = (
                panel.x, panel.y, panel.width, panel.height, dp(16)
            )

        panel.bind(pos=update_surface, size=update_surface)

    return popup


class Page(Screen):
    """Kelas dasar setiap halaman dengan ritme grid 4px yang lega dan bersih."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            scroll_type=["bars", "content"],
            bar_width=dp(5),
            bar_color=BORDER,
            bar_inactive_color=(0, 0, 0, 0),
        )
        self.content = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            spacing=dp(16),
            padding=[dp(28), dp(24), dp(28), dp(32)],
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.scroll.add_widget(self.content)
        self.add_widget(self.scroll)
        self.bind(width=self._adapt_content_padding)

    def _adapt_content_padding(self, _widget, width):
        h_pad = dp(16 if width < dp(560) else 28)
        v_pad = dp(16 if width < dp(560) else 24)
        self.content.padding = [h_pad, v_pad, h_pad, dp(32)]

    def heading(self, title, subtitle="", trailing=None):
        """Header halaman minimalis tanpa duplikasi logo raksasa."""
        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56 if subtitle else 36),
            spacing=dp(16),
        )
        titles = BoxLayout(orientation="vertical", spacing=dp(4))
        titles.add_widget(Text(
            title, size=24, bold=True, color=TEXT,
            size_hint_y=None, height=dp(30),
        ))
        if subtitle:
            titles.add_widget(Text(
                subtitle, size=13, color=MUTED,
                size_hint_y=None, height=dp(20),
            ))
        row.add_widget(titles)
        if trailing is not None:
            row.add_widget(trailing)
        self.content.add_widget(row)


def dashboard_hero_card(
    title, value, subtitle, bg_color=None, icon_text="",
    progress=None, height=116,
):
    """Kartu metrik utama minimalis: permukaan tenang, 1px hairline, angka fokus."""
    card = Card(
        orientation="vertical",
        padding=[dp(20), dp(16), dp(20), dp(16)],
        spacing=dp(6),
        size_hint_y=None,
        height=dp(height),
        color=SURFACE,
        radius=12,
        border_color=BORDER,
    )
    card.add_widget(Text(
        title, size=12, color=MUTED,
        size_hint_y=None, height=dp(18),
    ))
    card.add_widget(Text(
        value, size=24, bold=True, color=TEXT,
        size_hint_y=None, height=dp(32),
    ))

    if progress is not None:
        pct = max(0.0, min(1.0, float(progress)))
        bar_wrap = BoxLayout(size_hint_y=None, height=dp(6))
        with bar_wrap.canvas:
            Color(*SURFACE_ALT)
            track_rect = RoundedRectangle(
                pos=bar_wrap.pos, size=(bar_wrap.width, dp(4)), radius=[dp(2)]
            )
            Color(*ACCENT)
            fill_rect = RoundedRectangle(
                pos=bar_wrap.pos,
                size=(max(dp(4), bar_wrap.width * pct) if pct > 0 else 0, dp(4)),
                radius=[dp(2)],
            )

        def _update_bar(*_):
            track_rect.pos = (bar_wrap.x, bar_wrap.y + dp(1))
            track_rect.size = (bar_wrap.width, dp(4))
            fill_rect.pos = (bar_wrap.x, bar_wrap.y + dp(1))
            fill_rect.size = (
                max(dp(4), bar_wrap.width * pct) if pct > 0 else 0,
                dp(4),
            )

        bar_wrap.bind(pos=_update_bar, size=_update_bar)
        card.add_widget(bar_wrap)

    card.add_widget(Text(
        subtitle, size=11, color=MUTED,
        size_hint_y=None, height=dp(18),
    ))
    return card


def dashboard_mini_card(title, value, icon_text="", border_color=None, height=76):
    """Baris/kartu metrik sekunder ringkas tanpa ikon ASCII dekoratif."""
    card = Card(
        orientation="horizontal",
        padding=[dp(16), dp(12), dp(16), dp(12)],
        spacing=dp(12),
        size_hint_y=None,
        height=dp(height),
        color=SURFACE,
        radius=10,
        border_color=BORDER if border_color is None else border_color,
    )
    left_col = BoxLayout(orientation="vertical", spacing=dp(2))
    left_col.add_widget(Text(
        title, size=12, color=MUTED, size_hint_y=None, height=dp(18)
    ))
    left_col.add_widget(Text(
        str(value), size=20, bold=True, color=TEXT, size_hint_y=None, height=dp(28)
    ))
    card.add_widget(left_col)
    return card


class RevenueTrendChart(BoxLayout):
    """Grafik garis Tren Pendapatan minimalis dengan grid tenang dan satu aksen."""

    def __init__(self, series, **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(228))
        super().__init__(**kwargs)
        self.series = list(series or [])

        body = BoxLayout(orientation="horizontal", size_hint=(1, 1), spacing=dp(12))
        self.y_axis = BoxLayout(
            orientation="vertical", size_hint=(None, 1), width=dp(84),
            padding=[0, dp(4), 0, dp(20)],
        )
        self.plot_area = BoxLayout(size_hint=(1, 1))
        body.add_widget(self.y_axis)
        body.add_widget(self.plot_area)
        self.add_widget(body)

        self.x_axis = BoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(20),
            padding=[dp(96), 0, dp(8), 0],
        )
        self.add_widget(self.x_axis)

        self._setup_labels()
        self.plot_area.bind(pos=self._redraw, size=self._redraw)

    def _max_y(self):
        max_val = max((float(item.get("value", 0)) for item in self.series), default=0.0)
        if max_val <= 0:
            return 250000.0
        step = 50000.0
        while step * 4 < max_val:
            step *= 2
        return step * 4

    def _setup_labels(self):
        self.y_axis.clear_widgets()
        max_y = self._max_y()
        for step_idx in range(4, -1, -1):
            val = (max_y / 4.0) * step_idx
            self.y_axis.add_widget(Text(
                rp(val), size=10, color=MUTED, align="right", mono=True
            ))

        self.x_axis.clear_widgets()
        for idx, item in enumerate(self.series):
            align = "left" if idx == 0 else ("right" if idx == len(self.series) - 1 else "center")
            self.x_axis.add_widget(Text(
                item.get("label", ""), size=10, color=MUTED, align=align, mono=True
            ))

    def _redraw(self, *_):
        self.plot_area.canvas.after.clear()
        x0 = self.plot_area.x + dp(6)
        y0 = self.plot_area.y + dp(8)
        w = max(dp(20), self.plot_area.width - dp(16))
        h = max(dp(20), self.plot_area.height - dp(16))
        max_y = self._max_y()

        with self.plot_area.canvas.after:
            # Quiet horizontal hairlines (4 intervals)
            Color(*BORDER)
            for i in range(5):
                gy = y0 + (h * i / 4.0)
                Line(points=[x0, gy, x0 + w, gy], width=1.0)

            if not self.series:
                return

            pts = []
            count = len(self.series)
            for idx, item in enumerate(self.series):
                val = max(0.0, float(item.get("value", 0)))
                px = x0 + (w * idx / max(1, count - 1)) if count > 1 else x0 + w / 2.0
                py = y0 + min(1.0, val / max_y) * h
                pts.extend([px, py])

            # Subtle vertical stems for active data points > 0
            Color(*(tuple(ACCENT[:3]) + (0.14,)))
            for idx in range(0, len(pts), 2):
                px, py = pts[idx], pts[idx + 1]
                if py > y0 + dp(2):
                    Line(points=[px, y0, px, py], width=1.0)

            # Main trend line in the single active accent
            Color(*ACCENT)
            if len(pts) >= 4:
                Line(points=pts, width=dp(1.6))

            # Minimalist hollow/filled node markers (latest point emphasized)
            for idx in range(0, len(pts), 2):
                px, py = pts[idx], pts[idx + 1]
                is_last = (idx == len(pts) - 2)
                r_out = dp(4.5 if is_last else 3.5)
                Color(*ACCENT)
                Ellipse(pos=(px - r_out, py - r_out), size=(r_out * 2, r_out * 2))
                if not is_last:
                    r_in = dp(2.0)
                    Color(*SURFACE)
                    Ellipse(pos=(px - r_in, py - r_in), size=(r_in * 2, r_in * 2))
