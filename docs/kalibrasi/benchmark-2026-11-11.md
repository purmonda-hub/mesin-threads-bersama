# Benchmark model 11 Nov 2026: Gemini 4 Carbon vs Gemini 4 Argon vs Claude (akun 2)

Pemicu: pemilik, "gemini carbon baru saja rilis, tolong buatkan benchmark baru". Alat: `python -m alat.benchmark juri|penulis`
(`alat/benchmark.py`). Carbon (`gemini-4-carbon`, rilis 10 Nov) dipanggil lewat Vertex proyek `nicho-otak-261107`. Codex tidak
ikut (kredit habis sampai 11 Nov 19.35). Data mentah: `data/benchmark/juri-2026-11-11-1054.json`, `penulis-2026-11-11-1103.json`
(di VPS, tidak ikut git).

## 1. Sebagai juri (menebak menang/kalah secara buta)

68 post pasar niche (34 menang, 34 kalah; sampel & urutan sama dengan kalibrasi 8 Nov), rubrik juri yang sama (versi 10 Nov,
sudah memuat `arousal` dan `lingkup`). AUC: 0,5 = acak.

| Model | AUC peluang | AUC arousal | AUC peluang+arousal | Detik per 20 post | Token keluar (4 panggilan) |
|---|---|---|---|---|---|
| Claude akun 2 (`claude-fable-5-2`) | 0,715 | 0,765 | 0,747 | 44 | 17.537 |
| Gemini 4 Argon | 0,723 | 0,736 | 0,736 | 68 | 14.424 |
| Gemini 4 Carbon | 0,721 | 0,732 | 0,728 | 340 | 21.358 |

Gabungan: tiga model 0,732 (peluang) / 0,763 (arousal); Claude + Argon 0,736 / 0,769. Dengan n=68 selisih ±0,01 adalah derau.
**Carbon setara Argon dalam ketepatan dan 5× lebih lambat.** Skor `arousal` lebih tajam daripada `peluang` di ketiga model.

## 2. Uji balik gerbang mesin pada sampel yang sama

| Juri | Pemenang lolos gerbang post | Pecundang lolos | Ambang peluang terbaik | Penolak pemenang terbanyak (dari 34) |
|---|---|---|---|---|
| Claude | 9% | 6% | ≥4 (91% vs 47%) | rantai RT belum lengkap 23 · peluang<6 19 · arousal<6 18 · lingkup sempit 11 |
| Argon | 44% | 12% | ≥7 (52% vs 17%) | arousal<6 13 · peluang<6 12 · RT 8 · sempit 7 |
| Carbon | 29% | 9% | ≥4 (94% vs 55%) | peluang<6 15 · arousal<6 14 · sempit 11 · RT 9 |

Butir per butir (menang vs kalah): `lingkup = sempit` 21–32% vs 44–50%; `arousal ≥ 6` 26–56% vs 9–21%; `peluang ≥ 6` 44–65% vs
18–47%. Arah tiap butir benar, tetapi ambang yang sama untuk semua juri tidak cocok: Claude memberi angka jauh lebih rendah.
Karena juri tidak menilai tulisan sekeluarga, draf Gemini selalu dinilai Claude dan nyaris tidak pernah lolos.
**Ambang gerbang per juri: diterapkan 11 Nov siang** atas permintaan pemilik ("setel ulang dan kalibrasi ulang"); hasil uji
baliknya di [`konten-ramai-jam-2026-11-11.md`](konten-ramai-jam-2026-11-11.md) bagian 1.

## 3. Sebagai penulis

Brief pasar yang sama (11 Nov ±11.00: tren Gibran mundur, 14 miliar influencer, demo), 2 jalan × 4 draf = 8 draf per model,
di salinan DB. Tiap draf dinilai juri di luar keluarganya.

