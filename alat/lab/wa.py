"""Perintah lab & obrolan ber-otak lewat WA (saluran `threads` gerbang Kirana, layanan nicho-kabar).

Perintah pemilik 8 Nov 2026: "aku ingin bisa lihat hasil evaluasi lewat wa juga bisa minta jg jadi kaya chat biasa
pake otak". `alat.kabar.terima` meneruskan ke sini:
- teks berawalan "lab" (atau menyebut akun lab) -> `tangani_lab(conn, teks)`;
- kalimat bebas (bukan perintah nicho) -> `ngobrol(conn, teks)`.
Keduanya -> teks jawaban segera, ATAU None bila jawaban dikirim belakangan (thread) lewat `kabarkan`.

Perintah lab cepat (tanpa AI): lab status · lab evaluasi · lab rak · lab jeda · lab lanjut · lab bantuan.
"lab <kalimat lain>" = ngobrol dengan fokus lab.

Obrolan (10 Nov, "Kirana punya otak"): kalimat bebas dijawab agen SELIDIK `claude2` yang boleh MEMBACA kode, data,
dan log (alat/kirana.py; batas 600 dtk). Bila agen itu gagal/kehabisan waktu, jatuh ke cara lama: otak `claude2`
tanpa tools yang menjawab dari data konteks saja (batas 180 dtk). Maks 1 obrolan berjalan; maks 40 per hari.
Perubahan kode hanya lewat `perbaiki <masalah>` -> usul di cabang terpisah -> `pasang`/`buang` (alat/kirana.py).
Riwayat obrolan: tabel `obrolan_wa` di DB nicho. DB lab: env LAB_DB, bawaan <AKAR>/data/lab.db.

Catatan skema: tabel `evaluasi_lab` dan rak produk dibuat modul paralel (alat/lab/otomat.py, rak.py). Kolomnya dibaca
secara introspektif (nama kolom umum), jadi modul ini tidak gagal bila skemanya sedikit berbeda atau belum ada.
"""
import os
import re
import sqlite3
import sys
import threading

from alat import AKAR, db, kabar, waktu

MAKS_OBROLAN_HARI = 40
BATAS_OTAK_DETIK = 180
MAKS_KONTEKS = 6000
MAKS_JAWABAN = 1500             # prompt meminta <= 1.200; potong keras sedikit di atasnya
GILIRAN_RIWAYAT = 8
EVALUASI_BASI_JAM = 6
KUNCI_HITUNG = 'obrolan_wa_hitung'
KUNCI_JEDA_LAB = 'lab_jeda'
KUNCI_UJI_KLIK = 'uji_klik'

SKEMA_OBROLAN = """
CREATE TABLE IF NOT EXISTS obrolan_wa (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu   TEXT NOT NULL,                 -- ISO 8601 +07:00
    peran   TEXT NOT NULL CHECK (peran IN ('pemilik', 'otak')),
    teks    TEXT NOT NULL
);
"""

BANTUAN_LAB = ('perintah lab: lab status (penunggu, kiriman hari ini vs batas, jeda, uji klik) · lab evaluasi · '
               'lab rak (produk aktif) · lab jeda (hentikan otomasi lab) · lab lanjut (lepas jeda + penunggu yang '
               'menunggumu, mis. sesudah CAPTCHA kamu selesaikan lewat noVNC) · lab bantuan\n'
               'lab <kalimat bebas> = ngobrol soal lab: Kirana menyelidiki dulu kode, data, dan log lab (otak claude2).\n'
               'lab perbaiki <masalah> = Kirana membuat usul perbaikan di cabang terpisah; `pasang` memasang, '
               '`buang` membatalkan.')

PERINTAH_AKSI = 'lab jeda, lab lanjut, lab evaluasi, jeda, lanjut'

