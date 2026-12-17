"""Batas biaya Vertex (pemilik 17 Des: "batasi biayanya 200rb per minggu bisa ga untuk API nya?").

Vertex (Gemini) ditagih per token; claude2 langganan (tidak ditagih per token, tidak dihitung di sini). Biaya dihitung dari token
tercatat di tabel `biaya` nicho + Lily (satu project GCP), jendela 7 hari bergulir, harga per 1 juta token (env, bawaan $4 masuk /
$20 keluar = tarif standar Gemini 4 Argon menurut pelacak harga pihak ketiga Des 2026; tagihan resmi tetap di Google Cloud Billing).

Tingkat:
- >= HEMAT (60%) batas: Vertex hanya untuk juri, melihat foto, dan membaca konteks utas; menulis pindah ke claude2.
- >= 100% batas: Vertex berhenti sampai jendela 7 hari turun di bawah batas; semua lewat claude2.
Audit 17 Des: Vertex 10-16 Des ±$25 ≈ Rp 410rb (perkiraan dari token), sebelum batas ini.
"""
import os
import sqlite3
import time

BATAS_RP = float(os.environ.get('NICHO_ANGGARAN_VERTEX_RP', '200000'))
KURS = float(os.environ.get('NICHO_KURS_USD', '16500'))
HEMAT = 0.6
HARGA = {'gemini-4-argon': (4.0, 20.0)}           # USD per 1 juta token (masuk, keluar)
HARGA_LAIN = tuple(float(x) for x in os.environ.get('NICHO_VERTEX_HARGA', '4,20').split(','))
PENTING = ('juri', 'lihat_media', 'konteks_ts')
SIMPAN_DETIK = 300
_simpan = {}


def harga(model):
    return HARGA.get(model or '', HARGA_LAIN)


def usd(model, masuk, keluar):
    m, k = harga(model)
    return ((masuk or 0) * m + (keluar or 0) * k) / 1e6


# Batas berlaku mulai dipasang (17 Des); jendela = 7 hari terakhir tetapi tidak sebelum MULAI, supaya biaya 10-16 Des (±Rp 410rb,
# sebelum ada batas) tidak langsung mematikan Vertex seminggu.
MULAI = os.environ.get('NICHO_ANGGARAN_MULAI', '2026-12-17T17:00')


def jalur_db():
    """DB yang dihitung: nicho + Lily (satu project GCP), dari layanan mana pun. Mode uji hanya memakai DB dari env."""
    uji = os.environ.get('NICHO_UJI')
    h = [os.environ.get('NICHO_DB'), os.environ.get('LILY_DB'),
         None if uji else os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db'),
         None if uji else '/home/kerja/.config/threads-goresanlily/lily.db']
    keluar = []
    for p in h:
        if p and p != ':memory:' and os.path.exists(p) and os.path.realpath(p) not in [os.path.realpath(x) for x in keluar]:
            keluar.append(p)
    return keluar


def biaya_minggu(jalur=None, sekarang=None):
    """-> USD Vertex 7 hari terakhir (dari token)."""
    total = 0.0
    for p in (jalur if jalur is not None else jalur_db()):
        try:
            c = sqlite3.connect('file:%s?mode=ro' % p, uri=True, timeout=10)
            batas = max(time.strftime('%Y-%m-%dT%H:%M', time.localtime((sekarang or time.time()) - 7 * 86400)), MULAI)
            for model, masuk, keluar in c.execute("SELECT model, token_masuk, token_keluar FROM biaya WHERE jalur IN ('vertex', 'carbon') "
                                                  "AND waktu >= ?", (batas,)):
                total += usd(model, masuk, keluar)
            c.close()
        except sqlite3.Error:
            continue
    return total


def tingkat(usd_minggu, batas_rp=BATAS_RP, kurs=KURS):
    rp = usd_minggu * kurs
    return 'habis' if rp >= batas_rp else 'hemat' if rp >= HEMAT * batas_rp else 'normal'


def boleh_vertex(keperluan='', sekarang=None):
    """-> (boleh, alasan). Disimpan 5 menit supaya tidak membaca DB tiap panggilan."""
    t = time.time()
    if 'u' not in _simpan or t - _simpan['t'] > SIMPAN_DETIK:
        _simpan.update(u=biaya_minggu(sekarang=sekarang), t=t)
    u = _simpan['u']
    tk = tingkat(u)
    rp = 'Rp %dk dari %dk/minggu' % (u * KURS / 1000, BATAS_RP / 1000)
    if tk == 'habis':
        return False, 'anggaran Vertex habis (%s)' % rp
    if tk == 'hemat' and (keperluan or '') not in PENTING:
        return False, 'anggaran Vertex hemat (%s): hanya juri/foto/konteks' % rp
    return True, rp


def ringkas():
    u = biaya_minggu()
    return u, u * KURS, tingkat(u)
