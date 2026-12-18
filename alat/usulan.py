"""Usulan lewat WA sebelum kirim + belajar selera pemilik (perintah pemilik 8 Nov: "mending tanya dulu ga sih sblm post
tapi kalo ga ada jawaban baru pilih rekomendasi sambil belajar milih").

Alur:
1. otomat.slot / otomat.nimbrung tidak langsung mengirim: draf lolos teratas (maks 3) jadi USULAN -> kartu WA lewat
   saluran threads (alat/kabar.py) berisi pilihan bernomor + 1 rekomendasi + batas waktu.
2. Pemilik membalas: "1"/"2"/"3", "kirim" (= rekomendasi), atau "tolak". Jawaban dicatat (kabar.terima -> jawab()).
3. `otomat putus` (timer tiap 2 mnt) mengirim pilihan pemilik; bila batas waktu lewat tanpa jawaban -> kirim rekomendasi.
4. Belajar: tiap keputusan pemilik (pilih / tolak) disimpan. contoh_selera() memberi contoh yang dipilih & ditolak ke brief
   penulis. rekomendasi() TIDAK lagi meniru selera lewat model (pemilik 11 Nov: "rekomendasinya gunakan berdasarkan data
   saja"): yang direkomendasikan = skor_data() tertinggi.
"""
import json
import re

from alat import kirim, waktu

BATAS_MENIT = {'post': 15, 'nimbrung': 10, 'kutip': 15}
# Gerbang Kirana hanya meneruskan chat biasa ke mesin ini bila chat sedang di saluran threads. 10 Nov 09.34 jawaban "1"
# pemilik masuk ke saluran produksi (dijawab otak Kirana), tidak pernah sampai ke sini. Membalas (reply) bubble kartu
# selalu kembali ke saluran threads, apa pun saluran chat yang sedang aktif.
CARA_JAWAB = 'cara jawab: GESER/BALAS pesan ini lalu ketik angkanya (atau ketik /threads sekali, baru angkanya).'
TENGGANG_DETIK = 60            # jawaban di menit yang tertulis di kartu tetap dihitung (8 Nov: '1' tiba 15.06 tepat)
TELAT_MENIT = 30               # jawaban telat untuk usulan otomatis <= 30 mnt terakhir tetap dicatat sebagai selera
MAKS_OPSI = 3
CATATAN_POLITIK = 'politik tanpa jawaban'     # usulan politik/aksi yang kedaluwarsa karena pemilik diam
CATATAN_RAGU = 'ragu tanpa jawaban'           # usulan post yang kedaluwarsa karena rekomendasinya ragu (pemilik 21 Nov)
PELUANG_MIN_DIAM_POST = 7.0                   # post terkirim tanpa jawaban hanya bila peluang rekomendasi >= ini
MAKS_TEKS_CONTOH = 500         # dulu 200: ujung draf (gong/punchline) terpotong, padahal itu yang dinilai pemilik


def _opsi_dari_draf(lolos):
    """Maks MAKS_OPSI draf teratas. Bila semuanya bertema politik/aksi padahal ada draf lolos yang bukan, pilihan terakhir
    diganti draf non-politik terbaik, supaya selalu ada yang bisa terkirim saat pemilik tidak menjawab (12 Nov)."""
    pilih = list(lolos[:MAKS_OPSI])
    if pilih and all(d.get('politik') for d in pilih):
        lain = [d for d in lolos[MAKS_OPSI:] if not d.get('politik')]
        if lain:
            pilih[-1] = lain[0]
    hasil = []
    for d in pilih:
        s = d.get('skor') or {}
        hasil.append({'teks': d['teks'], 'peluang': s.get('peluang'), 'arousal': s.get('arousal'), 'cringe': s.get('cringe'), 'jangkar': d.get('jangkar') or 0,
                      'janji': s.get('janji'), 'politik': bool(d.get('politik')), 'cadangan': bool(d.get('cadangan')),
                      'penulis': d.get('penulis'), 'topik': d.get('topik'), 'draf_slot': d.get('_label')})
    return hasil


def draf_id(conn, teks):
    """id baris `draf` untuk teks ini (terbaru). Tanpa ini post yang lewat usulan tidak tersambung ke skor juri &
    penulisnya (8-10 Nov: 14 dari 14 post `draf_id` kosong), jadi hasil nyata tidak bisa dibandingkan dengan skor."""
    r = conn.execute('SELECT id FROM draf WHERE teks = ? ORDER BY id DESC LIMIT 1', (teks,)).fetchone()
    return r['id'] if r else None


