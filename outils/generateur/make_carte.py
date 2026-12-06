"""Carte imprimable du clavier Maohi (PDF A4 paysage), dessinée à partir de clavier/Maohi.keylayout.

Usage : python3 make_carte.py <Maohi.keylayout> <carte.pdf> [aperçu.png]
Nécessite Google Chrome (ou Chromium) pour l'impression en PDF, et pdftoppm pour l'aperçu.
"""
import base64
import html
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from klsim import Layout  # noqa: E402

VERSION = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()
LOGO = os.path.join(ROOT, 'docs', 'images', 'logo.png')
APOS = "'"                                  # 'eta : apostrophe droite U+0027, jamais ʻ ni ’

ORANGE, TEAL, BLUE, INK, GREY = '#d9480f', '#0b7f86', '#1c64a8', '#1b2430', '#6b7480'
DEAD_MARK = {'circumflex': '^', 'grave': '`', 'tilde': '~', 'acute': '´', 'macron': '¯', 'diaeresis': '¨'}
HIGHLIGHT = {(33, 'shift'): ORANGE, (21, 'base'): TEAL}     # touche morte macron ; touche du 'eta

# Disposition physique du clavier AZERTY du Mac (ISO) : (code, largeur en unités) ; None = touche de fonction
ROWS = [
    [(10, 1), (18, 1), (19, 1), (20, 1), (21, 1), (23, 1), (22, 1), (26, 1), (28, 1), (25, 1), (29, 1), (27, 1),
     (24, 1), ('⌫', 1.5)],
    [('⇥', 1.5), (12, 1), (13, 1), (14, 1), (15, 1), (17, 1), (16, 1), (32, 1), (34, 1), (31, 1), (35, 1), (33, 1),
     (30, 1), ('RETURN', 1)],
    [('⇪', 1.75), (0, 1), (1, 1), (2, 1), (3, 1), (5, 1), (4, 1), (38, 1), (40, 1), (37, 1), (41, 1), (39, 1),
     (42, 1)],
    [('⇧', 1.25), (50, 1), (6, 1), (7, 1), (8, 1), (9, 1), (11, 1), (45, 1), (46, 1), (43, 1), (44, 1), (47, 1),
     ('⇧ ', 2.25)],
    [('fn', 1), ('control', 1), ('option', 1), ('command', 1.25), (49, 5), ('command ', 1.25), ('option ', 1),
     ('ARROWS', 3)],
]
MOD_LABEL = {'⌫': ('⌫', 'supprimer'), '⇥': ('⇥', 'tab'), '⇪': ('⇪', 'verr. maj'), '⇧': ('⇧', 'maj'),
             '⇧ ': ('⇧', 'maj'), 'fn': ('fn', ''), 'control': ('⌃', 'control'), 'option': ('⌥', 'option'),
             'command': ('⌘', 'command'), 'command ': ('⌘', 'command'), 'option ': ('⌥', 'option')}
U = 100            # une unité de touche dans le dessin SVG


def key_values(L, code):
    def v(held):
        o, st = L.press('none', code, frozenset(held))
        if st != 'none':
            return ('dead', st)
        if not o or any(ord(c) < 0x20 or 0xE000 <= ord(c) <= 0xF8FF for c in o):
            return None
        return o
    return {'base': v(()), 'shift': v(('shift',)), 'opt': v(('option',)), 'shiftopt': v(('shift', 'option'))}


def glyph(x, y, val, size, color, anchor='start', weight=500):
    if val is None:
        return ''
    if isinstance(val, tuple):                 # touche morte : accent en orange, un peu plus bas
        ch = DEAD_MARK[val[1]]
        dy = size * (0.32 if ch in '¯´`¨^~' else 0)
        return (f'<text x="{x:.1f}" y="{y + dy:.1f}" font-size="{size * 1.25:.1f}" fill="{ORANGE}" '
                f'font-weight="700" text-anchor="{anchor}">{html.escape(ch)}</text>')
    if val == ' ':
        return ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.1f}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{html.escape(val)}</text>')


