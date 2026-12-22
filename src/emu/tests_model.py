"""tests_model.py - model: the emulator model itself.

Checks of vgaemu.py and engine.py: what the model does, so that the other tests can
trust it. No ROM behaviour is judged here.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  model.engine
      (emulator only) the graphics engine model (engine.py), driven through OUT/IN as a ROM
      would: one rectangle fill of all lines clears every MB of video memory and the
      packed window shows it, GP_STAT busy then idle, scissors, the -X/-Y directions, XOR
      through the write mask, 16 bits a pixel, CR40 bit 0 closing the ports, a stuck engine
      and its reset, a fill with draw off (no pixel, with 4AE8h bit 0 = 1 or 0; POST-63),
      and an EngineError for what the model does not cover; BitBLT in
      the four directions over overlapping rectangles (a direction against the overlap
      smears, as on the chip), with XOR through the write mask; colour expansion through
      PIX_TRANS in 8 and 16-bit transfers, byte swap on and off, a transparent background,
      the scissors, GP_STAT busy until the last write, and the errors around a transfer
  model.clock_select_2
      (emulator only) clock select 2 (MISC bits 3-2 = 10b) has no defined clock source:
      frame() returns all None (VALIDATE's predict answers AX=0 "unknown" there) and the
      retrace bit of 3DAh never asserts; with mode 03h's clock select it does
  model.a0000_window
      (emulator only) the A0000h window follows GR06 bits 3-2: off in mode 03h (a CPU
      read gives FFh after a write, as on the card), on in mode 13h
  model.planar_memory
      (emulator only, no ROM or S3 registers) independent VGA planar read/write modes,
      map mask, address wrap, fitted memory limit, rotation, logical function and latches
  model.vga_registers
      (emulator only, no ROM or S3 registers) colour/mono port selection, CR11
      protection, standard indexed ports, attribute flip-flop and DAC index wrap
  model.dos_exe
      the emulated DOS runs an MZ program built with nasm: relocation, memory blocks
      (62h/4Ah/48h), and an INT 21h hook that turns the program's own AH=4Ch into AH=31h
  model.sr8_readback
      (emulator only, Trio64 model) T64-REG-1/#455: SR8 bits 7-4 are reserved and read
      0000b whatever was written (F6h written reads 06h); bits 3-0, the lock key, read
      back as written
  model.sr8_lock
      (emulator only, every chip model) REG-4: a write to SR9+ while SR8 does not hold
      the unlock key xxxx0110b is dropped, the Trio64V2 included (CLK-3; the V2 book
      does not redefine SR8); bits 3-0 of SR8 are the key, bits 7-4 don't-care
"""
from __future__ import annotations
import os, struct, subprocess, tempfile

from unicorn.x86_const import UC_X86_REG_AX, UC_X86_REG_CS, UC_X86_REG_EDI, UC_X86_REG_EFLAGS
from vgaemu import Engine, EngineError, Machine
from vgaplanar import decode_planar, read_planar, write_planar
from vgaregs import advance_dac, crtc_write_protected, port_selected, read_register, seq_read, write_register
from typing import Any
from testkit import Ctx, Skip, TestFn, check, need_nasm


def engine_io(m: Machine, writes: list[tuple[int, int]], reads: int = 0) -> list[int]:
    """Run OUT DX, AX for each (port, word) through the CPU, then IN AX, DX from 9AE8h reads times;
    returns the words read. CRTC writes are (3D4h, index | value << 8)."""
    code = b''
    for port, val in writes:
        code += b'\xBA' + struct.pack('<H', port) + b'\xB8' + struct.pack('<H', val) + b'\xEF'
    code += b'\xBA\xE8\x9A' + b'\xED\xAB' * reads + b'\xF4'     # IN AX, DX; STOSW to 0000:7F00
    m.mu.mem_write(0x7E00 - len(code), code)
    m.mu.ctl_remove_cache(0x7E00 - len(code), 0x7E00)  # Unicorn would run the last code translated there
    m.mu.reg_write(UC_X86_REG_EDI, 0x7F00)
    m.mu.mem_write(0x400 * 0 + 0x7F00, b'\0' * 2 * reads)
    m._start(0, 0x7E00 - len(code), 0x7E00 - 1, 100000)
    return list(struct.unpack('<%dH' % reads, m.mu.mem_read(0x7F00, 2 * reads)))


def engine_setup(mix: int = 0x0027, colour: int = 0, wmask: int = 0xFFFF) -> list[tuple[int, int]]:
    """The register writes a fill needs (as ENGPOC's eng_common): scissors 0-4095, PIX_CNTL 0,
    MULT_MISC 0, the masks, FRGD_MIX and FRGD_COLOR."""
    return [(0xBEE8, 0x1000), (0xBEE8, 0x2000), (0xBEE8, 0x3FFF), (0xBEE8, 0x4FFF), (0xBEE8, 0xA000),
            (0xBEE8, 0xE000), (0xAAE8, wmask), (0xAEE8, 0xFFFF), (0xBAE8, mix), (0xA6E8, colour)]


