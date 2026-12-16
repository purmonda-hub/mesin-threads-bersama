"""Kaizen 16 Des: saat skor seri, post nicho bertopik yang terbukti menang DI AKUN INI (dihitung dari data) didahulukan.
Post matang 15 Nov-15 Des: Loker median 221 views (n 18, keempat breakout >= 1.800), topik lain median ±80 (n 48).
Kasus nyata: usulan 16 Des 13:00, draf Loker & draf cuti hangus sama-sama 7/8; draf cuti terkirim (16 views di 8,5 jam)."""
import unittest

from alat import catat, db, usulan

LOKER = [97, 157, 188, 4200, 195, 244, 751, 115, 9500, 157, 402, 131, 356, 698, 198, 1800, 14400, 190]
LAIN = [65, 1, 2, 2, 104, 44, 126, 56, 194, 17, 663, 284, 242, 188, 527, 115, 443, 252, 110, 301, 110, 86, 66]

DRAF_LOKER = ('Ngebatalin jadwal interview pas pelamarnya udah sampai lobi, minimal ganti ongkos pulangnya\n'
              'Pelamar yang udah 4 bulan nganggur berangkat jam 6 pagi, ganti bis dua kali')
DRAF_CUTI = ('Cuti yang gak boleh diambil gara-gara kerjaan, terus hangus di akhir tahun, mestinya diganti uang\n'
             'Oktober aku ngajuin cuti 3 hari, ditahan karena ada rilis')


def o(teks, topik=None, peluang=7, arousal=8):
    return {'teks': teks, 'peluang': peluang, 'arousal': arousal, 'jangkar': 0, 'janji': 'marah_bareng', 'topik': topik}


class UjiTopikUnggul(unittest.TestCase):
    def setUp(self):
        self.c = db.buka(':memory:')

    def isi(self, tag, views, umur=1500):
        for v in views:
            n = self.c.execute('SELECT COUNT(*) FROM post').fetchone()[0]
            pid = 'P%d' % n
            catat.simpan_post(self.c, {'id': pid, 'jenis': 'post', 'teks': 'post %d' % n, 'tag': tag,
                                       'terbit': '2026-12-01T13:00+07:00'})
            catat.simpan_angka(self.c, pid, {'dicatat': '2026-12-02T14:00+07:00', 'umur_menit': umur, 'views': v,
                                             'sumber': 'chrome:halaman'})

    def test_kasus_16des_loker_menang(self):
        self.isi('Loker', LOKER)
        self.isi(None, LAIN)
        u = usulan.topik_unggul(self.c)
        self.assertEqual((u['topik'], u['n'], u['median']), ('loker', 18, 221))
        n, alasan = usulan.rekomendasi(self.c, [o(DRAF_LOKER, 'Loker'), o(DRAF_CUTI)], jenis='post')
        self.assertEqual(n, 1)
        self.assertIn('topik Loker', alasan)
        # urutan juri dibalik pun tetap Loker
        self.assertEqual(usulan.rekomendasi(self.c, [o(DRAF_CUTI), o(DRAF_LOKER, 'Loker')], jenis='post')[0], 2)

    def test_tanpa_data_tidak_berubah(self):
        # DB kosong = perilaku lama: bonus pendirian memenangkan draf cuti
        self.assertIsNone(usulan.topik_unggul(self.c))
        self.assertEqual(usulan.rekomendasi(self.c, [o(DRAF_LOKER, 'Loker'), o(DRAF_CUTI)], jenis='post')[0], 2)

    def test_topik_tidak_lagi_menang_bonus_hilang(self):
        self.isi('Loker', [100, 120, 90, 110, 95])
        self.isi(None, [100, 130, 80, 105, 90])
        self.assertIsNone(usulan.topik_unggul(self.c))

    def test_n_kecil_tidak_dihitung(self):
        self.isi('Loker', [9500, 14400, 1800, 4200])          # 4 post < TOPIK_MIN_N
        self.isi(None, LAIN)
        self.assertIsNone(usulan.topik_unggul(self.c))

    def test_post_belum_matang_tidak_dihitung(self):
        self.isi('Loker', LOKER, umur=300)
        self.isi(None, LAIN)
        self.assertIsNone(usulan.topik_unggul(self.c))

    def test_skor_lebih_tinggi_tetap_menang(self):
        self.isi('Loker', LOKER)
        self.isi(None, LAIN)
        self.assertEqual(usulan.rekomendasi(self.c, [o(DRAF_LOKER, 'Loker'), o(DRAF_CUTI, peluang=8, arousal=8)],
                                            jenis='post')[0], 2)

    def test_bonus_tidak_memilih_draf_ragu(self):
        # Loker peluang 6 ditahan ragu_post saat pemilik diam -> jangan dipilih, slot tidak boleh kosong karenanya
        self.isi('Loker', LOKER)
        self.isi(None, LAIN)
        opsi = [o(DRAF_LOKER, 'Loker', peluang=6, arousal=9), o(DRAF_CUTI, peluang=7, arousal=8)]
        n = usulan.rekomendasi(self.c, opsi, jenis='post')[0]
        self.assertEqual(n, 2)
        self.assertEqual(usulan.pilihan_diam(opsi, n, 'post'), 2)

    def test_nimbrung_tidak_berubah(self):
        self.isi('Loker', LOKER)
        self.isi(None, LAIN)
        self.assertEqual(usulan.rekomendasi(self.c, [o(DRAF_CUTI), o(DRAF_LOKER, 'Loker')], jenis='nimbrung')[0], 1)


if __name__ == '__main__':
    unittest.main()
