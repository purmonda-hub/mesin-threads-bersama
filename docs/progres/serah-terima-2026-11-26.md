# Serah terima sesi Claude 19–26 Nov 2026 (baca ini dulu di sesi baru)

Akses dari web (claude.ai/code): Remote Control di VPS. "VPS nicho" = akun 2 (`~/.claude-akun2`, juga dipakai mesin penulis/juri); "VPS nicho akun1" = akun 1 (`~/.claude`,
berjalan di tmux `nicho-akun1`, folder ini, mode same-dir), dibuat 26 Nov atas permintaan pemilik. Tidak perlu SSH.

Urutan baca: berkas ini → `CLAUDE.md` (baris terakhir = aturan "pasang otomatis" pemilik 25 Nov) → `docs/progres/goresanlily.md` → `docs/ringkasan/09-handover-24nov.md`.

## PALING PENTING (26 Nov 12.xx, pemilik): "nimbrung dan post baru-baru ini aneh dan cringe ... kaya lupa ingatan kita pernah bikin post yang bagus"
Pemilik juga: perbaikan lebih baik dikerjakan dari sesi Claude (bukan ditebak mesin), dan ia ganti akun Claude. **Paket di bawah DIPASANG 26 Nov ±12.2x atas perintah pemilik ("perbaikannya pasang dulu").** Ukur 3-5 hari: views & rasa pemilik di tabel `rasa` (nicho.db & lily.db).
Diagnosis (dibaca dari 9 balasan & 5 post 25-26 Nov):
- AMNESIA buatan sesi lama: aturan 25 Nov dari 600 post PASAR (penutup tanya ditolak, pembuka "X sekarang" diistirahatkan, 2 dari 3 draf wajib berpendirian) MELAWAN pemenang
  akun sendiri: "proses rekrutmen sekarang ngeri" 4.200 views & "tes kerja sekarang ngeri" 751 = pembuka itu + ditutup tanya. Pembuka "X sekarang" median 195 vs 97 (n 7/9).
- Nimbrung tidak paham konteks: foto tidak dipahami (utas foto istri di kereta -> "gak bocor kepala penumpang", 8 views; Lily "megangin lampu teras"), lelucon/mitos dibalik dibaca harfiah
  ("tamu terbang ... panggil pak ustad"), sudut akun dipaksakan (utas "beratnya jadi owner" -> "notifikasi m-banking tanggal 25"). Lily dibuka ke SEMUA topik 25 Nov -> masuk stadion/foto kereta.
- Kaizen hanya belajar dari views; rasa pemilik ("cringe/aneh") tidak pernah masuk mesin. Juri memberi 7-8 untuk balasan yang tidak nyambung.
Paket yang diusulkan (poin 2 & 4 melonggarkan/fitur baru = butuh "pasang"):
1. Buku pemenang sendiri dikunci di urutan pertama (5 post + 5 balasan terbaik Nicho & Lily: rekrutmen 4.200, tes kerja 751, BSU 14.300, semen 4.640); aturan baru tidak boleh
   melawannya kecuali diuji ke data akun sendiri.
2. Cabut gerbang penutup tanya (`tulis.tanya_jenuh`, Lily `jalan_post`), "berpendirian" jadi pilihan; pembuka "X sekarang" boleh asal tidak berturut.
3. Nimbrung = jawab isi utas (contoh BSU & semen); ragu soal foto/lelucon/permintaan TS = diam; Lily kembali ke topik yang wajar untuk ibu rumah tangga.
4. Rasa pemilik masuk mesin: balas kartu WA "cringe"/"aneh"/"oke" -> tersimpan, jadi contoh ditolak penulis, dan juri diuji apakah bisa menebaknya.
Kalau pemilik maksudnya sesi kaizen malam dimatikan: `sudo systemctl disable --now nicho-kaizen.timer` (perintah pemilik, jangan diputuskan sendiri).

> **25 Des: pelapor bug `alat/bug.py`** (timer `nicho-bug`). Pemilik menulis "cek bug #N" = jalankan `NICHO_DB=~/proyek-affiliasi-kreana/data/nicho.db python3 -m alat.bug lihat N`, betulkan, tes, pasang.

> **25 Des: sesi kaizen 22.20 kini hanya membaca rasa orang di Threads (peta rasa) dan tidak lagi mengubah kode**. Keterangan kaizen di bawah = riwayat;
> yang berlaku: `CLAUDE.md` dan `docs/progres/nicho-thori.md` bagian 25 Des.

## 26 Nov sore: pengaman kaizen & Lily (pemilik "setuju pengaman dan gembok", "perbaikan langsung", "penulisnya juga perbaiki")
- Gembok pemenang (`tests/test_gembok_pemenang.py`, dikunci dari kaizen), laporan DAMPAK tiap sesi kaizen, WA "balik kaizen", laporan awam. Lihat CHANGELOG.
- Sesi kaizen malam juga menangani Lily (pemilik "pasang" 26 Nov); kunci & berkas yang boleh: `alat/sesi_kaizen.py` (BOLEH, NAMA_TETAP, BAGIAN_TETAP).
- Lily: penulis diperbaiki; gerbang jumlah siap tetapi belum dinyalakan (menunggu uji Vertex, lihat `goresanlily.md`).

