#!/usr/bin/env python3
"""Write the data of the VESA modes, from the public timings and spec B's rules: the rows, ModeInfoBlock
heads and parameter table entries (src/rom/vga/vbe/vesamodes.inc, generic), and the S3 registers of
each mode in the same order (src/rom/s3-trio64/vbe/vesaregs.inc, the family's).

    python3 src/rom/vesaparm.py [--dir src/rom] [--mclk 50.11] [--chip 764]
    python3 src/rom/vesaparm.py --check     exit 1 when the two files differ from what it generates

The display FIFO M depends on the MCLK the ROM loads (build.py --mclk), so the vesaregs.inc in the
tree is the one for the default MCLK (50.11 MHz, build.py MCLK_DEFAULT) and build.py writes the one
for the MCLK of each build itself (generate()); --mclk takes the PLL's output in MHz. The M depends
on the unit of the image's chip too, its profile's HAS_FIFO_M_MCLK (--chip reads the profile
through chips.py, as build.py does: the Trio64V+ counts M in MCLKs and has one M for all modes), so
the file in the tree is the 86c764_m50.vbi one. vesamodes.inc depends on neither.

Every VBE 1.2 mode (VBE12 4, standards/vesa/vbe12.txt) this ROM lists, with its registers derived
here by the formulas of spec B (cleanroom-facts/common/cleanroom/spec-b-modeset.md and
cleanroom-facts/s3/cleanroom/spec-b-modeset.md, MODE-104 to MODE-136) from one timing each, and nothing else:

- DMT: VESA Display Monitor Timing 1.0 rev. 13 (standards/vesa/VESA-DMT-1.13.pdf, the owner's copy;
  public copy https://glenwing.github.io/docs/VESA-DMT-1.13.pdf): 640x480, 800x600, 1024x768 and
  1280x1024 at 60 Hz.
- IBM: the VGA's 400- and 350-line timings as VGATEST's tables carry them
  (src/tools/validate/vgaref.inc, modes 03h and 10h; bios-rules MODE-11), read with vgaparm.py.
- Ferraro Table 9.6 (the cleared extract, through vgaparm.py): the sequencer, attribute and
  graphics registers of the planar mode 12h and of 8-dot text (mode 03h at 200 lines).

The modes (VBE12 4) and why some are not listed:

  100h 640x400x8      IBM 400 lines   101h 640x480x8      DMT       102h 800x600x4 planar  DMT
  103h 800x600x8      DMT             104h 1024x768x4     DMT       105h 1024x768x8        DMT
  107h 1280x1024x8    DMT, colour mode 8 (two pixels a VCLK, CLK-3), 2 MB
  108h 80x60 text     DMT 480         109h-10Ch 132x25, 132x43, 132x50, 132x60 text (TEXT132)
  10Dh-10Fh 320x200 in 15, 16, 32 bpp: IBM 400 lines, double-scanned, the pixel at DCLK / 2 (CLK-7)
  110h-117h 640x480, 800x600, 1024x768 in 15, 16, 32 bpp (no 1024x768x32)
  not listed: 106h (1280x1024x4 needs 108 MHz; a planar mode runs in colour mode 0, 80 MHz at most,
  T32/64 table 8-1, CLK-1; MODE-102 (all modes), answering Q-2026-11-24-4), 118h (65 MHz above the
  50 MHz of 32 bpp, colour mode 13, CLK-1), 119h-11Bh (108 MHz above 80 MHz in 15/16 bpp and 50 MHz
  in 32 bpp, CLK-1; 11Bh needs more than 4 MB as well). The
  data book's resolution table (T32/64 1.6, table 1-2) lists 1024x768x32 and 1280x1024x16 only
  interlaced, which these modes may not be (MODE-105).
  109h-10Ch run at a DCLK of 40 MHz or below (spec C open question 18, answering Q-2026-11-24-5):
  ROM 0.1.16 to 0.8.6 held them back, because at their old 41.5 MHz DCLK the data book wants CR31
  bit 6 (high speed text font fetch, T64-CLK-2), with which the DSP-3364P locked up the machine at
  the next access to video memory, and without it the picture was garbled (card runs, issue #98).
  10Bh and 10Ch are listed too, on the line of 109h and 10Ah (project choice, spec C open question
  1 leaves it to the project; the data book's feature list names 132 columns by 43 rows, T32/64
  1.6; FreeDOS MODE reaches all four, FD-14). HELD stays for a mode to be held back again.

The rules each value follows (spec B unless named):

- Pixels per character clock (PPC): 8 (MODE-108), but 4 in colour modes 9 and 10 (15/16 bpp): one
  pixel of two bytes each VCLK (T32/64 8.1.3) with the horizontal values in units of 8 bytes
  (MODE-109 (all modes), answering Q-2026-11-24-1; the card runs of 110h-117h matched it). Colour
  mode 8 halves DCLK (SR15 bit 4) and takes two pixels a VCLK, so a character clock stays 8 pixels.
- The horizontal values (MODE-111) in character clocks; the blank from the end of the active line
  to HT - 2 (MODE-112, from the card runs of issue #50), but at most 64 character clocks and the
  sync pulse DMT's width but at most 32, with CR5D bits 3 and 5 at 0 (MODE-113 (all modes),
  answering Q-2026-11-24-2; issue #90). The end compare ends a pulse at the first character clock
  after its start whose low 6 (blank) or 5 (sync) bits equal the field, so a field equal to the low
  bits of the start gives the full 64 or 32. Only 116h and 117h reach the limits: blank 64 for 78
  (the rest up to HT - 2 shows the overscan colour), sync 32 for DMT's 34; the summary notes name
  them.
- The vertical values (MODE-115), line compare 7FFh (MODE-116); the vertical blank ends at VT - 2
  (MODE-115, decision VBLANK-2, answering Q-2026-11-26-1): on the DSP-3364P (86C764X) a blank end
  of VT - 1 was not met and blanking ran on into the next frame, a black band at the top in 800x600
  and 1024x768, gone with VT - 2 (issue #152), the vertical twin of MODE-112.
- DCLK by MODE-119 (the first N within 0.5 %), the PLL at the pixel rate, twice it where SR15 bit 4
  halves DCLK (10Dh-10Fh, CLK-7; 107h, colour mode 8); the limits of T32/64 table 8-1 (CLK-1).
- The memory refresh count n in CR3A (MODE-130) from the line rate of the DCLK produced.
- The display FIFO M, two values a mode, by the installed memory (MODE-137, answering
  Q-2026-11-26-2; issue #156; #157 plans a measured one). The bound: each of
  the M + 1 cycles an entry cycle of 9 MCLKs, the slowest T32/64 7.4 gives ("6-9 MCLKs", T64-MEM-8), at the
  MCLK the build loads (POST-23; ROM 0.1.29 to 0.8.9 used the slowest a build may load, 50.11 MHz,
  for every build, which is the default build's MCLK again from 0.9.23), within the time the FIFO
  lasts at the mode's
  pixel rate: 64 bytes on the 32-bit bus of 1 MB, 128 on 2 and 4 MB (T64-MEM-1); M is that bound
  for the installed memory. MODE-136's 9 + 2 M MCLKs (one entry cycle, then page-mode cycles) left
  the Windows 98 desktop streaking under CPU and engine traffic on every 764 card, worst on the 1 MB
  VI-940. On the cards M at the bound was clean (every mode on the 1 MB VI-940; 114h on the 2 MB
  VI-941B) and M above it streaked (on 2 MB: 101h at 31, 115h at 7, 117h at 10). Video playback
  writes harder than the desktop: on the 1 MB VI-940 at 54.89 MHz, 113h and 114h streaked at the
  bound's 3 (issues #254, #284) and 111h at the bound's 6 and at 5 (issue #305), so up to 0.9.22 114h
  took M = 2 and 111h M = 4 with 1 MB, below the bound, as project decisions (issues #284, #305,
  #366). From 0.9.23 the default build loads 50.11 MHz, as the 765 image does for issue #378, and
  every mode and memory size takes the bound, with no exception (owner, 13 December 2026). The fill bandwidth
  (120 MB/s with 1 MB, 240 MB/s with 2 MB) is checked to exceed the drain.
  The 86c765 images (the Trio64V+ in LPB mode, the only mode the V+ book describes and the
  strapping of both our V+ boards, #208) write one M in every mode, VGA and VESA, with every
  memory size: CR54 = 30h (MODE-153, decision VP-FIFO-2; issue #364). V+ CR54 and V+ 7.5 make bits
  2 and 7-3 one 6-bit value (bit 2 the high bit, VP-MEM-5), the MCLKs the LPB, CPU and Graphics
  Engine may hold the memory before it goes back to FIFO filling, so 30h is M = 6 MCLKs. It
  follows neither MODE-137's bound nor MODE-148: on the V+ the underrun protection is the streams
  FIFO threshold in MM81EC (V+ 7.5: "the FIFO threshold values have by far the greatest effect").
  This departs from MODE-153, which has the mode set write MM81EC back to 00003000h too: the ROM
  writes it at POST only (POST-49; s3-trio64/post/s3state.inc post_streams), since issue #372,
  asked back as Q-2026-12-12-2. Both V+ boards read 30h after POST and in 101h (MODE-153's
  black-box observation). From ROM 0.9.10 to 0.9.17 this image wrote the Trio64's bound
  converted to MCLKs, up to 63 (issue #293), which findings.md flagged. N (CR60) stays FFh in every
  mode on both chips (MODE-135, MODE-148). The entry cycle of the Trio64's bound stays the slowest
  of T32/64 7.4, 9 MCLKs, until #157 measures the card's.
- Packed and direct colour modes: the enhanced mapping (MODE-127), MODE-133's sequencer, attribute
  and graphics registers, CR50 (MODE-126: the width code, 1024 where table 11-3 has no code for the
  width, project choice; the pixel length), the pitch in CR13 and CR51 bits 5-4 (MODE-125), CR3B
  (MODE-134: CR00 - 5), but at least 4 character clocks past the blank start (CR02 + 4). From the
  cards, not the data book (issue #165, Q-2026-11-27-2): in 10Fh, the one mode whose short line puts
  CR00 - 5 on the blank start itself (both 28h), the screen showed the first FIFO's worth of each
  line again and again (32 pixels ten times on the 2 MB DSP-3364P, 16 pixels twenty times on the
  1 MB VI-940); with CR3B = 2Ah or 2Ch the DSP-3364P showed the whole picture. T32/64 7.4 gives the
  time before CR3B to RAM refresh and the cursor fetch, so the larger of the two values that worked.
  Every other mode has CR00 - 5 10 character clocks past the blank start and keeps it.
- Planar modes 102h, 104h: the VGA's 4-bit path with mode 12h's sequencer, attribute and graphics
  registers (Ferraro Table 9.6), byte addressing (CR17 = E3h, CR13 = the bytes of a line / 2),
  CR32 bit 6 = 0 (no wrap at 256 KB, MODE-129) and CR31 = 05h at every clock: bit 0 so the bank
  in CR6A reaches past the first 64 KB of each plane, bit 2 = 1 (the 16-bit VGA memory path, as in
  the standard modes: MODE-146, MQ-8, issue #186), bit 3 = 0 (the IBM mapping) and bit 6 = 0.
  Issue #99, from the cards, not the data book: with bit 3 = 1 (the enhanced mapping, ROM 0.1.17)
  the planar window wrapped at 256 KB of memory whatever the bank register, while CR31 = 01h with
  CR6A = bank x 4 reached every bank (VALIDATE /V D:PPV, late and early 764-P, 25 November 2026).
  CR31 bit 6 (high speed text font fetch, from the 40 MHz rule below) does the same as bit 3: with
  CR31 = 41h, the ROM before 0.1.17, every bank aliased on the early 764-P and the 764X, and the
  probe's CR31 = 41h variant aliased on the early 764-P where 01h reached every bank. Bit 6 is for
  text (T64-CLK-2), so the planar modes leave it off at every clock.
- Text modes: 8-dot characters, the registers of mode 03h at 200 lines (Ferraro Table 9.6) but
  the palette (the EGA values, B00-11) and the timing; the 16-line cell's cursor and underline of
  mode 03h at 400 lines (VGATEST). TEXT132: no DMT or IBM timing has 132 columns, so the line is
  our own (spec C open question 1, answering Q-2026-11-24-3: a line that gives the measured
  70.53 Hz at 449 lines, 31.67 kHz, with a DCLK of 40 MHz or below, the cell width and totals the
  project's choice): 132 active character clocks of 8 dots, a front porch of 3, a sync of 12 and
  a back porch of 8 (0.61, 2.44 and 1.63 us; DMT 640x480 has 0.64, 3.81 and 1.91 us), 155 in all,
  1240 pixels. The pixel clock aimed at is 1240 x 449 x 70.53 Hz = 39.27 MHz, which MODE-119 makes
  39.375 MHz: 31.75 kHz, 70.72 Hz at 449 lines (0.27 % above the measured rate), 60.48 Hz at the
  525 lines of 10Ch. With 40 MHz or below neither CR31 bit 6 nor CR3A bit 5 is set (T64-CLK-2,
  spec C open question 18): the common list's CR31 = 04h (bit 6 = 0) and CR3A bits 5-2 = 0 stay.
  The rule stays in the code for any text mode above 40 MHz, but none is defined.

The mode list (4F00h's VideoModePtr) ends in FFFFh (VBE-25) followed at once by a second FFFFh
(VBE-132): the Windows 98 SE S3 Trio32/64 display driver copies 200 bytes from VideoModePtr and
takes the words between the first and the second FFFFh as its list of modes (issue #367).

The ROM's own AH=00h numbers (VBE12 3: "it is up to the OEM to define this number"): 40h for 101h
(spec C VBE-45), 6Ah for 102h (VBE12 4: VESA's 7-bit number), 4Bh for 103h (spec C S3M-2: Pinball
Illusions' S3 driver sets 800x600x256 with it), the others 41h-56h in list order but for 49h, which
is 101h's second number (S3M-2, S3M-5; vga/mode/modes.inc mode_row), and 4Bh: 10Bh has 56h, 10Dh the
42h 103h had before (issue #280).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chips  # noqa: E402
import vgaparm  # noqa: E402

OUT = (os.path.join('vga', 'vbe', 'vesamodes.inc'), os.path.join('s3-trio64', 'vbe', 'vesaregs.inc'))   # under src/rom
FREF = 14.31818                         # MHz, PLL-1
MCLK_DEFAULT = FREF * (0x28 + 2) / ((1 + 2) << 2)   # 50.11 MHz, SR10 41h / SR11 28h (build.py MCLK_DEFAULT)
CLK_LIMIT = {0: 80.0, 1: 135.0, 3: 80.0, 5: 80.0, 13: 50.0}     # CR67 colour mode -> MHz (CLK-1)
ENTRY = 9                               # MCLKs of an entry cycle, the slowest of T32/64 7.4 ("6-9 MCLKs", T64-MEM-8)
VPLUS_M = 6                             # the Trio64V+'s M in every mode, CR54 = 30h (MODE-153; issue #364)


def cr54(m: int) -> int:
    """CR54 for a display FIFO M: bits 7-3 its low 5 bits, bit 2 the sixth (V+ CR54, VP-MEM-5; 0 below 32,
    as the Trio64's 5-bit field, T32/64 CR54)."""
    return (m & 0x1F) << 3 | (m >> 5) << 2

# A timing: pixel clock (MHz), the horizontal active, front porch, sync, back porch (pixels) and
# polarity, the same vertically (lines).
# A timing: (pixel clock, horizontal, polarity, vertical, polarity).
Timing = tuple[float, tuple[int, ...], str, tuple[int, ...], str]
# A row of the mode list: (number, AH=00h number, kind, X, Y, bpp or cell, timing, extra).
ModeRow = tuple[int, int, str, int, int, int, Timing, dict[str, int]]
DMT_640_480: Timing = (25.175, (640, 16, 96, 48), '-', (480, 10, 2, 33), '-')       # DMT 640x480 at 60 Hz
DMT_800_600: Timing = (40.000, (800, 40, 128, 88), '+', (600, 1, 4, 23), '+')       # DMT 800x600 at 60 Hz
DMT_1024_768: Timing = (65.000, (1024, 24, 136, 160), '-', (768, 3, 6, 29), '-')    # DMT 1024x768 at 60 Hz
DMT_1280_1024: Timing = (108.000, (1280, 48, 112, 248), '+', (1024, 1, 3, 38), '+')  # DMT 1280x1024 at 60 Hz


def ibm_vertical(s: vgaparm.Sources, mode: int) -> tuple[tuple[int, int, int, int], str, str]:
    """The vertical timing of a VGATEST mode: (active, front porch, sync, back porch), polarity."""
    cr, misc = s.crtc(mode), s.misc(mode)
    vt = cr[6] + ((cr[7] & 1) << 8) + ((cr[7] >> 5 & 1) << 9) + 2
    vde = cr[0x12] + ((cr[7] >> 1 & 1) << 8) + ((cr[7] >> 6 & 1) << 9) + 1
    vss = cr[0x10] + ((cr[7] >> 2 & 1) << 8) + ((cr[7] >> 7 & 1) << 9)
    vse = vss + ((cr[0x11] - vss) & 0x0F)
    return (vde, vss - vde, vse - vss, vt - vse), '-' if misc & 0x80 else '+', '-' if misc & 0x40 else '+'


def modes(s: vgaparm.Sources) -> list[ModeRow]:
    """The mode list: (number, AH=00h number, kind, X, Y, bpp or cell, timing, extra)."""
    v400, v400pol, h400pol = ibm_vertical(s, 0x03)
    v350, v350pol, h350pol = ibm_vertical(s, 0x10)
    assert v400 == (400, 12, 2, 35) and (h400pol, v400pol) == ('-', '+'), (v400, h400pol, v400pol)
    assert v350 == (350, 37, 2, 60) and (h350pol, v350pol) == ('+', '-'), (v350, h350pol, v350pol)
    ibm_640_400 = (25.175, DMT_640_480[1], h400pol, v400, v400pol)
    # TEXT132 (see the header): 132 active, front porch 3, sync 12, back porch 8 character clocks,
    # the pixel clock for 70.53 Hz at 449 lines (spec C open question 1), at most 40 MHz (question 18)
    h132 = (132 * 8, 3 * 8, 12 * 8, 8 * 8)
    p132 = sum(h132) * 449 * 70.53 / 1e6
    assert pll(p132)[3] <= 40.0, 'T64-CLK-2: no high speed text bits in 109h-10Ch'
    # 320x200: the 640-pixel line halved, at half the pixel clock, 400 lines double-scanned
    h320 = tuple(x // 2 for x in DMT_640_480[1])
    t320 = (25.175 / 2, h320, h400pol, v400, v400pol)
    return [
        (0x100, 0x41, 'packed', 640, 400, 8, ibm_640_400, {}),
        (0x101, 0x40, 'packed', 640, 480, 8, DMT_640_480, {}),
        (0x102, 0x6A, 'planar', 800, 600, 4, DMT_800_600, {}),
        (0x103, 0x4B, 'packed', 800, 600, 8, DMT_800_600, {}),
        (0x104, 0x43, 'planar', 1024, 768, 4, DMT_1024_768, {}),
        (0x105, 0x44, 'packed', 1024, 768, 8, DMT_1024_768, {}),
        (0x107, 0x45, 'packed', 1280, 1024, 8, DMT_1280_1024, {'cmode': 1}),
        (0x108, 0x46, 'text', 80, 60, 8, DMT_640_480, {'vgaclock': True}),
        (0x109, 0x47, 'text', 132, 25, 16, (p132, h132, h400pol, v400, v400pol), {}),
        (0x10A, 0x48, 'text', 132, 43, 8, (p132, h132, h350pol, v350, v350pol), {}),
        (0x10B, 0x56, 'text', 132, 50, 8, (p132, h132, h400pol, v400, v400pol), {}),
        (0x10C, 0x4A, 'text', 132, 60, 8, (p132, h132) + DMT_640_480[2:], {}),
        (0x10D, 0x42, 'direct', 320, 200, 15, t320, {'double': True}),
        (0x10E, 0x4C, 'direct', 320, 200, 16, t320, {'double': True}),
        (0x10F, 0x4D, 'direct', 320, 200, 32, t320, {'double': True}),
        (0x110, 0x4E, 'direct', 640, 480, 15, DMT_640_480, {}),
        (0x111, 0x4F, 'direct', 640, 480, 16, DMT_640_480, {}),
        (0x112, 0x50, 'direct', 640, 480, 32, DMT_640_480, {}),
        (0x113, 0x51, 'direct', 800, 600, 15, DMT_800_600, {}),
        (0x114, 0x52, 'direct', 800, 600, 16, DMT_800_600, {}),
        (0x115, 0x53, 'direct', 800, 600, 32, DMT_800_600, {}),
        (0x116, 0x54, 'direct', 1024, 768, 15, DMT_1024_768, {}),
        (0x117, 0x55, 'direct', 1024, 768, 16, DMT_1024_768, {}),
    ]


def pll(f: float) -> tuple[int, int, int, float]:
    """MODE-119: (M, N, R, MHz) for f MHz: R with 135 <= 2^R f <= 270, then the first N whose
    rounded M is 1-127 with the VCO in 135-270 MHz and the output within 0.5 %."""
    r = next(r for r in range(4) if 135.0 <= f * (1 << r) <= 270.0)
    for n in range(1, 32):
        m = round(f * (n + 2) * (1 << r) / FREF) - 2
        vco = FREF * (m + 2) / (n + 2)
        out = vco / (1 << r)
        if 1 <= m <= 127 and 135.0 <= vco <= 270.0 and abs(out - f) <= f * 0.005:
            return m, n, r, out
    raise ValueError('no PLL setting for %.3f MHz' % f)


def bits(v: int, src: int, dst: int) -> int:
    """Bit src of v, moved to bit dst."""
    return (v >> src & 1) << dst


class Mode:
    source: str                                             # the timing's source, set by generate()

    def __init__(self, s: vgaparm.Sources, number: int, ah00: int, kind: str, x: int, y: int, depth: int,
                 timing: Timing, extra: dict[str, int], mclk: float = MCLK_DEFAULT, fifo_m_mclk: bool = False) -> None:
        self.number, self.ah00, self.kind, self.x, self.y = number, ah00, kind, x, y
        self.fifo_m_mclk = fifo_m_mclk                     # the profile's HAS_FIFO_M_MCLK
        pclk, (ha, hfp, hs, hbp), hpol, (va, vfp, vs, vbp), vpol = timing
        self.text = kind == 'text'
        self.cell = depth if self.text else None
        self.depth = 4 if self.text else depth
        self.notes: list[str] = []
        # colour mode (T32/64 table 8-1) and bytes a pixel
        if kind == 'direct':
            self.cmode = {15: 3, 16: 5, 32: 13}[depth]
            self.bpp_bytes = {15: 2, 16: 2, 32: 4}[depth]
        else:
            self.cmode = extra.get('cmode', 0)
            self.bpp_bytes = 1
        ppc = 4 if self.cmode in (3, 5) else 8
        self.double = extra.get('double', False)
        self.div2 = self.double or self.cmode == 1          # SR15 bit 4: DCLK / 2 (CLK-7, CLK-3)
        # the clock
        self.vgaclock = extra.get('vgaclock', False)
        if self.vgaclock:
            assert pclk == 25.175
            self.pll: tuple[int, int, int, float] | None = None
            self.dclk = 25.175              # MISC clock select 0 (T64-CLK-1)
        else:
            target = pclk * 2 if self.double else pclk      # the PLL at the pixel rate (MODE-119)
            self.pll = pll(target)
            self.dclk = self.pll[3]
        self.prate = self.dclk / 2 if self.double else self.dclk    # pixels a microsecond
        assert self.dclk <= CLK_LIMIT[self.cmode], (hex(number), self.dclk)
        assert self.dclk >= 33.0 / 2, 'CLK-6'
        self.hz_line = self.prate * 1e6 / (ha + hfp + hs + hbp)
        self.hz = self.hz_line / (va + vfp + vs + vbp)
        # horizontal, in character clocks (MODE-111, MODE-112)
        for v in (ha, hfp, hs, hbp):
            assert v % ppc == 0, (hex(number), v)
        self.ht = (ha + hfp + hs + hbp) // ppc
        self.ha = ha // ppc
        self.hss = (ha + hfp) // ppc
        self.hse = (ha + hfp + hs) // ppc
        self.hbe = self.ht - 2                              # MODE-112: HT - 2, not HT - 1
        if self.hbe - self.ha > 64:                         # MODE-113 (all modes)
            self.notes.append('blank limited to 64 character clocks (from %d)' % (self.hbe - self.ha))
            self.hbe = self.ha + 64
        if self.hse - self.hss > 32:
            self.notes.append('sync limited to 32 character clocks (from %d)' % (self.hse - self.hss))
            self.hse = self.hss + 32
        assert self.hse > self.hss, hex(number)
        # vertical (MODE-115, MODE-116)
        self.vt, self.vde, self.vss = va + vfp + vs + vbp, va - 1, va + vfp
        self.vse = va + vfp + vs
        self.vbs, self.vbe = va - 1, self.vt - 2         # VT - 2 (MODE-115, VBLANK-2; issue #152)
        self.hpol, self.vpol = hpol, vpol
        self.timing = timing
        # memory
        if self.text:
            self.pitch = x * 2                              # a row of character and attribute
        elif kind == 'planar':
            self.pitch = x // 8                             # bytes of a line in each plane
        else:
            self.pitch = x * self.bpp_bytes
        self.image = self.pitch * y * (4 if kind == 'planar' else 1)
        self.fits1mb = self.image <= 1 << 20
        self.rate = self.prate * (0.5 if kind == 'planar' else 3 / 8 if self.text else self.bpp_bytes)
        # the character cell (VBE-33): 8x16 in every graphics mode of 400 lines or more, the rows
        # YRes / 16 rounded down (600 lines: 37, the 8 lines left below them; VALIDATE's mode 6Ah
        # test counts 16-line rows), 8x8 at 200 lines (project choice, as IBM's 200-line modes)
        self.ychar = depth if self.text else 16 if y >= 400 else 8
        self.output = number == 0x102                       # TM_OUTPUT (modes.inc)
        self.enhanced = kind in ('packed', 'direct')
        self.refresh = next(n for n in (1, 2, 3) if n * self.hz_line * 0.008 >= 512)  # MODE-130
        if fifo_m_mclk:
            # the Trio64V+ in LPB mode: one M in every mode and memory size, 6 MCLKs (MODE-153; issue #364)
            self.fifo_m = self.fifo_m1 = VPLUS_M
            assert not self.enhanced or self.rate < (120 if self.fits1mb else 240), 'fill bandwidth (T64-MEM-1)'
        elif self.enhanced:
            # M + 1 entry cycles of 9 MCLKs within the time the FIFO lasts (T32/64 7.4; issue #156)
            bound = {f: min(31, int(f * mclk / self.rate / ENTRY) - 1) for f in (64, 128)}
            assert bound[128] >= 0, hex(number)
            self.fifo_m = bound[128]                        # 2 and 4 MB (CR54 in the CR list)
            self.fifo_m1 = bound[64] if self.fits1mb else self.fifo_m
                                                            # 1 MB (VM_FIFO1)
            assert self.fifo_m1 >= 0, hex(number)
            assert self.rate < (120 if self.fits1mb else 240), 'fill bandwidth (T64-MEM-1)'
        else:
            # the VGA modes' M = 31 (MODE-148): its 71 MCLKs must drain no more than the FIFO
            self.fifo_m = self.fifo_m1 = 31
            assert (9 + 2 * 31) / mclk * self.rate <= 64, hex(number)

    # ---- the registers
    def misc(self) -> int:
        pol = (0x40 if self.hpol == '-' else 0) | (0x80 if self.vpol == '-' else 0)
        return (0x23 if self.vgaclock else 0x2F) | pol      # MODE-106

    def crtc(self, s: vgaparm.Sources) -> list[int]:
        cr = [0] * 0x19
        cr[0x00] = (self.ht - 5) & 0xFF
        cr[0x01] = (self.ha - 1) & 0xFF
        cr[0x02] = self.ha & 0xFF
        cr[0x03] = 0x80 | (self.hbe & 0x1F)
        cr[0x04] = self.hss & 0xFF
        cr[0x05] = bits(self.hbe, 5, 7) | (self.hse & 0x1F)
        vt2 = self.vt - 2
        cr[0x06] = vt2 & 0xFF
        cr[0x07] = (bits(vt2, 8, 0) | bits(self.vde, 8, 1) | bits(self.vss, 8, 2) | bits(self.vbs, 8, 3)
                    | 0x10 | bits(vt2, 9, 5) | bits(self.vde, 9, 6) | bits(self.vss, 9, 7))
        cr[0x09] = 0x40 | bits(self.vbs, 9, 5) | (0x80 if self.double else 0)
        cr[0x10] = self.vss & 0xFF
        cr[0x11] = 0x80 | (self.vse & 0x0F)
        cr[0x12] = self.vde & 0xFF
        cr[0x15] = self.vbs & 0xFF
        cr[0x16] = self.vbe & 0xFF
        cr[0x18] = 0xFF
        if self.enhanced:
            cr[0x13] = (self.pitch // 8) & 0xFF            # doubleword addressing (MODE-125)
            cr[0x17] = 0xE3                                 # MODE-117
        elif self.kind == 'planar':
            cr[0x13] = self.pitch // 2                      # byte mode: units of 2 bytes, as 12h
            cr[0x17] = s.crtc(0x12)[0x17]
            cr[0x14] = s.crtc(0x12)[0x14]
        else:
            base = s.crtc(0x03) if self.cell == 16 else s.table('crtc', 0x03, 0x19)
            cr[0x09] |= self.ychar - 1
            for i in (0x08, 0x0A, 0x0B, 0x14, 0x17):        # cursor, underline, word mode
                cr[i] = base[i]
            cr[0x13] = self.x // 2                          # words: 2 cells per unit, as 03h
        return cr

    def entry(self, s: vgaparm.Sources) -> list[int]:
        """The 64 bytes of the parameter table entry (TAB-13, PT_* in vga/defs.inc)."""
        if self.enhanced:
            sr = [0x00, 0x01, 0x0F, 0x00, 0x0E]             # MODE-133
            ar = list(range(16)) + [0x41, 0x00, 0x0F, 0x00]
            gr = [0, 0, 0, 0, 0, 0x40, 0x05, 0x0F, 0xFF]
            geom = [self.x // 8, self.y // self.ychar - 1, self.ychar, 0, 0]
        elif self.kind == 'planar':
            sr, gr = s.table('sequence', 0x12, 5), s.table('graphics', 0x12, 9)
            ar = s.table('attribute', 0x12, 0x14)
            geom = [self.x // 8, self.y // self.ychar - 1, self.ychar, 0, 0]
        else:
            sr, gr = s.table('sequence', 0x03, 5), s.table('graphics', 0x03, 9)
            ar = vgaparm.EGA_PALETTE + s.table('attribute', 0x03, 0x14)[0x10:]
            assert sr[1] & 1 and ar[0x13] == 0                  # 8 dots, no panning
            page = self.page_len()
            geom = [self.x, self.y - 1, self.ychar, page & 0xFF, page >> 8]
        return vgaparm.build(geom, sr, self.misc(), self.crtc(s), ar, gr)

    def page_len(self) -> int:
        """Text: the bytes of a page, a screen rounded up to 256 (project choice)."""
        return -(-self.x * self.y * 2 // 256) * 256

    def text_pages(self) -> int:
        """Text: the pages of 32 KB at B800h, at most 8 (B05-5: 8 in 03h; VBE20 appendix 2 counts 32 KB)."""
        return min(8, 0x8000 // self.page_len())

    def cr_rows(self) -> list[tuple[int, int, int, str]]:
        """The S3 CRTC registers of the mode, after the common list (modeset.inc): (index, clear, set)."""
        if self.enhanced:
            width = {640: 0x40, 800: 0x80, 1024: 0x00, 1280: 0xC0}.get(self.x, 0x00)
            pixlen = {1: 0x00, 2: 0x10, 4: 0x30}[self.bpp_bytes]
            fetch = max(self.ht - 10, self.ha + 4)          # CR3B = CR00 - 5 (MODE-134), at least
            assert fetch <= self.ht - 6                     # 4 past the blank start (issue #165)
            cr5d = (bits(self.ht - 5, 8, 0) | bits(self.ha - 1, 8, 1) | bits(self.ha, 8, 2)
                    | bits(self.hss, 8, 4) | bits(fetch, 8, 6))
            return [(0x67, 0xFF, self.cmode << 4, 'CR67: colour mode %d (MODE-124, T32/64 table 8-1)' % self.cmode),
                    (0x51, 0xFF, (self.pitch // 8 >> 8) << 4, 'CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)'),
                    (0x50, 0xFF, width | pixlen, 'CR50: engine width and pixel length (MODE-126)'),
                    (0x5D, 0xFF, cr5d, 'CR5D: horizontal bits 8 (MODE-111, MODE-118)'),
                    (0x5E, 0xFF, self.cr5e(), 'CR5E: vertical bits 10 (MODE-115, MODE-116)'),
                    (0x3B, 0xFF, fetch & 0xFF, 'CR3B: FIFO fetch start, CR00 - 5 (MODE-134)' if fetch == self.ht - 10
                     else 'CR3B: FIFO fetch start, CR02 + 4, not CR00 - 5 (issue #165)'),
                    (0x3A, 0xBF, 0x14 | self.refresh, 'CR3A: 8-bit path, %d refreshes a line (MODE-130)' % self.refresh),
                    (0x54, 0xFF, cr54(self.fifo_m), 'CR54: FIFO M = %d with 2 or 4 MB (%s)'
                     % (self.fifo_m, 'MODE-153' if self.fifo_m_mclk else 'MODE-137; issue #156'))]
        rows = []
        if self.kind == 'planar':
            rows.append((0x31, 0xFF, 0x05, 'CR31: the bank in CR6A, IBM mapping, 16-bit path (#99, #186)'))
            rows.append((0x32, 0x40, 0x00, 'CR32 bit 6 = 0: no wrap at 256 KB (MODE-129)'))
        fast = self.dclk > 40.0
        if fast and self.kind != 'planar':     # planar: CR31 bit 6 stays 0 (issue #99, above)
            rows.append((0x31, 0x40, 0x40, 'CR31 bit 6: high speed text font fetch (T64-CLK-2)'))
        if fast:
            rows.append((0x3A, 0x20, 0x20, 'CR3A bit 5: high speed text font writing (T64-CLK-2)'))
        cr5d = bits(self.ht - 5, 8, 0) | bits(self.ha - 1, 8, 1) | bits(self.ha, 8, 2) | bits(self.hss, 8, 4)
        if cr5d:
            rows.append((0x5D, 0xFF, cr5d, 'CR5D: horizontal bits 8 (MODE-111)'))
        if self.cr5e():
            rows.append((0x5E, 0xFF, self.cr5e(), 'CR5E: vertical bits 10 (MODE-115)'))
        return rows

    def cr5e(self) -> int:
        v = (bits(self.vt - 2, 10, 0) | bits(self.vde, 10, 1) | bits(self.vbs, 10, 2)
             | bits(self.vss, 10, 4) | 0x40)
        return v if self.enhanced else v & ~0x40     # the VGA path: line compare 3FFh, as the VGA modes

    def sr_rows(self) -> list[tuple[int, int, int, str]]:
        """The S3 sequencer registers of the mode, after the common list: (index, clear, set)."""
        rows = []
        if self.enhanced:
            rows.append((0x15, 0x51, 0x02 | (0x10 if self.div2 else 0),
                         'SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = %d (MODE-121, MODE-122, CLK-7)' % self.div2))
            if self.cmode == 1:
                rows.append((0x18, 0x80, 0x80, 'SR18 bit 7: clock doubling, colour mode 8 (CLK-3)'))
        if self.pll:
            m, n, r, _ = self.pll
            rows += [(0x12, 0xFF, r << 5 | n, 'SR12: N = %d, R = %d (MODE-119)' % (n, r)),
                     (0x13, 0xFF, m, 'SR13: M = %d' % m),
                     (0x15, 0x00, 0x20, 'load at once: SR15 bit 5 = 1 ...'),
                     (0x15, 0x20, 0x00, '... and 0 again, never left 1 (MODE-121, REG-1)')]
        return rows

    # ---- the VBE side
    def flags(self) -> str:
        if self.text:
            return 'TM_VESA'
        if self.kind == 'planar':
            return 'TM_PLANAR | TM_VESA' + (' | TM_OUTPUT' if self.output else '')
        return 'TM_256 | TM_VESA | TM_BANKED'               # the BIOS output (vga/gfx/vesa.inc)

    def state(self) -> str:
        """TM_STATE (AH=1Bh): colours as a power of two (0 where 2^16 and 2^24 do not fit the
        state block's word: its low 16 bits, project choice), scan line code, pages."""
        col = {4: 'ST_COL16', 8: 'ST_COL256', 15: 'ST_COL32K', 16: 'ST_MONO', 32: 'ST_MONO'}[self.depth]
        lines = {200: 'ST_200', 350: 'ST_350', 400: 'ST_400'}.get(self.timing[3][0], 'ST_480')
        pages = 'ST_PAGES1'
        if self.text:
            pages = {1: 'ST_PAGES1', 2: 'ST_PAGES2', 3: 'ST_PAGES2', 4: 'ST_PAGES4'}.get(self.text_pages(), 'ST_PAGES8')
        return '%s | %s | %s' % (col, lines, pages)

    def info_head(self) -> list[str]:
        """The ModeInfoBlock up to 27h (VBE12 6.3; offsets VBE20 4.4) as NASM lines."""
        attr = 0x0F if self.text else 0x1F if self.output or self.enhanced else 0x1B   # D2 (VBE-31, vga/gfx/vesa.inc)
        if self.text:
            # VBE20 appendix 2's ModeInfoBlocks of the VGA text modes, spec C open question 1: window
            # at B800h, 32 KB, WinAAttributes 06h (D0 = 0); no window function
            win = ['db 0x06, 0x00', 'dw 32, 32', 'dw 0xB800, 0x0000', 'dw 0, 0']
            planes, bpp, model, pages = 1, 4, 0x00, self.text_pages() - 1
        else:
            win = ['db 0x07, 0x00', 'dw 64, 64', 'dw 0xA000, 0x0000', 'dw vbe_window_far, ROMSEG']
            planes = 4 if self.kind == 'planar' else 1
            # BitsPerPixel: VBE12 6.3 "the total number of bits that define the color", 15 for
            # 1:5:5:5 (VALIDATE's layout check asks the same: red + green + blue = BitsPerPixel);
            # but 32 for 8:8:8 in four bytes, the pixel's size in memory as VBE20 4.4 defines the
            # field: 24 would describe 3-byte pixels, which a Trio64 has not (CLK-2)
            bpp = {4: 4, 8: 8, 15: 15, 16: 16, 32: 32}[self.depth]
            model = {'planar': 0x03, 'packed': 0x04, 'direct': 0x06}[self.kind]
            pages = 0
        masks = {15: (5, 10, 5, 5, 5, 0, 1, 15), 16: (5, 11, 6, 5, 5, 0, 0, 0),
                 32: (8, 16, 8, 8, 8, 0, 8, 24)}.get(self.depth if self.kind == 'direct' else 0, (0,) * 8)
        return (['dw 0x%04X' % attr] + win +
                ['dw %d, %d, %d' % (self.pitch, self.x, self.y),
                 'db 8, %d, %d, %d, 1, 0x%02X, 0, %d, 1' % (self.ychar, planes, bpp, model, pages),
                 'db ' + ', '.join(str(v) for v in masks) + ', 0'])

    def summary(self) -> list[str]:
        h, v = self.timing[1], self.timing[3]
        kind = {'packed': '256 colours, packed', 'planar': '16 colours, 4 planes',
                'direct': '%d bpp direct colour' % self.depth, 'text': '8x%s cells, text' % self.cell}[self.kind]
        clk = 'VGA clock 25.175 MHz' if not self.pll else 'DCLK %.3f MHz (M %d N %d R %d)%s' % (
            self.dclk, self.pll[0], self.pll[1], self.pll[2], ', / 2 by SR15 bit 4' if self.div2 else '')
        unit = 'chars' if self.text else 'pixels'
        out = ['%03Xh: %dx%d %s, %s; AH=00h %02Xh' % (self.number, self.x, self.y, unit, kind, self.ah00),
               '  timing %s: %.3f MHz, H %s %s, V %s %s%s' % (
                   self.source, self.timing[0], '/'.join(map(str, h)), self.hpol, '/'.join(map(str, v)),
                   self.vpol, ', double-scanned' if self.double else ''),
               '  %s: %.2f kHz, %.2f Hz; HT %d, active %d, sync %d-%d, blank %d-%d character clocks'
               % (clk, self.hz_line / 1e3, self.hz, self.ht, self.ha, self.hss, self.hse, self.ha, self.hbe),
               '  memory %d bytes (%s), refresh %d a line, FIFO M %d (1 MB: %d)' % (
                   self.image, 'fits 1 MB' if self.fits1mb else 'needs 2 MB', self.refresh, self.fifo_m,
                   self.fifo_m1)]
        return out + ['  ' + n for n in self.notes]


# modes defined in modes() but not listed and without tables (4F01h and 4F02h refuse them), see the header
HELD: tuple[int, ...] = ()


def generate(vgaref: str, mclk: float = MCLK_DEFAULT, fifo_m_mclk: bool = False) -> tuple[str, str]:
    """The text of vga/vbe/vesamodes.inc and of s3-trio64/vbe/vesaregs.inc (write_out), the display FIFO M for an MCLK of mclk MHz: by MODE-137's bound in each
    mode, or with fifo_m_mclk (a profile's HAS_FIFO_M_MCLK, the Trio64V+) one M in MCLKs in all."""
    s = vgaparm.Sources(vgaref)
    ms = []
    for row in modes(s):
        if row[0] in HELD:
            continue
        m = Mode(s, *row, mclk=mclk, fifo_m_mclk=fifo_m_mclk)
        t = row[6]
        m.source = ('DMT' if t in (DMT_640_480, DMT_800_600, DMT_1024_768, DMT_1280_1024) else
                    'TEXT132' if m.text and m.x == 132 else 'IBM 400 lines / 2' if m.double else 'IBM')
        ms.append(m)
    # one AH=00h number a mode, in 14h-7Fh (S3M-1, S3M-6); 49h is 101h's second number (modes.inc
    # AH00_101_S3, S3M-2), so no row has it
    ah00 = [m.ah00 for m in ms]
    assert len(set(ah00)) == len(ah00) and all(0x14 <= n <= 0x7F for n in ah00) and 0x49 not in ah00, ah00
    # the card-checked 101h stays as it was (spec B MODE-104 to MODE-136, issue #50), the blank end CR16
    # at VT - 2 (issue #152: on the DSP-3364P 101h showed the whole picture with 0Ch and 0Bh) and the FIFO M
    # (issue #156) apart
    m101 = next(m for m in ms if m.number == 0x101)
    e = m101.entry(s)
    assert e[0x09] == 0xEF and e[0x0A:0x0A + 0x19] == [
        0x5F, 0x4F, 0x50, 0x82, 0x52, 0x9E, 0x0B, 0x3E, 0x00, 0x40, 0, 0, 0, 0, 0, 0,
        0xEA, 0x8C, 0xDF, 0x50, 0x00, 0xDF, 0x0B, 0xE3, 0xFF], e
    assert [(r[0], r[2]) for r in m101.cr_rows()][:-1] == [(0x67, 0), (0x51, 0), (0x50, 0x40), (0x5D, 0),
                                                            (0x5E, 0x40), (0x3B, 0x5A), (0x3A, 0x17)]
    assert m101.cr_rows()[-1][0] == 0x54
    assert m101.pll is not None and m101.pll[:3] == (40, 1, 3)

    return write_out(s, ms, mclk, fifo_m_mclk)


def write_out(s: vgaparm.Sources, ms: list[Mode], mclk: float, fifo_m_mclk: bool) -> tuple[str, str]:
    """The two files' text: vga/vbe/vesamodes.inc (the rows, the ModeInfoBlock heads, the parameter
    table entries: generic) and s3-trio64/vbe/vesaregs.inc (ext_modes, the S3 register lists and the
    FIFO M, in the rows' order: the family's)."""
    out = ['; vga/vbe/vesamodes.inc - the VESA modes of this ROM (VBE12 4): the mode list, one row per mode,',
           '; the ModeInfoBlock heads and the parameter table entries. Written by src/rom/vesaparm.py from',
           '; DMT and IBM timings by spec B\'s rules (its header says which rule gives which value); do not',
           '; edit: change the script and run it again. The chip\'s registers of each mode, in the same',
           '; order: s3-trio64/vbe/vesaregs.inc.',
           '; Layer: generic',
           ';',
           '; A row (VM_*, vga/mode/modes.inc): bytes 0-7 a std_modes row (TM_*), then the VESA number, the',
           '; ModeInfoBlock head, the parameter table entry, and the bytes of one image (all planes; 0 in a',
           '; text mode, whose pages are in the head).',
           '', '; The list ends in FFFFh (VBE-25), and a second FFFFh follows at once (VBE-132, decision DRV-LIST): the',
           '; Windows 98 SE S3 Trio32/64 display driver copies 200 bytes from VideoModePtr and takes the words',
           '; between the first and the second FFFFh as its mode list (issue #367).',
           'vesa_mode_list:', '        dw ' + ', '.join('0x%04X' % m.number for m in ms) + ', VBE_LIST_END, VBE_LIST_END',
           '', 'vesa_modes:']
    regs = ['; s3-trio64/vbe/vesaregs.inc - the S3 registers of the VESA modes of vga/vbe/vesamodes.inc:',
            '; ext_modes, one row per mode in the same order (EXT_*, s3-trio64/mode/s3regs.inc), and the CRTC',
            '; and sequencer lists. Written by src/rom/vesaparm.py with vga/vbe/vesamodes.inc; do not edit.',
            '; Layer: S3 Trio64 family',
            ';',
            '; Sources: spec B MODE-104 to MODE-137 and MODE-148, MODE-153 (each row names its rule), from',
            '; the DMT and IBM timings of vga/vbe/vesamodes.inc (vesaparm.py\'s header).',
            '; For a reader new to these registers: T32/64 9.1 (the PLL, SR12/SR13), 7.4 (the display FIFO,',
            '; CR54 and CR60) and 11.4.2 with table 11-4 (an enhanced mode\'s registers in order).',
            ';',
            '; A row: its CRTC and its sequencer list (reg_table lists, vga/hw/regs.inc) and CR54 with 1 MB.',
            '; The display FIFO M for an MCLK of %.2f MHz (build.py --mclk writes this file for its MCLK).' % mclk]
    if fifo_m_mclk:
        regs += ["; The FIFO M on the Trio64V+: %d MCLKs in every mode, CR54 = %02Xh (86c765.vbi, MODE-153)."
                 % (VPLUS_M, cr54(VPLUS_M))]
    regs += [';']
    for m in ms:
        regs += ['; ' + l for l in m.summary()]
    regs += ['', 'ext_modes:']
    labels: dict[tuple[str, tuple[str, ...]], str] = {}

    def label(kind: str, lines: list[str]) -> str:
        key = (kind, tuple(lines))
        if key not in labels:
            labels[key] = 'vesa_%s_%d' % (kind, len([k for k in labels if k[0] == kind]))
        return labels[key]
    blocks = []
    for m in ms:
        info = m.info_head()
        e = m.entry(s)
        parms = ['db ' + ','.join('0x%02X' % b for b in e[k:k + 16]) for k in range(0, 64, 16)]
        cr = ['db 0x%02X, 0x%02X, 0x%02X     ; %s' % r for r in m.cr_rows()] + ['db 0xFF']
        sr = ['db 0x%02X, 0x%02X, 0x%02X     ; %s' % r for r in m.sr_rows()] + ['db 0xFF']
        names = [label('info', info), label('parms', parms), label('cr', cr), label('sr', sr)]
        cga = (0x29, 0x30) if m.text else (0, 0)       # a graphics mode leaves them, as 13h (B0B-8)
        out.append('        db 0x%02X, 0, 0, 0, 0x%02X, 0x%02X, %s, %s' % (m.ah00, cga[0], cga[1], m.flags(), m.state()))
        out.append('        dw 0x%04X, ' % m.number + ', '.join(names[:2]))
        out.append('        dd %d' % (0 if m.text else m.image))
        regs.append('        dw %s, %s                 ; %03Xh' % (names[2], names[3], m.number))
        regs.append('        db 0x%02X                 ; CR54 with 1 MB: FIFO M = %d (%s)'
                    % (cr54(m.fifo_m1), m.fifo_m1, 'MODE-153' if fifo_m_mclk
                       else 'MODE-137; issue #156' if m.enhanced else 'MODE-148'))
        blocks.append((names, (info, parms, cr, sr), m))
    out += ['VESA_MODES equ ($ - vesa_modes) / VM_ROW', '%if ($ - vesa_modes) % VM_ROW', '%error "vesa_modes: rows of VM_ROW bytes"', '%endif']
    regs += ['%if $ - ext_modes != VESA_MODES * EXT_ROW', '%error "ext_modes: one row of EXT_ROW bytes for each row of vesa_modes"', '%endif']
    done = set()
    for names, bodies, m in blocks:
        for k, (name, body, what) in enumerate(zip(names, bodies, ('ModeInfoBlock 00h-27h', 'parameter table entry',
                                                                   'S3 CRTC registers', 'S3 sequencer registers'))):
            if name in done:
                continue
            done.add(name)
            users = [b[2].number for b in blocks if name in b[0]]
            dest = out if k < 2 else regs
            dest.append('%s:                ; %s of %s' % (name, what, ', '.join('%03Xh' % u for u in users)))
            dest += ['        ' + l for l in body]
    return '\n'.join(out) + '\n', '\n'.join(regs) + '\n'


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--dir', default=HERE, help='the src/rom folder to write the two files under (default: this one)')
    ap.add_argument('--check', action='store_true', help='exit 1 when the files differ from what is generated')
    ap.add_argument('--mclk', type=float, default=MCLK_DEFAULT,
                    help='the MCLK in MHz the FIFO M is for, the PLL output (default %.2f)' % MCLK_DEFAULT)
    ap.add_argument('--chip', choices=chips.codes(), default='764',
                    help='the image whose profile gives the unit of the FIFO M (build.py --chip; default 764)')
    a = ap.parse_args()
    texts = generate(vgaparm.VGAREF, a.mclk, chips.load(a.chip).has('HAS_FIFO_M_MCLK'))
    for rel, text in zip(OUT, texts):
        path = os.path.join(a.dir, rel)
        if a.check:
            if not os.path.exists(path) or open(path).read() != text:
                print('vesaparm.py: %s differs from what vesaparm.py generates' % path)
                sys.exit(1)
            print('vesaparm.py: %s as generated' % path)
            continue
        open(path, 'w').write(text)
        print('vesaparm.py: %s' % path)


if __name__ == '__main__':
    main()
