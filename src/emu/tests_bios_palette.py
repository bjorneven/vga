"""tests_bios_palette.py - bios.palette: the palette and the DAC.

The default palette of each mode, AH=10h (palette registers, DAC) and AH=0Bh (CGA).

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.palette.mode_defaults
      default DAC after each mode set: 256-colour table (13h), CGA (04h-06h, 0Dh, 0Eh),
      mono (07h, 0Fh: grey 2Ah for bit 3, 15h for bit 4), EGA (all others)
  bios.palette.ah10
      in mode 03h, AH=10h: AL=00h/07h one palette register (also with the attribute
      flip-flop at data), 01h/08h the overscan, 02h/09h all 16 and the overscan (the buffer
      byte after them kept), 03h blink (AR10 bit 3 and 0040:0065h bit 5, the other AR10
      bits kept), 10h/15h one DAC entry, 12h/17h a block of entries (the entry and the
      buffer byte after it kept), 13h/1Ah the colour page, 18h/19h the PEL mask, 1Bh the
      weighted grey (30 R + 59 G + 11 B, within 1) and 10h with grey summing on; the
      dynamic save area gets AR00-0Fh and AR11; after every call SI, DI, BP and ES are as
      given and the attribute index has PAS = 1; an undefined AL changes nothing
  bios.palette.page_from_registers
      AX=101Ah reads the paging mode and page after AX=1000h writes AR10
      and AR14. Four-page mode ignores AR14 bits 1-0 (B101A-1, B101A-2).
  bios.palette.dac_high_byte
      AX=1010h, 1012h, 1015h, 1017h and 101Bh use BL and preserve BX
      with BH=01h and FFh, including a block across entries FFh and 00h (B10-14).
  bios.palette.cga_ah0b
      AH=0Bh: 0040:0066h, the border in mode 03h, background, border and palettes in
      mode 04h and the same in 05h (B0B-13), the foreground in 06h, mode 0Dh, BH=02h
  bios.palette.dac_block_wrap
      AX=1012h with a count past entry FFh (issue #331: a path no other test ran)
  bios.palette.dac_screen_off
      B10-13 (issue #368): AX=1012h, 1017h and 101Bh with CX = 1 and 256 make every DAC port
      access with the screen off (SR01 bit 5 = 1), screen on or off before, and leave SR01
      and the sequencer index as found; CX = 0, AX=1010h and 1015h write no SR01
  bios.palette.dac_mono_grey
      B10-15 (issue #368): with 0040:0089h bit 2 (monochrome display) AX=1010h and 1012h
      store 63, 0, 0 as 19, 19, 19, with bits 2 and 1 clear as given, and a mode set's
      palette does not follow bit 2; the wrap of AX=1017h and 101Bh past FFh (B1017-2,
      B101B-3): BX = F0h CX = 32 and BX = 0 CX = 257
"""
from __future__ import annotations
import functools, struct
from typing import Any

from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
                               UC_X86_REG_EDX, UC_X86_REG_ES, UC_X86_REG_ESI)
from vgaemu import Machine
from testkit import Ctx, Recorder, RomCtx, RomTest, TestFn, bda, cga, check, mono, read_vgaref


def ega(i: int) -> tuple[int, int, int]:
    c = lambda hi, lo: (0x2A if i & hi else 0) + (0x15 if i & lo else 0)
    return (c(4, 0x20), c(2, 0x10), c(1, 8))


def t_vga_palettes(c: Ctx) -> str:
    """The default DAC after each mode set of vgaref.inc, one check per mode (bios.palette.mode_defaults.<mode>h)."""
    ents, dac_col = read_vgaref()
    m = c.machine()
    for mode, memtype, regs, ds in ents:
        if memtype & 0x80:
            m.int10(0x1201, bx=0x30)
        m.int10(mode)
        d = m.dac_bytes()
        err = ''
        if mode == 0x13:
            if d[:744] != dac_col[:744]:
                err = '13h not the IBM 256-colour table'
        elif mode in (0x07, 0x0F):
            # the mono palette (modepal.inc dac_mono): the palette registers put out bit 3 video and
            # bit 4 intensify (Ferraro Tables 6.4, 8.3, 11.8), grey 2Ah and 15h as in the EGA palette;
            # not VGATEST's DAC.MON, a ramp for the values 00h-0Fh that made MDA text dark (CT770R CT 7)
            for i in range(64):
                if tuple(d[3 * i:3 * i + 3]) != (mono(i),) * 3:
                    err = '%02Xh entry %02X %s, expected %02X' % (mode, i, d[3 * i:3 * i + 3].hex(), mono(i))
                    break
        else:
            f = cga if mode in (4, 5, 6, 0x0D, 0x0E) else ega
            for i in range(64):
                if tuple(d[3 * i:3 * i + 3]) != f(i):
                    err = '%02Xh%s entry %02X %s' % (mode, ' 350' if memtype & 0x80 else '', i,
                                                     d[3 * i:3 * i + 3].hex())
                    break
        c.sub('bios.palette.mode_defaults.%02xh%s' % (mode, '.350' if memtype & 0x80 else ''), 'FAIL' if err else 'PASS', err)
        if memtype & 0x80:
            m.int10(0x1202, bx=0x30)
    return '%d modes' % len(ents)


