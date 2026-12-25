"""Pelapor bug: sidik, ambang berulang, tidak membanjiri WA, pemeriksa hanya baca."""
import json
import subprocess
import unittest

from alat import bug, db

KINI = 1798200000
MATI = ['Traceback (most recent call last):', '  File "/home/kerja/mesin-nicho/alat/otomat.py", line 509, in bedah_titik', '    h = evaluasi',
        '  File "/usr/lib/python3.12/x.py", line 3, in y', 'sqlite3.OperationalError: database is locked']


def j(unit, *teks, detik=KINI - 60):
    return [(unit, detik, t) for t in teks]


class UjiBug(unittest.TestCase):
    def setUp(self):
        self.c = db.buka(':memory:')
        self.cek = []

    def jalan(self, baris=(), kini=KINI, gagal=()):
        return bug.jalan(self.c, kini, jurnal=lambda a, b: list(baris), gagal=lambda: list(gagal),
                         pemeriksa=lambda c, r: self.cek.append(r['id']) or 'Sebab: x')

    def kabar(self):
        return [r['teks'] for r in self.c.execute('SELECT teks FROM kabar ORDER BY id')]

    def test_traceback_langsung_dilaporkan_sekali_lalu_diperiksa(self):
        self.jalan(j('nicho-otomat@pantau', *MATI))
        k = self.kabar()
        self.assertEqual(len(k), 2)
        self.assertIn('cek bug #1', k[0])
        self.assertIn('alat/otomat.py:509 bedah_titik', k[0])
        self.assertEqual(self.cek, [1])
        geser = [x.replace('509', '512') for x in MATI]                      # kode bergeser: tetap bug yang sama
        self.jalan(j('nicho-otomat@pantau', *geser, detik=KINI + 1800), KINI + 1860)
        self.assertEqual(len(self.kabar()), 2)
        self.jalan(j('nicho-otomat@pantau', *MATI, detik=KINI + 80 * 3600), KINI + 80 * 3600 + 5)
        self.assertIn('masih terjadi', self.kabar()[2])

    def test_galat_ringan_menunggu_berulang(self):
        t = 'potret utas gagal: utas tidak terbaca: https://www.threads.com/@a%d/post/X'
        self.jalan(j('nicho-lily@pantau', t % 1, t % 2))
        self.assertEqual(self.kabar(), [])
        self.jalan(j('nicho-lily@pantau', t % 3), KINI + 1800)
        self.assertIn('3x dalam 24 jam', self.kabar()[0])

    def test_timeout_sekali_dan_baris_biasa_tidak_dilaporkan(self):
        h = bug.temukan(j('nicho-otomat@radar', 'Traceback (most recent call last):', 'TimeoutError: Timeout 30000ms exceeded', 'draf 3 | lolos 2 | galat []',
                          json.dumps({'radar': {'cari': ['harga gagal: naik'], 'galat': None}}), 'cerita orang: bisnisnya gagal total'))
        self.assertEqual([x['jenis'] for x in h], ['ringan'])
        h = bug.temukan(j('nicho-otomat@slot', json.dumps({'slot': '18', 'radar': {'galat': 'galat baca: page.goto: Timeout\nCall log'}})))
        self.assertEqual(h[0]['contoh'], 'galat baca: page.goto: Timeout')

    def test_unit_gagal_tanpa_pesan(self):
        self.jalan(gagal=['nicho-kaizen'])
        self.assertIn('pembaca rasa malam', self.kabar()[0])
        self.jalan(kini=KINI + 1800, gagal=['nicho-kaizen'])
        self.assertEqual(len(self.kabar()), 2)

    def test_rahasia_disamarkan(self):
        t = bug.samar('HTTPError: https://x/y?access_token=THAAabc123&z=1 Authorization: Bearer abc.def ' + 'k' * 50)
        for r in ('THAAabc123', 'abc.def', 'k' * 50):
            self.assertNotIn(r, t)

    def test_pemeriksa_hanya_baca_dan_dibatasi(self):
        self.c.execute(bug.SKEMA)
        for i in range(4):
            self.c.execute("INSERT INTO bug (tanda, unit, contoh, kali) VALUES (?, 'u', 'x', 1)", (str(i),))
        panggil = []

        def tiru(a, **k):
            panggil.append((a, k))
            return subprocess.CompletedProcess(a, 0, 'Sebab: y', '')
        h = [bug.periksa(self.c, r, tiru) for r in self.c.execute('SELECT * FROM bug').fetchall()]
        self.assertEqual(h, ['Sebab: y'] * 3 + [None])
        a, k = panggil[0]
        self.assertEqual(a[a.index('--tools') + 1], 'Read,Grep,Glob')
        self.assertFalse([x for x in k['env'] if 'VERTEX' in x or 'TOKEN' in x])

    def test_keluaran_pembaca_rusak_jadi_galat_bukan_mati(self):
        from unittest import mock
        from alat import baca
        with mock.patch.object(baca.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, 'Error: x\n', '')):
            self.assertIn('rusak', baca.jalankan_node('post', 'u')['galat'])


if __name__ == '__main__':
    unittest.main()
