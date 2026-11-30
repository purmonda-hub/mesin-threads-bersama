# Handover Sekar 19 Nov 2026 — yang baru sesudah U-AF-276 (13–19 Nov)

> Sumber: `docs/handover/09_2026-11-19_pagi/HANDOVER_KREANA_2026-11-19.txt`. Ringkasan dibuat Argon (19 Nov), lalu butir
> arsip (17 Nov 20.4x), angka S1 (1.137.432 tayangan / 46.595♥ / 1.355 balasan) dan breakout 2/3 dicek langsung ke teks.
> Angka lain = kutipan Argon dari dokumen; cek ke teks asli sebelum dipakai untuk keputusan.

## Yang diterapkan ke mesin nicho 19 Nov
- Arsip otomatis DIMATIKAN (Wane 17 Nov: Sekar & Tiwi tidak diarsip karena angka; hanya post yang dibatasi Threads).
  3 post nicho yang terlanjur diarsip 19 Nov 10.42–10.44 dibiarkan (seperti arsip lama Sekar: "biarin aja").
- Penulis post: minimal 2 dari 3 draf berpola KEJADIAN KONKRET + BENDA BUKTI + KUTIPAN ORANG KETIGA, panggung setor,
  adegan kerja + taruhan uang, makna diserahkan ke pembaca; daftar "terbukti kalah" (keluhan/tanya abstrak, "kalian…?",
  one-liner, cerita tuntas, gong bahasa daerah, anak kecil untuk sindiran dewasa).
- Gerbang kode: draf berpenutup "kalian…?" ditolak bila >= 2 dari 9 post terakhir sudah memakainya.
- Suara persona: huruf kecil tidak kaku lagi, emoji paling banyak satu bila pas (huruf kecil kaku & tanpa emoji = ciri mesin).
- Komentar (nimbrung): sudut umum, tanpa lensa persona eksplisit; pilih yang paling langsung dipahami.
- Buku kaizen: 10 poin baru bersumber "handover Sekar 19 Nov" (dugaan, kecuali aturan arsip = syarat).

## Belum diterapkan (perlu keputusan pemilik / tidak relevan)
- Follow akun niche untuk memperkaya kandidat nimbrung di beranda (Sekar: 0,68 → 3,24 kandidat segar per 100 post).
- Deteksi post yang dibatasi Threads (cek halaman 45 mnt–26 jam) sebagai satu-satunya alasan arsip.
- 6 slot Sekar (09.17/12.10/15.14/17.30/19.35/21.40); nicho memakai 5 slot mulai 20 Nov (keputusan pemilik 18 Nov).
  Sekar sendiri sedang menimbang turun ke 4 slot karena kanibalisasi (median 560 → 280).
- Infrastruktur Wane (n8n, GCP, App Review, mini PC, Tiwi): tidak berlaku untuk nicho.

## Ringkasan Argon
### (A) PERUBAHAN METODE MESIN (Bisa Ditiru Akun Lain)

1. **Jadwal, Jumlah Slot, & Jam Persisnya (§1A-14Nov, U-AF-278 / 14–15 Nov):**
   * Mulai 15 Nov naik menjadi **6 slot/hari**: **E** 09.17 (tenggat draf 08.45) · **S** 12.10 (tenggat 11.40) · **C** 15.14 (tenggat 14.45) · **K** 17.30 (tenggat 17.00) · **A** 19.35/19.36 (tenggat 19.05) · **M** 21.40 (tenggat 21.10).
   * Siklus mesin jalan 4× sehari: PAGI (±05.45), SIANG (±11.37), SORE (±14.47), MALAM (±18.52), ditambah Rantai Per Jam pukul 06.10–23.10 dan jaga malam 01.10 & 04.10 (§1A 19 Nov, §1A-14Nov).
   * *Catatan:* Ada wacana uji turun ke 4 slot/hari selama 3 hari karena indikasi kanibalisasi (median views turun 560→280), namun masih menunggu putusan Wane (§1A-18Nov 17 Nov 21.5x).