def riwayat(conn, n=12, jenis=None):
    """Keputusan PEMILIK terakhir (bukan otomatis): [{'jenis', 'opsi', 'dipilih'}] (dipilih 0 = tolak semua).
    `jenis` = hanya 'post' atau 'nimbrung': selera memilih balasan pendek tidak dipakai untuk memilih post, dan sebaliknya."""
    baris = conn.execute("SELECT jenis, opsi, COALESCE(pilihan_pemilik, dipilih) AS p FROM usulan "
                         "WHERE sumber IN ('pemilik', 'pemilik_telat') AND COALESCE(pilihan_pemilik, dipilih) IS NOT NULL "
                         'AND (? IS NULL OR jenis = ?) ORDER BY id DESC LIMIT ?', (jenis, jenis, n)).fetchall()
    return [{'jenis': b['jenis'], 'opsi': json.loads(b['opsi']), 'dipilih': b['p']} for b in baris]


def contoh_selera(conn, jenis=None, n=4):
    """Teks contoh untuk brief penulis: yang dipilih pemilik (✓) dan yang ditolaknya (✗)."""
    pilih, tolak = [], []
    for r in riwayat(conn, 20, jenis):
        for i, o in enumerate(r['opsi'], 1):
            if r['dipilih'] == i:
                pilih.append(o['teks'])
            elif r['dipilih'] == 0:               # '✗' hanya bila pemilik menolak SEMUA. Opsi yang kalah dari pilihannya
                tolak.append(o['teks'])           # bukan contoh buruk (dulu ikut dicap ditolak -> penulis salah belajar)
    from alat import rasa
    suka, buruk = rasa.contoh(conn, jenis)
    pilih, tolak = suka + pilih, buruk + tolak     # 26 Nov: rasa pemilik (cringe/aneh/oke) didahulukan
    if not pilih and not tolak:
        return ''
    baris = ['✓ dipilih pemilik: "%s"' % t.replace('\n', ' / ')[:MAKS_TEKS_CONTOH] for t in pilih[:n]]
    baris += ['✗ ditolak pemilik: "%s"' % t.replace('\n', ' / ')[:MAKS_TEKS_CONTOH] for t in tolak[:n]]
    return '\n'.join(baris)


def skor_data(o):
    """Urutan pilihan berbasis data pasar. Uji 11 Nov pada 68 post niche berlabel menang/kalah (benchmark juri):
    peluang + arousal memisahkan pemenang paling baik di ketiga juri (AUC 0,73-0,75; peluang saja 0,72), sedangkan rumus
    lama peluang - 0,5 x cringe paling buruk (0,64-0,66). Cringe tetap menggerbang di juri.lolos, tidak ikut mengurutkan."""
    # 24 Nov (arah Wane + pemilik "ikuti arah yg dilakukan wane"): draf yang tren-nya punya >= 3 post >= 1.000 suka didahulukan +1 (juri bergeser 1-4
    # angka pada teks yang sama, jadi +1 hanya memenangkan draf yang setara). Bukan syarat: gerbang Sekar baru mulai 25 Nov, belum ada hasilnya.
    return (o.get('peluang') or 0) + (o.get('arousal') or 0) + (1 if (o.get('jangkar') or 0) >= 3 else 0)


# Kaizen 3 Des: baris pertama berisi PENDIRIAN (sikap soal hak/kewajiban/kewajaran) vs dibuka adegan. Post nicho 13 Nov-3 Des:
# dibuka pendirian median 191 views (n 12; termasuk 9,5 rb "berhak dapet kabar" & 4,2 rb "sekarang ngeri"), dibuka adegan 97 (n 17).
# 12-03 siang & malam draf pendirian SERI dengan draf adegan, yang terkirim adegan (65 & 31 views). Kutipan dialog tidak dihitung.
PENDIRIAN = re.compile(r'\b(?:harusnya|seharusnya|mestinya|semestinya|berhak|hak|wajib|jangan|gak ngotak|nggak ngotak)\b|'
                       r'\b(?:gak|nggak|ga|tidak) (?:pantes|pantas|boleh|wajar)\b|\blebih (?:kasar|parah|jahat) dari(?:pada)?\b|'
                       r'\bkalau\b.*\bjuga bisa\b|\bsekarang (?:makin |udah )?(?:ngeri|kejam|parah)\b', re.I)


