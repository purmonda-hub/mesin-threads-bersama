"""Otomasi lab affiliate di VPS: panen -> nimbrung / post / balas -> pantau -> evaluasi -> brief berikutnya (lingkaran).

Perintah pemilik 8 Nov 2026 (rancangan docs/lab/rancangan-lab-affiliate.md §4):
  "kirim2 aja sekarang" · "di mix dengan post2 sendiri dan jangan lupa post topics" · "nimbrung beda limit jadi harus
  nimbrung di post rame" · "tetap coba kasih link ke post yang relevan" · frame umur target 1–6 jam · hari ini maks 10
  balasan ber-link · "pastikan hasil post nya ga keliatan ai" · "reply ... pilih dulu komen yg emg valuable" ·
  "evaluasi perbaiki next nya loop" · penalar = claude2.

  python -m alat.lab.otomat panen       3 kata kunci bergilir (tab Terbaru) + kata kebutuhan kategori rak + detail 6
  python -m alat.lab.otomat nimbrung    1 balasan ke post RAME umur 60–360 mnt (lengan A/B/C diseimbangkan)
  python -m alat.lab.otomat post        maks 1 post per jalan, hanya di slot konfig yang belum terisi; lalu balas_sendiri
                                        ber-link (Sub ID lab-YYMMDD-postN-<kat>-T|N). Topik = eksperimen (konfig
                                        otomat.topik_ab): T/N bergantian sampai tiap lengan punya min_per_lengan post
                                        matang (>=24 jam); lalu median klik (bila ada) / views +24 jam; lengan
                                        >= rasio_menang x lawan dipakai dengan peluang eksploitasi
  python -m alat.lab.otomat balas       komentar orang di post lab 48 jam: pilih yang bernilai, maks 3, umur >= 10 mnt
  python -m alat.lab.otomat pantau      angka post & balasan lab -> tabel angka_lab
  python -m alat.lab.otomat evaluasi    kiriman 24 jam + 3 pelajaran claude2 -> evaluasi_lab + WA  [--tanpa-wa]
  python -m alat.lab.otomat semua-uji   nimbrung & post mode uji (ketik lalu BUANG) untuk diperiksa manual
  python -m alat.lab.otomat rak         `rak isi` (alat/lab/rak.py) untuk 2 kategori dengan stok rak aktif paling sedikit:
                                        Penawaran Produk dashboard affiliate, baca saja; CAPTCHA -> penunggu pemilik + WA

Pengaman (selain semua pengaman alat/lab/kirim.py yang tidak bisa dilewati):
- keadaan `lab_jeda` di DB lab (diisi chat WA "lab jeda") -> nimbrung/post/balas/semua-uji/rak berhenti (kode 0); pantau &
  evaluasi tetap jalan;
- kunci flock /tmp/nicho-lab-chrome.lock (env LAB_KUNCI): satu aksi Chrome lab pada satu waktu (tunggu maks 30 mnt);
- mesin penunggu lab (Berhenti -> kode 2 + kabar WA); jawaban AI = data yang diperiksa kode (alat/lab/tulis.py);
- link HANYA dari link.rakit (affiliate ID lab + Sub ID unik); produk sama tidak dipasang 2x sehari (rak.layak).
Kabar WA (alat.kabar.kabarkan, akun 'sintenasmanee_', DB nicho = env LAB_KABAR_DB, bawaan <AKAR>/data/nicho.db): tiap
kiriman sukses, tiap gagal kirim, tiap Berhenti/otak gagal (alasan sama ditahan 1–3 jam), dan evaluasi malam.
Ringkasan tiap jalan masuk data/lab/otomat.jsonl.
"""
import argparse
import contextlib
import datetime as dt
import fcntl
import json
import os
import random
import re
import sys
import time

from alat import AKAR, waktu
from alat.baca import Berhenti, angka, spam
from alat.lab import arsip as labarsip
from alat.lab import jenjang as labjenjang
from alat.lab import klik as labklik
from alat.lab import kirim as labkirim
from alat.lab import link as lablink
from alat.lab import panen, rak
from alat.lab import tulis as labtulis
from alat.otak import OtakGagal, ambil_json

KUNCI_JEDA = 'lab_jeda'
JALUR_KUNCI = os.environ.get('LAB_KUNCI', '/tmp/nicho-lab-chrome.lock')
KUNCI_TUNGGU_DETIK = 1800
JALUR_LOG = os.path.join(AKAR, 'data', 'lab', 'otomat.jsonl')
# nilai ke-5 Sub ID link balasan sendiri di post = lengan topik post: 'T' (bertopik) / 'N' (tanpa topik), lihat topik_ab
LENGAN_TOPIK = labkirim.LENGAN_TOPIK
LENGAN_BALAS = 'K'                  # nilai ke-5 Sub ID untuk link di balasan komentar
MAKS_NODE = panen.MAKS_NODE_ARG

BAWAAN = {
    'jam_post': ['11:30', '19:30'], 'post_per_hari': 2,
    'kategori_uji': ['sepwan', 'pakwan', 'fasmus', 'rawcan', 'rumah', 'ibubayi'],
    'topik_aman': ['Rekomendasi Shopee', 'Fashion Threads'], 'topik_cadangan': None,
    'topik_warga': ['Anak Kos', 'Rumah Tangga', 'Curhat'], 'foto_post': False,
    'gerbang_produk': {'rating_min': 4.8, 'terjual_min': 1000, 'bpom_wajib': ['rawcan']},
    'panen': {'kata_terbaru': ['racun shopee', 'spill shopee', 'rekomendasi shopee'], 'per_jalan': 3,
              'kebutuhan_per_jalan': 2, 'gulir': 3, 'detail': 6},
    'kebutuhan': {},
    'nimbrung': {'jendela_mirror_jam': 6, 'umur_min_menit': 60, 'umur_maks_menit': 360, 'laju_min': 0.05,
                 'kandidat_per_jalan': 2, 'balasan_dibaca': 6},
    'balas': {'jam': 48, 'umur_komentar_min_menit': 10, 'maks_per_jalan': 3},
    'pantau': {'jam': 48, 'maks_detail': 8},
    'jenjang': dict(labjenjang.BAWAAN),
    'topik_ab': {'min_per_lengan': 4, 'rasio_menang': 1.3, 'eksploitasi': 0.8},
    'kata_hindari': [],
    'rak_kata': {},
    'rak': {'harga_maks': 150000, 'terjual_min': 1000, 'komisi_min': 5.0, 'maks_kategori': 2, 'maks_detail': 8,
            'kartu_dibaca': 30, 'per_kategori': 6},
}

SKEMA_OTOMAT = """
CREATE TABLE IF NOT EXISTS angka_lab (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    url        TEXT NOT NULL,              -- post / balasan milik lab
    waktu      TEXT NOT NULL,              -- ISO +07:00
    views      INTEGER,
    suka       INTEGER,
    balasan    INTEGER,
    repost     INTEGER,
    share      INTEGER,
    sumber     TEXT NOT NULL,              -- profil | post
    UNIQUE (url, waktu, sumber)
);
CREATE INDEX IF NOT EXISTS angka_lab_url ON angka_lab(url);
CREATE TABLE IF NOT EXISTS evaluasi_lab (     -- dibaca juga oleh chat WA ("lab evaluasi")
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu      TEXT NOT NULL,
    teks       TEXT NOT NULL,
    data_json  TEXT
);
CREATE TABLE IF NOT EXISTS nimbrung_lewat (   -- TS yang ditolak penulis/pemeriksa: tidak ditanyakan ulang
    url        TEXT PRIMARY KEY,
    waktu      TEXT NOT NULL,
    alasan     TEXT
);
CREATE TABLE IF NOT EXISTS balas_lab (        -- keputusan per komentar di post lab (dibalas / dilewati + alasan)
    komentar_url TEXT PRIMARY KEY,
    post_url     TEXT NOT NULL,
    akun         TEXT,
    teks         TEXT,
    waktu        TEXT NOT NULL,
    balas        INTEGER NOT NULL,
    alasan       TEXT,
    kirim_id     INTEGER
);
"""


class Sibuk(Exception):
    """Kunci Chrome lab dipegang proses lain lebih lama dari batas tunggu."""


# ---------- dasar ----------

def siapkan(conn):
    labkirim.siapkan(conn)
    rak.siapkan(conn)
    conn.executescript(SKEMA_OTOMAT)
    labjenjang.siapkan(conn)
    return conn


def buka(jalur=None):
    return siapkan(panen.buka(jalur))


def konfig_otomat(k=None):
    o = json.loads(json.dumps(BAWAAN))
    for kunci, nilai in ((k if k is not None else panen.konfig()).get('otomat') or {}).items():
        if kunci.startswith('_'):
            continue
        if isinstance(nilai, dict) and isinstance(o.get(kunci), dict):
            o[kunci].update(nilai)
        else:
            o[kunci] = nilai
    return o


def dijeda(conn):
    """Kunci `lab_jeda` di tabel keadaan DB lab (nilai JSON {"sejak": iso}), diisi chat WA."""
    r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI_JEDA,)).fetchone()
    if not r:
        return None
    try:
        return json.loads(r['nilai']) or {'sejak': '?'}
    except ValueError:
        return {'sejak': '?'}


def _keadaan(conn, kunci, nilai=...):
    if nilai is ...:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (kunci, json.dumps(nilai)))
    conn.commit()
    return nilai


def kabar(teks, kunci=None, jeda_ulang_jam=None):
    """Kabar singkat ke WA lewat antrean alat/kabar.py (DB nicho). Tidak pernah menggagalkan aksi lab."""
    try:
        from alat import db
        from alat import kabar as kabar_mod
        jalur = os.environ.get('LAB_KABAR_DB') or os.path.join(AKAR, 'data', 'nicho.db')
        c = db.buka(jalur)
        try:
            return kabar_mod.kabarkan(c, teks, akun=getattr(kabar_mod, 'AKUN_LAB', labkirim.akun_lab()), kunci=kunci,
                                      jeda_ulang_jam=jeda_ulang_jam)
        finally:
            c.close()
    except Exception as e:                      # kabar gagal = dicatat di log, aksi tetap jalan
        print('kabar WA gagal: %s' % str(e)[:200], file=sys.stderr)
        return None


@contextlib.contextmanager
def kunci_chrome(jalur=None, tunggu=KUNCI_TUNGGU_DETIK, tidur=time.sleep, jam=time.time):
    """flock eksklusif (sama dengan `flock /tmp/nicho-lab-chrome.lock`): satu aksi Chrome lab pada satu waktu."""
    jalur = jalur or os.environ.get('LAB_KUNCI') or JALUR_KUNCI
    with open(jalur, 'a') as f:
        batas = jam() + tunggu
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if jam() >= batas:
                    raise Sibuk('kunci Chrome lab dipakai proses lain > %d dtk' % tunggu)
                tidur(5)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _log(isi, jalur=JALUR_LOG):
    os.makedirs(os.path.dirname(jalur), exist_ok=True)
    with open(jalur, 'a', encoding='utf-8') as f:
        f.write(json.dumps(isi, ensure_ascii=False, default=str) + '\n')
    print(json.dumps(isi, ensure_ascii=False, default=str))


def _kirim(conn, *arg, **kw):
    """alat.lab.kirim.kirim (semua pengaman di sana); folder jejak dibaca saat dipanggil (tes mengarahkannya)."""
    return labkirim.kirim(conn, *arg, folder=labkirim.FOLDER, **kw)


def giliran(conn, kunci, daftar, n):
    """n butir berikutnya secara bergilir (indeks di tabel keadaan)."""
    daftar = list(dict.fromkeys(daftar))
    if not daftar or n <= 0:
        return []
    i = _keadaan(conn, kunci) or 0
    pilih = [daftar[(i + j) % len(daftar)] for j in range(min(n, len(daftar)))]
    _keadaan(conn, kunci, (i + len(pilih)) % len(daftar))
    return pilih


def hari(w):
    return w.astimezone(waktu.WIB).date()


def terkirim_hari_ini(conn, sekarang, jenis=None):
    return [r for r in labkirim.terkirim(conn, jenis) if hari(waktu.urai(r['waktu'])) == hari(sekarang)]


def pembuka_hari_ini(conn, sekarang):
    return sorted({labkirim.pembuka(r['teks']) for r in terkirim_hari_ini(conn, sekarang)} - {''})


def link_hari_ini(conn, sekarang):
    return sum(1 for r in terkirim_hari_ini(conn, sekarang, labkirim.JENIS_BALASAN) if labkirim.url_di(r['teks']))