PAL_BUF = 0x0600                                 # 0000:0600h, the buffer for ES:DX of palette()


def pal_call(m: Recorder, ax: int, bx: int = 0, cx: int = 0, dx: int = 0,
             data: bool = False) -> tuple[int, int, int, int]:
    """INT 10h with AX, BX, CX, DX and ES = 0 (the attribute flip-flop left at "data" when
    data); the returned AX, BX, CX, DX. SI, DI, BP and ES must come back as given, and the
    attribute index with PAS = 1 (B10-2, B10-3)."""
    code = b''
    if data:                                     # flip-flop to "index", then an index write
        code += b'\xBA\xDA\x03\xEC\xBA\xC0\x03\xB0\x20\xEE'
    code += (b'\x31\xC0\x8E\xC0'                 # xor ax,ax ; mov es,ax
             b'\xBE\x5A\xA5\xBF\xC3\x3C\xBD\x96\x69'    # SI = A55Ah, DI = 3CC3h, BP = 6996h
             + b'\xB8' + struct.pack('<H', ax) + b'\xBB' + struct.pack('<H', bx)
             + b'\xB9' + struct.pack('<H', cx) + b'\xBA' + struct.pack('<H', dx)
             + b'\xCD\x10\xF4')
    m.far_call(code)
    ret = [m.mu.reg_read(r) & 0xFFFF for r in (UC_X86_REG_EAX, UC_X86_REG_EBX,
                                                UC_X86_REG_ECX, UC_X86_REG_EDX)]
    kept = [m.mu.reg_read(r) & 0xFFFF for r in (UC_X86_REG_ESI, UC_X86_REG_EDI,
                                                 UC_X86_REG_EBP, UC_X86_REG_ES)]
    check(kept == [0xA55A, 0x3CC3, 0x6996, 0], 'AX=%04Xh changed SI, DI, BP or ES: %s'
          % (ax, ' '.join('%04X' % v for v in kept)))
    check(m.r['ai'] & 0x20, 'AX=%04Xh left PAS = 0 (attribute index %02Xh): no picture (B10-3)'
          % (ax, m.r['ai']))
    return ret[0], ret[1], ret[2], ret[3]


def same(ax: int, got: tuple[int, ...], want: tuple[int, ...]) -> None:
    """The registers AX=ax returned are want."""
    check(got == want, 'AX=%04Xh returned AX BX CX DX %s, expected %s'
          % (ax, ' '.join('%04X' % v for v in got), ' '.join('%04X' % v for v in want)))


