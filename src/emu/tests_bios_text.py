"""tests_bios_text.py - bios.text: text output and the cursor.

AH=01h-03h, 05h-0Ah, 0Eh and 13h in the text modes, and the print screen (INT 05h).
The same calls in the graphics modes are bios.gfx, in the VESA modes bios.vbe.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.text.tty
      in mode 03h: AH=02h sets the cursor (BIOS data, CR0Eh/0Fh),
      AH=0Eh writes characters and does CR and LF, a wrap in the
      last cell scrolls the page up with the bottom line's first
      attribute, AH=03h reads the cursor and shape back
  bios.text.window
      in mode 03h: AH=01h stores CX and scales 0607h to CR0A/0B =
      0Dh/0Eh, CX=2000h gives 1Eh/00h (cursor off); AH=06h/07h scroll a window up and down (only the
      window changes, blanks in BH's attribute, AL=0 clears it);
      AH=05h sets the page, its start and CR0Ch/0Dh
  bios.text.pages
      in mode 03h, pages other than 0: AH=02h BH=1 with page 0 active
      leaves CR0E/0F alone, AH=03h BH=1 returns page 1's cursor, AH=05h
      moves the hardware cursor to the new page's cursor and keeps video
      memory; with page 1 active AH=0Eh (BH=0 given) writes, moves the
      cursor and scrolls on page 1, AH=06h/07h scroll page 1, page 0
      kept; a mode set clears all 8 cursors, the page and the start
  bios.text.sizes
      text sizes other than 80x25 and windows past the screen: AX=0600h
      DX=184Fh (the common clear screen) in mode 01h, 13h and at 43 and 50
      rows blanks the screen, or rows 0-24, and nothing else; DX=FFFFh
      scrolls the whole screen (the corner taken at the screen's edge), AL
      above the window's height blanks it; AH=0Eh scrolls on the last row
      at 43 and 50 rows; AH=13h wraps at column 39 in mode 01h and scrolls
      below the last row
  bios.text.chars
      in mode 03h: AH=09h writes CX cells from the cursor across
      the row end without moving it, AH=0Ah keeps the attributes,
      AH=08h reads a cell, control codes are written as
      characters, and page 1 is written and read while page 0 shows;
      AH=06h, 07h, 09h, 0Ah, 0Eh and 13h set SR02 = 0Fh back to 03h and
      keep the sequencer index the caller set (CONV-9)
  bios.text.string
      in mode 03h: AH=13h writes a string with attribute BL (AL=0, the
      cursor unchanged) and with attribute bytes (AL=3, the cursor
      left after it); CR and LF act and are not written, a wrap on
      the last row scrolls, page 1 is written while page 0 shows
  bios.text.cursor_off
      AH=01h: CH bits 6-5 = 01b gives CR0Ah/CR0Bh = 1Eh/00h, 10b/11b as given (B01-7)
  bios.text.cursor_emulation
      AH=01h with cursor emulation on (AX=1200h BL=34h) in mode 03h at 200, 350 and 400 lines, in
      80x50 (AX=1112h, 8 lines) and in mode 07h at 400 lines: CR0Ah/CR0Bh get the adjustments of B01-5 in
      an 8-line cell too, a shape ending on the last line of an 8- or 16-line cell is kept (B01-9), a
      start above a non-zero end becomes CL / the last line (B01-10), and 0607h stays 0D0Eh at 16 lines
      and 0B0Ch at 14 (B00-18). 0040:0060h keeps CX as given (B01-2). Issue #189 group B.
  bios.text.print_screen
      AH=12h BL=20h installs the ROM's INT 05h print screen (B12.20-1): it prints every row of the
      screen (25, and 50 after AX=1112h) to INT 17h, keeps the status in 0050:0000h (B12.20-2) and puts
      the cursor back; the project choices of prtsc.inc: control codes print as spaces, a call while
      the status is 01h or from a failed BOUND prints nothing, a printer error gives status FFh.
"""
from __future__ import annotations
import struct

from unicorn.x86_const import (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EFLAGS, UC_X86_REG_ES, UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS)
from vgaemu import Machine
from testkit import Ctx, Recorder, RomCtx, RomTest, Skip, TestFn, bda, check, i10x, word


def i10(ah: int, al: int = 0, bh: int = 0, dx: int | None = None) -> bytes:
    """mov bh,BH ; [mov dx,DX] ; mov ax,AH:AL ; int 10h"""
    code = bytes([0xB7, bh])
    if dx is not None:
        code += bytes([0xBA]) + struct.pack('<H', dx)
    return code + bytes([0xB8, al, ah, 0xCD, 0x10])


