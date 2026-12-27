# EXPLORATION_ATLAS.md — Peta Menyeluruh Silver Palace Android (`v1.0.0.41`)

Dokumentasi hasil eksplorasi mendalam (*Phase 4A*, 100% read-only tanpa belanja/gacha/konsumsi Vitality) pada **Silver Palace Android** (`com.elementagames.silverpalace.google`, `1280×720` landscape, UI **Bahasa Indonesia**) di Redfinger CloudPhone, dibandingkan dengan 3 repositori PC open-source (`ArsvineZhu/MaaSilverPalace`, `yiboTvT/ok-spa`, `Xicheng-Z/ok-sp`).

Semua screenshot mentah tersimpan di `scratch/explore_deep/` (di-gitignore). Pipeline Phase 0–3 tetap utuh tanpa perubahan.

---

## 1. Dual Mata Uang Stamina / Aktivitas & Zona Redline

| Mata Uang / Resource | Teramati Live | Lokasi Tampil (`1280×720`) | Catatan Keamanan |
| :--- | :---: | :--- | :--- |
| **`Vitality`** (energi tempur) | `175 → 180 / 240` | `Agenda -> Ajang Uji` `[921, 21, 148, 35]`, `Peta Dunia` `[956, 29, 85, 22]` | Ikon `+` di kanan angka adalah **refill trap** — DILARANG diklik. |
| **`Waktu Luang`** (*Free Time*) | `69 / 300` | `Kabar Kota` `[966, 23, 107, 32]` | Dipakai untuk klaim hadiah `Kedai Kopi`, `Scarlet Gambit`, dll. |
| **`Ounce`** (silver/uang kota) | `574,260` | `Properti Kota` `[988, 27, 81, 24]` | Gratis dari `Telusuri` (Newspaper, `+20,000`/edisi) & `Properti Kota`. |

### Daftar Zona Redline (Wajib Dihindari 100%)
- **Main Menu Page 1**: `Toko` `(880, 290)`, `Revelation` `(968, 290)`, `Argent Docks` `(1060, 392)`, tombol Power/Logout `(1198, 189)`.
- **Dalam `Peristiwa Kota`**:
  - Tab **`Merengkuh Gemintang`** (undian *Telur Kejutan* Mount `Nightstride`, tombol `Buka ×1`).
  - Tab **`Debut Rekan`** (tautan langsung ke banner gacha `Revelation`).
- **Dalam `Truthfinder's Warrant` (Battle Pass)**: `Pembelian Level` `[1058, 131, 108, 22]`, `Buka Beacon of Truth` `[1004, 652, 161, 23]`.
- **Dalam `Mail`**: `Bersihkan Mail` `[93, 644, 133, 28]`, `Hapus` `[1018, 643, 66, 33]`.
- **Dalam `Properti Kota`**: `Beli Jon's Pizza` `[94, 236, 132, 26]` (jangan diklik sebelum fitur investasi diaktifkan eksplisit).
- **Dalam `Agenda` / `Peta Dunia`**: ikon `+` di sebelah angka `Vitality` (`x >= 1030`).
- **Dalam `Aliansi Detektif`**: jangan ubah `Daftar Teman`, `Daftar Hitam`, atau `Pengajuan Teman`.

---

## 2. Quirks UI & Perilaku Navigasi Android (`1280×720`)

| Quirk | Fakta Live | Implikasi Pipeline |
| :--- | :--- | :--- |
| **Title Screen OCR** | `TAP TO START` terpecah jadi `TAP` `[506,542]`, `TO` `[586,541]`, `START` `[654,538]` (atau `STAR`+`1`). | `runner.py --task startup` **terbukti lulus live cold-start (`57.55s`)**: `TapToStart -> 7× Loading_Wait -> SP_InWorld_Anchor`. |
| **Disconnect Dialog** | `Koneksi internet terputus karena tidak stabil. Silakan login kembali.` + `Kode Error: 66` + `Konfirmasi` `[597,496,85,24]`. | Setelah klik `Konfirmasi`, game restart: splash `ElementA` (~4s) → resource check `Versi: 1.0.0.41` (~10s) → Title Screen (~25s). Layak dijadikan `[JumpBack]` interrupt di Phase 4B. |
| **Tombol Back Android** | `KEYCODE_BACK (4)` **tidak menutup** halaman `Mail` / sub-menu. | Wajib pakai `ui_home_icon.png` `(1124, 39)` atau `ui_close_star.png` `(1184, 39)`. |
| **Layar Tanpa Ikon `Home`** | **`Telusuri` (Newspaper)** & **pin `Peta Dunia`** (`Funds Gathering`, `Kedai Kopi`) **tidak punya** ikon `Home (1124, 39)` — hanya `Close X (1184, 39)`. | Recovery universal wajib mengklik `Close X` ketika `Home` tidak tampak (sudah didukung oleh urutan `ReturnToHome`). |
| **Beda Nama Menu PC vs Android** | `Papan Investigasi` (Menu P1) adalah **Story Case Board**, bukan Bounty! **Bounty (`Riwayat Bounty`)** berada di **Menu P2 `(211, 290)`**. | Pastikan navigasi Bounty mengarah ke Menu P2. |
| **Waktu Animasi Berat** | `Truthfinder's Warrant` butuh **6–7s**, `Properti Kota` **5–6s**, `Kabar Kota` **4–6s**, `Papan Investigasi` **4–5s**. | Beri `post_delay` memadai & verifikasi anchor header sebelum tap tab internal. |
| **Grafik Redfinger** | `Pengaturan → Grafik` menunjukkan **`Beban perangkat: Berlebih`** (`Resolusi: Tinggi`, `Kepadatan Kerumunan: Sangat Tinggi`, `Frame Rate: 60`). | Menurunkan preset grafik (manual oleh user) berpotensi mempercepat animasi transisi & meringankan beban Redfinger. |

---

## 3. Peta Lengkap Menu & Sub-Menu yang Telah Dieksplorasi

### 3.1 Main Menu Page 1 (dari Overworld `(1190, 44)`)
- Anchor: `Unstuck` `[1118, 465, 64, 19]` + ikon `Mail` `(1018, 189)`.
- **Baris Tool Kanan Atas**: Camera `(958,189)`, **Mail `(1018,189)`**, Pengumuman `(1078,189)`, **Pengaturan `(1139,189)`**, Power/Logout `(1198,189)` *(REDLINE)*.
- **Tile Aman**: `Peristiwa Kota` `(132,300)`, `Agenda` `(305,290)`, `Karakter` `(398,290)`, `Rekan` `(488,290)`, `Truthfinder's Warrant` `(1060,290)`, `Peta` `(1152,290)`, `Kabar Kota` `(132,392)`, `Tas` `(305,392)`, `Komisi` `(398,392)`, `Rencana Bertahap` `(488,378)`, `Partner` `(785,392)`, `Talent` `(878,392)`, `Properti` `(968,392)`, `Papan Investigasi` `(1152,392)`.
- **Panah Page 2**: `(1241, 342)`.

