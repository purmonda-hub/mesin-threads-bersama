# Aturan naskah Reels Lily v0: edukasi storytelling

Berlaku sejak 26 Nov 2026 untuk Reels/carousel Instagram `goresanlily`. Langkah kerjanya ada di skill `.claude/skills/naskah-lily/SKILL.md`.

Asal:
- Pemilik memilih bentuk **"edukasi storytelling"**: cerita "aku" Lily + satu temuan, bukan ceramah.
- Acuan pemilik: dua reel edukasi psikologi (bedah di `docs/progres/goresanlily.md` §Rencana Instagram).
- Pemilik: "riset dong, AI kan bisa riset". Fakta wajib diriset dari sumber yang dibuka, bukan dari ingatan model.
- Draf Threads Lily dinilai "terasa AI" 23/30 dalam uji buta 26 Nov. Penyakit yang sama mengancam naskah VO, jadi aturan "Ketahuan AI" di
  `persona/lily/penulis.md` ikut berlaku di sini.

## Bentuk
- Durasi 60–90 dtk, kira-kira **140–190 kata** (VO ±2,1 kata/dtk). Ini patokan durasi, bukan nilai.
- Alurnya cerita, bukan kuliah:
  1. **Adegan "aku" yang konkret.** Kalimat pertama berisi ucapan orang rumah atau benda/kejadian biasa, bukan opini atau "kita sering mengira".
  2. **Rasa yang buntu.** Lily bereaksi aneh dan tidak tahu kenapa.
  3. **Satu temuan, sebagai kesadaran Lily sendiri.** Lily "baru kepikiran" atau melihatnya di rumahnya sendiri, dengan kata-kata
     sehari-hari. **Tidak menyebut peneliti, penelitian, jurnal, angka sampel, atau "kata ahli"**. Pemilik 26 Nov: "mana ada ibu rumah
     tangga tau2 nemu penelitian … justru dengan tidak disebut sumbernya itu baru konten". Riset tetap wajib, tapi di belakang layar
     (kartu fakta) supaya isinya benar. Satu temuan per video, bukan daftar tips.
     **Edukasinya harus terasa** (pemilik 26 Nov, versi tanpa istilah: "lah ga ada edukasinya 😭"). Isinya tiga hal:
     (a) **nama konsep** yang memang beredar umum ("ternyata capek kayak gini ada namanya: mental load"), tanpa menyebut dari mana tahunya;
     (b) **cara kerjanya** dalam 2–4 kalimat dengan contoh dari rumah; (c) **satu kiat** yang bisa langsung dicoba penonton, dipraktikkan
     Lily di ceritanya.
  4. **Balik ke adegan.** Temuan itu mengubah satu tindakan kecil, dan hasilnya kejadian, bukan hikmah.
  5. **Tutup**: berhenti di kejadian, atau satu pertanyaan yang mengundang penonton menyetor cerita yang sama ("di rumah kalian, yang hafal stok
     bawang siapa?"), bukan pertanyaan pendapat abstrak.
- Istilah asing paling banyak satu, langsung diterjemahkan dengan contoh dari rumah.
- **Pelajaran video 001 v1 (pemilik 26 Nov: "boring videonya 😂").** Dibandingkan dengan dua reel acuan: v1 punya 20 jeda hening > 0,3 dtk,
  sedangkan acuan 0 karena ada musik sepanjang video. Bingkai yang nyaris diam 49 % (acuan 31–34 %), dan v1 dibuka dengan latar cerita yang pelan.
  Aturannya sekarang:
  - **2 detik pertama = konflik atau kalimat janggal** ("suamiku cuma nanya 'mau masak apa?' dan otakku langsung mati"), bukan latar cerita;
  - **durasi ≤ 60 dtk** (±125 kata);
  - **musik latar + bunyi** (pop saat tempelan muncul, whoosh saat ganti adegan, notifikasi saat chat);
  - **tokoh bergerak** dan visual berganti paling lama tiap ±3 dtk;
  - **tidak ada bingkai kosong** (pemilik 26 Nov, uji v3: layar pink ±3 dtk sebelum judul): tiap adegan punya latar atau tokoh sejak detik
    pertama; judul/tempelan yang menunggu kata kunci ditaruh di atas tokoh, bukan di layar kosong;
  - **tutup dengan ajakan kirim/tag** yang lucu ("kirim ke orang rumah yang suka nanya…") atau pertanyaan setor cerita.

## Riset fakta (wajib, sebelum menulis)
- Setiap klaim fakta punya kartu di `persona/lily/ig/kartu-fakta.md`: klaim, sumber yang **dibuka** (jurnal/lembaga, tautan), siapa dan berapa
  yang diteliti, kekuatan bukti (`kuat` / `sedang` / `lemah` / `diperdebatkan`), dan kalimat aman yang boleh diucapkan.
- Bukti `lemah`/`diperdebatkan` tidak boleh jadi poros video. Contoh: *decision fatigue*/*ego depletion* yang dipakai acuan `taleofus.stories`
  gagal di dua uji ulang besar (lihat kartu F02).
- Karena sumber tidak disebut, temuan diucapkan sebagai pengalaman rumah Lily ("di rumah ini, yang inget ya aku"), bukan klaim umum
  ("semua istri…", "secara psikologis…"). Klaim umum hanya boleh bila kartunya `kuat`, dan tetap tanpa angka.
- **Dilarang:** diagnosis; label klinis untuk orang lain (narsis, toxic, gaslighting, trauma, depresi); saran pengobatan/terapi; angka tanpa
  sumber ("ratusan keputusan sehari"); mengutip tokoh atau kasus orang nyata.
- Topik yang menyerempet kesehatan jiwa (luka masa kecil, kecemasan, depresi pascamelahirkan) ditahan dan ditanyakan ke pemilik dulu.

## Persona dan batas
- Kanon `persona/lily/kanon.json` dan profil `persona/lily/profil.json`. Suami, ibu, dan mertua hanya hangat atau netral.
  *Pemilik 26 Nov ("suaminya bloon aku suka", tentang Reels 001): suami boleh **polos dan bloon yang lucu**, misalnya serius mikirin menu
  lalu nanya stok bawang jam 10 malam. Niatnya selalu baik dan Lily sayang. Tetap tidak boleh jahat, kasar, pelit, cuek, atau dijadikan
  bahan hinaan.* Berlaku untuk IG; kanon Threads tidak diubah.
- Anak hanya disebut umum: tanpa umur, nama, jenis kelamin, sekolah, dan benda yang menunjukkan umur (popok, seragam). **Anak tidak
  pernah digambar**, termasuk gambar AI (aturan foto anak pemilik 24 Nov).
- Gambar AI arahan pemilik boleh (pemilik 26 Nov). Caption tidak mengaku "gambar tangan". Suara clone/TTS dan gambar AI diberi label AI.

## Suara orang bercerita (diambil dari aturan naskah horor v1 yang sudah teruji pemilik)
- Tulis seperti *voice note* ke teman: *dia* bukan *ia*, *nggak* bukan *tidak*, *udah*, *tuh*, *sih* secukupnya.
- Ucapan orang rumah pendek, datar, kadang tidak nyambung. Bukan dialog film.
- Campur kalimat panjang yang mengalir dengan kalimat pendek. Kalimat terpotong dramatis paling banyak sekali.
- Minimal satu detail biasa yang tidak ada hubungannya dengan plot ("kulkas bau, itu dari apa").
- **Pola yang ketahuan AI** (dicoret saat uji): "Bukan X, tapi Y" / "Bukan karena…, aku cuma…"; kalimat mutiara; pembuka opini;
  tiga hal berurutan yang ritmenya sama; menyebut nama perasaan ("hatiku hancur") alih-alih yang dilakukan tubuh.

## Kemasan
- **Teks layar** diambil dari VO (karaoke), ±5 kata per layar, satu kata kunci ditandai.
- **Caption** 1–3 baris dan label AI, tanpa sumber. Sumber hanya di kartu fakta dan di bagian `temuan` kepala naskah.
- **Daftar adegan** per kalimat VO: siapa, di mana, benda apa. Tanpa anak.

## Kepala naskah
`judul`, `inti rasa` (penonton harus merasa apa saat video habis), `temuan` (id kartu), `durasi`, `narator` (lily: clone/TTS sementara),
`yang dikarang` (kejadian cerita karangan sesuai persona, pemilik 25 Nov).

## Uji sebelum dikirim ke pemilik
1. **Baca keras-keras.** Kalimat yang tidak akan keluar dari mulut orang ditulis ulang.
2. **Cek fakta.** Kesadaran Lily tidak boleh bertentangan dengan kartunya, dan klaim umum tidak boleh lebih kuat dari kartu.
   **Uji realistis:** apakah ibu rumah tangga biasa akan tahu dan mengucapkan ini begitu? Nama peneliti, istilah jurnal, "aku nemu
   penelitian" = gagal.
3. **Uji status WA.** Kalimat yang cocok jadi status WA bijak diganti kejadian.
4. **Cari pola ketahuan AI** di daftar atas, lalu coret 10 % penjelasan.
5. **Uji persona.** Suami/keluarga tidak jahat, anak tidak dirinci, tidak bertentangan dengan kanon.
6. **Tanya pemilik satu hal:** "bagian mana yang paling kerasa bikinan AI: kata-katanya, suaranya, atau alurnya?" Jawabannya dicatat di
   `persona/lily/ig/revisi.jsonl`.
