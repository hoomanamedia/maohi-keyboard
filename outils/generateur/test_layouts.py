import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from klsim import Layout
import build

OUT = sys.argv[1]
MAC = Layout(f'{OUT}/Maohi.keylayout')
PC = Layout(f'{OUT}/Maohi-PC.keylayout')
REF = build.REF
fails = []
def check(cond, msg):
    if not cond: fails.append(msg)

def single(L, code, held):
    o, st = L.press('none', code, frozenset(held))
    return ('DEAD', st) if st != 'none' else o

# ---------- 1. PC variant == Windows klc, key by key
rows, kdead = build.parse_klc()
n = 0
for sc, (cap, cols) in rows.items():
    code = build.SC2MAC[sc]
    exp = {(): cols[0], ('shift',): cols[1], ('option',): cols[3],
           ('caps',): cols[1] if cap else cols[0], ('caps', 'option'): cols[3]}
    for held, e in exp.items():
        got = single(PC, code, held)
        if sc == 0x39 and e is None: e = ' '          # space: always a space
        if sc == 0x29 and held == ('shift',): e = 'ʻ'  # v1.1: Maj + ² = ʻeta (empty slot on Windows)
        if isinstance(e, tuple): e = ('DEAD', e[1])
        check(got == e, f'PC sc={sc:02x} code={code} {held}: got {got!r} want {e!r}'); n += 1
    if cols[2] is not None:
        check(single(PC, code, ('control',)) == cols[2], f'PC ctrl sc={sc:02x}'); n += 1
# dead keys: accent key then every base char
def find_key(L, ch, avoid_dead=True):
    for held in [(), ('shift',), ('option',), ('shift', 'option')]:
        for code in range(0, 51):
            if single(L, code, held) == ch: return code, held
    return None
def dead_key(L, state):
    for held in [(), ('shift',), ('option',), ('shift', 'option')]:
        for code in range(0, 51):
            if single(L, code, held) == ('DEAD', state): return code, held
for acc, tab in kdead.items():
    st = build.ACC2STATE[acc]
    dk = dead_key(PC, st); check(dk is not None, f'PC dead key {st} missing')
    for b, comp in tab.items():
        k = find_key(PC, b); check(k is not None, f'PC base {b!r} not typable');
        if not k: continue
        out, _ = PC.type_seq([(dk[0], dk[1]), (k[0], k[1])])
        check(out == comp, f'PC {st}+{b!r}: got {out!r} want {comp!r}'); n += 1
    # non-composing key -> accent + key (Windows behaviour)
    out, _ = PC.type_seq([(dk[0], dk[1]), find_key(PC, 'z')])
    check(out == acc + 'z', f'PC {st}+z: got {out!r}'); n += 1
print(f'PC variant: {n} checks vs maohi.klc')

# ---------- 2. Mac variant == Apple French, except the intended changes
reverted = {(4, 34), (4, 4), (4, 19), (4, 37), (4, 1), (5, 34), (5, 4), (5, 19), (5, 10), (5, 43), (5, 7), (5, 8), (5, 1), (5, 31), (5, 41), (4, 21), (6, 21)}
combos = {0: (), 1: ('shift',), 4: ('option',), 5: ('shift', 'option'), 6: ('caps', 'option'), 7: ('control',)}
refidx = {0: 0, 1: 1, 4: 3, 5: 4, 6: 5, 7: 7}
m = 0
for my, held in combos.items():
    for code in build.PRINTABLE + build.NONPRINT:
        if (my, code) in reverted or (my == 1 and code == 33): continue
        if code == 49 and my in (4, 5, 6): continue      # option-space -> nbsp (checked below)
        r = single(REF, code, combos_ref := {0: (), 1: ('shift',), 3: ('option',), 4: ('shift', 'option'), 5: ('caps', 'option'), 7: ('control',)}[refidx[my]])
        g = single(MAC, code, held)
        if isinstance(r, tuple): r = ('DEAD', build.REFSTATE[r[1]])
        check(g == r, f'MAC map{my} code={code}: got {g!r} ref {r!r}'); m += 1
print(f'Mac variant: {m} slots identical to Apple French reference')
# intended changes
check(single(MAC, 33, ('shift',)) == ('DEAD', 'macron'), 'Mac Shift+^ is not macron')
check(single(MAC, 33, ()) == ('DEAD', 'circumflex'), 'Mac ^ not circumflex')
check(single(MAC, 49, ('option',)) == ' ', 'Mac option-space not nbsp')
caps_expect = {19: 'É', 26: 'È', 25: 'Ç', 29: 'À', 39: 'Ù', 12: 'A', 18: '&', 22: '§', 28: '!', 46: ',', 10: '@'}
for code, e in caps_expect.items():
    check(single(MAC, code, ('caps',)) == e, f'Mac caps code {code}: {single(MAC, code, ("caps",))!r} want {e!r}')