def nomor_berikut(conn, kode_jenis, sekarang):
    """Nomor Sub ID berikutnya hari ini untuk jenis (post|nim|bal), dihitung dari semua catatan kirim_lab."""
    awal = 'lab-%s-%s' % (lablink._yymmdd(sekarang), kode_jenis)
    n = 0
    dipakai = [r['sub_id'] for r in conn.execute('SELECT sub_id FROM kirim_lab WHERE sub_id LIKE ?', (awal + '%',))]
    dipakai += [t.get('sub_id') for t in (_keadaan(conn, 'lab_susulan_tertunda') or [])]      # link yang masih antre
    for s in dipakai:
        m = re.match(r'lab-\d{6}-%s(\d+)-' % kode_jenis, s or '')
        if m:
            n = max(n, int(m.group(1)))
    return n + 1


def link_produk(conn, produk, kode_jenis, lengan, sekarang):
    """-> (link rakitan, sub_id teks). Nomor unik per hari per jenis."""
    sub = lablink.sub_id_untuk(kode_jenis, produk['kode_kategori'], lengan, nomor_berikut(conn, kode_jenis, sekarang),
                               sekarang)
    return lablink.rakit(produk['url_produk'], sub), '-'.join(sub)


def pelajaran_terakhir(conn):
    r = conn.execute('SELECT data_json FROM evaluasi_lab ORDER BY id DESC LIMIT 1').fetchone()
    if not r:
        return []
    try:
        return (json.loads(r['data_json'] or '{}').get('pelajaran') or [])[:3]
    except ValueError:
        return []


def angka_terakhir(conn, url):
    if not url:
        return {}
    r = conn.execute('SELECT * FROM angka_lab WHERE url = ? ORDER BY waktu DESC, (views IS NULL), id DESC LIMIT 1',
                     (url,)).fetchone()
    if not r:
        return {}
    views = r['views']
    if views is None:                     # snapshot profil tanpa views: ambil views terakhir dari halaman post
        v = conn.execute('SELECT views FROM angka_lab WHERE url = ? AND views IS NOT NULL ORDER BY waktu DESC LIMIT 1',
                         (url,)).fetchone()
        views = v['views'] if v else None
    return {'views': views, 'suka': r['suka'], 'balasan': r['balasan'], 'repost': r['repost'], 'share': r['share'],
            'waktu': r['waktu']}


TERBAIK_KALI, TERBAIK_VIEWS = 3, 30


def post_lab_terbaik(conn, sekarang, hari=7):
    """Post utama lab `hari` terakhir yang MENONJOL (>= 3x median post lain dan >= 30 views), cara yang sama dengan mesin
    nicho (pemilik 16 Nov: "hasil nicho.thori terlihat ada peningkatan, sebaiknya terapkan di labs"). -> dict | None"""
    sejak = sekarang - dt.timedelta(days=hari)
    diarsip = labarsip.url_diarsip(conn)
    baris = []
    for r in conn.execute("SELECT k.*, c.rubrik FROM kirim_lab k LEFT JOIN ciri_lab c ON c.kirim_id = k.id "
                          "WHERE k.jenis = 'post' AND k.uji = 0 AND k.status = 'terkirim' AND k.url_hasil IS NOT NULL"):
        if waktu.urai(r['waktu']) < sejak or r['url_hasil'] in diarsip:
            continue
        v = angka_terakhir(conn, r['url_hasil']).get('views')
        if v is not None:
            baris.append((v, r))
    if len(baris) < 2:
        return None
    v, r = max(baris, key=lambda x: x[0])
    lain = _median(x[0] for x in baris if x[1]['id'] != r['id'])
    if v < TERBAIK_VIEWS or v < TERBAIK_KALI * max(lain or 0, 1):
        return None
    return {'teks': r['teks'], 'views': v, 'median_post_lain': lain, 'rubrik': r['rubrik'], 'topik': r['topik'],
            'panjang': len(r['teks']), 'waktu': r['waktu']}


def post_lab_terakhir(conn, n=3):
    keluar = []
    for r in conn.execute("SELECT * FROM kirim_lab WHERE jenis = 'post' AND uji = 0 AND status = 'terkirim' "
                          'ORDER BY id DESC LIMIT ?', (n,)):
        keluar.append(dict({'teks': r['teks'], 'topik': r['topik'], 'waktu': r['waktu']}, **angka_terakhir(conn, r['url_hasil'])))
    return keluar


# ---------- penyaring TS ----------

KATA_ID = set('yang dan di ke ga gak nggak enggak aja kalo kalau udah sudah banget bgt aku gue gw kamu lu kalian ini itu '
              'buat untuk sama juga tapi karena soalnya bisa ada apa mau lagi kok sih deh dong kan jadi pas pernah belum '
              'yg dong murah beli rekomendasi'.split())
KATA_EN = set('the and you is are to of for with my your this that what have has was were be it i me we they'.split())


def bahasa_indonesia(teks):
    kata = re.findall(r"[a-z']+", (teks or '').lower())
    n_id, n_en = sum(k in KATA_ID for k in kata), sum(k in KATA_EN for k in kata)
    return n_id >= 1 and n_id > n_en


def aman(teks, hindari):
    """Bukan politik/duka/kriminal/SARA (kata hindari konfig, dicek sebagai potongan teks huruf kecil)."""
    t = ' %s ' % re.sub(r'\s+', ' ', (teks or '').lower())
    return not any(k.lower() in t for k in hindari)


def kandidat_nimbrung(conn, sekarang, ko, akun_lab):
    """TS dari mirror (snapshot <= jendela jam): umur 60–360 mnt, RAME (laju suka+balasan per menit >= ambang),
    aman, berbahasa Indonesia, bukan milik lab, belum dinimbrungi/dilewati. Urut laju tertinggi."""
    no = ko['nimbrung']
    sejak = panen.iso_utc(sekarang - dt.timedelta(hours=no['jendela_mirror_jam']))
    sudah, akun_baru = set(), set()
    batas_akun = sekarang - dt.timedelta(hours=no.get('akun_sama_jeda_jam', 24))
    for r in conn.execute("SELECT target_url, waktu FROM kirim_lab WHERE jenis = 'nimbrung' AND uji = 0 "
                          "AND status = 'terkirim'"):
        sudah.add(r['target_url'])
        if waktu.urai(r['waktu']) >= batas_akun:
            akun_baru.add(labkirim.kanon_target(r['target_url'] or '')[1])
    lewat = {r['url'] for r in conn.execute('SELECT url FROM nimbrung_lewat')}
    relevan = kata_relevan(conn, ko)
    keluar = []
    for r in panen.terakhir_per_url(conn, sejak):
        terbit = panen.urai_utc(r['terbit'])
        if r['akun'] == akun_lab or not terbit or not (r['teks'] or '').strip():
            continue
        if r['akun'] in akun_baru:          # 8 Nov 15.41: dua nimbrung beruntun ke akun yang sama -> maks 1x/24 jam
            continue
        url = labkirim.kanon_target(r['url'])[0]
        if not url or url in sudah or url in lewat:
            continue
        umur = (sekarang - terbit).total_seconds() / 60
        if not no['umur_min_menit'] <= umur <= no['umur_maks_menit']:
            continue
        lj = panen.laju(r)
        if lj < no['laju_min']:
            continue
        if (r['balasan'] or 0) >= no.get('balasan_maks', 10 ** 9):      # sudah penuh: balasan baru tenggelam (aturan Sekar < 100)
            continue
        if not aman(r['teks'], ko['kata_hindari']) or not bahasa_indonesia(r['teks']):
            continue
        if penjual(r):                      # 12 Nov: utas milik penjual/affiliator bukan tempat orang mencari solusi
            continue
        cocok = kata_cocok(relevan, r['teks'])
        keluar.append({'url': url, 'akun': r['akun'], 'teks': r['teks'], 'umur_menit': round(umur), 'laju': lj,
                       'suka': r['suka'] or 0, 'balasan': r['balasan'] or 0, 'relevan': cocok[:5],
                       'rak': [k for k in cocok if k not in KATA_UMUM_RELEVAN][:5], 'butuh': butuh(r['teks'])})
    # Post yang nyambung ke kategori/produk rak SELALU didahulukan (semua kandidat sudah lolos ambang rame), supaya lengan
    # A/B punya kesempatan; post rame lain jadi cadangan (lengan C). 8 Nov: dua nimbrung pertama jatuh ke post kuliner
    # yang tidak nyambung ke produk mana pun.
    # Utas BESAR (12 Nov): keluhan/permintaan yang sudah ratusan suka/balasan boleh lebih tua (sampai `umur_maks_jam`)
    besar = no.get('besar')
    if besar:
        ada = {x['url']: x for x in keluar}
        for r in panen.terakhir_per_url(conn, panen.iso_utc(sekarang - dt.timedelta(hours=besar['umur_maks_jam']))):
            terbit = panen.urai_utc(r['terbit'])
            if r['akun'] == akun_lab or r['akun'] in akun_baru or not terbit or not (r['teks'] or '').strip():
                continue
            if (r['suka'] or 0) < besar['suka_min'] and (r['balasan'] or 0) < besar['balasan_min']:
                continue
            url = labkirim.kanon_target(r['url'])[0]
            if not url or url in sudah or url in lewat:
                continue
            umur = (sekarang - terbit).total_seconds() / 60
            if not no['umur_min_menit'] <= umur <= besar['umur_maks_jam'] * 60:
                continue
            if penjual(r) or not butuh(r['teks']) or not aman(r['teks'], ko['kata_hindari']) or not bahasa_indonesia(r['teks']):
                continue
            if url in ada:
                ada[url]['besar'] = True
                continue
            cocok = kata_cocok(relevan, r['teks'])
            keluar.append({'url': url, 'akun': r['akun'], 'teks': r['teks'], 'umur_menit': round(umur), 'laju': panen.laju(r),
                           'suka': r['suka'] or 0, 'balasan': r['balasan'] or 0, 'relevan': cocok[:5],
                           'rak': [k for k in cocok if k not in KATA_UMUM_RELEVAN][:5], 'butuh': True, 'besar': True})
    return sorted(keluar, key=lambda x: (0 if x.get('besar') else 1, kelas_kandidat(x), -(x['suka'] + x['balasan'])
                                         if x.get('besar') else -x['laju']))


POLA_JUALAN = re.compile(r'shopee\.co|s\.shopee|shope\.ee|link di bio|cek bio|cek komen|link di komen|keranjang kuning|'
                         r'\bco di\b|checkout di|klik link|\bready stock\b|\bopen po\b|\bwa\.me\b|toko shopee|racun shopee|'
                         r'bahaya buat (?:saldo|dompet)', re.I)
POLA_MASALAH = re.compile(r'\b(gerah|panas banget|kepanasan|lecet|pegel|pegal|sakit kaki|bau\b|cepet ilang|cepat hilang|'
                          r'ga tahan lama|gak tahan lama|susah cari|susah nyari|bingung|capek cari|kesel|sebel|nyesel|'
                          r'zonk|kekecilan|kegedean|ga muat|gak muat|rontok|gatel|gatal|melar|luntur|cepet rusak|cepat rusak|'
                          r'ada yang tau|ada yg tau|gimana caranya|solusi|saran dong|minta saran)\b', re.I)


def penjual(r):
    """Post yang menawarkan barang (link Shopee di post/balasan sendiri, atau kalimat lapak)."""
    try:
        berlink = bool(r['shopee']) or (r['letak_link'] or 'tidak_ada') != 'tidak_ada'
    except (IndexError, KeyError):
        berlink = False
    return berlink or bool(POLA_JUALAN.search(r['teks'] or ''))


def butuh(teks):
    """Orang ini sedang meminta rekomendasi atau mengeluhkan masalah (bukan sekadar bercerita)."""
    t = (teks or '').lower()
    return bool(labtulis.POLA_PERMINTAAN.search(t) or POLA_MASALAH.search(t))


def kelas_kandidat(c):
    """0 = mengeluh/meminta DAN menyebut kata produk/kebutuhan rak; 1 = salah satunya (atau kata belanja umum);
    2 = ramai saja. Kecil didahulukan."""
    rak_cocok = c.get('rak') if 'rak' in c else c.get('relevan')
    return 0 if (c.get('butuh') and rak_cocok) else 1 if (c.get('butuh') or c.get('relevan')) else 2


