"""Kaizen 28 Nov: slot 20:30 kosong (18 draf, 0 lolos). Brief penulis nicho saling bertentangan: aturan 10 Nov "paling banyak
satu draf soal kerja" vs peta manusia 27 Nov "dahulukan rekrutmen", dan format cerita kecil mendorong adegan haru rumah tangga.
Draf 21-28 Nov: tema kerja lolos 12/99, rumah 4/70; draf menyebut istri lolos 2/67 vs 17/146."""
import unittest

from alat import tulis


class ArahTemaNicho(unittest.TestCase):
    def setUp(self):
        self.s = tulis.sistem_penulis(tulis.muat_profil(), prompt=tulis.PROMPT_POST)

    def test_kerja_tidak_lagi_dibatasi_satu_draf(self):
        self.assertNotIn('PALING BANYAK SATU yang tentang kerja', self.s)
        self.assertIn('dunia kerja & cari kerja DIDAHULUKAN', self.s)

    def test_tetap_ada_draf_di_luar_kerja(self):
        self.assertIn('minimal SATU draf menunggangi topik lain', self.s)
        self.assertIn('Minimal satu draf bertema di luar loker/rekrutmen', self.s)

    def test_adegan_haru_rumah_tangga_bukan_panggung(self):
        self.assertIn('JANGAN jadikan adegan haru rumah tangga sebagai panggung cerita', self.s)
        self.assertIn('(post PS5 "lunasin utang', self.s)       # bentuk istri yang terbukti (316 views) tetap boleh

    def test_haru_bukan_janji_post_nicho(self):
        # Kaizen 29 Nov: draf post berjanji haru lolos juri 0/56 (22-29 Nov), cringe 7,8; brief masih menyuruh "emosi haru".
        self.assertNotIn('emosi haru/getir', self.s)
        self.assertNotIn('janji **haru** (13 vs 6)', self.s)
        self.assertIn('**Haru TIDAK dipakai**', self.s)
        contoh = self.s.split('## Format jawaban', 1)[1]
        self.assertIn('"janji_emosi": "marah_bareng|validasi|kepo|gemas"', contoh)
        self.assertNotIn('haru', contoh)

    def test_penutup_bukan_gambar_benda_diam(self):
        # Kaizen 10 Des: 0 dari 13 post >= 240 views ditutup gambar benda; 43/99 draf gugur "terasa AI" (1-10 Des)
        # disebut juri berpenutup sinematik/puitis. Benda bukti tetap dipakai, pindah ke baris tengah.
        self.assertIn('baris terakhir BUKAN gambar benda diam dan BUKAN kalimat mutiara', self.s)
        self.assertIn('Benda bukti ditaruh di baris tengah', self.s)
        self.assertIn('**benda bukti**', self.s)             # bendanya tidak dilarang

    def test_lily_tidak_ikut_berubah(self):
        import os
        with open(os.path.join(tulis.AKAR, 'persona', 'lily', 'penulis.md'), encoding='utf-8') as f:
            isi = f.read()
            self.assertNotIn('**Haru TIDAK dipakai**', isi)
            self.assertNotIn('baris terakhir BUKAN gambar benda diam', isi)


if __name__ == '__main__':
    unittest.main()
