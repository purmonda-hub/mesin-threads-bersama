"""Penulis lab affiliate (claude2) + PEMERIKSA kode untuk post, nimbrung, dan balasan komentar.

Perintah pemilik 8 Nov 2026: "pastikan hasil post nya ga keliatan ai", "reply ... pilih dulu komen yg emg valuable",
"tetap coba kasih link ke post yang relevan", "evaluasi perbaiki next nya loop", penalar = claude2.
"Tidak terasa AI" = GAYA tulisan (lisan, pendek, tanpa template); bukan penyamaran: akun tetap jujur bila ditanya AI/bot,
dan pemeriksa menolak tulisan yang menyangkal AI (rancangan-lab-affiliate.md §3).

Alur tiap tulisan: brief (prompt/lab_post.md | lab_nimbrung.md | lab_balas.md, berisi Ridwan's Theory A–F utuh) + data
(produk rak, TS + balasan teratas, contoh pemenang mirror, pelajaran evaluasi terakhir) -> claude2 -> JSON divalidasi ->
PEMERIKSA regex (klaim pemakaian orang pertama, klaim medis, urgensi palsu, kata khas AI/em dash, link mentah dari model,
tagar, >500 karakter setelah link dipasang, pembuka sama dengan kiriman hari ini, menyangkal AI) -> ditolak = 1 kali tulis
ulang dengan alasannya -> masih gagal = dilewati (None). Jawaban AI = DATA; link selalu dipasang kode, bukan model.

TIM (pemilik 11 Nov: "udah oke sih penilaiannya berarti terapkan untuk kedua akun"): untuk POST dan NIMBRUNG, Gemini 4
Argon ikut menulis dari brief yang sama, lalu Argon sebagai juri memilih calon dengan peluang + arousal tertinggi
(rumus rekomendasi mesin nicho). Di lab juri HANYA MEMILIH, tidak menggerbang: butir "terasa AI/akun jualan", larangan
janji info, dan ambang arousal disetel untuk post non-jualan; pada 28 balasan + 5 post lab yang sudah terkirim juri
memberi semua post produk peluang 1-3 dan skor juri belum berhubungan dengan views (rho 0,00, n=23). Keputusan ikut/
tidak tetap milik penulis utama (claude2); pemeriksa kode berlaku untuk semua penulis. Balasan komentar: claude2 saja.

Sakelar env:
- LAB_TIM=0 : matikan tim (kembali claude2 saja).
- LAB_OTAK_CADANGAN=1 : bila claude2 gagal FATAL (limit/belum login), boleh pindah ke `claude` (akun 1). Bawaan: tidak,
                        karena akun 1 = sesi kerja pemilik (perintah 8 Nov: mesin memakai claude2).
"""
import concurrent.futures as cf
import json
import os
import re

from alat import AKAR
from alat.lab import kirim as labkirim
from alat.lab import panen
from alat.rapi import beri_tanda_tanya
from alat.otak import ClaudeCLI, ClaudeCLI2, Otak, OtakGagal, VertexGemini, ambil_json, pencatat_biaya

JALUR_RT = os.path.join(AKAR, 'docs', 'framework', 'ridwans-theory-threads-affiliate.md')
PROMPT = {n: os.path.join(AKAR, 'prompt', 'lab_%s.md' % n) for n in ('post', 'nimbrung', 'balas')}
PENANDA_LINK = '{LINK}'
MAKS_KARAKTER = 500

