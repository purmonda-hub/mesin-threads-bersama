"""Post harian LILY (pemilik 24 Nov: "otomatis post lily"). Terpisah dari mesin nicho; kirim hanya lewat API resmi (kirim.py).
  siang : riset tanpa login -> mesin tulis -> kartu WA (label goresanlily). Skor < ambang / tidak ada draf = tidak ada kiriman.
  kirim : kirim rencana hari ini bila tidak ditolak/dijeda. Diam = terkirim (skor >= ambang, lolos gerbang, tidak mirip nicho).
  insight : baca angka post 24-48 jam lalu, kabari.
Saklar `~/.config/threads-goresanlily/saklar.json`: {"jeda": bool, "tolak": "YYYY-MM-DD"} diisi lewat WA "jeda lily"/"lanjut lily"/"tolak lily"."""
import json, os, random, re, subprocess, sys, time
A = os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'); R = os.path.join(A, 'rencana.json'); S = os.path.join(A, 'saklar.json')
NICHO = os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db'); BATAS_HARI = 2
# pemilik 24 Nov: 3/hari; 26 Nov "tambah kuantitas post sih jadi 5": +09.30 & +22.00. Radar tema rumah tangga (umur >= 6 jam), tembus
# >= 300 suka per jam terbit: 09-11 75% (n 16), 21-23 74% (n 27), 18-20 80% (n 15); n kecil & radar condong ke post ramai = pegangan kasar.
# 10 Des pemilik "batasi jadi 2 post sehari lihat dari hasil post yang paling tinggi kapan posting temanya apa":
# 55 post >= 20 jam: jam 22 median 47 views (n12), 20 -> 23,5 (n12, puncak 132 & 108), 12 -> 25,5, 09 -> 14, 16 -> 13.
JAM = [(20, "20.00"), (22, "22.00")]
KATA = ['istri', 'suami', 'mertua', 'ibu', 'masak', 'belanja', 'selingkuh', 'insecure', 'resign', 'ilustrator', 'dapur', 'uang belanja']
def baca(p, awal=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return awal if awal is not None else {}
def tulis(p, d):
    f = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w', encoding='utf-8') as h: json.dump(d, h, ensure_ascii=False)
def hari(): return time.strftime('%Y-%m-%d')
# 26 Nov (pemilik "ya perbaiki"): uji balik buta juri produksi Lily (Vertex), post pasar tema rumah tangga n 35 menang / 14 kalah:
# gerbang juri (peluang>=6 & arousal>=6) meloloskan 14/35 vs 2/14; ambang kirim 7 di atasnya -> 11/35 vs 2/14 (membuang 3 pemenang, 0 pecundang).
def ambang(peluang_min=6.0):
    return float(os.environ.get('LILY_AMBANG', peluang_min))
def batas():
    """Batas post hari ini (bawaan 3); saklar {"batas": {"tanggal": "YYYY-MM-DD", "n": 2}} hanya berlaku hari itu."""
    b = baca(S).get('batas') or {}
    return int(b.get('n', BATAS_HARI)) if b.get('tanggal') == hari() else BATAS_HARI
def terkirim_hari_ini():
    p = os.path.join(A, 'kiriman.jsonl'); n = 0
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            if time.strftime('%Y-%m-%d', time.localtime(json.loads(l)['waktu'])) == hari(): n += 1
    return n
def kelas(teks):
    n = len(teks or ''); return 'celetukan' if n <= 130 else 'obrolan' if n <= 230 else 'cerita'
def teks_terakhir():
    try: b = [json.loads(l) for l in open(os.path.join(A, 'kiriman.jsonl'), encoding='utf-8')]
    except (OSError, ValueError): return ''
    return b[-1].get('teks', '') if b else ''
# 29 Des (pemilik "yg penting dapet trafficnya harus di lock"): resep breakout 27 Des (41 rb views) = keluarga besar x uang, slot 20.00.
SAUDARA = r'\b(ibuku|ibuk|bapak|bapakku|mertua|adik|adikku|adek|adekku|kakak|kakakku|mbakku|masku|ipar|iparku|sepupu|sepupuku|tante|tanteku|om|omku|bude|bulik|paklik|pakde|ponakan|ponakanku|keponakan|keponakanku|keluarga|ortu|orang tua|tetangga|tetanggaku|temen|temenku|teman|temanku)\b'
UANG = r'\b(\d+(?:[.,]\d+)?\s*(?:rb|ribu|jt|juta|k)|uang|duit|patungan|transfer|gajian|gaji|m-?banking|utang|ngutang|pinjam|pinjem|thr|angpao|ongkos|iuran)\b'
JAM_RESEP = 20
def resep(teks):
    t = (teks or '').lower(); return bool(re.search(SAUDARA, t) and re.search(UANG, t))
# 29 Des malam (pemilik "yg work bukannya yg punya vibe sama ya? ... 2 post jangan mirip semua nanti kaya spam"): 20.00 = vibe pemenang,
# 22.00 = uji formula lain dan tidak boleh resep yang sama bila kiriman sebelumnya resep (termasuk draf cadangan).
def tanpa_kembar(usulan, terakhir): return [x for x in usulan if not (resep(terakhir) and resep(x['teks']))]
def pilih(usulan, batas, terakhir='', kunci=False):
    """Draf terbaik dengan peluang >= ambang dan janji bukan tawa; peluang sama -> yang panjangnya beda dari kiriman terakhir. None bila tidak ada yang cukup yakin."""
    u = [x for x in usulan if (x['skor'].get('peluang') or 0) >= batas and (x['skor'].get('janji') or '').lower() != 'tawa']
    if kunci: u = [x for x in u if resep(x['teks'])] or u      # yang sudah lolos ambang saja; tidak ada -> pilihan biasa
    return max(u, key=lambda x: (x['skor'].get('peluang') or 0, bool(terakhir) and kelas(x['teks']) != kelas(terakhir), x['skor'].get('arousal') or 0)) if u else None
C = os.path.join(A, 'cadangan.json'); CADANGAN_JAM = 12
def terkirim_teks():
    try: return [json.loads(l).get('teks', '') for l in open(os.path.join(A, 'kiriman.jsonl'), encoding='utf-8') if l.strip()]
    except (OSError, ValueError): return []
def gabung_cadangan(usulan, cadangan, kini=None, terkirim=()):
    """26 Nov (pemilik "kalau ada yg bagus kenapa ga di post di sesi selanjutnya aja?"): draf yang lolos tapi kalah di slot sebelumnya
    ikut bersaing lagi selama CADANGAN_JAM jam. Yang sudah terkirim atau sama dengan usulan baru tidak ikut."""
    kini = kini or time.time(); ada = {x['teks'] for x in usulan} | set(terkirim)
    sisa = [dict(x, cadangan=True) for x in cadangan if kini - x.get('waktu', 0) < CADANGAN_JAM * 3600 and x['teks'] not in ada]
    return [dict(x, waktu=x.get('waktu', kini)) for x in usulan] + sisa
def simpan_cadangan(calon, dipilih, batas):
    tulis(C, [x for x in calon if x['teks'] != (dipilih or {}).get('teks') and (x['skor'].get('peluang') or 0) >= batas])
# 29 Nov (pemilik "post goresan lily mulai post di topics juga deh lihat nicho yg jadi kan di topics tertentu"): topik Threads per post.
# Nicho: topik "Loker" median 191 views (n 12) vs tanpa topik 50 (n 10). Sekar (56 post): breakout di Keluarga (507 rb suka),
# Ibu Rumah Tangga (79 rb), Parenting (6 rb); dua topik pertama paling sering dipakai (n 17-18).
TOPIK = (('Parenting', r'\b(anak|anakku|sekolah|sd|tk|paud|balita|bayi|lahiran|melahirkan|menyusui|mpasi|sesar|hamil)\b'),
         ('Keluarga', r'\b(ibu|ibuk|ibuku|bapak|bapakku|ayah|mertua|ortu|orang tua|adik|kakakku|keluarga|sodara|saudara|lebaran|mudik)\b'),
         ('Pernikahan', r'\b(nikah|menikah|pernikahan|kondangan|resepsi|mantan|pacaran)\b'))
TOPIK_BAWAAN = 'Ibu Rumah Tangga'
def topik_post(teks):
    t = re.sub(r'ibu rumah tangga|ibu-ibu', ' ', (teks or '').lower())
    return next((nama for nama, pola in TOPIK if re.search(pola, t)), TOPIK_BAWAAN)
def boleh(saklar, rencana, sekarang=None):
    sekarang = sekarang or hari()
    if saklar.get('jeda'): return 'dijeda pemilik'
    if saklar.get('tolak') == sekarang: return 'ditolak pemilik hari ini'
    if rencana.get('tanggal') != sekarang: return 'bukan rencana hari ini'
    if rencana.get('dikirim'): return 'sudah dikirim'
    return None
def kabari(teks):
    import sqlite3
    sys.path.insert(0, os.environ.get('PYTHONPATH', '/home/kerja/mesin-lily').split(':')[0])
    from alat import kabar
    c = sqlite3.connect(NICHO, timeout=20); c.row_factory = sqlite3.Row
    kabar.kabarkan(c, teks, akun='goresanlily'); c.close()
def pasang_bank():
    """BANK CERITA privat pemilik (cerita.json: [{"teks", "izin_suami"}]) ikut kanon, supaya penulis dan pemeriksa membaca daftar yang sama."""
    from alat import kanon
    if getattr(kanon.muat, 'lily', False): return
    asli, b = kanon.muat, baca(os.path.join(A, 'cerita.json'), [])
    def muat(*a, **k):
        d = asli(*a, **k)
        if d: d = dict(d, fakta=list(d.get('fakta') or []) + [{'fakta': 'BANK CERITA%s: %s' % (' (izin suami)' if x.get('izin_suami') else '', x['teks'])} for x in b])
        return d
    muat.lily = True; kanon.muat = muat
def slot_kini(jam=None):
    """Jam kirim yang sedang disiapkan: siapkan 18.40 -> 20.00, 21.00 -> 22.00."""
    jam = time.localtime().tm_hour if jam is None else jam
    return next((x for x in JAM if jam < x[0]), JAM[-1])
def pakai_tolak():
    """"tolak lily" berlaku untuk SATU kiriman (yang terencana, atau yang berikutnya bila belum ada), lalu dihapus. "jeda lily" = semua berhenti."""
    s = baca(S)
    if s.get('tolak') != hari(): return False
    s.pop('tolak'); tulis(S, s); return True
def siang():
    if baca(S).get('jeda'): return print('jeda')
    if terkirim_hari_ini() >= batas(): return print('sudah cukup kiriman hari ini')
    jam, label = slot_kini(); r = baca(R)
    if r.get('tanggal') == hari() and not r.get('dikirim') and r.get('slot', label) == label: return print('rencana hari ini sudah ada')
    if pakai_tolak(): return print('slot ini ditolak pemilik')
    os.environ['LILY_JAM'] = str(jam)
    n = os.environ.get('LILY_RISET') or os.path.join(A, 'riset.json')
    segar = os.path.exists(n) and time.time() - os.path.getmtime(n) < 4.5 * 3600      # satu riset dipakai dua slot, supaya tidak sering membuka Threads
    if not os.environ.get('LILY_RISET') and not segar:
        d = subprocess.run(['mktemp', '-d', '/tmp/lily-profilXXXX'], capture_output=True, text=True).stdout.strip()
        j = '/home/kerja/mesin-lily/alat/browser'
        pw = subprocess.run(['node', '-e', "console.log(require.resolve('playwright-core'))"], cwd=j, capture_output=True, text=True).stdout.strip()
        subprocess.run(['timeout', '900', 'node', '/home/kerja/mesin-lily/persona/lily/riset.js', pw, '/usr/bin/google-chrome', d, n] + random.sample(KATA, 9), timeout=960)
        subprocess.run(['rm', '-rf', d])
    import runpy
    sys.argv = ['jalan_post.py', n]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jalan_post.py'), run_name='__main__')
    u = gabung_cadangan(baca(os.path.join(os.path.dirname(os.environ['NICHO_DB']), 'usulan.json'), []), baca(C, []), terkirim=terkirim_teks())
    u = u if jam == JAM_RESEP else tanpa_kembar(u, teks_terakhir())
    x = pilih(u, ambang(), teks_terakhir(), kunci=jam == JAM_RESEP); simpan_cadangan(u, x, ambang())
    if not x:
        tulis(R, {'tanggal': hari(), 'slot': label, 'dikirim': True}); return kabari('POST LILY jam ' + label + ': tidak ada draf yang cukup yakin (skor minimal %g dari %d calon). Tidak ada yang dikirim.' % (ambang(), len(u)))
    tulis(R, {'tanggal': hari(), 'slot': label, 'teks': x['teks'], 'skor': x['skor'], 'dikirim': False})
    open(os.path.join(A, 'draf', 'harian.txt'), 'w', encoding='utf-8').write(x['teks'])
    kabari('POST LILY terencana sekitar jam %s (diam = terkirim).\nBalas "tolak lily" untuk membatalkan yang ini, "jeda lily" untuk berhenti.\n[peluang %s · arousal %s · %s · topik %s]\n\n%s' % (
        label, x['skor'].get('peluang'), x['skor'].get('arousal'), x['skor'].get('janji'), topik_post(x['teks']), x['teks']))
def kirim():
    r = baca(R); kenapa = boleh(baca(S), r)
    if kenapa == 'ditolak pemilik hari ini':
        pakai_tolak(); tulis(R, dict(r, dikirim=True))
        return print('tidak dikirim:', kenapa)
    if kenapa: return print('tidak dikirim:', kenapa)
    label = next((l for j, l in JAM if j == time.localtime().tm_hour), None)
    if label and r.get('slot', label) != label: return print('tidak dikirim: rencana milik slot', r['slot'])      # rencana lama yang gagal tidak menyusul diam-diam
    if terkirim_hari_ini() >= batas(): return print('batas harian')
    p = os.path.join(A, 'draf', 'harian.txt'); open(p, 'w', encoding='utf-8').write(r['teks'])
    topik = topik_post(r['teks'])
    h = subprocess.run([sys.executable, os.path.join(A, 'kirim.py'), 'kirim', p, '--ya', '--topik', topik], capture_output=True, text=True, timeout=180)
    baris = (h.stdout + h.stderr).strip().split('\n')[-1]
    # 28 Nov (pemilik "jangan link dong yg dikirim post nya"): kabar berisi teks post, tanpa tautan (bisa di-reply untuk dinilai)
    if 'TERKIRIM' in baris: tulis(R, dict(r, dikirim=True)); kabari('POST LILY TERKIRIM jam %s · topik %s\n\n%s' % (time.strftime('%H.%M'), topik, r['teks']))
    else: kabari('POST LILY gagal terkirim: %s' % baris[:200])
def selaraskan(conn):
    """Kiriman Lily -> tabel post DB Lily, supaya gerbang pengulangan & kaizen mesin membaca kirimannya sendiri."""
    from datetime import datetime, timezone, timedelta
    try:
        with open(os.path.join(A, 'kiriman.jsonl'), encoding='utf-8') as f: b = [json.loads(l) for l in f]
    except OSError: return []
    for x in b:
        w = datetime.fromtimestamp(x['waktu'], timezone(timedelta(hours=7))).isoformat(timespec='minutes')
        conn.execute("INSERT OR IGNORE INTO post (id, jenis, teks, terbit, slot, penulis, tag) VALUES (?, 'post', ?, ?, 'lily', 'mesin-lily', ?)", (x['id'], x['teks'], w, x.get('topik')))
    conn.commit(); return b
def catat_angka(x, d, jam):
    import sqlite3
    if not os.environ.get('NICHO_DB'): return
    c = sqlite3.connect(os.environ['NICHO_DB'], timeout=20)
    try:
        selaraskan(c)
        c.execute("INSERT OR IGNORE INTO angka (post_id, dicatat, umur_menit, views, suka, balasan, sumber) VALUES (?,?,?,?,?,?,'api')",
                  (x['id'], time.strftime('%Y-%m-%dT%H:%M+07:00'), int(jam * 60), d.get('views'), d.get('likes'), d.get('replies'))); c.commit()
    except sqlite3.Error as e: print('angka tidak tercatat:', e)
    finally: c.close()
def catat_pengikut(conn, n, kini=None):
    """Pengikut Lily (API resmi) -> akun_angka, sekali per jalan insight; kembalikan selisih dari catatan sebelumnya (None bila belum ada).
    2 Des: tabel ini kosong sejak awal, jadi konversi views -> pengikut tidak bisa diukur."""
    if n is None: return None
    r = conn.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL ORDER BY dicatat DESC LIMIT 1').fetchone()
    conn.execute("INSERT OR IGNORE INTO akun_angka (dicatat, pengikut, sumber) VALUES (?, ?, 'api')", (kini or time.strftime('%Y-%m-%dT%H:%M+07:00'), int(n)))
    conn.commit(); return None if r is None else int(n) - r[0]
def insight():
    import importlib.util
    s = importlib.util.spec_from_file_location('k', os.path.join(A, 'kirim.py')); k = importlib.util.module_from_spec(s); s.loader.exec_module(k); t = k.token(); b = []
    try:
        import sqlite3
        f = k.panggil('me/threads_insights', 'GET', t, metric='followers_count').get('data', [])
        n = next(((v.get('total_value') or {}).get('value') for v in f if v.get('name') == 'followers_count'), None)
        if n is not None and os.environ.get('NICHO_DB'):
            c = sqlite3.connect(os.environ['NICHO_DB'], timeout=20); sel = catat_pengikut(c, n); c.close()
            b.append('pengikut: %s%s' % (n, '' if sel is None else ' (%+d sejak catatan lalu)' % sel))
    except Exception as e: b.append('pengikut tidak terbaca: %s' % str(e)[:80])
    for x in k.riwayat():
        jam = (time.time() - x['waktu']) / 3600
        if not 24 <= jam <= 48: continue
        try: d = {v['name']: (v.get('values') or [{}])[0].get('value') for v in k.panggil(x['id'] + '/insights', 'GET', t, metric='views,likes,replies').get('data', [])}
        except k.Galat as e: b.append('insight gagal: %s' % str(e)[:80]); continue
        catat_angka(x, d, jam)
        b.append('%d jam: %s views, %s suka, %s balasan | "%s"' % (jam, d.get('views'), d.get('likes'), d.get('replies'), x['teks'][:60].replace('\n', ' / ')))
    try:
        import sqlite3
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import nimbrung as n
        c = sqlite3.connect(os.environ['NICHO_DB'], timeout=20); selaraskan(c); b += n.ukur(c, k, t); c.close()
    except Exception as e: b.append('ukur nimbrung gagal: %s' % str(e)[:80])
    if b: kabari('INSIGHT LILY\n' + '\n'.join(b))
TITIK = (1, 2, 3, 6, 12, 24, 72, 168)      # 17 Des: + 72 jam & 7 hari (kerangka riset pasar: tumbuh atau datar; hasil akhir uji balik)        # jam sesudah terbit; angka dicatat sekali per titik (26 Nov, pemilik "kaizen lily tiap 2jam dst ga ada kah?")
TITIK_BENDERA, NAIK_MIN, N_BANDING = 2, 200, 5
def titik_jatuh(jam, sudah):
    """Titik yang sudah lewat tetapi belum dicatat; lewat 170 jam = selesai. Titik yang terlewat > 6 jam tidak disusulkan
    (angka umur 30 jam bukan angka 24 jam), kecuali 72 & 168 yang dibaca begitu jatuh."""
    if jam > 170: return []
    return [h for h in TITIK if jam >= h and h not in sudah and (jam - h <= 6 or h >= 72)]
def bendera(views, median, n):
    """Tanda +2 jam: NAIK bila >= max(200, 3x median Lily +2 jam); SEPI bila < sepertiga median (butuh >= 5 pembanding).
    Hanya peringatan: kelas post ditentukan angka >= 24 jam (post bisa meledak belakangan), dan tidak ada yang diarsip karena angka."""
    if views is None: return None
    if views >= max(NAIK_MIN, 3 * (median or 0)): return 'NAIK'
    if n >= N_BANDING and median and views < median / 3: return 'SEPI'
    return None
def median_2jam(conn, kecuali):
    v = sorted(r[0] for r in conn.execute("SELECT MIN(views) FROM angka a JOIN post p ON p.id = a.post_id WHERE p.jenis = 'post' "
                                          "AND a.views IS NOT NULL AND a.umur_menit BETWEEN 100 AND 170 AND p.id != ? GROUP BY p.id", (kecuali,)))
    return (v[len(v) // 2] if v else None), len(v)
def pantau():
    """Tiap 30 menit: angka post Lily di +1/+2/+3/+6/+12/+24 jam lewat API resmi; tanda NAIK/SEPI di +2 jam ke WA."""
    import importlib.util, sqlite3
    s = importlib.util.spec_from_file_location('k', os.path.join(A, 'kirim.py')); k = importlib.util.module_from_spec(s); s.loader.exec_module(k)
    P = os.path.join(A, 'pantau.json'); st = baca(P, {}); t = None; pesan = []
    for x in k.riwayat():
        jam = (time.time() - x['waktu']) / 3600; jatuh = titik_jatuh(jam, st.get(x['id'], []))
        if not jatuh: continue
        t = t or k.token()
        try: d = {v['name']: (v.get('values') or [{}])[0].get('value') for v in k.panggil(x['id'] + '/insights', 'GET', t, metric='views,likes,replies').get('data', [])}
        except k.Galat as e: print('insight gagal:', str(e)[:80]); continue
        catat_angka(x, d, jam); st[x['id']] = st.get(x['id'], []) + jatuh
        if TITIK_BENDERA in jatuh and os.environ.get('NICHO_DB'):
            c = sqlite3.connect(os.environ['NICHO_DB'], timeout=20); med, n = median_2jam(c, x['id']); c.close()
            b = bendera(d.get('views'), med, n)
            if b: pesan.append('%s +%d jam: %s views, %s suka, %s balasan (median Lily +2 jam: %s, n %d)%s\n"%s"' % (
                b, int(jam), d.get('views'), d.get('likes'), d.get('replies'), med, n,
                ' -> balas komentarnya selagi ramai' if b == 'NAIK' else ' -> dugaan, kelas akhir dari angka +24 jam; tidak diarsip',
                x['teks'][:90].replace('\n', ' / ')))
    st = {i: v for i, v in st.items() if any(i == x['id'] and time.time() - x['waktu'] < 8 * 86400 for x in k.riwayat())}
    tulis(P, st)
    for m in pesan: kabari('POST LILY ' + m)
    potret_utas()
def potret_utas():
    """27 Nov (pemilik "pasang dong terapkan di lily juga"): utas yang dinimbrungi Lily dibaca ulang +3j/+24j tanpa login ->
    tabel utas lily.db (komentar teratas, suka & peringkat balasan Lily). Dibaca sesi kaizen."""
    if not os.environ.get('NICHO_DB'): return
    import sqlite3
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import nimbrung as n
    from alat import tulis as tulis_nicho, utas
    c = sqlite3.connect(os.environ['NICHO_DB'], timeout=20)
    try:
        f = n.pembaca_utas(n.baca())
        for pid, u, tahap in utas.titik(c):
            try: ts, semua = f(c, u, akun=None)
            except tulis_nicho.TsDilewati as e:
                print('potret utas dilewati:', str(e)[:80])
                if 'verifikasi' in str(e): break
                continue                                   # satu utas tak terbaca (dihapus/privat) tidak menahan utas lain
            except Exception as e: print('potret utas gagal:', str(e)[:80]); break
            print('potret', pid, tahap, utas.simpan_potret(c, pid, u, tahap, 'goresanlily', ts, semua))
    finally: c.close()
def jawab():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import jawab as j
    print('usulan jawaban baru:', j.cek(kabari))
def nimbrung():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import nimbrung as n
    n.main()
if __name__ == '__main__': {'nimbrung': nimbrung, 'siang': siang, 'kirim': kirim, 'insight': insight, 'jawab': jawab, 'pantau': pantau}[sys.argv[1]]()
