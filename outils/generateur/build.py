"""Génère la disposition macOS « Maohi » (fichier .keylayout).

« Maohi » : la disposition « Français » d'Apple (touches du clavier AZERTY du Mac), plus :
  - Maj + ^ = touche morte macron : ā ē ī ō ū, Ā Ē Ī Ō Ū, ŋ Ŋ, ÿ Ÿ ;
  - Maj + ^ deux fois = tréma : ä ë ï ö ü ÿ ;
  - le 'eta est l'apostrophe droite ' (U+0027), sur la touche 4, comme sur le clavier Français.

Le générateur sait aussi produire « Maohi-PC », conversion fidèle de la disposition Windows
d'origine (sources/windows/maohi.klc). Elle sert uniquement aux tests de fidélité et n'est pas
distribuée.

Usage : python3 build.py <dossier de sortie> [--pc]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from klsim import Layout  # noqa: E402

REF = Layout(os.path.join(ROOT, 'sources', 'reference', 'azerty-apple.keylayout'))
KLC = os.path.join(ROOT, 'sources', 'windows', 'maohi.klc')
VERSION = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()

BASE, SHIFT, CAPS, SHIFTCAPS, OPT, SHIFTOPT, CAPSOPT, CTRL = range(8)
MODSEL = [
    (BASE,      ['command?']),
    (SHIFT,     ['anyShift command?']),
    (CAPS,      ['caps command?']),
    (SHIFTCAPS, ['anyShift caps command?']),
    (OPT,       ['anyOption command?']),
    (SHIFTOPT,  ['anyShift caps? anyOption command?']),
    (CAPSOPT,   ['caps anyOption command?']),
    (CTRL,      ['anyShift? caps? anyOption? command? anyControl']),
]
# index de mes tables -> index de la table de référence (pour les touches reprises d'Apple)
REFIDX = {BASE: 0, SHIFT: 1, CAPS: 2, SHIFTCAPS: 8, OPT: 3, SHIFTOPT: 4, CAPSOPT: 5, CTRL: 7}
REFSTATE = {'State 1': 'circumflex', 'State 2': 'grave', 'State 3': 'diaeresis', 'State 4': 'tilde', 'State 5': 'acute'}

PRINTABLE = [c for c in range(0, 51) if c not in (36, 48)]   # lettres, chiffres, ponctuation, espace (49), touches ISO 10/50
NONPRINT = [c for c in sorted(REF.mapsets[REF.mapset][0]) if c not in PRINTABLE and c != 65]


def ref_item(idx, code):
    k = REF.key(REF.mapset, idx, code)
    if k is None:
        return None
    kind, v = k
    if kind == 'out':
        return v
    none = [w for w in REF.actions[v] if w[0] == 'none'][0]
    return ('dead', REFSTATE[none[2]]) if none[2] else none[1]


def ref_dead_tables():
    tabs = {}
    for aid, whens in REF.actions.items():
        none = [w for w in whens if w[0] == 'none']
        if not none or none[0][2]:
            continue
        base = none[0][1]
        for st, out, nxt, thr, mul in whens:
            if st != 'none' and out:
                tabs.setdefault(REFSTATE[st], {})[base] = out
    return tabs


# Touche morte macron, comme dans maohi.klc (DEADKEY 00af)
MACRON = {'e': 'ē', 'u': 'ū', 'i': 'ī', 'y': 'ÿ', 'o': 'ō', 'a': 'ā', 'E': 'Ē', 'U': 'Ū', 'I': 'Ī', 'O': 'Ō', 'A': 'Ā',
          ' ': '¯', 'g': 'ŋ', 'G': 'Ŋ', 'n': 'ŋ', 'N': 'Ŋ'}
MACRON_V11 = {'Y': 'Ÿ'}                       # ajout de la version 1.1
TERM = {'circumflex': '^', 'grave': '`', 'tilde': '~', 'acute': '´', 'macron': '¯', 'diaeresis': '¨'}
CHAIN = {'macron': 'diaeresis'}               # Maj + ^ deux fois : tréma


def nonprint_maps(maps):
    for idx in maps:
        for code in NONPRINT:
            maps[idx][code] = ref_item(REFIDX[idx], code)


# ---------------------------------------------------------------- disposition Mac
def build_mac():
    maps = {i: {} for i in range(8)}
    for code in PRINTABLE:
        for idx in (BASE, SHIFT, OPT, SHIFTOPT, CAPSOPT, CTRL):
            maps[idx][code] = ref_item(REFIDX[idx], code)
    # Annule les modifications décrites dans le README de la référence -> caractères d'origine d'Apple
    maps[OPT].update({34: 'î', 4: 'Ì', 19: 'ë', 37: '¬', 1: 'Ò'})
    maps[SHIFTOPT].update({34: 'ï', 4: 'Î', 19: '„', 10: 'Ÿ', 43: '•', 7: '⁄', 8: '¢', 1: '∑', 31: 'Œ', 41: 'Ó'})
    # « Français » d'Apple (et non « Français - numérique ») : Verr. Maj donne les capitales,
    # y compris É È Ç À Ù ; les autres touches ne changent pas
    for code in PRINTABLE:
        it = maps[BASE][code]
        maps[CAPS][code] = it.upper() if isinstance(it, str) and it.isalpha() else it
        maps[SHIFTCAPS][code] = maps[SHIFT][code]
    # Option + espace = espace insécable, comme sur la disposition Français d'Apple
    for idx in (OPT, SHIFTOPT, CAPSOPT):
        maps[idx][49] = ' '
    # *** Maohi : Maj + ^ est la touche morte macron ***
    maps[SHIFT][33] = ('dead', 'macron')
    maps[SHIFTCAPS][33] = ('dead', 'macron')
    # 'eta : l'apostrophe droite ' de la touche 4 (code 21), inchangée par rapport à Apple.
    # pavé numérique : ',' (Français d'Apple), '.' avec Maj
    for idx in maps:
        maps[idx][65] = '.' if idx in (SHIFT, SHIFTCAPS, SHIFTOPT) else ','
    nonprint_maps(maps)
    dead = ref_dead_tables()
    dead['macron'] = {k: v for k, v in MACRON.items() if k != ' '}
    dead['macron'].update(MACRON_V11)
    return maps, dead


# ---------------------------------------------------------------- conversion Windows (tests)
SC2MAC = {0x29: 10, 0x02: 18, 0x03: 19, 0x04: 20, 0x05: 21, 0x06: 23, 0x07: 22, 0x08: 26, 0x09: 28, 0x0a: 25, 0x0b: 29,
          0x0c: 27, 0x0d: 24, 0x10: 12, 0x11: 13, 0x12: 14, 0x13: 15, 0x14: 17, 0x15: 16, 0x16: 32, 0x17: 34, 0x18: 31,
          0x19: 35, 0x1a: 33, 0x1b: 30, 0x1e: 0, 0x1f: 1, 0x20: 2, 0x21: 3, 0x22: 5, 0x23: 4, 0x24: 38, 0x25: 40,
          0x26: 37, 0x27: 41, 0x28: 39, 0x2b: 42, 0x56: 50, 0x2c: 6, 0x2d: 7, 0x2e: 8, 0x2f: 9, 0x30: 11, 0x31: 45,
          0x32: 46, 0x33: 43, 0x34: 47, 0x35: 44, 0x39: 49, 0x53: 65}
ACC2STATE = {'~': 'tilde', '`': 'grave', '^': 'circumflex', '¯': 'macron'}


def parse_klc():
    txt = open(KLC, encoding='utf-8-sig').read()
    rows, dead, sect, cur = {}, {}, None, None
    for line in txt.splitlines():
        s = line.split('//')[0].rstrip()
        if not s.strip():
            continue
        t = s.split()
        if t[0] in ('LAYOUT', 'DEADKEY', 'KEYNAME', 'KEYNAME_EXT', 'KEYNAME_DEAD', 'DESCRIPTIONS', 'LANGUAGENAMES',
                    'ENDKBD', 'SHIFTSTATE'):
            sect = t[0]
            if sect == 'DEADKEY':
                cur = chr(int(t[1], 16))
                dead[cur] = {}
            continue
        if sect == 'LAYOUT':
            sc, cap, cols = int(t[0], 16), int(t[2]), t[3:7]

            def val(x):
                if x == '-1':
                    return None
                d = x.endswith('@')
                x = x.rstrip('@')
                ch = x if len(x) == 1 else chr(int(x, 16))
                return ('dead', ACC2STATE[ch]) if d else ch
            rows[sc] = (cap, [val(x) for x in cols])
        elif sect == 'DEADKEY':
            dead[cur][chr(int(t[0], 16))] = chr(int(t[1], 16))
    return rows, dead


def build_pc():
    rows, kdead = parse_klc()
    maps = {i: {} for i in range(8)}
    for sc, (cap, (c0, c1, c2, c6)) in rows.items():
        code = SC2MAC[sc]
        maps[BASE][code] = c0
        maps[SHIFT][code] = c1
        maps[CAPS][code] = c1 if cap else c0          # Windows : Verr. Maj agit comme Maj sur ces touches
        maps[SHIFTCAPS][code] = c0 if cap else c1
        maps[OPT][code] = c6                          # AltGr -> Option
        maps[CAPSOPT][code] = c6
        maps[SHIFTOPT][code] = None                   # pas de niveau Maj + AltGr sous Windows
        ctl = ref_item(7, code)
        maps[CTRL][code] = c2 if c2 is not None else ctl
    for idx in maps:                                  # la barre d'espace tape toujours une espace
        maps[idx][49] = ' '
    nonprint_maps(maps)
    dead = {}
    for acc, tab in kdead.items():
        dead[ACC2STATE[acc]] = {k: v for k, v in tab.items() if k != ' '}
    return maps, dead


# ---------------------------------------------------------------- écriture XML
def esc(s):
    out = []
    for c in s:
        o = ord(c)
        if c in '&<>"\'' or o < 0x21 or o == 0x7f or 0x80 <= o < 0xa1 or 0xe000 <= o <= 0xf8ff or o == 0xad:
            out.append('&#x%04X;' % o)
        else:
            out.append(c)
    return ''.join(out)


def write(maps, dead, name, kid, path, comment, chain=None):
    chain = chain or {}
    bases = sorted({b for t in dead.values() for b in t} | {' '})
    act_id = lambda ch: 'u%04X' % ord(ch)  # noqa: E731
    reachable = {it[1] for m in maps.values() for it in m.values() if isinstance(it, tuple)}
    L = ['<?xml version="1.1" encoding="UTF-8"?>',
         '<!DOCTYPE keyboard SYSTEM "file://localhost/System/Library/DTDs/KeyboardLayout.dtd">',
         f'<!-- {comment} -->',
         f'<keyboard group="126" id="{kid}" name="{esc(name)}" maxout="1">',
         '\t<layouts>', '\t\t<layout first="0" last="0" modifiers="Modifiers" mapSet="ANSI-ISO"/>', '\t</layouts>',
         '\t<modifierMap id="Modifiers" defaultIndex="0">']
    for idx, specs in MODSEL:
        L.append(f'\t\t<keyMapSelect mapIndex="{idx}">')
        L += [f'\t\t\t<modifier keys="{s}"/>' for s in specs]
        L.append('\t\t</keyMapSelect>')
    L += ['\t</modifierMap>', '\t<keyMapSet id="ANSI-ISO">']
    used_bases = set()
    for idx in range(8):
        L.append(f'\t\t<keyMap index="{idx}">')
        for code in sorted(maps[idx]):
            it = maps[idx][code]
            if it is None:
                continue
            if isinstance(it, tuple):
                L.append(f'\t\t\t<key code="{code}" action="dead_{it[1]}"/>')
            elif it in bases:
                used_bases.add(it)
                L.append(f'\t\t\t<key code="{code}" action="{act_id(it)}"/>')
            else:
                L.append(f'\t\t\t<key code="{code}" output="{esc(it)}"/>')
        L.append('\t\t</keyMap>')
    L += ['\t</keyMapSet>', '\t<actions>']
    for st in sorted(dead):
        if st not in reachable:
            continue                                   # état atteint seulement par enchaînement (tréma)
        L += [f'\t\t<action id="dead_{st}">', f'\t\t\t<when state="none" next="{st}"/>']
        nxt = chain.get(st)
        if nxt:
            L += [f'\t\t\t<when state="{st}" next="{nxt}"/>', f'\t\t\t<when state="{nxt}" output="{esc(TERM[nxt])}"/>']
        else:
            L.append(f'\t\t\t<when state="{st}" output="{esc(TERM[st])}"/>')
        L.append('\t\t</action>')
    for b in sorted(used_bases):
        L += [f'\t\t<action id="{act_id(b)}">', f'\t\t\t<when state="none" output="{esc(b)}"/>']
        for st in sorted(dead):
            comp = TERM[st] if b == ' ' else dead[st].get(b)
            if comp:
                L.append(f'\t\t\t<when state="{st}" output="{esc(comp)}"/>')
        L.append('\t\t</action>')
    L += ['\t</actions>', '\t<terminators>']
    L += [f'\t\t<when state="{st}" output="{esc(TERM[st])}"/>' for st in sorted(dead)]
    L += ['\t</terminators>', '</keyboard>', '']
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))


COMMENT_MAC = (f"Maohi {VERSION} (tahitien) - clavier Mac AZERTY. Base : disposition Francais d'Apple ; "
               "Maj+^ = touche morte macron (ā ē ī ō ū)")
COMMENT_PC = (f"Maohi-PC {VERSION} (tahitien) - conversion fidele de la disposition Windows maohi.klc "
              "(HOOMANA MEDIA) - pour les tests, non distribuee")


def main(argv):
    out = argv[1]
    os.makedirs(out, exist_ok=True)
    m, d = build_mac()
    write(m, d, 'Maohi', '-21650', os.path.join(out, 'Maohi.keylayout'), COMMENT_MAC, CHAIN)
    if '--pc' in argv:
        m, d = build_pc()
        write(m, d, 'Maohi-PC', '-21651', os.path.join(out, 'Maohi-PC.keylayout'), COMMENT_PC)
    print('dispositions générées dans', out)


if __name__ == '__main__':
    main(sys.argv)
