#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN Discussion Group — FAQ auto-reply BOT
=======================================================
Ye bot GROUP me bot ke naam se jawab deta hai (owner ki personal pehchan
bana kar NAHI). Sirf common sawalon (test link, PDF timing, winner time,
schedule, marks) ke jawab deta hai. Baaki baatein admin khud karega.

Setup (ek baar):
1. Telegram me @VijayABHIYAN_bot ko apne Discussion Group me ADD karo, ADMIN banao.
2. @BotFather ko message: /setprivacy -> bot select karo -> Disable
   (privacy ON rahe to bot group ke normal messages dekh hi nahi payega).
3. Env set karo: BOT_TOKEN (repo secret wala hi bot token), DISCUSSION_CHAT_ID
   (group ki numeric id, jaise -1001234567890 — neeche discover tareeka hai).
4. Chalao:  python3 discussion_faq_bot.py
   (PC on rahe tab tak chalega, ya kisi chhoti hosting par background worker bana kar)

Chat ID discover karna:
  DISCUSSION_CHAT_ID mat set karo pehli baar. Script group ke messages ke
  log me chat id + title print karega. Sahi group wali id copy karke env me daal do,
  phir script sirf usi group me reply karega.

Env:
  BOT_TOKEN           (zaroori)
  DISCUSSION_CHAT_ID  (reply sirf isi group me hoga)
  EOS_CURRENT_JSON    (optional, test link yahan se aayegi; default ./eos_data/current.json)

AI MODE (samajh-bujh wale jawab — optional lekin recommended):
  AI_API_KEY   OpenAI ki key (ya kisi bhi OpenAI-compatible API ki key)
  AI_BASE_URL  default https://api.openai.com/v1
  AI_MODEL     default gpt-4o-mini
  AI_API_KEY set ho to bot har sawal samajh kar owner ki style me fresh jawab banayega
  (hasi-mazaak par usi tone me, doubt par samajh kar). Key na ho to FAQ jawab chalenge.
  Pehchan wala niyam AI par bhi lagu hai: bot owner nahi banta, assistant bot hi rehta hai.
