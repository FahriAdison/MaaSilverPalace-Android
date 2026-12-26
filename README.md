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

# Jalankan seluruh rutinitas harian (zero-spend; coffee tetap opt-in)
$PY runner.py --task all

# Jalankan grup atau modul tertentu
$PY runner.py --task phase1        # startup + mail
$PY runner.py --task phase4b       # achievements + newspaper + freetime + mail
$PY runner.py --task daily         # mail + roam + estate + pass + achievements + newspaper + freetime + farming
$PY runner.py --task startup       # lewati Title Screen -> Overworld
$PY runner.py --task home          # recovery universal -> Overworld
$PY runner.py --task mail          # Mail + Peristiwa Kota (whitelist aman)
$PY runner.py --task roam          # Agenda -> Jelajah Kota
$PY runner.py --task estate        # Properti Kota
$PY runner.py --task pass          # Truthfinder's Warrant (Riwayat & Jurnal)
$PY runner.py --task achievements  # Menu P2 -> Pencapaian (Ambil Semua aktif)
$PY runner.py --task newspaper     # Menu P2 -> Telusuri (+20,000 Ounce gratis/hari)
$PY runner.py --task freetime      # Baca Waktu Luang (X/300) read-only di Kabar Kota
$PY runner.py --task farming       # Cek Vitality (read-only) di Agenda -> Ajang Uji

# Opt-in mini-game 2D Kedai Kopi (tidak masuk --task all agar default tetap zero-spend)
$PY runner.py --task coffee --max-coffee-runs 1
$PY runner.py --task coffee --max-coffee-runs 1 --coffee-skip-reward  # uji tanpa klaim Waktu Luang
$PY runner.py --task coffee --coffee-stage 1 --max-coffee-runs 3      # stage 1..6 (0=tertinggi terbuka)

# Opt-in auto-farm Ajang Uji Persiapan Harian (tidak masuk --task all)
$PY runner.py --task farm                                             # both (bagi rata 180 Vitality)
$PY runner.py --task farm --farm-stage exp --farm-vitality 90 --farm-tier 1
$PY runner.py --task farm --farm-stage motive --farm-vitality 90 --farm-tier auto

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
| `startup` | `SP_StartupAndLogin` | **Lulus live (cold-start & 2× warm)** | Warm `1.25s`; cold-start `57.55s`–`70.58s` (`TAP`/`TO`/`START` + `Loading_Wait` -> `SP_InWorld_Anchor`). |
| `home` | `SP_ReturnToHome` | **Lulus live (berbagai layar)** | `5.75s` (Peta), `6.51s` (Menu P1), `9.76s` (dismiss `Diperoleh`), `39.29s` (`Tutup Kedai`), `54.28s` (`Operasional Selesai`). Memakai fallback `Close X` `(1184, 39)`, `SP_Refill_Cancel`, & `SP_Reconnect_Confirm`. |
| `mail` | `SP_ClaimMailAndCheckIn` | **Lulus live (2× + whitelist 4B)** | `18.27–29.78s`. `SP_MailClaimBright` skip saat dimmed (`max=105`), `Peristiwa Kota` hanya whitelist `Deduksi 14 Hari` & `Jejak Pertumbuhan` (hard-block `Merengkuh Gemintang` & `Debut Rekan`). |
| `roam` | `SP_ClaimDailyRoam` | **Lulus live** | `13.01–13.26s`. Membuka `Agenda -> Jelajah Kota`, tolak tombol `Pergi`, skip milestone biru yang sudah diklaim. |
| `estate` | `SP_ClaimEstate` | **Lulus live** | `22.77–23.52s`. Handle tutorial 3 halaman (`Konfirmasi`), baca `Bisa Diklaim Sekarang` (`0 / 0` → skip klik). |
| `pass` | `SP_ClaimDetectivePass` | **Lulus live** | `38.78–44.80s`. Masuk `Truthfinder's Warrant` → `Riwayat` (`Harian`/`Mingguan`/`Periode Ini`) → `Jurnal`, ROI `Ambil Semua` terkunci di `[700, 628, 240, 60]`. |
| `achievements` | `SP_ClaimAchievements` | **Lulus live (klaim + skip)** | Klaim aktif **`+55 Crystal`** (`max=253, p90=233.0`), re-check idempoten `13.51s` (`[SKIP] max=24, p90=23.0`). |
| `newspaper` | `SP_DailyNewspaper` | **Lulus live (terbit + skip)** | Terbit edisi harian **`+20,000 Ounce`** (drag 4 slot -> `Serahkan Plat Cetak` -> `Konfirmasi` -> `Selesaikan Pekerjaan`), re-check idempoten `27.27s` keluar via `Close X`. |
| `freetime` | `SP_ReadFreeTime` | **Lulus live (read-only)** | `13.26s`. Membaca `Waktu Luang: X/300` di `Kabar Kota` (tanpa klik `+`). |
| `farming` | `SP_DailyFarmingCheck` | **Lulus live (read-only)** | `10.76–11.01s`. Membaca `Vitality: X/240` tanpa menekan `+` refill atau memulai battle. |
| `coffee` *(opt-in)* | `SP_AutoCoffeehouse` | **Lulus live (`claim` & `skip`)** | Zero-OCR OpenCV self-template (`0.84–0.95`). Live claim Stage 1 **`14` gelas, `+4000 Ounce`, `3` daun (`-4 Waktu Luang`)**; live skip-reward E2E **`112.11s`** (`runs=1, claimed=0, cups=14` -> `SP_InWorld_Anchor`). Auto-skip bila `Waktu Luang < biaya`. |
| `farm` *(opt-in)* | `SP_FarmAjangUji` | **Modul siap (alur teruji live)** | Auto-farm `Persiapan Harian` (`Combat Training` / `Motive Analysis`) memakai Vitality normal (`×2=60`, `×1=30`, nol refill). Auto-turun tier pada `auto`, `Batal` pada dialog `Ganti Mode` (Parry assist), handle layar `Ajang Uji Berhasil` (`Keluar`). |

