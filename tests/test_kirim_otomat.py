import json
import os
import tempfile
import unittest
from unittest import mock

from alat import db, kirim, otomat, tulis, waktu
from alat.baca import Berhenti

KINI = waktu.urai('2026-11-08T09:35:00+07:00')
JADWAL = {'jam_aktif': ['05:00', '23:00'], 'slot': ['06:00', '09:30', '13:00'],
          'batas': {'post_per_hari': 2, 'jeda_min_post_menit': 180, 'nimbrung_per_hari': 2, 'jeda_min_nimbrung_menit': 60}}


def tambah_post(conn, pid, jenis, terbit, catatan=None, status='tayang'):
    conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, ?, 't', ?, ?, ?)",
                 (pid, jenis, terbit, status, catatan))


class UjiBolehKirim(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')

    def test_jam_aktif(self):
        ok, alasan = kirim.boleh_kirim(self.conn, 'post', waktu.urai('2026-11-08T23:30:00+07:00'), jadwal=JADWAL)
        self.assertFalse(ok)
        self.assertIn('jam aktif', alasan)

    def test_jeda_dan_batas_harian_termasuk_post_manual(self):
        tambah_post(self.conn, 'A', 'post', '2026-11-08T07:00+07:00')
        ok, alasan = kirim.boleh_kirim(self.conn, 'post', KINI, jadwal=JADWAL)
        self.assertFalse(ok)                                       # baru 155 mnt
        self.assertIn('jeda', alasan)
        self.assertTrue(kirim.boleh_kirim(self.conn, 'post', waktu.urai('2026-11-08T10:05:00+07:00'), jadwal=JADWAL)[0])
        tambah_post(self.conn, 'B', 'post', '2026-11-08T05:10+07:00', status='arsip')     # arsip tetap dihitung
        ok, alasan = kirim.boleh_kirim(self.conn, 'post', waktu.urai('2026-11-08T12:00:00+07:00'), jadwal=JADWAL)
        self.assertIn('batas harian', alasan)

    def test_ts_sama_tidak_dibalas_dua_kali(self):
        tambah_post(self.conn, 'N', 'nimbrung', '2026-11-08T07:00+07:00', 'mesin; balas https://t/@a/post/X')
        ok, alasan = kirim.boleh_kirim(self.conn, 'nimbrung', KINI, 'https://t/@a/post/X', jadwal=JADWAL)
        self.assertFalse(ok)
        self.assertIn('sudah pernah', alasan)

    def test_jatah_nimbrung_hanya_kiriman_mesin(self):
        tambah_post(self.conn, 'm1', 'nimbrung', '2026-11-08T00:08+07:00')                          # manual
        tambah_post(self.conn, 'm2', 'nimbrung', '2026-11-08T00:10+07:00')                          # manual
        tambah_post(self.conn, 'a1', 'nimbrung', '2026-11-08T06:13+07:00', 'mesin; balas u1')
        self.assertTrue(kirim.boleh_kirim(self.conn, 'nimbrung', KINI, jadwal=JADWAL)[0])           # 1 dari 2
        tambah_post(self.conn, 'a2', 'nimbrung', '2026-11-08T07:38+07:00', 'mesin; balas u2')
        ok, alasan = kirim.boleh_kirim(self.conn, 'nimbrung', KINI, jadwal=JADWAL)
        self.assertIn('batas harian', alasan)

    def test_jatah_nimbrung_pagi_disisakan_untuk_sore(self):
        # 11 Nov: balasan sebelum 14.00 median 37-71 views vs 214+ sesudahnya -> pagi dibatasi, sisanya untuk sore-malam
        jadwal = dict(JADWAL, batas=dict(JADWAL['batas'], nimbrung_per_hari=8, nimbrung_pagi={'sampai': '14:00', 'maks': 2}))
        tambah_post(self.conn, 'a1', 'nimbrung', '2026-11-08T06:13+07:00', 'mesin; balas u1')
        self.assertTrue(kirim.boleh_kirim(self.conn, 'nimbrung', KINI, jadwal=jadwal)[0])
        tambah_post(self.conn, 'a2', 'nimbrung', '2026-11-08T07:38+07:00', 'mesin; balas u2')
        ok, alasan = kirim.boleh_kirim(self.conn, 'nimbrung', KINI, jadwal=jadwal)
        self.assertFalse(ok)
        self.assertIn('sebelum 14:00', alasan)
        self.assertTrue(kirim.boleh_kirim(self.conn, 'nimbrung', waktu.urai('2026-11-08T14:05:00+07:00'), jadwal=jadwal)[0])
        self.assertTrue(kirim.boleh_kirim(self.conn, 'post', KINI, jadwal=jadwal)[0])               # post tidak ikut dibatasi

    def test_teks_sah(self):
        self.assertFalse(kirim.teks_sah('cek s.id/abc')[0])
        self.assertFalse(kirim.teks_sah('x' * 501)[0])
        self.assertTrue(kirim.teks_sah('gaji numpang lewat')[0])


class UjiKirim(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.folder = tempfile.mkdtemp()
        self.p = mock.patch.object(kirim, 'muat_jadwal', return_value=JADWAL)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def node(self, **hasil):
        dipanggil = []

        def jalan(mode, *arg):
            dipanggil.append((mode, arg))
            return dict(hasil, halaman=[{'url': 'https://www.threads.com/', 'kode_http': 200, 'teks_halaman': 'ok'}])
        return jalan, dipanggil

    def test_terkirim_dicatat(self):
        jalan, dipanggil = self.node(terkirim=True, toast='Posted')
        h = kirim.kirim(self.conn, 'nimbrung', 'gue juga gitu', target_url='https://www.threads.com/@ts/post/X',
                        jalankan=jalan, segarkan=False, sekarang=KINI, folder=self.folder)
        self.assertEqual(h['status'], 'terkirim')
        self.assertEqual(dipanggil[0][0], 'balas')
        r = self.conn.execute('SELECT jenis, target, catatan FROM post WHERE id = ?', (h['id'],)).fetchone()
        self.assertEqual(tuple(r), ('nimbrung', '@ts', 'mesin; balas https://www.threads.com/@ts/post/X'))
        with open(os.path.join(self.folder, 'log.jsonl'), encoding='utf-8') as f:
            self.assertEqual(json.loads(f.readline())['status'], 'terkirim')

    def test_keadaan_ts_saat_dibalas_ikut_dicatat(self):
        url = 'https://www.threads.com/@ts/post/X'
        for diambil, balasan in (('2026-11-08T09:00+07:00', 12), ('2026-11-08T10:30+07:00', 90)):   # yang kedua SESUDAH kirim
            self.conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                              "(?, 'ts', 'gaji umr segini cukup ga', '2026-11-08T08:35+07:00', ?, 300, ?, 'beranda')",
                              (url, diambil, balasan))
        jalan, _ = self.node(terkirim=True, toast='Posted')
        h = kirim.kirim(self.conn, 'nimbrung', 'gue juga gitu', target_url=url, jalankan=jalan, segarkan=False,
                        sekarang=KINI, folder=self.folder)
        r = self.conn.execute('SELECT target_teks, target_umur_menit, target_balasan FROM post WHERE id = ?', (h['id'],)).fetchone()
        self.assertEqual(tuple(r), ('gaji umr segini cukup ga', 60, 12))
        self.conn.execute('UPDATE post SET target_umur_menit = NULL, target_balasan = NULL')        # kiriman lama: kosong
        self.assertEqual(kirim.lengkapi_ts(self.conn), 1)
        self.assertEqual(self.conn.execute('SELECT target_balasan FROM post').fetchone()[0], 12)
        self.assertEqual(kirim.lengkapi_ts(self.conn), 0)

    def test_uji_dan_gagal_tidak_dicatat_sebagai_post(self):
        jalan, dipanggil = self.node(isi_cocok=True, dibuang='Discard')
        self.assertEqual(kirim.kirim(self.conn, 'post', 'teks', uji=True, jalankan=jalan, segarkan=False,
                                     sekarang=KINI, folder=self.folder)['status'], 'uji')
        self.assertEqual(dipanggil[0][0], 'uji-post')
        jalan, _ = self.node(terkirim=False, galat='dialog masih terbuka')
        self.assertEqual(kirim.kirim(self.conn, 'post', 'teks', jalankan=jalan, segarkan=False, sekarang=KINI,
                                     folder=self.folder)['status'], 'gagal')
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM post').fetchone()[0], 0)

    def test_ditahan_tanpa_menyentuh_chrome(self):
        tambah_post(self.conn, 'A', 'post', '2026-11-08T08:00+07:00')
        jalan, dipanggil = self.node(terkirim=True)
        h = kirim.kirim(self.conn, 'post', 'teks', jalankan=jalan, segarkan=False, sekarang=KINI, folder=self.folder)
        self.assertEqual(h['status'], 'ditahan')
        self.assertEqual(dipanggil, [])

    def test_login_hilang_berhenti(self):
        def jalan(mode, *arg):
            return {'halaman': [{'url': 'x', 'kode_http': 200, 'teks_halaman': 'Log in or sign up for Threads'}]}
        with self.assertRaises(Berhenti):
            kirim.kirim(self.conn, 'post', 'teks', jalankan=jalan, segarkan=False, sekarang=KINI, folder=self.folder)


class UjiPilihTS(unittest.TestCase):
    def test_saringan_bahasa_dan_niche(self):
        self.assertTrue(tulis.bahasa_indonesia('gaji gue udah abis padahal baru tanggal 5'))
        self.assertFalse(tulis.bahasa_indonesia("What's your biggest reason for building a side hustle?"))
        self.assertTrue(tulis.cocok_niche('hrd nanya ekspektasi gaji'))
        self.assertFalse(tulis.cocok_niche('real madrid menang lagi'))

    def test_ts_penuh_balasan_turun_urutan(self):
        # 11 Nov: TS yang sudah >= 40 balasan saat kita masuk -> balasan kita tenggelam (0 dari 6 tembus 200 views)
        p = {'url': 'u', 'akun': 'a', 'teks': 'gaji umr segini cukup ga', 'laju': 4.0, 'balasan': 12}
        self.assertEqual(tulis.skor_ts(dict(p, balasan=45), set(), {}), tulis.skor_ts(p, set(), {}) / 2)

    def test_utas_tanpa_tanda_naik_dilewati(self):
        # 19 Nov: utas umur 4-5 menit dengan 0-1 suka -> komentar kita 5 views; utas < 5 suka median 41 views (n=27)
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-11-19T09:30:00+07:00')
        for url, terbit, suka in (('sepi', '2026-11-19T09:25:00+07:00', 1),            # 5 mnt, 0,2 suka/mnt
                                  ('cepat', '2026-11-19T09:27:00+07:00', 3),           # 3 mnt, 1 suka/mnt -> lolos
                                  ('ramai', '2026-11-19T09:00:00+07:00', 40)):
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                         "(?, ?, 'hrd nanya ekspektasi gaji, gue jawab apa ya', ?, '2026-11-19T09:29+07:00', ?, 0, 'chrome')",
                         (url, 'a_' + url, terbit, suka))
        conn.commit()
        dipilih = set()
        for _ in range(3):
            u = tulis.pilih_ts(conn, kini, akun='nicho.thori', kecuali=dipilih)
            if u:
                dipilih.add(u)
        self.assertEqual(dipilih, {'ramai'})          # 25 Nov: suka < 10 = 55 dari 115 balasan, median 54 views; umur < 10 mnt median 29
        self.assertFalse(tulis.ada_tanda_naik({'suka': 9, 'umur_menit': 5}))
        self.assertTrue(tulis.ada_tanda_naik({'suka': 10, 'umur_menit': 50}))

    def test_pilih_ts_lewati_inggris_luar_niche_dan_yang_sudah_dibalas(self):
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-11-08T09:00:00+07:00')
        for url, teks, suka in (('u1', 'What is your biggest reason for side hustle and remote work?', 99),
                                ('u2', 'real madrid menang lagi dong, gue udah yakin', 15),      # luar niche, < 1 suka/mnt
                                ('u3', 'hrd nanya ekspektasi gaji, gue jawab apa ya', 70),
                                ('u4', 'atasan gue nyuruh lembur tapi gak dibayar, kalian gimana', 10)):
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                         "(?, 'orang', ?, '2026-11-08T08:40:00+07:00', '2026-11-08T08:55+07:00', ?, 1, 'chrome')",
                         (url, teks, suka))
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori'), 'u3')
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', kecuali={'u3'}), 'u4')   # mis. u3 bervideo
        tambah_post(conn, 'N', 'nimbrung', '2026-11-08T08:50+07:00', 'mesin; balas u3')
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori'), 'u4')

    def test_utas_ramai_didahulukan_atas_utas_niche_kecil(self):
        # Kaizen 11 Des: utas < 30 suka saat kita masuk -> 7/32 tembus 200 views; >= 30 suka -> 44/75
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-12-10T21:30:00+07:00')
        for url, teks, suka, balasan in (
                ('kecil', 'siapa yang jam segini masih di kantor? lembur lagi', 12, 2),              # niche, naik dini
                ('ramai', 'anak kecil di masjid lari-larian terus marbotnya malah ngajak main', 90, 3)):  # luar niche, laju 4,5/mnt
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                         "(?, 'orang', ?, '2026-12-10T21:10:00+07:00', '2026-12-10T21:29+07:00', ?, ?, 'chrome')",
                         (url, teks, suka, balasan))
        self.assertTrue(tulis.naik_dini({'umur_menit': 20, 'suka': 12, 'balasan': 2, 'teks': 'x'}))
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[]), 'ramai')
        # tak ada utas ramai -> utas kecil tetap dibalas (jumlah nimbrung tidak berkurang)
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[], kecuali={'ramai'}), 'kecil')

    def test_utas_ramai_pancingan_tidak_mendahului_utas_naik_dini(self):
        # Kaizen 12 Des: utas >= 30 suka dengan balasan/suka >= 0,5 -> 2/11 tembus 200 views; < 0,5 -> 41/66.
        # Kasus 12 Des 16.24: "lagi kondangan ... iseng" 59 suka/44 balasan dipilih -> 50 views.
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-12-10T21:30:00+07:00')
        for url, teks, suka, balasan in (
                ('kecil', 'siapa yang jam segini masih di kantor? lembur lagi', 12, 2),                    # niche, naik dini
                ('pancing', 'lagi kondangan temen, selesai makan iseng ke belakang ternyata rame banget', 59, 44)):
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                         "(?, 'orang', ?, '2026-12-10T21:10:00+07:00', '2026-12-10T21:29+07:00', ?, ?, 'chrome')",
                         (url, teks, suka, balasan))
        self.assertFalse(tulis.ruang_ramai({'suka': 59, 'balasan': 44}))
        self.assertTrue(tulis.ruang_ramai({'suka': 59, 'balasan': 10}))
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[]), 'kecil')
        # tak ada pilihan lain -> utas pancingan tetap dibalas (hanya turun urutan)
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[], kecuali={'kecil'}), 'pancing')

    def test_utas_tren_tua_hanya_cadangan_bila_ada_utas_muda(self):
        # Kaizen 17 Des: nimbrung terkirim saat utas >= 50 mnt (jalur kelonggaran tren/centang) median 75 views (n=16);
        # 35-49 mnt median 202 (n=45). 17 Des 10.27: utas tren 58 mnt ramai menang di ruang_ramai -> 195 views.
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-12-17T10:25:00+07:00')
        for url, teks, terbit, suka, balasan, centang in (
                ('tua', 'kalian lebih suka kerja dari rumah atau dari kantor', '2026-12-17T09:27:00+07:00', 300, 20, 1),
                ('muda', 'hrd nanya ekspektasi gaji, gue jawab apa ya', '2026-12-17T10:00:00+07:00', 15, 3, 0)):
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, centang, sumber) VALUES '
                         "(?, 'orang', ?, ?, '2026-12-17T10:24+07:00', ?, ?, ?, 'chrome')",
                         (url, teks, terbit, suka, balasan, centang))
        self.assertTrue(tulis.ruang_ramai({'suka': 300, 'balasan': 20}))
        self.assertFalse(tulis.ruang_ramai({'suka': 15, 'balasan': 3}))
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[]), 'muda')
        # tak ada utas muda -> utas centang/tren tua tetap dibalas (jumlah nimbrung tidak berkurang)
        self.assertEqual(tulis.pilih_ts(conn, kini, akun='nicho.thori', tren=[], kecuali={'muda'}), 'tua')

    def test_utas_yang_dikartukan_untuk_lily_dilewati_nicho(self):
        import json, tempfile, time
        self.assertEqual(tulis.kode_post('https://www.threads.net/@a/post/DgM2LC1Ezl1?xmt=1'), 'DgM2LC1Ezl1')
        self.assertIsNone(tulis.kode_post('u3'))
        j = tempfile.mktemp()
        kini = time.time()
        json.dump({'usul': [{'url': 'https://www.threads.com/@b/post/BARU1', 'waktu': kini - 3600},
                            {'url': 'https://www.threads.com/@b/post/LAMA1', 'waktu': kini - 3 * 86400}]}, open(j, 'w'))
        self.assertEqual(tulis.utas_lily(j, kini), {'BARU1'})                     # > 2 hari tidak dihitung
        self.assertEqual(tulis.utas_lily('/tidak/ada'), set())
        conn = db.buka(':memory:')
        k = waktu.urai('2026-11-08T09:00:00+07:00')
        for url, teks, suka in (('https://www.threads.com/@o/post/BARU1', 'hrd nanya ekspektasi gaji, gue jawab apa ya', 70),
                                ('https://www.threads.com/@o/post/LAIN2', 'atasan gue nyuruh lembur tapi gak dibayar, kalian gimana', 10)):
            conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                         "(?, 'orang', ?, '2026-11-08T08:40:00+07:00', '2026-11-08T08:55+07:00', ?, 1, 'chrome')", (url, teks, suka))
        self.assertEqual(tulis.pilih_ts(conn, k, akun='nicho.thori', kecuali={'BARU1'}), 'https://www.threads.com/@o/post/LAIN2')


