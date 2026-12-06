"""Icône du clavier dans le menu de saisie (clavier/Maohi.icns) : carré bleu arrondi avec un ā blanc.

Usage : python3 make_icons.py <dossier de sortie> [aperçu.png]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from icns import write_icns  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TOP, BOTTOM = (10, 50, 98), (14, 110, 140)          # bleus du logo


def master(S=1024):
    grad = Image.new('RGBA', (S, S))
    px = grad.load()
    for y in range(S):
        t = y / (S - 1)
        c = tuple(round(TOP[i] + (BOTTOM[i] - TOP[i]) * t) for i in range(3)) + (255,)
        for x in range(S):
            px[x, y] = c
    mask = Image.new('L', (S, S), 0)
    box = (S * 0.06, S * 0.10, S * 0.94, S * 0.90)
    ImageDraw.Draw(mask).rounded_rectangle(box, S * 0.2, fill=255)
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, int(S * 0.62))
    txt = 'ā'
    left, top, right, bottom = d.textbbox((0, 0), txt, font=font)
    x = (S - (right - left)) / 2 - left
    y = (S - (bottom - top)) / 2 - top
    d.text((x, y), txt, font=font, fill=(255, 255, 255, 255))
    return img


if __name__ == '__main__':
    out = sys.argv[1]
    im = master()
    write_icns(im, os.path.join(out, 'Maohi.icns'), sizes='petit')
    if len(sys.argv) > 2:
        im.resize((128, 128), Image.LANCZOS).save(sys.argv[2])
    print('icône du clavier générée')
