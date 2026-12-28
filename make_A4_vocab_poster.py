#!/usr/bin/env python3
"""NDA Vijay Abhiyan - A4 Vocabulary Poster (2480x3508 = A4 @300dpi)
Design: 2 columns x 5 rows, logo branding, ONLY NDA (no other exam names).
"""
import os, argparse, csv as _csv
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(BASE, "logo_NDA_VijayAbhiyan.jpg")
OUT_PNG = os.path.join(BASE, "vocab_A4_2026-12-28.png")
OUT_PDF = os.path.join(BASE, "vocab_A4_2026-12-28.pdf")

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FI = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
FBI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
FD = os.path.join(BASE, "fonts/NotoSansDevanagari-Regular.ttf")
FE = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def f(p,s): return ImageFont.truetype(p,s)

WORDS = [
    # word, pos, hindi, english_short, synonyms, antonyms, example, emoji
    ("Meager","ADJECTIVE","अल्प","insufficient","scanty, sparse","abundant","The workers received meager wages.","🪙"),
    ("Notorious","ADJECTIVE","कुख्यात","known for bad acts","infamous, disreputable","reputable","The area is notorious for crime.","😈"),
    ("Omit","VERB","छोड़ देना","exclude","neglect, skip","include","He omitted important details.","🚫"),
    ("Placid","ADJECTIVE","शांत","calm","serene, peaceful","agitated","The lake looked placid at dawn.","🌊"),
    ("Repercussion","NOUN","प्रतिक्रिया/परिणाम","consequence","outcome, aftermath","cause","The decision had serious repercussions.","🎲"),
    ("Scrutinize","VERB","गहन जांच करना","examine closely","inspect, analyze","ignore","The documents were carefully scrutinized.","🔍"),
    ("Tenacious","ADJECTIVE","दृढ़","persistent","determined, resolute","weak-willed","She is a tenacious competitor.","🏔️"),
    ("Undermine","VERB","कमज़ोर करना","weaken","sabotage, impair","strengthen","Corruption can undermine democracy.","🛡️"),
    ("Validate","VERB","मान्य करना","confirm","verify, authenticate","invalidate","The results were validated by experts.","📋"),
    ("Widespread","ADJECTIVE","व्यापक","prevalent","extensive, common","limited","There is widespread support for reform.","🌍"),
]

# ---- CLI override: --csv (TargetSSB fetcher output) --poster-date --out-prefix ----
_ap = argparse.ArgumentParser()
_ap.add_argument("--csv", default="")
_ap.add_argument("--poster-date", default="28th December 2026")
_ap.add_argument("--out-prefix", default="")
_args = _ap.parse_args()
POSTER_DATE = _args.poster_date
_EMOJI_MAP = {
    "acclaim":"👏","adversity":"🌪️","breach":"⚖️","conspicuousness":"🔎","dispel":"💨",
    "eloquent":"🎤","impartial":"⚖️","lament":"😢","prudent":"🦉","vigilant":"🛡️",
    "apathetic":"😑","coherent":"🧩","disparage":"👎","enduring":"♾️","frivolous":"🎈",
    "inadvertent":"😬","juxtapose":"↔️","pervasive":"🌐","rectify":"🔧","turmoil":"🌪️",
}
if _args.csv:
    _rows = list(_csv.DictReader(open(_args.csv, encoding="utf-8")))
    WORDS = [(
        r["word"].strip(), (r.get("pos") or "").strip().upper(), r["hindi"].strip(),
        r["english"].strip(), r["synonyms"].strip(), r["antonyms"].strip(),
        r["example"].strip(), _EMOJI_MAP.get(r["word"].strip().lower(), "")
    ) for r in _rows]
    print(f"Loaded {len(WORDS)} words from {_args.csv}; poster date = {POSTER_DATE}")
if _args.out_prefix:
    OUT_PNG = _args.out_prefix + ".png"
    OUT_PDF = _args.out_prefix + ".pdf"
    _od = os.path.dirname(os.path.abspath(OUT_PNG))
    os.makedirs(_od, exist_ok=True)

W,H = 2480,3508
M=56
img = Image.new("RGB",(W,H),(255,255,255))
d = ImageDraw.Draw(img)

# background gradient light blue -> white -> soft
for y in range(H):
    t=y/H
    if t<0.5:
        r=int(219+(255-219)*(t*2)); g=int(234+(255-234)*(t*2)); b=int(248+(255-248)*(t*2))
    else:
        r=int(255-(255-232)*((t-0.5)*2)); g=int(255-(255-238)*((t-0.5)*2)); b=int(255-(255-248)*((t-0.5)*2))
    d.line([(0,y),(W,y)],fill=(r,g,b))

def wrap(text, fnt, maxw):
    words,lines,cur=text.split(),[],""
    for w in words:
        tt=(cur+" "+w).strip()
        if d.textlength(tt,font=fnt)<=maxw: cur=tt
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines

