"""tests_bios_vbe.py - bios.vbe: the VESA BIOS extension.

VBE 1.2 (4F00h-4F08h) and 4F15h DDC: the mode list and every VESA mode set, the
windows, line length and display start, the state, the output calls in the VESA
modes, the graphics engine clear and the display FIFO a mode set programs.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.vbe.functions
      VBE 1.2 as milestone 4 needs it, one check per rule of spec C: 4F00h (VBE-20 to VBE-27,
      the list of VBE12_MODES, a buffer that wraps at FFFFh, no 512-byte VBE2 block), 4F01h
      101h, 100h and the refused numbers (VBE-30 to VBE-37), the functions outside
      00h-03h, 05h-07h (VBE-3), 4F03h in standard and VESA modes (VBE12 6.5), 4F05h-4F07h refused
      in mode 03h (VBE-6), refused 4F02h numbers (VBE-2, VBE-41), 4F02h of a standard mode
      (BX = 0003h etc.) equal to AH=00h (VBE12 4, issue #223), the clear of all memory
      and the bit 15 keep (VBE-43), the registers, timing and DAC after 4F02h 101h (VBE-44,
      MODE-104 to MODE-136; the blank end at HT - 2, issue #50), the BIOS data, AH=0Fh = 40h and AH=00h AL=40h/C0h (VBE-45),
      the same state after any mode (VBE-47), 4F05h and the far window function on every
      bank, their refusals, the old CR35/CR51 bank fields, locks and indexes (VBE-5,
      VBE-50 to VBE-57); 4F06h and 4F07h in 101h: locks and indexes, the old start fields
      (CR31 bits 5-4, CR51 bits 1-0), CR43 bit 2 as offset bit 8, offset 0 refused
  bios.vbe.modes
      every VBE 1.2 mode the ROM lists, with 1, 2 and 4 MB, one check per mode
      (bios.vbe.modes.<mode>) against VBE12_MODES (the resolution and colours of VBE12 4, the
      DMT and IBM timings): 4F01h's 40 bytes (D0 from the memory, D2, the pages, the
      colour fields), 4F02h, the rate within 0.5 %, sync polarities, blank and sync
      lengths, the vertical blank end at VT - 2 (issue #152), the clear, the BIOS data, 4F03h, AH=00h with AH=0Fh's number, 4F05h on every bank
      (4 CR6A pages a bank in a planar mode), the text calls where D2 = 1 and none
      elsewhere, refusals of the 2 MB modes on 1 MB, a fresh mode 03h after (MODE-144),
      4F01h into a buffer that wraps at FFFFh; 4F06h (get, a wider line and its CRTC
      offset, refusals, back to the default at 4F02h where a wider line fits) and 4F07h (the
      start in CR0C/CR0D/CR69, the get, refusals) in the graphics modes, both refused in
      the text modes
  bios.vbe.planar_output
      102h: 4F06h accepts 864 pixels, refuses 865 and larger without changing state.
      Check the bottom pixel and text row directly in all four planes, and check that
      4F02h restores the default line length and 0040:004Ah (issue #498).
  bios.vbe.s3_mode_numbers
      The S3 mode numbers (spec C "S3 mode numbers through INT 10h AH=00h", issue #280), one check
      each: every listed mode has its own AH=0Fh number in 14h-7Fh outside the numbers t_errors
      refuses, 40h 101h, 6Ah 102h and 4Bh 103h (numbers; S3M-1, S3M-6, VBE-45, VBE12 4); AH=00h with
      that number sets the state 4F02h with the VESA number sets, the registers, the S3 registers,
      video memory, the DAC and the BIOS data (ah00; S3M-1), and so does 4F02h with BH = 0 and the
      number in BL (s3m4; S3M-4, VBE-42), with 1, 2 and 4 MB; a mode that does not fit is refused both
      ways and nothing changes (s3m3; S3M-3); 49h and 4Bh set 101h and 103h (s3m2; S3M-2, 49h a second
      number of 101h, S3M-5); 4F01h and 4F02h take 0201h and 0203h as 0101h and 0103h, 8201h keeps
      memory (s3m7; S3M-7), and 0200h, 0202h and the other 02xxh are refused (s3m7_refused). After
      0201h and 8201h 4F03h returns what it returns after 0101h and 8101h, 0101h (s3m7_4f03; S3M-7
      amended by decision S3-2XX-2, Q-2026-12-05-1, issue #369).
  bios.vbe.window_function
      the far window function of 4F01h in the planar 102h, 104h and the direct colour 111h,
      112h, with 1, 2 and 4 MB: set and get of the first, second and last position (CR6A
      x 4 in planar), the registers kept, a position past the last ignored (VBE-56, VBE-54)
  bios.vbe.state
      4F04h: the sizes per CX 0-0Fh, CX bits 15-4 and DL=03h refused, a CX=0Fh save and restore in 101h, 103h,
      102h, 03h, 107h and the direct colour 10Dh, 112h, 117h (those that fit) over another
      mode (VGA and S3 registers with CR67, SR15, SR18, 4AE8h, DAC, BIOS data, timing,
      the S3 keys as found, SR15 bit 5 pulsed), CX=08h restoring the S3 registers alone
  bios.vbe.pm
      4F10h, VBE/PM 1.0 (spec C VBE-92 and VBE-133 to VBE-136; vga/vbe/pm.inc): BL=00h
      AX 004Fh, BL 10h, BH 07h; BL=01h with BH 00h, 01h, 02h and 04h sets SR0D bits 7-4 (VSYNC and
      HSYNC held at 0, T32/64 SR0D) with bits 3-0 kept, and BL=02h reads each state back, also one a
      program wrote to SR0D; BH 03h, 08h (reduced on), 10h, FFh and BL 03h, 80h, FFh refused (AX
      014Fh) with SR0D unchanged; the other registers, the S3 keys and the indexes as found; each
      state lasts through AH=00h, 4F02h (every VESA mode with Off, a refused one too), AH=12h
      BL=36h, AX=1114h and AX=1C02h: SR0D as before and BL=02h the state (VBE-135, MODE-150,
      issue #365)
  bios.vbe.ddc
      (emulator only, Trio64V+/V2/UV+ models) 4F15h with the same model: with a monitor BL=00h
      reports DDC2 and BL=01h returns the monitor's 128 bytes (A0h, then A1h); without one
      no DDC level and no EDID; registers that are not outputs, MMFF20's lines, CR53 and
      CR6F as found (part C VBE-100 to VBE-113, VBE-121 to VBE-127); SKIP on the Trio32
      and Trio64 models and on a BIOS without VBE/DDC. Expected to fail on the V2 and UV+
      models, which this image does not serve (CHIP_EXPECTED_FAIL)
  bios.vbe.ddc_faults
      (emulator only, --chip 765) a monitor that stretches SCL still gives the EDID, one that
      holds SCL LOW for good makes BL=01h fail without a hang; 86c765_*.vbi on the Trio64 model
      answers as a board without DDC lines (VBE-84, VBE-104)
  bios.vbe.fifo_m
      4F02h sets the display FIFO M of FIFO_M for the installed memory (issue #156), and a
      VGA mode set after it M = 31 again (MODE-148); on the Trio64V+ model (86c765_*.vbi)
      CR54 = 30h in every mode and memory size (FIFO_M_VPLUS, MODE-153, issue #364), with
      CR6F bit 0 = 0 and 1, and no mode set reads CR6F (#267)
  bios.vbe.tty
      Issues #74 and #77: AH=0Eh draws in the VESA packed modes 100h, 101h, 103h, 105h, 107h and the
      direct colour modes 10Dh-117h, so DOS output is seen there (vga/gfx/vesa.inc). In each mode that
      fits 2 MB: "Hi" at the top left in colour 0Fh, every pixel of both cells the INT 43h glyph in the
      pixel of the DAC entry (the entry at 8 bits, else its colour packed by the mode's masks, tty_pixel),
      0 elsewhere, and the cursor after it; a cell whose lines lie in two 64 KB banks, in colour 07h;
      at the end of the last row the next character wraps and the text rows scroll up one row by engine
      BitBLTs, one where a scan line is one engine line, else one a line and piece, and a CPU fill
      (every cell checked moved up a row, the last row blank, the cursor on
      it); the caller's bank (4F05h), CR50, CR40, the keys and indexes back as found. Then with the
      engine stuck a scroll returns, the engine reset, and the cursor is on the last row. The other
      output calls: bios.vbe.output.
  bios.vbe.output
      Issue #74, Q-2026-11-25-6: with ModeAttributes D2 = 1 the other output calls draw in the VESA
      packed and direct colour modes as in mode 13h (vga/gfx/vesa.inc), in each mode that fits 2 MB:
      AH=09h in colour BL on background BH, CX cells on into the next row, the cursor kept; AH=08h
      the code of a cell, 00h on a blank one; AH=06h up 2 and AH=07h down 1 on a window across the
      middle column (the engine lines split there in the modes of two engine lines a scan line), the
      new lines in colour BH, the cells beside the window kept, AL = 0 blanks the window; AH=13h with
      attribute bytes, CR and LF, the cursor after it; AH=0Ch/0Dh at the last pixel (in a direct
      colour mode the DAC entry found back from the pixel), AH=0Dh past video memory AL as given;
      AH=05h one page and the CRTC start of 4F07h kept; the caller's bank, CR50, CR40, the keys and
      indexes back as found.
  bios.vbe.scroll
      The VESA scroll where the engine does not move the lines (s3-trio64/gfx/vesascroll.inc, issue #331). The
      window is left as it was, on purpose, when no CR50 width divides the line (4F06h 1000 pixels in
      101h: no engine command, memory unchanged) and when the window reaches past video memory (1 MB,
      4096 bytes a line, which 4F06h refuses there (VBE-62) and a program writes into CR13/CR51
      itself; 256 lines: the whole screen; a window of rows 0-9, inside it, does scroll). In
      117h (2048 bytes a line, two engine lines of 1024) an engine stuck after the first piece of the
      first line: the call returns, the engine is reset, and the bank, CR50, CR40 and the S3 keys are
      as before. features.md: the CPU does the clear's work, not the scroll's.
  bios.vbe.engine_clear
      (emulator only) 4F02h in every VESA graphics mode that fits, with 1, 2 and 4 MB, A5h in
      memory first: all of video memory cleared by one graphics engine fill (MODE-151, issue
      #72), CR50, 4AE8h and CR40 bit 0 afterwards as a set with bit 15 (no clear) leaves
      them, which keeps memory and runs no fill; with the engine stuck the CPU clears
      instead, the engine is reset and CR6A, CR50, 4AE8h, CR40 bit 0 are as with it
      working (101h, 111h, 102h, 104h at 1, 2 and 4 MB)
"""
from __future__ import annotations
import struct
from typing import Any, Callable

from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_BP, UC_X86_REG_BX, UC_X86_REG_CS, UC_X86_REG_CX,
                               UC_X86_REG_DI, UC_X86_REG_DS, UC_X86_REG_DX, UC_X86_REG_EAX, UC_X86_REG_EBP,
                               UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EDX,
                               UC_X86_REG_EFLAGS, UC_X86_REG_ES, UC_X86_REG_ESI, UC_X86_REG_IP, UC_X86_REG_SI,
                               UC_X86_REG_SP, UC_X86_REG_SS)
from vgaemu import CHIPS, DdcMonitor, Machine, REGNAMES, budget_msg
from testkit import (Ctx, FIFO_M, FIFO_M_VPLUS, Recorder, RomCtx, RomTest, Skip, TTY_MODES, TestFn, VBE12_HELD, rom_has,
                     VBE12_LISTED, VBE12_MASKS, VBE12_MODES, bda, check, ddc_edid, fifo_cr54, tty_bytes,
                     tty_cell, tty_pixel, vesa_listed)


def vga_state(m: Machine) -> tuple[Any, ...]:
    """Standard VGA registers, BIOS data area, video memory and DAC (to see that nothing changed)."""
    r = m.r
    return (r['misc'], tuple(r['seq'].get(i, 0) for i in range(5)), tuple(r['crtc'].get(i, 0) for i in range(0x19)),
            tuple(r['gc'].get(i, 0) for i in range(9)), tuple(r['atc'].get(i, 0) for i in range(0x15)),
            m.mem(0x400, 0x100), m.mem(0xA0000, 0x20000), tuple(bytes(p) for p in m.planes), tuple(map(tuple, m.dac)))


def _vbe_4f00(m: Machine, blocks: int) -> None:
    """VBE-20 to VBE-27 and VBE-10 for t_vbe: the 4F00h block."""
    # VBE-20 to VBE-27: 4F00h, a buffer that crosses FFFFh and holds 'VBE2' (no 512-byte block)
    m.mu.mem_write(0x8000 + 0xFF80, b'VBE2' + b'\xEE' * 0x17C)      # the block, and past FFFFh unwrapped
    m.mu.mem_write(0x8000, b'\xEE' * 0x200)                          # the wrapped part and past it
    before = vga_state(m)
    r = m.int10(0x4F00, es=0x0800, di=0xFF80)
    check(r['ax'] == 0x004F and r['es'] == 0x0800, 'VBE-20: 4F00h AX %04X ES %04X' % (r['ax'], r['es']))
    b = m.mem(0x8000 + 0xFF80, 0x80) + m.mem(0x8000, 0x80)
    check(m.mem(0x8000 + 0x80, 0x180) == b'\xEE' * 0x180 and m.mem(0x18000, 0x100) == b'\xEE' * 0x100,
          'VBE-21: 4F00h wrote past 256 bytes, or did not wrap at FFFFh')
    check(b[:4] == b'VESA' and struct.unpack_from('<H', b, 4)[0] == 0x0102, 'VBE-22: %r version %04X' % (b[:4], struct.unpack_from('<H', b, 4)[0]))
    off, seg = struct.unpack_from('<HH', b, 6)
    oem = m.mem(seg * 16 + off, 64).split(b'\0')[0]
    check(seg == 0xC000 and b'Trio64' in oem and b'S3' in oem, 'VBE-23: OEM string %04X:%04X %r' % (seg, off, oem))
    check(struct.unpack_from('<I', b, 0x0A)[0] == 0, 'VBE-24: capabilities %08X' % struct.unpack_from('<I', b, 0x0A)[0])
    off, seg = struct.unpack_from('<HH', b, 0x0E)
    lst = tuple(vesa_listed(m, 64))
    check(seg == 0xC000 and lst == tuple(VBE12_LISTED), 'VBE-10, VBE-25: mode list at %04X:%04X %s' % (
        seg, off, ' '.join('%03X' % v for v in lst)))
    check(struct.unpack_from('<H', b, 0x12)[0] == blocks, 'VBE-26: TotalMemory %d, expected %d' % (struct.unpack_from('<H', b, 0x12)[0], blocks))
    check(b[0x14:] == bytes(0xEC), 'VBE-21: reserved bytes 14h-FFh not 00h')
    check(vga_state(m) == before, 'VBE-27: 4F00h changed the video state')


