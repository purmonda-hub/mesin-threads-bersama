# Peta isi handover per bagian (§0–§34, §13, §14, §23)

> Sumber: `docs/handover/04_2026-11-06_revisi/HANDOVER 061126 REVISI.pdf (log s/d U-AF-266, 7 Nov 2026 00.0x WIB)`  
> Dibuat: 7 Nov 2026 oleh Gemini Argon (mode hemat), ditinjau Claude dengan cek silang angka kunci.  
> Ini ringkasan. Bila ada beda dengan dokumen sumber, **dokumen sumber yang benar**.

### **§0. PROTOKOL SESI BARU (WAJIB DIBACA DULU)**
* **Sumber Ingatan:** `HANDOVER.md`, `KREANA_Blueprint_Mesin_Threads_Affiliate_360_v1.1.pdf`, memori Claude (`/areas/kreana-autopost.md`, `/preferences.md`, `/profile.md`).
* **Urutan Baca Wajib:** §0 → §1 (status) → §12 (langkah berikutnya) → §6 (akses).
* **Aturan Kerja Wane:** Bahasa Indonesia santai + istilah Inggris; tolak validasi basa-basi; gunakan *Ridwan's Theory* secara UTUH (dilarang parsial); pandu teknis satu per satu.
* **Batas Keras:** Claude dilarang input password/token/API key atau membobol anti-bot/login; dilarang buat konten politik pada persona anonim; jujur jika ditanya "ini AI/admin?"; dilarang bot like/saling dongkrak antar-akun.
* **Pola Akses Sistem:** Via n8n public API + workflow `SEMENTARA` (alat di `~/nobar/alat/`); wajib hapus workflow `SEMENTARA` setelah selesai.

### **§1A. STATUS TERKINI (Update 5 Nov 2026)**
* **Metrik Akun Sekar (`@alurfilm`):** 1.914 pengikut; 1 post breakout (R1, 3 Nov: 311K views, 11,9K like, 220 balasan); post reguler 200–1.000 views.
* **Kesepakatan Kerja (5 Nov):** Mesin otonom belajar sendiri tanpa interupsi Wane; laporan 1×/hari (malam) + evaluasi tiap Minggu 20.37 WIB (`mesin/SIKLUS_OTOMATIS.md`).
* **Infrastruktur Aktif:** Chrome utama pindah ke MINI PC Lenovo (Windows, login `@alurfilm`, Sleep=Never); VPS khusus radar (`scan.js` + `olah.py` cron 11×/hari); ukur ulang pasar di VM Mac (`riset/ukur_mac.py`, maks 150/hari).
* **Mesin Penulis & Gerbang:** `mesin/tulis_ramping.py` → `mesin/gerbang.py` (syarat lolos: segar, indera ≥7 → **sejak U-AF-259 ambang indera per janji emosi**, paham ≥8, balas ≥6, impossible ≥6 utk haru/kepo/menang/tawa) + Gerbang Tema (`riset/peta_tema.py`, `mesin/tema.py` dengan 24 tema & 8 dimensi).
* **Keputusan Fitur & Biaya:** Fitur `UTAS 2` (komentar pancingan sendiri) dimatikan; biaya ±US$11/hari dengan Batch Opus (−50%) + prompt caching (`llm_n8n.py` otomatis cache >3.000 karakter); kredensial aktif: `Anthropic Wane`.

### **§1. STATUS RINGKAS (Arsip 1 Nov 2026)**
* **Akses API:** Meta app `KREANA Autopost` (di bawah Huit International); Threads API `@alurfilm` aktif (baca/publish OK, `keyword_search` ditolak sebelum App Review); IG API macet di portofolio Huit; Shopee Open API ditolak.
* **Status Mesin (1 Nov):** Live sejak 1 Nov 07:46 WIB (`mesin/tulis_post.py` + `mesin/posting.py`); Monitor W8 aktif tiap 30 menit ke Data Table (`af_post_metrik`, `af_komentar`, `af_akun_metrik`).
* **Afiliasi Pertama:** HAN RIVER Chopper mini 250ml (tag `threads/sekar/p3chopper1nov`); data pajak & pembayaran Shopee Wane belum diisi (komisi belum bisa cair).

