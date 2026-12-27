---
name: pipeline-guide
description: Step-by-step workflow for creating, updating, calibrating, or debugging MaaFramework 6.0 JSON pipelines and Python custom actions in MaaSilverPalace-Android (1280x720 landscape, Redfinger Android). Always read and follow this skill whenever adding a new task, editing assets/resource/pipeline/*.json, tuning OCR regexes/ROIs, inspecting screenshots, capturing frame diffs, or verifying safety guardrails.
---

# Pipeline Guide — MaaSilverPalace-Android

Ikuti alur ini secara berurutan agar setiap perubahan pipeline tetap akurat di `1280×720`, zero-spend, dan bebas regresi.

## 1. Muat Konteks Minimum
Sebelum mengedit kode atau JSON:
1. Baca `AGENTS.md` (redline zero-spend, quirk Android, backend Redfinger).
2. Jika mengadaptasi alur/nama dari repo PC (`MaaSilverPalace`, `ok-spa`, `ok-sp`, `SilverCityGambler`), petakan dulu istilahnya lewat `GLOSSARY.md` (CN/EN → ID Android).
3. Cek koordinat dan catatan quirks layar target di `EXPLORATION_ATLAS.md`.

## 2. Inspeksi Layar & Animasi (Read-Only)
Jangan menebak ROI atau regex. Gunakan DevKit:
```bash
PY=/root/.local/share/uv/tools/maa-mcp/bin/python

# Cek layar yang sedang terbuka di device (1 frame, auto-mask UID, tanpa klik)
$PY tools/inspect_screen.py --live

# Cek statistik warna RGB/HSV pada ROI tombol (mis. bedakan tombol aktif/terang vs dimmed)
$PY tools/inspect_screen.py --image scratch/path/to/shot.png --roi 1020,635,180,45

# Uji kecocokan regex OCR terhadap 1 PNG atau seluruh folder screenshot secara offline
$PY tools/inspect_screen.py --image scratch/step3_unique/ --regex "(?i)eksplorasi|memory"

# Petakan area bergerak / animasi / QTE mini-game (read-only, tanpa sentuhan)
$PY tools/burst_capture.py --frames 8 --interval-ms 120
```
- Semua gambar debug otomatis tersimpan ter-mask UID di `scratch/inspect/` atau `scratch/burst/<timestamp>/` (di-gitignore).
- Jangan jalankan `--live` saat `MaaMCP` atau Mobilerun aktif bersamaan.

## 3. Rancang Node Pipeline vs Python Custom Action
- **Gunakan Pipeline JSON** (`assets/resource/pipeline/*.json`) untuk:
  - Transisi layar 2D yang deterministik, deteksi anchor (`TemplateMatch`/`OCR`/`And`/`Or`), klik tombol statis, dan `[JumpBack]` interrupts.
- **Gunakan Python** (`agent/*.py`) untuk:
  - Parsing angka (`Vitality`, `Waktu Luang`, `Ounce`), self-template matching OpenCV (`coffeehouse.py`), loop berstatus dinamis (`farming.py`), atau evaluator logika (`gambit.py`).

### Aturan Penulisan Node JSON
1. **Nama unik & konsisten**: prefix `SP_<Modul>_<Langkah>`.
2. **ROI ketat `1280×720`**: `[x, y, w, h]` wajib memenuhi `x + w <= 1280` dan `y + h <= 720`. Hindari:
   - Strip badge `Baru` (`y=255..272`, `y=353..373`, `y=165..180` di Main Menu).
   - Ikon `+` refill `Vitality` / `Waktu Luang` di sisi kanan angka (mis. stop `x + w <= 1086` pada Lobby `Kedai Kopi` / `Scarlet Gambit`).
3. **Regex tahan pemecahan baris `ppocr_v5`**: cocokkan kata unik/pertama untuk label 2 baris (`(?i)^bounty$`, `(?i)eksplorasi`, `(?i)memory`), dan sertakan fallback EN bila aman (`(?i)pindah\\s*cepat|fast\\s*travel`).
4. **Pola `deteksi -> aksi -> verifikasi`**:
   - Tambahkan `post_delay` cukup untuk animasi berat (menu: `1500–2400ms`, `Truthfinder's Warrant`/`Properti Kota`/`Kabar Kota`: `4000–7000ms`).
   - Pasang `max_hit` dan `timeout` eksplisit di node loop.
5. **Guard & Exit wajib**:
   - Sertakan `[JumpBack]SP_Reconnect_Confirm`, `[JumpBack]SP_Refill_Cancel`, `[JumpBack]SP_Loading_Wait`, `[JumpBack]SP_Overlay_Dismiss`.
   - Untuk layar tanpa ikon `Home` (`Telusuri`, `Sparrow Mail`, pin `Peta Dunia`, `Pilih Stage`), selalu gunakan fallback `Close X (1184, 39)` — jangan mengandalkan `KEYCODE_BACK`.
   - Jangan pernah menambahkan node klaim/pembelian yang menyentuh daftar redline di `AGENTS.md`.
   - Task yang memakan `Vitality` atau `Waktu Luang` wajib opt-in di `runner.py` (tidak masuk `TASK_GROUPS["all"]` maupun `DEFAULT_ENABLED_TASKS`).

## 4. Verifikasi Sebelum Selesai
1. Jalankan gatekeeper offline (wajib 100% `PASS`):
   ```bash
   python3 scripts/verify_repo.py
   ```
   Cek mencakup `py_compile`, validasi JSON/duplikat/dangling (`next`/`on_error`/`interrupt`)/batas `roi` `1280×720`, seluruh unit test offline di `tests/`, dan audit privasi `git ls-files`.
2. Uji `--dry-run` untuk task terkait:
   ```bash
   $PY runner.py --task <nama_task> --dry-run
   ```
3. Jika memungkinkan di perangkat live, uji task secara aman lalu pastikan kembali ke `SP_InWorld_Anchor` (`runner.py --task home --no-launch`) dan IME tetap Gboard (`com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME`).
4. Catat koordinat/quirk baru ke `EXPLORATION_ATLAS.md` dan istilah baru lintas-bahasa ke `GLOSSARY.md`.