class UjiPantau(unittest.TestCase):
    def test_titik_pantau(self):
        conn = db.buka(':memory:')
        tambah_post(conn, 'P', 'post', '2026-11-08T09:00+07:00')

        def t(s):
            return waktu.urai('2026-11-08T%s:00+07:00' % s)
        self.assertTrue(otomat.perlu_pantau(conn, t('09:11'), t('09:01')))        # lewat +10
        self.assertFalse(otomat.perlu_pantau(conn, t('09:21'), t('09:11')))       # belum +30
        self.assertTrue(otomat.perlu_pantau(conn, t('09:31'), t('09:21')))        # lewat +30
        self.assertTrue(otomat.perlu_pantau(conn, t('09:31'), None))

    def test_slot_kosong_tidak_mengirim(self):
        conn = db.buka(':memory:')
        conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                     "('u', 'a', 'gaji habis', '2026-11-08T09:00+07:00', '2026-11-08T09:20+07:00', 5, 1, 'beranda')")
        with mock.patch.object(kirim, 'muat_jadwal', return_value=JADWAL), \
                mock.patch.object(otomat, 'radar', return_value={}), \
                mock.patch.object(tulis, 'pemeriksa_bawaan', return_value=None), \
                mock.patch.object(tulis, 'jalankan_slot', return_value={'semua': [1], 'lolos': [], 'putaran': 3,
                                                                         'galat': []}), \
                mock.patch.object(kirim, 'kirim') as k:
            h = otomat.slot(conn, '09:30', KINI)
        self.assertEqual(h['status'], 'kosong')
        k.assert_not_called()


