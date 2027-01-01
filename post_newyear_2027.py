#!/usr/bin/env python3
"""ONE-TIME: New Year 2027 poster photo (English caption) pehle, turant peeche feedback text.
Bot API se channel par bhejta hai. Photo file repo root par: newyear2027_poster.jpg"""
import json, os, sys, urllib.request, uuid, mimetypes, pathlib

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ.get("CHANNEL_ID", "-1004355959031")
BASE = pathlib.Path(__file__).resolve().parent
PHOTO = BASE / "newyear2027_poster.jpg"

ENG_URL = "https://ndavijayabhiyanenglish.intactlinden256.chatgpt.site/"
CHEM_URL = "https://ndavijayabhiyanchemistry.intactlinden256.chatgpt.site/"

CAPTION_HTML = (
    "🎉 <b>Happy New Year 2027!</b> 🎉\n\n"
    "NDA Vijay Abhiyan's <b>2 FREE Apps are LAUNCHED!</b> 🚀\n\n"
    "📘 <b>English App</b>\n"
    "• 1000 PYQs — Last 10 Years\n"
    "• 2500+ Chapter-wise MCQs &amp; PYQs\n"
    "• Vocabulary Studio &amp; Revision Notes\n"
    "• Detailed analysis of every test &amp; question\n"
    "• Leaderboard\n"
    f'👉 <a href="{ENG_URL}">ndavijayabhiyanenglish.com</a>\n\n'
    "🧪 <b>Chemistry App</b>\n"
    "• Chapter-wise PYQs — 2016 to 2026\n"
    "• 500+ Chapter-wise MCQs\n"
    "• Diagram-based visual practice\n"
    "• Detailed analysis of every test &amp; question\n"
    "• Leaderboard\n"
    f'👉 <a href="{CHEM_URL}">ndavijayabhiyanchemistry.com</a>\n\n'
    "🙏 Please check both apps and share your honest feedback — <b>your words matter!</b>\n\n"
    "✅ 100% FREE • Padho • Test Do • Rank Badhao\n"
    "Jai Hind 🇮🇳"
)

TEXT_HTML = (
    "🙏 <b>Your words matter!</b>\n\n"
    "A request to all students — please check both new apps once:\n\n"
    "📘 <b>English App</b>\n"
    f'<a href="{ENG_URL}">ndavijayabhiyanenglish.com</a>\n'
    "1000 PYQs (Last 10 Years) • 2500+ Chapter-wise MCQs • Vocabulary Studio • Revision Notes • Detailed analysis of every test &amp; question • Leaderboard\n\n"
    "🧪 <b>Chemistry App</b>\n"
    f'<a href="{CHEM_URL}">ndavijayabhiyanchemistry.com</a>\n'
    "Chapter-wise PYQs (2016–2026) • 500+ Chapter-wise MCQs • Diagram-based practice • Detailed analysis of every test &amp; question • Leaderboard\n\n"
    "Please try at least one test or chapter in each app and give your <b>honest feedback</b> — what you liked, what was confusing, any problem you faced, and what we should improve next.\n\n"
    "Your honest feedback will help us make NDA Vijay Abhiyan better for every aspirant.\n\n"
    "Thank you!\n"
    "Jai Hind 🇮🇳"
)


def send_photo(path, caption):
    boundary = "----NDA" + uuid.uuid4().hex
    ctype = mimetypes.guess_type(str(path))[0] or "image/jpeg"
    fields = {"chat_id": CHAT, "caption": caption, "parse_mode": "HTML"}
    parts = []
    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        )
    data = pathlib.Path(path).read_bytes()
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; "
        f"filename=\"{pathlib.Path(path).name}\"\r\nContent-Type: {ctype}\r\n\r\n".encode()
        + data
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def send_text(text):
    body = json.dumps(
        {"chat_id": CHAT, "text": text, "parse_mode": "HTML"}
    ).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    assert PHOTO.exists(), f"photo missing: {PHOTO}"
    resp1 = send_photo(PHOTO, CAPTION_HTML)
    print(
        "sendPhoto ->",
        resp1.get("ok"),
        "| msg:",
        (resp1.get("result") or {}).get("message_id"),
        flush=True,
    )
    assert resp1.get("ok"), resp1

    resp2 = send_text(TEXT_HTML)
    print(
        "sendMessage ->",
        resp2.get("ok"),
        "| msg:",
        (resp2.get("result") or {}).get("message_id"),
        flush=True,
    )
    assert resp2.get("ok"), resp2
    print("✅ New Year 2027 poster + feedback text bhej diya", flush=True)


if __name__ == "__main__":
    # flush output in runner logs
    sys.stdout.reconfigure(line_buffering=True)
    main()
