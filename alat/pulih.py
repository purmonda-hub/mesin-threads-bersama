"""Mesin memperbaiki diri saat slot post kosong (pemilik 24 Nov: "bisa ga bikin otomatis mesin memperbaiki sendiri? ya
bareng aja sama kaizen"). 22-23 Nov: 3 slot kosong, 51 draf, 0 lolos, tanpa kabar. Buku kaizen mewajibkan cetakan "X sekarang
ngeri", sedangkan gerbang menolak 11 dari 13 draf bercetakan itu sebagai pengulangan.

Yang dilakukan (kode, tanpa model): hitung sebab gugur, kumpulkan frasa yang ditolak, ISTIRAHATKAN poin buku yang mendorong
frasa itu (72 jam, status & bukti tidak diubah, butir terkunci tidak disentuh), coba tulis sekali lagi, lalu kabari.
Gerbang tidak pernah dilonggarkan: draf cadangan (hanya kalah skor mutu) sekadar DIUSULKAN, tidak terkirim saat pemilik diam.
"""
import collections
import datetime as dt
import json
import re

from alat import waktu

KUNCI_ISTIRAHAT, KUNCI_KOSONG = 'pulih_istirahat', 'pulih_slot_kosong'
ISTIRAHAT_JAM, HARI_FRASA, MIN_TOLAK, PELUANG_CADANGAN = 72, 7, 3, 5
JANTUNG_JAM = 30
POLA_ULANG = re.compile(r'mengulang kiriman lama \("(.+?)"\)')
MUTU = re.compile(r'^(peluang [\d.]+<|tebak_ai [\d.]+>|arousal [\d.]+<|cocok_konteks [\d.]+<)')


def _baca(conn, kunci):
    r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
    return json.loads(r['nilai']) if r else None


def _tulis(conn, kunci, nilai):
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (kunci, json.dumps(nilai, ensure_ascii=False)))
    conn.commit()


def golong(gagal):
    a = '; '.join(gagal or [])
    for nama, pola in (('mengulang kiriman lama', 'mengulang'), ('klaim fakta', 'klaim fakta'), ('bentrok kanon', 'bentrok kanon'),
                       ('tidak menunggangi post', 'tidak menunggangi'), ('skor juri kurang', 'peluang'), ('terasa tulisan AI', 'tebak_ai')):
        if pola in a:
            return nama
    return 'lainnya'


def frasa_ditolak(conn, sekarang=None, n=10):
    """Frasa yang membuat draf post ditolak gerbang pengulangan, 7 hari terakhir. -> [(frasa, kali)]"""
    sejak = waktu.iso((sekarang or waktu.sekarang()) - dt.timedelta(days=HARI_FRASA))
    c = collections.Counter()
    for r in conn.execute("SELECT alasan FROM draf WHERE dibuat >= ? AND lolos = 0 AND slot NOT LIKE 'nimbrung%' "
                          "AND alasan LIKE 'mengulang kiriman lama%'", (sejak,)):
        m = POLA_ULANG.search(r['alasan'])
        if m:
            c[m.group(1)] += 1
    return c.most_common(n)


def istirahat(conn, sekarang=None):
    """{id poin buku} yang sedang diistirahatkan."""
    sekarang = sekarang or waktu.sekarang()
    return {int(i) for i, x in (_baca(conn, KUNCI_ISTIRAHAT) or {}).items() if waktu.urai(x['sampai']) > sekarang}


def samarkan(teks, lama, n=4):
    """Ganti rangkaian >= `n` kata yang sama dengan kiriman lama menjadi [frasa lama]: saran evaluasi tetap terbaca alurnya,
    tetapi kalimat yang pasti ditolak gerbang tidak lagi disodorkan sebagai contoh."""
    def gram(w):
        return [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]
    teks = str(teks or '')
    tokoh = list(re.finditer(r'[a-z0-9]+', teks, re.I))
    dulu = {g for t in lama for g in gram(re.findall(r'[a-z0-9]+', (t or '').lower()))}
    kena = set()
    for i, g in enumerate(gram([m.group().lower() for m in tokoh])):
        if g in dulu:
            kena.update(range(i, i + n))
    for i in sorted(kena, reverse=True):
        if i + 1 in kena:
            continue                                       # bukan ujung rangkaian
        awal = i
        while awal - 1 in kena:
            awal -= 1
        teks = teks[:tokoh[awal].start()] + '[frasa lama]' + teks[tokoh[i].end():]
    return teks


# poin yang MENYURUH menghindari frasa lama bukan pendorong pengulangan (#52 hampir ikut diistirahatkan)
LARANG_PAKAI = re.compile(r'jangan (?:pakai|memakai|mengulang)|tidak memakai', re.I)


def bentrok_buku(conn):
    """Poin buku (aturan, tidak terkunci, aktif) yang teksnya sendiri akan ditolak gerbang pengulangan."""
    from alat import tulis
    post = [r['teks'] for r in conn.execute("SELECT teks FROM post WHERE jenis = 'post' AND teks IS NOT NULL")]
    return [r['id'] for r in conn.execute("SELECT id, teks FROM kaizen WHERE jenis = 'aturan' AND kunci = 0 "
                                          "AND status IN ('syarat', 'uji', 'dugaan')") if tulis.mengulang(LARANG_PAKAI.split(r['teks'])[0], post)]


