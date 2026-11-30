# Riset 03 — produk apa yang ramai di konten ber-link orang lain (10 Nov 2026)

Bahan: tabel `mirror` di `data/lab.db`, 791 baris panen 8–10 Nov (267 baris ber-link Shopee), dibedah Argon lalu diperiksa.
Link orang lain **tidak dibuka**; produk dibaca dari teks post. Kartu link hanya berisi alamat pendek, bukan nama produk.

## Peringatan data

- Banyak baris kembar (post sama dipanen berulang): dihitung satu, angka terbesar.
- Sebagian baris **tercemar**: dua post berdempetan terbaca jadi satu, sehingga angka suka/repost milik post tetangga yang
  viral. Contoh: 3 post `@biancacecilia137` "13.200 suka" sebenarnya membawa angka post politik di bawahnya. Baris seperti
  itu tidak dipakai sebagai bukti. (Cacat pembaca `lab_panen.js`; belum diperbaiki.)

## Fakta

| Hal | Angka |
|---|---|
| Link di **badan post** | 250 baris, median 0 suka, p90 2 suka |
| Link di **balasan sendiri** | 17 baris, median 114 suka / 32 balasan, p90 1.500 suka |
| Post ber-link bersih yang benar-benar ramai (≥10 suka) | hanya 11 post unik; 10 di antaranya link di balasan sendiri |

Post ber-link yang ramai (tidak tercemar):

| Akun | Suka / balasan / views | Produk | Pembuka |
|---|---|---|---|
| `@fio_na0516` | 2.900 / 50 / 999 rb | sepatu "brand legend" mulai 60 ribuan | "MAAF GA MAU RACUN SENDIRIAN" |
| `@diracuninjay` | 1.600 / 72 / 503 rb | trik jam checkout Shopee | "LOH ternyata timing checkout di Shopee seefektif itu?!" |
| `@nadaameliam` | 1.500 / 801 / 134 rb | pamer komisi affiliate, barang di balasan | "Ya Allah gemeterrr…" |
| `@asyifakharisma_` | 69 / 27 / 536 rb | toko skincare & makeup murah | "AKU CURIGA TOKO INI PUNYA PABRIK SENDIRI" |
| `@olivia.renata21` | 599 / 90 / 44 rb | tips affiliate + 8 link | "DEMI APAAA BARU TAU…" |
| `@pelangimimpibesar` | 10.400 / 184 / (views tak terbaca) | sisir keramas silikon | deskripsi rasa ("satisfying"), link di post |

Pola pemenang: pembuka emosional huruf besar, **harga disebut tapi merek disembunyikan**, 2–4 baris, hampir semua memakai
**gambar/carousel** ("slide 1…5"), link di balasan sendiri. Yang kalah: salinan judul produk ala katalog (0–2 suka).
Kategori paling jenuh: sepatu wanita (26 post unik, 23 di antaranya 0–2 suka) dan tas/dompet, alat rumah (median 0).

Permintaan produk di post orang (tempat komentar ber-link paling masuk akal):

| Akun | Suka / balasan | Yang diminta |
|---|---|---|
| `@elfirrr` | 3.600 / 1.200 | baju rumahan / baju tidur yang tidak brudul, terjangkau |
| `@nuningemiasih` | 1.400 / 394 | sprei adem |
| `@titaniadwi.p` | 2.800 / 233 | parfum, body care, hair mist |
| `@ndawiindaa` | 111 / 151 | tumbler tahan dingin untuk kado Hari Guru |
| `@rarariniii29` | 577 / 128 | baju bayi cowok |
| `@anastasyayd` | 886 / 122 | selimut dingin |
| `@meinardri_` | 318 / 111 | campuran kopi (creamer, sirup) |

## Yang diubah karena riset ini (10 Nov)

`konfig/lab.json`: `rak_kata` dan `kebutuhan` disusun ulang mengikuti permintaan di atas (piyama/baju tidur, sprei adem,
selimut dingin, tumbler, sisir keramas, parfum, baju bayi); urutan `kategori_uji` = pakwan, rumah, rawcan, ibubayi, sepwan,
fasmus. Rak sebelumnya hanya berisi 6 flatshoes, kategori paling jenuh.

## Dugaan (belum terbukti)

- Akun lab tanpa gambar dan dengan ±10 pengikut tidak akan meniru angka di atas hanya dengan mengganti produk; para pemenang
  punya 500–3.700 pengikut dan memakai carousel.
- Bukti per jenis produk tipis (1–3 post unik yang ramai per kategori). Permintaan di post orang lebih kuat daripada bukti
  post ber-link.
