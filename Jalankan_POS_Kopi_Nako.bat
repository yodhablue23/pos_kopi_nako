@echo off
title POS Kopi Nako
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Menyiapkan environment Python 3.12 untuk pertama kali...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Python 3.12 tidak ditemukan. Pastikan Python 3.12 sudah terinstal.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo Membuka tampilan aplikasi POS Kopi Nako...
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Program berhenti karena kendala di atas.
    pause
)
