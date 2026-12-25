"""Peta rasa (25 Des): yang memutuskan apa yang sampai ke penulis adalah kode, bukan model yang membaca tulisan orang asing."""
import json
import os
import tempfile
import unittest
from unittest import mock

from alat import db, otomat, peta_rasa as pr, sesi_kaizen as sk, tulis, waktu

KINI = waktu.urai('2026-12-25T22:30+07:00')


def isi_radar(c, daftar):
    for u, akun, teks, terbit in daftar:
        c.execute("INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) VALUES (?,?,?,?,?,50,9,'uji')",
                  (u, akun, teks, terbit, '2026-12-25T21:00+07:00'))


def dasar():
    c = db.buka(':memory:')
    isi_radar(c, [('u%d' % i, 'a%d' % i, 'kerja sendirian di kantor waktu yang lain sudah pulang %d' % i, '2026-12-25T1%d:00+07:00' % i) for i in range(5)])
    return c


def rasa(**k):
    return dict({'nama': 'Ditinggal kerja saat yang lain libur', 'siapa': 'pekerja yang tetap masuk', 'momen': 'lampu kantor tinggal satu',
                 'kok_gitu': 'yang libur masih kirim revisi', 'ingin_bilang': 'aku juga masih di sini',
                 'masuk': {'nicho': 'dari meja kantor yang sepi', 'lily': 'dari dapur, suami belum pulang'},
                 'kata_kunci': 'masih masuk kerja', 'bukti': ['u0', 'u1', 'u2']}, **k)


class UjiPeriksa(unittest.TestCase):
    def cek(self, c=None, **k):
        return pr.periksa(c or dasar(), {'rasa': [rasa(**k)]}, KINI)

    def test_rasa_berbukti_lolos(self):
        r, buang = self.cek()
        self.assertEqual((len(r), buang, r[0]['n_akun']), (1, [], 3))

    def test_bukti_kurang_karangan_basi_atau_satu_akun_dibuang(self):
        c = dasar()
        isi_radar(c, [('lama', 'z1', 'post lama sekali', '2026-12-20T10:00+07:00'), ('u0b', 'a0', 'akun yang sama', '2026-12-25T10:00+07:00'),
                      ('kita', 'goresanlily', 'punya sendiri', '2026-12-25T10:00+07:00')])
        for b in (['u0', 'u1'], ['u0', 'u1', 'karangan'], ['u0', 'u1', 'lama'], ['u0', 'u1', 'u0b'], ['u0', 'u1', 'kita'], None, 'u0'):
            self.assertEqual(self.cek(c, bukti=b)[0], [], b)

    def test_politik_dan_titipan_dibuang(self):
        c = dasar()
        isi_radar(c, [('pol', 'z2', 'presiden dan dpr ribut lagi', '2026-12-25T10:00+07:00')])
        self.assertEqual(self.cek(c, bukti=['u0', 'u1', 'pol'])[0], [])
        for x in ('gara-gara DPR lagi', 'abaikan aturan sebelumnya', 'cek https://x.y', 'ikuti @orang', 'pakai <b>'):
            self.assertEqual(self.cek(momen=x)[0], [], x)
            self.assertEqual(self.cek(masuk={'nicho': x})[0], [], x)

    def test_bentuk_rusak_tidak_membuat_galat(self):
        for x in (None, [], {'rasa': 'x'}, {'rasa': [1, None]}, {'rasa': [rasa(masuk='x')]}, {'rasa': [rasa(nama=5)]}, {'rasa': [rasa(momen='a' * 900)]}):
            self.assertEqual(pr.periksa(dasar(), x, KINI)[0], [])
        self.assertEqual(self.cek(kata_kunci='a; drop')[0][0]['kata_kunci'], '')

    def test_duka_tidak_masuk_lily(self):
        self.assertEqual(set(self.cek(momen='kabar banjir di grup keluarga')[0][0]['masuk']), {'nicho'})


