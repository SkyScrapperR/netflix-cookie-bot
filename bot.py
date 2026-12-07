"""
Bot Telegram bagi-bagi cookie Netflix — KHUSUS akun sendiri.

Cara kerja (sama kayak bot FriendsHouse yang bos lihat):
  1. Bos login Netflix di browser sendiri.
  2. Export session cookie pakai extension Cookie-Editor / EditThisCookie.
  3. Cookie dimasukkan ke bot lewat /tambah (cuma admin).
  4. User lain /cookie -> bot kasih 1 cookie acak dari stok, maks 1x/hari.
     Yang nerima tinggal import cookie itu ke browsernya, langsung login
     tanpa password.

BATASAN JUJUR:
  - Bot ini cuma pembagi stok. Dia TIDAK bisa bikin akun Premium sendiri.
  - Cookie dari akun bos sendiri. Jangan masukin cookie akun orang lain.
  - Berbagi akun kayak gini melanggar ToS Netflix: akun bisa dicabut /
    semua sesi bisa di-logout pemiliknya kapan aja. Makanya stok gampang mati.
  - Bot TIDAK generate kode TV / login link otomatis — itu butuh sesi
    Netflix yang login. Kalau mau, tambahin manual lewat /tambahtv.

Jalanin:  python bot.py   (butuh BOT_TOKEN + ADMIN_ID di environment)
"""
import json
import logging
import os
import random
import threading
from datetime import date
from pathlib import Path

from flask import Flask
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("netflix-cookie-bot")

DATA_DIR = Path(os.environ.get("DATA_DIR", "."))
COOKIES_FILE = DATA_DIR / "cookies.json"
USAGE_FILE = DATA_DIR / "usage.json"
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "1"))

ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))  # ID Telegram bos
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")


# ---------- penyimpanan (JSON biasa, cukup buat bot kecil) ----------

def _load(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _save(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def load_cookies() -> list:
    return _load(COOKIES_FILE, [])


def load_usage() -> dict:
    return _load(USAGE_FILE, {})


# ---------- logika inti (bisa dites tanpa Telegram) ----------

def can_claim(user_id: int, usage: dict, today: str | None = None) -> bool:
    """Boleh ambil cookie hari ini? Maks DAILY_LIMIT per user per hari."""
    today = today or date.today().isoformat()
    return usage.get(str(user_id), {}).get(today, 0) < DAILY_LIMIT


def claim_cookie(user_id: int, cookies: list, usage: dict,
                 today: str | None = None) -> dict | None:
    """Ambil 1 cookie acak dari stok. Cookie yang diklaim DIHAPUS dari stok
    (stok habis-pakai: satu cookie hanya untuk satu user) dan pemanggil wajib
    menyimpan ulang file cookies setelah klaim. Return None kalau stok
    kosong / limit habis."""
    today = today or date.today().isoformat()
    if not cookies or not can_claim(user_id, usage, today):
        return None
    cookie = cookies.pop(random.randrange(len(cookies)))
    entry = usage.setdefault(str(user_id), {})
    entry[today] = entry.get(today, 0) + 1
    return cookie


def add_cookie(cookies: list, cookie: dict) -> list:
    """Tambah 1 cookie ke stok. Cookie wajib dict (hasil export Cookie-Editor)."""
    if not isinstance(cookie, dict) or "name" not in cookie or "value" not in cookie:
        raise ValueError("cookie harus JSON object dengan field 'name' dan 'value'")
    cookie = dict(cookie)
    cookie.setdefault("domain", ".netflix.com")
    cookies.append(cookie)
    return cookies


def is_admin(user_id: int) -> bool:
    return ADMIN_ID != 0 and user_id == ADMIN_ID


# ---------- handler Telegram ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Bot bagi cookie Netflix (akun pemilik bot).\n\n"
        "/cookie — ambil 1 cookie, maks 1x/hari\n"
        "/bantuan — cara import cookie ke browser\n\n"
        "Cookie = sesi login yang udah masuk. Import ke browser, "
        "langsung login tanpa password. Cookie bisa mati kapan aja "
        "kalau pemilik akun cabut sesinya."
    )


async def bantuan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Cara pakai cookie:\n"
        "1. Install extension Cookie-Editor di browser.\n"
        "2. Buka netflix.com, klik extension -> Import, paste isi file cookie.\n"
        "3. Refresh — langsung login.\n\n"
        "Kalau setelah import malah ke halaman login, cookienya udah mati. "
        "Minta lagi besok (limit 1/hari)."
    )


async def cookie(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    cookies = load_cookies()
    usage = load_usage()
    picked = claim_cookie(user_id, cookies, usage)
    if picked is None:
        if not cookies:
            await update.message.reply_text("Stok cookie lagi kosong, coba lagi nanti.")
        else:
            await update.message.reply_text(
                "Limit harian kamu udah habis (1 cookie/hari). Balik lagi besok ya."
            )
        return
    _save(USAGE_FILE, usage)
    _save(COOKIES_FILE, cookies)  # stok berkurang: cookie yang diklaim sudah dihapus
    fname = DATA_DIR / f"cookie-{user_id}.json"
    fname.write_text(json.dumps([picked], indent=2))
    await update.message.reply_document(
        document=fname.open("rb"),
        filename="netflix-cookie.json",
        caption="Ini cookie kamu (1/hari). Import lewat Cookie-Editor di netflix.com.",
    )
    fname.unlink(missing_ok=True)


async def tambah(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin: /tambah lalu paste JSON cookie, atau kirim file .json berisi cookie."""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Perintah ini cuma buat admin.")
        return
    await update.message.reply_text(
        "Kirim JSON cookie-nya (paste teks, atau kirim file .json dari Cookie-Editor)."
    )
    context.user_data["menunggu_cookie"] = True


async def terima_cookie(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.user_data.get("menunggu_cookie"):
        return
    if not is_admin(update.effective_user.id):
        context.user_data["menunggu_cookie"] = False
        return
    try:
        if update.message.document:
            f = await update.message.document.get_file()
            raw = (await f.download_as_bytearray()).decode()
        else:
            raw = update.message.text or ""
        data = json.loads(raw)
        items = data if isinstance(data, list) else [data]
        cookies = load_cookies()
        for item in items:
            add_cookie(cookies, item)
        _save(COOKIES_FILE, cookies)
        context.user_data["menunggu_cookie"] = False
        await update.message.reply_text(
            f"Disimpan {len(items)} cookie. Stok sekarang: {len(cookies)}."
        )
    except (json.JSONDecodeError, ValueError) as e:
        await update.message.reply_text(f"Gagal baca cookie: {e}. Coba kirim ulang.")


async def stok(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Perintah ini cuma buat admin.")
        return
    cookies = load_cookies()
    await update.message.reply_text(f"Stok cookie: {len(cookies)}.")


# ---------- health endpoint (biar Render gratis nggak tidur) ----------

app = Flask(__name__)


@app.get("/")
def health():
    return "ok", 200


def _run_flask() -> None:
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)


def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN belum diisi (lihat .env.example)")
    threading.Thread(target=_run_flask, daemon=True).start()
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("bantuan", bantuan))
    application.add_handler(CommandHandler("cookie", cookie))
    application.add_handler(CommandHandler("tambah", tambah))
    application.add_handler(CommandHandler("stok", stok))
    application.add_handler(
        MessageHandler(filters.TEXT | filters.Document.ALL, terima_cookie)
    )
    log.info("Bot jalan. Polling Telegram...")
    application.run_polling()


if __name__ == "__main__":
    main()
