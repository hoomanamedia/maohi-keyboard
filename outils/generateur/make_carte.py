"""Carte imprimable du clavier Maohi (PDF A4 paysage, une page par disposition).

Toutes les touches et tous les exemples sont calculés à partir des fichiers .keylayout
(simulation de frappe) : la carte ne peut pas diverger du clavier réel.
Usage : python3 make_carte.py <dossier des .keylayout> <logo.png> <sortie.pdf>
Nécessite Google Chrome / Chromium pour l'export PDF.
"""
import base64, html, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from klsim import Layout

ROOT = Path(__file__).resolve().parents[2]
VERSION = (ROOT / 'VERSION').read_text().strip()

ROWS = [
    [10, 18, 19, 20, 21, 23, 22, 26, 28, 25, 29, 27, 24, ('⌫', 2)],
    [('⇥', 1.5), 12, 13, 14, 15, 17, 16, 32, 34, 31, 35, 33, 30, ('↩', 1.5, 'ret-top')],
    [('⇪', 1.75), 0, 1, 2, 3, 5, 4, 38, 40, 37, 41, 39, 42, ('', 1.25, 'ret-bot')],
    [('⇧', 1.25), 50, 6, 7, 8, 9, 11, 45, 46, 43, 47, 44, ('⇧', 2.75)],
]
BOTTOM = {
    'mac': [('fn', 1), ('ctrl', 1), ('⌥', 1, 'mod'), ('⌘', 1.25), ('espace', 5.5, 'space'), ('⌘', 1.25), ('⌥', 1, 'mod'), ('', 3, 'arrows')],
    'pc':  [('ctrl', 1.25), ('⊞', 1.25), ('alt = ⌥', 1.25, 'mod'), ('espace', 6.25, 'space'), ('altgr = ⌥', 1.25, 'mod'),
            ('⊞', 1.25), ('☰', 1.25), ('ctrl', 1.25)],
}
# Légendes « tahitiennes » mises en valeur : (code, couche)
HIGHLIGHT = {'mac': {(33, 'shift'), (21, 'opt')}, 'pc': {(33, 'shift'), (21, 'sopt'), (10, 'shift')}}
LAYERS = {'base': (), 'shift': ('shift',), 'opt': ('option',), 'sopt': ('shift', 'option')}
TERM = {'circumflex': '^', 'grave': '`', 'tilde': '~', 'acute': '´', 'macron': '¯', 'diaeresis': '¨'}

def out(L, code, layer):
    o, st = L.press('none', code, frozenset(LAYERS[layer]))
    if st != 'none': return ('dead', TERM[st])
    if not o or ord(o[0]) < 0x20 or o == '' or o in (' ', ' '): return None
    return o

def find(L, ch):
    for layer in ('base', 'shift', 'opt', 'sopt'):
        for code in range(51):
            if out(L, code, layer) == ch: return (code, LAYERS[layer])
    raise ValueError(ch)

def dead(L, accent):
    for layer in ('base', 'shift', 'opt', 'sopt'):
        for code in range(51):
            if out(L, code, layer) == ('dead', accent): return (code, LAYERS[layer])
    raise ValueError(accent)

def compose(L, keys, chars):
    """Tape <touches mortes> + chaque caractère et renvoie le résultat (vérifie la disposition)."""
    res = []
    for c in chars:
        s, _ = L.type_seq(list(keys) + [find(L, c)])
        res.append(s)
    return ' '.join(res)

def legend(item, cls, hl):
    if item is None: return ''
    extra = ' hl' if hl else ''
    if isinstance(item, tuple):
        dy = {'^': .28, '`': .38, '´': .38, '¯': .5, '¨': .38, '~': .02}.get(item[1], .3)
        return f'<span class="lg {cls} dead{extra}"><i style="transform:translateY({dy}em)">{html.escape(item[1])}</i></span>'
    return f'<span class="lg {cls}{extra}">{html.escape(item)}</span>'

def key_html(L, kind, code, w):
    b, s, o, so = (out(L, code, l) for l in ('base', 'shift', 'opt', 'sopt'))
    hl = HIGHLIGHT[kind]
    tahiti = any((code, l) in hl for l in LAYERS)
    letter = isinstance(b, str) and len(b) == 1 and b.isalpha() and b.isascii() and s == b.upper()
    parts = []
    if letter:
        parts.append(f'<span class="lg letter">{b.upper()}</span>')
    else:
        parts.append(legend(s, 'tl', (code, 'shift') in hl))
        parts.append(legend(b, 'bl', (code, 'base') in hl))
    parts.append(legend(so, 'tr', (code, 'sopt') in hl))
    parts.append(legend(o, 'br', (code, 'opt') in hl))
    return f'<div class="key{" tahiti" if tahiti else ""}" style="--w:{w}">{"".join(parts)}</div>'

