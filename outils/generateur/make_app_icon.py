"""Icône de l'application « Installer Maohi » et logo de la documentation, à partir du logo
sources/logo/logo-maohi.jpg (carré arrondi sur fond blanc).

Usage : python3 make_app_icon.py <AppIcon.icns> <logo.png pour la documentation>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from icns import write_icns  # noqa: E402

LOGO = os.path.join(ROOT, 'sources', 'logo', 'logo-maohi.jpg')


def clean_logo():
    """Détoure le logo (carré arrondi sur fond blanc, avec une ombre grise) et le recadre.

    Le fond et l'ombre sont des gris peu saturés reliés au bord de l'image : on les remplit depuis
    le bord ; tout ce qui reste (le carré arrondi et son liseré cyan) est gardé. Le bord est ensuite
    adouci pour éviter les marches et le liseré blanc."""
    im = Image.open(LOGO).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    mn, mx = a.min(2), a.max(2)
    neutral = ((mx - mn) <= 24) & (mn >= 140)          # blanc du fond et gris de l'ombre
    m = Image.fromarray(np.where(neutral, 255, 0).astype(np.uint8)).copy()   # copie modifiable
    w, h = m.size
    seeds = ([(x, 0) for x in range(0, w, 8)] + [(x, h - 1) for x in range(0, w, 8)] +
             [(0, y) for y in range(0, h, 8)] + [(w - 1, y) for y in range(0, h, 8)])
    for c in seeds:
        if m.getpixel(c) == 255:
            ImageDraw.floodfill(m, c, 128, thresh=0)
    body = np.asarray(m) != 128
    mask = Image.fromarray(np.where(body, 255, 0).astype(np.uint8))
    mask = mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.6))
    out = im.convert('RGBA')
    out.putalpha(mask)
    ys, xs = np.where(body)
    return out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def app_icon(logo, S=1024, body=824):
    """Grille des icônes macOS : carré de 824 px dans 1024 px, avec une ombre portée douce."""
    lg = logo.resize((body, body), Image.LANCZOS)
    off = (S - body) // 2
    shadow_a = Image.new('L', (S, S), 0)
    shadow_a.paste(lg.getchannel('A').point(lambda v: v * 0.45), (off, off + 12))
    shadow_a = shadow_a.filter(ImageFilter.GaussianBlur(16))
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    img.paste((0, 0, 0, 255), (0, 0), shadow_a)
    img.alpha_composite(lg, (off, off))
    return img


if __name__ == '__main__':
    logo = clean_logo()
    write_icns(app_icon(logo), sys.argv[1], sizes='complet')
    if len(sys.argv) > 2:
        logo.resize((512, 512), Image.LANCZOS).save(sys.argv[2], optimize=True)
    print('icône de l\'application et logo générés')
