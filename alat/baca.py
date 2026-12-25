"""Uji baca & pembacaan rutin Threads lewat Chrome berlogin (alat/browser/baca.js). HANYA MEMBACA.

Setiap jalan: cek mesin penunggu dulu -> baca -> nilai tiap halaman (login hilang / checkpoint / pembatasan -> mesin
berhenti) -> simpan ke basis data:
- post & balasan milik sendiri -> tabel `post` (dicocokkan dengan data lama, URL & waktu terbit persis) + `angka`
  (sumber 'chrome'; views dari halaman post sendiri);
- beranda -> tabel `radar` (urutan 'beranda') + kandidat nimbrung (post <=60 mnt, <100 balasan; aturan U-AF-238).

  python -m alat.baca profil      post + balasan sendiri + views
  python -m alat.baca beranda     beranda + kandidat nimbrung
  python -m alat.baca semua
"""
import argparse
import json
import os
import re
import subprocess
import sys

from alat import AKAR, db, waktu
from alat.catat import simpan_angka, simpan_post
from alat.penunggu import Penunggu, galat_lokal, golongkan_bukti

SKRIP = os.path.join(AKAR, 'alat', 'browser', 'baca.js')
AKUN = os.environ.get('NICHO_AKUN', 'nicho.thori')
BASIS = 'https://www.threads.com'
POLA_KELUAR_LOGIN = re.compile(r'say more with threads|continue with instagram|log in or sign up', re.I)
NIMBRUNG_UMUR_MAKS, NIMBRUNG_BALASAN_MAKS = 60, 100
VIEWS_UMUR_MAKS_JAM = 72
MAKS_HALAMAN_POST = 8
POLA_SPAM = re.compile(r'https?://|www\.|\b[\w-]+\.(com|id|co|me|ly|link|shop)\b|shopee|s\.id/|wa\.me|'
                       r'cek (bio|profil)|klik link|order (di|via)|dm (aku|kami|saja)', re.I)


def spam(teks):
    """Balasan spam/jualan (link, ajakan cek bio/order) tidak dihitung sebagai balasan asli."""
    return bool(POLA_SPAM.search(teks or ''))


class Berhenti(Exception):
    """Mesin penunggu menolak, atau halaman menunjukkan login hilang / pembatasan."""


CHROME_LOKAL = 'Chrome mesin tidak tersambung (galat lokal, bukan pembatasan Threads): '


def cek_ringan():
    from alat import chrome                      # impor di sini: chrome tidak dibutuhkan saat modul hanya diuji
    return chrome.cek_ringan()


def angka(teks):
    """'' -> 0, '4' -> 4, '3.1K' -> 3100, '1,234' -> 1234, '1.2M' -> 1200000, None -> None."""
    if teks is None:
        return None
    t = str(teks).strip().upper().replace(',', '')
    if not t:
        return 0
    kali = 1000 if t.endswith('K') else 1_000_000 if t.endswith('M') else 1
    try:
        return int(round(float(t.rstrip('KM')) * kali))
    except ValueError:
        return None


def normal(teks):
    return re.sub(r'\s+', ' ', re.sub(r'[“”"…]', '', (teks or '').lower())).strip()


def jalankan_node(mode, *arg, batas=300):
    r = subprocess.run(['node', SKRIP, mode, *arg], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=batas)
    baris = (r.stdout or '').strip().splitlines()
    if not baris:
        return {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}
    try:
        return json.loads(baris[-1])
    except ValueError:                                 # 25 Des: node mati di tengah menulis -> seluruh jalan radar/nimbrung ikut mati
        return {'galat': 'keluaran pembaca rusak: %s' % (r.stderr or baris[-1]).strip()[:200]}


def ada_konten(hasil):
    """Halaman yang dibaca memuat post orang (feed, pencarian, utas, PROFIL dengan post).
    16 Nov 19.56: profil @qirannnn2_ dibaca untuk menghitung pengikut, isi post-nya "tapi kok agak mencurigakan ya?"
    dianggap tanda "aktivitas mencurigakan" karena hasil mode profil tidak dihitung berisi post -> lab tertahan 17 jam."""
    if hasil.get('post') or hasil.get('balasan'):
        return True
    return any(isinstance(p, dict) and (p.get('post') or p.get('pengikut_teks')) for p in hasil.get('profil') or [])


