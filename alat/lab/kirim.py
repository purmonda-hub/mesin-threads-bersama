"""Kirim post / balasan lab affiliate lewat Chrome lab (akun `sintenasmanee_`, CDP 9224), lalu catat ke DB lab.

Perintah pemilik 8 Nov 2026: kirim sekarang; post sendiri wajib memakai TOPIK; link affiliate di balasan sendiri & di
balasan nimbrung; hari ini maks 10 balasan ber-link; nimbrung punya batas sendiri dan targetnya post yang rame.
Mesin nicho (alat/kirim.py) menolak link dan memakai Chrome 9223, jadi lab memakai alat ini (node alat/browser/lab_kirim.js).

Jenis:
- post          : post utama lab. TANPA link. Wajib topik, KECUALI dipanggil eksplisit tanpa_topik=True (CLI --tanpa-topik;
                  ke node: --topik-opsional tanpa --topik). Perintah 8 Nov 13.2x: topik = variabel eksperimen.
                  Kolom `lengan` post = 'T' (bertopik) / 'N' (tanpa topik).
- balas_sendiri : balasan ke post milik akun lab, berisi tepat 1 link rakitan (alat/lab/link.py).
- nimbrung      : balasan ke post orang. Lengan A/B (1 link rakitan) atau C (tanpa link, kontrol). Rancangan §4 langkah 4.
- balas_komentar: balasan ke komentar orang DI BAWAH post lab (rancangan §4 langkah 5: "reply ... pilih dulu komen yg emg
                  valuable"). Wajib `induk_url` = post milik lab; link rakitan boleh 0 atau 1 (ikut batas link_balasan).
                  Ditambah 8 Nov (alat/lab/otomat.py balas); tabel lama dimigrasi otomatis (CHECK jenis + kolom induk_url).

Pengaman (semua sebelum Chrome disentuh; angka dari konfig/lab.json bagian "batas"):
- mesin penunggu lab (DB lab) NORMAL -> bila tidak: BERHENTI (kode keluar 2);
- jam aktif WIB; batas per hari post / nimbrung / link_balasan (balas_sendiri + nimbrung ber-link);
- jeda minimum sejak kiriman sejenis terakhir (post, nimbrung); balas_sendiri boleh langsung;
- nimbrung: post TS yang sama tidak dibalas dua kali; teks tidak sama/>=80% mirip nimbrung 7 hari terakhir; 5 kata
  pembuka tidak sama dengan nimbrung hari ini;
- teks <= 500 karakter; link hanya hasil link.rakit (s.shopee.co.id/an_redir ber-affiliate_id lab), maks 1 per teks,
  Sub ID tidak dipakai ulang.
Mode uji (ketik lalu buang) melewati batas harian & jeda saja; pengaman lain tetap. Semua percobaan dicatat di tabel
`kirim_lab` (DB lab) + data/lab/kirim.jsonl. Hanya uji=0 & status='terkirim' yang dihitung batas.

  python -m alat.lab.kirim uji-post "teks" --topik "Shopee Affiliate"
  python -m alat.lab.kirim post --berkas teks.txt --topik "Shopee Affiliate"
  python -m alat.lab.kirim post --berkas teks.txt --tanpa-topik                                    (lengan topik N)
  python -m alat.lab.kirim uji-balas "teks + link" --target <url post> [--lengan A --kategori sepwan --umur-target-menit 90]
  python -m alat.lab.kirim balas --berkas teks.txt --target <url post> ...
  python -m alat.lab.kirim balas "teks" --target <url komentar orang> --induk <url post lab>      (balas_komentar)
Jenis balasan ditentukan dari target: post milik akun lab = balas_sendiri, ada --induk = balas_komentar, selain itu = nimbrung.
"""
import argparse
import datetime as dt
import difflib
import json
import os
import re
import subprocess
import sys

from alat import AKAR, waktu
from alat.baca import Berhenti, periksa
from alat.lab import link as lablink
from alat.lab import panen
from alat.penunggu import Penunggu, galat_lokal

