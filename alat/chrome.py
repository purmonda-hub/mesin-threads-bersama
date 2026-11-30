"""Jembatan Python -> Chrome berlogin mesin nicho (lewat skrip Node di alat/browser/).

Setiap hasil dilaporkan ke mesin penunggu: halaman login/checkpoint/CAPTCHA -> TUNGGU_PEMILIK,
429/"coba lagi nanti" -> TAHAN. Aksi apa pun ke Threads WAJIB lewat `boleh_aksi()` lebih dulu.
Aturan nobar: bila belum login, berhenti dengan `BELUM LOGIN` (kode keluar 2), bukan diakali.

  python -m alat.chrome cek
"""
import argparse
import json
import os
import subprocess
import sys

from alat import AKAR, db
from alat.penunggu import Penunggu, galat_lokal, golongkan_bukti

SKRIP_CEK = os.path.join(AKAR, 'alat', 'browser', 'cek_login.js')
LOGIN, BELUM, DIBATASI, PERLU_PEMILIK, GALAT = 'LOGIN', 'BELUM LOGIN', 'DIBATASI', 'PERLU PEMILIK', 'GALAT'


def jalankan_node(skrip, batas=120, jalankan=subprocess.run, env=None):
    r = jalankan(['node', skrip], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=batas,
                 **({'env': dict(os.environ, **env)} if env else {}))
    baris = (r.stdout or '').strip().splitlines()
    if not baris:
        return {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}
    return json.loads(baris[-1])


def nilai(hasil):
    """Hasil mentah cek_login.js -> (status, sinyal penunggu). Potongan pemicu disimpan di hasil['pemicu']."""
    if hasil.get('galat'):
        return GALAT, 'muat_gagal'
    sinyal, hasil['pemicu'] = golongkan_bukti(hasil.get('teks', ''), hasil.get('url', ''), hasil.get('kode_http'))
    if sinyal == 'pemilik':
        return PERLU_PEMILIK, 'pemilik'
    if sinyal == 'batas':
        return DIBATASI, 'batas'
    if hasil.get('tanda_profil_sendiri'):
        return LOGIN, sinyal    # 'ok', atau 'muat_gagal' bila ada bagian halaman yang gagal dimuat
    return BELUM, 'pemilik'     # tidak ada profil sendiri = belum login: hanya pemilik yang bisa login


def cek_ringan(cdp=None, akun=None, jalankan=jalankan_node):
    """SATU cek ringan untuk `Penunggu.gerbang`: buka beranda Threads, baca saja. -> (sinyal, detail).
    sinyal 'lokal' = Chrome mesin sendiri tidak tersambung (bukan jawaban dari Threads)."""
    env = {k: v for k, v in (('NICHO_CDP', cdp), ('NICHO_AKUN', akun)) if v}
    try:
        hasil = jalankan(SKRIP_CEK, env=env) if env else jalankan(SKRIP_CEK)
    except (subprocess.TimeoutExpired, OSError, ValueError) as e:
        return 'lokal', 'cek_login tidak selesai: %s' % str(e)[:160]
    if galat_lokal(hasil.get('galat')):
        return 'lokal', hasil['galat'][:200]
    status, sinyal = nilai(hasil)
    return sinyal, '%s · %s' % (status, hasil.get('url') or hasil.get('galat', ''))


def cek(conn=None, jalankan=jalankan_node, kabar=None):
    conn = conn or db.buka()
    hasil = jalankan(SKRIP_CEK)
    status, sinyal = nilai(hasil)
    detail = '%s · %s' % (status, hasil.get('url') or hasil.get('galat', ''))
    if hasil.get('pemicu'):
        detail += ' · pemicu: "%s"' % hasil['pemicu'][:200]
    Penunggu(conn, kabar=kabar).lapor(sinyal, detail)
    return status, hasil


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.chrome', description='cek Chrome berlogin mesin nicho')
    ap.add_argument('perintah', choices=('cek',))
    ap.parse_args(argv)
    status, hasil = cek()
    print('%s · %s · http %s · screenshot %s' % (status, hasil.get('url') or hasil.get('galat'), hasil.get('kode_http'),
                                                 hasil.get('screenshot')))
    sys.exit(0 if status == LOGIN else 2)


if __name__ == '__main__':
    main()
