"""Lily ikut tren radar nicho (10 Des): tren sah disalin, yang sensitif/politik tidak, hitungan sama tidak digandakan."""
import json
import sqlite3
import unittest

from alat import db
from persona.lily import jalan_post as jp


class UjiSalinTren(unittest.TestCase):
    def test_salin_tren_tanpa_sensitif(self):
        n = db.buka(':memory:'); c = db.buka(':memory:')
        d = '2026-12-10T06:00+07:00'
        for nama, sens, sah in (('Curhat huruf kapital', False, 1), ('Demo DPR', True, 1), ('Tren lama', False, 0)):
            n.execute('INSERT INTO tren (frasa, dihitung, suka_per_akun, n_akun, umur_hari, sah, bukti) VALUES (?,?,?,?,?,?,?)',
                      (nama, d, 100, 3, 1, sah, json.dumps({'nama': nama, 'ringkas': nama, 'sensitif': sens, 'suka_per_akun': 100})))
        self.assertEqual(jp.salin_tren(n, c), 1)
        self.assertEqual([r[0] for r in c.execute('SELECT frasa FROM tren')], ['Curhat huruf kapital'])
        self.assertEqual(jp.salin_tren(n, c), 0)


if __name__ == '__main__':
    unittest.main()