2. **Cara Memilih Draf, Dosis, Juri, Kalibrasi & Hasil Uji (§1A 19 Nov, §1A-18Nov, U-AF-278 s/d U-AF-287):**
   * **Riwayat Dosis v4 → v6:** Dosis v4 (gerbang mutlak) dipasang 14 Nov (AUC 0,88 di n=20), tetapi **dicabut 15 Nov** (U-AF-279) karena uji maju **0/4 benar** (presisi 0%, mendorong one-liner yang sepi). Diganti **dosis v6 relatif** (`riset/dosis_relatif.py`, juri subagen sesi buta meranking draf bersama 4 post menang + 4 kalah + 2 kontrol gagal; ρ=0,44).
   * **Kelemahan Dosis v6:** Pada 16–18 Nov, v6 terbukti tidak meramal (ρ thd like −0,16 lalu 0,06; 14/16 divonis LAYAK; terbalik di S4 ceker yang diramal sepi malah meledak, dan A5 mertua peringkat 2/32 malah 0♥) serta tidak stabil (draf M5 sama dinilai 34/46 lalu 15/48) → dijadwalkan kalibrasi Sabtu dengan metode 3× median (§1A-18Nov, 16 Nov 23.3x).
   * **`pilih_draf.py` MENGIKAT:** Sejak 18 Nov dini hari (§1A-18Nov 01.2x), `riset/pilih_draf.py` dipasang **MENGIKAT** di pintu antrean (berbasis bukti dalam-akun: post HARU 6/10 dapat ≥20♥ vs non-haru 1/27). Dosis v6 dijadikan diagnosis.
   * **Angka Hasil Uji (18–19 Nov):** Kumulatif 5 slot terjadi konflik: **`pemilih_draf` benar 1/5, sedangkan `dosis v6` benar 4/5** (Contoh: S1 dosis salah/pemilih benar; C1 pemilih salah; 19 Nov E4 pilihan pemilih GAGAL 1♥). Status per 19 Nov siang: menunggu keputusan Wane apakah dosis v6 dijadikan gerbang kedua (§1A 19 Nov).
   * **Syarat Mutlak Draf:** Wajib membawa `.rumus.json` (ceklis rumus utuh + `panggung_balas`), lolos `gerbang_moderasi.py`, `cek_slop.py`, dan `cek_kebaruan` (SAGA tema sama maks ≤1×/7 hari) (17 Nov 01.3x, U-AF-278).

3. **Aturan PERSONA FIKSI Lengkap (U-AF-282 / 16 Nov, Arahan Wane 15 Nov 23.11):**
   * Verbatim Wane: *"cerita persona karangan jelas sangat diperbolehkan, ingat, jangan amnesia, monitoring reguler"*.
   * Ditanam di `CLAUDE.md` aturan #5, `mesin/rumus_utuh.py` bagian BATAS (hash `51e0f5ec6b`), `PRINSIP_KERJA §0`, `arahan_wane #88`, serta mematikan aturan lama `tanpa_anekdot_persona` di `aturan_gugur` dan dipasang penjaga `R-PERSONA-FIKSI`.
   * Batas kejujuran tetap berlaku: fiksi persona untuk storytelling diperbolehkan, yang dilarang adalah hoaks/fakta berita karangan, testimoni produk palsu, dan saat ada pembaca nyata menawarkan/meminta bantuan fisik di kolom cerita fiksi (kasus S4 minta/tawar telur), mesin **dilarang ikut campur/mengarahkan**, ditolak halus tanpa janji, atau langsung dilewati (`komentar_lewati`) (17 Nov 11.5x & 13.2x).

