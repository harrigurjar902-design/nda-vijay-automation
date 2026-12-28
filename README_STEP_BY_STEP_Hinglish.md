# 🚀 HOSTING STEP-BY-STEP (sirf EK BAAR karna hai)

Tension mat lo — har step simple hai. Atko to screenshot yahan bhej dena, main bata dunga.
**3 cheezein sirf tumhe karni hain** (account/security wali) — baaki sab ready hai is kit me.

---

## STEP 1 — GitHub account banao (2 minute)
1. https://github.com kholo → **Sign up** → email + password + username daalo.
2. Email par verification code ayega, daal do. Ho gaya = account ready.

## STEP 2 — Telegram API ki chaabi lo (2 minute)
1. https://my.telegram.org/apps kholo → apna mobile number (+91 ke saath) daalo → OTP ayega Telegram app me, daal do.
2. **Create new application** → App title: `NDA Vijay Auto`, Short name: `ndavijayauto` → Create.
3. Jo **api_id** aur **api_hash** dikhe — kahin note kar lo (STEP 5 me lagega).

## STEP 3 — Bot ka NAYA token lo (1 minute)
Purana token chat me share ho gaya tha, isliye naya banao:
1. Telegram me **@BotFather** ko message: `/revoke` → apna bot chuno → naya token milega.
2. Token copy karke kahin note kar lo. **Chat me mat bhejna.**

## STEP 4 — EK BAAR Telegram login (session string banana)
Is kit ki `login_telegram_once.py` file chalao — **apne laptop/PC par** (phone par Termux se bhi hoga):
```
pip install telethon
python3 login_telegram_once.py
```
- api_id / api_hash puchega → STEP 2 wale daalo.
- Phone number puchega → OTP Telegram app me ayega → code daalo. (2FA on hai to password bhi.)
- Aakhir me ek **lambi SESSION STRING** print hogi → copy karke note me rakho.
  ⚠️ Ye tumhare account ki chaabi hai — **is chat me kabhi mat bhejna**, seedha STEP 6 wale secret me daalna.

## STEP 5 — GitHub repo banao + ye kit upload karo (5 minute)
1. GitHub par **+ → New repository** → naam: `nda-vijay-automation` → **Public** → Create.
2. Is kit ka ZIP download karke extract karo. Repo page par **Add file → Upload files** →
   extract ke baad andar jo saari files/folders dikhengi un sab ko select karke drag-upload kar do —
   dhyaan do: `.github` folder repo ke ROOT par jana chahiye, kisi aur folder ke andar nahi.
   Final path aisa dikhna chahiye: `.github/workflows/daily.yml`
3. **`.env` file kabhi upload mat karna** (is kit me hai hi nahi — secrets STEP 6 se jayenge).

## STEP 6 — Secrets daalo (2 minute)
Repo page → **Settings → Secrets and variables → Actions → New repository secret** — ye 5 banao:
| Name | Value |
|---|---|
| `BOT_TOKEN` | STEP 3 wala naya token |
| `CHANNEL_ID` | `-1004355959031` |
| `TG_API_ID` | STEP 2 wala api_id |
| `TG_API_HASH` | STEP 2 wala api_hash |
| `TG_SESSION` | STEP 4 wali lambi session string |

## STEP 7 — Test chalao (1 baar)
1. Repo page → **Actions** tab → **Daily NDA Vijay Abhiyan** → **Run workflow** button.
2. 2–3 minute me dono jobs (Vocab + Editorial) chalengi aur channel par post aayega.
   ⚠️ Manual run se us din ka post turant hoga — test ke liye sahi hai, roz roz mat chalana (duplicate hoga).
3. Koi error aaye to Actions page ka screenshot yahan bhej do — main fix bata dunga.

## Uske baad — roz auto chalega ✅
- **07:00 IST** — Daily Vocabulary poster (TargetSSB pichle din ki words, date aaj ki)
- **11:00 IST** — Barracks Buddy editorial download → rebrand → Editorial + Vocabulary PDF post
- GitHub kabhi kabhi schedule me 15–30 min late kar sakta hai (free service hai) — normal hai.

## Dhyaan dene wali cheezein
- Session expire ho jaye (kabhi kabhi Telegram purana session hata deta hai) to STEP 4 dobara karke
  naya session string secret me update kar do.
- Current Affairs (8:00 wala) abhi is kit me auto nahi hai — uske liye main daily research karke dunga;
  RSS auto-version baad me add karenge.
- Bot ko channel me **Admin** rehna chahiye, warna post fail hoga.
