"""Tests de la disposition Maohi : simulation de la frappe, touche par touche.

Usage : python3 test_layouts.py <dossier contenant Maohi.keylayout>
La conversion fidèle de Windows (Maohi-PC) est générée dans un dossier temporaire.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import klsim  # noqa: E402
from klsim import Layout  # noqa: E402

OUT = sys.argv[1]
TMP = tempfile.mkdtemp(prefix='maohi-tests-')
m, d = build.build_pc()
build.write(m, d, 'Maohi-PC', '-21651', os.path.join(TMP, 'Maohi-PC.keylayout'), build.COMMENT_PC)
MAC_PATH = os.path.join(OUT, 'Maohi.keylayout')
MAC = Layout(MAC_PATH)
PC = Layout(os.path.join(TMP, 'Maohi-PC.keylayout'))
REF = build.REF
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def single(L, code, held):
    o, st = L.press('none', code, frozenset(held))
    return ('DEAD', st) if st != 'none' else o


HELDS = [(), ('shift',), ('option',), ('shift', 'option')]


def find_key(L, ch):
    for held in HELDS:
        for code in range(0, 51):
            if single(L, code, held) == ch:
                return code, held
    return None


def dead_key(L, state):
    for held in HELDS:
        for code in range(0, 51):
            if single(L, code, held) == ('DEAD', state):
                return code, held
    return None


# ---------- 1. Conversion PC == disposition Windows (maohi.klc), touche par touche
rows, kdead = build.parse_klc()
n = 0
for sc, (cap, cols) in rows.items():
    code = build.SC2MAC[sc]
    exp = {(): cols[0], ('shift',): cols[1], ('option',): cols[3],
           ('caps',): cols[1] if cap else cols[0], ('caps', 'option'): cols[3]}
    for held, e in exp.items():
        got = single(PC, code, held)
        if sc == 0x39 and e is None:
            e = ' '                                   # barre d'espace : toujours une espace
        if isinstance(e, tuple):
            e = ('DEAD', e[1])
        check(got == e, f'PC sc={sc:02x} code={code} {held}: obtenu {got!r}, attendu {e!r}')
        n += 1
    if cols[2] is not None:
        check(single(PC, code, ('control',)) == cols[2], f'PC ctrl sc={sc:02x}')
        n += 1
for acc, tab in kdead.items():
    st = build.ACC2STATE[acc]
    dk = dead_key(PC, st)
    check(dk is not None, f'PC : touche morte {st} absente')
    for b, comp in tab.items():
        k = find_key(PC, b)
        check(k is not None, f'PC : {b!r} impossible à taper')
        if not k:
            continue
        out, _ = PC.type_seq([dk, k])
        check(out == comp, f'PC {st}+{b!r}: obtenu {out!r}, attendu {comp!r}')
        n += 1
    out, _ = PC.type_seq([dk, find_key(PC, 'z')])     # touche sans composition : accent + touche
    check(out == acc + 'z', f'PC {st}+z: obtenu {out!r}')
    n += 1
print(f'Conversion PC : {n} vérifications par rapport à maohi.klc')

# ---------- 2. Maohi == Français d'Apple, sauf les changements voulus
reverted = {(4, 34), (4, 4), (4, 19), (4, 37), (4, 1), (5, 34), (5, 4), (5, 19), (5, 10), (5, 43), (5, 7), (5, 8),
            (5, 1), (5, 31), (5, 41)}
combos = {0: (), 1: ('shift',), 4: ('option',), 5: ('shift', 'option'), 6: ('caps', 'option'), 7: ('control',)}
refheld = {0: (), 1: ('shift',), 4: ('option',), 5: ('shift', 'option'), 6: ('caps', 'option'), 7: ('control',)}
mm = 0
for my, held in combos.items():
    for code in build.PRINTABLE + build.NONPRINT:
        if (my, code) in reverted or (my == 1 and code == 33):
            continue
        if code == 49 and my in (4, 5, 6):
            continue                                   # Option + espace : insécable (vérifié plus bas)
        r = single(REF, code, refheld[my])
        g = single(MAC, code, held)
        if isinstance(r, tuple):
            r = ('DEAD', build.REFSTATE[r[1]])
        check(g == r, f'Maohi table {my} code={code}: obtenu {g!r}, référence {r!r}')
        mm += 1
print(f'Maohi : {mm} positions identiques à la disposition Français d\'Apple')

check(single(MAC, 33, ('shift',)) == ('DEAD', 'macron'), 'Maj + ^ n\'est pas la touche morte macron')
check(single(MAC, 33, ()) == ('DEAD', 'circumflex'), '^ n\'est pas le circonflexe')
check(single(MAC, 49, ('option',)) == ' ', 'Option + espace n\'est pas une espace insécable')
caps_expect = {19: 'É', 26: 'È', 25: 'Ç', 29: 'À', 39: 'Ù', 12: 'A', 18: '&', 22: '§', 28: '!', 46: ',', 10: '@'}
for code, e in caps_expect.items():
    check(single(MAC, code, ('caps',)) == e, f'Verr. Maj code {code}: {single(MAC, code, ("caps",))!r}, attendu {e!r}')
for code, e in [(30, '€'), (37, '¬'), (34, 'î')]:
    check(single(MAC, code, ('option',)) == e, f'Option code {code}')
check(single(MAC, 37, ('shift', 'option')) == '|', 'Maohi : |')
check(single(MAC, 47, ('shift', 'option')) == '\\', 'Maohi : \\')

# ---------- 3. 'eta = apostrophe droite U+0027
APOS = "'"
check(single(MAC, 21, ()) == APOS, "touche 4 : l'apostrophe droite ' attendue")
check(single(MAC, 21, ('caps',)) == APOS, "Verr. Maj + touche 4 : ' attendue")
check(find_key(MAC, APOS) == (21, ()), "le 'eta doit se taper directement avec la touche 4")
check(single(MAC, 21, ('option',)) == single(REF, 21, ('option',)), 'Option + touche 4 : caractère d\'Apple attendu')
txt = open(MAC_PATH, encoding='utf-8').read()
for bad in ('ʻ', 'ʼ', '&#x02BB;', '&#x02BC;'):
    check(bad not in txt, f'caractère {bad!r} présent : le \'eta doit être l\'apostrophe droite')
MAC_SEQ = {'macron': (33, ('shift',))}
check(MAC.type_seq([MAC_SEQ['macron'], (21, ())])[0] == '¯' + APOS, "Maj + ^ puis ' : ¯' attendu")

# ---------- 4. Tréma (Maj + ^ deux fois) et macron
mac = MAC_SEQ['macron']
for b, e in {'e': 'ë', 'i': 'ï', 'u': 'ü', 'a': 'ä', 'o': 'ö', 'y': 'ÿ', 'E': 'Ë', 'I': 'Ï', 'U': 'Ü', 'Y': 'Ÿ'}.items():
    k = find_key(MAC, b)
    check(MAC.type_seq([mac, mac, k])[0] == e, f'tréma {b}: {MAC.type_seq([mac, mac, k])[0]!r}')
for b, e in {'a': 'ā', 'e': 'ē', 'i': 'ī', 'o': 'ō', 'u': 'ū', 'A': 'Ā', 'E': 'Ē', 'I': 'Ī', 'O': 'Ō', 'U': 'Ū',
             'n': 'ŋ', 'N': 'Ŋ', 'g': 'ŋ', 'G': 'Ŋ', 'y': 'ÿ', 'Y': 'Ÿ'}.items():
    k = find_key(MAC, b)
    check(MAC.type_seq([mac, k])[0] == e, f'macron {b}: {MAC.type_seq([mac, k])[0]!r}')
check(MAC.type_seq([mac, (49, ())])[0] == '¯', 'Maj + ^ puis espace : ¯')
check(MAC.type_seq([mac, mac, (49, ())])[0] == '¨', 'Maj + ^ deux fois puis espace : ¨')
check(MAC.type_seq([mac, mac, mac])[0] == '¨', 'Maj + ^ trois fois : ¨')
check(MAC.type_seq([mac, find_key(MAC, 'z')])[0] == '¯z', 'macron + z : ¯z')
check(MAC.terminators == {'acute': '´', 'circumflex': '^', 'diaeresis': '¨', 'grave': '`', 'macron': '¯', 'tilde': '~'},
      f'terminateurs : {MAC.terminators}')

# ---------- 5. Tous les caractères tahitiens et français se tapent ; phrases d'exemple
CHARS = 'āēīōūĀĒĪŌŪŋŊÿŸ' + 'éèàùçâêîôûÂÊÎÔÛÀÈÙÉÇãñõÃÑÕëïüËÏÜ' + "'«»€@#{}[]|\\~^`¯¨"


def seq_for(L, ch):
    k = find_key(L, ch)
    if k:
        return [k]
    for st in ('macron', 'circumflex', 'grave', 'tilde', 'acute'):
        dk = dead_key(L, st)
        if not dk:
            continue
        for pre in ([dk], [dk, dk]):
            for b in 'aeiouyngAEIOUYNG ':
                kb = find_key(L, b)
                if kb and L.type_seq(pre + [kb])[0] == ch:
                    return pre + [kb]
    return None


for name, L in (('Maohi', MAC), ('PC', PC)):
    missing = []
    for ch in CHARS:
        if name == 'PC' and ch in 'ÉÇÀÈÙŸëïüËÏÜ¨«»':
            continue                                   # absents de la disposition Windows
        s = seq_for(L, ch)
        if not s or L.type_seq(s)[0] != ch:
            missing.append(ch)
    check(not missing, f'{name} : impossible de taper {missing}')
    for idx in range(8):
        for code in (36, 48, 51, 53, 76, 115, 116, 117, 119, 121, 123, 124, 125, 126):
            check(L.key('ANSI-ISO', idx, code) is not None, f'{name} table {idx} : touche {code} absente')
    check(L.map_index({'command'})[1] == 0 and L.map_index({'command', 'shift'})[1] == 1, f'{name} : Commande')
    check(L.map_index({'control', 'option'})[1] == 7, f'{name} : Contrôle')

for sent in ["'Ia ora na, e mea fa'ahiahia te reo Mā'ohi", "Mā'ohi, 'Ia ora na", "Noël, maïs, aigüe"]:
    seq = []
    for ch in sent:
        seq += seq_for(MAC, ch)
    out = MAC.type_seq(seq)[0]
    check(out == sent, f'Maohi : tapé {out!r}')
    print('Maohi :', out)

# ---------- 6. XML valide selon la DTD
for path in (MAC_PATH, os.path.join(TMP, 'Maohi-PC.keylayout')):
    src = klsim._protect(open(path, encoding='utf-8').read())
    src = src.replace('file://localhost/System/Library/DTDs/KeyboardLayout.dtd', os.path.join(HERE, 'KeyboardLayout.dtd'))
    p = os.path.join(TMP, 'valid.xml')
    open(p, 'w', encoding='utf-8').write(src)
    if shutil.which('xmllint'):
        r = subprocess.run(['xmllint', '--valid', '--noout', p], capture_output=True, text=True)
        check(r.returncode == 0, f'{os.path.basename(path)} invalide : {r.stderr[:300]}')
    else:
        print('(xmllint absent : validation DTD sautée)')

shutil.rmtree(TMP, ignore_errors=True)
print('ÉCHECS :', len(fails))
for f in fails[:40]:
    print(' -', f)
sys.exit(1 if fails else 0)
