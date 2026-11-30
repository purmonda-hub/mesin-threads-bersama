# Saringan pemenang, jam posting, jam balas, konten paling ramai (11 Nov 2026)

Permintaan pemilik 11 Nov: "setel ulang dan kalibrasi ulang, saring hanya untuk winning content, termasuk periksa juga jam
postingnya, jam balas, konten paling ramai apa". Semua angka di bawah dihitung dari DB mesin (`data/nicho.db`, `data/lab.db`)
dan hasil benchmark 11 Nov. Data radar baru 5 hari (7–11 Nov) dan kiriman sendiri puluhan, jadi **arah, bukan hukum**.
Pelabelan tema/bentuk/nada dikerjakan Gemini 4 Argon per post; jumlah dan median dihitung ulang dengan skrip (ringkasan
angka buatan Argon sendiri meleset, mis. median jam 05–08 ditulis 13.450 padahal 6.750, jadi tidak dipakai).

## 1. Saringan (gerbang juri) setelah disetel ulang

Masalah sebelum 11 Nov: tiap juri punya skala sendiri (Claude pelit, Gemini royal) tetapi gerbang memakai satu ambang, dan
butir `rt_lengkap` menolak pemenang dan pecundang sama banyaknya.

| Uji balik pada 68 post pasar berlabel (34 menang, 34 kalah) | Pemenang lolos | Pecundang lolos |
|---|---|---|
| Sebelum, juri Claude sendiri | 9% | 6% |
| Sesudah, juri Claude sendiri | 38% | 18% |
| Sesudah, juri Argon sendiri | 44% | 6% |
| Sesudah, panel (dua juri) | 32% | 15% |

Yang diubah (sudah terpasang, commit `e27cc6a` dan `8042af5`): skor `peluang` dan `arousal` digeser per juri ke ambang
Youden masing-masing (Claude lulus mulai 4/4, Argon 7/6), `rt_lengkap` dimatikan lewat berkas kalibrasi, ambang per janji
hanya dipakai bila tiap kelas ≥ 15 post. Catatan jujur: uji ini memakai post yang sama dengan yang dipakai menyetel
(in-sample), jadi angka nyatanya akan sedikit lebih rendah. Panel sekarang membuang ±85% pecundang tetapi masih ikut
membuang ±2 dari 3 pemenang: ia memilih, belum meramal.

Yang **dikonfirmasi tidak perlu diubah**, dari sampel yang sama (pemenang = di atas median akunnya sendiri, jadi ukuran akun
sudah dikontrol; tiga juri memberi label yang hampir sama):

| Janji emosi post | Menang | Kalah | % menang |
|---|---|---|---|
| kepo | 9 | 2 | 82% |
| marah bareng | 4 | 1 | 80% |
| validasi | 10 | 6 | 62% |
| tawa | 2 | 4 | 33% |
| info | 7 | 20 | 26% |

Ajakan/lingkup umum 58% menang, sempit 39%. Jadi larangan janji `tawa`/`info` untuk post utama, gerbang lingkup sempit,
dan pengecualian arousal untuk kepo/marah bareng/gemas tetap berlaku.

## 2. Jam posting

Radar, 562 post unik (terakhir terlihat pada umur 2–72 jam), menurut jam terbit WIB:

| Jam terbit | n | Median suka | ≥ 1.000 suka | ≥ 100 balasan |
|---|---|---|---|---|
| 00–05 | 68 | 76 | 22% | 21% |
| 05–08 | 58 | 171 | 33% | 22% |
| 08–11 | 64 | 167 | 27% | 27% |
| 11–14 | 79 | 147 | 22% | 32% |
| 14–17 | 95 | 144 | 29% | 28% |
| 17–20 | 86 | 218 | 28% | 27% |
| 20–22 | 64 | 340 | 33% | 33% |
| 22–24 | 48 | 266 | 31% | 33% |

