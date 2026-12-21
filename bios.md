# The video bios

This is a PCI option ROM for S3 Trio64-family cards. 

[cleanroom.md](cleanroom.md) describes the
clean-room distribution: its contents and the emulator setup.

## Building
### Requirements

- NASM 3.02: `nasm/nasm-3.02/nasm` if present, else `nasm` from PATH; override with `NASM=/path/to/nasm`.
- Python 3.12 or later.
- Network access to GitHub for the first build after `make clean` (or `FONTZIP=`).

## Commands 

`make all` (or just `make`) builds:


## Key files, assembly

- The VBIOS is six files, `build/video/rein/86c764_m50.vbi`, `_m55` and `_m60` for the Trio64
  cards and `86c765_m50.vbi`, `_m55` and `_m60` for the Trio64V+ cards, built from the same source
  by `build.py --chip 764` and `--chip 765`; _m50, _m55 and _m60 are the memory clock POST loads,
  50.11, 54.89 and 59.96 MHz (`build.py --speed`, "Memory clock" below). Each chip has a profile,
  [src/rom/s3-trio64/764.inc](src/rom/s3-trio64/764.inc) and
  [src/rom/s3-trio64/765.inc](src/rom/s3-trio64/765.inc): the PCI IDs and the capabilities
  (`HAS_x`, 0 or 1) that choose the chip's code; build.py passes it to NASM as `PROFILE`, and
  [src/rom/chips.py](src/rom/chips.py) reads it for build.py and vesaparm.py. The 765 image adds
  VBE/DDC (`HAS_DDC`, [src/rom/vga/vbe/ddc.inc](src/rom/vga/vbe/ddc.inc)), the 764 image answers 4F15h as a
  board without DDC lines. The Trio64V+ rows of POST are in the 765 image alone, chosen at build
  time with no chip test and no CR6F read: 3C3h = 01h after the unlock (`HAS_3C3_WAKE`, POST-46),
  4 MB tried with EDO memory too (`HAS_4MB_EDO`, POST-48), CR36 bits 3-2 = 00b shown as "1-cycle
  EDO" (`HAS_EDO1`, POST-47) and the streams FIFO MM81EC written at POST (`HAS_STREAMS`, POST-49);
  its mode sets write CR54 = 30h, the display FIFO M in MCLKs (`HAS_FIFO_M_MCLK`, MODE-153).
  The two chips share PCI ID 5333:8811, so either image boots on the other chip; the emulator suite
  runs both mix-ups (`764_on_765`, `765_on_764`, [CI.md](CI.md)). A 764 image on a Trio64V+ card,
  the likelier one, lacks those rows: no DDC, no MM81EC write (the power-on value stays), the
  Trio64's FIFO M, no memory type in the sign-on (00b is reserved on the Trio64), and a 4 MB card
  is sized as 2 MB, since the image tries 4 MB on fast page memory only. Accepted (owner, 17 December
  2026; #450): flash the 765 image on a Trio64V+. Each is a 64 KB file: the 32 KB ROM image (assembled
  from [src/rom/vga/rom.asm](src/rom/vga/rom.asm) and the `.inc` files it includes, one topic each
  (the file map, the provenance statement and the citation legend are in its header), by
  [src/rom/build.py](src/rom/build.py), checksum patched) twice, at 0000h and 8000h (ROM-4 in
  [spec-a-post.md](fact-base/s3/cleanroom/spec-a-post.md)). The chip decodes a 64 KB ROM range and a
  board may map either half of the part, so one file
  serves every board. A system BIOS that scans the ROM window for 55h AAh may find the second copy and call
  its init as well. That's not common behaviour, but it is also supported; the init knows such a repeated call by the INT 10h vector (`init` in
  [src/rom/vga/rom.asm](src/rom/vga/rom.asm)). Both images run on the 86C764-P, the 86C764X and
  the Trio64V+ (86C765): they share the PCI IDs 5333:8811, and the sign-on names the chip by CR2F
  (POST-43, POST-44), but each image takes the POST rows of its own chip.
  Later chip-specific parts go into the image the same way: a capability in every profile, tested
  with `%if HAS_x` ([src/rom/CLAUDE.md](src/rom/CLAUDE.md), "Layers").

## Fonts