PENGIKUT_BESAR, PENGIKUT_SEDANG = 1000, 300
# Kata di nama produk yang bukan ciri barang (12 Nov: "harian", "dengan", "style" membuat utas protein harian dan
# lifestyle dianggap nyambung ke rak)
KATA_NAMA_UMUM = frozenset((
    'dengan', 'untuk', 'harian', 'seharian', 'style', 'dewasa', 'bahan', 'premium', 'motif', 'random', 'ukuran', 'import',
    'cewek', 'cowok', 'perempuan', 'remaja', 'lembut', 'nyaman', 'halus', 'lucu', 'aesthetic', 'portable', 'special',
    'edition', 'seller', 'gudang', 'tidak', 'saja', 'bisa', 'tahan', 'aroma', 'manis', 'unisex', 'model', 'terbaru',
    'original', 'murah', 'promo', 'ready', 'stock', 'paket', 'gratis', 'bonus', 'pilihan', 'varian', 'dipakai'))


def kata_cocok(relevan, teks):
    """Kata/frasa `relevan` yang muncul di teks sebagai kata utuh (bukan potongan: 'style' tidak cocok di 'lifestyle')."""
    t = ' %s ' % re.sub(r'[^a-z0-9]+', ' ', (teks or '').lower())
    return sorted(k for k in relevan if ' %s ' % re.sub(r'[^a-z0-9]+', ' ', k).strip() in t)


PRODUK_PER_BRIEF = 20


def pilih_produk(layak, teks, n=PRODUK_PER_BRIEF):
    """`n` produk untuk brief penulis: yang kategorinya sama dengan barang yang dibicarakan utas dan yang nama produknya
    memuat kata dari utas didahulukan; sisanya urutan rak (paling lama tidak dipakai)."""
    kode = rak.tebak_kode(teks)
    kata = set(re.findall(r'[a-z]{4,}', (teks or '').lower())) - KATA_NAMA_UMUM

    def nilai(p):
        nama = set(re.findall(r'[a-z]{4,}', ('%s %s' % (p['nama'], rak.teks_kenal(p))).lower())) - KATA_NAMA_UMUM
        return 2 * len(nama & kata) + (1 if kode and p['kode_kategori'] == kode else 0)
    urut = sorted(enumerate(layak), key=lambda x: (-nilai(x[1]), x[0]))
    return [p for _, p in urut[:n]]


def pengikut_dari_teks(teks):
    """'2,961 followers' / '25.6K followers' / '1,2 rb pengikut' -> int; tidak terbaca -> None."""
    m = re.search(r'([\d.,]+)\s*([KkMm]|rb|jt)?', teks or '')
    if not m:
        return None
    satuan = {'rb': 'K', 'jt': 'M'}.get((m.group(2) or '').lower(), (m.group(2) or '').upper())
    return angka((m.group(1).replace(',', '.') if satuan else m.group(1)) + satuan)


def utamakan_akun_besar(conn, calon, ko, baca, sekarang, tidur=time.sleep):
    """Dahulukan TS dari akun berpengikut banyak di antara kandidat teratas.

    Evaluasi 11 Nov (28 balasan lab, docs/lab/evaluasi-balasan-2147-views.md): views balasan kita ~ 1% dari views AKHIR
    utasnya (median 0,85%), jadi yang menentukan adalah apakah utas itu masih akan membesar. Satu-satunya tanda yang
    tersedia saat memilih dan berhubungan dengan itu: pengikut penulis TS (rho 0,48 dengan views akhir utas). 4 utas dari
    akun >= 1.000 pengikut memberi balasan kita 49-2.147 views (median 60); 22 utas dari akun lebih kecil median 5.
    Pengikut dibaca dari profil (maks `baca_profil` akun per jalan, tersimpan di mirror_akun, dipakai ulang 14 hari).
    Urutan baru hanya untuk `cek_pengikut` kandidat teratas: nyambung produk dulu, lalu akun besar, lalu laju."""
    no = ko['nimbrung']
    n = no.get('cek_pengikut', 6)
    atas, sisa = calon[:n], calon[n:]
    if not atas:
        return calon
    sejak = panen.iso_utc(sekarang - dt.timedelta(days=14))

    def tahu():
        return {r['akun']: pengikut_dari_teks(r['pengikut_teks']) for r in conn.execute(
            'SELECT akun, pengikut_teks FROM mirror_akun WHERE diambil >= ? ORDER BY diambil', (sejak,))}
    kenal = tahu()
    belum = list(dict.fromkeys(c['akun'] for c in atas if c['akun'] and c['akun'] not in kenal))[:no.get('baca_profil', 4)]
    if belum:
        h = panen.baca_lab(conn, 'profil', *belum, jalankan=baca)
        for p in h.get('profil') or []:
            if p.get('akun'):
                panen.simpan_profil(conn, p, panen.iso_utc(sekarang))
        kenal = tahu()
        panen.jeda_antar(tidur)
    for c in atas:
        c['pengikut'] = kenal.get(c['akun'])
    tingkat = lambda c: 2 if (c.get('pengikut') or 0) >= PENGIKUT_BESAR else 1 if (c.get('pengikut') or 0) >= PENGIKUT_SEDANG else 0
    return sorted(atas, key=lambda c: (0 if c.get('besar') else 1, kelas_kandidat(c), -tingkat(c), -c['laju'])) + sisa


KATA_UMUM_RELEVAN = ('shopee', 'checkout', 'racun', 'spill', 'rekomendasi', 'rekomendasiin', 'recommend', 'link',
                     'beli di mana', 'beli dimana', 'worth it', 'murah')


def kata_relevan(conn, ko):
    """Kata penanda post yang nyambung ke produk: kata umum belanja + kata kebutuhan/rak per kategori uji + kata nama
    produk rak aktif (>= 5 huruf). Huruf kecil."""
    kata = set(KATA_UMUM_RELEVAN)
    for kode in ko.get('kategori_uji') or []:
        for frasa in (ko.get('kebutuhan') or {}).get(kode, []) + (ko.get('rak_kata') or {}).get(kode, []):
            if isinstance(frasa, str):
                kata.update(w for w in frasa.lower().split() if len(w) >= 4 and w not in ('rekomendasi', 'wanita'))
    try:
        for r in conn.execute('SELECT nama FROM rak WHERE aktif = 1'):
            kata.update(w for w in re.findall(r'[a-z]{5,}', (r['nama'] or '').lower())
                        if w not in ('wanita', 'sepatu', 'warna', 'korea', 'mewah', 'elegan') and w not in KATA_NAMA_UMUM)
    except Exception:
        pass
    return kata


def segarkan_mirror(conn, ko, baca, sekarang, tidur=time.sleep):
    """Baca beranda + 2 pencarian keluhan (tab Terbaru) TEPAT sebelum memilih utas, supaya kandidatnya utas yang baru
    terbit. 12 Nov: panen jalan di menit :00 dan nimbrung di :35, jadi tanpa ini utas termuda yang terlihat sudah berumur
    35-55 menit lebih tua saat dibalas; masuk telat = balasan tenggelam (catatan Sekar + data lab)."""
    p = ko['panen']
    panen.beranda(conn, min(p.get('beranda_gulir', 4), 3), jalankan=baca, sekarang=sekarang)
    kode_aktif = sorted({r['kode_kategori'] for r in rak.daftar(conn)})
    masalah = [k for kode in kode_aktif for k in ((ko.get('masalah') or {}).get(kode) or []) if isinstance(k, str)]
    kata = giliran(conn, 'lab_kata_segar', masalah + [k for kode in kode_aktif for k in (ko['kebutuhan'].get(kode) or [])], 2)
    if kata:
        panen.jeda_antar(tidur)
        panen.cari(conn, kata, gulir=2, jalankan=baca, tidur=tidur, sekarang=sekarang, terbaru=True)
    panen.jeda_antar(tidur)


def tandai_lewat(conn, url, alasan, sekarang):
    conn.execute('INSERT OR REPLACE INTO nimbrung_lewat (url, waktu, alasan) VALUES (?, ?, ?)',
                 (url, waktu.iso(sekarang), (alasan or '')[:300]))
    conn.commit()


# ---------- penyeimbang lengan ----------

def hitung_lengan(conn, sekarang):
    h = {l: 0 for l in labkirim.LENGAN}
    for r in terkirim_hari_ini(conn, sekarang, 'nimbrung'):
        if r['lengan'] in h:
            h[r['lengan']] += 1
    return h


def urutan_lengan(hitung=None):
    """A, B, C tetap. Dulu lengan yang paling sedikit hari itu didahulukan (uji A/B/C), sehingga balasan dipaksa tanpa link
    walau produknya cocok. Pemilik 12 Nov: "kasih link produk yang sesuai problem dia" -> link dipakai setiap kali ada
    produk yang cocok (A bila diminta, B bila tidak); C hanya bila tidak ada produk yang cocok atau jatah link habis."""
    return list(labkirim.LENGAN)


def syarat_lengan(lengan, permintaan_ok, produk_ok, link_boleh=True):
    if lengan == 'A':
        return link_boleh and permintaan_ok and produk_ok
    if lengan == 'B':
        return link_boleh and produk_ok
    return True


def pilih_lengan(hitung, permintaan_ok, produk_ok, link_boleh=True):
    for l in urutan_lengan(hitung):
        if syarat_lengan(l, permintaan_ok, produk_ok, link_boleh):
            return l
    return 'C'


# ---------- panen ----------

def jalan_panen(conn, sekarang=None, baca=panen.jalankan_node, tidur=time.sleep, ko=None, akun_lab=None, **_):
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    akun_lab = akun_lab or labkirim.akun_lab()
    p = ko['panen']
    kata = giliran(conn, 'lab_kata_terbaru', p['kata_terbaru'], p['per_jalan'])
    kode_aktif = sorted({r['kode_kategori'] for r in rak.daftar(conn)})
    kebutuhan = [k for kode in kode_aktif for k in (ko['kebutuhan'].get(kode) or [])]
    kata += [k for k in giliran(conn, 'lab_kata_kebutuhan', kebutuhan, p['kebutuhan_per_jalan']) if k not in kata]
    masalah = [k for kode in kode_aktif for k in ((ko.get('masalah') or {}).get(kode) or []) if isinstance(k, str)]
    if masalah and p.get('masalah_per_jalan'):     # 12 Nov: cari keluhan pembeli yang bisa dijawab produk rak
        kata += [k for k in giliran(conn, 'lab_kata_masalah', masalah, p['masalah_per_jalan']) if k not in kata]
    lap = panen.cari(conn, kata, gulir=p['gulir'], jalankan=baca, tidur=tidur, sekarang=sekarang, terbaru=True)
    if p.get('top_per_jalan') and (masalah or kebutuhan):
        # 12 Nov: tab Teratas untuk menemukan utas keluhan/permintaan yang SUDAH besar (ratusan ribu views)
        panen.jeda_antar(tidur)
        teratas = giliran(conn, 'lab_kata_teratas', masalah + kebutuhan, p['top_per_jalan'])
        lap += [('teratas: ' + a, b, c) for a, b, c in panen.cari(conn, teratas, gulir=p['gulir'], jalankan=baca, tidur=tidur,
                                                                   sekarang=sekarang, terbaru=False)]
    if p.get('beranda_gulir', 4):
        panen.jeda_antar(tidur)
        n, b = panen.beranda(conn, p.get('beranda_gulir', 4), jalankan=baca, sekarang=sekarang)
        lap.append(('beranda', n, b))
    panen.jeda_antar(tidur)
    det = panen.detail(conn, p['detail'], jalankan=baca, sekarang=sekarang, akun_lab=akun_lab)
    return {'status': 'dibaca', 'cari': [{'kata': k, 'terbaca': n, 'baru': b} for k, n, b in lap], 'detail': len(det)}


# ---------- nimbrung ----------

def baca_ts(conn, url, baca, sekarang, akun_lab, n_balasan):
    """Halaman TS (hanya membaca) -> (ts, balasan_teratas, lab_sudah_ada). Snapshot ikut disimpan ke mirror."""
    h = panen.baca_lab(conn, 'post', url, jalankan=baca)
    d = (h.get('post') or [{}])[0]
    utama = d.get('utama') or {}
    if utama:
        utama = dict(utama, views=angka(d.get('views')) if d.get('views') else None)
    if d:
        panen.simpan_detail(conn, d, panen.iso_utc(sekarang))
    semua = d.get('balasan') or []
    lab_ada = any(b.get('akun') == akun_lab for b in semua)
    skor = lambda b: (angka((b.get('angka') or {}).get('Like')) or 0) + 3 * (angka((b.get('angka') or {}).get('Reply')) or 0)
    teratas = sorted([b for b in semua if (b.get('teks') or '').strip()], key=lambda b: -skor(b))[:n_balasan]
    return utama, [{'akun': b.get('akun'), 'teks': (b.get('teks') or '')[:300],
                    'suka': angka((b.get('angka') or {}).get('Like')) or 0,
                    'balasan': angka((b.get('angka') or {}).get('Reply')) or 0} for b in teratas], lab_ada


