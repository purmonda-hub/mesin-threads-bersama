# Implementasi teknis: host, skrip, workflow n8n, data, jadwal, model AI, alur data

> Sumber: `docs/handover/04_2026-11-06_revisi/HANDOVER 061126 REVISI.pdf (log s/d U-AF-266, 7 Nov 2026 00.0x WIB)`  
> Dibuat: 7 Nov 2026 oleh Gemini Argon (mode hemat), ditinjau Claude dengan cek silang angka kunci.  
> Ini ringkasan. Bila ada beda dengan dokumen sumber, **dokumen sumber yang benar**.

### 1. Mesin / Host & Perannya
* **VPS (`srv1958879`, Ubuntu 24.04.4):** Menjalankan radar publik Threads tanpa login (Playwright → Chrome CDP `127.0.0.1:9222`, konteks samaran terpisah). Terdapat Xvfb `:99`, x11vnc `localhost:5900`, websockify `6080` (noVNC), dan profil `/opt/nobar-chrome/profile` (dipakai NOBAR & login Shopee). Dilarang login Meta/Threads dari VPS karena IP datacenter terkena blokir/HTTP 429 (§1A, §6, §24, U-AF-079, U-AF-080, U-AF-241).
* **Server Hostinger (`n8n.srv1761622.hstgr.cloud`):** Host utama n8n untuk orkestrasi workflow otomatis (posting terjadwal, balas komentar otomatis, pantau awal, monitor W8, radar W12, penampung webhook sosmed, dasbor App Review) serta penyimpanan kredensial/Data Table (§1A, §6, §22, §27).
* **Mac / VM Mac (MacBook Wane):** Menjalankan tugas Playwright tanpa login (`ukur_mac.py` + `~/pw/ukur_mac.js`, `panel_mac.js`) menggunakan IP rumah untuk mengukur metrik final pasar & panel akun (≤150 post/hari), render screenshot WA dengan font asli Apple (`SF Pro` + `Apple Color Emoji`), tempat sinkronisasi backup `.tgz`, mirror dokumen `~/Documents/Proyek Affiliasi/`, serta fallback Chrome jika Mini PC putus (§0, §1A, U-AF-205, U-AF-242).
* **Mini PC Lenovo (Windows, i5 gen 8/9, RAM ≥16 GB):** Host Chrome utama untuk kerja berlogin (Browser 1: login Threads `@alurfilm`, Instagram, TikTok, Facebook). Pengaturan: Sleep/Hibernate = *Never*, akun lokal tanpa password, Chrome Memory Saver = mati, Windows Update di-pause s/d 11 Des 2026. Dipakai untuk panen beranda (tab wajib tampil agar *infinite scroll* jalan), panen lintas platform, nimbrung, dan arsip post (§1A, U-AF-252, U-AF-255, U-AF-256).
* **Container Cloud (Sesi Claude):** Lingkungan eksekusi skrip Python (`mesin/`, `riset/`, `~/nobar/alat/`) yang memanggil n8n via API publik dan membuat workflow `SEMENTARA` (dihapus otomatis di blok `finally`). Bersifat sementara (bisa direklamasi jika idle), sehingga wajib backup harian ke Mac (§0.6, §7, §34).

---

### 2. Skrip, File, dan Folder Beserta Path & Fungsinya

**A. Alat Jembatan Cloud (`~/nobar/alat/` & `~/pw/` & VPS `~/radar/`):**
* `~/nobar/.env`: Menyimpan API key n8n (mode 600) (§6).
* `~/nobar/alat/nb.py`: Proxy S-48 ke `kreana.id/nobar/api/*.php` (§7).
* `~/nobar/alat/ssh_vps.py`: Menjalankan perintah di VPS via node SSH n8n (§7).
* `~/nobar/alat/gemini_n8n.py`, `opus_n8n.py`, `llm_n8n.py`: Wrapper pemanggil LLM via workflow sementara n8n; `llm_n8n.py` otomatis melakukan *prompt caching* untuk system prompt >3.000 karakter, mencatat token ke `pemakaian.jsonl`, dan mengatur rute model (`opus`, `sonnet`, `astra`, `argon`, `flash`, `argon_u`, `flash_u`, `argon_f`, `argon_p`) serta *fallback* otomatis (§1A, §7, §30, U-AF-113, U-AF-118, U-AF-176).
* `~/nobar/alat/threads_n8n.py`: Pemanggil API Threads (`/v1.0/me`, insights, replies) memakai kredensial Query Auth n8n (§7, K-08).
* `~/radar/scan.js`, `~/radar/olah.py`, `~/radar/kw.json`, `~/radar/ukur.js` (di VPS): `scan.js` memindai kata kunci Threads (TOP + RECENT + `BERANDA_PUBLIK`); `olah.py` memproses hasil scan menjadi `terbaru.json`, `riwayat.jsonl`, `riwayat_bigram.json`; `ukur.js` awalnya untuk ukur ulang sebelum dipindah ke Mac (§1A, §24, U-AF-108, U-AF-216, U-AF-236).
* `~/pw/ukur_mac.js` (di VM Mac): Skrip Playwright tanpa login untuk mengambil metrik final post dan jumlah pengikut profil (§1A).