| Penulis | Lolos | Peluang | Arousal | Tebak AI | Cringe | Karakter | Detik/panggilan | Dinilai oleh |
|---|---|---|---|---|---|---|---|---|
| Claude akun 2 | 5/8 | 6,9 | 6,9 | 4,6 | 1,4 | 329 | 49 | Argon + Carbon |
| Gemini 4 Argon | 2/8 | 4,9 | 5,5 | 5,0 | 2,2 | 322 | 48 | Claude |
| Gemini 4 Carbon | 0/8 | 3,6 | 3,9 | 6,6 | 3,1 | 360 | 129 | Claude |

Yang adil dibandingkan langsung hanya **Argon vs Carbon** (sama-sama dinilai Claude): Carbon lebih rendah di semua butir, lebih
terasa AI (6,6 vs 5,0), dan 2,7× lebih lambat. Claude vs Gemini **tidak** apple-to-apple di tabel ini karena jurinya berbeda
(juri Gemini lebih royal, lihat bagian 2); perlu juri ketiga (Codex) untuk itu. n=8 per model: petunjuk, bukan putusan.

## 4. Benchmark ulang di sampel baru + keputusan juri (11 Nov siang)

Pemilik: "rekomendasinya gunakan berdasarkan data saja, dan jika paling banyak winning argon ya pake argon aja, kalau perlu
coba pake carbon untuk penjuri lalu kita benchmark lagi".

Angka di bagian 2 diuji pada post yang sama dengan yang dipakai menyetel ambang. Supaya adil, dikumpulkan **sampel uji baru**
lewat Apify (26 kata kunci: 13 niche + 13 umum seperti mertua, kontrakan, bpjs, pajak, demo; 123 post yang tidak ada di sampel
8 Nov, 82 berlabel = 41 menang + 41 kalah). Ketiga juri menilainya buta dengan **ambang yang dikunci dari sampel lama**
(Claude 4/4, Argon 7/6, Carbon 4/6). Berkas: `data/benchmark/juri-2026-11-11-1231.json`,
`data/kalibrasi/sampel-uji-2026-11-11.json` (di mesin, tidak masuk git).

| Juri, gerbang penuh | Sampel lama (34/34) | Sampel uji baru (41/41) | Gabungan (75/75) | Dari yang lolos, menang |
|---|---|---|---|---|
| **Gemini 4 Argon** | 15 menang · 2 kalah | 23 · 3 | **38 · 5** | **88%** |
| Claude akun 2 | 13 · 6 | 25 · 4 | 38 · 10 | 79% |
| Gemini 4 Carbon | 11 · 3 | 19 · 3 | 30 · 6 | 83% |
| Claude + Argon dirata-rata (susunan lama) | 11 · 5 | 21 · 4 | 32 · 9 | 78% |

AUC peluang di sampel baru: Claude 0,872, Argon 0,871, Carbon 0,871 (sampel lama 0,715–0,723). Sampel baru lebih mudah:
pemenangnya post viral (median 4.543 suka), pecundangnya post biasa (median 3 suka); di kata kunci niche saja AUC 0,81–0,82.
Ambang terbaik tiap juri tidak bergeser ketika dihitung ulang dari gabungan 150 post.

Yang terbaca:
- **Ketiga juri sama tajamnya mengurutkan** (AUC nyaris kembar). Bedanya di gerbang: Argon meloloskan pemenang sebanyak
  Claude tetapi pecundangnya separuh (5 vs 10 dari 75). Selisih 5 post belum bermakna secara statistik, tetapi arahnya sama
  di kedua sampel.
- **Merata-rata Claude + Argon lebih buruk daripada Argon sendirian** di kedua sampel (pemenang lebih sedikit, pecundang
  lebih banyak).
- **Carbon tidak memberi apa-apa sebagai juri**: pemenang yang lolos lebih sedikit (30 vs 38), pecundang setara, dan lebih
  lambat (95 dtk vs 86 dtk per 20 post di jalan ini; 5× di jalan pagi).