Malam (20–24) dan subuh–pagi (05–08) paling kuat, 11–14 paling lemah di jam aktif, dini hari paling buruk. Selisihnya
sedang (22% vs 33%), bukan lipat ganda. Radar memuat post yang sudah tersaring beranda, jadi ini jam terbit post yang
**kelihatan**, bukan peluang semua post.

Post utama nicho sendiri (14 post ber-views): median 0–70 views di semua jam, maksimum 226. **Jam bukan penyebab post utama
sepi**; penyebabnya distribusi akun (lihat `docs/progres/riset-0-views.md`). Menggeser jam tidak akan menyembuhkan itu.

**Diubah:** slot post `06:00, 09:30, 13:00, 16:30, 20:00` → **`06:00, 09:30, 15:00, 18:30, 21:45`** (jumlah tetap 5/hari,
jeda ≥ 3 jam). Radar pra-slot ikut digeser (05.15, 08.45, 14.15, 17.45, 21.00). Slot kutipan: 06:00 dan 15:00.

## 3. Jam balas (nimbrung)

Balasan mesin nicho yang sudah punya views (28), menurut jam kirim:

| Jam kirim | n | Median views | Tembus 200 views |
|---|---|---|---|
| 05–08 | 4 | 37 | 0 |
| 08–11 | 4 | 40 | 0 |
| 11–14 | 4 | 71 | 0 |
| 14–17 | 6 | 214 | 3 |
| 17–20 | 2 | 1.351 | 1 |
| 20–24 | 5 | 281 | 4 |
| 00–05 | 3 | 42 | 1 |

Sebelum 14.00: 0 dari 12 tembus 200 views. Sesudah 14.00: 8 dari 13. Ini bukan sekadar karena TS sore lebih kencang: pada
TS dengan laju yang sama (≥ 0,5 suka/menit), balasan pagi–siang 0 dari 7, sore–malam 4 dari 7.

Keadaan TS saat kita masuk (19 balasan yang TS-nya ada di radar + 3 yang tercatat manual):

| Keadaan TS | n | Median views balasan kita | Tembus 200 |
|---|---|---|---|
| < 10 balasan | 3 | 38 | 0 |
| 10–39 balasan | 12 | 142 (10 yang dari radar) | 6 |
| ≥ 40 balasan | 7 | 51 (6 yang dari radar) | 0 |
| laju < 2 suka/menit | 8 | 38–62 | 0 |
| laju ≥ 2 suka/menit | 11 | 96 | 4 |
| umur TS < 45 menit | 7 | 112 | 2 |
| umur TS 45–90 menit | 4 | 50 | 0 |
| umur TS 90–180 menit | 7 | 96 | 2 |

Yang terbaca: balasan hidup bila masuk **sore–malam**, ke TS yang **sedang kencang (≥ 2 suka/menit)** dan **belum penuh
(10–39 balasan)**. Umur TS sendiri tidak memisahkan apa-apa di rentang 0–180 menit. TS berbentuk pertanyaan: 2 dari 7
tembus 200, tidak lebih baik dari yang bukan pertanyaan (4 dari 14).

**Diubah:**
- `batas.nimbrung_pagi` di `konfig/jadwal.json`: sebelum 14.00 paling banyak 3 balasan, 5 sisanya untuk 14.00–23.00.
- `tulis.skor_ts`: TS yang sudah ≥ 40 balasan turun urutan (×0,5). Bukan larangan, karena n kecil.
- `kirim.kirim` sekarang mencatat keadaan TS saat dibalas (`target_teks`, `target_umur_menit`, `target_balasan`). Sebelumnya
  kolom itu kosong untuk kiriman mesin, sehingga tabel di atas harus dirakit dari radar. Kiriman lama diisi ulang dengan
  `kirim.lengkapi_ts`.

Mesin lab (`sintenasmanee_`): 23 balasan ber-views, median 5–9 views di semua jam (satu-satunya yang menonjol 674 views,
jam 12). Tidak ada pola jam, jadi **jadwal lab tidak diubah**. Masalah lab bukan jam.

## 4. Konten paling ramai

Bahan: 170 post paling banyak disukai di radar 7–11 Nov (≥ 1.300 suka).

