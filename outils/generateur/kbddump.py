# Décode les tables d'une DLL de clavier Windows (KbdLayerDescriptor) pour vérifier le .klc.
# Usage : python3 kbddump.py MAOHI.dll 4   (4 = DLL 32 bits, 8 = DLL WOW64/64 bits) ; nécessite pefile.
import pefile, struct, sys
f, psz = sys.argv[1], int(sys.argv[2])
pe = pefile.PE(f); base = pe.OPTIONAL_HEADER.ImageBase
img = pe.get_memory_mapped_image()
def u8(a): return img[a]
def u16(a): return struct.unpack_from('<H', img, a)[0]
def u32(a): return struct.unpack_from('<I', img, a)[0]
def ptr(a): v = struct.unpack_from('<Q' if psz==8 else '<I', img, a)[0]; return v - base if v else 0
exp = pe.DIRECTORY_ENTRY_EXPORT.symbols[0].address
code = img[exp:exp+16]
# i386: B8 imm32 (mov eax, imm) ; wow64 builds also use mov eax
assert code[0] == 0xB8, code.hex()
kt = struct.unpack_from('<I', code, 1)[0] - base
def al(o, n): return (o + n - 1)//n*n
o = kt
pMods = ptr(o); o += psz
pVkTab = ptr(o); o += psz
pDead = ptr(o); o += psz
o += psz*3  # keynames
pVSC = ptr(o); o += psz
bMax = u8(o); o = al(o+1, psz)
# modifiers
pVkToBit = ptr(pMods); wMax = u16(pMods+psz); modnum = [u8(pMods+psz+2+i) for i in range(wMax+1)]
bits = []
a = pVkToBit
while u8(a): bits.append((u8(a), u8(a+1))); a += 2
print('VK_TO_BIT', [(hex(v), b) for v, b in bits], 'ModNumber', modnum)
vsc = [u16(pVSC + 2*i) for i in range(bMax)]
vk2sc = {}
for sc, v in enumerate(vsc):
    vk2sc.setdefault(v & 0xff, sc)
a = pVkTab
while ptr(a):
    p = ptr(a); n = u8(a+psz); cb = u8(a+psz+1)
    print(f'-- table n={n} cb={cb}')
    while u8(p):
        vk, attr = u8(p), u8(p+1)
        w = [u16(p+2+2*i) for i in range(n)]
        sc = vk2sc.get(vk)
        def fmt(x):
            return {0xF000:'NONE', 0xF001:'DEAD', 0xF002:'LGTR'}.get(x, f'{x:04x}')
        print(f'SC={sc if sc is None else format(sc,"02x")} VK={vk:02x} attr={attr} ' + ' '.join(fmt(x) for x in w))
        p += cb
    a += al(psz+2, psz)
print('-- deadkeys')
a = pDead
while u32(a):
    both = u32(a); print(f'accent {both>>16:04x} + {both&0xffff:04x} -> {u16(a+4):04x} flags {u16(a+6)}')
    a += 8
