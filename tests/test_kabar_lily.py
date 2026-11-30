"""WA "tolak/jeda/lanjut lily" mengubah saklar Lily dan tidak menyentuh kartu usulan nicho."""
import json
import os
import tempfile
import unittest
from unittest import mock

from alat import db, kabar, usulan


class UjiSaklarLily(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.d = tempfile.mkdtemp()

    def kirim_wa(self, i, teks):
        with mock.patch.dict(os.environ, {'LILY_DIR': self.d}), mock.patch.object(usulan, 'jawab') as j:
            kabar.terima(self.conn, {'id': str(i), 'nomor': '1', 'teks': teks})
        return j, [r[0] for r in self.conn.execute('SELECT teks FROM kabar')]

    def saklar(self):
        return json.load(open(os.path.join(self.d, 'saklar.json')))

    def test_tolak_jeda_lanjut(self):
        j, teks = self.kirim_wa(1, 'Tolak lily')
        j.assert_not_called()                                                # kartu nicho tidak ikut dijawab
        self.assertIn('tolak', self.saklar())
        self.assertIn('goresanlily', teks[-1])
        self.kirim_wa(2, 'jeda lily')
        self.assertTrue(self.saklar()['jeda'])
        self.kirim_wa(3, 'lanjut lily')
        self.assertFalse(self.saklar()['jeda'])
        self.assertNotIn('tolak', self.saklar())
        self.assertEqual(oct(os.stat(os.path.join(self.d, 'saklar.json')).st_mode & 0o777), '0o600')

    def test_tolak_biasa_tetap_untuk_nicho(self):
        j, _ = self.kirim_wa(4, 'tolak')
        j.assert_called_once()


if __name__ == '__main__':
    unittest.main()
