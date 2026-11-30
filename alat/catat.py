"""Pencatat post & angka nicho.thori + evaluasi objektif (Panduan Gemini KREANA §6).

Sumber angka tahap 0 = screenshot yang dikirim pemilik (dibaca Claude), nanti = Chrome di VPS.
Aturan evaluasi (sama dengan handover/Panduan, tidak boleh dilonggarkan tanpa data):
- +2 jam  : aturan arsip v2 (handover 8 Nov, U-AF-267). Balasan dihitung yang ASLI saja (bukan akun sendiri, bukan
            spam/link jualan). ARSIP bila (balasan asli <=1 DAN suka < median suka post orang lain yang terbit di jam
            yang sama) ATAU (0 suka setelah >=300 views); selain itu PERTAHANKAN. Catat angka dulu (U-AF-266).
            Bila radar belum punya >=3 post orang lain di jam itu: cadangan = views < median views post sendiri 7 hari.
- +24 jam : BREAKOUT = >=500 suka & >=50 balasan orang; BERHASIL = views >= median 7 hari & >=5 balasan orang;
            selain itu GAGAL.
Data `None` bukan bukti menang/kalah (Panduan §5): hasilnya KURANG DATA.

  python -m alat.catat impor data/awal/nicho_2026-11-07.json
  python -m alat.catat angka P5 --views 120 --suka 6 --balasan-orang 3 --bukti ss.jpg
  python -m alat.catat ringkas
"""
import argparse
import functools
import json
import os
import statistics
import sys

from alat import AKAR, db, waktu

KOLOM_POST = ('id', 'jenis', 'teks', 'teks_utuh', 'tag', 'target', 'target_teks', 'target_umur_menit',
              'target_balasan', 'terbit', 'terbit_perkiraan', 'slot', 'penulis', 'status', 'catatan', 'url')
KOLOM_ANGKA = ('dicatat', 'umur_menit', 'views', 'pemirsa', 'suka', 'balasan', 'balasan_orang', 'repost',
               'share', 'kunjungan_profil', 'pengikut_baru', 'sumber', 'bukti', 'catatan')

BREAKOUT_SUKA, BREAKOUT_BALASAN = 500, 50
BERHASIL_BALASAN = 5
ARSIP_VIEWS_TANPA_SUKA = 300
JENDELA_JAM_SAMA_MENIT, MIN_PEMBANDING = 60, 3
JENDELA_2JAM_MENIT = 240           # aturan +2j hanya dinilai di menit 120-239


@functools.lru_cache(maxsize=1)
def _akun_sendiri():
    try:
        with open(os.path.join(AKAR, 'konfig', 'profil.json'), encoding='utf-8') as f:
            return json.load(f).get('akun')
    except (OSError, ValueError):
        return None


def simpan_post(conn, data):
    isi = {k: data.get(k) for k in KOLOM_POST if k in data}
    isi.setdefault('teks_utuh', 1)
    isi.setdefault('terbit_perkiraan', 0)
    kolom = ', '.join(isi)
    tanda = ', '.join('?' for _ in isi)
    ubah = ', '.join('%s = excluded.%s' % (k, k) for k in isi if k != 'id')
    conn.execute('INSERT INTO post (%s) VALUES (%s) ON CONFLICT(id) DO UPDATE SET %s' % (kolom, tanda, ubah),
                 tuple(isi.values()))


def simpan_angka(conn, post_id, data):
    """Tambah satu catatan angka. Catatan kembar (post, waktu, sumber sama) diabaikan. -> True bila baru."""
    isi = {k: data.get(k) for k in KOLOM_ANGKA if k in data}
    isi.setdefault('dicatat', waktu.iso(waktu.sekarang()))
    isi.setdefault('sumber', 'manual')
    if isi.get('umur_menit') is None:
        terbit = conn.execute('SELECT terbit FROM post WHERE id = ?', (post_id,)).fetchone()
        if terbit and terbit['terbit']:
            isi['umur_menit'] = waktu.selisih_menit(terbit['terbit'], isi['dicatat'])
    kolom = ', '.join(('post_id',) + tuple(isi))
    tanda = ', '.join('?' for _ in range(len(isi) + 1))
    cur = conn.execute('INSERT OR IGNORE INTO angka (%s) VALUES (%s)' % (kolom, tanda), (post_id,) + tuple(isi.values()))
    return cur.rowcount == 1


