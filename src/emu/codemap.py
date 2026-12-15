#!/usr/bin/env python3
"""codemap.py - which bytes of the video BIOS are code, and how much of that code the tests execute.

    python3 src/emu/tests.py --rom build/video/rein/86c765_m55.vbi --coverage cov.bin
                                   (records what the tests execute)
    python3 src/emu/codemap.py --rom build/video/rein/86c765_m55.vbi --cover cov.bin \
                               --listing build/listing/86c765_m55.lst --map build/listing/86c765_m55.map [--list] [--min 8]
    make coverage          (both images, from their listings; fails under the 90 % goal of AGENTS.md)

With --listing and --map (build.py writes both, the Makefile into build/listing/), the code is what NASM
assembled: every byte listed for an instruction in the .text section. db/dw/dd rows, times, align
and incbin are data, and so are the modedata and fonts sections. A row's address is its section's
start in the map plus the row's offset. The listed bytes are compared with the image (but for the
checksum at 06h and the PCI IDs, which build.py patches, and references to other sections, which
NASM lists in brackets): a listing of another build stops the run. This is the measure to compare
two images by (issue #394).

Without a listing (an image built elsewhere) the code of the lower 32 KB is a guess, found by
recursive descent with capstone (16-bit x86): from the POST
entry (offset 3), the INT 10h entry (from the ROM header's jump and the vectors POST sets are taken from
the executed code), every basic block the tests ran, and every direct jump, call and loop target found
on the way. Indirect jumps and calls through a word table in the ROM (jmp/call [cs:bx+table] and
[bx+table] with CS) add the table's entries as long as they point to plausible code. Everything not
reached this way is data (tables, fonts, strings, padding) or code nothing reaches; neither
counts. Data that looks like code stops the walk where real code starts, so the figure moves between
images whose code hardly changed. Needs python3 with the capstone package (pyproject.toml, extra
"coverage").

Coverage = bytes of code the tests executed / bytes of code. --list prints the code ranges no test
executed (at least --min bytes), with the nearest entry point (with a listing: label) before them,
to see which functions need tests.
"""
from __future__ import annotations

import argparse, re, struct, sys
from typing import Any, Iterable

ROMSZ = 0x8000
STOP = {'ret', 'retf', 'iret', 'jmp', 'ljmp', 'hlt'}
BRANCH = {'jmp', 'call', 'loop', 'loope', 'loopne', 'jcxz', 'jecxz'}
DATA = {'db', 'dw', 'dd', 'dq', 'dt', 'do', 'times', 'incbin', 'align', 'alignb',
        'resb', 'resw', 'resd', 'resq'}        # listing rows that are not instructions
capstone: Any = None                        # imported by load_capstone, only for an image without a listing
X: Any = None


def load_capstone() -> None:
    """Import capstone for the recursive descent (no listing)."""
    global capstone, X
    try:
        import capstone as cs
        from capstone import x86_const
    except ImportError:
        print('codemap.py needs the capstone package without --listing: pip install capstone', file=sys.stderr)
        sys.exit(2)
    capstone, X = cs, x86_const


# a listing row with bytes: line number, offset in its section, the bytes (in brackets: a reference to another
# section, relative to it), "-" when the bytes go on in the next row, a times count, the source
ROW = re.compile(r'^ *\d+ ([0-9A-F]{8}) ((?:[0-9A-F]{2}|\[[0-9A-F]*\]|\([0-9A-F]*\))+)(-?)(<rep [^>]*>)?(.*)$')


def is_jcc(mn: str) -> bool:
    """mn is a conditional jump (any j* but jmp)."""
    return mn.startswith('j') and mn not in ('jmp',)


