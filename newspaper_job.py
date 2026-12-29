#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daily Newspapers (09:30 IST) — The Hindu (Delhi) + Indian Express (Delhi)

Spec (user final):
  - Roz 9:30 baje (Asia/Kolkata), sirf The Hindu + Indian Express (Delhi) PDFs
    channel @NDA_VijayAbhiyan par upload.
  - File 9:30 tak na aayi ho to "jaisi aaye, thodi der baad turant upload":
    isliye job 9:00 se har 15 min me check karta hai (cron-job.org 9:00, 9:15,
    9:30, 9:45, 10:00, 10:15, 10:30, 10:45, 11:00) aur file milte hi upload.
    Milne par turant bhejta hai, warna SKIP karke agle check ka wait karta hai.
  - Dedupe: har paper ke liye caption-marker "<Paper> — <date>" channel me
    pehle se hai to SKIP (ek din me ek hi post, chahe kitni bhi cron hits).

Sources (Telegram mirrors; WhatsApp group se Telegram session nahi khulta,
isliye public mirror channels use hote hain):
  - Indian Express Delhi: @IndianExpress_epaper_free / @thehindu_new —
    file "IE Delhi <DD-MM-YYYY>.pdf" (saal me aksar 2028 typo aata hai).
  - The Hindu Delhi: @Daily_Newspapers_free me file "TH Delhi ..." /
    "The Hindu Delhi ..." aati hai jab channel upload kare (verify pattern).
    Agar listing me Hindu file na mile to Hindu slot SKIP rahega (log clear).

