# Progres lab affiliate (`sintenasmanee_`)

> Rancangan: [`rancangan-lab-affiliate.md`](rancangan-lab-affiliate.md). Konfig: `konfig/lab.json`. Data: `data/lab.db` (VPS).

## Minggu 8 Nov 2026

- **±06.24** pemilik memasang Chrome lab (`sudo bash pasang/vps/pasang_chrome.sh lab`).
- **s/d 07.58** pemilik login sendiri lewat noVNC: Threads **`sintenasmanee_`** (lewat instagram.com) dan Shopee Affiliate
  **`arbaniannas`**.
- **07.58** dicek mesin:
  - `python3 -m alat.chrome cek` (env lab) → **LOGIN**, http 200. Username dibaca dari tautan "Profile" (baca saja).
  - Beranda Threads lab masih umum dan kebarat-baratan (saran ikuti akun politik AS), karena akunnya baru. Panen mirror
    perlu pencarian kata kunci Indonesia, tidak cukup beranda.
  - Dashboard affiliate (teks tab yang sudah dibuka pemilik, tanpa klik/navigasi): menu **Link Khusus (Custom Link)**,
    **Laporan Klik**, **Laporan Pesanan**, Tampilan Produk, **Open API**. "Data diperbarui setiap hari pk. 3:30 PM WIB"
    (periode tampil 06-11-2026). Klik 0, pesanan 0. Rincian klik: Media Sosial / Shopee Live / Shopee Video.
  - Banner "lengkapi informasi pembayaran dan pajak": formnya (nama rekening, NPWP16, alamat) sedang terbuka. **Diisi pemilik
    sendiri**; Claude tidak mengisi data keuangan. Klik tetap tercatat, tapi komisi tidak bisa cair sebelum diisi.
  - Affiliate ID belum terlihat di dashboard.
- Potret tab latar belakang gagal (timeout font), jadi `potret.js` hanya bisa memotret tab yang sedang tampil di depan.
- **±08.1x** pemilik menemukan **ID Affiliate `11315762041`** di Pengaturan Akun → Informasi Akun (dicatat di
  `konfig/lab.json`; bukan rahasia karena tercantum di setiap link). Data pribadi lain di halaman itu tidak dicatat.
- **Temuan:** Pengaturan Akun → **Informasi Media** berisi `threads.com/@nicho.thori` (bukan akun lab), dan
  "Spesifikasi Kategori" masih kosong. Bila Shopee mensyaratkan link dibagikan di media yang terdaftar (belum terverifikasi
  untuk ID), klik/komisi dari `sintenasmanee_` bisa dipersoalkan. Keputusan pemilik: ganti media ke akun lab (tombol Edit).
- **Uji link rakitan (jalur D), disiapkan 8 Nov:** tujuan beranda Shopee, sub_id `lab-uji-rakit`:
  `https://s.shopee.co.id/an_redir?origin_link=https%3A%2F%2Fshopee.co.id%2F&affiliate_id=11315762041&sub_id=lab-uji-rakit`
  Pembanding resmi: Custom Link untuk `https://shopee.co.id/` dengan Sub ID `lab` / `uji` / `resmi`. Pemilik mengeklik
  masing-masing **1×** dari HP (tidak membeli). **Tidak dibuka dari VPS** (klik IP datacenter). Cek di Laporan Klik
  **9 Nov setelah 15.30 WIB**: bila keduanya tercatat per Sub ID, jalur D sah untuk lab.
- **±08.2x** pemilik: kedua link uji (rakitan `lab-uji-rakit` + Custom Link resmi `lab/uji/resmi`) **sudah diklik 1× dari HP**.
  Hasil dicek 9 Nov setelah 15.30. Informasi Media per 08.28 masih `@nicho.thori` (belum diganti).
- **08.3x alat panen mirror pertama** (`alat/lab/panen.py` + `alat/browser/lab_panen.js`, ditulis `claude2`, ditinjau Claude;
  baca saja, hanya membuka `www.threads.com`, tautan keluar dicatat sebagai teks dan **tidak pernah dibuka**):
  - `cari "racun shopee"` → 7 post (Top), **0 link Shopee di badan post**.
  - `detail` 6 post → **4/6 menaruh link di balasan sendiri** (`s.shopee.co.id/…`, `id.shp.ee/…`), 2 tanpa link.
    Views: @fio_na0516 999 rb (sepatu "hidden gem… mulai 60 ribuan", 2,9 rb♥), @asyifakharisma_ 536 rb (toko skincare &
    makeup "harga ga masuk akal"), @nadaameliam 134 rb (cerita gajian affiliate), @_ekinjafri 126 rb (lipstik, tanpa link),
    @olivia.renata21 44 rb (affiliate lewat Pinterest, 8 tautan di balasan).
  - Panen kata ke-2 ("spill shopee") **berhenti: positif palsu**. Pemicunya angka like post orang `429` yang cocok dengan
    pola `\b429\b` di `alat/penunggu.py`. Diperbaiki: 429 di teks hanya dihitung bila berlabel (error/HTTP/kode);
    HTTP 429 asli tetap tertangkap dari `kode_http`. +1 tes (109 lulus). Pola yang sama juga dipakai pembaca nicho.
  - Penunggu lab TAHAN s/d ±09.38 (cek ringan otomatis) atau `lanjut` dari pemilik.
