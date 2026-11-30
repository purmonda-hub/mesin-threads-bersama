# Yang baru di handover 10 Nov 2026 (s/d U-AF-272) + Panduan Gemini 10 Nov 20.14

Sumber: [`docs/handover/06_2026-11-10_malam/`](../handover/06_2026-11-10_malam/) (79 hlm, ekspor 10 Nov 20.18) dan
[`docs/panduan-gemini/04_2026-11-10_2014/`](../panduan-gemini/04_2026-11-10_2014/). Diringkas Argon lalu dipilah; nomor
baris merujuk ke berkas `.txt`. Ini tentang **mesin Sekar milik Wane**, bukan mesin di repo ini.

## Angka & status Sekar

- Pengikut ±1.917 (datar). Breakout tetap 1× (R1, 3 Nov). Median views +2 jam: 8 Nov 769 · 9 Nov 183 · 10 Nov 88 (10 Nov
  hari aksi nasional, datanya dinyatakan tidak sah untuk menilai rumus).
- M1 (juri valid, 9 Nov) **tidak lulus** (bank 200/320, ρ 0,26). M2 (putus penulis, 10 Nov) lulus: penulis utama = Claude
  sesi + Argon. M3 (15 Nov: median ≥1.000, ≥50% post ≥5 balasan, ≥1 breakout) **belum di jalur**.
