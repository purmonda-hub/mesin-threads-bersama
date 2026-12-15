"""Evaluasi jenis post (pemilik 8 Nov: "post utama tetap jalan, lebih ke evaluasi dan perbaiki jenis post nya").

KAIZEN (pemilik 18 Nov: "perbaikan tu terus menerus, tau kaizen kan? masa reset sih, simpen hasil kerja kita, ingatannya
apa yang salah jangan diulangi, kita wajib breakout 3x seminggu", "lihat cara kerja mesin Sekar"):
- angka per post (views +1/+2/+3/+24 jam, kunjungan profil, panjang, baris, jam, bentuk, skor pemilih draf) DIHITUNG KODE
  (`kartu_post`); model hanya menafsirkan (model terbukti salah menghitung median, 11 Nov);
- BUKU KAIZEN (tabel `kaizen`) tidak pernah di-reset: tiap poin berinduk pohon rumus (A langsung kena × B emosi kuat ×
  C searah massa × D baru; E proses; DISTRIBUSI; PEMILIH) dan berstatus dugaan -> uji -> SYARAT, atau DICATAT (tidak
  membedakan) / GUGUR (merugikan = jangan diulang). Status hanya bergeser dengan bukti post (`terapkan`);
- bedah per post di +2 jam dan +24 jam ("di mana salahnya / kenapa jalan", seperti mesin Sekar) + tinjau malam;
- target: breakout >= `target_breakout_per_minggu` kali seminggu (papan dihitung kode).

Ala lab harian / bedah breakout Sekar: bandingkan post & balasan akun sendiri (janji, topik, jam, panjang, angka) dengan
post niche yang terbukti menang/kalah (data kalibrasi, ×median akun) dan post ramai 48 jam terakhir. claude2 menyimpulkan
diagnosis, pola menang/kalah, jenis post yang dihentikan/dicoba, dan aturan penulis. Hasil (data/pelajaran.json) masuk
brief penulis & dikabarkan ke WA. Dijalankan tiap malam (laporan malam) dan bisa manual:

  python -m alat.evaluasi
"""
import datetime as dt
import json
import os
import re
import statistics

from alat import AKAR, catat, db, waktu
from alat.otak import OtakGagal, ambil_json, buat_otak, pencatat_biaya

JALUR_PROMPT = os.path.join(AKAR, 'prompt', 'evaluasi.md')
JALUR_PELAJARAN = os.environ.get('NICHO_PELAJARAN', os.path.join(AKAR, 'data', 'pelajaran.json'))
JALUR_SAMPEL = os.path.join(AKAR, 'data', 'kalibrasi', 'sampel.json')


def _jenis_post(conn, p):
    """(janji, topik) dari usulan yang dikirim, atau dari draf asalnya."""
    u = conn.execute('SELECT opsi, dipilih FROM usulan WHERE post_id = ?', (p['id'],)).fetchone()
    if u and u['dipilih']:
        o = json.loads(u['opsi'])[u['dipilih'] - 1]
        return o.get('janji'), o.get('topik') or p['tag']
    if p['draf_id']:
        d = conn.execute('SELECT janji_emosi, skor FROM draf WHERE id = ?', (p['draf_id'],)).fetchone()
        if d:
            return (json.loads(d['skor'] or '{}').get('janji') or d['janji_emosi']), p['tag']
    return None, p['tag']


# 24 Nov: teks dipotong 220/280 huruf, padahal dua breakout 317 & 332 huruf -> evaluator menilai "penutup" yang tidak dilihatnya.
TEKS_UTUH = 500                            # batas satu post Threads
MENANG_KALI, MENANG_VIEWS = 3, 30          # post sendiri "menonjol": >= 3x median post sendiri lain DAN >= 30 views


def tandai_terbaik(diri):
    """Post utama sendiri dengan views tertinggi, bila menonjol (lihat MENANG_*): diberi 'terbaik': True. -> post itu | None.

    14 Nov (pemilik: "post terbaru lumayan kan, jalankan evaluasinya"): post 13 Nov 21.00 dapat 82 views (+2 jam) saat post
    lain 3-6, tetapi evaluasi menyuruh MENGHENTIKAN cetakan "keluhan + pertanyaan penutup", padahal post itu memakainya.
    Sekarang post yang menonjol ditandai kode, dibedah lebih dulu, dan bentuknya tidak boleh dilarang."""
    post = [x for x in diri if x['jenis'] == 'post' and x.get('views') is not None]
    if len(post) < 2:
        return None
    atas = max(post, key=lambda x: x['views'])
    lain = statistics.median(x['views'] for x in post if x is not atas)
    if atas['views'] >= MENANG_VIEWS and atas['views'] >= MENANG_KALI * max(lain, 1):
        atas['terbaik'] = True
        atas['median_post_lain'] = lain
        return atas
    return None


def data_diri(conn, sekarang=None, hari=7):
    sekarang = sekarang or waktu.sekarang()
    hasil = []
    for p in conn.execute("SELECT * FROM post WHERE terbit IS NOT NULL AND jenis IN ('post', 'nimbrung') ORDER BY terbit"):
        if (sekarang - waktu.urai(p['terbit'])).total_seconds() > hari * 86400:
            continue
        a = catat.angka_terakhir(conn, p['id'])
        janji, topik = _jenis_post(conn, p)
        hasil.append({'jenis': p['jenis'], 'jam': waktu.urai(p['terbit']).strftime('%a %H.%M'), 'janji': janji,
                      'topik': topik, 'panjang': len(p['teks']), 'oleh': 'mesin' if (p['catatan'] or '').startswith('mesin')
                      else 'manual', 'views': a.get('views'), 'suka': a.get('suka'),
                      'balasan': a.get('balasan_orang', a.get('balasan')), 'teks': p['teks'][:TEKS_UTUH]})
        awal = conn.execute('SELECT views FROM angka WHERE post_id = ? AND views IS NOT NULL AND umur_menit BETWEEN 45 AND 90 '
                            'ORDER BY umur_menit LIMIT 1', (p['id'],)).fetchone()
        if awal:
            hasil[-1]['views_1jam'] = awal['views']
    tandai_terbaik(hasil)
    return hasil


