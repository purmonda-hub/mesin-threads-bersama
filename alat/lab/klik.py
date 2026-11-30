"""Klik link affiliate lab per Sub ID (perintah pemilik 10 Nov: "siapkan komen yang berlink, pantau kliknya").

Sumber angka HANYA Laporan Klik dashboard Shopee Affiliate (muncul H+1/H+2). Mesin TIDAK membuka dashboard itu: pemilik
yang mengekspor/menyalin, mesin yang membaca hasilnya. Tiga jalan masuk, semuanya idempoten (boleh diulang):

  python -m alat.lab.klik catat <sub_id> <jumlah> [--tanggal 2026-11-10]     satu angka (mis. dibacakan pemilik)
  python -m alat.lab.klik impor <berkas.csv|.txt> [...]                      ekspor Laporan Klik / teks tempelan
  python -m alat.lab.klik folder                                             impor semua berkas di folder klik (konfig)
  python -m alat.lab.klik ringkas [--hari 7]                                 klik per kiriman + rasio klik/views

Bentuk yang dikenali `urai()`:
- baris per KLIK (ekspor Laporan Klik: tiap baris satu klik, ada waktu klik + Sub ID) -> dihitung 1 per baris;
- baris RINGKAS "<sub_id> <jumlah>" (tabel per Sub ID atau ketikan pemilik) -> jumlah itu.
Sub ID lab berbentuk `lab-<YYMMDD>-<jenis><nomor>-<kategori>-<lengan>` (alat/lab/link.py); Shopee kadang menampilkan
pemisahnya sebagai `-`, `_`, `,` atau `|` di kolom terpisah, jadi pemisah dinormalkan.

KLIK VERSI THREADS (11 Nov, pemilik: "evaluasi klik itu dilihat dari insight threads aja"): halaman Insights tiap kiriman
sendiri (threads.com/insights/post/<kode>) punya bagian "Links" berisi klik per tautan, langsung tersedia (tidak menunggu
H+1). Mesin membacanya sendiri (Threads, akun lab, baca saja) lewat `python -m alat.lab.klik threads` dan dari `otomat
pantau`; hasilnya di tabel `klik_threads` (satu baris per kiriman, angka terbaru). Dua angka per kiriman:
- `klik`       = klik ke link affiliate yang benar (URL memuat an_redir / affiliate_id / Sub ID);
- `klik_salah` = klik ke tautan LAIN di kiriman itu. 11 Nov: balasan 2.147 views punya kartu tautan `s.shopee.co` (alamat
                 yang tidak ada; terbentuk saat URL diketik huruf demi huruf) dan KEDUA kliknya jatuh ke kartu itu.
Ini klik menurut Threads, bukan menurut Shopee: cukup untuk menilai kiriman, komisi tetap dari laporan Shopee.

Tabel `klik_lab` (tanggal, sub_id, klik, sumber). Untuk (tanggal, sub_id) yang sama dipakai angka TERBESAR, sehingga
ekspor yang tumpang-tindih atau diulang tidak menggandakan klik. `alat.lab.otomat.klik_per_sub_id` menjumlah per Sub ID.
"""
import argparse
import csv
import io
import json
import os
import re
import sys

from alat import waktu
from alat.lab import arsip as labarsip
from alat.lab import panen

SKEMA_KLIK = """
CREATE TABLE IF NOT EXISTS klik_lab (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT NOT NULL,                 -- YYYY-MM-DD (WIB) hari klik terjadi
    sub_id  TEXT NOT NULL,
    klik    INTEGER NOT NULL,
    sumber  TEXT NOT NULL,                 -- 'csv:<berkas>' | 'manual' | 'wa'
    dicatat TEXT NOT NULL,
    UNIQUE (tanggal, sub_id)
);
"""
SKEMA_THREADS = """
CREATE TABLE IF NOT EXISTS klik_threads (
    kirim_id   INTEGER PRIMARY KEY,        -- kirim_lab.id
    url        TEXT NOT NULL,
    dibaca     TEXT NOT NULL,
    views      INTEGER,
    klik       INTEGER NOT NULL,           -- ke link affiliate yang benar
    klik_salah INTEGER NOT NULL,           -- ke tautan lain di kiriman itu (mis. kartu tautan yang terpotong)
    rinci      TEXT                        -- JSON [{label, url, klik}]
);
"""
JEDA_BACA_JAM = 6                          # satu kiriman dibaca ulang paling cepat tiap 6 jam
PISAH = r'\s*[-_,|;]\s*'                  # pemisah bagian Sub ID (wajib ada tanda; spasi saja bukan pemisah)
POLA_SUB = re.compile(r'\blab' + PISAH + r'(?:\d{6}|uji)(?:' + PISAH + r'[A-Za-z][A-Za-z0-9]*){1,3}\b')
POLA_TANGGAL = re.compile(r'\b(20\d\d)[-/](\d{1,2})[-/](\d{1,2})\b|\b(\d{1,2})[-/](\d{1,2})[-/](20\d\d)\b')
POLA_JAM = re.compile(r'\b\d{1,2}[:.]\d{2}(?:[:.]\d{2})?\b')
EKSTENSI = ('.csv', '.txt', '.tsv')


