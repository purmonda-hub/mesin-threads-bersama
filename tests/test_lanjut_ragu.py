"""Kaizen 23 Des: slot post yang berhenti di draf 'ragu' memakai sisa jatah putarannya dulu.

Kejadian nyata 14-23 Des: 8 dari 19 slot post nicho kedaluwarsa "ragu tanpa jawaban", 7 dari 8 berhenti di putaran 1-2 dari 3
(21 Des 20:30 dan 22 Des 13:00: 3 draf, 1 lolos berpeluang 6, berhenti di putaran 1, slot kosong)."""
import unittest
from unittest import mock

from alat import db, kirim, otomat, tulis, usulan, waktu

KINI = waktu.urai('2026-12-22T13:05:00+07:00')


def lolos(teks, peluang, janji='marah_bareng'):
    return {'teks': teks, 'penulis': 'uji', 'gagal': [], 'lolos': True,
            'skor': {'peluang': peluang, 'arousal': 7, 'cringe': 1, 'janji': janji}}


def hasil(draf, putaran):
    return {'semua': list(draf), 'lolos': list(draf), 'putaran': putaran, 'galat': []}


RAGU = 'uang makan kantor yang gak pernah naik itu potong gaji pelan-pelan'
YAKIN = 'anak kontrak di timku habis kontraknya akhir bulan, sampai siang ini belum dikabarin'


class UjiLanjutRagu(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                          "('u', 'a', 'gaji habis', '2026-12-22T12:50+07:00', '2026-12-22T13:00+07:00', 5, 1, 'beranda')")
        self.conn.commit()

    def slot(self, urutan):
        with mock.patch.object(otomat, 'radar', return_value={}), mock.patch.object(tulis, 'pemeriksa_bawaan', return_value=None), \
                mock.patch.object(kirim, 'boleh_kirim', return_value=(True, '')), mock.patch.object(kirim, 'kirim') as k, \
                mock.patch.object(tulis, 'jalankan_slot', side_effect=urutan) as js:
            h = otomat.slot(self.conn, '13:00', KINI)
        k.assert_not_called()
        u = self.conn.execute("SELECT opsi, rekomendasi, diam FROM usulan WHERE jenis = 'post' ORDER BY id DESC LIMIT 1").fetchone()
        return h, js, u

    def test_draf_ragu_di_putaran_1_memakai_sisa_putaran_dan_slot_terisi(self):
        h, js, u = self.slot([hasil([lolos(RAGU, 6)], 1), hasil([lolos(YAKIN, 7)], 1)])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 2))
        self.assertEqual(js.call_args_list[1].kwargs['putaran'], otomat.PUTARAN_POST - 1)     # sisa jatah, bukan jatah baru
        self.assertTrue(js.call_args_list[1].kwargs['unggul'])
        self.assertTrue(u['diam'])                                                           # ada yang terkirim saat pemilik diam
        self.assertIn(YAKIN, usulan.json.loads(u['opsi'])[u['diam'] - 1]['teks'])
        self.assertIn(RAGU, u['opsi'])                                                       # draf ragu tetap jadi pilihan pemilik
        self.assertEqual((h['putaran'], h['draf'], h['lolos']), (2, 2, 2))

    def test_draf_yang_sudah_bisa_terkirim_tidak_ditulis_ulang(self):
        h, js, u = self.slot([hasil([lolos(YAKIN, 7)], 1)])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 1))
        self.assertTrue(u['diam'])

    def test_jatah_putaran_habis_tidak_ditambah(self):
        h, js, u = self.slot([hasil([lolos(RAGU, 6)], otomat.PUTARAN_POST)])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 1))
        self.assertFalse(u['diam'])                                                          # ragu = stop tetap berlaku

    def test_putaran_lanjutan_tetap_ragu_tidak_melonggarkan_ambang(self):
        h, js, u = self.slot([hasil([lolos(RAGU, 6)], 2), hasil([lolos(YAKIN, 6)], 1)])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 2))
        self.assertEqual(js.call_args_list[1].kwargs['putaran'], 1)
        self.assertFalse(u['diam'])

    def test_putaran_lanjutan_galat_tidak_menjatuhkan_draf_yang_ada(self):
        h, js, u = self.slot([hasil([lolos(RAGU, 6)], 1), ValueError('jawaban penulis rusak')])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 2))
        self.assertIn(RAGU, u['opsi'])
        self.assertIn('gagal', h['lanjut_ragu'])

    def test_terkirim_saat_diam_sama_dengan_hitungan_kartu(self):
        self.assertFalse(otomat.terkirim_saat_diam(self.conn, [], KINI))
        self.assertFalse(otomat.terkirim_saat_diam(self.conn, [lolos(RAGU, 6)], KINI))
        self.assertTrue(otomat.terkirim_saat_diam(self.conn, [lolos(RAGU, 6), lolos(YAKIN, 7)], KINI))
        self.assertFalse(otomat.terkirim_saat_diam(self.conn, [lolos(YAKIN, 9, janji='tawa')], KINI))   # post bercanda tidak dikirim otomatis
        self.assertFalse(otomat.terkirim_saat_diam(self.conn, [dict(lolos(YAKIN, 9), cadangan=True)], KINI))


if __name__ == '__main__':
    unittest.main()
