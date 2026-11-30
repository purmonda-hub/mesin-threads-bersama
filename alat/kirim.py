"""Kirim post awal / balasan nimbrung lewat Chrome VPS, lalu catat ke DB (perintah pemilik 8 Nov: otomasi penuh).

Pengaman (semua harus lolos sebelum Chrome disentuh):
- mesin penunggu NORMAL; jam aktif konfig/jadwal.json (05–23 WIB);
- batas harian (post 5, nimbrung 5; ikut menghitung post manual pemilik) dan jeda minimum sejak kiriman terakhir;
- nimbrung: tidak membalas post TS yang sama dua kali;
- teks tanpa link, <= 500 karakter.
Sesudah klik Post: profil dibaca ulang supaya post baru tercatat dengan URL & jam terbit persis (baca.cocokkan).
Semua percobaan dicatat di data/kirim/log.jsonl.

  python -m alat.kirim uji-post "teks"            ketik lalu buang (tidak memposting)
  python -m alat.kirim post "teks"                kirim sekarang (tetap lewat semua pengaman)
"""
import argparse
import json
import os
import re
import subprocess
import sys

from alat import AKAR, db, waktu
from alat.baca import Berhenti, cek_ringan, perbarui_profil, periksa
from alat.penunggu import Penunggu, galat_lokal

SKRIP = os.path.join(AKAR, 'alat', 'browser', 'kirim.js')
JALUR_JADWAL = os.path.join(AKAR, 'konfig', 'jadwal.json')
FOLDER = os.path.join(AKAR, 'data', 'kirim')
MAKS_KARAKTER = 500
POLA_LINK = re.compile(r'https?://|www\.|\b[\w-]+\.(com|id|co|me|ly|link|shop|my)\b|shopee|s\.id/', re.I)


def muat_jadwal(jalur=JALUR_JADWAL):
    with open(jalur, encoding='utf-8') as f:
        return json.load(f)


def jadwal_aktif(jadwal, sekarang):
    """Jadwal yang berlaku `sekarang`: `slot_berikut` {mulai, slot, post_per_hari, jeda_min_post_menit} menggantikan slot &
    batas post sejak tanggal `mulai` (pemilik 18 Nov: volume boleh naik sesudah uji sebaran, dipantau)."""
    b = jadwal.get('slot_berikut') or {}
    if not b.get('mulai') or sekarang.astimezone(waktu.WIB).date().isoformat() < b['mulai']:
        return jadwal
    j = dict(jadwal, slot=list(b.get('slot') or jadwal.get('slot') or []), batas=dict(jadwal.get('batas') or {}))
    for k in ('post_per_hari', 'jeda_min_post_menit'):
        if k in b:
            j['batas'][k] = b[k]
    return j


def _menit(hhmm):
    j, m = hhmm.split(':')
    return int(j) * 60 + int(m)


def dalam_jam_aktif(sekarang, jadwal):
    awal, akhir = jadwal.get('jam_aktif', ['05:00', '23:00'])
    m = sekarang.hour * 60 + sekarang.minute
    return _menit(awal) <= m < _menit(akhir)


def _kiriman(conn, jenis):
    return [r for r in conn.execute('SELECT id, terbit, catatan FROM post WHERE jenis = ? AND terbit IS NOT NULL', (jenis,))]


