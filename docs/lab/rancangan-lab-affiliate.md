# Lab affiliate Threads (akun kedua): rancangan v0

> **Dibuat:** Minggu 8 Nov 2026 ±05.45 WIB. **Status:** tahap 0, Chrome lab siap dipasang dan login belum dilakukan.
> **Pemilik:** pengguna repo (bukan Wane). Ini **proyek lab pemilik**, terpisah dari `nicho.thori` dan dari mesin Sekar.
> Framework tetap Ridwan's Theory **utuh (A–F)**. Aturan persona & peta jalan handover tidak otomatis berlaku. Lihat §3.

## 1. Arahan pemilik (8 Nov ±05.40, diringkas tanpa mengubah maksud)

- Satu akun Threads lagi yang **khusus membagikan link affiliate Shopee**. Tidak perlu personal brand, cukup tampil
  sebagai **orang biasa**. Tema tidak dikunci ke persona.
- Teknik: **nimbrung** di post yang berpotensi viral supaya ikut kebagian trafik, dan **mirroring affiliator lain**:
  bagaimana mereka memasang link, produk apa, dan di post seperti apa.
- **Target: jumlah klik per hari.** Tidak main masif; numpang di post yang ramai, dengan post yang bikin orang klik.
- **Post 1×/hari, wajib yang berpeluang menang.** Nimbrung **tiap 1–2 jam di jam aktif**. Evaluasi **per post**
  (post pemenang itu seperti apa), lalu perbaiki post berikutnya. Lingkaran ini terus berulang.
- Hasil post **tidak boleh terasa tulisan AI**. Balasan komentar tidak perlu buru-buru: **pilih komentar yang memang
  layak dibalas**.
- Jalan **di VPS** supaya cepat dievaluasi. Analisis, pembuatan alat, dan penalar memakai **CLI `claude2`**.
- Langkah pertama: **pastikan login akun Threads kedua dan login Shopee**, lalu cari tahu cara mengambil link affiliate.

## 2. Beda dengan `nicho.thori`

| | `nicho.thori` | Lab affiliate |
|---|---|---|
| Tujuan | breakout & pengikut (peta jalan tahap 1) | **klik link per hari** |
| Persona | kanon terkunci (`konfig/kanon.json`) | orang biasa, tanpa kanon dan tanpa brand |
| Tema | niche pekerja layar | bebas, ikut yang sedang ramai & produk yang laku |
| Link affiliate | ditunda | **sejak hari pertama** |
| Evaluasi | +2 jam / +24 jam vs median | **per post**: klik per Sub ID + views + balasan, bandingkan pemenang vs kalah |
| Penalar | `claude2` → `claude` → `codex` → Vertex | **`claude2`** (permintaan pemilik) |
| Chrome | `nicho-chrome`, CDP 9223 | **`nicho-lab`**, CDP 9224 (profil terpisah) |
| Basis data | `data/nicho.db` | `data/lab.db` (`NICHO_DB`) |

## 3. Yang tetap berlaku, termasuk di lab

Batas Claude (tidak berubah karena lab):
- **Tidak ada testimoni atau klaim pengalaman pakai palsu.** "Orang biasa" boleh bilang *nemu*, *lagi diskon*,
  *rating 4,9 dari 12 rb ulasan*, *per biji jadi Rp2.100*, *pembeli banyak yang bilang bahannya tipis*. Tidak boleh bilang
  *aku udah pakai 3 bulan* bila tidak benar.
- "Tidak terasa AI" berarti **gaya tulisan** (bahasa lisan, ritme orang, tanpa pola template). Itu bukan penyamaran bot:
  tidak memalsukan sidik jari browser, tidak membelokkan IP, tidak menyelesaikan CAPTCHA.
- Bila ditanya langsung "ini bot/AI/admin?", akun **menjawab jujur**.
- Claude tidak mengetik sandi, OTP, atau token. Login dilakukan pemilik lewat noVNC.

Aturan warisan yang dipakai juga di lab (pemilik boleh mengubahnya per butir; perubahan dicatat di CLAUDE.md):
- Label affiliate jujur di bio sejak link pertama dipasang.
- **Tidak saling dongkrak** dengan `nicho.thori`: tidak saling like, balas, atau repost.
- Post gagal **diarsip, bukan dihapus**, dan angkanya dicatat dulu.
- Tidak membangun konten politik, kriminal orang nyata, duka/bencana, atau saran medis. Produk kesehatan pun tanpa klaim medis.
- **Kosmetik/skincare hanya yang punya nomor izin edar BPOM** (dicek sebelum link dipasang), tanpa klaim "menyembuhkan"
  (PerBPOM 18/2024; riset 03).
