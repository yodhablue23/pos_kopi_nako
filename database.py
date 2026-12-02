"""Lapisan akses database POS Kopi Nako.

File ini bertanggung jawab mengelola seluruh operasi database (CRUD: Create, Read, Update, Delete).
Mendukung dua engine secara mulus:
1. SQLite: Menggunakan pustaka standar Python (sqlite3), tanpa perlu XAMPP.
2. MySQL: Menggunakan mysql.connector jika diaktifkan di db_config.py.
"""
from datetime import datetime, timedelta
import hashlib
import hmac
import secrets
import sqlite3
import unicodedata

from db_config import DB_ENGINE, SQLITE_DB_PATH, MYSQL_CONFIG
from config import SEED_PRODUCTS

# Batas stok maksimum untuk setiap produk.
MAX_PRODUCT_STOCK = 100
MAX_PRODUCT_NAME_LENGTH = 80
MAX_CUSTOMER_LABEL_LENGTH = 40
_PRODUCT_NAME_PUNCTUATION = frozenset("&+-/().,'")
_CUSTOMER_LABEL_PUNCTUATION = frozenset("#-/.,'")


def normalize_product_name(name):
    """Membersihkan dan memvalidasi nama produk untuk katalog POS."""
    if name is None:
        raise ValueError("Nama produk wajib diisi.")

    name = unicodedata.normalize("NFC", str(name))
    if any(
        unicodedata.category(char).startswith("C")
        or unicodedata.category(char) in ("Zl", "Zp")
        for char in name
    ):
        raise ValueError("Nama produk tidak boleh mengandung karakter kontrol atau baris baru.")

    name = " ".join(name.split())
    if not name:
        raise ValueError("Nama produk wajib diisi.")
    if len(name) > MAX_PRODUCT_NAME_LENGTH:
        raise ValueError(
            f"Nama produk maksimal {MAX_PRODUCT_NAME_LENGTH} karakter."
        )

    has_alphanumeric = False
    for char in name:
        category = unicodedata.category(char)
        if char.isspace() or category.startswith("M"):
            continue
        if category.startswith(("L", "N")):
            has_alphanumeric = True
            continue
        if char not in _PRODUCT_NAME_PUNCTUATION:
            raise ValueError(
                "Nama produk hanya boleh berisi huruf, angka, spasi, "
                "dan tanda baca umum."
            )

    if not has_alphanumeric:
        raise ValueError("Nama produk harus mengandung huruf atau angka.")
    return name


def normalize_customer_label(value):
    """Membersihkan dan memvalidasi nama pelanggan atau nomor meja untuk struk."""
    if value is None:
        return ""

    label = unicodedata.normalize("NFC", str(value))
    if any(unicodedata.category(char).startswith("C") for char in label):
        raise ValueError("Nama pelanggan/no. meja tidak boleh berisi karakter kontrol.")

    label = " ".join(label.split())
    if not label:
        return ""
    if len(label) > MAX_CUSTOMER_LABEL_LENGTH:
        raise ValueError(
            f"Nama pelanggan/no. meja maksimal "
            f"{MAX_CUSTOMER_LABEL_LENGTH} karakter."
        )

    has_alphanumeric = False
    for char in label:
        category = unicodedata.category(char)
        if char.isspace() or category.startswith("M"):
            continue
        if category.startswith(("L", "N")):
            has_alphanumeric = True
            continue
        if char not in _CUSTOMER_LABEL_PUNCTUATION:
            raise ValueError(
                "Nama pelanggan/no. meja hanya boleh berisi huruf, angka, "
                "spasi, dan tanda baca umum (# - / . , ')."
            )

    if not has_alphanumeric:
        raise ValueError("Nama pelanggan/no. meja harus berisi huruf atau angka.")
    return label


def normalize_email(value):
    """Membersihkan dan memvalidasi format alamat email pelanggan."""
    email = str(value or "").strip().lower()
    if not email:
        raise ValueError("Alamat email wajib diisi.")
    if len(email) > 120:
        raise ValueError("Alamat email maksimal 120 karakter.")
    if any(ch.isspace() for ch in email) or "@" not in email:
        raise ValueError("Format email tidak valid.")
    local, domain = email.split("@", 1)
    if not local or not domain or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("Format email tidak valid.")
    return email


# Coba impor mysql.connector jika tersedia di sistem
try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    MySQLError = Exception


