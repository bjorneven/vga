"""tests_bios_mode.py - bios.mode: the standard mode sets (AH=00h).

Modes 00h-13h: what AH=00h programs (the IBM registers, the rules of the mode tables),
the BIOS data it sets, 200, 350 and 400 lines, monochrome, and the S3 registers a mode
set puts back whatever a driver left there. The default palettes are bios.palette.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.mode.00h-13h
      INT 10h AH=00h for each standard mode: AH=0Fh, the BIOS data area (0040:0049h, 4Ah,
      84h, 85h), text or graphics and the buffer address (GR06, AR10), the resolution the
      CRTC, sequencer and attribute registers give, and the refresh rate of the IBM VGA
      modes (70 Hz; 60 Hz for the 480-line modes 11h and 12h)
  bios.mode.text_350_400
      AH=00h sets modes 00h-03h and 07h at 400 and 350 lines (0040:0089h
      bits 7, 4): AH=0Fh, columns, CRTC port, 0040:0065h, character
      height, equipment bits 5-4, MISC, and the buffer (B800h or B000h)
      cleared to 0720h; mode 07h at 350 lines is 9x14 (MISC A6h, SR01 bit 0 = 0)
  bios.mode.keep_memory
      AH=00h with AL bit 7 in every standard mode: memory kept (planes 0 and 1
      in text), 0087h bit 7 and AH=0Fh AL bit 7 (B00-4, B0F-2); AH=12h BL=31h:
      AR00-0F, AR11 and the DAC kept by a mode set, the defaults back when on
      again; numbers the ROM does not have (08h-0Ch, 14h-3Fh, 54h-5Fh) change
      nothing (B00-23)
  bios.mode.ibm_registers
      every VGA mode in validate/vgaref.inc: the registers VGATEST establishes (MISC, FEAT,
      CR00-18, vgamask) and the AH=1Bh state block equal the IBM reference; one check per
      mode for the registers (bios.mode.ibm_registers.03h) and one for the state block (...state)
  bios.mode.register_rules
      (emulator only) SR01/02/04, GR00-08, AR00-14h and CR0E/CR0F after every standard
      mode set (00h-03h at 200, 350 and 400 lines, 07h at 350 and 400) against MODE-17 to
      MODE-28, one check per mode and scan line count; every parameter table entry of a VGA
      mode set against the same rules, entries 00h-03h against TAB-31 (mode_rules.table)
  bios.mode.200_lines
      (emulator only) modes 00h-03h at 200 lines (AH=12h BL=30h AL=00h): the registers of
      Ferraro Table 9.6's 200-line columns, the BIOS data (8-line characters), the CGA
      palette and the 8x8 font in plane 2, one check per mode; AX=1112h/1111h there
      (display end rows x H x 2 - 1); AL=02h gives 400 lines again, and 07h has no
      200-line form
  bios.mode.mono
      (emulator only) monochrome addressing: mode 07h from colour and back (CRTC port, MISC,
      equipment word bits 4-5, BDA), the grey of attributes 00h/07h/0Fh in 07h (00/2A/3F),
      text output, cursor and scrolls at B000, 350 lines,
      mode 0Fh pixels and characters, every DCC table pair through AX=1A01h/1A00h, a mixed
      sequence of mono and colour mode sets
  bios.mode.font_load
      AH=00h loads the same font into plane 2 when a program left
      GR01 (set/reset), GR03 (XOR) and GR08 (bit mask) changed
  bios.mode.attr_flipflop
      a mode set turns the video on (AR index bit 5) with the flip-flop at "index",
      whatever moved it after AR00-14 were loaded: AR index 20h and AR14 = 00h afterwards
      (B00-8, B00-9; issue #148)
  bios.mode.cr45_hw_cursor_off
      a mode set turns the hardware cursor off (CR45 = 00h, as POST leaves it) whatever a
      driver left there (project choice, issue #149)
  bios.mode.cr53_mmio_off
      a mode set turns memory-mapped I/O off (CR53 = 00h, as POST leaves it) whatever a
      driver left there, so the font load reaches plane 2 (Windows 98's S3 driver leaves
      CR53 = 10h; project choice, issue #153)
  bios.mode.sra_2mclk_writes
      POST sets SRA bit 7 (2-MCLK CPU writes, issue #186) at every MCLK (_m50, _m55, _m60;
      decision SRA7-ALL, issue #467), and it stays so in every standard mode and twelve VESA modes; after a
      driver's SRA = 00h
      each mode set leaves it 00h (MODE-150, issue #365)
  bios.mode.never_written
      no mode set (AH=00h 00h-13h and 4F02h every VESA mode, with and without the keep
      bit) writes a register of MODE-150: SR10/SR11, CR36, CR37, CR68, CR59/CR5A, CR41,
      CR52, CR6B, CR6C, CR66, SRA, SRD (issue #365); on an image with HAS_CR66_ENH (86c765_*.vbi)
      but CR66 bit 0 alone cleared in a VGA mode set (MODE-163, bios.mode.cr66_enh_off)
  bios.mode.cr66_enh_off
      on an image with HAS_CR66_ENH (86c765_*.vbi) a VGA mode set (AH=00h 03h, 12h, 13h, 4F02h
      102h) leaves CR66 bit 0 = 0 and the other bits as found, and a packed or direct colour
      mode set (4F02h 101h, 111h, 114h) writes no CR66 (MODE-163, VP-REG-1; issue #500); on the
      86c764 images no mode set writes CR66 (bios.mode.never_written)
  bios.mode.cr31_memory_path
      every standard mode set leaves CR31 bit 2 = 1 (the 16-bit VGA memory path) and bit 3
      = 0, also right after 101h; 102h and 104h CR31 = 05h; the packed and direct colour
      VESA modes CR31 = 0Dh, bit 2 with the enhanced mapping, after mode 03h (issue #186)
  bios.mode.driver_putback
      (emulator only) a display driver that puts its own MISC (2Fh) and CR58 (12h) back
      at the mode set's first 4AE8h/9AE8h access (Windows 98 on the Trio64V+, issue #220):
      AX=0083h from 4F02h 114h still gives MISC 67h, CR58 bit 4 = 0 and 70 Hz
"""
from __future__ import annotations
import os, struct
from typing import Any, Callable

from unicorn.x86_const import UC_X86_REG_AX
from vgaemu import Machine, REGNAMES
import testkit  # IMAGE_MCLK, set when the image is loaded
from testkit import (Ctx, FIFO_M, MODES, REPO, Recorder, RomCtx, RomTest, Skip, TOOLS, TTY_MODES, TestFn, bda,
                     cga, check, read_vgaref, rom_has, word)


# mode: columns, buffer, CRTC port, 0040:0065h, equipment bits 5-4, MISC at 400 and 350 lines
TEXT_MODE_SETS = {0x00: (40, 0xB8000, 0x3D4, 0x2C, 0x20, 0x67, 0xA3),
         0x01: (40, 0xB8000, 0x3D4, 0x28, 0x20, 0x67, 0xA3),
         0x02: (80, 0xB8000, 0x3D4, 0x2D, 0x20, 0x67, 0xA3),
         0x03: (80, 0xB8000, 0x3D4, 0x29, 0x20, 0x67, 0xA3),
         0x07: (80, 0xB0000, 0x3B4, 0x29, 0x30, 0x66, 0xA6)}


def t_int10_modes(c: RomCtx) -> None:
    """AH=00h sets modes 00h-03h and 07h at 400 and 350 lines (0040:0089h bits 7, 4): AH=0Fh,
    columns, CRTC port, 0040:0065h, character height, equipment bits 5-4, MISC, and the buffer
    (B800h or B000h) cleared to 0720h; mode 07h at 350 lines is 9x14 (MISC A6h, SR01 bit 0 = 0)."""
    m, _ = c.hooked()
    vga = m.mem(0x489, 1)[0]
    try:
        for lines in (400, 350):
            # the scan line choice for the next mode sets: 0040:0089h bit 4 = 1 for 400 lines,
            # bits 7 and 4 = 0 for 350 (BDA-16)
            m.mu.mem_write(0x489, bytes([vga & 0x6F | (0x10 if lines == 400 else 0)]))
            for mode, (cols, buf, port, cga, equip, misc4, misc3) in TEXT_MODE_SETS.items():
                m.mu.mem_write(buf, b'\x55\xAA' * 8)          # not blanks: the mode set must clear it
                # mov ax,00mmh ; int 10h ; mov ah,0Fh ; int 10h ; hlt
                m.far_call(bytes([0xB8, mode, 0x00, 0xCD, 0x10, 0xB4, 0x0F, 0xCD, 0x10, 0xF4]))
                ax = m.mu.reg_read(UC_X86_REG_AX)
                what = 'mode %02Xh at %d lines' % (mode, lines)
                check(ax == cols << 8 | mode, '%s: AH=0Fh AX %04X' % (what, ax))
                check(struct.unpack('<H', m.mem(0x463, 2))[0] == port, '%s: CRTC port %r' % (what, m.mem(0x463, 2)))
                check(m.mem(0x465, 1)[0] == cga, '%s: 0040:0065h %02Xh, expected %02Xh'
                      % (what, m.mem(0x465, 1)[0], cga))
                height = 16 if lines == 400 else 14
                check(m.mem(0x485, 1)[0] == height, '%s: character height %d' % (what, m.mem(0x485, 1)[0]))
                check(m.mem(0x410, 1)[0] & 0x30 == equip, '%s: equipment %02Xh' % (what, m.mem(0x410, 1)[0]))
                misc = misc4 if lines == 400 else misc3
                check(m.r['misc'] == misc, '%s: MISC %02Xh, expected %02Xh' % (what, m.r['misc'], misc))
                check(m.mem(buf, 16) == b'\x20\x07' * 8, '%s: buffer %05Xh not cleared' % (what, buf))
                if mode == 0x07:                         # 9 dots wide at 350 and 400 lines (MODE-12)
                    check(m.r['seq'].get(1, 0) & 1 == 0, '%s: SR01 %02Xh, 8 dots' % (what, m.r['seq'].get(1, 0)))
    finally:
        # back to POST's state, mode 03h at 400 lines, for the tests that follow
        m.mu.mem_write(0x489, bytes([vga]))
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


