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
        r = {'area': 'post_nicho', 'ubah': 'penutup', 'hipotesis': 'h', 'lolos_rasio': 1.3, 'gagal_rasio': 0.8, 'n': 12}
        self.assertIsNone(masa_uji.baca_rencana(json.dumps(r))[1])
        self.assertIn('tidak masuk akal', masa_uji.baca_rencana(json.dumps(dict(r, lolos_rasio=0.9)))[1])
        self.assertIn('minimal', masa_uji.baca_rencana(json.dumps(dict(r, n=6)))[1])          # 22 Des: n 6 terlalu kecil
        self.assertEqual(masa_uji.baca_rencana(json.dumps({'area': 'perbaikan', 'ubah': 'galat'}))[0]['area'], 'perbaikan')

    def test_area_dikunci_lalu_vonis(self):
        c = db.buka(':memory:')
        isi(c, 'post', 0, [100, 90, 110, 80, 120, 95, 105, 100, 85, 115] * 2)
        r = {'area': 'post_nicho', 'ubah': 'penutup', 'hipotesis': 'h', 'lolos_rasio': 1.3, 'gagal_rasio': 0.8, 'n': 6}   # masa uji lama n 6
        masa_uji.catat(c, r, 'abc', mulai='2026-12-11T06:00+07:00')
        self.assertIn('/12 kiriman matang', masa_uji.area_sibuk(c, {'nicho': c}, 'post_nicho'))   # ikut minimal baru
        self.assertIsNone(masa_uji.area_sibuk(c, {'nicho': c}, 'nimbrung_nicho'))
        isi(c, 'post', 40, [200] * 11)
        self.assertEqual(masa_uji.vonis(c, {'nicho': c}), [])            # baru 11 dari 12 matang
        isi(c, 'post', 60, [50], umur=300)                                 # belum 24 jam: tidak dihitung
        self.assertEqual(masa_uji.vonis(c, {'nicho': c}), [])
        isi(c, 'post', 70, [180])
        v = masa_uji.vonis_rinci(c, {'nicho': c})
        self.assertEqual((v[0]['hasil'], v[0]['commit']), ('LOLOS', 'abc'))
        self.assertIsNone(masa_uji.area_sibuk(c, {'nicho': c}, 'post_nicho'))

    def test_gagal_dan_derau(self):
        c = db.buka(':memory:')
        isi(c, 'nimbrung', 0, [300, 280, 320, 250, 400] * 9)
        r = {'area': 'nimbrung_nicho', 'ubah': 'utas ramai', 'hipotesis': 'h', 'lolos_rasio': 1.2, 'gagal_rasio': 0.8, 'n': 30}
        masa_uji.catat(c, r, 'def', mulai='2026-12-12T00:00+07:00')
        isi(c, 'nimbrung', 50, [100] * 30)
        self.assertEqual(masa_uji.vonis_rinci(c, {'nicho': c})[0]['hasil'], 'GAGAL')

    def test_median_turun_tapi_sebaran_sama_bukan_gagal(self):
        """Kasus b94b121 (17-21 Des): median 15 sesudah 295 vs 15 sebelum 422 divonis GAGAL padahal sebarannya sama."""
        c = db.buka(':memory:')
        dasar = [60, 90, 120, 150, 200, 260, 300, 420, 500, 700, 900, 1400, 2500, 90, 310]
        isi(c, 'nimbrung', 0, dasar * 3)
        r = {'area': 'nimbrung_nicho', 'ubah': 'x', 'hipotesis': 'h', 'lolos_rasio': 1.3, 'gagal_rasio': 0.8, 'n': 30}
        masa_uji.catat(c, r, 'ghi', mulai='2026-12-12T00:00+07:00')
        isi(c, 'nimbrung', 50, [int(x * 0.85) for x in dasar] * 2)
        self.assertEqual(masa_uji.vonis_rinci(c, {'nicho': c})[0]['hasil'], 'TIDAK JELAS')
        self.assertAlmostEqual(masa_uji.menang([1, 2, 3], [4, 5, 6]), 1.0)
        self.assertAlmostEqual(masa_uji.menang([5, 5], [5, 5]), 0.5)
        self.assertIsNone(masa_uji.menang([], [1]))

    def test_perbaikan_tidak_membuka_masa_uji(self):
        c = db.buka(':memory:')
        self.assertIsNone(masa_uji.catat(c, {'area': 'perbaikan', 'ubah': 'x'}, 'h'))
        self.assertEqual(masa_uji.terbuka(c), [])


if __name__ == '__main__':
    unittest.main()
