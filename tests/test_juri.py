"""Penilaian ulang juri (median) untuk draf post yang lolos."""
import os
import unittest
from unittest import mock

from alat import juri, tulis


class UjiNilaiUlang(unittest.TestCase):
    def test_median_dan_penilaian_gagal_dilewati(self):
        urut = [[8, 5], [4, 5], None]

        def palsu(panel, draf, *a):
            v = urut.pop(0)
            if v is None:
                raise ValueError('juri mati')
            self.assertNotIn('skor', draf[0])
            return {'draf': [dict(d, skor={'peluang': x, 'janji': 'haru'}) for d, x in zip(draf, v)]}
        draf = [{'teks': 'a', 'skor': {'peluang': 7.0, 'janji': 'haru'}, 'lolos': True},
                {'teks': 'b', 'skor': {'peluang': 9.0, 'janji': 'gemas'}, 'lolos': True}]
        with mock.patch.object(juri, 'nilai_panel', side_effect=palsu):
            juri.nilai_ulang([], draf, kali=3)
        self.assertEqual([d['skor']['peluang'] for d in draf], [7.0, 5.0])
        self.assertEqual(draf[0]['peluang_ulang'], [7.0, 8, 4])
        self.assertEqual(draf[1]['skor']['janji'], 'gemas')
        self.assertTrue(draf[1]['lolos'])

    def test_nicho_dua_juri_terpisah(self):
        # 17 Des: median 3 penilaian satu model diganti dua juri terpisah (Gemini utama + Claude pembanding)
        self.assertEqual(tulis.JURI_ULANG, 0)
        self.assertEqual(tulis.JURI_BAWAAN, 'vertex,claude2')

    def test_utas_naik_dini_didahulukan(self):
        p = {'url': 'u', 'akun': 'a', 'teks': 'x', 'laju': 1, 'umur_menit': 40, 'suka': 26, 'balasan': 4}
        self.assertTrue(tulis.naik_dini(p))
        for k in (dict(balasan=1), dict(umur_menit=61), dict(suka=9), dict(balasan=40), dict(umur_menit=6)):
            self.assertFalse(tulis.naik_dini(dict(p, **k)), k)

    def test_utas_pancingan_jawab_tidak_didahulukan(self):
        # kaizen 30 Nov: "KALIAN TIM PULANG KERJA JAM BERAPA??" 10 suka 23 balasan -> balasan kita 4 views;
        # utas naik dini dengan balasan >= separuh suka: 1 dari 10 tembus 200 views vs 22 dari 39
        p = {'url': 'u', 'akun': 'a', 'teks': 'kalian tim pulang kerja jam berapa??', 'laju': 0.6, 'umur_menit': 17,
             'suka': 10, 'balasan': 23}
        self.assertFalse(tulis.naik_dini(p))
        self.assertTrue(tulis.naik_dini(dict(p, balasan=4)))
        self.assertEqual(tulis.skor_ts(p, set(), {}), tulis.skor_ts(dict(p, balasan=4), set(), {}) / 2)

    def test_jangkar_dan_urutan(self):
        from alat import db, usulan
        c = db.buka(':memory:')
        u = ['https://x/%d' % i for i in range(3)]
        for x in u:
            c.execute("INSERT INTO radar (url, akun, teks, terbit, diambil, suka, sumber) VALUES (?, 'a', 't', '2026-11-24T10:00+07:00', '2026-11-24T11:00+07:00', 1500, 'uji')", (x,))
        self.assertEqual(tulis.jangkar(c, {'tren': u[0]}, [{'url': u}]), 3)
        self.assertEqual(tulis.jangkar(c, {'tren': 'lain'}, [{'url': u}]), 0)
        a, b = {'peluang': 7, 'arousal': 7, 'jangkar': 3}, {'peluang': 7, 'arousal': 7, 'jangkar': 0}
        self.assertEqual(usulan.rekomendasi(c, [b, a])[0], 2)
        self.assertEqual(usulan.rekomendasi(c, [dict(b, peluang=9), a])[0], 1)

    def test_pembuka_cetakan_istirahat(self):
        from alat import db
        c = db.buka(':memory:')
        for i, t in enumerate(('tes kerja sekarang ngeri. dikasih studi kasus', 'Bos nyuruh lembur', 'Struk belanja')):
            c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, 'post', ?, ?)", (str(i), t, '2026-11-2%dT10:00+07:00' % i))
        self.assertFalse(tulis.pembuka_jenuh(c))         # 26 Nov: cukup tidak berturut-turut
        c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES ('9', 'post', 'gaji sekarang ngeri. lembur', '2026-11-25T10:00+07:00')")
        self.assertTrue(tulis.pembuka_jenuh(c))
    def test_penutup_tanya_dibatasi(self):
        from alat import db
        c = db.buka(':memory:')
        for i, t in enumerate(('a?', 'b?', 'c')):
            c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, 'post', ?, ?)", (str(i), t, '2026-11-2%dT10:00+07:00' % i))
        self.assertTrue(tulis.tanya_jenuh(c))
        c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES ('9', 'post', 'd', '2026-11-25T10:00+07:00')")
        self.assertFalse(tulis.tanya_jenuh(c))

    def test_penulis_diberi_tahu_bentuk_yang_diistirahatkan(self):
        from alat import db
        c = db.buka(':memory:')
        self.assertEqual(tulis.teks_istirahat(c), '')
        for i, t in enumerate(('a?', 'b?', 'tes kerja sekarang ngeri')):
            c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, 'post', ?, ?)", (str(i), t, '2026-11-2%dT10:00+07:00' % i))
        pesan = []

        def siklus(conn, label, sistem, buat_pesan, *a):
            pesan.append(buat_pesan(None))
            return {'lolos': []}
        with mock.patch.object(tulis, 'siklus', side_effect=siklus):
            tulis.jalankan_slot(c, '20:30', penulis=[], panel=[])
        self.assertNotIn('JANGAN tutup draf', pesan[0])                       # 26 Nov: gerbang penutup tanya dicabut (bukti akun sendiri)
        self.assertIn('JANGAN buka dengan cetakan', pesan[0])

    def test_json_rusak_ditanya_sekali_lagi(self):
        class Otak:
            def __init__(self, *jawaban):
                self.jawaban = list(jawaban)

            def tanya(self, *a, **k):
                return {'teks': self.jawaban.pop(0), 'jalur': 'tiruan', 'model': 'm', 'detik': 0}
        rusak, sah = '[{"id": "t01", "rt": "kata "bentar" kuat"}]', '[{"id": "t01", "peluang": 7}]'
        h = juri.nilai_panel([('j', Otak(rusak, sah))], [{'teks': 'x'}])
        self.assertEqual(h['draf'][0]['skor']['peluang'], 7)
        o = Otak(rusak, rusak, sah)
        with self.assertRaises(juri.OtakGagal):       # tetap rusak = gagal, tidak diloloskan
            juri.nilai_panel([('j', o)], [{'teks': 'x'}])
        self.assertEqual(len(o.jawaban), 1)
        o = Otak(rusak, sah)
        with self.assertRaises(ValueError):           # juri lab punya cadangan sendiri: tidak ditanya ulang
            juri.nilai(o, [{'teks': 'x'}])

    def test_iklan(self):
        for s in ('PROMO CICILAN\nbisa dicicil\ndp awal 150k barang langsung dikirim\nHarga: 1,3jt\nWhatsApp 085196029599', 'Atasan wanita Rp132.000 s.shopee.co.id/x',
                  'WTS Macbook Air M2 fullset no minus', 'Sini ngumpul dulu, buibuu! Aku mau ngajakin belajar langsung bareng Ayah dan Ibu hebat', 'Lowongan kerja admin, kirim cv ke email, hubungi admin'):
            self.assertTrue(tulis.iklan(s), s)
        for s in ('makanya banyak yang ngerasa gali lubang tutup lubang, cicilan ga abis-abis', 'tagihan paylater 400rb tiap bulan kok rasanya berat ya',
                  'orang nunggu promo mulu padahal gajinya naik tiap tahun', 'lowongan sekarang syaratnya aneh, gaji 3 juta minta bisa segalanya'):
            self.assertFalse(tulis.iklan(s), s)

    def test_ajakan_mutualan_dilewati(self):
        # 26 Nov: utas ajak saling-follow (balasan > suka) sempat dikartukan ke Lily; tidak dinimbrungi kedua akun
        for s in ('Sesama umkm, ibu2 pejuang cuan, siapapun itu semua warga treads mutualan yukk\nBiar rezeki dateng dari segala arah',
                  'Mutualann yook Sung ku fb kok', 'Met senin gess, yuk auto folback', 'owner bisnis, yuk saling follow biar berkembang bersama',
                  'yang baru merintis follow back pasti'):
            self.assertTrue(tulis.iklan(s), s)
        for s in ('temen mutual aku ternyata satu kantor sama mantan', 'followernya naik terus padahal postnya cuma foto kucing',
                  'fall back ke tabungan darurat lagi bulan ini'):
            self.assertFalse(tulis.iklan(s), s)
        ts = {'url': 'u', 'akun': 'a', 'teks': 'Sesama ibu rumah tangga, warga treads mutualan yukk', 'umur_menit': 20, 'suka': 19, 'balasan': 25, 'views': None, 'media': None}
        with self.assertRaises(tulis.TsDilewati):
            with mock.patch.object(tulis, 'baca_ts', return_value=(ts, [])):
                from alat import db
                tulis.jalankan_nimbrung(db.buka(':memory:'), 'u', pahami=lambda *a: {'tentang': 'x'}, penulis=[], panel=[])

    def test_promo_di_sambungan_penulis_dilewati(self):
        ts = {'url': 'u', 'akun': 'a', 'teks': 'ada yang anaknya SD dan punya cita-cita kuliah di luar negeri?', 'umur_menit': 20, 'suka': 30, 'balasan': 5, 'views': None, 'media': None,
              'sambungan': 'Yuk join group nya langsung lynk.id/x LIVE WEBINAR'}
        with self.assertRaises(tulis.TsDilewati):
            with mock.patch.object(tulis, 'baca_ts', return_value=(ts, [])):
                from alat import db
                tulis.jalankan_nimbrung(db.buka(':memory:'), 'u', pahami=lambda *a: {'tentang': 'x'}, penulis=[], panel=[])
        self.assertIn('sambungan penulisnya', ts['teks'])

    def test_iklan_menurut_model_dilewati(self):
        with self.assertRaises(tulis.TsDilewati):
            with mock.patch.object(tulis, 'baca_ts', return_value=({'url': 'u', 'akun': 'a', 'teks': 'sisa 1 ya guys', 'umur_menit': 20, 'suka': 30, 'balasan': 5, 'views': None, 'media': None}, [])):
                from alat import db
                tulis.jalankan_nimbrung(db.buka(':memory:'), 'u', pahami=lambda *a: {'tentang': 'jualan', 'iklan': True}, penulis=[], panel=[])

