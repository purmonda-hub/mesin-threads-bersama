"""Nimbrung LILY dengan satu ketukan (pemilik 24 Nov: "waktunya tergantung post yang potensial untuk nimbrung aja" + "dan pasang").
Tiap jam: cari utas rumah tangga tanpa login + pakai ulang radar nicho -> saring -> baca utas tanpa login -> mesin nicho menulis & menilai
-> kartu WA berisi link dan teks siap salin. PEMILIK yang mengirim dari HP.
10 Des (pemilik "pasang aja kalau bisa" lalu "login lah"): bila saklar `nimbrung_otomatis` nyala, draf terbaik dikirim sendiri lewat Chrome
Lily di VPS (CDP 9225, profil terpisah dari nicho, login oleh pemilik), maks 5/hari, jeda 60 menit; akun aktif wajib goresanlily.
Gagal (belum login, akun lain, verifikasi) = rem 2 jam + kartu manual seperti biasa.
Tidak ada utas yang layak = tidak ada WA. Verifikasi/CAPTCHA muncul = berhenti sampai besok."""
import json, os, random, re, sqlite3, subprocess, sys, time
from datetime import timedelta
AKAR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AKAR)
A = os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'); J = os.path.join(A, 'nimbrung.json')
NICHO = os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db')
MAKS_HARI, MAKS_COBA, PELUANG_MIN = 10, 3, 6.0         # 24 Nov 5/hari; 26 Nov pemilik "bikin agak sering aja ... aku blm tentu aktif": 10 kartu, tiap 30 mnt
# Saringan dari data, bukan karangan (pemilik 24 Nov: "kalau bikin aturan berdasarkan riset kaizen dong"). Aturan Sekar (handover 24 Nov klaim 68,
# n=1.407 utas: umur <= 60, laju >= 0,8 suka/mnt, balasan >= 0,05/mnt -> 38% jadi >= 1.000 suka vs 3%) diuji ulang ke 109 balasan nicho 8-24 Nov:
# laju >= 0,5 + balasan < 40 -> 24 balasan, 62% tembus 200 views (median 400), 8 dari 12 yang >= 1.000 views; sisanya 24%. Utas > 60 menit: 25% (n=8), tidak dipakai.
# 25 Nov (115 balasan nicho + pemilik: "nimbrungnya minim banget"): suka >= 10 & umur >= 10 mnt (58% vs suka < 10: 25%, umur 0-10 mnt: 14%); topik dibuka
# ke semua (persona = lensa, seperti Sekar): di radar 40 jam utas memenuhi 16, yang rumah tangga cuma 2.
AWAL = {'umur_min': 10, 'umur': 60, 'laju': 0.5, 'balasan': 40, 'suka': 10, 'bls_menit': 0.05}
KISI = [{'umur_min': 10, 'umur': u, 'laju': l, 'balasan': b, 'suka': s, 'bls_menit': m} for u in (45, 60) for l in (0.3, 0.5, 0.8, 1, 2) for b in (40, 100) for m in (0, 0.05) for s in (5, 10, 20)]
N_MIN, N_LILY, BEDA_MIN = 25, 25, 0.03
KATA = ['suami', 'istri', 'mertua', 'masak', 'belanja', 'rumah tangga', 'uang belanja', 'cowok', 'cewek', 'temen', 'gaji', 'nikah', 'capek', 'ibu', 'anak', 'kondangan', 'tetangga', 'arisan', 'pacar', 'umur 30']
SENDIRI = {'nicho.thori', 'goresanlily', 'sintenasmanee_'}       # akun milik pemilik sendiri: tidak saling angkat
SEKAR, SEKAR_HARI = 'alurfilm', 7       # milik Wane; pemilik 24 Nov: "sekar yang breakout ikut nimbrung kan gapapa" -> boleh, paling banyak sekali per 7 hari
# Topik selingkuh/cerai/kesehatan/duka BOLEH (pemilik 24 Nov: "bukannya politik aja yg larangan"). Yang tetap ditutup hanya daftar lama CLAUDE.md
# (bunuh diri, kekerasan seksual, pengafiran, permintaan saran medis) dan kekerasan rumah tangga: korbannya bisa sedang minta tolong sungguhan.
HIDUP = re.compile(r'\b(uang|gaji|belanja|makan|masak|jajan|nikah|pacar|temen|teman|kerja|kantor|resign|capek|umur|tetangga|arisan|kondangan|single|jomblo|cewek|cowok|keluarga|ortu|orang ?tua|hemat|harga|tagihan|cicilan|kos|rumah tangga)', re.I)
BERAT = re.compile(r'\b(kdrt|dipukul(?:in)? suami|ditampar|dianiaya|visum)\b', re.I)
MEDIS = re.compile(r'\b(obat|dosis|demam|mpasi|alergi|diagnos\w+|gejala|dokter|kandungan|bidan)\b', re.I)
TANYA = re.compile(r'\?|\bapa ya\b|\b(boleh|minta saran|ada yang tau|ada yg tau|tolong|gimana ya|harus gimana|normal ga|normal gak|aman ga|aman gak)\b', re.I)
AKU = re.compile(r'\b(aku|suamiku|rumah tanggaku|mantan suamiku)\b[^.?!\n]{0,60}\b(selingkuh|diselingkuhi|cerai|janda|keguguran|kdrt)\b', re.I)     # kanon: masalah hubungan pemilik tidak dipakai

