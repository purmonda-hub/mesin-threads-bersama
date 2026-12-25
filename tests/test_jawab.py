"""Jawab balasan orang di kiriman nicho (pemilik 18 Nov): nalar urgensi dulu, tidak semua dijawab, tanya AI tidak dijawab."""
import datetime as dt
import json
import unittest

from alat import baca, db, jawab, kirim, waktu

KINI = waktu.urai('2026-11-18T20:00:00+07:00')
POST = 'https://www.threads.com/@nicho.thori/post/KITA1'
JADWAL = {'jam_aktif': ['05:00', '23:00'], 'batas': {'balasan_per_hari': 5, 'jeda_min_balasan_menit': 20,
                                                     'nimbrung_per_hari': 8, 'jeda_min_nimbrung_menit': 60,
                                                     'nimbrung_pagi': {'sampai': '14:00', 'maks': 3}},
          'jawab': {'tiap_menit': 30}}


def balasan(kode, akun, teks, menit_lalu, setelah=True, suka='0'):
    return {'url': '/@%s/post/%s' % (akun, kode), 'akun': akun, 'teks': teks, 'setelah_utama': setelah,
            'terbit': waktu.iso(KINI - dt.timedelta(minutes=menit_lalu)), 'angka': {'Like': suka}}


class OtakTiruan:
    def __init__(self, *jawaban):
        self.jawaban, self.pesan = list(jawaban), []

    def tanya(self, sistem, pesan, keperluan=''):
        self.pesan.append((keperluan, pesan))
        return {'teks': json.dumps(self.jawaban.pop(0))}


class UjiTawaranKerja(unittest.TestCase):
    """25 Des: tawaran kerja nyata untuk tokoh cerita dikabarkan ke pemilik, tidak dijawab mesin."""
    def test_tawaran_ke_pemilik(self):
        for t in ('Kak temen kamu orang manaa? Di kantor aku ada loker nii dengan posisi sama, siapa tau temen kamu butuh',
                  'Kak lokasi mana? Kalau cowo oper aja adminnya kita lagi butuh admin gudang wkwk',
                  'Kak, dia sudah bekerja atau blm? Saya ada loker Admin Logistik'):
            k = jawab.saring({'teks': t}, 'kontraknya disambung tiap tahun')
            self.assertEqual(k[0], 'tanya_ai', t)
            self.assertTrue(k[1].startswith('tawaran kerja'))

    def test_cerita_loker_bukan_tawaran(self):
        for t in ('setiap ada loker spv mtc suamiku daftar gak pernah tembus', 'temenku malah dikuliahin sampe s1, kuliahnya sore',
                  'emang susah ya nyari lowongan buat lulusan sma sekarang?'):
            self.assertIsNone(jawab.saring({'teks': t}, 'kontraknya disambung tiap tahun'), t)


