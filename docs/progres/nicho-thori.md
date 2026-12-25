# Progres akun `nicho.thori` (jalur manual + Gemini)

> **Pemilik/operator:** pengguna repo ini, penerima handover dari Wane (bukan Wane).
> **Sumber:** chat Gemini "Inisialisasi Sistem Ridwan's Theory Threads" 5 Nov 17.06 – 7 Nov 00.48 WIB
> ([`arsip/gemini-chat-nicho-thori/`](../../arsip/gemini-chat-nicho-thori/)) + 15 screenshot unik.
> **Posisi per:** Minggu 8 Nov 2026 05.xx WIB. Sejak 7 Nov sore, angka dibaca **mesin** dari Chrome berlogin di VPS
> (`python3 -m alat.baca semua`, data di `nicho.db` VPS). Bagian di bawah "Ringkas" = keadaan s/d 00.48 dari chat Gemini.

## 25 Des — sesi kaizen diganti jadi pembaca rasa

- Perintah pemilik: "jangan kerjain hal teknis, dia tu harus menganalisa apa yg sedang dirasakn orang di threads agar kita bisa masuk".
- Sesi 22.20 kini tidak mengubah kode. Ia membaca post radar, komentar, tren, dan nasib post kita, lalu menulis 3-5 rasa ("peta rasa",
  `prompt/sesi_kaizen.md`). Kode (`alat/peta_rasa.py`) memeriksanya: min 3 akun berbeda yang benar ada di radar & <= 48 jam, tanpa
  politik/tautan/perintah titipan, duka tidak untuk Lily. Berlaku 30 jam.
- Dipakai penulis post nicho dan Lily (min 2 draf masuk lewat rasa itu), nimbrung, dan giliran kata kunci radar. Semua gerbang & jumlah post tetap.
- Uji kering 25 Des: 5 rasa lolos; 2 di antaranya buktinya tipis (peran ibu/istri, karyawan lama tak dihargai). 1 putaran draf nicho di salinan DB:
  2 dari 3 draf lewat peta, dua-duanya lolos juri. Pengaruh ke views BELUM terbukti; diukur sebagai post dari peta vs post lain (`peta_rasa.hasil`).
- Masa uji nomor 2 (topik unggul nicho) dan 3 (pola Lily) ditutup "tidak jelas" karena tercampur peta rasa. Isi keduanya tetap terpasang.

## 25 Des — breakout pertama: post admin gudang 24 Des 21.01

- 454.885 views / 285.761 pemirsa, 4,8 rb suka, 484 balasan, 62 repost, 36 share, 186 kunjungan profil, 11 pengikut baru (Insights 25 Des ±14.40).
  Terbaik sebelumnya 14.400. Laju: 2.400 views di 19 menit, 18.500 di 70 menit, 51.800 di 129 menit. Pengikut 14 -> 21.
- 288 komentar dilabeli (Argon, dihitung skrip): 90% di pihak pekerja; menyinggung ijazah 24%, disuruh mengajari pengganti 23%, tidak diangkat 14%;
  24% saran balasan/resign, 21% cerita sendiri atau keluarga. Menyebar lewat komentar dan suka, bukan share.
- Pembanding: post 7 Des bertema hampir sama = 242 views (dibuka pendapat, tanpa "tolong diajarin"). Satu pasang = hipotesis, bukan bukti.
- Diterapkan ke Lily (`persona/lily/penulis.md`), tepat 1 dari 3 draf; uji kering: draf berpola ini lolos juri, peluang 8, arousal 9. Masa uji post_lily 12 kiriman. Penulis nicho tidak diubah: masa uji post_nicho (8863c1b) masih berjalan.
- Tawaran kerja nyata untuk tokoh cerita sempat dijawab mesin ("detail orangnya gak bisa aku sebar"). Kini dikabarkan ke pemilik (`alat/jawab.py`).

## 24–26 Nov — regresi nimbrung, post berpendirian, kaizen

- Post: 24 Nov 13.31 "Claude & loker" 115 views, 20.55 "telat 7 menit" 40; 25 Nov 13.00 kosong (ragu); 20.57 "Nabung buat nikah" 65 (awal).
- Nimbrung: 24 Nov 17.25 utas BSU 14.300 views; 25 Nov 07–15 anjlok 4–96 (aturan 24 Nov tanpa batas suka & umur), dibetulkan 17.29 → 178, 285, 171.
- 25 Nov 15.34 komentar ke promo HP (sebelum filter iklan); filter diukur 91% presisi, terpasang 19.29.
- Pemilik 25 Nov: "kontroversial?" → 600 post pasar diuji (serah-terima). Post kini minimal 2 dari 3 draf berpendirian; penutup tanya dibatasi.

## 20 Nov 13.2x — kembali 2 post/hari di jam peak (perintah pemilik)

- Post 20 Nov 09.58 ("phk sekarang dingin banget…") 48 views @+3 jam. Pemilik: "pake jam peak aja dan sehari 1-2 aja".
- Jam terbaik akun ini 13–19 Nov: malam 20.5x (104/126/188/4.200) dan siang 13.2x (97/157/160). Jadwal kembali 13:00 & 20:30.
- Post 18 Nov 20.51 "proses rekrutmen sekarang ngeri…" naik ke 4.200 views, 192 suka, 9 balasan (calon pin).

## 19 Nov 17.5x — profil diganti (perintah pemilik)

- Bio lama: "kerjanya depan layar, gajinya numpang lewat doang di m-banking." Bio baru (bio B): "31, kerja kantoran di jogja.
  istri satu, anak satu, utang banyak" / "cerita kecil soal kerjaan & rumah tangga. yg relate, setor cerita di kolom".
- Foto profil: meja kantor malam (laptop spreadsheet, tumbler), tanpa orang, dicerahkan ringan. Sebelumnya foto lama.
- Alasan: 17 Nov 67 kunjungan profil, 0 pengikut baru; pengikut tetap 7. Ukur: kunjungan profil -> pengikut mulai 20 Nov.
- 20 Nov: interests loker, jogja, loker jogja. **21 Nov diganti jogja, Karyawan Kantor, rumah tangga** (pemilik: loker
  bikin kelihatan seperti orang cari kerja; tag Loker per post tetap).
- 20 Nov 13.5x: post "proses rekrutmen sekarang ngeri…" (18 Nov 20.51; 4.410 views, 192 suka, 35 balasan, 19 kunjungan
  profil, 0 follow) **disematkan (pin)** di profil atas perintah pemilik ("ya").

