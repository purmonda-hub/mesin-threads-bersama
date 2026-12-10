"""Pemantau harian (10 Des): kaizen gagal, otak Claude mati, dan radar basi ditandai masalah."""
import unittest

from alat import db, jaga, waktu


class UjiJaga(unittest.TestCase):
    def test_tandai_masalah(self):
        n = db.buka(':memory:'); l = db.buka(':memory:')
        kini = waktu.urai('2026-12-10T08:05+07:00')
        n.execute("INSERT INTO kabar (dibuat, akun, teks, status) VALUES ('2026-12-09T22:20+07:00', 'nicho.thori', 'nicho.thori · SESI KAIZEN gagal: login habis', 'terkirim')")
        n.execute("INSERT INTO biaya (waktu, jalur, model, keperluan) VALUES ('2026-12-10T07:00+07:00', 'vertex', 'x', 'tulis')")
        h = jaga.periksa(n, l, kini)
        masalah = ' | '.join(t for m, t in h if m)
        self.assertIn('kaizen semalam', masalah)
        self.assertIn('login ulang', masalah)
        self.assertIn('radar viral', masalah)
        self.assertIn('Lily tren', masalah)
        self.assertTrue(jaga.teks(h).startswith('PEMANTAU MESIN: '))

    def test_semua_jalan(self):
        n = db.buka(':memory:')
        kini = waktu.urai('2026-12-10T08:05+07:00')
        n.execute("INSERT INTO kabar (dibuat, akun, teks, status) VALUES ('2026-12-09T22:20+07:00', 'x', 'x · SESI KAIZEN abc · TERPASANG', 'terkirim')")
        n.execute("INSERT INTO biaya (waktu, jalur, model, keperluan) VALUES ('2026-12-10T07:00+07:00', 'claude2', 'x', 'tulis')")
        n.execute("INSERT INTO radar (url, akun, teks, diambil, sumber) VALUES ('u', 'a', 't', '2026-12-10T07:30+07:00', 'uji')")
        n.execute("INSERT INTO tren (frasa, dihitung, sah) VALUES ('f', '2026-12-10T06:00+07:00', 1)")
        n.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES ('p', 'post', 't', '2026-12-09T20:30+07:00')")
        self.assertEqual([t for m, t in jaga.periksa(n, None, kini) if m], [])


if __name__ == '__main__':
    unittest.main()