U, GAP = 18.0, 1.1   # mm : pas d'une touche, espace entre touches

def iso_return():
    W, H, x0, ht, r = 1.5 * U - GAP, 2 * U - GAP, 0.25 * U, U - GAP, 2.0
    d = (f'M{r},0 H{W-r} Q{W},0 {W},{r} V{H-r} Q{W},{H} {W-r},{H} H{x0+r} Q{x0},{H} {x0},{H-r} '
         f'V{ht} H{r} Q0,{ht} 0,{ht-r} V{r} Q0,0 {r},0 Z')
    return (f'<div class="retslot" style="--w:1.5"><svg width="{W}mm" height="{H}mm" viewBox="-0.3 -0.3 {W+0.6} {H+0.6}">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/>'
            '<stop offset="1" stop-color="#f1f5f9"/></linearGradient></defs>'
            f'<path d="{d}" fill="url(#g)" stroke="#cbd5e1" stroke-width="0.3"/></svg><span>↩</span></div>')

def special_html(label, w, cls=''):
    if cls == 'ret-top': return iso_return()
    if cls == 'ret-bot': return f'<div class="retslot" style="--w:{w}"></div>'
    if cls == 'arrows':
        return (f'<div class="arrows" style="--w:{w}"><div class="key sp" style="--w:1">←</div>'
                '<div class="updown"><div class="key sp half">↑</div><div class="key sp half">↓</div></div>'
                '<div class="key sp" style="--w:1">→</div></div>')
    return f'<div class="key sp {cls}" style="--w:{w}"><span>{html.escape(label)}</span></div>'

def keyboard(L, kind):
    rows = []
    for r in ROWS + [BOTTOM[kind]]:
        cells = []
        for k in r:
            if isinstance(k, int): cells.append(key_html(L, kind, k, 1))
            else: cells.append(special_html(k[0], k[1], k[2] if len(k) > 2 else ''))
        rows.append(f'<div class="row">{"".join(cells)}</div>')
    return f'<div class="kbd">{"".join(rows)}</div>'

def cards(L, kind):
    mk = dead(L, '¯')
    circ = dead(L, '^'); grave = dead(L, '`'); tilde = dead(L, '~')
    tarava = compose(L, [mk], 'aeiou'); tarava_up = compose(L, [mk], 'AEIOU')
    eta_m = compose(L, [mk], "'")
    trema = compose(L, [mk, mk], 'eiuaoy')
    circ_s = compose(L, [circ], 'aeiou'); grave_s = compose(L, [grave], 'aeiou'); tilde_s = compose(L, [tilde], 'nao')
    if kind == 'mac':
        eta_keys = '<b>⌥</b> + <b>\'</b> &nbsp;(touche 4)'
        caps = 'Verr. Maj donne les capitales accentuées : ' + ' '.join(
            L.press('none', c, frozenset({'caps'}))[0] for c in (19, 26, 25, 29, 39))
        others = [('^ puis voyelle', circ_s), ('` (touche à gauche de ↩) puis voyelle', grave_s),
                  ('⌥ N puis n a o', tilde_s), ('⌥ espace', 'espace insécable')]
        sym = '@ # en haut à gauche · € = ⌥ $ · | = ⌥ Maj L · \\ = ⌥ Maj : · { } = ⌥ ( ) · [ ] = ⌥ Maj ( )'
    else:
        eta_keys = '<b>Maj</b> + <b>²</b> &nbsp;ou&nbsp; <b>⌥ Maj</b> + <b>\'</b>'
        caps = 'Verr. Maj donne les chiffres, comme sous Windows.'
        others = [('^ puis voyelle', circ_s), ('⌥ è puis voyelle', grave_s), ('⌥ é puis n a o', tilde_s)]
        sym = 'La touche ⌥ (alt / altgr) remplace AltGr : ⌥ à = @ · ⌥ " = # · ⌥ E = € · ⌥ ( = [ · ⌥ - = |'
    oth = ''.join(f'<div class="ex"><span class="how">{html.escape(a)}</span><span class="res">{html.escape(b)}</span></div>'
                  for a, b in others)
    return f'''
    <div class="cards">
      <div class="card main"><h3>Tārava</h3><div class="how"><b>Maj</b> + <b>^</b> &nbsp;puis la voyelle</div>
        <div class="big">{tarava}</div><div class="big sm">{tarava_up}</div><div class="note">Maj sur la voyelle pour la majuscule</div></div>
      <div class="card main"><h3>ʻEta</h3><div class="how">{eta_keys}</div><div class="big eta">{eta_m}</div>
        <div class="note">ou <b>Maj</b> + <b>^</b> puis <b>'</b> &nbsp;·&nbsp; ex. : Māʻohi, ʻIa ora na</div></div>
      <div class="card"><h3>Tréma</h3><div class="how"><b>Maj</b> + <b>^</b> deux fois, puis la voyelle</div>
        <div class="big">{trema}</div><div class="note">Maj + ^ puis espace donne ¯</div></div>
      <div class="card"><h3>Autres accents</h3>{oth}<div class="note">{html.escape(caps)}</div></div>
    </div>
    <div class="sym">{html.escape(sym)}</div>'''