### Aturan Keamanan Akun (Hard Redlines)
- **Tidak pernah** menyentuh `Revelation` (gacha), `Toko`, `Argent Docks`, `Pembelian Level`, `Buka Beacon of Truth`, ikon `+` refill Vitality/`Waktu Luang`, `Merengkuh Gemintang`, `Debut Rekan`, `Bersihkan Mail` / `Hapus`, atau `Beli Jon's Pizza`.
- `SP_Reconnect_Confirm` menangani disconnect (`Kode Error: 66`), dan `SP_Refill_Cancel` otomatis menekan **`Batal`** jika modal `Tambahkan Waktu Luang` / refill pernah terbuka (nol klik `Konfirmasi`).
- `SP_RedlineGuard` & `SP_EventTabBlocked` (`agent/safety.py`) menjaga layar dan tab `Peristiwa Kota` dari teks moneter/gacha/destruktif ID/EN.
- Jika task gagal atau timeout, screenshot error otomatis disimpan ke `scratch/errors/` (di-gitignore).

---

## Struktur Proyek

```text
runner.py                     # CLI runner
agent/
  coffeehouse.py              # Solver 2D Kedai Kopi (self-template OpenCV) & CustomAction
  device.py                   # Auto-detect & dedup ADB (ro.serialno), landscape reconnect, MinicapStream + Maatouch, Gboard guard
  farming.py                  # Auto-farm opt-in Ajang Uji (Persiapan Harian) & CustomAction
  logger.py                   # Format log [STEP]/[OCR]/[MATCH]/[SKIP]/[DONE]/[ERROR]
  safety.py                   # Redline patterns, Peristiwa Kota whitelist/blocklist & konstanta package/IME
  tasks.py                    # Wrapper Tasker + CustomRecognition/Action
assets/resource/
  pipeline/                   # common, startup, mail_checkin, daily_roam, estate, pass, farming, achievements, newspaper, freetime, coffee (.json)
  image/                      # 4 template bersih (hud_attack_core, ui_home_icon, ui_close_star, menu_mail_icon)
  model/ocr/                  # Symlink otomatis ke cache ppocr_v5 MaaMCP (di-gitignore)
scratch/                      # Screenshot eksplorasi & error dumps (di-gitignore)
```

---

## Batasan & Pengembangan Lanjutan

1. **Kondisi *unclaimed* yang belum sempat dijumpai live**:
   - Pada saat kalibrasi, `Mail`, `Deduksi 14 Hari`, `Jelajah Kota` (skor `130`), dan `Properti Kota` (`0/0`) sedang sudah diklaim/kosong. Cabang **skip** sudah teruji live; cabang **klik klaim aktif** pada layar-layar tersebut (termasuk warna lingkaran milestone emas yang belum diklaim dan dialog reward setelah klaim) sebaiknya diawasi pada reset harian pertama.
2. **Eksekusi farming stage (`Ajang Uji` / auto-battle) & `Kedai Kopi` Stage 2–6**:
   - Modul `farming` tetap *read-only* (`Vitality`). Combat 3D, `Rencana Bertahap`, `Riwayat Bounty`, `Scarlet Gambit`, dan `Hilbert's Hotel` berada di luar cakupan saat ini.
   - `coffee` telah terverifikasi live penuh pada Stage 1 (`Panduan Pemula`, termasuk pesanan multi-slot gelas + bahan dasar yang muncul di paruh akhir match). Stage 2–6 (termasuk potensi bar QTE suhu/busa) belum diuji live dan tetap memakai timeout/debug-frame guard di `scratch/coffee/`.
3. **Bahasa & resolusi tetap**:
   - Pipeline dan template dikalibrasi untuk **Bahasa Indonesia** pada `1280×720` landscape. (Regex sudah menyertakan fallback EN dasar untuk beberapa label utama.)
4. **Khas Redfinger CloudPhone**:
   - Gunakan `MinicapStream` (`29.1 ms` avg) + `Maatouch` (atau `--input adbshell`). Jika `MinicapStream` terhubung saat perangkat masih portrait, `agent/device.py` menunggu rotasi landscape lalu melakukan reconnect otomatis agar tidak terjadi frame setengah hitam.
   - Jangan pakai `MinitouchAndAdbKey` (hang karena `/dev/input/event*` terkunci) atau `RawByNetcat` (timeout).
   - Jangan jalankan `MaaMCP` bersamaan dengan `runner.py` (mencegah konflik daemon `minicap`/input).
   - IME default dijaga otomatis tetap **Gboard**.
   - `adb devices` di Redfinger dapat memunculkan dua alias (`emulator-5554` & `emulator-5556`) untuk `ro.serialno` yang sama; `runner.py` otomatis melakukan deduplikasi.
