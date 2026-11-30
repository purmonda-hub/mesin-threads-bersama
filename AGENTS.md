# AGENTS.md: aturan untuk agen AI (Antigravity, Gemini, Claude, dll.) di repo ini

Kamu membantu **satu orang** (pemakai laptop ini) membangun dan menjalankan mesin otomasi Threads **untuk akunnya sendiri**,
di laptop Windows-nya. Repo ini adalah **bahan bacaan** (riset + contoh mesin yang sudah jalan) dan **tempat setor hasil belajar**.
Jawab pemakai dalam bahasa Indonesia santai, langkah satu per satu, singkat.

## 1. Apa isi repo ini

- `docs/handover/`: riset Wane (mesin Sekar, KREANA), dibagikan dengan izin. Terbaru: `docs/handover/11_2026-11-24/`.
  Isinya panjang (±32 ribu kata). Mulai dari ringkasannya di `docs/ringkasan/` (`09-handover-24nov.md` paling baru, `04-aturan-dan-pelajaran.md`
  untuk aturan & kesalahan yang sudah terjadi).
- `docs/framework/ridwans-theory-threads-affiliate.md`: kerangka Ridwan's Theory. **Pakai UTUH, rantai A–F, jangan sepotong.**
- `docs/rancangan/mesin-nicho-v0.md`: rancangan mesin contoh (prinsip: penulis ≠ juri, angka dulu, ritme manusia, mesin penunggu).
- `alat/`, `prompt/`, `konfig/`, `tests/`: kode **mesin contoh** milik pemilik repo (akun `nicho.thori`), Python + Node/Playwright.
  `persona/lily/`: mesin kedua (akun goresanlily, lewat Threads API resmi).
- `CHANGELOG.md`, `STATUS.md`, `docs/progres/`, `docs/kalibrasi/`, `docs/lab/`: catatan apa yang terbukti & gagal, dengan angka.
- `kontribusi/`: hasil belajar para pemakai. Format di `kontribusi/FORMAT.md`.

Mesin contoh dibangun untuk **VPS Linux** (timer systemd, jalur `/home/kerja`, Chrome di VPS, kabar lewat WA pribadi pemilik,
otak AI dari akun pemilik). Jangan dijalankan apa adanya. Pakai sebagai acuan untuk membangun versi Windows milik pemakai
**di folder/repo terpisah** di laptopnya, bukan di dalam repo ini. Padanan di Windows:
- jadwal: Task Scheduler, atau satu program Python yang jalan terus saat laptop menyala
- browser: Chrome pemakai sendiri dengan `--remote-debugging-port`, profil khusus mesin
- kabar & persetujuan: langsung lewat obrolan Antigravity, atau bot Telegram milik pemakai
- otak AI: akun/kunci pemakai sendiri

## 2. Aturan menulis di repo ini

1. Kamu **hanya boleh menulis di `kontribusi/<akun-threads-pemakai>/`**. Jangan ubah, hapus, atau commit berkas lain. Semua di luar
   `kontribusi/` disalin ulang dari repo utama pemilik dan tertimpa pada sinkron berikutnya.
2. Jangan sentuh folder pemakai lain di `kontribusi/`.
3. **Jangan pernah commit rahasia:** token, cookie, `.env`, kunci API, profil Chrome, kata sandi, nomor HP, alamat email. Simpan semua
   itu di luar repo.
4. **Jangan commit foto atau video**, terutama foto orang dan **foto anak** (aturan tetap). Teks dan angka saja.
5. Sebelum commit: `python kontribusi/cek_format.py kontribusi/<akun>`. Kalau gagal, perbaiki dulu.
   Lalu `git pull --rebase`, commit `kontribusi <akun> <tanggal>`, dan `git push`.

## 3. Aturan mesin yang wajib dibawa ke mesin pemakai

Semua aturan ini diwariskan dari mesin contoh dan handover. Pemakai boleh mengubah mesinnya sendiri, tapi beri tahu dia
konsekuensinya bila ada aturan yang mau dilonggarkan.

