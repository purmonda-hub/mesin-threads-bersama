"""Batas biaya Vertex 200rb/minggu (pemilik 17 Des): hemat di 60% (hanya juri/foto/konteks), habis di 100%."""
import os
import tempfile
import unittest
from unittest import mock

from alat import anggaran, db


class UjiAnggaran(unittest.TestCase):
    def setUp(self):
        anggaran._simpan.clear()
        self.p = mock.patch.object(anggaran, 'MULAI', '2000'); self.p.start(); self.addCleanup(self.p.stop)

    def db_isi(self, juta_keluar):
        p = tempfile.mktemp(suffix='.db'); c = db.buka(p)
        c.execute("INSERT INTO biaya (waktu, jalur, model, keperluan, token_masuk, token_keluar) VALUES (strftime('%Y-%m-%dT%H:%M','now','localtime','+1 minute'), 'vertex', 'gemini-4-argon', 'juri', 0, ?)",
                  (int(juta_keluar * 1e6),))
        c.commit(); c.close(); return p

    def test_usd_dan_tingkat(self):
        self.assertAlmostEqual(anggaran.usd('gemini-4-argon', 1e6, 1e6), 24.0)
        self.assertEqual(anggaran.tingkat(5, 200000, 16500), 'normal')       # Rp 82,5rb
        self.assertEqual(anggaran.tingkat(8, 200000, 16500), 'hemat')        # Rp 132rb
        self.assertEqual(anggaran.tingkat(13, 200000, 16500), 'habis')       # Rp 214,5rb

    def test_hemat_hanya_juri(self):
        p = self.db_isi(0.4)                      # 0,4 jt token keluar = $8 = Rp 132rb -> hemat
        with mock.patch.dict(os.environ, {'NICHO_DB': p}):
            self.assertTrue(anggaran.boleh_vertex('juri')[0])
            anggaran._simpan.clear()
            ok, alasan = anggaran.boleh_vertex('penulis')
        self.assertFalse(ok)
        self.assertIn('hemat', alasan)

    def test_habis_semua_berhenti(self):
        p = self.db_isi(0.7)                      # $14 = Rp 231rb
        with mock.patch.dict(os.environ, {'NICHO_DB': p}):
            ok, alasan = anggaran.boleh_vertex('juri')
        self.assertFalse(ok)
        self.assertIn('habis', alasan)

    def test_otak_pindah_ke_claude_saat_habis(self):
        from alat.otak import Otak

        class Palsu:
            def __init__(self, jalur): self.jalur = jalur
            def tanya(self, s, p): return {'teks': 'ok', 'jalur': self.jalur, 'model': 'm'}
        with mock.patch.object(anggaran, 'boleh_vertex', return_value=(False, 'anggaran Vertex habis')), \
                mock.patch('alat.otak.sedang_rehat', return_value=None):
            h = Otak([Palsu('vertex'), Palsu('claude2')]).tanya('s', 'p', keperluan='penulis')
        self.assertEqual(h['jalur'], 'claude2')


if __name__ == '__main__':
    unittest.main()
