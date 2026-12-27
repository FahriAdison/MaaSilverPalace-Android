# AGENTS.md — MaaSilverPalace-Android

Panduan wajib untuk coding agent yang bekerja di repositori ini. Baca sebelum mengubah pipeline, custom action, atau menyentuh perangkat Android.

## 1. Arsitektur & Lingkungan Baku
- **Target**: Silver Palace Android (`com.elementagames.silverpalace.google`, UI **Bahasa Indonesia**, `v1.0.0.41`) di **Redfinger CloudPhone Android 12 non-root**.
- **Resolusi baku**: **`1280×720` landscape**. Semua `roi` pipeline dan koordinat Python wajib berada dalam batas `[0..1280, 0..720]`.
- **Pembagian tanggung jawab**:
  - **Pipeline JSON** (`assets/resource/pipeline/*.json`): alur navigasi 2D, state anchor, retry/timeout, dan guard/interrupt (`[JumpBack]`).
  - **Python** (`agent/*.py`): logika dinamis, parsing angka/OCR, CV/OpenCV template matching (mis. `coffeehouse.py`), combat loop opt-in (`farming.py`), advisor (`gambit.py`), config, privacy masking, dan laporan.
- **Interpreter Python**:
  - Runtime MaaFramework / OpenCV: **`/root/.local/share/uv/tools/maa-mcp/bin/python`** (Python 3.12, `MaaFw 6.0.0`, `ppocr_v5`, `opencv-python`, `numpy`).
  - Gatekeeper repo (stdlib-only, auto-reexec test ke runtime MaaFw bila ada): **`python3 scripts/verify_repo.py`**.
- **Backend Android (Redfinger)**:
  - **Gunakan**: **`MinicapStream`** (`29.1 ms`, default; fallback `MinicapDirect`, `RawWithGzip`) + **`Maatouch`** (default; fallback `adbshell`).
  - **Hindari**: `RawByNetcat` (timeout 15s) dan `MinitouchAndAdbKey` (hang di Redfinger).
  - **Larangan bentrok daemon**: JANGAN jalankan `MaaMCP` atau Mobilerun bersamaan dengan `runner.py` / `tools/*.py --live`.
  - **ADB alias**: `agent/device.py` melakukan auto-dedup `adb devices` berdasarkan `ro.serialno` dan auto-reconnect landscape bila `MinicapStream` attach saat layar masih portrait.

## 2. Aturan Verifikasi State & Anti-Stuck
- Selalu terapkan pola **`deteksi -> aksi -> verifikasi state baru`**. Jangan pernah klik koordinat buta di layar `unknown`.
- Setiap task/loop wajib memiliki `timeout`, `max_hit`, dan debounce multi-frame (2 frame) pada layar hasil/settlement (`Operasional Selesai`, `Ajang Uji Berhasil`, lobby `Scarlet Gambit`).
- Sertakan interrupt aman yang relevan di node navigasi: `[JumpBack]SP_Reconnect_Confirm` (`Kode Error: 66`), `[JumpBack]SP_Refill_Cancel`, `[JumpBack]SP_Overlay_Dismiss`, `[JumpBack]SP_Loading_Wait`.
- Modul yang menghabiskan `Vitality` atau `Waktu Luang` (`farm`, `coffee`) **WAJIB tetap opt-in** (jangan pernah masuk `--task all` / `DEFAULT_ENABLED_TASKS`).

## 3. Daftar Merah Permanen (Zero-Spend Redlines)
Dilarang keras mengklik, mengonfirmasi, atau mengotomatisasi pembelian/penghapusan pada:
- **`Revelation` / Gacha / Pull** (`Merengkuh Gemintang`, `Telur Kejutan`, `Debut Rekan`, ikon HUD Overworld `(909, 44)` / blok `REVELATION_HUD_BLOCK_BOX`).
- **`Kado`** di layar `Partner` (dilarang memberikan/mengonsumsi item kado; di-hard-block di `agent/partner.py`).
- **`Uraikan`** (salvage Motive di `Tas`).
- **`Toko`**, **`Argent Docks`**, termasuk **`Pertukaran Barang Unik`** (`Kabar Kota -> Pertukaran Barang Unik` membuka toko `Argent Docks`).
- **`Transaksi Rahasia`** (toko di Lobby `Scarlet Gambit`).
- **`Pembelian Level`**, **`Buka Beacon of Truth`** (`Truthfinder's Warrant`), **`Beli Jon's Pizza`** (`Properti Kota`).
- **Refill `Vitality` / `Waktu Luang`** (ikon `+`, `Tambahkan Waktu Luang`, Crystal, item stamina). *Catatan 3-layer guard*: di layar `Operasional Selesai` (`Kedai Kopi`), ikon **`Waktu Luang +`** berada tepat di koordinat `(1184, 39)` — sama persis dengan `Close X` Lobby! Jangan hapus `SP_Refill_Cancel`, jangan biarkan `SP_Overlay_Dismiss` mencocokkan teks statis `Item Diperoleh`, dan verifikasi header `Operasional Biasa` sebelum menekan `Close X`.
- **Aksi destruktif**: `Bersihkan Mail`, `Hapus`, salvage/recycle gear atau karakter, ubah teman/guild (`Aliansi Detektif`).

