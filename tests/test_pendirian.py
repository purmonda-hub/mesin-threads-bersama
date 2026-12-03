"""Kaizen 3 Des: saat skor seri, post nicho yang dibuka PENDIRIAN didahulukan atas post yang dibuka adegan.
Post nicho 13 Nov-3 Des: dibuka pendirian median 191 views (n 12), dibuka adegan 97 (n 17). Kasus nyata di bawah dari tabel usulan."""
import unittest

from alat import db, usulan

PENDIRIAN = [
    'Pelamar yang udah dateng interview berhak dapet kabar ditolak, sesingkat apa pun\nIzin setengah hari',
    'Gaji itu wajib ditulis di lowongan, bukan baru dibuka pas pelamar udah lolos semua tahap',
    'Kalau undangan tes bisa dikirim jam 11 malam, kabar hasilnya juga bisa',
    'proses rekrutmen sekarang ngeri. psikotes, interview hr, interview user',
    'Membatalkan jadwal interview pas tamunya udah duduk di lobi itu lebih kasar daripada nolak lamaran',
    'Lembur yang disuruh atasan tapi formnya gak di-approve itu kerja gratis, jangan dibungkus',
]
ADEGAN = [
    'Senin terakhir November, saldo tinggal 47 ribu\nPadahal ada 380 ribu',
    'Jual hp lama ke konter buat nutup cicilan bulan ini, ditawar 650 ribu',
    'Agustus kemarin kerjaan rekan yang resign dilimpahin ke aku, katanya cuma sampai ada pengganti',
    'Rapat sore tadi atasanku ngelempar tiga tiket ke mejaku sambil bilang "kamu pegang dulu ya, jangan protes"',
    'Dulu sebelum keterima di kantor sekarang, aku pernah lolos sampai tahap akhir',
    'Keterangannya cuma tiga huruf: TMS\nAda yang harusnya lolos',          # pendirian di baris 2 tidak dihitung
]


def o(teks, peluang=7, arousal=8, jangkar=0):
    return {'teks': teks, 'peluang': peluang, 'arousal': arousal, 'jangkar': jangkar, 'janji': 'marah_bareng'}


class UjiPendirian(unittest.TestCase):
    def setUp(self):
        self.c = db.buka(':memory:')

    def test_pengenal(self):
        for t in PENDIRIAN:
            self.assertTrue(usulan.berpendirian(t), t)
        for t in ADEGAN:
            self.assertFalse(usulan.berpendirian(t), t)

    def test_seri_pendirian_menang_3des_siang(self):
        # usulan 234: adegan "Agustus" & pendirian "Lembur" sama-sama 7/8/jangkar 3; yang terkirim adegan (65 views)
        opsi = [o(ADEGAN[2], jangkar=3), o(PENDIRIAN[5], jangkar=3)]
        self.assertEqual(usulan.rekomendasi(self.c, opsi, jenis='post')[0], 2)

    def test_pendirian_imbangi_jangkar_3des_malam(self):
        # usulan 239: pendirian 7/8/jangkar 0 vs adegan "Rapat" 7/8/jangkar 3; yang terkirim adegan (31 views)
        opsi = [o(PENDIRIAN[4]), o(ADEGAN[3], jangkar=3)]
        self.assertEqual(usulan.rekomendasi(self.c, opsi, jenis='post')[0], 1)

    def test_bonus_tidak_memilih_draf_ragu(self):
        # usulan 228: adegan 7+7 vs pendirian 6+8. Pendirian peluang 6 akan ditahan ragu_post -> slot kosong; jangan dipilih
        opsi = [o(PENDIRIAN[1], peluang=6, arousal=8), o(ADEGAN[1], peluang=7, arousal=7)]
        n = usulan.rekomendasi(self.c, opsi, jenis='post')[0]
        self.assertEqual(n, 2)
        self.assertEqual(usulan.pilihan_diam(opsi, n, 'post'), 2)

    def test_skor_lebih_tinggi_tetap_menang(self):
        opsi = [o(PENDIRIAN[0], peluang=7, arousal=7), o(ADEGAN[4], peluang=8, arousal=8)]
        self.assertEqual(usulan.rekomendasi(self.c, opsi, jenis='post')[0], 2)

    def test_nimbrung_tidak_berubah(self):
        opsi = [o(ADEGAN[2]), o(PENDIRIAN[5])]
        self.assertEqual(usulan.rekomendasi(self.c, opsi, jenis='nimbrung')[0], 1)


if __name__ == '__main__':
    unittest.main()
