#!/usr/bin/env python3
"""Tes logika mode link nftoken bot Netflix (tanpa Telegram)."""
import os, sys, types
os.environ.setdefault("BOT_TOKEN", "test")
os.environ.setdefault("ADMIN_ID", "1")
# stub flask + telegram (logika inti tidak memakainya)
flask = types.ModuleType("flask")
class _Flask:
    def __init__(self, *a, **k):
        pass
    def get(self, *a, **k):
        return lambda f: f
    def run(self, *a, **k):
        pass
flask.Flask = _Flask
sys.modules["flask"] = flask
tg = types.ModuleType("telegram")
tg.Update = object
sys.modules["telegram"] = tg
tge = types.ModuleType("telegram.ext")
for n in ("Application", "CommandHandler", "MessageHandler", "filters"):
    setattr(tge, n, object)
class _CT:
    DEFAULT_TYPE = object
tge.ContextTypes = _CT
sys.modules["telegram.ext"] = tge
sys.path.insert(0, os.path.expanduser("~/workspace/netflix-cookie-bot"))
import bot

L1 = "https://netflix.com/?nftoken=AAA"
L2 = "https://www.netflix.com/?nftoken=BBB"

links = []
bot.add_link(links, L1)
bot.add_link(links, "  " + L2 + "  ")  # spasi dipotong
assert links == [L1, L2], links

# link tidak valid ditolak
for bad in ["https://example.com/?nftoken=X", "https://netflix.com/", "", "halo"]:
    try:
        bot.add_link(links, bad)
        raise AssertionError(f"harusnya ditolak: {bad!r}")
    except ValueError:
        pass
# duplikat ditolak
try:
    bot.add_link(links, L1)
    raise AssertionError("duplikat harusnya ditolak")
except ValueError:
    pass
assert len(links) == 2

# klaim: stok berkurang, usage naik, limit harian berlaku
usage = {}
got = bot.claim_link(111, links, usage, today="2026-12-12")
assert got in (L1, L2) and len(links) == 1 and usage["111"]["2026-12-12"] == 1
# user sama klaim lagi hari sama -> None (limit), stok tidak berkurang
assert bot.claim_link(111, links, usage, today="2026-12-12") is None
assert len(links) == 1
# limit SAMA dengan /cookie: user 111 juga tidak bisa klaim cookie hari ini
cookies = [{"name": "NetflixId", "value": "x"}]
assert bot.claim_cookie(111, cookies, usage, today="2026-12-12") is None
assert len(cookies) == 1
# user lain bisa klaim link terakhir
got2 = bot.claim_link(222, links, usage, today="2026-12-12")
assert got2 in (L1, L2) and got2 != got and len(links) == 0
# stok kosong -> None
assert bot.claim_link(333, links, usage, today="2026-12-12") is None
# besok limit reset
links2 = [L1]
assert bot.claim_link(111, links2, usage, today="2026-12-13") == L1

print("SEMUA TES LULUS: add_link validasi+duplikat, claim pop+usage, limit harian bareng /cookie, stok kosong, reset besok")