KEEP_MODES = (0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x0D, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x13)


TEXT_MODES = (0x00, 0x01, 0x02, 0x03, 0x07)


def _vram_pattern(m: Recorder) -> bytes:
    """Video memory filled with a pattern no mode set writes (each byte its offset's low bits XOR
    5Ah); returns it."""
    m.sync()
    pat = bytes((i * 7 ^ 0x5A) & 0xFF for i in range(256)) * (len(m.vram) // 256)
    m.vram[:] = pat
    m.reload_window()
    return pat


def _modeset_palette(m: Recorder) -> None:
    """t_int10_modeset, AH=12h BL=31h: palette loading off keeps AR00-AR0F, AR11 and the DAC over a
    mode set of 03h and of 12h; on again, the defaults come back."""
    for mode in (0x03, 0x12):
        m.int10(mode)
        default = [m.r['atc'].get(i, 0) for i in range(16)], m.r['atc'].get(0x11, 0), m.dac_bytes()
        check(m.int10(0x1201, bx=0x31)['ax'] & 0xFF == 0x12, 'AX=1201h BL=31h: AL not 12h')
        own = [(i * 5 + 3) & 0x3F for i in range(16)]
        for i, v in enumerate(own):
            m.int10(0x1000, bx=v << 8 | i)
        m.int10(0x1001, bx=0x2A00)
        m.int10(0x1010, bx=1, cx=0x0A0B, dx=0x0C00)        # DAC entry 1 = 0Ch, 0Bh, 0Ah
        before = [m.r['atc'].get(i, 0) for i in range(16)], m.r['atc'].get(0x11, 0), m.dac_bytes()
        m.int10(mode)
        after = [m.r['atc'].get(i, 0) for i in range(16)], m.r['atc'].get(0x11, 0), m.dac_bytes()
        check(after == before, 'mode %02Xh with palette loading off: %s changed (B12.31-2)'
              % (mode, ', '.join(n for n, a, b in zip(('AR00-AR0F', 'AR11', 'the DAC'), after, before) if a != b)))
        m.int10(0x1200, bx=0x31)
        m.int10(mode)
        after = [m.r['atc'].get(i, 0) for i in range(16)], m.r['atc'].get(0x11, 0), m.dac_bytes()
        check(after == default, 'mode %02Xh with palette loading on again: %s not the defaults'
              % (mode, ', '.join(n for n, a, b in zip(('AR00-AR0F', 'AR11', 'the DAC'), after, default) if a != b)))


def _modeset_unknown(m: Recorder) -> None:
    """t_int10_modeset, B00-23: AH=00h with a number the ROM does not have changes nothing. The ROM's
    own extended numbers (AH=0Fh after each VESA mode it lists, S3M-1, and 49h, 4Bh) are left out."""
    own = {0x49, 0x4B}
    for mode in range(0x100, 0x120):
        if m.int10(0x4F02, bx=mode)['ax'] == 0x004F:
            own.add(m.int10(0x0F00)['ax'] & 0x7F)
    m.int10(0x0003)
    m.int10(0x0200, dx=0x0A05)                          # the cursor at row 10, column 5
    m.int10(0x0E41)
    for n in [*range(0x08, 0x0D), *range(0x14, 0x40), *range(0x54, 0x60)]:
        if n in own:
            continue
        m.sync()
        before = m.snapshot(), m.mem(0x400, 0x100), bytes(m.vram), m.dac_bytes(), dict(m.r['crtc']), dict(m.r['seq'])
        m.int10(n)
        m.sync()
        after = m.snapshot(), m.mem(0x400, 0x100), bytes(m.vram), m.dac_bytes(), dict(m.r['crtc']), dict(m.r['seq'])
        ax = m.int10(0x0F00)['ax']
        diff = [w for w, a, b in zip(('the VGA registers', 'the BIOS data', 'video memory', 'the DAC',
                                      'the CRTC registers', 'the sequencer'), after, before) if a != b]
        check(not diff and ax == 0x5003, 'AX=00%02Xh, a mode the ROM does not have: %s changed, AH=0Fh AX %04X '
              '(B00-23)' % (n, ', '.join(diff) or 'nothing', ax))


def t_int10_modeset(c: RomCtx) -> None:
    """AH=00h paths beyond the plain mode set. AL bit 7 (B00-4, B00-6, B0F-2) in every standard mode:
    video memory kept (in the text modes planes 0 and 1; plane 2 takes the font), 0040:0049h the
    mode, 0040:0087h bit 7 set and AH=0Fh AL with bit 7; the same mode without bit 7 clears both.
    AH=12h BL=31h AL=01h (B12.31-2): a mode set keeps AR00-AR0F, AR11 and the DAC; with AL=00h the
    next mode set loads the defaults again. Mode numbers the ROM does not have (B00-23: 08h-0Ch,
    14h-3Fh and other vendors' 54h-5Fh where the ROM has no mode): the registers, the BIOS data,
    video memory and the DAC unchanged, AH=0Fh still the old mode."""
    m, _ = c.hooked()
    for mode in KEEP_MODES:
        m.int10(mode)
        pat = _vram_pattern(m)
        m.int10(0x80 | mode)
        m.sync()
        what = 'AX=00%02Xh' % (0x80 | mode)
        if mode in TEXT_MODES:
            kept = all(m.vram[i::4] == pat[i::4] for i in (0, 1))
        else:
            kept = m.vram == pat
        check(kept, '%s: video memory not kept (%s)' % (what, 'planes 0 and 1' if mode in TEXT_MODES else 'all'))
        al = m.int10(0x0F00)['ax'] & 0xFF
        check(m.mem(0x449, 1)[0] == mode and m.mem(0x487, 1)[0] & 0x80 and al == 0x80 | mode,
              '%s: 0049h %02Xh, 0087h %02Xh, AH=0Fh AL %02Xh (B00-4, B0F-2)' % (what, m.mem(0x449, 1)[0],
                                                                                 m.mem(0x487, 1)[0], al))
        m.int10(mode)
        al = m.int10(0x0F00)['ax'] & 0xFF
        check(not m.mem(0x487, 1)[0] & 0x80 and al == mode, 'AX=00%02Xh after %s: 0087h %02Xh, AH=0Fh AL %02Xh'
              % (mode, what, m.mem(0x487, 1)[0], al))
    _modeset_palette(m)
    _modeset_unknown(m)


def read_vgamask() -> list[int]:
    """vgaref.inc's vgamask: 1 where vgaref holds a value VGATEST establishes (MISC, FEAT, CR00-18)."""
    t = open(os.path.join(TOOLS, 'validate', 'vgaref.inc')).read()
    k = t.index('vgamask:')
    return [int(x) for x in t[k:].split('\n')[1].split(';')[0].strip()[3:].split(',')]


# 0040:0065h and 0040:0066h after AH=00h (BDA-10, BDA-11, B0B-8): 00h-07h write them, 0Dh-13h leave them
CGA_COPIES = {0x00: (0x2C, 0x30), 0x01: (0x28, 0x30), 0x02: (0x2D, 0x30), 0x03: (0x29, 0x30),
              0x04: (0x2A, 0x30), 0x05: (0x2E, 0x30), 0x06: (0x1E, 0x3F), 0x07: (0x29, 0x30)}


def t_int10_cga_copies(c: RomCtx) -> None:
    """With 5Ah put in 0040:0065h and 0040:0066h, AH=00h with 00h-07h writes BDA-10's and BDA-11's
    values, and with 0Dh-13h leaves both 5Ah (B0B-8, decision B0B-KEEP); AH=1Bh offsets 20h and 21h
    return the two bytes (B0B-9). 4F02h: a graphics mode leaves them as 13h does, a text mode
    writes 03h's (project choice, vga/mode/modes.inc)."""
    m, _ = c.hooked()
    sets = [(mode, bytes([0xB8, mode, 0x00, 0xCD, 0x10])) for mode in [*range(8), *range(0x0D, 0x14)]]
    # mov ax,4F02h ; mov bx,nnnh ; int 10h
    sets += [(n, bytes([0xB8, 0x02, 0x4F, 0xBB, n & 0xFF, n >> 8, 0xCD, 0x10])) for n in (0x101, 0x109)]
    want = {**CGA_COPIES, 0x109: CGA_COPIES[0x03]}
    try:
        for mode, code in sets:
            m.mu.mem_write(0x465, b'\x5A\x5A')
            # ... ; mov ax,0800h ; mov es,ax ; xor di,di ; mov ax,1B00h ; xor bx,bx ; int 10h ; hlt
            m.far_call(code + bytes([0xB8, 0x00, 0x08, 0x8E, 0xC0, 0x31, 0xFF, 0xB8, 0x00, 0x1B, 0x31, 0xDB,
                                     0xCD, 0x10, 0xF4]))
            exp = want.get(mode, (0x5A, 0x5A))
            got = tuple(m.mem(0x465, 2))
            check(got == exp, 'mode %02Xh: 0040:0065h/0066h %02Xh/%02Xh, expected %02Xh/%02Xh' % (mode, *got, *exp))
            sb = tuple(m.mem(0x8020, 2))
            check(sb == exp, 'mode %02Xh: AH=1Bh offsets 20h/21h %02Xh/%02Xh, expected %02Xh/%02Xh' % (mode, *sb, *exp))
    finally:
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


def t_vga_registers(c: Ctx) -> str:
    """Every mode of vgaref.inc: the registers VGATEST establishes (vgamask: MISC, FEAT, CR00-18) and
    the AH=1Bh state block equal the IBM reference after the mode set. One check per mode for the
    registers (bios.mode.ibm_registers.<mode>h[.350]) and one for its state block (...state)."""
    ents, _ = read_vgaref()
    mask = read_vgamask()
    m = c.machine()
    for mode, memtype, regs, ds in ents:
        tag = '%02Xh%s' % (mode, ' 350' if memtype & 0x80 else '')
        name = 'bios.mode.ibm_registers.%02xh%s' % (mode, '.350' if memtype & 0x80 else '')
        if memtype & 0x80:
            m.int10(0x1201, bx=0x30)
        m.int10(mode)
        snap = m.snapshot()
        errs = ['%s=%02X(%02X)' % (REGNAMES[j], a, e) for j, (a, e) in enumerate(zip(snap, regs))
                if mask[j] and a != e]
        c.sub(name, 'FAIL' if errs else 'PASS', '%s: %d differences: %s' % (tag, len(errs), ' '.join(errs[:12]))
              if errs else '')
        sb = m.state_block()[4:51]
        errs = []
        for j, (a, e) in enumerate(zip(sb, ds)):
            off = j + 4
            if off in (0x26, 0x2D):                          # model artefacts (equipment, flags)
                continue
            if a != e:
                errs.append('DS+%02X=%02X(%02X)' % (off, a, e))
        c.sub(name + '.state', 'FAIL' if errs else 'PASS', '%s: %d differences: %s' % (tag, len(errs), ' '.join(errs[:12]))
              if errs else '')
        if memtype & 0x80:
            m.int10(0x1202, bx=0x30)
    return '%d modes' % len(ents)


MODE_RULE_PALETTE = {          # MODE-24: AR00-0Fh of the modes with a palette of their own
    0x04: [0x00, 0x13, 0x15, 0x17, 0x02, 0x04, 0x06, 0x07] + list(range(0x10, 0x18)),
    0x06: [0x00] + [0x17] * 15, 0x07: [0x00] + [0x08] * 7 + [0x10] + [0x18] * 7,
    0x0F: [0x00, 0x08, 0x00, 0x00, 0x18, 0x18, 0x00, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00, 0x18, 0x00, 0x00],
    0x11: [0x00] + [0x3F] * 15, 0x13: list(range(16))}


def mode_rules(mode: int, lines: int) -> dict[str, int]:
    """What a program reads after AH=00h with a standard mode at 200, 350 or 400 lines (lines counts
    for 00h-03h only): SR01, SR02, SR04 (MODE-17 to MODE-19), GR00-08 (MODE-20 to MODE-23),
    AR00-14h (MODE-24 to MODE-27) and CR0E/CR0F (MODE-28)."""
    text = mode <= 3 or mode == 7
    nine = mode == 7 or mode <= 3 and lines == 400                      # MODE-12
    r = {'SR01': (0 if nine else 1) | (8 if mode in (0, 1, 4, 5, 0x0D) else 0),
         'SR02': 0x03 if text or mode in (4, 5) else 0x01 if mode == 6 else 0x0F,
         'SR04': 0x02 if text or mode in (4, 5) else 0x0E if mode == 0x13 else 0x06,
         'GR05': 0x10 if text else 0x30 if mode in (4, 5) else 0x40 if mode == 0x13 else 0x00,
         'GR06': (0x0E if mode <= 3 else 0x0A if mode == 7 else 0x0F if mode in (4, 5)
                  else 0x0D if mode == 6 else 0x05),
         'GR07': (0x0F if mode in (0x0D, 0x0E, 0x10, 0x12, 0x13) else 0x05 if mode == 0x0F
                  else 0x01 if mode == 0x11 else 0x00),
         'GR08': 0xFF,
         'AR10': (0x0C if mode <= 3 and nine else 0x08 if mode <= 3 else 0x0E if mode == 7
                  else 0x0B if mode == 0x0F else 0x41 if mode == 0x13 else 0x01),
         'AR11': 0x00,
         'AR12': 0x03 if mode in (4, 5) else 0x01 if mode == 6 else 0x05 if mode == 0x0F else 0x0F,
         'AR13': 0x08 if nine else 0x00, 'AR14': 0x00, 'CR0E': 0x00, 'CR0F': 0x00}
    r.update({'GR%02X' % i: 0x00 for i in range(5)})
    if mode <= 3 and lines == 200 or mode in (0x0D, 0x0E):
        pal = list(range(8)) + list(range(0x10, 0x18))
    elif mode <= 3 or mode in (0x10, 0x12):
        pal = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x14, 0x07] + list(range(0x38, 0x40))   # B00-11
    else:
        pal = MODE_RULE_PALETTE[4 if mode == 5 else mode]
    r.update({'AR%02X' % i: v for i, v in enumerate(pal)})
    return r


