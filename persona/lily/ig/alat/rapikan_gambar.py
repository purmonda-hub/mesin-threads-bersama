"""Tutup pita putih di bawah gambar agy (sebagian gambar 9:16 dari agy berisi bingkai lebih pendek + sisa putih di bawah).
Pita diisi warna rata-rata lantai tepat di atasnya, supaya kartu teks tetap duduk di lantai. Hasil: aset/rapi/<id>.jpg;
susun_lily.py memakai aset/rapi bila ada.

  ~/animasi-horor/.venv/bin/python persona/lily/ig/alat/rapikan_gambar.py <folder_episode>
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

PITA_MIN = 40       # piksel; lebih tipis dari ini dibiarkan
CONTOH = 24         # baris di atas pita yang dirata-rata


def pita_bawah(abu):
    n = 0
    for r in range(abu.shape[0] - 1, -1, -1):
        if abu[r].mean() > 238 and abu[r].std() < 6:
            n += 1
        else:
            break
    return n


def main(ep):
    os.makedirs(os.path.join(ep, 'aset', 'rapi'), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(ep, 'aset', 'mentah', 'G*.*'))):
        img = Image.open(f).convert('RGB')
        a = np.asarray(img).copy()
        n = pita_bawah(np.asarray(img.convert('L')).astype(float))
        gid = os.path.splitext(os.path.basename(f))[0]
        if n >= PITA_MIN:
            h = a.shape[0]
            warna = a[h - n - CONTOH:h - n].reshape(-1, 3).mean(axis=0).astype(np.uint8)
            a[h - n:] = warna
            print('%s: pita %d px diisi warna %s' % (gid, n, tuple(int(x) for x in warna)))
        Image.fromarray(a).save(os.path.join(ep, 'aset', 'rapi', gid + '.jpg'), quality=94)


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]))
