"""Privacy helpers for redacting in-game UID regions on saved debug/error screenshots."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

# Calibrated on Android 1280x720: 'UID:xxxxxxxxxx' sits around x=62..207, y=684..714.
# Masking [0..260, 680..720] fully covers the bottom-left UID region (inspired by yiboTvT/ok-spa).
DEFAULT_UID_MASK_BOX_720P = (0, 680, 260, 720)


def mask_uid_region(img: np.ndarray, enabled: bool = True) -> np.ndarray:
    """Return a copy of img with the bottom-left UID strip blacked out (does not mutate raw frame)."""
    if not enabled or img is None or img.size == 0:
        return img
    out = img.copy()
    h, w = out.shape[:2]
    # Scale proportionally when screenshot differs from 1280x720.
    x1 = int(round(DEFAULT_UID_MASK_BOX_720P[0] * w / 1280.0))
    y1 = int(round(DEFAULT_UID_MASK_BOX_720P[1] * h / 720.0))
    x2 = int(round(DEFAULT_UID_MASK_BOX_720P[2] * w / 1280.0))
    y2 = int(round(DEFAULT_UID_MASK_BOX_720P[3] * h / 720.0))
    cv2.rectangle(out, (max(0, x1), max(0, y1)), (min(w, x2), min(h, y2)), (0, 0, 0), thickness=-1)
    return out


def save_masked_image(path: Path, img: np.ndarray, *, mask_uid: bool = True) -> Path:
    """Write a screenshot to disk with optional bottom-left UID masking."""
    path.parent.mkdir(parents=True, exist_ok=True)
    redacted = mask_uid_region(img, enabled=mask_uid)
    cv2.imwrite(str(path), redacted)
    return path
