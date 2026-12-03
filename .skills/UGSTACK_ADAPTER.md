# UG-Stack Skill Adapter (Python / Flet 0.23.1)

Saat menerapkan skill apa pun di folder `.skills/` pada repositori `ugstack-v8`, WAJIB patuhi penyesuaian berikut (prioritaskan `GEMINI.md` jika terjadi konflik):

1. **Runtime & API Flet 0.23.1**:
   - Gunakan `ft.colors.*` dan `ft.icons.*` (huruf kecil). JANGAN gunakan API Flet 0.25+ (`ft.Colors`, `ft.Icons`).
   - Terapkan prinsip desain (hierarki, kontras, spacing, tipografi) ke widget Flet: `ft.Container`, `ft.ResponsiveRow`, `ft.Column`, `ft.Row`, `ft.ElevatedButton`, `ft.OutlinedButton`.
2. **Warna, Permukaan & Responsivitas**:
   - Gunakan token semantik Flet (`ft.colors.BACKGROUND`, `SURFACE`, `SURFACE_VARIANT`, `OUTLINE`, `PRIMARY`, `ON_PRIMARY`, `ON_SURFACE`, `ON_SURFACE_VARIANT`, `ERROR`) yang terpusat di `components/ui.py` dan `components/dashboard_theme.py` agar mode Light & Dark tetap konsisten.
   - Pertahankan gaya flat (`elevation=0`) dengan border `1px` (`ft.border.all(1, ft.colors.OUTLINE)`), serta layout responsif desktop + mobile (`mobile: bool`, `page_pad(page, mobile)`).
3. **Bilingual i18n (`id` / `en`)**:
   - Semua string UI baru wajib dipasangkan di `content/i18n_ui_pairs.py` atau `content/i18n_content_en.py`, dan panggil `translate_tree(control, getattr(page, "_ug_lang", "id"))` sebelum `update()`.
4. **Batas Arsitektur & Keamanan**:
   - Jangan duplikasi logika `services/` ke dalam `views/`, jangan ubah algoritma kustom di `services/algorithms.py`, jangan ubah sistem login kode 60 detik di `services/admin_code.py`, dan pertahankan export `app` tingkat atas di `main.py`.
5. **Verifikasi Wajib**:
   - Setiap selesai mengubah kode, jalankan:
     `python -m unittest discover -s tests -v`
