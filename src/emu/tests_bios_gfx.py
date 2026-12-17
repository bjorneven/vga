"""tests_bios_gfx.py - bios.gfx: graphics output.

AH=0Ch/0Dh pixels and the text calls in the standard graphics modes 04h-06h and 0Dh-13h.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.gfx.pixel
      AH=0Ch/0Dh: write and read pixels in every graphics mode, XOR, page 1 in mode 0Dh
  bios.gfx.text
      AH=06h-0Ah, 0Eh, 13h and AH=05h pages in every graphics mode; CGA: both halves of
      B800h, codes 80h-FFh from INT 1Fh
  bios.gfx.page0
      AH=09h in the one-page graphics modes 04h, 05h, 06h, 11h, 12h and 13h writes at the cursor of
      page 0 whatever BH holds, and nowhere else (B09-1, B09-10): with page 0's cursor at row 2 column 3,
      page 1's at 5/7 and page 2's at 10/11, BH = 01h and 02h draw the cell at 2/3 only, and AH=08h with
      the same BH reads it back there (project choice, gfx_cursor). Mode 13h: the background pixels take
      colour BH (01h, 05h), the glyph's colour BL (B09-13); AH=0Eh still draws its background in colour 0.
      Issue #189 group F.
  bios.gfx.mono_colour
      AH=09h/0Ah in 06h and 11h: BL bits 6-0 do not count, the foreground 1 or 0Fh (B09-12)
  bios.gfx.mode_12h
      AX=0012h (640x480, 16 colours): AH=0Fh, the BIOS data (80x30,
      8x16 cells, page length A000h, 0065h and 0066h left as they were (5Ah put in, B0B-8), cursor
      shape 0), MISC E3h, the four planes cleared, INT 43h at the ROM
      8x16 font; AH=09h draws the glyph in colour BL (CX cells,
      background 0, the cursor kept), BL bit 7 XORs it away again;
      AH=0Eh draws and moves the cursor, a line feed on the last row
      scrolls the screen up; AH=06h fills a window with colour BH
      (FFh in its planes, 00h in the others, nothing outside), and
      AH=06h/07h scroll it; AH=13h draws a string, which AH=08h reads
      back (00h from a blank cell); SR02, GR03, GR05, GR08 and the
      indexes come back as the caller left them
  bios.gfx.mode_13h
      AX=0013h (320x200, 256 colours): AH=0Fh, the BIOS data (40x25,
      8x8 cells, page length 2000h, 0065h and 0066h left as they were (5Ah put in, B0B-8), cursor
      shape 0), MISC 63h, SR04 0Eh (chain 4), video memory cleared,
      INT 43h at the ROM 8x8 font, all 256 DAC entries = Ferraro
      Table 8.14 (read from the cleared extract, not from the ROM);
      grey summing makes entry 20h grey, palette loading off keeps
      the DAC; AH=09h draws in the 8-bit colour BL (no XOR), AH=0Eh
      draws and scrolls on the last row, AH=06h/07h fill with BH and
      scroll, AH=08h reads a character back (00h from a blank cell)
  bios.gfx.string_attributes
      AH=13h with attribute bytes in the string (AL = 2, 3) in the graphics modes 12h and 13h
      (issue #331: a path no other test ran)
"""
from __future__ import annotations
import os, struct
from typing import Callable

from unicorn.x86_const import UC_X86_REG_AX, UC_X86_REG_EBP, UC_X86_REG_ES
from vgaemu import Machine
from testkit import Ctx, MODES, Recorder, RomCtx, RomTest, Skip, TestFn, bda, check, i10x


# the graphics modes: their colours (the highest colour value), pages, and the colour bits AH=0Dh
# returns of a value written (2 bits in 04h/05h, 1 in 06h, 4 planes in 0Dh-12h, 8 bits in 13h)
GFX_MODES = {0x04: (3, 1, 0x03), 0x05: (3, 1, 0x03), 0x06: (1, 1, 0x01), 0x0D: (15, 8, 0x0F),
             0x0E: (15, 4, 0x0F), 0x0F: (5, 2, 0x0F), 0x10: (15, 2, 0x0F), 0x11: (1, 1, 0x0F),
             0x12: (15, 1, 0x0F), 0x13: (255, 1, 0xFF)}


