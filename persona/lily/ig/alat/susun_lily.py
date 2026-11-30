"""Susun render/timeline.json Reels Lily dari adegan.json + audio/kata.json + audio/vo_segmen_waktu.json episode.

  python3 persona/lily/ig/alat/susun_lily.py <folder_episode>

adegan.json: {"sorot": ["kata", ...], "label_ai": "...", "adegan": [
   {"id": "A01", "seg": ["S01"], "gambar": "G01" | null, "warna": "#F6D6C4", "kamera": "masuk|mundur|kiri|kanan|diam",
    "tempel": [{"jenis": "chip|judul|chat|lencana", "teks": "...", "pada": ["S08", "inget"] | ["S08"], "sampai": ["S09"] | null, ...}]}]}
- Adegan mulai di awal segmen pertamanya (dikurangi jeda) dan berakhir saat adegan berikutnya mulai; adegan terakhir sampai durasi VO.
- "pada": [seg, kata] = saat kata itu mulai diucapkan (pencocokan tanpa tanda baca, kemunculan pertama); [seg] = awal segmen.
- "sampai": tempelan hilang di awal segmen itu; kosong = sampai adegan selesai.
- Kartu karaoke: maks 5 kata, dipecah di tanda baca akhir kalimat/koma bila kartu sudah >= 3 kata; kata di "sorot" diberi stabilo.
"""
import json
import os
import re
import shutil
import sys

KAMERA = {
    'masuk': ([1.0, 0, 0], [1.08, 0, -20]),
    'mundur': ([1.1, 0, -30], [1.0, 0, 0]),
    'kiri': ([1.08, 30, 0], [1.08, -30, 0]),
    'kanan': ([1.08, -30, 0], [1.08, 30, 0]),
    'diam': ([1.02, 0, 0], [1.03, 0, 0]),
}
MAKS_KATA = 5
BUNYI = os.path.expanduser('~/lily-reels/bunyi')     # pop.wav, whoosh.wav, ding.wav (dibuat sendiri), notif.mp3 (bank horor)
BUNYI_TEMPEL = {'chip': ('pop.wav', 0.5), 'lencana': ('pop.wav', 0.5), 'judul': ('ding.wav', 0.45), 'chat': ('notif.mp3', 0.55)}


def norm(k):
    return re.sub(r'[^a-z0-9]', '', k.lower())


def gambar_ada(ep, gid):
    for folder in ('rapi', 'mentah'):          # rapi = hasil rapikan_gambar.py (pita putih agy ditutup)
        for e in ('.jpg', '.jpeg', '.png', '.webp'):
            if os.path.exists(os.path.join(ep, 'aset', folder, gid + e)):
                return 'aset/%s/%s%s' % (folder, gid, e)
    return None


def kartu(kata, sorot):
    hasil, isi = [], []
    for i, k in enumerate(kata):
        isi.append(k)
        akhir = i == len(kata) - 1 or kata[i + 1]['seg'] != k['seg']
        jeda = not akhir and kata[i + 1]['mulai'] - k['selesai'] > 0.35
        tanda = re.search(r'[.!?,]["”]?$', k['kata']) and len(isi) >= 3
        if akhir or jeda or tanda or len(isi) >= MAKS_KATA:
            hasil.append(isi)
            isi = []
    keluar = []
    for j, isi in enumerate(hasil):
        selesai = hasil[j + 1][0]['mulai'] if j + 1 < len(hasil) else isi[-1]['selesai'] + 1.2
        selesai = min(selesai, isi[-1]['selesai'] + 1.0)
        keluar.append({'mulai': round(isi[0]['mulai'] - 0.05, 3), 'selesai': round(selesai, 3),
                       'kata': [{'k': k['kata'], 'm': k['mulai'], 's': k['selesai'], 'sorot': norm(k['kata']) in sorot}
                                for k in isi]})
    return keluar


