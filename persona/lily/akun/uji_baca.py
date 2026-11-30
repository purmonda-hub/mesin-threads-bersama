"""Panggilan BACA saja (GET). Tidak pernah mengirim. Token tidak dicetak."""
import importlib.util, json, os, sys, urllib.request, urllib.parse, urllib.error
s = importlib.util.spec_from_file_location('k', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kirim.py')); k = importlib.util.module_from_spec(s); s.loader.exec_module(k)
t = k.token(); print('disimpan', t['username'], '| token panjang ditukar:', t['lama'])
for nama, jalur, q in (('akun', 'me', {'fields': 'id,username'}), ('post sendiri', 'me/threads', {'fields': 'id,timestamp', 'limit': 2}), ('balasan sendiri', 'me/replies', {'limit': 2}),
                       ('kuota', t['id'] + '/threads_publishing_limit', {'fields': 'quota_usage,reply_quota_usage'}), ('cari kata', 'keyword_search', {'q': 'masak', 'fields': 'id,username'}),
                       ('sebutan', 'me/mentions', {'limit': 1}), ('insight akun', t['id'] + '/threads_insights', {'metric': 'views'})):
    try:
        d = k.panggil(jalur, 'GET', t, **q); x = d.get('data', d); print('%-16s OK   %s' % (nama, ('%d baris' % len(x)) if isinstance(x, list) else 'terbaca'))
    except k.Galat as e: print('%-16s %s' % (nama, str(e)[:150]))
