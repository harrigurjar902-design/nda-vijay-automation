#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN — Daily Exam Orientation Series announcement post (8:45 PM IST)
=================================================================================
Roz shaam 8:45 baje EOS poster photo ke saath announcement post karta hai.
Caption bilkul channel ki purani posts jaisa hai (Test-46 wali), sirf link
permanent GitHub Pages link hoga:

  NDA विजय अभियान 🫡

  📚 Test: Exam orientation series test-49(English) + MATHS TEST-11
  📝 Questions: 60+20= 80 questions
  ⏱ Time: 60 min+45 Min=105 minutes
  🎯 Marks: +4 / -1.33 & +2.5 / -0.83

  Attempt both tests here: 👇👇

  https://harrigurjar902-design.github.io/nda-vijay-automation/

  Share your score on the telegram group, Join- https://t.me/NDA_VijayAbhiyandiscussion
  Jai Hind 🫡

Test numbers eos_data/current.json se aate hain (roz ke builder se update hota hai).

Env: BOT_TOKEN, CHANNEL_ID (secrets), optional EOS_TEST_LINK, TG_SESSION/TG_API_ID/TG_API_HASH (dedupe)

Usage:
  python3 daily_eos_post_job.py --dry-run   # caption dikhao, post nahi
  python3 daily_eos_post_job.py             # post karo
"""
import argparse, json, os, pathlib, sys, urllib.request, uuid

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DISCUSSION = "https://t.me/NDA_VijayAbhiyandiscussion"
DEFAULT_LINK = "https://harrigurjar902-design.github.io/nda-vijay-automation/"


def load_current(path: pathlib.Path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    alt = pathlib.Path.cwd() / "eos_data" / "current.json"
    if alt.exists():
        return json.loads(alt.read_text(encoding="utf-8"))
    return {}


def find_poster(current):
    cands = []
    if current.get("poster_file"):
        cands += [SCRIPT_DIR / current["poster_file"],
                  SCRIPT_DIR / "eos_data" / current["poster_file"],
                  pathlib.Path.cwd() / current["poster_file"]]
    cands += [SCRIPT_DIR / "eos_poster.jpg", SCRIPT_DIR / "eos_data" / "eos_poster.jpg",
              pathlib.Path.cwd() / "eos_poster.jpg"]
    for c in cands:
        if c.exists():
            return c
    return None


def build_caption(eng_n, maths_n, link):
    return (
        "NDA विजय अभियान 🫡\n\n"
        f"📚 Test: Exam orientation series test-{eng_n}(English) + MATHS TEST-{maths_n}\n"
        "📝 Questions: 60+20= 80 questions\n"
        "⏱ Time: 60 min+45 Min=105 minutes\n"
        "🎯 Marks: +4 / -1.33 & +2.5 / -0.83\n\n"
        "Attempt both tests here: 👇👇\n\n"
        f"{link}\n\n"
        f"Share your score on the telegram group, Join- {DISCUSSION}\n"
        "Jai Hind 🫡"
    )


def send_photo(token, chat_id, path: pathlib.Path, caption: str):
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    boundary = "----nva" + uuid.uuid4().hex
    def field(name, value):
        return (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n').encode("utf-8")
    body = field("chat_id", chat_id) + field("caption", caption)
    data = path.read_bytes()
    fname = path.name.replace('"', "")
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{fname}"\r\n'
             f'Content-Type: image/jpeg\r\n\r\n').encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def already_posted(marker: str) -> bool:
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    chan = "NDA_VijayAbhiyan"  # hardcoded username: numeric CHANNEL_ID resolve fail hota hai (dedupe bypass bug)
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
                entity = await client.get_input_entity(chan)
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
        print(f"WARN: dedupe check fail ({e}) — double-post rokne ke liye SKIP karta hoon", flush=True)
        return True


def link_ok(url):
    """Test link asal me khulta hai ya nahi (HTTP 200) — post se pehle pakka check."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read(2048)
            return r.status == 200
    except Exception as e:
        print(f"LINK CHECK FAIL {type(e).__name__}: {e}", flush=True)
        return False