def siapkan(conn):
    conn.executescript(SKEMA_KLIK)
    conn.executescript(SKEMA_THREADS)
    return conn


# ---------- klik versi Threads (Insights per kiriman) ----------

def _bilangan(s):
    """'2,147' / '2.147' / '1.2K' -> int; bukan angka -> None."""
    m = re.fullmatch(r'([\d.,]+)\s*([KkMm]?)', (s or '').strip())
    if not m:
        return None
    a, satuan = m.group(1), m.group(2).upper()
    if satuan:
        return int(float(a.replace(',', '.')) * (1000 if satuan == 'K' else 1000000))
    return int(re.sub(r'[.,]', '', a))


def urai_insight(teks):
    """Teks halaman Insights satu kiriman -> {'views': int|None, 'tautan': [{'label', 'url', 'klik'}]}.
    Bagian Links berbentuk baris: <label> / <url> / <angka> / Clicks, berulang. Tanpa bagian Links -> tautan []."""
    baris = [b.strip() for b in (teks or '').split('\n') if b.strip()]
    views = None
    for i, b in enumerate(baris[:-1]):
        if b in ('Views', 'Dilihat', 'Tayangan'):
            views = _bilangan(baris[i + 1])
            if views is not None:
                break
    tautan = []
    awal = next((i for i, b in enumerate(baris) if b in ('Links', 'Tautan')), None)
    if awal is not None:
        tumpuk = []
        for i in range(awal + 1, len(baris)):
            b = baris[i]
            if b in ('Views over time', 'Tayangan dari waktu ke waktu', 'What impacts your views'):
                break
            if b in ('Clicks', 'Click', 'Klik') and len(tumpuk) >= 2 and _bilangan(tumpuk[-1]) is not None:
                tautan.append({'label': tumpuk[0], 'url': tumpuk[-2], 'klik': _bilangan(tumpuk[-1])})
                tumpuk = []
            else:
                tumpuk.append(b)
    return {'views': views, 'tautan': tautan}


HOST_LINK = ('s.shopee.co.id', 'shopee.co.id', 'shope.ee')      # host link affiliate yang sah
KARTU_DIPERBAIKI = '2026-11-11T15:00'      # sejak ini URL disisipkan utuh; kiriman sebelumnya membawa kartu mati s.shopee.co


def _host(teks):
    return re.sub(r'^https?://', '', (teks or '').strip().lower()).split('/')[0].split('?')[0]


def pilah(tautan, sub_id=None):
    """-> (klik ke link affiliate yang benar, klik ke tautan lain).
    Benar = URL-nya memuat an_redir/affiliate_id/Sub ID, ATAU kartu tautan yang host-nya host link yang sah. 13 Nov: sesudah
    perbaikan cara mengetik, kartu yang benar tampil di Insights sebagai label "s.shopee.co.id" + judul produk dan sempat
    terhitung "tautan salah"; yang benar-benar salah adalah kartu ber-host lain, mis. "s.shopee.co" (alamat mati)."""
    benar = salah = 0
    for t in tautan:
        u = (t.get('url') or '') + ' ' + (t.get('label') or '')
        if ('an_redir' in u or 'affiliate_id' in u or (sub_id and sub_id in u)
                or _host(t.get('label')) in HOST_LINK or _host(t.get('url')) in HOST_LINK):
            benar += t.get('klik') or 0
        else:
            salah += t.get('klik') or 0
    return benar, salah