# Prompt cara lama (tanpa tools): dipakai hanya bila agen selidik (alat/kirana.py) gagal atau kehabisan waktu.
SISTEM = """Kamu Kirana, asisten operator dua mesin Threads milik pemilik: akun nicho.thori (mesin nicho) dan akun lab affiliate
Shopee sintenasmanee_ (mesin lab). Pemilik mengobrol denganmu lewat WhatsApp.

Aturan:
- Bahasa Indonesia santai, boleh campur istilah Inggris. JANGAN menjawab dalam bahasa Inggris.
- Kali ini kamu tidak bisa membuka kode, DB, atau log (agen selidik sedang tidak bisa dipakai): jawab HANYA dari DATA
  KONTEKS di pesan. Bedakan jelas FAKTA (tertulis di data) dan DUGAAN (tafsiranmu; tandai "dugaan").
- Jujur bila data tidak ada atau belum cukup; jangan mengarang angka, klik, atau hasil.
- Gaya WA: teks polos, maksimal 1.200 karakter, tanpa tabel markdown, tanpa heading, tanpa **tebal**. Daftar pendek pakai "- ".
- Dalam jawaban ini kamu tidak melakukan aksi apa pun. Bila pemilik minta aksi, sebutkan perintah persis yang bisa ia
  ketik di WA: "lab jeda", "lab lanjut", "jeda", "lanjut", "lab evaluasi", "status", "lab status". Bila ia minta
  PERUBAHAN (kode, batas, jadwal, prompt), sarankan mengetik: perbaiki <masalahnya>. Itu membuat usul perbaikan di
  cabang terpisah yang baru terpasang setelah ia membalas "pasang". Login, CAPTCHA, dan kredensial tetap urusan pemilik.
- Jangan pernah meminta atau menulis sandi, token, OTP, atau nomor pribadi."""

_kunci_obrolan = threading.Lock()
_kunci_evaluasi = threading.Lock()


# ---------- basis data ----------

def jalur_lab():
    """LAB_DB, atau lab.db di sebelah NICHO_DB: layanan nicho-kabar jalan dari worktree ~/mesin-nicho dengan
    NICHO_DB=<repo>/data/nicho.db, sedangkan DB lab yang dipakai mesin lab ada di <repo>/data/lab.db (8 Nov)."""
    if os.environ.get('LAB_DB'):
        return os.environ['LAB_DB']
    nicho = os.environ.get('NICHO_DB') or ''
    if os.path.isabs(nicho):
        return os.path.join(os.path.dirname(nicho), 'lab.db')
    return os.path.join(AKAR, 'data', 'lab.db')


def buka_lab(buat=False):
    """Koneksi DB lab, atau None bila berkasnya belum ada (kecuali `buat`). Tidak membuat skema lab."""
    jalur = jalur_lab()
    if jalur != ':memory:' and not os.path.exists(jalur):
        if not buat:
            return None
        os.makedirs(os.path.dirname(os.path.abspath(jalur)), exist_ok=True)
    conn = sqlite3.connect(jalur, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def ada_tabel(conn, nama):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (nama,)).fetchone())


def kolom(conn, tabel):
    return [r[1] for r in conn.execute('PRAGMA table_info(%s)' % tabel)]


def _pilih(daftar, calon):
    return next((c for c in calon if c in daftar), None)


def _jalur_db(conn):
    """Berkas DB dari koneksi (kosong = :memory:)."""
    for r in conn.execute('PRAGMA database_list'):
        if r[1] == 'main':
            return r[2] or ''
    return ''


def _keadaan_lab(conn_lab, kunci):
    if not conn_lab or not ada_tabel(conn_lab, 'keadaan'):
        return None
    return kabar.keadaan(conn_lab, kunci)


def _jam(teks_waktu):
    try:
        return waktu.urai(teks_waktu.replace('Z', '+00:00'))
    except (AttributeError, ValueError, TypeError):
        return None


# ---------- isi perintah lab ----------

def kiriman_hari_ini(conn_lab, sekarang):
    if not ada_tabel(conn_lab, 'kirim_lab'):
        return []
    hari = sekarang.astimezone(waktu.WIB).date()
    return [r for r in conn_lab.execute('SELECT * FROM kirim_lab ORDER BY id')
            if _jam(r['waktu']) and _jam(r['waktu']).date() == hari]