def key_svg(L, code, x, y, w, h):
    pad = 4
    out = []
    kv = key_values(L, code)
    fill, stroke, sw = '#f7f8fa', '#c3c9d2', 2
    for (hc, level), color in HIGHLIGHT.items():
        if hc == code:
            fill, stroke, sw = ('#fff0e6' if color == ORANGE else '#e3f4f4'), color, 5
    out.append(f'<rect x="{x + pad}" y="{y + pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="12" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    if code == 49:
        out.append(f'<text x="{x + w / 2}" y="{y + h * 0.62}" font-size="20" fill="{GREY}" text-anchor="middle">'
                   'espace — avec ⌥ : espace insécable</text>')
        return ''.join(out)
    b, s, o, so = kv['base'], kv['shift'], kv['opt'], kv['shiftopt']
    lx, rx = x + 16, x + w - 16
    top, bot = y + 40, y + h - 20
    letter = isinstance(b, str) and b.isalpha() and len(b) == 1 and s == b.upper() and b != s
    if letter:
        out.append(glyph(lx, y + h * 0.56, s, 40, INK, weight=600))
    else:
        out.append(glyph(lx, top, s, 29, INK))
        out.append(glyph(lx, bot, b, 29, INK))
    out.append(glyph(rx, top, so, 23, BLUE, anchor='end'))
    out.append(glyph(rx, bot, o, 23, BLUE, anchor='end'))
    return ''.join(out)


def mod_svg(name, x, y, w, h):
    pad = 4
    sym, word = MOD_LABEL[name]
    right = name.endswith(' ') or name == '⌫'
    tx = x + w - 16 if right else x + 16
    anchor = 'end' if right else 'start'
    return (f'<rect x="{x + pad}" y="{y + pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="12" fill="#eceef2" '
            f'stroke="#c3c9d2" stroke-width="2"/>'
            f'<text x="{tx}" y="{y + 40}" font-size="22" fill="{GREY}" text-anchor="{anchor}">{html.escape(sym)}</text>'
            f'<text x="{tx}" y="{y + h - 20}" font-size="17" fill="{GREY}" text-anchor="{anchor}">{word}</text>')


def keyboard_svg(L):
    H = U
    parts = []
    for r, row in enumerate(ROWS):
        x = 0
        y = r * H
        for code, wu in row:
            w = wu * U
            if code == 'RETURN':
                # touche Entrée ISO en L : 1 unité en haut, 0,75 en bas
                x0, x1, xb = x + 4, x + w - 4, x + 0.25 * U + 4
                y0, y1, y2 = y + 4, y + H + 4, y + 2 * H - 4
                parts.append(f'<path d="M{x0 + 12},{y0} H{x1 - 12} Q{x1},{y0} {x1},{y0 + 12} V{y2 - 12} '
                             f'Q{x1},{y2} {x1 - 12},{y2} H{xb + 12} Q{xb},{y2} {xb},{y2 - 12} V{y1 + 12} '
                             f'Q{xb},{y1} {xb - 12},{y1} H{x0 + 12} Q{x0},{y1} {x0},{y1 - 12} V{y0 + 12} '
                             f'Q{x0},{y0} {x0 + 12},{y0} Z" fill="#eceef2" stroke="#c3c9d2" stroke-width="2"/>')
                parts.append(f'<text x="{x1 - 14}" y="{y + 40}" font-size="22" fill="{GREY}" '
                             f'text-anchor="end">↩</text>')
                parts.append(f'<text x="{x1 - 14}" y="{y + H + 50}" font-size="15" fill="{GREY}" '
                             f'text-anchor="end">entrée</text>')
            elif code == 'ARROWS':
                kw = U
                hh = H / 2
                for i, (lab, xx, yy, hgt) in enumerate([('←', 0, hh, hh), ('↑', kw, 0, hh), ('↓', kw, hh, hh),
                                                         ('→', 2 * kw, hh, hh)]):
                    parts.append(f'<rect x="{x + xx + 4}" y="{y + yy + 3}" width="{kw - 8}" height="{hgt - 6}" '
                                 f'rx="9" fill="#eceef2" stroke="#c3c9d2" stroke-width="2"/>'
                                 f'<text x="{x + xx + kw / 2}" y="{y + yy + hgt / 2 + 7}" font-size="20" '
                                 f'fill="{GREY}" text-anchor="middle">{lab}</text>')
            elif isinstance(code, str):
                parts.append(mod_svg(code, x, y, w, H))
            else:
                parts.append(key_svg(L, code, x, y, w, H))
            x += w
    width = 14.5 * U
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {width + 4} {5 * H + 4}" '
            f'class="kbd">{"".join(parts)}</svg>')


