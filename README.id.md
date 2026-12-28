<div align="center">

<img src="docs/icon.png" width="120" alt="MaaSilverPalace-Android icon" />

# MaaSilverPalace-Android

Asisten **daily automation** non-root untuk **Silver Palace Android** (`com.elementagames.silverpalace.google`, `1280×720` landscape), dibangun di atas **MaaFramework 6.0**, `ppocr_v5`, OpenCV, dan `Maatouch` untuk **Termux** / Linux CLI.

[![MaaFramework](https://img.shields.io/badge/MaaFramework-6.0.0-4c8bf5?style=flat-square)](https://github.com/MaaXYZ/MaaFramework)
[![Android](https://img.shields.io/badge/Android-12%20Non--Root-3ddc84?style=flat-square&logo=android&logoColor=white)](#benchmark--lingkungan-teruji)
[![Python](https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python&logoColor=white)](#quick-start)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-d6b16a?style=flat-square)](https://github.com/FahriAdison/MaaSilverPalace-Android/releases)

[English](README.md) | **Bahasa Indonesia**

[Website & Docs](https://fahriadison.github.io/MaaSilverPalace-Android/) · [Releases](https://github.com/FahriAdison/MaaSilverPalace-Android/releases) · [Fitur](#fitur) · [Keamanan Akun](#account-safety-guardrails) · [Quick Start](#quick-start) · [Perintah CLI](#daftar-perintah-cli) · [Struktur Proyek](#struktur-proyek)

</div>

> [!WARNING]
> **Disclaimer Eksperimental** — Proyek ini berada dalam tahap pengembangan aktif untuk pembelajaran dan otomatisasi UI eksternal berbasis ADB + Computer Vision / OCR (`MinicapStream` + `ppocr_v5` + `Maatouch`). Tidak ada modifikasi file APK, injeksi proses, maupun pembacaan memori game. Seluruh penggunaan berada pada tanggung jawab pengguna sesuai *Terms of Service* game.

> [!NOTE]
> Pipeline, koordinat, dan pola OCR dikalibrasi untuk **Silver Palace Android `v1.0.0.41` (UI Bahasa Indonesia, `1280×720` landscape)**. Untuk detail desain, pemetaan UI, dan perbandingan ekosistem GitHub, lihat [DESIGN.md](DESIGN.md), [EXPLORATION_ATLAS.md](EXPLORATION_ATLAS.md), dan [UPGRADE_BENCHMARK.md](UPGRADE_BENCHMARK.md).

---

## Fitur

### 1. Zero-Spend Daily Suite (`--task all`)
Seluruh modul di grup `--task all` bersifat **zero-spend** (tidak menghabiskan *Vitality*, *Waktu Luang*, maupun mata uang premium):

| Task CLI | Pipeline Entry | Status Uji | Ringkasan |
| :--- | :--- | :---: | :--- |
| `startup` | `SP_StartupAndLogin` | **Lulus live (cold & warm)** | Lewati *Title Screen* (`TAP`/`TO`/`START`), tunggu loading, verifikasi anchor `SP_InWorld_Anchor`. Warm `1.25s`; cold-start `54–70s`. |
| `mail` | `SP_ClaimMailAndCheckIn` | **Lulus live** | Cek `Mail` (`SP_MailClaimBright` skip saat dimmed) lalu kunjungi tab whitelist **`Peristiwa Kota`** secara dinamis (`Deduksi 14 Hari`, `Login Pembukaan`, `Jejak Pertumbuhan`), termasuk tombol `Belum Diklaim` & hard-block tab gacha/undian. |
| `roam` | `SP_ClaimDailyRoam` | **Lulus live** | Buka `Agenda -> Jelajah Kota`, klaim task `Klaim`/`Ambil` (tolak `Pergi`), dan deteksi otomatis lingkaran milestone `20–100` (putih-biru terang maupun emas; 1 klik di `20` mengklaim seluruh milestone). |
| `estate` | `SP_ClaimEstate` | **Lulus live** | Tangani tutorial carousel, baca `Bisa Diklaim Sekarang`, klaim pendapatan `Properti Kota` hanya jika `> 0`. |
| `pass` | `SP_ClaimDetectivePass` | **Lulus live** | Masuk `Truthfinder's Warrant` → `Riwayat` (`Harian`/`Mingguan`/`Periode Ini`) → `Jurnal`, ROI `Ambil Semua` terkunci ketat di `[700, 628, 240, 60]`. |
| `achievements` | `SP_ClaimAchievements` | **Lulus live** | OCR seluruh grid Menu Page 2 → `Pencapaian` → klik `Ambil Semua` hanya jika tombol aktif/terang (`max >= 180, p90 >= 120`). |
| `explore` | `SP_ClaimExplore` | **Lulus live** | OCR seluruh grid Menu Page 2 → **`Eksplorasi Kota`**, pindai 3 distrik (`Morgue Street`, `Four Crowns Street`, `Dayfair Way`) via Sobel `explore_gift_badge.png` (kebal langit terang), buka sub-area siap klaim, klaim milestone menyala `20/40/60/80%` (`ready`/`claimed`/`locked`), tutup `Diperoleh`, dan keluar via `Close X` (detail tanpa ikon `Home`). |
| `newspaper` | `SP_DailyNewspaper` | **Lulus live** | OCR seluruh grid Menu Page 2 → `Telusuri`, tangani tutorial carousel, drag 4 slot artikel, `Serahkan Plat Cetak` → `Konfirmasi` → `Selesaikan Pekerjaan` (`+20,000 Ounce` gratis/hari). Keluar via `Close X`. |
| `freetime` | `SP_ReadFreeTime` | **Lulus live (read-only)** | Baca `Waktu Luang: X/300` di `Kabar Kota` tanpa menyentuh ikon `+` refill. |
| `farming` | `SP_DailyFarmingCheck` | **Lulus live (read-only)** | Baca `Vitality: X/240` di `Agenda -> Ajang Uji` tanpa menyentuh ikon `+` refill atau memulai battle. |
| `home` *(helper)* | `SP_ReturnToHome` | **Lulus live** | Recovery universal ke `SP_InWorld_Anchor`: auto-dismiss `Diperoleh`, `Close X` fallback, `SP_Reconnect_Confirm` (`Kode Error: 66`), `SP_Refill_Cancel`, `SP_ParryAssist_Cancel`, `SP_Trial_ResultExit`, `SP_Coffee_ConfirmLeave`, & `SP_Coffee_SettlementExit`. |

### 2. Opt-In Auto Modules (Di Luar `--task all`)
Modul yang mengonsumsi resource aktivitas (`Waktu Luang` atau `Vitality` normal) sengaja dipisahkan sebagai **opt-in**:

| Task CLI | Flag Utama | Status Uji | Ringkasan |
| :--- | :--- | :---: | :--- |
| `coffee` | `--max-coffee-runs`, `--coffee-stage`, `--coffee-skip-reward` | **Lulus live (`auto` Stage 3 & Stage 1)** | Mini-game 2D **`Kedai Kopi` (Coffeehouse)** dengan **zero-OCR OpenCV self-template matching** (`0.55 × multi-scale TM_CCOEFF_NORMED + 0.45 × HS histogram`, skor `0.84–0.95`). Mendukung `--coffee-stage auto` (stage tertinggi terbuka). Teruji live: Stage 1 (`14` gelas, `+4,000 Ounce`, `-4 Waktu Luang`) & Stage 3 `Perpaduan Kopi dan Susu` (`15` gelas, skip-reward `142.35s`, `Waktu Luang` tetap `86/300`). Auto-skip bila `Waktu Luang < biaya`. |
| `bounty` | — | **Lulus live (read-only)** | Cek Menu Page 2 → **`Riwayat Bounty`** (kosong vs target aktif) tanpa combat/belanja. Catatan: `Pertukaran Barang Unik` membuka toko `Argent Docks` dan tetap diblokir keras. |
| `partner` | — | **Lulus live (4/4 klaim)** | Menu P1 → **`Partner`** (loading adaptif), deteksi avatar red-dot kanan (`x≈1182`), klaim hadiah gratis **`Imbalan`** (`Level Keakraban`, **hard-block `Kado`**), dan cek kuota `Keliling Silvernia`. Teruji live: klaim `Tinsley`, `Alf`, `Cynthia II`, `Gratia` (`49.28s`). |
| `progress` | — | **Lulus live (read-only)** | Snapshot **`Rencana Bertahap`** (fase & hadiah `100 Crystal`), **`Komisi -> Pengembangan Bisnis`** (`Hilbert's Hotel`, `Package Locator`, `Misi Bounty`), dan **`Eksperimen Pikiran`** (timer `Brainstorm` & bintang `Ongoing Project`). |
| `audit` | — | **Lulus live (read-only)** | Hitung baris reward `10 Crystal` tersisa di **`Pola Tempur`** (`Pelatihan Dasar` + `Pelatihan Khusus`, hingga `100 Crystal`) dan cek red-dot **`Talent -> Equestrian Skill`** tanpa upgrade/combat. |
| `gambit` | `--gambit-mode advisor` | **Lulus live (read-only)** | Masuk Lobby **`Scarlet Gambit` (Red Vine Duel)**, baca progres lawan & `Waktu Luang` (berhenti kiri `+`), keluar dengan debounce 2-frame, dan menyediakan evaluator poker pure-Python (`evaluate_best_hand()`). Memblokir keras `Transaksi Rahasia`. |
| `farm` | `--farm-stage exp\|motive\|both`, `--farm-vitality N`, `--farm-tier auto\|1\|2\|3` | **Lulus live (`240 -> 1/240`)** | Auto-farm **`Ajang Uji → Persiapan Harian`** (`Combat Training` / `Motive Analysis`). Memakai **Vitality normal** via beacon `×2=60` / `×1=30`. Teruji live **`240/240 -> 1/240` (`684.83s`)**: `Combat Training #3` (`2× ×2 = 120v`) + `Motive Analysis #3` (`2× ×2 = 120v`). Auto-turun tier pada `auto` bila gagal/timeout, berhenti bila sisa `Vitality < 30` atau gagal 2× di Tier 1, otomatis tekan `Batal` pada dialog `Ganti Mode` (bantuan Parry), dan keluar bersih dari `Ajang Uji Berhasil`. |

---

## Account Safety Guardrails

Keamanan akun adalah prioritas utama di seluruh pipeline dan custom action:

- **Hard Redlines (`agent/safety.py`)** — dilarang keras menyentuh atau mengonfirmasi:
  - `Revelation` (gacha/pull, termasuk zona HUD Overworld `x=878..956`), `Toko`, `Argent Docks` (termasuk `Pertukaran Barang Unik`), `Transaksi Rahasia` (di `Scarlet Gambit`), `Kado` / `Beri Kado` (di `Partner`), `Uraikan` (salvage Motive di `Tas`), `Pembelian Level`, `Buka Beacon of Truth`, `Beli Jon's Pizza`.
  - Tab undian/gacha di `Peristiwa Kota`: **`Merengkuh Gemintang`** & **`Debut Rekan`** (diblokir eksplisit oleh `SP_EventTabBlocked`, selalu dicek sebelum `SAFE_EVENT_TABS`).
  - Ikon `+` refill `Vitality` / `Waktu Luang`, Crystal, maupun item penambah stamina (`SP_Refill_Cancel` aktif di seluruh 17 pipeline).
  - Aksi destruktif: `Bersihkan Mail` / `Hapus`, salvage/recycle gear, keluar teman/guild (`Aliansi Detektif`).
- **3-Layer Refill Cancel Guard** (ditemukan saat kalibrasi `Kedai Kopi` karena ikon `+` di `Operasional Selesai` berada tepat di koordinat `Close X` Lobby `(1184, 39)`):
  1. `SP_Overlay_Dismiss` menolak teks statis `Item Diperoleh` (hanya menutup overlay reward asli).
  2. `_exit_lobby_to_world()` wajib memverifikasi header `Operasional Biasa` sebelum menekan `Close X (1184, 39)`.
  3. **`SP_Refill_Cancel`** + `REDLINE_PATTERNS` otomatis menekan **`Batal`** bila modal `Tambahkan Waktu Luang` / refill pernah terbuka (nol klik `Konfirmasi`).
- **Auto-Dismiss & Anti-Stuck**: setiap task memiliki batas `timeout`, `max_hit`, pengecekan `SP_Reconnect_Confirm` (`Kode Error: 66`), dan otomatis menyimpan screenshot error ke `scratch/errors/` (di-gitignore).
- **Guard Privasi**: tidak menyimpan email, nama akun, UID, maupun token ke repositori, serta otomatis memasker hitam area UID pojok kiri bawah (`x=0..260, y=680..720` pada `1280×720`, terinspirasi `yiboTvT/ok-spa`) pada setiap screenshot error/debug tanpa mengubah frame mentah CV/OCR (`--no-mask-uid` untuk mematikan).
- **Laporan Akhir Terstruktur**: mencetak status tiap modul, durasi total, snapshot `Vitality` & `Waktu Luang`, daftar klaim/guard yang terpicu, serta menyimpan laporan JSON aman ke `scratch/reports/` (`--no-report` untuk mematikan).

---

## Benchmark & Lingkungan Teruji

| Komponen | Nilai Teruji |
| :--- | :--- |
| **Perangkat** | Redfinger CloudPhone (`Android 12`, non-root, `1280×720` landscape) |
| **Stack** | Python `3.12`, `MaaFw 6.0.0`, `ppocr_v5` (CPU), `opencv-python`, `numpy` |
| **Screencap Benchmark** | **`MinicapStream` `29.1 ms` avg** (default) · `MinicapDirect` `129.2 ms` · `RawWithGzip` `298.6 ms` · `Encode` `603.0 ms` · `RawByNetcat` timeout `15s` (di-exclude) |
| **Input Backend** | **`Maatouch`** (default, fallback `--input adbshell`). `MinitouchAndAdbKey` di-exclude karena hang di Redfinger. |
| **IME Default** | Dijaga otomatis tetap **Gboard** (`ensure_gboard_ime()`) |
| **Quirk Redfinger** | Deduplikasi otomatis alias `adb devices` berdasarkan `ro.serialno` + auto-reconnect landscape bila `MinicapStream` terhubung saat layar masih portrait |

---

## Quick Start

### Prasyarat
- Python 3.12 dengan `maafw==6.0.0`, `opencv-python`, dan `numpy` (lihat [requirements.txt](requirements.txt)).
- `adb` terhubung ke perangkat Android `1280×720` landscape.
- Model OCR `ppocr_v5` (`det.onnx`, `rec.onnx`, `keys.txt`) di `assets/resource/model/ocr/` *(otomatis di-symlink dari cache `MaaMCP` jika sudah tersedia)*.
- Pastikan tidak menjalankan `MaaMCP` atau Mobilerun bersamaan dengan `runner.py` (mencegah konflik daemon `minicap`/input).

### Instalasi & Profil Konfigurasi Opsional
```bash
git clone https://github.com/FahriAdison/MaaSilverPalace-Android.git
cd MaaSilverPalace-Android
pip install -r requirements.txt
cp config.example.json config.json   # opsional; di-gitignore (flag CLI tetap override config.json)
```
*(Di lingkungan `MaaMCP` / `uv` Redfinger, cukup langsung pakai interpreter `/root/.local/share/uv/tools/maa-mcp/bin/python`.)*

---

## Daftar Perintah CLI

```bash
PY=/root/.local/share/uv/tools/maa-mcp/bin/python

# Lihat seluruh task & grup
$PY runner.py --list

# Verifikasi koneksi & daftar task tanpa mengirim aksi (aman)
$PY runner.py --task all --dry-run

# Zero-Spend Daily Suite (default)
$PY runner.py --task all

# Grup & task individual
$PY runner.py --task phase1        # startup + mail
$PY runner.py --task phase4b       # achievements + newspaper + freetime + mail
$PY runner.py --task daily         # seluruh daily tanpa startup
$PY runner.py --task home          # recovery universal -> Overworld
$PY runner.py --task mail          # Mail + Peristiwa Kota (whitelist aman)
$PY runner.py --task roam          # Agenda -> Jelajah Kota (+ milestone 20-100)
$PY runner.py --task estate        # Properti Kota
$PY runner.py --task pass          # Truthfinder's Warrant (Riwayat & Jurnal)
$PY runner.py --task achievements  # Menu P2 (full-grid OCR) -> Pencapaian
$PY runner.py --task explore       # Menu P2 -> Eksplorasi Kota (milestone 20-80%)
$PY runner.py --task newspaper     # Menu P2 (full-grid OCR) -> Telusuri
$PY runner.py --task freetime      # Baca Waktu Luang (X/300) read-only
$PY runner.py --task farming       # Baca Vitality (X/240) read-only

# Opt-in: Auto Kedai Kopi (2D mini-game)
$PY runner.py --task coffee --coffee-stage auto --max-coffee-runs 1 --coffee-skip-reward
$PY runner.py --task coffee --coffee-stage auto --max-coffee-runs 1 --no-coffee-skip-reward
$PY runner.py --task coffee --max-coffee-runs 1
$PY runner.py --task coffee --coffee-stage 1 --max-coffee-runs 3
# Override boolean dari config.json (BooleanOptionalAction: true -> false)
$PY runner.py --task all --no-no-launch

# Opt-in: Read-only Bounty, Partner, Progress, Audit & Scarlet Gambit Advisor
$PY runner.py --task bounty
$PY runner.py --task partner
$PY runner.py --task progress
$PY runner.py --task audit
$PY runner.py --task gambit --gambit-mode advisor

# Opt-in: Auto-Farm Ajang Uji (Persiapan Harian)
$PY runner.py --task farm                                            # both (bagi rata 180 Vitality)
$PY runner.py --task farm --farm-stage both --farm-vitality 240 --farm-tier auto
$PY runner.py --task farm --farm-stage exp --farm-vitality 90 --farm-tier 1
$PY runner.py --task farm --farm-stage motive --farm-vitality 90 --farm-tier auto

# Opsi config, backend & logging
$PY runner.py --config config.json --task all
$PY runner.py --task all --input adbshell --log-file daily.log --no-report
$PY runner.py --task all --no-mask-uid
```

### Contoh Jadwal Harian (Cron / Termux)
```cron
30 5 * * * cd /root/maa-silver-palace-android && /root/.local/share/uv/tools/maa-mcp/bin/python runner.py --task all --log-file /root/maa-silver-palace-android/daily.log
```

---

## Struktur Proyek

```text
MaaSilverPalace-Android/
├── docs/
│   └── icon.png                   # Ikon proyek lokal (160×160 PNG)
├── agent/
│   ├── __init__.py
│   ├── audit.py                   # Audit read-only opt-in Pola Tempur (100-Crystal) & Talent Equestrian
│   ├── bounty.py                  # Checker read-only opt-in Riwayat Bounty
│   ├── coffeehouse.py             # Solver 2D Kedai Kopi (zero-OCR OpenCV, --coffee-stage auto, debounce 2-frame, EN+ID)
│   ├── config.py                  # Loader config.json terpusat (defaults -> config -> CLI)
│   ├── device.py                  # Auto-detect/dedup ADB, landscape reconnect, MinicapStream + Maatouch, Gboard guard
│   ├── explore.py                 # Auto-claim Eksplorasi Kota zero-spend (badge Sobel + milestone 3-state)
│   ├── farming.py                 # Auto-farm opt-in Ajang Uji (Persiapan Harian, Overworld quest-agnostic, debounce 2-frame)
│   ├── gambit.py                  # Advisor read-only opt-in Scarlet Gambit + evaluator poker pure-Python
│   ├── logger.py                  # Format log terstruktur [STEP]/[OCR]/[MATCH]/[SKIP]/[DONE]/[WARN]/[ERROR]
│   ├── partner.py                 # Klaim aman Partner Imbalan zero-spend (hard-block Kado)
│   ├── privacy.py                 # Masking UID pojok kiri bawah untuk screenshot debug/error
│   ├── progress.py                # Tracker read-only opt-in Rencana Bertahap, Bisnis & Brainstorm
│   ├── report.py                  # Ringkasan akhir run & penulis laporan JSON aman
│   ├── safety.py                  # Redline patterns, whitelist/blocklist Peristiwa Kota & konstanta IME
│   └── tasks.py                   # Wrapper Tasker + CustomRecognition & CustomAction registry
├── assets/resource/
│   ├── pipeline/                  # 17 pipeline JSON (144 node, 0 dangling)
│   │   ├── common.json            # Anchors, Recovery v2 (Pengumuman, scrim filter, back arrow), HUD O(1), guard
│   │   ├── startup.json           # Title Screen -> Overworld
│   │   ├── mail_checkin.json      # Mail + Peristiwa Kota dinamis (whitelist aman, tahan badge Baru)
│   │   ├── daily_roam.json        # Agenda -> Jelajah Kota + milestone (O(1) HUD fast-nav)
│   │   ├── estate.json            # Properti Kota
│   │   ├── pass.json              # Truthfinder's Warrant
│   │   ├── achievements.json      # Pencapaian (full-grid Menu P2 OCR)
│   │   ├── explore.json           # Eksplorasi Kota (full-grid Menu P2 OCR, milestone 20-80%)
│   │   ├── newspaper.json         # Telusuri (full-grid Menu P2 OCR + carousel guard)
│   │   ├── freetime.json          # Kabar Kota (Waktu Luang read-only)
│   │   ├── farming.json           # Vitality read-only + SP_FarmAjangUji opt-in
│   │   ├── coffee.json            # Auto Kedai Kopi opt-in (--coffee-stage auto)
│   │   ├── bounty.json            # Checker read-only opt-in Riwayat Bounty
│   │   ├── partner.json           # Klaim aman Partner Imbalan opt-in zero-spend
│   │   ├── progress.json          # Tracker read-only opt-in Rencana Bertahap / Bisnis / Brainstorm
│   │   ├── audit.json             # Audit read-only opt-in Talent & Pola Tempur
│   │   └── gambit.json            # Advisor read-only opt-in Scarlet Gambit
│   ├── image/                     # 6 template bersih (hud_attack_core, ui_home_icon, ui_close_star, ui_back_arrow, menu_mail_icon, explore_gift_badge)
│   └── model/ocr/                 # Symlink/cache lokal ppocr_v5 (di-gitignore)
├── .agents/skills/pipeline-guide/ # Skill workflow pembuatan & kalibrasi pipeline
├── tools/
│   ├── inspect_screen.py          # Inspeksi OCR + RGB/HSV ROI + regex (live/offline, read-only)
│   └── burst_capture.py           # Burst capture MinicapStream & analisis ROI frame-diff
├── scripts/
│   └── verify_repo.py             # Gatekeeper 1 perintah (py_compile, JSON/ROI, unit test, privasi)
├── tests/
│   └── test_offline.py            # Unit test offline (tanpa ADB/jaringan)
├── runner.py                      # Entry point CLI
├── config.example.json            # Contoh profil config (salin ke config.json yang di-gitignore)
├── AGENTS.md                      # Aturan wajib, redline & quirk Android untuk agent
├── GLOSSARY.md                    # Kamus istilah UI lintas-bahasa (ID ↔ EN ↔ CN)
├── DESIGN.md                      # Arsitektur & benchmark teknis
├── EXPLORATION_ATLAS.md           # Peta UI menyeluruh Silver Palace Android
├── UPGRADE_BENCHMARK.md           # Perbandingan ekosistem GitHub & matriks upgrade
├── requirements.txt
└── .gitignore                     # Abaikan scratch/, *.log, .venv/, __pycache__/, *.onnx
```

---

## Developer / Agent Tooling

Repo ini menyertakan **Agent DevKit** (100% Python/Markdown, zero-spend, ramah offline/CI):

- **[AGENTS.md](AGENTS.md)** & **[.agents/skills/pipeline-guide/SKILL.md](.agents/skills/pipeline-guide/SKILL.md)**: aturan wajib proyek, daftar merah zero-spend, quirk UI Android terverifikasi, dan alur kalibrasi pipeline.
- **[GLOSSARY.md](GLOSSARY.md)**: kamus istilah UI **Bahasa Indonesia ↔ English ↔ Mandarin (CN)** agar referensi repo PC mudah dipetakan ke Android ID.
- **Inspeksi Layar & Frame-Diff** *(read-only, auto-mask UID)*:
  ```bash
  PY=/root/.local/share/uv/tools/maa-mcp/bin/python
  $PY tools/inspect_screen.py --live --roi 1005,18,78,40
  $PY tools/inspect_screen.py --image scratch/step3_unique/ --regex "(?i)eksplorasi|memory"
  $PY tools/burst_capture.py --frames 8 --interval-ms 120
  ```
- **Gatekeeper 1 Perintah** (`py_compile`, validasi JSON/duplikat/dangling/batas `roi` `1280×720`, custom registry, matriks `SP_Refill_Cancel`, cakupan `REDLINE_PATTERNS`, koneksi `config.example.json`, unit test offline, dan audit privasi `git ls-files`):
  ```bash
  python3 scripts/verify_repo.py
  ```

---

## Batasan & Roadmap

- **Terbatas pada Bahasa Indonesia & `1280×720` landscape** (sebagian regex menyertakan fallback EN dasar).
- **`coffee` Stage 4–6**: Stage 1 (`Panduan Pemula`) dan Stage 3 (`Perpaduan Kopi dan Susu` via `--coffee-stage auto`, `15` gelas, skip-reward `142.35s`) sudah lulus uji live; Stage 4–6 masih terkunci pada akun uji dan dilengkapi debug-frame dump di `scratch/coffee/` bila muncul layar/QTE baru.
- **`farm` CLI end-to-end**: lulus uji live **`240/240 -> 1/240`** (`684.83s`) pada `Combat Training #3` (`120v`) dan `Motive Analysis #3` (`120v`) memakai Vitality alami saja.
- **Sudah dipetakan read-only (belum diotomasi)**: lihat [EXPLORATION_ATLAS.md §6](EXPLORATION_ATLAS.md#6-eksplorasi-mandiri-fitur-unik-di-luar-5-repo-komunitas-pc--pembaruan-step-23) untuk `Gabungkan Material`, `Memory Vault`, `Komisi` (quest pembuka `Hilbert's Hotel`), `Eksperimen Pikiran`, `Pola Tempur`, `Turnamen Berkuda Kerajaan`, `Ungkap Personel Berbahaya`, `Ganti Mount`, `Sparrow Mail`, dan `Ensiklopedia Tutorial`.

---

## Acknowledgements

Proyek ini terinspirasi dan terbantu oleh ekosistem open-source berikut:
- [`MaaXYZ/MaaFramework`](https://github.com/MaaXYZ/MaaFramework) — engine otomatisasi & OCR (`ppocr_v5`) berbasis pipeline JSON.
- [`ArsvineZhu/MaaSilverPalace`](https://github.com/ArsvineZhu/MaaSilverPalace) — referensi arsitektur HSM, zero-OCR Coffeehouse, dan prinsip *zero-spend guardrails*.
- [`yiboTvT/ok-spa`](https://github.com/yiboTvT/ok-spa) — referensi urutan tugas harian dan pola `return_home` berbasis frame segar.
- [`Xicheng-Z/ok-sp`](https://github.com/Xicheng-Z/ok-sp) — referensi pemisahan aksi read-only vs klaim dan verifikasi teks ketat.

---

## Lisensi

Proyek ini dirilis di bawah lisensi [GNU General Public License v3.0](LICENSE) (`GPL-3.0`).