SKRIP = os.path.join(AKAR, 'alat', 'browser', 'lab_kirim.js')
FOLDER = os.path.join(AKAR, 'data', 'lab')
JENIS = ('post', 'balas_sendiri', 'nimbrung', 'balas_komentar')
JENIS_BALASAN = ('balas_sendiri', 'nimbrung', 'balas_komentar')
LENGAN = ('A', 'B', 'C')
LENGAN_SUSULAN = 'S'                # nimbrung: komentar tanpa link + link di balasan sendiri di bawahnya (16 Nov)
LENGAN_TOPIK = ('T', 'N')           # lengan post: T = bertopik, N = tanpa topik (eksperimen topik, 8 Nov 13.2x)
BASIS = 'https://www.threads.com'
MAKS_TOPIK = 50
BATAS_BAWAAN = {'jam_aktif': ['06:00', '23:00'],
                'per_hari': {'post': 3, 'nimbrung': 12, 'link_balasan': 10, 'balas_komentar': 15},
                'jeda_min_menit': {'post': 120, 'nimbrung': 20}, 'maks_karakter': 500, 'mirip_maks': 0.8,
                'mirip_hari': 7, 'kata_pembuka': 5}
POLA_URL = re.compile(r'https?://[^\s<>"\']+', re.I)
# tautan tanpa skema / domain mentah (dicek pada teks yang URL sahnya sudah dibuang)
POLA_LINK_LAIN = re.compile(r'https?://|www\.|\b[\w-]+\.(com|id|co|me|ly|link|shop|my|ee|net|org|io|app|gg|to)\b|'
                            r'\bs\.id/|wa\.me', re.I)
POLA_TARGET = re.compile(r'https://www\.threads\.(?:com|net)/@([\w.]+)/post/([\w-]+)/?(?:\?.*)?')
# galat dari node yang terjadi sebelum Post & bukan tanda halaman bermasalah -> tidak dilaporkan ke penunggu
GALAT_AMAN = ('topik ', 'isi kotak', 'kolom topik')

SKEMA_KIRIM = """
CREATE TABLE IF NOT EXISTS kirim_lab (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu              TEXT NOT NULL,          -- ISO 8601 +07:00
    jenis              TEXT NOT NULL CHECK (jenis IN ('post', 'balas_sendiri', 'nimbrung', 'balas_komentar')),
    uji                INTEGER NOT NULL DEFAULT 0,
    teks               TEXT NOT NULL,
    topik              TEXT,
    target_url         TEXT,                   -- post yang dibalas (kanonik, tanpa query)
    url_hasil          TEXT,                   -- URL post/balasan lab setelah terkirim (null bila tidak ketemu)
    lengan             TEXT,                   -- A | B | C (nimbrung) · T | N (post bertopik / tanpa topik)
    kategori           TEXT,                   -- kode konfig/lab_kategori.json
    sub_id             TEXT,                   -- sub_id link di teks (v1-v2-...)
    umur_target_menit  INTEGER,
    status             TEXT NOT NULL CHECK (status IN ('ditahan', 'uji', 'uji_gagal', 'gagal', 'terkirim')),
    galat              TEXT,
    induk_url          TEXT                    -- balas_komentar: post lab tempat komentar itu berada
);
CREATE INDEX IF NOT EXISTS kirim_lab_jenis ON kirim_lab(jenis, uji, status);
"""
KOLOM_KIRIM = ('waktu', 'jenis', 'uji', 'teks', 'topik', 'target_url', 'url_hasil', 'lengan', 'kategori', 'sub_id',
               'umur_target_menit', 'status', 'galat', 'induk_url')


# ---------- konfigurasi & basis data ----------

def muat_batas(konfig=None):
    b = dict(BATAS_BAWAAN)
    b.update({k: v for k, v in ((konfig or panen.konfig()).get('batas') or {}).items() if not k.startswith('_')})
    return b


def akun_lab():
    return os.environ.get('LAB_AKUN') or panen.konfig().get('akun_threads') or 'sintenasmanee_'


def siapkan(conn):
    _migrasi(conn)
    conn.executescript(SKEMA_KIRIM)
    return conn


