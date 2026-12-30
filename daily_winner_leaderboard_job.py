#!/usr/bin/env python3
"""
Daily Winner + Combined Leaderboard job (NDA Vijay Abhiyan).

Timing rule (user fixed):
  - Test goes live daily at 8:45 PM.
  - Students can attempt till next day 8:00 PM.
  - This job runs next day at 8:00 PM (20:00 IST = 14:30 UTC) and posts:
      1) English winner score-card photo (exact app scorecard style) + badhai caption
      2) Maths winner score-card photo + badhai caption
      3) Combined leaderboard photo (English /240 + Maths /50 = /290, sab students)
    (Individual score cards of every student are NOT posted.)

Ranking rules:
  - Ek student ke multiple attempts me se BEST attempt count hota hai.
  - English combined/winner me sirf FULL test (60 Qs, 240 marks) count hota hai;
    section-wise attempts combined me nahi judte (fair ranking ke liye).
  - Combined total = best English (full) score + best Maths score.
    Jiska ek hi test attempt hai, dusre column me em-dash dikhega aur total
    me sirf attempt kiya hua test judta hai.

Usage:
  python3 daily_winner_leaderboard_job.py                 # auto test numbers, post to Telegram
  python3 daily_winner_leaderboard_job.py --english 50 --maths 12 --test-date 2026-12-31
  python3 daily_winner_leaderboard_job.py --dry-run       # sirf images + summary, koi post nahi
  python3 daily_winner_leaderboard_job.py --fixture sample.json --dry-run --out-dir ./out

Env:
  FIREBASE_DB_URL (default: existing NDA Vijay RTDB url)
  BOT_TOKEN, CHANNEL_ID (Telegram posting; dry-run me nahi chahiye)
  TG_SESSION, TG_API_ID, TG_API_HASH (optional; duplicate-post rokne ke liye)
"""
import argparse, asyncio, json, os, re, sys, time, uuid
import urllib.request, urllib.error
from datetime import date, datetime, time as dtime, timedelta
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageOps

IST = ZoneInfo("Asia/Kolkata")
DEFAULT_FIREBASE = "https://nda-vijay-abhiyan-default-rtdb.firebaseio.com"
CHANNEL_HANDLE = "@NDA_VijayAbhiyan"
GROUP_LINK = "https://t.me/NDA_VijayAbhiyanDiscussion"

# ---------------- helpers ----------------

def http_get_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8") or "null")

def fmt_score(v):
    v = float(v or 0)
    if abs(v - round(v)) < 1e-9:
        return f"{v:.2f}"
    return f"{v:.2f}"

def parse_time_formatted(s):
    m = re.search(r"(?:(\d+)\s*h)?\s*(\d+)\s*m\s*(\d+)\s*s", str(s or ""))
    if m:
        return int(m.group(2) or 0) * 60 + int(m.group(3) or 0) + int(m.group(1) or 0) * 3600
    m = re.search(r"(\d+)\s*m", str(s or ""))
    return int(m.group(1)) * 60 if m else 0

def fmt_time_total(sec):
    sec = int(sec or 0)
    if sec >= 3600:
        return f"{sec // 3600}h {(sec % 3600) // 60}m"
    return f"{sec // 60}m {sec % 60}s"

def name_key(name):
    return re.sub(r"\s+", " ", str(name or "")).strip().lower()

def normalize_entries(raw, fallback_max):
    if not raw:
        return []
    items = raw.values() if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
    out = []
    for it in items:
        if not isinstance(it, dict) or not it.get("studentName"):
            continue
        out.append({
            "studentName": re.sub(r"\s+", " ", str(it.get("studentName"))).strip(),
            "score": float(it.get("score") or 0),
            "maxMarks": float(it.get("maxMarks") or fallback_max),
            "correct": int(it.get("correct") or 0),
            "wrong": int(it.get("wrong") or 0),
            "unattempted": int(it.get("unattempted") or 0),
            "accuracy": float(it.get("accuracy") or 0),
            "timeFormatted": str(it.get("timeFormatted") or "0m 0s"),
            "timestamp": int(it.get("timestamp") or 0),
            "mode": str(it.get("mode") or ""),
            "sectionId": it.get("sectionId"),
            "testLabel": str(it.get("testLabel") or ""),
        })
    return out