def nimbrung(conn, sekarang=None, baca=panen.jalankan_node, kirim_node=labkirim.jalankan_node, otak=None,
             kabar_fn=kabar, ko=None, uji=False, batas=None, akun_lab=None, tidur=time.sleep, **_):
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    batas = batas or labkirim.muat_batas()
    akun_lab = akun_lab or labkirim.akun_lab()
    j = dijeda(conn)
    if j:
        return {'status': 'dijeda', 'alasan': 'lab dijeda pemilik sejak %s' % j.get('sejak')}
    if not uji:                                            # link susulan yang belum terpasang (alamat komentar baru ketemu)
        selesaikan_susulan(conn, sekarang, kirim_node, kabar_fn, batas)
    ok, alasan = labkirim.boleh_kirim(conn, 'nimbrung', '', sekarang, batas, uji=uji)
    if not ok:
        return {'status': 'ditahan', 'alasan': alasan}
    susulan_on = bool(ko['nimbrung'].get('link_susulan'))
    if ko['nimbrung'].get('segarkan') and not uji:
        segarkan_mirror(conn, ko, baca, sekarang, tidur)
    calon = kandidat_nimbrung(conn, sekarang, ko, akun_lab)
    if not calon:
        return {'status': 'kosong', 'alasan': 'tidak ada TS rame umur %d–%d mnt di mirror %d jam terakhir' % (
            ko['nimbrung']['umur_min_menit'], ko['nimbrung']['umur_maks_menit'], ko['nimbrung']['jendela_mirror_jam'])}
    calon = utamakan_akun_besar(conn, calon, ko, baca, sekarang, tidur)
    hitung = hitung_lengan(conn, sekarang)
    link_boleh = link_hari_ini(conn, sekarang) < batas['per_hari']['link_balasan']
    rak_layak = rak.layak(conn, sekarang, ko['gerbang_produk'], ko['kategori_uji'])
    produk = rak_layak[:PRODUK_PER_BRIEF]
    per_id = {p['id']: p for p in produk}
    pembuka = pembuka_hari_ini(conn, sekarang)
    dicoba = []
    # Evaluasi berjenjang (14 Nov): di ember pengikut yang terbukti sepi, balasan TANPA LINK dijatah per hari. Kandidat yang
    # tidak nyambung ke rak (pasti tanpa link) dilewati sebelum halamannya dibuka; yang nyambung tetap ditulis, dan baru
    # ditolak bila penulis ternyata tidak memasang link.
    aturan_j = labjenjang.aturan(ko)
    gj = labjenjang.gerbang(conn, sekarang, aturan_j)

    def dijatah(c):
        return labjenjang.ember(c.get('pengikut')) in gj['batasi'] and gj['sisa'] <= 0
    dibuka = 0
    for c in calon:
        if dibuka >= ko['nimbrung']['kandidat_per_jalan']:
            break
        if dijatah(c) and not c.get('rak'):
            dicoba.append({'ts': c['url'], 'lewat': 'jenjang: %s, tanpa produk yang nyambung, jatah %d/hari habis' % (
                labjenjang.NAMA_EMBER[labjenjang.ember(c.get('pengikut'))], aturan_j['jatah_sepi_per_hari'])})
            continue
        if dibuka:
            panen.jeda_antar(tidur)
        dibuka += 1
        utama, teratas, lab_ada = baca_ts(conn, c['url'], baca, sekarang, akun_lab, ko['nimbrung']['balasan_dibaca'])
        terbit = panen.urai_utc(utama.get('terbit'))
        umur = round((sekarang - terbit).total_seconds() / 60) if terbit else c['umur_menit']
        besar = ko['nimbrung'].get('besar') if c.get('besar') else None
        views_ts = utama.get('views')
        if besar and views_ts is not None and views_ts < besar['views_min']:
            besar = None                     # ternyata belum ratusan ribu views: diperlakukan sebagai utas biasa
        c['besar'] = bool(besar)
        if lab_ada:
            alasan = 'lab sudah ada di balasan TS'
        elif not ko['nimbrung']['umur_min_menit'] <= umur <= (besar['umur_maks_jam'] * 60 if besar
                                                               else ko['nimbrung']['umur_maks_menit']):
            alasan = 'umur TS %d mnt di luar rentang%s' % (umur, ' (views %s, belum utas besar)' % views_ts
                                                        if c.get('besar') is False and views_ts is not None else '')
        elif not aman(' '.join([utama.get('teks') or c['teks']] + [b['teks'] for b in teratas]), ko['kata_hindari']):
            alasan = 'TS/balasan memuat kata hindari'
        else:
            alasan = None
        if alasan:
            if not uji:
                tandai_lewat(conn, c['url'], alasan, sekarang)
            dicoba.append({'ts': c['url'], 'lewat': alasan})
            continue
        ts_teks = utama.get('teks') or c['teks']
        sumber = '\n'.join([ts_teks] + [b['teks'] for b in teratas])
        # produk yang disodorkan ke penulis = yang paling nyambung dengan utas INI (15 Nov: dulu 20 produk yang paling lama
        # tidak dipakai, apa pun utasnya; rak 145 produk -> yang cocok sering tidak ikut, 14 dari 16 balasan jadi tanpa link)
        produk = pilih_produk(rak_layak, sumber)
        per_id = {p['id']: p for p in produk}
        cache = {}

        def link_untuk(pid, lengan):
            if (pid, lengan) not in cache:
                cache[(pid, lengan)] = link_produk(conn, per_id[pid], 'nim', lengan, sekarang)
            return cache[(pid, lengan)][0]
        data = {'ts': {'akun': c['akun'], 'teks': ts_teks, 'umur_menit': umur, 'suka': c['suka'], 'balasan': c['balasan']},
                'balasan_teratas': teratas, 'produk': [rak.untuk_ai(p) for p in produk],
                'urutan_lengan': urutan_lengan(hitung), 'link_boleh': link_boleh, 'pembuka_hari_ini': pembuka,
                'pelajaran': pelajaran_terakhir(conn)}
        if susulan_on:
            data['link_susulan'] = True
            data['label_affiliate'] = bool(ko['nimbrung'].get('label_affiliate', True))
        otak = otak or labtulis.buat_otak(conn)
        obj, tolak = labtulis.tulis_nimbrung(otak, data, sumber, set(per_id),
                                             lambda p_ok, pr_ok: pilih_lengan(hitung, p_ok, pr_ok, link_boleh),
                                             link_untuk, pembuka, susulan=susulan_on)
        if obj is not None and obj['ikut'] and c.get('besar') and obj['lengan'] == 'C':
            # pemilik 12 Nov: utas ratusan ribu views hanya dimasuki bila link-nya bisa dipasang (ada produk yang cocok)
            obj = dict(obj, ikut=False, alasan='utas besar tetapi tidak ada produk rak yang cocok dengan masalahnya')
        if obj is not None and obj['ikut'] and obj['lengan'] == 'C' and dijatah(c):
            obj = dict(obj, ikut=False, alasan='jenjang: balasan tanpa link ke %s dijatah %d/hari dan jatahnya habis' % (
                labjenjang.NAMA_EMBER[labjenjang.ember(c.get('pengikut'))], aturan_j['jatah_sepi_per_hari']))
        if obj is None or not obj['ikut']:
            alasan = ('pemeriksa menolak 2x: ' + '; '.join(tolak)) if obj is None else ('penulis: ' + obj['alasan'])
            if not uji:
                tandai_lewat(conn, c['url'], alasan, sekarang)
            dicoba.append({'ts': c['url'], 'lewat': alasan[:200]})
            continue
        lengan, pid = obj['lengan'], obj['produk_id']
        teks, sub_id = obj['teks'], None
        kategori = per_id[pid]['kode_kategori'] if pid in per_id else None
        lengan_kirim, sub_kirim, teks_susulan = lengan, None, None
        if lengan in ('A', 'B'):
            link_untuk(pid, lengan)
            link, sub_id = cache[(pid, lengan)]
            if susulan_on:
                # pemilik 16 Nov: link di balasan SUSULAN di bawah komentar sendiri, komentarnya tanpa link (lengan S)
                teks, pengantar = labtulis.pisah_susulan(teks)
                teks_susulan = (pengantar + '\n' if pengantar else '') + link
                lengan_kirim = labkirim.LENGAN_SUSULAN
            else:
                teks = labtulis.pasang_link(teks, link)
                sub_kirim = sub_id
        k = _kirim(conn, 'nimbrung', teks, target_url=c['url'], lengan=lengan_kirim, kategori=kategori, sub_id=sub_kirim,
                   umur_target_menit=int(umur), uji=uji, jalankan=kirim_node, sekarang=sekarang, batas=batas)
        hasil = {'status': k['status'], 'alasan': k.get('alasan'), 'id': k.get('id'), 'ts': c['url'], 'lengan': lengan,
                 'umur_target_menit': umur, 'produk_id': pid if lengan in ('A', 'B') else None, 'teks': teks,
                 'dicoba': dicoba, 'laju_ts': c['laju'], 'penulis': obj.get('penulis'), 'juri': obj.get('juri'),
                 'pengikut_ts': c.get('pengikut'), 'ts_suka': c.get('suka'), 'ts_balasan': c.get('balasan'),
                 'ts_views': views_ts, 'utas_besar': bool(c.get('besar'))}
        if k.get('id') and not uji:                          # keadaan utas saat masuk -> papan skor evaluasi berjenjang
            labjenjang.simpan_ciri(conn, k['id'], c.get('pengikut'), c['laju'], int(umur), c.get('suka'), c.get('balasan'),
                                   views_ts)
        if k.get('id') and obj.get('penulis'):               # siapa penulisnya & skor juri -> bahan evaluasi tim
            labkirim._jsonl({'id': k['id'], 'waktu': waktu.iso(sekarang), 'penulis': obj['penulis'], 'juri': obj.get('juri')},
                            labkirim.FOLDER)
        if k['status'] == 'terkirim':
            if lengan in ('A', 'B'):
                rak.tandai_dipakai(conn, pid, sekarang)
            if teks_susulan:
                hasil['susulan'] = kirim_susulan(conn, {'kirim_id': k['id'], 'teks': teks_susulan, 'kategori': kategori,
                                                        'sub_id': sub_id, 'waktu': waktu.iso(sekarang)},
                                                 k.get('url_hasil'), kirim_node, sekarang, batas, tidur)
            kabar_fn('nimbrung terkirim · lengan %s · TS %d mnt%s%s\n"%s"\nke: %s' % (
                lengan, umur, ' · ' + per_id[pid]['nama'][:40] if lengan in ('A', 'B') else '',
                ' · link susulan: %s' % hasil['susulan'] if teks_susulan else '', teks[:200], c['url']))
        elif k['status'] == 'gagal':
            kabar_fn('GAGAL kirim nimbrung: %s' % k.get('alasan'), kunci='lab-gagal-kirim', jeda_ulang_jam=1)
        return hasil
    return {'status': 'kosong', 'alasan': 'kandidat dilewati', 'dicoba': dicoba}


# ---------- post ----------

