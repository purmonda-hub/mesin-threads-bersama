import unittest

from alat import chrome, db
from alat.penunggu import NORMAL, TAHAN, TUNGGU_PEMILIK, Penunggu


class UjiNilai(unittest.TestCase):
    def test_login(self):
        h = {'url': 'https://www.threads.com/', 'kode_http': 200, 'tanda_profil_sendiri': 1, 'teks': 'Untuk Anda'}
        self.assertEqual(chrome.nilai(h), (chrome.LOGIN, 'ok'))

    def test_belum_login_berhenti_tunggu_pemilik(self):
        h = {'url': 'https://www.threads.com/', 'kode_http': 200, 'tanda_profil_sendiri': 0, 'tanda_tombol_masuk': 2}
        self.assertEqual(chrome.nilai(h), (chrome.BELUM, 'pemilik'))

    def test_checkpoint_dan_429(self):
        self.assertEqual(chrome.nilai({'url': 'https://www.instagram.com/challenge/x/'})[0], chrome.PERLU_PEMILIK)
        self.assertEqual(chrome.nilai({'url': 'https://www.threads.com/', 'kode_http': 429})[0], chrome.DIBATASI)

    def test_galat_feed_bukan_pembatasan(self):
        h = {'url': 'https://www.threads.com/', 'kode_http': 200, 'tanda_profil_sendiri': 0,
             'teks': 'Log in More Something went wrong, please try again later. Retry Say more with Threads'}
        self.assertEqual(chrome.nilai(h)[0], chrome.BELUM)
        h['tanda_profil_sendiri'] = 1
        self.assertEqual(chrome.nilai(h), (chrome.LOGIN, 'muat_gagal'))

    def test_galat_dihitung_gagal_muat(self):
        self.assertEqual(chrome.nilai({'galat': 'connect ECONNREFUSED 127.0.0.1:9223'}), (chrome.GALAT, 'muat_gagal'))


class UjiCek(unittest.TestCase):
    def test_lapor_ke_penunggu(self):
        conn = db.buka(':memory:')
        status, _ = chrome.cek(conn, jalankan=lambda s: {'url': 'https://www.threads.com/', 'kode_http': 429})
        self.assertEqual(status, chrome.DIBATASI)
        self.assertEqual(Penunggu(conn).status, TAHAN)

    def test_belum_login_menahan_mesin(self):
        conn = db.buka(':memory:')
        chrome.cek(conn, jalankan=lambda s: {'url': 'https://www.threads.com/', 'tanda_profil_sendiri': 0})
        self.assertEqual(Penunggu(conn).status, TUNGGU_PEMILIK)

    def test_login_tetap_normal(self):
        conn = db.buka(':memory:')
        chrome.cek(conn, jalankan=lambda s: {'url': 'https://www.threads.com/', 'tanda_profil_sendiri': 1})
        self.assertEqual(Penunggu(conn).status, NORMAL)


if __name__ == '__main__':
    unittest.main()
