# Format setoran hasil belajar (`kontribusi/<akun>/`)

Satu folder per akun Threads. Nama folder = username tanpa `@`, huruf kecil (contoh `kontribusi/budi.kerja/`).
Contoh lengkap ada di `kontribusi/contoh/`. Sebelum commit, jalankan:

```
python kontribusi/cek_format.py kontribusi/<akun>
```

| Berkas | Wajib | Isi |
|---|---|---|
| `profil.json` | ya | siapa akunnya, niche, sejak kapan, otak AI yang dipakai |
| `posts.jsonl` | ya | satu baris JSON per post/nimbrung/balasan, **termasuk yang gagal & diarsip** |
| `pelajaran.md` | tidak | dugaan & pelajaran beserta buktinya |

Hanya teks & angka. **Tidak boleh**: foto/video, token/cookie/kunci, nomor HP, email, data orang lain selain akun & angka post yang dibalas.

## `profil.json`

```json
{"akun": "budi.kerja", "niche": "cari kerja & gaji", "mulai": "2026-12-01", "otak": ["gemini-2.5-pro"],
 "mode": "usul", "pengikut": 120, "catatan": "mesin jalan di laptop, Task Scheduler"}
```
`mode`: `usul` (pemakai menyetujui tiap kiriman) atau `otomatis`. Isi `pengikut` dengan angka terbaru saat setor.

## `posts.jsonl`

Satu baris = satu kiriman. Kalau kiriman yang sama disetor ulang dengan angka baru, timpa barisnya (jangan dobel `id`).

```json
{"id": "DfAbc123xyz", "url": "https://www.threads.com/@budi.kerja/post/DfAbc123xyz", "jenis": "post",
 "terbit": "2026-12-01T13:02:00+07:00", "teks": "isi post persis seperti terkirim", "tag": "Loker",
 "penulis": "mesin", "model": "gemini-2.5-pro", "janji_emosi": "marah_bareng", "status": "tayang",
 "angka": [{"umur_menit": 60, "views": 120, "suka": 3, "balasan": 1, "repost": 0, "share": 0},
           {"umur_menit": 1440, "views": 410, "suka": 9, "balasan": 4, "repost": 1, "share": 2, "kunjungan_profil": 6, "pengikut_baru": 1}],
 "catatan": ""}
```

| Kolom | Wajib | Isi |
|---|---|---|
| `id` | ya | kode post Threads (bagian akhir URL), unik |
| `jenis` | ya | `post` · `nimbrung` (komentar di post orang) · `balasan` (menjawab komentar di post sendiri) |
| `terbit` | ya | waktu terbit ISO 8601 dengan zona, mis. `+07:00` |
| `teks` | ya | teks persis yang terkirim |
| `penulis` | ya | `mesin` · `manusia` · `campur` (mesin menulis, manusia mengubah) |
| `angka` | ya | daftar ukuran per umur post (boleh kosong `[]` bila belum diukur). Kolom angka yang tidak terbaca: `null` |
| `url`, `tag`, `model`, `janji_emosi`, `status`, `catatan` | tidak | `tag` = topik Threads; `status` = `tayang`/`arsip`/`hapus` |
| `induk` | untuk nimbrung/balasan | `{"url": "...", "akun": "...", "umur_menit": 25, "suka": 40, "balasan": 12}`: post yang dibalas, angka saat dibalas |

Usahakan ukur di umur **60 menit** dan **1440 menit (24 jam)**, supaya data antar-akun bisa dibandingkan.

## `pelajaran.md`

```markdown
## Post bernada marah bareng soal gaji lebih ramai daripada cerita haru
- Bukti: 14 post marah_bareng median 380 views vs 11 post haru median 90 (1–14 Des)
- Status: dugaan (belum diuji balik) | terbukti (lolos uji balik) | gugur
- Tanggal: 2026-12-14
```