def palette_dac(m: Recorder) -> None:
    """The checks of t_int10_palette from AX=1010h on (palette)."""
    atc, regs, buf = m.r['atc'], m.r, PAL_BUF
    call = functools.partial(pal_call, m)
    # AX=1010h/1015h (B1010-1, B1015-1)
    same(0x1010, call(0x1010, 0x0005, 0x0203, 0x0100), (0x1010, 0x0005, 0x0203, 0x0100))
    check(m.dac[5] == [1, 2, 3], 'AX=1010h: DAC entry 5 = %s, expected 1, 2, 3' % m.dac[5])
    same(0x1015, call(0x1015, 0x0005, 0xFFFF, 0xFF77), (0x1015, 0x0005, 0x0203, 0x0177))
    # AX=1012h/1017h (B1012-1, B1017-1): 16 entries from 20h; entry 30h and the buffer byte
    # after the block kept
    block = bytes((i * 7 + 1) & 0x3F for i in range(48))
    m.mu.mem_write(buf, block)
    m.dac[0x30] = [9, 9, 9]
    same(0x1012, call(0x1012, 0x0020, 16, buf), (0x1012, 0x0020, 16, buf))
    got = bytes(sum((m.dac[0x20 + i] for i in range(16)), []))
    check(got == block, 'AX=1012h: DAC 20h-2Fh = %s, expected %s' % (got.hex(' '), block.hex(' ')))
    check(m.dac[0x30] == [9, 9, 9], 'AX=1012h CX=16 changed entry 30h: %s' % m.dac[0x30])
    m.mu.mem_write(buf + 0x40, b'\xEE' * 49)
    same(0x1017, call(0x1017, 0x0020, 16, buf + 0x40), (0x1017, 0x0020, 16, buf + 0x40))
    got = m.mem(buf + 0x40, 49)
    check(got == block + b'\xEE', 'AX=1017h wrote %s' % got.hex(' '))
    # AX=1013h/101Ah (B1013-1, B1013-2, B101A-1): sixteen pages, page 3; four pages, page 2
    call(0x1013, 0x0100)
    check(atc.get(0x10, 0) & 0x80, 'AX=1013h BX=0100h: AR10 %02Xh, bit 7 clear' % atc.get(0x10, 0))
    call(0x1013, 0x0301)
    check(atc.get(0x14, 0) & 0x0F == 0x03, 'AX=1013h BX=0301h: AR14 %02Xh' % atc.get(0x14, 0))
    same(0x101A, call(0x101A, 0xFFFF), (0x101A, 0x0301, 0, 0))
    call(0x1013, 0x0000)
    call(0x1013, 0x0201)
    check(atc.get(0x10, 0) & 0x80 == 0 and atc.get(0x14, 0) & 0x0C == 0x08,
          'AX=1013h BX=0000h, 0201h: AR10 %02Xh AR14 %02Xh' % (atc.get(0x10, 0), atc.get(0x14, 0)))
    same(0x101A, call(0x101A, 0xFFFF), (0x101A, 0x0200, 0, 0))
    # four pages clear AR14 bits 1-0 (B1013-2, decision AR14-4P): sixteen pages, page 15 (AR14 = 0Fh),
    # then four pages, page 2: AR14 = 08h, and AX=1007h BL=14h reads BH = 08h (findings.md)
    call(0x1013, 0x0100)
    call(0x1013, 0x0F01)
    call(0x1013, 0x0000)
    call(0x1013, 0x0201)
    same(0x1007, call(0x1007, 0x0014), (0x1007, 0x0814, 0, 0))
    # AX=1018h/1019h (B1018-1, B1019-1)
    call(0x1018, 0x000F)
    check(regs.get('pel') == 0x0F, 'AX=1018h BL=0Fh: PEL mask %02Xh' % regs.get('pel', 0xFF))
    same(0x1019, call(0x1019, 0x5500), (0x1019, 0x550F, 0, 0))
    call(0x1018, 0x00FF)
    # AX=101Bh (B101B-1, B101B-2): (30 R + 59 G + 11 B + 50) / 100 within 1; entry 45h kept
    rgbs = ([63, 0, 0], [0, 63, 0], [0, 0, 63], [10, 40, 20], [33, 33, 33])
    for i, rgb in enumerate(rgbs):
        m.dac[0x40 + i] = list(rgb)
    m.dac[0x45] = [1, 2, 3]
    same(0x101B, call(0x101B, 0x0040, 5), (0x101B, 0x0040, 5, 0))
    for i, (r, g, b) in enumerate(rgbs):
        want = (30 * r + 59 * g + 11 * b + 50) // 100
        e = m.dac[0x40 + i]
        check(e[0] == e[1] == e[2] and abs(e[0] - want) <= 1,
              'AX=101Bh: entry %02Xh = %s, expected grey %d (within 1)' % (0x40 + i, e, want))
    check(m.dac[0x45] == [1, 2, 3], 'AX=101Bh CX=5 changed entry 45h: %s' % m.dac[0x45])
    # AX=1010h with grey summing on (B10-9): pure red becomes grey 19
    flags = m.mem(0x489, 1)[0]
    m.mu.mem_write(0x489, bytes([flags | 0x02]))
    call(0x1010, 0x0006, 0x0000, 0x3F00)
    m.mu.mem_write(0x489, bytes([flags]))
    check(m.dac[6][0] == m.dac[6][1] == m.dac[6][2] and abs(m.dac[6][0] - 19) <= 1,
          'AX=1010h with grey summing: DAC entry 6 = %s, expected grey 19' % m.dac[6])
    # a dynamic save area (B10-5): a RAM copy of the save pointer table at 0000:0800h with its
    # area at 0000:0900h; AR00-0Fh at offsets 00h-0Fh, AR11 at 10h, AR10 nowhere
    saved = m.mem(0x4A8, 4)
    off, seg = struct.unpack('<HH', saved)
    m.mu.mem_write(0x0800, m.mem(seg * 16 + off, 0x1C))
    m.mu.mem_write(0x0804, struct.pack('<HH', 0x0900, 0))
    m.mu.mem_write(0x0900, b'\x00' * 0x20)
    m.mu.mem_write(0x4A8, struct.pack('<HH', 0x0800, 0))
    try:
        call(0x1000, 0x2A04)
        call(0x1001, 0x1300)
        call(0x1000, 0x0A10)
        area = m.mem(0x0900, 0x20)
        check(area == bytes(4) + b'\x2A' + bytes(11) + b'\x13' + bytes(15),
              'dynamic save area after AX=1000h BX=2A04h, AX=1001h BH=13h, AX=1000h BX=0A10h: %s'
              % area.hex(' '))
    finally:
        m.mu.mem_write(0x4A8, saved)
    # an AL outside the list changes nothing (B10-1)
    before = (dict(atc), [list(e) for e in m.dac])
    for al in (0x04, 0x0A, 0x11, 0x1C):
        same(0x1000 | al, call(0x1000 | al, 0x1234, 0x5678, 0x9ABC), (0x1000 | al, 0x1234, 0x5678, 0x9ABC))
    check((dict(atc), [list(e) for e in m.dac]) == before, 'an AL outside the list changed a register')


