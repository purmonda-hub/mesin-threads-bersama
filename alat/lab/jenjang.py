"""Evaluasi berjenjang kiriman lab: angka tiap kiriman dicatat pada +1, +3, +6, +24 jam, lalu KEPUTUSAN dihitung ulang dan
langsung dipakai mesin (pemilik 14 Nov: "tiap 1 jam setelah posting, 3 jam dst, dan keputusan langsung diterapkan",
"keputusan dan perbaikan otomatis"). Jalan di dalam `pantau` (tiap 30 menit), tanpa model bahasa: hitungan saja.

Keputusan yang diterapkan otomatis (nimbrung): papan skor per EMBER PENGIKUT penulis utas, dari views balasan lab pada +3 jam
selama `hari` terakhir. Di ember yang terbukti sepi (n >= min_n dan median < views_sepi), balasan TANPA LINK (lengan C)
dibatasi `jatah_sepi_per_hari` per hari: balasan itu tidak dilihat orang dan tidak bisa diklik. Balasan ber-link TIDAK
dibatasi (klik sah pertama lab datang dari balasan ber-link 42 views ke orang yang memang meminta barangnya). Begitu data
ember itu membaik, batasnya lepas sendiri. Dasar 14 Nov (33 balasan berangka +3 jam): akun < 1.000 pengikut n=13 median 12
views, pengikut tak terbaca n=17 median 6, akun >= 10.000 n=2 median 300; pada 13 Nov 7 dari 9 balasan masuk ke akun
< 1.000 pengikut (median 41 pengikut) dan 2 dari 3 balasan lab tidak membawa link.

  python -m alat.lab.jenjang papan                  papan skor + keputusan sekarang
  python -m alat.lab.jenjang catat                  catat titik yang sudah lewat (yang biasa dikerjakan pantau)
  python -m alat.lab.jenjang isi-ulang <otomat.jsonl>   ciri kiriman lama dari log mesin (sekali, saat pertama dipasang)
"""
import argparse
import datetime as dt
import json
import statistics

from alat import waktu
from alat.lab import arsip as labarsip

TITIK = (1, 3, 6, 24)                              # jam sejak terkirim
JENDELA = {1: 2, 3: 4.5, 6: 9, 24: 36}             # bacaan PERTAMA di [titik, batas) jam yang dipakai; lewat batas = kosong
EMBER = ('besar', 'menengah', 'kecil', 'tak_terbaca')
NAMA_EMBER = {'besar': 'akun >= 10 rb pengikut', 'menengah': 'akun 1 rb-10 rb pengikut', 'kecil': 'akun < 1 rb pengikut',
              'tak_terbaca': 'pengikut tak terbaca'}
BAWAAN = {'hari': 14, 'titik_keputusan': 3, 'min_n': 6, 'views_sepi': 20, 'jatah_sepi_per_hari': 2}
KUNCI = 'lab_jenjang'

SKEMA = """
CREATE TABLE IF NOT EXISTS jenjang_lab (
    kirim_id  INTEGER NOT NULL,
    titik     INTEGER NOT NULL,            -- jam sejak terkirim (1, 3, 6, 24)
    dicatat   TEXT NOT NULL,
    views     INTEGER,                     -- NULL = tidak ada bacaan di jendela titik itu (mis. tengah malam)
    suka      INTEGER,
    balasan   INTEGER,
    PRIMARY KEY (kirim_id, titik)
);
CREATE TABLE IF NOT EXISTS ciri_lab (      -- keadaan utas saat lab masuk (nimbrung) / rubrik (post): bahan papan skor
    kirim_id   INTEGER PRIMARY KEY,
    ember      TEXT,
    pengikut   INTEGER,
    laju       REAL,
    umur       INTEGER,
    ts_suka    INTEGER,
    ts_balasan INTEGER,
    ts_views   INTEGER,
    rubrik     TEXT
);
"""


def siapkan(conn):
    conn.executescript(SKEMA)