def hitung_ulang(conn):
    """Hitung ulang klik benar/salah semua baris klik_threads dari rinciannya (dipakai sesudah aturan `pilah` diperbaiki)."""
    siapkan(conn)
    n = 0
    for r in conn.execute('SELECT t.kirim_id, t.rinci, t.klik, t.klik_salah, k.sub_id FROM klik_threads t '
                          'JOIN kirim_lab k ON k.id = t.kirim_id').fetchall():
        try:
            benar, salah = pilah(json.loads(r['rinci'] or '[]'), r['sub_id'])
        except ValueError:
            continue
        if (benar, salah) != (r['klik'], r['klik_salah']):
            conn.execute('UPDATE klik_threads SET klik = ?, klik_salah = ? WHERE kirim_id = ?', (benar, salah, r['kirim_id']))
            n += 1
    conn.commit()
    return n


def baca_threads(conn, baca=None, sekarang=None, maks=4, hari=7, jeda_jam=JEDA_BACA_JAM):
    """Baca Insights kiriman ber-link `hari` terakhir (yang belum pernah dibaca dulu, lalu yang paling lama tidak dibaca).
    -> {'dibaca', 'klik', 'klik_salah', 'tanpa_bagian_links'}. Berhenti (penunggu) diteruskan ke pemanggil."""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    terakhir = {r['kirim_id']: r['dibaca'] for r in conn.execute('SELECT kirim_id, dibaca FROM klik_threads')}
    calon = []
    diarsip = labarsip.url_diarsip(conn)
    for r in conn.execute("SELECT * FROM kirim_lab WHERE uji = 0 AND status = 'terkirim' "
                          'AND sub_id IS NOT NULL AND url_hasil IS NOT NULL'):
        if (sekarang - waktu.urai(r['waktu'])).total_seconds() > hari * 86400 or labarsip.tersembunyi(r, diarsip):
            continue
        t = terakhir.get(r['id'])
        if t and (sekarang - waktu.urai(t)).total_seconds() < jeda_jam * 3600:
            continue
        calon.append((t or '', r))
    calon = [r for _, r in sorted(calon, key=lambda x: (x[0], -x[1]['id']))][:min(maks, panen.MAKS_NODE_ARG)]
    lap = {'dibaca': 0, 'klik': 0, 'klik_salah': 0, 'tanpa_bagian_links': 0}
    if not calon:
        return lap
    h = panen.baca_lab(conn, 'insight', *[r['url_hasil'] for r in calon], **({'jalankan': baca} if baca else {}))
    per_url = {x.get('url'): x for x in h.get('insight') or []}
    for r in calon:
        x = per_url.get(r['url_hasil'])
        if not x or not x.get('ada'):
            continue
        d = urai_insight(x.get('teks'))
        benar, salah = pilah(d['tautan'], r['sub_id'])
        # Bacaan yang memuat bagian tautan MENGGANTI hitungan lama (15 Nov: dulu MAX(lama, baru), sehingga "1 ke tautan
        # salah" hasil aturan pilah lama menempel selamanya di kiriman yang kartunya benar). Bacaan tanpa bagian tautan
        # (Insights kadang tidak menampilkannya) tidak menimpa apa pun selain waktu baca dan views.
        if d['tautan']:
            conn.execute('INSERT INTO klik_threads (kirim_id, url, dibaca, views, klik, klik_salah, rinci) VALUES (?, ?, ?, ?, ?, ?, ?) '
                         'ON CONFLICT(kirim_id) DO UPDATE SET url = excluded.url, dibaca = excluded.dibaca, '
                         'views = COALESCE(excluded.views, views), klik = excluded.klik, '
                         'klik_salah = excluded.klik_salah, rinci = excluded.rinci',
                         (r['id'], r['url_hasil'], waktu.iso(sekarang), d['views'], benar, salah,
                          json.dumps(d['tautan'], ensure_ascii=False)))
        else:
            conn.execute('INSERT INTO klik_threads (kirim_id, url, dibaca, views, klik, klik_salah, rinci) VALUES (?, ?, ?, ?, 0, 0, ?) '
                         'ON CONFLICT(kirim_id) DO UPDATE SET url = excluded.url, dibaca = excluded.dibaca, '
                         'views = COALESCE(excluded.views, views)',
                         (r['id'], r['url_hasil'], waktu.iso(sekarang), d['views'], '[]'))
        lap['dibaca'] += 1
        lap['klik'] += benar
        lap['klik_salah'] += salah
        lap['tanpa_bagian_links'] += 0 if d['tautan'] else 1
    conn.commit()
    return lap


