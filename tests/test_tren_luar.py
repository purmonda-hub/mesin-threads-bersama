"""Tren dari luar Threads (Google Trends ID): pengurai RSS, simpanan 1 jam, giliran, tahan gagal jaringan."""
import unittest

from alat import db, tren_luar, usulan, waktu

KINI = waktu.urai('2026-11-10T22:00:00+07:00')
RSS = ('<rss><channel><item><title>gibran mundur</title><ht:approx_traffic>20000+</ht:approx_traffic></item>'
       '<item>\n<title>hari pahlawan &amp; aksi</title>\n<ht:approx_traffic>5K+</ht:approx_traffic></item>'
       '<item><title>bristol rovers</title><ht:approx_traffic>100+</ht:approx_traffic></item></channel></rss>')


class Jawab:
    def __init__(self, teks):
        self.teks = teks

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n):
        return self.teks.encode('utf-8')


class UjiTrenLuar(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.n = 0

    def buka(self, req, timeout=0):
        self.n += 1
        return Jawab(RSS)

    def test_urai_urut_lalu_lintas(self):
        self.assertEqual(tren_luar.urai(RSS), [{'kata': 'gibran mundur', 'lalu': 20000}, {'kata': 'hari pahlawan & aksi', 'lalu': 5000},
                                               {'kata': 'bristol rovers', 'lalu': 100}])

    def test_giliran_dan_simpanan_satu_jam(self):
        self.assertEqual(tren_luar.giliran(self.conn, 1, KINI, self.buka), ['gibran mundur'])
        self.assertEqual(tren_luar.giliran(self.conn, 1, KINI, self.buka), ['hari pahlawan & aksi'])
        self.assertEqual(self.n, 1)                                              # jalan kedua memakai simpanan
        nanti = waktu.urai('2026-11-10T23:30:00+07:00')
        self.assertEqual(tren_luar.giliran(self.conn, 1, nanti, self.buka), ['bristol rovers'])
        self.assertEqual(self.n, 2)

    def test_jaringan_gagal_memakai_simpanan_atau_kosong(self):
        def putus(req, timeout=0):
            raise OSError('dns')
        self.assertEqual(tren_luar.giliran(self.conn, 1, KINI, putus), [])
        tren_luar.perbarui(self.conn, KINI, self.buka)
        nanti = waktu.urai('2026-11-11T02:00:00+07:00')
        self.assertEqual(tren_luar.giliran(self.conn, 1, nanti, putus), ['gibran mundur'])


class UjiBalasanBercanda(unittest.TestCase):
    def test_nimbrung_bercanda_direkomendasikan_post_tidak(self):
        conn = db.buka(':memory:')
        o = [{'teks': 'celetukan', 'peluang': 8, 'cringe': 1, 'janji': 'tawa'}]
        self.assertEqual(usulan.rekomendasi(conn, o, jenis='nimbrung')[0], 1)     # pemilik 10 Nov malam: boleh
        self.assertEqual(usulan.rekomendasi(conn, o, jenis='post')[0], 0)


if __name__ == '__main__':
    unittest.main()
