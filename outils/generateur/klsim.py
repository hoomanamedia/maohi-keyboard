"""Lecture et simulation de fichiers .keylayout (format XML des claviers macOS).

Utilisé par le générateur (pour lire la disposition « Français » d'Apple de référence)
et par les tests (pour simuler la frappe, touche par touche, sur les fichiers produits).

Les .keylayout contiennent des caractères de contrôle écrits en entités (&#x0010; …), interdits
en XML 1.0 : ils sont remplacés par des caractères de la zone privée avant l'analyse, puis rétablis.
"""
import re
import xml.etree.ElementTree as ET

_PUA = 0xF0000          # caractères de contrôle C0 -> U+F0000.. pendant l'analyse


def _protect(txt):
    def rep(m):
        o = int(m.group(1), 16)
        if o < 0x20 or o == 0x7F:
            return chr(_PUA + o)
        return m.group(0)
    txt = re.sub(r'&#x([0-9A-Fa-f]+);', rep, txt)
    txt = re.sub(r'<\?xml[^>]*\?>', '<?xml version="1.0" encoding="UTF-8"?>', txt, count=1)
    return txt


def _restore(s):
    if s is None:
        return None
    return ''.join(chr(ord(c) - _PUA) if _PUA <= ord(c) < _PUA + 0x80 else c for c in s)


# Modificateurs simulés : 'shift' (gauche), 'caps', 'option' (gauche), 'control' (gauche), 'command'.
_TOKENS = {
    'shift': {'shift'}, 'leftShift': {'shift'}, 'anyShift': {'shift', 'rshift'}, 'rightShift': {'rshift'},
    'option': {'option'}, 'leftOption': {'option'}, 'anyOption': {'option', 'roption'}, 'rightOption': {'roption'},
    'control': {'control'}, 'leftControl': {'control'}, 'anyControl': {'control', 'rcontrol'},
    'rightControl': {'rcontrol'}, 'command': {'command'}, 'caps': {'caps'},
}
_FAMILY = {'shift': 'shift', 'rshift': 'shift', 'option': 'option', 'roption': 'option',
           'control': 'control', 'rcontrol': 'control', 'command': 'command', 'caps': 'caps'}


def _matches(spec, held):
    """held : ensemble parmi {'shift','caps','option','control','command'} (touches de gauche)."""
    covered = set()
    for tok in spec.split():
        opt = tok.endswith('?')
        name = tok.rstrip('?')
        keys = _TOKENS[name]
        fam = _FAMILY[next(iter(keys))]
        if fam in held:
            if not (keys & {fam}):          # p. ex. 'rightShift' alors que c'est Maj gauche qui est tenue
                if not opt:
                    return False
                continue
            covered.add(fam)
        elif not opt:
            return False
    return covered == set(held)


class Layout:
    def __init__(self, path):
        root = ET.fromstring(_protect(open(path, encoding='utf-8').read()))
        self.root = root
        self.name = root.get('name')
        self.id = root.get('id')
        lay = root.find('layouts/layout')
        self.mapset = lay.get('mapSet')
        mm = root.find('modifierMap')
        self.default_index = int(mm.get('defaultIndex', 0))
        self.selects = []                    # [(index, [spécifications])] dans l'ordre du fichier
        for sel in mm.findall('keyMapSelect'):
            self.selects.append((int(sel.get('mapIndex')), [m.get('keys') for m in sel.findall('modifier')]))
        self.mapsets = {}                    # id -> {index -> {code -> ('out', s) | ('act', id)}}
        for ks in root.findall('keyMapSet'):
            maps = {}
            for km in ks.findall('keyMap'):
                d = {}
                for k in km.findall('key'):
                    code = int(k.get('code'))
                    if k.get('output') is not None:
                        d[code] = ('out', _restore(k.get('output')))
                    else:
                        d[code] = ('act', k.get('action'))
                maps[int(km.get('index'))] = d
            self.mapsets[ks.get('id')] = maps
        self.actions = {}                    # id -> [(state, output, next, through, multiplier)]
        for a in root.findall('actions/action'):
            self.actions[a.get('id')] = [(w.get('state'), _restore(w.get('output')), w.get('next'),
                                          w.get('through'), w.get('multiplier')) for w in a.findall('when')]
        self.terminators = {w.get('state'): _restore(w.get('output')) for w in root.findall('terminators/when')}

    # ------------------------------------------------------------------ requêtes
    def key(self, mapset, idx, code):
        return self.mapsets.get(mapset, {}).get(idx, {}).get(code)

    def map_index(self, held):
        held = set(held)
        for idx, specs in self.selects:
            for s in specs:
                if _matches(s, held):
                    return self.mapset, idx
        return self.mapset, self.default_index

    # ------------------------------------------------------------------ simulation
    def press(self, state, code, held):
        """Appuie sur une touche dans l'état `state`. Renvoie (texte produit ou None, nouvel état)."""
        ms, idx = self.map_index(held)
        item = self.key(ms, idx, code)
        if item is None:
            return None, 'none'                # touche sans caractère dans cette table
        kind, v = item
        if kind == 'out':
            pre = self.terminators.get(state, '') if state != 'none' else ''
            return pre + v, 'none'
        whens = self.actions[v]
        for st, out, nxt, _thr, _mul in whens:
            if st == state:
                return (out or ''), (nxt or 'none')
        # pas de règle pour cet état : terminateur, puis la touche comme si aucun accent n'était en attente
        pre = self.terminators.get(state, '') if state != 'none' else ''
        for st, out, nxt, _thr, _mul in whens:
            if st == 'none':
                return pre + (out or ''), (nxt or 'none')
        return pre, 'none'

    def type_seq(self, seq, state='none'):
        """seq : [(code, (modificateurs…)), …]. Renvoie (texte, état final)."""
        text = ''
        for code, held in seq:
            out, state = self.press(state, code, frozenset(held))
            text += out or ''
        return text, state
