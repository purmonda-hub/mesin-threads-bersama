# Analisa konten: pasar (radar), nicho, Sekar/Tiwi — 24 Nov 2026

Pertanyaan pemilik: post & komentar seperti apa yang lebih banyak engagement; profil persona cewek (akun baru) seperti apa
yang berpotensi. Label per post (peran penulis, gender tersirat, format, emosi, topik) dibuat Argon, semua hitungan oleh kode.

## Cara & batas
- Pasar: 217 post Threads Indonesia non-politik, non-centang, >= 500 suka (semua umur) vs 60 post sepi (<= 5 suka, diambil radar
  >= 1 hari setelah terbit). Radar bias ke post yang sedang ramai; sebagian besar pasangan sepi berupa info/akun jualan.
- Nicho: 15 post utama >= 24 jam (13–22 Nov) dan 75 komentar >= 24 jam (12–22 Nov). Sampel kecil: baca sebagai petunjuk.
- Sekar/Tiwi: kutipan handover 19 Nov sore (angka utama dicocokkan ulang ke teks; tidak semua angka rinci dicek).

## 1. Post pasar: viral (217) vs sepi (60) — DIKOREKSI 24 Nov (uji Fisher, 16 ciri, batas Bonferroni p < 0,0031)
| Ciri | Viral | Sepi | p | Status |
|---|---|---|---|---|
| Orang pertama | 131/217 | 21/60 | 0,0007 | KUAT (lebih sering di viral) |
| Info | 24/217 | 22/60 | <0,0001 | KUAT (lebih sering di sepi) |
| Kepo | 25/217 | 19/60 | 0,0005 | KUAT (lebih sering di sepi) |
| Emosi haru | 39/217 | 2/60 | 0,0034 | indikasi (tipis di luar batas) |
| Marah bareng | 54/217 | 7/60 | 0,034 | indikasi |
| Keluhan umum | 22/217 | 1/60 | 0,035 | indikasi |
| Cerita kejadian | 43/217 | 5/60 | 0,052 | belum terbukti |
| Kutipan orang lain | 31/217 | 3/60 | 0,073 | belum terbukti |
| Penulis tersirat istri | 16/217 | 1/60 | 0,13 | belum terbukti |
| Validasi / curhat / rumah tangga / gender cewek / pertanyaan / penutup tanya / angka | | | 0,15–0,88 | belum terbukti |

Post viral bersuara cewek median 1.850 suka (n=24), cowok 1.500 (n=9), tidak jelas 2.700 (n=184): suara cewek TIDAK lebih tinggi
di antara post viral. Tidak ada post viral berlabel yang menyebut mertua. Kelompok sepi banyak berisi info/akun jualan, jadi
"info kalah" sebagian cerminan cara sampel diambil. Label dibuat satu model tanpa pemeriksaan silang.
Contoh viral bersuara cewek: suami diajak rekan kerja ke Puncak (14,9 rb suka), kerja pertama sesudah 6 th IRT (14 rb), mainan
suami = Claude (13 rb), lampu kamar mandi & ucapan suami (11,8 rb), LDM & 70 rb hasil antar barang (11,6 rb).

## 2. Nicho: post utama
- Bentuk "X sekarang ngeri / makin …" (vonis + daftar kejadian + tanya): 157, 188, 4.200, 195, 56, 244, 751 (n=7, median 195).
  Post lain: 22, 104, 44, 21, 97, 126, 316, 34 (n=8, median ±70). Hampir semuanya topik Loker dan jam malam/siang, jadi bentuk, topik, dan jam
  tercampur; satu post 4.200 views tidak memengaruhi median tapi n=7 vs 8 tetap kecil.
- Jam: 20.5x–21.0x dan 13.2x terbaik; pagi 09.58 lemah. Skor peluang 7 > 6 (lihat `alat/ambang.py`).

## 3. Nicho: komentar (75)
| Ciri saat masuk | Median views | n |
|---|---|---|
| Umur utas 31–60 menit | 120 | 20 |
| 11–30 menit | 79 | 39 |
| <= 10 menit | 16 | 12 |
| Utas sudah 3–9 balasan | 122 | 24 |
| Utas 0–2 balasan | 52 | 40 |
| Ada angka di komentar | 202 | 17 |
| Tanpa angka | 74 | 58 |
Top: "hitung gajinya per jam…" 4.300, "35,4 juta itu kolom penjualan…" 1.600: menjawab langsung isi post dengan hitungan/fakta
spesifik. Komentar bergaya cerita "aku" jarang (n=3) dan sepi.

