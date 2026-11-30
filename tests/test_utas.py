"""Konteks manusia utas yang dinimbrungi (pemilik 27 Nov: "pelajari manusianya bukan algoritmanya")."""
import json
import unittest
from unittest import mock

from alat import db, utas, waktu


class UjiUtas(unittest.TestCase):
    def setUp(self):
        self.c = db.buka(':memory:')

    def test_simpan_sebelum_dengan_kutipan_dan_kerumunan(self):
        ts = {'akun': 'ts', 'teks': 'dimarahin atasan karena ngerjain sesuai brief', 'media': 'foto', 'suka': 300, 'balasan': 40,
              'views': 9000, 'kutipan': {'akun': 'lain', 'teks': 'post yang dikutip'}}
        kom = [{'akun': 'a%d' % i, 'teks': 'k%d' % i, 'suka': 20 - i, 'balasan': 0} for i in range(15)]
        utas.simpan(self.c, 'https://www.threads.com/@ts/post/AB1', 'sebelum', ts, kom, {'tentang': 'atasan plin-plan'})
        r = self.c.execute('SELECT tahap, ts_media, kutipan, pemahaman, komentar, jumlah_komentar FROM utas').fetchone()
        self.assertEqual(r[0], 'sebelum')
        self.assertEqual(r[1], 'foto')
        self.assertEqual(json.loads(r[2])['akun'], 'lain')
        self.assertIn('plin-plan', r[3])
        self.assertEqual(len(json.loads(r[4])), utas.N_KOMENTAR)
        self.assertEqual(r[5], 15)

    def test_url_ts_dari_catatan_nicho_dan_lily(self):
        self.assertEqual(utas.url_ts('mesin; balas https://www.threads.com/@a/post/X1'), 'https://www.threads.com/@a/post/X1')
        self.assertEqual(utas.url_ts('{"url": "https://www.threads.com/@b/post/Y2", "umur": 3}'), 'https://www.threads.com/@b/post/Y2')
        self.assertIsNone(utas.url_ts(None))

    def test_titik_potret_3_dan_24_jam_sekali_saja(self):
        kini = waktu.urai('2026-11-27T12:00+07:00')
        for pid, terbit in (('n1', '2026-11-27T08:00+07:00'), ('n2', '2026-11-26T10:00+07:00'), ('n3', '2026-11-27T11:30+07:00'),
                            ('n4', '2026-11-20T10:00+07:00')):
            self.c.execute("INSERT INTO post (id, jenis, teks, terbit, catatan) VALUES (?, 'nimbrung', 'x', ?, ?)",
                           (pid, terbit, 'mesin; balas https://www.threads.com/@a/post/%s' % pid))
        self.assertEqual([(p, t) for p, u, t in utas.titik(self.c, kini)], [('n2', '+24j'), ('n1', '+3j')])
        utas.simpan(self.c, 'u', '+3j', {}, [], post_id='n1')
        self.assertEqual([(p, t) for p, u, t in utas.titik(self.c, kini)], [('n2', '+24j')])

    def test_peringkat_kita_di_antara_komentar(self):
        semua = [{'akun': 'ts', 'suka': 99}, {'akun': 'x', 'suka': 50}, {'akun': 'nicho.thori', 'suka': 30}, {'akun': 'y', 'suka': 2}]
        self.assertEqual(utas.peringkat(semua, 'nicho.thori', 'ts'), (30, 2))          # penulis utas tidak dihitung
        self.assertIsNone(utas.peringkat(semua, 'goresanlily', 'ts'))
        kita = utas.simpan_potret(self.c, 'n1', 'u', '+3j', 'nicho.thori', {'akun': 'ts'}, semua)
        self.assertEqual(kita, (30, 2))
        r = self.c.execute('SELECT kita_suka, kita_peringkat, komentar FROM utas').fetchone()
        self.assertEqual(r[:2], (30, 2))
        self.assertEqual([k['akun'] for k in json.loads(r[2])], ['x', 'y'])          # suara kerumunan tanpa kita & penulis utas

    def test_potret_berhenti_di_galat_pertama(self):
        from alat import baca
        kini = waktu.urai('2026-11-27T12:00+07:00')
        for pid in ('n1', 'n2'):
            self.c.execute("INSERT INTO post (id, jenis, teks, terbit, catatan) VALUES (?, 'nimbrung', 'x', '2026-11-27T08:00+07:00', ?)",
                           (pid, 'mesin; balas https://www.threads.com/@a/post/%s' % pid))
        with mock.patch.object(utas, 'potret', side_effect=baca.Berhenti('mesin penunggu: TAHAN')) as p:
            h = utas.potret_titik(self.c, 'nicho.thori', kini)
        self.assertEqual(p.call_count, 1)
        self.assertIn('TAHAN', h[0][2])


if __name__ == '__main__':
    unittest.main()