def slot_kini(sekarang, jam_post):
    """-> (label, awal, akhir) slot yang sedang berjalan hari ini, atau None bila sebelum slot pertama."""
    w = sekarang.astimezone(waktu.WIB)
    jadwal = sorted(jam_post, key=labkirim._menit)
    m = w.hour * 60 + w.minute
    lewat = [s for s in jadwal if labkirim._menit(s) <= m]
    if not lewat:
        return None
    label = lewat[-1]
    pukul = lambda s: w.replace(hour=labkirim._menit(s) // 60, minute=labkirim._menit(s) % 60, second=0, microsecond=0)
    i = jadwal.index(label)
    akhir = pukul(jadwal[i + 1]) if i + 1 < len(jadwal) else w.replace(hour=23, minute=59, second=59, microsecond=0)
    return label, pukul(label), akhir


def _normal(teks):
    return re.sub(r'\s+', ' ', (teks or '').lower()).strip()


def cari_url_post(conn, teks, baca, akun_lab):
    """Post lab yang baru terkirim tapi url_hasil kosong: cari di profil sendiri (40 karakter awal sama)."""
    h = panen.baca_lab(conn, 'profil', akun_lab, jalankan=baca)
    for p in ((h.get('profil') or [{}])[0].get('post') or []):
        if p.get('akun') == akun_lab and _normal(p.get('teks'))[:40] == _normal(teks)[:40]:
            return panen.url_penuh(p.get('url'))
    return None


def produk_post(conn, post_url):
    """Produk yang link-nya dipasang di balas_sendiri post ini (origin_link -> rak)."""
    for r in conn.execute("SELECT teks FROM kirim_lab WHERE jenis = 'balas_sendiri' AND status = 'terkirim' AND uji = 0 "
                          'AND target_url = ? ORDER BY id', (post_url,)):
        for u in labkirim.url_di(r['teks']):
            try:
                asal = lablink.urai(u)['origin_link']
            except lablink.LinkTidakSah:
                continue
            p = conn.execute('SELECT * FROM rak WHERE url_produk = ?', (rak.kanon_url(asal),)).fetchone()
            if p:
                return p
    return None


JEDA_SUSULAN = (20, 45)             # detik antara komentar dan balasan susulan ber-link di bawahnya
SUSULAN_BATAL_JAM = 6


def kirim_susulan(conn, tunda, url, kirim_node, sekarang, batas, tidur=time.sleep):
    """Link sebagai balasan ke komentar SENDIRI (jenis balas_sendiri). Alamat komentar belum ketemu / kirim gagal ->
    diantrekan (`lab_susulan_tertunda`) dan dicoba lagi di jalan nimbrung berikutnya. -> 'terkirim' | 'tertunda'."""
    if url:
        tidur(random.uniform(*JEDA_SUSULAN))
        k = _kirim(conn, 'balas_sendiri', tunda['teks'], target_url=url, kategori=tunda['kategori'], sub_id=tunda['sub_id'],
                   jalankan=kirim_node, sekarang=sekarang, batas=batas)
        if k['status'] == 'terkirim':
            return 'terkirim'
    _keadaan(conn, 'lab_susulan_tertunda', (_keadaan(conn, 'lab_susulan_tertunda') or []) + [tunda])
    return 'tertunda'


def selesaikan_susulan(conn, sekarang, kirim_node, kabar_fn, batas):
    """Susulan yang antre: dikirim begitu alamat komentarnya sudah tercatat (pantau melengkapinya tiap 30 menit)."""
    daftar = _keadaan(conn, 'lab_susulan_tertunda') or []
    if not daftar:
        return []
    _keadaan(conn, 'lab_susulan_tertunda', [])
    hasil = []
    for t in daftar:
        if (sekarang - waktu.urai(t['waktu'])).total_seconds() > SUSULAN_BATAL_JAM * 3600:
            kabar_fn('link susulan untuk komentar #%s DIBATALKAN (belum terpasang %d jam)' % (t['kirim_id'], SUSULAN_BATAL_JAM))
            hasil.append('batal')
            continue
        r = conn.execute('SELECT url_hasil FROM kirim_lab WHERE id = ?', (t['kirim_id'],)).fetchone()
        h = kirim_susulan(conn, t, r and r['url_hasil'], kirim_node, sekarang, batas, tidur=lambda s: None)
        hasil.append(h)
        if h == 'terkirim':
            kabar_fn('link susulan untuk komentar #%s terpasang (tertunda)' % t['kirim_id'])
    return hasil


def _balas_sendiri(conn, url, tunda, kirim_node, sekarang, batas):
    return _kirim(conn,'balas_sendiri', tunda['balasan'], target_url=url, kategori=tunda['kategori'],
                          sub_id=tunda['sub_id'], jalankan=kirim_node, sekarang=sekarang, batas=batas)


def selesaikan_tertunda(conn, sekarang, baca, kirim_node, kabar_fn, akun_lab, batas):
    """Post terkirim yang link balasannya belum terpasang (url_hasil tidak ketemu saat kirim)."""
    daftar = _keadaan(conn, 'lab_balas_tertunda') or []
    sisa, hasil = [], []
    for t in daftar:
        if (sekarang - waktu.urai(t['waktu'])).total_seconds() > 6 * 3600:
            kabar_fn('link balasan post #%s DIBATALKAN (url post tidak ketemu 6 jam). pasang manual bila perlu.' % t['post_id'])
            continue
        url = cari_url_post(conn, t['teks_post'], baca, akun_lab)
        if not url:
            sisa.append(t)
            continue
        conn.execute('UPDATE kirim_lab SET url_hasil = ? WHERE id = ? AND url_hasil IS NULL', (url, t['post_id']))
        conn.commit()
        k = _balas_sendiri(conn, url, t, kirim_node, sekarang, batas)
        hasil.append(k['status'])
        if k['status'] == 'terkirim':
            kabar_fn('link balasan post #%s terpasang (tertunda)\n%s' % (t['post_id'], url))
        elif k['status'] == 'gagal':
            sisa.append(t)
    _keadaan(conn, 'lab_balas_tertunda', sisa)
    return hasil


# ---------- eksperimen topik post (T = bertopik, N = tanpa topik) ----------
# Perintah pemilik 8 Nov 13.2x: "analisa juga nanti otomatis kalo yg pake topik dan ga pake topik malah bagus yg ga pake
# ya gunakan itu aja sesuai evaluasi".

def lengan_topik(r):
    """Lengan topik baris post kirim_lab (post lama tanpa kolom lengan: dilihat dari topik)."""
    if r['lengan'] in LENGAN_TOPIK:
        return r['lengan']
    return 'T' if r['topik'] else 'N'


def angka_24j(conn, url, waktu_post):
    """Angka pertama yang terbaca >= 24 jam setelah post (tiap kolom: nilai non-null pertama). None bila belum ada."""
    if not url:
        return None
    batas = waktu.iso(waktu.urai(waktu_post) + dt.timedelta(hours=24))
    baris = [r for r in conn.execute('SELECT * FROM angka_lab WHERE url = ? ORDER BY waktu, id', (url,))
             if waktu.urai(r['waktu']) >= waktu.urai(batas)]
    if not baris:
        return None
    return {k: next((r[k] for r in baris if r[k] is not None), None) for k in ('views', 'suka', 'balasan')}


def klik_per_sub_id(conn):
    """{sub_id: klik} dari tabel klik Shopee (klik_lab: sub_id, klik) bila sudah ada; {} bila belum."""
    ada = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'klik_lab'").fetchone()
    if not ada:
        return {}
    kolom = {k['name'] for k in conn.execute('PRAGMA table_info(klik_lab)')}
    if not {'sub_id', 'klik'} <= kolom:
        return {}
    return {r['sub_id']: r['n'] for r in conn.execute('SELECT sub_id, SUM(klik) AS n FROM klik_lab GROUP BY sub_id')}


def _median(nilai):
    v = sorted(x for x in nilai if x is not None)
    if not v:
        return None
    t = len(v) // 2
    return v[t] if len(v) % 2 else (v[t - 1] + v[t]) / 2


def data_topik(conn, sekarang):
    """Per lengan T/N: semua post terkirim, post matang (>= 24 jam) + angka +24 jam & klik Sub ID balas_sendiri-nya."""
    klik = klik_per_sub_id(conn)
    sub_balas = {}
    for r in labkirim.terkirim(conn, 'balas_sendiri'):
        if r['target_url'] and r['sub_id']:
            sub_balas.setdefault(r['target_url'], r['sub_id'])
    d = {l: {'n': 0, 'matang': []} for l in LENGAN_TOPIK}
    for r in labkirim.terkirim(conn, 'post'):
        g = d[lengan_topik(r)]
        g['n'] += 1
        if sekarang - waktu.urai(r['waktu']) < dt.timedelta(hours=24):
            continue
        a = angka_24j(conn, r['url_hasil'], r['waktu']) or {}
        sub = sub_balas.get(r['url_hasil'])
        g['matang'].append({'id': r['id'], 'views': a.get('views'), 'suka': a.get('suka'), 'balasan': a.get('balasan'),
                            'sub_id': sub, 'klik': klik.get(sub) if sub else None})
    return d


def _bergantian(d, alasan):
    l = 'N' if d['N']['n'] < d['T']['n'] else 'T'
    return {'mode': 'bergantian', 'lengan': l, 'pemenang': None,
            'alasan': '%s -> bergantian (post T %d, N %d) -> %s' % (alasan, d['T']['n'], d['N']['n'], l)}


def keputusan_topik(d, ta):
    """Keputusan deterministik dari data_topik. -> {'mode': bergantian|pemenang, 'lengan', 'pemenang', 'metrik',
    'median', 'alasan'}. Metrik: klik Sub ID bila tiap lengan punya >= min_per_lengan post matang berdata klik, else views."""
    m = ta['min_per_lengan']
    n_matang = {l: len(d[l]['matang']) for l in LENGAN_TOPIK}
    if min(n_matang.values()) < m:
        return _bergantian(d, 'post matang (>=24 jam) T %d, N %d, belum >= %d per lengan' % (n_matang['T'], n_matang['N'], m))
    metrik = 'klik' if all(sum(x['klik'] is not None for x in d[l]['matang']) >= m for l in LENGAN_TOPIK) else 'views'
    med = {l: _median(x[metrik] for x in d[l]['matang']) for l in LENGAN_TOPIK}
    teks_med = 'median %s +24j T %s, N %s' % (metrik, _fmt(med['T']), _fmt(med['N']))
    if None in med.values():
        h = _bergantian(d, '%s: angka belum terbaca' % teks_med)
        h.update(metrik=metrik, median=med)
        return h
    for w, k in (('T', 'N'), ('N', 'T')):
        if med[w] > med[k] and med[w] >= ta['rasio_menang'] * med[k]:
            return {'mode': 'pemenang', 'lengan': w, 'pemenang': w, 'metrik': metrik, 'median': med,
                    'alasan': '%s: %s >= %.2gx %s -> pakai %s (peluang %.0f%%)' % (
                        teks_med, w, ta['rasio_menang'], k, w, ta['eksploitasi'] * 100)}
    h = _bergantian(d, '%s: selisih < %.2gx' % (teks_med, ta['rasio_menang']))
    h.update(metrik=metrik, median=med)
    return h


def _fmt(x):
    return '-' if x is None else ('%.0f' % x if x == int(x) else '%.1f' % x)


def pilih_lengan_topik(conn, sekarang, ta, acak=random.random):
    """Lengan topik untuk post berikutnya. Pemenang dipakai dengan peluang `eksploitasi`, sisanya lengan lain."""
    k = keputusan_topik(data_topik(conn, sekarang), ta)
    if k['mode'] == 'pemenang':
        r = acak()
        if r >= ta['eksploitasi']:
            lain = 'N' if k['pemenang'] == 'T' else 'T'
            k = dict(k, mode='jelajah', lengan=lain, alasan=k['alasan'] + '; acak %.2f >= %.2f -> jelajah %s' % (
                r, ta['eksploitasi'], lain))
        else:
            k = dict(k, alasan=k['alasan'] + '; acak %.2f < %.2f' % (r, ta['eksploitasi']))
    return k


def post(conn, sekarang=None, baca=panen.jalankan_node, kirim_node=labkirim.jalankan_node, otak=None, kabar_fn=kabar,
         ko=None, uji=False, batas=None, akun_lab=None, acak=random.random, **_):
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    batas = batas or labkirim.muat_batas()
    akun_lab = akun_lab or labkirim.akun_lab()
    j = dijeda(conn)
    if j:
        return {'status': 'dijeda', 'alasan': 'lab dijeda pemilik sejak %s' % j.get('sejak')}
    slot = slot_kini(sekarang, ko['jam_post'])
    if not uji:
        if not slot:
            return {'status': 'ditahan', 'alasan': 'belum masuk slot post pertama (%s)' % ', '.join(ko['jam_post'])}
        hari_ini = terkirim_hari_ini(conn, sekarang, 'post')
        if len(hari_ini) >= ko['post_per_hari']:
            return {'status': 'ditahan', 'alasan': 'post hari ini sudah %d (maks %d)' % (len(hari_ini), ko['post_per_hari'])}
        if any(slot[1] <= waktu.urai(r['waktu']) < slot[2] for r in hari_ini):
            return {'status': 'ditahan', 'alasan': 'slot %s sudah terisi' % slot[0]}
        ok, alasan = labkirim.boleh_kirim(conn, 'post', '', sekarang, batas)
        if not ok:
            return {'status': 'ditahan', 'alasan': alasan}
    # Post sendiri hanya dari `kategori_post` (10 Nov, pemilik: flatshoes paling jenuh; riset-03: 23 dari 26 post sepatu
    # 0-2 suka). Kategori di luar daftar itu tetap ada di rak untuk menjawab orang yang memang memintanya (nimbrung).
    calon = rak.layak(conn, sekarang, ko['gerbang_produk'], ko.get('kategori_post') or ko['kategori_uji'])
    if not calon:
        return {'status': 'kosong', 'alasan': 'rak kosong / tidak ada produk lolos gerbang yang belum dipakai hari ini'}
    p = calon[0]
    keputusan = pilih_lengan_topik(conn, sekarang, ko['topik_ab'], acak)
    lengan = keputusan['lengan']
    # Rubrik bergilir (13 Nov, cara jualan Sekar): 'tanya_warga' = post non-jual tanpa link; rubrik lain berlink di balasan
    daftar_rubrik = ko.get('rubrik_post') or []
    ke = _keadaan(conn, 'lab_rubrik_ke') or 0
    rubrik = daftar_rubrik[ke % len(daftar_rubrik)] if daftar_rubrik else None
    tanya = rubrik in labtulis.RUBRIK_TANYA
    link, sub_id = (None, None) if tanya else link_produk(conn, p, 'post', lengan, sekarang)
    pembuka = pembuka_hari_ini(conn, sekarang)
    # 13 Nov (pemilik: "ini mah jualan banget"): post tanya_warga tidak diberi contoh post lapak dan tidak memakai topik
    # belanja; topik berkosakata lapak ("Racun Shopee") ditolak pemeriksa untuk semua rubrik.
    data = {'topik_aman': list((ko.get('topik_warga') if tanya else ko['topik_aman']) or []),
            'pembuka_hari_ini': pembuka, 'pelajaran': pelajaran_terakhir(conn), 'post_lab_terakhir': post_lab_terakhir(conn)}
    terbaik = post_lab_terbaik(conn, sekarang)
    if terbaik:
        data['post_lab_terbaik'] = terbaik
    if not tanya:
        data['contoh_pemenang'] = labtulis.contoh_pemenang(conn, akun_lab=akun_lab)
    if rubrik:
        data['rubrik'] = rubrik
    if tanya:
        data['tema_masalah'] = {'kategori': p['kategori'], 'keluhan_sehari_hari': [
            k for k in ((ko.get('masalah') or {}).get(p['kode_kategori']) or []) if isinstance(k, str)]}
    else:
        data['produk'] = rak.untuk_ai(p)
    otak = otak or labtulis.buat_otak(conn)
    obj, tolak = labtulis.tulis_post(otak, data, link, pembuka)
    if obj is None:
        return {'status': 'kosong', 'alasan': 'pemeriksa menolak 2x: ' + '; '.join(tolak)[:400], 'produk_id': p['id']}
    balasan = None if tanya else labtulis.pasang_link(obj['balasan_link'], link)
    tanpa = lengan == 'N'
    info = {'slot': slot[0] if slot else None, 'produk_id': None if tanya else p['id'], 'rubrik': rubrik, 'teks': obj['teks'],
            'penulis': obj.get('penulis'), 'juri': obj.get('juri'),
            'topik': None if tanpa else obj['topik'], 'balasan': balasan, 'lengan_topik': lengan,
            'topik_ab': keputusan['alasan'], 'topik_ab_mode': keputusan['mode']}
    if uji and not tanya:
        ok, alasan, _i = labkirim.periksa_teks('balas_sendiri', balasan, batas=batas)
        info['balas_sendiri_uji'] = 'lolos periksa_teks' if ok else 'DITOLAK: ' + alasan
    # Foto katalog penjual (sering bertulisan "BEST SELLER"/harga coret) membuat post utama tampak lapak: bawaan MATI sejak
    # 13 Nov (`foto_post`). Gambar produk tetap muncul di kartu link pada balasan sendiri.
    foto = rak.fakta(p).get('foto') if ko.get('foto_post') and not tanya else None
    info['gambar'] = bool(foto and os.path.isfile(foto))
    k = _kirim(conn, 'post', obj['teks'], topik=info['topik'], kategori=p['kode_kategori'], uji=uji,
               jalankan=kirim_node, sekarang=sekarang, batas=batas, tanpa_topik=tanpa,
               gambar=[foto] if info['gambar'] else None)
    if k.get('id'):                                    # alasan keputusan lengan topik -> catatan kiriman (kirim.jsonl)
        labkirim._jsonl({'id': k['id'], 'waktu': waktu.iso(sekarang), 'lengan_topik': lengan,
                         'topik_ab': keputusan['alasan'], 'penulis': obj.get('penulis'), 'juri': obj.get('juri')},
                        labkirim.FOLDER)
    cadangan = None if tanya else ko.get('topik_cadangan')
    if not tanpa and k['status'] in ('gagal', 'uji_gagal') and 'topik' in (k.get('alasan') or '') \
            and obj['topik'].lower() != (cadangan or '').lower():
        info['topik_awal'] = obj['topik']
        info['topik'] = cadangan
        if cadangan:
            k = _kirim(conn, 'post', obj['teks'], topik=cadangan, kategori=p['kode_kategori'], uji=uji,
                       jalankan=kirim_node, sekarang=sekarang, batas=batas)
        else:                                          # tanpa topik cadangan: kirim tanpa topik (lengan N, Sub ID ikut N)
            tanpa, lengan = True, 'N'
            info['lengan_topik'] = lengan
            if not tanya:
                link, sub_id = link_produk(conn, p, 'post', lengan, sekarang)
                balasan = info['balasan'] = labtulis.pasang_link(obj['balasan_link'], link)
            k = _kirim(conn, 'post', obj['teks'], topik=None, kategori=p['kode_kategori'], uji=uji,
                       jalankan=kirim_node, sekarang=sekarang, batas=batas, tanpa_topik=True)
    info.update(status=k['status'], alasan=k.get('alasan'), id=k.get('id'), url=k.get('url_hasil'))
    if uji or k['status'] != 'terkirim':
        if k['status'] == 'gagal':
            kabar_fn('GAGAL kirim post: %s' % k.get('alasan'), kunci='lab-gagal-kirim', jeda_ulang_jam=1)
        return info
    _keadaan(conn, 'lab_topik_ab', {'post_id': k['id'], 'waktu': waktu.iso(sekarang), 'lengan': lengan,
                                    'mode': keputusan['mode'], 'alasan': keputusan['alasan']})
    if daftar_rubrik:
        _keadaan(conn, 'lab_rubrik_ke', ke + 1)
    labjenjang.simpan_ciri(conn, k['id'], rubrik=rubrik, jenis='post')
    if tanya:                                          # post non-jual: tanpa balasan ber-link, produk tidak "terpakai"
        info['balas_sendiri'] = {'status': 'tidak ada (%s)' % rubrik}
        kabar_fn('post terkirim · rubrik %s (tanpa link) · lengan %s · topik %s\n"%s"\n%s' % (
            rubrik, lengan, info['topik'] or '(tanpa topik)', obj['teks'][:240], k.get('url_hasil') or '(url menyusul)'))
        return info
    rak.tandai_dipakai(conn, p['id'], sekarang)
    tunda = {'post_id': k['id'], 'teks_post': obj['teks'], 'balasan': balasan, 'kategori': p['kode_kategori'],
             'sub_id': sub_id, 'waktu': waktu.iso(sekarang)}
    url = k.get('url_hasil') or cari_url_post(conn, obj['teks'], baca, akun_lab)
    if url and not k.get('url_hasil'):
        conn.execute('UPDATE kirim_lab SET url_hasil = ? WHERE id = ?', (url, k['id']))
        conn.commit()
    if url:
        kb = _balas_sendiri(conn, url, tunda, kirim_node, sekarang, batas)
        info['balas_sendiri'] = {'status': kb['status'], 'alasan': kb.get('alasan'), 'id': kb.get('id')}
        if kb['status'] == 'gagal':
            _keadaan(conn, 'lab_balas_tertunda', (_keadaan(conn, 'lab_balas_tertunda') or []) + [tunda])
    else:
        _keadaan(conn, 'lab_balas_tertunda', (_keadaan(conn, 'lab_balas_tertunda') or []) + [tunda])
        info['balas_sendiri'] = {'status': 'tertunda', 'alasan': 'url post belum ketemu'}
    kabar_fn('post terkirim · lengan %s · topik %s · %s\n"%s"\n%s\nlink di balasan: %s' % (
        lengan, info['topik'] or '(tanpa topik)', p['nama'][:40], obj['teks'][:240], url or '(url menyusul)', info['balas_sendiri']['status']))
    return info


# ---------- balas komentar ----------

def balas(conn, sekarang=None, baca=panen.jalankan_node, kirim_node=labkirim.jalankan_node, otak=None, kabar_fn=kabar,
          ko=None, batas=None, akun_lab=None, tidur=time.sleep, **_):
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    batas = batas or labkirim.muat_batas()
    akun_lab = akun_lab or labkirim.akun_lab()
    j = dijeda(conn)
    if j:
        return {'status': 'dijeda', 'alasan': 'lab dijeda pemilik sejak %s' % j.get('sejak')}
    ok, alasan = labkirim.boleh_kirim(conn, 'balas_komentar', '', sekarang, batas)
    if not ok:
        return {'status': 'ditahan', 'alasan': alasan}
    hasil = {'status': 'dibaca', 'tertunda': selesaikan_tertunda(conn, sekarang, baca, kirim_node, kabar_fn, akun_lab, batas),
             'dibalas': [], 'dilewati': 0}
    sejak = sekarang - dt.timedelta(hours=ko['balas']['jam'])
    post_lab = {r['url_hasil']: r for r in labkirim.terkirim(conn, 'post')
                if r['url_hasil'] and waktu.urai(r['waktu']) >= sejak}
    if not post_lab:
        return dict(hasil, status='kosong', alasan='tidak ada post lab %d jam terakhir' % ko['balas']['jam'])
    urls = sorted(post_lab, key=lambda u: post_lab[u]['waktu'], reverse=True)[:MAKS_NODE]
    h = panen.baca_lab(conn, 'post', *urls, jalankan=baca)
    sudah = {r['komentar_url'] for r in conn.execute('SELECT komentar_url FROM balas_lab')}
    kuota = ko['balas']['maks_per_jalan']
    pembuka = pembuka_hari_ini(conn, sekarang)

    def catat(url_k, induk, b, nilai, alasan, kirim_id=None):
        conn.execute('INSERT OR REPLACE INTO balas_lab (komentar_url, post_url, akun, teks, waktu, balas, alasan, kirim_id) '
                     'VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (url_k, induk, b.get('akun'), (b.get('teks') or '')[:500],
                                                         waktu.iso(sekarang), int(nilai), (alasan or '')[:300], kirim_id))
        conn.commit()
    for d in h.get('post') or []:
        if kuota <= 0:
            break
        induk = labkirim.kanon_target(panen.url_penuh(d.get('url')))[0]
        if induk not in post_lab:
            continue
        komentar, peta = [], {}
        for b in d.get('balasan') or []:
            url_k = labkirim.kanon_target(panen.url_penuh(b.get('url')))[0]
            terbit = panen.urai_utc(b.get('terbit'))
            if not url_k or b.get('akun') == akun_lab or url_k in sudah or not terbit:
                continue
            if (sekarang - terbit).total_seconds() / 60 < ko['balas']['umur_komentar_min_menit']:
                continue                                    # tidak buru-buru: dibaca lagi di jalan berikutnya
            if not (b.get('teks') or '').strip() or spam(b.get('teks')):
                catat(url_k, induk, b, False, 'kode: kosong/spam/link')
                hasil['dilewati'] += 1
                continue
            if labtulis.POLA_TANYA_AI.search(b['teks'].lower()):
                # pemilik 10 Nov malam ("diam jangan jawab", mengikuti handover Wane): komentar yang menanyakan bot/AI/
                # admin TIDAK dibalas mesin; ditandai dan dikabarkan supaya pemilik sendiri yang memutuskan menjawab.
                # Mesin tetap tidak pernah menyangkal (POLA_SANGKAL_AI).
                catat(url_k, induk, b, False, 'ditanya bot/AI/admin: tidak dibalas mesin, ditandai untuk pemilik')
                hasil['dilewati'] += 1
                kabar_fn('lab: ada komentar menanyakan bot/AI/admin (tidak kubalas, keputusanmu):\n@%s: "%s"\n%s' % (
                    b.get('akun'), b['teks'][:200], url_k), kunci='lab-tanya-ai:' + url_k)
                continue
            kid = 'k%d' % (len(komentar) + 1)
            peta[kid] = (url_k, b)
            komentar.append({'id': kid, 'akun': b.get('akun'), 'teks': b['teks'][:400],
                             'umur_menit': round((sekarang - terbit).total_seconds() / 60)})
        if not komentar:
            continue
        produk = produk_post(conn, induk)
        link_contoh = link_produk(conn, produk, 'bal', LENGAN_BALAS, sekarang)[0] if produk else None
        data = {'post_lab': post_lab[induk]['teks'], 'produk': rak.untuk_ai(produk) if produk else None,
                'komentar': komentar[:10], 'pembuka_hari_ini': pembuka}
        otak = otak or labtulis.buat_otak(conn)
        keputusan, tolak = labtulis.tulis_balas(otak, data, {x['id']: x['teks'] for x in komentar[:10]}, link_contoh,
                                                pembuka)
        if keputusan is None:
            for kid in [x['id'] for x in komentar[:10]]:
                catat(peta[kid][0], induk, peta[kid][1], False, 'pemeriksa menolak 2x: ' + '; '.join(tolak))
                hasil['dilewati'] += 1
            continue
        for x in keputusan:
            if x['id'] not in peta:
                continue
            url_k, b = peta[x['id']]
            if not x['balas'] or kuota <= 0:
                if not x['balas']:
                    catat(url_k, induk, b, False, x['alasan'])
                    hasil['dilewati'] += 1
                continue
            teks, sub_id, kategori = x['teks'], None, None
            if x['pakai_link'] and produk and link_hari_ini(conn, sekarang) < batas['per_hari']['link_balasan']:
                link, sub_id = link_produk(conn, produk, 'bal', LENGAN_BALAS, sekarang)
                teks, kategori = teks + '\n' + link, produk['kode_kategori']
            if hasil['dibalas']:
                tidur(random.uniform(30, 90))              # tidak beruntun cepat
            k = _kirim(conn,'balas_komentar', teks, target_url=url_k, induk_url=induk, kategori=kategori,
                               sub_id=sub_id, jalankan=kirim_node, sekarang=sekarang, batas=batas)
            catat(url_k, induk, b, True, '%s · %s' % (x['alasan'], k['status']), k.get('id'))
            hasil['dibalas'].append({'komentar': url_k, 'status': k['status'], 'alasan': k.get('alasan'), 'teks': teks})
            if k['status'] == 'terkirim':
                kuota -= 1
                kabar_fn('balas komentar terkirim%s\n@%s: "%s"\n-> "%s"' % (
                    ' (ber-link)' if sub_id else '', b.get('akun'), (b.get('teks') or '')[:100], x['teks'][:160]))
            elif k['status'] == 'gagal':
                kabar_fn('GAGAL kirim balasan komentar: %s' % k.get('alasan'), kunci='lab-gagal-kirim', jeda_ulang_jam=1)
                kuota = 0
    return hasil


