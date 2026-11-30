"""Kalibrasi juri ala Sekar (handover 8 Nov, PRINSIP §2E): juri diuji BUTA ke post pasar niche yang hasil akhirnya sudah
diketahui. Juri yang tidak bisa membedakan post menang vs kalah tidak dipakai menggerbang; ambang peluang per janji emosi
diambil dari data, bukan tebakan.

Langkah (VPS, perlu APIFY_TOKEN + otak):
  python -m alat.kalibrasi kumpul      sapu kata kunci niche (Apify, angka sudah final) + median post tiap penulis
  python -m alat.kalibrasi uji         tiap juri menilai sampel menang/kalah secara buta (batch 20, urutan acak)
  python -m alat.kalibrasi ringkas     AUC per juri & per janji, ambang per janji -> data/kalibrasi_juri.json

Hasil (menang/kalah) = ×median akun: suka post dibagi median suka post-post lain penulis yang sama (Sekar memakai rasio yang
sama, mis. ×4100 vs ×0.02). Menang = sepertiga teratas log-rasio, kalah = sepertiga terbawah; tengah dibuang.
"""
import argparse
import json
import math
import os
import random
import statistics

from alat import AKAR, apify, db, juri, waktu
from alat.otak import OtakGagal

FOLDER = os.path.join(AKAR, 'data', 'kalibrasi')
JALUR_SAMPEL = os.path.join(FOLDER, 'sampel.json')
JALUR_SKOR = os.path.join(FOLDER, 'skor.json')
JALUR_HASIL = os.path.join(AKAR, 'data', 'kalibrasi_juri.json')
JALUR_KATA_KUNCI = os.path.join(AKAR, 'konfig', 'kata_kunci.json')
AUC_MIN = 0.65                 # Sekar memakai 0,70; sampel niche awal lebih kecil -> 0,65 dulu, dicatat di hasil
MIN_POST_AKUN = 4              # median akun butuh >= 4 post lain
MIN_PER_KELAS = 15             # AUC per janji hanya bila tiap kelas >= 15 post. Dulu 6: pada 11 Nov janji 'validasi'
                               # (11 menang vs 7 kalah, AUC 0,57) nyaris dinyatakan 'tak terukur' dan semua post
                               # validasi akan ditolak dari sampel 18 post. Sampel sekecil itu bukan dasar menolak.
UKURAN_BATCH = 20


def _teks_sah(x):
    from alat.tulis import bahasa_indonesia
    t = (x.get('text') or '').strip()
    media = (x.get('mediaType') or '').lower()
    return (x.get('type') == 'post' and not x.get('replyTo') and len(t) >= 25 and bahasa_indonesia(t)
            and media in ('', 'text', 'text_post', 'none'))


def kumpul(kata_kunci=None, per_kw=30, maks_akun=160, jalankan=apify.jalankan):
    if kata_kunci is None:
        with open(JALUR_KATA_KUNCI, encoding='utf-8') as f:
            k = json.load(f)
        kata_kunci = list(dict.fromkeys((k.get('inti') or []) + (k.get('tren') or [])))
    hasil = jalankan({'searchQueries': kata_kunci, 'searchSort': 'top', 'maxPostsPerSource': per_kw,
                      'includeProfiles': False, 'includeReplies': False, 'maxItems': len(kata_kunci) * per_kw})
    post = {}
    for x in hasil:
        if _teks_sah(x) and x.get('url'):
            post.setdefault(x['url'], x)
    hitung = {}
    for x in post.values():
        a = (x.get('author') or {}).get('username')
        if a:
            hitung[a] = hitung.get(a, 0) + 1
    akun = sorted(hitung, key=lambda a: -hitung[a])[:maks_akun]
    riwayat = jalankan({'usernames': akun, 'maxPostsPerSource': 12, 'includeProfiles': False, 'includeReplies': False,
                        'maxItems': len(akun) * 12}) if akun else []
    per_akun = {}
    for x in riwayat:
        if x.get('type') == 'post' and not x.get('replyTo'):
            a = (x.get('author') or {}).get('username')
            per_akun.setdefault(a, {})[x.get('url')] = x.get('likeCount') or 0
    sampel = []
    for url, x in post.items():
        a = (x.get('author') or {}).get('username')
        lain = [v for u, v in (per_akun.get(a) or {}).items() if u != url]
        if len(lain) < MIN_POST_AKUN:
            continue
        med = statistics.median(lain)
        suka = x.get('likeCount') or 0
        sampel.append({'url': url, 'akun': a, 'teks': x['text'].strip(), 'suka': suka, 'balasan': x.get('replyCount') or 0,
                       'median_akun': med, 'rasio': round(suka / max(med, 1), 3), 'terbit': x.get('createdAt'),
                       'kata_kunci': x.get('searchQuery'), 'centang': (x.get('author') or {}).get('isVerified')})
    os.makedirs(FOLDER, exist_ok=True)
    with open(JALUR_SAMPEL, 'w', encoding='utf-8') as f:
        json.dump({'dikumpulkan': waktu.iso(waktu.sekarang()), 'kata_kunci': kata_kunci, 'sampel': sampel}, f,
                  ensure_ascii=False)
    return sampel


