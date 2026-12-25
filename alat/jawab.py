"""Jawab balasan orang di kiriman nicho (pemilik 18 Nov: "ya buat balas otomatis", "jangan semua komen dibalas, nalar
dulu urgensi balasannya").

Sebelum 18 Nov mesin nicho tidak pernah menjawab: 33 dari 92 kiriman sejak 8 Nov dibalas orang (40 balasan), 0 dijawab.

Alur (dipanggil dari `otomat.pantau`, paling cepat tiap `tiap_menit`):
1. kiriman sendiri (post & nimbrung, <= `kiriman_jam`) yang tercatat punya balasan orang -> buka maks `halaman_per_jalan`;
2. balasan orang yang muncul SESUDAH kiriman kita di halaman itu, <= `balasan_umur_jam`, belum pernah dinilai;
3. saringan kode: kosong/emoji/<= 2 kata tanpa tanya = lewat; tanya "AI/bot/admin" = TIDAK dijawab, dikabarkan ke pemilik;
   utas terlarang (bunuh diri, kekerasan seksual, pengafiran) dan politik/aksi = lewat;
4. model menilai URGENSI tiap balasan (0-3) dan menulis jawaban hanya untuk 2-3 (prompt/jawab.md);
5. pemeriksa fakta/kanon + aturan teks; yang lolos dikirim dari urgensi tertinggi, maks `per_hari`, jeda `jeda_menit`.
Semua penilaian tercatat di tabel `jawab` (yang dijawab maupun yang dilewati, beserta alasannya).

  python -m alat.jawab daftar          penilaian terakhir
"""
import argparse
import json
import os
import re

from alat import AKAR, kabar, kanon, kirim, rasa, tulis, waktu
from alat.baca import Berhenti, baca
from alat.otak import OtakGagal, ambil_json, buat_otak, pencatat_biaya
from alat.rapi import beri_tanda_tanya

JALUR_PROMPT = os.path.join(AKAR, 'prompt', 'jawab.md')
BAWAAN = {'aktif': True, 'per_hari': 5, 'jeda_menit': 20, 'tiap_menit': 30, 'kiriman_jam': 72, 'balasan_umur_jam': 24,
          'halaman_per_jalan': 3, 'urgensi_min': 2, 'kirim_per_jalan': 2}
KUNCI = 'jawab_terakhir'
POLA_TANYA_AI = re.compile(r'\b(?:bot|ai|robot|chatgpt|gpt|admin|otomatis|mesin)\b', re.I)     # kata kasar; dipakai lab
# 17 Des (pemilik "ada false flag mengira bertanya soal AI padahal ga ada"): 2 dari 2 tanda 11-17 Des palsu, dipicu "admin nya yg
# ga paham" (admin perusahaan) dan "otomatis BPJS jg" (otomatis = dengan sendirinya). Kini kata AI harus DITUJUKAN ke penulis/akun.
_SAPA = r'(?:kamu|km|kmu|lu|lo|loe|elo|elu|kak|ka|mas|mbak|mba|bang|bro|sis|akun ini|akunmu|ini|yg nulis|yang nulis|nulisnya|tulisannya|postinganmu)'
_AI = r'(?:bot|ai|a\.i\.?|robot|chatgpt|chat gpt|gpt|claude|gemini)'
POLA_AI_TUJU = re.compile(r'\b%s\b[^.!?\n]{0,20}\b%s\b|\b(?:pake|pakai|pakek|dibantu|bikinan|buatan|ditulis(?:in)?|nulis pake|digenerate|generate)\s+(?:sama\s+|pake\s+)?%s\b'
                          r'|\b%s\s*(?:ya|yah|kah|bukan|bkn|beneran|kan)\b\s*\??|\b(?:mimin|admin)(?:nya)?\s+(?:akun|threads)\b|\b(?:kamu|km|kak|mas|bang)\s+(?:admin|mimin)\b'
                          r'|\bbeneran manusia\b|\bmanusia (?:bukan|apa)\b' % (_SAPA, _AI, _AI, _AI), re.I)


def tanya_ai(teks):
    """Balasan yang menanyakan apakah penulis/akun ini AI/bot/admin. Kata AI di topik lain (admin perusahaan, "otomatis") tidak dihitung."""
    t = (teks or '').lower()
    return bool(POLA_AI_TUJU.search(t) and (POLA_TANYA.search(t) or re.search(r'\b(?:ya|kah|bukan|kan)\b', t)))
