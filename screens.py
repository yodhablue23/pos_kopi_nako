"""Halaman-halaman antarmuka POS Kopi Nako — Modern Minimalist."""
from datetime import datetime
from pathlib import Path
import subprocess
from threading import Thread
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.uix.spinner import Spinner
from kivy.utils import platform

from database import (
    MAX_CUSTOMER_LABEL_LENGTH, MAX_PRODUCT_NAME_LENGTH, MAX_PRODUCT_STOCK,
)
from config import (
    ASSETS_DIR, BEST_SELLER_PRODUCTS, ICE_LEVELS, LOGO_PATH, PRODUCT_IMAGE_DIR,
    PRODUCT_IMAGES, SUGAR_LEVELS, ART_BY_CATEGORY, VOUCHER_CODES,
)
from theme import (
    ACCENT, ACCENT_TEXT, BORDER, BORDER_STRONG, COFFEE, CORAL, DANGER_TEXT,
    INPUT, MUTED, ON_ACCENT, SIDEBAR_BG, SUCCESS_TEXT, SURFACE, SURFACE_ALT,
    TEXT, TEXT_SECONDARY, WARNING_TEXT, WHITE, accent_color,
)
from ui_components import (
    UI_FONT, Text, Card, Page, RevenueTrendChart, button, dashboard_hero_card,
    rp, status_chip, text_input, themed_popup,
)


def _style_popup_text_white(popup, content, exclude=()):
    """Menjaga warna judul popup tetap kontras tanpa menimpa hierarki teks isi."""
    if hasattr(popup, "title_color"):
        popup.title_color = TEXT


REPORT_PERIODS = (
    ("daily", "Harian"),
    ("weekly", "Mingguan"),
    ("monthly", "Bulanan"),
    ("yearly", "Tahunan"),
)

ACCENT_LABELS = {
    "black": "Espresso",
    "cyan": "Botanical",
    "orange": "Terracotta",
    "blue": "Biru Slate",
    "purple": "Plum",
    "red": "Merah Bata",
}

_ID_DAYS = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_ID_MONTHS = (
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def _format_id_date(dt):
    return f"{_ID_DAYS[dt.weekday()]}, {dt.day} {_ID_MONTHS[dt.month]} {dt.year}"


def _responsive_columns(width, min_card_width, max_columns, spacing):
    return max(1, min(max_columns, int((width + spacing) / (min_card_width + spacing))))


def _configure_responsive_grid(grid, min_card_width, max_columns, spacing):
    def update_columns(widget, width):
        widget.cols = _responsive_columns(
            width, min_card_width, max_columns, spacing
        )

    grid.bind(width=update_columns)
    update_columns(grid, grid.width)


class RoleRow(ButtonBehavior, BoxLayout):
    """Baris pilihan peran minimalis dengan permukaan tenang dan garis tepi 1px."""

    def __init__(self, title, subtitle, initial, callback, **kwargs):
        super().__init__(
            orientation="horizontal", size_hint_y=None, height=dp(64),
            padding=[dp(14), dp(10), dp(14), dp(10)], spacing=dp(12),
            **kwargs
        )
        self._hover = False
        with self.canvas.before:
            self._fill = Color(*SURFACE)
            self._shape = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[dp(10)]
            )
            self._edge_color = Color(*BORDER)
            self._edge = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)),
                width=1.0,
            )
        self.bind(pos=self._redraw, size=self._redraw, state=self._restyle)

        badge = Card(
            color=SURFACE_ALT, radius=8, size_hint=(None, None),
            size=(dp(38), dp(38)), pos_hint={"center_y": 0.5},
            border_color=BORDER,
        )
        badge.add_widget(Text(
            initial, size=14, bold=True, color=TEXT, align="center",
        ))
        self.add_widget(badge)

        texts = BoxLayout(orientation="vertical", spacing=dp(2))
        texts.add_widget(Text(
            title, size=14, bold=True, color=TEXT, size_hint_y=None, height=dp(20),
        ))
        texts.add_widget(Text(
            subtitle, size=12, color=MUTED, size_hint_y=None, height=dp(18),
        ))
        self.add_widget(texts)

        self.add_widget(Text(
            "\u203a", size=20, color=MUTED, align="center",
            size_hint=(None, 1), width=dp(16),
        ))
        self.bind(on_release=lambda *_: callback() if callback else None)

    def _redraw(self, *_):
        self._shape.pos = self.pos
        self._shape.size = self.size
        self._edge.rounded_rectangle = (
            self.x, self.y, self.width, self.height, dp(10)
        )

    def _restyle(self, *_):
        active = self._hover or self.state == "down"
        self._fill.rgba = SURFACE_ALT if active else SURFACE
        self._edge_color.rgba = ACCENT if active else BORDER

    def on_parent(self, _widget, parent):
        if parent is not None:
            Window.bind(mouse_pos=self._on_mouse)
        else:
            Window.unbind(mouse_pos=self._on_mouse)

    def _on_mouse(self, _window, pos):
        if self.get_root_window() is None:
            return
        inside = self.collide_point(*self.to_widget(*pos))
        if inside != self._hover:
            self._hover = inside
            self._restyle()


class LoginPage(Page):
    """Halaman masuk dua panel: editorial visual Kopi Nako di kiri, akses peran di kanan."""

    def _adapt_content_padding(self, _widget, _width):
        self.content.padding = [0, 0, 0, 0]

    def on_pre_enter(self, *_):
        self.render()

    def on_leave(self, *_):
        self._unbind_layout()

    def _unbind_layout(self):
        sync = getattr(self, "_login_sync", None)
        if sync is not None:
            self.unbind(height=sync)
            self._login_sync = None

    def render(self):
        self._unbind_layout()
        self.content.clear_widgets()
        self.content.padding = [0, 0, 0, 0]
        self.content.spacing = 0

        outer = BoxLayout(
            orientation="horizontal", size_hint=(1, None), height=dp(680),
        )

        # Panel kiri: ruang editorial tenang + foto meja kopi asli tanpa overlay keruh
        brand = Card(
            orientation="vertical",
            size_hint=(0.46, 1),
            padding=[dp(48), dp(40), dp(48), dp(40)],
            spacing=dp(16),
            color=SIDEBAR_BG,
            radius=0,
            border_color=BORDER,
        )

        mark = BoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(42),
            spacing=dp(12),
        )
        if LOGO_PATH.exists():
            tile = Card(
                color=(1, 1, 1, 1), radius=8, size_hint=(None, None),
                size=(dp(40), dp(40)), padding=dp(4), border_color=BORDER,
            )
            tile.add_widget(Image(source=str(LOGO_PATH), fit_mode="contain"))
            mark.add_widget(tile)
        mark_titles = BoxLayout(orientation="vertical", spacing=dp(1))
        mark_titles.add_widget(Text(
            "Kopi Nako", size=16, bold=True, color=TEXT,
            size_hint_y=None, height=dp(22),
        ))
        mark_titles.add_widget(Text(
            "Point of Sale", size=11, color=MUTED,
            size_hint_y=None, height=dp(16),
        ))
        mark.add_widget(mark_titles)
        brand.add_widget(mark)

        brand.add_widget(BoxLayout(size_hint_y=0.35))

        tagline = Text(
            "Operasional kasir\ndan pesanan harian", size=32, bold=True,
            color=TEXT, size_hint_y=None, height=dp(84),
        )
        brand.add_widget(tagline)

        sub = Text(
            "Catat pesanan meja, pantau persediaan bahan baku, dan rekap struk penjualan dalam satu antarmuka yang tenang.",
            size=13, color=TEXT_SECONDARY, size_hint_y=None, height=dp(44),
        )
        brand.add_widget(sub)

        brand.add_widget(BoxLayout(size_hint_y=0.65))

        banner_path = ASSETS_DIR / "login_banner.jpg"
        visual_frame = Card(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(216),
            padding=dp(6),
            color=SURFACE,
            radius=12,
            border_color=BORDER,
        )
        if banner_path.exists():
            visual_frame.add_widget(Image(
                source=str(banner_path),
                size_hint=(1, 1),
                fit_mode="cover",
            ))
        brand.add_widget(visual_frame)

        footer = Text(
            f"{_format_id_date(datetime.now())}  ·  SQLite / MySQL",
            size=11, color=MUTED, size_hint_y=None, height=dp(18),
        )
        brand.add_widget(footer)

        # Panel kanan: pemilihan peran yang fokus
        entry = AnchorLayout(
            anchor_x="center", anchor_y="center", size_hint=(0.54, 1),
            padding=[dp(24), dp(24), dp(24), dp(24)],
        )
        form = BoxLayout(
            orientation="vertical", size_hint=(None, None),
            width=dp(384), height=dp(508),
        )

        def space(height):
            return BoxLayout(size_hint_y=None, height=dp(height))

        def open_role(role):
            return lambda: self.manager.app.open_login_dialog(role)

        form.add_widget(Text(
            "Masuk ke sistem", size=24, bold=True, color=TEXT,
            size_hint_y=None, height=dp(32),
        ))
        form.add_widget(Text(
            "Pilih peran kerja untuk membuka halaman operasional",
            size=13, color=MUTED, size_hint_y=None, height=dp(22),
        ))
        form.add_widget(space(24))

        form.add_widget(Text(
            "Staf internal", size=12, bold=True, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(20),
        ))
        form.add_widget(space(8))
        form.add_widget(RoleRow(
            "Admin", "Kelola menu, stok barang, dan laporan", "A",
            open_role("admin"),
        ))
        form.add_widget(space(8))
        form.add_widget(RoleRow(
            "Kasir", "Terima pesanan meja dan pembayaran", "K",
            open_role("kasir"),
        ))
        form.add_widget(space(20))
        form.add_widget(Card(
            color=BORDER, radius=0, size_hint_y=None, height=dp(1),
        ))
        form.add_widget(space(20))

        form.add_widget(Text(
            "Pemesanan mandiri", size=12, bold=True, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(20),
        ))
        form.add_widget(space(8))
        form.add_widget(RoleRow(
            "Pelanggan", "Pilih menu dan buat pesanan meja", "P",
            open_role("pelanggan"),
        ))
        form.add_widget(space(16))

        reg_row = BoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(4)
        )
        reg_prompt = Text(
            "Belum memiliki akun pelanggan?", size=12, color=MUTED, align="left",
            size_hint_x=None, width=dp(190),
        )
        reg_row.add_widget(reg_prompt)
        register_btn = button(
            "Daftar akun",
            lambda: self.manager.app.open_customer_registration(),
            False, 32, fill_color=(0, 0, 0, 0), text_color=ACCENT_TEXT,
        )
        register_btn.font_size = dp(12)
        register_btn.size_hint_x = None
        register_btn.width = dp(96)
        reg_row.add_widget(register_btn)
        reg_row.add_widget(BoxLayout())
        form.add_widget(reg_row)

        form.add_widget(BoxLayout())
        entry.add_widget(form)

        def fit_form(_widget, width):
            form.width = min(dp(384), max(dp(260), width - dp(48)))
        entry.bind(width=fit_form)
        fit_form(entry, entry.width)

        outer.add_widget(brand)
        outer.add_widget(entry)
        self.content.add_widget(outer)

        def sync(*_):
            wide = outer.width >= dp(820)
            if wide:
                outer.orientation = "horizontal"
                outer.height = max(dp(640), self.height)
                brand.size_hint = (0.46, 1)
                entry.size_hint = (0.54, 1)
                brand.padding = [dp(48), dp(40), dp(48), dp(40)]
                tagline.font_size = dp(32)
                tagline.height = dp(84)
                sub.height = dp(44)
                visual_frame.height = dp(216)
                footer.height = dp(18)
                sub.opacity = visual_frame.opacity = footer.opacity = 1
            else:
                outer.orientation = "vertical"
                brand.size_hint = (1, None)
                brand.height = dp(176)
                entry.size_hint = (1, None)
                entry.height = dp(540)
                outer.height = brand.height + entry.height
                brand.padding = [dp(24), dp(20), dp(24), dp(20)]
                tagline.font_size = dp(22)
                tagline.height = dp(56)
                sub.height = 0
                visual_frame.height = 0
                footer.height = 0
                sub.opacity = visual_frame.opacity = footer.opacity = 0

        self._login_sync = sync
        self.bind(height=sync)
        outer.bind(width=sync)
        sync()