def berpendirian(teks):
    """True bila baris pertama teks menyatakan sikap (bukan adegan). Isi kutipan "..." diabaikan."""
    baris = (teks or '').strip().split('\n')[0]
    return bool(PENDIRIAN.search(re.sub(r'["“][^"”]*["”]', '', baris)))


def _bonus_pendirian(o, jenis):
    """+1 (setara jangkar) untuk POST berpendirian yang tetap bisa terkirim saat pemilik diam (peluang >= 7), supaya bonus tidak
    pernah memindahkan rekomendasi ke draf 'ragu' dan mengosongkan slot. Nimbrung tidak dinilai (balasan bukan post berdiri sendiri)."""
    if jenis not in ('post', 'kutip') or (o.get('peluang') or 0) < PELUANG_MIN_DIAM_POST:
        return 0
    return 1 if berpendirian(o.get('teks')) else 0


# Kaizen 16 Des: topik post yang terbukti menang DI AKUN INI ikut memecah skor seri. Post nicho matang (>= 24 jam) 15 Nov-15 Des:
# topik Loker median 221 views (n 18) dan memuat keempat post >= 1.800 views (1,8 rb; 4,2 rb; 9,5 rb; 14,4 rb). Semua topik
# lain median ±80 (n 48), tanpa satu pun breakout. 16 Des 13:00 draf Loker & draf cuti hangus sama-sama 7/8, bonus pendirian
# memenangkan draf cuti (16 views di 8,5 jam). Topiknya dihitung dari data, bukan ditulis mati: kalau Loker berhenti menang,
# bonus ikut hilang. Seperti bonus pendirian, hanya untuk post yang tetap bisa terkirim saat pemilik diam (peluang >= 7).
TOPIK_MIN_N = 5           # post matang minimal per topik DAN untuk pembandingnya
TOPIK_KALI = 1.5          # median topik >= 1,5 x median post lain
TOPIK_MATANG_MENIT = 24 * 60


def _median(x):
    x = sorted(x)
    n = len(x)
    return (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2) if n else 0


def topik_unggul(conn):
    """-> {'topik', 'median', 'n', 'median_lain', 'n_lain'} untuk topik post akun ini yang median views-nya >= TOPIK_KALI x
    median post lain (masing-masing >= TOPIK_MIN_N post matang), atau None. Post tanpa topik masuk 'post lain'."""
    if conn is None:
        return None
    per, nama = {}, {}
    try:
        baris = conn.execute(
            "SELECT p.tag AS tag, MAX(a.views) AS v FROM post p JOIN angka a ON a.post_id = p.id "
            "WHERE p.jenis = 'post' AND p.status != 'hapus' GROUP BY p.id "
            'HAVING MAX(a.umur_menit) >= ? AND MAX(a.views) IS NOT NULL', (TOPIK_MATANG_MENIT,)).fetchall()
    except Exception:
        return None
    for r in baris:
        per.setdefault((r['tag'] or '').strip().lower(), []).append(r['v'])
        nama.setdefault((r['tag'] or '').strip().lower(), (r['tag'] or '').strip())
    terbaik = None
    for t, v in per.items():
        lain = [x for k, xs in per.items() if k != t for x in xs]
        if not t or len(v) < TOPIK_MIN_N or len(lain) < TOPIK_MIN_N:
            continue
        m, ml = _median(v), _median(lain)
        if m >= TOPIK_KALI * max(ml, 1) and (terbaik is None or m > terbaik['median']):
            terbaik = {'topik': t, 'nama': nama[t], 'median': m, 'n': len(v), 'median_lain': ml, 'n_lain': len(lain)}
    return terbaik


def _bonus_topik(o, jenis, unggul):
    if not unggul or jenis not in ('post', 'kutip') or (o.get('peluang') or 0) < PELUANG_MIN_DIAM_POST:
        return 0
    return 1 if (o.get('topik') or '').strip().lower() == unggul['topik'] else 0


