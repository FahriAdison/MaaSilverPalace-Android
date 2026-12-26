"""Account safety redlines (zero-spend / zero-destructive guardrails)."""
from __future__ import annotations

import re

# Game package & safe default IME on Redfinger CloudPhone
GAME_PACKAGE = "com.elementagames.silverpalace.google"
GAME_ACTIVITY = "com.epicgames.unreal.GameActivity"
GBOARD_IME = "com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME"

# Patterns indicating monetization, gacha, refill, or destructive dialogs (ID + EN + ZH fallback).
# Whenever these appear inside a modal/overlay, automated actions must abort/refuse clicking confirm.
REDLINE_PATTERNS = re.compile(
    r"(?i)("
    r"top\s*up|recharge|beli\s*sekarang|buy\s*now|bayar|payment|pembayaran|"
    r"rp\s*\d|usd\s*\d|\$|€|¥|￥|"
    r"gacha|summon|pull\s*10|pull\s*1|tarik\s*10|tarik\s*1|curtain\s*call|tirai|"
    r"merengkuh\s*gemintang|telur\s*kejutan|sudah\s*mengundi|debut\s*rekan|revelation|"
    r"refill\s*(stamina|energy|free\s*time)|isi\s*ulang\s*(energi|stamina)|"
    r"tambahkan\s*waktu\s*luang|metode\s*penambahan|jadwal\s*kegiatan|"
    r"pulihkan\s*(energi|stamina|vitality)|gunakan\s*(permata|kristal|gem|crystal)|"
    r"salvage|recycle|lebur|hapus\s*(permanen|semua\s*item|karakter)|"
    r"keluar\s*(guild|aliansi|teman)|leave\s*(guild|alliance)|"
    r"beli\s*level|purchase\s*level|unlock\s*(premium|blueprint)|truth.?s\s*blueprint|"
    r"buka\s*beacon\s*of\s*truth|pembelian\s*level|beli\s*jon.?s\s*pizza|"
    r"philosopher.?s\s*stone|batu\s*filsuf|gift\s*center|toko\s*paket"
    r")"
)

# Whitelist / hard-block lists for Peristiwa Kota tabs (Phase 4B + multi-account fix)
SAFE_EVENT_TABS = ("Deduksi 14 Hari", "Login Pembukaan", "Jejak Pertumbuhan")
BLOCKED_EVENT_TABS = re.compile(
    r"(?i)(merengkuh\s*gemintang|telur\s*kejutan|debut\s*rekan|revelation|undian)"
)


def is_blocked_event_tab(texts: list[str]) -> str | None:
    """Return matching blocked tab label inside Peristiwa Kota, if any."""
    for t in texts:
        m = BLOCKED_EVENT_TABS.search(t)
        if m:
            return m.group(0)
    return None


def is_redline_text(texts: list[str]) -> str | None:
    """Return the first matching redline substring if unsafe text is detected."""
    for t in texts:
        m = REDLINE_PATTERNS.search(t)
        if m:
            return m.group(0)
    return None
