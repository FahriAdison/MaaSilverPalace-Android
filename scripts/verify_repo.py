#!/usr/bin/env python3
"""One-command offline gatekeeper for MaaSilverPalace-Android (stdlib-only orchestrator).

Checks run in order:
  1. py_compile on runner.py, agent/, tools/, scripts/, tests/
  2. Pipeline JSON validation: valid JSON, 0 duplicates, 0 dangling refs (next/on_error/interrupt),
     and all ROIs within 1280x720 (allowing [0, 0, 0, 0] full-screen)
  3. Offline unit tests (tests/ via unittest; auto-selects maa-mcp Python if deps missing)
  4. Privacy & hygiene scan across tracked files (git ls-files): 0 emails, 0 10-digit UIDs,
     0 GitHub token patterns, and 0 optional local blocklist terms.
  5. Custom recognition/action registry check (0 dead registrations across agent/ vs pipelines)
  6. SP_Refill_Cancel presence matrix across all pipeline JSON files
  7. REDLINE_PATTERNS coverage check against mandatory AGENTS.md §3 labels
  8. config.example.json key consumption check in agent/config.py
"""
from __future__ import annotations

import argparse
import json
import os
import py_compile
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PIPELINE_DIR = PROJECT_ROOT / "assets" / "resource" / "pipeline"
SCREEN_W, SCREEN_H = 1280, 720

SKIP_BINARY_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".ico",
    ".onnx",
    ".pyc",
    ".pyo",
    ".so",
    ".bin",
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
UID_LABEL_RE = re.compile(r"(?i)\bu[i1l]d[:\s=_-]*\d{6,}")
TEN_DIGIT_RE = re.compile(r"\b\d{10}\b")
GH_TOKEN_RE = re.compile(r"(github_pat_[A-Za-z0-9_]{10,}|gh[pousr]_[A-Za-z0-9]{10,})")
PREFIX_RE = re.compile(r"^\[[^\]]+\]")


def _collect_py_files() -> list[Path]:
    files: list[Path] = []
    runner = PROJECT_ROOT / "runner.py"
    if runner.is_file():
        files.append(runner)
    for folder in ("agent", "tools", "scripts", "tests"):
        d = PROJECT_ROOT / folder
        if d.is_dir():
            files.extend(sorted(d.rglob("*.py")))
    return files


