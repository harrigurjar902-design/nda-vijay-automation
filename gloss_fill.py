#!/usr/bin/env python3
"""
editorial_data.json me khaali glosses auto-bharta hai:
  English meaning -> Wiktionary definition API (pehli definition, HTML saaf karke)
  Hindi meaning   -> MyMemory translation API (word ka Hindi; fail ho to English gloss ka)
Assistant inhe baad me polish kar sakta hai — ye sirf draft hai.

Usage: python3 gloss_fill.py editorial_data.json
"""
import sys, json, re, html, time, urllib.request, urllib.parse

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))

def english_gloss(word):
    try:
        d = get_json("https://en.wiktionary.org/api/rest_v1/page/definition/" +
                     urllib.parse.quote(word))
        for lang in d.get("en", []):
            for defn in lang.get("definitions", []):
                txt = re.sub(r"<[^>]+>", "", defn.get("definition", ""))
                txt = html.unescape(txt).strip()
                txt = re.sub(r"\s+", " ", txt)
                if len(txt) > 12:
                    return txt[0].upper() + txt[1:]
    except Exception as e:
        print(f"  [EN fail] {word}: {e}")
    return ""

def hindi_gloss(text):
    if not text:
        return ""
    try:
        url = ("https://api.mymemory.translated.net/get?q=" +
               urllib.parse.quote(text) + "&langpair=en%7Chi")
        d = get_json(url)
        out = d.get("responseData", {}).get("translatedText", "")
        if out and "QUERY LENGTH" not in out and len(out) < 300:
            return out.strip()
    except Exception as e:
        print(f"  [HI fail] {text[:30]}: {e}")
    return ""

def needs_repair(v):
    """Juda hua (spaceless) ya bigda Hindi -> English gloss se dobara translate karna hai."""
    h = (v.get("hindi") or "").strip()
    e = (v.get("english") or "").strip()
    if not h or h == "TODO":
        return False
    if not re.search(r"[\u0900-\u097F]", h):
        return True
    if re.search(r"I{3,}|\u25a0", h):
        return True
    compact = h.replace(" ", "")
    if len(compact) >= 12 and " " not in h and not any(c in h for c in "/-,"):
        if len(e.split()) >= 3:
            return True
    return False


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "editorial_data.json"
    data = json.load(open(path, encoding="utf-8"))
    for v in data["vocab"]:
        w = v["word"]
        if needs_repair(v):
            nh = hindi_gloss(v.get("english", ""))
            if nh and re.search(r"[\u0900-\u097F]", nh):
                print(f"{w}: HI-REPAIR '{v.get('hindi','')[:40]}' -> '{nh[:60]}'")
                v["hindi"] = nh
        if not v.get("english"):
            v["english"] = english_gloss(w) or f"Meaning of '{w}' (manual check needed)"
            print(f"{w}: EN -> {v['english'][:70]}")
            time.sleep(0.3)
        if not v.get("hindi"):
            h = hindi_gloss(w) or hindi_gloss(v["english"])
            v["hindi"] = h or "TODO"
            print(f"{w}: HI -> {v['hindi'][:50]}")
            time.sleep(0.3)
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Saved {path}")