# ---------------- HEADER ----------------
hx,hy,hw,hh = M,48,W-2*M,430
d.rounded_rectangle([hx+10,hy+12,hx+hw+10,hy+hh+12],radius=36,fill=(180,195,215))
d.rounded_rectangle([hx,hy,hx+hw,hy+hh],radius=36,fill=(7,32,61),outline=(245,185,33),width=6)
# tricolour top strip inside header
d.rectangle([hx+36,hy+14,hx+hw-36,hy+24],fill=(255,153,51))
d.rectangle([hx+36,hy+24,hx+hw-36,hy+34],fill=(248,248,248))
d.rectangle([hx+36,hy+34,hx+hw-36,hy+44],fill=(19,136,8))

# Logo (rounded badge)
logo = Image.open(LOGO).convert("RGB").resize((348,348))
mask = Image.new("L",(348,348),0)
md = ImageDraw.Draw(mask); md.rounded_rectangle([0,0,348,348],radius=30,fill=255)
img.paste(logo,(hx+34,hy+52),mask)
d.rounded_rectangle([hx+34,hy+52,hx+34+348,hy+52+348],radius=30,outline=(245,185,33),width=5)

# Title area
tx0 = hx+34+348+40
tx1 = hx+hw-300   # leave room for chakra on right
title_y = hy+78
# NDA gold + VIJAY ABHIYAN white single line
d.text((tx0,title_y),"NDA",font=f(FB,118),fill=(245,185,33))
nda_w=d.textlength("NDA",font=f(FB,118))
d.text((tx0+nda_w+28,title_y+10),"VIJAY ABHIYAN",font=f(FB,104),fill=(255,255,255))

# Gold pill: VOCABULARY — date
pill_text=f"VOCABULARY  —  {POSTER_DATE}"
pf=f(FB,52); pw=d.textlength(pill_text,font=pf)+72
px=tx0; py=title_y+168
d.rounded_rectangle([px,py,px+pw,py+86],radius=43,fill=(251,191,36))
d.text((px+36,py+16),pill_text,font=pf,fill=(7,32,61))

d.text((tx0,py+112),"D R E A M    •    P R E P A R E    •    A C H I E V E",font=f(FB,38),fill=(203,213,225))

# Ashoka chakra (right decoration)
ccx,ccy,cr = hx+hw-170, hy+150, 92
d.ellipse([ccx-cr,ccy-cr,ccx+cr,ccy+cr],outline=(96,165,250),width=10)
import math
for i in range(24):
    a=math.radians(i*15)
    d.line([(ccx,ccy),(ccx+int((cr-12)*math.cos(a)),ccy+int((cr-12)*math.sin(a)))],fill=(96,165,250),width=5)
d.ellipse([ccx-16,ccy-16,ccx+16,ccy+16],fill=(96,165,250))
# small tricolour bars under chakra
for k,col in enumerate([(255,153,51),(248,248,248),(19,136,8)]):
    d.rounded_rectangle([ccx-70,ccy+cr+28+k*24,ccx+70,ccy+cr+44+k*24],radius=8,fill=col)

d.text((ccx,ccy+cr+120),"10 WORDS",font=f(FB,34),fill=(245,185,33),anchor="ma")

# ---------------- GRID ----------------
grid_top = hy+hh+28
footer_h=212
footer_y = H-M-footer_h
grid_bottom = footer_y-28
rows_n, cols_n = 5,2
gapx,gapy=28,24
card_w=(W-2*M-gapx)//cols_n
card_h=(grid_bottom-grid_top-(rows_n-1)*gapy)//rows_n

NAVY=(11,47,94); GOLD=(245,185,33); DARK=(10,31,56); GREEN=(5,122,85); RED=(185,28,28); BLUE=(29,78,216)