def data_pasar(conn, sekarang=None, n=12):
    from alat import kalibrasi, tulis
    hasil = {'menang': [], 'kalah': [], 'ramai': []}
    try:
        with open(JALUR_SAMPEL, encoding='utf-8') as f:
            berlabel = kalibrasi.beri_label(json.load(f)['sampel'])
        urut = sorted(berlabel, key=lambda x: -x[0]['rasio'])
        hasil['menang'] = [{'rasio': s['rasio'], 'suka': s['suka'], 'teks': s['teks'][:220]} for s, y in urut if y][:n]
        hasil['kalah'] = [{'rasio': s['rasio'], 'suka': s['suka'], 'teks': s['teks'][:220]} for s, y in urut[::-1] if not y][:n]
    except (OSError, ValueError, KeyError):
        pass
    for p in tulis.pasar_sekarang(conn, sekarang, jam=48, n=n * 3, akun=tulis.muat_profil()['akun']):
        if tulis.bahasa_indonesia(p['teks']) and len(hasil['ramai']) < n:
            hasil['ramai'].append({'suka': p['suka'], 'balasan': p['balasan'], 'umur_menit': p['umur_menit'],
                                   'teks': p['teks'][:220]})
    return hasil


def susun_pesan(diri, pasar):
    def baris(x):
        return json.dumps(x, ensure_ascii=False)
    return ('## (A) Post & balasan akun ini (7 hari)\n%s\n\n## (B) Post niche akun lain: MENANG (×median akun)\n%s\n\n'
            '## (B) Post niche akun lain: KALAH\n%s\n\n## (C) Post ramai 48 jam terakhir\n%s' % (
                '\n'.join(baris(x) for x in diri) or '(kosong)', '\n'.join(baris(x) for x in pasar['menang']) or '(kosong)',
                '\n'.join(baris(x) for x in pasar['kalah']) or '(kosong)', '\n'.join(baris(x) for x in pasar['ramai']) or '(kosong)'))


# ---------------------------------------------------------------- KAIZEN
KAIZEN_BAWAAN = {'target_breakout_per_minggu': 3, 'breakout_kali_median': 10, 'breakout_views_min': 300,
                 'penuh_suka': 500, 'penuh_balasan': 50, 'hari_kartu': 14, 'syarat_min_bukti': 4, 'gugur_min_lawan': 3,
                 'baru_maks': 3, 'titik_bedah_jam': [2, 24]}
INDUK = ('A', 'B', 'C', 'D', 'E', 'DISTRIBUSI', 'PEMILIH')
NAMA_INDUK = {'A': 'A langsung kena', 'B': 'B emosi kuat', 'C': 'C searah massa', 'D': 'D baru', 'E': 'E proses (jam/panjang/bentuk)',
              'DISTRIBUSI': 'distribusi', 'PEMILIH': 'pemilih draf'}
STATUS = ('dugaan', 'uji', 'syarat', 'dicatat', 'gugur')
SKEMA_KAIZEN = """
CREATE TABLE IF NOT EXISTS kaizen (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    jenis    TEXT NOT NULL,              -- aturan (lakukan) | larangan (jangan)
    induk    TEXT NOT NULL,              -- A | B | C | D | E | DISTRIBUSI | PEMILIH
    teks     TEXT NOT NULL,
    status   TEXT NOT NULL,              -- dugaan | uji | syarat | dicatat | gugur
    kunci    INTEGER NOT NULL DEFAULT 0, -- 1 = ketetapan pemilik/aturan keras: status tidak diubah evaluasi
    sumber   TEXT,
    bukti    TEXT NOT NULL DEFAULT '[]', -- id post yang mendukung
    lawan    TEXT NOT NULL DEFAULT '[]', -- id post yang membantah
    dibuat   TEXT NOT NULL,
    diubah   TEXT NOT NULL,
    riwayat  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS bedah_post (
    post_id  TEXT NOT NULL,
    titik    INTEGER NOT NULL,           -- jam (2 / 24)
    dibuat   TEXT NOT NULL,
    kelas    TEXT,
    isi      TEXT,                       -- JSON hasil bedah model (di mana salahnya / kenapa jalan per lapis)
    PRIMARY KEY (post_id, titik)
);
"""
# Benih buku (jenis, induk, status, teks, sumber, kunci). kunci=1 hanya untuk ketetapan pemilik yang menyangkut fakta,
# politik, dan cara membalas; pelajaran lain boleh diubah data (pemilik 18 Nov: "jangan terbatas pada aturan yang
# menghambat, jika data mengatakan harus diubah maka ubah, tidak boleh kaku").
TEKS_FAKTA = ('Cerita orang pertama sesuai kanon boleh, tetapi tidak mengaku ikut peristiwa publik yang bisa dicek (aksi, repost, '
              'ada di lokasi), tidak mengarang fakta berita, tidak menuduh. Gerbang fakta 12 Nov.')
BENIH = [
    ('larangan', 'D', 'syarat', TEKS_FAKTA, 'pemilik 12 & 18 Nov', 1),
    ('larangan', 'C', 'syarat', 'Post utama tidak bertema politik/pejabat/aparat/aksi kecuali dipilih pemilik.', 'pemilik 12 Nov', 1),
    ('larangan', 'D', 'syarat', 'Tidak mengulang isi atau rangkaian kata kiriman lama.', 'pemilik 13 Nov', 0),
    ('aturan', 'DISTRIBUSI', 'syarat', 'Nimbrung masuk awal: utas <= 60 menit yang sedang naik dan balasannya < 100; telat = tenggelam.',
     'catatan Sekar & pemilik 12 Nov', 0),
    ('larangan', 'DISTRIBUSI', 'syarat', 'Tidak membalas semua balasan orang; hanya yang urgensinya 2-3 setelah dinalar, maks 5 per hari.',
     'pemilik 18 Nov', 1),
]
# Pelajaran dari bedah akun Sekar 18 Nov (24 post, 4 breakout): dugaan untuk diuji di akun ini
SUMBER_SEKAR = 'bedah akun Sekar 18 Nov'
BENIH_SEKAR = [
    ('aturan', 'B', 'Format cerita kecil orang pertama 3-4 baris (180-280 karakter): detail berangka, satu dialog dalam kutip, baris '
     'terakhir kejutan yang ditahan, boleh tanpa pertanyaan (4 dari 4 breakout Sekar).'),
    ('aturan', 'D', 'Cerita bersambung: tokoh dan keadaan dari kanon dilanjutkan antar hari supaya pembaca mengikuti kisahnya.'),
    ('aturan', 'E', 'Volume: lebih banyak post per hari di jam tetap; breakout Sekar kira-kira 1 dari 6 post, sisanya 0-30 suka.'),
]