# ---------- pantau ----------

def simpan_angka(conn, url, saat, a, views, sumber):
    a = a or {}
    conn.execute('INSERT OR IGNORE INTO angka_lab (url, waktu, views, suka, balasan, repost, share, sumber) '
                 'VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (url, saat, views, angka(a.get('Like')), angka(a.get('Reply')),
                                                     angka(a.get('Repost')), angka(a.get('Share')), sumber))


def pantau(conn, sekarang=None, baca=panen.jalankan_node, ko=None, akun_lab=None, tidur=time.sleep, kabar_fn=kabar, mata=None,
           **_):
    """Angka post & balasan lab: profil sendiri (suka/balasan) + halaman tiap kiriman <= 48 jam (views)."""
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    akun_lab = akun_lab or labkirim.akun_lab()
    saat = waktu.iso(sekarang)
    h = panen.baca_lab(conn, 'profil', akun_lab, jalankan=baca)
    n_profil = 0
    for p in ((h.get('profil') or [{}])[0].get('post') or []):
        if p.get('akun') == akun_lab and p.get('url'):
            simpan_angka(conn, labkirim.kanon_target(panen.url_penuh(p['url']))[0] or panen.url_penuh(p['url']), saat,
                         p.get('angka'), None, 'profil')
            n_profil += 1
    conn.commit()
    n_lengkap = lengkapi_url_balasan(conn, akun_lab, saat, sekarang, baca=baca, tidur=tidur)
    sejak = sekarang - dt.timedelta(hours=ko['pantau']['jam'])
    diarsip = labarsip.url_diarsip(conn)                    # post yang diarsip pemilik + balasan di bawahnya: tidak dibaca lagi
    milik = sorted([r for r in labkirim.terkirim(conn) if r['url_hasil'] and waktu.urai(r['waktu']) >= sejak
                    and not labarsip.tersembunyi(r, diarsip)], key=lambda r: r['waktu'], reverse=True)
    # kiriman yang sedang berada di titik +1/+3/+6/+24 jam dibaca lebih dulu, sisanya yang terbaru
    tempo = labjenjang.jatuh_tempo(conn, sekarang)
    urls = list(dict.fromkeys(tempo + [r['url_hasil'] for r in milik]))[:min(ko['pantau']['maks_detail'], MAKS_NODE)]
    n_post = 0
    if urls:
        panen.jeda_antar(tidur)
        h2 = panen.baca_lab(conn, 'post', *urls, jalankan=baca)
        for d in h2.get('post') or []:
            url = labkirim.kanon_target(panen.url_penuh(d.get('url')))[0] or d.get('url')
            simpan_angka(conn, url, saat, (d.get('utama') or {}).get('angka'), angka(d.get('views')), 'post')
            n_post += 1
        conn.commit()
    # klik per tautan dari Insights Threads (11 Nov): sedikit per jalan, tiap kiriman paling cepat 6 jam sekali
    klik_th = None
    try:
        panen.jeda_antar(tidur)
        klik_th = labklik.baca_threads(conn, baca=baca, sekarang=sekarang, maks=(ko.get('klik') or {}).get('insight_per_pantau', 3))
    except Berhenti:
        raise
    except Exception as e:                                 # pembaca klik tidak boleh menggagalkan pantau
        klik_th = {'galat': str(e)[:160]}
    kenal = pelajari_rak(conn, sekarang, mata=mata) if ko.get('pelajari_rak', True) else None
    try:                                                   # keputusan langsung berlaku di nimbrung berikutnya
        jenjang = labjenjang.perbarui(conn, sekarang, labjenjang.aturan(ko), kabar_fn)
    except Exception as e:                                 # noqa: BLE001  (papan skor tidak boleh menggagalkan pantau)
        jenjang = {'galat': str(e)[:160]}
    return {'status': 'dibaca', 'profil': n_profil, 'detail': n_post, 'url_dilengkapi': n_lengkap, 'klik_threads': klik_th,
            'jenjang': jenjang, 'kenal': kenal}