POLA_TANYA = re.compile(r'\?|\b(?:apa|gimana|kenapa|kok|mana|berapa|siapa|kapan|beneran|serius)\b', re.I)

SKEMA = """
CREATE TABLE IF NOT EXISTS jawab (
    balasan_url  TEXT PRIMARY KEY,         -- balasan orang yang dinilai
    kiriman_id   TEXT,                     -- kiriman kita yang dibalas orang itu
    akun         TEXT,
    teks         TEXT,
    dinilai      TEXT NOT NULL,
    urgensi      INTEGER,
    keputusan    TEXT NOT NULL,            -- terkirim | lewat | ditolak | gagal | tanya_ai | tunda
    alasan       TEXT,
    jawaban      TEXT,
    post_id      TEXT                      -- id kiriman jawaban kita (tabel post) bila terkirim
);
"""


def siapkan(conn):
    conn.executescript(SKEMA)


def aturan(jadwal=None):
    j = jadwal if jadwal is not None else kirim.muat_jadwal()
    return dict(BAWAAN, **{k: v for k, v in (j.get('jawab') or {}).items() if not k.startswith('_')})


def _keadaan(conn, nilai=...):
    r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (KUNCI,)).fetchone()
    if nilai is ...:
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (KUNCI, json.dumps(nilai)))
    conn.commit()


def calon_kiriman(conn, sekarang, a):
    """Kiriman sendiri yang tercatat punya balasan orang, terbaru dulu."""
    from alat import catat
    keluar = []
    for p in conn.execute("SELECT * FROM post WHERE jenis IN ('post', 'nimbrung') AND status = 'tayang' AND url IS NOT NULL "
                          "AND url != '' AND terbit IS NOT NULL ORDER BY terbit DESC"):
        if (sekarang - waktu.urai(p['terbit'])).total_seconds() > a['kiriman_jam'] * 3600:
            continue
        ang = catat.angka_terakhir(conn, p['id'])
        if (ang.get('balasan_orang') if ang.get('balasan_orang') is not None else ang.get('balasan') or 0) > 0:
            keluar.append(p)
    return keluar[:a['halaman_per_jalan']]


POLA_TAWAR = re.compile(r'\b(alamat(?:mu|nya)?|no ?rek|rekening|kirim(?:in)? (?:hadiah|paket|uang)|mau (?:ngasih|kasih) (?:hadiah|uang|barang)|endorse)\b', re.I)
# 25 Des: post cerita admin gudang (454 rb views) memancing orang yang sungguh menawarkan kerja untuk tokoh ceritanya, dan mesin menjawab
# seolah orangnya bisa dihubungi. Tawaran kerja/bantuan nyata -> pemilik, bukan mesin.
POLA_TAWAR_KERJA = re.compile(
    r'\b(?:saya|sy|aku|gw|gue|kami|kita|kantorku) (?:lagi )?ada (?:loker|lowongan)\b|\bada (?:loker|lowongan)(?: (?:nih|nii+|ni|kak|ka|buat|untuk|dengan|posisi|di)\b)|\b(?:kita|kami|kantor\w*|tempat\w*)(?: \w+)? (?:lagi|sedang) (?:butuh|nyari|cari|buka)\b'
    r'|\bsiapa ?(?:tau|tahu) (?:temen|teman|dia|orangnya|masnya|mbaknya|adek|adik)\w*(?: \w+){0,2} (?:butuh|mau|minat|berminat|cocok)\b'
    r'|\b(?:suruh|minta|boleh)(?: \w+){0,3} (?:kirim|krim) (?:cv|lamaran)\b|\b(?:temen|teman|dia|orang)(?:nya|mu| kamu| km)? (?:mau|minat) (?:kerja|gabung|join) (?:di|sama)\b', re.I)


def _kata(teks):
    return re.findall(r'[a-zA-Z0-9]+', teks or '')


