# Status, angka, macet, langkah berikutnya, keputusan terbuka (detail)

> Sumber: `docs/handover/04_2026-11-06_revisi/HANDOVER 061126 REVISI.pdf (log s/d U-AF-266, 7 Nov 2026 00.0x WIB)`  
> Dibuat: 7 Nov 2026 oleh Gemini Argon (mode hemat), ditinjau Claude dengan cek silang angka kunci.  
> Ini ringkasan. Bila ada beda dengan dokumen sumber, **dokumen sumber yang benar**.

**(1) Apa yang sudah jalan/live sekarang (§1A, §1, U-AF-249 s/d U-AF-266)**
*   **Akun & Perangkat:** 1 dari 3 akun persona Threads sudah live, yaitu **Sekar (`@alurfilm`)** sejak 1 Nov (§1). Chrome kerja utama kini berjalan di **MINI PC Lenovo** (Windows, sleep/hibernate=Never, Windows Update di-pause s/d 11 Des 2026) yang sudah login Threads `@alurfilm`, IG, TikTok, dan FB; Mac dipakai sebagai cadangan & VM ukur tanpa login (§1A, U-AF-252, U-AF-256).
*   **Radar Pasar (VPS):** Cron jalan otomatis 11×/hari (`scan.js` TOP+RECENT + `olah.py`), terhubung ke n8n W12 (`KaLgFHe9tZx2Uhob`). VPS kini khusus radar tanpa login (§1A, U-AF-111, U-AF-243).
*   **Workflow Otomatis n8n:**
    *   `SEKAR posting terjadwal` (`mesin/posting_terjadwal.py`): cek antrean tiap 5 menit. Fitur UTAS 2 otomatis sudah **dimatikan** (§1A, U-AF-250).
    *   `SEKAR balas komentar otomatis` (`mesin/balas_otomatis.py`): jalan tiap 20 menit (05.00–23.00 WIB), saringan anti-dobel via API, aturan anti-pola (6 balasan terakhir masuk prompt), mirroring nada, batas maksimal 30 balasan Sekar/post (§1A, U-AF-226, U-AF-230, U-AF-231, U-AF-245).
    *   `SEKAR pantau awal` (`pantau_awal.py`): tiap 10 menit (§1A).
    *   `KREANA W8 Monitor Threads` (`Pi6H6UDLLkupBoyT`): tiap 30 menit (§1, §22).
    *   `PENAMPUNG sosmed` (`ZMNUpknFzcpTGjRS`): webhook penampung panen lintas platform (U-AF-122).
*   **Mesin Penulis & Gerbang QC:** `mesin/tulis_ramping.py` (suara anonim tanpa terkunci biodata, memakai Peta 24 Tema & Kekuatan Tren). Tanggal 7–9 Nov memakai gabungan 3 penulis: **Argon (`argon_f`) 24 draf + Opus API 8 draf + Claude-sesi 8 draf** (U-AF-172, U-AF-259, U-AF-261). Juri tetap Opus API (`mesin/gerbang.py`, `mesin/tema.py`) dengan syarat lolos: segar, indera per janji emosi (hasil kalibrasi AUC 0,72), paham ≥8, balas ≥6, impossible ≥6 (untuk haru/kepo/menang/tawa), dan lolos dosis 8 dimensi vs juara tema (§1A, U-AF-250, U-AF-259).
*   **Riset, Ukur, & Penjaga Otomatis:** Ukur ulang pasar via VM Mac (`ukur_mac.py`, ≤150 post/hari), Panel Akun Mirip Sekar (`panel.py`, 99 akun / 942 post), Batch Opus pelabel RT (`label_rt.py` → `latih_juri.py` & `latih_juri_relatif.py`), penjaga kesehatan & kelayakan input (`cek_kesehatan.py` & `penjaga_input.py` 37 cek di awal/akhir siklus), Papan Skor malam (`papan_skor.py`), serta generator `PANDUAN_GEMINI_KREANA.md` tiap malam (§1A, U-AF-251, U-AF-259, U-AF-262, U-AF-263, U-AF-265).
*   **Jadwal Siklus Claude:** Tugas terjadwal otomatis 4×/hari (PAGI dimajukan ke ±05.45, SIANG, SORE, MALAM) sudah terpasang s/d 13 Nov + Evaluasi Mingguan Minggu 8 Nov 20.37 WIB (§1A, U-AF-255, U-AF-259).