CSS = '''
@page { size: A4 landscape; margin: 10mm 12mm; }
* { box-sizing: border-box; }
body { margin: 0; font-family: Inter, "DejaVu Sans", sans-serif; color: #0b1f3f; }
.page { height: 189mm; display: flex; flex-direction: column; page-break-after: always; }
.page:last-child { page-break-after: auto; }
header { display: flex; align-items: center; gap: 5mm; margin-bottom: 4mm; }
header img { width: 19mm; height: 19mm; }
header h1 { font-size: 21pt; margin: 0; letter-spacing: -0.3px; }
header h1 span { color: #0e7490; font-weight: 600; }
header p { margin: 1mm 0 0; font-size: 9.5pt; color: #475569; }
.legend { margin-left: auto; display: flex; gap: 4mm; align-items: center; font-size: 7.5pt; color: #475569; }
.legend .key { --w: 1; width: 17mm; height: 17mm; }
.legend .lg { font-size: 7.5pt; color: #475569; }
.legend .sw { display: inline-block; width: 4mm; height: 4mm; border-radius: 1mm; vertical-align: middle; margin-right: 1mm; }
.kbd { --u: 18mm; --gap: 1.1mm; margin-top: 2mm; display: flex; flex-direction: column; gap: var(--gap); align-self: center; }
.row { display: flex; gap: var(--gap); }
.key { position: relative; width: calc(var(--u) * var(--w) - var(--gap)); height: calc(var(--u) - var(--gap));
       border: 0.3mm solid #cbd5e1; border-radius: 2mm; background: linear-gradient(#ffffff, #f1f5f9);
       box-shadow: 0 0.5mm 0 #cbd5e1; }
.key.sp { display: flex; align-items: center; justify-content: center; color: #94a3b8; font-size: 9pt; background: #f8fafc; }
.key.sp.mod { color: #0e7490; font-weight: 600; border-color: #67e8f9; background: #ecfeff; }
.key.sp.space span { font-size: 8pt; }
.retslot { position: relative; width: calc(var(--u) * var(--w) - var(--gap)); height: calc(var(--u) - var(--gap)); }
.retslot svg { position: absolute; top: 0; left: 0; z-index: 2; overflow: visible; }
.retslot span { position: absolute; z-index: 3; top: 50%; left: 50%; transform: translate(-50%, -50%); color: #94a3b8; font-size: 9pt; }
.arrows { display: flex; gap: var(--gap); width: calc(var(--u) * var(--w)); align-items: flex-end; }
.arrows .key { height: calc(var(--u) * 0.5 - var(--gap)); }
.updown { display: flex; flex-direction: column; gap: 0.4mm; }
.updown .half { width: calc(var(--u) - var(--gap)); height: calc(var(--u) * 0.5 - var(--gap) - 0.2mm); }
.key.tahiti { background: linear-gradient(#fff7ed, #ffedd5); border-color: #fb923c; box-shadow: 0 0.5mm 0 #fdba74; }
.lg { position: absolute; line-height: 1; font-size: 11pt; font-weight: 500; }
.lg.tl { top: 1.6mm; left: 2mm; } .lg.bl { bottom: 2mm; left: 2mm; }
.lg.tr { top: 1.8mm; right: 1.8mm; font-size: 7.5pt; color: #0e7490; }
.lg.br { bottom: 2.1mm; right: 1.8mm; font-size: 7.5pt; color: #0e7490; }
.lg.letter { top: 50%; left: 2.4mm; transform: translateY(-50%); font-size: 14pt; font-weight: 600; }
.lg.dead { border: 0.3mm solid #f97316; border-radius: 50%; width: 5mm; height: 5mm; display: inline-flex;
           align-items: flex-start; justify-content: center; color: #c2410c; font-size: 11pt; overflow: hidden; }
.lg.dead i { font-style: normal; display: block; line-height: 1; }
.lg.tr.dead, .lg.br.dead { width: 3.8mm; height: 3.8mm; font-size: 8pt; }
.lg.hl { color: #fff; background: #ea580c; font-weight: 700; font-size: 17pt; border-radius: 1.2mm; padding: 0.4mm 1.2mm 0.7mm; }
.lg.tl.hl { top: 1mm; left: 1.4mm; } .lg.br.hl { bottom: 1.2mm; right: 1.2mm; } .lg.tr.hl { top: 1mm; right: 1.2mm; }
.lg.dead.hl { background: #ea580c; color: #fff; border-color: #ea580c; width: 6mm; height: 6mm; padding: 0; font-size: 15pt; border-radius: 50%; }
.cards { display: grid; grid-template-columns: 1.1fr 1fr 1fr 1.35fr; gap: 4mm; margin-top: 6mm; }
.card { border: 0.3mm solid #e2e8f0; border-radius: 3mm; padding: 4mm 5mm; background: #f8fafc; }
.card.main { background: linear-gradient(135deg, #0b2a5b, #0e7490); color: #fff; border: none; }
.card h3 { margin: 0 0 2mm; font-size: 12pt; text-transform: uppercase; letter-spacing: 0.6px; color: #0e7490; }
.card.main h3 { color: #fde68a; }
.card .how { font-size: 10pt; }
.card .big { font-size: 25pt; font-weight: 600; margin-top: 2mm; letter-spacing: 0.5px; }
.card .big.eta { font-size: 46pt; line-height: 0.8; margin: 3mm 0 0; }
.card .big.sm { font-size: 17pt; margin-top: 0.5mm; opacity: 0.9; }
.card .note { font-size: 8.5pt; margin-top: 2mm; opacity: 0.8; }
.card .ex { display: flex; justify-content: space-between; gap: 2mm; font-size: 9.5pt; padding: 1mm 0;
            border-bottom: 0.2mm dashed #e2e8f0; }
.card .ex .res { font-weight: 600; white-space: nowrap; }
.sym { font-size: 9pt; color: #475569; margin-top: 4mm; }
footer { margin-top: auto; font-size: 7.5pt; color: #94a3b8; display: flex; justify-content: space-between; }
'''

