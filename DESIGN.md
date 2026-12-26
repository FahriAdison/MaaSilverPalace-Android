# DESIGN.md — Silver Palace Android Daily Assistant

Proyek otomatisasi tugas harian (*Daily Assistant*) untuk **Silver Palace versi Android** (`com.elementagames.silverpalace.google`, **Bahasa Indonesia**, `1280×720` landscape) berbasis **MaaFramework 6.0.0** (`maafw` + `ppocr_v5` + OpenCV) di Redfinger CloudPhone (Android 12, non-root).

---

## 1. Ringkasan Riset Proyek PC Open-Source

| Repo | Stack | Pelajaran Utama yang Diadopsi | Penyesuaian untuk Android |
| :--- | :--- | :--- | :--- |
| **`ArsvineZhu/MaaSilverPalace`** *(prioritas utama)* | **MaaFramework 6.0**, Go agent, `1280×720`, `ppocr_v6/small` | • Arsitektur **HSM (Hierarchical State Machine)** berbasis direktori: `/boot/*`, `/world/idle`, `/menu/root`, `/menu/{mail,events,estate,todo,pass}`.<br>• **Canonical reset anchors**: `/world/idle` dan `/menu/root`.<br>• **Expected post-state transition** + **`[JumpBack]`** interrupt untuk pop-up harian (monthly card, reward overlay, loading).<br>• **Dual-stamina & zero-spend guardrails** (`Energi`/`精力` 240, `Waktu Luang`/`空闲行程` 300; ROI klaim diisolasi fisik dari tombol berbayar). | • Tidak memakai hotkey PC (`F1`, `F2`, `ESC`/`key:27`, `ClickToStart "CLICK"`).<br>• Android pakai **Menu kanan-atas**, **`TAP TO START`**, tombol **Back (`key:4`)** / ikon **Close (`X`)** / **Home**.<br>• UI klien ini **Bahasa Indonesia** (`Versi: 1.0.0.41`), sehingga OCR regex ditulis **ID utama + EN fallback**. |
| **`yiboTvT/ok-spa`** | `ok-script 3.x`, Python, PySide6, OpenCV | • Urutan **daily queue** modular (Estate → Roam/Daily → Detective Pass → Stage Plan → Events/Check-in → Mail).<br>• **`return_home` recovery driver** (`docs/en/recovery.md`): hanya navigasi (tanpa aksi bisnis), wajib konfirmasi frame segar, grace period tanpa klik buta pada layar `unknown`, batas retry per halaman (`max_no_progress`) & global timeout.<br>• **Diagnostik gagal**: simpan screenshot frame error + log alasan terstruktur. | • Implementasi ringan via `maafw` pipeline + Python CLI (`runner.py`), tanpa PySide6/GUI berat.<br>• Recovery memakai pipeline `ReturnToHome` + helper Python `agent/runner_helpers.py` dengan bounded retries & error screenshot ke `scratch/errors/`. |
| **`Xicheng-Z/ok-sp`** | `ok-script`, Python 3.12 | • Pemisahan tegas antara **read-only inspection** vs aksi klaim (`--dry-run`).<br>• Tidak mengandalkan red-dot generik saja; selalu verifikasi teks tombol (`Klaim`/`Ambil`/`Claim`) dan konfirmasi state berubah di frame baru.<br>• Pembatasan **4-state** (tersedia / sudah diklaim / belum terbuka / tidak diketahui) agar tidak salah klik. | • Diterapkan lewat mode `--dry-run` di `runner.py` dan regex OCR ketat (menolak tombol `Pergi`, `Beli`, `Top Up`, `Tukar`, dll.). |

---

## 2. Daftar Fitur Realistis untuk Android (Urut Mudah → Kompleks)

> **Aturan Keamanan Akun (Hard Redlines):** Dilarang keras menyentuh **Gacha/Pull**, **Top-Up/Toko/Pembelian**, **penggunaan mata uang premium (gem/crystal)**, **refill stamina**, **salvage/recycle equipment/karakter**, atau **keluar teman/guild**.

