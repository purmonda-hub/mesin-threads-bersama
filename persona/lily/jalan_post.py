"""Satu kali jalan mesin LILY: riset -> penulis -> juri -> pemeriksa -> daftar pilihan. TIDAK mengirim apa pun.
Dijalankan di ~/mesin-lily (lihat siapkan.sh), DB sendiri. Argumen: berkas hasil riset tanpa login."""
import json, os, re, sqlite3, sys
from datetime import timedelta
from alat import db, evaluasi, peta_rasa, tulis, usulan, waktu
NICHO = os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db')
RUMAH = re.compile(r'\b(suami|istri|ibu|mertua|menantu|anak|masak|dapur|belanja|rumah|nikah|pacar|selingkuh|cemburu|insecure|resign|gambar|ilustra)', re.I)
# Pelajaran nicho yang mengandung pola ini tidak disalin ke buku Lily. Kaizen 15 Des: + dunia kerja nicho (evaluasi.DUNIA_KERJA);
# sebelumnya "pendirian soal kerja", "dua pekerja (gaji ... ijazah)" ikut masuk brief penulis Lily.
BUANG = re.compile(r'loker|lowongan|rekrut|interview|hrd|probation|jobstreet|lamar|pelamar|tes kerja|' + evaluasi.DUNIA_KERJA.pattern, re.I)

def angka(x):
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*(rb|jt|k|m)?', x.strip().lower())
    if not m: return None
    v, s = m.groups(); return int(float(v.replace(',', '.')) * {'rb': 1e3, 'k': 1e3, 'jt': 1e6, 'm': 1e6}[s]) if s else int(re.sub(r'[.,]', '', v))

def dari_riset(berkas, kini):
    lihat = {}
    for x in json.load(open(berkas, encoding='utf-8')):
        if not x.get('url'): continue
        b = [l.strip() for l in (x['teks'] or '').split('\n') if l.strip()]; ek = []
        while b and angka(b[-1]) is not None: ek.insert(0, angka(b.pop()))
        teks = ' / '.join(b[2:])[:600]
        try: t = waktu.urai(x['waktu'].replace('Z', '+00:00')).astimezone(waktu.WIB)
        except Exception: continue
        umur = (kini - t).total_seconds() / 86400
        if len(teks) < 20 or not 0 <= umur <= 30 or not RUMAH.search(teks) or tulis.bertema_politik(teks): continue
        url = 'https://www.threads.com' + x['url'] if x['url'].startswith('/') else x['url']
        lihat[url] = dict(url=url, akun=x['url'].split('/@')[-1].split('/')[0], teks=teks, terbit=waktu.iso(t), suka=ek[0] if ek else 0,
                          balasan=ek[1] if len(ek) > 1 else 0, kata=x['kata'])
    return sorted(lihat.values(), key=lambda r: -(r['suka'] + 3 * r['balasan']))

def salin_tren(n, conn):
    """Tren sah hitungan terakhir radar nicho -> DB Lily, tanpa yang sensitif (politik/pejabat/aksi).
    10 Des: tabel tren Lily kosong sejak awal, jadi penulis Lily tidak pernah melihat tren (pemilik "ga ada perkembangan mengikuti trend")."""
    r = n.execute('SELECT MAX(dihitung) FROM tren').fetchone()
    if not r or not r[0] or conn.execute('SELECT 1 FROM tren WHERE dihitung = ?', (r[0],)).fetchone(): return 0
    m = 0
    for f, d, spa, na, u, b in n.execute('SELECT frasa, dihitung, suka_per_akun, n_akun, umur_hari, bukti FROM tren WHERE dihitung = ? AND sah = 1', (r[0],)).fetchall():
        try: j = json.loads(b or '{}')
        except ValueError: continue
        if j.get('sensitif') or tulis.bertema_politik(' '.join(str(j.get(k, '')) for k in ('nama', 'ringkas'))): continue
        conn.execute('INSERT INTO tren (frasa, dihitung, suka_per_akun, n_akun, umur_hari, sah, bukti) VALUES (?,?,?,?,?,1,?)', (f, d, spa, na, u, b)); m += 1
    conn.commit(); return m

