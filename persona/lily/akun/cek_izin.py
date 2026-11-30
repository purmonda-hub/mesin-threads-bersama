"""Cek izin & masa berlaku token Lily. Tidak pernah menampilkan token."""
import importlib.util, os, time
D = os.path.dirname(os.path.abspath(__file__)); s = importlib.util.spec_from_file_location('k', os.path.join(D, 'kirim.py')); k = importlib.util.module_from_spec(s); s.loader.exec_module(k); t = k.token()
try:
    d = k.panggil('debug_token', 'GET', t, input_token=t['access_token']); x = d.get('data', d)
    print('izin:', ', '.join(x.get('scopes') or [])); print('kata kunci:', 'ADA' if 'threads_keyword_search' in (x.get('scopes') or []) else 'BELUM ADA')
    print('berlaku sampai:', time.strftime('%d %b %Y %H:%M', time.localtime(x['expires_at'])) if x.get('expires_at') else '-')
except Exception as e: print('gagal:', str(e).replace(t['access_token'], '***')[:160])
