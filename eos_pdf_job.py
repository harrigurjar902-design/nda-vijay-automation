#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN — Exam Orientation Series "next-day PDF" job (daily 11:00 AM IST)
=================================================================================
Test jis din 8:45 PM live hua, uske NEXT DAY 11:00 baje ye job 2 PDFs banata hai
aur channel par post karta hai — bilkul purane design me:

  1) ENGLISH PDF  "NDA Vijay ABHIYAN - Exam Orientation Series Test-<n>.pdf"
     - Cover header (logo + title), spec table, INSTRUCTIONS
     - Saare 60 questions + options (section/directions ke saath)
     - PART 2: ANSWER KEY table (10 columns, bilkul sample jaisi)
     - Saare 60 detailed explanations (Answer / CONCEPT / option-wise / Rule)
     Caption (channel ki purani post jaisi):
       Exam Orientation Series — Test <n>
         NDA Vijay ABHIYAN
       Share your score on the telegram group, Join- https://t.me/NDA_VijayAbhiyandiscussion
       Jai Hind 🫡

  2) MATHS PDF  "NDA_Vijay_ABHIYAN_Maths_Day_<day>_Target_NDA_1_2027.pdf"
     - Navy header bar, 20 questions (2-column boxes), ANSWER KEY table last me
     Caption:
       📍 Maths Exam orientation series: Day-<day>
       📖 Chapter: <chapter>
       Yesterday's math test PDF

Data kahan se aata hai:
  eos_data/current.json  ->  data_file (e.g. test49_maths11.json)
  Us file me english {q, options, ans, section, exp} x60 + maths x20 hote hain.
  (Ye file roz ke test builder se banti hai aur repo me commit hoti hai.)

Env (GitHub secrets, pehle se set hain):
  BOT_TOKEN, CHANNEL_ID, TG_SESSION (dedupe ke liye, optional), TG_API_ID, TG_API_HASH

Usage:
  python3 eos_pdf_job.py --dry-run                 # sirf PDFs banao, post nahi
  python3 eos_pdf_job.py                           # banao + post karo
  python3 eos_pdf_job.py --only english --dry-run