### **§2. TUJUAN & KEPUTUSAN WANE**
* **Model Bisnis:** Autopost organik Threads → IG → TikTok, konten AI anti-slop ("iklan yang ditunggu"), monetisasi semua produk Shopee Affiliate (memanfaatkan masa atribusi keranjang, barang di post hanya sebagai *hook*).
* **Strategi Akun:** 3 akun Threads dengan persona anonim berbeda tanpa bawa brand KREANA; akun pertama memakai `@alurfilm` (tanpa rebrand nama akun dulu).
* **Fokus Pilot:** 30 hari otomatis penuh mulai awal Nov 2026, dipegang sendiri oleh Wane.

### **§3. TEMUAN RISET THREADS**
* **Dataset & Pelabel:** 766 post publik (393 berangka lengkap, 46 kata kunci, 23 kategori) dari VPS pada 31 Okt; dilabel buta oleh Gemini 3.8 Flash & Claude Opus 5.5 (biaya Opus ±US$8).
* **Bukti Kuantitatif Teori:** Keutuhan rantai berkorelasi positif dengan *like relatif* (Gemini ρ 0,24; Opus ρ 0,20; kesepakatan antar-model ρ 0,82); kepadatan ≥5 pilar mengangkat performa ≈2,5×; *Surprise* 2,28×.
* **Median Like per Niche:** Relasi (1.300), religi (1.200), desa (1.150), keuangan (876), film (850), kuliner (574), affiliate (308), gadget (31).
* **Temuan Konten:** Politik menyumbang 24,9% like tapi dilarang dibangun; jualan langsung/pamer komisi turun (0,61×–0,70×), konten memihak pembeli menang telak.

### **§4. RIDWAN'S THEORY — CARA PAKAI DI MESIN**
* **Struktur Rantai A–F Utuh:** A Generasi, B Mode (Survival/Competitive/Belonging), C 9 Pilar + Mirroring, D Arousal etis (Stakes/Surprise/Conflict/Urgency), E 4 Lapisan keamanan, F Kerentanan generasi.
* **Implementasi Kode:** Teks verbatim di `rt/label_utuh.py` (string `RUB`) dipakai untuk pemilihan topik, penulisan draf, dan gerbang QC; balasan komentar memakai framework "teman curhat" (Kayla).

### **§5. PERSONA & AKUN**
* **3 Persona Pilot:** P1 Sekar (`@alurfilm`, ID `29076925001973662`, relasi/rumah tangga), P2 Bayu (keuangan harian/hemat), P3 Mbak Tari (dapur keluarga).
* **Aturan Isolasi Multi-Akun:** Dilarang saling like/balas/repost antar-persona, dilarang bahas topik sama di hari yang sama, jam posting harus beda; komisi dipisah via `sub_id`.

### **§6. PETA AKSES & ID (Tanpa Rahasia)**
* **Infrastruktur:** Host n8n `n8n.srv1761622.hstgr.cloud` (env di `~/nobar/.env`); VPS `srv1958879` (Chrome CDP `127.0.0.1:9222`, kredensial SSH n8n `8lIGsPIBGmiuxnPl`).
* **Meta & Kredensial n8n:** Meta App ID `28941350465484857`, Threads App ID `1127950113547996`, Business ID Huit `1533278985012981`; Kredensial Threads `Q6mJQWS0qQRX6ub9`; Vertex Gemini `Vbn15IxvGfiBql4e`; Anthropic Opus `R2jPHzgomWeVEVIU` / `nfRR1oFk0wLBqS9K`.

### **§7. ALAT CLAUDE (`~/nobar/alat/`)**
* **Daftar Wrapper Python:** `nb.py` (proxy NOBAR), `ssh_vps.py` (eksekusi VPS via SSH n8n), `gemini_n8n.py`, `opus_n8n.py`, `threads_n8n.py`, `llm_n8n.py`.
* **Berkas Riset:** Tersimpan di scratchpad (`th_rows.json`, `rt/utuh.jsonl`, `rt/utuh_opus.jsonl`, `rt/uji_*.py`).

### **§8. INSTAGRAM — LOG MACET & CARA MELANJUTKAN**
* **Masalah:** Penambahan `@alurfilm` ke portofolio bisnis Huit via Business Suite web macet (*infinite loading* pada popup login).
* **Keputusan:** Dilarang klik "Connect" ke Page Facebook Huit; tunda dan coba lagi nanti via Safari di MacBook Wane, lalu buat kredensial n8n `Instagram alurfilm (KREANA)`.