- **"Tidak mengotomasi navigasi Shopee"** masih berlaku. Akibatnya untuk pembuatan link dan pembacaan laporan klik ada di §5.

## 4. Lingkaran kerja

Semua langkah analisis dikerjakan `claude2`. Kode yang memeriksa hasil AI tetap kode biasa, karena jawaban AI = data.

1. **Panen pasar (baca saja, Chrome lab).** Beranda + pencarian kata kunci produk/affiliate. Simpan teks, akun, umur,
   laju like & balasan per menit, ada link atau tidak, **letak link** (di post, di reply akun sendiri, di bio, di komentar
   orang lain), produk & harga bila terlihat.
2. **Bedah mirror (`claude2`).** Dari post affiliate yang ramai vs sepi: format, hook, kategori produk, rentang harga,
   letak link, kalimat ajakan klik, jam terbit, dan pemicu balasan. Label RT A–F utuh per post. Hasilnya kartu pola yang
   diperbarui tiap hari.
3. **Post harian (1×).** Produk dipilih dari pola yang menang, lalu lewat gerbang produk (toko Mall/Star, terjual ≥1 rb,
   rating ≥4,8, harga wajar, komisi). Penulis `claude2` menulis beberapa draf, juri menyaring buta (dicampur post nyata
   yang hasilnya diketahui), lalu 1 terbit di jam pasar paling ramai. Bila tidak ada yang lolos, **slot kosong**.