# TAB-14/TAB-15: parameter table entry -> (mode, lines) for the entries a VGA mode set reads
TABLE_ENTRIES = {**{e: (e, 200) for e in range(4)}, 0x04: (0x04, 0), 0x05: (0x05, 0), 0x06: (0x06, 0),
                 0x07: (0x07, 350), 0x0D: (0x0D, 0), 0x0E: (0x0E, 0), 0x11: (0x0F, 0), 0x12: (0x10, 0),
                 **{0x13 + k: (k, 350) for k in range(4)}, 0x17: (0x01, 400), 0x18: (0x03, 400),
                 0x19: (0x07, 400), 0x1A: (0x11, 0), 0x1B: (0x12, 0), 0x1C: (0x13, 0)}


def table_rule_errors(e: bytes, mode: int, lines: int) -> list[str]:
    """The registers of one parameter table entry (TAB-13 layout) against mode_rules; for entries
    00h-03h also TAB-31's bytes 00h-04h, MISC = 63h, CR09 = C7h and CR0A/CR0B = 06h/07h."""
    want = mode_rules(mode, lines)
    offs = {'SR%02X' % i: 0x04 + i for i in (1, 2, 4)}
    offs.update({'CR0E': 0x0A + 0x0E, 'CR0F': 0x0A + 0x0F})
    offs.update({'AR%02X' % i: 0x23 + i for i in range(0x14)})
    offs.update({'GR%02X' % i: 0x37 + i for i in range(9)})
    errs = ['%s=%02X(%02X)' % (r, e[o], want[r]) for r, o in offs.items() if e[o] != want[r]]
    if lines == 200:
        tab31 = bytes([0x28 if mode < 2 else 0x50, 0x18, 0x08, 0x00, 0x08 if mode < 2 else 0x10])
        if e[:5] != tab31:
            errs.append('bytes 00h-04h %s (%s)' % (e[:5].hex(), tab31.hex()))
        if bytes([e[0x09], *e[0x13:0x16]]) != bytes([0x63, 0xC7, 0x06, 0x07]):
            errs.append('MISC/CR09/CR0A/CR0B %s (63c70607)' % bytes([e[0x09], *e[0x13:0x16]]).hex())
    return errs