### **§9. MESIN AFFILIATE SHOPEE 360° — FAKTA & ATURAN**
* **Aturan Komisi Shopee:** Berlaku untuk pesanan selesai dalam 7 hari sejak klik (atribusi *last-click*); Shopee Live & Video tidak dihitung; dilarang beli lewat link sendiri.
* **Data & Gerbang Produk (W8):** Komisi buku Mall/Star tembus 11,5% (Komisi XTRA, jauh di atas asumsi awal 3%); syarat toko lolos: Official/Mall/Star, terjual ≥1.000, rating ≥4,8, harga ≥70% harga resmi (tolak buku bajakan Rp25 ribuan komisi 1,5%).
* **Jalur Operasional (Tanpa Open API):** Buat link via menu *Link Khusus* (Custom Link dengan `sub_id` / 5 tag), ekspor laporan CSV mingguan.

### **§10. MESIN THREADS 360° — RANCANGAN**
* **Spesifikasi Workflow (W0–W10):** W0 Kesehatan/Token, W1 Radar, W2 Penulis Opus, W3 QC, W4 Publish (4 slot: 06.30, 11.30, 16.30, 20.00), W5 Komentar, W6 Insight, W7 Belajar, W8 Produk, W9 Laporan, W10 Error.
* **Kill Switch:** Berhenti otomatis jika kena pembatasan akun, biaya >US$5/hari, like relatif <0,5× selama 3 hari, QC gagal ≥4 slot berturut-turut, atau ada tuduhan penipuan.

### **§11. V/TO (Vision / Traction Organizer)**
* **Core Values:** Iklan yang ditunggu, bukti di atas janji, utuh bukan parsial, berpihak ke pembaca, organik.
* **Target Jangka Panjang:** 1 tahun = 30–50 akun hidup & unit economics terbukti; 3 tahun = ±100 member & 300+ akun di 3 platform; 10 tahun = 1.000 anak muda desa berpenghasilan dari mesin persona.

### **§12. LANGKAH BERIKUTNYA (Daftar Rencana Awal 1 Nov)**
* **Prioritas:** Pembuatan akun Bayu & Tari oleh Wane, pembangunan W12 Radar Tren & W11 Baca, login Shopee di Chrome VPS, penyelesaian IG di Safari Mac, dan pengisian data pajak Shopee oleh Wane.

### **§15. PERSONA FINAL & CHARACTER BIBLE**
* **Berkas Konfigurasi:** `mesin/persona.json` (v0.1).
* **Detail 3 Persona:**
  1. **Sekar (`@alurfilm`):** Gen Z (1997, 29 th), Sleman, ibu 1 anak (Kinan, 3 th), suami Dimas (montir), admin olshop dari rumah, kontrakan dekat mertua.
  2. **Bayu:** Gen Y (1995, 31 th), Bantul, staf gudang + jual kopi literan, mantan jeratan paylater 2023.
  3. **Mbak Tari:** Gen Y (1991, 35 th), Kota Jogja, ibu 2 anak, dapur 2×3 m, belanja di Pasar Kranggan.

### **§16. GAYA KETIK PER GENERASI**
* **Aturan Ketik Sekar (Gen Z):** Huruf kecil semua, tanpa titik akhir, *bubble* pendek pisah baris kosong, elongasi 1–3 kata/post (`yaa`, `sihh`), typo natural ±1 dari 3 post (`bner`, `gtu`), singkatan chat (`yg`, `gk`, `udh`), emoji default 0 (maks 1 per 4–5 post; bukti data: emoji menurunkan like 0,83× vs 1,09×).
* **Aturan Gen Y (Bayu & Tari):** Boleh kapital awal, kalimat lebih rapi, tanpa slang milenial jadul.

### **§17. DRY RUN MESIN v0**
* **Skrip & Evaluasi:** `mesin/dryrun.py` (`slot_dryrun.json` → `hasil_dryrun.json`); putaran 1 meloloskan 12/12 draf (QC terlalu lunak) → diperketat dengan patokan median 6 (lolos 2/12).
* **Koreksi Anti-Slop:** Dilarang keras memakai pola kalimat AI *"ternyata yang bikin X bukan Y, tapi Z"* dan pertanyaan penutup generik *"kalian biasanya…?"*.