4. **Aturan ARSIP Terbaru (§1A-18Nov, 17 Nov 01.3x, 19.5x, 20.4x, U-AF-284):**
   * Tanggal 17 Nov 01.3x sempat ditetapkan **Arsip v5** (Arsip Dini @+2j jika 0♥ & ≥80 views; Arsip ≥24j jika <1.000 views & <20♥).
   * **DIUBAH TOTAL pada 17 Nov 19.49 & 20.41:** Atas arahan Wane, akun kedua (Tiwi) **DAN akun utama (Sekar) TIDAK LAGI DIARSIP karena angka rendah**.
   * **Arsip Dini DIMATIKAN:** Tugas arsip dini (untuk slot C/K/A/M) dimatikan dan diganti menjadi **UKUR SAJA** (misal jam 21.40 & 23.45).
   * **Apa yang diarsip vs tidak:** Yang diarsip **HANYA post yang dibatasi/ditegur oleh Threads** (misal kena pembatasan 18+ / standar komunitas seperti post E 14 Nov). Post performa rendah dibiarkan tetap tayang. Post Sekar lama yang sudah telanjur masuk `/archive` sebelumnya tetap dibiarkan di arsip (Wane 20.45: *"biarin aja"*).

5. **Aturan Balas Komentar (§1A-14Nov, 17 Nov 11.5x, 18 Nov 17.3x, U-AF-278):**
   * Workflow n8n balas otomatis mati karena kredit API Opus dihentikan → pembalasan dipindah ke **RANTAI PER JAM (§2b)** menggunakan juri buta sesi dan dikirim lewat Chrome (`mesin/kirim_balasan_aksi.py`: wajib fokus polling, teks sama persis, konfirmasi regex `\bDiposting\b`).
   * Aturan isi: maks 30 balasan/post (default diam untuk komentar pendek/doa/ucapan), wajib cermin nada (mirroring), aturan batas emoji ditegakkan di `nimbrung_catat` (karena 13–17 Nov sempat melanggar 100%).
   * Komentar yang menawarkan/meminta bantuan nyata (kasus sedekah telur di post fiksi) wajib dilewati atau ditolak halus tanpa janji. Pertanyaan "ini AI/admin?" tidak dibalas mesin (ditandai untuk pemilik).

6. **Aturan Nimbrung (§1A 19 Nov, §1A-18Nov, §1A-14Nov, 15 Nov 19.0x, U-AF-278, U-AF-282):**
   * **Jumlah/hari:** Sekar wajib **≥8 nimbrung murni/24 jam** (1–2 per jam di rantai per jam; akun kedua ≥5/24 jam). Penghitung wajib memisahkan daftar putih jenis `'nimbrung'` murni dari `'balas_komentar'` (koreksi Auditor 16–18 Nov).
   * **Sumber Kandidat (Beranda vs Radar):** Temuan 16 & 19 Nov membuktikan kandidat nimbrung terbaik berasal dari **BERANDA akun sendiri** (bukan radar pencarian keyword) → beranda wajib dipindai tiap rantai per jam. (Uji follow 10 akun niche menaikkan calon nimbrung segar di beranda dari 0,68 → 3,24 per 100 post).
   * **Umur Utas & Syarat:** Umur utas induk **≤60 menit** (kandidat >60 mnt dilewati, lihat 17 Nov 13.2x) dan sedang naik; hitungan like/balasan kandidat wajib dibaca **per IKON SVG** (bukan urutan teks, karena Threads menyembunyikan angka 0).
   * **Gaya & Pemilihan Draf:** Topik bebas apa saja, tapi **DILARANG memakai lensa persona eksplisit** (*"aku IRT"*, *"aku MUA"*) karena ditolak juri sebagai "ajakan sempit" — gunakan sudut **UMUM**. Skor rumus terbukti **TERBALIK** untuk komentar, sehingga wajib pilih draf yang **paling langsung paham**, bukan skor tertinggi (U-AF-282).

7. **Evaluasi Per Post (+2j / Eval Jam Tertentu) (§1A 19 Nov, §1A-14Nov, 16 Nov 23.3x):**
   * Setiap post dievaluasi pada **+2 jam** setelah terbit (jadwal tetap: Eval E 11.22 · Eval S 14.15 · Eval C 17.19 · Eval K 19.35 · Eval A 21.40/21.41 · Eval M 23.45) menggunakan kurva `pantau_awal` (tiap 10 mnt), API, dan Chrome Insights (membaca views, viewers, kunjungan profil, follow, sumber saluran).
   * Sejak 14 Nov, wajib menjalankan pemeriksaan halaman post pada umur **45 menit s/d 26 jam** (`data/lab/cek_tindakan.jsonl`, wajib mencatat ID API + kode post) untuk mendeteksi apakah post dibatasi/shadowban oleh Threads.

