#!/usr/bin/env python3
"""
Daily Current Affairs auto-post (subah 8:00 IST slot).
PIB (English) + The Hindu + Livemint RSS se pichle 48 ghante ki defence/NDA-relevant
khabrein chunn kar 5 items format me bhejta hai:
  <b>Heading</b> -> important points (har fact nayi line par) -> Source link -> agla item
Sirf Python standard library. --dry-run se bina post kiye output dekh sakte ho.
"""
import os, re, sys, html, subprocess
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

BASE = os.path.dirname(os.path.abspath(__file__))
IST = ZoneInfo("Asia/Kolkata")
FEEDS = [
    ("PIB", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Reg=3"),
    ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("Livemint", "https://www.livemint.com/rss/news"),
]
DEFENCE_KEYS = ["army", "naval", "navy", "air force", "iaf", "defence", "defense", "drdo",
                "missile", "border", "soldier", "military", "submarine", "rafale", "tejas",
                "weapon", "ammunition", "procurement", "exercise", "warship", "fighter",
                "drone", "nda", "ssb", "cds", "agniveer", "recruitment", "squadron",
                "coast guard", "bsf", "crpf", "terror", "ceasefire", "strategic", "security",
                "admiral", "commander", "lieutenant", "inducted", "commissioned", "army chief",
                "navy chief", "air chief", "vice chief", "joint exercise", "defence partnership"]

def fetch_items(url, source):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36"})
    data = urllib.request.urlopen(req, timeout=25).read()
    root = ET.fromstring(data)
    out = []
    for it in root.findall(".//item"):
        title = re.sub(r"\s+", " ", (it.findtext("title") or "")).strip()
        link = (it.findtext("link") or "").strip()
        desc = re.sub(r"<[^>]+>", " ", it.findtext("description") or "")
        desc = html.unescape(re.sub(r"\s+", " ", desc)).strip()
        pub = it.findtext("pubDate") or ""
        dt = None
        try:
            dt = parsedate_to_datetime(pub)
            if dt and dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            dt = None
        if title and link:
            out.append({"title": title, "link": link, "desc": desc, "dt": dt, "source": source})
    return out

INDIA_KEYS = ["india", "indian", "new delhi", "drdo", "rafale", "tejas", "agniveer", "nda",
              "ssb", "ministry of defence", "chief of defence", "bharat", "srinagar",
              "pakistan", "china", "bangladesh", "sikkim", "ladakh", "arunachal"]

def score(item):
    t = item["title"].lower(); d = item["desc"].lower()
    s = sum(3 for k in DEFENCE_KEYS if k in t) + sum(1 for k in DEFENCE_KEYS if k in d)
    s += sum(4 for k in INDIA_KEYS if k in t) + sum(2 for k in INDIA_KEYS if k in d)
    if item["source"] == "PIB":
        s += 6
    return s

def defence_score(item):
    t = item["title"].lower(); d = item["desc"].lower()
    return sum(3 for k in DEFENCE_KEYS if k in t) + sum(1 for k in DEFENCE_KEYS if k in d)

def india_ctx(item):
    if item["source"] == "PIB":
        return True
    t = item["title"].lower() + " " + item["desc"].lower()
    return any(k in t for k in INDIA_KEYS)

def sentences(text, n=3):
    parts = re.split(r"(?<=[.!?])\s+", text)
    out = []
    for p in parts:
        p = p.strip()
        if len(p) < 25:
            continue
        if len(p) > 280:
            p = p[:277].rsplit(" ", 1)[0] + "..."
        out.append(p)
        if len(out) >= n:
            break
    return out

def already_posted(marker):
    """Channel me aaj ki ye post pehle se hai ya nahi (double-post protection).

    GitHub cron + cron-job.org dispatch dono trigger ek saath chalein to bhi
    dusri run yahan ruk jayegi. TG_* secrets na hon to bina check aage badhta hai.
    """
    sess = os.environ.get("TG_SESSION", "").strip()
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    chan = os.environ.get("CHANNEL_ID", "@NDA_VijayAbhiyan").strip()
    if not (sess and api_id and api_hash):
        return True  # fail-closed: bina check post nahi (double-post rokna priority)
    try:
        import asyncio
        from telethon import TelegramClient
        from telethon.sessions import StringSession

        async def _check():
            client = TelegramClient(StringSession(sess), int(api_id), api_hash)
            await client.connect()
            try:
                if not await client.is_user_authorized():
                    return True  # fail-closed
                entity = await client.get_input_entity("NDA_VijayAbhiyan")
                found = False
                async for m in client.iter_messages(entity, limit=40):
                    if marker in (m.message or ""):
                        found = True
                        break
                return found
            finally:
                await client.disconnect()
        return bool(asyncio.run(_check()))
    except Exception as e:
        print(f"WARN: dedupe check fail ({type(e).__name__}) — double-post rokne ke liye is baar SKIP karta hoon", flush=True)
        return True


def main():
    dry = "--dry-run" in sys.argv
    now = datetime.now(timezone.utc)
    pool = []
    for name, url in FEEDS:
        try:
            items = fetch_items(url, name)
            print(f"{name}: {len(items)} items")
            pool.extend(items)
        except Exception as e:
            print(f"{name}: FAIL {type(e).__name__}")
    fresh = []
    for it in pool:
        if it["dt"] is not None and now - it["dt"] > timedelta(hours=48):
            continue
        it["score"] = score(it)
        fresh.append(it)
    defence = [x for x in fresh if defence_score(x) > 0]
    primary = [x for x in fresh if defence_score(x) > 0 and india_ctx(x)]
    primary.sort(key=lambda x: (x["score"], x["dt"] or now), reverse=True)
    defence.sort(key=lambda x: (x["score"], x["dt"] or now), reverse=True)
    ordered = primary + [x for x in defence if x not in primary] + \
        sorted(fresh, key=lambda x: x["dt"] or now, reverse=True)
    chosen, seen = [], set()
    for it in ordered:
        key = " ".join(re.findall(r"[a-z0-9]+", it["title"].lower())[:6])
        if key in seen:
            continue
        seen.add(key); chosen.append(it)
        if len(chosen) >= 5:
            break
    today = datetime.now(IST)
    lines = [f"📰 <b>Daily Current Affairs — {today.strftime('%d %B %Y')}</b>",
             "Defence &amp; NDA-focused updates — important points with source links.", ""]
    for i, it in enumerate(chosen, 1):
        lines.append(f"<b>{i}. {html.escape(it['title'])}</b>")
        pts = sentences(it["desc"]) or [it["desc"][:280]]
        for p in pts:
            lines.append(html.escape(p))
        domain = re.sub(r"^https?://(www\.)?", "", it["link"]).split("/")[0]
        lines.append(f"Source: <a href=\"{html.escape(it['link'], quote=True)}\">{html.escape(domain)}</a>")
        lines.append("")
    text = "\n".join(lines).strip()
    out_html = os.path.join(BASE, "current_affairs_auto.html")
    open(out_html, "w", encoding="utf-8").write(text)
    print(f"Selected {len(chosen)} items -> {out_html}")
    if dry:
        print("----- DRY RUN OUTPUT -----")
        print(text[:4000])
        return
    _marker = f"Daily Current Affairs \u2014 {today.strftime('%d %B %Y')}"
    if already_posted(_marker):
        print(f"SKIP: aaj ki Current Affairs post pehle se channel par hai ({_marker})", flush=True)
        return
    r = subprocess.run([sys.executable, "telegram_bot_post.py", "--news-html", out_html], cwd=BASE)
    if r.returncode != 0:
        raise SystemExit(f"Post fail (exit {r.returncode})")
    print("✅ Current Affairs posted")

if __name__ == "__main__":
    main()