**B. Folder `mesin/` (Operasional & Penulisan):**
* `mesin/SIKLUS_OTOMATIS.md`: SOP siklus otomatis (Pagi/Siang/Sore/Malam/Mingguan), cara kerja dengan Wane, mode otonom, dan prosedur panen (§1A, §34, U-AF-225).
* `mesin/PRINSIP_KERJA.md`: Dokumen ringkas wajib baca sebelum tiap tugas (9 langkah kerja, pola terbukti, rumus supply konten §2B, aturan penjaga input §2D) (U-AF-211, U-AF-258, U-AF-264).
* `mesin/PERBAIKAN_LOG.md`: Log catatan perbaikan mesin otomatis berbasis bukti (U-AF-225, U-AF-238).
* `mesin/framework_rub.txt`: Teks verbatim *Ridwan's Theory* adaptasi Threads lengkap (4.472 karakter, A–F + Protokol) yang diimpor oleh seluruh modul penulis, pelabel, dan juri (U-AF-170, U-AF-171).
* `mesin/persona.json`: *Character bible* persona (Sekar, Bayu, Tari) (§15, U-AF-029).
* `mesin/dryrun.py`, `mesin/tulis_post.py`: Mesin tulis v0 dan v1 (aturan deterministik + QC RUB + juri sinis) (§17, §22).
* `mesin/tulis_v2.py`, `mesin/revisi_v2.py`: Mesin tulis v2 (konteks utuh + QC adu buta melawan post juara + *dosis berbasis data* + skor *paham* umum) & skrip penulis ulang dari kritik juri (§26, U-AF-070, U-AF-072, U-AF-104, U-AF-120).
* `mesin/tulis_ramping.py`: Penulis utama saat ini (RT utuh + suara anonim tanpa terkunci biodata rumah + racikan statistik + bedah 360° + peta tema + mode prompt/gabungan Argon+Opus+Claude Sesi) (§1A, U-AF-172, U-AF-193, U-AF-216, U-AF-236, U-AF-250, U-AF-261).
* `mesin/indera.py`: Juri Panca Indera (menilai protokol rantai RT, rasa 1 detik, tren familiar, konteks nyambung, ganjaran langsung + gong, fresh/klise, stakes, pemicu balas, dan skor *paham*) (U-AF-134, U-AF-169, U-AF-170, U-AF-175, U-AF-234).
* `mesin/kebaruan.py`: Pengecek *novelty* leksikal terhadap korpus radar/sosmed dan kebaruan sudut via Opus (U-AF-151).
* `mesin/tema.py`: Gerbang tema (menghitung dosis 8 dimensi draf vs juara tema & juara janji emosi) (§1A, U-AF-250).
* `mesin/gerbang.py`: Konsolidasi gerbang kelulusan draf (segar + indera per janji + paham ≥8 + balas ≥6 + gerbang tema/rumus) (§1A, U-AF-236, U-AF-259).
* `mesin/breakout.py`, `mesin/juri_ingatan.py`, `mesin/qc_saja.py`: Modul hitung peluang breakout logistik (U-AF-128), juri tetangga pasar (gagal uji LOO, U-AF-236), dan alat QC manual untuk draf revisi (U-AF-055).
* `mesin/konteks.py`: Penyusun blok konteks waktu WIB, kalender event, memori timeline persona, penarik radar segar (`segarkan_radar()`), dan saringan topik sensitif (§24, K-33, K-34, U-AF-086).
* `mesin/posting.py`, `mesin/posting_terjadwal.py`: Penerbit post langsung via API (mendukung `topic_tag` & update memori) dan pengelola antrean workflow n8n `SEKAR posting terjadwal` (`antre`/`lihat`/`lihat_json`/`batal`/`log`; menolak antre jika belum ada file benchmark jam sama) (§1A, §22, §24, U-AF-052, U-AF-225, U-AF-226, U-AF-265).
* `mesin/balas_otomatis.py`: Pengelola pemasangan (`pasang`) dan penarik log (`log`) workflow n8n `SEKAR balas komentar otomatis` (anti-pola, anti-dobel, seed cap) (U-AF-222, U-AF-230, U-AF-231, U-AF-245).
* `mesin/pantau_awal.py`, `mesin/cek_metrik.py`: Pencatat kurva metrik menit-menit awal post (`pantau_awal.py log`) dan penarik insight/balasan semua post aktif ke `metrik_terakhir.json` (§1A, U-AF-058, U-AF-237).
* `mesin/siklus_data.py`: Orkestrator deterministik tiap siklus (jalankan `cek_metrik`, tarik radar, `antrean_360`, `indeks_niche`, `lab_harian`, `kw_evolusi`, `pilih_breakout`, `biaya`, `kartu_tren`, `tipologi_jam`, `kalibrasi_dosis`, backup malam) (§34, U-AF-216, U-AF-221).
* `mesin/cek_kesehatan.py`, `mesin/jadwal_acak.py`, `mesin/janji.py`: Pemeriksa kesehatan sistem per tanggal (§1A, U-AF-225, U-AF-250), penghitung jeda waktu acak manusia (U-AF-075), dan pelacak daftar janji/tugas bertenggat (U-AF-259).
* `mesin/wa_ss.py`, `mesin/wa_ss2.py`, `mesin/wa_ss_mac.py`, `mesin/gen_wa_aset.py`: Generator screenshot WhatsApp rekaan (AU). `wa_ss2.py` memakai tampilan iOS 26 dark mode dengan identitas tetap `"Suamiku Sixpack 🤲"`; `wa_ss_mac.py` merender via Chrome Mac agar mendapat font SF Pro & Apple Emoji asli (§24, U-AF-197..U-AF-206).
* `mesin/slot/*`: Berkas teks draf dan konfigurasi slot post (mis. `slot_dryrun.json`, `teks_D_chiki.txt`, `teks_G_josjis.txt`, `teks_H_*.txt`, `teks_S6_stw.txt`, `ramping_4nov_*.txt`).