**(2) Angka performa terakhir yang tercatat (§1A, U-AF-255, U-AF-259, U-AF-265, U-AF-266)**
*   **Pengikut `@alurfilm`:** **1.914** pengikut (patokan awal 1 Nov: 1.924; sempat 1.905) (§1A, U-AF-066, U-AF-238).
*   **Post Breakout (1×):** Post **R1** (3 Nov, dr. Gia / *"pas aku telat 2 minggu… anak nyoret tembok"*) mencapai **311K views / 11,9K♥ / 220 balasan** (§1A). (Insight saat 44,7K views mencatat 334 kunjungan profil namun 0 follow — U-AF-208).
*   **Post Lainnya (Rata-rata 200–1.000 views):**
    *   **P5** (1 Nov, seragam PAUD): 2.306 views / 5♥ / 54 balasan — diarsipkan (U-AF-182, U-AF-227).
    *   **A2** (4 Nov, beha): 512 views / 1♥ / 10 balasan — dibiarkan (§1A).
    *   **C** (4 Nov, Shinchan): 432 views / 1♥ / 0 balasan — diarsipkan (§1A, U-AF-237).
    *   **E** (5 Nov, ibu suka bagian leher): 1.029 views / 4♥ / 25 balasan — dibiarkan (§1A).
    *   **C** (5 Nov, istri PNS/samosa): 227 views / 1♥ / 0 balasan orang (+67 mnt) — diarsipkan (§1A, U-AF-248).
    *   **A** (6 Nov, sampo jaman SMA disetok ibu): 290 views / 0 balasan — gagal & diarsipkan +2 jam (U-AF-255, U-AF-259).
*   **Nimbrung Terbaik:** Komentar di post MotoGP Veda (1 Nov) mencapai **5.276 views / 13♥**, dan di post Prilly **2.289 views / 3♥** (U-AF-127).
*   **Biaya AI & Kesehatan Sistem:** ±US$11/hari dengan Batch + prompt caching (per 5 Nov, §1A); kredensial pindah balik ke `Anthropic Wane` karena `Anthropic Wane 2` menyentuh $94,53/$100 (U-AF-249). Sisir input terakhir (7 Nov 00.0x): **33/37 cek lolos**, tersisa 4 alarm bertenggat (U-AF-266).

**(3) Apa yang sedang macet/ditunda dan sebabnya**
*   **Monetisasi / Link Afiliasi Shopee (Ditunda):** Ditunda atas keputusan Wane sampai Sekar terbukti **breakout konsisten** (≥3 dari 7 post/minggu mencapai ≥500♥ + ≥50 balasan orang lain selama 2 minggu berturut-turut) (§1A, §28, U-AF-065, U-AF-253).
*   **Pencairan Komisi Shopee (Tertahan):** Banner merah informasi pembayaran & pajak di dashboard Shopee Affiliate belum diisi oleh Wane (§1, §22, U-AF-033, U-AF-096).
*   **Shopee Affiliate Open API (Ditolak Permanen):** Ditolak resmi oleh Shopee karena belum tersedia untuk KOL/pengguna biasa; diganti permanen ke Jalur B (Custom Link manual + 5 Sub ID/tag + ekspor laporan) (§1, U-AF-098 s/d U-AF-110).
*   **App Review Meta / Izin API Threads Lanjutan (Menunggu Peninjauan):** Terkirim 1 Nov (`submission 28947672104852693`, proses Meta ≤20 hari). Akibatnya fitur `keyword_search` publik dan balas post orang (nimbrung) belum bisa lewat API, harus via Chrome Mini PC/Mac (§19, §24, §27, U-AF-062).
*   **Login Meta dari VPS (Diblokir):** Diblokir HTTP 429 / pembatasan IP datacenter oleh Meta. Diputuskan tidak diakali; VPS hanya untuk radar tanpa login (§1A, §24, U-AF-043, U-AF-079, U-AF-080).
*   **Instagram API `@alurfilm` (Macet/Ditunda):** Macet saat menambah `@alurfilm` ke portofolio bisnis Huit (tombol web loading terus) dan ditunda sesuai peta jalan bisnis (branding IG baru masuk di Tahap 6) (§1, §8, U-AF-016, U-AF-253).
*   **2 Akun Persona Baru — P2 Bayu & P3 Tari (Ditunda):** Pembuatan/kloning ke persona lain ditunda ke Tahap 5 setelah Sekar breakout konsisten, menghasilkan uang dari affiliate, dan HPP/margin profit jelas (§1, §12, U-AF-253).
*   **Juri Statistik Pasar (`latih_juri.py` & `latih_juri_relatif.py`) (Belum Dipasang Menggerbang):** Belum lulus uji Sekar (menempatkan R1 di urutan 16/19 lalu 12/19 karena bias penyintas dan data panel baru 1–2 malam) (§1A, U-AF-240, U-AF-249, U-AF-251).
*   **Generator Screenshot WA (`wa_ss.py` / `wa_ss2.py`) (Dibatasi):** Versi server gagal audit font; render SF Pro + emoji asli berhasil via Chrome Mac (`wa_ss_mac.py`), tetapi dibatasi hanya dipakai bila tren/formatnya memang mewajibkan SS chat (§24, U-AF-202, U-AF-205, U-AF-206).
*   **Kredensial Vertex GCP:** Project `Purmonda` mati (error 403 billing, dilarang pakai milik NOBAR), `Cahyono` diblokir (403 ToS), `Rika` dilarang Wane; kini dialihkan ke `Ujang` (`argon_u`/`flash_u`) dan `Frank PV` (`argon_f`) (§1A, §25, U-AF-113, U-AF-127, U-AF-176, U-AF-259).
*   **Rotasi API Key n8n (Ditunda):** Ditunda atas permintaan Wane sejak 1 Nov (§1, §12, U-AF-017).

