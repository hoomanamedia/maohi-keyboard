"""Icônes du menu de saisie (Maohi.icns, Maohi-PC.icns), placées à côté des .keylayout.

Les dispositions sont installées en fichiers .keylayout isolés (macOS 27 ignore les bundles) :
macOS ne peut donc pas les teinter selon le mode clair/sombre. Les icônes sont en couleur,
lisibles sur les deux : carré arrondi bleu (clavier Mac) ou corail (clavier PC) avec un « ā » blanc.
"""
import io, os, struct, sys
from PIL import Image, ImageDraw, ImageFont

FONTS = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/Library/Fonts/DejaVuSans-Bold.ttf',
         '/System/Library/Fonts/Supplemental/Arial Bold.ttf']
FONT = next((f for f in FONTS if os.path.exists(f)), FONTS[0])
COLORS = {'Maohi': ((11, 42, 91), (14, 116, 144)),          # bleu nuit -> turquoise (logo)
          'Maohi-PC': ((194, 65, 12), (234, 88, 12))}     # corail (logo)

def master(top, bottom, S=512):
    grad = Image.new('RGBA', (S, S))
    d = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    mask = Image.new('L', (S, S), 0)
    pad = S * 0.06
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad + S * 0.04, S - pad, S - pad - S * 0.04], S * 0.2, fill=255)
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, int(S * 0.62))
    l, t, r, b = d.textbbox((0, 0), 'ā', font=font)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), 'ā', font=font, fill=(255, 255, 255, 255))
    return img

def png(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

def lit(chan):
    out = bytearray()
    for i in range(0, len(chan), 128):
        blk = chan[i:i + 128]; out.append(len(blk) - 1); out += blk
    return bytes(out)

def icns(img, path):
    parts = []
    for n, typ, mtyp in ((16, b'is32', b's8mk'), (32, b'il32', b'l8mk')):
        r, g, b_, a = img.resize((n, n), Image.LANCZOS).split()
        parts += [(typ, b''.join(lit(c.tobytes()) for c in (r, g, b_))), (mtyp, a.tobytes())]
    for n, typ in ((32, b'ic11'), (64, b'ic12'), (128, b'ic07')):
        parts.append((typ, png(img.resize((n, n), Image.LANCZOS))))
    body = b''.join(t + struct.pack('>I', len(d) + 8) + d for t, d in parts)
    open(path, 'wb').write(b'icns' + struct.pack('>I', len(body) + 8) + body)

if __name__ == '__main__':
    out = sys.argv[1]
    for name, (top, bottom) in COLORS.items():
        if os.path.exists(f'{out}/{name}.keylayout'):      # une icône par disposition présente
            icns(master(top, bottom), f'{out}/{name}.icns')
