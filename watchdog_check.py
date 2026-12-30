#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN — Watchdog (missed-post checker) v2
======================================================
Har 30 minute me GitHub par khud chalta hai. IST schedule ke jo slots
(guzar chuke hon) unki post channel par aaj hai ya nahi check karta hai.
Agar kisi slot ki post MISSING mile to uska workflow dispatch karke bhej deta hai.

v2 changes (30 Dec audit):
  - WINNER slot add (20:00) — pehle watchdog winner check hi nahi karta tha.
    Marker anchor-based hai: Test-49/Day-11 = 29 Dec 2026 shaam live hua tha,
    isliye winner ke numbers test_date se pakke niklte hain (current.json se nahi).
  - EOS-PDFs slot add (11:00) — announcement marker se check.
  - EOS test-post check DATE-based hai (message aaj ka hai + "orientation series
    test-" text) — current.json peeche reh jaye tab bhi sahi pakdega.
  - Raat 12–7 baje wali early-hours recovery: pichhle din ki chhooti hui
    PDFs / Winner / EOS-post bhi pakdi jayegi.

Env: TG_SESSION, TG_API_ID, TG_API_HASH (channel check ke liye),
     GH_TOKEN (workflow dispatch ke liye; Actions me github.token),
     WATCHDOG_DRY_RUN=1 ho to sirf plan print karega, dispatch nahi karega.
"""
import datetime, json, os, sys, urllib.request, urllib.error

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
REPO = "harrigurjar902-design/nda-vijay-automation"
ANCHOR_DATE = datetime.date(2026, 12, 29)  # Test-49 / Maths Day-11 is din 8:45 PM live hua
ANCHOR_ENG = 49
ANCHOR_MA = 11


def ordinal(d):
    day = d.day
    suf = "th" if 11 <= day % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suf} {d.strftime('%B %Y')}"


def due_checks(now_ist):
    """list of (workflow_file, label, markers_all_in_one_msg, msg_dates_or_None)"""
    today = now_ist.date()
    yesterday = today - datetime.timedelta(days=1)
    t = now_ist.time()
    checks = []
    if t >= datetime.time(7, 0):
        checks.append(("vocab.yml", "7:00 AM Vocab",
                       [f"Daily Vocabulary — {ordinal(today)}"], None))
    if t >= datetime.time(8, 0):
        checks.append(("current-affairs.yml", "8:00 AM Current Affairs",
                       [f"Daily Current Affairs — {today.strftime('%d %B %Y')}"], None))
    if t >= datetime.time(10, 0):
        checks.append(("editorial.yml", "10:00 AM Editorial",
                       ["Daily Editorial —", f"({today.strftime('%d %B %Y')})"], None))
    # EOS PDFs (11:00) — announcement marker. Early hours me kal wali recovery.
    pdfs_day = None
    if t >= datetime.time(11, 0):
        pdfs_day = today
    elif t < datetime.time(7, 0):
        pdfs_day = yesterday
    if pdfs_day is not None:
        checks.append(("eos-pdfs.yml", "11:00 AM EOS PDFs + Announcement",
                       [f"Today's Exam orientation series tests ({pdfs_day.strftime('%d %B %Y')})"], None))
    # Winner (20:00) — test_date = jis din test 8:45 PM live hua (kal).
    # Early hours (raat 12–7) me parso wali test_date ki recovery.
    winner_td = None
    if t >= datetime.time(20, 0):
        winner_td = yesterday
    elif t < datetime.time(7, 0):
        winner_td = today - datetime.timedelta(days=2)
    if winner_td is not None:
        delta = (winner_td - ANCHOR_DATE).days
        if delta >= 0:
            eng = ANCHOR_ENG + delta
            ma = ANCHOR_MA + delta
            checks.append(("winner-leaderboard.yml", "8:00 PM Winner + Combined Leaderboard",
                           [f"Combined Leaderboard — Test-{eng} + Maths Test-{ma} ({winner_td.strftime('%d %b %Y')})"], None))
    # EOS test post (20:45) — date-based check (current.json par depend nahi).
    post_day = None
    if t >= datetime.time(20, 45):
        post_day = today
    elif t < datetime.time(7, 0):
        post_day = yesterday
    if post_day is not None:
        checks.append(("eos-post.yml", "8:45 PM EOS Test Post",
                       ["orientation series test-"], {post_day}))
    return checks


def channel_items():
    """[(ist_date, text)] — channel ke last 40 messages."""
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
            items = []
            async for m in client.iter_messages("NDA_VijayAbhiyan", limit=40):
                d = m.date.astimezone(IST).date() if m.date else None
                items.append((d, m.message or ""))
            return items
        finally:
            await client.disconnect()
    return asyncio.run(_fetch())


def dispatch(wf):
    token = os.environ.get("GH_TOKEN", "").strip()
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches"
    body = b'{"ref": "main"}'
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "Content-Type": "application/json", "User-Agent": "nda-watchdog"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status



def buffer_status(base=None):
    """(current_eng, last_ready, ahead) — eos_data/current.json + aage ke test files dekh kar."""
    if base is None:
        base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "eos_data", "current.json"), encoding="utf-8") as f:
        cur = json.load(f)
    eng = int(cur["english_test"])
    last = eng
    for n in range(eng + 1, eng + 32):
        day = n - 38  # anchor: Test-49 <-> Day-11
        p1 = os.path.join(base, "eos_data", f"test{n}_maths{day}.json")
        p2 = os.path.join(base, "docs", f"ndavijayabhiyan-eos-test-{n}{day}", "index.html")
        if os.path.exists(p1) or os.path.exists(p2):
            last = n
        else:
            break
    return eng, last, last - eng


def send_reminder(text, label="Buffer reminder"):
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        print("BOT_TOKEN nahi hai — reminder skip.", flush=True)
        return
    for chat in ("@NDA_VijayAbhiyandiscussion", "@NDA_VijayAbhiyan"):
        try:
            body = json.dumps({"chat_id": chat, "text": text}).encode()
            req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                         headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"{label} bhej diya ({chat}, HTTP {r.status}).", flush=True)
            return
        except Exception as e:
            print(f"Reminder {chat} par fail: {type(e).__name__}", flush=True)


def buffer_reminder(now_ist, dry):
    """Buffer < 7 din reh jaye to roz subah 9 baje ek reminder (admin ko tests banane ki yaad)."""
    eng, last, ahead = buffer_status()
    print(f"Buffer: live Test-{eng}, aage {ahead} tests ready (till Test-{last}).", flush=True)
    if ahead >= 7:
        return
    if not (now_ist.hour == 9 and now_ist.minute < 30):
        print("Buffer kam hai lekin reminder window (roz 09:00 IST) abhi nahi hai — skip.", flush=True)
        return
    text = (f"🔔 ADMIN REMINDER — EOS Test Buffer\n\n"
            f"Abhi Test-{eng} live chal raha hai. Aage ready tests: Test-{eng + 1} se Test-{last} "
            f"({ahead} tests buffer).\n\n"
            f"Buffer 7 din se kam reh gaya hai. Arena me bol dijiye — \"next tests banao\" — "
            f"ek hi baar me agle 6–10 tests bana dunga.\n\n— NDA Vijay ABHIYAN watchdog")
    if dry:
        print(f"   DRY-RUN: reminder bhejna padta:\n{text}", flush=True)
        return
    send_reminder(text)


def test_ready(n, base=None):
    """Kya Test-n system me bana hua hai? (eos_data JSON ya docs page)"""
    if base is None:
        base = os.path.dirname(os.path.abspath(__file__))
    day = n - 38  # anchor: Test-49 <-> Day-11
    p1 = os.path.join(base, "eos_data", f"test{n}_maths{day}.json")
    p2 = os.path.join(base, "docs", f"ndavijayabhiyan-eos-test-{n}{day}", "index.html")
    return os.path.exists(p1) or os.path.exists(p2)


def tonight_check(now_ist, dry=False, base=None):
    """Roz 20:00 IST safety-net: aaj raat 8:45 wala test ready hai ya nahi.
    Ready NAHI ho to urgent reminder (admin ko Arena me bolna padega)."""
    delta = (now_ist.date() - ANCHOR_DATE).days
    if delta < 0:
        return
    n = ANCHOR_ENG + delta
    ma = ANCHOR_MA + delta
    if test_ready(n, base):
        print(f"Aaj raat 8:45 wala Test-{n} (Maths Day-{ma}): ready hai — koi reminder nahi.", flush=True)
        return
    if not (now_ist.hour == 20 and now_ist.minute < 20):
        print(f"Aaj ka Test-{n} ready NAHI hai lekin urgent window (roz 20:00 IST) abhi nahi hai — skip.", flush=True)
        return
    text = (f"🚨 URGENT — Aaj ka EOS Test Ready Nahi Hai!\n\n"
            f"Aaj raat 8:45 baje Test-{n} (Maths Test-{ma}) post hona hai, lekin system me ye test abhi bana hua NAHI hai.\n\n"
            f"Arena me turant bol dijiye — \"Test-{n} banao\" — main bana dunga, phir 8:45 par auto-post ho jayega.\n\n"
            f"— NDA Vijay ABHIYAN watchdog")
    if dry:
        print(f"   DRY-RUN: urgent reminder bhejna padta:\n{text}", flush=True)
        return
    send_reminder(text, label="Urgent reminder")


def main():
    now_ist = datetime.datetime.now(IST)
    dry = os.environ.get("WATCHDOG_DRY_RUN", "").strip().lower() in ("1", "true", "yes")
    print(f"Watchdog check @ IST {now_ist:%Y-%m-%d %H:%M} | dry_run={dry}", flush=True)
    try:
        buffer_reminder(now_ist, dry)
    except Exception as e:
        print(f"Buffer reminder check fail (ignore): {type(e).__name__}: {e}", flush=True)
    try:
        tonight_check(now_ist, dry)
    except Exception as e:
        print(f"Tonight check fail (ignore): {type(e).__name__}: {e}", flush=True)
    checks = due_checks(now_ist)
    if not checks:
        print("Abhi koi slot due nahi hai. Kuch karne ki zaroorat nahi.", flush=True)
        return 0
    items = channel_items()
    print(f"Channel ke last {len(items)} messages check kiye.", flush=True)
    for wf, label, markers, dates in checks:
        found = any(all(mk in tx for mk in markers) and (dates is None or d in dates)
                    for d, tx in items)
        if found:
            print(f"✅ {label} ({wf}): post channel par hai — sab theek.", flush=True)
        else:
            print(f"⚠️ {label} ({wf}): post NAHI mili! markers={markers}", flush=True)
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