def aturan(ko=None):
    return dict(BAWAAN, **{k: v for k, v in ((ko or {}).get('jenjang') or {}).items() if not k.startswith('_')})


def ember(pengikut):
    if pengikut is None:
        return 'tak_terbaca'
    return 'besar' if pengikut >= 10000 else 'menengah' if pengikut >= 1000 else 'kecil'


def simpan_ciri(conn, kirim_id, pengikut=None, laju=None, umur=None, ts_suka=None, ts_balasan=None, ts_views=None,
                rubrik=None, jenis='nimbrung'):
    siapkan(conn)
    conn.execute('INSERT OR REPLACE INTO ciri_lab (kirim_id, ember, pengikut, laju, umur, ts_suka, ts_balasan, ts_views, rubrik) '
                 'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                 (kirim_id, ember(pengikut) if jenis == 'nimbrung' else None, pengikut, laju, umur, ts_suka, ts_balasan,
                  ts_views, rubrik))
    conn.commit()


def _kiriman(conn, sekarang, hari):
    sejak = sekarang - dt.timedelta(days=hari)
    diarsip = labarsip.url_diarsip(conn)
    return [r for r in conn.execute("SELECT * FROM kirim_lab WHERE uji = 0 AND status = 'terkirim' AND url_hasil IS NOT NULL "
                                    "AND jenis IN ('post', 'nimbrung') ORDER BY waktu")
            if waktu.urai(r['waktu']) >= sejak and not labarsip.tersembunyi(r, diarsip)]


def _bacaan(conn, r):
    """[(jam sejak terkirim, views, suka, balasan)] dari halaman kiriman itu (hanya bacaan yang memuat views), urut waktu."""
    t0 = waktu.urai(r['waktu'])
    return [((waktu.urai(a['waktu']) - t0).total_seconds() / 3600, a['views'], a['suka'], a['balasan'])
            for a in conn.execute('SELECT waktu, views, suka, balasan FROM angka_lab WHERE url = ? AND views IS NOT NULL '
                                  'ORDER BY waktu', (r['url_hasil'],))]


def _tercatat(conn):
    return {(r['kirim_id'], r['titik']) for r in conn.execute('SELECT kirim_id, titik FROM jenjang_lab')}


def jatuh_tempo(conn, sekarang, hari=3):
    """URL kiriman yang sedang berada di jendela sebuah titik dan belum punya catatannya: dibaca pantau lebih dulu."""
    siapkan(conn)
    ada, keluar = _tercatat(conn), []
    for r in _kiriman(conn, sekarang, hari):
        umur = (sekarang - waktu.urai(r['waktu'])).total_seconds() / 3600
        tunggu = [t for t in TITIK if (r['id'], t) not in ada and t <= umur < JENDELA[t]]
        if tunggu and not any(t <= j < JENDELA[t] for t in tunggu for j, *_ in _bacaan(conn, r)):
            keluar.append((umur - tunggu[0], r['url_hasil']))
    return [u for _, u in sorted(keluar, reverse=True)]


def catat(conn, sekarang, hari=3):
    """Catat titik yang sudah punya bacaan (atau sudah lewat jendelanya). -> [{'kirim_id', 'jenis', 'titik', 'views'}] baru."""
    siapkan(conn)
    ada, baru = _tercatat(conn), []
    for r in _kiriman(conn, sekarang, hari):
        umur = (sekarang - waktu.urai(r['waktu'])).total_seconds() / 3600
        deret = None
        for t in TITIK:
            if (r['id'], t) in ada or umur < t:
                continue
            deret = _bacaan(conn, r) if deret is None else deret
            b = next((x for x in deret if t <= x[0] < JENDELA[t]), None)
            if b is None and umur < JENDELA[t]:
                continue                                   # jendela masih terbuka: tunggu bacaan pantau berikutnya
            conn.execute('INSERT OR IGNORE INTO jenjang_lab (kirim_id, titik, dicatat, views, suka, balasan) VALUES (?, ?, ?, ?, ?, ?)',
                         (r['id'], t, waktu.iso(sekarang), b[1] if b else None, b[2] if b else None, b[3] if b else None))
            baru.append({'kirim_id': r['id'], 'jenis': r['jenis'], 'titik': t, 'views': b[1] if b else None})
    conn.commit()
    return baru


