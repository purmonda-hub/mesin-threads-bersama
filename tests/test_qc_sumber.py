"""QC di sumber (17 Des): penulis diberi syarat lolos juri + alasan gugur tersering akun ini."""
import unittest

from alat import db, tulis, waktu


class UjiQcSumber(unittest.TestCase):
    def test_gugur_tersering_masuk_brief(self):
        c = db.buka(':memory:')
        kini = waktu.sekarang()
        for a in ['tebak_ai 7.0>5', 'tebak_ai 6.0>5; cringe 5.0>4', 'lingkup sempit: tulis untuk SEMUA pembaca (sudut "kita"/"kalian")']:
            c.execute("INSERT INTO draf (dibuat, slot, teks, penulis, lolos, alasan) VALUES (?, '13:00 p1', 'x', 'claude2', 0, ?)",
                      (waktu.iso(kini), a))
        c.execute("INSERT INTO draf (dibuat, slot, teks, penulis, lolos, alasan) VALUES (?, 'nimbrung https://x', 'x', 'claude2', 0, 'cocok_konteks 4<7')",
                  (waktu.iso(kini),))
        t = tulis.qc_sumber(c, 'post', sekarang=kini)
        self.assertIn('SYARAT LOLOS', t)
        self.assertIn('ditulis AI (tebak_ai > 5) (2)', t)
        self.assertNotIn('penutup "kalian', t)          # kata "kalian" di alasan lingkup tidak dihitung sebagai penutup
        self.assertNotIn('cocok_konteks < 7', t)        # gugur nimbrung tidak masuk brief post
        self.assertIn('cocok_konteks < 7', tulis.qc_sumber(c, 'nimbrung', sekarang=kini))

    def test_db_kosong_tetap_ada_syarat(self):
        self.assertIn('SYARAT LOLOS', tulis.qc_sumber(db.buka(':memory:'), 'post'))


if __name__ == '__main__':
    unittest.main()
