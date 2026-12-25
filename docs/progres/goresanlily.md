# Progres akun `goresanlily` (Lily) — mulai 24 Nov 2026

Target pemilik: **pengikut dalam 1 bulan (s/d 24 Des 2026)**, arah influencer. Persona & batas: `persona/lily/kanon.json`, `persona/lily/penulis.md`,
latar: `docs/rancangan/persona-istri.md`. Akun Meta sama dengan Nicho; akun lab TIDAK ada di portofolio Meta-nya (pemilik 25 Nov).

## Cara jalan
- Worktree `~/mesin-lily` (segarkan: `sh persona/lily/siapkan.sh`), DB `~/.config/threads-goresanlily/lily.db`, kirim lewat API resmi (`persona/lily/akun/*.py` =
  salinan skrip; yang dipakai di `~/.config/threads-goresanlily/`). `token.json` tidak pernah dibuka/dicetak; `cek_izin.py` menampilkan izin & masa berlaku (23 Jan 2027).
- Timer `nicho-lily-*`: siang (siapkan) 08.15, 11.15, 15.30, 18.40, 21.00 → kirim 09.30, 12.15, 16.30, 20.00, 22.00 (+0–20 mnt; 5/hari sejak 26 Nov, pemilik "jadi 5"); nimbrung tiap 30 mnt (:15 & :45, 07–21, maks 10 kartu/hari sejak 26 Nov); jawab tiap 15 mnt; insight 08.30; **pantau tiap 30 mnt** (26 Nov): angka post +1/+2/+3/+6/+12/+24 jam lewat API, tanda NAIK/SEPI di +2 jam ke WA
  (NAIK >= max(200, 3x median Lily +2 jam); SEPI < sepertiga median, butuh >= 5 pembanding; tidak ada arsip karena angka).
- WA: "tolak lily" = satu kiriman, "jeda lily" / "lanjut lily" = semua, "lewati lily N" / "kirim lily N" = jawaban komentar.
- Post: draf yang lolos tapi kalah disimpan sebagai cadangan 12 jam dan ikut bersaing di slot berikutnya (`cadangan.json`, 26 Nov). Ambang kirim peluang 6 (26 Nov, uji balik Vertex), skor = median 3 penilaian, tema digilir, panjang bergantian, penutup tanya maks 1 dari 3 post; cerita karangan boleh selama sesuai persona
  (pemilik 25 Nov), suami/ibu/mertua hanya hangat atau netral. Politik tidak pernah.
- Jawab komentar: otomatis (pemilik 25 Nov), terkirim 15 menit sesudah kartu, maks 5/hari; tanya AI, politik, kesehatan, tawaran barang → pemilik.
- Nimbrung tidak pernah di utas yang sama dengan nicho (26 Nov): Lily melewati utas yang dibalas/diusulkan nicho 7 hari, nicho melewati kartu Lily 2 hari.
- Nimbrung: hanya kartu WA, **pemilik yang menempel dari HP** (otomatis di VPS ditolak, tetap). Utas 10–60 mnt, ≥10 suka, ≥0,5/mnt, sudah dibalas, <40 balasan, semua topik
  kecuali politik/kekerasan/minta saran medis/iklan; sambungan penulis ikut dibaca. Kalibrasi tiap 7 hari.

## Angka s/d 26 Nov 05.30
Pengikut **0**. Post: 12, 10, 12, 11, 5 views. Balasan tempel pemilik: semen 25 Nov 08.51 → **4.640 views, 52 suka**; 25 Nov 21.13 → 64 views.
Artinya akun baru hidup dari nimbrung, dan views belum berubah jadi pengikut.

## Kaizen (26 Nov, pemilik "pasang")
- **25 Des: sesi kaizen 22.20 kini hanya membaca rasa orang di Threads (peta rasa) dan tidak lagi mengubah kode**; Lily menerima pintu
  masuk miliknya sendiri lewat `peta_rasa.salin`. Dua baris di bawah = riwayat.
- Sesi kaizen malam (22.20) membaca salinan lily.db, melaporkan DAMPAK LILY di WA, dan boleh memperbaiki `penulis.md` & `jalan_post.py`
  (bagian berkunci ditolak kode). Balas "balik kaizen" untuk mengembalikan perubahannya.