def papan(conn, sekarang, a=None):
    """Papan skor nimbrung per ember pengikut: views balasan lab pada titik keputusan, `hari` terakhir.
    -> {'semua': {...}, 'ember': {nama: {'n', 'median', 'maks'}}}"""
    siapkan(conn)
    a = a or BAWAAN
    sejak = waktu.iso(sekarang - dt.timedelta(days=a['hari']))
    per = {e: [] for e in EMBER}
    for r in conn.execute("SELECT j.views, c.ember FROM jenjang_lab j JOIN kirim_lab k ON k.id = j.kirim_id "
                          "LEFT JOIN ciri_lab c ON c.kirim_id = j.kirim_id WHERE j.titik = ? AND j.views IS NOT NULL "
                          "AND k.jenis = 'nimbrung' AND k.waktu >= ?", (a['titik_keputusan'], sejak)):
        per[r['ember'] or 'tak_terbaca'].append(r['views'])

    def ringkas(v):
        return {'n': len(v), 'median': statistics.median(v) if v else None, 'maks': max(v) if v else None}
    return {'semua': ringkas([x for v in per.values() for x in v]), 'ember': {e: ringkas(v) for e, v in per.items()}}


def keputusan(p, a=None):
    """-> {ember: 'batasi' | 'biasa'}. 'batasi' = balasan tanpa link ke ember itu dijatah; butuh n >= min_n."""
    a = a or BAWAAN
    return {e: 'batasi' if p['ember'][e]['n'] >= a['min_n'] and p['ember'][e]['median'] < a['views_sepi'] else 'biasa'
            for e in EMBER}


def teks_papan(p, k, a=None):
    a = a or BAWAAN
    baris = ['papan nimbrung (views balasan pada +%d jam, %d hari; n=%d, median %s):' % (
        a['titik_keputusan'], a['hari'], p['semua']['n'], _fmt(p['semua']['median']))]
    for e in EMBER:
        d = p['ember'][e]
        if not d['n']:
            baris.append('- %s: belum ada data -> biasa' % NAMA_EMBER[e])
            continue
        putus = {'batasi': 'balasan TANPA LINK dibatasi %d/hari (median < %d)' % (a['jatah_sepi_per_hari'], a['views_sepi']),
                 'biasa': 'biasa' + ('' if d['n'] >= a['min_n'] else ' (data belum cukup, butuh %d)' % a['min_n'])}[k[e]]
        baris.append('- %s: %d balasan, median %s, tertinggi %s -> %s' % (NAMA_EMBER[e], d['n'], _fmt(d['median']), d['maks'], putus))
    return '\n'.join(baris)


def _fmt(x):
    return '-' if x is None else ('%g' % x)


def _keadaan(conn, nilai=...):
    if nilai is ...:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI,)).fetchone()
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (KUNCI, json.dumps(nilai)))
    conn.commit()


def perbarui(conn, sekarang, a=None, kabar_fn=None):
    """Catat titik baru, hitung ulang papan & keputusan, simpan; keputusan yang BERUBAH dikabarkan. -> ringkasan."""
    a = a or BAWAAN
    baru = catat(conn, sekarang)
    p = papan(conn, sekarang, a)
    k = keputusan(p, a)
    lama = (_keadaan(conn) or {}).get('keputusan') or {}
    berubah = {e: (lama.get(e, 'biasa'), k[e]) for e in EMBER if lama.get(e, 'biasa') != k[e]}
    _keadaan(conn, {'waktu': waktu.iso(sekarang), 'keputusan': k, 'papan': p, 'aturan': a})
    if berubah and kabar_fn:
        kabar_fn('KEPUTUSAN OTOMATIS LAB (berlaku mulai nimbrung berikutnya)\n%s\n%s' % (
            '\n'.join('- %s: %s -> %s' % (NAMA_EMBER[e], x, y) for e, (x, y) in berubah.items()), teks_papan(p, k, a)))
    return {'titik_baru': len(baru), 'keputusan': k, 'berubah': {e: list(v) for e, v in berubah.items()}}


