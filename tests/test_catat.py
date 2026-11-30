import io
import json
import os
import unittest

from alat import AKAR, catat, db

AWAL = os.path.join(AKAR, 'data', 'awal', 'nicho_2026-11-07.json')


class UjiCatat(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        with open(AWAL, encoding='utf-8') as f:
            self.isi = json.load(f)

    def test_impor_idempoten(self):
        self.assertEqual(catat.impor(self.conn, self.isi), (8, 9))
        self.assertEqual(catat.impor(self.conn, self.isi), (8, 0))
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM angka').fetchone()[0], 9)

    def test_umur_dihitung_dari_terbit(self):
        catat.impor(self.conn, self.isi)
        a = catat.angka_terakhir(self.conn, 'P5')
        self.assertEqual(a['umur_menit'], 28)

    def test_angka_terakhir_menggabung_kolom_parsial(self):
        catat.impor(self.conn, self.isi)
        a = catat.angka_terakhir(self.conn, 'K1')
        self.assertEqual(a['views'], 2762)     # dari catatan 18.32
        self.assertEqual(a['suka'], 16)        # diperbarui notifikasi 20.35

    def test_median_tanpa_post_yang_dinilai(self):
        catat.impor(self.conn, self.isi)
        # P5: post lain dalam 7 hari = 66, 37, 226, 57 -> median 61.5
        self.assertEqual(catat.median_views(self.conn, acuan='2026-11-07T00:15+07:00', kecuali='P5'), 61.5)

    def test_nilai_2jam_v2(self):
        # pembanding jam yang sama ada: balasan asli <=1 dan suka < median -> ARSIP
        self.assertEqual(catat.nilai_2jam({'views': 120, 'suka': 2, 'balasan_orang': 1}, median_suka=5), 'ARSIP')
        self.assertEqual(catat.nilai_2jam({'views': 120, 'suka': 6, 'balasan_orang': 0}, median_suka=5), 'PERTAHANKAN')
        self.assertEqual(catat.nilai_2jam({'views': 120, 'suka': 0, 'balasan_orang': 2}, median_suka=5), 'PERTAHANKAN')
        # 0 suka setelah >=300 views -> ARSIP walau ada balasan
        self.assertEqual(catat.nilai_2jam({'views': 358, 'suka': 0, 'balasan_orang': 3}, median_suka=0), 'ARSIP')
        # cadangan tanpa pembanding: views < median views sendiri
        self.assertEqual(catat.nilai_2jam({'views': 37, 'suka': 0, 'balasan_orang': 1}, None, 66), 'ARSIP')
        self.assertEqual(catat.nilai_2jam({'views': 226, 'suka': 0, 'balasan_orang': 0}, None, 51.5), 'PERTAHANKAN')
        self.assertEqual(catat.nilai_2jam({'views': 10}, None, None), 'KURANG DATA')
        self.assertEqual(catat.nilai_2jam({'suka': 0, 'balasan_orang': 0}, None, 66), 'KURANG DATA')

    def test_median_suka_orang_jam_sama(self):
        for i, (akun, terbit, suka) in enumerate([('a', '2026-11-08T00:05+07:00', 3), ('b', '2026-11-07T23:40+07:00', 9),
                                                  ('c', '2026-11-08T00:50+07:00', 1), ('d', '2026-11-08T03:00+07:00', 99),
                                                  ('nicho.thori', '2026-11-08T00:12+07:00', 0)]):
            self.conn.execute('INSERT INTO radar (diambil, sumber, url, akun, teks, terbit, suka) VALUES (?, ?, ?, ?, ?, ?, ?)',
                              ('2026-11-08T04:00+07:00', 'beranda', 'u%d' % i, akun, 't', terbit, suka))
        self.assertEqual(catat.median_suka_orang(self.conn, '2026-11-08T00:12+07:00', 'nicho.thori'), 3)
        self.assertIsNone(catat.median_suka_orang(self.conn, '2026-11-08T06:00+07:00', 'nicho.thori'))

    def test_jendela_aturan_tidak_berlaku_mundur(self):
        catat.simpan_post(self.conn, {'id': 'W', 'jenis': 'post', 'teks': 'w', 'terbit': '2026-11-07T12:03+07:00'})
        for umur, harap in ((70, '+1j'), (130, '+2j'), (1237, 'MENUNGGU +24J'), (1450, '+24j')):
            self.conn.execute('DELETE FROM angka WHERE post_id = ?', ('W',))
            catat.simpan_angka(self.conn, 'W', {'views': 70, 'suka': 1, 'balasan_orang': 0, 'umur_menit': umur,
                                                'dicatat': '2026-11-08T08:40+07:00'})
            self.assertTrue(catat.evaluasi(self.conn, 'W')[2].startswith(harap), (umur, catat.evaluasi(self.conn, 'W')[2]))

    def test_spam_tidak_dihitung(self):
        from alat.baca import spam
        self.assertTrue(spam('mampir kak cek bio ya'))
        self.assertTrue(spam('lowongan di s.id/kerja'))
        self.assertTrue(spam('order via wa.me/62812'))
        self.assertFalse(spam('relate banget, kantorku juga gitu'))

    def test_nilai_24jam(self):
        self.assertEqual(catat.nilai_24jam({'views': 90, 'suka': 4, 'balasan_orang': 5}, 61.5), 'BERHASIL')
        self.assertEqual(catat.nilai_24jam({'views': 90, 'suka': 4, 'balasan_orang': 4}, 61.5), 'GAGAL')
        self.assertEqual(catat.nilai_24jam({'views': 50, 'suka': 4, 'balasan_orang': 9}, 61.5), 'GAGAL')
        self.assertEqual(catat.nilai_24jam({'views': 9e5, 'suka': 500, 'balasan_orang': 50}, 61.5), 'BREAKOUT')
        self.assertEqual(catat.nilai_24jam({'views': None, 'suka': 0, 'balasan_orang': 0}, None), 'GAGAL')
        self.assertEqual(catat.nilai_24jam({'views': None, 'suka': 0}, None), 'KURANG DATA')

    def test_ringkas_tidak_galat(self):
        catat.impor(self.conn, self.isi)
        keluar = io.StringIO()
        catat.ringkas(self.conn, keluar)
        self.assertIn('P5', keluar.getvalue())
        self.assertIn('median views 7 hari', keluar.getvalue())


if __name__ == '__main__':
    unittest.main()
