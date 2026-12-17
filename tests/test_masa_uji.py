"""Masa uji kaizen (17 Des, kerangka riset pasar): ambang ditulis dulu, satu area dikunci sampai vonis, vonis dari kiriman >= 24 jam."""
import json
import unittest

from alat import db, masa_uji


def isi(c, jenis, mulai_jam, views, umur=1500):
    for i, v in enumerate(views):
        pid = '%s%d%d' % (jenis, mulai_jam, i)
        t = '2026-12-%02dT%02d:00+07:00' % (10 + (mulai_jam + i) // 24, (mulai_jam + i) % 24)
        c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, ?, 'x', ?)", (pid, jenis, t))
        c.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, sumber) VALUES (?, ?, ?, ?, 'uji')", (pid, t, umur, v))


class UjiMasaUji(unittest.TestCase):
    def test_rencana_wajib_dan_wajar(self):
        self.assertIsNotNone(masa_uji.baca_rencana('')[1])
        self.assertIn('tidak dikenal', masa_uji.baca_rencana(json.dumps({'area': 'semua'}))[1])
        r = {'area': 'post_nicho', 'ubah': 'penutup', 'hipotesis': 'h', 'lolos_rasio': 1.3, 'gagal_rasio': 0.8, 'n': 6}
        self.assertIsNone(masa_uji.baca_rencana(json.dumps(r))[1])
        self.assertIn('tidak masuk akal', masa_uji.baca_rencana(json.dumps(dict(r, lolos_rasio=0.9)))[1])
        self.assertIn('minimal', masa_uji.baca_rencana(json.dumps(dict(r, n=2)))[1])
        self.assertEqual(masa_uji.baca_rencana(json.dumps({'area': 'perbaikan', 'ubah': 'galat'}))[0]['area'], 'perbaikan')

    def test_area_dikunci_lalu_vonis(self):
        c = db.buka(':memory:')
        isi(c, 'post', 0, [100] * 6)
        r = {'area': 'post_nicho', 'ubah': 'penutup', 'hipotesis': 'h', 'lolos_rasio': 1.3, 'gagal_rasio': 0.8, 'n': 6}
        masa_uji.catat(c, r, 'abc', mulai='2026-12-10T06:00+07:00')
        self.assertIn('masa uji', masa_uji.area_sibuk(c, {'nicho': c}, 'post_nicho'))
        self.assertIsNone(masa_uji.area_sibuk(c, {'nicho': c}, 'nimbrung_nicho'))
        isi(c, 'post', 30, [200] * 5)
        self.assertEqual(masa_uji.vonis(c, {'nicho': c}), [])            # baru 5 dari 6 matang
        isi(c, 'post', 40, [50], umur=300)                                 # belum 24 jam: tidak dihitung
        self.assertEqual(masa_uji.vonis(c, {'nicho': c}), [])
        isi(c, 'post', 50, [180])
        v = masa_uji.vonis(c, {'nicho': c})
        self.assertIn('LOLOS', v[0])
        self.assertIsNone(masa_uji.area_sibuk(c, {'nicho': c}, 'post_nicho'))

    def test_gagal_diberi_usul_balik(self):
        c = db.buka(':memory:')
        isi(c, 'nimbrung', 0, [300] * 15)
        r = {'area': 'nimbrung_nicho', 'ubah': 'utas ramai', 'hipotesis': 'h', 'lolos_rasio': 1.2, 'gagal_rasio': 0.8, 'n': 15}
        masa_uji.catat(c, r, 'def', mulai='2026-12-11T00:00+07:00')
        isi(c, 'nimbrung', 30, [100] * 15)
        v = masa_uji.vonis(c, {'nicho': c})
        self.assertIn('GAGAL', v[0])
        self.assertIn('balik', v[0])

    def test_perbaikan_tidak_membuka_masa_uji(self):
        c = db.buka(':memory:')
        self.assertIsNone(masa_uji.catat(c, {'area': 'perbaikan', 'ubah': 'x'}, 'h'))
        self.assertEqual(masa_uji.terbuka(c), [])


if __name__ == '__main__':
    unittest.main()
