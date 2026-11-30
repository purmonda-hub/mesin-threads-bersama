"""Pendeteksi tren harian mesin nicho (8 Nov, arahan pemilik: "lihat data trend terbaru ... post2 yang rame terbaru, kita
nimbrung berdasarkan itu", wajib menurut Ridwan's Theory pilar OODA Loop: tangkap keluhan harian di Threads).

Sumber aturan: radar Sekar (handover §24) + Panduan Gemini 8 Nov §4.
1. Data: radar (snapshot terbaru per URL), post orang lain berbahasa Indonesia, umur <= 72 jam.
2. BREAKOUT (§24): umur <= 36 jam DAN (suka >= 800 ATAU >= 60 suka/jam ATAU >= 5x median kata kuncinya).
3. FRASA NAIK: frasa 2 kata (tanpa kata umum) yang dipakai >= 3 akun berbeda dalam 24 jam.
4. VERIFIKASI (§4, wajib membaca): claude2 membaca post ramai + frasa naik, mengelompokkan per topik (momen/format) dan
   menandai topik sensitif. KODE memeriksa ulang: >= 3 akun berbeda dari post yang disebut, umur <= 72 jam, like/akun.
5. Simpan ke tabel `tren` (sah = 1 bila lolos & tidak sensitif). Dipakai pemilih TS nimbrung dan brief post awal.

  python -m alat.tren            hitung ulang tren sekarang (memanggil claude2) lalu cetak
  python -m alat.tren lihat      cetak tren sah terakhir
"""
import argparse
import json
import os
import re
import statistics

from alat import AKAR, db, waktu
from alat.otak import OtakGagal, ambil_json, buat_otak, pencatat_biaya

JALUR_PROMPT = os.path.join(AKAR, 'prompt', 'tren.md')
JENDELA_JAM, BREAKOUT_JAM = 72, 36
BREAKOUT_SUKA, BREAKOUT_LAJU, BREAKOUT_KALI_MEDIAN = 800, 60, 5
FRASA_JAM, MIN_AKUN = 24, 3
MAKS_BACA = 60
SEGAR_JAM = 3                      # tren dianggap basi bila hitungan terakhir lebih lama dari ini
KATA_UMUM = set('''yang dan di ke dari ini itu aja aku gue gw kamu lu kalian kita kami dia mereka ga gak nggak enggak
tidak udah sudah belum lagi banget bgt sih deh dong kan kok ya yg dgn utk buat untuk sama juga tapi karena jadi bisa
ada apa mau kalau kalo pas pernah sama-sama orang aja the and you is to of for with my your this that it i a an in on
sangat lebih paling cuma hanya terus trus abis habis biar supaya gimana kenapa kapan dimana siapa mana nya pun lah tuh
emang memang masih baru semua satu dua tiga'''.split())


def _bahasa_id(teks):
    from alat.tulis import bahasa_indonesia          # impor lambat: tulis memakai modul ini
    return bahasa_indonesia(teks)


def radar_segar(conn, sekarang, akun_sendiri=None, jam=JENDELA_JAM):
    """Snapshot terbaru per URL, umur <= jam, bukan akun sendiri, berbahasa Indonesia."""
    hasil = []
    for r in conn.execute('SELECT url, akun, teks, terbit, suka, balasan, kata_kunci, centang, MAX(diambil) AS diambil '
                          'FROM radar GROUP BY url'):
        if not r['terbit'] or (akun_sendiri and r['akun'] == akun_sendiri) or not (r['teks'] or '').strip():
            continue
        umur = (sekarang - waktu.urai(r['terbit'])).total_seconds() / 3600
        if 0 <= umur <= jam and _bahasa_id(r['teks']):
            hasil.append({'url': r['url'], 'akun': r['akun'], 'teks': r['teks'], 'umur_jam': round(umur, 1),
                          'suka': r['suka'] or 0, 'balasan': r['balasan'] or 0, 'kata_kunci': r['kata_kunci'],
                          'centang': bool(r['centang'])})
    return hasil