def rekomendasi(conn, opsi, otak=None, jenis=None):
    """-> (nomor 1.., alasan). Data saja (pemilik 11 Nov): skor_data() tertinggi; seri -> urutan juri (yang lebih atas).
    Tiruan selera lewat model dibuang: pada 6 keputusan pemilik yang punya >= 2 pilihan, tiruan selera cocok 3 kali,
    skor peluang juri cocok 5 kali. `otak` tidak dipakai lagi (dipertahankan supaya pemanggil lama tidak berubah).
    Nomor 0 = tidak ada yang dikirim otomatis (semua pilihan post berjanji tawa)."""
    # draf bercanda tidak dikirim otomatis hanya untuk POST (pemilik 8 Nov; di uji pasar janji tawa menang 33%); BALASAN
    # boleh bercanda mengikuti nada TS (pemilik 10 Nov malam), jadi untuk nimbrung semua opsi layak direkomendasikan
    layak = [i for i in range(len(opsi)) if jenis == 'nimbrung' or (opsi[i].get('janji') or '').lower() != 'tawa']
    if not layak:
        return 0, 'semua pilihan bernada bercanda; tidak kukirim kecuali kamu memilih'
    # seri -> peluang lebih tinggi dulu (ragu_post menahan peluang < 7), baru urutan juri
    unggul = topik_unggul(conn) if jenis in ('post', 'kutip') else None
    i = max(layak, key=lambda i: (skor_data(opsi[i]) + _bonus_pendirian(opsi[i], jenis) + _bonus_topik(opsi[i], jenis, unggul),
                                  _bonus_topik(opsi[i], jenis, unggul), opsi[i].get('peluang') or 0, -i))
    o = opsi[i]
    if o.get('arousal') is None:
        return i + 1, 'data: peluang juri tertinggi (%s)' % o.get('peluang')
    tambah = (' + topik %s (median akun ini %s views, n %d; post lain %s, n %d)' % (
        o.get('topik'), round(unggul['median']), unggul['n'], round(unggul['median_lain']), unggul['n_lain'])
        if _bonus_topik(o, jenis, unggul) else '')
    return i + 1, 'data: peluang %s + arousal %s = tertinggi%s' % (o.get('peluang'), o.get('arousal'), tambah)


def ragu_post(opsi, nomor, peluang_min=PELUANG_MIN_DIAM_POST):
    """Alasan rekomendasi POST tidak boleh terkirim saat pemilik diam, atau None. Pemilik 21 Nov ("yang disarankan opsi
    satu, yang di-post opsi dua, nilainya cuma 6, kenapa di-post?" / "kalau ragu mending stop ga sih"): saat diam, post
    hanya terkirim bila rekomendasi mesin sendiri bukan politik/aksi DAN peluangnya >= peluang_min. Pengganti tidak dicari.
    Data 13-21 Nov: post peluang 6 median ±40 views (n=6), peluang 7 median 126 (n=7)."""
    if not nomor:
        return 'tidak ada rekomendasi'
    o = opsi[nomor - 1]
    if o.get('cadangan'):
        return 'draf cadangan, kalah di juri; hanya terkirim kalau kamu pilih'
    if o.get('politik'):
        return 'rekomendasinya politik/aksi, hanya terkirim kalau kamu pilih'
    try:
        p = float(o.get('peluang'))
    except (TypeError, ValueError):
        p = 0.0
    if p < peluang_min:
        return 'ragu: skor rekomendasi %s < %s' % (o.get('peluang'), peluang_min)
    return None


def pilihan_diam(opsi, nomor, jenis=None, peluang_min=PELUANG_MIN_DIAM_POST):
    """Nomor yang terkirim bila pemilik DIAM (0 = tidak ada yang dikirim).
    - post/kutip (pemilik 21 Nov, "kalau ragu mending stop"): hanya rekomendasi yang tidak ragu (lihat ragu_post).
    - nimbrung (pemilik 12 Nov, "kalau tidak dikirim ganti post lain kan?"): pilihan bertema politik/aksi hanya terkirim
      bila pemilik memilihnya; bila rekomendasinya politik, yang terkirim = pilihan NON-politik dengan skor data tertinggi."""
    if jenis in ('post', 'kutip'):
        return 0 if ragu_post(opsi, nomor, peluang_min) else nomor
    if not nomor or not opsi[nomor - 1].get('politik'):
        return nomor
    layak = [i for i in range(len(opsi)) if not opsi[i].get('politik')
             and (jenis == 'nimbrung' or (opsi[i].get('janji') or '').lower() != 'tawa')]
    return max(layak, key=lambda i: (skor_data(opsi[i]), -i)) + 1 if layak else 0