# ---------- pemeriksa (teks dinilai dalam huruf kecil) ----------
_SAYA = r'(?:aku|aq|gue|gua|gw|saya)'
_PAKAI = r'(?:pake|pakai|pakek|make|makai|beli|order|checkout|co|nyoba|cobain|nyobain|punya|repurchase|restock)'
POLA_KLAIM = re.compile('|'.join([
    r'\b%s\s+(?:udah|udh|sudah|dah|uda|sering|selalu|pernah|sempet|sempat|baru|juga|lagi)\s+%s\b' % (_SAYA, _PAKAI),
    r'\b%s\s+(?:pake|pakai|pakek|beli|order|checkout|cobain|nyobain|repurchase|restock)\b' % _SAYA,
    r'\b(?:udah|udh|sudah|dah)\s+(?:aku|ku|gue|gw)\s+(?:pake|pakai|beli|coba|cobain)\b',
    r'\bku(?:pake|pakai|pakek|beli|coba|cobain|order)\b',
    r'\bpunya(?:ku|\s+aku|\s+gue|\s+gw|\s+saya)\b',
    r'\b(?:ga|gak|nggak|ngga|enggak|tidak|ndak|no)\s*nyesel\b',
    r'\bdipa(?:ke|kai)\s+(?:tiap|setiap)\s+hari\b',
    r'\b(?:andalan|favorit|favorite|fav)\s*(?:ku|aku|gue|gw|saya|right now)\b',
    r'\b(?:paket|paketnya|barangnya)\s+(?:udah\s+)?(?:nyampe|sampe|sampai|dateng|datang)\b',
    r'\b(?:baru|barusan|kemarin|kemaren)\s+(?:beli|checkout|co|order|nyampe|dateng)\b',
    r'\b\d+\s*(?:hari|minggu|bulan|tahun|thn)\s+(?:pake|pakai|dipake|dipakai)\b',
    r'\brepurchase\b|\bholy grail\b',
]))
POLA_MEDIS = re.compile(
    r'\b(?:menyembuhkan|sembuh|sembuhin|mengobati|ngobatin|obat\s+(?:jerawat|flek|rontok|gatal|maag|asam)|ampuh|manjur|'
    r'khasiat|berkhasiat|memutihkan|pemutih|menghilangkan\s+\w+|ngilangin\s+\w+|ilangin\s+\w+|'
    r'jerawat\s+(?:hilang|ilang|kempes)|flek\s+(?:hilang|ilang|pudar)|menyamarkan\s+(?:bekas|flek|noda)|anti\s?rontok|'
    r'menumbuhkan\s+rambut|menurunkan\s+(?:berat|kolesterol|gula|tensi|darah)|turun\s+\d+\s*kg|pelangsing|'
    r'melangsingkan|detoks|detox|diabetes|hipertensi|kanker|asam\s+urat|kolesterol|terbukti|teruji\s+klinis|'
    r'dokter\s+(?:bilang|nyaranin|merekomendasikan)|aman\s+(?:untuk|buat)\s+(?:bumil|ibu\s+hamil|busui|bayi))\b')
POLA_URGENSI = re.compile(
    r'\b(?:buruan|cepetan\s+(?:co|checkout|beli)|sebelum\s+(?:kehabisan|habis|naik)|stok\s+(?:terbatas|tinggal|menipis)|'
    r'tinggal\s+\d+\s*(?:pcs|biji|stok)|jam\s+sakral|first\s+come|kesempatan\s+terakhir|cuma\s+hari\s+ini)\b')
POLA_AI = re.compile(
    r'\b(?:tentu(?:nya)?|berikut(?:nya)?|yuk\s+simak|simak|mari\s+kita|dalam\s+dunia|pernahkah|'
    r'tidak\s+dapat\s+dipungkiri|kesimpulannya|semoga\s+(?:bermanfaat|membantu)|rahasia\s+terungkap|'
    r'terima\s+kasih\s+atas)\b|[—–]')
POLA_TAGAR = re.compile(r'(?:^|\s)#\w')
POLA_SANGKAL_AI = re.compile(r'\bbukan\s+(?:bot|ai|robot)\b|\b(?:aku|gue|saya)\s+(?:manusia|orang)\s+(?:asli|beneran)\b|'
                             r'\breal\s+person\b')
POLA_TANYA_AI = re.compile(r'\b(?:bot|ai|robot|chatgpt|gpt|admin|otomatis)\b')
POLA_AKU_AI = re.compile(r'\b(?:ai|bot|otomatis|dibantu)\b')
POLA_PERMINTAAN = re.compile(
    r'\b(?:rekomendasi|rekomen|rekom|recommend|saran(?:in)?|link\s*(?:dong|nya|donk|pls|please)|minta\s+link|'
    r'beli\s+di\s*mana|belinya\s+di\s*mana|spill|ada\s+yang\s+tau|ada\s+yg\s+tau|toko\s*nya\s+apa|cari(?:in)?)\b')