| Prioritas | Modul / Task | Sumber Inspirasi | Aksi Utama | Konsumsi Resource | Target Phase |
| :---: | :--- | :--- | :--- | :---: | :---: |
| **P0** | **`StartupAndLogin`** | MaaSP `lifecycle/boot.json` | Pastikan `com.elementagames.silverpalace.google` di foreground, lewat `TAP TO START`, tangani loading & pop-up harian (`Monthly Card` / `Ketuk ruang kosong`), sampai terverifikasi di `/world/idle`. | `0` | Phase 1 |
| **P0** | **`ReturnToHome`** | ok-spa `recovery.md` & MaaSP `navigation/world.json` | Recovery universal: tutup pop-up reward/dialog aman, tekan ikon Home/Close (`X`) atau Back (`key:4`) secara terbatas (tanpa aksi bisnis) hingga `/world/idle` terkonfirmasi. | `0` | Phase 1 |
| **P1** | **`ClaimMailAndCheckIn`** | MaaSP `mail.json` & `events.json` | Buka Mail → `Klaim Semua` (hindari `Hapus`), lalu buka Event/Check-in harian → klaim kartu yang eksplisit `Klaim`/`Check-in`/`Ambil` saja (skip `Besok`/`Sudah diklaim`). | `0` | Phase 1 |
| **P1** | **`ClaimEstate`** | MaaSP `estate.json` | Buka City Estate → klaim pendapatan biasa (opsional: skip upgrade/pembelian/milestone berbayar). | `0` | Phase 2 |
| **P1** | **`ClaimDailyRoam`** | MaaSP `todo.json` | Buka menu Daily/To-Do (`City Roam` / padanan ID) → klaim task selesai (`^Klaim$`/`^Claim$`, bukan `Pergi`) + klaim milestone aktif (`20/40/60/80/100`). | `0` | Phase 2 |
| **P2** | **`ClaimDetectivePass`** | MaaSP `pass_entry.json` & `pass_scopes.json` | Buka Battle Pass → tab tugas/kronik (`Harian`/`Mingguan`/`Musiman`) → klaim EXP → tab hadiah → `Klaim Semua` di ROI aman (terisolasi dari tombol beli level / pass berbayar). | `0` | Phase 2 |
| **P2** | **`DailyFarmingCheck`** *(read-only / opt-in)* | MaaSP `trials` & ok-sp `daily.md` | Cek jumlah stamina (`Energi`) & navigasi ke menu Stage/Farming (`Trials`), berhenti aman bila stamina tidak cukup atau pop-up refill muncul (tidak pernah pakai refill!). | Opt-in *(0 default)* | Phase 2 |
| **P3** | *Coffeehouse / Scarlet Gambit / Bounties / Auto-Combat* | MaaSP & ok-sp | Membutuhkan solver / navigasi 3D kamera Android & input analog — di luar cakupan MVP harian awal. | Bervariasi | Roadmap |

---

## 3. Hasil Benchmark Capture & Input di Redfinger (`maafw 6.0.0`)

Perangkat uji: Redfinger Android 12 (`SM-A5460`, `Physical size: 720×1280`, game landscape `1280×720`, `density: 320`, IME default Gboard `com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME`).

> **Catatan ADB Alias:** `adb devices` menampilkan `emulator-5554` dan `emulator-5556` yang keduanya menunjuk ke **container fisik yang sama** (`ro.serialno = 4c73680054960343`). `runner.py` melakukan auto-dedup berdasarkan `ro.serialno` dan memprioritaskan `emulator-5554`.

### Benchmark `AdbScreencapMethod` (1280×720 RGB/BGR)

| Metode | Status | Connect | Warmup | 3 Runs | Avg | Catatan |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`MinicapStream`** | **OK** | `567.9 ms` | `10.7 ms` | `22.3 / 32.1 / 33.0 ms` | **`29.1 ms`** | **Dipakai default** (~34 FPS, visual bersih penuh) |
| `MinicapDirect` | OK | `587.1 ms` | `125.8 ms` | `116.5 / 143.6 / 127.5 ms` | `129.2 ms` | Fallback 1 |
| `RawWithGzip` | OK | `562.6 ms` | `343.8 ms` | `315.8 / 261.7 / 318.3 ms` | `298.6 ms` | Fallback 2 (tanpa binary minicap) |
| `Encode` | OK | `814.9 ms` | `675.8 ms` | `595.6 / 594.4 / 619.1 ms` | `603.0 ms` | Lambat |
| `EncodeToFileAndPull` | OK | `745.0 ms` | `632.2 ms` | `632.3 / 634.7 / 642.2 ms` | `636.4 ms` | Lambat + I/O storage |
| `RawByNetcat` | FAIL | — | — | — | — | Timeout 15s (`SockIOStream accept timeout`) |