def t_int10_tty(c: RomCtx) -> None:
    """In mode 03h: AH=02h sets the cursor (BIOS data, CR0Eh/0Fh), AH=0Eh writes characters and does
    CR and LF, a wrap in the last cell scrolls the page up with the bottom line's first
    attribute, AH=03h reads the cursor and shape back."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')   # mov ax,0003h ; int 10h ; hlt
    if m.mem(0x449, 1)[0] != 3:
        raise Skip('no mode 03h set yet')

    def cell(row: int, col: int) -> bytes:
        """Character and attribute at row, column of page 0 (80 columns)."""
        return m.mem(0xB8000 + 2 * (row * 80 + col), 2)

    def crtc() -> int:
        """The hardware cursor, CR0Eh:CR0Fh."""
        return (m.r['crtc'].get(0x0E, 0) << 8) | m.r['crtc'].get(0x0F, 0)

    m.far_call(i10(0x02, dx=0x0500) + i10(0x0E, ord('H')) + i10(0x0E, ord('i'))
               + i10(0x0E, 0x0D) + i10(0x0E, 0x0A) + i10(0x0E, ord('Z')) + b'\xF4')
    check(cell(5, 0) == b'H\x07' and cell(5, 1) == b'i\x07', 'row 5: %r %r' % (cell(5, 0), cell(5, 1)))
    check(cell(6, 0)[0:1] == b'Z', 'CR LF did not put Z at row 6 column 0: %r' % cell(6, 0))
    check(m.mem(0x450, 2) == b'\x01\x06', 'cursor in the BIOS data %r, expected row 6 column 1'
          % m.mem(0x450, 2))
    check(crtc() == 6 * 80 + 1, 'CR0E/0F = %d, expected %d' % (crtc(), 6 * 80 + 1))
    # the last cell, then one more: the page scrolls up a line, the new bottom line in the
    # attribute of the bottom line's first cell (set to 1Eh here)
    m.mu.mem_write(0xB8000 + 2 * (24 * 80) + 1, b'\x1E')
    m.far_call(i10(0x02, dx=0x184F) + i10(0x0E, ord('X')) + i10(0x0E, ord('Y')) + b'\xF4')
    check(cell(23, 79)[0:1] == b'X', 'after the scroll, X is not at row 23 column 79: %r' % cell(23, 79))
    check(cell(24, 0) == b'Y\x1E' and cell(24, 1) == b' \x1E',
          'the new bottom line: %r %r, expected Y and a blank in 1Eh' % (cell(24, 0), cell(24, 1)))
    check(cell(4, 0)[0:1] == b'H', 'row 5 did not move up to row 4: %r' % cell(4, 0))
    m.far_call(i10(0x03) + b'\xF4')
    dx, cx = m.mu.reg_read(UC_X86_REG_EDX) & 0xFFFF, m.mu.reg_read(UC_X86_REG_ECX) & 0xFFFF
    check(dx == 0x1801 and cx == 0x0D0E, 'AH=03h: DX %04X CX %04X, expected 1801h 0D0Eh' % (dx, cx))


def t_int10_window(c: RomCtx) -> None:
    """In mode 03h: AH=01h stores CX and scales 0607h to CR0A/0B = 0Dh/0Eh, CX=2000h gives 1Eh/00h
    (cursor off); AH=06h/07h scroll a window up and down (only the window changes, blanks in BH's
    attribute, AL=0 clears it); AH=05h sets the page, its start and CR0Ch/0Dh."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    if m.mem(0x449, 1)[0] != 3:
        raise Skip('no mode 03h set yet')
    cr = m.r['crtc']
    m.far_call(i10x(0x01, cx=0x0607) + b'\xF4')
    check(m.mem(0x460, 2) == b'\x07\x06', '0040:0060h %r, expected the caller\'s 0607h' % m.mem(0x460, 2))
    check((cr.get(0x0A), cr.get(0x0B)) == (0x0D, 0x0E), 'CX=0607h: CR0A/0B %02X/%02X, expected 0D/0E'
          % (cr.get(0x0A, 0), cr.get(0x0B, 0)))
    m.far_call(i10x(0x01, cx=0x2000) + b'\xF4')
    check((cr.get(0x0A), cr.get(0x0B)) == (0x1E, 0x00), 'CX=2000h: CR0A/0B %02X/%02X, expected the cursor off '
          'as 1E/00 (B01-7)' % (cr.get(0x0A, 0), cr.get(0x0B, 0)))
    m.far_call(i10x(0x01, cx=0x0D0E) + b'\xF4')
    # a screen of row letters: row r is 80 cells of 'A' + r in attribute 07h
    m.mu.mem_write(0xB8000, b''.join(bytes([65 + r, 7]) * 80 for r in range(25)))

    def ch(row: int, col: int) -> str:
        """The character at row, column of page 0."""
        return chr(m.mem(0xB8000 + 2 * (row * 80 + col), 1)[0])

    def at(row: int, col: int) -> int:
        """The attribute at row, column of page 0."""
        return m.mem(0xB8000 + 2 * (row * 80 + col) + 1, 1)[0]

    m.far_call(i10x(0x06, al=1, bh=0x1E, cx=0x020A, dx=0x0513) + b'\xF4')   # rows 2-5, cols 10-19
    check(ch(2, 10) == 'D' and ch(4, 19) == 'F', 'AH=06h: the window did not move up (%s %s)'
          % (ch(2, 10), ch(4, 19)))
    check(ch(5, 10) == ' ' and at(5, 19) == 0x1E, 'AH=06h: the bottom line is not blank in 1Eh')
    check(ch(2, 9) == 'C' and ch(2, 20) == 'C' and ch(6, 10) == 'G' and ch(1, 10) == 'B',
          'AH=06h changed cells outside the window')
    m.far_call(i10x(0x07, al=2, bh=0x2F, cx=0x020A, dx=0x0513) + b'\xF4')
    check(ch(4, 10) == 'D' and ch(5, 10) == 'E', 'AH=07h: the window did not move down (%s %s)'
          % (ch(4, 10), ch(5, 10)))
    check(ch(2, 10) == ' ' and at(3, 19) == 0x2F, 'AH=07h: the top lines are not blank in 2Fh')
    m.far_call(i10x(0x06, al=0, bh=0x70, cx=0x020A, dx=0x0513) + b'\xF4')
    check(all(ch(r, cl) == ' ' and at(r, cl) == 0x70 for r in range(2, 6) for cl in range(10, 20)),
          'AL=0 did not blank the whole window in 70h')
    check(ch(2, 9) == 'C' and ch(6, 10) == 'G', 'AL=0 changed cells outside the window')
    m.far_call(i10x(0x05, al=1) + b'\xF4')
    start = (cr.get(0x0C, 0) << 8) | cr.get(0x0D, 0)
    check(m.mem(0x462, 1)[0] == 1 and m.mem(0x44E, 2) == b'\x00\x10' and start == 0x0800,
          'AH=05h AL=1: page %d, start %r, CR0C/0D %04X (expected 1, 1000h, 0800h)'
          % (m.mem(0x462, 1)[0], m.mem(0x44E, 2), start))
    m.far_call(i10x(0x05, al=0) + b'\xF4')
    check((cr.get(0x0C, 0), cr.get(0x0D, 0)) == (0, 0), 'AH=05h AL=0 did not go back to page 0')