def aturan_kaizen(jadwal=None):
    if jadwal is None:
        from alat import kirim
        jadwal = kirim.muat_jadwal()
    return dict(KAIZEN_BAWAAN, **{k: v for k, v in (jadwal.get('kaizen') or {}).items() if not k.startswith('_')})


def siapkan_kaizen(conn, sekarang=None, jalur=None):
    """Tabel buku kaizen + benih sekali (ketetapan pemilik, lalu aturan evaluasi terakhir sebagai dugaan)."""
    conn.executescript(SKEMA_KAIZEN)
    kini = waktu.iso(sekarang or waktu.sekarang())
    if conn.execute('SELECT COUNT(*) FROM kaizen').fetchone()[0]:
        _migrasi_18nov(conn, kini)
        _benih_sekali(conn, SUMBER_HO19, BENIH_HO19, kini)
        _koreksi_ho19_sore(conn, kini)
        _benih_sekali(conn, SUMBER_RISET24, BENIH_RISET24, kini)
        _lepas_kerja_dari_nicho(conn, kini)
        return
    for jenis, induk, status, teks, sumber, kunci in BENIH:
        conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, kunci, sumber, dibuat, diubah, riwayat) '
                     'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', (jenis, induk, teks, status, kunci, sumber, kini, kini, '%s benih' % kini[:16]))
    for jenis, induk, teks in BENIH_SEKAR:
        conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) '
                     "VALUES (?, ?, ?, 'dugaan', ?, ?, ?, ?)", (jenis, induk, teks, SUMBER_SEKAR, kini, kini, '%s benih Sekar' % kini[:16]))
    _benih_sekali(conn, SUMBER_HO19, BENIH_HO19, kini)
    _benih_sekali(conn, SUMBER_HO19S, BENIH_HO19S, kini)
    _benih_sekali(conn, SUMBER_RISET24, BENIH_RISET24, kini)
    p = muat(jalur) if jalur else muat()
    for kunci, jenis in (('aturan_penulis', 'aturan'), ('coba', 'aturan'), ('hentikan', 'larangan')):
        for t in (p.get(kunci) or [])[:6]:
            conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) '
                         "VALUES (?, 'E', ?, 'dugaan', ?, ?, ?, ?)",
                         (jenis, str(t)[:400], 'evaluasi %s (sebelum kaizen)' % (p.get('dibuat') or '')[:10], kini, kini,
                          '%s benih dari pelajaran.json' % kini[:16]))
    conn.commit()


# Pelajaran handover Sekar 19 Nov (13-19 Nov: 2 breakout, S1 amplop 20rb 1,13 jt views). (jenis, induk, status, teks)
SUMBER_HO19 = 'handover Sekar 19 Nov'
BENIH_HO19 = [
    ('aturan', 'A', 'dugaan', 'Pola pemenang Sekar: KEJADIAN KONKRET + BENDA BUKTI + KUTIPAN ORANG KETIGA (S1 amplop 20rb: 1,13 jt views, '
     '46,6 rb suka); minimal 2 dari 3 draf memakai pola ini.'),
    ('aturan', 'B', 'dicatat', 'PANGGUNG SETOR: cerita yang membuat pembaca menyetorkan cerita serupa (ritual semesta). Diuji balik buta '
     'mesin Sekar 19 Nov: tuntas 2/6 sukses vs terbuka 0/5 -> tidak membedakan.'),
    ('aturan', 'E', 'dugaan', 'Persona pekerja: adegan kerja + taruhan uang; tampilkan kejadian, biarkan pembaca yang menyebut maknanya '
     '(poin rumus 38-39 Sekar).'),
    ('larangan', 'E', 'dicatat', 'Penutup tanya generik "kalian...?". Uji balik 19 Nov ke 4.758 post pasar: 8,8% tembus 500 suka vs 10,3% '
     'post lain -> tidak membedakan pemenang; gerbang dimatikan.'),
    ('larangan', 'E', 'dugaan', 'One-liner (kalah paparan 3/3 di akun Sekar).'),
    ('larangan', 'C', 'dugaan', 'Gong bahasa daerah tanpa terjemahan alami: memunculkan tombol Terjemahkan dan mematikan suka.'),
    ('larangan', 'B', 'dugaan', 'Anak kecil untuk sindiran dewasa / kerandoman Gen Alpha (selalu kalah; bisa dibatasi Threads).'),
    ('aturan', 'PEMILIH', 'uji', 'Tidak ada juri yang terbukti mengenali pemenang (Sekar 19 Nov, angka akhir: dasar 2/14 sukses; pemilih '
     'presisi 1/7, dosis presisi 1/6): skor tinggi bukan bukti, utamakan draf berpola pemenang.'),
    ('aturan', 'DISTRIBUSI', 'syarat', 'Post sepi TIDAK diarsip; yang diarsip hanya post yang dibatasi Threads (Wane 17 Nov untuk Sekar & '
     'Tiwi; nicho mengikuti 19 Nov).'),
    ('aturan', 'DISTRIBUSI', 'dugaan', 'Kandidat nimbrung terbaik datang dari BERANDA akun sendiri; follow akun niche menaikkan kandidat segar '
     'di beranda 0,68 -> 3,24 per 100 post (Sekar).'),
]


# Koreksi handover Sekar 19 Nov SORE (cara belajar): sebab = hipotesis sampai lolos uji balik buta; evaluasi pakai angka akhir.
SUMBER_HO19S = 'handover Sekar 19 Nov sore'
BENIH_HO19S = [
    ('aturan', 'DISTRIBUSI', 'syarat', 'Kelas post ditentukan angka AKHIR (>= 24 jam). Post bisa meledak belakangan (S4 Sekar 19 suka @+2 jam '
     '-> 7.984; K 17 Nov 8 -> 337), jadi bedah +2 jam tidak boleh dipakai sebagai bukti kalah.'),
    ('aturan', 'PEMILIH', 'syarat', 'Sebab kalah = HIPOTESIS sampai lolos uji balik buta (pemenang & pecundang berciri sama dibandingkan); '
     'hanya yang lolos boleh jadi larangan atau gerbang mengikat. Dilarang menyimpulkan sebab hanya dari post gagal.'),
]