def breakout(daftar):
    """Post BREAKOUT ala radar Sekar §24."""
    per_kw = {}
    for p in daftar:
        per_kw.setdefault(p['kata_kunci'] or 'beranda', []).append(p['suka'])
    median = {k: statistics.median(v) for k, v in per_kw.items() if len(v) >= 3}
    hasil = []
    for p in daftar:
        if p['umur_jam'] > BREAKOUT_JAM:
            continue
        laju = p['suka'] / max(p['umur_jam'], 0.5)
        med = median.get(p['kata_kunci'] or 'beranda')
        if p['suka'] >= BREAKOUT_SUKA or laju >= BREAKOUT_LAJU or (med and p['suka'] >= BREAKOUT_KALI_MEDIAN * max(med, 1)):
            hasil.append(dict(p, laju_jam=round(laju, 1)))
    return sorted(hasil, key=lambda p: -p['laju_jam'])


def _kata(teks):
    return [k for k in re.findall(r"[a-z0-9']+", (teks or '').lower()) if len(k) > 2]


def frasa_naik(daftar, jam=FRASA_JAM, min_akun=MIN_AKUN):
    """Frasa 2 kata (tanpa kata umum) yang dipakai >= min_akun akun berbeda. -> [{frasa, n_akun, suka}]"""
    akun, suka = {}, {}
    for p in daftar:
        if p['umur_jam'] > jam:
            continue
        k = _kata(p['teks'])
        for a, b in set(zip(k, k[1:])):
            if a in KATA_UMUM or b in KATA_UMUM:
                continue
            f = '%s %s' % (a, b)
            akun.setdefault(f, set()).add(p['akun'])
            suka[f] = suka.get(f, 0) + p['suka']
    hasil = [{'frasa': f, 'n_akun': len(a), 'suka': suka[f]} for f, a in akun.items() if len(a) >= min_akun]
    return sorted(hasil, key=lambda x: (-x['n_akun'], -x['suka']))[:30]


def bahan_baca(daftar, n=MAKS_BACA):
    """Post yang dibaca LLM: breakout dulu, lalu post terbaru paling ramai (unik per URL)."""
    pilih, sudah = [], set()
    for p in breakout(daftar) + sorted(daftar, key=lambda p: -(p['suka'] + 3 * p['balasan'])):
        if p['url'] not in sudah:
            sudah.add(p['url'])
            pilih.append(p)
        if len(pilih) >= n:
            break
    return pilih


def pesan_verifikasi(bahan, frasa):
    kode = {}
    for p in bahan:
        kode.setdefault(p['akun'], 'a%d' % (len(kode) + 1))
    baris = ['p%02d [akun %s · %s jam · %d suka · %d balasan] "%s"' % (
        i, kode[p['akun']], p['umur_jam'], p['suka'], p['balasan'], p['teks'][:280].replace('\n', ' / '))
        for i, p in enumerate(bahan, 1)]
    f = '\n'.join('- "%s" · %d akun · %d suka' % (x['frasa'], x['n_akun'], x['suka']) for x in frasa) or '(tidak ada)'
    return '## Post ramai/terbaru (%d)\n%s\n\n## Frasa yang dipakai banyak akun (24 jam)\n%s' % (len(bahan), '\n'.join(baris), f)


def periksa_klaster(klaster, bahan):
    """Hitung ulang klaim LLM dari data: akun berbeda, like/akun, umur. -> dict atau None bila tidak sah."""
    idx = {'p%02d' % i: p for i, p in enumerate(bahan, 1)}
    anggota = [idx[k] for k in klaster.get('post') or [] if k in idx]
    akun = {p['akun'] for p in anggota}
    if len(akun) < MIN_AKUN:
        return None
    total = sum(p['suka'] for p in anggota)
    return {'nama': (klaster.get('nama') or '').strip()[:120], 'jenis': klaster.get('jenis') or 'momen',
            'ringkas': klaster.get('ringkas'), 'sudut_niche': klaster.get('sudut_niche'),
            'kata_kunci': (klaster.get('kata_kunci') or '').strip()[:40] or None,
            'sensitif': klaster.get('sensitif') is True, 'n_akun': len(akun),
            'suka_per_akun': round(total / len(akun), 1), 'umur_jam': min(p['umur_jam'] for p in anggota),
            'url': [p['url'] for p in sorted(anggota, key=lambda p: -p['suka'])]}