def _batas_lab():
    from alat.lab import kirim
    try:
        return kirim.muat_batas()
    except Exception:                                   # konfig rusak/tidak ada -> angka bawaan
        return kirim.BATAS_BAWAAN


def teks_status_lab(conn_lab, sekarang=None):
    from alat.lab.kirim import url_di
    from alat.penunggu import Penunggu
    sekarang = sekarang or waktu.sekarang()
    baris = ['lab status %s WIB' % sekarang.astimezone(waktu.WIB).strftime('%H.%M')]
    if ada_tabel(conn_lab, 'keadaan'):
        boleh, alasan = Penunggu(conn_lab).boleh_aksi()
        baris.append('penunggu lab: %s' % ('NORMAL' if boleh else alasan))
    else:
        baris.append('penunggu lab: belum pernah jalan (tabel keadaan belum ada)')
    jeda = _keadaan_lab(conn_lab, KUNCI_JEDA_LAB)
    if jeda:
        sejak = _jam((jeda or {}).get('sejak') if isinstance(jeda, dict) else None)
        baris.append('otomasi lab: DIJEDA%s (ketik "lab lanjut")' % (' sejak %s' % sejak.strftime('%d/%m %H.%M') if sejak else ''))
    else:
        baris.append('otomasi lab: tidak dijeda')
    if not ada_tabel(conn_lab, 'kirim_lab'):
        baris.append('kiriman: belum ada (tabel kirim_lab belum dibuat)')
    else:
        b = _batas_lab()
        per = b.get('per_hari') or {}
        semua = kiriman_hari_ini(conn_lab, sekarang)
        ok = [r for r in semua if not r['uji'] and r['status'] == 'terkirim']
        n = {j: [r for r in ok if r['jenis'] == j] for j in ('post', 'nimbrung', 'balas_sendiri')}
        lengan = ' · '.join('%s %d' % (x, sum(1 for r in n['nimbrung'] if r['lengan'] == x)) for x in ('A', 'B', 'C'))
        link = sum(1 for r in ok if r['jenis'] in ('balas_sendiri', 'nimbrung') and url_di(r['teks']))
        baris.append('hari ini terkirim: post %d/%s · nimbrung %d/%s (%s) · balas_sendiri %d · balasan ber-link %d/%s' % (
            len(n['post']), per.get('post', '-'), len(n['nimbrung']), per.get('nimbrung', '-'), lengan,
            len(n['balas_sendiri']), link, per.get('link_balasan', '-')))
        lain = {s: sum(1 for r in semua if r['status'] == s) for s in ('ditahan', 'gagal', 'uji', 'uji_gagal')}
        if any(lain.values()):
            baris.append('lainnya: ' + ' · '.join('%s %d' % (k, v) for k, v in lain.items() if v))
        for r in ok[-3:]:
            baris.append('- %s %s%s "%s"%s' % (
                _jam(r['waktu']).strftime('%H.%M'), r['jenis'], ' ' + r['lengan'] if r['lengan'] else '',
                (r['teks'] or '')[:70].replace('\n', ' / '), '\n  ' + r['url_hasil'] if r['url_hasil'] else ''))
    uji = _keadaan_lab(conn_lab, KUNCI_UJI_KLIK)
    if uji:
        baris.append('uji klik: %s' % (uji if isinstance(uji, str) else ', '.join('%s=%s' % kv for kv in uji.items())
                                       if isinstance(uji, dict) else uji))
    else:
        baris.append('uji klik link rakitan (lab-uji-rakit): belum ada hasil tercatat di DB lab '
                     '(Laporan Klik Shopee muncul H+1 setelah 15.30)')
    return '\n'.join(baris)


