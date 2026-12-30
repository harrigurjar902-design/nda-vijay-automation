#!/usr/bin/env python3
"""
Barracks Buddy editorial PDF -> NDA Vijay Abhiyan pipeline ka STEP 1.
Source PDF se paragraph text + BOLD vocabulary phrases (line-breaks par bhi
idioms nahi toot-te) nikal kar editorial_data.json skeleton banata hai.
Usage: python3 extract_editorial.py <source.pdf> [out.json]
"""
import sys, os, re, json
from collections import Counter

try:
    import fitz
except ImportError:
    sys.exit("PyMuPDF chahiye: pip install pymupdf")

JUNK_RE = re.compile(r"(t\.me|barracks|mission day|http|www\.|\bpage \d+\b|^\d+\s*/\s*\d+$)", re.I)
STOP = set("""the of and a an to in is was were are be been being has have had will would shall should can could may might must do does did done for on at by with from as into over under after before between through during each other more most many much such only also very just""".split())

def clean_word(w):
    return w.strip(" \t\r\n.,;:!?\"'()[]{}<>*-—–‘’“”").lower()

def norm_title(s):
    """Title compare ke liye normal form (leading 'the' hata kar)."""
    s = re.sub(r"[^a-z0-9&' ]", " ", (s or "").lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s[4:] if s.startswith("the ") else s


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 extract_editorial.py <source.pdf> [out.json]")
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "editorial_data.json"
    doc = fitz.open(src)
    paras, bold_counter, title_guess, title_size = [], Counter(), "", 0

    for pno, page in enumerate(doc):
        d = page.get_text("dict")
        for block in d["blocks"]:
            if block["type"] != 0:
                continue
            lines_txt = []
            block_toks = []  # poore block ke (word, is_bold) — phrase line-break par bhi intact
            for line in block["lines"]:
                lt = ""
                for span in line["spans"]:
                    t = span["text"]
                    lt += t
                    if pno == 0 and span["size"] > title_size and len(t.strip()) > 3:
                        title_guess, title_size = t.strip(), span["size"]
                    is_bold = (span["flags"] & 16) or ("bold" in span["font"].lower()) or ("semibold" in span["font"].lower())
                    for w in re.split(r"\s+", t):
                        if w:
                            block_toks.append((w, is_bold))
                lines_txt.append(lt)
            # consecutive bold tokens = one vocabulary phrase (idioms intact, across lines too)
            run = []
            def flush(run):
                if not run:
                    return
                phrase = " ".join(clean_word(x) for x in run).strip()
                parts = [p for p in phrase.split() if p]
                if not parts or all(p in STOP for p in parts):
                    return
                if any(p in ("nda", "vijay", "abhiyan", "telegram", "barracks", "buddy") for p in parts):
                    return
                if title_guess and norm_title(phrase) == norm_title(title_guess):
                    return
                    return
                if len(parts) == 1 and len(parts[0]) < 2:
                    return
                bold_counter[phrase] += 1
            for w, b in block_toks:
                if b:
                    run.append(w)
                else:
                    flush(run); run = []
            flush(run)

            para = " ".join(x.strip() for x in lines_txt).strip()
            para = re.sub(r"\s+", " ", para)
            if title_guess and norm_title(para) == norm_title(title_guess):
                continue
            if len(para) < 40 or JUNK_RE.search(para):
                continue
            if re.fullmatch(r"[\d\s/\-·•]+", para):
                continue
            paras.append(para)

    seen, uparas = set(), []
    for p in paras:
        if p not in seen:
            seen.add(p); uparas.append(p)

    if title_guess:
        uparas = [p for p in uparas if norm_title(p) != norm_title(title_guess)]
    candidates = [w for w, _ in bold_counter.most_common(60)
                  if not (title_guess and norm_title(w) == norm_title(title_guess))]
    data = {
        "title": title_guess or "TODO: editorial title yahan likho",
        "date_str": "TODO: e.g. 29 December 2026",
        "date_iso": "TODO: e.g. 2026-12-29",
        "out_editorial": "TODO: Editorial_YYYY-MM-DD_<Title>_NDA_VijayAbhiyan.pdf",
        "out_vocab": "TODO: Editorial_Vocabulary_YYYY-MM-DD_<Title>_NDA_VijayAbhiyan.pdf",
        "paras": uparas,
        "vocab": [{"word": w, "english": "", "hindi": ""} for w in candidates],
        "_note": "Bold phrases = candidates. daily_editorial_job.py inhe {word} wrap karke source ke andar wale gloss (English; Hindi) utha lega; khaali gloss gloss_fill.py bharega."
    }
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Pages: {len(doc)} | Paragraphs: {len(uparas)} | Bold candidates: {len(candidates)}")
    print(f"Title guess: {title_guess!r}")
    print("Candidates:", ", ".join(candidates[:45]))
    print(f"Saved skeleton -> {out}")

if __name__ == "__main__":
    main()