def saring(b, teks_kiriman):
    """-> (keputusan, alasan) untuk balasan yang tidak perlu ke model, atau None (dinilai model)."""
    t = (b.get('teks') or '').strip()
    if not _kata(t):
        return 'lewat', 'kosong/emoji'
    if tanya_ai(t):
        return 'tanya_ai', 'menanyakan AI/bot/admin: tidak dijawab mesin (keputusan pemilik)'
    if len(_kata(t)) <= 2 and '?' not in t:
        return 'lewat', 'terlalu pendek, tidak mengajak bicara'
    if not tulis.aman_dinimbrungi(t + ' ' + (teks_kiriman or '')):
        return 'lewat', 'topik yang tidak dijawab mesin (bunuh diri / kekerasan seksual / pengafiran)'
    if POLA_TAWAR.search(t):
        return 'tanya_ai', 'tawaran barang/uang/alamat: tidak dijawab mesin, pemilik yang memutuskan (handover 24 Nov temuan 270)'
    if POLA_TAWAR_KERJA.search(t):
        return 'tanya_ai', 'tawaran kerja/bantuan untuk orang di cerita: tidak dijawab mesin, pemilik yang memutuskan'
    if tulis.bertema_politik(t):
        return 'lewat', 'politik/aksi/pejabat: tidak dijawab mesin'
    return None


def sistem_jawab(profil=None, data_kanon=None):
    profil = profil or tulis.muat_profil()
    with open(JALUR_PROMPT, encoding='utf-8') as f:
        tpl = f.read()
    return tpl.format(akun=profil['akun'], niche=profil['niche'], pembaca=profil['pembaca'], suara=profil['suara'],
                      kata_ganti=profil['kata_ganti'],
                      kanon=kanon.teks(data_kanon if data_kanon is not None else kanon.muat()))


def _catat(conn, b, kiriman_id, sekarang, keputusan, alasan, urgensi=None, jawaban=None, post_id=None):
    conn.execute('INSERT INTO jawab (balasan_url, kiriman_id, akun, teks, dinilai, urgensi, keputusan, alasan, jawaban, post_id) '
                 'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(balasan_url) DO UPDATE SET dinilai = excluded.dinilai, '
                 'urgensi = excluded.urgensi, keputusan = excluded.keputusan, alasan = excluded.alasan, '
                 'jawaban = excluded.jawaban, post_id = excluded.post_id',
                 (b['url'], kiriman_id, b.get('akun'), (b.get('teks') or '')[:500], waktu.iso(sekarang), urgensi, keputusan,
                  (alasan or '')[:300], jawaban, post_id))
    conn.commit()


def nilai(otak, kiriman, daftar, selera=None):
    """Model menilai urgensi + menulis jawaban. -> {id: {'urgensi', 'alasan', 'balas', 'teks', 'tanya_ai'}}"""
    pesan = {'kiriman_akun_ini': {'jenis': 'post utama' if kiriman['jenis'] == 'post' else 'komentar di post orang',
                                  'teks': kiriman['teks'], 'post_orang_yang_dikomentari': kiriman['target_teks']},
             'balasan_orang': [{'id': i, 'teks': b['teks'], 'suka': (b.get('angka') or {}).get('Like') or '0'}
                               for i, b in daftar.items()]}
    if selera:                                    # 28 Nov: jawaban yang dinilai pemilik cringe/aneh/oke (alat/rasa.py)
        pesan['selera_pemilik'] = selera
    h = otak.tanya(sistem_jawab(), json.dumps(pesan, ensure_ascii=False, indent=1), keperluan='jawab')
    data = ambil_json(h['teks'])
    keluar = {}
    for x in data if isinstance(data, list) else []:
        if not isinstance(x, dict) or x.get('id') not in daftar:
            continue
        try:
            u = max(0, min(3, int(x.get('urgensi'))))
        except (TypeError, ValueError):
            u = 0
        keluar[x['id']] = {'urgensi': u, 'alasan': str(x.get('alasan') or '')[:200], 'balas': x.get('balas') is True,
                           'tanya_ai': x.get('tanya_ai') is True, 'teks': beri_tanda_tanya(str(x.get('teks') or '').strip())}
    return keluar


def periksa_teks(teks, lama):
    ok, alasan = kirim.teks_sah(teks)
    if not ok:
        return alasan
    if tulis.mengulang(teks, lama):
        return 'mengulang isi kiriman lama'
    if tulis.bertema_politik(teks):
        return 'jawaban bertema politik/aksi'
    return None