**C. Folder `riset/` & `radar/` & `tren/` (Riset, Pelabelan, Latih Juri, Panen):**
* `radar/tarik.py`, `tren/riset3.py`, `tren/tren_db.json`: Penarik `terbaru.json` dari VPS (§24) dan skrip benchmark tren 3 model awal (§18, §21).
* `riset/pilih_breakout.py`, `riset/bedah_komentar.py`, `riset/bedah_komentar2.py`: Pemilih post dengan laju & rasio balasan tertinggi dari `radar_raw` serta pembedah kolom komentar dengan RT utuh (§28, K-29, U-AF-225).
* `riset/lab_harian.py`, `riset/biaya.py`, `riset/hasil_sekar_sync.py`: Pengisi DB `lab.sqlite` (§29), penghitung biaya token USD/Rp dari `pemakaian.jsonl` (§30), dan penyinkron otomatis metrik post Sekar (termasuk `angka_arsip.jsonl`) (U-AF-265, U-AF-266).
* `riset/niche_aksi.py`, `riset/niche_stat.py`, `riset/indeks_niche.py`, `riset/kw_evolusi.py`: Pelabel 833+ post dengan RT untuk menghitung *lift* pemicu like/balas/repost/share per niche, pengarsip permanen `raw_*.jsonl` VPS ke `data/radar_raw/`, dan pengubah dinamis 8 slot kata kunci tren di VPS (§31, U-AF-104, U-AF-225).
* `riset/kalibrasi_dosis.py`, `riset/uji_argon.py`, `riset/uji_buta_dosis.py`, `riset/kalibrasi_wane.py`, `riset/uji_indera.py`, `riset/skor_draf.py`, `riset/uji_gerbang.py`, `riset/kalibrasi_juri.py`: Rangkaian skrip validasi *out-of-sample*, uji buta draf vs post nyata, kalibrasi selera Wane, dan kalibrasi ambang juri indera per janji emosi (U-AF-105, U-AF-127, U-AF-131, U-AF-132, U-AF-134, U-AF-234, U-AF-236, U-AF-259).
* `riset/breakout_label.py`, `riset/breakout_model.py`, `riset/pola_fresh.py`: Pelabel intensitas & pelatih model regresi logistik P(breakout) (AUC 0,80) serta pengekstrak pola segar inkremental (U-AF-128, U-AF-152).
* `riset/kamus_tren.py`, `riset/kartu_tren.py`, `riset/kekuatan_tren.py`, `riset/uji_kekuatan_tren.py`: Pembedah istilah naik lintas platform, pembuat kartu tren aktif (dengan penjaga `kartu_segar.json`), dan pengukur kekuatan tren (like per akun vs R1 = 8.053♥/akun, minimal 3 akun, umur ≤3 hari) (U-AF-121, U-AF-221, U-AF-260, U-AF-264).
* `riset/jam_pasar.py`, `riset/tipologi_jam.py`, `riset/benchmark_jam_sama.py`: Analisis pasokan vs laju interaksi per jam, tipologi jam, dan pembuat benchmark pemenang di jam yang sama (±75 menit) sebelum menjadwalkan post (U-AF-108, U-AF-221, U-AF-224).
* `riset/beranda.py`, `riset/beranda_col.js`, `riset/beranda_tampung.py`, `riset/sosmed_col.js`, `riset/sosmed_simpan.py`, `riset/tampung_ambil.py`, `riset/js_panen.md`: Skrip kolektor JS dan pemroses panen beranda Threads serta lintas platform (IG/TikTok/FB) melalui lompatan hash URL ke webhook n8n `/healthz` / penampung (U-AF-106, U-AF-122, U-AF-235, U-AF-255, U-AF-257).
* `riset/antrean_360.py`, `riset/bedah_breakout_360.py`, `riset/bedah_kompilasi_threads.py`: Penyusun antrean dan pembedah 360° post breakout (teks, balasan, utas 2, *delivery visual*, sejarah format) serta pembedah kompilasi agregator IG `@dagelan` (U-AF-186, U-AF-216, U-AF-219).
* `riset/nimbrung_kandidat.py`: Pencari kandidat post segar untuk dinimbrungi tiap siklus (U-AF-235).
* `riset/ukur_ulang.py`, `riset/ukur_mac.py`: Pengukur ulang metrik final post pasar via VM Mac dengan saringan salah-baca (kembar/waktu beda/views mustahil) (§1A, U-AF-236, U-AF-242, U-AF-245).
* `riset/panel_mac.js`, `riset/panel.py`, `riset/label_panel.py`: Pemantau 42→99 akun panel mirip Sekar (tanpa follow) untuk menilai performa post secara relatif terhadap median akunnya sendiri (§1A, U-AF-251, U-AF-258, U-AF-259).
* `riset/label_rt.py`, `riset/latih_juri.py`, `riset/latih_juri_relatif.py`: Pelabel RT pasar menggunakan Batch API Opus (−50%, dilabel 2× ambil median) dan pelatih model juri pasar/relatif tiap malam (§1A, U-AF-236, U-AF-243, U-AF-251).
* `riset/peta_tema.py`, `riset/rotasi_tema.py`, `riset/uji_rumus.py`: Pemeta 24 tema besar (usia × luka inti), pengatur rotasi tema yang belum dicoba, dan penguji buta rumus supply konten (`impossible`, `langsung_paham`, `relate`) (§1A, U-AF-250, U-AF-258, U-AF-259).
* `riset/papan_skor.py`, `riset/penjaga_input.py`, `riset/panduan_gemini.py`: Pembuat laporan progres harian (`papan_skor.md`), pemeriksa 37 cek kelayakan isi di awal/akhir siklus, dan pembuat `kreana/PANDUAN_GEMINI_KREANA.md` (+PDF) setiap malam (U-AF-259, U-AF-262, U-AF-263, U-AF-265).
* `riset/sintesis_brand.py`, `riset/sintesis_afiliasi.py`, `riset/afiliasi_radar.py`: Skrip sintesis branding 4 lapis (§32) dan benchmark 121 referensi afiliasi (§33, U-AF-091).

**D. Folder `legal/`, `aset/`, `n8n/`:**
* `legal/APP_REVIEW_META.md`, `legal/petunjuk_peninjau.txt`, `legal/screencast/*`: Paket dokumen dan video screencast untuk pengajuan App Review Meta (§25, §27).
* `aset/sekar_pp_final.jpg`, `aset/wall.png`, `aset/pp_suami.png`: Foto profil Sekar (iPhone XR bekas, setengah wajah) dan aset visual tetap WA suami (§21, U-AF-060, U-AF-198).
* `n8n/ids.json`, `n8n/dasbor/cfg.json`: Konfigurasi ID dan path privat webhook n8n (§22, §27).

---

### 3. Workflow n8n & Kredensial (Nama / ID Saja)

**Workflow n8n:**
1. **`SEKAR posting terjadwal`**: Cek tiap 5 menit untuk menerbitkan post dari antrean. Fitur utas 2 otomatis (±50–54 dtk) sudah dimatikan sejak 5 Nov malam (§1A, U-AF-225, U-AF-236, U-AF-250).
2. **`SEKAR balas komentar otomatis`** (konfigurasi di `data/lab/balas_otomatis.json`): Jalan tiap 20 menit pukul 05.00–23.00 WIB, membalas komentar ≤48 jam, cek langsung ke API `GET /{komentar}/replies` sebelum balas (anti-dobel), Wait 4 detik, batas maksimal 30 balasan Sekar per post (`balas_cap.json`), menyertakan 6 balasan terakhir Sekar di post yang sama (anti-pola) (§1A, U-AF-222, U-AF-230, U-AF-231, U-AF-245, U-AF-254).
3. **`SEKAR pantau awal`**: Jalan tiap 10 menit untuk mencatat metrik awal post baru → `pantau_awal.py log` (§1A, U-AF-237).
4. **`KREANA W8 Monitor Threads (Sekar)`** (ID: `Pi6H6UDLLkupBoyT`): Jalan tiap 30 menit + webhook manual untuk mengisi Data Table metrik & komentar (§1, §22).
5. **`KREANA W12 Radar Tren & Breakout Threads`** (ID: `KaLgFHe9tZx2Uhob`): Jalan tiap 2 jam di menit `:40`, membaca `~/radar/terbaru.json` via SSH ke Data Table `af_radar` (§24).
6. **`PENAMPUNG sosmed`** (ID: `ZMNUpknFzcpTGjRS`): Webhook penampung data panen beranda & lintas platform (IG/TikTok/FB) dari browser Chrome (§31, U-AF-122, U-AF-255).
7. **Dasbor Internal App Review** (ID: `z7lZ04qmCcHUXSSz`): Aktif selama proses App Review Meta (tab Posts & Publish, Replies, Insights, Keyword search, Mentions) (§27).
8. **`KREANA Legal…`** (ID: `ZdnHZXq0ctxMaWLd`): Menyajikan halaman kebijakan privasi, ketentuan, hapus data, serta callback deauth/delete Meta (§6, §25).
9. **`WA Kayla Putri (Fonnte x Gemini)`** (ID: `lDbsS1HeyJDLmlut`): Workflow lama tempat mengambil acuan prompt gaya ketik Gen Z (§16).
10. **Workflow `SEMENTARA`**: Dibuat & dihapus dinamis via API oleh skrip di `~/nobar/alat/` (termasuk `GqDJb92HDLUtLwwL` yang sudah dihapus) (§0.6, §7, §27).

