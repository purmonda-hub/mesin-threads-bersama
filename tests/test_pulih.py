"""Mesin memperbaiki diri saat slot kosong (pemilik 24 Nov). Kejadian nyata 22-23 Nov: 51 draf, 0 lolos, tanpa kabar."""
import datetime as dt
import json
import unittest
from unittest import mock

from alat import catat, db, evaluasi, kabar, kirim, otomat, pulih, tulis, usulan, waktu

KINI = waktu.urai('2026-11-24T13:10:00+07:00')
LAMA = 'tes kerja sekarang ngeri. dikasih studi kasus 3 hari, yang pernah kalian terima apa?'
ULANG = 'mengulang kiriman lama ("tes kerja sekarang ngeri"): tulis info/sudut BARU'


def draf(teks, gagal, peluang=4):
    return {'teks': teks, 'penulis': 'uji', 'gagal': gagal, 'skor': {'peluang': peluang, 'arousal': 6, 'janji': 'haru'}, 'lolos': False}


class UjiPulih(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        catat.simpan_post(self.conn, {'id': 'L', 'jenis': 'post', 'teks': LAMA, 'terbit': '2026-11-22T13:36+07:00', 'status': 'tayang',
                                      'url': 'https://www.threads.com/@nicho.thori/post/L'})
        evaluasi.siapkan_kaizen(self.conn, KINI)
        for teks, status, kunci in (("Lanjutkan seri cetakan, contoh 'tes kerja sekarang ngeri.'", 'syarat', 0),
                                    ("Ketetapan pemilik soal 'tes kerja sekarang ngeri.'", 'syarat', 1), ('Pakai benda bukti.', 'uji', 0)):
            self.conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, kunci, dibuat, diubah) VALUES ('aturan','E',?,?,?,'a','a')",
                              (teks, status, kunci))
        self.conn.execute("INSERT INTO draf (dibuat, slot, teks, lolos, penulis, alasan) VALUES (?, '13:00 p1', 'x', 0, 'uji', ?)",
                          (waktu.iso(KINI), ULANG))
        self.conn.commit()
        self.cetakan = self.conn.execute("SELECT id FROM kaizen WHERE teks LIKE 'Lanjutkan seri cetakan, contoh%'").fetchone()[0]

    def kosong(self, n=4):
        return pulih.sesudah_kosong(self.conn, '13:00', [draf('a%d' % i, [ULANG]) for i in range(n)], KINI)

    def test_poin_bentrok_diistirahatkan_status_dan_kunci_tidak_berubah(self):
        p = self.kosong()
        self.assertIn(self.cetakan, p['istirahat'])
        self.assertTrue(p['berubah'])
        terkunci = {r['id'] for r in self.conn.execute('SELECT id FROM kaizen WHERE kunci = 1')}
        self.assertFalse(terkunci & pulih.istirahat(self.conn, KINI))
        self.assertEqual(self.conn.execute('SELECT status FROM kaizen WHERE id = ?', (self.cetakan,)).fetchone()[0], 'syarat')
        brief = evaluasi.teks_buku(evaluasi.buku(self.conn), istirahat=pulih.istirahat(self.conn, KINI))
        self.assertNotIn('Lanjutkan seri cetakan, contoh', brief)
        self.assertIn('DIISTIRAHATKAN', brief)

    def test_istirahat_habis_sesudah_72_jam(self):
        self.kosong()
        self.assertEqual(pulih.istirahat(self.conn, KINI + dt.timedelta(hours=73)), set())

    def test_sedikit_pengulangan_tidak_mengubah_buku(self):
        p = self.kosong(2)
        self.assertEqual((p['istirahat'], p['berubah']), ([], False))

    def test_frasa_ditolak_masuk_brief_penulis_dan_bahan_kaizen(self):
        with mock.patch.object(pulih.waktu, 'sekarang', return_value=KINI):
            self.assertIn('"tes kerja sekarang ngeri"', pulih.teks_frasa(self.conn))
        self.kosong()
        r = pulih.ringkas(self.conn, KINI)
        self.assertEqual(len(r['slot_kosong']), 1)
        self.assertIn(self.cetakan, r['poin_diistirahatkan'])

    def test_cadangan_hanya_yang_kalah_mutu(self):
        c = pulih.cadangan([draf('mutu', ['peluang 5.0<6', 'tebak_ai 6.0>5'], 5), draf('ulang', [ULANG], 9),
                            draf('fakta', ['klaim fakta tidak aman: FAKTA x'], 9), draf('aman', ['tidak aman diakui'], 9),
                            draf('campur', ['peluang 5.0<6', 'tidak aman diakui'], 5), draf('rendah', ['peluang 3.0<6'], 3)])
        self.assertEqual([d['teks'] for d in c], ['mutu'])

    def test_cadangan_tidak_pernah_terkirim_saat_diam_walau_skornya_tinggi(self):
        c = pulih.cadangan([draf('mutu', ['tebak_ai 6.0>5'], 9)])
        usulan.buat(self.conn, 'post', c, slot='13:00', sekarang=KINI)
        self.assertEqual(self.conn.execute('SELECT diam FROM usulan').fetchone()[0], 0)
        kirim_fn = mock.Mock()
        usulan.putus(self.conn, KINI + dt.timedelta(hours=1), kirim_fn=kirim_fn)
        kirim_fn.assert_not_called()

    def test_bahan_perbaikan_dibawa_antar_slot(self):
        for teks, alasan, skor in (('draf hampir', 'peluang 5.0<6', {'peluang': 5}), ('draf hampir', 'peluang 5.0<6; tebak_ai 6.0>5', {'peluang': 5, 'saran': 'pendekkan'}),
                                   ('ulang', ULANG, {'peluang': 9}), ('fakta', 'klaim fakta tidak aman: x', {'peluang': 9}), ('rendah', 'peluang 1.0<6', {'peluang': 1})):
            self.conn.execute("INSERT INTO draf (dibuat, slot, teks, lolos, penulis, alasan, skor) VALUES (?, '13:00 p1', ?, 0, 'uji', ?, ?)",
                              (waktu.iso(KINI), teks, alasan, json.dumps(skor)))
        b = pulih.bahan_perbaikan(self.conn, KINI)
        self.assertIn('draf hampir', b)
        self.assertEqual(b.count('draf hampir'), 1)
        self.assertIn('pendekkan', b)
        for x in ('"ulang"', '"fakta"', '"rendah"'):
            self.assertNotIn(x, b)
        self.assertIn('SEBAB GAGAL', b)
        self.assertEqual(pulih.bahan_perbaikan(self.conn, KINI + dt.timedelta(days=20)), '')

    def _draf_db(self, teks, alasan, peluang=5, menit=0, lolos=0):
        self.conn.execute("INSERT INTO draf (dibuat, slot, teks, lolos, penulis, alasan, skor) VALUES (?, '20:30 p1', ?, ?, 'uji', ?, ?)",
                          (waktu.iso(KINI - dt.timedelta(minutes=menit)), teks, lolos, alasan, json.dumps({'peluang': peluang})))

    # slot 20:30 4 Des kosong: 9 dari 18 draf menulis ulang ide "interview batal padahal pelamar sudah di lobi" yang (n 7 hari)
    # sudah gugur 38x dan 0x terkirim, karena bahan HAMPIR LOLOS terus menyodorkan versi gugurnya yang terbaru
    IDE = ['Interview yang batal cukup dikabari sebelum pelamarnya berangkat dari rumah\n\nKTP udah ditukar kartu tamu dari jam 9 pagi, '
           'pas nanya ke meja depan resepsionis bilang interviewnya batal',
           'Interview yang batal cukup dikabari sebelum pelamarnya berangkat dari rumah\n\nPelamar duduk di lobi 40 menit, kartu tamu '
           'dikalungin dari jam 9, resepsionis bilang interviewnya batal',
           'Interview yang batal cukup dikabari sebelum pelamarnya berangkat dari rumah\n\nKartu tamu di lobi baru aja dikalungin, karcis '
           'parkir motor masih di kantong, resepsionis bilang batal',
           'Jadwal interview boleh batal, asal pelamarnya dikabari sebelum keluar rumah\n\nKTP udah ditukar kartu tamu di lobi jam 9 pagi, '
           'resepsionis cuma bilang interviewnya batal']
    LAIN = 'Kerja beres cepet di kantor itu jarang berbuah naik gaji\n\nBulan lalu sistem beres sebelum tenggat, besoknya dikasih kerjaan orang lain'

    def test_ide_yang_gugur_berulang_tidak_disodorkan_lagi(self):
        for i, t in enumerate(self.IDE):
            self._draf_db(t, 'peluang 5.0<6; tebak_ai 6.0>5', peluang=6, menit=i)
        self._draf_db(self.LAIN, 'cocok_konteks 6.0<7', peluang=5, menit=30)
        b = pulih.bahan_perbaikan(self.conn, KINI)
        awal, hampir = b.split('HAMPIR LOLOS')
        self.assertIn('IDE YANG SUDAH GUGUR', awal)
        self.assertIn('gugur 4x', awal)
        self.assertIn('Jadwal interview boleh batal', awal)       # wakilnya versi terbaru
        self.assertNotIn('interview', hampir.lower())             # versi gugurnya tidak lagi diminta "tulis ulang"
        self.assertIn('Kerja beres cepet', hampir)              # ide lain yang hampir lolos tetap dibawa
        self.assertNotIn('Kerja beres cepet', awal)

    def test_ide_baru_gugur_tiga_kali_masih_boleh_diperbaiki(self):
        for i, t in enumerate(self.IDE[:3]):
            self._draf_db(t, 'peluang 5.0<6', peluang=6, menit=i)
        b = pulih.bahan_perbaikan(self.conn, KINI)
        self.assertNotIn('IDE YANG SUDAH GUGUR', b)
        self.assertIn('Interview yang batal', b)

    def test_ide_gugur_hanya_tujuh_hari_dan_tidak_melihat_masa_depan(self):
        for i, t in enumerate(self.IDE):
            self._draf_db(t, 'peluang 5.0<6', peluang=6, menit=i)
        self.assertEqual(len(pulih.ide_gugur(self.conn, KINI)), 1)
        self.assertEqual(pulih.ide_gugur(self.conn, KINI + dt.timedelta(days=8)), [])
        self.assertEqual(pulih.ide_gugur(self.conn, KINI - dt.timedelta(hours=1)), [])

    def test_poin_penangkal_tidak_diistirahatkan(self):
        c = self.conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, dibuat, diubah) VALUES ('aturan','D',"
                              "\"Ganti kata tiap post; jangan pakai lagi 'yang pernah kalian terima'.\",'dugaan','a','a')")
        p = self.kosong()
        self.assertIn(self.cetakan, p['istirahat'])
        self.assertNotIn(c.lastrowid, p['istirahat'])

    def test_saran_dan_buku_tidak_menyodorkan_frasa_yang_ditolak(self):
        with mock.patch.object(waktu, 'sekarang', return_value=KINI):
            b = evaluasi.teks_penulis({'langkah_berikut': ["tahap mcu, tutup 'kabar paling nyesek yang pernah kalian terima isinya apa?'"]},
                                      self.conn)
        self.assertIn("tutup 'kabar paling nyesek [frasa lama] isinya apa?'", b)
        self.assertIn("contoh '[frasa lama].'", b)
        self.assertIn("Ketetapan pemilik soal 'tes kerja sekarang ngeri.'", b)       # butir terkunci tidak diubah

    def test_samarkan_hanya_rangkaian_empat_kata(self):
        self.assertEqual(pulih.samarkan('tes kerja sekarang beda', [LAMA]), 'tes kerja sekarang beda')
        self.assertEqual(pulih.samarkan('x Tes kerja sekarang ngeri, dikasih y', [LAMA]), 'x [frasa lama] y')

    def test_evaluator_dan_penulis_melihat_penutup_post_utuh(self):
        teks = 'isi ' * 80 + 'penutup unik?'
        catat.simpan_post(self.conn, {'id': 'P', 'jenis': 'post', 'teks': teks, 'terbit': '2026-11-22T20:36+07:00', 'status': 'tayang',
                                      'url': 'https://www.threads.com/@nicho.thori/post/P'})
        self.assertIn('penutup unik?', evaluasi.kartu_post(self.conn, KINI)[-1]['teks'])
        self.assertIn('penutup unik?', evaluasi.data_diri(self.conn, KINI)[-1]['teks'])
        self.assertIn('penutup unik?', tulis._gaya_teks([{'jenis': 'post', 'teks': teks, 'views': 9, 'suka': 1}]))

    def test_evaluator_tahu_jam_slot_yang_berlaku(self):
        self.assertEqual(evaluasi._jadwal_slot(KINI), kirim.jadwal_aktif(kirim.muat_jadwal(), KINI)['slot'])

    def test_jantung(self):
        self.assertIn('JANTUNG', pulih.jantung(self.conn, KINI))
        self.assertIsNone(pulih.jantung(self.conn, waktu.urai('2026-11-22T20:00:00+07:00')))

    def slot(self, hasil):
        self.conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                          "('u', 'a', 'gaji habis', '2026-11-24T12:50+07:00', '2026-11-24T13:00+07:00', 5, 1, 'beranda')")
        with mock.patch.object(otomat, 'radar', return_value={}), mock.patch.object(tulis, 'pemeriksa_bawaan', return_value=None), \
                mock.patch.object(kirim, 'boleh_kirim', return_value=(True, '')), mock.patch.object(kirim, 'kirim') as k, \
                mock.patch.object(tulis, 'jalankan_slot', side_effect=hasil) as js:
            h = otomat.slot(self.conn, '13:00', KINI)
        k.assert_not_called()
        return h, js, [r[0] for r in self.conn.execute('SELECT teks FROM kabar')]

    def test_slot_kosong_dirapikan_lalu_ditulis_ulang_sekali(self):
        gagal = {'semua': [draf('a%d' % i, [ULANG]) for i in range(4)], 'lolos': [], 'putaran': 3, 'galat': []}
        ok = dict(draf('baru sama sekali', [], 7), lolos=True, gagal=[])
        h, js, teks = self.slot([gagal, {'semua': [ok], 'lolos': [ok], 'putaran': 1, 'galat': []}])
        self.assertEqual((h['status'], js.call_count), ('diusulkan', 2))
        self.assertTrue(any('tulis ulang berhasil' in t for t in teks))

    def test_tetap_kosong_dikabari_dan_tidak_dicoba_terus(self):
        gagal = {'semua': [draf('a%d' % i, [ULANG]) for i in range(4)], 'lolos': [], 'putaran': 3, 'galat': []}
        h, js, teks = self.slot([gagal, gagal])
        self.assertEqual((h['status'], js.call_count), ('kosong', 2))
        self.assertTrue(any('KOSONG' in t and 'mengulang kiriman lama' in t for t in teks))


if __name__ == '__main__':
    unittest.main()