def boleh_kirim(conn, jenis, sekarang=None, target_url=None, jadwal=None):
    """-> (bool, alasan)."""
    sekarang = sekarang or waktu.sekarang()
    jadwal = jadwal_aktif(jadwal or muat_jadwal(), sekarang)
    batas = jadwal.get('batas', {})
    if not dalam_jam_aktif(sekarang, jadwal):
        return False, 'di luar jam aktif %s' % '–'.join(jadwal.get('jam_aktif', []))
    if jenis == 'kutip':          # kutipan (quote) = post utama: memakai jatah, jeda, dan hitungan post
        jenis = 'post'
    if jenis == 'post':
        maks, jeda = batas.get('post_per_hari', 5), batas.get('jeda_min_post_menit', 180)
    elif jenis == 'balasan':      # 18 Nov: jawaban ke balasan orang di kiriman kita (alat/jawab.py), jatah terpisah
        maks, jeda = batas.get('balasan_per_hari', 5), batas.get('jeda_min_balasan_menit', 20)
    else:
        maks, jeda = batas.get('nimbrung_per_hari', 5), batas.get('jeda_min_nimbrung_menit', 60)
    daftar = _kiriman(conn, jenis)
    hari_ini = [r for r in daftar if waktu.urai(r['terbit']).date() == sekarang.date()]
    if jenis != 'post':           # pemilik 8 Nov: jatah nimbrung hanya untuk kiriman mesin; balasan manual tidak dihitung
        hari_ini = [r for r in hari_ini if (r['catatan'] or '').startswith('mesin')]
    if len(hari_ini) >= maks:
        return False, 'batas harian %s tercapai (%d/%d)' % (jenis, len(hari_ini), maks)
    pagi = batas.get('nimbrung_pagi') if jenis == 'nimbrung' else None
    if pagi and sekarang.hour * 60 + sekarang.minute < _menit(pagi['sampai']):
        # 11 Nov: balasan mesin yang terkirim 14.00-24.00 median 214-1.351 views, 05.00-14.00 median 37-71 (0 dari 12
        # yang tembus 200). Jatah harian disisakan untuk sore-malam (docs/kalibrasi/konten-ramai-jam-2026-11-11.md).
        if len(hari_ini) >= pagi['maks']:
            return False, 'jatah nimbrung sebelum %s habis (%d/%d), sisanya untuk sore-malam' % (
                pagi['sampai'], len(hari_ini), pagi['maks'])
    if daftar:
        terakhir = max(waktu.urai(r['terbit']) for r in daftar)
        selang = (sekarang - terakhir).total_seconds() / 60
        if selang < jeda:
            return False, 'jeda %s baru %d mnt (< %d)' % (jenis, selang, jeda)
    if target_url and any(target_url in (r['catatan'] or '') for r in daftar):
        return False, 'post TS ini sudah pernah dibalas'
    return True, 'boleh'


def data_ts(conn, target_url, sekarang):
    """Keadaan post TS menurut radar saat kita membalas -> {target_teks, target_umur_menit, target_balasan} (bisa kosong).
    Sebelum 11 Nov kolom ini tidak diisi untuk kiriman mesin, sehingga "TS seumur/seramai apa yang membawa views" tidak
    bisa dihitung dari tabel post."""
    r = conn.execute('SELECT teks, terbit, balasan FROM radar WHERE url = ? AND diambil <= ? ORDER BY diambil DESC LIMIT 1',
                     (target_url, waktu.iso(sekarang))).fetchone() if target_url else None
    if not r:
        return {}
    umur = None
    try:
        umur = max(int((sekarang - waktu.urai(r['terbit'])).total_seconds() // 60), 0) if r['terbit'] else None
    except (ValueError, TypeError):
        pass
    return {'target_teks': (r['teks'] or '')[:500] or None, 'target_umur_menit': umur, 'target_balasan': r['balasan']}


def lengkapi_ts(conn):
    """Isi kolom target_* kiriman mesin lama dari radar (sekali jalan; aman diulang). -> jumlah baris yang terisi."""
    n = 0
    for p in conn.execute("SELECT id, terbit, catatan FROM post WHERE target_umur_menit IS NULL AND terbit IS NOT NULL "
                          "AND catatan LIKE 'mesin; %http%'").fetchall():
        url = (re.search(r'https?://\S+', p['catatan']) or [None])[0]
        d = data_ts(conn, url, waktu.urai(p['terbit']))
        if d.get('target_umur_menit') is not None:
            conn.execute('UPDATE post SET target_teks = COALESCE(target_teks, ?), target_umur_menit = ?, target_balasan = ? '
                         'WHERE id = ?', (d['target_teks'], d['target_umur_menit'], d['target_balasan'], p['id']))
            n += 1
    conn.commit()
    return n


def teks_sah(teks):
    if not teks or not teks.strip():
        return False, 'teks kosong'
    if POLA_LINK.search(teks):
        return False, 'teks memuat link'
    if len(teks) > MAKS_KARAKTER:
        return False, 'teks %d karakter (> %d)' % (len(teks), MAKS_KARAKTER)
    return True, 'ok'


def jalankan_node(mode, *arg, batas=240):
    r = subprocess.run(['node', SKRIP, mode, *arg], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=batas)
    baris = (r.stdout or '').strip().splitlines()
    return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:300]}


def _log(isi, folder=FOLDER):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'log.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(isi, ensure_ascii=False) + '\n')


