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

    run("fetch_targetssb_vocab.py", "--source-date", yesterday.isoformat(), "--out", csv_path)
    run("make_A4_vocab_poster.py", "--csv", csv_path,
        "--poster-date", ordinal(today_d), "--out-prefix", out_prefix)
    run("telegram_bot_post.py", "--poster", out_prefix + ".png",
        "--caption", f"📚 Daily Vocabulary — {ordinal(today_d)} | 10 Important Words\n@NDA_VijayAbhiyan")
    print("✅ Vocab job done:", today_d.isoformat())