- Butir `cringe` dan `tebak_ai` menolak pemenang dan pecundang hampir sama banyak (Argon: cringe 8 vs 7, tebak_ai 5 vs 6).
  Keduanya dibiarkan karena itu selera pemilik (8 Nov) dan post pasar ditulis manusia, jadi data ini tidak bisa menguji
  "terasa AI" pada draf mesin.

**Diterapkan:**
- Juri harian = **Argon saja** (`tulis.JURI_BAWAAN = 'vertex|codex'`; Codex hanya cadangan bila Vertex gagal fatal).
- ~~Gemini berhenti menulis~~ **dibatalkan pemilik ±13.0x** ("gemini tetap tulis lah kan beda prompt"): penulis tetap
  Claude + Gemini (+ Codex bila kreditnya ada), 3 draf post / 2 draf balasan per penulis per putaran. Draf Gemini ikut
  dinilai Argon: uji silang 30 draf ([`uji-penulis-2026-11-11.md`](uji-penulis-2026-11-11.md)) tidak menunjukkan Argon
  menganakemaskan draf sekeluarganya (meloloskan 6 dari 20 draf Gemini; Claude meloloskan 12 dari 20 yang sama). Claude
  tidak menjuri karena meloloskan 10 dari 10 drafnya sendiri.
- **Rekomendasi kartu WA murni data**: `usulan.skor_data` = peluang + arousal tertinggi. Pada 150 post itu rumus ini
  memisahkan pemenang paling baik (AUC 0,73–0,75 di sampel lama, 0,89–0,90 di sampel baru); rumus lama peluang − 0,5 × cringe
  paling buruk (0,64–0,66). Dari tiga post acak berlabel campur, pilihan teratas rumus ini adalah pemenang 74% (sampel lama)
  dan 87% (sampel baru) dengan juri Argon; tebakan acak 50%. Tiruan selera lewat model dibuang: pada 6 keputusan pemilik
  yang punya ≥ 2 pilihan ia cocok 3 kali, skor peluang juri cocok 5 kali.
- Uji nyata susunan baru di salinan DB (12.4x): 5 draf Claude dinilai Argon dalam 135 detik, 3 lolos.

**Yang belum terbukti:** untuk **balasan**, skor juri tidak meramal views (rho 0,02 pada 16 balasan terkirim). Yang terbukti
menggerakkan views balasan baru jam dan keadaan TS (`konten-ramai-jam-2026-11-11.md` bagian 3). Pembuktian untuk post
sendiri juga belum ada, karena post utama akun ini belum didistribusikan.

## 5. Opus 5.5 vs Fable 5.2 vs Argon vs Carbon (11 Nov sore)

Pemilik: "aku baru ingat kan ada fable 5.2, tolong benchmark lagi opus 5.5 argon carbon dan fable 5.2".
Catatan penting: semua hasil berlabel "Claude" di bagian 1–4 dan di `uji-penulis-2026-11-11.md` sebenarnya **Fable 5.2**
(model bawaan akun Claude kedua). Yang baru diuji di sini adalah Opus 5.5 (`claude2:claude-opus-5-5`).

### Sebagai juri (dua sampel pasar yang sama, ambang tiap juri dikunci dari sampel penyetel)

| Juri | Sampel penyetel (34/34) | Sampel uji (41/41) | Gabungan (75/75) | Dari yang lolos, menang | AUC peluang gabungan |
|---|---|---|---|---|---|
| **Gemini 4 Argon** | 15 menang · 2 kalah | 23 · 3 | **38 · 5** | **88%** | 0,810 |
| Fable 5.2 | 13 · 6 | 25 · 4 | 38 · 10 | 79% | 0,804 |
| Opus 5.5 | 13 · 7 | 22 · 3 | 35 · 10 | 78% | 0,770 |
| Gemini 4 Carbon | 11 · 3 | 19 · 3 | 30 · 6 | 83% | 0,807 |

