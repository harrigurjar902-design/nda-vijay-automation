#!/usr/bin/env python3
"""
ONE-TIME FIX — 30 Dec 2026 editorial (Indian Ocean Strategic Backyard).

Pichhli (fixed-code se pehle wali) run me 2 bugs the:
 1) Source ka title hi paragraph/vocab ban gaya (starting me jhoothi line + fake gloss)
 2) 'abundant' me 'nda' substring hone se brand-filter ne use 40-list se bahar kar diya
    -> uska Hindi Times font me reh kar black-box (■) ban gaya; vocab me title entry #01
Fixed code (extract_editorial / daily_editorial_job / gloss_fill / make_editorial_pdfs)
se sahi PDFs bana kar: purane galat posts 1355/1356 delete, sahi posts dobara.
App ko asal BB source dobara bheja jata hai (app pehle se sahi tha, same-date upsert).
"""
import importlib.util, json, os, re, subprocess, sys, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OLD_IDS = [1355, 1356]  # galat Editorial + Vocabulary posts (30 Dec 10:00 IST)


def run(*args, check=True):
    print("+", " ".join(args), flush=True)
    r = subprocess.run([sys.executable, *args], cwd=BASE)
    if check and r.returncode != 0:
        raise SystemExit(f"Step fail: {args[0]} exit {r.returncode}")
    return r


def bot_api(method, payload):
    token = os.environ["BOT_TOKEN"]
    body = json.dumps(payload).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    # 1) Source download + extract (fixed code)
    run("download_editorial.py")
    inbox = os.path.join(BASE, "editorial_inbox")
    files = [f for f in os.listdir(inbox) if re.match(r"^\d+_.+\.pdf$", f, re.I)]
    files.sort(key=lambda f: int(re.match(r"^(\d+)_", f).group(1)))
    fname = files[-1]
    src = os.path.join(inbox, fname)
    print("Source:", fname, flush=True)

    data_path = os.path.join(BASE, "editorial_data.json")
    run("extract_editorial.py", src, data_path)
    spec = importlib.util.spec_from_file_location("job", os.path.join(BASE, "daily_editorial_job.py"))
    job = importlib.util.module_from_spec(spec); spec.loader.exec_module(job)
    data = json.load(open(data_path, encoding="utf-8"))
    data = job.wrap_words(data)

    m = re.match(r"^(\d+)_(.+)\.pdf$", fname, re.I)
    title = m.group(2).replace("_", " ").title() if m else data.get("title", "Daily Editorial")
    compact = "".join(title.split())
    data["title"] = title
    data["date_str"] = "30 December 2026"
    data["date_iso"] = "2026-12-30"
    data["out_editorial"] = f"Editorial_2026-12-30_{compact}_NDA_VijayAbhiyan.pdf"
    data["out_vocab"] = f"Editorial_Vocabulary_2026-12-30_{compact}_NDA_VijayAbhiyan.pdf"
    json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Title: {title} | Vocab words: {len(data['vocab'])}", flush=True)
    assert len(data["vocab"]) == 40, f"vocab count {len(data['vocab'])} != 40"
    assert any(v["word"] == "abundant" for v in data["vocab"]), "abundant missing!"

    # 2) Gloss repair + PDFs banao
    run("gloss_fill.py", data_path)
    run("make_editorial_pdfs.py", "--json", data_path)

    # 3) Check: koi black-box / title-phantom nahi hona chahiye (fail ho to purani posts mat chhedo)
    import fitz
    full = ""
    for key in ("out_editorial", "out_vocab"):
        doc = fitz.open(os.path.join(BASE, data[key]))
        full += "".join(p.get_text() for p in doc)
    assert "■" not in full, "black-box abhi bhi hai!"
    assert "manual check needed" not in full, "title phantom abhi bhi hai!"
    assert "abundant" in full and "प्रचुर" in full, "abundant/prasur missing!"
    print("CHECKS PASS: no black-box, no phantom, abundant+Hindi present.", flush=True)

    # 4) Purani galat posts delete karo (bot se)
    chat = os.environ.get("CHANNEL_ID", "-1004355959031")
    for mid in OLD_IDS:
        try:
            resp = bot_api("deleteMessage", {"chat_id": chat, "message_id": mid})
            print(f"Deleted msg {mid}: {resp.get('ok')}", flush=True)
        except Exception as e:
            print(f"Delete msg {mid} fail: {type(e).__name__}: {e}", flush=True)

    # 5) Sahi PDFs post karo (wahi captions)
    run("telegram_bot_post.py", "--poster-doc", data["out_editorial"],
        "--caption", f"📰 Daily Editorial — {title} (30 December 2026)\n@NDA_VijayAbhiyan")
    run("telegram_bot_post.py", "--poster-doc", data["out_vocab"],
        "--caption", f"📖 Editorial Vocabulary — {title} | 40 Words\n@NDA_VijayAbhiyan")
    print("✅ Corrected posts bhej diye.", flush=True)

    # 6) App ko asal BB source dobara (same date, harmless upsert)
    r = run("app_publish_job.py", "--editorial", src, check=False)
    print(f"App publish exit: {r.returncode}", flush=True)
    print("✅ FIX DONE", flush=True)


if __name__ == "__main__":
    main()