**(4) Langkah berikutnya berurutan: Tugas Wane vs Tugas Claude**

**Tugas Claude (Otomatis & Terjadwal):**
1.  **Menjalankan Siklus Harian (7–13 Nov, mulai Pagi ±05.45 WIB):** Menjalankan `penjaga_input.py` (37 cek) & `cek_kesehatan.py` di awal dan akhir siklus; panen beranda Threads & lintas platform (IG/TikTok/FB ≥30/hari) via Chrome Mini PC; bedah breakout 360°; antre post dengan `tulis_ramping.py` (3 penulis: Argon 24 + Opus 8 + Claude-sesi 8) melewati gerbang rumus per janji emosi & rotasi 11 tema yang belum dicoba (§1A, U-AF-255, U-AF-259, U-AF-261, U-AF-265).
2.  **Evaluasi & Arsip Otomatis (+2 Jam & +24 Jam):** Memantau kurva post baru; wajib mengisi angka metrik ke `data/lab/angka_arsip.jsonl` **sebelum** mengarsipkan post yang gagal di +2 jam (karena API menghapus insight post arsip) (U-AF-259, U-AF-266).
3.  **Menyelesaikan 4 Alarm/Janji Bertenggat (s/d 8 Nov):**
    *   Janji #5: Perbaiki kurang-panen FB (baru 6 baris di mini PC) (U-AF-257, U-AF-265).
    *   Janji #24: Bersihkan baris tabel `sosmed` yang tanpa tanggal (U-AF-265).
    *   Janji #22: Kumpulkan sampel uji kekuatan tren tanpa bocor hingga $n \ge 150$ sebelum 8 Nov 21.00 WIB (`uji_kekuatan_tren.py` v2) (U-AF-260, U-AF-265).
    *   TODO Teknis: Perbaiki `ukur_mac.js` agar membaca post TARGET bukan post akar (§1A).
4.  **Rantai Siklus Malam (±19.30–20.00 WIB):** Menarik hasil Batch Opus, melatih ulang `latih_juri.py` & `latih_juri_relatif.py`, memperbarui `PANDUAN_GEMINI_KREANA.md` (+PDF), memperbarui `papan_skor.md` di Mac + kirim **1 laporan ringkas harian** di chat ke Wane, sinkron backup `.tgz` ke Mac, dan menambal jadwal siklus 7 hari ke depan (§1A, U-AF-249, U-AF-262, U-AF-263).
5.  **Evaluasi Mingguan (Minggu, 8 Nov 2026 pukul 20.37 WIB):** Menguji rumus supply konten per janji emosi (relate/impossible/langsung paham), kalibrasi juri dengan data panel, dan mengintegrasikan masukan non-darurat Wane ke bagian mesin yang sudah ada (§1A, U-AF-247, U-AF-258, U-AF-265).
6.  **Keputusan Penulis (10 Nov 2026):** Mengeksekusi aturan putus penulis (`aturan_putus_penulis.md`) dengan menghitung performa Argon vs Opus API vs Claude-sesi (U-AF-259, U-AF-261).
7.  **Pengingat Windows Update (9 Des 2026 pukul 19.17 WIB):** Mengingatkan Wane untuk update & restart Mini PC sebelum batas pause habis 11 Des (U-AF-256).

