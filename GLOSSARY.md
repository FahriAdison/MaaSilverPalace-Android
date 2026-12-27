# GLOSSARY.md — Kamus Istilah UI Silver Palace (ID ↔ EN ↔ CN)

Referensi lintas-bahasa untuk memetakan nama menu, stage, mata uang, dan aktivitas dari repositori PC open-source (`ArsvineZhu/MaaSilverPalace`, `yiboTvT/ok-spa`, `Xicheng-Z/ok-sp`, `1606835963aa/SilverCityGambler`) ke teks **UI Bahasa Indonesia Android (`v1.0.0.41`)**.

> **Catatan sumber**: Kolom CN bertanda `*(PC)*` dikutip langsung dari referensi repo PC di `DESIGN.md` / `EXPLORATION_ATLAS.md` / `UPGRADE_BENCHMARK.md`; istilah tanpa tanda merupakan padanan literal/konseptual untuk membantu pencarian cepat dan bukan klaim label resmi server CN.

---

## 1. Mata Uang, Stamina & Indikator Sistem

| Bahasa Indonesia (Android) | English (EN) | Mandarin (CN) | Catatan Teknis / Safety |
| :--- | :--- | :--- | :--- |
| `Vitality` | Vitality / Energy | `精力` *(PC)* | Cap `240`; ikon `+` adalah refill trap (**REDLINE**). |
| `Waktu Luang` | Free Time | `空闲行程` *(PC)* | Cap `300`; dipakai `Kedai Kopi` & `Scarlet Gambit` (ikon `+` **REDLINE**). |
| `Ounce` | Ounce (Silver currency) | `盎司` / silver | Gratis dari `Telusuri` (`+20,000`/edisi) & `Properti Kota`. |
| `Crystal` | Crystal (Premium currency) | `结晶` / gem | Hadiah dari `Pencapaian`, `Pola Tempur`, `Eksperimen Pikiran`, `Turnamen Berkuda`. |
| `Reputasi` | Reputation | `声望` | Level akun di header Main Menu. |
| `Level Krisis` | Crisis Level | `危机等级` | Penentu tier stage & pembuka fitur. |
| `Pindah Cepat` | Fast Travel | `快速移动` | Tombol teleport di pin `Peta Dunia`. |
| `Ambil Semua` / `Klaim` | Claim All / Claim | `一键领取` / `领取` | Wajib verifikasi tombol aktif & ROI aman. |
| `Belum Diklaim` | Unclaimed | `待领取` | Ditemukan pada tab `Peristiwa Kota` multi-akun. |
| `Pergi` | Go | `前往` | Navigasi/masuk stage — JANGAN diklik oleh modul claim-only. |
| `Lacak` | Track | `追踪` | Muncul berdampingan dengan `Pergi` di pin `Ungkap Personel Berbahaya`. |
| `Diperoleh` | Obtained | `获得` | Pop-up hadiah (abaikan teks statis `Item Diperoleh` di `Operasional Selesai`). |
| `Baru` | New (badge) | `新` *(PC)* | Badge di sudut/strip atas kartu menu; sering menutupi ROI. |
| `Kode Error: 66` | Disconnect / Error 66 | 断线重连 | Dipulihkan oleh `SP_Reconnect_Confirm`. |

---

## 2. Main Menu Page 1 & Page 2