Ambang Opus: peluang ≥ 5, arousal ≥ 4. Opus tidak lebih tajam daripada Fable (AUC sampel uji 0,811 vs 0,872) dan
tidak mengalahkan Argon di gerbang. Juri harian tetap Argon.

### Sebagai penulis (brief pasar 11 Nov ±17.0x, 10 draf per model, semua draf dinilai semua juri)

| Penulis | Lolos menurut Argon | menurut Fable | menurut Opus | Terasa AI menurut Argon | Detik per panggilan |
|---|---|---|---|---|---|
| Fable 5.2 | 6/10 | 10/10 | 9/10 | 3,7 | 56 |
| Opus 5.5 | 5/10 | 5/10 | 3/10 | 4,4 | 60 |
| Gemini 4 Argon | 1/10 | 4/10 | 1/10 | 5,5 | 61 |
| Gemini 4 Carbon | 1/10 | 0/10 | 1/10 | 6,0 | 258 |

Carbon sebagai juri hanya menilai separuh draf (satu panggilan gagal HTTP 429), jadi kolomnya tidak ditampilkan.
Digabung dengan uji siang (juri Argon): Fable 12/20, Argon 5/20, Carbon 3/20; Opus baru 5/10.

Yang terbaca:
- **Fable 5.2 penulis terbaik di kedua uji**, juga yang paling tidak terasa AI menurut keempat juri. Opus dekat di
  belakangnya (5/10) dengan gaya lebih haru; tidak ada alasan mengganti penulis Claude dari Fable ke Opus.
- Fable meloloskan 10 dari 10 drafnya sendiri lagi (Argon: 6), sedangkan Opus keras pada drafnya sendiri (3/10).
- **Tulisan Gemini kalah menurut semua juri** di kedua uji. Di mesin sejak 14.45: Fable 3 lolos dari 4 draf, Argon 1 dari
  4, Carbon 0 dari 2.
- **Carbon lambat sekali di mesin**: 2 panggilan menulis balasan rata-rata 438 detik (Fable/Argon di bawah 1 menit), dan
  di uji ini satu panggilannya kena HTTP 429. Carbon dan Argon memakai kuota project Vertex yang sama, jadi limit Carbon
  berisiko ikut menjatuhkan juri.

Berkas: `data/benchmark/juri-2026-11-11-1659.json`, `-1703.json` (Opus), dan teks 40 draf di bawah.

### Tulisan Opus 5.5 (urut skor Argon)

**1.** Argon: LOLOS, peluang 7, arousal 7, AI 2

> tiap bilang mau resign, jawabannya selalu sama: sabar dulu, cari yang pasti dulu, zaman lagi susah
> minggu ini wapres resign duluan
> aku masih di sini, nyicil utang sambil nunggu yang pasti itu
> kalian udah berapa lama nyimpen niat resign yang gak pernah jadi?

**2.** Argon: LOLOS, peluang 6, arousal 8, AI 3

> rumah sakit itu tempat orang nunggu kabar paling penting di hidupnya
> ada yang nunggu istrinya lahiran, ada yang nunggu bapaknya keluar dari icu
> terus gas air mata ditembakin sampai depan situ
> kalian pernah nunggu keluarga di rumah sakit semalaman kan, kebayang gak rasanya?

**3.** Argon: LOLOS, peluang 7, arousal 7, AI 1

> aku masih suka nginepin barang di keranjang shopee dua minggu dulu, takut nyesel beli
> barangnya bukan yang mahal, kadang cuma sendal
> sementara timeline seharian isinya angka 14 miliar
> barang di keranjang kalian yang udah nginep paling lama apa?

**4.** Argon: LOLOS, peluang 6, arousal 7, AI 2

> yang masih bilang demo itu kerjaan pengangguran, coba buka slip gaji bulan ini
> liat baris potongan pph21
> banyak yang turun kemarin ngurus cuti dulu, terus besok paginya tetap masuk kerja kayak biasa
> potongan paling gede di slip gaji kalian baris apa?