8. **Papan Skor & Definisi Breakout (§1A 19 Nov, §1A-18Nov, §1A-14Nov, U-AF-283, U-AF-284):**
   * **Definisi Breakout:** Satu post mencapai **≥500 like (♥) DAN ≥50 balasan orang lain**. Target konsisten: **≥3 breakout/minggu selama 2 minggu berturut-turut**.
   * **Papan Skor & Rapor Harian:** Dikirim tiap malam pukul **21.55 WIB** (`PAPAN_SKOR_FINAL.pdf` + penjaga `papan_terkirim.py`) bersama `RAPOR_HARIAN` (`riset/papan_awam.py`, 7 bagian baku tanpa LLM: banding hari/minggu/bulan ▲▼=, titik pantau merah, rapor poin rumus pasar vs akun sendiri, kesalahan berulang). Setiap tanda penurunan (▼) pada post matang (≥24 jam) **WAJIB** dibedah sebab dan lokasinya di `penurunan_sebab.jsonl`.
   * Pengukuran angka post wajib memakai satu sumber gabungan (`riset/angka_post.py` = API + angka arsip + kurva + evaluasi) dengan zona waktu seragam.

9. **Pelajaran Kunci Menang vs Kalah (13–19 Nov) (§1A 19 Nov, §1A-18Nov, 17 Nov 01.3x, U-AF-278 s/d U-AF-286):**
   * **MENANG:**
     * **KEJADIAN KONKRET + BENDA BUKTI + KUTIPAN ORANG KETIGA** (Pelajaran S1 18 Nov amplop 20rb → 1,13 juta views; mulai 19 Nov tiap slot **WAJIB punya ≥3 draf berpola ini**).
     * **PANGGUNG SETOR (Ritual Semesta):** Pembaca diberi panggung untuk menyetor cerita/pengalaman mereka sendiri (S1 menang telak atas C1 STW karena S1 = panggung setor, sedangkan C1 = panggung unjuk diri/flex).
     * **Emosi HARU / Bangga / Kemenangan Kecil / Kesetiaan:** Di data dalam-akun Sekar, anekdot persona **HARU** menghasilkan 6/10 post ≥20♥ (like rate tinggi 5,9%–7,1% pada A3, E2, S4) dibanding non-haru 1/27.
     * **Ciri Dalam-Akun SAH (Farming 8.412 baris lintas niche, U-AF-278):** Teks lebih panjang (anekdot > one-liner; one-liner 3/3 kalah paparan), ada angka konkret, ada kontras, bermedia, kata ganti aku/gue, dialog, **TANPA CTA**, dan **TANPA penutup tanya generik**.
     * **Poin Rumus Baru 36–39 (status UJI, 17 Nov 01.3x):** (36) Panggung pamer/balas; (37) Penutup tanya HANYA boleh tribal/stigmergy (tanya generik *"kalian…?"* dilarang); (38) Tampilkan kejadian konkret, biarkan audiens yang menyebut makna/Allah; (39) Untuk persona profesi = konflik kerja + taruhan uang (adegan kerja).
   * **KALAH / DILARANG:**
     * Keluhan umum / pertanyaan abstrak minta penjelasan (E4 19 Nov *"jelasin BI rate pake bahasa harga telur"* → gagal 1♥).
     * Cerita "tuntas" tanpa lubang/panggung setor (E8 nenek sajadah → like rate 6,9% tapi balasan 0).
     * **Ciri Mesin (AI Slop, U-AF-278):** Penutup *"kalian…?"* (37% di draf mesin vs 7% pasar; pintu antrean kini menolak jika ≥2 dari 9 post terakhir memakai *"kalian…?"*), huruf kecil semua secara kaku (95% mesin vs 34% pasar), miskin emoji.
     * **Gong Bahasa Daerah Tanpa Terjemahan Alami:** Memicu tombol "Terjemahkan" di Threads dan mematikan like (K 16 Nov *"kowe wis maem"* → 1♥).
     * **Stereotip Klise Tanpa Kombinasi Baru + Ending Pasrah:** Orang hanya membela di komentar tapi tidak me-like (A5 16 Nov rendang mertua → 0♥, 10 balasan).
     * **Bawa Anak Kecil untuk Sindiran Dewasa / Kerandoman Gen Alpha:** Kalah dosis dibanding post Gen Alpha asli (C 13 Nov → 0♥, U-AF-281) dan rawan terkena pembatasan 18+ / bunuh diri oleh moderasi Threads jika ada kata *mundur diri/mati/diet* pada anak (E 14 Nov dibatasi Threads, §1A-14Nov).