| Bahasa Indonesia (Android) | English (EN) | Mandarin (CN) | Lokasi / Catatan Android |
| :--- | :--- | :--- | :--- |
| `Peristiwa Kota` | City Events | `城市事件` / 活动 | P1 `(132,300)` — pakai whitelist tab aman saja. |
| `Agenda` | Agenda / Daily Hub | `日程` | P1 `(305,290)` — berisi 4 tab atas. |
| `Kabar Kota` | City Trends | `城市风闻` / 城镇情报 | P1 `(132,392)` — menampilkan `Waktu Luang: X/300`. |
| `Truthfinder's Warrant` | Detective Pass / Battle Pass | `侦探通行证` | P1 `(1060,290)` — `Riwayat` & `Jurnal`; hindari `Pembelian Level`. |
| `Properti Kota` / `Properti` | City Estate | `城市房产` / 产业 | P1 `(968,392)` — klaim Ounce hanya jika `> 0`. |
| `Komisi` | Commissions / Quest Log | `委托` / 任务 | P1 `(398,392)` — tab rail kiri: `Semua Komisi`, `Ujian Lanjutan`, `Kasus Besar`, `Investigasi Khusus`; `Pengembangan Bisnis` menyimpan unlock `Hilbert's Hotel`. |
| `Pengembangan Bisnis` | Business Development | `业务拓展` | Sub-grup `Komisi` (berisi quest pembuka `Hilbert's Hotel`). |
| `Rencana Bertahap` | Stage Plan | `阶段计划` | P1 `(488,378)` — target progres `Fase 1`, dll. |
| `Papan Investigasi` | Investigation Board | `调查板` | P1 `(1152,392)` — **Story Case Board**, bukan Bounty! |
| `Peta` | World Map | `地图` | P1 `(1152,290)` — punya `Home` + `Close X` (pin tidak punya `Home`). |
| `Karakter` / `Rekan` / `Partner` / `Talent` | Character / Companion / Partner / Talent | `角色` / `伙伴` / `天赋` | P1 — read-only. |
| `Tas` | Inventory / Bag | `背包` | P1 `(305,392)` — rail kiri di `x≈98`; default tab `Motive` (`91/2000`). |
| `Uraikan` | Salvage / Dismantle | `分解` | Tombol bawah tengah `Tas` — **REDLINE** (hapus/lebur Motive). |
| `Amplifikasi` | Amplify / Refine | `精炼` / 强化 | Tombol kanan bawah `Tas` (konsumsi duplikat Motive). |
| `Rekan` | Squad / Team | `编队` | P1 `(488,290)` — preset `01..05`, `Atur Reaktor`, `Formasi Cepat`; **tanpa ikon `Home`**. |
| `Partner` / `Level Keakraban` | Partner / Affinity Level | `伙伴` / 好感度 | P1 `(785,392)` — loading `~7s`; berisi `Kado`, `Pertemuan`, `Memoir`, `Keliling Silvernia`, `Panggil Karakter`, `Undang Berkunjung`. |
| `Talent` | Talent / Skills | `天赋` | P1 `(878,392)` — `Equestrian Skill`, `Lockpicking`, `Stealth`, `Tactical Assault`, `Insight`, `Revealer Light`, `Amati`, `Silver-Kinesis`. |
| `Waktu` | Time Settings (Clock) | `时间` | Widget jam Overworld (`Larut Malam`, `Subuh`, `Konfirmasi`). |
| `Pengumuman` | Announcements | `公告` | Toolbar P1 `(1078,189)` — `Pengumuman Event`/`Game`; modal tengah `Close X (1015,178)`. |
| `Kartu Nama S.T.A.T.S.` | Profile Namecard | `名片` | Avatar P1 `(225,118)` -> masuk ke `Aliansi Detektif`. |
| `Pengaturan` | Settings | `设置` | P1 `(1139,189)` — 7 tab (`Grafik`, `Suara`, `Kontrol`, `Bahasa`, `Akun`, `Pertempuran`: `Mode Klasik` / `Bantuan Parry` / `Bantuan Serangan`, `Lainnya`: `Kunci Minimap`). |
| `Mail` | Mail (Rewards) | `邮件` | Toolbar P1 `(1018,189)` — hindari `Bersihkan Mail` / `Hapus`. |
| `Gabungkan` / `Gabungkan Material` | Synthesis / Crafting | `合成` *(PC)* | P2 `(125,290)` — 3 tab: `Gabungkan Material`, `Konversi Material`, `Gabungkan Konsumsi` (`Package Locator`). |
| `Riwayat Bounty` | Bounty Log | `悬赏缉录` *(PC)* | P2 `(211,290)` — `0 Vitality`; tombol `Pergi ke Papan Kontrak`. |
| `Aliansi Detektif` | Detective Alliance (Friends) | `侦探联盟` *(PC)* | P2 `(305,290)` — read-only, jangan ubah teman/guild. |
| `Eksplorasi Kota` | City Exploration | `城区探索` *(PC)* | P2 `(398,290)` — label 2 baris di OCR; auto-claim hadiah milestone gratis `20/40/60/80%` (`--task explore`). |
| `Ringkasan Progres` / `Progres Eksplorasi` | Progress Summary / Exploration Progress | 进度概览 / 探索进度 | Layar detail sub-area `Eksplorasi Kota` (**tanpa ikon `Home`**, keluar via `Close X (1184,39)`). |
| `Morgue Street` / `Four Crowns Street` / `Dayfair Way` | Morgue St. / Four Crowns St. / Dayfair Way | — | 3 distrik di `Eksplorasi Kota` (`Riverside`, `Felix`, `Meadow`, `Bridgehead`, `Boutique`, `Sentinel`, `Finance Quarter`, `First Crown`, `UMI Branch Quarter`, `Central Toroid`, `South/North Church Quarter`). |
| `Ganti Mount` | Switch Mount | `坐骑` | P2 `(488,290)` — `Zephyr`, `Aileron`, `Nightstride`. |
| `Sparrow Mail` | Sparrow Mail (Lore) | `雀鸟邮件` *(PC)* | P2 `(785,290)` — surat cerita; **tanpa ikon `Home`**. |
| `Ensiklopedia Tutorial` | Tutorial Encyclopedia | `教程百科` *(PC)* | P2 `(878,290)` — panduan mekanik statis. |
| `Memory Vault` | Memory Vault | `记忆库` | P2 `(968,290)` — label 2 baris OCR; `Koleksi Pustaka` (`0/57`) & `Kabar dari Penjuru Kota` (`1/9`) memakai **panah kembali `< (1184,39)`**, tanpa tombol klaim Crystal. |
| `Pencapaian` | Achievements | `成就` *(PC)* | P2 `(1060,290)` — tombol `Ambil Semua` `[1060,652]`. |
| `Berita` | News / Follow Rewards | `新闻` / 资讯 | P2 `(1152,290)` — hadiah sosmed sekali jalan. |
| `Telusuri` | Daily Newspaper | `发报` *(PC)* | P2 `(125,392)` — gratis `+20,000 Ounce`/edisi; **tanpa ikon `Home`**. |