def kartu(u):
    jenis = {'post': 'POST', 'kutip': 'KUTIPAN (quote: post kita membawa post di bawah ini)'}.get(u['jenis'], 'NIMBRUNG')
    jam = waktu.urai(u['batas']).strftime('%H.%M')
    diam = u['rekomendasi'] if u.get('diam') is None else u['diam']
    kepala = ['USULAN %s%s · balas 1/2/3, "kirim" (= no. %s), atau "tolak". Diam sampai %s = %s.' % (
        jenis, ' slot %s' % u['slot'] if u.get('slot') else '', u['rekomendasi'] or '-', jam,
        'aku kirim no. %s' % diam if diam and diam == u['rekomendasi'] else
        ('aku kirim no. %s (yang bukan politik/aksi); no. %s hanya terkirim kalau kamu pilih' % (diam, u['rekomendasi'])
         if diam else 'TIDAK ada yang dikirim (%s)' % (
             ragu_post(u['opsi'], u['rekomendasi'], u.get('batas_skor') or PELUANG_MIN_DIAM_POST)
             if u['jenis'] in ('post', 'kutip')
             else 'pilihannya politik/aksi, hanya terkirim kalau kamu pilih')))]
    if u.get('ts_url'):
        # post bervideo/berfoto: tunjukkan juga apa yang DILIHAT mesin, supaya pemilik bisa menilai nyambung atau tidak
        # dan konteks obrolannya menurut balasan teratas (10 Nov: pemilik menolak karena tidak yakin konteksnya)
        asli, *tanda = (u.get('ts_teks') or '').split('\n[')
        baris = '%s: %s\n"%s"' % ('mengutip' if u['jenis'] == 'kutip' else 'balas ke', u['ts_url'],
                                  asli[:160].replace('\n', ' / '))
        for t in tanda:
            t = t.strip().rstrip(']')
            if t.startswith('yang terlihat di '):
                baris += '\n👁 ' + t[:420]
            elif t.startswith('konteks obrolan'):
                baris += '\n🧭 ' + t.split(': ', 1)[-1][:300]
        kepala.append(baris)
    if not u['rekomendasi']:
        kepala[0] = ('USULAN %s · balas 1/2/3 atau "tolak". Semua pilihan bernada bercanda, jadi bila '
                     'diam sampai %s TIDAK ada yang dikirim.' % (jenis, jam))
    for i, o in enumerate(u['opsi'], 1):
        kepala.append('%d) [peluang %s%s · %s%s%s]\n%s' % (
            i, o.get('peluang'), ' · arousal %s' % o['arousal'] if o.get('arousal') is not None else '', o.get('janji') or '-',
            ' · topik %s' % o['topik'] if o.get('topik') else '', ' · ⚠ politik/aksi' if o.get('politik') else '', o['teks']))
    if u['rekomendasi']:
        kepala.append('⭐ rekomendasi %s: %s' % (u['rekomendasi'], u['alasan']))
    kepala.append(CARA_JAWAB)
    return '\n\n'.join(kepala)


def buat(conn, jenis, lolos, slot=None, ts_url=None, ts_teks=None, sekarang=None, otak=None, kartu_wa=True):
    """Simpan usulan + kirim kartu WA. -> id usulan."""
    from alat import kabar
    sekarang = sekarang or waktu.sekarang()
    opsi = _opsi_dari_draf(lolos)
    nomor, alasan = rekomendasi(conn, opsi, otak, jenis)
    from alat import ambang                       # ambang skor saat diam menyesuaikan data (kaizen angka, 21 Nov)
    batas_skor = ambang.berlaku(conn)
    diam = pilihan_diam(opsi, nomor, jenis, batas_skor)
    t = sekarang.timestamp() + BATAS_MENIT[jenis] * 60
    batas = waktu.iso(sekarang.__class__.fromtimestamp(t - t % 60 + 60, sekarang.tzinfo))   # dibulatkan ke menit berikut
    conn.execute("UPDATE usulan SET status = 'diganti' WHERE status = 'menunggu' AND jenis = ?", (jenis,))
    cur = conn.execute("INSERT INTO usulan (dibuat, jenis, slot, ts_url, ts_teks, opsi, rekomendasi, alasan, batas, status, "
                       "diam) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'menunggu', ?)",
                       (waktu.iso(sekarang), jenis, slot, ts_url, (ts_teks or '')[:1000],
                        json.dumps(opsi, ensure_ascii=False), nomor, alasan, batas, diam))
    conn.commit()
    u = dict(jenis=jenis, slot=slot, ts_url=ts_url, ts_teks=ts_teks, opsi=opsi, rekomendasi=nomor, alasan=alasan, batas=batas,
             diam=diam, batas_skor=batas_skor)
    if kartu_wa:
        kabar.kabarkan(conn, kartu(u))
    return cur.lastrowid