4. **Nimbrung tiap 60–120 mnt, jam aktif = eksperimen** (keputusan pemilik 8 Nov ±09.3x: "tetap coba kasih link ke post
   yang relevan" dan "frame waktunya dilebarkan dulu 1–6 jam, nanti dikerucutkan"). Target: post yang **relevan** dengan
   produk di kategori uji, **umur 1–6 jam** (rentang sementara), masih naik. Baca TS + komentar yang berhasil dulu.
   Tiap balasan masuk satu **lengan**, dibagi rata:
   - **A, link diminta:** TS/komentator meminta ("rekomendasi X", "link dong", "beli di mana").
   - **B, link relevan tanpa diminta:** konteks cocok dengan produk (mis. keluhan yang dijawab produknya), tanpa permintaan.
   - **C, tanpa link:** kontrol (views & kunjungan profil).
   Umur target saat dibalas dicatat per balasan (kelompok 1–2 / 2–4 / 4–6 jam), dan Sub ID memuat lengan + kategori, supaya
   klik bisa dibandingkan per lengan, kategori, dan umur. Rentang umur dan lengan yang kalah dikerucutkan setelah ±7 hari data.
   **Batas link** (pagar risiko spam, bukan batas Threads): minggu 1 maks 6 balasan ber-link/hari (A+B), naik bertahap bila
   3 hari tanpa tanda pembatasan. Teks tiap balasan menjawab isi TS-nya, pembuka tidak pernah sama, dan produk yang sama
   tidak dipasang dua kali sehari.
5. **Balas komentar di post sendiri.** Tidak dikejar menit. Disaring dulu: pertanyaan beli/ukuran/harga/beda varian =
   dibalas; ucapan, emoji, dan spam = dilewati.
6. **Evaluasi per post.** Klik per Sub ID + views + like + balasan → pemenang/kalah dibanding post sendiri & pasar → pola
   dicatat → masuk brief penulis besok. Mingguan: pola mana yang konsisten.

### Tim penulis + juri pemilih (11 Nov, pemilik: "terapkan untuk kedua akun")

Untuk post dan nimbrung, Gemini 4 Argon ikut menulis dari brief yang sama dengan `claude2` (Carbon sempat ikut 11 Nov
14.45–23.5x lalu dilepas: lambat dan tidak pernah terpilih); semuanya tetap melewati pemeriksa kode. Argon sebagai juri lalu memilih calon dengan **peluang + arousal** tertinggi (seri = `claude2`). Keputusan ikut/tidak di
sebuah utas tetap milik `claude2`. Balasan komentar tetap `claude2` saja. Penulis terpilih dan skor juri dicatat di
`data/lab/kirim.jsonl` dan `otomat.jsonl`. Matikan: `LAB_TIM=0`.

Juri di lab **hanya memilih, tidak menolak**. Alasannya data: gerbang mesin nicho disetel untuk post non-jualan. Pada 28
balasan + 5 post lab yang sudah terkirim, juri memberi semua post produk peluang 1–3 dan "terasa AI/akun jualan" 8–9 (memang
akun jualan), dan skornya belum berhubungan dengan views (rho 0,00 pada 23 balasan; balasan ter-ramai 674 views diberi
peluang 2). Jadi di lab manfaat juri **belum terbukti**; yang pasti hanya ada dua gaya tulisan untuk dipilih. Evaluasi ulang
setelah ±30 kiriman tim: views dan klik per penulis, dan apakah pilihan juri mengungguli calon yang kalah.

## 5. Link affiliate & ukur klik

> **11 Nov:** ukuran klik harian = bagian "Links" di Insights Threads tiap kiriman (dibaca mesin, tersedia langsung;
> `alat/lab/klik.py`). Laporan Klik Shopee tetap sumber untuk komisi dan untuk membuktikan link rakitan tercatat.

Diketahui dari handover (Wane, 1–3 Nov): **Open API Shopee ditolak resmi untuk affiliator biasa** (galat 10035),
dan navigasi otomatis dashboard affiliate **memicu CAPTCHA**. Jalur yang dipakai Wane: **Custom Link (Link Khusus)**
manual + **Sub ID** + ekspor laporan. Komisi: atribusi last-click 7 hari; dilarang membeli lewat link sendiri.

**Sub ID per link** (format dicek ulang di dashboard setelah login): `lab` · `YYMMDD` · jenis `post|nim|bal` · nomor.
Dengan begitu klik bisa dipecah per post/nimbrung.

Pilihan jalur (diputuskan pemilik):

| Jalur | Cara | Untung | Risiko |
|---|---|---|---|
| **A. Kartu link (usul untuk minggu 1)** | Mesin menyiapkan URL produk + Sub ID; pemilik membuat Custom Link di HP/PC (±1 mnt/link) lalu menempelnya ke mesin | sesuai aturan, akun affiliate aman | ada jeda menunggu pemilik |
| B. Chrome lab mengisi form Custom Link | otomatis lewat CDP di sesi yang pemilik loginkan | tanpa jeda | **butuh pemilik mengubah aturan navigasi Shopee untuk lab**; CAPTCHA = berhenti; akun affiliate bisa dibatasi |
| ~~C. Open API~~ | **tertutup 8 Nov**: akun `arbaniannas` "tidak memiliki akses" | – | – |
| **D. Link rakitan (usul utama, perlu 1 uji)** | pola resmi artikel 184879: `https://s.shopee.co.id/an_redir?origin_link=<URL produk di-encode>&affiliate_id=<ID pemilik>&sub_id=lab-YYMMDD-post-1`; affiliate ID dicatat sekali dari dashboard | tanpa membuka dashboard, tanpa jeda, Sub ID unik per post | belum terbukti terlacak (uji 1 klik → cek Laporan Klik H+1); dugaan: link panjang hanya komisi dasar, tanpa XTRA (S&K SG, belum terverifikasi untuk ID) |

Larangan dari S&K Shopee SG s.2.2 (ID belum terbaca): link affiliate tidak boleh diubah atau dibungkus. Jadi **tidak memakai
pemendek pihak ketiga atau pengalih sendiri**; link dipakai apa adanya (rakitan resmi atau short link Shopee).

Sumber angka klik: **Laporan Klik dashboard affiliate** (ground truth). Jalur bacanya juga sama: ekspor manual pemilik
1×/hari ke Drive (`~/drive/nayla/...`) atau dibaca mesin (perlu ubah aturan). Angka Threads (views, balasan, kunjungan
profil) dibaca mesin dari Chrome lab.

Temuan riset `claude2` 8 Nov ([`riset-01-link-klik.md`](riset-01-link-klik.md), belum dicek di dashboard pemilik):
- Custom Link: maks 5 link sekaligus, maks 5 kolom Sub_id. Product Offer punya "Batch Get Link". Akun affiliate juga bisa
  "salin tautan" langsung dari aplikasi Shopee di HP (jalur A jadi ±10 detik per link).
- Ada **pedoman resmi ID untuk merakit link pendek affiliate** (help.shopee.co.id artikel 184879: struktur URL dengan
  affiliate ID + sub_id). Bila link rakitan sah dan terlacak, mesin bisa membuat link **tanpa membuka dashboard**
  (jalur D, sedang dicek).
- **Klik di Click Report baru muncul 1–2 hari kemudian**, bisa difilter per Sub_id. Akibatnya evaluasi "cepat" tidak bisa
  hanya dari klik Shopee: hari H memakai sinyal Threads (views, balasan, kunjungan profil, dan metrik `clicks` Threads
  Insights API bila bisa diakses), lalu dikoreksi dengan klik Shopee H+1/H+2.
- Aturan spam Meta mencakup komentar komersial berisi URL yang berulang; akun bisa dibatasi walau frekuensinya rendah.
  Karena itu link di nimbrung dibatasi dan teksnya tidak boleh berpola sama.

Temuan riset 02 ([`riset-02-link-rakitan-klik-threads.md`](riset-02-link-rakitan-klik-threads.md)):
- **Threads Insights API `clicks`** = klik URL yang dibagikan akun, **dipecah per `link_url`**, rentang `since/until`.
  Karena tiap post memakai Sub ID unik, URL-nya unik, sehingga klik bisa dipetakan ke post **tanpa menunggu H+1 Shopee**. Izin
  `threads_basic` + `threads_manage_insights`. Aplikasi Meta mode development bisa dipakai untuk akun yang menjadi
  **Threads Tester** di aplikasi itu (tanpa App Review; perlu 1 panggilan uji). Langkah pemilik: buat aplikasi Meta sendiri,
  tambahkan akun lab sebagai tester, lalu tempel token lewat `sudo nicho-simpan-rahasia` (Claude tidak melihat token).
- Rencana ukur: **Threads API clicks (cepat, per post)** + **Laporan Klik Shopee per Sub ID (ground truth, H+1/H+2)**.

## 6. Infra

- Chrome lab: `sudo bash pasang/vps/pasang_chrome.sh lab` → user `nicho-lab`, Xvfb `:96`, CDP `127.0.0.1:9224`,
  folder `/srv/nicho-lab`, konfig `/etc/nicho/chrome-lab.conf`. Chrome `nicho.thori` tidak disentuh.
- Login noVNC: `ssh -L 6096:127.0.0.1:6096 nicho-vps "sudo nicho-chrome-login mulai lab"` → `http://127.0.0.1:6096/vnc.html`.
- Cek login: `NICHO_CDP=http://127.0.0.1:9224 NICHO_AKUN=<akun lab> NICHO_KELUARAN=/srv/nicho-lab/keluaran NICHO_DB=data/lab.db python3 -m alat.chrome cek`.
- Kode lab: `alat/lab/` (memakai ulang `chrome`, `baca`, `otak`, `catat`, `arsip` lewat env), timer systemd `nicho-lab-*`.
- Kabar WA: saluran `threads` gerbang Kirana yang sama dengan nicho (`nicho-kabar`, `alat/kabar.py` di worktree
  `/home/kerja/mesin-nicho`); lab mengirim dengan `--akun sintenasmanee_`. Perintah masuk khusus lab belum tersambung.
- Satu IP VPS untuk dua akun Meta: Meta bisa menautkan keduanya. Bila akun lab dibatasi karena link, `nicho.thori`
  ikut berisiko. Risiko ini diterima atau tidak = keputusan pemilik.

## 7. Tahapan

| Tahap | Isi | Status |
|---|---|---|
| 0 | Chrome lab terpasang, pemilik login Threads akun lab + Shopee (+ affiliate.shopee.co.id) lewat noVNC, cek login | **selesai 8 Nov 07.58** |
| 1 | Pemilik membuka dashboard affiliate di noVNC, mesin hanya memotret (`alat/browser/potret.js`, tanpa navigasi): catat affiliate ID, bentuk Sub ID, Laporan Klik. Uji link rakitan (jalur D): 1 klik → cek H+1 | **sekarang** |
| 2 | Panen mirror 1 hari (baca saja) + bedah `claude2` → laporan "cara affiliator pasang link & produk apa" | **mulai 8 Nov** (alat siap, panen pertama) |
| 3 | Bangun `alat/lab/` (ditulis `claude2`, ditinjau Claude, tes `unittest`) | |
| 4 | Nyalakan post 1×/hari + nimbrung + evaluasi per post (atas perintah pemilik) | |

## 8. Keputusan terbuka

1. ~~Nama akun Threads lab~~: **`sintenasmanee_`** (login 8 Nov, `alat.chrome cek` = LOGIN).
2. ~~Akun Shopee~~: Shopee Affiliate **`arbaniannas`**, ID Affiliate `11315762041` (8 Nov). Sisa (pemilik): isi pembayaran & pajak;
   **Informasi Media terdaftar `@nicho.thori`, bukan akun lab**, jadi perlu diganti ke `sintenasmanee_` + isi Spesifikasi Kategori.
3. Jalur link & laporan klik (A/B/C/D di §5). Usul: D, dengan A sebagai cadangan. Lalu apakah pemilik mau membuat aplikasi Meta
   sendiri untuk Threads API (klik per post cepat; juga membuka jalur posting resmi lewat API, bukan klik browser).
4. ~~Link di balasan nimbrung~~: **diputuskan 8 Nov** = eksperimen lengan A/B/C, umur target 1–6 jam, maks 6 link/hari di
   minggu 1 (§4 langkah 4). Angka 6 = usul Claude; pemilik boleh mengubah.
5. Juri: `claude2` menilai tulisan `claude2` (model sama) melanggar K-20 handover. Usul: tetap `claude2` sesuai permintaan,
   tapi gerbang utama dipindah ke data klik nyata, dan juri dikalibrasi dari post pasar yang hasilnya diketahui.