## Keadaan
- Kode: main = mesin-nicho = mesin-lily `3b9e6ef` (26 Nov 05.34), 564+ tes lolos (±62 dtk; tes tidak pernah memanggil model asli, `NICHO_UJI`).
- **Nicho**: slot 13:00 & 20:30; nimbrung tiap jam; "ragu = stop" (saat pemilik diam hanya terkirim bila peluang ≥ ambang & bukan politik). Pengikut 8.
  Post terakhir: 24 Nov 13.31 115 views, 20.55 40; 25 Nov 13.00 kosong (ragu); 25 Nov 20.57 "Nabung buat nikah" 65. Minggu ini 0/3 breakout.
  Nimbrung: 24 Nov 17.25 14.300 views (utas BSU); 25 Nov siang 4–96 (regresi aturanku, dibetulkan 17.29); sesudahnya 178, 285, 171.
- **Lily**: lihat `goresanlily.md`. **Lab**: berhenti, tetap berhenti.
- **Sesi kaizen** (22.20): 24 Nov gagal (`git add` folder di-ignore; dibetulkan), 25 Nov berhasil tapi DIBATALKAN karena tes Lily mencetak baris terakhir (dibetulkan
  26 Nov, perubahannya dipasang ulang). Malam ini (26 Nov) jalan pertama tanpa dua bug itu: periksa kabar WA/`journalctl -u nicho-kaizen`.

## Pelajaran yang sudah diuji (jangan ditebak ulang)
- 600 post pasar dinilai buta (300 menang vs 300 kalah): dorongan bereaksi 63 vs 22%, kena banyak orang 66 vs 32%, **memecah pendapat 43 vs 16%** (tanpa politik 31 vs 13%);
  yang kalah: info 36 vs 9%, **minta dijawab 38 vs 25%**. Post nicho: dorongan 8, umum 8, pendirian 2, 16/17 ditutup tanya. Di 17 post sendiri belum terbukti.
- Nimbrung nicho (115 balasan): utas ≥10 suka, 10–60 mnt, ≥0,5 suka/mnt, sudah dibalas, <40 balasan = 24 balasan, 58% tembus 200, 70% seluruh views. Suka <10: median 54.
- Juri goyang: teks sama bergeser 1–4 angka (4 dari 8 berbalik di ambang 7) → median 3 penilaian. Post 4.200 views hanya dapat median 6.
- Filter iklan `tulis.iklan`: presisi 91%, tangkap 76% (281 post berlabel) + model konteks + sambungan penulis.
- Aturan baru wajib diuji ke data kita dulu dan sebut n (pemilik: "kalau bikin aturan berdasarkan riset kaizen dong").

## Wewenang
- Nicho: bug/pengetatan + seluruh tes lolos → langsung `sh ~/mesin-nicho/pasang/vps/perbarui-mesin.sh` (cek `nicho-otomat@{slot,nimbrung,putus}` tidak jalan), lalu KABARI.
  Tambah post/jam, melonggarkan gerbang, politik, kredensial, pengiriman Threads, sesi kaizen, CLAUDE.md = tunggu "pasang". Claude ditolak menulis CLAUDE.md untuk menambah
  wewenangnya sendiri; jangan diakali. Lily: perbaikan langsung (pemilik), tetap kabari.
- Tetap ditolak: login/nimbrung otomatis Lily di VPS, aplikasi auto-komentar HP, menyamarkan otomasi, CAPTCHA, testimoni palsu, foto anak, isi token/kunci.
- Codex hanya untuk gambar yang diperintahkan pemilik. Vertex untuk Lily hanya lewat systemd `EnvironmentFile`.

## Gantungan
- Komentar nicho 25 Nov 15.34 di promo iPhone (karinsmutttt) sebaiknya dihapus pemilik dari HP.
- Tiga worktree sementara (`wt`,`wt2`,`wt3`,`wt4` di scratchpad sesi lama) sudah tergabung; boleh dibersihkan (`git worktree prune`).
- Skrip gambar lama `imagen.py`/`daftar.py`/`gemini_edit.py` di scratchpad lama: belum ada keputusan hapus.
- Alarm "juri gagal JSON" di WA masih berisi potongan kode: rapikan teksnya. Pesan WA "tolak lily" berbunyi "hari ini dibatalkan" padahal satu kiriman.
- Yang TIDAK ada di repo (hanya di VPS): token, `lily.db`, foto acuan `~/.config/persona-istri`, `referensi.json`. Tidak dicadangkan ke mana pun.
  Foto JADI Lily (profil & story) ada di Google Drive aninditiay, folder "Lily goresanlily - Foto" (26 Nov). Foto acuan asli tetap hanya di VPS.