class Home(Page):
    """Halaman Ringkasan Dashboard dengan hierarki tenang dan satu grafik utama."""

    def on_pre_enter(self, *_):
        self.render()

    def render(self):
        self.content.clear_widgets()
        main_layout = BoxLayout(
            orientation="vertical", spacing=dp(20), padding=0,
            size_hint=(1, None),
        )
        main_layout.bind(minimum_height=main_layout.setter("height"))
        self.content.add_widget(main_layout)
        app = self.manager.app
        nama_kasir = app.current_user["nama"] if app.current_user else "Kasir"
        role_kasir = app.current_user["role"] if app.current_user else "staff"
        engine_name = "SQLite" if getattr(app.db, "engine", "sqlite") == "sqlite" else "MySQL"

        # 1. Header Kontekstual (tanpa sapaan generik)
        now = datetime.now()
        top_header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            spacing=dp(12),
        )
        title_box = BoxLayout(orientation="vertical", spacing=dp(4))
        dashboard_title = Text(
            _format_id_date(now), size=24, bold=True, color=TEXT,
            size_hint_y=None, height=dp(30),
        )
        role_context = "Panel administrator" if role_kasir == "admin" else "Terminal kasir"
        subtitle_text = f"{role_context}  ·  {nama_kasir}"
        dashboard_subtitle = Text(
            subtitle_text, size=13, color=MUTED,
            size_hint_y=None, height=dp(20),
        )
        title_box.add_widget(dashboard_title)
        title_box.add_widget(dashboard_subtitle)
        top_header.add_widget(title_box)

        self.clock_time = Text(
            now.strftime("%H:%M"), size=14, bold=True, color=TEXT_SECONDARY,
            size_hint_x=None, width=dp(56), align="right", mono=True,
        )
        self.clock_date = Text(
            "WIB", size=12, color=MUTED,
            size_hint_x=None, width=dp(32), align="left",
        )
        top_header.add_widget(self.clock_time)
        top_header.add_widget(self.clock_date)

        if role_kasir == "admin":
            cta_btn = button(
                "Kelola katalog",
                lambda: app.go("products"),
                True, 40,
            )
        else:
            cta_btn = button(
                "Transaksi baru",
                app.new_order,
                True, 40,
            )
        cta_btn.size_hint_x = None
        cta_btn.width = dp(148)
        cta_btn.pos_hint = {"center_y": 0.5}
        top_header.add_widget(cta_btn)

        def adapt_dashboard_header(_widget, width):
            narrow = width < dp(620)
            top_header.spacing = dp(8 if narrow else 12)
            self.clock_date.width = dp(0 if narrow else 32)
            self.clock_date.opacity = 0 if narrow else 1
            cta_btn.width = dp(124 if narrow else 148)
            dashboard_title.font_size = dp(18 if narrow else 24)

        top_header.bind(width=adapt_dashboard_header)
        adapt_dashboard_header(top_header, top_header.width)
        main_layout.add_widget(top_header)

        # 2. Baris Stat Cards: 4 Kartu Netral Sejajar (angka + referensi jelas)
        metrics = app.home_metrics()
        today_sales_val = float(metrics["sales"]["value"])
        sales_growth = metrics["sales"]["growth"]
        tx_val = int(metrics["transactions"]["value"])
        tx_prev = int(metrics["transactions"]["previous"])
        today_profit_val = today_sales_val * 0.45
        monthly_sales_val = float(app.sales_this_month())
        monthly_target_val = 15000000.0
        target_ratio = min(1.0, monthly_sales_val / monthly_target_val) if monthly_target_val > 0 else 0.0
        target_pct = int(round(target_ratio * 100))

        if sales_growth is not None:
            sign = "+" if sales_growth >= 0 else ""
            sales_ref = f"{sign}{sales_growth:.0f}% vs kemarin"
        else:
            sales_ref = f"Kemarin: {rp(metrics['sales']['previous'])}"

        tx_diff = tx_val - tx_prev
        if tx_prev > 0:
            tx_ref = f"{'+' if tx_diff >= 0 else ''}{tx_diff} nota vs kemarin"
        else:
            tx_ref = "Nota selesai hari ini"

        hero_grid = GridLayout(
            cols=4, spacing=dp(12), size_hint_y=None,
        )
        hero_grid.bind(minimum_height=hero_grid.setter("height"))
        _configure_responsive_grid(hero_grid, dp(200), 4, dp(12))

        if role_kasir == "kasir":
            cart_qty = sum(app.cart.values())
            first_hero = dashboard_hero_card(
                "Pesanan aktif",
                f"{cart_qty} item",
                f"Subtotal sementara {rp(app.cart_total())}" if cart_qty else "Belum ada item dipilih",
            )
        else:
            first_hero = dashboard_hero_card(
                "Penjualan hari ini",
                rp(today_sales_val),
                sales_ref,
            )

        hero_grid.add_widget(first_hero)
        hero_grid.add_widget(dashboard_hero_card(
            "Estimasi margin",
            rp(today_profit_val),
            "45% dari penjualan kotor",
        ))
        hero_grid.add_widget(dashboard_hero_card(
            "Target bulan ini",
            f"{target_pct}%",
            f"{rp(monthly_sales_val)} dari {rp(monthly_target_val)}",
            progress=target_ratio,
        ))
        hero_grid.add_widget(dashboard_hero_card(
            "Transaksi hari ini",
            f"{tx_val}",
            tx_ref,
        ))
        main_layout.add_widget(hero_grid)

        # Peringatan stok menipis (tampil hanya saat ada item < 15)
        low_stock_items = [p for p in app.products if int(p["stok"]) < 15]
        if low_stock_items:
            alert_names = ", ".join(
                f"{p['name']} ({p['stok']})" for p in low_stock_items[:4]
            )
            if len(low_stock_items) > 4:
                alert_names += f", +{len(low_stock_items) - 4} lainnya"
            low_stock_card = Card(
                orientation="horizontal",
                padding=[dp(16), dp(12), dp(16), dp(12)],
                spacing=dp(12),
                size_hint_y=None,
                height=dp(64),
                color=SURFACE,
                radius=10,
                border_color=WARNING_TEXT,
            )
            alert_info = BoxLayout(orientation="vertical", spacing=dp(2))
            alert_info.add_widget(Text(
                f"Persediaan menipis pada {len(low_stock_items)} menu (< 15 item)",
                size=12, bold=True, color=WARNING_TEXT,
                size_hint_y=None, height=dp(18),
            ))
            alert_info.add_widget(Text(
                alert_names, size=12, color=TEXT_SECONDARY,
                size_hint_y=None, height=dp(18),
            ))
            low_stock_card.add_widget(alert_info)
            restock_btn = button(
                "Periksa stok", lambda: app.go("products"), False, 36
            )
            restock_btn.size_hint_x = None
            restock_btn.width = dp(116)
            restock_btn.pos_hint = {"center_y": 0.5}
            low_stock_card.add_widget(restock_btn)

            def adapt_low_stock_alert(_widget, width):
                narrow = width < dp(520)
                low_stock_card.height = dp(72 if narrow else 64)
                restock_btn.width = dp(0 if narrow else 116)
                restock_btn.opacity = 0 if narrow else 1
                restock_btn.disabled = narrow

            low_stock_card.bind(width=adapt_low_stock_alert)
            adapt_low_stock_alert(low_stock_card, low_stock_card.width)
            main_layout.add_widget(low_stock_card)

        # 3. Ritme Asimetris: Grafik Tren Pendapatan (2/3) + Ringkasan Sistem (1/3)
        bottom_split = BoxLayout(
            orientation="horizontal",
            spacing=dp(16),
            size_hint=(1, None),
            height=dp(312),
        )

        chart_card = Card(
            orientation="vertical",
            padding=[dp(20), dp(18), dp(20), dp(14)],
            spacing=dp(12),
            size_hint=(0.66, None),
            height=dp(312),
            color=SURFACE,
            radius=12,
            border_color=BORDER,
        )
        chart_header = BoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(38), spacing=dp(12)
        )
        chart_titles = BoxLayout(orientation="vertical", spacing=dp(2))
        chart_titles.add_widget(Text(
            "Tren pendapatan", size=15, bold=True, color=TEXT,
            size_hint_y=None, height=dp(20),
        ))
        chart_titles.add_widget(Text(
            "Akumulasi penjualan harian dalam 7 hari terakhir", size=12, color=MUTED,
            size_hint_y=None, height=dp(16),
        ))
        chart_header.add_widget(chart_titles)
        chart_card.add_widget(chart_header)
        chart_card.add_widget(RevenueTrendChart(app.revenue_trend_series(days=7)))

        # Panel samping ringkas (bukan grafik kedua)
        categories_count = len({p.get("category") for p in app.products}) or 3
        side_card = Card(
            orientation="vertical",
            padding=[dp(20), dp(18), dp(20), dp(18)],
            spacing=dp(10),
            size_hint=(0.34, None),
            height=dp(312),
            color=SURFACE,
            radius=12,
            border_color=BORDER,
        )
        side_card.add_widget(Text(
            "Status operasional", size=15, bold=True, color=TEXT,
            size_hint_y=None, height=dp(20),
        ))
        side_card.add_widget(Text(
            "Ringkasan katalog dan penyimpanan", size=12, color=MUTED,
            size_hint_y=None, height=dp(16),
        ))
        side_card.add_widget(Card(color=BORDER, radius=0, size_hint_y=None, height=dp(1)))

        summary_rows = (
            ("Menu aktif", f"{len(app.products)} item"),
            ("Kategori menu", f"{categories_count} grup"),
            ("Total riwayat nota", f"{len(app.orders)}"),
            ("Stok di bawah 15", f"{len(low_stock_items)} menu"),
            ("Penyimpanan", engine_name),
        )
        for label_txt, val_txt in summary_rows:
            kv = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24))
            kv.add_widget(Text(label_txt, size=12, color=TEXT_SECONDARY))
            kv.add_widget(Text(
                val_txt, size=12, bold=True, color=TEXT, align="right", mono=True,
                size_hint_x=None, width=dp(96),
            ))
            side_card.add_widget(kv)

        side_card.add_widget(BoxLayout())
        quick_actions = BoxLayout(
            orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(36)
        )
        if role_kasir == "admin":
            quick_actions.add_widget(button("Katalog", lambda: app.go("products"), False, 36))
            quick_actions.add_widget(button("Laporan", lambda: app.go("reports"), False, 36))
        else:
            quick_actions.add_widget(button("Keranjang", lambda: app.go("cart"), False, 36))
            quick_actions.add_widget(button("Laporan", lambda: app.go("reports"), False, 36))
        side_card.add_widget(quick_actions)

        bottom_split.add_widget(chart_card)
        bottom_split.add_widget(side_card)

        def adapt_bottom_split(_widget, width):
            narrow = width < dp(820)
            if narrow:
                bottom_split.orientation = "vertical"
                chart_card.size_hint = (1, None)
                side_card.size_hint = (1, None)
                bottom_split.height = chart_card.height + side_card.height + dp(16)
            else:
                bottom_split.orientation = "horizontal"
                chart_card.size_hint = (0.66, None)
                side_card.size_hint = (0.34, None)
                bottom_split.height = dp(312)

        bottom_split.bind(width=adapt_bottom_split)
        adapt_bottom_split(bottom_split, bottom_split.width)
        main_layout.add_widget(bottom_split)

    def on_enter(self, *_):
        if getattr(self, "_clock_event", None) is None:
            self._clock_event = Clock.schedule_interval(self._tick_clock, 1)

    def on_leave(self, *_):
        event = getattr(self, "_clock_event", None)
        if event is not None:
            event.cancel()
            self._clock_event = None

    def _tick_clock(self, *_):
        now = datetime.now()
        time_label = getattr(self, "clock_time", None)
        if time_label is not None:
            time_label.text = now.strftime("%H:%M")

    def open_theme_settings(self):
        """Pemilih mode tampilan (Terang / Gelap) dan aksen tunggal."""
        app = self.manager.app
        selected = {"mode": app.theme_mode, "accent": app.theme_accent}
        content = BoxLayout(
            orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(12)
        )
        content.add_widget(Text(
            "Pilih mode permukaan dan satu warna aksen untuk seluruh aplikasi.",
            size=12, color=MUTED, align="left",
            size_hint_y=None, height=dp(20)
        ))
        content.add_widget(Text(
            "Mode permukaan", size=12, bold=True, color=TEXT,
            size_hint_y=None, height=dp(18)
        ))

        mode_buttons = {}
        mode_row = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(40))
        for mode, label in (("light", "Terang"), ("dark", "Gelap")):
            mode_buttons[mode] = button(label, lambda m=mode: select_mode(m), False, 40)
            mode_row.add_widget(mode_buttons[mode])
        content.add_widget(mode_row)

        content.add_widget(Text(
            "Warna aksen", size=12, bold=True, color=TEXT,
            size_hint_y=None, height=dp(18)
        ))
        accent_grid = GridLayout(
            cols=3, spacing=dp(8), size_hint_y=None, height=dp(88)
        )
        accent_buttons = {}
        for accent_name, label in ACCENT_LABELS.items():
            accent_buttons[accent_name] = button(
                label, lambda a=accent_name: select_accent(a), False, 40,
                fill_color=accent_color(accent_name), text_color=(1, 1, 1, 1),
            )
            accent_grid.add_widget(accent_buttons[accent_name])
        content.add_widget(accent_grid)

        selection_label = Text(
            "", size=12, color=MUTED, align="left",
            size_hint_y=None, height=dp(20)
        )
        content.add_widget(selection_label)

        popup = themed_popup(
            "Pengaturan tampilan", content,
            size_hint=(None, None), width=dp(420), height=dp(384), auto_dismiss=True,
        )

        def refresh_selection():
            for mode, mode_button in mode_buttons.items():
                active = selected["mode"] == mode
                mode_button._bg_color.rgba = ACCENT if active else SURFACE
                mode_button._bg_default = list(ACCENT if active else SURFACE)
                mode_button._text_default = list(ON_ACCENT if active else TEXT)
                mode_button.color = ON_ACCENT if active else TEXT
            for accent_name, accent_button in accent_buttons.items():
                label = ACCENT_LABELS[accent_name]
                accent_button.text = (
                    f"✓ {label}" if selected["accent"] == accent_name else label
                )
            mode_txt = "Terang" if selected["mode"] == "light" else "Gelap"
            selection_label.text = f"Aktif: {mode_txt} · {ACCENT_LABELS[selected['accent']]}"

        def select_mode(mode):
            selected["mode"] = mode
            refresh_selection()

        def select_accent(accent_name):
            selected["accent"] = accent_name
            refresh_selection()

        def apply_selected_theme():
            popup.dismiss()
            app.apply_theme(selected["mode"], selected["accent"], persist=True)

        refresh_selection()
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        actions.add_widget(button("Batal", popup.dismiss, False, 40))
        actions.add_widget(button("Terapkan", apply_selected_theme, True, 40))
        content.add_widget(actions)
        popup.open()