### 3.2 Main Menu Page 2 (panah kiri balik ke P1: `(39, 342)`)
| Tile | Koordinat | Isi / Fungsi Teramati | Padanan PC (`MaaSilverPalace`) |
| :--- | :---: | :--- | :--- |
| **`Gabungkan`** | `(125, 290)` | Synthesis material (belum dibuka lebih dalam) | `合成` (Synthesis) |
| **`Riwayat Bounty`** | `(211, 290)` | Kosong: `Belum ada target pelacakan.` + **`Pergi ke Papan Kontrak` `[548, 379, 193, 23]`** | `悬赏缉录` (Bounties, 0 Vitality!) |
| **`Aliansi Detektif`** | `(305, 290)` | Read-only: `Daftar Teman (6/100)`, `Cari Teman`, `Daftar Hitam`, `Pengajuan Teman` | `侦探联盟` (Friends) |
| **`Eksplorasi Kota`** | `(398, 290)` | Progres distrik: `Morgue Street` (`27.67%`: `Riverside`, `Felix`), `Four Crowns Street` (`29.88%`), `Dayfair Way` (`15.80%`: `Meadow`, `Bridgehead` `20.18%`) | `城区探索` (Exploration milestones) |
| **`Ganti Mount`** | `(488, 290)` | Pemilihan kendaraan/mount | — |
| **`Sparrow Mail`** | `(785, 290)` | Surat cerita / lore (`Koran Hari Ini`, `Berita Ledakan Krematorium`, dll. — terpisah dari `Mail` hadiah!) | `雀鸟邮件` (Story mail) |
| **`Ensiklopedia Tutorial`** | `(878, 290)` | Panduan gameplay | `教程百科` |
| **`Memory Vault`** | `(968, 290)` | Arsip cerita/memori | — |
| **`Pencapaian`** | `(1060, 290)` | Kategori: `Perjalanan Pahlawan` (`53%`), `Susunan Dunia` (`24%`), `Kilas Balik & Alur Tersembunyi` (`0%`), `Konflik Dramatis` (`23%`), `Alur Karakter` (`35%`). **Tombol `Ambil Semua` `[1060, 652, 96, 21]`** *(tampak titik merah di P2!)*. | `成就` (Achievements) |
| **`Berita`** | `(1152, 290)` | `Ikuti dan Dapatkan Hadiah` (link sosmed; status: `Kamu sudah mendapatkan semua hadiah.`) | — |
| **`Telusuri`** | `(125, 392)` | **Daily Newspaper!** `Estimasi Pendapatan: 20000` Ounce, 4 slot artikel `+` di tengah, daftar 4 berita di `Berita Yang Tersedia` (kanan). **Tanpa ikon Home** (pakai `Close X`). | `发报` (Daily Newspaper — gratis!) |

---

### 3.3 Area 1 — `Agenda` & Daftar Lengkap Stage `Ajang Uji`

Tab atas `Agenda` (`y ≈ 113`): **`Jelajah Kota`** `(165, 113)` · **`Ajang Uji`** `(377, 113)` · **`Eksperimen Pikiran`** `(625, 113)` · **`Pola Tempur`** `(870, 113)`.
> *Perbandingan PC:* Di `MaaSilverPalace` (`v1.0.0.36`), tab ke-3 adalah `Hilbert's Hotel`. Pada Android `v1.0.0.41` akun ini, **`Hilbert's Hotel` belum muncul di tab Agenda** (kemungkinan terbuka oleh progres cerita/Level Krisis tertentu atau diakses dari lokasi di kota).

#### A. `Ajang Uji` (6 Kategori Sidebar Kiri, `x ≈ 155`)
**Tidak ada fitur *Sweep/Sapu* di Android maupun PC!** Semua tombol bertuliskan **`Pergi`**: diuji live pada `Funds Gathering`, tombol `Pergi` membuka **pin Peta Dunia** (`North Church Quarter, Dayfair Way, High Peers`) dengan keterangan `Konsumsi Vitality: 30` dan tombol **`Pindah Cepat` `[952, 652, 100, 23]`** (wajib jalan ke hourglass + battle + ambil reward beacon).

| Kategori (Koord Y) | Jumlah Stage | Biaya | Daftar Stage Live (OCR Android `v1.0.0.41`) | Perbandingan PC (`v1.0.0.36`) |
| :--- | :---: | :---: | :--- | :--- |
| `Target Pengembangan` (`y=196`) | Dinamis | `30`/`60` | Mengikuti karakter target (contoh: `Tinsley` → `Funds Gathering`, `Combat Training`) | Sama (`培养目标`) |
| `Persiapan Harian` (`y=276`) | `3` | `30` | `Combat Training` (Insight), `Motive Analysis` (Motive), `Funds Gathering` (Ounce) | Sama (3 stage) |
| `Eksplorasi Potential` (`y=355`) | `7` | `30` | `Experimentum Ignis`, `Glaciei`, `Fulminis`, `Gravitatis`, `Radiationis`, `Albi`, `Ferruginis` *(butuh scroll)* | Sama (7 stage) |
| `Persiapan Implement` (`y=434`) | **`7`** *(+1 baru!)* | `30` | `Wolf King's Hunt`, `Superintendence`, `Rebels' Turmoil`, `Stonefall Artillery`, `Foreign Challenge`, `Knightly Joust`, **`Fleeting Lamplight`** (`Centuries of Wisdom` / `Séance`) *(scroll horizontal)* | PC docs baru `6` — **`Fleeting Lamplight` tambahan baru di v1.0.0.41!** |
| `Penguasaan Method` (`y=513`) | `6` | `30` | `Hero's Path`, `Guardian's Resilience`, `Outlaw's Determination`, `Victim's Decree`, `Saviour's Aid`, `Witness's Verdict` | Sama (6 stage) |
| `Tinjau Kasus` (`y=592`) | `1` terbuka | `60` | `The Eternal and the Ephemeral` (`Embryo in a Bottle`) | PC punya 2 (`+ Farewell and Immolation`, kemungkinan terkunci progres) |

#### B. `Eksperimen Pikiran` & `Pola Tempur` (`0 Vitality`)
- **`Eksperimen Pikiran`**: `Brainstorm` (siklus berkala, `15hr 4j`, `700 Crystal` + `560,000 Ounce`, `12` bintang) dan `Ongoing Project` (permanen, `1600 Crystal` + `680,000 Ounce`, `12/30` bintang).
- **`Pola Tempur`**: 5 tutorial tempur sekali jalan (`10 Crystal` tiap stage): `Tactical Assault`, `Parry dan Cahaya Kuning`, `Dodge dan Cahaya Merah`, `Beralih Karakter dan Kombo`, `Nilai Stun dan Eksekusi`.

---

### 3.4 Area 2 — `Peristiwa Kota`, `Rencana Bertahap`, & `Papan Investigasi`
- **`Peristiwa Kota`** (header `[118,33]`):
  - Tab visible atas: `Deduksi 14 Hari` *(permanen login)*, `Jejak Pertumbuhan` *(milestone Reputasi 10/20/30/40/60)*, **`Merengkuh Gemintang`** *(REDLINE undian)*, `Rekan Penelitian` *(gratis `Susan` via Ongoing Project Hipotesis 5)*, **`Debut Rekan`** *(REDLINE link `Revelation`)*, `Panduan Pengelana Kota` *(target eksplorasi / Collective Nightmares / Patroli Gabungan / Scarlet Gambit)*.
  - Tab bawah (hasil scroll): `Eksperimen Pikiran`, `Misi Bounty`, `Kasus Besar`, `Komisi Pribadi` (×2).
