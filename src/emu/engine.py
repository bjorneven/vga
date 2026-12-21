"""engine.py - the Trio64 graphics engine of the emulator (vgaemu.py): the parts a ROM uses to clear
video memory, scroll and draw characters (issue #71).

Sources: T32/64 = the S3 Trio32/Trio64 data book. Sections 13.2 (bitmap access through the engine,
the two mix registers), 13.3.3.3 (rectangle fill), 13.3.3.5 (image transfer across the plane),
13.3.3.6 (BitBLT through the plane) and section 18 (the enhanced command registers): CUR_X 86E8h,
CUR_Y 82E8h, DESTX 8EE8h, DESTY 8AE8h, MAJ_AXIS_PCNT 96E8h, CMD and GP_STAT 9AE8h, PIX_TRANS E2E8h,
BKGD_COLOR A2E8h, FRGD_COLOR A6E8h, WRT_MASK AAE8h, RD_MASK AEE8h, BKGD_MIX B6E8h,
FRGD_MIX BAE8h, BEE8h index 0 (MIN_AXIS_PCNT), 1-4 (the scissors), A (PIX_CNTL), D (MULT_MISC2),
E (MULT_MISC), 42E8h (subsystem control, the reset); CR40 bit 0 (the registers open), CR50 (the
engine's screen width and pixel length), CR31 bit 1 (1024 read as 2048), 4AE8h bits 0 and 2
(T32/64 11.4.2: the engine draws with 4AE8h bit 0 = 1). Chip rules (fact-base/s3/chip-rules.md):
T64-ENG-1 (9AE8h bit 0 always 1), ENG-1 (BEE8h D and E undefined at power-on on the V+ family),
ENG-3 (the busy flag, 9AE8h bit 9), ENG-5 (bit 10, all FIFO slots empty).

What is modelled
  - The registers above, written as words (OUT DX, AX) while CR40 bit 0 = 1; with CR40 bit 0 = 0 a
    write is dropped and 9AE8h reads FFFFh, as an undecoded port.
  - CMD 0010b, the rectangle fill (T32/64 13.3.3.3): MAJ_AXIS_PCNT + 1 pixels wide and MIN_AXIS_PCNT +
    1 lines high from CUR_X, CUR_Y, in the directions of CMD bit 5 (+X) and bit 7 (+Y), clipped to the
    scissors, in 8 or 16 bits a pixel (CR50 bits 5-4), FRGD_MIX (PIX_CNTL bits 7-6 = 00b) with the
    foreground or background colour as its source and any of the 16 mix types, through WRT_MASK.
    A pixel (x, y) is the byte (y x width + x) x pixel bytes of video memory, the width CR50's, so
    a fill reaches past the first MB by its lines (y up to 4095): at 1024 wide, 1024 lines a MB.
    The destination MB fields, MULT_MISC2 bits 2-0 and MULT_MISC bits 1-0 (T32/64 18), are not
    modelled: on both 2 MB cards, the ECS VI-941B (86C764-P) and the ExpertColor DSP-3364P
    (86C764X) (ENGMB, 25 November 2026, the same lines on both), a fill at 0,0 with either set to 1
    landed at offset 0, not in the 2nd MB, while a fill at y = 1024 with both 0 landed at 100000h
    and one 1024 x 2048 fill cleared both MBs. A fill with either field not 0 is an EngineError.
  - CMD 0010b with bit 4 = 0 (draw off; T32/64 18: the command only moves the current position): a
    rectangle fill that writes no pixel, the second step of the BEE8h index D and E initialisation
    (POST-63, ENG-6). It is checked as a fill but runs with any 4AE8h bit 0, since it draws
    nothing: the command that fixed the Hercules Terminator 64 ran in DOS with 4AE8h = 0000h
    (findings.md POST-63).
  - CMD 0110b, BitBLT through the plane (T32/64 13.3.3.6): the rectangle at CUR_X, CUR_Y copied to
    DESTX, DESTY, MAJ_AXIS_PCNT + 1 by MIN_AXIS_PCNT + 1 pixels, with FRGD_MIX's colour source the
    display memory and any mix type, through WRT_MASK, clipped to the scissors at the destination.
    CMD bit 5 (+X) and bit 7 (+Y) give the direction; for -X or -Y the coordinates are the right or
    bottom edge, as 13.3.3.6 has it for overlapping rectangles. The lines are copied in the order
    the direction gives, so a direction that does not suit an overlap smears the copy as it would on
    the chip (the model copies a line at a time, so within a line it smears only when the source
    and destination share the line and X runs the wrong way, pixel by pixel there).
  - CMD 0010b with bit 8 (wait for CPU data) and bit 1 (across the plane), PIX_CNTL bits 7-6 = 10b:
    colour expansion (T32/64 13.3.3.5). After the command the rectangle takes its bits from PIX_TRANS
    writes, 8 bits a write (CMD bits 10-9 = 00b, a byte OUT to E2E8h) or 16 (01b, a word OUT); a 1
    bit draws with FRGD_MIX, a 0 bit with BKGD_MIX, each with the foreground or background colour
    as its source. Every line starts with a fresh write; the bits past the width are dropped. With
    CMD bit 12 = 1 (byte swap) the low byte of a word comes first, else the high byte (T32/64 18).
    The engine is busy until the last write of the rectangle; a write to another engine register
    before that is an error.
  - GP_STAT: bit 9 (busy) is 1 from a command until the virtual clock has passed its run time;
    stuck = True keeps it 1 for ever and runs no command (a board whose engine hangs, for the
    timeout path). 42E8h bits 15-14 = 10b (reset) ends a command at once.
  - queue_read = True: the first GP_STAT read after each command reads 0000h, the command written
    but not yet started (bits 10-9 = 00b, ENG-5), then as above. Whatever the option, unseen is True
    from a command until a GP_STAT read gives bits 10-9 = 10b (idle, nothing queued; POST-64), and an
    engine register write or a CR40 bit 0 = 0 (vgaemu.py) before that is listed in early.
Card observations and model defaults (no data book gives them)
  - In colour expansion a byte's bit 7 is its leftmost pixel. T32/64 13.3.3.5 does not say which
    bit comes first; a 764 card showed it (ENGXP, 25 November 2026: bit order, byte swap on and off,
    a 12-pixel width over two lines, and BitBLT -Y and -X over an overlap, every pixel as modelled).
  - A command writes video memory at once; only GP_STAT shows the run time: (bytes written) / 128
    PIT counts, at least 4 (1 MB in about 7 ms, within the 5 to 10 ms a MB the plan in issue #72
    estimates for the cards, not measured).
  - While busy, GP_STAT reads every FIFO status bit 1 (no free slot promised) and bit 10 0; idle it
    reads 0400h (all FIFO slots empty). At most 8 register writes may follow a command while it is
    busy (the Trio32's 8 FIFO slots, the smallest of the family); more is an error.
  - The power-on values: MULT_MISC2 D000h and MULT_MISC E000h on the Trio32/Trio64 (T32/64 18);
    every other register, and those two on the Trio64V+ family (ENG-1), unset until written.
  - The reads (VGAREGSW /E, issue #342), as the Hercules Terminator 64 (86C765) read them under the
    Windows 98 driver, idle (9 December 2026, ten snapshots): SUBSYS_STAT (42E8h) reads 0470h, no
    interrupt status (the model raises none). RD_REG_DT (BEE8h) gives the register READ_SEL selects
    with its index in bits 15-12 (BEE8h index 1 read 1000h, E E000h, D D000h on the card), 0000h for
    one never written. READ_SEL 7, which the data books name 9AE8h, gave the last command written
    (00B3h, 00F3h, 13B3h with bits 15-13 cleared), not GP_STAT (0400h at the same time); READ_SEL 8
    and 9 (42E8h, 46E8h) read 0000h.
Not modelled, an EngineError when used (strict, the default; Machine.engine_strict = False records it
in skipped and drops the command): a byte or doubleword
access but a PIX_TRANS byte in an 8-bit transfer, a read of any engine port but 9AE8h, 42E8h and BEE8h, the ports
92E8h, 9EE8h, B2E8h, E2EAh, a PIX_TRANS write with no transfer waiting, every command but the three
above, CMD bit 0 = 0 (T64-ENG-1), bit 3 (radial), bit 8 without bit 1 (an image through the plane) or
bit 1 without bit 8, draw off (CMD bit 4 = 0) but in a fill, 32-bit transfers (CMD bits 10-9 = 1xb),
a command that draws with 4AE8h bit 0 = 0, any with bit 2 = 1, 32 bits a pixel, a PIX_CNTL or a colour source other than the ones above (CPU data as a
colour, display memory in a fill, a colour in a BitBLT, BitBLT across the plane), the colour
compare, external clipping, 32-bit registers (MULT_MISC bits 8, 5, 9), a register used while unset,
a pixel outside video memory, and memory-mapped I/O.
"""
from __future__ import annotations