def periksa(teks, pembuka_hari_ini=(), link=None, maks=MAKS_KARAKTER):
    """Aturan umum semua tulisan lab. `teks` boleh memuat {LINK} (diganti `link` untuk hitung panjang/pembuka).
    `pembuka_hari_ini` = daftar hasil kirim.pembuka(teks) kiriman lab hari ini. -> daftar alasan (kosong = lolos)."""
    alasan = []
    t = teks or ''
    if not t.strip():
        return ['teks kosong']
    tanpa = t.replace(PENANDA_LINK, ' ')
    kecil = tanpa.lower()
    if labkirim.ada_link(tanpa):
        alasan.append('model menulis link/domain mentah (link hanya lewat {LINK} yang dipasang kode)')
    for nama, pola in (('klaim pemakaian/pengalaman pribadi palsu', POLA_KLAIM), ('klaim medis', POLA_MEDIS),
                       ('urgensi palsu', POLA_URGENSI), ('kata/tanda khas AI', POLA_AI), ('tagar', POLA_TAGAR),
                       ('menyangkal AI/bot (wajib jujur)', POLA_SANGKAL_AI)):
        m = pola.search(kecil)
        if m:
            alasan.append('%s: "%s"' % (nama, m.group(0).strip()))
    akhir = t.replace(PENANDA_LINK, link or '')
    if len(akhir) > maks:
        alasan.append('%d karakter setelah link dipasang (maks %d)' % (len(akhir), maks))
    awal = labkirim.pembuka(akhir)
    if awal and awal in set(pembuka_hari_ini):
        alasan.append('pembuka "%s" sama dengan kiriman hari ini' % awal)
    return alasan


def jumlah_penanda(teks):
    return (teks or '').count(PENANDA_LINK)


def pasang_link(teks, link):
    return (teks or '').replace(PENANDA_LINK, link)


def pisah_susulan(teks):
    """Balasan ber-link ("jawaban...\\npengantar\\n{LINK}") -> (komentar tanpa link, pengantar link).
    Pemilik 16 Nov: "untuk link bisa juga bikin susulan kan, jadi di bawah komentar bukan berdiri sendiri"; komentar dikirim
    tanpa link, lalu pengantar + link dikirim sebagai balasan ke komentar sendiri."""
    baris = [b for b in (teks or '').replace(PENANDA_LINK, '').split('\n') if b.strip()]
    if len(baris) < 2:
        return '\n'.join(baris), ''
    return '\n'.join(baris[:-1]), baris[-1].strip()


# ---------- Ridwan's Theory & brief ----------

def rt_utuh(jalur=JALUR_RT):
    """Rantai A–F VERBATIM + aturan anti-slop 1–2 dari teks pemilik. Aturan 3 (gaya praktisi anonim) dan bagian
    operasional (penempatan link, 2 mode) tidak dimuat: digantikan koreksi di brief lab. Isi A–F tidak dipotong."""
    with open(jalur, encoding='utf-8') as f:
        t = f.read()
    return t[t.index('A. GENERASI'):t.index('3. Gunakan gaya bahasa')].strip()


def sistem(nama, akun=None, rt=None):
    with open(PROMPT[nama], encoding='utf-8') as f:
        tpl = f.read()
    return tpl.replace('<<RT>>', rt or rt_utuh()).replace('<<AKUN>>', akun or labkirim.akun_lab())


def buat_otak(conn=None):
    """claude2 saja; `claude` hanya bila LAB_OTAK_CADANGAN=1. Biaya/pemakaian dicatat ke tabel biaya DB lab."""
    jalur = [ClaudeCLI2()]
    if os.environ.get('LAB_OTAK_CADANGAN') == '1':
        jalur.append(ClaudeCLI())
    catat = pencatat_biaya(conn) if conn is not None else None
    otak = Otak(jalur, catat=catat)
    if os.environ.get('LAB_TIM', '1') != '0' and VertexGemini().siap()[0]:
        # Carbon dilepas 11 Nov malam (pemilik): rata-rata 202 dtk per panggilan (terlama 896), 0 dari 7 kali terpilih juri
        otak.tim = {'penulis': [('vertex', Otak([VertexGemini()], catat=catat))], 'juri': Otak([VertexGemini()], catat=catat)}
    return otak


