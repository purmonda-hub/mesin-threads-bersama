"""Kaizen 13 Des: pembuka kontras "X boleh/wajar, tapi Y jangan" disalin ke banyak draf sekaligus (10-13 Des: 29 draf, 0 lolos;
draf lain 13 dari 73). Satu per putaran tetap boleh, karena bentuknya pernah menang (9 Des, 1.800 views)."""
import json
import unittest

from alat import tulis
from tests.test_gembok_pemenang import POST

KONTRAS = (   # draf nyata slot 13:00, 13 Des (semua gugur)
    'Atasan nagih deadline itu wajar, nagih bukti orang beneran sakit di grup kantor itu enggak',
    'Ngajak patungan kado perpisahan atasan boleh, maksa staf baru nyumbang nominal rata jangan',
    'Menunda jadwal mulai kerja itu urusan kantor, tapi orang yang udah nolak tawaran lain jangan cuma disuruh sabar',
    'Kantor boleh mundurin tanggal masuk, tapi kandidat yang udah nolak tawaran lain jangan cuma disuruh nunggu',
    'Batalin hasil rekrutmen itu hak perusahaan, tapi nahan ijazah asli kandidat sejak sebelum hari pertama kerja itu kelewatan',
    'Ngecek rekam jejak pelamar itu wajar, tapi nyalahin karyawan karena cabang kantor lamanya bangkrut itu aneh',
    'Nanya status nikah ke pelamar perempuan mungkin masih dianggap basa-basi, nanya kapan mau hamil itu udah saringan',
    'Nanya alasan layoff ke pelamar boleh, nganggep itu salah dia jangan',   # post 9 Des, 1.800 views
)
BUKAN = (     # pembuka post akun sendiri yang bukan cetakan kontras
    'Pelamar yang udah dateng interview berhak dapet kabar ditolak, sesingkat apa pun',
    'Patungan kado nikahan temen kantor harusnya boleh ditolak tanpa dicap gak solid',
    'Gaji itu wajib ditulis di lowongan, bukan baru dibuka pas pelamar udah lolos semua tahap',
    'Hasil psikotes itu hak orang yang ngerjain, bukan rahasia dapur kantor',
    'Cuti yang udah di-approve atasan itu bukan pinjaman yang bisa ditarik seenaknya',
    'Temenku udah terlanjur pamit resign sama balikin laptop kantor lama gara-gara di tempat baru kontraknya udah beres',
    'Lulusan sarjana yang milih jualan buah gak perlu nanya "gak apa-apa kan" ke siapa-siapa',
    'Nasi kotak dari rapat kantor gak seharusnya dihitung sebagai pengganti uang makan harian',
)


class Penulis:
    def __init__(self, teks):
        self.teks = teks

    def tanya(self, sistem, pesan, keperluan=''):
        return {'teks': json.dumps([{'teks': t} for t in self.teks]), 'jalur': 'tiruan', 'model': 'm', 'detik': 0}


class UjiPembukaKontras(unittest.TestCase):
    def test_kenali_cetakan(self):
        for t in KONTRAS:
            self.assertTrue(tulis.pembuka_kontras(t + '\nRekan setimku izin setengah hari'), t)

    def test_bukan_cetakan(self):
        for t in BUKAN + tuple(x for _, x in POST):
            self.assertFalse(tulis.pembuka_kontras(t), t)

    def test_satu_per_putaran_post(self):
        lain = 'Undangannya jam 10, pelamar baru dipanggil masuk jam 1 siang'
        draf, _ = tulis.tulis_banyak([('a', Penulis(KONTRAS[:3])), ('b', Penulis([KONTRAS[3], lain]))], 's', 'p', 'post')
        self.assertEqual(sum(tulis.pembuka_kontras(d['teks']) for d in draf), 1)
        self.assertIn(lain, [d['teks'] for d in draf])
        self.assertEqual(len(draf), 2)

    def test_nimbrung_tidak_disentuh(self):
        draf, _ = tulis.tulis_banyak([('a', Penulis(KONTRAS[:3]))], 's', 'p', 'nimbrung')
        self.assertEqual(len(draf), 3)


if __name__ == '__main__':
    unittest.main()
