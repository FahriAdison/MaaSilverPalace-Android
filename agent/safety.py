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
    r"\btoko\b|argent\s*docks|pertukaran\s*barang\s*unik|transaksi\s*rahasia|"
    r"kado|beri\s*kado|\buraikan\b|"
    r"refill\s*(stamina|energy|free\s*time)|isi\s*ulang\s*(energi|stamina)|"
    r"tambahkan\s*waktu\s*luang|metode\s*penambahan|jadwal\s*kegiatan|"
    r"pulihkan\s*(energi|stamina|vitality)|gunakan\s*(permata|kristal|gem|crystal)|"
    r"salvage|recycle|lebur|bersihkan\s*mail|\bhapus\b|hapus\s*(permanen|semua\s*item|karakter)|"
    r"aliansi\s*detektif|keluar\s*(guild|aliansi|teman)|leave\s*(guild|alliance)|"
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


def is_safe_event_tab(tab_label: str) -> bool:
    """Check BLOCKED_EVENT_TABS first, then require an explicit match in SAFE_EVENT_TABS."""
    if not tab_label or is_blocked_event_tab([tab_label]):
        return False
    low = tab_label.lower()
    return any(safe.lower() in low for safe in SAFE_EVENT_TABS)


# Overworld top-right HUD hard-block around Revelation/Gacha icon (measured center=(909,44), x=891..927).
REVELATION_HUD_BLOCK_BOX = (878, 0, 956, 88)

# Verified safe Overworld top-right shortcuts (1280x720, measured pixel centers).
SAFE_OVERWORLD_SHORTCUTS: dict[str, tuple[int, int]] = {
    "chevron": (768, 44),
    "agenda": (839, 44),
    "rekan": (987, 44),
    "tas": (1055, 44),
    "karakter": (1115, 44),
    "menu": (1189, 44),
}


def is_forbidden_hud_tap(x: int, y: int) -> bool:
    """Return True if an Overworld HUD coordinate falls inside the Revelation/Gacha block zone."""
    x1, y1, x2, y2 = REVELATION_HUD_BLOCK_BOX
    return x1 <= x <= x2 and y1 <= y <= y2


def is_redline_text(texts: list[str]) -> str | None:
    """Return the first matching redline substring if unsafe text is detected."""
    for t in texts:
        m = REDLINE_PATTERNS.search(t)
        if m:
            return m.group(0)
    return None