class ProductsPage(Page):
    """Halaman Katalog Produk dengan pencarian bersih, filter pil, dan kartu proporsional."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.category = "Semua"
        self.query = ""

    def on_pre_enter(self, *_):
        self.render()

    def render(self):
        self.content.clear_widgets()
        app = self.manager.app
        perms = app.role_permissions()
        role = app.user_role()

        subtitle = (
            "Pilih minuman atau makanan lalu lanjutkan ke keranjang"
            if role == "pelanggan"
            else "Pilih menu pesanan atau kelola ketersediaan stok"
        )
        trailing = None
        if perms["can_manage_products"]:
            trailing = button(
                "+ Tambah produk", self.open_add_product, True, 40
            )
            trailing.size_hint_x = None
            trailing.width = dp(152)
            trailing.pos_hint = {"center_y": 0.5}
        self.heading("Katalog menu", subtitle, trailing=trailing)

        if role == "admin" and perms["can_manage_stock"]:
            stock_action = Card(
                orientation="horizontal", size_hint_y=None, height=dp(56),
                padding=[dp(16), dp(10), dp(16), dp(10)], spacing=dp(10),
                color=SURFACE, radius=10, border_color=BORDER,
            )
            stock_action.add_widget(Text(
                "Kelola stok masuk dan pantau catatan mutasi persediaan",
                size=12, color=TEXT_SECONDARY,
            ))
            history_button = button(
                "Riwayat mutasi", self.open_stock_mutations, False, 36
            )
            history_button.size_hint_x = None
            history_button.width = dp(136)
            stock_action.add_widget(history_button)
            stock_button = button("Tambah stok", self.open_stock_management, False, 36)
            stock_button.size_hint_x = None
            stock_button.width = dp(124)
            stock_action.add_widget(stock_button)
            self.content.add_widget(stock_action)

        if role == "pelanggan":
            promo_banner = Card(
                orientation="vertical",
                padding=[dp(16), dp(12), dp(16), dp(12)],
                spacing=dp(8),
                size_hint_y=None,
                height=dp(84),
                color=SURFACE,
                radius=10,
                border_color=BORDER,
            )
            active_v = getattr(app, "voucher_code", "")
            promo_title = (
                f"Voucher terpilih: {active_v}  ·  {VOUCHER_CODES[active_v]['label']}"
                if active_v in VOUCHER_CODES
                else "Voucher potongan harga tersedia — pilih salah satu untuk klaim otomatis"
            )
            promo_banner.add_widget(Text(
                promo_title,
                size=12,
                bold=active_v in VOUCHER_CODES,
                color=SUCCESS_TEXT if active_v in VOUCHER_CODES else TEXT_SECONDARY,
                size_hint_y=None,
                height=dp(18),
            ))
            promo_pills = GridLayout(
                cols=3, spacing=dp(8), size_hint_y=None, height=dp(36)
            )
            for v_code in VOUCHER_CODES:
                is_claimed = active_v == v_code
                pill_text = f"✓ {v_code}" if is_claimed else v_code
                promo_pills.add_widget(button(
                    pill_text,
                    lambda c=v_code: self.claim_customer_voucher(c),
                    is_claimed,
                    36,
                ))
            promo_banner.add_widget(promo_pills)
            self.content.add_widget(promo_banner)

            self.customer_cart_holder = BoxLayout(
                orientation="vertical", size_hint_y=None, height=dp(0)
            )
            self.content.add_widget(self.customer_cart_holder)

        # Toolbar Pencarian & Filter Kategori
        toolbar = BoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(40),
            spacing=dp(12),
        )
        search = text_input(
            hint_text="Cari menu...",
            text=self.query,
            height=40,
            font_size=13,
        )
        search.size_hint = (0.36, None)
        search.bind(text=self.search_changed)
        toolbar.add_widget(search)

        filter_box = BoxLayout(
            orientation="horizontal", size_hint=(0.64, None), height=dp(40), spacing=dp(6)
        )
        categories = [
            ("Semua", "Semua"),
            ("Kopi", "Kopi"),
            ("Non Kopi", "Non kopi"),
            ("Makanan", "Makanan"),
            ("Best Seller", "Terlaris"),
        ]
        for cat_key, cat_label in categories:
            is_active = self.category == cat_key
            btn = button(
                cat_label,
                lambda c=cat_key: self.set_category(c),
                is_active, 40,
                radius=8,
            )
            btn.font_size = dp(12)
            filter_box.add_widget(btn)
        toolbar.add_widget(filter_box)

        def adapt_toolbar(_widget, width):
            narrow = width < dp(720)
            if narrow:
                toolbar.orientation = "vertical"
                toolbar.height = dp(88)
                search.size_hint = (1, None)
                filter_box.size_hint = (1, None)
            else:
                toolbar.orientation = "horizontal"
                toolbar.height = dp(40)
                search.size_hint = (0.36, None)
                filter_box.size_hint = (0.64, None)

        toolbar.bind(width=adapt_toolbar)
        adapt_toolbar(toolbar, toolbar.width)
        self.content.add_widget(toolbar)

        self.grid = GridLayout(cols=2, spacing=dp(12), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        _configure_responsive_grid(self.grid, dp(360), 3, dp(12))
        self.content.add_widget(self.grid)
        self.render_products()

    def open_add_product(self):
        """Form tambah produk dengan pratinjau foto dari file/galeri."""
        app = self.manager.app
        if app.current_user is None:
            app.notice("Silakan masuk terlebih dahulu.")
            return

        selected_image = {"path": None, "saved": False}
        content = BoxLayout(
            orientation="vertical", padding=[dp(20), dp(14)], spacing=dp(6)
        )

        def add_label(caption):
            content.add_widget(Text(
                caption, size=12, color=TEXT_SECONDARY,
                size_hint_y=None, height=dp(18)
            ))

        add_label("Nama produk")
        name_input = text_input(
            hint_text=f"Maks. {MAX_PRODUCT_NAME_LENGTH} karakter",
            height=38, font_size=13,
        )
        content.add_widget(name_input)

        add_label("Kategori")
        font_kw = {"font_name": UI_FONT} if UI_FONT else {}
        category_spinner = Spinner(
            text="Kopi", values=("Kopi", "Non Kopi", "Makanan"),
            size_hint_y=None, height=dp(38),
            font_size=dp(13), color=TEXT,
            background_normal="", background_down="",
            background_color=INPUT,
            **font_kw,
        )
        content.add_widget(category_spinner)

        add_label("Harga satuan (Rp)")
        price_input = text_input(
            hint_text="Contoh: 18000", height=38, font_size=13,
            input_filter="float"
        )
        content.add_widget(price_input)

        add_label(f"Stok awal (maks. {MAX_PRODUCT_STOCK})")
        stock_input = text_input(
            hint_text=f"0 sampai {MAX_PRODUCT_STOCK}", height=38, font_size=13,
            input_filter="int"
        )
        content.add_widget(stock_input)

        add_label("Foto produk (opsional)")
        photo_row = BoxLayout(
            orientation="horizontal", size_hint_y=None,
            height=dp(64), spacing=dp(12)
        )
        photo_preview = Card(
            orientation="vertical", size_hint=(None, 1), width=dp(64),
            padding=dp(4), color=SURFACE_ALT, radius=8, border_color=BORDER,
        )
        photo_preview.add_widget(Text(
            "Foto", size=11, color=MUTED, align="center"
        ))
        photo_row.add_widget(photo_preview)

        photo_actions = BoxLayout(orientation="vertical", spacing=dp(6))
        photo_status = Text(
            "Belum ada file dipilih", size=11, color=MUTED,
            size_hint_y=None, height=dp(18)
        )
        photo_actions.add_widget(photo_status)
        photo_actions.add_widget(button(
            "Pilih foto", lambda: choose_product_photo(), False, 36
        ))
        photo_row.add_widget(photo_actions)
        content.add_widget(photo_row)

        feedback = Text(
            "", size=11, color=DANGER_TEXT, align="left",
            size_hint_y=None, height=dp(18)
        )
        content.add_widget(feedback)

        popup = themed_popup(
            "Tambah produk baru", content,
            size_hint=(None, None), width=dp(440), height=dp(510),
            auto_dismiss=False,
        )

        def show_selected_photo(path):
            if selected_image["path"] and selected_image["path"] != path:
                app.discard_product_image(selected_image["path"])
            selected_image["path"] = path
            photo_preview.clear_widgets()
            photo_preview.add_widget(Image(
                source=path, fit_mode="cover"
            ))
            photo_status.text = Path(path).name
            photo_status.color = TEXT
            feedback.text = ""

        def handle_photo_selection(path):
            if not path:
                return
            try:
                imported = app.import_product_image(path)
                show_selected_photo(imported)
            except Exception as error:
                feedback.text = f"Foto gagal dipilih: {error}"

        def choose_product_photo():
            feedback.text = ""
            if platform == "android":
                try:
                    from android import activity  # type: ignore[reportMissingImports]
                    from jnius import autoclass  # type: ignore[reportMissingImports]

                    Intent = autoclass("android.content.Intent")
                    Activity = autoclass("android.app.Activity")
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    String = autoclass("java.lang.String")
                    request_code = 0x4B4E

                    def on_activity_result(request_code_result, result_code, intent_result):
                        if int(request_code_result) != request_code:
                            return
                        activity.unbind(on_activity_result=on_activity_result)
                        if int(result_code) != int(Activity.RESULT_OK) or intent_result is None:
                            return
                        uri = intent_result.getData()
                        if uri is None:
                            feedback.text = "Foto tidak berhasil dipilih."
                            return
                        handle_photo_selection(str(uri.toString()))

                    activity.unbind(on_activity_result=on_activity_result)
                    activity.bind(on_activity_result=on_activity_result)
                    pick_intent = Intent(Intent.ACTION_GET_CONTENT)
                    pick_intent.setType("image/*")
                    pick_intent.addCategory(Intent.CATEGORY_OPENABLE)
                    pick_intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    chooser = Intent.createChooser(
                        pick_intent, String("Pilih foto produk")
                    )
                    PythonActivity.mActivity.startActivityForResult(
                        chooser, request_code
                    )
                except Exception as error:
                    feedback.text = f"Galeri tidak bisa dibuka: {error}"
                return

            if platform == "macosx":
                def open_macos_picker():
                    try:
                        result = subprocess.run(
                            [
                                "osascript", "-e",
                                'POSIX path of (choose file with prompt "Pilih foto produk")',
                            ],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        selected_path = result.stdout.strip()
                        if result.returncode == 0 and selected_path:
                            Clock.schedule_once(
                                lambda *_: handle_photo_selection(selected_path), 0
                            )
                            return
                        error_text = (result.stderr or "").strip()
                        if "-128" in error_text or "User canceled" in error_text:
                            return
                        message = error_text or "Finder tidak mengembalikan lokasi foto."
                        Clock.schedule_once(
                            lambda *_: show_picker_error(message), 0
                        )
                    except Exception as error:
                        Clock.schedule_once(
                            lambda *_: show_picker_error(str(error)), 0
                        )

                Thread(target=open_macos_picker, daemon=True).start()
                return

            def open_desktop_picker():
                try:
                    from plyer import filechooser
                    selection = filechooser.open_file(
                        title="Pilih Foto Produk",
                        filters=[["Gambar", "*.jpg", "*.jpeg", "*.png", "*.webp"]],
                        multiple=False,
                    )
                    selected_path = selection[0] if selection else None
                    if selected_path:
                        Clock.schedule_once(
                            lambda *_: handle_photo_selection(selected_path), 0
                        )
                except ImportError:
                    Clock.schedule_once(
                        lambda *_: show_picker_error(
                            "Modul plyer belum terpasang (python -m pip install plyer)"
                        ), 0
                    )
                except Exception as error:
                    Clock.schedule_once(
                        lambda *_: show_picker_error(str(error)), 0
                    )

            Thread(target=open_desktop_picker, daemon=True).start()

        def show_picker_error(message):
            feedback.text = f"Pemilih file gagal: {message}"

        def submit_product():
            try:
                product = app.create_product(
                    name_input.text,
                    category_spinner.text,
                    price_input.text,
                    stock_input.text,
                    image_path=selected_image["path"],
                )
            except (ValueError, TypeError) as error:
                feedback.text = str(error)
                return
            except Exception as error:
                feedback.text = f"Produk gagal disimpan: {error}"
                return

            selected_image["saved"] = True
            popup.dismiss()
            self.category = "Semua"
            self.query = ""
            self.render()
            app.notice(
                f"Produk {product['name']} ditambahkan.\n"
                f"Harga: {rp(product['price'])}  ·  Stok awal: {product['stok']}"
            )

        actions = BoxLayout(
            orientation="horizontal", size_hint_y=None,
            height=dp(40), spacing=dp(8)
        )
        actions.add_widget(button("Batal", popup.dismiss, False, 40))
        actions.add_widget(button("Simpan produk", submit_product, True, 40))
        content.add_widget(actions)

        def cleanup_uncommitted_photo(*_):
            if not selected_image["saved"] and selected_image["path"]:
                app.discard_product_image(selected_image["path"])
                selected_image["path"] = None
        popup.bind(on_dismiss=cleanup_uncommitted_photo)
        popup.open()

    def open_stock_management(self):
        """Modal penambahan stok produk minimalis."""
        app = self.manager.app
        if not app.products:
            app.notice("Belum ada produk yang dapat dikelola.")
            return

        products_by_name = {product["name"]: product for product in app.products}
        product_names = tuple(products_by_name.keys())
        content = BoxLayout(
            orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(10),
        )

        content.add_widget(Text(
            "Pilih menu", size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))

        font_kw = {"font_name": UI_FONT} if UI_FONT else {}
        product_spinner = Spinner(
            text=product_names[0], values=product_names,
            size_hint_y=None, height=dp(40),
            font_size=dp(13), bold=True, color=TEXT,
            background_normal="", background_down="",
            background_color=(0, 0, 0, 0),
            **font_kw,
        )
        product_selector = Card(
            orientation="horizontal", padding=[dp(12), 0],
            color=INPUT, radius=8, border_color=BORDER,
            size_hint_y=None, height=dp(42),
        )
        product_selector.add_widget(product_spinner)
        content.add_widget(product_selector)

        current_stock_label = Text(
            "", size=14, bold=True, color=TEXT,
            size_hint_y=None, height=dp(20),
        )
        remaining_stock_label = Text(
            "", size=11, color=MUTED, align="right",
            size_hint=(None, 1), width=dp(140),
        )
        stock_summary = Card(
            orientation="horizontal", padding=[dp(14), dp(10)],
            spacing=dp(8), color=SURFACE_ALT, radius=8,
            border_color=BORDER, size_hint_y=None, height=dp(54),
        )
        stock_details = BoxLayout(orientation="vertical", spacing=dp(2))
        stock_details.add_widget(Text(
            "Stok saat ini", size=11, color=MUTED,
            size_hint_y=None, height=dp(16),
        ))
        stock_details.add_widget(current_stock_label)
        stock_summary.add_widget(stock_details)
        stock_summary.add_widget(remaining_stock_label)
        content.add_widget(stock_summary)

        quantity_header = BoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(18),
        )
        quantity_header.add_widget(Text(
            "Jumlah stok masuk", size=12, color=TEXT_SECONDARY,
        ))
        quantity_header.add_widget(Text(
            f"Maks. {MAX_PRODUCT_STOCK} item", size=11,
            color=MUTED, align="right",
        ))
        content.add_widget(quantity_header)

        stock_input = text_input(
            hint_text="Contoh: 20",
            height=42,
            font_size=14,
            input_filter="int",
        )
        content.add_widget(stock_input)

        feedback_label = Text(
            "", size=11, color=DANGER_TEXT, align="left",
            size_hint_y=None, height=dp(18),
        )
        content.add_widget(feedback_label)

        popup = themed_popup(
            "Kontrol persediaan", content,
            size_hint=(None, None), width=dp(420), height=dp(360),
            auto_dismiss=False,
        )

        def selected_product():
            return products_by_name.get(product_spinner.text)

        def update_current_stock(*_):
            product = selected_product()
            if product is None:
                current_stock_label.text = "Produk tidak ditemukan"
                current_stock_label.color = DANGER_TEXT
                remaining_stock_label.text = ""
                return
            current_stock = int(product["stok"])
            remaining = max(0, MAX_PRODUCT_STOCK - current_stock)
            current_stock_label.text = f"{current_stock} / {MAX_PRODUCT_STOCK} item"
            remaining_stock_label.text = f"Kapasitas tersisa {remaining}"
            stock_input.hint_text = f"Maksimal tambah {remaining} item"
            stock_input.disabled = remaining <= 0
            feedback_label.text = (
                "Stok sudah mencapai batas maksimal."
                if remaining <= 0 else ""
            )
            feedback_label.color = WARNING_TEXT
            add_stock_button.disabled = remaining <= 0

        def submit_stock():
            product = selected_product()
            if product is None:
                feedback_label.text = "Pilih produk yang valid."
                feedback_label.color = DANGER_TEXT
                return
            try:
                updated = app.add_stock(product["id"], stock_input.text)
            except (ValueError, TypeError) as error:
                feedback_label.text = str(error)
                feedback_label.color = DANGER_TEXT
                return
            except Exception as error:
                feedback_label.text = f"Stok gagal diperbarui: {error}"
                feedback_label.color = DANGER_TEXT
                return

            popup.dismiss()
            self.render_products()
            app.notice(
                f"Stok {updated['name']} bertambah {updated['added']} item.\n"
                f"Stok sekarang: {updated['stok']} item."
            )

        product_spinner.bind(text=update_current_stock)
        stock_input.bind(on_text_validate=lambda *_: submit_stock())
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        actions.add_widget(button("Batal", popup.dismiss, False, 40))
        add_stock_button = button("Simpan stok", submit_stock, True, 40)
        actions.add_widget(add_stock_button)
        content.add_widget(actions)
        update_current_stock()
        popup.open()

    def open_stock_mutations(self):
        """Modal daftar riwayat mutasi keluar-masuk stok produk."""
        app = self.manager.app
        try:
            mutations = app.db.get_stock_mutations(limit=30)
        except Exception as error:
            app.notice(f"Gagal memuat riwayat mutasi stok:\n{error}")
            return

        content = BoxLayout(orientation="vertical", padding=[dp(18), dp(14)], spacing=dp(10))
        content.add_widget(Text(
            "30 catatan terakhir penambahan stok, penjualan, dan pembatalan nota.",
            size=12, color=MUTED, align="left",
            size_hint_y=None, height=dp(20),
        ))

        list_card = Card(
            orientation="vertical", padding=dp(8), spacing=dp(6),
            color=SURFACE_ALT, radius=10, border_color=BORDER,
        )
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(5))
        rows_box = BoxLayout(
            orientation="vertical", spacing=dp(6), size_hint=(1, None)
        )
        rows_box.bind(minimum_height=rows_box.setter("height"))

        if not mutations:
            rows_box.add_widget(Text(
                "Belum ada catatan mutasi stok.",
                size=12, color=MUTED, align="center",
                size_hint_y=None, height=dp(60),
            ))
        else:
            for item in mutations:
                tipe = item["tipe"]
                sign = "+" if tipe in ("MASUK", "RETUR_HAPUS") else "-"
                badge_color = (
                    SUCCESS_TEXT if tipe in ("MASUK", "RETUR_HAPUS") else DANGER_TEXT
                )
                row_item = Card(
                    orientation="vertical",
                    padding=[dp(12), dp(8), dp(12), dp(8)],
                    spacing=dp(2),
                    size_hint_y=None,
                    height=dp(54),
                    color=SURFACE,
                    radius=8,
                    border_color=BORDER,
                )
                top_line = BoxLayout(
                    orientation="horizontal", size_hint_y=None, height=dp(20)
                )
                top_line.add_widget(Text(
                    f"{item['nama']}  ·  {tipe}",
                    size=12, bold=True, color=TEXT,
                ))
                top_line.add_widget(Text(
                    f"{sign}{item['jumlah']}  (stok: {item['stok_akhir']})",
                    size=12, bold=True, color=badge_color, align="right", mono=True,
                ))
                row_item.add_widget(top_line)
                row_item.add_widget(Text(
                    f"{item['tanggal']}  ·  {item['keterangan']}",
                    size=11, color=MUTED, size_hint_y=None, height=dp(16),
                ))
                rows_box.add_widget(row_item)

        scroll.add_widget(rows_box)
        list_card.add_widget(scroll)
        content.add_widget(list_card)

        popup = themed_popup(
            "Riwayat mutasi stok", content,
            size_hint=(0.86, 0.82),
        )
        content.add_widget(button("Tutup", popup.dismiss, True, 40))
        popup.open()

    def search_changed(self, _instance, value):
        self.query = value
        self.render_products()

    def set_category(self, category):
        self.category = category
        self.render()

    def reset_search(self):
        self.category = "Semua"
        self.query = ""
        self.render()

    def render_products(self):
        if not hasattr(self, "grid"):
            return
        self.grid.clear_widgets()
        app = self.manager.app
        perms = app.role_permissions()
        role = app.user_role()
        self.refresh_customer_cart_bar()

        matched_products = []
        for product in app.products:
            if self.category == "Best Seller":
                if product["name"] not in BEST_SELLER_PRODUCTS:
                    continue
            elif self.category != "Semua" and product["category"] != self.category:
                continue
            if self.query.lower() not in product["name"].lower():
                continue
            matched_products.append(product)

        if not matched_products:
            empty_card = Card(
                orientation="vertical", padding=dp(24), spacing=dp(10),
                size_hint_y=None, height=dp(148), color=SURFACE,
                radius=12, border_color=BORDER,
            )
            empty_card.add_widget(Text(
                "Menu tidak ditemukan", size=15, bold=True, color=TEXT, align="center"
            ))
            empty_card.add_widget(Text(
                f"Tidak ada menu untuk pencarian '{self.query}' pada kategori '{self.category}'.",
                size=12, color=MUTED, align="center"
            ))
            empty_card.add_widget(button("Tampilkan semua menu", self.reset_search, False, 38))
            self.grid.add_widget(empty_card)
            return

        card_height = dp(188 if perms["can_manage_products"] else 156)
        for product in matched_products:
            pid = product["id"]
            stok = int(product["stok"])
            qty_in_cart = app.cart.get(pid, 0)
            is_out_of_stock = stok <= 0
            can_customize = product.get("category") in ("Kopi", "Non Kopi")
            image_width = dp(96 if self.grid.width < dp(480) else 112)

            card = Card(
                orientation="horizontal",
                padding=dp(14),
                spacing=dp(14),
                size_hint_y=None,
                height=card_height,
                color=SURFACE if not is_out_of_stock else SURFACE_ALT,
                radius=12,
                border_color=ACCENT if qty_in_cart > 0 else BORDER,
            )

            # Frame foto produk
            custom_image = product.get("image_path")
            image_name = PRODUCT_IMAGES.get(product["name"])
            bundled_image = PRODUCT_IMAGE_DIR / image_name if image_name else None
            image_path = Path(custom_image) if custom_image else bundled_image

            photo_frame = Card(
                size_hint=(None, 1),
                width=image_width,
                padding=dp(3),
                color=SURFACE_ALT,
                radius=8,
                border_color=BORDER,
            )
            if image_path is not None and image_path.exists():
                photo_frame.add_widget(Image(
                    source=str(image_path),
                    size_hint=(1, 1),
                    fit_mode="cover",
                ))
            else:
                photo_frame.color = ART_BY_CATEGORY.get(product["category"], ACCENT)
                photo_frame.add_widget(Text(
                    product["category"],
                    size=12, bold=True, align="center", color=ON_ACCENT,
                ))
            card.add_widget(photo_frame)

            # Detail produk di kanan
            details = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=1)

            is_best = product["name"] in BEST_SELLER_PRODUCTS
            cat_meta = f"{product['category']}  ·  Terlaris" if is_best else product["category"]
            details.add_widget(Text(
                cat_meta, size=11, color=ACCENT_TEXT if is_best else MUTED,
                bold=is_best, size_hint_y=None, height=dp(16),
            ))

            details.add_widget(Text(
                product["name"], size=15, bold=True, color=TEXT,
                size_hint_y=None, height=dp(24),
            ))

            if is_out_of_stock:
                stock_text = "Stok habis"
                stock_color = DANGER_TEXT
                stock_bold = True
            elif stok < 15:
                stock_text = f"Tersisa {stok} porsi"
                stock_color = WARNING_TEXT
                stock_bold = True
            else:
                stock_text = f"Stok {stok}"
                stock_color = MUTED
                stock_bold = False

            custom_note = app.get_item_note(pid) if can_customize else ""
            meta_line = f"{stock_text}  ·  {custom_note}" if custom_note else stock_text
            details.add_widget(Text(
                meta_line, size=11, bold=stock_bold, color=stock_color,
                size_hint_y=None, height=dp(16),
            ))

            details.add_widget(Text(
                rp(product["price"]), size=15, bold=True, color=TEXT,
                size_hint_y=None, height=dp(24),
            ))

            details.add_widget(BoxLayout())

            action_row = BoxLayout(
                orientation="horizontal", spacing=dp(6),
                size_hint_y=None, height=dp(36),
            )
            if role == "admin":
                btn_quick_stock = button(
                    "+ 10 stok",
                    lambda p_id=pid: self.quick_add_stock(p_id, 10),
                    False, 36,
                )
                action_row.add_widget(btn_quick_stock)
                if perms["can_manage_products"]:
                    delete_button = button(
                        "Hapus",
                        lambda p=product: self.confirm_delete_product(p),
                        False, 36, outline=True, outline_color=CORAL,
                    )
                    delete_button.size_hint_x = None
                    delete_button.width = dp(76)
                    action_row.add_widget(delete_button)
            elif is_out_of_stock:
                action_row.add_widget(Text(
                    "Tidak tersedia saat ini",
                    size=11, color=DANGER_TEXT,
                ))
            elif qty_in_cart > 0:
                btn_minus = button(
                    "−",
                    lambda p=product: self.minus_and_refresh(p),
                    False, 36,
                )
                btn_minus.size_hint_x = None
                btn_minus.width = dp(36)
                action_row.add_widget(btn_minus)

                action_row.add_widget(Text(
                    f"{qty_in_cart}", size=13, bold=True, color=TEXT,
                    size_hint=(None, 1), width=dp(28), align="center", mono=True,
                ))

                btn_plus = button(
                    "+",
                    lambda p=product: self.add_and_refresh(p),
                    True, 36,
                )
                btn_plus.size_hint_x = None
                btn_plus.width = dp(36)
                action_row.add_widget(btn_plus)

                if can_customize:
                    btn_custom = button(
                        "Racik",
                        lambda p=product: self.open_customize_item(p),
                        False, 36,
                    )
                    action_row.add_widget(btn_custom)
            else:
                add_label_text = "Pesan" if role == "pelanggan" else "Tambah"
                btn_add = button(
                    add_label_text,
                    lambda p=product: self.add_and_refresh(p),
                    True, 36,
                )
                action_row.add_widget(btn_add)

            details.add_widget(action_row)
            card.add_widget(details)
            self.grid.add_widget(card)

    def confirm_delete_product(self, product):
        """Konfirmasi pengarsipan produk dari katalog aktif."""
        content = BoxLayout(
            orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(12)
        )
        content.add_widget(Text(
            f"Arsipkan produk '{product['name']}' dari katalog?\n"
            "Menu tidak akan tampil di kasir, tetapi riwayat transaksi lama tetap tersimpan.",
            align="left", size=13, color=TEXT
        ))
        popup = themed_popup(
            "Hapus produk", content,
            size_hint=(None, None), width=dp(420), height=dp(224),
            auto_dismiss=False,
        )
        actions = BoxLayout(
            size_hint_y=None, height=dp(40), spacing=dp(8)
        )
        actions.add_widget(button("Batal", popup.dismiss, False, 40))
        actions.add_widget(button(
            "Ya, hapus", lambda: self.delete_product(product, popup), True, 40
        ))
        content.add_widget(actions)
        popup.open()

    def delete_product(self, product, popup):
        app = self.manager.app
        try:
            app.delete_product(product["id"])
        except Exception as error:
            app.notice(f"Produk gagal dihapus:\n{error}")
            return

        popup.dismiss()
        self.render_products()
        app.notice(f"Produk '{product['name']}' telah diarsipkan dari katalog.")

    def add_and_refresh(self, product):
        self.manager.app.add_product(product)
        self.render_products()

    def quick_add_stock(self, product_id, quantity=10):
        app = self.manager.app
        try:
            app.add_stock(product_id, quantity)
            self.render_products()
        except Exception as error:
            app.notice(str(error))

    def minus_and_refresh(self, product):
        self.manager.app.change_qty(product["id"], -1)
        self.render_products()

    def claim_customer_voucher(self, code):
        app = self.manager.app
        rule = VOUCHER_CODES.get(code)
        if not rule:
            return
        app.voucher_code = code
        self.render()
        app.notice(
            f"Voucher {code} dipilih ({rule['label']}).\n"
            "Potongan dihitung otomatis di keranjang saat syarat terpenuhi."
        )

    def refresh_customer_cart_bar(self):
        holder = getattr(self, "customer_cart_holder", None)
        if holder is None:
            return
        holder.clear_widgets()
        app = self.manager.app
        if app.user_role() != "pelanggan" or not app.cart:
            holder.height = dp(0)
            return

        holder.height = dp(56)
        total_qty = sum(app.cart.values())
        bar = Card(
            orientation="horizontal",
            padding=[dp(16), dp(8), dp(16), dp(8)],
            spacing=dp(12),
            size_hint=(1, None),
            height=dp(52),
            color=SURFACE,
            radius=10,
            border_color=ACCENT,
        )
        bar.add_widget(Text(
            f"{total_qty} item dipilih  ·  Subtotal {rp(app.cart_total())}",
            size=13, bold=True, color=TEXT,
        ))
        go_cart_btn = button(
            "Buka keranjang",
            lambda: app.go("cart"),
            True, 36,
        )
        go_cart_btn.size_hint_x = None
        go_cart_btn.width = dp(148)
        bar.add_widget(go_cart_btn)
        holder.add_widget(bar)

    def open_customize_item(self, product):
        """Modal pilihan takaran gula, es, dan catatan barista."""
        app = self.manager.app
        if product.get("category") not in ("Kopi", "Non Kopi"):
            app.notice("Racikan hanya tersedia untuk kategori minuman.")
            return
        pid = product["id"]
        is_drink = True
        selected = {
            "sugar": SUGAR_LEVELS[0],
            "ice": ICE_LEVELS[0],
        }

        content = BoxLayout(orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(10))
        sugar_btns = {}
        ice_btns = {}

        content.add_widget(Text(
            "Takaran gula", size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))
        sugar_row = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(36))
        for s_opt in SUGAR_LEVELS:
            sugar_btns[s_opt] = button(
                s_opt, lambda val=s_opt: select_sugar(val), False, 36
            )
            sugar_btns[s_opt].font_size = dp(11)
            sugar_row.add_widget(sugar_btns[s_opt])
        content.add_widget(sugar_row)

        content.add_widget(Text(
            "Takaran es / suhu", size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))
        ice_row = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(36))
        for i_opt in ICE_LEVELS:
            ice_btns[i_opt] = button(
                i_opt, lambda val=i_opt: select_ice(val), False, 36
            )
            ice_btns[i_opt].font_size = dp(11)
            ice_row.add_widget(ice_btns[i_opt])
        content.add_widget(ice_row)

        content.add_widget(Text(
            "Catatan tambahan (opsional)", size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))
        note_input = text_input(
            text="",
            hint_text="Contoh: Es dipisah, tanpa sedotan",
            height=40,
            font_size=12,
        )
        content.add_widget(note_input)

        popup = themed_popup(
            f"Racikan · {product['name']}",
            content,
            size_hint=(None, None),
            width=dp(440),
            height=dp(360),
            auto_dismiss=True,
        )

        def refresh_custom_buttons():
            for name, btn in sugar_btns.items():
                active = selected["sugar"] == name
                btn._bg_color.rgba = ACCENT if active else SURFACE
                btn._bg_default = list(ACCENT if active else SURFACE)
                btn._text_default = list(ON_ACCENT if active else TEXT)
                btn.color = ON_ACCENT if active else TEXT
            for name, btn in ice_btns.items():
                active = selected["ice"] == name
                btn._bg_color.rgba = ACCENT if active else SURFACE
                btn._bg_default = list(ACCENT if active else SURFACE)
                btn._text_default = list(ON_ACCENT if active else TEXT)
                btn.color = ON_ACCENT if active else TEXT

        def select_sugar(val):
            selected["sugar"] = val
            refresh_custom_buttons()

        def select_ice(val):
            selected["ice"] = val
            refresh_custom_buttons()

        def save_custom():
            parts = []
            if is_drink:
                parts.append(selected["sugar"])
                parts.append(selected["ice"])
            extra = note_input.text.strip()
            if extra:
                parts.append(extra)
            app.set_item_note(pid, ", ".join(parts))
            popup.dismiss()

        refresh_custom_buttons()
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        actions.add_widget(button("Batal", popup.dismiss, False, 40))
        actions.add_widget(button("Simpan racikan", save_custom, True, 40))
        content.add_widget(actions)
        popup.open()


class CartPage(Page):
    """Halaman Keranjang Pesanan dengan ringkasan tagihan bersih dan baris item sejajar."""

    def on_pre_enter(self, *_):
        self.render()

    def render(self):
        self.content.clear_widgets()
        app = self.manager.app
        perms = app.role_permissions()
        self.heading("Keranjang pesanan", "Periksa daftar menu, layanan meja, dan total pembayaran")

        if not app.cart:
            empty_card = Card(
                orientation="vertical",
                padding=dp(28),
                spacing=dp(12),
                size_hint=(1, None),
                height=dp(164),
                color=SURFACE,
                radius=12,
                border_color=BORDER,
            )
            empty_card.add_widget(Text(
                "Belum ada menu di keranjang",
                size=16, bold=True, color=TEXT, align="center",
            ))
            empty_card.add_widget(Text(
                "Buka katalog menu untuk mulai mencatat pesanan baru.",
                size=13, color=MUTED, align="center",
            ))
            open_btn = button(
                "Buka katalog menu",
                lambda: app.go("products"), True, 40,
            )
            empty_card.add_widget(open_btn)
            self.content.add_widget(empty_card)
            return

        # 1. Grid 2 Panel: Detail Meja & Layanan (Kiri) + Ringkasan Tagihan & Voucher (Kanan)
        grid_top = GridLayout(
            cols=2, spacing=dp(16), size_hint=(1, None), height=dp(196)
        )

        def adapt_summary_grid(grid, width):
            grid.cols = _responsive_columns(width, dp(320), 2, dp(16))
            grid.height = dp(196 if grid.cols == 2 else 408)

        grid_top.bind(width=adapt_summary_grid)
        adapt_summary_grid(grid_top, grid_top.width)

        # Panel Kiri: Pelanggan/Meja + Tipe Layanan
        left_box = Card(
            orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(10),
            size_hint=(1, 1), color=SURFACE, radius=12, border_color=BORDER,
        )
        customer_label_text = (
            "Nama pelanggan / nomor meja (wajib)"
            if perms["require_customer_label"]
            else "Nama pelanggan / nomor meja"
        )
        left_box.add_widget(Text(
            customer_label_text, size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))
        customer_input = text_input(
            text=getattr(app, "customer_name", ""),
            hint_text=f"Contoh: Meja 04 / Budi (maks. {MAX_CUSTOMER_LABEL_LENGTH})",
            height=40, font_size=13,
        )

        def on_customer_change(instance, val):
            if len(val) > MAX_CUSTOMER_LABEL_LENGTH:
                cursor_column, cursor_row = instance.cursor
                val = val[:MAX_CUSTOMER_LABEL_LENGTH]
                instance.text = val
                instance.cursor = (
                    min(cursor_column, MAX_CUSTOMER_LABEL_LENGTH), cursor_row
                )
            app.customer_name = val

        customer_input.bind(text=on_customer_change)
        left_box.add_widget(customer_input)

        left_box.add_widget(Text(
            "Jenis layanan", size=12, color=TEXT_SECONDARY,
            size_hint_y=None, height=dp(18),
        ))
        active_order_type = getattr(app, "order_type", "Dine-In")
        type_row = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(38))
        for opt_type, opt_label in (
            ("Dine-In", "Makan di tempat"),
            ("Take Away", "Bawa pulang"),
        ):
            is_selected = active_order_type == opt_type
            type_row.add_widget(button(
                opt_label,
                lambda t=opt_type: app.set_order_type(t),
                is_selected, 38,
            ))
        left_box.add_widget(type_row)
        grid_top.add_widget(left_box)

        # Panel Kanan: Total Tagihan & Kode Voucher
        right_box = Card(
            orientation="vertical", padding=[dp(20), dp(16)], spacing=dp(8),
            size_hint=(1, 1), color=SURFACE, radius=12, border_color=BORDER,
        )
        total_items = sum(app.cart.values())
        subtotal_val = app.cart_subtotal()
        discount_val = app.cart_discount()

        top_meta = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(18))
        top_meta.add_widget(Text(
            f"Total tagihan  ·  {active_order_type}", size=12, color=MUTED,
        ))
        top_meta.add_widget(Text(
            f"{total_items} item", size=12, color=MUTED, align="right", mono=True,
            size_hint_x=None, width=dp(64),
        ))
        right_box.add_widget(top_meta)

        right_box.add_widget(Text(
            rp(app.cart_total()),
            size=28, bold=True, color=TEXT,
            size_hint_y=None, height=dp(36),
        ))

        if discount_val > 0:
            disc_note = f"Subtotal {rp(subtotal_val)}  ·  Voucher {app.voucher_code} −{rp(discount_val)}"
            disc_color = SUCCESS_TEXT
        else:
            voucher_hints = ", ".join(VOUCHER_CODES.keys())
            disc_note = f"Kode promo tersedia: {voucher_hints}"
            disc_color = MUTED
        right_box.add_widget(Text(
            disc_note, size=11, color=disc_color, size_hint_y=None, height=dp(18),
        ))

        voucher_row = BoxLayout(
            orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(38)
        )
        voucher_input = text_input(
            text=getattr(app, "voucher_code", ""),
            hint_text="Kode voucher",
            height=38, font_size=12,
        )
        voucher_input.size_hint_x = 1
        voucher_input.bind(
            on_text_validate=lambda instance: app.apply_voucher(instance.text)
        )
        voucher_row.add_widget(voucher_input)

        apply_voucher_btn = button(
            "Pakai",
            lambda: app.apply_voucher(voucher_input.text),
            False, 38,
        )
        apply_voucher_btn.size_hint_x = None
        apply_voucher_btn.width = dp(80)
        voucher_row.add_widget(apply_voucher_btn)

        if getattr(app, "voucher_code", ""):
            reset_voucher_btn = button(
                "Hapus",
                app.clear_voucher,
                False, 38, outline=True, outline_color=CORAL,
            )
            reset_voucher_btn.size_hint_x = None
            reset_voucher_btn.width = dp(72)
            voucher_row.add_widget(reset_voucher_btn)

        right_box.add_widget(voucher_row)
        grid_top.add_widget(right_box)
        self.content.add_widget(grid_top)

        # 2. Daftar Item Pesanan
        self.content.add_widget(Text(
            "Rincian item", size=15, bold=True, color=TEXT,
            size_hint_y=None, height=dp(22),
        ))

        for pid, qty in list(app.cart.items()):
            product = app.products_by_id[pid]
            can_customize = product.get("category") in ("Kopi", "Non Kopi")
            item_note = app.get_item_note(pid)
            row = Card(
                orientation="horizontal",
                padding=[dp(16), dp(12), dp(16), dp(12)],
                spacing=dp(12),
                size_hint_y=None,
                height=dp(76),
                color=SURFACE,
                radius=10,
                border_color=BORDER,
            )
            info = BoxLayout(orientation="vertical", spacing=dp(2))
            info.add_widget(Text(product["name"], size=14, bold=True, color=TEXT))
            sub_line = f"{qty} × {rp(product['price'])}  =  {rp(product['price'] * qty)}"
            if item_note:
                sub_line += f"  ·  {item_note}"
            info.add_widget(Text(
                sub_line, size=12, color=MUTED,
            ))
            row.add_widget(info)

            controls_row = BoxLayout(
                orientation="horizontal", spacing=dp(6),
                size_hint=(None, None),
                height=dp(38),
                width=dp(264 if can_customize else 190),
                pos_hint={"center_y": 0.5},
            )
            if can_customize:
                custom_btn = button(
                    "Racik",
                    lambda p=product: app.sm.get_screen("products").open_customize_item(p),
                    False, 38,
                )
                custom_btn.size_hint_x = None
                custom_btn.width = dp(68)
                controls_row.add_widget(custom_btn)

            btn_sub = button(
                "−",
                lambda p=pid: app.change_qty(p, -1),
                False, 38,
            )
            btn_sub.size_hint_x = None
            btn_sub.width = dp(38)
            controls_row.add_widget(btn_sub)

            qty_input = text_input(
                text=str(qty), height=38, font_size=13,
                input_filter="int", halign="center",
            )
            qty_input.size_hint_x = None
            qty_input.width = dp(52)

            def apply_qty(*_, product_id=pid, field=qty_input):
                app.set_qty(product_id, field.text)

            qty_input.bind(on_text_validate=apply_qty)
            controls_row.add_widget(qty_input)

            apply_button = button("Set", apply_qty, False, 38)
            apply_button.size_hint_x = None
            apply_button.width = dp(46)
            controls_row.add_widget(apply_button)

            btn_add = button(
                "+",
                lambda p=pid: app.change_qty(p, 1),
                True, 38,
            )
            btn_add.size_hint_x = None
            btn_add.width = dp(38)
            controls_row.add_widget(btn_add)

            ctrl_fixed_w = dp(264 if can_customize else 190)

            def adapt_cart_item(
                _widget, width, item_row=row, item_info=info,
                controls=controls_row, fixed_w=ctrl_fixed_w,
            ):
                narrow = width < dp(620)
                item_row.orientation = "vertical" if narrow else "horizontal"
                item_row.height = dp(116 if narrow else 76)
                item_info.size_hint_y = None if narrow else 1
                item_info.height = dp(44 if narrow else 0)
                if narrow:
                    controls.size_hint_x = 1
                    controls.pos_hint = {}
                else:
                    controls.size_hint_x = None
                    controls.width = fixed_w
                    controls.pos_hint = {"center_y": 0.5}

            row.bind(width=adapt_cart_item)
            adapt_cart_item(row, row.width)
            row.add_widget(controls_row)
            self.content.add_widget(row)

        # 3. Baris Aksi Utama (1 Primary + 1 Secondary)
        total_label = rp(app.cart_total())
        checkout_label = (
            f"Buat pesanan & bayar  ·  {total_label}"
            if perms["require_customer_label"]
            else f"Lanjut pembayaran  ·  {total_label}"
        )
        footer_actions = BoxLayout(
            orientation="horizontal", spacing=dp(12),
            size_hint=(1, None), height=dp(44),
        )
        clear_btn = button(
            "Kosongkan", app.clear_cart, False, 44, outline=True, outline_color=CORAL
        )
        clear_btn.size_hint_x = None
        clear_btn.width = dp(136)
        pay_btn = button(checkout_label, app.checkout, True, 44)
        footer_actions.add_widget(clear_btn)
        footer_actions.add_widget(pay_btn)
        self.content.add_widget(footer_actions)


class ReportsPage(Page):
    """Halaman Riwayat Transaksi dan Rekap Laporan Penjualan Minimalis."""

    def on_pre_enter(self, *_):
        self.render()

    def render(self):
        self.content.clear_widgets()
        app = self.manager.app
        perms = app.role_permissions()

        period_labels = dict(REPORT_PERIODS)
        active_period = app.report_period
        active_label = period_labels.get(active_period, "Harian")
        filtered_orders = list(getattr(app, "report_orders", []))
        period_total = sum(order["total"] for order in filtered_orders)
        avg_order = (period_total / len(filtered_orders)) if filtered_orders else 0.0

        export_btn = button(
            "Ekspor CSV",
            app.export_report_csv,
            False, 38,
        )
        export_btn.size_hint_x = None
        export_btn.width = dp(124)
        export_btn.pos_hint = {"center_y": 0.5}
        self.heading(
            "Laporan penjualan",
            f"Periode {active_label.lower()}  ·  {app.report_range_label()}",
            trailing=export_btn,
        )

        # Filter Periode Segmented
        filter_row = GridLayout(
            cols=4, spacing=dp(8), size_hint_y=None, height=dp(38)
        )
        for period, label in REPORT_PERIODS:
            is_active = active_period == period
            filter_row.add_widget(button(
                label,
                lambda p=period: app.set_report_period(p),
                is_active, 38,
            ))
        self.content.add_widget(filter_row)

        # 3 Compact Stat Cards untuk Periode Aktif
        summary_grid = GridLayout(cols=3, spacing=dp(12), size_hint_y=None)
        summary_grid.bind(minimum_height=summary_grid.setter("height"))
        _configure_responsive_grid(summary_grid, dp(200), 3, dp(12))
        summary_grid.add_widget(dashboard_hero_card(
            f"Omzet {active_label.lower()}",
            rp(period_total),
            app.report_range_label(),
            height=104,
        ))
        summary_grid.add_widget(dashboard_hero_card(
            "Jumlah transaksi",
            f"{len(filtered_orders)}",
            "Nota tercatat pada periode ini",
            height=104,
        ))
        summary_grid.add_widget(dashboard_hero_card(
            "Rata-rata per nota",
            rp(avg_order),
            "Nilai transaksi rata-rata",
            height=104,
        ))
        self.content.add_widget(summary_grid)

        # Top Menu Terlaris
        top_products = list(getattr(app, "report_top_products", []))
        if top_products:
            top_card = Card(
                orientation="vertical",
                padding=[dp(20), dp(14), dp(20), dp(14)],
                spacing=dp(6),
                size_hint_y=None,
                height=dp(44 + len(top_products) * 28),
                color=SURFACE,
                radius=12,
                border_color=BORDER,
            )
            top_card.add_widget(Text(
                f"Menu terlaris ({active_label.lower()})",
                size=14, bold=True, color=TEXT,
                size_hint_y=None, height=dp(22),
            ))
            for idx, item in enumerate(top_products, start=1):
                item_row = BoxLayout(
                    orientation="horizontal", size_hint_y=None, height=dp(22), spacing=dp(8)
                )
                item_row.add_widget(Text(
                    f"{idx}.  {item['name']}  ·  {item['category']}",
                    size=12, bold=(idx == 1), color=TEXT if idx == 1 else TEXT_SECONDARY,
                ))
                item_row.add_widget(Text(
                    f"{item['qty']} terjual  ·  {rp(item['revenue'])}",
                    size=12, bold=(idx == 1), color=TEXT if idx == 1 else MUTED,
                    align="right", mono=True, size_hint_x=None, width=dp(210),
                ))
                top_card.add_widget(item_row)
            self.content.add_widget(top_card)

        if app.report_loading:
            self.content.add_widget(Text(
                "Memuat laporan...", size=13, color=MUTED, align="center",
                size_hint_y=None, height=dp(80)
            ))
            return

        if app.report_error:
            error_card = Card(
                orientation="vertical", padding=dp(20), spacing=dp(8),
                size_hint_y=None, height=dp(148), color=SURFACE,
                radius=12, border_color=DANGER_TEXT,
            )
            error_card.add_widget(Text(
                "Laporan tidak dapat dimuat", size=15, bold=True,
                color=DANGER_TEXT, align="center"
            ))
            error_card.add_widget(Text(
                app.report_error, size=12, color=MUTED, align="center"
            ))
            error_card.add_widget(button(
                "Coba lagi",
                lambda: app.set_report_period(app.report_period),
                True, 38
            ))
            self.content.add_widget(error_card)
            return

        self.content.add_widget(Text(
            "Riwayat nota", size=15, bold=True, color=TEXT,
            size_hint_y=None, height=dp(22),
        ))

        if not filtered_orders:
            empty_card = Card(
                orientation="vertical", padding=dp(24), spacing=dp(6),
                size_hint_y=None, height=dp(104), color=SURFACE,
                radius=12, border_color=BORDER,
            )
            empty_card.add_widget(Text(
                f"Belum ada transaksi {active_label.lower()}",
                size=14, bold=True, color=TEXT_SECONDARY, align="center"
            ))
            empty_card.add_widget(Text(
                "Nota pembayaran yang selesai di keranjang akan otomatis muncul di sini.",
                size=12, color=MUTED, align="center"
            ))
            self.content.add_widget(empty_card)
            return

        for order in filtered_orders:
            row = Card(
                orientation="horizontal",
                padding=[dp(16), dp(12), dp(16), dp(12)],
                spacing=dp(12),
                size_hint_y=None,
                height=dp(76),
                color=SURFACE,
                radius=10,
                border_color=BORDER,
            )

            left_info = BoxLayout(orientation="vertical", spacing=dp(4))
            top_meta = BoxLayout(
                orientation="horizontal", size_hint_y=None, height=dp(22), spacing=dp(8)
            )
            top_meta.add_widget(Text(
                f"{order['id']}", size=13, bold=True, color=TEXT, mono=True,
                size_hint_x=None, width=dp(76),
            ))
            cust_str = order.get("customer_name") or "Pelanggan umum"
            svc_str = order.get("tipe_pesanan", "Dine-In")
            top_meta.add_widget(Text(
                f"{order['date']} {order['time']}  ·  {cust_str} ({svc_str})",
                size=12, color=MUTED,
            ))
            left_info.add_widget(top_meta)

            voucher_tag = (
                f"  ·  Voucher {order['kode_voucher']} (−{rp(order['diskon'])})"
                if order.get("diskon", 0) > 0
                else ""
            )
            kembalian_info = (
                f"  ·  Kembalian {rp(order['kembalian'])}"
                if order.get("kembalian", 0) > 0
                else ""
            )
            left_info.add_widget(Text(
                f"{rp(order['total'])}  ·  {order.get('payment', '-')}{voucher_tag}{kembalian_info}",
                size=13, bold=True, color=TEXT,
                size_hint_y=None, height=dp(20),
            ))
            row.add_widget(left_info)

            right_actions = BoxLayout(
                orientation="horizontal",
                size_hint=(None, None),
                height=dp(36),
                width=dp(196 if perms["can_delete_orders"] else 108),
                spacing=dp(8),
                pos_hint={"center_y": 0.5},
            )
            struk_btn = button(
                "Lihat struk",
                lambda o=order: app.show_saved_receipt(o),
                False, 36,
            )
            right_actions.add_widget(struk_btn)
            if perms["can_delete_orders"]:
                del_btn = button(
                    "Hapus",
                    lambda o=order: app.confirm_delete_order(o),
                    False, 36, outline=True, outline_color=CORAL,
                )
                del_btn.size_hint_x = None
                del_btn.width = dp(80)
                right_actions.add_widget(del_btn)

            act_fixed_w = dp(196 if perms["can_delete_orders"] else 108)

            def adapt_order_row(
                _widget, width, order_card=row, actions_box=right_actions,
                fixed_w=act_fixed_w,
            ):
                narrow = width < dp(600)
                order_card.orientation = "vertical" if narrow else "horizontal"
                order_card.height = dp(116 if narrow else 76)
                if narrow:
                    actions_box.size_hint_x = 1
                    actions_box.pos_hint = {}
                else:
                    actions_box.size_hint_x = None
                    actions_box.width = fixed_w
                    actions_box.pos_hint = {"center_y": 0.5}

            row.bind(width=adapt_order_row)
            adapt_order_row(row, row.width)
            row.add_widget(right_actions)
            self.content.add_widget(row)
