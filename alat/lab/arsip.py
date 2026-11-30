"""Arsip post utama akun LAB di Threads. HANYA atas perintah pemilik per kejadian (CLAUDE.md); tidak ada jalur otomatis.

Arsip bukan hapus (post bisa dipulihkan dari Archive). Urutan per post:
1. angka terakhir (views/suka/balasan + klik balasan ber-link) ditulis dulu ke data/lab/angka_arsip.jsonl,
2. alat/browser/arsip.js (Chrome lab, CDP 9224, di bawah kunci Chrome lab) mengklik More -> Archive dan mengecek profil,
3. yang terbukti hilang dari profil dicatat di tabel `arsip_lab`; pantau & pembaca klik melewati kiriman itu.

  python -m alat.lab.arsip daftar                 post utama lab yang masih tampil + angkanya
  python -m alat.lab.arsip menu <id>              uji kering: buka menu More, catat isinya, tutup
  python -m alat.lab.arsip arsip <id> [<id> ...]  arsipkan (jeda acak 20-60 dtk antar post)
"""
import argparse
import fcntl
import json
import os
import random
import subprocess
import time

from alat import AKAR, waktu
from alat.lab import kirim as labkirim

SKRIP = os.path.join(AKAR, 'alat', 'browser', 'arsip.js')
CDP_LAB = os.environ.get('NICHO_LAB_CDP', 'http://127.0.0.1:9224')
KUNCI = '/tmp/nicho-lab-chrome.lock'
JEDA_ANTAR = (20, 60)

SKEMA = """
CREATE TABLE IF NOT EXISTS arsip_lab (
    kirim_id   INTEGER PRIMARY KEY,
    url        TEXT NOT NULL,
    waktu      TEXT NOT NULL,
    alasan     TEXT,
    angka_json TEXT
);
"""


def siapkan(conn):
    conn.executescript(SKEMA)


def url_diarsip(conn):
    """URL post lab yang sudah diarsip (dipakai pantau & pembaca klik untuk melewati post itu dan balasan di bawahnya)."""
    siapkan(conn)
    return {r[0] for r in conn.execute('SELECT url FROM arsip_lab')}


def tersembunyi(r, diarsip):
    """Baris kirim_lab yang ikut hilang karena post induknya diarsip (post itu sendiri atau balasan di bawahnya)."""
    return bool(diarsip) and (r['url_hasil'] in diarsip or r['target_url'] in diarsip or r['induk_url'] in diarsip)


def jalankan_node(mode, url, batas=180):
    f = open(KUNCI, 'w')
    fcntl.flock(f, fcntl.LOCK_EX)
    try:
        r = subprocess.run(['node', SKRIP, mode, url], capture_output=True, text=True, encoding='utf-8', errors='replace',
                           timeout=batas, env=dict(os.environ, NICHO_CDP=CDP_LAB))
    finally:
        f.close()
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def angka_post(conn, r):
    a = conn.execute('SELECT MAX(views) AS views, MAX(suka) AS suka, MAX(balasan) AS balasan, MAX(repost) AS repost, '
                     'MAX(share) AS share, MAX(waktu) AS dibaca FROM angka_lab WHERE url = ?', (r['url_hasil'],)).fetchone()
    h = dict(a)
    ada_klik = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'klik_threads'").fetchone()
    h['balasan_link'] = []
    for b in conn.execute("SELECT id, url_hasil, sub_id FROM kirim_lab WHERE jenis = 'balas_sendiri' AND uji = 0 "
                          "AND status = 'terkirim' AND target_url = ?", (r['url_hasil'],)):
        k = conn.execute('SELECT views, klik, klik_salah FROM klik_threads WHERE kirim_id = ?', (b['id'],)).fetchone() \
            if ada_klik else None
        h['balasan_link'].append(dict({'kirim_id': b['id'], 'url': b['url_hasil'], 'sub_id': b['sub_id']}, **(dict(k) if k else {})))
    return h


def tampil(conn):
    """Post utama lab yang terkirim dan belum diarsip. -> [baris kirim_lab]"""
    diarsip = url_diarsip(conn)
    return [r for r in conn.execute("SELECT * FROM kirim_lab WHERE jenis = 'post' AND uji = 0 AND status = 'terkirim' "
                                    'AND url_hasil IS NOT NULL ORDER BY waktu') if r['url_hasil'] not in diarsip]


def arsipkan(conn, ids, alasan, jalankan=jalankan_node, tidur=time.sleep, folder=None, sekarang=None):
    """-> [(id, 'DIARSIP'|'GAGAL: ...'|'dilewati: ...')]. Berhenti di kegagalan pertama (jangan mengulang klik membabi buta)."""
    siapkan(conn)
    folder = folder or labkirim.FOLDER
    akun = labkirim.akun_lab()
    per_id = {r['id']: r for r in tampil(conn)}
    hasil = []
    for n, i in enumerate(ids):
        r = per_id.get(i)
        if not r:
            hasil.append((i, 'dilewati: bukan post utama lab yang masih tampil'))
            continue
        if '/@%s/post/' % akun not in r['url_hasil']:
            hasil.append((i, 'dilewati: bukan post akun lab'))
            continue
        saat = waktu.iso(sekarang or waktu.sekarang())
        a = angka_post(conn, r)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'angka_arsip.jsonl'), 'a', encoding='utf-8') as f:      # angka DULU, baru arsip
            f.write(json.dumps({'dicatat': saat, 'kirim_id': i, 'url': r['url_hasil'], 'terbit': r['waktu'], 'teks': r['teks'],
                                'topik': r['topik'], 'kategori': r['kategori'], 'angka': a, 'alasan': alasan},
                               ensure_ascii=False) + '\n')
        if n:
            tidur(random.uniform(*JEDA_ANTAR))
        h = jalankan('arsip', r['url_hasil'])
        if h.get('terarsip'):
            a['views_saat_arsip'] = h.get('views')
            conn.execute('INSERT OR REPLACE INTO arsip_lab (kirim_id, url, waktu, alasan, angka_json) VALUES (?, ?, ?, ?, ?)',
                         (i, r['url_hasil'], saat, alasan, json.dumps(a, ensure_ascii=False)))
            conn.commit()
            hasil.append((i, 'DIARSIP'))
        else:
            hasil.append((i, 'GAGAL: %s' % (h.get('galat') or h.get('cek') or 'tidak terbukti hilang dari profil')))
            break
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('daftar', 'menu', 'arsip'))
    ap.add_argument('id', nargs='*', type=int)
    ap.add_argument('--alasan', default='perintah pemilik')
    arg = ap.parse_args(argv)
    from alat.lab import otomat            # impor di sini: otomat sendiri mengimpor modul ini
    conn = otomat.buka()
    if arg.mode == 'daftar':
        for r in tampil(conn):
            a = angka_post(conn, r)
            print(r['id'], r['waktu'][:16], 'views', a['views'], 'suka', a['suka'], '|', r['teks'][:70].replace('\n', ' / '))
        return
    if arg.mode == 'menu':
        r = {x['id']: x for x in tampil(conn)}[arg.id[0]]
        h = jalankan_node('menu', r['url_hasil'])
        print(json.dumps({'views': h.get('views'), 'menu': [x.get('teks') for x in h.get('menu') or []], 'galat': h.get('galat')},
                         ensure_ascii=False))
        return
    for i, s in arsipkan(conn, arg.id, arg.alasan):
        print(i, s)


if __name__ == '__main__':
    main()
