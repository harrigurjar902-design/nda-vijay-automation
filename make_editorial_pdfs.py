#!/usr/bin/env python3
"""
NDA Vijay Abhiyan - Daily Editorial System (11:00 AM slot)
1) Editorial PDF  - design exactly like reference (logo top-centre, title, gold rule,
   watermark, bold vocab words with English+Hindi gloss inline, footer page x/y)
2) Editorial Vocabulary PDF - design exactly like reference (dark-green header,
   WORD BANK 40 ENTRIES, 10 word cards per page: number, word, MEANING, Hindi)

Original editorial written on today's topic using the 40 words from the
Editorial Vocabulary reference dated 2026-12-28. No copied text.
"""
import os, re
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
import fitz  # PyMuPDF for page counting (two-pass footer)

BASE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(BASE, "logo_NDA_VijayAbhiyan.jpg")
HINDI_FONT = os.path.join(BASE, "fonts/NotoSansDevanagari-Regular.ttf")
pdfmetrics.registerFont(TTFont('Hindi', HINDI_FONT))

DATE_STR = "28 December 2026"
DATE_ISO = "2026-12-28"
EDITORIAL_TITLE = "Strategic Autonomy in a Fractured World Order"
OUT_EDITORIAL = os.path.join(BASE, "Editorial_2026-12-28_Strategic_Autonomy_NDA_VijayAbhiyan.pdf")
OUT_VOCAB = os.path.join(BASE, "Editorial_Vocabulary_2026-12-28_Strategic_Autonomy_NDA_VijayAbhiyan.pdf")

# (word, english meaning, hindi meaning) - 40 words from today's reference vocabulary PDF
VOCAB = [
    ("sangfroid","composure or coolness, sometimes excessive, as shown in danger or under trying circumstances","संकट में आत्म-संयम / धीरज"),
    ("enigma","a puzzle; something hard to understand","पहेली"),
    ("fragile","easily broken or damaged","नाज़ुक"),
    ("the ship has sailed","the opportunity has now passed","मौका हाथ से निकल गया"),
    ("arrogant","proud and rude","घमंडी"),
    ("put the screws on","to put strong pressure on someone","किसी पर दबाव डालना"),
    ("kowtow","act in an excessively subservient manner","जी-हुज़ूरी करना / घुटने टेकना"),
    ("acquiesce","to accept without protest","अनिच्छा से मानना"),
    ("vociferous","loud and forceful","मुखर"),
    ("pragmatic","practical and sensible","व्यावहारिक"),
    ("rhetoric","the art of effective or persuasive speaking","वाग्मिता"),
    ("as thick as thieves","very close, intimate friends","घनिष्ठ मित्र"),
    ("arsenal","a store or repository of weapons and ammunition","शस्त्रागार"),
    ("deference","polite respect and submission","आदर"),
    ("animosity","strong dislike or hatred","शत्रुता"),
    ("antagonist","an opponent or adversary","प्रतिद्वंद्वी / विरोधी"),
    ("jingoism","extreme, belligerent nationalism","उग्र राष्ट्रवाद"),
    ("xenophobia","fear or hatred of foreigners or strangers","विदेशी-द्वेष"),
    ("look to your laurels","to work hard to keep your position","अपनी प्रतिष्ठा बनाए रखने का प्रयास"),
    ("interlocutor","one who takes part in a dialogue or conversation","वार्ताकार / संवादी"),
    ("fish in troubled waters","to take advantage of a disturbed situation","अशांति से लाभ उठाना"),
    ("bad blood","hostility or resentment between people","आपसी दुश्मनी / वैमनस्य"),
    ("sit on the fence","to avoid taking sides; to stay neutral","तटस्थ / निष्पक्ष रहना"),
    ("fight fire with fire","to counter with the opponent's own tactics","जैसे को तैसा जवाब देना"),
    ("truculent","aggressive and defiant","झगड़ालू"),
    ("sagacious","wise, showing good judgement","दूरदर्शी"),
    ("intransigent","refusing to compromise","अडिग"),
    ("obsequious","too eager to please","चापलूस"),
    ("hostile","unfriendly; opposed","विरोधी"),
    ("in the same boat","to be in the same difficult situation","एक ही मुसीबत में होना"),
    ("realpolitik","a system of politics based on practical rather than moral or ideological considerations","यथार्थवादी राजनीति"),
    ("entente","a friendly understanding or informal alliance between states or factions","देशों के बीच मैत्रीपूर्ण समझौता"),
    ("like chalk and cheese","completely different from each other","एकदम भिन्न"),
    ("change your tune","change one's opinion or behaviour","रुख / राग बदल लेना"),
    ("impregnable","too strong to be captured or broken into","अभेद्य"),
    ("inevitable","certain to happen","अनिवार्य"),
    ("a clarion call","a strong, clear appeal to action","जोरदार आह्वान"),
    ("casus belli","an act or situation provoking or justifying war","युद्ध का कारण"),
    ("armistice","an agreed suspension of hostilities; a truce","युद्धविराम"),
    ("maverick","an unorthodox, independent-minded person","स्वतंत्रचेता / परंपरा-विरोधी"),
]
VMAP = {w:(e,h) for w,e,h in VOCAB}