class UjiJawab(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        self.conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan, url) VALUES "
                          "('P1', 'post', 'ngelamar kerja itu mahal. skck, pas foto, bensin\nkalian paling kerasa di mana?', ?, "
                          "'tayang', 'mesin', ?)", (waktu.iso(KINI - dt.timedelta(hours=3)), POST))
        self.conn.execute("INSERT INTO angka (post_id, dicatat, umur_menit, balasan_orang, sumber) VALUES ('P1', ?, 170, 5, 'chrome')",
                          (waktu.iso(KINI - dt.timedelta(minutes=10)),))
        self.conn.commit()
        self.kabar, self.kirim = [], []
        self.halaman = {'post': [{'url': POST, 'utama_cocok': True, 'balasan': [
            balasan('INDUK', 'orangtua', 'post induk sebelum kita', 300, setelah=False),
            balasan('A', 'ani', '😭😭', 60),
            balasan('B', 'budi', 'ini bot ya?', 50),
            balasan('C', 'cici', 'bener', 40),
            balasan('D', 'dodi', 'skck sekarang bayar berapa sih? kok tiap daerah beda', 30, suka='3'),
            balasan('E', 'eka', 'aku juga ngerasain banget pas fresh graduate dulu', 20),
            balasan('F', 'nicho.thori', 'jawaban kita yang lama', 10),
        ]}]}

    def baca_fn(self, conn, mode, *url):
        self.dibaca = (mode, url)
        return self.halaman

    def kirim_fn(self, conn, jenis, teks, target_url=None, **kw):
        self.kirim.append((jenis, teks, target_url))
        return {'status': 'terkirim', 'id': 'MJ%d' % len(self.kirim)}

    def jalan(self, otak, sekarang=KINI, **kw):
        return jawab.jalan(self.conn, sekarang, jadwal=JADWAL, otak=otak, pemeriksa=OtakTiruan([]), baca_fn=self.baca_fn,
                           kirim_fn=self.kirim_fn, kabar_fn=lambda t, **k: self.kabar.append(t), **kw)

    def test_nalar_urgensi_hanya_yang_perlu_dijawab(self):
        otak = OtakTiruan([
            {'id': 'b1', 'urgensi': 3, 'alasan': 'pertanyaan langsung', 'balas': True,
             'teks': 'tergantung daerahnya, di tempatku kemarin 30 ribuan. di tempat kalian berapa'},
            {'id': 'b2', 'urgensi': 1, 'alasan': 'ikut curhat tanpa ajakan', 'balas': True, 'teks': 'semangat ya'}])
        h = self.jalan(otak)
        self.assertEqual((h['status'], h['terkirim'], h['tanya_ai'], h['lewat']), ('dijalankan', 1, 1, 3))
        self.assertEqual(self.dibaca, ('post', (POST,)))
        dikirim = json.loads(otak.pesan[0][1])['balasan_orang']
        self.assertEqual([b['teks'][:4] for b in dikirim], ['skck', 'aku '])      # emoji, tanya AI, "bener", induk, milik sendiri tidak ke model
        self.assertEqual(self.kirim, [('balasan', 'tergantung daerahnya, di tempatku kemarin 30 ribuan. di tempat kalian berapa?',
                                       'https://www.threads.com/@dodi/post/D')])
        r = {x['akun']: dict(x) for x in self.conn.execute('SELECT * FROM jawab')}
        self.assertEqual({k: v['keputusan'] for k, v in r.items()},
                         {'ani': 'lewat', 'budi': 'tanya_ai', 'cici': 'lewat', 'dodi': 'terkirim', 'eka': 'lewat'})
        self.assertEqual(r['eka']['urgensi'], 1)
        self.assertTrue(any('menanyakan AI/bot' in k for k in self.kabar))
        self.assertTrue(any('dijawab (urgensi 3)' in k for k in self.kabar))
        # putaran berikutnya < 30 menit: lewat; sesudahnya balasan yang sudah dinilai tidak dinilai lagi
        self.assertEqual(self.jalan(OtakTiruan())['status'], 'lewat')
        h2 = self.jalan(OtakTiruan(), sekarang=KINI + dt.timedelta(minutes=31))
        self.assertEqual((h2['dinilai'], len(self.kirim)), (0, 1))

    def test_ditolak_pemeriksa_fakta_tidak_dikirim(self):
        otak = OtakTiruan([{'id': 'b1', 'urgensi': 3, 'alasan': 'x', 'balas': True, 'teks': 'aku kemarin bayar 30 ribu di polres'},
                           {'id': 'b2', 'urgensi': 0, 'alasan': 'x', 'balas': False, 'teks': ''}])
        h = jawab.jalan(self.conn, KINI, jadwal=JADWAL, otak=otak,
                        pemeriksa=OtakTiruan([{'id': 1, 'bentrok': True, 'alasan': 'FAKTA: mengaku berbuat hal yang bisa dicek'}]),
                        baca_fn=self.baca_fn, kirim_fn=self.kirim_fn, kabar_fn=lambda t, **k: self.kabar.append(t))
        self.assertEqual((h['terkirim'], self.kirim), (0, []))
        r = self.conn.execute("SELECT keputusan, alasan FROM jawab WHERE akun = 'dodi'").fetchone()
        self.assertEqual(r['keputusan'], 'ditolak')
        self.assertIn('FAKTA', r['alasan'])


class UjiBatasBalasan(unittest.TestCase):
    def test_jatah_balasan_terpisah_dari_nimbrung_dan_tanpa_jatah_pagi(self):
        conn = db.buka(':memory:')
        pagi = waktu.urai('2026-11-18T09:00:00+07:00')
        for n in range(3):                          # jatah nimbrung pagi (3) habis
            conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, 'nimbrung', 'x', ?, 'tayang', 'mesin')",
                         ('N%d' % n, waktu.iso(pagi - dt.timedelta(hours=3 + n))))
        conn.commit()
        self.assertFalse(kirim.boleh_kirim(conn, 'nimbrung', pagi, jadwal=JADWAL)[0])
        self.assertTrue(kirim.boleh_kirim(conn, 'balasan', pagi, jadwal=JADWAL)[0])
        for n in range(5):
            conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES (?, 'balasan', 'x', ?, 'tayang', 'mesin')",
                         ('B%d' % n, waktu.iso(pagi - dt.timedelta(minutes=30 * (n + 1)))))
        conn.commit()
        ok, alasan = kirim.boleh_kirim(conn, 'balasan', pagi, jadwal=JADWAL)
        self.assertEqual((ok, alasan), (False, 'batas harian balasan tercapai (5/5)'))

    def test_jawaban_mesin_tetap_balasan_saat_profil_dibaca_ulang(self):
        conn = db.buka(':memory:')
        conn.execute("INSERT INTO post (id, jenis, teks, terbit, status, catatan) VALUES ('MJ1', 'balasan', "
                     "'tergantung daerahnya, di tempatku kemarin 30 ribuan', ?, 'tayang', 'mesin; balas x')", (waktu.iso(KINI),))
        conn.commit()
        item = {'url': '/@nicho.thori/post/JWB1', 'teks': 'tergantung daerahnya, di tempatku kemarin 30 ribuan',
                'terbit': waktu.iso(KINI)}
        self.assertEqual(baca.simpan_milik_sendiri(conn, item, 'nimbrung', waktu.iso(KINI)), 'MJ1')
        self.assertEqual(conn.execute("SELECT jenis, url FROM post WHERE id = 'MJ1'").fetchone()[:],
                         ('balasan', 'https://www.threads.com/@nicho.thori/post/JWB1'))
        self.assertEqual(baca.simpan_milik_sendiri(conn, item, 'nimbrung', waktu.iso(KINI)), 'MJ1')
        self.assertEqual(conn.execute("SELECT jenis FROM post WHERE id = 'MJ1'").fetchone()[0], 'balasan')


if __name__ == '__main__':
    unittest.main()
