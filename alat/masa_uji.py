"""MASA UJI kaizen (pemilik 17 Des: "aku dapat kerangka berpikir terbaru coba kamu adaptasi ... dan pasang di mesin kita").

Kerangka "Panduan prompt riset pasar dan ekosistem konten" (Mukhlish Nur Ridwan, 13 Des 2026), docs/rujukan/kerangka-riset-pasar.md:
- "Tulis ambang sebelum melihat hasil": tiap perubahan kaizen membawa `.kaizen/uji.json` berisi SATU area, ukuran, ambang lolos & gagal,
  dan n kiriman matang yang ditunggu. Ambang tidak bisa diubah sesudahnya (tersimpan di tabel `uji_kaizen` saat terpasang).
- "Kunci yang terbukti, ubah satu hal": selama masa uji suatu area belum selesai, perubahan lain di area itu ditolak kode.
  Audit 17 Des: 6 perubahan dalam 7 malam (10-16 Des), dua di nimbrung nicho berurutan (11 & 12 Des), sehingga efeknya tidak terbaca.
- "Satu konten = satu titik; simpulan sesudah minimal lima": vonis hanya dari kiriman berumur >= 24 jam, n minimal per area.
- "Bandingkan pada umur sama": views diambil pada umur >= 24 jam untuk sesudah DAN sebelum.

Audit 22 Des (pemilik: "kalau kaizen bikin turun namanya bukan kaizen ... audit lah perbaiki mesinnya"): aturan vonis lama (median n
kiriman sesudah vs n sebelum, ambang 1,3x / 0,8x) diuji pada riwayat TANPA perubahan apa pun (17 Nov-21 Des): nimbrung nicho 41%
"LOLOS" palsu dan 39% "GAGAL" palsu (216 titik), post nicho 35%/35% (31 titik), Lily 45-50% / 22-28%. Vonis "GAGAL" b94b121 (422 -> 295)
adalah derau: terhadap 30-45 kiriman sebelumnya hasilnya seimbang (0,52-0,57). Views berekor panjang, median belasan kiriman melompat sendiri.
Aturan baru = peluang menang berpasangan (Mann-Whitney): dari semua pasangan (kiriman sesudah, kiriman sebelum), berapa bagian yang
sesudahnya lebih tinggi. LOLOS >= 0,70, GAGAL <= 0,30, dengan n sesudah dan jendela sebelum per area di AREA. Pada riwayat yang sama vonis
palsu 0-3% (nimbrung nicho 30 vs 45: 0%/0%; post 12 vs 20: 11-12% lolos palsu, 0% gagal palsu). Harganya: hanya efek besar yang
tertangkap (kenaikan 2x tertangkap 27-82%), jadi perubahan kecil tidak akan pernah "terbukti" dan area terkunci lebih lama.
`lolos_rasio`/`gagal_rasio` di uji.json tetap dicatat sebagai harapan penulisnya, tetapi tidak lagi menentukan vonis.

Area 'perbaikan' = bug/galat yang tidak mengubah isi kiriman: tidak membuka masa uji dan tidak diblokir.
"""
import json
import statistics

from alat import waktu

AREA = {      # area -> (akun, jenis kiriman, n sesudah minimal, n jendela sebelum)
    'post_nicho': ('nicho', ('post',), 12, 20),
    'nimbrung_nicho': ('nicho', ('nimbrung',), 30, 45),
    'post_lily': ('lily', ('post',), 12, 20),
    'nimbrung_lily': ('lily', ('nimbrung',), 20, 30),
}
MENANG_LOLOS, MENANG_GAGAL = 0.70, 0.30
BEBAS = 'perbaikan'
UMUR_MATANG_MENIT = 1440
N_MAKS = 40
SKEMA = """CREATE TABLE IF NOT EXISTS uji_kaizen (
    id INTEGER PRIMARY KEY AUTOINCREMENT, commit_h TEXT, mulai TEXT NOT NULL, area TEXT NOT NULL, ubah TEXT, hipotesis TEXT,
    lolos_rasio REAL, gagal_rasio REAL, n INTEGER, status TEXT NOT NULL DEFAULT 'berjalan', median_sebelum REAL,
    median_sesudah REAL, n_sesudah INTEGER, vonis_pada TEXT, catatan TEXT)"""


