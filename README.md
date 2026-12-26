# Silver Palace Android Daily Assistant (`maa-silver-palace-android`)

Otomatisasi tugas harian (*Daily Assistant*) untuk **Silver Palace versi Android** (`com.elementagames.silverpalace.google`, **Bahasa Indonesia**, `1280×720` landscape) di **Redfinger CloudPhone** (Android 12, non-root).

Dibangun di atas **MaaFramework 6.0.0** (`maafw` + `ppocr_v5` + OpenCV), terinspirasi dari proyek open-source PC:
- [`ArsvineZhu/MaaSilverPalace`](https://github.com/ArsvineZhu/MaaSilverPalace) (arsitektur HSM, `[JumpBack]` interrupts, dual-stamina & zero-spend guardrails)
- [`yiboTvT/ok-spa`](https://github.com/yiboTvT/ok-spa) (urutan daily queue, pola `return_home` berbasis frame segar, diagnostik error)
- [`Xicheng-Z/ok-sp`](https://github.com/Xicheng-Z/ok-sp) (pemisahan read-only vs klaim, verifikasi teks ketat)

Detail arsitektur dan benchmark lengkap ada di [DESIGN.md](DESIGN.md).

---

## Cara Menjalankan

Gunakan interpreter Python yang sudah memiliki `maafw 6.0.0`, `opencv-python`, dan `numpy`:

```bash
PY=/root/.local/share/uv/tools/maa-mcp/bin/python
cd ~/maa-silver-palace-android

# Lihat daftar task & grup
$PY runner.py --list

# Cek koneksi & daftar task tanpa mengirim aksi (aman)
$PY runner.py --task all --dry-run

# Jalankan seluruh rutinitas harian (Phase 1 + Phase 2)
$PY runner.py --task all

# Jalankan modul tertentu
$PY runner.py --task phase1     # startup + mail
$PY runner.py --task daily      # mail + roam + estate + pass + farming
$PY runner.py --task startup    # lewati Title Screen -> Overworld
$PY runner.py --task home       # recovery universal -> Overworld
$PY runner.py --task mail       # Mail + Peristiwa Kota
$PY runner.py --task roam       # Agenda -> Jelajah Kota
$PY runner.py --task estate     # Properti Kota
$PY runner.py --task pass       # Truthfinder's Warrant (Riwayat & Jurnal)
$PY runner.py --task farming    # Cek Vitality (read-only) di Agenda -> Ajang Uji

# Opsi tambahan
$PY runner.py --task all --input adbshell --log-file run.log
```

### Contoh Penjadwalan Harian (Termux / Ubuntu Cron)
```cron
30 5 * * * cd /root/maa-silver-palace-android && /root/.local/share/uv/tools/maa-mcp/bin/python runner.py --task all --log-file /root/maa-silver-palace-android/daily.log
```
*(Pastikan `adb devices` aktif dan tidak sedang menjalankan `MaaMCP` atau Mobilerun pada saat yang sama.)*

---

## Status Modul

| Task CLI | Pipeline Entry | Status Live Test | Catatan |
| :--- | :--- | :---: | :--- |
| `startup` | `SP_StartupAndLogin` | **Lulus live (2× berturut-turut)** | Overworld check `1.25s`; Title Screen OCR (`TAP`/`TO`/`STAR` + `Keluar`) dan transisi loading teruji live. |
| `home` | `SP_ReturnToHome` | **Siap / dipakai sebagai fallback** | Menutup pop-up aman, klik ikon `Home` `(1124, 39)` / `Close X` `(1184, 39)` sampai `SP_InWorld_Anchor` cocok. |
| `mail` | `SP_ClaimMailAndCheckIn` | **Lulus live (2× berturut-turut)** | `18.27–18.52s`. `SP_MailClaimBright` skip `Ambil Semua` saat dimmed (`max=105`), cek `Peristiwa Kota`, lalu pulang ke Overworld. |
| `roam` | `SP_ClaimDailyRoam` | **Lulus live** | `13.26s`. Membuka `Agenda -> Jelajah Kota`, tolak tombol `Pergi`, skip milestone biru yang sudah diklaim. |
| `estate` | `SP_ClaimEstate` | **Lulus live** | `23.52s`. Handle tutorial 3 halaman (`Konfirmasi`), baca angka `Bisa Diklaim Sekarang` (`0 / 0` → skip klik). |
| `pass` | `SP_ClaimDetectivePass` | **Lulus live** | `38.78s`. Masuk `Truthfinder's Warrant` → `Riwayat` (`Harian`/`Mingguan`/`Periode Ini`) → `Jurnal`, ROI `Ambil Semua` terkunci ketat di `[700, 628, 240, 60]` (jauh dari tombol berbayar). |
| `farming` | `SP_DailyFarmingCheck` | **Lulus live (read-only)** | `11.01s`. Membaca `Vitality` (`176/240` → `~5× stage @ 30`) tanpa menekan ikon `+` refill atau memulai battle. |

### Aturan Keamanan Akun (Hard Redlines)
- **Tidak pernah** menyentuh `Revelation` (gacha), `Toko`, `Argent Docks`, `Pembelian Level`, `Buka Beacon of Truth`, ikon `+` refill Vitality, `Bersihkan Mail` / `Hapus`, atau `Beli Jon's Pizza`.
- `SP_RedlineGuard` (`agent/safety.py`) tersedia sebagai guard teks moneter/destruktif ID/EN.
- Jika task gagal atau timeout, screenshot error otomatis disimpan ke `scratch/errors/` (di-gitignore).

---

## Struktur Proyek

```text
runner.py                     # CLI runner
agent/
  device.py                   # Auto-detect & dedup ADB (ro.serialno), MinicapStream + Maatouch, Gboard guard
  logger.py                   # Format log [STEP]/[OCR]/[MATCH]/[SKIP]/[DONE]/[ERROR]
  safety.py                   # Redline patterns & konstanta package/IME
  tasks.py                    # Wrapper Tasker + CustomRecognition (Mail/Estate/Roam/Vitality/Redline)
assets/resource/
  pipeline/                   # common.json, startup.json, mail_checkin.json, daily_roam.json, estate.json, pass.json, farming.json
  image/                      # 4 template bersih (hud_attack_core, ui_home_icon, ui_close_star, menu_mail_icon)
  model/ocr/                  # Symlink otomatis ke cache ppocr_v5 MaaMCP (di-gitignore)
scratch/                      # Screenshot eksplorasi & error dumps (di-gitignore)
```

---

## Batasan & Pengembangan Lanjutan

1. **Kondisi *unclaimed* yang belum sempat dijumpai live**:
   - Pada saat kalibrasi, `Mail`, `Deduksi 14 Hari`, `Jelajah Kota` (skor `130`), dan `Properti Kota` (`0/0`) sedang sudah diklaim/kosong. Cabang **skip** sudah teruji live; cabang **klik klaim aktif** pada layar-layar tersebut (termasuk warna lingkaran milestone emas yang belum diklaim dan dialog reward setelah klaim) sebaiknya diawasi pada reset harian pertama.
2. **Eksekusi farming stage (`Ajang Uji` / auto-battle) belum diotomasi**:
   - Modul `farming` saat ini sengaja *read-only* (baca Vitality & pulang). Otomasi combat/stage, `Rencana Bertahap`, `Papan Investigasi` (bounties), `Kopi`/Coffeehouse, `Scarlet Gambit`, dan `Hilbert's Hotel` berada di luar cakupan MVP harian awal.
3. **Bahasa & resolusi tetap**:
   - Pipeline dan template dikalibrasi untuk **Bahasa Indonesia** pada `1280×720` landscape. (Regex sudah menyertakan fallback EN dasar untuk beberapa label utama.)
4. **Khas Redfinger CloudPhone**:
   - Gunakan `MinicapStream` (`29.1 ms` avg) + `Maatouch` (atau `--input adbshell`). Jangan pakai `MinitouchAndAdbKey` (hang karena `/dev/input/event*` terkunci) atau `RawByNetcat` (timeout).
   - Jangan jalankan `MaaMCP` bersamaan dengan `runner.py` (mencegah konflik daemon `minicap`/input).
   - IME default dijaga otomatis tetap **Gboard**.
   - `adb devices` di Redfinger dapat memunculkan dua alias (`emulator-5554` & `emulator-5556`) untuk `ro.serialno` yang sama; `runner.py` otomatis melakukan deduplikasi.