def engine_rect(x: int, y: int, w: int, h: int, cmd: int = 0x40B1) -> list[tuple[int, int]]:
    """A rectangle fill at x, y, w x h pixels (T32/64 13.3.3.3)."""
    return [(0x86E8, x), (0x82E8, y), (0x96E8, w - 1), (0xBEE8, h - 1), (0x9AE8, cmd)]


def engine_clear_all(m: Machine) -> None:
    """A5h in all of video memory, then one fill 1024 wide (CR50 = 00h) of all its lines, 1024 a MB,
    as on the card (engine.py, ENGMB): all zero, the packed window too; GP_STAT busy right after the
    command, idle later. A fill with MULT_MISC2's destination MB set is an EngineError."""
    m.sync()
    m.vram[:] = b'\xA5' * len(m.vram)
    m.reload_window()
    engine_io(m, [(0x3D4, 0x0050)] + engine_setup())
    st = engine_io(m, engine_rect(0, 0, 1024, 1024 * Machine.vram), reads=1)
    check(st[0] & 0x0200, 'GP_STAT %04Xh right after the fill: not busy' % st[0])
    for _ in range(Machine.vram):
        st = engine_io(m, [], reads=5000)
    check(st[-1] == 0x0400, 'GP_STAT %04Xh %d reads after the fill: not idle' % (st[-1], 5000 * Machine.vram))
    nz = len(m.vram) - m.vram.count(0)
    check(nz == 0, '%d bytes of video memory not 0 after the fills' % nz)
    check(m.mu.mem_read(0xA0000, 0x10000) == b'\0' * 0x10000, 'the window at A0000h still shows A5h')
    try:
        engine_io(m, [(0xBEE8, 0xD001)] + engine_rect(0, 0, 4, 1))
        check(False, 'a fill with MULT_MISC2 = D001h: no EngineError')
    except EngineError:
        pass
    engine_io(m, [(0xBEE8, 0xD000)])


def engine_shapes(m: Machine) -> None:
    """At 640 wide (CR50 = 40h): scissors, the -X -Y direction and XOR through the write mask."""
    w = [(0x3D4, 0x4050)] + engine_setup(colour=0x5A)
    w += [(0xBEE8, 0x1009), (0xBEE8, 0x200A), (0xBEE8, 0x300C), (0xBEE8, 0x4014)]   # t 9 l 10 b 12 r 20
    w += engine_rect(8, 8, 16, 16)
    engine_io(m, w, reads=3000)
    want = bytearray(640 * 30)
    for y in range(9, 13):
        want[y * 640 + 10:y * 640 + 21] = b'\x5A' * 11
    check(m.vram[:640 * 30] == want, 'clipped fill: the scissors 10-20 x 9-12 not as expected')
    # -X -Y (CMD bits 7-5 = 000b) from 100, 50 back to 91, 47; XOR 0Fh through write mask 3Ch
    w = engine_setup(mix=0x0025, colour=0x0F, wmask=0x3C) + engine_rect(100, 50, 10, 4, cmd=0x4011)
    m.sync()
    m.vram[47 * 640 + 91] = 0xFF
    m.reload_window()
    engine_io(m, w, reads=3000)
    got = [m.vram[y * 640 + x] for y in (46, 47, 50, 51) for x in (90, 91, 100, 101)]
    check(got == [0, 0, 0, 0, 0, 0xF3, 0x0C, 0, 0, 0x0C, 0x0C, 0, 0, 0, 0, 0],
          '-X -Y XOR fill: %s' % ' '.join('%02X' % v for v in got))
    engine_io(m, engine_setup() + engine_rect(0, 0, 640, 60), reads=3000)


def engine_16bpp(m: Machine) -> None:
    """CR50 = 50h (640 wide, 2 bytes a pixel): a fill of 1234h at 3, 2."""
    engine_io(m, [(0x3D4, 0x5050)] + engine_setup(colour=0x1234) + engine_rect(3, 2, 2, 1), reads=3000)
    a = (2 * 640 + 3) * 2
    check(m.vram[a - 2:a + 6] == bytes.fromhex('0000341234120000'),
          '16 bpp fill: %s' % m.vram[a - 2:a + 6].hex())
    engine_io(m, [(0x3D4, 0x4050)] + engine_setup() + engine_rect(0, 0, 640, 4), reads=3000)