**Tugas Wane:**
1.  **Harian:** Tidak menginterupsi mesin (sesuai kesepakatan otonom); cukup membaca Papan Skor malam dan mengirimkan file `PANDUAN_GEMINI_KREANA.md`/PDF terbaru ke tim anak-anak KREANA setiap pagi (§1A, U-AF-247, U-AF-263).
2.  **Infrastruktur:** Menjaga Mini PC Lenovo dan Mac tetap menyala, internet stabil, Chrome terbuka, serta memantau saldo kredit API `Anthropic Wane` (§1A, U-AF-118, U-AF-225, U-AF-252).
3.  **Persiapan Monetisasi (Sebelum Tahap 3 Affiliate dimulai):** Mengisi sendiri data pembayaran & pajak di dashboard Shopee Affiliate (batas keras: Claude tidak mengisi data sensitif/keuangan) (§0.5, §1, U-AF-033, U-AF-096).
4.  **Nanti (Saat Masuk Tahap 5 & 6 Peta Jalan Bisnis):** Membuat & login akun P2 (Bayu) dan P3 (Tari), menyelesaikan sambungan portofolio Instagram `@alurfilm` via Safari di laptop, serta melakukan rotasi API key n8n bila sudah siap (§1, §8, §12, U-AF-253).
5.  **Pemeliharaan Mini PC (9–11 Des 2026):** Menginstal Windows Update di malam hari, restart, membuka kembali Chrome/Threads, lalu pause update kembali (U-AF-256).

**(5) Keputusan yang masih terbuka**
*   **Pemindahan Beban Ukur/Panel Tanpa Login dari VM Mac ke Mini PC:** Claude sudah mengusulkan pindah ke Mini PC, status masih menunggu konfirmasi teknis/eksekusi setelah Wane menjawab *"pindahin"* (U-AF-252).
*   **Penggantian Bio `@alurfilm` & Konversi Follow:** Dari 334 kunjungan profil di R1, konversi follow = 0 (net followers 30 hari: −2). Bio lama masih mengunci ke biodata rumah tangga, tetapi 2 putaran usulan bio baru ditolak Wane dan 12 kandidat benchmark gagal gerbang. Diputuskan ditahan dulu sambil fokus memvalidasi isi post profil (U-AF-165, U-AF-208 s/d U-AF-212).
*   **Validasi Rumus Supply Konten & Kekuatan Tren:** Masih berstatus hipotesis yang menunggu pembuktian di Evaluasi Mingguan 8 Nov (apakah `relate`/`impossible`/`langsung_paham` berlaku di semua janji emosi, mengingat ada tandingan post haru `albumnikahcom` yang breakout tanpa unsur `impossible`; serta validasi metrik `like/akun vs R1` pada $n \ge 150$) (U-AF-258, U-AF-260).
*   **Pemenang Model Penulis:** Masih diuji antara Argon (`argon_f`), Opus API, dan Claude-sesi sampai tanggal putus 10 Nov (U-AF-259, U-AF-261).
*   **Perubahan Ridwan's Theory & Kunci Ambang GO/STOP 30 Hari:** Setiap perubahan teori harus berupa usulan berbasis bukti yang diputuskan Wane; ambang GO/PIVOT/STOP hari ke-30 dan voice bible final P2/P3 belum dikunci (§10, §12.3, §29, §34).