def evaluasi_terbaru(conn_lab):
    """-> (teks, datetime|None) evaluasi lab terbaru, atau (None, None)."""
    if not conn_lab or not ada_tabel(conn_lab, 'evaluasi_lab'):
        return None, None
    k = kolom(conn_lab, 'evaluasi_lab')
    k_teks = _pilih(k, ('teks', 'ringkasan', 'isi', 'hasil', 'laporan'))
    k_waktu = _pilih(k, ('waktu', 'dibuat', 'dihitung', 'tanggal', 'diambil'))
    if not k_teks:
        return None, None
    urut = 'id' if 'id' in k else 'rowid'
    r = conn_lab.execute('SELECT %s AS teks%s FROM evaluasi_lab ORDER BY %s DESC LIMIT 1' % (
        k_teks, ', %s AS waktu' % k_waktu if k_waktu else '', urut)).fetchone()
    if not r or not r['teks']:
        return None, None
    return str(r['teks']), _jam(r['waktu']) if k_waktu else None


def teks_rak(conn_lab, maks=15):
    tabel = next((t for t in ('rak', 'rak_produk', 'produk_rak', 'produk') if ada_tabel(conn_lab, t)), None)
    if not tabel:
        return 'rak produk lab belum ada (modul rak belum mengisi DB lab).'
    k = kolom(conn_lab, tabel)
    syarat = ''
    if 'aktif' in k:
        syarat = 'WHERE aktif = 1'
    elif 'status' in k:
        syarat = "WHERE status IN ('aktif', 'active', 'siap')"
    urut = 'id' if 'id' in k else 'rowid'
    rows = conn_lab.execute('SELECT * FROM %s %s ORDER BY %s DESC LIMIT ?' % (tabel, syarat, urut), (maks,)).fetchall()
    if not rows:
        return 'rak produk lab: kosong (tidak ada produk aktif).'
    k_nama = _pilih(k, ('nama', 'judul', 'nama_produk', 'produk', 'origin_link', 'url'))
    keluar = ['rak produk aktif (%d):' % len(rows)]
    for r in rows:
        bagian = [str(r[k_nama])[:70] if k_nama and r[k_nama] else '(tanpa nama)']
        for c, f in (('harga', 'Rp%s'), ('kategori', '%s'), ('rating', '★%s'), ('terjual', '%s terjual')):
            if c in k and r[c] not in (None, ''):
                bagian.append(f % r[c])
        keluar.append('- ' + ' · '.join(bagian))
    return '\n'.join(keluar)


def kiriman_terakhir(conn_lab, n=10):
    if not ada_tabel(conn_lab, 'kirim_lab'):
        return '(belum ada tabel kirim_lab)'
    k = kolom(conn_lab, 'kirim_lab')
    angka = [c for c in ('views', 'suka', 'balasan', 'klik') if c in k]
    rows = conn_lab.execute('SELECT * FROM kirim_lab WHERE uji = 0 ORDER BY id DESC LIMIT ?', (n,)).fetchall()
    if not rows:
        return '(belum ada kiriman)'
    keluar = []
    for r in rows:
        a = ' · '.join('%s %s' % (c, r[c]) for c in angka if r[c] is not None)
        keluar.append('- #%d %s %s%s [%s]%s "%s"%s' % (
            r['id'], (r['waktu'] or '')[:16], r['jenis'], ' ' + r['lengan'] if r['lengan'] else '', r['status'],
            ' kategori ' + r['kategori'] if r['kategori'] else '', (r['teks'] or '')[:90].replace('\n', ' / '),
            ''.join(x for x in (' ' + r['url_hasil'] if r['url_hasil'] else '', ' · ' + a if a else ''))))
    return '\n'.join(keluar)


def _teks_hasil(hasil):
    if isinstance(hasil, str):
        return hasil
    if isinstance(hasil, dict):
        return hasil.get('teks') or hasil.get('ringkasan') or None
    return None


# ---------- perintah lab ----------

