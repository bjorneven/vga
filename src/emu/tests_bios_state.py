"""tests_bios_state.py - bios.state: state, configuration and identification.

AH=12h, 1Ah, 1Bh and 1Ch, and the save pointer table: what a program asks about the
display and how it saves and restores the video state. 4F04h is bios.vbe.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.state.ah1b
      AH=1Bh: the static functionality table, the alternate DCC in mode 03h (26h = 00h; the
      rest of the state block is bios.mode.ibm_registers), BX other than 0, exactly 64 bytes, a buffer
      that wraps at FFFFh, the scan line code at 200/350/400 lines, the character blocks
      and the save pointer state, the sequencer and CRTC indexes as found
  bios.state.blink
      After AX=1003h toggles blink in modes 03h and 07h, AH=1Bh reports
      the new setting in bit 5 of offset 2Dh (B1003-3).
  bios.state.ah1c
      AH=1Ch: the sizes per class, a save and a restore for every CX 1-7 (only the classes
      chosen come back; nothing written past BX x 64 bytes; the save changes nothing; video
      memory, the timer and the keyboard pointers kept), latches and indexes, MISC and the
      CRTC port of 07h restored in 03h, CX = 0, a buffer that wraps at FFFFh, AX=1C03h
  bios.state.save_pointer_table
      The optional tables of the save pointer table at 0040:00A8h, through a RAM copy (B00-12,
      B00-13, B00-15, B00-16; TAB-17 to TAB-25): the dynamic save area gets the mode's AR00-0Fh and
      AR11, the alphanumeric override and the second one (512 characters, SR03) load in mode 03h,
      the graphics override sets INT 43h in mode 12h, the user palette profile overrides AR0Fh, the
      overscan, a DAC entry and the underline; an unlisted mode and default palette loading off
      leave them out.
  bios.state.display_switch
      AH=12h BL=35h: AL=02h saves at most 128 bytes at ES:DX and AL=03h restores mode 03h
      after a mode 13h set; AL=12h; AL=01h, 04h and 80h change nothing (VALIDATE checks
      the same on the card; the 3C3h board case is in rom_test wake3c3, issue #143)
  bios.state.ident
      AH=04h returns AH = 00h (no light pen, the rest as given);
      AH=12h BL=10h returns BX = 0003h and CX from 0040:0088h (0009h),
      AH kept; AH=12h BL=36h turns the screen off and on (SR01 bit 5
      only, AL = 12h, the sequencer index kept); AX=1A00h returns
      AL = 1Ah, BX = 0008h; other BL and AL come back as given
  bios.state.ah12_select
      AH=12h BL=30h-34h: AL = 12h; 30h the scan line bits of 0040:0089h
      (and 350 lines at the next mode set: 0040:0085h = 14), 31h
      palette loading (bit 3: the DAC kept by a mode set), 32h 46E8h
      = 00h, 08h (and 3C3h = 00h at off), 33h grey summing (bit 1: DAC entry 1 is 05,05,05
      after a mode set), 34h 0040:0087h bit 0; an undefined AL
      comes back as given
"""
from __future__ import annotations
import struct
from typing import Any, Callable

from unicorn.x86_const import UC_X86_REG_AX, UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX
from vgaemu import Machine
from testkit import Ctx, RomCtx, RomTest, TestFn, bda, check, ega64


