# Performance

CPU access to video memory, our ROM against the stock ROM on the same card, measured with VIDSPEED
(a DOS benchmark that times 8-, 16- and 32-bit writes and reads to video memory in each mode).
The work behind these numbers is in issue [#186](https://github.com/reinvga/vga/issues/186).

## DSP-3364P (86C764X), 2 MB fast page

Both ROMs run the card's memory clock at 70 MHz: the stock ROM does so itself, and ours is built
for it with `make vbios MCLK=70` ([src/rom/build.py](src/rom/build.py)). Same card, same
machine (AMD K6-2, CPUID 058Ch, under DOS), 1 December 2026.

- Stock: the vendor ROM of the card (`764x_c1.spd`).
- Ours: ROM 0.8.11 ([PR #250](https://github.com/reinvga/vga/pull/250): CR31 bit 2, the 16-bit
  memory path, also in the packed and direct colour VESA modes; the display FIFO M for the build's
  memory clock, [PR #245](https://github.com/reinvga/vga/pull/245)), run as the test image
  `x70c.vbi`, the same code before the version bump (`764x_02.spd`). At 70 MHz the build leaves SRA bit 7 (2-MCLK CPU writes) off, as the data book
  recommends it only below 57 MHz. RUNTESTS on this image: VALIDATE 160 PASS / 0 FAIL / 0 WARN,
  every picture right.

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
timing column is what VIDSPEED measured.

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10448 / 10448 | 1809 / 1783 | 26947 / 26947 | 3631 / 3580 | 51200 / 39384 (-23 %) | 4612 / 4654 |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10343 / 10343 | 1712 / 1698 | 26947 / 26947 | 3424 / 3401 | 40960 / 36571 (-11 %) | 4432 / 4471 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1712 / 1696 | 26947 / 26597 | 3424 / 3396 | 39384 / 35929 (-9 %) | 4432 / 4461 |
| 264x25 (text) | 71 Hz 28.3 kHz, both | 7010 / 10302 (+47 %) | 1761 / 1776 | 15644 / 26819 (+71 %) | 3527 / 3557 | 23797 / 31879 (+34 %) | 4245 / 4245 |
| 264x43 (text) | 71 Hz 24.8 kHz, both | 7357 / 10268 (+40 %) | 1832 / 1834 | 16896 / 26661 (+58 %) | 3664 / 3669 | 29654 / 33792 (+14 %) | 4423 / 4416 |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2044 / 2044 | 26742 / 26742 | 4091 / 4091 | 56015 / 42297 (-24 %) | 5136 / 5136 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2109 / 2085 | 24673 / 20419 (-17 %) | 2543 / 2557 | 25907 / 20419 (-21 %) | 2819 / 2816 |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2109 / 2085 | 24674 / 20378 (-17 %) | 2542 / 2556 | 25924 / 20378 (-21 %) | 2818 / 2815 |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 2121 / 2100 | 24888 / 20716 (-17 %) | 2564 / 2580 | 26846 / 20716 (-23 %) | 2856 / 2854 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 2050 / 2050 | 26947 / 21113 (-22 %) | 2572 / 2572 | 28444 / 21113 (-26 %) | 2909 / 2909 |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2098 / 2079 | 26684 / 26684 | 4195 / 4158 | 51360 / 40554 (-21 %) | 5072 / 5104 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2104 / 2080 | 24637 / 20310 (-18 %) | 2532 / 2546 | 25533 / 20310 (-20 %) | 2802 / 2798 |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2104 / 2080 | 24576 / 20310 (-17 %) | 2532 / 2546 | 25533 / 20310 (-20 %) | 2803 / 2798 |
| 800x600x2 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1999 / 2008 | 26666 / 19418 (-27 %) | 2378 / 2449 (+3 %) | 27876 / 19418 (-30 %) | 2789 / 2738 |
| 800x600x16 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1999 / 2008 | 26666 / 19418 (-27 %) | 2378 / 2449 (+3 %) | 27876 / 19418 (-30 %) | 2788 / 2738 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2069 / 2090 | 26666 / 26666 | 2536 / 4180 (+65 %) | 29221 / 40320 (+38 %) | 2805 / 5078 (+81 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2064 / 2086 | 26666 / 26666 | 2529 / 4173 (+65 %) | 29069 / 40127 (+38 %) | 2795 / 5065 (+81 %) |
| 800x600x256 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1996 / 2004 | 26666 / 26666 | 2376 / 4009 (+69 %) | 27955 / 37777 (+35 %) | 2787 / 4891 (+75 %) |
| 1024x768x2 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1991 | 26497 / 18211 (-31 %) | 2351 / 2433 (+3 %) | 27140 / 18211 (-33 %) | 2623 / 2732 (+4 %) |
| 1024x768x16 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1991 | 26497 / 18211 (-31 %) | 2351 / 2433 (+3 %) | 27140 / 18211 (-33 %) | 2623 / 2732 (+4 %) |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 2023 / 1993 | 23989 / 20107 (-16 %) | 2540 / 2519 | 24908 / 20107 (-19 %) | 2853 / 2865 |
| 1024x768x256 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1995 (+2 %) | 26539 / 26666 | 2351 / 3991 (+70 %) | 27184 / 33346 (+23 %) | 2622 / 4858 (+85 %) |
| 1280x1024x256 (S-VGA) | 89 Hz 45.4 kHz / 60 Hz 61.6 kHz | 10265 / 10265 | 1922 / 1999 (+4 %) | 23360 / 24558 (+5 %) | 2403 / 3999 (+66 %) | 23724 / 27229 (+15 %) | 2737 / 4907 (+79 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2009 / 2006 | 23040 / 26666 (+16 %) | 2440 / 4012 (+64 %) | 23995 / 35993 (+50 %) | 2746 / 4863 (+77 %) |
| 800x600x16bit (S-VGA) | 60 Hz 36.3 kHz, both | 10265 / 10265 | 2016 / 2020 | 22727 / 26666 (+17 %) | 2455 / 4041 (+65 %) | 23491 / 31587 (+34 %) | 2765 / 4891 (+77 %) |
| 1024x768x16bit (S-VGA) | 86 Hz 33.2 kHz / 60 Hz 46.2 kHz | 10265 / 9814 (-4 %) | 1999 / 1997 | 17220 / 21151 (+23 %) | 2454 / 3995 (+63 %) | 17958 / 24203 (+35 %) | 2750 / 4878 (+77 %) |
| 640x480x24bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2014 / 2008 | 18371 / 24630 (+34 %) | 2467 / 4017 (+63 %) | 19301 / 28477 (+48 %) | 2768 / 4939 (+78 %) |
| 800x600x24bit (S-VGA) | 60 Hz 36.3 kHz, both | 8860 / 8278 (-7 %) | 1939 / 1918 | 13850 / 18251 (+32 %) | 2270 / 3835 (+69 %) | 14459 / 21726 (+50 %) | 2544 / 4599 (+81 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA); ours 160x60 (text), 264x50 (text), 264x60 (text), 320x200x16bit (S-VGA), 320x200x24bit (S-VGA).

### What the table shows

- Packed and direct colour VESA modes (256 colours, 15/16 and 24 bits a pixel): ours at or above
  stock in every mode. 32-bit writes +15 % to +50 %, 16- and 32-bit reads +75 % to +85 %, 16-bit
  writes equal or better. This holds although the stock ROM runs 800x600 at 56 Hz and 1024x768 and
  1280x1024 interlaced (33 and 45 kHz), which leaves it more memory time, and ours runs them at
  60 Hz non-interlaced.
- 132-column text: ours above stock (16-bit writes +58 % to +71 %).
- Standard planar modes (0Dh-12h, 360x480) and the planar VESA modes 102h and 104h: ours 16 % to
  33 % below stock. So are 32-bit writes in 80x25 text, 04h and 13h (-21 % to -24 %).
- 8-bit writes are the same in every mode (the bus limit). Byte reads are within 2 %. 16-bit
  writes stop at about 26700 bytes/ms in both ROMs, the bus limit for them.

### SRA bit 7 above 57 MHz (an experiment, not in the ROM)

The gap in the standard modes is SRA bit 7. The same image with the bit forced on at 70 MHz
(`x70s.vbi`, `764x_s1.spd`) puts ours at or above stock in every mode but 104h. There the stock ROM
runs 1024x768 interlaced at 33 kHz, and ours runs 60 Hz at 46 kHz. Its RUNTESTS: VALIDATE 183
PASS / 0 FAIL / 0 WARN, every picture right.

| Mode | 32-bit W, stock | Ours, bit off | Ours, bit on |
|---|---|---|---|
| 80x25 text | 51200 | 39384 | 56888 (+11 %) |
| 320x200x256 (13h) | 51360 | 40554 | 58724 (+14 %) |
| 640x480x16 (12h) | 25533 | 20310 | 29344 (+15 %) |
| 800x600x16 (102h) | 27876 | 19418 | 28029 (+1 %) |
| 1024x768x16 (104h) | 27140 | 18211 | 26004 (-4 %) |
| 640x480x256 | 29069 | 40127 | 57838 (+99 %) |
| 640x480x16bit | 23995 | 35993 | 51137 (+113 %) |

The dirty side answered Q-2026-12-01-4 in the cleanroom export of 4 December 2026: the bit at
57 MHz and above is a free project choice (issue #186). The ROM still sets the bit only below
57 MHz. At the default 50.11 MHz (54.89 MHz up to ROM 0.9.22) the bit is on. No build loads an MCLK from 55 to 57 MHz (POST-23,
decision MCLK-SKIP), where the data book asks for SR15 bit 7 with the bit when linear addressing
is used.

## DRAM timing: no headroom on any test card (issues #186, #294)

The DRAM timing is the board's: POST keeps the strap (spec A POST-18), and nothing in the ROM writes
CR68, CR58 bit 7 or MM81EC. On every card we have, the strapped timing already uses the DRAM
close to its minimums at our memory clock, so a shorter setting would run the parts out of spec.
Times below are at 54.89 MHz, 18.2 ns per MCLK, the default up to ROM 0.9.22 (from 0.9.23 50.11 MHz,
20.0 ns per MCLK, which leaves more room). CR68 bit 2 gives a RAS low time of 4.5 or 3.5
MCLKs, bit 3 a precharge of 3.5 or 2.5 MCLKs. On the Trio64V+, MM81EC bit 15 shortens RAS low to 2.5
MCLKs and bit 16 the precharge to 1.5 MCLKs. CR58 bit 7 moves 0.5 MCLK from precharge to RAS low
and leaves the cycle as long as it was (db018 7.3, CR58, CR68, MM81EC; T32/64 Table 5-2).

- **ECS VI-940 (86C764-P, 1 MB)**, Mitsubishi M5M44260CXX-7 (70 ns fast page): strap CR68 = 00h,
  RAS low 82 ns, precharge 64 ns. Each shorter CR68 setting puts RAS low (64 ns) or precharge
  (45 ns) below the part's minimums, although the test image `c68b.vbi` ran clean and raised byte
  reads 6-21 %. Byte reads stay 7-8 % below the stock ROM in 13h, 12h and the EGA modes (#186).
- **STB Powergraph 64 and Hercules Terminator 64 (86C765)**, Mosel Vitelic V53C16258H50 (EDO,
  50 ns: tRAS 50 ns, tRP 30 ns, tRC 90 ns) on both: strap CR36 bits 3-2 = 00b (1-cycle EDO) and
  CR68 = FFh, already the fastest CR68 timing (RAS low 3.5 MCLKs = 64 ns, precharge 2.5 MCLKs =
  46 ns, no CAS/OE stretch). MM81EC bit 15 (RAS low 46 ns) and bit 16 (precharge 27 ns) are out of
  spec and were not run. Both would be in spec only at a memory clock of 50 MHz or less, which costs
  more speed than they give. CR58 bit 7 (RAS low 73 ns, precharge 36 ns) is in spec but gave
  nothing (#294, 10 December 2026, ROM 0.9.14, RAS294 with the bench helper RASTIME on the share):

  | | STB 1 MB, strap / CR58 bit 7 | Hercules 2 MB, strap / CR58 bit 7 |
  |---|---|---|
  | S3TESTS engine fill, column 4 KB apart | 6.1 / 6.1 MCLK/px | 6.1 / 6.1 MCLK/px |
  | S3TESTS engine fill, row | 1.2 / 1.2 MCLK/px | 1.2 / 1.2 MCLK/px |
  | S3TESTS VRAM all banks | PASS / PASS | PASS / PASS |
  | VIDSPEED, largest change in any video mode | 0.6 % | 0.9 % |

  The engine fill times were equal to the tenth of a microsecond. VIDSPEED changed only in its last
  digits, up or down.
