"""Structured console & optional file logger for daily assistant runs."""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


class RunLogger:
    def __init__(self, log_file: Optional[Path] = None) -> None:
        self.log_file = log_file
        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def _emit(self, tag: str, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{tag}] {message}"
        print(line, flush=True)
        if self.log_file:
            with self.log_file.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def step(self, msg: str) -> None:
        self._emit("STEP", msg)

    def ocr(self, msg: str) -> None:
        self._emit("OCR", msg)

    def match(self, msg: str) -> None:
        self._emit("MATCH", msg)

    def skip(self, msg: str) -> None:
        self._emit("SKIP", msg)

    def done(self, msg: str) -> None:
        self._emit("DONE", msg)

    def warn(self, msg: str) -> None:
        self._emit("WARN", msg)

    def error(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [ERROR] {msg}"
        print(line, file=sys.stderr, flush=True)
        if self.log_file:
            with self.log_file.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
