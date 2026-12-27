# UPGRADE_BENCHMARK.md — Riset & Perbandingan Ekosistem Silver Palace GitHub

Hasil riset langsung terhadap repositori komunitas aktif di `github.com/topics/silver-palace` (dicek per `2026-12-26`) untuk mengidentifikasi fitur dan pola arsitektur terbaik yang **realistis diadaptasi ke Android non-root** (ADB + CV/OCR murni, tanpa modifikasi file APK maupun memori game).

---

## 1. Perbandingan Repositori Referensi

| Repositori | Stack & Lisensi | ★ / Status | Kekuatan Utama yang Ditemukan | Kekurangan / Batasan untuk Android |
| :--- | :--- | :---: | :--- | :--- |
| **`ArsvineZhu/MaaSilverPalace`** | Go + MaaFramework 6.0 · `AGPL-3.0` | `17` · Aktif (`1.0.0`) | Arsitektur HSM modular (`ariadne`), **unified stamina & free-time budget planner**, **auto-highest mode** Coffeehouse/Gambit, **multi-language vocabulary table**, laporan ringkasan & notifikasi berlapis, MXU GUI. | Berorientasi Windows + hotkey keyboard (`ESC`, `W`, `F`). |
| **`yiboTvT/ok-spa`** | Python + `ok-script` 3.x · `AGPL-3.0` | `54` · Aktif (`v1.0.7`) | **Auto-masking UID pojok kiri bawah** (solid black mask pada seluruh screenshot debug/notifikasi tanpa mengganggu CV mentah!), queue task toggleable (`config`), `reports/` tracking, multi-account switcher & recovery per-ruangan. | GUI PySide6 & scheduler Windows. |
| **`Xicheng-Z/ok-sp`** | Python + `ok-script` · `AGPL-3.0` | `76` · Sangat aktif | Fix **akun baru yang belum membuka menu tertentu** (`#530`), fix badge **`Baru`/`新` yang menutupi tombol/panah** (`#529`), **verifikasi sisa kuota sebelum kirim/klaim** (`#428`), test `stop & release keys` (`#523`). | Khusus PC Windows, belum mendukung layar sentuh Android. |
| **`MurasakiYou/silver-palace-bureau`** | Python + Electron · Custom | `40` · Aktif (`1.5.6`) | Bot Coffeehouse dengan **alasan eksplisit mengapa pause/refuse start**, auto-resume setelah jeda tenang 2 detik, diagnosis stall Gambit, opsi MCP server & panduan hadiah karakter. | Banyak fitur berbasis **PC modding/Lua/UE5** (chest finder, auto-parry/dodge berbasis hook) — **diabaikan**. |
| **`1606835963aa/SilverCityGambler`** *(Alf Assistant / 阿芙小助手)* | Python + OpenCV + WinRT OCR · `AGPL-3.0` | `26` · Aktif (`v1.2.1`) | Fokus dalam ke **Scarlet Gambit** (Balatro-like) & **Coffee Workshop**: **debounce konfirmasi multi-frame** saat animasi skor agar tidak salah deteksi akhir babak, pembedaan efek mahkota vs stack toko, README bilingual + ikon transparan ringan. | Khusus desktop Windows (`WinRT OCR` + `pywebview`). |
| **`MaaSilverPalace-Android`** *(proyek ini)* | Python 3.12 + `MaaFw 6.0` + `ppocr_v5` + `Maatouch` · `GPL-3.0` | Lokal / Publik | **Satu-satunya** yang dioptimalkan untuk **Android 12 non-root (`1280×720`)**: `MinicapStream` `29.1 ms`, deduplikasi ADB `ro.serialno`, 3-layer refill cancel guard, full-grid Menu P2 OCR, whitelist `Peristiwa Kota`, zero-OCR Coffeehouse & opt-in `Ajang Uji` auto-farm. | Sebelum upgrade: belum punya `config.json`, belum auto-mask UID di screenshot debug, ringkasan run masih teks datar, belum ada debounce multi-frame di settlement Coffeehouse/Farm. |

*(Repo lain yang diperiksa di topic `silver-palace` dan sengaja tidak relevan untuk Android daily assistant: `NekoGame` gacha tracker JS, `gacha-setup` Blender, `silver-palace-launcher`/`nadare`/`dolphin-launcher` launcher Mac/Linux, `silverpalace-toolbox`/`SpBridge`/`silver-palace-keys`/`SilverPalaceExtractor` mod/Lua/ekstraksi aset UE5.)*

---

## 2. Matriks Adaptasi ke Android Non-Root

### A. Diadopsi Sekarang (Upgrade Paket Tahap 2)
1. **Profil Konfigurasi Terpusat (`config.json` + `config.example.json`)** *(adaptasi `MaaSilverPalace`, `ok-spa`, `ok-sp`)*
   - Memungkinkan user mengatur `enabled_tasks`, preset `coffee` (`stage`, `max_runs`, `skip_reward`), preset `farm` (`stage`, `vitality`, `tier`), `privacy.mask_uid`, dan `report.save_json` tanpa mengetik flag panjang; flag CLI selalu meng-override `config.json`.