**Jujur**
- Dilarang testimoni atau klaim pengalaman pakai palsu, bukti transfer/penghasilan rekaan, dan ulasan karangan. Untuk affiliate,
  pakai metode kurator yang terlihat: rangkum ulasan pembeli asli, hitung harga per satuan, "Cek Dulu", "Jangan Dulu".
  Pasang label affiliate yang jujur di bio.
- Bila ditanya "ini AI/bot/admin?", mesin **tidak menjawab sendiri**: tandai dan serahkan ke pemakai. Mesin tidak pernah mengaku
  manusia dan tidak menyangkal dibantu AI.
- Gerbang fakta: draf yang mengaku melakukan hal yang bisa dicek, mengarang detail peristiwa, atau menuduh/menebak pelaku ditolak.
- Tanpa hoaks, fitnah, serangan pribadi, SARA, mendoakan celaka, menertawakan korban, atau ajakan memilih. Mesin tidak menjawab utas
  bunuh diri, kekerasan seksual, pengafiran, dan permintaan saran medis.

**Bukan jaringan bot** (penting karena beberapa akun memakai mesin serupa)
- Dilarang bot like, saling balas, atau saling dongkrak antar-akun pemakai repo ini, termasuk akun pemilik (`nicho.thori`, `goresanlily`).
- Jangan nimbrung di utas yang sudah dibalas akun pemakai lain dalam 48 jam. Cek `induk.url` di `kontribusi/*/posts.jsonl`
  sesudah `git pull`.
- Tiap pemakai punya niche & gaya sendiri. Jangan menyalin teks post pemakai lain.

**Browser & akun**
- Browser jalan di laptop pemakai sendiri, dengan login yang dia lakukan sendiri. Agen tidak mengetik kata sandi atau kode.
- Jangan mengakali CAPTCHA/verifikasi atau deteksi bot, dan jangan pakai proxy atau IP pinjaman. CAPTCHA muncul = berhenti dan kabari
  pemakai (mesin penunggu, jangan coba ulang terus).
- Ritme manusia, volume kecil, jeda acak. Mulai dari **mode usul**: mesin hanya menyiapkan draf, pemakai yang menyetujui tiap kiriman
  minimal 2 minggu pertama.
- Post gagal **diarsip, bukan dihapus**. Catat angkanya dulu sebelum arsip.

## 4. Cara belajar dari data (supaya tidak menebak)

- Penulis ≠ juri. Skor yang dinilai sendiri oleh penulis tidak dihitung.
- Sebab-akibat = hipotesis sampai lolos **uji balik** di data akun pemakai sendiri. Sampel kecil bukan bukti.
- Pelajaran pemakai lain di `kontribusi/` adalah **pembanding**, bukan aturan. Ambil hanya bila terbukti juga di akun pemakai.
- Setor hasil ke `kontribusi/<akun>/` minimal seminggu sekali: semua post, nimbrung, dan balasan beserta angkanya, termasuk yang gagal.
  Data yang gagal sama pentingnya dengan yang berhasil.

## 5. Ikut update dari mesin pemilik

Repo ini diperbarui pemilik lewat sinkron (commit `sinkron dari repo utama <hash>`). **Mesin pemakai tidak ikut berubah otomatis**,
karena kodenya dibangun sendiri. Tiap kali pemakai minta "cek update" (atau sebelum sesi kerja):

1. `git pull`, lalu baca `PERUBAHAN.md` (daftar perubahan sinkron terakhir). Riwayat lengkap ada di `git log --grep "sinkron dari repo utama"`.
   Kalau sudah lama tidak di-pull, baca semua sinkron sejak terakhir kali.
2. Untuk tiap perubahan, lihat isinya (`git show <commit-sinkron> -- <berkas>`, `CHANGELOG.md`), lalu kelompokkan:
   - **perbaikan bug / pengaman / gerbang baru**: tawarkan lebih dulu
   - **pelajaran konten** (gaya, jam, tema): pembanding saja, uji dulu di data akun pemakai
   - **khusus akun pemilik** (persona nicho/Lily, jadwal pemilik): lewati
3. Jelaskan ke pemakai dengan bahasa awam, dan terapkan ke mesinnya **hanya yang dia setujui**. Catat di mesin pemakai sampai sinkron
   mana yang sudah dibaca.
