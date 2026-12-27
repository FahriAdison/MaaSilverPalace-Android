"""Zero-spend Eksplorasi Kota (City Exploration) milestone reward auto-claimer (--task explore).

Iterates all 3 districts on Menu P2 -> Eksplorasi Kota, detects unclaimed sub-area gift badges
via Sobel-edge template matching (immune to bright sky backgrounds), opens each ready sub-area,
claims only bright glowing milestone circles (20%/40%/60%/80%), dismisses the 'Diperoleh' overlay,
and returns cleanly to the overview via Close X (1184, 39) since the detail screen lacks Home.
"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
from maa.custom_action import CustomAction

from .device import LOCAL_RESOURCE_DIR
from .logger import RunLogger
from .privacy import mask_uid_region, save_masked_image
from .safety import is_redline_text

# Calibrated Android 1280x720 coordinates
DISTRICTS: tuple[tuple[str, tuple[int, int]], ...] = (
    ("Morgue Street", (285, 165)),
    ("Four Crowns Street", (285, 315)),
    ("Dayfair Way", (285, 465)),
)

# Right-side 2x3 sub-area grid: (col_click_x, badge_roi_x) and (row_click_cy, badge_roi_y)
SUBAREA_COLS: tuple[tuple[int, int], ...] = (
    (585, 660),
    (842, 916),
)
SUBAREA_ROWS: tuple[tuple[int, int], ...] = (
    (170, 94),
    (333, 257),
    (496, 420),
)
BADGE_ROI_W, BADGE_ROI_H = 50, 46
BADGE_MATCH_THRESHOLD = 0.68
BADGE_TEMPLATE_PATH = LOCAL_RESOURCE_DIR / "image" / "explore_gift_badge.png"

# Detail-screen bottom-left milestone gift circles: 20%, 40%, 60%, 80%
MILESTONE_CENTERS: tuple[tuple[str, int], ...] = (
    ("20%", 204),
    ("40%", 328),
    ("60%", 452),
    ("80%", 576),
)
MILESTONE_CY = 612
DETAIL_CLOSE_BTN = (1184, 39)
OVERLAY_DISMISS_BTN = (640, 600)
HOME_TMPL_PATH = LOCAL_RESOURCE_DIR / "image" / "ui_home_icon.png"
EXPLORE_DEBUG_DIR = LOCAL_RESOURCE_DIR.parent.parent / "scratch" / "explore_kota"


def sobel_magnitude(img: np.ndarray) -> np.ndarray:
    """Return 8-bit Sobel gradient magnitude for background-invariant icon matching."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    sx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    sy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    return np.clip(cv2.magnitude(sx, sy), 0, 255).astype(np.uint8)