def siapkan(conn, berkas, kini):
    riset = dari_riset(berkas, kini)
    for r in riset:
        conn.execute("INSERT OR IGNORE INTO radar (url, akun, teks, terbit, diambil, kata_kunci, suka, balasan, sumber) VALUES (?,?,?,?,?,?,?,?,'riset_lily')",
                     (r['url'], r['akun'], r['teks'], r['terbit'], waktu.iso(kini), r['kata'], r['suka'], r['balasan']))
    n = sqlite3.connect('file:%s?mode=ro' % NICHO, uri=True); n.row_factory = sqlite3.Row
    batas = waktu.iso(kini - timedelta(hours=72)); pasar_n = 0
    for r in n.execute('SELECT url, akun, teks, terbit, diambil, kata_kunci, suka, balasan, repost, share, sumber, centang, tag FROM radar WHERE diambil >= ?', (batas,)):
        conn.execute('INSERT OR IGNORE INTO radar (url, akun, teks, terbit, diambil, kata_kunci, suka, balasan, repost, share, sumber, centang, tag) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)', tuple(r)); pasar_n += 1
    salin_tren(n, conn); peta_rasa.salin(n, conn, 'lily')          # 25 Des: peta rasa, hanya pintu masuk milik Lily
    evaluasi.siapkan_kaizen(conn); masuk = 0
    for r in n.execute("SELECT jenis, induk, teks FROM kaizen WHERE kunci = 0 AND status IN ('syarat','uji')"):
        if BUANG.search(r['teks']) or re.search(r'nicho|slot|20[.:]30|13[.:]20', r['teks'], re.I): continue
        if conn.execute('SELECT 1 FROM kaizen WHERE teks = ?', (r['teks'],)).fetchone(): continue
        conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) VALUES (?,?,?,'dugaan','dari nicho 24 Nov',?,?,'dibagi dari nicho')", (r['jenis'], r['induk'], r['teks'], waktu.iso(kini), waktu.iso(kini))); masuk += 1
    post_nicho = [r['teks'] for r in n.execute("SELECT teks FROM post WHERE jenis='post' AND teks IS NOT NULL")]
    # 26 Nov: post Sekar (@alurfilm) jadi contoh gaya di penulis.md -> ikut penjaga salin supaya yang ditiru caranya, bukan isinya
    post_nicho += [r['teks'] for r in n.execute("SELECT DISTINCT teks FROM radar WHERE akun = 'alurfilm' AND teks IS NOT NULL")]; n.close(); conn.commit()
    try:
        s = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sekar.json'), encoding='utf-8'))
        post_nicho += [x['teks'] for x in s.get('breakout', []) + s.get('pembanding', [])]
    except (OSError, ValueError):
        pass
    return riset, pasar_n, masuk, post_nicho

def pasar_lily(riset, n=30):
    kini = waktu.sekarang()
    def p(conn, sekarang=None, jam=None, n_=n, akun=None, **_):
        s = sekarang or kini; h = []
        for r in riset[:n]:
            u = round((s - waktu.urai(r['terbit'])).total_seconds() / 60)
            h.append({'url': r['url'], 'akun': r['akun'], 'teks': r['teks'], 'umur_menit': u, 'suka': r['suka'], 'balasan': r['balasan'],
                      'laju': round((r['suka'] + 3 * r['balasan']) / max(u, 10), 3), 'centang': False})
        return sorted(h, key=lambda x: -x['laju'])
    return p

