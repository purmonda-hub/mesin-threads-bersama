"""Nimbrung Lily: hanya usulan WA, hanya utas rumah tangga yang sedang naik, tidak pernah menyentuh akun sendiri atau topik berat."""
import importlib.util
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def muat():
    os.environ['LILY_DIR'] = tempfile.mkdtemp()
    j = os.path.join(AKAR, 'persona', 'lily')
    if j not in sys.path:
        sys.path.insert(0, j)
    s = importlib.util.spec_from_file_location('nimbrung_lily', os.path.join(j, 'nimbrung.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def utas(**k):
    d = dict(url='https://www.threads.com/@a/post/X1', akun='a', teks='suamiku kalau ditanya mau makan apa pasti jawabnya terserah', umur=40, suka=60, balasan=20)
    d.update(k)
    return d


class Senyap(unittest.TestCase):
    """Cetakan skrip Lily dibungkam: 25 Nov baris terakhir "slot ini ditolak pemilik" membuat sesi kaizen mengira tes gagal (mencari "OK")."""

    def run(self, result=None):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            return super().run(result)


class UjiNimbrung(Senyap):
    def setUp(self):
        self.m = muat()

    def test_pembaca_utas_tanpa_jam_tetap_jalan(self):
        # 25 Des: potret_utas memanggil tanpa `sekarang` -> 473 potret gagal diam-diam sejak 27 Nov
        import json
        u = 'https://www.threads.com/@a/post/X1'
        isi = json.dumps({'post': [{'url': u, 'waktu': '2026-12-25T01:00:00.000Z', 'teks': 'a\n1j\nanakku makan sendiri hari ini\n5\n2'}]})
        with mock.patch.object(self.m, '_node', return_value=isi):
            ts, k = self.m.pembaca_utas({})(None, u, akun=None)
        self.assertEqual((ts['url'], k), (u, []))

    def test_jatah_habis_berhenti_menulis(self):
        import sys
        from unittest import mock
        m = self.m; kini = time.time()
        h = mock.MagicMock(); h.baca.return_value = {'nimbrung_otomatis': True}; h.S = 'S'
        d = {'usul': [], 'coba': [], 'kirim': [{'waktu': kini - 60 * i} for i in range(m.KIRIM_HARI)]}
        with mock.patch.dict(sys.modules, {'harian': h}), mock.patch.object(m, 'baca', return_value=d), \
                mock.patch.object(m, 'cari', side_effect=AssertionError('tidak boleh mencari/menulis')):
            if all(m.hari(x['waktu']) == m.hari() for x in d['kirim']):
                m.main()

    def test_otomatis_saklar_batas_jeda_rem(self):
        m = self.m; kini = time.time()
        self.assertEqual(m.otomatis({'usul': []}, {}, kini), 'saklar mati')
        on = {'nimbrung_otomatis': True}
        self.assertIsNone(m.otomatis({'usul': []}, on, kini))
        self.assertEqual(m.otomatis({'usul': []}, dict(on, jeda=True), kini), 'saklar mati')
        self.assertIn('jeda', m.otomatis({'kirim': [{'waktu': kini - 600}]}, on, kini))
        self.assertIn('rem', m.otomatis({'rem_kirim': kini - 3600}, on, kini))
        lima = [{'waktu': kini - 7200 - i} for i in range(m.KIRIM_HARI)]
        if all(m.hari(x['waktu']) == m.hari(kini) for x in lima):
            self.assertIn('terkirim hari ini', m.otomatis({'kirim': lima}, on, kini))

    def test_utas_yang_dibalas_nicho_dilewati_lily(self):
        import sqlite3
        from alat import db
        p = tempfile.mktemp(suffix='.db')
        c = db.buka(p)
        kini = time.strftime('%Y-%m-%dT%H:%M+07:00')
        c.execute("INSERT INTO post (id, jenis, teks, terbit, catatan) VALUES ('n1', 'nimbrung', 'x', ?, "
                  "'mesin; balas https://www.threads.com/@a/post/X1')", (kini,))
        c.execute("INSERT INTO post (id, jenis, teks, terbit, catatan) VALUES ('n0', 'nimbrung', 'x', '2026-01-01T10:00+07:00', "
                  "'mesin; balas https://www.threads.com/@a/post/TUA')")
        c.commit(); c.close()
        u = self.m.utas_nicho(p)
        self.assertIn('X1', u)
        self.assertNotIn('TUA', u)                                                # > 7 hari tidak dihitung
        self.assertEqual(self.m.calon([utas()], u), [])                           # utas X1 sudah dibalas nicho
        self.assertEqual(len(self.m.calon([utas(url='https://www.threads.com/@a/post/Y2')], u)), 1)
        self.assertEqual(self.m.utas_nicho('/tidak/ada.db'), set())

    def tearDown(self):
        j = os.path.join(AKAR, 'persona', 'lily')
        while j in sys.path:
            sys.path.remove(j)

    def test_potensial(self):
        m = self.m
        self.assertTrue(m.potensial(utas()))
        for k in (dict(umur=61), dict(suka=9, umur=15), dict(suka=60, umur=6), dict(umur=50, suka=20), dict(balasan=40), dict(balasan=1), dict(akun='nicho.thori'),
                  dict(teks='promo cicilan dp 150rb aja bun, yuk buat dapur ibu'), dict(teks='suamiku tega, aku dipukul suami di depan anak'), dict(teks='anak demam tiga hari boleh dikasih obat apa ya'),
                  dict(teks='istri anggota DPR pamer tas, aku jadi kesal banget')):
            self.assertFalse(m.potensial(utas(**k)), k)

    def test_topik_yang_dibuka_pemilik(self):
        for s in ('suamiku selingkuh sama teman kantornya, aku harus gimana', 'habis cerai baru tau rasanya pegang uang sendiri di rumah ini',
                  'ibu meninggal tahun lalu, resep sayurnya baru aku buka hari ini', 'suami sakit tiga hari dan rumah jadi sepi banget'):
            self.assertTrue(self.m.potensial(utas(teks=s)), s)

    def test_sekar_boleh_sekali_seminggu_akun_sendiri_tidak(self):
        m = self.m
        s = utas(url='https://www.threads.com/@alurfilm/post/S1', akun='alurfilm')
        self.assertEqual(len(m.calon([s], set())), 1)
        self.assertEqual(m.calon([s], set(), sekar_boleh=False), [])
        self.assertFalse(m.potensial(utas(akun='sintenasmanee_')))

    def test_tidak_mengaku_masalah_hubungan(self):
        x = {'teks': 'dulu aku juga pernah diselingkuhi, rasanya sama', 'skor': {'peluang': 9}}
        self.assertIsNone(self.m.layak({'lolos': [x]}))
        self.assertIsNotNone(self.m.layak({'lolos': [dict(x, teks='yang paling capek itu pura-pura biasa di depan anak')]}))

    def test_foto_dilihat_model_lalu_dihapus(self):
        m = self.m
        g = os.path.join(m.A, 'nimbrung-foto')
        os.makedirs(g)
        with open(os.path.join(g, '1.jpg'), 'wb') as f:
            f.write(b'jpeg')
        mata = mock.Mock()
        mata.tanya.return_value = {'teks': 'piring berisi sayur'}
        self.assertEqual(m.lihat_foto(None, 'u', {'teks': 'a', 'media': 'foto'}, mata), 'piring berisi sayur')
        self.assertFalse(os.path.exists(g))
        self.assertIsNone(m.lihat_foto(None, 'u', {'teks': 'a', 'media': 'foto'}, mata))

    def test_konteks_gagal_berarti_dilewati(self):
        from alat import tulis
        with mock.patch.object(tulis, 'pahami_konteks', return_value=None):
            self.assertRaises(tulis.TsDilewati, self.m.pahami, None, {'url': 'u'}, [])

    def test_urut_laju_dan_tidak_mengulang(self):
        m = self.m
        a, b = utas(), utas(url='https://www.threads.com/@b/post/X2', akun='b', suka=200)
        self.assertEqual([p['url'][-2:] for p in m.calon([a, b], set())], ['X2', 'X1'])
        self.assertEqual([p['url'][-2:] for p in m.calon([a, b], {b['url']})], ['X1'])

    def test_batas_harian_jeda_dan_saklar(self):
        m, kini = self.m, time.mktime((2026, 11, 24, 15, 0, 0, 0, 0, -1))
        self.assertIsNone(m.boleh({'usul': []}, {}, kini))
        self.assertIn('dijeda', m.boleh({'usul': []}, {'jeda': True}, kini))
        self.assertIsNone(m.boleh({'usul': [{'waktu': kini - 600 * (i + 1)} for i in range(m.MAKS_HARI - 1)]}, {}, kini))
        self.assertIn(str(m.MAKS_HARI), m.boleh({'usul': [{'waktu': kini - 600 * (i + 1)} for i in range(m.MAKS_HARI)]}, {}, kini))
        self.assertIn('verifikasi', m.boleh({'usul': [], 'rem': m.hari(kini)}, {}, kini))

    def test_topik_apa_pun_boleh_daerah_turun(self):
        m = self.m
        self.assertTrue(m.potensial(utas(teks='temenku udah 3 kali ganti kerja tapi tetep aja ngeluh gaji')))
        self.assertFalse(m.potensial(utas(teks='malam ini tribun stadion penuh, timnas main bagus banget')))
        a = utas(suka=60)
        b = utas(url='https://www.threads.com/@b/post/X2', akun='b', suka=60, teks='warga bandung kalau macet gini biasanya ngapain sih, capek pulang kerja')
        self.assertEqual([p['url'][-2:] for p in m.calon([a, b], set())], ['X1', 'X2'])

    def test_kalibrasi_dari_data(self):
        m = self.m
        biasa = [{'umur': 50, 'suka': 40, 'balasan': 10, 'views': 300 if i % 2 else 50} for i in range(30)]
        self.assertEqual(m.pilih_ambang(biasa), m.AWAL)                        # tidak ada saringan yang nyata lebih baik
        cepat = [{'umur': 20, 'suka': 60, 'balasan': 10, 'views': 900} for _ in range(30)]
        lambat = [{'umur': 50, 'suka': 60, 'balasan': 10, 'views': 20} for _ in range(60)]
        a = m.pilih_ambang(cepat + lambat)
        self.assertTrue(a['umur'] == 45 or a['laju'] >= 1)
        self.assertEqual(m.pilih_ambang(cepat[:10]), m.AWAL)                   # n kurang: tidak pindah
        d = {'usul': [], 'ambang': {'isi': {'umur': 45, 'laju': 1, 'balasan': 40, 'suka': 5}, 'waktu': time.time()}}
        self.assertEqual(m.kalibrasi(d)['umur'], 45)                           # belum 7 hari: tidak dihitung ulang

    def test_ukur_mencocokkan_balasan_pemilik(self):
        from alat import db, waktu
        m = self.m
        import datetime as dt
        w = (waktu.sekarang() - dt.timedelta(hours=30)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+0000')
        m.simpan({'usul': [{'url': 'https://www.threads.com/@a/post/Z', 'waktu': 1, 'umur': 30, 'suka': 50, 'balasan': 9, 'teks': 'yang capek itu nunggu kata terserah'}], 'coba': []})

        class K:
            Galat = ValueError

            def riwayat(self):
                return [{'id': 'milik'}]

            def panggil(self, jalur, metode, t, **q):
                if jalur == 'me/replies':
                    return {'data': [{'id': 'r1', 'text': 'yang capek itu nunggu kata terserah sih', 'timestamp': w, 'root_post': {'id': 'orang'}},
                                     {'id': 'r2', 'text': 'makasih ya', 'timestamp': w, 'root_post': {'id': 'milik'}}]}
                return {'data': [{'name': 'views', 'values': [{'value': 210}]}]}
        c = db.buka(':memory:')
        self.assertEqual(len(m.ukur(c, K(), {})), 1)
        r = c.execute("SELECT p.penulis, p.catatan, a.views FROM post p JOIN angka a ON a.post_id = p.id").fetchone()
        self.assertEqual((r[0], r[2]), ('mesin-lily', 210))
        self.assertIn('"umur": 30', r[1])

    def test_urai_kartu(self):
        from alat import waktu
        kini = waktu.sekarang()
        x = self.m.urai_item({'url': '/@bunga/post/ABC', 'waktu': waktu.iso(kini), 'teks': 'bunga\n5 menit\nsuamiku lucu\nbanget\n120\n14\n3'}, kini)
        self.assertEqual((x['akun'], x['teks'], x['suka'], x['balasan']), ('bunga', 'suamiku lucu\nbanget', 120, 14))
        x = self.m.urai_item({'url': '/@bunga/post/ABC', 'waktu': waktu.iso(kini), 'teks': 'bunga\nRumah\n5 menit\nsuamiku lucu\n7'}, kini)
        self.assertEqual(x['teks'], 'suamiku lucu')

    def test_verifikasi_menghentikan_hari_itu(self):
        m = self.m
        d = m.baca()
        with mock.patch.object(m, '_node', return_value='verifikasi, berhenti di suami'):
            self.assertEqual(m.cari(d, None), [])
        self.assertEqual(m.baca()['rem'], m.hari())

    def test_kirim_hanya_lewat_chrome_lily(self):
        # 10 Des: pengiriman otomatis dibuka pemilik, tapi HANYA lewat Chrome Lily (9225, akun goresanlily), tidak lewat Chrome nicho/API.
        with open(os.path.join(AKAR, 'persona', 'lily', 'nimbrung.py'), encoding='utf-8') as f:
            t = f.read()
        for x in ('kirim.py', '9223', 'graph.threads', "'POST'"):
            self.assertNotIn(x, t)
        self.assertEqual(t.count("'kirim.js'"), 1)
        self.assertIn("NICHO_AKUN='goresanlily'", t)
        self.assertIn('9225', t)


if __name__ == '__main__':
    unittest.main()
