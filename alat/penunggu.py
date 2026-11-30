"""Mesin penunggu: rem untuk semua aksi Meta (Threads) saat ada tanda dibatasi atau dicurigai.

Arahan pemilik 7 Nov 2026: "kasih mesin penunggu jadi ketika muncul jangan langsung coba lagi terus menerus".
Batas keras handover §0.5 + aturan nobar (`BELUM LOGIN` -> berhenti): hambatan TIDAK diakali, hanya ditunggu.

Status:
- NORMAL          : aksi boleh.
- TAHAN           : 429 / "coba lagi nanti" / gagal muat berulang. Tunggu 1 jam -> SATU cek ringan; gagal -> 6 jam ->
                    gagal -> 24 jam -> gagal -> MATI. Cek berhasil -> NORMAL.
- TUNGGU_PEMILIK  : halaman login, checkpoint, CAPTCHA, "aktivitas mencurigakan". Tidak ada cek otomatis; hanya
                    `lanjut` dari pemilik (setelah ia menyelesaikannya sendiri lewat noVNC).
- MATI            : TAHAN gagal 3x berturut-turut. Hanya `lanjut` dari pemilik.
Kabar dikirim HANYA saat status berubah. Keadaan disimpan di tabel `keadaan` (bertahan saat mesin mulai ulang),
riwayat di tabel `kejadian`.

  python -m alat.penunggu status
  python -m alat.penunggu lanjut
"""
import argparse
import json
import re
import time

from alat import db, waktu

NORMAL, TAHAN, TUNGGU_PEMILIK, MATI = 'NORMAL', 'TAHAN', 'TUNGGU_PEMILIK', 'MATI'
JEDA_TAHAN = (3600, 6 * 3600, 24 * 3600)   # detik; panjangnya = jumlah kesempatan sebelum MATI
GAGAL_MUAT_JADI_TAHAN = 2
KUNCI = 'penunggu'

# sinyal dari halaman/HTTP -> golongan
# Positif palsu 8 Nov 14.49: kata "event/challenge" di isi post orang (hasil pencarian) cocok dengan '/challenge'.
# Kini tanda berbentuk ALAMAT hanya dicocokkan ke path URL; tanda berbentuk TEKS hanya bila halaman tidak berisi post
# (halaman checkpoint/login Meta tidak pernah menampilkan feed).
POLA_PEMILIK_URL = re.compile(r'checkpoint|/challenge|/accounts/login|/login\b', re.I)
POLA_PEMILIK_TEKS = re.compile(
    r'captcha|recaptcha|confirm (it\'s|that it\'s) you|konfirmasi (bahwa )?(ini )?(anda|kamu)|'
    r'verifikasi (akun|identitas)|suspicious|mencurigakan|automated behavior|perilaku otomatis|'
    r'log ?in to (threads|instagram)|masuk ke (threads|instagram)', re.I)
POLA_PEMILIK = POLA_PEMILIK_TEKS          # nama lama (kompatibilitas)
# 429 di teks hanya dihitung bila berlabel (error/HTTP/kode). Angka 429 polos = jumlah like/balasan post orang:
# positif palsu 8 Nov 08.38 (panen lab "spill shopee", pemicu "1 / 2 429 103 45 531"). HTTP 429 asli tertangkap dari kode_http.
POLA_BATAS = re.compile(            # pembatasan nyata dari Meta -> langsung TAHAN
    r'\b(?:error|http|kode|galat|status)\s*:?\s*429\b|\b429\s*(?:error|too many)|too many requests|rate.?limit|'
    r'terlalu banyak permintaan|'
    r'we limit how often|kami membatasi seberapa sering', re.I)
POLA_GAGAL = re.compile(            # galat muat umum (mis. feed gagal dimuat) -> dihitung 'muat_gagal' (2x -> TAHAN)
    r'something went wrong|try again later|coba lagi nanti|terjadi (suatu )?kesalahan|ada yang salah', re.I)
# Bukti 7 Nov: halaman Threads belum-login dari VPS memuat "Something went wrong, please try again later. Retry"
# di belakang jendela login -> dulu terbaca sebagai pembatasan (positif palsu).
# Galat LOKAL = skrip gagal menyambung ke Chrome mesin sendiri (CDP 127.0.0.1), belum menyentuh Threads sama sekali.
# 9 Nov: 2x `connectOverCDP: Timeout 15000ms` di Chrome lab dihitung 'muat_gagal' -> TAHAN "Threads membatasi" selama
# 21 jam, padahal Threads tidak pernah dihubungi. Galat lokal TIDAK dilaporkan ke penunggu; jalan itu saja yang batal.
# 27 Nov 06.26: pembaruan otomatis Ubuntu (apt-daily-upgrade) memperbarui Chrome, Chrome mesin menutup & menyala ulang 2x; bacaan yang
# sedang jalan gagal "Target page, context or browser has been closed" -> 2x muat_gagal -> TAHAN 1 jam, padahal Threads tak pernah menolak.
POLA_LOKAL = re.compile(r'connectOverCDP|ECONNREFUSED|retrieving websocket url|ws://127\.0\.0\.1|ws://localhost|'
                        r'Target page, context or browser has been closed|Browser has been closed|Target closed', re.I)