---

## 3. `Agenda`, `Ajang Uji`, & `Eksperimen Pikiran`

| Bahasa Indonesia (Android) | English (EN) | Mandarin (CN) | Catatan Teknis |
| :--- | :--- | :--- | :--- |
| `Jelajah Kota` | City Roam (Daily Quests) | `城市漫游` / 每日 | Milestone `20/40/60/80/100` (lingkaran putih-biru/emas). |
| `Ajang Uji` | Trials (Farming) | `试炼` | Tanpa fitur *Sweep*; wajib jalan ke hourglass + battle. |
| `Target Pengembangan` | Growth Target | `培养目标` *(PC)* | Sidebar `Ajang Uji`, dinamis mengikuti karakter target. |
| `Persiapan Harian` | Daily Prep | `日常准备` | 3 stage (`30` Vitality): `Combat Training` (Insight/EXP), `Motive Analysis` (Motive), `Funds Gathering` (Ounce). |
| `Eksplorasi Potential` | Potential Exploration | `潜能探索` | 7 stage elemental (`Ignis`, `Glaciei`, `Fulminis`, `Gravitatis`, `Radiationis`, `Albi`, `Ferruginis`). |
| `Persiapan Implement` | Implement Prep | `器具准备` / 武器 | 7 stage (`+ Fleeting Lamplight` di `v1.0.0.41`). |
| `Penguasaan Method` | Method Mastery | `方法精通` / 圣遗物 | 6 stage (`Hero's Path`, `Guardian's Resilience`, dll.). |
| `Tinjau Kasus` | Case Review (Weekly Boss) | `案件回顾` / 周本 | Biaya `60` Vitality (`The Eternal and the Ephemeral`). |
| `Eksperimen Pikiran` | Mind Experiment / Mind Palace | `思维实验` | `Brainstorm` (terkunci `Hipotesis 10`) & `Ongoing Project` (`0 Vitality`). |
| `Pola Tempur` | Combat Patterns / Tutorial | `战斗模式` / 演练 | `Pelatihan Dasar` (5× `10 Crystal`) & `Pelatihan Khusus` (5× `10 Crystal` karakter: `Detektif`, `Firtho`, `Alf`, `Grimm`, `Lorin`). |
| `Hilbert's Hotel` | Hilbert's Hotel | `希尔伯特旅馆` | Belum muncul di `Agenda`; quest pembukanya ada di `Komisi -> Pengembangan Bisnis`. |