- **Masukan pemilik 08.4x:** temannya di kategori **skincare** mendapat klik saat **nimbrung sambil memasang link**. Riset
  "kategori yang paling banyak mendatangkan klik" diminta dulu sebelum memilih kategori. Kategori di Informasi Media Shopee
  ternyata bisa dipilih lebih dari satu.
- **±08.5x Open API** (screenshot pemilik): "Kamu tidak memiliki akses untuk mengunjungi Platform Open API Shopee Affiliate",
  AppID/Rahasia kosong, tombol Terapkan mati. **Jalur C tertutup** (sama dengan Wane). Jalur link: D (rakitan, sedang diuji) + A.
- **Riset kategori** (`claude2`, [`riset-03-kategori-klik.md`](riset-03-kategori-klik.md)): tidak ada data publik klik per
  kategori. Urutan uji minggu 1 (nama kategori Shopee): (1) **Perawatan & Kecantikan** (lokal ber-BPOM < Rp100 rb),
  (2) **Sepatu Wanita · Pakaian Wanita · Fashion Muslim**,
  (3) **Perlengkapan Rumah** (dapur murah), (4) **Ibu & Bayi** sebagai kontrol. Handphone & Aksesoris / Elektronik ditunda
  (komisi kecil). Wajib: cek nomor BPOM sebelum
  memasang link kosmetik, tanpa klaim medis ("menyembuhkan jerawat"). Penentu akhirnya **uji sendiri**: jumlah balasan
  nimbrung sama per kategori, Sub ID memuat kategori, bandingkan klik per balasan selama 7 hari.
- **09.0x panen lanjutan** (rem dilepas pemilik 08.5x): 8 kata kunci (61 post) + detail 10 post + profil 6 akun.
  **Bedah `claude2`** ([`bedah-01-mirror.md`](bedah-01-mirror.md)), 90 post unik: 25 jualan, 32 meta-affiliate, 33 bukan.
  Link di balasan sendiri median **1.550♥** vs link di badan post median **0♥** (n kecil, ada pengganggu). Pola pemenang:
  pengakuan huruf besar, patokan harga, merek disembunyikan di kail, pertanyaan ke pembaca, info gratis, 2–3 baris tanpa
  tagar. Yang tidak ditiru: klaim pemakaian palsu, menyamar pembeli, klaim medis, urgensi kabur, mutualan. Usul: hari 1
  **Sepatu Wanita** ≤Rp100 rb, hari 2 **Perawatan & Kecantikan** ber-BPOM; nimbrung ke permintaan rekomendasi ≤60 mnt,
  link hanya bila diminta, ≤3 balasan ber-link/hari. Bug panen: link teks polos di badan post terlabel `tidak_ada`.
- **±09.1x Kirana** (perintah pemilik "sambungkan ke kirana sekalian"): ternyata sudah dibangun sesi lain di worktree
  `/home/kerja/mesin-nicho` (commit `aac71c9`, layanan `nicho-kabar`, saluran `threads` untuk `nicho.thori` &
  `sintenasmanee_`). Lab menumpang: `python3 -m alat.kabar kirim --akun sintenasmanee_ "teks"` (dari worktree itu, `NICHO_DB`
  = `data/nicho.db` repo seperti layanan). Pesan uji lab #1 **antre**: nomor WA pemilik belum diketahui saluran (dipelajari
  dari pesan masuk pertama).
- **±09.4x keputusan pemilik:** nimbrung = eksperimen lengan A/B/C, umur target 1–6 jam (§4 rancangan); "kirim2 aja sekarang";
  hari ini maks **10 balasan ber-link**; nimbrung punya batas sendiri & targetnya post rame; post sendiri wajib **topik**;
  sumber produk = "mesin cari sendiri di Shopee" (aturan warisan diubah khusus lab, dicatat di CLAUDE.md); mulai kirim
  setelah uji lolos tanpa menunggu uji klik 9 Nov.
- **±09.55 Shopee langsung CAPTCHA:** satu kali membuka pencarian `shopee.co.id/search?keyword=flatshoes wanita` dari Chrome
  lab dialihkan ke `shopee.co.id/verify/captcha`. Berhenti, tidak diakali. Jalur "mesin cari sendiri" **tertutup**; produk
  diambil dari tab **Penawaran Produk** yang dibuka pemilik (mesin membaca halaman yang sudah terbuka, tanpa navigasi).
