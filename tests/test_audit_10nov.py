"""Perbaikan dari audit 10 Nov 2026: galat Chrome lokal bukan pembatasan Threads, cek ringan penunggu benar-benar jalan,
radar gagal sekali tidak membatalkan slot/nimbrung, token Vertex tahan galat, selera pemilik per jenis & berlabel benar."""
import json
import subprocess
import unittest

from alat import baca, db, otomat, usulan, waktu
from alat.baca import Berhenti
from alat.otak import OtakGagal, TokenPerintah
from alat.penunggu import JEDA_TAHAN, NORMAL, TAHAN, TUNGGU_PEMILIK, Penunggu, galat_lokal
from tests.test_penunggu import Jam
from tests.test_tulis_juri import OtakTiruan
from tests.test_usulan import KINI, draf

GALAT_CDP = ('browserType.connectOverCDP: Timeout 15000ms exceeded.\nCall log:\n  - <ws preparing> retrieving websocket '
             'url from http://127.0.0.1:9224')


class UjiGalatLokal(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')

    def test_pola(self):
        self.assertTrue(galat_lokal(GALAT_CDP))
        self.assertTrue(galat_lokal('connect ECONNREFUSED 127.0.0.1:9223'))
        self.assertTrue(galat_lokal('mouse.wheel: Target page, context or browser has been closed'))   # Chrome diperbarui apt 27 Nov
        self.assertFalse(galat_lokal('page.goto: Timeout 45000ms exceeded. navigating to "https://www.threads.com/"'))
        self.assertFalse(galat_lokal(None))

    def test_galat_cdp_berulang_tidak_menjadi_tahan(self):
        for _ in range(3):                                   # 9 Nov: 2x galat ini -> lab TAHAN 21 jam
            with self.assertRaises(Berhenti) as c:
                baca.baca(self.conn, 'beranda', jalankan=lambda *a: {'galat': GALAT_CDP})
            self.assertIn('galat lokal', str(c.exception))
        p = Penunggu(self.conn)
        self.assertEqual((p.status, p.k['gagal_muat']), (NORMAL, 0))

    def test_galat_muat_threads_tetap_dihitung(self):
        galat = {'galat': 'page.goto: Timeout 45000ms exceeded. navigating to "https://www.threads.com/search?q=x"'}
        for _ in range(2):
            with self.assertRaises(Berhenti):
                baca.baca(self.conn, 'cari', jalankan=lambda *a: dict(galat))
        self.assertEqual(Penunggu(self.conn).status, TAHAN)


class UjiGerbang(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.jam = Jam()
        self.p = Penunggu(self.conn, jam=self.jam)
        self.p.lapor('batas', '429')
        self.n = 0

    def cek(self, sinyal):
        def f():
            self.n += 1
            return sinyal, 'uji'
        return f

    def test_sebelum_jeda_tidak_ada_cek(self):
        self.assertFalse(self.p.gerbang(self.cek('ok'))[0])
        self.assertEqual(self.n, 0)

    def test_cek_berhasil_pulih_sendiri(self):
        self.jam.maju(JEDA_TAHAN[0] + 1)
        self.assertEqual(self.p.gerbang(self.cek('ok')), (True, ''))
        self.assertEqual((self.p.status, self.n), (NORMAL, 1))

    def test_cek_gagal_naik_ke_jeda_berikutnya(self):
        self.jam.maju(JEDA_TAHAN[0] + 1)
        self.assertFalse(self.p.gerbang(self.cek('muat_gagal'))[0])
        self.assertEqual((self.p.status, self.p.k['ke']), (TAHAN, 2))
        self.assertFalse(self.p.gerbang(self.cek('ok'))[0])                # jeda 6 jam belum lewat: tidak dicek lagi
        self.assertEqual(self.n, 1)

    def test_cek_minta_pemilik(self):
        self.jam.maju(JEDA_TAHAN[0] + 1)
        self.p.gerbang(self.cek('pemilik'))
        self.assertEqual(self.p.status, TUNGGU_PEMILIK)

    def test_chrome_lokal_mati_saat_cek_tidak_menaikkan_jeda(self):
        self.jam.maju(JEDA_TAHAN[0] + 1)
        self.assertFalse(self.p.gerbang(self.cek('lokal'))[0])
        self.assertEqual((self.p.status, self.p.k['ke'], self.p.k['cek']), (TAHAN, 1, False))
        self.assertTrue(self.p.gerbang(self.cek('ok'))[0])                 # jalan berikutnya boleh mencoba lagi

    def test_cek_yang_melempar_galat_dianggap_lokal(self):
        self.jam.maju(JEDA_TAHAN[0] + 1)

        def meledak():
            raise RuntimeError('node hilang')
        self.assertFalse(self.p.gerbang(meledak)[0])
        self.assertEqual((self.p.status, self.p.k['ke']), (TAHAN, 1))

    def test_baca_memakai_gerbang(self):
        self.p.k['sampai'] = 0                 # baca() memakai jam nyata: jeda TAHAN sudah lewat
        self.p._simpan()
        h = baca.baca(self.conn, 'beranda', jalankan=lambda *a: {'halaman': [], 'post': [{'x': 1}]}, cek=self.cek('ok'))
        self.assertEqual((self.n, Penunggu(self.conn).status, h['post']), (1, NORMAL, [{'x': 1}]))


class UjiRadarAman(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')

    def gagal(self, pesan):
        def f(conn, sekarang):
            raise Berhenti(pesan)
        return f

    def test_galat_muat_sekali_dilanjut(self):
        r = otomat.radar_aman(self.conn, KINI, radar_fn=self.gagal('galat baca: page.goto: Timeout 45000ms exceeded.'))
        self.assertIn('galat', r)

    def test_penunggu_tidak_normal_tetap_berhenti(self):
        Penunggu(self.conn).lapor('batas', '429')
        with self.assertRaises(Berhenti):
            otomat.radar_aman(self.conn, KINI, radar_fn=self.gagal('galat baca: x'))

    def test_login_hilang_dan_chrome_lokal_tetap_berhenti(self):
        for pesan in ('login hilang (https://www.threads.com/)', baca.CHROME_LOKAL + 'connectOverCDP'):
            with self.assertRaises(Berhenti):
                otomat.radar_aman(self.conn, KINI, radar_fn=self.gagal(pesan))


class UjiTokenTahanGalat(unittest.TestCase):
    class R:
        returncode, stdout, stderr = 0, 'tok-1\n', ''

    def test_macet_sekali_lalu_berhasil(self):
        n = {'k': 0}

        def jalankan(p):
            n['k'] += 1
            if n['k'] == 1:
                raise subprocess.TimeoutExpired(p, 60)
            return self.R()
        self.assertEqual(TokenPerintah(perintah='gcloud x', jalankan=jalankan, jam=lambda: 0)(), 'tok-1')
        self.assertEqual(n['k'], 2)

    def test_macet_terus_menjadi_otak_gagal_fatal(self):
        def jalankan(p):
            raise subprocess.TimeoutExpired(p, 60, output='RAHASIA')
        with self.assertRaises(OtakGagal) as c:
            TokenPerintah(perintah='gcloud x', jalankan=jalankan, jam=lambda: 0)()
        self.assertTrue(c.exception.fatal)
        self.assertNotIn('RAHASIA', str(c.exception))


class UjiSelera(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.dikirim = []

    def kirim_palsu(self, conn, jenis, teks, **k):
        self.dikirim.append(dict(k, teks=teks))
        return {'status': 'terkirim', 'id': 'M1', 'alasan': 'Posted'}

    def putuskan(self, jenis, teks, jawab):
        usulan.buat(self.conn, jenis, [draf(t) for t in teks], ts_url='https://t/@a/post/T' if jenis == 'nimbrung' else None,
                    sekarang=KINI)
        usulan.jawab(self.conn, jawab)
        usulan.putus(self.conn, KINI, kirim_fn=self.kirim_palsu)

    def test_opsi_yang_kalah_bukan_contoh_ditolak(self):
        self.putuskan('post', ['bagus a', 'bagus b'], '1')
        self.putuskan('post', ['jelek c'], 'tolak')
        c = usulan.contoh_selera(self.conn, 'post')
        self.assertIn('✓ dipilih pemilik: "bagus a"', c)
        self.assertIn('✗ ditolak pemilik: "jelek c"', c)
        self.assertNotIn('bagus b', c)

    def test_rekomendasi_berbasis_data_untuk_semua_jenis(self):
        # 11 Nov (pemilik: "rekomendasinya gunakan berdasarkan data saja"): riwayat keputusan tidak lagi dipakai memilih
        for i in range(3):
            self.putuskan('nimbrung', ['balasan %d' % i, 'balasan lain %d' % i], '2')
        o = OtakTiruan(json.dumps({'pilih': 2, 'alasan': 'x'}), 'claude2')
        opsi = [{'teks': 'p1', 'peluang': 6, 'arousal': 5}, {'teks': 'p2', 'peluang': 6, 'arousal': 8}]
        for jenis in ('post', 'nimbrung', 'kutip'):
            n, alasan = usulan.rekomendasi(self.conn, opsi, o, jenis)
            self.assertEqual((n, o.pesan), (2, []))
            self.assertIn('data: peluang 6 + arousal 8', alasan)

    def test_kiriman_lewat_usulan_tersambung_ke_draf(self):
        self.conn.execute("INSERT INTO draf (dibuat, slot, teks, penulis, lolos) VALUES ('2026-11-08T12:59+07:00', "
                          "'12:30 p1', 'teks pilihan', 'claude2/opus', 1)")
        self.putuskan('post', ['teks pilihan', 'teks lain'], '1')
        did = self.conn.execute("SELECT id FROM draf WHERE teks = 'teks pilihan'").fetchone()[0]
        self.assertEqual(self.dikirim[0]['draf_id'], did)



class UjiKonteksTs(unittest.TestCase):
    """10 Nov 19.27: TS pilihan ternyata post kutipan ber-angka pinjaman, dan obrolan aslinya soal pejabat."""

    def setUp(self):
        self.conn = db.buka(':memory:')

    @staticmethod
    def item(url, akun, teks, suka, terbit, balas='138'):
        return {'url': url, 'akun': akun, 'terbit': terbit, 'tag': None, 'teks': teks,
                'angka': {'Like': suka, 'Reply': balas, 'Repost': '122', 'Share': '28'}}

    def halaman(self, views, balasan):
        utama = self.item('/@peng/post/Q', 'peng', 'lah iya ya, kalau resign ga dapat pesangon', '3.8K', '2026-11-10T10:40:00.000Z')
        return lambda mode, *a: {'halaman': [{'url': 'x', 'teks_halaman': 'ok', 'kode_http': 200}],
                                 'post': [{'url': a[0], 'views': views, 'utama': utama, 'balasan': balasan}]}

    def jalan(self, node, **kw):
        from alat import tulis
        return tulis.jalankan_nimbrung(self.conn, 'https://www.threads.com/@peng/post/Q', per_penulis=1, putaran=1,
                                       penulis=[('claude', OtakTiruan('[]', 'claude'))], panel=[('codex', OtakTiruan('[]', 'codex'))],
                                       jalankan=node, sekarang=waktu.urai('2026-11-10T19:26:00+07:00'), **kw)

    def test_post_kutipan_dibaca_bersama_isi_kutipannya(self):
        # 27 Nov: utas kutipan tidak dilewati lagi; isi yang dikutip ikut dibaca (dulu: dilewati karena angka pinjaman)
        from alat import tulis
        asal = self.item('/@asal/post/A', 'asal', 'itungannya phk apa resign', '3.8K', '2026-11-10T09:40:45.000Z')
        dilihat = []
        self.jalan(self.halaman('4', [asal]), pahami=lambda conn, ts, kom: dilihat.append(ts['teks']) or None)
        self.assertIn('MENGUTIP post @asal', dilihat[0])
        self.assertIn('itungannya phk apa resign', dilihat[0])
        r = self.conn.execute("SELECT ts_teks, kutipan FROM utas").fetchone()
        self.assertEqual(r[0], 'lah iya ya, kalau resign ga dapat pesangon')          # teks asli utas, kutipan disimpan terpisah
        self.assertIn('asal', r[1])

    def test_isi_kutipan_ikut_saringan_batas_aman(self):
        from alat import tulis
        asal = self.item('/@asal/post/A', 'asal', 'mending bunuh diri aja', '3.8K', '2026-11-10T09:40:45.000Z')
        with self.assertRaises(tulis.TsDilewati):
            self.jalan(self.halaman('4', [asal]), pahami=lambda *a: None)

    def test_views_lebih_kecil_dari_suka_dilewati(self):
        from alat import tulis
        with self.assertRaises(tulis.TsDilewati) as c:
            self.jalan(self.halaman('4', []), pahami=lambda *a: None)
        self.assertIn('tidak masuk akal', c.exception.alasan)

    def test_konteks_terlarang_dari_model_dilewati(self):
        from alat import tulis
        with self.assertRaises(tulis.TsDilewati) as c:
            self.jalan(self.halaman('75.1K', []), pahami=lambda *a: {'tentang': 'sindiran soal pejabat yang mundur', 'terlarang': True})
        self.assertIn('pejabat yang mundur', c.exception.alasan)

    def test_kata_terlarang_di_balasan_dilewati(self):
        from alat import tulis
        b = self.item('/@k/post/B', 'k', 'yang beda pilihan langsung dibilang kafir', '3', '2026-11-10T11:00:00.000Z', balas='')
        with self.assertRaises(tulis.TsDilewati):
            self.jalan(self.halaman('75.1K', [b]), pahami=lambda *a: None)

    def test_kartu_menampilkan_konteks_dan_yang_terlihat(self):
        k = usulan.kartu({'jenis': 'nimbrung', 'slot': None, 'ts_url': 'https://t/@a/post/T', 'rekomendasi': 1, 'alasan': 'x',
                          'batas': '2026-11-10T19:37+07:00', 'opsi': [{'teks': 'a', 'peluang': 7, 'janji': 'validasi'}],
                          'ts_teks': 'teks asli post\n[yang terlihat di video post ini (dilihat mesin, tanpa suara): pria menunjuk poster]'
                                     '\n[konteks obrolan (dibaca mesin dari balasan teratas): orang membahas tes kebugaran]'})
        self.assertIn('"teks asli post"', k)
        self.assertIn('👁 yang terlihat di video', k)
        self.assertIn('🧭 orang membahas tes kebugaran', k)


if __name__ == '__main__':
    unittest.main()