from typing import Any


class EngineError(RuntimeError):
    """A ROM used the graphics engine in a way the model does not cover (see the module docstring)."""


# the word registers by port (T32/64 18)
REGS = {0x82E8: 'cur_y', 0x86E8: 'cur_x', 0x8AE8: 'desty', 0x8EE8: 'destx', 0x96E8: 'maj',
        0xA2E8: 'bkgd_color', 0xA6E8: 'frgd_color', 0xAAE8: 'wrt_mask', 0xAEE8: 'rd_mask',
        0xB6E8: 'bkgd_mix', 0xBAE8: 'frgd_mix'}
UNMODELLED = {0x92E8: 'ERR_TERM', 0x9EE8: 'SHORT_STROKE', 0xB2E8: 'COLOR_CMP', 0xE2EA: 'PIX_TRANS'}
PIX_TRANS = 0xE2E8
SUBSYS_CTRL = 0x42E8
CMD = 0x9AE8
BEE8 = 0xBEE8
PORTS = frozenset(REGS) | frozenset(UNMODELLED) | {SUBSYS_CTRL, CMD, BEE8, PIX_TRANS}
# the engine's screen width by CR50 bit 0, bits 7-6 (T32/64 CR50; 101b and 111b are reserved)
WIDTHS = {0: 1024, 1: 640, 2: 800, 3: 1280, 4: 1152, 6: 1600}
FIFO_SLOTS = 8                     # the Trio32's FIFO, the smallest of the family (T32/64 9AE8h)
BYTES_PER_COUNT = 128              # the model's engine speed (module docstring)