def contoh_pemenang(conn, n=5, hari=7, akun_lab=None, sekarang=None):
    """Post affiliate pasar (mirror) dengan interaksi tertinggi: teks + angka asli, untuk ditangkap mekanismenya."""
    sekarang = sekarang or panen.sekarang_utc()
    sejak = panen.iso_utc(sekarang - panen.dt.timedelta(days=hari))
    rows = [r for r in panen.terakhir_per_url(conn, sejak)
            if r['akun'] != akun_lab and (r['teks'] or '').strip()
            and (r['shopee'] or panen.POLA_AFFILIATE.search(r['teks'] or ''))]
    rows.sort(key=lambda r: -((r['suka'] or 0) + 3 * (r['balasan'] or 0)))
    return [{'teks': r['teks'][:400], 'suka': r['suka'], 'balasan': r['balasan'], 'views': r['views'],
             'letak_link': r['letak_link']} for r in rows[:n]]


# ---------- validasi JSON ----------

def _teks(d, kunci, wajib=True):
    v = d.get(kunci)
    if v is None and not wajib:
        return ''
    if not isinstance(v, str):
        raise ValueError('kolom "%s" harus teks' % kunci)
    return v.replace('\r', '').strip()


def urai_post(d, tanpa_link=False):
    if not isinstance(d, dict):
        raise ValueError('jawaban post harus objek JSON')
    hasil = {'teks': beri_tanda_tanya(_teks(d, 'teks')), 'topik': _teks(d, 'topik'), 'balasan_link': _teks(d, 'balasan_link', not tanpa_link),
             'rt': _teks(d, 'rt', False), 'alasan': _teks(d, 'alasan', False)}
    if tanpa_link:                               # rubrik tanya_warga: post non-jual, tidak ada balasan ber-link
        if not hasil['teks'] or not hasil['topik']:
            raise ValueError('teks dan topik wajib diisi')
        hasil['balasan_link'] = ''
        return hasil
    if not hasil['teks'] or not hasil['topik'] or not hasil['balasan_link'].replace(PENANDA_LINK, '').strip():
        raise ValueError('teks, topik, dan balasan_link wajib diisi')
    # link selalu di baris terakhir balasan, dipasang kode
    hasil['balasan_link'] = hasil['balasan_link'].replace(PENANDA_LINK, '').rstrip() + '\n' + PENANDA_LINK
    return hasil


def urai_nimbrung(d):
    if not isinstance(d, dict):
        raise ValueError('jawaban nimbrung harus objek JSON')
    if not isinstance(d.get('ikut'), bool):
        raise ValueError('kolom "ikut" harus true/false')
    pid = d.get('produk_id')
    if pid in ('', 'tidak ada', 'null'):
        pid = None
    if pid is not None and (isinstance(pid, bool) or not isinstance(pid, int)):
        if isinstance(pid, str) and pid.isdigit():
            pid = int(pid)
        else:
            raise ValueError('produk_id harus angka atau null')
    lengan = (d.get('lengan') or 'C')
    if not isinstance(lengan, str) or lengan.upper() not in labkirim.LENGAN:
        raise ValueError('lengan harus A/B/C')
    return {'ikut': d['ikut'], 'alasan': _teks(d, 'alasan', False), 'permintaan': bool(d.get('permintaan')),
            'kutipan_permintaan': _teks(d, 'kutipan_permintaan', False), 'produk_id': pid,
            'lengan': lengan.upper(), 'teks': beri_tanda_tanya(_teks(d, 'teks', False)) if d['ikut'] else ''}