def beri_label(sampel):
    """Menang = sepertiga teratas log-rasio, kalah = sepertiga terbawah. -> [(post, 1|0)]"""
    urut = sorted(sampel, key=lambda s: math.log(s['rasio'] + 0.01))
    n = len(urut) // 3
    return [(s, 0) for s in urut[:n]] + [(s, 1) for s in urut[len(urut) - n:]]


def auc(pos, neg):
    """AUC Mann-Whitney (seri = 0,5). None bila salah satu kelas kosong."""
    if not pos or not neg:
        return None
    menang = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return round(menang / (len(pos) * len(neg)), 3)


def uji(panel, n=150, acak=None, jalur_sampel=JALUR_SAMPEL):
    """Tiap juri menilai sampel berlabel secara buta. -> {'post': [...], 'skor': {juri: {url: skor}}}"""
    acak = acak or random.Random(8)
    with open(jalur_sampel, encoding='utf-8') as f:
        berlabel = beri_label(json.load(f)['sampel'])
    menang = [s for s, y in berlabel if y]
    kalah = [s for s, y in berlabel if not y]
    k = min(n // 2, len(menang), len(kalah))
    pilih = acak.sample(menang, k) + acak.sample(kalah, k)
    acak.shuffle(pilih)
    label = {s['url']: 1 if s in menang else 0 for s in pilih}
    skor = {}
    for nama, otak in panel:
        per = {}
        for i in range(0, len(pilih), UKURAN_BATCH):
            batch = [{'teks': s['teks'], 'mode': 'post', 'konteks': None, 'url': s['url']} for s in pilih[i:i + UKURAN_BATCH]]
            try:
                h = juri.nilai(otak, [], nyata=batch, acak=random.Random(i))
            except (OtakGagal, ValueError):
                continue
            for x in h['nyata']:
                per[x['url']] = x.get('skor') or {}
        if per:
            skor[nama] = per                  # nama anggota panel = jalur (claude2 / codex / vertex)
    hasil = {'diuji': waktu.iso(waktu.sekarang()), 'label': label, 'skor': skor}
    with open(JALUR_SKOR, 'w', encoding='utf-8') as f:
        json.dump(hasil, f, ensure_ascii=False)
    return hasil


def _janji(per_juri, url):
    from collections import Counter
    lab = [str(s.get(url, {}).get('janji') or '').lower().replace(' ', '_') for s in per_juri.values()]
    lab = [x for x in lab if x]
    return Counter(lab).most_common(1)[0][0] if lab else None


def ringkas(uji_hasil=None, jalur_hasil=JALUR_HASIL):
    """AUC per juri & per janji + ambang peluang per janji (Youden) -> berkas kalibrasi yang dibaca juri.lolos."""
    if uji_hasil is None:
        with open(JALUR_SKOR, encoding='utf-8') as f:
            uji_hasil = json.load(f)
    label, skor = uji_hasil['label'], uji_hasil['skor']
    hasil = {'dihitung': waktu.iso(waktu.sekarang()), 'n': len(label), 'auc_min': AUC_MIN, 'juri': {}, 'janji': {},
             'ambang_janji': {}, 'janji_tak_terukur': []}
    for j, per in skor.items():
        pos = [per[u]['peluang'] for u, y in label.items() if y and isinstance((per.get(u) or {}).get('peluang'), (int, float))]
        neg = [per[u]['peluang'] for u, y in label.items() if not y and isinstance((per.get(u) or {}).get('peluang'), (int, float))]
        hasil['juri'][j] = {'auc': auc(pos, neg), 'n': len(pos) + len(neg)}
    sah = [j for j, v in hasil['juri'].items() if v['auc'] is not None and v['auc'] >= AUC_MIN]
    hasil['juri_sah'] = sah
    # 11 Nov: ambang PER JURI (titik Youden) untuk butir ber-ambang, lalu skor diselaraskan ke ambang gerbang (6) sebelum
    # dirata-rata; dan uji balik tiap butir gerbang (menolak pecundang - menolak pemenang, poin persen)
    menang = [u for u, y in label.items() if y]
    kalah = [u for u, y in label.items() if not y]
    ang = lambda j, u, k: (skor[j].get(u) or {}).get(k)
    hasil['ambang_juri'], hasil['uji_gerbang'] = {}, {}
    for j in skor:
        hasil['ambang_juri'][j] = {}
        for k in juri.BUTIR_SELARAS:
            if not any(isinstance(ang(j, u, k), (int, float)) for u in label):
                continue
            hasil['ambang_juri'][j][k] = max(
                (sum((ang(j, u, k) or 0) >= t for u in menang) / max(len(menang), 1)
                 - sum((ang(j, u, k) or 0) >= t for u in kalah) / max(len(kalah), 1), -t) for t in range(1, 10))[1] * -1
        tolak = {'rt_lengkap': lambda u: ang(j, u, 'rt_lengkap') is not True,
                 'tebak_ai': lambda u: (ang(j, u, 'tebak_ai') or 0) > juri.MAKS_TEBAK_AI,
                 'cringe': lambda u: (ang(j, u, 'cringe') or 0) > juri.MAKS_CRINGE,
                 'aman_diakui': lambda u: ang(j, u, 'aman_diakui') is not True,
                 'lingkup': lambda u: ang(j, u, 'lingkup') == 'sempit',
                 'janji_dilarang': lambda u: ang(j, u, 'janji') in juri.JANJI_DILARANG_POST}
        hasil['uji_gerbang'][j] = {g: [round(100 * sum(f(u) for u in menang) / max(len(menang), 1)),
                                      round(100 * sum(f(u) for u in kalah) / max(len(kalah), 1))] for g, f in tolak.items()}
    # butir gerbang dimatikan bila di SEMUA juri sah selisihnya < 10 poin. Hanya 'rt_lengkap' yang boleh mati otomatis:
    # tebak_ai & cringe adalah selera pemilik (8 Nov), aman_diakui/lingkup/janji tetap dijaga.
    hasil['gerbang_mati'] = [g for g in ('rt_lengkap',) if sah and all(
        hasil['uji_gerbang'][j][g][1] - hasil['uji_gerbang'][j][g][0] < 10 for j in sah)]
    geser = {j: juri.AMBANG_PELUANG_MIN - hasil['ambang_juri'].get(j, {}).get('peluang', juri.AMBANG_PELUANG_MIN) for j in skor}
    rata = {}
    for u in label:
        v = [min(10, max(0, skor[j][u]['peluang'] + geser[j])) for j in (sah or list(skor))
             if isinstance((skor[j].get(u) or {}).get('peluang'), (int, float))]
        if v:
            rata[u] = sum(v) / len(v)
    hasil['auc_panel'] = auc([rata[u] for u, y in label.items() if y and u in rata],
                             [rata[u] for u, y in label.items() if not y and u in rata])
    per_janji = {}
    for u in rata:
        per_janji.setdefault(_janji(skor, u) or '-', []).append(u)
    for janji, urls in per_janji.items():
        pos = [rata[u] for u in urls if label[u]]
        neg = [rata[u] for u in urls if not label[u]]
        nilai = auc(pos, neg) if len(pos) >= MIN_PER_KELAS and len(neg) >= MIN_PER_KELAS else None
        hasil['janji'][janji] = {'auc': nilai, 'menang': len(pos), 'kalah': len(neg)}
        if nilai is None:
            continue
        if nilai < AUC_MIN:
            hasil['janji_tak_terukur'].append(janji)
            continue
        terbaik, ambang = -1, None
        for t in sorted(set(pos + neg)):
            j = sum(p >= t for p in pos) / len(pos) - sum(q >= t for q in neg) / len(neg)
            if j > terbaik:
                terbaik, ambang = j, t
        hasil['ambang_janji'][janji] = round(ambang, 1)
    with open(jalur_hasil, 'w', encoding='utf-8') as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.kalibrasi', description='kalibrasi juri ala Sekar §2E')
    ap.add_argument('perintah', choices=('kumpul', 'uji', 'ringkas'))
    ap.add_argument('--n', type=int, default=150)
    arg = ap.parse_args(argv)
    if arg.perintah == 'kumpul':
        s = kumpul()
        print('sampel: %d post Indonesia teks dengan median akun' % len(s))
    elif arg.perintah == 'uji':
        from alat.tulis import JURI_KANDIDAT, buat_daftar
        from alat.otak import pencatat_biaya
        h = uji(buat_daftar(JURI_KANDIDAT, pencatat_biaya(db.buka())), arg.n)
        print('diuji: %d post · juri: %s' % (len(h['label']), ', '.join('%s (%d)' % (j, len(v)) for j, v in h['skor'].items())))
    else:
        print(json.dumps(ringkas(), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