def _koreksi_ho19_sore(conn, kini):
    """Buku yang sudah memuat pelajaran handover pagi: status/isi dikoreksi sesuai uji balik (sekali)."""
    if conn.execute('SELECT 1 FROM kaizen WHERE sumber = ?', (SUMBER_HO19S,)).fetchone():
        return
    ganti = [("PANGGUNG SETOR:%", 'dicatat', None, 'uji balik buta Sekar 19 Nov: tuntas 2/6 vs terbuka 0/5 -> tidak membedakan'),
             ('Penutup tanya generik "kalian%', 'dicatat', None, 'uji balik 19 Nov ke 4.758 post pasar: 8,8% vs 10,3% tembus 500 suka'),
             ('One-liner (kalah paparan 3/3) dan cerita tuntas%', None, 'One-liner (kalah paparan 3/3 di akun Sekar).',
              'cerita tuntas dikeluarkan: uji balik Sekar tidak valid'),
             ('Skor juri tidak meramal hasil%', 'uji', 'Tidak ada juri yang terbukti mengenali pemenang (Sekar 19 Nov, angka akhir: dasar 2/14 '
              'sukses; pemilih presisi 1/7, dosis presisi 1/6): skor tinggi bukan bukti, utamakan draf berpola pemenang.',
              'koreksi angka: "pemilih 1/5 vs dosis 4/5" menyesatkan (akurasi naif)')]
    for pola, status, teks, alasan in ganti:
        for r in conn.execute('SELECT id, status, teks, riwayat FROM kaizen WHERE teks LIKE ?', (pola,)).fetchall():
            conn.execute('UPDATE kaizen SET status = ?, teks = ?, diubah = ?, riwayat = ? WHERE id = ?', (
                status or r['status'], teks or r['teks'], kini,
                (r['riwayat'] + '\n%s %s->%s koreksi handover sore: %s' % (kini[:16], r['status'], status or r['status'], alasan)).strip(),
                r['id']))
    conn.commit()
    _benih_sekali(conn, SUMBER_HO19S, BENIH_HO19S, kini)


# Kaizen 15 Des: mesin Lily menyalin pelajaran nicho (status syarat/uji) ke bukunya sebagai dugaan, tetapi saringannya hanya kata
# loker. Pelajaran dunia kerja nicho ikut masuk ke brief penulis Lily ("WAJIB diikuti", dugaan = "minimal satu draf tiap slot
# mencobanya"): buku Lily 15 Des, 4 dari 12 pelajaran "dari nicho" bertopik kerja ("pendirian tegas soal kerja", "setiap baris
# harus membuat pekerja mengangguk", "membandingkan nasib dua pekerja (gaji besar ... ijazah vs kerja nyata)", "kenapa gak dicoret
# dari tahap pertama"), dan #117 nicho ("pewawancara ... kantor yang menunda posisi") akan ikut tersalin. Lily = ibu rumah tangga
# yang sudah resign; contoh/topik nicho tidak masuk Lily. Saringan salin di persona/lily/jalan_post.py (BUANG) memakai pola ini;
# yang sudah terlanjur masuk dijadikan 'dicatat' (tidak tampil di brief, bukan larangan; teksnya tetap ada jadi tidak disalin ulang).
# Hanya baris bersumber SUMBER_DARI_NICHO (tidak pernah ada di buku nicho sendiri); pelajaran Lily sendiri tidak disentuh.
SUMBER_DARI_NICHO = 'dari nicho 24 Nov'
DUNIA_KERJA = re.compile(r'kerja|kantor|karyawan|atasan|pewawancara|gaji|lembur|layoff|\bphk\b|ijazah|paklaring|offering|seleksi|'
                         r'tahap pertama', re.I)


def _lepas_kerja_dari_nicho(conn, kini):
    """-> jumlah pelajaran salinan nicho bertopik dunia kerja yang dilepas dari brief (status -> 'dicatat'). Buku yang menerima
    salinan nicho adalah buku akun lain (Lily), jadi benih HO19 "Persona pekerja: ..." (untuk persona pekerja nicho) ikut dilepas."""
    if not conn.execute('SELECT 1 FROM kaizen WHERE sumber = ?', (SUMBER_DARI_NICHO,)).fetchone():
        return 0                                   # buku nicho sendiri: tidak ada yang diubah
    n = 0
    for r in conn.execute("SELECT id, status, teks, riwayat FROM kaizen WHERE kunci = 0 AND status IN ('dugaan', 'uji', 'syarat') "
                          "AND (sumber = ? OR (sumber = ? AND teks LIKE 'Persona pekerja:%'))", (SUMBER_DARI_NICHO, SUMBER_HO19)).fetchall():
        if not DUNIA_KERJA.search(r['teks']):
            continue
        conn.execute("UPDATE kaizen SET status = 'dicatat', diubah = ?, riwayat = ? WHERE id = ?", (kini, (
            (r['riwayat'] or '') + '\n%s %s->dicatat topik dunia kerja nicho, bukan persona akun ini (kaizen 15 Des)' % (kini[:16], r['status'])).strip(), r['id']))
        n += 1
    conn.commit()
    return n


# Riset 24 Nov (217 post viral vs 60 sepi; docs/riset/analisa-konten-2026-11-24.md). Pengamatan pasar, belum diuji di akun ini.
SUMBER_RISET24 = 'riset pasar 24 Nov'
BENIH_RISET24 = [
    ('aturan', 'A', 'dugaan', 'Pakai orang pertama: 131/217 post viral vs 21/60 post sepi (p=0,0007; pengamatan pasar, belum diuji di akun ini).'),
    ('aturan', 'B', 'dugaan', 'Utamakan haru atau marah bareng dibanding kepo dan info (haru 39/217 vs 2/60, p=0,003; kepo 25/217 vs 19/60). '
     'Kelompok sepi banyak berisi info/akun jualan, jadi ini dugaan.'),
]


def _benih_sekali(conn, sumber, daftar, kini):
    if conn.execute('SELECT 1 FROM kaizen WHERE sumber = ?', (sumber,)).fetchone():
        return
    for jenis, induk, status, teks in daftar:
        conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                     (jenis, induk, teks, status, sumber, kini, kini, '%s benih %s' % (kini[:16], sumber)))
    conn.commit()