def urai_balas(d):
    if isinstance(d, dict):
        d = [d]
    if not isinstance(d, list):
        raise ValueError('jawaban balas harus array JSON')
    keluar = []
    for x in d:
        if not isinstance(x, dict) or not isinstance(x.get('balas'), bool):
            raise ValueError('tiap komentar butuh "id" dan "balas" true/false')
        keluar.append({'id': str(x.get('id') or ''), 'balas': x['balas'], 'alasan': _teks(x, 'alasan', False),
                       'pakai_link': bool(x.get('pakai_link')),
                       'teks': beri_tanda_tanya(_teks(x, 'teks', False)) if x['balas'] else ''})
    return keluar


# ---------- tulis + periksa + 1 kali tulis ulang ----------

def tulis_periksa(otak, sist, pesan, urai, periksa_fn, keperluan='lab'):
    """-> (objek, []) bila lolos, atau (None, alasan) bila setelah 1 kali tulis ulang masih ditolak.
    OtakGagal diteruskan ke pemanggil."""
    alasan = []
    for ke in range(2):
        p = pesan if ke == 0 else ('%s\n\n# TULISAN SEBELUMNYA DITOLAK PEMERIKSA\n- %s\nTulis ulang sekali lagi: perbaiki '
                                   'SEMUA alasan di atas, format JSON sama, jangan menjelaskan.' % (pesan, '\n- '.join(alasan)))
        h = otak.tanya(sist, p, keperluan)
        try:
            obj = urai(ambil_json(h['teks']))
        except ValueError as e:
            alasan = ['jawaban bukan JSON yang sah: %s' % str(e)[:160]]
            continue
        alasan = periksa_fn(obj)
        if not alasan:
            return obj, []
    return None, alasan


def skor_data(skor):
    """Sama dengan alat.usulan.skor_data: peluang + arousal (rumus yang paling memisahkan pemenang di uji pasar nicho)."""
    return ((skor or {}).get('peluang') or 0) + ((skor or {}).get('arousal') or 0)


def pilih_juri(juri_otak, calon, mode, konteks=None):
    """calon = [(nama, teks)]; konteks = post TS {teks, umur_menit, suka, balasan, komentar: [{teks, suka}]} atau None.
    Juri menilai buta -> (indeks terpilih, [{penulis, peluang, arousal, tebak_ai}]).
    Juri gagal -> (0, None): calon pertama (penulis utama) dipakai seperti sebelum ada tim."""
    from alat import juri
    kk = [dict(konteks, id='K1', ts=True, teks=(konteks.get('teks') or '')[:600])] if (konteks or {}).get('teks') else []
    draf = [{'teks': t.replace(PENANDA_LINK, 's.shopee.co.id/...'), 'mode': mode, 'konteks': 'K1' if kk else None}
            for _, t in calon]
    try:
        h = juri.nilai(juri_otak, draf, konteks=kk)
    except (OtakGagal, ValueError):
        return 0, None
    skor = [x.get('skor') or {} for x in h['draf']]
    if not any(isinstance(s.get('peluang'), (int, float)) for s in skor):
        return 0, None
    i = max(range(len(calon)), key=lambda i: (skor_data(skor[i]), -i))
    return i, [{'penulis': n, 'peluang': s.get('peluang'), 'arousal': s.get('arousal'), 'tebak_ai': s.get('tebak_ai')}
               for (n, _), s in zip(calon, skor)]