## 4. Sekar (cewek, istri/ibu, 29, anonim) vs Tiwi (lajang, MUA)
- Sekar 4 breakout (terbesar S1 18 Nov 1,16 juta views/47.366 suka); Tiwi 0 breakout (menurut ringkasan Argon; angka 7,9 rb Tiwi dan post R1/E Sekar
  belum dicocokkan ke teks), hit awal didorong Instagram + komunitas Makeup/Wedding. Dua akun satu tim = bukan uji persona.
- Yang menang: cerita kejadian rumah tangga kecil + benda/angka uang + kutipan orang ketiga; HARU 6/10 post >= 20 suka vs 1/27.
- Konversi profil Sekar: 2.673 kunjungan -> 11 follow (0,4%); hits besar tidak otomatis jadi pengikut.

## 5. Rekomendasi persona cewek (bila dibuat)
DUGAAN, bukan temuan: data pasar belum membuktikan suara istri/cewek menang (lihat §1); dasarnya hanya Sekar.
- Istri muda 27–30, 1 anak kecil, suami yang jadi bahan cerita, uang pas-pasan, kerja dari rumah/lepas. Cerita kejadian rumah
  tangga kecil (haru/marah bareng) + kutipan + angka uang; tidak dikunci profesi (Tiwi terlalu segmented).
- Bio 1 baris suara sendiri; foto bukan wajah (tangan/dapur/barang rumah), bukan wajah AI dan bukan foto orang lain.
- Isolasi penuh dari nicho & akun Sekar (tanpa like/balas/saling angkat, tanpa pola waktu sama).

## Risiko akun (harus dibaca pemilik)
Akun lab dinonaktifkan Meta untuk Inauthentic Behavior. Membuat akun baru untuk menghindari penegakan dilarang Meta dan
bisa menyeret nicho (VPS/IP yang sama). Tidak ada teknik pengelabuan deteksi yang dibantu. Keputusan & risiko di pemilik.

## 6. Foto profil akun bersuara cewek yang postnya viral (24 Nov 13.36, dibaca sekali, gambar sudah dihapus)
16 akun dibuka, 11 foto terbaca (5 belum selesai dimuat). Tanpa foto orang 4 (bawaan kosong 2, bunga 1, anime 1); orang jauh/seluruh
badan/keluarga 3; setengah badan atau wajah 4 (satu berkacamata hitam, satu menoleh, dua wisuda/studio). Mulut tertutup: 0. Latar rumah: 0.
Batas: n=11, tanpa kelompok pembanding, hanya menggambarkan akun yang postnya viral. 2 dari 11 bahkan tanpa foto, jadi foto bukan syarat
post viral. Tidak mengatakan apa pun soal follow.

## 7. Tema rumah tangga, pencarian Threads tanpa login (24 Nov 14.0x, Chrome bersih, 11 kata kunci, 5 berisi hasil)
108 post (hasil teratas pencarian, bukan sampel acak). Median suka: mertua 2.000 (n=20, hanya 5 berumur <= 30 hari), suami selingkuh 188 (21),
ilustrator 106 (21), ibu rumah tangga 8 (20), istri 2 (26). Ciri: orang pertama 156 (48) vs 16 (60), TAPI sebagian besar efek campuran tema. Dalam tiap kata kunci (aku vs tanpa, median suka): istri 21/1 (9/17), selingkuh 317/99,5 (13/8), mertua 2.100/1.700 (10/10), ilustrator 107/101,5 (9/12), ibu rumah tangga 6,5/9,5 (8/12). Jadi arah sama di 3 dari 5, n kecil, belum diuji. Kutipan n=6, terlalu kecil. Enam kata
kunci (suami, insecure ibu, capek jadi ibu, resign urus anak, masak suami, uang belanja istri) tidak menghasilkan data. Tidak ada pembanding
sepi, jadi urutan tema ini petunjuk.
