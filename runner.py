#!/usr/bin/env python3
"""CLI runner for Silver Palace Android Daily Assistant (maafw 6.0.0)."""
from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Optional

from agent.coffeehouse import CoffeeConfig
from agent.config import load_config
from agent.device import (
    connect_controller,
    discover_devices,
    ensure_gboard_ime,
    foreground_package,
    launch_game,
)
from agent.farming import FarmConfig
from agent.gambit import GambitConfig
from agent.logger import RunLogger
from agent.report import format_run_summary, write_json_report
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
    "explore": ("SP_ClaimExplore", 90.0, "Klaim hadiah milestone gratis Eksplorasi Kota (Menu P2)"),
    "newspaper": ("SP_DailyNewspaper", 90.0, "Terbitkan Daily Newspaper (Telusuri, +20,000 Ounce gratis)"),
    "freetime": ("SP_ReadFreeTime", 75.0, "Baca Waktu Luang (X/300) read-only di Kabar Kota"),
    "farming": ("SP_DailyFarmingCheck", 75.0, "Cek Vitality/Stamina read-only di Agenda -> Ajang Uji"),
    "coffee": ("SP_AutoCoffeehouse", 240.0, "Auto Kedai Kopi 2D opt-in (hemat/guard Waktu Luang)"),
    "bounty": ("SP_BountyCheck", 75.0, "Cek status Riwayat Bounty opt-in (read-only, nol belanja)"),
    "partner": ("SP_PartnerCheck", 95.0, "Audit red-dot Partner & klaim gratis Imbalan opt-in (hard-block Kado)"),
    "progress": ("SP_ProgressTrack", 90.0, "Tracker read-only Rencana Bertahap, Bisnis/Hilbert's Hotel & Brainstorm"),
    "audit": ("SP_AuditCheck", 75.0, "Audit read-only checklist 100 Crystal Pola Tempur & Talent Equestrian"),
    "gambit": ("SP_GambitAdvisor", 140.0, "Scarlet Gambit opt-in advisor (read-only, nol belanja)"),
    "farm": ("SP_FarmAjangUji", 900.0, "Auto-farm Ajang Uji opt-in (Combat Training / Motive Analysis)"),
}

TASK_GROUPS: dict[str, list[str]] = {
    "phase1": ["startup", "mail"],
    "phase4b": ["achievements", "newspaper", "freetime", "mail"],
    "daily": ["mail", "roam", "estate", "pass", "achievements", "explore", "newspaper", "freetime", "farming"],
    "all": ["startup", "mail", "roam", "estate", "pass", "achievements", "explore", "newspaper", "freetime", "farming"],
}