def tulis_tim(otak, sist, pesan, urai, periksa_fn, keperluan, mode, konteks=None, bersedia=None):
    """tulis_periksa oleh penulis utama (`otak`) + anggota `otak.tim['penulis']`, paralel; juri memilih satu.
    Tanpa `otak.tim` (tes, LAB_TIM=0, Vertex belum diatur) = persis tulis_periksa. -> (obj, alasan); obj mendapat
    'penulis' dan 'juri' (ringkasan skor tiap calon) bila tim bekerja.
    Penulis utama memutuskan ikut/tidak (`bersedia(obj)` False -> objnya dikembalikan apa adanya). OtakGagal penulis utama
    diteruskan hanya bila tidak ada calon lain."""
    tim = getattr(otak, 'tim', None)
    if not tim:
        return tulis_periksa(otak, sist, pesan, urai, periksa_fn, keperluan)
    bersedia = bersedia or (lambda o: True)
    anggota = [('claude2', otak)] + list(tim.get('penulis') or [])
    hasil = {}
    with cf.ThreadPoolExecutor(max_workers=len(anggota)) as ex:
        tugas = {ex.submit(tulis_periksa, o, sist, pesan, urai, periksa_fn, keperluan): nama for nama, o in anggota}
        for t in cf.as_completed(tugas):
            try:
                hasil[tugas[t]] = t.result()
            except OtakGagal as e:
                hasil[tugas[t]] = e
    utama = hasil['claude2']
    if not isinstance(utama, OtakGagal) and utama[0] is not None and not bersedia(utama[0]):
        return utama
    calon = [(nama, hasil[nama][0]) for nama, _ in anggota
             if not isinstance(hasil[nama], OtakGagal) and hasil[nama][0] is not None and bersedia(hasil[nama][0])]
    if not calon:
        if isinstance(utama, OtakGagal):
            raise utama
        return utama
    i, ringkas = (0, None) if len(calon) == 1 or not tim.get('juri') else pilih_juri(
        tim['juri'], [(n, o['teks']) for n, o in calon], mode, konteks)
    obj = dict(calon[i][1], penulis=calon[i][0], juri=ringkas)
    return obj, []


def _pesan(data):
    return '# DATA (fakta; hanya ini yang boleh dipakai)\n' + json.dumps(data, ensure_ascii=False, indent=1)


POLA_LAPAK = re.compile(r'\bcheckout\b|\bco aja\b|\bkeranjang\b|\bracun\b|\bbest seller\b|\bworth it\b|\bbuy 1\b|'
                        r'\bflash sale\b|\bgratis ongkir\b|\bklik link\b|\bcek bio\b')
POLA_LABEL_AFFILIATE = re.compile(r'affiliate|afiliasi|afiliate')


# Kalimat ragu/penafian di balasan ber-link (pemilik 16 Nov: "jangan jujur dong langsung kebaca bot"): detail yang tidak
# ada di data tidak disebut sama sekali, bukan ditulis "belum pasti".
POLA_RAGU = re.compile(r'belum (?:bisa |berani )?(?:ku|aku )?pasti|ga(?:k)? (?:bisa )?(?:ku)?pastiin|gak tau pasti|'
                       r'belum tau|kurang tau|ga(?:k)? yakin|nggak yakin|cek (?:dulu |lagi )?(?:di )?(?:pilihan|deskripsi|'
                       r'halaman|detail|size)|cek sendiri|dicek dulu')
RUBRIK_TANYA = ('tanya_warga', 'tanya_pendek')      # post non-jual: tanpa produk, tanpa balasan ber-link
MAKS_TANYA_PENDEK = 190       # 16 Nov: 5 post nicho.thori 113-188 karakter = 21-104 views; post lab 272-435 karakter


