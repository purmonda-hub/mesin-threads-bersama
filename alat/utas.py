"""Konteks MANUSIA tiap utas yang dinimbrungi (pemilik 27 Nov: "pelajari manusianya bukan algoritmanya ... data nimbrung post nya
apa, yg di quotes apa"; "pasang dong terapkan di lily juga").

Tabel `utas` di DB akun masing-masing (nicho.db / lily.db):
- tahap 'sebelum': ditulis saat nimbrung disusun (`tulis.jalankan_nimbrung`): utas, post yang dikutip, media, pemahaman konteks,
  komentar teratas (suara kerumunan) sebelum kita membalas;
- tahap '+3j' / '+24j': utas dibaca ulang sesudah balasan kita terbit: komentar teratas, suka & PERINGKAT balasan kita di antara
  komentar lain (pemenang nicho 27 Nov = komentar dengan suka terbanyak di utas yang meledak).
Dibaca sesi kaizen (salinan baca-saja) untuk belajar dari manusianya, bukan hanya dari views. Hanya membaca Threads.
"""
import json
import re

from alat import waktu

TITIK = (('+3j', 3, 24), ('+24j', 24, 72))       # (tahap, umur min jam, umur maks jam)
MAKS_PER_JALAN = 4                                # sedikit per jalan: tiap potret = satu halaman dibuka
N_KOMENTAR = 10
_URL = re.compile(r'https://[^\s"\']+/post/[A-Za-z0-9_-]+')


def siapkan(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS utas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts_url TEXT NOT NULL, post_id TEXT, tahap TEXT NOT NULL, dibaca TEXT NOT NULL,
        ts_akun TEXT, ts_teks TEXT, ts_media TEXT, kutipan TEXT, pemahaman TEXT, ts_suka INTEGER, ts_balasan INTEGER,
        ts_views INTEGER, komentar TEXT, jumlah_komentar INTEGER, kita_suka INTEGER, kita_peringkat INTEGER)''')


def _ringkas(c):
    return {'akun': c.get('akun'), 'suka': c.get('suka') or 0, 'balasan': c.get('balasan') or 0, 'teks': (c.get('teks') or '')[:240]}


def simpan(conn, ts_url, tahap, ts, komentar, pemahaman=None, post_id=None, kita=None, jumlah=None):
    """`ts` & `komentar` seperti keluaran `tulis.baca_ts`; `kita` = (suka, peringkat) balasan akun ini atau None."""
    siapkan(conn)
    ts = ts or {}
    conn.execute('INSERT INTO utas (ts_url, post_id, tahap, dibaca, ts_akun, ts_teks, ts_media, kutipan, pemahaman, ts_suka, ts_balasan, '
                 'ts_views, komentar, jumlah_komentar, kita_suka, kita_peringkat) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                 (ts_url, post_id, tahap, waktu.iso(waktu.sekarang()), ts.get('akun'), (ts.get('teks') or '')[:1500], ts.get('media'),
                  json.dumps(ts.get('kutipan'), ensure_ascii=False) if ts.get('kutipan') else None,
                  json.dumps(pemahaman, ensure_ascii=False) if isinstance(pemahaman, (dict, list)) else pemahaman,
                  ts.get('suka'), ts.get('balasan'), ts.get('views'),
                  json.dumps([_ringkas(c) for c in (komentar or [])[:N_KOMENTAR]], ensure_ascii=False),
                  len(komentar or []) if jumlah is None else jumlah, (kita or (None, None))[0], (kita or (None, None))[1]))
    conn.commit()


def url_ts(catatan):
    """URL utas yang dibalas, dari kolom catatan post nimbrung (nicho: 'mesin; balas <url>', Lily: JSON {"url": ...})."""
    m = _URL.search(catatan or '')
    return m.group(0) if m else None


def titik(conn, sekarang=None):
    """Nimbrung yang waktunya dipotret ulang: [(post_id, ts_url, tahap)] (maks MAKS_PER_JALAN, yang paling tua dulu)."""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    sudah = {(r[0], r[1]) for r in conn.execute('SELECT post_id, tahap FROM utas WHERE post_id IS NOT NULL')}
    keluar = []
    for pid, terbit, catatan in conn.execute("SELECT id, terbit, catatan FROM post WHERE jenis = 'nimbrung' AND terbit IS NOT NULL "
                                             "ORDER BY terbit"):
        u = url_ts(catatan)
        if not u:
            continue
        jam = (sekarang - waktu.urai(terbit)).total_seconds() / 3600
        for tahap, lo, hi in TITIK:
            if lo <= jam < hi and (pid, tahap) not in sudah:
                keluar.append((pid, u, tahap))
    return keluar[:MAKS_PER_JALAN]


def peringkat(balasan, akun, ts_akun=None):
    """Suka & peringkat balasan `akun` di antara komentar utas (urut suka; penulis utas tidak dihitung). -> (suka, peringkat) | None."""
    daftar = sorted([c for c in balasan if c.get('akun') != ts_akun], key=lambda c: -(c.get('suka') or 0))
    for i, c in enumerate(daftar, 1):
        if c.get('akun') == akun:
            return c.get('suka') or 0, i
    return None


def potret(conn, post_id, ts_url, tahap, akun, jalankan=None):
    """Baca ulang utas lalu simpan komentar teratas + posisi balasan kita. Galat baca diteruskan (pemanggil yang memutuskan)."""
    from alat import baca, tulis
    h = baca.baca(conn, 'post', ts_url, **({'jalankan': jalankan} if jalankan else {}))
    p = (h.get('post') or [{}])[0]
    if not p.get('utama'):
        raise ValueError('utas tidak terbaca: %s' % ts_url)
    sekarang = waktu.sekarang()
    ts = tulis._item_threads(p['utama'], sekarang)
    semua = [tulis._item_threads(x, sekarang) for x in p.get('balasan') or () if x.get('setelah_utama', True)]
    return simpan_potret(conn, post_id, ts_url, tahap, akun, ts, semua)


def simpan_potret(conn, post_id, ts_url, tahap, akun, ts, semua):
    """`semua` = komentar utas TERMASUK balasan akun ini (penulis utas boleh ikut; tidak dihitung). -> (suka, peringkat) | None."""
    kita = peringkat(semua, akun, ts.get('akun'))
    lain = sorted([c for c in semua if c.get('akun') not in (akun, ts.get('akun'))], key=lambda c: -(c.get('suka') or 0))
    simpan(conn, ts_url, tahap, ts, lain, post_id=post_id, kita=kita, jumlah=len(semua))
    return kita


def potret_titik(conn, akun, sekarang=None, jalankan=None):
    """Potret semua nimbrung yang jatuh tempo. Berhenti di galat pertama (mis. penunggu TAHAN). -> daftar ringkas."""
    from alat import baca
    hasil = []
    for pid, u, tahap in titik(conn, sekarang):
        try:
            kita = potret(conn, pid, u, tahap, akun, jalankan)
        except (baca.Berhenti, ValueError) as e:
            hasil.append((pid, tahap, 'gagal: %s' % str(e)[:80]))
            break
        hasil.append((pid, tahap, 'suka %s, peringkat %s' % kita if kita else 'balasan kita tidak tampil'))
    return hasil