### **§18. DATABASE TREN 5W1H**
* **Berkas & Skema:** `tren/tren_db.json` (berisi 8–13 tren awal seperti *josjis*, *orang have/need*, *in this economy*, *spill*) dengan kolom 5W1H, kecocokan persona, dan status siklus hidup tren.

### **§19. MODUL SOSIAL "BACA & NIMBRUNG"**
* **Arsitektur (W11 & W13):** W11 memanen percakapan ramai tiap 2–3 jam; W13 mengirim 3–5 komentar/hari/persona dengan *high arousal* etis tanpa link afiliasi.
* **Kendala Teknis:** API `threads_keyword_search` membutuhkan persetujuan App Review Meta; selama menunggu, nimbrung dilakukan via browser Chrome yang login akun Sekar.

### **§20. SHOPEE TANPA MACBOOK**
* **Keputusan Operasional:** Wane login Shopee & Shopee Affiliate di Chrome VPS (`srv1958879` via noVNC) agar pembuatan *Custom Link* dan pengecekan laporan bisa jalan 24/7; ulasan pembeli wajib dikutip anonim sebagai *"ulasan pembeli di Shopee"*.

### **§21. PROFIL SEKAR, FOTO, & BENCHMARK RISET**
* **Riset Tren 3 Model (`tren/riset3.py`):** Verifikasi makna *becusn't* ("gak becus"), *deym* ("damn"), dan status *josjis* (`puncak_ironis` / gelombang ilfil di Threads, bio dr. Tirta).
* **Foto Profil & Identitas (`aset/`):** Dibuat via GPT-6 Astra, diaudit buta 3 model (skor 9/7/8), di-crop membuang cacat latar, HP di foto dikunci sebagai iPhone XR bekas; badge IG disembunyikan.
* **Aturan Screenshot WA Rekaan:** Disetujui Wane khusus untuk *storytelling* fiksi bergaya AU (dirender dari HTML, bukan gambar AI); dilarang keras untuk testimoni produk, bukti transfer, atau bukti penghasilan.

### **§22. GO-LIVE HARI INI (1 Nov) — POST, MONITOR, LINK**
* **Mesin Tulis v1 (`mesin/tulis_post.py`):** Penulis Opus mengalahkan Astra (Astra dinilai AI skor 1–2); Post #1 (`DfLejXbgRT9`, suami clingy) dan Post #2 (`DfLi0DFgZq-`, UMKM Maguwoharjo) terbit 1 Nov pagi.
* **Monitoring Aktif:** Workflow n8n `Pi6H6UDLLkupBoyT` jalan tiap 30 menit; log lokal tersimpan di `data/post_log.jsonl`.

### **§24. RADAR TREN & BREAKOUT, SADAR WAKTU/EVENT, MEMORI, NIMBRUNG**
* **Radar VPS (`~/radar/`):** `scan.js` + `olah.py` memindai 27 kata kunci (`kw.json`) ke `terbaru.json` & n8n W12 (`KaLgFHe9tZx2Uhob`); konteks waktu, kalender event, dan memori disuntikkan via `mesin/konteks.py` (`data/memori_P1_relasi.json`).
* **Generator WA (`mesin/wa_ss.py`):** Versi v0 gagal audit buta (skor 1–2/10) dan ditahan; dilengkapi validator ketat `wa_ss.validasi()` (tanpa operator di notch XR, maks 4G, baterai 8–60%, jam pesan berurutan).
* **Insiden Login VPS:** Login Shopee di Chrome VPS (noVNC `:6080`) berhasil, namun login Threads/IG dari IP VPS ditolak Meta (HTTP 429); jadwal cron radar diturunkan ke 8×/hari dan Chrome VPS dilarang di-restart demi menjaga sesi NOBAR.

### **§25. PELAJARAN NIMBRUNG & FLOW, APP REVIEW, BENCHMARK PENULIS**
* **Aturan Nimbrung (`data/pola_nimbrung.md`):** Bedah 7 post membuktikan distribusi akun baru bergantung pada nimbrung di post yang baru naik (≤60 menit) dan pemakaian `topic_tag` (mis. *Mom Threads*).
* **Insiden Billing GCP:** Kredensial Vertex Purmonda mati (error 403 billing), sehingga penulis dan QC RUB dialihkan ke Opus (`mesin/tulis_post.py` via variabel env `PENULIS`, `JURI`, `QC_MODEL`).