def main():
    ap = argparse.ArgumentParser(description="EOS daily 8:45 PM announcement post")
    ap.add_argument("--data", default=str(SCRIPT_DIR / "eos_data" / "current.json"))
    ap.add_argument("--english", type=int, default=0)
    ap.add_argument("--maths", type=int, default=0)
    ap.add_argument("--link", default="")
    ap.add_argument("--poster", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    current = load_current(pathlib.Path(args.data))
    eng_n = args.english or int(current.get("english_test", 0) or 0)
    maths_n = args.maths or int(current.get("maths_test", 0) or 0)
    link = args.link or os.environ.get("EOS_TEST_LINK", "").strip() or current.get("test_link") or DEFAULT_LINK
    link = link.replace("/nda-vijay-automation/n/", "/nda-vijay-automation/")  # safety: purana /n/ bug
    if link.rstrip("/") == DEFAULT_LINK.rstrip("/") and eng_n and maths_n:
        link = f"{DEFAULT_LINK}ndavijayabhiyan-eos-test-{eng_n}{maths_n}/"
    expected_slug = f"ndavijayabhiyan-eos-test-{eng_n}{maths_n}" if eng_n and maths_n else ""
    if expected_slug and expected_slug not in link:
        fixed_link = f"{DEFAULT_LINK}{expected_slug}/"
        print(f"LINK FIX: expected slug link me nahi tha, sahi link lagaya: {fixed_link}", flush=True)
        link = fixed_link
    caption = build_caption(eng_n, maths_n, link)
    poster = pathlib.Path(args.poster) if args.poster else find_poster(current)
    print(f"English Test-{eng_n} | Maths Test-{maths_n} | link={link}", flush=True)
    print(f"Poster: {poster}", flush=True)
    print("--- caption ---\n" + caption, flush=True)

    if not link_ok(link):
        print(f"ERROR: test link khul nahi raha ({link}) - galat link ke saath post NAHI karunga.", flush=True)
        return 3
    print("LINK CHECK PASS: test link 200 OK hai.", flush=True)

    # Scoring gate: current test ke ans int hone chahiye, warna galat-scoring wala test post nahi hoga
    try:
        _data_file = current.get("data_file", "")
        _dp = SCRIPT_DIR / "eos_data" / _data_file if _data_file else None
        if _dp and _dp.exists():
            _d = json.loads(_dp.read_text(encoding="utf-8"))
            _bad = 0
            for _it in _d.get("maths", []):
                if not isinstance(_it.get("ans"), int) or isinstance(_it.get("ans"), bool):
                    _bad += 1
            _eng = _d.get("english", {})
            for _it in (_eng.values() if isinstance(_eng, dict) else _eng):
                if not isinstance(_it.get("ans"), int) or isinstance(_it.get("ans"), bool):
                    _bad += 1
            if _bad:
                print(f"ERROR: scoring data me {_bad} galat-type ans hain - post NAHI karunga (pehle check_eos_scoring.py chalao).", flush=True)
                return 4
            print("SCORING CHECK PASS: saare ans int hain.", flush=True)
    except Exception as _e:
        print(f"ERROR: scoring check fail ({type(_e).__name__}: {_e}) - post NAHI karunga.", flush=True)
        return 4

    if args.dry_run:
        print("DRY-RUN: Telegram par kuch post nahi kiya gaya.", flush=True)
        return 0

    token = os.environ.get("BOT_TOKEN", "").strip()
    chat_id = os.environ.get("CHANNEL_ID", "@NDA_VijayAbhiyan").strip() or "@NDA_VijayAbhiyan"
    if not token:
        print("ERROR: BOT_TOKEN env nahi hai.", flush=True)
        return 2
    if poster is None or not poster.exists():
        print("ERROR: poster image nahi mili (eos_poster.jpg).", flush=True)
        return 2
    marker = f"test-{eng_n}(English)"
    if already_posted(marker):
        print(f"SKIP: aaj ke test ki announcement pehle se post hai ({marker})", flush=True)
        return 0
    res = send_photo(token, chat_id, poster, caption)
    ok = bool(res.get("ok"))
    mid = ((res.get("result") or {}).get("message_id"))
    print(f"POSTED: ok={ok} message_id={mid}", flush=True)
    if not ok:
        print("Telegram response:", json.dumps(res)[:500], flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
