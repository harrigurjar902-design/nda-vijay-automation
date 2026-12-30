#!/usr/bin/env python3
"""
Daily Editorial job (subah 10:00 IST wala slot — Barracks Buddy par aate hi turant post):
1) Barracks Buddy se aaj ka PDF download (download_editorial.py)
2) Text + bold 40 words extract (extract_editorial.py)
3) Har word pehli baar {word} se wrap, title filename se
4) Glosses auto-fill (gloss_fill.py: Wiktionary + MyMemory)
5) Dono PDFs banao (make_editorial_pdfs.py) aur channel par post karo
Trigger: 10:00 IST (cron-job.org dispatch; GitHub cron 03:30 UTC backup). Script nayi file aane tak wait karta hai

⚠️ Dhyaan: daily cron ek baar chalti hai. Agar manually dobara chalaya to
usi din duplicate post ho jayega — dobara chalane se pehle socho.
"""
import os, re, sys, json, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = os.path.dirname(os.path.abspath(__file__))
IST = ZoneInfo("Asia/Kolkata")


def run(*args):
    print("+", " ".join(args), flush=True)
    r = subprocess.run([sys.executable, *args], cwd=BASE)
    if r.returncode != 0:
        raise SystemExit(f"Step fail: {args[0]} (exit {r.returncode})")
    return r


def _paren(s, start):
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "(": depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return s[start+1:i], i+1
    return None, None

def wrap_words(data):
    def _nt(s):
        s = re.sub(r"[^a-z0-9&' ]", " ", (s or "").lower())
        s = re.sub(r"\s+", " ", s).strip()
        return s[4:] if s.startswith("the ") else s
    title_norm = _nt(data.get("title", ""))
    paras = data["paras"]
    # page-break par toote paragraphs jodo (continuation Devanagari/lowercase se shuru hota hai)
    merged = []
    for p in paras:
        if merged and p and (p[0].islower() or re.match(r"[\u0900-\u097F]", p)):
            merged[-1] = merged[-1] + " " + p
        else:
            merged.append(p)
    paras = merged
    if title_norm:
        paras = [p for p in paras if _nt(p) != title_norm]
    kept = []
    for v in data["vocab"]:
        w = v["word"]
        if title_norm and _nt(w) == title_norm:
            print(f"  title wali entry skip (vocab nahi hai): {w}")
            continue
        pat = re.compile(r"\b" + r"\s+".join(re.escape(p) for p in w.split()) + r"\b", re.I)
        entry = None
        for i, p in enumerate(paras):
            for m in pat.finditer(p):
                j = m.end()
                while j < len(p) and p[j] == " ": j += 1
                if j < len(p) and p[j] == "(":
                    content, end = _paren(p, j)
                    if content is not None:
                        # source gloss hatao, hamara formatter apna gloss lagayega
                        paras[i] = p[:m.start()] + "{" + w + "}" + p[end:]
                        segs = [x.strip() for x in content.split(";")]
                        hindi = ""
                        if segs and re.search(r"[\u0900-\u097F]", segs[-1]):
                            hindi = segs.pop()
                        entry = {"word": w, "english": "; ".join(x for x in segs if x), "hindi": hindi}
                        break
            if entry: break
        if entry is None:
            for i, p in enumerate(paras):
                m = pat.search(p)
                if m:
                    paras[i] = p[:m.start()] + "{" + w + "}" + p[m.end():]
                    entry = {"word": w, "english": "", "hindi": ""}
                    break
        if entry is None:
            print(f"  word nahi mila text me, skip: {w}")
            continue
        kept.append(entry)
        if len(kept) >= 40:
            break
    data["paras"] = paras
    data["vocab"] = kept
    return data


def already_posted_today(title):
    """Channel ke pichle posts check karo — aaj ki ye editorial pehle se hai to True (duplicate rokne ke liye)."""
    try:
        import asyncio
        from telethon import TelegramClient
        from telethon.sessions import StringSession
        async def _check():
            client = TelegramClient(StringSession(os.environ["TG_SESSION"]),
                                    int(os.environ["TG_API_ID"]), os.environ["TG_API_HASH"])
            await client.connect()
            found = False
            async for m in client.iter_messages("NDA_VijayAbhiyan", limit=20):
                t = m.message or ""
                if "Daily Editorial" in t and title in t:
                    found = True
                    break
            await client.disconnect()
            return found
        return asyncio.run(_check())
    except Exception as e:
        print(f"  dedupe check fail ({type(e).__name__}) — double-post rokne ke liye is candidate ko SKIP karta hoon")
        return True