"""
import argparse, base64, io, json, os, pathlib, re, sys, urllib.request, urllib.parse, uuid, html as htmlmod

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
LETTERS = "abcd"
DISCUSSION = "https://t.me/NDA_VijayAbhiyandiscussion"
CHANNEL_LINK = "https://t.me/NDA_VijayAbhiyan"


# ---------------------------------------------------------------- utilities
def load_data(current_path: pathlib.Path):
    cur = json.loads(current_path.read_text(encoding="utf-8"))
    if "english" in cur and "maths" in cur:
        return cur, current_path.parent
    data_file = cur.get("data_file", "")
    cand = (current_path.parent / data_file) if data_file else None
    if cand is not None and cand.exists():
        data = json.loads(cand.read_text(encoding="utf-8"))
    else:
        data = cur
    # current.json ke overrides data par lagao
    for k in ("english_test", "maths_test", "maths_day", "maths_chapter", "maths_chapter_short"):
        if k in cur:
            data[k] = cur[k]
    return data, current_path.parent


def find_logo_uri():
    candidates = [
        SCRIPT_DIR / "logo_NDA_VijayAbhiyan.jpg",
        SCRIPT_DIR / "eos_data" / "logo_NDA_VijayAbhiyan.jpg",
        pathlib.Path.cwd() / "logo_NDA_VijayAbhiyan.jpg",
        SCRIPT_DIR / "logo" / "1000048078_3.jpg",
    ]
    for c in candidates:
        if c.exists():
            try:
                from PIL import Image
                im = Image.open(c).convert("RGB")
                if im.width > 320:
                    im = im.resize((320, 320))
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=90)
                return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
            except Exception:
                return "data:image/jpeg;base64," + base64.b64encode(c.read_bytes()).decode()
    print("WARN: logo file nahi mili, PDF header me logo nahi aayega", flush=True)
    return ""


def esc(s):
    return htmlmod.escape(str(s), quote=False)


def clean_inline(s):
    """Explanation segment ko PDF-safe HTML banao: <br> -> space, check-mark hatao."""
    s = re.sub(r"<br\s*/?>", " ", str(s))
    s = s.replace("✓", "").replace(" ✔", "")
    return re.sub(r"[ \t]{2,}", " ", s).strip()


def parse_exp(exp):
    """exp HTML se (answer_letter, concept, options_wise, rule) nikalo."""
    m_ans = re.search(r"Answer:\s*\(([a-d])\)", exp)
    letter = (m_ans.group(1) if m_ans else "?")
    m_con = re.search(r"Concept:\s*(.*?)(?:<br>\s*<strong>Option-wise|Option-wise analysis)", exp, re.S | re.I)
    concept = clean_inline(m_con.group(1)) if m_con else ""
    m_opt = re.search(r"Option-wise analysis:</strong>(.*?)(?:<br>\s*<strong>Rule|Rule, usage)", exp, re.S | re.I)
    options_wise = clean_inline(m_opt.group(1)) if m_opt else ""
    m_rule = re.search(r"Rule, usage &amp; examples:</strong>(.*)\Z", exp, re.S | re.I)
    if not m_rule:
        m_rule = re.search(r"Rule, usage & examples:</strong>(.*)\Z", exp, re.S | re.I)
    rule = clean_inline(m_rule.group(1)) if m_rule else ""
    return letter, concept, options_wise, rule


# ---------------------------------------------------------------- ENGLISH PDF
ENG_CSS = r"""
* { box-sizing: border-box; }
body { font-family: Georgia, 'Times New Roman', 'DejaVu Serif', serif; color: #17233c; margin: 0; font-size: 16px; line-height: 1.5; }
.head { display: flex; align-items: flex-start; gap: 18px; }
.logo-box { width: 92px; height: 92px; flex: 0 0 92px; border: 2px solid #a97c0e; border-radius: 12px; overflow: hidden; background: #0b1e3a; }
.logo-box img { width: 100%; height: 100%; object-fit: cover; display: block; }
.kicker { color: #a97c0e; font-weight: bold; letter-spacing: 2.5px; font-size: 15px; margin-top: 4px; }
.title { color: #12284b; font-size: 37px; font-weight: bold; line-height: 1.15; margin: 6px 0 8px 0; }
.subtitle { color: #43506b; font-size: 17px; }
.joinbar { margin-top: 20px; background: #0e2242; color: #fff; border-left: 6px solid #a97c0e; padding: 11px 18px; display: flex; justify-content: space-between; font-size: 15.5px; border-radius: 3px; }
.joinbar b { color: #f2b705; font-weight: bold; }
.joinbar a.extlink { color: #f2b705; text-decoration: none; }
table.spec { width: 100%; border-collapse: collapse; margin-top: 22px; font-size: 15px; }
table.spec th { background: #edf1f6; text-align: left; padding: 9px 12px; border: 1px solid #c3cedd; color: #12284b; }
table.spec td { padding: 9px 12px; border: 1px solid #c3cedd; vertical-align: top; }
h2.sec { color: #12284b; font-size: 21px; margin: 30px 0 0 0; padding-bottom: 7px; border-bottom: 2.5px solid #a97c0e; letter-spacing: .2px; }
h2.instr { border-bottom: none; padding-bottom: 2px; }
ol.instr-list { margin: 8px 0 0 0; padding-left: 26px; }
ol.instr-list li { margin-bottom: 9px; }
.dirbox { background: #f4f7fb; border-left: 4px solid #12284b; padding: 13px 18px; margin: 16px 0 4px 0; font-style: italic; color: #26344f; }
.q { padding: 13px 0 15px 0; border-bottom: 1px dotted #b9c4d6; page-break-inside: avoid; }
.q .stem { margin: 0 0 8px 0; }
.q .opts div { margin: 4px 0 4px 22px; }
.partbar { margin-top: 26px; background: #0e2242; color: #fff; border-left: 6px solid #a97c0e; padding: 12px 18px; font-size: 21px; font-weight: bold; letter-spacing: .3px; page-break-inside: avoid; }
table.key { width: 100%; border-collapse: collapse; margin-top: 0; font-size: 14.5px; }
table.key th { background: #12284b; color: #fff; border: 1px solid #12284b; padding: 7px 2px; text-align: center; }
table.key td { border: 1px solid #c3cedd; padding: 7px 2px; text-align: center; }
table.key tr:nth-child(even) td { background: #f4f7fb; }
.exp { padding: 16px 0 18px 0; border-bottom: 1px dotted #b9c4d6; page-break-inside: avoid; font-size: 15px; }
.exp-head { color: #12284b; font-weight: bold; font-size: 16.5px; margin-bottom: 4px; }
.concept-label { color: #a97c0e; font-weight: bold; }
.exp p { margin: 5px 0; }
.exp .optlines { margin-left: 18px; }
.rule-label { color: #12284b; font-weight: bold; font-style: normal; }
"""


def english_html(data, logo_uri):
    eng_n = int(data.get("english_test", 0) or 0)
    eng = data["english"]
    nums = sorted(int(k) for k in eng.keys())
    first, last = nums[0], nums[-1]
    range_label = data.get("range_label") or f"Questions {first}–{last}"
    sections_covered = data.get("sections_covered", "")
    booklet_phrase = data.get("booklet_phrase") or f"the first {len(nums)} items ({range_label}) across {data.get('sections_phrase','all sections')}"
    titles = data.get("section_titles", {})
    out = []
    out.append(f"""<!doctype html><html><head><meta charset="utf-8">
<title>NDA Vijay ABHIYAN - Exam Orientation Series Test-{eng_n}</title>
<style>{ENG_CSS}</style></head><body>""")
    logo_img = f'<img src="{logo_uri}" alt="NDA Vijay ABHIYAN">' if logo_uri else ""
    out.append(f"""
<div class="head">
  <div class="logo-box">{logo_img}</div>
  <div>
    <div class="kicker">NDA VIJAY ABHIYAN</div>
    <div class="title">Exam Orientation Series Test-{eng_n}</div>
    <div class="subtitle">{esc(data.get("subtitle_prefix", "NDA Examination"))} • English Practice Booklet ({range_label})</div>
  </div>
</div>
<div class="joinbar"><span>Join Official Telegram Channel for Daily Tests &amp; PDFs</span><b><a href="{CHANNEL_LINK}" class="extlink">{CHANNEL_LINK}</a></b></div>
<table class="spec"><tr>
  <th style="width:22%">Test Series</th><th style="width:14%">Total Items</th><th style="width:40%">Sections Covered</th><th style="width:24%">Penalty for Wrong Answer</th></tr>
<tr><td><b>Exam Orientation Series Test-{eng_n}</b></td><td>{len(nums)}<br>Questions</td><td>{esc(sections_covered)}</td><td>One-third (0.33) of the marks assigned</td></tr></table>
<h2 class="sec instr">INSTRUCTIONS</h2>
<ol class="instr-list">
<li>This Test Booklet contains <b>{esc(booklet_phrase)}</b>. Each item has four responses (answers). Choose the one response you consider the best.</li>
<li>Directions are given at the head of each group of items. Read them carefully; the form of the items changes within sections.</li>
<li>Penalty for wrong answers: one-third (0.33) of the marks assigned to an item will be deducted for each wrong answer. There is no penalty for an item left blank.</li>
<li>The Answer Key and Detailed Explanations are provided immediately after Question {last}. Do not consult them until you have finished the test.</li>
</ol>""")
    # questions with structure insertions
    structure = data.get("english_structure", [])
    by_before = {}
    for e in structure:
        by_before.setdefault(int(e.get("before", 0)), []).append(e)
    for n in nums:
        for e in by_before.get(n, []):
            if e.get("type") == "section":
                out.append(f'<h2 class="sec">{esc(e.get("title",""))}</h2>')
            elif e.get("type") == "directions":
                out.append(f'<div class="dirbox">Directions ({esc(e.get("items",""))}): {esc(e.get("text",""))}</div>')
        q = eng[str(n)]
        opts = "".join(f"<div>({LETTERS[i]}) {opt}</div>" for i, opt in enumerate(q["options"]))
        out.append(f'<div class="q"><p class="stem"><b>{n}.</b> {q["q"]}</p><div class="opts">{opts}</div></div>')
    # answer key (PART 2) — 10 columns, sample jaisa
    out.append(f'<div class="partbar">PART 2: ANSWER KEY ({range_label.upper()})</div>')
    rows = []
    for start in range(first, last + 1, 10):
        cells = []
        for n in range(start, min(start + 10, last + 1)):
            cells.append(f"<td>{n}. ({LETTERS[int(eng[str(n)]['ans'])]})</td>")
        while len(cells) < 10:
            cells.append("<td></td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    head = "".join(f"<th>Col {i+1}</th>" for i in range(10))
    out.append(f'<table class="key"><tr>{head}</tr>{"".join(rows)}</table>')
    # explanations (PART 3 content, sample ki tarah section headings ke saath)
    cur_sec = None
    for n in nums:
        q = eng[str(n)]
        sec = str(q.get("section", ""))
        if sec != cur_sec:
            cur_sec = sec
            out.append(f'<h2 class="sec">{esc(titles.get(sec, ""))}</h2>')
        letter, concept, optwise, rule = parse_exp(q.get("exp", ""))
        out.append(f"""<div class="exp">
<div class="exp-head">{n}. Answer ({letter})</div>
<div><span class="concept-label">CONCEPT:</span> {concept}</div>
<p class="optlines">{optwise}</p>
<p><span class="rule-label">Rule, Usage &amp; Examples:</span> {rule}</p>
</div>""")
    out.append("</body></html>")
    return "\n".join(out)


# ---------------------------------------------------------------- MATHS PDF
MATHS_CSS = r"""
* { box-sizing: border-box; }
@page { size: A4; margin: 0; }
body { font-family: Arial, Helvetica, 'DejaVu Sans', sans-serif; color: #15233c; margin: 0; font-size: 12.6px; line-height: 1.36; }
.wm { position: fixed; top: 46%; left: 50%; transform: translate(-50%,-50%) rotate(-30deg); font-size: 58px; font-weight: 800; color: rgba(11,30,58,.05); letter-spacing: 3px; white-space: nowrap; z-index: 0; }
.headbar { background: #0b1e3a; border: 1.5px solid #a97c0e; border-radius: 12px; padding: 15px 20px; display: flex; align-items: center; gap: 16px; color: #fff; }
.headbar .logo-circ { width: 58px; height: 58px; flex: 0 0 58px; border-radius: 50%; border: 2px solid #a97c0e; overflow: hidden; background: #0b1e3a; }
.headbar .logo-circ img { width: 100%; height: 100%; object-fit: cover; display: block; }
.headbar .kicker { color: #f2b705; font-weight: bold; letter-spacing: 1.6px; font-size: 16px; }
.headbar .mtitle { font-weight: bold; font-size: 19px; margin-top: 3px; }
.headbar .msub { color: #b9c8e4; font-size: 13.5px; margin-top: 3px; }
.headbar .right { margin-left: auto; text-align: right; }
.pill { display: inline-block; background: #f2b705; color: #0b1e3a; font-weight: bold; font-size: 13.5px; padding: 6px 14px; border-radius: 7px; letter-spacing: .4px; }
.headbar .chan { color: #7fb0ff; font-size: 13.5px; margin-top: 7px; font-weight: bold; }
.headbar .chan a { color: #7fb0ff; text-decoration: none; }
.cols { columns: 2; column-gap: 16px; margin-top: 18px; position: relative; z-index: 1; }
.qbox { break-inside: avoid; border: 1.3px solid #1b3358; border-left: 5px solid #1b3358; border-radius: 9px; padding: 8px 11px 9px 11px; margin-bottom: 9px; background: #fff; }
.qbox .stem { margin: 0 0 6px 0; }
.optgrid { display: grid; grid-template-columns: 1fr 1fr; row-gap: 4px; column-gap: 10px; }
.optgrid .olab { color: #2563eb; font-weight: bold; }
.keyhead { text-align: center; font-size: 18px; font-weight: bold; color: #0b1e3a; letter-spacing: 1.2px; margin-top: 16px; padding-bottom: 6px; border-bottom: 2.5px solid #a97c0e; page-break-inside: avoid; }
table.keym { width: 100%; border-collapse: collapse; margin-top: 14px; page-break-inside: avoid; }
table.keym td { border: 1.4px solid #1b3358; padding: 7px 4px; text-align: center; font-weight: bold; font-size: 13.5px; }
table.keym tr:nth-child(even) td { background: #f4f7fb; }
.footbar { margin-top: 14px; background: #0b1e3a; border: 1.5px solid #a97c0e; border-radius: 12px; padding: 10px 18px; color: #dbe6f7; text-align: center; font-size: 13px; line-height: 1.55; page-break-inside: avoid; }
.footbar b { color: #f2b705; }
.footbar a { color: #f2b705; text-decoration: none; }
"""


def maths_html(data, logo_uri):
    day = int(data.get("maths_day") or data.get("maths_test") or 0)
    chapter_short = data.get("maths_chapter_short") or data.get("maths_chapter", "")
    chapter = data.get("maths_chapter", chapter_short)
    maths = sorted(data["maths"], key=lambda x: int(x["id"]))
    logo_img = f'<img src="{logo_uri}" alt="NDA Vijay ABHIYAN">' if logo_uri else ""
    out = []
    out.append(f"""<!doctype html><html><head><meta charset="utf-8">
<title>NDA Vijay ABHIYAN — Maths Exam Orientation Series Day-{day}</title>
<script>window.MathJax = {{ tex: {{ inlineMath: [['\\\\(','\\\\)']] }} }};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
<style>{MATHS_CSS}</style></head><body>
<div class="wm">NDA VIJAY ABHIYAN 2027</div>
<div class="headbar">
  <div class="logo-circ">{logo_img}</div>
  <div>
    <div class="kicker">NDA VIJAY ABHIYAN</div>
    <div class="mtitle">MATHS EXAM ORIENTATION SERIES — DAY {day}</div>
    <div class="msub">{esc(chapter_short)} &nbsp;|&nbsp; {len(maths)} Practice Questions</div>
  </div>
  <div class="right"><span class="pill">TARGET NDA 1 2027</span><div class="chan"><a href="{CHANNEL_LINK}">t.me/NDA_VijayAbhiyan</a></div></div>
</div>
</div>""")
    # --- 2-column layout (table se, taaki print me page-break saaf ho) ---
    # Chromium me CSS columns print par footer/margin overlap kar sakte hain,
    # isliye questions ko height-estimate se pages me chunk karke har page par
    # left/right do column table banate hain (sample design jaisa hi look).
    def _box_units(it):
        import math as _math
        txt = str(it.get("q", "")) + " " + " ".join(str(x) for x in it.get("options", []))
        txt = re.sub(r"\\[a-zA-Z]+", "x", txt)
        txt = txt.replace("\\(", "").replace("\\)", "").replace("{", "").replace("}", "")
        return _math.ceil(len(txt) / 38) + 3
    _pages, _cur, _sum = [], [], 0
    for _it in maths:
        _u = _box_units(_it)
        if _cur and _sum + _u > 118:
            _pages.append(_cur); _cur, _sum = [], 0
        _cur.append(_it); _sum += _u
    if _cur:
        _pages.append(_cur)
    def _box_html(item):
        n = int(item["id"])
        opts_html = "".join(
            f'<span><span class="olab">({LETTERS[i]})</span> {opt}</span>'
            for i, opt in enumerate(item["options"])
        )
        return (f'<div class="qbox"><p class="stem"><b>{n}.</b> {item["q"]}</p>'
                f'<div class="optgrid">{opts_html}</div></div>')
    for _pi, _chunk in enumerate(_pages):
        _half = (len(_chunk) + 1) // 2
        _left = "".join(_box_html(x) for x in _chunk[:_half])
        _right = "".join(_box_html(x) for x in _chunk[_half:])
        _mt = "18px" if _pi == 0 else "0px"
        _pb = "page-break-after:always;" if _pi < len(_pages) - 1 else ""
        out.append(
            f'<table style="width:100%;border-collapse:separate;border-spacing:0;margin-top:{_mt};{_pb}">'
            f'<tr><td style="width:50%;vertical-align:top;padding-right:8px;">{_left}</td>'
            f'<td style="width:50%;vertical-align:top;padding-left:8px;">{_right}</td></tr></table>'
        )
    # answer key table (5 cols x 4 rows)
    out.append(f'<div class="keyhead">ANSWER KEY — DAY {day} ({esc(chapter.upper())})</div>')
    rows = []
    for start in range(0, len(maths), 5):
        cells = []
        for item in maths[start:start + 5]:
            letter = item.get("key") or LETTERS[int(item["ans"])]
            cells.append(f"<td>{int(item['id'])}. ({letter})</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    out.append(f'<table class="keym">{"".join(rows)}</table>')
    out.append(f"""<div class="footbar">For Daily NDA 1 2027 Practice Sheets, Notes &amp; Updates, Join Official Telegram Channel: <b><a href="{CHANNEL_LINK}">{CHANNEL_LINK}</a></b><br>Discussion Group: <b><a href="{DISCUSSION}">{DISCUSSION}</a></b></div>""")
    out.append("</body></html>")
    return "\n".join(out)


# ---------------------------------------------------------------- PDF render
def html_to_pdf(html_text, out_path: pathlib.Path, footer_left: str, footer_right: str, wait_ms=1500, margins=None):
    from playwright.sync_api import sync_playwright
    tmp = out_path.resolve().with_suffix(".tmp.html")
    tmp.write_text(html_text, encoding="utf-8")
    footer = (
        '<div style="width:100%;display:flex;justify-content:space-between;align-items:center;'
        'padding:5mm 14mm 0 14mm;font-family:Georgia,\'DejaVu Serif\',serif;font-size:9px;color:#5b6b85;">'
        f'<span>{footer_left}</span>'
        f'<span>{footer_right}</span></div>'
    )
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(tmp.as_uri(), wait_until="networkidle", timeout=60000)
        # MathJax (maths PDF) ka wait: typeset complete ho jaye
        try:
            page.wait_for_function(
                "() => window.MathJax && MathJax.startup && MathJax.startup.document && MathJax.typesetPromise",
                timeout=20000,
            )
            page.wait_for_timeout(1200)
        except Exception:
            pass
        page.wait_for_timeout(wait_ms)
        page.pdf(
            path=str(out_path), format="A4", print_background=True,
            display_header_footer=True,
            header_template="<span></span>",
            footer_template=footer,
            margin=margins or {"top": "13mm", "bottom": "16mm", "left": "13mm", "right": "13mm"},
        )
        browser.close()
    try:
        tmp.unlink()
    except Exception:
        pass
    return out_path


def add_pdf_link_annotations(pdf_path: pathlib.Path):
    """Footer (template) me jo link text print hota hai use bhi clickable banao.

    Body wale links (<a href>) Chromium khud annotation bana deta hai.
    Footer template ke links kabhi-kabhi annotation nahi bante, isliye
    PyMuPDF se har page par link text dhoondh kar URI annotation lagate hain
    (jo pehle se clickable hai uspar duplicate nahi lagta).
    """
    try:
        import pymupdf as fitz
    except Exception:
        import fitz
    doc = fitz.open(pdf_path)
    targets = [
        ("https://t.me/NDA_VijayAbhiyan", CHANNEL_LINK),
        ("t.me/NDA_VijayAbhiyan", CHANNEL_LINK),
        ("NDA_VijayAbhiyandiscussion", DISCUSSION),
    ]
    added = 0
    for page in doc:
        existing = [fitz.Rect(l["from"]) for l in page.get_links() if l.get("from")]
        for phrase, uri in targets:
            for rect in page.search_for(phrase):
                # pehle se usi jagah link hai to chhodo
                dup = False
                for er in existing:
                    inter = fitz.Rect(rect) & er
                    if inter.get_area() > 0.5 * max(rect.get_area(), 1):
                        dup = True
                        break
                if dup:
                    continue
                page.insert_link({"kind": fitz.LINK_URI, "from": rect, "uri": uri})
                existing.append(fitz.Rect(rect))
                added += 1
    tmp_out = pdf_path.with_suffix(".linked.pdf")
    doc.save(tmp_out)
    doc.close()
    tmp_out.replace(pdf_path)
    return added


def pdf_link_uris(pdf_path: pathlib.Path):
    try:
        import pymupdf as fitz
    except Exception:
        import fitz
    doc = fitz.open(pdf_path)
    uris = []
    for page in doc:
        for l in page.get_links():
            if l.get("uri"):
                uris.append(l["uri"])
    n_pages = len(doc)
    doc.close()
    return uris, n_pages


# ---------------------------------------------------------------- Telegram bot
def send_document(token, chat_id, path: pathlib.Path, caption: str):
    url = f"https://api.telegram.org/bot{token}/sendDocument"
    boundary = "----nva" + uuid.uuid4().hex
    def field(name, value):
        return (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n').encode("utf-8")
    body = field("chat_id", chat_id) + field("caption", caption)
    data = path.read_bytes()
    fname = path.name.replace('"', "")
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{fname}"\r\n'
             f'Content-Type: application/pdf\r\n\r\n').encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def already_posted_marker(marker: str) -> bool:
    """Telethon se channel me pehle se ye PDF post hai ya nahi (dedupe)."""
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
                async for m in client.iter_messages(entity, limit=80):
                    text = m.message or ""
                    fn = ""
                    if m.document:
                        for a in (m.document.attributes or []):
                            if getattr(a, "file_name", None):
                                fn = a.file_name
                    if marker in text or marker in fn:
                        found = True
                        break
                return found
            finally:
                await client.disconnect()
        return bool(asyncio.run(_check()))
    except Exception as e:
        print(f"WARN: dedupe check fail ({e}) — double-post rokne ke liye SKIP karta hoon", flush=True)
        return True


def maybe_advance_current(data, eng_n, day):
    """PDFs+announcement ke baad current.json ko AGLE test par badhao — lekin sirf
    tab jab agle test ki data file (eos_data/test<N>_maths<D>.json) repo me pehle
    se ho. Isse shaam 8:45 wala post sahi (agle) test announce karega bina manual
    step ke. Fail ho to sirf WARN (job successful hi rahega)."""
    try:
        import subprocess as _sp
        nxt_eng, nxt_day = int(eng_n) + 1, int(day) + 1
        data_file = f"test{nxt_eng}_maths{nxt_day}.json"
        here = pathlib.Path(__file__).resolve().parent
        if not (here / "eos_data" / data_file).exists():
            print(f"AUTO-ADVANCE SKIP: {data_file} repo me nahi hai (agle test ka data ready nahi hai).", flush=True)
            return
        cur_path = here / "eos_data" / "current.json"
        cur = json.loads(cur_path.read_text(encoding="utf-8"))
        if int(cur.get("english_test") or 0) != int(eng_n):
            print("AUTO-ADVANCE SKIP: current.json pehle se is test se aage hai.", flush=True)
            return
        slug = f"ndavijayabhiyan-eos-test-{nxt_eng}{nxt_day}"
        old_slug = cur.get("test_slug", "")
        old_link = cur.get("test_link", "")
        if old_slug and old_slug in old_link:
            base = old_link.split(old_slug)[0]
            if not base.endswith("/"):
                base += "/"
        else:
            base = "https://harrigurjar902-design.github.io/nda-vijay-automation/"
        base = base.replace("/nda-vijay-automation/n/", "/nda-vijay-automation/")
        new = dict(cur)
        new.update({
            "english_test": nxt_eng,
            "maths_test": nxt_day,
            "maths_day": nxt_day,
            "maths_chapter": fetch_next_maths_chapter(nxt_day) or cur.get("maths_chapter", ""),
            "data_file": data_file,
            "test_slug": slug,
            "test_link": base + slug + "/",
        })
        cur_path.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        def _git(*a):
            r = _sp.run(["git", *a], cwd=str(here), capture_output=True, text=True, timeout=120)
            if r.returncode != 0:
                raise RuntimeError(f"git {' '.join(a[:2])} fail: {(r.stderr or r.stdout)[:300]}")
            return r
        _git("config", "user.email", "eos-auto@nda-vijay-abhiyan.local")
        _git("config", "user.name", "EOS auto-advance")
        _git("add", "eos_data/current.json")
        _git("commit", "-m", f"eos_data: advance current to Test-{nxt_eng} / Day-{nxt_day} (auto after PDFs)")
        _git("push", "origin", "HEAD:main")
        print(f"AUTO-ADVANCE DONE: current.json ab Test-{nxt_eng} / Day-{nxt_day} par hai (link {new['test_link']}).", flush=True)
    except Exception as e:
        print(f"WARN auto-advance fail (PDFs/announcement par koi asar nahi): {type(e).__name__}: {e}", flush=True)


# ---------------------------------------------------------------- captions
def english_caption(data):
    n = int(data.get("english_test", 0) or 0)
    return (f"Exam Orientation Series — Test {n}\n"
            f"  NDA Vijay ABHIYAN \n"
            f"Share your score on the telegram group, Join- {DISCUSSION}\n"
            f"Jai Hind 🫡")


def maths_caption(data):
    day = int(data.get("maths_day") or data.get("maths_test") or 0)
    chapter = data.get("maths_chapter", "")
    return (f"📍 Maths Exam orientation series: Day-{day}\n"
            f"📖 Chapter: {chapter}\n"
            f"Yesterday's math test PDF")


def send_message(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text[:4096], "disable_web_page_preview": "true"}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_next_maths_chapter(next_day):
    """Praveen Sir (@parveensirnda) channel se Day-(next_day) PDF ka chapter.
    Caption me na ho to PDF ke pehle page se nikaalta hai. Na mile/masla ho to ''."""
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    if not (sess and api_id and api_hash):
        return ""
    try:
        import asyncio
        from telethon import TelegramClient
        from telethon.sessions import StringSession

        async def _find():
            client = TelegramClient(StringSession(sess), int(api_id), api_hash)
            await client.connect()
            try:
                ent = await client.get_input_entity("parveensirnda")
                pat = re.compile(rf"^Day_0*{int(next_day)}_")

                async def _chapter_of(m):
                    cap = m.message or ""
                    mm = re.search(r"Chapter[:\-]\s*([^\n|]+)", cap)
                    if mm:
                        return mm.group(1).strip()
                    data_b = await client.download_media(m.document, file=bytes)
                    if data_b:
                        try:
                            import fitz
                            doc = fitz.open(stream=data_b, filetype="pdf")
                            txt = doc[0].get_text()
                            _flat = txt[:1200].replace("\n", "|")
                            _parts = [s.strip() for s in _flat.split("|") if s.strip()]
                            for _i, _seg in enumerate(_parts):
                                if f"Day {next_day}" in _seg and "CHALLENGE" in " ".join(_parts[max(0, _i-1):_i+1]).upper():
                                    for _cand in (_parts[_i+2] if _i + 2 < len(_parts) else "",
                                                  _parts[_i+1] if _i + 1 < len(_parts) else ""):
                                        if _cand and "question" not in _cand.lower() and not re.search(r"\d{4}", _cand):
                                            return _cand
                            mm2 = re.search(r"Chapter[:\-]\s*([^\n|]+)", txt)
                            if mm2:
                                return mm2.group(1).strip()
                        except Exception:
                            pass
                    return ""

                # Pehle server-side search (purani files bhi milti hain), phir haal ke 400 messages.
                for _kw in (f"Day_{int(next_day):03d}", f"Day {int(next_day)}"):
                    try:
                        async for m in client.iter_messages(ent, search=_kw, limit=30):
                            fn = ""
                            if m.document:
                                for a in (m.document.attributes or []):
                                    if getattr(a, "file_name", None):
                                        fn = a.file_name
                            if fn and pat.match(fn):
                                return await _chapter_of(m)
                    except Exception:
                        pass
                async for m in client.iter_messages(ent, limit=400):
                    fn = ""
                    if m.document:
                        for a in (m.document.attributes or []):
                            if getattr(a, "file_name", None):
                                fn = a.file_name
                    if fn and pat.match(fn):
                        return await _chapter_of(m)
                return ""
            finally:
                await client.disconnect()
        return (asyncio.run(_find()) or "").strip()
    except Exception as e:
        print(f"WARN next maths chapter fetch fail: {type(e).__name__}: {e}", flush=True)
        return ""


def next_test_caption(data, eng_n, day, next_chapter):
    """PDFs ke baad wali announcement: agle (kal sham ke) tests ki jankari."""
    import datetime as _dt
    _ist = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
    test_date = _dt.datetime.now(_ist).date()
    datestr = test_date.strftime("%d %B %Y")
    lines = [f"📢 Today's Exam orientation series tests ({datestr})", "",
             f"📚 English — Exam Orientation Series Test-{eng_n + 1}", "",
             f"🧮 Maths — Maths Exam Orientation Series Day-{day + 1}", ""]
    if next_chapter:
        lines.append(f"📖 Maths Chapter: {next_chapter}")
        lines.append("")
    lines += ["⏱️ Timing: Aaj shaam 8:45 PM sharp", "", f"Join- {DISCUSSION}"]
    return "\n".join(lines), datestr


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="EOS next-day PDFs (11 AM) maker + poster")
    ap.add_argument("--data", default=str(SCRIPT_DIR / "eos_data" / "current.json"))
    ap.add_argument("--out-dir", default="eos_pdfs")
    ap.add_argument("--only", choices=["all", "english", "maths"], default="all")
    ap.add_argument("--dry-run", action="store_true", help="Sirf PDFs banao, Telegram par post mat karo")
    ap.add_argument("--english", type=int, default=0)
    ap.add_argument("--maths", type=int, default=0)
    ap.add_argument("--chapter", default="")
    args = ap.parse_args()

    data_path = pathlib.Path(args.data)
    if not data_path.exists():
        alt = pathlib.Path.cwd() / "eos_data" / "current.json"
        if alt.exists():
            data_path = alt
    data, _base = load_data(data_path)
    if not data.get("test_link"):
        try:
            _cur = json.loads(pathlib.Path(data_path).read_text(encoding="utf-8"))
            if isinstance(_cur, dict) and _cur.get("test_link"):
                data["test_link"] = _cur["test_link"]
        except Exception:
            pass
    if args.english:
        data["english_test"] = args.english
    if args.maths:
        data["maths_test"] = args.maths
        data["maths_day"] = args.maths
    if args.chapter:
        data["maths_chapter"] = args.chapter

    eng_n = int(data.get("english_test", 0) or 0)
    day = int(data.get("maths_day") or data.get("maths_test") or 0)
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logo_uri = find_logo_uri()
    _nums = sorted(int(k) for k in data.get("english", {}).keys()) if data.get("english") else []
    _numrange = f"{_nums[0]}-{_nums[-1]}" if _nums else "?"
    print(f"English Test-{eng_n} | Maths Day-{day} | chapter={data.get('maths_chapter','')} | PDF numbering (original source): {_numrange}", flush=True)

    token = os.environ.get("BOT_TOKEN", "").strip()
    chat_id = os.environ.get("CHANNEL_ID", "@NDA_VijayAbhiyan").strip() or "@NDA_VijayAbhiyan"
    if not args.dry_run and not token:
        print("ERROR: BOT_TOKEN env nahi hai (post ke liye chahiye, ya --dry-run use karo).", flush=True)
        return 2

    jobs = []
    if args.only in ("all", "english"):
        eng_name = f"NDA Vijay ABHIYAN - Exam Orientation Series Test-{eng_n}.pdf"
        eng_pdf = out_dir / eng_name
        html_text = english_html(data, logo_uri)
        footer_left = f'NDA Vijay ABHIYAN • Exam Orientation Series Test-{eng_n} • <b><a href="{CHANNEL_LINK}">t.me/NDA_VijayAbhiyan</a></b>'
        footer_right = 'Page <span class="pageNumber"></span> of <span class="totalPages"></span>'
        html_to_pdf(html_text, eng_pdf, footer_left, footer_right, wait_ms=800)
        _added = add_pdf_link_annotations(eng_pdf)
        _uris, _np = pdf_link_uris(eng_pdf)
        assert CHANNEL_LINK in _uris, f"English PDF me channel link clickable nahi hai! uris={sorted(set(_uris))}"
        print(f"English PDF ready: {eng_pdf} ({eng_pdf.stat().st_size} bytes) | pages={_np} | link annotations added={_added} | clickable links={sorted(set(_uris))}", flush=True)
        jobs.append(("english", eng_pdf, english_caption(data), eng_name))
    if args.only in ("all", "maths"):
        maths_name = f"NDA_Vijay_ABHIYAN_Maths_Day_{day}_Target_NDA_1_2027.pdf"
        maths_pdf = out_dir / maths_name
        html_text = maths_html(data, logo_uri)
        footer_left = "NDA VIJAY ABHIYAN | TARGET NDA 1 2027"
        footer_right = f'Join Telegram: <a href="{CHANNEL_LINK}">t.me/NDA_VijayAbhiyan</a> | Page <span class="pageNumber"></span> of <span class="totalPages"></span>'
        html_to_pdf(html_text, maths_pdf, footer_left, footer_right, wait_ms=2500, margins={"top": "10mm", "bottom": "14mm", "left": "11mm", "right": "11mm"})
        _added = add_pdf_link_annotations(maths_pdf)
        _uris, _np = pdf_link_uris(maths_pdf)
        assert CHANNEL_LINK in _uris and DISCUSSION in _uris, f"Maths PDF me links clickable nahi hain! uris={sorted(set(_uris))}"
        print(f"Maths PDF ready: {maths_pdf} ({maths_pdf.stat().st_size} bytes) | pages={_np} | link annotations added={_added} | clickable links={sorted(set(_uris))}", flush=True)
        jobs.append(("maths", maths_pdf, maths_caption(data), maths_name))

    if args.dry_run:
        print("DRY-RUN: Telegram par kuch post nahi kiya gaya.", flush=True)
        for _k, pdf, caption, _n in jobs:
            print(f"\n--- caption ({_k}) ---\n{caption}", flush=True)
        _cap, _ds = next_test_caption(data, eng_n, day, fetch_next_maths_chapter(day + 1))
        print(f"\n--- announcement (agle kal ke tests) ---\n{_cap}", flush=True)
        return 0

    for kind, pdf, caption, marker_name in jobs:
        if already_posted_marker(marker_name):
            print(f"SKIP {kind}: pehle se post hai ({marker_name})", flush=True)
            continue
        res = send_document(token, chat_id, pdf, caption)
        ok = bool(res.get("ok"))
        mid = ((res.get("result") or {}).get("message_id"))
        print(f"POSTED {kind}: ok={ok} message_id={mid} file={pdf.name}", flush=True)
        if not ok:
            print("Telegram response:", json.dumps(res)[:500], flush=True)
            return 1

    # --- Kal shaam ke tests ki jankari (PDFs ke turant baad; dedupe ke saath) ---
    try:
        _cap, _ds = next_test_caption(data, eng_n, day, fetch_next_maths_chapter(day + 1))
        _marker = f"Today's Exam orientation series tests ({_ds})"
        if already_posted_marker(_marker):
            print(f"SKIP announcement: pehle se post hai ({_marker})", flush=True)
        else:
            _res = send_message(token, chat_id, _cap)
            print(f"ANNOUNCED tonight tests: ok={bool(_res.get('ok'))} "
                  f"message_id={(_res.get('result') or {}).get('message_id')}", flush=True)
    except Exception as _e:
        print(f"WARN announcement fail (PDF posts par koi asar nahi): {type(_e).__name__}: {_e}", flush=True)
    # --- Auto-advance current.json agle test par (data file repo me ho tabhi) ---
    maybe_advance_current(data, eng_n, day)
    return 0


if __name__ == "__main__":
    sys.exit(main())
