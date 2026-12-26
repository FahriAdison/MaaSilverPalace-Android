#!/usr/bin/env python3
"""CLI runner for Silver Palace Android Daily Assistant (maafw 6.0.0)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from agent.coffeehouse import CoffeeConfig
from agent.device import (
    connect_controller,
    discover_devices,
    ensure_gboard_ime,
    foreground_package,
    launch_game,
)
from agent.farming import FarmConfig
from agent.logger import RunLogger
from agent.safety import GAME_ACTIVITY, GAME_PACKAGE
from agent.tasks import TaskResult, build_tasker, run_pipeline_task

TASK_REGISTRY: dict[str, tuple[str, float, str]] = {
    "startup": ("SP_StartupAndLogin", 120.0, "Pastikan game terbuka & masuk ke Overworld"),
    "home": ("SP_ReturnToHome", 60.0, "Recovery universal kembali ke Overworld"),
    "mail": ("SP_ClaimMailAndCheckIn", 90.0, "Klaim Mail (jika aktif) & cek Peristiwa Kota (whitelist aman)"),
    "roam": ("SP_ClaimDailyRoam", 75.0, "Klaim task & milestone Jelajah Kota (Agenda)"),
    "estate": ("SP_ClaimEstate", 90.0, "Klaim pendapatan Properti Kota (hanya jika > 0)"),
    "pass": ("SP_ClaimDetectivePass", 100.0, "Klaim gratis Truthfinder's Warrant (Riwayat & Jurnal)"),
    "achievements": ("SP_ClaimAchievements", 75.0, "Klaim Pencapaian (Menu P2) jika tombol Ambil Semua aktif"),
    "newspaper": ("SP_DailyNewspaper", 90.0, "Terbitkan Daily Newspaper (Telusuri, +20,000 Ounce gratis)"),
    "freetime": ("SP_ReadFreeTime", 75.0, "Baca Waktu Luang (X/300) read-only di Kabar Kota"),
    "farming": ("SP_DailyFarmingCheck", 75.0, "Cek Vitality/Stamina read-only di Agenda -> Ajang Uji"),
    "coffee": ("SP_AutoCoffeehouse", 240.0, "Auto Kedai Kopi 2D opt-in (hemat/guard Waktu Luang)"),
    "farm": ("SP_FarmAjangUji", 600.0, "Auto-farm Ajang Uji opt-in (Combat Training / Motive Analysis)"),
}

TASK_GROUPS: dict[str, list[str]] = {
    "phase1": ["startup", "mail"],
    "phase4b": ["achievements", "newspaper", "freetime", "mail"],
    "daily": ["mail", "roam", "estate", "pass", "achievements", "newspaper", "freetime", "farming"],
    "all": ["startup", "mail", "roam", "estate", "pass", "achievements", "newspaper", "freetime", "farming"],
}


def resolve_task_list(task_arg: str) -> list[str]:
    key = task_arg.lower()
    if key in TASK_GROUPS:
        return list(TASK_GROUPS[key])
    if key in TASK_REGISTRY:
        return [key]
    valid = ", ".join([*TASK_GROUPS.keys(), *TASK_REGISTRY.keys()])
    raise ValueError(f"Task '{task_arg}' tidak dikenal. Pilihan: {valid}")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Silver Palace Android Daily Assistant (MaaFramework 6.0.0)"
    )
    parser.add_argument(
        "--task",
        default="all",
        help="Task atau grup yang dijalankan (default: all)",
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Serial ADB eksplisit (default: auto-detect & dedup ro.serialno)",
    )
    parser.add_argument(
        "--input",
        choices=("maatouch", "adbshell"),
        default="maatouch",
        help="Backend input Android (default: maatouch, fallback adbshell)",
    )
    parser.add_argument(
        "--screencap",
        choices=("auto", "MinicapStream", "MinicapDirect", "RawWithGzip"),
        default="auto",
        help="Metode screencap (default: auto -> MinicapStream)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Hanya cek perangkat, koneksi, dan daftar task tanpa klik/aksi game",
    )
    parser.add_argument(
        "--no-launch",
        action="store_true",
        help="Jangan panggil am start jika game belum di foreground",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Tampilkan daftar task & grup yang tersedia lalu keluar",
    )
    parser.add_argument(
        "--max-coffee-runs",
        type=int,
        default=3,
        help="Batas sesi Kedai Kopi untuk --task coffee (default: 3)",
    )
    parser.add_argument(
        "--coffee-stage",
        type=int,
        default=1,
        help="Stage Operasional Biasa untuk --task coffee (1-6, 0=tertinggi terbuka; default: 1)",
    )
    parser.add_argument(
        "--coffee-skip-reward",
        action="store_true",
        help="Mainkan Kedai Kopi tanpa mengklaim hadiah Waktu Luang ('Lewati dan Keluar')",
    )
    parser.add_argument(
        "--farm-stage",
        choices=("exp", "motive", "both"),
        default="both",
        help="Target stage Persiapan Harian untuk --task farm (default: both)",
    )
    parser.add_argument(
        "--farm-vitality",
        type=int,
        default=180,
        help="Batas pemakaian Vitality untuk --task farm (default: 180, kelipatan 30)",
    )
    parser.add_argument(
        "--farm-tier",
        choices=("auto", "1", "2", "3"),
        default="auto",
        help="Tingkat kesulitan --task farm (auto=turun 1 tier jika gagal; default: auto)",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="Simpan log ke file (opsional)",
    )
    args = parser.parse_args(argv)

    if args.list:
        print("Grup:")
        for g, items in TASK_GROUPS.items():
            print(f"  {g:10s} -> {', '.join(items)}")
        print("\nTask:")
        for k, (entry, timeout_s, desc) in TASK_REGISTRY.items():
            print(f"  {k:10s} ({entry}, timeout={timeout_s:.0f}s) - {desc}")
        return 0

    logger = RunLogger(args.log_file)
    try:
        tasks = resolve_task_list(args.task)
    except ValueError as exc:
        logger.error(str(exc))
        return 2

    targets = discover_devices(preferred_serial=args.device)
    if not targets:
        logger.error("Tidak ada perangkat ADB aktif.")
        return 1
    target = targets[0]
    logger.step(f"Device terpilih: {target.serial} (hw={target.hw_serial}, wm={target.resolution})")

    if not args.dry_run and not args.no_launch:
        fg = foreground_package(target.adb_path, target.serial)
        if GAME_PACKAGE not in fg:
            launch_game(target.adb_path, target.serial, GAME_PACKAGE, GAME_ACTIVITY, logger)

    ctrl, sm_used, im_used = connect_controller(
        target, input_mode=args.input, screencap_mode=args.screencap, logger=logger
    )
    logger.step(f"Backend aktif: screencap={sm_used}, input={im_used}")

    metrics: dict[str, str] = {}
    coffee_cfg = CoffeeConfig(
        max_runs=max(0, args.max_coffee_runs),
        stage=args.coffee_stage,
        skip_reward=args.coffee_skip_reward,
    )
    farm_cfg = FarmConfig(
        stage=args.farm_stage,
        target_vitality=max(0, args.farm_vitality),
        tier=args.farm_tier,
    )
    _, tasker, sink = build_tasker(
        ctrl,
        logger,
        metrics=metrics,
        device_target=target,
        coffee_config=coffee_cfg,
        farm_config=farm_cfg,
    )

    results: list[TaskResult] = []
    try:
        for task_key in tasks:
            entry, timeout_s, _desc = TASK_REGISTRY[task_key]
            res = run_pipeline_task(
                tasker,
                ctrl,
                sink,
                logger,
                name=task_key,
                entry=entry,
                timeout_s=timeout_s,
                dry_run=args.dry_run,
            )
            results.append(res)
            if not res.ok:
                break
    finally:
        ensure_gboard_ime(target.adb_path, target.serial, logger)

    print("\n=== Ringkasan ===")
    all_ok = True
    for r in results:
        status = "OK" if r.ok else "FAIL"
        extra = f" | shot={r.error_shot}" if r.error_shot else ""
        print(f"  - {r.name:12s} [{status}] {r.elapsed_s:5.2f}s  {r.message}{extra}")
        if not r.ok:
            all_ok = False
    if metrics:
        print("\n=== Status Resource (Read-Only) ===")
        if "vitality" in metrics:
            print(f"  - Vitality     : {metrics['vitality']}")
        if "waktu_luang" in metrics:
            print(f"  - Waktu Luang  : {metrics['waktu_luang']}")
        if "coffee_summary" in metrics:
            print(f"  - Kedai Kopi   : {metrics['coffee_summary']}")
        if "farm_summary" in metrics:
            print(f"  - Auto-Farm    : {metrics['farm_summary']}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
