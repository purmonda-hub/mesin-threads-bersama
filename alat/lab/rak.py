"""Rak produk lab affiliate: daftar produk Shopee yang boleh dipasang link-nya, beserta FAKTA aslinya.

Perintah pemilik 8 Nov 2026: "kirim2 aja sekarang", "tetap coba kasih link ke post yang relevan". Penulis (claude2) hanya
boleh memakai harga/rating/terjual/ulasan yang ada di rak ini (prompt/lab_*.md: fakta di luar data produk = dilarang).
Pembaca halaman Penawaran Produk dibuat terpisah; ia cukup memanggil `simpan(conn, daftar_produk)`.

  python -m alat.lab.rak tambah <url> --nama ".." --kategori "Sepatu Wanita" [--harga Rp45.000] [--terjual "10RB+"]
                                [--rating 4.9] [--komisi "8%"] [--fakta '{"ulasan": "..."}' | --fakta "teks bebas"]
  python -m alat.lab.rak daftar [--semua]
  python -m alat.lab.rak nonaktif <id>
  python -m alat.lab.rak isi [--kategori kode] [--maks 6]      isi rak dari Penawaran Produk dashboard affiliate

Aturan: url_produk wajib https://shopee.co.id/... (divalidasi alat/lab/link.py: short link / link affiliate orang lain
ditolak). Query & fragmen dibuang (UNIQUE per jalur produk). `kategori` = nama kategori Shopee; `kode_kategori` dipetakan
dari konfig/lab_kategori.json (tidak dikenal -> 'lain').

`isi` (perintah pemilik 8 Nov: "nah bisa cari sendiri produk2 nya kan? next kalo butuh captcha bisa kusambung lewat
terminus hp"): per kategori (maks 2 per jalan) satu kata kunci bergilir dari konfig otomat.rak_kata -> node
alat/browser/lab_rak.js cari (urut Terlaris) -> saring kartu (harga <= harga_maks, terjual >= terjual_min, komisi >=
komisi_min, belum ada di rak) -> peringkat komisi x ln(terjual) -> detail (maks 8 halaman per jalan) -> simpan().
Mesin penunggu lab dicek dulu. CAPTCHA/verifikasi -> penunggu TUNGGU_PEMILIK + kabar WA berisi langkah noVNC, lalu
BERHENTI (kode 2). CAPTCHA tidak pernah diselesaikan mesin.
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

from alat import AKAR, waktu
from alat.baca import Berhenti, periksa
from alat.lab import link as lablink
from alat.lab import panen
from alat.penunggu import Penunggu

SKRIP_RAK = os.path.join(AKAR, 'alat', 'browser', 'lab_rak.js')
# fakta internal (urusan mesin, bukan fakta produk untuk pembaca): tidak dikirim ke penulis AI
FAKTA_INTERNAL = ('item_id', 'sampel_gratis', 'komisi_xtra', 'estimasi_komisi', 'sumber', 'foto', 'foto_src', 'video_src')
RAK_BAWAAN = {'harga_maks': 150000, 'terjual_min': 1000, 'komisi_min': 5.0, 'maks_kategori': 2, 'maks_detail': 8,
              'kartu_dibaca': 30}
KUNCI_KATA = 'lab_rak_kata:'
PESAN_CAPTCHA = (
    'lab RAK: Shopee affiliate minta CAPTCHA/verifikasi (%s). Mesin lab BERHENTI total (Threads & Shopee) sampai kamu '
    'selesaikan.\n'
    '1. Termius di HP: ssh -L 6096:127.0.0.1:6096 nicho-vps "sudo nicho-chrome-login mulai lab"\n'
    '2. buka http://127.0.0.1:6096/vnc.html, masukkan sandi VNC yang tercetak di terminal\n'
    '3. selesaikan CAPTCHA/verifikasinya sendiri di Chrome lab (mesin tidak menyentuhnya)\n'
    '4. tutup noVNC: sudo nicho-chrome-login selesai lab\n'
    '5. balas WA: lab lanjut')

SKEMA_RAK = """
CREATE TABLE IF NOT EXISTS rak (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    nama               TEXT NOT NULL,
    url_produk         TEXT NOT NULL UNIQUE,  -- https://shopee.co.id/<jalur> (tanpa query)
    harga              INTEGER,               -- rupiah
    harga_teks         TEXT,
    terjual_teks       TEXT,                  -- apa adanya dari Shopee, mis. "10RB+ terjual"
    rating             REAL,
    komisi_teks        TEXT,
    kategori           TEXT,                  -- nama kategori Shopee
    kode_kategori      TEXT NOT NULL,         -- kunci konfig/lab_kategori.json (Sub ID)
    fakta_json         TEXT,                  -- fakta asli tambahan (ringkasan ulasan, BPOM, ukuran, minus)
    sumber             TEXT,                  -- manual | penawaran | ...
    ditambah           TEXT NOT NULL,         -- ISO +07:00
    terakhir_dipakai   TEXT,                  -- ISO +07:00 (post / nimbrung / balasan ber-link terakhir)
    aktif              INTEGER NOT NULL DEFAULT 1
);
"""


class ProdukTidakSah(ValueError):
    pass


def siapkan(conn):
    conn.executescript(SKEMA_RAK)
    return conn


def buka(jalur=None):
    return siapkan(panen.buka(jalur))


# ---------- urai nilai ----------

def kanon_url(url):
    """Validasi lewat link.periksa_produk, lalu buang query/fragmen. -> https://shopee.co.id/<jalur>."""
    url = (url or '').strip()
    try:
        lablink.periksa_produk(url)
    except lablink.LinkTidakSah as e:
        raise ProdukTidakSah(str(e))
    u = urllib.parse.urlsplit(url)
    return 'https://shopee.co.id' + u.path


