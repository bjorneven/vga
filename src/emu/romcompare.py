#!/usr/bin/env python3
"""romcompare.py - is a refactored ROM the same as the one before it? (AGENTS.md, "Verifying a change")

    python3 src/emu/romcompare.py --base <git ref> [--nasm PATH]       (make rom-compare BASE=<ref>)
    python3 src/emu/romcompare.py --images OLD764 NEW764 OLD765 NEW765  (two pairs of built images)

With --base, both images of the ref (a temporary git worktree) and of the working tree are built with
one build number (--sha 00000000) and this tree's VERSION, so the sign-on reads the same. Each pair is
first compared byte for byte; a pair that differs is run in the emulator on every model of its chip
(86c764_*.vbi: the 86C764-P with 2 and 1 MB and the 86C764X; 86c765_*.vbi: the Trio64V+ with 2 and 1 MB),
one process each, both images side by side: POST, then in every standard and VESA mode and with each
graphics font the calls of mode_calls, then the calls of GLOBAL_CALLS in mode 03h. After each call the
returned registers, the register and port writes in their order (OrderRecorder), the DDC monitor's
acknowledged addresses on a model with MMFF20 (a monitor with a fixed EDID is on the lines), video memory (the
card's and the A0000h-BFFFFh window), the DAC, the register model, the engine, the BIOS data, the
vectors and the caller's buffer segment must be equal. A far
pointer into the ROM (segment C000h) may differ in its offset, as code moves (vectors, 4F01h's window
function, the INT 10h returns with ES = C000h); every such case is counted and printed.

Exit code: 0 when every pair is the same, 1 when a pair differs (the first differences printed), 2 on
an error. Memory: one process holds two machines and the states of one call, about 400 MB.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Any, Iterator

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

BUF = 0x0900                                    # the caller's buffer segment (strings, DAC tables, state)
ROM_SEG = b'\x00\xC0'                           # segment C000h, little endian
POINTER_AREAS = ('.ivt', '.bda', '.buf')        # where a far pointer into the ROM may be (not video memory)
VESA = [0x100, 0x101, 0x102, 0x103, 0x104, 0x105, 0x107, 0x108, 0x109, 0x10A, 0x10B, 0x10C, 0x10D,
        0x10E, 0x10F, 0x110, 0x111, 0x112, 0x113, 0x114, 0x115, 0x116, 0x117, 0x118, 0x119, 0x11A]
STD = [*range(0x00, 0x08), *range(0x0D, 0x14)]
FONTS = (None, 0x1123, 0x1122, 0x1124)          # the mode's own font, then 8x8, 8x14, 8x16 (BL=00h, 24 rows)
# the models of each image: (chip code, video memory in MB)
MODELS = {'764': [('764p', 2), ('764p', 1), ('764x', 2)], '765': [('765', 2), ('765', 1)]}
Call = dict[str, int]


def mode_calls(rows: int, cols: int, height: int) -> list[Call]:
    """The calls of one mode of rows + 1 rows of cols cells of height lines: cells written and read
    back at the corners and the middle, the teletype with its control codes and on the last row,
    AH=13h in its four forms and across the end of the buffer segment, scrolls of the whole screen
    and of windows, pixels at the corners of the screen, one past its edge and far below it, the
    cursor and the page. The pixels are the mode's own: a point of another mode's screen can lie
    past the window (B800:C0EFh in mode 04h is C40EFh), where AH=0Dh reads the ROM's own bytes,
    which move with the code."""
    corner = rows << 8 | (cols - 1) & 0xFF
    mid = (rows // 2) << 8 | (cols // 2)
    c: list[Call] = []
    for pos, ch, col in ((0x0000, 0x41, 0x0F), (mid, 0xDB, 0x8C), (corner, 0x7A, 0x03), (0x0103, 0x00, 0x01)):
        c += [{'ax': 0x0200, 'dx': pos}, {'ax': 0x0900 | ch, 'bx': col | 0x0100, 'cx': 3},
              {'ax': 0x0800}, {'ax': 0x0A00 | (ch ^ 1), 'bx': col, 'cx': 2}, {'ax': 0x0800}]
    c += [{'ax': 0x0200, 'dx': 0x0000}, {'ax': 0x0800}, {'ax': 0x0200, 'dx': 0x0500}, {'ax': 0x0800}]
    c += [{'ax': 0x0E00 | ch, 'bx': 0x000E} for ch in b'Hi\r\n\x08\x07x\ty']
    c += [{'ax': 0x0200, 'dx': corner}, {'ax': 0x0E41, 'bx': 0x0007}, {'ax': 0x0E0A, 'bx': 0x0007},
          {'ax': 0x0200, 'dx': corner}, {'ax': 0x0E42, 'bx': 0x0007}]
    c += [{'ax': 0x1300 | al, 'bx': 0x0009, 'cx': 20, 'dx': mid, 'es': BUF, 'bp': 0} for al in (0, 1, 2, 3)]
    c += [{'ax': 0x1303, 'bx': 0x0000, 'cx': 40, 'dx': 0x0100, 'es': BUF, 'bp': 0xFFF0}]
    c += [{'ax': 0x0601, 'bx': 0x0700, 'cx': 0x0000, 'dx': corner}, {'ax': 0x0703, 'bx': 0x1A00, 'cx': 0x0102, 'dx': mid},
          {'ax': 0x0600, 'bx': 0x0500, 'cx': 0x0203, 'dx': 0x0510}, {'ax': 0x0702, 'bx': 0x2200, 'cx': 0, 'dx': corner},
          {'ax': 0x06FF, 'bx': 0x0700, 'cx': 0x0000, 'dx': 0xFFFF}]
    w, h = cols * 8, (rows + 1) * height
    for x, y, col in ((0, 0, 5), (10, 10, 0xFF), (w - 1, h - 1, 0x81), (w - 1, 0, 7), (w, h, 3), (300, 7000, 9)):
        c += [{'ax': 0x0C00 | col, 'cx': x, 'dx': y}, {'ax': 0x0D00, 'cx': x, 'dx': y}]
    c += [{'ax': 0x0103, 'cx': 0x0607}, {'ax': 0x0300}, {'ax': 0x0501}, {'ax': 0x0E50, 'bx': 0x0102},
          {'ax': 0x0E0D}, {'ax': 0x0E0A}, {'ax': 0x0200, 'bx': 0x0100, 'dx': corner}, {'ax': 0x0E51, 'bx': 0x0104},
          {'ax': 0x0300, 'bx': 0x0100}, {'ax': 0x0500}, {'ax': 0x0F00},
          {'ax': 0x0B00, 'bx': 0x0003}, {'ax': 0x0B00, 'bx': 0x0101}]
    return c


# the calls that are not about one mode, made in mode 03h: palette, fonts, alternate select, the
# information and state functions and VBE, with buffers at the start and across the end of BUF
GLOBAL_CALLS: list[Call] = [
    *({'ax': 0x1000, 'bx': 0x3F00 | n} for n in (0, 7, 15)), {'ax': 0x1001, 'bx': 0x0500},
    {'ax': 0x1002, 'es': BUF, 'dx': 0x0100}, {'ax': 0x1003, 'bx': 0}, {'ax': 0x1003, 'bx': 1},
    {'ax': 0x1007, 'bx': 0x0003}, {'ax': 0x1008}, {'ax': 0x1009, 'es': BUF, 'dx': 0x0200},
    {'ax': 0x1010, 'bx': 0x0021, 'cx': 0x2A15, 'dx': 0x3F00}, {'ax': 0x1012, 'bx': 0, 'cx': 256, 'es': BUF, 'dx': 0xFF00},
    {'ax': 0x1013, 'bx': 0x0100}, {'ax': 0x1013, 'bx': 0x0000}, {'ax': 0x1015, 'bx': 0x0021},
    {'ax': 0x1017, 'bx': 0, 'cx': 256, 'es': BUF, 'dx': 0x0400}, {'ax': 0x1018, 'bx': 0x00F0}, {'ax': 0x1019},
    {'ax': 0x101A}, {'ax': 0x101B, 'bx': 0x0010, 'cx': 32},
    {'ax': 0x1100, 'bx': 0x1000, 'cx': 2, 'dx': 0x41, 'es': BUF, 'bp': 0x0800},
    {'ax': 0x1101, 'bx': 0}, {'ax': 0x1102, 'bx': 0}, {'ax': 0x1103, 'bx': 0x0001}, {'ax': 0x1104, 'bx': 0},
    {'ax': 0x1110, 'bx': 0x0E00, 'cx': 1, 'dx': 0x42, 'es': BUF, 'bp': 0x0800},
    {'ax': 0x1111, 'bx': 0}, {'ax': 0x1112, 'bx': 0}, {'ax': 0x1114, 'bx': 0},
    *({'ax': 0x1130, 'bx': bh << 8} for bh in range(8)),
    {'ax': 0x1200, 'bx': 0x0010}, {'ax': 0x1200, 'bx': 0x0030}, {'ax': 0x1201, 'bx': 0x0030},
    {'ax': 0x1202, 'bx': 0x0030}, {'ax': 0x1200, 'bx': 0x0031}, {'ax': 0x1201, 'bx': 0x0031},
    {'ax': 0x1200, 'bx': 0x0033}, {'ax': 0x1200, 'bx': 0x0034}, {'ax': 0x1200, 'bx': 0x0036},
    {'ax': 0x1201, 'bx': 0x0032}, {'ax': 0x1200, 'bx': 0x0032}, {'ax': 0x1202, 'bx': 0x0032},
    {'ax': 0x1201, 'bx': 0x0036}, {'ax': 0x1012, 'bx': 0, 'cx': 16, 'es': BUF, 'dx': 0}, {'ax': 0x1202, 'bx': 0x0036},
    {'ax': 0x1200, 'bx': 0x0036}, {'ax': 0x1200, 'bx': 0x0020}, {'ax': 0x0003},
    {'ax': 0x1A00}, {'ax': 0x1A01, 'bx': 0x0008}, {'ax': 0x1B00, 'bx': 0, 'es': BUF, 'di': 0x1000},
    *({'ax': 0x1C00, 'cx': cx} for cx in (0, 1, 2, 4, 3, 5, 6, 0xFFF8, 0xFFFF)),
    *({'ax': 0x1C00 | al, 'cx': cx, 'es': BUF, 'bx': 0x2000} for cx in (1, 2, 4, 6, 7) for al in (1, 2)),
    {'ax': 0x1C03, 'cx': 7}, *({'ax': 0x1C00 | al, 'cx': 7, 'es': BUF, 'bx': 0x2000} for al in (0, 1, 2)),
    {'ax': 0x1202, 'bx': 0x0035, 'es': BUF, 'dx': 0x6000}, {'ax': 0x1203, 'bx': 0x0035, 'es': BUF, 'dx': 0x6000},
    {'ax': 0x1200, 'bx': 0x0035, 'es': BUF, 'dx': 0x6100}, {'ax': 0x1200, 'bx': 0x0032},   # off, then on again
    {'ax': 0x1204, 'bx': 0x0035}, {'ax': 0x0003},
    {'ax': 0x1C01, 'cx': 7, 'es': BUF, 'bx': 0xFF00}, {'ax': 0x1C02, 'cx': 7, 'es': BUF, 'bx': 0xFF00},
    {'ax': 0x4F00, 'es': BUF, 'di': 0x3000},
    *({'ax': 0x4F01, 'cx': n, 'es': BUF, 'di': 0x3200} for n in (0x100, 0x101, 0x103, 0x111, 0x117, 0x120)),
    {'ax': 0x4F02, 'bx': 0x0101}, {'ax': 0x4F03},
    {'ax': 0x4F05, 'bx': 0x0000, 'dx': 3}, {'ax': 0x4F05, 'bx': 0x0100}, {'ax': 0x4F05, 'bx': 0x0001, 'dx': 1},
    {'ax': 0x4F05, 'bx': 0x0000, 'dx': 0}, {'ax': 0x4F05, 'bx': 0x0100}, {'ax': 0x4F05, 'bx': 0x0000, 'dx': 0x7FFF},
    {'ax': 0x4F06, 'bx': 0x0000, 'cx': 1024}, {'ax': 0x4F06, 'bx': 0x0001},
    {'ax': 0x4F07, 'bx': 0x0000, 'cx': 8, 'dx': 4}, {'ax': 0x4F07, 'bx': 0x0001},
    {'ax': 0x4F08, 'bx': 0x0800}, {'ax': 0x4F08, 'bx': 0x0001},
    *({'ax': 0x4F04, 'dx': 0, 'cx': cx} for cx in (0x0F, 0x08, 0x0C, 0x00)),
    {'ax': 0x4F04, 'dx': 1, 'cx': 0x08, 'es': BUF, 'bx': 0x4400}, {'ax': 0x4F04, 'dx': 2, 'cx': 0x08, 'es': BUF, 'bx': 0x4400},
    {'ax': 0x4F04, 'dx': 1, 'cx': 0x0F, 'es': BUF, 'bx': 0x4000},
    {'ax': 0x0003}, {'ax': 0x4F04, 'dx': 2, 'cx': 0x0F, 'es': BUF, 'bx': 0x4000},
    {'ax': 0x4F10, 'bx': 0x0000, 'es': 0, 'di': 0}, {'ax': 0x4F10, 'bx': 0x0101}, {'ax': 0x4F10, 'bx': 0x0002},
    {'ax': 0x4F10, 'bx': 0x0001}, {'ax': 0x4F15, 'bx': 0x0000}, {'ax': 0x4F15, 'bx': 0x0001, 'cx': 0, 'dx': 0, 'es': BUF, 'di': 0x5000},
    {'ax': 0x4FFF}, {'ax': 0x0003}]


class OrderRecorder:
    """A mixin for testkit.Recorder that logs every register and port write as a value, in order:
    (CR/SR/GR, index, value) for a data write to the CRTC, sequencer or graphics controller, as one
    16-bit OUT or as index and data apart; (port, value) for any other port. Index writes alone are
    left out (the indexes a call leaves are in the state). So two images that write the same
    registers in the same order match, also when one reaches a register in another way (sr_mod or
    sr_get and sr_set); one that writes them in another order does not (issue #220: the order of a
    mode set's steps mattered on the cards)."""

    writes: list[tuple[Any, ...]]
    index: dict[str, int]                       # the index each pair was last written, as the ROM wrote it

    def log_out(self, port: int, size: int, val: int) -> None:
        # the indexes as written, not as the model holds them: a chip that sleeps (AH=12h BL=32h,
        # 35h) ignores an index byte, and a word write and two byte writes must log the same
        pairs = {0x3C4: 'SR', 0x3CE: 'GR', 0x3D4: 'CR', 0x3B4: 'CR'}
        if not hasattr(self, 'index'):
            self.index = {'SR': 0, 'GR': 0, 'CR': 0}
        if port in pairs:
            self.index[pairs[port]] = val & 0xFF
            if size == 2:
                self.writes.append((pairs[port], val & 0xFF, val >> 8))
        elif port - 1 in pairs and size == 1:
            reg = pairs[port - 1]
            self.writes.append((reg, self.index[reg], val))
        else:
            self.writes.append((port, val))


def state(m: Any) -> dict[str, Any]:
    """The state after a call. Only the states of one step are alive at a time (two of up to 4 MB),
    never a list of them: keeping every step's video memory took more than the machine had."""
    m.sync()
    r = {k: (dict(v) if isinstance(v, dict) else v) for k, v in m.r.items() if k not in ('dpll', 'pci_w')}
    writes, m.writes = tuple(m.writes), []
    return {'writes': writes, 'vram': bytes(m.vram), 'window': m.mem(0xA0000, 0x20000), 'dac': m.dac_bytes(), 'r': r,
            'bda': m.mem(0x400, 0x100), 'ivt': m.mem(0, 0x400), 'buf': m.mem(BUF * 16, 0x10000),
            'ge': m.ge_cmds, 'eng': repr(sorted(vars(m.engine).items())),
            'ddc': tuple(getattr(m, 'ddc_acks', None) or ())}


def run(rom: bytes) -> Iterator[tuple[str, Any]]:
    """(step, (returned registers or the error, state)) after POST and each call, on one machine."""
    from testkit import Recorder

    class Machine(OrderRecorder, Recorder):
        ddc_acks: list[int] | None = None       # the DDC monitor's acknowledged addresses

        def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
            self.log_out(port, size, val)
            Recorder._out(self, uc, port, size, val, ud)
    m = Machine(rom)
    m.writes = []
    from vgaemu import CHIPS, DdcMonitor, Machine as Model
    if CHIPS[Model.chip]['mmff20']:             # a monitor on the DDC lines: 4F15h's transfers run
        edid = bytearray(range(128))
        edid[127] = -sum(edid[:127]) & 0xFF     # its sum 00h, a valid block
        monitor = DdcMonitor(bytes(edid))
        m.attach_ddc(monitor)
        m.ddc_acks = monitor.acks
    m.post()
    m.mu.mem_write(BUF * 16, bytes(b for i in range(0x8000) for b in (0x40 + i % 40, 0x10 + i % 0x70)))
    yield 'post', ({}, state(m))

    def call(regs: Call) -> Any:
        try:
            return m.int10(**regs)
        except RuntimeError as e:
            return str(e)
    for mode in STD + VESA:
        for font in FONTS:
            name = '%03Xh' % mode + ('' if font is None else ' font %04Xh' % font)
            yield name + ' set', (call({'ax': 0x4F02, 'bx': mode} if mode > 0xFF else {'ax': mode}), state(m))
            if font is not None:
                yield name + ' font', (call({'ax': font, 'bx': 0, 'dx': 24}), state(m))
            rows, cols = m.mem(0x484, 1)[0], struct.unpack('<H', m.mem(0x44A, 2))[0]
            for i, regs in enumerate(mode_calls(rows, cols, max(1, m.mem(0x485, 1)[0]))):
                yield '%s #%d AX=%04Xh' % (name, i, regs['ax']), (call(regs), state(m))
    for i, regs in enumerate(GLOBAL_CALLS):
        yield 'global #%d AX=%04Xh' % (i, regs['ax']), (call(regs), state(m))


def rom_pointer(a: bytes, b: bytes, i: int) -> bool:
    """Byte i of a and b lies in the offset of a far pointer to segment C000h in both."""
    return any(a[j + 2:j + 4] == ROM_SEG == b[j + 2:j + 4] for j in (i - 1, i) if j >= 0)


def diff(a: Any, b: Any, path: str, moved: list[str]) -> list[str]:
    """The differences of a and b; far pointers into the ROM that only moved go into moved."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            if k in ('bx', 'bp', 'di') and a.get('es') == 0xC000 == b.get('es') and a.get(k) != b.get(k):
                moved.append('%s.%s' % (path, k))           # ES:reg into the ROM
                continue
            out += diff(a.get(k), b.get(k), '%s.%s' % (path, k), moved)
        return out
    if isinstance(a, tuple) and isinstance(b, tuple):
        out = [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, '%s[%d]' % (path, i), moved)]
        if len(a) != len(b):
            out.append('%s: %d items, %d items' % (path, len(a), len(b)))
        return out
    if isinstance(a, bytes) and isinstance(b, bytes) and len(a) == len(b) and a != b:
        idx = [i for i in range(len(a)) if a[i] != b[i]]
        real = [i for i in idx if not (path.endswith(POINTER_AREAS) and rom_pointer(a, b, i))]
        if len(real) < len(idx):
            moved.append(path)
        return ['%s: %d bytes differ, first at %Xh (%02Xh, %02Xh)' % (path, len(real), real[0], a[real[0]], b[real[0]])] \
            if real else []
    return [] if a == b else ['%s: %r, %r' % (path, a, b)]


def compare(old: str, new: str, chip: str, mb: int, show: int = 12) -> tuple[bool, str]:
    """Run both images on one model side by side; (the same?, the report)."""
    from vgaemu import Machine, CHIP_CODES, CHIP_CR2F
    Machine.chip, Machine.vram, Machine.cr2f = CHIP_CODES[chip], mb, CHIP_CR2F.get(chip)
    roms = [open(p, 'rb').read()[:0x8000] for p in (old, new)]
    steps, bad, calls_moved = 0, 0, 0
    moved: list[str] = []
    lines: list[str] = []
    for (name, sa), (_, sb) in zip(run(roms[0]), run(roms[1])):
        steps += 1
        here: list[str] = []
        d = diff(sa, sb, '', here)
        calls_moved += bool(here)
        moved += here
        if d:
            bad += 1
            if bad <= show:
                lines.append('  %s: %s' % (name, '; '.join(d[:4])))
    head = '%s %s, %d MB: %d calls, %d differ; after %d calls a pointer into the ROM moved (%s)' % (
        os.path.basename(new), chip, mb, steps, bad, calls_moved, ', '.join(sorted(set(moved)))[:200] or '-')
    return bad == 0, '\n'.join([head] + lines)


def build(src: str, out: str, nasm: str, version: str, fonts: str) -> None:
    """Both images of the tree src into the folder out, with build number 00000000 and VERSION version."""
    build_py = os.path.join(src, 'src', 'rom', 'build.py')
    text = open(build_py).read()
    open(build_py, 'w').write(re.sub(r'(?m)^VERSION = "[^"]*"', 'VERSION = "%s"' % version, text))
    try:
        for chip in ('764', '765'):
            subprocess.run([sys.executable, build_py, '--nasm', nasm, '--fonts', fonts, '--chip', chip, '--sha',
                            '00000000', '-o', os.path.join(out, '86c%s.vbi' % chip)], check=True, capture_output=True)
    finally:
        open(build_py, 'w').write(text)


def build_pair(base: str, nasm: str, work: str) -> list[tuple[str, str, str]]:
    """Build the ref base and the working tree into work; [(chip, old image, new image)]."""
    version = re.search(r'(?m)^VERSION = "([^"]*)"', open(os.path.join(REPO, 'src', 'rom', 'build.py')).read())
    assert version
    fonts = os.path.join(REPO, 'build', 'fonts')
    tree = os.path.join(work, 'base')
    subprocess.run(['git', '-C', REPO, 'worktree', 'add', '--detach', '-q', tree, base], check=True)
    try:
        build(tree, os.path.join(work, 'old'), nasm, version.group(1), fonts)
    finally:
        subprocess.run(['git', '-C', REPO, 'worktree', 'remove', '--force', tree], check=True)
    build(REPO, os.path.join(work, 'new'), nasm, version.group(1), fonts)
    return [(c, os.path.join(work, 'old', '86c%s.vbi' % c), os.path.join(work, 'new', '86c%s.vbi' % c))
            for c in ('764', '765')]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--base', help='the git ref to compare the working tree with')
    ap.add_argument('--images', nargs=4, metavar=('OLD764', 'NEW764', 'OLD765', 'NEW765'))
    ap.add_argument('--nasm', default=os.environ.get('NASM', 'nasm'), help='NASM 3.02 (default $NASM)')
    ap.add_argument('-j', type=int, default=4, help='processes at a time (about 400 MB each; default 4)')
    a = ap.parse_args()
    if bool(a.base) == bool(a.images):
        ap.error('give --base or --images')
    with tempfile.TemporaryDirectory() as work:
        if a.base:
            pairs = build_pair(a.base, os.path.abspath(a.nasm) if os.sep in a.nasm else a.nasm, work)
        else:
            pairs = [('764', a.images[0], a.images[1]), ('765', a.images[2], a.images[3])]
        jobs = []
        for chip, old, new in pairs:
            if open(old, 'rb').read() == open(new, 'rb').read():
                print('86c%s.vbi: byte-identical' % chip)
            else:
                jobs += [(old, new, model, mb) for model, mb in MODELS[chip]]
        same = True
        with concurrent.futures.ProcessPoolExecutor(max_workers=a.j) as pool:
            for ok, report in pool.map(compare, *zip(*jobs)) if jobs else []:
                print(report, flush=True)
                same = same and ok
    print('romcompare: %s' % ('the same' if same else 'DIFFERENT'))
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())
