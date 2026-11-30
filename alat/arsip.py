"""Arsip post gagal milik sendiri lewat Chrome VPS. HANYA atas perintah pemilik per kejadian (CLAUDE.md).

Aturan (handover/Panduan §6, U-AF-266/267): post gagal DIARSIP, bukan dihapus; angka dicatat DULU karena post yang
diarsip tidak bisa diukur lagi. Urutan per jalan:
1. mesin penunggu harus NORMAL;
2. baca ulang profil + halaman post (angka terbaru masuk tabel `angka`);
3. tiap post: evaluasi harus '+24j GAGAL' atau '+2j ARSIP' (kecuali --paksa) -> tulis baris ke data/angka_arsip.jsonl
   -> klik More -> "Archive" (alat/browser/arsip.js, tidak pernah mengklik Delete) -> cek ulang: post hilang dari
   profil -> post.status = 'arsip'. Jeda acak antar post; tanda pembatasan/login -> berhenti.

  python -m alat.arsip daftar                  post yang memenuhi aturan arsip (tanpa aksi)
  python -m alat.arsip jalankan ID [ID ...]    arsip post tertentu (perintah pemilik)
  python -m alat.arsip pulihkan ID [ID ...]    keluarkan dari arsip (Unarchive) lewat halaman /archive/
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time

from alat import AKAR, catat, db, waktu
from alat.baca import Berhenti, perbarui_profil, periksa
from alat.penunggu import Penunggu

SKRIP = os.path.join(AKAR, 'alat', 'browser', 'arsip.js')
JALUR_JSONL = os.path.join(AKAR, 'data', 'angka_arsip.jsonl')
LAYAK = ('+24j GAGAL', '+2j ARSIP', '+1j ARSIP')     # +1j: aturan pemilik 8 Nov
JEDA_ANTAR = (20, 60)          # detik
MIN_TAMPIL = 3                 # pemilik 8 Nov: profil selalu menyisakan minimal 3 post (akun baru, profil kosong = ilfeel)


def jalankan_node(url, batas=180, mode='arsip'):
    r = subprocess.run(['node', SKRIP, mode, url], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=batas)
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def calon(conn):
    """-> [(post, angka, evaluasi)] post milik sendiri yang belum diarsip, beserta hasil evaluasinya."""
    hasil = []
    for p in conn.execute("SELECT * FROM post WHERE jenis = 'post' AND COALESCE(status, '') != 'arsip' "
                          "AND url IS NOT NULL AND url != '' ORDER BY terbit"):
        a, _, ev = catat.evaluasi(conn, p['id'])
        hasil.append((p, a, ev))
    return hasil


def catat_jsonl(p, a, ev, jalur=JALUR_JSONL):
    os.makedirs(os.path.dirname(jalur), exist_ok=True)
    baris = {'dicatat': waktu.iso(waktu.sekarang()), 'id': p['id'], 'url': p['url'], 'terbit': p['terbit'],
             'teks': p['teks'], 'angka': a, 'evaluasi': ev, 'alasan': 'post gagal menurut aturan objektif'}
    with open(jalur, 'a', encoding='utf-8') as f:
        f.write(json.dumps(baris, ensure_ascii=False) + '\n')


def tampil(conn):
    return conn.execute("SELECT COUNT(*) FROM post WHERE jenis = 'post' AND status = 'tayang'").fetchone()[0]


def urut_terburuk(conn, ids):
    """Calon arsip diurut dari yang paling lemah (suka + 3 x balasan orang, lalu views)."""
    def nilai(pid):
        a = catat.angka_terakhir(conn, pid)
        return ((a.get('suka') or 0) + 3 * (a.get('balasan_orang') or 0), a.get('views') or 0)
    return sorted(ids, key=nilai)


def arsipkan(conn, ids, paksa=False, jalankan=jalankan_node, tidur=time.sleep, segarkan=True, min_tampil=None):
    """`min_tampil`: jalur otomatis tidak mengarsip bila post tampil di profil akan kurang dari ini (yang terlemah
    diarsip lebih dulu)."""
    p_tunggu = Penunggu(conn)
    boleh, alasan = p_tunggu.boleh_aksi()
    if not boleh:
        raise Berhenti('mesin penunggu: ' + alasan)
    if segarkan:
        perbarui_profil(conn)                     # catat angka terbaru dulu
    peta = {p['id']: (p, a, ev) for p, a, ev in calon(conn)}
    laporan = []
    if min_tampil:
        ids = urut_terburuk(conn, ids)
    for n, pid in enumerate(ids):
        if pid not in peta:
            laporan.append((pid, 'dilewati: bukan post aktif milik sendiri / sudah diarsip'))
            continue
        p, a, ev = peta[pid]
        if ev not in LAYAK and not paksa:
            laporan.append((pid, 'dilewati: evaluasi %s (bukan GAGAL/ARSIP)' % ev))
            continue
        if min_tampil and tampil(conn) <= min_tampil:
            laporan.append((pid, 'dibiarkan: profil tinggal %d post (minimal %d)' % (tampil(conn), min_tampil)))
            continue
        if n:
            tidur(random.uniform(*JEDA_ANTAR))
        catat_jsonl(p, a, ev)
        h = jalankan(p['url'])
        periksa(h, p_tunggu)                      # login hilang / pembatasan -> Berhenti
        if h.get('tidak_tampil'):
            # 21 Nov: URL post dialihkan ke profil = post sudah tidak tayang (tidak di profil, tidak di Archive; dihapus
            # atau diarsip di luar mesin). Ditandai 'arsip' supaya tidak dicoba lagi tiap pantau; tidak masuk kuota harian.
            conn.execute("UPDATE post SET status = 'arsip', catatan = TRIM(COALESCE(catatan, '') || ' tidak tampil ' || ? || "
                         "' (URL dialihkan ke profil; bukan diarsip mesin)') WHERE id = ?", (waktu.iso(waktu.sekarang()), pid))
            conn.commit()
            laporan.append((pid, 'SUDAH TIDAK TAMPIL (dialihkan ke profil, ditandai)'))
            continue
        if h.get('terarsip'):
            conn.execute("UPDATE post SET status = 'arsip', catatan = TRIM(COALESCE(catatan, '') || ' diarsip ' || ?) "
                         "WHERE id = ?", (waktu.iso(waktu.sekarang()), pid))
            conn.commit()
            laporan.append((pid, 'DIARSIP (%s)' % ev))
        else:
            laporan.append((pid, 'BELUM TERBUKTI diarsip: klik %s · cek: %s' % (h.get('klik'), h.get('cek'))))
    return laporan


def potongan(teks, n=40):
    """Potongan baris pertama untuk mencari post di halaman Archive (post terarsip tidak punya link)."""
    return (teks or '').strip().split('\n')[0][:n].strip()


def pulihkan(conn, ids, jalankan=jalankan_node, tidur=time.sleep):
    """Unarchive post (perintah pemilik per kejadian). -> [(id, hasil)]"""
    p_tunggu = Penunggu(conn)
    boleh, alasan = p_tunggu.boleh_aksi()
    if not boleh:
        raise Berhenti('mesin penunggu: ' + alasan)
    laporan = []
    for n, pid in enumerate(ids):
        p = conn.execute("SELECT * FROM post WHERE id = ? AND jenis = 'post'", (pid,)).fetchone()
        if not p or p['status'] != 'arsip':
            laporan.append((pid, 'dilewati: bukan post terarsip'))
            continue
        if n:
            tidur(random.uniform(*JEDA_ANTAR))
        h = jalankan(potongan(p['teks']), mode='pulihkan')
        periksa(dict(h, galat=None), p_tunggu)
        if h.get('terpulih'):
            conn.execute("UPDATE post SET status = 'tayang', catatan = TRIM(COALESCE(catatan, '') || ' dipulihkan ' || ?) "
                         'WHERE id = ?', (waktu.iso(waktu.sekarang()), pid))
            conn.commit()
            laporan.append((pid, 'DIPULIHKAN'))
        else:
            laporan.append((pid, 'GAGAL dipulihkan: %s' % (h.get('galat') or h.get('cek'))))
    return laporan


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.arsip', description='arsip post gagal (perintah pemilik)')
    ap.add_argument('perintah', choices=('daftar', 'jalankan', 'pulihkan'))
    ap.add_argument('id', nargs='*')
    ap.add_argument('--paksa', action='store_true', help='arsip walau evaluasi belum GAGAL/ARSIP')
    arg = ap.parse_args(argv)
    conn = db.buka()
    if arg.perintah == 'daftar':
        for p, a, ev in calon(conn):
            print('%-12s %-16s %-18s %s views · %s suka · %s balasan · %s' % (
                p['id'], p['terbit'][:16], ev, a.get('views', '-'), a.get('suka', '-'), a.get('balasan_orang', '-'),
                p['teks'][:50].replace('\n', ' ')))
        return
    if not arg.id:
        ap.error('sebutkan ID post')
    try:
        kerja = pulihkan(conn, arg.id) if arg.perintah == 'pulihkan' else arsipkan(conn, arg.id, arg.paksa)
        for pid, hasil in kerja:
            print('%-12s %s' % (pid, hasil))
    except Berhenti as e:
        print('BERHENTI:', e)
        sys.exit(2)


if __name__ == '__main__':
    main()