def _migrasi(conn):
    """Tabel kirim_lab lama (CHECK tanpa 'balas_komentar', tanpa induk_url) -> dibangun ulang, isi disalin utuh."""
    r = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'kirim_lab'").fetchone()
    if not r or 'balas_komentar' in r['sql']:
        return
    lama = [k['name'] for k in conn.execute('PRAGMA table_info(kirim_lab)')]
    kolom = ', '.join(['id'] + [k for k in KOLOM_KIRIM if k in lama])
    buat_tabel = SKEMA_KIRIM[:SKEMA_KIRIM.index('CREATE INDEX')].strip()
    conn.commit()
    try:
        conn.execute('BEGIN')
        conn.execute('DROP INDEX IF EXISTS kirim_lab_jenis')
        conn.execute('ALTER TABLE kirim_lab RENAME TO kirim_lab_lama')
        conn.execute(buat_tabel)
        conn.execute('INSERT INTO kirim_lab (%s) SELECT %s FROM kirim_lab_lama' % (kolom, kolom))
        conn.execute('DROP TABLE kirim_lab_lama')
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def buka(jalur=None):
    return siapkan(panen.buka(jalur))


# ---------- teks ----------

def url_di(teks):
    return POLA_URL.findall(teks or '')


def ada_link(teks):
    return bool(url_di(teks) or POLA_LINK_LAIN.search(teks or ''))


def ratakan(teks):
    """Untuk perbandingan mirip: tanpa URL, huruf kecil, tanpa tanda baca, spasi tunggal."""
    t = POLA_URL.sub(' ', teks or '').lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', t)).strip()


def pembuka(teks, n=5):
    return ' '.join(ratakan(teks).split()[:n])


def kanon_target(url):
    """URL post Threads -> (url kanonik, akun) atau (None, None)."""
    m = POLA_TARGET.fullmatch((url or '').strip())
    if not m:
        return None, None
    return '%s/@%s/post/%s' % (BASIS, m.group(1), m.group(2)), m.group(1)


def periksa_teks(jenis, teks, topik=None, lengan=None, batas=None, tanpa_topik=False):
    """Aturan isi tanpa basis data. -> (ok, alasan, info link {'sub_id', 'sub_ids', 'origin_link'} | None)."""
    batas = batas or BATAS_BAWAAN
    if not teks or not teks.strip():
        return False, 'teks kosong', None
    if len(teks) > batas['maks_karakter']:
        return False, 'teks %d karakter (> %d)' % (len(teks), batas['maks_karakter']), None
    if jenis == 'post':
        if ada_link(teks):
            return False, 'post utama tidak boleh memuat link (link hanya di balas_sendiri/nimbrung)', None
        if tanpa_topik:
            if topik and topik.strip():
                return False, 'tanpa_topik tetapi topik diisi', None
            return True, 'ok', None
        if not topik or not topik.strip():
            return False, 'post wajib memakai topik (tanpa topik hanya dengan tanpa_topik=True / --tanpa-topik)', None
        if len(topik.strip()) > MAKS_TOPIK or ada_link(topik) or '\n' in topik:
            return False, 'topik tidak sah', None
        return True, 'ok', None
    urls = url_di(teks)
    if len(urls) > 1:
        return False, 'maks 1 link per balasan (ada %d)' % len(urls), None
    info = None
    if urls:
        try:
            info = lablink.urai(urls[0])
        except lablink.LinkTidakSah as e:
            return False, 'link asing ditolak: %s' % e, None
    sisa = POLA_URL.sub(' ', teks)
    if POLA_LINK_LAIN.search(sisa):
        return False, 'teks memuat link/domain selain link rakitan lab', None
    if jenis == 'balas_sendiri' and not info:
        return False, 'balas_sendiri wajib berisi 1 link rakitan lab', None
    if jenis == 'balas_komentar' and lengan:
        return False, 'balas_komentar tidak memakai lengan', None
    if jenis == 'nimbrung':
        if lengan == LENGAN_SUSULAN:              # komentar tanpa link; link menyusul sebagai balas_sendiri di bawahnya
            return (False, 'lengan S: link ditaruh di balasan susulan, bukan di komentar', None) if info else (True, 'ok', None)
        if lengan not in LENGAN:
            return False, 'nimbrung wajib punya lengan A/B/C', None
        if lengan == 'C' and info:
            return False, 'lengan C (kontrol) tidak boleh memuat link', None
        if lengan in ('A', 'B') and not info:
            return False, 'lengan %s wajib berisi 1 link rakitan lab' % lengan, None
    return True, 'ok', info


