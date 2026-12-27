#!/usr/bin/env python3
"""Read-only screen inspector & offline OCR/ROI/regex replay CLI for MaaSilverPalace-Android.

Examples:
  PY=/root/.local/share/uv/tools/maa-mcp/bin/python
  $PY tools/inspect_screen.py --live
  $PY tools/inspect_screen.py --live --roi 1005,18,78,40
  $PY tools/inspect_screen.py --image scratch/step3_unique/p2_eksplorasi_kota.png --regex "(?i)eksplorasi|morgue"
  $PY tools/inspect_screen.py --image scratch/step3_unique/ --regex "(?i)memory\\s*vault|memory"
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.privacy import mask_uid_region, save_masked_image

INSPECT_DIR = PROJECT_ROOT / "scratch" / "inspect"


def parse_roi(spec: str) -> tuple[int, int, int, int]:
    """Parse 'x,y,w,h' ROI specification into integer tuple."""
    parts = [p.strip() for p in spec.split(",")]
    if len(parts) != 4:
        raise ValueError(f"Format --roi harus 'x,y,w,h', dapat: {spec!r}")
    x, y, w, h = (int(p) for p in parts)
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        raise ValueError(f"Nilai --roi harus non-negatif dengan w,h > 0: {(x, y, w, h)}")
    return x, y, w, h


def roi_color_stats(img: np.ndarray, roi: tuple[int, int, int, int]) -> dict[str, dict[str, float]]:
    """Compute RGB and HSV summary statistics (mean, min, max, p90) inside an ROI."""
    img_h, img_w = img.shape[:2]
    x, y, w, h = roi
    if x >= img_w or y >= img_h or x + w > img_w or y + h > img_h:
        raise ValueError(f"ROI {roi} di luar batas gambar {img_w}x{img_h}")
    crop_bgr = img[y : y + h, x : x + w]
    crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
    crop_hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)

    stats: dict[str, dict[str, float]] = {}
    for label, ch in (
        ("R", crop_rgb[:, :, 0]),
        ("G", crop_rgb[:, :, 1]),
        ("B", crop_rgb[:, :, 2]),
        ("H", crop_hsv[:, :, 0]),
        ("S", crop_hsv[:, :, 1]),
        ("V", crop_hsv[:, :, 2]),
    ):
        stats[label] = {
            "mean": round(float(np.mean(ch)), 1),
            "min": round(float(np.min(ch)), 1),
            "max": round(float(np.max(ch)), 1),
            "p90": round(float(np.percentile(ch, 90)), 1),
        }
    return stats


def _format_stats(stats: dict[str, dict[str, float]]) -> list[str]:
    rgb_line = "  RGB: " + " | ".join(
        f"{c} mean={stats[c]['mean']} min={stats[c]['min']:.0f} p90={stats[c]['p90']:.0f} max={stats[c]['max']:.0f}"
        for c in ("R", "G", "B")
    )
    hsv_line = "  HSV: " + " | ".join(
        f"{c} mean={stats[c]['mean']} min={stats[c]['min']:.0f} p90={stats[c]['p90']:.0f} max={stats[c]['max']:.0f}"
        for c in ("H", "S", "V")
    )
    return [rgb_line, hsv_line]


def run_ocr_batch(frames: list[tuple[str, np.ndarray]], ocr_roi: Optional[tuple[int, int, int, int]] = None) -> dict[str, list[dict[str, Any]]]:
    """Run offline ppocr_v5 recognition via maafw CustomController without touching ADB."""
    from maa.controller import CustomController
    from maa.custom_action import CustomAction
    from maa.resource import Resource
    from maa.tasker import Tasker

    from agent.device import LOCAL_RESOURCE_DIR, ensure_ocr_symlink

    ensure_ocr_symlink()
    dummy_frame = frames[0][1]

    class StaticImgController(CustomController):
        def connect(self) -> bool:
            return True

        def screencap(self) -> np.ndarray:
            return dummy_frame

        def request_uuid(self) -> str:
            return "offline-inspect"

    results: dict[str, list[dict[str, Any]]] = {}

    class BatchOcrAction(CustomAction):
        def run(self, context: Any, argv: Any) -> bool:
            param: dict[str, Any] = {"recognition": "OCR"}
            if ocr_roi is not None:
                param["roi"] = list(ocr_roi)
            for label, img in frames:
                # Mask UID before OCR so live/debug stdout never prints account UID digits.
                safe_img = mask_uid_region(img, enabled=True)
                detail = context.run_recognition("OCR", safe_img, {"OCR": param})
                items: list[dict[str, Any]] = []
                for it in (getattr(detail, "all_results", None) or []):
                    txt = getattr(it, "text", "").strip()
                    if not txt:
                        continue
                    box = [int(v) for v in (getattr(it, "box", None) or [])]
                    score = round(float(getattr(it, "score", 0.0)), 3)
                    items.append({"box": box, "score": score, "text": txt})
                items.sort(key=lambda d: (d["box"][1] if len(d["box"]) >= 2 else 0, d["box"][0] if len(d["box"]) >= 1 else 0))
                results[label] = items
            return True

    ctrl = StaticImgController()
    if not ctrl.post_connection().wait().succeeded:
        raise RuntimeError("Gagal inisialisasi CustomController offline.")
    res = Resource()
    if not res.post_bundle(str(LOCAL_RESOURCE_DIR)).wait().succeeded:
        raise RuntimeError(f"Gagal memuat resource bundle: {LOCAL_RESOURCE_DIR}")
    res.register_custom_action("BatchOcrAction", BatchOcrAction())
    tasker = Tasker()
    tasker.bind(res, ctrl)
    st = tasker.post_task(
        "InspectBatch",
        {"InspectBatch": {"recognition": "DirectHit", "action": "Custom", "custom_action": "BatchOcrAction"}},
    ).wait().status
    if not st.succeeded:
        raise RuntimeError("Task OCR offline gagal dijalankan.")
    return results


def _capture_live_frame(preferred_device: Optional[str]) -> tuple[np.ndarray, str]:
    from agent.device import connect_controller, discover_devices, ensure_gboard_ime

    targets = discover_devices(preferred_serial=preferred_device)
    if not targets:
        raise RuntimeError("Tidak ada perangkat ADB aktif.")
    target = targets[0]
    try:
        ctrl, sm_used, _ = connect_controller(target, input_mode="maatouch", screencap_mode="MinicapStream")
        img = ctrl.post_screencap().wait().get()
        if img is None:
            raise RuntimeError(f"Screencap kosong dari {target.serial} ({sm_used}).")
        return img, f"{target.serial} ({sm_used})"
    finally:
        ensure_gboard_ime(target.adb_path, target.serial)


def _load_images(target_path: Path) -> list[tuple[str, Path, np.ndarray]]:
    if not target_path.exists():
        raise FileNotFoundError(f"Path tidak ditemukan: {target_path}")
    paths = sorted(target_path.glob("*.png")) if target_path.is_dir() else [target_path]
    if not paths:
        raise FileNotFoundError(f"Tidak ada file PNG di: {target_path}")
    loaded: list[tuple[str, Path, np.ndarray]] = []
    for p in paths:
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            raise RuntimeError(f"Gagal membaca gambar: {p}")
        loaded.append((p.name, p, img))
    return loaded


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect live Android screen or offline PNGs (OCR + RGB/HSV ROI + regex)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true", help="Ambil 1 frame read-only via MinicapStream (auto-mask UID)")
    mode.add_argument("--image", type=Path, help="Path file PNG lokal atau folder berisi *.png (offline, tanpa ADB)")
    parser.add_argument("--device", default=None, help="Serial ADB eksplisit untuk mode --live")
    parser.add_argument("--roi", default=None, help="ROI x,y,w,h untuk OCR terfokus & statistik RGB/HSV + crop")
    parser.add_argument("--regex", default=None, help="Pola regex Python untuk menguji hasil OCR")
    parser.add_argument("--no-save", action="store_true", help="Jangan simpan screenshot live atau crop ROI ke scratch/inspect/")
    args = parser.parse_args(argv)

    roi: Optional[tuple[int, int, int, int]] = None
    if args.roi:
        roi = parse_roi(args.roi)
    rx = re.compile(args.regex) if args.regex else None

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    frames_meta: list[tuple[str, Optional[Path], np.ndarray]] = []

    if args.live:
        img, src_label = _capture_live_frame(args.device)
        saved_path: Optional[Path] = None
        if not args.no_save:
            saved_path = save_masked_image(INSPECT_DIR / f"live_{ts}.png", img, mask_uid=True)
        print(f"[LIVE] Sumber: {src_label} | Resolusi: {img.shape[1]}x{img.shape[0]}")
        if saved_path:
            print(f"[SAVE] Screenshot (UID-masked): {saved_path}")
        frames_meta.append(("live", saved_path, img))
    else:
        for name, p, img in _load_images(args.image):
            frames_meta.append((name, p, img))
        print(f"[OFFLINE] Memeriksa {len(frames_meta)} gambar dari: {args.image}")

    ocr_map = run_ocr_batch([(label, img) for label, _, img in frames_meta], ocr_roi=roi)

    total_matches = 0
    for label, p, img in frames_meta:
        items = ocr_map.get(label, [])
        print(f"\n=== {label} ({img.shape[1]}x{img.shape[0]}, {len(items)} OCR) ===")

        if roi is not None:
            stats = roi_color_stats(mask_uid_region(img, enabled=True), roi)
            for line in _format_stats(stats):
                print(line)
            if not args.no_save:
                x, y, w, h = roi
                safe_crop = mask_uid_region(img, enabled=True)[y : y + h, x : x + w]
                slug = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(label).stem)
                crop_out = INSPECT_DIR / f"roi_{slug}_{x}_{y}_{w}_{h}.png"
                crop_out.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(crop_out), safe_crop)
                print(f"  Crop ROI: {crop_out}")

        if rx is not None:
            matched = [it for it in items if rx.search(it["text"])]
            total_matches += len(matched)
            tag = "MATCH" if matched else "MISS"
            print(f"  [{tag}] regex={args.regex!r} -> {len(matched)} hit")
            for it in matched:
                print(f"    {it['box']} {it['score']:.3f} {it['text']}")
        else:
            for it in items:
                print(f"  {it['box']} {it['score']:.3f} {it['text']}")

    if rx is not None:
        print(f"\n[SUMMARY] Regex total hits: {total_matches}/{len(frames_meta)} gambar diperiksa")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
