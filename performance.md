# Performance

CPU access to video memory, our ROM against the stock ROM on the same card, measured with VIDSPEED
(a DOS benchmark that times 8-, 16- and 32-bit writes and reads to video memory in each mode).
The work behind these numbers is in issue [#186](https://github.com/reinvga/vga/issues/186).

## What we tune for

We tune performance for games in DOS and Windows released in 1993 or later, in four mode groups:
mode 13h (320x200x256), the unchained 256-colour modes (Mode X: 320x200, 320x240, 360x480), the
VESA 256-colour modes (640x400 and up) and the VESA 15/16-bit modes. The VESA groups take in
the VBE 2.0 linear frame buffer as well as the banked window, once the ROM offers it
(Q-2026-11-29-1). A speed gap against the stock ROM counts where those games feel it.

The order of priority, highest first:

1. the VESA modes (256 colours, 15/16 bits). A frame there is several times the bytes of a 13h
   frame (300 KB at 640x480x256, against 64 KB), so the card's speed shows in the frame rate;
2. among the VGA modes, 13h and Mode X. Most games of the period use them, but a frame takes
   under 2 ms on these cards, so the CPU is the limit more often than the card;
3. the other VGA modes (0Dh-12h);
4. last, the EGA, CGA, monochrome and text modes.

When a setting helps one level and costs another, the higher level wins.

Within a mode, the kinds of access weigh, highest first:

1. CPU writes, 32- and 16-bit: games draw in system memory and copy the frame to the screen;
2. 8-bit writes: in Mode X they come first with the 32- and 16-bit writes, since games such as
   Doom draw there byte by byte straight into video memory;
3. reads. Games read video memory little. The exception is Mode X, where games copy within video
   memory through the VGA latches (a read and a write per byte), so reads there count with the
   writes.

VIDSPEED measures the DOS side: CPU access through the VGA and VESA windows. Windows games
(DirectDraw) and the desktop go through the display driver and the chip's linear aperture. The
driver sets the mode itself, and what the ROM decides there is the state POST leaves: the memory
clock, the memory timing and whatever mode registers the driver does not rewrite. So speed under
Windows is judged by a measurement under Windows, such as a DirectDraw blit or a game timedemo
(#275), not by VIDSPEED.

Older games, and the CGA, EGA, monochrome and text modes, need no tuning. On a PCI system with
these chips, their speed is high enough for smooth play in any case. A gap there is recorded in
the tables below but is not a reason to change the ROM. Outside the four groups we accept a speed
loss against the stock ROM as long as it is not large, when it buys speed in the four groups: a
setting that suits them can be chosen even if it costs the other modes some speed.

## DSP-3364P (86C764X), 2 MB fast page

Both ROMs run the card's memory clock at 70 MHz: the stock ROM does so itself (69.80 MHz, spec A
open question 4, decision MCLK-OBS), and ours was built for it at 70 MHz (today
`build.py --mclk 70 --overclock`, [src/rom/build.py](src/rom/build.py); POST-22, #412). Same card,
same machine (AMD K6-2, CPUID 058Ch, under DOS).

- Stock: the card with its own BIOS, the dirty side's baseline of Q-2026-12-15-3
  ([fact-base/s3/results/456-M1-STOCK/764X-DSP3364P/](fact-base/s3/results/456-M1-STOCK/764X-DSP3364P/),
  `S_DSP.SPD`, received 15 December 2026; issue #423). Until 17 December 2026 this column held a
  clean-side run with the vendor ROM in the card (1 December 2026), which the project no longer
  makes (#391). The two agree within 1 % in every figure, so no conclusion below changed.
- Ours: ROM 0.8.11 ([PR #250](https://github.com/reinvga/vga/pull/250): CR31 bit 2, the 16-bit
  memory path, also in the packed and direct colour VESA modes; the display FIFO M for the build's
  memory clock, [PR #245](https://github.com/reinvga/vga/pull/245)), run as the test image
  `x70c.vbi`, the same code before the version bump (`764x_02.spd`). At 70 MHz the build leaves SRA bit 7 (2-MCLK CPU writes) off, as the data book
  recommends it only below 57 MHz. RUNTESTS on this image: VALIDATE 160 PASS / 0 FAIL / 0 WARN,
  every picture right.

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
timing column is what VIDSPEED measured in the runs of 1 December 2026; `S_DSP.SPD` gives the
same timings for the stock ROM to 0.1 kHz, except 264x43 (24.3 kHz), 640x480x16bit (28.7 kHz) and
800x600 with 15/16 and 24 bits (36.5 kHz).

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10448 / 10448 | 1809 / 1783 | 26947 / 26947 | 3631 / 3580 | 51200 / 39384 (-23 %) | 4612 / 4654 |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10343 / 10343 | 1712 / 1698 | 26947 / 26947 | 3424 / 3401 | 40960 / 36571 (-11 %) | 4432 / 4471 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1710 / 1696 | 26947 / 26597 | 3424 / 3396 | 39384 / 35929 (-9 %) | 4432 / 4461 |
| 264x25 (text) | 71 Hz 28.3 kHz, both | 7010 / 10302 (+47 %) | 1761 / 1776 | 15644 / 26819 (+71 %) | 3527 / 3557 | 23797 / 31879 (+34 %) | 4234 / 4245 |
| 264x43 (text) | 71 Hz 24.8 kHz, both | 7357 / 10268 (+40 %) | 1832 / 1834 | 16896 / 26661 (+58 %) | 3664 / 3669 | 29959 / 33792 (+13 %) | 4423 / 4416 |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2041 / 2044 | 26742 / 26742 | 4087 / 4091 | 56015 / 42297 (-24 %) | 5136 / 5136 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2108 / 2085 | 24821 / 20419 (-18 %) | 2541 / 2557 | 25907 / 20419 (-21 %) | 2817 / 2816 |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2108 / 2085 | 24674 / 20378 (-17 %) | 2540 / 2556 | 25924 / 20378 (-21 %) | 2817 / 2815 |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 2120 / 2100 | 24975 / 20716 (-17 %) | 2564 / 2580 | 26846 / 20716 (-23 %) | 2855 / 2854 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 2048 / 2050 | 26947 / 21113 (-22 %) | 2572 / 2572 | 28444 / 21113 (-26 %) | 2904 / 2909 |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2096 / 2079 | 26684 / 26684 | 4191 / 4158 | 51360 / 40554 (-21 %) | 5069 / 5104 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2103 / 2080 | 24576 / 20310 (-17 %) | 2529 / 2546 | 25533 / 20310 (-20 %) | 2801 / 2798 |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2103 / 2080 | 24576 / 20310 (-17 %) | 2529 / 2546 | 25533 / 20310 (-20 %) | 2801 / 2798 |
| 800x600x2 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1995 / 2008 | 26666 / 19418 (-27 %) | 2375 / 2449 (+3 %) | 27876 / 19418 (-30 %) | 2787 / 2738 |
| 800x600x16 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1995 / 2008 | 26666 / 19418 (-27 %) | 2375 / 2449 (+3 %) | 27876 / 19418 (-30 %) | 2787 / 2738 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2058 / 2090 | 26666 / 26666 | 2536 / 4180 (+65 %) | 29221 / 40320 (+38 %) | 2805 / 5078 (+81 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2056 / 2086 | 26666 / 26666 | 2529 / 4173 (+65 %) | 29120 / 40127 (+38 %) | 2795 / 5065 (+81 %) |
| 800x600x256 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1992 / 2004 | 26666 / 26666 | 2374 / 4009 (+69 %) | 27955 / 37777 (+35 %) | 2785 / 4891 (+76 %) |
| 1024x768x2 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1991 | 26497 / 18211 (-31 %) | 2351 / 2433 (+3 %) | 27140 / 18211 (-33 %) | 2620 / 2732 (+4 %) |
| 1024x768x16 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1991 | 26497 / 18211 (-31 %) | 2351 / 2433 (+3 %) | 27140 / 18211 (-33 %) | 2620 / 2732 (+4 %) |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 2022 / 1993 | 23989 / 20107 (-16 %) | 2534 / 2519 | 24908 / 20107 (-19 %) | 2851 / 2865 |
| 1024x768x256 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1995 (+2 %) | 26539 / 26666 | 2351 / 3991 (+70 %) | 27184 / 33346 (+23 %) | 2620 / 4858 (+85 %) |
| 1280x1024x256 (S-VGA) | 89 Hz 45.4 kHz / 60 Hz 61.6 kHz | 10265 / 10265 | 1922 / 1999 (+4 %) | 23360 / 24558 (+5 %) | 2403 / 3999 (+66 %) | 23724 / 27229 (+15 %) | 2737 / 4907 (+79 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2005 / 2006 | 23071 / 26666 (+16 %) | 2436 / 4012 (+65 %) | 23995 / 35993 (+50 %) | 2745 / 4863 (+77 %) |
| 800x600x16bit (S-VGA) | 60 Hz 36.3 kHz, both | 10265 / 10265 | 2008 / 2020 | 22727 / 26666 (+17 %) | 2455 / 4041 (+65 %) | 23491 / 31587 (+34 %) | 2765 / 4891 (+77 %) |
| 1024x768x16bit (S-VGA) | 86 Hz 33.2 kHz / 60 Hz 46.2 kHz | 10265 / 9814 (-4 %) | 1992 / 1997 | 17220 / 21151 (+23 %) | 2454 / 3995 (+63 %) | 17958 / 24203 (+35 %) | 2750 / 4878 (+77 %) |
| 640x480x24bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2009 / 2008 | 18391 / 24630 (+34 %) | 2468 / 4017 (+63 %) | 19301 / 28477 (+48 %) | 2766 / 4939 (+79 %) |
| 800x600x24bit (S-VGA) | 60 Hz 36.3 kHz, both | 8865 / 8278 (-7 %) | 1935 / 1918 | 13862 / 18251 (+32 %) | 2269 / 3835 (+69 %) | 14459 / 21726 (+50 %) | 2544 / 4599 (+81 %) |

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

### ROM 1.0.2 at 69.80 MHz (18 December 2026)

The same comparison with ROM 1.0.2, built from main at fe67f10, the last change to `src/rom` and
`bench` before the run (`102_dsp.spd`). The build loads the board's own clock, 69.80 MHz
(`build.mclk=69.8`, `build.overclock=1` in [bench/boards/dsp3364p.prf](bench/boards/dsp3364p.prf),
#422), and leaves SRA bit 7 off, as above 57 MHz it always does. Same card and machine (AMD K6-2,
plain DOS after a cold boot), issue #423. Every figure is within 3.4 % of the ROM 0.8.11 column
above, so the picture has not changed. Stock is `S_DSP.SPD` again.

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
text lines are named as VIDSPEED prints them (appendix, "VIDSPEED's text mode lines").

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10448 / 10448 | 1809 / 1777 | 26947 / 26947 | 3631 / 3580 | 51200 / 39384 (-23 %) | 4612 / 4654 |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10343 / 10343 | 1712 / 1698 | 26947 / 26947 | 3424 / 3401 | 40960 / 35310 (-14 %) | 4432 / 4452 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1710 / 1698 | 26947 / 26597 | 3424 / 3396 | 39384 / 35929 (-9 %) | 4432 / 4461 |
| 264x25 (text) | 71 Hz 28.2 kHz / 71 Hz 28.3 kHz | 7010 / 10302 (+47 %) | 1761 / 1767 | 15644 / 26819 (+71 %) | 3527 / 3534 | 23797 / 32492 (+37 %) | 4234 / 4234 |
| 264x43 (text) | 71 Hz 24.3 kHz / 71 Hz 24.8 kHz | 7357 / 10268 (+40 %) | 1832 / 1825 | 16896 / 26661 (+58 %) | 3664 / 3650 | 29959 / 33792 (+13 %) | 4423 / 4416 |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2041 / 2037 | 26742 / 26742 | 4087 / 4075 | 56015 / 42297 (-24 %) | 5136 / 5136 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 2108 / 2066 | 24821 / 20319 (-18 %) | 2541 / 2539 | 25907 / 20319 (-22 %) | 2817 / 2810 |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2108 / 2069 | 24674 / 20378 (-17 %) | 2540 / 2539 | 25924 / 20378 (-21 %) | 2817 / 2809 |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 2120 / 2084 | 24975 / 20657 (-17 %) | 2564 / 2564 | 26846 / 20657 (-23 %) | 2855 / 2848 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 2048 / 2043 | 26947 / 21113 (-22 %) | 2572 / 2572 | 28444 / 21113 (-26 %) | 2904 / 2900 |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2096 / 2061 | 26684 / 26684 | 4191 / 4122 | 51360 / 40454 (-21 %) | 5069 / 5067 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2103 / 2063 | 24576 / 20227 (-18 %) | 2529 / 2528 | 25533 / 20227 (-21 %) | 2801 / 2793 |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 2103 / 2062 | 24576 / 20227 (-18 %) | 2529 / 2528 | 25533 / 20227 (-21 %) | 2801 / 2793 |
| 800x600x2 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1995 / 2009 | 26666 / 19345 (-27 %) | 2375 / 2448 (+3 %) | 27876 / 19369 (-31 %) | 2787 / 2740 |
| 800x600x16 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1995 / 2009 | 26666 / 19369 (-27 %) | 2375 / 2448 (+3 %) | 27876 / 19369 (-31 %) | 2787 / 2740 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 2058 / 2067 | 26666 / 26666 | 2536 / 4134 (+63 %) | 29221 / 40127 (+37 %) | 2805 / 5068 (+81 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2056 / 2062 | 26666 / 26666 | 2529 / 4125 (+63 %) | 29120 / 40031 (+37 %) | 2795 / 5056 (+81 %) |
| 800x600x256 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1992 / 2003 | 26666 / 26666 | 2374 / 4005 (+69 %) | 27955 / 37607 (+35 %) | 2785 / 4891 (+76 %) |
| 1024x768x2 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1984 | 26497 / 18093 (-32 %) | 2351 / 2421 (+3 %) | 27140 / 18093 (-33 %) | 2620 / 2718 (+4 %) |
| 1024x768x16 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1994 (+2 %) | 26497 / 18093 (-32 %) | 2351 / 2432 (+3 %) | 27140 / 18093 (-33 %) | 2620 / 2717 (+4 %) |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 2022 / 2012 | 23989 / 20034 (-16 %) | 2534 / 2515 | 24908 / 20034 (-20 %) | 2851 / 2844 |
| 1024x768x256 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1952 / 1992 (+2 %) | 26539 / 26666 | 2351 / 3983 (+69 %) | 27184 / 33083 (+22 %) | 2620 / 4830 (+84 %) |
| 1280x1024x256 (S-VGA) | 89 Hz 45.4 kHz / 60 Hz 61.6 kHz | 10265 / 10265 | 1922 / 1995 (+4 %) | 23360 / 24450 (+5 %) | 2403 / 3990 (+66 %) | 23724 / 26966 (+14 %) | 2737 / 4904 (+79 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.7 kHz / 60 Hz 28.6 kHz | 10265 / 10265 | 2005 / 2005 | 23071 / 26666 (+16 %) | 2436 / 4010 (+65 %) | 23995 / 35916 (+50 %) | 2745 / 4842 (+76 %) |
| 800x600x16bit (S-VGA) | 61 Hz 36.5 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 2008 / 2019 | 22727 / 26666 (+17 %) | 2455 / 4039 (+65 %) | 23491 / 31293 (+33 %) | 2765 / 4890 (+77 %) |
| 1024x768x16bit (S-VGA) | 86 Hz 33.2 kHz / 60 Hz 46.2 kHz | 10265 / 9780 (-5 %) | 1992 / 1994 | 17220 / 21071 (+22 %) | 2454 / 3989 (+63 %) | 17958 / 24133 (+34 %) | 2750 / 4878 (+77 %) |
| 640x480x24bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 2009 / 2005 | 18391 / 24558 (+34 %) | 2468 / 4011 (+63 %) | 19301 / 28380 (+47 %) | 2766 / 4937 (+78 %) |
| 800x600x24bit (S-VGA) | 61 Hz 36.5 kHz / 60 Hz 36.3 kHz | 8865 / 8234 (-7 %) | 1935 / 1962 | 13862 / 18133 (+31 %) | 2269 / 3925 (+73 %) | 14459 / 21614 (+49 %) | 2544 / 4543 (+79 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA); ours 160x60 (text), 264x50 (text),
264x60 (text), 320x200x16bit (S-VGA), 320x200x24bit (S-VGA).

The four mode groups we tune for:

- Mode 13h: 32-bit writes 21 % below stock (40454 against 51360); 8- and 16-bit writes and every
  read equal (#467).
- Mode X (360x480x256): 16-bit writes 16 % below, 32-bit writes 20 % below; reads equal (#467).
- VESA 256 colours: 16-bit writes equal or better (+5 % in 1280x1024), 32-bit writes +14 % to
  +37 %, 16- and 32-bit reads +63 % to +84 %. 8-bit access equal or better.
- VESA 15/16 bits: 16-bit writes +16 % to +22 %, 32-bit writes +33 % to +50 %, 16- and 32-bit
  reads +63 % to +77 %. 8-bit writes 5 % below in 1024x768x16bit, which the stock ROM runs
  interlaced.

Both losses in the four groups come from SRA bit 7 being off at 69.80 MHz. The experiment below
put 13h 14 % above stock with the bit on.

The other modes: 32-bit writes in 80x25 and 80x50 text and 04h 9 % to 24 % below; 16- and 32-bit
writes in 0Dh-12h, 102h and 104h 17 % to 33 % below; 132-column text writes +13 % to +71 %.
Reads equal or better throughout.

### SRA bit 7 above 57 MHz (an experiment, in the ROM since decision SRA7-ALL)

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
| 640x480x256 | 29120 | 40127 | 57838 (+99 %) |
| 640x480x16bit | 23995 | 35993 | 51137 (+113 %) |

The dirty side answered Q-2026-12-01-4 in the cleanroom export of 4 December 2026: the bit at
57 MHz and above is a free project choice (issue #186). Since project decision SRA7-ALL (owner,
18 December 2026, issue #467) POST sets the bit at every clock: the ECS VI-941B at 59.96 MHz showed
pixel errors under Windows with the bit off, and none with it set after POST (issue #463). The
tables of this file measured above 57 MHz before that ran with the bit off. No build loads an MCLK from 55 to 57 MHz (POST-23,
decision MCLK-SKIP), where the data book asks for SR15 bit 7 with the bit when linear addressing
is used.

## STB Powergraph 64 (86C765), 1 MB EDO

Both ROMs run the card's memory clock at 50.11 MHz: the stock ROM does so itself (spec A open
question 4), and ours is built for the board's own clock (`build.mclk=50.11` in
[bench/boards/stb.prf](bench/boards/stb.prf), #422). At that clock the ROM sets SRA bit 7. Same
card, same machine (AMD K6-2, plain DOS after a cold boot), issue #423.

- Stock: the card with its own BIOS, the dirty side's baseline of Q-2026-12-15-3
  ([fact-base/s3/results/456-M1-STOCK/765-STB/](fact-base/s3/results/456-M1-STOCK/765-STB/),
  `S_STB.SPD`, received 15 December 2026).
- Ours: ROM 1.0.2 built from main at fe67f10, the last change to `src/rom` and `bench` before the
  run (`102_stb.spd`, 18 December 2026).

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more.

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10240 / 10039 | 1835 / 1790 (-2 %) | 26947 / 25600 (-5 %) | 3683 / 3580 (-3 %) | 39384 / 39384 | 4530 / 4376 (-3 %) |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10240 / 9752 (-5 %) | 1796 / 1549 (-14 %) | 26947 / 23813 (-12 %) | 3592 / 3103 (-14 %) | 34133 / 34133 | 3849 / 3923 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10240 / 9660 (-6 %) | 1804 / 1547 (-14 %) | 26597 / 23813 (-10 %) | 3611 / 3098 (-14 %) | 33032 / 34133 (+3 %) | 3828 / 3915 (+2 %) |
| 264x25 (text) | 70 Hz 28.0 kHz / 71 Hz 28.3 kHz | 9654 / 9283 (-4 %) | 1374 / 1320 (-4 %) | 22832 / 21942 (-4 %) | 2751 / 2640 (-4 %) | 28637 / 26819 (-6 %) | 3399 / 3287 (-3 %) |
| 264x43 (text) | 70 Hz 24.1 kHz / 71 Hz 24.8 kHz | 9719 / 9374 (-4 %) | 1472 / 1414 (-4 %) | 23248 / 22528 (-3 %) | 2947 / 2832 (-4 %) | 30916 / 29354 (-5 %) | 3637 / 3505 (-4 %) |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1982 / 1958 | 26742 / 26571 | 3962 / 3917 | 44097 / 43633 | 4911 / 4694 (-4 %) |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1958 / 1849 (-6 %) | 21148 / 21366 | 2375 / 2311 (-3 %) | 21148 / 21366 | 2681 / 2554 (-5 %) |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1958 / 1849 (-6 %) | 21222 / 21333 | 2374 / 2311 (-3 %) | 21222 / 21333 | 2680 / 2552 (-5 %) |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 1972 / 1876 (-5 %) | 21397 / 21525 | 2396 / 2345 (-2 %) | 21397 / 21590 | 2703 / 2602 (-4 %) |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1986 / 1959 | 22021 / 22021 | 2455 / 2351 (-4 %) | 22021 / 22021 | 2771 / 2701 (-3 %) |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1956 / 1845 (-6 %) | 26684 / 26468 | 3913 / 3692 (-6 %) | 42226 / 42445 | 4746 / 4612 (-3 %) |
| 640x480x16 (VGA) | 60 Hz 28.7 kHz, both | 10272 / 10272 | 1954 / 1841 (-6 %) | 21095 / 21324 | 2369 / 2300 (-3 %) | 21095 / 21324 | 2673 / 2537 (-5 %) |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.7 kHz, both | 10272 / 10272 | 1954 / 1841 (-6 %) | 21095 / 21324 | 2369 / 2300 (-3 %) | 21095 / 21324 | 2674 / 2537 (-5 %) |
| 800x600x2 (S-VGA) | 75 Hz 45.0 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1625 / 1726 (+6 %) | 19742 / 20317 (+3 %) | 2104 / 2137 | 19742 / 20317 (+3 %) | 2458 / 2452 |
| 800x600x16 (S-VGA) | 75 Hz 45.0 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1625 / 1726 (+6 %) | 19742 / 20317 (+3 %) | 2105 / 2137 | 19742 / 20317 (+3 %) | 2458 / 2452 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1680 / 1651 | 20160 / 26497 (+31 %) | 2177 / 3303 (+52 %) | 20160 / 39098 (+94 %) | 2548 / 4243 (+67 %) |
| 640x480x256 (S-VGA) | 75 Hz 36.0 kHz / 60 Hz 28.7 kHz | 10265 / 10265 | 1847 / 1640 (-11 %) | 19213 / 26497 (+38 %) | 2048 / 3280 (+60 %) | 19213 / 38916 (+103 %) | 2446 / 4219 (+72 %) |
| 800x600x256 (S-VGA) | 75 Hz 45.0 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1811 / 1716 (-5 %) | 17363 / 26456 (+52 %) | 2084 / 3432 (+65 %) | 17363 / 35237 (+103 %) | 2456 / 4055 (+65 %) |
| 1024x768x2 (S-VGA) | 75 Hz 57.6 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1755 / 1707 (-3 %) | 17563 / 18411 (+5 %) | 2177 / 2011 (-8 %) | 17563 / 18391 (+5 %) | 2420 / 2165 (-11 %) |
| 1024x768x16 (S-VGA) | 75 Hz 57.6 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1755 / 1707 (-3 %) | 17563 / 18411 (+5 %) | 2177 / 2011 (-8 %) | 17563 / 18391 (+5 %) | 2420 / 2164 (-11 %) |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 1821 / 1792 | 20985 / 20905 | 2350 / 2257 (-4 %) | 21025 / 20905 | 2696 / 2577 (-4 %) |
| 1024x768x256 (S-VGA) | 75 Hz 57.6 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1644 / 1660 | 13793 / 26249 (+90 %) | 2000 / 3321 (+66 %) | 13805 / 30005 (+117 %) | 2305 / 3751 (+63 %) |
| 320x200x16bit (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1684 / 1680 | 20160 / 26497 (+31 %) | 2180 / 3360 (+54 %) | 20160 / 39098 (+94 %) | 2549 / 4286 (+68 %) |
| 640x480x16bit (S-VGA) | 75 Hz 36.0 kHz / 60 Hz 28.7 kHz | 10265 / 10265 | 1731 / 1724 | 16221 / 26497 (+63 %) | 2144 / 3448 (+61 %) | 16221 / 33280 (+105 %) | 2455 / 4095 (+67 %) |
| 800x600x16bit (S-VGA) | 75 Hz 45.0 kHz / 60 Hz 36.3 kHz | 10252 / 10265 | 1614 / 1683 (+4 %) | 12992 / 24273 (+87 %) | 1989 / 3367 (+69 %) | 12992 / 28048 (+116 %) | 2238 / 3763 (+68 %) |
| 320x200x24bit (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1791 / 1716 (-4 %) | 17711 / 26414 (+49 %) | 2177 / 3433 (+58 %) | 17730 / 34300 (+93 %) | 2479 / 4131 (+67 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA), 640x480x24bit (S-VGA); ours 160x60 (text),
264x50 (text), 264x60 (text).

### What the table shows

- Packed and direct colour VESA modes (256 colours, 15/16 and 24 bits a pixel): ours above stock
  in 16- and 32-bit access in every mode. 16-bit writes +31 % to +90 %, 32-bit writes +93 % to
  +117 %, 16- and 32-bit reads +52 % to +72 %. The stock ROM runs 640x480 and up at 75 Hz and ours
  at 60 Hz, which leaves ours more memory time there, but the 70 Hz modes at the same timing in
  both (640x400x256, 320x200 with 15/16 and 24 bits) show the same gain. Byte reads are 4 % to
  11 % below stock in 320x200x24bit, 800x600x256 and 640x480x256.
- 32-bit writes in 80x25 text, 04h and 13h: equal. The DSP-3364P gap there (SRA bit 7 off at
  70 MHz) does not arise at 50.11 MHz.
- Standard modes (04h-06h, 0Dh-13h, 360x480) and the planar VESA modes 102h and 104h: writes equal
  or better (+3 % to +5 % in 102h and 104h). Reads up to 6 % below stock at the same timing;
  in 104h 8 % (16-bit) and 11 % (32-bit) below, although ours runs it at 60 Hz and stock at 75 Hz (#464).
- Text: the second 80x25 measurement and 160x50 are 10 % to 14 % below stock in byte reads and
  16-bit access, 5 % to 6 % in byte writes, at the same timing; 32-bit access equal. The first
  80x25 measurement is only 2 % to 5 % below. That first line is 40x25 text, the second 80x25 and
  160x50 is 80x50 (appendix, "VIDSPEED's text mode lines"), so the gap is in the 80-column text
  modes (#464). 132-column text 3 % to 6 % below,
  ours at 71 Hz 28.3 kHz and stock at 70 Hz 28.0 kHz.
- 8-bit writes are the same in every mode but text (the bus limit).

## Hercules Terminator 64 (86C765), 2 MB EDO

Both ROMs run the card's memory clock at 50.11 MHz: the stock ROM does so itself (spec A open
question 4), and ours is built for the board's own clock (`build.mclk=50.11` in
[bench/boards/hercules.prf](bench/boards/hercules.prf), #422). At that clock the ROM sets SRA
bit 7. Same card, same machine (AMD K6-2, plain DOS after a cold boot), issue #423.

- Stock: the card with its own BIOS, the dirty side's baseline of Q-2026-12-15-3
  ([fact-base/s3/results/456-M1-STOCK/765-HERC/](fact-base/s3/results/456-M1-STOCK/765-HERC/),
  `S_HERC.SPD`, received 15 December 2026).
- Ours: ROM 1.0.2 built from main at fe67f10, the last change to `src/rom` and `bench` before the
  run (`102_herc.spd`, 18 December 2026).

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
text lines are named as VIDSPEED prints them (appendix, "VIDSPEED's text mode lines").

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10240 / 10039 | 1815 / 1790 | 26947 / 25600 (-5 %) | 3631 / 3580 | 39384 / 39384 | 4530 / 4376 (-3 %) |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10240 / 9752 (-5 %) | 1600 / 1549 (-3 %) | 26256 / 23813 (-9 %) | 3210 / 3103 (-3 %) | 33032 / 34133 (+3 %) | 3849 / 3923 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10240 / 9660 (-6 %) | 1605 / 1549 (-3 %) | 26256 / 23540 (-10 %) | 3210 / 3098 (-3 %) | 32507 / 34133 (+5 %) | 3835 / 3915 (+2 %) |
| 264x25 (text) | 71 Hz 28.2 kHz / 71 Hz 28.3 kHz | 10117 / 9283 (-8 %) | 1531 / 1320 (-14 %) | 21942 / 21942 | 3066 / 2640 (-14 %) | 24486 / 26819 (+10 %) | 3300 / 3280 |
| 264x43 (text) | 71 Hz 27.2 kHz / 71 Hz 24.8 kHz | 10125 / 9374 (-7 %) | 1554 / 1414 (-9 %) | 21850 / 22528 (+3 %) | 3108 / 2835 (-9 %) | 25270 / 29061 (+15 %) | 3363 / 3501 (+4 %) |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1958 / 1957 | 26742 / 26571 | 3917 / 3914 | 43633 / 43633 | 4742 / 4694 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1897 / 1849 (-3 %) | 20829 / 21366 (+3 %) | 2349 / 2302 (-2 %) | 20829 / 21366 (+3 %) | 2554 / 2552 |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1896 / 1849 (-2 %) | 20897 / 21333 (+2 %) | 2349 / 2302 (-2 %) | 20897 / 21333 (+2 %) | 2553 / 2552 |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 1918 / 1876 (-2 %) | 21082 / 21525 (+2 %) | 2374 / 2339 | 21082 / 21525 (+2 %) | 2602 / 2602 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1961 / 1959 | 22021 / 22021 | 2375 / 2351 | 22021 / 22021 | 2734 / 2701 |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1891 / 1845 (-2 %) | 26640 / 26468 | 3782 / 3691 (-2 %) | 41583 / 42445 (+2 %) | 4687 / 4595 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1890 / 1840 (-3 %) | 20783 / 21324 (+3 %) | 2342 / 2290 (-2 %) | 20783 / 21277 (+2 %) | 2538 / 2537 |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1890 / 1840 (-3 %) | 20783 / 21324 (+3 %) | 2342 / 2290 (-2 %) | 20783 / 21277 (+2 %) | 2538 / 2537 |
| 800x600x2 (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1829 / 1725 (-6 %) | 19717 / 20290 (+3 %) | 2184 / 2144 | 19717 / 20290 (+3 %) | 2479 / 2449 |
| 800x600x16 (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1829 / 1725 (-6 %) | 19717 / 20290 (+3 %) | 2184 / 2144 | 19717 / 20290 (+3 %) | 2479 / 2449 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1847 / 1710 (-7 %) | 21178 / 26666 (+26 %) | 2289 / 3420 (+49 %) | 21178 / 41828 (+98 %) | 2514 / 4355 (+73 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 1841 / 1699 (-8 %) | 21124 / 26666 (+26 %) | 2282 / 3400 (+49 %) | 21124 / 41724 (+98 %) | 2504 / 4335 (+73 %) |
| 800x600x256 (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1769 / 1760 | 19896 / 26666 (+34 %) | 2120 / 3520 (+66 %) | 19873 / 39652 (+100 %) | 2364 / 4149 (+76 %) |
| 1024x768x2 (S-VGA) | 60 Hz 46.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1786 / 1700 (-5 %) | 17545 / 18391 (+5 %) | 2058 / 2007 (-2 %) | 17545 / 18391 (+5 %) | 2166 / 2164 |
| 1024x768x16 (S-VGA) | 60 Hz 46.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1786 / 1700 (-5 %) | 17545 / 18391 (+5 %) | 2058 / 2007 (-2 %) | 17545 / 18391 (+5 %) | 2166 / 2164 |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 1819 / 1791 | 20594 / 20905 | 2306 / 2256 (-2 %) | 20594 / 20905 | 2575 / 2576 |
| 1024x768x256 (S-VGA) | 60 Hz 46.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1758 / 1704 (-3 %) | 18035 / 26666 (+48 %) | 2136 / 3409 (+60 %) | 18035 / 35163 (+95 %) | 2396 / 4069 (+70 %) |
| 1280x1024x256 (S-VGA) | 87 Hz 44.5 kHz / 60 Hz 61.6 kHz | 10265 / 10265 | 1819 / 1685 (-7 %) | 17045 / 26666 (+56 %) | 2153 / 3370 (+57 %) | 17045 / 29898 (+75 %) | 2393 / 4104 (+72 %) |
| 320x200x16bit (S-VGA) | 70 Hz 28.1 kHz / 70 Hz 27.9 kHz | 10265 / 10265 | 1862 / 1715 (-8 %) | 21178 / 26666 (+26 %) | 2299 / 3429 (+49 %) | 21178 / 41828 (+98 %) | 2513 / 4368 (+74 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 1810 / 1753 (-3 %) | 19147 / 26666 (+39 %) | 2167 / 3507 (+62 %) | 19147 / 38120 (+99 %) | 2410 / 4152 (+72 %) |
| 800x600x16bit (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1805 / 1755 (-3 %) | 17097 / 26666 (+56 %) | 2157 / 3510 (+63 %) | 17097 / 34371 (+101 %) | 2412 / 4145 (+72 %) |
| 1024x768x16bit (S-VGA) | 60 Hz 46.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1803 / 1715 (-5 %) | 13114 / 24775 (+89 %) | 2148 / 3431 (+60 %) | 13114 / 27862 (+112 %) | 2385 / 4039 (+69 %) |
| 320x200x24bit (S-VGA) | 70 Hz 28.1 kHz / 70 Hz 27.9 kHz | 10265 / 10265 | 1810 / 1747 (-3 %) | 19435 / 26666 (+37 %) | 2194 / 3495 (+59 %) | 19413 / 38382 (+98 %) | 2456 / 4192 (+71 %) |
| 640x480x24bit (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 1811 / 1752 (-3 %) | 15559 / 26666 (+71 %) | 2179 / 3505 (+61 %) | 15573 / 31707 (+104 %) | 2423 / 4144 (+71 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA); ours 160x60 (text), 264x50 (text),
264x60 (text).

### What the table shows

The four mode groups we tune for:

- Mode 13h: writes equal (32-bit +2 %), reads up to 2 % below stock.
- Mode X (360x480x256): writes equal, reads up to 2 % below.
- VESA 256 colours: 16-bit writes +26 % to +56 %, 32-bit writes +75 % to +100 %, 16- and 32-bit
  reads +49 % to +76 %. Byte reads up to 8 % below.
- VESA 15/16 bits: 16-bit writes +26 % to +89 %, 32-bit writes +98 % to +112 %, 16- and 32-bit
  reads +49 % to +74 %. Byte reads 3 % to 8 % below.

The other modes: CGA, EGA and 12h writes equal or up to 3 % above, byte reads up to 3 % below;
102h and 104h writes +3 % and +5 %, byte reads 5 % and 6 % below. 80-column text (the second
80x25 line and 160x50): byte reads 3 % below and 16-bit writes 9 % to 10 % below, against 14 %
and 10 % to 12 % on the STB, the same chip and memory at the same clock (#464). 132-column text:
byte and 16-bit reads 9 % to 14 % below, 32-bit writes +10 % to +15 %.

## ECS VI-940 (86C764-P), 1 MB fast page

Both ROMs run the card's memory clock at 55.48 MHz: the stock ROM does so itself (spec A open
question 4), and ours is built for the board's own clock (`build.mclk=55.48` with
`build.s3.trio64.mclk_skip=allow` in [bench/boards/vi940.prf](bench/boards/vi940.prf), #422). At that clock
the ROM sets SRA bit 7. Same card, same machine (AMD K6-2, plain DOS after a cold boot), issue #423.

- Stock: the card with its own BIOS, the dirty side's baseline of Q-2026-12-15-3
  ([fact-base/s3/results/456-M1-STOCK/764P-VI940/](fact-base/s3/results/456-M1-STOCK/764P-VI940/),
  `S_VI940.SPD`, received 15 December 2026).
- Ours: ROM 1.0.2 built from main at fe67f10, the last change to `src/rom` and `bench` before the
  run (`102_940.spd`, 18 December 2026).

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
text lines are named as VIDSPEED prints them (appendix, "VIDSPEED's text mode lines").

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10448 / 10240 | 1651 / 1646 | 25600 / 26947 (+5 %) | 3303 / 3303 | 34133 / 42666 (+25 %) | 3764 / 3737 |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10039 / 10240 (+2 %) | 1501 / 1479 | 21787 / 26256 (+21 %) | 3002 / 2968 | 26256 / 36571 (+39 %) | 3531 / 3459 (-2 %) |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 9990 / 10189 | 1495 / 1480 | 21787 / 26256 (+21 %) | 2994 / 2968 | 26597 / 36571 (+38 %) | 3531 / 3465 |
| 264x25 (text) | 71 Hz 28.2 kHz / 71 Hz 28.3 kHz | 5166 / 10178 (+97 %) | 1623 / 1496 (-8 %) | 11652 / 25217 (+116 %) | 3249 / 2995 (-8 %) | 16091 / 31879 (+98 %) | 3469 / 3169 (-9 %) |
| 264x43 (text) | 71 Hz 24.3 kHz / 71 Hz 24.8 kHz | 5847 / 10196 (+74 %) | 1682 / 1560 (-7 %) | 13708 / 25270 (+84 %) | 3371 / 3121 (-7 %) | 21850 / 34189 (+56 %) | 3687 / 3410 (-8 %) |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1713 / 1713 | 26742 / 26742 | 3431 / 3428 | 39477 / 45551 (+15 %) | 4423 / 4414 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1785 / 1708 (-4 %) | 19279 / 21932 (+14 %) | 2222 / 2186 | 19279 / 22048 (+14 %) | 2431 / 2372 (-2 %) |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1782 / 1705 (-4 %) | 19230 / 21903 (+14 %) | 2222 / 2185 | 19320 / 22021 (+14 %) | 2430 / 2371 (-2 %) |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 1820 / 1753 (-4 %) | 20078 / 22540 (+12 %) | 2278 / 2233 | 20191 / 22611 (+12 %) | 2486 / 2443 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1722 / 1722 | 20078 / 23011 (+15 %) | 2221 / 2216 | 19883 / 23011 (+16 %) | 2572 / 2461 (-4 %) |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1779 / 1689 (-5 %) | 26684 / 26684 | 3560 / 3381 (-5 %) | 38191 / 43574 (+14 %) | 4458 / 4399 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1775 / 1696 (-4 %) | 18941 / 21748 (+15 %) | 2288 / 2264 | 18977 / 21796 (+15 %) | 2412 / 2352 (-2 %) |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1774 / 1696 (-4 %) | 18904 / 21748 (+15 %) | 2289 / 2255 | 18977 / 21796 (+15 %) | 2411 / 2352 (-2 %) |
| 800x600x2 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1779 / 1761 | 19152 / 20645 (+8 %) | 2102 / 2109 | 19176 / 20672 (+8 %) | 2341 / 2315 |
| 800x600x16 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1779 / 1761 | 19152 / 20645 (+8 %) | 2102 / 2109 | 19176 / 20672 (+8 %) | 2342 / 2315 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1789 / 1754 | 20257 / 26666 (+32 %) | 2175 / 3509 (+61 %) | 20281 / 35163 (+73 %) | 2397 / 4233 (+77 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 1782 / 1746 (-2 %) | 19503 / 26666 (+37 %) | 2165 / 3493 (+61 %) | 19549 / 34726 (+78 %) | 2384 / 4212 (+77 %) |
| 800x600x256 (S-VGA) | 57 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1763 / 1735 | 16640 / 22820 (+37 %) | 2101 / 3471 (+65 %) | 16656 / 27724 (+66 %) | 2348 / 3996 (+70 %) |
| 1024x768x2 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1778 / 1713 (-4 %) | 17637 / 18995 (+8 %) | 2136 / 2041 (-4 %) | 17655 / 19038 (+8 %) | 2337 / 2252 (-4 %) |
| 1024x768x16 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1778 / 1713 (-4 %) | 17637 / 18995 (+8 %) | 2136 / 2040 (-4 %) | 17655 / 19038 (+8 %) | 2337 / 2252 (-4 %) |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 1820 / 1755 (-4 %) | 17780 / 21515 (+21 %) | 2235 / 2027 (-9 %) | 17866 / 21557 (+21 %) | 2459 / 2405 (-2 %) |
| 1024x768x256 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 7261 (-29 %) | 1681 / 1597 (-5 %) | 14509 / 15974 (+10 %) | 2038 / 3194 (+57 %) | 14522 / 19686 (+36 %) | 2292 / 3378 (+47 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.7 kHz / 60 Hz 28.6 kHz | 9266 / 8758 (-5 %) | 1738 / 1737 | 12833 / 19060 (+49 %) | 2028 / 3475 (+71 %) | 12862 / 24099 (+87 %) | 2244 / 3861 (+72 %) |
| 800x600x16bit (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 5587 / 5292 (-5 %) | 1368 / 1264 (-8 %) | 8964 / 12058 (+35 %) | 1481 / 2529 (+71 %) | 8983 / 16959 (+89 %) | 1587 / 2766 (+74 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA); ours 160x60 (text), 264x50 (text),
264x60 (text), 320x200x16bit (S-VGA), 320x200x24bit (S-VGA).

### What the table shows

The four mode groups we tune for:

- Mode 13h: 32-bit writes +14 %, 8- and 16-bit writes equal. Byte and 16-bit reads 5 % below
  stock, 32-bit reads equal.
- Mode X (360x480x256): writes +21 % (16- and 32-bit), 8-bit equal. Reads 2 % to 9 % below.
- VESA 256 colours: 16- and 32-bit writes +10 % to +78 %, 16- and 32-bit reads +47 % to +77 %.
  8-bit writes are equal except in 1024x768x256, where they are 29 % below stock (7261 against
  10265) and byte reads 5 % below (#466). There the stock ROM runs 1024x768 interlaced
  (86 Hz, 33.1 kHz) and ours at 60 Hz non-interlaced (46.2 kHz), which takes more memory time
  for the display on 1 MB of fast page memory.
- VESA 15/16 bits: 16- and 32-bit writes +35 % to +89 %, 16- and 32-bit reads +71 % to +74 %.
  8-bit writes 5 % below, and byte reads 8 % below in 800x600x16bit, at nearly the same timing.

The other modes:

- Text: writes up to +25 % in 40x25 and up to +39 % in 80x25 and 80x50, reads within 2 %.
  132 columns: writes +56 % to +116 %, reads 7 % to 9 % below.
- CGA, EGA and the planar VGA and VESA modes (102h, 104h): 16- and 32-bit writes +8 % to
  +16 %, byte reads up to 4 % below. In 104h, which the stock ROM runs interlaced, reads are 4 %
  below.
- Byte reads in 13h, 12h and the EGA modes are 4 % to 5 % below stock, against the 7 % to 8 %
  in "DRAM timing" below.

## ECS VI-941B (86C764-P), 2 MB fast page

Both ROMs run the card's memory clock at 59.96 MHz: the stock ROM does so itself (spec A open
question 4), and ours is built for the board's own clock (`build.mclk=59.96` in
[bench/boards/vi941b.prf](bench/boards/vi941b.prf), #422). The build also writes CR68 = 80h
(`build.s3.trio64.hardcode_cr68=0000`, bits 3-0 = 0000). Above 57 MHz the ROM leaves SRA bit 7 off (#467). Same card, same
machine (AMD K6-2, plain DOS after a cold boot), issue #423. Q-2026-12-17-3 (pixel errors under
Windows at this clock) is still open.

- Stock: the card with its own BIOS, the dirty side's baseline of Q-2026-12-15-3
  ([fact-base/s3/results/456-M1-STOCK/764P-VI941B/](fact-base/s3/results/456-M1-STOCK/764P-VI941B/),
  `S_940.SPD` there despite its name; `RUN.txt` gives the VI-941B; received 15 December 2026).
- Ours: ROM 1.0.2 built from main at fe67f10, the last change to `src/rom` and `bench` before the
  run (`102_941b.spd`, 18 December 2026).

Bytes per millisecond, **stock / ours**, with the change in brackets when it is 2 % or more. The
text lines are named as VIDSPEED prints them (appendix, "VIDSPEED's text mode lines").

| Mode | Timing, stock / ours | 8-bit W | 8-bit R | 16-bit W | 16-bit R | 32-bit W | 32-bit R |
|---|---|---|---|---|---|---|---|
| 80x25 (text) | 70 Hz 27.9 kHz, both | 10448 / 10240 | 1667 / 1662 | 26947 / 26947 | 3346 / 3324 | 36571 / 32000 (-12 %) | 3820 / 3878 |
| 80x25 (text), second measurement | 70 Hz 27.9 kHz, both | 10138 / 10240 | 1462 / 1460 | 22260 / 26256 (+18 %) | 2925 / 2925 | 29257 / 29257 | 3230 / 3220 |
| 160x50 (text) | 70 Hz 27.9 kHz, both | 10088 / 10240 | 1456 / 1455 | 22021 / 25924 (+18 %) | 2913 / 2913 | 28444 / 28444 | 3250 / 3240 |
| 264x25 (text) | 71 Hz 28.2 kHz / 71 Hz 28.3 kHz | 5182 / 10240 (+98 %) | 1629 / 1634 | 11733 / 23145 (+97 %) | 3261 / 3268 | 17066 / 25217 (+48 %) | 3512 / 3542 |
| 264x43 (text) | 71 Hz 24.3 kHz / 71 Hz 24.8 kHz | 5847 / 10232 (+75 %) | 1703 / 1692 | 13773 / 23436 (+70 %) | 3406 / 3391 | 22354 / 26661 (+19 %) | 3769 / 3779 |
| 320x200x4 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1752 / 1732 | 26742 / 26742 | 3503 / 3462 | 41870 / 34833 (-17 %) | 4515 / 4515 |
| 640x200x2 (CGA) | 70 Hz 27.9 kHz, both | 10285 / 10285 | 1843 / 1842 | 20122 / 16714 (-17 %) | 2296 / 2297 | 20319 / 16714 (-18 %) | 2532 / 2532 |
| 640x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1845 / 1838 | 20078 / 16718 (-17 %) | 2294 / 2295 | 20378 / 16718 (-18 %) | 2531 / 2531 |
| 640x350x16 (EGA) | 70 Hz 24.4 kHz, both | 10269 / 10269 | 1883 / 1879 | 20897 / 17066 (-18 %) | 2344 / 2344 | 21397 / 17026 (-20 %) | 2602 / 2602 |
| 320x200x16 (EGA) | 70 Hz 27.9 kHz, both | 10291 / 10291 | 1762 / 1738 | 20686 / 17504 (-15 %) | 2267 / 2267 | 21113 / 17504 (-17 %) | 2635 / 2639 |
| 320x200x256 (VGA/MCGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1837 / 1834 | 26684 / 26684 | 3676 / 3669 | 40255 / 33165 (-18 %) | 4579 / 4582 |
| 640x480x16 (VGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1835 / 1829 | 19819 / 16605 (-16 %) | 2285 / 2283 | 20062 / 16605 (-17 %) | 2509 / 2509 |
| 640x480x2 (VGA/MCGA) | 60 Hz 28.6 kHz, both | 10272 / 10272 | 1833 / 1831 | 19819 / 16605 (-16 %) | 2290 / 2290 | 20062 / 16605 (-17 %) | 2509 / 2509 |
| 800x600x2 (S-VGA) | 56 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1816 / 1801 | 22260 / 15933 (-28 %) | 2141 / 2155 | 22358 / 15933 (-29 %) | 2383 / 2388 |
| 800x600x16 (S-VGA) | 56 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10267 / 10267 | 1816 / 1801 | 22260 / 15933 (-28 %) | 2141 / 2155 | 22358 / 15933 (-29 %) | 2383 / 2388 |
| 640x400x256 (S-VGA) | 70 Hz 27.9 kHz, both | 10265 / 10265 | 1828 / 1812 | 23491 / 26666 (+14 %) | 2285 / 3625 (+59 %) | 23757 / 32824 (+38 %) | 2516 / 4511 (+79 %) |
| 640x480x256 (S-VGA) | 60 Hz 28.6 kHz, both | 10265 / 10265 | 1817 / 1804 | 23426 / 26666 (+14 %) | 2273 / 3608 (+59 %) | 23590 / 32632 (+38 %) | 2503 / 4484 (+79 %) |
| 800x600x256 (S-VGA) | 56 Hz 33.9 kHz / 60 Hz 36.3 kHz | 10265 / 10265 | 1816 / 1773 (-2 %) | 22423 / 26666 (+19 %) | 2139 / 3547 (+66 %) | 22514 / 29845 (+33 %) | 2370 / 4276 (+80 %) |
| 1024x768x2 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1816 / 1719 (-5 %) | 21559 / 14560 (-32 %) | 2154 / 2149 | 21726 / 14560 (-33 %) | 2365 / 2398 |
| 1024x768x16 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1816 / 1719 (-5 %) | 21587 / 14560 (-33 %) | 2154 / 2150 | 21726 / 14560 (-33 %) | 2365 / 2398 |
| 360x480x256 (VGA) | 60 Hz 28.7 kHz, both | 10268 / 10268 | 1839 / 1835 | 20181 / 16432 (-19 %) | 2316 / 2316 | 20480 / 16432 (-20 %) | 2573 / 2575 |
| 1024x768x256 (S-VGA) | 86 Hz 33.1 kHz / 60 Hz 46.2 kHz | 10265 / 10265 | 1816 / 1718 (-5 %) | 21726 / 24203 (+11 %) | 2152 / 3436 (+60 %) | 21868 / 25109 (+15 %) | 2361 / 4257 (+80 %) |
| 1280x1024x256 (S-VGA) | 89 Hz 45.4 kHz / 60 Hz 61.6 kHz | 10265 / 8303 (-19 %) | 1743 / 1749 | 18452 / 17768 (-4 %) | 2082 / 3498 (+68 %) | 18554 / 18803 | 2323 / 3924 (+69 %) |
| 640x480x16bit (S-VGA) | 60 Hz 28.7 kHz / 60 Hz 28.6 kHz | 10265 / 10265 | 1807 / 1787 | 18251 / 26208 (+44 %) | 2200 / 3575 (+62 %) | 18452 / 28142 (+53 %) | 2418 / 4383 (+81 %) |
| 800x600x16bit (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 10265 / 10037 (-2 %) | 1772 / 1765 | 17977 / 21531 (+20 %) | 2139 / 3531 (+65 %) | 18093 / 23263 (+29 %) | 2375 / 4239 (+78 %) |
| 1024x768x16bit (S-VGA) | 86 Hz 33.2 kHz / 60 Hz 46.2 kHz | 9645 / 7098 (-26 %) | 1765 / 1773 | 12992 / 15444 (+19 %) | 2089 / 3547 (+70 %) | 13134 / 17063 (+30 %) | 2314 / 3885 (+68 %) |
| 640x480x24bit (S-VGA) | 60 Hz 28.6 kHz, both | 10037 / 8690 (-13 %) | 1787 / 1767 | 14226 / 18931 (+33 %) | 2068 / 3534 (+71 %) | 14409 / 20733 (+44 %) | 2284 / 4125 (+81 %) |
| 800x600x24bit (S-VGA) | 61 Hz 36.4 kHz / 60 Hz 36.3 kHz | 6377 / 5868 (-8 %) | 1499 / 1512 | 10309 / 13301 (+29 %) | 1649 / 3025 (+83 %) | 10418 / 14856 (+43 %) | 1737 / 3288 (+89 %) |

Modes in one list only: stock 1280x1024x16 (S-VGA); ours 160x60 (text), 264x50 (text),
264x60 (text), 320x200x16bit (S-VGA), 320x200x24bit (S-VGA).

### What the table shows

The four mode groups we tune for:

- Mode 13h: 32-bit writes 18 % below stock (33165 against 40255), 8- and 16-bit writes and
  every read equal (#467).
- Mode X (360x480x256): 16-bit writes 19 % below, 32-bit writes 20 % below, 8-bit writes and
  reads equal (#467).
- VESA 256 colours, 640x400 to 1024x768: 16-bit writes +11 % to +19 %, 32-bit writes +15 % to
  +38 %, 16- and 32-bit reads +59 % to +80 %. 1280x1024x256: 8-bit writes 19 % below, 16-bit
  writes 4 % below, 32-bit writes equal, reads +68 %. The stock ROM runs 1024x768 and 1280x1024
  interlaced (86 and 89 Hz, 33.1 and 45.4 kHz), ours at 60 Hz (46.2 and 61.6 kHz) (#466).
- VESA 15/16 bits: 16-bit writes +19 % to +44 %, 32-bit writes +29 % to +53 %, 16- and 32-bit
  reads +62 % to +81 %. 8-bit writes 26 % below in 1024x768x16bit, which the stock ROM runs
  interlaced (#466).

The other modes: 16- and 32-bit writes in 04h-06h, 0Dh-12h, 102h and 104h 15 % to 33 % below
(SRA bit 7, #467); reads equal. Text: 32-bit writes 12 % below in 40x25, 16-bit writes +18 % in
80x25 and 80x50, 132-column writes +19 % to +98 %, reads equal.

## Windows: WRENCH

WRENCH ([tools.md](tools.md), "WRENCH") times GDI and DirectDraw drawing under Windows 98 SE
through the display driver. Its score is the geometric mean of the median rates of its timed steps
in the four score modes (640x480x8, 800x600x8, 800x600x16, 1024x768x8), raw frames/s with no
baseline; higher is faster. The logs, with the rate of every step, are in
[bench/wrench](bench/wrench/), each with its board, ROM and run.

Runs of 21 December 2026, WRENCH 1.3.0 with no switches (GDI and DirectDraw, 3 passes), on the test
machine (AMD K6-2 400 MHz, VIA MVP3, Windows 98 SE, its S3 driver):

| Board | ROM | MCLK | Log | GDI | DirectDraw | ERRORS |
| --- | --- | --- | --- | --- | --- | --- |
| Hercules Terminator 64 (86C765, 2 MB EDO) | 1.0.8 | 50.11 MHz | `765_1` | 318.28 | 255.37 | 0 |
| STB Powergraph 64 (86C765, 1 MB EDO) | 1.0.11, `/D` | 50.11 MHz | `765_5` | - | 272.05 | 0 |
| STB Powergraph 64 | 1.0.13 | 50.11 MHz | `765_7` | 278.89 | 238.16 | 2 |
| STB Powergraph 64 | 1.0.13, CR66 = 88h | 50.11 MHz | `765_8` | 290.19 | 279.03 | 0 |
| STB Powergraph 64 | 1.0.13, CR66 = 88h | 50.11 MHz | `765_12` | 278.36 | 238.80 | 0 |
| STB Powergraph 64 | 1.0.13 | 50.11 MHz | `765_13` | 293.63 | 239.06 | 0 |
| ECS VI-941B (86C764-P, 2 MB fast page) | 1.0.13 | 51.90 MHz | `764_1` | 251.00 | 201.15 | 1 |
| ExpertColor DSP-3364P (86C764-X, 2 MB fast page) | 1.0.13 | 69.80 MHz | `764_2` | 291.81 | 237.76 | 0 |

- The STB's GDI runs on 1.0.11 locked the machine at the 800x600x16 ExtTextOut step and have no
  score (#532); 1.0.13 ended that. Its four 1.0.13 runs spread 278-294 GDI and 238-279
  DirectDraw. The step rates of `765_8` and `765_7` agree to 1 % at the median: the scores move
  with a few outliers, the vsync-bound DirectDraw COLORFILL steps and 800x600x16 SetPixel (#532).
  So between single runs a score difference of up to about 6 % GDI or 17 % DirectDraw is noise.
- ERRORS: the lost screen-to-screen copies of #539, one run in four on the STB and one in two on
  the Trio64 boards so far.
- Over the 207 timed steps both 764 runs share, the DSP-3364P is 7 % faster than the VI-941B at the
  median (GDI 5 %, DirectDraw 16 %) at a memory clock 34 % higher.
- The Hercules' own BIOS, by the dirty side's run of WRENCH 0.7.0 with a desktop of 800x600x8 (decision WR-2,
  [STOCK.txt](fact-base/s3/results/490-WRENCH/765-HERC-STOCK/STOCK.txt)): GDI 323.40, DirectDraw
  249.84. Our 1.0.8 on the same board, `765_1`: GDI 318.28 (2 % lower), DirectDraw 255.37 (2 %
  higher, desktop 800x600x16), within the noise.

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
  digits, up or down. The row figure is the CPU's command loop, not the engine (issue #493: the old
  `row, one run` line read about 182 us on every board at any MCLK), so it says nothing about
  CR58 bit 7. S3TESTS's `row, 128 KB in one` line replaces it.

## Benchmark

The benchmark the tables in this file are measured with, defined in issue
[#275](https://github.com/reinvga/vga/issues/275). Each version keeps the tests of the one
before it, so a run of a later version can be set against the numbers of an earlier one.

### Version 1

- VIDSPEED 4.0 (`VIDSPEED * +`): 8-, 16- and 32-bit CPU writes and reads to video memory in
  each mode the card and monitor offer. Every table above is a version 1 run.

### Version 2

- VIDSPEED 4.0, as in version 1.
- Three marks from [DOSBench 1.6](https://www.philscomputerlab.com/uploads/3/7/2/3/37231621/dosbench_v1.6.zip):
  - Doom, `timedemo demo3`, maximum detail (mode 13h);
  - Quake, `timedemo demo1` in video mode 12 (640x480), which needs VBE 2.0;
  - PC Player, 640x480 in 256 colours (VESA mode 101h), which needs VBE 1.2.
- Windows: a tool of our own that times DirectDraw and GDI drawing, for the speed under Windows
  that VIDSPEED does not measure ("What we tune for"). TBD.

## Appendix: VIDSPEED's text mode lines

VIDSPEED 4.0 (`VIDSPEED * +`) prints a mode's size in a form that is not its columns and rows,
and two text lines in our tables read "80x25 (text)". The order below was read from
`VIDSPEED.EXE` itself (VIDSPEED 4.0, Oct 06 1992, 30076 bytes, on the share in
`/srv/dosshare/vidspeed`), 18 December 2026:

- `+` runs the modes in the order of one table of 45 mode keys (`0`-`8` for the text modes,
  `A` and up for the graphics modes), skipping each mode the card or monitor lacks. The mode name
  and the bracketed type it prints (`(text)`, `(B&W text)`, `(CGA)` and so on) come from two
  tables indexed alike, so the order of the output is the order of these tables.
- The text keys, in order: `0` 40x25 color text, `1` 80x25 color text, `2` 80x25 B&W text,
  `3` EGA 80x43 / VGA 80x50 color text, `4` VESA 80x60, `5` VESA 132x25, `6` VESA 132x43,
  `7` VESA 132x50, `8` VESA 132x60. The routine that maps the current BIOS mode to a key gives `0`
  for modes 00h and 01h, `1` for 02h and 03h, and `3` instead when the BIOS row count
  (40:84h + 1) is above 25 in an 80-column mode.
- The size printed is two variables of VIDSPEED's mode-setting library plus 1 each, not the
  mode's column count. For the graphics modes they are the pixel width and height; in text they
  give 80 for 40x25, 80 for 80x25 and 160 for the 80- and 132-column modes from 80x50 on
  (twice the columns, so 264 for 132 columns).
- The 80x25 B&W line needs a monochrome adapter and is never in our runs.

So the text lines map to these modes:

| VIDSPEED line | Mode |
|---|---|
| 80x25 (text), the first | 40x25 colour text (BIOS mode 00h/01h) |
| 80x25 (text), second measurement | 80x25 colour text (BIOS mode 02h/03h) |
| 160x50 (text) | 80x50 colour text |
| 160x60 (text) | VESA 80x60 (108h) |
| 264x25, 264x43, 264x50, 264x60 (text) | VESA 132x25, 132x43, 132x50, 132x60 (109h-10Ch) |

The stock ROMs that list no 160x60, 264x50 or 264x60 line lack VESA modes 108h, 10Bh and 10Ch.