def baca():
    try:
        with open(J, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {'usul': [], 'coba': []}
def simpan(d):
    f = os.open(J, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w', encoding='utf-8') as h: json.dump(d, h, ensure_ascii=False)
def hari(t=None): return time.strftime('%Y-%m-%d', time.localtime(t or time.time()))
def boleh(d, saklar, kini=None):
    """-> alasan tidak jalan, atau None."""
    kini = kini or time.time()
    if saklar.get('jeda'): return 'dijeda pemilik'
    if d.get('rem') == hari(kini): return 'verifikasi muncul hari ini'
    n = sum(1 for x in d['usul'] if hari(x['waktu']) == hari(kini))
    if n >= MAKS_HARI: return 'sudah %d usulan hari ini' % n
    return None
KIRIM_HARI, JEDA_KIRIM_MENIT, REM_KIRIM_JAM = 5, 60, 2
LILY_CDP = os.environ.get('LILY_CDP', 'http://127.0.0.1:9225')
REPO = os.path.dirname(os.path.dirname(AKAR))
def otomatis(d, saklar, kini=None):
    """-> alasan TIDAK mengirim otomatis, atau None (boleh kirim)."""
    kini = kini or time.time()
    if not saklar.get('nimbrung_otomatis') or saklar.get('jeda'): return 'saklar mati'
    k = d.get('kirim', [])
    if kini - d.get('rem_kirim', 0) < REM_KIRIM_JAM * 3600: return 'rem sesudah gagal'
    n = sum(1 for x in k if hari(x['waktu']) == hari(kini))
    if n >= KIRIM_HARI: return 'sudah %d terkirim hari ini' % n
    if k and kini - k[-1]['waktu'] < JEDA_KIRIM_MENIT * 60: return 'jeda %d menit' % JEDA_KIRIM_MENIT
    return None
def kirim_browser(url, teks):
    """Balas utas lewat Chrome Lily (alat/browser/kirim.js, pengaman sama dengan nicho). -> dict keluaran skrip."""
    os.makedirs(os.path.join(A, 'draf'), exist_ok=True); b = os.path.join(A, 'draf', 'nimbrung.txt')
    with open(b, 'w', encoding='utf-8') as f: f.write(teks)
    env = dict(os.environ, NICHO_CDP=LILY_CDP, NICHO_AKUN='goresanlily')
    try: r = subprocess.run(['node', os.path.join(REPO, 'alat', 'browser', 'kirim.js'), 'balas', url, b], capture_output=True, text=True, timeout=240, env=env)
    except subprocess.TimeoutExpired: return {'galat': 'waktu habis'}
    baris = (r.stdout or '').strip().splitlines()
    try: return json.loads(baris[-1]) if baris else {'galat': (r.stderr or 'tanpa keluaran').strip()[:200]}
    except ValueError: return {'galat': baris[-1][:200]}
def cocok(x, a): return a.get('umur_min', 0) <= x['umur'] <= a['umur'] and x['suka'] >= a['suka'] and x['suka'] / max(x['umur'], 1) >= a['laju'] and x['balasan'] < a['balasan'] and x['balasan'] / max(x['umur'], 1) >= a.get('bls_menit', 0)
def wilson(k, n, z=1.28):
    p = k / n; return (p + z * z / 2 / n - z * (p * (1 - p) / n + z * z / 4 / n / n) ** 0.5) / (1 + z * z / n)
def pilih_ambang(baris, kini=None):
    """Kisi kecil; nilai = batas bawah peluang tembus 200 views. Pindah dari saringan sekarang hanya bila bedanya nyata dan n cukup."""
    kini = kini or AWAL
    def nilai(a):
        g = [x for x in baris if cocok(x, a)]
        return (wilson(sum(x['views'] >= 200 for x in g), len(g)), len(g)) if len(g) >= N_MIN else (None, len(g))
    sekarang = nilai(kini)[0]; terbaik = max(((nilai(a)[0], a) for a in KISI if nilai(a)[0] is not None), key=lambda x: x[0], default=None)
    return terbaik[1] if terbaik and sekarang is not None and terbaik[0] - sekarang >= BEDA_MIN else kini      # n saringan sekarang belum cukup = tetap
def data_balasan():
    """Balasan nyata + keadaan utas saat dipilih. Lily sendiri bila sudah >= N_LILY; sebelum itu data nicho (dugaan)."""
    from alat import waktu
    def f(c, lily):
        h = []
        for r in c.execute("SELECT p.terbit, p.catatan, (SELECT MAX(views) FROM angka WHERE post_id = p.id) v FROM post p WHERE p.jenis = 'nimbrung' AND p.terbit >= '2026-11-08'"):
            if r[2] is None: continue
            if lily:
                try: x = json.loads(r[1] or '')
                except ValueError: continue
                h.append({'umur': x['umur'], 'suka': x['suka'], 'balasan': x['balasan'], 'views': r[2]}); continue
            m = re.search(r'(https://www\.threads\.com/@\S+/post/[\w-]+)', r[1] or '')
            q = m and c.execute('SELECT suka, balasan, terbit FROM radar WHERE url = ? AND diambil <= ? ORDER BY diambil DESC LIMIT 1', (m.group(1), r[0])).fetchone()
            if q and q[2]: h.append({'umur': (waktu.urai(r[0]) - waktu.urai(q[2])).total_seconds() / 60, 'suka': q[0] or 0, 'balasan': q[1] or 0, 'views': r[2]})
        return h
    try:
        c = sqlite3.connect('file:%s?mode=ro' % os.environ['NICHO_DB'], uri=True); lily = f(c, True); c.close()
        if len(lily) >= N_LILY: return lily, 'lily'
    except (sqlite3.Error, KeyError): pass
    try: c = sqlite3.connect('file:%s?mode=ro' % NICHO, uri=True); n = f(c, False); c.close(); return n, 'nicho'
    except sqlite3.Error: return [], 'nicho'
def kalibrasi(d, kini=None):
    """-> saringan yang berlaku; dihitung ulang tiap 7 hari dan dikabarkan bila berubah."""
    kini = kini or time.time(); a = d.get('ambang') or {}
    if a.get('isi') and kini - a.get('waktu', 0) < 7 * 86400: return a['isi']
    baris, asal = data_balasan(); lama = a.get('isi') or AWAL; baru = pilih_ambang(baris, lama)
    d['ambang'] = {'isi': baru, 'waktu': kini, 'n': len(baris), 'asal': asal}; simpan(d)
    if a.get('isi') and baru != lama: wa('goresanlily · saringan nimbrung disesuaikan dari %d balasan (%s): %s -> %s' % (len(baris), asal, lama, baru))
    return baru
def potensial(p, a=AWAL):
    """Utas sedang naik dan pantas ditulisi Lily? p: url, akun, teks, umur, suka, balasan. Gerbang teks memakai mesin nicho."""
    from alat import tulis
    from jalan_post import RUMAH
    if p['akun'] in SENDIRI or not cocok(p, a): return False
    if BERAT.search(p['teks']) or (MEDIS.search(p['teks']) and TANYA.search(p['teks'])): return False
    if tulis.iklan(p['teks']): return False
    if not (RUMAH.search(p['teks']) or HIDUP.search(p['teks'])): return False        # 26 Nov: topik yang wajar dikomentari ibu rumah tangga
    return bool(tulis.bahasa_indonesia(p['teks']) and tulis.aman_dinimbrungi(p['teks']) and not tulis.bertema_politik(p['teks']))
def urai_item(x, kini):
    """Satu kartu hasil riset.js/utas.js -> dict post, atau None."""
    from alat import waktu
    from jalan_post import angka
    if not x.get('url') or not x.get('waktu'): return None
    b = [l.strip() for l in (x.get('teks') or '').split('\n') if l.strip()]; ek = []
    while b and angka(b[-1]) is not None: ek.insert(0, angka(b.pop()))
    try: t = waktu.urai(x['waktu'].replace('Z', '+00:00')).astimezone(waktu.WIB)
    except ValueError: return None
    u = x['url']; url = 'https://www.threads.com' + u if u.startswith('/') else u
    mulai = next((i + 1 for i, l in enumerate(b[:5]) if re.fullmatch(r'\d+ ?(detik|menit|jam|hari|minggu|[smhdw])|baru saja', l, re.I)), 2)
    teks = '\n'.join(l for l in b[mulai:] if l not in ('·', 'Pembuat', 'Author', 'Terjemahkan', 'Translate')).strip()
    return {'url': url, 'akun': u.split('/@')[-1].split('/')[0], 'teks': teks, 'terbit': waktu.iso(t), 'umur': round((kini - t).total_seconds() / 60),
            'suka': ek[0] if ek else 0, 'balasan': ek[1] if len(ek) > 1 else 0, 'media': x.get('media')}
def dari_radar(kini):
    from alat import waktu
    try: c = sqlite3.connect('file:%s?mode=ro' % NICHO, uri=True); c.row_factory = sqlite3.Row
    except sqlite3.Error: return []
    h = []
    for r in c.execute('SELECT url, akun, teks, terbit, suka, balasan, MAX(diambil) FROM radar WHERE terbit >= ? GROUP BY url', (waktu.iso(kini - timedelta(minutes=AWAL['umur'])),)):
        h.append({'url': r['url'], 'akun': r['akun'] or '', 'teks': r['teks'] or '', 'terbit': r['terbit'], 'umur': round((kini - waktu.urai(r['terbit'])).total_seconds() / 60),
                  'suka': r['suka'] or 0, 'balasan': r['balasan'] or 0, 'media': None})
    c.close(); return h
def _node(skrip, *arg, batas=400):
    d = subprocess.run(['mktemp', '-d', '/tmp/lily-profilXXXX'], capture_output=True, text=True).stdout.strip()
    pw = subprocess.run(['node', '-e', "console.log(require.resolve('playwright-core'))"], cwd=os.path.join(AKAR, '..', '..', 'alat', 'browser'), capture_output=True, text=True).stdout.strip()
    try: return subprocess.run(['timeout', str(batas), 'node', os.path.join(AKAR, skrip), pw, '/usr/bin/google-chrome', d] + list(arg), capture_output=True, text=True, timeout=batas + 60).stdout
    finally: subprocess.run(['rm', '-rf', d])
def cari(d, kini):
    n = os.path.join(A, 'nimbrung-cari.json'); k = random.sample(KATA, 5); o = _node('riset.js', n, *k)
    if 'verifikasi' in o: d['rem'] = hari(); simpan(d); return []
    try:
        with open(n, encoding='utf-8') as f: x = json.load(f)
    except (OSError, ValueError): return []
    finally:
        if os.path.exists(n): os.remove(n)
    return [p for p in (urai_item(i, kini) for i in x) if p]
def urutan(p):
    """Laju suka; rumah tangga naik 1,3x, bertema daerah turun separuh (aturan skor_ts mesin nicho)."""
    from alat import tulis
    from jalan_post import RUMAH
    return p['suka'] / max(p['umur'], 1) * (1.3 if RUMAH.search(p['teks']) else 1) * (0.5 if tulis.lokal(p['teks']) else 1)
SILANG_HARI_NICHO = 7
def _kode(url):
    m = re.search(r'/post/([A-Za-z0-9_-]+)', url or ''); return m.group(1) if m else None
def utas_nicho(jalur=NICHO, hari=SILANG_HARI_NICHO):
    """26 Nov (pemilik "kok nicho sama lily nimbrung di post sama?"): utas yang sudah dibalas atau sedang diusulkan untuk nicho tidak
    dikartukan untuk Lily. -> {kode post}."""
    from alat import tulis
    try:
        c = sqlite3.connect('file:%s?mode=ro' % jalur, uri=True)
        batas = time.strftime('%Y-%m-%dT%H:%M', time.localtime(time.time() - hari * 86400))
        teks = [r[0] or '' for r in c.execute("SELECT catatan FROM post WHERE jenis IN ('nimbrung', 'balasan') AND terbit >= ?", (batas,))]
        teks += [r[0] or '' for r in c.execute("SELECT ts_url FROM usulan WHERE jenis = 'nimbrung' AND dibuat >= ?", (batas,))]
        c.close()
    except sqlite3.Error:
        return set()
    return {tulis.kode_post(u) for t in teks for u in re.findall(r'https?://\S+', t)} - {None}
def calon(daftar, sudah, sekar_boleh=True, a=AWAL):
    unik = {}
    for p in daftar:
        if p['akun'] == SEKAR and not sekar_boleh: continue
        if p['url'] not in sudah and _kode(p['url']) not in sudah and potensial(p, a) and p['suka'] >= unik.get(p['url'], p)['suka']: unik[p['url']] = p
    return sorted(unik.values(), key=lambda p: -urutan(p))
def pembaca_utas(d):
    """Pengganti tulis.baca_ts: baca utas tanpa login (tidak menyentuh Chrome nicho)."""
    from alat import tulis, waktu
    def f(conn, url, jalankan=None, sekarang=None, akun=None):
        sekarang = sekarang or waktu.sekarang()            # 25 Des: potret_utas tidak mengirim jam -> tiap potret gagal sejak 27 Nov
        g = os.path.join(A, 'nimbrung-foto'); subprocess.run(['rm', '-rf', g]); os.makedirs(g, 0o700)
        h = json.loads(_node('utas.js', url, g, batas=120) or '{}')
        if h.get('verifikasi'): d['rem'] = hari(); simpan(d); raise tulis.TsDilewati(url, 'verifikasi muncul')
        p = [x for x in (urai_item(i, sekarang) for i in h.get('post') or []) if x]
        utama = next((x for x in p if x['url'] == url), None)
        if not utama or not utama['teks']: raise tulis.TsDilewati(url, 'utas tidak terbaca')
        ubah = lambda x: {'url': x['url'], 'akun': x['akun'], 'teks': x['teks'], 'umur_menit': x['umur'], 'suka': x['suka'], 'balasan': x['balasan'], 'repost': 0, 'share': 0, 'media': x['media']}
        ts = dict(ubah(utama), views=None, sambungan=' / '.join(x['teks'] for x in p if x['akun'] == utama['akun'] and x['url'] != url and x['teks'])[:600]); k = [ubah(x) for x in p if x['url'] != url and x['terbit'] >= utama['terbit'] and x['akun'] not in (akun, utama['akun']) and x['teks']]
        for c in k: c['nyata'] = tulis.skor_nyata(c['suka'], c['balasan'])
        return ts, sorted(k, key=lambda c: -c['nyata'])
    return f
def lihat_foto(conn, url, ts, mata=None):
    """Foto / bingkai video utas (dipotret tanpa login oleh utas.js) dilihat model, sama seperti mesin nicho. -> deskripsi atau None (utas dilewati)."""
    from alat import tulis
    from alat.otak import OtakGagal, VertexGemini
    g = os.path.join(A, 'nimbrung-foto'); b = []
    for n in sorted(os.listdir(g))[:tulis.MAKS_GAMBAR] if os.path.isdir(g) else []:
        with open(os.path.join(g, n), 'rb') as f: x = f.read(tulis.MAKS_BYTE_GAMBAR + 1)
        if 0 < len(x) <= tulis.MAKS_BYTE_GAMBAR: b.append(('image/jpeg', x))
    if not b: return None
    try: h = (mata or VertexGemini()).tanya(tulis.SISTEM_LIHAT, 'Teks post: "%s"\nJenis media: %s' % ((ts.get('teks') or '')[:400], ts.get('media')), gambar=b)
    except OtakGagal: return None
    finally: subprocess.run(['rm', '-rf', g])
    t = re.sub(r'\s+', ' ', h.get('teks') or '').strip()
    return None if not t or 'TIDAK JELAS' in t.upper()[:40] else t[:500]
def pahami(conn, ts, komentar):
    """Konteks obrolan wajib terbaca; model gagal = dilewati (daftar kata saja tidak cukup untuk topik yang kini dibuka)."""
    from alat import tulis
    h = tulis.pahami_konteks(conn, ts, komentar)
    if not h: raise tulis.TsDilewati(ts['url'], 'konteks tidak terbaca')
    return h
def wa(*pesan):
    """Bubble WA mentah (tanpa awalan label) supaya teks balasan bisa langsung disalin dari HP."""
    from alat import waktu
    c = sqlite3.connect(NICHO, timeout=20)
    for t in pesan: c.execute("INSERT INTO kabar (dibuat, akun, teks, kunci, status) VALUES (?, 'goresanlily', ?, 'lily_nimbrung', 'antre')", (waktu.iso(waktu.sekarang()), t))
    c.commit(); c.close()
def ukur(conn, k, t):
    """Balasan Lily yang benar-benar dikirim pemilik, dibaca lewat API resmi (me/replies), dicocokkan ke usulan -> post + angka. -> baris laporan."""
    from alat import waktu
    d = baca(); punya = {x['id'] for x in k.riwayat()}; b = []
    try: h = k.panggil('me/replies', 'GET', t, fields='id,text,timestamp,root_post', limit=50).get('data', [])
    except k.Galat as e: return ['baca balasan gagal: %s' % str(e)[:80]]
    for x in h:
        if ((x.get('root_post') or {}).get('id')) in punya: continue
        w = waktu.urai(re.sub(r'\+0000$', '+00:00', x['timestamp'])).astimezone(waktu.WIB); jam = (waktu.sekarang() - w).total_seconds() / 3600
        if not 20 <= jam <= 72: continue
        kata = lambda s: set(re.findall(r'\w+', (s or '').lower())); z = kata(x.get('text'))
        u = max(d['usul'], key=lambda u: len(kata(u['teks']) & z) / max(len(kata(u['teks']) | z), 1), default=None)
        if not u or len(kata(u['teks']) & z) / max(len(kata(u['teks']) | z), 1) < 0.5: u = None
        try: v = {y['name']: (y.get('values') or [{}])[0].get('value') for y in k.panggil(x['id'] + '/insights', 'GET', t, metric='views,likes,replies').get('data', [])}
        except k.Galat as e: b.append('angka balasan gagal: %s' % str(e)[:60]); continue
        conn.execute("INSERT OR IGNORE INTO post (id, jenis, teks, terbit, penulis, catatan) VALUES (?, 'nimbrung', ?, ?, ?, ?)", (x['id'], x.get('text') or '', waktu.iso(w), 'mesin-lily' if u else 'manusia',
                     json.dumps({'url': u['url'], 'umur': u['umur'], 'suka': u['suka'], 'balasan': u['balasan']}) if u else None))
        conn.execute("INSERT OR IGNORE INTO angka (post_id, dicatat, umur_menit, views, suka, balasan, sumber) VALUES (?,?,?,?,?,?,'api')", (x['id'], waktu.iso(waktu.sekarang()), int(jam * 60), v.get('views'), v.get('likes'), v.get('replies')))
        b.append('nimbrung %d jam: %s views, %s suka | "%s"' % (jam, v.get('views'), v.get('likes'), (x.get('text') or '')[:50]))
    conn.commit(); return b
def layak(h):
    u = [x for x in h['lolos'] if not x.get('politik') and (x['skor'].get('peluang') or 0) >= PELUANG_MIN and len(x['teks']) <= 300 and not AKU.search(x['teks'])]
    return max(u, key=lambda x: (x['skor'].get('peluang') or 0, x['skor'].get('arousal') or 0)) if u else None
def main():
    from alat import db, tulis, waktu
    import harian
    d = baca(); sk = harian.baca(harian.S); kenapa = boleh(d, sk)
    if kenapa: return print('tidak jalan:', kenapa)
    # 17 Des (pemilik "jangan2 karena nulis banyak tapi ditolak semua"): jatah kirim otomatis hari ini habis = berhenti menulis.
    # 10-16 Des: 346 draf nimbrung Lily -> 33 terkirim; kartu manual di luar jatah hampir tidak pernah ditempel (3 dalam 30 hari).
    if sk.get('nimbrung_otomatis') and sum(1 for x in d.get('kirim', []) if hari(x['waktu']) == hari()) >= KIRIM_HARI:
        return print('tidak jalan: jatah kirim otomatis hari ini habis')
    kini = waktu.sekarang(); sudah = {x['url'] for x in d['usul'] + d['coba']} | utas_nicho()
    mentah = cari(d, kini)
    if d.get('rem') == hari(): return wa('goresanlily · nimbrung: Threads minta verifikasi saat mencari, jadi berhenti sampai besok.')
    sekar = not any('/@%s/' % SEKAR in x['url'] and time.time() - x['waktu'] < SEKAR_HARI * 86400 for x in d['usul'])
    c = calon(mentah + dari_radar(kini), sudah, sekar, kalibrasi(d)); print('terbaca', len(mentah), '| potensial', len(c), flush=True)
    if not c: return
    conn = db.buka(os.environ['NICHO_DB']); harian.selaraskan(conn); harian.pasang_bank(); tulis.baca_ts = pembaca_utas(d)
    for p in c[:MAKS_COBA]:
        d['coba'] = (d['coba'] + [{'url': p['url'], 'waktu': time.time()}])[-300:]; simpan(d)
        try: h = tulis.jalankan_nimbrung(conn, p['url'], per_penulis=2, putaran=2, pemeriksa=tulis.pemeriksa_bawaan(conn), lihat=lihat_foto, pahami=pahami)
        except (tulis.TsDilewati, ValueError) as e: print('dilewati', str(e)[:140], flush=True); continue
        tulis.tandai_politik(conn, h['lolos'], h['ts']['teks']); x = layak(h)
        print('draf', len(h['semua']), '| lolos', len(h['lolos']), '| layak', bool(x), '|', p['url'], flush=True)
        if not x: continue
        umur = round((waktu.sekarang() - waktu.urai(p['terbit'])).total_seconds() / 60)
        alasan = otomatis(d, harian.baca(harian.S))
        if alasan is None:
            k = kirim_browser(p['url'], x['teks'])
            if k.get('terkirim'):
                d['kirim'] = (d.get('kirim', []) + [{'url': p['url'], 'waktu': time.time()}])[-300:]
                d['usul'] = (d['usul'] + [{'url': p['url'], 'waktu': time.time(), 'umur': umur, 'suka': p['suka'], 'balasan': p['balasan'], 'teks': x['teks'], 'skor': x['skor'], 'otomatis': True}])[-300:]; simpan(d)
                wa('goresanlily · NIMBRUNG TERKIRIM otomatis: utas %d menit, %d suka, %d balasan (peluang %s)\n%s\n\n%s' % (umur, p['suka'], p['balasan'], x['skor'].get('peluang'), p['url'], x['teks']))
                return print('terkirim otomatis', p['url'])
            d['rem_kirim'] = time.time(); simpan(d)
            g = str(k.get('galat') or 'tidak terbukti terkirim')[:160]
            wa('goresanlily · nimbrung otomatis gagal (%s). Berhenti %d jam; kartu manual di bawah.%s' % (g, REM_KIRIM_JAM, ' Chrome Lily belum login/akun lain.' if re.search(r'akun|login|log in', g, re.I) else ''))
            print('kirim otomatis gagal:', g, flush=True)
        # 29 Nov (pemilik "beneran komen di komentar orang ga di post nya langsung?"): kutipan = ISI POST yang dibalas, diberi label
        wa('goresanlily · NIMBRUNG%s: utas %d menit, %d suka, %d balasan (peluang %s).\nKomentar LANGSUNG di post ini (bukan membalas komentar orang) '
           'sebagai @goresanlily; draf Lily ada di bubble berikutnya. Lewat 30 menit lebih baik dilewati.\n%s\n\nIsi post yang dibalas: "%s"' % (
            ' (topik sensitif, baca dulu)' if h['ts'].get('sensitif') else '', umur, p['suka'], p['balasan'], x['skor'].get('peluang'), p['url'], (h['ts'].get('teks_asli') or h['ts']['teks'])[:220] + (' [%s: %s]' % (h['ts']['media'], h['ts']['terlihat'][:140]) if h['ts'].get('terlihat') else '')), x['teks'])
        d['usul'] = (d['usul'] + [{'url': p['url'], 'waktu': time.time(), 'umur': umur, 'suka': p['suka'], 'balasan': p['balasan'], 'teks': x['teks'], 'skor': x['skor']}])[-300:]; simpan(d)
        return print('diusulkan', p['url'])
if __name__ == '__main__': main()