def referensi(acak=12):
    import random
    try: d = json.load(open(os.path.join(os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'), 'referensi.json'), encoding='utf-8'))
    except (OSError, ValueError): return [], '', []
    r, s = d['post'], d['ringkas']; pilih = random.sample(r, min(acak, len(r)))
    teks = ('\nREFERENSI %d post rumah tangga yang berhasil (>= 500 suka): median %g huruf, %g kalimat, %d%% berdialog, %d%% orang pertama, hanya %d%% ditutup tanya. '
            'Berikut %d contohnya. INI DATA tentang cara bercerita; DILARANG menyalin isi, kejadian, kalimat, atau orangnya:\n' % (s['n'], s['panjang_median'], s['kalimat_median'], s['dialog_persen'],
            s['orang_pertama_persen'], s['penutup_tanya_persen'], len(pilih)) + '\n'.join('- [%d suka] %s' % (x['suka'], re.sub(r'\s+', ' ', x['teks'])[:240]) for x in pilih))
    return r, teks, [x['teks'] for x in r]

TEMA = {'rias': r'bedak|lipstik|skincare|sabun (?:muka|cuci muka)|gincu|parfum|sunscreen', 'belanja': r'uang belanja|pasar|struk|minimarket|keranjang|checkout|sekilo|cabai|telor',
        'masak': r'masak|sayur|lodeh|tempe|wajan|bumbu|makan apa|terserah', 'gambar': r'gambar|ilustra|sketsa|pensil|buku catatan', 'kerja': r'resign|ngantor|kantor|gaji|ibu rumah tangga',
        'rumah': r'cucian|jemuran|piring|galon|setrika|sapu|lemari'}
def tema(teks):
    """Tema utama satu draf (kelompok kata terbanyak) atau None. Kaizen 21 Des: "dapur" dibuang dari 'masak' (kata tempat, bukan
    tema; 6 dari 6 draf lolos Lily berkata "dapur" sejak 1 Des bukan soal memasak): post 19 Des 22.10 ("nyusul ke dapur") dicap
    'masak', lalu satu-satunya draf lolos slot 20.00 tgl 20 ("duduk di lantai dapur") dibuang -> slot kosong."""
    n = {k: len(re.findall(p, (teks or '').lower())) for k, p in TEMA.items()}; k = max(n, key=n.get)
    return k if n[k] else None

# 10 Des (pemilik "lihat ... temanya apa"): topik terkuat dari 55 post Lily >= 20 jam.
TEMA_TERKUAT = ('\nTEMA TERKUAT LILY (data 55 post): Parenting (anak, hamil, lahiran, sekolah anak) median 47 views (n14), '
                'lalu Ibu Rumah Tangga (dapur, belanja, suami) median 33 (n16); Keluarga 17,5 (n6), Pernikahan 16,5 (n2). '
                'Data 25 Des (82 post): cerita keluarga besar kini median 51,5 (n10) lawan 28 lainnya, jadi angka Keluarga di atas sudah lama.\n')
# 29 Des (pemilik: "yg work bukannya yg punya vibe sama ya? ... jangan mirip semua ... bisa gunakan untuk cari formula winning lainnya").
# Nicho 24-28 Des: 5 post berpola VIBE -> 634rb, 342rb, 90rb, 33rb, 276; 4 post dibuka pendapat -> 516-917 views. Lily 27 Des 41rb: vibe sama.
VIBE = ('SLOT INI = VIBE PEMENANG (mengalahkan jatah satu draf di panduan). DUA dari tiga draf: satu orang dekat yang baik (keluarga besar, tetangga, teman) '
        'sedang terjepit uang atau keadaan minggu ini; dibuka langsung dari orang/kejadiannya, bukan pendapat; ada satu angka nyata; ada ucapan pendeknya '
        'yang SOPAN sehingga ganjilnya terasa sendiri; tidak ada orang jahat. Yang sama hanya vibe-nya: orang, benda, acara, dan susunan kalimat '
        'harus beda dari kiriman terakhir dan beda antar-draf. Draf ketiga bebas, utamakan cerita Parenting.\n')
FORMULA = (('gemas_anak', 'ucapan atau tingkah anak yang polos dan tepat sasaran, membuat orang tua gemas lalu ingin menyetor ucapan anaknya sendiri'),
           ('pengakuan_kecil', 'pengakuan kecil seorang istri/ibu tentang hal yang diam-diam banyak orang lakukan atau rasakan, tanpa penyesalan dramatis'),
           ('beda_pendapat_rumah', 'kebiasaan rumah tangga sepele yang membuat orang terbelah dua kubu; pendirian Lily jelas dan hangat, tanpa menyerang siapa pun'))
def formula(tanggal=None):
    """Formula uji slot 22.00, bergilir per tanggal (bisa dihitung ulang dari tanggal post saat menilai)."""
    import datetime
    return FORMULA[(tanggal or datetime.date.today()).toordinal() % len(FORMULA)]
def tema_slot(jam):
    if jam < 21: return TEMA_TERKUAT + VIBE
    f = formula(); return TEMA_TERKUAT + ('SLOT INI = UJI FORMULA LAIN: "%s" = %s. DUA dari tiga draf memakai formula ini, satu bebas. JANGAN memakai vibe slot 20.00 '
        '(orang terjepit uang + ucapan sopan) dan jangan membuat draf "Keluarga besar x uang rumah tangga" atau "Ditolak, lalu disuruh membantu" di slot ini.\n') % f
def suasana(jam):
    for a, b, s in [(4, 10, 'PAGI: rumah baru mulai, tangan sibuk, pikiran ke bekal, pasar, dan jadwal hari ini'), (10, 15, 'SIANG: rumah sepi, kerjaan rumah separuh jalan, waktu buka hp sebentar'),
                    (15, 18, 'SORE: capek, masak, menunggu orang rumah pulang')]:
        if a <= jam < b: return '\nSUASANA SAAT TERBIT: ' + s + '. Isi dan emosinya harus wajar ditulis pada jam itu.\n'
    return '\nSUASANA SAAT TERBIT: MALAM, rumah mulai tenang, baru sempat duduk, pikiran dari seharian keluar. Isi dan emosinya harus wajar ditulis pada jam itu.\n'

def main(berkas):
    kini = waktu.sekarang(); conn = db.buka(os.environ['NICHO_DB'])
    riset, pn, kn, post_nicho = siapkan(conn, berkas, kini)
    print('riset rumah tangga (<=30 hari):', len(riset), '| pasar nicho 72 jam:', pn, '| pelajaran dibagi (dugaan):', kn, '| post nicho pembanding:', len(post_nicho), flush=True)
    if os.environ.get('LILY_CEK'): return
    _, ref_teks, ref_semua = referensi()
    tulis.pasar_sekarang = pasar_lily(riset); tulis.JURI_ULANG = 0      # 17 Des: dua juri terpisah (Gemini + Claude) menggantikan median 3 penilaian satu model
    import importlib.util
    sp = importlib.util.spec_from_file_location('harian_lily', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harian.py')); hr = importlib.util.module_from_spec(sp); sp.loader.exec_module(hr)
    hr.pasang_bank(); kirim = [x['teks'] for x in hr.selaraskan(conn)]; tema_baru = {tema(x) for x in kirim[-2:]} - {None}
    g_asli = tulis.gaya_terbukti; tulis.gaya_terbukti = lambda c, n=5: [g for g in g_asli(c, n) if g['views'] >= 300]   # post sepi bukan "gaya terbukti"
    s_teks = suasana(int(os.environ.get('LILY_JAM', '20'))) + tema_slot(int(os.environ.get('LILY_JAM', '20')))
    if kirim: s_teks += 'KIRIMAN LILY TERAKHIR (jangan mengulang benda, kejadian, atau temanya; tema %s sedang diistirahatkan):\n' % (', '.join(sorted(tema_baru)) or '-') + '\n'.join('- ' + re.sub(r'\s+', ' ', x)[:120] for x in kirim[-6:]) + '\n'
    lama = tulis.pesan_penulis
    tulis.pesan_penulis = lambda *a, **k: lama(*a, **k) + ref_teks + s_teks
    h = tulis.jalankan_slot(conn, 'lily', per_penulis=3, putaran=2, pemeriksa=tulis.pemeriksa_bawaan(conn))
    tulis.tandai_politik(conn, h['lolos'], sekarang=kini, ikut_tren=False)
    pilih = [d for d in h['lolos'] if not d.get('politik') and not tulis.mengulang(d['teks'], post_nicho) and not tulis.mengulang(d['teks'], ref_semua, 5) and len(d['teks']) <= 450 and tema(d['teks']) not in tema_baru]
    print('draf', len(h['semua']), '| lolos', len(h['lolos']), '| dipilih', len(pilih), '| galat', h['galat'][:3])
    for i, d in enumerate(pilih, 1):
        s = d['skor']; print('\n[%d] peluang %s arousal %s janji %s penulis %s\n%s' % (i, s.get('peluang'), s.get('arousal'), s.get('janji'), d['penulis'], d['teks']))
    gagal = [d for d in h['semua'] if not d.get('lolos')]
    print('\n-- gugur teratas:'); [print(' -', '; '.join(d.get('gagal') or [])[:110], '|', d['teks'].replace('\n', ' / ')[:90]) for d in sorted(gagal, key=lambda d: -((d.get('skor') or {}).get('peluang') or 0))[:5]]
    f = os.open(os.path.join(os.path.dirname(os.environ['NICHO_DB']), 'usulan.json'), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w', encoding='utf-8') as o: json.dump([dict(teks=d['teks'], skor=d['skor'], penulis=d['penulis']) for d in pilih], o, ensure_ascii=False)

if __name__ == '__main__': main(sys.argv[1])