def main(ep):
    ep = os.path.abspath(ep)
    cfg = json.load(open(os.path.join(ep, 'adegan.json'), encoding='utf-8'))
    kata = json.load(open(os.path.join(ep, 'audio', 'kata.json'), encoding='utf-8'))
    vw = json.load(open(os.path.join(ep, 'audio', 'vo_segmen_waktu.json'), encoding='utf-8'))
    seg = {s['id']: s for s in vw['segmen']}

    def waktu(pada):
        if len(pada) == 1:
            return seg[pada[0]]['mulai']
        cari = norm(pada[1])
        for k in kata:
            if k['seg'] == pada[0] and norm(k['kata']) == cari:
                return k['mulai']
        raise SystemExit('kata %r tidak ada di segmen %s' % (pada[1], pada[0]))

    adegan = []
    for i, a in enumerate(cfg['adegan']):
        mulai = 0.0 if i == 0 else seg[a['seg'][0]]['mulai'] - 0.15
        adegan.append(dict(a, mulai=round(mulai, 3)))
    for i, a in enumerate(adegan):
        a['selesai'] = adegan[i + 1]['mulai'] if i + 1 < len(adegan) else vw['durasi']
    keluar = []
    for a in adegan:
        src = gambar_ada(ep, a['gambar']) if a.get('gambar') else None
        if a.get('gambar') and not src:
            raise SystemExit('gambar %s belum ada' % a['gambar'])
        tempel = []
        for t in a.get('tempel', []):
            t = dict(t)
            t['mulai'] = round(waktu(t.pop('pada')), 3)
            sampai = t.pop('sampai', None)
            t['selesai'] = round(waktu(sampai) - 0.1 if sampai else a['selesai'], 3)
            tempel.append(t)
        tokoh = []
        lap_json = os.path.join(ep, 'aset', 'lapisan', 'lapisan.json')
        lap = json.load(open(lap_json, encoding='utf-8')) if os.path.exists(lap_json) else {}
        for k in a.get('tokoh', []):
            k = dict(k)
            k['pose'] = [dict(lap[p['id']], t=round(waktu(p['pada']) if p.get('pada') else a['mulai'], 3)) for p in k['pose']]
            tokoh.append(k)
        dari, ke = KAMERA[a.get('kamera', 'masuk')]
        keluar.append({'id': a['id'], 'gambar': src, 'warna': a.get('warna', '#F8E6D8'), 'mulai': a['mulai'],
                       'selesai': round(a['selesai'], 3), 'kamera': {'dari': dari, 'ke': ke}, 'tempel': tempel, 'tokoh': tokoh})
    # bunyi: whoosh saat sobekan adegan, pop/ding/notif saat tempelan muncul (pelajaran v1 "boring": 20 jeda hening)
    os.makedirs(os.path.join(ep, 'audio', 'bunyi'), exist_ok=True)
    for f in os.listdir(BUNYI):
        if not os.path.exists(os.path.join(ep, 'audio', 'bunyi', f)):
            shutil.copy(os.path.join(BUNYI, f), os.path.join(ep, 'audio', 'bunyi', f))
    bunyi = [{'src': 'audio/bunyi/whoosh.wav', 't': round(max(0, a['mulai'] - 0.4), 3), 'volume': 0.35} for a in keluar[1:]]
    for a in keluar:
        for t in a['tempel']:
            f, v = BUNYI_TEMPEL[t['jenis']]
            bunyi.append({'src': 'audio/bunyi/' + f, 't': t['mulai'], 'volume': v})
    for a in keluar:
        for k in a.get('tokoh', []):
            for p in k['pose'][1:]:
                bunyi.append({'src': 'audio/bunyi/pop.wav', 't': p['t'], 'volume': 0.3})
    musik = None
    if cfg.get('musik'):
        src = cfg['musik']['src']
        tujuan = os.path.join(ep, 'audio', os.path.basename(src))
        if not os.path.exists(tujuan):
            shutil.copy(os.path.expanduser(src), tujuan)
        musik = {'src': 'audio/' + os.path.basename(src), 'volume': cfg['musik'].get('volume', 0.14)}
    sorot = {norm(s) for s in cfg.get('sorot', [])}
    tl = {'fps': 30, 'lebar': 1080, 'tinggi': 1920, 'durasi': vw['durasi'], 'vo': 'audio/vo.wav',
          'label_ai': cfg.get('label_ai', ''), 'adegan': keluar, 'teks': kartu(kata, sorot), 'bunyi': bunyi}
    if musik:
        tl['musik'] = musik
    os.makedirs(os.path.join(ep, 'render'), exist_ok=True)
    json.dump(tl, open(os.path.join(ep, 'render', 'timeline.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('adegan %d | kartu teks %d | durasi %.1f dtk' % (len(keluar), len(tl['teks']), tl['durasi']))


if __name__ == '__main__':
    main(sys.argv[1])