def t_int10_state_cases(c: Ctx) -> str:
    """AH=1Bh beyond mode 03h (bios-rules B1B-1 to B1B-14, TAB-1 to TAB-7, CONV-9): the static
    functionality table; the alternate DCC of mode 03h (26h = 00h, no second display; the rest of the
    block is bios.mode.ibm_registers' <mode>.state); BX other than 0000h returns as it came; exactly 64 bytes are written; a buffer
    at offset FFF0h wraps in its segment; the scan line code of mode 03h at 200, 350 and 400 lines
    (2Ah); the character blocks after AX=1103h (2Bh, 2Ch, 32h bit 0); the save pointer state with a
    RAM save pointer table (32h); the sequencer and CRTC indexes as found."""
    m = c.machine()

    def state(es: int = 0x0800, di: int = 0, bx: int = 0) -> tuple[int, bytes]:
        for k in range(80):
            m.mu.mem_write(es * 16 + ((di + k) & 0xFFFF), b'\xEE')
        r = m.int10(0x1B00, bx=bx, es=es, di=di)
        return r['ax'] & 0xFF, bytes(m.mem(es * 16 + ((di + k) & 0xFFFF), 1)[0] for k in range(80))

    def chk(name: str, ok: object, detail: str = '') -> None:
        c.sub('bios.state.ah1b.' + name, 'PASS' if ok else 'FAIL', '' if ok else detail)

    m.int10(0x0003)
    m.r['si'], m.r['ci'] = 0x02, 0x0E
    al, b = state()
    chk('indexes', (m.r['si'], m.r['ci']) == (0x02, 0x0E),
        'SR index %02Xh, CR index %02Xh (02h, 0Eh before)' % (m.r['si'], m.r['ci']))
    chk('64_bytes', al == 0x1B and b[64:] == b'\xEE' * 16, 'AL %02Xh, bytes 40h-4Fh %s' % (al, b[64:].hex(' ')))
    off, seg = struct.unpack_from('<HH', b, 0)
    sft = m.mem(seg * 16 + off, 16)
    want = bytes([0xFF, 0xE0, 0x0F, 0, 0, 0, 0, 0x07, 8, 2, 0xFF, 0x0E, 0, 0, 0x3F, 0])
    chk('alt_dcc', b[0x26] == 0x00, 'alternate DCC %02Xh, expected 00h' % b[0x26])
    chk('static_table', seg == 0xC000 and sft == want, '%04X:%04X %s (%s)' % (seg, off, sft.hex(' '), want.hex(' ')))
    chk('rest', b[0x2B:0x40] == bytes([0, 0, 0x21 | (0x10 if not m.mem(0x487, 1)[0] & 1 else 0)]) + bytes(3) +
        bytes([(m.mem(0x487, 1)[0] >> 5) & 3]) + bytes(14), '2Bh-3Fh %s' % b[0x2B:0x40].hex(' '))
    al1, b1 = state(bx=0x0001)
    chk('bx_not_0', al1 == 0x00 and b1 == b'\xEE' * 80, 'AL %02Xh, %s' % (al1, b1[:8].hex(' ')))
    _, bw = state(di=0xFFF0)
    chk('wrap', bw[:64] == b[:64], 'at FFF0h: %s' % bw[:64].hex(' '))
    codes = {}
    for al_lines, name in ((0x00, 200), (0x01, 350), (0x02, 400)):
        m.int10(0x1200 | al_lines, bx=0x30)
        m.int10(0x0003)
        codes[name] = state()[1][0x2A]
    chk('scan_lines', codes == {200: 0, 350: 1, 400: 2}, 'mode 03h lines: code %s' % codes)
    m.int10(0x1103, bx=0x0004)
    _, bb = state()
    chk('blocks', m.r['seq'].get(3) != 0x04 or (bb[0x2B], bb[0x2C], bb[0x32]) == (0, 1, 1),
        'SR03 %02Xh: 2Bh %02Xh 2Ch %02Xh 32h %02Xh (00h 01h 01h)' % (m.r['seq'].get(3, 0), bb[0x2B], bb[0x2C], bb[0x32]))
    m.int10(0x0003)
    spt_old = m.mem(0x4A8, 4)
    off, seg = struct.unpack_from('<HH', spt_old)
    spt = bytearray(m.mem(seg * 16 + off, 28))
    struct.pack_into('<HH', spt, 0x04, 0x0000, 0x0A00)   # a dynamic save area
    struct.pack_into('<HH', spt, 0x0C, 0x0000, 0x0A10)   # a graphics font override
    m.mu.mem_write(0x9000, bytes(spt))
    m.mu.mem_write(0x4A8, struct.pack('<HH', 0x0000, 0x0900))
    _, bs = state()
    m.mu.mem_write(0x4A8, spt_old)
    chk('save_ptr_state', bs[0x32] == 0x0A and b[0x32] == 0x00, '32h %02Xh with the RAM table (0Ah), %02Xh with the ROM\'s (00h)'
        % (bs[0x32], b[0x32]))
    return '64 bytes, alternate DCC, static table, scan lines, blocks, save pointer state'


