#!/usr/bin/env python3
"""
NDA Vijay Abhiyan - Telegram Auto Post Bot (sirf Python standard library, koi pip install nahi)

Setup:
  1. .env file banao (.env.example dekho) - BOT_TOKEN aur CHANNEL_ID daalo
  2. Bot ko channel me Admin banao
  3. Test:  python3 telegram_bot_post.py --test
  4. Poster post: python3 telegram_bot_post.py --poster poster_2026-12-28.png --caption "Word of the Day: RESILIENT"
  5. News post:   python3 telegram_bot_post.py --news 2026-12-28_Telegram_Posts.txt
  6. Dono ek saath: python3 telegram_bot_post.py --poster poster_2026-12-28.png --news 2026-12-28_Telegram_Posts.txt
"""
import argparse, json, os, sys, urllib.request, urllib.parse, mimetypes, uuid

BASE = os.path.dirname(os.path.abspath(__file__))

def load_env():
    p = os.path.join(BASE, ".env")
    env = {}
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    # environment variables ko priority
    for k in ("BOT_TOKEN", "CHANNEL_ID"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env

ENV = load_env()
TOKEN = ENV.get("BOT_TOKEN", "")
CHANNEL = ENV.get("CHANNEL_ID", "")

def api_url(method):
    return f"https://api.telegram.org/bot{TOKEN}/{method}"

def call(method, data=None):
    body = urllib.parse.urlencode(data or {}).encode()
    req = urllib.request.Request(api_url(method), data=body)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def call_multipart(method, fields, file_field, file_path):
    boundary = "----NDA" + uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    fname = os.path.basename(file_path)
    ctype = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    with open(file_path, "rb") as fh:
        data = fh.read()
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{fname}\"\r\nContent-Type: {ctype}\r\n\r\n".encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(api_url(method), data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def check():
    if not TOKEN or not CHANNEL:
        print("❌ .env me BOT_TOKEN aur CHANNEL_ID set karo. .env.example dekho.")
        sys.exit(1)

def test():
    check()
    me = call("getMe")
    print("✅ Bot connected:", me["result"].get("username"))
    try:
        chat = call("getChat", {"chat_id": CHANNEL})
        print("✅ Channel mila:", chat["result"].get("title"), "| ID:", chat["result"].get("id"))
        print("Ab poster/news post kar sakte ho.")
    except Exception as e:
        print("❌ Channel nahi mila. CHANNEL_ID check karo - public channel ke liye @username likho, bot ko Admin banao.")
        print(e)

def send_photo(path, caption=""):
    check()
    res = call_multipart("sendPhoto", {"chat_id": CHANNEL, "caption": caption[:1024]}, "photo", path)
    print("✅ Poster post ho gaya:", res["result"]["message_id"])
    return res

def send_document(path, caption=""):
    check()
    res = call_multipart("sendDocument", {"chat_id": CHANNEL, "caption": caption[:1024]}, "document", path)
    print("✅ Poster (document, full quality) post ho gaya:", res["result"]["message_id"])
    return res

def send_text(text, html=False):
    check()
    # Telegram limit 4096 chars - lambe message ko tukdon me bhejo (HTML me tag na toote isliye separator par split)
    chunks = []
    if html and len(text) > 4000:
        # '━━' separator par todna safe hai (bold heading wale hisse andar nahi tuteinge zyada tar)
        parts = text.split("━━━━━━━━━━━━━━━━━━")
        cur = ""
        sep = "━━━━━━━━━━━━━━━━━━"
        for p in parts:
            if len(cur) + len(p) + len(sep) > 4000 and cur:
                chunks.append(cur); cur = p
            else:
                cur = (cur + sep + p) if cur else p
        if cur: chunks.append(cur)
    else:
        chunks = [text[i:i+4000] for i in range(0, len(text), 4000)] or [text]
    for chunk in chunks:
        data = {"chat_id": CHANNEL, "text": chunk, "disable_web_page_preview": "true"}
        if html:
            data["parse_mode"] = "HTML"
        res = call("sendMessage", data)
        print("✅ News/text post ho gaya:", res["result"]["message_id"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="Bot aur channel connection test karo")
    ap.add_argument("--poster", help="Poster image ka path (.png/.jpg) - photo ki tarah post")
    ap.add_argument("--poster-doc", help="Poster ko document (full quality) ki tarah post - lambe 10-words poster ke liye best")
    ap.add_argument("--caption", default="")
    ap.add_argument("--news", help="News text file ka path (plain text)")
    ap.add_argument("--news-html", help="News HTML file ka path (bold headings ke saath - recommended)")
    args = ap.parse_args()
    if args.test:
        test()
    elif args.poster or args.poster_doc or args.news or args.news_html:
        cap = args.caption
        if args.poster_doc: send_document(args.poster_doc, cap)
        if args.poster: send_photo(args.poster, cap)
        if args.news_html: send_text(open(args.news_html, encoding="utf-8").read(), html=True)
        if args.news: send_text(open(args.news, encoding="utf-8").read())
    else:
        ap.print_help()