def _awal_teks(teks, n=40):
    """Teks kiriman tanpa URL, huruf kecil, spasi rapat: dipakai mencocokkan balasan di tab Replies."""
    t = re.sub(r'https?://\S+', ' ', teks or '')
    return re.sub(r'\s+', ' ', t).strip().lower()[:n]


def lengkapi_url_balasan(conn, akun_lab, saat, sekarang, baca=panen.jalankan_node, tidur=time.sleep, jam=24):
    """Uji nyata 8 Nov 13.47: URL balasan lab belum tampil di tab Replies tepat sesudah Post, jadi `url_hasil` kosong dan
    pantau tidak pernah membacanya. Di sini tab Replies dibaca, balasan milik lab dicocokkan dengan teks kiriman yang
    `url_hasil`-nya kosong (40 karakter awal tanpa URL), lalu URL & angkanya disimpan. -> jumlah yang dilengkapi."""
    sejak = sekarang - dt.timedelta(hours=jam)
    kosong = [r for r in labkirim.terkirim(conn) if not r['url_hasil'] and r['jenis'] != 'post'
              and waktu.urai(r['waktu']) >= sejak]
    if not kosong:
        return 0
    panen.jeda_antar(tidur)
    h = panen.baca_lab(conn, 'balasan', akun_lab, jalankan=baca)
    n = 0
    for p in h.get('post') or []:
        if p.get('akun') != akun_lab or not p.get('url'):
            continue
        url = labkirim.kanon_target(panen.url_penuh(p['url']))[0] or panen.url_penuh(p['url'])
        awal = _awal_teks(p.get('teks'))
        for r in kosong:
            if awal and _awal_teks(r['teks']) and (_awal_teks(r['teks']).startswith(awal[:30]) or awal.startswith(_awal_teks(r['teks'])[:30])):
                conn.execute("UPDATE kirim_lab SET url_hasil = ? WHERE id = ? AND (url_hasil IS NULL OR url_hasil = '')",
                             (url, r['id']))
                simpan_angka(conn, url, saat, p.get('angka'), None, 'balasan')
                kosong.remove(r)
                n += 1
                break
    conn.commit()
    return n


# ---------- evaluasi ----------

SISTEM_EVALUASI = """Kamu analis lab affiliate Threads (akun orang biasa, link Shopee). Data di pesan = FAKTA angka kiriman
24 jam terakhir (jenis post/nimbrung/balasan, lengan A=link diminta, B=link relevan tanpa diminta, C=tanpa link/kontrol,
S=komentar tanpa link yang link-nya dipasang sebagai balasan susulan di bawahnya (balas_sendiri, sejak 16 Nov),
kategori, umur TS saat dibalas, Sub ID, views/suka/balasan; views_1j/views_3j/views_6j/views_24j = views kiriman itu pada
+1/+3/+6/+24 jam; pengikut_ts = pengikut penulis utas saat lab masuk; rubrik = jenis post; topik_ab = post bertopik T vs
tanpa topik N, angka +24 jam). Evaluasi ini jalan 3 kali sehari, jadi kiriman terbaru baru punya angka +1/+3 jam: bandingkan
kiriman pada titik yang SAMA. Klik Shopee biasanya baru muncul H+1/H+2 dan kunjungan profil belum terbaca mesin: jangan
menebak klik.
Pakai Ridwan's Theory UTUH (rantai A–F) sebagai lensa membaca kenapa sebuah kiriman menang/kalah:
{rt}

Bila `post_terbaik_7_hari` ada (post sendiri yang views-nya minimal 3x median post sendiri lain): satu pelajaran WAJIB
membedah apa yang beda pada post itu (panjang, pembuka, jenis pertanyaan, tema, rubrik, jam), dan tidak ada pelajaran yang
boleh melarang bentuk post itu. Satu post = dugaan, katakan begitu.
Tulis TEPAT 3 pelajaran untuk memperbaiki post & nimbrung BERIKUTNYA (dipakai penulis mulai kiriman sesudah ini). Pisahkan tegas: "data" = fakta dari angka (sebut n-nya;
n kecil = katakan kecil), "tafsir" = DUGAAN, "ubah_besok" = satu perubahan konkret yang bisa diuji. Bahasa Indonesia
santai, tanpa em dash. Jawab hanya JSON: {{"pelajaran": [{{"data": "...", "tafsir": "...", "ubah_besok": "..."}}]}}"""


def kelompok_umur(m):
    if m is None:
        return '-'
    return '1-2j' if m < 120 else '2-4j' if m < 240 else '4-6j' if m <= 360 else '>6j'


def data_evaluasi(conn, sekarang, jam=24):
    sejak = sekarang - dt.timedelta(hours=jam)
    keluar = []
    for r in labkirim.terkirim(conn):
        if waktu.urai(r['waktu']) < sejak:
            continue
        a = angka_terakhir(conn, r['url_hasil'])
        keluar.append({'id': r['id'], 'waktu': r['waktu'], 'jenis': r['jenis'], 'lengan': r['lengan'],
                       'kategori': r['kategori'], 'umur_target_menit': r['umur_target_menit'],
                       'kelompok_umur': kelompok_umur(r['umur_target_menit']) if r['jenis'] == 'nimbrung' else None,
                       'sub_id': r['sub_id'], 'ber_link': bool(labkirim.url_di(r['teks'])), 'views': a.get('views'),
                       'suka': a.get('suka'), 'balasan': a.get('balasan'), 'kunjungan': None, 'url': r['url_hasil'],
                       'teks': labkirim.POLA_URL.sub('{LINK}', r['teks'])[:160]})
    # angka per titik (+1/+3/+6/+24 jam) dan pengikut penulis utas saat lab masuk (evaluasi berjenjang, 14 Nov)
    titik = labjenjang.per_kiriman(conn, {d['id'] for d in keluar})
    ciri = {r['kirim_id']: r for r in conn.execute('SELECT kirim_id, pengikut, rubrik FROM ciri_lab')}
    for d in keluar:
        d.update(titik.get(d['id']) or {})
        if d['id'] in ciri:
            d['pengikut_ts'], d['rubrik'] = ciri[d['id']]['pengikut'], ciri[d['id']]['rubrik']
    return keluar