# ---------- pengaman berbasis riwayat ----------

def _menit(hhmm):
    j, m = hhmm.split(':')
    return int(j) * 60 + int(m)


def dalam_jam_aktif(sekarang, batas):
    awal, akhir = batas['jam_aktif']
    m = sekarang.astimezone(waktu.WIB).hour * 60 + sekarang.astimezone(waktu.WIB).minute
    return _menit(awal) <= m < _menit(akhir)


def terkirim(conn, jenis=None):
    q = "SELECT * FROM kirim_lab WHERE uji = 0 AND status = 'terkirim'"
    return [r for r in conn.execute(q) if jenis is None or r['jenis'] in ((jenis,) if isinstance(jenis, str) else jenis)]


def boleh_kirim(conn, jenis, teks, sekarang, batas, target_url=None, sub_id=None, uji=False):
    """Pengaman berbasis riwayat kirim_lab. -> (ok, alasan)."""
    if not dalam_jam_aktif(sekarang, batas):
        return False, 'di luar jam aktif %s WIB' % '–'.join(batas['jam_aktif'])
    hari = sekarang.astimezone(waktu.WIB).date()
    semua = terkirim(conn)
    sejenis = [r for r in semua if r['jenis'] == jenis]
    hari_ini = [r for r in sejenis if waktu.urai(r['waktu']).date() == hari]
    if not uji:
        if jenis in batas['per_hari'] and len(hari_ini) >= batas['per_hari'][jenis]:
            return False, 'batas harian %s tercapai (%d/%d)' % (jenis, len(hari_ini), batas['per_hari'][jenis])
        if jenis != 'post' and url_di(teks):
            n = sum(1 for r in semua if r['jenis'] in JENIS_BALASAN and url_di(r['teks'])
                    and waktu.urai(r['waktu']).date() == hari)
            if n >= batas['per_hari']['link_balasan']:
                return False, 'batas harian balasan ber-link tercapai (%d/%d)' % (n, batas['per_hari']['link_balasan'])
        jeda = batas['jeda_min_menit'].get(jenis)
        if jeda and sejenis:
            selang = (sekarang - max(waktu.urai(r['waktu']) for r in sejenis)).total_seconds() / 60
            if selang < jeda:
                return False, 'jeda %s baru %d mnt (< %d)' % (jenis, selang, jeda)
    if sub_id and any(r['sub_id'] == sub_id for r in semua):
        return False, 'sub_id %s sudah dipakai kiriman lain' % sub_id
    if jenis == 'nimbrung':
        if target_url and any(r['target_url'] == target_url for r in sejenis):
            return False, 'post TS ini sudah pernah dinimbrungi'
        akun_ts = kanon_target(target_url)[1] if target_url else None
        sehari = sekarang - dt.timedelta(hours=24)
        if akun_ts and any(kanon_target(r['target_url'] or '')[1] == akun_ts and waktu.urai(r['waktu']) >= sehari
                           for r in sejenis):
            return False, 'akun TS @%s sudah dinimbrungi dalam 24 jam' % akun_ts
        sejak = sekarang - dt.timedelta(days=batas['mirip_hari'])
        rata = ratakan(teks)
        for r in sejenis:
            if waktu.urai(r['waktu']) < sejak:
                continue
            rasio = difflib.SequenceMatcher(None, rata, ratakan(r['teks'])).ratio()
            if rasio >= batas['mirip_maks']:
                return False, 'teks %d%% mirip nimbrung #%d (maks <%d%%)' % (rasio * 100, r['id'], batas['mirip_maks'] * 100)
        awal = pembuka(teks, batas['kata_pembuka'])
        if awal and any(pembuka(r['teks'], batas['kata_pembuka']) == awal for r in hari_ini):
            return False, 'kalimat pembuka "%s" sudah dipakai nimbrung hari ini' % awal
    return True, 'boleh'