class Map:
    """The code map of a ROM image: which bytes are instructions, the entry points, the jump tables."""

    def __init__(self, rom: bytes) -> None:
        self.rom = rom
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_16)
        self.md.detail = True
        self.code = bytearray(ROMSZ)          # 1: instruction byte, 2: instruction start
        self.entries: set[int] = set()
        self.tables: dict[int, list[int]] = {}

    def insn(self, off: int) -> Any:
        """The capstone instruction at off, or None if none decodes."""
        for i in self.md.disasm(self.rom[off:off + 16], off):
            return i
        return None

    def plausible(self, off: int, n: int = 3) -> bool:
        """n instructions decode at off without running out of the ROM or into zero padding."""
        for _ in range(n):
            if not 0x60 <= off < ROMSZ:
                return False
            i = self.insn(off)
            if i is None or self.rom[off:off + 2] == b'\x00\x00':
                return False
            if i.mnemonic in STOP:
                return True
            off += i.size
        return True

    def table(self, base: int) -> list[int]:
        """Word table of code offsets at base. Zero words before the first entry are skipped (a table
        indexed from a nonzero number, e.g. [si+table] with SI = 2 * BH and BH >= 2)."""
        out: list[int] = []
        for k in range(128):
            a = base + 2 * k
            if a + 2 > ROMSZ or self.code[a] or self.code[a + 1]:
                break
            t = struct.unpack_from('<H', self.rom, a)[0]
            if t == 0 and not out and k < 4:
                continue
            if not self.plausible(t):
                break
            out.append(t)
        return out

    def walk(self, seeds: Iterable[int]) -> None:
        """Recursive descent from the seed offsets: mark every instruction reached in self.code."""
        work = list(seeds)
        while work:
            off = work.pop()
            while 0 <= off < ROMSZ and not self.code[off] & 2:
                i = self.insn(off)
                if i is None:
                    break
                if any(self.code[off + k] & 1 for k in range(i.size)):
                    break                       # runs into the middle of a known instruction
                for k in range(i.size):
                    self.code[off + k] |= 1
                self.code[off] |= 2
                mn = i.mnemonic
                if (mn in BRANCH or is_jcc(mn)) and i.operands:
                    op = i.operands[0]
                    if op.type == X.X86_OP_IMM:
                        t = op.imm & 0xFFFF
                        if t < ROMSZ:
                            work.append(t)
                            if mn == 'call':
                                self.entries.add(t)
                    elif op.type == X.X86_OP_MEM and mn in ('jmp', 'call'):
                        mem = op.mem
                        seg_cs = mem.segment == X.X86_REG_CS or i.prefix[1] == 0x2E
                        if mem.base in (X.X86_REG_BX, X.X86_REG_SI, X.X86_REG_DI) and mem.disp and \
                                (seg_cs or mem.segment == X.X86_REG_INVALID):
                            base = mem.disp & 0xFFFF
                            if base < ROMSZ and base not in self.tables:
                                ents = self.table(base)
                                self.tables[base] = ents
                                for t in ents:
                                    self.entries.add(t)
                                    work.append(t)
                if mn in ('ljmp', 'lcall') and len(i.operands) == 2:
                    seg, t = i.operands[0].imm, i.operands[1].imm
                    if seg == 0xC000 and t < ROMSZ:
                        work.append(t)
                if mn in STOP:
                    break
                off += i.size


def section_starts(mapfile: str) -> dict[str, int]:
    """The start of every section in NASM's map (the "Sections (summary)" table: vstart, start, stop,
    length, class, name)."""
    with open(mapfile) as f:
        rows = re.findall(r'^\s*[0-9A-F]+\s+([0-9A-F]+)\s+[0-9A-F]+\s+[0-9A-F]+\s+\S+\s+(\S+)$', f.read(), re.M)
    return {name: int(start, 16) for start, name in rows}


def labels(mapfile: str) -> dict[int, str]:
    """The labels of .text in NASM's map ([map symbols]), local ones (with a dot) left out."""
    with open(mapfile) as f:
        text = f.read().partition('-- Symbols')[2]
    part = text.split('---- Section .text', 1)[1].split('---- Section', 1)[0] if '---- Section .text' in text else ''
    return {int(off, 16): name for off, name in re.findall(r'^\s+([0-9A-F]+)\s+[0-9A-F]+\s+([A-Za-z_]\w*)$',
                                                           part, re.M)}


def is_data(src: str) -> bool:
    """A listing row's source is data, not an instruction: db, dw, times... first, after a label or not."""
    words = re.sub(r'^\s*(?:<\d+>)?\s*[\w.@$?%]+:', '', src).split(';', 1)[0].lower().split()
    return bool(set(words[:2]) & DATA)