---

## 4. `Aktivitas Hiburan` (Mini-Game) & `Peristiwa Kota`

| Bahasa Indonesia (Android) | English (EN) | Mandarin (CN) | Catatan / Guardrail |
| :--- | :--- | :--- | :--- |
| `Aktivitas Hiburan` | Universal Affairs | `娱乐活动` | Sub-menu `Kabar Kota` berisi 4 kartu vertikal. |
| `Kedai Kopi` | Coffeehouse | `咖啡工坊` / 咖啡店 | 2D zero-OCR solver (`--task coffee`), `--coffee-stage auto`, `Operasional Biasa` / `Operasional Selesai`. |
| `Turnamen Berkuda Kerajaan` | Royal Horse Race | `皇家赛马` | 4 lintasan × `60 Crystal` (`Juara 1/2/3`), **tanpa `Home`**. |
| `Scarlet Gambit` | Red Vine Duel / Scarlet Gambit | `猩红赌局` / 红藤对决 | Opt-in read-only advisor (`--task gambit`); `Pilih Stage` pakai panah kembali `(1184,39)`. |
| `Ungkap Personel Berbahaya` | Expose Dangerous Personnel | `揭露危险人员` | Elite patrol (contoh `Shrieking Harpy`); tombol `Pergi` & `Lacak`, **tanpa `Home`**. |
| `Deduksi 14 Hari` | 14-Day Deduction | `14日签到` | Tab `Peristiwa Kota` — **WHITELIST**. |
| `Login Pembukaan` | Launch Login | `开服签到` | Tab `Peristiwa Kota` — **WHITELIST**. |
| `Jejak Pertumbuhan` | Growth Trail | `成长足迹` | Tab `Peristiwa Kota` — **WHITELIST**. |

---

## 5. Istilah Redline Permanen (Wajib Diblokir)

| Bahasa Indonesia (Android) | English (EN) | Mandarin (CN) | Alasan Blokir |
| :--- | :--- | :--- | :--- |
| `Revelation` | Gacha / Summon | `启示` / 抽卡 | Banner pull mata uang premium. |
| `Toko` | Shop | `商店` | Transaksi berbayar / resource. |
| `Argent Docks` / `Pertukaran Barang Unik` | Argent Docks / Insider Trade | `白银码头` / 奇物交换 | Menu belanja di `Kabar Kota` membuka toko `Argent Docks`. |
| `Merengkuh Gemintang` / `Telur Kejutan` | Starlight Draw / Surprise Egg | 抽奖 / 扭蛋 | Undian berbayar di `Peristiwa Kota`. |
| `Debut Rekan` | Companion Debut | 新角色UP | Tautan langsung ke banner `Revelation`. |
| `Transaksi Rahasia` | Secret Deal | 秘密交易 | Toko internal di Lobby `Scarlet Gambit`. |
| `Pembelian Level` / `Buka Beacon of Truth` | Purchase Level / Unlock Pass | `购买等级` / 解锁通行证 | Pembelian berbayar Battle Pass. |
| `Beli Jon's Pizza` | Buy Jon's Pizza | 购买披萨 | Pembelian/investasi di `Properti Kota`. |
| `Tambahkan Waktu Luang` | Refill Free Time | `补充空闲行程` | Modal refill trap (`Batal` wajib ditekan). |
| `Tampilkan Lainnya` / `Strandean Flowway` | Map Filter / Underground Layer | `显示更多` | Drawer filter `Peta Dunia` `(1208,661)` — tutup via `< (1184,39)` (ikon `Home` ter-scrim nonaktif). |
| `Bersihkan Mail` / `Hapus` | Clear Mail / Delete | `清空邮件` / `删除` | Aksi destruktif permanen. |
