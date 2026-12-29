#!/usr/bin/env python3
"""
NDA Vijay ABHIYAN — English App Auto-Publish Job
=================================================
Roz editorial channel par post hone ke BAAD ye script tumhare English app
(https://ndavijayabhiyanenglish.intactlinden256.chatgpt.site) ke token API ko
aaj ki SIRF EK Editorial PDF bhejti hai. App usi ek PDF se editorial + vocabulary
(Hindi meaning ke saath) extract karke validate/fix karke publish karta hai
aur students ko notification bhejta hai. Galti ho to app publish nahi karta,
issues list wapas bhejta hai — wo main dekhkar theek karunga.

Order pakka: pehle channel post (daily_editorial_job), PHIR ye script.

Endpoint (app me banana hai — dekho APP_TOKEN_SETUP_Hinglish.md):
  POST {APP_BASE_URL}/api/daily/publish
  Authorization: Bearer <APP_API_TOKEN>
  multipart: editorial_pdf (.pdf)  [vocab_pdf optional, agar diya to]
  (app ek hi PDF se vocab + Hindi meanings nikalta hai)

Env:
  APP_API_TOKEN   (GitHub secret — token kabhi chat/code me nahi)
  APP_BASE_URL    (optional, default English app URL)

Usage:
  python3 app_publish_job.py --editorial Editorial_2026_12_29_X.pdf --vocab Editorial_Vocabulary_2026_12_29_X.pdf
  python3 app_publish_job.py --editorial a.pdf --vocab b.pdf --dry-run
"""
import argparse, json, os, pathlib, sys, urllib.request, urllib.error, uuid

DEFAULT_BASE = "https://ndavijayabhiyanenglish.intactlinden256.chatgpt.site"


def multipart_body(files):
    """files: dict field_name -> Path. Returns (body_bytes, content_type)."""
    boundary = "----NDAWatchdog" + uuid.uuid4().hex
    parts = []
    for field, path in files.items():
        p = pathlib.Path(path)
        data = p.read_bytes()
        parts.append(f"--{boundary}\r\n".encode())
        parts.append(
            f'Content-Disposition: form-data; name="{field}"; filename="{p.name}"\r\n'.encode())
        parts.append(b"Content-Type: application/pdf\r\n\r\n")
        parts.append(data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--editorial", required=True, help="Aaj ki Editorial PDF ka path")
    ap.add_argument("--vocab", required=False, default=None,
                    help="(Optional) Editorial Vocabulary PDF — app ek hi editorial PDF se vocab nikalta hai, isliye aam taur par NAHI bhejna")
    ap.add_argument("--base-url", default=os.environ.get("APP_BASE_URL", DEFAULT_BASE))
    ap.add_argument("--endpoint", default="/api/daily/publish")
    ap.add_argument("--dry-run", action="store_true", help="Sirf check karo, API call mat karo")
    args = ap.parse_args(argv)

    _checks = [("editorial", args.editorial)] + ([("vocab", args.vocab)] if args.vocab else [])
    for label, fp in _checks:
        if not pathlib.Path(fp).exists():
            print(f"❌ {label} PDF nahi mili: {fp}", flush=True)
            return 2

    token = os.environ.get("APP_API_TOKEN", "").strip()
    if args.dry_run:
        print(f"DRY-RUN: editorial={args.editorial} vocab={args.vocab} "
              f"-> POST {args.base_url.rstrip('/')}{args.endpoint} "
              f"(token {'set hai' if token else 'NAHI hai'})", flush=True)
        return 0
    if not token:
        print("SKIP: APP_API_TOKEN env nahi hai — app publish nahi hoga (channel post par koi affect nahi).",
              flush=True)
        return 0

    _files = {"editorial_pdf": args.editorial}
    if args.vocab:
        _files["vocab_pdf"] = args.vocab
    body, ctype = multipart_body(_files)
    req = urllib.request.Request(
        args.base_url.rstrip("/") + args.endpoint, data=body, method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": ctype,
                 "Accept": "application/json", "User-Agent": "nda-vijay-app-publish/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            text = r.read().decode("utf-8", "ignore")
            print(f"✅ App publish response HTTP {r.status}: {text[:400]}", flush=True)
            return 0 if r.status < 300 else 1
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "ignore") if e.fp else ""
        print(f"❌ App publish FAIL HTTP {e.code} {e.reason}: {text[:400]}", flush=True)
        return 1
    except Exception as e:
        print(f"❌ App publish FAIL {type(e).__name__}: {e}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
