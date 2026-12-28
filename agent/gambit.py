"""Opt-in Scarlet Gambit (Red Vine Duel) advisor & safe lobby reader (--task gambit).

Default mode 'advisor' is strictly read-only: enters Lobby, reads opponent progress & Waktu Luang
(stopping left of '+' refill icon), never touches 'Transaksi Rahasia' or spends resources, and
provides a pure-Python Balatro-like best-hand evaluator inspired by 1606835963aa/SilverCityGambler.
"""
from __future__ import annotations

import itertools
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
from maa.custom_action import CustomAction

from .device import DeviceTarget
from .logger import RunLogger
from .safety import is_redline_text

# Calibrated Android 1280x720 coordinates
LOBBY_FREETIME_ROI = [1005, 18, 78, 40]  # stops left of '+' refill trap
LOBBY_PROGRESS_ROI = [910, 635, 250, 50]
LOBBY_OPPONENT_ROI = [80, 230, 320, 140]
LOBBY_CLOSE_BTN = (1184, 39)
INTERACT_PROMPT_ROI = [640, 320, 260, 110]
WALK_SWIPE_ARGS = ("226", "560", "226", "455", "1300")

RANK_ORDER = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "10": 10, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
HAND_RANKS = (
    "High Card",
    "Pair",
    "Two Pair",
    "Three of a Kind",
    "Straight",
    "Flush",
    "Full House",
    "Four of a Kind",
    "Straight Flush",
)


@dataclass(frozen=True)
class GambitConfig:
    mode: str = "advisor"  # read-only advisor


def _parse_card(token: str) -> tuple[int, str]:
    t = token.strip().upper()
    if len(t) < 2:
        raise ValueError(f"Kartu tidak valid: {token!r}")
    suit = t[-1]
    rank_str = t[:-1]
    if rank_str not in RANK_ORDER or suit not in ("S", "H", "D", "C"):
        raise ValueError(f"Kartu tidak valid: {token!r}")
    return RANK_ORDER[rank_str], suit


def _score_combo(cards: tuple[tuple[int, str], ...]) -> tuple[int, list[int]]:
    vals = sorted((c[0] for c in cards), reverse=True)
    suits = [c[1] for c in cards]
    counts = Counter(vals)
    freq = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    is_flush = len(cards) == 5 and len(set(suits)) == 1
    unique_vals = sorted(set(vals), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique_vals) == 5:
        if unique_vals[0] - unique_vals[-1] == 4:
            is_straight, straight_high = True, unique_vals[0]
        elif unique_vals == [14, 5, 4, 3, 2]:
            is_straight, straight_high = True, 5

    if is_straight and is_flush:
        return 8, [straight_high]
    if freq[0][1] == 4:
        return 7, [freq[0][0], freq[1][0]] if len(freq) > 1 else [freq[0][0]]
    if len(freq) >= 2 and freq[0][1] == 3 and freq[1][1] == 2:
        return 6, [freq[0][0], freq[1][0]]
    if is_flush:
        return 5, vals
    if is_straight:
        return 4, [straight_high]
    if freq[0][1] == 3:
        return 3, [v for v, _ in freq]
    if len(freq) >= 2 and freq[0][1] == 2 and freq[1][1] == 2:
        return 2, [v for v, _ in freq]
    if freq[0][1] == 2:
        return 1, [v for v, _ in freq]
    return 0, vals


def evaluate_best_hand(card_tokens: list[str]) -> tuple[str, list[str]]:
    """Recommend the highest-ranking 1..5 card Scarlet Gambit play from available hand tokens."""
    if not card_tokens:
        return "High Card", []
    parsed = [(tok, _parse_card(tok)) for tok in card_tokens]
    best_key: tuple[int, list[int]] = (-1, [])
    best_tokens: list[str] = []
    max_k = min(5, len(parsed))
    for k in range(max_k, 0, -1):
        for combo in itertools.combinations(parsed, k):
            score = _score_combo(tuple(c for _, c in combo))
            if score > best_key:
                best_key = score
                best_tokens = [tok for tok, _ in combo]
    return HAND_RANKS[best_key[0]], best_tokens


def evaluate_best_hand_checked(
    card_tokens: list[str],
    confidences: Optional[list[float]] = None,
    *,
    min_confidence: float = 0.75,
) -> tuple[str, list[str]]:
    """Confidence-gated hand evaluator: returns ('unknown', []) on low confidence or invalid tokens."""
    if not card_tokens:
        return "unknown", []
    if confidences is not None and (len(confidences) != len(card_tokens) or any(c < min_confidence for c in confidences)):
        return "unknown", []
    try:
        return evaluate_best_hand(card_tokens)
    except ValueError:
        return "unknown", []


