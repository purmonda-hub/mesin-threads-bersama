#!/usr/bin/env python3
"""Minta izin Threads termasuk threads_keyword_search lewat tautan resmi Meta. Dijalankan PEMILIK; token & App Secret tidak pernah ditampilkan.
  tautan : minta App ID Threads (bukan rahasia) -> cetak tautan persetujuan
  simpan : tempel alamat hasil alihan + App Secret (layar kosong) -> tukar ke token 60 hari -> simpan"""
import getpass, importlib.util, json, os, re, secrets, sys, time, urllib.error, urllib.parse, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(D, 'izin.json')
s = importlib.util.spec_from_file_location('st', os.path.join(D, 'simpan_token.py')); st = importlib.util.module_from_spec(s); s.loader.exec_module(st)
IZIN = ['threads_basic', 'threads_content_publish', 'threads_manage_replies', 'threads_read_replies', 'threads_manage_insights', 'threads_keyword_search']
def tautan(minta=input):
    aid = re.sub(r'\D', '', minta('Threads App ID (angka, bukan rahasia): '))
    if not 10 <= len(aid) <= 20: sys.exit('App ID tidak wajar (harus angka 10-20 digit)')
    alih = minta('URL alihan (Enter = https://localhost/): ').strip() or 'https://localhost/'
    if not alih.startswith('https://'): sys.exit('URL alihan harus https://')
    d = {'app_id': aid, 'alih': alih, 'state': secrets.token_hex(6)}
    f = os.open(S, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w') as h: json.dump(d, h)
    print('\nBuka tautan ini di browser yang login sebagai goresanlily:\n')
    print('https://threads.net/oauth/authorize?' + urllib.parse.urlencode({'client_id': aid, 'redirect_uri': alih, 'scope': ','.join(IZIN), 'response_type': 'code', 'state': d['state']}))
    print('\nSesudah setuju, halaman akan gagal terbuka (localhost). Itu wajar. Salin SELURUH alamat di kolom atas, lalu jalankan: python3 %s simpan' % os.path.abspath(__file__))
def kode(alamat, state):
    """Ambil code dari alamat alihan. -> (code, alasan gagal)"""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(alamat.strip()).query)
    if q.get('error'): return None, 'Meta menolak: %s' % (q.get('error_description') or q['error'])[0][:120]
    if not q.get('code'): return None, 'alamat tidak memuat code; salin seluruh alamat sesudah tekan setuju'
    if q.get('state') and q['state'][0] != state: return None, 'state tidak cocok; ulangi dari tautan'
    return q['code'][0].split('#')[0], None
def tukar_kode(d, c, rahasia):
    b = urllib.parse.urlencode({'client_id': d['app_id'], 'client_secret': rahasia, 'grant_type': 'authorization_code', 'redirect_uri': d['alih'], 'code': c}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request('https://graph.threads.net/oauth/access_token', data=b), timeout=30) as r: return json.load(r), None
    except urllib.error.HTTPError as e:
        try: p = json.load(e); m = p.get('error_message') or (p.get('error') or {}).get('message') or ''
        except Exception: m = ''
        return None, 'HTTP %d %s' % (e.code, st.samar(str(m), rahasia, c))
    except OSError as e: return None, type(e).__name__
def simpan(minta=getpass.getpass):
    with open(S) as f: d = json.load(f)
    c, g = kode(minta('Tempel seluruh alamat alihan (layar kosong): '), d['state'])
    if g: sys.exit(g)
    rahasia = st.rapikan(minta('App Secret Threads (layar kosong): '))
    if not re.fullmatch(r'[0-9a-f]{32}', rahasia): sys.exit('App Secret Threads harus 32 huruf/angka; belum ada yang disimpan')
    x, g = tukar_kode(d, c, rahasia)
    if g or not x.get('access_token'): sys.exit('belum bisa ditukar: %s | belum ada yang disimpan' % g)
    y, g = st.ambil('https://graph.threads.net/access_token', grant_type='th_exchange_token', client_secret=rahasia, access_token=x['access_token'])
    if g or not y.get('access_token'): sys.exit('token pendek jadi, tapi penukaran 60 hari gagal: %s | belum ada yang disimpan' % g)
    m, g = st.ambil('https://graph.threads.net/v1.0/me', fields='id,username', access_token=y['access_token'])
    if g: sys.exit('token ditolak: ' + g)
    if m.get('username') != st.AKUN: sys.exit('akun %s, bukan %s; TIDAK disimpan' % (m.get('username'), st.AKUN))
    st.tulis({'access_token': y['access_token'], 'disimpan': int(time.time()), 'username': st.AKUN, 'id': m.get('id'), 'lama': True, 'berlaku_detik': y.get('expires_in')})
    print('akun: %s | berlaku %d hari | tersimpan. Tidak ada yang diposting.' % (m['username'], int((y.get('expires_in') or 0) / 86400)))
if __name__ == '__main__': {'tautan': tautan, 'simpan': simpan}.get(sys.argv[1] if len(sys.argv) > 1 else '', lambda: sys.exit(__doc__))()