def sesudah_kosong(conn, label, semua, sekarang=None):
    """Diagnosis + perbaikan sesudah slot tanpa draf lolos. -> {'sebab', 'frasa', 'istirahat', 'berubah'}"""
    sekarang = sekarang or waktu.sekarang()
    draf = [d for d in semua if isinstance(d, dict)]
    sebab = collections.Counter(golong(d.get('gagal')) for d in draf)
    baru = []
    if sebab['mengulang kiriman lama'] >= MIN_TOLAK:
        aktif = istirahat(conn, sekarang)
        baru = [i for i in bentrok_buku(conn) if i not in aktif]
        if baru:
            k = {i: x for i, x in (_baca(conn, KUNCI_ISTIRAHAT) or {}).items() if int(i) in aktif}
            sampai = waktu.iso(sekarang + dt.timedelta(hours=ISTIRAHAT_JAM))
            k.update({str(i): {'sampai': sampai, 'slot': label} for i in baru})
            _tulis(conn, KUNCI_ISTIRAHAT, k)
    hasil = {'sebab': dict(sebab.most_common()), 'frasa': [f for f, _ in frasa_ditolak(conn, sekarang)], 'istirahat': baru,
             'berubah': bool(baru) or sebab['mengulang kiriman lama'] >= MIN_TOLAK}
    catat = (_baca(conn, KUNCI_KOSONG) or []) + [dict(waktu=waktu.iso(sekarang), slot=label, draf=len(draf), sebab=hasil['sebab'],
                                                    istirahat=baru)]
    _tulis(conn, KUNCI_KOSONG, catat[-20:])
    return hasil


def cadangan(semua, maks=2):
    """Draf yang HANYA kalah skor mutu juri (lolos gerbang ulang/fakta/kanon/aman): diusulkan, tidak pernah terkirim saat diam."""
    layak = [d for d in semua if isinstance(d, dict) and d.get('gagal') and all(MUTU.match(g) for g in d['gagal'])
             and ((d.get('skor') or {}).get('peluang') or 0) >= PELUANG_CADANGAN]
    layak.sort(key=lambda d: -((d.get('skor') or {}).get('peluang') or 0))
    return [dict(d, cadangan=True) for d in layak[:maks]]


def ringkas(conn, sekarang=None):
    """Bahan evaluasi kaizen: slot kosong 7 hari + frasa ditolak + poin yang diistirahatkan."""
    sekarang = sekarang or waktu.sekarang()
    batas = sekarang - dt.timedelta(days=HARI_FRASA)
    return {'slot_kosong': [x for x in _baca(conn, KUNCI_KOSONG) or [] if waktu.urai(x['waktu']) >= batas],
            'frasa_ditolak_gerbang': frasa_ditolak(conn, sekarang), 'poin_diistirahatkan': sorted(istirahat(conn, sekarang))}


def teks_frasa(conn):
    f = frasa_ditolak(conn)
    return ('FRASA YANG SUDAH TERPAKAI (draf yang memuatnya PASTI ditolak kode; cari kata lain): %s'
            % ' · '.join('"%s"' % x for x, _ in f)) if f else ''


HAMPIR_HARI, HAMPIR_N, HAMPIR_PELUANG = 14, 4, 4
# Ide yang terus ditulis ulang dan terus gugur. Slot 20:30 4 Des kosong: 18 draf, 16 di antaranya hanya dua ide ("interview batal
# padahal pelamar sudah di lobi" 9x, "offering ditarik H-3" 7x), keduanya sudah gugur sejak 21 & 28 Nov. Sumbernya bahan
# HAMPIR LOLOS + buku (poin 69/71 menyebut dua tahap itu) yang terus menyodorkan ide sama. Kemiripan = irisan kata >= 4 huruf.
IDE_HARI, IDE_MIRIP, IDE_GUGUR, IDE_N = 7, 0.2, 4, 5


def _kata_ide(t):
    return set(re.findall(r'[a-z0-9]{4,}', (t or '').lower()))


def _mirip(x, y):
    return len(x & y) / max(len(x | y), 1)


