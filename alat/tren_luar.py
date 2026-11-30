"""Tren dari LUAR Threads: Google Trends Indonesia (RSS publik, tanpa login, tanpa kunci).

Handover 10 Nov (§1A titik patah 2, Panduan §4): radar yang hanya mencari kata kunci sendiri BUTA berita besar (di mesin
percontohan kata 'gibran' hanya 3x dari 3.169 post pada hari aksi). Pemilik 10 Nov malam: "jangan2 radar trend nya
ketinggalan". Di mesin ini tren besar memang tertangkap lewat beranda, tapi pencariannya hanya 25 kata kunci niche.

Yang dilakukan: tiap jalan radar, daftar pencarian yang sedang naik di Indonesia diambil (paling sering 1x per jam),
lalu SATU kata darinya didahulukan di pencarian Threads (bergilir, urut lalu lintas). Hasil pencariannya masuk tabel
`radar` seperti biasa; penentuan tren tetap oleh alat/tren.py (>= 3 akun). Gagal mengambil = dilewati diam-diam.

  python -m alat.tren_luar            cetak daftar sekarang
"""
import html
import json
import re
import urllib.request

from alat import db, waktu

URL = 'https://trends.google.com/trending/rss?geo=ID'
KUNCI, KUNCI_GILIR = 'tren_luar', 'tren_luar_giliran'
SEGAR_MENIT = 60
MAKS_KATA = 8
POLA_ITEM = re.compile(r'<item>\s*<title>([^<]{2,80})</title>\s*<ht:approx_traffic>([^<]*)</ht:approx_traffic>', re.S)


def _lalu(teks):
    """'2000+' -> 2000, '1K+' -> 1000, '' -> 0."""
    m = re.match(r'\s*([\d.,]+)\s*([KkMm]?)', teks or '')
    if not m:
        return 0
    try:
        n = float(m.group(1).replace('.', '').replace(',', ''))
    except ValueError:
        return 0
    return int(n * {'k': 1000, 'm': 1_000_000}.get(m.group(2).lower(), 1))


def urai(xml):
    """RSS Google Trends -> [{'kata', 'lalu'}] urut lalu lintas terbesar."""
    hasil, sudah = [], set()
    for judul, lalu in POLA_ITEM.findall(xml or ''):
        kata = re.sub(r'\s+', ' ', html.unescape(judul)).strip().lower()
        if kata and kata not in sudah and len(kata) <= 60:
            sudah.add(kata)
            hasil.append({'kata': kata, 'lalu': _lalu(lalu)})
    return sorted(hasil, key=lambda x: -x['lalu'])[:MAKS_KATA]


def ambil(buka=urllib.request.urlopen):
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    with buka(req, timeout=20) as r:
        return urai(r.read(600_000).decode('utf-8', 'replace'))


def _keadaan(conn, kunci, nilai=None):
    if nilai is None:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (kunci, json.dumps(nilai, ensure_ascii=False)))
    conn.commit()


def perbarui(conn, sekarang=None, buka=urllib.request.urlopen):
    """Ambil ulang bila simpanan lebih tua dari SEGAR_MENIT. -> daftar (bisa simpanan lama bila jaringan gagal)."""
    sekarang = sekarang or waktu.sekarang()
    lama = _keadaan(conn, KUNCI) or {}
    if lama.get('waktu') and (sekarang - waktu.urai(lama['waktu'])).total_seconds() < SEGAR_MENIT * 60:
        return lama.get('kata') or []
    try:
        kata = ambil(buka)
    except (OSError, ValueError):
        return lama.get('kata') or []
    if kata:
        _keadaan(conn, KUNCI, {'waktu': waktu.iso(sekarang), 'kata': kata})
    return kata or lama.get('kata') or []


def giliran(conn, n=1, sekarang=None, buka=urllib.request.urlopen):
    """n kata tren luar berikutnya untuk pencarian Threads (bergilir). -> [str]"""
    if n <= 0:
        return []
    daftar = [x['kata'] for x in perbarui(conn, sekarang, buka)]
    if not daftar:
        return []
    i = (_keadaan(conn, KUNCI_GILIR) or 0) % len(daftar)
    pilih = [daftar[(i + j) % len(daftar)] for j in range(min(n, len(daftar)))]
    _keadaan(conn, KUNCI_GILIR, (i + len(pilih)) % len(daftar))
    return pilih


def main():
    for x in perbarui(db.buka()):
        print('%7s  %s' % (x['lalu'], x['kata']))


if __name__ == '__main__':
    main()
