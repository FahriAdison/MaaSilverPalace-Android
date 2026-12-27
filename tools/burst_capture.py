#!/usr/bin/env python3
"""Read-only burst frame capture & frame-diff ROI analyzer (MinicapStream, zero touch input).

Example:
  PY=/root/.local/share/uv/tools/maa-mcp/bin/python
  $PY tools/burst_capture.py --frames 8 --interval-ms 120
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.privacy import mask_uid_region, save_masked_image

BURST_ROOT = PROJECT_ROOT / "scratch" / "burst"


def compute_diff_rois(
    frames: list[np.ndarray],
    *,
    threshold: int = 20,
    min_area: int = 25,
) -> dict[str, Any]:
    """Compute changed-pixel ROIs across consecutive frames (pure OpenCV/numpy)."""
    if len(frames) < 2:
        raise ValueError("Minimal 2 frame dibutuhkan untuk menghitung frame diff.")
    h, w = frames[0].shape[:2]
    acc_mask = np.zeros((h, w), dtype=np.uint8)
    pair_ratios: list[float] = []
    peak_idx = 0
    peak_ratio = -1.0

    for i in range(len(frames) - 1):
        g1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY) if frames[i].ndim == 3 else frames[i]
        g2 = cv2.cvtColor(frames[i + 1], cv2.COLOR_BGR2GRAY) if frames[i + 1].ndim == 3 else frames[i + 1]
        diff = cv2.absdiff(g1, g2)
        _, mask = cv2.threshold(diff, threshold, 255, cv2.THRESH_BINARY)
        ratio = float(np.count_nonzero(mask)) / float(h * w)
        pair_ratios.append(round(ratio * 100.0, 3))
        if ratio > peak_ratio:
            peak_ratio = ratio
            peak_idx = i
        acc_mask = cv2.bitwise_or(acc_mask, mask)

    kernel = np.ones((3, 3), dtype=np.uint8)
    cleaned = cv2.morphologyEx(acc_mask, cv2.MORPH_OPEN, kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes: list[dict[str, Any]] = []
    for cnt in contours:
        area = int(cv2.contourArea(cnt))
        if area < min_area:
            continue
        x, y, bw, bh = cv2.boundingRect(cnt)
        boxes.append({"roi": [int(x), int(y), int(bw), int(bh)], "area": area})
    boxes.sort(key=lambda d: d["area"], reverse=True)

    union_roi: Optional[list[int]] = None
    if boxes:
        x1 = min(b["roi"][0] for b in boxes)
        y1 = min(b["roi"][1] for b in boxes)
        x2 = max(b["roi"][0] + b["roi"][2] for b in boxes)
        y2 = max(b["roi"][1] + b["roi"][3] for b in boxes)
        union_roi = [int(x1), int(y1), int(x2 - x1), int(y2 - y1)]

    total_changed_pct = round(float(np.count_nonzero(cleaned)) / float(h * w) * 100.0, 3)
    return {
        "frame_count": len(frames),
        "resolution": [w, h],
        "threshold": threshold,
        "min_area": min_area,
        "total_changed_pct": total_changed_pct,
        "peak_pair": [peak_idx, peak_idx + 1],
        "peak_changed_pct": round(max(0.0, peak_ratio) * 100.0, 3),
        "pair_changed_pct": pair_ratios,
        "union_roi": union_roi,
        "regions": boxes[:12],
    }


def _save_diff_overlay(base_img: np.ndarray, summary: dict[str, Any], out_path: Path) -> None:
    overlay = mask_uid_region(base_img, enabled=True)
    for idx, reg in enumerate(summary["regions"]):
        x, y, w, h = reg["roi"]
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(overlay, f"#{idx+1}", (x, max(14, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)
    if summary["union_roi"]:
        ux, uy, uw, uh = summary["union_roi"]
        cv2.rectangle(overlay, (ux, uy), (ux + uw, uy + uh), (0, 215, 255), 1)
    save_masked_image(out_path, overlay, mask_uid=True)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only MinicapStream burst capture & frame-diff ROI analyzer")
    parser.add_argument("--frames", type=int, default=8, help="Jumlah frame yang direkam (default: 8)")
    parser.add_argument("--interval-ms", type=int, default=120, help="Jeda antar-frame dalam ms (default: 120)")
    parser.add_argument("--threshold", type=int, default=20, help="Ambang diff grayscale 0..255 (default: 20)")
    parser.add_argument("--min-area", type=int, default=25, help="Luas piksel minimum bounding box diff (default: 25)")
    parser.add_argument("--device", default=None, help="Serial ADB eksplisit")
    parser.add_argument("--out-dir", type=Path, default=None, help="Folder output (default: scratch/burst/<timestamp>/)")
    parser.add_argument("--no-heatmap", action="store_true", help="Jangan simpan diff_overlay.png")
    args = parser.parse_args(argv)

    if args.frames < 2:
        parser.error("--frames minimal 2")

    from agent.device import connect_controller, discover_devices, ensure_gboard_ime

    targets = discover_devices(preferred_serial=args.device)
    if not targets:
        print("ERROR: tidak ada perangkat ADB aktif.", file=sys.stderr)
        return 1
    target = targets[0]

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = args.out_dir or (BURST_ROOT / ts)
    out_dir.mkdir(parents=True, exist_ok=True)

    frames_masked: list[np.ndarray] = []
    timestamps_ms: list[float] = []
    t0 = time.monotonic()
    try:
        ctrl, sm_used, _ = connect_controller(target, input_mode="maatouch", screencap_mode="MinicapStream")
        print(f"[BURST] Target={target.serial} ({sm_used}) | frames={args.frames} | interval={args.interval_ms}ms | read-only")
        for i in range(args.frames):
            img = ctrl.post_screencap().wait().get()
            if img is None:
                raise RuntimeError(f"Screencap kosong pada frame #{i}")
            elapsed_ms = (time.monotonic() - t0) * 1000.0
            timestamps_ms.append(round(elapsed_ms, 1))
            masked = mask_uid_region(img, enabled=True)
            save_masked_image(out_dir / f"frame_{i:02d}.png", masked, mask_uid=True)
            frames_masked.append(masked)
            if i < args.frames - 1 and args.interval_ms > 0:
                time.sleep(args.interval_ms / 1000.0)
    finally:
        ensure_gboard_ime(target.adb_path, target.serial)

    summary = compute_diff_rois(frames_masked, threshold=args.threshold, min_area=args.min_area)
    summary["timestamps_ms"] = timestamps_ms
    (out_dir / "diff_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if not args.no_heatmap:
        _save_diff_overlay(frames_masked[summary["peak_pair"][1]], summary, out_dir / "diff_overlay.png")

    print(f"[SAVE] Output: {out_dir}")
    print(f"[DIFF] Total area berubah : {summary['total_changed_pct']:.3f}% | Peak pair {summary['peak_pair']} ({summary['peak_changed_pct']:.3f}%)")
    print(f"[DIFF] Union ROI          : {summary['union_roi']}")
    if summary["regions"]:
        for idx, reg in enumerate(summary["regions"], start=1):
            print(f"  #{idx:02d} roi={reg['roi']} area={reg['area']}")
    else:
        print("  (tidak ada perubahan melebihi ambang)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
