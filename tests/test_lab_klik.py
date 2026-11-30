"""Klik per Sub ID (alat/lab/klik.py): pengurai ekspor/tempelan, idempoten, ringkasan klik vs views."""
import datetime as dt
import os
import tempfile
import unittest
import unittest.mock

from alat import waktu
from alat.lab import klik, otomat, panen

KINI = waktu.urai('2026-11-11T16:00:00+07:00')


class UjiUrai(unittest.TestCase):
    def test_baris_per_klik_dihitung_satu(self):
        teks = ('Klik ID,Waktu Klik,Wilayah,Sub_id,Perujuk\n'
                'a1,2026-11-10 08:15:02,ID,lab-261110-nim1-rumah-A,threads\n'
                'a2,2026-11-10 09:40:11,ID,lab-261110-nim1-rumah-A,threads\n'
                'a3,2026-11-11 00:05:59,ID,lab-261110-post1-pakwan-T,threads\n'
                'a4,2026-11-11 00:06:00,ID,akun-lain-123,threads\n')
        self.assertEqual(klik.urai(teks), {('2026-11-10', 'lab-261110-nim1-rumah-A'): 2,
                                           ('2026-11-11', 'lab-261110-post1-pakwan-T'): 1})

    def test_baris_ringkas_dan_pemisah_lain(self):
        d = klik.urai('lab_261110_nim2_sepwan_B   17\nlab-uji-rakit 1\ntotal 18', '2026-11-10')
        self.assertEqual(d, {('2026-11-10', 'lab-261110-nim2-sepwan-B'): 17, ('2026-11-10', 'lab-uji-rakit'): 1})

    def test_tanggal_format_indonesia(self):
        self.assertEqual(klik.urai('10/11/2026 ; lab-261110-nim1-rumah-A ; 5'), {('2026-11-10', 'lab-261110-nim1-rumah-A'): 5})

    def test_sub_id_terpecah_per_kolom(self):
        teks = 'Sub_id1,Sub_id2,Sub_id3,Sub_id4,Sub_id5,Klik\nlab,261110,nim1,rumah,A,12\n'
        self.assertEqual(klik.urai(klik.baca_teks(teks), '2026-11-10'), {('2026-11-10', 'lab-261110-nim1-rumah-A'): 12})

    def test_tanpa_sub_id_lab_kosong(self):
        self.assertEqual(klik.urai('Sub_id,Klik\nabc,10\n'), {})


class UjiSimpan(unittest.TestCase):
    def setUp(self):
        self.conn = otomat.siapkan(panen.buka(':memory:'))

    def test_impor_ulang_tidak_menggandakan_dan_angka_terbesar_menang(self):
        with tempfile.TemporaryDirectory() as f:
            a = os.path.join(f, 'klik.csv')
            with open(a, 'w', encoding='utf-8') as b:
                b.write('x,2026-11-10 08:15:02,lab-261110-nim1-rumah-A\ny,2026-11-10 09:00:00,lab-261110-nim1-rumah-A\n')
            self.assertEqual(klik.impor(self.conn, a, KINI)['klik'], 2)
            self.assertEqual(klik.impor(self.conn, a, KINI)['berubah'], 0)
            self.assertEqual(klik.impor_folder(self.conn, f, KINI)[0]['berubah'], 0)
        klik.catat(self.conn, 'lab-261110-nim1-rumah-A', 1, '2026-11-10')           # lebih kecil: diabaikan
        klik.catat(self.conn, 'lab-261110-nim1-rumah-A', 9, '2026-11-10')
        self.assertEqual(otomat.klik_per_sub_id(self.conn), {'lab-261110-nim1-rumah-A': 9})

    def test_catat_menolak_sub_id_asing(self):
        with self.assertRaises(ValueError):
            klik.catat(self.conn, 'punya-orang', 3)

    def test_ringkas_klik_per_kiriman(self):
        self.assertIn('belum ada data masuk', klik.teks_ringkas(self.conn, sekarang=KINI))
        self.conn.execute("INSERT INTO kirim_lab (waktu, jenis, uji, teks, target_url, url_hasil, lengan, sub_id, status) "
                          "VALUES ('2026-11-10T09:00+07:00', 'nimbrung', 0, 'ini https://s.shopee.co.id/an_redir?x', "
                          "'https://www.threads.com/@a/post/T', 'https://www.threads.com/@lab/post/R', 'A', "
                          "'lab-261110-nim1-rumah-A', 'terkirim')")
        self.conn.execute("INSERT INTO angka_lab (url, waktu, views, sumber) VALUES ('https://www.threads.com/@lab/post/R', "
                          "'2026-11-10T12:00+07:00', 200, 'chrome')")
        klik.catat(self.conn, 'lab-261110-nim1-rumah-A', 8, '2026-11-10')
        d = klik.per_kiriman(self.conn, sekarang=KINI)
        self.assertEqual((d[0]['klik'], d[0]['views'], d[0]['rasio']), (8, 200, 0.04))
        t = klik.teks_ringkas(self.conn, sekarang=KINI)
        self.assertIn('11-10=8', t)
        self.assertIn('4.0%', t)
        self.assertIn('klik Shopee per hari', otomat.ringkasan([{'jenis': 'nimbrung', 'lengan': 'A', 'kelompok_umur': '1-2j',
                                                                'kategori': 'rumah', 'ber_link': True, 'views': 200, 'suka': 0,
                                                                'balasan': 0, 'teks': 'x'}], t))