def kirim_langsung(conn, uid, sekarang=None, kirim_fn=None):
    """Balasan otomatis (pemilik 12 Nov: "kalau jawab auto aja, ga perlu nunggu aku"): usulan ini diputus SEKARANG seperti
    usulan yang tidak dijawab (pilihan `diam`: skor data tertinggi yang bukan politik/aksi; tidak ada -> tidak dikirim).
    Usulan lain yang masih menunggu pemilik tidak tersentuh. -> status ('dikirim'|'tertahan'|'gagal'|'kedaluwarsa'|None)."""
    sekarang = sekarang or waktu.sekarang()
    lampau = sekarang.__class__.fromtimestamp(sekarang.timestamp() - TENGGANG_DETIK - 60, sekarang.tzinfo)
    conn.execute("UPDATE usulan SET batas = ? WHERE id = ? AND status = 'menunggu'", (waktu.iso(lampau), uid))
    conn.commit()
    return dict(putus(conn, sekarang, kirim_fn=kirim_fn)).get(uid)


POLA_NOMOR = re.compile(r'^\s*(?:no\.?\s*|nomor\s*|pilih\s*)?([1-9])\s*$', re.I)
POLA_TOLAK = re.compile(r'^\s*(tolak|jangan|skip|ga|gak|nggak|enggak|batal|no)\b', re.I)
POLA_KIRIM = re.compile(r'^\s*(kirim|ok|oke|gas|setuju|ya|iya)\s*$', re.I)


def jawab(conn, teks):
    """Jawaban pemilik untuk usulan yang masih menunggu. -> teks balasan, atau None bila bukan jawaban usulan."""
    u = conn.execute("SELECT * FROM usulan WHERE status = 'menunggu' ORDER BY id DESC LIMIT 1").fetchone()
    if not u:
        return jawab_telat(conn, teks)
    n_opsi = len(json.loads(u['opsi']))
    m = POLA_NOMOR.match(teks or '')
    if m and 1 <= int(m.group(1)) <= n_opsi:
        pilih, kabar_teks = int(m.group(1)), 'oke, no. %s dikirim sebentar lagi.' % m.group(1)
    elif POLA_KIRIM.match(teks or '') and u['rekomendasi']:
        pilih, kabar_teks = u['rekomendasi'], 'oke, rekomendasi no. %s dikirim sebentar lagi.' % u['rekomendasi']
    elif POLA_TOLAK.match(teks or ''):
        pilih, kabar_teks = 0, 'oke, usulan ini tidak dikirim. kucatat sebagai contoh yang kamu tolak.'
    else:
        return None
    conn.execute("UPDATE usulan SET dipilih = ?, pilihan_pemilik = ?, sumber = 'pemilik', dijawab = ?, status = ? "
                 'WHERE id = ?', (pilih, pilih, waktu.iso(waktu.sekarang()), 'disetujui' if pilih else 'ditolak', u['id']))
    conn.commit()
    return kabar_teks