Env: BOT_TOKEN, CHANNEL_ID (optional; default @NDA_VijayAbhiyan session scan ke liye
username), TG_SESSION, TG_API_ID, TG_API_HASH.
Flags: --dry-run (sirf print, post/download nahi)
"""
import argparse
import asyncio
import datetime as dt
import os
import re
import sys
import urllib.request
import uuid

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CHANNEL_USER = os.environ.get("CHANNEL_ID", "").strip() or "NDA_VijayAbhiyan"
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()


# ----------------------------------------------------------------------------
def ist_now():
    return dt.datetime.now(IST)


def today_ist():
    return ist_now().date()


# ----------------------------------------------------------------------------
def hmu_ok():
    """Sirf subah window (00:00–13:00 IST) me chalo taaki raat ko cron hit fail na ho.
    Manual/forced run ke liye env FORCE_NEWSPAPER=1 se bypass (dry-run tests)."""
    if os.environ.get("FORCE_NEWSPAPER", "") == "1":
        return True
    n = ist_now()
    return n.hour < 13


def already_posted(marker):
    """Channel ke last 40 messages me marker dhoondho (dedupe)."""
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    if not (sess and api_id and api_hash):
        return False
    try:
        from telethon import TelegramClient
        from telethon.sessions import StringSession

        async def _scan():
            client = TelegramClient(StringSession(sess), int(api_id), api_hash)
            await client.connect()
            try:
                ent = await client.get_input_entity(CHANNEL_USER)
                async for m in client.iter_messages(ent, limit=40):
                    if m.message and marker in m.message:
                        return True
                return False
            finally:
                await client.disconnect()
        return asyncio.run(_scan())
    except Exception as e:
        print(f"WARN dedupe scan fail: {type(e).__name__}: {e}", flush=True)
        return False


# ----------------------------------------------------------------------------
PAPERS = [
    {
        "name": "Indian Express",
        "edition": "Delhi",
        "sources": ["IndianExpress_epaper_free", "thehindu_new"],
        # file: IE Delhi 29-12-2028.pdf (saal typo 2028 aata hai) — date DD-MM sirf
        "match": lambda fn, d: bool(re.search(r"\bIE\b.*\bDelhi\b.*\b%s-%s\b" % (d.strftime("%d"), d.strftime("%m")), fn, re.I))
        or bool(re.search(r"^(IE|Indian\s*Express)[\s_\-]*Delhi", fn, re.I)),
        "today_in_name": lambda fn, d: (d.strftime("%d-%m") in fn),
    },
    {
        "name": "The Hindu",
        "edition": "Delhi",
        "sources": ["Daily_Newspapers_free", "thehindu_new"],
        # kabhi "TH Delhi", kabhi "The Hindu Delhi ...", kabhi folder-name me Hindu
        "match": lambda fn, d: (
            (bool(re.search(r"\bTH\b.*\bDelhi\b", fn, re.I)) or bool(re.search(r"The\s*Hindu.*\bDelhi\b", fn, re.I)))
            and ("hindustan" not in fn.lower())
        ),
        "today_in_name": lambda fn, d: (d.strftime("%d-%m") in fn or d.strftime("%d_%m") in fn
                                        or d.strftime("%d-%b") in fn or d.strftime("%d %b") in fn
                                        or "%s" % d.day in fn),
    },
]


async def find_and_download(paper, target_date):
    """Sources me aaj ki edition ki PDF dhoondho; mili to bytes return karo."""
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    client = TelegramClient(StringSession(sess), int(api_id), api_hash)
    await client.connect()
    try:
        for src in paper["sources"]:
            try:
                ent = await client.get_input_entity(src)
            except Exception:
                continue
            async for m in client.iter_messages(ent, limit=120):
                if not m.document:
                    continue
                fn = ""
                for a in (m.document.attributes or []):
                    if getattr(a, "file_name", None):
                        fn = a.file_name
                if not fn:
                    continue
                if paper["match"](fn, target_date) and paper["today_in_name"](fn, target_date):
                    size_mb = (m.document.size or 0) / (1024 * 1024)
                    if size_mb > 60:
                        continue
                    data = await client.download_media(m.document, file=bytes)
                    if data:
                        print(f"FOUND {paper['name']} ({paper['edition']}): {fn} "
                              f"from @{src} [{len(data)/1024:.0f} KB]", flush=True)
                        return data
    finally:
        await client.disconnect()
    return None


# ----------------------------------------------------------------------------
def send_document(file_bytes, filename, caption):
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN missing")
    data = BOT_TOKEN.encode()
    boundary = uuid.uuid4().hex
    parts = []

    def add(name, value):
        parts.append(f"--{boundary}\r\n".encode())
        parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        parts.append(str(value).encode())
        parts.append(b"\r\n")

    def addfile(name, fname, content):
        parts.append(f"--{boundary}\r\n".encode())
        parts.append(f'Content-Disposition: form-data; name="{name}"; filename="{fname}"\r\n'.encode())
        parts.append(b"Content-Type: application/pdf\r\n\r\n")
        parts.append(content)
        parts.append(b"\r\n")

    add("chat_id", CHANNEL_USER)
    add("caption", caption)
    addfile("document", filename, file_bytes)
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read().decode()


def caption_for(paper, d):
    datestr = d.strftime("%d %B %Y")
    marker = f"🗞️ {paper['name']} — {paper['edition']} | {datestr}"
    cap = (
        f"{marker}\n\n"
        f"📅 {datestr} ({d.strftime('%A')})\n"
        f"{paper['name']} ({paper['edition']} Edition) — Daily Newspaper PDF\n\n"
        f"📚 NDA / UPSC aspirants ke liye daily news reading\n"
        f"Join- https://t.me/NDA_VijayAbhiyandiscussion"
    )
    return cap, marker


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="sirf check/print, kuch post/download nahi")
    args = ap.parse_args()

    if not hmu_ok():
        print("SKIP outside morning window (sirf 00:00–13:00 IST me chalta hai).", flush=True)
        return 0

    d = today_ist()
    print(f"Newspaper job | IST date {d} | dry={args.dry_run}", flush=True)

    if args.dry_run:
        for p in PAPERS:
            cap, marker = caption_for(p, d)
            print(f"\n--- {p['name']} ({p['edition']}) caption preview ---\n{cap}", flush=True)
            print(f"already_posted('{marker}') = {already_posted(marker)}", flush=True)
        return 0

    for p in PAPERS:
        cap, marker = caption_for(p, d)
        if already_posted(marker):
            print(f"SKIP {p['name']}: aaj ka marker pehle se channel me hai.", flush=True)
            continue
        try:
            data = asyncio.run(find_and_download(p, d))
        except Exception as e:
            print(f"WARN {p['name']} source scan fail: {type(e).__name__}: {e}", flush=True)
            data = None
        if not data:
            print(f"SKIP {p['name']}: aaj ki file abhi source par nahi mili "
                  f"(agle cron check par phir try hoga).", flush=True)
            continue
        safe = re.sub(r"[^A-Za-z0-9 _-]+", " ", f"{p['name']} {p['edition']} {d.isoformat()}")
        filename = f"{safe.strip()}.pdf"
        try:
            resp = send_document(data, filename, cap)
            print(f"POSTED {p['name']} ({p['edition']}): {filename} | resp {resp[:120]}", flush=True)
        except Exception as e:
            print(f"ERROR {p['name']} send fail: {type(e).__name__}: {e}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
