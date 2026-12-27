"""Modular task runner wrapping maafw 6.0.0 Resource + Tasker with logging & safety guards."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
from maa.context import ContextEventSink
from maa.controller import AdbController
from maa.custom_recognition import CustomRecognition
from maa.define import MaaStatusEnum
from maa.event_sink import NotificationType
from maa.resource import Resource
from maa.tasker import Tasker

from .audit import AuditTalentPolaAction
from .bounty import BountyStatusReadReco
from .coffeehouse import CoffeeConfig, CoffeeSessionLoopAction, CoffeeWalkToCounterAction
from .device import LOCAL_RESOURCE_DIR, PROJECT_ROOT, DeviceTarget, ensure_ocr_symlink
from .explore import ExploreClaimAction
from .farming import FarmAjangUjiAction, FarmConfig
from .gambit import GambitAdvisorAction, GambitConfig, GambitWalkToTableAction
from .logger import RunLogger
from .partner import PartnerSafeCheckAction
from .progress import ProgressTrackerAction
from .privacy import save_masked_image
from .safety import is_blocked_event_tab, is_redline_text

ERROR_DIR = PROJECT_ROOT / "scratch" / "errors"


@dataclass
class TaskResult:
    name: str
    entry: str
    ok: bool
    elapsed_s: float
    message: str
    error_shot: Optional[Path] = None
    last_node: str = ""
    nodes_hit: list[str] = field(default_factory=list)


class PipelineLogSink(ContextEventSink):
    """Stream maafw node transitions & OCR hits into our structured RunLogger."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger
        self.last_node = ""
        self.last_action = ""

    def on_node_pipeline_node(self, context: Any, noti_type: NotificationType, detail: Any) -> None:
        name = getattr(detail, "name", "")
        if noti_type == NotificationType.Starting:
            self.last_node = name
            self.logger.step(f"Node: {name}")
        elif noti_type == NotificationType.Succeeded:
            self.last_node = name
            self.logger.match(f"Node OK: {name}")
        elif noti_type == NotificationType.Failed:
            self.logger.warn(f"Node FAIL: {name}")

    def on_node_recognition(self, context: Any, noti_type: NotificationType, detail: Any) -> None:
        if noti_type != NotificationType.Succeeded:
            return
        reco = getattr(detail, "reco_details", None)
        if not reco:
            return
        name = getattr(detail, "name", "")
        best = getattr(reco, "best_result", None)
        if best is not None:
            text = getattr(best, "text", None)
            score = getattr(best, "score", None)
            box = getattr(best, "box", None)
            if text:
                self.logger.ocr(f"{name}: '{text}' (score={score:.2f}, box={list(box) if box else []})")
            elif score is not None:
                self.logger.match(f"{name}: template score={score:.2f}, box={list(box) if box else []}")

    def on_node_action(self, context: Any, noti_type: NotificationType, detail: Any) -> None:
        if noti_type == NotificationType.Succeeded:
            self.last_action = getattr(detail, "name", "")


class RedlineGuardReco(CustomRecognition):
    """CustomRecognition that inspects screen OCR and triggers only when unsafe redline text appears."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        from maa.pipeline import JOCR, JRecognitionType

        img = argv.image
        roi = (240, 120, 800, 520)
        try:
            custom_param = json.loads(argv.custom_recognition_param) if argv.custom_recognition_param else {}
            if "roi" in custom_param:
                roi = tuple(custom_param["roi"])
        except Exception:
            pass
        detail = context.run_recognition(
            "OCR",
            img,
            {"OCR": {"recognition": "OCR", "roi": list(roi)}},
        )
        texts: list[str] = []
        if detail and getattr(detail, "all_results", None):
            texts = [getattr(it, "text", "") for it in detail.all_results if getattr(it, "text", "")]
        hit = is_redline_text(texts)
        if hit:
            self.logger.error(f"REDLINE terdeteksi di layar: '{hit}' — menghentikan aksi!")
            return CustomRecognition.AnalyzeResult(box=(0, 0, 1, 1), detail={"redline": hit})
        return None


class MailClaimBrightReco(CustomRecognition):
    """Verify 'Ambil Semua' button in Mail is readable AND bright/enabled (not dimmed)."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        x, y, w, h = 250, 628, 196, 52
        roi = img[y : y + h, x : x + w]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        max_v = int(gray.max())
        p95 = float(np.percentile(gray, 95))
        # Live calibration: dimmed 'Ambil Semua' -> max=107, p90=57; active buttons -> max>=240.
        if max_v < 175 or p95 < 80:
            self.logger.skip(f"Mail 'Ambil Semua' nonaktif/sudah diklaim (max={max_v}, p95={p95:.1f})")
            return None
        detail = context.run_recognition(
            "OCR",
            img,
            {
                "OCR": {
                    "recognition": "OCR",
                    "roi": [x, y, w, h],
                    "expected": "(?i)ambil\\s*semua|claim\\s*all",
                }
            },
        )
        if detail and getattr(detail, "best_result", None) is not None:
            bx, by, bw, bh = detail.best_result.box
            self.logger.match(f"Mail 'Ambil Semua' aktif (max={max_v}, p95={p95:.1f})")
            return CustomRecognition.AnalyzeResult(box=(bx, by, bw, bh), detail={"max": max_v, "p95": p95})
        return None


