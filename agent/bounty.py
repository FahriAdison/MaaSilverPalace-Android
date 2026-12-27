"""Opt-in read-only Bounty & Contract Board status checker (--task bounty).

Checks Menu Page 2 -> Riwayat Bounty (tracking status vs empty board) and optionally reads
Argent Docks / Pertukaran Barang Unik Ounce balance WITHOUT ever clicking any purchase item.
"""
from __future__ import annotations

import re
from typing import Any, Optional

import numpy as np
from maa.custom_recognition import CustomRecognition

from .logger import RunLogger


class BountyStatusReadReco(CustomRecognition):
    """Read Riwayat Bounty status (empty vs active tracking targets) — strictly read-only."""

    def __init__(self, logger: RunLogger, metrics: dict[str, str]) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics

    def analyze(self, context: Any, argv: Any) -> Any:
        img: np.ndarray = argv.image
        detail = context.run_recognition("OCR", img, {"OCR": {"recognition": "OCR", "roi": [260, 140, 760, 480]}})
        texts = [
            getattr(it, "text", "").strip()
            for it in (getattr(detail, "all_results", None) or [])
            if getattr(it, "text", "").strip()
        ]
        joined = " ".join(texts)
        if re.search(r"(?i)belum\s*ada\s*target|no\s*tracking", joined):
            self.metrics["bounty_status"] = "kosong (siap ambil di Papan Kontrak)"
            self.logger.ocr("Riwayat Bounty: kosong — tersedia tombol 'Pergi ke Papan Kontrak'")
            return CustomRecognition.AnalyzeResult(box=(540, 325, 192, 28), detail={"state": "empty"})
        summary = " | ".join(texts[:4]) if texts else "status tidak terbaca"
        self.metrics["bounty_status"] = summary[:80]
        self.logger.ocr(f"Riwayat Bounty: aktif ({summary[:80]})")
        return CustomRecognition.AnalyzeResult(box=(540, 260, 40, 20), detail={"state": "active", "text": summary})