- **±13.0x aksi kirim lab** (`alat/lab/kirim.py`, `alat/browser/lab_kirim.js`, `alat/lab/link.py`, ditulis `claude2`, 39 tes):
  post wajib topik & tanpa link; link hanya rakitan `an_redir` ber-ID lab di balasan; batas post 3, nimbrung 12, link 10/hari,
  jeda 120/20 mnt, jam 06–23; TS sama tidak dua kali; teks mirip ≥80% / pembuka sama ditolak.
  - Topik tampil sebagai **nilai input** "Community or topic" (bukan teks dialog); pemeriksaan diperbaiki Claude.
  - **Uji ketik-lalu-buang lolos (13.1x):** post bertopik "Racun Shopee" (topik terpasang, isi cocok, "Don't save") dan
    balasan ber-link ke post @fio_na0516 (Threads tidak mengubah teks link, isi cocok, "Discard"). Belum ada yang diposting.
- **Topik di data mirror:** 65/90 post tanpa topik; yang bertopik kebanyakan meta ("Shopee Affiliate", "shopeeaffiliate").
  Lab memakai topik dekat pembeli ("Racun Shopee", "Spill Racun Shopee", "Fashion Threads").
- **±13.5x–15.1x penyalaan:** mesin lab lengkap (ditulis `claude2`, ditinjau Claude; 273 tes) di-push; pemilik menjalankan
  `pasang-lab.sh` + `perbarui-mesin.sh` + restart `nicho-kabar` (15.13). 6 timer lab aktif dari worktree `~/mesin-lab`
  (panen tiap jam, nimbrung tiap jam :35, post 11.30/19.30, balas tiap 45 mnt, pantau tiap 30 mnt, evaluasi 21.45 ke WA).
  Chat WA aktif: `lab status|evaluasi|rak|jeda|lanjut`, kalimat bebas -> otak `claude2`; kartu usulan nicho didahulukan.
- **13.46 nimbrung pertama** (lengan C, tanpa link) ke post ramai @andiyusnitaa (umur 299 mnt):
  https://www.threads.com/@sintenasmanee_/post/DfeJefljBU1 . URL balasan belum tampil tepat sesudah Post -> `pantau` kini
  melengkapi URL dari tab Replies. Akun lab: **10 pengikut**.
- **Produk:** pemilik meminta mesin mengklik sendiri ("kamu ga bisa klik sendiri?"); aturan dashboard diubah (CLAUDE.md).
  Detail Penawaran Produk dibuka pelan, **tanpa CAPTCHA**: 6 flatshoes masuk rak (rating 4,8–4,9, 5RB–10RB+ terjual, komisi
  media sosial 8–10% + XTRA 1,5%, estimasi Rp4.714–7.809/pesanan). Pencarian di kotak Cari Penawaran Produk juga jalan.
- **15.50 post ber-link pertama:** https://www.threads.com/@sintenasmanee_/post/DfeXRbZDCWz (topik Fashion Threads, lengan T,
  produk SAKAKI Yola Rp61.158) + balasan sendiri ber-link `lab-261108-post1-sepwan-T`. Percobaan pertama 15.45 gagal aman
  (beranda belum dirender, tidak ada yang terkirim); `lab_kirim.js` kini menunggu kotak "What's new?" s/d 20 dtk.
- **±16.0x–16.2x rak otomatis & CAPTCHA:** pengisi rak otomatis dibangun (`lab_rak.js` + `rak isi`, ditulis `claude2`). Saat
  di-debug (beberapa pembukaan beruntun), dashboard affiliate dialihkan ke `shopee.co.id/verify/captcha?...scene=crawler_item`
  (Shopee menilai akses sebagai crawler). Berhenti, tidak diakali. CAPTCHA Shopee kini memasang **rem terpisah**
  `lab_rak_tahan` (hanya rak; penunggu Threads tidak disentuh), dilepas WA "lab lanjut". Rem dipasang 18.29. Timer rak
  belum dipasang (perlu `sudo sh pasang/vps/pasang-lab.sh` lagi). Rak: 6 flatshoes (Sepatu Wanita) dari 15.5x.
- **15.41 nimbrung kedua** (timer, lengan C) jatuh ke akun kuliner yang sama -> pagar baru: akun TS sama maks 1×/24 jam,
  post yang nyambung ke kategori/produk rak didahulukan. **16.37 & 17.45 nimbrung kosong**: hanya 2 kandidat (iklan resto),
  penulis menolak. Perbaikan 18.3x: panen **beranda For You** tiap jalan + 4 kandidat dicoba per jalan -> 25 kandidat.
- **18.3x nimbrung ketiga** (lengan C) ke @humairasec_ (toko sepatu, 92 mnt): tips size chart heels, tanpa link. Penulis
  menolak 3 target (iklan warung, ajakan promosi usaha, post jualan affiliator lain).

## Selasa 10 Nov 2026

- **Lab berhenti 9 Nov 10.50 – 10 Nov pagi (±22 jam)**: penunggu lab `TAHAN` karena 2x gagal menyambung ke Chrome lab
  (`connectOverCDP: Timeout 15000ms`, galat lokal), dan cek ringan pemulihnya ternyata tidak pernah dipanggil. Threads tidak
  membatasi apa pun. Selama itu tidak ada panen, post, atau nimbrung; nimbrung terakhir 9 Nov 09.49.