def video_state_misc_cx0(m: Machine, chk: Callable[[str, object, str], None], setup: Callable[[], None],
                         state: Callable[[], dict[str, Any]]) -> None:
    """t_video_state's cases of B1C-2 (MISC and the CRTC port of 07h back after a 03h set) and B1C-1
    (CX = 0000h saves, restores and writes nothing)."""
    # MISC (bit 0, the CRTC port, included) comes back with the hardware class (B1C-2)
    m.int10(0x07)
    misc7 = m.r['misc']
    m.int10(0x1C01, cx=1, es=0x3000, bx=0)
    m.int10(0x03)
    m.int10(0x1C02, cx=1, es=0x3000, bx=0)
    m.sync()
    chk('restore.misc', m.r['misc'] == misc7 and misc7 & 1 == 0,
        'save in 07h, 03h, restore: MISC %02X, 07h had %02X' % (m.r['misc'], misc7))
    # CX = 0000h: AL = 1Ch, nothing saved, restored or written (B1C-1)
    setup()
    st = state()
    m.mu.mem_write(0x30000, b'\xEE' * 0x400)
    r1 = m.int10(0x1C01, cx=0, es=0x3000, bx=0)
    m.int10(0x13)
    m13 = state()
    r2 = m.int10(0x1C02, cx=0, es=0x3000, bx=0)
    chk('cx0', r1['ax'] & 0xFF == 0x1C and r2['ax'] & 0xFF == 0x1C and state() == m13 and st != m13
        and m.mem(0x30000, 0x400) == b'\xEE' * 0x400,
        'CX=0000h: AL %02X/%02X, the buffer or the state changed' % (r1['ax'] & 0xFF, r2['ax'] & 0xFF))