### **§26. BENCHMARK DETAIL, MESIN TULIS v2 (ADU BUTA), APP REVIEW**
* **Mesin Tulis v2 (`mesin/tulis_v2.py` & `revisi_v2.py`):** Mengganti sistem *checklist* kaku dengan konteks utuh (`data/riset_threads_360.md`, `data/kamus_humor.md`) dan sistem QC **Adu Buta** (draf diadu dengan 3 post viral asli; lolos jika tidak ditebak AI, `ai ≤5`, `pengen_balas ≥7`, `keutuhan ≥8`).
* **Hasil Perdana v2:** Post P4 (`DfMfu_ygYuv`, keranjang Shopee helm 6 juta) lolos peringkat #1 mengalahkan post viral asli di mata juri.

### **§27. APP REVIEW THREADS — TERKIRIM**
* **Detail Pengajuan:** Submission ID `28947672104852693` terkirim 1 Nov 17:56 WIB untuk 6 izin Threads (`basic`, `content_publish`, `read_replies`, `manage_insights`, `keyword_search`, `manage_mentions`) + `public_profile`.
* **Dasbor Peninjau Meta:** Workflow n8n `z7lZ04qmCcHUXSSz` dengan kredensial OAuth2 `M92uABO0Q4wFzokT` wajib tetap AKTIF selama masa peninjauan Meta (≤20 hari); dokumen legal di `legal/APP_REVIEW_META.md`.

### **§28. ARAH BESAR MESIN THREADS: SIKLUS BACA → BEDAH → TULIS → NIMBRUNG → BALAS → UKUR**
* **Temuan Mekanisme Balasan:** Lelucon yang tuntas hanya memicu *like*/scroll; post yang memancing banyak balasan wajib menyisakan **LUBANG** dan memberi **PERAN** ke pembaca (hakim, penolong, saksi senasib).
* **Skrip Siklus:** `riset/pilih_breakout.py` → `riset/bedah_komentar2.py` (menghasilkan `data/benchmark/bedah_komentar_rt.md`) → `mesin/tulis_v2.py` → `mesin/cek_metrik.py`.
* **Keputusan Penting Wane (1 Nov 19:51):** Monetisasi/link afiliasi **DITUNDA TOTAL** sampai akun Sekar terbukti *breakout* (patokan kerja: minimal 1 post ≥500 like & ≥50 balasan orang asing, serta pengikut naik di atas 1.924).

### **§29. MESIN & RIDWAN'S THEORY BELAJAR DARI BUKTI**
* **Database Evaluasi (`data/lab/lab.sqlite`):** Diisi setiap siklus/malam oleh `riset/lab_harian.py` (mencakup tabel `radar`, `komentar`, `tulisan` untuk membandingkan skor prediksi juri vs metrik nyata, serta `evaluasi`).
* **Aturan Upgrade Teori:** Isi *Ridwan's Theory* adalah hak mutlak Wane; mesin hanya mengumpulkan bukti statistik harian/mingguan dan mengajukan usulan perubahan beserta datanya kepada Wane.

### **§30. BIAYA ASTRA (GPT-6 Astra, OpenAI) — PERKIRAAN & PENGUKURAN**
* **Biaya & Pencatatan:** Tarif Astra $10/1M input ($1 cached) dan $50/1M output; tagihan nyata 31 Okt–1 Nov mencapai $58,71 (≈Rp1,07 juta); estimasi ritme penuh ±$25–35/hari; pemakaian token dicatat otomatis oleh `~/nobar/alat/llm_n8n.py` ke `data/lab/pemakaian.jsonl` dan dihitung via `riset/biaya.py`.
* **Keputusan Fase Biaya Wane:** Pertahankan mode penuh selama *Fase Seed* (membangun karakter & kepercayaan); pindah ke *Mode Hemat* (prompt caching & batching balasan) sehari setelah akun mencapai *breakout*.