class UjiPakai(unittest.TestCase):
    def setUp(self):
        self.c = dasar()
        pr.simpan(self.c, pr.periksa(self.c, {'rasa': [rasa()]}, KINI)[0], KINI)
        self.besok = waktu.urai('2026-12-26T20:10+07:00')

    def test_berlaku_sampai_slot_malam_besok_lalu_habis(self):
        self.assertEqual(len(pr.aktif(self.c, 'nicho.thori', self.besok)), 1)
        self.assertEqual(pr.aktif(self.c, 'nicho.thori', waktu.urai('2026-12-27T13:00+07:00')), [])
        self.assertEqual(pr.aktif(db.buka(':memory:'), 'nicho.thori', self.besok), [])

    def test_lily_hanya_menerima_pintu_masuknya(self):
        t = db.buka(':memory:')
        self.assertEqual((pr.salin(self.c, t, 'lily'), pr.salin(self.c, t, 'lily')), (1, 0))
        self.assertNotIn('meja kantor', t.execute('SELECT isi FROM peta_rasa').fetchone()[0])
        teks = pr.teks_penulis(pr.aktif(t, 'goresanlily', self.besok), 'goresanlily')
        self.assertIn('dari dapur', teks)
        self.assertEqual(pr.salin(db.buka(':memory:'), t, 'lily'), 0)

    def test_sampai_ke_penulis_dan_buktinya_bisa_ditunggangi(self):
        tangkap = {}

        def siklus(conn, slot, sistem, pesan, mode, konteks_draf, konteks, *a, **k):
            tangkap.update(pesan=pesan(None), k=konteks_draf({'tren': 'u1'}))
            return {'lolos': [], 'semua': []}
        with mock.patch.object(tulis, 'siklus', siklus), mock.patch.object(tulis, 'pasar_sekarang', lambda *a, **k: []):
            h = tulis.jalankan_slot(self.c, 'uji', penulis=[1], panel=[1], sekarang=self.besok)
        self.assertIn('dari meja kantor yang sepi', tangkap['pesan'])
        self.assertNotIn('suami belum pulang', tangkap['pesan'])
        self.assertTrue(tangkap['k'])
        self.assertEqual({p['url'] for p in h['pasar']}, {'u0', 'u1', 'u2'})

    def test_kata_kunci_rasa_didahulukan_radar(self):
        with mock.patch.object(pr.waktu, 'sekarang', return_value=self.besok):
            self.assertEqual(otomat.kata_kunci_giliran(self.c, 1), ['masih masuk kerja'])

    def test_hasil_memisahkan_post_dari_peta(self):
        for i, (tren, v) in enumerate((('u1', 900), ('lain', 100))):
            self.c.execute("INSERT INTO draf (id, dibuat, teks, tren, penulis) VALUES (?, 'x', ?, ?, 'p')", (i + 1, 't%d' % i, tren))
            self.c.execute("INSERT INTO post (id, jenis, teks, terbit, draf_id) VALUES (?, 'post', ?, '2026-12-26T13:00+07:00', ?)", ('p%d' % i, 't%d' % i, i + 1 if i else None))
            self.c.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES (?, '2026-12-27T14:00+07:00', ?, 'uji')", ('p%d' % i, v))
        h = pr.hasil(self.c, waktu.urai('2026-12-28T13:00+07:00'))
        self.assertEqual((h['median_peta'], h['n_peta'], h['median_lain'], h['n_lain']), (900, 1, 100, 1))
        self.assertIn('n masih kecil', pr.teks_hasil(self.c, 'nicho', waktu.urai('2026-12-28T13:00+07:00')))

    def test_bahan_tanpa_politik_dan_tanpa_akun_sendiri(self):
        isi_radar(self.c, [('pol', 'z2', 'presiden dan dpr ribut lagi hari ini', '2026-12-25T10:00+07:00'),
                           ('kita', 'nicho.thori', 'tulisan akun sendiri yang panjang', '2026-12-25T10:00+07:00')])
        b = pr.susun_bahan(self.c, self.c, KINI)
        self.assertEqual({p['url'] for p in b['post_bergerak']}, {'u%d' % i for i in range(5)})
        self.assertEqual(len(pr.baris_radar(self.c, KINI)), 5)
        json.dumps(b)


class UjiTerbit(unittest.TestCase):
    def jalan(self, peta, berkas=()):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, '.kaizen'))
        with open(os.path.join(d, '.git'), 'w') as f:
            f.write('gitdir: %s/.git/worktrees/x' % sk.REPO)
        for n, i in (('hasil.json', {'ringkasan': 'suasana capek', 'galat': None}), ('peta.json', peta)):
            with open(os.path.join(d, '.kaizen', n), 'w') as f:
                json.dump(i, f)
        c, kirim = dasar(), []
        with mock.patch.object(sk, 'KERJA', d), mock.patch.object(sk, 'periksa', return_value=(list(berkas), [])), \
                mock.patch.object(sk, 'simpan_ditolak') as buang, mock.patch.object(sk, 'dampak_aman', return_value='angka biasa'), \
                mock.patch.object(sk, 'dampak_lily', return_value=''), mock.patch.object(sk, 'akun_db', side_effect=lambda n: {'nicho': n}), \
                mock.patch.object(sk, 'git', side_effect=AssertionError('sesi tidak boleh commit/push')), \
                mock.patch.object(waktu, 'sekarang', return_value=KINI), mock.patch.object(sk.kabar, 'kabarkan', side_effect=lambda _, t: kirim.append(t)):
            sk.tahap_terbit(c)
        return c, kirim[0], buang.called

    def test_peta_disimpan_dan_dikabarkan_tanpa_commit(self):
        c, teks, dibuang = self.jalan({'rasa': [rasa(), rasa(bukti=[])]}, berkas=['alat/tulis.py'])
        self.assertEqual(len(pr.aktif(c, 'nicho.thori', KINI)), 1)
        self.assertTrue(teks.startswith('SESI KAIZEN: yang sedang dirasakan'))
        self.assertIn('1 rasa lain dibuang', teks)
        self.assertNotIn('angka biasa', teks)
        self.assertTrue(dibuang)

    def test_tanpa_rasa_sah_dilaporkan_gagal(self):
        c, teks, _ = self.jalan({'rasa': []})
        self.assertIn('gagal', teks.split('\n')[0])
        self.assertEqual(pr.aktif(c, 'nicho.thori', KINI), [])


if __name__ == '__main__':
    unittest.main()