def t_video_state(c: Ctx) -> str:
    """AH=1Ch save/restore video state (B1C-1 to B1C-8; state.inc), the cases VALIDATE's 'AH=1C' line
    does not reach: AX=1C00h sizes per class (46h, 32h, 304h bytes: 2, 1, 13 and 14 blocks for all),
    reserved CX bits ignored; for every CX 1-7 a save in mode 03h (cursor, DAC entry 1, palette, feature,
    indexes, latches changed) never writes past BX x 64 bytes (B1C00-2), changes nothing (no register,
    index, latch, DAC state or video memory byte: project choice), and after mode 13h the restore
    gives back what its classes hold and leaves the others as mode 13h set them; the restore keeps
    video memory and the BIOS data outside the video fields (B1C-4: the timer 0040:006Ch and the
    keyboard pointers 001Ah-001Dh, 0080h-0083h keep their new values); a save in 07h restored after a
    03h set gives MISC and the CRTC port of 07h back (B1C-2); CX = 0000h saves, restores and writes
    nothing (B1C-1); a buffer that wraps at FFFFh; AX=1C03h a no-op (B1C-8)."""
    m = c.machine()
    chk, report = c.checks('bios.state.ah1c')

    sizes = {}
    for cx in range(8):
        r = m.int10(0x1C00, cx=cx)
        sizes[cx] = r['bx']
        chk('size', r['ax'] & 0xFF == 0x1C, 'AX=1C00h CX=%d: AL=%02X' % (cx, r['ax'] & 0xFF))
    want = {cx: (((0x46 if cx & 1 else 0) + (0x32 if cx & 2 else 0) + (0x304 if cx & 4 else 0)) + 63) // 64
            for cx in range(8)}
    chk('size', sizes == want, 'BX per CX %s, expected %s' % (sizes, want))
    chk('size', m.int10(0x1C00, cx=0xFFFF)['bx'] == want[7], 'AX=1C00h CX=FFFFh: reserved bits counted')

    def setup() -> None:
        m.int10(0x03)
        m.int10(0x0200, bx=0, dx=0x0505)
        m.int10(0x1010, bx=1, dx=0x0100, cx=0x0203)
        m.int10(0x1000, bx=0x2A03)                      # palette register 3
        m.int10(0x1018, bx=0x7F)                        # pixel mask
        m.r['feat'] = 0x08
        m.latch = [0x11, 0x22, 0x33, 0x44]
        m.r['si'], m.r['ci'], m.r['gi'], m.r['ai'] = 0x02, 0x0E, 0x05, 0x23
        m.r['dac_w'], m.r['dac_st'] = 0x40, 0

    def state() -> dict[str, Any]:
        m.sync()
        return dict(regs=m.snapshot(), idx=(m.r['si'], m.r['ci'], m.r['gi'], m.r['ai']), latch=list(m.latch),
                    dac=m.dac_bytes(), dacst=(m.r['dac_w'], m.r.get('dac_st'), m.r.get('pel', 0xFF)),
                    bda=m.mem(0x449, 0x1E) + m.mem(0x484, 7) + m.mem(0x4A8, 4) + m.mem(0x7C, 4) + m.mem(0x10C, 4),
                    equip=(m.mem(0x410, 1)[0] & 0x30,), vram=bytes(m.vram))

    for cx in range(1, 8):
        setup()
        st = state()
        m.mu.mem_write(0x30000, b'\xEE' * 0x500)
        r = m.int10(0x1C01, cx=cx, es=0x3000, bx=0)
        chk('save.al', r['ax'] & 0xFF == 0x1C, 'AX=1C01h CX=%d: AL=%02X' % (cx, r['ax'] & 0xFF))
        used = want[cx] * 64
        chk('save.size', m.mem(0x30000 + used, 0x500 - used) == b'\xEE' * (0x500 - used),
            'AX=1C01h CX=%d wrote past BX x 64 = %d bytes' % (cx, used))
        now = state()
        chk('save.no_change', now == st, 'AX=1C01h CX=%d changed %s' % (cx, [k for k in st if st[k] != now[k]]))
        m.int10(0x13)
        m.latch = [0, 0, 0, 0]
        m.r['dac_w'] = 0
        m13 = state()
        m.mu.mem_write(0x46C, b'\x34\x12')            # the timer count goes on after the save
        keys = (0x41A, b'\x2C\x00\x2E\x00'), (0x480, b'\x1E\x00\x3E\x00')
        for a, v in keys:                               # and keys are typed (B1C-4)
            m.mu.mem_write(a, v)
        r = m.int10(0x1C02, cx=cx, es=0x3000, bx=0)
        chk('restore.al', r['ax'] & 0xFF == 0x1C, 'AX=1C02h CX=%d: AL=%02X' % (cx, r['ax'] & 0xFF))
        got = state()
        chk('restore.timer', m.mem(0x46C, 2) == b'\x34\x12', 'AX=1C02h CX=%d: 0040:006Ch changed' % cx)
        chk('restore.keyboard', all(m.mem(a, 4) == v for a, v in keys),
            'AX=1C02h CX=%d: the keyboard pointers changed' % cx)
        chk('restore.vram', got['vram'] == m13['vram'], 'AX=1C02h CX=%d: video memory changed' % cx)
        for key, cls in (('regs', 1), ('idx', 1), ('latch', 1), ('bda', 2), ('equip', 2), ('dac', 4), ('dacst', 4)):
            exp, other = (st, m13) if cx & cls else (m13, st)
            g = list(got[key]) if key != 'regs' else got['regs'][:]
            e = list(exp[key]) if key != 'regs' else exp['regs'][:]
            if key == 'regs':                           # AR14 belongs to the DAC class
                ar14 = 7 + 25 + 20
                chk('restore.ar14', g[ar14] == (st if cx & 4 else m13)['regs'][ar14], 'CX=%d: AR14 %02X' % (cx, g[ar14]))
                g[ar14] = e[ar14] = 0
            if key == 'idx' and not cx & 1:
                continue                                # the indexes are where the other classes left them
            chk('restore.' + key, g == e, 'AX=1C02h CX=%d: %s %s, expected %s' % (cx, key, g if key != 'dac' else
                '%d entries differ' % sum(1 for k in range(768) if g[k] != e[k]), e if key != 'dac' else ''))
    video_state_misc_cx0(m, chk, setup, state)
    # a buffer that wraps at FFFFh: ES:BX = 2000:FE00h, 896 bytes
    setup()
    st = state()
    m.mu.mem_write(0x20000, b'\xEE' * 0x10000)
    m.int10(0x1C01, cx=7, es=0x2000, bx=0xFE00)
    inside = m.mem(0x2FE00, 0x200) + m.mem(0x20000, 0x380 - 0x200)
    chk('wrap', b'\xEE' * 16 not in inside[:0x78] and m.mem(0x20000 + 0x180, 0xFC80) == b'\xEE' * 0xFC80,
        'AX=1C01h at 2000:FE00h: the block did not wrap within the segment')
    m.int10(0x13)
    m.int10(0x1C02, cx=7, es=0x2000, bx=0xFE00)
    got = state()
    chk('wrap', all(got[k] == st[k] for k in ('regs', 'bda', 'dac')), 'AX=1C02h at 2000:FE00h: %s differ'
        % [k for k in ('regs', 'bda', 'dac') if got[k] != st[k]])
    # AX=1C03h: no change at all (B1C-8)
    setup()
    st = state()
    m.mu.mem_write(0x30000, b'\xEE' * 0x400)
    r = m.int10(0x1C03, cx=7, es=0x3000, bx=0)
    chk('1c03', r['ax'] == 0x1C03 and state() == st and m.mem(0x30000, 0x400) == b'\xEE' * 0x400,
        'AX=1C03h: AX=%04X, state or buffer changed' % r['ax'])
    m.int10(0x03)
    report()
    return 'sizes, CX 1-7 save/restore, MISC, CX 0, wrap, 1C03h'


