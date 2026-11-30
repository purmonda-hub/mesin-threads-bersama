"""Cek setoran kontribusi/<akun>/ sebelum commit (lihat kontribusi/FORMAT.md). Tanpa pustaka tambahan, jalan di Windows.

    python kontribusi/cek_format.py kontribusi/<akun>

Keluar 0 = lolos, 1 = ada yang harus diperbaiki (daftar dicetak, nilai rahasia tidak pernah dicetak).
"""
import json
import os
import re
import statistics
import sys
from datetime import datetime

BOLEH_EKSTENSI = {'.json', '.jsonl', '.md', '.csv', '.txt'}
MAKS_BYTE = 20 * 1024 * 1024
JENIS = {'post', 'nimbrung', 'balasan'}
PENULIS = {'mesin', 'manusia', 'campur'}
ANGKA = ('views', 'suka', 'balasan', 'repost', 'share', 'kunjungan_profil', 'pengikut_baru')
NAMA_AKUN = re.compile(r'^[a-z0-9._]{2,40}$')
RAHASIA = re.compile(r'(sk-ant-[A-Za-z0-9_-]{20}|AIza[0-9A-Za-z_-]{30}|ghp_[A-Za-z0-9]{30}|github_pat_[A-Za-z0-9_]{30}'
                     r'|-----BEGIN [A-Z ]*PRIVATE KEY-----|refresh_token|access_token|\bEAA[A-Za-z0-9]{40,}|\bTHAA[A-Za-z0-9]{40,}'
                     r'|xox[bp]-[0-9A-Za-z-]{20}|sessionid|csrftoken)', re.I)
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
HP = re.compile(r'(\+62|\b0)8[0-9][0-9 -]{7,13}[0-9]\b')


def waktu_sah(s):
    try:
        return datetime.fromisoformat(str(s).replace('Z', '+00:00')).tzinfo is not None
    except ValueError:
        return False


def cek_post(no, d, salah):
    awal = 'posts.jsonl baris %d' % no
    for k in ('id', 'jenis', 'terbit', 'teks', 'penulis', 'angka'):
        if k not in d:
            salah.append('%s: kolom wajib "%s" tidak ada' % (awal, k))
    if d.get('jenis') not in JENIS:
        salah.append('%s: jenis harus salah satu %s' % (awal, sorted(JENIS)))
    if d.get('penulis') not in PENULIS:
        salah.append('%s: penulis harus salah satu %s' % (awal, sorted(PENULIS)))
    if 'terbit' in d and not waktu_sah(d['terbit']):
        salah.append('%s: terbit harus ISO 8601 dengan zona waktu, mis. 2026-12-01T13:02:00+07:00' % awal)
    if not isinstance(d.get('teks', ''), str) or not str(d.get('teks', '')).strip():
        salah.append('%s: teks kosong' % awal)
    teks = str(d.get('teks', ''))
    if EMAIL.search(teks) or HP.search(teks):
        salah.append('%s: teks memuat email/nomor HP, samarkan dulu' % awal)
    if d.get('jenis') in ('nimbrung', 'balasan') and not isinstance(d.get('induk'), dict):
        salah.append('%s: nimbrung/balasan wajib punya "induk" (url & akun post yang dibalas)' % awal)
    angka = d.get('angka', [])
    if not isinstance(angka, list):
        salah.append('%s: angka harus daftar' % awal)
        return
    for i, a in enumerate(angka):
        if not isinstance(a, dict) or not isinstance(a.get('umur_menit'), int) or a['umur_menit'] < 0:
            salah.append('%s: angka[%d] butuh umur_menit (bilangan bulat >= 0)' % (awal, i))
            continue
        for k in ANGKA:
            v = a.get(k)
            if v is not None and (not isinstance(v, int) or v < 0):
                salah.append('%s: angka[%d].%s harus bilangan bulat >= 0 atau null' % (awal, i, k))


def cek(folder):
    salah, info = [], []
    folder = folder.rstrip('/\\')
    akun = os.path.basename(folder)
    if akun != 'contoh' and not NAMA_AKUN.match(akun):
        salah.append('nama folder "%s" harus username Threads huruf kecil tanpa @' % akun)
    for dasar, _, nama_list in os.walk(folder):
        for nama in nama_list:
            p = os.path.join(dasar, nama)
            rel = os.path.relpath(p, folder)
            if os.path.splitext(nama)[1].lower() not in BOLEH_EKSTENSI:
                salah.append('%s: jenis berkas tidak boleh (teks & angka saja, tanpa foto/video)' % rel)
                continue
            if os.path.getsize(p) > MAKS_BYTE:
                salah.append('%s: lebih dari 20 MB' % rel)
            with open(p, encoding='utf-8', errors='replace') as f:
                if RAHASIA.search(f.read()):
                    salah.append('%s: memuat pola token/kunci/cookie, HAPUS sebelum commit' % rel)
    p_profil = os.path.join(folder, 'profil.json')
    if not os.path.exists(p_profil):
        salah.append('profil.json tidak ada')
    else:
        try:
            with open(p_profil, encoding='utf-8') as f:
                profil = json.load(f)
            for k in ('akun', 'niche', 'mulai', 'otak', 'mode'):
                if k not in profil:
                    salah.append('profil.json: kolom "%s" tidak ada' % k)
            if akun != 'contoh' and profil.get('akun') != akun:
                salah.append('profil.json: akun "%s" beda dengan nama folder "%s"' % (profil.get('akun'), akun))
        except ValueError as e:
            salah.append('profil.json bukan JSON sah: %s' % e)
    p_post = os.path.join(folder, 'posts.jsonl')
    if not os.path.exists(p_post):
        salah.append('posts.jsonl tidak ada')
    else:
        ids, views24, jenis = set(), [], {}
        with open(p_post, encoding='utf-8') as f:
            for no, baris in enumerate(f, 1):
                if not baris.strip():
                    continue
                try:
                    d = json.loads(baris)
                except ValueError as e:
                    salah.append('posts.jsonl baris %d bukan JSON sah: %s' % (no, e))
                    continue
                cek_post(no, d, salah)
                if d.get('id') in ids:
                    salah.append('posts.jsonl baris %d: id %s dobel' % (no, d.get('id')))
                ids.add(d.get('id'))
                jenis[d.get('jenis')] = jenis.get(d.get('jenis'), 0) + 1
                v = [a.get('views') for a in d.get('angka') or [] if isinstance(a, dict)
                     and isinstance(a.get('umur_menit'), int) and 1200 <= a['umur_menit'] <= 1680 and isinstance(a.get('views'), int)]
                if v:
                    views24.append(v[-1])
        info.append('%d kiriman (%s)' % (len(ids), ', '.join('%s %d' % kv for kv in sorted(jenis.items(), key=str))))
        if views24:
            info.append('views umur ±24 jam: median %d dari %d kiriman' % (statistics.median(views24), len(views24)))
    return salah, info


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print(__doc__)
        return 2
    salah, info = cek(sys.argv[1])
    for i in info:
        print('  ' + i)
    if salah:
        print('BELUM LOLOS (%d):' % len(salah))
        for s in salah[:50]:
            print('  - ' + s)
        return 1
    print('LOLOS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