def gerbang(conn, sekarang, a=None):
    """Untuk nimbrung: ember yang dibatasi + sisa jatah balasan tanpa link ke ember itu hari ini.
    -> {'batasi': set, 'sisa': int}"""
    siapkan(conn)
    a = a or BAWAAN
    batasi = {e for e, v in ((_keadaan(conn) or {}).get('keputusan') or {}).items() if v == 'batasi'}
    if not batasi:
        return {'batasi': set(), 'sisa': 0}
    hari_ini = sekarang.astimezone(waktu.WIB).date()
    pakai = sum(1 for r in conn.execute("SELECT k.waktu, c.ember FROM kirim_lab k LEFT JOIN ciri_lab c ON c.kirim_id = k.id "
                                        "WHERE k.jenis = 'nimbrung' AND k.uji = 0 AND k.status = 'terkirim' AND k.lengan = 'C'")
                if waktu.urai(r['waktu']).astimezone(waktu.WIB).date() == hari_ini and (r['ember'] or 'tak_terbaca') in batasi)
    return {'batasi': batasi, 'sisa': max(0, a['jatah_sepi_per_hari'] - pakai)}


def per_kiriman(conn, ids):
    """{kirim_id: {'views_1j', 'views_3j', ...}} untuk laporan evaluasi."""
    siapkan(conn)
    keluar = {}
    for r in conn.execute('SELECT kirim_id, titik, views FROM jenjang_lab'):
        if r['kirim_id'] in ids and r['views'] is not None:
            keluar.setdefault(r['kirim_id'], {})['views_%dj' % r['titik']] = r['views']
    return keluar


def isi_ulang(conn, jalur):
    """Ciri nimbrung lama dari log mesin (otomat.jsonl): hanya kiriman yang belum punya baris ciri. -> jumlah."""
    siapkan(conn)
    ada = {r[0] for r in conn.execute('SELECT kirim_id FROM ciri_lab')}
    sah = {r[0] for r in conn.execute("SELECT id FROM kirim_lab WHERE jenis = 'nimbrung' AND uji = 0 AND status = 'terkirim'")}
    temu = {}

    def cari(o):
        if isinstance(o, dict):
            if o.get('status') == 'terkirim' and o.get('id') in sah and 'laju_ts' in o:
                temu[o['id']] = o
            for v in o.values():
                cari(v)
    with open(jalur, encoding='utf-8') as f:
        for b in f:
            try:
                cari(json.loads(b))
            except ValueError:
                continue
    n = 0
    for i, o in temu.items():
        if i not in ada:
            simpan_ciri(conn, i, o.get('pengikut_ts'), o.get('laju_ts'), o.get('umur_target_menit'), o.get('ts_suka'),
                        o.get('ts_balasan'), o.get('ts_views'))
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('papan', 'catat', 'isi-ulang'))
    ap.add_argument('berkas', nargs='?')
    ap.add_argument('--hari', type=int, default=3)
    arg = ap.parse_args(argv)
    from alat.lab import otomat            # impor di sini: otomat sendiri mengimpor modul ini
    conn = otomat.buka()
    sekarang = waktu.sekarang()
    a = aturan(otomat.konfig_otomat())
    if arg.mode == 'isi-ulang':
        print('ciri diisi:', isi_ulang(conn, arg.berkas))
    if arg.mode in ('catat', 'isi-ulang'):
        print('titik dicatat:', len(catat(conn, sekarang, hari=arg.hari)))
    p = papan(conn, sekarang, a)
    print(teks_papan(p, keputusan(p, a), a))


if __name__ == '__main__':
    main()