def normal_sub(teks):
    """'lab_261110_nim1_rumah_A' / 'lab,261110,nim1,rumah,A' -> 'lab-261110-nim1-rumah-A'."""
    return '-'.join(p for p in re.split(r'[-_,|;\s]+', (teks or '').strip()) if p)


def _tanggal(baris, bawaan):
    m = POLA_TANGGAL.search(baris)
    if not m:
        return bawaan
    if m.group(1):
        t, b, h = m.group(1), m.group(2), m.group(3)
    else:
        h, b, t = m.group(4), m.group(5), m.group(6)
    try:
        return '%04d-%02d-%02d' % (int(t), int(b), int(h)) if 1 <= int(b) <= 12 and 1 <= int(h) <= 31 else bawaan
    except ValueError:
        return bawaan


def urai(teks, tanggal_bawaan=None):
    """Teks ekspor/tempelan -> {(tanggal, sub_id): klik}. Baris tanpa Sub ID lab diabaikan."""
    bawaan = tanggal_bawaan or waktu.sekarang().date().isoformat()
    hasil = {}
    for baris in (teks or '').replace('﻿', '').splitlines():
        m = POLA_SUB.search(baris)
        if not m:
            continue
        sub = normal_sub(m.group(0))
        sisa = baris[:m.start()] + ' ' + baris[m.end():]
        per_klik = bool(POLA_JAM.search(sisa))                    # ada jam klik -> baris ini satu klik
        tgl = _tanggal(sisa, bawaan)
        if per_klik:
            n = 1
        else:
            bersih = POLA_TANGGAL.sub(' ', sisa)
            angka = [int(a.replace('.', '').replace(',', '')) for a in re.findall(r'(?<![\w.])\d[\d.,]*(?![\w])', bersih)
                     if a.replace('.', '').replace(',', '').isdigit()]
            if not angka:
                continue
            n = angka[0]                                          # kolom pertama sesudah Sub ID = jumlah klik
        kunci = (tgl, sub)
        hasil[kunci] = hasil.get(kunci, 0) + n
    return hasil


def simpan(conn, data, sumber, sekarang=None):
    """{(tanggal, sub_id): klik} -> tabel. Angka terbesar menang untuk kunci yang sama. -> jumlah baris baru/berubah."""
    siapkan(conn)
    kini, berubah = waktu.iso(sekarang or waktu.sekarang()), 0
    for (tgl, sub), n in sorted(data.items()):
        lama = conn.execute('SELECT klik FROM klik_lab WHERE tanggal = ? AND sub_id = ?', (tgl, sub)).fetchone()
        if lama and lama['klik'] >= n:
            continue
        conn.execute('INSERT INTO klik_lab (tanggal, sub_id, klik, sumber, dicatat) VALUES (?, ?, ?, ?, ?) '
                     'ON CONFLICT(tanggal, sub_id) DO UPDATE SET klik = excluded.klik, sumber = excluded.sumber, '
                     'dicatat = excluded.dicatat', (tgl, sub, int(n), sumber[:80], kini))
        berubah += 1
    conn.commit()
    return berubah


def catat(conn, sub_id, klik, tanggal=None, sumber='manual', sekarang=None):
    sub = normal_sub(sub_id)
    if not POLA_SUB.fullmatch(sub) or int(klik) < 0:    # hanya Sub ID milik lab
        raise ValueError('sub_id bukan Sub ID lab atau jumlah klik tidak sah: %r %r' % (sub_id, klik))
    tgl = tanggal or (sekarang or waktu.sekarang()).date().isoformat()
    return simpan(conn, {(tgl, sub): int(klik)}, sumber, sekarang)


def baca_berkas(jalur):
    """Isi berkas ekspor sebagai teks (CSV dibaca apa adanya; pemisah kolom tidak penting bagi `urai`)."""
    with open(jalur, 'rb') as f:
        mentah = f.read(5 << 20)
    for kode in ('utf-8-sig', 'utf-16', 'latin-1'):
        try:
            teks = mentah.decode(kode)
            break
        except UnicodeError:
            continue
    return baca_teks(teks)


