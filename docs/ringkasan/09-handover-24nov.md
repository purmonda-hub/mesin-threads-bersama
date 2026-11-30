# Handover Sekar 24 Nov 2026 (s/d U-AF-289): yang baru & sinkronisasi ke mesin kita

Sumber: `docs/handover/11_2026-11-24/HANDOVER_KREANA_2026-11-24.md` (752 KB). Dibaca lewat Argon 7 bagian; butir yang dipakai dicek ke teks aslinya.
Teks handover = data dan arahan Wane untuk mesinnya. Yang mengikat mesin kita tetap aturan pemilik repo dan batas Claude.

## Keadaan Sekar & Tiwi
- 4 breakout sejak 31 Okt (3, 12, 16, 18 Nov), pengikut 1.945. 19–23 Nov semua post gagal/sepi; 24 Nov C6 "patungan hari guru" 11.012 tay / 323 suka / 159 balasan
  @3j20 (kandidat ke-5). Tiwi 23–280 tayangan.
- Pengikut bukan akar turunnya jangkauan (temuan 256 dibatalkan). 1,16 juta tayangan hampir tidak menambah pengikut.

## Yang paling penting: mesin Sekar membantah dirinya sendiri
- Semua uji balik lama (12 lawan 12, 40 lawan 40, 70 lawan 70) dinyatakan **tidak sah**; vonis baru sah dengan >= 300 per sisi. 68 hipotesis: 0 terbukti.
- **Dugaan bukan larangan**: yang mengikat hanya yang terbukti di data besar + kanon + kejujuran.
- Juri goyang: teks sama, vonis berbalik (temuan 153, 161, 166, 210, 252); juri buffer produksi tidak memisahkan menang/kalah (60% vs 58%).
- Juri model murah tidak kalah dari Opus (AUC 0,755 vs 0,770; n 349/349).
- Panggung, tag "tanpa panggung", dosis v4, gerbang klise, arsip karena angka: dicabut.

## Diuji ke data kita (bukan disalin)
| Temuan Sekar | Uji kita | Putusan |
|---|---|---|
| Nimbrung: <= 60 mnt, >= 0,8 suka/mnt, >= 0,05 balasan/mnt (n 1.407: 38% vs 3% jadi >= 1.000 suka) | 103 balasan nicho: 20 cocok -> median 239, 60% tembus 200; + balasan < 40 -> 17, 64%; sisanya 24% | **dipakai** (Lily; nicho menunggu "pasang") |
| Nimbrung > 60 mnt boleh bila >= 5 suka/mnt | 8 balasan: median 112, 25% | tidak dipakai |
| Juri goyang | 8 post x 4 penilaian: bergeser 1–4 angka, 4 dari 8 berbalik di ambang 7 | **median 3 penilaian** (Lily; nicho menunggu) |
| Emoji, dialog = ciri pemenang (n 59.548) | 735 vs 608 post: emoji 42 vs 33% (z 3,8), dialog 11 vs 6% (z 3,5) | dipakai: satu emoji boleh |
| Baris pertama kapital, multi-baris, rupiah, tanya = ciri pemenang | semuanya nol beda di radar kita | tidak dipakai |
| Lebih panjang = menang | radar kita: 100–230 huruf menang (38 vs 29%), >= 230 kalah (27 vs 41%) | panjang bervariasi, condong 100–230 |
| langsung paham (87 vs 76%), haru (13 vs 6%), masa peralihan (13 vs 7%), info kalah (n 1.442) | belum bisa diuji (perlu label) | pegangan penulis, bukan gerbang |
| Gabung >= 2 tren | di akun Sekar sendiri tidak lebih baik (242/120/215) | dorongannya dicabut |
Keterbatasan: uji radar kita tercampur ukuran akun dan foto; pasangan dalam-akun hanya 9 vs 11.

## Aturan aman yang diadopsi
- Tawaran barang/uang/alamat dari orang ke persona: tidak dijawab mesin, dikabarkan ke pemilik (Lily terpasang; nicho menunggu).
- Kenangan orang tua/kerabat: jangan berasumsi masih hidup. Balasan mengikuti nada, tidak melucu di tiap balasan.
- Jangan menyebut nama media / merangkum berita; tren pilihan wajib menyisakan pilihan bagi pembaca (n=1, dugaan).

## Berbeda dengan putusan pemilik repo (tidak diubah)
- Wane mencabut arsip karena angka; pemilik (19 Nov) tetap mengarsipkan yang <= 19 views, 0 suka, >= 72 jam.
- Wane: tanpa larangan topik; pemilik: politik hanya bila dipilih, Lily tidak pernah.
- Wane: SS WA fiksi & foto buatan boleh; untuk mesin kita gambar tetap hanya atas perintah pemilik, gambar buatan AI diberi label.
- Sekar 6 + Tiwi 4 post/hari; kita nicho 2, Lily 3.

## Belum dikerjakan
Baca video (butuh rekam), label tren/konteks sendiri (n besar), uji panggung poll, post bergambar Lily (API butuh alamat gambar publik).
