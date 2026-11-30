"""Uji panen pasar lab (alat/lab/panen.py). Tanpa jaringan & tanpa node: pelari tiruan disuntikkan."""
import datetime as dt
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from alat.lab import panen
from alat.penunggu import TUNGGU_PEMILIK, Penunggu

SEKARANG = dt.datetime(2026, 11, 8, 12, 0, tzinfo=dt.timezone.utc)
HALAMAN_OK = {'url': 'https://www.threads.com/search?q=x', 'kode_http': 200, 'teks_halaman': 'Search Top Recent'}
BUNGKUS = 'https://l.threads.com/?u=%s&e=AT0abc'


def iso(menit_lalu):
    return (SEKARANG - dt.timedelta(minutes=menit_lalu)).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def item(akun, kode, teks, menit_lalu, like='', reply='', tautan=()):
    return {'url': '/@%s/post/%s' % (akun, kode), 'akun': akun, 'terbit': iso(menit_lalu), 'tag': None, 'teks': teks,
            'angka': {'Like': like, 'Reply': reply, 'Repost': '', 'Share': '2'},
            'tautan': [{'url': u, 'domain': None, 'teks_kartu': 'Tas Selempang Wanita Rp49.000'} for u in tautan]}


class DasarLab(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = panen.buka(os.path.join(self.tmp.name, 'lab.db'))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()


class UjiTautan(unittest.TestCase):
    def test_domain_shopee(self):
        for d in ('shopee.co.id', 's.shopee.co.id', 'shope.ee', 'id.shp.ee', 'shp.ee'):
            self.assertTrue(panen.domain_shopee(d), d)
        for d in ('linktr.ee', 'tokopedia.com', 'notshopee.co.id', None):
            self.assertFalse(panen.domain_shopee(d), d)
        t = panen.rapikan_tautan([{'url': 'https://linktr.ee/x'}, {'url': 'https://s.shopee.co.id/AbC12'}], 'post')
        self.assertEqual(panen.ada_shopee(t), 1)
        self.assertEqual(panen.ada_shopee(t[:1]), 0)

    def test_bungkus_l_threads_didekode(self):
        asli = 'https://s.shopee.co.id/9zXy?sub_id=a b'
        self.assertEqual(panen.url_asli(BUNGKUS % panen.urllib.parse.quote(asli, safe='')), asli)
        self.assertEqual(panen.domain(asli), 's.shopee.co.id')


class UjiCari(DasarLab):
    def test_simpan_hasil_cari(self):
        h = {'halaman': [HALAMAN_OK], 'post': [
            item('racun.a', 'A1', 'racun shopee hari ini', 30, like='1.2K', reply='45', tautan=['https://shope.ee/xyz']),
            item('biasa.b', 'B1', 'cuma curhat', 60, like='3')]}
        panen.cari(self.conn, ['racun shopee'], jalankan=lambda *a: h, tidur=lambda s: None, sekarang=SEKARANG)
        a = self.conn.execute("SELECT * FROM mirror WHERE akun = 'racun.a'").fetchone()
        self.assertEqual((a['suka'], a['balasan'], a['share'], a['shopee'], a['letak_link'], a['jumlah_tautan']),
                         (1200, 45, 2, 1, 'post', 1))
        self.assertEqual(a['url'], 'https://www.threads.com/@racun.a/post/A1')
        self.assertEqual((a['kata_kunci'], a['sumber']), ('racun shopee', 'cari'))
        b = self.conn.execute("SELECT * FROM mirror WHERE akun = 'biasa.b'").fetchone()
        self.assertEqual((b['shopee'], b['letak_link'], b['balasan']), (0, 'tidak_ada', 0))

    def test_rotasi_kata_kunci(self):
        daftar = ['a', 'b', 'c']
        self.assertEqual(panen.urutan_kata(self.conn, daftar), ['a', 'b', 'c'])
        panen.simpan_cari(self.conn, {'post': []}, 'a', '2026-11-08T10:00:00Z')
        panen.simpan_cari(self.conn, {'post': []}, 'c', '2026-11-08T09:00:00Z')
        self.assertEqual(panen.urutan_kata(self.conn, daftar), ['b', 'c', 'a'])

    def test_cari_memakai_rotasi_dan_jeda(self):
        panen.simpan_cari(self.conn, {'post': []}, 'racun shopee', '2026-11-08T10:00:00Z')
        dipanggil, tidur = [], []
        jalan = lambda *a: dipanggil.append(a) or {'halaman': [HALAMAN_OK], 'post': []}
        panen.cari(self.conn, maks=2, jalankan=jalan, tidur=tidur.append, sekarang=SEKARANG)
        kata = panen.kata_kunci_konfig()
        self.assertEqual([a[1] for a in dipanggil], [k for k in kata if k != 'racun shopee'][:2])
        self.assertEqual(len(tidur), 1)
        self.assertTrue(3 <= tidur[0] <= 7)


class UjiDetail(DasarLab):
    def isi(self):
        h = {'halaman': [HALAMAN_OK], 'post': [
            item('aff.x', 'X1', 'spill tas murah cek keranjang', 120, like='300', reply='40'),
            item('aff.y', 'Y1', 'racun skincare', 60, like='10', reply='1', tautan=['https://s.shopee.co.id/a']),
            item('aff.z', 'Z1', 'spill sepatu', 30, like='900', reply='100'),
            item('orang.biasa', 'O1', 'hari ini hujan', 10, like='5000')]}
        panen.simpan_cari(self.conn, h, 'spill shopee', panen.iso_utc(SEKARANG))

    def test_pilih_kandidat(self):
        self.isi()
        calon = [r['akun'] for r in panen.kandidat_detail(self.conn, 8, SEKARANG)]
        self.assertEqual(calon, ['aff.y', 'aff.z', 'aff.x'])       # shopee dulu, lalu laju; non-affiliate dilewati
        self.assertEqual([r['akun'] for r in panen.kandidat_detail(self.conn, 1, SEKARANG)], ['aff.y'])

    def test_letak_balasan_sendiri(self):
        self.isi()
        url_x = 'https://www.threads.com/@aff.x/post/X1'

        def jalan(mode, *arg):
            self.assertEqual(mode, 'post')
            keluar = []
            for u in arg:
                d = {'url': u, 'views': '12.5K' if u == url_x else None, 'utama': None, 'balasan': []}
                if u == url_x:
                    d['utama'] = item('aff.x', 'X1', 'spill tas murah cek keranjang', 120, like='310', reply='42')
                    d['balasan'] = [
                        dict(item('aff.x', 'X2', 'link di sini ya', 119,
                                  tautan=[BUNGKUS % panen.urllib.parse.quote('https://s.shopee.co.id/Tas1', safe='')]),
                             milik_pemilik=True),
                        dict(item('penonton', 'P1', 'aku juga jual', 100, tautan=['https://shope.ee/lain']),
                             milik_pemilik=False)]
                keluar.append(d)
            return {'halaman': [HALAMAN_OK] * len(arg), 'post': keluar}

        hasil = dict(panen.detail(self.conn, 8, jalankan=jalan, sekarang=SEKARANG))
        self.assertEqual(hasil[url_x], 'balasan_sendiri')
        r = self.conn.execute("SELECT * FROM mirror WHERE url = ? AND sumber = 'post'", (url_x,)).fetchone()
        self.assertEqual((r['views'], r['shopee'], r['suka'], r['jumlah_tautan']), (12500, 1, 310, 1))
        self.assertEqual(json.loads(r['tautan_json'])[0]['url'], 'https://s.shopee.co.id/Tas1')
        lama = self.conn.execute("SELECT letak_link, shopee FROM mirror WHERE url = ? AND sumber = 'cari'", (url_x,)).fetchone()
        self.assertEqual(tuple(lama), ('balasan_sendiri', 1))
        self.assertEqual(hasil['https://www.threads.com/@aff.y/post/Y1'], 'post')   # cadangan dari snapshot cari
        self.assertEqual(panen.kandidat_detail(self.conn, 8, SEKARANG), [])         # sudah didetail semua


class UjiProfil(DasarLab):
    def test_profil_akun_shopee(self):
        h = {'post': [item('aff.y', 'Y1', 'racun', 60, tautan=['https://shope.ee/a']),
                      item('aff.y', 'Y2', 'racun lagi', 50, tautan=['https://shope.ee/b']),
                      item('aff.w', 'W1', 'racun', 50, tautan=['https://id.shp.ee/c'])]}
        panen.simpan_cari(self.conn, h, 'racun shopee', panen.iso_utc(SEKARANG))
        self.assertEqual(panen.kandidat_profil(self.conn, 6, SEKARANG), ['aff.y', 'aff.w'])
        jalan = lambda mode, *akun: {'halaman': [HALAMAN_OK], 'profil': [
            {'akun': a, 'bio': 'racun harian', 'pengikut_teks': '3.4K followers',
             'tautan_bio': [{'url': 'https://collshp.com/x' if a == 'aff.w' else 'https://s.shopee.co.id/bio'}], 'post': []}
            for a in akun]}
        panen.profil(self.conn, 6, jalankan=jalan, sekarang=SEKARANG)
        r = {x['akun']: x['shopee_bio'] for x in self.conn.execute('SELECT * FROM mirror_akun')}
        self.assertEqual(r, {'aff.y': 1, 'aff.w': 0})
        self.assertEqual(panen.kandidat_profil(self.conn, 6, SEKARANG), [])        # baru dibaca -> dilewati


class UjiPenunggu(DasarLab):
    def test_penunggu_melarang_tidak_memanggil_node(self):
        Penunggu(self.conn).lapor('pemilik', 'checkpoint')
        dipanggil = []
        with self.assertRaises(panen.Berhenti):
            panen.cari(self.conn, ['racun shopee'], jalankan=lambda *a: dipanggil.append(a) or {}, tidur=lambda s: None)
        self.assertEqual(dipanggil, [])

    def test_berhenti_kode_2(self):
        h = {'halaman': [dict(HALAMAN_OK, teks_halaman='Say more with Threads Continue with Instagram')]}
        keluaran = io.StringIO()
        with redirect_stdout(keluaran), self.assertRaises(SystemExit) as e:
            panen.main(['cari', '--kata', 'racun shopee'], conn=self.conn, jalankan=lambda *a: h, tidur=lambda s: None)
        self.assertEqual(e.exception.code, 2)
        self.assertIn('BERHENTI', keluaran.getvalue())
        self.assertEqual(Penunggu(self.conn).status, TUNGGU_PEMILIK)
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM mirror_kata').fetchone()[0], 0)   # rotasi tak dicatat

    def test_galat_node_berhenti(self):
        with self.assertRaises(panen.Berhenti):
            panen.cari(self.conn, ['x'], jalankan=lambda *a: {'galat': 'connect ECONNREFUSED'}, tidur=lambda s: None)


class UjiRingkas(DasarLab):
    def test_ringkas(self):
        h = {'post': [item('aff.y', 'Y1', 'racun', 60, like='120', reply='3', tautan=['https://shope.ee/a']),
                      item('lain', 'L1', 'biasa', 60, like='6')]}
        panen.simpan_cari(self.conn, h, 'racun shopee', panen.iso_utc(SEKARANG))
        baris = []
        rows = panen.ringkas(self.conn, 24, SEKARANG, tulis=baris.append)
        self.assertEqual(len(rows), 2)
        self.assertIn('2 post, 1 ber-link shopee (50%)', baris[0])
        self.assertTrue(any('@aff.y' in b for b in baris))


if __name__ == '__main__':
    unittest.main()