**(6) Koreksi dan arah terbaru Wane tanggal 5–6 Nov (§1A, U-AF-241 s/d U-AF-266)**
*   **Pindah Ukur ke Mac & Chrome Kerja ke Mini PC Lenovo (5 Nov):** Karena IP VPS diblokir Threads akibat beban ukur, Wane mengarahkan ukur ulang dipindah ke Mac (*"pake macbook aja"*, U-AF-242), lalu menyiapkan **Mini PC Lenovo** sebagai Chrome kerja utama Threads/IG/TikTok/FB yang menyala 24/7 tanpa sleep/password (§1A, U-AF-252, U-AF-256).
*   **Kesepakatan Mode Otonom (5 Nov 15.30):** Wane tidak menginterupsi harian agar mesin belajar sendiri; laporan cukup 1×/hari di siklus malam (Papan Skor) + evaluasi mingguan tiap Minggu malam. Masukan non-darurat Wane diintegrasikan sekaligus saat evaluasi mingguan ke modul yang **sudah ada** (dilarang membuat bagian baru yang tumpang tindih) (§1A, U-AF-247, U-AF-262).
*   **Matikan UTAS 2 & Bangun Peta Tema + Gerbang Tema (5 Nov 21.06):** Wane memerintahkan **UTAS 2 dimatikan** karena komentar sendiri di bawah post terlihat memancing/tidak organik (jika tidak ada balasan orang lain = gagal). Wane mengoreksi bahwa tema besar adalah perilaku manusia (usia × luka inti, dipetakan jadi 24 tema), sedangkan tren hanyalah variasi kemasan; lahirlah `peta_tema.py` dan `gerbang.py`/`tema.py` (dosis 8 dimensi vs juara tema & janji emosi) (§1A, U-AF-250).
*   **"Solving, Jangan Nunggu" — Panel Akun & Perbaikan Malam Itu Juga (5–6 Nov):** Wane menegur agar masalah juri dan data tidak menunggu evaluasi mingguan. Dibangun **Panel Akun Mirip Sekar** (42→99 akun aktif tanpa di-follow untuk menilai post secara relatif terhadap akunnya sendiri), kalibrasi ambang juri per janji emosi (karena ambang mutlak 7 salah), rotasi tema, serta aturan evaluasi +2 jam langsung arsip bila gagal (§1A, U-AF-251, U-AF-259).
*   **Peta Jalan Bisnis 6 Tahap & Batas Balasan (5 Nov 23.1x):** Wane mengunci urutan bisnis yang tidak boleh dilompati: **(1) Breakout konsisten** (disetujui: ≥3/7 post per minggu tembus ≥500♥ + ≥50 balasan orang selama 2 minggu berturut-turut) → **(2) Matangkan brand & signature Sekar** → **(3) Masuk Affiliate** (riset paduan affiliate + post breakout) → **(4) Hitung HPP** (AI, listrik, internet, dll. setelah minimal $x$ barang terjual) → **(5) Margin jelas, baru CLONE ke persona lain** → **(6) Branding IG**. Jika sudah breakout konsisten, batas balasan Sekar diturunkan dari 30 menjadi **10 balasan/post** (U-AF-253, U-AF-254).
*   **Koreksi Kebocoran Skor Tren (6 Nov 23.2x):** Wane mencurigai skor tren tidak di-upgrade dengan data baru (*"jangan2 skornya gak diupgrade pake data baru?"*). Terbukti ada kebocoran data (menghitung post sesudah terbit) dan aturan `<16 akun` bertentangan dengan kode; aturan `<16 akun` dicabut dan diganti metrik **Like per Akun vs R1** (syarat ≥3 akun, umur ≤3 hari) (U-AF-260).
*   **Penulis Ke-3 (Claude Sesi) & Larangan Vertex Rika (6 Nov 23.4x):** Wane melarang pemakaian kredensial Vertex Rika (U-AF-259) dan membebaskan penambahan Claude-sesi sebagai penulis ke-3 bersama Argon & Opus API (*"terserah kamu, yg penting progres naik tiap hari"*), dengan Opus API tetap sebagai juri tunggal (U-AF-261).
*   **Panduan Gemini untuk Tim KREANA (6 Nov 23.5x):** Wane meminta pembuatan panduan netral-niche (`PANDUAN_GEMINI_KREANA.md` + PDF) yang diperbarui otomatis tiap malam dari temuan mesin agar bisa dikirim Wane setiap pagi ke anak-anak KREANA yang membangun akun Threads memakai aplikasi Gemini (U-AF-263).
*   **Sisir Menyeluruh Kelayakan Input (6 Nov 23.4x–7 Nov 00.0x):** Atas arahan Wane (*"utuh, menyeluruh, valid; sisir rutin"*), ditemukan bahwa kartu tren basi (berumur 6–8 hari karena diurut total like) dan 17/23 post Sekar kehilangan angka karena diarsip sebelum dicatat. Dipasang `penjaga_input.py` (37 pemeriksaan otomatis) di awal & akhir setiap siklus serta kewajiban mencatat metrik ke `angka_arsip.jsonl` sebelum mengarsip post (U-AF-264, U-AF-265, U-AF-266).