def urai_harga(nilai):
    """45000 | '45000' | 'Rp45.000' | 'Rp 45.000' | '45rb' | '45 ribu' -> 45000. Rentang 'Rp45.000 - Rp60.000' -> batas bawah."""
    if nilai is None or nilai == '':
        return None
    if isinstance(nilai, bool):
        raise ProdukTidakSah('harga tidak sah')
    if isinstance(nilai, (int, float)):
        return int(nilai)
    t = str(nilai).lower().split('-')[0].strip()
    m = re.search(r'(\d+(?:[.,]\d+)*)\s*(rb|ribu|k|jt|juta)?', t)
    if not m:
        raise ProdukTidakSah('harga tidak terbaca: %r' % nilai)
    angka, satuan = m.group(1), m.group(2)
    if satuan:
        n = float(angka.replace(',', '.')) if re.fullmatch(r'\d+[.,]\d{1,2}', angka) else float(re.sub(r'[.,]', '', angka))
        return int(round(n * (1_000_000 if satuan in ('jt', 'juta') else 1000)))
    return int(re.sub(r'[.,]', '', angka))


def urai_terjual(teks):
    """'10RB+ terjual' -> 10000, '1,2rb' -> 1200, '856 terjual' -> 856, None/'' -> None."""
    if teks is None or str(teks).strip() == '':
        return None
    t = str(teks).lower().replace(' ', '')
    m = re.search(r'(\d+(?:[.,]\d+)?)(rb|ribu|k|jt|juta)?', t)
    if not m:
        return None
    angka, satuan = m.group(1), m.group(2)
    if satuan:
        return int(round(float(angka.replace(',', '.')) * (1_000_000 if satuan in ('jt', 'juta') else 1000)))
    return int(re.sub(r'[.,]', '', angka))


def urai_rating(nilai):
    if nilai is None or nilai == '':
        return None
    try:
        r = float(str(nilai).replace(',', '.'))
    except ValueError:
        raise ProdukTidakSah('rating tidak terbaca: %r' % nilai)
    if not 0 <= r <= 5:
        raise ProdukTidakSah('rating di luar 0–5: %r' % nilai)
    return r


def urai_fakta(nilai):
    """dict/list -> dict; teks JSON -> dict; teks bebas -> {'catatan': teks}."""
    if nilai in (None, ''):
        return {}
    if isinstance(nilai, dict):
        return nilai
    if isinstance(nilai, list):
        return {'catatan': nilai}
    try:
        d = json.loads(nilai)
        return d if isinstance(d, dict) else {'catatan': d}
    except ValueError:
        return {'catatan': str(nilai)}


def kode_dari_kategori(nama, kode=None):
    peta = lablink.kategori_lab()
    if kode:
        if kode not in peta:
            raise ProdukTidakSah('kode kategori tidak dikenal: %r' % kode)
        return kode
    n = (nama or '').strip().lower()
    for k, v in peta.items():
        if v.lower() == n or k == n:
            return k
    return 'lain'


def rapikan(p):
    """dict produk mentah -> dict kolom rak. Raise ProdukTidakSah."""
    nama = (p.get('nama') or '').strip()
    if not nama:
        raise ProdukTidakSah('nama produk kosong')
    harga_mentah = p.get('harga_teks') if p.get('harga') in (None, '') else p.get('harga')
    return {'nama': nama[:200], 'url_produk': kanon_url(p.get('url_produk') or p.get('url')),
            'harga': urai_harga(harga_mentah),
            'harga_teks': (str(p.get('harga_teks') or p.get('harga') or '') or None),
            'terjual_teks': (str(p.get('terjual_teks') or p.get('terjual') or '') or None),
            'rating': urai_rating(p.get('rating')), 'komisi_teks': (str(p.get('komisi_teks') or p.get('komisi') or '') or None),
            'kategori': (p.get('kategori') or '').strip() or None,
            'kode_kategori': kode_dari_kategori(p.get('kategori'), p.get('kode_kategori')),
            'fakta_json': json.dumps(urai_fakta(p.get('fakta_json', p.get('fakta'))), ensure_ascii=False),
            'sumber': p.get('sumber') or 'manual'}


# ---------- simpan & baca ----------

def simpan(conn, daftar_produk, sekarang=None):
    """Upsert per url_produk (fakta diperbarui; ditambah, terakhir_dipakai, aktif tidak disentuh).
    -> {'disimpan': n, 'ditolak': [(url, alasan)], 'id': [id...]}"""
    siapkan(conn)
    kini = waktu.iso(sekarang or waktu.sekarang())
    hasil = {'disimpan': 0, 'ditolak': [], 'id': []}
    for p in daftar_produk or []:
        try:
            r = rapikan(p)
        except ProdukTidakSah as e:
            hasil['ditolak'].append((p.get('url_produk') or p.get('url'), str(e)))
            continue
        lama = conn.execute('SELECT fakta_json FROM rak WHERE url_produk = ?', (r['url_produk'],)).fetchone()
        if lama:                         # hasil `pelajari` (kenal) tidak hilang saat produk yang sama disimpan ulang
            f_lama, f_baru = fakta(lama), json.loads(r['fakta_json'])
            if f_lama.get('kenal') and not f_baru.get('kenal'):
                f_baru['kenal'] = f_lama['kenal']
                r['fakta_json'] = json.dumps(f_baru, ensure_ascii=False)
        kolom = list(r)
        conn.execute(
            'INSERT INTO rak (%s, ditambah) VALUES (%s, ?) ON CONFLICT(url_produk) DO UPDATE SET %s' % (
                ', '.join(kolom), ', '.join('?' * len(kolom)),
                ', '.join('%s = excluded.%s' % (k, k) for k in kolom if k != 'url_produk')),
            tuple(r[k] for k in kolom) + (kini,))
        hasil['id'].append(conn.execute('SELECT id FROM rak WHERE url_produk = ?', (r['url_produk'],)).fetchone()['id'])
        hasil['disimpan'] += 1
    conn.commit()
    return hasil


def ambil(conn, id_):
    siapkan(conn)
    return conn.execute('SELECT * FROM rak WHERE id = ?', (id_,)).fetchone()


def daftar(conn, semua=False):
    siapkan(conn)
    return conn.execute('SELECT * FROM rak %s ORDER BY id' % ('' if semua else 'WHERE aktif = 1')).fetchall()


def nonaktif(conn, id_):
    siapkan(conn)
    n = conn.execute('UPDATE rak SET aktif = 0 WHERE id = ?', (id_,)).rowcount
    conn.commit()
    return n


