"""Kaizen angka: ambang skor post saat pemilik diam (pemilik 21 Nov: "misal nanti skor 7 aturannya berubah ya otomatis juga")."""
import json
import unittest

from alat import ambang, catat, db, usulan, waktu

KINI = waktu.urai('2026-11-21T22:00:00+07:00')


class UjiAmbang(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.n = 0

    def post(self, peluang, views, jam_lalu=48):
        self.n += 1
        pid = 'P%d' % self.n
        terbit = waktu.iso(KINI.__class__.fromtimestamp(KINI.timestamp() - jam_lalu * 3600, KINI.tzinfo))
        cur = self.conn.execute('INSERT INTO draf (dibuat, slot, teks, skor, lolos, penulis) VALUES (?, ?, ?, ?, 1, \'uji\')',
                                (terbit, '13:00', 'teks ' + pid, json.dumps({'peluang': peluang})))
        catat.simpan_post(self.conn, {'id': pid, 'jenis': 'post', 'teks': 'teks ' + pid, 'terbit': terbit, 'status': 'tayang',
                                      'url': 'https://www.threads.com/@nicho.thori/post/' + pid})
        self.conn.execute('UPDATE post SET draf_id = ? WHERE id = ?', (cur.lastrowid, pid))
        catat.simpan_angka(self.conn, pid, {'views': views, 'umur_menit': jam_lalu * 60, 'dicatat': waktu.iso(KINI)})
        self.conn.commit()

    def test_awal_7_dan_data_sekarang_tetap(self):
        # data nicho 13-21 Nov: skor 6 -> 22, 21, 157, 56, 218, 25; skor 7 -> 104, 44, 97, 126, 188, 4200, 195
        for v in (22, 21, 157, 56, 218, 25):
            self.post(6.0, v)
        for v in (104, 44, 97, 126, 188, 4200, 195):
            self.post(7.0, v)
        self.assertEqual(ambang.berlaku(self.conn), 7.0)
        h = ambang.kalibrasi(self.conn, KINI)
        self.assertFalse(h['berubah'])
        self.assertEqual(h['baru'], 7.0)
        self.assertEqual(h['kelompok']['< 7']['n'], 6)

    def test_naik_bila_skor_tepat_di_ambang_kalah_jauh(self):
        for v in (30, 40, 50, 20, 35):
            self.post(7.0, v)
        for v in (150, 200, 120, 300, 90):
            self.post(8.0, v)
        h = ambang.kalibrasi(self.conn, KINI)
        self.assertTrue(h['berubah'])
        self.assertEqual((h['lama'], h['baru']), (7.0, 8.0))
        self.assertEqual(ambang.berlaku(self.conn), 8.0)
        self.assertIn('7 -> 8', ambang.teks_wa(h))

    def test_turun_bila_skor_di_bawah_ambang_sama_bagus(self):
        for v in (120, 100, 140, 90, 130):
            self.post(6.0, v)
        for v in (110, 120, 130, 100, 150):
            self.post(7.0, v)
        h = ambang.kalibrasi(self.conn, KINI)
        self.assertEqual((h['lama'], h['baru']), (7.0, 6.0))

    def test_bukti_kurang_dari_5_post_tidak_berubah(self):
        for v in (10, 10, 10, 10):
            self.post(7.0, v)
        for v in (500, 500, 500, 500, 500):
            self.post(8.0, v)
        self.assertFalse(ambang.kalibrasi(self.conn, KINI)['berubah'])

    def test_post_muda_dan_terlalu_lama_tidak_dihitung(self):
        for v in (10, 10, 10, 10, 10):
            self.post(7.0, v, jam_lalu=5)                  # < 24 jam
        for v in (500, 500, 500, 500, 500):
            self.post(8.0, v, jam_lalu=24 * 40)            # > 28 hari
        self.assertEqual(ambang.data(self.conn, KINI), [])

    def test_batas_atas_8_dan_jeda_7_hari(self):
        for v in (30, 40, 50, 20, 35):
            self.post(7.0, v)
        for v in (150, 200, 120, 300, 90):
            self.post(8.0, v)
        self.assertTrue(ambang.kalibrasi(self.conn, KINI)['berubah'])        # 7 -> 8
        besok = KINI.__class__.fromtimestamp(KINI.timestamp() + 86400, KINI.tzinfo)
        h = ambang.kalibrasi(self.conn, besok)
        self.assertFalse(h['berubah'])
        self.assertIn('1x per 7 hari', h['alasan'])
        minggu_depan = KINI.__class__.fromtimestamp(KINI.timestamp() + 8 * 86400, KINI.tzinfo)
        self.assertLessEqual(ambang.kalibrasi(self.conn, minggu_depan)['baru'], ambang.ATAS)

    def test_usulan_memakai_ambang_yang_berlaku(self):
        for v in (30, 40, 50, 20, 35):
            self.post(7.0, v)
        for v in (150, 200, 120, 300, 90):
            self.post(8.0, v)
        ambang.kalibrasi(self.conn, KINI)                                     # ambang jadi 8
        lolos = [{'teks': 'panggilan interview gak ngotak', 'skor': {'peluang': 7, 'arousal': 7, 'cringe': 1, 'janji': 'marah_bareng'}}]
        usulan.buat(self.conn, 'post', lolos, slot='20:30', sekarang=KINI)
        u = self.conn.execute('SELECT rekomendasi, diam FROM usulan').fetchone()
        self.assertEqual((u['rekomendasi'], u['diam']), (1, 0))             # skor 7 kini ragu
        self.assertIn('ragu: skor rekomendasi 7 < 8', self.conn.execute('SELECT teks FROM kabar ORDER BY id DESC').fetchone()[0])


class UjiLaporanMalam(unittest.TestCase):
    def test_laporan_malam_menjalankan_kalibrasi_tanpa_galat(self):
        # 21 Nov 21.33: "kalibrasi ambang gagal: name 'ambang' is not defined" (impor modul tidak terpasang di otomat)
        from unittest import mock
        from alat import evaluasi, kabar, otomat
        conn = db.buka(':memory:')
        malam = waktu.urai('2026-11-21T21:40:00+07:00')
        with mock.patch.object(kabar, 'teks_laporan', return_value='laporan'), \
                mock.patch.object(evaluasi, 'jalankan', return_value={}), \
                mock.patch.object(evaluasi, 'teks_wa', return_value='kaizen'), \
                mock.patch.object(otomat, '_log'):
            otomat.laporan_malam(conn, malam)
        teks = [r[0] for r in conn.execute('SELECT teks FROM kabar')]
        self.assertFalse(any('kalibrasi ambang gagal' in x for x in teks), teks)


if __name__ == '__main__':
    unittest.main()