| Tema | n | Median suka | Median balasan | Balasan per 100 suka | Repost per 100 suka |
|---|---|---|---|---|---|
| Aksi/demo 10 Nov (laporan, seruan) | 50 | 6.950 | 59 | 0,8 | 27,7 |
| Sindiran politik/pejabat/pajak | 23 | 6.600 | 206 | 3,1 | 14,8 |
| Kerja, gaji, ekonomi pribadi | 19 | 4.900 | 516 | 11,6 | 3,9 |
| Isu luar negeri | 16 | 4.300 | 760 | 12,9 | 3,3 |
| Keseharian, layanan publik | 15 | 7.000 | 526 | 2,8 | 6,6 |
| Keluarga, pasangan, pengasuhan | 15 | 4.400 | 464 | 12,5 | 2,6 |
| AI/teknologi | 12 | 2.250 | 66 | 3,4 | 5,0 |
| Hiburan, meme, seleb | 11 | 10.000 | 253 | 2,6 | 5,7 |
| Doa/solidaritas | 7 | 13.600 | 387 | 2,4 | 16,8 |

| Bentuk | n | Median suka | Balasan per 100 suka |
|---|---|---|---|
| Pernyataan | 75 | 7.200 | 2,8 |
| Info/kabar | 30 | 4.250 | 1,7 |
| Ajakan | 25 | 4.900 | 0,8 |
| Cerita pribadi | 21 | 6.900 | 7,0 |
| Pertanyaan terbuka | 19 | 4.400 | 22,4 |

Yang terbaca:

1. **Minggu ini yang paling ramai adalah politik dan aksi**: 89 dari 170 (52%), median 6.400 suka. Tetapi orang
   **me-repost, tidak membalas** (20 repost dan 1,4 balasan per 100 suka). Ini berasal dari Gibran mundur + demo Hari
   Pahlawan; minggu depan komposisinya bisa lain.
2. **Di luar politik, yang paling tinggi adalah cerita pribadi** (14 post, median 8.850 suka, 9,9 balasan per 100 suka),
   lalu keseharian yang bikin gemas (BPJS, abang roti).
3. **Tempat orang mengetik balasan**: pertanyaan terbuka (22 balasan per 100 suka), kerja/gaji (11,6), keluarga (12,5).
4. Nada: marah 66 post (39%), lucu 36, haru 24 (median suka tertinggi, 10.600). Dibanding 106 post sepi (< 50 suka setelah
   ≥ 6 jam): marah 39% vs 7%, datar 9% vs 31%. **Datar hampir tidak pernah ramai.**
5. Panjang: 94 dari 170 di bawah 120 karakter, tetapi median suka tertinggi di 120–300 karakter (7.200). Pendek bukan syarat.

Hati-hati dengan perbandingan ramai vs sepi: 88 dari 106 post sepi berasal dari pencarian kata kunci niche akun ini,
sehingga "tema kerja 50% dari yang sepi" sebagian besar cermin cara radar mencari, bukan bukti tema kerja kalah. Angka
yang mengontrol ukuran akun ada di bagian 1 dan arahnya berbeda (kepo 82% menang).

Untuk mesin, semua ini **sudah sejalan** dengan prompt penulis sejak 10 Nov (emosi pendorong, tunggangi tren besar lewat
keresahan sehari-hari, hindari info datar, ajakan untuk semua pembaca). Tidak ada aturan penulis baru yang ditambahkan dari
analisis ini; yang berubah hanya jam dan pemilihan TS.

## 5. Yang belum terjawab

- Apakah balasan di TS pertanyaan terbuka/kerja/keluarga memberi views lebih banyak daripada balasan di TS politik. Datanya
  baru bisa dihitung setelah pencatatan keadaan TS (bagian 3) berjalan beberapa hari.
- Efek jam untuk post utama nicho tidak bisa diukur selama post utama nyaris tidak didistribusikan.
- Ulangi analisis ini setelah ±2 minggu data: `radar` per jam terbit, `post` + `angka` per jam kirim dan keadaan TS.
