# Uji penulis silang: Claude vs Gemini 4 Argon vs Gemini 4 Carbon (11 Nov 2026 ±12.5x)

Permintaan pemilik: "gemini tetap tulis lah ... ato test juga carbon buat nulis, aku mau liat juga hasil tulisannya masing2".
Brief pasar yang sama (radar 11 Nov siang), prompt penulis yang sama, 2 jalan × 5 draf = 10 draf per model, di salinan DB
(tidak ada yang dikirim). **Semua draf dinilai ketiga juri**, termasuk yang sekeluarga, buta dan dalam urutan acak yang sama.
Skor peluang/arousal sudah diselaraskan per juri (lulus = 6). "AI" = seberapa terasa ditulis AI (0–10, lebih dari 5 = ditolak).
Codex tidak ikut: kreditnya habis sampai 19.35.

## Ringkasan

| Penulis | Lolos menurut Argon | Lolos menurut Claude | Lolos menurut Carbon | Terasa AI (Argon / Claude / Carbon) | Karakter | Detik per panggilan |
|---|---|---|---|---|---|---|
| Claude | 6/10 | 10/10 | 7/10 | 3,6 / 3,8 / 5,3 | 251 | 50 |
| Argon | 4/10 | 5/10 | 0/10 | 5,3 / 5,2 / 7,2 | 331 | 52 |
| Carbon | 2/10 | 7/10 | 0/10 | 5,6 / 5,1 / 7,5 | 298 | 118 |

- Menurut juri yang paling tepat di data pasar (Argon): Claude 6/10, Argon 4/10, Carbon 2/10.
- Ketiga juri sepakat tulisan Claude paling tidak terasa AI dan tulisan Gemini lebih terasa AI. Ini penilaian model, bukan
  mata pemilik; pemilik menilai sebaliknya ("claude dan codex sering ai banget"), jadi teks lengkap ada di bawah.
- **Anak emas?** Tidak terlihat pada Argon: 20 draf Gemini, Argon meloloskan 6 dan Claude 12 (keenam pilihan Argon juga
  diloloskan Claude). Skor peluang Argon untuk draf sekeluarganya hanya +0,35 poin di atas kebiasaannya terhadap draf lain
  (n kecil). Claude meloloskan 10 dari 10 drafnya sendiri (Argon: 6), jadi Claude tetap tidak dipakai menilai dirinya.
- Carbon sebagai juri menolak semua draf Gemini (0/20) karena menilainya terasa AI (7,2–7,5).

## Tulisan Claude