Seluruh pattern redline disimpan dan dirawat di `agent/safety.py` (`REDLINE_PATTERNS`, `BLOCKED_EVENT_TABS`).

## 4. Quirk UI Android Terverifikasi (`EXPLORATION_ATLAS.md`)
- **`ppocr_v5` memecah label 2 baris**: `Eksplorasi Kota` (`Eksplorasi` + `Kota`), `Memory Vault` (`Memory` + `Vault`), `Riwayat Bounty` (`Riwayat` + `Bounty`), `TAP TO START` (`TAP` / `TO` / `START`). Tulis regex pada kata kunci pembeda (mis. `^bounty$`, `eksplorasi`, `memory`).
- **Badge `Baru` menutupi sudut/strip atas kartu menu**: pada `Main Menu P1`, badge berada di `y=255..272` (baris 1), `y=353..373` (baris 2), dan `y=165..180` (atas `Pengumuman`). Arahkan ROI ke label teks bersih di bawahnya (`y=295..325` & `y=395..425`). Di `Menu P2`, pakai full-grid OCR agar tahan pergeseran urutan tile antar-akun.
- **Tombol Back Android (`KEYCODE_BACK / 4`) tidak menutup menu in-game** — selalu gunakan template `ui_home_icon.png` `(1124, 39)` atau `ui_close_star.png` `(1184, 39)`.
- **Layar tanpa ikon `Home` (hanya `Close X` `(1184, 39)`)**:
  - `Telusuri` (Daily Newspaper)
  - `Sparrow Mail`
  - Detail sub-area `Eksplorasi Kota` (`Ringkasan Progres` / `Progres Eksplorasi` — overview-nya punya `Home`, detail-nya tidak)
  - Pin `Peta Dunia`: `Funds Gathering`, `Kedai Kopi`, `Papan Kontrak`, `Eksperimen Pikiran`, `Turnamen Berkuda Kerajaan`, `Ungkap Personel Berbahaya`
  - Sub-layar `Pilih Stage` di `Scarlet Gambit` *(pakai panah kembali kanan atas `(1184, 39)`, bukan `ui_close_star.png`)*
- **`Papan Investigasi`** (Menu P1) adalah Story Case Board — **bukan Bounty**. Bounty (`Riwayat Bounty`) ada di **Menu P2**.
- **Animasi berat**: `Truthfinder's Warrant` (6–7s), `Properti Kota` (5–6s), `Kabar Kota` (4–6s). Beri `post_delay` cukup sebelum membaca header/tab.
- **`Operasional Selesai`** memiliki teks statis `Item Diperoleh` — `SP_Overlay_Dismiss` tidak boleh mencocokkan frasa itu.

## 5. Privasi, Hygiene & IME
- **Masking UID wajib**: seluruh screenshot debug/error/inspeksi/burst wajib lewat `agent/privacy.py:save_masked_image(..., mask_uid=True)` (blok hitam `x=0..260, y=680..720` pada `1280×720`) tanpa memutasi frame mentah CV/OCR.
- **Nol kebocoran rahasia**: dilarang menulis email, UID, token (`ghp_`/`github_pat_`), atau nama akun pribadi di file tracked maupun pesan commit. Jangan commit `scratch/`, `config.json`, `*.log`, atau model `.onnx`.
- **IME wajib Gboard**: selalu pastikan `default_input_method` tetap `com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME` (`ensure_gboard_ime()`) sesudah sesi ADB/Android.

## 6. Perintah DevKit Cepat
```bash
PY=/root/.local/share/uv/tools/maa-mcp/bin/python

# Inspeksi layar (offline atau live read-only tanpa sentuhan)
$PY tools/inspect_screen.py --image scratch/step3_unique/p2_eksplorasi_kota.png --regex "eksplorasi|morgue"
$PY tools/inspect_screen.py --live --roi 1005,18,78,40

# Rekam frame beruntun & hitung ROI diff animasi/mini-game (100% read-only)
$PY tools/burst_capture.py --frames 8 --interval-ms 120

# Gatekeeper wajib sebelum commit/push (py_compile + JSON/ROI + unit test + privacy)
python3 scripts/verify_repo.py
```

Referensi lintas-bahasa ID ↔ EN ↔ CN tersedia di [GLOSSARY.md](GLOSSARY.md). Peta koordinat lengkap di [EXPLORATION_ATLAS.md](EXPLORATION_ATLAS.md).