for idx,(word,pos,hindi,eng,syn,ant,ex,emoji) in enumerate(WORDS):
    col=idx%2; row=idx//2
    x=M+col*(card_w+gapx); y=grid_top+row*(card_h+gapy)
    # shadow + card
    d.rounded_rectangle([x+8,y+10,x+card_w+8,y+card_h+10],radius=30,fill=(191,205,226))
    d.rounded_rectangle([x,y,x+card_w,y+card_h],radius=30,fill=(255,255,255),outline=NAVY,width=4)
    d.rounded_rectangle([x+6,y+6,x+card_w-6,y+card_h-6],radius=26,outline=(251,191,36),width=2)

    # number circle
    ncx,ncy,nr=x+84,y+84,50
    d.ellipse([ncx-nr,ncy-nr,ncx+nr,ncy+nr],fill=NAVY,outline=GOLD,width=4)
    d.text((ncx,ncy),str(idx+1),font=f(FB,54),fill=(255,255,255),anchor="mm")

    # icon circle
    icx,icy,ir=x+card_w-148,y+132,96
    d.ellipse([icx-ir,icy-ir,icx+ir,icy+ir],fill=(219,234,254),outline=(147,197,253),width=4)
    d.text((icx-54,icy-58),emoji,font=f(FE,109),fill=(255,255,255),embedded_color=True)

    # word + POS pill
    wx=x+162; wy=y+36
    d.text((wx,wy),word,font=f(FB,64),fill=DARK)
    ww=d.textlength(word,font=f(FB,64))
    pill=pos; pf2=f(FB,32); pw2=d.textlength(pill,font=pf2)+40
    px2=wx+ww+24; py2=wy+10
    d.rounded_rectangle([px2,py2,px2+pw2,py2+54],radius=27,outline=BLUE,width=4,fill=(239,246,255))
    d.text((px2+20,py2+9),pill,font=pf2,fill=BLUE)

    # meaning: (hindi) – english  (wrap English: 1st line stops before icon, rest full width)
    mx=x+162; my=y+122
    hindi_txt="("+hindi+")"
    d.text((mx,my),hindi_txt,font=f(FD,44),fill=(30,41,59))
    hw2=d.textlength(hindi_txt,font=f(FD,44))
    eng_font=f(FB,40)
    first_max=max(150,(x+card_w-266)-(mx+hw2+58))
    full_max=card_w-162-36
    eng_lines=[]; _cur=""; _li=0
    for _w in eng.split():
        _trial=(_cur+" "+_w).strip()
        _lim=first_max if _li==0 else full_max
        if d.textlength(_trial,font=eng_font)<=_lim:
            _cur=_trial
        elif _cur:
            eng_lines.append(_cur); _li+=1; _cur=_w
        else:
            _cur=_w
    if _cur: eng_lines.append(_cur)
    if eng_lines:
        d.text((mx+hw2+14,my+4),"–  "+eng_lines[0],font=eng_font,fill=(30,41,59))
        for _j,_ln in enumerate(eng_lines[1:],start=1):
            d.text((mx,my+4+_j*54),_ln,font=eng_font,fill=(30,41,59))
    extra_lines=max(0,len(eng_lines)-1)

    # synonyms
    lx=x+44; cy=y+208+extra_lines*54
    fs=f(FB,38); fr=f(FR,38)
    d.text((lx,cy),"✓",font=fs,fill=GREEN)
    d.text((lx+48,cy),"Synonyms:",font=fs,fill=GREEN)
    sw=d.textlength("Synonyms:",font=fs)
    d.text((lx+48+sw+16,cy),syn,font=fr,fill=(30,41,59))

    # antonyms
    cy+=62
    d.text((lx,cy),"✗",font=fs,fill=RED)
    d.text((lx+48,cy),"Antonyms:",font=fs,fill=RED)
    aw=d.textlength("Antonyms:",font=fs)
    d.text((lx+48+aw+16,cy),ant,font=fr,fill=(30,41,59))

    # example
    cy+=66
    d.text((lx,cy),"▸",font=fs,fill=BLUE)
    d.text((lx+48,cy),"Example:",font=fs,fill=BLUE)
    ew=d.textlength("Example:",font=fs)
    ex_x=lx+48+ew+16
    ex_lines=wrap(ex,f(FI,40),card_w-(ex_x-x)-40)
    ey=cy
    for ln in ex_lines:
        d.text((ex_x,ey),ln,font=f(FI,40),fill=(30,41,59))
        lw=d.textlength(ln,font=f(FI,40))
        d.line([(ex_x,ey+52),(ex_x+lw,ey+52)],fill=(37,99,235),width=3)
        ey+=58

# ---------------- FOOTER ----------------
fy=footer_y
d.rounded_rectangle([M+10,fy+12,W-M+10,fy+footer_h+12],radius=30,fill=(180,195,215))
d.rounded_rectangle([M,fy,W-M,fy+footer_h],radius=30,fill=(7,32,61),outline=GOLD,width=5)

d.text((M+48,fy+36),"Small Steps Every Day,",font=f(FBI,56),fill=GOLD)
d.text((M+48,fy+108),"Big Dreams Tomorrow",font=f(FBI,56),fill=(255,255,255))

# centre telegram pill
center_txt="@NDA_VijayAbhiyan"
cf=f(FB,52); cw=d.textlength(center_txt,font=cf)+150
cx0=(W-cw)//2; cy0=fy+62
d.rounded_rectangle([cx0,cy0,cx0+cw,cy0+92],radius=46,fill=(37,150,235))
# paper-plane triangle (simple shape, no emoji overflow)
pxp, pyp = cx0+42, cy0+30
d.polygon([(pxp,pyp+14),(pxp+52,pyp),(pxp+38,pyp+42),(pxp+24,pyp+24)],fill=(255,255,255))
d.text(((W-d.textlength(center_txt,font=cf))/2+28,cy0+20),center_txt,font=cf,fill=(255,255,255))

# right Jai Hind
jh="Jai Hind!"
jf=f(FBI,92); jw=d.textlength(jh,font=jf)
d.text((W-M-48-jw,fy+30),jh,font=jf,fill=(255,255,255))
for k,col in enumerate([(255,153,51),(248,248,248),(19,136,8)]):
    d.line([(W-M-48-jw,fy+150+k*18),(W-M-48,fy+138+k*18)],fill=col,width=10)

img.save(OUT_PNG)
img.save(OUT_PDF, resolution=300.0)
print("saved",OUT_PNG,img.size)
print("saved",OUT_PDF)