# ---------- node & catatan ----------

def jalankan_node(mode, *arg, batas=360):
    k = panen.konfig()
    cdp = os.environ.get('LAB_CDP') or k['cdp']
    r = subprocess.run(['node', SKRIP, mode, *arg], capture_output=True, text=True, encoding='utf-8', errors='replace',
                       timeout=batas, env=dict(os.environ, NICHO_CDP=cdp, LAB_AKUN=akun_lab()))
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def _catat(conn, isi, folder):
    kolom = KOLOM_KIRIM
    cur = conn.execute('INSERT INTO kirim_lab (%s) VALUES (%s)' % (', '.join(kolom), ', '.join('?' * len(kolom))),
                       tuple(isi.get(k) for k in kolom))
    conn.commit()
    isi['id'] = cur.lastrowid
    _jsonl(isi, folder)
    return cur.lastrowid


def _jsonl(isi, folder):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'kirim.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(isi, ensure_ascii=False) + '\n')


def kirim(conn, jenis, teks, target_url=None, topik=None, lengan=None, kategori=None, sub_id=None,
          umur_target_menit=None, uji=False, jalankan=jalankan_node, topik_opsional=False, sekarang=None,
          batas=None, folder=FOLDER, akun=None, induk_url=None, tanpa_topik=False, cek=panen.cek_ringan_lab,
          gambar=None):
    """-> dict {'status': 'terkirim'|'uji'|'uji_gagal'|'ditahan'|'gagal', 'alasan', 'id', 'url_hasil'?}.
    Raise Berhenti bila penunggu lab tidak NORMAL atau halaman menunjukkan login hilang / pembatasan."""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    batas = batas or muat_batas()
    akun = akun or akun_lab()
    teks = (teks or '').replace('\r', '').strip()
    topik = topik.strip() if topik else None
    lengan = lengan.upper() if lengan else None
    lengan_minta = lengan
    if jenis == 'post':
        lengan = 'N' if tanpa_topik else 'T'
    kanon, akun_target = kanon_target(target_url) if target_url else (None, None)
    induk, akun_induk = kanon_target(induk_url) if induk_url else (None, None)
    catatan = {'waktu': waktu.iso(sekarang), 'jenis': jenis, 'uji': int(bool(uji)), 'teks': teks, 'topik': topik,
               'target_url': kanon or target_url, 'url_hasil': None, 'lengan': lengan, 'kategori': kategori,
               'sub_id': sub_id, 'umur_target_menit': umur_target_menit, 'induk_url': induk or induk_url}

    def tahan(alasan):
        i = _catat(conn, dict(catatan, status='ditahan', galat=alasan), folder)
        return {'status': 'ditahan', 'alasan': alasan, 'id': i}

    p = Penunggu(conn)
    boleh, alasan = p.gerbang(cek)
    if not boleh:
        tahan('mesin penunggu lab: ' + alasan)
        raise Berhenti('mesin penunggu lab: ' + alasan)
    if jenis not in JENIS:
        return tahan('jenis tidak dikenal: %r' % (jenis,))
    if jenis == 'post' and target_url:
        return tahan('post utama tidak memakai target')
    if jenis == 'post' and lengan_minta and lengan_minta != lengan:
        return tahan('lengan post %s tidak sesuai (%s)' % (lengan_minta, 'tanpa_topik' if tanpa_topik else 'bertopik'))
    if tanpa_topik and jenis != 'post':
        return tahan('tanpa_topik hanya untuk post utama')
    if jenis != 'post':
        if not kanon:
            return tahan('target_url bukan URL post Threads yang sah')
        if jenis == 'balas_sendiri' and akun_target != akun:
            return tahan('balas_sendiri hanya ke post milik @%s' % akun)
        if jenis == 'nimbrung' and akun_target == akun:
            return tahan('nimbrung tidak boleh ke post milik sendiri (pakai balas_sendiri)')
        if jenis == 'balas_komentar':
            if akun_target == akun:
                return tahan('balas_komentar hanya ke komentar orang lain')
            if not induk or akun_induk != akun:
                return tahan('balas_komentar wajib induk_url = post milik @%s' % akun)
        if topik:
            return tahan('topik hanya untuk post utama')
    if induk_url and jenis != 'balas_komentar':
        return tahan('induk_url hanya untuk balas_komentar')
    if kategori is not None and kategori not in lablink.kategori_lab():
        return tahan('kode kategori tidak dikenal: %r' % (kategori,))
    if umur_target_menit is not None and (not isinstance(umur_target_menit, int) or umur_target_menit < 0):
        return tahan('umur_target_menit tidak sah')
    ok, alasan, info = periksa_teks(jenis, teks, topik, None if jenis == 'post' else lengan, batas, tanpa_topik)
    if not ok:
        return tahan(alasan)
    if info:
        if sub_id and sub_id != info['sub_id']:
            return tahan('sub_id %s tidak sama dengan sub_id link (%s)' % (sub_id, info['sub_id']))
        catatan['sub_id'] = sub_id = info['sub_id']
        s = info['sub_ids']
        if len(s) == 5 and s[0] == 'lab':          # format sub_id_untuk: lab-YYMMDD-<jenis><n>-<kategori>-<lengan>
            if kategori and s[3] != kategori:
                return tahan('kategori %s tidak sama dengan sub_id (%s)' % (kategori, s[3]))
            if lengan and s[4] != lengan:
                return tahan('lengan %s tidak sama dengan sub_id (%s)' % (lengan, s[4]))
            catatan['kategori'] = kategori = kategori or (s[3] if s[3] in lablink.kategori_lab() else None)
    elif sub_id:
        return tahan('sub_id diberikan tetapi teks tanpa link')
    ok, alasan = boleh_kirim(conn, jenis, teks, sekarang, batas, target_url=kanon, sub_id=sub_id, uji=uji)
    if not ok:
        return tahan(alasan)

    folder_teks = os.path.join(folder, 'teks')
    os.makedirs(folder_teks, exist_ok=True)
    berkas = os.path.join(folder_teks, '%s-%s.txt' % (dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'), jenis))
    with open(berkas, 'w', encoding='utf-8') as f:
        f.write(teks)
    mode = ('uji-' if uji else '') + ('post' if jenis == 'post' else 'balas')
    if jenis == 'post':
        if tanpa_topik:
            arg = [berkas, '--topik-opsional']                    # tanpa --topik: node tidak memasang topik
        else:
            arg = [berkas, '--topik', topik] + (['--topik-opsional'] if topik_opsional else [])
    else:
        arg = [kanon, berkas]
    # gambar (10 Nov): foto ASLI produk dari penjual (rak fakta `foto`) atau ilustrasi; hanya berkas yang benar-benar ada
    for g in [g for g in (gambar or []) if g and os.path.isfile(g)][:4]:
        arg += ['--gambar', g]
    h = jalankan(mode, *arg) or {}

    galat = h.get('galat')
    catatan_lain = [c for c in (h.get('topik_catatan'), h.get('galat_url'), h.get('catatan_klik')) if c]
    if uji:
        status = 'uji' if h.get('isi_cocok') and not galat else 'uji_gagal'
        alasan = galat or ('isi cocok' if h.get('isi_cocok') else 'isi kotak TIDAK cocok')
    elif h.get('terkirim'):
        status, alasan = 'terkirim', h.get('toast') or 'dialog tertutup'
        catatan['url_hasil'] = h.get('url_hasil')
    else:
        status, alasan = 'gagal', galat or 'tidak terbukti terkirim'
    if jenis == 'post' and h.get('topik_terpasang') is False:
        catatan['topik'] = None                                   # --topik-opsional: lanjut tanpa topik
        catatan['lengan'] = 'N'
    galat_simpan = '; '.join([alasan] + catatan_lain) if status != 'terkirim' else ('; '.join(catatan_lain) or None)
    i = _catat(conn, dict(catatan, status=status, galat=galat_simpan, isi_kotak=h.get('isi_kotak'),
                          dibuang=h.get('dibuang')), folder)
    hasil = {'status': status, 'alasan': alasan, 'id': i, 'url_hasil': catatan['url_hasil']}
    if catatan_lain:
        hasil['catatan'] = '; '.join(catatan_lain)
    gagal_muat_lama = p.k.get('gagal_muat', 0)
    try:
        periksa(dict(h, galat=None), p)                   # login hilang / pembatasan di halaman -> Berhenti
    except Berhenti as e:
        conn.execute('UPDATE kirim_lab SET galat = ? WHERE id = ?', (('%s; BERHENTI: %s' % (galat_simpan or '', e)).strip('; '), i))
        conn.commit()
        _jsonl({'id': i, 'waktu': waktu.iso(sekarang), 'berhenti': str(e)}, folder)
        raise
    if galat and not galat.startswith(GALAT_AMAN) and not galat_lokal(galat):   # gagal kirim dihitung penunggu (2x -> TAHAN)
        p.k['gagal_muat'] = gagal_muat_lama           # periksa() melapor 'ok' (reset hitungan); kirim ini justru gagal
        p.lapor('muat_gagal', 'kirim lab %s: %s' % (jenis, galat[:160]))
    return hasil


# ---------- CLI ----------

def main(argv=None, conn=None, jalankan=jalankan_node, sekarang=None, folder=FOLDER):
    ap = argparse.ArgumentParser(prog='python -m alat.lab.kirim', description='kirim post/balasan lab (lewat semua pengaman)')
    ap.add_argument('mode', choices=('uji-post', 'post', 'uji-balas', 'balas'))
    ap.add_argument('teks', nargs='?', help='teks (atau pakai --berkas)')
    ap.add_argument('--berkas', help='berkas teks UTF-8')
    ap.add_argument('--target', help='URL post Threads yang dibalas (mode balas)')
    ap.add_argument('--topik', help='topik post (wajib untuk post)')
    ap.add_argument('--topik-opsional', action='store_true', help='bila topik tidak ada di saran, lanjut tanpa topik')
    ap.add_argument('--tanpa-topik', action='store_true', help='post SENGAJA tanpa topik (lengan topik N, eksperimen)')
    ap.add_argument('--lengan', choices=LENGAN)
    ap.add_argument('--kategori')
    ap.add_argument('--sub-id')
    ap.add_argument('--umur-target-menit', type=int)
    ap.add_argument('--induk', help='post lab tempat komentar target berada (-> jenis balas_komentar)')
    arg = ap.parse_args(argv)
    if bool(arg.teks) == bool(arg.berkas):
        ap.error('isi salah satu: teks atau --berkas')
    teks = arg.teks
    if arg.berkas:
        with open(arg.berkas, encoding='utf-8') as f:
            teks = f.read()
    conn = conn or buka()
    if arg.mode.endswith('post'):
        jenis = 'post'
    elif arg.induk:
        jenis = 'balas_komentar'
    else:
        jenis = 'balas_sendiri' if kanon_target(arg.target)[1] == akun_lab() else 'nimbrung'
    try:
        h = kirim(conn, jenis, teks, target_url=arg.target, topik=arg.topik, lengan=arg.lengan, kategori=arg.kategori,
                  sub_id=arg.sub_id, umur_target_menit=arg.umur_target_menit, uji=arg.mode.startswith('uji-'),
                  jalankan=jalankan, topik_opsional=arg.topik_opsional, sekarang=sekarang, folder=folder,
                  induk_url=arg.induk, tanpa_topik=arg.tanpa_topik)
    except Berhenti as e:
        print('BERHENTI:', e)
        sys.exit(2)
    print(json.dumps(dict(h, jenis=jenis), ensure_ascii=False))
    if h['status'] not in ('terkirim', 'uji'):
        sys.exit(1)


if __name__ == '__main__':
    main()