- **`Rencana Bertahap`** (Menu P1 `(488, 378)`): saat ini **`Fase 1`** (`5/7` selesai, tersisa `Melakukan Investasi Properti 2×` & `Pelatihan Dasar: Tactical Assault`). Tombol belum selesai bertuliskan `Pergi`.
- **`Papan Investigasi`** (Menu P1 `(1152, 392)`): papan kasus cerita (`Kasus Utama`: `Hingga Menjadi Abu` Bab I, `Kasus Cinderella`).

---

### 3.5 Area 3 — `Kabar Kota`, `Aktivitas Hiburan` (Mini-Game), & `Properti Kota`
- **`Kabar Kota`** (Menu P1 `(132, 392)`, `LV.7 Popularitas`, **`Waktu Luang: 69/300`**):
  - **`Properti`** `(270, 380)` (*Relationship Network* / Estate shortcut)
  - **`Aktivitas Hiburan`** `(640, 300)` (*Universal Affairs* — berisi 4 kartu vertikal):
    1. **`Kedai Kopi`** (`Riverside, Morgue Street, High Peers`) → pin Peta Dunia dengan tombol `Pindah Cepat` `[942, 651, 103, 25]`. *(Di PC: pure 2D setelah masuk konter NPC `Ginkgo`; kelebihan topping tidak dikurangi skor!)*
    2. **`Turnamen Berkuda Kerajaan`** (*Royal Horse Race*, 3D balap kuda).
    3. **`Scarlet Gambit`** (card game pure 2D setelah sampai meja NPC; konsumsi `Waktu Luang` untuk klaim hadiah).
    4. **`Ungkap Personel Berbahaya`** (*High-Risk / Werewolf*, patroli & battle kota).
  - **`Pertukaran Barang Unik`** `(960, 380)` (*Insider Trade* — belanja silver, tidak disentuh selama eksplorasi).
- **`Properti Kota`** (Menu P1 `(968, 392)`): `Bisa Diklaim Sekarang` (`0 / 0`, `+0/menit`), `Milestone: Beli Jon's Pizza` *(di-skip)*, area `Felix (Utara)` / `Felix (Selatan)`. (Pada akun ini belum ada properti aktif yang menghasilkan Ounce/menit.)

---

### 3.6 Area 4 — `Peta Dunia` & Filter
- Akses via Main Menu P1 `Peta` `(1152, 290)` (atau dari pin `Agenda` / `Kabar Kota`).
- Kontrol `1280×720`: Header distrik + `% Eksplorasi` `[126, 48]`, `Vitality` `[956, 29]`, Zoom slider kanan `x=1208` (`+`/`-`), **Filter Peta** `(1208, 661)` → membuka `Tampilkan Lainnya` (`Strandean Flowway`, dll.).
- Distrik/landmark terlihat di sekitar `Riverside`: `S.T.A.T.S.`, `Timely Newsstand`, `Gourmet Market`, `North Church Quarter`, `Freemen Square`, `Boutiques`, `Ballroom`, `The Corner Clinic`.
- **Quirk**: Pin `Lokasi Aktivitas` dan pin `Funds Gathering` hanya menampilkan **`Close X (1184, 39)`** (tanpa `Home`), sedangkan layar Peta utama menampilkan **`Home (1124, 39)`** dan **`Close X (1184, 39)`**.

---

### 3.7 Area 5 — Menu Sistem (`Pengaturan`, `Aliansi Detektif`, `Karakter`, `Tas`)
- **`Pengaturan`** (Menu P1 `(1139, 189)`): 7 tab vertikal kiri (`x=100`):
  1. `Grafik` (`y=126`) — **`Beban perangkat: Berlebih`** (`Kualitas: Kustom`, `Resolusi: Tinggi`, `Kepadatan Kerumunan: Sangat Tinggi`, `Frame Rate: 60`).
  2. `Audio` (`y=208`)
  3. `Kontrol` (`y=294`)
  4. `Bahasa` (`y=380`)
  5. `Akun` (`y=462`)
  6. `Pertempuran` (`y=546`) — penting bila nanti membangun `SettingsGuard` (mode *Sederhana*) untuk auto-combat!
  7. `Lainnya` (`y=632`) — kemungkinan berisi kunci orientasi minimap.
- **`Aliansi Detektif`** (Menu P2 `(305, 290)`): `Daftar Teman (6/100)`, `Cari Teman`, `Daftar Hitam`, `Pengajuan Teman` (read-only, tidak disentuh).
- **`Karakter`** (Menu P1 `(398, 290)`): butuh loading 3D ~5s → header `Identitas Karakter`, contoh `Cinderella` (`Lv. 50`, `Outlaw`, `Skill Striker`), tombol `Lihat Method`, `Potential Break`, `Partner` (read-only).
- **`Tas`** (Menu P1 `(305, 392)`): sempat terlewat pada transisi close/open menu (non-kritis untuk daily MVP; belum dipetakan tab-tab internalnya).

---

## 4. Matriks Kelayakan Otomatisasi Android