def jalan(conn, sekarang=None, jadwal=None, otak=None, pemeriksa=None, baca_fn=baca, kirim_fn=kirim.kirim,
          kabar_fn=None, paksa=False):
    """Satu putaran. -> ringkasan dict."""
    siapkan(conn)
    sekarang = sekarang or waktu.sekarang()
    j = jadwal if jadwal is not None else kirim.muat_jadwal()
    a = aturan(j)
    kabar_fn = kabar_fn or (lambda t, **k: kabar.kabarkan(conn, t, **k))
    if not a['aktif']:
        return {'status': 'mati'}
    if kabar.dijeda(conn):
        return {'status': 'ditahan', 'alasan': 'dijeda pemilik lewat WA'}
    t = _keadaan(conn)
    if not paksa and t and (sekarang - waktu.urai(t)).total_seconds() < a['tiap_menit'] * 60:
        return {'status': 'lewat', 'alasan': 'belum %d menit sejak putaran terakhir' % a['tiap_menit']}
    ok, alasan = kirim.boleh_kirim(conn, 'balasan', sekarang, jadwal=j)
    if not ok:
        return {'status': 'ditahan', 'alasan': alasan}
    calon = calon_kiriman(conn, sekarang, a)
    _keadaan(conn, waktu.iso(sekarang))
    if not calon:
        return {'status': 'kosong', 'alasan': 'tidak ada kiriman <= %d jam yang dibalas orang' % a['kiriman_jam']}
    akun = tulis.muat_profil()['akun'].lstrip('@')
    h = baca_fn(conn, 'post', *[p['url'] for p in calon])
    per_url = {x.get('url'): x for x in h.get('post') or []}
    sudah = {r['balasan_url'] for r in conn.execute('SELECT balasan_url FROM jawab')}
    lama = tulis.kiriman_lama(conn, sekarang=sekarang)
    otak = otak or buat_otak('penulis', catat=pencatat_biaya(conn))
    siap, lap = [], {'dibaca': len(calon), 'dinilai': 0, 'lewat': 0, 'tanya_ai': 0}
    for p in calon:
        x = per_url.get(p['url'])
        if not x or not x.get('utama_cocok'):
            continue
        terbit_kita = waktu.urai(p['terbit'])
        daftar = {}
        for b in x.get('balasan') or []:
            if not b.get('setelah_utama') or not b.get('url') or (b.get('akun') or '').lstrip('@') == akun:
                continue
            b = dict(b, url=kirim_url(b['url']))
            if b['url'] in sudah or not b.get('terbit'):
                continue
            tb = waktu.urai(b['terbit'])
            if tb < terbit_kita or (sekarang - tb).total_seconds() > a['balasan_umur_jam'] * 3600:
                continue
            s = saring(b, p['teks'])
            if s:
                _catat(conn, b, p['id'], sekarang, s[0], s[1])
                lap['tanya_ai' if s[0] == 'tanya_ai' else 'lewat'] += 1
                if s[0] == 'tanya_ai':
                    kabar_fn('nicho.thori: %s di balasan (tidak dijawab mesin, keputusan di kamu)\n"%s"\n%s\nbalasan untuk post kita: "%s"' % (
                        'ada yang menawarkan kerja/bantuan untuk orang di cerita' if s[1].startswith('tawaran kerja') else
                        'ada yang menawarkan barang/uang atau minta alamat' if s[1].startswith('tawaran') else 'ada yang menanyakan AI/bot',
                        (b.get('teks') or '')[:200], b['url'], (p['teks'] or '')[:80].replace('\n', ' / ')), kunci='jawab-ai:' + b['url'])
                continue
            daftar['b%d' % (len(daftar) + 1)] = b
        if not daftar:
            continue
        try:
            hasil = nilai(otak, p, daftar, rasa.untuk_pesan(conn, 'jawab'))
        except (OtakGagal, ValueError) as e:
            lap['galat'] = str(e)[:160]
            continue
        lap['dinilai'] += len(daftar)
        for i, b in daftar.items():
            r = hasil.get(i)
            if not r:
                _catat(conn, b, p['id'], sekarang, 'tunda', 'tidak dinilai model')
                continue
            if r['tanya_ai']:
                _catat(conn, b, p['id'], sekarang, 'tanya_ai', r['alasan'], r['urgensi'])
                kabar_fn('nicho.thori: ada yang menanyakan AI/bot di balasan (tidak dijawab mesin, keputusan di kamu)\n'
                         '"%s"\n%s\nbalasan untuk post kita: "%s"' % ((b.get('teks') or '')[:200], b['url'], (p['teks'] or '')[:80].replace('\n', ' / ')), kunci='jawab-ai:' + b['url'])
                lap['tanya_ai'] += 1
            elif not r['balas'] or r['urgensi'] < a['urgensi_min'] or not r['teks']:
                _catat(conn, b, p['id'], sekarang, 'lewat', 'urgensi %d: %s' % (r['urgensi'], r['alasan']), r['urgensi'])
                lap['lewat'] += 1
            else:
                siap.append((r['urgensi'], int(re.sub(r'\D', '', str((b.get('angka') or {}).get('Like') or '0')) or 0), b, p, r))
    siap.sort(key=lambda z: (-z[0], -z[1]))
    # pemeriksa fakta/kanon (sama dengan post & nimbrung): gagal memeriksa = tidak ada yang dikirim putaran ini
    if siap:
        pemeriksa = pemeriksa or tulis.pemeriksa_bawaan(conn)
        draf = [{'teks': r['teks'], 'konteks': 'K%d' % n} for n, (_, _, b, p, r) in enumerate(siap, 1)]
        konteks = [{'id': 'K%d' % n, 'teks': 'kiriman akun: %s\nbalasan orang: %s' % (p['teks'], b.get('teks'))}
                   for n, (_, _, b, p, r) in enumerate(siap, 1)]
        try:
            bentrok = kanon.cek(pemeriksa, kanon.muat(), draf, konteks, riwayat=lama[:25])
        except (OtakGagal, ValueError) as e:
            for _, _, b, p, r in siap:
                _catat(conn, b, p['id'], sekarang, 'tunda', 'pemeriksa gagal: %s' % str(e)[:120], r['urgensi'], r['teks'])
            return dict(lap, status='tunda', alasan='pemeriksa fakta gagal')
    else:
        bentrok = {}
    terkirim = []
    for n, (u, _, b, p, r) in enumerate(siap):
        salah = bentrok.get(n) or periksa_teks(r['teks'], lama)
        if salah:
            _catat(conn, b, p['id'], sekarang, 'ditolak', salah, u, r['teks'])
            continue
        if len(terkirim) >= a['kirim_per_jalan']:
            continue                                   # tidak dicatat: dinilai lagi di putaran berikutnya
        ok, alasan = kirim.boleh_kirim(conn, 'balasan', sekarang, target_url=b['url'], jadwal=j)
        if not ok:
            if 'batas harian' in alasan:
                _catat(conn, b, p['id'], sekarang, 'lewat', alasan, u, r['teks'])
            continue
        k = kirim_fn(conn, 'balasan', r['teks'], target_url=b['url'], penulis='jawab', sekarang=sekarang)
        if k.get('status') == 'terkirim':
            _catat(conn, b, p['id'], sekarang, 'terkirim', 'urgensi %d: %s' % (u, r['alasan']), u, r['teks'], k.get('id'))
            terkirim.append(b['url'])
            kabar_fn('nicho.thori: balasan orang dijawab (urgensi %d)\norang: "%s"\nkita: "%s"\n%s' % (
                u, (b.get('teks') or '')[:160], r['teks'][:200], b['url']))
        elif k.get('status') == 'gagal':
            _catat(conn, b, p['id'], sekarang, 'gagal', k.get('alasan'), u, r['teks'])
    return dict(lap, status='dijalankan', terkirim=len(terkirim))


def kirim_url(u):
    return u if (u or '').startswith('http') else 'https://www.threads.com' + (u or '')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('perintah', choices=('daftar',))
    ap.add_argument('--n', type=int, default=20)
    arg = ap.parse_args(argv)
    from alat import db
    conn = db.buka()
    siapkan(conn)
    for r in conn.execute('SELECT * FROM jawab ORDER BY dinilai DESC LIMIT ?', (arg.n,)):
        print('%s · %s · u%s · %s\n   orang: %s\n   kita: %s' % (r['dinilai'][5:16], r['keputusan'], r['urgensi'], r['alasan'],
                                                             (r['teks'] or '')[:120].replace('\n', ' / '),
                                                             (r['jawaban'] or '-')[:160].replace('\n', ' / ')))


if __name__ == '__main__':
    try:
        main()
    except Berhenti as e:
        print('BERHENTI:', e)
