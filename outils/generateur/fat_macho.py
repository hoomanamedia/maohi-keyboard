"""Assemble des exécutables Mach-O « fins » en un exécutable universel (équivalent de lipo -create).
Utilisé seulement pour fabriquer l'application hors d'un Mac (sur Mac, clang -arch … le fait directement).
Usage : python3 fat_macho.py <sortie> <mach-o 1> <mach-o 2> …
"""
import struct, sys

out, inputs = sys.argv[1], sys.argv[2:]
ALIGN = 14                                    # 2^14 = 16 Ko, alignement exigé pour arm64
slices, pos = [], 1 << ALIGN
for path in inputs:
    data = open(path, 'rb').read()
    magic, cpu, sub = struct.unpack_from('<Iii', data, 0)
    if magic != 0xfeedfacf: sys.exit(f'{path} : pas un Mach-O 64 bits')
    pos = (pos + (1 << ALIGN) - 1) & ~((1 << ALIGN) - 1)
    slices.append((cpu, sub, pos, data)); pos += len(data)
with open(out, 'wb') as f:
    f.write(struct.pack('>II', 0xcafebabe, len(slices)))
    for cpu, sub, off, data in slices:
        f.write(struct.pack('>iiIII', cpu, sub, off, len(data), ALIGN))
    for cpu, sub, off, data in slices:
        f.write(b'\0' * (off - f.tell())); f.write(data)