class UjiPerbaikan26Nov(unittest.TestCase):
    def setUp(self):
        from alat import db
        self.c = db.buka(':memory:')

    def test_pemenang_sendiri_di_atas_brief(self):
        c = self.c
        for i, (j, tks, v) in enumerate((('post', 'proses rekrutmen sekarang ngeri', 4200), ('post', 'post sepi', 20), ('nimbrung', 'hrd ngurusin bsu', 14300))):
            c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, ?, ?, '2026-11-2%dT10:00+07:00')" % i, (str(i), j, tks))
            c.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES (?, '2026-11-26T10:00+07:00', ?, 'uji')", (str(i), v))
        b = tulis.pemenang_sendiri(c)
        self.assertIn('proses rekrutmen', b)
        self.assertNotIn('post sepi', b)                 # 26 Nov: < MIN_VIEWS_PEMENANG bukan bukti (Lily menyodorkan post 12 views)
        self.assertIn('[14300 views] "hrd ngurusin bsu"', b)
        tulis.PEMENANG = b
        try:
            self.assertIn('BUKTI AKUN INI SENDIRI', tulis.pesan_penulis(3, '13:00', [], []).split('\n\n')[1])
        finally:
            tulis.PEMENANG = ''

    def test_maksud_belum_dipahami_dilewati(self):
        ts = {'url': 'u', 'akun': 'a', 'teks': 'APA BENER KALO ADA TAMU TERBANG KERUMAH BAKAL ADA KUPU-KUPU', 'umur_menit': 20, 'suka': 30, 'balasan': 5, 'views': None, 'media': None}
        with mock.patch.object(tulis, 'baca_ts', return_value=(ts, [])):
            with self.assertRaises(tulis.TsDilewati):
                tulis.jalankan_nimbrung(self.c, 'u', pahami=lambda *a: {'tentang': 'mitos dibalik', 'paham': 5}, penulis=[], panel=[])
        r = self.c.execute("SELECT ts_url, tahap, ts_teks, pemahaman FROM utas").fetchone()          # 27 Nov: konteks manusia tetap tersimpan
        self.assertEqual(r[:2], ('u', 'sebelum'))
        self.assertIn('TAMU TERBANG', r[2])
        self.assertIn('mitos dibalik', r[3])

    def test_rasa_pemilik_jadi_contoh(self):
        from alat import rasa, usulan
        import tempfile
        c = self.c
        c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES ('n1', 'nimbrung', 'notifikasi m-banking tanggal 25 sih', '2026-11-26T09:37+07:00')")
        d = tempfile.mkdtemp()
        self.assertIsNone(rasa.tangani(c, 'cringe banget sumpah', d))
        jawab, akun = rasa.tangani(c, 'Cringe', d)
        self.assertEqual(akun, 'nicho')
        self.assertIn('dihindari', jawab)
        self.assertIn('notifikasi m-banking', usulan.contoh_selera(c, 'nimbrung'))
        self.assertIn('ditolak', usulan.contoh_selera(c, 'nimbrung'))

    def test_rasa_lily_ke_db_lily(self):
        from alat import rasa, db
        import tempfile, os, json, time, sqlite3
        d = tempfile.mkdtemp()
        db.buka(os.path.join(d, 'lily.db')).close()
        with open(os.path.join(d, 'kiriman.jsonl'), 'w') as f:
            f.write(json.dumps({'waktu': time.time(), 'id': 'x', 'teks': 'sebel banget timeline bikin parno'}) + '\n')
        self.assertEqual(rasa.tangani(self.c, 'aneh lily', d)[1], 'lily')
        self.assertEqual(sqlite3.connect(os.path.join(d, 'lily.db')).execute('SELECT nilai, jenis FROM rasa').fetchone(), ('aneh', 'post'))

    def test_rasa_ke_draf_jawaban_yang_terakhir_dilihat(self):
        # 28 Nov: pemilik membalas "cringe" sesudah kartu JAWAB LILY #2, tetapi tercatat ke post 09.47
        from alat import rasa, db
        import tempfile, os, json, time, sqlite3
        d = tempfile.mkdtemp()
        db.buka(os.path.join(d, 'lily.db')).close()
        kini = time.time()
        with open(os.path.join(d, 'kiriman.jsonl'), 'w') as f:
            f.write(json.dumps({'waktu': kini - 3600, 'id': 'p', 'teks': 'abis lahiran aku numpang di rumah ibu'}) + '\n')
        json.dump({'nomor': 2, 'usul': [
            {'nomor': 1, 'waktu': kini - 1200, 'orang': '2x lahiran langsung ke rumahku', 'balas': 'keren kak'},
            {'nomor': 2, 'waktu': kini - 240, 'orang': 'Berdua sama suami aja', 'balas': 'terus jatah mandi kamu dapet berapa menit?'}]},
            open(os.path.join(d, 'jawab.json'), 'w'))
        teks, akun = rasa.tangani(self.c, 'cringe', d)
        self.assertEqual(akun, 'lily')
        self.assertIn('draf jawaban komentar', teks)
        r = sqlite3.connect(os.path.join(d, 'lily.db')).execute('SELECT jenis, teks, nilai FROM rasa').fetchall()
        self.assertEqual([(x[0], x[2]) for x in r], [('jawab', 'cringe')])
        self.assertIn('jatah mandi', r[0][1])
        self.assertIn('Berdua sama suami', r[0][1])
        rasa.tangani(self.c, 'oke lily 1', d)                                     # sasaran eksplisit per nomor kartu
        r = sqlite3.connect(os.path.join(d, 'lily.db')).execute("SELECT teks FROM rasa WHERE nilai = 'oke'").fetchone()
        self.assertIn('keren kak', r[0])
        self.assertIn('tidak ditemukan', rasa.tangani(self.c, 'cringe lily 9', d)[0])
        c = sqlite3.connect(os.path.join(d, 'lily.db'))
        s = rasa.untuk_pesan(c, 'jawab')
        self.assertIn('jatah mandi', s['ditolak'][0])
        self.assertIn('keren kak', s['disukai'][0])
        self.assertEqual(rasa.untuk_pesan(c, 'post'), {})

    def test_rasa_ikut_pesan_yang_direply(self):
        # 28 Nov (pemilik "pake sistem reply aja ga sih?"): kutipan dari gerbang = pesan yang di-reply -> sasaran pasti
        from alat import rasa, db, kabar, waktu
        import tempfile, os, json, time, sqlite3
        d = tempfile.mkdtemp()
        db.buka(os.path.join(d, 'lily.db')).close()
        kini = time.time()
        with open(os.path.join(d, 'kiriman.jsonl'), 'w') as f:
            f.write(json.dumps({'waktu': kini - 3600, 'id': 'p', 'teks': 'abis lahiran aku numpang di rumah ibu. cuma di situ aku bisa mandi lebih dari 3 menit'}) + '\n')
        json.dump({'nomor': 2, 'usul': [{'nomor': 2, 'waktu': kini - 60, 'orang': 'Berdua sama suami aja', 'balas': 'jatah mandi berapa menit?'}]},
                  open(os.path.join(d, 'jawab.json'), 'w'))
        # reply ke kartu post (lebih lama dari kartu jawaban) -> tetap post, bukan "yang terakhir"
        kartu = 'goresanlily · POST LILY TERKIRIM jam 09.30\n\nabis lahiran aku numpang di rumah ibu. cuma di situ aku bisa mandi lebih dari 3 menit\n🧵 THREADS'
        teks, akun = rasa.tangani(self.c, 'bagus', d, kutipan=kartu)
        self.assertEqual(akun, 'lily')
        self.assertIn('dari pesan yang kamu reply', teks)
        L = sqlite3.connect(os.path.join(d, 'lily.db'))
        self.assertEqual(L.execute("SELECT jenis, nilai FROM rasa").fetchall(), [('post', 'bagus')])
        # reply ke kartu "jawaban Lily #2 dilewati." -> jawaban #2
        rasa.tangani(self.c, 'cringe', d, kutipan='goresanlily · jawaban Lily #2 dilewati.')
        self.assertEqual(L.execute("SELECT jenis FROM rasa WHERE nilai = 'cringe'").fetchone(), ('jawab',))
        # kutipan yang tidak cocok apa pun -> TIDAK menebak, tidak mencatat (28 Nov: dua kali salah sasaran)
        n0 = L.execute('SELECT COUNT(*) FROM rasa').fetchone()[0]
        self.assertIn('tidak bisa kucocokkan', rasa.tangani(self.c, 'aneh lily', d, kutipan='goresanlily · dicatat "x"')[0])
        self.assertEqual(L.execute('SELECT COUNT(*) FROM rasa').fetchone()[0], n0)
        # kartu lama berisi TAUTAN saja -> post lewat waktu kartu kabar
        self.c.execute("INSERT INTO kabar (dibuat, akun, teks, status) VALUES (?, 'goresanlily', ?, 'terkirim')",
                       (waktu.iso(waktu.sekarang()), 'goresanlily · POST LILY TERKIRIM https://www.threads.com/@goresanlily/post/KODE1'))
        with open(os.path.join(d, 'kiriman.jsonl'), 'a') as f:
            f.write(json.dumps({'waktu': time.time() - 30, 'id': 'q', 'teks': 'post yang baru saja terkirim tadi pagi'}) + '\n')
        teks, _ = rasa.tangani(self.c, 'bagus', d, kutipan='goresanlily · POST LILY TERKIRIM https://www.threads.com/@goresanlily/post/KODE1\n\n🧵 THREADS')
        self.assertIn('post yang baru saja terkirim', teks)
        # kabar menyimpan kutipan & meneruskannya
        with mock.patch.object(kabar, 'mulai_rasa') as t:                       # 28 Nov: rasa ditalar di utas latar
            kabar.terima(self.c, {'id': 'w9', 'nomor': '62', 'teks': 'cringe', 'kutipan': {'id': 'X', 'teks': kartu}})   # bentuk asli gerbang
        self.assertEqual(t.call_args.args, ('cringe', kartu))
        self.assertEqual(self.c.execute("SELECT kutipan FROM kabar_masuk WHERE id = 'w9'").fetchone()[0], kartu)

    def _lily(self):
        from alat import db
        import tempfile, os, json, time
        d = tempfile.mkdtemp()
        db.buka(os.path.join(d, 'lily.db')).close()
        kini = time.time()
        with open(os.path.join(d, 'kiriman.jsonl'), 'w') as f:
            f.write(json.dumps({'waktu': kini - 3600, 'id': 'p', 'teks': 'abis lahiran aku numpang di rumah ibu'}) + '\n')
        json.dump({'nomor': 2, 'usul': [{'nomor': 1, 'waktu': kini - 600, 'orang': 'lahiran di rumah sendiri', 'balas': 'keren kak'},
                                        {'nomor': 2, 'waktu': kini - 300, 'orang': 'Berdua sama suami aja', 'balas': 'jatah mandi berapa menit?'}]},
                  open(os.path.join(d, 'jawab.json'), 'w'))
        json.dump({'tanggal': 'x', 'teks': 'draf post yang mau ditolak', 'dikirim': False}, open(os.path.join(d, 'rencana.json'), 'w'))
        return d

    def test_rasa_ditalar_model(self):
        # 28 Nov (pemilik "pake ai aja deh buat nalar mana yg di maksud")
        from alat import rasa
        import os, sqlite3, json

        class Otak:
            def __init__(s, jawab): s.jawab, s.pesan = jawab, []
            def tanya(s, sistem, pesan, keperluan=''):
                s.pesan.append(json.loads(pesan))
                if isinstance(s.jawab, Exception): raise s.jawab
                return {'teks': s.jawab}
        d = self._lily()
        o = Otak('{"no": 3, "yakin": 0.9, "alasan": "reply ke kartu post"}')
        teks, akun = rasa.tangani(self.c, 'bagus', d, kutipan='kartu sesuatu', otak=o)
        self.assertEqual(akun, 'lily')
        self.assertIn('ditalar: reply ke kartu post', teks)
        self.assertEqual(o.pesan[0]['pesan_yang_direply'], 'kartu sesuatu')
        L = sqlite3.connect(os.path.join(d, 'lily.db'))
        self.assertEqual(L.execute('SELECT jenis, teks, nilai FROM rasa').fetchone()[0], o.pesan[0]['kandidat'][2]['jenis'])
        n = L.execute('SELECT COUNT(*) FROM rasa').fetchone()[0]
        teks, _ = rasa.tangani(self.c, 'cringe', d, otak=Otak('{"no": 1, "yakin": 0.4, "alasan": "dua kartu mirip"}'))
        self.assertIn('belum yakin', teks)                                       # ragu = bertanya, tidak mencatat
        self.assertEqual(L.execute('SELECT COUNT(*) FROM rasa').fetchone()[0], n)
        teks, _ = rasa.tangani(self.c, 'cringe', d, otak=Otak(RuntimeError('limit')))
        self.assertIn('draf jawaban komentar', teks)                             # model gagal -> cara lama (kartu terakhir)

    def test_label_otomatis_dari_penolakan_dan_angka(self):
        # 28 Nov (pemilik "kalau ku tolak berarti jelek kalau view bagus berarti bagus")
        from alat import rasa, kabar
        import os, sqlite3
        d = self._lily()
        rasa.tolak_post_lily(d)
        rasa.tolak_jawab_lily(2, d)
        L = sqlite3.connect(os.path.join(d, 'lily.db'))
        self.assertEqual(sorted(L.execute('SELECT jenis, nilai FROM rasa').fetchall()), [('jawab', 'tolak'), ('post', 'tolak')])
        self.assertIn('jatah mandi', rasa.contoh(L, 'jawab')[1][0])               # tolak = contoh yang ditolak
        with mock.patch.object(rasa, 'tolak_jawab_lily') as t, mock.patch.object(kabar, 'setuju_lily', return_value='ok'):
            kabar.terima(self.c, {'id': 'w10', 'nomor': '62', 'teks': 'lewati lily 2'})
        t.assert_called_once_with('2')
        c = self.c
        c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES ('b1', 'balasan', 'semangat, satu kalimat feedback aja cukup', '2026-11-27T10:00+07:00')")
        from alat import jawab
        jawab.siapkan(c)
        c.execute("INSERT INTO jawab (balasan_url, kiriman_id, akun, teks, dinilai, keputusan, post_id) VALUES ('u', 'k', 'a', 'kok aku ditolak terus', "
                  "'2026-11-27T10:00+07:00', 'terkirim', 'b1')")
        c.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES ('b1', '2026-11-28T10:00+07:00', 450, 'uji')")
        self.assertEqual(rasa.bagus_dari_angka(c), 1)
        self.assertEqual(rasa.bagus_dari_angka(c), 0)                             # tidak dobel
        self.assertIn('satu kalimat feedback', rasa.contoh(c, 'jawab')[0][0])

    def test_nilai_rasa_di_latar_memakai_model(self):
        from alat import kabar, db
        dipakai = []
        with mock.patch('alat.rasa.tangani', side_effect=lambda conn, t, kutipan=None, otak=None: dipakai.append(otak) or ('ok', 'lily')), \
                mock.patch.object(kabar, 'kabarkan') as k:
            kabar.nilai_rasa('bagus', 'kartu', buka=lambda: db.buka(':memory:'), otak_fn=lambda peran: 'OTAK-' + peran)
        self.assertEqual(dipakai, ['OTAK-umum'])
        self.assertEqual(k.call_args.args[1], 'ok')

if __name__ == '__main__':
    unittest.main()


class UjiGerbangJumlah(unittest.TestCase):
    """Lily 26 Nov: NICHO_AMBANG_JUMLAH mengganti gerbang peluang & arousal post; tanpa env, nicho tidak berubah."""
    S = {'peluang': 6, 'arousal': 5, 'rt_lengkap': True, 'tebak_ai': 2, 'cringe': 1, 'aman_diakui': True, 'janji': 'haru',
         'lingkup': 'umum'}

    def test_jumlah(self):
        from alat import juri
        with mock.patch.dict(os.environ, {'NICHO_AMBANG_JUMLAH': '11'}):
            self.assertTrue(juri.lolos(self.S, 'post', kal={})[0])
            ok, gagal = juri.lolos(dict(self.S, peluang=5), 'post', kal={})
            self.assertFalse(ok)
            self.assertIn('peluang+arousal 5+5<11', gagal[0])
            self.assertTrue(juri.lolos(dict(self.S, arousal=2, peluang=9), 'post', kal={})[0])
        with mock.patch.dict(os.environ, {'NICHO_AMBANG_JUMLAH': ''}):
            self.assertFalse(juri.lolos(self.S, 'post', kal={})[0])          # arousal 5 < 6 seperti biasa