def legend_svg():
    s = 110
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" class="legend-key">'
            f'<rect x="3" y="3" width="{s - 6}" height="{s - 6}" rx="14" fill="#f7f8fa" stroke="#c3c9d2" stroke-width="2"/>'
            f'<text x="16" y="42" font-size="24" fill="{INK}">⇧</text>'
            f'<text x="16" y="{s - 20}" font-size="15" fill="{INK}">seule</text>'
            f'<text x="{s - 14}" y="42" font-size="24" fill="{BLUE}" text-anchor="end">⇧⌥</text>'
            f'<text x="{s - 14}" y="{s - 18}" font-size="24" fill="{BLUE}" text-anchor="end">⌥</text></svg>')


def kbd(label, color=None):
    style = f' style="border-color:{color};color:{color}"' if color else ''
    return f'<span class="k"{style}>{html.escape(label)}</span>'


def page_html(L):
    logo = base64.b64encode(open(LOGO, 'rb').read()).decode()
    plus = '<span class="op">+</span>'
    then = '<span class="op">puis</span>'
    maj_circ = f'{kbd("Maj", ORANGE)}{plus}{kbd("^", ORANGE)}'
    cards = f'''
<div class="card" style="--c:{ORANGE}">
  <h2>Tārava <small>voyelles longues</small></h2>
  <p>{maj_circ} {then} la voyelle</p>
  <p class="big">ā ē ī ō ū</p>
  <p>{maj_circ} {then} {kbd("Maj")}{plus}la voyelle</p>
  <p class="big">Ā Ē Ī Ō Ū</p>
</div>
<div class="card" style="--c:{TEAL}">
  <h2>{APOS}Eta</h2>
  <p>Touche {kbd(APOS + "  4", TEAL)} toute seule, sans Maj : l'apostrophe droite.</p>
  <p class="big eta">{APOS}</p>
  <p class="ex">Mā{APOS}ohi, {APOS}Ia ora na, fa{APOS}a{APOS}amu</p>
  <p class="note">Si {APOS} devient ’ en tapant : Réglages Système › Clavier › Méthodes de saisie › Modifier…,
  décochez « Utiliser des guillemets courbes et des tirets ».</p>
</div>
<div class="card" style="--c:{ORANGE}">
  <h2>Tréma</h2>
  <p>{maj_circ} deux fois, {then} la voyelle</p>
  <p class="big">ä ë ï ö ü ÿ</p>
  <p>{maj_circ} {then} {kbd("espace")} → ¯</p>
</div>
<div class="card" style="--c:{BLUE}">
  <h2>Accents français</h2>
  <p>{kbd("^")} {then} la voyelle → â ê î ô û</p>
  <p>{kbd("`")} {then} la voyelle → à è ù</p>
  <p>{kbd("⌥")}{plus}{kbd("N")} {then} n → ñ</p>
  <p>{kbd("⇪")} verr. maj → É È Ç À Ù</p>
</div>'''
    return f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Carte du clavier Maohi</title>
