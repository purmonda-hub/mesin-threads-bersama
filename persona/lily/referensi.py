"""Kumpulan referensi post berhasil tema rumah tangga (pemilik 24 Nov: "minimal 100 referensi post berhasil", "yang trend sebagai base postingan kita").
Hasil di ~/.config/threads-goresanlily/referensi.json (teks orang, privat, tidak masuk repo). Dipakai sebagai CONTOH CARA bercerita; isi dan kalimatnya
dilarang disalin (jalan_post menolak draf yang berbagi >= 5 kata berurutan)."""
import json, os, re, sqlite3, statistics as st, sys
A = os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'); NICHO = os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db')
RUMAH = re.compile(r'\b(suami|istri|ibu|mertua|menantu|anak|masak|dapur|belanja|rumah|nikah|pacar|selingkuh|cemburu|insecure|resign|keluarga|bapak|papa)\b', re.I)
def angka(x):
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*(rb|jt|k|m)?', x.strip().lower())
    if not m: return None
    v, s = m.groups(); return int(float(v.replace(',', '.')) * {'rb': 1e3, 'k': 1e3, 'jt': 1e6, 'm': 1e6}[s]) if s else int(re.sub(r'[.,]', '', v))
def kumpul(berkas, tulis, minimal=500):
    R = {}
    for f in berkas:
        for x in json.load(open(f, encoding='utf-8')):
            if not x.get('url'): continue
            b = [l.strip() for l in (x['teks'] or '').split('\n') if l.strip()]; ek = []
            while b and angka(b[-1]) is not None: ek.insert(0, angka(b.pop()))
            R.setdefault(x['url'], dict(akun=x['url'].split('/@')[-1].split('/')[0], teks='\n'.join(b[2:]), suka=ek[0] if ek else 0, balasan=ek[1] if len(ek) > 1 else 0, waktu=x['waktu'], asal='cari'))
    n = sqlite3.connect('file:%s?mode=ro' % NICHO, uri=True); n.row_factory = sqlite3.Row
    for r in n.execute('SELECT url, akun, teks, MAX(suka) suka, balasan, terbit, centang FROM radar WHERE teks IS NOT NULL AND length(teks) > 25 GROUP BY url HAVING MAX(suka) >= ?', (minimal,)):
        if not r['centang'] and r['url'] not in R: R[r['url']] = dict(akun=r['akun'], teks=r['teks'], suka=r['suka'], balasan=r['balasan'] or 0, waktu=r['terbit'], asal='radar')
    bersih, akun = [], {}
    for x in sorted(R.values(), key=lambda v: -v['suka']):
        if x['suka'] < minimal or len(x['teks']) < 40 or not RUMAH.search(x['teks']) or tulis.bertema_politik(x['teks']) or any(k in x['teks'].lower() for k in tulis.KATA_HINDARI): continue
        if akun.get(x['akun'], 0) >= 2: continue                # satu akun viral tidak mendominasi
        akun[x['akun']] = akun.get(x['akun'], 0) + 1; bersih.append(x)
    return bersih
def ringkas(r):
    p = [len(x['teks']) for x in r]; kal = [len([k for k in re.split(r'[.!?\n]+', x['teks']) if k.strip()]) for x in r]
    f = lambda p_: round(100 * sum(bool(re.search(p_, x['teks'], re.I)) for x in r) / len(r))
    return {'n': len(r), 'panjang_median': st.median(p), 'kalimat_median': st.median(kal), 'dialog_persen': f(r'["“”]'), 'orang_pertama_persen': f(r'\b(aku|gue|gw|saya)\b'),
            'penutup_tanya_persen': round(100 * sum(x['teks'].rstrip().endswith('?') for x in r) / len(r))}
if __name__ == '__main__':
    from alat import tulis
    r = kumpul(sys.argv[1:], tulis); o = os.path.join(A, 'referensi.json')
    f = os.open(o, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w', encoding='utf-8') as h: json.dump({'ringkas': ringkas(r), 'post': r}, h, ensure_ascii=False)
    print(json.dumps(ringkas(r)))
