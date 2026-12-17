import json
import unittest

from alat import catat, db, tren, tulis, waktu
from tests.test_tulis_juri import OtakTiruan

KINI = waktu.urai('2026-11-08T09:00:00+07:00')


def isi(conn, baris):
    """baris: (url, akun, teks, jam_lalu, suka, balasan, centang)"""
    for url, akun, teks, jam, suka, bls, centang in baris:
        t = waktu.iso(KINI.__class__.fromtimestamp(KINI.timestamp() - jam * 3600, KINI.tzinfo))
        conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber, centang) '
                     "VALUES (?, ?, ?, ?, '2026-11-08T08:55+07:00', ?, ?, 'chrome', ?)",
                     (url, akun, teks, t, suka, bls, centang))


TEKS_TREN = 'gaji pertama langsung habis buat bayar paylater, kalian juga gak sih'


class UjiDeteksi(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        isi(self.conn, [
            ('u1', 'a', TEKS_TREN, 2, 900, 40, 0),                       # breakout (>= 800 suka)
            ('u2', 'b', 'gaji pertama aku juga gitu, abis buat bayar paylater', 3, 50, 5, 0),
            ('u3', 'c', 'yang gaji pertama langsung bayar paylater angkat tangan', 5, 30, 2, 1),
            ('u4', 'd', 'What is your biggest reason for a side hustle', 1, 999, 9, 0),     # bukan Indonesia
            ('u5', 'e', 'resep sambel enak banget buat makan siang', 100, 500, 9, 0),        # > 72 jam
        ])

    def test_radar_segar_dan_breakout(self):
        d = tren.radar_segar(self.conn, KINI, 'nicho.thori')
        self.assertEqual(sorted(p['url'] for p in d), ['u1', 'u2', 'u3'])
        self.assertEqual([p['url'] for p in tren.breakout(d)], ['u1'])

    def test_frasa_naik_butuh_3_akun(self):
        f = tren.frasa_naik(tren.radar_segar(self.conn, KINI, 'nicho.thori'))
        self.assertIn('bayar paylater', [x['frasa'] for x in f])
        self.assertTrue(all(x['n_akun'] >= 3 for x in f))

    def test_klaim_llm_diperiksa_ulang(self):
        bahan = tren.bahan_baca(tren.radar_segar(self.conn, KINI, 'nicho.thori'))
        kode = {p['url']: 'p%02d' % i for i, p in enumerate(bahan, 1)}
        ok = tren.periksa_klaster({'nama': 'gaji pertama habis paylater', 'post': [kode['u1'], kode['u2'], kode['u3']]},
                                  bahan)
        self.assertEqual(ok['n_akun'], 3)
        self.assertEqual(ok['suka_per_akun'], round((900 + 50 + 30) / 3, 1))
        self.assertIsNone(tren.periksa_klaster({'nama': 'x', 'post': [kode['u1'], kode['u2'], 'p99']}, bahan))

    def test_perbarui_simpan_dan_buang_sensitif(self):
        bahan = tren.bahan_baca(tren.radar_segar(self.conn, KINI, 'nicho.thori'))
        ids = ['p%02d' % i for i in range(1, len(bahan) + 1)]
        o = OtakTiruan(json.dumps([{'nama': 'gaji pertama', 'jenis': 'momen', 'post': ids, 'kata_kunci': 'gaji pertama'},
                                   {'nama': 'politik', 'jenis': 'momen', 'post': ids, 'sensitif': True}]), 'claude2')
        hasil = tren.perbarui(self.conn, otak=o, sekarang=KINI, akun_sendiri='nicho.thori')
        self.assertEqual(sorted(t['nama'] for t in hasil), ['gaji pertama', 'politik'])   # 10 Nov malam: sensitif ikut dipakai
        self.assertIn('Frasa yang dipakai banyak akun', o.pesan[0][1])
        self.assertNotIn('"a"', o.pesan[0][1])                                  # akun disamarkan
        aktif = tren.tren_aktif(self.conn, KINI)
        self.assertEqual(sorted(t['nama'] for t in aktif), ['gaji pertama', 'politik'])
        self.assertTrue(next(t for t in aktif if t['nama'] == 'politik')['sensitif'])          # tandanya tetap dibawa
        self.assertFalse(tren.basi(self.conn, KINI))
        self.assertTrue(tren.basi(self.conn, waktu.urai('2026-11-08T13:00:00+07:00')))


class UjiKabarTrenBaru(unittest.TestCase):
    """Pemilik 11 Nov: "tiap ada trend baru ada laporan di wa". Tren yang sama (post anggota / kata inti) tidak diulang."""

    def tren(self, nama, url, kunci='', suka=900):
        return {'nama': nama, 'jenis': 'momen', 'ringkas': 'r', 'sudut_niche': 's', 'kata_kunci': kunci, 'n_akun': 4,
                'suka_per_akun': suka, 'umur_jam': 1.5, 'url': ['https://t/@a/post/%s' % u for u in url]}

    def test_baru_dikabarkan_sekali_yang_sama_tidak_diulang(self):
        conn = db.buka(':memory:')
        kabar = lambda: [r[0] for r in conn.execute("SELECT teks FROM kabar WHERE teks LIKE '%TREN BARU%' ORDER BY id")]
        a = self.tren('Gibran resign jadi candaan kerja', 'abc', 'gibran resign')
        self.assertEqual([t['nama'] for t in tren.kabarkan_baru(conn, [a], KINI)], [a['nama']])
        self.assertIn('Gibran resign jadi candaan kerja [momen · 4 akun · 900 suka/akun', kabar()[0])
        self.assertIn('https://t/@a/post/a', kabar()[0])
        # hitungan berikutnya: nama ditulis ulang model, post anggotanya sebagian besar sama -> bukan tren baru
        b = self.tren('Wapres mundur dibandingkan niat resign pekerja', 'abd')
        c = self.tren('gibran resign versi lain', 'xyz', 'gibran resign')         # post lain, kata inti sama
        d = self.tren('Rp14 miliar untuk selebriti ke Natuna', 'pqr', '14 M natuna', suka=7000)
        nanti = waktu.urai('2026-11-08T12:40:00+07:00')
        self.assertEqual([t['nama'] for t in tren.kabarkan_baru(conn, [b, c, d], nanti)], [d['nama']])
        self.assertEqual(len(kabar()), 2)
        self.assertEqual(tren.kabarkan_baru(conn, [b, d], nanti), [])              # tidak ada yang baru -> tidak ada kabar
        self.assertEqual(len(kabar()), 2)
        lama = waktu.urai('2026-11-12T12:40:00+07:00')                             # > 72 jam: boleh dikabarkan lagi
        self.assertEqual(len(tren.kabarkan_baru(conn, [d], lama)), 1)


class UjiPilihTSTren(unittest.TestCase):
    def test_tren_centang_dan_lokal(self):
        conn = db.buka(':memory:')
        isi(conn, [('ts_tren', 'a', 'gaji pertama habis buat paylater, kalian juga gak', 0.6, 40, 5, 0),
                   ('ts_lokal', 'b', 'sebagai warga jogja, gaji umr di sini gak masuk akal', 0.5, 90, 5, 0),
                   ('ts_luar', 'c', 'film baru seru banget, aku nonton dua kali', 0.5, 20, 5, 0),      # < 1 suka/mnt
                   ('ts_centang', 'd', 'kalian lebih suka nonton film di rumah atau bioskop', 1.2, 60, 5, 1)])
        t = [{'nama': 'gaji pertama', 'url': ['ts_tren']}]
        # ts_luar: tidak tren, tidak niche, tidak centang -> tidak dipilih; ts_tren > ts_lokal karena tren x2, lokal x0,5
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=t), 'ts_tren')
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=[]), 'ts_lokal')
        # kaizen 17 Des: utas tren yang sudah lewat 45 mnt hanya cadangan; utas 30 mnt yang lolos saringan didahulukan
        isi(conn, [('ts_tren_tua', 'g', 'gaji pertama habis buat cicilan hp, kalian juga gak', 1, 400, 5, 0)])
        t_tua = [{'nama': 'gaji pertama', 'url': ['ts_tren_tua']}]
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=t_tua), 'ts_lokal')
        conn.execute("DELETE FROM radar WHERE url IN ('ts_tren', 'ts_lokal', 'ts_tren_tua')")
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=[]), 'ts_centang')   # centang <= 75 mnt (12 Nov; dulu 3 jam)
        # 12 Nov: utas tren/centang yang sudah > 75 menit tidak lagi dipilih (terkirimnya pasti telat)
        isi(conn, [('ts_tua', 'f', 'kalian lebih suka kerja pagi atau malam', 2, 900, 5, 1)])
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=[]), 'ts_centang')
        # tebar jala (handover 10 Nov): post <= 60 mnt yang naik >= 1 suka/mnt dinimbrungi walau di luar niche
        isi(conn, [('ts_naik', 'e', 'kucing tetangga tiap pagi nungguin aku di pagar, kalian ada yg gini', 0.5, 300, 5, 0)])
        conn.execute("DELETE FROM radar WHERE url = 'ts_centang'")
        self.assertEqual(tulis.pilih_ts(conn, KINI, akun='nicho.thori', tren=[]), 'ts_naik')

    def test_gabung_tren_ke_pasar(self):
        conn = db.buka(':memory:')
        isi(conn, [('baru', 'a', 'gaji habis', 1, 10, 1, 0), ('lama', 'b', 'gaji pertama habis', 20, 900, 9, 0)])
        pasar = tulis.pasar_sekarang(conn, KINI, akun='nicho.thori')
        g = tulis.gabung_tren(conn, pasar, [{'nama': 'gaji pertama', 'url': ['lama', 'baru']}], KINI, 'nicho.thori')
        self.assertEqual({p['url']: p['tren'] for p in g}, {'baru': 'gaji pertama', 'lama': 'gaji pertama'})
        p = tulis.pesan_penulis(2, '09:30', g, [], tren=[{'nama': 'gaji pertama', 'jenis': 'momen', 'n_akun': 3,
                                                          'suka_per_akun': 300, 'umur_jam': 1, 'ringkas': 'x'}])
        self.assertIn('TREN HARI INI', p)
        self.assertIn('TREN: gaji pertama', p)


class UjiSatuJam(unittest.TestCase):
    def test_nilai_1jam(self):
        self.assertEqual(catat.nilai_1jam({'suka': 0, 'balasan_orang': 0}), 'ARSIP')            # views tak terbaca
        self.assertEqual(catat.nilai_1jam({'suka': 0, 'balasan_orang': 0, 'views': 0}), 'ARSIP')
        self.assertEqual(catat.nilai_1jam({'suka': 0, 'balasan_orang': 0, 'views': 40}), 'PERTAHANKAN')
        self.assertEqual(catat.nilai_1jam({'suka': 1, 'balasan_orang': 0}), 'PERTAHANKAN')
        self.assertEqual(catat.nilai_1jam({'balasan_orang': 0}), 'KURANG DATA')


if __name__ == '__main__':
    unittest.main()
