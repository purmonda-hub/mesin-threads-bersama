"""Link affiliate rakitan lab (jalur D, docs/lab/rancangan-lab-affiliate.md §5). Hanya merangkai string, TANPA jaringan.

Pola resmi help.shopee.co.id artikel 184879:
  https://s.shopee.co.id/an_redir?origin_link=<URL produk di-encode>&affiliate_id=<ID>&sub_id=<v1>-<v2>-...-<v5>

- URL produk harus https shopee.co.id. Link pendek (s.shopee.co.id, shope.ee, id.shp.ee, shp.ee) DITOLAK: itu link
  affiliate orang lain dan tidak boleh dibuka atau dibungkus ulang.
- Sub ID 1–5 nilai, tiap nilai [A-Za-z0-9]{1,30} (tanda '-' adalah pemisah).
- affiliate_id dari konfig/lab.json.

  python -m alat.lab.link <url produk> <jenis> <kategori> <lengan> <nomor>     cetak link + sub_id hari ini (WIB)
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

from alat import AKAR, waktu

JALUR_KONFIG = os.path.join(AKAR, 'konfig', 'lab.json')
JALUR_KATEGORI = os.path.join(AKAR, 'konfig', 'lab_kategori.json')
HOST_REDIR = 's.shopee.co.id'
HOST_PRODUK = ('shopee.co.id', 'www.shopee.co.id')
POLA_NILAI = re.compile(r'[A-Za-z0-9]{1,30}')
MAKS_SUB_ID = 5
KODE_JENIS = {'post': 'post', 'nim': 'nim', 'bal': 'bal', 'nimbrung': 'nim', 'balas_sendiri': 'bal'}
PARAM_AFFILIATE = ('affiliate_id', 'sub_id', 'origin_link', 'mmp_pid')


class LinkTidakSah(ValueError):
    """URL produk / Sub ID / link rakitan tidak memenuhi aturan."""


def _konfig(jalur=JALUR_KONFIG):
    with open(jalur, encoding='utf-8') as f:
        return json.load(f)


def affiliate_id_lab():
    a = str(_konfig()['affiliate_id'])
    if not a.isdigit():
        raise LinkTidakSah('affiliate_id konfig lab bukan angka')
    return a


def kategori_lab(jalur=JALUR_KATEGORI):
    with open(jalur, encoding='utf-8') as f:
        return json.load(f)['kategori']


def periksa_produk(url):
    """URL produk shopee.co.id biasa (bukan link affiliate). -> None atau raise LinkTidakSah."""
    try:
        u = urllib.parse.urlsplit((url or '').strip())
    except ValueError:
        raise LinkTidakSah('URL produk tidak bisa diurai')
    host = (u.hostname or '').lower()
    if u.scheme != 'https':
        raise LinkTidakSah('URL produk harus https')
    if host not in HOST_PRODUK:
        raise LinkTidakSah('host %s ditolak: hanya shopee.co.id (link pendek/affiliate orang lain dilarang)' % (host or '-'))
    if u.username or u.password or u.port:
        raise LinkTidakSah('URL produk memuat kredensial/port')
    if not u.path or u.path == '/':
        raise LinkTidakSah('URL produk tanpa jalur produk')
    kunci = {k.lower() for k in urllib.parse.parse_qs(u.query, keep_blank_values=True)}
    asing = kunci & set(PARAM_AFFILIATE)
    if asing or u.path.startswith('/an_redir'):
        raise LinkTidakSah('URL produk sudah memuat parameter affiliate (%s)' % (', '.join(sorted(asing)) or 'an_redir'))


def periksa_sub_id(sub_ids):
    sub_ids = list(sub_ids or [])
    if not 1 <= len(sub_ids) <= MAKS_SUB_ID:
        raise LinkTidakSah('sub_id harus 1–%d nilai (ada %d)' % (MAKS_SUB_ID, len(sub_ids)))
    for v in sub_ids:
        if not isinstance(v, str) or not POLA_NILAI.fullmatch(v):
            raise LinkTidakSah('nilai sub_id tidak sah: %r (hanya huruf/angka, 1–30, tanpa "-")' % (v,))
    return sub_ids


def rakit(url_produk, sub_ids, affiliate_id=None):
    """-> link an_redir resmi. Raise LinkTidakSah bila URL produk / Sub ID tidak sah."""
    url_produk = (url_produk or '').strip()
    periksa_produk(url_produk)
    sub_ids = periksa_sub_id(sub_ids)
    aff = str(affiliate_id or affiliate_id_lab())
    if not aff.isdigit():
        raise LinkTidakSah('affiliate_id bukan angka')
    return 'https://%s/an_redir?origin_link=%s&affiliate_id=%s&sub_id=%s' % (
        HOST_REDIR, urllib.parse.quote(url_produk, safe=''), aff, '-'.join(sub_ids))


def urai(link, affiliate_id=None):
    """Link rakitan lab -> {'origin_link', 'affiliate_id', 'sub_id', 'sub_ids'}. Raise LinkTidakSah bila bukan hasil `rakit`
    dengan affiliate_id lab (dicek dengan merakit ulang dan membandingkan persis)."""
    try:
        u = urllib.parse.urlsplit(link or '')
    except ValueError:
        raise LinkTidakSah('link tidak bisa diurai')
    if u.scheme != 'https' or (u.hostname or '').lower() != HOST_REDIR or u.path != '/an_redir':
        raise LinkTidakSah('bukan link rakitan lab (https://%s/an_redir)' % HOST_REDIR)
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    if set(q) != {'origin_link', 'affiliate_id', 'sub_id'} or any(len(v) != 1 for v in q.values()):
        raise LinkTidakSah('parameter link rakitan tidak sesuai pola')
    aff = str(affiliate_id or affiliate_id_lab())
    if q['affiliate_id'][0] != aff:
        raise LinkTidakSah('affiliate_id bukan milik lab')
    sub_ids = q['sub_id'][0].split('-')
    if rakit(q['origin_link'][0], sub_ids, aff) != link:
        raise LinkTidakSah('link tidak sama dengan hasil rakit (diubah?)')
    return {'origin_link': q['origin_link'][0], 'affiliate_id': aff, 'sub_id': q['sub_id'][0], 'sub_ids': sub_ids}


def _yymmdd(tanggal):
    if isinstance(tanggal, (dt.date, dt.datetime)):
        if isinstance(tanggal, dt.datetime) and tanggal.tzinfo:
            tanggal = tanggal.astimezone(waktu.WIB)
        return tanggal.strftime('%y%m%d')
    t = str(tanggal or '')
    if not re.fullmatch(r'\d{6}', t):
        raise LinkTidakSah('tanggal harus date/datetime atau YYMMDD')
    return t


def sub_id_untuk(jenis, kategori_kode, lengan, nomor, tanggal):
    """-> ['lab', 'YYMMDD', jenis+nomor, kategori_kode, lengan], mis. ['lab', '261108', 'nim3', 'sepwan', 'A'].

    jenis: post | nim | bal (atau nama jenis kirim: nimbrung | balas_sendiri). kategori_kode: kunci konfig/lab_kategori.json.
    """
    kode = KODE_JENIS.get(jenis)
    if not kode:
        raise LinkTidakSah('jenis sub_id tidak dikenal: %r' % (jenis,))
    if kategori_kode not in kategori_lab():
        raise LinkTidakSah('kode kategori tidak dikenal: %r' % (kategori_kode,))
    if isinstance(nomor, bool) or not isinstance(nomor, int) or nomor < 1:
        raise LinkTidakSah('nomor harus bilangan bulat >= 1')
    return periksa_sub_id(['lab', _yymmdd(tanggal), '%s%d' % (kode, nomor), kategori_kode, str(lengan or '')])


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 5:
        print(__doc__.strip().splitlines()[-1].strip())
        sys.exit(1)
    try:
        sub = sub_id_untuk(a[1], a[2], a[3], int(a[4]), waktu.sekarang())
        print(json.dumps({'link': rakit(a[0], sub), 'sub_id': '-'.join(sub)}, ensure_ascii=False))
    except (LinkTidakSah, ValueError) as e:
        print('DITOLAK:', e)
        sys.exit(1)


if __name__ == '__main__':
    main()