def menang(sebelum, sesudah):
    """Bagian pasangan (sesudah, sebelum) yang sesudahnya lebih tinggi; seri dihitung setengah. 0,5 = tidak ada beda."""
    if not sebelum or not sesudah:
        return None
    return sum((y > x) + 0.5 * (y == x) for x in sebelum for y in sesudah) / (len(sebelum) * len(sesudah))


def perlu(u):
    """n kiriman matang yang ditunggu: masa uji lama (n 6/15) ikut minimal baru."""
    return max(int(u['n'] or 0), AREA[u['area']][2])


def siapkan(conn):
    conn.execute(SKEMA)
    conn.commit()


def baca_rencana(teks):
    """Isi `.kaizen/uji.json` -> (rencana dict, None) atau (None, alasan tolak)."""
    try:
        r = json.loads(teks or '')
    except ValueError:
        return None, 'uji.json tidak ada atau bukan JSON (wajib: area, ubah, hipotesis, lolos_rasio, gagal_rasio, n)'
    if not isinstance(r, dict):
        return None, 'uji.json harus objek'
    a = r.get('area')
    if a == BEBAS:
        return ({'area': BEBAS, 'ubah': str(r.get('ubah') or '')[:300]}, None) if r.get('ubah') else (None, 'uji.json perbaikan: isi "ubah"')
    if a not in AREA:
        return None, 'area uji tidak dikenal: %r (pilih satu: %s, atau %s)' % (a, ', '.join(AREA), BEBAS)
    try:
        lo, ga, n = float(r['lolos_rasio']), float(r['gagal_rasio']), int(r.get('n') or AREA[a][2])
    except (KeyError, TypeError, ValueError):
        return None, 'uji.json: lolos_rasio, gagal_rasio (angka) wajib'
    if not (1.0 < lo <= 3.0 and 0.3 <= ga < 1.0):
        return None, 'ambang uji tidak masuk akal: lolos_rasio harus 1-3 (>1), gagal_rasio 0,3-1 (<1)'
    if n < AREA[a][2] or n > N_MAKS:
        return None, 'n uji %s minimal %d, maksimal %d' % (a, AREA[a][2], N_MAKS)
    if not r.get('ubah') or not r.get('hipotesis'):
        return None, 'uji.json: "ubah" (satu hal yang diubah) dan "hipotesis" wajib diisi'
    return {'area': a, 'ubah': str(r['ubah'])[:300], 'hipotesis': str(r['hipotesis'])[:300], 'lolos_rasio': lo, 'gagal_rasio': ga, 'n': n}, None


def views_matang(conn, jenis, sejak=None, sebelum=None, n=N_MAKS):
    """Views tertinggi tiap kiriman yang sudah tercatat pada umur >= 24 jam. sejak/sebelum: batas waktu terbit (ISO)."""
    q = ("SELECT (SELECT MAX(a.views) FROM angka a WHERE a.post_id = p.id AND a.umur_menit >= ?) AS v FROM post p "
         "WHERE p.jenis IN (%s)" % ','.join('?' * len(jenis)))
    arg = [UMUR_MATANG_MENIT] + list(jenis)
    if sejak:
        q += ' AND p.terbit >= ?'
        arg.append(sejak)
    if sebelum:
        q += ' AND p.terbit < ?'
        arg.append(sebelum)
    q += ' ORDER BY p.terbit %s' % ('ASC' if sejak else 'DESC')
    return [r[0] for r in conn.execute(q, arg) if r[0] is not None][:n]


def terbuka(conn):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'uji_kaizen'").fetchone():
        return []
    return [dict(zip([c[0] for c in conn.execute('SELECT * FROM uji_kaizen LIMIT 0').description], r))
            for r in conn.execute("SELECT * FROM uji_kaizen WHERE status = 'berjalan' ORDER BY id").fetchall()]


