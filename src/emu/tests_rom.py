"""tests_rom.py - rom.image, rom.post: the ROM image and its POST.

rom.image: the 32 KB image as built (header, checksum, the MCLK build option, the DMT
timings its generator uses); rom.post: what the ROM does when the system BIOS calls it at
C000:0003 (the chip wake-up, memory sizing, clocks, the sign-on, warm boots, board variants).

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  rom.image.header
      55AAh, 32 KB size byte, byte sum 00h, a PCIR structure (vendor
      5333h, class 030000h VGA, image length = size byte, code type 0, last
      image), and the same 32 KB image in every 32 KB block of the
      file (ROM-4: twice in 64 KB, so a board may map either half)
  rom.image.unchanged_by_post
      the image sum is still 00h after POST (the ROM is not written,
      ROM-6)
  rom.image.driver_reads
      what the Windows 98 SE S3 driver reads (issue #367): the mode list at 4F00h's
      VideoModePtr ends in FFFFh twice and its 200 bytes lie in the image (VBE-132); no
      text of 3 or more characters in the first 320 bytes but the PCIR structure and the
      IBM mark at 1Eh (ROM-14; the mark allowed by ROM-9 and ROM-10, decision ROM-IBM,
      and outside ROM-14 by the owner's reading, #415)
  rom.image.mclk_build
      build.py --mclk (make MCLK=): the POST-23 examples 50, 54.9, 60, 69.8 and 70 MHz each
      build an image whose POST loads the SR10/SR11 of that table and signs on with the
      clock, SRA bit 7 (2-MCLK CPU writes) after POST and after mode 12h 1 at every clock
      (issue #186, decision SRA7-ALL), the FIFO M of 105h (2 MB) after 4F02h that
      clock's (MODE-137); 49.9 and 70.1 MHz are refused (POST-22), so are 55,
      56 and 57 MHz (POST-23, MCLK-SKIP).
      Needs NASM and build/fonts (make fonts): without them a SKIP, a FAIL on our ROM
  rom.image.cr68_build
      build.py --board without the CR68 write, with --cr68-timing N (make profile-rom
      CR68_TIMING=N) and the profile's build.s3.trio64.cr68_timing=N (issue #505), with
      --hardcode-cr68 (HARDCODE_CR68=1) and build.s3.trio64.hardcode_cr68=1 (issue #435), and
      their format 2 keys build.cr68_timing and build.hardcode_cr68, the 764 and the 765 image
      from a profile whose s3.trio64.cr68 (format 2: cr68) line is a strap: POST's only CR68
      writes set bits 3-0 to N (--hardcode-cr68: bits 3-2 to 00b) and keep the other bits as
      strapped, for several straps; no CR37 write; no CR68 write in modes 03h and 101h after
      POST (MODE-150); CR58 bit 7 = 0 (POST-18, decision CR68-BOARD). Without them POST writes
      no CR68. A timing that is not a hex nibble, and both inputs together, are refused. Needs
      NASM and build/fonts (make fonts): without them a SKIP
  rom.image.sra7_build
      build.py --sra7 on|off and a --board profile's build.s3.trio64.sra7=on|off (make profile-rom
      SRA7=, issue #467): SRA bit 7 after POST and after modes 12h and 13h is as asked at
      50.11 and 69.8 MHz, --sra7 auto and no option keep the default (on), --sra7 replaces
      the profile's key, and build.py says the bit is not the default; build.s3.trio64.sra7=yes is
      refused. Needs NASM and build/fonts (make fonts): without them a SKIP
  rom.image.layers
      generic code touches no extension register: both images built from this source with
      build.py --symbols, POST and the calls of romcompare.py in a mode of each kind; every
      access to CR2D and up, SR08 and up, 46E8h, 102h, 4AE8h or an engine port is put on the
      innermost routine on the call stack that is no access helper (layercheck.py), and none
      may lie in a file of Layer: generic (src/rom/CLAUDE.md, "Layers").
      Needs NASM and build/fonts (make fonts): without them a SKIP
  rom.image.listing
      build.py --listing and --map (make coverage, issue #394): for both images every byte
      the NASM listing lists is the image's (but the checksum and PCI IDs build.py writes),
      and codemap.py's code from it lies in .text, below modedata, with the header's
      55AAh and size byte as data and its jump at 03h as code.
      Needs NASM and build/fonts (make fonts): without them a SKIP
  rom.image.dmt_timings
      the DMT timings of vesaparm.py (DMT_* and the graphics modes using them) and of
      VBE12_MODES against dmt113.py, the fixture typed in from VESA DMT 1.13: pixel clock,
      porches with the borders, sync, totals, polarities; and the fixture's own sums
  rom.post.wake_and_return
      the init runs code and returns to the caller's far call; before
      its first register write it wakes the chip with the 46E8h
      sequence (10h, 102h = 01h, 08h) and, on this board, no 3C3h write;
      it returns with 3C4h/3CEh/3D4h = 04h/06h/0Fh (CONV-14); a ROM that
      hooks INT 10h and then hangs fails POST (the negative control)
  rom.post.signon
      mode 03h set first (AH=00h, POST-34), then the sign-on message
      on the INT 10h teletype (AH=0Eh), three lines: the chip part and the
      version a.b.c; the chip family, its revision, the memory size and type,
      the MCLK and the DRAM timing (CR68) read from the chip; the build,
      reinVGA-<a.b.c>-<SHA>
  rom.post.signon_chips
      the sign-on names the 86C764X (CR2F 20h) and 86C764-P (02h) of the
      card runs, "86C764" for any other Trio64 CR2F, the Trio32, and "chip ID"
      with CR2D:CR2E for an unknown chip (issue #109)
  rom.post.signon_timing
      the sign-on's chip line ends with the DRAM timing of the strapping, CR68
      bits 3-0, for each of the 16 values; POST does not write CR68 (POST-18)
  rom.post.memsize
      1 MB and 2 MB EDO, 2 MB and 4 MB fast page cards: POST sets CR36 bits 7-5 to the
      size (110b, 100b, 000b) and the sign-on shows it; on 1 MB the 2 MB pages wrap; SRA
      bit 6 is set only on fast page while 4 MB is tried, and stays 1 only with 4 MB,
      also when SRA = C0h before POST (a warm boot; EDO clears it, POST-17); the same
      size on 1, 2 and 4 MB when a warm boot left CR53 = 10h or 4AE8h bit 5 = 1 (#330)
  rom.post.memsize_bank
      (emulator only) POST after a warm boot that left bank 31 or 63 in the old bank fields
      (CR35, CR51): the card's size still found (issue #355)
  rom.post.memsize_none
      (emulator only) POST on 2 MB EDO and 4 MB fast page cards whose memory keeps nothing
      or only 512 KB (Machine.fitted): no size holds, and the ROM stays installed as on a
      1 MB card of the same type (POST-62, A-5c; A-5b): it returns, CR36 bits 7-5 = 110b,
      INT 10h, 1Fh and 43h hooked as there, the size byte unchanged, the same sign-on, no
      speaker, 4F00h TotalMemory = 16, and the mode sets of AH=00h and 4F02h return and
      program what they do on the 1 MB card (issue #369)
  rom.post.pci_address
      POST with AX = 0050h, an empty slot: CR59/CR5A left as found; with
      AX = 0048h, the card: CR5A bits 6-0 cleared, bit 7 kept (POST-1, POST-11);
      the PCI command word 0020h or 0001h becomes 0023h or 0003h, written as a
      word (never the status word), 0003h and an empty slot not written (POST-9)
  rom.post.warm_boot_state
      POST after a warm boot left the POST-36 registers dirty and the locks open:
      each row of spec A after it (POST-36b to y), the locks (POST-8), CR58 bits
      7, 4, 3 = 0 (POST-13; bit 7 POST-18), 4AE8h = 0 (POST-31), MISC bit 3 = 0
      during the MCLK load (POST-26), no write to CR36 bits 4-0, CR37, CR68, CR6D
      and above (POST-36z, POST-18, CONV-11), INT 42h = the system BIOS's INT 10h, INT 6Dh = ours (TAB-30)
  rom.post.board_3c3
      a board whose setup register is 3C3h (CR65 = 04h, the chip
      asleep until 3C3h bit 0 = 1; DSP-3364P, issue #58): POST adds
      3C3h = 01h after the 46E8h sequence and reaches the sign-on, and
      AH=12h BL=32h AL=01h, 00h and BL=35h AL=02h, 03h turn the chip
      off and on again (issue #143)
  rom.post.dram_init
      (emulator only) before POST's first video memory write: mode 03h's timing runs (MISC bit
      0 = 1, CR17 bit 7 = 1, CR11 bit 6 = 0, CR3A bit 2 = 0) and at least three complete
      blanking periods (3DAh bit 0 = 0, 1, 0) have passed since the last write to CR00-CR18 or
      CR3A: eight CAS-before-RAS refresh cycles at three a line (POST-41, decision A-1, issue
      #388); with 3DAh bit 0 stuck at 1 the wait ends after 65536 reads and the size is found
  rom.post.power_up_delay
      POST waits 2 to 5 ms of machine time before its first access to the chip (the 46E8h
      wake-up), with PIT channel 0 in mode 3 and in mode 2 (POST-41)
  rom.post.mclk_pause
      POST waits at least 250 us after the MCLK load (SR15 bit 0 back to 0) before its
      next OUT that is not to the PIT, with PIT channel 0 in mode 3 and in mode 2
      (POST-29; project choice, issue #182: open question 6 found no wait needed, so the
      pause is our margin)
  rom.post.dclk_pll_dead
      a board whose pixel clock PLL does not run after power-on (Machine.dclk_dead, the
      Hercules Terminator 64, issue #182): POST powers the DCLK PLL down for at least 10 ms
      and up again, at least 10 ms before its next access, before the MCLK load, and leaves
      mode 03h with its attribute palette and DAC loaded and a running display
      (post_dclk_pll, project choice)
  rom.post.dclk_load
      The pixel clock PLL gets no setting but a valid one or the mode's own from SR12/SR13 (issue
      #320). With SR15 bit 1 = 1 a MISC write with clock select 11b loads SR12/SR13 into the PLL
      (T64-PLL-1, POST-24). POST leaves them at a valid setting while MISC selects a fixed clock, and
      every VESA mode set that selects 11b has written the mode's own SR12/SR13 when it writes MISC
      (MODE-121), here from 00h/00h, what POST left there before the fix.
  rom.post.engine_busy
      a warm boot that finds the graphics engine busy: POST loads the MCLK only once it is
      idle; an engine that never goes idle is reset first, and POST goes on (project choice)
  rom.post.trio64vplus
      86c765_*.vbi on the Trio64V+ model (CR2F 40h, 41h, 54h; CR6F bit 0 = 0 and 1, never
      read by POST, #267): 3C3h = 01h after the unlock (POST-46), CR65 bits 4-3 and CR66
      bit 3 cleared, bit 3 before bit 7 (POST-50 d, e), the sign-on names the chip and
      1-cycle EDO (POST-44, POST-47); on a Trio64 model CR65 bit 2 kept, and the 3C3h write
      only from an image whose profile has HAS_3C3_WAKE (86c765_*.vbi, suite group 765_on_764)
  rom.post.no_sound
      POST makes no sound: no 61h write with the speaker data bit set
  rom.post.signon_hold
      POST holds the sign-on about 4 s (73 x 65536 PIT clocks on
      channel 2, 4.01 s) before it returns
  rom.post.second_init
      a second init call (INT 10h ours) runs the whole POST again: the
      MCLK, SRD = 00h, mode 03h, the sign-on (POST-27, POST-34), but
      no second INT 10h hook and no second hold; after a warm reset
      (INT 10h the system BIOS's again) the init runs as a first call
"""
from __future__ import annotations
import os, re, struct, subprocess, sys, tempfile
from typing import Any, Callable

from dmt113 import DMT
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_AX
from vgaemu import CHIPS, Machine, chip_ids
from testkit import (Ctx, FIFO_M, FIFO_M_VPLUS, IMAGE, REPO, Recorder, RomCtx, RomTest, Skip, TestFn, VBE12_MODES, check, rom_has,
                     fifo_cr54, need_nasm)


def pcir(rom: bytes) -> int:
    return struct.unpack_from('<H', rom, 0x18)[0]


