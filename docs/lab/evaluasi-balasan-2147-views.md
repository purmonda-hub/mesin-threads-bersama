# Evaluasi: kenapa satu balasan lab dapat 2.147 views, dan apa yang bisa direplikasi (11 Nov 2026)

Permintaan pemilik 11 Nov ±14.4x: "tolong perbaiki sekalian evaluasi aja, itu kan komennya dapet ribuan views, kita replikasi".
Bahan: 28 balasan (nimbrung) lab 8–11 Nov, keadaan tiap utas saat kita masuk (tabel `mirror`), keadaan utas SEKARANG dan
pengikut penulisnya (dibaca ulang 11 Nov ±14.5x, baca saja), serta Insights kiriman sendiri. n kecil: arah, bukan hukum.

## Balasan yang menang

- Utas: `@muhfyna` (2.961 pengikut), "SPILL DONG promo, sale apapun itu yang worth it buat 11.11 besokkkk".
- Saat kita masuk (10 Nov 12.49, umur utas 116 menit): 9 suka, 36 balasan, 992 views. Tidak tampak istimewa.
- Sekarang: 830 suka, 219 balasan, **108 ribu views**. Utasnya membesar 109× SETELAH kita masuk.
- Balasan kita: 2.147 views (1,99% dari penonton utas), 0 suka, 0 balasan, sumber views menurut Insights "Activity Tab 100%".
- Klik: 2, keduanya ke kartu tautan mati `s.shopee.co` (lihat `progres.md`). Disusul 11 Nov ±14.5x dengan balasan berisi
  link yang benar (kartunya kini "s.shopee.co.id · Jual Dania - Sepatu Wanita Mary Jane…"), Sub ID `lab-261111-bal1-sepwan-K`.

## Yang menentukan views balasan

| Hubungan (26 balasan yang lengkap datanya) | rho |
|---|---|
| views balasan kita ↔ pertumbuhan utas setelah kita masuk | 0,62 |
| views balasan kita ↔ views utas sekarang | 0,49 |
| views balasan kita ↔ views utas saat kita masuk | 0,16 |
| pengikut penulis utas ↔ views utas sekarang | 0,48 |
| pengikut penulis utas ↔ views balasan kita | 0,32 |

- **Balasan kita dilihat sekitar 1% penonton utas** (median 0,85%; yang menang 1,99%). Jadi views balasan = besar akhir
  utas × ±1%. Isi balasan nyaris tidak berperan: skor juri vs views rho 0,00.
- **27 dari 28 utas yang dipilih mesin sudah hampir selesai tumbuh** saat kita masuk (median tumbuh 1,9×; views akhir median
  ±1.800). Hanya utas `@muhfyna` yang masih meledak.
- **Keadaan utas saat kita masuk tidak membedakan**: utas "11.11 mau co apa guysss spill dong" (10 suka, 38 balasan, 1.200
  views, umur 60 menit) tampak lebih kencang daripada utas pemenang, tetapi berhenti di 2.300 views; balasan kita 2 views.
- **Yang membedakan: ukuran akun penulis utas.** Akun ≥ 1.000 pengikut (4 utas): views akhir utas 2.700–108.000, balasan
  kita 49–2.147 (median 60). Akun < 1.000 pengikut (22 utas): balasan kita median 5; hanya 2 yang tembus 49.
  Mesin selama ini tidak melihat pengikut sama sekali; median pengikut penulis utas yang kita balas ±200.

## Waktu masuk (ditambahkan 12 Nov sesudah teguran pemilik)

Kesimpulan pagi 12 Nov ("kejar utas yang sudah ratusan ribu views, umur sampai 72 jam") SALAH dan dibatalkan. Yang benar:

- **Sudah tercatat di handover Sekar:** nimbrung 3 Nov masuk telat 2–18 jam di post raksasa (1–2 ribu balasan) = 0 suka;
  komentar di post yang sudah ramai > 2 jam tenggelam (29–40 views); aturan Sekar: post ≤ 60 menit yang sedang naik,
  balasan < 100; uji pasar n=458: laju suka awal ≥ 2/menit → 49% jadi ≥ 1.000 suka (dasar 6,8%).
