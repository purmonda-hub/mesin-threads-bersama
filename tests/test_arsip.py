import json
import os
import tempfile
import unittest

from alat import arsip, catat, db
from alat.baca import Berhenti
from tests.test_catat import AWAL


class UjiArsip(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        with open(AWAL, encoding='utf-8') as f:
            catat.impor(self.conn, json.load(f))
        for pid, terbit, umur, bls in (('G1', '2026-11-06T09:00+07:00', 1500, 0),      # +24j, 0 balasan -> GAGAL
                                       ('B1', '2026-11-08T05:00+07:00', 30, 0)):       # belum 2 jam
            catat.simpan_post(self.conn, {'id': pid, 'jenis': 'post', 'teks': 'teks ' + pid, 'terbit': terbit,
                                          'url': 'https://www.threads.com/@nicho.thori/post/' + pid, 'status': 'tayang'})
            catat.simpan_angka(self.conn, pid, {'views': 40, 'suka': 0, 'balasan_orang': bls, 'umur_menit': umur,
                                                'dicatat': '2026-11-08T05:30+07:00'})
        self.conn.commit()
        self.tmp = tempfile.mkdtemp()
        self.jsonl = os.path.join(self.tmp, 'angka_arsip.jsonl')
        self._asli = arsip.JALUR_JSONL
        arsip.catat_jsonl.__defaults__ = (self.jsonl,)

    def tearDown(self):
        arsip.catat_jsonl.__defaults__ = (self._asli,)

    def _jalan(self, ids, hasil_node, paksa=False):
        dipanggil = []

        def node(url):
            dipanggil.append(url)
            return dict(hasil_node, halaman=[{'url': url, 'kode_http': 200, 'teks_halaman': 'ok'}])
        lap = arsip.arsipkan(self.conn, ids, paksa, jalankan=node, tidur=lambda s: None, segarkan=False)
        return lap, dipanggil

    def test_hanya_post_gagal_yang_diarsip_dan_angka_dicatat_dulu(self):
        ev = {p['id']: e for p, a, e in arsip.calon(self.conn)}
        gagal = [i for i, e in ev.items() if e in arsip.LAYAK]
        lain = [i for i, e in ev.items() if e not in arsip.LAYAK]
        self.assertTrue(gagal)
        lap, dipanggil = self._jalan(gagal[:1] + lain[:1], {'terarsip': True, 'klik': ['Archive']})
        self.assertEqual(len(dipanggil), 1)                               # yang bukan GAGAL tidak disentuh
        self.assertIn('DIARSIP', lap[0][1])
        self.assertIn('dilewati', lap[1][1])
        status = self.conn.execute('SELECT status FROM post WHERE id = ?', (gagal[0],)).fetchone()[0]
        self.assertEqual(status, 'arsip')
        with open(self.jsonl, encoding='utf-8') as f:
            baris = [json.loads(x) for x in f]
        self.assertEqual(baris[0]['id'], gagal[0])
        self.assertIn('angka', baris[0])

    def test_tidak_terbukti_tidak_ditandai(self):
        gagal = [p['id'] for p, a, e in arsip.calon(self.conn) if e in arsip.LAYAK]
        lap, _ = self._jalan(gagal[:1], {'terarsip': False, 'klik': ['Archive'], 'cek': 'post masih tampil di profil'})
        self.assertIn('BELUM TERBUKTI', lap[0][1])
        self.assertNotEqual(self.conn.execute('SELECT status FROM post WHERE id = ?', (gagal[0],)).fetchone()[0], 'arsip')

    def test_login_hilang_berhenti(self):
        gagal = [p['id'] for p, a, e in arsip.calon(self.conn) if e in arsip.LAYAK]

        def node(url):
            return {'halaman': [{'url': url, 'kode_http': 200, 'teks_halaman': 'Log in or sign up for Threads'}]}
        with self.assertRaises(Berhenti):
            arsip.arsipkan(self.conn, gagal[:1], jalankan=node, tidur=lambda s: None, segarkan=False)


class UjiPulihkanDanMinimal(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        for i, (suka, status) in enumerate(((0, 'tayang'), (5, 'tayang'), (1, 'tayang'), (3, 'arsip'))):
            pid = 'Q%d' % i
            catat.simpan_post(self.conn, {'id': pid, 'jenis': 'post', 'teks': 'teks panjang nomor %d untuk dicari\nbaris 2' % i,
                                          'terbit': '2026-11-06T09:00+07:00', 'status': status,
                                          'url': 'https://www.threads.com/@nicho.thori/post/' + pid})
            catat.simpan_angka(self.conn, pid, {'views': 40, 'suka': suka, 'balasan_orang': 0, 'umur_menit': 1500,
                                                'dicatat': '2026-11-08T05:30+07:00'})
        self.conn.commit()
        # 21 Nov: kelas ini dulu menulis ke data/angka_arsip.jsonl ASLI (143 baris Q0..Q2 di VPS)
        self.jsonl = os.path.join(tempfile.mkdtemp(), 'angka_arsip.jsonl')
        self._asli = arsip.catat_jsonl.__defaults__
        arsip.catat_jsonl.__defaults__ = (self.jsonl,)

    def tearDown(self):
        arsip.catat_jsonl.__defaults__ = self._asli

    def test_post_yang_sudah_tidak_tampil_ditandai_tanpa_galat(self):
        # 20-21 Nov: post lama dialihkan ke profil (tidak tayang, tidak di Archive) -> pantau BERHENTI tiap 30 menit
        def node(url, mode='arsip'):
            return {'tidak_tampil': True, 'cek': 'post tidak tampil (dialihkan ke profil)',
                    'halaman': [{'url': 'https://www.threads.com/@nicho.thori', 'kode_http': 200, 'teks_halaman': 'ok'}]}
        lap = dict(arsip.arsipkan(self.conn, ['Q0'], jalankan=node, tidur=lambda s: None, segarkan=False))
        self.assertIn('TIDAK TAMPIL', lap['Q0'])
        self.assertFalse(lap['Q0'].startswith('DIARSIP'))                 # tidak dihitung ke kuota arsip harian
        p = self.conn.execute("SELECT status, catatan FROM post WHERE id = 'Q0'").fetchone()
        self.assertEqual(p['status'], 'arsip')                             # tidak dicoba lagi
        self.assertIn('tidak tampil', p['catatan'])

    def test_minimal_tampil_terlemah_dulu(self):
        dipanggil = []

        def node(url, mode='arsip'):
            dipanggil.append(url)
            return {'terarsip': True, 'halaman': [{'url': url, 'kode_http': 200, 'teks_halaman': 'ok'}]}
        lap = arsip.arsipkan(self.conn, ['Q1', 'Q0', 'Q2'], jalankan=node, tidur=lambda s: None, segarkan=False,
                             min_tampil=2)
        self.assertEqual(len(dipanggil), 1)
        self.assertTrue(dipanggil[0].endswith('/Q0'))                       # suka 0 = terlemah
        self.assertIn('dibiarkan', dict(lap)['Q2'])
        self.assertEqual(arsip.tampil(self.conn), 2)

    def test_pulihkan_lewat_potongan_teks(self):
        dipanggil = []

        def node(potong, mode='arsip'):
            dipanggil.append((potong, mode))
            return {'terpulih': True, 'halaman': [{'url': 'x', 'kode_http': 200, 'teks_halaman': 'ok'}]}
        lap = arsip.pulihkan(self.conn, ['Q3', 'Q0'], jalankan=node, tidur=lambda s: None)
        self.assertEqual(dipanggil, [('teks panjang nomor 3 untuk dicari', 'pulihkan')])
        self.assertEqual(dict(lap), {'Q3': 'DIPULIHKAN', 'Q0': 'dilewati: bukan post terarsip'})
        self.assertEqual(self.conn.execute("SELECT status FROM post WHERE id = 'Q3'").fetchone()[0], 'tayang')


if __name__ == '__main__':
    unittest.main()
