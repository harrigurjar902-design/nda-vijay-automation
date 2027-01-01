#!/usr/bin/env python3
"""ONE-TIME EDIT: New Year 2027 poster msg 1400 caption + msg 1401 text edit karo.
Link working steps + full copy-paste URLs add karo."""
import json, os, re, sys, urllib.request

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ.get("CHANNEL_ID", "-1004355959031")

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
    "📌 <b>How to open a test:</b> Tap the link above, open it in Chrome, create your account (name + password), save your recovery key, tap Continue — then go to <b>MCQs → your chapter → Start full test</b>.\n\n"
    "🙏 Please check both apps and share your honest feedback — <b>your words matter!</b>\n\n"
    "✅ 100% FREE • Padho • Test Do • Rank Badhao\n"
    "Jai Hind 🇮🇳"
)

TEXT_HTML = (
    "🙏 <b>Your words matter!</b>\n\n"
    "A request to all students — please check both new apps once:\n\n"
    "📘 <b>English App</b>\n"
    "Open this full link in Chrome (copy-paste it if the link does not open inside Telegram):\n"
    f"{ENG_URL}\n"
    "1000 PYQs (Last 10 Years) • 2500+ Chapter-wise MCQs • Vocabulary Studio • Revision Notes • Detailed analysis of every test &amp; question • Leaderboard\n\n"
    "🧪 <b>Chemistry App</b>\n"
    "Open this full link in Chrome (copy-paste it if the link does not open inside Telegram):\n"
    f"{CHEM_URL}\n"
    "Chapter-wise PYQs (2016–2026) • 500+ Chapter-wise MCQs • Diagram-based practice • Detailed analysis of every test &amp; question • Leaderboard\n\n"
    "📌 <b>How to open a test:</b>\n"
    "1. Open the link in Chrome.\n"
    "2. Create your account (your name + password), save your recovery key and tap Continue. Tests open only after sign-in.\n"
    "3. Go to <b>MCQs → select your chapter → Start full test</b> — your test will open.\n\n"
    "Please try at least one test in each app and give your <b>honest feedback</b> — what you liked, what was confusing, any problem you faced, and what we should improve next.\n\n"
    "Your honest feedback will help us make NDA Vijay Abhiyan better for every aspirant.\n\n"
    "Thank you!\n"
    "Jai Hind 🇮🇳"
)


def plain_len(html):
    return len(re.sub(r"<[^>]+>", "", html).replace("&amp;", "&"))


def call(method, payload):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    cap_len = plain_len(CAPTION_HTML)
    print("caption plain len:", cap_len, flush=True)
    assert cap_len <= 1024, cap_len
    print("text plain len:", plain_len(TEXT_HTML), flush=True)

    r1 = call(
        "editMessageCaption",
        {"chat_id": CHAT, "message_id": 1400, "caption": CAPTION_HTML, "parse_mode": "HTML"},
    )
    print("editMessageCaption ->", r1.get("ok"), "| msg:", (r1.get("result") or {}).get("message_id"), flush=True)
    assert r1.get("ok"), r1

    r2 = call(
        "editMessageText",
        {
            "chat_id": CHAT,
            "message_id": 1401,
            "text": TEXT_HTML,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
    )
    print("editMessageText ->", r2.get("ok"), "| msg:", (r2.get("result") or {}).get("message_id"), flush=True)
    assert r2.get("ok"), r2
    print("✅ Poster caption + feedback text edit ho gaya", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    main()