- **Data lab:** views balasan kita median 2,0% dari views utas yang datang SESUDAH kita masuk (0,95% dari views total).
  Jadi yang dihitung hanya penonton sesudah kita masuk. Utas yang tumbuh < 1,5× sesudah kita masuk: median 4 views;
  3–10×: 71; > 10×: 49–2.147.
- **Kurva utas besar** (26 utas ≥ 1.000 suka yang terpantau ≥ 12 jam, potretnya sedikit): di 4 jam pertama baru 9–21% dari
  suka akhirnya, sesudah 8 jam ±100%. Masuk sesudah itu = hampir tidak ada penonton tersisa.
- **Lab selama ini selalu telat karena konfignya:** umur utas 60–360 menit (median masuk 112, termuda 60), dan panen jalan
  di menit :00 sedangkan nimbrung di :35.
- **Tanda awal** (22 utas yang terpotret saat ≤ 60 menit dan terpantau ≥ 6 jam, sangat sedikit): laju suka ≥ 2/menit → 2
  dari 2 jadi ≥ 1.000 suka; laju balasan ≥ 0,3/menit → 3 dari 8 jadi ≥ 1.000 suka dan 5 dari 8 jadi ≥ 100 balasan; di bawah
  itu 1 dari 14. Searah dengan angka Sekar, tidak cukup untuk menyetel ambang sendiri.
- **Pasokan:** lab melihat ±85–92 utas keluhan/permintaan (bukan penjual) per hari saat umurnya ≤ 60 menit; ±26 di
  antaranya berlaju tinggi (≥ 0,3 balasan/menit atau ≥ 1 suka/menit).

Diterapkan: umur masuk 8–75 menit, laju (suka+balasan)/menit ≥ 0,3, balasan < 100, data dibaca ulang tepat sebelum memilih.
Cara "masuk utas ratusan ribu views" yang benar = masuk selagi utas itu masih kecil dan kencang, bukan sesudah besar.

## Yang diterapkan

- `otomat.utamakan_akun_besar`: di antara kandidat teratas, utas yang nyambung produk tetap didahulukan, lalu utas dari akun
  ≥ 1.000 pengikut, lalu ≥ 300, lalu laju. Pengikut dibaca dari profil (maks 4 akun per jalan, disimpan 14 hari).
- Tiap kiriman kini mencatat pengikut penulis utas, suka dan balasan utas saat masuk (`otomat.jsonl`), supaya evaluasi
  berikutnya tidak perlu membaca ulang.
- Klik per kiriman dibaca dari Insights (`klik_threads`).

## Hitungan jujur terhadap target 1.000 klik/hari

Satu-satunya angka klik yang ada: 2.147 views → 2 ketukan (0,09%), itu pun ke kartu mati. Dengan angka itu 1.000 klik/hari
butuh ±1 juta views balasan per hari, yaitu utas-utas dengan total ±100 juta views per hari. Dengan 8 balasan sehari itu
tidak terjangkau. Yang realistis dikejar dulu: (1) rasio klik per views setelah kartu tautannya benar, (2) berapa utas
≥ 20 ribu views per hari yang bisa dimasuki lebih awal. Dua angka itu yang menentukan apakah jalur balasan layak diteruskan
sebagai sumber klik utama.

## Belum terjawab

- Apakah akun besar benar-benar penyebabnya atau kebetulan (4 utas). Dievaluasi ulang setelah ±30 kiriman dengan catatan
  pengikut.
- Rasio klik per views dengan kartu yang benar (belum ada satu pun datanya).
- Apakah masuk lebih awal (utas < 60 menit) menaikkan porsi penonton yang melihat balasan kita; mesin lab baru masuk di
  umur 60–360 menit.