def pages_active1(m: Recorder, page0: bytes) -> None:
    """t_int10_pages with page 1 active (rows 'a' + r, page 0's cursor at 0305h): AH=0Eh with BH=0
    writes, moves the cursor and scrolls on page 1 (B0E-2); AH=06h/07h scroll a window of page 1
    (B06-5); page 0 stays as page0."""
    cr = m.r['crtc']

    def ch(row: int, col: int) -> str:
        """The character at row, column of page 1."""
        return chr(m.mem(0xB9000 + 2 * (row * 80 + col), 1)[0])

    m.far_call(i10x(0x02, bh=1, dx=0x0500) + i10x(0x0E, al=ord('H'), bh=0) + i10x(0x0E, al=ord('i'), bh=0)
               + b'\xF4')
    hw = (cr.get(0x0E, 0) << 8) | cr.get(0x0F, 0)
    check(ch(5, 0) + ch(5, 1) == 'Hi', 'AH=0Eh with page 1 active: page 1 row 5 starts %r, expected Hi (B0E-2)'
          % (ch(5, 0) + ch(5, 1)))
    check(m.mem(0x452, 2) == b'\x02\x05' and m.mem(0x450, 2) == b'\x05\x03',
          'AH=0Eh: cursors page 0 %r page 1 %r, expected page 1 at row 5 column 2, page 0 kept'
          % (m.mem(0x450, 2), m.mem(0x452, 2)))
    check(hw == 0x800 + 5 * 80 + 2, 'AH=0Eh on page 1: CR0E/0F = %04Xh, expected %04Xh' % (hw, 0x800 + 5 * 80 + 2))
    # the last cell of page 1, then one more: page 1 scrolls up a line
    m.far_call(i10x(0x02, bh=1, dx=0x184F) + i10x(0x0E, al=ord('X')) + i10x(0x0E, al=ord('Y')) + b'\xF4')
    check(ch(23, 79) == 'X' and ch(24, 0) == 'Y' and ch(4, 0) == 'H' and ch(0, 0) == 'b',
          'AH=0Eh past the last cell of page 1 did not scroll page 1: %r %r %r %r, expected X Y H b'
          % (ch(23, 79), ch(24, 0), ch(4, 0), ch(0, 0)))
    check(m.mem(0xB8000, 4000) == page0, 'AH=0Eh on page 1 changed page 0')
    m.far_call(i10x(0x06, al=1, bh=0x1E, cx=0x020A, dx=0x0513) + b'\xF4')   # rows 2-5, cols 10-19
    check(ch(2, 10) == 'e' and ch(2, 9) == 'd' and ch(5, 10) == ' ', 'AH=06h with page 1 active: page 1 '
          'row 2 %r %r, row 5 %r, expected e d and a blank (B06-5)' % (ch(2, 10), ch(2, 9), ch(5, 10)))
    m.far_call(i10x(0x07, al=2, bh=0x2F, cx=0x020A, dx=0x0513) + b'\xF4')
    check(ch(4, 10) == 'e' and ch(2, 10) == ' ' and ch(6, 10) == 'h', 'AH=07h with page 1 active: page 1 '
          'rows 2, 4, 6 %r %r %r, expected a blank, e, h (B06-5)' % (ch(2, 10), ch(4, 10), ch(6, 10)))
    check(m.mem(0xB8000, 4000) == page0, 'AH=06h/07h on page 1 changed page 0')