class UjiGerbangDataPasar(unittest.TestCase):
    """Handover 12 Nov: penulis berhenti bila data pasar basi > 3 jam."""

    def test_radar_basi_menahan_slot_dan_nimbrung(self):
        conn = db.buka(':memory:')
        self.assertEqual(otomat.pasar_basi(conn, KINI), 'belum ada data radar')
        conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES '
                     "('u', 'a', 'gaji habis', '2026-11-08T05:00+07:00', '2026-11-08T05:30+07:00', 5, 1, 'beranda')")
        self.assertIn('245 menit', otomat.pasar_basi(conn, KINI))                       # KINI 09.35
        with mock.patch.object(kirim, 'muat_jadwal', return_value=JADWAL), mock.patch.object(otomat, 'radar', return_value={}), \
                mock.patch.object(tulis, 'jalankan_slot') as tulis_slot, mock.patch.object(tulis, 'jalankan_nimbrung') as tulis_nim:
            self.assertIn('gerbang data pasar', otomat.slot(conn, '09:30', KINI)['alasan'])
            self.assertIn('gerbang data pasar', otomat.nimbrung(conn, KINI)['alasan'])
        tulis_slot.assert_not_called()
        tulis_nim.assert_not_called()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM kabar WHERE teks LIKE '%penulis DITAHAN%'").fetchone()[0], 1)
        conn.execute("UPDATE radar SET diambil = '2026-11-08T09:10+07:00'")
        self.assertIsNone(otomat.pasar_basi(conn, KINI))