INSIGHT = """Post insights
View post
sintenasmanee_
Views
2,147
Higher
Profile visits
0
Typical
Links
s.shopee.co
s.shopee.co
2
Clicks
s.shopee.co.id
https://s.shopee.co.id/an_redir?origin_link=https%3A%2F%2Fshopee
1
Clicks
.co.id%2Fproduct%2F545245464%2F29892396047&affiliate_id=11315762041&sub_id=lab-261110-nim2-sepwan-B
.co.id%2Fproduct%2F545245464%2F29892396047&affiliate_id=11315762041&sub_id=lab-261110-nim2-sepwan-B
3
Clicks
Views over time
All"""


class UjiKlikThreads(unittest.TestCase):
    """Pemilik 11 Nov: "evaluasi klik itu dilihat dari insight threads aja". Teks = halaman Insights nyata 11 Nov (angka klik
    baris ke-2 dan ke-3 diubah dari 0 supaya penjumlahan teruji)."""

    def setUp(self):
        self.conn = otomat.siapkan(panen.buka(':memory:'))
        self.conn.execute("INSERT INTO kirim_lab (waktu, jenis, uji, teks, target_url, url_hasil, lengan, sub_id, status) "
                          "VALUES ('2026-11-10T12:49+07:00', 'nimbrung', 0, 'ini https://s.shopee.co.id/an_redir?x', "
                          "'https://www.threads.com/@a/post/T', 'https://www.threads.com/@lab/post/R', 'B', "
                          "'lab-261110-nim2-sepwan-B', 'terkirim')")
        self.dipanggil = []

    def baca(self, mode, *arg):
        self.dipanggil.append((mode, arg))
        return {'halaman': [{'url': 'https://www.threads.com/insights/post/R', 'kode_http': 200, 'teks_halaman': 'ok'}],
                'insight': [{'url': u, 'ada': True, 'teks': INSIGHT} for u in arg]}

    def test_urai_dan_pilah_tautan_salah(self):
        d = klik.urai_insight(INSIGHT)
        self.assertEqual(d['views'], 2147)
        self.assertEqual([(t['label'][:14], t['klik']) for t in d['tautan']],
                         [('s.shopee.co', 2), ('s.shopee.co.id', 1), ('.co.id%2Fprodu', 3)])
        self.assertEqual(klik.pilah(d['tautan'], 'lab-261110-nim2-sepwan-B'), (4, 2))     # kartu s.shopee.co = tautan salah
        self.assertEqual(klik.urai_insight('Post insights\nViews\n12\nViews over time'), {'views': 12, 'tautan': []})
        self.assertEqual(klik.urai_insight('Insight postingan\nDilihat\n1.204\nTautan\nx.id\nhttps://x.id/a\n5\nKlik')['tautan'][0]['klik'], 5)

    def test_kartu_benar_tidak_dihitung_salah(self):
        # 13 Nov: kartu yang benar tampil sebagai "s.shopee.co.id" saja; yang salah hanya host lain seperti "s.shopee.co"
        benar = [{'label': 's.shopee.co.id', 'url': 'https://s.shopee.co.id/an_redir?origin_link=https%3A%2F%2Fshopee', 'klik': 0},
                 {'label': 's.shopee.co.id', 'url': 'Jual Setelan Anak & Bayi Unisex | Shopee Indonesia', 'klik': 1},
                 {'label': '.co.id%2Fproduct%2F1%2F2&affiliate_id=1&sub_id=x', 'url': '.co.id%2Fproduct%2F1%2F2&affiliate_id=1&sub_id=x', 'klik': 0}]
        self.assertEqual(klik.pilah(benar, 'x'), (1, 0))
        self.assertEqual(klik.pilah([{'label': 's.shopee.co', 'url': 's.shopee.co', 'klik': 5}], 'x'), (0, 5))
        klik.siapkan(self.conn)
        self.conn.execute("INSERT INTO klik_threads (kirim_id, url, dibaca, views, klik, klik_salah, rinci) VALUES (1, 'u', 'd', 42, 0, 1, ?)",
                          (__import__('json').dumps(benar),))
        self.assertEqual(klik.hitung_ulang(self.conn), 1)
        self.assertEqual(tuple(self.conn.execute('SELECT klik, klik_salah FROM klik_threads').fetchone()), (1, 0))

    def test_baca_simpan_dan_tidak_dibaca_ulang_sebelum_jeda(self):
        with unittest.mock.patch.object(panen, 'cek_ringan_lab', return_value=('login', None)):
            lap = klik.baca_threads(self.conn, baca=self.baca, sekarang=KINI)
            self.assertEqual((lap['dibaca'], lap['klik'], lap['klik_salah']), (1, 4, 2))
            self.assertEqual(self.dipanggil, [('insight', ('https://www.threads.com/@lab/post/R',))])
            self.assertEqual(klik.baca_threads(self.conn, baca=self.baca, sekarang=KINI)['dibaca'], 0)      # < 6 jam
            self.assertEqual(len(self.dipanggil), 1)
        d = klik.per_kiriman(self.conn, sekarang=KINI)[0]
        self.assertEqual((d['klik_threads'], d['klik_salah'], d['views']), (4, 2, 2147))
        t = klik.teks_ringkas(self.conn, sekarang=KINI)
        self.assertIn('4 ke link produk, 2 ke tautan salah', t)
        self.assertIn('lab-261110-nim2-sepwan-B (nimbrung B): 4 klik + 2 ke tautan salah (kiriman lama)', t)
        self.assertIn('(2 di antaranya dari kiriman LAMA sebelum perbaikan kartu 11 Nov', t)

    def test_bacaan_baru_mengganti_hitungan_salah_yang_lama(self):
        # 15 Nov: kiriman 12 Nov berkartu benar tercatat (1 klik, 1 salah) karena MAX(lama, baru) menyimpan hitungan aturan lama
        with unittest.mock.patch.object(panen, 'cek_ringan_lab', return_value=('login', None)):
            klik.baca_threads(self.conn, baca=self.baca, sekarang=KINI)
            self.conn.execute('UPDATE klik_threads SET klik = 9, klik_salah = 9')
            self.conn.commit()
            klik.baca_threads(self.conn, baca=self.baca, sekarang=KINI + dt.timedelta(hours=7))
        self.assertEqual(tuple(self.conn.execute('SELECT klik, klik_salah FROM klik_threads').fetchone()), (4, 2))