def jawab_telat(conn, teks):
    """Jawaban (1/2/3/kirim/tolak) setelah usulan diputus otomatis: tidak mengubah kiriman, tapi dicatat sebagai selera."""
    m, tolak = POLA_NOMOR.match(teks or ''), POLA_TOLAK.match(teks or '')
    if not m and not tolak:
        return None
    u = conn.execute("SELECT * FROM usulan WHERE sumber = 'otomatis' ORDER BY id DESC LIMIT 1").fetchone()
    if not u or (waktu.sekarang() - waktu.urai(u['batas'])).total_seconds() > TELAT_MENIT * 60:
        return 'tidak ada usulan yang sedang menunggu jawaban.'
    pilih = int(m.group(1)) if m else 0
    conn.execute("UPDATE usulan SET sumber = 'pemilik_telat', pilihan_pemilik = ?, dijawab = ? WHERE id = ?",
                 (pilih, waktu.iso(waktu.sekarang()), u['id']))
    conn.commit()
    terkirim = 'no. %s sudah terkirim otomatis' % u['dipilih'] if u['dipilih'] else 'tidak ada yang dikirim'
    return ('jawabanmu telat sedikit: %s saat batas %s. pilihanmu (%s) tetap kucatat untuk belajar seleramu.'
            % (terkirim, waktu.urai(u['batas']).strftime('%H.%M'), pilih or 'tolak'))


def putus(conn, sekarang=None, kirim_fn=None):
    """Kirim usulan yang sudah dijawab pemilik, atau yang lewat batas (pakai rekomendasi). -> [ringkasan]"""
    from alat import kabar
    sekarang = sekarang or waktu.sekarang()
    kirim_fn = kirim_fn or kirim.kirim
    hasil = []
    for u in conn.execute("SELECT * FROM usulan WHERE status IN ('menunggu', 'disetujui') ORDER BY id").fetchall():
        if u['status'] == 'menunggu':
            if (sekarang - waktu.urai(u['batas'])).total_seconds() < TENGGANG_DETIK:
                continue
            diam = u['rekomendasi'] if u['diam'] is None else u['diam']        # baris lama (tanpa kolom diam) = rekomendasi
            if not diam:
                opsi_u = json.loads(u['opsi'])
                from alat import ambang
                ragu = ragu_post(opsi_u, u['rekomendasi'], ambang.berlaku(conn)) if u['jenis'] in ('post', 'kutip') else None
                politik = bool(u['rekomendasi']) and bool(opsi_u[u['rekomendasi'] - 1].get('politik'))
                conn.execute("UPDATE usulan SET status = 'kedaluwarsa', sumber = 'otomatis', dipilih = 0, catatan = ? "
                             'WHERE id = ?', (CATATAN_POLITIK if politik else (CATATAN_RAGU if ragu else None), u['id']))
                conn.commit()
                kabar.kabarkan(conn, 'usulan %s tidak dijawab; tidak ada yang dikirim%s.' % (
                    u['jenis'], ' (%s)' % ragu if ragu else
                    (' (pilihannya politik/aksi; jalan berikutnya mencari yang bukan politik)' if politik else '')))
                hasil.append((u['id'], 'kedaluwarsa'))
                continue
            conn.execute("UPDATE usulan SET dipilih = ?, sumber = 'otomatis', status = 'disetujui' WHERE id = ?",
                         (diam, u['id']))
            conn.commit()
            u = conn.execute('SELECT * FROM usulan WHERE id = ?', (u['id'],)).fetchone()
        o = json.loads(u['opsi'])[u['dipilih'] - 1]
        k = kirim_fn(conn, u['jenis'], o['teks'], target_url=u['ts_url'], slot=u['slot'], penulis=o.get('penulis'),
                     topik=o.get('topik'), draf_id=draf_id(conn, o['teks']))
        status = 'dikirim' if k.get('status') == 'terkirim' else ('tertahan' if k.get('status') == 'ditahan' else 'gagal')
        conn.execute('UPDATE usulan SET status = ?, post_id = ?, catatan = ? WHERE id = ?',
                     (status, k.get('id'), k.get('alasan'), u['id']))
        conn.commit()
        # 28 Nov (pemilik "jangan link dong yg dikirim post nya"): selalu teks kirimannya, tanpa tautan (bisa di-reply untuk dinilai)
        ke = re.search(r'/@([\w.]+)/', u['ts_url'] or '')
        kabar.kabarkan(conn, '%s no. %s %s (%s)%s\n"%s"%s' % (
            u['jenis'], u['dipilih'], {'dikirim': 'TERKIRIM', 'tertahan': 'TERTAHAN', 'gagal': 'GAGAL'}[status],
            'pilihanmu' if u['sumber'] == 'pemilik' else 'otomatis, tanpa jawaban',
            ': %s' % k.get('alasan') if status != 'dikirim' else '', o['teks'][:400], '\nke: @%s' % ke.group(1) if ke else ''))
        hasil.append((u['id'], status))
    return hasil
