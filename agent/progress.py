"""Opt-in read-only progress tracker (--task progress).

Collects three high-value account progress snapshots into CLI summary & scratch/reports/:
1. Rencana Bertahap (Stage Plan): current phase, completed ratio (X/Y), phase reward preview.
2. Komisi -> Pengembangan Bisnis: unlock quests (Hilbert's Hotel, Package Locator, Misi Bounty).
3. Agenda -> Eksperimen Pikiran: Brainstorm reset timer & Ongoing Project star progress.

Strictly 100% read-only: NEVER clicks 'Pergi', 'Klaim', 'Batalkan Pelacakan', or spending actions.
"""
from __future__ import annotations

import re
import time
from typing import Any, Optional

import cv2
import numpy as np
from maa.custom_action import CustomAction

from .device import LOCAL_RESOURCE_DIR
from .logger import RunLogger
from .privacy import mask_uid_region

HOME_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "ui_home_icon.png"
CLOSE_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "ui_close_star.png"
HUD_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "hud_attack_core.png"

KNOWN_BIZ_QUESTS = ("Hilbert's Hotel", "Package Locator", "Langkah Pertama Menjadi", "Misi Bounty")


def parse_stage_plan(texts: list[str]) -> str:
    """Summarize Rencana Bertahap OCR lines into a concise phase string."""
    joined = " ".join(texts)
    m_phase = re.search(r"(?i)fase\s*(\d+)", joined)
    m_prog = re.search(r"\b(\d+\s*/\s*\d+)\b", joined)
    phase = f"Fase {m_phase.group(1)}" if m_phase else "Fase ?"
    prog = m_prog.group(1).replace(" ", "") if m_prog else "?"
    # Match standalone '100' reward token only (ignore '1000', '100%', '50/100', '100hr').
    has_100 = bool(re.search(r"(?<![\d/])100(?![\d/%a-zA-Z])", joined))
    rew = " (+100 Crystal)" if has_100 else ""
    return f"{phase} {prog}{rew}"


def parse_business_dev(texts: list[str]) -> str:
    """Extract unlocked/pending business-development quests from Komisi OCR lines."""
    joined = " ".join(texts)
    found = [q for q in KNOWN_BIZ_QUESTS if q.lower() in joined.lower()]
    if found:
        return " | ".join(found)
    return "tidak terdeteksi"


def parse_brainstorm(texts: list[str]) -> str:
    """Extract Brainstorm reset timer & Ongoing Project stars from Eksperimen Pikiran OCR."""
    joined = " ".join(texts)
    m_timer = re.search(r"(\d+\s*hr\s*\d+\s*[ji])", joined, re.I)
    timer = m_timer.group(1).replace(" ", "").lower().replace("i", "j") if m_timer else "locked/?"
    norm = re.sub(r"[Zz]", "2", joined)
    stars = re.findall(r"(?<!\d)(\d{1,2})\s*[\/|1lI]\s*(21|30)\b", norm)
    # Fallback for '*121' / '121' missing leading '0/' on Brainstorm row
    star_parts = [f"{a}/{b}" for a, b in stars[:2]]
    if not any(b == "21" for _, b in stars) and re.search(r"\b1?21\b", norm):
        star_parts.insert(0, "0/21")
    gated = " (perlu Hipotesis 10)" if "hipotesis 10" in joined.lower() else ""
    return f"Brainstorm {timer}, stars={','.join(star_parts) or '?'}{gated}"


def _ocr_texts(context: Any, img: np.ndarray, roi: Optional[list[int]] = None) -> list[str]:
    cfg: dict[str, Any] = {"recognition": "OCR"}
    if roi:
        cfg["roi"] = roi
    d = context.run_recognition("OCR", mask_uid_region(img, True), {"OCR": cfg})
    return [getattr(it, "text", "").strip() for it in (getattr(d, "all_results", None) or []) if getattr(it, "text", "").strip()]