def find_ready_roam_milestone(img: np.ndarray) -> tuple[int, int, int] | None:
    """Return (tier, cx, cy) for the first unclaimed bright white-blue or gold milestone circle (20..100).

    Checks 20 first because tapping milestone 20 claims all ready milestones at once.
    Calibration on Android 1280x720:
      - Unclaimed white-blue glow: g_mean=203.9..234.5, gt200=0.594..0.893
      - Claimed dark-blue check:   g_mean=63.4..63.7,  gt200=0.001
    """
    circles = [(20, 112, 485), (40, 112, 415), (60, 112, 343), (80, 112, 271), (100, 112, 198)]
    for val, cx, cy in circles:
        patch = img[cy - 14 : cy + 14, cx - 14 : cx + 14]
        if patch.size == 0:
            continue
        gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        g_mean = float(gray.mean())
        gt200 = float((gray > 200).mean())
        b_m, g_m, r_m = (float(v) for v in patch.mean(axis=(0, 1)))
        is_bright_white_blue = g_mean >= 155.0 and gt200 >= 0.30
        is_bright_gold = r_m >= 145.0 and g_m >= 135.0 and (r_m - b_m) >= 20.0
        if is_bright_white_blue or is_bright_gold:
            return val, cx, cy
    return None


class RoamMilestoneReadyReco(CustomRecognition):
    """Detect unclaimed bright white-blue/gold activity milestone circles (20/40/60/80/100) in Jelajah Kota."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        hit = find_ready_roam_milestone(argv.image)
        if hit is not None:
            val, cx, cy = hit
            self.logger.match(f"Milestone {val} siap diklaim (1 klik di {val} mengklaim semua)")
            return CustomRecognition.AnalyzeResult(box=(cx - 10, cy - 10, 20, 20), detail={"tier": val})
        self.logger.skip("Semua milestone Jelajah Kota (20-100) sudah diklaim atau belum terbuka")
        return None


def _parse_int(texts: list[str]) -> int:
    for t in texts:
        digits = re.sub(r"[^\d]", "", t)
        if digits:
            return int(digits)
    return 0


class EstateCheckIncomeReco(CustomRecognition):
    """Read two 'Bisa Diklaim Sekarang' income counters in Properti Kota; hit only if > 0."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        values: list[int] = []
        for roi in ([140, 96, 95, 38], [305, 96, 95, 38]):
            detail = context.run_recognition("OCR", img, {"OCR": {"recognition": "OCR", "roi": roi}})
            texts: list[str] = []
            if detail and getattr(detail, "all_results", None):
                texts = [getattr(it, "text", "") for it in detail.all_results if getattr(it, "text", "")]
            values.append(_parse_int(texts))
        self.logger.ocr(f"Properti Kota 'Bisa Diklaim Sekarang': {values[0]} / {values[1]}")
        if any(v > 0 for v in values):
            self.logger.match(f"Ada pendapatan Properti Kota yang siap diklaim: {values}")
            return CustomRecognition.AnalyzeResult(box=(210, 108, 40, 20), detail={"income": values})
        self.logger.skip("Pendapatan Properti Kota saat ini 0 (skip klik)")
        return None


