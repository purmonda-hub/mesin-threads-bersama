# Riset 01: link affiliate Shopee & data klik (8 Nov 2026)

> Dikerjakan `claude2` (purmonda Max 20x) lewat WebSearch/WebFetch, 8 Nov ±05.45 WIB, atas permintaan pemilik
> ("analisa pakai claude2"). Belum diverifikasi di dashboard affiliate pemilik. Pertanyaan asli: tugas riset di sesi Claude.


Sebagian besar halaman bantuan Shopee yang saya temukan berasal dari SG, MY, atau PH, bukan ID. Nama menu dan batas di portal Indonesia perlu dicek langsung.

### a) Membuat link affiliate
- **FAKTA:** Custom Link mengubah maksimal 5 link sekaligus, satu link per baris, dan menyediakan maksimal 5 kolom Sub_id. Sumber: halaman SG ([help.shopee.sg/…/125979](https://help.shopee.sg/10/article/125979-How-to-Get-Link-in-Batch), [FAQ 126383](https://help.shopee.sg/10/article/126383-Shopee-Affiliate-Program-FAQ)). Untuk Indonesia, batas 5 link ini dikonfirmasi oleh posting pengguna, bukan sumber resmi ([threads.com/@itsmezatty_zz](https://www.threads.com/@itsmezatty_zz/post/DYe-mJ8kuKk/shopee-affiliate-account-custom-link-link-product-maximum-link-untuk-convert/)).
- **FAKTA:** Untuk batch, buka Product Offer, centang beberapa produk, lalu pilih Batch Get Link (Sub_id opsional) ([help.shopee.com.my](https://help.shopee.com.my/portal/10/article/124025-[ENG]-How-To-Batch-Get-Link-From-Affiliate-Portal)).
- **FAKTA:** Ada pedoman resmi Indonesia untuk membuat link pendek affiliate, berisi struktur URL dengan affiliate ID dan parameter sub_id ([help.shopee.co.id/…/184879](https://help.shopee.co.id/portal/10/article/184879-[Shopee-Affiliate-Program]-Pedoman-Pembuatan-Link-Pendek-Affiliate)). Ini kandidat terkuat untuk membuat link tanpa membuka dashboard, jadi halaman ini perlu dibaca penuh.
- **FAKTA:** Di aplikasi Shopee, akun affiliate bisa membuka produk lalu "salin tautan" untuk mendapat link affiliate ([CNBC Indonesia](https://www.cnbcindonesia.com/tech/20250321130604-37-620605/libur-lebaran-cari-duit-cek-3-cara-daftar-afiliator-shopee-pakai-hp)).
- **TIDAK DITEMUKAN:** aturan resmi soal format karakter dan panjang Sub ID, serta ekstensi browser resmi. Ekstensi yang beredar buatan pihak ketiga.

### b) Data klik
- **FAKTA:** Sub_id bisa dimasukkan sebagai filter di Click Report dan Conversion Report. Klik baru muncul **1–2 hari** kemudian, pesanan beberapa hari kemudian ([FAQ SG](https://help.shopee.sg/10/article/126383-Shopee-Affiliate-Program-FAQ)).
- **FAKTA (sumber lama):** Panduan onboarding ID yang berusia sekitar 4,5 tahun menyebut laporan klik bisa diunduh sebagai CSV ([anyflip](https://anyflip.com/wvjgj/qafv/basic)).
- **DUGAAN:** Laporan kemungkinan hanya per hari, bukan per jam. Belum ada sumber yang menyebut granularitas per jam.
- **FAKTA:** Threads mulai menampilkan klik link (link bio dan link di post) sejak Mei 2025 ([gigazine](https://gigazine.net/gsc_news/en/20250516-threads-add-5-links-profiles)). Namun Engadget melaporkan statistik klik ini dihapus saat tampilan Insights dirombak ([engadget](https://engadget.com/2251592/threads-is-overhauling-its-in-app-analytics-with-more-details-except-for-link-clicks)). Threads Insights API mendokumentasikan metrik `clicks` untuk URL yang dibagikan ([developers.facebook.com](https://developers.facebook.com/documentation/threads/insights.md)). Saya belum memastikan apakah metrik itu tersedia per post atau per hari.

### c) Aturan Shopee Affiliate
- **FAKTA:** Pembelian yang dinilai curang, tidak memenuhi syarat, atau duplikat tidak dihitung. Klik atau konversi yang curang dilarang, dan dana di akun yang dicurigai bisa diblokir ([FAQ SG](https://help.shopee.sg/portal/10/article/126383-Shopee%20Affiliate%20Program%20FAQ)).
- **FAKTA dari pihak ketiga:** Shopee melarang membeli lewat link sendiri ([Involve Asia](https://helpcentre.involve.asia/portal/en/kb/articles/can-i-purchase-from-my-own-links), [panduan spam/fraud](https://helpcentre.involve.asia/portal/en/kb/articles/shopee-rejection-reason-spam-fraud)).
- **FAKTA (sumber sekunder):** Peserta dilarang tidak jujur atau memanipulasi apa yang dipromosikan ([skripsi UIN Suka](https://digilib.uin-suka.ac.id/id/eprint/65000/1/17103080007_BAB-I_IV-atau-V_DAFTAR-PUSTAKA.pdf)).
- **TIDAK DITEMUKAN:** teks resmi ID soal kewajiban pengungkapan dan larangan bot. **DUGAAN:** larangan akses otomatis ada di S&K portal. CAPTCHA yang muncul saat navigasi otomatis mendukung dugaan ini. Teks S&K di affiliate.shopee.co.id perlu dibaca langsung.

### d) Threads dan tautan
- **FAKTA:** Pada Mei 2025 Meta mulai lebih sering menampilkan post bertautan di rekomendasi. Pada Juni 2025 Mosseri bilang tautan "sudah bekerja jauh lebih baik" ([engadget](https://www.engadget.com/social-media/threads-is-finally-embracing-links-150012499.html), [socialmediatoday](https://www.socialmediatoday.com/news/meta-says-link-posts-ranked-properly-threads-reach/750126/)). Engagement post bertautan tetap rendah, sekitar 2,34% menurut data Buffer, dan klik dari Threads tetap kecil ([engadget](https://www.engadget.com/social-media/threads-users-still-barely-click-links-170139103.html)).
- **FAKTA:** Aturan spam Meta mencakup komentar berulang dan komentar komersial berisi URL. Akun bisa dibatasi walau frekuensinya rendah jika isinya berulang ([dailydot](https://dailydot.com/instagram-url-website-links-banned-comments)). Threads juga sudah memberlakukan batas baca dan tulis untuk menahan spam ([trendingtopics](https://www.trendingtopics.eu/lese-oder-schreiblimits-threads-fuehrt-massnahmen-gegen-spam-ein/)).
- **TIDAK DITEMUKAN:** batas jumlah tautan yang resmi. **DUGAAN:** membalas post orang lain dengan link affiliate yang mirip-mirip secara berulang adalah pola berisiko tinggi untuk dibatasi.

**Saran langkah berikut:** baca penuh artikel 184879 (link pendek tanpa dashboard) dan dokumentasi Threads Insights API (metrik `clicks`). Keduanya bisa menghindari CAPTCHA dashboard.