def engine_stuck(m: Machine) -> None:
    """A stuck engine: busy for ever and no memory written; 42E8h reset makes it idle."""
    engine_io(m, [(0x3D4, 0x0050)] + engine_setup(colour=0xEE))
    m.engine.stuck = True
    st = engine_io(m, engine_rect(0, 0, 4, 1), reads=3000)
    check(all(v & 0x0200 for v in st), 'stuck engine: GP_STAT read idle')
    check(m.vram[:4] == bytes(4), 'stuck engine: the fill wrote memory')
    st = engine_io(m, [(0x42E8, 0x800F), (0x42E8, 0x400F)], reads=1)
    check(st == [0x0400] and not m.engine.stuck, 'after the 42E8h reset: GP_STAT %04Xh' % st[0])


def engine_draw_off(m: Machine) -> None:
    """A rectangle fill with draw off (CMD bit 4 = 0, 40A1h; POST's second step, POST-63) writes no
    pixel, with 4AE8h bit 0 = 1 and with 0 (as POST leaves it), runs as a command and leaves GP_STAT
    idle. A BitBLT with draw off is an EngineError."""
    engine_io(m, [(0x3D4, 0x0050)] + engine_setup(colour=0x77), reads=3000)
    n = len(m.engine.done)
    for adv in (1, 0):
        st = engine_io(m, [(0x4AE8, adv)] + engine_rect(0, 0, 8, 2, cmd=0x40A1), reads=3000)
        check(st[-1] == 0x0400, 'draw off, 4AE8h = %d: GP_STAT %04Xh, not idle' % (adv, st[-1]))
    check(m.vram[:2048] == bytes(2048), 'a fill with draw off wrote video memory')
    check(m.engine.done[n:] == [('rectangle fill', 0)] * 2, 'draw off: %s' % m.engine.done[n:])
    engine_io(m, [(0x4AE8, 1)])
    try:
        engine_io(m, [(0xBAE8, 0x0067), (0x8EE8, 8), (0x8AE8, 0)] + engine_rect(0, 0, 4, 1, cmd=0xC0A1))
        check(False, 'a BitBLT with draw off: no EngineError')
    except EngineError:
        pass


def engine_errors(m: Machine) -> None:
    """CR40 bit 0 = 0 closes the ports (writes dropped, 9AE8h FFFFh); what engine.py does not model
    raises EngineError: CMD bit 0 = 0 (T64-ENG-1), a byte write, a line draw, 4AE8h bit 0 = 0, and on
    the Trio64V+ family a command before BEE8h index D is written (ENG-1)."""
    n = len(m.engine.done)
    engine_io(m, [(0x3D4, 0x2040)])                     # CR40 = 20h: closed
    st = engine_io(m, engine_setup(colour=0x77) + engine_rect(0, 0, 4, 1), reads=1)
    check(st == [0xFFFF] and len(m.engine.done) == n and m.vram[:4] == bytes(4),
          'CR40 bit 0 = 0: GP_STAT %04Xh, %d fills ran' % (st[0], len(m.engine.done) - n))
    engine_io(m, [(0x3D4, 0x2140)])
    bad = [('CMD bit 0 = 0', engine_rect(0, 0, 4, 1, cmd=0x40B0)),
           ('a line draw', engine_rect(0, 0, 4, 1, cmd=0x20B1)),
           ('4AE8h = 0', [(0x4AE8, 0)] + engine_rect(0, 0, 4, 1))]
    for what, w in bad:
        try:
            engine_io(m, engine_setup() + w)
            check(False, '%s: no EngineError' % what)
        except EngineError:
            pass
        engine_io(m, [(0x4AE8, 1)])
    try:
        m.mu.mem_write(0x7D00, b'\xBA\xE8\x9A\xB0\x01\xEE\xF4')       # OUT DX, AL to 9AE8h
        m.mu.ctl_remove_cache(0x7D00, 0x7D07)
        m._start(0, 0x7D00, 0x7D06, 1000)
        check(False, 'a byte write to 9AE8h: no EngineError')
    except EngineError:
        pass
    eng = Engine('vplus')
    eng.regs = dict(m.engine.regs)
    eng.bee8 = {i: v for i, v in m.engine.bee8.items() if i != 0xD}
    try:
        eng.write(m, 0x9AE8, 2, 0x40B1)
        check(False, 'Trio64V+ model: a command with BEE8h index D unset ran (ENG-1)')
    except EngineError:
        pass


def engine_pattern(m: Machine, lines: int, w: int = 640) -> bytearray:
    """The first lines x w bytes of video memory to a pattern of distinct rows; returns a copy."""
    m.sync()
    for y in range(lines):
        m.vram[y * w:(y + 1) * w] = bytes(((x * 7 + y * 13) ^ (y >> 3)) & 0xFF for x in range(w))
    m.reload_window()
    return bytearray(m.vram[:lines * w])