**Kredensial n8n:**
* `"Threads alurfilm (KREANA)"` · ID: `Q6mJQWS0qQRX6ub9` (Query Auth `access_token`, token 60 hari) (§6).
* `"Threads OAuth2 KREANA Autopost (login dasbor)"` · ID: `M92uABO0Q4wFzokT` (OAuth2 untuk dasbor review Meta) (§27).
* `"Instagram alurfilm (KREANA)"`: Sempat disiapkan (Query Auth), belum disimpan karena terkendala portofolio Huit (§6, §8).
* **SSH VPS**: ID `8lIGsPIBGmiuxnPl` (untuk akses ke `srv1958879`) (§6).
* `"Anthropic Wane"` · ID: `R2jPHzgomWeVEVIU` (Kredensial utama Claude Opus 5.5; sempat habis lalu diisi ulang dan dipakai kembali sejak 5 Nov malam) (§1A, §6, U-AF-118, U-AF-249).
* `"Anthropic Wane 2"` · ID: `nfRR1oFk0wLBqS9K` (Sempat dipakai 2–5 Nov, dihentikan saat mendekati limit $94,53/$100) (§1A, U-AF-118, U-AF-249, U-AF-259).
* `"OpenAI Wane"`: Untuk model `gpt-6-astra` (§6, §30).
* **Vertex AI / GCP (Purmonda)**: ID `Vbn15IxvGfiBql4e` (project `tonal-asset-445017-m5` / `projects/195244463147` — sempat 403 billing; kredensial NOBAR Purmonda dilarang dipakai untuk proyek ini) (§1A, §6, §25, U-AF-127).
* `"Vertex Cahyono (n8n-nobar-vertex)"`: Project `193264507063` — terkena blokir 403 *terms of use* (§13 U-AF-113, U-AF-127, U-AF-176).
* **Vertex Ujang**: Project `nobar-vertex-ujang` (`argon_u`, `flash_u` — aktif) (U-AF-176).
* **Vertex Pembaca Video (Frank)**: Project `nobar-pembaca-video-513603` (`argon_f` — aktif dan dipakai penulis gabungan) (U-AF-176, U-AF-259).
* `"Vertex Frank (nobar-dashboard-vertex)"`: Project `project-ed252721…` (billing belum aktif) & **Vertex Rika** (tidak dipakai atas instruksi Wane) (U-AF-176, U-AF-259).

---

### 4. Database, Tabel, dan File Data

* **SQLite Lokal (`data/lab/lab.sqlite`):**
  * `radar`: Semua post hasil scan radar VPS, sapuan beranda publik, dan beranda Sekar (`kat='beranda'`) (§29, U-AF-106).
  * `komentar`: Kolom komentar teratas yang dipanen (§29).
  * `tulisan`: Catatan setiap post/komentar Sekar berisi skor prediksi (resep, ai_max, pengen_balas/like/repost/share, keutuhan RUB, dosis) vs metrik nyata (§29).
  * `evaluasi`: Ringkasan kalibrasi harian (§29).
  * `niche_harian`: Statistik harian per scan/kata kunci/kategori (`n`, `n_segar≤24j`, `med_like`, `med_like_segar`, `tot_like_segar`, `tot_rep_segar`) (§31).
  * `sosmed`: Hasil panen lintas platform (Instagram, TikTok, Facebook) termasuk jenis `*_politik` sebagai data (U-AF-122, U-AF-125, U-AF-167).
  * `ukur_buang`: Catatan hasil ukur ulang Mac yang dibuang oleh saringan salah-baca (U-AF-249).
  * `tema_post`: Label penugasan post ke 24 tema besar beserta skor `tren`, `langsung_paham`, `relate`, `impossible` (0–10), dan `sumber` (`ukur`/`panel`/`beranda`/`sekar`) (U-AF-250, U-AF-258).
* **n8n Data Tables:**
  * `af_post_metrik`, `af_komentar`, `af_akun_metrik`, `af_memori_persona` (diisi oleh W8 Monitor) (§1, §22).
  * `af_radar` (diisi oleh W12 Radar tiap 2 jam) (§24).
* *(Catatan: Tabel rancangan awal di §10 seperti `personas, topics, products, drafts...` digantikan dalam implementasi nyata oleh kombinasi `lab.sqlite`, n8n Data Tables, dan file JSON/JSONL di bawah).*
* **File Data Utama (`data/`):**
  * `data/post_log.jsonl`, `data/metrik_terakhir.json`, `data/lab/hasil_sekar.json`, `data/lab/angka_arsip.jsonl`, `data/lab/nimbrung_log.jsonl`: Log seluruh post/balasan terbit, snapshot metrik API, dan rekam metrik sebelum post diarsipkan (§22, U-AF-058, U-AF-235, U-AF-265, U-AF-266).
  * `data/memori_P1_relasi.json`, `data/kalender_event.json`, `data/persona/sekar_wa_tetap.json`: Fakta cerita/timeline Sekar, kalender event, dan identitas tetap WA (`Suamiku Sixpack 🤲`) (§24, U-AF-201).
  * `data/radar_terbaru.json`, `data/radar_raw/raw_*.jsonl`, `data/beranda/YYYY-MM-DD.jsonl`: Salinan radar lokal, arsip permanen raw VPS, dan hasil panen beranda (§24, §31, U-AF-116).
  * `data/lab/pemakaian.jsonl`, `data/lab/fallback_opus.log`: Log pemakaian token LLM & log fallback Opus→Argon (§30, U-AF-118).
  * `data/lab/label_niche.jsonl`, `data/lab/niche_stat.json`, `data/lab/tren_niche.json`, `data/lab/kw_log.jsonl`, `data/lab/kalibrasi.jsonl`, `data/lab/kalibrasi_terakhir.json`: Data pelabelan RT per niche, lift statistik, tren niche, evolusi kata kunci, dan hasil validasi Spearman (§31, U-AF-105).
  * `data/lab/balas_otomatis.json`, `data/lab/balas_cap_seed.json`, `data/lab/balas_cap.json`, `data/lab/balas_duplikat.json`, `data/lab/balas_otomatis_terbit_audit.json`: Konfigurasi, batas 30 balasan/post, dan audit workflow balas otomatis (U-AF-222, U-AF-230, U-AF-231, U-AF-254).
  * `data/lab/breakout_360/antrean.json`, `data/benchmark/breakout_360/*.md`, `data/tren/kartu/*.json`, `data/lab/kartu_segar.json`: Antrean & hasil bedah 360° post breakout serta kartu tren lintas platform (U-AF-216, U-AF-221, U-AF-264).
  * `data/benchmark/*`: Pustaka pengetahuan penulis & juri (`riset_threads_360.md`, `riset_genz_360.md`, `riset_ibumuda_360.md`, `segmen_ringkas.md`, `kamus_humor.md`, `kamus_tren.json|.md`, `sejarah_tren.md`, `bedah_komentar_rt.md`, `mekanisme_aksi.md`, `niche_aksi.md`, `profil_breakout.md`, `pola_fresh.md`, `momen_skop.md`, `jam_terbit.md`, `tipologi_jam.md`, `jam_sama_*.md`, `acuan_wane.md`, `bank_balasan.md`, `bedah_pasangan.md`, `cakupan.md`, `konteks_dunia/*.md`).
  * `data/referensi_afiliasi/*`: `global.md|json`, `indonesia.md|json`, `arketipe.md|json`, `radar.md`, `radar_label.jsonl`, `radar_stat.json`, `database.json` (R001–R121), `BENCHMARK.md` (§33).
  * `data/backup/*.tgz`: 3 arsip backup harian terakhir yang disinkronkan ke Mac `'Proyek Affiliasi/backup/'` (§34, U-AF-127).

