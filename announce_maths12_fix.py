#!/usr/bin/env python3
"""ONE-TIME: Maths Test-12 scoring correction announcement channel par bhejo."""
import json, os, urllib.request

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ.get("CHANNEL_ID", "-1004355959031")
TEXT = (
    "⚠️ Correction — Maths Test-12 Score Issue\n\n"
    "Maths Test-12 (Binomial Theorem) me scoring me ek technical galti thi, jisse sahi jawab bhi galat count ho raha tha. "
    "Galat score wale purane records hata diye hain — English Test-50 ke score sahi hain, unme koi badlav nahi hai.\n\n"
    "Jinhone Maths Test-12 diya tha, wo sahi page par dobara Maths test dekar naya score save karein 👇\n"
    "https://harrigurjar902-design.github.io/nda-vijay-automation/ndavijayabhiyan-eos-test-5012/\n\n"
    "Kal corrected combined leaderboard (Test-50 + Maths-12) sahi scores ke saath post hoga. Galti ke liye maafi 🙏\n"
    "Jai Hind!"
)
body = json.dumps({"chat_id": CHAT, "text": TEXT}).encode()
req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                             data=body, headers={"Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(req, timeout=60) as r:
    resp = json.loads(r.read().decode())
print("sendMessage ->", resp.get("ok"), "| msg:", (resp.get("result") or {}).get("message_id"), flush=True)
assert resp.get("ok"), resp
print("✅ Announcement bhej diya", flush=True)