def periksa(hasil, penunggu):
    """Nilai tiap halaman. Raise Berhenti bila mesin harus berhenti."""
    if hasil.get('galat'):
        if galat_lokal(hasil['galat']):               # Chrome mesin sendiri tak tersambung: bukan sinyal dari Threads
            penunggu._catat('galat_lokal', penunggu.status, hasil['galat'][:300])
            raise Berhenti(CHROME_LOKAL + hasil['galat'][:160])
        penunggu.lapor('muat_gagal', hasil['galat'][:200])
        raise Berhenti('galat baca: ' + hasil['galat'][:200])
    for h in hasil.get('halaman', []):
        teks = h.get('teks_halaman', '')
        if POLA_KELUAR_LOGIN.search(teks):
            penunggu.lapor('pemilik', 'BELUM LOGIN saat baca %s' % h.get('url'))
            raise Berhenti('login hilang (%s)' % h.get('url'))
        sinyal, pemicu = golongkan_bukti(teks, h.get('url', ''), h.get('kode_http'), ada_konten=ada_konten(hasil))
        if sinyal in ('pemilik', 'batas'):
            penunggu.lapor(sinyal, '%s · pemicu: "%s"' % (h.get('url'), pemicu[:160]))
            raise Berhenti('%s di %s' % (sinyal, h.get('url')))
    penunggu.lapor('ok')


def baca(conn, mode, *arg, jalankan=jalankan_node, kabar=None, cek=cek_ringan):
    p = Penunggu(conn, kabar=kabar)
    boleh, alasan = p.gerbang(cek)
    if not boleh:
        raise Berhenti('mesin penunggu: ' + alasan)
    hasil = jalankan(mode, *arg)
    periksa(hasil, p)
    return hasil


# ---------- post milik sendiri ----------

def klasifikasi_balasan(daftar, akun, akar_sendiri):
    """Daftar dari tab balasan (urut DOM) -> balasan milik akun + jenis & target.

    Pola tampilan: nimbrung = [post orang, balasan kita]; balas komentar = [post kita, komentar orang, balasan kita].
    """
    keluar = []
    for i, x in enumerate(daftar):
        if x.get('akun') != akun:
            continue
        induk = daftar[i - 1] if i >= 1 and daftar[i - 1].get('akun') != akun else None
        kakek = daftar[i - 2] if i >= 2 else None
        jenis = 'balasan' if (induk and kakek and kakek.get('url') in akar_sendiri) else 'nimbrung'
        keluar.append(dict(x, jenis=jenis, target='@' + induk['akun'] if induk else None,
                           target_teks=induk.get('teks') if induk else None))
    return keluar


def cocokkan(conn, jenis, teks):
    """Cari post lama (tanpa URL) yang teksnya sama -> id, supaya data awal dari screenshot tersambung."""
    kunci = normal(teks)[:45]
    for r in conn.execute("SELECT id, teks FROM post WHERE jenis = ? AND (url IS NULL OR url = '')", (jenis,)):
        lama = normal(r['teks'])
        if lama[:45] == kunci or (len(lama) >= 30 and kunci.startswith(lama[:30])):
            return r['id']
    return None


def simpan_milik_sendiri(conn, item, jenis, dicatat):
    url = BASIS + item['url']
    ada = conn.execute('SELECT id, jenis FROM post WHERE url = ?', (url,)).fetchone()
    pid = ada['id'] if ada else cocokkan(conn, jenis, item['teks'])
    if not ada and not pid and jenis == 'nimbrung':
        # 18 Nov: jawaban mesin ke balasan orang di bawah KOMENTAR kita tampil di tab Replies seperti nimbrung biasa
        pid = cocokkan(conn, 'balasan', item['teks'])
        jenis = 'balasan' if pid else jenis
    if ada and ada['jenis'] == 'balasan':
        jenis = 'balasan'
    pid = pid or item['url'].rstrip('/').split('/')[-1]
    data = {'id': pid, 'jenis': jenis, 'teks': item['teks'], 'teks_utuh': 1, 'terbit': waktu.iso(waktu.urai(item['terbit'])),
            'terbit_perkiraan': 0, 'url': url}
    if item.get('tag'):
        data['tag'] = item['tag']
    if item.get('target'):
        data['target'], data['target_teks'] = item['target'], (item.get('target_teks') or '')[:500]
    if not conn.execute('SELECT 1 FROM post WHERE id = ?', (pid,)).fetchone():
        data['penulis'] = 'tidak diketahui'
    simpan_post(conn, data)
    a = item.get('angka', {})
    # post KUTIPAN milik sendiri: angka yang terbaca di wadahnya adalah milik post yang dikutip (11 Nov: kutipan pertama
    # tercatat 49.900 suka padahal 1 view). Jangan disimpan; angka kutipan hanya dari halaman post-nya (views/Insights).
    r = conn.execute('SELECT catatan FROM post WHERE id = ?', (pid,)).fetchone()
    if r and 'kutip ' in (r['catatan'] or ''):
        a = {}
    simpan_angka(conn, pid, {'dicatat': dicatat, 'suka': angka(a.get('Like')) if a else None,
                             'balasan': angka(a.get('Reply')) if a else None,
                             'repost': angka(a.get('Repost')) if a else None, 'share': angka(a.get('Share')) if a else None,
                             'sumber': 'chrome'})
    return pid