def resolve_task_list(task_arg: str, default_all: Optional[list[str]] = None) -> list[str]:
    key = task_arg.lower()
    if key == "all" and default_all:
        return [t for t in default_all if t in TASK_REGISTRY]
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
        "--config",
        type=Path,
        default=None,
        help="Path file konfigurasi JSON (default: config.json jika ada; CLI override config)",
    )
    parser.add_argument(
        "--task",
        default="all",
        help="Task atau grup yang dijalankan (default: all -> enabled_tasks di config.json)",
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Serial ADB eksplisit (override config.json)",
    )
    parser.add_argument(
        "--input",
        choices=("maatouch", "adbshell"),
        default=None,
        help="Backend input Android (default dari config.json atau maatouch)",
    )
    parser.add_argument(
        "--screencap",
        choices=("auto", "MinicapStream", "MinicapDirect", "RawWithGzip"),
        default=None,
        help="Metode screencap (default dari config.json atau auto -> MinicapStream)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Hanya cek perangkat, koneksi, dan daftar task tanpa klik/aksi game",
    )
    parser.add_argument(
        "--no-launch",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Jangan panggil am start jika game belum di foreground (override: --no-no-launch)",
    )
    parser.add_argument(
        "--no-mask-uid",
        action="store_true",
        help="Matikan auto-masking UID pojok kiri bawah pada screenshot error/debug",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Jangan simpan file laporan JSON ke scratch/reports/",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Tampilkan daftar task & grup yang tersedia lalu keluar",
    )
    parser.add_argument(
        "--max-coffee-runs",
        type=int,
        default=None,
        help="Batas sesi Kedai Kopi untuk --task coffee (override config.json)",
    )
    parser.add_argument(
        "--coffee-stage",
        default=None,
        help="Stage Operasional Biasa untuk --task coffee (auto|0|1-6; auto=tertinggi terbuka)",
    )
    parser.add_argument(
        "--coffee-skip-reward",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Mainkan Kedai Kopi tanpa mengklaim hadiah Waktu Luang (override: --no-coffee-skip-reward)",
    )
    parser.add_argument(
        "--farm-stage",
        choices=("exp", "motive", "both"),
        default=None,
        help="Target stage Persiapan Harian untuk --task farm (override config.json)",
    )
    parser.add_argument(
        "--farm-vitality",
        type=int,
        default=None,
        help="Batas pemakaian Vitality untuk --task farm (kelipatan 30)",
    )
    parser.add_argument(
        "--farm-tier",
        choices=("auto", "1", "2", "3"),
        default=None,
        help="Tingkat kesulitan --task farm (auto=turun 1 tier jika gagal)",
    )
    parser.add_argument(
        "--gambit-mode",
        choices=("advisor",),
        default="advisor",
        help="Mode --task gambit (default: advisor read-only)",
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
        cfg = load_config(args.config)
    except Exception as exc:
        logger.error(f"Gagal membaca config: {exc}")
        return 2

    if cfg.source_path:
        logger.step(f"Config dimuat dari: {cfg.source_path}")

    device_arg = args.device if args.device is not None else cfg.device
    input_mode = args.input if args.input is not None else cfg.input
    screencap_mode = args.screencap if args.screencap is not None else cfg.screencap
    no_launch = cfg.no_launch if args.no_launch is None else args.no_launch
    mask_uid = cfg.mask_uid and not args.no_mask_uid
    save_report = cfg.save_report_json and not args.no_report and not args.dry_run

    try:
        tasks = resolve_task_list(args.task, default_all=cfg.enabled_tasks)
    except ValueError as exc:
        logger.error(str(exc))
        return 2

    target = None
    run_t0 = time.monotonic()
    results: list[TaskResult] = []
    try:
        targets = discover_devices(preferred_serial=device_arg)
        if not targets:
            logger.error("Tidak ada perangkat ADB aktif.")
            return 1
        target = targets[0]
        logger.step(f"Device terpilih: {target.serial} (hw={target.hw_serial}, wm={target.resolution})")

        if not args.dry_run and not no_launch:
            fg = foreground_package(target.adb_path, target.serial)
            if GAME_PACKAGE not in fg:
                launch_game(target.adb_path, target.serial, GAME_PACKAGE, GAME_ACTIVITY, logger)

        ctrl, sm_used, im_used = connect_controller(
            target, input_mode=input_mode, screencap_mode=screencap_mode, logger=logger
        )
        logger.step(f"Backend aktif: screencap={sm_used}, input={im_used}, mask_uid={mask_uid}")

        metrics: dict[str, str] = {}
        if args.coffee_stage is None:
            coffee_stage_val = cfg.coffee_stage
        elif str(args.coffee_stage).lower() == "auto":
            coffee_stage_val = 0
        else:
            try:
                coffee_stage_val = max(0, int(args.coffee_stage))
            except ValueError:
                logger.error(f"--coffee-stage tidak valid: {args.coffee_stage} (pilih auto atau 0-6)")
                return 2
        coffee_cfg = CoffeeConfig(
            max_runs=max(0, cfg.coffee_max_runs if args.max_coffee_runs is None else args.max_coffee_runs),
            stage=coffee_stage_val,
            skip_reward=cfg.coffee_skip_reward if args.coffee_skip_reward is None else args.coffee_skip_reward,
        )
        farm_cfg = FarmConfig(
            stage=cfg.farm_stage if args.farm_stage is None else args.farm_stage,
            target_vitality=max(0, cfg.farm_vitality if args.farm_vitality is None else args.farm_vitality),
            tier=cfg.farm_tier if args.farm_tier is None else args.farm_tier,
        )
        gambit_cfg = GambitConfig(mode=args.gambit_mode)
        _, tasker, sink = build_tasker(
            ctrl,
            logger,
            metrics=metrics,
            device_target=target,
            coffee_config=coffee_cfg,
            farm_config=farm_cfg,
            gambit_config=gambit_cfg,
            partner_max_avatars=cfg.partner_max_avatars,
            partner_check_outing=cfg.partner_check_outing,
            mask_uid=mask_uid,
        )

        run_t0 = time.monotonic()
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
                mask_uid=mask_uid,
            )
            results.append(res)
            if not res.ok:
                break
    finally:
        if target is not None:
            ensure_gboard_ime(target.adb_path, target.serial, logger)

    total_elapsed = round(time.monotonic() - run_t0, 2)
    print(format_run_summary(results, metrics, total_elapsed_s=total_elapsed, dry_run=args.dry_run))
    if save_report:
        rpt = write_json_report(results, metrics, total_elapsed_s=total_elapsed, dry_run=args.dry_run)
        logger.step(f"Laporan JSON disimpan: {rpt}")

    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
