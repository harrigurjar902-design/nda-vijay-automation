#!/usr/bin/env python3
"""
Barracks Buddy channel (@barracksbuddy) se aaj ki editorial PDF download karo.

JAROORI: Telegram login session chahiye (bina login channel ka PDF nahi milta).
Secrets (GitHub Actions me):
  TG_API_ID, TG_API_HASH, TG_SESSION   (login_telegram_once.py se session banta hai)

Pattern: `<number>_<Subject>.pdf` — number sabse bada wala = aaj ki editorial.
Download karke editorial_inbox/ me rakhta hai, filename print karta hai.
"""
import os, re, sys, asyncio

API_ID = os.environ.get("TG_API_ID", "")
API_HASH = os.environ.get("TG_API_HASH", "")
SESSION = os.environ.get("TG_SESSION", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "editorial_inbox")
PAT = re.compile(r"^(\d+)_.+\.pdf$", re.I)


def filename_of(msg):
    if not msg.document:
        return None
    for attr in msg.document.attributes or []:
        name = getattr(attr, "file_name", None)
        if name:
            return name
    return None


async def main():
    if not (API_ID and API_HASH and SESSION):
        sys.exit("❌ TG_API_ID / TG_API_HASH / TG_SESSION secrets missing hain. README_STEP_BY_STEP dekho.")
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    os.makedirs(OUT_DIR, exist_ok=True)
    client = TelegramClient(StringSession(SESSION), int(API_ID), API_HASH)
    await client.connect()
    if not await client.is_user_authorized():
        sys.exit("❌ Session expire/invalid hai — login_telegram_once.py se naya session banao aur secret update karo.")
    best = None  # (number, msg, filename)
    async for msg in client.iter_messages("barracksbuddy", limit=40):
        fn = filename_of(msg)
        if not fn:
            continue
        m = PAT.match(fn)
        if m:
            num = int(m.group(1))
            if best is None or num > best[0]:
                best = (num, msg, fn)
    if best is None:
        sys.exit("❌ Koi editorial PDF (number_Wala pattern) nahi mili pichle 40 posts me.")
    num, msg, fn = best
    path = os.path.join(OUT_DIR, fn)
    print(f"Downloading: {fn} ...")
    await client.download_media(msg, file=path)
    print(f"✅ Saved: {path}")
    print(fn)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