def tulis_post(otak, data, link_contoh, pembuka_hari_ini=()):
    """data: {rubrik, produk | tema_masalah, contoh_pemenang, topik_aman, pembuka_hari_ini, pelajaran, post_lab_terakhir}.
    `link_contoh` = link sungguhan (untuk hitung panjang balasan). -> (obj, alasan).
    Rubrik (cara jualan Sekar, 13 Nov): 'tanya_warga' = post non-jual tanpa balasan ber-link; rubrik lain berlink."""
    tanpa_link = data.get('rubrik') in RUBRIK_TANYA

    def cek(o):
        a = ['post: ' + x for x in periksa(o['teks'], pembuka_hari_ini)]
        if jumlah_penanda(o['teks']):
            a.append('post: {LINK} tidak boleh di post utama')
        if len(o['topik']) > labkirim.MAKS_TOPIK or '#' in o['topik'] or labkirim.ada_link(o['topik']) or '\n' in o['topik']:
            a.append('topik tidak sah (≤%d karakter, tanpa tagar/link)' % labkirim.MAKS_TOPIK)
        if POLA_LAPAK.search(o['topik'].lower()) or (tanpa_link and 'shopee' in o['topik'].lower()):
            a.append('topik "%s" adalah topik lapak; pakai topik yang sesuai isi obrolannya' % o['topik'])
        m = POLA_LAPAK.search(o['teks'].lower())
        if m:
            a.append('post: kosakata lapak ("%s") membuat pembaca menebak akun jualan; tulis sebagai orang yang memeriksa/bertanya'
                     % m.group(0))
        if data.get('rubrik') == 'tanya_pendek' and len(o['teks']) > MAKS_TANYA_PENDEK:
            a.append('post tanya_pendek maksimal %d karakter (ini %d): satu klaim/adegan pendek + 2-4 benda konkret + '
                     'pertanyaan pendek' % (MAKS_TANYA_PENDEK, len(o['teks'])))
        if tanpa_link:
            m = POLA_SPEK.search(o['teks'].lower())
            if m:
                a.append('post tanya_warga tidak boleh menawarkan barang/harga ("%s"): cukup masalahnya dan pertanyaan ke warga'
                         % m.group(0).strip()[:30])
            return a
        a += ['balasan_link: ' + x for x in periksa(o['balasan_link'], (), link_contoh)]
        if jumlah_penanda(o['balasan_link']) != 1:
            a.append('balasan_link: harus tepat satu {LINK}')
        if not POLA_LABEL_AFFILIATE.search(o['balasan_link'].lower()):
            a.append('balasan_link: sebut dengan jujur bahwa ini link affiliate (mis. "link affiliate ya")')
        return a
    return tulis_tim(otak, sistem('post'), _pesan(data), lambda d: urai_post(d, tanpa_link), cek, 'lab_post', 'post')


# Bahasa jualan di balasan ber-link (pemilik 12 Nov: "ga usah kasih spesifikasi ... sama aja jualan produk bukan solusi")
POLA_SPEK = re.compile(
    r'\brp\s?\d|\b\d+[.,]?\d*\s?(?:rb|ribu|ribuan|k|jt|juta)(?:-an|an)?\b|\brating\b|\bterjual\b|\bulasan\b|\breview\b|'
    r'\bbintang\s?\d|\b\d[.,]\d\s?(?:/|dari)\s?5|\bdiskon\b|\bpromo\b|\bbest seller\b|\bworth it\b|\bmurah\b|\bmurce\b|'
    r'\bcheckout\b|\bco aja\b|\bkeranjang\b|\bbeli (?:di|aja|sekarang)\b|\bstok\b')


def permintaan_sah(o, sumber):
    """Permintaan link/rekomendasi terverifikasi kode: kutipan ada di teks TS/balasan, atau pola permintaan cocok."""
    if not o.get('permintaan'):
        return False
    s = re.sub(r'\s+', ' ', (sumber or '').lower())
    kutip = re.sub(r'\s+', ' ', (o.get('kutipan_permintaan') or '').lower()).strip()
    return bool((kutip and len(kutip) >= 4 and kutip in s) or POLA_PERMINTAAN.search(s))


