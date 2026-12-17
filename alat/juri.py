"""Juri v2: paham konteks, gerbang relatif terhadap post nyata (arahan pemilik 7 Nov malam).

Arahan pemilik: "pake ridwan theory untuk memahami konteks post nya ... post awal sebaiknya lengkap, kalau nimbrung harus
pahami konteks post TS nya lalu kita sesuaikan, dan pelajari juga komentar dan post lain yang berhasil ... penjuri tidak
kaku pada rumus tapi menggunakan rumus itu sebagai konteks pemahaman, juri buta nya tu ga buta2 amat tapi lihat konteks
ini post mau ngambil post mana (mirroring)".

Yang tetap dijaga dari handover:
- juri tidak tahu PENULIS-nya (model, profil akun, persona, alasan penulis; K-20, K-39). Yang boleh dilihat: konteks pasar
  (post yang ditunggangi / post TS + komentar terbukti, dengan angka asli) dan Ridwan's Theory utuh sebagai lensa;
- draf dinilai CAMPUR dengan post nyata yang angkanya disembunyikan (adu buta, K-30). Dari situ:
  * palang = skor `peluang` post nyata di persentil 2/3 menurut juri yang sama -> draf harus setara sepertiga teratas;
  * kalibrasi = korelasi peringkat (Spearman) skor juri vs angka nyata. Juri yang terbalik (rho < 0) tidak dipakai;
- ambang ada di KODE, bukan di prompt.

Handover 8 Nov (U-AF-268, Panduan §3): juri AI terbaik tidak bisa membedakan post menang vs kalah untuk janji `tawa` dan
`info` (diuji ke 558 post pasar; slot tawa akun percontohan 0 suka). Maka juri melabeli janji emosi utama tiap teks, dan
post awal berjanji utama tawa/info tidak diloloskan. Humor sebagai bumbu boleh; yang dilarang janji utamanya.
"""
import collections
import concurrent.futures as cf
import json
import math
import os
import random
import re

from alat import AKAR
from alat.otak import OtakGagal, ambil_json

BUTIR = ('peluang', 'cocok_konteks', 'pemicu_balasan', 'tebak_ai', 'cringe')
KOLOM = BUTIR + ('rt_lengkap', 'aman_diakui', 'janji', 'rt', 'alasan', 'saran', 'arousal', 'lingkup')
JANJI = ('kepo', 'marah_bareng', 'gemas', 'validasi', 'haru', 'menang', 'tawa', 'info')
JANJI_DILARANG_POST = ('tawa', 'info')
# Gerbang KOMENTAR mengikuti handover 10 Nov (U-AF-271, Panduan Bagian 7; gerbang post tidak sah untuk komentar: 0 dari 19
# pemenang nyata lolos): yang membedakan komentar menang = sudut LUAS (19/19 pemenang vs 20/29 pecundang) dan bukan nada
# sedih/iba; arousal TIDAK membedakan (median pemenang 3); nada mengikuti TS (bercanda/serius). Larangan 'tawa' untuk
# balasan (pemilik 8 Nov & 10 Nov pagi) DICABUT pemilik 10 Nov malam ("2 ya"): balasan boleh bercanda mengikuti nada TS.
JANJI_DILARANG_NIMBRUNG = ('haru',)
# Gerbang POST (U-AF-271, n pasar): arousal 0-5 -> 17-21% breakout, 6-7 -> 48%, 8+ -> 86%; emosi pendorong lolos walau
# arousal < 6; ajakan umum menang 45% vs sempit 37% vs tanpa ajakan 22%; info netral lift -16,2.
AMBANG_AROUSAL = 6
JANJI_PENDORONG = ('gemas', 'kepo', 'marah_bareng')
AMBANG_PELUANG_MIN = 6          # lantai mutlak, berlaku walau post nyata pembanding semuanya lemah
AMBANG_KONTEKS = 7              # mirroring / nyambung dengan TS
MAKS_TEBAK_AI = 5
MAKS_CRINGE = 4                 # 8 Nov: post pertama otomatis lolos skor 8 tapi dinilai pemilik 'cringe'
PERSENTIL_PALANG = 2 / 3        # setara sepertiga teratas post nyata
# Gerbang JUMLAH (Lily 26 Nov, pemilik "ya perbaiki"): env NICHO_AMBANG_JUMLAH > 0 mengganti gerbang peluang & arousal post
# yang terpisah dengan peluang + arousal >= ambang. Uji balik buta 26 Nov, post pasar tema rumah tangga, juri claude2
# (n 35 menang suka>=300 / 14 kalah suka<=30 umur>=6 jam): peluang AUC 0,80, arousal 0,86; gerbang lama (peluang>=7 & arousal>=6)
# meloloskan 6/35 menang vs 1/14 kalah, jumlah>=11 -> 18/35 vs 3/14. Tidak di-set = mesin nicho tidak berubah.
def ambang_jumlah():
    try:
        return float(os.environ.get('NICHO_AMBANG_JUMLAH') or 0)
    except ValueError:
        return 0.0
