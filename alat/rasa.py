"""Rasa pemilik atas kiriman (pemilik 26 Nov: "aneh dan cringe ... ini beneran kaizen?"). Balas WA "cringe" / "aneh" / "oke" / "bagus",
boleh diikuti "nicho" atau "lily" -> dicatat di DB akun itu untuk kiriman TERAKHIR akun tersebut, lalu dipakai penulis sebagai contoh selera
(usulan.contoh_selera). Tanpa nama akun = kiriman yang paling baru di antara keduanya.
28 Nov (pemilik: "yg kubilang cringe tu draft komen nya", tercatat ke post): draf JAWABAN komentar (kartu "JAWAB LILY #N" & jawaban nicho)
ikut jadi kandidat, sasaran = kartu paling baru yang dilihat pemilik; "cringe lily 2" = jawaban Lily #2. Contoh jawaban (jenis 'jawab')
dibaca penulis jawaban (alat/jawab.py, persona/lily/jawab.py)."""
import json
import os
import re
import sqlite3
import time

from alat import waktu

POLA = re.compile(r'^\s*(cringe|aneh|oke|bagus)(?:\s+(nicho|lily))?(?:\s+#?(\d+))?\s*[.!]*\s*$', re.I)
BURUK = ('cringe', 'aneh', 'tolak')         # 'tolak' = label otomatis dari penolakan pemilik (28 Nov)
LILY_DIR = os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily')