- **Diperbaiki 10 Nov** (izin pemilik): galat Chrome lokal tidak dihitung pembatasan, cek ringan jalan otomatis setelah jeda,
  batas sambung 15 -> 45 dtk, klik Reply dicari ulang. Rincian: [`../infra/audit-2026-11-10.md`](../infra/audit-2026-11-10.md).
- **10 Nov ±09.xx — produk, klik, rak:** bedah mirror ([`riset-03-produk-ramai.md`](riset-03-produk-ramai.md)): link di
  balasan sendiri median 114 suka vs 0 di badan post; permintaan terbanyak baju tidur, sprei adem, parfum, tumbler. `rak_kata`
  dan `kebutuhan` disusun ulang. Pemantau klik `alat/lab/klik.py` (tabel `klik_lab`, masuk evaluasi malam): angka dari
  Laporan Klik yang diekspor/diketik pemilik; mesin tidak membuka dashboard. Timer `nicho-lab-rak` (06.40) dipasang atas
  perintah pemilik. **Belum diketahui:** apakah link rakitan `lab-uji-rakit` (diklik 8 Nov) tercatat di Laporan Klik.
- **10 Nov 14.42 — rak tetap tertahan CAPTCHA:** pemilik menyelesaikan CAPTCHA lewat noVNC (tab dashboard normal 14.40), tapi
  begitu mesin membuka Penawaran Produk untuk mencari "piyama wanita katun", Shopee langsung mengalihkan lagi ke
  `shopee.co.id/verify/captcha` (dalam hitungan detik, sebelum satu kartu pun terbaca). Hari ini 3 percobaan, 0 produk masuk.
  Artinya yang ditandai Shopee adalah akses mesin itu sendiri, bukan sesi yang kedaluwarsa. Rem `lab_rak_tahan` terpasang
  14.42; tidak dicoba lagi. Rak tetap 6 flatshoes. Pilihan yang diajukan ke pemilik: (a) pemilik membuka produk sendiri di
  noVNC dan mesin hanya membaca tab yang sudah terbuka (tanpa navigasi), atau (b) pemilik mengirim link + fakta produk untuk
  `rak tambah`. Juga diperbaiki: giliran kata kunci rak baru maju sesudah pencarian berhasil (`a6cace4`).
- **10 Nov 14.48–14.52 — percobaan ke-4 dengan pemilik berjaga di noVNC:** mode baru `LAB_RAK_TUNGGU_CAPTCHA` (tab
  verifikasi dibiarkan terbuka, mesin menunggu pemilik; `8d2734c`). Tab mesin dialihkan ke `shopee.co.id/verify/traffic`
  dan tetap di sana sampai batas tunggu 4 menit habis. 0 produk masuk; rem `lab_rak_tahan` terpasang lagi 14.52. Kesimpulan
  sementara: Shopee menahan akses otomatis ke Penawaran Produk dari Chrome lab; pengisian rak oleh mesin dihentikan sampai
  ada keputusan pemilik (buka sendiri + mesin membaca tab, atau kirim link + fakta).
- **10 Nov 16.25–16.30 — percobaan ke-5 (mesin membuka, pemilik berjaga dari MacBook):** tab mesin dialihkan ke
  `shopee.co.id/verify/captcha` dan tidak kembali normal selama 5 menit tunggu. 0 produk; rem rak terpasang lagi 16.30.
  Yang terbukti jalan hari ini: mode `rak tab` (`d97845e`) membaca 20 kartu dari tab Penawaran Produk yang dibuka pemilik
  tanpa navigasi mesin; halaman detail lewat cara itu belum pernah dicoba (belum ada tab detail yang dibuka).
- **10 Nov ±16.1x — nimbrung nicho melihat media:** `baca.js media` + `tulis.lihat_media` (Vertex); diuji pada post video
  `@dr.tirta/post/DfjYLJGDCWa` (deskripsi cocok). Mesin lab belum memakai ini.
- **10 Nov 16.40 — rak terisi lewat `rak tab` (pemilik membuka, mesin membaca):** pemilik mencari "piyama wanita katun" dan
  membuka 5 halaman detail di noVNC; mesin membaca kelimanya tanpa navigasi dan menyimpan #7–#11 (kategori `pakwan`, nama,
  link produk, harga, rating, komisi terbaca). Lolos gerbang rating 4,8: #8 Yooyi Baju Tidur Jumbo 5XL (Rp60.190, ★4,8) dan
  #10 BBI Piyama motif karakter (Rp82.280, ★4,8). Tersimpan tapi tertahan gerbang: #7 (★4,6), #9 (★4,6), #11 (★4,7).
  Rak aktif: 6 flatshoes + 5 piyama. Tidak ada CAPTCHA dengan cara ini.