def palette(m: Recorder) -> None:
    """The checks of t_int10_palette: the attribute controller calls here, the DAC ones and the
    rest in palette_dac."""
    atc, buf = m.r['atc'], PAL_BUF
    call = functools.partial(pal_call, m)

    # AX=1000h/1007h (B1000-1, B1007-1, B10-2), with the flip-flop at "data" (B10-4)
    same(0x1000, call(0x1000, 0x3B03, 0x1111, 0x2222, data=True), (0x1000, 0x3B03, 0x1111, 0x2222))
    check(atc.get(3) == 0x3B, 'AX=1000h BX=3B03h: AR03 = %02Xh, expected 3Bh' % atc.get(3, 0))
    same(0x1007, call(0x1007, 0xFF03, 0x1111, 0x2222, data=True), (0x1007, 0x3B03, 0x1111, 0x2222))
    # AX=1001h/1008h (B1001-1, B1008-1)
    same(0x1001, call(0x1001, 0x0500), (0x1001, 0x0500, 0, 0))
    check(atc.get(0x11) == 0x05, 'AX=1001h BH=05h: AR11 = %02Xh' % atc.get(0x11, 0))
    same(0x1008, call(0x1008, 0xFF00), (0x1008, 0x0500, 0, 0))
    # AX=1002h/1009h (B1002-1, B1009-1): 17 bytes; the buffer byte after them kept
    table = bytes(range(0x21, 0x31)) + b'\x07'
    m.mu.mem_write(buf, table)
    same(0x1002, call(0x1002, 0, 0, buf), (0x1002, 0, 0, buf))
    got = bytes(atc.get(i, 0) for i in range(16)) + bytes([atc.get(0x11, 0)])
    check(got == table, 'AX=1002h: AR00-0Fh, AR11 = %s, expected %s' % (got.hex(' '), table.hex(' ')))
    m.mu.mem_write(buf + 0x20, b'\xEE' * 18)
    same(0x1009, call(0x1009, 0, 0, buf + 0x20), (0x1009, 0, 0, buf + 0x20))
    got = m.mem(buf + 0x20, 18)
    check(got == table + b'\xEE', 'AX=1009h wrote %s, expected %s ee' % (got.hex(' '), table.hex(' ')))
    # AX=1003h (B1003-1, B1003-2): AR10 bit 3 and 0040:0065h bit 5, the other AR10 bits kept
    ar10 = atc.get(0x10, 0)
    call(0x1003, 0x0000)
    check(atc.get(0x10) == ar10 & ~0x08 and not m.mem(0x465, 1)[0] & 0x20,
          'AX=1003h BL=00h: AR10 %02Xh (was %02Xh), 0040:0065h %02Xh'
          % (atc.get(0x10, 0), ar10, m.mem(0x465, 1)[0]))
    call(0x1003, 0x0001)
    check(atc.get(0x10) == ar10 | 0x08 and m.mem(0x465, 1)[0] & 0x20,
          'AX=1003h BL=01h: AR10 %02Xh (was %02Xh), 0040:0065h %02Xh'
          % (atc.get(0x10, 0), ar10, m.mem(0x465, 1)[0]))
    palette_dac(m)