def _ocr_texts(context: Any, img: np.ndarray, roi: list[int]) -> list[str]:
    detail = context.run_recognition("OCR", img, {"OCR": {"recognition": "OCR", "roi": roi}})
    return [
        getattr(it, "text", "").strip()
        for it in (getattr(detail, "all_results", None) or [])
        if getattr(it, "text", "").strip()
    ]


class GambitWalkToTableAction(CustomAction):
    """Walk forward via adb swipe until the 'Scarlet Gambit' interact prompt appears, then tap it."""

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
            detail = context.run_recognition(
                "OCR",
                img,
                {"OCR": {"recognition": "OCR", "roi": INTERACT_PROMPT_ROI, "expected": r"(?i)scarlet\s*gambit"}},
            )
            best = getattr(detail, "best_result", None) if detail else None
            if best is not None and getattr(best, "box", None):
                bx, by, bw, bh = best.box
                tx, ty = int(bx + bw // 2), int(by + bh // 2)
                self.logger.match(f"Prompt 'Scarlet Gambit' ditemukan -> tap ({tx},{ty})")
                ctrl.post_click(tx, ty).wait()
                time.sleep(2.4)
                return True
            if self.device_target is None:
                return False
            self.logger.step(f"Jalan ke meja Scarlet Gambit (percobaan {attempt + 1}/4)...")
            subprocess.run(
                [self.device_target.adb_path, "-s", self.device_target.serial, "shell", "input", "swipe", *WALK_SWIPE_ARGS],
                capture_output=True,
                timeout=6,
                check=False,
            )
            time.sleep(0.8)
        return False


class GambitAdvisorAction(CustomAction):
    """Read-only Scarlet Gambit lobby advisor with 2-frame debounce exit & strict zero-spend guards."""

    def __init__(
        self,
        logger: RunLogger,
        config: Optional[GambitConfig] = None,
        metrics: Optional[dict[str, str]] = None,
    ) -> None:
        super().__init__()
        self.logger = logger
        self.config = config or GambitConfig()
        self.metrics = metrics if metrics is not None else {}

    def run(self, context: Any, argv: Any) -> bool:
        ctrl = context.tasker.controller
        img = ctrl.post_screencap().wait().get()
        if img is None:
            return False

        # Never interact with 'Transaksi Rahasia' or refill modals.
        all_mid = _ocr_texts(context, img, [200, 100, 880, 520])
        if is_redline_text(all_mid):
            self.logger.error("REDLINE terdeteksi di Scarlet Gambit — keluar aman")
            return False

        ft_raw = " ".join(_ocr_texts(context, img, LOBBY_FREETIME_ROI))
        m_ft = re.search(r"(\d{1,3})\s*/\s*(300)", ft_raw) or re.search(r"(\d{1,3})[1Il|](300)\b", ft_raw)
        if m_ft:
            val = f"{m_ft.group(1)}/{m_ft.group(2)}"
            self.metrics.setdefault("waktu_luang_start", val)
            self.metrics["waktu_luang"] = val

        prog_txt = " ".join(_ocr_texts(context, img, LOBBY_PROGRESS_ROI))
        opp_txt = " ".join(_ocr_texts(context, img, LOBBY_OPPONENT_ROI))
        self.logger.ocr(f"Scarlet Gambit [mode={self.config.mode}]: lawan='{opp_txt[:40]}', progres='{prog_txt[:40]}', waktu_luang='{ft_raw}'")
        self.metrics["gambit_summary"] = f"mode={self.config.mode}, progress={prog_txt[:36] or 'unknown'}"

        # 2-frame header consensus + valid state check before reporting advisor summary.
        streak = 0
        confirmed = False
        for _ in range(3):
            cur = ctrl.post_screencap().wait().get()
            if cur is None:
                break
            hdr = " ".join(_ocr_texts(context, cur, [90, 15, 220, 55])).lower()
            if "scarlet" in hdr or "gambit" in hdr:
                streak += 1
                if streak >= 2:
                    confirmed = True
                    ctrl.post_click(*LOBBY_CLOSE_BTN).wait()
                    time.sleep(1.8)
                    break
            else:
                streak = 0
            time.sleep(0.4)

        if not confirmed or (not m_ft and not prog_txt):
            self.metrics["gambit_summary"] = f"mode={self.config.mode}, status=unknown"
            self.logger.warn("State Scarlet Gambit tidak meyakinkan (consensus/OCR gagal) -> status=unknown")
            return False
        return True
