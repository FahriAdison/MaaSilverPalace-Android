"""Opt-in 100% read-only audit for Talent (Equestrian Skill) & Pola Tempur (--task audit).

Checks:
1. Agenda -> Pola Tempur: counts visible unclaimed '10 Crystal' reward rows in both
   'Pelatihan Dasar' (0..5) and 'Pelatihan Khusus' (0..5), up to 100 Crystal total.
2. Menu P1 -> Talent: detects the 'Equestrian Skill' red notification dot ([290,195,45,45]).

Strictly read-only: NEVER clicks 'Pergi', NEVER upgrades talents, NEVER touches Revelation.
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
from .safety import SAFE_OVERWORLD_SHORTCUTS, is_forbidden_hud_tap

HOME_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "ui_home_icon.png"
HUD_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "hud_attack_core.png"

EQUESTRIAN_DOT_ROI = (290, 195, 45, 45)
POLA_REWARD_ROI = [980, 150, 105, 490]


def has_equestrian_red_dot(img: np.ndarray) -> bool:
    """Return True if a compact circular red dot sits on Talent -> Equestrian Skill."""
    if img is None or img.size == 0:
        return False
    x, y, w, h = EQUESTRIAN_DOT_ROI
    crop = img[y : y + h, x : x + w]
    if crop.size == 0:
        return False
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = (
        ((hsv[:, :, 0] <= 12) | (hsv[:, :, 0] >= 168))
        & (hsv[:, :, 1] >= 150)
        & (hsv[:, :, 2] >= 150)
    ).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in cnts:
        area = cv2.contourArea(c)
        if 25.0 <= area <= 220.0:
            _bx, _by, bw, bh = cv2.boundingRect(c)
            if 7 <= bw <= 22 and 7 <= bh <= 22:
                return True
    return False


def count_pola_ten_crystal_rows(ocr_items: list[tuple[list[int], str]]) -> int:
    """Count distinct Pola Tempur rows showing an unclaimed '10' (or '10 Crystal') badge."""
    ys: list[int] = []
    for box, txt in ocr_items:
        clean = txt.strip()
        if not re.fullmatch(r"1[0O](?:\s*(?:crystal|kristal))?", clean, flags=re.IGNORECASE):
            continue
        cy = box[1] + (box[3] // 2 if len(box) >= 4 else 0)
        if all(abs(cy - prev) >= 50 for prev in ys):
            ys.append(cy)
    return min(5, len(ys))


def _ocr_items(context: Any, img: np.ndarray, roi: list[int]) -> list[tuple[list[int], str]]:
    d = context.run_recognition("OCR", mask_uid_region(img, True), {"OCR": {"recognition": "OCR", "roi": roi}})
    return [
        ([int(v) for v in it.box], getattr(it, "text", "").strip())
        for it in (getattr(d, "all_results", None) or [])
        if getattr(it, "text", "").strip()
    ]


def _match_tmpl(img: Optional[np.ndarray], tmpl: Optional[np.ndarray], roi: tuple[int, int, int, int]) -> float:
    if img is None or tmpl is None:
        return 0.0
    x, y, w, h = roi
    crop = img[y : y + h, x : x + w]
    if crop.shape[0] < tmpl.shape[0] or crop.shape[1] < tmpl.shape[1]:
        return 0.0
    return float(cv2.minMaxLoc(cv2.matchTemplate(crop, tmpl, cv2.TM_CCOEFF_NORMED))[1])


class AuditTalentPolaAction(CustomAction):
    """Read-only audit of Pola Tempur (100-Crystal checklist) and Talent Equestrian Skill."""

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

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        home_t = cv2.imread(str(HOME_TMPL_PATH), cv2.IMREAD_COLOR)
        hud_t = cv2.imread(str(HUD_TMPL_PATH), cv2.IMREAD_COLOR)

        if not self._go_home(ctrl, home_t, hud_t):
            return False

        # 1. O(1) HUD jump to Agenda (strictly outside Revelation block box!)
        ax, ay = SAFE_OVERWORLD_SHORTCUTS["agenda"]
        if is_forbidden_hud_tap(ax, ay):
            self.logger.error("Safety guard menolak klik zona Revelation")
            return False
        ctrl.post_click(ax, ay).wait()
        time.sleep(2.4)
        # Switch to Pola Tempur tab (870, 113)
        ctrl.post_click(870, 113).wait()
        time.sleep(2.2)

        ctrl.post_click(160, 190).wait()
        time.sleep(1.5)
        img_d = ctrl.post_screencap().wait().get()
        dasar_cnt = count_pola_ten_crystal_rows(_ocr_items(context, img_d, POLA_REWARD_ROI)) if img_d is not None else 0

        ctrl.post_click(160, 275).wait()
        time.sleep(1.5)
        img_k = ctrl.post_screencap().wait().get()
        khusus_cnt = count_pola_ten_crystal_rows(_ocr_items(context, img_k, POLA_REWARD_ROI)) if img_k is not None else 0

        total_crystal = (dasar_cnt + khusus_cnt) * 10
        self.logger.ocr(f"Pola Tempur tersisa: Dasar={dasar_cnt}/5, Khusus={khusus_cnt}/5 ({total_crystal} Crystal)")

        # 2. Return Home -> Menu P1 -> Talent (878, 392)
        eq_status = "unknown"
        if self._go_home(ctrl, home_t, hud_t):
            mx, my = SAFE_OVERWORLD_SHORTCUTS["menu"]
            ctrl.post_click(mx, my).wait()
            time.sleep(2.2)
            ctrl.post_click(878, 392).wait()
            time.sleep(3.2)
            img_t = ctrl.post_screencap().wait().get()
            if img_t is not None:
                dot = has_equestrian_red_dot(img_t)
                eq_pts = " ".join(t for _, t in _ocr_items(context, img_t, [335, 170, 80, 60]))
                eq_status = f"red_dot={'ya' if dot else 'tidak'}" + (f" (lv/poin={eq_pts})" if eq_pts else "")
                self.logger.ocr(f"Talent Equestrian Skill: {eq_status}")

        self._go_home(ctrl, home_t, hud_t)
        self.metrics["audit_summary"] = (
            f"Pola Dasar={dasar_cnt}/5, Khusus={khusus_cnt}/5 ({total_crystal} Crystal); Equestrian {eq_status}"
        )
        self.logger.done(f"Audit selesai: {self.metrics['audit_summary']}")
        return True