# ---------------- Original editorial text (each {word} used exactly once) ----------------
PARAS = [
"When a crisis breaks on the other side of the world, the first casualty is often calm discussion. Supply routes are threatened, energy prices jump, television debates grow louder, and every capital is urged to choose a camp before it has even understood the issue. It is precisely in such a moment that a state needs {sangfroid} — the ability to think clearly while others rush to react. The central question of our time is an {enigma} for every foreign ministry: if the old order is weakening, what should replace it? The post-war system of institutions, alliances and rules, built after 1945, now looks {fragile}. The United Nations Security Council is frequently paralysed by vetoes, trade is increasingly used as a weapon, and the sea lanes on which the world economy depends can be disrupted in a single week. A country that mistakes noise for strategy will soon discover that noise is not power.",
"For a generation after the Cold War, many governments assumed that history had settled into one mould, led by one dominant power and guided by one set of rules written in its favour. That comfortable moment belongs to the past; as the saying goes, {the ship has sailed}. Great powers, grown {arrogant} after victory, began to treat smaller countries as pieces on a board rather than as sovereign peoples with their own interests. Access to markets, finance, technology and even medicines became tools of pressure. A state that disagrees with a powerful patron may suddenly find licences delayed, supplies questioned and investments reviewed, as stronger capitals learn to {put the screws on} weaker ones. The lesson is not that power has disappeared from politics. The lesson is that power, used without restraint, creates resistance.",
"Facing such pressure, governments are tempted by simple choices. The weakest may simply {kowtow} to the strongest power in the room, trading dignity for short-term protection. Others may {acquiesce} to terms they know are unfair because refusal appears too costly. At home, meanwhile, criticism becomes {vociferous} from every side: one camp demands total alignment with a friendly power, another demands complete separation from the world, and a third turns every setback into proof of betrayal. None of these slogans is a strategy. What India needs — and what its best diplomats have practised for decades — is a {pragmatic} doctrine: engage every major power, depend fully on none, and judge every relationship by the national interest.",
"Strategic autonomy is often misunderstood because political {rhetoric} prefers drama to definition. It does not mean neutrality in the face of aggression, and it certainly does not mean isolation from the world. Partners in international politics are loyal to their interests, not to our sentiments; yesterday's rivals can become {as thick as thieves} overnight when a common opponent appears, and yesterday's closest friend can rediscover its own priorities just as quickly. Nor can freedom be purchased simply by collecting weapons. A modern {arsenal} is necessary for deterrence, but missiles and aircraft do not by themselves create independence of judgement. True autonomy means showing automatic {deference} to no camp — neither fearful submission to a patron nor theatrical defiance for domestic applause.",
"History also warns against letting old emotions decide new policy. A state that allows inherited {animosity} towards a historic {antagonist} to dictate every response will find its choices made by its adversary, not by itself. At home, the dangers are equally real. {jingoism} converts every border incident into a test of patriotism and leaves no room for measured response, while {xenophobia} treats foreign students, investors and ideas as threats merely because they are foreign. A confident nation can criticise another country's policy without hating its people, and can defend its sovereignty without shouting at every negotiation table.",
"In daily diplomacy, the practical advice is simple: {look to your laurels}. Middle powers that wish to be heard must keep their own house in order — growing their economy, modernising their forces and speaking with one voice. Because India has done much of this work, it is today sought as an {interlocutor} by capitals that disagree with each other but each hope to be understood in New Delhi. That role carries a risk, because in every regional crisis there are actors waiting to {fish in troubled waters}: arms sellers who profit from fear, proxies who profit from chaos, and middlemen who profit from distrust. Unresolved disputes and the {bad blood} they create give such actors their opportunity. Critics nevertheless accuse India of wanting to {sit on the fence}. The charge misses the point. Sitting on the fence means avoiding every choice; strategic autonomy means making a choice on each issue after judging its merits, even if that choice differs from the last one.",
"Others, impatient with patience itself, urge New Delhi to {fight fire with fire} — to answer every provocation in identical coin and to treat restraint as weakness. Military officers understand better than television panels why that instinct is dangerous. A {truculent} posture may win applause for an evening, but it narrows the space for negotiation the next morning. The lasting answer must be {sagacious}: firm on sovereignty, flexible on tactics, and careful to distinguish the negotiable from the non-negotiable. Wisdom is not being {intransigent} on every question, for principles defended without judgement become prisoners of their own rigidity. Equally, autonomy is not an invitation to be {obsequious} towards any capital, pleading for favour while calling it partnership. The environment in which India operates is often {hostile} to illusions, and that is precisely why illusions must be abandoned early.",
"India's experience is not unique. Most developing countries today are {in the same boat}: dependent on imported energy, exposed to food and medicine supply chains they do not control, and exposed to technologies whose rules are written elsewhere. Their answer, like India's, cannot be withdrawal. It must be a blend of values and {realpolitik} — defending a rules-based order because India benefits from it, while quietly building the domestic capacity to survive when rules are broken by others. Practical cooperation should be pursued issue by issue, through a workable {entente} with willing partners on energy, defence production, space, health or digital technology, without converting every arrangement into a permanent alliance.",
"Here the difference from the past must be understood clearly. Strategic autonomy and old-fashioned non-alignment are {like chalk and cheese}. Non-alignment was largely a posture of avoidance during the Cold War; strategic autonomy is an active method of engagement in a multipolar world. It requires constant assessment, because partners will {change your tune} when their own politics changes — the advice to every foreign ministry is to change your tune before circumstances change it for you. No arsenal, however modern, can make a country {impregnable} in an age of missiles, cyber operations, drones and economic pressure. Security today is not a wall but a web: armed forces, resilient supply chains, energy reserves, trusted technologies and clear communication, woven together. Change of this kind is {inevitable}; only the quality of preparation is optional.",
"That preparation begins with a {a clarion call} that India has made for years: reformed multilateral institutions that represent the world as it is, not as it was in 1945. A fractured order needs functioning forums more, not less, because without them disputes are settled by raw power. Firmness must also be joined to restraint. A wise state avoids careless threats that offer an adversary a {casus belli}, a manufactured justification for escalation, and it understands that even after an {armistice} is signed, peace must still be built — in trade, in energy, in trust. Those who prefer predictable clients sometimes dismiss India's independent mind as that of a {maverick}. The label says more about them than about India. Independence of judgement, backed by capability and exercised with restraint, is not stubbornness; it is the foundation of sovereignty.",
"For the future officer, the lesson of this editorial is larger than any single crisis. Strategic autonomy is not a slogan to be memorised for an examination; it is a habit of thought. It asks the student to separate rhetoric from reality, interest from sentiment, and capability from bravado. It asks India to be strong enough that no power can dictate its choices, wise enough that it does not need to dictate the choices of others, and calm enough to act precisely when provoked. In a fractured world, that balance — courage with conscience, power with proportion, and patience with preparedness — is the true measure of statecraft."
]