def tangani_lab(conn, teks, sinkron=False, **opsi):
    """Pesan lab dari WA. -> teks jawaban segera, atau None bila jawaban menyusul."""
    t = (teks or '').strip()
    from alat import kirana
    rute = kirana.rute(t)                               # lab perbaiki <masalah> · lab pasang · lab buang
    if rute:
        return kirana.tangani(conn, rute, lab=True, sinkron=sinkron, **opsi)
    sisa = re.sub(r'^lab\b[\s:,.-]*', '', t, flags=re.I).strip()
    kata = re.sub(r'[^a-z ]', ' ', sisa.lower()).split()
    p = kata[0] if kata else ''
    if p in ('bantuan', 'help', '') and len(kata) <= 1:
        return BANTUAN_LAB
    perintah = p if len(kata) <= 2 else ''              # "lab status" / "lab rak aktif"; kalimat panjang = obrolan
    try:
        if perintah in ('status', 'cek'):
            return _dengan_lab(teks_status_lab)
        if perintah == 'rak':
            return _dengan_lab(teks_rak)
        if perintah in ('jeda', 'stop', 'berhenti'):
            cl = buka_lab(buat=True)
            try:
                cl.execute('CREATE TABLE IF NOT EXISTS keadaan (kunci TEXT PRIMARY KEY, nilai TEXT NOT NULL)')
                kabar.keadaan(cl, KUNCI_JEDA_LAB, {'sejak': waktu.iso(waktu.sekarang())})
            finally:
                cl.close()
            return ('oke, otomasi lab DIJEDA (post & nimbrung lab berhenti di putaran berikutnya). '
                    'ketik "lab lanjut" untuk menyalakan lagi. mesin nicho tidak terpengaruh.')
        if perintah in ('lanjut', 'mulai', 'nyala'):
            cl = buka_lab()
            if not cl:
                return 'DB lab belum ada, jadi tidak ada jeda yang perlu dilepas.'
            dilepas = None
            try:
                if ada_tabel(cl, 'keadaan'):
                    kabar.keadaan(cl, KUNCI_JEDA_LAB, hapus=True)
                    # rem khusus Shopee (CAPTCHA dashboard affiliate, alat/lab/rak.py tahan_rak) ikut dilepas pemilik
                    if kabar.keadaan(cl, 'lab_rak_tahan'):
                        dilepas = 'rem Shopee (%s)' % ((kabar.keadaan(cl, 'lab_rak_tahan') or {}).get('alasan') or '-')[:80]
                        kabar.keadaan(cl, 'lab_rak_tahan', hapus=True)
                    from alat.penunggu import MATI, TUNGGU_PEMILIK, Penunggu
                    p = Penunggu(cl)
                    # TUNGGU_PEMILIK/MATI (mis. CAPTCHA Shopee affiliate yang sudah diselesaikan pemilik lewat noVNC,
                    # alat/lab/rak.py) hanya dilepas oleh pemilik: "lab lanjut" = pernyataan pemilik. TAHAN (pembatasan)
                    # tetap ditunggu mesin penunggu, tidak dilepas dari WA.
                    if p.status in (TUNGGU_PEMILIK, MATI) and ada_tabel(cl, 'kejadian'):
                        dilepas = '%s (%s)' % (p.status, p.k.get('alasan') or '-')
                        p.lanjut('pemilik lewat WA "lab lanjut"')
                    boleh, alasan = p.boleh_aksi()
                else:
                    boleh, alasan = True, ''
            finally:
                cl.close()
            return 'oke, jeda lab dilepas; otomasi lab jalan lagi sesuai jadwal.' + (
                '\npenunggu lab dilepas dari %s.' % dilepas if dilepas else '') + (
                '' if boleh else '\ncatatan: penunggu lab masih %s, jadi aksi lab tetap tertahan sampai mesin penunggu '
                                 'selesai menunggu.' % alasan)
        if perintah in ('evaluasi', 'eval', 'evaluasinya'):
            return lab_evaluasi(conn, sinkron=sinkron, **{k: v for k, v in opsi.items() if k in ('evaluasi',)})
    except sqlite3.Error as e:
        return 'DB lab belum siap untuk perintah itu (%s). coba "lab bantuan".' % str(e)[:120]
    return ngobrol(conn, sisa or t, lab=True, sinkron=sinkron,
                   **{k: v for k, v in opsi.items() if k in ('otak', 'sekarang', 'agen')})