def _migrasi_18nov(conn, kini):
    """Buku yang dibuat sebelum keputusan pemilik 18 Nov malam: larangan klaim pribadi dipersempit (cerita persona boleh),
    pelajaran gaya tidak lagi dikunci, dan pelajaran akun Sekar masuk sebagai dugaan. Sekali saja."""
    if conn.execute('SELECT 1 FROM kaizen WHERE sumber = ?', (SUMBER_SEKAR,)).fetchone():
        return
    for r in conn.execute("SELECT id, riwayat FROM kaizen WHERE teks LIKE 'Tidak menulis klaim identitas%'").fetchall():
        conn.execute('UPDATE kaizen SET teks = ?, diubah = ?, riwayat = ? WHERE id = ?', (
            TEKS_FAKTA, kini, (r['riwayat'] + '\n%s dipersempit (pemilik 18 Nov: cerita persona ala Sekar boleh)' % kini[:16]).strip(),
            r['id']))
    conn.execute("UPDATE kaizen SET kunci = 0 WHERE teks LIKE 'Tidak mengulang isi%' OR teks LIKE 'Nimbrung masuk awal%'")
    for jenis, induk, teks in BENIH_SEKAR:
        conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) '
                     "VALUES (?, ?, ?, 'dugaan', ?, ?, ?, ?)", (jenis, induk, teks, SUMBER_SEKAR, kini, kini, '%s benih Sekar' % kini[:16]))
    conn.commit()


def _views_dekat(conn, pid, lo, hi):
    r = conn.execute('SELECT views FROM angka WHERE post_id = ? AND views IS NOT NULL AND umur_menit BETWEEN ? AND ? '
                     'ORDER BY umur_menit LIMIT 1', (pid, lo, hi)).fetchone()
    return r['views'] if r else None


def _skor_pilih(conn, p):
    if not p['draf_id']:
        return None
    r = conn.execute('SELECT skor FROM draf WHERE id = ?', (p['draf_id'],)).fetchone()
    try:
        s = json.loads(r['skor'] or '{}') if r else {}
    except ValueError:
        return None
    return {k: s.get(k) for k in ('peluang', 'arousal', 'pemicu_balasan') if s.get(k) is not None} or None


def kartu_post(conn, sekarang=None, hari=None, a=None):
    """Kartu tiap post utama `hari` terakhir, angka dihitung kode. -> list urut terbit (lama -> baru), kode p1..pn."""
    sekarang = sekarang or waktu.sekarang()
    a = a or KAIZEN_BAWAAN
    hari = hari or a['hari_kartu']
    kartu = []
    for p in conn.execute("SELECT * FROM post WHERE jenis = 'post' AND terbit IS NOT NULL ORDER BY terbit"):
        t = waktu.urai(p['terbit'])
        umur = (sekarang - t).total_seconds() / 3600
        if umur > hari * 24 or umur < 0:
            continue
        ang = catat.angka_terakhir(conn, p['id'])
        janji, topik = _jenis_post(conn, p)
        teks = p['teks'] or ''
        kartu.append({'id': p['id'], 'terbit': t.strftime('%a %d/%m %H.%M'), 'umur_jam': round(umur, 1), 'status': p['status'],
                      'teks': teks[:TEKS_UTUH], 'panjang': len(teks), 'baris': len([b for b in teks.split('\n') if b.strip()]),
                      'tanya': teks.rstrip().endswith('?'), 'topik': topik, 'janji': janji, 'penulis': p['penulis'],
                      'oleh': 'mesin' if (p['catatan'] or '').startswith('mesin') else 'manual',
                      'views_1j': _views_dekat(conn, p['id'], 45, 90), 'views_2j': _views_dekat(conn, p['id'], 110, 170),
                      'views_3j': _views_dekat(conn, p['id'], 171, 260), 'views_24j': _views_dekat(conn, p['id'], 1380, 2000),
                      'views': ang.get('views'), 'suka': ang.get('suka'),
                      'balasan': ang.get('balasan_orang', ang.get('balasan')), 'kunjungan_profil': ang.get('kunjungan_profil'),
                      'skor_pilih': _skor_pilih(conn, p)})
    nilai = [k['views'] for k in kartu if k['views'] is not None]
    med = statistics.median(nilai) if nilai else 0
    for n, k in enumerate(kartu, 1):
        k['kode'] = 'p%d' % n
        k['kelas'] = kelas(k, med, a)
    return kartu


def kelas(k, med, a=None):
    a = a or KAIZEN_BAWAAN
    v = k.get('views')
    if (k.get('suka') or 0) >= a['penuh_suka'] and (k.get('balasan') or 0) >= a['penuh_balasan']:
        return 'BREAKOUT PENUH'
    if v is None:
        return 'BELUM ADA ANGKA'
    if v >= max(a['breakout_kali_median'] * (med or 0), a['breakout_views_min']):
        return 'BREAKOUT'
    if v >= MENANG_VIEWS and v >= MENANG_KALI * max(med or 0, 1):
        return 'MENONJOL'
    if k.get('umur_jam', 0) < 24:
        return 'BERJALAN'
    return 'BIASA' if v >= (med or 0) / 2 else 'GAGAL'