def t_int10_pixel(c: Ctx) -> None:
    """AH=0Ch writes and AH=0Dh reads pixels in every graphics mode (B0C-1 to B0C-6, B0D-1, B0D-2):
    at three places, the colour bits the mode keeps (0Dh-12h: 4 planes, B0C-4; 04h/05h: 2 bits,
    06h: 1 bit, B0C-3; 13h: 8 bits, B0C-2), AL bit 7 XORing the colour in (B0C-5, not in 13h), the
    neighbours of a pixel unchanged, and page BH in mode 0Dh (B0C-6, B0D-2). In mode 03h both do
    nothing (B0C-7: not defined there; the project's choice is no change)."""
    m = c.machine()
    for mode, (top, pages, bits) in GFX_MODES.items():
        _, _, _, _, w, h, _, _ = MODES[mode]
        m.int10(mode)
        check(bda(m, 0x49) == mode, 'mode %02Xh was not set' % mode)
        for x, y, col in ((0, 0, 1), (w // 2 + 1, h // 3, top), (w - 1, h - 1, 2), (5, 7, 0xFE)):
            m.int10(0x0C00 | (col & 0x7F if mode != 0x13 else col), cx=x, dx=y)
            got = m.int10(0x0D00, cx=x, dx=y)['ax'] & 0xFF
            want = (col & 0x7F if mode != 0x13 else col) & bits
            check(got == want, 'mode %02Xh pixel %d,%d: wrote %02Xh, read %02Xh, not %02Xh' % (mode, x, y, col, got, want))
        for x in (4, 6):
            check(m.int10(0x0D00, cx=x, dx=7)['ax'] & 0xFF == 0, 'mode %02Xh: AH=0Ch at 5,7 changed %d,7' % (mode, x))
        if mode != 0x13:
            m.int10(0x0C00 | 0x80 | (3 & bits), cx=5, dx=7)
            got = m.int10(0x0D00, cx=5, dx=7)['ax'] & 0xFF
            want = (0x7E & bits) ^ (3 & bits)
            check(got == want, 'mode %02Xh XOR: read %02Xh, not %02Xh' % (mode, got, want))
    m.int10(0x0D)
    m.int10(0x0C05, bx=0x0100, cx=3, dx=4)
    check(m.int10(0x0D00, bx=0x0100, cx=3, dx=4)['ax'] & 0xFF == 5, 'mode 0Dh: the pixel of page 1 does not read back')
    check(m.int10(0x0D00, bx=0, cx=3, dx=4)['ax'] & 0xFF == 0, 'mode 0Dh: AH=0Ch on page 1 wrote page 0')
    m.int10(0x03)
    before = m.mem(0xB8000, 4000)
    r = m.int10(0x0D00, cx=3, dx=4)
    m.int10(0x0C0F, cx=3, dx=4)
    check(m.mem(0xB8000, 4000) == before and r['ax'] & 0xFFFF == 0x0D00, 'mode 03h: AH=0Ch/0Dh changed something')


def t_int10_gfx_text(c: Ctx) -> None:
    """The text calls in every graphics mode (gfx.inc, gfx_cga.inc, gfx_planar.inc, gfx_256.inc): AH=0Eh
    draws at the cursor and moves it (B0E-1, B0E-4), and AH=08h reads the characters back (B08-2);
    AH=09h with a count draws to the right and leaves the cursor (B09-1, B09-9); written twice with
    BL bit 7 the cell is blank again (B09-7, not in 13h); AH=06h/07h move a character up and down a
    row (B06-6) and blank what comes in (AH=08h reads 00h, B08-4); AH=0Eh at the end of the last row
    wraps and scrolls (B0E-5, B0E-10); AH=13h writes a string and leaves the cursor after it (B13-6,
    B13-7). CGA: a glyph's 8 lines go to both halves of B800h (Ferraro 7.4.3), and codes 80h-FFh come
    from INT 1Fh (B09-5, B08-3: a pattern of our own installed there). Pages: in 0Dh, 0Eh and 10h
    AH=09h and 08h use page BH (B09-10), and AH=05h sets the active page, 0040:004Eh and the start
    address in bytes (B05-1), where AH=0Eh then writes (B0E-2)."""
    m = c.machine()
    for mode, (top, pages, bits) in GFX_MODES.items():
        m.int10(mode)
        cols, last = bda(m, 0x4A, 2), bda(m, 0x84)
        col = 0x0F if mode == 0x13 else top
        def at(row: int, column: int, page: int = 0) -> int:
            m.int10(0x0200, bx=page << 8, dx=(row << 8) | column)
            return m.int10(0x0800, bx=page << 8)['ax'] & 0xFF
        for ch in b'Hi':
            m.int10(0x0E00 | ch, bx=col)
        check(bda(m, 0x50, 2) == 0x0002, 'mode %02Xh AH=0Eh: cursor %04X, not 0002' % (mode, bda(m, 0x50, 2)))
        check((at(0, 0), at(0, 1)) == (0x48, 0x69), 'mode %02Xh AH=0Eh, 08h: read %02Xh %02Xh, not H i' % (mode, at(0, 0), at(0, 1)))
        m.int10(0x0200, dx=0x0203)
        m.int10(0x0941, bx=col, cx=3)
        check(bda(m, 0x50, 2) == 0x0203, 'mode %02Xh AH=09h moved the cursor' % mode)
        check([at(2, k) for k in (2, 3, 4, 5, 6)] == [0, 0x41, 0x41, 0x41, 0], 'mode %02Xh AH=09h CX=3: row 2 reads %s'
              % (mode, [hex(at(2, k)) for k in range(2, 7)]))
        if mode != 0x13:
            m.int10(0x0200, dx=0x0300)
            for _ in range(2):
                m.int10(0x0A5A, bx=0x80 | col, cx=1)
            check(at(3, 0) == 0, 'mode %02Xh AH=0Ah XOR twice: the cell reads %02Xh, not 00h' % (mode, at(3, 0)))
        m.int10(0x0200, dx=0x0405)
        m.int10(0x0958, bx=col, cx=1)
        m.int10(0x0601, cx=0, dx=(last << 8) | (cols - 1))
        check((at(3, 5), at(4, 5)) == (0x58, 0), 'mode %02Xh AH=06h: X read %02Xh %02Xh' % (mode, at(3, 5), at(4, 5)))
        m.int10(0x0702, cx=0, dx=(last << 8) | (cols - 1))
        got = (at(1, 5), at(3, 5), at(5, 5), at(0, 0))      # rows 0-1 come in blank; A (row 1) and X down 2
        check(got == (0, 0x41, 0x58, 0), 'mode %02Xh AH=07h: read %s' % (mode, ' '.join('%02Xh' % x for x in got)))
        m.int10(0x0200, dx=(last << 8) | (cols - 1))
        m.int10(0x0E51, bx=col)
        m.int10(0x0E52, bx=col)
        check(bda(m, 0x50, 2) == (last << 8) | 1 and at(last, 0) == 0x52 and at(last - 1, cols - 1) == 0x51,
              'mode %02Xh AH=0Eh at the end of the last row: no wrap and scroll' % mode)
        m.mu.mem_write(0x7000, b'AB\r\nC')
        m.int10(0x1301, bx=col, cx=5, dx=0x0700, es=0x0700, bp=0)
        cursor = bda(m, 0x50, 2)                            # before at() moves it
        got13 = (at(7, 0), at(7, 1), at(8, 0))
        check(got13 == (0x41, 0x42, 0x43) and cursor == 0x0801,
              'mode %02Xh AH=13h: read %02Xh %02Xh %02Xh, cursor %04X' % ((mode,) + got13 + (cursor,)))
        if mode in (0x04, 0x05, 0x06):
            glyph = bytes([0x81, 0x42, 0x24, 0x18, 0x18, 0x24, 0x42, 0x81])
            m.mu.mem_write(0x7800, glyph)
            old1f = m.mem(0x7C, 4)
            m.mu.mem_write(0x7C, struct.pack('<HH', 0x7800, 0))     # INT 1Fh: code 80h is the glyph
            m.int10(mode)
            m.int10(0x0980, bx=1, cx=1)
            lines = [m.mem(0xB8000 + (k & 1) * 0x2000 + (k >> 1) * 80, 1 if mode == 6 else 2) for k in range(8)]
            if mode == 6:
                want = [bytes([g]) for g in glyph]
            else:
                def spread(n: int) -> int:
                    return sum(((n >> b) & 1) << (2 * b) for b in range(4))
                want = [bytes([spread(g >> 4), spread(g & 15)]) for g in glyph]
            check(lines == want, 'mode %02Xh code 80h from INT 1Fh in colour 1: lines %s, not %s'
                  % (mode, ' '.join(x.hex() for x in lines), ' '.join(x.hex() for x in want)))
            check(at(0, 0) == 0x80, 'mode %02Xh AH=08h: the INT 1Fh glyph reads %02Xh, not 80h' % (mode, at(0, 0)))
            m.mu.mem_write(0x7C, old1f)
        if pages > 1:
            m.int10(mode)
            m.int10(0x0200, bx=0x0100, dx=0x0102)
            m.int10(0x0950, bx=0x0100 | col, cx=1)
            check((at(1, 2, 1), at(1, 2, 0)) == (0x50, 0), 'mode %02Xh AH=09h BH=1: pages read %02Xh %02Xh'
                  % (mode, at(1, 2, 1), at(1, 2, 0)))
            m.int10(0x0501)
            size = bda(m, 0x4C, 2)
            cr = m.r['crtc']
            check((bda(m, 0x62), bda(m, 0x4E, 2), cr.get(0x0C, 0) << 8 | cr.get(0x0D, 0)) == (1, size, size),
                  'mode %02Xh AH=05h 1: page %d start %04X CR0C/0D %04X, page length %04X'
                  % (mode, bda(m, 0x62), bda(m, 0x4E, 2), cr.get(0x0C, 0) << 8 | cr.get(0x0D, 0), size))
            m.int10(0x0200, bx=0x0100, dx=0x0300)
            m.int10(0x0E54, bx=col)
            check((at(3, 0, 1), at(3, 0, 0)) == (0x54, 0), 'mode %02Xh AH=0Eh on active page 1: pages read %02Xh %02Xh'
                  % (mode, at(3, 0, 1), at(3, 0, 0)))


def t_int10_gfx_page0(c: Ctx) -> None:
    """AH=09h in the one-page graphics modes 04h, 05h, 06h, 11h, 12h and 13h writes at the cursor of
    page 0 whatever BH holds, and nowhere else (B09-1, B09-10): with page 0's cursor at row 2 column 3,
    page 1's at 5/7 and page 2's at 10/11, BH = 01h and 02h draw the cell at 2/3 only, and AH=08h with
    the same BH reads it back there (project choice, gfx_cursor). Mode 13h: the background pixels take
    colour BH (01h, 05h), the glyph's colour BL (B09-13); AH=0Eh still draws its background in colour 0.
    Issue #189 group F."""
    m = c.machine()
    for mode in (0x04, 0x05, 0x06, 0x11, 0x12, 0x13):
        for bh in (0x01, 0x02, 0x05):
            m.int10(mode)
            for page, pos in ((0, 0x0203), (1, 0x0507), (2, 0x0A0B)):
                m.int10(0x0200, bx=page << 8, dx=pos)
            before = m.mem(0xA0000, 0x10000) + m.mem(0xB8000, 0x4000)
            m.int10(0x0941, bx=bh << 8 | 0x03, cx=1)
            after = m.mem(0xA0000, 0x10000) + m.mem(0xB8000, 0x4000)
            if mode == 0x13:
                seg, off = struct.unpack('<HH', m.mem(0x10C, 4))[::-1]
                glyph = m.mem(seg * 16 + off + 0x41 * 8, 8)
                want = bytes(0x03 if g << b & 0x80 else bh for g in glyph for b in range(8))
                cell = b''.join(m.mem(0xA0000 + (2 * 8 + k) * 320 + 3 * 8, 8) for k in range(8))
                check(cell == want, 'mode 13h AH=09h BL=03h BH=%02Xh: the cell at 2/3 is %s, not %s (B09-13)'
                      % (bh, cell.hex(), want.hex()))
                changed = [k for k in range(0x10000) if before[k] != after[k]]
                inside = all(2 * 8 <= k // 320 < 3 * 8 and 3 * 8 <= k % 320 < 4 * 8 for k in changed)
                check(inside, 'mode 13h AH=09h BH=%02Xh wrote outside the cell at 2/3 (B09-10)' % bh)
                continue
            m.int10(0x0200, dx=0x0203)
            read = m.int10(0x0800, bx=bh << 8)['ax'] & 0xFF
            m.int10(mode)
            m.int10(0x0200, dx=0x0203)
            m.int10(0x0941, bx=0x0003, cx=1)
            page0 = m.mem(0xA0000, 0x10000) + m.mem(0xB8000, 0x4000)
            check(after == page0, 'mode %02Xh AH=09h BH=%02Xh: not the cell at the cursor of page 0 only (B09-10)'
                  % (mode, bh))
            check(read == 0x41, 'mode %02Xh AH=08h BH=%02Xh at 2/3: %02Xh, not 41h' % (mode, bh, read))
    m.int10(0x13)
    m.int10(0x0E41, bx=0x0003)
    cell = b''.join(m.mem(0xA0000 + k * 320, 8) for k in range(8))
    check(set(cell) == {0x00, 0x03}, 'mode 13h AH=0Eh BL=03h: the cell holds %s, not colours 00h and 03h'
          % sorted(set(cell)))


def t_int10_mono_colour(c: Ctx) -> None:
    """AH=09h in the 2-colour modes 06h and 11h (B09-12): BL bits 6-0 do not change the drawing, so a
    character written with BL = 00h, 01h or 02h shows and AH=08h reads it back; its pixels (AH=0Dh)
    are the foreground, 1 in 06h and 0Fh in 11h (every plane), or 0. BL = 81h at the same cell XORs
    the same foreground away (B09-7), and AH=0Ah draws as AH=09h (B0A-2). Issue #88."""
    m = c.machine()
    for mode, fg in ((0x06, 0x01), (0x11, 0x0F)):
        height = 8 if mode == 0x06 else 16
        for ah, bl in ((0x09, 0x00), (0x09, 0x01), (0x09, 0x02), (0x0A, 0x00), (0x09, 0x7E)):
            m.int10(mode)
            m.int10(0x0200, dx=0)
            m.int10((ah << 8) | 0x41, bx=bl, cx=1)
            m.int10(0x0200, dx=0)
            got = m.int10(0x0800)['ax'] & 0xFF
            check(got == 0x41, 'mode %02Xh AH=%02Xh BL=%02Xh: AH=08h reads %02Xh, not 41h' % (mode, ah, bl, got))
            pix = {m.int10(0x0D00, cx=x, dx=y)['ax'] & 0xFF for y in range(height) for x in range(8)}
            check(pix == {0, fg}, 'mode %02Xh AH=%02Xh BL=%02Xh: pixel values %s, not 00h and %02Xh'
                  % (mode, ah, bl, ' '.join('%02Xh' % v for v in sorted(pix)), fg))
            m.int10(0x0941, bx=0x81, cx=1)
            m.int10(0x0200, dx=0)
            got = m.int10(0x0800)['ax'] & 0xFF
            check(got == 0, 'mode %02Xh BL=%02Xh then 81h: AH=08h reads %02Xh, not 00h' % (mode, bl, got))


def mode12(m: Recorder) -> None:
    """The checks of t_int10_mode12 (its entry in the module docstring)."""
    m.planes = [b'\x55' * 0x10000] * 4           # not 0: the mode set must clear the planes
    m.mu.mem_write(0x465, b'\x5A\x5A')         # the mode set leaves 0065h and 0066h (B0B-8)
    m.far_call(b'\xB8\x12\x00\xCD\x10\xB4\x0F\xCD\x10\xF4')   # mov ax,0012h ; int 10h ; mov ah,0Fh ; int 10h
    ax = m.mu.reg_read(UC_X86_REG_AX)
    if ax == 0x0F12:
        raise Skip('no mode 12h yet (AH=00h came back as given)')
    check(ax == 0x5012, 'AH=0Fh after AX=0012h: AX %04X, expected 5012h' % ax)

    def bda(a: int, n: int = 1) -> int:
        """The BIOS data at 0040:a, n bytes."""
        return int.from_bytes(m.mem(0x400 + a, n), 'little')

    got = (bda(0x4A, 2), bda(0x84), bda(0x85, 2), bda(0x4C, 2), bda(0x65), bda(0x66), bda(0x60, 2),
           bda(0x10) & 0x30, m.r['misc'])
    want = (80, 29, 16, 0xA000, 0x5A, 0x5A, 0, 0x20, 0xE3)
    check(got == want, 'columns, last row, height, page length, 0065h, 0066h, cursor shape, '
          'equipment, MISC: %s, expected %s' % (['%X' % v for v in got], ['%X' % v for v in want]))
    check(all(m.planes[p][i] == 0 for p in range(4) for i in range(0, 0x10000, 0x101)),
          'the planes are not cleared')
    off, seg = struct.unpack('<HH', m.mem(0x10C, 4))
    font = m.mem(seg * 16 + off, 4096)
    check(seg == 0xC000 and font[0x41 * 16:0x42 * 16] != bytes(16),
          'INT 43h %04X:%04X is not the ROM 8x16 font' % (seg, off))

    def cell(p: int, row: int, col: int) -> bytes:
        """The 16 bytes of plane p in the cell at row, column (80 bytes a line, 16 lines a row)."""
        return bytes(m.planes[p][row * 1280 + col + 80 * i] for i in range(16))

    def drawn(row: int, col: int, ch: int, colour: int) -> bool:
        """The cell holds glyph ch in colour, on colour 0."""
        g = font[ch * 16:ch * 16 + 16]
        return all(cell(p, row, col) == (g if colour >> p & 1 else bytes(16)) for p in range(4))

    def solid(row: int, col: int, colour: int) -> bool:
        """Every pixel of the cell has colour."""
        return all(cell(p, row, col) == (b'\xFF' if colour >> p & 1 else b'\x00') * 16 for p in range(4))

    def bl(v: int) -> bytes:
        """mov bl, v"""
        return bytes([0xB3, v])

    # AH=09h: 'A' in colour 0Eh, 3 cells from row 2 column 3, the first over a cell of colour 0Fh
    # (its background must become 0); the cursor does not move
    for p in range(4):
        for i in range(16):
            m.planes[p][2 * 1280 + 3 + 80 * i] = 0xFF
    m.far_call(i10x(0x02, dx=0x0203) + bl(0x0E) + i10x(0x09, al=0x41, cx=3) + b'\xF4')
    check(all(drawn(2, col, 0x41, 0x0E) for col in (3, 4, 5)), 'AH=09h: the cells are not glyph 41h in 0Eh')
    check(solid(2, 6, 0), 'AH=09h drew past CX cells')
    check(m.mem(0x450, 2) == b'\x03\x02', 'AH=09h moved the cursor: %r' % m.mem(0x450, 2))
    # BL bit 7: XOR, so the same glyph in 8Eh takes it away again
    m.far_call(bl(0x8E) + i10x(0x09, al=0x41, cx=1) + b'\xF4')
    check(solid(2, 3, 0), 'AH=09h BL=8Eh did not XOR the glyph away')
    # the caller's SR02 = 05h, GR03 = 08h, GR05 = 00h, GR08 = 0Fh and the indexes 04h, 06h come
    # back: mov dx,3C4h ; mov ax,0502h ; out dx,ax ; mov al,04h ; out dx,al ; mov dx,3CEh ;
    # mov ax,0803h ; out dx,ax ; mov ax,0F08h ; out dx,ax ; mov al,06h ; out dx,al
    m.far_call(b'\xBA\xC4\x03\xB8\x02\x05\xEF\xB0\x04\xEE\xBA\xCE\x03\xB8\x03\x08\xEF'
               b'\xB8\x08\x0F\xEF\xB0\x06\xEE' + bl(0x01) + i10x(0x09, al=0x42, cx=1) + b'\xF4')
    sr, gc = m.r['seq'], m.r['gc']
    left = (sr.get(2, 0), gc.get(3, 0), gc.get(5, 0), gc.get(8, 0), m.r['si'], m.r['gi'])
    check(left == (0x05, 0x08, 0x00, 0x0F, 0x04, 0x06), 'AH=09h left SR02, GR03, GR05, GR08 and the '
          'indexes %s, expected 05 08 00 0F 04 06' % ' '.join('%02X' % v for v in left))
    # the mode's values again: SR02 = 0Fh, GR03 = 00h, GR08 = FFh
    m.far_call(b'\xBA\xC4\x03\xB8\x02\x0F\xEF\xBA\xCE\x03\xB8\x03\x00\xEF\xB8\x08\xFF\xEF\xF4')
    # AH=0Eh: 'H' in 0Fh at row 5 column 0, CR, LF, 'i' in 0Ch; the cursor follows
    m.far_call(i10x(0x02, dx=0x0500) + bl(0x0F) + i10x(0x0E, al=0x48) + i10x(0x0E, al=0x0D)
               + i10x(0x0E, al=0x0A) + bl(0x0C) + i10x(0x0E, al=0x69) + b'\xF4')
    check(drawn(5, 0, 0x48, 0x0F) and drawn(6, 0, 0x69, 0x0C), 'AH=0Eh: H and i are not drawn')
    check(m.mem(0x450, 2) == b'\x01\x06', 'AH=0Eh: cursor %r, expected row 6 column 1' % m.mem(0x450, 2))
    # a line feed on the last row scrolls the screen up: row 29 to row 28, row 29 colour 0
    m.far_call(i10x(0x02, dx=0x1D00) + bl(0x0F) + i10x(0x0E, al=0x5A) + i10x(0x0E, al=0x0A) + b'\xF4')
    check(drawn(28, 0, 0x5A, 0x0F) and solid(29, 0, 0), 'AH=0Eh LF on row 29 did not scroll')
    check(drawn(4, 0, 0x48, 0x0F), 'the scroll did not move row 5 to row 4')
    check(m.mem(0x450, 2) == b'\x01\x1D', 'AH=0Eh LF on the last row: cursor %r' % m.mem(0x450, 2))
    # AH=06h AL=0: rows 10-11, columns 5-6 in colour 04h; the cells around it stay
    m.far_call(i10x(0x02, dx=0x0A04) + bl(0x0F) + i10x(0x09, al=0x41, cx=1)
               + i10x(0x06, al=0, bh=0x04, cx=0x0A05, dx=0x0B06) + b'\xF4')
    check(all(solid(r, cl, 4) for r in (10, 11) for cl in (5, 6)), 'AH=06h AL=0 BH=04h: the window is not colour 4')
    check(drawn(10, 4, 0x41, 0x0F) and solid(12, 5, 0) and solid(10, 7, 0), 'AH=06h changed cells outside the window')
    # AH=07h AL=1 over rows 9-10, column 4: row 9 (colour 0) comes down over the 'A' of row 10,
    # and row 9 becomes colour 01h
    m.far_call(i10x(0x07, al=1, bh=0x01, cx=0x0904, dx=0x0A04) + b'\xF4')
    check(solid(9, 4, 1) and solid(10, 4, 0), 'AH=07h AL=1: rows 9-10 of column 4 are not colour 1, 0')
    # AH=06h AL=1 over rows 10-12, column 5: row 11 (colour 4) comes up, row 12 (colour 0) to
    # row 11, and row 12 becomes colour 02h
    m.far_call(i10x(0x06, al=1, bh=0x02, cx=0x0A05, dx=0x0C05) + b'\xF4')
    check(solid(10, 5, 4) and solid(11, 5, 0) and solid(12, 5, 2),
          'AH=06h AL=1: rows 10-12 of column 5 are not colour 4, 0, 2')
    # AH=13h AL=1: 'Ok' in colour 0Ah at row 20 column 70, the cursor left after it
    m.mu.mem_write(0x6000, b'Ok')
    m.far_call(b'\x31\xC0\x8E\xC0\xBD\x00\x60' + bl(0x0A) + i10x(0x13, al=1, cx=2, dx=0x1446) + b'\xF4')
    check(drawn(20, 70, ord('O'), 0x0A) and drawn(20, 71, ord('k'), 0x0A), 'AH=13h: the string is not drawn')
    check(m.mem(0x450, 2) == b'\x48\x14', 'AH=13h AL=1: cursor %r, expected row 20 column 72' % m.mem(0x450, 2))
    # AH=08h reads 'O' back (the colour does not matter), and 00h from a cell of colour 0 (B08-4)
    m.far_call(i10x(0x02, dx=0x1446) + i10x(0x08) + b'\xF4')
    check(m.mu.reg_read(UC_X86_REG_AX) & 0xFF == ord('O'), 'AH=08h: AL %02Xh, expected 4Fh'
          % (m.mu.reg_read(UC_X86_REG_AX) & 0xFF))
    m.far_call(i10x(0x02, dx=0x1400) + i10x(0x08, al=0x55) + b'\xF4')
    check(m.mu.reg_read(UC_X86_REG_AX) & 0xFF == 0, 'AH=08h on a blank cell: AL %02Xh, expected 00h'
          % (m.mu.reg_read(UC_X86_REG_AX) & 0xFF))


def t_int10_mode12(c: RomCtx) -> None:
    """AX=0012h (640x480, 16 colours): AH=0Fh, the BIOS data (80x30, 8x16 cells, page length A000h,
    0065h and 0066h left as they were (5Ah put in, B0B-8), cursor shape 0), MISC E3h, the four planes cleared, INT 43h at the
    ROM 8x16 font; AH=09h draws the glyph in colour BL (CX cells, background 0, the cursor kept),
    BL bit 7 XORs it away again; AH=0Eh draws and moves the cursor, a line feed on the last row
    scrolls the screen up; AH=06h fills a window with colour BH (FFh in its planes, 00h in the
    others, nothing outside), and AH=06h/07h scroll it; AH=13h draws a string, which AH=08h reads
    back (00h from a blank cell); SR02, GR03, GR05, GR08 and the indexes come back as the caller
    left them."""
    m, _ = c.hooked()
    try:
        mode12(m)
    finally:
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')   # back to mode 03h for the tests that follow


FERRARO_8_14 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cleanroom-facts/common/cleanroom/'
                            'primary-extracts/ferraro-table-8-14-color-register-defaults.md')


def ferraro_dac() -> list[list[int]]:
    """The 256 [red, green, blue] of Ferraro Table 8.14, from the cleared extract."""
    vals: list[int] = []
    for line in open(FERRARO_8_14):
        cells = [c.strip() for c in line.strip().strip('|').split('|')] if line.startswith('| ') else []
        for k in range(0, len(cells) - 1, 2):
            if cells[k].isdigit():
                vals += [int(v) for v in cells[k + 1].split()]
    assert len(vals) == 768
    return [vals[i:i + 3] for i in range(0, 768, 3)]


def mode13(m: Recorder) -> None:
    """The checks of t_int10_mode13 (its entry in the module docstring)."""
    # the ROM 8x8 font, from AX=1130h BH=03h: mov bh,03h ; mov ax,1130h ; int 10h
    m.far_call(b'\xB7\x03\xB8\x30\x11\xCD\x10\xF4')
    font8 = struct.pack('<HH', m.mu.reg_read(UC_X86_REG_EBP) & 0xFFFF, m.mu.reg_read(UC_X86_REG_ES))
    m.planes = [b'\x55' * 0x10000] * 4           # not 0: the mode set must clear video memory
    m.dac[0x20] = [1, 2, 3]
    m.mu.mem_write(0x465, b'\x5A\x5A')         # the mode set leaves 0065h and 0066h (B0B-8)
    m.far_call(b'\xB8\x13\x00\xCD\x10\xB4\x0F\xCD\x10\xF4')   # mov ax,0013h ; int 10h ; mov ah,0Fh ; int 10h
    ax = m.mu.reg_read(UC_X86_REG_AX)
    if ax == 0x0F13:
        raise Skip('no mode 13h yet (AH=00h came back as given)')
    check(ax == 0x2813, 'AH=0Fh after AX=0013h: AX %04X, expected 2813h' % ax)

    def bda(a: int, n: int = 1) -> int:
        """The BIOS data at 0040:a, n bytes."""
        return int.from_bytes(m.mem(0x400 + a, n), 'little')

    got = (bda(0x4A, 2), bda(0x84), bda(0x85, 2), bda(0x4C, 2), bda(0x65), bda(0x66), bda(0x60, 2),
           bda(0x10) & 0x30, m.r['misc'], m.r['seq'].get(4, 0))
    want = (40, 24, 8, 0x2000, 0x5A, 0x5A, 0, 0x20, 0x63, 0x0E)
    check(got == want, 'columns, last row, height, page length, 0065h, 0066h, cursor shape, '
          'equipment, MISC, SR04: %s, expected %s' % (['%X' % v for v in got], ['%X' % v for v in want]))
    check(all(m.planes[p][i] == 0 for p in range(4) for i in range(0, 16000, 7)),
          'video memory is not cleared')
    check(m.mem(0x10C, 4) == font8, 'INT 43h %r is not the ROM 8x8 font %r' % (m.mem(0x10C, 4), font8))
    want_dac = ferraro_dac()
    bad = [i for i in range(256) if list(m.dac[i]) != want_dac[i]]
    check(not bad, 'DAC entries differ from Ferraro Table 8.14: %s, first %02Xh = %s, expected %s'
          % (len(bad), bad[0], list(m.dac[bad[0]]), want_dac[bad[0]]) if bad else '')
    vram = 0xA0000                               # chain 4: the window shows the pixels, a byte each
    m.far_call(b'\xB7\x03\xB8\x30\x11\xCD\x10\xF4')   # AX=1130h BH=03h: the 8x8 font
    font = m.mem(m.mu.reg_read(UC_X86_REG_ES) * 16 + (m.mu.reg_read(UC_X86_REG_EBP) & 0xFFFF), 2048)

    def cell(row: int, col: int) -> bytes:
        """The 64 pixel bytes of the cell at row, column (320 bytes a line, 8 lines a row)."""
        return b''.join(m.mem(vram + (row * 8 + y) * 320 + col * 8, 8) for y in range(8))

    def drawn(row: int, col: int, ch: int, colour: int) -> bool:
        """The cell holds glyph ch in colour, on colour 0."""
        return cell(row, col) == bytes(colour if font[ch * 8 + y] << x & 0x80 else 0
                                       for y in range(8) for x in range(8))

    # AH=09h: 'A' in colour 8Fh (all 8 bits, no XOR: B09-8), 2 cells from row 2 column 3, the
    # first over pixels of colour 55h (the background must become 0); the cursor stays
    for y in range(8):
        m.mu.mem_write(vram + (16 + y) * 320 + 24, b'\x55' * 8)
    m.far_call(i10x(0x02, dx=0x0203) + bytes([0xB3, 0x8F]) + i10x(0x09, al=0x41, cx=2) + b'\xF4')
    check(drawn(2, 3, 0x41, 0x8F) and drawn(2, 4, 0x41, 0x8F) and cell(2, 5) == bytes(64),
          'AH=09h in mode 13h: the cells are not glyph 41h in 8Fh')
    check(m.mem(0x450, 2) == b'\x03\x02', 'AH=09h moved the cursor: %r' % m.mem(0x450, 2))
    # AH=0Eh 'Z' in 0Ch at row 24 column 0, then LF on the last row: the screen scrolls up, the
    # new row 24 is colour 0, the 'A' of row 2 moves to row 1
    m.far_call(i10x(0x02, dx=0x1800) + bytes([0xB3, 0x0C]) + i10x(0x0E, al=0x5A) + b'\xF4')
    check(drawn(24, 0, 0x5A, 0x0C), 'AH=0Eh in mode 13h: Z is not drawn')
    check(m.mem(0x450, 2) == b'\x01\x18', 'AH=0Eh in mode 13h: cursor %r' % m.mem(0x450, 2))
    m.far_call(bytes([0xB3, 0x0C]) + i10x(0x0E, al=0x0A) + b'\xF4')
    check(drawn(23, 0, 0x5A, 0x0C) and cell(24, 0) == bytes(64) and drawn(1, 3, 0x41, 0x8F),
          'AH=0Eh LF on the last row of mode 13h did not scroll')
    # AH=06h AL=0: rows 10-11, columns 5-6 filled with colour 9Ah (B06-7); the cells around stay
    m.far_call(i10x(0x06, al=0, bh=0x9A, cx=0x0A05, dx=0x0B06) + b'\xF4')
    check(all(cell(r, c) == b'\x9A' * 64 for r in (10, 11) for c in (5, 6)), 'AH=06h in mode 13h: window not 9Ah')
    check(cell(9, 5) == bytes(64) and cell(10, 7) == bytes(64), 'AH=06h in mode 13h changed cells outside')
    # AH=07h AL=1 over rows 10-12, column 5: row 10 comes down, row 10 becomes 21h
    m.far_call(i10x(0x07, al=1, bh=0x21, cx=0x0A05, dx=0x0C05) + b'\xF4')
    check(cell(10, 5) == b'\x21' * 64 and cell(11, 5) == b'\x9A' * 64 and cell(12, 5) == b'\x9A' * 64,
          'AH=07h AL=1 in mode 13h: rows 10-12 of column 5')
    # AH=08h reads 'A' back at row 1 column 3, and 00h from a blank cell
    m.far_call(i10x(0x02, dx=0x0103) + i10x(0x08) + b'\xF4')
    check(m.mu.reg_read(UC_X86_REG_AX) & 0xFF == 0x41, 'AH=08h in mode 13h: AL %02Xh, expected 41h'
          % (m.mu.reg_read(UC_X86_REG_AX) & 0xFF))
    m.far_call(i10x(0x02, dx=0x0300) + i10x(0x08, al=0x55) + b'\xF4')
    check(m.mu.reg_read(UC_X86_REG_AX) & 0xFF == 0, 'AH=08h on a blank cell in mode 13h: AL %02Xh'
          % (m.mu.reg_read(UC_X86_REG_AX) & 0xFF))
    # grey summing on (0040:0089h bit 1): entry 20h (0, 0, 63) is loaded as grey 7 (B12.33-2)
    m.mu.mem_write(0x489, bytes([m.mem(0x489, 1)[0] | 0x02]))
    m.far_call(b'\xB8\x13\x00\xCD\x10\xF4')
    check(list(m.dac[0x20]) == [7, 7, 7], 'grey summing: DAC entry 20h %s, expected 7, 7, 7' % list(m.dac[0x20]))
    # default palette loading off (bit 3): the DAC is kept (B12.31-2)
    m.mu.mem_write(0x489, bytes([m.mem(0x489, 1)[0] & ~0x02 | 0x08]))
    m.dac[0x20] = [1, 2, 3]
    m.far_call(b'\xB8\x13\x00\xCD\x10\xF4')
    check(list(m.dac[0x20]) == [1, 2, 3], 'palette loading off: DAC entry 20h %s' % list(m.dac[0x20]))


def t_int10_mode13(c: RomCtx) -> None:
    """AX=0013h (320x200, 256 colours): AH=0Fh, the BIOS data (40x25, 8x8 cells, page length 2000h,
    0065h and 0066h left as they were (5Ah put in, B0B-8), cursor shape 0), MISC 63h, SR04 0Eh (chain 4), video memory
    cleared, INT 43h at the ROM 8x8 font, all 256 DAC entries = Ferraro Table 8.14 (read from the
    cleared extract, not from the ROM); grey summing makes entry 20h grey, palette loading off
    keeps the DAC; AH=09h draws in the 8-bit colour BL (no XOR), AH=0Eh draws and scrolls on the
    last row, AH=06h/07h fill with BH and scroll, AH=08h reads a character back (00h from a blank
    cell)."""
    m, _ = c.hooked()
    vga = m.mem(0x489, 1)
    try:
        mode13(m)
    finally:
        m.mu.mem_write(0x489, vga)
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')   # back to mode 03h for the tests that follow


def string_gfx(m: Machine, mode: int, al: int, read: Callable[[int, int], int], h: int) -> list[str]:
    """t_int10_edges, AH=13h in graphics mode: the string 'A' 0Ch 'B' 0Eh CR LF 'C' 0Ah (CX = 5) at
    row 2, column 3 with AL (2 or 3); read(x, y) gives a pixel. Each cell holds its glyph of the
    INT 43h font in its attribute's colour (B13-2, B13-3, B13-9), and the cursor is after 'C' (AL =
    3) or where it was (AL = 2; B13-7)."""
    m.int10(mode)
    m.int10(0x0200, dx=0x0101)
    m.mu.mem_write(0x6000, b'A\x0CB\x0E\r\nC\x0A')
    m.int10(0x1300 | al, bx=0x0000, cx=5, dx=0x0203, es=0x0000, bp=0x6000)
    off, seg = struct.unpack('<HH', m.mem(0x43 * 4, 4))
    font = m.mem(seg * 16 + off, 256 * h)
    m.sync()
    err = []
    for ch, colour, row, col in ((0x41, 0x0C, 2, 3), (0x42, 0x0E, 2, 4), (0x43, 0x0A, 3, 0)):
        for y in range(h):
            bits = font[ch * h + y]
            got = [read(col * 8 + x, row * h + y) for x in range(8)]
            want = [colour if bits & (0x80 >> x) else 0 for x in range(8)]
            if got != want:
                err.append('mode %02Xh AL=%d: %r line %d %s, expected %s' % (mode, al, chr(ch), y, got, want))
                break
    cur = bda(m, 0x50, 2)
    if cur != (0x0301 if al == 3 else 0x0101):
        err.append('mode %02Xh AL=%d: cursor %04X' % (mode, al, cur))
    return err


def t_gfx_string_attributes(c: Ctx) -> str:
    """A path no other test runs (issue #331): AH=13h with attribute bytes in the string (AL = 2, 3)
    in the graphics modes 12h and 13h (string_gfx)."""
    m = c.machine()
    err = []
    for al in (2, 3):
        err += string_gfx(m, 0x13, al, lambda x, y: m.vram[y * 320 + x], 8)
        err += string_gfx(m, 0x12, al, lambda x, y: m.int10(0x0D00, cx=x, dx=y)['ax'] & 0xFF, 16)
    check(not err, '; '.join(err[:4]))
    return 'AH=13h AL=2, 3 in 12h and 13h'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.gfx.pixel', t_int10_pixel, 'vga emu cleanroom clean'),
    ('bios.gfx.text', t_int10_gfx_text, 'vga emu cleanroom clean'),
    ('bios.gfx.page0', t_int10_gfx_page0, 'vga emu cleanroom clean'),
    ('bios.gfx.mono_colour', t_int10_mono_colour, 'vga emu cleanroom clean'),
    ('bios.gfx.mode_12h', RomTest(t_int10_mode12), 'rom emu cleanroom clean'),
    ('bios.gfx.mode_13h', RomTest(t_int10_mode13), 'rom emu cleanroom clean'),
    ('bios.gfx.string_attributes', t_gfx_string_attributes, 'vga emu cleanroom clean'),
]