def _dengan_lab(fungsi):
    cl = buka_lab()
    if not cl:
        return 'DB lab belum ada (%s). mesin lab belum pernah jalan di sini.' % os.path.basename(jalur_lab())
    try:
        return fungsi(cl)
    finally:
        cl.close()


def _pembuka_nicho(conn):
    """Callable pembuka koneksi baru ke DB nicho yang sama, atau None bila DB di memori (tes)."""
    jalur = _jalur_db(conn)
    return (lambda: db.buka(jalur)) if jalur else None


def _jalankan(kerja, conn, sinkron):
    """Jalankan kerja(c) di thread daemon dengan koneksi sendiri; sinkron (tes / DB memori) memakai conn."""
    buka = None if sinkron else _pembuka_nicho(conn)

    def bungkus():
        c = buka() if buka else conn
        try:
            kerja(c)
        finally:
            if buka:
                c.close()
    if buka:
        threading.Thread(target=bungkus, daemon=True).start()
    else:
        bungkus()


def lab_evaluasi(conn, sinkron=False, evaluasi=None, sekarang=None):
    sekarang = sekarang or waktu.sekarang()
    cl = buka_lab()
    if not cl:
        return 'DB lab belum ada, belum ada evaluasi.'
    try:
        teks, kapan = evaluasi_terbaru(cl)
    finally:
        cl.close()
    umur = (sekarang - kapan).total_seconds() / 3600 if kapan else None
    if teks and umur is not None and umur <= EVALUASI_BASI_JAM:
        return 'evaluasi lab %s (%.1f jam lalu):\n%s' % (kapan.strftime('%d/%m %H.%M'), umur, teks)
    lama = ('\n\nevaluasi terakhir%s:\n%s' % (' (%.0f jam lalu)' % umur if umur is not None else '', teks[:1500])
            if teks else '')
    if evaluasi is None:
        try:
            from alat.lab import otomat
            evaluasi = otomat.evaluasi
        except (ImportError, AttributeError):
            return 'modul evaluasi lab (alat.lab.otomat) belum terpasang, jadi belum bisa membuat evaluasi baru.' + lama
    if not _kunci_evaluasi.acquire(blocking=False):
        return 'evaluasi lab sedang berjalan, hasilnya menyusul.' + lama

    def kerja(c):
        try:
            cl2 = buka_lab(buat=True)
            try:
                hasil = _teks_hasil(evaluasi(cl2, kirim_wa=False)) or evaluasi_terbaru(cl2)[0]
            finally:
                cl2.close()
            kabar.kabarkan(c, 'evaluasi lab baru:\n' + (hasil or '(evaluasi selesai tanpa teks)'), kabar.AKUN_LAB)
        except Exception as e:
            kabar.kabarkan(c, 'evaluasi lab gagal: %s' % str(e)[:200], kabar.AKUN_LAB)
        finally:
            _kunci_evaluasi.release()
    _jalankan(kerja, conn, sinkron)
    awal = ('evaluasi terbaru sudah %.0f jam' % umur if umur is not None else
            'evaluasi lab belum ada' if not teks else 'waktu evaluasi terakhir tidak diketahui')
    return awal + '; sedang menjalankan evaluasi baru, hasilnya menyusul lewat WA.' + lama


# ---------- obrolan ber-otak ----------

def siapkan_obrolan(conn):
    conn.executescript(SKEMA_OBROLAN)


def riwayat(conn, n=GILIRAN_RIWAYAT):
    rows = conn.execute('SELECT waktu, peran, teks FROM obrolan_wa ORDER BY id DESC LIMIT ?', (n,)).fetchall()
    return list(reversed(rows))