def area_sibuk(conn, akun_db, area):
    """-> alasan menolak bila area masih dalam masa uji, atau None."""
    for u in terbuka(conn):
        if u['area'] != area:
            continue
        c = akun_db.get(AREA[area][0])
        k = len(views_matang(c, AREA[area][1], sejak=u['mulai'], n=perlu(u))) if c is not None else 0
        return 'area %s masih masa uji sejak %s (%s): %d/%d kiriman matang. Ubah satu hal, tunggu vonisnya' % (
            area, waktu.urai(u['mulai']).strftime('%d/%m'), u['commit_h'], k, perlu(u))
    return None


def catat(conn, rencana, commit_h, mulai=None):
    if rencana['area'] == BEBAS:
        return None
    siapkan(conn)
    cur = conn.execute('INSERT INTO uji_kaizen (commit_h, mulai, area, ubah, hipotesis, lolos_rasio, gagal_rasio, n) VALUES (?,?,?,?,?,?,?,?)',
                       (commit_h, mulai or waktu.iso(waktu.sekarang()), rencana['area'], rencana['ubah'], rencana['hipotesis'],
                        rencana['lolos_rasio'], rencana['gagal_rasio'], rencana['n']))
    conn.commit()
    return cur.lastrowid


def vonis(conn, akun_db, sekarang=None):
    """-> [teks] (lihat vonis_rinci)."""
    return [v['teks'] for v in vonis_rinci(conn, akun_db, sekarang)]


def vonis_rinci(conn, akun_db, sekarang=None):
    """Masa uji yang sudah punya n kiriman matang -> LOLOS / GAGAL / TIDAK JELAS menurut peluang menang berpasangan (ambang tetap di
    kode, bukan pilihan sesi kaizen). -> [{'teks', 'hasil', 'commit', 'area'}]"""
    sekarang = sekarang or waktu.sekarang()
    keluar = []
    for u in terbuka(conn):
        akun, jenis, _, n_sebelum = AREA[u['area']]
        c = akun_db.get(akun)
        if c is None:
            continue
        sesudah = views_matang(c, jenis, sejak=u['mulai'], n=perlu(u))
        if len(sesudah) < perlu(u):
            continue
        sebelum = views_matang(c, jenis, sebelum=u['mulai'], n=n_sebelum)
        ms, mb = statistics.median(sesudah), (statistics.median(sebelum) if sebelum else None)
        m = menang(sebelum, sesudah) if len(sebelum) >= n_sebelum // 2 else None
        hasil = 'TIDAK JELAS' if m is None else 'LOLOS' if m >= MENANG_LOLOS else 'GAGAL' if m <= MENANG_GAGAL else 'TIDAK JELAS'
        conn.execute("UPDATE uji_kaizen SET status = ?, median_sebelum = ?, median_sesudah = ?, n_sesudah = ?, vonis_pada = ? WHERE id = ?",
                     (hasil.lower().replace(' ', '_'), mb, ms, len(sesudah), waktu.iso(sekarang), u['id']))
        arti = {'LOLOS': 'terbukti naik, dikunci', 'GAGAL': 'terbukti turun', 'TIDAK JELAS': 'tidak terbukti naik atau turun; dibiarkan'}[hasil]
        keluar.append({'hasil': hasil, 'commit': u['commit_h'], 'area': u['area'], 'teks':
                       'MASA UJI %s (%s, %s): %s (%s). Dari tiap 100 pasangan kiriman sesudah vs sebelum, yang sesudah lebih tinggi %s '
                       '(lolos >= %d, gagal <= %d). Median views 24 jam %g (n %d) vs sebelumnya %s (n %d).' % (
                           u['area'], u['commit_h'], u['ubah'][:80], hasil, arti, '-' if m is None else '%d' % round(m * 100),
                           MENANG_LOLOS * 100, MENANG_GAGAL * 100, ms, len(sesudah), '-' if mb is None else '%g' % mb, len(sebelum))})
    conn.commit()
    return keluar


def ringkas_terbuka(conn, akun_db):
    """Untuk bahan.json sesi kaizen: area yang sedang dikunci."""
    h = []
    for u in terbuka(conn):
        c = akun_db.get(AREA[u['area']][0])
        h.append({'area': u['area'], 'commit': u['commit_h'], 'mulai': u['mulai'], 'ubah': u['ubah'], 'n': perlu(u),
                  'matang': len(views_matang(c, AREA[u['area']][1], sejak=u['mulai'], n=perlu(u))) if c is not None else 0})
    return h
