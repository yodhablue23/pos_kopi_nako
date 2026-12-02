"""Layanan pengiriman email kode OTP untuk pemulihan password POS Kopi Nako."""
from email.message import EmailMessage
import json
import os
from pathlib import Path
import smtplib
import ssl


def load_smtp_config():
    """Membaca konfigurasi SMTP dari environment variable atau file email_config.json lokal."""
    config = {
        "host": os.environ.get("POS_SMTP_HOST", "smtp.gmail.com").strip(),
        "port": int(os.environ.get("POS_SMTP_PORT", "587") or 587),
        "user": os.environ.get("POS_SMTP_USER", "").strip(),
        "password": os.environ.get("POS_SMTP_PASSWORD", "").strip(),
        "sender": os.environ.get("POS_SMTP_SENDER", "").strip(),
    }

    if config["user"] and config["password"]:
        if not config["sender"]:
            config["sender"] = config["user"]
        return config

    candidates = [
        Path(__file__).resolve().parent / "email_config.json",
        Path.home() / "Documents" / "POS Kopi Nako" / "email_config.json",
    ]
    for path in candidates:
        try:
            if not path.is_file():
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            host = str(data.get("host") or config["host"]).strip()
            port = int(data.get("port") or config["port"])
            user = str(data.get("user") or "").strip()
            password = str(data.get("password") or "").strip()
            sender = str(data.get("sender") or user).strip()
            if user and password:
                return {
                    "host": host,
                    "port": port,
                    "user": user,
                    "password": password,
                    "sender": sender,
                }
        except (OSError, TypeError, ValueError):
            continue

    return config


def is_smtp_configured(config=None):
    """Mengembalikan True jika kredensial SMTP pengirim telah diisi."""
    cfg = config or load_smtp_config()
    return bool(cfg.get("user") and cfg.get("password"))


def send_otp_email(to_email, full_name, otp_code):
    """Mengirim kode OTP 6 digit ke email pelanggan, atau mengembalikan mode demo jika SMTP belum diisi."""
    cfg = load_smtp_config()
    if not is_smtp_configured(cfg):
        return {
            "mode": "demo",
            "recipient": to_email,
            "otp": otp_code,
        }

    msg = EmailMessage()
    msg["Subject"] = "Kode OTP Reset Password - POS Kopi Nako"
    msg["From"] = cfg["sender"] or cfg["user"]
    msg["To"] = to_email
    msg.set_content(
        f"Halo {full_name},\n\n"
        f"Berikut adalah kode OTP untuk mengatur ulang password akun Pelanggan POS Kopi Nako Anda:\n\n"
        f"    {otp_code}\n\n"
        f"Kode ini berlaku selama 5 menit. Jangan bagikan kode ini kepada siapa pun.\n\n"
        f"Salam hangat,\nTim POS Kopi Nako"
    )

    context = ssl.create_default_context()
    port = int(cfg["port"])
    if port == 465:
        with smtplib.SMTP_SSL(cfg["host"], port, context=context, timeout=15) as server:
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(cfg["host"], port, timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)

    return {
        "mode": "smtp",
        "recipient": to_email,
    }
