"""ADB device discovery (with ro.serialno dedup), maafw controller setup, and IME guard."""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from maa.controller import AdbController
from maa.define import MaaAdbInputMethodEnum as IM
from maa.define import MaaAdbScreencapMethodEnum as SM

from .logger import RunLogger
from .safety import GBOARD_IME

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCAL_RESOURCE_DIR = PROJECT_ROOT / "assets" / "resource"
FALLBACK_OCR_DIRS = [
    LOCAL_RESOURCE_DIR / "model" / "ocr",
    Path("/data/data/com.termux/files/MaaMCP/resource/model/ocr"),
    Path.home() / ".local/share/MaaMCP/resource/model/ocr",
]
OCR_REQUIRED = ("det.onnx", "rec.onnx", "keys.txt")

# Explicitly exclude RawByNetcat (timeout on Redfinger) and MinitouchAndAdbKey (hangs on Redfinger).
SCREENCAP_CHAIN = [
    ("MinicapStream", SM.MinicapStream),
    ("MinicapDirect", SM.MinicapDirect),
    ("RawWithGzip", SM.RawWithGzip),
]
INPUT_MAP = {
    "maatouch": IM.Maatouch,
    "adbshell": IM.AdbShell,
}


@dataclass(frozen=True)
class DeviceTarget:
    adb_path: str
    serial: str
    hw_serial: str
    resolution: str


def find_adb_path() -> str:
    adb = shutil.which("adb")
    if adb:
        return adb
    return "/usr/bin/adb"


def _adb_cmd(adb_path: str, serial: Optional[str], *args: str, timeout: int = 8) -> str:
    cmd = [adb_path]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    return (res.stdout or "").strip()


def discover_devices(adb_path: str | None = None, preferred_serial: str | None = None) -> list[DeviceTarget]:
    """Enumerate online ADB devices and deduplicate aliases sharing the same ro.serialno."""
    adb = adb_path or find_adb_path()
    out = _adb_cmd(adb, None, "devices")
    serials: list[str] = []
    for line in out.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])

    if preferred_serial:
        if preferred_serial not in serials:
            raise RuntimeError(f"Device '{preferred_serial}' tidak ditemukan di adb devices ({serials})")
        serials = [preferred_serial]
    else:
        # Prefer emulator-5554 or 127.0.0.1:5555 when multiple aliases exist.
        def _rank(s: str) -> tuple[int, str]:
            if s == "127.0.0.1:5555":
                return (0, s)
            if s == "emulator-5554":
                return (1, s)
            return (2, s)
        serials.sort(key=_rank)

    seen_hw: set[str] = set()
    targets: list[DeviceTarget] = []
    for s in serials:
        try:
            hw = _adb_cmd(adb, s, "shell", "getprop", "ro.serialno", timeout=5) or s
            wm = _adb_cmd(adb, s, "shell", "wm", "size", timeout=5)
        except Exception:
            continue
        if hw in seen_hw:
            continue
        seen_hw.add(hw)
        res_line = wm.splitlines()[-1].replace("Physical size:", "").strip() if wm else "unknown"
        targets.append(DeviceTarget(adb_path=adb, serial=s, hw_serial=hw, resolution=res_line))
    return targets


def resolve_ocr_dir() -> Path:
    for d in FALLBACK_OCR_DIRS:
        if all((d / f).is_file() for f in OCR_REQUIRED):
            return d
    raise FileNotFoundError(
        "Model OCR ppocr_v5 tidak ditemukan. Cek assets/resource/model/ocr/ atau "
        "/data/data/com.termux/files/MaaMCP/resource/model/ocr/."
    )


def ensure_ocr_symlink(logger: Optional[RunLogger] = None) -> Path:
    """Return a resource-ready OCR directory, linking from MaaMCP cache if local dir is empty."""
    local_dir = LOCAL_RESOURCE_DIR / "model" / "ocr"
    if all((local_dir / f).is_file() for f in OCR_REQUIRED):
        return local_dir
    src = resolve_ocr_dir()
    if src == local_dir:
        return local_dir
    local_dir.mkdir(parents=True, exist_ok=True)
    for fname in OCR_REQUIRED:
        dst = local_dir / fname
        if dst.exists() or dst.is_symlink():
            continue
        dst.symlink_to(src / fname)
    if logger:
        logger.step(f"Linked ppocr_v5 model dari {src} -> {local_dir}")
    return local_dir


def ensure_gboard_ime(adb_path: str, serial: str, logger: Optional[RunLogger] = None) -> None:
    """Verify default IME stays on Gboard; restore automatically if drifted."""
    try:
        cur = _adb_cmd(adb_path, serial, "shell", "settings", "get", "secure", "default_input_method", timeout=5)
        if cur and cur != GBOARD_IME:
            if logger:
                logger.warn(f"IME berubah ke '{cur}', mengembalikan ke Gboard...")
            _adb_cmd(adb_path, serial, "shell", "ime", "set", GBOARD_IME, timeout=5)
    except Exception as exc:
        if logger:
            logger.warn(f"Gagal memeriksa IME: {exc}")