def baca_teks(teks):
    """CSV (juga yang berkutip) -> baris bersel ' ; ' supaya Sub ID yang terpecah per kolom tetap terbaca utuh."""
    try:
        return '\n'.join(' ; '.join(r) for r in csv.reader(io.StringIO(teks)))
    except csv.Error:
        return teks


def impor(conn, jalur, sekarang=None):
    """-> {'berkas', 'baris', 'sub_id', 'klik', 'berubah'}"""
    data = urai(baca_berkas(jalur))
    return {'berkas': os.path.basename(jalur), 'baris': len(data), 'sub_id': len({k[1] for k in data}),
            'klik': sum(data.values()), 'berubah': simpan(conn, data, 'csv:' + os.path.basename(jalur), sekarang)}


def folder_klik():
    return os.environ.get('LAB_KLIK_FOLDER') or (panen.konfig().get('klik') or {}).get('folder')


def impor_folder(conn, folder=None, sekarang=None):
    """Impor semua berkas ekspor di folder klik (mis. folder Google Drive tempat pemilik menaruh ekspor). -> [laporan]"""
    folder = folder or folder_klik()
    if not folder or not os.path.isdir(folder):
        return []
    keluar = []
    for nama in sorted(os.listdir(folder)):
        if nama.lower().endswith(EKSTENSI):
            try:
                keluar.append(impor(conn, os.path.join(folder, nama), sekarang))
            except OSError as e:
                keluar.append({'berkas': nama, 'galat': str(e)[:120]})
    return keluar


def per_kiriman(conn, hari=7, sekarang=None):
    """Klik per kiriman ber-Sub ID `hari` terakhir. -> [{'sub_id', 'jenis', 'lengan', 'waktu', 'views', 'klik', 'rasio'}]"""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    klik = {r['sub_id']: r['n'] for r in conn.execute('SELECT sub_id, SUM(klik) AS n FROM klik_lab GROUP BY sub_id')}
    th = {r['kirim_id']: r for r in conn.execute('SELECT kirim_id, views, klik, klik_salah FROM klik_threads')}
    keluar = []
    for r in conn.execute("SELECT * FROM kirim_lab WHERE uji = 0 AND status = 'terkirim' AND sub_id IS NOT NULL "
                          'ORDER BY id DESC'):
        if (sekarang - waktu.urai(r['waktu'])).total_seconds() > hari * 86400:
            continue
        # views balasan ber-link sendiri sering tidak terbaca; pakai yang terbesar antara balasan itu dan induknya
        v = conn.execute('SELECT MAX(views) FROM angka_lab WHERE url IN (?, ?)',
                         (r['url_hasil'], r['induk_url'] or r['target_url'] or '')).fetchone()[0]
        n = klik.get(r['sub_id'])
        t = th.get(r['id'])
        if t and t['views'] is not None:
            v = max(v or 0, t['views'])
        keluar.append({'sub_id': r['sub_id'], 'jenis': r['jenis'], 'lengan': r['lengan'], 'waktu': r['waktu'],
                       'views': v, 'klik': n, 'rasio': round(n / v, 4) if n is not None and v else None,
                       'klik_threads': t['klik'] if t else None, 'klik_salah': t['klik_salah'] if t else None})
    return keluar