def impor(conn, isi):
    """Impor berkas data awal (lihat data/awal/*.json). Aman diulang (idempoten)."""
    n_post = n_angka = 0
    for a in isi.get('akun', []):
        conn.execute('INSERT OR IGNORE INTO akun_angka (dicatat, pengikut, sumber, bukti) VALUES (?, ?, ?, ?)',
                     (a['dicatat'], a.get('pengikut'), a.get('sumber', 'manual'), a.get('bukti')))
    for p in isi.get('post', []):
        simpan_post(conn, p)
        n_post += 1
        for a in p.get('angka', []):
            n_angka += simpan_angka(conn, p['id'], a)
    conn.commit()
    return n_post, n_angka


def angka_terakhir(conn, post_id):
    """Gabungan angka terbaru per kolom (catatan baru boleh hanya sebagian kolom, mis. dari notifikasi)."""
    baris = conn.execute('SELECT * FROM angka WHERE post_id = ? ORDER BY dicatat', (post_id,)).fetchall()
    hasil = {}
    for b in baris:
        for k in ('views', 'pemirsa', 'suka', 'balasan', 'balasan_orang', 'repost', 'share', 'kunjungan_profil',
                  'pengikut_baru', 'umur_menit', 'dicatat'):
            if b[k] is not None:
                hasil[k] = b[k]
    return hasil


def median_views(conn, acuan=None, hari=7, kecuali=None):
    """Median views post sendiri (jenis 'post') yang terbit dalam `hari` hari sebelum `acuan`."""
    acuan = waktu.urai(acuan) if isinstance(acuan, str) else (acuan or waktu.sekarang())
    nilai = []
    for p in conn.execute("SELECT id, terbit FROM post WHERE jenis = 'post' AND terbit IS NOT NULL"):
        if p['id'] == kecuali:
            continue
        umur = (acuan - waktu.urai(p['terbit'])).total_seconds() / 86400
        if 0 <= umur <= hari:
            v = angka_terakhir(conn, p['id']).get('views')
            if v is not None:
                nilai.append(v)
    return statistics.median(nilai) if nilai else None


def median_suka_orang(conn, terbit, akun=None, jendela=JENDELA_JAM_SAMA_MENIT):
    """Median suka post orang lain di radar (snapshot terbaru) yang terbit +-`jendela` menit dari `terbit`.
    None bila pembanding < MIN_PEMBANDING."""
    t = waktu.urai(terbit) if isinstance(terbit, str) else terbit
    nilai = []
    for r in conn.execute('SELECT url, akun, terbit, suka, MAX(diambil) AS diambil FROM radar GROUP BY url'):
        if not r['terbit'] or r['suka'] is None or (akun and r['akun'] == akun):
            continue
        if abs((waktu.urai(r['terbit']) - t).total_seconds()) <= jendela * 60:
            nilai.append(r['suka'])
    return statistics.median(nilai) if len(nilai) >= MIN_PEMBANDING else None


def nilai_2jam(angka, median_suka=None, median_views=None):
    """Aturan arsip v2. -> 'ARSIP' | 'PERTAHANKAN' | 'KURANG DATA'."""
    views, suka = angka.get('views'), angka.get('suka')
    if views is not None and views >= ARSIP_VIEWS_TANPA_SUKA and suka == 0:
        return 'ARSIP'
    asli = angka.get('balasan_orang') or 0
    if asli > 1:
        return 'PERTAHANKAN'
    if median_suka is not None and suka is not None:
        return 'ARSIP' if suka < median_suka else 'PERTAHANKAN'
    if views is None or median_views is None:            # cadangan: belum ada pembanding jam yang sama
        return 'KURANG DATA'
    return 'ARSIP' if views < median_views else 'PERTAHANKAN'


def nilai_1jam(angka):
    """Aturan pemilik 8 Nov: 1 jam tanpa views/suka/balasan -> ARSIP. Views 'tidak terbaca' dianggap 0 hanya bila suka
    dan balasan juga 0 (insight Threads menulis '—' dan 0 pemirsa untuk post yang tidak disebar)."""
    if angka.get('suka') is None:
        return 'KURANG DATA'
    if angka['suka'] == 0 and (angka.get('balasan_orang') or 0) == 0 and not angka.get('views'):
        return 'ARSIP'
    return 'PERTAHANKAN'


def nilai_24jam(angka, median):
    """-> 'BREAKOUT' | 'BERHASIL' | 'GAGAL' | 'KURANG DATA'."""
    suka, orang, views = angka.get('suka') or 0, angka.get('balasan_orang') or 0, angka.get('views')
    if suka >= BREAKOUT_SUKA and orang >= BREAKOUT_BALASAN:
        return 'BREAKOUT'
    if angka.get('balasan_orang') is not None and orang < BERHASIL_BALASAN:
        return 'GAGAL'                     # syarat balasan saja sudah tidak terpenuhi, views/median tak menentukan
    if views is None or median is None:
        return 'KURANG DATA'
    return 'BERHASIL' if views >= median and orang >= BERHASIL_BALASAN else 'GAGAL'