def foreground_package(adb_path: str, serial: str) -> str:
    out = _adb_cmd(adb_path, serial, "shell", "dumpsys", "activity", "activities", timeout=8)
    for line in out.splitlines():
        if "mResumedActivity:" in line or "topResumedActivity:" in line:
            return line.strip()
    return ""


def is_display_landscape(adb_path: str, serial: str) -> bool:
    """Check whether the active display orientation is landscape (ROTATION_90/270)."""
    out = _adb_cmd(adb_path, serial, "shell", "dumpsys", "window", "displays", timeout=6)
    if "mCurrentRotation=ROTATION_90" in out or "mCurrentRotation=ROTATION_270" in out:
        return True
    # Fallback: check cur=WxH on focused display line
    for line in out.splitlines():
        if "cur=" in line and "1280x720" in line:
            return True
    return False


def wait_for_landscape(adb_path: str, serial: str, timeout_s: float = 15.0, logger: Optional[RunLogger] = None) -> bool:
    """Wait until Android finishes rotating to landscape before starting MinicapStream."""
    import time

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if is_display_landscape(adb_path, serial):
            time.sleep(0.5)  # allow SurfaceFlinger to settle
            return True
        time.sleep(0.5)
    if logger:
        logger.warn(f"Display belum landscape setelah {timeout_s:.0f}s")
    return False


def launch_game(adb_path: str, serial: str, package: str, activity: str, logger: Optional[RunLogger] = None) -> None:
    if logger:
        logger.step(f"Membawa {package} ke foreground...")
    _adb_cmd(adb_path, serial, "shell", "am", "start", "-n", f"{package}/{activity}", timeout=10)
    wait_for_landscape(adb_path, serial, timeout_s=15.0, logger=logger)


def connect_controller(
    target: DeviceTarget,
    input_mode: str = "maatouch",
    screencap_mode: str = "auto",
    logger: Optional[RunLogger] = None,
) -> tuple[AdbController, str, str]:
    """Connect maafw AdbController with safe Redfinger defaults (no MinitouchAndAdbKey / RawByNetcat)."""
    mode_key = input_mode.lower()
    if mode_key not in INPUT_MAP:
        raise ValueError(f"input_mode tidak didukung: {input_mode} (pilih: maatouch, adbshell)")

    im_chain = [(mode_key, INPUT_MAP[mode_key])]
    if mode_key == "maatouch":
        im_chain.append(("adbshell", IM.AdbShell))

    if screencap_mode == "auto":
        sm_chain = SCREENCAP_CHAIN
    else:
        matched = [(n, m) for n, m in SCREENCAP_CHAIN if n.lower() == screencap_mode.lower()]
        if not matched:
            raise ValueError(f"screencap_mode tidak didukung: {screencap_mode}")
        sm_chain = matched

    last_err = ""
    for sm_name, sm_enum in sm_chain:
        for im_name, im_enum in im_chain:
            if logger:
                logger.step(f"Menghubungkan AdbController {target.serial} ({sm_name} + {im_name})...")
            try:
                ctrl = AdbController(target.adb_path, target.serial, sm_enum, im_enum, {})
                ctrl.set_screenshot_target_short_side(720)
                if not ctrl.post_connection().wait().succeeded:
                    last_err = f"connect failed ({sm_name}+{im_name})"
                    continue
                if not ctrl.post_screencap().wait().succeeded or ctrl.cached_image is None:
                    last_err = f"screencap failed ({sm_name}+{im_name})"
                    continue
                h, w = ctrl.cached_image.shape[:2]
                if w < h:
                    if logger:
                        logger.warn(f"Frame awal portrait ({w}x{h}) — menunggu rotasi landscape sebelum reconnect {sm_name}...")
                    if wait_for_landscape(target.adb_path, target.serial, timeout_s=12.0, logger=logger):
                        ctrl2 = AdbController(target.adb_path, target.serial, sm_enum, im_enum, {})
                        ctrl2.set_screenshot_target_short_side(720)
                        if ctrl2.post_connection().wait().succeeded and ctrl2.post_screencap().wait().succeeded and ctrl2.cached_image is not None:
                            ctrl = ctrl2
                            h, w = ctrl.cached_image.shape[:2]
                if logger:
                    logger.match(f"Terhubung: {target.serial} (hw={target.hw_serial}) {w}x{h} [{sm_name}+{im_name}]")
                return ctrl, sm_name, im_name
            except Exception as exc:
                last_err = f"{sm_name}+{im_name}: {exc}"
    raise RuntimeError(f"Gagal menghubungkan AdbController ke {target.serial}: {last_err}")
