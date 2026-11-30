# Rancangan Mesin `nicho.thori` v0.1

> **Status:** rancangan (7 Nov 2026), belum ada kode. Disusun dari handover Wane (siklus, rumus, gerbang,
> pelajaran K-01…K-43) + gaya otomasi pemilik ([`docs/rujukan/gaya-otomasi.md`](../rujukan/gaya-otomasi.md)).
>
> **Keputusan pemilik (7 Nov):**
> - Bangun sendiri dulu. Akses infra Wane menyusul.
> - Jalan di **VPS Contabo 4 CPU, lokasi Jerman** (Singapura terlalu mahal; Kirana juga di Jerman).
> - **Chrome Threads di VPS**. PC rumah hanya cadangan bila Meta menolak.
> - AI lewat CLI di VPS (`claude`, `codex`, `agy`) + **Vertex API di project GCP terpisah**.
> - Posting **tiap 3–4 jam sejak awal** untuk membuktikan alat bekerja.
> - Radar boleh dicampur **Apify**.
> - Ada **mesin penunggu**: jangan coba ulang terus-menerus saat diblokir.
> - Kabar ke HP lewat **nomor WA Kirana** sebagai saluran ketiga gerbang `kirana-wa`; mesin & pengaturan nicho terpisah, tanpa dashboard NOBAR.

## 1. Prinsip (tidak ditawar)

1. **Penulis ≠ juri.** Juri memakai model lain atau prompt terpisah tanpa konteks penulis (K-39), lalu dikalibrasi
   ke angka nyata. Skor yang dinilai sendiri tidak dihitung (K-02, K-20, U-AF-131). Kalau 0 draf lolos,
   slot dibiarkan kosong.
2. **Angka dulu, tidak menebak.** Tren diukur dengan like/akun 72 jam, ≥3 akun, umur ≤3 hari, hanya dari data
   **sebelum** post (U-AF-260). Angka post dicatat **sebelum** diarsip (U-AF-266).
3. **Tidak mengakali login atau deteksi bot** (handover §0.5 + aturan nobar `BELUM LOGIN`). Tidak ada proxy atau
   pembelokan lewat IP HP. Hambatan ditangani **mesin penunggu** (§6), bukan dicoba ulang terus-menerus.
4. **Ritme manusia, volume kecil** (§7).
5. **Batas konten dari handover:** tanpa link affiliate sampai breakout konsisten; tanpa testimoni atau hasil
   karangan; tanpa politik/kriminal/duka sebagai bahan; jujur bila ditanya "ini AI/admin?" (pertanyaan seperti itu
   diserahkan ke pemilik); tanpa komentar pancingan di post sendiri.

## 2. Chrome di VPS (Jerman): ekspektasi realistis

- Kegagalan Wane (429 saat login, U-AF-043/046/080) dipicu IP datacenter **yang sama juga dipakai radar
  8–12×/hari** (K-16). Contabo baru memberi IP bersih, dan pencarian berat dipindah ke Apify (§5), jadi
  IP login tidak dibebani.
- Kirana lancar di Contabo Jerman, tapi itu WhatsApp. Login web Threads/IG punya pemeriksaan sendiri, jadi
  tetap diperlakukan sebagai **uji**.
- Yang wajar terjadi: Meta meminta konfirmasi "login dari lokasi baru (Jerman)". Kamu konfirmasi sendiri dari HP,
  dan itu sah.
- Bila ditolak terus (429 berulang, checkpoint), **mesin penunggu** menghentikan semuanya. Lalu kita putuskan
  pindah ke PC rumah (pola Mini PC Wane), tanpa akal-akalan jaringan.

## 3. Arsitektur

```
                    VPS Contabo Jerman (4 CPU) — user Linux terpisah per layanan
 ┌─────────────────────────────────────────────────────────────────────────────────┐
 │ nicho-chrome   Xvfb + Chrome profil nicho · CDP 127.0.0.1 · noVNC hanya saat login │
 │ nicho-mesin    siklus & slot · otak (claude -p → Vertex bila FATAL) · juri terpisah │
 │                aksi Threads via playwright-core · MESIN PENUNGGU · SQLite           │
 │ nicho-web      papan skor · antrean · log kejadian (127.0.0.1, akses SSH tunnel)    │
 └───────────────┬───────────────────────────────┬─────────────────────────────────┘
                 │ Apify (cari kata kunci,         │ kabar + kartu persetujuan
                 │ dari IP Apify, bukan IP kita)   ▼ (HTTPS keluar + token)
                 ▼                          gerbang kirana-wa (saluran 'nicho') ──▶ WA Kirana di HP-mu
           data radar niche                                                   balas "ya/tolak"
```

