#!/usr/bin/env python3
"""
Daily Vocabulary job (subah 7:00 IST wala slot):
1) TargetSSB se KAL ki vocab fetch   2) Poster banao (date = aaj ki)
3) Channel par post karo
GitHub Actions cron: 01:30 UTC = 07:00 IST
"""
import os, subprocess, sys
from datetime import date, timedelta
from zoneinfo import ZoneInfo

BASE = os.path.dirname(os.path.abspath(__file__))
IST = ZoneInfo("Asia/Kolkata")


def ordinal(d):
    suffix = "th" if 11 <= d.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(d.day % 10, "th")
    return f"{d.day}{suffix} {d.strftime('%B')} {d.year}"


def already_posted(marker):
    """Channel me aaj ki ye post pehle se hai ya nahi (double-post protection).

    GitHub cron + cron-job.org dispatch dono trigger ek saath chalein to bhi
    dusri run yahan ruk jayegi. TG_* secrets na hon to bina check aage badhta hai.
    """
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    chan = os.environ.get("CHANNEL_ID", "@NDA_VijayAbhiyan").strip()
    if not (sess and api_id and api_hash):
        return True  # fail-closed: bina check post nahi (double-post rokna priority)
    try:
        import asyncio
        from telethon import TelegramClient
        from telethon.sessions import StringSession

        async def _check():
            client = TelegramClient(StringSession(sess), int(api_id), api_hash)
            await client.connect()
            try:
                if not await client.is_user_authorized():
                    return True  # fail-closed
                entity = await client.get_input_entity("NDA_VijayAbhiyan")
                found = False
                async for m in client.iter_messages(entity, limit=40):
                    if marker in (m.message or ""):
                        found = True
                        break
                return found
            finally:
                await client.disconnect()
        return bool(asyncio.run(_check()))
    except Exception as e:
        print(f"WARN: dedupe check fail ({type(e).__name__}) — double-post rokne ke liye is baar SKIP karta hoon", flush=True)
        return True


def run(*args):
    print("+", " ".join(args), flush=True)
    r = subprocess.run([sys.executable, *args], cwd=BASE)
    if r.returncode != 0:
        raise SystemExit(f"Step fail ho gaya: {args[0]} (exit {r.returncode})")


if __name__ == "__main__":
    today = date.today().isoformat()
    today_d = date.fromisoformat(today)
    # IST date sahi se lo (server UTC hota hai)
    from datetime import datetime
    ist_now = datetime.now(IST)
    today_d = ist_now.date()
    yesterday = today_d - timedelta(days=1)
    csv_path = os.path.join(BASE, f"queue_vocab_{yesterday.isoformat()}.csv")
    out_prefix = os.path.join(BASE, "queue", f"vocab_A4_{today_d.isoformat()}")
    os.makedirs(os.path.join(BASE, "queue"), exist_ok=True)

    _marker = f"Daily Vocabulary \u2014 {ordinal(today_d)}"
    if already_posted(_marker):
        print(f"SKIP: aaj ki vocab post pehle se channel par hai ({_marker})", flush=True)
        sys.exit(0)

    try:
        run("fetch_targetssb_vocab.py", "--source-date", yesterday.isoformat(), "--out", csv_path)
    except SystemExit:
        _ymarker = f"Daily Vocabulary — {ordinal(yesterday)}"
        if already_posted(_ymarker):
            print("Site abhi pichli date par atki hai aur wo vocab kal already post ho chuki hai - duplicate nahi bhejunga. Baad wali retry run me phir try hoga.", flush=True)
            sys.exit(1)
        print("Site lagging hai - latest available vocab fallback use karta hoon (jo kal post nahi hua).", flush=True)
        run("fetch_targetssb_vocab.py", "--source-date", yesterday.isoformat(), "--out", csv_path, "--allow-earlier")
    run("make_A4_vocab_poster.py", "--csv", csv_path,
        "--poster-date", ordinal(today_d), "--out-prefix", out_prefix)
    run("telegram_bot_post.py", "--poster", out_prefix + ".png",
        "--caption", f"📚 Daily Vocabulary — {ordinal(today_d)} | 10 Important Words\n@NDA_VijayAbhiyan")
    print("✅ Vocab job done:", today_d.isoformat())
