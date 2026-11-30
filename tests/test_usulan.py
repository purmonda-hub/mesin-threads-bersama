import json
import unittest

from alat import db, kabar, usulan, waktu
from tests.test_tulis_juri import OtakTiruan

KINI = waktu.urai('2026-11-08T13:00:00+07:00')


def draf(teks, peluang=7, cringe=2, topik=None, arousal=None):
    return {'teks': teks, 'penulis': 'claude2/opus', 'topik': topik,
            'skor': {'peluang': peluang, 'cringe': cringe, 'janji': 'validasi', 'arousal': arousal}}


class UjiUsulan(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.dikirim = []

    def kirim_palsu(self, conn, jenis, teks, **k):
        self.dikirim.append((jenis, teks, k.get('target_url'), k.get('topik')))
        return {'status': 'terkirim', 'id': 'M1', 'alasan': 'Posted'}

    def test_kartu_dan_rekomendasi_berbasis_data(self):
        # pemilik 11 Nov: "rekomendasinya gunakan berdasarkan data saja" -> peluang + arousal tertinggi; cringe tidak lagi
        # mengurutkan (di uji pasar rumus peluang - 0,5 x cringe paling buruk memisahkan pemenang)
        uid = usulan.buat(self.conn, 'post', [draf('a', 8, arousal=4), draf('b', 7, topik='Kerjaan', arousal=7, cringe=4),
                                              draf('c', 7, arousal=6)], slot='13:00', sekarang=KINI)
        u = self.conn.execute('SELECT * FROM usulan WHERE id = ?', (uid,)).fetchone()
        self.assertEqual(u['rekomendasi'], 2)                     # a: 12, b: 14, c: 13
        self.assertIn('data: peluang 7 + arousal 7', u['alasan'])
        self.assertIn('2) [peluang 7 · arousal 7 · validasi · topik Kerjaan]',
                      self.conn.execute('SELECT teks FROM kabar').fetchone()[0])
        self.assertEqual(usulan.rekomendasi(self.conn, [{'teks': 'x', 'peluang': 6}, {'teks': 'y', 'peluang': 9, 'cringe': 6},
                                                        {'teks': 'z', 'peluang': 9}], jenis='post')[0], 2)   # seri -> yang atas
        self.assertEqual(u['batas'], '2026-11-08T13:16+07:00')        # dibulatkan ke menit berikut
        k = self.conn.execute('SELECT teks FROM kabar').fetchone()[0]
        self.assertIn('USULAN POST slot 13:00', k)
        self.assertIn('topik Kerjaan', k)
        self.assertIn('rekomendasi 2', k)

    def test_nimbrung_politik_hanya_terkirim_bila_dipilih_diam_kirim_yang_lain(self):
        # pemilik 12 Nov: "ya, dan kalau tidak dikirim ganti post lain kan?" (tetap berlaku untuk nimbrung)
        pol = dict(draf('gas air mata sampai depan kampus', 8, arousal=8), politik=True)
        pol2 = dict(draf('aparat masuk kampus', 7, arousal=7), politik=True)
        pol3 = dict(draf('wapres resign duluan', 7, arousal=6), politik=True)
        biasa = draf('gaji numpang lewat tanggal 5', 6, arousal=6)
        uid = usulan.buat(self.conn, 'nimbrung', [pol, pol2, pol3, biasa], ts_url='https://t/@a/post/T', sekarang=KINI)
        u = self.conn.execute('SELECT * FROM usulan WHERE id = ?', (uid,)).fetchone()
        opsi = json.loads(u['opsi'])
        self.assertEqual([o['politik'] for o in opsi], [True, True, False])       # pilihan ke-3 diganti yang non-politik
        self.assertEqual((u['rekomendasi'], u['diam']), (1, 3))
        k = self.conn.execute('SELECT teks FROM kabar').fetchone()[0]
        self.assertIn('aku kirim no. 3 (yang bukan politik/aksi); no. 1 hanya terkirim kalau kamu pilih', k)
        self.assertIn('⚠ politik/aksi', k)
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu), [(uid, 'dikirim')])
        self.assertEqual(self.dikirim[0][1], 'gaji numpang lewat tanggal 5')

    def test_post_rekomendasi_politik_dan_diam_tidak_diganti(self):
        # pemilik 21 Nov: "yang disarankan opsi satu yang di-post opsi dua ... kalau ragu mending stop ga sih"
        pol = dict(draf('gas air mata sampai depan kampus', 8, arousal=8), politik=True)
        biasa = draf('gaji numpang lewat tanggal 5', 7, arousal=6)
        uid = usulan.buat(self.conn, 'post', [pol, biasa], slot='13:00', sekarang=KINI)
        u = self.conn.execute('SELECT * FROM usulan WHERE id = ?', (uid,)).fetchone()
        self.assertEqual((u['rekomendasi'], u['diam']), (1, 0))
        k = self.conn.execute('SELECT teks FROM kabar').fetchone()[0]
        self.assertIn('TIDAK ada yang dikirim (rekomendasinya politik/aksi', k)
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(uid, 'kedaluwarsa')])
        self.assertEqual(self.dikirim, [])

    def test_post_rekomendasi_skor_6_ragu_tidak_dikirim_saat_diam(self):
        uid = usulan.buat(self.conn, 'post', [draf('keranjang oren dua minggu', 6, arousal=6)], slot='13:00', sekarang=KINI)
        u = self.conn.execute('SELECT * FROM usulan WHERE id = ?', (uid,)).fetchone()
        self.assertEqual((u['rekomendasi'], u['diam']), (1, 0))
        self.assertIn('TIDAK ada yang dikirim (ragu: skor rekomendasi 6', self.conn.execute('SELECT teks FROM kabar').fetchone()[0])
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(uid, 'kedaluwarsa')])
        self.assertEqual(self.dikirim, [])
        self.assertEqual(self.conn.execute('SELECT catatan FROM usulan').fetchone()[0], usulan.CATATAN_RAGU)
        self.assertIn('ragu: skor rekomendasi 6', self.conn.execute('SELECT teks FROM kabar ORDER BY id DESC').fetchone()[0])

    def test_post_skor_6_tetap_terkirim_bila_pemilik_memilih(self):
        uid = usulan.buat(self.conn, 'post', [draf('keranjang oren dua minggu', 6, arousal=6)], slot='13:00', sekarang=KINI)
        usulan.jawab(self.conn, '1')
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T13:05:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(uid, 'dikirim')])

    def test_post_rekomendasi_skor_7_terkirim_saat_diam(self):
        uid = usulan.buat(self.conn, 'post', [draf('panggilan interview gak ngotak', 7, arousal=7)], slot='13:00', sekarang=KINI)
        self.assertEqual(self.conn.execute('SELECT diam FROM usulan').fetchone()[0], 1)
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(uid, 'dikirim')])

    def test_semua_politik_dan_diam_tidak_ada_yang_dikirim(self):
        pol = dict(draf('gas air mata sampai depan kampus', 8, arousal=8), politik=True)
        uid = usulan.buat(self.conn, 'nimbrung', [pol], ts_url='https://t/@a/post/T', sekarang=KINI)
        self.assertEqual(self.conn.execute('SELECT rekomendasi, diam FROM usulan').fetchone()[:], (1, 0))
        self.assertIn('TIDAK ada yang dikirim (pilihannya politik/aksi', self.conn.execute('SELECT teks FROM kabar').fetchone()[0])
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(uid, 'kedaluwarsa')])
        self.assertEqual(self.dikirim, [])
        self.assertEqual(self.conn.execute('SELECT catatan FROM usulan').fetchone()[0], usulan.CATATAN_POLITIK)

    def test_politik_tetap_terkirim_bila_pemilik_memilih(self):
        pol = dict(draf('gas air mata sampai depan kampus', 8, arousal=8), politik=True)
        usulan.buat(self.conn, 'post', [pol, draf('gaji numpang lewat', 6, arousal=6)], slot='09:30', sekarang=KINI)
        usulan.jawab(self.conn, '1')
        usulan.putus(self.conn, KINI, kirim_fn=self.kirim_palsu)
        self.assertEqual(self.dikirim[0][1], 'gas air mata sampai depan kampus')

    def test_balasan_otomatis_langsung_tanpa_kartu_usulan_lain_tetap_menunggu(self):
        # pemilik 12 Nov: "kalau jawab auto aja, ga perlu nunggu aku"
        uid_post = usulan.buat(self.conn, 'post', [draf('post menunggu', 7, arousal=7)], slot='09:30', sekarang=KINI)
        pol = dict(draf('aparat masuk kampus', 9, arousal=9), politik=True)
        uid = usulan.buat(self.conn, 'nimbrung', [pol, draf('gue juga gitu tiap tanggal tua', 6, arousal=6)],
                          ts_url='https://t/@a/post/T', sekarang=KINI, kartu_wa=False)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM kabar WHERE teks LIKE '%USULAN NIMBRUNG%'").fetchone()[0], 0)
        self.assertEqual(usulan.kirim_langsung(self.conn, uid, KINI, kirim_fn=self.kirim_palsu), 'dikirim')
        self.assertEqual([x[1] for x in self.dikirim], ['gue juga gitu tiap tanggal tua'])          # yang politik tidak dipilih
        self.assertEqual(self.conn.execute('SELECT status FROM usulan WHERE id = ?', (uid_post,)).fetchone()[0], 'menunggu')
        k = self.conn.execute('SELECT teks FROM kabar ORDER BY id DESC').fetchone()[0]
        self.assertIn('otomatis, tanpa jawaban', k)
        self.assertIn('"gue juga gitu tiap tanggal tua"', k)
        self.assertIn('ke: @a', k)                              # 28 Nov: tanpa tautan (pemilik "jangan link dong")
        self.assertNotIn('https://', k)

    def test_draf_bercanda_tidak_dikirim_otomatis(self):
        d = draf('lucu', 9)
        d['skor']['janji'] = 'tawa'
        usulan.buat(self.conn, 'post', [d], slot='12:30', sekarang=KINI)          # post bercanda: tidak dikirim otomatis
        self.assertEqual(self.conn.execute('SELECT rekomendasi FROM usulan').fetchone()[0], 0)
        self.assertIn('TIDAK ada yang dikirim', self.conn.execute('SELECT teks FROM kabar').fetchone()[0])
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu),
                         [(1, 'kedaluwarsa')])
        self.assertEqual(self.dikirim, [])

    def test_batas_dari_saat_kartu_dibuat(self):
        usulan.buat(self.conn, 'post', [draf('a')])
        batas = waktu.urai(self.conn.execute('SELECT batas FROM usulan').fetchone()[0])
        self.assertGreaterEqual((batas - waktu.sekarang()).total_seconds(), 14 * 60)

    def test_jawaban_pemilik_lalu_dikirim(self):
        usulan.buat(self.conn, 'post', [draf('a'), draf('b', topik='Kerjaan')], sekarang=KINI)
        self.assertIsNone(usulan.jawab(self.conn, 'status'))          # bukan jawaban usulan -> perintah biasa
        self.assertIn('no. 2', usulan.jawab(self.conn, '2'))
        h = usulan.putus(self.conn, KINI, kirim_fn=self.kirim_palsu)
        self.assertEqual(h, [(1, 'dikirim')])
        self.assertEqual(self.dikirim, [('post', 'b', None, 'Kerjaan')])
        u = self.conn.execute('SELECT sumber, dipilih, status FROM usulan').fetchone()
        self.assertEqual(tuple(u), ('pemilik', 2, 'dikirim'))

    def test_diam_sampai_batas_kirim_rekomendasi(self):
        usulan.buat(self.conn, 'nimbrung', [draf('x', 9), draf('y', 6)], ts_url='https://t/@a/post/T', sekarang=KINI)
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T13:05:00+07:00'), kirim_fn=self.kirim_palsu), [])
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T13:11:30+07:00'), kirim_fn=self.kirim_palsu), [])
        h = usulan.putus(self.conn, waktu.urai('2026-11-08T13:12:00+07:00'), kirim_fn=self.kirim_palsu)
        self.assertEqual(h, [(1, 'dikirim')])
        self.assertEqual(self.dikirim[0][:3], ('nimbrung', 'x', 'https://t/@a/post/T'))
        self.assertEqual(self.conn.execute('SELECT sumber FROM usulan').fetchone()[0], 'otomatis')

    def test_jawaban_telat_dicatat_tanpa_mengubah_kiriman(self):
        from unittest import mock
        usulan.buat(self.conn, 'nimbrung', [draf('a', 6), draf('b', 8)], ts_url='https://t/@a/post/T', sekarang=KINI)
        usulan.putus(self.conn, waktu.urai('2026-11-08T13:20:00+07:00'), kirim_fn=self.kirim_palsu)
        with mock.patch.object(waktu, 'sekarang', return_value=waktu.urai('2026-11-08T13:21:00+07:00')):
            b = usulan.jawab(self.conn, '1')
        self.assertIn('telat', b)
        self.assertEqual(self.dikirim[0][1], 'b')                          # yang terkirim tetap rekomendasi
        self.assertEqual(usulan.riwayat(self.conn)[0]['dipilih'], 1)        # tapi selera mencatat pilihan pemilik

    def test_tolak_dicatat_sebagai_selera(self):
        usulan.buat(self.conn, 'post', [draf('lucu maksa')], sekarang=KINI)
        self.assertIn('tidak dikirim', usulan.jawab(self.conn, 'tolak aja'))
        self.assertEqual(usulan.putus(self.conn, waktu.urai('2026-11-08T14:00:00+07:00'), kirim_fn=self.kirim_palsu), [])
        self.assertIn('✗ ditolak pemilik: "lucu maksa"', usulan.contoh_selera(self.conn, 'post'))

    def test_rekomendasi_tidak_lagi_meniru_selera_lewat_model(self):
        for i in range(3):
            usulan.buat(self.conn, 'post', [draf('serius %d' % i), draf('lucu %d' % i)], sekarang=KINI)
            usulan.jawab(self.conn, '1')
            usulan.putus(self.conn, KINI, kirim_fn=self.kirim_palsu)
        o = OtakTiruan(json.dumps({'pilih': 2, 'alasan': 'mirip yang biasa dipilih'}), 'claude2')
        n, alasan = usulan.rekomendasi(self.conn, [{'teks': 'lucu baru', 'peluang': 9}, {'teks': 'serius baru', 'peluang': 6}], o)
        self.assertEqual((n, o.pesan), (1, []))                     # model tidak ditanya; data yang memilih
        self.assertIn('data: peluang juri tertinggi', alasan)
        self.assertIn('serius 0', usulan.contoh_selera(self.conn, 'post'))   # selera tetap dicatat untuk brief penulis

    def test_kabar_terima_meneruskan_jawaban(self):
        usulan.buat(self.conn, 'post', [draf('a'), draf('b')], sekarang=KINI)
        kabar.terima(self.conn, {'id': 'W1', 'nomor': '628100', 'teks': 'kirim'})
        self.assertEqual(self.conn.execute('SELECT dipilih, status FROM usulan').fetchone()[1], 'disetujui')
        self.assertIn('rekomendasi no.', self.conn.execute('SELECT teks FROM kabar ORDER BY id DESC').fetchone()[0])


if __name__ == '__main__':
    unittest.main()