10. **Anti-Amnesia / `PERBAIKAN_LOG` / Auditor (§1A-18Nov, U-AF-276, U-AF-284):**
    * Dipasang kait otomatis `SessionStart(compact|resume)` yang menjalankan `mesin/pulih_konteks.py` + blok `PROGRES DATA HARIAN` + aturan wajib Bahasa Indonesia saat sesi memadat agar agen tidak hilang ingatan.
    * Semua instruksi pemilik wajib langsung masuk `data/lab/arahan_wane.jsonl` saat diterima (`riset/arahan_wane.py`).
    * Penjaga `KEGAGALAN BERULANG tanpa sebab` mewajibkan pencatatan di `riset/catat_berulang.py` (≤72 jam). Setiap perubahan definisi cek di penjaga **WAJIB diuji balik** terhadap kasus buruk nyata agar tetap menyala MERAH (16 Nov 23.3x).
    * Sesi **Auditor Independen** berjalan otomatis setiap malam pukul **22.13 WIB** untuk memeriksa kepatuhan mesin secara terpisah.

11. **Evaluasi Mingguan M3 (15 Nov, U-AF-280 & U-AF-281):**
    * **Hasil M3 (9–15 Nov): TIDAK LULUS (1/3).** Median views **215** (target ≥1.000) ✗ · Post ≥5 balasan **13% / 3 dari 23 post** (target ≥50%) ✗ · Breakout **1** (E 12 Nov, target ≥1) ✓.
    * **Temuan Evaluasi M3:** Perbaikan FIX9–23 tidak berdampak pada median views. Di pasar (n=80.638), post ≥2 tren menang 67% vs 0 tren 28%, tetapi di akun Sekar post ber-tren tidak lebih baik (0 tren median 242 views vs 1 tren 120 vs ≥2 tren 215) → gerbang wajib 2 tren batal dipasang (masalah di penerapan/konteks). Uji juri pasangan pasar (40v40) menunjukkan belum ada komponen tunggal ber-AUC ≥0,70 (`terasa_asli` terkuat di 0,67; `gong` 0,56). Evaluasi mingguan berikutnya dijadwalkan Minggu 22 Nov 20.37.

---

### (B) ATURAN / BATAS BARU DARI WANE (13–19 Nov)