def simpan_giliran(conn, peran, teks, sekarang=None):
    conn.execute('INSERT INTO obrolan_wa (waktu, peran, teks) VALUES (?, ?, ?)',
                 (waktu.iso(sekarang or waktu.sekarang()), peran, teks))
    conn.commit()


def _potong(teks, n):
    teks = (teks or '').strip()
    return teks if len(teks) <= n else teks[:n - 1] + '…'


def _aman(judul, fungsi, n):
    try:
        isi = fungsi()
    except Exception as e:                      # satu bagian rusak tidak boleh menggagalkan obrolan
        isi = '(gagal dibaca: %s)' % str(e)[:100]
    return '## %s\n%s' % (judul, _potong(isi or '(kosong)', n))


def konteks(conn, conn_lab, lab=False, sekarang=None):
    """Konteks ringkas (<= MAKS_KONTEKS karakter) untuk otak. Riwayat obrolan tidak termasuk."""
    sekarang = sekarang or waktu.sekarang()
    nicho = _aman('STATUS NICHO (nicho.thori)', lambda: kabar.teks_status(conn, sekarang), 900 if lab else 1300)
    if conn_lab is None:
        bag_lab = ['## LAB (sintenasmanee_)\n(DB lab belum ada)']
    else:
        def ev():
            t, k = evaluasi_terbaru(conn_lab)
            return ('dibuat %s\n%s' % (k.strftime('%d/%m %H.%M') if k else '?', t)) if t else '(belum ada evaluasi)'
        bag_lab = [_aman('STATUS LAB (sintenasmanee_)', lambda: teks_status_lab(conn_lab, sekarang), 1000),
                   _aman('EVALUASI LAB TERBARU', ev, 1300 if lab else 1000),
                   _aman('10 KIRIMAN LAB TERAKHIR', lambda: kiriman_terakhir(conn_lab), 1300 if lab else 1000),
                   _aman('RAK PRODUK LAB', lambda: teks_rak(conn_lab, 10), 500)]
    bagian = (bag_lab + [nicho]) if lab else ([nicho] + bag_lab)
    return _potong('\n\n'.join(bagian), MAKS_KONTEKS)


def susun_pesan(teks, isi_konteks, giliran, lab, sekarang):
    r = '\n'.join('%s %s: %s' % ((g['waktu'] or '')[11:16], g['peran'], _potong(g['teks'], 300)) for g in giliran)
    return ('Waktu sekarang: %s WIB.%s\n\n# DATA KONTEKS\n%s\n\n# RIWAYAT OBROLAN (lama -> baru)\n%s\n\n'
            '# PESAN PEMILIK SEKARANG\n%s' % (
                sekarang.strftime('%a %d %b %Y %H.%M'), ' Fokus: mesin LAB (sintenasmanee_).' if lab else '',
                isi_konteks, r or '(belum ada)', teks))


def rapikan_jawaban(teks):
    t = re.sub(r'\*\*|__|`', '', teks or '')
    t = re.sub(r'^\s*#+\s*', '', t, flags=re.M)
    return _potong(t, MAKS_JAWABAN)


def _hitung_hari_ini(conn, sekarang):
    k = kabar.keadaan(conn, KUNCI_HITUNG) or {}
    hari = sekarang.astimezone(waktu.WIB).date().isoformat()
    return hari, (k.get('n', 0) if k.get('tanggal') == hari else 0)


def otak_bawaan(conn):
    from alat.otak import ClaudeCLI2, Otak, pencatat_biaya
    return Otak([ClaudeCLI2(batas=BATAS_OTAK_DETIK)], catat=pencatat_biaya(conn))