def perbarui_profil(conn, jalankan=jalankan_node, sekarang=None, hanya=None):
    """Baca profil + tab balasan; buka halaman post (untuk views) yang <= 72 jam, maks 8. `hanya` = daftar id post
    yang halamannya dibuka (None = semua yang segar; [] = tidak membuka halaman post sama sekali). 8 Nov: dibatasi
    supaya pantau tidak memuat ±10 halaman tiap 10 menit."""
    sekarang = sekarang or waktu.sekarang()
    dicatat = waktu.iso(sekarang)
    h = baca(conn, 'profil', AKUN, jalankan=jalankan)
    m = re.search(r'([\d.,]+[KM]?)\s+followers', (h.get('halaman') or [{}])[0].get('teks_halaman', ''))
    if m:
        conn.execute('INSERT OR IGNORE INTO akun_angka (dicatat, pengikut, sumber) VALUES (?, ?, ?)',
                     (dicatat, angka(m.group(1)), 'chrome'))
    akar = {x['url'] for x in h.get('post', [])}
    ids = [simpan_milik_sendiri(conn, x, 'post', dicatat) for x in h.get('post', []) if x.get('akun') == AKUN]
    for x in klasifikasi_balasan(h.get('balasan', []), AKUN, akar):
        ids.append(simpan_milik_sendiri(conn, x, x['jenis'], dicatat))
    conn.commit()
    # views hanya tampil di halaman post milik sendiri -> buka yang masih dievaluasi (<= 72 jam), maks 8 halaman
    segar = [r for r in conn.execute('SELECT id, url, terbit FROM post WHERE url IS NOT NULL')
             if r['terbit'] and (sekarang - waktu.urai(r['terbit'])).total_seconds() <= VIEWS_UMUR_MAKS_JAM * 3600]
    if hanya is not None:
        segar = [r for r in segar if r['id'] in set(hanya)]
    segar = sorted(segar, key=lambda r: r['terbit'], reverse=True)[:MAKS_HALAMAN_POST]
    if segar:
        hp = baca(conn, 'post', *[r['url'] for r in segar], jalankan=jalankan)
        per_url = {x['url']: x for x in hp.get('post', [])}
        for r in segar:
            x = per_url.get(r['url'])
            if not x:
                continue
            data = {'dicatat': dicatat, 'sumber': 'chrome:halaman', 'catatan': 'dari halaman post'}
            jenis = conn.execute('SELECT jenis FROM post WHERE id = ?', (r['id'],)).fetchone()['jenis']
            if x.get('views') is not None:
                data['views'] = angka(x['views'])
            elif jenis == 'post' and x.get('utama_cocok') and (x.get('utama') or {}).get('akun') == AKUN:
                # Uji 10 Nov (4 post sendiri): halaman post utama yang SUDAH ditonton menampilkan "N views"; yang belum
                # sama sekali tidak menampilkan baris itu. Dulu disimpan kosong, jadi evaluasi buta (6 dari 7 post).
                data.update(views=0, catatan='dari halaman post; baris views tidak tampil = 0 views')
            for k, v in (x.get('insight') or {}).items():        # pemirsa, kunjungan_profil, pengikut_baru
                if angka(v) is not None:
                    data[k] = angka(v)
            if jenis == 'post':
                bal = x.get('balasan', [])
                # balasan ASLI saja: bukan akun sendiri, bukan spam/link jualan (aturan arsip v2, U-AF-267)
                data['balasan_orang'] = sum(1 for b in bal if b.get('akun') != AKUN and not spam(b.get('teks')))
                # balasan kita yang muncul di halaman post sendiri = balas komentar, bukan nimbrung
                for i, b in enumerate(bal):
                    if b.get('akun') != AKUN:
                        continue
                    induk = next((bal[j] for j in range(i - 1, -1, -1) if bal[j].get('akun') != AKUN), None)
                    conn.execute("UPDATE post SET jenis = 'balasan', target = ? WHERE url = ? AND jenis = 'nimbrung'",
                                 ('@' + induk['akun'] if induk else None, BASIS + b['url']))
            simpan_angka(conn, r['id'], data)
        conn.commit()
    return ids