---

### 5. Jadwal Cron & Siklus Otomatis

* **Cron VPS (`srv1958879`):**
  * `5 0,3,5,7,9,11,13,15,17,20,22 * * *` (UTC) = **11×/hari** pukul `07.05, 10.05, 12.05, 14.05, 16.05, 18.05, 20.05, 22.05, 00.05, 03.05, 05.05 WIB`: Menjalankan `scan.js` (TOP + RECENT + BERANDA_PUBLIK dengan `flock`) lalu `olah.py` (§1A, §24, U-AF-111). *(Catatan: cron `ukur.js` 08.35 & 21.35 WIB di VPS sudah dicabut sejak 5 Nov dini hari karena memicu blokir IP, U-AF-241).*
* **Jadwal Interval n8n:**
  * Tiap **5 menit**: `SEKAR posting terjadwal` (§1A).
  * Tiap **10 menit**: `SEKAR pantau awal` (§1A).
  * Tiap **20 menit** (pukul 05.00–23.00 WIB): `SEKAR balas komentar otomatis` (§1A, U-AF-222).
  * Tiap **30 menit**: `KREANA W8 Monitor Threads (Sekar)` (§1, §22).
  * Tiap **2 jam** (menit `:40`): `KREANA W12 Radar Tren & Breakout Threads` (§24).
* **4 Siklus Harian Claude (terjadwal di muka s/d 7 hari ke depan via `send_later`):**
  * Setiap siklus **wajib diawali dan diakhiri** dengan `riset/penjaga_input.py` (37 cek kelayakan isi), membaca `PRINSIP_KERJA.md`, menjalankan `mesin/cek_kesehatan.py`, `riset/papan_skor.py`, dan menutup dengan menambal jadwal siklus 7 hari ke depan (§1A, U-AF-225, U-AF-259, U-AF-265).
  * **SIKLUS PAGI (±05.45 / 06.1x WIB):** Jalankan `siklus_data.py pagi` (`cek_metrik`, tarik radar, `indeks_niche`, `lab_harian`, `kw_evolusi`, `pilih_breakout`, `biaya`, `kalibrasi_dosis`, latih ulang `breakout_model`, `pola_fresh` inkremental, `kamus_tren`, `kartu_tren`, `tipologi_jam`, `jam_pasar`); verifikasi istilah baru via WebSearch; perbarui pantauan tren tetap (`penyadapan_polri_3nov.md`); panen beranda Threads via Mini PC (`beranda_col.js`); bedah 360° post breakout baru; jalankan `benchmark_jam_sama.py` lalu tulis & antrekan draf untuk 3 slot post hari itu (**Slot E ~09.11, Slot C ~15.12, Slot A ~20.03**, satu momen maks 1 post/hari) dari 3 penulis (Argon 24 + Opus 8 + Claude Sesi 8) melalui `gerbang.py` (§1A, §34, U-AF-161, U-AF-221, U-AF-233, U-AF-244, U-AF-259, U-AF-261).
  * **SIKLUS SIANG (±11.35–11.45 WIB):** Jalankan `siklus_data.py siang`; evaluasi +2 jam Slot E (jika gagal di bawah median jam sama → arsipkan via Chrome setelah catat ke `angka_arsip.jsonl`); jalankan ukur ulang pasar via VM Mac (`ukur_mac.py`, ≤75 post/siklus); bedah 360°; coba tulis ulang slot C/A bila pagi masih kosong; cari kandidat & kirim nimbrung di post ≤60 menit (§1A, U-AF-227, U-AF-230, U-AF-245, U-AF-266).
  * **SIKLUS SORE (±14.45–14.55 WIB):** Jalankan `siklus_data.py sore` (termasuk `kartu_tren`); terbitkan Slot C (~15.12) & jadwalkan evaluasi +2 jam; panen lintas platform via Mini PC (`sosmed_col.js`: IG, TikTok, FB memenuhi kuota harian); bedah 360°; nimbrung di post segar ≤60 menit (U-AF-108, U-AF-235, U-AF-246, U-AF-257).
  * **SIKLUS MALAM (±18.50–19.30 WIB):** Jalankan `siklus_data.py malam`; terbitkan Slot A (~20.03) & evaluasi +2 jam; ukur ulang pasar via VM Mac (≤75 post) & pantau panel akun (`panel_mac.js` + `panel.py`); jalankan rantai latih malam (`ambil_batch` Opus → `label_panel.py` → `peta_tema.py label` → `latih_juri.py` & `latih_juri_relatif.py` → `uji_kekuatan_tren.py` → `kirim_batch`); perbarui `kreana/PANDUAN_GEMINI_KREANA.md` (+PDF); buat backup `.tgz` ke `data/backup/` & sinkron ke Mac; tulis `Proyek Affiliasi/papan_skor.md` di Mac dan kirim **1 laporan harian ringkas** ke Wane (§1A, §34, U-AF-243, U-AF-251, U-AF-258, U-AF-260, U-AF-262, U-AF-263).
  * **EVALUASI MINGGUAN (Minggu 20.37 WIB, pertama 8 Nov):** Langkah (0) `penjaga_input.py`; evaluasi prediksi vs nyata di `lab.sqlite`, uji rumus per janji emosi, uji ulang framework RT pada DB yang membesar, integrasi masukan non-darurat Wane ke bagian mesin yang sudah ada, cek syarat breakout konsisten (untuk menurunkan cap balasan dari 30 ke 10/post), evaluasi aturan putus penulis (10 Nov), dan jadwalkan evaluasi minggu berikutnya (§1A, §29, U-AF-081, U-AF-254, U-AF-259, U-AF-265).

---

### 6. Model AI yang Dipakai, Peran, dan Biaya

