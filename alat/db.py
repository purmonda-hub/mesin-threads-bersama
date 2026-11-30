"""Basis data mesin nicho (SQLite, stdlib).

Satu berkas `nicho.db`: lokal di `data/nicho.db`, di VPS `/var/lib/nicho/nicho.db` (env `NICHO_DB`).
Prinsip handover yang dijaga skema ini:
- angka post dicatat SEBELUM post diarsip (U-AF-266) -> tabel `angka` terpisah dari status post;
- tren dihitung hanya dari data sebelum post (U-AF-260) -> `radar` menyimpan waktu snapshot;
- penulis != juri (K-20, U-AF-131) -> `draf` menyimpan penulis dan skor juri terpisah.
"""
import os
import sqlite3

from alat import AKAR

JALUR_BAWAAN = os.path.join(AKAR, 'data', 'nicho.db')

SKEMA = """
CREATE TABLE IF NOT EXISTS post (
    id                 TEXT PRIMARY KEY,      -- kode internal (P1, K1, ...) atau id Threads
    jenis              TEXT NOT NULL CHECK (jenis IN ('post', 'nimbrung', 'balasan')),
    teks               TEXT NOT NULL,
    teks_utuh          INTEGER NOT NULL DEFAULT 1,  -- 0 bila teks terpotong di bukti
    tag                TEXT,
    target             TEXT,                  -- akun/post yang dinimbrungi atau dibalas
    target_teks        TEXT,
    target_umur_menit  INTEGER,
    target_balasan     INTEGER,
    terbit             TEXT,                  -- ISO 8601 +07:00
    terbit_perkiraan   INTEGER NOT NULL DEFAULT 0,
    slot               TEXT,
    penulis            TEXT,                  -- manusia | gemini | claude-cli | vertex | ...
    draf_id            INTEGER REFERENCES draf(id),
    status             TEXT NOT NULL DEFAULT 'tayang' CHECK (status IN ('tayang', 'arsip', 'hapus')),
    catatan            TEXT
);
CREATE TABLE IF NOT EXISTS angka (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id            TEXT NOT NULL REFERENCES post(id),
    dicatat            TEXT NOT NULL,         -- ISO 8601 +07:00
    umur_menit         INTEGER,
    views              INTEGER,
    pemirsa            INTEGER,
    suka               INTEGER,
    balasan            INTEGER,               -- semua balasan (termasuk balasan sendiri)
    balasan_orang      INTEGER,               -- balasan dari orang lain
    repost             INTEGER,
    share              INTEGER,
    kunjungan_profil   INTEGER,
    pengikut_baru      INTEGER,
    sumber             TEXT NOT NULL,         -- screenshot | chrome | apify | manual
    bukti              TEXT,
    catatan            TEXT,
    UNIQUE (post_id, dicatat, sumber)
);
CREATE TABLE IF NOT EXISTS akun_angka (
    dicatat            TEXT PRIMARY KEY,
    pengikut           INTEGER,
    sumber             TEXT NOT NULL,
    bukti              TEXT
);
CREATE TABLE IF NOT EXISTS radar (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    url                TEXT NOT NULL,
    akun               TEXT,
    teks               TEXT,
    terbit             TEXT,
    diambil            TEXT NOT NULL,
    kata_kunci         TEXT,
    urutan             TEXT,                  -- top | recent | beranda
    suka               INTEGER,
    balasan            INTEGER,
    repost             INTEGER,
    share              INTEGER,
    sumber             TEXT NOT NULL,         -- apify:<aktor> | chrome
    UNIQUE (url, diambil)
);
CREATE TABLE IF NOT EXISTS tren (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    frasa              TEXT NOT NULL,
    dihitung           TEXT NOT NULL,
    suka_per_akun      REAL,
    n_akun             INTEGER,
    umur_hari          REAL,
    sah                INTEGER NOT NULL DEFAULT 0,   -- >=3 akun dan umur <=3 hari
    bukti              TEXT
);
CREATE TABLE IF NOT EXISTS draf (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    dibuat             TEXT NOT NULL,
    slot               TEXT,
    teks               TEXT NOT NULL,
    tema               TEXT,
    tren               TEXT,
    janji_emosi        TEXT,
    pemicu_balasan     TEXT,
    penulis            TEXT NOT NULL,
    juri               TEXT,
    skor               TEXT,                  -- JSON skor per butir dari juri
    lolos              INTEGER,
    alasan             TEXT
);
CREATE TABLE IF NOT EXISTS biaya (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu              TEXT NOT NULL,
    jalur              TEXT NOT NULL,         -- claude-cli | vertex | apify | ...
    model              TEXT,
    keperluan          TEXT,
    token_masuk        INTEGER,
    token_keluar       INTEGER,
    usd                REAL,
    detik              REAL,
    catatan            TEXT
);
CREATE TABLE IF NOT EXISTS kejadian (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu              TEXT NOT NULL,
    jenis              TEXT NOT NULL,         -- penunggu | login | galat | ...
    status             TEXT,
    detail             TEXT
);
CREATE TABLE IF NOT EXISTS keadaan (
    kunci              TEXT PRIMARY KEY,
    nilai              TEXT NOT NULL          -- JSON
);
CREATE TABLE IF NOT EXISTS kabar (                -- antrean kabar ke WA lewat gerbang Kirana (alat/kabar.py)
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    dibuat             TEXT NOT NULL,
    akun               TEXT NOT NULL,         -- nicho.thori | sintenasmanee_
    teks               TEXT NOT NULL,
    kunci              TEXT,                  -- untuk menahan alarm berulang
    status             TEXT NOT NULL,         -- antre | terkirim | gagal
    sewa_sampai        REAL,
    percobaan          INTEGER,
    wa_id              TEXT,
    galat              TEXT
);
CREATE TABLE IF NOT EXISTS usulan (               -- usulan kirim yang ditanyakan ke pemilik lewat WA (alat/usulan.py)
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    dibuat             TEXT NOT NULL,
    jenis              TEXT NOT NULL,         -- post | nimbrung
    slot               TEXT,
    ts_url             TEXT,
    ts_teks            TEXT,
    opsi               TEXT NOT NULL,         -- JSON [{teks, peluang, cringe, janji, penulis, topik}]
    rekomendasi        INTEGER,               -- nomor 1.. (0 = tidak ada yang layak)
    alasan             TEXT,
    batas              TEXT NOT NULL,
    status             TEXT NOT NULL,         -- menunggu | disetujui | ditolak | dikirim | tertahan | gagal | kedaluwarsa | diganti
    dipilih            INTEGER,               -- 0 = tolak
    sumber             TEXT,                  -- pemilik | otomatis
    dijawab            TEXT,
    post_id            TEXT,
    catatan            TEXT
);
CREATE TABLE IF NOT EXISTS kabar_masuk (          -- ID pesan WA yang sudah diproses (tolak ganda); nomor tidak disimpan di sini
    id                 TEXT PRIMARY KEY,
    waktu              TEXT NOT NULL,
    teks               TEXT
);
"""


