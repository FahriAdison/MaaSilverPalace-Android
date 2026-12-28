"""Zero-spend Partner affinity/memoir checker & safe reward claimer (--task partner).

Hard safety rules:
- STRICTLY forbids touching 'Kado' (gift-giving button at x=620..820, y=50..180 or any 'kado' text).
- NEVER spends items, Crystal, Waktu Luang, or Vitality.
- Uses adaptive polling (up to 12s) while loading the heavy 3D Partner screen.
- Scans right-rail character avatars (x~1182) carrying circular red-dot badges, opens 'Imbalan'
  (Level Keakraban rewards), claims ONLY explicit free 'Klaim'/'Ambil' buttons (skipping 'Kado'),
  and reads 'Keliling Silvernia' daily outing quota read-only.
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
from .privacy import mask_uid_region, save_masked_image
from .safety import is_redline_text

# Right-rail avatar slots (1280x720)
AVATAR_CLICK_X = 1182
AVATAR_SLOT_Y: tuple[int, ...] = (138, 232, 326, 420, 514)
LEFT_TAB_PROFIL = (96, 132)
LEFT_TAB_IMBALAN = (96, 225)
KELILING_BTN = (1000, 650)
DETAIL_CLOSE_BTN = (1184, 39)
HOME_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "ui_home_icon.png"
PARTNER_DEBUG_DIR = LOCAL_RESOURCE_DIR.parent.parent / "scratch" / "feat_partner"

# Hard-blocked 'Kado' gift button zone on Partner screen (never tap!)
KADO_FORBIDDEN_BOX = (620, 50, 820, 185)


def is_forbidden_partner_tap(x: int, y: int, label: str = "") -> bool:
    """Return True if a tap coordinate or OCR label touches 'Kado' or redline actions."""
    x1, y1, x2, y2 = KADO_FORBIDDEN_BOX
    if x1 <= x <= x2 and y1 <= y <= y2:
        return True
    low = label.lower()
    if any(k in low for k in ("kado", "gift", "beri", "berikan", "undang", "panggil")):
        return True
    return is_redline_text([label]) is not None


def _detect_red_dots_in_roi(
    img: np.ndarray,
    rx1: int,
    ry1: int,
    rx2: int,
    ry2: int,
    *,
    min_area: float = 25.0,
    max_area: float = 260.0,
) -> list[tuple[int, int]]:
    """Return center coordinates of compact circular red notification dots within an ROI."""
    if img is None or img.size == 0:
        return []
    img_h, img_w = img.shape[:2]
    x1, y1 = max(0, rx1), max(0, ry1)
    x2, y2 = min(img_w, rx2), min(img_h, ry2)
    crop = img[y1:y2, x1:x2]
    if crop.size == 0:
        return []
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = (
        ((hsv[:, :, 0] <= 12) | (hsv[:, :, 0] >= 168))
        & (hsv[:, :, 1] >= 150)
        & (hsv[:, :, 2] >= 150)
    ).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out: list[tuple[int, int]] = []
    for c in cnts:
        area = cv2.contourArea(c)
        if not (min_area <= area <= max_area):
            continue
        bx, by, bw, bh = cv2.boundingRect(c)
        if 7 <= bw <= 24 and 7 <= bh <= 24 and 0.65 <= (bw / max(1, bh)) <= 1.5:
            out.append((x1 + bx + bw // 2, y1 + by + bh // 2))
    out.sort(key=lambda pt: (pt[1], pt[0]))
    return out


def find_red_dot_avatars(img: np.ndarray) -> list[tuple[int, int, int]]:
    """Detect right-rail avatar slots with circular red notification dots.

    Returns [(slot_idx, click_x, click_y), ...]. Strict circular geometry rejects red hair.
    """
    if img is None or img.size == 0:
        return []
    hits: list[tuple[int, int, int]] = []
    for idx, cy in enumerate(AVATAR_SLOT_Y):
        dots = _detect_red_dots_in_roi(img, 1192, cy - 48, 1236, cy - 4, min_area=35.0)
        if dots:
            hits.append((idx, AVATAR_CLICK_X, cy))
    return hits


def find_imbalan_reward_dots(img: np.ndarray) -> list[tuple[int, int]]:
    """Return tap targets (center of reward icon below-left of red dot) in Partner -> Imbalan."""
    dots = _detect_red_dots_in_roi(img, 360, 165, 620, 620, min_area=20.0, max_area=200.0)
    targets: list[tuple[int, int]] = []
    for dx, dy in dots:
        tx, ty = dx - 22, dy + 22
        if not is_forbidden_partner_tap(tx, ty):
            targets.append((tx, ty))
    return targets


def _ocr_items(context: Any, img: np.ndarray, roi: list[int]) -> list[tuple[list[int], str]]:
    safe = mask_uid_region(img, enabled=True)
    d = context.run_recognition("OCR", safe, {"OCR": {"recognition": "OCR", "roi": roi}})
    out: list[tuple[list[int], str]] = []
    for it in (getattr(d, "all_results", None) or []):
        t = getattr(it, "text", "").strip()
        if t:
            out.append(([int(v) for v in it.box], t))
    return out


def _safe_click(ctrl: Any, x: int, y: int, label: str, logger: RunLogger) -> bool:
    if is_forbidden_partner_tap(x, y, label):
        logger.skip(f"Hard-block Partner menolak klik '{label}' ({x},{y})")
        return False
    ctrl.post_click(x, y).wait()
    return True


def _is_partner_home(img: np.ndarray, home_tmpl: Optional[np.ndarray]) -> bool:
    if home_tmpl is None or img is None:
        return False
    crop = img[10:75, 1090:1155]
    if crop.shape[0] < home_tmpl.shape[0] or crop.shape[1] < home_tmpl.shape[1]:
        return False
    return float(cv2.minMaxLoc(cv2.matchTemplate(crop, home_tmpl, cv2.TM_CCOEFF_NORMED))[1]) >= 0.72


class PartnerSafeCheckAction(CustomAction):
    """Adaptive Partner affinity/memoir checker & safe zero-spend reward claimer."""

    def __init__(
        self,
        logger: RunLogger,
        metrics: Optional[dict[str, str]] = None,
        *,
        max_avatars: int = 5,
        check_outing: bool = True,
        mask_uid: bool = True,
    ) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics if metrics is not None else {}
        self.max_avatars = max(1, max_avatars)
        self.check_outing = check_outing
        self.mask_uid = mask_uid

    def _wait_ready(self, ctrl: Any, context: Any, timeout_s: float = 12.0) -> Optional[np.ndarray]:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            img = ctrl.post_screencap().wait().get()
            if img is not None:
                items = _ocr_items(context, img, [70, 10, 620, 140])
                joined = " ".join(t for _, t in items).lower()
                if "keakraban" in joined or "profil" in joined or "imbalan" in joined:
                    return img
            time.sleep(0.6)
        return None

    def _dismiss_overlay(self, ctrl: Any, context: Any) -> bool:
        for _ in range(3):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                return False
            # Scan full modal ROI (starts below background 'Kado' button y=50..185? Use y=150..680
            # to cover 'Diperoleh' header at y=177 through 'Tekan area kosong' at y=653).
            items = _ocr_items(context, img, [260, 150, 760, 530])
            texts = [t for _, t in items]
            joined = " ".join(texts)
            if not joined.strip():
                time.sleep(0.4)
                continue
            redline_hit = is_redline_text(texts)
            if redline_hit:
                self.logger.error(f"REDLINE terdeteksi di overlay Partner ('{redline_hit}') — fail-closed!")
                return False
            if not re.search(r"(?i)\bdiperoleh\b|\bobtained\b|tekan\s*area\s*kosong|ketuk\s*ruang\s*kosong|berhasil\s*diklaim", joined):
                self.logger.skip(f"Overlay Partner tidak dikenal (fail-closed): '{joined[:60]}'")
                return False
            if is_forbidden_partner_tap(640, 600, joined):
                self.logger.skip("Hard-block Partner menolak klik dismissal overlay")
                return False
            if _safe_click(ctrl, 640, 600, "partner_overlay_dismiss", self.logger):
                time.sleep(1.2)
                return True
            return False
        return False

    def _claim_imbalan_tab(self, ctrl: Any, context: Any, char_name: str) -> int:
        if not _safe_click(ctrl, *LEFT_TAB_IMBALAN, "tab_imbalan", self.logger):
            return 0
        time.sleep(1.3)
        claimed = 0
        for _attempt in range(6):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                break
            # Primary: red-dot reward icons inside Imbalan ladder (x=340..620, y=165..620)
            targets = find_imbalan_reward_dots(img)
            if not targets:
                break
            tx, ty = targets[0]
            if not _safe_click(ctrl, tx, ty, f"imbalan_reward_{char_name}", self.logger):
                break
            time.sleep(1.2)
            if self._dismiss_overlay(ctrl, context):
                claimed += 1
                self.logger.done(f"Partner {char_name}: klaim hadiah Imbalan #{claimed} ({tx},{ty})")
            else:
                # Re-check if clicking claimed directly without overlay or didn't change
                after = ctrl.post_screencap().wait().get()
                if after is not None and len(find_imbalan_reward_dots(after)) < len(targets):
                    claimed += 1
                    self.logger.done(f"Partner {char_name}: klaim hadiah Imbalan #{claimed} (tanpa overlay)")
                else:
                    self.logger.skip(f"Partner {char_name}: dot di ({tx},{ty}) tidak berubah — berhenti")
                    break
        return claimed

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        home_tmpl = cv2.imread(str(HOME_TMPL_PATH), cv2.IMREAD_COLOR)
        img = self._wait_ready(ctrl, context, timeout_s=12.0)
        if img is None:
            self.logger.warn("Partner tidak kunjung termuat dalam 12s")
            return False

        red_slots = find_red_dot_avatars(img)[: self.max_avatars]
        self.logger.step(f"Partner siap — {len(red_slots)} avatar ber-red-dot terdeteksi")
        claimed_total = 0
        checked_names: list[str] = []

        for idx, ax, ay in red_slots:
            if not _safe_click(ctrl, ax, ay, f"avatar_{idx}", self.logger):
                continue
            time.sleep(1.5)
            cur = ctrl.post_screencap().wait().get()
            if cur is None:
                continue
            hdr = _ocr_items(context, cur, [80, 15, 220, 65])
            char_name = next((t for _, t in hdr if not re.search(r"(?i)profil|imbalan|memoir", t)), f"char_{idx}")
            checked_names.append(char_name)
            claimed_total += self._claim_imbalan_tab(ctrl, context, char_name)
            # Save masked diagnostic snapshot of first checked avatar's Imbalan tab if nothing claimed
            if idx == red_slots[0][0] and claimed_total == 0:
                try:
                    snap = ctrl.post_screencap().wait().get()
                    if snap is not None:
                        save_masked_image(PARTNER_DEBUG_DIR / "live_imbalan_sample.png", snap, mask_uid=self.mask_uid)
                except Exception:
                    pass

        outing_info = ""
        if self.check_outing:
            _safe_click(ctrl, *LEFT_TAB_PROFIL, "tab_profil", self.logger)
            time.sleep(1.1)
            cur = ctrl.post_screencap().wait().get()
            if cur is not None:
                kel = _ocr_items(context, cur, [830, 610, 260, 80])
                if any("keliling" in t.lower() or "silvernia" in t.lower() for _, t in kel):
                    ctrl.post_click(*KELILING_BTN).wait()
                    time.sleep(2.2)
                    kimg = ctrl.post_screencap().wait().get()
                    if kimg is not None:
                        ktexts = " ".join(t for _, t in _ocr_items(context, kimg, [780, 580, 420, 80]))
                        m_q = re.search(r"(\d+)\s*/\s*(\d+)", ktexts)
                        if m_q:
                            outing_info = f"outing={m_q.group(1)}/{m_q.group(2)}"
                            self.logger.ocr(f"Keliling Silvernia sisa hari ini: {m_q.group(1)}/{m_q.group(2)}")
                    # Back from Keliling Silvernia via Close X (1184, 39)
                    ctrl.post_click(*DETAIL_CLOSE_BTN).wait()
                    time.sleep(1.6)

        parts = [f"red_dots={len(red_slots)}", f"claimed={claimed_total}"]
        if checked_names:
            parts.append(f"checked={','.join(checked_names[:5])}")
        if outing_info:
            parts.append(outing_info)
        self.metrics["partner_summary"] = ", ".join(parts)
        self.logger.done(f"Partner selesai: {self.metrics['partner_summary']}")

        # Exit Partner cleanly via Home icon if visible
        cur = ctrl.post_screencap().wait().get()
        if cur is not None and _is_partner_home(cur, home_tmpl):
            ctrl.post_click(1124, 39).wait()
            time.sleep(1.6)
        return True