def perbarui(conn, otak=None, sekarang=None, akun_sendiri=None, simpan=True):
    """Hitung tren sekarang. -> [tren sah] (tidak sensitif, >= 3 akun, <= 72 jam), terurut like/akun."""
    sekarang = sekarang or waktu.sekarang()
    if akun_sendiri is None:
        from alat.tulis import muat_profil
        akun_sendiri = muat_profil()['akun']
    daftar = radar_segar(conn, sekarang, akun_sendiri)
    bahan = bahan_baca(daftar)
    if len({p['akun'] for p in bahan}) < MIN_AKUN:
        return []
    otak = otak or buat_otak('pasar', catat=pencatat_biaya(conn))
    with open(JALUR_PROMPT, encoding='utf-8') as f:
        sistem = f.read()
    jawab = otak.tanya(sistem, pesan_verifikasi(bahan, frasa_naik(daftar)), keperluan='tren')
    data = ambil_json(jawab['teks'])
    hasil = [t for t in (periksa_klaster(k, bahan) for k in (data if isinstance(data, list) else [])
                         if isinstance(k, dict)) if t]
    if simpan:
        dihitung = waktu.iso(sekarang)
        for t in hasil:
            conn.execute('INSERT INTO tren (frasa, dihitung, suka_per_akun, n_akun, umur_hari, sah, bukti) '
                         'VALUES (?, ?, ?, ?, ?, ?, ?)',
                         (t['nama'], dihitung, t['suka_per_akun'], t['n_akun'], round(t['umur_jam'] / 24, 2),
                          1, json.dumps(t, ensure_ascii=False)))      # 10 Nov malam: tren sensitif ikut dipakai
        conn.commit()
        try:
            kabarkan_baru(conn, hasil, sekarang)       # WA "TREN BARU"; tidak boleh menggagalkan hitungan tren
        except Exception:                               # noqa: BLE001
            pass
    return sorted(hasil, key=lambda t: -t['suka_per_akun'])


# ---------- kabar WA tiap ada tren baru (pemilik 11 Nov: "tiap ada trend baru ada laporan di wa") ----------

KUNCI_DIKABARKAN = 'tren_dikabarkan'
INGAT_JAM = 72                      # tren yang sama tidak dikabarkan ulang selama ini
MAKS_KABAR_TREN = 5                 # per pesan; sisanya disebut jumlahnya


def _kata_inti(t):
    return {w for w in re.findall(r'[a-z0-9]{4,}', ('%s %s' % (t.get('nama') or '', t.get('kata_kunci') or '')).lower())}


def _sama(a, b):
    """Dua hitungan tren dianggap tren yang SAMA bila separuh lebih post anggotanya sama, atau kata intinya tumpang
    tindih >= 50% (nama tren ditulis model, jadi kalimatnya berubah tiap hitungan)."""
    ua, ub = set(a.get('url') or []), set(b.get('url') or [])
    if ua and ub and len(ua & ub) * 2 >= min(len(ua), len(ub)):
        return True
    ka, kb = set(a.get('kata') or _kata_inti(a)), set(b.get('kata') or _kata_inti(b))
    return bool(ka and kb) and len(ka & kb) * 2 >= min(len(ka), len(kb))


def tren_baru(conn, hasil, sekarang=None):
    """-> (tren di `hasil` yang belum dikabarkan INGAT_JAM terakhir, ingatan baru untuk disimpan)."""
    from alat import kabar
    sekarang = sekarang or waktu.sekarang()
    ingat = [x for x in (kabar.keadaan(conn, KUNCI_DIKABARKAN) or [])
             if (sekarang - waktu.urai(x['waktu'])).total_seconds() < INGAT_JAM * 3600]
    baru = []
    for t in sorted(hasil, key=lambda t: -t['suka_per_akun']):
        if not any(_sama(t, x) for x in ingat + baru):
            baru.append(t)
    catat = [{'nama': t['nama'], 'kata': sorted(_kata_inti(t)), 'url': list(t.get('url') or [])[:12],
              'waktu': waktu.iso(sekarang)} for t in hasil]
    return baru, (ingat + catat)[-80:]


