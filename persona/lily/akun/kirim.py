#!/usr/bin/env python3
"""goresanlily lewat Threads API resmi. Token dibaca dari token.json oleh proses ini dan tidak pernah dicetak.
  kirim.py cek                 panggilan baca: akun + sisa kuota
  kirim.py lihat <berkas>      tampilkan teks, tidak mengirim
  kirim.py kirim <berkas> --ya kirim SATU post teks (perintah pemilik per kejadian)
  kirim.py balas <id-post-sendiri> <berkas> --ya  balas SATU post milik akun ini yang tercatat di kiriman.jsonl"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
DIR = os.path.dirname(os.path.abspath(__file__)); G = 'https://graph.threads.net/v1.0/'; MAKS_HARI = 2; MAKS_HURUF = 500; JENDELA = 22 * 3600
class Galat(Exception): pass
def token():
    with open(os.path.join(DIR, 'token.json')) as f: return json.load(f)
def panggil(jalur, metode, t, **q):
    q['access_token'] = t['access_token']; data = urllib.parse.urlencode(q)
    r = urllib.request.Request(G + jalur + ('' if metode == 'POST' else '?' + data), data=data.encode() if metode == 'POST' else None, method=metode)
    try:
        with urllib.request.urlopen(r, timeout=40) as b: return json.load(b)
    except urllib.error.HTTPError as e:
        try: p = json.load(e).get('error', {}).get('message', '')
        except Exception: p = ''
        raise Galat('HTTP %d %s' % (e.code, p.replace(t['access_token'], '***')[:200]))
    except Exception as e: raise Galat(type(e).__name__)
def riwayat():
    p = os.path.join(DIR, 'kiriman.jsonl')
    return [json.loads(x) for x in open(p, encoding='utf-8')] if os.path.exists(p) else []
def periksa(teks):
    if not teks: raise Galat('teks kosong')
    if len(teks) > MAKS_HURUF: raise Galat('terlalu panjang: %d' % len(teks))
    if 'http://' in teks or 'https://' in teks: raise Galat('memuat tautan, tidak dikirim')
    r = riwayat()
    if any(x['teks'] == teks for x in r): raise Galat('teks ini sudah pernah dikirim')
    # 10 Des: jendela 22 jam, bukan 24. Timer kirim punya jeda acak 20 menit, jadi slot yang sama hari ini bisa jatuh lebih awal dari
    # kemarin dan post ditolak "batas 5/24 jam" (5x sejak 2 Des, termasuk slot 22 yang terkuat). Batas per tanggal tetap di harian.py.
    if sum(time.time() - x['waktu'] < JENDELA for x in r) >= MAKS_HARI: raise Galat('batas %d post per %d jam' % (MAKS_HARI, JENDELA // 3600))
def main(a):
    if a[:1] == ['cek']:
        t = token(); d = panggil('me', 'GET', t, fields='id,username'); k = panggil('%s/threads_publishing_limit' % t['id'], 'GET', t, fields='quota_usage,config')
        print('akun', d.get('username'), '| kuota', json.dumps((k.get('data') or [{}])[0])[:160]); return
    if a[:1] == ['balas']:
        if len(a) < 3: raise Galat(__doc__)
        if a[1] not in {x['id'] for x in riwayat()}: raise Galat('id bukan post sendiri yang tercatat')
        teks = open(a[2], encoding='utf-8').read().strip()
        if not teks or len(teks) > MAKS_HURUF or 'http' in teks: raise Galat('teks tidak sah')
        print(teks)
        if '--ya' not in a: print('TIDAK dikirim'); return
        t = token(); w = panggil('%s/threads' % t['id'], 'POST', t, media_type='TEXT', text=teks, reply_to_id=a[1]); time.sleep(5)
        p = panggil('%s/threads_publish' % t['id'], 'POST', t, creation_id=w['id'])
        with open(os.path.join(DIR, 'balasan.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps({'waktu': time.time(), 'id': p['id'], 'ke': a[1], 'teks': teks}, ensure_ascii=False) + '\n')
        print('BALASAN TERKIRIM id', p['id']); return
    if len(a) < 2 or a[0] not in ('lihat', 'kirim'): raise Galat(__doc__)
    teks = open(a[1], encoding='utf-8').read().strip(); periksa(teks); print(teks); print('--- %d huruf' % len(teks))
    if a[0] == 'lihat' or '--ya' not in a: print('TIDAK dikirim'); return
    # 29 Nov (pemilik "post goresan lily mulai post di topics juga"): --topik <nama> -> topic_tag API resmi (diuji: wadah diterima)
    topik = a[a.index('--topik') + 1].strip()[:50] if '--topik' in a and a.index('--topik') + 1 < len(a) else None
    q = dict(media_type='TEXT', text=teks, **({'topic_tag': topik} if topik else {}))
    t = token(); w = panggil('%s/threads' % t['id'], 'POST', t, **q); time.sleep(5)
    p = panggil('%s/threads_publish' % t['id'], 'POST', t, creation_id=w['id'])
    with open(os.path.join(DIR, 'kiriman.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps({'waktu': time.time(), 'id': p['id'], 'teks': teks, 'topik': topik}, ensure_ascii=False) + '\n')
    try: print('TERKIRIM', panggil(p['id'], 'GET', t, fields='permalink').get('permalink'))
    except Galat as e: print('TERKIRIM id', p['id'], '(tautan belum terbaca: %s)' % e)
if __name__ == '__main__':
    try: main(sys.argv[1:])
    except Galat as e: sys.exit(str(e))
