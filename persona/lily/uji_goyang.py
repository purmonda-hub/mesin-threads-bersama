"""Uji kestabilan juri (handover 24 Nov, temuan 153/161/166/210/252: teks sama, skor beda): 8 draf yang sama dinilai 4 kali. Tidak mengirim apa pun."""
import os, random, sqlite3, statistics as st
from alat import db, juri, tulis
c = sqlite3.connect('file:%s?mode=ro' % os.environ.get('LILY_NICHO_DB', '/home/kerja/proyek-affiliasi-kreana/data/nicho.db'), uri=True)
teks = [r[0] for r in c.execute("SELECT teks FROM draf WHERE dibuat >= '2026-11-15' AND slot NOT LIKE 'nimbrung%' AND skor_peluang >= 5 ORDER BY id DESC LIMIT 8")] if 'skor_peluang' in [r[1] for r in c.execute('PRAGMA table_info(draf)')] else []
if not teks:
    teks = [r[0] for r in c.execute("SELECT teks FROM post WHERE jenis = 'post' AND teks_utuh = 1 AND terbit >= '2026-11-13' ORDER BY terbit DESC LIMIT 8")]
p, panel = tulis._panel(db.buka(os.environ['NICHO_DB']), None, None); hasil = {t: [] for t in teks}
for k in range(4):
    d = [dict(teks=t, mode='post', konteks=None, penulis='mesin') for t in teks]; random.Random(k).shuffle(d)
    for x in juri.nilai_panel(panel, d, [], [], [])['draf']:
        if x.get('skor') and x['skor'].get('peluang') is not None: hasil[x['teks']].append(float(x['skor']['peluang']))
    print('putaran', k + 1, flush=True)
pindah = 0
for t, v in hasil.items():
    if len(v) >= 2:
        pindah += (min(v) < 7 <= max(v)); print('%s  sebar %.1f  median %.1f | %s' % (v, max(v) - min(v), st.median(v), t[:60].replace('\n', ' / ')))
print('draf yang vonisnya bisa berbalik di ambang 7: %d dari %d' % (pindah, sum(len(v) >= 2 for v in hasil.values())))
