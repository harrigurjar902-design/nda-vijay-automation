#!/usr/bin/env python3
"""ONE-TIME: 1 Jan 2027 current affairs reel VIDEO (sendVideo, inline play) Telegram channel par.
Bot API. Video file repo root par: reel_2027_01_01.mp4 (supports_streaming=true => video player format, file nahi)."""
import json, os, sys, urllib.request, uuid, pathlib

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ.get("CHANNEL_ID", "-1004355959031")
BASE = pathlib.Path(__file__).resolve().parent
VIDEO = BASE / "reel_2027_01_01.mp4"

CAPTION_HTML = (
    "🎬 <b>Aaj ki 5 Defence Khabrein | 1 Jan 2027</b>\n\n"
    "NHRC suo motu action • MoD Year End Review • Chhattisgarh Assembly breach • Raksha Mantri ka bayan • Ladakh avalanche rescue\n\n"
    "Har khabar ke key points + NDA importance video me dekho 👇\n"
    "❓ Last wala sawal ka jawab comment me likho — sahi answer kal ki reel me reveal hoga!\n\n"
    "#NDA2027 #CurrentAffairs #DefenceGK #CDS #AFCAT #SSB"
)


def send_video(path, caption):
    boundary = "----NDA" + uuid.uuid4().hex
    fields = {"chat_id": CHAT, "caption": caption, "parse_mode": "HTML",
              "supports_streaming": "true", "duration": "134", "width": "1080", "height": "1920"}
    parts = []
    for k, v in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    data = path.read_bytes()
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"video\"; filename=\"reel_2027_01_01.mp4\"\r\n"
        "Content-Type: video/mp4\r\n\r\n".encode() + data + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendVideo", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode())


def main():
    if not VIDEO.exists():
        print("VIDEO NOT FOUND", VIDEO, flush=True)
        sys.exit(1)
    print("video size MB:", round(VIDEO.stat().st_size / 1e6, 2), flush=True)
    # pehle 320x320 metadata wali copy delete karo (wrong aspect fix)
    try:
        req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/deleteMessage",
            data=json.dumps({"chat_id": CHAT, "message_id": 1415}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            print("DELETE 1415:", json.loads(r.read().decode()).get("result"), flush=True)
    except Exception as e:
        print("DELETE 1415 failed:", type(e).__name__, str(e)[:150], flush=True)
    resp = send_video(VIDEO, CAPTION_HTML)
    print("TELEGRAM RESP ok=", resp.get("ok"), flush=True)
    if resp.get("ok"):
        msg = resp["result"]
        print("MESSAGE_ID:", msg.get("message_id"), flush=True)
        v = msg.get("video") or {}
        print("VIDEO:", v.get("file_name"), v.get("width"), "x", v.get("height"), "dur", v.get("duration"), flush=True)
        print("CAPTION_LEN:", len(msg.get("caption") or ""), flush=True)
    else:
        print("RESP:", resp, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