def siapkan(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS rasa (waktu TEXT NOT NULL, jenis TEXT, teks TEXT NOT NULL, nilai TEXT NOT NULL)')


def catat(conn, jenis, teks, nilai):
    siapkan(conn)
    conn.execute('INSERT INTO rasa (waktu, jenis, teks, nilai) VALUES (?, ?, ?, ?)', (waktu.iso(waktu.sekarang()), jenis, teks, nilai))
    conn.commit()


def contoh(conn, jenis=None, n=4):
    """-> (disukai, ditolak) teks dari catatan rasa pemilik, terbaru dulu."""
    try:
        rows = conn.execute('SELECT teks, nilai FROM rasa WHERE (? IS NULL OR jenis = ?) ORDER BY waktu DESC LIMIT 40', (jenis, jenis)).fetchall()
    except sqlite3.Error:
        return [], []
    suka = [r[0] for r in rows if r[1] not in BURUK][:n]
    tolak = [r[0] for r in rows if r[1] in BURUK][:n]
    return suka, tolak


def teks_jawab(orang, jawab):
    return 'orang: "%s" -> jawab: "%s"' % (re.sub(r'\s+', ' ', orang or '')[:160], re.sub(r'\s+', ' ', jawab or ''))


def untuk_pesan(conn, jenis='jawab', n=4):
    """Selera pemilik untuk pesan penulis (JSON). {} bila belum ada catatan."""
    suka, tolak = contoh(conn, jenis, n)
    if not suka and not tolak:
        return {}
    return {'aturan': 'ditolak = dinilai pemilik cringe/aneh: jangan menulis pola seperti itu; disukai = tiru nadanya, bukan isinya',
            'ditolak': tolak, 'disukai': suka}


def terakhir_nicho(conn):
    calon = []
    r = conn.execute("SELECT jenis, teks, terbit FROM post WHERE teks IS NOT NULL AND terbit IS NOT NULL ORDER BY terbit DESC LIMIT 1").fetchone()
    if r:
        calon.append((r[0], r[1], waktu.urai(r[2]).timestamp()))
    try:
        j = conn.execute("SELECT teks, jawaban, dinilai FROM jawab WHERE jawaban IS NOT NULL AND jawaban != 'None' AND dinilai IS NOT NULL "
                         "ORDER BY dinilai DESC LIMIT 1").fetchone()
        if j:
            calon.append(('jawab', teks_jawab(j[0], j[1]), waktu.urai(j[2]).timestamp()))
    except sqlite3.Error:
        pass
    return max(calon, key=lambda x: x[2]) if calon else None


def jawab_lily(d=LILY_DIR):
    try:
        with open(os.path.join(d, 'jawab.json'), encoding='utf-8') as f:
            return json.load(f).get('usul', [])
    except (OSError, ValueError):
        return []


def terakhir_lily(d=LILY_DIR):
    calon = []
    try:
        with open(os.path.join(d, 'kiriman.jsonl'), encoding='utf-8') as f:
            calon += [('post', x['teks'], x['waktu']) for x in map(json.loads, f)]
    except (OSError, ValueError, KeyError):
        pass
    try:
        with open(os.path.join(d, 'nimbrung.json'), encoding='utf-8') as f:
            calon += [('nimbrung', x['teks'], x['waktu']) for x in json.load(f).get('usul', [])]
    except (OSError, ValueError, KeyError):
        pass
    calon += [('jawab', teks_jawab(x.get('orang'), x.get('balas')), float(x['waktu'])) for x in jawab_lily(d) if x.get('balas') and x.get('waktu')]
    return max(calon, key=lambda x: x[2]) if calon else None


def _kata(t):
    return set(re.findall(r'\w{3,}', (t or '').lower()))


def _calon_semua(conn, d=LILY_DIR):
    """[(akun, jenis, teks_dicatat, teks_dicocokkan, waktu)] untuk dicocokkan ke pesan yang di-reply pemilik."""
    c = []
    try:
        with open(os.path.join(d, 'kiriman.jsonl'), encoding='utf-8') as f:
            c += [('lily', 'post', x['teks'], x['teks'], float(x['waktu'])) for x in map(json.loads, f)]
    except (OSError, ValueError, KeyError):
        pass
    try:
        with open(os.path.join(d, 'rencana.json'), encoding='utf-8') as f:
            r = json.load(f)
        if r.get('teks'):
            c.append(('lily', 'post', r['teks'], r['teks'], time.time()))
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(d, 'nimbrung.json'), encoding='utf-8') as f:
            c += [('lily', 'nimbrung', x['teks'], x['teks'], x['waktu']) for x in json.load(f).get('usul', [])]
    except (OSError, ValueError, KeyError):
        pass
    c += [('lily', 'jawab', teks_jawab(x.get('orang'), x.get('balas')), x.get('balas'), float(x['waktu']))
          for x in jawab_lily(d) if x.get('balas') and x.get('waktu')]
    try:
        for j, t, w in conn.execute("SELECT jenis, teks, terbit FROM post WHERE teks IS NOT NULL AND terbit IS NOT NULL ORDER BY terbit DESC LIMIT 60"):
            c.append(('nicho', j, t, t, waktu.urai(w).timestamp()))
        for j, o, w in conn.execute("SELECT jenis, opsi, dibuat FROM usulan WHERE opsi IS NOT NULL ORDER BY id DESC LIMIT 20"):
            for x in json.loads(o or '[]'):
                t = x.get('teks') if isinstance(x, dict) else None
                if t:                             # jenis usulan (post/nimbrung) supaya contohnya dibaca penulis yang sama
                    c.append(('nicho', j, t, t, waktu.urai(w).timestamp()))
        for t, jw, w in conn.execute("SELECT teks, jawaban, dinilai FROM jawab WHERE jawaban IS NOT NULL AND jawaban != 'None' "
                                     "AND dinilai IS NOT NULL ORDER BY dinilai DESC LIMIT 30"):
            c.append(('nicho', 'jawab', teks_jawab(t, jw), jw, waktu.urai(w).timestamp()))
    except (sqlite3.Error, ValueError):
        pass
    return c