def in_window(entry, start_ms, end_ms):
    ts = entry.get("timestamp") or 0
    return start_ms <= ts <= end_ms

def best_per_student(entries):
    best = {}
    for e in entries:
        k = name_key(e["studentName"])
        if not k:
            continue
        cur = best.get(k)
        if cur is None or (e["score"], e["accuracy"], -e["timestamp"]) > (cur["score"], cur["accuracy"], -cur["timestamp"]):
            best[k] = e
    return best

def rank_subject(entries):
    best = best_per_student(entries)
    return sorted(best.values(), key=lambda e: (-e["score"], -e["accuracy"], e["timestamp"] or 0))

def is_full_english(e):
    if e.get("mode") == "section" or e.get("sectionId"):
        return False
    return float(e.get("maxMarks") or 0) >= 200

def build_combined(eng_best, maths_best):
    rows = []
    for k in set(eng_best) | set(maths_best):
        en, ma = eng_best.get(k), maths_best.get(k)
        total = (en["score"] if en else 0) + (ma["score"] if ma else 0)
        corr = (en["correct"] if en else 0) + (ma["correct"] if ma else 0)
        wrong = (en["wrong"] if en else 0) + (ma["wrong"] if ma else 0)
        att = corr + wrong
        acc = round(corr * 100 / att) if att else 0
        tsec = parse_time_formatted(en["timeFormatted"] if en else "") + parse_time_formatted(ma["timeFormatted"] if ma else "")
        earliest = min([x["timestamp"] for x in (en, ma) if x and x["timestamp"]] or [0])
        rows.append({
            "name": (en or ma)["studentName"], "eng": en, "maths": ma,
            "total": total, "correct": corr, "wrong": wrong, "accuracy": acc,
            "timeSec": tsec, "timestamp": earliest,
        })
    rows.sort(key=lambda r: (-r["total"], -r["correct"], -r["accuracy"], r["timestamp"] or 0))
    return rows

# ---------------- images ----------------

FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
FONT_CANDIDATES_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]

def font(size, bold=True):
    for p in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REG):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def find_logo():
    here = os.path.dirname(os.path.abspath(__file__))
    for p in [os.path.join(here, "logo_NDA_VijayAbhiyan.jpg"),
              os.path.join(here, "assets/logo_NDA_VijayAbhiyan.jpg"),
              os.path.join(os.getcwd(), "logo_NDA_VijayAbhiyan.jpg"),
              "/home/user/NDA_Vijay_Abhiyan_Automation/logo_NDA_VijayAbhiyan.jpg"]:
        if os.path.exists(p):
            return p
    return None

def gradient_bg(w, h):
    img = Image.new("RGB", (w, h))
    dr = ImageDraw.Draw(img)
    c1 = (15, 23, 42); c2 = (23, 37, 84); c3 = (30, 27, 75)
    for x in range(w):
        t = x / max(w - 1, 1)
        if t < 0.5:
            a, b, u = c1, c2, t * 2
        else:
            a, b, u = c2, c3, (t - 0.5) * 2
        col = tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))
        dr.line([(x, 0), (x, h)], fill=col)
    # soft decorative circles (like app card)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([w - 260, -140, w + 120, 240], fill=(59, 130, 246, 26))
    od.ellipse([-160, h - 240, 220, h + 140], fill=(99, 102, 241, 26))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def fit_text(draw, text, max_w, start_size, bold=True):
    size = start_size
    while size > 18:
        f = font(size, bold)
        if draw.textlength(text, font=f) <= max_w:
            return f, text
        size -= 2
    # truncate
    t = text
    f = font(18, bold)
    while t and draw.textlength(t + "…", font=f) > max_w:
        t = t[:-1]
    return f, t + "…"