def t_mode_rules(c: Ctx) -> str:
    """The sequencer, graphics and attribute registers and the cursor location after AH=00h of every
    standard mode, against MODE-17 to MODE-28 (bios-rules, export b88fe46; issue #87): 00h-03h at
    200, 350 and 400 lines (AH=12h BL=30h AL=00h, 01h, 02h first), 07h at 350 and 400 lines, the
    graphics modes; one check each (bios.mode.register_rules.<mode>h[.<lines>]). SR03 is not checked (no rule of
    the group gives it). mode_rules.table: every parameter table entry a VGA mode set reads, through
    the save pointer table at 0040:00A8h, against the same rules, and entries 00h-03h against TAB-31."""
    m = c.machine()
    runs = [(mode, lines) for mode in (0, 1, 2, 3) for lines in (200, 350, 400)]
    runs += [(7, 350), (7, 400)] + [(mode, 0) for mode in (4, 5, 6, 0x0D, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x13)]
    for mode, lines in runs:
        m.int10(0x1200 | {200: 0, 350: 1}.get(lines, 2), bx=0x30)
        m.int10(mode)
        r = m.r
        got = {'SR%02X' % i: r['seq'].get(i, 0) for i in (1, 2, 4)}
        got.update({'GR%02X' % i: r['gc'].get(i, 0) for i in range(9)})
        got.update({'AR%02X' % i: r['atc'].get(i, 0) for i in range(0x15)})
        got.update({'CR0E': r['crtc'].get(0x0E, 0), 'CR0F': r['crtc'].get(0x0F, 0)})
        errs = ['%s=%02X(%02X)' % (k, got[k], v) for k, v in mode_rules(mode, lines).items() if got[k] != v]
        c.sub('bios.mode.register_rules.%02xh%s' % (mode, '.%d' % lines if lines else ''), 'FAIL' if errs else 'PASS',
              ' '.join(errs))
    m.int10(0x1202, bx=0x30)
    off, seg = struct.unpack('<HH', m.mem(0x4A8, 4))
    off, seg = struct.unpack('<HH', m.mem(seg * 16 + off, 4))
    errs = []
    for n, (mode, lines) in TABLE_ENTRIES.items():
        bad = table_rule_errors(m.mem(seg * 16 + off + 64 * n, 64), mode, lines)
        errs += ['entry %02Xh: %s' % (n, ' '.join(bad))] if bad else []
    c.sub('bios.mode.register_rules.table', 'FAIL' if errs else 'PASS', '; '.join(errs))
    return '%d mode sets, %d table entries' % (len(runs), len(TABLE_ENTRIES))


TABLE_9_6 = os.path.join(REPO, 'fact-base/common/cleanroom/primary-extracts/'
                         'ferraro-table-9-6-control-register-initial-values.md')


def table_9_6() -> dict[str, dict[int, dict[int, int]]]:
    """Ferraro Table 9.6 from the cleared extract: {group: {mode: {index: value}}}, the groups
    general, sequence, crtc, graphics and attribute (the extract's ### headings)."""
    out: dict[str, dict[int, dict[int, int]]] = {}
    group: str | None = None
    modes: list[int] | None = None
    for line in open(TABLE_9_6):
        if line.startswith('### '):
            group = line[4:].split()[0].lower()
            out[group] = {}
        elif group and line.startswith('| '):
            cells = [s.strip() for s in line.strip().strip('|').split('|')]
            if cells[0] == 'Index':
                modes = [int(s, 16) for s in cells[1:]]
            elif cells[0] != '---':
                assert modes is not None                # the Index row comes first
                for mode, v in zip(modes, cells[1:]):
                    out[group].setdefault(mode, {})[int(cells[0], 16)] = int(v, 16)
    return out


def t_lines200(c: Ctx) -> str:
    """Modes 00h-03h at 200 lines (AH=12h BL=30h AL=00h, then AH=00h), one check per mode
    (bios.mode.200_lines.<mode>h): the registers of Ferraro Table 9.6's 200-line columns (MISC, SR01-04,
    CR00-18 but CR0C-0F, which the mode set's page and cursor set, AR00-13, GR00-08); the BIOS data
    (columns, rows 25, character height 8 (MODE-3), page length as at 400 lines); the CGA palette in
    DAC entries 00h-3Fh (B00-11; the project's choice for 200 lines, modeset.inc load_palette); the
    8x8 font in plane 2 (B00-14), against Gil's VGA-ROM.F08 in build/fonts when it is there.
    lines200.font_recalc: AX=1112h and 1111h in mode 03h at 200 lines give 25 and 14 rows and the
    vertical display end rows x H x 2 - 1 (B1110-6, double scan). Then
    AL=02h (400 lines) gives mode 03h at 16 lines a character again, and 07h has no 200-line form
    (B12.30-4): it is set at 400 lines."""
    t96 = table_9_6()
    m = c.machine()
    f08 = os.path.join(REPO, 'build', 'fonts', 'VGA-ROM.F08')
    font = open(f08, 'rb').read() if os.path.isfile(f08) else None
    for mode in range(4):
        m.int10(0x1200, bx=0x30)
        m.int10(mode)
        err = []
        r = m.r
        if r['misc'] != t96['general'][mode][0]:
            err.append('MISC %02X (%02X)' % (r['misc'], t96['general'][mode][0]))
        for name, regs, group, idx in (('SR', r['seq'], 'sequence', range(1, 5)),
                                       ('CR', r['crtc'], 'crtc', [i for i in range(0x19) if not 0x0C <= i <= 0x0F]),
                                       ('AR', r['atc'], 'attribute', range(0x14)),
                                       ('GR', r['gc'], 'graphics', range(9))):
            for i in idx:
                if regs.get(i, 0) != t96[group][mode][i]:
                    err.append('%s%02X %02X (%02X)' % (name, i, regs.get(i, 0), t96[group][mode][i]))
        cols = 40 if mode < 2 else 80
        got = (m.mem(0x44A, 1)[0], m.mem(0x484, 1)[0], m.mem(0x485, 1)[0], word(m, 0x44C))
        if got != (cols, 24, 8, 0x800 if mode < 2 else 0x1000):
            err.append('BDA columns/rows-1/height/page %s' % (got,))
        d = m.dac_bytes()
        bad = [i for i in range(64) if tuple(d[3 * i:3 * i + 3]) != cga(i)]
        if bad:
            err.append('DAC %02X %s, not the CGA palette' % (bad[0], d[3 * bad[0]:3 * bad[0] + 3].hex()))
        if font:
            bad = [ch for ch in range(256) if bytes(m.vram[4 * (ch * 32 + k) + 2] for k in range(8)) != font[ch * 8:ch * 8 + 8]]
            if bad:
                err.append('plane 2 glyph %02X not the 8x8 font' % bad[0])
        c.sub('bios.mode.200_lines.%02xh' % mode, 'FAIL' if err else 'PASS', '; '.join(err))
    # AH=11h text font loads at 200 lines (B1110-6): the vertical display end is rows x H x 2 - 1
    err = []
    for ax, h in ((0x1112, 8), (0x1111, 14)):
        m.int10(0x1200, bx=0x30)
        m.int10(0x03)
        m.int10(ax, bx=0)
        cr = m.r['crtc']
        rows = 200 // h
        end = cr.get(0x12, 0) | (cr.get(0x07, 0) & 0x02) << 7 | (cr.get(0x07, 0) & 0x40) << 3
        if (m.mem(0x485, 1)[0], m.mem(0x484, 1)[0], end) != (h, rows - 1, rows * h * 2 - 1):
            err.append('AX=%04Xh: height %d rows %d display end %d, expected %d %d %d' % (
                ax, m.mem(0x485, 1)[0], m.mem(0x484, 1)[0] + 1, end, h, rows, rows * h * 2 - 1))
    c.sub('bios.mode.200_lines.font_recalc', 'FAIL' if err else 'PASS', '; '.join(err))
    m.int10(0x1200, bx=0x30)
    m.int10(0x07)
    back = '' if m.mem(0x485, 1)[0] == 16 else '07h after AL=00h: height %d, expected 16 (400 lines)' % m.mem(0x485, 1)[0]
    m.int10(0x1202, bx=0x30)
    m.int10(0x03)
    if m.mem(0x485, 1)[0] != 16 or m.r['crtc'].get(9, 0) & 0x1F != 0x0F:
        back += ' 03h after AL=02h: height %d CR09 %02X' % (m.mem(0x485, 1)[0], m.r['crtc'].get(9, 0))
    c.sub('bios.mode.200_lines.back', 'FAIL' if back else 'PASS', back.strip())
    return 'modes 00h-03h at 200 lines%s' % ('' if font else ' (no build/fonts/VGA-ROM.F08: font not checked)')


def text_pattern(r: int, c: int) -> int:
    return ((7 * c + 13 * r) & 0xFF) | ((((5 * c + 11 * r) & 0x7F) | 0) << 8)