def check_py_compile() -> tuple[bool, str]:
    py_files = _collect_py_files()
    errors: list[str] = []
    for f in py_files:
        try:
            py_compile.compile(str(f), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{f.relative_to(PROJECT_ROOT)}: {exc.msg}")
    if errors:
        return False, "; ".join(errors)
    return True, f"{len(py_files)} file Python terkompilasi bersih"


def _walk_rois(obj: Any, path_prefix: str) -> list[tuple[str, Any]]:
    hits: list[tuple[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            cur = f"{path_prefix}.{k}" if path_prefix else k
            if k == "roi":
                hits.append((cur, v))
            else:
                hits.extend(_walk_rois(v, cur))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_walk_rois(item, f"{path_prefix}[{idx}]"))
    return hits


def check_pipelines() -> tuple[bool, str]:
    files = sorted(PIPELINE_DIR.glob("*.json"))
    if not files:
        return False, f"Tidak ada JSON pipeline di {PIPELINE_DIR}"

    nodes: dict[str, tuple[str, dict[str, Any]]] = {}
    errors: list[str] = []
    roi_count = 0

    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{f.name}: JSON invalid ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{f.name}: root harus object JSON")
            continue
        for node_name, node_body in data.items():
            if node_name in nodes:
                errors.append(f"duplikat node '{node_name}' ({nodes[node_name][0]} & {f.name})")
            nodes[node_name] = (f.name, node_body)

    for node_name, (fn, body) in nodes.items():
        if not isinstance(body, dict):
            continue
        for field in ("next", "on_error", "interrupt"):
            refs = body.get(field)
            if not isinstance(refs, list):
                continue
            for ref in refs:
                if not isinstance(ref, str):
                    continue
                target = PREFIX_RE.sub("", ref)
                if target not in nodes:
                    errors.append(f"dangling {fn}:{node_name}.{field} -> {ref}")

        for roi_path, roi_val in _walk_rois(body, f"{fn}:{node_name}"):
            if not (isinstance(roi_val, list) and len(roi_val) == 4 and all(isinstance(v, (int, float)) for v in roi_val)):
                # Allow string node reference ROIs (maa allows ROI referencing another node name)
                if isinstance(roi_val, str):
                    continue
                errors.append(f"roi invalid format di {roi_path}: {roi_val!r}")
                continue
            x, y, w, h = roi_val
            roi_count += 1
            if (x, y, w, h) == (0, 0, 0, 0):
                continue
            if x < 0 or y < 0 or w < 0 or h < 0 or x + w > SCREEN_W or y + h > SCREEN_H:
                errors.append(f"roi out-of-bounds ({SCREEN_W}x{SCREEN_H}) di {roi_path}: {roi_val}")

    if errors:
        return False, "; ".join(errors[:10]) + (f" (+{len(errors)-10} error lain)" if len(errors) > 10 else "")
    return True, f"{len(files)} file, {len(nodes)} node, {roi_count} ROI valid, 0 duplikat, 0 dangling"


def _has_test_deps(python_exe: str) -> bool:
    try:
        res = subprocess.run(
            [python_exe, "-c", "import cv2, numpy, maa"],
            capture_output=True,
            timeout=10,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def _pick_test_python() -> tuple[str, bool]:
    candidates: list[str] = [sys.executable]
    env_py = os.environ.get("MAA_PYTHON")
    if env_py:
        candidates.append(env_py)
    candidates.extend([
        str(Path.home() / ".local/share/uv/tools/maa-mcp/bin/python"),
        str(PROJECT_ROOT / ".venv/bin/python"),
    ])
    for exe in candidates:
        if exe and Path(exe).exists() and _has_test_deps(exe):
            return exe, True
    return sys.executable, False


def check_unit_tests(strict_tests: bool = False) -> tuple[bool, str]:
    tests_dir = PROJECT_ROOT / "tests"
    if not tests_dir.is_dir():
        return False, "Folder tests/ tidak ditemukan"
    py_exe, full_deps = _pick_test_python()
    if not full_deps and strict_tests:
        return False, f"Dependensi test (cv2/numpy/maa) tidak tersedia di {py_exe}"

    res = subprocess.run(
        [py_exe, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    out = (res.stdout + "\n" + res.stderr).strip()
    summary_line = ""
    for line in reversed(out.splitlines()):
        if line.startswith("Ran "):
            summary_line = line
            break
    if res.returncode != 0:
        tail = " | ".join(out.splitlines()[-6:])
        return False, f"unittest gagal ({py_exe}): {tail}"
    mode = "full" if full_deps else "partial/no-cv2"
    return True, f"{summary_line or 'OK'} [{mode}, {Path(py_exe).name}]"


def _load_local_blocklist() -> list[str]:
    terms: list[str] = []
    env_terms = os.environ.get("PRIVACY_BLOCKLIST", "")
    if env_terms:
        terms.extend(t.strip() for t in env_terms.split(",") if t.strip())
    cfg_file = Path.home() / ".config/maa-sp-android/privacy_blocklist.txt"
    if cfg_file.is_file():
        for line in cfg_file.read_text(encoding="utf-8").splitlines():
            t = line.strip()
            if t and not t.startswith("#"):
                terms.append(t)
    return terms


def check_privacy_scan() -> tuple[bool, str]:
    res = subprocess.run(
        ["git", "ls-files"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if res.returncode != 0:
        return False, f"git ls-files gagal: {res.stderr.strip()}"

    blocklist = [t.lower() for t in _load_local_blocklist()]
    hits: list[str] = []
    scanned = 0

    for rel in res.stdout.splitlines():
        p = PROJECT_ROOT / rel
        if not p.is_file() or p.suffix.lower() in SKIP_BINARY_SUFFIXES:
            continue
        if rel == "LICENSE":
            continue
        scanned += 1
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if GH_TOKEN_RE.search(line):
                hits.append(f"{rel}:{lineno}: pola token GitHub")
            if EMAIL_RE.search(line):
                hits.append(f"{rel}:{lineno}: pola email")
            if UID_LABEL_RE.search(line):
                hits.append(f"{rel}:{lineno}: pola label UID")
            if TEN_DIGIT_RE.search(line):
                hits.append(f"{rel}:{lineno}: angka 10 digit (potensi UID)")
            low = line.lower()
            for term in blocklist:
                if term in low:
                    hits.append(f"{rel}:{lineno}: cocok local privacy_blocklist")

    if hits:
        return False, "; ".join(hits[:8]) + (f" (+{len(hits)-8} temuan lain)" if len(hits) > 8 else "")
    extra = f", blocklist={len(blocklist)}" if blocklist else ""
    return True, f"{scanned} file tracked bersih (0 email, 0 UID, 0 token{extra})"


REQUIRED_REDLINE_LABELS = (
    "Revelation",
    "Merengkuh Gemintang",
    "Telur Kejutan",
    "Debut Rekan",
    "Kado",
    "Beri Kado",
    "Toko",
    "Argent Docks",
    "Pertukaran Barang Unik",
    "Transaksi Rahasia",
    "Uraikan",
    "Pembelian Level",
    "Buka Beacon of Truth",
    "Beli Jon's Pizza",
    "Tambahkan Waktu Luang",
    "Bersihkan Mail",
    "Hapus",
    "Aliansi Detektif",
)


def _walk_custom_refs(obj: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("custom_recognition", "custom_action") and isinstance(v, str):
                found.add(v)
            else:
                found.update(_walk_custom_refs(v))
    elif isinstance(obj, list):
        for item in obj:
            found.update(_walk_custom_refs(item))
    return found


def check_custom_registry() -> tuple[bool, str]:
    reg_re = re.compile(r'register_custom_(?:recognition|action)\(\s*["\']([^"\']+)["\']')
    registered: set[str] = set()
    for py_file in sorted((PROJECT_ROOT / "agent").glob("*.py")):
        txt = py_file.read_text(encoding="utf-8")
        registered.update(reg_re.findall(txt))

    referenced: set[str] = set()
    for jf in sorted(PIPELINE_DIR.glob("*.json")):
        data = json.loads(jf.read_text(encoding="utf-8"))
        referenced.update(_walk_custom_refs(data))

    dead = sorted(registered - referenced)
    missing = sorted(referenced - registered)
    if dead or missing:
        parts = []
        if dead:
            parts.append(f"dead registration={dead}")
        if missing:
            parts.append(f"unregistered ref={missing}")
        return False, "; ".join(parts)
    return True, f"{len(registered)} custom reco/action aktif (0 dead, 0 missing)"


def check_refill_matrix() -> tuple[bool, str]:
    files = sorted(PIPELINE_DIR.glob("*.json"))
    missing: list[str] = []
    for f in files:
        txt = f.read_text(encoding="utf-8")
        if "SP_Refill_Cancel" not in txt:
            missing.append(f.name)
    if missing:
        return False, f"SP_Refill_Cancel absen di: {', '.join(missing)}"
    return True, f"{len(files)}/{len(files)} pipeline mencakup SP_Refill_Cancel"


def check_redline_coverage() -> tuple[bool, str]:
    sys.path.insert(0, str(PROJECT_ROOT))
    from agent.safety import is_redline_text

    misses = [lbl for lbl in REQUIRED_REDLINE_LABELS if is_redline_text([lbl]) is None]
    if misses:
        return False, f"REDLINE_PATTERNS belum mencakup: {misses}"
    return True, f"{len(REQUIRED_REDLINE_LABELS)}/{len(REQUIRED_REDLINE_LABELS)} label wajib §3 tercakup"


def check_config_wiring() -> tuple[bool, str]:
    example_path = PROJECT_ROOT / "config.example.json"
    cfg_py_path = PROJECT_ROOT / "agent" / "config.py"
    if not example_path.is_file() or not cfg_py_path.is_file():
        return False, "config.example.json atau agent/config.py tidak ditemukan"
    raw = json.loads(example_path.read_text(encoding="utf-8"))
    cfg_src = cfg_py_path.read_text(encoding="utf-8")

    missing: list[str] = []
    checked = 0
    for key, val in raw.items():
        checked += 1
        if f'"{key}"' not in cfg_src:
            missing.append(key)
        if isinstance(val, dict):
            for sub in val:
                checked += 1
                if f'"{sub}"' not in cfg_src:
                    missing.append(f"{key}.{sub}")
    if missing:
        return False, f"Key config.example.json belum dikonsumsi agent/config.py: {missing}"
    return True, f"{checked}/{checked} key config.example.json terhubung"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gatekeeper verifikasi offline MaaSilverPalace-Android")
    parser.add_argument("--strict-tests", action="store_true", help="Gagal bila cv2/numpy/maa tidak tersedia")
    args = parser.parse_args(argv)

    checks = [
        ("py_compile", check_py_compile),
        ("pipeline_json", check_pipelines),
        ("custom_reg", check_custom_registry),
        ("refill_matrix", check_refill_matrix),
        ("redlines", check_redline_coverage),
        ("config_wiring", check_config_wiring),
        ("unit_tests", lambda: check_unit_tests(strict_tests=args.strict_tests)),
        ("privacy_scan", check_privacy_scan),
    ]

    t0 = time.monotonic()
    all_ok = True
    print("=== verify_repo.py ===")
    for name, fn in checks:
        ok, msg = fn()
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {name:14s} - {msg}")
        if not ok:
            all_ok = False
    elapsed = time.monotonic() - t0
    overall = "PASS" if all_ok else "FAIL"
    print(f"=== HASIL: {overall} ({elapsed:.2f}s) ===")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
