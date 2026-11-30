"""Jawab komentar Lily: disaring dulu, urgensi >= 2, dan tidak pernah terkirim tanpa "kirim lily <n>"."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Senyap(unittest.TestCase):
    """Cetakan skrip Lily dibungkam: 25 Nov baris terakhir "slot ini ditolak pemilik" membuat sesi kaizen mengira tes gagal (mencari "OK")."""

    def run(self, result=None):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            return super().run(result)


class FakeK:
    class Galat(Exception):
        pass

    def __init__(self, balasan, post):
        self.balasan, self.post, self.kirim = balasan, post, []

    def token(self):
        return {'id': '9', 'username': 'goresanlily'}

    def riwayat(self):
        return self.post

    def panggil(self, jalur, metode, t, **q):
        if metode == 'POST':
            self.kirim.append((jalur, q))
            return {'id': 'K1'}
        return {'data': self.balasan}


class FakeOtak:
    def __init__(self, hasil):
        self.hasil = hasil

    def tanya(self, *a, **k):
        return {'teks': json.dumps(self.hasil)}


class UjiJawab(Senyap):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {'LILY_DIR': self.d}):
            s = importlib.util.spec_from_file_location('jawab_lily', os.path.join(AKAR, 'persona', 'lily', 'jawab.py'))
            self.m = importlib.util.module_from_spec(s)
            s.loader.exec_module(self.m)
        import time
        self.post = [{'id': 'P1', 'waktu': time.time() - 100, 'teks': 'bedak'}]
        self.kabar = []

    def test_saring(self):
        for teks, kunci in (('wkwk', 'terlalu pendek'), ('kamu bot ya?', 'AI'), ('anakku demam obatnya apa', 'kesehatan'), ('presiden kita gimana nih', 'topik'),
                            ('liat di http://a.b', 'tautan')):
            self.assertIn(kunci, self.m.saring(teks) or '', teks)
        self.assertIsNone(self.m.saring('aku juga gitu bun, telurnya sekilo'))

    def test_hanya_urgensi_2_dan_tidak_terkirim_tanpa_persetujuan(self):
        k = FakeK([{'id': 'a', 'username': 'x', 'text': 'bun emang kalo dikasih uang malah dipake buat yang lain ya?'},
                   {'id': 'b', 'username': 'y', 'text': 'setuju banget sih bun hehehe'}], self.post)
        o = FakeOtak([{'id': 'a', 'urgensi': 3, 'balas': 'iya kadang niatnya buat diri sendiri malah jadi telur'}, {'id': 'b', 'urgensi': 1, 'balas': 'ok'}])
        self.assertEqual(self.m.cek(self.kabar.append, otak=o, k=k), 1)
        self.assertEqual(k.kirim, [])
        self.assertIn('#1', self.kabar[0])
        with mock.patch.object(self.m.time, 'sleep'):
            self.m.setujui(1)
            self.m.cek(self.kabar.append, otak=FakeOtak([]), k=FakeK([], self.post))
            d = self.m.baca()
            self.assertIn('terkirim', {x['status'] for x in d['usul'] if x.get('nomor') == 1} or 'x')

    def _otomatis(self, balas, tolak=None):
        with open(os.path.join(self.d, 'saklar.json'), 'w') as f:
            json.dump({'jawab_otomatis': True}, f)
        k = FakeK([{'id': 'a', 'username': 'x', 'text': 'bun emang kalo dikasih uang malah dipake buat yang lain ya?'}], self.post)
        with mock.patch.object(self.m, 'karangan', return_value=tolak):
            self.m.cek(self.kabar.append, otak=FakeOtak([{'id': 'a', 'urgensi': 3, 'balas': balas}]), k=k)
        return k

    def test_otomatis_menunggu_satu_putaran_lalu_terkirim(self):
        k = self._otomatis('iya, niatnya buat diri sendiri malah kepikiran rumah')
        self.assertEqual(k.kirim, [])
        self.assertIn('otomatis', self.kabar[0])
        d = self.m.baca()
        d['usul'][0]['sesudah'] = 0
        self.m.simpan(d)
        k2 = FakeK([], self.post)
        with mock.patch.object(self.m.time, 'sleep'):
            self.m.cek(self.kabar.append, otak=FakeOtak([]), k=k2)
        self.assertEqual(len(k2.kirim), 2)

    def test_otomatis_bisa_dilewati_dan_jeda_menahan(self):
        self._otomatis('iya, niatnya buat diri sendiri malah kepikiran rumah')
        d = self.m.baca()
        d['usul'][0]['sesudah'] = 0
        self.m.simpan(d)
        with open(os.path.join(self.d, 'saklar.json'), 'w') as f:
            json.dump({'jawab_otomatis': True, 'jeda': True}, f)
        k2 = FakeK([], self.post)
        self.m.cek(self.kabar.append, otak=FakeOtak([]), k=k2)
        self.assertEqual(k2.kirim, [])
        from alat import kabar
        self.assertIn('dilewati', kabar.setuju_lily(1, lewati=True, jalur=os.path.join(self.d, 'jawab.json')))
        self.assertEqual(self.m.baca()['usul'][0]['status'], 'dilewati')

    def test_jawaban_karangan_tidak_otomatis(self):
        self._otomatis('suamiku kemarin malah ketawa pas kubilang gitu', tolak='KARANGAN: suami')
        self.assertNotIn('otomatis', self.m.baca()['usul'][0])
        self.assertIn('kirim lily 1', self.kabar[0])

    def test_tawaran_barang_tidak_dijawab(self):
        self.assertIn('tawaran', self.m.saring('bun boleh minta alamat? mau kirim hadiah'))

    def test_balasan_lily_sendiri_dan_yang_sudah_dinilai_dilewati(self):
        k = FakeK([{'id': 'a', 'username': 'goresanlily', 'text': 'update telurnya pecah satu di jalan ya'}], self.post)
        self.assertEqual(self.m.cek(self.kabar.append, otak=FakeOtak([]), k=k), 0)

    def test_sah_menolak_panjang_politik_ulangan(self):
        self.assertFalse(self.m.sah('x' * 241, []))
        self.assertFalse(self.m.sah('presiden gimana sih kita', []))
        self.assertTrue(self.m.sah('iya bun, telurnya juga pecah', []))

    def test_lewati(self):
        self.m.simpan({'nomor': 1, 'usul': [{'id': 'a', 'nomor': 1, 'waktu': 1, 'status': 'menunggu', 'balas': 'x'}]})
        self.assertTrue(self.m.setujui(1, lewati=True))
        self.assertFalse(self.m.setujui(1))


if __name__ == '__main__':
    unittest.main()