### **§31. RISET PER NICHE, INDEKS TREN NICHE, EVOLUSI KATA KUNCI, MEMORI**
* **Pemicu Aksi per Niche (`riset/niche_aksi.py`, n=833 post):** *Like* & *Repost* digerakkan oleh keterwakilan/tribalisme (`mewakili` ×3,7, `tribalisme` ×3,2); *Share* digerakkan oleh utilitas (`berguna` ×6,1, `dopamine` ×3,8); *Balasan* digerakkan oleh *predictive error* (`lubang` ×3,5, `pertanyaan` ×3,2, namun menekan *like* ×0,48).
* **Otomasi Data & Kata Kunci:** `riset/indeks_niche.py` mengarsipkan seluruh raw radar ke `data/radar_raw/`; `riset/kw_evolusi.py` menjaga 22 kata kunci inti + merotasi 8 slot kata kunci tren setiap pagi; `mesin/konteks.py` diperbaiki agar selalu menarik radar segar (<90 menit).

### **§32. LAPIS BRANDING PERSONA: RISET 360 GEN Z & IBU MUDA, BENCHMARK KREATOR, EPISODE TEMA**
* **Riset Segmen (`data/riset_genz_360.md` & `data/riset_ibumuda_360.md`):** UMK Sleman Rp2,62 juta; 78% ibu muda mencari dukungan di medsos; Gen Z sangat alergi konten AI/jualan terselubung namun 86% pernah membuka link afiliasi jika jujur.
* **Benchmark Kreator (`data/benchmark/persona_kreator.md` & `riset/sintesis_brand.py`):** Distribusi Threads berbasis performa post, bukan jumlah pengikut; akun yang ditunggu selalu memiliki format/seri berulang (*episode tema*), bukan *random post*.

### **§33. DATABASE REFERENSI AFILIASI & BENCHMARK OPSI KONSEP**
* **Database Global & Lokal (`data/referensi_afiliasi/`):** 121 format afiliasi (`database.json`, ID `R001–R121`) dan 170 post jualan Threads dibedah ke dalam `BENCHMARK.md` oleh `riset/sintesis_afiliasi.py`.
* **Keputusan Format Pemenang:** Gugurkan format testimoni palsu (*"aku udah pakai"*); gunakan metode yang terlihat objektif (*Cek Dulu, Bun*, *Per Satuannya Berapa?*, *Jangan Dulu*, dan *Tanya Warga → Rekap*) berdasarkan bedah ulasan pembeli dan video review.

### **§34. SIKLUS OTOMATIS**
* **Orkestrasi (`mesin/SIKLUS_OTOMATIS.md` & `mesin/siklus_data.py`):** Mengatur 4 siklus harian (PAGI, SIANG, SORE, MALAM) + evaluasi MINGGUAN secara mandiri (tarik metrik, balas komentar, evolusi kata kunci, tarik breakout, hitung biaya, dan *backup* `.tgz` ke Mac).

### **§14. SUMBER UTAMA**
* **Referensi Eksternal:** Dokumentasi resmi Meta Threads/Instagram API, Shopee Help, studi akademik e-commerce/afiliator (Bulares 2026, ICOMB 2025, Unpas 2025, Telkom Univ), laporan industri (Buffer 2026, APJII 2026, Jakpat, YouGov 2025), dan media nasional (Katadata, Kompas, IDN Times).

