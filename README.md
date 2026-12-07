# Bot Bagi Cookie Netflix (akun sendiri)

Bot Telegram yang cara kerjanya sama kayak bot FriendsHouse yang bos lihat:
bagi-bagi **session cookie** akun Netflix, 1 cookie per user per hari.
Yang nerima tinggal import cookie ke browser → langsung login tanpa password.

## Yang bot ini lakukan

- `/cookie` — user ambil 1 cookie acak dari stok, maks 1x/hari (diatur `DAILY_LIMIT`)
- `/tambah` — admin (bos) masukin cookie baru, paste JSON atau kirim file `.json`
- `/stok` — admin cek sisa stok
- `/bantuan` — cara import cookie buat user
- Health endpoint `/` — buat diping UptimeRobot biar hosting gratis nggak tidur

## Yang bot ini TIDAK lakukan (jujur)

- **Tidak bisa bikin akun Premium sendiri.** Stok cookie harus dari akun Netflix
  berbayar yang bos pegang. Bot cuma pembagi stok, kayak yang bos tanya tadi.
- **Tidak generate kode TV / login link otomatis.** Itu butuh sesi Netflix yang
  login — bikin manual dari browser, kalau mau ditambahin nanti.
- **Bukan cookie curian.** Jangan masukin cookie akun orang lain. Cookie yang
  diambil tanpa izin itu sesi login orang — korbannya kena malware/phishing.
  Bot ini cuma buat akun Netflix bos sendiri.
- Berbagi akun begini **melanggar ToS Netflix**: akun bisa dicabut, semua sesi
  bisa di-logout pemiliknya kapan aja. Makanya stok gampang mati dan akunnya
  beda-beda terus — sama kayak yang bos lihat di FriendsHouse.

## Cara pasang (gratis, tanpa VPS)

### 1. Bikin bot Telegram (2 menit, dari HP)

1. Chat `@BotFather` di Telegram → `/newbot` → kasih nama → dapat **token**.
2. Chat `@userinfobot` → dapat **ID Telegram bos** (buat `ADMIN_ID`).

### 2. Deploy ke Render gratis (bukan VPS)

1. Upload folder ini ke repo GitHub (privat juga boleh).
2. Buka [dashboard.render.com](https://dashboard.render.com) → New → Web Service →
   pilih repo ini. Render baca `render.yaml` otomatis.
3. Isi Environment Variables: `BOT_TOKEN` (dari BotFather), `ADMIN_ID` (dari atas).
4. Deploy. Bot langsung jalan.

Render gratis itu **managed platform, bukan VPS** — bos cuma upload kode,
servernya diurus Render. Bedanya sama VPS: di VPS bos sewa server virtual
terus ngatur OS-nya sendiri.

### 3. Biar nggak tidur

Render gratis tidur kalau 15 menit nggak ada yang buka. Akalin pakai
[UptimeRobot](https://uptimerobot.com) gratis: monitor HTTP ke URL Render
bot (`https://namabot.onrender.com/`) tiap 5 menit. Bot ini punya endpoint
`/` yang jawab `ok` khusus buat diping.

Alternatif kalau mau yang paling stabil: VPS murah ~Rp30–80 ribu/bulan
(DigitalOcean / Oracle Cloud gratis). Yang gratisan sering mati-mati.

### 4. Isi stok cookie (dari akun Netflix bos sendiri)

1. Login Netflix di browser (Chrome/Firefox).
2. Install extension **Cookie-Editor**.
3. Di netflix.com, klik extension → Export → copy JSON-nya.
4. Chat bot → `/tambah` → paste JSON / kirim file `.json`.
5. Cek `/stok`.

### 5. Coba sebagai user

Chat bot → `/cookie` → bot kirim file `netflix-cookie.json` → import lewat
Cookie-Editor di netflix.com → refresh → langsung login. Kalau malah balik
ke halaman login, cookienya udah mati.

## File

| File | Isi |
|---|---|
| `bot.py` | Semua logika bot (python-telegram-bot + Flask health endpoint) |
| `requirements.txt` | `python-telegram-bot`, `Flask` |
| `render.yaml` | Deploy otomatis di Render |
| `.env.example` | Contoh isi environment variable |

## Tes lokal

```bash
pip install -r requirements.txt
python -m py_compile bot.py
BOT_TOKEN=xxx ADMIN_ID=123 python bot.py
```

Logika bagi cookie (`can_claim` / `claim_cookie` / `add_cookie`) sudah dites:
limit 1/hari per user ditegakkan, stok kosong → balasan kosong, cookie
tanpa field `name`/`value` ditolak.
