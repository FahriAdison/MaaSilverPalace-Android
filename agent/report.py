"""Structured end-of-run summary formatter & privacy-safe JSON report writer."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .device import PROJECT_ROOT

REPORT_DIR = PROJECT_ROOT / "scratch" / "reports"

# Mapping of claim nodes that indicate an active reward claim was triggered.
CLAIM_NODE_LABELS: dict[str, str] = {
    "SP_Mail_ClaimAll_IfBright": "Mail (Ambil Semua)",
    "SP_Events_ClaimButton": "Peristiwa Kota (klaim harian)",
    "SP_Roam_ClaimTaskBtn": "Jelajah Kota (task selesai)",
    "SP_Roam_ClaimMilestoneCheck": "Jelajah Kota (milestone 20-100)",
    "SP_Estate_ClaimIfPositive": "Properti Kota (pendapatan)",
    "SP_Pass_ClaimDaily_Btn": "Pass (Riwayat Harian)",
    "SP_Pass_ClaimWeekly_Btn": "Pass (Riwayat Mingguan)",
    "SP_Pass_ClaimSeason_Btn": "Pass (Riwayat Periode Ini)",
    "SP_Pass_ClaimJurnal_Btn": "Pass (Jurnal)",
    "SP_Ach_ClaimAllActive": "Pencapaian (Ambil Semua)",
    "SP_News_ConfirmSubmit": "Telusuri (Daily Newspaper terbit)",
    "SP_Reconnect_Confirm": "ReconnectGuard (Kode Error 66)",
    "SP_Refill_Cancel": "RefillCancelGuard (Batal)",
    "SP_ParryAssist_Cancel": "ParryAssistCancel (Batal)",
}


def summarize_claims(results: list[Any], metrics: dict[str, str] | None = None) -> list[str]:
    """Return unique human-readable labels for active claim/guard nodes hit across tasks."""
    seen: set[str] = set()
    labels: list[str] = []
    for r in results:
        for node in getattr(r, "nodes_hit", ()):
            label = CLAIM_NODE_LABELS.get(node)
            if label and label not in seen:
                seen.add(label)
                labels.append(label)
    if metrics and str(metrics.get("explore_summary", "")).startswith("klaim "):
        label = "Eksplorasi Kota (milestone)"
        if label not in seen:
            labels.append(label)
    if metrics and "claimed=" in str(metrics.get("partner_summary", "")) and "claimed=0" not in str(metrics.get("partner_summary", "")):
        label = "Partner (Imbalan)"
        if label not in seen:
            labels.append(label)
    return labels


def format_run_summary(
    results: list[Any],
    metrics: dict[str, str],
    *,
    total_elapsed_s: float,
    dry_run: bool = False,
) -> str:
    """Build a crisp CLI summary block showing module statuses, duration, resources, and claims."""
    ok_count = sum(1 for r in results if r.ok)
    lines = ["", "=== Laporan Akhir Run ==="]
    mode = "DRY-RUN" if dry_run else "LIVE"
    lines.append(f"  Mode    : {mode} | Lulus: {ok_count}/{len(results)} | Total: {total_elapsed_s:.2f}s")
    lines.append("  Modul   :")
    for r in results:
        status = "OK" if r.ok else "FAIL"
        extra = f" | shot={r.error_shot}" if r.error_shot else ""
        lines.append(f"    - {r.name:12s} [{status:4s}] {r.elapsed_s:6.2f}s  {r.message}{extra}")

    claims = summarize_claims(results, metrics)
    if claims:
        lines.append(f"  Aksi    : {', '.join(claims)}")
    elif not dry_run:
        lines.append("  Aksi    : Tidak ada klaim baru / guard terpicu (skip bersih)")

    if metrics:
        lines.append("  Resource:")
        if "vitality_start" in metrics and "vitality" in metrics and metrics["vitality_start"] != metrics["vitality"]:
            lines.append(f"    - Vitality     : {metrics['vitality_start']} -> {metrics['vitality']}")
        elif "vitality" in metrics:
            lines.append(f"    - Vitality     : {metrics['vitality']}")
        if "waktu_luang_start" in metrics and "waktu_luang" in metrics and metrics["waktu_luang_start"] != metrics["waktu_luang"]:
            lines.append(f"    - Waktu Luang  : {metrics['waktu_luang_start']} -> {metrics['waktu_luang']}")
        elif "waktu_luang" in metrics:
            lines.append(f"    - Waktu Luang  : {metrics['waktu_luang']}")
        if "coffee_summary" in metrics:
            lines.append(f"    - Kedai Kopi   : {metrics['coffee_summary']}")
        if "farm_summary" in metrics:
            lines.append(f"    - Auto-Farm    : {metrics['farm_summary']}")
            lines.append("    - Catatan      : Pastikan Pengaturan->Pertempuran (Mode Klasik) & Lainnya (Kunci Minimap) sesuai preferensi sebelum auto-farm.")
        if "bounty_status" in metrics:
            lines.append(f"    - Bounty       : {metrics['bounty_status']}")
        if "gambit_summary" in metrics:
            lines.append(f"    - Gambit       : {metrics['gambit_summary']}")
        if "explore_summary" in metrics:
            lines.append(f"    - Eksplorasi   : {metrics['explore_summary']}")
        if "partner_summary" in metrics:
            lines.append(f"    - Partner      : {metrics['partner_summary']}")
        if "progress_summary" in metrics:
            lines.append(f"    - Progress     : {metrics['progress_summary']}")
        if "audit_summary" in metrics:
            lines.append(f"    - Audit        : {metrics['audit_summary']}")
    return "\n".join(lines)


def write_json_report(
    results: list[Any],
    metrics: dict[str, str],
    *,
    total_elapsed_s: float,
    dry_run: bool = False,
    report_dir: Path = REPORT_DIR,
) -> Path:
    """Persist a privacy-safe JSON run report under scratch/reports/ (no email/UID/secrets)."""
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = report_dir / f"run_{ts}.json"
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "dry-run" if dry_run else "live",
        "total_elapsed_s": round(total_elapsed_s, 2),
        "passed": sum(1 for r in results if r.ok),
        "total_tasks": len(results),
        "claims_or_guards": summarize_claims(results, metrics),
        "metrics": dict(metrics),
        "tasks": [
            {
                "name": r.name,
                "entry": r.entry,
                "ok": r.ok,
                "elapsed_s": r.elapsed_s,
                "message": r.message,
                "last_node": r.last_node,
                "error_shot": str(r.error_shot) if r.error_shot else None,
            }
            for r in results
        ],
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