def kirim(conn, jenis, teks, target_url=None, draf_id=None, slot=None, penulis=None, uji=False,
          jalankan=jalankan_node, segarkan=True, sekarang=None, folder=FOLDER, topik=None, cek=cek_ringan, gambar=None):
    """jenis 'post' | 'nimbrung' | 'kutip' (quote post `target_url`; tersimpan sebagai post) | 'balasan' (jawaban ke
    balasan orang di kiriman kita, alat/jawab.py).
    -> dict {'status': 'terkirim'|'uji'|'ditahan'|'gagal', 'alasan', 'id'}"""
    sekarang = sekarang or waktu.sekarang()
    teks = teks.strip()
    catatan = {'waktu': waktu.iso(sekarang), 'jenis': jenis, 'teks': teks, 'target': target_url, 'draf_id': draf_id,
               'slot': slot, 'penulis': penulis, 'uji': uji}
    ok, alasan = teks_sah(teks)
    if ok and not uji:
        ok, alasan = boleh_kirim(conn, jenis, sekarang, target_url)
    if ok:
        p = Penunggu(conn)
        ok, alasan = p.gerbang(cek)
        alasan = alasan if not ok else 'boleh'
    if not ok:
        _log(dict(catatan, status='ditahan', alasan=alasan), folder)
        return {'status': 'ditahan', 'alasan': alasan}
    os.makedirs(folder, exist_ok=True)
    berkas = os.path.join(folder, '%s.txt' % sekarang.strftime('%Y%m%d-%H%M%S'))
    with open(berkas, 'w', encoding='utf-8') as f:
        f.write(teks)
    mode = ('uji-' if uji else '') + {'post': 'post', 'kutip': 'kutip'}.get(jenis, 'balas')
    topik = (topik or '').strip()[:50] if jenis == 'post' else ''
    lampiran = [x for g in (gambar or [])[:4] if g and os.path.isfile(g) for x in ('--gambar', g)]
    h = jalankan(mode, *([target_url] if jenis != 'post' else []), berkas, *([topik] if topik else []), *lampiran)
    periksa(dict(h, galat=None), p)                     # login hilang / pembatasan di halaman -> Berhenti
    if h.get('galat') and not galat_lokal(h['galat']):  # gagal kirim dihitung mesin penunggu (2x beruntun -> TAHAN);
        p.lapor('muat_gagal', 'kirim %s: %s' % (jenis, h['galat'][:160]))    # Chrome lokal tak tersambung tidak dihitung
    if uji:
        hasil = {'status': 'uji', 'alasan': 'isi cocok' if h.get('isi_cocok') else 'isi TIDAK cocok',
                 'dibuang': h.get('dibuang')}
        _log(dict(catatan, **hasil), folder)
        return hasil
    if not h.get('terkirim'):
        hasil = {'status': 'gagal', 'alasan': h.get('galat') or 'tidak terbukti terkirim'}
        _log(dict(catatan, **hasil), folder)
        return hasil
    pid = 'M' + sekarang.strftime('%Y%m%d%H%M%S')
    target_akun = ('@' + target_url.split('/@')[1].split('/')[0]) if target_url and '/@' in target_url else None
    ts = data_ts(conn, target_url, sekarang)
    conn.execute('INSERT INTO post (id, jenis, teks, teks_utuh, tag, target, terbit, terbit_perkiraan, slot, penulis, '
                 "draf_id, status, catatan, target_teks, target_umur_menit, target_balasan) "
                 "VALUES (?, ?, ?, 1, ?, ?, ?, 1, ?, ?, ?, 'tayang', ?, ?, ?, ?)",
                 (pid, 'post' if jenis == 'kutip' else jenis, teks, h.get('topik') or None, target_akun,
                  waktu.iso(sekarang), slot, penulis, draf_id,
                  ('mesin; %s %s' % ('kutip' if jenis == 'kutip' else 'balas', target_url)) if target_url else 'mesin',
                  ts.get('target_teks'), ts.get('target_umur_menit'), ts.get('target_balasan')))
    conn.commit()
    hasil = {'status': 'terkirim', 'alasan': h.get('toast') or 'dialog tertutup', 'id': pid, 'topik': h.get('topik')}
    if segarkan:
        try:
            perbarui_profil(conn, hanya=[])             # isi URL & jam terbit persis lewat pencocokan teks
        except Berhenti as e:
            hasil['catatan'] = 'baca ulang profil gagal: %s' % e
    _log(dict(catatan, **hasil), folder)
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.kirim', description='kirim post/balasan (lewat semua pengaman)')
    ap.add_argument('mode', choices=('uji-post', 'post', 'uji-balas', 'balas'))
    ap.add_argument('teks')
    ap.add_argument('--target', help='URL post TS untuk balas')
    arg = ap.parse_args(argv)
    conn = db.buka()
    jenis = 'post' if arg.mode.endswith('post') else 'nimbrung'
    try:
        h = kirim(conn, jenis, arg.teks, target_url=arg.target, uji=arg.mode.startswith('uji-'), penulis='manual-cli')
    except Berhenti as e:
        print('BERHENTI:', e)
        sys.exit(2)
    print(json.dumps(h, ensure_ascii=False))


if __name__ == '__main__':
    main()
