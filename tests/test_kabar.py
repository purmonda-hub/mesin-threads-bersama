import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from alat import db, kabar, otomat

TOKEN = 'token-uji-123'


class UjiAntrean(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')

    def test_tanpa_nomor_menunggu_lalu_sewa(self):
        kabar.kabarkan(self.conn, 'halo')
        self.assertEqual(kabar.ambil_keluar(self.conn, kini=1000), [])           # nomor pemilik belum diketahui
        kabar.keadaan(self.conn, kabar.KUNCI_NOMOR, '628100')
        p = kabar.ambil_keluar(self.conn, kini=1000)
        self.assertEqual((p[0]['nomor'], p[0]['teks']), ('628100', 'nicho.thori · halo'))
        self.assertEqual(kabar.ambil_keluar(self.conn, kini=1050), [])           # masih disewa
        self.assertEqual(len(kabar.ambil_keluar(self.conn, kini=1000 + kabar.SEWA_DETIK + 1)), 1)   # sewa habis
        kabar.lapor_terkirim(self.conn, {'id': p[0]['id'], 'ok': True, 'wa_id': ['w1']})
        self.assertEqual(kabar.ambil_keluar(self.conn, kini=9999), [])

    def test_nomor_lain_tidak_memerintah(self):
        kabar.terima(self.conn, {'id': 'a1', 'nomor': '628100', 'teks': 'status'})
        kabar.terima(self.conn, {'id': 'b1', 'nomor': '628999', 'teks': 'jeda'})      # operator horor di Melati
        self.assertEqual(kabar.keadaan(self.conn, kabar.KUNCI_NOMOR), '628100')
        self.assertFalse(kabar.keadaan(self.conn, kabar.KUNCI_JEDA))
        self.assertIsNone(self.conn.execute("SELECT 1 FROM kabar_masuk WHERE id = 'b1'").fetchone())

    def test_alarm_tidak_membanjiri(self):
        self.assertIsNotNone(kabar.kabarkan(self.conn, 'alarm', kunci='berhenti', jeda_ulang_jam=3))
        self.assertIsNone(kabar.kabarkan(self.conn, 'alarm lagi', kunci='berhenti', jeda_ulang_jam=3))

    def test_akun_lab_bertanda(self):
        kabar.kabarkan(self.conn, 'klik hari ini 12', akun='sintenasmanee_')
        self.assertTrue(self.conn.execute('SELECT teks FROM kabar').fetchone()[0].startswith('sintenasmanee_ · '))

    def test_jeda_menahan_slot_dan_nimbrung(self):
        kabar.jawab_perintah(self.conn, 'jeda')
        self.assertTrue(kabar.dijeda(self.conn))
        self.assertIn('dijeda', otomat.slot(self.conn, '09:30')['alasan'])
        self.assertIn('dijeda', otomat.nimbrung(self.conn)['alasan'])
        kabar.jawab_perintah(self.conn, 'lanjut')
        self.assertFalse(kabar.dijeda(self.conn))

    def test_status_dan_bantuan(self):
        self.assertIn('hari ini:', kabar.jawab_perintah(self.conn, 'Status?'))
        self.assertIn('perintah:', kabar.jawab_perintah(self.conn, 'apa ini'))


class UjiLayanan(unittest.TestCase):
    """Kontrak gerbang Kirana (operator-kirana internal/dasbor/dasbor.go) lewat HTTP sungguhan."""

    def setUp(self):
        self.jalur = os.path.join(tempfile.mkdtemp(), 'uji.db')
        db.buka(self.jalur).close()

        class L(kabar.Layanan):
            token = TOKEN
            buka_db = staticmethod(lambda: db.buka(self.jalur))
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), L)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.basis = 'http://127.0.0.1:%d' % self.srv.server_address[1]

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def minta(self, metode, jalur, badan=None, token=TOKEN):
        r = urllib.request.Request(self.basis + jalur, method=metode,
                                   data=json.dumps(badan).encode() if badan is not None else None,
                                   headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(r, timeout=10) as j:
            return json.loads(j.read() or b'{}')

    def test_token_salah_ditolak(self):
        with self.assertRaises(urllib.error.HTTPError) as c:
            self.minta('GET', '/api/kirana-wa/cek', token='salah')
        self.assertEqual(c.exception.code, 401)

    def test_alur_masuk_keluar_terkirim(self):
        self.assertEqual(self.minta('GET', '/api/kirana-wa/cek'),
                         {'sibuk': False, 'fitur': [], 'menunggu_jawaban': {'ada': False}})
        self.assertEqual(self.minta('GET', '/api/kirana-wa/keluar?tunggu=0'), {'pesan': []})
        self.minta('POST', '/api/kirana-wa/masuk', {'id': 'WA1', 'nomor': '628100', 'teks': 'tren',
                                                    'waktu': '2026-11-08T09:00:00Z'})
        self.minta('POST', '/api/kirana-wa/masuk', {'id': 'WA1', 'nomor': '628100', 'teks': 'tren'})     # ganda
        p = self.minta('GET', '/api/kirana-wa/keluar?tunggu=1')['pesan']
        self.assertEqual(len(p), 1)
        self.assertEqual(p[0]['nomor'], '628100')
        self.assertIn('tren hari ini', p[0]['teks'])
        self.minta('POST', '/api/kirana-wa/terkirim', {'id': p[0]['id'], 'ok': True, 'wa_id': ['x']})
        self.assertEqual(self.minta('GET', '/api/kirana-wa/keluar?tunggu=0'), {'pesan': []})
        self.assertEqual(self.minta('POST', '/api/kirana-wa/status', {'wa': 'tersambung', 'versi': 'v'}),
                         {'minta_kode': False})



class UjiMenungguJawaban(unittest.TestCase):
    def test_cek_memberi_tahu_gerbang_ada_kartu_menunggu(self):
        import re
        from alat import usulan, waktu
        conn = db.buka(':memory:')
        self.assertEqual(kabar.menunggu_jawaban(conn), {'ada': False})
        usulan.buat(conn, 'post', [{'teks': 'a', 'penulis': 'x', 'skor': {'peluang': 7, 'cringe': 1, 'janji': 'validasi'}},
                                   {'teks': 'b', 'penulis': 'x', 'skor': {'peluang': 6, 'cringe': 1, 'janji': 'validasi'}}],
                    sekarang=waktu.urai('2026-11-10T09:44:00+07:00'))
        m = kabar.menunggu_jawaban(conn)
        self.assertEqual((m['ada'], m['jenis'], m['jawaban']), (True, 'post', ['1', '2', 'kirim', 'tolak']))
        for teks, cocok in (('1', True), ('tolak', True), ('no 2', True), ('3', False), ('kok gitu sih', False)):
            self.assertEqual(bool(re.search(m['pola'], teks, re.I)), cocok, teks)
        usulan.jawab(conn, 'tolak')
        self.assertEqual(kabar.menunggu_jawaban(conn), {'ada': False})


if __name__ == '__main__':
    unittest.main()