class UjiVolumeDanRem(unittest.TestCase):
    """Pemilik 18 Nov: volume naik sesudah uji sebaran, jam & hasil dipantau, sepi -> segera evaluasi."""
    J = {'jam_aktif': ['05:00', '23:00'], 'slot': ['13:00', '20:30'],
         'batas': {'post_per_hari': 2, 'jeda_min_post_menit': 180, 'nimbrung_per_hari': 8, 'jeda_min_nimbrung_menit': 60},
         'slot_berikut': {'mulai': '2026-11-20', 'slot': ['09:30', '12:10', '15:15', '18:00', '21:10'], 'post_per_hari': 5,
                          'jeda_min_post_menit': 140},
         'rem_volume': {'post_berturut': 3, 'views_1j_min': 10, 'jam': 24, 'slot_rem': ['12:10', '21:10']}}

    def test_jadwal_berganti_pada_tanggalnya(self):
        sebelum = kirim.jadwal_aktif(self.J, waktu.urai('2026-11-19T23:00:00+07:00'))
        sesudah = kirim.jadwal_aktif(self.J, waktu.urai('2026-11-20T08:00:00+07:00'))
        self.assertEqual((sebelum['slot'], sebelum['batas']['post_per_hari']), (['13:00', '20:30'], 2))
        self.assertEqual((len(sesudah['slot']), sesudah['batas']['post_per_hari'], sesudah['batas']['jeda_min_post_menit']), (5, 5, 140))
        self.assertEqual(self.J['batas']['post_per_hari'], 2)                     # jadwal asli tidak berubah

    def test_timer_di_luar_jam_slot_berlaku_dilewati(self):
        conn = db.buka(':memory:')
        with mock.patch.object(kirim, 'muat_jadwal', return_value=self.J), mock.patch.object(tulis, 'jalankan_slot') as js:
            h = otomat.slot(conn, sekarang=waktu.urai('2026-11-19T09:35:00+07:00'))   # 09.30 baru berlaku 20 Nov
            self.assertEqual(h['status'], 'lewat')
            h = otomat.slot(conn, sekarang=waktu.urai('2026-11-20T20:36:00+07:00'))   # sisa jam lama 20.30
            self.assertEqual(h['status'], 'lewat')
        js.assert_not_called()

    def tambah(self, conn, pid, terbit, v1):
        conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, 'post', 't', ?, 'tayang', 'mesin')",
                     (pid, terbit))
        conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, sumber) VALUES (?, ?, 60, ?, 'chrome')",
                     (pid, terbit, v1))

    def test_rem_volume_tiga_post_sepi_berturut(self):
        conn = db.buka(':memory:')
        for n, (t, v) in enumerate([('2026-11-20T09:30', 80), ('2026-11-20T12:10', 60), ('2026-11-20T15:15', 4),
                                    ('2026-11-20T18:00', 6), ('2026-11-21T09:30', 3)]):
            self.tambah(conn, 'P%d' % n, t + '+07:00', v)
        conn.commit()
        kini = waktu.urai('2026-11-21T12:10:00+07:00')
        with mock.patch.object(otomat.evaluasi, 'jalankan', return_value={}) as ev, mock.patch.object(otomat.kabar, 'kabarkan') as kb:
            self.assertEqual(otomat.rem_volume(conn, kini, kirim.jadwal_aktif(self.J, kini)), ['12:10', '21:10'])
            self.assertEqual(otomat.rem_volume(conn, kini, kirim.jadwal_aktif(self.J, kini)), ['12:10', '21:10'])   # masih berlaku
        self.assertEqual(ev.call_count, 1)
        self.assertIn('REM VOLUME: 3 post terakhir sepi', kb.call_args_list[0][0][1])
        with mock.patch.object(kirim, 'muat_jadwal', return_value=self.J), mock.patch.object(tulis, 'jalankan_slot') as js:
            h = otomat.slot(conn, sekarang=waktu.urai('2026-11-21T15:18:00+07:00'))
        self.assertEqual(h['status'], 'ditahan')
        self.assertIn('rem volume', h['alasan'])
        js.assert_not_called()
        nanti = waktu.urai('2026-11-22T13:00:00+07:00')                             # rem habis; post yang sama tidak memicu lagi
        self.assertIsNone(otomat.rem_volume(conn, nanti, kirim.jadwal_aktif(self.J, nanti)))


if __name__ == '__main__':
    unittest.main()