def galat_lokal(teks):
    """True bila galat berasal dari sambungan ke Chrome mesin sendiri (bukan dari Threads)."""
    return bool(POLA_LOKAL.search(teks or ''))


def golongkan(teks='', url='', kode_http=None, ada_konten=False):
    """Petakan apa yang dilihat browser ke sinyal: 'pemilik' | 'batas' | 'muat_gagal' | 'ok'."""
    return golongkan_bukti(teks, url, kode_http, ada_konten)[0]


def golongkan_bukti(teks='', url='', kode_http=None, ada_konten=False):
    """Seperti `golongkan`, plus potongan teks yang memicu (untuk log kejadian; positif palsu bisa ditelusuri).
    `ada_konten` = halaman memuat post (feed/profil/pencarian) -> tanda pemilik berbentuk teks tidak dipakai."""
    from urllib.parse import urlparse
    gabung = '%s %s' % (url or '', teks or '')
    if kode_http == 429:
        return 'batas', 'HTTP 429'
    jalur = urlparse(url or '').path
    if POLA_PEMILIK_URL.search(jalur):
        return 'pemilik', 'alamat ' + jalur
    pola_daftar = (('batas', POLA_BATAS), ('muat_gagal', POLA_GAGAL))
    if not ada_konten:
        pola_daftar = (('pemilik', POLA_PEMILIK_TEKS),) + pola_daftar
    for sinyal, pola in pola_daftar:
        m = pola.search(gabung)
        if m:
            return sinyal, gabung[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')
    return 'ok', ''


class Penunggu:
    def __init__(self, conn, jam=time.time, kabar=None):
        self.conn, self.jam, self.kabar = conn, jam, kabar
        b = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI,)).fetchone()
        self.k = json.loads(b['nilai']) if b else {'status': NORMAL, 'ke': 0, 'sampai': 0, 'cek': False,
                                                   'gagal_muat': 0, 'alasan': ''}

    # ---- pertanyaan ----
    @property
    def status(self):
        return self.k['status']

    def boleh_aksi(self):
        """Boleh menjalankan aksi Meta biasa (post, baca, balas)? -> (bool, alasan)."""
        if self.status == NORMAL:
            return True, ''
        if self.status == TAHAN:
            sisa = max(0, int(self.k['sampai'] - self.jam()))
            return False, 'TAHAN (%s), cek berikutnya %d mnt lagi' % (self.k['alasan'], sisa // 60)
        return False, '%s (%s)' % (self.status, self.k['alasan'])

    def boleh_cek(self):
        """Saatnya SATU cek ringan (hanya di TAHAN, sesudah jeda, dan belum ada cek berjalan)?"""
        return self.status == TAHAN and self.jam() >= self.k['sampai'] and not self.k['cek']

    def mulai_cek(self):
        if not self.boleh_cek():
            raise RuntimeError('belum boleh cek: ' + self.boleh_aksi()[1])
        self.k['cek'] = True
        self._simpan()

    def gerbang(self, cek=None):
        """`boleh_aksi()` + pemulihan TAHAN. -> (bool, alasan).

        Bila TAHAN sudah melewati jedanya, jalankan SATU cek ringan: `cek()` -> (sinyal, detail) dengan sinyal
        'ok' | 'batas' | 'muat_gagal' | 'pemilik' | 'lokal'. 'ok' -> NORMAL; gagal -> jeda berikutnya (6 jam, 24 jam,
        MATI); 'lokal' (Chrome mesin tak tersambung) -> cek dianggap belum terjadi, dicoba lagi di jalan berikutnya.
        Sebelum 10 Nov tidak ada yang memanggil cek ini, jadi TAHAN tidak pernah pulih tanpa `lanjut` pemilik."""
        if cek and self.boleh_cek():
            self.mulai_cek()
            try:
                sinyal, detail = cek()
            except Exception as e:                       # cek tidak boleh menjatuhkan mesin; dihitung galat lokal
                sinyal, detail = 'lokal', 'cek ringan galat: %s' % str(e)[:200]
            if sinyal == 'lokal':
                self.k['cek'] = False
                self._simpan()
                self._catat('cek_lokal', self.status, detail)
            else:
                self.lapor(sinyal, 'cek ringan: %s' % (detail or sinyal))
        return self.boleh_aksi()

    # ---- laporan dari pelaku aksi ----
    def lapor(self, sinyal, detail=''):
        """sinyal: 'ok' | 'batas' | 'muat_gagal' | 'pemilik' (lihat `golongkan`)."""
        s = self.status
        if s == MATI:
            return self._catat('lapor_saat_mati', sinyal, detail)
        if sinyal == 'pemilik':
            return self._ganti(TUNGGU_PEMILIK, detail or 'perlu tindakan pemilik')
        if s == TUNGGU_PEMILIK:
            return self._catat('lapor_saat_tunggu', sinyal, detail)
        if sinyal == 'muat_gagal':
            self.k['gagal_muat'] += 1
            sedang_cek = s == TAHAN and self.k['cek']      # cek ringan cuma sekali: gagal muat = cek gagal
            if self.k['gagal_muat'] < GAGAL_MUAT_JADI_TAHAN and not sedang_cek:
                return self._simpan()
            sinyal, detail = 'batas', detail or 'halaman gagal dimuat %dx' % self.k['gagal_muat']
        if sinyal == 'batas':
            if s == TAHAN and not self.k['cek']:
                return self._catat('lapor_saat_tahan', sinyal, detail)   # aksi lain bocor; abaikan, jangan eskalasi
            ke = self.k['ke'] + 1 if s == TAHAN else 1
            if ke > len(JEDA_TAHAN):
                return self._ganti(MATI, 'TAHAN gagal %dx berturut-turut (%s)' % (len(JEDA_TAHAN), detail))
            self.k.update(ke=ke, sampai=self.jam() + JEDA_TAHAN[ke - 1], cek=False, gagal_muat=0)
            return self._ganti(TAHAN, detail or 'dibatasi', paksa=True)
        # sinyal 'ok'
        self.k['gagal_muat'] = 0
        if s == TAHAN and self.k['cek']:
            return self._ganti(NORMAL, 'cek ringan berhasil')
        return self._simpan()

    def lanjut(self, oleh='pemilik'):
        """Hanya dari pemilik (perintah/kabar 'lanjut'). Mengembalikan ke NORMAL."""
        self.k.update(ke=0, sampai=0, cek=False, gagal_muat=0)
        return self._ganti(NORMAL, 'lanjut oleh ' + oleh, paksa=True)

    # ---- dalaman ----
    def _ganti(self, status, alasan, paksa=False):
        berubah = status != self.status
        self.k['status'], self.k['alasan'] = status, alasan
        if status != TAHAN:
            self.k['cek'] = False
        self._simpan()
        if berubah or paksa:
            self._catat('status', status, alasan)
        if berubah and self.kabar:
            self.kabar(self.pesan())
        return status

    def pesan(self):
        s = self.status
        if s == NORMAL:
            return '🟢 mesin nicho jalan lagi (%s)' % self.k['alasan']
        if s == TAHAN:
            return '🟡 Threads membatasi (%s). Semua aksi berhenti; cek sekali lagi %s WIB.' % (
                self.k['alasan'], waktu.iso(waktu.dt.datetime.fromtimestamp(self.k['sampai'], waktu.WIB))[11:16])
        if s == TUNGGU_PEMILIK:
            return ('🔴 Threads minta tindakanmu (%s). Mesin berhenti total. Selesaikan lewat noVNC, '
                    'lalu balas "lanjut".' % self.k['alasan'])
        return '⛔ mesin nicho MATI: %s. Balas "lanjut" bila sudah aman, atau kita pindah ke PC rumah.' % self.k['alasan']

    def _simpan(self):
        self.conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) '
                          'ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai', (KUNCI, json.dumps(self.k)))
        self.conn.commit()
        return self.status

    def _catat(self, jenis, status, detail):
        self.conn.execute('INSERT INTO kejadian (waktu, jenis, status, detail) VALUES (?, ?, ?, ?)',
                          (waktu.iso(waktu.sekarang()), 'penunggu:' + jenis if jenis != 'status' else 'penunggu',
                           status, (detail or '')[:500]))
        self.conn.commit()
        return self.status


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.penunggu', description='status / lanjut mesin penunggu')
    ap.add_argument('perintah', choices=('status', 'lanjut'))
    arg = ap.parse_args(argv)
    p = Penunggu(db.buka())
    if arg.perintah == 'lanjut':
        p.lanjut()
    boleh, alasan = p.boleh_aksi()
    print(p.status, '-', 'aksi boleh' if boleh else alasan)


if __name__ == '__main__':
    main()
