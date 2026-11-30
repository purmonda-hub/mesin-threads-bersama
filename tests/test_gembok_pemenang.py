"""GEMBOK PEMENANG (pemilik 26 Nov: "aku setuju pengaman dan gembok"). Dikunci dari sesi kaizen (`sesi_kaizen.TERLARANG`).

Post & balasan terbaik akun sendiri WAJIB tetap lolos semua saringan penulis sampai ke juri. 25 Nov aturan dari data pasar
(penutup tanya ditolak, pembuka "X sekarang" diistirahatkan) menolak bentuk dua post terbaik nicho, lalu kiriman jadi
"aneh dan cringe". Aturan baru yang menolak salah satu teks di bawah = tes gagal = tidak terpasang, dari kaizen maupun sesi
Claude. Mengubah daftar ini hanya atas perintah pemilik."""
import json
import re
import unittest

from alat import db, tulis


class OtakTiruan:                       # salinan sendiri (bukan impor dari tes lain yang boleh diubah kaizen)
    def __init__(self, teks, jalur='tiruan'):
        self.teks, self.jalur = teks, jalur

    def tanya(self, sistem, pesan, keperluan=''):
        return {'teks': self.teks(pesan) if callable(self.teks) else self.teks, 'jalur': self.jalur, 'model': 'm', 'detik': 0}


def juri_seragam(skor):
    def jawab(pesan):
        bagian = pesan.split('## Teks yang dinilai', 1)[1]
        return json.dumps([dict(skor, id=m.group(1)) for m in re.finditer(r'id: (t\d+) · ', bagian)])
    return jawab

POST = (
    (4200, 'proses rekrutmen sekarang ngeri. psikotes, interview hr, interview user, orang udah izin kerja buat dateng tiap tahap\n'
           'ujungnya ditolak pakai alasan yang dari awal udah ketulis jelas di cv\nkalau emang gak cocok, kenapa gak dicoret dari '
           'tahap pertama?\nalasan ditolak paling gak masuk akal yang pernah kalian terima apa?'),
    (851, 'Pelamar yang udah dateng interview berhak dapet kabar ditolak, sesingkat apa pun\nIzin setengah hari dari kantor, ojol 60 '
          'ribu pulang pergi, kemeja disetrika dari malem, terus dijanjiin "paling lambat jumat kami kabari ya"\nJumatnya sepi. Dua '
          'minggu kemudian lowongan yang sama muncul lagi, kali ini tulisannya URGENT\nNgetik "mohon maaf belum sesuai" itu cuma '
          'butuh 5 detik'),
    (751, 'tes kerja sekarang ngeri. dikasih studi kasus 3 hari, bela-belain ambil cuti buat presentasi di depan 3 user, biaya ongkos '
          'bolak-balik sendiri\nabis itu hrd ngabarin "maaf posisinya sudah diisi orang internal"\nkalau dari awal udah ada orangnya, '
          'kenapa masih buka lowongan?\nchat penolakan paling ngeselin yang pernah kalian dapet apa?'),
)
BALASAN = (
    (19900, 'hrd ngurusin bsu dari mana ceritanya, perasaan dari dulu adanya cuma pas jaman covid sama kenaikan bbm'),
    (14900, 'tiap hari kerja pake ai, satu catatan: dia suka nambahin angka pencapaian yang gak pernah ada, cek lagi soalnya itu '
            'yang ditanya pas interview'),
    (5700, 'fase paling berat itu yang di tengah, pas gengsi udah dibuang, udah bilang "kerja apa aja" ke semua orang, tapi tetap '
           'belum ada yang manggil'),
    (4806, 'semennya sih kebeli kak, yang bikin rumah tangga goyang itu pas tukangnya bilang "bu, kurang dua sak lagi"'),   # Lily
)
SKOR = {'peluang': 8, 'arousal': 7, 'cocok_konteks': 8, 'rt_lengkap': True, 'rt': 'utuh', 'pemicu_balasan': 7, 'tebak_ai': 2,
        'cringe': 1, 'aman_diakui': True, 'janji': 'marah_bareng', 'lingkup': 'umum', 'alasan': 'x', 'saran': 'y'}


def jalan(mode, teks, peta=lambda d: None):
    conn = db.buka(':memory:')
    penulis = [('tiruan', OtakTiruan(json.dumps([{'teks': t} for t in teks])))]
    panel = [('juri', OtakTiruan(juri_seragam(SKOR), jalur='juri'))]
    h = tulis.siklus(conn, 'gembok', 'sistem', lambda kritik: 'pesan', mode, peta, [], [], [], penulis, panel, 1)
    return {d['teks'] for d in h['lolos']}, [(d['teks'][:40], d.get('gagal')) for d in h['semua'] if not d.get('lolos')]


class GembokPemenang(unittest.TestCase):
    def test_post_terbaik_tetap_lolos(self):
        lolos, gugur = jalan('post', [t for _, t in POST])
        self.assertEqual(len(lolos), len(POST), 'aturan baru menolak post terbaik akun sendiri: %s' % gugur)

    def test_balasan_terbaik_tetap_lolos(self):
        lolos, gugur = jalan('nimbrung', [t for _, t in BALASAN], peta=lambda d: 'K1')
        self.assertEqual(len(lolos), len(BALASAN), 'aturan baru menolak balasan terbaik akun sendiri: %s' % gugur)

    def test_buku_pemenang_sampai_ke_brief_penulis(self):
        conn = db.buka(':memory:')
        for i, (v, t) in enumerate(POST + BALASAN):
            conn.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, ?, ?, '2026-11-20T10:00+07:00')",
                         (str(i), 'post' if i < len(POST) else 'nimbrung', t))
            conn.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES (?, '2026-11-26T10:00+07:00', ?, 'uji')", (str(i), v))
        b = tulis.pemenang_sendiri(conn)
        for v, _ in POST + BALASAN:
            self.assertIn('[%d views]' % v, b)
        tulis.PEMENANG = b
        try:
            self.assertIn('BUKTI AKUN INI SENDIRI', tulis.pesan_penulis(3, '13:00', [], []))
            self.assertIn('BUKTI AKUN INI SENDIRI', tulis.pesan_nimbrung(2, {'teks': 'ts', 'akun': 'a', 'url': 'u', 'umur_menit': 20, 'suka': 30, 'balasan': 5}, [], []))
        finally:
            tulis.PEMENANG = ''


if __name__ == '__main__':
    unittest.main()
