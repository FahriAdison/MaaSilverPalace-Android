"""Opt-in Auto-Farm module for Ajang Uji -> Persiapan Harian (Combat Training & Motive Analysis).

Never included in default '--task all' (stays opt-in). Uses normal Vitality only (x2=60, x1=30),
zero refill/Crystal/paid actions, automatic 'Ganti Mode' Parry-assist cancel ('Batal'), and safe
tier fallback on battle failure/timeout. Calibrated on Android v1.0.0.41 Indonesian UI (1280x720).
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Optional

import cv2
import numpy as np
from maa.custom_action import CustomAction

from .device import LOCAL_RESOURCE_DIR, DeviceTarget
from .logger import RunLogger
from .safety import is_redline_text

ATTACK_TEMPLATE_PATH = LOCAL_RESOURCE_DIR / "image" / "hud_attack_core.png"
_ATTACK_TMPL: Optional[np.ndarray] = None


def _is_in_world(img: np.ndarray) -> bool:
    """Quest-agnostic Overworld check using hud_attack_core.png (NCC ~1.0 vs <=0.23 non-world)."""
    global _ATTACK_TMPL
    if _ATTACK_TMPL is None and ATTACK_TEMPLATE_PATH.is_file():
        _ATTACK_TMPL = cv2.imread(str(ATTACK_TEMPLATE_PATH), cv2.IMREAD_COLOR)
    if _ATTACK_TMPL is None or img is None or img.shape[0] < 600 or img.shape[1] < 1080:
        return False
    roi = img[490:590, 960:1070]
    res = cv2.matchTemplate(roi, _ATTACK_TMPL, cv2.TM_CCOEFF_NORMED)
    return float(res.max()) >= 0.72

# Calibrated Android 1280x720 coordinates
MENU_OPEN_BTN = (1190, 44)
HOME_ICON_BTN = (1124, 39)
CLOSE_STAR_BTN = (1184, 39)

DAILY_TRIAL_VITALITY_ROI = [900, 15, 126, 45]  # x_end=1026, stops strictly left of '+' refill icon (~1033)
PERSIAPAN_HARIAN_BTN = (155, 276)
STAGE_CARD_GO_BTN = {
    "Combat Training": (566, 301),
    "Motive Analysis": (882, 301),
}

TIER_CARD_X = 168
TIER_CARD_Y = (108, 174, 240, 306, 372, 438)
ENTER_TRIAL_BTN = (1037, 664)

# Battle HUD (NO Parry button tapped so 'Ganti Mode' prompt stays quiet)
LOCK_ON_BTN = (805, 646)
SKILL_PISTOL_BTN = (904, 464)
SKILL_BURST_BTN = (886, 616)
BASIC_ATTACK_BTN = (1018, 535)
DODGE_BTN = (1140, 616)
SWAP_CHAR_X = 1170
SWAP_CHAR_Y = (314, 404, 224)
DISMOUNT_BTN = (800, 640)

# Beacon claim dialog & trial result screen
BEACON_RADIO_X1 = (936, 307)
BEACON_RADIO_X2 = (936, 412)
BEACON_CANCEL_BTN = (496, 540)
BEACON_CLAIM_BTN = (784, 540)
PARRY_CANCEL_BTN = (496, 515)
RESULT_EXIT_BTN = (427, 664)
RESULT_RETRY_BTN = (852, 664)
OVERLAY_TAP_DISMISS = (640, 560)

WALK_SWIPE_FROM = ("226", "560")


@dataclass
class FarmConfig:
    stage: str = "both"  # exp | motive | both
    target_vitality: int = 180
    tier: str = "auto"  # auto | 1 | 2 | 3
    max_tier1_fails: int = 2
    battle_timeout_s: float = 125.0


def plan_stage_budgets(stage: str, target_vitality: int) -> list[tuple[str, int]]:
    """Split target Vitality (rounded down to multiples of 30) across requested stages."""
    usable = max(0, (int(target_vitality) // 30) * 30)
    if usable == 0:
        return []
    key = stage.lower()
    if key == "exp":
        return [("Combat Training", usable)]
    if key == "motive":
        return [("Motive Analysis", usable)]
    if key == "both":
        slots = usable // 30
        ct_slots = (slots + 1) // 2
        mt_slots = slots - ct_slots
        plan: list[tuple[str, int]] = []
        if ct_slots > 0:
            plan.append(("Combat Training", ct_slots * 30))
        if mt_slots > 0:
            plan.append(("Motive Analysis", mt_slots * 30))
        return plan
    raise ValueError(f"stage tidak dikenal: {stage} (pilih: exp, motive, both)")


def pick_claim_multiplier(need_vitality: int, current_vitality: int) -> int:
    """Choose beacon multiplier using normal Vitality only (2=60, 1=30, 0=skip)."""
    if need_vitality >= 60 and current_vitality >= 60:
        return 2
    if need_vitality >= 30 and current_vitality >= 30:
        return 1
    return 0


def parse_vitality(texts: list[str]) -> int:
    joined = " ".join(texts)
    m = re.search(r"(\d{1,3})\s*/\s*(240)", joined) or re.search(r"(\d{1,3})[1Il|](240)\b", joined)
    return int(m.group(1)) if m else -1


def is_tier_unlocked(img: np.ndarray, tier_idx: int) -> bool:
    """Detect whether Ajang Uji difficulty row (0-indexed) is unlocked.

    Calibrated on Android 1280x720:
      - Selected row (unlocked):  card_mean ~174.4
      - Unselected unlocked row:  card_mean ~24.4, lock_max ~36
      - Locked row (with padlock): card_mean ~22..28, lock_max ~104..109
    """
    cy = TIER_CARD_Y[tier_idx]
    card = img[max(0, cy - 20) : min(720, cy + 20), 90:275]
    lock = img[max(0, cy - 16) : min(720, cy + 16), 286:318]
    if card.size == 0 or lock.size == 0:
        return False
    card_mean = float(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY).mean())
    if card_mean >= 100.0:
        return True
    lock_max = int(cv2.cvtColor(lock, cv2.COLOR_BGR2GRAY).max())
    return lock_max < 75


def resolve_tier_start(tier_cfg: str, unlocked_tiers: list[int], max_auto_tier: int = 3) -> int:
    """Pick starting tier (1-indexed) honoring '--farm-tier auto|1|2|3' and unlocked rows."""
    valid = sorted(t for t in unlocked_tiers if 1 <= t <= max_auto_tier)
    if not valid:
        return 1
    if tier_cfg.lower() == "auto":
        return valid[-1]
    want = int(tier_cfg)
    eligible = [t for t in valid if t <= want]
    return eligible[-1] if eligible else valid[0]


def _ocr_items(context: Any, img: np.ndarray, roi: list[int] | None = None) -> list[tuple[list[int], float, str]]:
    roi = roi or [0, 0, 1280, 720]
    detail = context.run_recognition("OCR", img, {"OCR": {"recognition": "OCR", "roi": roi}})
    if detail and getattr(detail, "all_results", None):
        return [
            (list(r.box), float(getattr(r, "score", 0.0)), getattr(r, "text", "").strip())
            for r in detail.all_results
            if getattr(r, "text", "").strip()
        ]
    return []


class FarmAjangUjiAction(CustomAction):
    """Run opt-in Ajang Uji daily farming loop with strict Vitality & zero-refill guards."""

    def __init__(
        self,
        logger: RunLogger,
        device_target: Optional[DeviceTarget] = None,
        config: Optional[FarmConfig] = None,
        metrics: Optional[dict[str, str]] = None,
        *,
        mask_uid: bool = True,
    ) -> None:
        super().__init__()
        self.logger = logger
        self.device_target = device_target
        self.config = config or FarmConfig()
        self.metrics = metrics if metrics is not None else {}
        self.mask_uid = mask_uid

    def _grab(self, ctrl: Any) -> Optional[np.ndarray]:
        job = ctrl.post_screencap().wait()
        img = job.get() if job.succeeded else None
        if img is not None and img.shape[1] >= img.shape[0]:
            return img
        if self.device_target is not None:
            raw = subprocess.run(
                [self.device_target.adb_path, "-s", self.device_target.serial, "exec-out", "screencap", "-p"],
                capture_output=True,
                timeout=10,
                check=False,
            ).stdout
            if raw:
                arr = np.frombuffer(raw, dtype=np.uint8)
                decoded = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if decoded is not None and decoded.shape[1] >= decoded.shape[0]:
                    return decoded
        return img

    def _tap(self, ctrl: Any, x: int, y: int) -> None:
        ctrl.post_click(int(x), int(y)).wait()

    def _walk(self, y_end: str = "455", duration_ms: str = "1100") -> None:
        if self.device_target is None:
            return
        subprocess.run(
            [
                self.device_target.adb_path,
                "-s",
                self.device_target.serial,
                "shell",
                "input",
                "swipe",
                *WALK_SWIPE_FROM,
                "226",
                y_end,
                duration_ms,
            ],
            capture_output=True,
            timeout=6,
            check=False,
        )
        time.sleep(0.8)

    def _wait_for(
        self, context: Any, ctrl: Any, keys: tuple[str, ...], roi: list[int] | None = None, timeout_s: float = 20.0
    ) -> tuple[Optional[np.ndarray], Optional[list[int]], str]:
        t0 = time.monotonic()
        lowered = tuple(k.lower() for k in keys)
        while time.monotonic() - t0 < timeout_s:
            img = self._grab(ctrl)
            if img is None:
                time.sleep(0.5)
                continue
            for box, _sc, txt in _ocr_items(context, img, roi):
                tl = txt.lower()
                if any(k in tl for k in lowered):
                    return img, box, txt
            time.sleep(0.8)
        return None, None, ""

    def _return_overworld(self, context: Any, ctrl: Any) -> None:
        for _ in range(8):
            img = self._grab(ctrl)
            if img is None:
                time.sleep(0.5)
                continue
            if _is_in_world(img):
                return
            items = _ocr_items(context, img)
            joined = " ".join(x[2] for x in items).lower()
            if "ajang uji berhasil" in joined or ("coba lagi" in joined and "keluar" in joined):
                self._tap(ctrl, *RESULT_EXIT_BTN)
                time.sleep(2.2)
                continue
            if "ganti mode" in joined or "bantuan parry" in joined:
                self._tap(ctrl, *PARRY_CANCEL_BTN)
                time.sleep(1.0)
                continue
            if any(k in joined for k in ("tambahkan waktu luang", "pulihkan", "isi ulang")):
                for box, _sc, txt in items:
                    if txt.lower() in ("batal", "cancel"):
                        self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2)
                        time.sleep(1.2)
                        break
                continue
            if "tekan area" in joined or "ketuk area" in joined or "berhasil diklaim" in joined:
                self._tap(ctrl, *OVERLAY_TAP_DISMISS)
                time.sleep(1.2)
                continue
            if any(k in joined for k in ("agenda", "ajang uji", "peristiwa kota", "eksplorasi")):
                self._tap(ctrl, *HOME_ICON_BTN)
                time.sleep(1.8)
                continue
            if "unstuck" in joined or "pengaturan" in joined:
                self._tap(ctrl, *CLOSE_STAR_BTN)
                time.sleep(1.5)
                continue
            if "kalahkan" in joined:
                return
            self._tap(ctrl, *HOME_ICON_BTN)
            time.sleep(1.5)

    def _is_on_persiapan_harian(self, context: Any, img: np.ndarray) -> bool:
        hdr = " ".join(x[2] for x in _ocr_items(context, img, [90, 30, 160, 50])).lower()
        if "ajang uji" not in hdr and "trials" not in hdr:
            return False
        cards = " ".join(x[2] for x in _ocr_items(context, img, [380, 155, 620, 75])).lower()
        return "combat training" in cards or "motive analysis" in cards

    def _open_persiapan_harian(self, context: Any, ctrl: Any) -> int:
        img_now = self._grab(ctrl)
        if img_now is not None and self._is_on_persiapan_harian(context, img_now):
            return parse_vitality([x[2] for x in _ocr_items(context, img_now, DAILY_TRIAL_VITALITY_ROI)])
        for _ in range(3):
            self._return_overworld(context, ctrl)
            self._tap(ctrl, *MENU_OPEN_BTN)
            time.sleep(1.8)
            _, box, _ = self._wait_for(context, ctrl, ("agenda",), [100, 270, 380, 75], 10.0)
            if box is None:
                self._tap(ctrl, *DISMOUNT_BTN)  # dismount fallback if character rode mount
                time.sleep(1.2)
                continue
            self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2 - 25)
            time.sleep(2.2)
            _, box, _ = self._wait_for(context, ctrl, ("ajang uji",), [250, 75, 260, 75], 10.0)
            if box is None:
                continue
            self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2)
            time.sleep(1.8)
            _, box, _ = self._wait_for(context, ctrl, ("persiapan harian",), [40, 230, 240, 80], 10.0)
            if box is None:
                continue
            self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2)
            time.sleep(1.5)
            img = self._grab(ctrl)
            return parse_vitality([x[2] for x in _ocr_items(context, img, DAILY_TRIAL_VITALITY_ROI)]) if img is not None else -1
        return -1

    def _fast_travel_stage(self, context: Any, ctrl: Any, stage_name: str) -> int:
        vit = self._open_persiapan_harian(context, ctrl)
        if vit < 0:
            return -1
        go_xy = STAGE_CARD_GO_BTN[stage_name]
        self._tap(ctrl, *go_xy)
        time.sleep(2.2)
        _, box, _ = self._wait_for(context, ctrl, ("pindah cepat",), [850, 610, 280, 90], 12.0)
        if box is None:
            self.logger.warn(f"Tombol 'Pindah Cepat' {stage_name} tidak ditemukan")
            return -1
        self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2)
        time.sleep(10.5)
        return vit

    def _walk_to_prompt(self, context: Any, ctrl: Any) -> tuple[str | None, list[int] | None, str]:
        for _ in range(3):
            self._walk("455", "1100")
            img = self._grab(ctrl)
            if img is None:
                continue
            for box, _sc, txt in _ocr_items(context, img, [640, 290, 340, 180]):
                tl = txt.lower()
                if "ambil hadiah" in tl:
                    return "claim", box, txt
                if "ajang uji" in tl or "dimulai" in tl:
                    return "start", box, txt
        return None, None, ""

    def _handle_claim_beacon(self, context: Any, ctrl: Any, box: list[int], mult: int) -> int:
        want_vit = 60 if mult == 2 else 30
        self._tap(ctrl, box[0] + box[2] // 2, box[1] + box[3] // 2)
        time.sleep(2.2)
        result_streak = 0
        for _ in range(7):
            img = self._grab(ctrl)
            if img is None:
                continue
            items = _ocr_items(context, img)
            texts = [x[2] for x in items]
            joined = " ".join(texts).lower()
            if is_redline_text(texts) or any(k in joined for k in ("tambahkan waktu luang", "pulihkan", "isi ulang")):
                self.logger.error("REDLINE/modal refill terdeteksi saat klaim beacon — klik Batal!")
                for rb, _sc, rt in items:
                    if rt.lower() in ("batal", "cancel"):
                        self._tap(ctrl, rb[0] + rb[2] // 2, rb[1] + rb[3] // 2)
                        time.sleep(1.2)
                        break
                return 0
            if "ajang uji berhasil" in joined or ("coba lagi" in joined and "keluar" in joined):
                result_streak += 1
                if result_streak >= 2:  # debounce 2 consecutive frames
                    self._tap(ctrl, *RESULT_EXIT_BTN)
                    time.sleep(2.2)
                    return want_vit
                time.sleep(0.45)
                continue
            result_streak = 0
            if "vitality akan dikonsumsi" in joined or "hadiah 2x lipat" in joined:
                self._tap(ctrl, *(BEACON_RADIO_X2 if mult == 2 else BEACON_RADIO_X1))
                time.sleep(0.45)
                self._tap(ctrl, *BEACON_CLAIM_BTN)
                time.sleep(2.4)
                continue
            if "tekan area" in joined or "ketuk area" in joined:
                self._tap(ctrl, *OVERLAY_TAP_DISMISS)
                time.sleep(1.3)
                after = self._grab(ctrl)
                if after is not None:
                    after_txt = " ".join(x[2] for x in _ocr_items(context, after)).lower()
                    if "vitality akan dikonsumsi" in after_txt or "hadiah 2x lipat" in after_txt:
                        self.logger.warn("Dialog klaim beacon masih terbuka setelah tap — return 0")
                        return 0
                return want_vit
            time.sleep(1.0)
        self.logger.warn("Klaim beacon tidak terkonfirmasi (unknown) — return 0")
        return 0

    def _fight_stage(self, context: Any, ctrl: Any, stage_name: str, prompt_box: list[int], tier: int) -> tuple[bool, int]:
        self._tap(ctrl, prompt_box[0] + prompt_box[2] // 2, prompt_box[1] + prompt_box[3] // 2)
        time.sleep(2.2)
        img_m, mb, _ = self._wait_for(context, ctrl, ("masuk ke ajang uji",), [860, 610, 320, 90], 12.0)
        if img_m is None or mb is None:
            return False, tier
        unlocked = [i + 1 for i in range(len(TIER_CARD_Y)) if is_tier_unlocked(img_m, i)]
        chosen = resolve_tier_start(str(tier), unlocked, max_auto_tier=3) if self.config.tier == "auto" else resolve_tier_start(self.config.tier, unlocked, max_auto_tier=3)
        chosen = min(chosen, tier) if self.config.tier == "auto" else chosen
        self.logger.step(f"{stage_name}: tier terpilih #{chosen} (unlocked={unlocked})")
        self._tap(ctrl, TIER_CARD_X, TIER_CARD_Y[chosen - 1])
        time.sleep(0.85)
        self._tap(ctrl, *ENTER_TRIAL_BTN)

        _, ab, atxt = self._wait_for(context, ctrl, ("kalahkan", "bertahan", "musuh"), [60, 180, 360, 75], 22.0)
        if ab is None:
            self.logger.warn(f"Arena {stage_name} #{chosen} gagal dimuat")
            return False, chosen
        self.logger.step(f"Arena {stage_name} #{chosen} live: {atxt}")
        self._tap(ctrl, *LOCK_ON_BTN)
        self._walk("440", "650")

        t0 = time.monotonic()
        cycle = 0
        miss = 0
        while time.monotonic() - t0 < self.config.battle_timeout_s:
            cycle += 1
            self._tap(ctrl, *SKILL_PISTOL_BTN); time.sleep(0.10)
            self._tap(ctrl, *SKILL_BURST_BTN); time.sleep(0.10)
            for _ in range(7):
                self._tap(ctrl, *BASIC_ATTACK_BTN); time.sleep(0.12)
            self._tap(ctrl, *SKILL_BURST_BTN); time.sleep(0.10)
            if cycle % 2 == 0:
                self._tap(ctrl, *DODGE_BTN); time.sleep(0.09)
            if cycle % 3 == 0:
                self._walk("440", "450")
                self._tap(ctrl, *LOCK_ON_BTN)
            if cycle % 4 == 0:
                self._tap(ctrl, SWAP_CHAR_X, SWAP_CHAR_Y[(cycle // 4) % 3]); time.sleep(0.10)

            if cycle % 3 == 0:
                img = self._grab(ctrl)
                if img is None:
                    continue
                ptxt = " ".join(x[2] for x in _ocr_items(context, img, [60, 185, 340, 60])).lower()
                if any(done in ptxt for done in ("10/10", "8/8", "6/6", "5/5", "4/4", "12/12")):
                    self.logger.match(f"{stage_name} #{chosen} cleared ({ptxt}) dalam {time.monotonic() - t0:.1f}s")
                    time.sleep(4.2)
                    return True, chosen
                if any(k in ptxt for k in ("kalahkan", "musuh", "/")):
                    miss = 0
                    continue
                miss += 1
                joined = " ".join(x[2] for x in _ocr_items(context, img)).lower()
                if "ganti mode" in joined or "bantuan parry" in joined:
                    self.logger.step("Dialog 'Ganti Mode' (Parry assist) muncul — klik Batal")
                    self._tap(ctrl, *PARRY_CANCEL_BTN)
                    time.sleep(0.8)
                    miss = 0
                    continue
                if _is_in_world(img):
                    self.logger.match(f"{stage_name} #{chosen} selesai dalam {time.monotonic() - t0:.1f}s")
                    return True, chosen
                if "gagal" in joined or "tantang ulang" in joined:
                    self.logger.warn(f"{stage_name} #{chosen} gagal")
                    return False, chosen
                if miss >= 3:
                    self.logger.warn(f"{stage_name} #{chosen}: indikator arena hilang 3x tanpa konfirmasi selesai (unknown)")
                    return False, chosen
        self.logger.warn(f"{stage_name} #{chosen} timeout")
        return False, chosen

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        img0 = self._grab(ctrl)
        start_vit = parse_vitality([x[2] for x in _ocr_items(context, img0, DAILY_TRIAL_VITALITY_ROI)]) if img0 is not None else -1
        if start_vit < 0:
            self.logger.warn("Vitality tidak terbaca jelas di Persiapan Harian — batal aman (unknown)")
            self.metrics["vitality"] = "unknown"
            self.metrics["farm_summary"] = "unknown(vitality_unreadable)"
            return False
        self.metrics.setdefault("vitality_start", f"{start_vit}/240")
        self.metrics["vitality"] = f"{start_vit}/240"
        if start_vit < 30:
            self.logger.skip(f"Vitality ({start_vit}/240) < 30 — skip auto-farm (nol refill)")
            self.metrics["farm_summary"] = f"skipped(vitality={start_vit})"
            return True

        budgets = plan_stage_budgets(self.config.stage, min(self.config.target_vitality, (start_vit // 30) * 30))
        if not budgets:
            self.logger.skip("Target Vitality farm = 0 — skip aman")
            self.metrics["farm_summary"] = "skipped(budget=0)"
            return True

        spent_by_stage = {name: 0 for name, _ in budgets}
        cur_vit = start_vit
        cur_tier = 3 if self.config.tier == "auto" else int(self.config.tier)
        tier1_fails = 0
        total_spent = 0

        try:
            for stage_name, budget in budgets:
                while spent_by_stage[stage_name] < budget and cur_vit >= 30 and tier1_fails < self.config.max_tier1_fails:
                    need = budget - spent_by_stage[stage_name]
                    mult = pick_claim_multiplier(need, cur_vit)
                    if mult == 0:
                        break
                    self.logger.step(f"Farm {stage_name}: cur_vit={cur_vit}/240, sisa_budget={need}, mult=x{mult}, tier<=#{cur_tier}")
                    vit_before = self._fast_travel_stage(context, ctrl, stage_name)
                    if vit_before < 30:
                        cur_vit = vit_before
                        break
                    mult = pick_claim_multiplier(need, vit_before)
                    kind, pbox, _ptxt = self._walk_to_prompt(context, ctrl)
                    if kind == "claim" and pbox is not None:
                        spent = self._handle_claim_beacon(context, ctrl, pbox, mult)
                        spent_by_stage[stage_name] += spent
                        total_spent += spent
                        tier1_fails = 0 if spent > 0 else tier1_fails + 1
                        cur_vit = self._open_persiapan_harian(context, ctrl)
                        continue
                    if kind != "start" or pbox is None:
                        self.logger.warn(f"Prompt hourglass {stage_name} tidak ditemukan")
                        tier1_fails += 1
                        continue
                    ok_fight, used_tier = self._fight_stage(context, ctrl, stage_name, pbox, cur_tier)
                    if not ok_fight:
                        if self.config.tier == "auto" and used_tier > 1:
                            cur_tier = used_tier - 1
                            self.logger.warn(f"Turunkan tier auto-farm ke #{cur_tier}")
                        else:
                            tier1_fails += 1
                        continue
                    tier1_fails = 0
                    self._fast_travel_stage(context, ctrl, stage_name)
                    kind2, pbox2, _ = self._walk_to_prompt(context, ctrl)
                    if kind2 == "claim" and pbox2 is not None:
                        spent = self._handle_claim_beacon(context, ctrl, pbox2, mult)
                        spent_by_stage[stage_name] += spent
                        total_spent += spent
                    else:
                        self.logger.warn(f"Beacon 'Ambil Hadiah' {stage_name} tidak muncul")
                    cur_vit = self._open_persiapan_harian(context, ctrl)
        finally:
            final_vit = self._open_persiapan_harian(context, ctrl)
            if final_vit >= 0:
                self.metrics["vitality"] = f"{final_vit}/240"
            detail = ", ".join(f"{k}={v}v" for k, v in spent_by_stage.items())
            self.metrics["farm_summary"] = f"spent={total_spent}v ({detail}), final_vit={final_vit}/240, tier1_fails={tier1_fails}"
            self._return_overworld(context, ctrl)
        return True