def t_int10_save_tables(c: Ctx) -> str:
    """The optional tables of the save pointer table at 0040:00A8h, through a RAM copy (B00-12,
    B00-13, B00-15, B00-16; TAB-17 to TAB-25): the dynamic save area gets the mode's AR00-0Fh and
    AR11, the alphanumeric override and the second one (512 characters, SR03) load in mode 03h,
    the graphics override sets INT 43h in mode 12h, the user palette profile overrides AR0Fh, the
    overscan, a DAC entry and the underline; an unlisted mode and default palette loading off
    leave them out."""
    m = c.machine()
    seg, lin = 0x0900, 0x9000
    spt_old = m.mem(0x4A8, 4)
    off, sg = struct.unpack('<HH', spt_old)
    spt = bytearray(m.mem(sg * 16 + off, 0x1C))
    off2, sg2 = struct.unpack_from('<HH', spt, 0x10)
    sec = bytearray(m.mem(sg2 * 16 + off2, 0x1A))
    struct.pack_into('<HHHHHH', spt, 4, 0x100, seg, 0x200, seg, 0x260, seg)
    struct.pack_into('<HH', spt, 0x10, 0x20, seg)
    struct.pack_into('<HHHH', sec, 6, 0x220, seg, 0x240, seg)
    glyph = bytes([0x81, 0x42, 0x24, 0x18] * 4)
    font2 = bytes((k ^ (i * 0x11)) & 0xFF for k in range(256) for i in range(16))
    alpha = struct.pack('<BBHHHHB', 16, 0, 1, 0x41, 0x400, seg, 20) + b'\x03\xFF'
    alpha2 = struct.pack('<BBBHH', 16, 1, 0, 0x1000, seg) + b'\x03\xFF'
    gfx = struct.pack('<BHHH', 30, 16, 0x400, seg) + b'\x12\xFF'
    profile = struct.pack('<B3xHHHHHHHH', 1, 2, 15, 0x300, seg, 1, 5, 0x310, seg) + b'\x03\xFF'
    for a, b in ((0, spt), (0x20, sec), (0x100, b'\xEE' * 256), (0x200, alpha), (0x220, alpha2),
                 (0x240, profile), (0x260, gfx), (0x300, b'\x3A\x05'), (0x310, b'\x11\x22\x33'),
                 (0x400, glyph), (0x1000, font2)):
        m.mu.mem_write(lin + a, bytes(b))
    m.mu.mem_write(0x4A8, struct.pack('<HH', 0, seg))
    m.int10(0x0003)
    cr, sr, ar = m.r['crtc'], m.r['seq'], m.r['atc']
    ibm03 = bytes([0, 1, 2, 3, 4, 5, 0x14, 7, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0])
    area = m.mem(lin + 0x100, 17)
    check(area == ibm03, 'mode 03h: dynamic save area %s, expected the defaults %s' % (area.hex(), ibm03.hex()))
    p2 = bytes(m.planes[2])
    check(p2[0x41 * 32:0x41 * 32 + 16] == glyph, 'mode 03h: the alphanumeric override glyph is not in block 0')
    check(p2[0x40 * 32:0x40 * 32 + 16] != glyph, 'mode 03h: the override glyph went to code 40h')
    check((bda(m, 0x84), bda(m, 0x85, 2)) == (19, 16), 'mode 03h: 0040:0084h %d, 0085h %d, expected 19, 16'
          % (bda(m, 0x84), bda(m, 0x85, 2)))
    bad = [k for k in range(256) if p2[0x4000 + k * 32:0x4000 + k * 32 + 16] != font2[k * 16:k * 16 + 16]]
    check(not bad, 'mode 03h: %d glyphs of the second override are not in block 1 (first %s)' % (len(bad), bad[:1]))
    check(sr.get(3) == 0x04, 'mode 03h: SR03 %s, expected 04h (block 1 for attribute bit 3)' % sr.get(3))
    check((ar.get(0x0F), ar.get(0x11)) == (0x3A, 0x05), 'mode 03h: profile AR0F %s, AR11 %s, expected 3Ah, 05h'
          % (ar.get(0x0F), ar.get(0x11)))
    check(list(m.dac[5]) == [0x11, 0x22, 0x33], 'mode 03h: profile DAC 05h %s' % list(m.dac[5]))
    check(cr.get(0x14, 0) & 0x1F == 15, 'mode 03h: profile underline CR14 %02Xh, expected line 15' % cr.get(0x14, 0))
    m.int10(0x0012)
    vec = struct.unpack('<HH', m.mem(0x10C, 4))
    check(vec == (0x400, seg), 'mode 12h: INT 43h %04X:%04X, expected the override %04X:0400' % (vec[1], vec[0], seg))
    check((bda(m, 0x84), bda(m, 0x85, 2)) == (29, 16), 'mode 12h: 0040:0084h %d, 0085h %d, expected 29, 16'
          % (bda(m, 0x84), bda(m, 0x85, 2)))
    check(list(m.dac[5]) == ega64(5) and ar.get(0x0F) == 0x3F, 'mode 12h (not listed): the profile was applied')
    m.int10(0x1201, bx=0x31)                    # default palette loading off
    m.mu.mem_write(lin + 0x100, b'\xEE' * 17)
    m.int10(0x0003)
    check(m.mem(lin + 0x100, 17) == b'\xEE' * 17, 'palette loading off: the dynamic save area was written')
    check(list(m.dac[5]) == ega64(5) and ar.get(0x0F) == 0x3F, 'palette loading off: the profile was applied')
    m.int10(0x1200, bx=0x31)
    m.int10(0x0001)
    check(sr.get(3) == 0 and bda(m, 0x84) == 24, 'mode 01h (not listed): SR03 %s, 0040:0084h %d'
          % (sr.get(3), bda(m, 0x84)))
    m.mu.mem_write(0x4A8, spt_old)
    return 'dynamic save area, both text overrides, the graphics override and the profile'