def page(L, kind, logo_uri):
    title = 'Aide-mémoire' if kind == 'mac' else 'Clavier PC'
    sub = ('Disposition tahitienne pour le clavier AZERTY du Mac (MacBook, iMac, Magic Keyboard)' if kind == 'mac'
           else 'Disposition « Maohi-PC » — identique à la version Windows, pour un clavier PC branché sur le Mac')
    sample = '<div class="key" style="--w:1"><span class="lg tl">Maj</span><span class="lg bl">seule</span>' \
             '<span class="lg tr">⌥Maj</span><span class="lg br">⌥</span></div>'
    return f'''
<section class="page">
  <header>
    <img src="{logo_uri}">
    <div><h1>Clavier Maohi · <span>{title}</span></h1><p>{html.escape(sub)}</p></div>
    <div class="legend">{sample}
      <div><span class="sw" style="border:0.25mm solid #f97316;border-radius:50%"></span>touche morte<br>
      <span class="sw" style="background:#ffedd5;border:0.25mm solid #fb923c"></span>touches tahitiennes</div></div>
  </header>
  {keyboard(L, kind)}
  {cards(L, kind)}
  <footer><span>Clavier Maohi {VERSION} pour macOS — HOOMANA MEDIA - Fait avec passion en Polynésie</span>
  <span>Clavier à l'écran : menu de saisie › Afficher le visualiseur de clavier</span></footer>
</section>'''

def main(layout_dir, logo, pdf):
    logo_uri = 'data:image/png;base64,' + base64.b64encode(open(logo, 'rb').read()).decode()
    pages = ''
    for fname, kind in (('Maohi.keylayout', 'mac'), ('Maohi-PC.keylayout', 'pc')):   # une page par disposition présente
        path = os.path.join(layout_dir, fname)
        if os.path.exists(path): pages += page(Layout(path), kind, logo_uri)
    doc = (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Clavier Maohi {VERSION}</title>'
           f'<style>{CSS}</style></head><body>{pages}</body></html>')
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, 'carte.html'); open(src, 'w', encoding='utf-8').write(doc)
    chrome = next((c for c in ('google-chrome', 'chromium', 'chromium-browser',
                   '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') if shutil.which(c) or os.path.exists(c)), None)
    if not chrome: sys.exit('Chrome/Chromium introuvable : carte non générée (HTML : %s)' % src)
    subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={os.path.abspath(pdf)}', 'file://' + src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(src, os.path.splitext(pdf)[0] + '.html') if os.environ.get('MAOHI_GARDER_HTML') else None

if __name__ == '__main__':
    main(*sys.argv[1:4])