for ch, e in [(30, '€'), (37, '¬'), (34, 'î')]:
    check(single(MAC, ch, ('option',)) == e, f'Mac option {ch}')
check(single(MAC, 37, ('shift', 'option')) == '|', 'Mac | ')
check(single(MAC, 47, ('shift', 'option')) == '\\', 'Mac \\')

# ---------- 3. Both: all Tahitian / French characters typable, round-trip
CHARS = 'āēīōūĀĒĪŌŪŋŊÿʻ' + 'éèàùçâêîôûÂÊÎÔÛÀÈÙÉÇãñõÃÑÕ' + "'«»€@#{}[]|\\~^`¯"
def seq_for(L, ch):
    k = find_key(L, ch)
    if k: return [k]
    for st, tab in [(s, None) for s in ('macron', 'circumflex', 'grave', 'tilde', 'acute')]:
        dk = dead_key(L, st)
        if not dk: continue
        for b in "aeiouyngAEIOUYNG '":
            kb = find_key(L, b)
            if kb and L.type_seq([dk, kb])[0] == ch: return [dk, kb]
            if kb and st == 'macron' and L.type_seq([dk, dk, kb])[0] == ch: return [dk, dk, kb]
    return None
for name, L in (('Mac', MAC), ('PC', PC)):
    missing = []
    for ch in CHARS:
        if name == 'PC' and ch in 'ÉÇÀÈÙ«»': continue     # not on the Windows layout either
        s = seq_for(L, ch)
        if not s or L.type_seq(s)[0] != ch: missing.append(ch)
    check(not missing, f'{name}: cannot type {missing}')
    sent = "ʻIa ora na, e mea faʻahiahia te reo Māʻohi. Noël, maïs."
    seq = []
    for ch in sent: seq += seq_for(L, ch)
    out = L.type_seq(seq)[0]
    check(out == sent, f'{name}: typed {out!r}')
    # every non-printing key present in every map
    for idx in range(8):
        for code in (36, 48, 51, 53, 76, 115, 116, 117, 119, 121, 123, 124, 125, 126):
            check(L.key('ANSI-ISO', idx, code) is not None, f'{name} map {idx} missing nonprint key {code}')
    # modifier routing
    check(L.map_index({'command'})[1] == 0 and L.map_index({'command', 'shift'})[1] == 1, f'{name} command routing')
    check(L.map_index({'control', 'option'})[1] == 7, f'{name} control routing')
    # diaeresis dead key must be gone, macron present
    check(L.terminators.get('diaeresis') == '¨' and L.terminators.get('macron') == '¯', f'{name} terminators {L.terminators}')
    # v1.1 improvements
    mk = dead_key(L, 'macron'); ap = find_key(L, "'")
    v11 = {'eta via macron': ([mk, ap], 'ʻ'), 'Y macron': ([mk, find_key(L, 'Y')], 'Ÿ'),
           'trema e': ([mk, mk, find_key(L, 'e')], 'ë'), 'trema U': ([mk, mk, find_key(L, 'U')], 'Ü'),
           'trema y': ([mk, mk, find_key(L, 'y')], 'ÿ'), 'trema space': ([mk, mk, find_key(L, ' ')], '¨'),
           'triple': ([mk, mk, mk], '¨'), 'macron space': ([mk, find_key(L, ' ')], '¯'),
           'macron a still': ([mk, find_key(L, 'a')], 'ā'), 'trema + z': ([mk, mk, find_key(L, 'z')], '¨z'),
           'circ circ': ([dead_key(L, 'circumflex')] * 2, '^')}
    for label, (sq, want) in v11.items():
        got = L.type_seq(sq)[0]
        check(got == want, f'{name} {label}: got {got!r} want {want!r}')
    eta_direct = (21, ('option',)) if name == 'Mac' else (21, ('shift', 'option'))
    check(single(L, *eta_direct) == 'ʻ', f'{name} direct eta key: {single(L, *eta_direct)!r}')
    if name == 'PC': check(single(L, 10, ('shift',)) == 'ʻ', 'PC Maj+² is not ʻ')
    print(f'{name}: sentence typed -> {out}')

print('FAILURES:', len(fails)); [print(' -', f) for f in fails[:40]]
sys.exit(1 if fails else 0)