def t_display_switch(c: Ctx) -> str:
    """AH=12h BL=35h display switch (VALIDATE's 'AH=12 BL=35 display switch' on the card). B12.35-1:
    AL=02h switches the active video off and saves its state in the 128-byte buffer at ES:DX, AL=03h
    switches it on again from there, AL = 12h when supported; B12.35-2: no more than 128 bytes written.
    B12.35-4: the decoders off and on around them, as BL=32h does (46E8h and 3C3h); the state is the AH=1Ch hardware and BIOS data
    blocks (so mode 13h set while switched off is undone by AL=03h, a valid choice); AL=01h (planar video
    on) and 80h have nothing to switch and return as they came, as AL=04h does (B12-1)."""
    m = c.machine()
    m.int10(0x03)
    m.int10(0x0200, bx=0, dx=0x0A05)
    before, bda = m.snapshot(), m.mem(0x449, 0x1E)
    m.mu.mem_write(0x30000, b'\x55' * 256)
    r = m.int10(0x1202, bx=0x35, es=0x3000, dx=0)
    check(r['ax'] & 0xFF == 0x12, 'AX=1202h BL=35h: AL=%02X, expected 12h (supported)' % (r['ax'] & 0xFF))
    check(m.mem(0x30000, 128) != b'\x55' * 128, 'AX=1202h BL=35h: nothing saved in the switch state buffer')
    check(m.mem(0x30080, 128) == b'\x55' * 128, 'AX=1202h BL=35h: wrote past the 128-byte buffer (B12.35-2)')
    m.int10(0x13)                                       # what the other video's program may leave
    r = m.int10(0x1203, bx=0x35, es=0x3000, dx=0)
    check(r['ax'] & 0xFF == 0x12, 'AX=1203h BL=35h: AL=%02X, expected 12h' % (r['ax'] & 0xFF))
    after = m.snapshot()
    diff = [k for k in range(len(before)) if before[k] != after[k] and k != 7 + 25 + 20]    # AR14: the DAC class
    check(not diff and m.mem(0x449, 0x1E) == bda, 'AX=1203h BL=35h: mode 03h state not back: registers %s, BDA %s'
          % (diff, m.mem(0x449, 0x1E).hex()))
    for al in (0x01, 0x04, 0x80):
        snap, buf = m.snapshot(), m.mem(0x30000, 256)
        r = m.int10(0x1200 | al, bx=0x35, es=0x3000, dx=0)
        check(r['ax'] & 0xFF == al and m.snapshot() == snap and m.mem(0x30000, 256) == buf,
              'AX=12%02Xh BL=35h: not a no-op (AL=%02X)' % (al, r['ax'] & 0xFF))
    m.int10(0x03)
    return 'AL=02h saves 128 bytes at most, AL=03h restores, AL=01h/04h/80h no-ops'