| Tier | Fitur | Alasan Teknis | Estimasi Usaha | Risiko Akun |
| :---: | :--- | :--- | :---: | :---: |
| **Tier 1** *(Mudah & Aman)* | **`Telusuri` (Daily Newspaper)** | 2D murni, **gratis `+20,000 Ounce`/edisi**, cuma pilih 4 artikel lalu terbitkan (sudah terbukti stabil di PC `MaaSilverPalace`). | Rendah | **Nol** |
| **Tier 1** *(Mudah & Aman)* | **`Pencapaian` (Achievements Claim)** | 2D murni, ada tombol **`Ambil Semua` `[1060, 652]`** (saat ini ada titik merah!). | Rendah | **Nol** |
| **Tier 1** *(Mudah & Aman)* | **Interrupt Reconnect (`Kode Error: 66`)** | Pop-up `Konfirmasi (640, 508)` + tunggu cold-start `SP_StartupAndLogin` (yang sudah **lulus live `57.55s`**!). | Rendah | **Nol** |
| **Tier 1** *(Mudah & Aman)* | **Klaim `Peristiwa Kota` Aman (whitelist tab)** | Perluas `mail_checkin.json` untuk cek tab aman (`Deduksi 14 Hari`, `Jejak Pertumbuhan`, `Panduan Pengelana Kota`) sambil memblokir keras `Merengkuh Gemintang` & `Debut Rekan`. | Rendah | **Nol** |
| **Tier 1** *(Read-only)* | **Audit `Kabar Kota` (`Waktu Luang`) + `Eksplorasi Kota`** | Baca `Waktu Luang` (`69/300`) & cek progres `Eksplorasi Kota` dalam laporan harian CLI. | Rendah | **Nol** |
| **Tier 2** *(Menengah)* | **`Kedai Kopi` (Coffeehouse 2D)** | Setelah teleport `Pindah Cepat` + jalan sedikit ke `Ginkgo`, gameplay **100% 2D** dan **kelebihan topping tanpa penalti** (mode opt-in `Waktu Luang` / skip reward). | Menengah | Rendah (opt-in `Waktu Luang`) |
| **Tier 2** *(Menengah)* | **`Riwayat Bounty` (Papan Kontrak)** | `0 Vitality`, hadiah Reputasi/Activity/Gem. Butuh teleport + jalan mendekati target 3D + auto-combat sederhana. | Menengah–Tinggi | **Nol** |
| **Tier 2** *(Menengah)* | **`Ajang Uji` (`Persiapan Harian`, dll.)** | **Tanpa Sweep!** Butuh `Pindah Cepat` + jalan ke hourglass + battle 3D + tombol `SettingsGuard` (mode Sederhana) + klaim beacon. | Tinggi (di layar sentuh) | Sedang (konsumsi `Vitality`) |
| **Tier 2** *(Menengah)* | **`Scarlet Gambit` (Card Solver)** | Pure 2D setelah masuk meja NPC, tetapi butuh port solver kartu & ROI kartu Android. | Tinggi | Rendah (opt-in `Waktu Luang`) |
| **Tier 3** *(Kompleks / Manual)* | **`Turnamen Berkuda Kerajaan`** | Balap 3D real-time butuh kontrol steering analog presisi di Android. | Sangat Tinggi | Rendah |
| **Tier 3** *(Kompleks / Manual)* | **`Eksperimen Pikiran` / `Hilbert's Hotel` / `Ungkap Personel`** | Navigasi ruangan 3D / draft kartu / combat taktis multi-wave — lebih efektif & cepat manual di Android atau via PC. | Sangat Tinggi | Nol–Rendah |
| **Dilarang** | `Revelation`, `Toko`, `Argent Docks`, `Merengkuh Gemintang`, `Debut Rekan`, `Buka Beacon of Truth`, `+` Vitality | Berisiko menghabiskan mata uang/item berharga. | — | **Tinggi (REDLINE)** |

---

## 5. Rekomendasi Urutan Pengembangan **Phase 4B+**

1. **Phase 4B — Quick Wins Tier 1 (Selesai — Commit `6e584e0`)**:
   - **`ReconnectGuard`** (`Kode Error: 66` → `Konfirmasi` → auto-run `SP_StartupAndLogin`).
   - **`ClaimAchievements`** (`Menu P2 -> Pencapaian -> Ambil Semua [1060, 652]`) — live-verified **`+55 Crystal`**.
   - **`DailyNewspaper`** (`Menu P2 -> Telusuri`, drag 4 slot dengan Slot 4 target `(640, 580)` → `Serahkan Plat Cetak` `[881,653,191,27]` → `Konfirmasi` `[740,431,86,24]` → `Berhasil Diterbitkan` → `Selesaikan Pekerjaan` `[998,651,146,25]` → `Diperoleh 20000`, keluar via `Close X`!).
   - **`ReadFreeTime`** (`Waktu Luang: X/300` di `Kabar Kota`).
   - **Whitelist tab `Peristiwa Kota`** (`Deduksi 14 Hari` + `Jejak Pertumbuhan`) & **hard-block** `Merengkuh Gemintang` / `Debut Rekan`.
2. **Phase 4C — Hardening Pop-up & Recovery (Selesai — Commit `7a24818`)**:
   - Regex `Diperoleh` / `Tekan area kosong untuk menutup.`, `SP_News_ConfirmLeave` (`Tinggalkan Plat Cetak`), `Close X` fallback, `ReconnectGuard` di seluruh node entry, dan auto-reconnect landscape untuk `MinicapStream`.
3. **Phase 4D — `Kedai Kopi` / Coffeehouse 2D Opt-In (Selesai)**:
   - **Rute masuk**: `Kabar Kota` → `Aktivitas Hiburan (640,300)` → `Kedai Kopi (180,400)` → `Pindah Cepat (994,664)` → jalan maju via `adb shell input swipe 226 560 226 455 1500` → tap prompt `Kedai Kopi [719,367,83,23]`.
   - **Lobby**: `Waktu Luang` `[1012,16,74,42]` (berhenti kiri ikon `+` di `x=1090`), stage card `y=[182,271,361,447,538,626]` (unlocked `card_mean=175–189` vs locked `83–88`), biaya `[740,178,220,48]`, `Mulai (1036,616)`. Keluar via `Close X (1184,39)` memunculkan modal **`Tutup Kedai` / `Tinggalkan Kedai Kopi?`** → `Tinggalkan (780,446)`.
   - **Match 2D (shifted left vs PC)**: Exit door `(84,36)`, order row `y=[200,320,440]`, slot `x=[(178..234),(248..304),(318..374)]`, right panel `x=[945,1055,1165]` (`Step 1` radio single-select Biji Kopi `y=220` & Ukuran Gelas `y=410`; `Step 2` checkbox Bahan Dasar `y=220`, Sirop `y=405`, Krim `y=545`), `Berikutnya (1055,646)` (ON: `max~235/p95~147` vs OFF: `max<=112/p95<=80`). Kelebihan topping tidak dikurangi skor.
   - **Settlement & Refill Safety Trap**:
     - `Operasional Selesai` menampilkan teks statis **`Item Diperoleh`** (JANGAN dicocokkan oleh `SP_Overlay_Dismiss`!) dan **`Waktu Luang +`** berada di `(1185..1198, 26..52)` — **persis di koordinat `Close X (1184,39)` Lobby!**
     - Sebelum klaim: `Lewati dan Keluar` `(357,664)`, `Tantang Ulang` `(640,664)`, `Ambil Hadiah` `(921,664)`. Setelah klaim: tombol kiri berubah menjadi **`Keluar`** `(427,664)` (overlap aman kedua tombol: `(398,663)`).
     - Modal **`Tambahkan Waktu Luang`** (`Batal` `[474,533,46,25]`, `Konfirmasi` `[740,533,85,24]`) kini dijaga keras oleh `SP_Refill_Cancel` & `REDLINE_PATTERNS`.
   - **Hasil live Stage 1**: `cups=14`, `3 daun`, **`+4000 Ounce` (`-4 Waktu Luang`, `75 -> 71`)**; skip-reward E2E **`112.11s`** → `SP_InWorld_Anchor`.
4. **Phase 5 (Opsional) — Pengujian State *Unclaimed* & Combat/Bounty**:
   - Awasi cabang aktif `Mail`, `Jelajah Kota`, `Properti Kota` saat reset harian berikutnya *(sudah lulus di run pagi `9/9`)*.
   - Uji `Kedai Kopi` Stage 2–6 jika QTE muncul (debug frame otomatis tersimpan di `scratch/coffee/`).
   - `Ajang Uji` / `Riwayat Bounty` combat 3D hanya disarankan setelah grafik Redfinger diturunkan dari `Beban perangkat: Berlebih`.

---

## 6. Eksplorasi Mandiri Fitur Unik (Di Luar 5 Repo Komunitas PC) & Pembaruan Step 2–3

