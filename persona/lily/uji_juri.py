"""Uji buta: juri yang sama menilai 14 post MANUSIA berhasil + draf Lily hari ini. Tidak mengirim apa pun."""
import json, os, random, sqlite3, statistics as st, sys
from alat import juri, tulis
A = os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily')
r = json.load(open(os.path.join(A, 'referensi.json'), encoding='utf-8'))['post']
random.seed(24); man = random.sample([x for x in r if 60 <= len(x['teks']) <= 260], 14)
c = sqlite3.connect('file:%s?mode=ro' % os.environ['NICHO_DB'], uri=True); c.row_factory = sqlite3.Row
draf = [x['teks'] for x in c.execute("SELECT teks FROM draf WHERE dibuat >= '2026-11-24T18:20' ORDER BY id DESC LIMIT 10")]
daftar = [dict(teks=x['teks'], mode='post', konteks=None, penulis='manusia', nyata=x['suka']) for x in man] + [dict(teks=t, mode='post', konteks=None, penulis='mesin') for t in draf]
random.shuffle(daftar)
from alat import db
p, panel = tulis._panel(db.buka(os.environ['NICHO_DB']), None, None)
kal = []
h = juri.nilai_panel(panel, daftar, kal, [], [])
for nama, f in (('MANUSIA berhasil', 'manusia'), ('DRAF Lily', 'mesin')):
    s = [(d['skor'] or {}) for d in h['draf'] if d['penulis'] == f and d.get('skor')]
    t = [x.get('tebak_ai') for x in s if x.get('tebak_ai') is not None]; q = [x.get('peluang') for x in s if x.get('peluang') is not None]
    print('%-18s n=%d | terasa AI median %.1f, >5: %d (%d%%) | peluang median %.1f' % (nama, len(t), st.median(t) if t else 0, sum(v > 5 for v in t), 100 * sum(v > 5 for v in t) // max(1, len(t)), st.median(q) if q else 0))
print('per juri', h['juri'][0].get('label') if h.get('juri') else '-', '| galat', h['galat'][:2])