def t_header(c: RomCtx) -> None:
    """55AAh, 32 KB size byte, byte sum 00h, a PCIR structure (vendor 5333h, class 030000h VGA,
    image length = size byte, code type 0, last image), and the same image in every 32 KB block of the file (ROM-4)."""
    rom = c.rom
    check(rom[:2] == b'\x55\xAA', 'no 55AAh signature')
    check(rom[2] * 512 == IMAGE, 'size byte %02Xh, expected 40h (32 KB)' % rom[2])
    check(sum(rom) & 0xFF == 0, 'byte sum is %02Xh, not 00h' % (sum(rom) & 0xFF))
    p = pcir(rom)
    check(p % 4 == 0 and p + 0x18 <= IMAGE and rom[p:p + 4] == b'PCIR',
          'no DWORD-aligned PCIR structure at %04Xh' % p)
    check(struct.unpack_from('<H', rom, p + 0x0A)[0] == 0x18, 'PCIR length is not 18h')
    check(struct.unpack_from('<H', rom, p + 4)[0] == 0x5333,
          'PCIR vendor %04Xh, not 5333h (S3)' % struct.unpack_from('<H', rom, p + 4)[0])
    check(rom[p + 0x0D:p + 0x10] == b'\x00\x00\x03',
          'PCIR class code bytes %s, not 00 00 03 (VGA, 030000h, ROM-2)' % rom[p + 0x0D:p + 0x10].hex(' '))
    check(struct.unpack_from('<H', rom, p + 0x10)[0] == rom[2],
          'PCIR image length %04Xh, the size byte says %02Xh'
          % (struct.unpack_from('<H', rom, p + 0x10)[0], rom[2]))
    check(rom[p + 0x14] == 0, 'PCIR code type %02Xh, not 00h (x86)' % rom[p + 0x14])
    check(rom[p + 0x15] & 0x80, 'PCIR indicator %02Xh: not the last image' % rom[p + 0x15])
    blocks = [c.data[o:o + IMAGE] for o in range(0, len(c.data), IMAGE)]
    check(len(c.data) % IMAGE == 0 and all(b == rom for b in blocks),
          'the %d KB file does not hold the image in every 32 KB block (ROM-4): blocks %s differ'
          % (len(c.data) // 1024, [i for i, b in enumerate(blocks) if b != rom]))
    c.note('%d KB file, PCIR at %04Xh, IDs %04X:%04X'
           % (len(c.data) // 1024, p, *struct.unpack_from('<HH', rom, p + 4)))


def t_driver_reads(c: RomCtx) -> str:
    """What the Windows 98 SE S3 Trio32/64 display driver reads in the image (issue #367). VBE-132: after
    4F00h the FFFFh that ends the list at VideoModePtr is followed at once by a second FFFFh, and the
    200 bytes from VideoModePtr lie inside the 32 KB image (the driver copies 200 bytes and takes the
    words between the first and the second FFFFh as its mode list). ROM-14: the first 320 bytes name no
    board maker or board: no run of 3 or more printable characters there outside the PCI data
    structure (whose 'PCIR' and vendor ID 5333h read 'PCIR3S') but "IBM" at 1Eh, Ferraro Table 9.23's
    mark, which ROM-9 allows there and ROM-10 makes the one exception to "no BIOS vendor name" (decision
    ROM-IBM, the answer to Q-2026-12-13-1); ROM-14 is read as not covering it, IBM being no maker of
    these boards (owner, 17 December 2026, #415)."""
    m, _ = c.hooked()
    m.mu.mem_write(0x30000, bytes(512))
    r = m.int10(0x4F00, es=0x3000)
    check(r['ax'] & 0xFFFF == 0x004F, '4F00h returned AX = %04Xh' % (r['ax'] & 0xFFFF))
    off, seg = struct.unpack_from('<HH', m.mem(0x3000E, 4))
    check(seg == 0xC000 and off + 200 <= IMAGE, 'VideoModePtr %04X:%04X: the 200 bytes from it are not all in '
          'the image (VBE-132)' % (seg, off))
    words = struct.unpack_from('<100H', c.rom, off)
    end = words.index(0xFFFF)
    check(words[end + 1] == 0xFFFF, "the word after the list's FFFFh is %04Xh, not FFFFh (VBE-132)" % words[end + 1])
    p = pcir(c.rom)
    check(c.rom[0x1E:0x21] == b'IBM', 'no IBM mark at 1Eh (Ferraro Table 9.23): %r' % c.rom[0x1E:0x21])
    runs = [(t.start(), t.group().decode()) for t in re.finditer(rb'[\x20-\x7E]{3,}', c.rom[:320])
            if not p <= t.start() < t.end() <= p + 0x18 and (t.start(), t.group()) != (0x1E, b'IBM')]
    check(not runs, 'text in the first 320 bytes outside the PCI data structure (ROM-14): %s'
          % ', '.join('%r at %03Xh' % (s, o) for o, s in runs[:4]))
    return '%d modes at %04Xh, FFFFh twice; no text in the first 320 bytes but the PCIR structure and IBM' % (end, off)


def t_image(c: RomCtx) -> None:
    """The image sum is still 00h after POST (the ROM is not written, ROM-6)."""
    m, _ = c.posted()
    check(m.mem(0xC0000, IMAGE) == c.rom, 'the image in C0000 changed during POST (ROM-6)')


def _mclk_build_runs(c: Ctx, nasm: str, fonts: str, build: str, table: tuple[tuple[Any, ...], ...]) -> None:
    """t_mclk_build's builds and checks, with the model at 2 MB."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'mclk.vbi')
        for mhz, sr10, sr11, shown, sra7, fifo_m in table:
            subprocess.run([sys.executable, build, '--nasm', nasm, '--fonts', fonts, '-o', out,
                            '--sha', '00000000', '--mclk', str(mhz)] + (['--overclock'] if mhz > 60 else []),
                           check=True, capture_output=True)
            m = Recorder(open(out, 'rb').read())     # records the sign-on's teletype text
            m.post()
            got = (m.r['seq'][0x10], m.r['seq'][0x11])
            check(got == (sr10, sr11), '--mclk %s: SR10/SR11 = %02Xh/%02Xh after POST, expected'
                  ' %02Xh/%02Xh (POST-23)' % ((mhz,) + got + (sr10, sr11)))
            sra = m.r['seq'].get(0x0A, 0)
            check(sra & 0xBF == sra7, '--mclk %s: SRA = %02Xh after POST, expected bit 7 = %d, bits 5-0 = 0'
                  ' (POST-20)' % (mhz, sra, sra7 >> 7))
            m.far_call(b'\xB8\x12\x00\xCD\x10\xF4')
            sra = m.r['seq'].get(0x0A, 0)
            check(sra & 0x80 == sra7, '--mclk %s: SRA = %02Xh after mode 12h, expected bit 7 = %d (issue #186)'
                  % (mhz, sra, sra7 >> 7))
            text = m.tty.decode('ascii', 'replace')
            check(' %sMHz, RAS ' % shown in text, '--mclk %s: sign-on %r, expected %s MHz' % (mhz, text, shown))
            m.far_call(b'\xB8\x02\x4F\xBB\x05\x01\xCD\x10\xF4')
            cr54 = m.r['crtc'].get(0x54, 0)
            check(cr54 == fifo_m << 3, '--mclk %s: CR54 = %02Xh after 4F02h 105h, expected %02Xh (FIFO M %d,'
                  ' MODE-137)' % (mhz, cr54, fifo_m << 3, fifo_m))
        # the Trio64V+ image (--chip 765) writes M = 6 MCLKs in every mode whatever the MCLK (MODE-153;
        # issue #364): 117h with 2 MB at 50.11 and 70 MHz
        saved = Machine.chip
        Machine.chip = 'vplus'      # vplus: the S3 86C765; trio64: the 86C764 (vgaemu.CHIPS)
        try:
            for mhz, fifo_m in ((50, FIFO_M_VPLUS), (70, FIFO_M_VPLUS)):
                subprocess.run([sys.executable, build, '--nasm', nasm, '--fonts', fonts, '-o', out, '--chip', '765',
                                '--sha', '00000000', '--mclk', str(mhz)] + (['--overclock'] if mhz > 60 else []),
                               check=True, capture_output=True)
                m = Recorder(open(out, 'rb').read())
                m.post()
                m.far_call(b'\xB8\x02\x4F\xBB\x17\x01\xCD\x10\xF4')
                cr54, want = m.r['crtc'].get(0x54, 0), fifo_cr54(fifo_m)
                check(cr54 == want, '--chip 765 --mclk %s: CR54 = %02Xh after 4F02h 117h, expected %02Xh (FIFO M %d'
                      ' MCLKs, MODE-153)' % (mhz, cr54, want, fifo_m))
        finally:
            Machine.chip = saved
        # refused: below 50 MHz, above 60 without --overclock, above 70 with it (POST-22), and 55-57
        # MHz with and without it (POST-23)
        for mhz, flag, rule in ((49.9, '', 'POST-22'), (60.5, '', 'POST-22'), (69.8, '', 'POST-22'),
                                (70.1, '--overclock', 'POST-22'), (55, '', 'POST-23'), (56, '', 'POST-23'),
                                (56, '--overclock', 'POST-23'), (57, '', 'POST-23')):
            r = subprocess.run([sys.executable, build, '--nasm', nasm, '--fonts', fonts, '-o', out,
                                '--mclk', str(mhz)] + ([flag] if flag else []), capture_output=True, text=True)
            check(r.returncode != 0 and rule in r.stderr,
                  '--mclk %s %s: not refused (exit %d, %r)' % (mhz, flag, r.returncode, r.stderr))


def t_mclk_build(c: Ctx) -> str:
    """build.py --mclk: the PLL setting of each POST-23 example (spec A) is what POST loads into
    SR10/SR11, and the sign-on shows its clock; requests outside 50-60 MHz are refused, and above 60
    MHz build only with --overclock, up to 70 (POST-22, decision MCLK-RANGE, T64-MEM-7); 55, 56 and
    57 MHz are refused with and without it (POST-23, decision MCLK-SKIP).
    SRA bit 7 (2-MCLK CPU writes) after POST (mode 03h) and after mode 12h is 1 at every clock
    (T32/64 SRA; POST-20; s3-trio64/mode/s3regs.inc; issue #186, decision SRA7-ALL, issue #467). The display FIFO M after 4F02h
    105h with 2 MB follows the MCLK (MODE-137: floor(128 x MCLK / (9 x 65.15 MHz)) - 1); in the
    Trio64V+ image (--chip 765, on that model) the M of 117h does not: 6 MCLKs at every MCLK
    (MODE-153, issue #364). The model has 2 MB
    whatever --vram says: the M values are the 2 MB ones (issue #331)."""
    nasm = need_nasm()
    fonts = os.path.join(c.build, 'fonts')
    if not os.path.isdir(fonts):
        raise Skip('%s not found (make fonts)' % fonts)
    build = os.path.join(REPO, 'src', 'rom', 'build.py')
    # POST-23: the asked MHz, SR10, SR11, the sign-on's MHz, SRA bit 7 (POST-20) and the FIFO M of
    # 105h with 2 MB (MODE-137, 1024x768 at 65.15 MHz, a byte a pixel)
    table = ((50, 0x41, 0x28, '50.1', 0x80, 9), (54.9, 0x41, 0x2C, '54.9', 0x80, 10), (60, 0x42, 0x41, '60.0', 0x80, 12),
             (69.8, 0x22, 0x25, '69.8', 0x80, 14), (70, 0x27, 0x56, '70.0', 0x80, 14))
    saved_mb = Machine.vram
    Machine.vram = 2
    try:
        _mclk_build_runs(c, nasm, fonts, build, table)
    finally:
        Machine.vram = saved_mb
    return '%d clocks as POST-23, out of range, overclock without the flag and 55-57 MHz refused' % len(table)


# t_cr68_build: the straps POST finds in CR68, bits 3-2 at each value, the other bits mixed
CR68_STRAPS = (0x8D, 0xFF, 0x00, 0x74, 0xA8)
# (how the build asks: a build.py option, a profile line or none; the format 2 profile; CR68 bits
# POST sets, their value; the straps tried): --hardcode-cr68 and its profile keys (issue #435),
# --cr68-timing and its (issue #505)
CR68_BUILDS = (('', False, 0x00, 0x00, CR68_STRAPS), ('format=2', True, 0x00, 0x00, CR68_STRAPS[:2]),
               ('--hardcode-cr68', False, 0x0C, 0x00, CR68_STRAPS),
               ('build.s3.trio64.hardcode_cr68=1', False, 0x0C, 0x00, CR68_STRAPS),
               ('build.hardcode_cr68=1', True, 0x0C, 0x00, CR68_STRAPS[:2]),
               ('--cr68-timing=5', False, 0x0F, 0x05, CR68_STRAPS),
               ('build.s3.trio64.cr68_timing=A', False, 0x0F, 0x0A, CR68_STRAPS[:3]),
               ('build.cr68_timing=f', True, 0x0F, 0x0F, CR68_STRAPS[:2]))


def _cr68_build(tmp: str, build: list[str], chip: str, how: str, v2: bool) -> subprocess.CompletedProcess[bytes]:
    """build.py --board from a profile of chip with its s3.trio64.cr68 line (format 2: cr68), the strap
    as read, and how: a build key in the profile or a build.py option; into tmp/card.vbi."""
    prf = os.path.join(tmp, 'card.prf')
    with open(prf, 'w') as f:
        f.write('profiler=unknown\nformat=%s\nbios=ours\nchip=%s\n%s=8D\nmclk.khz=50113\n%send=1\n'
                % ('2' if v2 else '3', chip, 'cr68' if v2 else 's3.trio64.cr68',
                   how + '\n' if how.startswith('build.') else ''))
    return subprocess.run(build + ['-o', os.path.join(tmp, 'card.vbi'), '--board', prf]
                          + ([how] if how.startswith('--') else []), capture_output=True)


def _cr68_post(rom: bytes, what: str, strap: int, mask: int, value: int, modeset: bool) -> None:
    """POST on CR68 = strap: CR68 written only as (strap & ~mask) | value, none without a mask, never
    CR37; CR58 bit 7 = 0. With modeset also modes 03h and 101h after it: no CR68 write (MODE-150)."""
    m = Recorder(rom)
    m.r['crtc'][0x68] = strap
    m.wlog = []
    m.post()
    writes = [w[2] for w in m.wlog if (w[0], w[1]) == ('CR', 0x68)]
    cr37 = [w[2] for w in m.wlog if (w[0], w[1]) == ('CR', 0x37)]
    check(not cr37, '%s: POST wrote CR37 %s (POST-18)' % (what, ['%02Xh' % v for v in cr37]))
    want = strap & ~mask & 0xFF | value
    check(m.r['crtc'][0x68] == want, '%s: CR68 = %02Xh after POST, expected %02Xh' % (what, m.r['crtc'][0x68], want))
    if mask:
        check(writes and all(v == want for v in writes), '%s: CR68 writes %s, expected only %02Xh (the bits'
              ' of the build input, the rest as strapped; POST-18)' % (what, ['%02Xh' % v for v in writes], want))
    else:
        check(not writes, '%s: POST wrote CR68 %s (POST-18: only a build with --hardcode-cr68 or'
              ' --cr68-timing does)' % (what, ['%02Xh' % v for v in writes]))
    check(not m.r['crtc'].get(0x58, 0) & 0x80, '%s: CR58 = %02Xh after POST, bit 7 must be 0 (POST-18, MEM-2)'
          % (what, m.r['crtc'].get(0x58, 0)))
    if modeset:
        m.wlog = []
        m.int10(0x0003)
        m.int10(0x4F02, bx=0x0101)
        writes = [w[2] for w in m.wlog if (w[0], w[1]) in (('CR', 0x68), ('CR', 0x37))]
        m.wlog = None
        check(not writes and m.r['crtc'][0x68] == want, '%s: modes 03h and 101h wrote CR68 or CR37 %s,'
              ' CR68 = %02Xh (MODE-150: POST only)' % (what, ['%02Xh' % v for v in writes], m.r['crtc'][0x68]))
    m.wlog = None


def t_cr68_build(c: Ctx) -> str:
    """build.py --cr68-timing N: POST writes CR68 bits 3-0 = N, the per-board DRAM timing, by
    read-modify-write, bits 7-4 as strapped, and nothing of CR37, once at POST and in no mode set;
    CR58 bit 7 = 0 after POST (POST-18 as changed by decision CR68-BOARD; post_linear in
    s3-trio64/post/chip.inc; issue #505). --hardcode-cr68 writes bits 3-2 = 00b only (issue #435). The
    profile's build.s3.trio64.cr68_timing=N and build.s3.trio64.hardcode_cr68=1 do the same, as do a
    format 2 profile's build.cr68_timing and build.hardcode_cr68 (build.py PROFILE_V2); its
    s3.trio64.cr68 line (the strap as read) alone does not, and without them POST writes no CR68. Both
    inputs together, and a timing that is not a hex nibble, are refused. Both images, each on its
    chip's model, built through --board from a profile (PROFILER's key=value lines, make profile-rom,
    make bench-roms)."""
    nasm = need_nasm()
    fonts = os.path.join(c.build, 'fonts')
    if not os.path.isdir(fonts):
        raise Skip('%s not found (make fonts)' % fonts)
    build = [sys.executable, os.path.join(REPO, 'src', 'rom', 'build.py'), '--nasm', nasm, '--fonts', fonts,
             '--sha', '00000000']
    saved = Machine.chip
    runs = 0
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for how, v2 in (('--cr68-timing=10', False), ('--cr68-timing=G', False),
                            ('build.s3.trio64.cr68_timing=12', False)):
                r = _cr68_build(tmp, build, '764P', how, v2)
                check(r.returncode != 0, 'build.py %s built (a hex nibble, 0 to F, expected)' % how)
            r = _cr68_build(tmp, build + ['--hardcode-cr68'], '764P', '--cr68-timing=3', False)
            check(r.returncode != 0, 'build.py --hardcode-cr68 --cr68-timing 3 built (one of them expected)')
            for chip, model in (('764P', 'trio64'), ('765', 'vplus')):
                Machine.chip = model        # vgaemu.CHIPS: trio64 the 86C764, vplus the 86C765
                for how, v2, mask, value, straps in CR68_BUILDS:
                    r = _cr68_build(tmp, build, chip, how, v2)
                    check(r.returncode == 0, 'build.py %s: %s' % (how, r.stderr.decode(errors='replace').strip()))
                    rom = open(os.path.join(tmp, 'card.vbi'), 'rb').read()
                    for strap in straps:
                        what = '%s image%s, CR68 strapped %02Xh' % (chip, ' with ' + how if how else '', strap)
                        _cr68_post(rom, what, strap, mask, value, strap == straps[0] and mask == 0x0F)
                        runs += 1
    finally:
        Machine.chip = saved
    return ('%d POSTs: CR68 bits 3-0 written as --cr68-timing (build.s3.trio64.cr68_timing, format 2'
            ' build.cr68_timing), bits 3-2 00b as --hardcode-cr68, none without, no CR37 write, none in a'
            ' mode set; a bad nibble and both inputs refused' % runs)


# t_sra7_build: (the MCLK, --sra7 or None, build.s3.trio64.sra7 or None, SRA bit 7 expected); a None MCLK
# builds from a profile at build.mclk=69.8, else from --mclk
SRA7_BUILDS = ((50, 'off', None, 0x00), (50, 'auto', None, 0x80), (69.8, 'off', None, 0x00),
               (69.8, 'auto', None, 0x80), (69.8, None, None, 0x80), (None, None, 'on', 0x80),
               (None, None, 'off', 0x00), (None, 'off', 'on', 0x00), (None, 'on', 'off', 0x80))


def t_sra7_build(c: Ctx) -> str:
    """build.py --sra7 on|off, or a --board profile's build.s3.trio64.sra7=on|off, sets SRA bit 7 (2-MCLK CPU
    writes, T32/64 SRA) whatever the MCLK (issue #467); auto, or neither, keeps the
    default, on at every MCLK (SRA7_DEFAULT, POST-20, decision SRA7-ALL);
    --sra7 replaces the profile's key. No mode set writes SRA (MODE-150): the bit stays through modes
    12h and 13h. build.py says so (not the default), and refuses build.s3.trio64.sra7 other than auto, on, off."""
    nasm = need_nasm()
    fonts = os.path.join(c.build, 'fonts')
    if not os.path.isdir(fonts):
        raise Skip('%s not found (make fonts)' % fonts)
    build = os.path.join(REPO, 'src', 'rom', 'build.py')
    with tempfile.TemporaryDirectory() as tmp:
        prf, out = os.path.join(tmp, 'card.prf'), os.path.join(tmp, 'card.vbi')
        for mhz, opt, key, want in SRA7_BUILDS:
            what = 'MCLK %s, --sra7 %s, build.s3.trio64.sra7=%s' % (mhz or '69.8 (profile)', opt, key)
            cmd = [sys.executable, build, '--nasm', nasm, '--fonts', fonts, '-o', out, '--sha', '00000000']
            cmd += ['--sra7', opt] if opt else []
            if mhz is None:
                with open(prf, 'w') as f:
                    f.write('profiler=unknown\nformat=3\nbios=ours\nchip=764X\nbuild.mclk=69.8\nbuild.overclock=1\n'
                            'build.s3.trio64.sra7=%s\nend=1\n' % key)
                cmd += ['--board', prf]
            else:
                cmd += ['--mclk', str(mhz)] + (['--overclock'] if mhz > 60 else [])
            r = subprocess.run(cmd, check=True, capture_output=True, text=True)
            forced = 'not the default' in r.stdout
            check(forced == ((opt or key or 'auto') != 'auto'), '%s: build.py says not the default %s (%r)'
                  % (what, forced, r.stdout))
            m = Recorder(open(out, 'rb').read())
            m.post()
            for name, code in (('POST', b''), ('mode 12h', b'\xB8\x12\x00\xCD\x10\xF4'),
                               ('mode 13h', b'\xB8\x13\x00\xCD\x10\xF4')):
                if code:
                    m.far_call(code)
                sra = m.r['seq'].get(0x0A, 0)
                check(sra & 0x80 == want, '%s: SRA = %02Xh after %s, expected bit 7 = %d'
                      % (what, sra, name, want >> 7))
        with open(prf, 'w') as f:
            f.write('profiler=unknown\nformat=3\nbios=ours\nchip=764X\nbuild.mclk=50\nbuild.s3.trio64.sra7=yes\nend=1\n')
        r = subprocess.run([sys.executable, build, '--nasm', nasm, '--fonts', fonts, '-o', out, '--board', prf],
                           capture_output=True, text=True)
        check(r.returncode != 0 and 'build.s3.trio64.sra7=yes' in r.stderr,
              'build.s3.trio64.sra7=yes: not refused (exit %d, %r)' % (r.returncode, r.stderr))
    return '%d builds: SRA bit 7 as --sra7 or build.s3.trio64.sra7 asks, else on; build.s3.trio64.sra7=yes refused' % len(SRA7_BUILDS)


def t_dmt_timings(c: Ctx) -> str:
    """The DMT timings are typed in twice, in the ROM's generator (src/rom/vesaparm.py, DMT_*) and in
    the tests' table (VBE12_MODES: _T480, _T600, _T768, _T1024); both against dmt113.py, the fixture
    from VESA DMT 1.13 (issue #331). First the fixture's own sums, each value as DMT prints it, so a
    value typed wrong breaks one; then vesaparm's pixel clock, porches, sync and polarities (DMT's
    borders counted in the porches) and every graphics mode of vesaparm.modes() of that resolution;
    then the pixel clock, totals and polarities of every graphics mode of VBE12_MODES of that
    resolution. Each DMT entry must be used by both."""
    sys.path.insert(0, os.path.join(REPO, 'src', 'rom'))
    import vesaparm
    fixed = {}
    for (x, y, hz), d in DMT.items():
        what = 'DMT %dx%d at %d Hz (DMT 1.13 page %d)' % (x, y, hz, d.page)
        for axis, a, n in (('horizontal', d.h, x), ('vertical', d.v, y)):
            check(a.addr == n and a.pol in '+-', '%s %s: addressable %d, polarity %r' % (what, axis, a.addr, a.pol))
            check(a.total == a.addr + a.border_end + a.front + a.sync + a.back + a.border_start,
                  '%s %s: the total %d is not the sum of its parts %s' % (what, axis, a.total, a[1:7]))
            check((a.blank_start, a.blank_time, a.sync_start) == (a.addr + a.border_end, a.total - a.addr - a.border_end
                  - a.border_start, a.addr + a.border_end + a.front), '%s %s: blank start, blank time, sync start '
                  '%s do not follow from the parts' % (what, axis, (a.blank_start, a.blank_time, a.sync_start)))
        check(abs(d.clock * 1e3 / d.h.total - d.hfreq) < 0.0006 and abs(d.clock * 1e6 / d.h.total / d.v.total - d.vfreq)
              < 0.0006, '%s: %.3f kHz, %.3f Hz do not follow from %.3f MHz' % (what, d.hfreq, d.vfreq, d.clock))
        fixed[(x, y)] = (d.clock, (x, d.h.border_end + d.h.front, d.h.sync, d.h.back + d.h.border_start), d.h.pol,
                         (y, d.v.border_end + d.v.front, d.v.sync, d.v.back + d.v.border_start), d.v.pol)
        got = getattr(vesaparm, 'DMT_%d_%d' % (x, y))
        check(got == fixed[(x, y)], '%s: vesaparm.py DMT_%d_%d is %s, DMT gives %s' % (what, x, y, got, fixed[(x, y)]))
    rows = [r for r in vesaparm.modes(vesaparm.vgaparm.Sources(vesaparm.vgaparm.VGAREF)) if r[2] != 'text' and (r[3], r[4]) in fixed]
    for r in rows:
        check(r[6] == fixed[(r[3], r[4])], 'vesaparm.py %03Xh: timing %s, DMT gives %s' % (r[0], r[6], fixed[(r[3], r[4])]))
    tab = [(mode, row) for mode, row in VBE12_MODES.items() if row[2] != 0 and (row[0], row[1]) in fixed]
    for mode, row in tab:
        d = DMT[(row[0], row[1], 60)]
        want = (d.clock, d.h.total, d.v.total, d.h.pol, d.v.pol)
        check(row[4] == want, 'VBE12_MODES %03Xh: timing %s, DMT gives %s' % (mode, row[4], want))
    for xy in fixed:
        check(any((r[3], r[4]) == xy for r in rows) and any(row[:2] == xy for _, row in tab),
              'DMT %dx%d: no graphics mode of vesaparm.py and VBE12_MODES uses it' % xy)
    return '%d DMT entries; vesaparm.py: %d modes, VBE12_MODES: %d modes' % (len(DMT), len(rows), len(tab))


def hang_rom() -> bytes:
    """A 32 KB option ROM that hooks INT 10h, as a real one does early in POST, and then loops forever:
    POST must not count as passed for it."""
    code = (b'\xFA'                                     # cli
            b'\x31\xC0\x8E\xD8'                         # xor ax,ax ; mov ds,ax
            b'\xC7\x06\x40\x00\x00\x01'                 # mov word [40h],0100h
            b'\xC7\x06\x42\x00\x00\xC0'                 # mov word [42h],C000h
            b'\xEB\xFE')                                 # jmp $
    rom = bytearray(0x8000)
    rom[0:3] = b'\x55\xAA\x40'
    rom[3:5] = b'\xEB\x1B'                                 # jmp 0020h
    rom[0x20:0x20 + len(code)] = code
    rom[0x100] = 0xCF                                       # the hooked INT 10h: iret
    rom[-1] = -sum(rom) & 0xFF
    return bytes(rom) + bytes(0x8000)


def t_wake_and_return(c: RomCtx) -> None:
    """The init runs code and returns to the caller's far call; before its first register write it
    wakes the chip with the 46E8h sequence (10h, 102h = 01h, 08h) and, on this board, no 3C3h
    write; it returns with the index registers on SR04, GR06 and CR0F (CONV-14). A ROM that hooks
    INT 10h and then hangs does not pass as returned (the negative control of the far-call check)."""
    m, vec = c.posted()                          # raises when the far call is not returned to
    check(m.t > 0, 'the virtual clock did not move: no code ran')
    # the wake-up before any register write (POST-2): the data book's 46E8h sequence; this
    # board wakes through 46E8h, so no 3C3h write (chip_video_on, issue #58)
    want = [(0x46E8, 0x10), (0x102, 0x01), (0x46E8, 0x08)]
    check(m.wake == want, 'wake-up writes %s, expected %s'
          % (' '.join('%Xh=%02Xh' % w for w in m.wake), ' '.join('%Xh=%02Xh' % w for w in want)))
    # the index registers on standard registers, not on the lock keys (CONV-14; the dirty side's
    # finding of 28 November 2026, issue #189)
    got = (m.r['si'], m.r['gi'], m.r['ci'])
    check(got == (0x04, 0x06, 0x0F), 'after POST 3C4h/3CEh/3D4h = %02Xh/%02Xh/%02Xh, expected 04h/06h/0Fh'
          % got)
    # the negative control: a ROM that hooks INT 10h and then hangs must not count as returned
    try:
        Machine(hang_rom()).post(limit=200_000)
    except RuntimeError as e:
        check('did not return' in str(e) and 'C000:0031' in str(e), 'hanging ROM: unexpected error %s' % e)
    else:
        raise AssertionError('a ROM that hooks INT 10h and then loops passed POST')
    c.note('returned after %.1f s of machine time, INT 10h vector %04X:%04X'
           % (m.t / 1193182, *vec))


def signon_name(ids: tuple[int, int, int, int]) -> tuple[str, str]:
    """The chip part (line 1) and family (line 2, "" for none) the sign-on names from CR2D, CR2E,
    CR2F and CR30 (signon_chip, vga/post/signon.inc): CR30 bits 7-4 = Eh and CR2E 10h the Trio32, 11h
    the Trio64 (T64-ID-1), with the part from CR2F as the card runs read it (20h 86C764X, 02h
    86C764-P; issue #109), and the Trio64V+ for any CR2F with bit 6 set (POST-44); else "chip ID"
    and CR2D:CR2E, with no family."""
    cr2d, cr2e, cr2f, cr30 = ids
    if cr30 & 0xF0 == 0xE0 and cr2e == 0x10:
        return '86C732', 'Trio32'
    if cr30 & 0xF0 == 0xE0 and cr2e == 0x11 and cr2f & 0x40:
        return '86C765', 'Trio64V+'
    if cr30 & 0xF0 == 0xE0 and cr2e == 0x11:
        return '86C764' + {0x20: 'X', 0x02: '-P'}.get(cr2f, ''), 'Trio64'
    return 'chip ID %02X%02X' % (cr2d, cr2e), ''


def t_signon(c: RomCtx) -> None:
    """Mode 03h set first (AH=00h, POST-34), then the sign-on message on the INT 10h teletype
    (AH=0Eh), three CR LF lines: "S3 <part> Video BIOS. Version <a.b.c>"; the chip family,
    its revision, its memory size and type, the MCLK and the DRAM timing (CR68) read from the chip;
    "Build reinVGA-<a.b.c>-<SHA>"."""
    m, _ = c.posted()
    # POST sets mode 03h first (POST-34), then prints on the teletype
    check(m.i10[:1] == [0x00] and set(m.i10[1:]) == {0x0E},
          'expected one AH=00h (the mode set), then teletype calls only: AH %s'
          % ' '.join('%02Xh' % a for a in m.i10[:4]))
    text = m.tty.decode('ascii', 'replace')
    lines = text.split('\r\n')
    check(len(lines) == 4 and lines[3] == '', 'expected three CR LF lines, got %r' % text)
    title, chip, build = lines[0], lines[1], lines[2]
    part, family = signon_name(chip_ids())
    family = family + ' ' if family else ''
    # build.py ABC_FIELD and VERSION_FIELD: the version and the build are padded with spaces to 14
    # and 24 characters, so the sign-on's length (and POST's count of INT 10h calls) does not
    # depend on the version or the SHA
    head = 'S3 %s Video BIOS. Version ' % part
    check(title.startswith(head) and re.match(r'\d+\.\d+\.\d+ *$', title[len(head):]) is not None
          and len(title) == len(head) + 14, 'title line %r, expected %r<a.b.c>, padded to 14' % (title, head))
    check(re.match(r'Build reinVGA-\d+\.\d+\.\d+(-[0-9a-f]{8}\+?)? *$', build) is not None
          and len(build) == len('Build reinVGA-') + 24,
          'build line %r, expected Build reinVGA-<a.b.c>-<8-digit git SHA>[+], padded to 24' % build)
    check(build[len('Build reinVGA-'):].split('-')[0].rstrip() == title[len(head):].rstrip(),
          'the version of the title line and the build line differ: %r, %r' % (title, build))
    # the chip, its memory and its clock, read from the chip (POST-39); the model is a Trio64
    # (CR2E = 11h; CR2F 02h for --chip 764p, 20h for 764x, 00h for 764: signon_name) strapped for
    # PCI, sized 1, 2 or 4 MB (--vram), with the MCLK POST loaded into SR10/SR11: a build input of
    # 50 to 70 MHz but not 55 to 57 (build.py --mclk, POST-22, POST-23; the default 50.11 MHz for both
    # images, issue #378), shown to 0.1 MHz (PLL-1)
    want = re.compile(r'%srev ([0-9A-F]{2}), [124]MB( EDO| FPM| 1-cycle EDO)? at (\d+\.\d)MHz, %s$'
                      % (re.escape(family), re.escape(signon_timing(m.r['crtc'].get(0x68, 0)))))
    mm = want.match(chip)
    check(mm is not None, 'chip line %r, expected %srev nn, <size> <type> at <MHz>, <DRAM timing>'
          % (chip, family))
    assert mm is not None                    # check raised otherwise
    sr10, sr11 = m.r['seq'][0x10], m.r['seq'][0x11]
    n, r, mv = sr10 & 0x1F, (sr10 >> 5) & 3, sr11 & 0x7F
    mhz = 14.31818 * (mv + 2) / ((n + 2) << r)
    tenths = (14318180 * (mv + 2) // ((n + 2) << r) + 50000) // 100000    # as the ROM rounds
    check(n >= 1 and 135 <= 14.31818 * (mv + 2) / (n + 2) <= 270 and 49.95 <= mhz <= 70.0,
          'SR10/SR11 = %02Xh/%02Xh: %.2f MHz, expected a PLL setting of 50 to 70 MHz, VCO 135-270 MHz'
          % (sr10, sr11, mhz))
    check(mm.group(3) == '%d.%d' % divmod(tenths, 10), 'MCLK %s MHz, expected %d.%d (SR10/SR11 ='
          ' %02Xh/%02Xh)' % ((mm.group(3),) + divmod(tenths, 10) + (sr10, sr11)))
    check(mm.group(1) == '%02X' % chip_ids()[2], 'revision %s, but CR2F is %02Xh'
          % (mm.group(1), chip_ids()[2]))
    c.note('%r / %r / %r' % (title, chip, build))


def signon_timing(cr68: int) -> str:
    """The DRAM timing the sign-on shows for CR68 (signon_timing, s3-trio64/post/signon.inc; T32/64
    table 5-2 and CR68): RAS precharge (bit 3: 3.5 or 2.5 MCLKs) + RAS low time (bit 2: 4.5 or 3.5
    MCLKs), and the CAS/OE stretch (bits 1-0: 6.5, 5, 3.5, 0 ns)."""
    return 'RAS %s+%s CAS +%sns' % ('2.5' if cr68 & 8 else '3.5', '3.5' if cr68 & 4 else '4.5',
                                    ('6.5', '5', '3.5', '0')[cr68 & 3])


def t_signon_timing(c: RomCtx) -> None:
    """The sign-on's chip line ends with the DRAM timing of the strapping, CR68 bits 3-0, for each
    of the 16 values, whatever CR68 bits 7-4 (the floating straps of the ECS VI-941B); POST does
    not write CR68 (POST-18)."""
    for cr68 in range(0x80, 0x90):
        for high in (0x00, 0x70):           # bits 6-4 (monitor ID) float on the boards and are ignored
            m = Recorder(c.rom)
            m.r['crtc'][0x68] = cr68 | high
            m.post()
            lines = m.tty.decode('ascii', 'replace').split('\r\n')
            want = ', ' + signon_timing(cr68)
            check(len(lines) == 4 and lines[1].endswith(want), 'CR68 = %02Xh: chip line %r, expected it to'
                  ' end with %r' % (cr68 | high, lines[1:2], want))
            check(m.r['crtc'][0x68] == cr68 | high, 'CR68 = %02Xh after POST, was %02Xh before (POST-18)'
                  % (m.r['crtc'][0x68], cr68 | high))
    c.note('16 timings x 2, e.g. %r' % signon_timing(0x80))


def t_signon_chips(c: RomCtx) -> None:
    """The sign-on names the 86C764X (CR2F 20h) and 86C764-P (02h) of the card runs, "86C764" for
    any other Trio64 CR2F, the Trio64V+ for CR2F 40h, 41h and 54h (bit 6 set, POST-44), the Trio32,
    and "chip ID" with CR2D:CR2E for an unknown chip (issue #109)."""
    # the chip line for each ID the sign-on tells apart (signon_chip; issue #109): the 86C764X
    # (CR2F 20h) and 86C764-P (02h) of the card runs, a Trio64 with another CR2F (00h), the
    # Trio64V+ by CR2F bit 6 (40h the data book's, 41h and 54h our two boards', POST-44), the
    # Trio32, an unknown CR2E and a CR30 without an ID
    chip = CHIPS[Machine.chip]
    ids, old_cr2f = chip['ids'], Machine.cr2f
    cases = ((0x88, 0x11, 0x20, 0xE1), (0x88, 0x11, 0x02, 0xE1), (0x88, 0x11, 0x00, 0xE1),
             (0x88, 0x11, 0x40, 0xE1), (0x88, 0x11, 0x41, 0xE1), (0x88, 0x11, 0x54, 0xE1),
             (0x88, 0x10, 0x00, 0xE1), (0x88, 0x12, 0x00, 0xE1), (0x88, 0x11, 0x20, 0x00))
    try:
        for case in cases:
            chip['ids'], Machine.cr2f = case, case[2]
            m = Recorder(c.rom)
            m.post()
            lines = m.tty.decode('ascii', 'replace').split('\r\n')
            part, family = signon_name(case)
            want = ('S3 %s Video BIOS. ' % part, '%srev %02X, ' % (family + ' ' if family else '', case[2]))
            check(len(lines) == 4 and lines[0].startswith(want[0]) and lines[1].startswith(want[1]),
                  'CR2D-CR30 %s: lines %r, expected %r...' % (' '.join('%02X' % v for v in case),
                                                              lines[:2], want))
    finally:
        chip['ids'], Machine.cr2f = ids, old_cr2f
    c.note('%d chip IDs named' % len(cases))


def _memsize_post(c: RomCtx, mb: int, fpm: bool, warm: Callable[[Recorder], None]) -> Recorder:
    """POST on a card of mb MB, fast page or EDO, on a machine of its own; warm(m) sets up what a warm
    boot left in the chip before it."""
    saved = Machine.vram, Machine.fast_page
    Machine.vram, Machine.fast_page = mb, fpm
    try:
        m = Recorder(c.rom)
        warm(m)
        m.post()
    finally:
        Machine.vram, Machine.fast_page = saved
    return m


def _warm_sra(m: Recorder) -> None:
    """SRA = C0h, as a warm boot after a 4 MB setting may leave it; every SR/CR write logged."""
    m.wlog = []                                  # every SR/CR write with its old value
    m.r['seq'][0x0A] = 0xC0


def _warm_cr53(m: Recorder) -> None:
    """CR53 = 10h, memory-mapped I/O on, as the Windows 98 S3 driver leaves it (issue #153)."""
    m.r['crtc'][0x53] = 0x10


def _warm_4ae8(m: Recorder) -> None:
    """4AE8h bit 5 = 1, memory-mapped I/O on through the register ORed with CR53 bit 4."""
    m.advfunc = 0x20


def t_memsize(c: RomCtx) -> None:
    """1 MB and 2 MB EDO, 2 MB and 4 MB fast page cards: POST sets CR36 bits 7-5 to the size (110b,
    100b, 000b) and the sign-on shows it; on 1 MB the 2 MB pages wrap; SRA bit 6 is set only on
    fast page while 4 MB is tried, and stays 1 only with 4 MB, also when a warm boot left SRA = C0h.
    An image whose profile has HAS_4MB_EDO (86c765_*.vbi) tries 4 MB with EDO too (POST-48), on any
    model; with HAS_EDO1 on the Trio64V+ model (always 1-cycle EDO there) the sign-on names the type
    "1-cycle EDO" (POST-47). A warm boot that left
    memory-mapped I/O on (CR53 bit 4 or 4AE8h bit 5) gives the same size on 1, 2 and 4 MB: POST
    turns it off before the memory test (POST-40, issue #330)."""
    # (MB, fast page, CR36 bits 7-5): the 4 MB candidate is tried on fast page memory only, with SRA
    # bit 6 = 1, which stays 1 exactly when 4 MB holds (POST-15, POST-17); a 2 MB fast page board
    # tries it, fails and goes on to 2 MB with SRA bit 6 = 0 again; EDO never sets it, and clears it
    # when a warm boot left it set (SRA = C0h before POST: the dirty side's finding of 28 November
    # 2026, issue #189). The Trio64V+ tries 4 MB with EDO as well (POST-48, VP-MEM-4)
    edo4 = rom_has('HAS_4MB_EDO')                   # the image tries 4 MB with EDO too (its profile, POST-48)
    edo1 = rom_has('HAS_EDO1') and Machine.chip == 'vplus'   # and the model's CR36 reads 00b, 1-cycle EDO
    for mb, fpm, code in ((1, False, 0x6), (2, False, 0x4), (2, True, 0x4), (4, True, 0x0)):
        m = _memsize_post(c, mb, fpm, _warm_sra)
        card = '%d MB %s card' % (mb, 'fast page' if fpm else 'EDO')
        got = m.r['crtc'].get(0x36, 0) >> 5
        check(got == code, '%s: CR36 bits 7-5 = %d, expected %d' % (card, got, code))
        check(b', %dMB ' % mb in m.tty, '%s: sign-on %r' % (card, bytes(m.tty)))
        bit6 = m.r['seq'].get(0x0A, 0) & 0x40
        check(bool(bit6) == (mb == 4), '%s: SRA bit 6 = %d after POST' % (card, bool(bit6)))
        set6 = any(w[0] == 'SR' and w[1] == 0x0A and w[2] & 0x40 for w in m.wlog or [])
        check(set6 == (fpm or edo4), '%s: SRA bit 6 %s during POST' % (card, 'set' if set6 else 'never set'))
        if edo1:
            check(b'MB 1-cycle EDO ' in m.tty, '%s: sign-on %r, expected 1-cycle EDO (POST-47)' % (card, bytes(m.tty)))
    # memory-mapped I/O left on: A0000h-A7FFFh is the engine's (T32/64 13.3.1), so a memory test
    # through it finds no size and keeps the 1 MB code (A-5b); the model's CR36 bits 7-5 read back
    # as written, so a wrong code shows in the sign-on as on a card
    for warm, what in ((_warm_cr53, 'CR53 = 10h'), (_warm_4ae8, '4AE8h bit 5 = 1')):
        for mb, fpm, code in ((1, False, 0x6), (2, False, 0x4), (4, True, 0x0)):
            m = _memsize_post(c, mb, fpm, warm)
            got = m.r['crtc'].get(0x36, 0) >> 5
            check(got == code and b', %dMB ' % mb in m.tty, '%d MB card, %s before POST: CR36 bits 7-5 = %d, '
                  'expected %d; sign-on %r (issue #330)' % (mb, what, got, code, bytes(m.tty)))


def t_memsize_bank(c: Ctx) -> str:
    """Issue #355: a warm boot that left a program's bank in the old bank fields (CR35 bits 3-0 = 0Fh,
    CR51 bits 3-2 = 01b or 11b: bank 31 or 63) before POST: on 1 and 2 MB EDO, 2 MB fast page and
    4 MB fast page cards CR36 bits 7-5 must still be the card's size (POST-15). POST's memory test
    selects its pages through CR6A, and while CR6A is 0 the chip takes the page from those fields."""
    rc = RomCtx(c.rom, None)
    bad = []
    for mb, fpm in ((1, False), (2, False), (2, True), (4, True)):
        for cr51 in (0x04, 0x0C):
            def warm(m: Any, cr51: int = cr51) -> None:
                m.r['crtc'].update({0x35: 0x0F, 0x51: cr51})
            m = _memsize_post(rc, mb, fpm, warm)
            got = {6: 1, 4: 2, 0: 4}.get(m.r['crtc'].get(0x36, 0) >> 5, 0)
            if got != mb:
                bad.append('%d MB %s, CR51 %02Xh: %d MB found' % (mb, 'fast page' if fpm else 'EDO', cr51, got))
    check(not bad, 'CR35 = 0Fh before POST: ' + '; '.join(bad))
    return '8 cards'


def _fitted_post(c: RomCtx, mb: int, fpm: bool, fitted: int | None) -> Recorder:
    """POST on a card strapped for mb MB, fast page or EDO, of which only fitted KB hold (None: all)."""
    saved = Machine.fitted
    Machine.fitted = fitted
    try:
        return _memsize_post(c, mb, fpm, lambda m: None)
    finally:
        Machine.fitted = saved


# the mode sets t_memsize_none compares: AH=00h with the mode (a number below 100h) or 4F02h with it;
# the VESA modes span planar, packed and direct colour, some that fit 1 MB and some that do not
NONE_MODES = (0x03, 0x12, 0x13, 0x101, 0x102, 0x103, 0x104, 0x105, 0x107, 0x111, 0x112)


def _none_sets(m: Recorder) -> list[tuple[Any, ...]]:
    """t_memsize_none: 4F00h TotalMemory, then for each of NONE_MODES the AX the set returns and the
    registers, the BIOS data and the DAC it leaves (not video memory, which a missing memory loses)."""
    m.int10(0x4F00, es=0x0800, di=0)
    got: list[tuple[Any, ...]] = [('TotalMemory', struct.unpack('<H', m.mem(0x8012, 2))[0])]
    for mode in NONE_MODES:
        r = m.int10(0x4F02, bx=mode) if mode >= 0x100 else m.int10(mode)
        regs = tuple(tuple(sorted(m.r[k].items())) for k in ('seq', 'crtc', 'gc', 'atc'))
        got.append(('%03Xh' % mode, r['ax'], m.r['misc'], regs, m.mem(0x400, 0x100), tuple(map(tuple, m.dac))))
    return got


def t_memsize_none(c: Ctx) -> str:
    """POST-62 (decision A-5c; A-5b stands): when no size of POST-15 holds, also when some memory but
    less than 1 MB holds, the ROM stays installed as when one holds and reports the failure nowhere:
    it returns, writes the 1 MB code (CR36 bits 7-5 = 110b, bits 4-0 the straps), hooks INT 10h, 1Fh
    and 43h, keeps its size byte (ROM-6), signs on and sets modes as on a 1 MB card, turns no speaker
    on, and 4F00h reports TotalMemory = 16. Cards strapped for 2 MB EDO and 4 MB fast page whose
    memory keeps nothing (Machine.fitted = 0) or 512 KB, each against a 1 MB card of its type; first
    a check that the model's memory past the fitted size is missing."""
    rc = RomCtx(c.rom, None)
    cases = 0
    for mb, fpm in ((2, False), (4, True)):
        ref = _memsize_post(rc, 1, fpm, lambda m: None)
        want36, ref_vec, ref_tty = ref.r['crtc'].get(0x36, 0), [ref.mem(4 * n, 4) for n in (0x10, 0x1F, 0x43)], bytes(ref.tty)
        ref_sets = _none_sets(ref)                # after POST: the mode sets move INT 1Fh and 43h
        for fitted in (0, 512):
            card = '%d MB %s card, %d KB holding' % (mb, 'fast page' if fpm else 'EDO', fitted)
            m = _fitted_post(rc, mb, fpm, fitted)
            m.int10(0x4F02, bx=0x101)            # the model: the first byte past the fitted memory is lost
            m.int10(0x4F05, dx=fitted // 64)
            m.mu.mem_write(0xA0000, b'\x5A')
            m.sync()
            m.reload_window()
            check(m.mem(0xA0000, 1) == b'\xFF' and m.vram[fitted << 10] == 0xFF, '%s: the model kept a byte' % card)
            m = _fitted_post(rc, mb, fpm, fitted)
            cr36 = m.r['crtc'].get(0x36, 0)
            check(cr36 >> 5 == 6 and cr36 == want36,
                  '%s: CR36 = %02Xh, expected the 1 MB code 110b (%02Xh on the 1 MB card)' % (card, cr36, want36))
            vec = [m.mem(4 * n, 4) for n in (0x10, 0x1F, 0x43)]
            check(vec == ref_vec and vec[0][2:] == b'\x00\xC0',
                  '%s: INT 10h, 1Fh, 43h %s, not as on the 1 MB card' % (card, [v.hex() for v in vec]))
            check(m.mem(0xC0002, 1) == c.rom[2:3], '%s: the size byte is %r' % (card, m.mem(0xC0002, 1)))
            check(bytes(m.tty) == ref_tty, '%s: sign-on %r, on the 1 MB card %r' % (card, bytes(m.tty), ref_tty))
            loud = [v for v in m.p61 if v & 0x02]
            check(not loud, '%s: the speaker turned on (61h writes %s)' % (card, ['%02Xh' % v for v in loud[:4]]))
            got = _none_sets(m)
            diff = [g[0] for g, w in zip(got, ref_sets) if g != w]
            check(got[0] == ('TotalMemory', 16) and not diff, '%s: 4F00h %s; not as on the 1 MB card: %s'
                  % (card, got[0], ', '.join(diff)))
            cases += 1
    return '%d cards as a 1 MB card' % cases


def t_post_pci(c: RomCtx) -> None:
    """POST with AX = 0050h, an empty slot (configuration reads FFFFFFFFh): CR59 and CR5A are left as
    found (the PCI base is unknown), CR5A = 55h stays; with AX = 0048h, the card, CR5A bits 6-0 are
    cleared and bit 7 kept (POST-1, POST-11). The PCI command word 0020h or 0001h becomes 0023h or
    0003h with one write of the command word alone, 0003h is not written, and at AX = 0050h nothing
    is (POST-9). POST-1 names 5333h:8811h alone, so a chip model with
    another device ID (the Trio64V2's 8901h) counts as not ours at 0048h too."""
    ours = CHIPS[Machine.chip]['dev'] == 0x8811
    for ax, pre, want in ((0x0050, 0x55, 0x55), (0x0048, 0x55, 0x00), (0x0048, 0xD5, 0x80)):
        want = want if ours or ax != 0x0048 else pre
        m = Recorder(c.rom)
        m.r['crtc'].update({0x59: 0xE0, 0x5A: pre})
        m.post(ax=ax)
        cr59, cr5a = m.r['crtc'].get(0x59, 0), m.r['crtc'].get(0x5A, 0)
        check((cr59, cr5a) == (0xE0, want), 'POST with AX = %04Xh and CR5A = %02Xh: CR59/CR5A %02Xh/%02Xh, '
              'expected E0h/%02Xh (POST-1, POST-11)' % (ax, pre, cr59, cr5a, want))
    # the command register (POST-9): a system BIOS that left I/O or memory decoding off; POST sets
    # bits 0 and 1, keeps the others (bit 5, DAC snooping, here) and writes the command word alone,
    # never the status word above it (write 1 to clear); with both on already, or at AX = 0050h, no
    # configuration write at all
    saved = Machine.pci_cmd
    try:
        for ax, pre, want in ((0x0048, 0x0020, 0x0023), (0x0048, 0x0001, 0x0003), (0x0048, 0x0003, 0x0003),
                              (0x0050, 0x0000, 0x0000)):
            want = want if ours or ax != 0x0048 else pre
            Machine.pci_cmd = pre
            m = Recorder(c.rom)
            m.post(ax=ax)
            got, writes = m.r['pci_cmd'], m.r['pci_w']
            check(got == want, 'POST with AX = %04Xh and the command word %04Xh: %04Xh after, expected %04Xh (POST-9)'
                  % (ax, pre, got, want))
            check(all(reg == 0x04 and off + size <= 2 for reg, off, size, _ in writes),
                  'POST with the command word %04Xh wrote configuration space %s: only the command word may '
                  'be written (POST-9; the status bits are write 1 to clear)'
                  % (pre, ', '.join('%02Xh+%d (%d bytes) = %Xh' % w for w in writes)))
            check(bool(writes) == (want != pre), 'POST with AX = %04Xh and the command word %04Xh: %d writes, '
                  'expected %s' % (ax, pre, len(writes), 'one' if want != pre else 'none'))
    finally:
        Machine.pci_cmd = saved


# a warm boot's S3 registers (POST-36): every row of spec A at a value a driver or a program may
# leave, and the locks open. Bits the rows leave to the chip or to open questions are left alone:
# CR65 bit 2 (the setup port, spec A open question 3), SRA bit 7 (question 5). The old bank fields
# (CR35 bits 3-0, CR51 bits 3-2) hold bank 63, which made POST find too little memory (issue #355)
DIRTY_SR = {0x08: 0x06, 0x09: 0x80, 0x0A: 0x3F, 0x0B: 0x13, 0x0D: 0xF1, 0x14: 0x60, 0x15: 0xD1, 0x18: 0xBF}


DIRTY_CR = {0x31: 0x7A, 0x32: 0x10, 0x33: 0x5A, 0x34: 0x17, 0x35: 0x3F, 0x38: 0x48, 0x39: 0xA5, 0x3A: 0xB8,
            0x40: 0xD1, 0x42: 0x20, 0x43: 0x84, 0x45: 0x11, 0x50: 0xC1, 0x51: 0x3F, 0x53: 0x19, 0x55: 0x94,
            0x56: 0x1F, 0x57: 0xFF, 0x58: 0x9B, 0x63: 0xFF, 0x65: 0x18, 0x66: 0xC8, 0x67: 0x50, 0x69: 0x0F,
            0x6A: 0x3F}


# after POST: (register, index, mask, value, rule); a register reads value in the bits of mask. SRD = 00h is
# our ROM's value: on the 765 image POST-36e would also allow bits 1-0 = 11b (Trio64V+ in LPB mode, decision
# SRD-LPB), which we do not use, since SRD bit 1 = 1 takes MMFF20's DDC clock pin away (issue #504)
POST_STATE = [('SR', 0x08, 0xFF, 0x00, 'POST-8'), ('CR', 0x38, 0xFF, 0x00, 'POST-8'), ('CR', 0x39, 0xFF, 0x00, 'POST-8'),
              ('SR', 0x09, 0xFF, 0x00, 'POST-36b'), ('SR', 0x0A, 0x3F, 0x00, 'POST-36c, POST-20'),
              ('SR', 0x0B, 0xFF, 0x00, 'POST-36d'), ('SR', 0x0D, 0xFF, 0x00, 'POST-36e'),
              ('SR', 0x14, 0xFF, 0x00, 'POST-36g, POST-28'), ('SR', 0x15, 0xFF, 0x02, 'POST-36g, POST-25'),
              ('SR', 0x18, 0xBF, 0x00, 'POST-36h'), ('CR', 0x31, 0x7A, 0x00, 'POST-36i'),
              ('CR', 0x32, 0x10, 0x00, 'POST-36j'), ('CR', 0x33, 0xFF, 0x00, 'POST-36k'),
              ('CR', 0x35, 0xFF, 0x00, 'POST-36k'), ('CR', 0x34, 0x17, 0x00, 'POST-36l'),
              ('CR', 0x3A, 0xB8, 0x00, 'POST-36m'), ('CR', 0x40, 0xFF, 0x30, 'POST-36n, POST-8'),
              ('CR', 0x42, 0x20, 0x00, 'POST-36o'), ('CR', 0x43, 0xFF, 0x00, 'POST-36o'),
              ('CR', 0x45, 0xFF, 0x00, 'POST-36p'), ('CR', 0x50, 0xFF, 0x00, 'POST-36q'),
              ('CR', 0x51, 0xFF, 0x00, 'POST-36q'), ('CR', 0x53, 0xFF, 0x00, 'POST-36r, POST-50a'),
              ('CR', 0x55, 0xFF, 0x00, 'POST-36t'), ('CR', 0x56, 0xFF, 0x00, 'POST-36u'),
              ('CR', 0x57, 0xFF, 0x00, 'POST-36u'), ('CR', 0x63, 0xFF, 0x00, 'POST-36u'),
              ('CR', 0x58, 0x98, 0x00, 'POST-13, POST-36v'), ('CR', 0x65, 0x18, 0x00, 'POST-36x, POST-50d'),
              ('CR', 0x66, 0xC8, 0x00, 'POST-36x, POST-50e'), ('CR', 0x67, 0xF0, 0x00, 'POST-36s'),
              ('CR', 0x69, 0xFF, 0x00, 'POST-36y'), ('CR', 0x6A, 0xFF, 0x00, 'POST-36y')]


def t_post_state(c: RomCtx) -> None:
    """POST after a warm boot that left every S3 register of spec A's POST-36 rows dirty, the locks
    open (SR08 = 06h, CR38 = 48h, CR39 = A5h, CR40 bit 0 = 1), CR58 bits 7, 4, 3 set, 4AE8h = 0031h
    and MISC with clock select 11b: after POST each row holds its value (POST-36b to y), the chip is
    locked (POST-8), CR58 bits 7, 4, 3 = 0 (POST-13; bit 7 a must of POST-18), 4AE8h = 0000h
    (POST-31); MISC bit 3 = 0 at every SR10, SR11 and SR15 write of the MCLK load (POST-26); CR36
    bits 4-0 written only as read, and no write to CR37, CR68 or CR6D and above (POST-36z, CONV-11;
    POST-18 as changed by decision CR68-BOARD forbids CR37 and CR68 bits 7-4, and allows bits 3-0 as a
    per-board build input, which the chip images never write); INT 42h = the system BIOS's
    INT 10h handler before POST and INT 6Dh = the INT 10h entry (TAB-30)."""
    m = Recorder(c.rom)
    m.r['seq'].update(DIRTY_SR)
    m.r['crtc'].update(DIRTY_CR)
    m.r['misc'] = 0x6F
    m.advfunc = 0x0031
    bios10 = struct.pack('<HH', 0xF065, 0xF000)  # the system BIOS's video entry (Machine: an IRET there)
    m.mu.mem_write(0x40, bios10)
    m.wlog, m.tlog = [], []
    m.post()
    bad = []
    for reg, i, mask, want, rule in POST_STATE:
        got = (m.r['seq'] if reg == 'SR' else m.r['crtc']).get(i, 0)
        if got & mask != want:
            bad.append('%s%02X = %02Xh (bits %02Xh should be %02Xh, %s)' % (reg, i, got, mask, want, rule))
    sra6 = 0x40 if Machine.vram == 4 else 0      # SRA bit 6 = 1 only with 4 MB (POST-17)
    if m.r['seq'].get(0x0A, 0) & 0x40 != sra6:
        bad.append('SRA bit 6 = %d with %d MB (POST-17)' % (not sra6, Machine.vram))
    if m.advfunc:
        bad.append('4AE8h = %04Xh (POST-31)' % m.advfunc)
    check(not bad, 'after POST from dirty registers: ' + '; '.join(bad))
    # the MCLK load with a fixed VGA pixel clock selected (POST-26)
    misc, idx, late = 0x6F, 0, []
    for t, port, size, val in m.tlog:
        if port == 0x3C2:
            misc = val & 0xFF
        elif port == 0x3C4:
            idx = val & 0xFF
        if (port == 0x3C4 and size == 2 or port == 0x3C5) and idx in (0x10, 0x11, 0x15) and misc & 0x08:
            late.append('SR%02X with MISC %02Xh' % (idx, misc))
    check(not late, 'the MCLK load with MISC bit 3 = 1, the programmable pixel clock (POST-26): ' + ', '.join(late))
    ci = m.r['ci']
    m.r['ci'] = 0x36
    strap = m._in(m.mu, 0x3D5, 1, None) & 0x1F   # CR36 bits 4-0, the board's strapping
    m.r['ci'] = ci
    wrong = sorted({'CR%02X' % w[1] for w in m.wlog if w[0] == 'CR' and (w[1] in (0x37, 0x68) or w[1] >= 0x6D
                    or w[1] == 0x36 and w[2] & 0x1F != strap)})
    check(not wrong, 'POST wrote %s (POST-36z, POST-14, POST-18, CONV-11)' % ', '.join(wrong))
    v42, v6d, v10 = m.mem(0x42 * 4, 4), m.mem(0x6D * 4, 4), m.mem(0x10 * 4, 4)
    check(v42 == bios10, 'INT 42h = %04X:%04X, expected the system BIOS\'s INT 10h F000:F065 (TAB-30)'
          % struct.unpack('<HH', v42)[::-1])
    check(v6d == v10 and v10[2:] == b'\x00\xC0', 'INT 6Dh = %04X:%04X, INT 10h = %04X:%04X: expected both '
          'the ROM\'s entry (TAB-30)' % (*struct.unpack('<HH', v6d)[::-1], *struct.unpack('<HH', v10)[::-1]))


def t_wake3c3(c: RomCtx) -> None:
    """A board whose setup register is 3C3h (CR65 = 04h, the chip asleep until 3C3h bit 0 = 1;
    DSP-3364P, issue #58): POST adds 3C3h = 01h after the 46E8h sequence and reaches the sign-on,
    and AH=12h BL=32h AL=01h, 00h and BL=35h AL=02h, 03h turn the chip off and on again (issue
    #143)."""
    # a board whose setup register is 3C3h (CR65 bit 2 = 1 at reset, the DSP-3364P): the chip
    # ignores 46E8h and answers nothing until 3C3h bit 0 = 1 (issue #58). POST must wake it,
    # and AH=12h BL=32h must turn it off and on again.
    saved = Machine.setup_3c3
    Machine.setup_3c3 = True
    try:
        m = Recorder(c.rom)
        vec = m.post()
    finally:
        Machine.setup_3c3 = saved
    want = [(0x46E8, 0x10), (0x102, 0x01), (0x46E8, 0x08), (0x3C3, 0x01)]
    check(m.wake == want, 'wake-up writes %s, expected %s'
          % (' '.join('%Xh=%02Xh' % w for w in m.wake), ' '.join('%Xh=%02Xh' % w for w in want)))
    check(not m.r['asleep'], 'the chip is still asleep after POST')
    check(b'Build reinVGA-' in m.tty and m.r['crtc'].get(0x36, 0) >> 5 in (0, 4, 6),
          'POST did not reach the sign-on: %r' % bytes(m.tty))
    if vec[0] != 0xC000:
        raise Skip('the ROM has no INT 10h handler yet')

    def alt(al: int) -> int:
        m.far_call(bytes([0xB3, 0x32, 0xB8, al, 0x12, 0xCD, 0x10, 0xF4]))
        return m.mu.reg_read(UC_X86_REG_AX) & 0xFF

    check(alt(1) == 0x12 and m.r['asleep'], 'BL=32h AL=01h: the chip is still on')
    check(alt(0) == 0x12 and not m.r['asleep'], 'BL=32h AL=00h: the chip did not wake')

    def switch(al: int) -> int:                         # AH=12h BL=35h, the state buffer at 3000:0000
        m.far_call(bytes([0xB8, 0x00, 0x30, 0x8E, 0xC0, 0x31, 0xD2, 0xB3, 0x35, 0xB8, al, 0x12, 0xCD, 0x10, 0xF4]))
        return m.mu.reg_read(UC_X86_REG_AX) & 0xFF

    # BL=35h turns the decoders off and on with BL=32h's code, so through 3C3h as well (issue #143)
    check(switch(2) == 0x12 and m.r['asleep'], 'BL=35h AL=02h: the chip is still on')
    check(switch(3) == 0x12 and not m.r['asleep'], 'BL=35h AL=03h: the chip did not wake')
    c.note('3C3h board: POST, BL=32h and BL=35h wake the chip')


class _DramLog(Recorder):
    """t_dram_init: the 3DAh reads and CRTC writes in order until the first write to A0000h-AFFFFh,
    and the registers then; stuck = True holds 3DAh bit 0 at 1 until then (a CRTC that does not run)."""

    def __init__(self, rom: bytes, stuck: bool) -> None:
        self.stuck = stuck
        self.events: list[tuple[str, int]] = []      # ('in', 3DAh bit 0) or ('cr', index written)
        self.at_write: dict[str, int] | None = None   # the registers at the first video memory write
        super().__init__(rom)

        def first(uc: Any, acc: int, addr: int, size: int, val: int, ud: Any) -> None:
            if self.at_write is None:
                cr = self.r['crtc']
                self.at_write = {'misc': self.r['misc'], 'cr11': cr.get(0x11, 0), 'cr17': cr.get(0x17, 0),
                                 'cr3a': cr.get(0x3A, 0)}
        self.mu.hook_add(UC_HOOK_MEM_WRITE, first, None, 0xA0000, 0xAFFFF)

    def _in(self, uc: Any, port: int, size: int, ud: Any) -> int:
        v = Machine._in(self, uc, port, size, ud)
        if port == 0x3DA and self.at_write is None:
            if self.stuck:
                v |= 0x01
            self.events.append(('in', v & 1))
        return v

    def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        Recorder._out(self, uc, port, size, val, ud)
        if self.at_write is None and port in (0x3D4, 0x3D5, 0x3B4, 0x3B5) and (size == 2 or port & 1):
            self.events.append(('cr', self.r['ci']))


def _blanks(events: list[tuple[str, int]]) -> tuple[int, int]:
    """(complete blanking periods, 3DAh reads) since the last write to CR00-CR18 or CR3A."""
    last = max((k for k, (e, i) in enumerate(events) if e == 'cr' and (i <= 0x18 or i == 0x3A)), default=-1)
    bits = [b for e, b in events[last + 1:] if e == 'in']
    n, phase = 0, 0                                  # phase: 0 wait for 0, 1 for 1, 2 for 0 again
    for b in bits:
        if (phase, b) in ((0, 0), (2, 0)):
            n += phase == 2
            phase = 1
        elif (phase, b) == (1, 1):
            phase = 2
    return n, len(bits)


def t_dram_init(c: Ctx) -> str:
    """POST-41 (decision A-1, issue #388): before POST's first video memory write the CRTC runs mode
    03h's timing with a refresh count of three a line (MISC bit 0 = 1 for 3DAh, CR17 bit 7 = 1, CR11
    bit 6 = 0, CR3A bit 2 = 0) and at least ceil(8 / 3) = 3 complete blanking periods have passed since
    the timing was last written. With 3DAh bit 0 stuck at 1 (a CRTC that does not run) the wait ends
    after at most 65536 reads a phase and POST still finds the card's memory."""
    notes = []
    for stuck in (False, True):
        m = _DramLog(c.rom, stuck)
        m.post()
        w = m.at_write
        assert w is not None, 'no video memory write in POST'
        tag = 'stuck 3DAh' if stuck else 'running CRTC'
        check(w['misc'] & 1 and w['cr17'] & 0x80 and not w['cr11'] & 0x40 and not w['cr3a'] & 0x04,
              '%s: at the first video memory write MISC %02Xh, CR11 %02Xh, CR17 %02Xh, CR3A %02Xh; expected '
              'MISC bit 0 = 1, CR17 bit 7 = 1, CR11 bit 6 = 0, CR3A bit 2 = 0' % (tag, w['misc'], w['cr11'],
                                                                                w['cr17'], w['cr3a']))
        n, reads = _blanks(m.events)
        if stuck:
            check(reads <= 65536 + 16, '%s: %d reads of 3DAh before the first write' % (tag, reads))
            check(m.r['crtc'].get(0x36, 0) >> 5 == {1: 6, 2: 4, 4: 0}[Machine.vram],
                  '%s: CR36 %02Xh after POST, not the card\'s %d MB' % (tag, m.r['crtc'].get(0x36, 0), Machine.vram))
        else:
            check(n >= 3, '%s: %d complete blanking periods before the first video memory write, expected 3'
                  % (tag, n))
        notes.append('%s: %d blanks in %d reads' % (tag, n, reads))
    return '; '.join(notes)


def t_power_up(c: RomCtx) -> None:
    """POST waits at least 2 ms of machine time before its first access to the chip (the 46E8h
    wake-up), with PIT channel 0 in mode 3 (counting by 2) and in mode 2, and not more than 5 ms
    (POST-41: the DRAM sheets ask for at most 500 us; the 2 ms are the owner's choice)."""
    # the virtual clock counts PIT clocks (1193182 a second): 2 ms = 2387, 5 ms = 5966; the ROM
    # asks for 4800 counts of channel 0, 2400 clocks in mode 3 and 4800 in mode 2 (pit_delay)
    for mode in (3, 2):
        m = Recorder(c.rom)
        m.pit[0x40]['mode'] = mode
        t0 = m.t
        m.post()
        assert m.t_wake is not None, 'no 46E8h write in POST'
        ms = (m.t_wake - t0) * 1000 / 1193182
        check(2.0 <= ms <= 5.0, 'PIT channel 0 in mode %d: the first 46E8h write after %.2f ms, '
              'expected 2 to 5 ms (the power-up pause)' % (mode, ms))
        c.note('mode %d: %.2f ms' % (mode, ms))


def seq_writes(tlog: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int]]:
    """(time, index, value) of every sequencer data write in a Recorder.tlog: an index word to 3C4h
    or a byte to 3C5h after an index byte."""
    out: list[tuple[int, int, int]] = []
    idx = 0
    for t, port, size, val in tlog:
        if port == 0x3C4:
            idx = val & 0xFF
            if size == 2:
                out.append((t, idx, val >> 8))
        elif port == 0x3C5:
            out.append((t, idx, val & 0xFF))
    return out


def t_mclk_pause(c: RomCtx) -> None:
    """After the MCLK load (SR15 bit 0 written 1, then 0) POST waits at least 250 us of machine time
    before its next OUT that is not to the PIT (POST-29; MCLK_PAUSE, 600 counts of channel 0: 300 PIT
    clocks in mode 3, 600 in mode 2; project choice, issue #182), and not more than 1 ms."""
    for mode in (3, 2):
        m = Recorder(c.rom)
        m.pit[0x40]['mode'] = mode
        m.tlog = []
        m.post()
        sw = seq_writes(m.tlog)
        k = next((k for k in range(1, len(sw)) if sw[k][1] == 0x15 and not sw[k][2] & 1
                  and sw[k - 1][1] == 0x15 and sw[k - 1][2] & 1), None)
        assert k is not None, 'PIT mode %d: no MCLK load (SR15 bit 0 = 1, then 0) in POST' % mode
        t_load = sw[k][0]
        t_next = next((t for t, port, _s, _v in m.tlog if t > t_load and not 0x40 <= port <= 0x43), None)
        assert t_next is not None, 'PIT mode %d: no OUT after the MCLK load' % mode
        us = (t_next - t_load) * 1e6 / 1193182
        check(250 <= us <= 1000, 'PIT channel 0 in mode %d: the next OUT %.0f us after the MCLK load, '
              'expected 250 to 1000 us (MCLK_PAUSE)' % (mode, us))
        c.note('mode %d: %.0f us' % (mode, us))


def t_dclk_pll(c: RomCtx) -> None:
    """On a board whose DCLK PLL does not run after power-on (Machine.dclk_dead: 3DAh stands, AR00-AR0F
    and the DAC take no write, the Hercules Terminator 64 at some power-ons, issue #182), POST powers
    the PLL down (SR14 bit 0 = 1) for at least 10 ms of machine time and up again, waits at least 10 ms
    before its next OUT that is not to the PIT, and does it before the MCLK load (SR15 bit 0), the
    first of the clock steps. After POST the display runs and mode 03h's attribute palette (AR00-AR0F,
    IBM VGA) and DAC (entry 07h 2Ah 2Ah 2Ah, 3Fh 3Fh 3Fh 3Fh) are loaded (post_dclk_pll, project
    choice)."""
    saved = Machine.dclk_dead
    Machine.dclk_dead = True
    try:
        m = Recorder(c.rom)
        m.tlog = []
        m.post()
    finally:
        Machine.dclk_dead = saved
    dp = m.r['dpll']
    assert [v for _t, v in dp] == [1, 0], 'SR14 bit 0 in POST: %s, expected 1 then 0' % [v for _t, v in dp]
    down = (dp[1][0] - dp[0][0]) * 1000 / 1193182
    check(down >= 10, 'the DCLK PLL powered down %.2f ms, expected at least 10 ms' % down)
    t_next = next((t for t, port, _s, _v in m.tlog if t > dp[1][0] and not 0x40 <= port <= 0x43), None)
    assert t_next is not None, 'no OUT after the DCLK PLL power-up'
    up = (t_next - dp[1][0]) * 1000 / 1193182
    check(up >= 10, 'the next OUT %.2f ms after the DCLK PLL power-up, expected at least 10 ms' % up)
    t_mclk = next((t for t, i, v in seq_writes(m.tlog) if i == 0x15 and v & 1), None)
    check(t_mclk is not None and t_mclk > dp[1][0], 'the MCLK load does not come after the DCLK PLL restart')
    check(not m._dclk_stopped(), 'the pixel clock is still stopped after POST')
    ar = [m.r['atc'].get(i, 0) for i in range(16)]
    want = [0, 1, 2, 3, 4, 5, 0x14, 7, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F]
    check(ar == want, 'AR00-AR0F after POST: %s, expected %s' % (' '.join('%02X' % v for v in ar),
                                                                 ' '.join('%02X' % v for v in want)))
    check(list(m.dac[7]) == [0x2A] * 3 and list(m.dac[0x3F]) == [0x3F] * 3,
          'DAC entries 07h, 3Fh after POST: %s %s' % (list(m.dac[7]), list(m.dac[0x3F])))
    c.note('PLL down %.1f ms, next OUT %.1f ms after it' % (down, up))


def dclk_ok(sr12: int, sr13: int) -> bool:
    """SR12/SR13 a valid pixel clock PLL setting: N >= 1 and M >= 1 (PLL-2), the VCO 14.31818 MHz x
    (M + 2) / (N + 2) within 135-270 MHz (PLL-1, MODE-119)."""
    n, m = sr12 & 0x1F, sr13 & 0x7F
    return n >= 1 and m >= 1 and 135 <= 14.31818 * (m + 2) / (n + 2) <= 270


def t_dclk_load(c: RomCtx) -> None:
    """The pixel clock PLL gets no setting but a valid one or the mode's own from SR12/SR13 (issue
    #320). With SR15 bit 1 = 1 a MISC write with clock select 11b loads SR12/SR13 into the PLL
    (T64-PLL-1, POST-24). POST leaves them at a valid setting while MISC selects a fixed clock, and
    every VESA mode set that selects 11b has written the mode's own SR12/SR13 when it writes MISC
    (MODE-121), here from 00h/00h, what POST left there before the fix."""
    m = Recorder(c.rom)
    if m.post()[0] != 0xC000:
        raise Skip('the ROM has no INT 10h handler yet')
    s12, s13 = m.r['seq'].get(0x12, 0), m.r['seq'].get(0x13, 0)
    check(dclk_ok(s12, s13), 'SR12/SR13 after POST %02Xh/%02Xh: not a valid PLL setting' % (s12, s13))
    check(m.r['misc'] & 0x0C != 0x0C, 'MISC %02Xh after POST: clock select 11b' % m.r['misc'])
    bad, seen = [], 0
    for mode in FIFO_M:
        m.r['seq'][0x12] = m.r['seq'][0x13] = 0
        m.tlog = []
        m.far_call(b'\xB8\x02\x4F\xBB' + (mode | 0x8000).to_bytes(2, 'little') + b'\xCD\x10\xF4')
        cur = {0x12: 0, 0x13: 0}
        loads = []
        idx = 0
        for _t, port, size, val in m.tlog:
            if port == 0x3C4:
                idx = val & 0xFF
                if size == 2 and idx in cur:
                    cur[idx] = val >> 8
            elif port == 0x3C5 and idx in cur:
                cur[idx] = val & 0xFF
            elif port == 0x3C2 and val & 0x0C == 0x0C:
                loads.append((cur[0x12], cur[0x13]))
        m.tlog = None
        final = (m.r['seq'].get(0x12, 0), m.r['seq'].get(0x13, 0))
        if not loads:
            continue
        seen += 1
        wrong = [ld for ld in loads if ld != final]
        if wrong:
            bad.append('%03Xh: MISC loads %s, the mode\'s clock %02Xh/%02Xh'
                       % (mode, ', '.join('%02Xh/%02Xh' % ld for ld in wrong), final[0], final[1]))
    check(seen > 0, 'no VESA mode set wrote MISC with clock select 11b')
    check(not bad, '; '.join(bad))
    c.note('POST SR12/SR13 %02Xh/%02Xh; %d mode sets with clock select 11b' % (s12, s13, seen))


def t_engine_warm(c: RomCtx) -> None:
    """A warm boot that finds the graphics engine busy (a command a display driver started): POST
    writes SR10/SR11 (the MCLK) only after the engine reports idle. An engine that never goes idle
    is reset (42E8h bits 15-14 = 10b) before the MCLK is loaded, within 300 ms, and POST goes on to
    the sign-on (post_engine_wait; project choice, owner 28 November 2026)."""
    m = Recorder(c.rom)
    m.tlog = []
    busy_end = m.t + 12 * 1193182 // 1000               # busy for 12 ms: past the 2 ms power-up pause
    m.engine.busy_until = busy_end
    m.post()
    t10 = next((t for t, i, _v in seq_writes(m.tlog) if i in (0x10, 0x11)), None)
    assert t10 is not None, 'no SR10/SR11 write in POST'
    check(t10 >= busy_end, 'engine busy until %d: SR10/SR11 written at %d, before it was idle'
          % (busy_end, t10))
    m = Recorder(c.rom)
    m.tlog = []
    t0 = m.t
    m.engine.stuck = True
    m.post()
    t10 = next((t for t, i, _v in seq_writes(m.tlog) if i in (0x10, 0x11)), None)
    assert t10 is not None, 'stuck engine: no SR10/SR11 write in POST'
    resets = [t for t, port, _s, v in m.tlog if port == 0x42E8 and v & 0xC000 == 0x8000 and t < t10]
    check(bool(resets), 'stuck engine: no engine reset (42E8h bits 15-14 = 10b) before the MCLK load')
    ms = (t10 - t0) * 1000 / 1193182
    check(ms <= 300, 'stuck engine: the MCLK loaded %.0f ms after the call, expected at most 300 ms' % ms)
    check(b'S3 ' in m.tty, 'stuck engine: no sign-on after POST')
    c.note('stuck engine: MCLK after %.0f ms' % ms)


def t_vplus(c: RomCtx) -> None:
    """rom.post.trio64vplus: vplus is the S3 86C765 (Trio64V+), trio64 the S3 86C764 (Trio64; vgaemu.CHIPS).
    The Trio64V+ rows of POST, built into 86c765_*.vbi (its profile's HAS_x) and run on the Trio64V+ model
    (--chip 765) with CR2F 40h, 41h, 54h and CR6F bit 0 = 0 and 1: POST never reads CR6F (#267),
    so the Trio64-compatible mode takes the same rows. 3C3h = 01h is written after the unlock even
    though the chip answered the 46E8h wake-up (POST-46); CR65 bits 4-3 cleared from 18h
    (POST-50d); CR66 bit 3 cleared from 88h while bit 7 is still 1, bit 7 after (POST-50e, REG-2);
    the sign-on names the chip, the memory size and 1-cycle EDO (POST-44, POST-47). On the Trio64 model
    (86C764-P): CR65 bit 2 kept (its setup port select, from 1Ch to 04h), the CR66 order the same.
    The 3C3h write is the image's, on any model: 01h from an image whose profile has HAS_3C3_WAKE
    (86c765_*.vbi), none from the others (86c764_*.vbi); the chip and the CR65 values are the model's."""
    vp = Machine.chip == 'vplus'
    cases = ((0x40, 0), (0x41, 0), (0x54, 0), (0x54, 1)) if vp else ((Machine.cr2f, 0),)
    saved = Machine.cr2f
    try:
        for cr2f, cr6f in cases:
            Machine.cr2f = cr2f
            what = '%s CR2F %02Xh CR6F %02Xh' % (CHIPS[Machine.chip]['name'], chip_ids()[2], cr6f)
            m = Recorder(c.rom)
            m.r['crtc'].update({0x65: 0x18 if vp else 0x1C, 0x66: 0x88, 0x6F: cr6f})
            m.r['cr6f_reads'] = 0
            log: list[Any] = []
            m.wlog = log
            m.post()
            check(m.r['cr6f_reads'] == 0, '%s: POST read CR6F %d times (#267)' % (what, m.r['cr6f_reads']))
            wake = rom_has('HAS_3C3_WAKE')          # the image's (its profile, POST-46), on any model
            check(m.p3c3 == ([0x01] if wake else []), '%s: 3C3h writes %s in POST, expected %s'
                  % (what, m.p3c3, '01h' if wake else 'none'))
            cr65, cr66 = m.r['crtc'].get(0x65, 0), m.r['crtc'].get(0x66, 0)
            want65 = 0x00 if vp else 0x04
            check(cr65 == want65 and cr66 & 0xC8 == 0, '%s: CR65/CR66 = %02Xh/%02Xh after POST, expected '
                  '%02Xh/bits 7-6 and 3 = 0' % (what, cr65, cr66, want65))
            w66 = [(new, old) for reg, i, new, old, *_ in log if reg == 'CR' and i == 0x66]
            clear3 = next((k for k, (new, old) in enumerate(w66) if old & 0x08 and not new & 0x08), None)
            check(clear3 is not None and w66[clear3][0] & 0x80, '%s: CR66 writes %s (new, old): bit 3 not '
                  'cleared while bit 7 = 1 (REG-2)' % (what, w66))
            if vp and rom_has('HAS_EDO1'):
                # the size the model has (--vram), which POST finds (rom.post.memsize, POST-48)
                want = 'S3 86C765 Video BIOS. Version '
                check(want.encode() in m.tty, '%s: sign-on %r, expected %r' % (what, bytes(m.tty), want))
                want = '\r\nTrio64V+ rev %02X, %dMB 1-cycle EDO at ' % (chip_ids()[2], Machine.vram)
                check(want.encode() in m.tty, '%s: sign-on %r, expected %r' % (what, bytes(m.tty), want))
    finally:
        Machine.cr2f = saved
    c.note('3 Trio64V+ IDs and the compatible mode' if vp else 'a Trio64: no Trio64V+ rows')


def t_quiet(c: RomCtx) -> None:
    """POST makes no sound: no 61h write with the speaker data bit set."""
    m, _ = c.posted()
    # POST may time its hold on PIT channel 2 with the speaker off: no 61h write with the
    # speaker data bit (1) set, and port 61h as found at the end
    loud = [v for v in m.p61 if v & 0x02]
    check(not loud, 'POST turned the speaker on (61h writes %s)' % ['%02Xh' % v for v in loud[:4]])
    c.note('%d PIT channel 2 commands (setup and latches), %d 61h writes' % (sum(1 for v in m.p43 if v & 0xC0 == 0x80),
                                                             len(m.p61)))


def t_hold(c: RomCtx) -> None:
    """POST holds the sign-on about 4 s (73 x 65536 PIT clocks on channel 2, 4.01 s; owner, 13
    December 2026, so it can be read on the Dell LCD; 1.92 s from 28 November) before it returns:
    timed from the hold's count load on port 42h to the return."""
    m = Recorder(c.rom)
    m.tlog = []
    m.post()
    t42 = [t for t, port, _s, _v in m.tlog if port == 0x42]
    assert t42, 'no PIT channel 2 count load in POST (the hold)'
    # the virtual clock counts PIT clocks: 73 periods of 65536 are 4.010 s of machine time
    s = (m.t - t42[-1]) / 1193182
    check(3.98 <= s <= 4.04, 'the hold lasted %.3f s of machine time, expected 4.01 s (73 periods)' % s)
    c.note('%.3f s' % s)


def t_once(c: RomCtx) -> None:
    """A second init call while INT 10h is ours runs the whole POST again (POST-27, POST-34): the
    MCLK loaded, SRD = 00h, mode 03h, the sign-on; but INT 10h is not hooked a second time (INT 42h
    stays the system BIOS's) and there is no second hold. After a warm reset (INT 10h the
    system BIOS's again) the init runs as a first call, with the hold."""
    m = Recorder(c.rom)                          # a machine of its own: the shared one stays as POST left it
    m.post()
    mclk = (m.r['seq'].get(0x10), m.r['seq'].get(0x11))
    vecs = m.mem(0x40, 4), m.mem(0x42 * 4, 4)
    # the dirty side's case (finding of 28 November 2026, issue #189): mode 13h, another MCLK,
    # SRD = F0h (sync off) left by a program, then the entry called again with AX = 0048h
    m.int10(0x0013)
    m.r['seq'].update({0x10: 0x22, 0x11: 0x33, 0x0D: 0xF0})
    p43, g61, tty, t = len(m.p43), len(m.p61), len(m.tty), m.t
    m.far_call(b'\xB8\x48\x00\x9A\x03\x00\x00\xC0\xF4', limit=200_000_000)  # mov ax,0048h ; call far C000:0003
    got = (m.r['seq'].get(0x10), m.r['seq'].get(0x11))
    check(got == mclk, 'a second init call: SR10/SR11 %s, expected the MCLK of POST %s (POST-27)'
          % ('/'.join('%02Xh' % (v or 0) for v in got), '/'.join('%02Xh' % (v or 0) for v in mclk)))
    # 00h is our value; on the 765 image POST-36e would also allow bits 1-0 = 11b (decision SRD-LPB, issue #504)
    check(m.r['seq'].get(0x0D, 0) == 0, 'a second init call: SRD %02Xh, expected 00h (POST-36e)'
          % m.r['seq'].get(0x0D, 0))
    check(m.mem(0x449, 1) == b'\x03', 'a second init call: mode %02Xh, expected 03h (POST-34)' % m.mem(0x449, 1)[0])
    check(len(m.tty) > tty, 'a second init call did not print the sign-on (POST-39)')
    check((m.mem(0x40, 4), m.mem(0x42 * 4, 4)) == vecs, 'a second init call changed INT 10h/42h: %r, before %r'
          % ((m.mem(0x40, 4), m.mem(0x42 * 4, 4)), vecs))
    ch2 = sum(1 for v in m.p43[p43:] if v & 0xC0 == 0x80)
    check(ch2 == 0 and len(m.p61) == g61 and (m.t - t) / 1193182 < 1.0,
          'a second init call held again: %d channel 2 commands, %d 61h writes, %.2f s'
          % (ch2, len(m.p61) - g61, (m.t - t) / 1193182))
    # a warm reset (Ctrl+Alt+Del): RAM survives, the system BIOS puts its own INT 10h vector
    # back; the init must run again. On a machine of its own, so the shared one stays as POST
    # left it
    m = Recorder(c.rom)
    m.post()
    tty = len(m.tty)
    ivt = m.mem(0x40, 4)
    m.mu.mem_write(0x40, struct.pack('<HH', 0xF065, 0xF000))
    m.mu.mem_write(0x449, b'\x07')
    m.far_call(b'\xB8\x48\x00\x9A\x03\x00\x00\xC0\xF4', limit=200_000_000)  # mov ax,0048h ; call far C000:0003
    check(len(m.tty) > tty, 'after a warm reset the init did not run again (no sign-on)')
    check(m.mem(0x42, 2) == b'\x00\xC0' and m.mem(0x449, 1) == b'\x03',
          'after a warm reset: INT 10h %r, mode %r' % (m.mem(0x40, 4), m.mem(0x449, 1)))
    check(m.mem(0x40, 4) == ivt, 'INT 10h %r after the warm reset, %r before' % (m.mem(0x40, 4), ivt))


LAYER_MODES = (0x03, 0x07, 0x04, 0x06, 0x0D, 0x12, 0x13, 0x100, 0x101, 0x102, 0x104, 0x108, 0x10F, 0x111, 0x112)


def t_layers(c: Ctx) -> str:
    """rom.image.layers: generic code touches no extension register (src/rom/CLAUDE.md, "Layers").
    Both images built from this source (build.py --chip, every profile, with --symbols) run on the
    model: POST, then in a mode of each kind (LAYER_MODES: text, CGA, planar, 256 colours, VESA
    text, planar, 8, 16 and 32 bits a pixel) the calls of romcompare.mode_calls, then
    romcompare.GLOBAL_CALLS. Each access to CR2D and up, SR08 and up, 46E8h, 102h, 4AE8h or an
    engine port is put on the routine responsible (layercheck.py: the innermost on the call stack
    that is no access helper); none may be in a file of Layer: generic."""
    from layercheck import LayerMachine, Symbols
    from romcompare import BUF, GLOBAL_CALLS, mode_calls
    sys.path.insert(0, os.path.join(REPO, 'src', 'rom'))
    import chips
    nasm = need_nasm()
    fonts = os.path.join(c.build, 'fonts')
    if not os.path.isdir(fonts):
        raise Skip('%s not found (make fonts)' % fonts)
    bad: list[str] = []
    touched = 0
    with tempfile.TemporaryDirectory() as td:
        for chip in chips.codes():
            rom, sym = os.path.join(td, chip + '.vbi'), os.path.join(td, chip + '.sym')
            subprocess.run([sys.executable, os.path.join(REPO, 'src', 'rom', 'build.py'), '--nasm', nasm, '--fonts',
                            fonts, '-o', rom, '--chip', chip, '--sha', '00000000', '--symbols', sym],
                           check=True, capture_output=True)
            m = LayerMachine(open(rom, 'rb').read()[:IMAGE], Symbols(sym))
            m.post()
            m.mu.mem_write(BUF * 16, bytes(b for i in range(0x8000) for b in (0x40 + i % 40, 0x10 + i % 0x70)))
            for mode in LAYER_MODES:
                calls = [{'ax': 0x4F02, 'bx': mode} if mode > 0xFF else {'ax': mode}]
                for regs in calls + mode_calls(m.mem(0x484, 1)[0], struct.unpack('<H', m.mem(0x44A, 2))[0],
                                               max(1, m.mem(0x485, 1)[0])):
                    m.int10(**regs)
            for regs in GLOBAL_CALLS:
                m.int10(**regs)
            touched += len(m.touched)
            bad += ['%s.vbi %s' % (chip, b) for b in m.generic()]
    check(not bad, 'generic code touches extension registers: ' + '; '.join(bad[:8]))
    return '%d images, %d (register, routine) touches, none from generic code' % (len(chips.codes()), touched)


def t_listing(c: Ctx) -> str:
    """rom.image.listing: the code map make coverage takes from NASM's listing (codemap.listing_code,
    issue #394) belongs to the image and finds the code where it is, for both images."""
    import codemap
    sys.path.insert(0, os.path.join(REPO, 'src', 'rom'))
    import chips
    nasm = need_nasm()
    fonts = os.path.join(c.build, 'fonts')
    if not os.path.isdir(fonts):
        raise Skip('%s not found (make fonts)' % fonts)
    out = []
    with tempfile.TemporaryDirectory() as td:
        for chip in chips.codes():
            rom, lst, mapf = (os.path.join(td, chip + ext) for ext in ('.vbi', '.lst', '.map'))
            subprocess.run([sys.executable, os.path.join(REPO, 'src', 'rom', 'build.py'), '--nasm', nasm, '--fonts',
                            fonts, '-o', rom, '--chip', chip, '--vendor', '0x10B7', '--listing', lst, '--map', mapf],
                           check=True, capture_output=True)
            image = open(rom, 'rb').read()[:IMAGE]
            code, bad = codemap.listing_code(image, lst, mapf)
            check(not bad, '%s: %d listed bytes differ from the image, first at %04Xh' % (chip, len(bad), bad[0] if bad else 0))
            top = codemap.section_starts(mapf)['modedata']
            check(not any(code[top:]), '%s: code in modedata or fonts' % chip)
            check(code[0:3] == b'\0\0\0' and code[3:6] == b'\1\1\1', '%s: header bytes 0-5 taken as %r'
                  % (chip, bytes(code[:6])))
            out.append('%s.vbi %d code bytes' % (chip, sum(code)))
    return ', '.join(out)


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('rom.image.header', RomTest(t_header), 'rom emu cleanroom clean'),
    ('rom.image.unchanged_by_post', RomTest(t_image), 'rom emu cleanroom clean'),
    ('rom.image.driver_reads', RomTest(t_driver_reads), 'rom vbe emu cleanroom clean'),
    ('rom.image.mclk_build', t_mclk_build, 'rom s3 emu cleanroom clean'),
    ('rom.image.cr68_build', t_cr68_build, 'rom s3 emu cleanroom clean'),
    ('rom.image.sra7_build', t_sra7_build, 'rom s3 emu cleanroom clean'),
    ('rom.image.layers', t_layers, 'rom s3 emu cleanroom clean'),
    ('rom.image.listing', t_listing, 'rom emu cleanroom clean'),
    ('rom.image.dmt_timings', t_dmt_timings, 'vbe emu cleanroom clean'),
    ('rom.post.wake_and_return', RomTest(t_wake_and_return), 'rom emu cleanroom clean'),
    ('rom.post.signon', RomTest(t_signon), 'rom emu cleanroom clean'),
    ('rom.post.signon_chips', RomTest(t_signon_chips), 'rom emu cleanroom clean'),
    ('rom.post.signon_timing', RomTest(t_signon_timing), 'rom emu cleanroom clean'),
    ('rom.post.memsize', RomTest(t_memsize), 'rom emu cleanroom clean'),
    ('rom.post.memsize_bank', t_memsize_bank, 'rom emu vram cleanroom clean'),
    ('rom.post.memsize_none', t_memsize_none, 'rom emu vram cleanroom clean'),
    ('rom.post.pci_address', RomTest(t_post_pci), 'rom emu cleanroom clean'),
    ('rom.post.warm_boot_state', RomTest(t_post_state), 'rom emu cleanroom clean'),
    ('rom.post.board_3c3', RomTest(t_wake3c3), 'rom emu cleanroom clean'),
    ('rom.post.dram_init', t_dram_init, 'rom emu cleanroom clean'),
    ('rom.post.power_up_delay', RomTest(t_power_up), 'rom emu cleanroom clean'),
    ('rom.post.mclk_pause', RomTest(t_mclk_pause), 'rom emu cleanroom clean'),
    ('rom.post.dclk_pll_dead', RomTest(t_dclk_pll), 'rom emu cleanroom clean'),
    ('rom.post.dclk_load', RomTest(t_dclk_load), 'rom emu cleanroom clean'),
    ('rom.post.engine_busy', RomTest(t_engine_warm), 'rom emu cleanroom clean'),
    ('rom.post.trio64vplus', RomTest(t_vplus), 'rom emu cleanroom clean'),
    ('rom.post.no_sound', RomTest(t_quiet), 'rom emu cleanroom clean'),
    ('rom.post.signon_hold', RomTest(t_hold), 'rom emu cleanroom clean'),
    ('rom.post.second_init', RomTest(t_once), 'rom emu cleanroom clean'),
]