Seluruh temuan di bawah dipetakan secara **100% read-only** (screenshot bermasker UID di `scratch/step2_*` & `scratch/step3_unique/`, di-gitignore) pada akun utama (`1280×720`, Android `v1.0.0.41`).

### 6.1 Pembaruan Hasil Step 2 (`Baru` Hardening, `Kedai Kopi`, `Bounty`, `Gambit`)
| Fitur | Rute & Koordinat Kunci (`1280×720`) | Temuan Penting Live | Status / Guardrail |
| :--- | :--- | :--- | :--- |
| **Hardening Badge `Baru` (`Menu P1/P2`)** | P1 badge `Baru` di `y=255..272` (baris 1), `y=353..373` (baris 2), `y=165..180` (atas `Pengumuman`). Label teks bersih di `y=295..325` & `y=395..425`. | Menghindari ROI strip badge mencegah salah OCR saat akun menampilkan badge `Baru` / red-dot. | Lulus live (`ffede42`). |
| **`Kedai Kopi` Stage 3 (`--coffee-stage auto`)** | `Aktivitas Hiburan`: label `Kedai Kopi` `[138,558,94,19]`, kartu `(185,400)`. | Stage #3 **`Perpaduan Kopi dan Susu`** (tertinggi terbuka di akun ini; Stage 4–6 masih terkunci). Settlement OCR `biaya=9`, `15` gelas (`0.85–0.95`), tidak ada QTE baru di Stage 3. | Lulus live skip-reward (`617da13`, `142.35s`). |
| **`Riwayat Bounty` (`--task bounty`)** | `Menu P2 -> Riwayat Bounty` (full-grid OCR). Saat kosong: `Pergi ke Papan Kontrak` `[548,379,193,23]` → pin Peta Dunia `Papan Kontrak` (`Felix, Morgue Street, High Peers`) + `Pindah Cepat` `[942,651,103,25]`. | Read-only status checker membedakan papan kosong vs target aktif tanpa menyentuh combat/belanja. | Lulus live (`b912f73`, `23.02s`). |
| **`Pertukaran Barang Unik`** | `Kabar Kota -> Pertukaran Barang Unik` `[932,394,150,18]`. | **Ternyata membuka `Argent Docks / Pertukaran Barang Unik`** (tab `Material`, `Kado`, `Scarlet Gambit`, `Perabot Interaktif`). | **REDLINE** — nol interaksi item/pembelian. |
| **`Scarlet Gambit` (`--task gambit`)** | `Aktivitas Hiburan`: label `[626,558,126,19]`, kartu `(688,400)`. Lobby `01 Red Rose`: `Waktu Luang` `[1005,18,78,40]` (kiri `+`), `Tantangan` `[1014,615,131,36]`, `Sudah menyelesaikan 0/8`. Sub-layar `Pilih Stage` (`Outsiders' Hall`, `Kesulitan I`, 6 ronde, first-clear `30 Crystal` + 3 buku ungu, hadiah `5000 Ounce`, `5/kali` Waktu Luang) memakai **panah kembali `(1184,39)`** (bukan `ui_close_star.png`). | **`Transaksi Rahasia` `[142,637,95,22]`** di Lobby adalah toko — **REDLINE**. Mode `--gambit-mode advisor` read-only + pure-Python poker evaluator (`evaluate_best_hand()`) sudah aktif. | Lulus live (`be49420`, `17.76s`). |

### 6.2 Fitur Unik yang Belum Disentuh 5 Repo PC (`100% Read-Only`)