def _dari_tautan(conn, k, d):
    """Kartu lama berisi tautan saja ("POST LILY TERKIRIM https://.../post/KODE"): nicho dicocokkan lewat post.url, Lily lewat waktu
    kartu kabar yang memuat tautan itu (kiriman Lily tercatat <= 15 menit sebelum kartunya)."""
    m = re.search(r'https://www\.threads\.(?:com|net)/@([\w.]+)/post/([A-Za-z0-9_-]+)', k)
    if not m:
        return None
    akun, kode = m.group(1), m.group(2)
    try:
        if akun == 'nicho.thori':
            r = conn.execute("SELECT jenis, teks, terbit FROM post WHERE url LIKE ? AND teks IS NOT NULL", ('%/post/' + kode,)).fetchone()
            return ('nicho', (r[0], r[1], waktu.urai(r[2]).timestamp())) if r else None
        if akun == 'goresanlily':
            r = conn.execute("SELECT dibuat FROM kabar WHERE teks LIKE ? ORDER BY id LIMIT 1", ('%/post/' + kode + '%',)).fetchone()
            if not r:
                return None
            t = waktu.urai(r[0]).timestamp()
            calon = []
            with open(os.path.join(d, 'kiriman.jsonl'), encoding='utf-8') as f:
                calon = [x for x in map(json.loads, f) if -120 <= t - float(x['waktu']) <= 15 * 60]   # waktu kartu per menit
            x = max(calon, key=lambda x: float(x['waktu'])) if calon else None
            return ('lily', ('post', x['teks'], float(x['waktu']))) if x else None
    except (sqlite3.Error, OSError, ValueError, KeyError):
        return None
    return None


def dari_kutipan(conn, kutipan, d=LILY_DIR):
    """Pesan WA yang di-reply pemilik -> (akun, (jenis, teks, waktu)) atau None. 28 Nov (pemilik: "pake sistem reply aja ga sih?")."""
    k = (kutipan or '').strip()
    if not k:
        return None
    t = _dari_tautan(conn, k, d)
    if t:
        return t
    m = re.search(r'jawab(?:an)?\s+lily\s+#\s*(\d+)', k, re.I)             # kartu "JAWAB LILY #2 ..." / "jawaban Lily #2 dilewati."
    if m:
        y = next((y for y in jawab_lily(d) if str(y.get('nomor')) == m.group(1) and y.get('balas')), None)
        return ('lily', ('jawab', teks_jawab(y.get('orang'), y.get('balas')), float(y['waktu']))) if y else None
    akun = 'lily' if k.lower().startswith('goresanlily') else 'nicho' if k.lower().startswith('nicho.thori') else None
    kk, terbaik, skor = _kata(k), None, 0.0
    for a, jenis, catat_teks, cocok, w in _calon_semua(conn, d):
        if akun and a != akun:
            continue
        kc = _kata(cocok)
        if len(kc) < 3:
            continue
        s = len(kk & kc) / len(kc)                   # seberapa utuh teks kiriman itu ada di pesan yang di-reply
        if s > skor or (s == skor and terbaik and w > terbaik[1][2]):
            terbaik, skor = (a, (jenis, catat_teks, w)), s
    return terbaik if skor >= 0.6 else None


def catat_lily(d, jenis, teks, nilai):
    c = sqlite3.connect(os.path.join(d, 'lily.db'), timeout=20)
    try:
        catat(c, jenis, teks, nilai)
    finally:
        c.close()


# ---------- label otomatis (28 Nov, pemilik: "kalau ku tolak berarti jelek kalau view bagus berarti bagus") ----------

def tolak_post_lily(d=LILY_DIR):
    """WA "tolak lily": rencana post yang dibatalkan = contoh yang ditolak."""
    try:
        with open(os.path.join(d, 'rencana.json'), encoding='utf-8') as f:
            r = json.load(f)
    except (OSError, ValueError):
        return None
    if r.get('teks') and not r.get('dikirim'):
        catat_lily(d, 'post', r['teks'], 'tolak')
        return r['teks']
    return None


def tolak_jawab_lily(nomor, d=LILY_DIR):
    """WA "lewati lily N": draf jawaban #N = contoh yang ditolak."""
    y = next((y for y in jawab_lily(d) if str(y.get('nomor')) == str(nomor) and y.get('balas')), None)
    if y:
        catat_lily(d, 'jawab', teks_jawab(y.get('orang'), y.get('balas')), 'tolak')
    return y