* **Claude Opus 5.5 (`opus` via API Anthropic & Batch API):**
  * *Peran:* Penulis draf (8 draf/slot di `tulis_ramping.py`), Juri tunggal gerbang (`indera.py`, `gerbang.py`, `tema.py`, tervalidasi AUC 0,72), QC RUB (`framework_rub.txt`), pembedah 360° & komentar (`bedah_breakout_360.py`, `bedah_komentar2.py`), pelabel RT/niche/intensitas/tema/panel (`niche_aksi.py`, `breakout_label.py`, `peta_tema.py`, `label_panel.py`), pembuat balasan komentar otomatis di n8n, serta pelabel pasar via **Batch API** (`label_rt.py`, dilabel 2×).
  * *Biaya:* Estimasi API reguler ±$5 input / $25 output per 1 juta token (pemakaian 2 Nov mencapai ±$43 saat belum pakai cache/batch; riset awal 761 post ±$8). Dengan **Batch API (diskon −50%)** dan **Prompt Caching otomatis** di `llm_n8n.py` (untuk system prompt >3.000 karakter), total biaya seluruh mesin turun menjadi **±US$11/hari** (Batch label ±Rp200 rb/hari) (§1A, §3, U-AF-118, U-AF-241, U-AF-259, U-AF-261).
* **Claude Sesi (`SESI` - kontainer sesi aktif):**
  * *Peran:* Penulis ke-3 (8 draf/slot dari `brief_sesi.txt`) mulai 6 Nov malam. Tidak dipakai menjuri agar alat ukur konsisten dan bebas bias menilai tulisan sendiri.
  * *Biaya:* Menggunakan kuota langganan Claude Wane (Rp0 tambahan API) (U-AF-261).
* **Claude Sonnet (`sonnet` via rute Opus):**
  * *Peran:* Cadangan (*fallback*) di `bedah_breakout_360.py` (U-AF-225).
* **Gemini 4 Argon (`argon_f` di GCP Frank PV & `argon_u` di GCP Ujang):**
  * *Peran:* Penulis gabungan utama bersama Opus pada 7–9 Nov (24 draf/slot via `argon_f`), cadangan otomatis bila kredit Opus habis (`argon_u`), serta pernah diuji sebagai juri (lambat 66–190 dtk/panggilan).
  * *Biaya:* Ditanggung saldo/billing GCP proyek Vertex terkait (Purmonda 403 billing & dilarang dipakai; Cahyono 403 *policy block*) (§1A, §25, U-AF-113, U-AF-118, U-AF-127, U-AF-176, U-AF-259).
* **Gemini 3.8 Flash (`flash_u` di GCP Ujang / `flash`):**
  * *Peran:* Pelabel buta riset awal 766 post (§3, §7) dan disiapkan untuk membedah video review produk TikTok/Shopee (U-AF-099, U-AF-176).
* **GPT-6 Astra (`astra` via OpenAI / OpenRouter):**
  * *Peran:* Pembuat kandidat foto profil Sekar (`image_generation`), penulis kedua, pembedah pendamping di `bedah_komentar2.py`, dan juri buta kedua di `tulis_v2.py` (fungsi juri Astra **dimatikan** sejak 2 Nov 22.40 untuk penghematan, U-AF-153).
  * *Biaya:* $10/1jt token input, $1/1jt input ter-cache, $50/1jt token output. Tagihan nyata 31 Okt–1 Nov = $58,71 (≈Rp1,07 juta); tanggal 2 Nov = $33,42 (≈Rp606 rb untuk 439 panggilan `tulis_v2`) (§21, §30, U-AF-153, U-AF-161).

---

### 7. Akun Platform & Status

* **Threads `@alurfilm` (Persona P1: Sekar Ayu Pramesti):**
  * *ID Threads:* `29076925001973662` (§5).
  * *Status:* **LIVE** sejak 1 Nov 07.46 WIB; pengikut **1.914** (per 4–5 Nov, dari patokan awal 1.924); centang biru, badge IG disembunyikan; 1 post breakout besar (`R1` dr Gia: 311K views / 11,9K♥ / 220 balasan); post `R1` disematkan (*pinned*); post lama yang gagal telah diarsipkan (§1A, §1, §21, U-AF-208, U-AF-227).
  * *Bio saat ini:* `"ibunya kinan (3) · istri montir · admin olshop dr rumah / sleman. kipas cuma satu, token sering telat / nulis yg kejadian di rumah, kalian yg nasehatin 🫶"` (keterangan affiliate dilepas sementara karena afiliasi ditunda sampai breakout konsisten) (U-AF-082, U-AF-091, U-AF-210).
  * *API & Login:* Terhubung ke n8n (`Threads alurfilm (KREANA)`) dan login aktif di Chrome Mini PC Lenovo & Chrome Mac (§1A, §6, U-AF-256).
* **2 Akun Persona Threads Lainnya (P2: Bayu Aji Nugroho - keuangan; P3: Mbak Tari / Lestari Wulandari - dapur):**
  * *Status:* **Belum dibuat / ditunda**. Berdasarkan peta jalan bisnis Wane (5 Nov malam), *cloning* ke persona lain baru dilakukan di Tahap 5 setelah Sekar breakout konsisten, termonetisasi affiliate, dan HPP/margin profit jelas (§1, §5, §15, U-AF-253).
* **Instagram `@alurfilm` (Account ID: `17841408148941574`):**
  * *Status:* 21,6 rb pengikut (eks akun recap film). Foto profil sudah diganti memakai foto Sekar (`sekar_pp_final.jpg`). Sudah diterima sebagai IG Tester di app Meta, tetapi **API belum tersambung** karena macet saat menambahkan `@alurfilm` ke aset portofolio bisnis Huit International. Login aktif di Chrome Mac & Mini PC untuk panen riset & pelatihan ulang Explore (follow akun tren/ibu muda) (§1, §2.9, §6, §8, U-AF-060, U-AF-123, U-AF-256).
* **TikTok (Akun calon TikTok Sekar):**
  * *Status:* **Login aktif** di Chrome Mac (sejak 2 Nov via QR) dan Mini PC Lenovo (6 Nov). Dipakai untuk memanen caption dan ratusan komentar video (`__tkc`); tampilan/branding akun belum diubah atas instruksi Wane (U-AF-124, U-AF-256).
* **Facebook (Akun FB pribadi Wane):**
  * *Status:* **Login aktif** di Chrome Mac & Mini PC Lenovo. Sudah bergabung ke 6 grup besar ibu/MPASI/jual-beli Jogja-Sleman; dipakai khusus untuk memanen sinyal permintaan & kecemasan belanja ibu-ibu (U-AF-125, U-AF-126, U-AF-127, U-AF-256).
