# Gaya otomasi pemilik repo (acuan untuk mesin `nicho.thori`)

> Disarikan 7 Nov 2026 dari tiga repo pemilik (dibaca, **tidak disalin**):
> `purmonda-hub/nobar-dashboard` (main), `purmonda-hub/operator-kirana` (main),
> `purmonda-hub/proyek-pov` (branch `claude/beautiful-darwin-4wv0v3`, 6 Nov).
> Pakai sebagai pola. Bila repo sumbernya berubah, sumbernya yang benar.

## 1. Bahasa & kode

- **Bahasa Indonesia** untuk kode, nama fungsi/variabel, komentar, commit, dokumentasi, dan UI.
  Laporan ringkas dengan satu perintah siap tempel.
- **Python 3 stdlib dulu** (`urllib`, `sqlite3`, `http.server`, `subprocess`). Pustaka berat hanya di venv
  terpisah. Browser memakai **Node + `playwright-core`** yang menyambung ke Chrome lewat CDP.
- Modul per bidang, dijalankan dengan `python -m alat.<bidang>.<modul> <sub-perintah>`
  (mis. `python -m alat.produksi.otak cek|tanya`).
- Docstring di kepala modul memuat **kutipan arahan pemilik + tanggal**, alasan desain, dan sakelar env.
- Tulis berkas **atomik** (`.tmp`/`.baru` → `os.replace`), *create-only* untuk log. Rahasia tidak pernah dicetak.
- Tes `unittest` bawaan (`test_<modul>_<topik>.py`). Tes **tidak boleh** memanggil API berbayar (pakai tiruan).
- Skrip Windows `.ps1` wajib **ASCII murni** agar aman di PowerShell 5.1.

## 2. Deploy VPS (Contabo)

- **Satu user Linux per layanan**, tanpa shell bila bisa (`kirana-wa`, `nobar-studio`, `pov`).
- Tata letak: kode `/opt/<proyek>`, konfig & rahasia `/etc/<proyek>/*.env` (`root:<user> 0640`/`0600`),
  state `/var/lib/<proyek>` (`0700`).
- **systemd service + timer** (bukan cron), dengan pengerasan seperti `NoNewPrivileges`, `ProtectSystem`,
  `PrivateTmp`, `MemoryMax`, `CPUQuota`/`Nice`, `Restart=on-failure`.
  - Contoh POV: `pov-web.service`, `pov-mesin.service` (agen), `pov-harian.timer` (05.00 WIB =
    `OnCalendar=*-*-* 22:00:00 UTC`, `Persistent=true`).
- Pasang dari PC: skrip PowerShell mengirim paket + rahasia lewat **stdin SSH** (rahasia tidak pernah
  ditaruh di argumen atau berkas sementara).
- Pengaman: `ufw` deny incoming (hanya SSH), `fail2ban`, swap 4 GB, cgroup batas memori/CPU, firewall
  loopback per-UID untuk port lokal yang sensitif.

## 3. Pola web + agen mesin

- **Web operator** (stdlib `http.server`) menyimpan antrean tugas di SQLite.
- **Agen mesin** mengirim **detak** berisi kemampuan (`claude`/`codex`/`agy`/`ffmpeg` tersedia?), info kuota, dan
  kerja kini, lalu menarik tugas sesuai kemampuannya (`POV_TUGAS=harian,evaluasi,...`).
- Gerbang/kurir **hanya koneksi keluar** (long-poll `GET …/keluar?tunggu=25`, lapor `POST …/terkirim`, sewa ±2 menit,
  dedup ID, backoff 5 dtk → 1 mnt). Tidak ada port publik yang dibuka.
- Status `tunggu_kuota` dipakai bila sebuah CLI kena limit. Tugas menunggu reset, bukan gagal.

## 4. Memanggil AI

| Jalur | Cara | Catatan |
|---|---|---|
| Claude Code CLI (utama, langganan) | `claude -p --output-format json --no-session-persistence --strict-mcp-config --setting-sources '' --system-prompt <S> --tools ''` (+ `--tools Read --add-dir <folder>` bila perlu membaca berkas, `--effort`) | timeout 1800 dtk, jawaban di `result`, gagal bila `is_error`/`subtype≠success` |
| Cadangan API | Claude API (`claude-opus-5-5` dst.), **hanya** bila CLI gagal **FATAL** (regex: `usage limit|rate.?limit|resets? (at|in)|not logged in|quota|529|503…`) | pindah jalur dicatat beserta biaya; sakelar `*_OTAK_CADANGAN=0` |
| `agy` (gambar) | `agy -p <teks> --output-format json --print-timeout 1500s` | kuota cepat habis, jadi dicatat `kuota_habis` + jam reset |
| `codex` | `codex exec --json --skip-git-repo-check -s read-only` | persen limit 5 jam/mingguan dibaca dari catatan sesi |
| Gemini/Vertex | REST Vertex (`gemini-4-argon`, lokasi `global`) dengan service account | rencana: **project GCP terpisah** khusus mesin ini |

- Semua jawaban AI = **DATA yang diperiksa kode**, bukan perintah.
- Buku biaya harian dengan batas USD. Bila lewat batas, tugas diserahkan ke manusia, bukan diteruskan.
- CLI di VPS dipasang global dan diperbarui otomatis hanya saat tidak ada proses yang berjalan.

## 5. Browser untuk akun yang login

Pola `nobar-studio` (YouTube Studio):
- User khusus, `Xvfb :98`, Chrome `--user-data-dir=/srv/<x>/profile --remote-debugging-port=<p> --remote-debugging-address=127.0.0.1`.
- **noVNC hanya dinyalakan sementara saat login manual** (sandi sekali pakai, akses lewat SSH tunnel), lalu dimatikan.
- Pembaca berkala via timer menjalankan `playwright-core connectOverCDP`, menulis hasil atomik, dan menyimpan tangkapan layar terakhir.
- **Yang tidak diakali:** sandi tidak pernah disimpan atau diketik skrip, cookie curian tidak disuntikkan, dan cek login
  maupun deteksi bot tidak dipintas. Bila mental ke halaman login, skrip berhenti dengan `BELUM LOGIN` (kode 2).
  Contoh lain: TikTok menyembunyikan hasil dari browser otomatis, jadi diganti layanan resmi (Apify), bukan diakali.

## 6. Perilaku "manusiawi" (operator-kirana)

- Batas laju jendela geser (mis. ≤20 pesan/menit), jeda antarbubble 800 ms, chat beruntun digabung, dan balasan
  ditahan selama lawan bicara masih mengetik.
- Status online/offline mengikuti aktivitas. Pesan penutup ("oke", "wkwk") ditanggapi reaksi tanpa model.
- Persetujuan cepat "ya/tolak" dengan me-reply bubble notifikasi. Tindakan berisiko tetap "hanya di dashboard".

## 7. Aturan kerja repo

- Cabang + PR kecil. Rahasia tidak pernah di-commit (`git diff --cached` dulu).
- **Deploy, tautkan akun, atau ubah sakelar layanan hanya atas perintah pemilik per kejadian.**
- Kayla/Chrome milik user `nobar` di VPS Review (`srv1958879`) **tidak boleh disentuh**. Mengubah Kayla perlu
  persetujuan pemilik + Wane.
