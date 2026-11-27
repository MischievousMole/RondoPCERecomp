"""Static code discovery: from the instructions recorded as executed, follow untaken branch targets and the
fall-through paths after them, so code that no test run happened to reach is translated too.

A discovered instruction must not overlap any recorded instruction (the decoding stops when it would), and it is
translated with a live check of its own bytes, so a wrong guess can never run as native code: if the bytes are not
what was translated, the interpreter takes over. Discovered bytes are not marked as code for self-modifying-code
detection, so data the game writes is never mistaken for patched code."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dis6280 import OP, M

STOP = {'RTS', 'RTI', 'JMP', 'BRA', 'BRK'}

def ilen(op):
    return 1 + M[OP.get(op, ('NOP', 'imp'))[1]][0]

def discover(code, cov, volatile=()):
    """code: 8 KB bank image, cov: 1 KB bitmap of recorded instruction starts. Returns a 1 KB bitmap of new starts."""
    rec = [i for i in range(0x2000) if cov[i >> 3] >> (i & 7) & 1]
    owner = bytearray(0x2000)            # 1: byte of a recorded instruction, 2: its first byte
    for i in rec:
        n = ilen(code[i])
        for k in range(i, min(i + n, 0x2000)): owner[k] = max(owner[k], 1)
        owner[i] = 2
    # which 8 KB window the bank runs in: the one where most absolute JSR/JMP targets land on recorded instructions
    starts = set(rec); votes = {}
    for i in rec:
        mn, mode = OP.get(code[i], ('NOP', 'imp'))
        if mn in ('JSR', 'JMP') and mode == 'abs' and i + 2 < 0x2000:
            t = code[i + 1] | code[i + 2] << 8
            if (t & 0x1FFF) in starts: votes[t & 0xE000] = votes.get(t & 0xE000, 0) + 1
    win = max(votes, key=votes.get) if votes else None
    found = set(); used = bytearray(owner)
    def targets(i):
        mn, mode = OP.get(code[i], ('NOP', 'imp')); n = ilen(code[i]); out = []
        if mn in ('JSR', 'JMP') and mode == 'abs' and win is not None and i + 2 < 0x2000:
            t = code[i + 1] | code[i + 2] << 8
            if t & 0xE000 == win: out.append(t & 0x1FFF)
        if mode == 'rel' and i + 1 < 0x2000:
            out.append(i + n + (code[i + 1] - 256 if code[i + 1] > 127 else code[i + 1]))
        elif mode == 'zrel' and i + 2 < 0x2000:
            out.append(i + n + (code[i + 2] - 256 if code[i + 2] > 127 else code[i + 2]))
        if mn not in STOP: out.append(i + n)
        return out
    work = [t for i in rec for t in targets(i)]
    while work:
        i = work.pop()
        if not 0 <= i < 0x2000 or used[i] == 2 or i in found: continue
        op = code[i]
        if op not in OP or op in (0x00, 0xFB): continue   # not an opcode, BRK or the trap opcode
        n = ilen(op)
        if i + n > 0x2000 or any(used[k] for k in range(i, i + n)) or any(k in volatile for k in range(i, i + n)):
            continue                                       # would overlap known code or patched bytes
        found.add(i)
        for k in range(i, i + n): used[k] = 1
        used[i] = 2
        work += targets(i)
    bm = bytearray(1024)
    for i in found: bm[i >> 3] |= 1 << (i & 7)
    return bytes(bm)