class Database:
    """Pengelola koneksi dan operasi database POS Kopi Nako."""

    @staticmethod
    def _password_matches(password, password_hash):
        """Memverifikasi password dengan format hash yang digunakan aplikasi."""
        try:
            algorithm, iteration_text, salt, expected = password_hash.split("$", 3)
            if algorithm != "pbkdf2_sha256":
                return False
            actual = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"),
                salt.encode("utf-8"), int(iteration_text)
            ).hex()
            return hmac.compare_digest(actual, expected)
        except (ValueError, TypeError, AttributeError):
            return False

    def __init__(self):
        # Tentukan engine database yang aktif
        if DB_ENGINE == "mysql" and MYSQL_AVAILABLE:
            self.engine = "mysql"
        else:
            self.engine = "sqlite"

    def connect(self):
        """Membuka koneksi baru ke database yang sedang aktif."""
        if self.engine == "sqlite":
            # sqlite3.Row memungkinkan akses data menggunakan nama kolom, contoh: row['nama']
            conn = sqlite3.connect(str(SQLITE_DB_PATH))
            conn.row_factory = sqlite3.Row
            return conn
        else:
            return mysql.connector.connect(**MYSQL_CONFIG)

    def _prepare_sql(self, sql):
        """Menyesuaikan tanda parameter SQL.
        
        SQLite menggunakan tanda tanya (?), sedangkan MySQL menggunakan (%s).
        """
        if self.engine == "sqlite":
            return sql.replace("%s", "?")
        return sql

    def initialize(self):
        """Membuat tabel-tabel utama dan mengisi data awal jika masih kosong.
        
        Tabel yang dibuat:
        1. akun: Menyimpan data pengguna kasir/admin dengan password yang di-hash.
        2. produk: Menyimpan daftar menu, kategori, harga, dan sisa stok barang.
        3. transaksi: Menyimpan nota penjualan (tanggal, total belanja, metode pembayaran, bayar, kembalian).
        4. detail_transaksi: Menyimpan rincian item barang yang dibeli per transaksi.
        """
        conn = self.connect()
        try:
            cur = conn.cursor()

            # 1. Pembuatan Tabel Akun (Pengguna & Kasir)
            if self.engine == "sqlite":
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS akun (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE,
                        nama TEXT NOT NULL DEFAULT 'Kasir',
                        role TEXT NOT NULL DEFAULT 'kasir',
                        password_hash TEXT NOT NULL,
                        email TEXT,
                        reset_otp_hash TEXT,
                        reset_otp_expires_at TEXT,
                        dibuat_pada TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )"""
                )
                for alter_sql in (
                    "ALTER TABLE akun ADD COLUMN email TEXT",
                    "ALTER TABLE akun ADD COLUMN reset_otp_hash TEXT",
                    "ALTER TABLE akun ADD COLUMN reset_otp_expires_at TEXT",
                ):
                    try:
                        cur.execute(alter_sql)
                    except sqlite3.OperationalError as error:
                        if "duplicate column" not in str(error).lower():
                            raise
            else:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS akun (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        username VARCHAR(50) NOT NULL UNIQUE,
                        nama VARCHAR(100) NOT NULL DEFAULT 'Kasir',
                        role VARCHAR(20) NOT NULL DEFAULT 'kasir',
                        password_hash VARCHAR(255) NOT NULL,
                        email VARCHAR(120) NULL,
                        reset_otp_hash VARCHAR(255) NULL,
                        reset_otp_expires_at VARCHAR(30) NULL,
                        dibuat_pada DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )"""
                )
                for alter_sql in (
                    "ALTER TABLE akun ADD COLUMN email VARCHAR(120) NULL",
                    "ALTER TABLE akun ADD COLUMN reset_otp_hash VARCHAR(255) NULL",
                    "ALTER TABLE akun ADD COLUMN reset_otp_expires_at VARCHAR(30) NULL",
                ):
                    try:
                        cur.execute(alter_sql)
                    except MySQLError as error:
                        if getattr(error, "errno", None) != 1060:
                            raise

            # 2. Pembuatan Tabel Produk
            if self.engine == "sqlite":
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS produk (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nama TEXT NOT NULL,
                        kategori TEXT NOT NULL,
                        harga REAL NOT NULL,
                        stok INTEGER NOT NULL,
                        image_path TEXT,
                        aktif INTEGER NOT NULL DEFAULT 1
                    )"""
                )
            else:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS produk (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        nama VARCHAR(100) NOT NULL,
                        kategori VARCHAR(50) NOT NULL,
                        harga DECIMAL(10,2) NOT NULL,
                        stok INT NOT NULL,
                        image_path VARCHAR(500) NULL,
                        aktif TINYINT(1) NOT NULL DEFAULT 1
                    )"""
                )

            # Migrasi tabel produk lama agar mendukung foto produk.
            if self.engine == "sqlite":
                try:
                    cur.execute("ALTER TABLE produk ADD COLUMN image_path TEXT")
                except sqlite3.OperationalError as error:
                    if "duplicate column" not in str(error).lower():
                        raise
            else:
                try:
                    cur.execute("ALTER TABLE produk ADD COLUMN image_path VARCHAR(500) NULL")
                except MySQLError as error:
                    # MySQL error 1060 berarti kolom sudah tersedia.
                    if getattr(error, "errno", None) != 1060:
                        raise

            # Migrasi aman: tandai produk aktif/nonaktif untuk penghapusan yang aman.
            # Produk nonaktif disembunyikan dari katalog, tetapi tetap tersedia untuk
            # JOIN detail transaksi sehingga nota dan laporan lama tidak rusak.
            if self.engine == "sqlite":
                try:
                    cur.execute(
                        "ALTER TABLE produk ADD COLUMN aktif INTEGER NOT NULL DEFAULT 1"
                    )
                except sqlite3.OperationalError as error:
                    if "duplicate column" not in str(error).lower():
                        raise
            else:
                try:
                    cur.execute(
                        "ALTER TABLE produk ADD COLUMN aktif TINYINT(1) NOT NULL DEFAULT 1"
                    )
                except MySQLError as error:
                    if getattr(error, "errno", None) != 1060:
                        raise

            # 3. Pembuatan Tabel Transaksi (Nota Induk Lengkap dengan Bayar, Kembalian, Voucher, & Tipe Pesanan)
            if self.engine == "sqlite":
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS transaksi (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tanggal TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        total REAL NOT NULL,
                        metode_pembayaran TEXT,
                        bayar REAL DEFAULT 0,
                        kembalian REAL DEFAULT 0,
                        customer_name TEXT,
                        diskon REAL DEFAULT 0,
                        kode_voucher TEXT DEFAULT '',
                        tipe_pesanan TEXT DEFAULT 'Dine-In'
                    )"""
                )
                # Migrasi aman: tambahkan kolom baru jika tabel lama sudah ada
                for alter_sql in (
                    "ALTER TABLE transaksi ADD COLUMN bayar REAL DEFAULT 0",
                    "ALTER TABLE transaksi ADD COLUMN kembalian REAL DEFAULT 0",
                    "ALTER TABLE transaksi ADD COLUMN customer_name TEXT",
                    "ALTER TABLE transaksi ADD COLUMN diskon REAL DEFAULT 0",
                    "ALTER TABLE transaksi ADD COLUMN kode_voucher TEXT DEFAULT ''",
                    "ALTER TABLE transaksi ADD COLUMN tipe_pesanan TEXT DEFAULT 'Dine-In'",
                ):
                    try:
                        cur.execute(alter_sql)
                    except sqlite3.OperationalError as error:
                        if "duplicate column" not in str(error).lower():
                            raise
            else:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS transaksi (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        total DECIMAL(10,2) NOT NULL,
                        metode_pembayaran VARCHAR(50),
                        bayar DECIMAL(10,2) DEFAULT 0,
                        kembalian DECIMAL(10,2) DEFAULT 0,
                        customer_name VARCHAR(40) NULL,
                        diskon DECIMAL(10,2) DEFAULT 0,
                        kode_voucher VARCHAR(30) DEFAULT '',
                        tipe_pesanan VARCHAR(20) DEFAULT 'Dine-In'
                    )"""
                )
                for alter_sql in (
                    "ALTER TABLE transaksi ADD COLUMN customer_name VARCHAR(40) NULL",
                    "ALTER TABLE transaksi ADD COLUMN diskon DECIMAL(10,2) DEFAULT 0",
                    "ALTER TABLE transaksi ADD COLUMN kode_voucher VARCHAR(30) DEFAULT ''",
                    "ALTER TABLE transaksi ADD COLUMN tipe_pesanan VARCHAR(20) DEFAULT 'Dine-In'",
                ):
                    try:
                        cur.execute(alter_sql)
                    except MySQLError as error:
                        if getattr(error, "errno", None) != 1060:
                            raise

            # 4. Pembuatan Tabel Detail Transaksi (Item Belanjaan)
            if self.engine == "sqlite":
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS detail_transaksi (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        transaksi_id INTEGER NOT NULL,
                        produk_id INTEGER NOT NULL,
                        jumlah INTEGER NOT NULL,
                        harga REAL NOT NULL,
                        FOREIGN KEY (transaksi_id) REFERENCES transaksi (id),
                        FOREIGN KEY (produk_id) REFERENCES produk (id)
                    )"""
                )
            else:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS detail_transaksi (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        transaksi_id INT NOT NULL,
                        produk_id INT NOT NULL,
                        jumlah INT NOT NULL,
                        harga DECIMAL(10,2) NOT NULL
                    )"""
                )

            # 5. Pembuatan Tabel Mutasi Stok (Audit keluar-masuk stok barang)
            if self.engine == "sqlite":
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS mutasi_stok (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tanggal TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        produk_id INTEGER NOT NULL,
                        tipe TEXT NOT NULL,
                        jumlah INTEGER NOT NULL,
                        stok_akhir INTEGER NOT NULL,
                        keterangan TEXT,
                        FOREIGN KEY (produk_id) REFERENCES produk (id)
                    )"""
                )
            else:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS mutasi_stok (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        produk_id INT NOT NULL,
                        tipe VARCHAR(20) NOT NULL,
                        jumlah INT NOT NULL,
                        stok_akhir INT NOT NULL,
                        keterangan VARCHAR(120)
                    )"""
                )

            # Isi produk awal (seed products) jika tabel masih kosong
            cur.execute("SELECT COUNT(*) FROM produk")
            count = cur.fetchone()[0]
            if count == 0:
                insert_sql = self._prepare_sql(
                    "INSERT INTO produk (nama, kategori, harga, stok) VALUES (%s, %s, %s, %s)"
                )
                cur.executemany(
                    insert_sql,
                    [(p["name"], p["category"], p["price"], p["stok"]) for p in SEED_PRODUCTS]
                )

            # Rapikan data lama: stok produk yang sudah terlanjur di atas batas
            # disesuaikan menjadi 100 agar seluruh data mengikuti aturan baru.
            clamp_sql = self._prepare_sql(
                "UPDATE produk SET stok = %s WHERE stok > %s"
            )
            cur.execute(clamp_sql, (MAX_PRODUCT_STOCK, MAX_PRODUCT_STOCK))

            # Pastikan 3 akun awal (admin, kasir, pelanggan) tersedia tanpa duplikat
            seed_accounts = [
                ("admin", "KopiNako123!", "Administrator", "admin"),
                ("kasir", "KasirNako123!", "Kasir Utama", "kasir"),
                ("pelanggan", "Pelanggan123!", "Pelanggan Mandiri", "pelanggan"),
            ]
            check_acc_sql = self._prepare_sql(
                "SELECT 1 FROM akun WHERE username = %s LIMIT 1"
            )
            insert_acc_sql = self._prepare_sql(
                "INSERT INTO akun (username, nama, role, password_hash) VALUES (%s, %s, %s, %s)"
            )
            iterations = 200000
            for username, raw_password, full_name, role in seed_accounts:
                cur.execute(check_acc_sql, (username,))
                if cur.fetchone() is None:
                    salt = secrets.token_hex(16)
                    digest = hashlib.pbkdf2_hmac(
                        "sha256",
                        raw_password.encode("utf-8"),
                        salt.encode("utf-8"),
                        iterations,
                    ).hex()
                    password_hash = f"pbkdf2_sha256${iterations}${salt}${digest}"
                    cur.execute(
                        insert_acc_sql,
                        (username, full_name, role, password_hash),
                    )

            conn.commit()
            cur.close()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def authenticate_user(self, username, password):
        """Memvalidasi login pengguna kasir/admin dengan verifikasi hash PBKDF2."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = self._prepare_sql(
                "SELECT id, username, nama, role, password_hash FROM akun WHERE username = %s LIMIT 1"
            )
            cur.execute(sql, (username.strip(),))
            row = cur.fetchone()
            cur.close()

            if not row:
                return None

            if self._password_matches(password, row["password_hash"]):
                return {
                    "id": int(row["id"]),
                    "username": row["username"],
                    "nama": row["nama"],
                    "role": row["role"],
                }
            return None
        finally:
            conn.close()

    def register_customer(self, username, full_name, email, password):
        """Mendaftarkan akun pelanggan baru dengan email untuk pemulihan OTP."""
        username = username.strip()
        full_name = full_name.strip()
        email = normalize_email(email)
        if not username or not full_name or not password:
            raise ValueError("Nama, username, email, dan password wajib diisi.")
        if len(username) > 50:
            raise ValueError("Username maksimal 50 karakter.")
        if len(full_name) > 100:
            raise ValueError("Nama maksimal 100 karakter.")
        if len(password) < 6:
            raise ValueError("Password minimal 6 karakter.")

        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            check_sql = self._prepare_sql(
                "SELECT 1 FROM akun WHERE username = %s LIMIT 1"
            )
            cur.execute(check_sql, (username,))
            if cur.fetchone() is not None:
                raise ValueError("Username sudah digunakan. Pilih username lain.")

            check_email_sql = self._prepare_sql(
                "SELECT 1 FROM akun WHERE LOWER(email) = LOWER(%s) LIMIT 1"
            )
            cur.execute(check_email_sql, (email,))
            if cur.fetchone() is not None:
                raise ValueError("Email sudah terdaftar. Gunakan email lain atau Lupa Password.")

            iterations = 200000
            salt = secrets.token_hex(16)
            digest = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                iterations,
            ).hex()
            password_hash = f"pbkdf2_sha256${iterations}${salt}${digest}"
            insert_sql = self._prepare_sql(
                "INSERT INTO akun (username, nama, role, password_hash, email) "
                "VALUES (%s, %s, 'pelanggan', %s, %s)"
            )
            cur.execute(insert_sql, (username, full_name, password_hash, email))
            conn.commit()
            cur.close()
            return self.authenticate_user(username, password)
        except sqlite3.IntegrityError:
            raise ValueError("Username sudah digunakan. Pilih username lain.")
        finally:
            conn.close()

    def create_customer_otp(self, identifier):
        """Membuat dan menyimpan kode OTP 6 digit (berlaku 5 menit) untuk akun pelanggan."""
        ident = str(identifier or "").strip()
        if not ident:
            raise ValueError("Masukkan Email atau Username akun pelanggan.")

        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            select_sql = self._prepare_sql(
                "SELECT id, username, nama, email FROM akun "
                "WHERE role = 'pelanggan' AND (LOWER(email) = LOWER(%s) OR username = %s) "
                "LIMIT 1"
            )
            cur.execute(select_sql, (ident, ident))
            row = cur.fetchone()
            if not row:
                raise ValueError("Akun pelanggan dengan email atau username tersebut tidak ditemukan.")

            email = str(row["email"] or "").strip()
            if not email:
                raise ValueError(
                    "Akun ini belum memiliki email terdaftar. Silakan hubungi Admin/Kasir atau daftar akun baru."
                )

            otp_code = f"{secrets.randbelow(1000000):06d}"
            iterations = 100000
            salt = secrets.token_hex(16)
            digest = hashlib.pbkdf2_hmac(
                "sha256", otp_code.encode("utf-8"),
                salt.encode("utf-8"), iterations
            ).hex()
            otp_hash = f"pbkdf2_sha256${iterations}${salt}${digest}"
            expires_at = (datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")

            update_sql = self._prepare_sql(
                "UPDATE akun SET reset_otp_hash = %s, reset_otp_expires_at = %s "
                "WHERE id = %s AND role = 'pelanggan'"
            )
            cur.execute(update_sql, (otp_hash, expires_at, row["id"]))
            conn.commit()
            cur.close()
            return {
                "username": row["username"],
                "nama": row["nama"],
                "email": email,
                "otp": otp_code,
                "expires_minutes": 5,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def reset_customer_password_with_otp(self, identifier, otp_code, new_password):
        """Mereset password akun pelanggan setelah memverifikasi kode OTP 6 digit."""
        ident = str(identifier or "").strip()
        otp_code = str(otp_code or "").strip()
        if not ident or not otp_code or not new_password:
            raise ValueError("Email/Username, kode OTP, dan password baru wajib diisi.")
        if not otp_code.isdigit() or len(otp_code) != 6:
            raise ValueError("Kode OTP harus terdiri dari 6 digit angka.")
        if len(new_password) < 6:
            raise ValueError("Password baru minimal 6 karakter.")

        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
                lock_clause = " FOR UPDATE"
            else:
                cur = conn.cursor()
                conn.execute("BEGIN IMMEDIATE")
                lock_clause = ""

            select_sql = self._prepare_sql(
                "SELECT id, reset_otp_hash, reset_otp_expires_at FROM akun "
                "WHERE role = 'pelanggan' AND (LOWER(email) = LOWER(%s) OR username = %s) "
                "LIMIT 1" + lock_clause
            )
            cur.execute(select_sql, (ident, ident))
            row = cur.fetchone()
            if not row or not row["reset_otp_hash"] or not row["reset_otp_expires_at"]:
                conn.rollback()
                cur.close()
                raise ValueError("Belum ada kode OTP aktif. Silakan klik 'KIRIM OTP' terlebih dahulu.")

            try:
                expires_dt = datetime.strptime(str(row["reset_otp_expires_at"]), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                expires_dt = datetime.min
            if datetime.now() > expires_dt:
                conn.rollback()
                cur.close()
                raise ValueError("Kode OTP sudah kedaluwarsa (lebih dari 5 menit). Silakan kirim ulang OTP.")

            if not self._password_matches(otp_code, row["reset_otp_hash"]):
                conn.rollback()
                cur.close()
                raise ValueError("Kode OTP tidak sesuai.")

            iterations = 200000
            salt = secrets.token_hex(16)
            digest = hashlib.pbkdf2_hmac(
                "sha256", new_password.encode("utf-8"),
                salt.encode("utf-8"), iterations
            ).hex()
            password_hash = f"pbkdf2_sha256${iterations}${salt}${digest}"

            update_sql = self._prepare_sql(
                "UPDATE akun SET password_hash = %s, reset_otp_hash = NULL, reset_otp_expires_at = NULL "
                "WHERE id = %s AND role = 'pelanggan'"
            )
            cur.execute(update_sql, (password_hash, row["id"]))
            changed = cur.rowcount == 1
            conn.commit()
            cur.close()
            return changed
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_products(self):
        """Mengambil seluruh daftar produk yang tersimpan di database."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            cur.execute(
                "SELECT id, nama, kategori, harga, stok, image_path "
                "FROM produk WHERE aktif = 1 ORDER BY id"
            )
            rows = cur.fetchall()
            cur.close()
            return [
                {
                    "id": row["id"],
                    "name": row["nama"],
                    "category": row["kategori"],
                    "price": float(row["harga"]),
                    "stok": int(row["stok"]),
                    "image_path": row["image_path"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_orders(self, start_at=None, end_at=None):
        """Mengambil riwayat transaksi, opsional dibatasi rentang waktu.

        Batas akhir bersifat eksklusif agar rentang laporan tidak tumpang tindih.
        Contoh: [2026-10-01 00:00:00, 2026-11-01 00:00:00).
        """
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = (
                "SELECT id, tanggal, total, metode_pembayaran, "
                "COALESCE(bayar, total) as bayar, "
                "COALESCE(kembalian, 0) as kembalian, "
                "COALESCE(customer_name, '') as customer_name, "
                "COALESCE(diskon, 0) as diskon, "
                "COALESCE(kode_voucher, '') as kode_voucher, "
                "COALESCE(tipe_pesanan, 'Dine-In') as tipe_pesanan "
                "FROM transaksi"
            )
            params = []
            conditions = []
            if start_at is not None:
                conditions.append("tanggal >= %s")
                params.append(start_at)
            if end_at is not None:
                conditions.append("tanggal < %s")
                params.append(end_at)
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY id DESC"

            cur.execute(self._prepare_sql(sql), tuple(params))
            rows = cur.fetchall()
            cur.close()
            orders = []
            for row in rows:
                raw_dt = row["tanggal"]
                if isinstance(raw_dt, datetime):
                    date_str = raw_dt.strftime("%Y-%m-%d")
                    time_str = raw_dt.strftime("%H:%M")
                elif isinstance(raw_dt, str):
                    parts = raw_dt.split(" ")
                    date_str = parts[0] if len(parts) > 0 else ""
                    time_str = parts[1][:5] if len(parts) > 1 else ""
                else:
                    date_str = ""
                    time_str = ""

                orders.append({
                    "id": f"KN-{row['id']}",
                    "date": date_str,
                    "time": time_str,
                    "total": float(row["total"]),
                    "payment": row["metode_pembayaran"] or "-",
                    "bayar": float(row["bayar"]),
                    "kembalian": float(row["kembalian"]),
                    "customer_name": row["customer_name"] or "",
                    "diskon": float(row["diskon"] or 0),
                    "kode_voucher": row["kode_voucher"] or "",
                    "tipe_pesanan": row["tipe_pesanan"] or "Dine-In",
                })
            return orders
        finally:
            conn.close()

    def create_product(self, name, category, price, stock, image_path=None):
        """Menyimpan produk baru beserta lokasi foto jika tersedia."""
        name = normalize_product_name(name)
        category = str(category or "").strip()
        try:
            price = float(price)
            stock = int(stock)
        except (TypeError, ValueError):
            raise ValueError("Harga harus angka dan stok harus bilangan bulat.")

        if category not in ("Kopi", "Non Kopi", "Makanan"):
            raise ValueError("Kategori produk tidak valid.")
        if price <= 0:
            raise ValueError("Harga harus lebih dari 0.")
        if stock < 0:
            raise ValueError("Stok tidak boleh negatif.")
        if stock > MAX_PRODUCT_STOCK:
            raise ValueError(f"Stok awal maksimal {MAX_PRODUCT_STOCK} item.")

        conn = self.connect()
        try:
            cur = conn.cursor()
            sql = self._prepare_sql(
                "INSERT INTO produk (nama, kategori, harga, stok, image_path) "
                "VALUES (%s, %s, %s, %s, %s)"
            )
            cur.execute(sql, (name, category, price, stock, image_path))
            product_id = cur.lastrowid
            conn.commit()
            cur.close()
            return {
                "id": int(product_id),
                "name": name,
                "category": category,
                "price": float(price),
                "stok": int(stock),
                "image_path": image_path,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_product(self, product_id):
        """Menonaktifkan produk dari katalog tanpa menghapus riwayat penjualannya."""
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            raise ValueError("Produk yang dipilih tidak valid.")
        if product_id <= 0:
            raise ValueError("Produk yang dipilih tidak valid.")

        conn = self.connect()
        try:
            cur = conn.cursor()
            sql = self._prepare_sql(
                "UPDATE produk SET aktif = 0 WHERE id = %s AND aktif = 1"
            )
            cur.execute(sql, (product_id,))
            if cur.rowcount != 1:
                raise ValueError("Produk tidak ditemukan atau sudah dihapus.")
            conn.commit()
            cur.close()
            return True
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def increase_stock(self, product_id, quantity):
        """Menambahkan stok produk secara atomik dan mengembalikan stok terbaru."""
        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            raise ValueError("Jumlah stok harus berupa bilangan bulat.")

        if product_id <= 0:
            raise ValueError("Produk tidak valid.")
        if quantity <= 0:
            raise ValueError("Jumlah stok masuk harus lebih dari 0.")

        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            # UPDATE bersyarat membuat pemeriksaan dan penambahan stok berjalan
            # atomik, sehingga dua proses bersamaan tetap tidak bisa melewati 100.
            update_sql = self._prepare_sql(
                "UPDATE produk SET stok = stok + %s "
                "WHERE id = %s AND stok + %s <= %s"
            )
            cur.execute(
                update_sql,
                (quantity, product_id, quantity, MAX_PRODUCT_STOCK),
            )
            updated_rows = cur.rowcount

            select_sql = self._prepare_sql(
                "SELECT id, nama, stok FROM produk WHERE id = %s"
            )
            cur.execute(select_sql, (product_id,))
            row = cur.fetchone()
            if row is None:
                raise ValueError("Produk tidak ditemukan.")
            if updated_rows == 0:
                current_stock = int(row["stok"])
                remaining = max(0, MAX_PRODUCT_STOCK - current_stock)
                raise ValueError(
                    f"Stok maksimal {MAX_PRODUCT_STOCK} item. "
                    f"Stok sekarang {current_stock}; maksimal bisa ditambah {remaining} item."
                )

            mutasi_sql = self._prepare_sql(
                "INSERT INTO mutasi_stok (tanggal, produk_id, tipe, jumlah, stok_akhir, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s)"
            )
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute(
                mutasi_sql,
                (now_str, int(row["id"]), "MASUK", quantity, int(row["stok"]), "Restock gudang/kasir"),
            )

            conn.commit()
            cur.close()
            return {
                "id": int(row["id"]),
                "name": row["nama"],
                "stok": int(row["stok"]),
                "added": quantity,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def save_order(
        self, cart, products_by_id, method, total, bayar=None, kembalian=None,
        customer_name=None, diskon=0.0, kode_voucher="", tipe_pesanan="Dine-In",
    ):
        """Menyimpan transaksi kasir dan mengurangi stok barang dalam satu transaksi atomik."""
        customer_name = normalize_customer_label(customer_name)
        diskon = max(0.0, float(diskon or 0.0))
        kode_voucher = str(kode_voucher or "").strip().upper()
        tipe_pesanan = "Take Away" if str(tipe_pesanan).strip() == "Take Away" else "Dine-In"
        if bayar is None:
            bayar = total
        if kembalian is None:
            kembalian = max(0.0, float(bayar) - float(total))

        conn = self.connect()
        try:
            if self.engine == "mysql":
                conn.start_transaction()
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            receipt_items = []

            # 1. Validasi ketersediaan stok
            for product_id, qty in cart.items():
                sql_check = self._prepare_sql(
                    "SELECT id, nama, harga, stok FROM produk WHERE id = %s"
                )
                cur.execute(sql_check, (product_id,))
                row = cur.fetchone()
                if row is None:
                    raise ValueError(f"Produk ID {product_id} tidak ditemukan.")
                if int(row["stok"]) < int(qty):
                    raise ValueError(
                        f"Stok {row['nama']} tidak mencukupi. Tersedia: {row['stok']}, diminta: {qty}."
                    )
                receipt_items.append({
                    "id": int(row["id"]),
                    "name": row["nama"],
                    "qty": int(qty),
                    "price": float(row["harga"]),
                    "subtotal": float(row["harga"]) * int(qty),
                    "stok_awal": int(row["stok"]),
                })

            subtotal = sum(item["subtotal"] for item in receipt_items)

            # 2. Masukkan data ke tabel induk transaksi
            transaction_dt = datetime.now()
            transaction_timestamp = transaction_dt.strftime("%Y-%m-%d %H:%M:%S")
            sql_trans = self._prepare_sql(
                "INSERT INTO transaksi "
                "(tanggal, total, metode_pembayaran, bayar, kembalian, customer_name, diskon, kode_voucher, tipe_pesanan) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
            )
            cur.execute(
                sql_trans, (
                    transaction_timestamp, total, method, bayar, kembalian,
                    customer_name, diskon, kode_voucher, tipe_pesanan,
                )
            )
            transaction_id = cur.lastrowid

            # 3. Masukkan item detail transaksi, perbarui stok barang, dan catat mutasi stok
            sql_mutasi = self._prepare_sql(
                "INSERT INTO mutasi_stok (tanggal, produk_id, tipe, jumlah, stok_akhir, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s)"
            )
            for item in receipt_items:
                sql_detail = self._prepare_sql(
                    "INSERT INTO detail_transaksi (transaksi_id, produk_id, jumlah, harga) VALUES (%s, %s, %s, %s)"
                )
                cur.execute(sql_detail, (transaction_id, item["id"], item["qty"], item["price"]))

                sql_update_stock = self._prepare_sql(
                    "UPDATE produk SET stok = stok - %s WHERE id = %s AND stok >= %s"
                )
                cur.execute(sql_update_stock, (item["qty"], item["id"], item["qty"]))
                if cur.rowcount != 1:
                    raise ValueError(f"Stok barang '{item['name']}' berubah saat diproses. Silakan ulangi checkout.")

                stok_akhir = item["stok_awal"] - item["qty"]
                cur.execute(
                    sql_mutasi,
                    (
                        transaction_timestamp,
                        item["id"],
                        "TERJUAL",
                        item["qty"],
                        stok_akhir,
                        f"Transaksi KN-{transaction_id} ({tipe_pesanan})",
                    ),
                )

            conn.commit()
            cur.close()
            return {
                "id": transaction_id,
                "date": transaction_dt.strftime("%Y-%m-%d"),
                "time": transaction_dt.strftime("%H:%M:%S"),
                "payment": method,
                "subtotal": float(subtotal),
                "diskon": float(diskon),
                "kode_voucher": kode_voucher,
                "tipe_pesanan": tipe_pesanan,
                "total": float(total),
                "bayar": float(bayar),
                "kembalian": float(kembalian),
                "customer_name": customer_name,
                "items": receipt_items,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_order(self, transaction_id):
        """Menghapus data transaksi, rincian itemnya, dan mengembalikan stok produk secara atomik."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                conn.start_transaction()
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql_select_items = self._prepare_sql(
                "SELECT produk_id, jumlah FROM detail_transaksi WHERE transaksi_id = %s"
            )
            cur.execute(sql_select_items, (transaction_id,))
            items = cur.fetchall()

            sql_restore_stock = self._prepare_sql(
                "UPDATE produk "
                "SET stok = CASE WHEN stok + %s > %s THEN %s ELSE stok + %s END "
                "WHERE id = %s"
            )
            sql_select_stock = self._prepare_sql(
                "SELECT stok FROM produk WHERE id = %s"
            )
            sql_mutasi = self._prepare_sql(
                "INSERT INTO mutasi_stok (tanggal, produk_id, tipe, jumlah, stok_akhir, keterangan) "
                "VALUES (%s, %s, %s, %s, %s, %s)"
            )
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in items:
                qty = int(item["jumlah"])
                produk_id = int(item["produk_id"])
                cur.execute(
                    sql_restore_stock,
                    (qty, MAX_PRODUCT_STOCK, MAX_PRODUCT_STOCK, qty, produk_id),
                )
                cur.execute(sql_select_stock, (produk_id,))
                prod_row = cur.fetchone()
                stok_akhir = int(prod_row["stok"]) if prod_row is not None else 0
                cur.execute(
                    sql_mutasi,
                    (now_str, produk_id, "RETUR_HAPUS", qty, stok_akhir, f"Hapus Transaksi KN-{transaction_id}"),
                )

            sql_del_detail = self._prepare_sql(
                "DELETE FROM detail_transaksi WHERE transaksi_id = %s"
            )
            cur.execute(sql_del_detail, (transaction_id,))

            sql_del_trans = self._prepare_sql(
                "DELETE FROM transaksi WHERE id = %s"
            )
            cur.execute(sql_del_trans, (transaction_id,))
            if cur.rowcount == 0:
                raise ValueError("Transaksi tidak ditemukan.")

            conn.commit()
            cur.close()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_order_details(self, transaction_id):
        """Mengambil rincian item barang dari suatu transaksi berdasarkan ID transaksi."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = self._prepare_sql(
                """SELECT p.nama, dt.jumlah, dt.harga,
                          (dt.jumlah * dt.harga) AS subtotal
                   FROM detail_transaksi dt
                   JOIN produk p ON p.id = dt.produk_id
                   WHERE dt.transaksi_id = %s ORDER BY dt.id"""
            )
            cur.execute(sql, (transaction_id,))
            rows = cur.fetchall()
            cur.close()
            return [
                {
                    "nama": row["nama"],
                    "jumlah": int(row["jumlah"]),
                    "harga": float(row["harga"]),
                    "subtotal": float(row["subtotal"]),
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_stock_mutations(self, limit=30):
        """Mengambil riwayat mutasi keluar-masuk stok produk terbaru."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = self._prepare_sql(
                """SELECT m.id, m.tanggal, p.nama, m.tipe, m.jumlah, m.stok_akhir, m.keterangan
                   FROM mutasi_stok m
                   JOIN produk p ON p.id = m.produk_id
                   ORDER BY m.id DESC
                   LIMIT %s"""
            )
            cur.execute(sql, (int(limit),))
            rows = cur.fetchall()
            cur.close()
            result = []
            for row in rows:
                raw_dt = row["tanggal"]
                if isinstance(raw_dt, datetime):
                    dt_str = raw_dt.strftime("%Y-%m-%d %H:%M")
                else:
                    dt_str = str(raw_dt or "")[:16]
                result.append({
                    "id": int(row["id"]),
                    "tanggal": dt_str,
                    "nama": row["nama"],
                    "tipe": row["tipe"],
                    "jumlah": int(row["jumlah"]),
                    "stok_akhir": int(row["stok_akhir"]),
                    "keterangan": row["keterangan"] or "",
                })
            return result
        finally:
            conn.close()

    def get_top_products(self, start_at=None, end_at=None, limit=3):
        """Mengambil produk terlaris berdasarkan total kuantitas terjual pada periode laporan."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = (
                "SELECT p.id, p.nama, p.kategori, "
                "COALESCE(SUM(dt.jumlah), 0) AS total_qty, "
                "COALESCE(SUM(dt.jumlah * dt.harga), 0) AS total_revenue "
                "FROM detail_transaksi dt "
                "JOIN transaksi t ON t.id = dt.transaksi_id "
                "JOIN produk p ON p.id = dt.produk_id"
            )
            params = []
            conditions = []
            if start_at is not None:
                conditions.append("t.tanggal >= %s")
                params.append(start_at)
            if end_at is not None:
                conditions.append("t.tanggal < %s")
                params.append(end_at)
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " GROUP BY p.id, p.nama, p.kategori ORDER BY total_qty DESC, total_revenue DESC LIMIT %s"
            params.append(int(limit))

            cur.execute(self._prepare_sql(sql), tuple(params))
            rows = cur.fetchall()
            cur.close()
            return [
                {
                    "id": int(row["id"]),
                    "name": row["nama"],
                    "category": row["kategori"],
                    "qty": int(row["total_qty"]),
                    "revenue": float(row["total_revenue"]),
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_low_stock_products(self, threshold=15):
        """Mengambil daftar produk aktif yang stoknya menipis (< threshold)."""
        conn = self.connect()
        try:
            if self.engine == "mysql":
                cur = conn.cursor(dictionary=True)
            else:
                cur = conn.cursor()

            sql = self._prepare_sql(
                "SELECT id, nama, kategori, stok FROM produk "
                "WHERE aktif = 1 AND stok < %s ORDER BY stok ASC, id ASC"
            )
            cur.execute(sql, (int(threshold),))
            rows = cur.fetchall()
            cur.close()
            return [
                {
                    "id": int(row["id"]),
                    "name": row["nama"],
                    "category": row["kategori"],
                    "stok": int(row["stok"]),
                }
                for row in rows
            ]
        finally:
            conn.close()