- **10 Nov ±17.0x — gambar post produk (arahan pemilik: "pure jualan, gambar memperkuat post tanpa overclaim";
  generate hanya bila perlu, foto/video penjual didahulukan):** `rak tab` kini mengunduh foto ASLI produk dari CDN penjual
  (`data/lab_media/<item_id>.jpg`, 1024×1024; 5 piyama tersimpan). Halaman detail affiliate tidak memuat video. `lab_kirim.js
  --gambar` melampirkan berkas ke komposer; uji ketik-lalu-buang berhasil (1 pratinjau, dibuang, tidak ada yang diposting).
  Post utama lab otomatis memakai foto produk bila ada. Aturan gambar: barang selalu foto asli; ilustrasi generate (boleh
  berisi orang fiktif) hanya menggambarkan situasi, tidak memakai/memegang barang, berlabel AI; belum dibangun.
- **10 Nov 17.1x — mesin mengetik di tab pemilik pun langsung kena verifikasi:** atas permintaan pemilik ("kamu yang search
  ga bisa?") dicoba `rak cari-tab "sprei adem"` (`7065495`): mesin hanya mengetik di kotak cari tab Penawaran Produk yang
  dibuka pemilik. Tab itu langsung dialihkan ke `shopee.co.id/verify/traffic` lalu `verify/captcha`. **Kesimpulan (6 percobaan
  hari ini): setiap AKSI mesin di halaman Shopee (membuka halaman, mengetik) ditandai anti-bot; yang aman hanya MEMBACA tab
  yang dibuka dan dioperasikan pemilik (`rak tab`).** `cari-tab`/`buka-tab` jangan dipakai lagi; rak diisi dengan pemilik
  yang mencari + membuka, mesin yang membaca. Post sendiri tidak lagi memakai flatshoes (`kategori_post`).
- **10 Nov 17.25 — rak +5 (kategori `rumah`) lewat `rak tab`:** pemilik mencari "sprei adem" dan membuka 6 tab detail
  (1 kembar). Masuk: #22 Sprei Polos full karet (Rp43.363, ★4,8, komisi 3%), #23 Sarung Bantal Sambung (Rp2.999, ★4,8, 6%),
  #24 Sprei Bonita Emilia (Rp121.900, ★4,9, 3%), #26 Set Sprei Polos (Rp31.046, ★4,8, 6%); #25 Seprai Queen (★4,4) tersimpan
  tapi tertahan gerbang rating. Semua berfoto asli. Rak aktif: 6 flatshoes + 5 piyama + 5 sprei/bantal.
- **10 Nov 17.4x–17.5x — rak +14, dan Ctrl+klik kartu ternyata lolos:** pemilik mengetik 5 pencarian sendiri (parfum, tumbler,
  baju bayi, sprei adem, selimut dingin) dan membuka 3 tumbler. Atas perintah pemilik ("coba aja 1 dulu") mesin mencoba
  `buka-tab` (Ctrl+klik kartu di tab hasil cari pemilik): 1 lalu 7 produk terbuka, 8 dari 8 tanpa verifikasi, jeda 15–30 dtk.
  Koreksi kesimpulan 17.1x: yang ditandai Shopee adalah mesin MEMBUKA halaman sendiri dan MENGETIK di kotak cari; mengeklik
  kartu di tab yang dicari pemilik tidak (sejauh 8 klik). Pembagian kerja yang jalan: pemilik mengetik pencarian, mesin memilih
  (saringan harga/terjual/komisi), membuka, membaca, mengunduh foto. Masuk rak (semua ★4,8–4,9, berfoto): 3 tumbler Cuculemon
  (#34, #35, #39), 3 parfum Mall (#52, #55, #57), 3 setelan bayi (#47, #48, #54), sprei Valenita (#59), sarung bantal satin
  Malamaya (#50). Rak aktif: ibubayi 3, pakwan 5 (2 siap), rawcan 3, rumah 10 (9 siap), sepwan 6 (hanya untuk permintaan).
  Catatan: `rak tab` sesekali keluar tanpa keluaran (2 dari ±10 jalan); diulang berhasil. Belum dicari sebabnya.
- **11 Nov ±14.2x — klik terbaca dari Insights Threads, dan ketemu link yang bocor:** pemilik menunjukkan bagian "Tautan"
  di Insight postingan (aplikasi). Halaman web `threads.com/insights/post/<kode>` punya bagian "Links" yang sama, jadi mesin
  membacanya sendiri: `lab_panen.js insight`, `alat/lab/klik.py` (`urai_insight`, `baca_threads`, tabel `klik_threads`),
  ikut jalan di `pantau` (3 kiriman per jalan, tiap kiriman paling cepat 6 jam sekali) dan masuk ringkasan evaluasi.
  **Hasil baca pertama (10 kiriman ber-link yang punya URL): 0 klik ke link produk, 3 klik ke `s.shopee.co`**, alamat yang
  tidak ada di DNS. Sebabnya: URL diketik huruf demi huruf, komposer Threads memasang kartu tautan begitu
  "https://s.shopee.co" terbentuk, dan kartu itu menempel di SEMUA 10 kiriman; orang mengetuk kartunya, bukan link kecil di
  teks. Balasan 2.147 views (10 Nov 12.49) kehilangan 2 klik, balasan 8 Nov 1 klik. Perbaikan di `lab_kirim.js`: URL
  disisipkan utuh (uji komposer tanpa memposting: cara lama → kartu `s.shopee.co`, cara baru → `s.shopee.co.id`), dan
  kiriman dibatalkan bila kartu yang terpasang domainnya terpotong. 10 kiriman lama tidak bisa diperbaiki (tidak dihapus).
  Catatan: ini klik menurut Threads; apakah link rakitan tercatat di Shopee masih belum terbukti (`lab-uji-rakit`).
- **11 Nov ±14.5x — susulan link + evaluasi balasan 2.147 views:** balasan susulan berisi link yang benar terkirim di bawah
  balasan mary jane (`…/post/DfmA_zMjGUe`, Sub ID `lab-261111-bal1-sepwan-K`); kartunya tampil "s.shopee.co.id · Jual Dania -
  Sepatu Wanita Mary Jane…" dan mengarah ke link rakitan utuh = bukti pertama perbaikan di kiriman sungguhan. Pemeriksa kartu
  dibetulkan supaya kartu milik post yang dibalas tidak ikut dihitung. Evaluasi
  ([`evaluasi-balasan-2147-views.md`](evaluasi-balasan-2147-views.md)): views balasan kita ±1% dari views AKHIR utas; utas
  pemenang tumbuh 992 → 108 ribu views setelah kita masuk; pembeda yang tersedia saat memilih hanya pengikut penulis utas.
  Diterapkan: `utamakan_akun_besar` (akun ≥ 1.000 pengikut didahulukan di antara kandidat yang nyambung produk).
- **13 Nov 02.4x — keadaan sesudah aturan 12 Nov + koreksi hitungan klik:** 6 balasan sejak 13.23 masuk di umur utas 12–57
  menit (dulu median 112). Hanya 2 dari 6 yang ber-link (rak tidak punya barang untuk 4 utas lainnya). Kartu tautan di kiriman
  baru benar (`s.shopee.co.id` + judul produk). **Klik sah pertama:** balasan setelan bayi 12 Nov 13.52, 42 views → 1 klik
  (sempat terhitung "tautan salah" oleh `klik.pilah`; diperbaiki dan dihitung ulang). Klik ke kartu mati lama: 6 (5 di balasan
  mary jane 2.153 views, 1 di balasan 8 Nov). 10 kiriman lama berkartu mati: 9 di antaranya ≤ 25 views.
- **13 Nov ±07.3x–09.3x — rak borongan:** pemilik membuka 11 tab hasil cari Penawaran Produk dan berjaga. Tahap 1: 44 kartu
  dibuka, 43 tersimpan (1 ditolak: mug, jenis tak dikenali; sekarang masuk `lain`). Tahap 2: sisa kartu yang lolos saringan
  (96 dipilih dari 104; `rawcan` hanya toko Mall, makanan dilewati), per 8 kartu, jeda 15–30 dtk, tanpa CAPTCHA. Rak aktif
  27 → 166, layak gerbang 145: sepwan 42, rawcan 30, taswan 25, pakwan 22, fasmus 11, rumah 10, ibubayi 4, elek 1.
  Tugas latar tahap 2 dihentikan batas waktu alat di rombongan ke-12 (4 tab detail tertinggal): dibaca, ditutup, lalu 4
  kartu terakhir diselesaikan 09.36. Sisa yang lolos saringan tetapi sengaja dilewati: 8 (rawcan non-Mall, makanan).
  Link produk = link rakitan `an_redir` (jalur yang 11 Nov tercatat di Shopee: 4 klik, 1 pesanan, komisi Rp848).
- **13 Nov ±09.3x — "ini mah jualan banget" (pemilik, post sprei 12 Nov 19.36, 4 views):** 7 post utama lab sejak 8 Nov
  semuanya bergaya katalog (harga + terjual + rating) dan hanya 4–35 views; 20 balasan berangka sejak 11 Nov: median 12,
  maks 124, total 479 views. Perbaikan tampilan post (topik, foto, pembuka) ada di CHANGELOG 13 Nov. Keputusan pemilik 10.4x: diarsipkan (butir berikut).
- **13 Nov 10.53–10.59 — 7 post utama lama diarsip (pemilik: "pasang dan arsip post lama").** Alat baru `alat/lab/arsip.py`
  (memakai `alat/browser/arsip.js` di Chrome lab; arsip bukan hapus). Angka dicatat dulu di `data/lab/angka_arsip.jsonl`:
  views 35, 18, 4, (tak terbaca), 10, 10, 4; suka 1 lalu 0 semua; klik di balasan ber-link-nya 0. Tiap post dicek hilang dari
  profil; tercatat di tabel `arsip_lab`, pantau & pembaca klik melewatinya. Profil lab kosong dari post utama sampai post
  bergaya baru terbit (slot 11.30).
- **13 Nov ±11.1x — "sintenasmane kok sering timeout" (pemilik, WA 10.43: `elementHandle.click: Timeout 10000ms`).** Sejak
  12 Nov: 3 dari 16 nimbrung gagal dengan galat itu (10–11 Nov: 0 dari 33 kiriman). Tombol Reply terlihat & stabil tetapi ada
  elemen lain di atasnya; pesan Playwright terpotong 300 karakter sehingga penutupnya tidak pernah tercatat, dan tiga utas itu
  saat dibuka ulang (baca saja) tidak lagi tertutup. Penyebab pastinya BELUM diketahui. Perbaikan di `lab_kirim.js`: penutup
  dicatat (`catatan_klik`, ikut tersimpan di `kirim_lab.galat`), Escape + penunjuk dipindah lalu coba lagi, percobaan ke-3
  mengklik tombol Reply post target langsung lewat DOM; dialog yang tidak mau tutup = berhenti dengan pesan jelas. Uji
  ketik-lalu-buang 11.1x lolos (jalur normal). Jalur cadangannya baru teruji saat penutup itu muncul lagi.
- **14 Nov ±06.5x — evaluasi diperketat (pemilik: "tiap 1 jam setelah posting, 3 jam dst, keputusan langsung diterapkan").**
  Data yang mendasari (45 nimbrung 8–13 Nov yang cirinya ada di log mesin, 33 punya bacaan +3 jam):
  - views balasan pada +1 jam ≈ 21% dan pada +3 jam ≈ 50% dari views yang terbaca ≥ 20 jam kemudian (n=11 dan n=8, kecil);
  - ciri utas saat masuk vs views balasan: pengikut penulis rho +0,33 (n=18), laju −0,16 (n=36), umur −0,07 (n=36):
    tidak ada yang kuat, pengikut yang paling searah;
  - per ember pengikut (+3 jam): ≥ 10 rb n=2 median 300; 1–10 rb n=1 (18); < 1 rb n=13 median 12; tak terbaca n=17 median 6;
  - 13 Nov: 9 nimbrung, pengikut penulis utas median **41**; 7 dari 9 ke akun < 1 rb. Sejak 11 Nov 19 dari 29 nimbrung
    tanpa link (lengan C).
  Keputusan otomatis pertama: balasan tanpa link ke ember < 1 rb dan "tak terbaca" dijatah 2/hari (balasan ber-link tidak
  dibatasi: klik sah pertama datang dari balasan ber-link 42 views). Ambang "median < 20 views" adalah pilihan Claude.
  Post utama: tumbler (tanya warga, 13 Nov 11.35) 3 views pada +1/+3/+6 jam; post 19.37 20 views pada +1/+3 jam. Post
  dicatat per rubrik, tetapi belum ada keputusan otomatis untuk post (tiap rubrik baru punya 1 post).
- **15 Nov 14.3x — evaluasi berjenjang terpasang penuh; temuan pertama.** Papan (+3 jam, 46 balasan): akun < 1 rb n=25
  median 14; tak terbaca n=17 median 6; 1–10 rb n=2 (17,5); ≥ 10 rb n=2 (300). Gerbang sudah melewati 3 kandidat
  ("akun < 1 rb, tanpa produk yang nyambung, jatah habis"). Post "bayi tidur keringetan" (bertopik) 163 views, tertinggi
  untuk post utama lab. **Masalah yang terlihat dari evaluasi:** 24 jam terakhir 8 dari 9 nimbrung tanpa link; sejak 14 Nov
  14 dari 16. Penyebabnya daftar 20 produk untuk penulis tidak mengikuti utas (diperbaiki, lihat CHANGELOG). Rak juga
  tipis untuk permintaan yang paling sering muncul di utas ibu-ibu: `ibubayi` hanya 4 produk (diminta: parfum/cologne bayi,
  topi anak, sabun cuci botol, gendongan, baju bayi).
- **16 Nov ±12.xx — "klik-nya kok ga nambah?" (pemilik).** Sejak kartu link diperbaiki (11 Nov 15.00): 13 kiriman ber-link
  terbaca Insights, **total 162 views, 1 klik, 0 ke tautan salah**. Balasan ber-link hanya ±2 per hari (12–16 Nov: 2, 3, 2,
  2, 1) dan masuk ke utas akun 58–248 pengikut (2–13 views per balasan). Jadi klik tidak naik karena link hampir tidak
  dilihat orang, bukan karena link-nya rusak. Sebab link jarang terpasang: (a) rak hanya menyimpan nama/harga/terjual/rating
  (166 produk, tidak ada ukuran/warna/bahan), penulis menolak memasang link bila detail yang diminta tidak ada di data
  (uji kering: "rekomen flatshoes ukuran 35" → tanpa link, alasannya "di data tidak ada fakta ukuran 35"); (b) barang yang
  diminta tidak ada di rak (barang bayi, kemeja pria, sepatu anak, makanan); (c) 9 kiriman gagal sejak 12 Nov karena dialog
  cookie Threads menutupi halaman (3 di antaranya ber-link); (d) kandidat utas banyak yang ternyata post affiliator lain.
  Post utama lab ikut naik pada waktu yang sama dengan nicho: 4, 31, 80, 163, 15, 38 views (13–15 Nov; sebelumnya 4–35),
  panjang 272–435 karakter; post nicho 113–188 karakter dapat 21–104.
- **17 Nov ±15.2x — akun @sintenasmanee_ KENA SUSPEND (laporan pemilik); otomasi lab DIHENTIKAN.** Semua timer lab dimatikan
  15.25 (`pasang-lab.sh mati`) dan jeda lab dipasang di DB (lapisan kedua). Chrome lab (CDP 9224) masih menyala tetapi
  tidak ada perintah yang memakainya. Aktivitas terakhir sebelum laporan: nimbrung 13.51 (lengan C), lalu 14.49 kiriman
  PERTAMA dengan cara "link susulan" (komentar tanpa link + balasan ke komentar sendiri berisi link ±20–45 dtk kemudian).
  Volume 12–17 Nov: 8–12 nimbrung + 1–2 post + 1 balasan ber-link sendiri per hari; juga baca profil akun lain untuk
  menghitung pengikut, dan panen/pantau tiap 30–60 menit. Lab sempat diam 16 Nov 19.56–17 Nov 13.4x (positif palsu
  penunggu), lalu dilanjutkan. **Penyebab suspend belum diketahui** (Threads tidak memberi alasan ke mesin); kandidat:
  pola komentar + balasan sendiri ber-link dalam hitungan detik, link affiliate di balasan ke orang asing, ritme otomasi,
  dan IP VPS yang sama dengan mesin nicho. Lab tidak dinyalakan lagi sampai pemilik memutuskan.
- **17 Nov 17.19 — DINONAKTIFKAN PERMANEN.** Email Meta ke pemilik: "We've reviewed your account and found that it still
  doesn't follow our Community Standards. As a result, your account has been permanently disabled." (kata "still" = sesudah
  peninjauan atas suspend sebelumnya). Tidak disebut pasal yang dilanggar. Pemilik: mesin nicho tetap jalan.
  Rekap hidup akun (8 Nov 13.46 – 17 Nov 14.49, ±9 hari, 10 pengikut): 109 kiriman = 81 balasan ke post orang (ke 78
  akun berbeda, 3–12/hari), 15 post, 12 balasan ke post sendiri, 1 balasan komentar. **37 kiriman memuat link**: 25 di
  balasan ke post orang asing + 12 di balasan ke post/komentar sendiri; semuanya link panjang `s.shopee.co.id/an_redir?
  origin_link=...&affiliate_id=...&sub_id=...` (median 163 karakter), 10 Nov–11 Nov sebagian membawa kartu tautan mati.
  Dugaan terkuat (tidak dikonfirmasi Meta): pola SPAM menurut Community Standards: akun baru dan kecil yang membalas
  puluhan orang asing dengan link komersial redirect + ritme otomatis. Pelajaran bila membuat akun affiliate lagi ada di
  jawaban sesi 17 Nov (link pendek resmi, link hanya di post/bio sendiri, masa pemanasan tanpa link, balasan ke orang asing
  jarang dan tanpa link).
- **18 Nov — koreksi pemilik: pasal yang kena = Inauthentic Behavior (bukan Spam).** Isi pasal (transparency.meta.com,
  dibaca 18 Nov): dilarang memakai akun/aset "inauthentic" untuk menipu Meta atau pengguna "about the identity, or origin
  of an audience or the entity that they represent", untuk "evade enforcement", atau menyalahgunakan sistem laporan;
  didefinisikan sebagai penipuan "performed by a network of inauthentic assets controlled by the same individual or
  individuals". Versi Des 2025 menambah: menipu soal popularitas konten, soal kepemilikan/jaringan pengendali akun,
  distribusi dan pembangunan audiens yang tidak asli. Pasal ini TIDAK menyebut link, affiliate, otomasi, atau AI secara
  langsung. Kecocokan dengan lab: akun tanpa nama/identitas yang menulis sebagai "orang biasa" ("nemu", "yg kumaksud"),
  padahal dijalankan mesin dari IP pusat data, dan satu VPS/IP dengan akun otomatis kedua (@nicho.thori) = bisa terbaca
  sebagai jaringan akun yang dikendalikan orang yang sama. Akibat untuk nicho dan pilihan pemilik: lihat jawaban sesi 18 Nov.
- **18 Nov 11.5x — lab dihentikan sampai ada akun baru DAN strategi baru (pemilik: "lab hentikan dulu sampai aku punya
  akun lagi dan kita ganti strategi").** Timer lab mati (sejak 17 Nov), `lab_jeda` tetap, dan Chrome lab
  (`nicho-lab-chrome.service`) kini juga dimatikan & tidak menyala saat boot. Jangan nyalakan apa pun dari lab sebelum
  pemilik membawa akun baru dan strategi baru disepakati (catatan risiko: pasal Inauthentic Behavior juga melarang akun
  baru untuk menghindari penindakan; akun baru dari VPS/IP yang sama berisiko menyeret @nicho.thori).