# ---- CLI override: --json editorial_data.json (from extract_editorial.py + filled glosses) ----
import argparse as _argparse, json as _json
_apx = _argparse.ArgumentParser()
_apx.add_argument("--json", default="")
_ax = _apx.parse_args()
if _ax.json:
    _d = _json.load(open(_ax.json, encoding="utf-8"))
    DATE_STR = _d.get("date_str", DATE_STR)
    DATE_ISO = _d.get("date_iso", DATE_ISO)
    EDITORIAL_TITLE = _d.get("title", EDITORIAL_TITLE)
    if _d.get("out_editorial"): OUT_EDITORIAL = _d["out_editorial"]
    if _d.get("out_vocab"): OUT_VOCAB = _d["out_vocab"]
    VOCAB = [(v["word"], v["english"], v["hindi"]) for v in _d["vocab"]]
    VMAP = {w: (e, h) for w, e, h in VOCAB}
    PARAS = _d["paras"]
    print(f"Loaded JSON editorial: {EDITORIAL_TITLE} | {len(VOCAB)} vocab | {len(PARAS)} paras")

_hindi_store = []
def _stash_hindi(s):
    _hindi_store.append(s)
    return f"\x01H{len(_hindi_store)-1}\x01"
def _stash_stray(p):
    # Bachi hui (bina wrap) Devanagari ko bhi placeholder me daalo - warna Times font me black-box banega
    return re.sub(r"[\u0900-\u097F][\u0900-\u097F \-/]*[\u0900-\u097F]", lambda m: _stash_hindi(m.group(0)), p)