def teks_tren_baru(baru, sekarang):
    baris = ['TREN BARU %s (radar Threads, tiap tren >= 3 akun)' % sekarang.strftime('%H.%M')]
    for t in baru[:MAKS_KABAR_TREN]:
        baris.append('- %s [%s · %d akun · %s suka/akun · umur %s jam]\n  %s%s%s' % (
            t['nama'], t.get('jenis') or '-', t['n_akun'], ('%d' % t['suka_per_akun']), t['umur_jam'],
            (t.get('ringkas') or '')[:220], '\n  sudut kita: %s' % t['sudut_niche'][:200] if t.get('sudut_niche') else '',
            '\n  %s' % t['url'][0] if t.get('url') else ''))
    if len(baru) > MAKS_KABAR_TREN:
        baris.append('+ %d tren baru lain (ketik "tren" untuk daftar lengkap)' % (len(baru) - MAKS_KABAR_TREN))
    baris.append('masuk brief penulis mulai slot/nimbrung berikutnya.')
    return '\n'.join(baris)


def kabarkan_baru(conn, hasil, sekarang=None):
    """Kirim kabar WA bila ada tren yang belum pernah dikabarkan. -> daftar tren baru."""
    from alat import kabar
    sekarang = sekarang or waktu.sekarang()
    if not hasil:
        return []
    baru, ingat = tren_baru(conn, hasil, sekarang)
    if baru:
        kabar.kabarkan(conn, teks_tren_baru(baru, sekarang))
    kabar.keadaan(conn, KUNCI_DIKABARKAN, ingat)
    return baru


def tren_aktif(conn, sekarang=None, jam=SEGAR_JAM * 4):
    """Tren sah dari hitungan TERAKHIR (bila hitungan itu <= jam). -> [dict]"""
    sekarang = sekarang or waktu.sekarang()
    r = conn.execute('SELECT MAX(dihitung) AS d FROM tren').fetchone()
    if not r or not r['d'] or (sekarang - waktu.urai(r['d'])).total_seconds() / 3600 > jam:
        return []
    baris = conn.execute('SELECT bukti FROM tren WHERE dihitung = ? AND sah = 1', (r['d'],)).fetchall()
    return sorted([json.loads(b['bukti']) for b in baris], key=lambda t: -t['suka_per_akun'])


def basi(conn, sekarang=None, jam=SEGAR_JAM):
    sekarang = sekarang or waktu.sekarang()
    r = conn.execute('SELECT MAX(dihitung) AS d FROM tren').fetchone()
    return not r or not r['d'] or (sekarang - waktu.urai(r['d'])).total_seconds() / 3600 > jam


def teks_tren(daftar, n=6):
    """Ringkasan tren untuk brief penulis."""
    return '\n'.join('- [%s · %d akun · %s suka/akun · %s jam] %s: %s%s' % (
        t['jenis'], t['n_akun'], t['suka_per_akun'], t['umur_jam'], t['nama'], t.get('ringkas') or '',
        ' | sudut niche: %s' % t['sudut_niche'] if t.get('sudut_niche') else '') for t in daftar[:n])


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.tren', description='tren harian (>= 3 akun, dibaca claude2)')
    ap.add_argument('perintah', nargs='?', default='hitung', choices=('hitung', 'lihat'))
    arg = ap.parse_args(argv)
    conn = db.buka()
    try:
        daftar = perbarui(conn) if arg.perintah == 'hitung' else tren_aktif(conn)
    except OtakGagal as e:
        print('BERHENTI:', e)
        return
    print(teks_tren(daftar, 20) or '(belum ada tren sah)')


if __name__ == '__main__':
    main()
