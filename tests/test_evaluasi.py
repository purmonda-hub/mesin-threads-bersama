import json
import os
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from alat import db, evaluasi, kirim, otomat, usulan, waktu
from tests.test_tulis_juri import OtakTiruan

KINI = waktu.urai('2026-11-08T20:00:00+07:00')


class UjiEvaluasi(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.conn.execute("INSERT INTO post (id, jenis, teks, tag, terbit, status, catatan) VALUES "
                          "('M1', 'post', 'buat yang tiap kumpul keluarga ditanya', 'Kerjaan', '2026-11-08T15:17+07:00', 'tayang', 'mesin')")
        self.conn.execute("INSERT INTO usulan (dibuat, jenis, opsi, rekomendasi, batas, status, dipilih, post_id) VALUES "
                          "('2026-11-08T15:00+07:00', 'post', ?, 1, '2026-11-08T15:16+07:00', 'dikirim', 1, 'M1')",
                          (json.dumps([{'teks': 'x', 'janji': 'validasi', 'topik': 'Kerjaan'}]),))
        self.conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, suka, balasan_orang, sumber) VALUES "
                          "('M1', '2026-11-08T17:40+07:00', 143, 0, 0, 'chrome')")
        self.conn.commit()

    def test_data_diri_membawa_jenis_post(self):
        d = evaluasi.data_diri(self.conn, KINI)
        self.assertEqual((d[0]['janji'], d[0]['topik'], d[0]['oleh'], d[0]['suka']), ('validasi', 'Kerjaan', 'mesin', 0))

    def test_jalankan_simpan_dan_masuk_brief(self):
        jalur = os.path.join(tempfile.mkdtemp(), 'p.json')
        o = OtakTiruan(json.dumps({'diagnosis': 'post utama tidak tersebar', 'tinjau': [],
                                   'baru': [{'jenis': 'aturan', 'induk': 'A', 'teks': 'buka dengan adegan konkret', 'bukti': ['p1']}],
                                   'langkah_berikut': ['slot 20.30: klaim datar + benda konkret']}), 'claude2')
        p = evaluasi.jalankan(self.conn, otak=o, sekarang=KINI, jalur=jalur)
        pesan = json.loads(o.pesan[0][1])
        self.assertEqual(pesan['kartu_post_utama'][0]['janji'], 'validasi')
        self.assertIn('buku_kaizen', pesan)
        self.assertEqual(pesan['jadwal_slot'], kirim.jadwal_aktif(kirim.muat_jadwal(), KINI)['slot'])
        t = evaluasi.teks_penulis(evaluasi.muat(jalur), conn=self.conn)
        self.assertIn('BUKU KAIZEN', t)
        self.assertIn('[DUGAAN #23 · A langsung kena] buka dengan adegan konkret', t)
        self.assertIn('LANGKAH BERIKUT', t)
        w = evaluasi.teks_wa(p)
        self.assertIn('KAIZEN NICHO', w)
        self.assertIn('#23 BARU -> DUGAAN', w)

    def post(self, pid, terbit, teks, views, umur=125):
        self.conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, 'post', ?, ?, 'tayang', 'mesin')",
                          (pid, teks, terbit))
        self.conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, sumber) VALUES (?, ?, 60, ?, 'chrome')",
                          (pid, terbit, views // 2))
        self.conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, sumber) VALUES (?, ?, ?, ?, 'chrome')",
                          (pid, terbit.replace(':00+', ':30+'), umur, views))
        self.conn.commit()

    def test_post_menonjol_ditandai_dan_resepnya_masuk_brief(self):
        # pemilik 14 Nov: post 82 views saat post lain 3-6; evaluasi lama malah menyuruh menghentikan cetakannya
        for n, v in enumerate([3, 6, 4]):
            self.post('B%d' % n, '2026-11-0%dT13:00+07:00' % (5 + n), 'post biasa %d' % n, v)
        self.post('MENANG', '2026-11-08T17:00+07:00', 'ngelamar kerja itu mahal\nkalian paling kerasa di mana?', 82)
        d = evaluasi.data_diri(self.conn, KINI)
        atas = [x for x in d if x.get('terbaik')]
        self.assertEqual([(x['views'], x['views_1jam'], x['median_post_lain']) for x in atas], [(82, 41, 4)])
        jalur = os.path.join(tempfile.mkdtemp(), 'p.json')
        o = OtakTiruan(json.dumps({'diagnosis': 'x', 'coba': [], 'hentikan': [], 'aturan_penulis': ['maks 2 baris'],
                                   'menang_sendiri': ['2 baris, 60 karakter, terbit 17.00']}), 'claude2')
        p = evaluasi.jalankan(self.conn, otak=o, sekarang=KINI, jalur=jalur)
        self.assertEqual(p['post_terbaik']['views'], 82)
        t = evaluasi.teks_penulis(evaluasi.muat(jalur))
        self.assertIn('POST SENDIRI YANG PALING JALAN 7 hari ini (82 views; post lain median 4)', t)
        self.assertIn('ngelamar kerja itu mahal / kalian paling kerasa di mana?', t)
        self.assertIn('- yang beda dari post itu: 2 baris, 60 karakter, terbit 17.00', t)
        self.assertIn('post sendiri paling jalan: 82 views', evaluasi.teks_wa(p))
        self.assertEqual([k['kelas'] for k in evaluasi.kartu_post(self.conn, KINI)][-1], 'MENONJOL')

    def test_tanpa_post_menonjol_tidak_ada_yang_ditandai(self):
        for n, v in enumerate([3, 6, 4, 9]):
            self.post('B%d' % n, '2026-11-0%dT13:00+07:00' % (5 + n), 'post biasa %d' % n, v)
        self.assertFalse(any(x.get('terbaik') for x in evaluasi.data_diri(self.conn, KINI)))

    def test_pantau_menjalankan_evaluasi_begitu_ada_post_menonjol_sekali_saja(self):
        for n, v in enumerate([3, 6, 4]):
            self.post('B%d' % n, '2026-11-0%dT13:00+07:00' % (5 + n), 'post biasa %d' % n, v)
        self.post('MENANG', '2026-11-08T17:00+07:00', 'ngelamar kerja itu mahal\nkalian paling kerasa di mana?', 82)
        with mock.patch.object(otomat.evaluasi, 'jalankan', return_value={'diagnosis': 'd'}) as j, \
                mock.patch.object(otomat.kabar, 'kabarkan') as k:
            self.assertEqual(otomat.evaluasi_post_menonjol(self.conn, KINI), 'MENANG')
            self.assertEqual(otomat.evaluasi_post_menonjol(self.conn, KINI), None)
        self.assertEqual(j.call_count, 1)
        self.assertIn('post menonjol: 82 views pada +3 jam (post lain median 4)', k.call_args_list[0][0][1])

    def test_arsip_dimatikan_pantau_hanya_menilai(self):
        jadwal = dict(kirim.muat_jadwal(), arsip_otomatis=False)
        with mock.patch.object(kirim, 'muat_jadwal', return_value=jadwal), \
                mock.patch.object(otomat, 'perbarui_profil'), mock.patch.object(otomat, 'bedah_titik'), \
                mock.patch.object(otomat.arsip, 'arsipkan') as a:
            h = otomat.pantau(self.conn, waktu.urai('2026-11-08T18:00:00+07:00'), paksa=True)
        a.assert_not_called()
        self.assertIn('evaluasi', h)

    def test_arsip_v3_mulai_tanggal_tertentu_dan_maks_per_hari(self):
        # pemilik 13 Nov "ikut Sekar": arsip +24 jam, mulai 20 Nov (sesudah uji sebaran), paling banyak 2 per hari
        jadwal = dict(kirim.muat_jadwal(), arsip_otomatis=True, arsip_mulai='2026-11-20', arsip_aturan=['+24j GAGAL'], arsip_per_hari=2,
                      arsip_syarat=None)
        calon = [({'id': 'P%d' % i}, {}, '+24j GAGAL') for i in range(4)] + [({'id': 'Q'}, {}, '+2j ARSIP')]
        with mock.patch.object(kirim, 'muat_jadwal', return_value=jadwal), mock.patch.object(otomat, 'perbarui_profil'), \
                mock.patch.object(otomat, 'bedah_titik'), mock.patch.object(otomat.arsip, 'calon', return_value=calon), \
                mock.patch.object(otomat.arsip, 'urut_terburuk', side_effect=lambda conn, ids: list(ids)), \
                mock.patch.object(otomat, '_log'), \
                mock.patch.object(otomat.arsip, 'arsipkan', side_effect=lambda conn, ids, **k: [(i, 'DIARSIP') for i in ids]) as a:
            # _log ditiru: pukul 22.00 memicu laporan malam -> kalibrasi ambang -> dulu menulis ke data/otomat.jsonl asli
            sebelum = otomat.pantau(self.conn, waktu.urai('2026-11-19T22:00:00+07:00'), paksa=True)
            a.assert_not_called()                                           # masih masa uji: hanya menilai
            self.assertIn('evaluasi', sebelum)
            h = otomat.pantau(self.conn, waktu.urai('2026-11-20T10:00:00+07:00'), paksa=True)
            self.assertEqual([x[0] for x in h['arsip']], ['P0', 'P1'])      # 2 per hari; '+2j ARSIP' tidak ikut (v3)
            lagi = otomat.pantau(self.conn, waktu.urai('2026-11-20T15:00:00+07:00'), paksa=True)
            self.assertEqual(lagi['arsip'], [])                             # jatah hari itu habis
            besok = otomat.pantau(self.conn, waktu.urai('2026-11-21T10:00:00+07:00'), paksa=True)
            self.assertEqual(len(besok['arsip']), 2)