def bagus_dari_angka(conn, ambang=200):
    """Jawaban komentar nicho yang tembus `ambang` views = contoh disukai untuk penulis jawaban (post & nimbrung sudah lewat buku
    pemenang `tulis.pemenang_sendiri`). -> jumlah yang baru dicatat."""
    siapkan(conn)
    ada = {r[0] for r in conn.execute("SELECT teks FROM rasa WHERE nilai = 'bagus_angka'")}
    try:
        rows = conn.execute("SELECT j.teks, p.teks, MAX(a.views) FROM post p JOIN jawab j ON j.post_id = p.id JOIN angka a ON a.post_id = p.id "
                            "WHERE p.jenis = 'balasan' GROUP BY p.id HAVING MAX(a.views) >= ?", (ambang,)).fetchall()
    except sqlite3.Error:
        return 0
    n = 0
    for orang, jw, v in rows:
        t = teks_jawab(orang, jw)
        if t not in ada:
            catat(conn, 'jawab', t, 'bagus_angka')
            n += 1
    return n


# ---------- penalaran sasaran dengan model (28 Nov, pemilik: "pake ai aja deh buat nalar mana yg di maksud") ----------

SISTEM_NALAR = (
    'Kamu membantu mesin memahami maksud pemilik akun di WhatsApp. Pemilik menilai SATU kiriman atau draf (post, nimbrung, jawaban '
    'komentar) dengan kata seperti cringe/aneh/oke/bagus. Tentukan kandidat mana yang ia nilai. Bukti terkuat: pesan yang ia reply '
    '(bila ada); lalu kartu WA terakhir yang ia lihat sebelum menilai; lalu urutan waktu. Kartu "dilewati/terkirim/dicatat" merujuk '
    'ke kiriman yang disebutnya. Bila ragu, yakin rendah. Jawab HANYA JSON: {"no": <nomor kandidat atau null>, "yakin": 0..1, '
    '"alasan": "<= 15 kata"}')
YAKIN_MIN = 0.7


def kandidat_terbaru(conn, d=LILY_DIR, jam=48, n=20):
    batas, lihat, keluar = time.time() - jam * 3600, set(), []
    for akun, jenis, catat_teks, cocok, w in sorted(_calon_semua(conn, d), key=lambda x: -x[4]):
        if w < batas or (akun, catat_teks) in lihat:
            continue
        lihat.add((akun, catat_teks))
        keluar.append({'akun': akun, 'jenis': jenis, 'teks': catat_teks, 'waktu': w})
        if len(keluar) >= n:
            break
    return keluar


def kartu_terakhir(conn, n=8):
    try:
        return [{'jam': w[11:16], 'teks': re.sub(r'\s+', ' ', t)[:220]} for w, t in
                conn.execute("SELECT dibuat, teks FROM kabar ORDER BY id DESC LIMIT ?", (n,)).fetchall()][::-1]
    except sqlite3.Error:
        return []


def nalar(otak, conn, pesan, kutipan, kandidat):
    """-> (kandidat terpilih | None, yakin, alasan). Galat model diteruskan (pemanggil memakai cara lama)."""
    from alat.otak import ambil_json
    data = {'pesan_pemilik': pesan, 'pesan_yang_direply': kutipan or None, 'kartu_wa_terakhir': kartu_terakhir(conn),
            'kandidat': [{'no': i + 1, 'akun': x['akun'], 'jenis': x['jenis'], 'jam': time.strftime('%d/%m %H.%M', time.localtime(x['waktu'])),
                          'teks': re.sub(r'\s+', ' ', x['teks'])[:240]} for i, x in enumerate(kandidat)]}
    h = ambil_json(otak.tanya(SISTEM_NALAR, json.dumps(data, ensure_ascii=False), keperluan='rasa')['teks'])
    h = h if isinstance(h, dict) else {}
    no, yakin = h.get('no'), float(h.get('yakin') or 0)
    x = kandidat[int(no) - 1] if isinstance(no, int) and 1 <= no <= len(kandidat) else None
    return x, yakin, str(h.get('alasan') or '')[:120]


