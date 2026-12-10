"""Pemantau harian mesin (pemilik 10 Des: "nyalain QC dan pemantau mesin kaizen agar jalan ya").

Tiap pagi satu kabar WA: apakah kaizen semalam jalan, otak Claude masih login, radar & tren segar, nicho & Lily terkirim
sesuai jadwal, kartu nimbrung Lily dipakai, dan pengikut. Masalah ditandai "!!". Hanya membaca DB; tidak mengubah mesin.
5-7 Des otak Claude (claude2) kedaluwarsa dan kaizen gagal 2 malam tanpa ada yang menandai sebagai masalah mesin.
"""
import os
import sqlite3
from datetime import timedelta

from alat import db, kabar, waktu

LILY_DB = os.environ.get('LILY_DB', '/home/kerja/.config/threads-goresanlily/lily.db')
LILY_SLOT = 2           # persona/lily/harian.py BATAS_HARI (10 Des: 2 post/hari)
NICHO_SLOT = 2          # konfig nicho 13.00 & 20.30 (pemilik 20 Nov)


def _satu(conn, sql, *arg):
    try:
        r = conn.execute(sql, arg).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r else None


def _umur_jam(iso, sekarang):
    return None if not iso else (sekarang - waktu.urai(iso)).total_seconds() / 3600


def periksa(n, l, sekarang=None):
    """n = DB nicho, l = DB Lily (boleh None). -> [(masalah: bool, teks)]"""
    sekarang = sekarang or waktu.sekarang()
    lalu = waktu.iso(sekarang - timedelta(hours=24))
    h = []
    k = n.execute("SELECT teks, dibuat FROM kabar WHERE teks LIKE '%SESI KAIZEN%' ORDER BY id DESC LIMIT 1").fetchone()
    u = _umur_jam(k[1], sekarang) if k else None
    if u is None or u > 26:
        h.append((True, 'kaizen: tidak ada laporan sesi dalam 26 jam (timer mati atau sesi tidak jalan)'))
    else:
        t = k[0].split('·', 1)[-1].strip().split('\n')[0]
        h.append(('gagal' in t.lower(), 'kaizen semalam: ' + t[:110]))
    c2 = _satu(n, "SELECT COUNT(*) FROM biaya WHERE jalur = 'claude2' AND waktu >= ?", lalu) or 0
    vx = _satu(n, "SELECT COUNT(*) FROM biaya WHERE jalur = 'vertex' AND waktu >= ?", lalu) or 0
    if l is not None:
        c2 += _satu(l, "SELECT COUNT(*) FROM biaya WHERE jalur = 'claude2' AND waktu >= ?", lalu) or 0
    h.append((c2 == 0, 'otak: Claude %d panggilan, Vertex %d (24 jam)%s' % (c2, vx, ' -> Claude mati/login habis, perlu login ulang claude2' if c2 == 0 else '')))
    r = _umur_jam(_satu(n, 'SELECT MAX(diambil) FROM radar'), sekarang)
    t = _umur_jam(_satu(n, 'SELECT MAX(dihitung) FROM tren'), sekarang)
    nr = _satu(n, 'SELECT COUNT(*) FROM radar WHERE diambil >= ?', lalu) or 0
    h.append((r is None or r > 6 or t is None or t > 24,
              'radar viral: %d post/24 jam, terakhir %s jam lalu; tren terakhir %s jam lalu' % (nr, '-' if r is None else '%.0f' % r, '-' if t is None else '%.0f' % t)))
    pn = _satu(n, "SELECT COUNT(*) FROM post WHERE jenis = 'post' AND terbit >= ?", lalu) or 0
    nn = _satu(n, "SELECT COUNT(*) FROM post WHERE jenis = 'nimbrung' AND terbit >= ?", lalu) or 0
    h.append((pn == 0, 'nicho: %d post, %d nimbrung (24 jam)' % (pn, nn)))
    if l is not None:
        pl = _satu(l, "SELECT COUNT(*) FROM post WHERE jenis = 'post' AND terbit >= ?", lalu) or 0
        nl = _satu(l, "SELECT COUNT(*) FROM post WHERE jenis = 'nimbrung' AND terbit >= ?", lalu) or 0
        tl = _umur_jam(_satu(l, 'SELECT MAX(dihitung) FROM tren'), sekarang)
        h.append((pl < LILY_SLOT, 'Lily: %d/%d post, %d nimbrung terpasang (24 jam)' % (pl, LILY_SLOT, nl)))
        h.append((tl is None or tl > 30, 'Lily tren: %s' % ('belum pernah tersalin' if tl is None else 'terakhir %.0f jam lalu' % tl)))
    for nama, c in (('nicho', n), ('Lily', l)):
        if c is None:
            continue
        v = [x[0] for x in c.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL ORDER BY dicatat DESC LIMIT 400')]
        lama = _satu(c, 'SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat <= ? ORDER BY dicatat DESC LIMIT 1',
                     waktu.iso(sekarang - timedelta(days=7)))
        if v:
            h.append((False, 'pengikut %s: %d%s' % (nama, v[0], '' if lama is None else ' (%+d dalam 7 hari)' % (v[0] - lama))))
    return h


def teks(hasil):
    m = sum(1 for x in hasil if x[0])
    kepala = 'PEMANTAU MESIN: %s' % ('semua jalan' if not m else '%d masalah' % m)
    return kepala + '\n' + '\n'.join(('!! ' if x[0] else '- ') + x[1] for x in hasil)


def main():
    n = db.buka(os.environ['NICHO_DB'])
    l = sqlite3.connect('file:%s?mode=ro' % LILY_DB, uri=True) if os.path.exists(LILY_DB) else None
    t = teks(periksa(n, l))
    print(t)
    kabar.kabarkan(n, t, kunci='pemantau', jeda_ulang_jam=20)


if __name__ == '__main__':
    main()