def tandai_dipakai(conn, id_, sekarang=None):
    conn.execute('UPDATE rak SET terakhir_dipakai = ? WHERE id = ?', (waktu.iso(sekarang or waktu.sekarang()), id_))
    conn.commit()


def fakta(r):
    try:
        return json.loads(r['fakta_json'] or '{}')
    except ValueError:
        return {}


# ---------- pelajari produk (pemilik 16 Nov: "kau lah pelajari produknya") ----------
# Rak hanya menyimpan nama/harga/terjual/rating dari dashboard affiliate; halaman detail tidak memuat deskripsi atau varian,
# dan shopee.co.id langsung CAPTCHA. Yang ada: nama produk (penjual menjejalkan bahan, ukuran, ciri ke sana) dan foto asli
# penjual (sering bertulisan ciri: "karet keliling", size chart). Model yang bisa melihat gambar merangkum KEDUANYA menjadi
# kartu kenal; penulis balasan memakai kartu ini supaya tahu barangnya tanpa menebak dan tanpa kalimat ragu.

SISTEM_KENAL = (
    'Kamu membaca NAMA produk Shopee dan FOTO asli dari penjualnya, lalu membuat kartu fakta untuk penulis balasan Threads. '
    'Hanya yang TERTULIS di nama/foto atau TERLIHAT jelas di foto. Jangan menebak bahan, ukuran, atau fungsi yang tidak '
    'tertulis/terlihat. Angka ukuran hanya bila tertulis. Jawab hanya JSON: {"jenis": "nama barang umum, 1-3 kata", '
    '"bahan": "bahan yang tertulis atau null", "ukuran": ["ukuran/varian yang TERTULIS"], "ciri": ["ciri fisik yang '
    'tertulis/terlihat, maks 6, kata sehari-hari"], "masalah": ["keluhan sehari-hari yang diselesaikan ciri itu, maks 4, '
    'bahasa orang mengeluh, mis. \'sprei lepas tiap pagi\'"], "cocok_untuk": ["siapa/kapan, hanya bila tertulis"]}')


def _ringkas_kenal(d):
    def daftar(x, n):
        return [str(v).strip()[:60] for v in (x or []) if isinstance(v, (str, int, float)) and str(v).strip()][:n]
    if not isinstance(d, dict) or not str(d.get('jenis') or '').strip():
        raise ValueError('kartu kenal tanpa jenis')
    bahan = d.get('bahan')
    return {'jenis': str(d['jenis']).strip()[:40], 'bahan': str(bahan).strip()[:60] if isinstance(bahan, str) and bahan.strip()
            and bahan.strip().lower() not in ('null', 'none', '-') else None,
            'ukuran': daftar(d.get('ukuran'), 12), 'ciri': daftar(d.get('ciri'), 6), 'masalah': daftar(d.get('masalah'), 4),
            'cocok_untuk': daftar(d.get('cocok_untuk'), 3)}


def pelajari(conn, mata, ids=None, ulang=False, sekarang=None, tidur=time.sleep, jeda=(1, 3), maks=None):
    """Buat kartu `kenal` (fakta['kenal']) dari nama + foto untuk produk aktif yang belum punya. -> {'dipelajari', 'gagal'}"""
    from alat.otak import OtakGagal, ambil_json            # impor di sini: otak berat, rak dipakai juga tanpa model
    siapkan(conn)
    kini = waktu.iso(sekarang or waktu.sekarang())
    lap = {'dipelajari': 0, 'gagal': []}
    for r in daftar(conn):
        if ids and r['id'] not in ids:
            continue
        f = fakta(r)
        if f.get('kenal') and not ulang:
            continue
        if maks is not None and lap['dipelajari'] + len(lap['gagal']) >= maks:
            break
        gambar = []
        if f.get('foto') and os.path.isfile(f['foto']):
            with open(f['foto'], 'rb') as fb:
                gambar = [('image/jpeg', fb.read())]
        try:
            h = mata.tanya(SISTEM_KENAL, 'NAMA: %s\nKATEGORI: %s%s' % (r['nama'], r['kategori'], '' if gambar else '\n(tanpa foto)'),
                           gambar=gambar)
            k = _ringkas_kenal(ambil_json(h['teks']))
        except (OtakGagal, ValueError) as e:
            lap['gagal'].append((r['id'], str(e)[:120]))
            continue
        k.update(dari='nama+foto' if gambar else 'nama', waktu=kini)
        f['kenal'] = k
        conn.execute('UPDATE rak SET fakta_json = ? WHERE id = ?', (json.dumps(f, ensure_ascii=False), r['id']))
        conn.commit()
        lap['dipelajari'] += 1
        tidur(random.uniform(*jeda))
    return lap


def teks_kenal(r):
    """Kata-kata kartu kenal (untuk mencocokkan produk dengan utas)."""
    k = fakta(r).get('kenal') or {}
    return ' '.join([k.get('jenis') or '', k.get('bahan') or ''] + list(k.get('ciri') or []) + list(k.get('masalah') or []))


def lolos_gerbang(r, gerbang):
    """Gerbang produk rancangan §4.3 (angka dari konfig). -> (bool, alasan). Data kosong = tidak lolos (fakta wajib ada).

    Kategori `bpom_wajib` (rawcan, Perawatan & Kecantikan): lolos bila fakta `mall` = true (toko Shopee Mall wajib
    menunjukkan izin edar ke Shopee) ATAU fakta `bpom` terisi. Alasan: nomor BPOM tidak tampil di dashboard Penawaran
    Produk, jadi syarat lama (`bpom` wajib) membuat rak rawcan selalu kosong. Keputusan Claude 8 Nov, pemilik boleh
    mengubah. Produk kesehatan/kecantikan tetap ditulis tanpa klaim khasiat (aturan prompt penulis)."""
    g = gerbang or {}
    if 'rating_min' in g and (r['rating'] is None or r['rating'] < g['rating_min']):
        return False, 'rating %s < %s' % (r['rating'], g['rating_min'])
    if 'terjual_min' in g:
        n = urai_terjual(r['terjual_teks'])
        if n is None or n < g['terjual_min']:
            return False, 'terjual %s < %s' % (r['terjual_teks'], g['terjual_min'])
    if r['kode_kategori'] in (g.get('bpom_wajib') or []):
        f = fakta(r)
        if f.get('mall') is not True and not str(f.get('bpom') or '').strip():
            return False, 'kategori %s wajib toko Mall atau nomor BPOM di fakta' % r['kode_kategori']
    return True, 'lolos'


