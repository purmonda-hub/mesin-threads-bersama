"""Arsip post utama lab: angka dicatat dulu, hanya post akun lab, berhenti di kegagalan pertama, pantau melewatinya."""
import json
import os
import tempfile
import unittest

from alat import waktu
from alat.lab import arsip, otomat
from alat.lab import kirim as labkirim

AKUN = labkirim.akun_lab()
SEKARANG = waktu.urai('2026-11-13T10:50:00+07:00')


def url(kode, akun=None):
    return 'https://www.threads.com/@%s/post/%s' % (akun or AKUN, kode)


class UjiArsipLab(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = otomat.buka(os.path.join(self.tmp.name, 'lab.db'))
        self.folder = os.path.join(self.tmp.name, 'jejak')
        self.panggilan = []

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def kirim(self, jenis, url_hasil, target=None, sub_id=None):
        c = self.conn.execute(
            "INSERT INTO kirim_lab (waktu, jenis, uji, teks, target_url, url_hasil, sub_id, status) VALUES (?, ?, 0, ?, ?, ?, ?, 'terkirim')",
            ('2026-11-12T19:36:00+07:00', jenis, 'teks ' + jenis, target, url_hasil, sub_id))
        self.conn.commit()
        return c.lastrowid

    def node(self, hasil):
        def f(mode, u):
            self.panggilan.append((mode, u))
            return hasil(u) if callable(hasil) else hasil
        return f

    def jalan(self, ids, hasil):
        return arsip.arsipkan(self.conn, ids, 'uji', jalankan=self.node(hasil), tidur=lambda s: None, folder=self.folder,
                              sekarang=SEKARANG)

    def test_angka_dicatat_dulu_lalu_diarsip_dan_dilewati_pantau(self):
        p = self.kirim('post', url('A'))
        b = self.kirim('balas_sendiri', url('A1'), target=url('A'), sub_id='lab-x')
        n = self.kirim('nimbrung', url('N1'), target=url('Z', 'orang'), sub_id='lab-y')
        self.conn.execute("INSERT INTO angka_lab (url, waktu, views, suka, sumber) VALUES (?, ?, 4, 0, 'post')", (url('A'), '2026-11-13T09:00:00+07:00'))

        def hasil(u):                                          # saat node dipanggil, baris jsonl harus sudah ada
            with open(os.path.join(self.folder, 'angka_arsip.jsonl'), encoding='utf-8') as f:
                self.catatan = [json.loads(x) for x in f]
            return {'terarsip': True, 'views': '4'}
        self.assertEqual(self.jalan([p], hasil), [(p, 'DIARSIP')])
        self.assertEqual((self.catatan[0]['kirim_id'], self.catatan[0]['angka']['views']), (p, 4))
        self.assertEqual(self.catatan[0]['angka']['balasan_link'][0]['kirim_id'], b)
        self.assertEqual(self.panggilan, [('arsip', url('A'))])
        d = arsip.url_diarsip(self.conn)
        rows = {r['id']: r for r in self.conn.execute('SELECT * FROM kirim_lab')}
        self.assertEqual([arsip.tersembunyi(rows[i], d) for i in (p, b, n)], [True, True, False])
        self.assertEqual(arsip.tampil(self.conn), [])
        self.assertEqual(self.jalan([p], hasil), [(p, 'dilewati: bukan post utama lab yang masih tampil')])

    def test_berhenti_di_kegagalan_pertama_dan_tolak_post_orang(self):
        orang = self.kirim('post', url('X', 'orang_lain'))
        a, b = self.kirim('post', url('A')), self.kirim('post', url('B'))
        h = self.jalan([orang, a, b], {'galat': 'opsi Archive tidak ada di menu'})
        self.assertEqual(h, [(orang, 'dilewati: bukan post akun lab'), (a, 'GAGAL: opsi Archive tidak ada di menu')])
        self.assertEqual(self.panggilan, [('arsip', url('A'))])
        self.assertEqual(arsip.url_diarsip(self.conn), set())


if __name__ == '__main__':
    unittest.main()