def _rata(nilai):
    v = [x for x in nilai if x is not None]
    return ('%.0f' % (sum(v) / len(v))) if v else '-'


def ringkasan(data, teks_klik=None):
    if not data:
        return 'belum ada kiriman lab terkirim 24 jam terakhir.'
    per_jenis = {}
    for d in data:
        per_jenis.setdefault(d['jenis'], []).append(d)
    baris = ['kiriman 24 jam: ' + ', '.join('%d %s' % (len(v), k) for k, v in sorted(per_jenis.items())) +
             ' · ber-link %d' % sum(d['ber_link'] for d in data)]
    for nama, kunci in (('lengan', 'lengan'), ('umur TS', 'kelompok_umur'), ('kategori', 'kategori')):
        grup = {}
        for d in data:
            if d['jenis'] == 'nimbrung' or (kunci == 'kategori' and d['kategori']):
                grup.setdefault(d[kunci] or '-', []).append(d)
        for g, v in sorted(grup.items()):
            baris.append('- %s %s: n=%d · views %s · suka %s · balasan %s' % (
                nama, g, len(v), _rata(x['views'] for x in v), _rata(x['suka'] for x in v), _rata(x['balasan'] for x in v)))
    atas = sorted(data, key=lambda d: -((d['views'] or 0) + 50 * (d['suka'] or 0) + 100 * (d['balasan'] or 0)))[:3]
    baris.append('teratas:')
    for d in atas:
        baris.append('- %s%s · views %s · suka %s · balasan %s · "%s"' % (
            d['jenis'], ' ' + d['lengan'] if d['lengan'] else '', d['views'] if d['views'] is not None else '-',
            d['suka'] if d['suka'] is not None else '-', d['balasan'] if d['balasan'] is not None else '-',
            d['teks'][:70].replace('\n', ' / ')))
    baris.append(teks_klik or 'klik Shopee: belum terbaca mesin (Laporan Klik per Sub ID muncul H+1/H+2).')
    return '\n'.join(baris)


def ringkasan_topik(conn, sekarang, ta):
    """Baris perbandingan lengan topik post (semua post terkirim, angka +24 jam) + keputusan saat ini. -> (teks, data)."""
    d = data_topik(conn, sekarang)
    k = keputusan_topik(d, ta)
    baris = ['topik post (T=bertopik, N=tanpa topik; angka +24 jam):']
    for l in LENGAN_TOPIK:
        m = d[l]['matang']
        baris.append('- %s: n=%d (matang %d) · median views %s · suka %s · balasan %s%s' % (
            l, d[l]['n'], len(m), _fmt(_median(x['views'] for x in m)), _fmt(_median(x['suka'] for x in m)),
            _fmt(_median(x['balasan'] for x in m)),
            ' · klik %s' % _fmt(_median(x['klik'] for x in m)) if any(x['klik'] is not None for x in m) else ''))
    if k['mode'] == 'pemenang':
        baris.append('- keputusan: pakai %s %.0f%% post (sisanya %s) · %s' % (
            k['pemenang'], ta['eksploitasi'] * 100, 'N' if k['pemenang'] == 'T' else 'T', k['alasan']))
    else:
        baris.append('- keputusan: %s' % k['alasan'])
    return '\n'.join(baris), {'lengan': {l: {'n': d[l]['n'], 'matang': d[l]['matang']} for l in LENGAN_TOPIK},
                              'keputusan': k}


def urai_pelajaran(teks):
    d = ambil_json(teks)
    daftar = d.get('pelajaran') if isinstance(d, dict) else d
    if not isinstance(daftar, list) or not daftar:
        raise ValueError('pelajaran kosong')
    keluar = []
    for x in daftar[:3]:
        if not isinstance(x, dict) or not all(isinstance(x.get(k), str) and x[k].strip() for k in ('data', 'tafsir', 'ubah_besok')):
            raise ValueError('tiap pelajaran butuh data, tafsir, ubah_besok')
        keluar.append({k: x[k].strip()[:400] for k in ('data', 'tafsir', 'ubah_besok')})
    return keluar


def evaluasi(conn, kirim_wa=True, sekarang=None, otak=None, kabar_fn=kabar, ko=None):
    """Kiriman 24 jam + perbandingan lengan topik + 3 pelajaran claude2 -> tabel evaluasi_lab (+ WA). -> teks ringkasan."""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    data = data_evaluasi(conn, sekarang)
    teks_topik, topik_ab = ringkasan_topik(conn, sekarang, ko['topik_ab'])
    labklik.impor_folder(conn, sekarang=sekarang)        # ekspor Laporan Klik yang ditaruh pemilik (bila ada)
    aturan_j = labjenjang.aturan(ko)
    papan_j = labjenjang.papan(conn, sekarang, aturan_j)
    teks_j = labjenjang.teks_papan(papan_j, labjenjang.keputusan(papan_j, aturan_j), aturan_j)
    terbaik = post_lab_terbaik(conn, sekarang)
    teks = ringkasan(data, labklik.teks_ringkas(conn, sekarang=sekarang)) + '\n' + teks_topik + '\n' + teks_j
    if terbaik:
        teks += '\npost sendiri paling jalan 7 hari: %s views (post lain median %s) · rubrik %s · %d karakter · "%s"' % (
            terbaik['views'], _fmt(terbaik['median_post_lain']), terbaik['rubrik'] or '-', terbaik['panjang'],
            terbaik['teks'][:80].replace('\n', ' / '))
    pelajaran, catatan = [], None
    if data:
        try:
            otak = otak or labtulis.buat_otak(conn)
            h = otak.tanya(SISTEM_EVALUASI.format(rt=labtulis.rt_utuh()),
                           json.dumps({'kiriman': data, 'topik_ab': topik_ab, 'post_terbaik_7_hari': terbaik},
                                      ensure_ascii=False, indent=1), 'lab_evaluasi')
            pelajaran = urai_pelajaran(h['teks'])
        except (OtakGagal, ValueError) as e:
            catatan = 'pelajaran claude2 gagal: %s' % str(e)[:160]
    if pelajaran:
        teks += '\n\n3 pelajaran (data = fakta, tafsir = dugaan):\n' + '\n'.join(
            '%d. data: %s\n   tafsir: %s\n   besok: %s' % (i, p['data'], p['tafsir'], p['ubah_besok'])
            for i, p in enumerate(pelajaran, 1))
    elif catatan:
        teks += '\n\n' + catatan
    conn.execute('INSERT INTO evaluasi_lab (waktu, teks, data_json) VALUES (?, ?, ?)',
                 (waktu.iso(sekarang), teks, json.dumps({'kiriman': data, 'topik_ab': topik_ab, 'pelajaran': pelajaran, 'catatan': catatan},
                                                         ensure_ascii=False)))
    conn.commit()
    if kirim_wa:
        kabar_fn('EVALUASI LAB %s\n%s' % (sekarang.astimezone(waktu.WIB).strftime('%d/%m %H.%M'), teks))
    return teks


# ---------- uji & CLI ----------

# ---------- rak (Penawaran Produk dashboard affiliate) ----------

PELAJARI_PER_PANTAU = 6


def pelajari_rak(conn, sekarang, maks=PELAJARI_PER_PANTAU, mata=None):
    """Produk rak yang belum punya kartu kenal dipelajari (nama + foto). Model tidak siap/gagal = dilewati diam-diam."""
    try:
        from alat.otak import VertexGemini
        mata = mata or VertexGemini()
        if not mata.siap()[0]:
            return {'dipelajari': 0, 'gagal': [], 'catatan': 'model penglihat belum siap'}
        return rak.pelajari(conn, mata, sekarang=sekarang, maks=maks)
    except Exception as e:                                   # noqa: BLE001  (tidak boleh menggagalkan pantau/isi rak)
        return {'galat': str(e)[:160]}


def isi_rak(conn, sekarang=None, rak_node=rak.jalankan_node, tidur=time.sleep, kabar_fn=kabar, ko=None, **_):
    """`rak isi` untuk 2 kategori dengan stok rak aktif paling sedikit (CAPTCHA -> penunggu pemilik + kabar langkah)."""
    sekarang = sekarang or waktu.sekarang()
    ko = ko or konfig_otomat()
    kategori = rak.kategori_tersedikit(conn, ko)
    if not kategori:
        return {'status': 'kosong', 'alasan': 'tidak ada kategori uji dengan rak_kata di konfig'}
    lap = rak.isi(conn, kategori, rak.aturan_rak(ko).get('per_kategori', 6), ko=ko, jalankan=rak_node, tidur=tidur,
                  kabar_fn=kabar_fn, sekarang=sekarang)
    n = sum(x.get('disimpan', 0) for x in lap)
    if ko.get('pelajari_rak', True):
        pelajari_rak(conn, sekarang, maks=None)
    if n:
        kabar_fn('rak lab +%d produk dari Penawaran Produk (%s)' % (n, ', '.join(
            '%s %d' % (x['kategori'], x.get('disimpan', 0)) for x in lap)))
    return {'status': 'disimpan' if n else 'kosong', 'kategori': kategori, 'disimpan': n, 'laporan': lap}


def semua_uji(conn, sekarang=None, **kw):
    return {'nimbrung': nimbrung(conn, sekarang, uji=True, **kw), 'post': post(conn, sekarang, uji=True, **kw)}


AKSI = {'panen': jalan_panen, 'nimbrung': nimbrung, 'post': post, 'balas': balas, 'pantau': pantau,
        'semua-uji': semua_uji, 'rak': isi_rak}
BUTUH_TIDAK_JEDA = ('nimbrung', 'post', 'balas', 'semua-uji', 'rak')


def jalankan(perintah, conn, sekarang=None, kabar_fn=kabar, kunci=kunci_chrome, kirim_wa=True, **kw):
    """Satu perintah lengkap (jeda, kunci Chrome, Berhenti/OtakGagal -> kabar). -> (hasil, kode keluar)."""
    sekarang = sekarang or waktu.sekarang()
    try:
        if perintah in BUTUH_TIDAK_JEDA and dijeda(conn):
            return {'status': 'dijeda', 'alasan': 'lab dijeda pemilik sejak %s' % dijeda(conn).get('sejak')}, 0
        if perintah == 'evaluasi':
            return {'status': 'selesai', 'teks': evaluasi(conn, kirim_wa, sekarang, kw.get('otak'), kabar_fn)}, 0
        with kunci():
            return AKSI[perintah](conn, sekarang, kabar_fn=kabar_fn, **kw), 0
    except Sibuk as e:
        return {'status': 'ditahan', 'alasan': str(e)}, 0
    except Berhenti as e:
        kabar_fn('lab BERHENTI (%s): %s' % (perintah, str(e)[:200]), kunci='lab-berhenti:' + str(e)[:60],
                 jeda_ulang_jam=1)
        return {'status': 'BERHENTI', 'alasan': str(e)}, 2
    except OtakGagal as e:
        kabar_fn('lab: otak claude2 gagal (%s): %s' % (perintah, str(e)[:200]), kunci='lab-otak-gagal', jeda_ulang_jam=3)
        return {'status': 'otak gagal', 'alasan': str(e)[:300]}, 1


def main(argv=None, conn=None):
    ap = argparse.ArgumentParser(prog='python -m alat.lab.otomat', description='otomasi lab affiliate (VPS)')
    ap.add_argument('perintah', choices=('panen', 'nimbrung', 'post', 'balas', 'pantau', 'evaluasi', 'semua-uji', 'rak'))
    ap.add_argument('--tanpa-wa', action='store_true', help='evaluasi: jangan kirim ke WA')
    arg = ap.parse_args(argv)
    conn = conn or buka()
    awal = waktu.sekarang()
    hasil, kode = jalankan(arg.perintah, conn, awal, kirim_wa=not arg.tanpa_wa)
    _log(dict(hasil, perintah=arg.perintah, mulai=waktu.iso(awal), selesai=waktu.iso(waktu.sekarang())))
    if kode:
        sys.exit(kode)


if __name__ == '__main__':
    main()
