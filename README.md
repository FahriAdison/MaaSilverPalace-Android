<div align="center">

<img src="docs/icon.png" width="120" alt="MaaSilverPalace-Android icon" />

# MaaSilverPalace-Android

Non-root **Silver Palace Android** daily automation assistant powered by **MaaFramework 6.0**, `ppocr_v5`, OpenCV, and `Maatouch` — built for **Termux** / Linux CLI (`com.elementagames.silverpalace.google`, `1280×720` landscape).

[![MaaFramework](https://img.shields.io/badge/MaaFramework-6.0.0-4c8bf5?style=flat-square)](https://github.com/MaaXYZ/MaaFramework)
[![Android](https://img.shields.io/badge/Android-12%20Non--Root-3ddc84?style=flat-square&logo=android&logoColor=white)](#benchmark--tested-environment)
[![Python](https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python&logoColor=white)](#quick-start)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-d6b16a?style=flat-square)](https://github.com/FahriAdison/MaaSilverPalace-Android/releases)

**English** | [Bahasa Indonesia](README.id.md)

[Website & Docs](https://fahriadison.github.io/MaaSilverPalace-Android/) · [Releases](https://github.com/FahriAdison/MaaSilverPalace-Android/releases) · [Features](#features) · [Account Safety](#account-safety-guardrails) · [Quick Start](#quick-start) · [CLI Reference](#cli-reference) · [Project Structure](#project-structure)

</div>

> [!WARNING]
> **Experimental & Educational Disclaimer** — This project is under active development strictly for educational, non-commercial research into external Android UI automation using ADB + Computer Vision / OCR (`MinicapStream` + `ppocr_v5` + `Maatouch`). It does **not** modify APK files, inject code, hook processes, or read game memory. Use entirely at your own risk in accordance with the game's Terms of Service.

> [!NOTE]
> Pipelines, coordinates, and OCR patterns are calibrated for **Silver Palace Android `v1.0.0.41` (Indonesian UI, `1280×720` landscape)**. For architecture notes, full UI mapping, and ecosystem comparisons, see [DESIGN.md](DESIGN.md), [EXPLORATION_ATLAS.md](EXPLORATION_ATLAS.md), and [UPGRADE_BENCHMARK.md](UPGRADE_BENCHMARK.md) *(written in Indonesian)*.

---

## Features

### 1. Zero-Spend Daily Suite (`--task all`)
Every module in `--task all` is strictly **zero-spend** (never consumes *Vitality*, *Waktu Luang* / Free Time, or premium currency):

| CLI Task | Pipeline Entry | Test Status | Summary |
| :--- | :--- | :---: | :--- |
| `startup` | `SP_StartupAndLogin` | **Live passed (cold & warm)** | Clears *Title Screen* (`TAP`/`TO`/`START`), waits out loading screens, and verifies `SP_InWorld_Anchor`. Warm `1.25s`; cold-start `54–70s`. |
| `mail` | `SP_ClaimMailAndCheckIn` | **Live passed** | Checks `Mail` (`SP_MailClaimBright` skips when dimmed), then dynamically scans whitelisted **`Peristiwa Kota`** tabs (`Deduksi 14 Hari`, `Login Pembukaan`, `Jejak Pertumbuhan`), including `Belum Diklaim` buttons, while hard-blocking gacha/lottery tabs. |
| `roam` | `SP_ClaimDailyRoam` | **Live passed** | Opens `Agenda -> Jelajah Kota`, claims finished `Klaim`/`Ambil` tasks (never taps `Pergi`), and detects unclaimed `20–100` activity milestones (both bright white-blue and gold; clicking `20` claims all ready milestones at once). |
| `estate` | `SP_ClaimEstate` | **Live passed** | Handles tutorial carousels, reads `Bisa Diklaim Sekarang`, and claims `Properti Kota` income only when `> 0`. |
| `pass` | `SP_ClaimDetectivePass` | **Live passed** | Opens `Truthfinder's Warrant` → `Riwayat` (`Harian`/`Mingguan`/`Periode Ini`) → `Jurnal`, with `Ambil Semua` strictly scoped to `[700, 628, 240, 60]`. |
| `achievements` | `SP_ClaimAchievements` | **Live passed** | Full-grid OCR on Menu Page 2 → `Pencapaian` → clicks `Ambil Semua` only when active/bright (`max >= 180, p90 >= 120`). |
| `explore` | `SP_ClaimExplore` | **Live passed** | Full-grid OCR on Menu Page 2 → **`Eksplorasi Kota`**, scans all 3 districts (`Morgue Street`, `Four Crowns Street`, `Dayfair Way`) via Sobel-edge `explore_gift_badge.png` matching (sky-immune), opens ready sub-areas, claims glowing `20/40/60/80%` milestone circles (3-state `ready`/`claimed`/`locked`), dismisses `Diperoleh`, and exits via `Close X` (detail screen lacks `Home`). |
| `newspaper` | `SP_DailyNewspaper` | **Live passed** | Full-grid OCR on Menu Page 2 → `Telusuri`, clears tutorial carousel, drags 4 article slots, submits `Serahkan Plat Cetak` → `Konfirmasi` → `Selesaikan Pekerjaan` (`+20,000 Ounce` free/day). Exits via `Close X`. |
| `freetime` | `SP_ReadFreeTime` | **Live passed (read-only)** | Reads `Waktu Luang: X/300` in `Kabar Kota` without touching the `+` refill icon. |
| `farming` | `SP_DailyFarmingCheck` | **Live passed (read-only)** | Reads `Vitality: X/240` in `Agenda -> Ajang Uji` without touching the `+` refill icon or starting combat. |
| `home` *(helper)* | `SP_ReturnToHome` | **Live passed** | Universal recovery to `SP_InWorld_Anchor`: dismisses `Diperoleh` pop-ups, uses `Close X` fallback, and includes `SP_Reconnect_Confirm` (`Kode Error: 66`), `SP_Refill_Cancel`, `SP_ParryAssist_Cancel`, `SP_Trial_ResultExit`, `SP_Coffee_ConfirmLeave`, and `SP_Coffee_SettlementExit`. |

### 2. Opt-In Auto Modules (Excluded from `--task all`)
Modules that spend activity resources (*Waktu Luang* or normal *Vitality*) remain strictly **opt-in**:

| CLI Task | Key Flags | Test Status | Summary |
| :--- | :--- | :---: | :--- |
| `coffee` | `--max-coffee-runs`, `--coffee-stage`, `--coffee-skip-reward` | **Live passed (`auto` Stage 3 & Stage 1)** | 2D **`Kedai Kopi` (Coffeehouse)** solver using **zero-OCR OpenCV self-template matching** (`0.55 × multi-scale TM_CCOEFF_NORMED + 0.45 × HS histogram`, live scores `0.84–0.95`). Supports `--coffee-stage auto` (highest unlocked). Live verified: Stage 1 (`14` cups, `+4,000 Ounce`, `-4 Waktu Luang`) & Stage 3 `Perpaduan Kopi dan Susu` (`15` cups, skip-reward `142.35s`, `Waktu Luang` kept at `86/300`). Auto-skips when `Waktu Luang < cost`. |
| `bounty` | — | **Live passed (read-only)** | Checks Menu Page 2 → **`Riwayat Bounty`** (empty vs active tracking targets) without entering combat or purchases. Note: `Pertukaran Barang Unik` opens `Argent Docks` shop and remains hard-blocked. |
| `partner` | — | **Live passed (4/4 claimed)** | Menu P1 → **`Partner`** (adaptive load), detects red-dot right-rail avatars (`x≈1182`), claims free **`Imbalan`** (`Level Keakraban`) reward squares (**hard-blocks `Kado`** gift button & text), and checks `Keliling Silvernia` quota. Live verified: claimed `Tinsley`, `Alf`, `Cynthia II`, `Gratia` (`49.28s`). |
| `progress` | — | **Live passed (read-only)** | Snapshots **`Rencana Bertahap`** (phase progress + `100 Crystal` reward), **`Komisi -> Pengembangan Bisnis`** (`Hilbert's Hotel`, `Package Locator`, `Misi Bounty`), and **`Eksperimen Pikiran`** (`Brainstorm` timer & `Ongoing Project` stars). |
| `audit` | — | **Live passed (read-only)** | Counts remaining `10 Crystal` rows in **`Pola Tempur`** (`Pelatihan Dasar` + `Pelatihan Khusus`, up to `100 Crystal`) and checks **`Talent -> Equestrian Skill`** red-dot status without upgrading or starting combat. |
| `gambit` | `--gambit-mode advisor` | **Live passed (read-only)** | Enters **`Scarlet Gambit` (Red Vine Duel)** Lobby, reads opponent progress & `Waktu Luang` (stops left of `+`), exits with 2-frame debounce, and ships a pure-Python poker hand evaluator (`evaluate_best_hand()`). Hard-blocks `Transaksi Rahasia`. |
| `farm` | `--farm-stage exp\|motive\|both`, `--farm-vitality N`, `--farm-tier auto\|1\|2\|3` | **Live passed (`240 -> 1/240`)** | Auto-farms **`Ajang Uji → Persiapan Harian`** (`Combat Training` / `Motive Analysis`) using **normal Vitality only** (`×2=60` / `×1=30` beacon claim). Live verified **`240/240 -> 1/240` (`684.83s`)**: `Combat Training #3` (`2× ×2 = 120v`) + `Motive Analysis #3` (`2× ×2 = 120v`). Auto-drops tier on `auto` after failure/timeout, stops safely if `Vitality < 30` or after 2 consecutive Tier 1 fails, auto-cancels `Ganti Mode` (Parry assist) via `Batal`, and exits `Ajang Uji Berhasil` cleanly. |

---

## Account Safety Guardrails

Account safety is enforced across both pipeline JSON definitions and Python custom actions:

- **Hard Redlines (`agent/safety.py`)** — strictly forbidden from clicking or confirming:
  - `Revelation` (gacha/pulls, incl. Overworld HUD zone `x=878..956`), `Toko`, `Argent Docks` (including `Pertukaran Barang Unik`), `Transaksi Rahasia` (in `Scarlet Gambit`), `Kado` / `Beri Kado` (in `Partner`), `Uraikan` (salvage Motive in `Tas`), `Pembelian Level`, `Buka Beacon of Truth`, `Beli Jon's Pizza`.
  - Gacha/lottery tabs inside `Peristiwa Kota`: **`Merengkuh Gemintang`** & **`Debut Rekan`** (explicitly blocked by `SP_EventTabBlocked`, always checked before `SAFE_EVENT_TABS`).
  - `+` refill icons for `Vitality` / `Waktu Luang`, Crystals, or stamina recovery items (`SP_Refill_Cancel` active across all 17 pipelines).
  - Destructive actions: `Bersihkan Mail` / `Hapus`, gear salvage/recycle, or leaving friends/guilds (`Aliansi Detektif`).
- **3-Layer Refill Cancel Guard** (added after discovering the `Operasional Selesai` `+` refill icon sits at the exact coordinates of Lobby `Close X (1184, 39)`):
  1. `SP_Overlay_Dismiss` ignores static `Item Diperoleh` text so it only dismisses genuine reward pop-ups.
  2. `_exit_lobby_to_world()` verifies the `Operasional Biasa` header before pressing `Close X (1184, 39)`.
  3. **`SP_Refill_Cancel`** + `REDLINE_PATTERNS` automatically press **`Batal`** whenever a `Tambahkan Waktu Luang` / refill modal appears (never `Konfirmasi`).
- **Anti-Stuck & Diagnostics**: every task enforces bounded `timeout` / `max_hit`, handles disconnects (`SP_Reconnect_Confirm` for `Kode Error: 66`), and saves failure screenshots to `scratch/errors/` (gitignored).
- **Privacy Guard**: no emails, account names, UIDs, or tokens are ever stored in the repository, and saved error/debug screenshots automatically black out the bottom-left UID region (`x=0..260, y=680..720` at `1280×720`, inspired by `yiboTvT/ok-spa`) without modifying raw CV/OCR frames (`--no-mask-uid` to disable).
- **Structured Run Reports**: prints module statuses, total elapsed time, `Vitality` / `Waktu Luang` snapshots, and triggered claim/guard actions at the end of every run, and writes a privacy-safe JSON report to `scratch/reports/` (`--no-report` to disable).

---

## Benchmark & Tested Environment

| Component | Tested Value |
| :--- | :--- |
| **Device** | Redfinger CloudPhone (`Android 12`, non-root, `1280×720` landscape) |
| **Stack** | Python `3.12`, `MaaFw 6.0.0`, `ppocr_v5` (CPU), `opencv-python`, `numpy` |
| **Screencap Benchmark** | **`MinicapStream` `29.1 ms` avg** (default) · `MinicapDirect` `129.2 ms` · `RawWithGzip` `298.6 ms` · `Encode` `603.0 ms` · `RawByNetcat` timeout `15s` (excluded) |
| **Input Backend** | **`Maatouch`** (default, fallback `--input adbshell`). `MinitouchAndAdbKey` is excluded because it hangs on Redfinger. |
| **Default IME** | Automatically preserved as **Gboard** (`ensure_gboard_ime()`) |
| **Redfinger Quirks** | Automatic `adb devices` alias deduplication via `ro.serialno` + landscape auto-reconnect if `MinicapStream` attaches while the display is still portrait |

---

## Quick Start

### Prerequisites
- Python 3.12 with `maafw==6.0.0`, `opencv-python`, and `numpy` (see [requirements.txt](requirements.txt)).
- `adb` connected to a `1280×720` landscape Android device.
- `ppocr_v5` OCR models (`det.onnx`, `rec.onnx`, `keys.txt`) under `assets/resource/model/ocr/` *(automatically symlinked from the local `MaaMCP` cache if present)*.
- Do **not** run `MaaMCP` or Mobilerun concurrently with `runner.py` (avoids `minicap`/input daemon conflicts).

### Installation & Optional Config Profile
```bash
git clone https://github.com/FahriAdison/MaaSilverPalace-Android.git
cd MaaSilverPalace-Android
pip install -r requirements.txt
cp config.example.json config.json   # optional; gitignored local defaults (CLI flags override config.json)
```
*(In the Redfinger `uv`/`MaaMCP` setup, invoke `/root/.local/share/uv/tools/maa-mcp/bin/python` directly.)*

---

## CLI Reference

```bash
PY=/root/.local/share/uv/tools/maa-mcp/bin/python

# List all tasks and groups
$PY runner.py --list

# Check device connection and task list without sending game actions (safe)
$PY runner.py --task all --dry-run

# Zero-Spend Daily Suite (default)
$PY runner.py --task all

# Groups & individual tasks
$PY runner.py --task phase1        # startup + mail
$PY runner.py --task phase4b       # achievements + newspaper + freetime + mail
$PY runner.py --task daily         # full daily suite without startup
$PY runner.py --task home          # universal recovery -> Overworld
$PY runner.py --task mail          # Mail + Peristiwa Kota (safe whitelist)
$PY runner.py --task roam          # Agenda -> Jelajah Kota (+ milestones 20-100)
$PY runner.py --task estate        # Properti Kota
$PY runner.py --task pass          # Truthfinder's Warrant (Riwayat & Jurnal)
$PY runner.py --task achievements  # Menu P2 (full-grid OCR) -> Pencapaian
$PY runner.py --task explore       # Menu P2 -> Eksplorasi Kota (milestone 20-80%)
$PY runner.py --task newspaper     # Menu P2 (full-grid OCR) -> Telusuri
$PY runner.py --task freetime      # Read Waktu Luang (X/300) read-only
$PY runner.py --task farming       # Read Vitality (X/240) read-only

# Opt-in: Auto Kedai Kopi (2D mini-game)
$PY runner.py --task coffee --coffee-stage auto --max-coffee-runs 1 --coffee-skip-reward
$PY runner.py --task coffee --coffee-stage auto --max-coffee-runs 1 --no-coffee-skip-reward
$PY runner.py --task coffee --max-coffee-runs 1
$PY runner.py --task coffee --coffee-stage 1 --max-coffee-runs 3
# BooleanOptionalAction override example (true -> false from config.json)
$PY runner.py --task all --no-no-launch

# Opt-in: Read-only Bounty, Partner, Progress, Audit & Scarlet Gambit Advisor
$PY runner.py --task bounty
$PY runner.py --task partner
$PY runner.py --task progress
$PY runner.py --task audit
$PY runner.py --task gambit --gambit-mode advisor

# Opt-in: Auto-Farm Ajang Uji (Persiapan Harian)
$PY runner.py --task farm                                            # both (split 180 Vitality)
$PY runner.py --task farm --farm-stage both --farm-vitality 240 --farm-tier auto
$PY runner.py --task farm --farm-stage exp --farm-vitality 90 --farm-tier 1
$PY runner.py --task farm --farm-stage motive --farm-vitality 90 --farm-tier auto

# Backend, config & logging options
$PY runner.py --config config.json --task all
$PY runner.py --task all --input adbshell --log-file daily.log --no-report
$PY runner.py --task all --no-mask-uid
```

### Example Daily Schedule (Cron / Termux)
```cron
30 5 * * * cd /root/maa-silver-palace-android && /root/.local/share/uv/tools/maa-mcp/bin/python runner.py --task all --log-file /root/maa-silver-palace-android/daily.log
```

---

## Project Structure

```text
MaaSilverPalace-Android/
├── docs/
│   └── icon.png                   # Local project icon (160×160 RGBA PNG)
├── agent/
│   ├── __init__.py
│   ├── audit.py                   # Opt-in read-only Pola Tempur (100-Crystal) & Talent Equestrian audit
│   ├── bounty.py                  # Opt-in read-only Riwayat Bounty checker
│   ├── coffeehouse.py             # 2D Coffeehouse solver (zero-OCR OpenCV, --coffee-stage auto, 2-frame debounce, EN+ID)
│   ├── config.py                  # Centralized config.json loader (defaults -> config -> CLI)
│   ├── device.py                  # ADB discovery/dedup, landscape reconnect, MinicapStream + Maatouch, Gboard guard
│   ├── explore.py                 # Zero-spend Eksplorasi Kota auto-claim (Sobel badge + 3-state milestone)
│   ├── farming.py                 # Opt-in Ajang Uji auto-farm (Persiapan Harian, quest-agnostic Overworld, 2-frame debounce)
│   ├── gambit.py                  # Opt-in read-only Scarlet Gambit advisor + pure-Python poker hand evaluator
│   ├── logger.py                  # Structured logger [STEP]/[OCR]/[MATCH]/[SKIP]/[DONE]/[WARN]/[ERROR]
│   ├── partner.py                 # Zero-spend Partner affinity/Imbalan claimer (hard-blocks Kado)
│   ├── privacy.py                 # Bottom-left UID redaction for saved debug/error screenshots
│   ├── progress.py                # Opt-in read-only Rencana Bertahap, Bisnis & Brainstorm tracker
│   ├── report.py                  # End-of-run summary formatter & privacy-safe JSON report writer
│   ├── safety.py                  # Redline regex patterns, Peristiwa Kota whitelist/blocklist & IME constants
│   └── tasks.py                   # Tasker wrapper + CustomRecognition / CustomAction registry
├── assets/resource/
│   ├── pipeline/                  # 17 JSON pipelines (144 nodes, 0 dangling)
│   │   ├── common.json            # Anchors, Recovery v2 (Pengumuman, scrim filter, back arrow), HUD O(1) shortcuts, guards
│   │   ├── startup.json           # Title Screen -> Overworld
│   │   ├── mail_checkin.json      # Mail + dynamic Peristiwa Kota (safe whitelist, Baru-badge hardened)
│   │   ├── daily_roam.json        # Agenda -> Jelajah Kota + milestones (O(1) HUD fast-nav)
│   │   ├── estate.json            # Properti Kota
│   │   ├── pass.json              # Truthfinder's Warrant
│   │   ├── achievements.json      # Pencapaian (full-grid Menu P2 OCR)
│   │   ├── explore.json           # Eksplorasi Kota (full-grid Menu P2 OCR, milestone 20-80%)
│   │   ├── newspaper.json         # Telusuri (full-grid Menu P2 OCR + carousel guard)
│   │   ├── freetime.json          # Kabar Kota (Waktu Luang read-only)
│   │   ├── farming.json           # Read-only Vitality check + opt-in SP_FarmAjangUji
│   │   ├── coffee.json            # Opt-in Auto Kedai Kopi (--coffee-stage auto)
│   │   ├── bounty.json            # Opt-in read-only Riwayat Bounty check
│   │   ├── partner.json           # Opt-in zero-spend Partner Imbalan safe claim
│   │   ├── progress.json          # Opt-in read-only Rencana Bertahap / Bisnis / Brainstorm tracker
│   │   ├── audit.json             # Opt-in read-only Talent & Pola Tempur audit
│   │   └── gambit.json            # Opt-in read-only Scarlet Gambit advisor
│   ├── image/                     # 6 clean templates (hud_attack_core, ui_home_icon, ui_close_star, ui_back_arrow, menu_mail_icon, explore_gift_badge)
│   └── model/ocr/                 # Local ppocr_v5 cache/symlink (gitignored)
├── .agents/skills/pipeline-guide/ # Agent skill workflow for pipeline editing
├── tools/
│   ├── inspect_screen.py          # Live/offline OCR + RGB/HSV ROI + regex inspector (read-only)
│   └── burst_capture.py           # Read-only MinicapStream frame-diff ROI analyzer
├── scripts/
│   └── verify_repo.py             # One-command gatekeeper (py_compile, JSON/ROI, unit tests, privacy)
├── tests/
│   └── test_offline.py            # Offline unit tests (zero ADB, zero network)
├── runner.py                      # CLI entry point
├── config.example.json            # Sample config profile (copy to gitignored config.json)
├── AGENTS.md                      # Rules, redlines & verified Android UI quirks for agents
├── GLOSSARY.md                    # Cross-language UI glossary (ID ↔ EN ↔ CN)
├── DESIGN.md                      # Architecture & technical benchmarks (Indonesian)
├── EXPLORATION_ATLAS.md           # Full Android UI map (Indonesian)
├── UPGRADE_BENCHMARK.md           # GitHub ecosystem comparison & upgrade matrix (Indonesian)
├── LICENSE                        # GNU GPLv3
├── README.md                      # English README
├── README.id.md                   # Indonesian README
├── requirements.txt
└── .gitignore                     # Ignores scratch/, *.log, .venv/, __pycache__/, *.onnx
```

---

## Developer / Agent Tooling

An offline-friendly **Agent DevKit** speeds up pipeline iteration and keeps commits safe:

- **[AGENTS.md](AGENTS.md)** & **[.agents/skills/pipeline-guide/SKILL.md](.agents/skills/pipeline-guide/SKILL.md)**: concise project rules, permanent zero-spend redlines, verified Android UI quirks, and step-by-step pipeline calibration workflow.
- **[GLOSSARY.md](GLOSSARY.md)**: cross-language UI glossary (**Bahasa Indonesia ↔ English ↔ Mandarin CN**) for mapping PC reference repos to Android ID labels.
- **Screen Inspector & Burst Diff** *(read-only, UID auto-masked)*:
  ```bash
  PY=/root/.local/share/uv/tools/maa-mcp/bin/python
  $PY tools/inspect_screen.py --live --roi 1005,18,78,40
  $PY tools/inspect_screen.py --image scratch/step3_unique/ --regex "(?i)eksplorasi|memory"
  $PY tools/burst_capture.py --frames 8 --interval-ms 120
  ```
- **One-Command Gatekeeper** (`py_compile`, pipeline JSON/duplicates/dangling/`1280×720` ROI bounds, custom registry, `SP_Refill_Cancel` matrix, `REDLINE_PATTERNS` coverage, `config.example.json` wiring, offline unit tests, and tracked-file privacy scan):
  ```bash
  python3 scripts/verify_repo.py
  ```

---

## Limitations & Roadmap

- **Latest full live check**: `--task all` passed **`9/9` (`308.71s`)** including live daily-reset claims on `Peristiwa Kota`, `Jelajah Kota` tasks & `20–100` milestones, and `Truthfinder's Warrant` (`Riwayat Harian`/`Mingguan`/`Periode Ini` + `Jurnal`).
- **Language & resolution scope**: tuned for Indonesian UI at `1280×720` landscape (with basic EN regex fallbacks on key headers & Coffeehouse).
- **`coffee` Stages 4–6**: Stage 1 (`Panduan Pemula`) and Stage 3 (`Perpaduan Kopi dan Susu` via `--coffee-stage auto`, `15` cups, skip-reward `142.35s`) are live-verified; Stages 4–6 remain locked on the test account and dump debug frames to `scratch/coffee/` when unknown screens/QTEs appear.
- **`farm` CLI end-to-end**: live-verified **`240/240 -> 1/240`** (`684.83s`) across `Combat Training #3` (`120v`) and `Motive Analysis #3` (`120v`) using normal Vitality only.
- **Explored read-only (not automated yet)**: see [EXPLORATION_ATLAS.md §6](EXPLORATION_ATLAS.md#6-eksplorasi-mandiri-fitur-unik-di-luar-5-repo-komunitas-pc--pembaruan-step-23) for `Gabungkan Material`, `Memory Vault`, `Komisi` (`Hilbert's Hotel` unlock quest), `Eksperimen Pikiran`, `Pola Tempur`, `Turnamen Berkuda Kerajaan`, `Ungkap Personel Berbahaya`, `Ganti Mount`, `Sparrow Mail`, and `Ensiklopedia Tutorial`.

---

## Acknowledgements

This project builds on ideas and tooling from the following open-source projects:
- [`MaaXYZ/MaaFramework`](https://github.com/MaaXYZ/MaaFramework) — JSON pipeline automation engine & `ppocr_v5` OCR runtime.
- [`ArsvineZhu/MaaSilverPalace`](https://github.com/ArsvineZhu/MaaSilverPalace) — HSM design, zero-OCR Coffeehouse strategy, and zero-spend guardrail principles.
- [`yiboTvT/ok-spa`](https://github.com/yiboTvT/ok-spa) — daily task ordering and fresh-frame `return_home` recovery patterns.
- [`Xicheng-Z/ok-sp`](https://github.com/Xicheng-Z/ok-sp) — separation of read-only vs claim flows and strict text verification.

---

## License

Licensed under the [GNU General Public License v3.0](LICENSE) (`GPL-3.0`).