def papan_breakout(conn, sekarang=None, a=None, kartu=None):
    """Hitungan minggu ini (Senin 00.00 WIB) vs target. -> dict"""
    sekarang = (sekarang or waktu.sekarang()).astimezone(waktu.WIB)
    a = a or KAIZEN_BAWAAN
    senin = (sekarang - dt.timedelta(days=sekarang.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    kartu = kartu if kartu is not None else kartu_post(conn, sekarang, a=a)
    minggu = [k for k in kartu if sekarang - dt.timedelta(hours=k['umur_jam']) >= senin]
    bo = [k for k in minggu if k['kelas'].startswith('BREAKOUT')]
    terbaik = max(minggu, key=lambda k: k['views'] or 0) if minggu else None
    nilai = [k['views'] for k in kartu if k['views'] is not None]
    per_jam = {}
    for k in kartu:                                # pemilik 18 Nov: "tetap pantau jam posting dan hasilnya"
        if k['views'] is not None and k['umur_jam'] >= 24:
            per_jam.setdefault(k['terbit'].split()[-1].split('.')[0], []).append(k['views'])
    return {'per_jam': {j: {'n': len(v), 'median': statistics.median(v)} for j, v in sorted(per_jam.items())},
            'minggu_mulai': senin.strftime('%d/%m'), 'breakout': len(bo), 'target': a['target_breakout_per_minggu'],
            'sisa_hari': 7 - sekarang.weekday(), 'post_minggu_ini': len(minggu),
            'ambang_views': max(a['breakout_kali_median'] * (statistics.median(nilai) if nilai else 0), a['breakout_views_min']),
            'median_views_14h': statistics.median(nilai) if nilai else None,
            'terbaik': terbaik and {'kode': terbaik['kode'], 'views': terbaik['views'], 'teks': terbaik['teks'][:100]},
            'daftar_breakout': [k['kode'] for k in bo]}


def ringkas_kelompok(kartu):
    """Median views per kelompok (dihitung kode): slot jam, panjang, bentuk, topik."""
    def kel(k):
        jam = int(k['terbit'].split()[-1].split('.')[0])
        return {'jam': 'pagi <11' if jam < 11 else 'siang 11-16' if jam < 16 else 'malam >=16',
                'panjang': '<=130' if k['panjang'] <= 130 else '131-190' if k['panjang'] <= 190 else '>190',
                'bentuk': 'tanya' if k['tanya'] else 'pernyataan', 'topik': 'bertopik' if k['topik'] else 'tanpa topik'}
    hasil = {}
    for k in kartu:
        if k['views'] is None or k['umur_jam'] < 24:
            continue
        for dim, g in kel(k).items():
            hasil.setdefault(dim, {}).setdefault(g, []).append(k['views'])
    return {dim: {g: {'n': len(v), 'median': statistics.median(v)} for g, v in sorted(gs.items())} for dim, gs in hasil.items()}


def buku(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM kaizen ORDER BY CASE status WHEN 'syarat' THEN 0 WHEN 'uji' THEN 1 "
                                          "WHEN 'dugaan' THEN 2 WHEN 'gugur' THEN 3 ELSE 4 END, id")]


def _kata(t):
    return {w for w in re.findall(r'[a-z0-9]{4,}', (t or '').lower())}


def mirip(a, b):
    x, y = _kata(a), _kata(b)
    return len(x & y) / max(len(x | y), 1)


def terapkan(conn, keluaran, peta, sekarang, a=None, matang=None):
    """Perbarui buku dari keluaran model. Status hanya bergeser bila bukti (id post nyata) cukup. -> daftar perubahan.
    `matang` = kode post berumur >= 24 jam: hanya post matang yang sah sebagai LAWAN (handover Sekar 19 Nov sore: salah kelas
    +2 jam, post bisa meledak belakangan). None = semua sah (tes lama)."""
    a = a or KAIZEN_BAWAAN
    kini = waktu.iso(sekarang)
    ubah = []

    def ke_id(xs, hanya_matang=False):
        return [peta[x] for x in (xs or []) if isinstance(x, str) and x in peta
                and (not hanya_matang or matang is None or x in matang)]
    entri = {r['id']: r for r in buku(conn)}
    for t in keluaran.get('tinjau') or []:
        try:
            r = entri.get(int(t.get('id')))
        except (TypeError, ValueError):
            continue
        if not r:
            continue
        bukti = sorted(set(json.loads(r['bukti'])) | set(ke_id(t.get('bukti'))))
        lawan = sorted(set(json.loads(r['lawan'])) | set(ke_id(t.get('lawan'), True)))
        lama, kep, catatan = r['status'], (t.get('keputusan') or 'tetap'), ''
        baru = lama
        if r['kunci'] and kep != 'tetap':
            catatan = '%s ditolak: ketetapan pemilik' % kep
        elif kep == 'naik':
            if lama == 'dugaan' and bukti:
                baru = 'uji'
            elif lama == 'uji' and len(bukti) >= a['syarat_min_bukti'] and 2 * len(lawan) < len(bukti):
                baru = 'syarat'
            elif lama in ('dugaan', 'uji'):
                catatan = 'naik ditolak: bukti %d (syarat butuh %d), lawan %d' % (len(bukti), a['syarat_min_bukti'], len(lawan))
        elif kep == 'turun':
            baru = {'syarat': 'uji', 'uji': 'dugaan'}.get(lama, lama)
        elif kep in ('gugur', 'dicatat'):
            if lama in ('gugur', 'dicatat'):
                pass
            elif len(lawan) >= a['gugur_min_lawan']:
                baru = kep
            else:
                catatan = '%s ditolak: lawan %d (butuh %d)' % (kep, len(lawan), a['gugur_min_lawan'])
        alasan = str(t.get('alasan') or '')[:200]
        if baru != lama or ke_id(t.get('bukti')) or ke_id(t.get('lawan'), True) or catatan:
            riwayat = (r['riwayat'] + '\n%s %s->%s %s%s' % (kini[:16], lama, baru, alasan, ' [%s]' % catatan if catatan else '')).strip()
            conn.execute('UPDATE kaizen SET status = ?, bukti = ?, lawan = ?, diubah = ?, riwayat = ? WHERE id = ?',
                         (baru, json.dumps(bukti), json.dumps(lawan), kini, riwayat[-4000:], r['id']))
        if baru != lama:
            ubah.append({'id': r['id'], 'teks': r['teks'], 'dari': lama, 'ke': baru, 'alasan': alasan})
    for b in (keluaran.get('baru') or [])[:a['baru_maks']]:
        teks = str(b.get('teks') or '').strip()[:400]
        jenis = b.get('jenis') if b.get('jenis') in ('aturan', 'larangan') else None
        induk = b.get('induk') if b.get('induk') in INDUK else 'E'
        bukti, lawan = ke_id(b.get('bukti')), ke_id(b.get('lawan'), True)
        if not teks or not jenis or not (bukti or lawan):
            continue                                   # poin baru wajib berbukti post nyata (Sekar: wajib berinduk & diuji)
        dobel = next((r for r in entri.values() if r['jenis'] == jenis and mirip(r['teks'], teks) >= 0.5), None)
        if dobel:                                      # mirip poin lama: tambah bukti ke poin lama, bukan poin baru
            conn.execute('UPDATE kaizen SET bukti = ?, diubah = ? WHERE id = ?',
                         (json.dumps(sorted(set(json.loads(dobel['bukti'])) | set(bukti))), kini, dobel['id']))
            continue
        c = conn.execute('INSERT INTO kaizen (jenis, induk, teks, status, sumber, bukti, lawan, dibuat, diubah, riwayat) '
                         "VALUES (?, ?, ?, 'dugaan', 'evaluasi', ?, ?, ?, ?, ?)",
                         (jenis, induk, teks, json.dumps(bukti), json.dumps(lawan), kini, kini,
                          '%s baru: %s' % (kini[:16], str(b.get('alasan') or '')[:200])))
        ubah.append({'id': c.lastrowid, 'teks': teks, 'dari': None, 'ke': 'dugaan', 'alasan': str(b.get('alasan') or '')[:200]})
        entri[c.lastrowid] = dict(conn.execute('SELECT * FROM kaizen WHERE id = ?', (c.lastrowid,)).fetchone())
    conn.commit()
    return ubah


def teks_buku(daftar, untuk='penulis', istirahat=()):
    def b(r):
        return '- [%s #%d · %s] %s' % (r['status'].upper(), r['id'], NAMA_INDUK.get(r['induk'], r['induk']), r['teks'])
    keluar = []
    for judul, f in (('SYARAT (wajib, terbukti dengan bukti post)', lambda r: r['status'] == 'syarat' and r['jenis'] == 'aturan'),
                     ('SEDANG DIUJI (utamakan)', lambda r: r['status'] == 'uji' and r['jenis'] == 'aturan'),
                     ('DUGAAN (minimal satu draf tiap slot mencobanya sampai terbukti atau gugur)',
                      lambda r: r['status'] == 'dugaan' and r['jenis'] == 'aturan'),
                     ('JANGAN DIULANG (larangan, atau sudah dicoba dan terbukti merugikan)',
                      lambda r: (r['jenis'] == 'larangan' and r['status'] in ('syarat', 'uji', 'dugaan')) or r['status'] == 'gugur')):
        isi = [b(r) for r in daftar if f(r) and r['id'] not in istirahat]
        if isi:
            keluar += [judul + ':'] + isi
    tidur = [r for r in daftar if r['id'] in istirahat]
    if tidur:
        keluar += ['SEDANG DIISTIRAHATKAN (drafnya terus ditolak sebagai pengulangan; JANGAN jadi cetakan slot ini): %s'
                   % ', '.join('#%d' % r['id'] for r in tidur)]
    return '\n'.join(keluar)


def _slot_gagal(conn, sekarang):
    from alat import pulih
    return pulih.ringkas(conn, sekarang)


def _jadwal_slot(sekarang, jadwal=None):
    """Jam post utama yang berlaku. 22 Nov evaluasi menyarankan slot 16.30 yang sudah tidak ada."""
    from alat import kirim
    return kirim.jadwal_aktif(jadwal or kirim.muat_jadwal(), sekarang).get('slot')


def jalankan(conn, otak=None, sekarang=None, jalur=JALUR_PELAJARAN, alasan='tinjau malam', fokus=None, jadwal=None):
    """Evaluasi kaizen: kartu + papan + buku -> model meninjau buku dengan bukti -> buku diperbarui (tidak di-reset).
    `fokus` = id post yang dibedah (+2/+24 jam)."""
    sekarang = sekarang or waktu.sekarang()
    a = aturan_kaizen(jadwal)
    siapkan_kaizen(conn, sekarang, jalur)
    otak = otak or buat_otak('berat', catat=pencatat_biaya(conn))
    with open(JALUR_PROMPT, encoding='utf-8') as f:
        sistem = f.read()
    kartu = kartu_post(conn, sekarang, a=a)
    peta = {k['kode']: k['id'] for k in kartu}
    papan = papan_breakout(conn, sekarang, a, kartu)
    diri = data_diri(conn, sekarang)
    balasan = sorted([x for x in diri if x['jenis'] == 'nimbrung' and x.get('views') is not None], key=lambda x: -x['views'])
    fk = next((k for k in kartu if k['id'] == fokus), None)
    pesan = {'alasan_evaluasi': alasan, 'papan_breakout': papan, 'post_dibedah': fk and fk['kode'],
             'kartu_post_utama': [{x: k[x] for x in k if x not in ('id',)} for k in kartu],
             'kelompok_median_views_24j': ringkas_kelompok(kartu),
             'buku_kaizen': [{'id': r['id'], 'jenis': r['jenis'], 'induk': r['induk'], 'status': r['status'],
                              'kunci_pemilik': bool(r['kunci']), 'teks': r['teks'],
                              'n_bukti': len(json.loads(r['bukti'])), 'n_lawan': len(json.loads(r['lawan']))} for r in buku(conn)],
             'balasan_akun_ini_teratas': [{'views': x['views'], 'suka': x['suka'], 'teks': x['teks'][:160]} for x in balasan[:6]],
             'pasar': data_pasar(conn, sekarang, n=8), 'slot_gagal': _slot_gagal(conn, sekarang),
             'jadwal_slot': _jadwal_slot(sekarang, jadwal)}
    d = ambil_json(otak.tanya(sistem, json.dumps(pesan, ensure_ascii=False, indent=1), keperluan='evaluasi')['teks'])
    if not isinstance(d, dict):
        raise ValueError('jawaban evaluasi bukan JSON objek')
    perubahan = terapkan(conn, d, peta, sekarang, a, matang={k['kode'] for k in kartu if k['umur_jam'] >= 24})
    if fk and isinstance(d.get('bedah'), dict):
        titik = 24 if fk['umur_jam'] >= 20 else 2
        conn.execute('INSERT OR REPLACE INTO bedah_post (post_id, titik, dibuat, kelas, isi) VALUES (?, ?, ?, ?, ?)',
                     (fk['id'], titik, waktu.iso(sekarang), fk['kelas'], json.dumps(d['bedah'], ensure_ascii=False)))
        conn.commit()
    lama = muat(jalur)
    hasil = {'dibuat': waktu.iso(sekarang), 'alasan': alasan, 'diagnosis': d.get('diagnosis') or lama.get('diagnosis'),
             'menang_sendiri': d.get('menang_sendiri') or [], 'bedah': d.get('bedah') if fk else None,
             'post_dibedah': fk and {x: fk[x] for x in ('kode', 'terbit', 'views', 'kelas', 'teks')},
             'papan': papan, 'perubahan': perubahan, 'langkah_berikut': d.get('langkah_berikut') or []}
    atas = next((x for x in diri if x.get('terbaik')), None)       # ditetapkan kode, bukan model
    hasil['post_terbaik'] = atas and {k: atas.get(k) for k in ('jam', 'views', 'views_1jam', 'median_post_lain', 'panjang',
                                                                'topik', 'janji', 'teks')}
    with open(jalur, 'w', encoding='utf-8') as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    return hasil


def muat(jalur=JALUR_PELAJARAN):
    try:
        with open(jalur, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def teks_penulis(p=None, conn=None):
    """Brief penulis dari BUKU KAIZEN (tidak di-reset) + bedah/post terbaik terakhir ('' bila belum ada apa pun)."""
    p = muat() if p is None else p
    baris, lama = [], []
    if conn is not None:
        try:
            siapkan_kaizen(conn)
            from alat import pulih, tulis
            lama =tulis.kiriman_lama(conn)                # daftar yang sama dengan gerbang pengulangan
            daftar = [r if r['kunci'] or r['jenis'] != 'aturan' else dict(r, teks=pulih.samarkan(r['teks'], lama)) for r in buku(conn)]
            isi = '\n'.join(x for x in (teks_buku(daftar, istirahat=pulih.istirahat(conn)), pulih.teks_frasa(conn), pulih.bahan_perbaikan(conn)) if x)
        except Exception:                                  # noqa: BLE001  (brief tetap jalan tanpa buku)
            isi = ''
        if isi:
            baris += ['BUKU KAIZEN akun ini (pelajaran yang disimpan dan diperbarui dengan bukti post, tidak pernah di-reset):', isi]
    pp = p.get('papan') or {}
    if pp:
        baris.append('Target: breakout (>= %s views) %s kali minggu ini; sudah %s, sisa %s hari.' % (
            int(pp.get('ambang_views') or 0), pp.get('target'), pp.get('breakout'), pp.get('sisa_hari')))
    for x in p.get('langkah_berikut') or []:
        if lama:
            x = pulih.samarkan(x, lama)
        baris.append('- LANGKAH BERIKUT dari evaluasi %s: %s' % ((p.get('dibuat') or '')[:16], x))
    if any('[frasa lama]' in b for b in baris):
        baris.append('[frasa lama] = kata yang sudah terpakai di kiriman lama: ambil alurnya, isi dengan kata dan kejadian baru.')
    t = p.get('post_terbaik')
    if t:
        baris += ['POST SENDIRI YANG PALING JALAN 7 hari ini (%s views; post lain median %s): terbit %s, %s karakter, topik %s:'
                  % (t.get('views'), t.get('median_post_lain'), t.get('jam'), t.get('panjang'), t.get('topik') or 'tanpa topik'),
                  '"%s"' % (t.get('teks') or '').replace('\n', ' / '),
                  'PALING BANYAK satu draf boleh memakai resep post itu, dengan ISI, PEMBUKA, dan PENUTUP baru (empat kata '
                  'berurutan yang sama dengan post lama langsung ditolak kode).']
        baris += ['- yang beda dari post itu: %s' % x for x in p.get('menang_sendiri') or []]
    # format lama (sebelum kaizen 18 Nov) tetap terbaca
    baris += ['- %s' % x for x in p.get('aturan_penulis') or []]
    baris += ['- COBA: %s' % x for x in p.get('coba') or []]
    baris += ['- HENTIKAN: %s' % x for x in p.get('hentikan') or []]
    return '\n'.join(baris)


def teks_wa(p):
    pp = p.get('papan') or {}
    baris = ['KAIZEN NICHO · %s' % (p.get('alasan') or 'evaluasi')]
    if pp:
        baris.append('breakout minggu ini (sejak Senin %s): %s/%s · sisa %s hari · ambang %s views · terbaik %s' % (
            pp.get('minggu_mulai'), pp.get('breakout'), pp.get('target'), pp.get('sisa_hari'), int(pp.get('ambang_views') or 0),
            ('%s views' % pp['terbaik']['views']) if pp.get('terbaik') else '-'))
    if pp.get('per_jam'):
        baris.append('median views per jam terbit (14 hari, n): ' + ' · '.join(
            '%s.xx %g (%d)' % (j, x['median'], x['n']) for j, x in pp['per_jam'].items()))
    pd = p.get('post_dibedah')
    if pd:
        baris.append('\nbedah post %s (%s views, %s): "%s"' % (pd.get('terbit'), pd.get('views'), pd.get('kelas'),
                                                            (pd.get('teks') or '')[:120].replace('\n', ' / ')))
        for lapis, isi in (p.get('bedah') or {}).items():
            baris.append('- %s: %s' % (lapis, str(isi)[:300]))
    if p.get('diagnosis'):
        baris.append('\n%s' % p['diagnosis'][:600])
    ub = p.get('perubahan') or []
    if ub:
        baris.append('\nperubahan buku kaizen:')
        for u in ub:
            baris.append('- #%s %s -> %s: %s%s' % (u['id'], u['dari'] or 'BARU', u['ke'].upper(), u['teks'][:140],
                                                   ' (%s)' % u['alasan'][:120] if u.get('alasan') else ''))
    else:
        baris.append('\nbuku kaizen: tidak ada status yang berubah (bukti belum cukup)')
    for x in p.get('langkah_berikut') or []:
        baris.append('-> berikutnya: %s' % x)
    t = p.get('post_terbaik')
    if t and not pd:
        baris.append('\npost sendiri paling jalan: %s views (post lain median %s), %s' % (t.get('views'), t.get('median_post_lain'), t.get('jam')))
    # format lama
    if p.get('coba') or p.get('hentikan'):
        baris.append('coba:\n%s\nhentikan:\n%s' % ('\n'.join('- %s' % x for x in p.get('coba') or []) or '-',
                                                   '\n'.join('- %s' % x for x in p.get('hentikan') or []) or '-'))
    return '\n'.join(baris)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog='python -m alat.evaluasi')
    ap.add_argument('perintah', nargs='?', default='jalan', choices=('jalan', 'buku', 'kartu'))
    arg = ap.parse_args(argv)
    conn = db.buka()
    siapkan_kaizen(conn)
    if arg.perintah == 'buku':
        for r in buku(conn):
            print('#%d [%s · %s · %s] %s\n   bukti %d, lawan %d%s' % (r['id'], r['status'].upper(), r['jenis'], r['induk'], r['teks'],
                                                                 len(json.loads(r['bukti'])), len(json.loads(r['lawan'])),
                                                                 ' · kunci pemilik' if r['kunci'] else ''))
        return
    if arg.perintah == 'kartu':
        a = aturan_kaizen()
        k = kartu_post(conn, a=a)
        print(json.dumps(papan_breakout(conn, a=a, kartu=k), ensure_ascii=False))
        for x in k:
            print(x['kode'], x['terbit'], x['kelas'], x['views'], '|', x['teks'][:70].replace('\n', ' / '))
        return
    try:
        p = jalankan(conn)
    except (OtakGagal, ValueError) as e:
        print('BERHENTI:', e)
        return
    print(teks_wa(p))


if __name__ == '__main__':
    main()
