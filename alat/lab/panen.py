"""Panen pasar lab affiliate: mirror post affiliator lain di Threads (HANYA MEMBACA, Chrome lab).

Arahan pemilik 8 Nov 2026: "nimbrung dan mirroring affiliator lain gimana mereka pasang link dan produk apa yang
dipasang di post apa". Ini langkah 1 rancangan lab (docs/lab/rancangan-lab-affiliate.md §4): kumpulkan post affiliate,
tautan yang dipasang (dicatat sebagai teks, TIDAK dibuka), letak link (di post / di balasan sendiri), dan angka.
Hasilnya dibedah di langkah 2 (bedah mirror).

  python -m alat.lab.panen cari [--kata "a,b"] [--maks 8] [--gulir 2] [--terbaru]   pencarian kata kunci (rotasi;
                                                                   --terbaru = tab Terbaru, post segar untuk nimbrung)
  python -m alat.lab.panen detail [--maks 8]                            buka post affiliate: balasan sendiri + views
  python -m alat.lab.panen profil [--maks 6]                            bio & tautan bio akun yang paling sering ber-link
  python -m alat.lab.panen ringkas [--jam 24]                           ringkasan teks (tanpa AI)

Setiap jalan: mesin penunggu dicek dulu (status lab disimpan di basis data lab, terpisah dari nicho) -> node
alat/browser/lab_panen.js -> tiap halaman dinilai `alat.baca.periksa` (login hilang / checkpoint / pembatasan ->
BERHENTI, kode keluar 2).

Bawaan dari konfig/lab.json: `cdp`, `db` (relatif AKAR), `akun_threads`. Sakelar env:
- LAB_DB    : jalur basis data lab (bawaan data/lab.db). Env NICHO_DB milik mesin nicho sengaja TIDAK dibaca, supaya data
              dan status penunggu lab tidak pernah tercampur ke nicho.db.
- LAB_CDP   : timpa alamat CDP Chrome lab. Env NICHO_CDP milik mesin nicho sengaja TIDAK dibaca, supaya panen lab tidak
              pernah jalan di Chrome nicho; nilainya diset ulang untuk proses node.
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.parse

from alat import AKAR, chrome, db
from alat.baca import Berhenti, angka, periksa
from alat.penunggu import Penunggu

JALUR_KONFIG = os.path.join(AKAR, 'konfig', 'lab.json')
JALUR_KATA = os.path.join(AKAR, 'konfig', 'lab_kata_kunci.json')
SKRIP = os.path.join(AKAR, 'alat', 'browser', 'lab_panen.js')
BASIS = 'https://www.threads.com'
DOMAIN_SHOPEE = ('shopee.co.id', 's.shopee.co.id', 'shope.ee', 'id.shp.ee', 'shp.ee')
POLA_AFFILIATE = re.compile(r'\blink\b|keranjang|spill|checkout|\bco\b|racun|shopee|cek bio|di bio|kuning', re.I)
JENDELA_DETAIL_JAM = 72
MAKS_NODE_ARG = 10

SKEMA_LAB = """
CREATE TABLE IF NOT EXISTS mirror (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    url            TEXT NOT NULL,             -- https://www.threads.com/@akun/post/<kode>
    akun           TEXT,
    terbit         TEXT,                      -- dari atribut datetime Threads (UTC)
    teks           TEXT,
    tag            TEXT,
    suka           INTEGER,
    balasan        INTEGER,
    repost         INTEGER,
    share          INTEGER,
    views          INTEGER,                   -- hanya dari halaman post (sumber 'post'), bila tampil
    jumlah_tautan  INTEGER NOT NULL DEFAULT 0,
    tautan_json    TEXT,                      -- [{url, domain, teks_kartu, letak}] — dicatat, TIDAK pernah dibuka
    shopee         INTEGER NOT NULL DEFAULT 0,
    letak_link     TEXT CHECK (letak_link IN ('post', 'balasan_sendiri', 'tidak_ada')),
    kata_kunci     TEXT,
    sumber         TEXT NOT NULL,             -- cari | post | profil
    diambil        TEXT NOT NULL,             -- ISO UTC
    UNIQUE (url, diambil, sumber)
);
CREATE INDEX IF NOT EXISTS mirror_url ON mirror(url);
CREATE TABLE IF NOT EXISTS mirror_akun (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    akun             TEXT NOT NULL,
    bio              TEXT,
    pengikut_teks    TEXT,
    tautan_bio_json  TEXT,
    shopee_bio       INTEGER NOT NULL DEFAULT 0,
    diambil          TEXT NOT NULL,
    UNIQUE (akun, diambil)
);
CREATE TABLE IF NOT EXISTS mirror_kata (
    kata             TEXT PRIMARY KEY,
    terakhir         TEXT,                    -- ISO UTC panen terakhir yang berhasil
    kali             INTEGER NOT NULL DEFAULT 0,
    post_terakhir    INTEGER
);
"""


# ---------- konfigurasi & basis data ----------

def konfig(jalur=JALUR_KONFIG):
    with open(jalur, encoding='utf-8') as f:
        return json.load(f)


def kata_kunci_konfig(jalur=JALUR_KATA):
    with open(jalur, encoding='utf-8') as f:
        return [k.strip() for k in json.load(f)['kata_kunci'] if k.strip()][:16]


def buka(jalur=None):
    """Basis data lab: skema nicho (keadaan/kejadian untuk penunggu) + tabel mirror."""
    jalur = jalur or os.environ.get('LAB_DB') or os.path.join(AKAR, konfig()['db'])
    conn = db.buka(jalur)
    conn.executescript(SKEMA_LAB)
    return conn


def sekarang_utc():
    return dt.datetime.now(dt.timezone.utc)


def iso_utc(w):
    return w.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def urai_utc(teks):
    if not teks:
        return None
    try:
        w = dt.datetime.fromisoformat(teks.replace('Z', '+00:00'))
    except ValueError:
        return None
    return w.replace(tzinfo=dt.timezone.utc) if w.tzinfo is None else w


# ---------- node ----------

def jalankan_node(mode, *arg, batas=900):
    cdp = os.environ.get('LAB_CDP') or konfig()['cdp']
    r = subprocess.run(['node', SKRIP, mode, *arg], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=batas, env=dict(os.environ, NICHO_CDP=cdp))
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def cek_ringan_lab():
    """Cek ringan penunggu untuk Chrome LAB (CDP & akun lab, bukan Chrome nicho)."""
    k = konfig()
    return chrome.cek_ringan(cdp=os.environ.get('LAB_CDP') or k['cdp'],
                             akun=os.environ.get('LAB_AKUN') or k.get('akun_threads'))


def baca_lab(conn, mode, *arg, jalankan=jalankan_node, cek=cek_ringan_lab):
    """Seperti `alat.baca.baca`: penunggu dulu (TAHAN lewat jeda -> satu cek ringan), lalu node, lalu periksa halaman."""
    p = Penunggu(conn)
    boleh, alasan = p.gerbang(cek)
    if not boleh:
        raise Berhenti('mesin penunggu lab: ' + alasan)
    hasil = jalankan(mode, *arg)
    periksa(hasil, p)
    return hasil


# ---------- tautan ----------

def url_asli(url):
    """Bungkus l.threads.com/?u=<encoded> -> URL asli (string saja, tanpa jaringan)."""
    try:
        u = urllib.parse.urlsplit(url or '')
    except ValueError:
        return url
    if re.fullmatch(r'l\.threads\.(com|net)', (u.hostname or '').lower()):
        asli = urllib.parse.parse_qs(u.query).get('u')
        if asli:
            return asli[0]
    return url


def domain(url):
    try:
        host = (urllib.parse.urlsplit(url or '').hostname or '').lower()
    except ValueError:
        return None
    return host[4:] if host.startswith('www.') else host or None


def domain_shopee(d):
    d = (d or '').lower()
    return any(d == s or d.endswith('.' + s) for s in DOMAIN_SHOPEE)


def rapikan_tautan(daftar, letak):
    keluar = []
    for t in daftar or []:
        u = url_asli(t.get('url'))
        if not u:
            continue
        keluar.append({'url': u, 'domain': domain(u), 'teks_kartu': (t.get('teks_kartu') or '')[:200], 'letak': letak})
    return keluar


def ada_shopee(tautan):
    return int(any(domain_shopee(t.get('domain') or domain(t.get('url'))) for t in tautan))


def url_penuh(u):
    u = (u or '').split('?')[0]
    return u if u.startswith('http') else BASIS + (u if u.startswith('/') else '/' + u)


# ---------- simpan ----------

def simpan_post(conn, x, sumber, diambil, kata=None, tautan=None, letak=None, views=None):
    """Satu snapshot post ke `mirror`. `tautan`/`letak` bawaan = tautan di kartu post sendiri."""
    if tautan is None:
        tautan = rapikan_tautan(x.get('tautan'), 'post')
    if letak is None:
        letak = 'post' if tautan else 'tidak_ada'
    a = x.get('angka') or {}
    cur = conn.execute(
        'INSERT OR IGNORE INTO mirror (url, akun, terbit, teks, tag, suka, balasan, repost, share, views, jumlah_tautan, '
        'tautan_json, shopee, letak_link, kata_kunci, sumber, diambil) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (url_penuh(x.get('url')), x.get('akun'), x.get('terbit'), x.get('teks'), x.get('tag'),
         angka(a.get('Like')), angka(a.get('Reply')), angka(a.get('Repost')), angka(a.get('Share')), views,
         len(tautan), json.dumps(tautan, ensure_ascii=False), ada_shopee(tautan), letak, kata, sumber, diambil))
    return cur.rowcount


def simpan_cari(conn, hasil, kata, diambil):
    n = sum(simpan_post(conn, x, 'cari', diambil, kata=kata) for x in hasil.get('post') or [] if x.get('url'))
    conn.execute('INSERT INTO mirror_kata (kata, terakhir, kali, post_terakhir) VALUES (?, ?, 1, ?) '
                 'ON CONFLICT(kata) DO UPDATE SET terakhir = excluded.terakhir, kali = kali + 1, '
                 'post_terakhir = excluded.post_terakhir', (kata, diambil, len(hasil.get('post') or [])))
    conn.commit()
    return n


def simpan_detail(conn, d, diambil, kata=None, cadangan=None):
    """Hasil mode post -> snapshot 'post' + letak link. Balasan sendiri = balasan oleh akun pemilik post."""
    utama = d.get('utama') or cadangan or {'url': d.get('url')}
    pemilik = utama.get('akun')
    t_post = rapikan_tautan(utama.get('tautan'), 'post')
    t_bal = []
    for b in d.get('balasan') or []:
        if pemilik and (b.get('akun') == pemilik or b.get('milik_pemilik')):
            t_bal += rapikan_tautan(b.get('tautan'), 'balasan_sendiri')
    letak = 'post' if t_post else 'balasan_sendiri' if t_bal else 'tidak_ada'
    tautan = t_post + t_bal
    simpan_post(conn, dict(utama, url=utama.get('url') or d.get('url')), 'post', diambil, kata=kata, tautan=tautan,
                letak=letak, views=angka(d.get('views')))
    url = url_penuh(utama.get('url') or d.get('url'))
    if letak == 'balasan_sendiri':          # snapshot lama (cari/profil) belum tahu link di balasan
        conn.execute("UPDATE mirror SET letak_link = 'balasan_sendiri', shopee = MAX(shopee, ?) "
                     "WHERE url = ? AND letak_link = 'tidak_ada'", (ada_shopee(t_bal), url))
    conn.commit()
    return letak


def simpan_profil(conn, p, diambil):
    tautan = rapikan_tautan(p.get('tautan_bio'), 'bio')
    conn.execute('INSERT OR IGNORE INTO mirror_akun (akun, bio, pengikut_teks, tautan_bio_json, shopee_bio, diambil) '
                 'VALUES (?, ?, ?, ?, ?, ?)', (p.get('akun'), p.get('bio'), p.get('pengikut_teks'),
                                                json.dumps(tautan, ensure_ascii=False), ada_shopee(tautan), diambil))
    n = sum(simpan_post(conn, x, 'profil', diambil) for x in p.get('post') or [] if x.get('url'))
    conn.commit()
    return n


# ---------- pilih ----------

def urutan_kata(conn, daftar):
    """Rotasi: belum pernah dipanen dulu (urut konfig), lalu yang paling lama tidak dipanen."""
    terakhir = {r['kata']: r['terakhir'] for r in conn.execute('SELECT kata, terakhir FROM mirror_kata')}
    return sorted(daftar, key=lambda k: (terakhir.get(k) is not None, terakhir.get(k) or '', daftar.index(k)))


def laju(r):
    """(suka + balasan) per menit sejak terbit, dihitung pada saat snapshot diambil."""
    awal, akhir = urai_utc(r['terbit']), urai_utc(r['diambil'])
    if not awal or not akhir:
        return 0.0
    menit = max((akhir - awal).total_seconds() / 60, 1)
    return round(((r['suka'] or 0) + (r['balasan'] or 0)) / menit, 3)


def terakhir_per_url(conn, sejak, sumber=None):
    q = ('SELECT m.* FROM mirror m JOIN (SELECT url, MAX(id) AS id FROM mirror WHERE diambil >= ? %s GROUP BY url) t '
         'ON m.id = t.id' % ('AND sumber IN (%s)' % ','.join('?' * len(sumber)) if sumber else ''))
    return conn.execute(q, (sejak, *(sumber or ()))).fetchall()


def kandidat_detail(conn, maks=8, sekarang=None, akun_lab=None):
    """Post affiliate (shopee=1 atau teks berbau ajakan link) yang belum didetail; urut laju tertinggi."""
    sekarang = sekarang or sekarang_utc()
    sejak = iso_utc(sekarang - dt.timedelta(hours=JENDELA_DETAIL_JAM))
    sudah = {r['url'] for r in conn.execute("SELECT DISTINCT url FROM mirror WHERE sumber = 'post'")}
    calon = [r for r in terakhir_per_url(conn, sejak, ('cari', 'profil'))
             if r['url'] not in sudah and r['akun'] != akun_lab
             and (r['shopee'] or POLA_AFFILIATE.search(r['teks'] or ''))]
    return sorted(calon, key=lambda r: (-r['shopee'], -laju(r)))[:maks]


def kandidat_profil(conn, maks=6, sekarang=None, akun_lab=None, jeda_jam=24):
    """Akun yang paling sering muncul dengan link shopee; dilewati bila profilnya dibaca < `jeda_jam` lalu."""
    sekarang = sekarang or sekarang_utc()
    baru = iso_utc(sekarang - dt.timedelta(hours=jeda_jam))
    rows = conn.execute(
        'SELECT akun, COUNT(DISTINCT url) AS n FROM mirror WHERE shopee = 1 AND akun IS NOT NULL '
        'AND akun NOT IN (SELECT akun FROM mirror_akun WHERE diambil >= ?) GROUP BY akun ORDER BY n DESC, akun',
        (baru,)).fetchall()
    return [r['akun'] for r in rows if r['akun'] != akun_lab][:maks]


# ---------- sub-perintah ----------

def jeda_antar(tidur):
    tidur(random.uniform(3, 7))


def cari(conn, kata=None, maks=8, gulir=2, jalankan=jalankan_node, tidur=time.sleep, sekarang=None, terbaru=False):
    daftar = kata or urutan_kata(conn, kata_kunci_konfig())[:maks]
    laporan = []
    for i, k in enumerate(daftar):
        if i:
            jeda_antar(tidur)
        h = baca_lab(conn, 'cari', k, str(gulir), *(['--terbaru'] if terbaru else []), jalankan=jalankan)
        diambil = iso_utc(sekarang or sekarang_utc())
        laporan.append((k, len(h.get('post') or []), simpan_cari(conn, h, k, diambil)))
    return laporan


def beranda(conn, gulir=4, jalankan=jalankan_node, sekarang=None):
    """Beranda For You akun lab -> mirror (kata_kunci 'beranda'): sumber post rame untuk nimbrung (8 Nov 18.3x)."""
    h = baca_lab(conn, 'beranda', str(gulir), jalankan=jalankan)
    diambil = iso_utc(sekarang or sekarang_utc())
    return len(h.get('post') or []), simpan_cari(conn, h, 'beranda', diambil)


def detail(conn, maks=8, jalankan=jalankan_node, sekarang=None, akun_lab=None):
    calon = kandidat_detail(conn, min(maks, MAKS_NODE_ARG), sekarang, akun_lab)
    if not calon:
        return []
    h = baca_lab(conn, 'post', *[r['url'] for r in calon], jalankan=jalankan)
    diambil = iso_utc(sekarang or sekarang_utc())
    per_url = {url_penuh(d.get('url')): d for d in h.get('post') or []}
    keluar = []
    for r in calon:
        d = per_url.get(r['url'])
        if d is None:
            continue
        cadangan = {'url': r['url'], 'akun': r['akun'], 'terbit': r['terbit'], 'teks': r['teks'], 'tag': r['tag'],
                    'tautan': [t for t in json.loads(r['tautan_json'] or '[]') if t.get('letak') == 'post']}
        keluar.append((r['url'], simpan_detail(conn, d, diambil, kata=r['kata_kunci'], cadangan=cadangan)))
    return keluar


def profil(conn, maks=6, jalankan=jalankan_node, sekarang=None, akun_lab=None):
    akun = kandidat_profil(conn, min(maks, MAKS_NODE_ARG), sekarang, akun_lab)
    if not akun:
        return []
    h = baca_lab(conn, 'profil', *akun, jalankan=jalankan)
    diambil = iso_utc(sekarang or sekarang_utc())
    return [(p.get('akun'), simpan_profil(conn, p, diambil)) for p in h.get('profil') or []]


def ringkas(conn, jam=24, sekarang=None, tulis=print):
    sekarang = sekarang or sekarang_utc()
    rows = terakhir_per_url(conn, iso_utc(sekarang - dt.timedelta(hours=jam)))
    n_shopee = sum(1 for r in rows if r['shopee'])
    letak = {}
    for r in rows:
        letak[r['letak_link']] = letak.get(r['letak_link'], 0) + 1
    tulis('mirror %d jam terakhir: %d post, %d ber-link shopee (%d%%)' % (
        jam, len(rows), n_shopee, round(100 * n_shopee / len(rows)) if rows else 0))
    tulis('letak link: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(letak.items(), key=lambda x: -x[1])))
    domain_n = {}
    for r in rows:
        for t in json.loads(r['tautan_json'] or '[]'):
            domain_n[t.get('domain')] = domain_n.get(t.get('domain'), 0) + 1
    if domain_n:
        tulis('domain tautan: ' + ', '.join('%s %d' % (k, v) for k, v in sorted(domain_n.items(), key=lambda x: -x[1])[:8]))
    tulis('\n10 teratas per laju (suka+balasan per menit sejak terbit):')
    for r in sorted(rows, key=lambda r: -laju(r))[:10]:
        kartu = '; '.join(t.get('teks_kartu') or t.get('domain') or '' for t in json.loads(r['tautan_json'] or '[]'))[:120]
        tulis('- %.2f/mnt · @%s · %s suka · %s balasan · views %s · %s%s · "%s"' % (
            laju(r), r['akun'], r['suka'], r['balasan'], r['views'] if r['views'] is not None else '-', r['letak_link'],
            ' · shopee' if r['shopee'] else '', r['kata_kunci'] or r['sumber']))
        tulis('  ' + r['url'])
        tulis('  ' + (r['teks'] or '')[:160].replace('\n', ' '))
        if kartu:
            tulis('  kartu: ' + kartu)
    akun = conn.execute('SELECT COUNT(DISTINCT akun) FROM mirror_akun WHERE diambil >= ?',
                        (iso_utc(sekarang - dt.timedelta(hours=jam)),)).fetchone()[0]
    tulis('\nprofil affiliator dibaca: %d akun' % akun)
    return rows


def main(argv=None, conn=None, jalankan=jalankan_node, tidur=time.sleep):
    ap = argparse.ArgumentParser(prog='python -m alat.lab.panen', description='panen pasar lab affiliate (hanya membaca)')
    sub = ap.add_subparsers(dest='perintah', required=True)
    c = sub.add_parser('cari')
    c.add_argument('--kata', help='kata kunci dipisah koma (menimpa rotasi)')
    c.add_argument('--maks', type=int, default=8)
    c.add_argument('--gulir', type=int, default=2)
    c.add_argument('--terbaru', action='store_true', help='tab Terbaru (filter=recent): post segar untuk nimbrung')
    sub.add_parser('detail').add_argument('--maks', type=int, default=8)
    sub.add_parser('profil').add_argument('--maks', type=int, default=6)
    sub.add_parser('ringkas').add_argument('--jam', type=int, default=24)
    arg = ap.parse_args(argv)
    conn = conn or buka()
    akun_lab = konfig().get('akun_threads')
    try:
        if arg.perintah == 'cari':
            kata = [k.strip() for k in arg.kata.split(',') if k.strip()][:arg.maks] if arg.kata else None
            for k, n, baru in cari(conn, kata, arg.maks, arg.gulir, jalankan=jalankan, tidur=tidur, terbaru=arg.terbaru):
                print('cari "%s": %d post terbaca, %d disimpan' % (k, n, baru))
        elif arg.perintah == 'detail':
            hasil = detail(conn, arg.maks, jalankan=jalankan, akun_lab=akun_lab)
            print('detail: %d post' % len(hasil) if hasil else 'detail: tidak ada kandidat')
            for url, letak in hasil:
                print('- %s · %s' % (letak, url))
        elif arg.perintah == 'profil':
            hasil = profil(conn, arg.maks, jalankan=jalankan, akun_lab=akun_lab)
            print('profil: %d akun' % len(hasil) if hasil else 'profil: tidak ada kandidat')
            for akun, n in hasil:
                print('- @%s · %d post terbaru disimpan' % (akun, n))
        else:
            ringkas(conn, arg.jam)
    except Berhenti as e:
        print('BERHENTI:', e)
        sys.exit(2)


if __name__ == '__main__':
    main()