def _restore_hindi(t):
    return re.sub(r"\x01H(\d+)\x01", lambda m: f'<font face="Hindi" size="9.5">{_hindi_store[int(m.group(1))]}</font>', t)

def gloss(word):
    e,h = VMAP[word]
    h_min = h.replace("&","and")
    e_min = e.replace("&","and")
    return f'<b>{word}</b> (<font size="9">{e_min}; </font>' + _stash_hindi(h_min) + ')'

joined = " ".join(PARAS)
for w,_,_ in VOCAB:
    c = joined.count("{"+w+"}")
    assert c==1, f"word '{{{w}}}' count={c}"
for p in PARAS:
    for w,(e,h) in VMAP.items():
        pass
PARAS_HTML = []
for p in PARAS:
    t = _stash_stray(p)
    for w in VMAP:
        t=t.replace("{"+w+"}", gloss(w))
    PARAS_HTML.append(t)
PARAS_HTML = [_restore_hindi(t) for t in PARAS_HTML]
total_words = sum(len(re.sub(r"<[^>]+>","",p).split()) for p in PARAS_HTML)
print(f"Editorial paragraphs: {len(PARAS_HTML)}, words incl glosses approx: {total_words}")

NAVY = HexColor("#0b2f5e")
GOLD = HexColor("#b45309")
GOLD2 = HexColor("#c08a1e")
GREY = HexColor("#374151")

logo_img = None  # drawn in onPage via canvas.drawImage