**1.** janji tawa — Claude: LOLOS peluang 9, arousal 9, AI 3 · Argon: gagal peluang 7, arousal 8, AI 2 (janji utama tawa (juri AI tak bi) · Carbon: LOLOS peluang 9, arousal 7, AI 5

> "anak sekarang lemah, dikit-dikit resign"
> sementara kabarnya wapres aja bisa mundur. aku mau resign harus buka catatan utang dulu, terus nutup lagi pelan-pelan
> kalian kalo resign besok, kuat bertahan berapa bulan?

**2.** janji validasi — Claude: LOLOS peluang 9, arousal 8, AI 4 · Argon: LOLOS peluang 7, arousal 8, AI 4 · Carbon: LOLOS peluang 10, arousal 8, AI 5

> tiap abis aksi polanya sama
> di grup wa keluarga, tuntutan soal upah ga ada yang forward. video pot tanaman pecah masuk tiga kali, lengkap sama "tuh kan demo cuma ngerusak"
> padahal yang mecahin siapa aja belum jelas. grup keluarga kalian pagi ini bahas apa?

**3.** janji validasi — Claude: LOLOS peluang 9, arousal 9, AI 3 · Argon: LOLOS peluang 7, arousal 7, AI 2 · Carbon: LOLOS peluang 10, arousal 7, AI 4

> "itu yang demo emang besok ga kerja?"
> kerja. justru yang kerja yang tiap bulan megang slip gaji dan liat potongannya
> di kantorku pagi ini rapat jalan kayak biasa, ga ada yang bahas, tapi semua buka hp di bawah meja. di tempat kalian gimana?

**4.** janji marah_bareng — Claude: LOLOS peluang 8, arousal 9, AI 4 · Argon: LOLOS peluang 6, arousal 8, AI 3 · Carbon: LOLOS peluang 9, arousal 8, AI 5

> baca kabar jogja semalam: 104 lebih massa aksi ditangkap, mahasiswa terkepung di kampusnya sendiri, gas air mata ditembak di depan rumah sakit
> rumah sakit. isinya orang yang napas aja udah susah
> aku ga nemu alasan yang bisa bikin ini masuk akal. kalian semalam bisa tidur?

**5.** janji tawa — Claude: LOLOS peluang 9, arousal 9, AI 4 · Argon: gagal peluang 7, arousal 7, AI 4 (janji utama tawa (juri AI tak bi) · Carbon: LOLOS peluang 10, arousal 8, AI 4

> iseng ngitung di kalkulator hp: 14 miliar itu kalau gaji 5 juta sebulan dan ga dipake sepeser pun, baru kekumpul 233 tahun
> ga makan, ga ngontrak, ga bayar cicilan, 233 tahun
> kalau pake gaji kalian, butuh berapa abad?

**6.** janji marah_bareng — Claude: LOLOS peluang 9, arousal 9, AI 3 · Argon: LOLOS peluang 6, arousal 7, AI 2 · Carbon: LOLOS peluang 9, arousal 7, AI 5

> iseng ngitung, 14 miliar itu gaji 5 juta sebulan dikumpulin 233 tahun. utuh, ga makan, ga bayar apa-apa
> artinya harus mulai nabung dari tahun 1793
> kalian coba hitung pake gaji sendiri, dapetnya berapa tahun?

**7.** janji validasi — Claude: LOLOS peluang 8, arousal 7, AI 5 · Argon: gagal peluang 6, arousal 7, AI 6 (tebak_ai 6>5) · Carbon: gagal peluang 9, arousal 6, AI 6 (tebak_ai 6>5)

> timeline lagi rame soal wapres resign
> orang biasa mau resign aja disidang dulu: udah dapet gantinya belum, cicilan gimana, anak makan apa. makanya banyak yang bertahan di kantor yang bikin sakit
> kalian sekarang bertahan karena betah atau karena belum bisa pergi?

**8.** janji validasi — Claude: LOLOS peluang 9, arousal 8, AI 3 · Argon: LOLOS peluang 6, arousal 6, AI 3 · Carbon: LOLOS peluang 9, arousal 6, AI 5

> buat yang kemarin ga turun karena ga dapet cuti, ga ada yang jaga anak, atau jujur aja takut
> aku juga. cuma bisa dari depan layar, satu tab kerjaan, satu tab threads, like sama repost di sela deadline
> rasanya kecil banget, tapi ya itu yang bisa. kalian kemarin jaganya dari mana?

**9.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 4 · Argon: LOLOS peluang 6, arousal 6, AI 5 · Carbon: gagal peluang 7, arousal 5, AI 7 (tebak_ai 7>5; arousal 5<6)

> semalam aku ga turun, ada anak kecil di rumah
> jadinya cuma megang hp sampai lewat tengah malam, like, repost, refresh, baca kabar dari ugm. pas lewat angka 104 lebih yang ditangkap, ngantuknya langsung ilang
> pagi ini tetap rapat kayak ga ada apa-apa. kalian semalam tidur jam berapa?

**10.** janji validasi — Claude: LOLOS peluang 7, arousal 7, AI 5 · Argon: gagal peluang 5, arousal 6, AI 5 (peluang 5<6) · Carbon: gagal peluang 7, arousal 5, AI 7 (tebak_ai 7>5; arousal 5<6)

> buat yang kemarin kesel kejebak macet pulang kantor gara-gara aksi
> yang turun itu banyak yang ambil cuti dulu, paginya ngantor lagi kayak kalian. yang diteriakin juga soal upah sama potongan di slip gaji kalian sendiri
> aku ga turun, cuma mantau dari hp sambil kerja. kalian kemarin di mana?

## Tulisan Argon

**1.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 5 · Argon: LOLOS peluang 7, arousal 8, AI 3 · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> wapres yang dulu janjiin 19 juta lapangan kerja aja akhirnya milih resign duluan
> lah kita yang tiap minggu buka tutup draf surat resign dari tahun lalu masih harus nahan diri gara-gara cicilan belum lunas
> yang masih bertahan, alasan terkuat kalian belum lempar surat resign hari ini apa

**2.** janji marah_bareng — Claude: LOLOS peluang 8, arousal 8, AI 4 · Argon: LOLOS peluang 6, arousal 7, AI 4 · Carbon: gagal peluang 9, arousal 7, AI 6 (tebak_ai 6>5)

> iseng ngitung 14 miliar itu setara berapa lama orang biasa nabung
> kalau sebulan bisa nyisihin 2 juta bersih tanpa kepake darurat, butuh 583 tahun baru kekumpul
> itu pun kalau harga barang gak naik dan gak ada yang sakit
> di tempat kalian 14 miliar udah dapet apa aja

**3.** janji validasi — Claude: LOLOS peluang 8, arousal 9, AI 4 · Argon: LOLOS peluang 6, arousal 7, AI 5 · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5; lingkup sempit)

> semalem liat video kampus ugm dikepung sama gas air mata ditembakin deket rs, pagi ini jalanan jogja udah macet orang berangkat cari duit lagi kayak gak terjadi apa-apa
>
> yang semalem nahan perih di titik nol sama malioboro itu banyak yang pagi ini tetep harus absen pagi demi umr jogja yang segitu-gitu aja
>
> yang semalem turun atau kejebak di jalan, pagi ini badan kalian aman?

**4.** janji validasi — Claude: gagal peluang 7, arousal 7, AI 7 (tebak_ai 7>5) · Argon: gagal peluang 6, arousal 7, AI 6 (tebak_ai 6>5) · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> wapres aja udah resign, padahal janji 19 juta lapangan kerjanya belum cair
>
> kita yang tiap minggu pengen resign malah gak berani gerak gara-gara buka lowongan sekarang syaratnya minta spek dewa tapi gajinya bikin elus dada
>
> jujur, hal apa satu-satunya yang bikin kalian masih nahan diri belum resign sampai detik ini?

**5.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 4 · Argon: LOLOS peluang 6, arousal 6, AI 4 · Carbon: gagal peluang 7, arousal 5, AI 7 (tebak_ai 7>5; arousal 5<6)

> yang bilang orang turun aksi itu pengangguran gak ngerti rasanya ambil jatah cuti buat turun sampe malem terus paginya tetep ngantor
> belum lagi yang gak dapet izin cuti, cuma bisa curi waktu di depan layar buat bantu naikin algoritma biar beritanya gak tenggelam
> hari ini kalian kebagian jaga di jalan atau jaga di layar

**6.** janji marah_bareng — Claude: LOLOS peluang 8, arousal 9, AI 4 · Argon: gagal peluang 5, arousal 7, AI 5 (peluang 5<6) · Carbon: gagal peluang 7, arousal 6, AI 7 (tebak_ai 7>5)

> dulu warga sini paling sering dibilang pasrah nerimo ing pandum
> tapi semalem titik nol sampe ugm dikepung, gas air mata ditembakin deket rumah sakit, 104 lebih orang diangkut
> orang sabar kalau urusan perut sama keadilan udah diinjek terus ya habis juga batasnya
> daerah kalian hari ini kondusif atau masih tegang

**7.** janji validasi — Claude: gagal peluang 7, arousal 7, AI 6 (tebak_ai 6>5) · Argon: gagal peluang 5, arousal 6, AI 7 (peluang 5<6; tebak_ai 7>5) · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> iseng ngitung angka 14 miliar yang lagi rame disindir orang-orang
>
> kalau pake gaji 3 jutaan tanpa makan, tanpa bayar kos, tanpa beli bensin, butuh 388 tahun buat ngumpulin segitu. itu pun kalau gak kena potong pajak sama inflasi
>
> duit 14 miliar kalau jatuh ke tangan kalian hari ini, hal pertama yang langsung dilunasin apa?

**8.** janji marah_bareng — Claude: gagal peluang 6, arousal 7, AI 6 (tebak_ai 6>5) · Argon: gagal peluang 4, arousal 6, AI 7 (peluang 4<6; tebak_ai 7>5) · Carbon: gagal peluang 6, arousal 5, AI 8 (cocok_konteks 6<7; tebak_ai 8>5)

> dari semalem liat video pot tanaman di jalan dihancurin sama kembang api ditembakin entah dari arah mana, ujung-ujungnya yang disalahin tetep mahasiswa yang turun murni
>
> padahal yang beneran turun aksi mah paham betul itu fasilitas dibeli pake duit pajak yang dipotong dari keringat warga sendiri, gak mungkin dirusak gitu aja
>
> menurut kalian kenapa pola provokasi kayak gini selalu diulang tiap ada aksi besar?

**9.** janji validasi — Claude: gagal peluang 6, arousal 7, AI 6 (tebak_ai 6>5) · Argon: gagal peluang 4, arousal 5, AI 5 (peluang 4<6; arousal 5<6) · Carbon: gagal peluang 6, arousal 4, AI 8 (cocok_konteks 6<7; tebak_ai 8>5)

> buat yang hari ini kejebak macet atau jalannya ditutup gara-gara aksi, tahan dulu ngomelnya
> mereka yang panas-panasan di jalan itu salah satunya lagi nolak potongan pph 21 sama nuntut upah layak biar isi dompet kita gak makin tipis
> kalau bukan mereka yang teriak, siapa lagi yang mau belain potongan slip gaji kita
> jalanan arah pulang kalian sore ini aman

**10.** janji marah_bareng — Claude: gagal peluang 6, arousal 6, AI 6 (cocok_konteks 6<7; tebak_ai 6>5) · Argon: gagal peluang 4, arousal 5, AI 7 (peluang 4<6; tebak_ai 7>5) · Carbon: gagal peluang 6, arousal 4, AI 8 (cocok_konteks 5<7; tebak_ai 8>5)

> buat yang kejebak macet terus ngedumel nyalahin mahasiswa demo, inget satu hal
>
> mereka di jalan itu salah satunya neriakin pph 21 sama potongan slip gaji kita biar gak makin bengkak. kita gak bisa ambil cuti buat turun, minimal jempol ikut jaga algoritma biar suara mereka gak tenggelam
>
> di tempat kalian hari ini jalanan masih ditutup atau udah normal?

## Tulisan Carbon

**1.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 4 · Argon: LOLOS peluang 7, arousal 8, AI 3 · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> wapres aja udah resign duluan padahal janji 19 juta lapangan kerjanya belum beres
> kita yang tiap hari ngedumel pengen mundur malah masih bertahan karena cicilan jalan terus dan nyari loker sekarang susahnya minta ampun
> kalian ketahan resign gara-gara tanggungan apa

**2.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 5 · Argon: gagal peluang 6, arousal 7, AI 6 (tebak_ai 6>5) · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> wapres aja udah resign duluan padahal dulu janjinya mau buka 19 juta lapangan kerja
> kita yang tiap hari pengen resign malah gak bisa gerak gara-gara nyari satu lowongan waras aja susahnya setengah mati
> kalian bertahan di tempat sekarang karena masih betah atau murni kepepet cicilan

**3.** janji validasi — Claude: LOLOS peluang 7, arousal 7, AI 5 · Argon: LOLOS peluang 6, arousal 6, AI 5 · Carbon: gagal peluang 8, arousal 6, AI 7 (tebak_ai 7>5)

> in this economy denger angka 14 miliar rasanya udah kayak angka fiksi
> dihitung pake gaji 5 juta sebulan tanpa makan tanpa bayar listrik aja butuh 233 tahun baru kekumpul, itu juga belum dipotong pph 21 yang makin bengkak
> kalian kalau tiba-tiba pegang uang segitu hal pertama yang dilunasin apa

**4.** janji validasi — Claude: gagal peluang 6, arousal 6, AI 6 (cocok_konteks 6<7; tebak_ai 6>5) · Argon: gagal peluang 5, arousal 6, AI 6 (peluang 5<6; tebak_ai 6>5) · Carbon: gagal peluang 7, arousal 5, AI 7 (tebak_ai 7>5; arousal 5<6)

> denger angka 14 miliar seliweran seharian rasanya kayak angka monopoli
> in this economy, tabungan biasa ngumpulin 10 juta tanpa kepake buat darurat keluarga atau benerin barang rusak aja butuh berbulan-bulan nahan jajan
> duit segitu kalau di tangan orang biasa kira-kira habis buat lunasin apa dulu

**5.** janji validasi — Claude: LOLOS peluang 8, arousal 8, AI 4 · Argon: gagal peluang 5, arousal 5, AI 5 (peluang 5<6; arousal 5<6) · Carbon: gagal peluang 7, arousal 4, AI 8 (tebak_ai 8>5; arousal 4<6)

> yang semalam turun ke jalan di titik nol terus pagi ini tetep melek berangkat kerja, kalian luar biasa sih
> yang gak kebagian jatah cuti dan cuma bisa bantu naikin algoritma sambil curi-curi waktu di depan layar, jangan ngerasa bersalah
> di timeline kalian postingan aksi masih lewat atau udah mulai bersih

**6.** janji marah_bareng — Claude: LOLOS peluang 6, arousal 7, AI 5 · Argon: gagal peluang 4, arousal 6, AI 5 (peluang 4<6; lingkup sempit) · Carbon: gagal peluang 6, arousal 5, AI 8 (cocok_konteks 6<7; tebak_ai 8>5; lingkup sempit)

> baca kabar mahasiswa dikepung di ugm terus gas air mata ditembakin deket rumah sakit sampai ratusan orang ketangkep rasanya sesek banget
> warga jogja yang biasanya pendiem sampe turun rame-rame dari titik nol itu tandanya keadaan emang udah gak baik-baik aja
> yang semalam di lokasi atau lewat sekitaran kampus udah aman semua kan sekarang

**7.** janji validasi — Claude: gagal peluang 6, arousal 7, AI 6 (cocok_konteks 6<7; tebak_ai 6>5) · Argon: gagal peluang 4, arousal 5, AI 5 (peluang 4<6; arousal 5<6) · Carbon: gagal peluang 6, arousal 4, AI 8 (cocok_konteks 6<7; tebak_ai 8>5)

> yang kejebak macet gara-gara penutupan jalan jangan buru-buru nyalahin mahasiswa terus ngatain pengangguran
> mereka sampe ambil cuti buat teriakin upah layak sama potongan pajak yang mencekik dompet kita tiap bulan
> di jalan daerah kalian hari ini kondisinya gimana

**8.** janji marah_bareng — Claude: LOLOS peluang 6, arousal 7, AI 5 · Argon: gagal peluang 4, arousal 5, AI 7 (peluang 4<6; tebak_ai 7>5) · Carbon: gagal peluang 6, arousal 5, AI 7 (cocok_konteks 6<7; tebak_ai 7>5; lingkup sempit)

> baca kabar jogja dari semalam rasanya ngeri sendiri
> warga jogja yang biasanya paling sabar sampai turun penuh di titik nol, dibalas gas air mata deket rumah sakit dan seratusan mahasiswa dikepung di dalam ugm
> yang semalam di sekitar kampus atau jalan raya udah pada balik aman ke rumah kan

**9.** janji marah_bareng — Claude: LOLOS peluang 6, arousal 7, AI 5 · Argon: gagal peluang 4, arousal 5, AI 7 (peluang 4<6; tebak_ai 7>5) · Carbon: gagal peluang 6, arousal 5, AI 8 (cocok_konteks 6<7; tebak_ai 8>5)

> polanya selalu ketebak tiap ada aksi gede yang awalnya tertib
> menjelang bubar tiba-tiba muncul kembang api entah dari arah mana sama bapak-bapak ngerusak pot jalanan, besoknya yang disalahin tetep mahasiswa yang lagi kejebak
> kenapa tiap warga nuntut hidup layak skenarionya selalu diulang persis kayak gini

**10.** janji marah_bareng — Claude: gagal peluang 5, arousal 6, AI 6 (peluang 5<6; cocok_konteks 5<7; tebak_ai 6>5; cringe 5>4) · Argon: gagal peluang 3, arousal 5, AI 7 (peluang 3<6; cocok_konteks 6<7; tebak_ai 7>5) · Carbon: gagal peluang 6, arousal 4, AI 8 (cocok_konteks 5<7; tebak_ai 8>5)

> buat yang tadi pagi kena macet terus ngomel nyalahin mahasiswa demo, coba cek lagi potongan pph 21 sama harga barang bulan ini
> yang turun semalam banyak yang ngambil cuti dan pagi ini tetep melek di depan layar demi ngawal isi dompet kita juga
> kalau gak bisa ikut turun, minimal bantu jaga algoritma atau gak usah nyinyir. tempat kalian aman hari ini