def ide_gugur(conn, sekarang=None):
    """Ide post yang sudah gugur >= IDE_GUGUR kali dalam IDE_HARI hari (gerbang apa pun). -> [{'teks', 'gugur', 'sebab', 'kata'}],
    wakilnya versi terbaru. Ide yang pernah lolos tetap dihitung dari versi yang gugur saja."""
    kini = sekarang or waktu.sekarang()
    baris = [(r['teks'] or '', golong([x for x in (r['alasan'] or '').split('; ') if x]), _kata_ide(r['teks']))
             for r in conn.execute("SELECT teks, alasan FROM draf WHERE dibuat >= ? AND dibuat <= ? AND lolos = 0 "
                                   "AND slot NOT LIKE 'nimbrung%' ORDER BY id DESC",
                                   (waktu.iso(kini - dt.timedelta(days=IDE_HARI)), waktu.iso(kini)))]
    hasil = []
    for teks, _, k in baris:
        if not k or any(_mirip(k, h['kata']) >= IDE_MIRIP for h in hasil):
            continue
        sebab = [s for _, s, kk in baris if _mirip(k, kk) >= IDE_MIRIP]
        if len(sebab) >= IDE_GUGUR:
            awal = next((x.strip() for x in teks.split('\n') if x.strip()), '')
            hasil.append({'teks': awal, 'gugur': len(sebab), 'sebab': collections.Counter(sebab).most_common(1)[0][0], 'kata': k})
    return hasil


def bahan_perbaikan(conn, sekarang=None):
    """Ingatan revisi antar-slot (pemilik 24 Nov: "ketika di tolak tu revisinya membawa bahan perbaikan ga? kalau engga kan boros").
    Draf post yang HAMPIR lolos (hanya kalah mutu) + alasan & saran juri, dan sebab gagal tersering. Dulu hilang begitu slot selesai."""
    sejak = waktu.iso((sekarang or waktu.sekarang()) - dt.timedelta(days=HAMPIR_HARI))
    gugur = ide_gugur(conn, sekarang)
    sebab, hampir, lihat = collections.Counter(), [], set()
    for r in conn.execute("SELECT teks, alasan, skor FROM draf WHERE dibuat >= ? AND lolos = 0 AND slot NOT LIKE 'nimbrung%' "
                          'ORDER BY id DESC', (sejak,)):
        gagal = [x for x in (r['alasan'] or '').split('; ') if x]
        sebab[golong(gagal)] += 1
        try:
            s = json.loads(r['skor'] or '{}')
        except ValueError:
            s = {}
        kunci = ' '.join((r['teks'] or '').split())[:60]
        if gagal and all(MUTU.match(g) for g in gagal) and (s.get('peluang') or 0) >= HAMPIR_PELUANG and kunci not in lihat \
                and not any(_mirip(_kata_ide(r['teks']), g['kata']) >= IDE_MIRIP for g in gugur):
            lihat.add(kunci)
            hampir.append((s.get('peluang'), r['teks'], gagal, s.get('saran')))
    hampir.sort(key=lambda x: -x[0])
    baris = []
    if gugur:
        baris.append('IDE YANG SUDAH GUGUR >= %d KALI dalam %d hari (semua versinya ditolak). JANGAN ditulis ulang dengan kata lain, '
                     'walau disebut buku atau langkah berikut; ambil kejadian lain:' % (IDE_GUGUR, IDE_HARI))
        baris += ['- "%s" (gugur %dx, tersering: %s)' % (g['teks'][:140], g['gugur'], g['sebab'])
                  for g in sorted(gugur, key=lambda g: -g['gugur'])[:IDE_N]]
    if hampir:
        baris.append('HAMPIR LOLOS di slot lalu. Pilih SATU, tulis ulang dengan perbaikan yang diminta juri (jangan disalin; pembuka dan penutup baru):')
        baris += ['- "%s" -> gagal: %s%s' % (t.replace('\n', ' / ')[:220], '; '.join(g)[:120], ' · saran: %s' % str(sr)[:140] if sr else '')
                  for _, t, g, sr in hampir[:HAMPIR_N]]
    if sebab:
        baris.append('SEBAB GAGAL TERSERING 14 hari: %s. Cek tiap draf terhadap ini sebelum menyerahkan.' % ', '.join(
            '%s %dx' % x for x in sebab.most_common(4)))
    return '\n'.join(baris)


def teks_kosong(label, p, ulang, usul):
    return 'SLOT %s KOSONG: tidak ada draf yang lolos.\nsebab: %s%s%s\n%s' % (
        label, ', '.join('%s %d' % x for x in p['sebab'].items()) or 'tidak ada draf',
        '\npoin buku diistirahatkan 3 hari: %s' % ', '.join('#%d' % i for i in p['istirahat']) if p['istirahat'] else '',
        '\nsudah dicoba tulis ulang sekali.' if ulang else '',
        'draf cadangan kukirim di kartu berikutnya; diam = tidak dikirim.' if usul else 'tidak ada yang dikirim di slot ini.')


def jantung(conn, sekarang=None):
    """Kabar bila post utama sudah lama berhenti (22-23 Nov mesin diam 2 hari tanpa kabar), selain itu None."""
    sekarang = sekarang or waktu.sekarang()
    r = conn.execute("SELECT MAX(terbit) AS t FROM post WHERE jenis = 'post' AND terbit IS NOT NULL").fetchone()
    if not r or not r['t']:
        return None
    jam = (sekarang - waktu.urai(r['t'])).total_seconds() / 3600
    return 'JANTUNG: tidak ada post utama selama %d jam (terakhir %s).' % (jam, r['t'][:16]) if jam >= JANTUNG_JAM else None