- Akun ke-2 `@tiwi.ngerias` mulai (nimbrung pertama 10 Nov 20.08, post #1 11 Nov 19.05).
- Affiliate Shopee **tetap ditunda**. Biaya minggu 2–8 Nov ±US$255.

## Aturan baru Wane (bagian paling atas handover, 10 Nov 19.03–19.4x)

1. **Tidak ada larangan topik** (politik, aksi, duka, seleb boleh ditunggangi lewat keresahan sehari-hari); yang dijaga
   kejujuran & cara (tanpa hoaks, fitnah, doxxing/SARA, menertawakan korban, testimoni palsu).
2. Rumus utuh berlaku untuk post, nimbrung, balasan, akun ke-2. 3. Tiap kegagalan ditentukan `lokasi_salah` (rumus /
   penerapan / konteks). 4. Monitor berseri (riwayat, bukan potret). 5. Ditanya "ini AI/admin?" → mesin tidak membalas,
   ditandai untuk Wane.

## Temuan yang bisa dipakai (dengan angka)

| Temuan | Angka | Sumber |
|---|---|---|
| Arousal menentukan breakout post | 0–5: 17–21% · 6–7: 48% · 8+: 86% | U-AF-271 |
| Ajakan penutup | umum 45% · sempit 37% · tanpa 22% menang; faktor stabil: intensitas ≥6 +18,8, arousal ≥6 +15,9, info netral −16,2, ajakan sempit −11,7 | U-AF-271 |
| Gerbang klise | AUC 0,47 (n=120) → dicabut | U-AF-270 |
| Kekuatan tren | tidak memprediksi (ρ ≤0,13), tapi ikut tren +7 poin | U-AF-270 |
| Juri buta konteks | hanya membaca 9.000 dari 42.464 karakter → tren selalu "konteks samar"; jendela 16.000 + tren di depan → skor paham 6→9 | §1A |
| Radar melingkar | kata kunci sendiri saja: "gibran" 3× dari 3.169 post di hari aksi → tambah Google Trends ID + trending X | §1A, Panduan §4 |
| Gerbang komentar ≠ gerbang post | 0 dari 19 komentar pemenang lolos gerbang post; pemenang bersudut LUAS 19/19 (pecundang 20/29), arousal tidak membedakan (median 3), bukan sedih/iba | §1A, Panduan §7 |
| Nimbrung tebar jala | post ≤60 mnt dengan ≥2 suka/mnt → 49% jadi ≥1.000 suka (dasar 6,8%, n=458); Panduan memakai ≥1 suka/mnt | U-AF-271 |
| Panjang teks | ~~>±230 karakter terpotong → gong ≤200 karakter~~ **dibatalkan v2**: uji per butir menunjukkan TERBALIK (pemenang >230 karakter 26% vs pecundang 11%) | Panduan §5 → HO v2 §1A.9 |
| Arsip v3 | +2 jam hanya catat; putusan arsip di +24 jam | §1A |
| Konten affiliate | AI mentah median 12♥ · manusia 38♥ · AI dipoles + berguna 258♥ / 209 share (183 post, 160 akun); tuas = SHARE | U-AF-272 |

## Yang diterapkan ke mesin repo ini (10 Nov malam)

- **Juri** (`prompt/juri.md`, `alat/juri.py`): butir baru `arousal` dan `lingkup`. Post: lingkup sempit ditolak; arousal <6
  ditolak kecuali janji pendorong (gemas, kepo, marah_bareng). Balasan: lingkup sempit dan nada sedih/iba (`haru`) ditolak;
  arousal tidak dipakai. Butir baru bersifat opsional (juri yang tidak mengisinya tidak menggagalkan draf).
- **Pilih TS nimbrung** (`tulis.pilih_ts`): post ≤60 mnt yang naik ≥1 suka/mnt dinimbrungi walau di luar niche.
- **Prompt penulis** nicho (post & balasan) dan lab (post & balasan): arousal, ajakan umum, ≤200 karakter, sudut luas,
  temuan affiliate (berguna > memuji; AI mentah kalah).

## Keputusan pemilik 10 Nov ±22.0x atas tiga butir yang semula ditahan

1. **Larangan topik: ikut Wane** ("ikut wane lah"). Mesin nicho boleh menunggangi politik/pejabat/aksi/duka lewat keresahan
   sehari-hari; yang dijaga caranya (tanpa hoaks/fakta karangan, fitnah, SARA, mendoakan celaka, menertawakan korban, ajakan
   memihak). `KATA_HINDARI` tinggal utas bunuh diri, kekerasan seksual, pengafiran (kehati-hatian mesin). Tren bertanda
   sensitif kini ikut dipakai menulis. Pemeriksa konteks tidak lagi menolak politik; ia menandai "TOPIK SENSITIF" di brief
   dan kartu. **Mesin lab tidak berubah** (akun jualan tidak menumpang di utas politik/duka).
2. **Balasan bercanda: dibuka** ("ya"). Balasan boleh bercanda mengikuti nada TS dan boleh direkomendasikan/dikirim otomatis.
   Post utama bernada lelucon tetap tidak lolos gerbang.
3. **Ditanya "ini AI/bot/admin?": diam** ("diam jangan jawab"). Balas komentar lab melewati komentar seperti itu, mencatatnya,
   dan mengabari pemilik lewat WA. Mesin tetap tidak pernah menyangkal dibantu AI.

Semua dicatat bertanggal di `CLAUDE.md` (Batas keras).

**Radar tren luar dibangun** (`alat/tren_luar.py`): pencarian yang sedang naik di Google Trends Indonesia (RSS publik) diambil
paling sering 1× per jam; satu kata darinya didahulukan di pencarian Threads tiap jalan radar. Catatan: tren besar 10 Nov
(demo Hari Pahlawan, Gibran mengajukan mundur) sebenarnya SUDAH tertangkap radar lewat beranda sejak siang, tetapi ditandai
sensitif sehingga tidak dipakai menulis; itu soal larangan topik, bukan radar yang ketinggalan.

Belum diperiksa: jendela konteks juri (titik patah #1 di handover). Lengan B lab (link tanpa diminta) tidak diubah.

## Pembaruan v2 (ekspor 10 Nov 21.00, §1A 20.5x): [`docs/handover/07_2026-11-10_malam-v2/`](../handover/07_2026-11-10_malam-v2/)

Hanya bagian atas + §1A yang berubah dibanding handover 06 (log tetap U-AF-272; Aturan Abadi dan §0 sama).

| Hal baru | Angka | Butir §1A |
|---|---|---|
| Gerbang "kesalahan terlarang" diuji balik per butir (70 pemenang vs 70 pecundang) | menandai 88% pemenang vs 100% pecundang = tidak sah; hanya **1 dari 26 butir** yang memisahkan: bergantung video/foto (11% vs 34%). Batas 200/230 karakter terbalik (26% vs 11%); "berita butuh konteks luar" tidak memisahkan | 9 |
| Kombinasi tren | 0 tren 34% · 1 tren 46% · ≥2 tren 54% menang (n=684, konsisten per kuartil panjang) | 11 |
| Dosis rumus naik bersama kombinasi tren | gong 3,67 vs 2,15, arousal 5,5 vs 3,81, dst.; n ≥2 tren baru 9, belum sah | 12 |
| Rumus memprediksi pasar | label RT utuh: ρ like 0,21→0,53, balasan 0,01→0,36 (n=700, uji silang 5-lipat); Wane menyimpulkan kegagalan 8–10 Nov ada di penerapan | 6 |
| Larangan tema di data dibuka | `peta_tema.json`: warga-lawan-penguasa, kriminal, selingkuh | 8 |
| Angka rusak | nomor HP terbaca sebagai 14 miliar suka → suka >5 jt dianggap kosong | 10 |
| Malam ini | 2 post uji cabang tren (20.50 dan 21.40), papan skor final setelah 23.45 | — |

Diterapkan ke mesin repo ini (10 Nov ±21.xx): aturan "≤200 karakter" yang baru dipasang sejam sebelumnya **dicabut** dari
prompt penulis nicho & lab; saran "gabungkan 2 obrolan yang sedang naik" masuk prompt penulis nicho; bagian "Kesalahan
terlarang" di `prompt/penulis.md` diberi catatan bahwa hanya butir video/gambar yang terbukti di pasar. Pembukaan tema
politik/kriminal di data **tidak** diterapkan (alasan sama dengan di atas).