## 4. Kabar ke HP: jalur sendiri di VPS mesin

**Keputusan pemilik (7 Nov):** jalur kabar dibangun **sendiri di VPS mesin**, dengan pengaturan terpisah, **tanpa lewat
dashboard NOBAR**. Otak memakai CLI yang terpasang di VPS itu. Tidak ada perubahan di `nobar-dashboard`.

- Layanan `nicho-kabar` (user Linux sendiri, konfig `/etc/nicho/kabar.*` 0600) hanya membuka koneksi **keluar**
  (pola kirana) dan hanya melayani nomor/akun pemilik (daftar izin dua arah).
- Fitur yang ditiru dari Kirana: kartu persetujuan dengan balasan pendek "ya/tolak/semua" atau me-reply bubble
  kartu, batas laju, chat beruntun digabung, antrean tunda bila mesin sibuk.
- **Keputusan pemilik (7 Nov): pakai nomor WA Kirana**, sebagai **saluran ketiga** di gerbang `kirana-wa` yang sudah
  berjalan. Tidak ada gerbang kedua, sehingga balasan tidak bentrok. Kode Kirana dan dashboard NOBAR tidak diubah.
  Dicek di `operator-kirana` @ `01d3c11` (6 Nov):
  - `konfig.json` menerima daftar `saluran` (maks 4; kini `produksi` + `uji`). Tiap saluran punya `nama`, `dasbor`
    (wajib https; http hanya 127.0.0.1), `berkas_token` (unik), dan `tanda` (≤20 huruf).
  - Bubble dari saluran ini diberi awalan `🧵 NICHO · …`. Me-reply ("Balas") bubble nicho otomatis kembali ke saluran
    nicho. `/nicho` memindah chat biasa ke nicho, `/produksi` mengembalikan. Saran: tetap di produksi dan cukup
    me-reply kartu nicho.
  - Gerbang **menarik** pesan keluar dari mesin (`GET …/keluar?tunggu=25`). Kalau gerbang mati, kabar nicho otomatis
    menunggu di antrean mesin.
  - Otak Kirana tidak dipakai untuk nicho: `/cek` nicho tidak mengumumkan fitur `otak`.
- **Yang dibangun di mesin nicho:** `nicho-web` menjawab kontrak gerbang: `POST /api/kirana-wa/masuk`,
  `GET /api/kirana-wa/keluar?tunggu=`, `POST /api/kirana-wa/terkirim`, `GET /api/kirana-wa/cek`,
  `POST /api/kirana-wa/status`. Bentuk JSON-nya disalin dari `internal/dasbor/dasbor.go` saat implementasi.
- **Sambungan antar-VPS:** `nicho-web` dibuka lewat **Caddy HTTPS** (subdomain), port 443 hanya diizinkan dari IP VPS
  Kirana (`ufw`), ditambah token saluran.
- **Yang disentuh di VPS Kirana** (hanya atas perintah pemilik saat itu): tambah entri `saluran` "nicho" + berkas
  token `0600`, lalu mulai ulang `kirana-wa` (Kirana putus beberapa detik).
- **Risiko:** kalau nomor Kirana bermasalah, kabar nicho ikut berhenti (mesin tetap aman karena tanpa persetujuan
  tidak ada nimbrung). Batas laju gerbang (20 pesan/menit) dipakai bersama, sedangkan nicho memakainya sangat sedikit.
- **Isi kabar:** draf nimbrung (kartu), balasan sensitif (kartu), alarm penunggu (sekali per perubahan status),
  laporan malam. Kabar rutin dirangkum.
- **Dibangun 8 Nov (berubah dari rancangan):** nama saluran `threads` (satu saluran untuk `nicho.thori` +
  `sintenasmanee_`, tiap kabar diawali nama akun); sambungan antar-VPS lewat **terowongan SSH** ke 127.0.0.1:8791
  (konfig Kirana mengizinkan http hanya ke 127.0.0.1), jadi tidak perlu subdomain/Caddy/ufw. Karena otomasi sudah
  penuh (perintah pemilik 8 Nov), isi kabar = laporan tiap kiriman/arsip + alarm + laporan malam; perintah `jeda`/
  `lanjut` menggantikan kartu persetujuan. Nomor pemilik dipelajari dari pesan masuk pertama.