def header_footer(canv, doc, total_pages):
    canv.saveState()
    W,H = LETTER
    # watermark
    canv.saveState()
    canv.translate(W/2, H/2)
    canv.rotate(32)
    canv.setFillColor(HexColor("#9ca3af"))
    try: canv.setFillAlpha(0.07)
    except Exception: pass
    canv.setFont("Helvetica-Bold", 42)
    canv.drawCentredString(0,0,"NDA VIJAY ABHIYAN")
    canv.restoreState()
    # header: logo centre
    if os.path.exists(LOGO):
        canv.drawImage(LOGO, W/2-21, H-72, width=42, height=42, preserveAspectRatio=True, mask='auto')
    canv.setFillColor(NAVY); canv.setFont("Helvetica-Bold", 8.5)
    canv.drawCentredString(W/2, H-88, "N D A   V I J A Y   A B H I Y A N   ·   D A I L Y   E D I T O R I A L")
    canv.setFont("Times-Bold", 19); canv.setFillColor(HexColor("#12263a"))
    canv.drawCentredString(W/2, H-112, EDITORIAL_TITLE)
    canv.setStrokeColor(GOLD); canv.setLineWidth(1.4)
    canv.line(58, H-126, W-58, H-126)
    # footer
    canv.setFont("Helvetica", 8); canv.setFillColor(HexColor("#2563eb"))
    canv.drawCentredString(W/2, 30, f"https://t.me/NDA_VijayAbhiyan  ·  {doc.page} / {total_pages}")
    canv.restoreState()

def build_editorial(total_pages, outfile):
    doc = SimpleDocTemplate(outfile, pagesize=LETTER, leftMargin=58, rightMargin=58, topMargin=138, bottomMargin=46,
                            title=EDITORIAL_TITLE+" — NDA Vijay Abhiyan", author="NDA Vijay Abhiyan")
    st = ParagraphStyle("body", fontName="Times-Roman", fontSize=10.5, leading=14.2, alignment=TA_JUSTIFY,
                        spaceAfter=6, textColor=HexColor("#111827"))
    story=[]
    for p in PARAS_HTML:
        story.append(Paragraph(p, st))
    doc.build(story, onFirstPage=lambda c,d: header_footer(c,d,total_pages), onLaterPages=lambda c,d: header_footer(c,d,total_pages))

# two-pass for total pages in footer
tmp = OUT_EDITORIAL.replace(".pdf","_tmp.pdf")
build_editorial(1, tmp)
n = len(fitz.open(tmp))
build_editorial(n, OUT_EDITORIAL)
print(f"Editorial PDF pages={n} -> {OUT_EDITORIAL} (tmp {n} expected)")

# ---------------- Editorial Vocabulary PDF (manual canvas, reference design) ----------------
DARKGREEN = HexColor("#0f4c3f")
TITLEGREEN = HexColor("#114b3f")
CARD_BG = HexColor("#f2f7f3")
CARD_BD = HexColor("#cfdfd3")
GOLD_TXT = HexColor("#b45309")

