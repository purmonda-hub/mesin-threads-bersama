"""Kaizen 18 Des (nicho): penulis post diberi tahu topik yang terbukti unggul di akun ini (dihitung dari data), supaya bonus pemilih
16 Des benar-benar punya draf untuk dipilih. Kasus: 12-17 Des hanya 3 dari 9 post bertopik Loker; usulan 15 Des 13:00 & 20:30 dan
18 Des 13:00 memilih draf non-Loker (110, 86, 175 views) karena draf Loker peluang 6 atau topiknya kosong (17 Des 20:30 "HRD capek
ngadepin kandidat" tanpa topik). Lily tidak ikut (punya TEMA_TERKUAT sendiri)."""
import json
import unittest

from alat import catat, db, tulis, usulan
from tests.test_topik_unggul import LAIN, LOKER
from tests.test_tulis_juri import KINI, SKOR_TINGGI, OtakTiruan, juri_seragam


def isi(c, tag, views, umur=1500):
    for v in views:
        n = c.execute('SELECT COUNT(*) FROM post').fetchone()[0]
        pid = 'P%d' % n
        catat.simpan_post(c, {'id': pid, 'jenis': 'post', 'teks': 'post %d' % n, 'tag': tag, 'terbit': '2026-12-01T13:00+07:00'})
        catat.simpan_angka(c, pid, {'dicatat': '2026-12-02T14:00+07:00', 'umur_menit': umur, 'views': v, 'sumber': 'chrome:halaman'})


class UjiTopikUnggulBrief(unittest.TestCase):
    def setUp(self):
        self.c = db.buka(':memory:')

    def brief(self, **k):
        penulis = OtakTiruan(json.dumps([{'teks': 'draf'}]), 'claude')
        tulis.jalankan_slot(self.c, '13:00', per_penulis=3, putaran=1, penulis=[('claude', penulis)],
                            panel=[('codex', OtakTiruan(juri_seragam(SKOR_TINGGI), 'codex'))], sekarang=KINI, **k)
        return penulis.pesan[0][1]

    def test_nama_topik_asli_disimpan(self):
        isi(self.c, 'Loker', LOKER)
        isi(self.c, None, LAIN)
        self.assertEqual(usulan.topik_unggul(self.c)['nama'], 'Loker')

    def test_brief_nicho_memuat_topik_unggul_dan_minta_kolom_topik(self):
        isi(self.c, 'Loker', LOKER)
        isi(self.c, None, LAIN)
        p = self.brief(unggul=True)
        self.assertIn('TOPIK UNGGUL AKUN INI', p)
        self.assertIn('"Loker" median 221 views (n 18)', p)
        self.assertIn('isi `topik` draf itu persis "Loker"', p)

    def test_tanpa_data_unggul_brief_tidak_berubah(self):
        isi(self.c, 'Loker', [100, 120, 90, 110, 95])
        isi(self.c, None, [100, 130, 80, 105, 90])
        self.assertNotIn('TOPIK UNGGUL', self.brief(unggul=True))

    def test_bawaan_mati_untuk_lily(self):
        # Lily memanggil jalankan_slot tanpa unggul -> brief tidak berubah walau datanya punya topik unggul
        isi(self.c, 'Loker', LOKER)
        isi(self.c, None, LAIN)
        self.assertNotIn('TOPIK UNGGUL', self.brief())

    def test_otomat_nicho_menyalakan(self):
        import inspect
        from alat import otomat
        src = inspect.getsource(otomat)
        self.assertEqual(src.count('tulis.jalankan_slot('), src.count('unggul=True'))


if __name__ == '__main__':
    unittest.main()