2. **Auto-Masking UID di Screenshot Debug/Error** *(adaptasi `ok-spa`)*
   - Masker hitam solid otomatis pada area UID pojok kiri bawah (`x=0..260, y=680..720` pada `1280×720`) sesaat sebelum `cv2.imwrite(...)` di `scratch/errors/` dan `scratch/coffee/`. Frame mentah untuk CV/OCR tetap utuh.
3. **Laporan Ringkasan Akhir Run Terstruktur** *(adaptasi `MaaSilverPalace` & `ok-spa`)*
   - Mencetak tabel status per modul, total durasi, nilai/perubahan `Vitality` & `Waktu Luang`, serta daftar node klaim yang benar-benar terpicu (plus simpan opsional JSON bersih ke `scratch/reports/`).
4. **Settlement Multi-Frame Debounce, Alasan Skip Eksplisit & Fallback EN+ID** *(adaptasi `SilverCityGambler`, `silver-palace-bureau`, `MaaSilverPalace`)*
   - Debounce 2 frame berurutan saat mendeteksi `Operasional Selesai`/`Gagal` di `coffeehouse.py` dan akhir arena di `farming.py` agar animasi transisi/skor tidak disalahartikan sebagai selesai.
   - Keyword fallback EN+ID pada layar `Kedai Kopi` & log alasan skip/pause yang jelas.

### B. Status Implementasi Fitur Lanjutan (Terbaru)
- **Selesai — Badge `Baru`-proof Menu Anchoring (`ffede42`)** *(pelajaran `ok-sp #529/#530`)*: hardening ROI & anchor di `common.json`, `daily_roam.json`, `mail_checkin.json`, `estate.json`, `pass.json`, `freetime.json` agar menghindari strip badge `Baru` (`y=255..272`, `y=353..373`, `y=165..180`).
- **Selesai — Auto-Highest `Kedai Kopi` Stage (`617da13`)**: perbaikan ROI kartu `Kedai Kopi` (`[70,500,260,110]`), opsi `--coffee-stage auto`, dan lulus uji live Stage #3 `Perpaduan Kopi dan Susu` (`15` gelas, skip-reward `142.35s`, Stage 4–6 masih terkunci di akun utama).
- **Selesai — `Riwayat Bounty` Read-Only (`b912f73`)**: opt-in `--task bounty` (cek status kontrak aktif/kosong tanpa belanja/combat; `Pertukaran Barang Unik` terkonfirmasi membuka toko `Argent Docks` sehingga diblokir).
- **Selesai — `Scarlet Gambit` Advisor Read-Only (`be49420`)**: opt-in `--task gambit --gambit-mode advisor` dengan `evaluate_best_hand()` pure-Python (`Straight Flush`..`High Card`), debounce 2-frame exit, `SP_Gambit_StageBack`, dan blokir ketat `Transaksi Rahasia`.
- **Selesai — Live Full `240 Vitality` `--task farm` (`84f1fa7`)**: `Combat Training #3` (`120v`) + `Motive Analysis #3` (`120v`), `Vitality` `240/240 -> 1/240` dalam `684.83s`.

### C. Eksplorasi Mandiri Fitur Unik Android (Di Luar 5 Repo PC)
Detail lengkap koordinat, OCR Bahasa Indonesia, dan matriks kelayakan dicatat di **`EXPLORATION_ATLAS.md` §6**:
- **`Eksplorasi Kota`**: kotak hadiah tampak di `Morgue Street`, `Four Crowns Street`, `Riverside`, `Felix`, `Meadow`, `Bridgehead` (kandidat kuat **Tier 1** berikutnya).
- **`Gabungkan Material`**, **`Memory Vault` (`Koleksi Pustaka 0/57`, `Kabar dari Penjuru Kota 1/9`)**, **`Komisi -> Pengembangan Bisnis`** (termasuk quest unlock **`Hilbert's Hotel`**!), **`Pola Tempur`** (`Pelatihan Dasar` + `Pelatihan Khusus`), **`Eksperimen Pikiran`** (`Brainstorm` gated `Hipotesis 10` & `Ongoing Project`), **`Turnamen Berkuda Kerajaan`** (4 lintasan × `60 Crystal`), **`Ungkap Personel Berbahaya`** (`Shrieking Harpy`: tombol `Pergi` + `Lacak`), **`Ganti Mount`**, **`Sparrow Mail`**, dan **`Ensiklopedia Tutorial`**.

### D. Kandidat Berikutnya (Opsional)
- **Audit & klaim hadiah `Eksplorasi Kota`** + **tracker `Komisi` / `Brainstorm`**.
- **Kalibrasi QTE `Kedai Kopi` Stage 4–6** *(setelah terbuka di akun utama)*.
- **Opsional mode MCP tipis / Telegram/webhook ringkasan run** *(opt-in tanpa menyimpan secret di repo)*.

### E. Sengaja Tidak Diadopsi
- Modding client, injeksi Lua (`SpBridge`), ekstraksi AES key/model UE5 (`silver-palace-keys`, `SilverPalaceExtractor`).
- Auto-parry/auto-dodge berbasis pembacaan memori atau hook proses (melanggar prinsip zero-injection & berisiko tinggi terhadap akun).
- Chest finder / exploration overlay khusus PC (`silver-palace-bureau`).