def rounded_logo(size):
    path = find_logo()
    if not path:
        return None
    im = Image.open(path).convert("RGB")
    im = ImageOps.fit(im, (size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size, size], radius=max(10, size // 5), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out

def winner_card(entry, title, subject, out_path):
    W, H = 1200, 780
    img = gradient_bg(W, H).convert("RGB")
    dr = ImageDraw.Draw(img)
    white = (255, 255, 255); gold = (251, 191, 36); blue200 = (191, 219, 254)
    # gold inner border
    dr.rounded_rectangle([18, 18, W - 18, H - 18], radius=36, outline=(202, 160, 60), width=3)
    logo = rounded_logo(118)
    if logo:
        img.paste(logo, (52, 52), logo)
        dr.rounded_rectangle([52, 52, 52 + 118, 52 + 118], radius=24, outline=(251, 191, 36), width=3)
    x0 = 52 + (140 if logo else 0)
    # pill
    pill_y = 58
    _pill_txt = "NDA VIJAY ABHIYAN \u2022 OFFICIAL SCORECARD"
    _pf = font(20, True); _pw = int(dr.textlength(_pill_txt, font=_pf)) + 44
    dr.rounded_rectangle([x0, pill_y, x0 + _pw, pill_y + 42], radius=21, fill=(29, 78, 216), outline=(96, 165, 250))
    dr.text((x0 + 22, pill_y + 10), _pill_txt, font=_pf, fill=(219, 234, 254))
    # WINNER badge top-right above score box
    dr.rounded_rectangle([W - 330, 52, W - 52, 104], radius=26, fill=gold)
    dr.text((W - 330 + 22, 64), "★  WINNER  ★", font=font(28, True), fill=(15, 23, 42))
    tf, title_t = fit_text(dr, title, W - x0 - 380, 46, True)
    dr.text((x0, pill_y + 58), title_t, font=tf, fill=white)
    nf, name_t = fit_text(dr, entry["studentName"], W - x0 - 380, 32, True)
    dr.text((x0, pill_y + 122), "Candidate: ", font=font(28, False), fill=blue200)
    dr.text((x0 + dr.textlength("Candidate: ", font=font(28, False)), pill_y + 122), name_t, font=nf, fill=white)
    # net score box (right, like app)
    bx0, by0, bx1, by1 = W - 350, 150, W - 52, 320
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=(30, 41, 74), outline=(71, 85, 105))
    dr.text((bx0 + 28, by0 + 26), "NET SCORE", font=font(24, True), fill=blue200)
    vmax = 240 if subject == "english" else 50
    sf, st = fit_text(dr, f'{fmt_score(entry["score"])} / {int(vmax)}', bx1 - bx0 - 50, 54, True)
    dr.text((bx0 + 28, by0 + 72), st, font=sf, fill=gold)
    _wf, _wt = fit_text(dr, subject.upper() + " WINNER", bx1 - bx0 - 56, 22, True)
    dr.text((bx0 + 28, by0 + 138), _wt, font=_wf, fill=(203, 213, 225))
    # divider
    dr.line([(52, 330), (W - 52, 330)], fill=(255, 255, 255, 70), width=2)
    # 4 stat boxes
    per = 4.0 if subject == "english" else 2.5
    stats = [
        ("Correct Answers", str(entry["correct"]), f'+{fmt_score(entry["correct"] * per)} Marks', (110, 231, 183)),
        ("Wrong Answers", str(entry["wrong"]), f'-{fmt_score(entry["wrong"] * per / 3)} Marks', (253, 164, 175)),
        ("Unattempted", str(entry["unattempted"]), "0.00 Penalty", (203, 213, 225)),
        ("Accuracy", f'{entry["accuracy"]:.0f}%', f'Time: {entry["timeFormatted"]}', (252, 211, 77)),
    ]
    bw, gap, y0 = 258, 20, 372
    for i, (label, val, sub, col) in enumerate(stats):
        bx = 52 + i * (bw + gap)
        dr.rounded_rectangle([bx, y0, bx + bw, y0 + 230], radius=24, fill=(30, 41, 74), outline=(71, 85, 105))
        dr.text((bx + 24, y0 + 26), label, font=font(24, True), fill=col)
        dr.text((bx + 24, y0 + 70), val, font=font(52, True), fill=white)
        dr.text((bx + 24, y0 + 150), sub, font=font(24, False), fill=col)
    # footer
    dr.text((52, H - 92), "NDA Vijay Abhiyan  •  Exam Orientation Series", font=font(26, True), fill=blue200)
    fh = f"{{channel}}"
    txt = CHANNEL_HANDLE
    tw = dr.textlength(txt, font=font(26, True))
    dr.text((W - 52 - tw, H - 92), txt, font=font(26, True), fill=(147, 197, 253))
    img.convert("RGB").save(out_path, quality=92)
    return out_path

def combined_leaderboard(rows, eng_n, maths_n, test_date, out_path):
    W = 1200
    header_h, row_h, footer_h = 300, 78, 96
    H = header_h + 64 + len(rows) * row_h + footer_h + 30
    img = gradient_bg(W, H).convert("RGB")
    dr = ImageDraw.Draw(img)
    white = (255, 255, 255); gold = (251, 191, 36); blue200 = (191, 219, 254); slate300 = (203, 213, 225)
    dr.rounded_rectangle([18, 18, W - 18, H - 18], radius=36, outline=(202, 160, 60), width=3)
    logo = rounded_logo(132)
    if logo:
        img.paste(logo, (52, 44), logo)
        dr.rounded_rectangle([52, 44, 184, 176], radius=26, outline=(251, 191, 36), width=3)
    x0 = 216
    dr.text((x0, 52), "Combined Leaderboard", font=font(56, True), fill=white)
    dr.text((x0, 126), f"English Test-{eng_n}  (/240)  +  Maths Test-{maths_n}  (/50)  =  /290", font=font(30, True), fill=gold)
    d0 = test_date.strftime("%d %b")
    d1 = (test_date + timedelta(days=1)).strftime("%d %b")
    dr.text((x0, 172), f"Test window: {d0}, 8:45 PM  –  {d1}, 8:00 PM tak ke saare attempts", font=font(26, False), fill=blue200)
    dr.text((x0, 210), "Har student ka BEST Full Test attempt count kiya gaya hai.", font=font(24, False), fill=slate300)
    ty = header_h
    # table header
    dr.rounded_rectangle([40, ty, W - 40, ty + 56], radius=16, fill=(30, 64, 120))
    cols = [(95, "RANK", True), (350, "STUDENT", False), (660, f"ENGLISH TEST-{eng_n}", True), (870, f"MATHS TEST-{maths_n}", True), (1062, "COMBINED", True)]
    for cx, label, center in cols:
        f = font(21, True); tw = dr.textlength(label, font=f)
        xx = cx - tw / 2 if center else 165
        dr.text((xx, ty + 15), label, font=f, fill=blue200)
    y = ty + 56 + 10
    rank_colors = [(245, 158, 11), (203, 213, 225), (217, 119, 6)]
    for idx, r in enumerate(rows):
        rank = idx + 1
        if idx % 2 == 0:
            dr.rounded_rectangle([40, y + 4, W - 40, y + row_h - 4], radius=18, fill=(31, 45, 78))
        if rank <= 3:
            dr.rounded_rectangle([40, y + 4, 48, y + row_h - 4], radius=4, fill=gold)
        # rank circle
        rcx, rcy, rr = 95, y + row_h // 2, 27
        col = rank_colors[rank - 1] if rank <= 3 else (71, 85, 105)
        dr.ellipse([rcx - rr, rcy - rr, rcx + rr, rcy + rr], fill=col)
        rt = str(rank); rf = font(26, True); rtw = dr.textlength(rt, font=rf)
        dr.text((rcx - rtw / 2, rcy - 17), rt, font=rf, fill=(15, 23, 42) if rank <= 3 else white)
        nf, nt = fit_text(dr, r["name"], 370, 31, True)
        dr.text((165, y + 12), nt, font=nf, fill=white)
        dr.text((165, y + 48), f'Accuracy {r["accuracy"]}%  •  Time {fmt_time_total(r["timeSec"])}', font=font(20, False), fill=slate300)
        def cell(cx, entry, is_total=False, total=None):
            if is_total:
                txt = fmt_score(total); sub = f'C {r["correct"]} • W {r["wrong"]}'; main_col = gold
            elif entry is None:
                txt = "—"; sub = "not attempted"; main_col = slate300
            else:
                txt = fmt_score(entry["score"]); sub = f'C {entry["correct"]} • W {entry["wrong"]}'; main_col = white
            f1 = font(32, True); tw1 = dr.textlength(txt, font=f1)
            dr.text((cx - tw1 / 2, y + 10), txt, font=f1, fill=main_col)
            f2 = font(19, False); tw2 = dr.textlength(sub, font=f2)
            dr.text((cx - tw2 / 2, y + 48), sub, font=f2, fill=slate300)
        cell(660, r["eng"]); cell(870, r["maths"]); cell(1062, None, True, r["total"])
        y += row_h
    fy = H - footer_h - 6
    dr.text((52, fy), "Badhaai ho sabko!  •  Aise hi roz practice karo.", font=font(25, True), fill=gold)
    fh = f"Channel: {CHANNEL_HANDLE}"
    dr.text((52, fy + 36), fh, font=font(23, False), fill=blue200)
    tw = dr.textlength(CHANNEL_HANDLE, font=font(23, True))
    dr.text((x0, fy + 36), "", font=font(23, False), fill=blue200)
    img.convert("RGB").save(out_path, quality=92)
    return out_path

# ---------------- telegram ----------------

def send_photo(token, chat_id, path, caption):
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    for attempt in range(3):
        try:
            boundary = "----nva" + uuid.uuid4().hex
            with open(path, "rb") as fh:
                data = fh.read()
            def part(name, value):
                return (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n").encode()
            body = part("chat_id", str(chat_id))
            body += part("caption", caption[:1000])
            body += part("parse_mode", "HTML")
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{os.path.basename(path)}\"\r\nContent-Type: image/jpeg\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
            req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as r:
                resp = json.loads(r.read().decode())
            if resp.get("ok"):
                return resp
            raise RuntimeError(f"Telegram error: {resp}")
        except Exception as e:
            print(f"send_photo attempt {attempt+1} failed: {e}", flush=True)
            if attempt == 2:
                raise
            time.sleep(3)

async def already_posted(marker):
    """Fail-closed dedupe: creds na hon ya scan fail ho to True (SKIP) —
    double-post rokna priority hai; watchdog baad me retry karega."""
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    chan = "NDA_VijayAbhiyan"  # hardcoded username (numeric CHANNEL_ID Telethon resolve nahi karta)
    if not (sess and api_id and api_hash):
        print("SKIP: TG_* env nahi hai — bina dedupe check post nahi karunga (fail-closed).", flush=True)
        return True
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    client = TelegramClient(StringSession(sess), int(api_id), api_hash)
    await client.connect()
    try:
        async for m in client.iter_messages(chan, limit=40):
            if marker in (m.message or ""):
                return True
        return False
    except Exception as e:
        print(f"SKIP: dedupe scan fail ({type(e).__name__}: {e}) — fail-closed, post nahi hogi.", flush=True)
        return True
    finally:
        await client.disconnect()

# ---------------- main ----------------

def detect_numbers(base):
    eng = maths = None
    try:
        keys = http_get_json(base + "/.json?shallow=true") or {}
        eng_nums = sorted(int(m.group(1)) for k in keys if (m := re.match(r"leaderboard_test(\d+)$", str(k))))
        ma_nums = sorted(int(m.group(1)) for k in keys if (m := re.match(r"leaderboard_maths_test(\d+)$", str(k))))
    except Exception as e:
        print(f"shallow listing failed ({e}); probing...", flush=True)
        eng_nums = list(range(200, 0, -1)); ma_nums = list(range(200, 0, -1))
    for n in reversed(eng_nums):
        try:
            d = http_get_json(f"{base}/leaderboard_test{n}.json")
            if d:
                eng = n; break
        except Exception:
            pass
    for n in reversed(ma_nums):
        try:
            d = http_get_json(f"{base}/leaderboard_maths_test{n}.json")
            if d:
                maths = n; break
        except Exception:
            pass
    return eng, maths

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--english", type=int, default=None)
    ap.add_argument("--maths", type=int, default=None)
    ap.add_argument("--test-date", default=None, help="YYYY-MM-DD (test jis din 8:45 PM live hua)")
    ap.add_argument("--fixture", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir", default="winner_posts")
    args = ap.parse_args()

    now_ist = datetime.now(IST)
    if args.test_date:
        test_date = datetime.strptime(args.test_date, "%Y-%m-%d").date()
    else:
        test_date = now_ist.date() - timedelta(days=1)
    start_dt = datetime.combine(test_date, dtime(20, 45), tzinfo=IST)
    end_dt = datetime.combine(test_date + timedelta(days=1), dtime(20, 0), tzinfo=IST)
    start_ms, end_ms = int(start_dt.timestamp() * 1000), int(end_dt.timestamp() * 1000)

    eng_n, maths_n = args.english, args.maths
    base = os.environ.get("FIREBASE_DB_URL", DEFAULT_FIREBASE).rstrip("/")
    if args.fixture:
        fx = json.loads(open(args.fixture, encoding="utf-8").read())
        eng_raw, ma_raw = fx.get("english", []), fx.get("maths", [])
        if eng_n is None: eng_n = fx.get("english_test", 49)
        if maths_n is None: maths_n = fx.get("maths_test", 11)
        eng_entries = normalize_entries({str(i): e for i, e in enumerate(eng_raw)}, 240)
        ma_entries = normalize_entries({str(i): e for i, e in enumerate(ma_raw)}, 50)
    else:
        if eng_n is None or maths_n is None:
            _delta = (test_date - date(2026, 12, 29)).days
            if _delta >= 0:
                # Anchor: Test-49/Day-11 = 29 Dec 2026 shaam live. test_date se numbers
                # pakke niklo (Firebase "latest" early-attempts par galat pakad sakta hai).
                if eng_n is None: eng_n = 49 + _delta
                if maths_n is None: maths_n = 11 + _delta
                print(f"Anchor numbers: English Test-{eng_n} | Maths Day-{maths_n} (test_date={test_date})", flush=True)
            else:
                d_eng, d_ma = detect_numbers(base)
                eng_n = eng_n or d_eng; maths_n = maths_n or d_ma
        if not eng_n or not maths_n:
            print("ERROR: test numbers auto-detect nahi hue — --english/--maths do.", flush=True); return 1
        eng_entries = normalize_entries(http_get_json(f"{base}/leaderboard_test{eng_n}.json"), 240)
        ma_entries = normalize_entries(http_get_json(f"{base}/leaderboard_maths_test{maths_n}.json"), 50)

    print(f"English Test-{eng_n} | Maths Test-{maths_n} | Window: {start_dt} -> {end_dt}", flush=True)
    eng_win = [e for e in eng_entries if in_window(e, start_ms, end_ms)]
    ma_win = [e for e in ma_entries if in_window(e, start_ms, end_ms)]
    eng_full = [e for e in eng_win if is_full_english(e)]
    print(f"Entries in window: English(full)={len(eng_full)} (all eng={len(eng_win)}), Maths={len(ma_win)}", flush=True)
    if not eng_full and not ma_win:
        print("SKIP: is window me koi attempt nahi mila — koi post nahi hoga.", flush=True)
        return 0

    eng_rank = rank_subject(eng_full)
    ma_rank = rank_subject(ma_win)
    eng_best = {name_key(e["studentName"]): e for e in eng_rank}
    ma_best = {name_key(e["studentName"]): e for e in ma_rank}
    combined = build_combined(eng_best, ma_best)

    os.makedirs(args.out_dir, exist_ok=True)
    eng_win_path = ma_win_path = comb_path = None
    if eng_rank:
        eng_win_path = os.path.join(args.out_dir, f"winner_english_test{eng_n}.jpg")
        winner_card(eng_rank[0], f"Exam Orientation Series — Test-{eng_n}", "english", eng_win_path)
    if ma_rank:
        ma_win_path = os.path.join(args.out_dir, f"winner_maths_test{maths_n}.jpg")
        mtitle = ma_rank[0].get("testLabel") or f"Maths Exam Orientation Series — Test-{maths_n}"
        if mtitle.lower().startswith("maths test-"):
            mtitle = "Maths Exam Orientation Series \u2014 " + mtitle[len("Maths "):]
        elif not mtitle.lower().startswith("maths"):
            mtitle = f"Maths Exam Orientation Series \u2014 Test-{maths_n}"
        winner_card(ma_rank[0], mtitle, "maths", ma_win_path)
    comb_path = os.path.join(args.out_dir, f"combined_leaderboard_test{eng_n}_maths{maths_n}.jpg")
    combined_leaderboard(combined, eng_n, maths_n, test_date, comb_path)
    print(f"Images ready: {eng_win_path} | {ma_win_path} | {comb_path}", flush=True)
    if eng_rank:
        e = eng_rank[0]; print(f"English winner: {e['studentName']} {fmt_score(e['score'])}/240 C{e['correct']} W{e['wrong']}", flush=True)
    if ma_rank:
        e = ma_rank[0]; print(f"Maths winner: {e['studentName']} {fmt_score(e['score'])}/50 C{e['correct']} W{e['wrong']}", flush=True)
    print("Combined top 10:", [(r["name"], fmt_score(r["total"])) for r in combined[:10]], flush=True)

    if args.dry_run:
        print("DRY-RUN: Telegram par kuch post nahi kiya gaya.", flush=True)
        return 0

    token = os.environ.get("BOT_TOKEN", "").strip()
    chat_id = os.environ.get("CHANNEL_ID", CHANNEL_HANDLE).strip() or CHANNEL_HANDLE
    if not token:
        print("ERROR: BOT_TOKEN env nahi hai (dry-run ke bina post nahi hoga).", flush=True); return 1

    marker = f"Combined Leaderboard — Test-{eng_n} + Maths Test-{maths_n} ({test_date.strftime('%d %b %Y')})"
    try:
        if asyncio.run(already_posted(marker)):
            print(f"SKIP: '{marker}' pehle hi post ho chuka hai (duplicate rok diya).", flush=True)
            return 0
    except Exception as e:
        print(f"SKIP: dedupe check failed ({e}) — fail-closed, double-post rokne ke liye post nahi hogi.", flush=True)
        return 0

    def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if eng_rank:
        e = eng_rank[0]
        cap = (f"🏆 <b>Badhaai ho, {esc(e['studentName'])}!</b>\n\n"
               f"English Exam Orientation Series — <b>Test-{eng_n} ke WINNER</b> 🎉\n"
               f"Net Score: <b>{fmt_score(e['score'])} / 240</b>  •  Correct: {e['correct']}  •  Wrong: {e['wrong']}  •  Accuracy: {e['accuracy']:.0f}%\n\n"
               f"Aise hi practice karte raho — <b>Jai Hind!</b> 🫡\n"
               f"Apna score discussion group me share karo: {GROUP_LINK}")
        send_photo(token, chat_id, eng_win_path, cap); print("Posted English winner card.", flush=True)
    if ma_rank:
        e = ma_rank[0]
        cap = (f"🏆 <b>Badhaai ho, {esc(e['studentName'])}!</b>\n\n"
               f"Maths Exam Orientation Series — <b>Test-{maths_n} ke WINNER</b> 🎉\n"
               f"Net Score: <b>{fmt_score(e['score'])} / 50</b>  •  Correct: {e['correct']}  •  Wrong: {e['wrong']}  •  Accuracy: {e['accuracy']:.0f}%\n\n"
               f"Aise hi practice karte raho — <b>Jai Hind!</b> 🫡\n"
               f"Apna score discussion group me share karo: {GROUP_LINK}")
        send_photo(token, chat_id, ma_win_path, cap); print("Posted Maths winner card.", flush=True)
    top_lines = []
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(combined[:3]):
        top_lines.append(f"{medals[i]} {esc(r['name'][:40])} — <b>{fmt_score(r['total'])} / 290</b>")
    cap = (f"📊 <b>{esc(marker)}</b>\n"
           f"Kal 8:45 PM se aaj 8:00 PM tak test dene wale sab students ki combined ranking (English /240 + Maths /50 = /290).\n\n"
           + ("\n".join(top_lines) + "\n\n" if top_lines else "")
           + f"Full leaderboard photo me dekho. Badhaai sabko! 🫡\nKal 8:45 PM naya test — {GROUP_LINK}")
    send_photo(token, chat_id, comb_path, cap); print("Posted combined leaderboard.", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
