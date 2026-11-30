"""Kutipan (quote): fitur bawaan Threads, dipakai untuk membawa post bermedia orang lain (pemilik 10 Nov malam)."""
import tempfile
import unittest

from alat import db, kirim, usulan, waktu

KINI = waktu.urai('2026-11-11T13:00:00+07:00')
TS = 'https://www.threads.com/@orang/post/ABC'


class UjiKutip(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.tmp = tempfile.TemporaryDirectory()
        self.panggil = []

    def tearDown(self):
        self.tmp.cleanup()

    def node(self, mode, *arg):
        self.panggil.append((mode,) + arg)
        return {'terkirim': True, 'halaman': [], 'toast': 'Posted'}

    def kirim(self, jenis, teks, sekarang=KINI, **kw):
        return kirim.kirim(self.conn, jenis, teks, jalankan=self.node, segarkan=False, sekarang=sekarang,
                           folder=self.tmp.name, **kw)

    def test_kutip_memakai_mode_kutip_dan_tersimpan_sebagai_post(self):
        h = self.kirim('kutip', 'yang begini nih bikin mikir', target_url=TS)
        self.assertEqual(h['status'], 'terkirim')
        self.assertEqual((self.panggil[0][0], self.panggil[0][1]), ('kutip', TS))
        r = self.conn.execute('SELECT jenis, catatan, target FROM post').fetchone()
        self.assertEqual((r['jenis'], r['catatan'], r['target']), ('post', 'mesin; kutip ' + TS, '@orang'))

    def test_kutip_memakai_jeda_post(self):
        self.kirim('post', 'post biasa pagi ini')
        h = self.kirim('kutip', 'kutipan terlalu cepat', target_url=TS, sekarang=waktu.urai('2026-11-11T14:00:00+07:00'))
        self.assertEqual(h['status'], 'ditahan')
        self.assertIn('jeda post', h['alasan'])

    def test_kartu_kutipan(self):
        k = usulan.kartu({'jenis': 'kutip', 'slot': '13:00', 'ts_url': TS, 'ts_teks': 'post yang dikutip', 'rekomendasi': 1,
                          'alasan': 'x', 'batas': '2026-11-11T13:15+07:00',
                          'opsi': [{'teks': 'a', 'peluang': 7, 'janji': 'validasi'}]})
        self.assertIn('USULAN KUTIPAN', k)
        self.assertIn('mengutip: ' + TS, k)


if __name__ == '__main__':
    unittest.main()