def t_int10_pages(c: RomCtx) -> None:
    """In mode 03h, the text pages other than 0: AH=02h BH=1 with page 0 active changes only the BIOS
    data (B02-3), AH=03h BH=1 returns page 1's cursor (B03-2), AH=05h moves the hardware cursor to
    the new page's cursor and keeps video memory (B05-3, B05-4); with page 1 active AH=0Eh (BH=0
    given) writes and scrolls page 1 (B0E-2) and AH=06h/07h scroll page 1 (B06-5), page 0 kept; a
    mode set puts all eight cursors, the page and the start back to 0 (B00-17)."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    if m.mem(0x449, 1)[0] != 3:
        raise Skip('no mode 03h set yet')
    cr = m.r['crtc']

    def hw() -> int:
        """The hardware cursor, CR0Eh:CR0Fh."""
        return (cr.get(0x0E, 0) << 8) | cr.get(0x0F, 0)

    def cursor(page: int) -> int:
        """The cursor of a page in the BIOS data, row:column."""
        return int.from_bytes(m.mem(0x450 + 2 * page, 2), 'little')

    m.far_call(i10x(0x02, bh=0, dx=0x0305) + i10x(0x02, bh=1, dx=0x0A14) + b'\xF4')
    check(cursor(0) == 0x0305 and cursor(1) == 0x0A14, 'AH=02h: cursors %04X %04X in the BIOS data, '
          'expected 0305h 0A14h' % (cursor(0), cursor(1)))
    check(hw() == 3 * 80 + 5, 'AH=02h BH=1 with page 0 active moved the hardware cursor: CR0E/0F = %d, '
          'expected %d (B02-3)' % (hw(), 3 * 80 + 5))
    for page, want in ((1, 0x0A14), (0, 0x0305)):
        m.far_call(i10x(0x03, bh=page) + b'\xF4')
        dx = m.mu.reg_read(UC_X86_REG_EDX) & 0xFFFF
        check(dx == want, 'AH=03h BH=%d: DX %04X, expected %04X (B03-2)' % (page, dx, want))
    # page 0 rows 'A' + r, page 1 (4 KB on) rows 'a' + r, all in attribute 07h
    m.mu.mem_write(0xB8000, b''.join(bytes([65 + r, 7]) * 80 for r in range(25)))
    m.mu.mem_write(0xB9000, b''.join(bytes([97 + r, 7]) * 80 for r in range(25)))
    page0, page1 = m.mem(0xB8000, 4000), m.mem(0xB9000, 4000)
    m.far_call(i10x(0x05, al=1) + b'\xF4')
    check(hw() == 0x800 + 10 * 80 + 20, 'AH=05h AL=1: CR0E/0F = %04Xh, expected %04Xh, page 1\'s cursor '
          '(B05-3)' % (hw(), 0x800 + 10 * 80 + 20))
    check(m.mem(0xB8000, 4000) == page0 and m.mem(0xB9000, 4000) == page1, 'AH=05h changed video memory (B05-4)')
    pages_active1(m, page0)
    m.far_call(i10x(0x05, al=0) + b'\xF4')
    check(hw() == 3 * 80 + 5, 'AH=05h AL=0: CR0E/0F = %d, expected page 0\'s cursor %d (B05-3)'
          % (hw(), 3 * 80 + 5))
    m.far_call(b''.join(i10x(0x02, bh=p, dx=0x0101 * (p + 1)) for p in range(8))
               + i10x(0x05, al=2) + b'\xB8\x03\x00\xCD\x10\xF4')
    check(m.mem(0x450, 16) == bytes(16), 'mode 03h left the cursors %s (B00-17)' % m.mem(0x450, 16).hex())
    check(m.mem(0x462, 1)[0] == 0 and m.mem(0x44E, 2) == b'\x00\x00' and (cr.get(0x0C), cr.get(0x0D)) == (0, 0),
          'mode 03h after page 2: page %d, start %r, CR0C/0D %02X/%02X (B00-17)'
          % (m.mem(0x462, 1)[0], m.mem(0x44E, 2), cr.get(0x0C, 0), cr.get(0x0D, 0)))


def text_rows(m: Recorder, cols: int, rows: int, size: int = 0x4000) -> bytes:
    """Fill B800h with row letters: row r of page 0 is cols cells of 'A' + r % 26 in attribute 07h,
    the rest of the size bytes '#' in 07h. Returns what was written."""
    data = b''.join(bytes([65 + r % 26, 7]) * cols for r in range(rows))
    data += b'#\x07' * ((size - len(data)) // 2)
    m.mu.mem_write(0xB8000, data)
    return data


def sizes_40(m: Recorder) -> None:
    """t_int10_sizes in mode 01h (40x25): the clear with DL = 4Fh blanks the 40 columns and nothing
    past the page; AH=13h wraps from column 39 to the next row and scrolls below the last row."""
    data = text_rows(m, 40, 25)
    m.far_call(i10x(0x06, al=0, bh=0x1E, cx=0x0000, dx=0x184F) + b'\xF4')
    check(m.mem(0xB8000, 2000) == b' \x1E' * 1000, 'mode 01h: AX=0600h DX=184Fh did not blank the 40x25 '
          'screen in 1Eh (B06-1)')
    check(m.mem(0xB8000 + 2000, 0x4000 - 2000) == data[2000:], 'mode 01h: AX=0600h DX=184Fh wrote past the '
          'page (a right edge past column 39 not taken at the screen\'s edge, B06-4, open question 11)')
    text_rows(m, 40, 25)
    m.mu.mem_write(0x6000, b'abcde')

    def string(dx: int) -> bytes:
        """AH=13h AL=1 of the 5 characters at 0000:6000h in attribute 4Eh from DX on page 0."""
        return (b'\x31\xC0\x8E\xC0\xBD\x00\x60\xB3\x4E'    # xor ax,ax ; mov es,ax ; mov bp,6000h ; mov bl,4Eh
                + i10x(0x13, al=1, bh=0, cx=5, dx=dx) + b'\xF4')

    def cell(row: int, col: int) -> bytes:
        """Character and attribute at row, column of page 0 (40 columns)."""
        return m.mem(0xB8000 + 2 * (row * 40 + col), 2)

    def chars(row: int, cols: range) -> bytes:
        """The characters of row at cols."""
        return b''.join(cell(row, c)[:1] for c in cols)

    m.far_call(string(0x0326))
    got = chars(3, range(37, 40)) + chars(4, range(0, 4))
    check(got == b'DabcdeE', 'mode 01h: AH=13h from row 3 column 38: %r, expected D, ab, then cde on row 4, '
          'then E (B0E-5)' % got)
    check(cell(4, 2) == b'e\x4E' and cell(5, 0) == b'F\x07', 'mode 01h: AH=13h: %r %r, expected e in 4Eh, F'
          % (cell(4, 2), cell(5, 0)))
    check(m.mem(0x450, 2) == b'\x03\x04', 'mode 01h: AH=13h AL=1 left the cursor %r, expected row 4 column 3'
          % m.mem(0x450, 2))
    # from row 24 column 38: c wraps below the last row, the page scrolls up a line (B13-6)
    m.far_call(string(0x1826))
    got = chars(23, range(37, 40)) + chars(24, range(0, 3))
    check(got == b'Yabcde' and cell(24, 3) == b' \x07' and chars(0, range(1)) == b'B',
          'mode 01h: AH=13h from row 24 column 38: rows 23-24 %r, row 24 column 3 %r, row 0 %r, expected Y ab '
          'cde, a blank in 07h, B (B13-6)' % (got, cell(24, 3), cell(0, 0)))
    check(m.mem(0x450, 2) == b'\x03\x18', 'mode 01h: AH=13h on the last row left the cursor %r, expected row 24 '
          'column 3' % m.mem(0x450, 2))


def sizes_rows(m: Recorder, scan: int, rows: int) -> None:
    """t_int10_sizes in mode 03h at 350 (scan = 1) or 400 lines (2) with the 8x8 font (AX=1112h):
    rows text rows. The clear with DX=184Fh blanks rows 0-24 only, DX=FFFFh with AL = 1 scrolls
    every row up (the bottom taken at the last row: open question 11), AL above the window's height
    blanks it as AL = 0 (B06-2, open question 10), and AH=0Eh on the last row scrolls the whole page (B0E-10)."""
    m.far_call(bytes([0xB3, 0x30]) + i10x(0x12, al=scan) + b'\xB8\x03\x00\xCD\x10'
               + bytes([0xB3, 0x00]) + i10x(0x11, al=0x12) + b'\xF4')
    last = m.mem(0x484, 1)[0]
    check(last == rows - 1, '%d rows: 0040:0084h = %d after AX=1112h, expected %d' % (rows, last, rows - 1))
    size = 2 * 80 * rows

    def row(r: int) -> bytes:
        """The 80 cells of row r of page 0."""
        return m.mem(0xB8000 + 160 * r, 160)

    data = text_rows(m, 80, rows)
    m.far_call(i10x(0x06, al=0, bh=0x1E, cx=0x0000, dx=0x184F) + b'\xF4')
    check(m.mem(0xB8000, 25 * 160) == b' \x1E' * 2000 and m.mem(0xB8000 + 25 * 160, 0x4000 - 25 * 160)
          == data[25 * 160:], '%d rows: AX=0600h DX=184Fh did not blank rows 0-24 alone' % rows)
    data = text_rows(m, 80, rows)
    m.far_call(i10x(0x06, al=1, bh=0x2F, cx=0x0000, dx=0xFFFF) + b'\xF4')
    check(m.mem(0xB8000, size - 160) == data[160:size] and row(rows - 1) == b' \x2F' * 80
          and m.mem(0xB8000 + size, 0x4000 - size) == data[size:],
          '%d rows: AX=0601h DX=FFFFh did not scroll rows 1-%d up and blank row %d in 2Fh alone (B06-4, '
          'open question 11)'
          % (rows, rows - 1, rows - 1))
    data = text_rows(m, 80, rows)
    m.far_call(i10x(0x07, al=0xC8, bh=0x4E, cx=0x0A05, dx=0x0C14) + b'\xF4')   # 200 lines, rows 10-12
    want = [bytearray(data[160 * r:160 * r + 160]) for r in range(rows)]
    for r in (10, 11, 12):
        want[r][10:42] = b' \x4E' * 16          # columns 5-20 blank in 4Eh
    bad = [r for r in range(rows) if row(r) != want[r]]
    check(not bad, '%d rows: AX=07C8h on rows 10-12, columns 5-20 did not blank the window alone: rows %s '
          '(open question 10)' % (rows, bad))
    # X in the last cell wraps below the last row (one scroll), the LF scrolls again
    data = text_rows(m, 80, rows)
    m.far_call(i10x(0x02, dx=(rows - 1) << 8 | 79) + i10x(0x0E, al=ord('X')) + i10x(0x0E, al=0x0A) + b'\xF4')
    check(m.mem(0xB8000, size - 480) == data[320:size - 160]
          and row(rows - 3) == data[size - 160:size - 2] + b'X\x07'
          and m.mem(0xB8000 + size - 320, 320) == b' \x07' * 160, '%d rows: AH=0Eh past the last cell, then LF: '
          'the page did not scroll up two lines (B0E-10)' % rows)
    check(m.mem(0x450, 2) == bytes([0, rows - 1]), '%d rows: AH=0Eh left the cursor %r, expected row %d column 0'
          % (rows, m.mem(0x450, 2), rows - 1))


def sizes_mode13(m: Recorder) -> None:
    """t_int10_sizes in mode 13h (40x25 cells of 8x8 pixels): AX=0600h DX=184Fh and DX=FFFFh fill the
    whole screen with BH, and AL = 1 with DX=FFFFh scrolls it up a row (B06-6, B06-7, open question 11)."""
    m.far_call(b'\xB8\x13\x00\xCD\x10\xF4')
    if m.mem(0x449, 1)[0] != 0x13:
        raise Skip('no mode 13h yet')
    for dx, colour in ((0x184F, 0x2C), (0xFFFF, 0x5A)):
        m.far_call(i10x(0x06, al=0, bh=colour, cx=0x0000, dx=dx) + b'\xF4')
        screen = m.mem(0xA0000, 64000)
        check(screen == bytes([colour]) * 64000, 'mode 13h: AX=0600h DX=%04Xh did not fill the screen with %02Xh: '
              '%d pixels differ' % (dx, colour, sum(1 for p in screen if p != colour)))
    m.mu.mem_write(0xA0000 + 8 * 320, b'\x11' * 2560)          # row 1
    m.mu.mem_write(0xA0000 + 24 * 8 * 320, b'\x77' * 2560)     # row 24
    m.far_call(i10x(0x06, al=1, bh=0x33, cx=0x0000, dx=0xFFFF) + b'\xF4')
    check(m.mem(0xA0000, 2560) == b'\x11' * 2560 and m.mem(0xA0000 + 23 * 2560, 2560) == b'\x77' * 2560
          and m.mem(0xA0000 + 24 * 2560, 2560) == b'\x33' * 2560, 'mode 13h: AX=0601h DX=FFFFh did not scroll '
          'the screen up a row and fill row 24 with 33h (B06-7, open question 11)')


def t_int10_sizes(c: RomCtx) -> None:
    """Text sizes other than 80x25 and windows past the screen: AX=0600h CX=0000h DX=184Fh (the
    common clear screen) in mode 01h, 13h and at 43 and 50 rows, DX=FFFFh and AL above the window's
    height (B06-1 to B06-4; a corner past the screen taken at its edge and AL above the height as AL = 0
    are the ROM's choice, bios-rules.md open questions 10 and 11, i10_scroll in vga/text/text.inc); AH=0Eh scrolls at row 50 after AX=1112h (B0E-10); AH=13h wraps at
    column 39 in 40 columns and scrolls below the last row (B0E-5, B13-6)."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x01\x00\xCD\x10\xF4')     # mov ax,0001h ; int 10h ; hlt
    if m.mem(0x449, 1)[0] != 1:
        raise Skip('no mode 01h set yet')
    sizes_40(m)
    for scan, rows in ((1, 43), (2, 50)):
        sizes_rows(m, scan, rows)
    sizes_mode13(m)


def t_int10_chars(c: RomCtx) -> None:
    """In mode 03h: AH=09h writes CX cells from the cursor across the row end without moving it,
    AH=0Ah keeps the attributes, AH=08h reads a cell, control codes are written as characters,
    and page 1 is written and read while page 0 shows; AH=06h, 07h, 09h, 0Ah, 0Eh and 13h set SR02 =
    0Fh back to 03h and leave the sequencer index as the caller set it (CONV-9)."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    if m.mem(0x449, 1)[0] != 3:
        raise Skip('no mode 03h set yet')

    def cell(off: int) -> bytes:
        """Character and attribute at offset off of B800h."""
        return m.mem(0xB8000 + off, 2)

    def at(row: int, col: int) -> int:
        """The offset of row, column in page 0 (80 columns)."""
        return 2 * (row * 80 + col)

    m.far_call(i10x(0x02, dx=0x0A4E) + bytes([0xB3, 0x4E]) + i10x(0x09, al=ord('Q'), cx=5) + b'\xF4')
    want = [(10, 78), (10, 79), (11, 0), (11, 1), (11, 2)]
    check(all(cell(at(r, cl)) == b'Q\x4E' for r, cl in want), 'AH=09h: %r' % [cell(at(r, cl)) for r, cl in want])
    check(cell(at(11, 3)) == b' \x07', 'AH=09h wrote past CX cells')
    check(m.mem(0x450, 2) == b'\x4E\x0A', 'AH=09h moved the cursor')
    m.far_call(bytes([0xB3, 0x17]) + i10x(0x0A, al=ord('R'), cx=2) + b'\xF4')
    check(cell(at(10, 78)) == b'R\x4E' and cell(at(10, 79)) == b'R\x4E' and cell(at(11, 0)) == b'Q\x4E',
          'AH=0Ah: %r %r %r' % (cell(at(10, 78)), cell(at(10, 79)), cell(at(11, 0))))
    m.far_call(i10x(0x08) + b'\xF4')
    ax = m.mu.reg_read(UC_X86_REG_EAX) & 0xFFFF
    check(ax == 0x4E52, 'AH=08h: AX %04X, expected 4E52h' % ax)
    m.far_call(bytes([0xB3, 0x07]) + i10x(0x09, al=0x0D, cx=1) + b'\xF4')
    check(cell(at(10, 78)) == b'\x0D\x07', 'AH=09h did not write 0Dh as a character')
    m.far_call(i10x(0x02, bh=1, dx=0x0000) + bytes([0xB3, 0x1F]) + i10x(0x09, al=ord('P'), bh=1, cx=1)
               + i10x(0x08, bh=1) + b'\xF4')
    ax = m.mu.reg_read(UC_X86_REG_EAX) & 0xFFFF
    check(cell(0x1000) == b'P\x1F' and ax == 0x1F50, 'page 1: cell %r, AH=08h %04X' % (cell(0x1000), ax))
    check(m.mem(0x462, 1)[0] == 0, 'writing page 1 changed the active page')
    # a caller (the Award POST) left SR02 = 0Fh: each text write sets 03h again, or plane 2, the
    # font, would be written too; and a program that set the sequencer index for its own writes
    # finds it as it left it (CONV-9; the dirty side's finding of 28 November 2026, issue #189)
    m.mu.mem_write(0x6000, b'S')
    writes = {'AH=09h': i10x(0x09, al=ord('S'), cx=1), 'AH=0Ah': i10x(0x0A, al=ord('S'), cx=1),
              'AH=0Eh': i10x(0x0E, al=ord('S')), 'AH=06h': i10x(0x06, al=1, dx=0x184F),
              'AH=07h': i10x(0x07, al=1, dx=0x184F),
              'AH=13h': b'\x31\xC0\x8E\xC0\xBD\x00\x60\xB3\x07' + i10x(0x13, cx=1)}  # ES:BP = 0000:6000h
    for what, code in writes.items():
        # mov dx,3C4h ; mov ax,0F02h ; out dx,ax ; mov al,1Dh ; out dx,al: SR02 = 0Fh, index 1Dh
        m.far_call(b'\xBA\xC4\x03\xB8\x02\x0F\xEF\xB0\x1D\xEE' + code + b'\xF4')
        check(m.r['seq'].get(2) == 0x03, '%s left SR02 %02Xh, expected 03h' % (what, m.r['seq'].get(2, 0)))
        check(m.r['si'] == 0x1D, '%s left the sequencer index %02Xh, expected 1Dh as set (CONV-9)'
              % (what, m.r['si']))


def t_int10_string(c: RomCtx) -> None:
    """In mode 03h: AH=13h writes a string with attribute BL (AL=0, the cursor unchanged) and with
    attribute bytes (AL=3, the cursor left after it); CR and LF act and are not written, a wrap
    on the last row scrolls, page 1 is written while page 0 shows."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')   # mov ax,0003h ; int 10h ; hlt: a clear page 0

    def cell(off: int) -> bytes:
        """Character and attribute at offset off of B800h."""
        return m.mem(0xB8000 + off, 2)

    def at(row: int, col: int) -> int:
        """The offset of row, column in page 0 (80 columns)."""
        return 2 * (row * 80 + col)

    STR = 0x6000                                 # the string, at 0000:6000h

    def call(al: int, bh: int, bl: int, cx: int, dx: int, data: bytes) -> None:
        """INT 10h AH=13h with the string data at ES:BP = 0000:6000h."""
        m.mu.mem_write(STR, data)
        m.far_call(b'\x31\xC0\x8E\xC0'           # xor ax,ax ; mov es,ax
                   + bytes([0xBD]) + struct.pack('<H', STR) + bytes([0xB3, bl])   # mov bp ; mov bl
                   + i10x(0x13, al=al, bh=bh, cx=cx, dx=dx) + b'\xF4')

    # AL=0: attribute BL for every character, CR and LF act and are not written (CX counts
    # them, B13-4), and the cursor (set to 0101h first) does not move (B13-7)
    m.far_call(i10x(0x02, dx=0x0101) + b'\xF4')
    call(0, 0, 0x1E, 5, 0x0305, b'Ab\r\nC')
    check(cell(at(3, 5)) == b'A\x1E' and cell(at(3, 6)) == b'b\x1E', 'AL=0: %r %r'
          % (cell(at(3, 5)), cell(at(3, 6))))
    check(cell(at(3, 7)) == b' \x07' and cell(at(4, 0)) == b'C\x1E', 'AL=0: CR LF %r %r'
          % (cell(at(3, 7)), cell(at(4, 0))))
    check(m.mem(0x450, 2) == b'\x01\x01', 'AL=0 moved the cursor: %r' % m.mem(0x450, 2))
    # AL=3: an attribute byte after each character but not after LF (B13-3); X in the last
    # column, Y wraps to the next row, LF keeps the column (B0E-7), so Z is at row 12 column 1;
    # the cursor is left after Z
    call(3, 0, 0x00, 4, 0x0A4F, b'X\x4FY\x2F\nZ\x1F')
    check(cell(at(10, 79)) == b'X\x4F' and cell(at(11, 0)) == b'Y\x2F' and cell(at(12, 1)) == b'Z\x1F',
          'AL=3: %r %r %r' % (cell(at(10, 79)), cell(at(11, 0)), cell(at(12, 1))))
    check(m.mem(0x450, 2) == b'\x02\x0C', 'AL=3: cursor %r, expected row 12 column 2' % m.mem(0x450, 2))
    # AL=1 in the last cell: Q wraps below the last row, the page scrolls up one line (B13-6),
    # and the marker L in row 24 moves to row 23
    m.mu.mem_write(0xB8000 + at(24, 0), b'L\x07')
    call(1, 0, 0x70, 2, 0x184F, b'PQ')
    check(cell(at(23, 79)) == b'P\x70' and cell(at(24, 0)) == b'Q\x70' and cell(at(23, 0)) == b'L\x07',
          'wrap on the last row: %r %r %r' % (cell(at(23, 79)), cell(at(24, 0)), cell(at(23, 0))))
    check(m.mem(0x450, 2) == b'\x01\x18', 'AL=1: cursor %r, expected row 24 column 1' % m.mem(0x450, 2))
    # BH=1: the string goes to page 1 (B800:1000h) and its cursor (0040:0052h), while page 0
    # stays the active page (B13-5)
    call(1, 1, 0x1F, 2, 0x0000, b'Pg')
    check(cell(0x1000) == b'P\x1F' and cell(0x1002) == b'g\x1F', 'page 1: %r %r'
          % (cell(0x1000), cell(0x1002)))
    check(m.mem(0x452, 2) == b'\x02\x00' and m.mem(0x462, 1)[0] == 0,
          'page 1: cursor %r, active page %d' % (m.mem(0x452, 2), m.mem(0x462, 1)[0]))


def t_int10_cursor_off(c: Ctx) -> None:
    """AH=01h with CH bits 6-5 = 01b hides the cursor with CR0Ah/CR0Bh = 1Eh/00h whatever the rest of CX,
    with cursor emulation on and off, in modes 03h and 07h; 10b and 11b go to CR0Ah/CR0Bh as given, not
    scaled; 0040:0060h keeps CX as given (B01-7, B01-2). 0607h is still scaled with emulation on
    (B01-4). Issue #89."""
    m = c.machine()
    for emul in (0x00, 0x01):
        for mode in (0x03, 0x07):
            m.int10(0x1200 | emul, bx=0x34)
            m.int10(mode)
            cr = m.r['crtc']
            cases = [(cx, 0x1E00) for cx in (0x2000, 0x2607, 0x2F0F, 0x3F00)]
            cases += [(cx, cx) for cx in (0x4607, 0x6000, 0x7F1F)]
            for cx, want in cases:
                m.int10(0x0100, cx=cx)
                got = cr.get(0x0A, 0) << 8 | cr.get(0x0B, 0)
                check(got == want and bda(m, 0x60, 2) == cx, 'emulation %s, mode %02Xh, CX=%04X: CR0A/0B %04X, '
                      '0040:0060h %04X; expected %04X and %04X' % ('off' if emul else 'on', mode, cx, got,
                                                                    bda(m, 0x60, 2), want, cx))
            m.int10(0x0100, cx=0x0607)
            got = cr.get(0x0A, 0) << 8 | cr.get(0x0B, 0)
            h = bda(m, 0x85)
            want = 0x0607 if emul else (h - 3) << 8 | (h - 2)
            check(got == want, 'emulation %s, mode %02Xh, CX=0607h: CR0A/0B %04X, expected %04X'
                  % ('off' if emul else 'on', mode, got, want))
    m.int10(0x1200, bx=0x34)


def t_int10_cursor_emulate(c: Ctx) -> None:
    """AH=01h with cursor emulation on (AX=1200h BL=34h) in mode 03h at 200, 350 and 400 lines, in
    80x50 (AX=1112h, 8 lines) and in mode 07h at 400 lines: CR0Ah/CR0Bh get the adjustments of B01-5 in
    an 8-line cell too, a shape ending on the last line of an 8- or 16-line cell is kept (B01-9), a
    start above a non-zero end becomes CL / the last line (B01-10), and 0607h stays 0D0Eh at 16 lines
    and 0B0Ch at 14 (B00-18). 0040:0060h keeps CX as given (B01-2). Issue #189 group B."""
    m = c.machine()
    keep = [0x0E0F, 0x0F0F] + [ch << 8 | 0x0F for ch in (*range(0x03, 0x08), *range(0x09, 0x0D))]
    eight = [(0x0104, 0x0107), (0x0005, 0x0007), (0x0306, 0x0407), (0x0D0E, 0x0607), (0x0E0F, 0x0607),
             (0x0004, 0x0007), (0x0506, 0x0607), (0x0607, 0x0607), (0x0307, 0x0307), (0x0201, 0x0107)]
    sixteen = [(cx, cx) for cx in keep] + [(0x0201, 0x010F), (0x0706, 0x060F), (0x0F08, 0x080F),
                                            (0x1F10, 0x100F), (0x0607, 0x0D0E), (0x0500, 0x0500)]
    setups = [('mode 03h, 200 lines', 0x00, 0x03, False, eight),
              ('mode 03h, 80x50', 0x02, 0x03, True, eight),
              ('mode 03h, 350 lines', 0x01, 0x03, False, [(0x0201, 0x010D), (0x0607, 0x0B0C), (0x0103, 0x0103)]),
              ('mode 03h, 400 lines', 0x02, 0x03, False, sixteen),
              ('mode 07h, 400 lines', 0x02, 0x07, False, [(cx, cx) for cx in keep] + [(0x0201, 0x010F)])]
    m.int10(0x1200, bx=0x34)
    for name, lines, mode, font8, cases in setups:
        m.int10(0x1200 | lines, bx=0x30)
        m.int10(mode)
        if font8:
            m.int10(0x1112, bx=0x0000)
        cr = m.r['crtc']
        for cx, want in cases:
            m.int10(0x0100, cx=cx)
            got = cr.get(0x0A, 0) << 8 | cr.get(0x0B, 0)
            check(got == want and bda(m, 0x60, 2) == cx, '%s (cell %d), CX=%04X: CR0A/0B %04X, 0040:0060h %04X; '
                  'expected %04X and %04X' % (name, bda(m, 0x85), cx, got, bda(m, 0x60, 2), want, cx))
    m.int10(0x1202, bx=0x30)
    m.int10(0x03)


# a stand-in for the system BIOS's INT 17h at 0000:7E00: each character goes to 0000:8000 on, the
# count to 0000:7FFE, and AH = the status in 0000:7FFC (90h: not busy, selected; RBIL #00631)
PRINTER = bytes.fromhex('1E 53 31DB 8EDB 8B1EFE7F 888700 80 FF06FE7F 8A26FC7F 5B 1F CF'.replace(' ', ''))


def int_call(m: Machine, n: int, ret: int = 0xF4) -> None:
    """INT n from a stub at 0000:7D40 that stops before the byte ret after the INT instruction."""
    mu = m.mu
    mu.mem_write(0x7D40, bytes([0xCD, n, ret]))
    for reg, v in ((UC_X86_REG_CS, 0), (UC_X86_REG_SS, 0), (UC_X86_REG_SP, 0x7000), (UC_X86_REG_DS, 0),
                   (UC_X86_REG_ES, 0), (UC_X86_REG_EFLAGS, 0x202)):
        mu.reg_write(reg, v)
    mu.emu_start(0x7D40, 0x7D42, count=Machine.call_limit)
    check(mu.reg_read(UC_X86_REG_IP) == 0x7D42, 'INT %02Xh did not return' % n)


def t_int10_prtsc(c: Ctx) -> None:
    """AH=12h BL=20h installs the ROM's INT 05h print screen (B12.20-1): it prints every row of the
    screen (25, and 50 after AX=1112h) to INT 17h, keeps the status in 0050:0000h (B12.20-2) and puts
    the cursor back; the project choices of prtsc.inc: control codes print as spaces, a call while
    the status is 01h or from a failed BOUND prints nothing, a printer error gives status FFh."""
    m = c.machine()
    mu = m.mu
    mu.mem_write(0x7E00, PRINTER)
    mu.mem_write(0x17 * 4, struct.pack('<HH', 0x7E00, 0))

    def prtsc(status: int = 0x90, ret: int = 0xF4) -> bytes:
        mu.mem_write(0x7FFC, bytes([status, 0, 0, 0]))
        int_call(m, 5, ret)
        return m.mem(0x8000, word(m, 0x7FFE))

    def screen(rows: int) -> bytes:
        lines = [(b'row %02d' % r).ljust(80, b'.') for r in range(rows)]
        lines[1] = b'\x00\x07\x0A\x0C\x0D\x1B\x01' + lines[1][7:]
        for r, l in enumerate(lines):
            mu.mem_write(0xB8000 + 160 * r, bytes(b for ch in l for b in (ch, 0x07)))
        return b'\r\n' + b''.join(l.replace(b'\x00', b' ')[:7].translate(
            bytes(32 if 7 <= i <= 13 or i == 0x1B else i for i in range(256))) + l[7:] + b'\r\n' for l in lines)

    m.int10(0x0003)
    r = m.int10(0x1200, bx=0x20)
    check(r['ax'] == 0x1200 and r['bx'] == 0x20, 'AH=12h BL=20h: AX %04X BX %04X, expected as given' % (r['ax'], r['bx']))
    off, seg = struct.unpack('<HH', m.mem(0x14, 4))
    check(seg == 0xC000, 'INT 05h %04X:%04X does not point into the ROM' % (seg, off))
    for rows, ax in ((25, None), (50, 0x1112)):
        if ax:
            m.int10(ax, bx=0)
        want = screen(rows)
        m.int10(0x0200, dx=0x0507)
        out = prtsc()
        check(out == want, '%d rows: printed %d bytes, expected %d; first difference at %d' % (
            rows, len(out), len(want), next((i for i, (a, b) in enumerate(zip(out, want)) if a != b), min(len(out), len(want)))))
        check(m.mem(0x500, 1)[0] == 0, '%d rows: status %02Xh after the print, expected 00h' % (rows, m.mem(0x500, 1)[0]))
        check(bda(m, 0x50, 2) == 0x0507, '%d rows: cursor %04Xh, expected 0507h (put back)' % (rows, bda(m, 0x50, 2)))
    mu.mem_write(0x500, b'\x01')
    check(prtsc() == b'', 'status 01h (printing): a second print started')
    mu.mem_write(0x500, b'\x00')
    check(prtsc(ret=0x62) == b'', 'INT 05h from a failed BOUND (return address at 62h) printed')
    out = prtsc(status=0x01)                    # timeout on the first character
    check(out == b'\r' and m.mem(0x500, 1)[0] == 0xFF,
          'printer timeout: printed %r, status %02Xh, expected one CR and FFh' % (out[:8], m.mem(0x500, 1)[0]))
    check(bda(m, 0x50, 2) == 0x0507, 'printer timeout: cursor %04Xh, expected 0507h' % bda(m, 0x50, 2))


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.text.tty', RomTest(t_int10_tty), 'rom emu cleanroom clean'),
    ('bios.text.window', RomTest(t_int10_window), 'rom emu cleanroom clean'),
    ('bios.text.pages', RomTest(t_int10_pages), 'rom emu cleanroom clean'),
    ('bios.text.sizes', RomTest(t_int10_sizes), 'rom emu cleanroom clean'),
    ('bios.text.chars', RomTest(t_int10_chars), 'rom emu cleanroom clean'),
    ('bios.text.string', RomTest(t_int10_string), 'rom emu cleanroom clean'),
    ('bios.text.cursor_off', t_int10_cursor_off, 'vga emu cleanroom clean'),
    ('bios.text.cursor_emulation', t_int10_cursor_emulate, 'vga emu cleanroom clean'),
    ('bios.text.print_screen', t_int10_prtsc, 'vga emu cleanroom clean'),
]