"""
import json, os, pathlib, sys, time, urllib.request, urllib.parse

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
OFFSET_FILE = SCRIPT_DIR / "faq_bot_offset.txt"
CHANNEL = "https://t.me/NDA_VijayAbhiyan"
DISCUSSION = "https://t.me/NDA_VijayAbhiyandiscussion"
APPS = [
    ("English", "https://ndavijayabhiyanenglish.intactlinden256.chatgpt.site/"),
    ("Biology", "https://nda-vijay-biology-studio.intactlinden256.chatgpt.site/"),
    ("Geography", "https://nda-vijay-geography.intactlinden256.chatgpt.site/"),
    ("Chemistry", "https://ndavijayabhiyanchemistry.intactlinden256.chatgpt.site/"),
]
_last_reply = {}


def api(token, method, params=None):
    url = f"https://api.telegram.org/bot{token}/{method}"
    if params is not None:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def current_test_link():
    cand = os.environ.get("EOS_CURRENT_JSON", "").strip()
    paths = []
    if cand:
        paths.append(pathlib.Path(cand))
    paths += [SCRIPT_DIR / "eos_data" / "current.json", pathlib.Path.cwd() / "eos_data" / "current.json"]
    for p in paths:
        try:
            if p.exists():
                d = json.loads(p.read_text(encoding="utf-8"))
                if d.get("test_link"):
                    return d["test_link"], int(d.get("english_test", 0) or 0), int(d.get("maths_test", 0) or 0)
        except Exception:
            pass
    return "https://harrigurjar902-design.github.io/nda-vijay-automation/", 0, 0


def answer_for(text: str):
    t = text.lower()
    link, eng, maths = current_test_link()
    # --- Pehchan: bot owner ki pehchan nahi banata, saaf batata hai ---
    if any(k in t for k in ["kaun ho", "kon ho", "tum kaun", "aap kaun", "harri bhai ho",
                            "admin ho kya", "bot ho kya", "tum bot ho"]):
        return ("Main NDA Vijay ABHIYAN ka assistant bot hoon 🤖 Channel team ki taraf se "
                "yahan sawalon ke jawab deta hoon. Personal baat karni ho to Harri bhai group me hi milenge 🫡")
    # --- Apps ---
    if any(k in t for k in ["apps", "study app", "app link", "revision app", "notes app"]):
        lines = "\n".join(f"{i+1}. {n} — {u}" for i, (n, u) in enumerate(APPS))
        return ("🎁 Hamare FREE revision apps (link par click karke kholo):\n" + lines +
                "\nBaki apps bhi jaldi aa rahe hain 🔥 Jai Hind 🫡")
    # --- Greeting / chhoti baat (friendly, jaise owner baat karta hai) ---
    if t.strip() in ("hi", "hello", "hey", "namaste", "jai hind", "jai hind 🫡"):
        return "Jai Hind bhai 🫡 Kaise ho? Test link, PDF timing ya kisi cheez me doubt ho to yahi pooch lo 👇"
    if any(k in t for k in ["kaise ho", "kese ho", "kya haal"]):
        return "Badhiya bhai, tum batao padhai kaisi chal rahi hai? 💪 Aaj ka test shaam 8:45 PM hai, taiyaar rehna!"
    if any(k in t for k in ["haha", "😂", "majaa", "maza", "funny"]):
        return "Haha sahi hai 😄 Masti chalegi, bas padhai bhi side me chalti rahe — shaam 8:45 PM test hai, miss mat karna 🫡"
    # --- Decorum: fight/abuse wali baat ho to pyaar se roko ---
    if any(k in t for k in ["bewakoof", "pagal", "chutiya", "bhosd", "madarchod", "fuck"]):
        return "Bhai group me izzat se baat karte hain 🙏 Ladai-jhagda nahi, sirf padhai. Koi doubt ho to pooch lo, help milegi 🫡"
    if any(k in t for k in ["test link", "test kaha", "test kaise", "kaunsa test", "aaj ka test", "attempt"]):
        return (f"📚 Aaj ka test yahan hai 👇\n{link}\n"
                f"⏰ Roz shaam 8:45 PM naya test live hota hai (English 60 Q + Maths 20 Q).\n"
                "Attempts agle din shaam 8:00 PM tak chalti hain. Jai Hind 🫡")
    if "pdf" in t:
        return ("📄 Pichle din wale tests ki PDF (questions + answer key + explanations) "
                "roz subah 11:00 baje channel par aati hai.\n"
                "Daily Editorial + Editorial Vocabulary PDF roz 10:00 baje aati hai. 🫡")
    if any(k in t for k in ["winner", "leaderboard", "result", "topper"]):
        return ("🏆 Winner aur Combined Leaderboard agle din shaam 8:00 baje aata hai "
                "(English winner card + Maths winner card + combined leaderboard photo). 🫡")
    if "editorial" in t:
        return ("📰 Daily Editorial + 40 Editorial Vocabulary words roz subah 10:00 baje channel par aati hai. 🫡")
    if "vocab" in t:
        return ("📚 Daily Vocabulary poster (10 words) roz subah 7:00 baje aata hai — "
                "kal wale words, aaj ki date ke saath. 🫡")
    if any(k in t for k in ["current affair", "news", "current-affairs"]):
        return ("📰 Daily Current Affairs (5 defence/NDA news, source links ke saath) roz subah 8:00 baje aata hai. 🫡")
    if any(k in t for k in ["schedule", "timing", "time table", "kab aata", "kab aayega"]):
        return ("⏰ Daily schedule (IST):\n"
                "7:00 AM — Vocabulary poster\n"
                "8:00 AM — Current Affairs (5 news)\n"
                "10:00 AM — Editorial + Editorial Vocabulary PDFs\n"
                "11:00 AM — Pichle din ke test ki PDFs\n"
                "8:00 PM — Winner + Combined Leaderboard (agle din ke test ka result)\n"
                "8:45 PM — Naya EOS Test live (English 60 + Maths 20)\n"
                "🫡 Jai Hind!")
    if any(k in t for k in ["marks", "negative", "marking"]):
        return ("🎯 Marking: English +4 / −1.33, Maths +2.5 / −0.83.\n"
                "English 60 min, Maths 45 min. 🫡")
    if any(k in t for k in ["join", "channel link", "telegram channel"]):
        return (f"📢 Official channel: {CHANNEL}\n"
                f"💬 Discussion group (doubts + scores): {DISCUSSION}\n"
                "Roz ke tests, PDFs aur updates yahi milenge. Jai Hind 🫡")
    if "doubt" in t:
        return ("💬 Apna doubt yahi group me likho — seniors/team help karenge.\n"
                "Aur apna test score bhi yahan share kar sakte ho. 🫡")
    return None


def _needs_guard(t: str) -> bool:
    return any(k in t for k in ["kaun ho", "kon ho", "tum kaun", "aap kaun", "harri bhai ho",
                                "admin ho kya", "bot ho kya", "tum bot ho",
                                "bewakoof", "pagal", "chutiya", "bhosd", "madarchod", "fuck"])


def ai_answer(text: str):
    """AI se samajh-bujh wala jawab (owner ki style me, lekin bot hi bankar).
    Key na ho ya API fail ho to None — FAQ fallback chalega."""
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        return None
    base = os.environ.get("AI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    model = os.environ.get("AI_MODEL", "gpt-4o-mini").strip()
    link, eng, maths = current_test_link()
    apps_txt = "; ".join(f"{n}: {u}" for n, u in APPS)
    system = (
        "Tum NDA Vijay ABHIYAN Telegram channel ke assistant bot ho. Rules:\n"
        "1) Owner (Harri bhai) ki pehchan kabhi mat banao. Agar koi puche kaun ho, saaf bolo assistant bot hoon.\n"
        "2) Tone: owner jaisi friendly Hinglish. Hasi-mazaak wala message aaye to usi tone me halka mazaak karo. "
        "Gussa/abuse aaye to pyaar se samjhao, ladna nahi. Group ka decorum hamesha rakho.\n"
        "3) Sirf yahi facts sach hain, iske aage kuch invent mat karo: "
        f"Roz 7:00 AM Daily Vocabulary poster; 8:00 AM Current Affairs (5 news); 10:00 AM Daily Editorial + 40 Editorial Vocabulary PDF; "
        f"11:00 AM pichhle din ke test ki PDF (English+Maths); 8:00 PM winner + combined leaderboard; 8:45 PM naya EOS test (English 60Q 60min + Maths 20Q 45min). "
        f"Aaj ka test link: {link} Marking: English +4/-1.33, Maths +2.5/-0.83. "
        f"Free revision apps: {apps_txt} Channel: {CHANNEL} Discussion group: {DISCUSSION}\n"
        "4) Padhai ka doubt aaye to chhota, sahi aur simple jawab do. Pakka pata na ho to galat jawab mat do — "
        "bolo ki iska detail jawab Harri bhai group me denge.\n"
        "5) Jawab 2-4 lines me, simple Hinglish me. Aakhir me kabhi-kabhi 'Jai Hind 🫡' jod sakte ho."
    )
    payload = {"model": model, "temperature": 0.7,
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": text}]}
    try:
        req = urllib.request.Request(base + "/chat/completions",
                                     data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=40) as r:
            resp = json.loads(r.read().decode("utf-8"))
        out = (resp.get("choices") or [{}])[0].get("message", {}).get("content", "")
        out = (out or "").strip()
        return out[:1500] if out else None
    except Exception as e:
        print(f"WARN AI jawab fail ({type(e).__name__}), FAQ fallback use hoga", flush=True)
        return None


def main():
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        print("ERROR: BOT_TOKEN env nahi hai.", flush=True)
        return 2
    allowed = os.environ.get("DISCUSSION_CHAT_ID", "").strip()
    offset = 0
    try:
        if OFFSET_FILE.exists():
            offset = int(OFFSET_FILE.read_text().strip() or 0)
    except Exception:
        offset = 0
    print("FAQ bot shuru. Ctrl+C se band hoga.", flush=True)
    print(f"DISCUSSION_CHAT_ID={'set: '+allowed if allowed else 'NOT SET (sirf discover mode, reply nahi hoga)'}", flush=True)
    while True:
        try:
            resp = api(token, "getUpdates", {"offset": offset, "timeout": 25,
                                              "allowed_updates": json.dumps(["message"])})
            for upd in resp.get("result", []):
                offset = int(upd["update_id"]) + 1
                try:
                    OFFSET_FILE.write_text(str(offset))
                except Exception:
                    pass
                msg = upd.get("message") or {}
                chat = msg.get("chat") or {}
                cid = str(chat.get("id", ""))
                text = msg.get("text") or ""
                if not allowed:
                    print(f"[discover] chat_id={cid} title={chat.get('title')!r} text={text[:80]!r}", flush=True)
                    continue
                if cid != allowed:
                    continue
                if not text or msg.get("from", {}).get("is_bot"):
                    continue
                low = text.lower()
                # Pehchan/decorum wale sawalon par hard guard pehle; varna AI (samajh kar) -> FAQ fallback
                if _needs_guard(low):
                    ans = answer_for(text)
                else:
                    ans = ai_answer(text) or answer_for(text)
                if not ans:
                    continue
                now = time.time()
                key = (cid, ans[:30])
                if now - _last_reply.get(key, 0) < 30:
                    continue
                _last_reply[key] = now
                api(token, "sendMessage", {"chat_id": cid, "text": ans})
                print(f"[reply] chat={cid} -> {ans[:60]!r}", flush=True)
        except KeyboardInterrupt:
            print("Bot band ho gaya.", flush=True)
            return 0
        except Exception as e:
            print(f"WARN poll error: {type(e).__name__}: {e}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
