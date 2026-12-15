"""Kaizen 15 Des: pelajaran dunia kerja nicho tidak masuk buku/brief penulis Lily (persona ibu rumah tangga yang sudah resign).
Buku Lily 15 Des: 4 dari 12 pelajaran "dari nicho" bertopik kerja, tampil sebagai DUGAAN "minimal satu draf tiap slot mencobanya"."""
import os
import tempfile
import unittest

from alat import db, evaluasi, waktu
from persona.lily import jalan_post as jp

KINI = waktu.urai('2026-12-15T22:30:00+07:00')
KERJA = ['Tulis satu pendirian tegas soal kerja atau uang yang sebagian pembaca pasti bantah, boleh menjadi baris terakhir tanpa pertanyaan.',
         "Tulis untuk tombol suka, bukan kolom balasan: setiap baris harus membuat pekerja langsung mengangguk 'iya, bener'.",
         'Sisipkan post tanpa tag yang membandingkan nasib dua pekerja (gaji besar tapi menanggung keluarga vs gaji kecil untuk diri sendiri).',
         "Sebelum pertanyaan penutup, taruh satu kalimat gugatan, misalnya 'kalau emang gak cocok, kenapa gak dicoret dari tahap pertama?'.",
         'Pilih sasaran pendirian yang benar-benar dibela sebagian pembaca (pewawancara yang menanyakan layoff, kantor yang menunda posisi).']
UMUM = ['Tutup dengan satu pertanyaan pengalaman yang bisa dijawab semua orang, misalnya "berapa di tempat kalian".',
        'Saat bedah +2 jam, baca kenaikan views dari +1 ke +2 jam: naik >= 15% adalah tanda post sedang dibawa ke pembaca baru.']


def buku_baru():
    c = db.buka(':memory:')
    evaluasi.siapkan_kaizen(c, KINI, os.path.join(tempfile.mkdtemp(), 'p.json'))
    return c


def tambah(c, teks, sumber, status='dugaan'):
    c.execute("INSERT INTO kaizen (jenis, induk, teks, status, sumber, dibuat, diubah, riwayat) VALUES ('aturan', 'B', ?, ?, ?, 'a', 'a', '')",
              (teks, status, sumber))
    c.commit()


class UjiSaringSalin(unittest.TestCase):
    def test_pelajaran_dunia_kerja_tidak_disalin(self):
        for t in KERJA:
            self.assertTrue(jp.BUANG.search(t), t)

    def test_pelajaran_umum_tetap_disalin(self):
        for t in UMUM:
            self.assertIsNone(jp.BUANG.search(t), t)

    def test_saringan_loker_lama_tetap(self):
        self.assertTrue(jp.BUANG.search('Dalam seri loker, kalimat pertama langsung menyebut proses yang dialami pelamar'))


class UjiLepasYangTerlanjur(unittest.TestCase):
    def test_salinan_kerja_dilepas_dari_brief(self):
        c = buku_baru()
        for t in KERJA[:4] + UMUM:
            tambah(c, t, evaluasi.SUMBER_DARI_NICHO)
        tambah(c, 'Cerita kangen kerja sesudah resign dibuka dari benda di rumah.', 'evaluasi 14 Des')   # pelajaran Lily sendiri
        evaluasi.siapkan_kaizen(c, KINI)
        st = {r['teks']: r['status'] for r in c.execute('SELECT teks, status FROM kaizen')}
        for t in KERJA[:4]:
            self.assertEqual(st[t], 'dicatat', t)
        for t in UMUM:
            self.assertEqual(st[t], 'dugaan', t)
        self.assertEqual(st['Cerita kangen kerja sesudah resign dibuka dari benda di rumah.'], 'dugaan')
        brief = evaluasi.teks_buku(evaluasi.buku(c))
        self.assertNotIn('pekerja', brief)
        self.assertNotIn('soal kerja', brief)
        self.assertIn('berapa di tempat kalian', brief)

    def test_buku_nicho_tidak_tersentuh(self):
        c = buku_baru()
        tambah(c, KERJA[0], 'evaluasi 25 Nov', 'uji')         # pelajaran nicho sendiri tetap berlaku di nicho
        evaluasi.siapkan_kaizen(c, KINI)
        self.assertEqual(c.execute('SELECT status FROM kaizen WHERE teks = ?', (KERJA[0],)).fetchone()[0], 'uji')
        self.assertEqual(c.execute("SELECT status FROM kaizen WHERE teks LIKE 'Persona pekerja:%'").fetchone()[0], 'dugaan')

    def test_kunci_pemilik_tidak_disentuh(self):
        c = buku_baru()
        tambah(c, KERJA[1], evaluasi.SUMBER_DARI_NICHO)
        c.execute('UPDATE kaizen SET kunci = 1 WHERE teks = ?', (KERJA[1],)); c.commit()
        evaluasi.siapkan_kaizen(c, KINI)
        self.assertEqual(c.execute('SELECT status FROM kaizen WHERE teks = ?', (KERJA[1],)).fetchone()[0], 'dugaan')


if __name__ == '__main__':
    unittest.main()