class UjiAkunBesar(unittest.TestCase):
    """Evaluasi 11 Nov: views balasan ~1% views akhir utas; utas dari akun >= 1.000 pengikut didahulukan."""

    def setUp(self):
        self.conn = otomat.siapkan(panen.buka(':memory:'))
        self.ko = otomat.konfig_otomat()
        self.dibaca = []

    def baca(self, mode, *arg):
        self.dibaca.append((mode, arg))
        ikut = {'besar': '2,961 followers', 'kecil': '36 followers'}
        return {'halaman': [{'url': 'https://www.threads.com/@x', 'kode_http': 200, 'teks_halaman': 'ok'}],
                'profil': [{'akun': a, 'pengikut_teks': ikut.get(a, ''), 'post': []} for a in arg]}

    def calon(self, akun, laju, relevan=('spill',)):
        return {'url': 'https://www.threads.com/@%s/post/X' % akun, 'akun': akun, 'teks': 'spill dong', 'umur_menit': 90,
                'laju': laju, 'suka': 5, 'balasan': 30, 'relevan': list(relevan)}

    def test_pengikut_dari_teks(self):
        self.assertEqual([otomat.pengikut_dari_teks(x) for x in ('2,961 followers', '25.6K followers', '1,2 rb pengikut', '')],
                         [2961, 25600, 1200, None])

    def test_akun_besar_naik_tapi_tidak_melewati_yang_nyambung_produk(self):
        calon = [self.calon('kecil', 0.9), self.calon('besar', 0.2), self.calon('lain', 0.5, relevan=())]
        with unittest.mock.patch.object(panen, 'cek_ringan_lab', return_value=('login', None)):
            urut = otomat.utamakan_akun_besar(self.conn, calon, self.ko, self.baca, KINI, tidur=lambda d: None)
            self.assertEqual([c['akun'] for c in urut], ['besar', 'kecil', 'lain'])
            self.assertEqual((urut[0]['pengikut'], urut[1]['pengikut']), (2961, 36))
            self.assertEqual(self.dibaca[0][0], 'profil')
            otomat.utamakan_akun_besar(self.conn, calon[:2], self.ko, self.baca, KINI, tidur=lambda d: None)
        self.assertEqual(len(self.dibaca), 1)                       # profil yang sudah dikenal tidak dibaca ulang


if __name__ == '__main__':
    unittest.main()
