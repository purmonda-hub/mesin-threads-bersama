"""17 Des: tanda "menanyakan AI" hanya bila kata AI/bot/admin ditujukan ke penulis/akun (2 tanda palsu 11 & 17 Des)."""
import unittest

from alat.jawab import tanya_ai


class UjiTanyaAi(unittest.TestCase):
    def test_benar_ditandai(self):
        for t in ('ini AI ya?', 'kamu bot ya kak', 'pake chatgpt ya kak nulisnya?', 'mas ini admin akun threads?',
                  'beneran manusia kan?', 'ini ditulis AI bukan sih', 'akun ini dikelola AI?'):
            self.assertTrue(tanya_ai(t), t)

    def test_palsu_tidak_ditandai(self):
        for t in ('ini admin nya yg ga paham apa emg disuruh si bos begitu',
                  'nnti THR yg cair kan hnya gapok, otomatis BPJS jg pasti imut bgt kenapa?',
                  'Claude udah bisa nyariin loker, terus kita gimana?', 'kerjaan admin kantor tuh apa sih',
                  'AI bakal gantiin kerjaan kita ga ya?', 'mesin absen kantor rusak lagi kok'):
            self.assertFalse(tanya_ai(t), t)


if __name__ == '__main__':
    unittest.main()
