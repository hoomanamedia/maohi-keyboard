"""Minimal macOS .keylayout parser + simulator (for checking)."""
import xml.etree.ElementTree as ET, re, html

def _unesc(s):
    return s  # ElementTree already decodes &#x..; entities

class Layout:
    def __init__(self, path):
        raw = open(path, encoding='utf-8').read()
        raw = re.sub(r'<!DOCTYPE[^>]*>', '', raw)
        def fix(m):
            n = int(m.group(1), 16)
            if n < 0x20 or n == 0x7f: return chr(0xF0000 + n)   # XML 1.0 forbids these; Apple allows them
            return m.group(0)
        raw = re.sub(r'&#x([0-9A-Fa-f]+);', fix, raw)
        self.root = ET.fromstring(raw)
        for el in self.root.iter():
            for k, v in list(el.attrib.items()):
                el.set(k, ''.join(chr(ord(c) - 0xF0000) if ord(c) >= 0xF0000 else c for c in v))
        r = self.root
        self.name = r.get('name'); self.id = r.get('id'); self.group = r.get('group')
        lay = r.find('layouts').findall('layout')
        self.layouts = [(int(l.get('first')), int(l.get('last')), l.get('mapSet'), l.get('modifiers')) for l in lay]
        self.modmaps = {}
        for mm in r.findall('modifierMap'):
            sels = []
            for ks in mm.findall('keyMapSelect'):
                sels.append((int(ks.get('mapIndex')), [m.get('keys') for m in ks.findall('modifier')]))
            self.modmaps[mm.get('id')] = (int(mm.get('defaultIndex')), sels)
        self.mapsets = {}
        for kms in r.findall('keyMapSet'):
            maps = {}
            for km in kms.findall('keyMap'):
                keys = {}
                for k in km.findall('key'):
                    keys[int(k.get('code'))] = ('out', k.get('output')) if k.get('output') is not None else ('act', k.get('action'))
                maps[int(km.get('index'))] = (km.get('baseMapSet'), km.get('baseIndex'), keys)
            self.mapsets[kms.get('id')] = maps
        self.actions = {}
        acts = r.find('actions')
        if acts is not None:
            for a in acts.findall('action'):
                self.actions[a.get('id')] = [(w.get('state'), w.get('output'), w.get('next'), w.get('through'), w.get('multiplier')) for w in a.findall('when')]
        self.terminators = {}
        t = r.find('terminators')
        if t is not None:
            for w in t.findall('when'):
                self.terminators[w.get('state')] = w.get('output')

    def key(self, mapset, index, code):
        base, bidx, keys = self.mapsets[mapset][index]
        if code in keys: return keys[code]
        if base: return self.key(base, int(bidx), code)
        return None

    @staticmethod
    def _match(spec, held):
        # spec: list like "anyShift caps? command"; held: set of {'shift','option','caps','command','control'}
        toks = spec.split() if spec else []
        req, opt = set(), set()
        for t in toks:
            o = t.endswith('?'); t = t.rstrip('?')
            t = {'anyShift':'shift','shift':'shift','rightShift':'shift','anyOption':'option','option':'option','rightOption':'option',
                 'anyControl':'control','control':'control','rightControl':'control','caps':'caps','command':'command'}[t]
            (opt if o else req).add(t)
        return req <= held and held <= (req | opt)

    def map_index(self, held, kbtype=0):
        for first, last, ms, mod in self.layouts:
            if first <= kbtype <= last: break
        default, sels = self.modmaps[mod]
        for idx, specs in sels:
            for s in specs:
                if self._match(s, held): return ms, idx
        return ms, default

    def press(self, state, code, held=frozenset(), kbtype=0):
        """returns (output_or_None, newstate)"""
        ms, idx = self.map_index(set(held), kbtype)
        k = self.key(ms, idx, code)
        if k is None:
            return (self.terminators.get(state) if state != 'none' else None), 'none'
        kind, v = k
        if kind == 'out':
            pre = self.terminators.get(state, '') if state != 'none' else ''
            return pre + v, 'none'
        whens = self.actions[v]
        for st, out, nxt, thr, mul in whens:
            if st == state:
                if nxt: return None, nxt
                return out, 'none'
        # no match for this state: terminator + 'none' behaviour
        pre = self.terminators.get(state, '')
        for st, out, nxt, thr, mul in whens:
            if st == 'none':
                if nxt: return (pre or None), nxt
                return pre + (out or ''), 'none'
        return pre, 'none'

    def type_seq(self, seq, kbtype=0):
        state, s = 'none', ''
        for code, held in seq:
            o, state = self.press(state, code, frozenset(held), kbtype)
            if o: s += o
        return s, state