| Fitur | Rute Navigasi | Koordinat Utama (`1280×720`) | Hasil OCR / Detail Mekanisme | Kelayakan Android |
| :--- | :--- | :--- | :--- | :---: |
| **`Gabungkan Material`** *(Crafting/Synthesis)* | `Menu P2 -> Gabungkan` | Rail kiri 3 kategori (`x≈92`, `y≈118/210/300`); grid 4 kolom item; saldo `Ounce` atas kanan `(1020,35)`; `Home (1124,39)` & `Close X (1184,39)`; slider `Jumlah Penggabungan: 1` (`-`/`+`/max `(1210,560)`); tombol `Gabungkan` `(~890,658)`. | Menampilkan rarity orbital ring (emas/ungu/biru), `Dimiliki: 0`, `Material yang Diperlukan` (contoh `Guardian's Legacy`: `4/3`). **Menghabiskan material & Ounce** bila dieksekusi. | **Tier 2** *(read-only / konfirmasi manual)* |
| **`Eksplorasi Kota`** *(District Rewards!)* | `Menu P2 -> Eksplorasi Kota` (`(398,290)`) | Distrik kiri (3 distrik, tanpa scroll tambahan): `Morgue Street` `(285,165)` (`Riverside`, `Felix`, `Meadow`, `Bridgehead`), `Four Crowns Street` `(285,315)` (`Boutique`, `Sentinel`, `Finance Quarter`, `First Crown`, `UMI Branch Quarter`, `Central Toroid`), `Dayfair Way` `(285,465)` (`South Church Quarter`, `North Church Quarter`). Grid sub-area kanan 2×3: klik `(585/842, 170/333/496)`, badge pojok kanan atas ROI `[660/916, 94/257/420, 50, 46]`. | **Terverifikasi live (`--task explore`)**: ikon kotak hadiah muncul *hanya* bila ada milestone belum diklaim (`Morgue Street`: `Riverside 27.67%`, `Felix 29.88%`; `Four Crowns Street`: `UMI Branch Quarter 29.50%`; sedangkan `Meadow`/`Bridgehead 20.18%` sudah diklaim / belum siap). Deteksi badge memakai `Sobel + TM_CCOEFF_NORMED` (`explore_gift_badge.png`, skor `>= 0.876` vs `<= 0.390`, kebal langit terang!). Layar detail sub-area (**tanpa ikon `Home`**, hanya `Close X (1184,39)`) memiliki 4 lingkaran milestone `20%/40%/60%/80%` (`cx=[204,328,452,576], cy=612`): **READY** (`mean=139.6, p90=229, white=0.395, bright=0.450`), **CLAIMED** (`✓` biru, `p90<=66`), **LOCKED** (`p90<=91, white=0.000`). Hadiah `20%` `Riverside`: `30,000 Ounce + 3` item ungu + `5,000` material (100% gratis). | **Tier 1 (Selesai — `--task explore`)** |
| **`Ganti Mount`** | `Menu P2 -> Ganti Mount` | Daftar kiri: `Zephyr` (aktif), `Aileron` (terbuka), `Nightstride` (terkunci — terkait event gacha `Merengkuh Gemintang`). Top-right `(i)`, `Home`, `Close X`; bottom-right `Mount Saat Ini`. | Kosmetik/transportasi saja; tidak ada hadiah harian. | **Tier 3** *(tidak perlu diotomasi)* |
| **`Sparrow Mail`** *(Lore Mail)* | `Menu P2 -> Sparrow Mail` | **Tanpa ikon `Home`**, hanya `Close X (1184,39)`. Indikator `Mail Belum Dibaca (1)` `[964,25]`. Sidebar berisi surat cerita (`Berita Ledakan Krematorium`, `Surat Jalan`, `Undangan Misterius`, `Surat dari Pemilik Gedung`, `Pengumuman Pengumpulan Paket yang Hilang`, `[Prosedur Serah Terima Asisten Baru]`, `Surat dari Lorin`) + grup `Riwayat Pencapaian`. | Terpisah dari `Mail` hadiah — murni arsip lore tanpa tombol klaim resource. | **Tier 3** *(opsional baca/clear badge)* |
| **`Ensiklopedia Tutorial`** | `Menu P2 -> Ensiklopedia Tutorial` | `Home` + `Close X`; daftar kiri (`Pegasus: Acceleration/Rapid Descent`, `Membuka Distrik`, `Progres Eksplorasi Kota`, `Pembelian Makanan`, `Jongkok`, `Berjalan Menyamping`); tombol `Entri Sebelumnya` `(640,614)`. | Panduan mekanik statis; tidak ada hadiah klaim di layar utama. | **Tier 3** *(manual)* |
| **`Memory Vault`** | `Menu P2 -> Memory Vault` (`(968,290)`) | `Home` + `Close X`; 3 portal arsip: **`Destined Epiphany`** (`Segera Hadir`, `~420,390`), **`Koleksi Pustaka`** (`0/57`, `~910,260`), **`Kabar dari Penjuru Kota`** (`1/9`, `~820,560`). | Arsip cerita/koleksi dengan counter progres. Belum dibuka lebih dalam untuk melihat apakah ada hadiah Crystal per milestone. | **Tier 2** *(layak cek milestone reward)* |
| **`Eksperimen Pikiran`** *(Mind Palace)* | `Menu P1 -> Agenda -> Eksperimen Pikiran` | `Brainstorm` (siklus `14hr 19j`, `0/7`, `0/21` bintang, **`700 Crystal + 560,000 Ounce + 24 buku ungu + 18 item biru`**, `Pergi` `(1140,250)`); `Ongoing Project` (permanen, `4/10`, `12/30` bintang, **`1,600 Crystal + 680,000 Ounce`**, `Pergi` `(1140,458)`). Pin Peta Dunia `S.T.A.T.S.` (`Riverside, Morgue Street, High Peers`, `Pindah Cepat` `(1005,661)`, **tanpa `Home`**). | `Brainstorm` terkunci sampai menyelesaikan **`Ongoing Project: Hipotesis 10`**. Mode tempur multi-wave kompetitif tanpa Vitality. | **Tier 3** *(manual / tracker timer saja)* |
| **`Pola Tempur`** *(Combat Tutorials)* | `Menu P1 -> Agenda -> Pola Tempur` | 2 tab sidebar kiri: **`Pelatihan Dasar`** (`Tutorial Pertempuran`: 5 stage × **`10 Crystal`** = `50 Crystal`: `Tactical Assault`, `Parry dan Cahaya Kuning`, `Dodge dan Cahaya Merah`, `Beralih Karakter dan Kombo`, `Nilai Stun dan Eksekusi`; `Pergi` `x≈1140`, `y≈[198,288,382,475,566]`) & **`Pelatihan Khusus`** (`Tutorial Karakter`, `(160,275)`). | Sekali jalan (one-time) `0 Vitality`, tapi tiap stage butuh eksekusi mekanik spesifik (Parry/Dodge/Kombo). | **Tier 2** *(sekali selesai manual; tracker status ok)* |
| **`Komisi`** *(Quest Log)* | `Menu P1 -> Komisi` | 6 ikon filter rail kiri (`x≈76`), `Home` + `Close X`, tombol `Batalkan Pelacakan` & `Pergi`. Di bawah **`Pengembangan Bisnis`**, muncul quest unlock **`Hilbert's Hotel`** (`213m`), **`Package Locator`** (`211m`), **`Langkah Pertama Menjadi Partner`** (`201m`), **`Misi Bounty`** (`292m`). | **Temuan kunci**: alasan `Hilbert's Hotel` belum muncul di tab `Agenda` akun ini adalah quest pembukanya masih tertunda di `Komisi -> Pengembangan Bisnis`! | **Tier 2** *(tracker status quest / unlock checker)* |
| **`Turnamen Berkuda Kerajaan`** | `Kabar Kota -> Aktivitas Hiburan -> (435,400)` | Pin `Lokasi Aktivitas` (**tanpa `Home`**, hanya `Close X (1184,39)`): **4 lintasan** (`Finance Quarter, Four Crowns Street`, `North Church Quarter, Dayfair Way`, `UMI Branch Quarter, Four Crowns Street`, `Bridgehead, Morgue Street`). Hadiah **`20 Crystal` × 3 (`Juara 1/2/3`) = `60 Crystal`/lintasan** (`240 Crystal` total). `Pindah Cepat` `(1005,661)`. | Balap kuda 3D real-time; kontrol presisi Android sulit. | **Tier 3** *(manual; tracker 4 lintasan ok)* |
| **`Ungkap Personel Berbahaya`** | `Kabar Kota -> Aktivitas Hiburan -> (940,400)` | Pin Peta Dunia (**tanpa `Home`**, hanya `Close X (1184,39)`): target contoh **`Shrieking Harpy`** (`Riverside, Morgue Street, High Peers`). **2 tombol bawah berbeda dari aktivitas lain**: **`Pergi`** `(885,665)` & **`Lacak`** `(1105,665)`. | Enemy elite patrol kota (combat 3D manual). | **Tier 3** *(manual / tracker lokasi)* |

### 6.3 Catatan Quirk Baru dari Step 3
- **2 label baris pada `Menu P2`**: `ppocr_v5` memecah `Eksplorasi Kota` (`Eksplorasi` + `Kota`) dan `Memory Vault` (`Memory` + `Vault`) menjadi dua baris terpisah — regex pencarian tile wajib mencocokkan kata pertama saja (seperti pola `^bounty$` di `bounty.json`).
- **Layar tanpa ikon `Home` tambahan**: `Sparrow Mail`, pin `Eksperimen Pikiran`, pin `Turnamen Berkuda Kerajaan`, dan pin `Ungkap Personel Berbahaya` semuanya hanya memiliki **`Close X (1184, 39)`**.
- **Rekomendasi fitur unik berikutnya (prioritas tinggi)**:
  1. **Selesai (`--task explore`) — Auto-Claim Hadiah `Eksplorasi Kota`** (`Morgue Street`, `Four Crowns Street`, `Dayfair Way` dengan deteksi badge `Sobel + TM_CCOEFF_NORMED` & 3-state milestone `ready`/`claimed`/`locked`).
  2. **Tracker Progres `Komisi -> Pengembangan Bisnis` (`Hilbert's Hotel` unlock gate)** & **Tracker Timer `Brainstorm` (`Eksperimen Pikiran`)**.
  3. **Audit Milestone `Memory Vault` (`Koleksi Pustaka 0/57`, `Kabar dari Penjuru Kota 1/9`)** dan **`Pelatihan Khusus` (`Pola Tempur`)**. *(Selesai dipetakan di §7 Deep Exploration v2!)*

---

## 7. Deep Exploration v2 (100% Read-Only — DevKit `inspect_screen.py` & `burst_capture.py`)

