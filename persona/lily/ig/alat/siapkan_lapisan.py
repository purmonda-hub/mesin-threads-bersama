"""Tokoh berlatar MAGENTA -> lapisan PNG transparan yang siap digerakkan di komposisi Lily.

  ~/animasi-horor/.venv/bin/python -I persona/lily/ig/alat/siapkan_lapisan.py <folder_episode> L01 L02 ...

Latar magenta (#FF00FF), bukan hijau: celana Lily hijau sage ikut terhapus oleh kunci hijau (uji 26 Nov). Magenta aman untuk palet
Lily & suami (krem, pink kusam, biru muda, abu, kulit). Dua lapis kunci, pola sama dengan potong_hijau.py proyek horor:
1. ketat: m = min(R, B) - G; >= 60 transparan, <= 18 utuh, di antaranya tepi lembut;
2. longgar terhubung tepi: m > 10 yang tersambung ke tepi gambar ikut jadi latar (bayangan/gradasi latar).
Sisa magenta di tepi ditekan (R dan B dipangkas ke G + 40). Lalu dipangkas ke kotak tokoh -> aset/lapisan/<id>.png dan
aset/lapisan/lapisan.json: {id: {"src", "lebar", "tinggi", "kaki_x"}}; kaki_x = tengah kaki (0..1), jangkar saat ganti pose.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def potong(masuk):
    a = np.asarray(Image.open(masuk).convert('RGB')).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.minimum(r, b) - g
    alfa = np.clip((60 - m) / (60 - 18), 0, 1)
    label, _ = ndimage.label(m > 10)
    tepi = set(np.unique(np.concatenate([label[0], label[-1], label[:, 0], label[:, -1]]))) - {0}
    alfa[np.isin(label, list(tepi))] = 0
    alfa = np.asarray(Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.int16)
    batas = g + 40
    tepi_tokoh = ndimage.binary_dilation(alfa < 128, iterations=3)       # peredam sisa magenta hanya di tepi (kaos pink utuh)
    r2 = np.where(tepi_tokoh, np.minimum(r, batas), r)
    b2 = np.where(tepi_tokoh, np.minimum(b, batas), b)
    keluar = np.dstack([r2, g, b2, alfa]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(keluar, 'RGBA')


def main(ep, ids):
    folder = os.path.join(ep, 'aset', 'lapisan')
    os.makedirs(folder, exist_ok=True)
    jalur_data = os.path.join(folder, 'lapisan.json')
    data = json.load(open(jalur_data, encoding='utf-8')) if os.path.exists(jalur_data) else {}
    for gid in ids:
        img = potong(os.path.join(ep, 'aset', 'mentah', gid + '.jpg'))
        alfa = np.asarray(img)[..., 3] > 40
        ys, xs = np.nonzero(alfa)
        img = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        img.save(os.path.join(folder, gid + '.png'))
        a = np.asarray(img)[..., 3] > 40
        kaki = np.nonzero(a[int(a.shape[0] * 0.96):])[1]
        data[gid] = {'src': 'aset/lapisan/%s.png' % gid, 'lebar': img.width, 'tinggi': img.height,
                     'kaki_x': round(float(kaki.mean()) / img.width, 4) if kaki.size else 0.5}
        print(gid, data[gid], 'utuh %.1f%%' % (100 * a.mean()))
    json.dump(data, open(jalur_data, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2:])