The ROM fonts (8x8, 8x14 and 8x16) are the VGA built-in fonts of Joseph (Yossi) Gil's EGA/VGA
screen font collection, FNTCOL16.ZIP version 1.6. They are not stored here: `make fonts` (run by
`make all`) downloads the copy of the archive in this repository's `ci_files` release
([FNTCOL16.ZIP](https://github.com/reinvga/vga/releases/download/ci_files/FNTCOL16.ZIP)); its public
origin is the x2ftp mirror
([fntcol16.zip](http://ftp.lanet.lv/ftp/mirror/x2ftp/msdos/programming/misc/fntcol16.zip)). It checks
`VGA-ROM.F08`, `VGA-ROM.F14`, `VGA-ROM.F16` and `COPYLEFT.TXT` against the SHA-256 hashes in the
allowlist entry
([allowlist.md](fact-base/common/cleanroom/allowlist.md), "Public sources cleared to cross") and writes them to `build/fonts/` (`src/rom/gilfonts.py`).
The download is kept in the download cache, `cache/FNTCOL16.ZIP` (ignored by git, left alone by
`make clean`): a copy there with the archive's pinned SHA-256 (`ZIP_SHA256` in gilfonts.py, the
`ci_files` release's `FNTCOL16.ZIP_SHA256.txt`) is used without a download.
`FONTZIP=path/to/fntcol16.zip` uses a local copy instead of the download, either one, as the files
are checked by their hashes, not by the archive's.

The collection has no 9-dot fonts, so `make fonts` also builds, by our own rules, the ROM's 8x16
font and the 9x14 and 9x16 alternate tables (`ROM8X16.BIN`, `ALT9X14.BIN`, `ALT9X16.BIN`), in IBM's
layout: the fonts for 8-dot character cells, the alternates with the wider forms for the 9-dot
text modes. Gil draws 18 characters (M T V W X Y Z m v w x 0 and six others) 8 columns wide in his
8x16 font and 7 in his 8x14 font. Those 18 are narrowed by one column in the ROM's 8x16 font, and
Gil's wide forms go into the 9x16 table; the 9x14 table holds his 8x14 glyphs widened by one
column (the rules are in `src/rom/gilfonts.py`). The narrowed 8x16 glyphs and the widened 9x14
glyphs are **our modification, not Gil's fonts**: his notice asks that modified versions of his
fonts not be passed off as his, so they are labelled as ours here, in `FONTS.TXT` and in the ROM
source. The 8x8 and 8x14 fonts and the 9x16 alternates are his glyphs, unmodified. Gil's notice
governs the use of the fonts and is kept whole with them.

## How to build 
`make all` builds the ROM as `make vbios` does. The image carries the S3 Trio64's PCI IDs,
5333:8811 (`86c764/765 [Trio32/64/64V+]` from the PCI ID database). 

Options: `VENDOR=0x.... DEVICE=0x....` write another card's PCI IDs into the image, and `PAD=32|64|128` sets the file size in KB, with the image in
every 32 KB block (one, two or four copies; `make clean` after changing `PAD`).

A ROM for one card: `make profile-rom PROFILE=<file> [MCLK=<MHz>] [OVERCLOCK=1] [HARDCODE_CR68=<bits>] [SRA7=on|off]`
builds `build/profile/rom/<file>.vbi` from the card's PROFILER profile (`build.py --board`, issue
#435): the chip from `chip` (764P and 764X take the 764 image, 765 the 765 image), the memory clock
from `MCLK=`, else the file's `build.mclk=` (MHz, the builder's own choice, a key PROFILER never
writes), else `mclk.khz`, which a profile taken with the card's own BIOS cannot give (its clock is
that BIOS's choice, not copied); above 60 MHz `OVERCLOCK=1` or `build.overclock=1`.

CR68 timing: `build.s3.trio64.hardcode_cr68=<bits>` in the profile (or `HARDCODE_CR68=<bits>`,
`build.py --hardcode-cr68 <bits>`), off by default, has POST write CR68 bits 3-0 = `<bits>`, four
binary digits: bit 3 the RAS precharge (0 = 3.5, 1 = 2.5 MCLKs), bit 2 the RAS low time (0 = 4.5,
1 = 3.5 MCLKs), bits 1-0 the CAS/OE stretch and WE delay (00b 6.5, 01b 5, 10b 3.5, 11b 0 ns), as the
T32/64 CR68 description and table 5-2 define them. The value is always written out: `0000` is the
slowest timing, and a bare `1` is refused. It is the per-board build input of POST-18 (decision
CR68-BOARD, 20 December 2026, the answer to Q-2026-12-17-2; issues #435, #505), for a board whose
strapping pins float, so the timing changes from boot to boot (the ECS VI-941B), or give a timing its
memory does not meet at the memory clock POST loads. The value is chosen from the DRAM's data sheet
at that clock (the RAS precharge, RAS low time and cycle time against tRP, tRAS and tRC); a value
from the dirty side for the board where there is one, else `0000` (owner, 21 December 2026). POST
writes it by read-modify-write before it loads the memory clock and sizes the memory; bits 7-4
(monitor information, memory data bus size) and CR37 keep the strapping, CR58 bit 7 stays 0, and no
mode set writes CR68 again (MODE-150). The command line's value replaces the profile's. The profile's
`s3.trio64.cr68` line is the strap as read and never turns it on. Without it the image is the
chip's image at that clock.

SRA bit 7: `SRA7=on` or `SRA7=off` (`build.py --sra7`, or `build.s3.trio64.sra7=on|off` in the
profile) sets SRA bit 7, 2-MCLK CPU writes, on or off in place of the build's default, on at every
memory clock (`SRA7_DEFAULT`, decision SRA7-ALL below). Off is for a card that shows graphical
glitches with a memory clock above 55 MHz ([getting-started.md](getting-started.md), "The 2-MCLK
writes"), or to measure the bit on the bench (issue #467); off departs from POST-20, and the release
images keep the default.
build.py says "not the default" on its MCLK line. `SRA7=` given as well replaces the profile's key.
`--chip` or `--speed` with `--board` is an error. The guide, with the STB Powergraph 64 and the ECS
VI-941B as examples, is [getting-started.md](getting-started.md), "A ROM for your card".

Bench boards: `make bench-roms` builds `build/bench/rom/<board>.vbi` from each test card's profile,
`bench/boards/<board>.prf` (8.3 names; PROFILER's `key=value` format, [tools.md](tools.md)
"PROFILER"). Every profile has the board's `s3.trio64.cr68` as read (profile format 3); only the ECS VI-941B's
has `build.s3.trio64.hardcode_cr68=0000`, the slowest CR68 timing (its straps float; the dirty side gave
no value for it, and 0000 meets its TC514256AJ-70's tRP, tRAS and tRC at its 51.90 MHz and at 59.96 MHz). Each profile's
`build.mclk` is the clock its board runs: the owner's choice of 17 December 2026, each board's own
BIOS clock from issue #422 (decision MCLK-RANGE: any clock of the data book range is ours to choose
per board). The 775 profiles hold their clocks for when a Trio64V2/DX image exists; `make
bench-roms` skips them until then.

| Board | Chip, memory | MCLK | Why |
| --- | --- | --- | --- |
| ECS VI-940 | 86C764-P, 1 MB fast page | 55.48 MHz, `build.s3.trio64.mclk_skip=allow` | its own BIOS's clock. It lies in the 55-57 MHz range every other build refuses (POST-23, decision MCLK-SKIP); allowing it for this bench profile is a project decision (owner, 17 December 2026), for our bench tests only, never in a release image. POST still leaves SR15 bit 7 = 0 there, which the data book asks to be set with SRA bit 7 when linear addressing is used (T64-MEM-4). The 1 MB VI-940 streaked in video playback at 54.89 MHz before (#254, #284, #305) |
| ECS VI-941B | 86C764-P, 2 MB fast page | 51.90 MHz, `build.s3.trio64.hardcode_cr68=0000` | owner, 20 December 2026: its own BIOS's 59.96 MHz is an overclock its 70 ns TC514256AJ-70 parts are not fit for. Its streaks in video playback at 59.96 MHz came from that overclock (owner, 21 December 2026) |
| ExpertColor DSP-3364P | 86C764X, 2 MB fast page | 69.80 MHz, `build.overclock=1` | its own BIOS's clock, the board overclock of T64-MEM-7; `S3MCLK /T /A 0` passed every step up to 74.84 MHz |
| STB Powergraph 64 | 86C765, 1 MB 1-cycle EDO | 50.11 MHz | a 1 MB board; streaked at 54.89 MHz (#378) |
| Hercules Terminator 64 | 86C765, 2 MB 1-cycle EDO | 50.11 MHz | its own BIOS's clock |
| Gainward GW503A | 86C775, 2 MB 1-cycle EDO | 50.11 MHz | its own BIOS's clock (no image yet) |
| ST775C rev C | 86C775, 1 MB 1-cycle EDO | 59.96 MHz | its own BIOS's clock (no image yet) |

Memory clock: `make` builds each chip's image at three memory clocks, named by the clock rounded to
whole MHz (owner, 15 December 2026; [src/rom/build.py](src/rom/build.py) `MCLK_SPEEDS`, `--speed`):
_m50 is 50.11 MHz (SR10/SR11 = 41h/28h, `MCLK_DEFAULT`, POST-23's default input of 50 MHz on every chip,
decision MCLK-50, the answer to Q-2026-12-13-2), _m55 is 54.89 MHz (41h/2Ch), the highest below
the 55-57 MHz the build refuses, and _m60 is 59.96 MHz (42h/41h), the highest PLL setting below the
data book's 60 MHz (MEM-1). POST sets SRA bit 7 (2-MCLK CPU writes) at every clock, so at
57 MHz and above too (project decision SRA7-ALL, owner, 18 December 2026, which POST-20 and POST-36c
of spec A now make the rule: bit 7 = 1 at every MCLK): up to ROM 1.0.4 it left the bit 0 there, and the ECS VI-941B
at 59.96 MHz showed cyan and magenta pixel errors under Windows 98 SE that setting the bit after POST
cured (issue #463); on the DSP-3364P at 69.8 MHz the bit brings 13h and Mode X writes above its own
BIOS (issue #467, [performance.md](performance.md)). A 1 MB card takes _m50, a 2 MB
card _m55; _m60 is for memory and boards that take it. Video playback streaks are resolved on
every test card (owner, 21 December 2026); the VI-941B's at 59.96 MHz came from that clock
overclocking its 70 ns memory. Each
DRAM's data sheet sets the limit: two MCLKs a page mode cycle (T32/64 7.4) against its tPC. make
check and CI test the _m55 images. `build.py --mclk` builds any clock of 50 to 60 MHz but
not 55 to 57. Above the data book's 60 MHz is an overclock: `--mclk` up to 70 MHz (the ExpertColor
DSP-3364P's own clock, T64-MEM-7) builds only with `--overclock` (POST-22, decision MCLK-RANGE). It takes the PLL setting nearest to it (spec A POST-23), so `--mclk 60` gives 59.96 MHz
(42h/41h). 50.11 MHz was the default of every image
before 2 December 2026. From then the default was 54.9 MHz, 54.89 MHz (41h/2Ch, owner decision
MCLK-55), up to ROM 0.9.20 in the 765 image and 0.9.22 in the 764 image. The 765 image went back to 50 MHz by the owner's decision of 13 December 2026 (issue
#378): at 54.89 MHz the 1 MB STB Powergraph 64 showed thin black lines moving in windowed video under
Windows 98 SE at 1024x768x8, with every display FIFO M from 1 to 63. The 764 image followed in 0.9.23
for the same reason (owner, 13 December 2026): at 54.89 MHz the 1 MB VI-940 streaked in video playback
at MODE-137's display FIFO bound (#254, #284, #305). Those runs are the evidence of decision MCLK-50
(15 December 2026), which made 50 MHz POST-23's default input on every chip. The sign-on shows the memory clock POST loaded.
The build refuses 55 to 57 MHz and never picks a setting there (POST-23, owner decision MCLK-SKIP): in
that range the data book asks for SR15 bit 7 with SRA bit 7 when linear addressing is used
(T64-MEM-4, VP-MEM-2), and the Windows display driver uses linear addressing. 

The display FIFO M of the VESA modes follows this clock (spec B MODE-137): the build writes [src/rom/s3-trio64/vbe/vesaregs.inc](src/rom/s3-trio64/vbe/vesaregs.inc)
for its `MCLK`. The 86c764 images write the Trio64's M, the 8-byte cycles other processes get,
less one (T32/64 CR54, 7.4), at MODE-137's bound in every packed and direct colour mode, with every memory size. Up to ROM 0.9.22,
at 54.89 MHz, 111h took M = 4 and 114h M = 2 with 1 MB, below the bound, as a project decision (issue
#366): on the 1 MB VI-940 both modes streaked under Windows 98 at the bound, 114h during video playback
(#254, #284) and 111h at M = 6 and 5 (#305). From 0.9.23 the default MCLK is 50.11 MHz and both modes
take the bound with 1 MB, 6 and 3 (owner, 13 December 2026). The 86c765 images write one value in every mode, VGA and VESA,
whatever the memory and the MCLK: CR54 = 30h (spec B MODE-153, decision VP-FIFO-2; issue #364). db018
CR54 and section 7.5 make bits 2 and 7-3 one 6-bit count of MCLKs (bit 2 the high bit), for the LPB
mode, the only mode db018 describes and the strapping of both our V+ boards, so 30h is M = 6 MCLKs.
On the V+ the streams FIFO thresholds in MM81EC, not M, keep the display from running dry (V+ 7.5),
and POST writes MM81EC = 00003000h, its power-on value (below, "Registers left"). Both V+ boards
read CR54 = 30h after POST and in 101h with their own BIOSes. From ROM 0.9.10 to 0.9.17 the image
wrote the Trio64's bound converted to MCLKs, up to 63 (issue #293), which the dirty side's findings
flagged. The image does not read CR6F to tell the compatible mode (on the STB a CR6F read sets CR38
and CR39, #267); a Trio64V+ strapped for the compatible mode takes an 86c764 image
([getting-started.md](getting-started.md)). N (CR60) stays FFh on both. The derivation is in the
header of [src/rom/vesaparm.py](src/rom/vesaparm.py); S3TESTS checks every packed and direct colour
mode, against the bound on the Trio64 and against 30h on the Trio64V+ (groups `764` and `765`,
[tools.md](tools.md)). The data book limit is 60 MHz:
above it is an overclock of the board (POST-22), and S3TESTS reports it as WARN 02 on its two MCLK
lines, INFO with `board max 70000` on the 86C764X up to 70 MHz (T64-MEM-7).
A change of `MCLK` builds the ROM again (`build/mclk.txt`); `make return-export` needs the same `MCLK`.

`make vbios-test` builds the ROM and runs the rom_test tests on it in the emulator, with the Trio64
model and then with the Trio64V+ model (needs `pip install .`, see
[cleanroom.md](cleanroom.md)). `make clean` empties `build/`.

## VESA modes

The ROM lists every VBE 1.2 mode ([standards/vesa/vbe12.txt](standards/vesa/vbe12.txt), section
4) that the Trio64 can show at a VESA DMT timing (DMT 1.0 rev. 13, public copy
[glenwing.github.io/docs/VESA-DMT-1.13.pdf](https://glenwing.github.io/docs/VESA-DMT-1.13.pdf)) or at the IBM VGA timing, within
the data book's clock limits (T32/64 table 8-1, chip rule CLK-1). The registers of each are derived
by [src/rom/vesaparm.py](src/rom/vesaparm.py) with the formulas of spec B (MODE-104 to MODE-136)
and written to [src/rom/vga/vbe/vesamodes.inc](src/rom/vga/vbe/vesamodes.inc) (the rows, the
ModeInfoBlocks, the parameter table entries) and
[src/rom/s3-trio64/vbe/vesaregs.inc](src/rom/s3-trio64/vbe/vesaregs.inc) (the S3 registers of each
mode); `make check` fails when they and the generator differ. The four DMT timings it uses (`DMT_*`: pixel clock, porches, sync, polarities) and the
emulator tests' own copy (`VBE12_MODES`) are checked against [src/emu/dmt113.py](src/emu/dmt113.py),
the values of DMT 1.13 pages 21, 26, 33 and 53 typed in with the borders apart, by the test
`rom.image.dmt_timings`.
The mode list that 4F00h points to (VideoModePtr) ends in FFFFh twice (spec C VBE-132, issue #367):
the Windows 98 SE S3 Trio32/64 display driver copies 200 bytes from VideoModePtr, whatever the
list's length, and takes the words between the first and the second FFFFh as its list of modes, so
with one FFFFh it read words of the mode table as mode numbers. A program that stops at the first
FFFFh sees no change. Checked by `rom.image.driver_reads`.

| Mode | Picture | Colours | Timing | Memory | AH=00h |
| --- | --- | --- | --- | --- | --- |
| 100h | 640x400 | 256 | IBM 400 lines, 70 Hz | 1 MB | 41h |
| 101h | 640x480 | 256 | DMT 60 Hz | 1 MB | 40h, 49h |
| 102h | 800x600 | 16, planar | DMT 60 Hz | 1 MB | 6Ah |
| 103h | 800x600 | 256 | DMT 60 Hz | 1 MB | 4Bh |
| 104h | 1024x768 | 16, planar | DMT 60 Hz | 1 MB | 43h |
| 105h | 1024x768 | 256 | DMT 60 Hz | 1 MB | 44h |
| 107h | 1280x1024 | 256, clock doubled | DMT 60 Hz | 2 MB | 45h |
| 108h | 80x60 text | 16 | DMT 640x480, 60 Hz | 1 MB | 46h |
| 109h | 132x25 text, 8x16 | 16 | 132-column line, 400 lines, 70.7 Hz | 1 MB | 47h |
| 10Ah | 132x43 text, 8x8 | 16 | 132-column line, 350 lines, 70.7 Hz | 1 MB | 48h |
| 10Bh | 132x50 text, 8x8 | 16 | 132-column line, 400 lines, 70.7 Hz | 1 MB | 56h |
| 10Ch | 132x60 text, 8x8 | 16 | 132-column line, 480 lines, 60.5 Hz | 1 MB | 4Ah |
| 10Dh-10Fh | 320x200 | 32K, 64K, 16.8M | IBM 400 lines, double-scanned | 1 MB | 42h, 4Ch, 4Dh |
| 110h, 111h | 640x480 | 32K, 64K | DMT 60 Hz | 1 MB | 4Eh, 4Fh |
| 112h | 640x480 | 16.8M | DMT 60 Hz | 2 MB | 50h |
| 113h, 114h | 800x600 | 32K, 64K | DMT 60 Hz | 1 MB | 51h, 52h |
| 115h | 800x600 | 16.8M | DMT 60 Hz | 2 MB | 53h |
| 116h, 117h | 1024x768 | 32K, 64K | DMT 60 Hz | 2 MB | 54h, 55h |

The AH=00h numbers are this ROM's own (VBE12 3), but for 40h (101h, spec C VBE-45), 6Ah (102h,
VBE12 4) and the S3 numbers 49h and 4Bh, which Pinball Illusions' S3 driver sets 640x480 and
800x600 in 256 colours with (S3M-2, issue #280). 49h is a second number of 101h: it sets 101h as
40h does and leaves 40h in 0040:0049h, so AH=0Fh returns 40h (S3M-5). 4F02h with BH = 00h takes
these numbers as AH=00h does, with the memory check (S3M-3, S3M-4). 4F01h and 4F02h take the S3
numbers 0201h and 0203h (8201h, 8203h keep memory) as 0101h and 0103h (S3M-7, for the Windows 98
S3 driver, which asks for 8201h before 8101h); 4F03h then returns 0101h or 0103h, as S3M-7 asks
since its amendment by decision S3-2XX-2 (the answer to Q-2026-12-05-1, issue #369): no register or
BIOS data tells the two sets apart, and MODE-150 keeps the BIOS flag registers out of a mode set.
S3TESTS checks it on its lines `4F02 0201h` and `4F02 0203h` ([tools.md](tools.md)), the emulator
in `bios.vbe.s3_mode_numbers`.

Not listed: 106h (1280x1024x16 needs 108 MHz, and a planar mode runs in colour mode 0, 80 MHz at
most), 118h (65 MHz, above the 50 MHz of 32 bits a pixel) and 119h-11Bh (108 MHz, above 80 MHz in
15/16 bits a pixel and 50 MHz in 32; 11Bh would also need more than 4 MB). The data book's own
resolution table (T32/64 1.6) has 1024x768x32 and 1280x1024x16 only interlaced. A mode that needs
2 MB is listed on a 1 MB card too, with ModeAttributes D0 = 0, and 4F02h refuses it.

A VESA mode's pixel clock goes into SR12/SR13 before MISC selects it (clock select 11b), and the
SR15 bit 5 pulse then loads it (MODE-121). With SR15 bit 1 = 1 the MISC write loads SR12/SR13 by
itself, so they hold the mode's values by then, whatever a program left there. Written after
MISC, as before ROM 0.9.13, the PLL ran for a moment on the old values, 00h/00h after POST; on the
Hercules Terminator 64 that stopped the PLL (no sync until the next POST) whenever the mode set
ran slowly, single-stepped by `VGALOG /T` in DOS or under Windows 98 (issue #320). POST also puts
a valid clock there (the POST table below). Checked by the emulator test `dclk_load`.

Every mode set starts with the graphics engine's mode register 4AE8h: 0001h in the packed and
direct colour modes, 0000h in the others (MODE-132, MODE-146). On the Trio64V+ (the 86c765 images,
`HAS_CR66_ENH`) a VGA mode set clears CR66 bit 0 (EN ENH) right after it, by read-modify-write, the
other CR66 bits kept (MODE-163, VP-REG-1). The V+ data book calls that bit a duplicate of 4AE8h
bit 0, but on the Hercules Terminator 64 the two did not act as one bit: a CR66 bit 0 = 1 written on
the Windows 98 desktop kept acting after a mode set that wrote 4AE8h = 0000h, and the VGA mode
Windows set for its shut-down screen had wrong colours (issue #500). The packed modes leave CR66 as
found (open question MQ-20, issue #501). MODE-150 lists CR66 among the registers no mode set
writes; MODE-163 is the later, narrower rule (question Q-2026-12-21-1). The Trio64 images write no
CR66 in a mode set: there bits 5-0 are reserved (T32/64 CR66). Checked by the emulator test
`bios.mode.cr66_enh_off`.

The 132-column text modes 109h-10Ch run at a pixel clock of 39.375 MHz, below the 40 MHz above
which the data book wants CR31 bit 6 and CR3A bit 5 (high speed text font fetch and writing), so
both stay 0 (spec C open question 18, Q-2026-11-24-5; issue #232; at a pixel clock above 40 MHz
the DSP-3364P locked up with CR31 bit 6 on and garbled the text with it off, issue #98). 10Bh and 10Ch were never
measured on a card by the dirty side (the data book's feature list names 132x43); they share the
line of 109h and 10Ah and are listed as a project choice, for FreeDOS MODE (FD-14).

Choices the specification settled, or left to the project, through the questions to the dirty side
([return/dirty-side-questions.md](return/dirty-side-questions.md),
[return/question-notes.md](return/question-notes.md)):

- The 16-bit modes count the horizontal registers in units of 4 pixels (8 bytes), the rule of
  VALIDATE's refresh prediction, which matched the card for 110h-117h: MODE-109 (all modes) in
  [spec-b-modeset.md](fact-base/s3/cleanroom/spec-b-modeset.md).
- CR5D bits 3 and 5 stay 0, so a horizontal blank is at most 64 and a sync at most 32 character
  clocks (MODE-113, all modes): 113h and 114h get a sync of 32, 116h and 117h a blank of 64 and a
  sync of 32 (issue #90).
- No public timing has 132 columns: 109h-10Ch use our own line (spec C open question 1,
  Q-2026-11-24-3: the measured 70.53 Hz at 449 lines with a pixel clock of 40 MHz or below): 1056
  of 1240 pixels, front porch 24, sync 96, back porch 64, at 39.375 MHz (31.75 kHz, 70.72 Hz),
  with the IBM 400- and 350-line or the DMT 480-line vertical timing ([src/rom/vesaparm.py](src/rom/vesaparm.py)).
- 106h is left out for its clock: MODE-102 (all modes).
- BitsPerPixel is 15 in the 1:5:5:5 modes (VBE 1.2's "bits that define the color", as VALIDATE
  checks it) and 32 in the 8:8:8 modes, whose pixels take four bytes (VBE 2.0's definition; 24
  would describe 3-byte pixels, which the Trio64 does not have).
- The BIOS text and pixel calls (AH=06h/07h, 08h, 09h/0Ah, 0Ch/0Dh, 0Eh, 13h) draw in every VESA
  mode but 104h (ModeAttributes D2 = 1; no output in 104h is a project decision, issue #75): the text modes, 102h (VESA's mode 6Ah),
  the 256-colour modes 100h, 101h, 103h, 105h and 107h and the direct colour modes 10Dh-117h
  (issues #74 and #77, [src/rom/vga/gfx/vesa.inc](src/rom/vga/gfx/vesa.inc)). VBE 1.2 asks a BIOS that
  reports D2 = 1 for all of them (VBE-31, Q-2026-11-25-6). In the 256-colour and direct colour
  modes they work as in mode 13h: one page, the colour BL a DAC entry with no XOR (the pixel itself
  at 8 bits a pixel, packed to the mode's pixel in a direct colour mode: 07h light grey, 0Fh white),
  AH=09h/0Ah on background BH, AH=0Eh and 13h on pixel 0 (black), AH=08h a pixel set when not 0, AH=0Dh in a
  direct colour mode the first DAC entry of that colour, AH=06h/07h the new lines in colour BH, and
  AH=05h leaves the display start (4F07h) alone. The CPU draws through the bank window; a scroll
  moves the lines with the graphics engine at 1 byte a pixel (one BitBLT where a scan line is one
  engine line, else one a line and piece) and fills the new lines with the CPU.

In 102h, 4F06h accepts a logical line up to 864 pixels wide. The BIOS draws text and
pixels through one 64 KB window per plane. A pitch of 108 bytes takes 64800 bytes for
600 lines. A request for 865 pixels rounds up to 110 bytes per line, so the BIOS returns
AX = 014Fh and leaves the previous pitch in place. This limit applies only to 102h
([issue #498](https://github.com/reinvga/vga/issues/498), emulator test `bios.vbe.planar_output`).

4F07h counts the display start in 4-byte units in the packed and direct colour modes, with 1 MB
and 2 MB alike (VBE-64). The data book points that way: CR69 makes the start 20 bits, "allowing
addressing of up to 4 MBytes" (T32/64 CR69). It says nothing per memory size, so spec B open
question MQ-10 asked whether a 2 MB card's 64-bit bus counts in 8-byte units. Checked on the cards
on 21 December 2026 with ROM 1.0.13 ([issue #511](https://github.com/reinvga/vga/issues/511)):
`VBESHOW 101 /O CR0C=4B` (start 4B00h) moved the picture up 120 lines, a quarter of the screen,
with the bottom quarter black. 8-byte units would have moved it 240 lines. Seen on the VI-940
(Trio64, 1 MB, `764p_041`), the VI-941B (Trio64, 2 MB, `764p_043`), the DSP-3364P (Trio64, 2 MB,
`764x_014`) and the STB (Trio64V+, 1 MB, `765_042`). A 2 MB Trio64V+ (the Hercules) is not yet
checked.

Every mode is checked in the emulator (`bios.vbe.modes` in [src/emu/tests_bios_vbe.py](src/emu/tests_bios_vbe.py), with
1, 2 and 4 MB, and VALIDATE's line per mode), and on the test cards by VALIDATE, S3TESTS and
`VBESHOW /R` in RUNTESTS.BAT ([tools.md](tools.md)).

### VBE/PM (4F10h)

VBE/PM 1.0 ([standards/vesa/VBEPM10.pdf](standards/vesa/VBEPM10.pdf), section 3.2), by spec C VBE-92 and
VBE-133 to VBE-136 (decisions VBE-PM, PM-STATES, PM-LASTS, PM-SYNC; until 12 December 2026 VBE-92 refused it), in [src/rom/vga/vbe/pm.inc](src/rom/vga/vbe/pm.inc). The aim is a safe
answer to a power manager, so that no call leaves a screen only a reset brings back:

- BL=00h reports VBE/PM 1.0 (BL = 10h) and standby, suspend and off (BH = 07h). Reduced On is for
  flat panels and is not offered.
- BL=01h sets the state in BH through SR0D bits 7-4 (T32/64 10.2 and SR0D; V+ SRD; the V2 book
  keeps those bits): standby holds HSYNC, suspend VSYNC, off both (the DPMS sync table,
  [standards/vesa/DPMS monitor specification.html](<standards/vesa/DPMS monitor specification.html>)). A stopped sync is held at 0 whatever MISC bits 7-6
  hold (VBE-133, decision PM-SYNC). On (00h) runs both again. Any
  other BH, and BL 03h-FFh, fail with AX = 014Fh and change nothing (VBE-136). SR0D bits 3-0 (the feature
  connector, the LPB) are kept, and so are the S3 keys and the index registers.
- BL=02h reads the state back from SR0D (VBE-134), so a state a program wrote there itself reads back too.
- The state lasts until 4F10h BL=01h sets another, a 4F04h restore puts back the SR0D it saved, or
  POST (spec C VBE-135, decision PM-LASTS): no mode set writes SR0D (spec B MODE-150), and neither do
  AH=12h BL=36h, AH=11h or AX=1C02h. A program that wants the picture back after a mode set calls
  4F10h BL=01h with BH = 00h. In ROM 0.9.16 and 0.9.17 every mode set (AH=00h and 4F02h) cleared SR0D
  bits 7-4 instead, which the dirty side's findings flagged (issue #365). For the same rule no mode
  set writes SRA either: POST sets its bit 7, the 2-MCLK CPU writes ([src/rom/s3-trio64/post/s3state.inc](src/rom/s3-trio64/post/s3state.inc)), and a
  value a display driver leaves there stays.

CX (the controller number) and ES:DI are not read: any CX gives the result of CX = 0 (VBE-136). Tests: `bios.vbe.pm` in the emulator ([src/emu/tests_bios_vbe.py](src/emu/tests_bios_vbe.py)); on the
cards VALIDATE '4F10 power management (DPMS)' and S3TESTS '4F10 DPMS sync control (SR0D)', which
stop the syncs for a moment (the monitor may show its power-saving message).


### VBE/DDC (4F15h)

In the 86c765 images, on a Trio64V+, 4F15h reads the monitor's EDID over DDC2B (issue #136, spec C VBE-100 to VBE-115 and
VBE-131): BL=00h answers BX = 0102h (DDC2, one second a block) when a device acknowledges A0h, and
BL=01h reads block 0 into ES:DI, three tries, AX = 004Fh when the 128 bytes sum to 00h. Without a
monitor, on the Trio64 (none of our 764 boards wires the DDC lines, VBE-119), and always in the
86c764 images, the answers are
those of a board without DDC lines (VBE-84): BL=00h BX = 0000h, BL=01h AX = 014Fh. The code is
[src/rom/vga/vbe/ddc.inc](src/rom/vga/vbe/ddc.inc); why each choice was made is in its header:

- The lines are the V+ serial port register MMFF20, reached through the CR53 MMIO window at
  A000:FF20h: both of our V+ boards strap CR6F = 1Eh, so the register has no I/O port there. The
  window and the CR39 key are opened and closed inside each single access, with interrupts off for
  that access only.
- 4F15h is the one ROM function that enables interrupts: with the caller's IF set they are on
  between the accesses, so the BIOS clock and serial input keep running (owner decision M7-DDC).
- Every bus wait is at least 12 counts of PIT channel 0 (5 us or more), so the clock stays under
  100 kHz on any CPU. A clock held low ends the transfer after 2 ms or more; a data line held low
  gets up to nine clock pulses before the START.
- The feature connector is off for the transfer (SR0D bits 1-0 = 0, VBE-131), and SR0D comes back
  as found: 11b after POST since 1.0.12 (#504), and with it on the DDC clock pin may not follow MMFF20
  (VP-DDC-2), so a program that drives MMFF20 itself clears the bits first, as DDCREAD's passes 2 to 5 do. CR5C and SR1C are not touched: DDCREAD read the EDID on both V+ boards with CR5C at
  every value (issue #208), and the boards need no switch setting (spec C VBE-114, decision DDC-BOARD-1).
- CR6F is not read: on both V+ boards a CR6F read leaves CR38 = CR39 = 10h until the next POST
  (issue #267). So 4F15h takes any Trio64V+ as being in LPB mode (spec C VBE-110 and VBE-113,
  decisions DDC-LPB-1 and LOCK-READ).

The emulator test `bios.vbe.ddc` ([src/emu/tests_bios_vbe.py](src/emu/tests_bios_vbe.py)) reads the EDID of a model monitor and checks the
registers left as found, the interrupt flag at each access and SR0D during the transfer. The bus
times are not judged there: the model's port accesses take longer than a clock phase.

On the card (issue #310, 7 December 2026): with ROM 0.9.12 on the STB Powergraph 64 and the Dell
2001FP, Windows 98 names the monitor "Dell 2001FP" from its EDID, where it showed only a generic
Plug and Play monitor before. VGALOG shows Windows calling 4F15h at start-up, after its logo and
before the display driver's first 4F02h: BL=00h returns AX = 004Fh BX = 0102h, and BL=01h returns
AX = 004Fh.

### Image

- A 32 KB PCI option ROM, stored twice in a 64 KB file, so a board may map either half of its
  EEPROM. The VGA cards themselves have a 64KB EEPROM or EPROM from the factory, so this size fits them well.
- The first 320 bytes hold no text but the PCI data structure's "PCIR" and the IBM mark "IBM" at 1Eh
  (spec A ROM-14; the mark allowed by ROM-9 and ROM-10, decision ROM-IBM, and read as outside ROM-14,
  IBM being no maker of these boards: owner, 17 December 2026, #415): the Windows
  98 SE S3 display driver searches them for board makers' names when Windows starts and sets the
  card up for that maker's boards on a match. Checked by `rom.image.driver_reads` (issue #367).

## Power-on (POST)

| Step | What it does |
| --- | --- |
| Power-up pause | Waits at least 2 ms before the first access to the chip |
| Wake, unlock, identify | Wakes the chip through 3C3h, unlocks the S3 registers and identifies the chip by CR2D-CR2F |
| Pixel clock PLL | Restarts the PLL: off for at least 10 ms, on, then 10 ms to settle (#182). Puts a valid pixel clock in SR12/SR13 (61h/28h, 25.057 MHz), not loaded: the chip leaves 00h/00h there, and a MISC write with clock select 11b loads them (#320) |
| Memory clock | Loads the build's `MCLK`, after any running graphics engine command has finished |
| DRAM initialisation | Before the memory test the DRAM gets eight CAS-before-RAS refresh cycles, the cycle every DRAM sheet of the test cards accepts (POST-41, decision A-1). The chip makes them during horizontal blanking, so POST loads mode 03h's timing (three refresh cycles a line, CR3A bit 2 = 0) and waits for three complete blanking periods on 3DAh bit 0, at most 65536 reads a phase. Up to 0.9.24 POST did eight reads 8 KB apart instead, which only the Vitelic sheets accept (#388). Checked by `rom.post.dram_init` |
| Memory size | Finds 1, 2 or 4 MB, within each chip's data book limits. Memory-mapped I/O is turned off first (CR53 = 00h, 4AE8h = 0000h): a warm boot after the Windows 98 S3 driver finds CR53 = 10h, and with it A0000h-A7FFFh reaches the graphics engine, not video memory, so a 2 MB card was sized as 1 MB (#330). The old bank fields (CR35 bits 3-0, CR51 bits 3-2) are cleared too: while CR6A is 0 the chip takes the page from them, and a bank a program left there before a warm boot made a 2 MB card read as 1 MB and a 4 MB card as 2 MB (#355). When no size holds, also when less than 1 MB does, the 1 MB code stays and the ROM stays installed and reports nothing: the same sign-on, TotalMemory and mode sets as on a 1 MB card, no beep (POST-62, decision A-5c; A-5b). The emulator checks it with a memory that keeps nothing or 512 KB (`rom.post.memsize_none`, #369) |
| Graphics engine | Resets the engine, writes the registers of a fill (BEE8h index D and E at 000h among them), then issues one rectangle fill with draw off (9AE8h = 40A1h, 1x1 at 0,0), which writes no pixel, and waits until the engine is idle. Every engine wait (POST, the mode set clear, the VESA scroll, the CR40 close) ends on 9AE8h bits 10-9 = 10b, idle with every FIFO slot empty, not on bit 9 alone: a command written but not yet started reads bits 10-9 = 00b (POST-64, ENG-5; #499, emulator `chip.engine_queued_wait`). On the Trio64V+ family BEE8h index D and E take a written value only with a command issued after the write (POST-63, ENG-6). Without the command the Windows 98 S3 display driver's fills and blits did not land on the Hercules Terminator 64 on most boots: that driver sets its modes without the clear (4F02h BX bit 15 = 1), so no mode set issues a command for it (#342, #503). The Trio64 images issue it too. The emulator checks it with `chip.engine_two_step` |
| Sign-on | Three lines: the chip maker, the chip and the version; the chip, its revision, the memory size and type, the memory clock and the DRAM timing the board's strapping set (CR68 bits 3-0: RAS precharge and low time in MCLKs, the CAS stretch; POST never writes it, so a board whose straps float, such as the ECS VI-941B, shows it on every boot; its bench image, `make bench-roms`, writes bits 3-2 = 00b before the memory clock); the build (version and commit). Held on screen for about 4 s (73 timer periods), so it can be read also on an LCD that needs a second or two to show the picture after power-on (owner, 13 December 2026; 1.92 s before) |
| Mode 03h | Sets 80x25 text. Every init call, a warm reset too, runs the whole POST |
| Registers left | The S3 registers locked again; on the Trio64V+ its extra registers set up as well. POST on the Trio64V+ (the 86c765 images) writes the streams FIFO register MM81EC = 00003000h, its power-on value: all 24 slots to the primary stream, threshold 12, so that a warm boot does not keep an allocation a display driver left (POST-49; spec A open question 16). That is one 32-bit write at A000:81ECh through the Trio64-type MMIO window (CR53 = 10h), with CR40 bit 0 = 1, then CR53 = 00h and CR40 bit 0 = 0 (`post_streams`, [src/rom/s3-trio64/post/s3state.inc](src/rom/s3-trio64/post/s3state.inc)); the register is never read (a dword read there stopped both V+ boards). No mode set writes it, as POST-49 and MODE-153 have it since decision VP-FIFO-5 (15 December 2026, the answer to Q-2026-12-12-2; MODE-162 likewise): ROM 0.9.18 wrote it in every mode set, as MODE-153 then asked (#364, decision VP-FIFO-4), and on the STB Powergraph 64 (1 MB) Windows 98 then locked hard at the login, with the write first in the mode set and with it after CR67, CR54 and CR60 alike; with the write at POST only it logged in (test images on the card, 13 December 2026; issue #372). The Hercules and the VI-940 never locked. That is the evidence of VP-FIFO-5; the Trio64V+ BIOSes of the MODE-153 evidence also write it at POST only. None of MM81EC bits 15-18 is set: the power-on value stays (decision MM81EC-OBS). On a chip that is not a Trio64V+ (`ext_chip_match`, the IDs of the image's profile) the image writes nothing there. The other Streams Processor registers (MM8180-MM81FC) and the LPB (MMFF00) are not written, by POST or by a mode set (POST-49, MODE-162): after a power-on they hold the chip's own values, several of them undefined, and after a warm boot what the last program left (on the STB a reset puts back those that have a power-on value, V+ 21, and keeps the others). Issue #314, after the windowed video crop on the STB Powergraph 64 (#313); question Q-2026-12-06-1, answered by MODE-153 and MODE-162. Checked: S3TESTS group `765` (MM81EC 3000h, and no register with a power-on value changed by AH=00h 03h, 12h, 13h or 4F02h 101h, 8111h, 8114h; the undefined ones, which drift by themselves on the STB, on an INFO line, #325; MMFF00 bit 0 = 0, the LPB off, #424) and the emulator test `chip.streams_kept`. Last, on a Trio64V+ the 86c765 images leave the LPB feature connector on, SRD bits 1-0 = 11b (`post_fc_lpb`, the same file), as the boards' own BIOSes do: five of the project's eight V+ BIOS images leave 11b after POST and in every mode, three 10b (spec A open question 21). POST-36e allows it on the Trio64V+ in LPB mode (decision SRD-LPB, 20 December 2026); the owner chose it over SRD = 00h on 21 December 2026 (#504). With bit 1 = 1 the 32-bit pixel bus of the Trio64-compatible connector does not apply (V+ 12.5), so 2 MB keeps its 64-bit bus. No mode set writes SRD (MODE-150), 4F10h keeps bits 3-0, and 4F15h clears bits 1-0 for its transfer (below). The Trio64 images, and the 86c765 images on a Trio64, leave SRD = 00h (POST-36e). Checked by `rom.post.warm_boot_state` and `rom.post.second_init`. So the 86c765 images support the VESA Advanced Feature Connector (VAFC), untested: with SR1C bits 1-0 = 00b (pin 151 is ENFEAT), MMFF00 bit 0 = 0 and CR67 bits 3-2 = 00b as POST leaves them, V+ 12.5 and table 12-3 put the pixel data, VCLK, HSYNC, VSYNC and BLANK on the connector. Its clock is limited to 37.5 MHz (V+ table 4-15 note 2), which every standard mode and 100h, 101h, 108h, 10Dh-112h meet; 102h-105h, 107h, 109h-10Ch and 113h-117h are faster, and the connector stays on there as well, since no mode set writes SRD (MODE-150; all eight V+ BIOS images of spec A open question 21 keep their SRD bits 1-0 above 37.5 MHz too). Whether a mode set should turn the connector off above 37.5 MHz is asked as Q-2026-12-21-3. The card runs 765_032 to 765_035 (SRD = 03h set by hand on ROM 0.9.33, both V+ boards) showed the picture and timing of modes 03h, 12h, 13h and every VESA mode unchanged on the VGA connector; no device or scope has been on the feature connector (issue #387) |
| BIOS data | Display combination code 0Bh at 0040:008Ah; the inter-application area 0040:00F0h-00FFh left alone |