## Gerbang & penulis post (26 Nov sore)
- 26 Nov slot 12.15 kosong: 12 draf, 0 lolos. Sejak 24 Nov 10/124 draf post lolos; 82 gugur "terasa AI" (juri produksi = Vertex Gemini, median 7).
- Uji buta (juri claude2, tidak mengirim apa pun): post manusia berhasil terasa AI 2/30 vs draf Lily 23/30 -> juri benar, penulis diperbaiki
  (`persona/lily/penulis.md` bagian "Ketahuan AI" + contoh gaya Sekar; post Sekar ikut penjaga salin).
- Uji balik tema rumah tangga (n 35 menang suka>=300 / 14 kalah, sampel sama). Juri produksi Lily = **Vertex** (izin pemilik 26 Nov, env lewat
  systemd): peluang AUC 0,77, arousal 0,82, terasa AI <=5 meloloskan 35/35 pemenang. Gerbang juri (peluang>=6 & arousal>=6) 14/35 vs 2/14; ambang
  kirim 7 di atasnya 11/35 vs 2/14 -> **ambang kirim diturunkan ke 6**. Gerbang jumlah (`NICHO_AMBANG_JUMLAH`) TIDAK dipakai: >=11 = 16/35 vs 3/14,
  n kalah terlalu kecil untuk menukar 1 pecundang dengan 2 pemenang. (Juri claude2 memberi skala lain: jangan dipakai untuk ambang Lily.)
- Lima breakout Sekar dibaca dari profil publik `@alurfilm` lewat Chrome nicho (hanya membaca, 26 Nov, pemilik "cari sendiri"): amplop 20rb 507 rb suka,
  testpack 116 rb, ceker 79 rb, suami kerja lagi 29 rb, patungan hari guru 6 rb; 51 post lain <= 332. Disimpan `persona/lily/sekar.json`, jadi contoh
  gaya di penulis dan ikut penjaga salin.
- Buku pemenang Lily kini hanya kiriman >= 200 views (sebelumnya post 12 & 10 views disodorkan sebagai "bukti").

## Rencana Instagram (pemilik 26 Nov)
- Akun IG `goresanlily` ada, **masih pribadi** (belum profesional). Belum ada jalur IG sama sekali di mesin.
- Format: Reels + carousel. Gambar **campuran** (gambar tangan pemilik + gambar AI arahan pemilik, gaya pemilik bila perlu).
- Suara: pemilik mempertimbangkan **clone suaranya sendiri** (Google Chirp 3 Instant Custom Voice id-ID = harus di-allowlist lewat sales;
  ElevenLabs Instant Voice Clone = langsung, paket Starter).
- Posting **otomatis** lewat API Instagram (izin `instagram_business_content_publish`, tanpa lagu berlisensi). Butuh lagu tren = mesin merender
  versi polosan, kirim ke pemilik, pemilik yang posting.
- Dipakai ulang dari `~/animasi-horor` (gambar agy, VO, jajar kata whisper, Remotion), tanpa mengubah proyek horor itu.
- Acuan kiriman pemilik (26 Nov, dibedah dari unduhan, tidak disimpan/diunggah ulang): `taleofus.stories` "Paham, Pak?" (suami nongkrong =
  *decision fatigue* istri; 81 dtk, 4,9 rb suka) dan `diputra_1` (nasihat terasa dimarahi = *hipervigilans*; 84 dtk, 781 rb suka). Pola sama:
  animasi vektor datar 9:16, VO tenang, teks karaoke ±5 kata/layar, pembuka "kita sering mengira…/saking…", satu istilah psikologi,
  penjelasan, pembingkaian ulang, tutup pertanyaan "tulis di komentar". Format edukasi = bentrok dengan "bukan akun tips" (menunggu pemilik).

- **26 Nov sore:** Reels contoh 001 "stok bawang" v1 dirender (96 dtk, gaya vektor sementara, TTS sementara) dan uji gerak tokoh berlapis
  (ganti pose + napas) berhasil. Video di Drive aninditiay "Lily goresanlily - Reels". Alur: `persona/lily/ig/README.md`. Gaya pemilik:
  `persona/lily/ig/gaya.md`. Belum ada yang diposting.
- **26 Nov malam:** v1 dinilai pemilik "boring". **v2** (naskah v4, 66 dtk): gaya chibi pemilik, tokoh berlapis bergerak, musik Lyria + bunyi,
  sobekan kertas, kotak kuning per kata. Ukuran: bingkai nyaris diam 0 % (v1 49 %), hening 0 (v1 20), ganti visual tiap 1,8 dtk. Menunggu
  penilaian pemilik.