def t_int10_palette(c: RomCtx) -> None:
    """In mode 03h, AH=10h: AL=00h/07h one palette register (also with the attribute flip-flop at
    data), 01h/08h the overscan, 02h/09h all 16 and the overscan (the buffer byte after them
    kept), 03h blink (AR10 bit 3 and 0040:0065h bit 5, the other AR10 bits kept), 10h/15h one DAC
    entry, 12h/17h a block of entries (the entry and the buffer byte after it kept), 13h/1Ah the
    colour page, 18h/19h the PEL mask, 1Bh the weighted grey (30 R + 59 G + 11 B, within 1) and
    10h with grey summing on; the dynamic save area gets AR00-0Fh and AR11; after every call SI,
    DI, BP and ES are as given and the attribute index has PAS = 1; an undefined AL changes
    nothing."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')     # mode 03h
    try:
        palette(m)
    finally:
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


def t_int10_cga_palette(c: Ctx) -> None:
    """AH=0Bh (B0B-1 to B0B-7): 0040:0066h takes BL bits 4-0 (BH=00h) or bit 0 as bit 5 (BH=01h);
    mode 03h: the border AR11 only, in RGBI coding (B0B-2, B0B-3); mode 04h: after the mode set
    palette 1 with intensity, BH=01h BL=00h gives AR01-03 = 12h/14h/16h (B0B-6), BH=00h BL=01h the
    background AR00 and the border AR11 = 01h and AR01-03 without intensity, 02h/04h/06h (B0B-4,
    B0B-5), BH=01h BL=01h palette 1, 03h/05h/07h; mode 06h: BH=00h sets the foreground AR01 only;
    mode 0Dh: BH=00h sets AR00 and AR11 and BH=01h no attribute register (project choices,
    palette.inc); BH=02h changes nothing; mode 05h: the same palettes as 04h (B0B-13)."""
    m = c.machine()
    def regs(*ns: int) -> tuple[int, ...]:
        return tuple(m.r['atc'].get(n, 0) for n in ns)
    m.int10(0x03)
    ar00 = regs(0)
    m.int10(0x0B00, bx=0x000C)
    check(regs(0x11) == (0x14,) and regs(0) == ar00 and bda(m, 0x66) & 0x1F == 0x0C,
          'mode 03h BH=00h BL=0Ch: AR11 %02Xh AR00 %02Xh 0066h %02Xh' % (regs(0x11)[0], regs(0)[0], bda(m, 0x66)))
    m.int10(0x04)
    m.int10(0x0B00, bx=0x0100)
    check(regs(1, 2, 3) == (0x12, 0x14, 0x16) and bda(m, 0x66) == 0x10, 'mode 04h BH=01h BL=00h: AR01-03 %s 0066h %02Xh'
          % (regs(1, 2, 3), bda(m, 0x66)))
    m.int10(0x0B00, bx=0x0001)
    check(regs(0, 0x11, 1, 2, 3) == (0x01, 0x01, 0x02, 0x04, 0x06) and bda(m, 0x66) == 0x01,
          'mode 04h BH=00h BL=01h: AR00 AR11 AR01-03 %s 0066h %02Xh' % (regs(0, 0x11, 1, 2, 3), bda(m, 0x66)))
    m.int10(0x0B00, bx=0x0101)
    check(regs(0, 0x11, 1, 2, 3) == (0x01, 0x01, 0x03, 0x05, 0x07) and bda(m, 0x66) == 0x21,
          'mode 04h BH=01h BL=01h: AR00 AR11 AR01-03 %s 0066h %02Xh' % (regs(0, 0x11, 1, 2, 3), bda(m, 0x66)))
    m.int10(0x05)                                       # B0B-13: 05h acts exactly as 04h
    got5 = [regs(1, 2, 3)]
    for bx in (0x0100, 0x0001, 0x0101, 0x0010):
        m.int10(0x0B00, bx=bx)
        got5.append(regs(1, 2, 3))
    want5 = [(0x13, 0x15, 0x17), (0x12, 0x14, 0x16), (0x02, 0x04, 0x06), (0x03, 0x05, 0x07), (0x13, 0x15, 0x17)]
    check(got5 == want5, 'mode 05h (B0B-13): AR01-03 after the mode set, BH=01h BL=00h, BH=00h BL=01h, '
          'BH=01h BL=01h, BH=00h BL=10h: %s, expected %s as in 04h' % (got5, want5))
    m.int10(0x04)
    m.int10(0x0B00, bx=0x0101)
    before = (regs(*range(0x15)), bda(m, 0x66))
    m.int10(0x0B00, bx=0x0207)
    check((regs(*range(0x15)), bda(m, 0x66)) == before, 'mode 04h BH=02h changed something')
    m.int10(0x06)
    a00, a11 = regs(0, 0x11)
    m.int10(0x0B00, bx=0x000A)
    check(regs(1) == (0x12,) and regs(0, 0x11) == (a00, a11),
          'mode 06h BH=00h BL=0Ah: AR01 %02Xh (not 12h), AR00 AR11 %s (were %s)' % (regs(1)[0], regs(0, 0x11), (a00, a11)))
    m.int10(0x0D)
    a01 = regs(1)
    m.int10(0x0B00, bx=0x0009)
    m.int10(0x0B00, bx=0x0101)
    check(regs(0, 0x11) == (0x11, 0x11) and regs(1) == a01 and bda(m, 0x66) & 0x3F == 0x29,
          'mode 0Dh: AR00 AR11 %s AR01 %02Xh 0066h %02Xh' % (regs(0, 0x11), regs(1)[0], bda(m, 0x66)))


def dac_wrap(m: Machine) -> list[str]:
    """t_int10_edges, AX=1012h past entry FFh (B1012-2): 32 entries from F0h in one run go on at 00h
    after FFh; 272 entries from 00h (the entry by entry path, CX > 256) leave entries 00h-0Fh with the
    last 16 triples; with grey summing on, the 16 entries after FFh are grey."""
    m.int10(0x0003)
    err = []
    tab = bytes(((i * 3 + k) * 5 + 1) & 0x3F for i in range(272) for k in range(3))
    m.mu.mem_write(0x6000, tab)
    m.int10(0x1012, bx=0xF0, cx=32, dx=0x6000)
    want = {(0xF0 + i) & 0xFF: list(tab[3 * i:3 * i + 3]) for i in range(32)}
    bad = [e for e, v in want.items() if m.dac[e] != v]
    if bad:
        err.append('AX=1012h BX=F0h CX=32: entries %s not the table\'s' % ' '.join('%02X' % e for e in bad[:6]))
    m.int10(0x1012, bx=0, cx=272, dx=0x6000)
    want = {i & 0xFF: list(tab[3 * i:3 * i + 3]) for i in range(16, 272)}
    bad = [e for e, v in want.items() if m.dac[e] != v]
    if bad:
        err.append('AX=1012h BX=0 CX=272: entries %s not the table\'s' % ' '.join('%02X' % e for e in bad[:6]))
    m.int10(0x1200, bx=0x33)                            # grey summing on
    m.int10(0x1012, bx=0xF0, cx=32, dx=0x6000)
    m.int10(0x1201, bx=0x33)
    bad = [e for e in range(16) if len(set(m.dac[e])) != 1]
    if bad:
        err.append('AX=1012h with grey summing past FFh: entries %s not grey' % ' '.join('%02X' % e for e in bad))
    m.int10(0x0003)
    return err


def t_dac_block_wrap(c: Ctx) -> str:
    """A path no other test runs (issue #331): AX=1012h with a count past entry FFh (dac_wrap)."""
    err = dac_wrap(c.machine())
    check(not err, '; '.join(err[:4]))
    return 'AX=1012h past FFh'


DAC_PORTS = (0x3C7, 0x3C8, 0x3C9)


class DacPorts(Machine):
    """Machine that logs each access to the DAC ports with SR01 at that moment (dlog: port, SR01), for
    B10-13. The unicorn hooks hold the bound methods from __init__, so the logging is in overrides."""

    def __init__(self, rom: bytes) -> None:
        self.dlog: list[tuple[int, int]] = []
        super().__init__(rom)

    def _in(self, uc: Any, port: int, size: int, ud: Any) -> int:
        if port in DAC_PORTS:
            self.dlog.append((port, self.r['seq'].get(1, 0)))
        return super()._in(uc, port, size, ud)

    def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        if port in DAC_PORTS:
            self.dlog.append((port, self.r['seq'].get(1, 0)))
        super()._out(uc, port, size, val, ud)


def sr01_writes(m: Machine) -> int:
    """The SR01 writes in m's write log."""
    return sum(1 for w in m.wlog or [] if w[:2] == ('SR', 1))


def t_dac_screen_off(c: Ctx) -> str:
    """B10-13 (decision DAC-BLANK, issue #368): AX=1012h, 1017h and 101Bh with CX = 1 and 256 make every
    access to 3C7h, 3C8h and 3C9h with the screen off (SR01 bit 5 = 1), with the screen on and off before
    (AH=12h BL=36h AL=00h, 01h), and leave SR01 and the sequencer index as found (CONV-9). With CX = 0
    the three, and AX=1010h and 1015h, write no SR01."""
    m = DacPorts(c.rom)
    m.post()
    m.int10(0x0003)
    m.mu.mem_write(0x21000, bytes((i * 7 + k) & 0x3F for i in range(256) for k in range(3)))
    seq, n = m.r['seq'], 0
    for screen in (0, 1):
        m.int10(0x1200 | screen, bx=0x36)
        for ax in (0x1012, 0x1017, 0x101B):
            for cx in (1, 256, 0):
                m.r['si'] = 0x03                        # a program's sequencer index
                before = seq.get(1, 0)
                m.dlog, m.wlog = [], []
                m.int10(ax, bx=0x10, cx=cx, es=0x2000, dx=0x1000)
                on = sum(1 for _, s in m.dlog if not s & 0x20)
                what = 'AX=%04Xh CX=%d, screen %s' % (ax, cx, 'off' if screen else 'on')
                if cx:
                    check(m.dlog and not on, '%s: %d of %d DAC accesses with the screen on (B10-13)'
                          % (what, on, len(m.dlog)))
                else:
                    check(not sr01_writes(m), '%s: SR01 written (B10-13: CX = 0 changes nothing)' % what)
                check(seq.get(1, 0) == before and m.r['si'] == 0x03, '%s: SR01 %02Xh (was %02Xh), sequencer'
                      ' index %02Xh (was 03h)' % (what, seq.get(1, 0), before, m.r['si']))
                n += 1
        for ax, bx, cx, dx in ((0x1010, 0x05, 0x0102, 0x0300), (0x1015, 0x05, 0, 0)):
            m.wlog = []
            m.int10(ax, bx=bx, cx=cx, dx=dx)
            check(not sr01_writes(m), 'AX=%04Xh wrote SR01 (B10-13)' % ax)
    m.wlog = None
    m.int10(0x1200, bx=0x36)
    m.int10(0x0003)
    return '%d block calls, screen on and off before' % n


def t_dac_mono_grey(c: Ctx) -> str:
    """B10-15 (decision DAC-MONO, issue #368): with 0040:0089h bit 2 (monochrome display) set and bit 1
    clear, AX=1010h and 1012h (CX = 1 and 2, the block and the entry path) store red 63, 0, 0 as 19,
    19, 19, as with bit 1; with both clear as given. A mode set's palette (03h: entry 04h red 2Ah)
    does not follow bit 2. The wrap past FFh of AX=1017h and 101Bh (B1017-2, B101B-3): BX = F0h CX = 32
    reads and greys F0h-FFh, then 00h-0Fh; BX = 0 CX = 257 reads 00h again last."""
    m = c.machine()
    m.int10(0x0003)
    flags = bda(m, 0x89)
    m.mu.mem_write(0x21000, bytes((63, 0, 0, 63, 0, 0)))
    for bits, want in ((0x04, [19] * 3), (0x00, [63, 0, 0]), (0x02, [19] * 3), (0x06, [19] * 3)):
        m.mu.mem_write(0x489, bytes((flags & ~0x06 | bits,)))
        m.int10(0x1010, bx=0x20, cx=0x0000, dx=0x3F00)
        got = [m.dac[0x20]] + [None]
        for cx in (1, 2):
            m.int10(0x1012, bx=0x21, cx=cx, es=0x2000, dx=0x1000)
            got.append(m.dac[0x21 + cx - 1])
        bad = [g for g in got if g is not None and g != want]
        check(not bad, '0089h bits 2-1 = %d%d: AX=1010h/1012h stored %s, expected %s (B10-15)'
              % (bits >> 2 & 1, bits >> 1 & 1, bad[0] if bad else '', want))
    m.mu.mem_write(0x489, bytes((flags & ~0x06 | 0x04,)))
    m.int10(0x0003)
    check(m.dac[4] == [0x2A, 0, 0], 'mode 03h with 0089h bit 2: entry 04h %s, expected 2A 00 00' % m.dac[4])
    m.mu.mem_write(0x489, bytes((flags,)))
    m.mu.mem_write(0x21000, bytes((i * 7 + k * 20) & 0x3F for i in range(256) for k in range(3)))
    m.int10(0x1012, bx=0, cx=256, es=0x2000, dx=0x1000)
    dac = [list(e) for e in m.dac[:256]]
    m.int10(0x1017, bx=0xF0, cx=32, es=0x2000, dx=0x2000)
    check(m.mem(0x22000, 96) == bytes(v for i in range(32) for v in dac[(0xF0 + i) & 0xFF]),
          'AX=1017h BX=F0h CX=32: not entries F0h-FFh, 00h-0Fh (B1017-2)')
    m.int10(0x1017, bx=0, cx=257, es=0x2000, dx=0x2000)
    check(m.mem(0x22000 + 768, 3) == bytes(dac[0]), 'AX=1017h BX=0 CX=257: the last triple is not entry 00h')
    m.int10(0x101B, bx=0xF0, cx=32)
    grey = [e for e in list(range(0xF0, 0x100)) + list(range(0x10)) if len(set(m.dac[e])) != 1]
    kept = [e for e in range(0x10, 0xF0) if list(m.dac[e]) != dac[e]]
    check(not grey and not kept, 'AX=101Bh BX=F0h CX=32: entries %s not grey, %s changed (B101B-3)'
          % (grey[:4], kept[:4]))
    m.int10(0x0003)
    return '1010h and 1012h grey with bit 2; 1017h and 101Bh past FFh'


def t_palette_page_from_registers(c: Ctx) -> str:
    """AX=101Ah reads the live registers after AX=1000h changes them (B101A-1, B101A-2)."""
    m = c.machine()
    m.int10(0x0003)
    mode = m.r['atc'][0x10] & 0x7F
    for paging, expected in ((0, 0x0200), (0x80, 0x0B01), (0, 0x0200)):
        m.int10(0x1000, bx=((mode | paging) << 8) | 0x10)
        m.int10(0x1000, bx=0x0B14)
        check(m.r['atc'][0x14] & 0x0F == 0x0B, 'AX=1000h did not set AR14 to 0Bh')
        bx = m.int10(0x101A)['bx']
        check(bx == expected, f'AX=101Ah with AR10 bit 7 = {paging >> 7}, AR14=0Bh: BX={bx:04X}h, expected {expected:04X}h')
    return 'four and sixteen pages after AX=1000h'


def t_dac_high_byte(c: Ctx) -> str:
    """For each DAC call in B10-14, BH does not affect the operation and BX is preserved."""
    m = c.machine()

    def invoke(ax: int, bx: int) -> tuple[bytes, bytes, int, int]:
        m.int10(0x0003)
        m.mu.mem_write(0x20300, bytes((63, 0, 0, 1, 2, 3)) + b'\xEE')
        m.dac[0xFF] = [63, 0, 0]
        m.dac[0] = [6, 7, 8]
        if ax in (0x1012, 0x1017):
            r = m.int10(ax, bx=bx, cx=2, dx=0x300, es=0x2000)
        elif ax == 0x101B:
            r = m.int10(ax, bx=bx, cx=2)
        else:
            r = m.int10(ax, bx=bx, cx=0x0203, dx=0x0100)
        check(r['bx'] == bx, f'AX={ax:04X}h changed BX={bx:04X}h to {r["bx"]:04X}h')
        return m.dac_bytes(), m.mem(0x20300, 7), r['cx'], r['dx']

    for ax in (0x1010, 0x1012, 0x1015, 0x1017, 0x101B):
        expected = invoke(ax, 0x00FF)
        for bh in (1, 0xFF):
            check(invoke(ax, (bh << 8) | 0xFF) == expected,
                  f'AX={ax:04X}h BH={bh:02X}h changed the DAC, buffer or returned CX/DX')
    return 'five DAC calls ignore BH for addressing and preserve BX'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.palette.mode_defaults', t_vga_palettes, 'cga ega vga emu cleanroom clean'),
    ('bios.palette.ah10', RomTest(t_int10_palette), 'rom emu cleanroom clean'),
    ('bios.palette.page_from_registers', t_palette_page_from_registers, 'vga emu cleanroom clean'),
    ('bios.palette.dac_high_byte', t_dac_high_byte, 'vga emu cleanroom clean'),
    ('bios.palette.cga_ah0b', t_int10_cga_palette, 'vga emu cleanroom clean'),
    ('bios.palette.dac_block_wrap', t_dac_block_wrap, 'vga emu cleanroom clean'),
    ('bios.palette.dac_screen_off', t_dac_screen_off, 'vga emu cleanroom clean'),
    ('bios.palette.dac_mono_grey', t_dac_mono_grey, 'vga emu cleanroom clean'),
]