def _match_tmpl(img: np.ndarray, tmpl: Optional[np.ndarray], roi: tuple[int, int, int, int]) -> float:
    if img is None or tmpl is None:
        return 0.0
    x, y, w, h = roi
    crop = img[y : y + h, x : x + w]
    if crop.shape[0] < tmpl.shape[0] or crop.shape[1] < tmpl.shape[1]:
        return 0.0
    return float(cv2.minMaxLoc(cv2.matchTemplate(crop, tmpl, cv2.TM_CCOEFF_NORMED))[1])


class ProgressTrackerAction(CustomAction):
    """Read-only collector for Rencana Bertahap, Komisi -> Pengembangan Bisnis, & Eksperimen Pikiran."""

    def __init__(self, logger: RunLogger, metrics: Optional[dict[str, str]] = None) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics if metrics is not None else {}

    def _go_home(self, ctrl: Any, home_t: Optional[np.ndarray], hud_t: Optional[np.ndarray]) -> bool:
        for _ in range(4):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                continue
            if _match_tmpl(img, hud_t, (960, 490, 110, 100)) >= 0.72:
                return True
            if _match_tmpl(img, home_t, (1090, 10, 65, 65)) >= 0.72:
                ctrl.post_click(1124, 39).wait()
                time.sleep(1.8)
                continue
            ctrl.post_click(1184, 39).wait()
            time.sleep(1.6)
        return _match_tmpl(ctrl.post_screencap().wait().get(), hud_t, (960, 490, 110, 100)) >= 0.72

    def _open_menu_p1(self, ctrl: Any, home_t: Optional[np.ndarray], hud_t: Optional[np.ndarray]) -> bool:
        if not self._go_home(ctrl, home_t, hud_t):
            return False
        ctrl.post_click(1190, 44).wait()
        time.sleep(2.2)
        return True

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        home_t = cv2.imread(str(HOME_TMPL_PATH), cv2.IMREAD_COLOR)
        hud_t = cv2.imread(str(HUD_TMPL_PATH), cv2.IMREAD_COLOR)

        parts: list[str] = []

        # 1. Rencana Bertahap (Menu P1 -> (488, 378))
        if self._open_menu_p1(ctrl, home_t, hud_t):
            ctrl.post_click(488, 378).wait()
            time.sleep(3.2)
            img = ctrl.post_screencap().wait().get()
            if img is not None:
                sp_txt = parse_stage_plan(_ocr_texts(context, img, [90, 20, 960, 170]))
                self.logger.ocr(f"Rencana Bertahap: {sp_txt}")
                parts.append(sp_txt)

        # 2. Komisi -> Pengembangan Bisnis (Menu P1 -> (398, 392))
        if self._open_menu_p1(ctrl, home_t, hud_t):
            ctrl.post_click(398, 392).wait()
            time.sleep(3.0)
            img = ctrl.post_screencap().wait().get()
            if img is not None:
                bz_txt = parse_business_dev(_ocr_texts(context, img, [110, 250, 430, 420]))
                self.logger.ocr(f"Pengembangan Bisnis: {bz_txt}")
                parts.append(f"Bisnis=[{bz_txt}]")

        # 3. Agenda -> Eksperimen Pikiran (Menu P1 -> (305, 290) -> (625, 113))
        if self._open_menu_p1(ctrl, home_t, hud_t):
            ctrl.post_click(305, 290).wait()
            time.sleep(3.0)
            ctrl.post_click(625, 113).wait()
            time.sleep(2.8)
            img = ctrl.post_screencap().wait().get()
            if img is not None:
                br_txt = parse_brainstorm(_ocr_texts(context, img, [260, 100, 720, 420]))
                self.logger.ocr(f"Eksperimen Pikiran: {br_txt}")
                parts.append(br_txt)

        self._go_home(ctrl, home_t, hud_t)
        self.metrics["progress_summary"] = " ; ".join(parts) if parts else "gagal membaca"
        self.logger.done(f"Progress Tracker selesai: {self.metrics['progress_summary']}")
        return bool(parts)