def parse_stamina_text(raw_text: str) -> tuple[int, int] | None:
    cleaned = raw_text.strip()
    m = re.search(r"(\d{1,3})\s*/\s*(\d{2,3})", cleaned)
    if m:
        return int(m.group(1)), int(m.group(2))
    # Handle ppocr_v5 misreading '/' as '1', 'I', 'l', or '|' (e.g., '1751240' -> 175/240)
    m2 = re.search(r"(\d{1,3})[1Il|](240|300)\b", cleaned)
    if m2:
        return int(m2.group(1)), int(m2.group(2))
    return None


class StaminaReadReco(CustomRecognition):
    """Read Vitality (cur/max) in Agenda -> Ajang Uji without clicking refill '+'."""

    def __init__(self, logger: RunLogger, metrics: dict[str, str] | None = None) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics if metrics is not None else {}

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        # ROI stops at x=1040 to stay strictly left of '+' refill icon.
        detail = context.run_recognition(
            "OCR",
            img,
            {"OCR": {"recognition": "OCR", "roi": [935, 18, 105, 38]}},
        )
        texts: list[str] = []
        if detail and getattr(detail, "all_results", None):
            texts = [getattr(it, "text", "") for it in detail.all_results if getattr(it, "text", "")]
        joined = " ".join(texts)
        parsed = parse_stamina_text(joined)
        if parsed:
            cur, max_v = parsed
            runs = cur // 30
            self.metrics.setdefault("vitality_start", f"{cur}/{max_v}")
            self.metrics["vitality"] = f"{cur}/{max_v}"
            self.logger.ocr(f"Vitality: {cur}/{max_v} (read-only, cukup untuk ~{runs}x stage @ 30)")
            return CustomRecognition.AnalyzeResult(
                box=(945, 22, 85, 30), detail={"current": cur, "max": max_v, "runs_at_30": runs}
            )
        self.logger.warn(f"Vitality tidak terbaca jelas (raw='{joined}') — lanjut keluar aman")
        return CustomRecognition.AnalyzeResult(box=(945, 22, 10, 10), detail={"raw": joined})


