#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN Promotion Content Generator
=============================================
Daily 10 NDA-related groups/channels ke liye taiyaar promotion content banata hai:
 - short_group.txt, short_admin_pm.txt, short_student_dm.txt (clipboard-ready short texts)
 - promotion_a4.html -> Playwright se promotion_a4.pdf (channel link har page clickable)

RULES (Telegram policy ke hisab se safe):
 - Sirf wahi groups/channels jahan link/promotion ALLOWED ho, wahan link bhejna.
 - Restriction ho to PEHLE admin se permission maangna (text ready hai).
 - Naye students ko DM sirf tab jab unhone apne aap chat kiya ho ya permission mili ho;
   bina permission ke mass-DM nahi (account ban risk). Koi jhoothi pehchan nahi.
 - Content me channel link har jagah clickable.

Usage:
  python3 promotion_content.py --out promotion_out
"""
import html, pathlib, sys

CHANNEL = "https://t.me/NDA_VijayAbhiyan"
DISCUSSION = "https://t.me/NDA_VijayAbhiyandiscussion"
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
POSTER = SCRIPT_DIR / "eos_poster.jpg"
CHANNEL_LOGO = SCRIPT_DIR / "logo_NDA_VijayAbhiyan.jpg"

SHORT_GROUP = (
    "🫡 NDA aspirants ke liye free daily system:\n"
    "• 7 AM Daily Vocabulary (10 words poster)\n"
    "• 8 AM Current Affairs — 5 defence/NDA news with source links\n"
    "• 10 AM Daily Editorial + 40 Editorial Vocabulary words\n"
    "• 8:45 PM Exam Orientation Series test (English 60Q + Maths 20Q, timer + marking)\n"
    "• 11 AM pichhle test ki PDF, 8 PM winner + combined leaderboard\n"
    "Join karo 👉 " + CHANNEL + "\nJai Hind! 🇮🇳"
)

SHORT_ADMIN_PM = (
    "Hello sir, main NDA Vijay ABHIYAN channel chalata hoon (NDA aspirants ke liye "
    "daily free vocabulary, current affairs, editorial PDFs aur shaam ko mock test "
    "series chalta hai). Kya main apke group me ek chhota sa intro post kar sakta hoon "
    "taaki students join kar sakein? Sirf ek baar, koi spam nahi. Dhanyavaad 🙏"
)

APPS = [
    ("English Study Studio", "📘", "Grammar & vocabulary practice, chapter revision, PYQs and MCQ practice.",
     "https://ndavijayabhiyanenglish.intactlinden256.chatgpt.site/"),
    ("Biology Study Studio", "🧬", "Interactive diagrams, chapter revision, PYQs and MCQ practice.",
     "https://nda-vijay-biology-studio.intactlinden256.chatgpt.site/"),
    ("Geography Study Studio", "🌍", "Visual maps, chapter notes, PYQs and performance analytics.",
     "https://nda-vijay-geography.intactlinden256.chatgpt.site/"),
    ("Chemistry Study Studio", "🧪", "Visual revision, periodic table, chapter tests and question practice.",
     "https://ndavijayabhiyanchemistry.intactlinden256.chatgpt.site/"),
]

APP_LINKS_TEXT = "\n".join(f"{e} {n}: {u}" for n, e, f, u in APPS)

SHORT_STUDENT_DM = (
    "Hello! 👋 Aap NDA ki taiyaari kar rahe ho dekh kar khushi hui.\n"
    "Hum NDA Vijay ABHIYAN par roz subah vocab, current affairs, editorial aur shaam "
    "8:45 baje free English+Maths test series chalate hain — aap bhi join karke try kar "
    "sakte ho: " + CHANNEL + "\n"
    "Agar koi doubt ho to Discussion group me pooch sakte ho: " + DISCUSSION + "\n"
    "🎁 Bonus: hamare FREE revision apps bhi try karna (notes + PYQs + practice):\n"
    + APP_LINKS_TEXT + "\n"
    "Jai Hind 🫡"
)

WEEKLY_POSTS = [
    ("Mon — Test focus",
     "📚 NDA Exam Orientation Series LIVE roz shaam 8:45 PM!\n"
     "English 60 Q (60 min) + Maths 20 Q (45 min) — timer, marking (+4/−1.33, +2.5/−0.83), "
     "result aur leaderboard ke saath.\n"
     "Aaj ka test: apna naam daal kar shuru karo 👉 channel par link milega: " + CHANNEL + "\nJai Hind 🫡"),
    ("Tue — Vocab focus",
     "📖 Roz sirf 10 naye words — kal wali TargetSSB vocabulary, aaj ki date ke poster ke saath, "
     "subah 7 baje @NDA_VijayAbhiyan par. 30 din me 300 words, seedha NDA exam focus. Join: " + CHANNEL),
    ("Wed — Editorial focus",
     "📰 Daily Editorial (10 AM) + uske 40 Editorial Vocabulary words — newspaper English ko "
     "NDA-ready banao. Roz subah 10 baje, bina miss kiye. Join: " + CHANNEL + "\nJai Hind 🫡"),
    ("Thu — Current Affairs focus",
     "📰 Roz 5 defence + NDA current affairs, har news ke saath source link (padho, verify karo). "
     "Subah 8 baje @NDA_VijayAbhiyan. Join: " + CHANNEL),
    ("Fri — Leaderboard focus",
     "🏆 Kal ke test ke winners + combined leaderboard roz shaam 8 baje! Apna naam bhi list me "
     "dekhna hai? Aaj 8:45 PM test do 👉 " + CHANNEL + "\nJai Hind 🫡"),
    ("Sat — PDF focus",
     "📄 Pichhle din ke dono tests ki PDF (questions + answer key + English explanations) roz "
     "subah 11 baje channel par — offline revision ke liye perfect. Join: " + CHANNEL),
    ("Sun — Motivation + invitation",
     "🇮🇳 NDA sirf padhai ka naam nahi, discipline ka naam hai.\n"
     "Roz ka chhota system: subah vocab + news + editorial, shaam mock test.\n"
     "Aaj se shuru karo 👉 " + CHANNEL + "\nJai Hind 🫡"),
]


def a4_html():
    def img_data(p: pathlib.Path):
        if not p.exists():
            return ""
        import base64
        mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
        return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

    logo = img_data(CHANNEL_LOGO)
    poster = img_data(POSTER)
    shot = img_data(SCRIPT_DIR / "app_hub_screenshot.jpg")

    def doc(title, body):
        return f"""<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>