<style>
@page {{ size: A4 landscape; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; }}
body {{ font-family: Inter, "DejaVu Sans", sans-serif; font-feature-settings: "cv08" 1; color: {INK}; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 297mm; height: 210mm; padding: 9mm 12mm 7mm; display: flex; flex-direction: column; }}
header {{ display: flex; align-items: center; gap: 5mm; }}
header img {{ width: 21mm; height: 21mm; }}
header .titles {{ flex: 1; }}
h1 {{ font-size: 21pt; margin: 0; letter-spacing: -0.2pt; }}
header .sub {{ font-size: 10.5pt; color: {GREY}; margin-top: 1mm; }}
.legend {{ display: flex; align-items: center; gap: 3mm; font-size: 8.5pt; color: {GREY}; line-height: 1.45; }}
.legend-key {{ width: 15mm; height: 15mm; }}
.legend b.o {{ color: {ORANGE}; }} .legend b.b {{ color: {BLUE}; }}
.kbd {{ width: 100%; margin-top: 5mm; font-family: Inter, "DejaVu Sans", sans-serif; font-feature-settings: "cv08" 1; }}
.cards {{ display: grid; grid-template-columns: 1.1fr 1fr 1fr 1fr; gap: 4mm; margin-top: 6mm; }}
.card {{ border: 0.4mm solid #dde1e7; border-top: 1.4mm solid var(--c); border-radius: 3mm; padding: 3mm 3.5mm 3.5mm; font-size: 10pt; }}
.card h2 {{ font-size: 12pt; margin: 0 0 1.5mm; color: var(--c); }}
.card h2 small {{ font-size: 8.5pt; color: {GREY}; font-weight: 500; }}
.card p {{ margin: 1.2mm 0; line-height: 1.5; }}
.card .big {{ font-size: 17pt; font-weight: 600; letter-spacing: 1pt; margin: 0.5mm 0 1.5mm; color: {INK}; }}
.card .big.eta {{ font-size: 34pt; line-height: 0.8; margin: 1mm 0 0; color: {TEAL}; }}
.card .ex {{ font-size: 10.5pt; font-weight: 600; }}
.card .note {{ font-size: 7.6pt; color: {GREY}; line-height: 1.35; margin: 1.5mm 0 0; }}
.k {{ display: inline-block; min-width: 5.2mm; padding: 0.2mm 1.4mm; border: 0.35mm solid #9aa3ae; border-bottom-width: 0.7mm;
      border-radius: 1.2mm; font-weight: 600; text-align: center; background: #fff; line-height: 1.35; white-space: pre; }}
.op {{ color: {GREY}; margin: 0 0.8mm; font-size: 8.5pt; }}
footer {{ margin-top: auto; display: flex; justify-content: space-between; font-size: 8pt; color: {GREY}; }}
</style></head><body>
<div class="page">
<header>
  <img src="data:image/png;base64,{logo}" alt="">
  <div class="titles">
    <h1>Carte du clavier Maohi</h1>
    <div class="sub">Clavier tahitien pour macOS, sur la base du clavier AZERTY du Mac (MacBook, iMac, Magic Keyboard)</div>
  </div>
  <div class="legend">{legend_svg()}<div>Coin gauche : sans touche et avec <b>Maj ⇧</b><br>
    Coin droit, <b class="b">en bleu</b> : avec <b class="b">Option ⌥</b><br>
    <b class="o">En orange</b> : touche morte, à taper <i>avant</i> la lettre</div></div>
</header>
{keyboard_svg(L)}
<div class="cards">{cards}</div>
<footer><span>Clavier Maohi {VERSION} pour macOS — HOOMANA MEDIA - Fait avec passion en Polynésie</span>
<span>Clavier à l'écran : menu de saisie › Afficher le visualiseur de clavier</span></footer>
</div></body></html>'''


def chrome():
    for c in ('google-chrome', 'chromium', 'chromium-browser',
              '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'):
        p = shutil.which(c) or (c if os.path.exists(c) else None)
        if p:
            return p
    sys.exit('Google Chrome est nécessaire pour fabriquer la carte PDF.')


def main(argv):
    L = Layout(argv[1])
    pdf = os.path.abspath(argv[2])
    tmp = tempfile.mkdtemp(prefix='maohi-carte-')
    src = os.path.join(tmp, 'carte.html')
    with open(src, 'w', encoding='utf-8') as f:
        f.write(page_html(L))
    subprocess.run([chrome(), '--headless', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf}', 'file://' + src], check=True, capture_output=True)
    if len(argv) > 3:
        png = os.path.abspath(argv[3])
        subprocess.run(['pdftoppm', '-png', '-r', '110', '-singlefile', pdf, png[:-4]], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('carte générée :', pdf)


if __name__ == '__main__':
    main(sys.argv)
