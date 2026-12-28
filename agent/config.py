"""Centralized JSON config loader (defaults -> config.json -> CLI overrides)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .device import PROJECT_ROOT

DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"

DEFAULT_ENABLED_TASKS = [
    "startup",
    "mail",
    "roam",
    "estate",
    "pass",
    "achievements",
    "explore",
    "newspaper",
    "freetime",
    "farming",
]


@dataclass
class AppConfig:
    device: Optional[str] = None
    input: str = "maatouch"
    screencap: str = "auto"
    no_launch: bool = False
    enabled_tasks: list[str] = field(default_factory=lambda: list(DEFAULT_ENABLED_TASKS))
    mask_uid: bool = True
    save_report_json: bool = True
    coffee_stage: int = 0  # 0=auto (selaras config.example.json)
    coffee_max_runs: int = 3
    coffee_skip_reward: bool = False
    farm_stage: str = "both"
    farm_vitality: int = 180
    farm_tier: str = "auto"
    partner_max_avatars: int = 5
    partner_check_outing: bool = True
    progress_enabled: bool = False
    audit_enabled: bool = False
    source_path: Optional[Path] = None


def load_config(path: Optional[Path] = None) -> AppConfig:
    """Load config.json if present; gracefully fall back to safe zero-spend defaults."""
    cfg_path = path if path is not None else DEFAULT_CONFIG_PATH
    cfg = AppConfig()
    if not cfg_path.is_file():
        return cfg

    raw: dict[str, Any] = json.loads(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Format config tidak valid (harus object JSON): {cfg_path}")

    cfg.source_path = cfg_path
    if "device" in raw and raw["device"] in (None, ""):
        cfg.device = None
    elif isinstance(raw.get("device"), str):
        cfg.device = raw["device"]

    if raw.get("input") in ("maatouch", "adbshell"):
        cfg.input = raw["input"]
    if raw.get("screencap") in ("auto", "MinicapStream", "MinicapDirect", "RawWithGzip"):
        cfg.screencap = raw["screencap"]
    if isinstance(raw.get("no_launch"), bool):
        cfg.no_launch = raw["no_launch"]

    tasks = raw.get("enabled_tasks")
    if isinstance(tasks, list) and all(isinstance(t, str) for t in tasks) and tasks:
        cfg.enabled_tasks = list(tasks)

    privacy = raw.get("privacy")
    if isinstance(privacy, dict) and isinstance(privacy.get("mask_uid"), bool):
        cfg.mask_uid = privacy["mask_uid"]

    report = raw.get("report")
    if isinstance(report, dict) and isinstance(report.get("save_json"), bool):
        cfg.save_report_json = report["save_json"]

    coffee = raw.get("coffee")
    if isinstance(coffee, dict):
        st = coffee.get("stage")
        if isinstance(st, str) and st.lower() == "auto":
            cfg.coffee_stage = 0
        elif isinstance(st, int):
            cfg.coffee_stage = max(0, st)
        if isinstance(coffee.get("max_runs"), int):
            cfg.coffee_max_runs = max(0, coffee["max_runs"])
        if isinstance(coffee.get("skip_reward"), bool):
            cfg.coffee_skip_reward = coffee["skip_reward"]

    farm = raw.get("farm")
    if isinstance(farm, dict):
        if farm.get("stage") in ("exp", "motive", "both"):
            cfg.farm_stage = farm["stage"]
        if isinstance(farm.get("vitality"), int):
            cfg.farm_vitality = max(0, farm["vitality"])
        if str(farm.get("tier", "auto")) in ("auto", "1", "2", "3"):
            cfg.farm_tier = str(farm["tier"])

    partner = raw.get("partner")
    if isinstance(partner, dict):
        if isinstance(partner.get("max_avatars"), int):
            cfg.partner_max_avatars = max(1, partner["max_avatars"])
        if isinstance(partner.get("check_outing"), bool):
            cfg.partner_check_outing = partner["check_outing"]

    progress = raw.get("progress")
    if isinstance(progress, dict) and isinstance(progress.get("enabled"), bool):
        cfg.progress_enabled = progress["enabled"]

    audit = raw.get("audit")
    if isinstance(audit, dict) and isinstance(audit.get("enabled"), bool):
        cfg.audit_enabled = audit["enabled"]

    return cfg