## 18 Nov malam — bedah akun Sekar dan keputusan pemilik

- Profil @alurfilm dibaca mesin (baca saja, 23.1x): 24 post tampil 3–18 Nov, median 19,5 suka. Breakout (≥500 suka):
  3 Nov 21.46 11,6 rb ("pas aku telat 2 minggu dulu…"), 12 Nov 09.20 2,9 rb ("suamiku dapet kerja lagi setelah 8 bulan
  nganggur… kucing tetangga"), 16 Nov 12.10 7,9 rb ("uang belanja tinggal 20rb… aku gak punya kucing"), 18 Nov 12.10 686
  ("amplop 20rb… naik bis dua kali"). Semua cerita kecil orang pertama 3–4 baris, detail berangka, satu dialog, kejutan
  ditahan; 3 dari 4 tanpa pertanyaan. 6 post/hari (09.20, 12.10, 15.15, 17.30, 19.40, 21.40); hari 4–11 & 13–14 Nov hampir
  kosong di profil = post gagal diarsip. Cerita bersambung (suami nganggur 8 bulan → kerja → bekal).
- Nicho sebaliknya: opini/keluhan + pertanyaan, 2 post/hari, terbaik 163 views; 0/3 breakout minggu ini.
- Keputusan pemilik: arsip mulai sekarang (3/hari); format cerita ala Sekar boleh, aturan yang menghambat diubah bila data
  berkata lain; volume naik mulai 20 Nov (5 slot) dengan rem otomatis bila sepi. Detail: CHANGELOG 18 Nov malam.

## 16 Nov 12.0x — lima post berturut-turut 21–104 views

- Sesudah 15 Nov: post 13.24 (syarat loker usia 25, topik Loker) 77 views (+6 jam); post 20.54 (parkir motor naik, tanpa
  topik) 52 (+1 jam), 85 (+8 jam), 3 suka, **3 balasan**. Lima post sejak 13 Nov malam: 104, 44, 21, 77, 85; panjang
  113–188 karakter. Pengikut tetap 7 (12–16 Nov).
- Post utama akun lab naik pada hari yang sama (14 Nov: 80 dan 163 views), padahal tulisannya lain dan lebih panjang.
  Jadi sebagian kenaikan kemungkinan bukan dari resep tulisan nicho. Resepnya tetap dicoba di lab sebagai rubrik `tanya_pendek`.

## 15 Nov 14.4x — empat post berturut-turut di atas angka lama

- Views post utama (dibaca mesin): 13 Nov 21.00 → 82 (+2 jam), **104 (+24 jam)**; 14 Nov 13.28 (pajak motor vs izin lahan,
  tanpa topik) → 37 (+2 jam), 44 (+24 jam); 14 Nov 21.01 (gajian pertama, topik Gajian) → 18 (+2 jam); 15 Nov 13.24 (syarat
  loker usia 25, topik Loker) → 41 (+16 menit), 66 (+1 jam). Sebelum 13 Nov malam: median 3. Pengikut tetap 7.
- Kenaikan terjadi pada post bertopik maupun tanpa topik, jadi bukan soal topik. Penyebabnya belum diketahui (evaluasi:
  "sebagian kenaikan mungkin berasal dari akun, bukan dari post ini saja").
- Evaluasi diulang 14.39 dengan aturan baru: post terbaik dibedah (128 karakter, 2 baris, klaim datar + benda konkret +
  pertanyaan pendek, tema biaya cari kerja, tanpa tokoh politik), aturan penulis sekarang 110–190 karakter maks 3 baris,
  dan cetakan post itu tidak lagi dilarang.

## 14 Nov 11.4x — post 13 Nov 21.00 dapat 82 views; evaluasi dijalankan atas permintaan pemilik

- Post slot 20.30 tanggal 13 Nov ("ngelamar kerja itu mahal. skck, pas foto, bensin, parkir, semuanya dibayar pas lagi gak
  punya gaji / kalian paling kerasa di mana?", 128 karakter, **tanpa topik**, penulis claude2): **22 views pada +10 menit,
  57 pada +35 menit, 76 pada +1 jam, 82 pada +2 jam** (pemirsa 71), 2 suka, 0 balasan, kunjungan profil 0. Pengikut tetap 7.
- Pembanding: 16 post utama lain 7 hari terakhir yang terbaca: median 3 views (0–12, satu 70 pada Sabtu 7 Nov 12.03).
  Post 13 Nov 13.00 (topik Kerjaan): 6 views pada +2 jam. Post 12 Nov 20.30 (topik Threads): 3 pada +2 jam, 12 pada +24 jam.
- Jadi "lumayan" itu benar secara relatif (±27× median), tetapi 82 views masih kecil dan baru SATU post. Yang beda dan
  tercatat: tanpa topik (post pertama sejak topik jadi opsional; tetapi post tanpa topik 11–12 Nov juga hanya 1–2 views),
  2 baris pendek, tema biaya melamar kerja, terbit Jumat 21.00. Belum bisa dipisah mana penyebabnya.
- Evaluasi dijalankan 11.43 (`nicho-otomat@evaluasi`). Diagnosisnya: masalah utama tetap sebaran, bukan isi. Ia juga
  menemukan angka salah ambil (post 11 Nov 06.22 tercatat 49.900 suka dengan 1 view, milik post orang yang dikutip).
  **Cacat evaluasi itu:** ia menyuruh menghentikan cetakan "keluhan + pertanyaan penutup" dan melarang menggabungkannya,
  padahal post 82 views memakai cetakan itu. Diperbaiki di kode: post sendiri yang menonjol (≥ 3× median post lain dan ≥ 30
  views) ditandai kode, dibedah lebih dulu (`menang_sendiri`), resepnya masuk brief penulis, dan `hentikan`/`aturan_penulis`
  tidak boleh melarang bentuknya. Evaluasi juga jalan sendiri begitu ada post seperti itu (`otomat.evaluasi_post_menonjol`);
  titik pantau ditambah +3 dan +6 jam.

## 13 Nov 10.45 — post "hari ayah" 3 views, topik "Threads"

- Tangkapan layar pemilik (Insight postingan, 14 jam setelah terbit): post slot 20.30 tanggal 12 Nov ("hari ayah, aku ngaku
  duluan sebagai bapak: aku sering bilang \"nanti ya\" ... kalian dulu dijanjiin \"nanti ya\" apa yang sampai sekarang belum
  ditepati?") **dilihat 3, pemirsa 1, kunjungan profil 0, pengikut 0**. Topik terpasang: "Threads".
- Pemilik: "ini topicsnya kok threads sih? emg itu topik rame?" Jawaban dari data radar 7 hari (3.472 post): **tidak**. Topik
  "Threads" hanya 7 post dari 7 akun, median 32 suka; ia tampil "rata-rata 2.233 suka" di daftar penulis karena satu post
  15.100 suka. Daftar itu diurutkan menurut JUMLAH post yang kebetulan terpanen dan memakai rata-rata.
- Topik bukan pembeda: dari 324 post orang dengan ≥ 1.000 suka, hanya 47 (15%) yang memakai topik. Post akun ini sejak 8 Nov
  0–7 views apa pun topiknya (Kerjaan 3, Gajian 7, Resign 0–2, In This Economy 1, Threads 3).
- Perbaikan (`alat/tulis.daftar_topik`, `prompt/penulis.md`): daftar diurutkan median suka, hanya topik ≥ 5 post dari ≥ 4 akun,
  topik jadi OPSIONAL (dipasang hanya bila draf memang tentang topik itu; topik umum "Threads" bukan pilihan).

## 10 Nov 22.3x–22.5x — slot malam, juri terbalik, kutipan (quote)

- 22.37 balasan pertama dengan aturan baru terkirim otomatis (kartu tidak dijawab): ke `@pandanganjogja` soal gas air mata di
  Malioboro, "kita lapor motor ilang disuruh sabar, giliran bubarin orang demo pasukannya lengkap dalam hitungan menit".
- Slot post atas perintah pemilik (22.30): 18 draf soal Gibran mundur, 14 miliar influencer, demo; **0 lolos** karena kedua
  juri kebetulan terbalik pada kalibrasi jalan itu (sampel kecil) sehingga semua draf "tidak ada juri sah". Diperbaiki: bila
  semua juri terbalik, semuanya tetap dipakai dengan peringatan. Codex kehabisan kredit sampai 11 Nov 19.35 (penulis tinggal
  claude2 + Vertex).
- Dijalankan ulang 22.40: ditahan aturan jeda 180 menit, karena pemilik memposting sendiri dari HP 22.23 ("buat sesama pekerja
  layar yang file surat resign-nya udah lumutan…"). Post mesin berikutnya 11 Nov 06.04.
- **Kutipan (quote) dibangun**: `kirim.js kutip` (uji ketik-lalu-buang berhasil pada post `@pandanganjogja`), `otomat kutip`,
  kartu "USULAN KUTIPAN". Slot 13.00 dicoba sebagai kutipan post bermedia yang sedang ramai (`konfig/jadwal.json: slot_kutip`).
  Belum ada kutipan nyata yang terkirim.

## 10 Nov ±22.xx — handover 10 Nov diterapkan; tiga keputusan pemilik; radar tren luar

Handover 06/07 + Panduan P4 disimpan (`docs/ringkasan/06-handover-10nov-yang-baru.md`). Juri menilai arousal dan lingkup;
nimbrung tebar jala (≥1 suka/mnt). Pemilik memutuskan: (1) larangan topik dicabut mengikuti Wane, (2) balasan boleh
bercanda mengikuti nada TS, (3) ditanya AI/admin mesin diam. Dicek: radar hari ini memuat 10 post "gibran" (suka maks
32,9 rb), 11 "pahlawan", 27 "demo", dan tabel tren berisi "Demo 10 November", "Gibran mengajukan mundur: resign atau PHK?",
"14 miliar APBN untuk influencer"; semuanya tidak pernah ditulis karena bertanda sensitif. Kini ikut dipakai. Ditambah
sumber tren luar: Google Trends Indonesia (1 kata per jalan radar).

## 10 Nov 19.4x — konteks TS dicek: post kutipan & obrolan soal pejabat

Pemilik menolak usulan nimbrung ke `@hawarizka.id/post/Dfjq9BUgaGB` (19.27): "ga yakin konteksnya bener". Dicek di halaman:
post itu MENGUTIP `@jehianps` "itungannya phk apa resign" (75,1 rb views, 3,8 rb suka). Angka 3,8 rb suka / 138 balasan yang
membuatnya terpilih adalah milik post yang dikutip; post pengutipnya sendiri 4 views, 6 pengikut, belum ada balasan. Obrolan
aslinya sindiran soal pejabat publik yang mundur sebelum dipecat (ada balasan menyebut julukan politik), jadi termasuk topik
yang tidak dinimbrungi. Diperbaiki: TS kutipan dan TS ber-angka janggal (views < suka) dilewati; model (Vertex) membaca TS +
balasan teratas untuk menyimpulkan obrolannya soal apa dan terlarang atau tidak; kesimpulan itu dibaca penulis & juri dan
tampil di kartu (🧭). Diuji pada dua post itu: kutipan terdeteksi, konteks pejabat terdeteksi.

## 10 Nov 15.4x — nimbrung melewati post bervideo/berfoto

Pemilik menolak usulan nimbrung ke post `@dr.tirta` (15.37): "aku ragu komennya ga liat konteks videonya". Benar: penulis dan
juri hanya membaca teks post; dicek, post itu memang membawa video. Sejak ini pembaca menandai `media` (video/foto) tiap post,
dan nimbrung melewati TS bermedia lalu mencoba kandidat berikutnya (maks 3 per jalan; yang dilewati diingat). Akibatnya
nimbrung bisa lebih sering kosong. Belum dikerjakan: membuat mesin benar-benar melihat gambarnya.

## 10 Nov ±09.5x — topik dilepas dari "kerjaan", ikut post breakout

Pemilik: "kok postingnya masih soal2 kerjaan sih… kenapa ga mirror post2 yg breakout". `konfig/profil.json` (niche) dan
`prompt/penulis.md` diubah: tunggangan = post berlaju tertinggi apa pun topiknya, maksimal 1 draf soal kerja per putaran;
topik terlarang tetap. Radar slot menggulir beranda lebih dalam (3 → 5). Catatan jujur: mesin sebelumnya SUDAH menunggangi
post breakout soal kerja ("S1 jadi ojol" 30,6 rb suka → post kita 3 views; "guru honorer 800 rb" 16,8 rb suka → 6 views),
jadi ganti topik saja belum tentu mengangkat views selama post utama tidak disebarkan
([`riset-0-views.md`](riset-0-views.md)).

## 10 Nov pagi — audit & perbaikan mesin

Rekomendasi kartu cocok dengan pilihan pemilik 2 dari 8 kali; 9 dari 20 kartu cuma 1 opsi (6 bercanda). Slot 06.00 hari ini
batal karena satu halaman pencarian lewat 45 dtk. Diperbaiki: selera dipelajari per jenis dengan label yang benar, balasan
bercanda tidak jadi kartu, radar gagal sekali tidak membatalkan slot, kiriman tersambung ke draf, 0 views tercatat sebagai 0.
Dibaca 10 Nov ±08.2x: post 9 Nov 09.43 = 3 views (2 pemirsa), 9 Nov 17.01 = 6 views; post 8 Nov 15.17 dan 9 Nov 06.09
tidak menampilkan baris views. Rincian: [`../infra/audit-2026-11-10.md`](../infra/audit-2026-11-10.md).

## 8 Nov malam — 0 views post utama, evaluasi jenis post

Post utama 00.12 (HP), 06.06, 15.17 = 0 views; balasan nimbrung tetap dapat (4.200, 272, 103). Account status bersih.
Arsip otomatis dimatikan atas keputusan pemilik; evaluasi jenis post (claude2, tiap malam) memberi aturan penulis:
maks 2 baris/±150 karakter, wajib celah balasan (spill berpagar + jawab duluan), sudut 'aku', tanpa pembuka ceramah.

## 8 Nov siang — tanya dulu sebelum kirim

Pemilik menilai hasil makin cringe karena semua lucu. Sejak 13.25 tiap post/nimbrung jadi **usulan di WA** (balas
1/2/3 · kirim · tolak; diam = rekomendasi dikirim), pilihan pemilik dipelajari, post memakai topik, nada tidak
maksa lucu. Profil: kado (belanja), kasih aku selamat (gajian), jumat pagi (Kerjaan). Nimbrung otomatis hari ini:
06.13 polymath, 07.38 jalan kaki jogja, 09.31 target weekend, 11.37 temen kantor porsi gak habis.

## Otomasi menyala 8 Nov 05.58 — hasil pertama

| Jenis | Terbit | Teks (awal) | Skor juri | Catatan |
|---|---|---|---|---|
| post (slot 06.00) | 8 Nov 06.06 | warga, tolong semangati bapak-bapak yang tiap minggu jam 6 pagi diam-diam buka dashboard… | 8,0 (haru) | pemilik: **cringe**; 0 pemirsa di jam pertama; dievaluasi +2 jam 08.06 |
| nimbrung → @fadlyoktaprtm | 8 Nov 06.13 | boro-boro mau jadi polymath bang, sekarang harus bisa ngoding… | 6,0 | TS bertema kekhilafahan: saringan bocor, diperbaiki |
| nimbrung → @koeladit | 8 Nov 07.38 | yang jalan kaki di jogja biasanya tinggal dua golongan… | 9,0 | TS pejalan kaki Jogja, cocok kanon |

Post 06.06 diarsip otomatis 08.11 (+2j ARSIP: 0 suka, 0 balasan, 0 pemirsa).

**Arahan pemilik 08.1x → dipasang 08.23:** nimbrung & post mengikuti TREN HARI INI (>= 3 akun, dibaca claude2),
TS berkualitas (centang biru, akun yang biasa ramai) diutamakan, tema global (bukan Jogja), 1 jam tanpa views
→ arsip. Tren pertama 08.26: mulai lagi dari awal di usia 30-an · realita akhir pekan pekerja · bikin video AI.

Pelajaran: juri menghadiahi gaya "sinematik" dan penulis menumpuk fakta kanon (anak + utang + server Jerman) dalam satu
post. Dipasang 08.01: gerbang `cringe`, kanon hanya batas (maks 1 fakta pribadi), format Sekar tidak dipaksakan.

## Pembaruan 8 Nov pagi (05.xx WIB) + evaluasi dengan handover 8 Nov

Dibaca mesin dari Chrome VPS 8 Nov ±04.50. Pengikut: **6**.

| Jenis | Terbit (WIB) | Teks (awal) | Views | Suka | Balasan orang | Status |
|---|---|---|---|---|---|---|
| post | 8 Nov 00.12 | men to men, buat para pekerja yang ngerasa kerjanya paling rajin… | belum terbaca | 0 | 0 | ±5 jam, KURANG DATA (views None) |
| nimbrung | 8 Nov 00.08 | jangankan masuk penjara bang, bocor ke grup wa keluarga aja… | 877 | 1 | – | target TS belum tercatat |
| post | 7 Nov 12.03 | cewek-cewek… kado cowok pekerja budget 12.500 | 70 | 1 | 0 | ±16 jam |
| post | 6 Nov 23.52 | kasih aku selamat dong warga… seporsi kemenangan finansial | 125 | 5 | 1 | +24 jam GAGAL (<5 balasan) |

**Evaluasi dengan handover/Panduan 8 Nov** (aturan objektif Bagian 6 + pola Bagian 5):
1. **"men to men" (8 Nov 00.12):** formatnya terverifikasi (11 akun, template berulang), tapi isinya **nasihat**
   ("jangan pernah lagi …") tanpa adegan, gong-nya trope lama (rajin malah ditambah kerjaan) tanpa twist, dan mekanisme
   "X to X" tidak jalan (format itu menang karena kelompok lain yang membagikan; di sini tidak ada alasan untuk itu).
   Janji marah bareng tanpa jam/angka/pihak salah yang spesifik. Terbit 00.12 saat pembaca tidur. Aturan arsip v2:
   views belum terbaca, jadi **belum boleh disimpulkan** (Panduan: data None = HIPOTESIS). Tapi 0 suka/0 balasan setelah
   ±5 jam adalah sinyal kuat. Arsip hanya atas keputusan pemilik; catat angka dulu.
2. **"kado cowok 12.500" (7 Nov):** menunggangi "tren" dari Panduan P2 yang ternyata **satu post viral** (handover
   U-AF-267: kado-cowok hanya 1 akun). Panduan P3 menghapusnya. Kegagalannya cocok dengan slot E Sekar (0♥).
3. **"kasih aku selamat warga" (6 Nov) vs slot A Sekar (7 Nov):** keluarganya format yang sama (sapaan ke warga), tapi
   nicho memakai stakes rendah (rendang tanpa nanya harga = lucu) dan gong lucu, sedangkan Sekar memakai **stakes tinggi**
   (suami kerja lagi setelah 8 bulan nganggur) + **gong satu gambar** (nyetrika kemeja yang sama 3 kali), sehingga
   pembaca menyetor cerita orang rumahnya dan mengirim doa: 70♥/9 balasan dalam 2 jam. Format saja tidak cukup.
4. **Nimbrung tetap mesin views akun ini** (877 malam ini; 4.800 dan 2.762 sebelumnya), konsisten dengan data 7 Nov.

**Keputusan & tindakan pemilik 8 Nov pagi:**
- Kanon diputuskan: kantoran lokal di Jogja sebagai system architect & pengembang AI; punya project sendiri dengan
  market luar negeri (paham remote & beda zona waktu), bukan karyawan remote perusahaan luar negeri.
- Janji emosi profil diperbaiki: validasi, marah_bareng, kepo, haru (tawa dihapus dari janji utama; humor tetap bumbu).
- **6 post gagal DIARSIP** atas perintah pemilik, lewat Chrome VPS (`python -m alat.arsip`), angka dicatat dulu di
  `data/angka_arsip.jsonl` VPS: P1 resign (66 views/0♥), P3 jumat pagi (226/0), P4 in this economy (57/0), remote luar
  negeri 6 Nov (65/0), P5 seporsi kemenangan (125/5♥/1 balasan), men to men 8 Nov (views tak terbaca/0♥/0). Terbukti:
  hilang dari profil. Post "kado 12.500" (7 Nov 12.03) belum memenuhi syarat (pembanding jam sama < 3 post); dinilai
  +24 jam pukul 12.03. Profil kini hanya berisi post itu + tab balasan (nimbrung).

**Dipasang ke mesin (8 Nov):** kanon persona (`konfig/kanon.json`), janji utama post awal bukan tawa/info, tren hanya
bila ≥3 akun (selain itu ambil format), daftar format terverifikasi, pola menang & kesalahan terlarang di prompt penulis
dan juri, aturan arsip v2. Detail: `CHANGELOG.md` 8 Nov pagi.

## Pembaruan dari mesin (7 Nov 19.21 WIB)

Pengikut: **6** (tidak berubah sejak 5 Nov). Waktu terbit = waktu persis dari Threads.

| Jenis | Terbit (WIB) | Teks (awal) | Views | Suka | Catatan |
|---|---|---|---|---|---|
| nimbrung → @ochrstne | 6 Nov 20.29 | sejak ada claude, waktu kerja gue 20 persen… biar gak keceplosan | **4.800** | 15 | 1 balasan |
| nimbrung → @mhdibda | 6 Nov 14.52 | seek.com.au banyak bang… jam tidur kangguru | 2.762 | **40** | 2 balasan |
| nimbrung | 6 Nov 20.38 | wkwkw keceplosan bilang ke layar dia pinter bang… | 916 | 0 | baru tercatat |
| nimbrung | 6 Nov 20.41 | bikin aplikasi AI assistant pencatat keuangan… | 281 | 1 | baru tercatat |
| nimbrung | 6 Nov 20.35 | english nomor satu bang, percuma jago ngoding… | 135 | 1 | baru tercatat |
| post (gajian) | 6 Nov 23.52 | kasih aku selamat dong warga… seporsi kemenangan | 124 | 4 | 1 balasan orang (nadisa) |
| post | 6 Nov 20.27 | banyak yang ngira kerja remote luar negeri… | 65 | 0 | baru tercatat |
| post (belanja) | 7 Nov 12.03 | cewek-cewek… kado cowok pekerja budget 12.500 | 70 | 1 | baru tercatat |
| post | 5 Nov 17.28 | satu hal apa… niat resign langsung batal | 66 | 0 | |
| post (Kerjaan) | 6 Nov 09.15 | misteri terbesar hari jumat pagi… | 226 | 0 | |
| post (in this economy) | 6 Nov 15.02 | downgrade gaya hidup paling kerasa… | 57 | 0 | |

- **Nimbrung di post segar yang pas niche = mesin views akun ini** (4.800 / 2.762 / 916 vs post sendiri 57–226), tapi
  **belum ada yang jadi pengikut**. Masalah konversi profil tetap terbuka (lihat pelajaran no. 3 di bawah).
- P2 ("kalimat paling horor di grup wa…") tidak ditemukan di profil; kemungkinan sudah diarsip pemilik.
- Balasan pemilik ke @nadisa_suna ("aamiin ya Allah…") sudah terkirim dan disukai nadisa.

## Ringkas

Akun dimulai dari nol pada Kamis 5 Nov sore (6 pengikut, belum ada utas, bio kosong). Dalam ±31 jam
sudah terbit **5 post** dan **3 komentar nimbrung**. Post sendiri baru mendapat 37–226 tayangan, dan empat
post pertama 0 interaksi. **Aset terbesar justru satu komentar nimbrung** di post `@mhdibda`: 2.762 tayangan,
9♥ (16+ di malam harinya), 8 share, 7 kunjungan profil, **tapi 0 pengikut baru**. Post terakhir
("seporsi kemenangan", pakai tren terukur + pertanyaan penutup) adalah yang pertama mendapat interaksi:
93 tayangan, 4♥, 1 balasan orang asing, padahal terbit tengah malam.

## Profil & persona

| Versi | Kapan | Niche | Suara | Catatan |
|---|---|---|---|---|
| v1 | 5 Nov sore | "Praktisi meja kerja & tech / ergonomi" (Nicho, pekerja teknis 12+ jam di layar) | gue/lo, dingin, cost-per-wear | Character bible lengkap (giliran 10): "markas" kamar kerja, ThinkPad + Dell 24" di monitor arm, trauma fisioterapi, 4 pilar produk ergonomi |
| **v2** | 5 Nov malam, setelah HANDOVER.pdf | **Pekerja layar: cari kerja / remote work / gaji & akhir bulan** (slot P2 Bayu di handover) | sinis-lucu, jujur | Bio opsi A: *"kerjanya depan layar, gajinya numpang lewat doang di m-banking."* Foto: meja kerja buatan Gemini (tidak ada di arsip) |

Profil terkunci di Gem (giliran 46): pembaca 22–35 th (Gen Z & milenial pekerja kantor/remote/freelance),
janji emosi **tawa · validasi · marah_bareng · menang**, median views 7 hari **57**.

> Suara belum konsisten. Bible v1 mewajibkan "gue/lo" dan melarang "kalian", tapi komentar memakai "gue"
> sementara post memakai "aku" dan "kalian". Perlu dipilih satu.

## Linimasa post & komentar

Waktu terbit diturunkan dari umur yang tampil di screenshot (≈).

| # | Terbit (≈ WIB) | Jenis | Teks | Tag | Angka terakhir terlihat | Screenshot |
|---|---|---|---|---|---|---|
| P1 | Kam 5 Nov 17.55 | post | "satu hal apa di hidup kalian sekarang yang paling ampuh bikin niat resign langsung batal dalam hitungan detik?" | – | 66 dilihat · 57 pemirsa · 0 interaksi (+15 jam) | `image(2)` |
| P2 | Kam 5 Nov 20.55 | post + utas 2 (1/2) | "kalimat paling horor di grup wa kerjaan pas jam pulang kantor itu bukan 'besok rapat pagi' tapi pas atasan ngetik 'boleh tolong cek sebentar?' …" | – | 37 · 36 · 0 (+12 jam) | `image(1)` |
| P3 | Jum 6 Nov 09.40 | post | "misteri terbesar hari jumat pagi itu bukan kerjaan yang numpuk / tapi kenapa badan … begitu denger kata jumat sore mendadak sembuh total kayak abis diganti sparepart ori" | Kerjaan | 226 tayangan · 0 interaksi (+5 jam) | `image(4)` |
| K1 | Jum 6 Nov ±14.45 | komentar di `@mhdibda` ("Ada yang tau Remote work Australia selain Upwork?", umur ±1 jam, 10 balasan) | "seek.com.au banyak bang, tantangan terberatnya cuma nahan diri biar gak ikutan jam tidur kangguru pas meeting pagi" (+ kartu link seek) | – | **2.762 dilihat · 2.292 pemirsa · 9♥ · 2 balasan · 2 repost · 8 share · 7 kunjungan profil · 0 pengikut** (+4 jam); 20.35: "merissalie_ dan 15 lainnya" menyukai | `image(13)`, `image(16)` |
| K2 | Jum 6 Nov ±14.30 | komentar di `@mehmed_mufti` ("cara bapak-bapak hilangkan stres", umur ±6 jam, 654 balasan) | "bengong di parkiran indomaret sambil nungguin es batu di kopi mencair" | – | 26 · 23 · 0 (+4 jam) | `image(11)`, `image(12)` |
| P4 | Jum 6 Nov ±15.30 | post | "downgrade gaya hidup paling keras in this economy itu bukan soal pindah dari mobil ke angkutan umum / tapi … kaos seratus ribuan aja harus nginep dulu di keranjang shopee dua minggu …" | in this economy | 57 tayangan (+3 jam) | `image(10)` |
| K3 | Jum 6 Nov ±20.33 | komentar di `@ochrstne` ("Seberpengaruh apa Claude buat lo?", umur ±2 jam, 103♥) | "sejak ada claude, waktu kerja gue 20 persen buat mikir logika sistem, 80 persen sisanya bu…" (terpotong di SS) | – | Dibalas pemilik post dalam 2 menit: *"Wkwk keceplosan apa bg? Nahan diri supaya usage ga full dan token habis?"* | `image(14)`, `image(16)` |
| P5 | Sab 7 Nov ±00.15 | post (Draf 1, giliran 46) | "kasih aku selamat dong warga, akhirnya di umur segini berhasil ngerasain seporsi kemenangan finansial / tadi siang pas pesen makan di warung padang udah berani nunjuk lauk rendang tambah perkedel tanpa nanya harga dulu ke abangnya. kalian minggu ini udah berhasil menang kecil-kecilan soal apa?" | ? | **93 tayangan · 4♥ · 1 balasan** (`@nadisa_suna`: curhat "berhasil lwti hr meski ta pny beras" + doa panjang) | `image(17)` |

Screenshot lain: `image.jpg` (profil awal 5 Nov 15.45), `image(3)` (letak kolom "Komunitas atau topik"),
`image(5)` (beranda 6 Nov 14.41: `@mehmed_mufti`, `@mhdibda`, `@sherlyouctavia` "in this economy" 4,1rb♥),
`image(6)` (kolom komentar `@mhdibda` sebelum nimbrung), `image(15)` (beranda 20.30: `@raflyzaka` Career
Advice, `@arucalla`, `@zxzndyy` UMKM Threads).
Catatan arsip: `image(7–9)` identik dengan `image(4–6)`, sehingga screenshot asli giliran 31 tidak ikut
tersimpan. `unnamed*` hanya ikon avatar.

## Pelajaran dari data akunmu sendiri (sampel masih sangat kecil)

1. **Nimbrung di post segar adalah pintu distribusi.** Komentar di post berumur ±1 jam dengan balasan masih
   sedikit mendapat 2.762 tayangan, sedangkan komentar sejenis di post berumur 6 jam dengan 654 balasan mendapat 26.
   Ini sejalan dengan aturan handover: nimbrung hanya di post ≤60 menit (U-AF-238).
2. **Komentar yang memberi info berguna di-share.** Jawaban konkret (seek.com.au) ditambah gong ringan
   menghasilkan 8 share. Ini cocok dengan temuan handover bahwa share digerakkan oleh "berguna" (×6,1, §31).
3. **Kunjungan profil belum jadi pengikut.** 7 kunjungan menghasilkan 0 follow, pola yang sama dengan R1 Sekar
   (334 kunjungan, 0 follow). Isi profil belum "menjanjikan" apa-apa yang konsisten dengan komentar yang
   membawa orang ke sana.
4. **Post tanpa pemicu balasan mati.** P1–P4 tidak memancing pembaca mengetik tentang dirinya, dan hasilnya
   0 interaksi. P5 memakai tren terukur dan pertanyaan penutup, dan menjadi post pertama yang mendapat interaksi.
5. **Topic tag** dianjurkan handover (U-AF-168), tapi data akunmu belum membuktikan "6× karena tag".
   P3 (tag, pagi) 226 vs P2 (tanpa tag, malam) 37 berbeda jam, isi, dan format, dengan n=1.
6. **Balasan hidup sore–malam, di TS yang kencang dan belum penuh** (11 Nov, 28 balasan mesin): sebelum 14.00 median
   37–71 views dan 0 dari 12 tembus 200; sesudah 14.00 median 214–1.351 dan 8 dari 13 tembus 200. TS dengan 10–39 balasan:
   6 dari 12 tembus 200; TS ≥ 40 balasan: 0 dari 7. Umur TS (0–180 menit) tidak memisahkan apa-apa. Mesin kini menyisakan
   5 dari 8 jatah balasan untuk 14.00–23.00.
7. **Post utama sepi di semua jam** (14 post ber-views: median 0–70, maks 226). Slot digeser ke jam terbit yang paling
   ramai di radar (malam), tetapi jam bukan penyebab utamanya. Rincian: `docs/kalibrasi/konten-ramai-jam-2026-11-11.md`.

## Catatan kritis: cara kerja mode Gemini vs handover

1. **Skor daftar cek dinilai sendiri.** Semua draf Gemini "LOLOS 7–9". Ini persis bias yang dibuktikan
   handover (K-02, K-20, U-AF-131: juri AI memuji tulisan sendiri). Di mesin Sekar, penulis dan juri
   dipisah, dan juri dikalibrasi ke data nyata (AUC 0,72). Di mode Gemini belum ada gerbang yang sungguhan.
2. **"Bukti" dari satu pasang post.** Contohnya klaim "37→226 = naik 6× karena tag", yang tidak bisa
   disimpulkan dari satu perbandingan.
3. **Akun pembanding diisi like satu post viral**, bukan rata-rata like per post seperti yang diminta
   Panduan Bagian 2.
4. **Tren yang dipakai adalah tren umum hasil mesin Sekar** (niche ibu/rumah tangga). Belum ada pengukuran
   like/akun untuk kata kunci niche-mu (resign, gaji, remote work). Gemini sendiri meminta screenshot 5–10
   post, tapi belum dilakukan.
5. **Beberapa draf mengarang pengalaman yang mengklaim hasil**, misalnya "cv temen dibedah pakai claude →
   sorenya ditelepon HRD". Ini mendekati "bukti palsu" yang dilarang Panduan §7. Cerita persona boleh;
   klaim bahwa suatu cara atau alat terbukti berhasil sebaiknya tidak dikarang.
6. **Awal chat (giliran 16) Gemini menyarankan link affiliate di utas ke-3** ("Delayed Hook-Trap").
   Ini bertentangan dengan handover dan sudah dikoreksi setelah HANDOVER.pdf diunggah.

## Rencana terakhir dari Gemini (giliran 48, belum terverifikasi dijalankan)

- Balas `@nadisa_suna` dengan nada hangat dan doa balik, tanpa lelucon (mirroring nada, U-AF-192).
  Ada 2 opsi teks di giliran 48.
- Balas `@ochrstne`. Ada 2 opsi di giliran 44.
- Sabtu 7 Nov 08.30–09.30: terbitkan Draf 1 ("kado cowok budget 12.500", tren 21.526 like/akun) atau
  Draf 2 ("gaji mungil", tren umur 0,3 hari).
- Evaluasi +2 jam (arsip bila 0 balasan orang lain **dan** views <57; catat angka dulu) dan +24 jam
  (BERHASIL = views ≥57 dan ≥5 balasan orang lain).

## Belum diketahui (perlu dikirim ulang)

- Apakah balasan ke `@nadisa_suna` dan `@ochrstne` sudah terkirim?
- Angka +24 jam P5 dan nasib P1–P4 (sudah diarsip atau belum).
- Apakah post Sabtu pagi sudah terbit, dan angkanya.
- Bio dan foto profil yang terpasang sekarang, serta jumlah pengikut terkini.

## Tema yang berhasil (analisis 27 Nov, pemilik "yang berhasil di topics tertentu ya")
Data `nicho.db` s/d 26 Nov 20.00: 37 post & 137 nimbrung ber-views. Tema dilabel Argon per baris (8 dicek acak, wajar); angka dihitung skrip.
- **Post: rekrutmen menang jelas.** Rekrutmen/cari kerja median **157** views (n 11; 2 dari 2 post >= 1.000: "proses rekrutmen" 4.200,
  "pelamar ... kabar ditolak" 2.100) vs tema lain median **40** (n 26), uji permutasi p = 0,006; post rekrutmen tersebar 9–26 Nov (bukan
  efek tanggal). Kantor 41 (n 12), uang 34 (n 7), keluarga 50 (n 2), publik 2 (n 3).
- **Nimbrung: tema utas tidak banyak membedakan** (median 62–169 per tema). 10 dari 18 nimbrung >= 1.000 ada di dunia kerja/uang
  (rekrutmen 3, kantor 5, uang 2), keluarga 3, AI 2.
- **Cara membalas lebih penting (dugaan, p ≈ 0,07–0,09):** info/pengalaman/empati tembus 200 views **40%** (n 81) vs celetukan **25%** (n 44);
  celetukan paling sering dipakai tapi median 71 vs 112. Pemenang besar = jawaban spesifik ala orang dalam: fakta BSU (19.900), "AI suka
  nambahin angka pencapaian" (14.900), "hitung gaji per jam" (4.300), "seek.com.au" (2.762), atau validasi yang menyebut momen pahit
  persisnya ("fase paling berat itu yang di tengah" 5.700, "harusnya kamu inisiatif dong" 3.600).
- Berkas kerja: scratchpad sesi 27 Nov (`tema/`), tidak di repo.

### Kolom komentar dibaca dengan Ridwan's Theory utuh (27 Nov, pemilik "baca komentarnya juga ga? ... disitulah ridwan theory dipake")
Dibaca lewat `baca.js post` (hanya membaca): 2 post terbaik (kini "Pelamar" **7,1 rb** views, "proses rekrutmen" 4,5 rb; 27 komentar) +
7 utas tempat nimbrung terbaik + 9 halaman balasan nicho. Temuan pokok: di 3 utas besar **balasan nicho = komentar dengan suka terbanyak**
(BSU 21 suka di utas 100 rb views; "fase" 129 di 88,8 rb; "brief atasan" 98 di 49 rb). Views nimbrung = jadi komentar teratas di utas yang meledak.
- **Post rekrutmen**: A lintas generasi (komentator mengingat lamaran 2000–2001 sampai fresh grad); B Survival (ongkos, izin kerja) + Belonging
  ("kita yang cuma cadangan"); C Predictive processing (pembuka mematahkan anggapan "ditolak itu wajar"), Stigmergy (ojol 60 rb, kemeja
  disetrika, 5 detik), Tribalisme pelamar vs HR/user, Liminality (fase cari kerja), Ritual ("X sekarang ngeri" dua kali menang), Antifragile
  (sanggahan "udah dari dulu kok" dijawab tenang); D Conflict + Stakes = marah bareng, bukan haru; E aman dikomentari karena musuhnya
  institusi tanpa nama, dan ditolak dibingkai sebagai salah proses, bukan gagal pribadi; F trauma yang sama dipetakan: digantung, di-PHP,
  alasan tak masuk akal, ongkos sendiri. **Komentar = setoran trauma** (15 dari 27 komentar cerita ditolak/dighosting sendiri).
- **Nimbrung pemenang**: balasan menyuarakan kalimat yang sedang ada di kepala kerumunan (C predictive processing + tribalisme): kontradiksi
  atasan ("harusnya kamu inisiatif dong"), momen pahit persis ("fase paling berat itu yang di tengah"), fakta yang membongkar hoaks (BSU),
  jejak bukti (seek.com.au, hitung per jam, AI nambah angka). Balasan ke nicho: "RELATE", "nahh ini", "bener lagi", lalu orang menyetor
  ceritanya sendiri. D Conflict/Surprise tenang; E nada dingin tanpa menggurui/melucu; F trauma: di-PHP atasan, ketipu hoaks bantuan, CV ditolak.
- Celetukan "wkwkwk" di utas yang sama tidak pernah jadi komentar teratas.

### Analisa ulang: pelajari manusianya (27 Nov, pemilik "pelajari manusianya bukan algoritmanya ... data nimbrung post nya apa, yg di qotes apa")
Data ditarik ulang lewat pembaca resmi (223 halaman, tanpa tanda pembatasan): 141 kasus nimbrung (140 utas terbaca, 127 dengan komentar
kerumunan, 55 berfoto/video, 94 dengan peringkat balasan nicho) + 42 post. Tiap kasus = utas + yang dikutip/ditunjukkan + komentar teratas +
balasan nicho + reaksi ke nicho; dilabel buta (tanpa views) dengan lensa RT A–F, lalu dicocokkan skrip. Uji ulang tanpa "balasan orang ke
nicho" (bocoran hasil) dilakukan; yang bertahan ditandai **kuat**.
- **Kuat: balasan yang menangkap manusianya.** Nyambung dengan maksud & suasana utas: tembus 200 views 45% (n 96) vs 9% (n 44); di subset buta
  27% vs 9%, p = 0,012. 17 dari 19 nimbrung >= 1.000 views dinilai nyambung.
- **Kuat: peran balasan.** Menjawab kebutuhan penulis utas / menyuarakan kerumunan / berbagi pengalaman: 41% (n 72) vs melucu, menasihati,
  meluruskan, menyimpang 26% (n 68); subset buta 30% vs 10%, p = 0,009. Menyimpang 0/8.
- **Dugaan:** kejutan (surprise) 56% vs 28% (p = 0,004, tetapi melemah di subset buta p = 0,17); utas memancing opini paling lemah (21%);
  kerumunan yang sedang bingung/bertanya 63% (n 11): ruang yang butuh jawaban.
- **Salah paham yang berulang (12 kasus terburuk):** ruangan sedang berdoa/mengaminkan/terharu/memeluk ("Cuma pengen keterima kerja",
  "Tos dulu kita sama", afirmasi interview, relawan nasi padang, korban di RS) lalu nicho memberi tips teknis, sindiran pajak, atau
  realita gaji; orang bernostalgia game lalu diingatkan cicilan; orang minta teknis sesama affiliator lalu dijawab dari sisi pembeli.
  Polanya: sudut akun (uang/kerja) dipaksakan ke ruangan yang butuh hal lain.
- **Setiap pemenang >= 1.000 punya luka bersama yang jelas** dan balasan nicho bicara ke luka itu: harapan palsu bantuan pemerintah,
  putus asa cari kerja sampai bergantung pada AI, titik terendah menganggur, atasan plin-plan, gaji habis di ongkos, merantau
  meninggalkan ortu, waktu habis di kantor sampai asing dengan keluarga.
- **Yang dikutip:** 9 nimbrung di utas yang MENGUTIP post orang lain, 3 tembus >= 1.000 (CV AI 14.900, "bertahan hidup karena AI" 1.200,
  1.000) vs 19/140 keseluruhan. Mesin melewati SEMUA utas kutipan sejak 10 Nov 19.55 (a8cc144) karena angka ramainya milik post yang
  dikutip. n kecil, tetapi utas kutipan = tempat orang bereaksi pada sesuatu; yang perlu diganti cara menilai ramainya, bukan dilewati.
- Post nicho: hanya 10 dari 42 punya komentar; peta manusia post ada di bagian sebelumnya.
- **Juri diuji & dikalibrasi (27 Nov, pemilik "pasang")**: nilai juri yang tersimpan untuk 128 balasan terkirim nyaris acak (cocok_konteks
  AUC 0,58, peluang 0,49). Definisi cocok_konteks nimbrung diganti ke sisi manusia (maksud & kutipan, suasana ruangan, kalimat kerumunan).
  Uji ulang 140 kasus, input sama, juri Vertex: sepakat dengan label "nyambung" 0,77 -> 0,85; tebak tembus 200 0,66 -> 0,68 (belum
  terbukti, 90% CI beda -0,03..0,07); pemenang >= 1.000 yang lolos ambang 7 tetap 16/19.

## 25 Des — pelapor bug + 3 bug dibetulkan (pemilik "kalau ada bug laporin ga sih ... atau bikin auto pemanggil", "selama di sesi ini pasang auto aja")
- **Sebelumnya bug tidak dilaporkan.** Journal 10 hari: 473 potret utas Lily gagal, 15x "database is locked", 2x pembaca Chrome rusak; tak satu pun masuk WA.
- **`alat/bug.py`** (timer `nicho-bug`, menit 07 & 37): galat yang mematikan jalan = lapor saat pertama; galat ringan/jaringan = lapor bila >= 3x/24 jam;
  bug sama diam 72 jam. WA berisi nomor, pemilik cukup menulis **"cek bug #N"** ke Claude -> `PYTHONPATH=. NICHO_DB=.../nicho.db python3 -m alat.bug lihat N`.
  Lalu claude2 dipanggil otomatis HANYA MEMBACA kode untuk mencari sebab (maks 3/hari); ia tidak mengubah kode (izin itu dicabut 25 Des).
  Putar ulang 10 hari: 6 bug berbeda, 14 kabar termasuk pengulangan. Batas: kalau pengirim WA-nya sendiri mati, laporan tidak sampai.
  Matikan: `sudo systemctl disable --now nicho-bug.timer`.
- **"database is locked"** (`otomat.bedah_titik`, `evaluasi_post_menonjol`): kursor daftar post terbuka selama otak berpikir; begitu proses lain menulis,
  tulisan berikutnya ditolak seketika. Akibatnya bedah post itu hilang (sudah ditandai selesai sebelum jalan). Dibetulkan `.fetchall()`; tes gagal di kode lama.
- **Potret utas Lily**: jam tidak dikirim, gagal sejak 27 Nov; satu utas tak terbaca juga tidak lagi menahan utas lain.
- **Pembaca Chrome**: keluaran rusak kini jadi galat rapi, bukan mematikan radar/nimbrung.
