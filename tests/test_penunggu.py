import unittest

from alat import db
from alat.penunggu import JEDA_TAHAN, MATI, NORMAL, TAHAN, TUNGGU_PEMILIK, Penunggu, golongkan


class Jam:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t

    def maju(self, detik):
        self.t += detik


class UjiPenunggu(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.jam = Jam()
        self.kabar = []
        self.p = Penunggu(self.conn, jam=self.jam, kabar=self.kabar.append)

    def test_awal_normal_boleh_aksi(self):
        self.assertEqual(self.p.status, NORMAL)
        self.assertTrue(self.p.boleh_aksi()[0])

    def test_batas_masuk_tahan_dan_tidak_boleh_cek_sebelum_jeda(self):
        self.p.lapor('batas', '429')
        self.assertEqual(self.p.status, TAHAN)
        self.assertFalse(self.p.boleh_aksi()[0])
        self.assertFalse(self.p.boleh_cek())
        self.jam.maju(JEDA_TAHAN[0] - 1)
        self.assertFalse(self.p.boleh_cek())
        self.jam.maju(1)
        self.assertTrue(self.p.boleh_cek())

    def test_cek_hanya_sekali(self):
        self.p.lapor('batas')
        self.jam.maju(JEDA_TAHAN[0])
        self.p.mulai_cek()
        self.assertFalse(self.p.boleh_cek())
        with self.assertRaises(RuntimeError):
            self.p.mulai_cek()

    def test_cek_berhasil_kembali_normal(self):
        self.p.lapor('batas')
        self.jam.maju(JEDA_TAHAN[0])
        self.p.mulai_cek()
        self.p.lapor('ok')
        self.assertEqual(self.p.status, NORMAL)
        self.assertTrue(self.p.boleh_aksi()[0])

    def test_eskalasi_1j_6j_24j_lalu_mati(self):
        self.p.lapor('batas')
        for ke, jeda in enumerate(JEDA_TAHAN):
            self.assertEqual(self.p.status, TAHAN)
            self.assertEqual(self.p.k['sampai'], self.jam() + jeda)
            self.jam.maju(jeda)
            self.p.mulai_cek()
            self.p.lapor('batas', 'masih 429')
        self.assertEqual(self.p.status, MATI)
        self.assertFalse(self.p.boleh_cek())

    def test_mati_hanya_bisa_dilanjut_pemilik(self):
        self.p.k['status'] = MATI
        self.p.lapor('ok')
        self.assertEqual(self.p.status, MATI)
        self.p.lanjut()
        self.assertEqual(self.p.status, NORMAL)

    def test_checkpoint_langsung_tunggu_pemilik_tanpa_cek_otomatis(self):
        self.p.lapor('pemilik', 'checkpoint')
        self.assertEqual(self.p.status, TUNGGU_PEMILIK)
        self.jam.maju(10 * 86400)
        self.assertFalse(self.p.boleh_cek())
        self.p.lapor('ok')
        self.assertEqual(self.p.status, TUNGGU_PEMILIK)
        self.p.lanjut()
        self.assertEqual(self.p.status, NORMAL)

    def test_aksi_bocor_saat_tahan_tidak_menambah_eskalasi(self):
        self.p.lapor('batas')
        sampai = self.p.k['sampai']
        self.p.lapor('batas')
        self.assertEqual(self.p.k['ke'], 1)
        self.assertEqual(self.p.k['sampai'], sampai)

    def test_gagal_muat_dua_kali_jadi_tahan(self):
        self.p.lapor('muat_gagal')
        self.assertEqual(self.p.status, NORMAL)
        self.p.lapor('muat_gagal')
        self.assertEqual(self.p.status, TAHAN)

    def test_gagal_muat_saat_cek_langsung_dihitung_cek_gagal(self):
        self.p.lapor('batas')
        self.jam.maju(JEDA_TAHAN[0])
        self.p.mulai_cek()
        self.p.lapor('muat_gagal')
        self.assertEqual(self.p.status, TAHAN)
        self.assertEqual(self.p.k['ke'], 2)
        self.assertFalse(self.p.k['cek'])

    def test_kabar_hanya_saat_status_berubah(self):
        self.p.lapor('batas')
        self.jam.maju(JEDA_TAHAN[0])
        self.p.mulai_cek()
        self.p.lapor('batas')            # TAHAN -> TAHAN (eskalasi), tidak dikabarkan lagi
        self.assertEqual(len(self.kabar), 1)
        self.assertIn('membatasi', self.kabar[0])

    def test_keadaan_bertahan_saat_mulai_ulang(self):
        self.p.lapor('pemilik', 'captcha')
        p2 = Penunggu(self.conn, jam=self.jam)
        self.assertEqual(p2.status, TUNGGU_PEMILIK)
        n = self.conn.execute("SELECT COUNT(*) FROM kejadian WHERE jenis = 'penunggu'").fetchone()[0]
        self.assertEqual(n, 1)


class UjiGolongkan(unittest.TestCase):
    def test_golongan(self):
        self.assertEqual(golongkan(kode_http=429), 'batas')
        self.assertEqual(golongkan('Coba lagi nanti. Kami membatasi seberapa sering...'), 'batas')
        self.assertEqual(golongkan('Try again later'), 'muat_gagal')
        self.assertEqual(golongkan('Something went wrong, please try again later. Retry Say more with Threads'),
                         'muat_gagal')                           # positif palsu 7 Nov: bukan pembatasan
        self.assertEqual(golongkan('Try Again Later. We limit how often you can do certain things'), 'batas')
        self.assertEqual(golongkan(url='https://www.threads.com/login?next=/'), 'pemilik')

    def test_teks_post_orang_bukan_tanda_pemilik(self):
        # positif palsu 8 Nov 14.49: "event/challenge" di isi post hasil pencarian
        teks = 'nonnambon13 yang sudah mengadakan event/challenge seru ini. Senang rasanya'
        url = 'https://www.threads.com/search?q=tanggal%20tua&serp_type=default&filter=recent'
        self.assertEqual(golongkan(teks, url, ada_konten=True), 'ok')
        self.assertEqual(golongkan('akun ini mencurigakan banget', url, ada_konten=True), 'ok')
        self.assertEqual(golongkan('Confirm it\'s you', 'https://www.threads.com/', ada_konten=False), 'pemilik')
        self.assertEqual(golongkan('', 'https://www.threads.com/challenge/?next=/', ada_konten=True), 'pemilik')
        self.assertEqual(golongkan('', 'https://www.threads.com/search?q=login'), 'ok')      # kata di kueri, bukan path

    def test_profil_berisi_post_orang_bukan_tanda_pemilik(self):
        # positif palsu 16 Nov 19.56: profil @qirannnn2_ dibaca untuk pengikut; post-nya memuat "mencurigakan"
        from alat import baca
        p = Penunggu(db.buka(':memory:'))
        teks = 'qirannnn2_ 1,204 followers 8jt, admin, data entry... tapi kok agak mencurigakan ya? ada yang pernah coba apply ga?'
        hasil = {'halaman': [{'url': 'https://www.threads.com/@qirannnn2_', 'kode_http': 200, 'teks_halaman': teks}],
                 'profil': [{'akun': 'qirannnn2_', 'pengikut_teks': '1,204 followers', 'post': [{'teks': '8jt, admin'}]}]}
        baca.periksa(hasil, p)
        self.assertEqual(p.status, NORMAL)
        kosong = {'halaman': [{'url': 'https://www.threads.com/', 'kode_http': 200,
                               'teks_halaman': 'We suspect automated behavior on your account'}], 'profil': [{}]}
        with self.assertRaises(baca.Berhenti):
            baca.periksa(kosong, p)                                    # halaman tanpa post: tanda asli tetap berhenti
        self.assertEqual(p.status, TUNGGU_PEMILIK)

    def test_angka_429_polos_bukan_pembatasan(self):
        # positif palsu 8 Nov: 429 = jumlah like post orang di hasil pencarian
        self.assertEqual(golongkan('Spill konten kalian yaa Translate 1 / 2 429 103 45 531 asri_dw'), 'ok')
        self.assertEqual(golongkan('HTTP ERROR 429'), 'batas')
        self.assertEqual(golongkan('Error 429: Too Many Requests'), 'batas')
        self.assertEqual(golongkan('429 Too Many Requests'), 'batas')
        self.assertEqual(golongkan(url='https://www.instagram.com/challenge/abc/'), 'pemilik')
        self.assertEqual(golongkan('We suspect automated behavior on your account'), 'pemilik')
        self.assertEqual(golongkan('Konfirmasi bahwa ini Anda'), 'pemilik')
        self.assertEqual(golongkan('beranda biasa: kasih aku selamat dong warga'), 'ok')
        self.assertEqual(golongkan(url='https://www.threads.com/@nicho.thori'), 'ok')


if __name__ == '__main__':
    unittest.main()