if __name__ == "__main__":
    # 10:00 baje job shuru hota hai; nayi editorial Barracks Buddy par aate hi pakad lega.
    # Jab tak nayi file na aaye (latest file pehle se posted ho), har POLL_SEC par dobara check.
    POLL_SEC = int(os.environ.get("POLL_INTERVAL_SEC", "120"))
    MAX_WAIT_MIN = float(os.environ.get("MAX_WAIT_MIN", "120"))
    inbox = os.path.join(BASE, "editorial_inbox")
    deadline = time.time() + MAX_WAIT_MIN * 60
    src = fname = None
    while True:
        run("download_editorial.py")
        files = [f for f in os.listdir(inbox) if re.match(r"^\d+_.+\.pdf$", f, re.I)] if os.path.isdir(inbox) else []
        if files:
            files.sort(key=lambda f: int(re.match(r"^(\d+)_", f).group(1)))
            cand = files[-1]
            mm = re.match(r"^(\d+)_(.+)\.pdf$", cand, re.I)
            cand_title = mm.group(2).replace("_", " ").title() if mm else ""
            if cand_title and not already_posted_today(cand_title):
                src = os.path.join(inbox, cand); fname = cand
                print(f"Nayi editorial mili: {fname}")
                break
            print(f"Latest file '{cand}' pehle se posted hai — nayi editorial ka wait, {POLL_SEC}s baad phir check...")
        else:
            print("Abhi koi editorial file nahi mili — wait kar raha hoon...")
        if time.time() >= deadline:
            print("⏰ Max wait tak nayi editorial nahi aayi Barracks Buddy par — aaj kuch post nahi kiya. Baad me manual run kar sakte ho.")
            raise SystemExit(0)
        time.sleep(POLL_SEC)

    data_path = os.path.join(BASE, "editorial_data.json")
    run("extract_editorial.py", src, data_path)
    data = json.load(open(data_path, encoding="utf-8"))
    data = wrap_words(data)

    today = datetime.now(IST).date()
    m = re.match(r"^(\d+)_(.+)\.pdf$", fname, re.I)
    title = m.group(2).replace("_", " ").title() if m else data.get("title", "Daily Editorial")
    compact = "".join(title.split())
    data["title"] = title
    data["date_str"] = today.strftime("%d %B %Y").lstrip("0")
    data["date_iso"] = today.isoformat()
    data["out_editorial"] = f"Editorial_{today.isoformat()}_{compact}_NDA_VijayAbhiyan.pdf"
    data["out_vocab"] = f"Editorial_Vocabulary_{today.isoformat()}_{compact}_NDA_VijayAbhiyan.pdf"
    json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Title: {title} | Vocab words: {len(data['vocab'])}")
    if already_posted_today(title):
        print(f"⏭️ '{title}' aaj channel par pehle se hai — duplicate rok diya, kuch post nahi kiya.")
        raise SystemExit(0)

    run("gloss_fill.py", data_path)
    run("make_editorial_pdfs.py", "--json", data_path)

    # Post se pehle content checks - galat PDF channel par kabhi nahi jayegi
    try:
        import fitz as _fitz
        def _nt(s):
            s = re.sub(r"[^a-z0-9&' ]", " ", (s or "").lower())
            s = re.sub(r"\s+", " ", s).strip()
            return s[4:] if s.startswith("the ") else s
        _full = ""
        for _k in ("out_editorial", "out_vocab"):
            _doc = _fitz.open(os.path.join(BASE, data[_k]))
            _full += "".join(_pg.get_text() for _pg in _doc)
        _full = re.sub(r"\s+", " ", _full)
        _bad = []
        if "\u25a0" in _full or re.search(r"I{4,}", _full):
            _bad.append("black-box Hindi")
        if "manual check needed" in _full:
            _bad.append("title phantom gloss")
        if len(data.get("vocab", [])) != 40:
            _bad.append("vocab count " + str(len(data.get("vocab", []))))
        _first = _nt(data["paras"][0]) if data.get("paras") else ""
        _title_n = _nt(title)
        if _first and _title_n and (_first == _title_n or _first.startswith(_title_n)):
            _bad.append("first para = title")
        if _bad:
            print("Editorial content check FAIL: " + str(_bad) + " - galat PDF post NAHI kar raha.", flush=True)
            raise SystemExit(1)
        print("Editorial content checks PASS (no black-box/phantom, 40 vocab, first para sahi).", flush=True)
    except ImportError:
        print("WARN: fitz nahi mila, content check skip.", flush=True)

    run("telegram_bot_post.py", "--poster-doc", data["out_editorial"],
        "--caption", f"📰 Daily Editorial — {title} ({data['date_str']})\n@NDA_VijayAbhiyan")
    run("telegram_bot_post.py", "--poster-doc", data["out_vocab"],
        "--caption", f"📖 Editorial Vocabulary — {title} | 40 Words\n@NDA_VijayAbhiyan")
    print("✅ Editorial job done")
