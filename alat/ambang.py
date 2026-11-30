"""Ambang skor POST yang boleh terkirim saat pemilik diam, menyesuaikan diri dengan data (kaizen angka).

Pemilik 21 Nov: "kalau ragu mending stop" (ambang awal peluang >= 7, `usulan.PELUANG_MIN_DIAM_POST`) lalu "untuk kaizen
perbaikannya otomatis terpasang kan? jadi misal nanti skor 7 aturannya berubah ya otomatis juga".

Tiap tinjau malam (`otomat.laporan_malam`) `kalibrasi()` membandingkan views akhir post matang (>= 24 jam, 28 hari terakhir)
per skor peluang draf-nya:
- NAIK 1 bila post yang skornya tepat di ambang [t, t+1) median views-nya <= separuh post yang skornya >= t+1;
- TURUN 1 bila post di bawah ambang (< t; terkirim karena dipilih pemilik atau sebelum aturan ini) median views-nya >= 80%
  post yang skornya >= t.
Pengaman: tiap kelompok minimal 5 post, ambang hanya 6..8 (6 = batas lolos gerbang; > 8 = hampir tidak pernah posting),
paling sering 1 perubahan per 7 hari, tiap perubahan dikabarkan ke WA beserta angkanya. Pilihan pemilik tidak terpengaruh.
"""
import json
import statistics

from alat import waktu

KUNCI = 'ambang_diam_post'
AWAL = 7.0
BAWAH, ATAS = 6.0, 8.0
N_MIN = 5
UMUR_JAM = 24
JENDELA_HARI = 28
JEDA_HARI = 7
RASIO_NAIK = 0.5
RASIO_TURUN = 0.8


def _keadaan(conn):
    r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI,)).fetchone()
    return json.loads(r['nilai']) if r else None


def berlaku(conn):
    """Ambang yang sedang berlaku (keadaan DB; belum pernah dikalibrasi = AWAL)."""
    k = _keadaan(conn)
    try:
        return float(k['nilai']) if k else AWAL
    except (TypeError, ValueError, KeyError):
        return AWAL


def data(conn, sekarang):
    """[(peluang, views_akhir)] post utama matang dalam jendela, yang tersambung ke skor draf-nya."""
    hasil = []
    for r in conn.execute("SELECT p.id, p.terbit, d.skor FROM post p JOIN draf d ON d.id = p.draf_id "
                          "WHERE p.jenis = 'post' AND p.status IN ('tayang', 'arsip') AND p.terbit IS NOT NULL"):
        umur = (sekarang - waktu.urai(r['terbit'])).total_seconds() / 3600
        if umur < UMUR_JAM or umur > JENDELA_HARI * 24:
            continue
        try:
            peluang = float(json.loads(r['skor'] or '{}').get('peluang'))
        except (TypeError, ValueError, AttributeError):
            continue
        v = conn.execute('SELECT MAX(views) FROM angka WHERE post_id = ?', (r['id'],)).fetchone()[0]
        if v is not None:
            hasil.append((peluang, v))
    return hasil


def _ringkas(xs):
    return {'n': len(xs), 'median': statistics.median(xs) if xs else None}


def kalibrasi(conn, sekarang=None, terapkan=True):
    """-> {'lama', 'baru', 'berubah', 'alasan', 'kelompok'}. Menyimpan ambang baru bila berubah dan `terapkan`."""
    sekarang = sekarang or waktu.sekarang()
    k = _keadaan(conn) or {}
    t = berlaku(conn)
    d = data(conn, sekarang)
    tepat = [v for p, v in d if t <= p < t + 1]
    atas = [v for p, v in d if p >= t + 1]
    bawah = [v for p, v in d if p < t]
    sama_atas = [v for p, v in d if p >= t]
    kelompok = {'< %g' % t: _ringkas(bawah), '%g-%g' % (t, t + 1): _ringkas(tepat), '>= %g' % (t + 1): _ringkas(atas),
                '>= %g' % t: _ringkas(sama_atas)}
    hasil = {'lama': t, 'baru': t, 'berubah': False, 'kelompok': kelompok}
    if k.get('diubah') and (sekarang - waktu.urai(k['diubah'])).total_seconds() < JEDA_HARI * 86400:
        return dict(hasil, alasan='baru diubah %s; paling sering 1x per %d hari' % (k['diubah'][:10], JEDA_HARI))
    baru, alasan = t, None
    if t + 1 <= ATAS and len(tepat) >= N_MIN and len(atas) >= N_MIN and \
            statistics.median(tepat) <= RASIO_NAIK * statistics.median(atas):
        baru = t + 1
        alasan = 'post skor %g-%g median %s views (n=%d) <= separuh post skor >= %g (median %s, n=%d)' % (
            t, t + 1, statistics.median(tepat), len(tepat), t + 1, statistics.median(atas), len(atas))
    elif t - 1 >= BAWAH and len(bawah) >= N_MIN and len(sama_atas) >= N_MIN and \
            statistics.median(bawah) >= RASIO_TURUN * statistics.median(sama_atas):
        baru = t - 1
        alasan = 'post skor < %g median %s views (n=%d) >= 80%% post skor >= %g (median %s, n=%d)' % (
            t, statistics.median(bawah), len(bawah), t, statistics.median(sama_atas), len(sama_atas))
    if baru == t:
        return dict(hasil, alasan='tetap: bukti belum cukup untuk naik/turun (minimal %d post per kelompok)' % N_MIN)
    if terapkan:
        riwayat = (k.get('riwayat') or []) + [{'tanggal': waktu.iso(sekarang), 'dari': t, 'ke': baru, 'alasan': alasan}]
        conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                     (KUNCI, json.dumps({'nilai': baru, 'diubah': waktu.iso(sekarang), 'riwayat': riwayat[-20:]})))
        conn.commit()
    return dict(hasil, baru=baru, berubah=True, alasan=alasan)


def teks_wa(h):
    return ('KAIZEN ANGKA · ambang skor post yang terkirim saat kamu diam: %g -> %g\nalasan: %s\n'
            '(pilihanmu tetap terkirim apa pun skornya; ambang hanya 6-8, paling sering 1x/minggu)' % (
                h['lama'], h['baru'], h['alasan']))