def buka(jalur=None):
    """Buka (dan siapkan) basis data. `jalur=':memory:'` untuk tes."""
    jalur = jalur or os.environ.get('NICHO_DB') or JALUR_BAWAAN
    if jalur != ':memory:':
        os.makedirs(os.path.dirname(os.path.abspath(jalur)), exist_ok=True)
    # penulis & juri jalan paralel (thread) dan mencatat biaya ke koneksi yang sama; tulisan dijaga kunci di pemanggil
    conn = sqlite3.connect(jalur, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    if jalur != ':memory:':
        conn.execute('PRAGMA journal_mode = WAL')
    conn.executescript(SKEMA)
    _migrasi(conn)
    return conn


def _migrasi(conn):
    """Tambah kolom baru ke basis data lama (aman diulang)."""
    kolom = {r['name'] for r in conn.execute('PRAGMA table_info(post)')}
    if 'url' not in kolom:                      # 7 Nov: URL post asli dari pembaca Chrome
        conn.execute('ALTER TABLE post ADD COLUMN url TEXT')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS post_url ON post(url) WHERE url IS NOT NULL')
    kolom = {r['name'] for r in conn.execute('PRAGMA table_info(radar)')}
    if 'centang' not in kolom:                  # 8 Nov: centang biru penulis post (kualitas TS nimbrung)
        conn.execute('ALTER TABLE radar ADD COLUMN centang INTEGER')
    if 'tag' not in kolom:                      # 8 Nov: topik (topics) post orang -> daftar topik untuk penulis
        conn.execute('ALTER TABLE radar ADD COLUMN tag TEXT')
    kolom = {r['name'] for r in conn.execute('PRAGMA table_info(usulan)')}
    if 'pilihan_pemilik' not in kolom:          # 8 Nov: jawaban pemilik yang telat tetap dipelajari
        conn.execute('ALTER TABLE usulan ADD COLUMN pilihan_pemilik INTEGER')
    if 'diam' not in kolom:                     # 12 Nov: nomor yang terkirim bila pemilik diam (0 = tidak ada); NULL = rekomendasi
        conn.execute('ALTER TABLE usulan ADD COLUMN diam INTEGER')
    kolom = {r['name'] for r in conn.execute('PRAGMA table_info(kabar_masuk)')}
    if 'kutipan' not in kolom:                  # 28 Nov: isi pesan yang di-reply pemilik (field `kutipan` gerbang) -> sasaran rasa
        conn.execute('ALTER TABLE kabar_masuk ADD COLUMN kutipan TEXT')
    kolom = {r['name'] for r in conn.execute('PRAGMA table_info(biaya)')}
    for nama, jenis in (('token_cache', 'INTEGER'), ('usd_setara', 'REAL')):   # 7 Nov: penghitung usage
        if nama not in kolom:
            conn.execute('ALTER TABLE biaya ADD COLUMN %s %s' % (nama, jenis))
    conn.commit()