Dipetakan menggunakan Agent DevKit (`MinicapStream` + `ppocr_v5`, seluruh screenshot bermasker UID di `scratch/explore_v2/`, di-gitignore). **Zero-spend 100%**: tab `Pengaturan -> Akun`, `Toko`, `Revelation`, `Argent Docks`, `Power/Logout`, dan tombol `Gabungkan`/`Uraikan` sengaja tidak disentuh.

### 7.1 Overworld HUD & Pintasan Cepat (`1280×720`)
| Elemen HUD | Koordinat (`1280×720`) | Fungsi / Tujuan | Status Keamanan |
| :--- | :---: | :--- | :---: |
| **`<` Chevron (Expand)** | `(765, 44)` | Membuka 3 ikon pintasan tambahan di bar atas: **`Rencana Bertahap`** (`~625,44`), **`Truthfinder's Warrant`** (`~700,44`), **`Peristiwa Kota`** (`~770,44`). | **Aman** |
| **Agenda** (kompas) | `(845, 44)` | Pintasan langsung ke `Agenda` (red-dot bila ada klaim). | **Aman** |
| **`Revelation`** (bintang kuning) | `(920, 44)` | **Sama persis dengan ikon `Revelation` di Menu P1!** | **REDLINE** |
| **`Rekan`** (2 berlian) | `(995, 44)` | Pintasan langsung ke layar `Rekan` (tim/squad). | **Aman** |
| **`Tas`** (tas/amplop) | `(1065, 44)` | Pintasan langsung ke `Tas` (inventory). | **Aman** |
| **`Karakter`** (siluet topi) | `(1125, 44)` | Pintasan langsung ke `Identitas Karakter`. | **Aman** |
| **`Menu`** (bintang lingkaran) | `(1190, 44)` | Main Menu P1 (verifikasi anchor paling stabil vs HUD dinamis). | **Aman** |
| **Buku (kanan atas minimap)** | `(272, 42)` | Pintasan `Ensiklopedia Tutorial`. | **Read-Only** |
| **Daftar Komisi (kiri minimap)** | `(91, 145)` | Pintasan `Komisi -> Semua Komisi`. | **Read-Only** |
| **Emblem jam (kanan bawah minimap)** & **`Buka pengaturan waktu`** | `(273, 166)` / `(195, 275)` | Membuka layar **`Waktu`** (roda pengaturan jam in-game `Larut Malam` / `Subuh`, tombol `Konfirmasi`, `Home` + `Close X`). | **Read-Only** |

### 7.2 Main Menu P1/P2, Modal, & Sistem (Cakupan Baru)
| Layar / Sub-Menu | Rute & Koordinat (`1280×720`) | Struktur & Temuan OCR Bahasa Indonesia | Exit / Quirk UI | Keamanan |
| :--- | :--- | :--- | :--- | :---: |
| **Cek Menu Halaman 3** | `P2 -> (1241, 342)` | **Tidak ada Halaman 3** — Menu utama hanya punya **2 halaman (P1 & P2)**. | Arrow kiri `(39, 342)` | **Aman** |
| **`Level Krisis (i)`** | `P1 -> (838, 102)` | Modal **`Reputasi dan Level Krisis`**: sumber Reputasi (`Jelajah Kota`, `Ajang Uji` / `Stabiliser`, `Kasus Besar`, teka-teki/peti). | Modal tengah (tutup area kosong `(640,620)`) | **Read-Only** |
| **`Kartu Nama S.T.A.T.S.` (Profil)** | `P1 -> Avatar (225, 118)` | Membuka `Aliansi Detektif -> Kartu Nama S.T.A.T.S.` (3 tab kiri: Kartu Nama, Daftar Teman, Pengajuan). | `Home` + `Close X` | **Read-Only** |
| **`Pengumuman`** | `P1 -> (1078, 189)` | 2 tab: `Pengumuman Event` & `Pengumuman Game` (catatan banner/maintenance, badge `Baru`). | **Tanpa `Home`!** Modal tengah: **`Close X` di `(1015, 178)`** *(bukan `(1184, 39)`!)* | **Read-Only** |
| **`Tas` (Inventory)** | `P1 -> (305, 392)` | Default tab **`Motive`** (`Jumlah Motive 91/2000`, filter `Kualitas`, **`Amplifikasi`** kanan bawah, **`Uraikan`** bawah tengah). Rail kiri berada di **`x≈98`** *(bukan `x=68`!)*. | `Home` + `Close X`; **`Uraikan` = salvage!** | **Read-Only (`Uraikan` REDLINE)** |
| **`Karakter` (`Identitas Karakter`)** | `P1 -> (398, 290)` | Loading 3D `~5s`. Menampilkan `Lihat Method`, `Potential Break`, `Partner`, 5 tombol kiri & avatar kanan. | `Home` dimmed/kontras rendah saat animasi | **Read-Only** |
| **`Rekan` (Squad)** | `P1 -> (488, 290)` | 5 preset (`01..05`), `Atur Reaktor`, `Formasi Cepat`, `Digunakan`. | **Tanpa `Home`!** Hanya `Close X (1184, 39)` | **Read-Only** |
| **`Partner` (Affinity Hub)** | `P1 -> (785, 392)` | **Loading berat `~7s`!** Header `Profil`: **`Level Keakraban`** (contoh `5`, `242/1500`), **`Kado`** `(705, 110)`, **`Pertemuan`**, **`Memoir`** (`Baru`), **`Keliling Silvernia`** (`Baru`), `Panggil Karakter`, `Undang Berkunjung`. **Banyak red-dot** di daftar avatar kanan (`x≈1210`) & 3 tab kiri! | `Home` + `Close X` | **Read-Only (Kandidat Tinggi!)** |
| **`Talent`** | `P1 -> (878, 392)` | Roda 6 talent: `Equestrian Skill` (`12`, red-dot), `Lockpicking`, `Stealth`, `Tactical Assault`, `Insight`, `Revealer Light`; bawah: `Amati`, `Silver-Kinesis`. | `Home` + `Close X` | **Read-Only** |
| **`Rencana Bertahap`** | `P1 -> (488, 378)` | **`Fase 1` (`5/7`)**, tombol panah `< / >` antar-fase. Hadiah selesai fase: **`1,600 EXP + 100 Crystal + 20,000 Ounce + 1` item**. Terdapat kartu tugas berhadiah `Motive`/karakter ungu. | `Home` + `Close X` | **Read-Only (Klaim Aman bila selesai)** |
| **`Memory Vault` sub-portal** | `P2 -> (968, 290)` | **`Koleksi Pustaka` (`0/57`)** & **`Kabar dari Penjuru Kota` (`1/9`: `Morgue Street 1/4`, `Four Crowns Street 0/5`)** — murni arsip lore, **tidak ada tombol klaim Crystal** di layar saat ini. | **Panah kembali `< (1184, 39)`** *(bukan `ui_close_star.png`!)* + `Home` | **Read-Only** |
| **`Gabungkan` (3 tab lengkap)** | `P2 -> (125, 290)` | Tab 1 (`y=118`): **`Gabungkan Material`**; Tab 2 (`y=210`): **`Konversi Material`** (`Rectified High-Temp Concentrate`, `12/1`); Tab 3 (`y=300`): **`Gabungkan Konsumsi`** (`Package Locator` — `Belum terbuka.`). | `Home` + `Close X`; **konsumsi material/Ounce** | **Read-Only / Manual** |
| **`Ganti Mount (i)`** | `P2 -> (488, 290) -> (1055, 39)` | Info kosmetik saja: pergantian tampilan Mount tidak memengaruhi stat & `Equestrian Skill`. | Modal tengah | **Read-Only** |
| **`Komisi` (6 tab rail kiri)** | `P1 -> (398, 392)` | Rail kiri `x=76`: `Semua Komisi` (`y=105`), **`Ujian Lanjutan`** (`y=195`), **`Kasus Besar`** (`y=275`), **`Investigasi Khusus`** (`y=355`), tab `y=435`/`y=515` kosong. Unlock quest `Hilbert's Hotel` ada di `Pengembangan Bisnis` (`Semua Komisi`). | `Home` + `Close X` | **Read-Only** |
| **`Pola Tempur -> Pelatihan Khusus`** | `Agenda -> Pola Tempur -> (160, 275)` | **5 tutorial karakter × `10 Crystal` = `50 Crystal`** (`Detektif (MC)`, `Firtho | Dokter`, `Alf | Pelayan`, `Grimm | Jurnalis`, `Lorin | Kepala Inspektur`) — total **`100 Crystal`** sekali jalan bersama `Pelatihan Dasar`! | `Home` + `Close X` | **Read-Only (Manual play)** |
| **`Peta Dunia -> Tampilkan Lainnya`** | `P1 -> (1152, 290) -> (1208, 661)` | Drawer kanan: toggle **`Tampilkan Strandean Flowway`**. | **Quirk penting**: `Home` di belakang drawer terdeteksi NCC `0.94` tapi **nonaktif**! Wajib tutup drawer via **panah kembali `< (1184, 39)`** dulu. | **Read-Only** |
| **`Pengaturan` (`6/7` tab; `Akun` di-skip)** | `P1 -> (1139, 189)` | `Grafik` (`Beban perangkat: Berlebih`, `Kustom`), `Suara`, `Kontrol` (sensitivitas sentuh & koreksi kamera), `Bahasa` (`Bahasa Indonesia` / suara `Inggris`), **`Pertempuran`** (`Mode Klasik`, `Bantuan Parry` & `Bantuan Serangan` terkunci `Nonaktif`), **`Lainnya`** (`Kunci Minimap: Kunci Sudut Pandang Pemain`, privasi/obrolan). | `Home` + `Close X` | **Read-Only (`Akun` di-skip demi privasi)** |

