#!/usr/bin/env python3
"""
EK BAAR wala Telegram login — session string banata hai jo GitHub secret me jayega.
Ye script APNE laptop/PC (ya phone ke Termux) par chalao. Chat me OTP/session kabhi mat bhejna.

Pehle: https://my.telegram.org/apps par app bana kar api_id + api_hash lo.
Phir:  pip install telethon
       python3 login_telegram_once.py
Phone number, OTP code (Telegram app me ayega), 2FA password (agar on hai) manga jayega.
Aakhir me jo lambi SESSION STRING print hogi — usi ko copy karke GitHub secret TG_SESSION me daalo,
phir terminal/file delete kar do. Kisi ko mat bhejna — ye tumhare account ki chaabi hai.
"""
import os

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
except ImportError:
    raise SystemExit("Pehle chalao:  pip install telethon")

api_id = os.environ.get("TG_API_ID") or input("api_id daalo (my.telegram.org/apps se): ").strip()
api_hash = os.environ.get("TG_API_HASH") or input("api_hash daalo: ").strip()

client = TelegramClient(StringSession(), int(api_id), api_hash)
client.start()  # terminal me phone, OTP, (2FA password) puchega
session = client.session.save()
print()
print("=" * 60)
print("YE SESSION STRING COPY KARO -> GitHub secret: TG_SESSION")
print("ISE CHAT ME BILKUL MAT BHEJNA. Copy karke note me save kar lo.")
print("=" * 60)
print(session)
print("=" * 60)