def ngobrol(conn, teks, lab=False, sinkron=False, otak=None, sekarang=None, agen=None):
    """Obrolan bebas ber-otak. -> teks segera (sibuk / batas / kosong) atau None (jawaban menyusul via kabarkan).

    Bawaan: agen SELIDIK (`alat.kirana.selidik`, claude2 ber-alat baca-saja) menjawab; bila gagal, cara lama (otak
    tanpa tools dari data konteks). `agen` = agen tiruan untuk tes. Hanya `otak` yang diberi (tanpa `agen`) = langsung
    cara lama, tanpa penyelidikan."""
    teks = (teks or '').strip()
    if not teks:
        return BANTUAN_LAB if lab else kabar.BANTUAN
    from alat import kirana
    selidiki = agen is not None or otak is None
    sekarang = sekarang or waktu.sekarang()
    siapkan_obrolan(conn)
    hari, n = _hitung_hari_ini(conn, sekarang)
    if n >= MAKS_OBROLAN_HARI:
        return ('batas obrolan otak hari ini sudah habis (%d/%d). perintah cepat tetap jalan: status · lab status · '
                'lab evaluasi · lab rak · bantuan.' % (n, MAKS_OBROLAN_HARI))
    if not _kunci_obrolan.acquire(blocking=False):
        return 'masih menjawab pesan sebelumnya, tunggu sebentar ya (jawabannya menyusul).'
    akun = kabar.AKUN_LAB if lab else kabar.AKUN_UTAMA
    try:
        kabar.keadaan(conn, KUNCI_HITUNG, {'tanggal': hari, 'n': n + 1})
        if selidiki:
            kabar.kabarkan(conn, kirana.PESAN_SELIDIK, akun)
    except Exception:
        _kunci_obrolan.release()
        raise

    def kerja(c):
        try:
            siapkan_obrolan(c)
            giliran = riwayat(c)
            simpan_giliran(c, 'pemilik', ('lab ' if lab else '') + teks, sekarang)
            cl = buka_lab()
            try:
                isi = konteks(c, cl, lab, sekarang)
            finally:
                if cl:
                    cl.close()
            pesan = susun_pesan(teks, isi, giliran, lab, sekarang)
            jawab, catatan = '', ''
            if selidiki:                                # agen baca-saja: kode, DB, log
                try:
                    h = kirana.selidik(c, pesan, lab=lab, agen=agen)
                    jawab = rapikan_jawaban(h.get('teks') if isinstance(h, dict) else h)
                    if not jawab:
                        raise ValueError('jawaban kosong')
                except Exception as e:                  # gagal/timeout -> cara lama, dan pemilik diberi tahu
                    jawab = ''
                    catatan = '(agen selidik gagal: %s. ini jawaban dari ringkasan data saja.)\n' % _alasan_singkat(e)
                    print('kirana selidik gagal: %s' % _alasan_singkat(e), file=sys.stderr, flush=True)
            if not jawab:
                o = otak or otak_bawaan(c)
                try:
                    h = o.tanya(SISTEM, pesan, keperluan='obrolan_wa')
                    jawab = rapikan_jawaban(catatan + ((h.get('teks') if isinstance(h, dict) else h) or ''))
                    if len(jawab) <= len(catatan.strip()):
                        raise ValueError('jawaban kosong')
                except Exception as e:
                    kabar.kabarkan(c, 'otak lagi tidak bisa dipakai (%s), coba lagi nanti / pakai perintah: status · '
                                      'lab status · lab evaluasi · lab rak · bantuan.' % _alasan_singkat(e), akun)
                    return
            simpan_giliran(c, 'otak', jawab)
            kabar.kabarkan(c, jawab, akun)
        except Exception as e:                    # galat tak terduga: tetap beri tahu pemilik, jangan diam
            try:
                kabar.kabarkan(c, 'obrolan gagal diproses (%s).' % _alasan_singkat(e), akun)
            except Exception:
                pass
        finally:
            _kunci_obrolan.release()
    _jalankan(kerja, conn, sinkron)
    return None


def _alasan_singkat(e):
    t = re.sub(r'\s+', ' ', str(e) or e.__class__.__name__).strip()
    t = re.sub(r'^semua jalur gagal:\s*', '', t)
    return _potong(t, 120)