def mix(kind: int, cur: int, new: int, m: int) -> int:
    """The mix type kind (FRGD_MIX bits 3-0, T32/64 18) of the current and new colour, m the pixel's
    bits."""
    return (~cur & m, 0, m, cur, ~new & m, cur ^ new, ~(cur ^ new) & m, new,
            (~cur | ~new) & m, (cur | ~new) & m, (~cur | new) & m, cur | new,
            cur & new, ~cur & new, cur & ~new & m, ~cur & ~new & m)[kind]


class Engine:
    """The engine's registers and state; Machine (vgaemu.py) passes it the port accesses."""

    def __init__(self, chip: str) -> None:
        self.regs: dict[str, int] = {}
        self.bee8: dict[int, int] = {}          # BEE8h index -> bits 11-0
        if chip in ('trio64', 'trio32'):
            self.bee8 = {0xD: 0x000, 0xE: 0x000}
        self.busy_until = 0                     # the virtual clock (Machine.t) the last command ends at
        self.stuck = False                      # never idle, runs no command (module docstring)
        self.queued = 0                         # register writes since the busy command started
        self.queue_read = False                 # the first GP_STAT read after a command reads 0000h
        self.first_read = False                 # that read is still to come
        self.unseen = False                     # a command not yet read idle with nothing queued
        self.early: list[str] = []              # what came before that read (module docstring)
        self.last_cmd = 0                       # the last word written to CMD (9AE8h), for READ_SEL 7
        self.done: list[tuple[str, int]] = []   # the commands run: (name, bytes written)
        self.xfer: dict[str, Any] | None = None   # the colour expansion waiting for PIX_TRANS data
        self.skipped: list[str] = []            # what Machine.engine_strict = False let pass

    def busy(self, t: int) -> bool:
        return self.stuck or self.xfer is not None or t < self.busy_until

    def read(self, m: Any, port: int, size: int) -> int:
        """IN from an engine port while CR40 bit 0 = 1: GP_STAT, SUBSYS_STAT and RD_REG_DT (BEE8h)."""
        if port not in (CMD, SUBSYS_CTRL, BEE8) or size != 2:
            self.fail(m, 'read of %04Xh (%d bytes): not modelled' % (port, size))
            return 0xFFFF
        if port == SUBSYS_CTRL:
            return 0x0470                       # SUBSYS_STAT as the card reads it (module docstring)
        if port == BEE8:
            return self.read_reg(m)
        return self.gp_stat(m)

    def gp_stat(self, m: Any) -> int:
        if self.first_read:
            self.first_read = False
            return 0x0000                       # written, not started (ENG-5)
        if self.busy(m.t):
            return 0xFAFF                       # busy, FIFO status all 1 (module docstring)
        self.queued = 0
        self.unseen = False
        return 0x0400                           # idle, all FIFO slots empty

    def read_reg(self, m: Any) -> int:
        """A read of RD_REG_DT: the register READ_SEL (BEE8h index F bits 3-0) selects, then READ_SEL
        moves on by one (T32/64 and V+ RD_REG_DT, READ_SEL)."""
        sel = self.bee8.get(0xF, 0) & 0xF
        self.bee8[0xF] = (sel + 1) & 0xF
        if sel == 7:
            return self.last_cmd & 0x1FFF       # the last CMD written, bits 15-13 forced to 0
        if sel in (8, 9):
            return 0x0000                       # 42E8h, 46E8h (module docstring)
        if sel > 10:
            self.fail(m, 'RD_REG_DT with READ_SEL %X: no register' % sel)
            return 0xFFFF
        i = (0, 1, 2, 3, 4, 0xA, 0xE, 0, 0, 0, 0xD)[sel]
        return i << 12 | self.bee8[i] if i in self.bee8 else 0x0000

    def write(self, m: Any, port: int, size: int, val: int) -> None:
        """OUT to an engine port while CR40 bit 0 = 1."""
        if port == PIX_TRANS:
            self.pix_trans(m, size, val)
            return
        if self.xfer is not None and port != SUBSYS_CTRL:
            self.fail(m, 'a write to %04Xh while a colour expansion waits for PIX_TRANS data' % port)
            return
        if size != 2:
            self.fail(m, 'a %d-byte write to %04Xh: only word writes are modelled' % (size, port))
            return
        if port in UNMODELLED:
            self.fail(m, '%s (%04Xh) is not modelled' % (UNMODELLED[port], port))
            return
        if port == SUBSYS_CTRL:
            if val & 0xC000 == 0x8000:          # bits 15-14 = 10b: reset the engine
                self.busy_until = m.t
                self.stuck = False
                self.xfer = None
                self.unseen = self.first_read = False
            return
        if self.unseen:
            self.early.append('a write to %04Xh' % port)
        if self.busy(m.t):
            self.queued += 1
            if self.queued > FIFO_SLOTS:
                self.fail(m, 'write %d to the engine while it is busy: more than its %d FIFO slots'
                          % (self.queued, FIFO_SLOTS))
        else:
            self.queued = 0
        if port == BEE8:
            self.bee8[val >> 12] = val & 0xFFF
        elif port == CMD:
            self.last_cmd = val
            self.unseen = True
            self.first_read = self.queue_read
            self.command(m, val)
        else:
            self.regs[REGS[port]] = val

    def fail(self, m: Any, what: str) -> None:
        if m.engine_strict:
            raise EngineError('graphics engine: ' + what)
        self.skipped.append(what)

    def reg(self, name: str) -> int:
        """A word register a command uses; EngineError while it is unset."""
        if name not in self.regs:
            raise EngineError('graphics engine: %s used before it was written' % name)
        return self.regs[name]

    def index(self, i: int) -> int:
        """BEE8h index i; EngineError while it is unset (ENG-1 on the V+ family)."""
        if i not in self.bee8:
            raise EngineError('graphics engine: BEE8h index %X used before it was written' % i)
        return self.bee8[i]

    def command(self, m: Any, cmd: int) -> None:
        """A write of CMD (9AE8h)."""
        try:
            kind = self.check(m, cmd)
        except EngineError as e:
            if m.engine_strict:
                raise
            self.skipped.append(str(e))
            return
        if self.stuck:
            return
        if kind == 'colour expansion':
            self.expand_start(m, cmd)
            return
        if not cmd & 0x10:
            n = 0                               # draw off: no pixel written
        elif kind == 'rectangle fill':
            n = self.rect_fill(m, cmd)
        else:
            n = self.bitblt(m, cmd)
        self.done.append((kind, n))
        self.busy_until = m.t + max(4, n // BYTES_PER_COUNT)

    def check(self, m: Any, cmd: int) -> str:
        """The command's name; EngineError for a command or a register state the model does not cover."""
        kind = (cmd >> 13) | ((cmd >> 8) & 8)
        why = []
        name = {2: 'rectangle fill', 6: 'BitBLT'}.get(kind)
        if name is None:
            why.append('command type %Xh (only 2h, the rectangle fill, and 6h, BitBLT)' % kind)
        if not cmd & 1:
            why.append('CMD bit 0 = 0 (T64-ENG-1: always 1)')
        if cmd & 0x0008:
            why.append('CMD bit 3 (radial)')
        if cmd & 0x0102 == 0x0102 and kind == 2:
            name = 'colour expansion'
            if cmd & 0x0400:
                why.append('CMD bits 10-9 = %d: only 8 or 16-bit transfers' % ((cmd >> 9) & 3))
        elif cmd & 0x0102:
            why.append('CMD bits 8, 1 = %d, %d (CPU data across the plane takes both; only a fill)'
                       % ((cmd >> 8) & 1, (cmd >> 1) & 1))
        if not cmd & 0x10 and name != 'rectangle fill':
            why.append('CMD bit 4 = 0 (draw off): only in a rectangle fill')
        if cmd & 0x10 and not m.advfunc & 1 or m.advfunc & 4:
            why.append('4AE8h = %04Xh: the engine draws with bit 0 = 1, bit 2 (4 bits a pixel) is '
                       'not modelled' % m.advfunc)
        if self.pixel_bytes(m) == 4:
            why.append('32 bits a pixel (CR50 bits 5-4 = 11b)')
        why += self.check_sources(name)
        if self.index(0xE) & 0x320:
            why.append('MULT_MISC = %03Xh: colour compare, external clipping or 32-bit registers'
                       % self.index(0xE))
        if m.r['crtc'].get(0x53, 0) & 0x10 or m.advfunc & 0x20:
            why.append('memory-mapped I/O on (CR53 bit 4, 4AE8h bit 5)')
        if why:
            raise EngineError('graphics engine: command %04Xh: %s' % (cmd, '; '.join(why)))
        assert name is not None
        return name

    def check_sources(self, name: str | None) -> list[str]:
        """What PIX_CNTL and the mix registers' colour sources must be for the command (module
        docstring): the reasons they are not, empty when they are."""
        pix, fsrc = self.index(0xA) >> 6, (self.reg('frgd_mix') >> 5) & 3
        if name == 'colour expansion':
            bsrc = (self.reg('bkgd_mix') >> 5) & 3
            if pix != 2 or fsrc > 1 or bsrc > 1:
                return ['colour expansion with PIX_CNTL bits 7-6 = %d, FRGD_MIX source %d, BKGD_MIX '
                        'source %d (only 2, and a colour register as each source)' % (pix, fsrc, bsrc)]
            return []
        if pix:
            return ['PIX_CNTL bits 7-6 = %d (only 0, FRGD_MIX always)' % pix]
        if name == 'BitBLT' and fsrc != 3:
            return ['BitBLT with FRGD_MIX colour source %d (only 3, display memory)' % fsrc]
        if name == 'rectangle fill' and fsrc > 1:
            return ['FRGD_MIX colour source %d (only the background or foreground colour)' % fsrc]
        return []

    def pixel_bytes(self, m: Any) -> int:
        """Bytes a pixel, from CR50 bits 5-4 (T32/64 CR50; 10b is reserved)."""
        lng = (m.r['crtc'].get(0x50, 0) >> 4) & 3
        if lng == 2:
            raise EngineError('graphics engine: CR50 bits 5-4 = 10b (reserved)')
        return (1, 2, 0, 4)[lng]

    def width(self, m: Any) -> int:
        """The engine's screen width in pixels (CR50 bit 0, bits 7-6; CR31 bit 1 doubles 1024)."""
        cr50 = m.r['crtc'].get(0x50, 0)
        code = ((cr50 & 1) << 2) | (cr50 >> 6)
        if code not in WIDTHS:
            raise EngineError('graphics engine: CR50 width code %d (reserved)' % code)
        if code == 0 and m.r['crtc'].get(0x31, 0) & 2:
            return 2048
        return WIDTHS[code]

    def dest_base(self) -> int:
        """The destination MB fields, MULT_MISC2 bits 2-0 and MULT_MISC bits 1-0: 0, else an EngineError
        (the card ignored them, module docstring)."""
        if self.index(0xD) & 7 or self.index(0xE) & 3:
            raise EngineError('graphics engine: destination MB field set (MULT_MISC2 %03Xh, MULT_MISC '
                              '%03Xh): ignored on the card (ENGMB), not modelled'
                              % (self.index(0xD), self.index(0xE)))
        return 0

    def rect(self, cmd: int, x0: int, y0: int) -> tuple[range, range]:
        """The rectangle's columns and lines from x0, y0 (the left or right, top or bottom edge as CMD
        bits 5 and 7 say), MAJ_AXIS_PCNT + 1 wide and MIN_AXIS_PCNT + 1 high, in drawing order."""
        nx, ny = (self.reg('maj') & 0xFFF) + 1, (self.index(0) & 0xFFF) + 1
        xs = range(x0, x0 + nx) if cmd & 0x20 else range(x0, x0 - nx, -1)
        ys = range(y0, y0 + ny) if cmd & 0x80 else range(y0, y0 - ny, -1)
        return xs, ys

    def address(self, m: Any, x: int, y: int, n: int = 1) -> int:
        """The byte of pixel x, y in video memory (n pixels from there must fit); EngineError outside."""
        pb, w = self.pixel_bytes(m), self.width(m)
        a = (self.dest_base() << 20) + (y * w + x) * pb
        if x < 0 or y < 0 or a + n * pb > len(m.vram):
            raise EngineError('graphics engine: pixel %d, %d (%d of them) outside video memory' % (x, y, n))
        return a

    def clip(self, xs: range, ys: range) -> tuple[int, int, list[int]]:
        """The scissors applied: the leftmost and rightmost column drawn and the lines drawn, in order."""
        t, l, b, r = (self.index(i) for i in (1, 2, 3, 4))
        lo, hi = min(xs[0], xs[-1]), max(xs[0], xs[-1])
        return max(lo, l), min(hi, r), [y for y in ys if t <= y <= b]

    def rect_fill(self, m: Any, cmd: int) -> int:
        """Run a rectangle fill (T32/64 13.3.3.3) into m.vram; returns the bytes written."""
        pb = self.pixel_bytes(m)
        xs, ys = self.rect(cmd, self.reg('cur_x') & 0xFFF, self.reg('cur_y') & 0xFFF)
        left, right, rows = self.clip(xs, ys)
        if left > right or not rows:
            return 0
        fmix = self.reg('frgd_mix')
        colour = self.reg('frgd_color' if fmix & 0x20 else 'bkgd_color')
        pmask = (1 << (8 * pb)) - 1
        wmask = self.reg('wrt_mask') & pmask
        n = right - left + 1
        addrs = [self.address(m, left, y, n) for y in rows]
        m.sync()                                # the CPU's writes to a packed window first
        vram = m.vram
        for a in addrs:
            vram[a:a + n * pb] = self.row(vram[a:a + n * pb], fmix & 0xF, colour & pmask, wmask, pb)
        m.reload_window()
        return n * pb * len(rows)

    def bitblt(self, m: Any, cmd: int) -> int:
        """Run a BitBLT through the plane (T32/64 13.3.3.6); returns the bytes written."""
        pb = self.pixel_bytes(m)
        sx, sy = self.reg('cur_x') & 0xFFF, self.reg('cur_y') & 0xFFF
        dx, dy = self.reg('destx') & 0xFFF, self.reg('desty') & 0xFFF
        xs, ys = self.rect(cmd, dx, dy)
        left, right, rows = self.clip(xs, ys)
        if left > right or not rows:
            return 0
        n, ox, oy = right - left + 1, sx - dx, sy - dy
        kind = self.reg('frgd_mix') & 0xF
        pmask = (1 << (8 * pb)) - 1
        wmask = self.reg('wrt_mask') & pmask
        m.sync()
        vram = m.vram
        for y in rows:
            src, dst = self.address(m, left + ox, y + oy, n), self.address(m, left, y, n)
            if oy == 0 and abs(ox) < n and (ox > 0) != bool(cmd & 0x20):
                order = range(n) if cmd & 0x20 else range(n - 1, -1, -1)
                for i in order:                 # same line, X the wrong way: pixel by pixel (smears)
                    s_, d_ = src + i * pb, dst + i * pb
                    vram[d_:d_ + pb] = self.blend(vram[d_:d_ + pb], vram[s_:s_ + pb], kind, wmask, pb)
                continue
            vram[dst:dst + n * pb] = self.blend(vram[dst:dst + n * pb], bytes(vram[src:src + n * pb]),
                                                kind, wmask, pb)
        m.reload_window()
        return n * pb * len(rows)

    @staticmethod
    def blend(old: bytes | bytearray, new: bytes | bytearray, kind: int, wmask: int, pb: int) -> bytes:
        """Pixels of new mixed into old (mix type kind) through the write mask."""
        pmask = (1 << (8 * pb)) - 1
        if kind == 7 and wmask == pmask:
            return bytes(new)
        out = bytearray(len(old))
        for i in range(0, len(old), pb):
            cur, src = int.from_bytes(old[i:i + pb], 'little'), int.from_bytes(new[i:i + pb], 'little')
            v = (cur & ~wmask) | (mix(kind, cur, src, pmask) & wmask)
            out[i:i + pb] = v.to_bytes(pb, 'little')
        return bytes(out)

    def expand_start(self, m: Any, cmd: int) -> None:
        """A colour expansion command (T32/64 13.3.3.5): the rectangle waits for PIX_TRANS data."""
        pb = self.pixel_bytes(m)
        xs, ys = self.rect(cmd, self.reg('cur_x') & 0xFFF, self.reg('cur_y') & 0xFFF)
        pmask = (1 << (8 * pb)) - 1
        fmix, bmix = self.reg('frgd_mix'), self.reg('bkgd_mix')
        self.xfer = dict(xs=xs, ys=ys, line=0, col=0, bits=16 if cmd & 0x0200 else 8,
                         swap=bool(cmd & 0x1000), pb=pb, pmask=pmask, wmask=self.reg('wrt_mask') & pmask,
                         clip=self.clip(xs, ys), written=0,
                         mixes=[(bmix & 0xF, self.reg('frgd_color' if bmix & 0x20 else 'bkgd_color') & pmask),
                                (fmix & 0xF, self.reg('frgd_color' if fmix & 0x20 else 'bkgd_color') & pmask)])
        m.sync()

    def pix_trans(self, m: Any, size: int, val: int) -> None:
        """A PIX_TRANS (E2E8h) write: the next bits of the waiting colour expansion."""
        x = self.xfer
        if x is None:
            self.fail(m, 'a PIX_TRANS write with no colour expansion waiting for data')
            return
        if size * 8 != x['bits']:
            self.fail(m, 'a %d-byte PIX_TRANS write in a %d-bit transfer' % (size, x['bits']))
            return
        data = val.to_bytes(size, 'little')
        if size == 2 and not x['swap']:
            data = data[::-1]                   # byte swap off: the high byte first (T32/64 18)
        bits = [(b >> (7 - i)) & 1 for b in data for i in range(8)]
        xs, ys = x['xs'], x['ys']
        y = ys[x['line']]
        for bit in bits[:len(xs) - x['col']]:
            self.expand_pixel(m, xs[x['col']], y, x, bit)
            x['col'] += 1
        if x['col'] >= len(xs):                 # the line is done: the rest of the write is dropped
            x['col'] = 0
            x['line'] += 1
            if x['line'] >= len(ys):
                self.xfer = None
                self.done.append(('colour expansion', x['written']))
                self.busy_until = m.t + max(4, x['written'] // BYTES_PER_COUNT)

    def expand_pixel(self, m: Any, px: int, py: int, x: dict[str, Any], bit: int) -> None:
        """One pixel of a colour expansion: FRGD_MIX for a 1 bit, BKGD_MIX for a 0, inside the scissors."""
        left, right, rows = x['clip']
        if not left <= px <= right or py not in rows:
            return
        pb = x['pb']
        a = self.address(m, px, py)
        kind, colour = x['mixes'][bit]
        cur = int.from_bytes(m.vram[a:a + pb], 'little')
        v = (cur & ~x['wmask']) | (mix(kind, cur, colour, x['pmask']) & x['wmask'])
        m.vram[a:a + pb] = v.to_bytes(pb, 'little')
        m.window_byte(a, m.vram[a:a + pb])
        x['written'] += pb

    @staticmethod
    def row(old: bytearray, kind: int, colour: int, wmask: int, pb: int) -> bytes:
        """One line of a fill: every pixel of old mixed with colour through the write mask."""
        pmask = (1 << (8 * pb)) - 1
        if wmask == pmask and kind in (1, 2, 4, 7):     # the new pixel does not depend on the old one
            v = mix(kind, 0, colour, pmask)
            return v.to_bytes(pb, 'little') * (len(old) // pb)
        out = bytearray(len(old))
        for i in range(0, len(old), pb):
            cur = int.from_bytes(old[i:i + pb], 'little')
            v = (cur & ~wmask) | (mix(kind, cur, colour, pmask) & wmask)
            out[i:i + pb] = v.to_bytes(pb, 'little')
        return bytes(out)