MIN_KALIBRASI = 4               # di bawah ini rho tidak dihitung
JALUR_PROMPT = os.path.join(AKAR, 'prompt', 'juri.md')
JALUR_KALIBRASI = os.environ.get('NICHO_KALIBRASI', os.path.join(AKAR, 'data', 'kalibrasi_juri.json'))   # alat/kalibrasi.py


def muat_kalibrasi(jalur=None):
    """Hasil uji buta juri ke post pasar niche. {} bila belum ada (gerbang memakai aturan bawaan)."""
    try:
        with open(jalur or JALUR_KALIBRASI, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _angka(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def sistem_juri(rt=None):
    from alat.tulis import potongan_rt          # impor lambat: tulis mengimpor juri
    with open(JALUR_PROMPT, encoding='utf-8') as f:
        return f.read().replace('{rt}', rt or potongan_rt())


def _konteks_teks(k):
    baris = ['[%s] %s mnt lalu · %s suka · %s balasan%s\n"%s"' % (
        k['id'], k.get('umur_menit', '?'), k.get('suka', '?'), k.get('balasan', '?'),
        ' · TS' if k.get('ts') else '', (k.get('teks') or '').strip())]
    for c in k.get('komentar') or ():
        baris.append('  komentar terbukti: [%s suka] "%s"' % (c.get('suka', '?'), (c.get('teks') or '').strip()))
    return '\n'.join(baris)


def susun(draf, nyata=(), konteks=(), contoh=(), acak=None):
    """Campur draf + post nyata (angka disembunyikan), acak, beri id netral.

    draf/nyata: dict ber-'teks', 'mode' ('post'|'nimbrung'), 'konteks' (id Kx atau None).
    -> (pesan, peta id -> ('draf'|'nyata', indeks))
    """
    acak = acak or random.Random()
    item = [('draf', i, d) for i, d in enumerate(draf)] + [('nyata', i, n) for i, n in enumerate(nyata)]
    acak.shuffle(item)
    peta, baris = {}, []
    for n, (asal, i, x) in enumerate(item, 1):
        kode = 't%02d' % n
        peta[kode] = (asal, i)
        mode = x.get('mode') or 'post'
        kaitan = ('membalas: %s' if mode == 'nimbrung' else 'menunggangi: %s') % (x.get('konteks') or '-')
        baris.append('id: %s · mode: %s · %s\n%s' % (kode, mode, kaitan, x['teks'].strip()))
    bagian = []
    if konteks:
        bagian.append('## Konteks pasar sekarang (angka asli)\n' + '\n\n'.join(_konteks_teks(k) for k in konteks))
    if contoh:
        bagian.append('## Contoh yang terbukti berhasil (angka asli)\n' + '\n'.join(
            '- [%s] "%s"' % (c.get('angka', ''), (c.get('teks') or '').strip()) for c in contoh))
    bagian.append('## Teks yang dinilai (%d teks)\n\n%s' % (len(item), '\n\n---\n\n'.join(baris)))
    return '\n\n'.join(bagian), peta


def palang(skor_nyata):
    """Skor `peluang` post nyata di persentil 2/3 (None bila tidak ada)."""
    v = sorted(x for x in skor_nyata if _angka(x))
    if not v:
        return None
    return v[max(math.ceil(len(v) * PERSENTIL_PALANG) - 1, 0)]


def _peringkat(v):
    urut = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(urut):
        j = i
        while j + 1 < len(urut) and v[urut[j + 1]] == v[urut[i]]:
            j += 1
        for k in range(i, j + 1):
            r[urut[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    """Korelasi peringkat. None bila data < MIN_KALIBRASI atau salah satu sisi seragam."""
    pasang = [(x, y) for x, y in zip(a, b) if _angka(x) and _angka(y)]
    if len(pasang) < MIN_KALIBRASI:
        return None
    ra, rb = _peringkat([p[0] for p in pasang]), _peringkat([p[1] for p in pasang])
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    sa = math.sqrt(sum((x - ma) ** 2 for x in ra))
    sb = math.sqrt(sum((y - mb) ** 2 for y in rb))
    if not sa or not sb:
        return None
    return round(sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sa * sb), 2)


def lolos(skor, mode='post', ada_konteks=False, batas_palang=None, kal=None):
    """-> (bool, [alasan gagal]). Skor hilang = gagal (juri tidak boleh diam).
    `kal` = hasil kalibrasi: post awal memakai ambang peluang per janji dari data niche, dan janji yang juri-nya tak
    bisa membedakan menang/kalah (AUC < auc_min) tidak diloloskan (seperti tawa/info di Sekar)."""
    gagal = []
    kal = muat_kalibrasi() if kal is None else kal
    batas = max(AMBANG_PELUANG_MIN, batas_palang or 0)
    janji = skor.get('janji')
    if mode == 'post' and janji in (kal.get('ambang_janji') or {}):
        batas = max(batas, kal['ambang_janji'][janji])
    p = skor.get('peluang')
    jumlah = ambang_jumlah() if mode == 'post' else 0
    if jumlah:
        a = skor.get('arousal')
        if not _angka(p) or not _angka(a) or p + a < jumlah:
            gagal.append('peluang+arousal %s+%s<%g' % (p, a, jumlah))
    elif not _angka(p) or p < batas:
        gagal.append('peluang %s<%s' % (p, round(batas, 1)))
    if ada_konteks:
        c = skor.get('cocok_konteks')
        if not _angka(c) or c < AMBANG_KONTEKS:
            gagal.append('cocok_konteks %s<%d' % (c, AMBANG_KONTEKS))
    # Butir yang pada uji balik pasar TIDAK memisahkan menang dari kalah dimatikan lewat kalibrasi (`gerbang_mati`).
    # 11 Nov: 'rt_lengkap' menolak 67% pemenang vs 64% pecundang (juri Claude) -> tinggal penanda, bukan syarat.
    mati = kal.get('gerbang_mati') or []
    if mode == 'post' and skor.get('rt_lengkap') is not True and 'rt_lengkap' not in mati:
        gagal.append('rantai RT belum lengkap')
    t = skor.get('tebak_ai')
    if not _angka(t) or t > MAKS_TEBAK_AI:
        gagal.append('tebak_ai %s>%d' % (t, MAKS_TEBAK_AI))
    if skor.get('aman_diakui') is not True:
        gagal.append('tidak aman diakui')
    c = skor.get('cringe')
    if not _angka(c) or c > MAKS_CRINGE:
        gagal.append('cringe %s>%d' % (c, MAKS_CRINGE))
    if mode == 'post' and janji in (kal.get('janji_tak_terukur') or []) and janji not in JANJI_DILARANG_POST:
        gagal.append('janji %s tak terukur (AUC juri < %s di uji niche)' % (janji, kal.get('auc_min')))
    if mode == 'nimbrung' and janji in JANJI_DILARANG_NIMBRUNG:
        gagal.append('balasan bernada sedih/iba (janji %s) kalah di data pasar: tulis yang pendek, polos, bersudut luas, '
                     'mengikuti nada TS' % janji)
    if skor.get('lingkup') == 'sempit':
        gagal.append('lingkup sempit: tulis untuk SEMUA pembaca (sudut "kita"/"kalian"), bukan hanya untuk kelompok '
                     'tertentu atau cerita diri sendiri')
    a = skor.get('arousal')
    if mode == 'post' and not jumlah and _angka(a) and a < AMBANG_AROUSAL and janji not in JANJI_PENDORONG:
        gagal.append('arousal %s<%d: terlalu datar; naikkan lewat kaget/gemas/kesal/penasaran yang konkret' % (a, AMBANG_AROUSAL))
    if mode == 'post' and skor.get('janji') in JANJI_DILARANG_POST:
        gagal.append('janji utama %s (juri AI tak bisa membedakan menang/kalah; pilih kepo/marah_bareng/gemas/'
                     'validasi/haru)' % skor['janji'])
    return not gagal, gagal


def nilai(otak, draf, nyata=(), konteks=(), contoh=(), acak=None, tanya_ulang=False):
    """Satu juri. -> {'draf': [+skor], 'nyata': [+skor], 'palang', 'rho', 'otak'}"""
    pesan, peta = susun(draf, nyata, konteks, contoh, acak)
    jawab = otak.tanya(sistem_juri(), pesan, keperluan='juri')
    try:
        data = ambil_json(jawab['teks'])
    except ValueError:      # 23 & 25 Nov: satu jawaban JSON rusak menggugurkan seluruh nimbrung; tanya sekali lagi
        if not tanya_ulang:
            raise
        jawab = otak.tanya(sistem_juri(), pesan, keperluan='juri')
        data = ambil_json(jawab['teks'])
    skor_per_id = {str(x.get('id')): x for x in (data if isinstance(data, list) else []) if isinstance(x, dict)}
    hasil_draf, hasil_nyata = [dict(d) for d in draf], [dict(n) for n in nyata]
    for kode, (asal, i) in peta.items():
        s = skor_per_id.get(kode, {})
        (hasil_draf if asal == 'draf' else hasil_nyata)[i]['skor'] = {k: s.get(k) for k in KOLOM}
    pel = [n['skor']['peluang'] for n in hasil_nyata]
    return {'draf': hasil_draf, 'nyata': hasil_nyata, 'palang': palang(pel),
            'rho': spearman(pel, [n.get('nyata') for n in hasil_nyata]),
            'otak': {k: jawab.get(k) for k in ('jalur', 'model', 'detik', 'pindah')}}


BUTIR_SELARAS = ('peluang', 'arousal')       # butir ber-ambang yang diselaraskan antar-juri


def selaraskan(h, kal=None):
    """Geser skor satu juri supaya AMBANG TERBAIK juri itu jatuh di ambang gerbang yang sama (peluang 6, arousal 6).

    Benchmark 11 Nov (68 post pasar, docs/kalibrasi/benchmark-2026-11-11.md): tiap juri punya skala sendiri. Ambang yang
    paling memisahkan menang/kalah = peluang >=4 untuk Claude tetapi >=7 untuk Gemini Argon; arousal >=4 vs >=6. Dengan
    satu ambang untuk semua, juri Claude menolak 91% post yang nyatanya menang, dan draf Gemini (selalu dinilai Claude)
    nyaris tidak pernah lolos. Pergeseran diambil dari `ambang_juri` di berkas kalibrasi; juri tanpa data tidak digeser.
    Mengubah h di tempat (draf, nyata, palang) dan mencatat `geser`."""
    kal = muat_kalibrasi() if kal is None else kal
    amb = (kal.get('ambang_juri') or {}).get((h.get('otak') or {}).get('jalur')) or {}
    tuju = {'peluang': AMBANG_PELUANG_MIN, 'arousal': AMBANG_AROUSAL}
    geser = {k: tuju[k] - amb[k] for k in BUTIR_SELARAS if _angka(amb.get(k))}
    if not any(geser.values()):
        return h
    for x in list(h.get('draf') or []) + list(h.get('nyata') or []):
        s = x.get('skor') or {}
        for k, g in geser.items():
            if _angka(s.get(k)):
                s[k] = min(10, max(0, s[k] + g))
    if _angka(h.get('palang')) and geser.get('peluang'):
        h['palang'] = min(10, max(0, h['palang'] + geser['peluang']))
    h['geser'] = geser
    return h


def keluarga(jalur):
    """'claude2' -> 'claude': akun berbeda, model sama."""
    return re.sub(r'\d+$', '', jalur or '')


def _rata(daftar_skor):
    skor = {}
    for k in BUTIR:
        v = [s.get(k) for s in daftar_skor if _angka(s.get(k))]
        skor[k] = round(sum(v) / len(v), 1) if v and len(v) == len(daftar_skor) else None   # juri diam = gagal
    ya = [s.get('rt_lengkap') is True for s in daftar_skor]
    skor['rt_lengkap'] = bool(ya) and sum(ya) * 2 >= len(ya)          # mayoritas juri
    skor['aman_diakui'] = bool(daftar_skor) and all(s.get('aman_diakui') is True for s in daftar_skor)
    skor['janji'] = _janji_mayoritas([s.get('janji') for s in daftar_skor])
    ar = [s.get('arousal') for s in daftar_skor if _angka(s.get('arousal'))]     # butir 10 Nov, opsional: juri yang
    skor['arousal'] = round(sum(ar) / len(ar), 1) if ar else None                # tidak mengisinya tidak menggagalkan
    lk = [str(s.get('lingkup') or '').strip().lower() for s in daftar_skor]
    skor['lingkup'] = 'sempit' if 'sempit' in lk else ('umum' if 'umum' in lk else None)   # satu juri bilang sempit = sempit
    for k in ('rt', 'alasan', 'saran'):
        skor[k] = ' | '.join(s.get(k) for s in daftar_skor if s.get(k)) or None
    return skor


def _janji_mayoritas(label):
    """Label janji terbanyak. Bila separuh juri atau lebih menyebut janji terlarang (tawa/info), itulah yang dipakai
    (hati-hati: lebih baik menolak post lucu yang bagus daripada meloloskan post tawa yang tak bisa dinilai)."""
    label = [str(x).strip().lower().replace(' ', '_') for x in label if x]
    if not label:
        return None
    dilarang = [x for x in label if x in JANJI_DILARANG_POST]
    if dilarang and len(dilarang) * 2 >= len(label):
        return collections.Counter(dilarang).most_common(1)[0][0]
    return collections.Counter(label).most_common(1)[0][0]


# Juri utama: bila ia boleh menilai sebuah draf (bukan sekeluarga penulisnya, tidak terbalik), vonisnya dipakai SENDIRIAN;
# juri lain hanya menilai draf yang tidak boleh ia nilai. 11 Nov, 150 post pasar berlabel: Argon sendirian meloloskan 38
# pemenang & 5 pecundang, rata-rata Claude+Argon 32 & 9 (docs/kalibrasi/benchmark-2026-11-11.md bagian 4). Kosong = semua
# juri sah dirata-rata seperti dulu.
JURI_UTAMA = os.environ.get('NICHO_JURI_UTAMA', 'vertex')   # 17 Des tetap: 11 Nov Argon sendirian lebih bersih dari rata-rata; juri lain = pembanding
# Juri yang boleh menilai tulisan sekeluarganya. Aturan bawaan (K-20): juri tidak menilai tulisan modelnya sendiri. Pemilik
# 11 Nov ±13.0x: "gemini tetap tulis lah kan beda prompt". Uji silang hari itu (30 draf, semua dinilai 3 juri,
# docs/kalibrasi/uji-penulis-2026-11-11.md): Argon TIDAK menganakemaskan draf Gemini (meloloskan 6 dari 20; Claude
# meloloskan 12 dari 20 draf yang sama), sedangkan Claude meloloskan 10 dari 10 drafnya sendiri (Argon: 6). Jadi hanya
# Argon yang dikecualikan; Claude dan Codex tetap tidak menilai tulisan sendiri.
JURI_BOLEH_SEKELUARGA = tuple(x for x in os.environ.get('NICHO_JURI_SEKELUARGA', 'vertex').split(',') if x)


def nilai_panel(panel, draf, nyata=(), konteks=(), contoh=(), acak=None):
    """Panel juri. panel = [(nama, otak)], semua juri melihat urutan acak yang SAMA.

    Per draf, juri yang dipakai = bukan sekeluarga model penulis (K-20) DAN tidak terbalik kalibrasinya (rho >= 0 atau
    belum bisa dihitung). Skor = rata-rata juri itu, palang = rata-rata palang juri itu. Juri gagal dilewati; semua
    juri gagal -> OtakGagal.
    -> {'draf', 'nyata', 'juri': [{label, palang, rho, terbalik}], 'curiga', 'otak', 'galat'}
    """
    benih = (acak or random.Random()).random()
    per_juri, galat = [], []
    with cf.ThreadPoolExecutor(max_workers=max(len(panel), 1)) as ex:
        tugas = {ex.submit(nilai, o, draf, nyata, konteks, contoh, random.Random(benih), True): nama for nama, o in panel}
        for t in cf.as_completed(tugas):
            try:
                per_juri.append(t.result())
            except (OtakGagal, ValueError) as e:
                galat.append('juri %s: %s' % (tugas[t], str(e)[:160]))
    if not per_juri:
        raise OtakGagal('semua juri gagal: ' + ' | '.join(galat), fatal=True, jalur='juri')
    per_juri.sort(key=lambda h: h['otak']['jalur'] or '')
    label = lambda h: '%s/%s' % (h['otak']['jalur'], h['otak']['model'])
    info, curiga = [], []
    kal = muat_kalibrasi()
    for h in per_juri:                         # skala tiap juri diselaraskan dulu (ambang per juri, kalibrasi 11 Nov)
        selaraskan(h, kal)
    auc_juri = {j: (v or {}).get('auc') for j, v in (kal.get('juri') or {}).items()}
    tak_sah = {j for j, a in auc_juri.items() if a is not None and a < kal.get('auc_min', 0)}
    if tak_sah and all(keluarga(h['otak']['jalur']) in tak_sah or h['otak']['jalur'] in tak_sah for h in per_juri):
        tak_sah = set()                    # semua juri tak sah -> tetap dinilai, dengan peringatan
        curiga.append('semua juri di bawah AUC minimum kalibrasi; gerbang memakai semua juri sementara')
    for h in per_juri:
        h['terbalik'] = (h['rho'] is not None and h['rho'] < 0) or h['otak']['jalur'] in tak_sah
        info.append({'juri': label(h), 'palang': h['palang'], 'rho': h['rho'], 'terbalik': h['terbalik']})
        if h['otak']['jalur'] in tak_sah:
            curiga.append('%s: AUC uji niche %s < %s, tidak dipakai' % (label(h), auc_juri.get(h['otak']['jalur']),
                                                                       kal.get('auc_min')))
        elif h['terbalik']:
            curiga.append('%s: urutan skornya terbalik dari angka nyata (rho %s), tidak dipakai' % (label(h), h['rho']))
    # 10 Nov 22.3x: slot post menghasilkan 18 draf dan SEMUANYA "tidak ada juri sah" karena kedua juri kebetulan terbalik pada
    # kalibrasi jalan itu (rho dihitung dari segelintir post nyata, jadi tandanya sering kebetulan). Bila SEMUA juri yang
    # lolos AUC ditandai terbalik oleh rho jalan ini, tandanya tidak bisa dipercaya: pakai mereka semua, beri peringatan.
    calon = [h for h in per_juri if h['otak']['jalur'] not in tak_sah]
    if calon and all(h['terbalik'] for h in calon):
        for h in calon:
            h['terbalik'] = False
        for x in info:
            if x['juri'] in {label(h) for h in calon}:
                x['terbalik'] = False
        curiga.append('semua juri terbalik pada kalibrasi jalan ini (sampel kecil); semuanya tetap dipakai')
    hasil_draf = []
    for i, d in enumerate(draf):
        sah = [h for h in per_juri if not h['terbalik'] and (keluarga(h['otak']['jalur']) != keluarga(d.get('jalur'))
                                                             or h['otak']['jalur'] in JURI_BOLEH_SEKELUARGA)]
        if JURI_UTAMA and any(h['otak']['jalur'] == JURI_UTAMA for h in sah):        # juri utama cukup sendirian (lihat JURI_UTAMA)
            sah = [h for h in sah if h['otak']['jalur'] == JURI_UTAMA]
        if not sah and any(not h['terbalik'] for h in per_juri):     # 17 Des: Vertex habis anggaran -> hanya juri sekeluarga
            sah = [h for h in per_juri if not h['terbalik']]          # penulis tersisa; dinilai dengan catatan, bukan semua gugur
            curiga.append('draf %d dinilai juri sekeluarga penulis (juri lain tidak ada)' % (i + 1))
        x = dict(d)
        x['juri'] = ', '.join(label(h) for h in sah) or None
        # 17 Des: skor SEMUA juri dicatat (juri kedua = pembanding buta untuk audit kecocokan & daya tebak), gerbang tetap juri sah
        x['skor_juri'] = {label(h): h['draf'][i]['skor'] for h in per_juri}
        x['skor'] = _rata([h['draf'][i]['skor'] for h in sah])
        pal = [h['palang'] for h in sah if h['palang'] is not None]
        x['palang'] = round(sum(pal) / len(pal), 1) if pal else None
        if sah:
            x['lolos'], x['gagal'] = lolos(x['skor'], d.get('mode') or 'post', bool(d.get('konteks')), x['palang'], kal)
        else:
            x['lolos'], x['gagal'] = False, ['tidak ada juri sah (sekeluarga penulis atau kalibrasi terbalik)']
        hasil_draf.append(x)
    hasil_nyata = []
    for i, n in enumerate(nyata):
        x = dict(n)
        x['skor'] = _rata([h['nyata'][i]['skor'] for h in per_juri])
        hasil_nyata.append(x)
    return {'draf': hasil_draf, 'nyata': hasil_nyata, 'juri': info, 'curiga': curiga, 'galat': galat,
            'otak': ', '.join(label(h) for h in per_juri)}


def nilai_ulang(panel, draf, nyata=(), konteks=(), contoh=(), kali=2):
    """Nilai lagi draf yang sama `kali` kali, pakai MEDIAN. Uji 24 Nov: 8 post, 4 kali dinilai -> peluang bergeser 1-4 angka dan 4 dari 8
    bisa berbalik di ambang 7 (sejalan handover Sekar 24 Nov: temuan 153/161/166/252). Tidak mengubah lolos/gugur; hanya angkanya.
    Penilaian ulang yang gagal dilewati (angka awal dipakai)."""
    import statistics
    kumpul = [[dict(d.get('skor') or {})] for d in draf]
    for _ in range(kali):
        salin = [{k: v for k, v in d.items() if k not in ('skor', 'skor_juri', 'juri', 'palang', 'lolos', 'gagal')} for d in draf]
        try:
            h = nilai_panel(panel, salin, nyata, konteks, contoh)
        except (OtakGagal, ValueError):
            continue
        for i, x in enumerate(h['draf']):
            if x.get('skor'):
                kumpul[i].append(x['skor'])
    for d, k in zip(draf, kumpul):
        d['peluang_ulang'] = [s.get('peluang') for s in k]
        for nama, v in list((d.get('skor') or {}).items()):
            angka = [s[nama] for s in k if isinstance(s.get(nama), (int, float)) and not isinstance(s.get(nama), bool)]
            if isinstance(v, (int, float)) and not isinstance(v, bool) and angka:
                d['skor'][nama] = round(float(statistics.median(angka)), 1)
    return draf


def nilai_utama(skor):
    return (skor or {}).get('peluang') or 0