### 7.3 Quirk UI Baru (Tambahan untuk `AGENTS.md` / `common.json`)
- **Ikon Panah Kembali `<` `(1184, 39)` (bukan `ui_close_star.png`!)** dipakai di: `Koleksi Pustaka`, `Kabar dari Penjuru Kota`, drawer `Tampilkan Lainnya` (`Peta Dunia`), dan `Pilih Stage` (`Scarlet Gambit`).
- **Modal `Pengumuman`** memakai `Close X` di tengah kanan **`(1015, 178)`** (bukan `(1184, 39)`), dan **`Rekan`** tidak punya ikon `Home`.
- **Rail kiri `Tas`** berada di **`x≈98`** (bukan `x=68`).
- **Drawer `Tampilkan Lainnya` (`Peta Dunia`)** tetap membiarkan `ui_home_icon.png` lolos template match (`0.94`) meski tertutup scrim gelap — selalu cek teks `Tampilkan Lainnya` sebelum klik `Home`.

---

## 8. Top 5 Kandidat Fitur Automasi Berikutnya

Diurutkan berdasarkan: **(a)** nilai guna harian/mingguan, **(b)** keunggulan unik Android / belum ada di repo PC lain, dan **(c)** keamanan & keandalan CV/OCR:

1. **Hardening Universal Recovery v2 (`Pengumuman` `(1015, 178)` + Drawer `Tampilkan Lainnya` + Panah Kembali `<` `(1184, 39)`)**
   - *(a)* Tinggi — mencegah nyangkut di seluruh task `--task all` saat modal event/filter terbuka.
   - *(b)* Spesifik Android `1280×720` (4 layar baru teridentifikasi tanpa `ui_close_star.png` / dengan `Home` ter-scrim).
   - *(c)* **Sangat tinggi** — 100% zero-spend, murni navigasi `common.json`.
2. **Audit & Claim `Partner` (`Level Keakraban`, `Memoir`, `Keliling Silvernia`) — Zero-Spend Checker + Klaim Aman**
   - *(a)* Tinggi — red-dot aktif terlihat di hampir seluruh avatar karakter (sumber hadiah afinitas & cerita harian/berkala).
   - *(b)* **Belum disentuh 5 repo PC referensi**.
   - *(c)* Tinggi — layar 2D murni setelah loading `~7.5s` (dengan guard larangan klik `Kado` otomatis agar tidak menghabiskan item).
3. **Tracker Progres `Rencana Bertahap` (`Fase 1..N`), `Komisi -> Pengembangan Bisnis` (`Hilbert's Hotel` unlock), & Timer `Eksperimen Pikiran` (`Brainstorm`)**
   - *(a)* Tinggi — memberi laporan harian `5/7`, `100 Crystal` reward fase, sisa waktu siklus `Brainstorm` (`700 Crystal`), dan status unlock `Hilbert's Hotel` tanpa perlu membuka manual.
   - *(b)* Ringan, 100% orisinal Android CLI JSON report (`scratch/reports/`).
   - *(c)* **Sangat tinggi** — read-only murni, tanpa risiko salah klik item.
4. **Overworld `O(1)` HUD Fast-Navigation + Guard `Mode Klasik` / `Kunci Minimap`**
   - *(a)* Menengah–Tinggi — mempercepat eksekusi `--task all` (bisa langsung lompat ke `Agenda` / `Peristiwa Kota` / `Pass` via bar atas saat collapsed/expanded) dan memberi peringatan di `--task farm` bila `Mode Klasik` / `Kunci Minimap` belum ideal.
   - *(b)* Khusus tata letak Android (tetap memakai hard-block `Revelation` `(920, 44)`!).
   - *(c)* Tinggi — read-only check + template anchor ketat agar mustahil menyentuh `(920, 44)`.
5. **Audit `Talent` (`Equestrian Skill` red-dot) & `Pola Tempur` (`100 Crystal` Checklist) + Opt-In Auto `Konversi Material` Preview**
   - *(a)* Menengah — membantu pemain melihat `10` stage `Pola Tempur` (`Pelatihan Dasar` + `Pelatihan Khusus`) yang masih menyisakan `10 Crystal` dan mengingatkan saat poin `Equestrian Skill` menumpuk.
   - *(b)* Unik dibanding 5 repo PC (fokus panduan progres akun Android non-root).
   - *(c)* Tinggi untuk mode read-only checklist *(eksekusi crafting/upgrade tetap manual)*.