### **§23. LOG KESALAHAN (K-01 s/d K-43)**
* **Kesalahan Riset & Konteks (K-01, K-04, K-05, K-18, K-22, K-27, K-38, K-40, K-42):** Mengarang asal-usul tren *josjis* tanpa konteks ilfil (K-05); salah memakai tren satir seleb *"Aa berjuang buat keluarga"* menjadi curhat rumah tangga biasa (K-42); membuang post politik dari bahan belajar mesin padahal emosi kolektif terbesar ada di sana (K-27); hanya meriset teks Threads tanpa mengecek komentar IG/TikTok (K-40).
* **Kesalahan Penulisan & Juri AI (K-02, K-17, K-20, K-21, K-24, K-26, K-30, K-31, K-36, K-39, K-41, K-43):** Mengoptimasi tulisan ke skor juri AI (yang bias memuji tulisan sendiri) alih-alih data pasar nyata sehingga 9 post awal 0 balasan (K-20); juri adu buta komentar tidak diberi pembanding komentar asli (K-30); membocorkan konteks pribadi Sekar ke juri sehingga lelucon lokal yang tidak dipahami umum (*buffer*) diloloskan (K-39); model dosis buta intensitas & kebaruan/*freshness* (K-41, K-43).
* **Bug Teknis & Operasional (K-08, K-11, K-15, K-16, K-19, K-23, K-25, K-29, K-32, K-33, K-34, K-35, K-37):** Posting kata "tes" di akun live ketika API *delete* belum diizinkan (K-23); ketikan bio bocor menjadi pintasan keyboard Threads karena tidak mengecek `document.activeElement` (K-32); Enter di kolom komentar mengirim baris pertama saja (K-33); bug filter `konteks.post_terakhir()` membuat memori post kosong (K-33); bug parser radar mengambil angka dari post yang dikutip pada post kutipan (K-37).

### **§13. LOG PERUBAHAN (U-AF-001 s/d U-AF-266) — Ringkasan Kronologis**
* **Fase Setup, Riset & Go-Live (U-AF-001 s/d U-AF-066 | 31 Okt – 1 Nov):** Riset 766 post, pembuatan Blueprint v1.1, setup Meta App & Shopee Affiliate, pembuatan foto/profil Sekar, peluncuran Post #1–#5, pengajuan App Review Meta (`28947672104852693`), dan keputusan penundaan afiliasi sampai *breakout*.
* **Fase Mesin Belajar, Riset Lintas Platform & Kalibrasi Wane (U-AF-067 s/d U-AF-171 | 1 Nov malam – 3 Nov sore):** Post P5 (seragam PAUD apek) memicu 54 balasan; pembangunan SQLite `lab.sqlite`, `niche_aksi.py`, riset 360 Gen Z/ibu muda, database 121 format afiliasi (`BENCHMARK.md`); panen lintas platform (IG, TikTok, grup FB ibu-ibu); uji buta menunjukkan juri Opus bias memuji draf sendiri → diganti **Juri Panca Indera** (`mesin/indera.py`), pengecekan kebaruan (`kebaruan.py`), dan pemasangan teks lengkap *Ridwan's Theory* (`mesin/framework_rub.txt`).
* **Fase Penulis Ramping & Breakout Pertama R1 (U-AF-172 s/d U-AF-225 | 3 Nov malam – 4 Nov pagi):** Peluncuran `mesin/tulis_ramping.py` (melepas kuncian biodata rumah tangga menjadi suara anonim) → **Post R1** (3 Nov 21:41, *anak nyoret tembok* di tag dr. Gia) **BREAKOUT** menembus 311K views, 11,9K like, dan 220 balasan; bedah sumber konten agregator (`@dagelan`, `@jakarta.keras`); pembuatan generator SS WA iOS 26 mode gelap di Mac (`wa_ss2.py` + `wa_ss_mac.py`) dengan nama kontak tetap `"Suamiku Sixpack 🤲"`; pemasangan workflow n8n `SEKAR balas komentar otomatis` dan `SEKAR posting terjadwal` (`mesin/posting_terjadwal.py`).
* **Fase Konsolidasi Gerbang, Mini PC, Peta Tema & Penjaga Input (U-AF-226 s/d U-AF-266 | 4 Nov siang – 7 Nov dini hari):**
  * **Perbaikan Insiden:** Pengarsipan 17 balasan duplikat di R1 akibat bug *Wait* n8n dan pembatasan maks 30 balasan/post (`balas_cap.json`); pemindahan tugas ukur pasar ke VM Mac (`ukur_mac.py`) karena IP VPS sempat diblokir Threads; pemindahan Chrome utama ke **MINI PC Lenovo** (U-AF-252).
  * **Peta Jalan Bisnis 6 Tahap (U-AF-253):** (1) Breakout konsisten (≥3 dari 7 post/minggu mencapai ≥500♥ + ≥50 balasan selama 2 minggu) → (2) Matangkan brand/signature → (3) Affiliate → (4) Hitung HPP → (5) Clone persona → (6) Branding IG.
  * **Upgrade Arsitektur Mesin:** Pembuatan Peta 24 Tema (`riset/peta_tema.py`, `mesin/tema.py`), Panel 99 Akun Mirip Sekar (`riset/panel.py`), kalibrasi ambang juri per janji emosi (`riset/kalibrasi_juri.py`, `riset/uji_rumus.py`), penggabungan 3 penulis (Argon 24 + Opus API 8 + Claude-sesi 8 draf), pembuatan otomatis `kreana/PANDUAN_GEMINI_KREANA.md` untuk tim internal, Papan Skor harian (`riset/papan_skor.py`), dan sistem audit 37 pemeriksaan kelayakan input (`riset/penjaga_input.py` + `data/lab/angka_arsip.jsonl`).