# ---------- beranda ----------

def simpan_beranda(conn, daftar, diambil):
    n = 0
    for x in daftar:
        a = x.get('angka', {})
        cur = conn.execute(
            'INSERT OR IGNORE INTO radar (url, akun, teks, terbit, diambil, urutan, suka, balasan, repost, share, sumber) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (BASIS + x['url'], x.get('akun'), x.get('teks'), waktu.iso(waktu.urai(x['terbit'])), diambil,
             x.get('urutan') or 'beranda', angka(a.get('Like')), angka(a.get('Reply')), angka(a.get('Repost')),
             angka(a.get('Share')), 'chrome'))
        if cur.rowcount and (x.get('kata_kunci') or x.get('centang') is not None or x.get('tag')):
            conn.execute('UPDATE radar SET kata_kunci = ?, centang = ?, tag = ? WHERE id = ?',
                         (x.get('kata_kunci'), int(bool(x.get('centang'))), x.get('tag'), cur.lastrowid))
        n += cur.rowcount
    conn.commit()
    return n


def kandidat_nimbrung(daftar, sekarang=None, akun=AKUN):
    """Post <= 60 menit, balasan < 100, bukan milik sendiri; urut laju suka per menit tertinggi."""
    sekarang = sekarang or waktu.sekarang()
    hasil = []
    for x in daftar:
        if x.get('akun') == akun or not x.get('terbit'):
            continue
        umur = (sekarang - waktu.urai(x['terbit'])).total_seconds() / 60
        a = x.get('angka', {})
        balasan, suka = angka(a.get('Reply')) or 0, angka(a.get('Like')) or 0
        if 0 <= umur <= NIMBRUNG_UMUR_MAKS and balasan < NIMBRUNG_BALASAN_MAKS:
            hasil.append(dict(x, umur_menit=round(umur), suka=suka, balasan=balasan, laju=round(suka / max(umur, 1), 2)))
    return sorted(hasil, key=lambda x: -x['laju'])


def perbarui_beranda(conn, jalankan=jalankan_node, sekarang=None, gulir=3):
    sekarang = sekarang or waktu.sekarang()
    h = baca(conn, 'beranda', str(gulir), jalankan=jalankan)
    daftar = h.get('post', [])
    baru = simpan_beranda(conn, daftar, waktu.iso(sekarang))
    return daftar, baru, kandidat_nimbrung(daftar, sekarang)


def perbarui_cari(conn, kata_kunci, tab='recent', jalankan=jalankan_node, sekarang=None, tidur=None):
    """Berburu tren: pencarian kata kunci di Chrome berlogin (tab Terbaru segar; pencarian tanpa login seperti aktor
    Apify hanya memberi post 3–100 hari, diuji 8 Nov). Hasil masuk radar dengan kata_kunci & urutan. -> jumlah baru"""
    import random
    import time
    sekarang = sekarang or waktu.sekarang()
    tidur = tidur or time.sleep
    baru = 0
    for i, kw in enumerate(kata_kunci):
        if i:
            tidur(random.uniform(8, 20))
        h = baca(conn, 'cari', kw, tab, '2', jalankan=jalankan)
        baru += simpan_beranda(conn, h.get('post', []), waktu.iso(sekarang))
    return baru


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.baca', description='baca Threads (hanya membaca)')
    ap.add_argument('perintah', choices=('profil', 'beranda', 'semua'))
    arg = ap.parse_args(argv)
    conn = db.buka()
    try:
        if arg.perintah in ('profil', 'semua'):
            ids = perbarui_profil(conn)
            print('profil: %d post/balasan sendiri diperbarui' % len(ids))
            from alat.catat import ringkas
            ringkas(conn)
        if arg.perintah in ('beranda', 'semua'):
            daftar, baru, kandidat = perbarui_beranda(conn)
            print('\nberanda: %d post terbaca (%d baru di radar), %d kandidat nimbrung' % (len(daftar), baru, len(kandidat)))
            for k in kandidat[:5]:
                print('- @%s · %d mnt · %d suka · %d balasan · %s\n  %s' % (
                    k['akun'], k['umur_menit'], k['suka'], k['balasan'], BASIS + k['url'], k['teks'][:120].replace('\n', ' ')))
    except Berhenti as e:
        print('BERHENTI:', e)
        sys.exit(2)


if __name__ == '__main__':
    main()
