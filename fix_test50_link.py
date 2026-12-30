#!/usr/bin/env python3
"""ONE-TIME FIX: Test-50 post (msg 1369) me galat link me extra /n/ aa gaya tha
(.../nda-vijay-automation/n/ndavijayabhiyan-eos-test-5012/ -> 404).
Bot se caption edit karke sahi link lagata hai."""
import json, os, urllib.request

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ.get("CHANNEL_ID", "-1004355959031")
MSG_ID = 1369
CAPTION = (
    "NDA विजय अभियान 🫡\n\n"
    "📚 Test: Exam orientation series test-50(English) + MATHS TEST-12\n"
    "📝 Questions: 60+20= 80 questions\n"
    "⏱ Time: 60 min+45 Min=105 minutes\n"
    "🎯 Marks: +4 / -1.33 & +2.5 / -0.83\n\n"
    "Attempt both tests here: 👇👇\n\n"
    "https://harrigurjar902-design.github.io/nda-vijay-automation/ndavijayabhiyan-eos-test-5012/\n\n"
    "Share your score on the telegram group, Join- https://t.me/NDA_VijayAbhiyandiscussion\n"
    "Jai Hind 🫡"
)

body = json.dumps({"chat_id": CHAT, "message_id": MSG_ID, "caption": CAPTION}).encode()
req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/editMessageCaption",
                             data=body, headers={"Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(req, timeout=60) as r:
    resp = json.loads(r.read().decode())
print("editMessageCaption ->", resp.get("ok"), "| msg:", (resp.get("result") or {}).get("message_id"), flush=True)
assert resp.get("ok"), resp
print("✅ Test-50 post link fixed", flush=True)