* **Shopee & Shopee Affiliate (`affiliate.shopee.co.id`, akun: Mukhlish Nur Ridwan / `mukhlishnurridwan`):**
  * *Status:* **Disetujui & Aktif**, login tersimpan di Chrome VPS dan Chrome Mac (§1, §6, §22, U-AF-100).
  * *Kendala & Jalur Teknis:* (1) Banner merah **"lengkapi informasi pembayaran dan pajak"** masih ada (wajib diisi Wane agar komisi bisa cair); (2) **Open API ditolak resmi** oleh Shopee (error 10035 / DM `@shopee_affiliatesid`: belum tersedia untuk KOL) dan navigasi otomatis memicu CAPTCHA anti-bot → jalur permanen adalah **Jalur B (Manual via noVNC/Mac)**: membuat *Custom Link* (Link Khusus dengan 5 Tag/Sub ID: `Tag1=rubrik, Tag2=episode, Tag3=posisi, Tag4=YYMMDD`) dan membaca Laporan Klik/Pesanan secara manual setelah Sekar mencapai tahap afiliasi (§1, §6, §22, U-AF-096..U-AF-101, U-AF-110).
* **Meta App `KREANA Autopost` & Portofolio Bisnis:**
  * *ID:* Meta App ID `28941350465484857` · Threads App ID `1127950113547996` · Mode Development · di bawah portofolio bisnis terverifikasi **Huit International** (PT HUIT Makmur Abadi, `business_id` `1533278985012981`), Tech Provider aktif (§6, §26, §27).
  * *Status App Review:* **TERKIRIM / Sedang ditinjau** sejak 1 Nov 17.56 WIB (Submission ID: `28947672104852693`, estimasi Meta ≤20 hari) untuk 6 izin Threads (`threads_basic`, `threads_content_publish`, `threads_read_replies`, `threads_manage_insights`, `threads_keyword_search`, `threads_manage_mentions`) + `public_profile`. Selama belum disetujui, `keyword_search` hanya mengembalikan post milik sendiri dan tidak bisa membalas post orang lain via API (§6, §24, §26, §27).

---

### 8. Alur Data Ujung-ke-Ujung: BACA → BEDAH → TULIS → QC → POST → NIMBRUNG → BALAS → UKUR

1. **BACA (Pengumpulan Data Pasar & Tren):**
   * **Radar VPS (`scan.js` → `olah.py`):** Jalan 11×/hari memindai 30+ kata kunci (22 inti + slot tren hasil `kw_evolusi.py` + kata kait viral/gen alpha) pada tab TOP, RECENT, dan sapuan `BERANDA_PUBLIK`. File `raw_*.jsonl` ditarik ke arsip permanen lokal `data/radar_raw/` oleh `indeks_niche.py` dan dimasukkan ke tabel `radar` di `lab.sqlite` oleh `lab_harian.py` (§1A, §24, §31, U-AF-108, U-AF-216, U-AF-225).
   * **Panen Beranda & Lintas Platform (Mini PC Lenovo):** Tiap siklus, Chrome di Mini PC memanen beranda For You `@alurfilm` (`beranda_col.js` → webhook n8n `PENAMPUNG sosmed` → `beranda_tampung.py` → `data/beranda/*.jsonl` & `lab.sqlite`) serta caption/komentar IG, TikTok, dan grup FB (`sosmed_col.js` → `tampung_ambil.py` → `sosmed_simpan.py` → tabel `sosmed`). Termasuk post politik/sensitif yang ditandai khusus sebagai data emosi kolektif (§28.6, U-AF-106, U-AF-122, U-AF-235, U-AF-255, U-AF-257).
   * **Panel Akun & Ukur Pasar (VM Mac):** Tiap siang & malam, Playwright tanpa login (`ukur_mac.js` + `ukur_mac.py` dan `panel_mac.js` + `panel.py`) mengukur metrik matang/final post pasar dan 99 akun sekelas Sekar ke database (§1A, U-AF-242, U-AF-251, U-AF-259).

2. **BEDAH (Ekstraksi Pola, Tema, Tren, dan Benchmark Jam):**
   * **Kamus & Kartu Tren (`kamus_tren.py`, `kartu_tren.py`, `kekuatan_tren.py`):** Mengekstrak istilah naik & tren lintas platform, memverifikasi sejarah/konteksnya (`konteks_dunia/*.md`), menjaga kesegaran (minimal 5/10 tren berumur ≤72 jam via `kartu_segar.json`), dan menghitung skor kekuatan tren (`like per akun vs R1 = 8.053♥/akun`, syarat ≥3 akun, umur ≤3 hari) (U-AF-121, U-AF-221, U-AF-260, U-AF-264).
   * **Bedah Breakout 360° (`antrean_360.py` → `bedah_breakout_360.py`):** Post non-politik yang meledak (≥1K like atau ≥150 like/jam) diambil bersama kolom balasannya via Chrome, lalu dibedah Opus dengan *Ridwan's Theory* utuh (mencakup *delivery visual*, sejarah format, pola `[BARU]`, dan cara adaptasi Sekar) ke `data/benchmark/breakout_360/*.md` (U-AF-216, U-AF-219).
   * **Pelabelan RT, Peta 24 Tema & Pasangan (`label_rt.py`, `label_panel.py`, `peta_tema.py`, `rotasi_tema.py`):** Malam hari, Batch Opus melabeli post pasar & panel dengan skema RT utuh dan memetakannya ke 24 tema besar (usia × luka inti) serta 8 dimensi (`gong`, `novelty`, `arousal`, `kerasa_asli`, `pengen_balas`, `mewakili`, `impossible`, `langsung_paham`) (§1A, U-AF-243, U-AF-250, U-AF-258).
   * **Benchmark Jam Sama (`benchmark_jam_sama.py`):** Sebelum menulis untuk satu slot jam, mesin membedah post pemenang di jendela jam yang sama (±75 menit) dan menyimpannya ke `data/benchmark/jam_sama_<slot>.md` (U-AF-224, U-AF-226).

3. **TULIS (Generasi Draf Multi-Penulis):**
   * `mesin/tulis_ramping.py` menyusun prompt berisi: *Ridwan's Theory* adaptasi utuh (`framework_rub.txt`), waktu/psikologi jam (`tipologi_jam.md`, `jam_sama_*.md`), kartu tren segar & kekuatannya, pola bedah 360° ≤48 jam terakhir, racikan statistik `niche_aksi.md`, peta & rotasi tema, serta aturan suara anonim (tidak terkunci biodata rumah, langsung dimengerti di baris pertama tanpa pembuka *"lagi rame X"*, satu momen maks 1 post/hari, tanpa utas 2) (§1A, U-AF-172, U-AF-216, U-AF-232, U-AF-233, U-AF-250).
   * Tiga penulis menghasilkan total **40 draf per slot**: **Argon (`argon_f`) 24 draf + Opus API 8 draf + Claude Sesi 8 draf** (U-AF-259, U-AF-261).
   * *(Jika format tren menuntut bukti visual chat AU, screenshot dibuat via `wa_ss2.py` + dirender di Chrome Mac via `wa_ss_mac.py` dengan kontak tetap `"Suamiku Sixpack 🤲"`, U-AF-201, U-AF-202, U-AF-205).*