def wrap_width(canv_obj, text, font, size, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t=(cur+" "+w).strip()
        if canv_obj.stringWidth(t, font, size) <= maxw: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines

def build_vocab():
    Wd,Ht = LETTER
    c = pdfcanvas.Canvas(OUT_VOCAB, pagesize=LETTER)
    c.setTitle("Editorial Vocabulary — Strategic Autonomy in a Fractured World Order — NDA Vijay Abhiyan")
    c.setAuthor("NDA Vijay Abhiyan")
    margin=42
    pages = [VOCAB[i:i+10] for i in range(0, len(VOCAB), 10)]
    for pno, chunk in enumerate(pages, start=1):
        # top green strip
        c.setFillColor(HexColor("#064e3b")); c.rect(0,Ht-16,Wd,16,stroke=0,fill=1)
        # header row
        if os.path.exists(LOGO):
            c.drawImage(LOGO, margin, Ht-58, width=34, height=34, preserveAspectRatio=True, mask='auto')
        c.setFillColor(TITLEGREEN); c.setFont("Helvetica-Bold",11)
        c.drawString(margin+44, Ht-44, "NDA VIJAY ABHIYAN")
        c.setFont("Helvetica-Bold",7.5); c.setFillColor(HexColor("#6b7280"))
        c.drawString(margin+44, Ht-56, "ENGLISH STUDY STUDIO")
        c.setFillColor(TITLEGREEN); c.setFont("Helvetica-Bold",9.5)
        c.drawRightString(Wd-margin, Ht-44, "EDITORIAL VOCABULARY")
        c.setFont("Helvetica",8.5); c.setFillColor(HexColor("#6b7280"))
        c.drawRightString(Wd-margin, Ht-56, DATE_ISO)
        c.setStrokeColor(HexColor("#9ca3af")); c.setLineWidth(0.7)
        c.line(margin, Ht-68, Wd-margin, Ht-68)
        # headings
        y = Ht-84
        c.setFillColor(GOLD_TXT); c.setFont("Helvetica-Bold",8.5)
        c.drawString(margin, y, "W O R D   B A N K   ·   4 0   E N T R I E S"); y-=28
        c.setFillColor(TITLEGREEN); c.setFont("Helvetica-Bold",25)
        c.drawString(margin, y, "Editorial Vocabulary"); y-=18
        c.setFont("Helvetica-Oblique",11); c.setFillColor(HexColor("#6b7280"))
        c.drawString(margin, y, EDITORIAL_TITLE); y-=14
        # gold + grey rule
        c.setStrokeColor(GOLD_TXT); c.setLineWidth(3); c.line(margin, y, margin+150, y)
        c.setStrokeColor(HexColor("#d1d5db")); c.setLineWidth(1.2); c.line(margin+152, y, Wd-margin, y)
        y-=12
        # cards
        card_w = Wd-2*margin
        start_idx = (pno-1)*10
        for j,(word,eng,hindi) in enumerate(chunk):
            num = start_idx+j+1
            def_lines = wrap_width(c, eng, "Helvetica", 9.2, card_w-52-72)
            card_h = 51 + (len(def_lines)-1)*11
            top = y
            bot = y-card_h
            c.setFillColor(CARD_BG); c.setStrokeColor(CARD_BD); c.setLineWidth(0.8)
            c.roundRect(margin, bot, card_w, card_h, 7, stroke=1, fill=1)
            # number box
            c.setFillColor(DARKGREEN)
            c.roundRect(margin+10, top-36, 27, 27, 6, stroke=0, fill=1)
            c.setFillColor(white); c.setFont("Helvetica-Bold",11)
            c.drawCentredString(margin+23.5, top-27, f"{num:02d}")
            # word
            c.setFillColor(TITLEGREEN); c.setFont("Helvetica-Bold",12.5)
            c.drawString(margin+52, top-18, word)
            # meaning
            my = top-33
            c.setFont("Helvetica-Bold",6.8); c.setFillColor(HexColor("#6b7280"))
            c.drawString(margin+52, my, "MEANING")
            lab_w = c.stringWidth("MEANING","Helvetica-Bold",6.8)
            c.setFont("Helvetica",9.2); c.setFillColor(HexColor("#1f2937"))
            for k,ln in enumerate(def_lines):
                c.drawString(margin+52+lab_w+7, my-k*11, ln)
            my2 = my - (len(def_lines)-1)*11 - 12
            c.setFont("Hindi",9.5); c.setFillColor(HexColor("#4b5563"))
            c.drawString(margin+52, my2, hindi)
            y = bot - 4
        # footer note + page
        c.setFont("Helvetica",7.5); c.setFillColor(HexColor("#6b7280"))
        c.drawString(margin, 34, "Vocabulary definitions from the supplied editorial; learning layout by NDA Vijay Abhiyan.")
        c.drawRightString(Wd-margin, 34, f"{pno} / {len(pages)}")
        c.showPage()
    c.save()
    print(f"Vocab PDF -> {OUT_VOCAB}")

build_vocab()