def find_ready_subarea_slots(
    img: np.ndarray,
    badge_tmpl: np.ndarray,
    *,
    threshold: float = BADGE_MATCH_THRESHOLD,
) -> list[tuple[int, int, float]]:
    """Return [(col, row, score), ...] for right-grid sub-area cards carrying an unclaimed gift badge."""
    if img is None or badge_tmpl is None or img.size == 0 or badge_tmpl.size == 0:
        return []
    img_h, img_w = img.shape[:2]
    tmpl_edge = sobel_magnitude(badge_tmpl)
    th, tw = tmpl_edge.shape[:2]
    hits: list[tuple[int, int, float]] = []

    for row_idx, (_rcy, ry) in enumerate(SUBAREA_ROWS):
        for col_idx, (_ccx, rx) in enumerate(SUBAREA_COLS):
            if rx + BADGE_ROI_W > img_w or ry + BADGE_ROI_H > img_h:
                continue
            crop = img[ry : ry + BADGE_ROI_H, rx : rx + BADGE_ROI_W]
            if crop.shape[0] < th or crop.shape[1] < tw:
                continue
            res = cv2.matchTemplate(sobel_magnitude(crop), tmpl_edge, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(res)
            score = float(max_val)
            if score >= threshold:
                hits.append((col_idx, row_idx, round(score, 3)))
    return hits


def classify_milestone_state(img: np.ndarray, cx: int, cy: int = MILESTONE_CY) -> str:
    """Classify one detail-screen milestone circle as 'ready', 'claimed', or 'locked'."""
    img_h, img_w = img.shape[:2]
    x1, x2 = max(0, cx - 22), min(img_w, cx + 22)
    y1, y2 = max(0, cy - 24), min(img_h, cy + 24)
    crop = img[y1:y2, x1:x2]
    if crop.size == 0:
        return "locked"

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    bright_frac = float(np.mean(gray >= 180))
    white_frac = float(np.mean((hsv[:, :, 2] >= 200) & (hsv[:, :, 1] <= 80)))
    p90 = float(np.percentile(gray, 90))

    # Live calibration: READY=(bright=0.450, white=0.395, p90=229) vs CLAIMED/LOCKED=(bright<=0.003, white<=0.003, p90<=91)
    if bright_frac >= 0.18 and white_frac >= 0.15 and p90 >= 180.0:
        return "ready"
    if p90 <= 74.0 and float(np.mean(hsv[:, :, 1])) >= 80.0:
        return "claimed"
    return "locked"


def find_ready_milestone_centers(img: np.ndarray) -> list[tuple[str, int, int]]:
    """Return [(label, cx, cy), ...] for all glowing unclaimed milestone gift circles."""
    ready: list[tuple[str, int, int]] = []
    for label, cx in MILESTONE_CENTERS:
        if classify_milestone_state(img, cx, MILESTONE_CY) == "ready":
            ready.append((label, cx, MILESTONE_CY))
    return ready


def _ocr_texts(context: Any, img: np.ndarray, roi: list[int]) -> list[str]:
    safe = mask_uid_region(img, enabled=True)
    detail = context.run_recognition("OCR", safe, {"OCR": {"recognition": "OCR", "roi": roi}})
    return [
        getattr(it, "text", "").strip()
        for it in (getattr(detail, "all_results", None) or [])
        if getattr(it, "text", "").strip()
    ]


def _is_overview_screen(context: Any, img: np.ndarray, home_tmpl: Optional[np.ndarray]) -> bool:
    if home_tmpl is None or img is None:
        return False
    crop = img[10:75, 1090:1155]
    if crop.shape[0] < home_tmpl.shape[0] or crop.shape[1] < home_tmpl.shape[1]:
        return False
    res = cv2.matchTemplate(crop, home_tmpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, _ = cv2.minMaxLoc(res)
    if float(max_val) < 0.72:
        return False
    hdr = " ".join(_ocr_texts(context, img, [80, 15, 220, 55])).lower()
    return "eksplorasi" in hdr


class ExploreClaimAction(CustomAction):
    """Scan all 3 districts in Eksplorasi Kota and claim every ready free milestone reward."""

    def __init__(
        self,
        logger: RunLogger,
        metrics: Optional[dict[str, str]] = None,
        *,
        badge_path: Path = BADGE_TEMPLATE_PATH,
        home_path: Path = HOME_TMPL_PATH,
        mask_uid: bool = True,
    ) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics if metrics is not None else {}
        self.badge_path = badge_path
        self.home_path = home_path
        self.mask_uid = mask_uid

    def _load_templates(self) -> tuple[np.ndarray, Optional[np.ndarray]]:
        badge = cv2.imread(str(self.badge_path), cv2.IMREAD_COLOR)
        if badge is None:
            raise FileNotFoundError(f"Template badge tidak ditemukan: {self.badge_path}")
        home = cv2.imread(str(self.home_path), cv2.IMREAD_COLOR)
        return badge, home

    def _save_debug(self, img: np.ndarray, tag: str) -> None:
        try:
            save_masked_image(EXPLORE_DEBUG_DIR / f"live_{tag}.png", img, mask_uid=self.mask_uid)
        except Exception:
            pass

    def _dismiss_reward_overlay(self, ctrl: Any, context: Any) -> bool:
        for _ in range(3):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                return False
            texts = _ocr_texts(context, img, [380, 130, 520, 560])
            joined = " ".join(texts).lower()
            if is_redline_text(texts):
                self.logger.error("REDLINE terdeteksi di overlay Eksplorasi Kota — berhenti aman")
                return False
            if re.search(r"diperoleh|obtained|tekan\s*area\s*kosong|ketuk\s*ruang\s*kosong|tap\s*blank", joined):
                self.logger.ocr("Menutup overlay hadiah 'Diperoleh' Eksplorasi Kota")
                ctrl.post_click(*OVERLAY_DISMISS_BTN).wait()
                time.sleep(1.4)
                return True
            time.sleep(0.4)
        return False

    def _close_detail_to_overview(self, ctrl: Any, context: Any, home_tmpl: Optional[np.ndarray]) -> bool:
        for _ in range(4):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                continue
            if _is_overview_screen(context, img, home_tmpl):
                return True
            ctrl.post_click(*DETAIL_CLOSE_BTN).wait()
            time.sleep(1.6)
        img = ctrl.post_screencap().wait().get()
        return img is not None and _is_overview_screen(context, img, home_tmpl)

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        badge_tmpl, home_tmpl = self._load_templates()
        claimed_labels: list[str] = []
        visited_slots: set[tuple[str, int, int]] = set()

        for dist_name, (dx, dy) in DISTRICTS:
            self.logger.step(f"Eksplorasi Kota: membuka distrik {dist_name}...")
            ctrl.post_click(dx, dy).wait()
            time.sleep(1.5)
            ov_img = ctrl.post_screencap().wait().get()
            if ov_img is None:
                self.logger.warn(f"Screencap gagal di distrik {dist_name}")
                continue
            if not _is_overview_screen(context, ov_img, home_tmpl):
                self.logger.warn(f"Layar bukan overview Eksplorasi Kota saat cek {dist_name}")
                self._save_debug(ov_img, "unexpected_overview")
                return False

            ready_slots = find_ready_subarea_slots(ov_img, badge_tmpl)
            if not ready_slots:
                self.logger.skip(f"{dist_name}: tidak ada badge hadiah sub-area siap klaim")
                continue

            for col_idx, row_idx, score in ready_slots:
                key = (dist_name, col_idx, row_idx)
                if key in visited_slots:
                    continue
                visited_slots.add(key)

                cx = SUBAREA_COLS[col_idx][0]
                cy = SUBAREA_ROWS[row_idx][0]
                self.logger.match(f"{dist_name} slot ({col_idx},{row_idx}) badge score={score:.3f} -> buka ({cx},{cy})")
                ctrl.post_click(cx, cy).wait()
                time.sleep(2.0)

                det_img = ctrl.post_screencap().wait().get()
                if det_img is None:
                    self._close_detail_to_overview(ctrl, context, home_tmpl)
                    continue

                hdr_texts = _ocr_texts(context, det_img, [40, 80, 340, 80])
                prog_texts = _ocr_texts(context, det_img, [80, 470, 280, 80])
                if is_redline_text(hdr_texts + prog_texts):
                    self.logger.error(f"REDLINE terdeteksi di detail {dist_name} — batal aman")
                    self._close_detail_to_overview(ctrl, context, home_tmpl)
                    return False

                joined_det = " ".join(hdr_texts + prog_texts).lower()
                if "ringkasan" not in joined_det and "progres" not in joined_det:
                    self.logger.warn(f"Bukan layar detail sub-area ({dist_name} slot {col_idx},{row_idx})")
                    self._save_debug(det_img, f"unexpected_detail_{col_idx}_{row_idx}")
                    self._close_detail_to_overview(ctrl, context, home_tmpl)
                    continue

                area_name = next((t for t in prog_texts if not re.search(r"progres|%", t, re.I)), f"{dist_name}[{col_idx},{row_idx}]")
                ready_ms = find_ready_milestone_centers(det_img)
                if not ready_ms:
                    self.logger.skip(f"{area_name}: tidak ada milestone menyala (mungkin >80% atau sudah diklaim)")
                for ms_label, mx, my in ready_ms:
                    self.logger.step(f"Klaim hadiah eksplorasi {area_name} ({ms_label}) di ({mx},{my})...")
                    ctrl.post_click(mx, my).wait()
                    time.sleep(1.5)
                    dismissed = self._dismiss_reward_overlay(ctrl, context)
                    verify_img = ctrl.post_screencap().wait().get()
                    if verify_img is not None and classify_milestone_state(verify_img, mx, my) == "ready":
                        self.logger.warn(f"{area_name} ({ms_label}) masih tampak ready setelah klik")
                    elif dismissed:
                        claimed_labels.append(f"{area_name} {ms_label}")
                        self.logger.done(f"Hadiah diklaim: {area_name} {ms_label}")

                if not self._close_detail_to_overview(ctrl, context, home_tmpl):
                    self.logger.warn("Gagal kembali ke overview Eksplorasi Kota sesudah detail")
                    return False

        if claimed_labels:
            self.metrics["explore_summary"] = f"klaim {len(claimed_labels)} ({', '.join(claimed_labels)})"
        else:
            self.metrics["explore_summary"] = "tidak ada hadiah siap klaim"
        self.logger.done(f"Eksplorasi Kota selesai: {self.metrics['explore_summary']}")
        return True