## 5. Radar: diselaraskan dengan slot + Apify

| Jalur | Kapan | Isi | Beban di IP login |
|---|---|---|---|
| **Apify** (cari kata kunci, tanpa login) | 1×/hari (pagi) + tambahan bila anggaran cukup | Kata kunci niche (resign, gaji, HRD, lembur, remote work, freelance, cicilan, …) Top + Recent → snapshot angka → tren like/akun 72 jam | nol |
| **Chrome login, ringan** | ±45 mnt sebelum tiap slot | Gulir beranda + ≤3 pencarian kata kunci berirama manusia → kartu tren segar + benchmark jam sama + kandidat nimbrung (post ≤60 mnt) | kecil, setara pengguna biasa |
| Malam | 1× | Angka +24 jam post sendiri, papan skor | kecil |

**Aktor Apify belum dipilih** (harga per listing 7 Nov, bisa berubah):
- `headply/threads-scraper` (±$1,2/1.000 post)
- `aydar_cosmos/threads-scraper` ($2/1.000)
- `axlymxp/threads-scraper` ($3/1.000)
- `claude_code_reviewer/threads-scraper` ($0,005/hasil)

Pencarian anonim Threads hanya memberi ±20–25 hasil per kata kunci, jadi Top dan Recent diambil terpisah.
Pilih setelah uji 1 hari (kelengkapan angka, umur post).

**Anggaran:** kredit gratis Apify $5/bulan ≈ 1.700–4.100 hasil (±55–135/hari), cukup untuk sapuan harian
5–6 kata kunci. **Pakai akun/token Apify sendiri.** Token tim NOBAR (`/srv/nobar/rahasia/apify_token`) sudah
dibatasi $4,5 untuk benchmark film, jadi jangan dipakai bersama. Ada pagar `BATAS_USD`, dan bila habis, mesin
berhenti tanpa tagihan (pola `nd_demand_sosmed`).

## 6. Mesin penunggu (tidak mencoba ulang terus-menerus)

| Sinyal | Status | Perilaku |
|---|---|---|
| 429, "coba lagi nanti", halaman gagal dimuat 2× berturut | **TAHAN** | Semua aksi Meta berhenti (post, baca, balas). Tunggu **1 jam**, lalu **satu** cek ringan (buka beranda saja). Masih bermasalah → tunggu 6 jam → 24 jam. **3× berturut-turut → MATI** |
| Halaman login, checkpoint, CAPTCHA, "aktivitas mencurigakan", verifikasi | **TUNGGU PEMILIK** | Tidak ada cek otomatis sama sekali. Kabar ke WA dengan screenshot. Lanjut hanya setelah kamu menyelesaikannya (noVNC) dan membalas "lanjut" |
| MATI | **MATI** | Butuh "lanjut" darimu. Saat itu juga diputuskan apakah pindah ke PC rumah |
| Aksi gagal biasa (elemen tidak ketemu, timeout) | — | Coba ulang **maks 1×** setelah 5–10 mnt, lalu slot dilewati dan dicatat |

- Kabar dikirim **hanya saat status berubah**, bukan per percobaan.
- Selama TAHAN atau TUNGGU PEMILIK, Apify dan pekerjaan otak (tulis, juri, laporan) tetap jalan karena tidak
  menyentuh IP login.
- Status dan riwayatnya disimpan di tabel `kejadian`, sehingga tetap bertahan saat mesin dimulai ulang.

## 7. Jadwal & batas (fase uji alat)

- **Slot posting tiap ±3,5 jam** di 05.00–23.00 WIB: **06.00 · 09.30 · 15.00 · 18.30 · 21.45** (sejak 11 Nov; semula 06.00 · 09.30 · 13.00 · 16.30 · 20.00), digeser acak ±10 mnt.
  Maksimal 5 post/hari. Slot kosong bila 0 draf lolos gerbang.
- **Hari pertama:** login, lalu ±1 jam uji baca (notifikasi, insight, beranda harus terbaca). Post pertama kamu
  pantau langsung. Setelah itu jadwal berjalan.
- Evaluasi +2 jam: catat angka, lalu arsip bila 0 balasan orang lain **dan** views < median jam sama.
  +24 jam: BERHASIL = views ≥ median 7 hari dan ≥5 balasan orang lain.
