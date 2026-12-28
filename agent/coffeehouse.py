"""Auto Kedai Kopi (Coffeehouse) 2D solver & session loop for Silver Palace Android (1280x720).

Inspired by ArsvineZhu/MaaSilverPalace (zero-OCR self-template matching, extra ingredients incur
NO penalty, opt-in Waktu Luang guard). Calibrated on Android v1.0.0.41 Indonesian UI.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
from maa.custom_action import CustomAction

from .device import PROJECT_ROOT, DeviceTarget
from .logger import RunLogger
from .privacy import save_masked_image
from .safety import is_redline_text

DEBUG_DIR = PROJECT_ROOT / "scratch" / "coffee"

# Calibrated Android 1280x720 coordinates
LOBBY_STAGE_Y = (182, 271, 361, 447, 538, 626)
LOBBY_STAGE_CLICK_X = 168
LOBBY_START_BTN = (1036, 616)
LOBBY_CLOSE_BTN = (1184, 39)
LOBBY_FREETIME_ROI = [1012, 16, 74, 42]  # '74/300' at 1020..1077; stops left of '+' (1090)
LOBBY_COST_ROI = [740, 178, 220, 48]  # covers short ('Panduan Pemula' ~780) and long titles (~900)

# Match UI (right panel x=870..1238, shifted left vs PC)
MATCH_EXIT_DOOR = (84, 36)
MATCH_NEXT_BTN = (1055, 646)
PANEL_HEADER_ROI = [868, 114, 195, 38]
ORDER_COL_X = (945, 1055, 1165)

STEP1_BEAN_Y = 220
STEP1_CUP_Y = 410
STEP2_BASE_Y = 220
STEP2_SYRUP_Y = 405
STEP2_CREAM_Y = 545

ORDER_ROW_Y = (200, 320, 440)
ORDER_SLOT_X = ((178, 234), (248, 304), (318, 374))

# Settlement screen
SETTLEMENT_HEADER_ROI = [420, 125, 440, 70]
SETTLEMENT_COST_ROI = [840, 595, 160, 45]
SETTLEMENT_FREETIME_ROI = [1106, 16, 74, 42]  # '75/300' at 1115..1172; stops left of '+' (1185)
SETTLEMENT_SKIP_EXIT_BTN = (398, 663)  # overlaps both 'Lewati dan Keluar' (225..490) and post-claim 'Keluar' (298..560)
SETTLEMENT_FAIL_EXIT_BTN = (398, 663)
SETTLEMENT_CLAIM_BTN = (921, 664)
OVERLAY_TAP_DISMISS = (630, 560)  # strictly above bottom buttons (Tantang Ulang / Lewati)

# Virtual joystick swipe (verified live via adb shell input swipe)
WALK_SWIPE_ARGS = ("226", "560", "226", "455", "1500")
INTERACT_PROMPT_ROI = [670, 330, 210, 110]


@dataclass
class CoffeeConfig:
    max_runs: int = 3
    stage: int = 0  # 0=highest unlocked ('auto', selaras config.example.json), 1..6 explicit
    skip_reward: bool = False
    match_timeout_s: float = 125.0
    no_progress_timeout_s: float = 28.0


def _ocr_texts(context: Any, img: np.ndarray, roi: list[int]) -> list[str]:
    detail = context.run_recognition("OCR", img, {"OCR": {"recognition": "OCR", "roi": roi}})
    if detail and getattr(detail, "all_results", None):
        return [getattr(it, "text", "").strip() for it in detail.all_results if getattr(it, "text", "").strip()]
    return []


def _ocr_first_box(context: Any, img: np.ndarray, roi: list[int], expected: str) -> Optional[tuple[int, int, int, int]]:
    detail = context.run_recognition(
        "OCR",
        img,
        {"OCR": {"recognition": "OCR", "roi": roi, "expected": expected}},
    )
    best = getattr(detail, "best_result", None) if detail else None
    if best is not None and getattr(best, "box", None):
        bx, by, bw, bh = best.box
        return int(bx), int(by), int(bw), int(bh)
    return None


def parse_free_time(texts: list[str]) -> Optional[tuple[int, int]]:
    joined = " ".join(texts)
    m = re.search(r"(\d{1,3})\s*/\s*(300)", joined)
    if not m:
        m = re.search(r"(\d{1,3})[1Il|](300)\b", joined)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def parse_cost(texts: list[str]) -> Optional[int]:
    joined = " ".join(texts)
    m = re.search(r"\bbiaya\s*:?\s*(\d{1,2})\b", joined, flags=re.IGNORECASE)
    if not m:
        m = re.search(r"(?<![\d/])(\d{1,2})(?![\d/%])", joined)
    if m:
        val = int(m.group(1))
        if 1 <= val <= 40:
            return val
    return None


def is_stage_unlocked(img: np.ndarray, stage_idx: int) -> bool:
    """Lobby left-side card brightness separates unlocked (175-189) vs locked (83-88)."""
    cy = LOBBY_STAGE_Y[stage_idx]
    card = img[cy - 25 : cy + 25, 85:360]
    if card.size == 0:
        return False
    return float(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY).mean()) >= 135.0


def is_next_button_ready(img: np.ndarray) -> bool:
    """'Berikutnya' text ROI [630:658, 1008:1100]: OFF max<=112/p95<=80, ON max~235/p95~147."""
    roi = img[630:658, 1008:1100]
    if roi.size == 0:
        return False
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    return int(gray.max()) >= 170 or float(np.percentile(gray, 95)) >= 115.0


def is_tile_locked(img: np.ndarray, cx: int, cy: int) -> bool:
    """Locked ingredient tiles in Step 2 are dimmed (mean ~21-33) vs unlocked (65-76)."""
    tile = img[max(0, cy - 50) : min(720, cy + 50), max(0, cx - 45) : min(1280, cx + 45)]
    if tile.size == 0:
        return True
    return float(cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY).mean()) < 45.0


def _order_slot_present(img: np.ndarray, row_cy: int, x1: int, x2: int) -> bool:
    patch = img[max(0, row_cy - 30) : min(720, row_cy + 30), x1:x2]
    if patch.size == 0:
        return False
    gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
    sat = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)[:, :, 1]
    return float(gray.std()) >= 28.0 and (float(sat.mean()) >= 28.0 or int(gray.max()) >= 175)


def match_order_to_tiles(
    img: np.ndarray,
    order_crop: np.ndarray,
    tiles: list[tuple[int, int, np.ndarray]],
    *,
    use_color_hist: bool = True,
) -> tuple[int, int, float]:
    """Return (click_x, click_y, score) matching an order icon against ingredient tiles."""
    hsv_t = cv2.cvtColor(order_crop, cv2.COLOR_BGR2HSV)
    mt = ((hsv_t[:, :, 1] > 40) & (hsv_t[:, :, 2] > 40)).astype(np.uint8) * 255
    has_color = use_color_hist and int(mt.sum() // 255) >= 80
    h_t = None
    if has_color:
        h_t = cv2.calcHist([hsv_t], [0, 1], mt, [18, 8], [0, 180, 40, 256])
        cv2.normalize(h_t, h_t)

    best = (tiles[0][0], tiles[0][1], -1.0)
    for cx, cy, tile in tiles:
        tm_best = -1.0
        for scale in (0.75, 0.85, 0.95, 1.0, 1.1, 1.2):
            tw = int(order_crop.shape[1] * scale)
            th = int(order_crop.shape[0] * scale)
            if tw >= tile.shape[1] or th >= tile.shape[0] or tw < 16 or th < 16:
                continue
            resized = cv2.resize(order_crop, (tw, th))
            sc = float(cv2.matchTemplate(tile, resized, cv2.TM_CCOEFF_NORMED).max())
            if sc > tm_best:
                tm_best = sc

        if has_color and h_t is not None:
            hsv_l = cv2.cvtColor(tile, cv2.COLOR_BGR2HSV)
            ml = ((hsv_l[:, :, 1] > 40) & (hsv_l[:, :, 2] > 40)).astype(np.uint8) * 255
            if int(ml.sum() // 255) >= 80:
                h_l = cv2.calcHist([hsv_l], [0, 1], ml, [18, 8], [0, 180, 40, 256])
                cv2.normalize(h_l, h_l)
                corr = float(cv2.compareHist(h_t, h_l, cv2.HISTCMP_CORREL))
                combined = 0.55 * tm_best + 0.45 * corr
            else:
                combined = tm_best
        else:
            combined = tm_best

        if combined > best[2]:
            best = (cx, cy, combined)
    return best


def _save_debug_frame(img: np.ndarray, prefix: str, logger: RunLogger, *, mask_uid: bool = True) -> None:
    try:
        DEBUG_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = DEBUG_DIR / f"{prefix}_{ts}.png"
        save_masked_image(out, img, mask_uid=mask_uid)
        logger.warn(f"Debug frame Kedai Kopi disimpan{' (UID dimask)' if mask_uid else ''}: {out}")
    except Exception as exc:
        logger.warn(f"Gagal simpan debug frame: {exc}")


class CoffeeWalkToCounterAction(CustomAction):
    """Walk forward via adb swipe until 'Kedai Kopi' interact prompt appears, then tap it."""

    def __init__(self, logger: RunLogger, device_target: Optional[DeviceTarget] = None) -> None:
        super().__init__()
        self.logger = logger
        self.device_target = device_target

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        for attempt in range(4):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                return False
            box = _ocr_first_box(context, img, INTERACT_PROMPT_ROI, r"(?i)kedai\s*kopi|coffee")
            if box is not None:
                bx, by, bw, bh = box
                tx, ty = bx + bw // 2, by + bh // 2
                self.logger.match(f"Prompt 'Kedai Kopi' ditemukan di {list(box)} -> tap ({tx},{ty})")
                ctrl.post_click(tx, ty).wait()
                time.sleep(2.4)
                return True
            if self.device_target is None:
                self.logger.warn("device_target tidak tersedia untuk adb joystick swipe")
                return False
            self.logger.step(f"Jalan ke konter Kedai Kopi (percobaan {attempt + 1}/4)...")
            cmd = [
                self.device_target.adb_path,
                "-s",
                self.device_target.serial,
                "shell",
                "input",
                "swipe",
                *WALK_SWIPE_ARGS,
            ]
            subprocess.run(cmd, capture_output=True, text=True, timeout=6, check=False)
            time.sleep(0.8)

        # Final check after 4th swipe
        img = ctrl.post_screencap().wait().get()
        if img is not None:
            box = _ocr_first_box(context, img, INTERACT_PROMPT_ROI, r"(?i)kedai\s*kopi|coffee")
            if box is not None:
                bx, by, bw, bh = box
                ctrl.post_click(bx + bw // 2, by + bh // 2).wait()
                time.sleep(2.4)
                return True
        self.logger.warn("Prompt interaksi 'Kedai Kopi' belum muncul setelah jalan maju")
        return False


# Multi-language EN+ID keywords (inspired by MaaSilverPalace multi-lang vocabulary & SilverCityGambler debounce)
STEP1_KEYWORDS = ("biji", "kopi", "ukuran", "bean", "cup", "size")
STEP2_KEYWORDS = ("bahan", "dasar", "sirop", "krim", "base", "syrup", "cream", "topping")
SETTLEMENT_KEYWORDS = (
    "operasional selesai",
    "operasional gagal",
    "ulasan",
    "operation complete",
    "operation failed",
    "review",
)
LOBBY_TAB_KEYWORDS = ("operasional biasa", "regular operation", "daily operation")


class CoffeeSessionLoopAction(CustomAction):
    """Run up to max_runs safe Kedai Kopi matches using zero-OCR OpenCV self-template matching."""

    def __init__(
        self,
        logger: RunLogger,
        config: Optional[CoffeeConfig] = None,
        metrics: Optional[dict[str, str]] = None,
        *,
        mask_uid: bool = True,
    ) -> None:
        super().__init__()
        self.logger = logger
        self.config = config or CoffeeConfig()
        self.metrics = metrics if metrics is not None else {}
        self.mask_uid = mask_uid

    def _grab(self, ctrl: Any) -> Optional[np.ndarray]:
        job = ctrl.post_screencap().wait()
        return job.get() if job.succeeded else None

    def _check_redline(self, context: Any, img: np.ndarray) -> Optional[str]:
        texts = _ocr_texts(context, img, [240, 120, 800, 520])
        hit = is_redline_text(texts)
        if hit:
            self.logger.error(f"REDLINE terdeteksi di Kedai Kopi: '{hit}' — batal aksi!")
        return hit

    def _select_stage(self, context: Any, ctrl: Any) -> tuple[bool, int, int]:
        """In lobby: read Waktu Luang, pick stage, read cost, verify enough Waktu Luang."""
        img = self._grab(ctrl)
        if img is None:
            return False, 0, 0
        ft_texts = _ocr_texts(context, img, LOBBY_FREETIME_ROI)
        ft_parsed = parse_free_time(ft_texts)
        free_time = ft_parsed[0] if ft_parsed else -1
        if ft_parsed:
            self.metrics.setdefault("waktu_luang_start", f"{ft_parsed[0]}/{ft_parsed[1]}")
            self.metrics["waktu_luang"] = f"{ft_parsed[0]}/{ft_parsed[1]}"
            self.logger.ocr(f"Kedai Kopi Lobby Waktu Luang: {ft_parsed[0]}/{ft_parsed[1]}")
        else:
            self.logger.warn(f"Waktu Luang di lobby tidak terbaca (raw={ft_texts})")

        if self.config.max_runs <= 0:
            self.logger.skip("max_coffee_runs=0 — skip Kedai Kopi")
            return False, free_time, 0

        if self.config.stage > 0:
            idx = min(max(self.config.stage - 1, 0), len(LOBBY_STAGE_Y) - 1)
            if not is_stage_unlocked(img, idx):
                self.logger.warn(f"Stage {self.config.stage} masih terkunci — fallback ke Stage 1")
                idx = 0
        else:
            unlocked = [i for i in range(len(LOBBY_STAGE_Y)) if is_stage_unlocked(img, i)]
            idx = unlocked[-1] if unlocked else 0
            self.logger.step(f"Mode --coffee-stage auto: memilih stage tertinggi terbuka #{idx + 1} (unlocked={[i + 1 for i in unlocked]})")

        ctrl.post_click(LOBBY_STAGE_CLICK_X, LOBBY_STAGE_Y[idx]).wait()
        time.sleep(0.8)
        img2 = self._grab(ctrl)
        if img2 is None:
            return False, free_time, 0
        cost_texts = _ocr_texts(context, img2, LOBBY_COST_ROI)
        cost = parse_cost(cost_texts)
        if cost is None:
            self.logger.warn(f"Biaya stage #{idx + 1} gagal dibaca (raw={cost_texts}) — batal aman (nol fallback asumsi)")
            return False, free_time, 0
        self.logger.ocr(f"Stage terpilih #{idx + 1} (biaya Waktu Luang={cost}, raw={cost_texts})")

        # Always verify free_time >= cost before starting a match, even when skip_reward=True.
        if free_time < 0:
            self.logger.skip("Waktu Luang tidak terbaca jelas — tolak mulai demi keamanan")
            return False, free_time, cost
        if free_time < cost:
            self.logger.skip(f"Waktu Luang ({free_time}) < biaya stage ({cost}) — auto-skip Kedai Kopi!")
            return False, free_time, cost

        if self._check_redline(context, img2):
            return False, free_time, cost
        return True, free_time, cost

    def _solve_step1(self, ctrl: Any, img: np.ndarray) -> int:
        """Select matching bean (and cup if 2nd slot exists), then click Berikutnya if ready."""
        bean_tiles = [
            (cx, STEP1_BEAN_Y, img[160:270, cx - 55 : cx + 55])
            for cx in ORDER_COL_X
        ]
        cup_tiles = [
            (cx, STEP1_CUP_Y, img[348:458, cx - 55 : cx + 55])
            for cx in ORDER_COL_X
        ]

        selected = 0
        for row_cy in ORDER_ROW_Y:
            sx1, sx2 = ORDER_SLOT_X[0]
            if not _order_slot_present(img, row_cy, sx1, sx2):
                continue
            crop0 = img[max(0, row_cy - 30) : min(720, row_cy + 32), sx1:sx2]
            bx, by, bscore = match_order_to_tiles(img, crop0, bean_tiles, use_color_hist=True)
            self.logger.match(f"Step1 bean row_y={row_cy} -> ({bx},{by}) score={bscore:.2f}")
            ctrl.post_click(bx, by).wait()
            time.sleep(0.18)
            selected += 1

            # Optional second slot (cup size in Stage 2+)
            cx1, cx2 = ORDER_SLOT_X[1]
            if _order_slot_present(img, row_cy, cx1, cx2):
                crop1 = img[max(0, row_cy - 30) : min(720, row_cy + 32), cx1:cx2]
                ux, uy, uscore = match_order_to_tiles(img, crop1, cup_tiles, use_color_hist=False)
                self.logger.match(f"Step1 cup row_y={row_cy} -> ({ux},{uy}) score={uscore:.2f}")
                ctrl.post_click(ux, uy).wait()
                time.sleep(0.18)
            break  # Only serve 1 matching order per drink

        if selected == 0:
            return 0
        chk = self._grab(ctrl)
        if chk is not None and is_next_button_ready(chk):
            ctrl.post_click(*MATCH_NEXT_BTN).wait()
            time.sleep(0.55)
            return 1
        # Fallback: some stages require a cup size even if icon detection missed slot 2
        if chk is not None:
            for cx, cy, _ in cup_tiles[:1]:
                ctrl.post_click(cx, cy).wait()
                time.sleep(0.15)
            chk2 = self._grab(ctrl)
            if chk2 is not None and is_next_button_ready(chk2):
                ctrl.post_click(*MATCH_NEXT_BTN).wait()
                time.sleep(0.55)
                return 1
        return 0

    def _solve_step2(self, ctrl: Any, img: np.ndarray) -> int:
        """Select matching unlocked base/syrup/cream toppings (if any) and click Berikutnya."""
        # Collect visible unlocked Step 2 tiles
        tiles: list[tuple[int, int, np.ndarray]] = []
        for ry in (STEP2_BASE_Y, STEP2_SYRUP_Y, STEP2_CREAM_Y):
            for cx in ORDER_COL_X:
                if not is_tile_locked(img, cx, ry):
                    y1, y2 = max(0, ry - 56), min(720, ry + 50)
                    tiles.append((cx, ry, img[y1:y2, cx - 55 : cx + 55]))

        # Stage 1 orders have no toppings (only slot 0 bean icon). Check extra slots on row 0.
        row_cy = ORDER_ROW_Y[0]
        clicked_extra = False
        if tiles:
            for sx1, sx2 in ORDER_SLOT_X[1:]:
                if _order_slot_present(img, row_cy, sx1, sx2):
                    crop = img[max(0, row_cy - 30) : min(720, row_cy + 32), sx1:sx2]
                    tx, ty, tscore = match_order_to_tiles(img, crop, tiles, use_color_hist=False)
                    if tscore >= 0.48:
                        self.logger.match(f"Step2 topping slot ({sx1}..{sx2}) -> ({tx},{ty}) score={tscore:.2f}")
                        ctrl.post_click(tx, ty).wait()
                        time.sleep(0.16)
                        clicked_extra = True

        if is_next_button_ready(img) or clicked_extra:
            ctrl.post_click(*MATCH_NEXT_BTN).wait()
            time.sleep(0.85)
            return 1
        return 0

    def _exit_match_force(self, context: Any, ctrl: Any) -> None:
        self.logger.warn("Keluar paksa dari match Kedai Kopi (timeout/no-progress)...")
        ctrl.post_click(*MATCH_EXIT_DOOR).wait()
        time.sleep(1.0)
        img = self._grab(ctrl)
        if img is not None:
            box = _ocr_first_box(context, img, [320, 380, 640, 260], r"(?i)(keluar|konfirmasi|akhiri|exit|confirm)")
            if box is not None and not self._check_redline(context, img):
                bx, by, bw, bh = box
                ctrl.post_click(bx + bw // 2, by + bh // 2).wait()
                time.sleep(1.6)

    def _handle_settlement(
        self, context: Any, ctrl: Any, img: np.ndarray, default_cost: int
    ) -> tuple[str, int]:
        """Handle 'Operasional Selesai' / 'Operasional Gagal'. Returns (state, cost_spent).

        state is strictly one of: 'claimed', 'skipped', or 'unknown'.
        """
        header = " ".join(_ocr_texts(context, img, SETTLEMENT_HEADER_ROI)).lower()
        ft_parsed = parse_free_time(_ocr_texts(context, img, SETTLEMENT_FREETIME_ROI))
        free_time = ft_parsed[0] if ft_parsed else -1
        if ft_parsed:
            self.metrics["waktu_luang"] = f"{ft_parsed[0]}/{ft_parsed[1]}"

        if "gagal" in header or "fail" in header:
            self.logger.warn("Kedai Kopi: Operasional Gagal — klik Keluar")
            ctrl.post_click(*SETTLEMENT_FAIL_EXIT_BTN).wait()
            time.sleep(2.4)
            return "skipped", 0

        cost_texts = _ocr_texts(context, img, SETTLEMENT_COST_ROI)
        parsed_cost = parse_cost(cost_texts)
        cost = parsed_cost if parsed_cost is not None else default_cost
        self.logger.ocr(f"Settlement Kedai Kopi: header='{header}', biaya={cost}, waktu_luang={free_time}")
        if cost <= 0:
            self.logger.warn(f"Biaya settlement tidak valid ({cost_texts}) — skip klaim aman")
            ctrl.post_click(*SETTLEMENT_SKIP_EXIT_BTN).wait()
            time.sleep(2.4)
            return "unknown", 0

        can_claim = (not self.config.skip_reward) and free_time >= cost and cost > 0
        if can_claim and not self._check_redline(context, img):
            self.logger.step(f"Klaim Hadiah Kedai Kopi (biaya {cost} Waktu Luang)...")
            ctrl.post_click(*SETTLEMENT_CLAIM_BTN).wait()
            time.sleep(2.4)
            confirmed = False
            # Dismiss any real 'Diperoleh' overlay or exit back to Lobby safely.
            # NEVER match 'Item Diperoleh' (which is static text on 'Operasional Selesai').
            for _ in range(5):
                post_img = self._grab(ctrl)
                if post_img is None:
                    break
                lobby_hdr = " ".join(_ocr_texts(context, post_img, [80, 68, 220, 52])).lower()
                if "operasional biasa" in lobby_hdr:
                    confirmed = True
                    break
                refill_box = _ocr_first_box(context, post_img, [340, 505, 280, 75], r"(?i)^(batal|cancel)$")
                refill_hdr = " ".join(_ocr_texts(context, post_img, [200, 100, 560, 120])).lower()
                if refill_box is not None and any(k in refill_hdr for k in ("tambahkan waktu luang", "pulihkan", "isi ulang")):
                    self.logger.error("Modal refill terbuka setelah klaim — klik Batal!")
                    bx, by, bw, bh = refill_box
                    ctrl.post_click(bx + bw // 2, by + bh // 2).wait()
                    time.sleep(1.4)
                    return "unknown", 0
                overlay_txt = " ".join(_ocr_texts(context, post_img, [240, 120, 800, 580])).lower()
                if any(k in overlay_txt for k in ("tekan area", "ketuk area", "berhasil diklaim", "tap anywhere", "tap blank")):
                    self.logger.match("Tutup overlay 'Diperoleh' setelah klaim Kedai Kopi")
                    ctrl.post_click(*OVERLAY_TAP_DISMISS).wait()
                    confirmed = True
                    time.sleep(1.5)
                    continue
                if "operasional selesai" in " ".join(_ocr_texts(context, post_img, SETTLEMENT_HEADER_ROI)).lower():
                    ctrl.post_click(*SETTLEMENT_SKIP_EXIT_BTN).wait()
                    time.sleep(2.4)
                    continue
                time.sleep(0.8)
            if confirmed:
                return "claimed", cost
            self.logger.warn("Settlement Kedai Kopi tidak terkonfirmasi sesudah klik klaim -> status=unknown")
            return "unknown", 0

        self.logger.skip(
            f"Skip klaim hadiah Kedai Kopi (skip_reward={self.config.skip_reward}, "
            f"waktu_luang={free_time}, biaya={cost}) — klik Lewati dan Keluar"
        )
        ctrl.post_click(*SETTLEMENT_SKIP_EXIT_BTN).wait()
        time.sleep(2.4)
        return "skipped", 0

    def _run_one_match(self, context: Any, ctrl: Any, stage_cost: int) -> tuple[bool, str, int]:
        """Run one match until settlement. Returns (ok, claim_state, served_cups)."""
        t0 = time.monotonic()
        last_progress = t0
        served = 0
        last_panel_hdr = ""
        tick = 0
        unknown_saved = False
        settlement_streak = 0  # debounce 2 consecutive frames (inspired by SilverCityGambler)

        while time.monotonic() - t0 < self.config.match_timeout_s:
            img = self._grab(ctrl)
            if img is None:
                time.sleep(0.4)
                continue
            tick += 1

            # Check lobby return (unexpectedly exited without settlement -> unknown, not ok)
            if tick % 4 == 0:
                lobby_hdr = " ".join(_ocr_texts(context, img, [80, 68, 220, 52])).lower()
                if any(k in lobby_hdr for k in LOBBY_TAB_KEYWORDS):
                    self.logger.warn("Kembali ke Lobby Kedai Kopi tanpa layar settlement (status=unknown)")
                    return False, "unknown", served

            # Check settlement header with 2-frame debounce to avoid mid-animation false hits
            center_hdr = " ".join(_ocr_texts(context, img, SETTLEMENT_HEADER_ROI)).lower()
            if any(k in center_hdr for k in SETTLEMENT_KEYWORDS):
                settlement_streak += 1
                if settlement_streak >= 2:
                    claim_state, _spent = self._handle_settlement(context, ctrl, img, stage_cost)
                    return (claim_state != "unknown"), claim_state, served
                time.sleep(0.45)
                continue
            settlement_streak = 0

            # Read right panel header to distinguish Step 1 vs Step 2 (ID + EN fallback)
            panel_hdr = " ".join(_ocr_texts(context, img, PANEL_HEADER_ROI)).lower()
            if any(k in panel_hdr for k in STEP1_KEYWORDS):
                if panel_hdr != last_panel_hdr:
                    last_panel_hdr = panel_hdr
                if self._solve_step1(ctrl, img):
                    last_progress = time.monotonic()
                    continue
            elif any(k in panel_hdr for k in STEP2_KEYWORDS):
                if panel_hdr != last_panel_hdr:
                    last_panel_hdr = panel_hdr
                if self._solve_step2(ctrl, img):
                    served += 1
                    last_progress = time.monotonic()
                    continue
            else:
                if not unknown_saved and time.monotonic() - last_progress > 8.0:
                    _save_debug_frame(img, "debug_unknown", self.logger, mask_uid=self.mask_uid)
                    unknown_saved = True
                time.sleep(0.6)

            if time.monotonic() - last_progress >= self.config.no_progress_timeout_s:
                _save_debug_frame(img, "debug_stuck", self.logger, mask_uid=self.mask_uid)
                self._exit_match_force(context, ctrl)
                return False, "unknown", served

        self._exit_match_force(context, ctrl)
        return False, "unknown", served

    def _exit_lobby_to_world(self, context: Any, ctrl: Any) -> None:
        # Strictly verify we are on the Lobby screen before clicking Close X (1184, 39),
        # because on 'Operasional Selesai' that exact coordinate hits the '+' Waktu Luang refill icon!
        for _ in range(3):
            img = self._grab(ctrl)
            if img is None:
                return
            refill_hdr = " ".join(_ocr_texts(context, img, [200, 100, 560, 120])).lower()
            if any(k in refill_hdr for k in ("tambahkan waktu luang", "pulihkan", "isi ulang")):
                cancel_box = _ocr_first_box(context, img, [340, 505, 280, 75], r"(?i)^(batal|cancel)$")
                if cancel_box is not None:
                    self.logger.error("Guard: modal refill terdeteksi di exit lobby — klik Batal!")
                    bx, by, bw, bh = cancel_box
                    ctrl.post_click(bx + bw // 2, by + bh // 2).wait()
                    time.sleep(1.4)
                    continue
            lobby_hdr = " ".join(_ocr_texts(context, img, [80, 68, 220, 52])).lower()
            if "operasional biasa" in lobby_hdr:
                self.logger.step("Menutup Lobby Kedai Kopi via Close X (1184, 39)...")
                ctrl.post_click(*LOBBY_CLOSE_BTN).wait()
                time.sleep(1.8)
                img2 = self._grab(ctrl)
                if img2 is not None:
                    texts = _ocr_texts(context, img2, [320, 260, 640, 280])
                    joined = " ".join(texts).lower()
                    if any(k in joined for k in ("tinggalkan", "akhiri", "keluar dari", "tutup kedai")) and not is_redline_text(texts):
                        box = _ocr_first_box(context, img2, [500, 390, 420, 120], r"(?i)(tinggalkan|konfirmasi|ya|keluar|confirm)")
                        if box is not None:
                            bx, by, bw, bh = box
                            ctrl.post_click(bx + bw // 2, by + bh // 2).wait()
                            time.sleep(1.8)
                return
            sett_hdr = " ".join(_ocr_texts(context, img, SETTLEMENT_HEADER_ROI)).lower()
            if "operasional selesai" in sett_hdr:
                ctrl.post_click(*SETTLEMENT_SKIP_EXIT_BTN).wait()
                time.sleep(2.2)
                continue
            if "operasional gagal" in sett_hdr:
                ctrl.post_click(*SETTLEMENT_FAIL_EXIT_BTN).wait()
                time.sleep(2.2)
                continue
            overlay_txt = " ".join(_ocr_texts(context, img, [240, 120, 800, 580])).lower()
            if any(k in overlay_txt for k in ("tekan area", "ketuk area", "berhasil diklaim")):
                ctrl.post_click(*OVERLAY_TAP_DISMISS).wait()
                time.sleep(1.4)
                continue
            self.logger.warn("Bukan layar Lobby ('Operasional Biasa') — serahkan exit ke SP_ReturnToHome (nol klik 1184,39)")
            return

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        runs_done = 0
        claimed_total = 0
        skipped_total = 0
        unknown_total = 0
        cups_total = 0
        skipped_reason = ""
        overall_ok = True

        try:
            for run_idx in range(max(0, self.config.max_runs)):
                ok_start, free_time, cost = self._select_stage(context, ctrl)
                if not ok_start:
                    skipped_reason = f"stop_before_run_{run_idx + 1}(waktu_luang={free_time},cost={cost})"
                    if self.config.max_runs > 0 and (cost == 0 or free_time < 0):
                        unknown_total += 1
                        overall_ok = False
                    break

                self.logger.step(f"Memulai sesi Kedai Kopi #{run_idx + 1}/{self.config.max_runs} (cost={cost})...")
                ctrl.post_click(*LOBBY_START_BTN).wait()
                time.sleep(4.5)

                # Wait out brief loading screen (up to 15s)
                load_deadline = time.monotonic() + 15.0
                while time.monotonic() < load_deadline:
                    img_l = self._grab(ctrl)
                    if img_l is None:
                        break
                    hdr = " ".join(_ocr_texts(context, img_l, PANEL_HEADER_ROI)).lower()
                    if any(k in hdr for k in ("biji", "bahan", "ukuran")):
                        break
                    time.sleep(1.0)

                ok_match, claim_state, cups = self._run_one_match(context, ctrl, cost)
                runs_done += 1
                cups_total += cups
                if claim_state == "claimed":
                    claimed_total += 1
                elif claim_state == "skipped":
                    skipped_total += 1
                else:
                    unknown_total += 1
                self.logger.done(f"Sesi #{run_idx + 1} selesai: ok={ok_match}, state={claim_state}, cups={cups}")
                if not ok_match or claim_state == "unknown":
                    skipped_reason = f"match_{run_idx + 1}_{claim_state}"
                    overall_ok = False
                    break
                time.sleep(1.5)
        finally:
            self.metrics["coffee_summary"] = (
                f"runs={runs_done}, claimed={claimed_total}, skipped={skipped_total}, "
                f"unknown={unknown_total}, cups={cups_total}"
                + (f", note={skipped_reason}" if skipped_reason else "")
            )
            self._exit_lobby_to_world(context, ctrl)

        return overall_ok