def t_int10_ident(c: RomCtx) -> None:
    """AH=04h returns AH = 00h (no light pen, the rest as given); AH=12h BL=10h returns BX = 0003h
    and CX from 0040:0088h (0009h), AH kept; AH=12h BL=36h turns the screen off and on (SR01 bit
    5 only, AL = 12h, the sequencer index kept); AX=1A00h returns AL = 1Ah, BX = 0008h; other BL
    and AL come back as given."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')           # mode 03h: the CRTC at 3D4h

    def call(ax: int, bx: int) -> tuple[int, int, int]:
        """INT 10h with AX, BX and CX = 1234h; the returned AX, BX, CX."""
        m.far_call(bytes([0xB8]) + struct.pack('<H', ax) + bytes([0xBB]) + struct.pack('<H', bx)
                   + b'\xB9\x34\x12\xCD\x10\xF4')
        ax, bx, cx = (m.mu.reg_read(r) & 0xFFFF for r in (UC_X86_REG_EAX, UC_X86_REG_EBX,
                                                           UC_X86_REG_ECX))
        return ax, bx, cx

    ax, bx, cx = call(0x1200, 0xFF10)            # BH = FFh: a caller's test that BH changed
    check(bx == 0x0003 and cx == 0x0009 and ax >> 8 == 0x12,
          'AH=12h BL=10h: AX %04X BX %04X CX %04X, expected AH 12h, BX 0003h, CX 0009h' % (ax, bx, cx))
    ax, bx, cx = call(0x1200, 0xFF20)            # BL=20h: returns nothing, every register as given
    check(ax == 0x1200 and bx == 0xFF20 and cx == 0x1234,
          'AH=12h BL=20h changed AX %04X BX %04X CX %04X' % (ax, bx, cx))
    ax, bx, cx = call(0x04AA, 0x5678)            # AH=04h: no light pen (M1-LPEN)
    check(ax == 0x00AA and bx == 0x5678 and cx == 0x1234,
          'AH=04h: AX %04X BX %04X CX %04X, expected AX 00AAh, the rest as given' % (ax, bx, cx))
    sr = m.r['seq']
    sr01 = sr.get(1, 0)
    m.far_call(b'\xBA\xC4\x03\xB0\x04\xEE\xF4')     # mov dx,3C4h ; mov al,04h ; out dx,al: index 4
    ax, bx, cx = call(0x1201, 0x0036)            # screen off
    check(ax & 0xFF == 0x12 and sr.get(1, 0) == sr01 | 0x20 and m.r['si'] == 4,
          'AH=12h BL=36h AL=01h: AL %02Xh, SR01 %02Xh (was %02Xh), index %02Xh'
          % (ax & 0xFF, sr.get(1, 0), sr01, m.r['si']))
    ax, bx, cx = call(0x1200, 0x0036)            # screen on
    check(ax & 0xFF == 0x12 and sr.get(1, 0) == sr01 & ~0x20,
          'AH=12h BL=36h AL=00h: AL %02Xh, SR01 %02Xh' % (ax & 0xFF, sr.get(1, 0)))
    ax, bx, cx = call(0x1202, 0x0036)            # AL=02h: undefined, as given
    check(ax == 0x1202 and sr.get(1, 0) == sr01 & ~0x20, 'AH=12h BL=36h AL=02h: AX %04X' % ax)
    ax, bx, cx = call(0x1A00, 0xFFFF)
    check(ax & 0xFF == 0x1A and bx == 0x0008, 'AX=1A00h: AX %04X BX %04X, expected AL 1Ah, BX 0008h'
          % (ax, bx))
    ax, bx, cx = call(0x1A02, 0xFFFF)            # AL=02h: unsupported, as given (B1A-1)
    check(ax == 0x1A02 and bx == 0xFFFF, 'AX=1A02h: AX %04X BX %04X, expected as given' % (ax, bx))


def t_int10_alt(c: RomCtx) -> None:
    """AH=12h BL=30h-34h: AL = 12h; 30h the scan line bits of 0040:0089h (and 350 lines at the next
    mode set: 0040:0085h = 14), 31h palette loading (bit 3: the DAC kept by a mode set), 32h
    46E8h = 00h, 08h (and 3C3h = 00h at off), 33h grey summing (bit 1: DAC entry 1 is 05,05,05
    after a mode set), 34h 0040:0087h bit 0; an undefined AL comes back as given."""
    m, _ = c.hooked()

    def bda(a: int) -> int:
        """The BIOS data byte 0040:a."""
        return m.mem(0x400 + a, 1)[0]

    def alt(bl: int, al: int) -> int:
        """INT 10h AH=12h with BL, AL; the returned AL."""
        m.far_call(bytes([0xB3, bl, 0xB8, al, 0x12, 0xCD, 0x10, 0xF4]))
        return m.mu.reg_read(UC_X86_REG_AX) & 0xFF

    def mode3() -> None:
        """INT 10h AX=0003h."""
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')

    saved = bda(0x89), bda(0x88), bda(0x87)
    try:
        check(alt(0x30, 1) == 0x12 and bda(0x89) & 0x90 == 0x00 and bda(0x88) & 0x0F == 0x09,
              'BL=30h AL=01h: 0089h %02Xh 0088h %02Xh' % (bda(0x89), bda(0x88)))
        mode3()
        check(bda(0x85) == 14, 'BL=30h AL=01h, then mode 03h: character height %d, expected 14' % bda(0x85))
        check(alt(0x30, 0) == 0x12 and bda(0x89) & 0x90 == 0x80 and bda(0x88) & 0x0F == 0x08,
              'BL=30h AL=00h: 0089h %02Xh 0088h %02Xh' % (bda(0x89), bda(0x88)))
        check(alt(0x30, 2) == 0x12 and bda(0x89) & 0x90 == 0x10, 'BL=30h AL=02h: 0089h %02Xh' % bda(0x89))
        check(alt(0x30, 3) == 0x03 and bda(0x89) & 0x90 == 0x10, 'BL=30h AL=03h was not returned as given')
        m.dac[1] = [1, 2, 3]
        check(alt(0x31, 1) == 0x12 and bda(0x89) & 0x08, 'BL=31h AL=01h: 0089h %02Xh' % bda(0x89))
        mode3()
        check(m.dac[1] == [1, 2, 3], 'palette loading off, a mode set changed DAC entry 1: %s' % m.dac[1])
        check(alt(0x31, 0) == 0x12 and not bda(0x89) & 0x08, 'BL=31h AL=00h: 0089h %02Xh' % bda(0x89))
        check(alt(0x33, 0) == 0x12 and bda(0x89) & 0x02, 'BL=33h AL=00h: 0089h %02Xh' % bda(0x89))
        mode3()
        check(m.dac[1] == [5, 5, 5], 'grey summing on: DAC entry 1 %s, expected 05,05,05' % m.dac[1])
        check(alt(0x33, 1) == 0x12 and not bda(0x89) & 0x02, 'BL=33h AL=01h: 0089h %02Xh' % bda(0x89))
        mode3()
        check(m.dac[1] == [0, 0, 0x2A], 'grey summing off again: DAC entry 1 %s' % m.dac[1])
        n, n3 = len(m.p46e8), len(m.p3c3)
        check(alt(0x32, 1) == 0x12 and alt(0x32, 0) == 0x12 and m.p46e8[n:] == [0x00, 0x08],
              'BL=32h AL=01h, 00h: 46E8h writes %s, expected 00h, 08h' % m.p46e8[n:])
        check(m.p3c3[n3:] == [0x00],
              'BL=32h AL=01h, 00h: 3C3h writes %s, expected 00h (off) only (issue #58)' % m.p3c3[n3:])
        check(alt(0x34, 1) == 0x12 and bda(0x87) & 0x01, 'BL=34h AL=01h: 0087h %02Xh' % bda(0x87))
        check(alt(0x34, 0) == 0x12 and not bda(0x87) & 0x01, 'BL=34h AL=00h: 0087h %02Xh' % bda(0x87))
        check(alt(0x34, 2) == 0x02, 'BL=34h AL=02h was not returned as given')
    finally:
        for a, v in zip((0x89, 0x88, 0x87), saved):
            m.mu.mem_write(0x400 + a, bytes([v]))
        mode3()


def t_state_blink(c: Ctx) -> str:
    """AH=1Bh reports the live blink setting after AX=1003h (B1003-3)."""
    m = c.machine()
    for mode in (0x03, 0x07):
        m.int10(mode)
        for blink in (0, 1, 0):
            m.int10(0x1003, bx=blink)
            what = f'mode {mode:02X}h after AX=1003h BL={blink}'
            check((m.r['atc'][0x10] >> 3 & 1, bda(m, 0x65) >> 5 & 1) == (blink, blink),
                  f'{what}: AR10 and 0040:0065h did not record the setting')
            r = m.int10(0x1B00, bx=0, es=0x2000, di=0x100)
            check(r['ax'] & 0xFF == 0x1B, f'{what}: AH=1Bh did not return AL=1Bh')
            flags = m.mem(0x2012D, 1)[0]
            check(flags >> 5 & 1 == blink, f'{what}: AH=1Bh state flags {flags:02X}h, expected bit 5 = {blink}')
    return 'AH=1Bh reports blink and intensity in 03h and 07h'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.state.ah1b', t_int10_state_cases, 'vga emu cleanroom clean'),
    ('bios.state.blink', t_state_blink, 'vga emu cleanroom clean'),
    ('bios.state.ah1c', t_video_state, 'vga emu cleanroom clean'),
    ('bios.state.save_pointer_table', t_int10_save_tables, 'vga emu cleanroom clean'),
    ('bios.state.display_switch', t_display_switch, 'vga emu cleanroom clean'),
    ('bios.state.ident', RomTest(t_int10_ident), 'rom emu cleanroom clean'),
    ('bios.state.ah12_select', RomTest(t_int10_alt), 'rom emu cleanroom clean'),
]
