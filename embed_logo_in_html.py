"""Logo ko HTML ke andar data-URI se embed karo.

Kyun: purani HTML me logo alag file (1000048078_4.jpg) se aa raha tha.
Jab sirf HTML file khuli/download hui to logo gayab ho gaya.
Is script ke baad HTML single-file self-contained ho jata hai —
logo hamesha dikhega, chahe file kahin bhi kholo.

Usage:
  python3 embed_logo_in_html.py <html_path> [logo_jpg_path]
"""
import sys, re, io, base64, pathlib

def make_data_uri(logo_path, max_px=640, quality=88):
    from PIL import Image
    im = Image.open(logo_path).convert("RGB")
    if im.width > max_px:
        im = im.resize((max_px, max_px))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality)
    raw = buf.getvalue()
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode(), len(raw)

def embed(html_text, logo_path):
    data_uri, raw_len = make_data_uri(logo_path)
    # src="1000048078_4.jpg" ya _3.jpg dono ko data-uri se badlo
    new_text, n = re.subn(
        r'<img src="(?:1000048078_[34]\.jpg)"',
        lambda m: f'<img src="{data_uri}"',
        html_text,
    )
    # onerror fallback hatao (ab zarurat nahi)
    new_text, n2 = re.subn(
        r"""\s*onerror="this\.onerror=null;this\.src='1000048078_[34]\.jpg';" """.strip(),
        "",
        new_text,
    )
    return new_text, n, raw_len

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 embed_logo_in_html.py <html_path> [logo_jpg]")
        sys.exit(1)
    html_path = pathlib.Path(sys.argv[1])
    logo_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if logo_path is None:
        for cand in [
            html_path.parent / "logo" / "1000048078_3.jpg",
            html_path.parent / "1000048078_3.jpg",
            pathlib.Path("/home/user/NDA_Vijay_Abhiyan_Automation/logo_NDA_VijayAbhiyan.jpg"),
            pathlib.Path("/home/user/uploads/IMG_20261210_171242_980.jpg"),
        ]:
            if cand.exists():
                logo_path = cand
                break
    assert logo_path is not None and logo_path.exists(), "logo file nahi mili"
    text = html_path.read_text(encoding="utf-8")
    if "data:image/jpeg;base64" in text and "1000048078" not in text:
        print("pehle se embedded hai, skip:", html_path)
        sys.exit(0)
    new_text, n, raw_len = embed(text, logo_path)
    assert n >= 1, "koi logo <img> nahi mila"
    assert "1000048078" not in new_text, "abhi bhi purana logo reference bacha hai"
    html_path.write_text(new_text, encoding="utf-8")
    print(f"OK logo embedded ({n} images) | logo optimized {raw_len} bytes | HTML {len(text)} -> {len(new_text)} chars | {html_path}")