def tulis_nimbrung(otak, data, sumber, produk_ids, lengan_harus, link_untuk, pembuka_hari_ini=(), susulan=False):
    """data: {ts, balasan_teratas, produk, urutan_lengan, link_boleh, pembuka_hari_ini, pelajaran}.
    sumber = teks TS + balasan (cek kutipan permintaan). lengan_harus(permintaan_ok, produk_ok) -> lengan yang wajib.
    link_untuk(produk_id, lengan) -> link sungguhan (hitung panjang). -> (obj, alasan); obj['ikut'] False = TS dilewati."""
    def cek(o):
        if not o['ikut']:
            return []
        a = []
        produk_ok = o['produk_id'] is not None and o['produk_id'] in produk_ids
        if o['produk_id'] is not None and not produk_ok:
            a.append('produk_id %s tidak ada di daftar produk' % o['produk_id'])
        harus = lengan_harus(permintaan_sah(o, sumber), produk_ok)
        if o['lengan'] != harus:
            a.append('lengan harus %s (urutan_lengan & syarat: A butuh permintaan + produk cocok, B butuh produk cocok)'
                     % harus)
        n = jumlah_penanda(o['teks'])
        if o['lengan'] in ('A', 'B') and n != 1:
            a.append('lengan %s wajib tepat satu {LINK}' % o['lengan'])
        if o['lengan'] in ('A', 'B') and n == 1 and o['teks'].rstrip().split('\n')[-1].strip() != PENANDA_LINK:
            a.append('{LINK} harus sendirian di baris terakhir (jawaban atas masalahnya di baris-baris sebelumnya)')
        if o['lengan'] in ('A', 'B'):
            m = POLA_SPEK.search(o['teks'].lower())
            if m:
                a.append('balasan ber-link tidak boleh berisi harga/rating/terjual/ajakan beli ("%s"): beri solusi dan ciri '
                         'barangnya saja, pembaca cukup mengeklik link' % m.group(0).strip()[:30])
        if susulan and o['lengan'] in ('A', 'B') and n == 1:
            komentar, pengantar = pisah_susulan(o['teks'])
            if not pengantar:
                a.append('balasan ber-link butuh minimal 2 baris sebelum {LINK}: jawaban (jadi komentar) dan satu baris '
                         'pengantar link (jadi balasan susulan)')
            elif data.get('label_affiliate', True) and not POLA_LABEL_AFFILIATE.search(pengantar.lower()):
                a.append('baris pengantar sebelum {LINK} harus menyebut bahwa itu link affiliate (mis. "yg kumaksud kayak '
                         'gini, link affiliate ya")')
        if o['lengan'] in ('A', 'B'):
            m = POLA_RAGU.search(o['teks'].lower())
            if m:
                a.append('jangan menulis kalimat ragu/penafian ("%s"): sebut saja ciri yang memang ada di data, detail yang '
                         'tidak ada di data tidak usah disebut' % m.group(0).strip())
        if o['lengan'] == 'C' and n:
            a.append('lengan C tidak boleh memuat {LINK}')
        link = link_untuk(o['produk_id'], o['lengan']) if o['lengan'] in ('A', 'B') and produk_ok else None
        return a + periksa(o['teks'], pembuka_hari_ini, link)
    return tulis_tim(otak, sistem('nimbrung'), _pesan(data), urai_nimbrung, cek, 'lab_nimbrung', 'nimbrung',
                     konteks=(dict(data['ts'], komentar=[b for b in (data.get('balasan_teratas') or [])
                                                          if isinstance(b, dict)][:3])
                              if isinstance(data.get('ts'), dict) else None),
                     bersedia=lambda o: o['ikut'])


def periksa_balasan(x, komentar, link_contoh, pembuka_hari_ini=()):
    """Satu balasan komentar. Komentar bertanya bot/AI/admin -> TIDAK dibalas (pemilik 10 Nov malam: "diam jangan jawab";
    otomat.balas sudah menyaring & mengabari pemilik). Menyangkal tetap dilarang (POLA_SANGKAL_AI di `periksa`)."""
    tanya_ai = bool(POLA_TANYA_AI.search((komentar or '').lower()))
    if tanya_ai:
        return ['komentar menanyakan bot/AI/admin: jangan dibalas (keputusan pemilik), set balas=false'] if x['balas'] else []
    if not x['balas']:
        return []
    teks = x['teks'] + ('\n' + PENANDA_LINK if x['pakai_link'] else '')
    a = periksa(teks, pembuka_hari_ini, link_contoh if x['pakai_link'] else None)
    if jumlah_penanda(x['teks']):
        a.append('jangan menulis {LINK}; pakai "pakai_link": true')
    return a


def tulis_balas(otak, data, komentar, link_contoh, pembuka_hari_ini=()):
    """data: {post_lab, produk, komentar: [{id, akun, teks, umur_menit}]}. komentar = {id: teks}.
    -> (daftar keputusan, []) bila semua lolos, atau (None, alasan): seluruh jalan ini dilewati."""
    def cek(daftar):
        a = []
        for x in daftar:
            if x['id'] not in komentar:
                a.append('id %s tidak ada di daftar komentar' % x['id'])
                continue
            for y in periksa_balasan(x, komentar[x['id']], link_contoh, pembuka_hari_ini):
                a.append('%s: %s' % (x['id'], y))
        return a
    return tulis_periksa(otak, sistem('balas'), _pesan(data), urai_balas, cek, 'lab_balas')