1. **Larangan Bawa Anak Kecil untuk Lelucon Gen Alpha (13 Nov 16.35, §1B, U-AF-281):** Dilarang membuat post kerandoman anak kecil karena masuk kategori Gen Alpha dan selalu kalah dosis dibanding post Gen Alpha asli.
2. **Opus API Dimatikan & Target Biaya API Nol (14 Nov 00.02, 15 Nov 00.35, 17 Nov 23.11, U-AF-283, U-AF-278):** Opus API dimatikan s/d 1 Des (baru boleh dipakai lagi jika sudah breakout → affiliate menghasilkan uang & masuk hitungan HPP). Semua kerja kasar LLM dialihkan ke Carbon (GCP), sedangkan keputusan lolos/tidak menggunakan **Opus Sesi (subagen langganan)**.
3. **Wajib Progres Harian & Rapor Tanpa Penurunan (14 Nov 00.06–00.20, U-AF-284):** Tidak boleh ada progres harian/mingguan yang lebih buruk tanpa sebab yang dibedah dingin dan valid; semua titik pasar & DB wajib termonitor reguler.
4. **Niche Akun Kedua Jangan Dibatasi Sempit (14 Nov 22.21, §1B, U-AF-278):** Persona profesi (Tiwi MUA) dilarang dikunci hanya membahas topik profesi/MUA karena terlalu segmented; harus membahas topik umum/general dengan persona sebagai lensa.
5. **Cabut Gerbang Dosis v4 & Kalibrasi Ulang (15 Nov 14.21–14.26, §1B, U-AF-279):** Karena dosis v4 tidak menentukan hasil nyata, Wane memerintahkan cabut dari gerbang antrean dan lakukan kalibrasi ulang pada sampel yang lebih besar.
6. **Izin Penuh Cerita Persona Fiksi/Karangan (15 Nov 23.11, §1B, U-AF-282):** Cerita karangan untuk kehidupan persona sangat diperbolehkan (jangan diamnesia menjadi aturan "tanpa anekdot").
7. **Biarkan Komentar Tawaran/Minta Bantuan Nyata di Post Fiksi (17 Nov 14.02, §1A 17 Nov 13.2x):** Saat post fiksi memicu pembaca nyata saling menawarkan/meminta bantuan (kasus telur di S4), putusan Wane: *"biarin aja yang nawarin telur"* — akun tidak diubah, mesin tidak ikut campur dan melewati komentar tersebut.
8. **Matikan Pengarsipan Post karena Angka untuk Semua Akun (17 Nov 19.48–20.45, §1A-18Nov, U-AF-284):** Post Tiwi dan Sekar tidak perlu diarsip lagi walaupun views/like rendah (kecuali dibatasi Threads). Arsip lama Sekar dibiarkan saja.
9. **Arsip Tren Bulanan Tak Boleh Tertimpa (18 Nov 01.18, §1A-18Nov):** Kartu tren dilarang saling menimpa (`kartu_versi` per hari + `arsip_harian` append) agar punya dokumentasi Top 10 tren mingguan & bulanan.
10. **Jangan Tiru Akun AI Utas Panjang `@djarikelingking` (18 Nov 03.15, §1A-18Nov):** Setelah dibenchmark, Wane memutuskan tidak mengubah apa pun dan tidak meniru `@djarikelingking` karena gaya utas panjang ala Twitter banyak dikatai AI di komentar.
11. **Larangan Menyelesaikan Captcha TikTok (18 Nov 17.30, §1A-18Nov):** Jika panen TikTok terkena Captcha, agen dilarang menyelesaikannya; wajib dilewati secara rapi (`tiktok_tertahan.json`) agar mesin tidak mandeg saat Wane di luar rumah, dan jadwal panen TikTok dipusatkan jam 21 saja.

---

### (C) ANGKA HASIL AKUN SEKAR (13–19 Nov 2026)

1. **Pengikut (`@alurfilm`):**
   * 13 Nov: **1.915** (§1A-14Nov butir 8) → 15 Nov: **1.914** (U-AF-281) → 17 Nov: **1.920** (§1A-18Nov) → 18 Nov malam: **1.930–1.937** (§1A, §1A-18Nov) → 19 Nov 13.11 WIB: **1.945** (+30 pengikut sejak 13 Nov) (§1A 19 Nov).
   * Konversi profil (audit 16 Nov, U-AF-285): 2,62 pengikut baru per 1.000 tayangan (setara pasar 2,33/1K; dari 2.673 kunjungan profil menghasilkan 11 follow).

