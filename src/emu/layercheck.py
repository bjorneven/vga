"""layercheck.py - which code of the ROM touches the chip's extension registers (rom.image.layers).

Generic code (Layer: generic, src/rom/CLAUDE.md "Layers") touches no register or port the IBM VGA
lacks: on the Trio64 CR2D and up, SR08 and up, 46E8h, 102h, 4AE8h and the graphics engine's ports
(xxE8h from 42E8h up). It reaches them through a chip_ hook. make layers (src/rom/layers.py) checks
the source as written; this checks what runs: LayerMachine notes every access to such a register
and the routine responsible for it, the innermost one on the call stack that is no access helper
(cr_get, sr_set, reg_table and the like take the register from their caller).

The call stack: near calls leave no frame pointer, so the stack is scanned upward from SP for return
addresses, words that point just past a near call (E8h) in the image whose target starts the
routine of the frame inside it, or is an entry point that jumps or falls straight into it, at most
ENTRY_SPAN bytes before (cr_mod and sr_mod jump into reg_mod; enters). The walk ends at the first
routine that is no access helper, so it only needs the helpers' frames, and no helper is called
indirectly. A pushed value that passes as a return address would shift the blame to a caller; the
strict target makes it rare (a helper's saved DX of 2020h, a return address in planar_scroll_fill,
passed two looser tests). A negative control: SET_CR 0x6A in AH=0Bh fails rom.image.layers.
"""
from __future__ import annotations

import bisect
import os
import sys
from typing import Any

from unicorn.x86_const import UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS
from testkit import Recorder

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'src', 'rom'))
import layers  # noqa: E402

# the access helpers: they take the register from their caller, so the caller is responsible
HELPERS = {'crtc_port', 'cr_get', 'cr_set', 'cr_mod', 'sr_get', 'sr_set', 'sr_mod', 'reg_get', 'reg_set',
           'reg_mod', 'gr_get', 'gr_set', 'reg_table', 'gr_table', 'load_regs', 'regs_save',
           'crtc_write_pair', 'port_words'}
STACK_SCAN = 0x200                              # bytes of stack scanned above SP
ENTRY_SPAN = 0x40                               # an entry point may lie this far before its body (cr_mod, reg_mod)


class Symbols:
    """The labels of one build (build.py --symbols) and the files and layers of their source."""

    def __init__(self, path: str) -> None:
        rows = sorted((int(a, 16), name) for a, name in (line.split() for line in open(path)))
        self.addr = [a for a, _ in rows]
        self.name = [n for _, n in rows]
        self.starts = set(self.addr)
        src = layers.sources()
        self.file = layers.labels(src)
        self.layer = {p: layers.layer_of(lines) or '' for p, lines in src.items()}

    def label_at(self, off: int) -> str:
        i = bisect.bisect_right(self.addr, off) - 1
        return self.name[i] if i >= 0 else ''

    def start_of(self, label: str) -> int:
        return self.addr[self.name.index(label)]


def extension(port: int, size: int, val: int, r: dict[str, Any], out: bool) -> str | None:
    """The extension register or port an IN or OUT touches, else None."""
    if port in (0x3D4, 0x3B4, 0x3C4) and out and size == 2:
        idx, kind = val & 0xFF, 'SR' if port == 0x3C4 else 'CR'
    elif port in (0x3D5, 0x3B5):
        idx, kind = r['ci'], 'CR'
    elif port == 0x3C5:
        idx, kind = r['si'], 'SR'
    elif port in (0x46E8, 0x102) or (port & 0x3FF == 0x2E8 and port >= 0x42E8):
        return '%04Xh' % port
    else:
        return None
    if (kind == 'CR' and idx >= 0x2D) or (kind == 'SR' and idx >= 0x08):
        return '%s%02X' % (kind, idx)
    return None


class LayerMachine(Recorder):
    """A Recorder that notes, for each extension register touched, the routine responsible and its
    file: touched[(register, routine)] = file."""

    def __init__(self, rom: bytes, sym: Symbols) -> None:
        self.sym = sym
        self.touched: dict[tuple[str, str], str] = {}
        super().__init__(rom)

    def frames(self) -> list[int]:
        """The ROM offsets of the code running now and of the return addresses on the stack."""
        mu = self.mu
        if mu.reg_read(UC_X86_REG_CS) != 0xC000:
            return []
        out = [mu.reg_read(UC_X86_REG_IP)]
        base = mu.reg_read(UC_X86_REG_SS) * 16 + mu.reg_read(UC_X86_REG_SP)
        stack = self.mem(base, STACK_SCAN)
        rom = self.rom
        for k in range(0, len(stack) - 1, 2):
            w = stack[k] | stack[k + 1] << 8
            if not 5 <= w < len(rom) or rom[w - 3] != 0xE8:
                continue
            target = (w + (rom[w - 2] | rom[w - 1] << 8)) & 0xFFFF
            if self.enters(target, self.sym.start_of(self.sym.label_at(out[-1]))):
                out.append(w)
        return out

    def enters(self, target: int, body: int) -> bool:
        """A call to target runs the routine at body: target is body, or an entry point that jumps
        into it (JMP rel16 or rel8) or falls through into it, at most ENTRY_SPAN bytes before."""
        if target == body:
            return True
        if target not in self.sym.starts or not body - ENTRY_SPAN <= target < body:
            return False
        end = min(a for a in self.sym.addr if a > target)
        if end == body:
            return True                         # falls through (or ends) into the body
        rom = self.rom
        for k in range(target, end - 1):
            if rom[k] == 0xE9 and k + 3 <= end and (k + 3 + (rom[k + 1] | rom[k + 2] << 8)) & 0xFFFF == body:
                return True
            if rom[k] == 0xEB and (k + 2 + (rom[k + 1] ^ 0x80) - 0x80) == body:
                return True
        return False

    def note(self, what: str) -> None:
        for off in self.frames():
            label = self.sym.label_at(off)
            if label not in HELPERS:
                self.touched.setdefault((what, label), self.sym.file.get(label, '?'))
                return

    def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        what = extension(port, size, val, self.r, True)
        if what:
            self.note(what)
        super()._out(uc, port, size, val, ud)

    def _in(self, uc: Any, port: int, size: int, ud: Any) -> int:
        what = extension(port, size, 0, self.r, False)
        if what:
            self.note(what)
        return super()._in(uc, port, size, ud)

    def generic(self) -> list[str]:
        """The touches whose routine is in a generic file: 'file routine: registers'."""
        by: dict[tuple[str, str], list[str]] = {}
        for (what, label), path in self.touched.items():
            if self.sym.layer.get(path) == layers.GENERIC:
                by.setdefault((path, label), []).append(what)
        return ['%s %s: %s' % (p, l, ', '.join(sorted(set(w)))) for (p, l), w in sorted(by.items())]