def _mono_dcc(m: Machine, chk: Callable[[str, object, str], None]) -> list[tuple[int, int]]:
    """Part 5 of t_mono, the display combination code; returns the DCC table's (active, alternate) pairs."""
    # each pair of the BIOS's DCC table (save pointer table, secondary table, DCC table; 4-byte header,
    # then 2 bytes an entry: the alternate, then the active display) set with AX=1A01h reads back with
    # AX=1A00h as the same pair, and BDA 48Ah holds the index of that table entry (B1A01-1). The table
    # is IBM's 16 entries in IBM's order (TAB-22), and POST leaves 48Ah at 0Bh, the VGA with a colour
    # display (BDA-18): a game reads the byte itself and stops below 07h (issue #176)
    chk('dcc_post', m.mem(0x48A, 1)[0] == 0x0B, 'BDA 48Ah after POST %02X (expected 0Bh)' % m.mem(0x48A, 1)[0])
    sp = struct.unpack('<HH', m.mem(0x4A8, 4))
    sec = struct.unpack('<HH', m.mem(sp[1] * 16 + sp[0] + 16, 4))
    pairs = []
    head = b''
    if sec != (0, 0):
        dcc = struct.unpack('<HH', m.mem(sec[1] * 16 + sec[0] + 2, 4))
        t = m.mem(dcc[1] * 16 + dcc[0], 4 + 2 * 16)
        head = bytes(t[:4])
        pairs = [(t[5 + 2 * k], t[4 + 2 * k]) for k in range(min(t[0], 16))]    # (active, alternate)
    ibm = [(0, 0), (1, 0), (2, 0), (1, 2), (4, 0), (1, 4), (5, 0), (5, 2), (6, 0), (6, 1), (6, 5), (8, 0),
           (8, 1), (7, 0), (7, 2), (6, 2)]
    chk('dcc', head == b'\x10\x01\x08\x00' and pairs == ibm, 'DCC table header %s, pairs %s (expected IBM\'s 16)'
        % (head.hex(), pairs))
    for k, (a, b) in enumerate(pairs):
        r1 = m.int10(0x1A01, bx=(b << 8) | a)
        r2 = m.int10(0x1A00)
        chk('dcc', r1['ax'] & 0xFF == 0x1A and r2['bx'] == (b << 8) | a and m.mem(0x48A, 1)[0] == k,
            'AX=1A01h BX=%04X: read back %04X, index %d (expected %d)' % ((b << 8) | a, r2['bx'], m.mem(0x48A, 1)[0], k))
    m.int10(0x1A01, bx=0x0008)
    # a pair no entry holds (active CGA, alternate MDA, 0102h; the table has only the other order)
    # returns AL = 1Ah and records nothing (B1A01-1)
    idx = m.mem(0x48A, 1)[0]
    r1 = m.int10(0x1A01, bx=0x0102)
    chk('dcc_unknown', r1['ax'] == 0x1A1A and m.mem(0x48A, 1)[0] == idx and m.int10(0x1A00)['bx'] == 0x0008,
        'AX=1A01h BX=0102h: AX %04X, index %d (was %d)' % (r1['ax'], m.mem(0x48A, 1)[0], idx))
    # the pair is matched in its order only: BX = 0108h (VGA colour, MDA alternate) is entry 0Ch, the
    # same displays the other way round, BX = 0801h, are in no entry and leave 0108h (B1A01-1's example)
    m.int10(0x1A01, bx=0x0108)
    r1 = m.int10(0x1A01, bx=0x0801)
    r2 = m.int10(0x1A00)
    chk('dcc_order', r1['ax'] == 0x1A1A and m.mem(0x48A, 1)[0] == 0x0C and r2['bx'] == 0x0108,
        'AX=1A01h BX=0801h after 0108h: AX %04X, index %d (expected 12), AX=1A00h BX %04X (expected 0108h)'
        % (r1['ax'], m.mem(0x48A, 1)[0], r2['bx']))
    m.int10(0x1A01, bx=0x0008)
    return pairs


def t_mono(c: Ctx) -> str:
    """Monochrome addressing (mode 07h at B000, CRTC at 3B4h, mode 0Fh) and the equipment word, one
    check per part (mono.07h_text, mono.0fh_pixels, mono.sequence.0fh, ...)."""
    m = c.machine()
    chk, report = c.checks('bios.mode.mono')

    def setequip(bits: int) -> None:
        m.mu.mem_write(0x410, struct.pack('<H', (word(m, 0x410) & ~0x30) | bits))
    # 1. mode 07h from colour, mode 03h back: CRTC port, MISC bit 0, equipment bits 4-5 (IBM VGA BIOS:
    #    30h for the monochrome modes, 20h for 80-column colour), geometry
    for eq in (0x20, 0x30):
        setequip(eq)
        m.int10(0x07)
        chk('07h_from_colour', word(m, 0x463) == 0x3B4 and m.r['misc'] & 1 == 0, 'mode 07h (equipment %02X): CRTC %04X MISC %02X'
            % (eq, word(m, 0x463), m.r['misc']))
        chk('07h_from_colour', word(m, 0x410) & 0x30 == 0x30, 'mode 07h: equipment video bits %02X, expected 30h' % (word(m, 0x410) & 0x30))
        chk('07h_from_colour', (m.mem(0x449, 1)[0], m.mem(0x44A, 1)[0], m.mem(0x484, 1)[0], m.mem(0x485, 1)[0]) == (7, 80, 24, 16),
            'mode 07h: BDA mode/columns/rows/height %s' % m.mem(0x449, 1).hex())
        m.int10(0x03)
        chk('07h_from_colour', word(m, 0x463) == 0x3D4 and m.r['misc'] & 1 == 1 and word(m, 0x410) & 0x30 == 0x20,
            'mode 03h after 07h: CRTC %04X MISC %02X equipment %02X' % (word(m, 0x463), m.r['misc'], word(m, 0x410) & 0x30))
    # 1b. the grey an MDA attribute shows as in mode 07h: attribute colour -> palette register -> DAC
    #    entry. Ferraro Table 6.3: 07h normal, 0Fh intense, 00h black, 70h reverse (background 7);
    #    normal = 2Ah, the light grey of attribute 07h in mode 03h, intense = 3Fh (modepal.inc
    #    dac_mono). CT770R CT 7 showed normal text at 0Eh, intense at 1Ch with VGATEST's DAC.MON.
    m.int10(0x07)
    grey = lambda colour: m.dac[m.r['atc'].get(colour, 0)][1]
    shown = {a: grey(a) for a in (0x00, 0x07, 0x0F)}
    chk('07h_brightness', shown == {0x00: 0, 0x07: 0x2A, 0x0F: 0x3F}, 'mode 07h attribute colours 00h/07h/0Fh show as'
        ' grey %02X/%02X/%02X, expected 00/2A/3F' % (shown[0], shown[7], shown[0x0F]))
    # 2. text in mode 07h: B000, cursor in the 3B4h CRTC
    m.int10(0x07)
    m.mu.mem_write(0xB0000, b''.join(struct.pack('<H', text_pattern(r, k)) for r in range(25) for k in range(80)))
    m.int10(0x0200, bx=0, dx=0x0102)
    m.int10(0x0951, bx=0x0070, cx=3)
    chk('07h_text', m.mem(0xB0000 + (80 + 2) * 2, 6) == b'\x51\x70' * 3, 'mode 07h AH=09h: B000 cells %s' % m.mem(0xB0000 + 164, 6).hex())
    cr = m.r['crtc']
    chk('07h_text', (cr.get(0x0E, 0) << 8 | cr.get(0x0F, 0)) == 80 + 2, 'mode 07h cursor in CR0E/CR0F (3B4h): %04X'
        % (cr.get(0x0E, 0) << 8 | cr.get(0x0F, 0)))
    r = m.int10(0x0800, bx=0)
    chk('07h_text', r['ax'] == 0x7051, 'mode 07h AH=08h: %04X' % r['ax'])
    m.int10(0x0E5A, bx=0)
    chk('07h_text', m.mem(0xB0000 + (80 + 2) * 2, 2) == b'\x5A\x70', 'mode 07h AH=0Eh did not write at the cursor')
    # scroll up 2 in a window, down 1 full screen: every cell against the pattern
    m.mu.mem_write(0xB0000, b''.join(struct.pack('<H', text_pattern(r, k)) for r in range(25) for k in range(80)))
    m.int10(0x0602, bx=0x0700, cx=0x0305, dx=0x0A14)
    exp = [[text_pattern(r, k) for k in range(80)] for r in range(25)]
    for row in range(3, 11):
        for k in range(5, 21):
            exp[row][k] = text_pattern(row + 2, k) if row <= 8 else 0x0720
    m.int10(0x0701, bx=0x0F00, cx=0, dx=0x184F)
    exp = [[0x0F20] * 80] + exp[:24]
    got = struct.unpack('<2000H', m.mem(0xB0000, 4000))
    bad = [(r, k) for r in range(25) for k in range(80) if got[r * 80 + k] != exp[r][k]]
    chk('07h_scroll', not bad, 'mode 07h AH=06h/07h: %d cells differ, first %s' % (len(bad), bad[:3]))
    # 3. 350 lines: 14-line characters (IBM: AH=12h BL=30h AL=1 then the mode set)
    m.int10(0x1201, bx=0x30)
    m.int10(0x07)
    chk('07h_350', m.mem(0x485, 1)[0] == 14 and m.mem(0x484, 1)[0] == 24, 'mode 07h at 350 lines: height %d rows %d'
        % (m.mem(0x485, 1)[0], m.mem(0x484, 1)[0] + 1))
    m.int10(0x1202, bx=0x30)
    # 4. mode 0Fh (640x350 monochrome graphics, planes 0 and 2): pixel values 0, 1, 4, 5 read back,
    #    a character reads back, CRTC at 3B4h
    m.int10(0x0F)
    chk('0fh_crtc', word(m, 0x463) == 0x3B4 and word(m, 0x410) & 0x30 == 0x30, 'mode 0Fh: CRTC %04X equipment %02X'
        % (word(m, 0x463), word(m, 0x410) & 0x30))
    for k, v in enumerate((0, 1, 4, 5, 1, 0)):
        m.int10(0x0C00 | v, bx=0, cx=100 + k * 37, dx=50 + k * 41)
        r = m.int10(0x0D00, bx=0, cx=100 + k * 37, dx=50 + k * 41)
        chk('0fh_pixels', r['ax'] & 0xFF == v, 'mode 0Fh AH=0Ch/0Dh pixel %d: read %d' % (v, r['ax'] & 0xFF))
    m.int10(0x0200, bx=0, dx=0x0304)
    m.int10(0x0941, bx=0x0001, cx=1)
    r = m.int10(0x0800, bx=0)
    chk('0fh_chars', r['ax'] & 0xFF == 0x41, "mode 0Fh AH=09h/08h: read %02X, expected 'A'" % (r['ax'] & 0xFF))
    m.int10(0x0601, bx=0, cx=0, dx=0x184F)       # up one row: the 'A' is now in row 2
    m.int10(0x0200, bx=0, dx=0x0204)
    r = m.int10(0x0800, bx=0)
    chk('0fh_chars', r['ax'] & 0xFF == 0x41, "mode 0Fh AH=06h: 'A' not one row up (read %02X)" % (r['ax'] & 0xFF))
    # 5. display combination code
    pairs = _mono_dcc(m, chk)
    # 6. mono and colour modes in turn: every switch leaves the BIOS data and MISC consistent;
    #    0040:0087h bit 1 is 1 after 07h and 0Fh and 0 after any other mode (BDA-14, decision MONO-BIT)
    for mode in (0x07, 0x12, 0x0F, 0x03, 0x07, 0x07, 0x01, 0x0F, 0x13, 0x07):
        m.int10(mode)
        mono = mode in (0x07, 0x0F)
        chk('sequence.%02xh' % mode, m.mem(0x449, 1)[0] == mode and word(m, 0x463) == (0x3B4 if mono else 0x3D4) and
            (m.r['misc'] & 1) == (0 if mono else 1) and word(m, 0x410) & 0x30 == (0x30 if mono else 0x20) and
            m.mem(0x487, 1)[0] & 0x02 == (0x02 if mono else 0),
            'mode %02X in the sequence: BDA %02X, CRTC %04X, MISC %02X, equipment %02X, 0087h %02X'
            % (mode, m.mem(0x449, 1)[0], word(m, 0x463), m.r['misc'], word(m, 0x410) & 0x30, m.mem(0x487, 1)[0]))
    m.int10(0x4F02, bx=0x101)                   # a VESA mode after 07h: bit 1 = 0 too (4F02h sets through set_mode)
    chk('sequence.101h', m.mem(0x487, 1)[0] & 0x02 == 0, '4F02h 101h after mode 07h: 0087h %02X' % m.mem(0x487, 1)[0])
    m.int10(0x03)
    report()
    return 'mode 07h/0Fh, equipment word, %d DCC pairs' % len(pairs)


