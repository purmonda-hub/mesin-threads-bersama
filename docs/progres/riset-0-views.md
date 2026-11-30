# Kenapa post utama `nicho.thori` 0 views (dipelajari 10 Nov 2026)

## Fakta (dari `data/nicho.db`, halaman Insights & Account status yang dibaca mesin 10 Nov ±09.0x)

| Hal | Angka |
|---|---|
| Post utama 5–7 Nov (diposting dari HP) | 37–226 views per post |
| Login Chrome VPS (IP pusat data Contabo, Jerman) | 7 Nov 19.07 |
| Post utama pertama sesudahnya (8 Nov 00.12, **dari HP**) | 0 views |
| Post utama 8–9 Nov (5 dari mesin, 2 dari HP) | 0, 0, 0, 0, 3, 2, 6 views |
| Otomasi mulai / 6 post diarsip | 8 Nov 05.58 / 8 Nov pagi (keduanya **sesudah** post 0 views pertama) |
| Nimbrung (balasan di post orang), median views | 6 Nov 599 → 8 Nov 61 → 9 Nov 60 (maks 5.100 pada 8 Nov) |
| Insights 30 hari | 25.258 views, 23.031 pemirsa, 100% bukan pengikut; pengikut tetap 6 |
| Account status | halaman tampil tanpa pemberitahuan tindakan (daftar rinci tidak dibuka mesin) |
| Akun lab (hanya pernah di VPS) | post utama 18–44 views; total 516 views dari 2 post + 11 balasan |

## Tafsir

1. **Bukan soal perangkat yang memposting.** Post dari HP sesudah 7 Nov malam sama nolnya dengan post dari mesin, jadi
   keadaannya menempel di **akun**.
2. **Yang hilang adalah sebaran ke non-pengikut.** Akun ini 6 pengikut, jadi hampir semua tayangan post datang dari
   rekomendasi (For You). Balasan tetap ditonton karena menumpang utas orang. Pola "post nol, balasan jalan" cocok dengan
   post yang tidak ikut direkomendasikan.
3. **Dugaan terkuat (dari urutan waktu, belum terbukti):** sesi dari IP pusat data di Jerman yang berjalan bersamaan dengan
   HP di Indonesia menurunkan kepercayaan akun. Itu satu-satunya perubahan yang terjadi **sebelum** post 0 views pertama.
4. **Dugaan kedua:** pola mirip bot sesudahnya (nimbrung tiap jam, 5 slot post/hari, 6 arsip dalam satu pagi) memperpanjang
   keadaan itu. Sumber pihak ketiga menyebut pembatasan semacam ini biasanya 7–14 hari; tidak ada pernyataan resmi Meta.
5. **Kecil kemungkinannya isi post**: mutu teks jarang menghasilkan tepat nol, dan post 6–7 Nov yang sejenis masih 57–226.

Yang tidak diketahui: Meta tidak memberi tahu alasan; halaman Account status tidak menampilkan apa pun; pencarian web tidak
menemukan penjelasan resmi untuk pola ini.

## Cara membuktikannya (keputusan pemilik)

- **Uji A (paling tajam):** pindahkan Chrome nicho ke PC rumah / HP Android pemilik (dibolehkan CLAUDE.md), keluarkan sesi VPS,
  lalu bandingkan views 3–5 post. Naik = IP pusat data penyebabnya.
- **Uji B (murah):** turunkan ritme di VPS selama 7 hari (post 1–2×/hari, nimbrung ≤6×/hari, tanpa arsip), lalu lihat apakah
  views post kembali. Tidak membedakan dugaan 3 dan 4, tapi tidak perlu memindah apa pun.
- Yang **tidak** dilakukan: membelokkan browser VPS lewat IP rumah/HP (penyamaran; batas Claude).

## Dampak ke target klik

Selama post utama tidak disebarkan, satu-satunya tempat yang ditonton adalah **balasan di post orang**. Untuk lab affiliate
itu berarti komentar ber-link di post yang meminta rekomendasi, bukan post sendiri.

Sumber web (pihak ketiga, bukan Meta): [postory.io — Threads shadowban](https://postory.io/blog/threads-shadowban),
[Indie Hackers — akun 2 pengikut 110 views/post](https://www.indiehackers.com/post/an-account-with-2-followers-still-got-110-views-per-post-i-need-distribution-is-usually-the-wrong-diagnosis-459bed14cf),
[Business Insider — rage bait di Threads](https://businessinsider.nl/rage-bait-is-all-the-rage-on-threads-so-i-tried-it-im-sorry/).
