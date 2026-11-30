# Riset 02: struktur link affiliate rakitan & metrik klik Threads API (8 Nov 2026)

> Dikerjakan `claude2` lewat WebSearch/WebFetch, 8 Nov ±05.55 WIB. Belum diuji: link rakitan perlu 1 klik uji lalu
> dicek di Laporan Klik; Threads API perlu 1 panggilan uji dengan aplikasi Meta milik pemilik.

Poin 1 dan 2 sudah terbaca. Poin 3 masih menunggu agen riset kebijakan pemendek Shopee yang sedang berjalan.

**1) Artikel 184879** — https://help.shopee.co.id/portal/10/article/184879 (terbaca penuh; varian `/portal/article/184879` hanya memuat teks "Help Center", tanpa isi artikel)
- FAKTA: Polanya `https://{domain}/an_redir?origin_link={URL tujuan yang di-encode}&affiliate_id={affiliate id}&sub_id={v1}-{v2}-{v3}-{v4}-{v5}`. Contoh di artikel memakai domain `s.shopee.co.id`, dan satu contoh product feed memakai `shope.ee`.
- FAKTA: Nama parameternya `affiliate_id` dan `sub_id`. `sub_id` berisi sampai 5 nilai yang dipisah tanda "-". Kita tidak menambah parameter lain. Shopee sendiri yang mengisi `uls_trackid`, `utm_term`, `utm_source=an_{affiliate_id}`, `utm_medium=affiliates`, `utm_content` (berisi sub_id), dan `utm_campaign`.
- FAKTA: Pemendekan tidak wajib. Langkah 5 menyebut link boleh dipakai langsung "atau mempersingkatnya menggunakan fitur penyingkat link". Fitur penyingkat itu tidak disebut namanya.
- FAKTA: Artikel ini tidak menyatakan link rakitan sendiri sah atau terlacak untuk klik dan komisi. Artikel ini juga tidak memuat bagian syarat atau larangan. Jalur lain yang disebut: ambil `product_shortlink` dari product feed di dasbor (Kreatif > Tampilan Produk).
- DUGAAN: Karena artikel resmi mengajarkan pola ini, link rakitan kemungkinan terlacak. Perlu diuji dengan satu klik, lalu dicek di laporan klik.

**2) Threads API Insights** — https://developers.facebook.com/docs/threads/insights
- FAKTA: `clicks` hanya ada di User Metrics (tingkat akun), dengan deskripsi "The number of times people clicked on URLs you shared." Metrik per media hanya mencakup views, likes, replies, reposts, quotes, dan shares.
- FAKTA: Hasilnya berupa `link_total_values` yang dipecah per `link_url`, dan tidak butuh parameter breakdown.
- DUGAAN: Kalau tiap post memakai URL unik (misalnya sub_id berbeda), klik bisa dipetakan ke post.
- FAKTA: Rentang waktu diatur lewat `since`/`until` (Unix timestamp atau tanggal). Tanpa keduanya, default-nya kemarin sampai hari ini. Batas paling awal 13 April 2024 (1712991600), dan data sebelum 1 Juni 2024 tidak dijamin.
- FAKTA: Izin yang dibutuhkan adalah `threads_basic` dan `threads_manage_insights`.
- FAKTA: Halaman get-started menyebut "Threads testers can grant your app these permissions at any time". App Review hanya diperlukan untuk pengguna tanpa peran di aplikasi. Sumber: https://developers.facebook.com/docs/threads/get-started dan https://developers.facebook.com/docs/development/build-and-test/app-roles
- DUGAAN: Mode development bisa membaca insights akun sendiri yang terdaftar sebagai Threads Tester. Tidak ada kalimat dokumentasi yang menyatakannya secara eksplisit, jadi perlu satu panggilan uji.

**3) Pemendek pihak ketiga atau redirect sendiri**
- FAKTA: Halaman S&K Indonesia (https://affiliate.shopee.co.id/terms) tidak terbaca; hanya judulnya yang muncul. Tidak ada teks resmi Indonesia tentang hal ini yang bisa saya baca.
- FAKTA (S&K Singapura, bukan Indonesia): Afiliasi dilarang "alter or modify or create derivative works of the Affiliate Links" tanpa izin tertulis (s.2.2). Juga dilarang memakai bot dan cara curang untuk "conceal" klik atau konversi (s.6.4). Kata "redirect" dan "shorten" tidak muncul di bagian yang terbaca, dan teksnya terpotong. Sumber: https://help.shopee.sg/portal/4/article/77189
- TIDAK TERVERIFIKASI: Cuplikan mesin pencari dari https://help.shopee.sg/portal/10/article/125983 (halamannya sendiri tidak terbaca) menyebut short link Shopee berpeluang dapat komisi Shopee + XTRA, sedangkan link panjang hanya komisi dasar. Satu ringkasan juga memasukkan link yang dibungkus pemendek pihak ketiga ke kelompok komisi dasar.
- FAKTA: Atribusi ditentukan oleh affiliate ID di `utm_source` URL akhir. Sumber: https://help.shopee.sg/portal/10/article/126383
- DUGAAN: Redirect yang meneruskan URL Shopee utuh kemungkinan tetap terlacak, tapi bisa kehilangan kelayakan XTRA. Redirect yang membuang atau mengubah query string akan memutus atribusi.

Opsi paling aman untuk sekarang adalah memakai short link resmi Shopee secara langsung. Untuk kepastian, baca S&K Indonesia lewat browser yang sudah login, atau tanyakan ke dukungan afiliasi Shopee.