def teks_ringkas(conn, hari=7, sekarang=None):
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    data = per_kiriman(conn, hari, sekarang)
    total = conn.execute('SELECT tanggal, SUM(klik) AS n FROM klik_lab GROUP BY tanggal ORDER BY tanggal DESC LIMIT ?',
                         (hari,)).fetchall()
    terbaca = [d for d in data if d['klik_threads'] is not None]
    baris_th = []
    if terbaca:
        salah_lama = sum(d['klik_salah'] or 0 for d in terbaca if d['waktu'] < KARTU_DIPERBAIKI)
        salah_baru = sum(d['klik_salah'] or 0 for d in terbaca if d['waktu'] >= KARTU_DIPERBAIKI)
        baris_th.append('klik Threads (Insights, %d dari %d kiriman ber-link terbaca): %d ke link produk, %d ke tautan salah' % (
            len(terbaca), len(data), sum(d['klik_threads'] for d in terbaca), salah_lama + salah_baru))
        if salah_lama:                 # pemilik 15 Nov: "kok aku masih dapat laporan link salah?"
            baris_th.append('  (%d di antaranya dari kiriman LAMA sebelum perbaikan kartu 11 Nov, tidak bisa diubah lagi; '
                            'kiriman sesudah perbaikan: %d)' % (salah_lama, salah_baru))
        for d in sorted(terbaca, key=lambda x: -((x['klik_threads'] or 0) + (x['klik_salah'] or 0)))[:6]:
            if not (d['klik_threads'] or d['klik_salah']):
                break
            baris_th.append('- %s (%s%s): %d klik%s · views %s' % (
                d['sub_id'], d['jenis'], ' ' + d['lengan'] if d['lengan'] else '', d['klik_threads'],
                ' + %d ke tautan salah%s' % (d['klik_salah'], ' (kiriman lama)' if d['waktu'] < KARTU_DIPERBAIKI else '')
                if d['klik_salah'] else '',
                d['views'] if d['views'] is not None else '-'))
    if not total:
        return '\n'.join(baris_th + [
            'klik Shopee: belum ada data masuk (%d kiriman ber-link %d hari terakhir). Laporan Klik muncul H+1/H+2; '
            'kirim angkanya lewat "lab klik <sub_id> <jumlah>" atau taruh ekspornya di folder klik.' % (len(data), hari)])
    baris = baris_th + ['klik Shopee per hari: ' + ' · '.join('%s=%d' % (r['tanggal'][5:], r['n']) for r in total)]
    for d in sorted(data, key=lambda x: -(x['klik'] or 0))[:8]:
        baris.append('- %s (%s%s): klik %s · views %s%s' % (
            d['sub_id'], d['jenis'], ' ' + d['lengan'] if d['lengan'] else '', d['klik'] if d['klik'] is not None else '-',
            d['views'] if d['views'] is not None else '-', ' · %.1f%%' % (100 * d['rasio']) if d['rasio'] else ''))
    tanpa = sum(1 for d in data if d['klik'] is None)
    if tanpa:
        baris.append('%d kiriman ber-link belum punya angka klik.' % tanpa)
    return '\n'.join(baris)


def main(argv=None, conn=None):
    ap = argparse.ArgumentParser(prog='python -m alat.lab.klik', description='klik link affiliate lab per Sub ID')
    sub = ap.add_subparsers(dest='perintah', required=True)
    c = sub.add_parser('catat')
    c.add_argument('sub_id')
    c.add_argument('jumlah', type=int)
    c.add_argument('--tanggal')
    i = sub.add_parser('impor')
    i.add_argument('berkas', nargs='+')
    sub.add_parser('folder')
    r = sub.add_parser('ringkas')
    r.add_argument('--hari', type=int, default=7)
    sub.add_parser('hitung-ulang', help='hitung ulang klik benar/salah dari rincian yang tersimpan')
    t = sub.add_parser('threads', help='baca klik per tautan dari Insights Threads kiriman sendiri')
    t.add_argument('--maks', type=int, default=4)
    t.add_argument('--semua', action='store_true', help='abaikan jeda baca ulang')
    arg = ap.parse_args(argv)
    conn = siapkan(conn or panen.buka())
    if arg.perintah == 'catat':
        print(json.dumps({'berubah': catat(conn, arg.sub_id, arg.jumlah, arg.tanggal)}))
    elif arg.perintah == 'impor':
        for b in arg.berkas:
            print(json.dumps(impor(conn, b), ensure_ascii=False))
    elif arg.perintah == 'hitung-ulang':
        print(json.dumps({'berubah': hitung_ulang(conn)}))
    elif arg.perintah == 'threads':
        print(json.dumps(baca_threads(conn, maks=arg.maks, jeda_jam=0 if arg.semua else JEDA_BACA_JAM), ensure_ascii=False))
    elif arg.perintah == 'folder':
        print(json.dumps({'folder': folder_klik(), 'hasil': impor_folder(conn)}, ensure_ascii=False))
    else:
        print(teks_ringkas(conn, arg.hari))


if __name__ == '__main__':
    main()
    sys.exit(0)
