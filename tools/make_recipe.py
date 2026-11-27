"""Build recipe/overlays.txt: for every translated bank version, which offsets are instructions and where
each run of instruction bytes can be read from the disc's data track. Contains no game bytes.
Usage: make_recipe.py OVL_DIR DATA_ISO OUT [SYSCARD.pce]
System Card banks (00-1F) are located in the System Card dump instead (R lines)."""
import sys, os, glob, zlib
sys.path.insert(0, os.path.dirname(__file__))
from dis6280 import OP, M
from discover import discover
VOL = {}
for line in open(os.path.join(os.path.dirname(__file__), 'volatile.txt')):
    line = line.split('#')[0].strip()
    if not line: continue
    b, rest = line.split(':'); o, n = (rest.split('+') + ['1'])[:2]
    VOL.setdefault(int(b, 16), set()).update(range(int(o, 16), int(o, 16) + int(n)))
ndisc = 0
ovl_dir, iso, out = sys.argv[1:4]
disc = open(iso, 'rb').read()
rom = open(sys.argv[4], 'rb').read()[-0x40000:] if len(sys.argv) > 4 else None
lines = []; nseg = 0; missing = 0
for covf in sorted(glob.glob(os.path.join(ovl_dir, 'cov_*.bin'))):
    key = os.path.basename(covf)[4:-4]; bank = int(key[:2], 16)
    if bank < 0x20 and rom is None: continue
    src = rom if bank < 0x20 else disc; tag = 'R' if bank < 0x20 else 'S'
    code = open(os.path.join(ovl_dir, f'bank_{key}.bin'), 'rb').read(); cov = open(covf, 'rb').read()
    dsc = discover(code, cov, () if bank == 0xF8 else VOL.get(bank, ()))
    ndisc += sum(bin(x).count('1') for x in dsc)
    need = bytearray(0x2000)
    for i in range(0x2000):
        if (cov[i >> 3] | dsc[i >> 3]) >> (i & 7) & 1:
            n = 1 + M[OP.get(code[i], ('NOP', 'imp'))[1]][0]
            for k in range(i, min(i + n, 0x2000)): need[k] = 1
    # runs of needed bytes
    runs = []; i = 0
    while i < 0x2000:
        if need[i]:
            j = i
            while j < 0x2000 and need[j]: j += 1
            runs.append((i, j)); i = j
        else: i += 1
    segs = []
    for a, b in runs:
        pos = src.find(code[a:b])
        if pos < 0:   # split the run until every piece is found
            stack = [(a, b)]
            while stack:
                x, y = stack.pop()
                p = src.find(code[x:y])
                if p >= 0: segs.append((x, y - x, p))
                elif y - x > 1: m = (x + y) // 2; stack += [(m, y), (x, m)]
                else: missing += 1
        else: segs.append((a, b - a, pos))
    segs.sort()
    crc = zlib.crc32(bytes(code[i] if need[i] else 0 for i in range(0x2000)))
    nseg += len(segs)
    lines.append(f'O {key} {crc:08x} {cov.hex()} {dsc.hex()}')
    lines += [f'{tag} {o:04x} {n} {p:x}' for o, n, p in segs]
open(out, 'w').write('# Rondo recomp overlay recipe: O bank_hash crc32(code bytes) executed-bitmap discovered-bitmap / S bank_offset length disc_offset / R ... syscard_offset\n' + '\n'.join(lines) + '\n')
print(f'{len([l for l in lines if l[0]=="O"])} overlays, {ndisc} instructions discovered, {nseg} segments, {missing} bytes not found on disc')