def listing_code(rom: bytes, lstfile: str, mapfile: str) -> tuple[bytearray, list[int]]:
    """The code map from the build's NASM listing: 1 for each byte of an instruction in .text. Also the
    offsets where a listed byte differs from the image (other than those build.py patches)."""
    starts = section_starts(mapfile)
    if '.text' not in starts:
        sys.exit('codemap.py: no .text section in the map %s' % mapfile)
    pcir = struct.unpack_from('<H', rom, 0x18)[0]
    patched = {6} | set(range(pcir + 4, pcir + 8))     # the checksum and the PCI IDs (--vendor, --device)
    code, bad = bytearray(ROMSZ), []
    section, data, cont = '.text', True, False
    with open(lstfile, encoding='latin-1') as f:
        for line in f:
            sec = re.match(r'^ *\d+ {26,}(?:<\d+> ?)?\s*\[?(?:section|segment)\s+([^\s\]]+)', line, re.I)
            if sec:
                section = sec.group(1)
                continue
            m = ROW.match(line.rstrip('\n'))
            if not m or section not in starts:
                continue
            if not cont:                    # a continuation row is what the row before it is
                data = section != '.text' or bool(m.group(4)) or is_data(m.group(5))
            cont = bool(m.group(3))
            off = starts[section] + int(m.group(1), 16)
            for tok in re.findall(r'[0-9A-F]{2}|\[[0-9A-F]*\]|\([0-9A-F]*\)', m.group(2)):
                n = 1 if tok[0] not in '[(' else (len(tok) - 2) // 2
                for k in range(n):
                    if off + k >= ROMSZ:
                        continue
                    if not data:
                        code[off + k] = 1
                    if n == 1 and tok[0] not in '[(' and rom[off] != int(tok, 16) and off not in patched:
                        bad.append(off)
                off += n
    return code, bad


def gaps(code: bytes | bytearray, ex: bytes, entries: dict[int, str], least: int) -> None:
    """--list: print the runs of code no test executed, at least least bytes, with the entry before them."""
    ents = sorted(entries)
    i = 0
    while i < ROMSZ:
        if not (code[i] & 1 and not ex[i] & 1):
            i += 1
            continue
        j = i
        while j < ROMSZ and not ex[j] & 1 and (code[j] & 1 or (j + 1 < ROMSZ and code[j + 1] & 1 and not ex[j + 1] & 1)):
            j += 1
        n = sum(1 for k in range(i, j) if code[k] & 1)
        if n >= least:
            e = max([x for x in ents if x <= i] or [0])
            print('%04X-%04X %5d bytes not executed (entry %04X%s)' % (i, j - 1, n, e,
                                                                     ' ' + entries[e] if entries.get(e) else ''))
        i = j


def capstone_code(rom: bytes, ex: bytes) -> tuple[bytearray, dict[int, str], int]:
    """The code map by recursive descent from the executed blocks (no listing), its entry points and
    its jump table count."""
    load_capstone()
    m = Map(rom)
    seeds = [3] + [i for i in range(ROMSZ) if ex[i] & 2]
    m.entries.update(seeds[:1])
    m.walk(seeds)
    return bytearray(b & 1 for b in m.code), dict.fromkeys(m.entries, ''), len(m.tables)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('--rom', required=True)
    ap.add_argument('--cover', required=True, help='coverage file of src/emu/tests.py --coverage')
    ap.add_argument('--listing', help="the image's NASM listing (build.py --listing): the code from it, not guessed")
    ap.add_argument('--map', help="the image's NASM map (build.py --map), with --listing")
    ap.add_argument('--list', action='store_true', help='list the code ranges no test executed')
    ap.add_argument('--min', type=int, default=8, help='smallest unexecuted range to list (bytes)')
    ap.add_argument('--fail-under', type=float, default=0, help='exit code 1 when coverage is below this %%')
    a = ap.parse_args()
    if bool(a.listing) != bool(a.map):
        ap.error('--listing and --map go together')
    with open(a.rom, 'rb') as f:
        rom = f.read()[:ROMSZ]
    with open(a.cover, 'rb') as f:
        ex = f.read()[:ROMSZ]
    if a.listing:
        code, bad = listing_code(rom, a.listing, a.map)
        if bad:
            print('codemap.py: %d bytes of %s differ from %s (first at %04X): the listing of another build'
                  % (len(bad), a.listing, a.rom, bad[0]), file=sys.stderr)
            return 2
        entries, how = labels(a.map), 'from the NASM listing'
    else:
        code, entries, ntab = capstone_code(rom, ex)
        how = 'guessed by recursive descent, %d tables' % ntab
    ncode = sum(code)
    run = sum(1 for i in range(ROMSZ) if code[i] and ex[i] & 1)
    pct = 100.0 * run / max(1, ncode)
    outside = sum(1 for i in range(ROMSZ) if ex[i] & 1 and not code[i])
    print('%s: code %d bytes (%s), executed by the tests %d bytes: %.1f%%' % (a.rom, ncode, how, run, pct))
    if outside:
        print('note: %d executed bytes outside the code map' % outside)
    if a.list:
        gaps(code, ex, entries, a.min)
    if pct < a.fail_under:
        print('codemap.py: coverage %.1f%% is under %g%%' % (pct, a.fail_under), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