- Nimbrung **≤5/hari**, hanya lewat kartu persetujuan WA, di post berumur ≤60 menit dan <100 balasan.
- Balasan komentar **≤30/post**, default diam. Curhat berat, sensitif, atau "ini AI?" diserahkan ke WA.
- Ketikan bertempo manusia: buka, gulir, tunggu, lalu ketik. Fokus elemen dicek dulu (K-32), multi-baris dengan
  Shift+Enter (K-33).
- Satu akun. Tidak ada like otomatis, tidak saling dongkrak.
- Jadwal ini untuk **membuktikan alat bekerja**. Setelah ±1 minggu, ritmenya disesuaikan dengan data (jam pasar
  niche pekerja belum pernah diukur).

## 7b. Penulis v2, panel juri, pantau rapat (masukan pemilik 7 Nov malam)

- **Tulis dari pasar yang sedang naik:** konteks penulis = post radar ≤3 jam (bukan milik sendiri), diurut laju
  `(suka + 3×balasan + 2×(repost+share)) / max(umur menit, 10)`, plus "gaya terbukti" (post/komentar sendiri dengan
  views tertinggi). Tanpa data pasar segar, penulis dilarang mengklaim tren.
- **3 penulis paralel:** `claude` (Opus, akun 1) · `codex` (GPT-6.1) · `vertex` (Argon), ±3 draf masing-masing.
- **Panel 2 juri** `claude2` (akun 2, cadangan akun 1) + `codex` (cadangan vertex), urutan acak sama. Juri sekeluarga
  model penulis tidak menilai draf itu.
