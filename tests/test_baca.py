import datetime as dt
import json
import unittest

from alat import baca, catat, db, waktu
from alat.penunggu import NORMAL, TAHAN, TUNGGU_PEMILIK, Penunggu
from tests.test_catat import AWAL

SEKARANG = dt.datetime(2026, 11, 7, 19, 0, tzinfo=waktu.WIB)


def iso_utc(menit_lalu):
    return (SEKARANG - dt.timedelta(minutes=menit_lalu)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def item(akun, kode, teks, menit_lalu, like='', reply='', tag=None):
    return {'url': '/@%s/post/%s' % (akun, kode), 'akun': akun, 'terbit': iso_utc(menit_lalu), 'tag': tag, 'teks': teks,
            'angka': {'Like': like, 'Reply': reply, 'Repost': '', 'Share': ''}}


HALAMAN_OK = {'url': 'https://www.threads.com/', 'kode_http': 200, 'teks_halaman': 'For you Search Activity'}


class UjiAngka(unittest.TestCase):
    def test_konversi(self):
        self.assertEqual([baca.angka(x) for x in ('', '4', '3.1K', '4K', '1,234', '1.2M', None)],
                         [0, 4, 3100, 4000, 1234, 1200000, None])


class UjiPeriksa(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')

    def test_keluar_login_berhenti(self):
        h = {'halaman': [dict(HALAMAN_OK, teks_halaman='Say more with Threads Continue with Instagram')]}
        with self.assertRaises(baca.Berhenti):
            baca.baca(self.conn, 'beranda', jalankan=lambda *a: h)
        self.assertEqual(Penunggu(self.conn).status, TUNGGU_PEMILIK)

    def test_pembatasan_berhenti(self):
        h = {'halaman': [dict(HALAMAN_OK, kode_http=429)]}
        with self.assertRaises(baca.Berhenti):
            baca.baca(self.conn, 'beranda', jalankan=lambda *a: h)
        self.assertEqual(Penunggu(self.conn).status, TAHAN)

    def test_penunggu_menolak_sebelum_membaca(self):
        Penunggu(self.conn).lapor('pemilik', 'checkpoint')
        dipanggil = []
        with self.assertRaises(baca.Berhenti):
            baca.baca(self.conn, 'beranda', jalankan=lambda *a: dipanggil.append(a) or {})
        self.assertEqual(dipanggil, [])

    def test_normal(self):
        baca.baca(self.conn, 'beranda', jalankan=lambda *a: {'halaman': [HALAMAN_OK], 'post': []})
        self.assertEqual(Penunggu(self.conn).status, NORMAL)


class UjiKlasifikasi(unittest.TestCase):
    def test_nimbrung_dan_balasan(self):
        daftar = [item('mhdibda', 'A1', 'remote work australia?', 300),
                  item('nicho.thori', 'B1', 'seek.com.au banyak bang', 290),
                  item('nicho.thori', 'P5', 'kasih aku selamat dong warga', 600),
                  item('nadisa_suna', 'C1', 'berhasil lwti hr', 500),
                  item('nicho.thori', 'B2', 'aamiin ya Allah', 400)]
        hasil = baca.klasifikasi_balasan(daftar, 'nicho.thori', {'/@nicho.thori/post/P5'})
        jenis = {x['url'].split('/')[-1]: (x['jenis'], x['target']) for x in hasil}
        self.assertEqual(jenis['B1'], ('nimbrung', '@mhdibda'))
        self.assertEqual(jenis['B2'], ('balasan', '@nadisa_suna'))


class UjiProfil(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        with open(AWAL, encoding='utf-8') as f:
            catat.impor(self.conn, json.load(f))

    def jalankan(self, mode, *arg):
        if mode == 'profil':
            return {'halaman': [dict(HALAMAN_OK, teks_halaman='nicho.thori 18 followers'), HALAMAN_OK], 'post': [
                item('nicho.thori', 'DfaFEkplFNY', 'kasih aku selamat dong warga, akhirnya di umur segini berhasil ngerasain '
                     'seporsi kemenangan finansial', 19 * 60, like='4', reply='2', tag='gajian'),
                item('nicho.thori', 'DfbYtTcFPbs', 'cewek-cewek gak usah pusing nyari rekomendasi kado', 7 * 60, like='3')],
                'balasan': [item('mhdibda', 'X1', 'Ada yang tau Remote work Australia', 900),
                            item('nicho.thori', 'Kseek', 'seek.com.au banyak bang, tantangan terberatnya cuma nahan diri',
                                 880, like='40', reply='2'),
                            item('nadisa_suna', 'N1', 'berhasil lwti hr', 1100),
                            item('nicho.thori', 'Aamiin', 'aamiin ya Allah, makasih banyak', 1000)]}
        p5 = {'balasan': [item('nadisa_suna', 'N1', 'berhasil lwti hr', 1100),
                          item('nicho.thori', 'Aamiin', 'aamiin ya Allah, makasih banyak', 1000)]}
        return {'halaman': [HALAMAN_OK] * len(arg),
                'post': [dict(p5 if u.endswith('DfaFEkplFNY') else {}, url=u,
                              views='124' if u.endswith('DfaFEkplFNY') else '57') for u in arg]}

    def test_cocok_data_lama_dan_post_baru(self):
        baca.perbarui_profil(self.conn, jalankan=self.jalankan, sekarang=SEKARANG)
        p5 = self.conn.execute("SELECT * FROM post WHERE id = 'P5'").fetchone()
        self.assertEqual(p5['url'], 'https://www.threads.com/@nicho.thori/post/DfaFEkplFNY')
        self.assertEqual(p5['terbit_perkiraan'], 0)
        self.assertEqual(p5['tag'], 'gajian')
        self.assertEqual(catat.angka_terakhir(self.conn, 'P5')['views'], 124)
        self.assertEqual(catat.angka_terakhir(self.conn, 'K1')['suka'], 40)              # seek.com.au tersambung ke K1
        baru = self.conn.execute("SELECT * FROM post WHERE id = 'DfbYtTcFPbs'").fetchone()
        self.assertEqual((baru['jenis'], baru['penulis']), ('post', 'tidak diketahui'))
        self.assertEqual(catat.angka_terakhir(self.conn, 'P5')['balasan_orang'], 1)       # nadisa saja
        pengikut = self.conn.execute('SELECT pengikut FROM akun_angka ORDER BY dicatat DESC LIMIT 1').fetchone()[0]
        self.assertEqual(pengikut, 18)
        aamiin = self.conn.execute("SELECT jenis, target FROM post WHERE id = 'Aamiin'").fetchone()
        self.assertEqual(tuple(aamiin), ('balasan', '@nadisa_suna'))                       # bukan nimbrung


class UjiViewsNol(UjiProfil):
    """10 Nov: halaman post sendiri tanpa baris "N views" = 0 views (dulu disimpan kosong); kotak Insights ikut dicatat."""

    def jalankan(self, mode, *arg):
        if mode == 'profil':
            return super().jalankan(mode, *arg)
        keluar = []
        for u in arg:
            if u.endswith('DfaFEkplFNY'):         # post sendiri, tampil, tanpa baris views
                keluar.append({'url': u, 'views': None, 'utama_cocok': True, 'utama': {'akun': 'nicho.thori'}, 'balasan': []})
            elif u.endswith('DfbYtTcFPbs'):       # post sendiri dengan kotak Insights
                keluar.append({'url': u, 'views': '3', 'utama_cocok': True, 'utama': {'akun': 'nicho.thori'}, 'balasan': [],
                               'insight': {'pemirsa': '2', 'kunjungan_profil': '1', 'pengikut_baru': '0'}})
            else:                                 # halaman tidak menampilkan post yang diminta: jangan menebak 0
                keluar.append({'url': u, 'views': None, 'utama_cocok': False, 'utama': None, 'balasan': []})
        return {'halaman': [HALAMAN_OK] * len(arg), 'post': keluar}

    def test_cocok_data_lama_dan_post_baru(self):
        baca.perbarui_profil(self.conn, jalankan=self.jalankan, sekarang=SEKARANG)
        a = catat.angka_terakhir(self.conn, 'P5')
        self.assertEqual(a['views'], 0)
        b = catat.angka_terakhir(self.conn, 'DfbYtTcFPbs')
        self.assertEqual((b['views'], b['pemirsa'], b['kunjungan_profil'], b['pengikut_baru']), (3, 2, 1, 0))
        k1 = self.conn.execute("SELECT views FROM angka WHERE post_id = 'K1' AND sumber = 'chrome:halaman'").fetchall()
        self.assertTrue(all(r['views'] is None for r in k1))               # nimbrung/halaman tak cocok: tetap kosong


class UjiBeranda(unittest.TestCase):
    def test_kandidat_nimbrung(self):
        daftar = [item('a', '1', 'segar ramai', 20, like='60', reply='12'),
                  item('b', '2', 'terlalu tua', 90, like='900', reply='40'),
                  item('c', '3', 'balasan kebanyakan', 30, like='500', reply='150'),
                  item('nicho.thori', '4', 'post sendiri', 10, like='5'),
                  item('d', '5', 'segar pelan', 50, like='5', reply='1')]
        k = baca.kandidat_nimbrung(daftar, SEKARANG)
        self.assertEqual([x['akun'] for x in k], ['a', 'd'])
        self.assertEqual(k[0]['umur_menit'], 20)

    def test_simpan_radar_idempoten(self):
        conn = db.buka(':memory:')
        daftar = [item('a', '1', 'x', 20, like='3')]
        self.assertEqual(baca.simpan_beranda(conn, daftar, '2026-11-07T19:00+07:00'), 1)
        self.assertEqual(baca.simpan_beranda(conn, daftar, '2026-11-07T19:00+07:00'), 0)


if __name__ == '__main__':
    unittest.main()