def evaluasi(conn, post_id):
    p = conn.execute('SELECT * FROM post WHERE id = ?', (post_id,)).fetchone()
    a = angka_terakhir(conn, post_id)
    if p['jenis'] != 'post':
        return a, None, '-'
    med = median_views(conn, acuan=p['terbit'], kecuali=post_id)
    umur = a.get('umur_menit')
    if umur is None:
        return a, med, 'KURANG DATA'
    if umur >= 24 * 60:
        return a, med, '+24j ' + nilai_24jam(a, med)
    # Tiap aturan hanya berlaku di jendelanya (8 Nov: aturan +2j sempat diterapkan mundur ke post berumur 20 jam karena
    # data pembanding baru masuk, sehingga post diarsip sebelum penilaian +24 jam yang diminta pemilik).
    if 60 <= umur < 120:
        return a, med, '+1j ' + nilai_1jam(a)
    if 120 <= umur < JENDELA_2JAM_MENIT:
        return a, med, '+2j ' + nilai_2jam(a, median_suka_orang(conn, p['terbit'], _akun_sendiri()), med)
    if umur >= JENDELA_2JAM_MENIT:
        return a, med, 'MENUNGGU +24J'
    return a, med, 'BELUM 1 JAM'


def ringkas(conn, keluar=sys.stdout):
    baris = conn.execute('SELECT * FROM post ORDER BY terbit').fetchall()
    keluar.write('%-4s %-8s %-16s %6s %5s %5s %6s  %-18s %s\n' % (
        'id', 'jenis', 'terbit', 'views', 'suka', 'bls', 'umur', 'evaluasi', 'teks'))
    for p in baris:
        a, med, hasil = evaluasi(conn, p['id'])
        umur = a.get('umur_menit')
        keluar.write('%-4s %-8s %-16s %6s %5s %5s %6s  %-18s %s\n' % (
            p['id'], p['jenis'], (p['terbit'] or '?')[:16] + ('~' if p['terbit_perkiraan'] else ''),
            a.get('views', '-'), a.get('suka', '-'), a.get('balasan_orang', '-'),
            '%dj' % (umur // 60) if umur is not None else '-', hasil, p['teks'][:48].replace('\n', ' ')))
    akun = conn.execute('SELECT * FROM akun_angka ORDER BY dicatat DESC LIMIT 1').fetchone()
    med = median_views(conn)
    keluar.write('\nmedian views 7 hari: %s · pengikut terakhir: %s\n' % (
        med if med is not None else '-', '%s (%s)' % (akun['pengikut'], akun['dicatat']) if akun else '-'))


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.catat', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='perintah', required=True)
    s = sub.add_parser('impor', help='impor berkas data awal JSON')
    s.add_argument('berkas')
    s = sub.add_parser('angka', help='tambah satu catatan angka untuk post')
    s.add_argument('post_id')
    for k in ('views', 'pemirsa', 'suka', 'balasan', 'balasan-orang', 'repost', 'share', 'kunjungan-profil',
              'pengikut-baru', 'umur-menit'):
        s.add_argument('--' + k, type=int)
    s.add_argument('--dicatat', help='ISO 8601, bawaan sekarang (WIB)')
    s.add_argument('--sumber', default='screenshot')
    s.add_argument('--bukti')
    s.add_argument('--catatan')
    sub.add_parser('ringkas', help='tabel post + angka terakhir + evaluasi')
    arg = ap.parse_args(argv)

    conn = db.buka()
    if arg.perintah == 'impor':
        with open(arg.berkas, encoding='utf-8') as f:
            n_post, n_angka = impor(conn, json.load(f))
        print('impor: %d post, %d catatan angka baru' % (n_post, n_angka))
    elif arg.perintah == 'angka':
        if not conn.execute('SELECT 1 FROM post WHERE id = ?', (arg.post_id,)).fetchone():
            sys.exit('post %s belum ada' % arg.post_id)
        data = {k.replace('-', '_'): v for k, v in vars(arg).items()
                if k not in ('perintah', 'post_id') and v is not None}
        baru = simpan_angka(conn, arg.post_id, data)
        conn.commit()
        print('angka %s %s' % (arg.post_id, 'dicatat' if baru else 'sudah ada (kembar, diabaikan)'))
    else:
        ringkas(conn)


if __name__ == '__main__':
    main()