def tangani(conn, teks, lily_dir=LILY_DIR, kutipan=None, otak=None):
    """-> (balasan WA, akun) atau None bila bukan pesan rasa."""
    m = POLA.match(teks or '')
    if not m:
        return None
    nilai, akun, nomor = m.group(1).lower(), (m.group(2) or '').lower(), m.group(3)
    cara = ' (dari pesan yang kamu reply)'
    dari = dari_kutipan(conn, kutipan, lily_dir) if kutipan and not nomor else None
    if otak is not None and not nomor and not (dari and _dari_tautan(conn, kutipan or '', lily_dir)):
        # 28 Nov: model menalar sasaran dari pesan yang di-reply, kartu WA terakhir, dan kandidat 48 jam; tautan post tetap pasti
        try:
            kandidat = [x for x in kandidat_terbaru(conn, lily_dir) if not akun or x['akun'] == akun]
            x, yakin, alasan = nalar(otak, conn, teks, kutipan, kandidat)
        except Exception:                         # noqa: BLE001  model gagal -> cara lama di bawah
            yakin = None
        if yakin is not None:
            if not x or yakin < YAKIN_MIN:
                return ('belum yakin "%s" itu untuk kiriman yang mana (%s), jadi belum kucatat. Reply langsung ke kartu yang berisi teksnya, '
                        'atau ketik "%s lily <nomor>" untuk jawaban Lily #nomor.' % (nilai, alasan or 'kandidat mirip', nilai)), (akun or 'lily')
            dari = (x['akun'], (x['jenis'], x['teks'], x['waktu']))
            cara = ' (ditalar: %s)' % alasan if alasan else ' (ditalar)'
    if kutipan and not nomor and not dari:
        # 28 Nov: pemilik menunjuk pesan tertentu tetapi tidak cocok dengan kiriman mana pun -> JANGAN menebak "yang terakhir"
        # (dua kali salah sasaran hari ini); tidak mencatat apa pun.
        return ('pesan yang kamu reply tidak bisa kucocokkan dengan kiriman mana pun, jadi tidak kucatat. Reply ke kartu yang berisi '
                'teks post/draf, atau ketik "%s lily <nomor>" untuk jawaban Lily #nomor.' % nilai), (akun or 'lily')
    if dari:                                      # reply ke kartu/bubble tertentu: sasaran pasti, mengalahkan tebakan "terakhir"
        akun, x = dari
    elif nomor:                                     # "cringe lily 2" = draf jawaban Lily #2 (nomor kartu hanya ada di Lily)
        akun = 'lily'
        x = next((('jawab', teks_jawab(y.get('orang'), y.get('balas')), float(y['waktu'])) for y in jawab_lily(lily_dir)
                  if str(y.get('nomor')) == nomor and y.get('balas')), None)
        if not x:
            return 'jawaban Lily #%s tidak ditemukan.' % nomor, akun
    else:
        n, li = terakhir_nicho(conn), terakhir_lily(lily_dir)
        if not akun:
            akun = 'lily' if li and (not n or li[2] > n[2]) else 'nicho'
        x = li if akun == 'lily' else n
    if not x:
        return 'belum ada kiriman %s untuk dinilai.' % akun, akun
    if akun == 'lily':
        c = sqlite3.connect(os.path.join(lily_dir, 'lily.db'), timeout=20)
        try:
            catat(c, x[0], x[1], nilai)
        finally:
            c.close()
    else:
        catat(conn, x[0], x[1], nilai)
    jam = time.strftime('%d/%m %H.%M', time.localtime(x[2]))
    jenis = ('draf jawaban komentar' if x[0] == 'jawab' else x[0]) + (cara if dari else '')
    return 'dicatat "%s" untuk %s %s %s: %s. Penulis %s akan memakainya sebagai contoh %s. Salah sasaran? balas "%s lily <nomor>" untuk jawaban Lily #nomor.' % (
        nilai, akun, jenis, jam, re.sub(r'\s+', ' ', x[1])[:120], 'jawaban' if x[0] == 'jawab' else 'post', 'yang dihindari' if nilai in BURUK else 'yang disukai',
        nilai), akun
