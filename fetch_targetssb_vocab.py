#!/usr/bin/env python3
"""
TargetSSB Daily Vocabulary Fetcher (https://targetssb.in/vocab)

Rule (user-defined): vocab site par late aati hai, isliye POSTER ke liye
EK DIN PEHLE wali vocab uthani hai, lekin poster par POST wale din ki date lagegi.
Example: 29 Dec ko poster banao -> source vocab = 28 Dec (site se), poster date = 29 Dec.

Usage:
  python3 fetch_targetssb_vocab.py --source-date 2026-12-28 --out queue_vocab_2026-12-28.csv
  (default source-date = kal (today-1))

Site ka data encrypted API se aata hai, isliye ye script real browser (Playwright)
se page kholkar, date navigation se pichla din select karke text padhta hai.
Pehli baar: pip install playwright && playwright install chromium
"""
import argparse, csv, os, re, sys, time
from datetime import date, timedelta, datetime

def displayed_date(txt):
    m = re.search(r"Daily vocab - (\d{1,2} \w+ \d{4})", txt)
    if not m:
        m = re.search(r"Daily vocabulary\s+(\w+ \d{1,2}, \d{4})", txt)
    if not m:
        return None
    s = m.group(1).replace(",", "")
    for fmt in ("%d %B %Y", "%B %d %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None

def parse_words(txt):
    # Entries look like:
    # 1. Acclaim (Noun/Verb)\nMeaning: ...\nEnglish: ...\nSynonyms: ...\nAntonyms: ...\nExample: ...\nHindi: ...
    pat = re.compile(
        r"(\d+)\.\s+(.+?)\s*\(([^)]+)\)\s*\n"
        r"Meaning:\s*(.+?)\s*\nEnglish:\s*(.+?)\s*\n"
        r"Synonyms:\s*(.+?)\s*\nAntonyms:\s*(.+?)\s*\n"
        r"Example:\s*(.+?)\s*\nHindi:\s*(.+?)(?=\n\d+\.|\n\d{1,2} \w+ \d{4}|\nTarget SSB|\Z)",
        re.S)
    rows = []
    for m in pat.finditer(txt):
        rows.append({
            "word": re.sub(r"^\d+\.\s*", "", m.group(2).strip()),
            "pos": m.group(3).strip(),
            "hindi": m.group(4).strip(),
            "english": m.group(5).strip(),
            "synonyms": m.group(6).strip(),
            "antonyms": m.group(7).strip(),
            "example": m.group(8).strip(),
        })
    return rows

def fetch_page_text():
    """Page load with retries. networkidle par site atak sakti hai (1 Jan 2027 timeout bug),
    isliye domcontentloaded + content-wait + 3 attempts."""
    from playwright.sync_api import sync_playwright
    last_err = None
    for attempt in range(1, 4):
        pw = None; b = None
        try:
            pw = sync_playwright().start()
            b = pw.chromium.launch(headless=True)
            pg = b.new_page(viewport={"width":1280,"height":1000},
                            user_agent="Mozilla/5.0 Chrome/126 Safari/537.36")
            try:
                pg.goto("https://targetssb.in/vocab", wait_until="domcontentloaded", timeout=60000)
            except Exception:
                pass  # aadha load page par bhi content-wait try hoga
            try:
                pg.wait_for_function("() => document.body && (document.body.innerText.includes('Daily vocab') || document.body.innerText.includes('Meaning:'))", timeout=30000)
            except Exception:
                pg.wait_for_timeout(5000)
            txt = pg.inner_text("body")
            if "Meaning:" not in txt and "Daily vocab" not in txt:
                raise RuntimeError("page load hua lekin vocab content nahi mila")
            print(f"Page load OK (attempt {attempt})")
            return pg, b, pw
        except Exception as e:
            last_err = e
            print(f"Attempt {attempt} fail: {type(e).__name__}: {e}")
            try:
                if b: b.close()
            except Exception:
                pass
            try:
                if pw: pw.stop()
            except Exception:
                pass
            time.sleep(5 * attempt)
    raise last_err

def click_prev_day(pg):
    # Date text ke parent row ka pehla child = prev arrow (svg 32x32)
    box = pg.evaluate("""() => {
        const all=[...document.querySelectorAll('*')];
        const el=all.find(e=>e.children.length===0 && /^(January|February|March|April|May|June|July|August|September|October|November|December) \\d{1,2}, \\d{4}$/.test((e.innerText||'').trim()));
        if(!el) return null;
        const row=el.parentElement; const first=row.children[0];
        const r=first.getBoundingClientRect();
        return {x:r.x+r.width/2, y:r.y+r.height/2};
    }""")
    if not box:
        raise RuntimeError("Date row / prev button nahi mila — site layout badla ho sakta hai")
    pg.mouse.click(box["x"], box["y"])
    pg.wait_for_timeout(3500)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-date", default="", help="YYYY-MM-DD (default: kal = today-1)")
    ap.add_argument("--out", default="", help="CSV output path")
    ap.add_argument("--allow-earlier", action="store_true", help="target date site par na ho to displayed latest (1 din peeche tak) fallback use karo")
    args = ap.parse_args()

    today = date.today()
    target = datetime.strptime(args.source_date, "%Y-%m-%d").date() if args.source_date else today - timedelta(days=1)
    out = args.out or f"queue_vocab_{target.isoformat()}.csv"

    pg, b, pw = fetch_page_text()
    try:
        txt = pg.inner_text("body")
        disp = displayed_date(txt)
        print(f"Site par latest date: {disp} | chahiye (source): {target}")
        if disp and disp < target and not args.allow_earlier:
            waited = 0
            while disp < target and waited < 900:
                print(f"Site {disp} par atka hai, {target} chahiye - 2 min baad phir check...")
                time.sleep(120); waited += 120
                try:
                    pg.reload(wait_until="domcontentloaded", timeout=60000)
                    pg.wait_for_function("() => document.body && (document.body.innerText.includes('Daily vocab') || document.body.innerText.includes('Meaning:'))", timeout=30000)
                except Exception:
                    pass
                txt = pg.inner_text("body")
                nd = displayed_date(txt)
                if nd: disp = nd
                print(f"  retry -> displayed: {disp}")
        clicks = 0
        while disp and disp > target and clicks < 4:
            click_prev_day(pg)
            txt = pg.inner_text("body")
            disp = displayed_date(txt)
            clicks += 1
            print(f"  prev click {clicks} -> displayed: {disp}")
        if disp != target:
            if args.allow_earlier and disp and disp < target and (target - disp).days == 1:
                print(f"⚠️ Source date {target} site par abhi nahi hai - latest available {disp} fallback use kar raha hoon.")
                target = disp
            else:
                print(f"❌ Source date {target} nahi mili (displayed: {disp}). Site par vocab late ho sakti hai — kal tak wait karo ya --source-date purani date do.")
                sys.exit(1)
        rows = parse_words(txt)
        if len(rows) != 10:
            print(f"⚠️ Words count {len(rows)} mila (expected 10) — page text save kar raha hoon check ke liye")
            open("targetssb_debug_text.txt","w",encoding="utf-8").write(txt)
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["word","pos","hindi","english","synonyms","antonyms","example"])
            w.writeheader(); w.writerows(rows)
        print(f"✅ {len(rows)} words saved: {out} (source date {target})")
        for r in rows: print(" -", r["word"])
    finally:
        try: b.close()
        except Exception: pass
        try: pw.stop()
        except Exception: pass
