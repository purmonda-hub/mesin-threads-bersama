"""Klien Apify kecil untuk mesin Threads (token di env APIFY_TOKEN dari /etc/nicho/apify.env; tidak pernah dicetak).

Catatan 8 Nov: pencarian Apify memakai Threads tanpa login sehingga hasilnya post 3–100 hari (tidak segar). Tidak dipakai
untuk tren; dipakai untuk data yang memang butuh angka final: kalibrasi juri (alat/kalibrasi.py).
Aktor `innolabs~threads-scraper` (termurah: post $0,00044, balasan $0,00022).
"""
import json
import os
import time
import urllib.error
import urllib.request

BASIS = 'https://api.apify.com/v2'
AKTOR = 'innolabs~threads-scraper'


class ApifyGagal(Exception):
    pass


def _token():
    t = os.environ.get('APIFY_TOKEN')
    if not t:
        raise ApifyGagal('APIFY_TOKEN tidak ada (muat /etc/nicho/apify.env)')
    return t


def _minta(metode, jalur, badan=None, batas=60):
    r = urllib.request.Request(BASIS + jalur, method=metode, data=json.dumps(badan).encode() if badan is not None else None,
                               headers={'Authorization': 'Bearer ' + _token(), 'Content-Type': 'application/json'})
    for ke in range(4):                     # DNS VPS sesekali gagal sesaat (8 Nov) -> coba lagi dengan jeda
        try:
            with urllib.request.urlopen(r, timeout=batas) as j:
                return json.load(j)
        except urllib.error.HTTPError as e:
            raise ApifyGagal('Apify HTTP %s di %s' % (e.code, jalur.split('?')[0]))
        except (urllib.error.URLError, TimeoutError) as e:
            if ke == 3:
                raise ApifyGagal('Apify tidak terjangkau (%s) di %s' % (getattr(e, 'reason', e), jalur.split('?')[0]))
            time.sleep(5 * (ke + 1))


def jalankan(masukan, aktor=AKTOR, tunggu_maks=1500, jeda=10):
    """Jalankan aktor (asinkron), tunggu selesai, kembalikan item dataset."""
    run = _minta('POST', '/acts/%s/runs' % aktor, masukan)['data']
    batas = time.time() + tunggu_maks
    while run['status'] in ('READY', 'RUNNING') and time.time() < batas:
        time.sleep(jeda)
        run = _minta('GET', '/actor-runs/%s' % run['id'])['data']
    if run['status'] != 'SUCCEEDED':
        raise ApifyGagal('run Apify berstatus %s' % run['status'])
    return _minta('GET', '/datasets/%s/items?clean=1&format=json' % run['defaultDatasetId'], batas=120)


def pemakaian():
    """Pemakaian bulan berjalan (USD) dan batasnya."""
    d = _minta('GET', '/users/me/limits')['data']
    return (d.get('current') or {}).get('monthlyUsageUsd'), (d.get('limits') or {}).get('maxMonthlyUsageUsd')