2. **Jumlah Breakout (Ambang ≥500♥ & ≥50 balasan):**
   * Minggu 9–15 Nov: **1/3 breakout** (disumbang E 12 Nov kucing tetangga: tumbuh mencapai **35,9K views / 2.921♥ / 124 balasan** pada rekap 15 Nov; pada 13–15 Nov ada **0 breakout baru**) (15 Nov 19.0x).
   * Minggu 16–19 Nov (s/d Kamis siang): **2/3 breakout** (§1A 19 Nov), yaitu:
     * **Breakout #1 — S4 (16 Nov 12.10)** *"ceker gratis buat kucing yg gak ada"*: @+2j 293 views/19♥ → @9j 3.639 views/159♥ → 17 Nov siang: **84.589 views / 5.534♥ / 91 balasan / 27 repost** → 18 Nov malam: **113K views / 8K♥ / 139 balasan** (U-AF-286, 17 Nov 11.5x, §1A-18Nov).
     * **Breakout #2 — S1 (18 Nov 12.10)** *"amplop 20rb"*: 18 Nov malam >430K views/21K♥/670+ balasan → 19 Nov 13.11 WIB: **1.137.432 tayangan / 46.595♥ / 1.355 balasan / 1.042 repost** (rekor tertinggi sepanjang proyek, melampaui R1 3 Nov 311K views/11,9K♥) (§1A 19 Nov).

3. **Contoh Post Menang / Performa Baik Lainnya (13–19 Nov):**
   * **E2 (16 Nov 09.17)** *"celengan Kinan 7rb buat baju ibu"*: **722 tayangan / 60♥** (@+2j: 617 tayangan, 44♥, 4 balasan, like rate **7,1%**, +1 pengikut) (16 Nov 23.3x, U-AF-284).
   * **A3 / slot M (15 Nov 21.40)** *"uang belanja 350rb vs es krim Kinan"*: @+2j **338 views / 20♥ / 0 balasan** (like rate **5,9%**); @3j **351 views / 47 kunjungan profil / 0 follow** (U-AF-282).
   * **C1 (16 Nov 15.14)** *"bekal Mas"*: **2.743 tayangan / 26♥ / 0 balasan** (dilihat tapi kurang menyentuh) (16 Nov 23.3x).
   * **M6 (18 Nov 21.40)** *"pertemukan aku… dipanggil buk 100x → grup wa diem2an"*: kategori sedang, **2.050 tayangan / 15♥** (§1A 19 Nov).
   * **E8 (17 Nov 09.17)** *"orang have dunia akhirat / sajadah nenek tipis di dahi"*: @+2j **321 views / 22♥ / 2 balasan** (like rate 6,9%, tanpa setoran cerita) (17 Nov 11.5x).
   * **E7 (15 Nov 09.17)** anekdot: **448–458 views / 4♥** (mengalahkan one-liner di hari yang sama) (15 Nov 19.0x, U-AF-280).