def dipakai_hari_ini(r, sekarang):
    return bool(r['terakhir_dipakai']) and waktu.urai(r['terakhir_dipakai']).date() == sekarang.astimezone(waktu.WIB).date()


def layak(conn, sekarang=None, gerbang=None, kategori=None):
    """Produk aktif yang lolos gerbang dan belum dipakai hari ini (rancangan §4: produk sama tidak dua kali sehari),
    urut paling lama tidak dipakai."""
    sekarang = sekarang or waktu.sekarang()
    keluar = []
    for r in daftar(conn):
        if kategori is not None and r['kode_kategori'] not in kategori:
            continue
        if dipakai_hari_ini(r, sekarang) or not lolos_gerbang(r, gerbang)[0]:
            continue
        keluar.append(r)
    return sorted(keluar, key=lambda r: (r['terakhir_dipakai'] is not None, r['terakhir_dipakai'] or '', r['id']))


def untuk_ai(r):
    """Ringkasan produk untuk brief penulis: HANYA fakta dari rak."""
    return {'id': r['id'], 'nama': r['nama'], 'kategori': r['kategori'], 'harga': r['harga'], 'harga_teks': r['harga_teks'],
            'terjual': r['terjual_teks'], 'rating': r['rating'],
            'fakta': {k: v for k, v in fakta(r).items() if k not in FAKTA_INTERNAL}}


# ---------- isi rak dari Penawaran Produk (alat/browser/lab_rak.js) ----------

def jalankan_node(mode, *arg, batas=600):
    cdp = os.environ.get('LAB_CDP') or panen.konfig()['cdp']
    try:
        r = subprocess.run(['node', SKRIP_RAK, mode, *arg], capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=batas, env=dict(os.environ, NICHO_CDP=cdp))
    except subprocess.TimeoutExpired:           # 10 Nov: halaman CAPTCHA membuat skrip menggantung 600 dtk -> traceback
        return {'galat': 'lab_rak.js tidak selesai dalam %d dtk (halaman dashboard menggantung; cek CAPTCHA lewat noVNC)' % batas}
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def _kabar_bawaan(teks, **kw):
    from alat.lab import otomat            # impor malas: otomat mengimpor rak
    return otomat.kabar(teks, **kw)


KUNCI_TAHAN = 'lab_rak_tahan'


def tahan_rak(conn, nilai=..., hapus=False):
    """Rem KHUSUS Shopee (keadaan `lab_rak_tahan` di DB lab): hanya menghentikan pengisian rak, TIDAK menyentuh penunggu
    Threads. 8 Nov 16.2x: CAPTCHA "crawler_item" di dashboard affiliate; kalau dilaporkan ke penunggu yang sama, nimbrung &
    post Threads ikut berhenti padahal masalahnya hanya di Shopee. Dilepas lewat WA "lab lanjut"."""
    if hapus:
        conn.execute('DELETE FROM keadaan WHERE kunci = ?', (KUNCI_TAHAN,))
        conn.commit()
        return None
    if nilai is ...:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI_TAHAN,)).fetchone()
        return json.loads(r[0]) if r else None
    conn.execute('INSERT OR REPLACE INTO keadaan (kunci, nilai) VALUES (?, ?)', (KUNCI_TAHAN, json.dumps(nilai)))
    conn.commit()
    return nilai


def baca_rak(conn, mode, *arg, jalankan=jalankan_node, kabar_fn=_kabar_bawaan):
    """Dashboard affiliate: penunggu Threads harus NORMAL (konservatif) dan rem Shopee tidak terpasang -> node.
    CAPTCHA / login Shopee hilang -> rem Shopee + kabar WA; halaman Shopee TIDAK dinilai dengan pola penunggu Threads."""
    boleh, alasan = Penunggu(conn).boleh_aksi()
    if not boleh:
        raise Berhenti('mesin penunggu lab: ' + alasan)
    tahan = tahan_rak(conn)
    if tahan:
        raise Berhenti('rak ditahan sejak %s (%s); balas WA "lab lanjut" setelah CAPTCHA diselesaikan'
                       % (tahan.get('sejak'), tahan.get('alasan', '')[:120]))
    hasil = jalankan(mode, *arg)
    url = (hasil.get('url') or (hasil.get('halaman') or [{}])[-1].get('url') or '')[:200]
    if hasil.get('captcha') or re.search(r'/verify/|captcha|/login|/buyer/login', url, re.I):
        tahan_rak(conn, {'sejak': waktu.iso(waktu.sekarang()), 'alasan': 'CAPTCHA/login Shopee di %s' % url})
        kabar_fn(PESAN_CAPTCHA % url, kunci='lab-rak-captcha', jeda_ulang_jam=3)
        raise Berhenti('CAPTCHA/verifikasi Shopee affiliate di %s (rak ditahan, Threads tetap jalan)' % url)
    if hasil.get('galat'):
        raise Berhenti('galat baca dashboard affiliate: %s' % str(hasil['galat'])[:480])
    return hasil


def urai_komisi(teks):
    """'Komisi hingga 10%' -> 10.0, '1,5% (Rp917)' -> 1.5, None/'' -> None."""
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*%', str(teks or ''))
    return float(m.group(1).replace(',', '.')) if m else None


LABEL_KARTU = {'Sampel Gratis', 'Buat Link', 'Mall', 'Shopee Mall', 'Star', 'Star+', 'Star Plus'}