class UjiArsipSempit(unittest.TestCase):
    def test_hanya_post_mati_dan_cukup_umur(self):
        kini = waktu.urai('2026-11-19T12:00:00+07:00')
        syarat = {'umur_jam_min': 72, 'views_maks': 19, 'suka_maks': 0}
        tua = {'terbit': '2026-11-10T09:00+07:00'}
        muda = {'terbit': '2026-11-18T09:00+07:00'}
        self.assertTrue(otomat.mati(tua, {'views': 2, 'suka': 0}, kini, syarat))
        self.assertFalse(otomat.mati(tua, {'views': 157, 'suka': 0}, kini, syarat))     # post bagus tidak diarsip
        self.assertFalse(otomat.mati(tua, {'views': 5, 'suka': 1}, kini, syarat))
        self.assertFalse(otomat.mati(muda, {'views': 0, 'suka': 0}, kini, syarat))      # belum 72 jam: bisa meledak belakangan
        self.assertTrue(otomat.mati(muda, {'views': 300}, kini, None))                   # tanpa syarat = perilaku lama


class UjiKaizen(unittest.TestCase):
    """Pemilik 18 Nov: kaizen (tidak reset, yang salah jangan diulang), wajib breakout 3x seminggu; cara mesin Sekar."""
    KINI = waktu.urai('2026-11-18T22:00:00+07:00')          # Rabu

    def setUp(self):
        self.conn = db.buka(':memory:')
        self.tmp = os.path.join(tempfile.mkdtemp(), 'p.json')
        evaluasi.siapkan_kaizen(self.conn, self.KINI, self.tmp)

    def post(self, pid, jam_lalu, views, suka=0, balasan=0):
        t = self.KINI - evaluasi.dt.timedelta(hours=jam_lalu)
        self.conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, 'post', ?, ?, 'tayang', 'mesin')",
                          (pid, 'teks %s\nkalian gimana?' % pid, waktu.iso(t)))
        self.conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, suka, balasan_orang, sumber) "
                          "VALUES (?, ?, ?, ?, ?, ?, 'chrome')", (pid, waktu.iso(self.KINI), int(jam_lalu * 60), views, suka, balasan))
        self.conn.commit()

    def test_benih_ketetapan_pemilik_terkunci(self):
        b = evaluasi.buku(self.conn)
        self.assertEqual(len(b), 22)                         # 5 ketetapan + 3 Sekar + 10 HO pagi + 2 HO sore + 2 riset 24 Nov
        self.assertEqual(sorted(r['teks'][:12] for r in b if r['kunci']),
                         ['Cerita orang', 'Post utama t', 'Tidak membal'])           # 3 ketetapan terkunci; sisanya boleh diubah data
        evaluasi.siapkan_kaizen(self.conn, self.KINI, self.tmp)               # tidak dobel
        self.assertEqual(len(evaluasi.buku(self.conn)), 22)

    def test_migrasi_18nov_larangan_dipersempit_dan_pelajaran_sekar_masuk_sekali(self):
        conn = db.buka(':memory:')
        conn.executescript(evaluasi.SKEMA_KAIZEN)
        conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, kunci, sumber, dibuat, diubah) VALUES "
                     "('larangan', 'D', 'Tidak menulis klaim identitas atau pengalaman pribadi yang bisa dicek', 'syarat', 1, 'x', 'a', 'a')")
        conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, kunci, sumber, dibuat, diubah) VALUES "
                     "('aturan', 'DISTRIBUSI', 'Nimbrung masuk awal: utas <= 60 menit', 'syarat', 1, 'x', 'a', 'a')")
        conn.commit()
        for _ in range(2):
            evaluasi.siapkan_kaizen(conn, self.KINI, self.tmp)
        b = evaluasi.buku(conn)
        self.assertTrue(b[0]['teks'].startswith('Cerita orang pertama sesuai kanon boleh'))
        self.assertEqual([r['kunci'] for r in b if r['teks'].startswith('Nimbrung')], [0])
        self.assertEqual(len([r for r in b if r['sumber'] == evaluasi.SUMBER_SEKAR]), 3)
        self.assertEqual(len([r for r in b if r['sumber'] == evaluasi.SUMBER_HO19]), 10)
        self.assertEqual(len([r for r in b if r['sumber'] == evaluasi.SUMBER_HO19S]), 2)

    def test_kartu_kelas_dan_papan_breakout_minggu_ini(self):
        for n, v in enumerate([10, 12, 20, 15, 14]):
            self.post('L%d' % n, 24 * 8 + n, v)                              # minggu lalu
        self.post('B1', 30, 640)                                             # Selasa: breakout (>= 300 dan >= 10x median)
        self.post('S1', 26, 60)                                              # Selasa: menonjol saja
        self.post('P1', 5, 900, suka=600, balasan=60)                        # Rabu: breakout penuh
        k = {x['id']: x for x in evaluasi.kartu_post(self.conn, self.KINI)}
        self.assertEqual((k['B1']['kelas'], k['S1']['kelas'], k['P1']['kelas'], k['L4']['kelas']),
                         ('BREAKOUT', 'MENONJOL', 'BREAKOUT PENUH', 'BIASA'))
        p = evaluasi.papan_breakout(self.conn, self.KINI)
        self.assertEqual((p['breakout'], p['target'], p['sisa_hari'], p['post_minggu_ini']), (2, 3, 5, 3))

    def test_status_hanya_bergeser_dengan_bukti_dan_tidak_pernah_dihapus(self):
        peta = {'p%d' % i: 'X%d' % i for i in range(1, 8)}
        u = evaluasi.terapkan(self.conn, {'baru': [
            {'jenis': 'aturan', 'induk': 'E', 'teks': 'post malam 20.30 lebih jalan', 'bukti': ['p1']},
            {'jenis': 'aturan', 'induk': 'B', 'teks': 'tanpa bukti ditolak', 'bukti': []},
            {'jenis': 'aturan', 'induk': 'E', 'teks': 'post malam jam 20.30 lebih jalan sih', 'bukti': ['p2']}]}, peta, self.KINI)
        self.assertEqual([x['teks'] for x in u], ['post malam 20.30 lebih jalan'])    # tanpa bukti & yang mirip tidak jadi poin baru
        i = u[0]['id']
        r = {x['id']: x for x in evaluasi.buku(self.conn)}[i]
        self.assertEqual(json.loads(r['bukti']), ['X1', 'X2'])                         # bukti poin mirip masuk ke poin lama
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': i, 'keputusan': 'naik', 'bukti': ['p3']}]}, peta, self.KINI)
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': i, 'keputusan': 'naik', 'bukti': []}]}, peta, self.KINI)
        r = {x['id']: x for x in evaluasi.buku(self.conn)}[i]
        self.assertEqual(r['status'], 'uji')                                           # 3 bukti < 4: belum syarat
        self.assertIn('naik ditolak', r['riwayat'])
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': i, 'keputusan': 'naik', 'bukti': ['p4']}]}, peta, self.KINI)
        self.assertEqual({x['id']: x for x in evaluasi.buku(self.conn)}[i]['status'], 'syarat')
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': i, 'keputusan': 'gugur', 'lawan': ['p5', 'p6']}]}, peta, self.KINI)
        self.assertEqual({x['id']: x for x in evaluasi.buku(self.conn)}[i]['status'], 'syarat')   # lawan 2 < 3
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': i, 'keputusan': 'gugur', 'lawan': ['p7']}]}, peta, self.KINI)
        r = {x['id']: x for x in evaluasi.buku(self.conn)}[i]
        self.assertEqual(r['status'], 'gugur')
        self.assertIn('JANGAN DIULANG', evaluasi.teks_buku(evaluasi.buku(self.conn)))
        self.assertIn('[GUGUR #%d' % i, evaluasi.teks_buku(evaluasi.buku(self.conn)))
        kunci = [r for r in evaluasi.buku(self.conn) if r['kunci']][0]
        evaluasi.terapkan(self.conn, {'tinjau': [{'id': kunci['id'], 'keputusan': 'gugur', 'lawan': ['p1', 'p2', 'p3']}]}, peta, self.KINI)
        self.assertEqual({x['id']: x for x in evaluasi.buku(self.conn)}[kunci['id']]['status'], 'syarat')

    def test_koreksi_sore_dan_lawan_hanya_post_matang(self):
        # buku lama berisi pelajaran pagi -> dikoreksi sesuai uji balik; post < 24 jam tidak sah sebagai lawan
        conn = db.buka(':memory:')
        conn.executescript(evaluasi.SKEMA_KAIZEN)
        for teks in ('PANGGUNG SETOR: cerita yang...', 'Penutup tanya generik "kalian...?" (37%)', 'Skor juri tidak meramal hasil (x)'):
            conn.execute("INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah) VALUES ('aturan', 'B', ?, 'dugaan', ?, 'a', 'a')",
                         (teks, evaluasi.SUMBER_HO19))
        conn.commit()
        evaluasi.siapkan_kaizen(conn, self.KINI, self.tmp)
        b = {r['teks'][:12]: r for r in evaluasi.buku(conn)}
        self.assertEqual((b['PANGGUNG SET']['status'], b['Penutup tany']['status']), ('dicatat', 'dicatat'))
        self.assertTrue(b['Tidak ada ju']['teks'].startswith('Tidak ada juri yang terbukti'))
        self.assertEqual(len([r for r in evaluasi.buku(conn) if r['sumber'] == evaluasi.SUMBER_HO19S]), 2)
        peta = {'p1': 'TUA1', 'p2': 'TUA2', 'p3': 'TUA3', 'p9': 'MUDA'}
        i = evaluasi.terapkan(self.conn, {'baru': [{'jenis': 'larangan', 'induk': 'E', 'teks': 'larangan dari post muda saja',
                                                    'lawan': ['p9']}]}, peta, self.KINI, matang={'p1', 'p2', 'p3'})
        self.assertEqual(i, [])                                                      # satu-satunya lawan masih muda -> ditolak
        u = evaluasi.terapkan(self.conn, {'baru': [{'jenis': 'larangan', 'induk': 'E', 'teks': 'larangan berbukti matang',
                                                    'lawan': ['p1', 'p9']}]}, peta, self.KINI, matang={'p1', 'p2', 'p3'})
        r = {x['id']: x for x in evaluasi.buku(self.conn)}[u[0]['id']]
        self.assertEqual(json.loads(r['lawan']), ['TUA1'])

    def test_bedah_titik_2_dan_24_jam_sekali_per_titik(self):
        self.post('P1', 2.5, 40)
        self.post('P0', 25, 90)
        self.post('PX', 12, 9)                                               # di antara titik: tidak dibedah
        dipanggil = []
        with mock.patch.object(otomat.evaluasi, 'jalankan', side_effect=lambda conn, **k: dipanggil.append(k) or {}), \
                mock.patch.object(otomat.kabar, 'kabarkan'):
            hasil = [otomat.bedah_titik(self.conn, self.KINI) for _ in range(3)]
        self.assertEqual(hasil, ['P0@24', 'P1@2', None])
        self.assertEqual([(k['fokus'], k['alasan']) for k in dipanggil], [('P0', 'bedah post +24 jam'), ('P1', 'bedah post +2 jam')])

    def test_tulisan_sesudah_evaluasi_tidak_terkunci_oleh_kursor_terbuka(self):
        # 25 Des: "database is locked" di catatan biaya. Proses lain menulis selagi otak berpikir; kursor daftar post tidak boleh masih terbuka.
        import os
        import sqlite3
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            j = os.path.join(d, 'x.db')
            c = db.buka(j)
            for i, jam in (('A', 2.5), ('B', 1.5), ('C', 0.5)):
                c.execute("INSERT INTO post (id, jenis, status, teks, terbit) VALUES (?, 'post', 'tayang', 'x', ?)",
                          (i, waktu.iso(self.KINI - timedelta(hours=jam))))
            c.commit()

            def berpikir(conn, **k):
                lain = sqlite3.connect(j)
                lain.execute("INSERT INTO keadaan (kunci, nilai) VALUES ('lain', '1')")
                lain.commit()
                lain.close()
                conn.execute("INSERT INTO keadaan (kunci, nilai) VALUES ('biaya', '1')")
                conn.commit()
                return {}
            with mock.patch.object(otomat.evaluasi, 'jalankan', side_effect=berpikir), mock.patch.object(otomat.kabar, 'kabarkan'):
                self.assertEqual(otomat.bedah_titik(c, self.KINI), 'A@2')
            c.close()


if __name__ == '__main__':
    unittest.main()