4. **QC / GERBANG (`mesin/gerbang.py`):**
   * Semua draf disaring secara berurutan oleh juri **Opus API** (independen dari penulis Argon/Sesi):
     1. **Cek Kebaruan (`kebaruan.py`):** Novelty leksikal terhadap korpus radar/sosmed + cek klise sudut via Opus (wajib **segar / klise ≤4**) (§1A, U-AF-151).
     2. **Juri Panca Indera (`indera.py`):** Menjalankan protokol rantai RT utuh, menilai rasa 1 detik, gong, stakes, pemicu balasan, dan kecepatan paham pembaca umum. Syarat: **langsung paham ≥8**, **pemicu balas ≥6**, dan **skor indera memenuhi ambang per janji emosi** (`kalibrasi_juri.py` / `indera_per_janji`) (§1A, U-AF-170, U-AF-234, U-AF-259).
     3. **Gerbang Rumus & Tema (`tema.py`):** Memeriksa syarat rumus per janji emosi (mis. **`impossible ≥6`** untuk janji haru/kepo/menang/tawa) serta membandingkan **dosis 8 dimensi** draf terhadap juara tema dan juara janji emosi di `tema_post` (§1A, U-AF-250, U-AF-259).
   * Jika **0 draf lolos**, slot dibiarkan **KOSONG** (dilarang memaksa post yang tidak lolos gerbang) (U-AF-195, U-AF-227).

5. **POST (Penjadwalan & Penerbitan):**
   * Draf pemenang dimasukkan ke antrean melalui `posting_terjadwal.py antre <file> "<tgl jam>" <tag> <label>` (skrip menolak jika file `jam_sama_*.md` belum ada; tag default `'Ibu Rumah Tangga'` kecuali menunggangi tren spesifik maka wajib memakai tag tren tersebut) (§1A, U-AF-168, U-AF-226).
   * Workflow n8n **`SEKAR posting terjadwal`** memeriksa antrean tiap 5 menit dan menerbitkan post via API Threads (`threads_content_publish`) tanpa membutuhkan Mac/sesi aktif, lalu dicatat ke `post_log.jsonl` dan memori timeline (§1A, §24, U-AF-225).

6. **NIMBRUNG (Komentar Keluar ke Post Orang Lain):**
   * Tiap siklus, `riset/nimbrung_kandidat.py` + panen beranda mencari post non-politik yang baru terbit (**umur ≤60 menit, balasan <100**, sedang naik, dan **bukan post kutipan** agar tidak tertipu angka like post yang dikutip) (§1A, U-AF-173, U-AF-235, U-AF-238).
   * Draf komentar ditulis sebagai reaksi spontan pendek (≤12 kata, bahasa umum nasional, tanpa membawa cerita pribadi Sekar, atau menggunakan pola *literalisasi* istilah post induk) dan diuji lewat gerbang (`paham ≥7` & `lucu/like ≥7` / `kebaruan + indera`). Jika tidak ada draf lolos, tidak dikirim (§1A, U-AF-119, U-AF-120, U-AF-163, U-AF-189).
   * Karena API `keyword_search` / reply post publik masih menunggu App Review Meta, komentar dikirim melalui **Chrome (Mini PC / Mac)** menggunakan klik koordinat composer + `document.execCommand('insertText')` (setelah cek `document.activeElement`), diverifikasi lewat `GET /me/replies`, dan dicatat ke `nimbrung_log.jsonl` (§25, K-32, K-33, U-AF-223, U-AF-235).

7. **BALAS (Balas Komentar Masuk Otomatis):**
   * Workflow n8n **`SEKAR balas komentar otomatis`** berjalan tiap 20 menit (05.00–23.00 WIB) memeriksa komentar masuk pada post Sekar berumur ≤48 jam (§1A, U-AF-222).
   * **Saringan & Anti-Dobel:** Default diam untuk reaksi singkat/emoji/tawa <4 kata, akun jualan, atau penutup percakapan; hanya membalas pertanyaan, curhat, usul, atau lelucon konkret. Sebelum memanggil LLM, workflow mengecek `staticData.cap` (berhenti jika balasan Sekar di post itu sudah mencapai batas **30 balasan** di `balas_cap.json`) dan memanggil API `GET /{komentar}/replies` untuk memastikan belum ada balasan dari `@alurfilm` (U-AF-226, U-AF-230, U-AF-231, U-AF-254).
   * **Generasi & Kirim:** Opus menulis 1 balasan per putaran dengan aturan **mirroring nada** (nanya/bingung → jelaskan hangat tanpa melawak; curhat → validasi; bercanda → baru boleh lucu), membaca `bank_balasan.md` + **6 balasan terakhir Sekar di post yang sama** (aturan **ANTI-POLA** agar pembuka tidak berulang). Komentar yang menanyakan *"ini AI/admin?"* atau sensitif ditahan untuk manusia (aturan wajib jujur bila ditanya). Log ditarik ke `post_log.jsonl` via `balas_otomatis.py log` (§0.5, §1A, U-AF-192, U-AF-222, U-AF-245).

8. **UKUR (Pemantauan, Evaluasi +2/+24 Jam, Arsip, dan Siklus Belajar):**
   * **Pantau Awal & Metrik Rutin:** Workflow n8n `SEKAR pantau awal` mencatat kurva views menit ke-10/30/60/120 (`pantau_awal.py log`), workflow W8 berjalan tiap 30 menit, dan `cek_metrik.py` + `hasil_sekar_sync.py` memperbarui angka seluruh post aktif di setiap siklus (§1A, §22, U-AF-237, U-AF-265).
   * **Evaluasi +2 Jam & Arsip Otomatis:** 2 jam setelah post terbit, metriknya dibandingkan dengan median pada `jam_sama_<slot>.md`. Jika gagal (di bawah median / interaksi mati), angka terakhirnya wajib disimpan dulu ke `data/lab/angka_arsip.jsonl`, lalu post **diarsipkan** via Chrome (bukan dihapus permanen: buka permalink → tunggu 4 dtk → klik *More options* → *Archive* → verifikasi di `threads.com/archive`) (§1A, U-AF-224, U-AF-227, U-AF-248, U-AF-259, U-AF-266).
   * **Kalibrasi & Latih Ulang Malam:** Setiap malam, `lab_harian.py` mempertemukan skor prediksi juri vs metrik nyata di tabel `tulisan`; hasil ukur pasar & panel akun dilabeli RT & tema (`label_rt.py`, `label_panel.py`, `peta_tema.py`) untuk melatih ulang `latih_juri.py` dan `latih_juri_relatif.py`, memperbarui `PANDUAN_GEMINI_KREANA.md`, memeriksa 37 cek `penjaga_input.py`, dan mencetak laporan ke `papan_skor.md` (§1A, §29, U-AF-243, U-AF-258..U-AF-266).