def t_int10_font(c: RomCtx) -> None:
    """AH=00h loads the same font into plane 2 when a program left GR01 (set/reset), GR03 (XOR) and
    GR08 (bit mask) changed."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    if m.mem(0x449, 1)[0] != 3:
        raise Skip('no mode 03h set yet')
    clean = bytes(m.planes[2][0:0x2000])         # the font as a mode set with the GR defaults loads it
    # a program (VGASHOW) left GR01 = 0Fh (set/reset on), GR03 = 18h (XOR), GR08 = 10h (bit mask):
    # mov dx,3CEh ; mov ax,0F01h ; out dx,ax ; mov ax,1803h ; out dx,ax ; mov ax,1008h ; out dx,ax ;
    # mov ax,0003h ; int 10h ; hlt
    m.far_call(b'\xBA\xCE\x03\xB8\x01\x0F\xEF\xB8\x03\x18\xEF\xB8\x08\x10\xEF'
               b'\xB8\x03\x00\xCD\x10\xF4')
    font = bytes(m.planes[2][0:0x2000])
    bad = [i // 32 for i in range(0, 0x2000, 32) if font[i:i + 32] != clean[i:i + 32]]
    check(not bad, 'mode 03h after GR01/03/08 left changed: %d glyphs differ, first %s'
          % (len(bad), ['%02Xh' % g for g in bad[:4]]))
    check(clean[0x41 * 32:0x41 * 32 + 16] != bytes(16), "glyph 41h ('A') is empty")


class FlipRecorder(Recorder):
    """Recorder that moves the attribute controller's flip-flop to "data" at each graphics
    controller data write between a mode set's AR14 write and its next 3C0h write (load_gc, the
    last step before the video goes on), as something outside the ROM might between two of its
    accesses (Windows 98's exit to MS-DOS mode did, issue #148)."""

    def __init__(self, rom: bytes) -> None:
        self.armed = False
        self.flipped = 0
        super().__init__(rom)

    def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        r = self.r
        if port == 0x3C0 and r['aff'] == 1 and r['ai'] & 0x1F == 0x14:
            self.armed = True                    # AR14's data: load_attr is done
        elif port == 0x3C0:
            self.armed = False
        elif port in (0x3CE, 0x3CF) and self.armed:       # load_gc writes words to 3CEh
            r['aff'] = 1
            self.flipped += 1
        return Recorder._out(self, uc, port, size, val, ud)


def t_int10_attr_flip(c: RomCtx) -> None:
    """The mode set turns the video on (AR index bit 5) with the flip-flop at "index" whatever
    moved it after AR00-14 were loaded: AR index 20h and AR14 = 00h afterwards (B00-8, B00-9;
    issue #148)."""
    m = FlipRecorder(c.rom)
    vec = m.post()
    if vec[0] != 0xC000:
        raise Skip('the ROM has no INT 10h handler yet (vector %04X:%04X)' % vec)
    for name, code in (('mode 03h', b'\xB8\x03\x00\xCD\x10\xF4'),
                       ('mode 12h', b'\xB8\x12\x00\xCD\x10\xF4'),
                       ('VBE 101h', b'\xB8\x02\x4F\xBB\x01\x01\xCD\x10\xF4')):
        before = m.flipped
        m.far_call(code)
        check(m.flipped > before, '%s: the flip-flop was not moved (no AR14 write?)' % name)
        r = m.r
        check(r['ai'] & 0x20, '%s: AR index %02Xh, palette address source 0: screen blank' % (name, r['ai']))
        check(r['atc'].get(0x14, 0) == 0, '%s: AR14 = %02Xh, expected 00h' % (name, r['atc'].get(0x14, 0)))


def t_int10_cr45(c: RomCtx) -> None:
    """A mode set turns the hardware cursor off (CR45 = 00h, as POST leaves it) whatever a
    driver left there (project choice, issue #149)."""
    m, _ = c.hooked()
    for name, code in (('mode 03h', b'\xB8\x03\x00\xCD\x10\xF4'),
                       ('VBE 101h', b'\xB8\x02\x4F\xBB\x01\x01\xCD\x10\xF4'),
                       ('VBE 102h', b'\xB8\x02\x4F\xBB\x02\x01\xCD\x10\xF4')):
        m.r['crtc'][0x45] = 0x01                 # a driver's cursor on
        m.far_call(code)
        cr45 = m.r['crtc'].get(0x45, 0)
        check(cr45 == 0, '%s: CR45 = %02Xh after the mode set, expected 00h' % (name, cr45))
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


def t_int10_cr53(c: RomCtx) -> None:
    """A mode set turns memory-mapped I/O off (CR53 = 00h, as POST leaves it) whatever a driver left
    there, so the font load reaches plane 2: with CR53 bit 4 on, A0000h-A7FFFh is the graphics
    engine's (T32/64 13.3.1). Windows 98's S3 driver leaves CR53 = 10h; its exit to MS-DOS mode (AX =
    0003h) and its full-screen DOS box (AX = 0083h) then showed one striped glyph in every cell on
    both 764 cards (project choice, issue #153)."""
    m, _ = c.hooked()
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    clean = bytes(m.planes[2][0:0x2000])         # the font as a mode set with CR53 = 00h loads it
    check(clean[0x41 * 32:0x41 * 32 + 16] != bytes(16), "glyph 41h ('A') is empty")
    # mov dx,3D4h ; mov ax,0A539h ; out dx,ax ; mov ax,1053h ; out dx,ax: CR39 = A5h, CR53 = 10h
    mmio = b'\xBA\xD4\x03\xB8\x39\xA5\xEF\xB8\x53\x10\xEF'
    for name, code in (('mode 03h', b'\xB8\x03\x00\xCD\x10\xF4'),
                       ('mode 83h', b'\xB8\x83\x00\xCD\x10\xF4'),
                       ('VBE 101h', b'\xB8\x02\x4F\xBB\x01\x01\xCD\x10\xF4'),
                       ('VBE 102h', b'\xB8\x02\x4F\xBB\x02\x01\xCD\x10\xF4')):
        m.planes[2][0:0x2000] = bytes(0x2000)    # no font from the mode set before
        m.far_call(mmio + code)
        cr53 = m.r['crtc'].get(0x53, 0)
        check(cr53 == 0, '%s: CR53 = %02Xh after the mode set, expected 00h' % (name, cr53))
        if name.startswith('mode'):
            font = bytes(m.planes[2][0:0x2000])
            bad = [i // 32 for i in range(0, 0x2000, 32) if font[i:i + 32] != clean[i:i + 32]]
            check(not bad, '%s with CR53 = 10h before: %d glyphs not loaded, first %s'
                  % (name, len(bad), ['%02Xh' % g for g in bad[:4]]))
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


def t_int10_sra(c: RomCtx) -> None:
    """POST sets SRA bit 7 (2-MCLK CPU writes to video memory, T32/64 SRA; post_sr) at every MCLK,
    as at 50.11, 54.89 and 59.96 MHz (the _m50, _m55 and _m60 images), which made 16- and 32-bit writes
    31-45 % faster in every mode on the VI-940 (VIDSPEED, issue #186; decision SRA7-ALL, issue #467:
    from 57 MHz too; build.py SRA7_DEFAULT); no mode set writes SRA (MODE-150, issue #365): the bit stays
    as POST left it through every standard mode and twelve VESA modes, and after a driver's SRA = 00h
    (written through the ports) each of them leaves SRA = 00h."""
    m, _ = c.hooked()
    want = 0x80
    check(m.r['seq'].get(0x0A, 0) & 0x80 == want, 'after POST at %.2f MHz: SRA = %02Xh, expected bit 7 = %d'
          % (testkit.IMAGE_MCLK, m.r['seq'].get(0x0A, 0), want >> 7))
    std = [n for n in range(0x14) if n not in (8, 9, 10, 11, 12)]
    sets = [('mode %02Xh' % n, bytes([0xB8, n, 0x00, 0xCD, 0x10, 0xF4])) for n in std]
    sets += [('VBE %03Xh' % n, b'\xB8\x02\x4F\xBB' + struct.pack('<H', n) + b'\xCD\x10\xF4')
             for n in (0x100, 0x101, 0x102, 0x103, 0x104, 0x105, 0x10D, 0x10E, 0x110, 0x111, 0x113, 0x114)]
    for name, code in sets:
        m.far_call(code)
        sra = m.r['seq'].get(0x0A, 0)
        check(sra & 0x80 == want, '%s: SRA = %02Xh, expected bit 7 = %d as POST left it' % (name, sra, want >> 7))
    # mov dx,3C4h ; mov ax,0608h ; out dx,ax ; mov ax,xx0Ah ; out dx,ax: SR08 = 06h, SRA = xx
    def sra_code(v: int) -> bytes:
        return b'\xBA\xC4\x03\xB8\x08\x06\xEF\xB8\x0A' + bytes((v,)) + b'\xEF\xF4'
    for name, code in sets:
        m.far_call(sra_code(0x00))
        m.far_call(code)
        sra = m.r['seq'].get(0x0A, 0)
        check(sra == 0, "%s after a driver's SRA = 00h: SRA = %02Xh, expected 00h (MODE-150)" % (name, sra))
    m.far_call(sra_code(0x80))
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


# The registers no mode set writes (spec B MODE-150): SR10/SR11 (MCLK), CR36, CR37, CR68 (strapping),
# CR59/CR5A (the linear base, the PCI BAR), CR41, CR52, CR6B, CR6C (BIOS flag registers), CR66, SRA, SRD
MODE150 = {('SR', i) for i in (0x0A, 0x0D, 0x10, 0x11)} | {
    ('CR', i) for i in (0x36, 0x37, 0x68, 0x59, 0x5A, 0x41, 0x52, 0x6B, 0x6C, 0x66)}


def t_int10_never_written(c: RomCtx) -> str:
    """No mode set writes a register of MODE-150 (issue #365: SRA and SRD were written): AH=00h with
    every standard mode, with and without AL bit 7, and 4F02h with every VESA mode, with and without
    bit 15, through the model's port write log."""
    m, _ = c.hooked()
    std = [n for n in range(0x14) if n not in (8, 9, 10, 11, 12)]
    vesa = sorted(set(FIFO_M) | {0x109, 0x10A, 0x10B, 0x10C})
    calls = [('AH=00h %02Xh' % (n | b), n | b, 0) for n in std for b in (0, 0x80)]
    calls += [('4F02h %04Xh' % (n | b), 0x4F02, n | b) for n in vesa for b in (0, 0x8000)]
    cr66_enh = rom_has('HAS_CR66_ENH')              # MODE-163 takes CR66 bit 0 out of MODE-150 (VGA modes)
    bad: dict[str, set[str]] = {}
    for name, ax, bx in calls:
        m.wlog = []
        m.int10(ax, bx=bx)
        vga = ax != 0x4F02 or bx & 0x1FF not in TTY_MODES
        for w in m.wlog:
            if cr66_enh and vga and (w[0], w[1]) == ('CR', 0x66) and w[2] == w[3] & 0xFE:
                continue
            if (w[0], w[1]) in MODE150:
                bad.setdefault('%s%02X' % (w[0], w[1]), set()).add(name)
        m.wlog = None
    m.int10(0x0003)
    check(not bad, 'MODE-150 registers written: %s' % '; '.join(
        '%s by %s' % (r, ', '.join(sorted(n)[:3])) for r, n in sorted(bad.items())))
    return '%d mode sets, none of the %d registers written' % (len(calls), len(MODE150))


def t_int10_cr66(c: RomCtx) -> str:
    """On the Trio64V+ (an image with HAS_CR66_ENH) a VGA mode set leaves CR66 bit 0 (EN ENH) = 0
    as well as 4AE8h bit 0, by read-modify-write, the other CR66 bits as found: on the Hercules
    Terminator 64 a CR66 bit 0 = 1 left by a display driver kept acting in a VGA mode whose mode set
    wrote 4AE8h = 0000h (MODE-163, VP-REG-1; issue #500). A packed or direct colour mode set writes
    no CR66 (MODE-132 asks nothing of it; MQ-20, issue #501). The model keeps CR66 as plain storage.
    CR66 bit 1 (the engine's software reset on the V+) is never put in."""
    if not rom_has('HAS_CR66_ENH'):
        raise Skip('the image does not clear CR66 bit 0 (its profile: HAS_CR66_ENH = 0; T32/64 CR66 bits '
                   '5-0 reserved); bios.mode.never_written sees no CR66 write')
    m, _ = c.hooked()
    calls = [('AH=00h %02Xh' % n, n, 0) for n in (0x03, 0x12, 0x13)] + [('4F02h 102h', 0x4F02, 0x102)]
    for put in (0x01, 0x89, 0xC9):
        for name, ax, bx in calls:
            m.r['crtc'][0x66] = put                 # a display driver's CR66
            m.int10(ax, bx=bx)
            cr66 = m.r['crtc'].get(0x66, 0)
            check(cr66 == put & 0xFE, '%s with CR66 = %02Xh before: CR66 = %02Xh, expected %02Xh (MODE-163)'
                  % (name, put, cr66, put & 0xFE))
    for n in (0x101, 0x111, 0x114):
        m.r['crtc'][0x66] = 0x89
        m.wlog = []
        m.int10(0x4F02, bx=n)
        writes = [w for w in m.wlog if w[:2] == ('CR', 0x66)]
        m.wlog = None
        cr66 = m.r['crtc'].get(0x66, 0)
        check(not writes and cr66 == 0x89, '4F02h %03Xh with CR66 = 89h before: CR66 = %02Xh, %d CR66 writes, '
              'expected none' % (n, cr66, len(writes)))
    m.r['crtc'][0x66] = 0
    m.int10(0x0003)
    return '%d VGA mode sets clear CR66 bit 0 alone; 101h, 111h, 114h write no CR66' % (3 * len(calls))


def t_int10_cr31(c: RomCtx) -> None:
    """Every standard mode set (00h-13h) leaves CR31 bit 2 = 1, the 16-bit VGA memory path (T32/64
    CR31; MODE-146), with bit 3 = 0 (the IBM mapping), also right after 101h; 102h and 104h leave
    CR31 = 05h. The bit doubled the 16- and 32-bit writes and the reads of the text modes, 04h and
    13h on the VI-940 (VIDSPEED, issue #186). The packed and direct colour VESA modes leave CR31 =
    0Dh, the bit with the enhanced mapping (MODE-127 allows either value, owner decision CR31-2
    on Q-2026-12-01-3): it doubled their 32-bit writes on the DSP-3364P; each is set after mode 03h,
    so the test sees the mode set write it. With 1 MB the modes that need more (FIFO_M None: 107h,
    112h) are left out (issue #331)."""
    m, _ = c.hooked()
    def vbe(n: int) -> bytes:
        return b'\xB8\x02\x4F\xBB' + struct.pack('<H', n) + b'\xCD\x10\xF4'
    sets = [(0x04, 'mode %02Xh' % n, bytes([0xB8, n, 0x00, 0xCD, 0x10, 0xF4]), 0x101, '101h')
            for n in range(0x14) if n not in (8, 9, 10, 11, 12)]
    sets += [(0x05, 'VBE %03Xh' % n, vbe(n), 0x101, '101h') for n in (0x102, 0x104)]
    sets += [(0x0D, 'VBE %03Xh' % n, vbe(n), 0x03, 'mode 03h')
             for n in (0x100, 0x101, 0x103, 0x105, 0x107, 0x10E, 0x10F, 0x111, 0x112, 0x114)
             if Machine.vram > 1 or FIFO_M[n][0] is not None]
    for want, name, code, before, bname in sets:
        m.far_call(vbe(before) if before > 0xFF else bytes([0xB8, before, 0x00, 0xCD, 0x10, 0xF4]))
        m.far_call(code)
        cr31 = m.r['crtc'].get(0x31, 0)
        check(cr31 == want, '%s after %s: CR31 = %02Xh, expected %02Xh' % (name, bname, cr31, want))
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')


def t_driver_putback(c: Ctx) -> str:
    """A display driver that writes its own MISC and CR58 back when the mode set touches the graphics
    engine (Machine._putback; Windows 98 on the Trio64V+, the full-screen DOS box switch, issue #220):
    from 800x600 in 64K colours (the driver's desktop, 4F02h 114h; MISC 2Fh with its clock in
    SR12/SR13, CR58 12h with linear addressing), AX=0083h with the put-back armed must still give mode
    03h: MISC 67h, CR58 bit 4 = 0 and 70 Hz. The mode set's engine step comes first, before MISC
    (load_engine, s3-trio64/mode/s3regs.inc), so the registers after it are the ROM's."""
    m = c.machine()
    m.int10(0x4F02, bx=0x8114)
    m.r['misc'] = 0x2F
    m.r['crtc'][0x58] = 0x12
    m.r['putback'] = {'misc': 0x2F, 'crtc': {0x58: 0x12}}
    m.int10(0x0083)
    check('putback' not in m.r, 'AX=0083h touched neither 4AE8h nor 9AE8h')
    hz = m.frame()[0]
    check(m.r['misc'] == 0x67, 'MISC %02Xh after AX=0083h, expected 67h' % m.r['misc'])
    check(not m.r['crtc'].get(0x58, 0) & 0x10, 'CR58 %02Xh after AX=0083h: linear addressing on'
          % m.r['crtc'].get(0x58, 0))
    check(hz is not None and abs(hz - 70.1) < 0.5, 'mode 03h at %s Hz, expected 70.1' % hz)
    return 'MISC 67h, CR58 %02Xh, %.1f Hz' % (m.r['crtc'].get(0x58, 0), hz)


GR06_BUF = {0: 0xA0000, 1: 0xA0000, 2: 0xB0000, 3: 0xB8000}   # GR06 bits 3-2, the memory map


def geometry(m: Machine) -> tuple[int, int]:
    """The displayed width and height in pixels (text: character cells x dots) the registers give."""
    cr, sr, ar, gr = m.r['crtc'], m.r['seq'], m.r['atc'], m.r['gc']
    gfx = gr.get(6, 0) & 1
    dots = 8 if gfx or sr.get(1, 0) & 1 else 9
    width = (cr.get(1, 0) + 1) * dots // (2 if gfx and ar.get(0x10, 0) & 0x40 else 1)
    ov = cr.get(7, 0)
    vdisp = cr.get(0x12, 0) + ((ov >> 1) & 1) * 256 + ((ov >> 6) & 1) * 512 + 1
    if not gfx:
        return width, vdisp
    msl = cr.get(9, 0)
    rows = vdisp // (2 if msl & 0x80 else 1)
    if cr.get(0x17, 0) & 1:                     # no CGA interleave: every scan line of a row repeats
        rows //= (msl & 0x1F) + 1
    return width, rows


def _mode_test(mode: int) -> TestFn:
    """INT 10h AH=00h for one standard mode: AH=0Fh, the BIOS data area (0040:0049h, 4Ah, 84h,
    85h), text or graphics and the buffer address (GR06, AR10), the resolution the CRTC, sequencer
    and attribute registers give, and the refresh rate of the IBM VGA modes (70 Hz; 60 Hz for the
    480-line modes 11h and 12h)."""
    def run(c: Ctx) -> str:
        kind, cols, rows, ch, width, height, buf, hz = MODES[mode]
        m = c.machine()
        m.int10(mode)
        ax = m.int10(0x0F00)['ax']
        check(ax & 0x7F == mode and ax >> 8 & 0xFF == cols,
              'AH=0Fh: AL %02Xh AH %d, expected mode %02Xh, %d columns' % (ax & 0xFF, ax >> 8 & 0xFF, mode, cols))
        got = (bda(m, 0x49), bda(m, 0x4A, 2), bda(m, 0x84) + 1, bda(m, 0x85, 2))
        check(got == (mode, cols, rows, ch), 'BIOS data: mode %02Xh, %d columns, %d rows, %d scan lines '
              '(expected %02Xh, %d, %d, %d)' % (*got, mode, cols, rows, ch))
        gr6, ar10 = m.r['gc'].get(6, 0), m.r['atc'].get(0x10, 0)
        check(gr6 & 1 == (kind == 'gfx') and ar10 & 1 == (kind == 'gfx'),
              'GR06 %02Xh, AR10 %02Xh: not a %s mode' % (gr6, ar10, kind))
        check(GR06_BUF[gr6 >> 2 & 3] == buf, 'GR06 %02Xh maps %05Xh, expected %05Xh' % (gr6, GR06_BUF[gr6 >> 2 & 3], buf))
        g = geometry(m)
        check(g == (width, height), 'the registers give %dx%d, expected %dx%d' % (*g, width, height))
        f = m.frame()
        check(f[0] is not None and abs(f[0] - hz) < 1.0, 'refresh %s Hz, expected about %d'
              % ('unknown' if f[0] is None else '%.2f' % f[0], hz))
        return '%dx%d %s, %.2f Hz' % (width, height, kind, f[0])
    return run


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    *[('bios.mode.%02Xh' % mode, _mode_test(mode), 'mda cga ega vga emu cleanroom clean') for mode in MODES],
    ('bios.mode.text_350_400', RomTest(t_int10_modes), 'rom emu cleanroom clean'),
    ('bios.mode.cga_copies', RomTest(t_int10_cga_copies), 'rom emu cleanroom clean'),
    ('bios.mode.keep_memory', RomTest(t_int10_modeset), 'rom emu cleanroom clean'),
    ('bios.mode.ibm_registers', t_vga_registers, 'mda cga ega vga emu cleanroom clean'),
    ('bios.mode.register_rules', t_mode_rules, 'vga emu cleanroom clean'),
    ('bios.mode.200_lines', t_lines200, 'cga vga emu cleanroom clean'),
    ('bios.mode.mono', t_mono, 'mda emu cleanroom clean'),
    ('bios.mode.font_load', RomTest(t_int10_font), 'rom emu cleanroom clean'),
    ('bios.mode.attr_flipflop', RomTest(t_int10_attr_flip), 'rom emu cleanroom clean'),
    ('bios.mode.cr45_hw_cursor_off', RomTest(t_int10_cr45), 'rom emu cleanroom clean'),
    ('bios.mode.cr53_mmio_off', RomTest(t_int10_cr53), 'rom emu cleanroom clean'),
    ('bios.mode.sra_2mclk_writes', RomTest(t_int10_sra), 'rom emu cleanroom clean'),
    ('bios.mode.never_written', RomTest(t_int10_never_written), 'rom s3 emu cleanroom clean'),
    ('bios.mode.cr66_enh_off', RomTest(t_int10_cr66), 'rom s3 emu cleanroom clean'),
    ('bios.mode.cr31_memory_path', RomTest(t_int10_cr31), 'rom emu cleanroom clean'),
    ('bios.mode.driver_putback', t_driver_putback, 's3 emu cleanroom clean'),
]
