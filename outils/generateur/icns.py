"""Écriture de fichiers .icns (icônes macOS) sans outil Apple."""
import io
import struct

from PIL import Image


def _png(im):
    b = io.BytesIO()
    im.save(b, 'PNG', optimize=True)
    return b.getvalue()


def _rle_literal(chan):
    out = bytearray()
    for i in range(0, len(chan), 128):
        blk = chan[i:i + 128]
        out.append(len(blk) - 1)
        out += blk
    return bytes(out)


def write_icns(img, path, sizes='complet'):
    """img : image RGBA carrée (1024 px de préférence).
    sizes='petit' : 16 à 256 px (icône du menu de saisie) ; 'complet' : jusqu'à 1024 px (application)."""
    img = img.convert('RGBA')

    def sized(n):
        return img.resize((n, n), Image.LANCZOS)
    parts = []
    for n, typ, mtyp in ((16, b'is32', b's8mk'), (32, b'il32', b'l8mk')):
        im = sized(n)
        r, g, b, a = im.split()
        parts += [(typ, b''.join(_rle_literal(c.tobytes()) for c in (r, g, b))), (mtyp, a.tobytes())]
    png_types = [(32, b'ic11'), (64, b'ic12'), (128, b'ic07'), (256, b'ic13')]
    if sizes == 'complet':
        png_types += [(256, b'ic08'), (512, b'ic14'), (512, b'ic09'), (1024, b'ic10')]
    for n, typ in png_types:
        parts.append((typ, _png(sized(n))))
    body = b''.join(t + struct.pack('>I', len(d) + 8) + d for t, d in parts)
    with open(path, 'wb') as f:
        f.write(b'icns' + struct.pack('>I', len(body) + 8) + body)