def blt_ref(mem: bytearray, w: int, sx: int, sy: int, dx: int, dy: int, n: int, h: int, cmd: int) -> None:
    """What the chip's BitBLT does to mem (8 bits a pixel, NEW, no clipping), pixel by pixel in the
    order CMD bits 5 and 7 give, from the left/right and top/bottom edges (T32/64 13.3.3.6)."""
    xs = range(n) if cmd & 0x20 else range(0, -n, -1)
    ys = range(h) if cmd & 0x80 else range(0, -h, -1)
    for j in ys:
        for i in xs:
            mem[(dy + j) * w + dx + i] = mem[(sy + j) * w + sx + i]


def engine_bitblt(m: Machine) -> None:
    """BitBLT at 640 wide (CR50 = 40h), 8 bits a pixel, against blt_ref: up 16 lines (+Y), down 16 lines
    from the bottom edge (-Y), right 5 pixels on the same lines from the right edge (-X), and down 16
    lines with +Y, against the overlap, which smears; then XOR through write mask 0Fh."""
    cases = [(0, 16, 0, 0, 640, 100, 0xC0B1), (0, 99, 0, 115, 640, 100, 0xC031),
             (300, 30, 305, 30, 200, 10, 0xC091), (0, 0, 0, 16, 64, 40, 0xC0B1)]
    for sx, sy, dx, dy, n, h, cmd in cases:
        want = engine_pattern(m, 140)
        blt_ref(want, 640, sx, sy, dx, dy, n, h, cmd)
        w = [(0x3D4, 0x4050)] + engine_setup(mix=0x0067) + [(0x8EE8, dx), (0x8AE8, dy)]
        engine_io(m, w + engine_rect(sx, sy, n, h, cmd=cmd), reads=3000)
        bad = [i for i in range(len(want)) if m.vram[i] != want[i]]
        check(not bad, 'BitBLT %d,%d -> %d,%d %dx%d CMD %04Xh: %d bytes differ, the first at line %d'
              % (sx, sy, dx, dy, n, h, cmd, len(bad), bad[0] // 640 if bad else 0))
        check(m.mu.mem_read(0xA0000, 640 * 100) == m.vram[:640 * 100], 'BitBLT: the window not updated')
    old = engine_pattern(m, 20)
    engine_io(m, engine_setup(mix=0x0065, wmask=0x0F) + [(0x8EE8, 0), (0x8AE8, 10)]
              + engine_rect(0, 0, 640, 5, cmd=0xC0B1), reads=3000)
    got = m.vram[10 * 640:15 * 640]
    xor = bytes(d ^ (s & 0x0F) for d, s in zip(old[10 * 640:15 * 640], old[:5 * 640]))
    check(got == xor, 'BitBLT XOR through write mask 0Fh: wrong bytes')
    engine_io(m, engine_setup() + engine_rect(0, 0, 640, 140), reads=3000)


def engine_pix_bytes(m: Machine, data: list[int]) -> None:
    """OUT DX, AL to PIX_TRANS (E2E8h) for each byte, through the CPU."""
    code = b''.join(b'\xBA\xE8\xE2\xB0' + bytes((v,)) + b'\xEE' for v in data) + b'\xF4'
    m.mu.mem_write(0x7D00, code)
    m.mu.ctl_remove_cache(0x7D00, 0x7D00 + len(code))
    m._start(0, 0x7D00, 0x7D00 + len(code) - 1, 10000)


def engine_expand_errors(m: Machine, base: list[tuple[int, int]]) -> None:
    """A register write while a colour expansion waits for data, and PIX_TRANS with nothing waiting."""
    for what, w in (('a register write during the transfer', base + engine_rect(0, 0, 8, 2, cmd=0x41B3)
                     + [(0xA6E8, 1)]), ('PIX_TRANS with no transfer', [(0xE2E8, 0)])):
        try:
            engine_io(m, w)
            check(False, '%s: no EngineError' % what)
        except EngineError:
            pass
        engine_io(m, [(0x42E8, 0x800F), (0x42E8, 0x400F)])


def engine_expand(m: Machine) -> None:
    """Colour expansion (T32/64 13.3.3.5) at 640 wide: an 8x2 glyph in 8-bit transfers, a 12x2 one in
    16-bit transfers with byte swap on and off (the bits past 12 dropped), BKGD_MIX 'leave current'
    (transparent), the scissors cutting the right edge; GP_STAT busy until the last write; a register
    write during the transfer and a PIX_TRANS with nothing waiting raise EngineError."""
    base = [(0x3D4, 0x4050)] + engine_setup(colour=0x0F) + [(0xA2E8, 0x01), (0xB6E8, 0x0007), (0xBEE8, 0xA080)]
    st = engine_io(m, base + engine_rect(10, 20, 8, 2, cmd=0x41B3), reads=1)
    check(st == [0xFAFF], 'colour expansion waiting for data: GP_STAT %04Xh, not busy' % st[0])
    engine_pix_bytes(m, [0xA5, 0x3C])
    st = engine_io(m, [], reads=3000)
    check(st[-1] == 0x0400, 'after the last PIX_TRANS write: GP_STAT %04Xh, not idle' % st[-1])
    got = [m.vram[(20 + y) * 640 + 10 + x] for y in range(2) for x in range(8)]
    want = [0x0F if (b >> (7 - x)) & 1 else 0x01 for b in (0xA5, 0x3C) for x in range(8)]
    check(got == want, '8-bit expansion: %s' % ' '.join('%02X' % v for v in got))
    for swap, words in ((0x1000, [0xF0AB, 0x0FCD]), (0, [0xABF0, 0xCD0F])):
        engine_io(m, base + [(0xB6E8, 0x0003), (0xBEE8, 0x4000 | 18)]
                  + engine_rect(10, 30, 12, 2, cmd=0x43B3 | swap) + [(0xE2E8, v) for v in words], reads=3000)
        got = [m.vram[(30 + y) * 640 + 10 + x] for y in range(2) for x in range(12)]
        bits = [(b >> (7 - i)) & 1 for b in (0xAB, 0xF0, 0xCD, 0x0F) for i in range(8)]
        # a 1 bit left of the right scissors (x 18) is 0Fh, the rest keeps the 0 a fill left there
        want = [0x0F if bits[16 * y + x] and 10 + x <= 18 else 0 for y in range(2) for x in range(12)]
        check(got == want, '16-bit expansion, swap %d: %s' % (bool(swap), ' '.join('%02X' % v for v in got)))
        engine_io(m, engine_setup() + [(0xBEE8, 0x4FFF)] + engine_rect(0, 30, 40, 2), reads=3000)
    engine_expand_errors(m, base)


def t_engine_model(c: Ctx) -> str:
    """The graphics engine model (engine.py, issue #71), driven through the CPU's OUT and IN as a ROM
    would, in 101h with its memory kept (4AE8h = 1 and CR40 bit 0 = 1 as the mode leaves them)."""
    m = c.machine()
    m.int10(0x4F02, bx=0x8101)
    check(m.advfunc & 1 and m.r['crtc'].get(0x40, 0) & 1, '101h: 4AE8h bit 0 or CR40 bit 0 is 0')
    engine_clear_all(m)
    engine_shapes(m)
    engine_16bpp(m)
    engine_stuck(m)
    engine_draw_off(m)
    engine_errors(m)
    engine_bitblt(m)
    engine_expand(m)
    return '%d commands, %d MB' % (len(m.engine.done), Machine.vram)


def t_csel2(c: Ctx) -> str:
    """Clock select 2 (MISC bits 3-2 = 10b) has no defined clock source: frame() returns all None for it
    (VALIDATE's predict answers AX=0 "unknown" there, src/tools/validate/validate.asm) and the retrace
    bit of 3DAh never asserts - the model does not invent a frame rate where the clock is unknown.
    With a defined clock (mode 03h's clock select) the retrace bit does assert while 3DAh is polled."""
    m = c.machine()
    m.int10(0x03)
    f0 = m.frame()
    check(f0[0] is not None, 'mode 03h: frame() has no clock source: %r' % (f0,))
    check(any(m._in(None, 0x3DA, 1, None) & 0x08 for _ in range(3000)),
          'mode 03h: the retrace bit never asserted while polling 3DAh')
    misc0 = m.r['misc']
    m.r['misc'] = (misc0 & ~0x0C) | 0x08                     # clock select 2
    m._frame_cache = None                                   # a 3C2h write would clear it (_out)
    check(m.frame() == (None, None, None, None),
          'csel 2: frame() %r, expected (None, None, None, None)' % (m.frame(),))
    st = [m._in(None, 0x3DA, 1, None) for _ in range(3000)]
    check(not any(v & 0x08 for v in st), 'csel 2: the retrace bit asserted in 3DAh reads')
    m.r['misc'] = misc0                                     # back to the mode's clock select
    m._frame_cache = None
    check(m.frame() == f0, 'csel back: frame() %r, expected %r' % (m.frame(), f0))
    return 'csel 2: frame() all None, no retrace; csel %d %.1f Hz with retrace' % ((misc0 >> 2) & 3, f0[0])


def t_window_map(c: Ctx) -> str:
    """(emulator only) The model's A0000h window follows GR06 bits 3-2 (T32/64 GR6): in mode 03h
    (B8000h only) a write at A0000h is lost and a read gives FFh, so VALIDATE's mode memory test
    fails there as on the card (FAIL bit 10h when a mode is not set); in mode 13h (A0000h 64 KB) a
    write reads back again."""
    m = c.machine()
    mu = m.mu
    # mov ax,0A000h / mov es,ax / mov byte [es:1234h],5Ah / mov al,[es:1234h] / hlt
    mu.mem_write(0x7D80, bytes.fromhex('b800a08ec026c60634125a26a03412f4'))

    def poke_peek() -> int:
        mu.reg_write(UC_X86_REG_CS, 0)
        mu.reg_write(UC_X86_REG_EFLAGS, 0x202)
        mu.emu_start(0x7D80, 0x7D8F, count=100)
        return mu.reg_read(UC_X86_REG_AX) & 0xFF

    m.int10(0x0003)
    got = poke_peek()
    check(got == 0xFF, 'mode 03h: a CPU read of A000:1234h after writing 5Ah gives %02Xh, expected FFh (not mapped)' % got)
    m.int10(0x0013)
    got = poke_peek()
    check(got == 0x5A, 'mode 13h: a CPU read of A000:1234h after writing 5Ah gives %02Xh' % got)
    return 'A0000h off in mode 03h, on in mode 13h'


EXE_SRC = r"""
bits 16
org 0
        mov ax,0                        ; relocated: the load segment
        mov ds,ax
        mov dx,msg
        mov ah,9
        int 21h
        mov ah,62h                      ; shrink the program block, then allocate one above it
        int 21h
        mov es,bx
        mov bx,40h
        mov ah,4Ah
        int 21h
        jc fail
        mov bx,10h
        mov ah,48h
        int 21h
        jc fail
        mov ax,3521h                    ; hook INT 21h: our own AH=4Ch becomes AH=31h
        int 21h
        mov [old],bx
        mov [old+2],es
        mov dx,hook
        mov ax,2521h
        int 21h
        mov ax,4C00h
        int 21h
fail:   mov ax,4C02h
        int 21h
hook:   cmp ah,4Ch
        jne .c
        mov ah,31h
        mov dx,60h
.c:     jmp far [cs:old]
old     dd 0
msg     db 'MZ OK',13,10,'$'
"""


def build_exe(tmp: str) -> bytes:
    """A small MZ program (one relocation, stack after the image) built from EXE_SRC with nasm."""
    nasm = need_nasm()
    src = os.path.join(tmp, 'mz.asm')
    open(src, 'w').write(EXE_SRC)
    subprocess.run([nasm, '-f', 'bin', '-o', os.path.join(tmp, 'mz.bin'), src], check=True)
    img = open(os.path.join(tmp, 'mz.bin'), 'rb').read()
    total = 32 + len(img)
    hdr = struct.pack('<2s13H', b'MZ', total % 512, (total + 511) // 512, 1, 2, 0x10, 0xFFFF,
                      (len(img) + 15) // 16, 0x100, 0, 0, 0, 0x1C, 0) + struct.pack('<HH', 1, 0)
    return hdr.ljust(32, b'\0') + img


def t_dos_exe(c: Ctx) -> str:
    """The emulated DOS runs an MZ program: relocation, 62h/4Ah/48h with MCBs, and an INT 21h hook that
    sees the program's own AH=4Ch (how S3VBE20 and other TSR kits stay resident)."""
    with tempfile.TemporaryDirectory() as tmp:
        exe = build_exe(tmp)
    m = c.machine()
    r = m.run_exe(exe, '', seg=0x1000)
    check(bytes(r.stdout) == b'MZ OK\r\n', 'output %r (relocation or AH=09h)' % bytes(r.stdout))
    check(r.exit == ('tsr', 0, 0x60), 'ended with %s, expected the hook to turn AH=4Ch into AH=31h' % (r.exit,))
    check(m.mem(0x1000 * 16 - 16, 3) == b'M\x00\x10' and m.mem((0x1000 + 0x60) * 16, 1) == b'Z',
          'no MCB in front of the PSP, or the resident block not shrunk to 60h paragraphs with a free block after')
    seg = struct.unpack('<H', m.mem(0x86, 2))[0]
    check(seg == 0x1010, 'INT 21h vector %04X, expected the hook in the program (1010)' % seg)
    return 'MZ program ran, hooked INT 21h, stayed resident'


def t_sr8_readback(c: Ctx) -> str:
    """T64-REG-1 / #455: on the Trio64 cards SR8 bits 7-4 are reserved and read 0000b whatever was
    written (654 of 661 VGAREGS dumps); the lock key, bits 3-0, reads back as written. Bit 6 reads 1
    for a while after S3TESTS (the 46h of #237, the 40h dumps of #455), a passing chip state the
    model does not keep. The lock check uses bits 3-0 only, so the lock itself is unaffected (test
    model.sr8_lock). Trio64 model only (--chip 764, 764x or 764p)."""
    if Machine.chip != 'trio64':
        raise Skip('Trio64 SR8 readback (--chip 764, 764x or 764p)')
    m = c.machine()

    def sr8(v: int) -> int:                                         # write SR8 = v, read it back at 3C5h
        m.r['si'] = 8
        m._out(None, 0x3C5, 1, v, None)
        return m._in(None, 0x3C5, 1, None)

    for v in (0x00, 0x02, 0x06, 0x46, 0xA6, 0xFF):
        rb = sr8(v)
        check(rb == v & 0x0F, 'SR8 %02Xh reads %02Xh: bits 3-0 must read as written, bits 7-4 as 0 (#455)' % (v, rb))
    return 'SR8: key bits 3-0 as written, bits 7-4 = 0 (F6h -> 06h, #455)'


def t_sr8_lock(c: Ctx) -> str:
    """REG-4: while SR8 does not hold the unlock code xxxx0110b (06h), writes to the extended
    sequencer registers (SR9 and above) are ignored - on every chip model, the Trio64V2 included
    (CLK-3 lists the V2 among the chips whose SR15/SR18 writes need the unlock, and the V2 data
    book does not redefine SR8, so the inherited rule stands). Only bits 3-0 of SR8 are the
    key (bits 7-4 are reserved, T64-REG-1). The model drops a locked write to SR9+ and latches an
    unlocked one, whatever the chip."""
    m = c.machine()

    def sr(i: int, v: int | None = None) -> int:                       # sequencer index i; write v when given, then read back
        m.r['si'] = i
        if v is not None:
            m._out(None, 0x3C5, 1, v, None)
        return m._in(None, 0x3C5, 1, None)

    sr(8, 0x06)                             # unlock
    sr(0x15, 0x5A)                          # SR15 = 5Ah latches while unlocked
    check(sr(0x15) == 0x5A, 'SR15 = 5Ah did not latch with SR8 key 06h')
    sr(8, 0x00)                             # relock (a key bit changed)
    sr(0x15, 0xA5)                          # dropped
    check(sr(0x15) == 0x5A, 'a locked SR15 write latched on the %s model: SR15 = %02Xh (REG-4)'
          % (Machine.chip, sr(0x15)))
    sr(8, 0xF6)                             # bits 7-4 are don't-care: the key is bits 3-0 only
    sr(0x15, 0xA5)
    check(sr(0x15) == 0xA5, 'SR8 = F6h did not unlock (key bits 3-0 only, REG-4)')
    sr(8, 0x00)
    sr(0x15, 0x00)
    return 'locked SR9+ write dropped, unlocked latched, key = bits 3-0 (%s model)' % Machine.chip


def t_planar_memory(c: Ctx) -> str:
    """Exercise the chip-independent VGA plane path without a Machine or a ROM."""
    vm = bytearray([0xAA] * 32)
    latch = [0xA0, 0xB0, 0xC0, 0xD0]
    cfg = decode_planar({4: 2}, {2: 5}, 8)
    write_planar(vm, latch, cfg, 1, len(vm), 0xFFFF, 2, 0x1234)
    check(vm[:8] == bytes.fromhex('34 AA 34 AA 12 AA 12 AA'), 'write mode 0, map mask and wrap')
    data, loaded = read_planar(vm, latch, cfg, 1, 0xFFFF, 2)
    check(data == b'\x34\x12' and list(loaded) == [0x12, 0xAA, 0x12, 0xAA], 'read map and last latches')
    write_planar(vm, latch, cfg, 1, 4, 0xFFFF, 2, 0x5678)
    check(vm[:8] == bytes.fromhex('78 AA 78 AA 12 AA 12 AA'), 'write past fitted end')
    for gc, value, expected in (
        ({5: 1}, 0, 'A0 B0 C0 D0'),
        ({5: 2, 8: 0x0F}, 5, 'AF B0 CF D0'),
        ({5: 3, 0: 5, 3: 1, 8: 0x0F}, 0x33, 'A9 B0 C9 D0'),
        ({3: 0x19, 8: 0x0F}, 0x33, 'A9 B9 C9 D9'),
    ):
        write_planar(vm, latch, decode_planar(gc, {}, 8), 0, len(vm), 2, 1, value)
        check(vm[8:12] == bytes.fromhex(expected), 'VGA write mode %d / logical function' % gc.get(5, 0))
    vm[8:12] = bytes.fromhex('AA 55 F0 0F')
    cfg = decode_planar({5: 8, 2: 5}, {}, 8)
    data, loaded = read_planar(vm, latch, cfg, 0, 2, 1)
    check(data == b'\xA0' and list(loaded) == [0xAA, 0x55, 0xF0, 0x0F], 'read mode 1 colour compare')
    return 'VGA write modes 0-3, read modes 0-1, masks, wrap and latches'

def t_vga_registers(c: Ctx) -> str:
    """Exercise standard register operations independently of Machine and the ROM."""
    for misc in (0, 1):
        for port in (0x3B4, 0x3B5, 0x3BA):
            check(port_selected(port, misc) == (misc == 0), 'mono I/O decode')
        for port in (0x3D4, 0x3D5, 0x3DA):
            check(port_selected(port, misc) == (misc == 1), 'colour I/O decode')
        check(port_selected(0x3C0, misc), 'attribute I/O always selected')
    crtc = {0x11: 0x80, 0: 0x12, 7: 0xA5}
    for i in range(7):
        check(crtc_write_protected(crtc, i, 0xFF), 'protected CR00-06')
    check(crtc_write_protected(crtc, 7, 0xFF) and crtc[7] == 0xB5, 'CR07 bit 4 writable')
    check(crtc_write_protected(crtc, 7, 0) and crtc[7] == 0xA5, 'CR07 bit 4 clears')
    check(not crtc_write_protected(crtc, 8, 0xFF), 'CR08 not protected')
    crtc[0x11] = 0
    check(not crtc_write_protected(crtc, 0, 0xFF) and crtc[0] == 0x12, 'CR11 unlock')
    check(seq_read({4: 0xFF}, 4) == 0xFE and seq_read({3: 0xFF}, 3) == 0xFF, 'SR04 read mask')
    r: dict[str, Any] = {'gc': {6: 0x0C}, 'atc': {}, 'misc': 1, 'feat': 0, 'aff': 0}
    for port, index in ((0x3C4, 4), (0x3D4, 7), (0x3B4, 8), (0x3CE, 6)):
        write_register(r, port, index)
        check(read_register(r, port) == index, 'index readback')
    check(read_register(r, 0x3CF) == 0x0C, 'graphics controller data')
    write_register(r, 0x3C0, 0x23)
    check(read_register(r, 0x3C0) == 0x23 and r['aff'] == 1, 'attribute index')
    write_register(r, 0x3C0, 0x2A)
    check(read_register(r, 0x3C1) == 0x2A and r['aff'] == 0, 'attribute data')
    write_register(r, 0x3C0, 3)
    write_register(r, 0x3C0, 0x3F, palette_blocked=True)
    check(read_register(r, 0x3C1) == 0x2A and r['aff'] == 0, 'inhibited palette data')
    write_register(r, 0x3C0, 0x10)
    write_register(r, 0x3C0, 8, palette_blocked=True)
    check(read_register(r, 0x3C1) == 8, 'non-palette data never inhibited')
    check(read_register(r, 0x3C6) == 0xFF, 'default pixel mask')
    write_register(r, 0x3C6, 0x55)
    check(read_register(r, 0x3C6) == 0x55, 'pixel mask')
    write_register(r, 0x3C8, 255)
    write_register(r, 0x3C7, 255)
    check(read_register(r, 0x3C7) == 3 and read_register(r, 0x3C8) == 255, 'DAC read state')
    for read, index_key, component in ((True, 'dac_r', 'dac_rc'), (False, 'dac_w', 'dac_c')):
        for i in range(1, 4):
            advance_dac(r, read)
            check(r[index_key] == (255 if i < 3 else 0) and r[component] == i % 3, 'DAC RGB index wrap')
    write_register(r, 0x3C8, 17)
    check(read_register(r, 0x3C7) == 0 and read_register(r, 0x3C8) == 17, 'DAC write state')
    check(read_register(r, 0x40) is None, 'non-VGA port left to caller')
    return 'mono/colour decode, CR11 lock, indexed ports, attribute and DAC state'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('model.engine', t_engine_model, 's3 emu vram cleanroom clean'),
    ('model.clock_select_2', t_csel2, 'vga emu'),
    ('model.a0000_window', t_window_map, 'vga emu cleanroom clean'),
    ('model.planar_memory', t_planar_memory, 'vga emu cleanroom clean'),
    ('model.vga_registers', t_vga_registers, 'vga emu cleanroom clean'),
    ('model.dos_exe', t_dos_exe, 'tools emu cleanroom clean'),
    ('model.sr8_readback', t_sr8_readback, '764 emu'),
    ('model.sr8_lock', t_sr8_lock, 's3 emu'),
]