4. **Contoh Post Kalah / Gagal (13–19 Nov):**
   * **E (13 Nov 09.17)** *"bocil jual bapak ke tukang rongsok"*: @+2j **12 views / jangkauan 8 / 0♥** (akhir hari 31 views) — distribusi tertahan akibat frasa jual-beli manusia (§1A-14Nov, U-AF-278).
   * **C (13 Nov 15.15)** *"Kinan: bapak salah tempat nyarinya"*: @+2j **229 views / 0♥** — kalah dosis kategori Gen Alpha, diarsip dini (U-AF-280, U-AF-281).
   * **E (14 Nov 09.17)** anak berkata *"mengundurkan diri dari anak ibu"*: **10 tayangan / 0♥** — dibatasi Threads (18+, standar bunuh diri/menyakiti diri), langsung diarsip (§1A-14Nov).
   * **C, A, M (14 Nov):** C 15.05 (**334 views / 2♥**) · A 19.35 (**107 views / 4♥**) · M 21.41 (**263 views / 3♥**, positif palsu dosis v4) (U-AF-278).
   * **Uji One-Liner (15 Nov):** C3 (**90–91 views / 1♥**), C1 (**264 views / 7♥ / 0 balasan**), K3 versi panjang (**126 views / 0♥** @41 mnt), A1 (**1♥**) (15 Nov 19.0x, U-AF-280, U-AF-282).
   * **K / A1 (16 Nov 17.30)** *"kowe wis maem"*: **476 tayangan / 1♥** (gagal karena gong bahasa Jawa memicu tombol Terjemahkan) (16 Nov 23.3x).
   * **A5 (16 Nov 19.35)** *"rendang mertua: kamu kan di rumah aja"*: **427 tayangan / 0♥ / 10 balasan** (diarsip dini) & **M1 (16 Nov 21.40)** *"Mas ngorok"*: **101 tayangan / 4♥** @43 mnt (16 Nov 23.3x).
   * **K7 (17 Nov 17.30):** **598 tayangan / 8♥** (sepi) (§1A-18Nov 17 Nov 19.4x).
   * **E3, C1, K1 (18 Nov):** E3 pushbike (**SEPI**) · C1 STW (**736 tayangan / 11♥ / 0 balasan**, gagal karena unjuk diri) · K1 amplop nyicil (**989 tayangan / 16♥ / 1 balasan** @+53 mnt) (§1A-18Nov).
   * **E4 & S4 (19 Nov):** E4 09.17 *"BI rate bahasa harga telur"* (**GAGAL: 691 tayangan / 1♥ / 2 balasan** @2j05; 748 tayangan @4j) · S4 12.10 *"satpam kulkas"* (**603 tayangan / 12♥ / 0 balasan / 2 repost** @1j, belum dievaluasi +2j) (§1A 19 Nov).

---

### (D) Hal yang TIDAK Relevan untuk Akun Lain (Infrastruktur Spesifik Wane)

Tagihan & rotasi 3 akun free trial GCP Carbon (Cahyono/Ujang/Frank milik Arbani vs langganan Anthropic $300), penolakan 4 izin App Review Meta KREANA Autopost karena screencast, pengelolaan 4 profil Chrome di Mini PC Lenovo (kabel LAN, tab hantu `0x0`, `@kunjungi_karawang`, `@dilofthevalley`) vs VPS Hostinger/MacBook Wane, serta operasional khusus akun kedua MUA `@tiwi.ngerias` dan n8n server KREANA.

## Pembaruan handover 19 Nov SORE (15.1x) — `docs/handover/10_2026-11-19_sore/`
Koreksi cara belajar mesin Sekar ("AUDIT PROSES", satu siklus): DATA → EVALUASI (+2 jam DAN angka akhir) → SEBAB = HIPOTESIS →
UJI BALIK buta (pemenang vs pecundang berciri sama) → hanya yang VALID jadi larangan/gerbang. Temuan yang mengubah aturan nicho:
- Juri: tak ada juri terbukti mengenali pemenang (angka akhir: dasar 2/14; pemilih presisi 1/7; dosis 1/6). Klaim pagi
  "pemilih 1/5 vs dosis 4/5" = akurasi naif, menyesatkan.
- SALAH KELAS +2 jam: S4 19 suka @+2 jam -> 7.984; K 17 Nov 8 -> 337. Evaluasi wajib angka akhir.
- TANPA_PANGGUNG ("cerita tuntas" kalah) diuji balik buta: tuntas 2/6 sukses vs terbuka 0/5 -> TIDAK VALID.
- GTA VI rilis 19 Nov: radar Sekar 10 -> 72 post/hari; slot K 17.30 Sekar dipakai untuk momen GTA VI.
Diterapkan ke nicho 19 Nov sore: gerbang "kalian…?" dimatikan (uji balik nicho ke 4.758 post pasar: 8,8% vs 10,3% tembus
500 suka -> tidak membedakan); daftar "terbukti kalah" di penulis jadi hipotesis, "cerita tuntas" dikeluarkan; buku kaizen
dikoreksi (panggung setor & "kalian…?" = dicatat; angka juri dibetulkan) + 2 aturan cara belajar (kelas = angka akhir; sebab =
hipotesis sampai uji balik); evaluasi kaizen tidak menerima post < 24 jam sebagai bukti kalah.