class AchievementsClaimActiveReco(CustomRecognition):
    """Verify 'Ambil Semua' button in Pencapaian [1000,636,200,50] is bright cream/gold AND readable."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        x, y, w, h = 1000, 636, 200, 50
        roi = img[y : y + h, x : x + w]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        max_v = int(gray.max())
        p90 = float(np.percentile(gray, 90))
        # Live calibration: active cream button -> mean=185.5, p90=238, max=253; dimmed -> max<=107.
        if max_v < 180 or p90 < 120:
            self.logger.skip(f"Pencapaian 'Ambil Semua' nonaktif/sudah diklaim (max={max_v}, p90={p90:.1f})")
            return None
        detail = context.run_recognition(
            "OCR",
            img,
            {
                "OCR": {
                    "recognition": "OCR",
                    "roi": [x, y, w, h],
                    "expected": "(?i)ambil\\s*semua|claim\\s*all",
                }
            },
        )
        if detail and getattr(detail, "best_result", None) is not None:
            bx, by, bw, bh = detail.best_result.box
            self.logger.match(f"Pencapaian 'Ambil Semua' aktif (max={max_v}, p90={p90:.1f})")
            return CustomRecognition.AnalyzeResult(box=(bx, by, bw, bh), detail={"max": max_v, "p90": p90})
        return None


class FreeTimeReadReco(CustomRecognition):
    """Read 'Waktu Luang: X/300' inside Kabar Kota (read-only)."""

    def __init__(self, logger: RunLogger, metrics: dict[str, str]) -> None:
        super().__init__()
        self.logger = logger
        self.metrics = metrics

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        detail = context.run_recognition(
            "OCR",
            img,
            {"OCR": {"recognition": "OCR", "roi": [920, 18, 165, 42]}},
        )
        texts: list[str] = []
        if detail and getattr(detail, "all_results", None):
            texts = [getattr(it, "text", "") for it in detail.all_results if getattr(it, "text", "")]
        joined = " ".join(texts)
        m = re.search(r"(\d{1,3})\s*/\s*(300)", joined)
        if not m:
            m = re.search(r"(\d{1,3})[1Il|](300)\b", joined)
        if m:
            cur, max_v = int(m.group(1)), int(m.group(2))
            self.metrics.setdefault("waktu_luang_start", f"{cur}/{max_v}")
            self.metrics["waktu_luang"] = f"{cur}/{max_v}"
            self.logger.ocr(f"Waktu Luang: {cur}/{max_v} (read-only)")
            return CustomRecognition.AnalyzeResult(box=(965, 22, 105, 32), detail={"current": cur, "max": max_v})
        self.logger.warn(f"Waktu Luang tidak terbaca jelas (raw='{joined}')")
        return CustomRecognition.AnalyzeResult(box=(965, 22, 10, 10), detail={"raw": joined})


class EventTabBlockedReco(CustomRecognition):
    """Detect blocked monetization/gacha tabs inside Peristiwa Kota (Merengkuh Gemintang, Debut Rekan)."""

    def __init__(self, logger: RunLogger) -> None:
        super().__init__()
        self.logger = logger

    def analyze(self, context: Any, argv: Any) -> Any:
        img = argv.image
        detail = context.run_recognition(
            "OCR",
            img,
            {"OCR": {"recognition": "OCR", "roi": [700, 90, 560, 610]}},
        )
        texts: list[str] = []
        if detail and getattr(detail, "all_results", None):
            texts = [getattr(it, "text", "") for it in detail.all_results if getattr(it, "text", "")]
        hit = is_blocked_event_tab(texts)
        if hit:
            self.logger.skip(f"Hard-block tab Peristiwa Kota terdeteksi: '{hit}' — tolak klaim/klik!")
            return CustomRecognition.AnalyzeResult(box=(700, 90, 10, 10), detail={"blocked": hit})
        return None


def save_error_screenshot(
    ctrl: AdbController,
    task_name: str,
    logger: RunLogger,
    *,
    mask_uid: bool = True,
) -> Optional[Path]:
    ERROR_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = ERROR_DIR / f"{task_name}_{ts}.png"
    try:
        if ctrl.post_screencap().wait().succeeded and ctrl.cached_image is not None:
            save_masked_image(path, ctrl.cached_image, mask_uid=mask_uid)
            logger.error(f"Screenshot error disimpan{' (UID dimask)' if mask_uid else ''}: {path}")
            return path
    except Exception as exc:
        logger.error(f"Gagal simpan screenshot error: {exc}")
    return None


def build_tasker(
    ctrl: AdbController,
    logger: RunLogger,
    resource_dir: Path = LOCAL_RESOURCE_DIR,
    metrics: Optional[dict[str, str]] = None,
    device_target: Optional[DeviceTarget] = None,
    coffee_config: Optional[CoffeeConfig] = None,
    farm_config: Optional[FarmConfig] = None,
    gambit_config: Optional[GambitConfig] = None,
    *,
    mask_uid: bool = True,
) -> tuple[Resource, Tasker, PipelineLogSink]:
    ensure_ocr_symlink(logger)
    shared_metrics = metrics if metrics is not None else {}
    res = Resource()
    res.use_cpu()
    res.register_custom_recognition("SP_RedlineGuard", RedlineGuardReco(logger))
    res.register_custom_recognition("SP_MailClaimBright", MailClaimBrightReco(logger))
    res.register_custom_recognition("SP_RoamMilestoneReady", RoamMilestoneReadyReco(logger))
    res.register_custom_recognition("SP_EstateCheckIncome", EstateCheckIncomeReco(logger))
    res.register_custom_recognition("SP_StaminaRead", StaminaReadReco(logger, shared_metrics))
    res.register_custom_recognition("SP_AchievementsClaimActive", AchievementsClaimActiveReco(logger))
    res.register_custom_recognition("SP_FreeTimeRead", FreeTimeReadReco(logger, shared_metrics))
    res.register_custom_recognition("SP_EventTabBlocked", EventTabBlockedReco(logger))
    res.register_custom_recognition("SP_BountyStatusRead", BountyStatusReadReco(logger, shared_metrics))
    res.register_custom_action("SP_CoffeeWalkToCounter", CoffeeWalkToCounterAction(logger, device_target))
    res.register_custom_action(
        "SP_CoffeeSessionLoop",
        CoffeeSessionLoopAction(logger, coffee_config, shared_metrics, mask_uid=mask_uid),
    )
    res.register_custom_action(
        "SP_FarmAjangUjiLoop",
        FarmAjangUjiAction(logger, device_target, farm_config, shared_metrics, mask_uid=mask_uid),
    )
    res.register_custom_action("SP_GambitWalkToTable", GambitWalkToTableAction(logger, device_target))
    res.register_custom_action("SP_GambitAdvisorRun", GambitAdvisorAction(logger, gambit_config, shared_metrics))
    res.register_custom_action("SP_ExploreClaimAll", ExploreClaimAction(logger, shared_metrics, mask_uid=mask_uid))
    res.register_custom_action("SP_PartnerSafeCheck", PartnerSafeCheckAction(logger, shared_metrics, mask_uid=mask_uid))
    res.register_custom_action("SP_ProgressCollect", ProgressTrackerAction(logger, shared_metrics))
    res.register_custom_action("SP_AuditCollect", AuditTalentPolaAction(logger, shared_metrics))
    if not res.post_bundle(str(resource_dir)).wait().succeeded:
        raise RuntimeError(f"Gagal load resource bundle: {resource_dir}")
    tasker = Tasker()
    tasker.set_stdout_level(0)  # keep stdout clean; RunLogger handles structured output
    sink = PipelineLogSink(logger)
    tasker.add_context_sink(sink)
    if not tasker.bind(res, ctrl):
        raise RuntimeError("Gagal bind Resource + AdbController ke Tasker")
    return res, tasker, sink


def run_pipeline_task(
    tasker: Tasker,
    ctrl: AdbController,
    sink: PipelineLogSink,
    logger: RunLogger,
    *,
    name: str,
    entry: str,
    timeout_s: float = 90.0,
    pipeline_override: Optional[dict[str, Any]] = None,
    dry_run: bool = False,
    mask_uid: bool = True,
) -> TaskResult:
    if dry_run:
        logger.skip(f"[DRY-RUN] {name} (entry={entry}, timeout={timeout_s:.0f}s) tidak mengeksekusi aksi")
        return TaskResult(name=name, entry=entry, ok=True, elapsed_s=0.0, message="dry-run")

    logger.step(f"=== Mulai task: {name} (entry={entry}, timeout={timeout_s:.0f}s) ===")
    sink.last_node = ""
    t0 = time.monotonic()
    job = tasker.post_task(entry, pipeline_override)
    deadline = t0 + timeout_s

    while not job.done:
        if time.monotonic() >= deadline:
            logger.error(f"Task '{name}' melewati timeout {timeout_s:.0f}s — mengirim post_stop")
            tasker.post_stop().wait()
            shot = save_error_screenshot(ctrl, name, logger, mask_uid=mask_uid)
            return TaskResult(
                name=name,
                entry=entry,
                ok=False,
                elapsed_s=round(time.monotonic() - t0, 2),
                message=f"timeout ({timeout_s:.0f}s)",
                error_shot=shot,
                last_node=sink.last_node,
            )
        time.sleep(0.25)

    elapsed = round(time.monotonic() - t0, 2)
    status = job.status
    ok = bool(status.succeeded)
    status_name = status._status.name if hasattr(status, "_status") else str(status)
    task_detail = job.get()
    node_names: list[str] = []
    if task_detail and getattr(task_detail, "nodes", None):
        node_names = [getattr(n, "name", "") for n in task_detail.nodes if getattr(n, "name", "")]
        if node_names:
            logger.step(f"Path node ({len(node_names)}): {' -> '.join(node_names[:16])}")
            sink.last_node = node_names[-1]
    if ok:
        logger.done(f"Task '{name}' selesai dalam {elapsed:.2f}s (last={sink.last_node})")
        return TaskResult(
            name=name,
            entry=entry,
            ok=True,
            elapsed_s=elapsed,
            message="succeeded",
            last_node=sink.last_node,
            nodes_hit=node_names,
        )

    logger.error(f"Task '{name}' gagal (status={status_name}, elapsed={elapsed:.2f}s, last={sink.last_node})")
    shot = save_error_screenshot(ctrl, name, logger, mask_uid=mask_uid)
    return TaskResult(
        name=name,
        entry=entry,
        ok=False,
        elapsed_s=elapsed,
        message=f"status={status_name}",
        error_shot=shot,
        last_node=sink.last_node,
        nodes_hit=node_names,
    )