@page {{ size: A4; margin: 0; }}
body {{ margin:0; font-family: -apple-system, Arial, sans-serif; color:#1c2b4a; }}
.page {{ width:210mm; height:296mm; padding:14mm 12mm 10mm; box-sizing:border-box; position:relative; overflow:hidden; }}
.hdr {{ display:flex; align-items:center; gap:4mm; border-bottom:3px solid #f5a623; padding-bottom:4mm; }}
.hdr img {{ width:16mm; height:16mm; border-radius:50%; object-fit:cover; }}
.hdr .t1 {{ font-size:19pt; font-weight:800; color:#16305e; }}
.hdr .t2 {{ font-size:9.5pt; color:#5b6b86; }}
.hero {{ text-align:center; margin-top:8mm; }}
.hero .big {{ font-size:27pt; font-weight:800; color:#16305e; line-height:1.15; }}
.hero .sub {{ font-size:12pt; color:#e07b00; font-weight:700; margin-top:2mm; }}
.feat {{ margin-top:8mm; display:grid; grid-template-columns:1fr 1fr; gap:4mm; }}
.card {{ border:1.6px solid #d7e0ef; border-radius:4mm; padding:4mm 5mm; }}
.card .h {{ font-size:12pt; font-weight:800; color:#16305e; }}
.card .d {{ font-size:10pt; color:#42516d; margin-top:1.2mm; line-height:1.4; }}
.poster {{ margin-top:7mm; text-align:center; }}
.poster img {{ width:150mm; border-radius:4mm; }}
.join {{ margin-top:7mm; text-align:center; background:#16305e; border-radius:4mm; padding:5mm; }}
.join .j1 {{ color:#fff; font-size:14pt; font-weight:800; }}
.join .j2 {{ margin-top:2mm; font-size:11pt; }}
.join a {{ color:#ffd166; font-weight:800; text-decoration:none; }}
.foot {{ margin-top:6mm; text-align:center; font-size:9.5pt; color:#5b6b86; }}
pre {{ white-space:pre-wrap; font-family:inherit; font-size:11pt; line-height:1.5; margin:0; }}
h2 {{ color:#16305e; font-size:16pt; margin-top:7mm; }}
.small {{ color:#5b6b86; font-size:9.5pt; }}
.appcard {{ background:#ffffff; border-radius:5mm; padding:5mm 6mm; margin-top:4mm; }}
.appcard .an {{ font-size:15pt; font-weight:800; color:#16305e; }}
.appcard .af {{ font-size:10.5pt; color:#42516d; margin-top:1mm; line-height:1.4; }}
.appcard a {{ display:inline-block; margin-top:2.5mm; font-size:9.5pt; font-weight:700; color:#0e7c86; text-decoration:underline; word-break:break-all; }}
.apps-note {{ background:#f5a623; color:#16305e; font-weight:800; font-size:11pt; border-radius:3mm; padding:3.5mm 5mm; margin-top:5mm; text-align:center; }}
.shotimg {{ width:150mm; display:block; margin:5mm auto 0; border-radius:3mm; }}
</style></head><body>{body}</body></html>"""

    logo_img = f'<img src="{logo}" alt="NDA Vijay ABHIYAN logo">' if logo else ""
    poster_img = f'<div class="poster"><img src="{poster}" alt="Exam Orientation Series poster"></div>' if poster else ""

    page1 = f"""
<div class="page">
  <div class="hdr">{logo_img}<div><div class="t1">NDA Vijay ABHIYAN</div>
  <div class="t2">Daily free system for NDA aspirants — sab kuch ek hi jagah</div></div></div>
  <div class="hero"><div class="big">Roz padho. Roz test do.<br>Roz rank badhao.</div>
  <div class="sub">Vocabulary • Current Affairs • Editorial • Mock Tests • Leaderboard</div></div>
  <div class="feat">
    <div class="card"><div class="h">📚 7:00 AM — Daily Vocabulary</div><div class="d">10 important words ka A4 poster, NDA focus. Kal wale words, aaj ki date ke saath.</div></div>
    <div class="card"><div class="h">📰 8:00 AM — Current Affairs</div><div class="d">Roz 5 defence/NDA news, har news ke saath original source link.</div></div>
    <div class="card"><div class="h">📖 10:00 AM — Daily Editorial</div><div class="d">Editorial PDF + uske 40 Editorial Vocabulary words PDF.</div></div>
    <div class="card"><div class="h">📝 8:45 PM — Exam Orientation Series</div><div class="d">English 60 Q (60 min) + Maths 20 Q (45 min) test — timer, marking, result, leaderboard.</div></div>
    <div class="card"><div class="h">📄 11:00 AM — Test PDFs</div><div class="d">Pichhle din ke dono tests ki PDF — questions, answer key, English explanations ke saath.</div></div>
    <div class="card"><div class="h">🏆 8:00 PM — Winners + Leaderboard</div><div class="d">English/Maths winner cards aur sab students ka combined leaderboard.</div></div>
  </div>
  {poster_img}
  <div class="join"><div class="j1">Abhi join karo — bilkul free</div>
  <div class="j2"><a href="{CHANNEL}">t.me/NDA_VijayAbhiyan</a> &nbsp;|&nbsp; Discussion: <a href="{DISCUSSION}">t.me/NDA_VijayAbhiyandiscussion</a></div></div>
  <div class="foot">Jai Hind 🫡 &nbsp;•&nbsp; NDA Vijay ABHIYAN — har din, har aspirant ke saath.</div>
</div>"""

    page2_body = f"""
<div class="page">
  <h2 style="margin-top:0">Ready-to-post short messages (copy-paste)</h2>
  <h2>1) Group me (jahan link allowed ho)</h2><pre>{html.escape(SHORT_GROUP)}</pre>
  <h2>2) Restricted group — pehle admin ko PM</h2><pre>{html.escape(SHORT_ADMIN_PM)}</pre>
  <h2>3) Naye student ko DM (permission ho tab hi)</h2><pre>{html.escape(SHORT_STUDENT_DM)}</pre>
  <p class="small">Rule: jahan link allowed nahi, wahan pehle admin se likhit permission lo.
  Bina permission ke mass-DM mat karo — Telegram account ban kar deta hai.</p>
</div>"""

    _cards = []
    for _n, _e, _f, _u in APPS:
        _cards.append(
            '<div class="appcard"><div class="an">' + _e + " " + html.escape(_n) + "</div>"
            + '<div class="af">' + html.escape(_f) + "</div>"
            + '<a href="' + _u + '">👉 CLICK KARKE KHOLO: ' + _u + "</a></div>"
        )
    _app_cards = "".join(_cards)
    apps_page = f"""
<div class="page" style="background:#0c2a47">
  <div class="hdr" style="border-bottom-color:#f5a623">{logo_img}<div><div class="t1" style="color:#f5a623">NDA VIJAY ABHIYAN</div>
  <div class="t2" style="color:#cfe0f5">YOUR NDA PREPARATION, CONNECTED</div></div></div>
  <div class="hero" style="text-align:left"><div class="big" style="color:#ffffff">Continue your preparation.</div>
  <div class="sub" style="color:#ffd166; text-align:left">Explore our subject-wise study studios for notes, question practice and performance analysis.</div></div>
  <div class="apps-note">👇 Har card me app ki link hai — link par CLICK karo, app khul jayegi. Saari apps bilkul FREE hain!</div>
  {_app_cards}
  <div class="foot" style="color:#cfe0f5">🔥 Aur apps bhi jaldi aa rahe hain — channel par update milega: <a href="{CHANNEL}" style="color:#ffd166">t.me/NDA_VijayAbhiyan</a></div>
</div>"""
    shot_page = f"""
<div class="page">
  <h2 style="margin-top:0">Asli app page (screenshot) 📱</h2>
  <p class="small">👆 Ye hamare apps ka asal page hai. Is page ki har app ki <b>clickable link pichhle page</b> par di gayi hai — wahan se kisi bhi app par click karke kholo. English app bhi wahi milegi (is purane screenshot me English baad me add hui hai).</p>
  {f'<img class="shotimg" src="{shot}" alt="NDA Vijay Abhiyan apps screenshot">' if shot else '<p class="small">(screenshot image file nahi mili)</p>'}
</div>"""
    pages = [page1, apps_page, shot_page]
    for title, body in WEEKLY_POSTS:
        pages.append(f"""
<div class="page">
  <div class="hdr">{logo_img}<div><div class="t1">NDA Vijay ABHIYAN</div>
  <div class="t2">Weekly promotion posts — roz ek naya angle</div></div></div>
  <h2>{html.escape(title)}</h2><pre>{html.escape(body)}</pre>
  <div class="join"><div class="j2">Join: <a href="{CHANNEL}">t.me/NDA_VijayAbhiyan</a></div></div>
</div>""")
    pages.append(page2_body)
    return doc("NDA Vijay ABHIYAN — Promotion", "".join(pages))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = pathlib.Path("promotion_out")
    if "--out" in argv:
        out = pathlib.Path(argv[argv.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "short_group.txt").write_text(SHORT_GROUP, encoding="utf-8")
    (out / "short_admin_pm.txt").write_text(SHORT_ADMIN_PM, encoding="utf-8")
    (out / "short_student_dm.txt").write_text(SHORT_STUDENT_DM, encoding="utf-8")
    weekly = "\n\n".join(f"--- {t} ---\n{b}" for t, b in WEEKLY_POSTS)
    (out / "weekly_posts.txt").write_text(weekly, encoding="utf-8")
    html_text = a4_html()
    (out / "promotion_a4.html").write_text(html_text, encoding="utf-8")
    # PDF via Playwright (project env me installed; GitHub runner par bhi)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.set_content(html_text, wait_until="networkidle")
            page.pdf(path=str(out / "promotion_a4.pdf"), format="A4", print_background=True)
            browser.close()
        print(f"OK promotion_a4.pdf bana diya {out}/ me")
        # Promotion me sirf PEHLE 3 pages jayenge (features + apps + screenshot)
        try:
            import pymupdf
            _src = pymupdf.open(str(out / "promotion_a4.pdf"))
            _o = pymupdf.open()
            for _i in range(min(3, len(_src))):
                _o.insert_pdf(_src, from_page=_i, to_page=_i)
            _o.save(str(out / "promotion_3page.pdf"))
            print("OK promotion_3page.pdf (promotion ke liye sirf yehi 3 pages bhejna)")
        except Exception as _e:
            print(f"WARN 3-page PDF nahi bani ({type(_e).__name__})")
    except Exception as e:
        print(f"WARN PDF nahi bani ({type(e).__name__}: {e}); promotion_a4.html ready hai, browser se Print>PDF kar lena.")
    print(f"Texts ready: {out}/short_group.txt, short_admin_pm.txt, short_student_dm.txt, weekly_posts.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
