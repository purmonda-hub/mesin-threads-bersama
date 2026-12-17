"""Pemantau harian mesin (pemilik 10 Des: "nyalain QC dan pemantau mesin kaizen agar jalan ya").

Tiap pagi satu kabar WA: apakah kaizen semalam jalan, otak Claude masih login, radar & tren segar, nicho & Lily terkirim
sesuai jadwal, kartu nimbrung Lily dipakai, dan pengikut. Masalah ditandai "!!". Hanya membaca DB; tidak mengubah mesin.
5-7 Des otak Claude (claude2) kedaluwarsa dan kaizen gagal 2 malam tanpa ada yang menandai sebagai masalah mesin.
"""
import os
import sqlite3
from datetime import timedelta

from alat import anggaran, db, kabar, masa_uji, waktu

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
    k = n.execute("SELECT teks, dibuat FROM kabar WHERE (teks LIKE '%· SESI KAIZEN%' OR teks LIKE 'SESI KAIZEN%') "
                  "AND teks NOT LIKE '%PEMANTAU MESIN%' ORDER BY id DESC LIMIT 1").fetchone()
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
        try:      # 17 Des: nimbrung otomatis Lily tercatat di nimbrung.json saat terkirim; tabel post baru mengisinya 20-72 jam kemudian
            import json as _j, time as _t
            with open(os.path.join(os.path.dirname(LILY_DB), 'nimbrung.json'), encoding='utf-8') as f:
                nl = sum(1 for x in _j.load(f).get('kirim', []) if _t.time() - x.get('waktu', 0) < 86400)
        except (OSError, ValueError):
            pass
        h.append((pl < LILY_SLOT, 'Lily: %d/%d post, %d nimbrung terkirim (24 jam)' % (pl, LILY_SLOT, nl)))
        h.append((tl is None or tl > 30, 'Lily tren: %s' % ('belum pernah tersalin' if tl is None else 'terakhir %.0f jam lalu' % tl)))
    try:
        for u in masa_uji.ringkas_terbuka(n, {'nicho': n, **({'lily': l} if l is not None else {})}):
            h.append((False, 'masa uji %s (%s): %d/%d kiriman matang' % (u['area'], u['ubah'][:50], u['matang'], u['n'])))
    except sqlite3.Error:
        pass
    h += audit_juri(n, sekarang)
    for nama, c in (('nicho', n), ('Lily', l)):         # 17 Des QC di sumber: efisiensi = draf lolos juri / draf ditulis
        if c is None:
            continue
        try:
            r = c.execute("SELECT COUNT(*), SUM(lolos) FROM draf WHERE dibuat >= ?", (waktu.iso(sekarang - timedelta(days=1)),)).fetchone()
            r7 = c.execute("SELECT COUNT(*), SUM(lolos) FROM draf WHERE dibuat >= ? AND dibuat < ?",
                           (waktu.iso(sekarang - timedelta(days=8)), waktu.iso(sekarang - timedelta(days=1)))).fetchone()
        except sqlite3.Error:
            continue
        if r and r[0]:
            h.append((False, 'draf %s lolos juri 24 jam: %d/%d (%d%%; 7 hari sebelumnya %s%%)' % (
                nama, r[1] or 0, r[0], 100 * (r[1] or 0) // r[0], (100 * (r7[1] or 0) // r7[0]) if r7 and r7[0] else '-')))
    try:
        u, rp, tk = anggaran.ringkas()
        h.append((tk == 'habis', 'biaya Vertex 7 hari: Rp %dk dari %dk (%s)%s' % (rp / 1000, anggaran.BATAS_RP / 1000, tk,
                  ' -> Vertex berhenti, semua lewat Claude' if tk == 'habis' else ' -> Vertex hanya juri/foto/konteks' if tk == 'hemat' else '')))
    except Exception as e:                        # noqa: BLE001
        h.append((False, 'biaya Vertex tidak terbaca: %s' % str(e)[:80]))
    for nama, c in (('nicho', n), ('Lily', l)):
        if c is None:
            continue
        v = [x[0] for x in c.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL ORDER BY dicatat DESC LIMIT 400')]
        lama = _satu(c, 'SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat <= ? ORDER BY dicatat DESC LIMIT 1',
                     waktu.iso(sekarang - timedelta(days=7)))
        if v:
            h.append((False, 'pengikut %s: %d%s' % (nama, v[0], '' if lama is None else ' (%+d dalam 7 hari)' % (v[0] - lama))))
    return h


def _rho(a, b):
    def rk(v):
        u = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        for k, i in enumerate(u):
            r[i] = k
        return r
    ra, rb = rk(a), rk(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    d = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / d if d else 0.0


def audit_juri(n, sekarang=None, hari=30):
    """Kerangka 13 Des ("nilai suka dari AI tidak sah; penentu akhir manusia & angka pasar"): seberapa skor juri (peluang) menebak
    views 24 jam kiriman nicho 30 hari terakhir. Audit 17 Des: post rho 0,19 (n 44), nimbrung 0,11 (n 216). -> [(masalah, teks)]"""
    import json as _j
    sekarang = sekarang or waktu.sekarang()
    h = []
    for jenis in ('post', 'nimbrung'):
        rows = n.execute("SELECT d.skor, (SELECT MAX(views) FROM angka a WHERE a.post_id = p.id AND a.umur_menit >= 1440) FROM post p "
                         "JOIN draf d ON d.id = p.draf_id WHERE p.jenis = ? AND p.terbit >= ?",
                         (jenis, waktu.iso(sekarang - timedelta(days=hari)))).fetchall()
        x = []
        for s, v in rows:
            try:
                pe = (_j.loads(s or '{}') or {}).get('peluang')
            except ValueError:
                continue
            if isinstance(pe, (int, float)) and v is not None:
                x.append((pe, v))
        if len(x) < 10:
            continue
        r = _rho([a for a, _ in x], [b for _, b in x])
        h.append((False, 'juri %s: skor peluang vs views 24 jam rho %.2f (n %d, %d hari)%s' % (jenis, r, len(x), hari,
                  ' -> lemah, skor juri jangan dipakai sebagai alasan' if r < 0.2 else '')))
        # 17 Des: dua juri terpisah -> daya tebak tiap juri + kecocokan keduanya (kerangka: butir < 0,7 tidak andal)
        per = {}
        for s_, v in rows:
            try:
                pj = (_j.loads(s_ or '{}') or {}).get('per_juri') or {}
            except ValueError:
                continue
            if v is None or len(pj) < 2:
                continue
            for lab, sk in pj.items():
                if isinstance((sk or {}).get('peluang'), (int, float)):
                    per.setdefault(lab.split('/')[0], []).append((sk['peluang'], v))
        if len(per) >= 2 and min(len(v) for v in per.values()) >= 10:
            bagian = ['%s rho %.2f (n %d)' % (j, _rho([a for a, _ in v], [b for _, b in v]), len(v)) for j, v in sorted(per.items())]
            h.append((False, 'dua juri %s: %s' % (jenis, ' · '.join(bagian))))
    return h


def periode(n, l, hari, sekarang=None):
    """Laporan mingguan (Senin, hari=7) / bulanan (tgl 1, hari=30), kerangka riset pasar tahap 10: periode ini vs sebelumnya per akun,
    views kiriman berumur >= 24 jam (umur sama), pengikut, vonis masa uji. -> teks"""
    sekarang = sekarang or waktu.sekarang()
    a, b, c = (waktu.iso(sekarang - timedelta(days=k)) for k in (2 * hari + 1, hari + 1, 1))   # kiriman <1 hari belum matang
    def med(conn, jenis, dari, sampai):
        v = sorted(r[0] for r in conn.execute("SELECT (SELECT MAX(x.views) FROM angka x WHERE x.post_id = p.id AND x.umur_menit >= 1440) v "
                                              "FROM post p WHERE p.jenis = ? AND p.terbit >= ? AND p.terbit < ?", (jenis, dari, sampai)) if r[0] is not None)
        return ('%g' % v[len(v) // 2] if v else '-'), len(v)
    baris = ['LAPORAN %s (%s): %d hari terakhir vs %d hari sebelumnya, views umur >= 24 jam' % (
        'MINGGUAN' if hari == 7 else 'BULANAN', sekarang.strftime('%d/%m'), hari, hari)]
    for nama, conn in (('nicho', n), ('Lily', l)):
        if conn is None:
            continue
        for jenis in ('post', 'nimbrung'):
            m1, k1 = med(conn, jenis, b, c); m0, k0 = med(conn, jenis, a, b)
            baris.append('- %s %s: median %s (n %d) vs %s (n %d)' % (nama, jenis, m1, k1, m0, k0))
        p = [r[0] for r in conn.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat <= ? ORDER BY dicatat DESC LIMIT 1', (c,))]
        p0 = [r[0] for r in conn.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat <= ? ORDER BY dicatat DESC LIMIT 1', (b,))]
        if p:
            baris.append('- %s pengikut: %d%s' % (nama, p[0], ' (%+d)' % (p[0] - p0[0]) if p0 else ''))
    if n.execute("SELECT 1 FROM sqlite_master WHERE name = 'uji_kaizen'").fetchone():
        for area, st, ubah in n.execute("SELECT area, status, ubah FROM uji_kaizen WHERE vonis_pada >= ?", (b,)):
            baris.append('- masa uji %s: %s (%s)' % (area, st.upper(), (ubah or '')[:60]))
    try:
        u, rp, tk = anggaran.ringkas()
        baris.append('- biaya Vertex 7 hari: Rp %dk (batas %dk)' % (rp / 1000, anggaran.BATAS_RP / 1000))
    except Exception:                             # noqa: BLE001
        pass
    baris.append('Satu periode = arah, bukan vonis; sebab dibaca dari masa uji (satu hal diubah per area).')
    return '\n'.join(baris)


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
    kini = waktu.sekarang()
    for hari, syarat in ((7, kini.weekday() == 0), (30, kini.day == 1)):
        if syarat:
            r = periode(n, l, hari, kini)
            print(r)
            kabar.kabarkan(n, r, kunci='laporan-%d' % hari, jeda_ulang_jam=20)


if __name__ == '__main__':
    main()