**5.** Argon: LOLOS, peluang 6, arousal 7, AI 2

> yang bikin aku diem lama hari ini justru hal kecilnya
> orang yang gak saling kenal ngirim gosend makanan buat yang lagi nungguin 138 kawannya yang masih ditahan di polda
> gak ada yang nyuruh, gak ada yang bayar
> kalian pernah ditolong orang asing pas lagi susah? ditolong pakai apa?

**6.** Argon: gagal, peluang 5, arousal 6, AI 6 (peluang 5<6; tebak_ai 6>5)

> minggu ini wapres resign, sementara banyak dari kita surat resignnya udah nginep di draft dari tahun lalu
> bukan karena betah. karena cicilan masih jalan dan utang belum lunas
> dia yang janji 19 juta lapangan kerja. kita cuma butuh satu yang cukup buat berhenti mikir akhir bulan
> surat resign kalian udah berapa lama nginep di draft?

**7.** Argon: gagal, peluang 5, arousal 6, AI 7 (peluang 5<6; tebak_ai 7>5)

> yang bilang demo itu kerjaan pengangguran, coba lihat siapa aja yang turun kemarin
> banyak yang ngurus cuti dulu, besok paginya udah duduk lagi depan laptop kayak gak terjadi apa-apa
> salah satu yang mereka urusin itu potongan pph21, baris di slip gaji yang tiap bulan kita lihat terus kita diemin
> kalian pernah ngitung berapa yang hilang sebelum gaji sampai rekening?

**8.** Argon: gagal, peluang 5, arousal 5, AI 6 (peluang 5<6; tebak_ai 6>5; arousal 5<6)

> in this economy aku masih nginepin barang 80 ribu di keranjang dua minggu sebelum berani checkout
> terus timeline penuh angka 14 miliar
> konteks persisnya aku belum paham, tapi aku paham kenapa orang pada kesel
> kalian barang termurah yang sampai sekarang masih nginep di keranjang apa?

**9.** Argon: gagal, peluang 3, arousal 4, AI 7 (peluang 3<6; tebak_ai 7>5; tidak aman diakui; cringe 6>4; lingkup sempit; arousal 4<6)

> 138 orang masih ditahan di polda, dan yang ngurus makan mereka ternyata warga biasa
> ada yang buka posko logistik, yang lain ngirim makanan lewat ojol buat yang nunggu di depan
> gak ada yang nyuruh, gak ada yang bayar
> inilah yang bikin aku masih betah tinggal di sini meski biaya hidupnya makin berat
> kalian kemarin bantu dalam bentuk apa, sekecil apa pun?

**10.** Argon: gagal, peluang 2, arousal 4, AI 8 (peluang 2<6; cocok_konteks 5<7; tebak_ai 8>5; cringe 7>4; arousal 4<6)

> dari semua berita semalam, yang paling bikin aku gak bisa tidur itu gas air mata yang sampai depan rumah sakit
> bukan soal politiknya
> kepikiran orang yang lagi nungguin keluarganya dirawat, terus kena asap yang gak pernah mereka pilih
> punya anak kecil di rumah bikin aku gak sanggup baca beritanya sampai habis
> kalian semalam bisa tidur?

## Kesimpulan

- Tidak ada alasan memindah juri atau penulis ke Carbon sekarang: tidak lebih tepat, tulisannya dinilai lebih buruk daripada
  Argon oleh juri yang sama, dan jauh lebih lambat.
- Harga Carbon per token tidak diperiksa. Lewat `agy` (langganan Ultra) biaya bukan soal, tapi kelambatannya tetap.
- Ulangi `python -m alat.benchmark penulis --model claude2,vertex:gemini-4-argon,vertex:gemini-4-carbon,codex` setelah kredit
  Codex kembali supaya ada juri netral.