### Backend Input (`AdbInputMethod`)
- **`MinitouchAndAdbKey`**: **DI-SKIP** (hang di Redfinger karena `/dev/input/event*` terkunci).
- **`Maatouch`** / **`AdbShell`**: `Maatouch` dipakai sebagai opsi cepat (atau **`AdbShell`** sebagai default paling stabil bila `Maatouch` bermasalah pada perangkat non-root ini — diverifikasi di Phase 1 dengan timeout ketat).
- **scrcpy-server v5.2** (`/data/local/tmp/scrcpy-server.jar`, HW encoder `c2.rk.avc.encoder`): tetap tersedia sebagai opsi future streaming/monitoring jika diperlukan; **tidak** pernah memakai SW encoder `c2.android.avc.encoder`.

### OCR Model (`ppocr_v5`)
- Sudah tersedia secara lokal di `/data/data/com.termux/files/MaaMCP/resource/model/ocr/` (`det.onnx` 4.6 MB, `rec.onnx` 16 MB, `keys.txt` 73 KB).
- `runner.py` membaca `assets/resource/model/ocr/` jika ada, dan fallback otomatis ke path cache `MaaMCP` agar hemat disk.

### Verifikasi `MaaMCP`
- `MaaMCP` (`maa-mcp 1.3.0`) terkonfirmasi dapat menemukan perangkat ADB (`find_adb_device_list`) dan mendeteksi model OCR `ppocr_v5` (`check_and_download_ocr`).
- Catatan runtime: untuk mencegah bentrok daemon `minicap`/input antara `MaaMCP` dan `maafw` Python SDK lokal, jangan jalankan keduanya bersamaan pada saat eksekusi `runner.py`.

---

## 4. Struktur Folder Proyek

```text
~/maa-silver-palace-android/
├── DESIGN.md                        # Dokumen arsitektur ini
├── README.md                        # Panduan penggunaan, status modul & batasan
├── requirements.txt                 # Dependensi (MaaFw==6.0.0, opencv-python, numpy)
├── .gitignore                       # Abaikan scratch/, *.log, .venv/, __pycache__/
├── runner.py                        # CLI runner (--task, --dry-run, --device, --input)
├── agent/
│   ├── __init__.py
│   ├── device.py                    # Auto-detect & dedup ADB, AdbController setup, Gboard check
│   ├── logger.py                    # Format log terstruktur ([STEP], [OCR], [MATCH], [SKIP], [DONE], [ERROR])
│   ├── safety.py                    # Daftar redline/larangan & guard ROI
│   └── tasks.py                     # Eksekusi modular Tasker + timeout + error screenshot + custom checks
├── assets/
│   └── resource/
│       ├── pipeline/
│       │   ├── common.json          # Anchors, overlay dismiss, ReturnToHome
│       │   ├── startup.json         # StartupAndLogin (ID/EN)
│       │   ├── mail_checkin.json    # ClaimMailAndCheckIn
│       │   ├── daily_roam.json      # Phase 2: Daily Quest / Roam
│       │   ├── estate.json          # Phase 2: City Estate
│       │   ├── pass.json            # Phase 2: Detective Pass
│       │   └── farming.json         # Phase 2: Stamina check / Trials menu
│       ├── image/                   # Template crop bersih (PNG 1280×720)
│       └── model/ocr/               # Opsional (symlink/cache ke MaaMCP ppocr_v5)
└── scratch/                         # Screenshot eksplorasi & error dumps (di-gitignore)
```

---

## 5. Strategi Keandalan & Anti-Stuck

1. **Verifikasi Frame Segar:** Setiap transisi diakhiri pemeriksaan anchor state tujuan (OCR +/atau TemplateMatch) sebelum lanjut.
2. **Zero Blind-Click:** Tidak pernah klik koordinat sembarangan ketika state `unknown`; maksimum retry terbatas + screenshot error otomatis di `scratch/errors/<task>_<timestamp>.png`.
3. **Logging Transparan:** Format standar `[STEP]`, `[OCR]`, `[MATCH]`, `[SKIP]`, `[DONE]`, `[ERROR]`.
4. **Hemat Resource CloudPhone:** Tidak menjalankan bundler/GUI berat; memakai interpreter `/root/.local/share/uv/tools/maa-mcp/bin/python` yang sudah terpasang.
5. **Proteksi IME:** Jika suatu saat fallback menyentuh Mobilerun, pastikan `default_input_method` dikembalikan ke Gboard.