## 25 Des — apakah Lily salah ceruk? (pertanyaan pemilik)
Data: 1.600 post contoh dari 16.782 post radar non-politik sejak 25 Nov, dilabeli Argon, dihitung skrip. "Viral" = >= 1.000 suka.
- **Pasarnya besar.** Di beranda (n 588): anak/ibu 11,6% + suami-istri 9,7% = **21% post viral**, kerja (ceruk nicho) 13,7%. Di semua sumber 16% vs 19%
  (sumber ini condong ke kata kunci kerja milik nicho). 84-93% akun viralnya tidak centang.
- **Ceruk tetangga: keluarga asal** (ortu, kakak-adik, saudara): peluang tembus 14% (semua) / 18% (beranda) vs anak/ibu 6,5% / 10% dan suami-istri 10% / 10%.
  n kecil (44 / 33 post contoh), jadi petunjuk, bukan bukti. Uang rumah tangga 5% / 14%.
- **Lily sendiri** (82 post, median 29,5 views): tema hampir tidak membedakan. Keluarga besar median 51,5 (n 10) vs 28 lainnya; uang 27,5 (n 22); suami 29 (n 29).
- Komentar: 48 dari 4.039 views (1,2/100) vs nicho 0,37/100, tapi hanya 18 dari 84 post berkomentar dan angka itu bisa memuat balasan Lily sendiri.
- Nimbrung Lily rata-rata 515 views vs post 47; pengikut 3. **Kesimpulan: hambatannya jangkauan akun, bukan ceruk.** Persona tetap.
- **Dipasang 25 Des (pemilik: "ya sesuikan dengan rekomendasi"):** 1 dari 3 draf bertema keluarga besar x uang rumah tangga (`penulis.md`); brief slot yang memuat
  angka lama "Keluarga 17,5" dibetulkan. Gerbang juri tidak diubah. Uji kering 2x (tanpa kirim): penulis patuh, tetapi 3 dari 3 draf keluarga gugur
  (cocok_konteks 4-5, tebak_ai 4-7, haru/terlalu rapi). Bila sesudah ±1 minggu tak satu pun lolos, tema ini belum teruji di Threads: betulkan cara tulisnya.
  Masa uji `post_lily` 12 post menilai PAKET 25 Des (pola ditolak + peta rasa + keluarga besar), bukan tema ini sendiri.

## Menunggu pemilik
1. App Review `threads_keyword_search` (baca/balas post publik lewat API): izin & token ADA, panggilan uji sudah; "Minta akses lanjutan" sedang diajukan, lalu verifikasi
   bisnis (NIB ada; portofolio "Sinten Asmane"), ikon, halaman privasi & hapus data, aplikasi demo, rekaman layar. Izin ini ditolak untuk Sekar 17 Nov (rekaman kurang lengkap).
2. Foto profil: 7 kandidat A–G di halaman privat akun Claude baru https://claude.ai/artifact/AZi1C2rBPeiBjBTXzSBM8D (26 Nov; selfie-v1 1–3 +
   candid-v6; D–G ditolak pemilik: "wajahnya beda"). Foto jadi (profil A–C + 8 story IG) disimpan di **Google Drive aninditiay, folder
   "Lily goresanlily - Foto"** (pemilik 26 Nov "pake drive aninditiay aja untuk goresanlily"), bukan hanya di VPS. Aturan foto:
   wajah menghadap kamera (menoleh = wajah berubah), cek titik putih di sudut bibir (asal: foto acuan n1). Halaman lama (selfie "P", https://claude.ai/artifact/W2i4oevhCG2NKHuSc7f2xE) milik akun Claude lama: hapus dari akun itu. Aturan foto: `~/.config/persona-istri/CARA-PAKAI-FOTO.md`
   (acuan wajah SELALU foto asli, pose kepala ikut selfie asli, tanpa foto anak, label AI). Display name & bio belum dipastikan terpasang.
3. ~~Cerita sungguhan (opsional) → `cerita.json`~~ **Pemilik 26 Nov sore: "kalau cerita ngarang aja lah"**: bank cerita tidak diisi; Threads & IG
   memakai cerita karangan sesuai persona.
   **28 Nov (pemilik WA "simpan cerita anak ku 1 cewe mau sd tahun depan umur 6 tahun")**: bank cerita kini berisi 2 cerita asli (anak perempuan 6 tahun masuk SD tahun depan; lahiran sesar, operasi pertama yang menakutkan); kanon
   dilonggarkan untuk umur 6 & masuk SD saja (nama anak, nama/lokasi sekolah, ciri yang bisa mengenali, foto anak tetap dilarang).