def _vbe_4f01(m: Machine, mb: int) -> tuple[int, int]:
    """VBE-30 to VBE-37 for t_vbe: the 4F01h blocks and the refused numbers; returns the
    window function pointer (segment, offset)."""
    # VBE-30 to VBE-37: 4F01h
    pages = {0x100: (mb << 20) // 256000 - 1, 0x101: (mb << 20) // 307200 - 1}
    for cx, attr, y in ((0x101, 0x1F, 480), (0x100, 0x1F, 400), (0x8101, 0x1F, 480)):  # D2 = 1 (issue #74)
        m.mu.mem_write(0x9000, b'\xEE' * 0x200)
        r = m.int10(0x4F01, cx=cx, es=0x0900, di=0)
        i = m.mem(0x9000, 0x200)
        check(r['ax'] == 0x004F and (r['cx'], r['es']) == (cx, 0x0900), 'VBE-30: 4F01h CX=%04X AX %04X' % (cx, r['ax']))
        check(i[0x100:] == b'\xEE' * 0x100, 'VBE-30: 4F01h CX=%04X wrote past 256 bytes' % cx)
        check(struct.unpack_from('<H', i, 0)[0] == attr, 'VBE-31: %04Xh ModeAttributes %04X, expected %04X' % (cx, struct.unpack_from('<H', i, 0)[0], attr))
        wa, wb, gran, size, sa, sb = struct.unpack_from('<BBHHHH', i, 2)
        check((wa, wb, gran, size, sa, sb) == (7, 0, 64, 64, 0xA000, 0), 'VBE-32: %04Xh window fields %s' % (cx, (wa, wb, gran, size, hex(sa), sb)))
        check(struct.unpack_from('<HHH', i, 0x10) == (640, 640, y) and tuple(i[0x16:0x1D]) == (8, 16, 1, 8, 1, 4, 0),
              '%04Xh: geometry %s %s' % (cx, struct.unpack_from('<HHH', i, 0x10), tuple(i[0x16:0x1D])))
        check(i[0x17] == 16, 'VBE-33: %04Xh YCharSize %d' % (cx, i[0x17]))
        check(i[0x1D] == min(255, pages[cx & 0x1FF]), 'VBE-34: %04Xh pages %d, expected %d' % (cx, i[0x1D], pages[cx & 0x1FF]))
        check(i[0x1E] == 1 and i[0x1F:0x27] == bytes(8), 'VBE-35: %04Xh colour fields %s' % (cx, i[0x1E:0x27].hex()))
        check(i[0x27] == 0 and i[0x28:0x100] == bytes(0xD8), 'VBE-36: %04Xh DirectColorModeInfo / reserved not 0' % cx)
        off, seg = struct.unpack_from('<HH', i, 0x0C)
        check(seg == 0xC000 and off, 'VBE-37: %04Xh WinFuncPtr %04X:%04X' % (cx, seg, off))
        winfunc = (seg, off)
    for cx in (0x0106, 0x0118, 0x0119, 0x011B, 0x0000, 0x0013, 0x017F, 0x0301, 0x4101):
        m.mu.mem_write(0x9000, b'\xEE' * 0x100)
        r = m.int10(0x4F01, cx=cx, es=0x0900, di=0)
        check(r['ax'] == 0x014F and m.mem(0x9000, 0x100) == b'\xEE' * 0x100, 'VBE-30: 4F01h CX=%04X AX %04X or the buffer changed' % (cx, r['ax']))
    return winfunc


def int10x(m: Machine, ax: int, bx: int = 0, cx: int = 0, dx: int = 0, si: int = 0, di: int = 0, bp: int = 0, es: int = 0,
           std: bool = False, cli: bool = False) -> dict[str, int]:
    """INT 10h like Machine.int10, optionally with DF set or IF clear by the caller; returns all 16-bit
    registers."""
    mu = m.mu
    mu.mem_write(0x7D00, (b'\xFD' if std else b'\xFC') + b'\xCD\x10\xF4')
    for reg, v in ((UC_X86_REG_AX, ax), (UC_X86_REG_BX, bx), (UC_X86_REG_CX, cx), (UC_X86_REG_DX, dx),
                   (UC_X86_REG_SI, si), (UC_X86_REG_DI, di), (UC_X86_REG_BP, bp)):
        mu.reg_write(reg, v)
    for reg, v in ((UC_X86_REG_CS, 0), (UC_X86_REG_SS, 0), (UC_X86_REG_SP, 0x7000), (UC_X86_REG_DS, 0),
                   (UC_X86_REG_ES, es), (UC_X86_REG_EFLAGS, 0x002 if cli else 0x202)):
        mu.reg_write(reg, v)
    mu.emu_start(0x7D00, 0x7D03, count=Machine.call_limit)
    if mu.reg_read(UC_X86_REG_IP) != 0x7D03:
        raise AssertionError(budget_msg('INT 10h AX=%04X' % ax, Machine.call_limit, '--call-limit',
                                        '%04X:%04X' % (mu.reg_read(UC_X86_REG_CS), mu.reg_read(UC_X86_REG_IP))))
    return {k: mu.reg_read(r) for k, r in (('ax', UC_X86_REG_AX), ('bx', UC_X86_REG_BX), ('cx', UC_X86_REG_CX),
                                            ('dx', UC_X86_REG_DX), ('si', UC_X86_REG_SI), ('di', UC_X86_REG_DI),
                                            ('bp', UC_X86_REG_BP), ('es', UC_X86_REG_ES))}


def vbe_far(m: Machine, ptr: tuple[int, int], bx: int, dx: int, ds: int = 0x1234, es: int = 0x5678) -> dict[str, int]:
    """A far CALL to the VBE window function at ptr (segment, offset) from a stub at 0000:7D60, with
    BX, DX and odd DS and ES; returns the registers after it (VBE-56)."""
    mu = m.mu
    seg, off = ptr
    mu.mem_write(0x7D60, bytes([0x9A]) + struct.pack('<HH', off, seg) + b'\xF4')
    for reg, v in ((UC_X86_REG_EAX, 0xA5A50000), (UC_X86_REG_EBX, 0x11110000 | bx), (UC_X86_REG_ECX, 0x22223333),
                   (UC_X86_REG_EDX, 0x44440000 | dx), (UC_X86_REG_ESI, 0x55556666), (UC_X86_REG_EDI, 0x77778888),
                   (UC_X86_REG_EBP, 0x9999AAAA), (UC_X86_REG_CS, 0), (UC_X86_REG_SS, 0), (UC_X86_REG_SP, 0x7000),
                   (UC_X86_REG_DS, ds), (UC_X86_REG_ES, es), (UC_X86_REG_EFLAGS, 0x002)):
        mu.reg_write(reg, v)
    mu.emu_start(0x7D60, 0x7D65, count=Machine.call_limit)
    check(mu.reg_read(UC_X86_REG_IP) == 0x7D65, 'window function: did not return to the caller')
    return {k: mu.reg_read(v) for k, v in (('eax', UC_X86_REG_EAX), ('ebx', UC_X86_REG_EBX), ('ecx', UC_X86_REG_ECX),
                                            ('edx', UC_X86_REG_EDX), ('esi', UC_X86_REG_ESI), ('edi', UC_X86_REG_EDI),
                                            ('ebp', UC_X86_REG_EBP), ('ds', UC_X86_REG_DS), ('es', UC_X86_REG_ES),
                                            ('flags', UC_X86_REG_EFLAGS))}


def _vbe_refused(m: Machine, winfunc: tuple[int, int]) -> None:
    """VBE-1, VBE-2, VBE-3, VBE-41, VBE-6 and VBE-57 for t_vbe: the calls refused in modes 03h and 13h change nothing."""
    # VBE-1, VBE-3: functions outside 00h-08h (4F03h, 4F04h, 4F06h and 4F07h by the owner's decisions
    # of 24 November 2026, 4F08h by that of 25 November 2026; 4F10h, VBE/PM, t_vbe_pm)
    before = vga_state(m)
    for ax in (0x4F09, 0x4F0A, 0x4F14, 0x4F16, 0x4F4F, 0x4FFF):
        r = m.int10(ax, bx=0x0101, cx=0, dx=0)
        check(r['ax'] & 0xFF != 0x4F, 'VBE-3: AX=%04Xh returned AX %04X (AL 4Fh: supported)' % (ax, r['ax']))
    check(vga_state(m) == before, 'VBE-3: an unsupported function changed the video state')
    # VBE-84: 4F15h (VBE/DDC, the owner's decision of 25 November 2026) on a board without DDC lines:
    # BL=00h AX 004Fh, BX 0000h (no DDC level, BH 0 whatever it was); BL=01h (read EDID) and 02h-FFh
    # AX 014Fh, BX as given; every other register as given, the EDID buffer and the video state
    # untouched (issue #189 group H: BL=00h gave 014Fh)
    for bx in (0x5A00, 0x0000, 0x5A01, 0x0001, 0x0002, 0x0080, 0x00FF):
        m.mu.mem_write(0x9000, b'\xEE' * 0x80)
        r = int10x(m, 0x4F15, bx=bx, cx=0x1234, dx=0x5678, si=0x9ABC, di=0x0010, bp=0xDEF0, es=0x0900)
        want = dict(ax=0x014F, bx=bx, cx=0x1234, dx=0x5678, si=0x9ABC, di=0x0010, bp=0xDEF0, es=0x0900)
        if bx & 0xFF == 0:
            want.update(ax=0x004F, bx=0x0000)
        wrong = ['%s %04X not %04X' % (k, r[k], v) for k, v in want.items() if r[k] != v]
        check(not wrong, 'VBE-84: 4F15h BX=%04X returned %s' % (bx, ', '.join(wrong)))
        check(m.mem(0x9000, 0x80) == b'\xEE' * 0x80, 'VBE-84: 4F15h BX=%04X wrote the EDID buffer' % bx)
    check(vga_state(m) == before, 'VBE-84: 4F15h changed the video state')
    # VBE-41, VBE-2: refused numbers change nothing
    # (0083h, 00E9h: BL bit 7, open question 5; 0008h, 000Ch: no AH=00h mode; 0014h, 0057h, 007Fh: no
    # mode of this ROM has the number, S3M-6; the ROM's own numbers are set, S3M-4, t_vbe_s3_numbers)
    for bx in (0x0106, 0x8106, 0x0118, 0x011A, 0x017F, 0x01FF, 0x0200, 0x4101, 0x4100, 0x0083, 0x00E9, 0x8083,
               0x0008, 0x000C, 0x0014, 0x0057, 0x007F, 0x00FF):
        r = m.int10(0x4F02, bx=bx, cx=0x1234, dx=0x5678)
        check((r['ax'], r['bx'], r['cx'], r['dx']) == (0x014F, bx, 0x1234, 0x5678), 'VBE-41: 4F02h BX=%04X: AX %04X' % (bx, r['ax']))
        check(vga_state(m) == before, 'VBE-2: refused 4F02h BX=%04X changed the video state' % bx)
    # VBE-6/57: 4F05h-4F07h and the window function refuse in a standard mode, 03h and 13h (VALIDATE
    # 'VBE window B, 4F05-4F07 in std modes' makes the same calls on the card)
    for mode in (0x03, 0x13):
        if mode != 0x03:
            m.int10(mode)
            before = vga_state(m)
        cr6a = m.r['crtc'].get(0x6A, 0)
        for ax, bx in ((0x4F05, 0x0000), (0x4F05, 0x0100), (0x4F06, 0x0000), (0x4F06, 0x0001), (0x4F07, 0x0000), (0x4F07, 0x0001)):
            check(m.int10(ax, bx=bx, cx=640, dx=1)['ax'] == 0x014F, 'VBE-6: %04Xh BX=%04X in mode %02Xh not refused' % (ax, bx, mode))
        check(vga_state(m) == before, 'VBE-6: 4F05h-4F07h changed mode %02Xh' % mode)
        vbe_far(m, winfunc, 0, 1)
        check(m.r['crtc'].get(0x6A, 0) == cr6a and vga_state(m) == before, 'VBE-57: the window function changed mode %02Xh' % mode)
    m.int10(0x0003)


def vbe_bank(m: Machine) -> int:
    """The effective 64 KB bank in the window: CR6A bits 5-0, else CR35 bits 3-0 and CR51 bits 3-2
    (T32/64 CR31/35/51/6A; spec C VBE-55)."""
    cr = m.r['crtc']
    return cr.get(0x6A, 0) & 0x3F or (cr.get(0x35, 0) & 0x0F) | ((cr.get(0x51, 0) >> 2) & 3) << 4


def s3_keys(m: Machine) -> tuple[int, int, int, int, int]:
    """SR08, CR38, CR39, the sequencer and CRTC indexes (CONV-8, CONV-9, VBE-5)."""
    return (m.r['seq'].get(8, 0), m.r['crtc'].get(0x38, 0), m.r['crtc'].get(0x39, 0), m.r['si'], m.r['ci'])


def _vbe_set_101(c: Ctx, m: Machine) -> None:
    """VBE-43 to VBE-45, MODE-104 to MODE-136 and VBE-31 D2 for t_vbe: 4F02h 101h."""
    # VBE-43: the clear of all M bytes; VBE-44: the registers; VBE-45: BIOS data
    m.r['crtc'][0x35] = (m.r['crtc'].get(0x35, 0) & 0xF0) | 5      # a program's own bank (VBE-53)
    m.vram[:] = b'\x5A' * len(m.vram)
    keys = s3_keys(m)
    r = m.int10(0x4F02, bx=0x0101, cx=0x1234, dx=0x5678)
    check((r['ax'], r['bx'], r['cx'], r['dx']) == (0x004F, 0x0101, 0x1234, 0x5678), 'VBE-40: 4F02h 0101h AX %04X' % r['ax'])
    check(s3_keys(m) == keys, 'VBE-5: locks and indexes %s, expected as found %s' % (s3_keys(m), keys))
    m.sync()
    left = sum(1 for x in m.vram if x)
    check(not left, 'VBE-43: %d of %d bytes of video memory not cleared' % (left, len(m.vram)))
    cr, sr = m.r['crtc'], m.r['seq']
    # CR54: by MODE-137 for the image's MCLK (FIFO_M): at 50.11 MHz M = 27 (D8h, MODE-136's value)
    # with 2 MB and 13 with 1 MB (FIFO_M; issue #331); an image whose profile counts M in MCLKs (the
    # Trio64V+'s, HAS_FIFO_M_MCLK) 6 MCLKs in every mode, CR54 = 30h (FIFO_M_VPLUS, MODE-153; issue #364)
    fifo_m = FIFO_M_VPLUS if rom_has('HAS_FIFO_M_MCLK') else FIFO_M[0x101][0 if Machine.vram == 1 else 1]
    cr54 = fifo_cr54(fifo_m or 0)
    # CR31: MODE-127's 09h with bit 2, the 16-bit path (decision CR31-2, Q-2026-12-01-3, issue #186)
    want = {0x31: 0x0D, 0x32: 0x00, 0x13: 0x50, 0x0C: 0, 0x0D: 0, 0x69: 0, 0x6A: 0, 0x50: 0x40, 0x43: 0, 0x67: 0, 0x54: cr54,
            0x60: 0xFF, 0x42: 0, 0x5D: 0, 0x5E: 0x40, 0x3B: 0x5A, 0x18: 0xFF}
    bad = ['CR%02X %02X (%02X)' % (k, cr.get(k, 0), v) for k, v in want.items() if cr.get(k, 0) != v]
    bad += ['CR35 bits 3-0 %X' % (cr.get(0x35, 0) & 15)] if cr.get(0x35, 0) & 15 else []
    bad += ['CR51 %02X' % cr.get(0x51, 0)] if cr.get(0x51, 0) else []
    bad += ['CR3A %02X' % cr.get(0x3A, 0)] if cr.get(0x3A, 0) & 0xBF != 0x17 else []
    bad += ['CR34 bit 4'] if not cr.get(0x34, 0) & 0x10 else []
    bad += ['CR58 bit 4'] if cr.get(0x58, 0) & 0x10 else []
    bad += ['SR12/13 %02X %02X' % (sr.get(0x12, 0), sr.get(0x13, 0))] if (sr.get(0x12, 0), sr.get(0x13, 0)) != (0x61, 0x28) else []
    bad += ['SR15 %02X' % sr.get(0x15, 0)] if sr.get(0x15, 0) & 0x71 or not sr.get(0x15, 0) & 2 else []
    bad += ['SR18 bit 7'] if sr.get(0x18, 0) & 0x80 else []
    bad += ['MISC %02X' % m.r['misc']] if m.r['misc'] != 0xEF else []
    check(not bad, 'VBE-44 / MODE-124 to MODE-136: %s' % ', '.join(bad))
    # the blank ends at HT - 2 as in the standard modes, not HT - 1 (issue #50: the 764-P card blanked
    # the left 280 pixels with HT - 1); 6 bits: CR05 bit 7 and CR03 bits 4-0, no CR5D bit 3
    ebl = (cr.get(0x03, 0) & 0x1F) | (cr.get(0x05, 0) & 0x80) >> 2
    check(ebl == (cr.get(0x00, 0) + 5 - 2) & 0x3F and not cr.get(0x5D, 0) & 8,
          'MODE-112: blank end %02Xh (CR5D %02X), expected HT - 2 = %02Xh' % (ebl, cr.get(0x5D, 0), (cr.get(0x00, 0) + 3) & 0x3F))
    check(vbe_bank(m) == 0, 'VBE-53: bank %d after 4F02h, expected 0 (CR35 was 5)' % vbe_bank(m))
    hz, _, _, vtot = m.frame()
    check(abs(hz - 59.66) < 0.05 and vtot == 525, 'MODE-104/119: %.2f Hz %d lines, expected 59.66 Hz 525' % (hz, vtot))
    ref = c.machine()
    ref.int10(0x0013)
    check(m.dac_bytes() == ref.dac_bytes(), 'VBE-44: the DAC is not the palette of a mode 13h set')
    bdaw = (bda(m, 0x49), bda(m, 0x4A, 2), bda(m, 0x84), bda(m, 0x85, 2), bda(m, 0x4E, 2), m.mem(0x450, 16), bda(m, 0x62),
            bda(m, 0x63, 2), bda(m, 0x87) & 0x80)
    check(bdaw == (0x40, 80, 29, 16, 0, bytes(16), 0, 0x3D4, 0), 'VBE-45: BIOS data %s' % (bdaw,))
    off, seg = struct.unpack('<HH', m.mem(0x43 * 4, 4))
    fi = m.int10(0x1130, bx=0x0600)
    check((seg, off) == (fi['es'], fi['bp']), 'VBE-45: INT 43h %04X:%04X is not the 8x16 font' % (seg, off))
    r = m.int10(0x0F00)
    check(r['ax'] == 0x5040 and r['bx'] >> 8 == 0, 'VBE-45: AH=0Fh AX %04X, expected 5040h' % r['ax'])
    # VBE-31 D2 = 1: each BIOS output function draws in 101h (vga/gfx/vesa.inc, issue #74; in detail in
    # bios.vbe.output)
    m.mu.mem_write(0x8000, b'AB')
    for ax, kw in ((0x0C0F, dict(cx=10, dx=10)), (0x0941, dict(bx=0x000F, cx=5)),
                   (0x0601, dict(bx=0x0F00, cx=0, dx=0x1D4F)), (0x1300, dict(bx=0x000F, cx=2, es=0x0800, bp=0))):
        m.sync()
        vbefore = bytes(m.vram)
        m.int10(ax, **kw)
        m.sync()
        check(bytes(m.vram) != vbefore, 'VBE-31: AX=%04Xh drew nothing in 101h, where D2 = 1 says it does' % ax)


def _vbe_banks(m: Machine, winfunc: tuple[int, int], blocks: int) -> None:
    """VBE-50 to VBE-56 for t_vbe: 4F05h and the window function on every bank."""
    # VBE-50 to VBE-56: 4F05h and the window function, every bank, wrong windows, out of range
    for bank in (1, blocks - 1, 0):
        m.mu.mem_write(0xA0000, bytes([bank]) * 16)
    m.sync()
    for bank in range(blocks):
        r = m.int10(0x4F05, bx=0, dx=bank)
        check(r['ax'] == 0x004F and r['dx'] == bank and vbe_bank(m) == bank, 'VBE-51: 4F05h set %d: AX %04X bank %d' % (bank, r['ax'], vbe_bank(m)))
        r = m.int10(0x4F05, bx=0x0100, dx=0xFFFF)
        check(r['ax'] == 0x004F and r['dx'] == bank, 'VBE-55: 4F05h get %d: AX %04X DX %04X' % (bank, r['ax'], r['dx']))
    for bx, dx in ((0x0001, 0), (0x0101, 0), (0x0200, 0), (0x0000, blocks), (0x0000, 0xFFFF)):
        r = m.int10(0x4F05, bx=bx, dx=dx)
        check(r['ax'] == 0x014F and vbe_bank(m) == blocks - 1, 'VBE-50/54: 4F05h BX=%04X DX=%04X: AX %04X bank %d' % (bx, dx, r['ax'], vbe_bank(m)))
    m.r['crtc'][0x6A] = 0
    m.r['crtc'][0x35] = (m.r['crtc'].get(0x35, 0) & 0xF0) | 3
    m.r['crtc'][0x51] = 0x04
    r = m.int10(0x4F05, bx=0x0100)
    check(r['dx'] == 0x13, 'VBE-55: get with CR35 = 3, CR51 bits 3-2 = 1: %X, expected 13h' % r['dx'])
    m.int10(0x4F05, bx=0, dx=0)
    check(vbe_bank(m) == 0 and not m.r['crtc'].get(0x35, 0) & 15 and not m.r['crtc'].get(0x51, 0) & 0x0C, 'VBE-53: 4F05h bank 0 left the old fields')
    keys = s3_keys(m)
    for bank in (2 % blocks, 0):
        r = vbe_far(m, winfunc, 0, bank)
        check(vbe_bank(m) == bank and r['eax'] >> 16 == 0xA5A5, 'VBE-56: far set %d: bank %d' % (bank, vbe_bank(m)))
        check((r['ebx'], r['ecx'], r['esi'], r['edi'], r['ebp'], r['ds'], r['es']) == (0x11110000, 0x22223333, 0x55556666, 0x77778888, 0x9999AAAA, 0x1234, 0x5678)
              and r['edx'] >> 16 == 0x4444 and not r['flags'] & 0x200,
              'VBE-56: far set changed registers: %s' % {k: hex(v) for k, v in r.items()})
        r = vbe_far(m, winfunc, 0x0100, 0xFFFF)
        check(r['edx'] & 0xFFFF == bank and r['ebx'] == 0x11110100, 'VBE-56: far get %X, expected %X' % (r['edx'] & 0xFFFF, bank))
    vbe_far(m, winfunc, 0, blocks)
    check(vbe_bank(m) == 0, 'VBE-54 (open question 9): far set out of range changed the bank')
    vbe_far(m, winfunc, 0x0001, 1)
    check(vbe_bank(m) == 0, 'VBE-50/56: far set of window B (BL = 1) changed the bank')
    check(s3_keys(m) == keys, 'VBE-5: locks and indexes after the window calls %s, expected %s' % (s3_keys(m), keys))
    m.sync()


def _vbe_std(m: Machine) -> None:
    """4F02h with a standard VGA mode for t_vbe (VBE12 4: "regular VGA modes may be initialized through
    VESA BIOS function 02h ... simply by placing the mode number in BL and clearing the upper byte
    (BH)"; VBE12 7 step 6, issue #223): from 10Eh, BX = 00h-07h and 0Dh-13h returns AX = 004Fh with
    BX, CX, DX kept, and leaves the registers (the S3 ones too), video memory, the DAC and the BIOS
    data as AH=00h with the same mode does; BX = 8003h keeps video memory and sets 0040:0087h bit 7
    (VBE-43)."""
    def state(m: Machine) -> tuple[Any, ...]:
        m.sync()
        return (vga_state(m), {k: v for k, v in m.r['crtc'].items() if k >= 0x30 and k not in (0x38, 0x39)},
                dict(m.r['seq']), bytes(m.vram))
    for mode in list(range(0x08)) + list(range(0x0D, 0x14)):
        m.int10(0x4F02, bx=0x010E)
        m.int10(mode)
        want = state(m)
        m.int10(0x4F02, bx=0x010E)
        r = m.int10(0x4F02, bx=mode, cx=0x1234, dx=0x5678)
        check((r['ax'], r['bx'], r['cx'], r['dx']) == (0x004F, mode, 0x1234, 0x5678),
              'VBE12 4: 4F02h BX=%04X after 10Eh: AX %04X BX %04X' % (mode, r['ax'], r['bx']))
        check(state(m) == want, 'VBE12 4: 4F02h BX=%04X after 10Eh is not AH=00h AL=%02Xh' % (mode, mode))
    m.int10(0x0003)
    m.mu.mem_write(0xB8000, b'\x5A\x1E' * 8)
    r = m.int10(0x4F02, bx=0x8003)
    check(r['ax'] == 0x004F and m.mem(0xB8000, 16) == b'\x5A\x1E' * 8, 'VBE-43: 4F02h 8003h did not keep memory')
    check(bda(m, 0x87) & 0x80 and m.int10(0x0F00)['ax'] & 0xFF == 0x83, 'VBE-43: 0087h bit 7 / AH=0Fh AL=83h after 8003h')
    m.int10(0x0003)


def _vbe_current(m: Machine) -> None:
    """4F03h (VBE12 6.5) for t_vbe: BX = the standard number in a standard mode, the VESA number in a
    VESA mode however it was set (4F02h, 4F02h with bit 15, AH=00h with its own number), never the
    memory clear bit; AX = 014Fh and BX kept when 0040:0049h holds a mode this ROM does not set;
    every other register kept and the video state unchanged. The direct colour mode is 117h, with 1 MB
    111h (117h needs 2 MB, issue #331)."""
    direct = 0x0111 if Machine.vram == 1 else 0x0117
    for set_ax, set_bx, want in ((0x0003, 0, 0x0003), (0x0013, 0, 0x0013), (0x0083, 0, 0x0003), (0x4F02, 0x0012, 0x0012),
                                 (0x4F02, 0x8003, 0x0003), (0x4F02, 0x0101, 0x0101),
                                 (0x4F02, 0x8101, 0x0101), (0x00C0, 0, 0x0101), (0x4F02, 0x0108, 0x0108), (0x4F02, direct, direct)):
        m.int10(set_ax, bx=set_bx)
        before = vga_state(m)
        r = m.int10(0x4F03, bx=0xAAAA, cx=0x1234, dx=0x5678)
        check((r['ax'], r['bx'], r['cx'], r['dx']) == (0x004F, want, 0x1234, 0x5678),
              'VBE12 6.5: 4F03h after AX=%04X BX=%04X: AX %04X BX %04X, expected BX %04X' % (set_ax, set_bx, r['ax'], r['bx'], want))
        check(vga_state(m) == before, '4F03h changed the video state after AX=%04X BX=%04X' % (set_ax, set_bx))
    m.int10(0x0003)
    mode = bda(m, 0x49)
    m.mu.mem_write(0x449, b'\x0A')          # 0Ah: a mode this ROM does not set (PCjr, RBIL)
    r = m.int10(0x4F03, bx=0xAAAA)
    m.mu.mem_write(0x449, bytes([mode]))
    check((r['ax'], r['bx']) == (0x014F, 0xAAAA), 'VBE-2: 4F03h with mode 0Ah in 0040:0049h: AX %04X BX %04X' % (r['ax'], r['bx']))


def _vbe_line_start(m: Machine) -> None:
    """4F06h and 4F07h in 101h for t_vbe, what vbe_line_start_check does not cover: the keys and
    the CRTC index come back as found (CONV-8, CONV-9, VBE-5), every register the function does not
    name is kept, a 4F07h get reads the old start bits (CR31 bits 5-4, CR51 bits 1-0) when CR69 is
    0 and a set clears them, line 3000 is set with any memory (VBE-65, issue #278), and CR43 bit 2 counts as offset bit 8 while CR51 bits 5-4 are 0 (T32/64 CR13, CR31, CR51,
    CR69); offset 0, which a program may write, makes both refuse."""
    m.int10(0x4F02, bx=0x0101)
    cr = m.r['crtc']
    m.r['crtc'][0x38] = m.r['crtc'][0x39] = 0
    m.r['ci'] = 0x11
    keys = s3_keys(m)
    for ax, bx, cx, dx in ((0x4F06, 0x0000, 1024, 0x5678), (0x4F06, 0x0001, 0, 0), (0x4F07, 0x0000, 8, 100), (0x4F07, 0x0001, 0, 0)):
        r = m.int10(ax, bx=bx, cx=cx, dx=dx, si=0x1111, di=0x2222, bp=0x3333)
        check(s3_keys(m) == keys, 'VBE-5: %04Xh BX=%04X: locks and indexes %s, expected %s' % (ax, bx, s3_keys(m), keys))
        check((r['bp'], r['es']) == (0x3333, 0), '%04Xh BX=%04X changed BP or ES' % (ax, bx))
        if ax == 0x4F07 and bx == 0:
            check((r['bx'], r['cx'], r['dx']) == (0, 8, 100), '4F07h set changed BX, CX or DX')
    m.int10(0x4F06, bx=0x0000, cx=640)
    # VBE-65 (issue #278): line 3000, offset 1,920,000, past 1 MB but inside the 20 bits, is set
    r = m.int10(0x4F07, bx=0x0000, cx=0, dx=3000)
    g = m.int10(0x4F07, bx=0x0001, cx=0xEEEE, dx=0xEEEE)
    got = (r['ax'], cr.get(0x0C, 0), cr.get(0x0D, 0), cr.get(0x69, 0) & 0x0F, g['cx'], g['dx'])
    check(got == (0x004F, 0x53, 0x00, 0x7, 0, 3000),
          'VBE-65: 4F07h (0, 3000) with %d MB: AX %04X CR0C %02X CR0D %02X CR69 bits 3-0 %X, get (%d, %d); '
          'expected 004F 53 00 7, (0, 3000)' % ((Machine.vram,) + got))
    cr[0x0C], cr[0x0D], cr[0x69] = 0x00, 0x10, 0
    cr[0x31] = (cr.get(0x31, 0) & ~0x30) | 0x10
    cr[0x51] = (cr.get(0x51, 0) & ~0x03) | 0x01
    want = ((1 << 18 | 1 << 16 | 0x10) * 4) // 640, ((1 << 18 | 1 << 16 | 0x10) * 4) % 640
    r = m.int10(0x4F07, bx=0x0001)
    check((r['dx'], r['cx']) == want, '4F07h get with CR69 = 0, CR31 bits 5-4 = 1, CR51 bits 1-0 = 1: (%d, %d), expected %s' % (r['dx'], r['cx'], want))
    m.int10(0x4F07, bx=0x0000, cx=0, dx=1)
    start = cr.get(0x0D, 0) | cr.get(0x0C, 0) << 8 | (cr.get(0x69, 0) & 0x0F) << 16
    check(start == 640 // 4 and not cr[0x31] & 0x30 and not cr[0x51] & 0x03,
          '4F07h set over the old start bits: start %05X, CR31 %02X, CR51 %02X; expected 000A0h with the old bits 0' % (start, cr[0x31], cr[0x51]))
    cr[0x13], cr[0x43] = 0x10, cr.get(0x43, 0) | 0x04
    cr[0x51] = cr.get(0x51, 0) & ~0x30
    r = m.int10(0x4F06, bx=0x0001)
    check(r['bx'] == 0x110 * 8, '4F06h get with CR13 = 10h, CR43 bit 2 = 1: BX %d, expected %d' % (r['bx'], 0x110 * 8))
    cr[0x13], cr[0x43] = 0, cr[0x43] & ~0x04
    before = vga_state(m)
    for ax, bx in ((0x4F06, 0x0001), (0x4F07, 0x0001), (0x4F07, 0x0000)):
        r = m.int10(ax, bx=bx, cx=0, dx=0)
        check(r['ax'] == 0x014F and vga_state(m) == before, '%04Xh BX=%04X with offset 0: AX %04X' % (ax, bx, r['ax']))
    m.int10(0x0003)


def _vbe_dac(m: Machine) -> None:
    """4F08h for t_vbe (VBE12 6.10): the Trio64's DAC is 6 bits wide (T32/64 8), so a set of any
    width and a get give BH = 6 with AX = 004Fh, in a standard, an 8-bit and a direct colour mode
    (VBE 2.0's AH = 03h there is past VBE 1.2): BH = 7 and 8 (VBE-80 must), BH = 0 to 5 (VBE-80
    should, a project design choice; issue #514); BL above 01h is 014Fh with BH kept (VBE-2); every
    other register comes back as given and nothing in the video state changes."""
    sets = [(bh << 8, 0x0600) for bh in (8, 7, 6, 5, 4, 0)]
    for ax, bx in ((0x0003, 0), (0x4F02, 0x0101), (0x4F02, 0x010E)):
        m.int10(ax, bx=bx)
        mode = bx or ax
        before = vga_state(m)
        for bx, want in sets + [(0x0001, 0x0601), (0xFF01, 0x0601), (0x0802, None), (0x0880, None), (0x08FF, None)]:
            r = int10x(m, 0x4F08, bx=bx, cx=0x1234, dx=0x5678, si=0x1111, di=0x2222, bp=0x3333)
            ax = 0x014F if want is None else 0x004F
            want = bx if want is None else want
            check((r['ax'], r['bx']) == (ax, want), '4F08h BX=%04X in mode %03Xh: AX %04X BX %04X, expected %04X %04X'
                  % (bx, mode, r['ax'], r['bx'], ax, want))
            check((r['cx'], r['dx'], r['si'], r['di'], r['bp'], r['es']) == (0x1234, 0x5678, 0x1111, 0x2222, 0x3333, 0),
                  '4F08h BX=%04X in mode %03Xh changed a register it does not name' % (bx, mode))
        check(vga_state(m) == before, '4F08h changed the video state in mode %03Xh' % mode)
    m.int10(0x0003)


def t_vbe(c: Ctx) -> str:
    """VBE 1.2 as milestone 4 needs it (spec C; cleanroom/milestone-calls.md, Chris's 3D Benchmark at
    640x480), one check per rule: VBE-1/3 status and the unsupported functions (4F09h,
    4F4Fh: AL not 4Fh, nothing changed); VBE-10 the list (VBE12_MODES); VBE-20 to VBE-27 the 4F00h
    block; VBE-30 to VBE-37 the 4F01h blocks of 101h and 100h (settable since the owner's decision of
    24 November 2026), the refused numbers (106h, 118h-11Bh and malformed ones);
    VBE-41 refused 4F02h numbers change nothing; 4F02h of a standard VGA mode is AH=00h (VBE12 4,
    _vbe_std, issue #223); VBE-43 the clear of all memory and the bit 15 keep;
    VBE-44 and MODE-124 to MODE-136 the registers after 4F02h 101h; VBE-45 the BIOS data, AH=0Fh =
    40h and AH=00h AL=40h; VBE-47 the same result after another mode; VBE-50 to VBE-57 4F05h and
    the window function; 4F03h in standard and VESA modes (VBE12 6.5); 4F06h and 4F07h (_vbe_line_start,
    VBE12 6.8, 6.9); 4F08h, a 6-bit DAC (_vbe_dac, VBE12 6.10). The timing (MODE-104, MODE-119)
    is the model's frame(): 59.66 Hz."""
    mb = Machine.vram
    blocks = mb * 16
    m = c.machine()
    m.int10(0x0003)
    _vbe_4f00(m, blocks)
    winfunc = _vbe_4f01(m, mb)
    _vbe_refused(m, winfunc)
    _vbe_set_101(c, m)
    _vbe_banks(m, winfunc, blocks)
    # VBE-43: bit 15 keeps memory, AH=0Fh bit 7; VBE-45: AH=00h AL=40h / C0h the same mode
    m.int10(0x4F05, bx=0, dx=blocks - 1)                # marks in the last bank and in bank 0
    m.mu.mem_write(0xAFFF0, b'\x66' * 16)
    m.int10(0x4F05, bx=0, dx=0)
    m.mu.mem_write(0xA0000, b'\x77' * 16)
    m.sync()
    snap = m.snapshot()
    r = m.int10(0x4F02, bx=0x8101)
    m.sync()
    check(r['ax'] == 0x004F and m.vram[:16] == b'\x77' * 16 and m.vram[-16:] == b'\x66' * 16, 'VBE-43: 4F02h 8101h did not keep memory')
    check(bda(m, 0x87) & 0x80 and m.int10(0x0F00)['ax'] == 0x50C0, 'VBE-43/45: 0087h bit 7 / AH=0Fh AL=C0h after 8101h')
    m.int10(0x00C0)
    m.sync()
    check(m.vram[-16:] == b'\x66' * 16 and bda(m, 0x49) == 0x40 and m.snapshot() == snap, 'VBE-45: AH=00h AL=C0h is not 101h keeping memory')
    m.int10(0x0040)
    m.sync()
    check(not any(m.vram[-16:]) and m.snapshot() == snap and bda(m, 0x87) & 0x80 == 0, 'VBE-45: AH=00h AL=40h is not 101h with the clear')
    # VBE-47: the same state from mode 13h, from 03h, from 101h
    states = []
    for prev in (0x0013, 0x0003, None):
        if prev:
            m.int10(prev)
        m.int10(0x4F02, bx=0x0101)
        states.append((m.snapshot(), {k: v for k, v in m.r['crtc'].items() if k >= 0x30 and k not in (0x38, 0x39)},
                       dict(m.r['seq']), m.mem(0x449, 0x40)))
    check(states[0] == states[1] == states[2], 'VBE-47: 4F02h 101h depends on the mode before')
    _vbe_std(m)
    _vbe_current(m)
    _vbe_line_start(m)
    _vbe_dac(m)
    return '4F00h, 4F01h 100h/101h, 4F02h 101h, 4F03h, 4F05h and the window function, 4F06h, 4F07h, 4F08h, %d banks' % blocks


# The horizontal values of spec B's "Later milestones" table (MODE-109 to MODE-114, MODE-112 and
# MODE-113 (all modes), issue #90), in character clocks: HT, active, sync start, sync end, blank width.
# 116h and 117h reach MODE-113's limits: the blank 64 for 78, the sync 32 for DMT's 34.
VBE12_HPULSE = {
    0x100: (100, 80, 82, 94, 18), 0x101: (100, 80, 82, 94, 18), 0x103: (132, 100, 105, 121, 30),
    0x105: (168, 128, 131, 148, 38), 0x107: (211, 160, 166, 180, 49),
    0x110: (200, 160, 164, 188, 38), 0x111: (200, 160, 164, 188, 38), 0x112: (100, 80, 82, 94, 18),
    0x113: (264, 200, 210, 242, 62), 0x114: (264, 200, 210, 242, 62), 0x115: (132, 100, 105, 121, 30),
    0x116: (336, 256, 262, 294, 64), 0x117: (336, 256, 262, 294, 64),
}


def vbe12_info(mode: int, mb: int) -> tuple[int | None, ...]:
    """The 40 bytes 00h-27h of mode's ModeInfoBlock with mb MB, as VBE12_MODES and VBE12 6.3 give
    them (the text modes after VBE 2.0's examples of text modes: window B800h of 32 KB with D0 = 0,
    no window function, one plane of 4 bits, the pages counted in the 32 KB of B800h); the window
    function pointer, which only the ROM knows, is None in a graphics mode."""
    x, y, model, bpp, timing, cell = VBE12_MODES[mode]
    text, planar = model == 0, model == 3
    if text:
        pitch = 2 * x
        page = -(-pitch * y // 256) * 256
        fits, pages = True, min(8, 0x8000 // page) - 1
    else:
        pitch = x // 8 if planar else x * {4: 1, 8: 1, 15: 2, 16: 2, 32: 4}[bpp]
        need = pitch * y * (4 if planar else 1)
        fits = need <= mb << 20
        pages = min(255, (mb << 20) // need - 1) if fits else 0
    # D2 (BIOS output, VBE-31): every mode but 104h (vga/gfx/vesa.inc, issue #74; 104h is issue #75)
    attr = 0x02 | 0x08 | (0x01 if fits else 0) | (0x04 if mode != 0x104 else 0) | (0 if text else 0x10)
    win = (0x06, 0, 32, 32, 0xB800, 0, 0, 0) if text else (0x07, 0, 64, 64, 0xA000, 0, None, None)
    masks = VBE12_MASKS[bpp] if model == 6 else (0,) * 8
    return (attr,) + win + (pitch, x, y, 8, cell, 4 if planar else 1, bpp, 1, model, 0, pages, 1) + masks + (0,)


def hpulse(start: int, field: int, mask: int) -> int:
    """The width of a horizontal pulse in character clocks: it ends at the first character clock
    after its start whose low bits (mask 3Fh for the blank, 1Fh for the sync) equal field, so a field
    equal to the start's low bits gives the full 64 or 32 (MODE-113 (all modes))."""
    return ((field - start - 1) & mask) + 1


def vbe_text_clock(m: Machine, mhz: float) -> tuple[bool, str]:
    """A VESA text mode's pixel clock mhz (measured) is 40 MHz or below and CR31 bit 6 and CR3A bit 5
    (high speed text font fetch and writing) are 0 (T64-CLK-2, spec C open question 18; issue #98:
    41.5 MHz with bit 6 locked up the DSP-3364P; issue #232): (passed, message) for chk."""
    cr31, cr3a = m.r['crtc'].get(0x31, 0), m.r['crtc'].get(0x3A, 0)
    return (0 < mhz <= 40.0 * 1.001 and not cr31 & 0x40 and not cr3a & 0x20,
            'text at %.2f MHz, CR31 %02X, CR3A %02X: expected 40 MHz or below with CR31 bit 6 and CR3A bit 5 '
            'at 0 (T64-CLK-2, issues #98, #232)' % (mhz, cr31, cr3a))


def vbe_bank_aliases(m: Machine, banks: int) -> list[int]:
    """The banks of the current VESA graphics mode that do not hold their own memory: through 4F05h,
    a CPU byte write of a tag at A000:0000h in every bank, then a CPU read of each, which puts 00h
    back (as VALIDATE's planar pages test, issue #99; in a planar mode the write reaches all four
    planes and the read gives plane 0)."""
    mu = m.mu
    # mov ax,0A000h / mov es,ax / mov [es:0],bl / hlt; the read: mov bl,[es:0] / mov [es:0],bh
    write = bytes.fromhex('b800a08ec026881e0000f4')
    read = bytes.fromhex('b800a08ec0268a1e000026883e0000f4')

    def run(code: bytes, bx: int) -> int:
        mu.mem_write(0x7D80, code)
        mu.reg_write(UC_X86_REG_BX, bx)
        mu.reg_write(UC_X86_REG_CS, 0)
        mu.reg_write(UC_X86_REG_EFLAGS, 0x202)
        mu.emu_start(0x7D80, 0x7D80 + len(code) - 1, count=100)
        return mu.reg_read(UC_X86_REG_BX) & 0xFF
    for bank in range(banks):
        m.int10(0x4F05, bx=0, dx=bank)
        run(write, 0x80 | bank)
    bad = []
    for bank in range(banks):
        m.int10(0x4F05, bx=0, dx=bank)
        if run(read, 0) != 0x80 | bank:
            bad.append(bank)
    return bad


def vbe_line_start_check(m: Machine, mode: int, mb: int, chk: Callable[[object, str], None]) -> None:
    """4F06h and 4F07h (VBE12 6.8, 6.9) in VESA mode `mode` with mb MB, for vbe_mode_check. In a text
    mode both refuse (VBE-6, project choice). In a graphics mode: the get after the mode set gives
    4F01h's BytesPerScanLine, the screen width and the lines of the memory (of a plane in a planar
    mode); a set of 2 x width + 1 pixels takes the next offset (CR13, CR51 bits 5-4; 8 bytes a unit,
    2 in a planar mode) or, past 10 bits or past the memory for YResolution lines, refuses (VBE-62);
    the largest offset is set only when its lines fit, with DX >= YResolution; BL = 02h refuses; a
    width below the screen gives the screen's line (VBE-61, issue #390). The fit check in 102h uses
    one window; see bios.vbe.planar_output for the 102h pitch and 0040:004Ah checks. 4F07h at pixel
    13 of line 3: CR0D, CR0C and CR69 bits 3-0 hold the start
    in 4-byte units (bytes of a plane in a planar mode), the old fields are cleared, the get gives the
    pixel at or before 13; a start inside the 20 bits is set and read back, past the memory too (the
    last line inside them and the first line past the memory; VBE-65, issue #278), while the first line above them, DX = FFFFh and BX = 0080h refuse. Then the mode's own line
    and start come back; where a wider line fits, 4F02h sets the default line again."""
    x, y, model, bpp, _, _ = VBE12_MODES[mode]
    if model == 0:
        before = vga_state(m)
        for ax, bx in ((0x4F06, 0x0001), (0x4F07, 0x0001), (0x4F07, 0x0000)):
            chk(m.int10(ax, bx=bx, cx=x * 8)['ax'] == 0x014F, '%04Xh BX=%04X not refused in a text mode (VBE-6)' % (ax, bx))
        chk(vga_state(m) == before, '4F06h/4F07h changed a text mode')
        return
    planar = model == 3
    bits = 1 if planar else {8: 8, 15: 16, 16: 16, 32: 32}[bpp]   # the bits of a pixel in one plane
    unit, start_unit = (2, 1) if planar else (8, 4)
    plane = (mb << 20) // (4 if planar else 1)
    cr = m.r['crtc']

    def line_get() -> tuple[int, int, int, int]:
        r = m.int10(0x4F06, bx=0x0001, cx=0xEEEE, dx=0xEEEE)
        return r['ax'], r['bx'], r['cx'], r['dx']

    def want(nbytes: int) -> tuple[int, int, int, int]:
        return 0x004F, nbytes, nbytes * 8 // bits, min(0xFFFF, plane // nbytes)

    pitch = x * bits // 8
    chk(line_get() == want(pitch), '4F06h get %s, expected %s' % (line_get(), want(pitch)))
    def fits(units: int) -> bool:
        # VBE-62: the 10-bit offset, and YResolution lines of it in the memory (of a plane)
        limit = 65536 if mode == 0x102 else plane   # single window for BIOS output (#498)
        return units <= 0x3FF and units * unit * y <= limit

    units = -(-(2 * x + 1) * bits // (8 * unit))
    r = m.int10(0x4F06, bx=0x0000, cx=2 * x + 1)
    if not fits(units):
        chk(r['ax'] == 0x014F and line_get() == want(pitch), '4F06h set %d pixels (offset %d) not refused' % (2 * x + 1, units))
    else:
        wide = units * unit
        got = (r['ax'], r['bx'], r['cx'], r['dx'])
        reg = cr.get(0x13, 0) | (cr.get(0x51, 0) >> 4 & 3) << 8
        chk(got == want(wide) and line_get() == want(wide) and reg == units and not cr.get(0x43, 0) & 4,
            '4F06h set %d pixels: %s, offset %d, expected %s, offset %d' % (2 * x + 1, got, reg, want(wide), units))
        pitch = wide
    before = vga_state(m)
    top = 0x3FF * unit * 8 // bits                  # the pixels of the largest offset
    for bx, cx in ((0x0002, 2 * x), (0x0000, 0xFFFF)) + (((0x0000, top),) if not fits(0x3FF) else ()):
        r = m.int10(0x4F06, bx=bx, cx=cx)
        chk(r['ax'] == 0x014F and vga_state(m) == before, '4F06h BX=%04X CX=%d not refused, or the state changed' % (bx, cx))
    if fits(0x3FF):
        r = m.int10(0x4F06, bx=0x0000, cx=top)
        chk((r['ax'], r['bx']) == (0x004F, 0x3FF * unit) and r['dx'] >= y,
            '4F06h set %d pixels with %d MB: AX %04X BX %d DX %d, expected 004F %d, DX >= %d (VBE-62)'
            % (top, mb, r['ax'], r['bx'], r['dx'], 0x3FF * unit, y))
    # VBE-61 (issue #390): a CX below the screen width gets the screen's own line
    pitch = -(-x * bits // (8 * unit)) * unit
    r = m.int10(0x4F06, bx=0x0000, cx=x - 1)
    got = (r['ax'], r['bx'], r['cx'], r['dx'])
    chk(got == want(pitch) and line_get() == want(pitch),
        '4F06h set %d pixels (below the width, VBE-61): %s, expected %s' % (x - 1, got, want(pitch)))
    nbytes = 3 * pitch + 13 * bits // 8
    addr = nbytes // start_unit
    r = m.int10(0x4F07, bx=0x0000, cx=13, dx=3)
    reg = cr.get(0x0D, 0) | cr.get(0x0C, 0) << 8 | (cr.get(0x69, 0) & 0x0F) << 16
    chk(r['ax'] == 0x004F and reg == addr and not cr.get(0x31, 0) & 0x30 and not cr.get(0x51, 0) & 0x03,
        '4F07h (13, 3): AX %04X, start %05X, expected %05X; CR31 %02X CR51 %02X' % (r['ax'], reg, addr, cr.get(0x31, 0), cr.get(0x51, 0)))
    g = m.int10(0x4F07, bx=0xFF01, cx=0xEEEE, dx=0xEEEE)
    pix = (addr * start_unit - 3 * pitch) * 8 // bits
    chk((g['ax'], g['bx'], g['cx'], g['dx']) == (0x004F, 0x0001, pix, 3),
        '4F07h get %04X %04X %d %d, expected BX 0001h, pixel %d, line 3' % (g['ax'], g['bx'], g['cx'], g['dx'], pix))
    # VBE-65 (issue #278): a start inside the 20-bit register is set, past the memory too; the first
    # line whose start is above FFFFFh is refused
    top = 0xFFFFF * start_unit // pitch
    for dx in (top, -(-plane // pitch)):
        if dx * pitch // start_unit > 0xFFFFF:
            continue
        r = m.int10(0x4F07, bx=0x0000, cx=0, dx=dx)
        g = m.int10(0x4F07, bx=0x0001, cx=0xEEEE, dx=0xEEEE)
        reg = cr.get(0x0D, 0) | cr.get(0x0C, 0) << 8 | (cr.get(0x69, 0) & 0x0F) << 16
        chk(r['ax'] == 0x004F and (g['ax'], g['cx'], g['dx']) == (0x004F, 0, dx) and reg == dx * pitch // start_unit,
            '4F07h (0, %d) with %d MB (VBE-65): AX %04X, start %05X, get %04X (%d, %d)' % (dx, mb, r['ax'], reg, g['ax'], g['cx'], g['dx']))
    m.int10(0x4F07, bx=0x0000, cx=13, dx=3)
    before = vga_state(m)
    for bx, dx in ((0x0000, -(-(0x100000 * start_unit) // pitch)), (0x0000, 0xFFFF), (0x0080, 0), (0x0100, 0), (0x0002, 0)):
        r = m.int10(0x4F07, bx=bx, cx=0, dx=dx)
        chk(r['ax'] == 0x014F and vga_state(m) == before, '4F07h BX=%04X DX=%d not refused, or the state changed' % (bx, dx))
    m.int10(0x4F06, bx=0x0000, cx=x)
    m.int10(0x4F07, bx=0x0000, cx=0, dx=0)
    chk(line_get() == want(x * bits // 8) and not any(cr.get(i, 0) for i in (0x0C, 0x0D, 0x69)),
        '4F06h/4F07h back to the mode\'s own line and start 0')
    if fits(units):
        m.int10(0x4F06, bx=0x0000, cx=2 * x)
        m.int10(0x4F02, bx=mode)
        chk(line_get() == want(x * bits // 8), '4F02h after 4F06h: the line not back to the default')


def vga_fresh(m: Machine) -> dict[str, int]:
    """The state MODE-144 asks back after a VESA mode: the VGA registers, CR30 and up, the sequencer;
    not CR3B (no effect with CR34 bit 4 = 0, MODE-147) and not SR12/SR13 (a VGA mode never writes
    them: MISC picks the chip's own clock, MODE-145), as app.chris_3d_benchmark."""
    st = {REGNAMES[i]: v for i, v in enumerate(m.snapshot())}
    st.update({'CR%02X' % k: v for k, v in m.r['crtc'].items() if k >= 0x30 and k != 0x3B})
    st.update({'SR%02X' % k: v for k, v in m.r['seq'].items() if k not in (0x12, 0x13)})
    return {k: v for k, v in st.items() if v or k in REGNAMES}


def vbe_mode_check(m: Machine, mode: int, mb: int, fresh: dict[str, int], err: list[str]) -> None:
    """The checks of t_vbe_modes for one mode on machine m (in mode 03h), problems appended to err."""
    def chk(cond: object, msg: str) -> None:
        if not cond:
            err.append('%d MB: %s' % (mb, msg))
    x, y, model, bpp, (mhz, htot, vtot, hpol, vpol), cell = VBE12_MODES[mode]
    text, planar = model == 0, model == 3
    want = vbe12_info(mode, mb)
    m.mu.mem_write(0x9000, b'\xEE' * 0x100)
    r = m.int10(0x4F01, cx=mode, es=0x0900, di=0)
    blk = m.mem(0x9000, 0x100)
    got = struct.unpack_from('<HBBHHHHHHHHHBBBBBBBBB8BB', blk, 0)
    chk(r['ax'] == 0x004F, '4F01h AX %04X' % r['ax'])
    exp = list(want)
    if exp[7] is None:                      # the window function: a ROM address in C000h, not 0
        chk(got[8] == 0xC000 and got[7], 'WinFuncPtr %04X:%04X' % (got[8], got[7]))
        exp[7], exp[8] = got[7], got[8]
    chk(tuple(got) == tuple(exp), '4F01h block %s, expected %s' % (got, tuple(exp)))
    chk(blk[0x28:] == bytes(0xD8), '4F01h bytes 28h-FFh not 00h')
    assert want[0] is not None                      # the attributes
    fits = want[0] & 1
    before = vga_state(m)
    if not fits:
        r = m.int10(0x4F02, bx=mode)
        chk(r['ax'] == 0x014F and vga_state(m) == before, '4F02h of a mode too large: AX %04X or the state changed' % r['ax'])
        return
    m.vram[:] = b'\x5A' * len(m.vram)
    m.mu.mem_write(0xB8000, b'\x5A' * 0x8000)
    r = m.int10(0x4F02, bx=mode)
    chk(r['ax'] == 0x004F, '4F02h AX %04X' % r['ax'])
    m.sync()
    if text:
        chk(m.mem(0xB8000, 0x8000) == b'\x20\x07' * 0x4000, 'the text buffer not cleared to 0720h')
    else:
        chk(not any(m.vram), 'video memory not cleared (VBE-43)')
    hz, pix, _, lines = m.frame(x * 8 if text else x)
    rate = mhz * 1e6 / (htot * vtot)
    chk(hz and abs(hz - rate) <= rate * 0.005 and pix == htot and lines == vtot,
        'timing %.2f Hz %s x %s, expected %.2f Hz %d x %d' % (hz or 0, pix, lines, rate, htot, vtot))
    if text:
        chk(*vbe_text_clock(m, (hz or 0) * (pix or 0) * (lines or 0) / 1e6))
    misc = m.r['misc']
    chk(((misc >> 6) & 1, misc >> 7) == (hpol == '-', vpol == '-'), 'MISC %02X: sync polarities, expected H%s V%s' % (misc, hpol, vpol))
    cr = m.r['crtc']
    ht = cr.get(0, 0) + ((cr.get(0x5D, 0) & 1) << 8) + 5
    ha = cr.get(2, 0) + ((cr.get(0x5D, 0) >> 2 & 1) << 8)
    hss = cr.get(4, 0) + ((cr.get(0x5D, 0) >> 4 & 1) << 8)
    ebl = (cr.get(3, 0) & 0x1F) | (cr.get(5, 0) & 0x80) >> 2
    blank, sync = hpulse(ha, ebl, 0x3F), hpulse(hss, cr.get(5, 0) & 0x1F, 0x1F)
    chk(ebl != (ht - 1) & 0x3F and ha + blank <= ht - 2 and not cr.get(0x5D, 0) & 0x28,
        'horizontal blank %d (end %02Xh, HT %d) or sync %d, CR5D %02X' % (blank, ebl, ht, sync, cr.get(0x5D, 0)))
    # the vertical blank ends at VT - 2, not VT - 1 (issue #152: on the DSP-3364P a blank end of VT - 1
    # was not met and blanking ran on into the next frame, a black band at the top)
    vt = (cr.get(6, 0) + ((cr.get(7, 0) & 1) << 8) + ((cr.get(7, 0) >> 5 & 1) << 9)
          + ((cr.get(0x5E, 0) & 1) << 10) + 2)
    chk(cr.get(0x16, 0) == (vt - 2) & 0xFF, 'vertical blank end CR16 %02Xh, expected VT - 2 = %02Xh (VT %d, issue #152)'
        % (cr.get(0x16, 0), (vt - 2) & 0xFF, vt))
    # the FIFO fetch start CR3B (CR34 bit 4 on): CR00 - 5 (MODE-134), but at least 4 character clocks
    # past the blank start (issue #165: in 10Fh CR00 - 5 = CR02 showed the first FIFO's worth of each
    # line again and again on the cards)
    if cr.get(0x34, 0) & 0x10:
        fetch = cr.get(0x3B, 0) + ((cr.get(0x5D, 0) >> 6 & 1) << 8)
        chk(fetch == max(ht - 10, ha + 4), 'FIFO fetch start CR3B %d, expected max(CR00 - 5, CR02 + 4) = %d '
            '(HT %d, blank start %d, MODE-134, issue #165)' % (fetch, max(ht - 10, ha + 4), ht, ha))
    if mode in VBE12_HPULSE:
        got = (ht, ha, hss, hss + sync, blank)
        chk(got == VBE12_HPULSE[mode], 'HT, active, sync start-end, blank %s, expected %s (MODE-113, issue #90)'
            % (got, VBE12_HPULSE[mode]))
    f = m.int10(0x0F00)
    num = f['ax'] & 0x7F
    chk(f['ax'] >> 8 == (x if text else x // 8) and bda(m, 0x4A, 2) == f['ax'] >> 8, 'AH=0Fh columns %d' % (f['ax'] >> 8))
    chk(bda(m, 0x84) == (y if text else y // cell) - 1 and bda(m, 0x85, 2) == cell, 'rows - 1 %d, cell %d' % (bda(m, 0x84), bda(m, 0x85, 2)))
    chk(num == {0x101: 0x40, 0x102: 0x6A}.get(mode, num) and num > 0x13, 'AH=0Fh mode %02Xh' % num)
    r = m.int10(0x4F03, bx=0)
    chk((r['ax'], r['bx']) == (0x004F, mode), '4F03h AX %04X BX %04X (VBE12 6.5)' % (r['ax'], r['bx']))
    snap = (m.snapshot(), dict(m.r['crtc']), dict(m.r['seq']), m.mem(0x449, 0x40))
    m.int10(num)
    chk((m.snapshot(), dict(m.r['crtc']), dict(m.r['seq']), m.mem(0x449, 0x40)) == snap,
        'AH=00h %02Xh is not the state 4F02h %03Xh gave' % (num, mode))
    # 4F05h (VBE-50 to VBE-55): a bank is 64 KB of the window; 4 CR6A pages in a planar mode
    banks = (mb * 16) // (4 if planar else 1)
    if text:
        chk(m.int10(0x4F05, bx=0, dx=0)['ax'] == 0x014F, '4F05h not refused in a text mode (VBE-57)')
    else:
        for bank in range(banks):
            r = m.int10(0x4F05, bx=0, dx=bank)
            g = m.int10(0x4F05, bx=0x0100, dx=0xFFFF)
            page = bank * (4 if planar else 1)
            if r['ax'] != 0x004F or g['dx'] != bank or m.r['crtc'].get(0x6A, 0) & 0x3F != page:
                chk(False, '4F05h bank %d: AX %04X, get %X, CR6A %02X' % (bank, r['ax'], g['dx'], m.r['crtc'].get(0x6A, 0)))
                break
        chk(m.int10(0x4F05, bx=0, dx=banks)['ax'] == 0x014F, '4F05h bank %d (one past the memory) not refused' % banks)
        aliased = vbe_bank_aliases(m, banks)
        chk(not aliased, '4F05h banks %s do not reach their own memory (issue #99)' % ' '.join(map(str, aliased[:8])))
        m.int10(0x4F05, bx=0, dx=0)
    vbe_line_start_check(m, mode, mb, chk)
    # the BIOS output: the text calls in the text modes, 102h and the packed and direct colour modes
    # (D2 = 1, vga/gfx/vesa.inc), nothing in 104h (D2 = 0)
    m.int10(0x0200, dx=0)
    m.int10(0x0E41, bx=0x000F)
    m.sync()
    if text:
        chk(m.mem(0xB8000, 2) == b'A\x07', 'AH=0Eh did not write at B800:0000 (%r)' % m.mem(0xB8000, 2))
        m.int10(0x0200, dx=(y - 1) << 8 | (x - 1))
        m.int10(0x0942, bx=0x001E, cx=1)
        at = 0xB8000 + ((y - 1) * x + x - 1) * 2
        chk(m.mem(at, 2) == b'B\x1E', 'AH=09h at the last cell (%d, %d) not at B800:%04X' % (y - 1, x - 1, at - 0xB8000))
    elif mode == 0x102 or mode in TTY_MODES:            # issues #74, #77 for the packed and direct ones
        chk(any(m.vram), 'AH=0Eh drew nothing (D2 = 1)')
        m.int10(0x0C0F, cx=x - 1, dx=y - 1)
        chk(m.int10(0x0D00, cx=x - 1, dx=y - 1)['ax'] & 0xFF == 0x0F, 'AH=0Ch/0Dh at the last pixel (D2 = 1)')
    else:
        chk(not any(m.vram), 'AH=0Eh drew in a mode with D2 = 0')
    m.int10(0x0003)
    now = vga_fresh(m)
    chk(now == fresh, 'mode 03h after it is not a fresh mode 03h (MODE-144): %s' % ', '.join(
        '%s %s (%s)' % (k, now[k], fresh.get(k)) for k in sorted(now) if now[k] != fresh.get(k))[:200])


def t_planar_output(c: Ctx) -> str:
    """VBE-31, VBE-61 and VBE-62 (#498): all 600 lines of 102h must fit one 64 KB
    window per plane. Check the bytes directly so a wrapped read cannot hide a wrapped write."""
    m = c.machine()
    check(m.int10(0x4F02, bx=0x102)['ax'] == 0x004F, '4F02h 102h refused')
    # 108 x 600 = 64800. A request for 865 pixels rounds up to 110 bytes (66000).
    lines = len(m.vram) // 4 // 108    # DX still counts all of one plane (VBE-60)
    for width in (863, 864):
        r = m.int10(0x4F06, cx=width)
        check((r['ax'], r['bx'], r['cx'], r['dx']) == (0x004F, 108, 864, lines) and bda(m, 0x4A, 2) == 108,
              '102h: 4F06h %d did not set 108 bytes per line' % width)
    before = vga_state(m)
    for width in (1024, 865, 2048):
        r = m.int10(0x4F06, cx=width)
        check(r['ax'] == 0x014F and vga_state(m) == before, '102h: 4F06h %d accepted or state changed' % width)
        g = m.int10(0x4F06, bx=1)
        check((g['ax'], g['bx'], g['cx']) == (0x004F, 108, 864), '102h: pitch changed after %d' % width)

    # Last visible pixel, bit 0 of byte 99. The same column on the first line keeps colour 3.
    m.int10(0x0C03, cx=799, dx=0)
    m.int10(0x0C0C, cx=799, dx=599)
    for y, colour in ((0, 3), (599, 12)):
        a = 4 * (108 * y + 99)
        got = sum((m.vram[a + p] & 1) << p for p in range(4))
        check(got == colour, '102h: pixel (799,%d) colour %d, expected %d' % (y, got, colour))
    # DBh fills all 16 scan lines of a cell. Check the last full row and the first separately.
    for row, colour in ((0, 3), (36, 5)):
        m.int10(0x0200, dx=row << 8)
        m.int10(0x09DB, bx=colour, cx=1)
    for row, planes in ((0, b'\xff\xff\0\0'), (36, b'\xff\0\xff\0')):
        for y in range(row * 16, (row + 1) * 16):
            a = 4 * 108 * y
            check(m.vram[a:a + 4] == planes, '102h: wrong glyph planes on scan line %d' % y)
    # Exercise gfx_cell's word read independently of the 4F06h limit. Simulate a program
    # writing a 256-byte pitch to the BDA. Row 1 still fits in bank 0 and must leave row 0 alone.
    m.mu.mem_write(0x44A, struct.pack('<H', 256))
    m.int10(0x0200, dx=0x0100)
    m.int10(0x09DB, bx=15, cx=1)
    a = 4 * 16 * 256
    check(m.vram[:4] == b'\xff\xff\0\0' and m.vram[a:a + 4] == b'\xff' * 4,
          '102h: AH=09h did not use the full word at 0040:004Ah')

    # Restore the pitch set by 4F06h after the synthetic BDA test, then set 102h again.
    m.mu.mem_write(0x44A, struct.pack('<H', 108))
    check(m.int10(0x4F02, bx=0x102)['ax'] == 0x004F, '4F02h 102h refused on reset')
    g = m.int10(0x4F06, bx=1)
    check((g['ax'], g['bx'], g['cx']) == (0x004F, 100, 800) and bda(m, 0x4A, 2) == 100,
          '102h: 4F02h did not restore the default line and BDA after 4F06h')
    return '102h up to 864 pixels, bottom pixel and text row, default pitch restored on mode set'


def t_vbe_modes(c: Ctx) -> str:
    """Every VBE 1.2 mode of the list (VBE12_MODES), with 1, 2 and 4 MB, one check per mode
    (bios.vbe.modes.<mode>): the list itself (VBE-10); 4F01h's block against vbe12_info (VBE-30 to VBE-37,
    D0 from the memory: VBE-11, VBE-12; the pages: VBE-34; D2 in the text modes and 102h); a mode
    that fits: 4F02h sets it, its rate within 0.5 % of the timing's (MODE-107) with its pixels and
    lines a frame and the sync polarities in MISC (MODE-106), the blank end not at HT - 1 nor past
    HT - 2, CR5D bits 3 and 5 clear (issue #50, MODE-112, MODE-113), the vertical blank end CR16 at
    VT - 2 (issue #152), the FIFO fetch start CR3B at CR00 - 5 but at least CR02 + 4 where CR34
    bit 4 enables it (MODE-134, issue #165) and, in the modes of spec B's
    table (VBE12_HPULSE), HT, the active line, the sync and the blank as it gives them: the blank
    at most 64 and the sync at most 32 character clocks (MODE-113 (all modes), issue #90), all of
    video memory cleared (VBE-43; the 32 KB text buffer to 0720h in a
    text mode), the BIOS data (VBE-45: AH=0Fh, columns, rows, cell), AH=00h with AH=0Fh's number
    setting the same state (VBE12 3; 6Ah for 102h, VBE12 4; 40h for 101h, VBE-45), 4F05h on every
    bank (CR6A = the bank, 4 x the bank in a planar mode; each bank its own memory, a tag written
    and read through the window, issue #99) and its refusals (VBE-50 to VBE-55; text
    modes refuse, VBE-57), the text calls in the text modes and 102h, none in the other graphics
    modes (VBE-31 D2); a mode that does not fit: 4F02h and AH=00h refuse it and change nothing
    (VBE-2, VBE-12). After each, AH=00h 03h gives the registers of a fresh mode 03h (MODE-144).
    A text mode runs at a pixel clock of 40 MHz or below with CR31 bit 6 and CR3A bit 5 (the high
    speed text font fetch and writing) at 0 (T64-CLK-2, spec C open question 18; issue #98: 41.5 MHz
    with bit 6 locked up the DSP-3364P; issue #232). The held-back modes (VBE12_HELD, none now):
    4F01h and 4F02h refuse them (AX = 014Fh) and change nothing. 4F01h of 112h and 108h into a buffer at ES:FF80h writes the same block, wrapped to
    ES:0000h."""
    saved = Machine.vram
    bad: dict[str, list[str]] = {}
    try:
        for mb in (1, 2, 4):
            Machine.vram = mb
            ref = c.machine()
            ref.int10(0x0003)
            fresh = vga_fresh(ref)
            m = c.machine()
            lst = vesa_listed(m, 64)
            if lst != VBE12_LISTED:
                bad.setdefault('list', []).append('%d MB: %s' % (mb, ' '.join('%03X' % v for v in lst)))
            for mode in VBE12_LISTED:
                err = bad.setdefault('%03Xh' % mode, [])
                vbe_mode_check(m, mode, mb, fresh, err)
            for mode in VBE12_HELD:
                before = vga_state(m)
                r1 = m.int10(0x4F01, cx=mode, es=0x0900, di=0)
                r2 = m.int10(0x4F02, bx=mode)
                if (r1['ax'], r2['ax']) != (0x014F, 0x014F) or vga_state(m) != before:
                    bad.setdefault('%03Xh' % mode, []).append('%d MB: held back, but 4F01h AX %04X, 4F02h AX %04X%s' % (
                        mb, r1['ax'], r2['ax'], '' if vga_state(m) == before else ', the state changed'))
                else:
                    bad.setdefault('%03Xh' % mode, [])
            # a 256-byte buffer at ES:FF80h goes on at ES:0000h (vbe.inc: byte writes; D0 and the
            # pages are patched into it): the same block as at an offset that does not wrap
            for mode in (0x112, 0x108):
                m.mu.mem_write(0x8000, b'\xEE' * 0x10000)
                m.mu.mem_write(0x18000, b'\xEE' * 0x100)
                m.int10(0x4F01, cx=mode, es=0x0800, di=0xFF80)
                m.int10(0x4F01, cx=mode, es=0x2000, di=0)
                wrapped = m.mem(0x8000 + 0xFF80, 0x80) + m.mem(0x8000, 0x80)
                if wrapped != m.mem(0x20000, 0x100) or m.mem(0x8080, 0x10) != b'\xEE' * 16 or m.mem(0x18000, 0x10) != b'\xEE' * 16:
                    bad.setdefault('%03Xh' % mode, []).append('%d MB: 4F01h into a buffer that wraps at FFFFh' % mb)
    finally:
        Machine.vram = saved
    for name, err in bad.items():
        c.sub('bios.vbe.modes.' + name, 'FAIL' if err else 'PASS', '; '.join(err[:4]))
    return '%d modes with 1, 2 and 4 MB' % len(VBE12_LISTED)


def mode_state(m: Machine) -> tuple[Any, ...]:
    """vga_state and the S3 registers (CR30 up but the locks CR38/CR39, the extended sequencer
    registers): what a mode set leaves, to compare two ways of setting one mode."""
    s3cr = tuple(sorted((k, v) for k, v in m.r['crtc'].items() if k >= 0x30 and k not in (0x38, 0x39)))
    s3sr = tuple(sorted((k, v) for k, v in m.r['seq'].items() if k >= 0x08))
    return vga_state(m), s3cr, s3sr


def _s3_numbers_ah00(c: Ctx, chk: Callable[[str, object, str], None]) -> None:
    """t_vbe_s3_numbers, the 7-bit numbers: with 4 MB every listed mode's AH=0Fh number (S3M-1),
    then with 1, 2 and 4 MB that number through AH=00h and 4F02h with BH = 0 against the VESA number
    (S3M-4, S3M-3), and the S3 numbers 49h and 4Bh (S3M-2)."""
    saved = Machine.vram
    try:
        Machine.vram = 4
        m = c.machine()
        num = {}
        for mode in VBE12_LISTED:
            m.int10(0x4F02, bx=mode)
            num[mode] = m.int10(0x0F00)['ax'] & 0x7F
        nums = list(num.values())
        chk('numbers', len(set(nums)) == len(nums) and all(0x14 <= n <= 0x7F for n in nums)
            and not set(nums) & {0x14, 0x15, 0x16, 0x17, 0x18, 0x1B, 0x1F, 0x20, 0x60, 0x7F},
            'S3M-1/S3M-6: AH=0Fh numbers %s' % ' '.join('%03X=%02X' % kv for kv in num.items()))
        chk('numbers', (num[0x101], num[0x102], num[0x103]) == (0x40, 0x6A, 0x4B),
            'VBE-45/S3M-2: 101h 102h 103h have %02Xh %02Xh %02Xh' % (num[0x101], num[0x102], num[0x103]))
        for mb in (1, 2, 4):
            Machine.vram = mb
            m = c.machine()
            for mode, n in sorted(num.items()) + [(0x101, 0x49), (0x103, 0x4B)]:
                name = 's3m2' if n in (0x49, 0x4B) else 'ah00'
                m.int10(0x0003)
                r = m.int10(0x4F02, bx=mode)
                fits = r['ax'] == 0x004F
                want = mode_state(m) if fits else None
                cur = m.int10(0x4F03)['bx'] if fits else None
                for how in ('AH=00h', '4F02h'):
                    m.int10(0x0003)
                    before = mode_state(m)
                    r = m.int10(n) if how == 'AH=00h' else m.int10(0x4F02, bx=n)
                    got = mode_state(m)
                    what = '%d MB: %s %02Xh against 4F02h %03Xh' % (mb, how, n, mode)
                    if not fits:
                        chk('s3m3', got == before and (how == 'AH=00h' or r['ax'] == 0x014F), what + ': not refused')
                        continue
                    chk(name if how == 'AH=00h' else 's3m4', (how == 'AH=00h' or r['ax'] == 0x004F) and got == want
                        and m.int10(0x4F03)['bx'] == cur, what + ': another state or 4F03h')
    finally:
        Machine.vram = saved


def _s3_numbers_2xx(m: Machine, chk: Callable[[str, object, str], None]) -> None:
    """t_vbe_s3_numbers, S3M-7: 0201h and 0203h are 0101h and 0103h through 4F01h and 4F02h, bit
    15 keeps memory; 4F03h then returns what it returns after the VESA number (S3-2XX-2); every other
    02xxh is refused."""
    for s3, mode in ((0x0201, 0x0101), (0x0203, 0x0103)):
        m.mu.mem_write(0x8000, b'\xEE' * 0x200)
        r1 = m.int10(0x4F01, cx=mode, es=0x0800, di=0)
        r2 = m.int10(0x4F01, cx=s3, es=0x0800, di=0x100)
        chk('s3m7', (r1['ax'], r2['ax']) == (0x004F, 0x004F) and m.mem(0x8000, 0x100) == m.mem(0x8100, 0x100),
            '4F01h %04X: AX %04X, not the block of %04X' % (s3, r2['ax'], mode))
        m.int10(0x0003)
        m.int10(0x4F02, bx=mode)
        want = mode_state(m)
        want_bx = m.int10(0x4F03)['bx']
        m.int10(0x4F02, bx=mode | 0x8000)
        want_bx_keep = m.int10(0x4F03)['bx']
        m.int10(0x0003)
        r = m.int10(0x4F02, bx=s3)
        chk('s3m7', r['ax'] == 0x004F and mode_state(m) == want, '4F02h %04X: AX %04X or not the state of %04X' % (s3, r['ax'], mode))
        cur = m.int10(0x4F03)
        chk('s3m7_4f03', cur['ax'] == 0x004F and cur['bx'] == want_bx == mode,
            '4F03h after 4F02h %04X: AX %04X BX %04X, after %04X %04X' % (s3, cur['ax'], cur['bx'], mode, want_bx))
        m.mu.mem_write(0xA0000, b'\x77' * 16)
        m.sync()
        r = m.int10(0x4F02, bx=s3 | 0x8000)
        m.sync()
        chk('s3m7', r['ax'] == 0x004F and m.vram[:16] == b'\x77' * 16 and m.int10(0x0F00)['ax'] & 0xFF == 0x80 | (bda(m, 0x49) & 0x7F),
            '4F02h %04X: memory not kept or AH=0Fh bit 7 clear' % (s3 | 0x8000))
        cur = m.int10(0x4F03)
        chk('s3m7_4f03', cur['bx'] == want_bx_keep, '4F03h after 4F02h %04X: BX %04X, after %04X %04X'
            % (s3 | 0x8000, cur['bx'], mode | 0x8000, want_bx_keep))
    before = mode_state(m)
    for bx in (0x0200, 0x0202, 0x0204, 0x0211, 0x02FF, 0x8202):
        m.mu.mem_write(0x8000, b'\xEE' * 0x100)
        r1 = m.int10(0x4F02, bx=bx)
        r2 = m.int10(0x4F01, cx=bx, es=0x0800, di=0)
        chk('s3m7_refused', (r1['ax'], r2['ax']) == (0x014F, 0x014F) and mode_state(m) == before and m.mem(0x8000, 0x100) == b'\xEE' * 0x100,
            '%04X: 4F02h AX %04X, 4F01h AX %04X, or something changed' % (bx, r1['ax'], r2['ax']))


def t_vbe_s3_numbers(c: Ctx) -> str:
    """The S3 mode numbers (spec C "S3 mode numbers through INT 10h AH=00h", issue #280), one check
    each: every listed mode has its own AH=0Fh number in 14h-7Fh outside the numbers t_errors
    refuses, 40h 101h, 6Ah 102h and 4Bh 103h (numbers; S3M-1, S3M-6, VBE-45, VBE12 4); AH=00h with
    that number sets the state 4F02h with the VESA number sets, the registers, the S3 registers,
    video memory, the DAC and the BIOS data (ah00; S3M-1), and so does 4F02h with BH = 0 and the
    number in BL (s3m4; S3M-4, VBE-42), with 1, 2 and 4 MB; a mode that does not fit is refused both
    ways and nothing changes (s3m3; S3M-3); 49h and 4Bh set 101h and 103h (s3m2; S3M-2, 49h a second
    number of 101h, S3M-5); 4F01h and 4F02h take 0201h and 0203h as 0101h and 0103h, 8201h keeps
    memory (s3m7; S3M-7), and 0200h, 0202h and the other 02xxh are refused (s3m7_refused). After
    0201h and 8201h 4F03h returns what it returns after 0101h and 8101h, 0101h (s3m7_4f03; S3M-7
    amended by decision S3-2XX-2, Q-2026-12-05-1, issue #369)."""
    chk, report = c.checks('bios.vbe.s3_mode_numbers')
    _s3_numbers_ah00(c, chk)
    m = c.machine()
    _s3_numbers_2xx(m, chk)
    report()
    return 'S3M-1 to S3M-7'


def t_vbe_winfunc(c: Ctx) -> str:
    """The far window function (WinFuncPtr of 4F01h, VBE-37, VBE-56) beyond 101h: in the planar 102h and
    104h (a window position is 64 KB of each plane, 4 CR6A pages, VBE-51) and the direct colour 111h
    and 112h, with 1, 2 and 4 MB: a far set of the first, second and last position puts it in CR6A
    (x 4 in the planar modes), a far get returns it, BX, CX, SI, DI, BP, DS, ES and the high halves
    are kept, IF is left alone; a position past the last leaves the bank (VBE-54)."""
    saved = Machine.vram
    calls = 0
    try:
        for mb in (1, 2, 4):
            Machine.vram = mb
            m = c.machine()
            for mode in (0x102, 0x104, 0x111, 0x112):
                if m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
                    continue
                m.int10(0x4F01, cx=mode, es=0x3000)
                off, seg = struct.unpack('<HH', m.mem(0x3000C, 4))
                planar = VBE12_MODES[mode][2] == 3
                n = (mb << 4) // (4 if planar else 1)       # 64 KB window positions
                for bank in (1, n - 1, 0):
                    r = vbe_far(m, (seg, off), 0, bank)
                    page = m.r['crtc'].get(0x6A, 0) & 0x3F
                    check(page == bank * (4 if planar else 1) and r['eax'] >> 16 == 0xA5A5,
                          '%d MB %03Xh: far set %d: CR6A page %d' % (mb, mode, bank, page))
                    check((r['ebx'], r['ecx'], r['esi'], r['edi'], r['ebp'], r['ds'], r['es']) ==
                          (0x11110000, 0x22223333, 0x55556666, 0x77778888, 0x9999AAAA, 0x1234, 0x5678)
                          and r['edx'] >> 16 == 0x4444 and not r['flags'] & 0x200,
                          '%d MB %03Xh: far set changed registers: %s' % (mb, mode, {k: hex(v) for k, v in r.items()}))
                    r = vbe_far(m, (seg, off), 0x0100, 0xFFFF)
                    check(r['edx'] & 0xFFFF == bank, '%d MB %03Xh: far get %X, expected %X'
                          % (mb, mode, r['edx'] & 0xFFFF, bank))
                    calls += 2
                vbe_far(m, (seg, off), 0, n)
                check(m.r['crtc'].get(0x6A, 0) & 0x3F == 0, '%d MB %03Xh: far set %d (past the last) changed the '
                      'bank (VBE-54)' % (mb, mode, n))
            m.int10(0x0003)
    finally:
        Machine.vram = saved
    return '%d far calls' % calls


def _s3_regs(m: Machine) -> dict[str, Any]:
    """The S3 registers (CR30 and up, SR08 and up) and 4AE8h, for t_vbe_state."""
    r = m.r
    return dict(cr={i: v for i, v in r['crtc'].items() if i >= 0x30}, sr={i: v for i, v in r['seq'].items() if i >= 8},
                adv=m.advfunc)


def t_vbe_state(c: Ctx) -> str:
    """VBE 4F04h save/restore state (VBE12 6.6; s3-trio64/state/svga.inc, the owner's decision of 24 November
    2026): DL=00h sizes per CX 0-0Fh (the AH=1Ch blocks and 1Fh bytes for the S3 class); a CX with a bit
    of 15-4 set refused for DL=00h-02h with nothing changed (VBE-70, issue #390); DL=03h refused with nothing changed (VBE-2); for 101h, 103h, 102h (planar), 03h, 107h (CR67
    10h) and the direct colour modes 10Dh, 112h and 117h (CR67, SR15, SR18; those that fit), with a
    bank, a DAC entry and the cursor of its own, a CX=0Fh save writes no more than BX x 64 bytes and
    changes nothing (registers, S3 registers and keys, indexes, 4AE8h), and after another mode set
    the restore gives the state back: the VGA registers, the S3 registers, 4AE8h, the DAC, the BIOS
    data, the frame timing, the S3 keys as they were at the restore call, SR15 bit 5 pulsed and left
    0; CX=08h alone puts back the S3 registers and leaves the VGA ones of the mode set."""
    m = c.machine()
    chk, report = c.checks('bios.vbe.state')

    sizes = {cx: m.int10(0x4F04, cx=cx, dx=0) for cx in range(16)}
    want = {cx: ((0x46 if cx & 1 else 0) + (0x32 if cx & 2 else 0) + (0x304 if cx & 4 else 0) +
                 (0x1F if cx & 8 else 0) + 63) // 64 for cx in range(16)}
    chk('size', all(r['ax'] == 0x004F for r in sizes.values()), 'DL=00h: AX %s' % [hex(r['ax']) for r in sizes.values()])
    chk('size', {cx: r['bx'] for cx, r in sizes.items()} == want,
        'BX per CX %s, expected %s' % ({cx: r['bx'] for cx, r in sizes.items()}, want))
    for cx in (0x0010, 0x8000, 0xFFFF):
        for dl in (0, 1, 2):
            before = vga_state(m)
            r = m.int10(0x4F04, cx=cx, dx=dl, es=0x3000, bx=0)
            chk('size', r['ax'] == 0x014F and vga_state(m) == before,
                'CX=%04Xh DL=%d (a reserved bit, VBE-70): AX %04X or the state changed' % (cx, dl, r['ax']))

    def state() -> dict[str, Any]:
        m.sync()
        return dict(regs=m.snapshot(), s3=_s3_regs(m), idx=(m.r['si'], m.r['ci'], m.r['gi']),
                    dac=m.dac_bytes(), bda=m.mem(0x449, 0x1E) + m.mem(0x484, 7), frame=m.frame())

    before = vga_state(m)
    r = m.int10(0x4F04, cx=0x0F, dx=3, es=0x3000, bx=0)
    chk('dl3', r['ax'] == 0x014F and vga_state(m) == before, 'DL=03h: AX %04X or the state changed' % r['ax'])

    keys = ((0x08, 'seq'), (0x38, 'crtc'), (0x39, 'crtc'))
    for mode, other in ((0x101, 0x03), (0x103, 0x03), (0x102, 0x101), (0x03, 0x101), (0x107, 0x03), (0x10D, 0x101),
                        (0x112, 0x03), (0x117, 0x101)):
        x, y, _, bpp, _, _ = VBE12_MODES.get(mode, (0, 0, 0, 0, 0, 0))
        if x * y * bpp // 8 > Machine.vram << 20:
            continue                                    # does not fit this memory size
        if mode == 0x03:
            m.int10(0x03)
        elif m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
            chk('modes', False, '4F02h %03Xh refused' % mode)
            continue
        if mode != 0x03:
            m.int10(0x4F05, bx=0, dx=3)
        m.int10(0x1010, bx=7, dx=0x0100, cx=0x0203)
        m.int10(0x0200, bx=0, dx=0x0305)
        m.r['si'], m.r['ci'], m.r['gi'] = 0x02, 0x0E, 0x05
        st = state()
        m.mu.mem_write(0x30000, b'\xEE' * 0x500)
        r = m.int10(0x4F04, cx=0x0F, dx=1, es=0x3000, bx=0)
        chk('save', r['ax'] == 0x004F, '%03Xh: save AX %04X' % (mode, r['ax']))
        used = want[15] * 64
        chk('save.size', m.mem(0x30000 + used, 0x500 - used) == b'\xEE' * (0x500 - used),
            '%03Xh: the save wrote past %d bytes' % (mode, used))
        now = state()
        chk('save.no_change', now == st, '%03Xh: the save changed %s' % (mode, [k for k in st if st[k] != now[k]]))
        m.int10(other) if other == 0x03 else m.int10(0x4F02, bx=other)
        for i, reg in keys:                             # a program's own keys at the restore call
            m.r[reg][i] = 0
        m.wlog = []
        r = m.int10(0x4F04, cx=0x0F, dx=2, es=0x3000, bx=0)
        log, m.wlog = m.wlog, None
        chk('restore', r['ax'] == 0x004F, '%03Xh: restore AX %04X' % (mode, r['ax']))
        found = [m.r[reg][i] & (0x0F if i == 8 else 0xFF) for i, reg in keys]   # SR08: key bits 3-0 only (#237)
        chk('restore.keys', found == [0, 0, 0], '%03Xh: the S3 keys not as found: %s' % (mode, found))
        for i, reg in keys:                             # the keys back for the comparison below
            m.r[reg][i] = st['s3']['sr' if reg == 'seq' else 'cr'].get(i, 0)
        got = state()
        for k in ('regs', 's3', 'dac', 'bda', 'frame', 'idx'):
            g, e = got[k], st[k]
            if k == 's3':
                diff = {f'{p}{i:02X}': (g[p].get(i), e[p].get(i)) for p in ('cr', 'sr')
                        for i in set(g[p]) | set(e[p]) if g[p].get(i) != e[p].get(i)}
                if g['adv'] != e['adv']:
                    diff['4AE8h'] = (g['adv'], e['adv'])
                chk('restore.s3', not diff, '%03Xh: (got, saved) %s' % (mode, diff))
                continue
            chk('restore.' + k, g == e, '%03Xh: %s differs' % (mode, k))
        sr15 = [v for reg, i, v, *_ in log if reg == 'SR' and i == 0x15]
        chk('restore.clock', any(v & 0x20 for v in sr15) and not m.r['seq'].get(0x15, 0) & 0x20,
            '%03Xh: SR15 writes %s' % (mode, [hex(v) for v in sr15]))
    # CX=08h alone: the S3 registers of 101h over mode 03h's VGA registers
    m.int10(0x4F02, bx=0x101)
    s101 = state()
    m.int10(0x4F04, cx=0x08, dx=1, es=0x3000, bx=0)
    m.int10(0x03)
    m03 = state()
    m.int10(0x4F04, cx=0x08, dx=2, es=0x3000, bx=0)
    got = state()
    chk('s3_only', got['s3'] == s101['s3'] and got['regs'] == m03['regs'] and got['bda'] == m03['bda'],
        'CX=08h: S3 %s, VGA registers %s, BIOS data %s' % (got['s3'] == s101['s3'], got['regs'] == m03['regs'],
                                                           got['bda'] == m03['bda']))
    m.int10(0x03)
    report()
    return ('sizes, DL=03h, CX=0Fh round trips in 101h, 103h, 102h, 03h, 107h, 10Dh, 112h, 117h (those that fit), '
            'CX=08h alone')


# The registers a 4F15h call leaves as found (VBE-113): CRTC and sequencer registers by index.
DDC_FOUND_CR = (0x38, 0x39, 0x53, 0x5C, 0x6F)


DDC_FOUND_SR = (0x08, 0x0D, 0x1C)


def ddc_found(m: Machine) -> dict[str, int]:
    """The registers of DDC_FOUND_CR and DDC_FOUND_SR and the two index registers, by name."""
    r = m.r
    v = {'CR%02X' % i: r['crtc'].get(i, 0) for i in DDC_FOUND_CR}
    v.update({'SR%02X' % i: r['seq'].get(i, 0) for i in DDC_FOUND_SR})
    v.update({'3D4h index': r['ci'], '3C4h index': r['si']})
    return v


def vbe_ddc_call(m: Machine, d: Any, name: str, found: dict[str, int], bl: int, cx: int, dx: int,
                 cli: bool = False) -> tuple[dict[str, int], bytes]:
    """One 4F15h call of t_vbe_ddc with a buffer of 55h around the 128 bytes at ES:DI, IF set (or clear
    with cli) by the caller. Checked: the registers that are not outputs, MMFF20's lines and the
    registers of ddc_found as found (VBE-113), the bytes around the buffer; every access to MMFF20 with
    interrupts off; every port access made with interrupts on with CR39 and CR53 as found (the MMIO
    window closed, VBE-105, VBE-112), and some such accesses when the caller had IF set, none when not;
    SR0D bits 1-0 = 0 at every write to MMFF20 (VBE-131). Not the bus times of VBE-104: in the model one
    access to MMFF20 with its CR39 and CR53 writes already takes longer than a Standard-mode clock phase,
    so no check of them could fail here. Returns the registers and the 128 bytes."""
    buf, pad = 0x30000, 0x10
    m.mu.mem_write(buf, b'\x55' * (128 + 2 * pad))
    d.writes, d.sr0d, d.access_if, d.if_ports, d.if_regs = [], [], [], 0, set()
    regs = int10x(m, 0x4F15, bx=bl, cx=cx, dx=dx, si=0x2222, di=pad, bp=0x3333, es=buf >> 4, cli=cli)
    call = '%s, BL=%02Xh%s' % (name, bl, ', IF = 0' if cli else '')
    want = dict(cx=cx, dx=dx, si=0x2222, di=pad, bp=0x3333, es=buf >> 4)
    bad = ['%s=%04X' % (k.upper(), regs[k]) for k in want if regs[k] != want[k]]
    check(not bad, '%s: %s changed (given %s)' % (
        call, ' '.join(bad), ' '.join('%s=%04X' % (k.upper(), v) for k, v in want.items())))
    check(not d.mmff20 & 0x10 or d.mmff20 & 3 == 3,
          '%s: MMFF20 left at %02Xh, a line still driven low' % (call, d.mmff20))
    now = ddc_found(m)
    check(now == found, '%s: %s, found %s' % (call, ' '.join('%s %02X' % kv for kv in now.items() if found[kv[0]] != kv[1]),
                                              ' '.join('%s %02X' % kv for kv in found.items() if now[kv[0]] != kv[1])))
    check(not any(d.access_if), '%s: %d of %d MMFF20 accesses with interrupts on' % (call, sum(d.access_if), len(d.access_if)))
    check(d.if_regs <= {(found['CR39'], found['CR53'])}, '%s: port accesses with interrupts on saw (CR39, CR53) %s, '
          'found %02X %02X' % (call, sorted(d.if_regs), found['CR39'], found['CR53']))
    check((d.if_ports > 0) == (not cli and bool(d.writes)), '%s: %d port accesses with interrupts on, %d MMFF20 writes'
          % (call, d.if_ports, len(d.writes)))
    check(not any(v & 3 for v in d.sr0d), '%s: SR0D %s at the MMFF20 writes, bits 1-0 not 0'
          % (call, ' '.join(sorted({'%02X' % v for v in d.sr0d}))))
    mem = bytes(m.mu.mem_read(buf, 128 + 2 * pad))
    check(mem[:pad] == b'\x55' * pad and mem[-pad:] == b'\x55' * pad, '%s: bytes written outside the 128 at ES:DI' % call)
    return regs, mem[pad:pad + 128]


class HeldSda(DdcMonitor):
    """A device that holds SDA LOW for its first `held` clock pulses (a bus left mid-byte), then answers
    as DdcMonitor; held < 0: it never lets go."""

    def __init__(self, edid: bytes, held: int) -> None:
        super().__init__(edid)
        self.held, self.sda_out = held, 0

    def step(self, scl_m: int, sda_m: int) -> int:
        if not self.held:
            return super().step(scl_m, sda_m)
        if self.scl and not scl_m:
            self.held -= self.held > 0
        self.scl, self.sda_out = scl_m, 0 if self.held else 1
        self.sda = sda_m & self.sda_out
        return self.sda_out


def vbe_ddc_read(m: Machine, d: Any, name: str, found: dict[str, int], edid: bytes, reads: int) -> int:
    """t_vbe_ddc with a device that answers at A0h: BL = 01h with the caller's IF set and clear. reads > 0:
    the 128 bytes come back with AX = 004Fh, the device addressed as A0h, then A1h, once; reads = 0 (a
    bad sum): AX = 014Fh after three reads (VBE-102). Then BL = 01h with DX = 0001h and BL = 02h: AX =
    014Fh, nothing written, MMFF20 not touched. Returns the AX of the first BL = 01h."""
    mon = d.monitor
    ax = []
    for cli in (False, True):
        mon.acks.clear()
        r1, b1 = vbe_ddc_call(m, d, name, found, 1, 0, 0, cli)
        ax.append(r1['ax'])
        if reads:
            check(r1['ax'] == 0x004F, '%s, BL=01h: AX=%04Xh, expected 004Fh' % (name, r1['ax']))
            check(b1 == edid, '%s, BL=01h: the 128 bytes at ES:DI differ from the device\'s, first at offset '
                  '%02Xh' % (name, next((i for i in range(128) if b1[i] != edid[i]), 0)))
        else:
            check(r1['ax'] == 0x014F, '%s, BL=01h: AX=%04Xh with a bad sum, expected 014Fh' % (name, r1['ax']))
        want = [0xA0, 0xA1] * (reads or 3)
        check(mon.acks == want, '%s, BL=01h: the device was addressed as %s, expected %s' % (
            name, ' '.join('%02Xh' % a for a in mon.acks), ' '.join('%02Xh' % a for a in want)))
    for bl, dx in ((1, 1), (2, 0)):
        rx, bx_ = vbe_ddc_call(m, d, name, found, bl, 0, dx)
        check(rx['ax'] == 0x014F and bx_ == b'\x55' * 128 and not d.writes,
              '%s, BL=%02Xh DX=%04Xh: AX=%04Xh, %d MMFF20 writes, expected 014Fh and none'
              % (name, bl, dx, rx['ax'], len(d.writes)))
    return ax[0]


def t_vbe_ddc(c: Ctx) -> str:
    """(emulator only) VBE/DDC 4F15h with the emulator's MMFF20 and DDC2 monitor model (attach_ddc,
    DdcMonitor holding ddc_edid) on the Trio64V+, V2 and UV+ models: part C VBE-100 to VBE-106 and
    VBE-110 to VBE-113, VBE-131 (Trio64V+), VBE-121 to VBE-127 (Trio64V2), the rows the emulator can
    judge (issue #282, for #136). The devices on the lines: the monitor; one that holds SDA LOW for
    three clock pulses first (the bus clear of VBE-104 frees it); one whose EDID has a bad sum; none;
    and one that holds SDA LOW for good (the bus clear fails). With a device that answers, BL = 00h
    returns AX = 004Fh with BL bit 1 = 1 (DDC2; a BIOS whose BL = 00h does not return 004Fh with the
    monitor offers no VBE/DDC: SKIP), and vbe_ddc_read's checks of BL = 01h (the 128 bytes, the
    retries after a bad sum, the caller's IF clear too, the refused CX/DX and BL). With none, BL = 00h
    reports no DDC level (AX other than 004Fh, or BL bits 1-0 = 00b) and BL = 01h returns an AX other
    than 004Fh with the buffer as it was. After every call vbe_ddc_call's checks: the registers that
    are not outputs, MMFF20's lines released, CR38, CR39, CR53, CR5C, CR6F, SR08, SR0D, SR1C and the
    index registers as found (SR0D set to 03h first, so that its restore is seen; CR6F: VBE-110
    and VBE-113, decisions DDC-LPB-1 and LOCK-READ; CR5C and SR1C: VBE-114, decision DDC-BOARD-1), interrupts off at
    each MMFF20 access and on between them with the MMIO window closed, SR0D bits 1-0 = 0 during the
    transfer. Not judged here (project design choices of part C, reported in the result only): the
    answer of VBE-84 without a device (AX = 004Fh, BX = 0000h), and the bus times of VBE-104
    (vbe_ddc_call). The Trio32 and Trio64 models have no MMFF20 (their boards' DDC lines through the
    General Output and Input Ports are not modelled): SKIP. The image with VBE/DDC is the one whose
    profile has HAS_DDC, 86c765_*.vbi (make check runs this test with it, suite.py --rom765); an image
    without it (86c764_*.vbi) answers as VBE-84 (bios.vbe.functions) and SKIPs here."""
    if not CHIPS[Machine.chip]['mmff20']:
        raise Skip('no serial port register MMFF20 on the %s model (DDC through the General Output and '
                   'Input Ports is not modelled)' % CHIPS[Machine.chip]['name'])
    if not rom_has('HAS_DDC'):
        raise Skip('the image has no VBE/DDC (its profile: HAS_DDC = 0); its 4F15h answers as VBE-84, '
                   'bios.vbe.functions checks it')
    edid = ddc_edid()
    bad = edid[:0x7F] + bytes(((edid[0x7F] + 1) & 0xFF,))
    res = []
    devices: tuple[tuple[str, DdcMonitor | None, bytes, int], ...] = (
        ('monitor', DdcMonitor(edid), edid, 1), ('SDA held', HeldSda(edid, 3), edid, 1),
        ('bad sum', DdcMonitor(bad), bad, 0), ('none', None, edid, -1), ('SDA stuck', HeldSda(edid, -1), edid, -1))
    for name, mon, data, reads in devices:
        m = c.machine()
        d = m.attach_ddc(mon)
        m.r['seq'][0x0D] = 0x03                         # the feature connector on: VBE-131 turns it off
        found = ddc_found(m)
        r0, b0 = vbe_ddc_call(m, d, name, found, 0, 0x1234, 0x5678)
        check(b0 == b'\x55' * 128, '%s, BL=00h: wrote to ES:DI' % name)
        if reads >= 0:
            if r0['ax'] != 0x004F and name == 'monitor':
                raise Skip('4F15h BL=00h returns AX=%04Xh with a DDC2 monitor attached: the BIOS offers '
                           'no VBE/DDC' % r0['ax'])
            check(r0['ax'] == 0x004F and r0['bx'] & 2, '%s, BL=00h: AX=%04Xh BX=%04Xh, DDC2 (BL bit 1) not '
                  'reported although the device answers at A0h' % (name, r0['ax'], r0['bx']))
            ax1 = vbe_ddc_read(m, d, name, found, data, reads)
        else:
            check(r0['ax'] != 0x004F or not r0['bx'] & 3,
                  '%s, BL=00h: AX=004Fh BX=%04Xh reports a DDC level with no device answering' % (name, r0['bx']))
            r1, b1 = vbe_ddc_call(m, d, name, found, 1, 0, 0)
            check(r1['ax'] != 0x004F, '%s, BL=01h: AX=004Fh with no device answering' % name)
            check(b1 == b'\x55' * 128, '%s, BL=01h: the buffer at ES:DI was changed' % name)
            ax1 = r1['ax']
        res.append('%s: BL=00h AX=%04X BX=%04X, BL=01h AX=%04X' % (name, r0['ax'], r0['bx'], ax1))
    return '; '.join(res)


class StretchScl(DdcMonitor):
    """A monitor that stretches the clock (I2C-bus specification, clock synchronisation): at every
    `every`-th rise the master asks for, it holds SCL LOW for `reads` reads of the lines, then lets the
    rise happen; reads < 0: it never lets go. stretched counts the reads it held SCL LOW for."""

    def __init__(self, edid: bytes, every: int, reads: int) -> None:
        super().__init__(edid)
        self.every, self.reads, self.rises, self.left, self.stretched = every, reads, 0, 0, 0
        self.pend: int | None = None                   # the master's SDA of the rise being held

    def step(self, scl_m: int, sda_m: int) -> int:
        if self.pend is not None:                       # SCL held: the master's writes wait
            self.pend = sda_m
            return self.sda_out
        if scl_m and not self.scl:
            self.rises += 1
            if self.rises % self.every == 0:
                self.pend, self.scl_out, self.left = sda_m, 0, self.reads
                return self.sda_out
        return super().step(scl_m, sda_m)

    def on_read(self) -> None:
        if self.pend is None:
            return
        self.stretched += 1
        self.left -= self.left > 0
        if self.left == 0:
            sda, self.pend, self.scl_out = self.pend, None, 1
            super().step(1, sda)


def t_vbe_ddc_more(c: Ctx) -> str:
    """(emulator only) 4F15h paths t_vbe_ddc does not reach (issue #331), in an image whose profile has
    HAS_DDC (86c765_*.vbi). On the Trio64V+ model: a monitor that stretches the clock at every ninth rise
    for 5 reads of the lines (well inside DDC_STRETCH, VBE-104) still gives the 128 bytes with AX =
    004Fh; one that holds SCL LOW for good makes BL = 01h fail (AX other than 004Fh, the buffer as it
    was, the lines released) without hanging. On a Trio64 model (no MMFF20; ext_chip_match fails,
    VBE-84), also when the suite runs the image there (765_on_764), the same image answers BL = 00h
    with AX = 004Fh and BX = 0000h (no DDC level) and BL = 01h with AX other than 004Fh, nothing
    written."""
    if not rom_has('HAS_DDC'):
        raise Skip('the image has no VBE/DDC (its profile: HAS_DDC = 0); its 4F15h answers as VBE-84, '
                   'bios.vbe.functions checks it')
    notes = []
    if Machine.chip == 'vplus':
        edid = ddc_edid()
        m = c.machine()
        mon = StretchScl(edid, 9, 5)
        d = m.attach_ddc(mon)
        ax = vbe_ddc_read(m, d, 'stretching monitor', ddc_found(m), edid, 1)
        check(mon.stretched > 0, 'the monitor never held SCL LOW while the master read the lines')
        m = c.machine()
        stuck = StretchScl(edid, 9, -1)
        d = m.attach_ddc(stuck)
        r, buf = vbe_ddc_call(m, d, 'SCL held', ddc_found(m), 1, 0, 0)
        check(r['ax'] != 0x004F and buf == b'\x55' * 128, 'SCL held LOW for good: AX=%04Xh, buffer %s'
              % (r['ax'], 'kept' if buf == b'\x55' * 128 else 'written'))
        notes = ['stretched %d reads: AX=%04X' % (mon.stretched, ax), 'SCL held: AX=%04X' % r['ax']]
    saved = Machine.chip
    try:
        Machine.chip = 'trio64'
        m = c.machine()
        r0 = m.int10(0x4F15, bx=0x0000, es=0x3000, di=0)
        m.mu.mem_write(0x30000, b'\x55' * 128)
        r1 = m.int10(0x4F15, bx=0x0001, es=0x3000, di=0)
        check((r0['ax'], r0['bx']) == (0x004F, 0) and r1['ax'] != 0x004F and m.mem(0x30000, 128) == b'\x55' * 128,
              'Trio64 model: BL=00h AX=%04Xh BX=%04Xh, BL=01h AX=%04Xh, buffer %s (VBE-84)'
              % (r0['ax'], r0['bx'], r1['ax'], 'kept' if m.mem(0x30000, 128) == b'\x55' * 128 else 'written'))
    finally:
        Machine.chip = saved
    return '; '.join(notes + ['Trio64: BL=00h BX=0000h'])


def t_vbe_fifo_m(c: RomCtx) -> None:
    """4F02h sets the display FIFO M of FIFO_M for the installed memory (issue #156), and a VGA mode set
    after it (03h, 12h, 13h) M = 31 again (MODE-148). On the Trio64V+ model (86c765_*.vbi, --chip 765) FIFO_M_VPLUS in
    every mode, VESA and VGA, with every memory size: CR54 = 30h (MODE-153; issue #364); there with
    CR6F bit 0 = 0 (LPB) and 1 (compatible): the same values, and no mode set reads CR6F (#267: the
    image is for the LPB mode and never asks)."""
    vp = rom_has('HAS_FIFO_M_MCLK')                 # the image's FIFO M: MCLKs, one value (its profile)
    vga = fifo_cr54(FIFO_M_VPLUS) if vp else 0xF8
    for mb, col, cr6f in ((1, 0, 0), (2, 1, 0), (4, 1, 0)) + (((2, 1, 1),) if Machine.chip == 'vplus' else ()):
        saved = Machine.vram, Machine.fast_page
        Machine.vram, Machine.fast_page = mb, True
        try:
            m = Recorder(c.rom)
            m.r['crtc'][0x6F] = cr6f
            if m.post()[0] != 0xC000:
                raise Skip('the ROM has no INT 10h handler yet')
            m.r['cr6f_reads'] = 0
            bad = []
            for mode, ms in FIFO_M.items():
                want = ms[col]
                if want is None:
                    continue
                want = FIFO_M_VPLUS if vp else want
                m.far_call(b'\xB8\x02\x4F\xBB' + mode.to_bytes(2, 'little') + b'\xCD\x10\xF4')
                got = m.r['crtc'].get(0x54, 0)
                if got != fifo_cr54(want):
                    bad.append('%03Xh CR54 %02Xh, expected %02Xh' % (mode, got, fifo_cr54(want)))
            for mode in (0x03, 0x12, 0x13):
                m.far_call(b'\xB8' + bytes((mode, 0)) + b'\xCD\x10\xF4')
                if m.r['crtc'].get(0x54, 0) != vga:
                    bad.append('mode %02Xh after them: CR54 %02Xh, expected %02Xh' % (mode, m.r['crtc'].get(0x54, 0), vga))
            if m.r['cr6f_reads']:
                bad.append('the mode sets read CR6F %d times (#267)' % m.r['cr6f_reads'])
        finally:
            Machine.vram, Machine.fast_page = saved
        check(not bad, '%d MB%s: %s' % (mb, ', CR6F %02Xh' % cr6f if vp else '', '; '.join(bad)))


def tty_engine_k(line: int) -> int:
    """The engine lines a scan line of line bytes is at 1 byte a pixel (s3-trio64/gfx/vesascroll.inc): line / the
    widest CR50 width (1600, 1280, 1152, 1024, 800, 640) that divides it; 1 is one BitBLT for a whole
    window, more one BitBLT a line and piece."""
    return line // next(w for w in (1600, 1280, 1152, 1024, 800, 640) if line % w == 0)


def tty_regs(m: Machine) -> tuple[int, ...]:
    """What AH=0Eh keeps in a TTY_MODES mode (issues #74, #77): the bank (CR6A, CR35, CR51), CR50,
    CR40 and the S3 keys and indexes."""
    cr = m.r['crtc']
    return tuple(cr.get(i, 0) for i in (0x6A, 0x35, 0x51, 0x50, 0x40)) + s3_keys(m)


def tty_text_mode(m: Machine, mode: int) -> list[str]:
    """The checks of t_int10_vesa_text in one TTY_MODES mode, set on m."""
    err = []
    x, y, _, bpp, _, cell = VBE12_MODES[mode]
    cols, last = bda(m, 0x4A, 2), bda(m, 0x84)
    white, grey = tty_pixel(m, 0x0F, bpp), tty_pixel(m, 0x07, bpp)
    m.int10(0x4F05, bx=0, dx=1)                         # the caller's bank 1
    regs = tty_regs(m)
    for ch in b'Hi':
        m.int10(0x0E00 | ch, bx=0x0F)
    err += [e for e in (tty_cell(m, mode, 0, 0, 0x48, white), tty_cell(m, mode, 0, 1, 0x69, white)) if e]
    if bda(m, 0x50, 2) != 0x0002:
        err.append('cursor %04X after "Hi", not 0002' % bda(m, 0x50, 2))
    if tty_regs(m) != regs:
        err.append('registers %s after AH=0Eh, not %s' % (tty_regs(m), regs))
    row = 0x10000 // (cell * x * tty_bytes(bpp))        # the row that crosses into bank 1
    m.int10(0x0200, dx=row << 8 | (cols - 1))
    m.int10(0x0E5A, bx=0x07)
    err += [e for e in [tty_cell(m, mode, row, cols - 1, 0x5A, grey)] if e]
    if bda(m, 0x50, 2) != (row + 1) << 8:
        err.append('cursor %04X after the last column of row %d' % (bda(m, 0x50, 2), row))
    m.int10(0x0200, dx=last << 8 | 5)
    m.int10(0x0E58, bx=0x0F)
    m.int10(0x0200, dx=last << 8 | (cols - 1))
    n = len(m.engine.done)
    m.int10(0x0E51, bx=0x0F)
    m.int10(0x0E52, bx=0x0F)                            # wraps below the last row: the scroll
    done = [k for k, _ in m.engine.done[n:]]
    k = tty_engine_k(x * tty_bytes(bpp))
    want_blt = ['BitBLT'] * (1 if k == 1 else last * cell * k)
    if done != want_blt:
        err.append('the scroll ran %s, not %d BitBLT (the CPU fills the last row)' % (done[:3], len(want_blt)))
    for at in ((row - 1, cols - 1, 0x5A, grey), (last - 1, 5, 0x58, white), (last - 1, cols - 1, 0x51, white),
               (last, 0, 0x52, white), (last, 5, 0x20, white), (0, 0, 0x20, white)):
        err += [e + ' after the scroll' for e in [tty_cell(m, mode, *at)] if e]
    if bda(m, 0x50, 2) != last << 8 | 1:
        err.append('cursor %04X after the scroll, not %04X' % (bda(m, 0x50, 2), last << 8 | 1))
    if tty_regs(m) != regs:
        err.append('registers %s after the scroll, not %s' % (tty_regs(m), regs))
    return ['%03Xh: %s' % (mode, e) for e in err]


def t_int10_vesa_text(c: Ctx) -> str:
    """Issues #74 and #77: AH=0Eh draws in the VESA packed modes 100h, 101h, 103h, 105h, 107h and the
    direct colour modes 10Dh-117h, so DOS output is seen there (vga/gfx/vesa.inc). In each mode that
    fits 2 MB: "Hi" at the top left in colour 0Fh, every pixel of both cells the INT 43h glyph in the
    pixel of the DAC entry (the entry at 8 bits, else its colour packed by the mode's masks, tty_pixel),
    0 elsewhere, and the cursor after it; a cell whose lines lie in two 64 KB banks, in colour 07h;
    at the end of the last row the next character wraps and the text rows scroll up one row by engine
    BitBLTs, one where a scan line is one engine line, else one a line and piece, and a CPU fill
    (every cell checked moved up a row, the last row blank, the cursor on
    it); the caller's bank (4F05h), CR50, CR40, the keys and indexes back as found. Then with the
    engine stuck a scroll returns, the engine reset, and the cursor is on the last row. The other
    output calls: bios.vbe.output."""
    m = c.machine()
    err: list[str] = []
    for mode in TTY_MODES:
        if m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
            continue
        err += tty_text_mode(m, mode)
    m.int10(0x4F02, bx=0x110)
    last = bda(m, 0x84)
    m.int10(0x0200, dx=last << 8)
    m.engine.stuck = True
    m.int10(0x0E0A, bx=0x0F)
    if m.engine.stuck or bda(m, 0x50, 2) != last << 8:
        err.append('stuck engine: still stuck %s, cursor %04X' % (m.engine.stuck, bda(m, 0x50, 2)))
    m.int10(0x0003)
    check(not err, '; '.join(err[:6]))
    return '%d modes' % len(TTY_MODES)


def vesa_output_mode(m: Machine, mode: int) -> list[str]:
    """The checks of t_int10_vesa_output in one TTY_MODES mode, set on m."""
    err = []
    x, y, _, bpp, _, cell = VBE12_MODES[mode]
    cols, last = bda(m, 0x4A, 2), bda(m, 0x84)
    white, blue, green, yellow = (tty_pixel(m, i, bpp) for i in (0x0F, 0x01, 0x02, 0x0E))
    m.int10(0x4F05, bx=0, dx=1)                         # the caller's bank 1
    regs = tty_regs(m)
    # AH=09h: background BH; CX cells to the right, on into the next row; the cursor stays
    for r in range(8):
        m.int10(0x0200, dx=r << 8)
        m.int10(0x0941 + r, bx=0x010F, cx=cols)         # row r: 'A' + r in white on blue
    m.int10(0x0200, dx=8 << 8 | (cols - 1))
    m.int10(0x095A, bx=0x010F, cx=2)
    err += [e for e in (tty_cell(m, mode, 3, cols - 1, 0x44, white, blue), tty_cell(m, mode, 8, cols - 1, 0x5A, white, blue),
                        tty_cell(m, mode, 9, 0, 0x5A, white, blue), tty_cell(m, mode, 9, 1, 0, white)) if e]
    if bda(m, 0x50, 2) != 8 << 8 | (cols - 1):
        err.append('cursor %04X after AH=09h, not %04X' % (bda(m, 0x50, 2), 8 << 8 | (cols - 1)))
    # AH=08h: the code of the cell at the cursor, a pixel set when not 0 (B08-5: on blue every pixel is
    # set, glyph DBh); a blank cell matches glyph 00h
    m.int10(0x0200, dx=12 << 8 | 7)
    m.int10(0x0943, bx=0x000F, cx=1)
    got = m.int10(0x0800)['ax']
    m.int10(0x0200, dx=2 << 8 | 7)
    onblue = m.int10(0x0800)['ax']
    m.int10(0x0200, dx=12 << 8)
    blank = m.int10(0x0800, bx=0x0300)['ax']
    if (got, onblue, blank) != (0x0843, 0x08DB, 0x0800):
        err.append('AH=08h returned %04X on "C", %04X on "C" on blue and %04X on a blank cell, not 0843, 08DB '
                   'and 0800' % (got, onblue, blank))
    m.int10(0x0600, bx=0x0000, cx=12 << 8, dx=12 << 8 | (cols - 1))
    # AH=06h/07h on a window of rows 1-6 across the middle column, where a scan line of two engine
    # lines splits (tty_engine_k)
    left, right = cols // 2 - 2, cols // 2 + 1
    m.int10(0x0602, bx=0x0200, cx=1 << 8 | left, dx=6 << 8 | right)        # up 2, new lines green
    for row, code, fg, bg in ((1, 0x44, white, blue), (4, 0x47, white, blue), (5, 0, white, green),
                              (6, 0, white, green), (0, 0x41, white, blue), (7, 0x48, white, blue)):
        for col in (left, right):
            err += [e + ' after AH=06h' for e in [tty_cell(m, mode, row, col, code, fg, bg)] if e]
    err += [e + ' after AH=06h' for e in [tty_cell(m, mode, 1, left - 1, 0x42, white, blue),
                                          tty_cell(m, mode, 1, right + 1, 0x42, white, blue)] if e]
    m.int10(0x0701, bx=0x0E00, cx=1 << 8 | left, dx=6 << 8 | right)        # down 1, new line yellow
    for row, code, fg, bg in ((1, 0, white, yellow), (2, 0x44, white, blue), (6, 0, white, green)):
        err += [e + ' after AH=07h' for e in [tty_cell(m, mode, row, left, code, fg, bg)] if e]
    m.int10(0x0600, bx=0x0000, cx=10 << 8, dx=11 << 8 | (cols - 1))        # AL = 0: the window blank
    err += [e + ' after AH=06h AL=0' for e in [tty_cell(m, mode, 10, 0, 0, white), tty_cell(m, mode, 11, cols - 1, 0, white)] if e]
    # AH=13h: CR and LF act, the attribute bytes (AL = 3) and the cursor after the string
    m.mu.mem_write(0x8000, b'J\x0eK\x0f\r\nL\x0e')
    m.int10(0x1303, bx=0x0000, cx=5, dx=14 << 8 | 3, es=0x0800, bp=0)
    err += [e + ' after AH=13h' for e in (tty_cell(m, mode, 14, 3, 0x4A, yellow), tty_cell(m, mode, 14, 4, 0x4B, white),
                                          tty_cell(m, mode, 15, 0, 0x4C, yellow)) if e]
    if bda(m, 0x50, 2) != 15 << 8 | 1:
        err.append('cursor %04X after AH=13h, not 0F01' % bda(m, 0x50, 2))
    # AH=0Ch/0Dh: the pixel's bytes, read back; nothing past video memory
    m.int10(0x0C0E, cx=x - 1, dx=y - 1)
    a = ((y - 1) * x + x - 1) * tty_bytes(bpp)
    m.sync()
    if int.from_bytes(m.vram[a:a + tty_bytes(bpp)], 'little') != yellow:
        err.append('AH=0Ch: the last pixel is not colour 0Eh')
    for cx, dx, want in ((x - 1, y - 1, 0x0D0E), (0, 0xFFFF, 0x0D77)):
        got = m.int10(0x0D77, cx=cx, dx=dx)['ax']
        if got != want:
            err.append('AH=0Dh at %d,%d returned %04X, not %04X' % (cx, dx, got, want))
    # AH=05h: one page, the CRTC start (4F07h's) left alone
    m.int10(0x4F07, bx=0, cx=0, dx=1)
    start = tuple(m.r['crtc'].get(i, 0) for i in (0x0C, 0x0D, 0x69))
    m.int10(0x0501)
    if bda(m, 0x62) != 0 or tuple(m.r['crtc'].get(i, 0) for i in (0x0C, 0x0D, 0x69)) != start:
        err.append('AH=05h AL=1: page %d, CR0C/0D/69 %s, not 0 and %s' % (
            bda(m, 0x62), tuple(m.r['crtc'].get(i, 0) for i in (0x0C, 0x0D, 0x69)), start))
    m.int10(0x4F07, bx=0, cx=0, dx=0)
    if tty_regs(m) != regs:
        err.append('registers %s after the calls, not %s' % (tty_regs(m), regs))
    return ['%03Xh: %s' % (mode, e) for e in err]


def t_int10_vesa_output(c: Ctx) -> str:
    """Issue #74, Q-2026-11-25-6: with ModeAttributes D2 = 1 the other output calls draw in the VESA
    packed and direct colour modes as in mode 13h (vga/gfx/vesa.inc), in each mode that fits 2 MB:
    AH=09h in colour BL on background BH, CX cells on into the next row, the cursor kept; AH=08h
    the code of a cell, 00h on a blank one; AH=06h up 2 and AH=07h down 1 on a window across the
    middle column (the engine lines split there in the modes of two engine lines a scan line), the
    new lines in colour BH, the cells beside the window kept, AL = 0 blanks the window; AH=13h with
    attribute bytes, CR and LF, the cursor after it; AH=0Ch/0Dh at the last pixel (in a direct
    colour mode the DAC entry found back from the pixel), AH=0Dh past video memory AL as given;
    AH=05h one page and the CRTC start of 4F07h kept; the caller's bank, CR50, CR40, the keys and
    indexes back as found."""
    m = c.machine()
    err: list[str] = []
    n = 0
    for mode in TTY_MODES:
        if m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
            continue
        n += 1
        err += vesa_output_mode(m, mode)
    m.int10(0x0003)
    check(not err, '; '.join(err[:6]))
    return '%d modes' % n


def vesa_scroll_case(m: Machine, rows: int, cols: int, fault: Callable[[], None] | None = None) -> tuple[bool, int, bool]:
    """AX=0601h over rows x cols cells from the top left in the VESA mode set on m, video memory A5h
    first: -> (memory unchanged, engine commands it wrote, engine still stuck). fault runs just before
    the call."""
    m.sync()
    m.vram[:] = b'\xA5' * len(m.vram)
    m.reload_window()
    n = m.ge_cmds
    if fault:
        fault()
    m.int10(0x0601, bx=0x0700, cx=0, dx=(rows - 1) << 8 | (cols - 1))
    m.sync()
    return m.vram.count(0xA5) == len(m.vram), m.ge_cmds - n, m.engine.stuck


def t_int10_vesa_scroll(c: Ctx) -> str:
    """The VESA scroll where the engine does not move the lines (s3-trio64/gfx/vesascroll.inc, issue #331). The
    window is left as it was, on purpose, when no CR50 width divides the line (4F06h 1000 pixels in
    101h: no engine command, memory unchanged) and when the window reaches past video memory (1 MB,
    4096 bytes a line, which 4F06h refuses there (VBE-62) and a program writes into CR13/CR51
    itself; 256 lines: the whole screen; a window of rows 0-9, inside it, does scroll). In
    117h (2048 bytes a line, two engine lines of 1024) an engine stuck after the first piece of the
    first line: the call returns, the engine is reset, and the bank, CR50, CR40 and the S3 keys are
    as before. features.md: the CPU does the clear's work, not the scroll's."""
    saved = Machine.vram
    try:
        Machine.vram = 2
        m = c.machine()
        m.int10(0x4F02, bx=0x101)
        r = m.int10(0x4F06, bx=0, cx=1000)
        check(r['ax'] == 0x004F and r['bx'] == 1000, '4F06h 1000 pixels in 101h: AX %04X BX %d' % (r['ax'], r['bx']))
        regs = tty_regs(m)
        kept, cmds, _ = vesa_scroll_case(m, 30, 80)
        check(kept and cmds == 0 and tty_regs(m) == regs, '1000 bytes a line (no CR50 width divides it): '
              'memory kept %s, %d engine commands, registers %s, before %s' % (kept, cmds, tty_regs(m), regs))
        m.int10(0x4F02, bx=0x117)
        regs = tty_regs(m)
        kept, cmds, _ = vesa_scroll_case(m, 48, 128)
        check(not kept and cmds > 2, '117h with the engine working: memory kept %s, %d engine commands, '
              'expected a line in pieces' % (kept, cmds))
        write = m.engine.write
        blts: list[int] = []

        def stick(mm: Any, port: int, size: int, val: int) -> None:
            write(mm, port, size, val)
            if port == 0x9AE8 and (val >> 13) == 6:     # a BitBLT: stuck after the first one
                blts.append(val)
                mm.engine.stuck = True
        m.engine.write = stick  # type: ignore[method-assign, assignment]
        kept, cmds, stuck = vesa_scroll_case(m, 48, 128)
        m.engine.write = write  # type: ignore[method-assign]
        check(len(blts) == 1 and not stuck and tty_regs(m) == regs, '117h, the engine stuck after the first '
              'piece: %d BitBLTs, still stuck %s, registers %s, before %s' % (len(blts), stuck, tty_regs(m), regs))
        Machine.vram = 1
        m = c.machine()
        m.int10(0x4F02, bx=0x101)
        r = m.int10(0x4F06, bx=0, cx=4096)
        check(r['ax'] == 0x014F, '4F06h 4096 pixels at 1 MB (480 lines do not fit, VBE-62): AX %04X' % r['ax'])
        cr = m.r['crtc']                                # so a program writes the offset 200h itself
        cr[0x13], cr[0x51], cr[0x43] = 0x00, (cr.get(0x51, 0) & ~0x30) | 0x20, cr.get(0x43, 0) & ~0x04
        r = m.int10(0x4F06, bx=1)
        check(r['ax'] == 0x004F and r['bx'] == 4096 and r['dx'] * 4096 <= len(m.vram),
              '4F06h get after CR13/CR51 = offset 200h at 1 MB: AX %04X BX %d DX %d' % (r['ax'], r['bx'], r['dx']))
        kept, cmds, _ = vesa_scroll_case(m, 30, 80)
        check(kept and cmds == 0, 'a window past video memory (1 MB, 4096 bytes a line, 30 rows): memory kept %s, '
              '%d engine commands' % (kept, cmds))
        kept, cmds, _ = vesa_scroll_case(m, 10, 80)
        check(not kept and cmds > 0, 'rows 0-9 inside video memory (1 MB, 4096 bytes a line): memory kept %s, '
              '%d engine commands' % (kept, cmds))
    finally:
        Machine.vram = saved
    return 'no width: kept; past memory: kept; 117h stuck after one piece: reset'


def vram_a5(m: Machine) -> None:
    """All of video memory to A5h, the packed window too."""
    m.sync()
    m.vram[:] = b'\xA5' * len(m.vram)
    m.reload_window()


def engine_state(m: Machine) -> tuple[int, int, int]:
    """CR50, 4AE8h and CR40 bit 0: what the engine clear changes and must put back."""
    return m.r['crtc'].get(0x50, 0), m.advfunc, m.r['crtc'].get(0x40, 0) & 1


def engine_clear_stuck(c: Ctx) -> int:
    """t_engine_clear with the engine stuck: in 101h, 111h and the planar 102h and 104h, with 1, 2
    and 4 MB, 4F02h returns with all of memory 0 (the CPU clear), no fill done, the engine reset, and
    CR6A, CR50, 4AE8h and CR40 bit 0 as a set of the same mode with the engine working leaves them.
    Returns the mode sets."""
    sets = 0
    for mb in (1, 2, 4):
        Machine.vram = mb
        m = c.machine()
        for mode in (0x101, 0x102, 0x104, 0x111):
            if m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
                continue
            want = engine_state(m) + (m.r['crtc'].get(0x6A, 0),)
            m.int10(0x0003)
            vram_a5(m)
            m.engine.stuck = True
            n = len(m.engine.done)
            m.int10(0x4F02, bx=mode)
            m.sync()
            nz = len(m.vram) - m.vram.count(0)
            got = engine_state(m) + (m.r['crtc'].get(0x6A, 0),)
            check(nz == 0 and not m.engine.stuck and len(m.engine.done) == n and got == want,
                  'stuck engine, %d MB %03Xh: %d bytes not 0, engine still stuck: %s; CR50, 4AE8h, CR40 bit 0, '
                  'CR6A %s, with the engine working %s' % (mb, mode, nz, m.engine.stuck, got, want))
            sets += 1
            m.int10(0x0003)
    return sets


def t_engine_clear(c: Ctx) -> str:
    """MODE-151, issue #72: 4F02h clears video memory with one graphics engine fill. For every VESA
    graphics mode of VBE12_LISTED, with 1, 2 and 4 MB, from A5h in all of memory: a set that clears
    leaves memory all 0 after exactly one fill, and CR50, 4AE8h and CR40 bit 0 as a set of the same
    mode with bit 15 (keep memory) leaves them, which runs no fill and keeps the A5h. Then with the
    engine stuck (engine.py; engine_clear_stuck): the set returns, memory is 0 all the same (the CPU
    clear), the engine was reset (42E8h), and CR6A, CR50, 4AE8h and CR40 bit 0 are as with it working,
    in 101h, 111h, 102h and 104h with 1, 2 and 4 MB."""
    saved = Machine.vram
    sets = 0
    try:
        for mb in (1, 2, 4):
            Machine.vram = mb
            m = c.machine()
            for mode in VBE12_LISTED:
                if VBE12_MODES[mode][2] == 0:
                    continue                            # a text mode: the 32 KB buffer, by the CPU
                vram_a5(m)
                n = len(m.engine.done)
                if m.int10(0x4F02, bx=mode)['ax'] != 0x004F:
                    continue                            # does not fit in mb MB
                sets += 1
                m.sync()
                nz = len(m.vram) - m.vram.count(0)
                check(nz == 0 and len(m.engine.done) == n + 1, '%d MB %03Xh: %d bytes not 0, %d fills'
                      % (mb, mode, nz, len(m.engine.done) - n))
                after = engine_state(m)
                vram_a5(m)
                m.int10(0x4F02, bx=mode | 0x8000)
                m.sync()
                kept = m.vram.count(0xA5) == len(m.vram)
                check(kept and len(m.engine.done) == n + 1 and engine_state(m) == after,
                      '%d MB %03Xh: CR50, 4AE8h, CR40 bit 0 %s after the clear, %s with bit 15 (memory kept: %s)'
                      % (mb, mode, after, engine_state(m), kept))
            m.int10(0x0003)
        stuck = engine_clear_stuck(c)
    finally:
        Machine.vram = saved
    return '%d mode sets, each one fill; stuck engine: the CPU clear in %d' % (sets, stuck)


def t_vbe_pm(c: Ctx) -> str:
    """4F10h, VBE/PM 1.0 (VBE-92, VBE-133 to VBE-136; VBEPM 3.2; vga/vbe/pm.inc): the capabilities, set and get
    of each state through SR0D bits 7-4 (T32/64 SR0D: bits 5-4 HSYNC, 7-6 VSYNC, 01b held at 0), the
    refusals, the keys and indexes as found. The state lasts (VBE-135, MODE-150; issue #365): after
    Standby, Suspend and Off, AH=00h 03h, 83h, 12h, 13h, 4F02h 0101h and 8103h (with Off every VESA mode
    too), AH=12h BL=36h AL=01h and 00h, AX=1114h and AX=1C02h leave SR0D as it was, all eight bits, and
    BL=02h returns the state; a refused 4F02h 017Fh too."""
    m = c.machine()
    seq = m.r['seq']
    regs = dict(cx=0x1234, dx=0x5678, si=0x9ABC, di=0x0010, bp=0xDEF0, es=0x0900)

    def keys() -> tuple[int, ...]:                      # SR08 bits 7-4 are reserved (the Trio64 model reads 4h)
        k = s3_keys(m)
        return (k[0] & 0x0F, *k[1:])

    def call(bx: int) -> dict[str, int]:
        before = keys()
        r = int10x(m, 0x4F10, bx=bx, cx=regs['cx'], dx=regs['dx'], si=regs['si'], di=regs['di'], bp=regs['bp'],
                   es=regs['es'])
        wrong = ['%s %04X' % (k, r[k]) for k, v in regs.items() if r[k] != v]
        check(not wrong, '4F10h BX=%04X changed %s' % (bx, ', '.join(wrong)))
        check(keys() == before, '4F10h BX=%04X: the S3 keys or indexes %s, not %s' % (bx, keys(), before))
        return r

    r = call(0x0000)
    check((r['ax'], r['bx']) == (0x004F, 0x0710), 'BL=00h: AX %04X BX %04X, expected 004Fh 0710h' % (r['ax'], r['bx']))
    seq[0x0D] = 0x03                                    # bits 3-0 (feature connector, LPB) must be kept
    for bh, sync in ((0x01, 0x10), (0x02, 0x40), (0x04, 0x50), (0x00, 0x00)):
        r = call(bh << 8 | 1)
        check((r['ax'], r['bx']) == (0x004F, bh << 8 | 1), 'BL=01h BH=%02X: AX %04X BX %04X' % (bh, r['ax'], r['bx']))
        check(seq.get(0x0D, 0) == sync | 0x03, 'BL=01h BH=%02X: SR0D %02X, expected %02X'
              % (bh, seq.get(0x0D, 0), sync | 0x03))
        r = call(0xFF02)
        check((r['ax'], r['bx']) == (0x004F, bh << 8 | 2), 'BL=02h after BH=%02X: AX %04X BX %04X' % (bh, r['ax'], r['bx']))
    for sr, bh in ((0x23, 0x01), (0x83, 0x02), (0xA3, 0x04)):    # what a program wrote itself, HSYNC or VSYNC = 1
        seq[0x0D] = sr
        r = call(0xFF02)
        check(r['bx'] >> 8 == bh, 'BL=02h with SR0D %02X: BH %02X, expected %02X' % (sr, r['bx'] >> 8, bh))
    seq[0x0D] = 0x13
    for bx in (0x0301, 0x0801, 0x1001, 0xFF01, 0x0003, 0x0080, 0x00FF):
        r = call(bx)
        check((r['ax'], r['bx']) == (0x014F, bx), 'BX=%04X: AX %04X BX %04X, expected 014Fh' % (bx, r['ax'], r['bx']))
        check(seq.get(0x0D, 0) == 0x13, 'BX=%04X refused: SR0D %02X, not 13h' % (bx, seq.get(0x0D, 0)))
    seq[0x0D] = 0x03
    m.int10(0x1C01, cx=7, es=0x3000)                    # a state to restore with AX=1C02h
    vesa = sorted(set(FIFO_M) | {0x109, 0x10A, 0x10B, 0x10C})
    short = [('AH=00h %02Xh' % a, a, 0, 0) for a in (0x03, 0x83, 0x12, 0x13)] + [
        ('4F02h %04Xh' % b, 0x4F02, b, 0) for b in (0x0101, 0x8103, 0x017F)] + [
        ('AH=12h BL=36h AL=%02Xh' % a, 0x1200 | a, 0x36, 0) for a in (1, 0)] + [
        ('AX=1114h', 0x1114, 0, 0), ('AX=1C02h', 0x1C02, 0, 7)]
    n = 0
    for bh, sync in ((0x01, 0x10), (0x02, 0x40), (0x04, 0x50)):
        call(bh << 8 | 1)
        steps = short + ([('4F02h %04Xh' % v, 0x4F02, v, 0) for v in vesa] if bh == 4 else [])
        for name, ax, bx, cx in steps:
            r = m.int10(ax, bx=bx, cx=cx, es=0x3000 if ax == 0x1C02 else 0)
            check(bx != 0x017F or r['ax'] & 0xFFFF != 0x004F, '4F02h 017Fh accepted')
            check(seq.get(0x0D, 0) == sync | 0x03, '%s after state %02Xh: SR0D %02X, expected %02X as before'
                  ' (MODE-150, VBE-135)' % (name, bh, seq.get(0x0D, 0), sync | 0x03))
            r = call(0xFF02)
            check(r['bx'] >> 8 == bh, '%s: BL=02h returns BH %02X, expected %02X (VBE-135)' % (name, r['bx'] >> 8, bh))
            n += 1
    call(0x0001)
    m.int10(0x0003)
    return 'states 07h set and read back, refusals, each state through %d calls' % n


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.vbe.functions', t_vbe, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.modes', t_vbe_modes, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.planar_output', t_planar_output, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.s3_mode_numbers', t_vbe_s3_numbers, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.window_function', t_vbe_winfunc, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.state', t_vbe_state, 'vbe s3 emu cleanroom clean'),
    ('bios.vbe.pm', t_vbe_pm, 'vbe s3 emu cleanroom clean'),
    ('bios.vbe.ddc', t_vbe_ddc, 'vbe s3 call emu cleanroom clean'),
    ('bios.vbe.ddc_faults', t_vbe_ddc_more, 'vbe s3 765 call emu cleanroom clean'),
    ('bios.vbe.fifo_m', RomTest(t_vbe_fifo_m), 'rom emu cleanroom clean'),
    ('bios.vbe.tty', t_int10_vesa_text, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.output', t_int10_vesa_output, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.scroll', t_int10_vesa_scroll, 'vbe emu vram cleanroom clean'),
    ('bios.vbe.engine_clear', t_engine_clear, 'vbe s3 emu vram cleanroom clean'),
]