- **Juri v2 (arahan pemilik 7 Nov malam: "juri buta nya tu ga buta2 amat tapi lihat konteks ini post mau ngambil post
  mana"):** juri tetap tidak tahu PENULIS-nya (model, profil, persona, alasan), tetapi melihat konteks pasar: post yang
  ditunggangi (mirroring) atau post TS + komentar terbukti, contoh terbukti, dan Ridwan's Theory UTUH sebagai **lensa
  pemahaman, bukan daftar centang**. Keluaran: `peluang`, `cocok_konteks`, `rt_lengkap`, `pemicu_balasan`, `tebak_ai`,
  `aman_diakui`, `saran`.
- **Gerbang relatif (di kode):** draf dicampur post nyata yang angkanya disembunyikan (post awal: radar 3–72 jam;
  nimbrung: komentar lain di post TS yang sama). `peluang` draf harus >= skor post nyata di persentil 2/3 menurut juri
  yang sama (lantai mutlak 6), `cocok_konteks` >= 7 bila menunggangi/membalas, **post awal wajib `rt_lengkap`**,
  `tebak_ai` <= 5, aman diakui. Juri yang urutan skornya terbalik dari angka nyata (Spearman rho < 0) tidak dipakai.
- **Post awal vs nimbrung:** post awal menunggangi SATU post dari daftar pasar (draf dengan tunggangan di luar daftar
  langsung gagal) dan rantainya harus lengkap. Nimbrung (`python -m alat.tulis --nimbrung auto|URL`) membaca halaman TS
  dulu; 3 komentar teratas jadi contoh terbukti, rantai TS + balasan yang dinilai.
- **0 lolos -> tulis ulang** dengan kritik juri, maksimal 3 putaran. Tetap 0 -> slot kosong.
- **Yang ditunjukkan ke pemilik hanya draf lolos** (draf gagal tetap tersimpan di tabel `draf` untuk audit).
- **Pantau post sendiri:** +10 mnt, +30 mnt, +1 jam, +2 jam (evaluasi arsip), +24 jam (vonis). *Belum dibangun.*
- **Balas komentar diberi jeda acak 15–90 mnt**, tidak beruntun. *Belum dibangun.*
- **Kandidat nimbrung diurut laju trafik**, bukan hanya umur. *Belum dibangun.*

### 7c. Sinkron handover 8 Nov (U-AF-267…269)

Sudah dipasang (commit `ba48184`): kanon persona + pemeriksa kanon terpisah (juri tetap buta persona, K-39); label
janji emosi oleh juri, post awal berjanji tawa/info tidak lolos; pasar ditampilkan dengan akun tersamar + jumlah akun
berbeda (momen hanya bila ≥3 akun, selain itu format); `konfig/format.json`; pola menang/terlarang di prompt; arsip v2.

Belum:
- **Verifikasi tren sungguhan** (cluster topik ≥3 akun, ≤72 jam, like/akun, dibaca satu per satu) butuh data pasar
  jauh lebih banyak dari beranda (radar baru 30 URL) → modul Apify (token siap, paket FREE).
- **Kanon otomatis** seperti `kanon_sync.py` Sekar (perbarui kanon dari post yang baru terbit tiap malam).
- **Mesin balas komentar**: ambil dari Sekar "ucapan/doa tidak dibalas" dan jam 05–23. Jeda tetap mengikuti arahan
  pemilik (acak 15–90 menit, tidak beruntun), bukan interval 10 menit Sekar.
- Ambang per janji emosi angka Sekar (n=558, niche rumah tangga) **tidak** disalin mentah: juri nicho memakai gerbang
  relatif terhadap pasar sendiri. Bisa dipasang setelah ada data pasar niche nicho yang cukup.

## 8. Data (SQLite `/var/lib/nicho/nicho.db`)

`post` (milik sendiri: teks, tag, jam, slot, penulis, skor juri) · `angka` (post_id, umur_menit, views, like,
balasan, repost, share, kunjungan, pengikut, sumber=chrome|screenshot) · `nimbrung` (target, umur target, teks,
keputusan, angka) · `radar` (post publik + snapshot angka + akun + waktu + sumber=apify|chrome) · `tren` (frasa,
like/akun, n akun, umur) · `draf` (teks, penulis, skor per butir, lolos?) · `biaya` (jalur, model/aktor, USD) ·
`kejadian` (status penunggu, login, checkpoint, galat).

## 9. Tahapan

| Tahap | Kapan | Hasil |
|---|---|---|
| **0** | **Sekarang** (sebelum VPS) | Kerangka kode di repo ini (`alat/`, `tests/`, `pasang/`). `nicho.db` diisi data 5 post + 3 komentar dari screenshot. Daftar kata kunci niche. Prompt penulis & juri terpisah diuji di PC. Modul mesin penunggu + tes |
| 1 | VPS siap | `pasang/vps/pasang_vps.sh` (user `nicho*`, `/opt/nicho`, `/etc/nicho/*.env`, unit + timer), `claude` login di VPS, Vertex project baru, Apify, Chrome + noVNC sementara untuk login |
| 2 | Setelah login berhasil | Uji baca ±1 jam, lalu posting tiap 3–4 jam + evaluasi +2/+24 jam + papan skor |
| 3 | Saluran nicho di Kirana | `nicho-web` menjawab kontrak gerbang + kartu persetujuan: nimbrung dan balasan sensitif lewat persetujuan, balasan ringan otomatis |
| 4 | Data ≥2 minggu | Kalibrasi juri, evaluasi mingguan, sesuaikan ritme dengan jam pasar niche |

## 9b. Hasil tahap 0 (7 Nov 04.2x WIB)

- Selesai: `alat/db`, `catat` (evaluasi +2j/+24j), `penunggu` (status + tes eskalasi), `otak` (claude → codex →
  vertex, FATAL saja), `tulis` + `juri` (buta, dicampur post nyata, ambang di kode). 46 tes lulus.
- Uji nyata via `codex` (penulis dan juri memakai model yang sama, karena hanya itu yang ada di PC): 6 draf untuk
  slot 06.00 → **0 lolos**, slot kosong. Draf `codex` terasa terjemahan (`tebak_ai` 5–8).
- **Juri belum terkalibrasi:** urutan 5 post nyata akun terbalik dibanding hasilnya. Sampel akun terlalu kecil dan
  bising, jadi kalibrasi dipindah ke **post pasar dari radar** (viral vs gagal di niche yang sama) pada tahap 1.
  Sampai itu, gerbang dianggap saringan kasar, bukan ramalan.
- Di VPS: penulis `claude` (langganan) dan juri dari model lain (`codex`/Vertex), lalu dibandingkan dengan angka nyata.

## 10. Keputusan terbuka

1. ~~Letak kode~~: **di repo ini** (`alat/`, `tests/`, `konfig/`, `prompt/`), mulai tahap 0.
2. ~~Project GCP Vertex baru~~: **`nicho-otak-261107`** (dibuat naylanimasi, billing aninditiay). Sisa: batas anggaran (budget alert) di Cloud Console.
3. **Batas anggaran AI harian** untuk cadangan API.
4. **Akun Apify sendiri** untuk mesin ini. Tempat token sudah siap: `sudo nicho-simpan-rahasia apify` (input tersembunyi).
5. ~~Jalur kabar~~: **nomor WA Kirana, saluran ketiga**. Sisa: subdomain untuk endpoint `nicho-web`, dan izin mengubah konfig `kirana-wa` saat tahap 3.