def urai_kartu(k):
    """Kartu mentah lab_rak.js -> dict rapi. Baris teks kartu (bila ada) jadi sumber utama; medan JS sebagai cadangan."""
    baris = [s.strip() for s in (k.get('baris') or []) if s and s.strip()]
    cari = lambda pola: next((s for s in baris if re.search(pola, s, re.I)), None)
    nama = next((s for s in baris if s not in LABEL_KARTU and not re.search(r'^Rp|terjual|^Komisi', s, re.I)), None)
    harga_teks = cari(r'^Rp\s?[\d.]') or k.get('harga_teks')
    terjual_teks = cari(r'terjual') or k.get('terjual_teks')
    komisi_teks = cari(r'^Komisi') or k.get('komisi_teks')
    try:
        harga = urai_harga(harga_teks)
    except ProdukTidakSah:
        harga = None
    return {'item_id': str(k.get('item_id') or '').strip() or None, 'nama': (nama or k.get('nama') or '').strip() or None,
            'harga_teks': harga_teks, 'harga': harga, 'terjual_teks': terjual_teks, 'terjual': urai_terjual(terjual_teks),
            'komisi_teks': komisi_teks, 'komisi': urai_komisi(komisi_teks), 'mall': bool(k.get('mall')),
            'sampel_gratis': bool(k.get('sampel_gratis')) or 'Sampel Gratis' in baris}


def urai_detail(d):
    """Detail mentah lab_rak.js -> {item_id, url_produk, rating, terjual_teks, harga_teks, komisi, xtra, estimasi}."""
    baris = [s.strip() for s in (d.get('baris') or []) if s and s.strip()]
    sosial = d.get('baris_komisi') or next((s for s in baris if s.startswith('Media Sosial\t')), None)
    kolom = [s.strip() for s in sosial.split('\t')] if sosial else []
    rating = d.get('rating') or next((s for s in baris if re.fullmatch(r'[0-5](\.\d)?', s)), None)
    try:
        rating = urai_rating(rating)
    except ProdukTidakSah:
        rating = None
    return {'item_id': str(d.get('item_id') or '').strip() or None,
            'url_produk': (d.get('url_produk') or '').split('?')[0] or None, 'rating': rating,
            'terjual_teks': d.get('terjual_teks') or next((s for s in baris if re.search('terjual', s, re.I)), None),
            'harga_teks': d.get('harga_teks') or next((s for s in baris if re.fullmatch(r'Rp\s?[\d.]+', s)), None),
            'komisi': (kolom[1] if len(kolom) > 1 else None) or d.get('komisi'),
            'xtra': (kolom[2] if len(kolom) > 2 else None) or d.get('xtra'),
            'estimasi': (kolom[3] if len(kolom) > 3 else None) or d.get('estimasi')}


def item_id_url(url):
    """Item ID dari URL produk Shopee: /product/<shop>/<item> atau ...-i.<shop>.<item>."""
    m = re.search(r'/product/\d+/(\d+)', url or '') or re.search(r'-i\.\d+\.(\d+)', url or '')
    return m.group(1) if m else None


def item_id_rak(conn):
    """Item ID semua produk di rak (aktif maupun nonaktif: yang dinonaktifkan tidak diambil ulang)."""
    ids = set()
    for r in daftar(conn, semua=True):
        i = item_id_url(r['url_produk']) or str(fakta(r).get('item_id') or '')
        if i:
            ids.add(i)
    return ids


def skor(k):
    return (k['komisi'] or 0) * math.log(max(k['terjual'] or 1, 1))


def saring(kartu, sudah, aturan):
    """Kartu rapi -> kandidat lolos saringan, urut skor (komisi x ln terjual) tertinggi."""
    keluar, lihat = [], set()
    for k in kartu:
        i = k['item_id']
        if not i or not k['nama'] or i in sudah or i in lihat:
            continue
        if k['harga'] is None or k['harga'] > aturan['harga_maks']:
            continue
        if k['terjual'] is None or k['terjual'] < aturan['terjual_min']:
            continue
        if k['komisi'] is None or k['komisi'] < aturan['komisi_min']:
            continue
        lihat.add(i)
        keluar.append(k)
    return sorted(keluar, key=lambda k: -skor(k))


def kata_bergilir(conn, kode, daftar_kata, maju=True):
    """Satu kata kunci per kategori per jalan, bergilir (indeks di tabel keadaan DB lab). `maju=False` = intip saja:
    `isi()` baru memajukan giliran sesudah pencarian BERHASIL (10 Nov: 2 jalan gagal karena CAPTCHA menghabiskan
    'piyama wanita katun' dan 'baju tidur wanita rayon' tanpa pernah dicari)."""
    if not daftar_kata:
        return None
    kunci = KUNCI_KATA + kode
    r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
    i = (json.loads(r['nilai']) if r else 0) % len(daftar_kata)
    if maju:
        conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                     (kunci, json.dumps((i + 1) % len(daftar_kata))))
        conn.commit()
    return daftar_kata[i]


def aturan_rak(ko):
    a = dict(RAK_BAWAAN)
    a.update({k: v for k, v in (ko.get('rak') or {}).items() if not k.startswith('_')})
    return a


def stok_aktif(conn):
    hitung = {}
    for r in daftar(conn):
        hitung[r['kode_kategori']] = hitung.get(r['kode_kategori'], 0) + 1
    return hitung


def kategori_tersedikit(conn, ko, n=None):
    """Kategori uji yang punya rak_kata, urut stok rak aktif paling sedikit (seri: urutan kategori_uji)."""
    n = n or aturan_rak(ko)['maks_kategori']
    calon = [k for k in ko.get('kategori_uji') or [] if (ko.get('rak_kata') or {}).get(k)]
    stok = stok_aktif(conn)
    return sorted(calon, key=lambda k: (stok.get(k, 0), calon.index(k)))[:n]


def _jeda_halaman(tidur):
    tidur(random.uniform(6, 11))


