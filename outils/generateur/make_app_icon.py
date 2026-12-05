"""Icône de l'application (AppIcon.icns) à partir du logo Maohi (fond blanc détouré).

Usage : python3 make_app_icon.py <logo.jpg> <AppIcon.icns> [<logo.png pour la doc>]
"""
import io, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def cutout(src, S=1024, body=824):
    """Détoure le carré arrondi du logo et le place au gabarit macOS (824 px dans 1024, ombre)."""
    im = Image.open(src).convert('RGB')
    a = np.asarray(im).astype(int)
    mx, mn = a.max(axis=2), a.min(axis=2)
    cand = ((mx - mn) < 18) & (mn > 150)                     # blanc / gris clair neutre = fond possible
    m = Image.fromarray(np.where(cand, 255, 0).astype('uint8')).copy()
    ImageDraw.floodfill(m, (0, 0), 128)                      # seul le fond relié au bord est « dehors »
    mask = Image.fromarray(((np.asarray(m) != 128) * 255).astype('uint8'))
    mask = mask.filter(ImageFilter.MinFilter(7))              # retire le liseré blanc du JPEG
    mask = mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 127 else 0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))         # anticrénelage
    rgba = im.convert('RGBA'); rgba.putalpha(mask)
    icon = rgba.crop(mask.getbbox()).resize((body, body), Image.LANCZOS)
    m0 = (S - body) // 2
    canvas = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    sh = Image.new('L', (S, S), 0)
    sh.paste(icon.split()[3].point(lambda v: v * 0.45), (m0, m0 + 12))
    canvas.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    canvas.alpha_composite(icon, (m0, m0))
    return canvas

def png(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

def write_icns(img, path):
    def sized(n): return img.resize((n, n), Image.LANCZOS)
    def lit(chan):                                           # RLE « littéral » des formats is32/il32
        out = bytearray()
        for i in range(0, len(chan), 128):
            blk = chan[i:i + 128]; out.append(len(blk) - 1); out += blk
        return bytes(out)
    parts = []
    for n, typ, mtyp in ((16, b'is32', b's8mk'), (32, b'il32', b'l8mk')):
        r, g, b_, a = sized(n).split()
        parts += [(typ, b''.join(lit(c.tobytes()) for c in (r, g, b_))), (mtyp, a.tobytes())]
    for n, typ in ((32, b'ic11'), (64, b'ic12'), (128, b'ic07'), (256, b'ic13'), (256, b'ic08'),
                   (512, b'ic14'), (512, b'ic09'), (1024, b'ic10')):
        parts.append((typ, png(sized(n))))
    body = b''.join(t + struct.pack('>I', len(d) + 8) + d for t, d in parts)
    open(path, 'wb').write(b'icns' + struct.pack('>I', len(body) + 8) + body)

if __name__ == '__main__':
    icon = cutout(sys.argv[1])
    write_icns(icon, sys.argv[2])
    if len(sys.argv) > 3:
        icon.resize((512, 512), Image.LANCZOS).save(sys.argv[3])
