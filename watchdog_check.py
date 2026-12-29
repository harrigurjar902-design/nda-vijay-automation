#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN — Watchdog (missed-post checker)
==================================================
Har 30 minute me GitHub par khud chalta hai. IST schedule ke jo slots
(guzar chuke hon) unki post channel par aaj hai ya nahi check karta hai.
Agar kisi slot ki post MISSING mile to uska workflow dispatch karke bhej deta hai.

Isse: GitHub cron late ho ya miss ho jaye, post khud recover ho jati hai.
Double-post ka risk nahi: (1) watchdog pehle channel check karta hai,
(2) har job ke andar apna dedupe bhi hai.

Env: TG_SESSION, TG_API_ID, TG_API_HASH (channel check ke liye),
     GH_TOKEN (workflow dispatch ke liye; Actions me github.token),
     WATCHDOG_DRY_RUN=1 ho to sirf plan print karega, dispatch nahi karega.
"""
import datetime, json, os, pathlib, sys, urllib.request, urllib.error

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
REPO = "harrigurjar902-design/nda-vijay-automation"


def ordinal(d):
    day = d.day
    suf = "th" if 11 <= day % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suf} {d.strftime('%B %Y')}"


def current_eng_test():
    here = pathlib.Path(__file__).resolve().parent
    for p in [here / "eos_data" / "current.json", pathlib.Path.cwd() / "eos_data" / "current.json",
              here / "host_kit" / "eos_data" / "current.json"]:
        try:
            if p.exists():
                return int(json.loads(p.read_text(encoding="utf-8")).get("english_test") or 0)
        except Exception:
            pass
    return 0


def due_slots(now_ist):
    """(workflow_file, [markers — SAB ek hi message me hone chahiye], label)"""
    today = now_ist.date()
    eng = current_eng_test()
    slots = []
    t = now_ist.time()
    if t >= datetime.time(7, 0):
        slots.append(("vocab.yml", [f"Daily Vocabulary — {ordinal(today)}"], "7:00 AM Vocab"))
    if t >= datetime.time(8, 0):
        slots.append(("current-affairs.yml", [f"Daily Current Affairs — {today.strftime('%d %B %Y')}"], "8:00 AM Current Affairs"))
    if t >= datetime.time(10, 0):
        slots.append(("editorial.yml", ["Daily Editorial —", f"({today.strftime('%d %B %Y')})"], "10:00 AM Editorial"))
    if t >= datetime.time(20, 45):
        slots.append(("eos-post.yml", [f"test-{eng}("], "8:45 PM EOS Test Post"))
    return slots


def channel_texts():
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    if not (sess and api_id and api_hash):
        raise RuntimeError("TG_* env nahi hai — watchdog channel check nahi kar sakta")
    import asyncio
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    async def _fetch():
        client = TelegramClient(StringSession(sess), int(api_id), api_hash)
        await client.connect()
        try:
            texts = []
            async for m in client.iter_messages("NDA_VijayAbhiyan", limit=40):
                texts.append(m.message or "")
            return texts
        finally:
            await client.disconnect()
    return asyncio.run(_fetch())


def dispatch(wf):
    token = os.environ.get("GH_TOKEN", "").strip()
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches"
    body = json.dumps({"ref": "main"}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "Content-Type": "application/json", "User-Agent": "nda-watchdog"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status


def main():
    now_ist = datetime.datetime.now(IST)
    dry = os.environ.get("WATCHDOG_DRY_RUN", "").strip().lower() in ("1", "true", "yes")
    print(f"Watchdog check @ IST {now_ist:%Y-%m-%d %H:%M} | dry_run={dry}", flush=True)
    slots = due_slots(now_ist)
    if not slots:
        print("Abhi koi slot due nahi hai. Kuch karne ki zaroorat nahi.", flush=True)
        return 0
    texts = channel_texts()
    print(f"Channel ke last {len(texts)} messages check kiye.", flush=True)
    for wf, markers, label in slots:
        found = any(all(mk in tx for mk in markers) for tx in texts)
        if found:
            print(f"✅ {label} ({wf}): aaj ki post channel par hai — sab theek.", flush=True)
        else:
            print(f"⚠️ {label} ({wf}): aaj ki post NAHI mili!", flush=True)
            if dry:
                print(f"   DRY-RUN: {wf} dispatch karna padta (abhi nahi kiya).", flush=True)
            else:
                try:
                    st = dispatch(wf)
                    print(f"   ➡️ {wf} dispatch kar diya (HTTP {st}) — post kuch der me aa jayegi.", flush=True)
                except urllib.error.HTTPError as e:
                    print(f"   ❌ dispatch FAIL HTTP {e.code} ({wf})", flush=True)
                except Exception as e:
                    print(f"   ❌ dispatch FAIL {type(e).__name__}: {e} ({wf})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