def isi(conn, kategori=None, maks=6, ko=None, jalankan=jalankan_node, tidur=time.sleep, kabar_fn=_kabar_bawaan,
        sekarang=None):
    """Isi rak dari Penawaran Produk. `kategori` = daftar kode (None = 2 kategori stok tersedikit). -> laporan per
    kategori. Berhenti (penunggu / CAPTCHA / pembatasan) diteruskan ke pemanggil."""
    siapkan(conn)
    if ko is None:
        from alat.lab import otomat         # impor malas: otomat mengimpor rak
        ko = otomat.konfig_otomat()
    aturan = aturan_rak(ko)
    kata_per_kat = ko.get('rak_kata') or {}
    peta = lablink.kategori_lab()
    kategori = list(dict.fromkeys(kategori or kategori_tersedikit(conn, ko)))[:aturan['maks_kategori']]
    sisa_detail = aturan['maks_detail']
    per_kat = max(1, min(maks, aturan['maks_detail'] // max(1, len(kategori))))
    laporan, halaman = [], 0
    for kode in kategori:
        if kode not in peta or not kata_per_kat.get(kode):
            laporan.append({'kategori': kode, 'status': 'lewat', 'alasan': 'kategori tanpa rak_kata di konfig'})
            continue
        if sisa_detail <= 0:
            laporan.append({'kategori': kode, 'status': 'lewat', 'alasan': 'batas %d halaman detail per jalan habis' %
                            aturan['maks_detail']})
            continue
        kata = kata_bergilir(conn, kode, kata_per_kat[kode], maju=False)
        if halaman:
            _jeda_halaman(tidur)
        h = baca_rak(conn, 'cari', kata, '--urut', 'terlaris', '--maks', str(aturan['kartu_dibaca']),
                     jalankan=jalankan, kabar_fn=kabar_fn)
        kata_bergilir(conn, kode, kata_per_kat[kode])         # pencarian berhasil -> giliran maju
        halaman += 1
        kartu = [urai_kartu(k) for k in h.get('kartu') or []]
        calon = saring(kartu, item_id_rak(conn), aturan)[:min(per_kat, sisa_detail)]
        lap = {'kategori': kode, 'kata': kata, 'kartu': len(kartu), 'lolos_saring': len(calon),
               'urut_dipakai': h.get('urut_dipakai'), 'disimpan': 0, 'ditolak': []}
        laporan.append(lap)
        if not calon:
            lap['status'] = 'kosong'
            continue
        _jeda_halaman(tidur)
        d = baca_rak(conn, 'detail', *[k['item_id'] for k in calon], jalankan=jalankan, kabar_fn=kabar_fn)
        halaman += 1
        sisa_detail -= len(calon)
        per_id = {x['item_id']: x for x in (urai_detail(y) for y in d.get('produk') or []) if x['item_id']}
        produk = []
        for k in calon:
            x = per_id.get(k['item_id'])
            if not x or not x['url_produk'] or item_id_url(x['url_produk']) != k['item_id']:
                lap['ditolak'].append((k['item_id'], 'detail tanpa url produk yang cocok'))
                continue
            produk.append({'url_produk': x['url_produk'], 'nama': k['nama'], 'kategori': peta[kode], 'kode_kategori': kode,
                           'harga_teks': k['harga_teks'] or x['harga_teks'], 'terjual_teks': k['terjual_teks'] or x['terjual_teks'],
                           'rating': x['rating'], 'komisi_teks': x['komisi'] or k['komisi_teks'], 'sumber': 'penawaran',
                           'fakta': {'item_id': k['item_id'], 'mall': k['mall'], 'sampel_gratis': k['sampel_gratis'],
                                     'komisi_xtra': x['xtra'], 'estimasi_komisi': x['estimasi'],
                                     'sumber': 'affiliate.shopee.co.id Penawaran Produk %s' % waktu.iso(
                                         sekarang or waktu.sekarang())[:10]}})
        s = simpan(conn, produk, sekarang)
        lap.update(status='disimpan', disimpan=s['disimpan'], id=s['id'], ditolak=lap['ditolak'] + s['ditolak'])
    return laporan


# ---------- baca tab yang dibuka pemilik (tanpa navigasi mesin) ----------

KATA_KATEGORI = (            # tebakan kode kategori dari nama produk (bisa ditimpa --kategori)
    # 13 Nov: + tas & elektronik kecil, dan kemeja/atasan (kebutuhan yang paling sering diminta tetapi belum ada di rak)
    ('taswan', r'\btas\b|ransel|backpack|tote ?bag|sling ?bag|shoulder ?bag|waist ?bag|dompet|pouch'),
    ('elek', r'power ?bank|earbuds|earphone|\btws\b|headset|hair ?dryer|catokan|magic ?com|rice cooker|blender|charger'),
    ('fasmus', r'hijab|jilbab|gamis|mukena|khimar|pashmina|abaya|tunik'),
    ('pakwan', r'piyama|baju tidur|daster|setelan wanita|kemeja|atasan wanita|blouse|dress|rok |celana wanita|kulot|cardigan|'
               r'one set|oversize|kaos wanita'),
    ('ibubayi', r'bayi|baby|anak |balita|popok|jumper'),
    ('rawcan', r'parfum|parfume|body mist|hair mist|\blip |lipstik|sunscreen|serum|skincare|lotion|sabun|shampo|lulur|bedak'),
    ('sepwan', r'sepatu|flatshoes|flat shoes|heels|sandal|sneaker|loafer'),
    ('rumah', r'sprei|seprai|selimut|bantal|tumbler|botol|rak |organizer|sisir|keramas|dapur|gantungan|lampu|kipas|handuk'))


def tebak_kode(nama):
    n = (nama or '').lower() + ' '
    return next((kode for kode, pola in KATA_KATEGORI if re.search(pola, n)), None)


def _nama_dari_detail(d, kartu):
    """Nama produk: dari kartu daftar (item sama) -> teks tautan produk -> baris terpanjang di awal halaman detail."""
    if kartu and kartu.get('nama'):
        return kartu['nama']
    if d.get('teks_tautan'):
        return d['teks_tautan'][:200]
    calon = [s for s in (d.get('baris') or [])[:40]
             if len(s) >= 20 and not re.search(r'^Rp|terjual|Komisi|Media Sosial|Shopee|Affiliate|\t', s, re.I)]
    return max(calon, key=len)[:200] if calon else None


def folder_media():
    """Folder foto produk asli, bersebelahan dengan DB lab (dipakai bersama folder kerja dan worktree mesin)."""
    return os.environ.get('LAB_MEDIA') or os.path.join(
        os.path.dirname(os.environ.get('LAB_DB') or os.path.join(AKAR, panen.konfig()['db'])), 'lab_media')


def unduh_foto(src, item_id, folder=None, buka=urllib.request.urlopen):
    """Unduh foto produk ASLI dari CDN gambar Shopee (alamatnya dibaca dari tab detail yang dibuka pemilik).
    Hanya host *.susercontent.com (CDN publik, bukan halaman Shopee); akhiran .webp dibuang supaya dapat JPEG utuh.
    -> jalur berkas .jpg, atau None bila gagal / bukan gambar."""
    try:
        u = urllib.parse.urlsplit(src or '')
    except ValueError:
        return None
    if u.scheme != 'https' or not (u.hostname or '').endswith('.susercontent.com') or not re.fullmatch(r'\d{1,20}', str(item_id)):
        return None
    bersih = urllib.parse.urlunsplit((u.scheme, u.netloc, re.sub(r'(_tn)?(\.webp)?$', '', u.path), '', ''))
    try:
        with buka(urllib.request.Request(bersih, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
            b = r.read(4_000_001)
    except (OSError, ValueError):
        return None
    if not (b[:3] == b'\xff\xd8\xff' and 5_000 < len(b) <= 4_000_000):       # JPEG saja, ukuran wajar
        return None
    folder = folder or folder_media()
    os.makedirs(folder, exist_ok=True)
    jalur = os.path.join(folder, '%s.jpg' % item_id)
    with open(jalur, 'wb') as f:
        f.write(b)
    return jalur


def isi_dari_tab(conn, kode=None, jalankan=jalankan_node, sekarang=None, unduh=unduh_foto):
    """Simpan produk dari halaman DETAIL Penawaran Produk yang sedang dibuka pemilik di Chrome lab (noVNC).
    Mesin tidak membuka halaman apa pun (rem `lab_rak_tahan` tidak relevan: tidak ada navigasi mesin).
    -> {'tab', 'kartu', 'detail', 'disimpan', 'id', 'ditolak', 'saran'}; `saran` = kartu di tab daftar yang lolos
    saringan tapi belum dibuka detailnya (untuk dibuka pemilik berikutnya)."""
    siapkan(conn)
    from alat.lab import otomat         # impor malas: otomat mengimpor rak
    ko = otomat.konfig_otomat()
    aturan, peta = aturan_rak(ko), lablink.kategori_lab()
    h = jalankan('tab')
    if h.get('galat'):
        raise Berhenti('galat baca tab dashboard affiliate: %s' % str(h['galat'])[:300])
    kartu = {k['item_id']: k for k in (urai_kartu(x) for x in h.get('kartu') or []) if k.get('item_id')}
    lap = {'tab': h.get('tab') or [], 'kata_tab': h.get('kata_tab'), 'kartu': len(kartu), 'detail': 0, 'disimpan': 0,
           'id': [], 'ditolak': [], 'saran': []}
    produk, dibuka = [], set()
    for mentah in h.get('produk') or []:
        x = urai_detail(mentah)
        lap['detail'] += 1
        if not x['item_id']:
            continue
        dibuka.add(x['item_id'])
        k = kartu.get(x['item_id'])
        nama = _nama_dari_detail(mentah, k)
        if not x['url_produk'] or item_id_url(x['url_produk']) != x['item_id']:
            lap['ditolak'].append((x['item_id'], 'halaman detail tanpa url produk yang cocok (belum selesai dimuat?)'))
            continue
        if not nama:
            lap['ditolak'].append((x['item_id'], 'nama produk tidak terbaca'))
            continue
        kd = kode or tebak_kode(nama) or ('lain' if 'lain' in peta else None)      # 13 Nov: jenis tak dikenal -> 'lain'
        if kd not in peta:
            lap['ditolak'].append((x['item_id'], 'kategori tidak dikenali dari nama "%s" (pakai --kategori)' % nama[:50]))
            continue
        produk.append({'url_produk': x['url_produk'], 'nama': nama, 'kategori': peta[kd], 'kode_kategori': kd,
                       'harga_teks': (k or {}).get('harga_teks') or x['harga_teks'],
                       'terjual_teks': (k or {}).get('terjual_teks') or x['terjual_teks'], 'rating': x['rating'],
                       'komisi_teks': x['komisi'] or (k or {}).get('komisi_teks'), 'sumber': 'penawaran',
                       'fakta': {'item_id': x['item_id'], 'mall': bool((k or {}).get('mall')),
                                 'sampel_gratis': bool((k or {}).get('sampel_gratis')), 'komisi_xtra': x['xtra'],
                                 'estimasi_komisi': x['estimasi'],
                                 'sumber': 'affiliate.shopee.co.id Penawaran Produk %s (tab dibuka pemilik)' % waktu.iso(
                                     sekarang or waktu.sekarang())[:10]}})
        src = next((g.get('src') for g in mentah.get('gambar') or [] if g.get('src')), None)
        foto = unduh(src, x['item_id']) if (src and unduh) else None
        if foto:                                # foto ASLI produk dari penjual, untuk gambar post produk
            produk[-1]['fakta'].update(foto=foto, foto_src=src)
            lap['foto'] = lap.get('foto', 0) + 1
        if mentah.get('video'):
            produk[-1]['fakta']['video_src'] = mentah['video'][0]
    s = simpan(conn, produk, sekarang)
    lap.update(disimpan=s['disimpan'], id=s['id'], ditolak=lap['ditolak'] + s['ditolak'])
    sudah = item_id_rak(conn)
    lap['saran'] = [{'nama': k['nama'], 'harga': k['harga_teks'], 'terjual': k['terjual_teks'], 'komisi': k['komisi_teks']}
                    for k in saring(list(kartu.values()), sudah | dibuka, aturan)[:6]]
    return lap


def isi_lewat_tab(conn, kata, kode=None, maks=4, jalankan=jalankan_node, sekarang=None, unduh=unduh_foto):
    """Cari `kata` di TAB Penawaran Produk yang dibuka pemilik, buka (Ctrl+klik) maks `maks` kartu yang lolos saringan,
    lalu simpan lewat `isi_dari_tab`. Mesin tidak membuka halaman sendiri; CAPTCHA/verifikasi -> Berhenti, tabnya
    dibiarkan terbuka untuk pemilik. -> laporan `isi_dari_tab` + {'kata', 'kartu_cari', 'dibuka'}."""
    siapkan(conn)
    from alat.lab import otomat         # impor malas: otomat mengimpor rak
    aturan = aturan_rak(otomat.konfig_otomat())
    h = jalankan('cari-tab', kata, '--urut', 'terlaris', '--maks', str(aturan['kartu_dibaca']))
    if h.get('captcha'):
        raise Berhenti('CAPTCHA/verifikasi Shopee saat mencari di tab pemilik: %s' % str(h.get('url'))[:120])
    if h.get('galat'):
        raise Berhenti('galat cari di tab pemilik: %s' % str(h['galat'])[:300])
    kartu = [urai_kartu(k) for k in h.get('kartu') or []]
    calon = saring(kartu, item_id_rak(conn), aturan)[:max(1, min(maks, aturan['maks_detail']))]
    dibuka = []
    if calon:
        b = jalankan('buka-tab', *[k['item_id'] for k in calon])
        dibuka = b.get('dibuka') or []
        if b.get('captcha'):
            raise Berhenti('CAPTCHA/verifikasi Shopee saat membuka produk (%d terbuka): %s' % (len(dibuka), str(b.get('url'))[:120]))
        if b.get('galat'):
            raise Berhenti('galat membuka produk di tab pemilik: %s' % str(b['galat'])[:300])
    lap = isi_dari_tab(conn, kode, jalankan=jalankan, sekarang=sekarang, unduh=unduh)
    lap.update(kata=kata, kartu_cari=len(kartu), lolos_saring=len(calon), dibuka=dibuka)
    return lap


# ---------- CLI ----------

def main(argv=None, conn=None, ko=None, jalankan=jalankan_node, tidur=time.sleep, kabar_fn=_kabar_bawaan):
    ap = argparse.ArgumentParser(prog='python -m alat.lab.rak', description='rak produk lab affiliate')
    sub = ap.add_subparsers(dest='perintah', required=True)
    t = sub.add_parser('tambah')
    t.add_argument('url')
    t.add_argument('--nama', required=True)
    t.add_argument('--kategori', required=True, help='nama kategori Shopee, mis. "Sepatu Wanita"')
    t.add_argument('--kode', help='kode kategori lab (menimpa pemetaan nama)')
    t.add_argument('--harga')
    t.add_argument('--terjual')
    t.add_argument('--rating')
    t.add_argument('--komisi')
    t.add_argument('--fakta', help='JSON objek atau teks bebas (fakta asli saja)')
    d = sub.add_parser('daftar')
    d.add_argument('--semua', action='store_true')
    sub.add_parser('nonaktif').add_argument('id', type=int)
    pl = sub.add_parser('pelajari', help='kartu kenal produk dari nama + foto asli penjual (model penglihat Vertex)')
    pl.add_argument('id', nargs='*', type=int)
    pl.add_argument('--ulang', action='store_true')
    s = sub.add_parser('isi', help='isi rak dari Penawaran Produk dashboard affiliate (Chrome lab)')
    s.add_argument('--kategori', help='kode kategori lab (bawaan: 2 kategori dengan stok rak aktif paling sedikit)')
    s.add_argument('--maks', type=int, default=6, help='kandidat per kategori (batas 8 halaman detail per jalan)')
    tb = sub.add_parser('tab', help='simpan produk dari halaman detail yang sedang dibuka pemilik di Chrome lab (baca saja)')
    tb.add_argument('--kategori', help='kode kategori lab untuk semua tab (bawaan: ditebak dari nama produk)')
    ct = sub.add_parser('cari-tab', help='cari kata kunci di tab Penawaran Produk yang dibuka pemilik, buka & simpan produknya')
    ct.add_argument('kata')
    ct.add_argument('--kategori', help='kode kategori lab (bawaan: ditebak dari nama produk)')
    ct.add_argument('--maks', type=int, default=4)
    arg = ap.parse_args(argv)
    conn = conn or buka()
    if arg.perintah in ('tab', 'cari-tab'):
        try:
            lap = (isi_dari_tab(conn, arg.kategori, jalankan=jalankan) if arg.perintah == 'tab'
                   else isi_lewat_tab(conn, arg.kata, arg.kategori, arg.maks, jalankan=jalankan))
            print(json.dumps(lap, ensure_ascii=False, indent=1))
        except Berhenti as e:
            print('BERHENTI:', e)
            sys.exit(2)
        return
    if arg.perintah == 'isi':
        try:
            for lap in isi(conn, [arg.kategori] if arg.kategori else None, arg.maks, ko=ko, jalankan=jalankan,
                           tidur=tidur, kabar_fn=kabar_fn):
                print(json.dumps(lap, ensure_ascii=False))
        except Berhenti as e:
            print('BERHENTI:', e)
            sys.exit(2)
        return
    if arg.perintah == 'pelajari':
        from alat.otak import VertexGemini
        print(json.dumps(pelajari(conn, VertexGemini(), set(arg.id) or None, arg.ulang), ensure_ascii=False))
        return
    if arg.perintah == 'tambah':
        try:
            h = simpan(conn, [{'url_produk': arg.url, 'nama': arg.nama, 'kategori': arg.kategori, 'kode_kategori': arg.kode,
                               'harga': arg.harga, 'harga_teks': arg.harga, 'terjual_teks': arg.terjual,
                               'rating': arg.rating, 'komisi_teks': arg.komisi, 'fakta': arg.fakta, 'sumber': 'manual'}])
        except ProdukTidakSah as e:
            h = {'disimpan': 0, 'ditolak': [(arg.url, str(e))], 'id': []}
        if h['ditolak']:
            print('DITOLAK:', h['ditolak'][0][1])
            sys.exit(1)
        print('disimpan #%d' % h['id'][0])
    elif arg.perintah == 'daftar':
        for r in daftar(conn, arg.semua):
            print('#%d %s[%s] %s · %s · ★%s · %s · komisi %s · dipakai %s\n   %s' % (
                r['id'], '' if r['aktif'] else '(nonaktif) ', r['kode_kategori'], r['nama'], r['harga_teks'] or r['harga'],
                r['rating'], r['terjual_teks'], r['komisi_teks'], r['terakhir_dipakai'] or '-', r['url_produk']))
    else:
        if not nonaktif(conn, arg.id):
            print('tidak ada produk #%d' % arg.id)
            sys.exit(1)
        print('produk #%d dinonaktifkan' % arg.id)


if __name__ == '__main__':
    main()
