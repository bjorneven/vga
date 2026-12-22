# Tools

DOS tools for testing the project's video BIOS on real hardware. [cleanroom.md](cleanroom.md)
describes the clean-room distribution: its contents and what each tool does.

To link the code to the documentation, there are Rule IDs in the source comments, such as `BDA-13`, `MODE-14`, `T64-REG-1` or `CONV-8`, name facts
in [fact-base/common/](fact-base/common/) (`bios-rules.md` and the general rules of the specs
in `cleanroom/`) and [fact-base/s3/](fact-base/s3/) (`chip-rules.md` and the S3 rules of the specs). Each rule there cites its public source.

## Building the tools

`make all` (or just `make`) builds, and creates the tools in `build/`:

- `VALIDATE.COM`: the VBIOS test tool: INT 10h and VBE against public sources, chip-free;
- `S3TESTS.COM`: the S3 Trio64-family tests: the chip setup and the S3 registers against the data
  books (split out of VALIDATE, issue #253);
- `VBESHOW.COM`: shows each VBE mode and measures its refresh and line frequency;
- `VGASHOW.COM`: shows the VGA modes (text at 400 lines, 11h-13h);
- `EGASHOW.COM`: shows the EGA modes (text at 350 lines, 0Dh-10h);
- `CGASHOW.COM`: shows the CGA modes (text at 200 lines, 04h-06h);
- `DACDUMP.COM`: dumps the DAC;
- `VGALOG.COM`: resident INT 10h logger;
- `VGAREGS.COM`: register snapshot (SR, CR, GR, PCI) appended to VGAREGS.TXT;
- `VGAREGSW.EXE`: the same snapshot from the Windows 9x desktop (a Win32 console program);
- `NEXTNAME.COM`: the name of the next results archive, from the chip on the card
  (`RESULTS\764P_004.ZIP`), for RUNTESTS.BAT;
- `DDCREAD.COM`: reads a DDC2 monitor's EDID through the serial port register MMFF20 (Trio64V+,
  Trio64V2, Trio64UV+), without a BIOS call;
- `S3MCLK.COM`: shows, sets (/S) or tests (/T) the memory clock (SR10/SR11), with the memory size and type;
- `S3ALIAS.COM`: a TSR for Pinball Illusions' S3 driver: INT 10h AH=00h 49h and 4Bh set through VBE
  4F02h 101h and 103h;
- `PROFILER.COM`: the board profile (card name, DRAM part, chip, CR68, memory, memory clock) as
  `key=value` lines, for a user or tester to attach to an issue;
- `WRSOAK.COM`: a soak test of CPU writes to video memory (13h, Mode X, 12h), each byte checked;
- `RUNTESTS.BAT`: runs `PROFILER /N` and the S3MCLK report, then VALIDATE, S3TESTS, VBESHOW /R, VGASHOW /R, EGASHOW /R and
  CGASHOW /R under VGALOG, with VGAREGS snapshots, then DDCREAD, and packs the logs into a new archive in `RESULTS`, named by NEXTNAME;
- `WRENCH.EXE`: the GDI and DirectDraw test for Windows 98 SE (a Win32 program, C11, cross-compiled;
  runs only with our own ROM);
- `ZIP.EXE`: Info-ZIP Zip 3.0 for DOS (the 32-bit `BIN/ZIP.EXE` of FreeDOS's ZIP package), which
  `RUNTESTS.BAT` packs the results with;
- `TOOLS.ZIP`: all of the above in one flat archive, to copy to the DOS machine.

The .COM programs are 16-bit DOS programs for a 386 or later. `make tools` builds the DOS programs
without `TOOLS.ZIP` and WRENCH; `make wrench` builds WRENCH alone; `make clean` removes `build/`.
The first WRENCH build installs its cross toolchain into `cache/` (103 MB, see
[src/tools/wrench/README.md](src/tools/wrench/README.md)). `cache/` is the download cache, ignored
by git and left alone by `make clean`: a download there with its pinned SHA-256 (the toolchain, Gil's
fonts) is used again without downloading it.

## Running the tools

### Your first test run

1. Copy the files of the tools zip (`tools-<version>.zip` from
   [Releases](https://github.com/reinvga/vga/releases), or `build/TOOLS.ZIP`) to one folder on the
   DOS machine, `C:\TOOLS` for one.
2. Boot plain DOS with no resident program that hooks INT 10h (no DISPLAY.SYS or `MODE CON CP`;
   "Environment check" under VALIDATE below).
   Use an LCD or a multisync CRT ("Monitor warning" below).
3. In that folder, type `RUNTESTS` and a label naming the card: `RUNTESTS MY-CARD`.
4. The results go to a new archive, `RESULTS\<chip>_<nnn>.ZIP` (`RESULTS\764P_001.ZIP` for the
   first run on a 764-P); RUNTESTS prints its name at the end. `VALIDATE.LOG` and `S3TESTS.LOG` in
   it have one PASS, FAIL, WARN, INFO or SKIP line per test and end with the counts. A good run on
   a supported card ends with `Failed: 0  Warnings: 0` in both logs; the bit legend in each log and
   the sections below say what a FAIL or WARN means.

### Common to every tool

Every tool takes `/H` or `/?` for its help, and prints its version on its first line. Options are
not case sensitive. A mode number is hex, written `106`, `0x106` or `106h`. The tools that write a
log write to standard output, so `> FILE.LOG` keeps it.

Monitor warning: S3TESTS sets VESA modes up to a 91 kHz line frequency (1280x1024 at 85 Hz in the
4F14h refresh test); VALIDATE and VBESHOW up to 75 kHz (1600x1200 at 60 Hz). An LCD shows "out of range" and
takes no harm. An old fixed-frequency or low-end CRT can be damaged: do not use one. VGASHOW,
EGASHOW and CGASHOW stay within 31.5 kHz and 70 Hz, which every VGA monitor takes.

### VALIDATE

Tests the video BIOS (INT 10h and VBE) against public sources and prints one result line per test:
PASS, FAIL or WARN with a bit mask, INFO, or SKIP with the reason. Takes about 1 minute; a key
starts it, Esc cancels. Exit code 0 when nothing failed, 1 otherwise.

VALIDATE is chip-free (issue #253): it reads only the registers of the IBM VGA and calls only INT
10h, the VESA BIOS and INT 15h, names no chip and unlocks no chip extension, so it runs the same on
the BIOS of any VGA. The checks of the S3 registers against the data books are S3TESTS's (below).
RUNTESTS.BAT runs both.

```
VALIDATE [/V] [/S] [/G tag[,tag...]] > VALIDATE.LOG
```

| Option | Meaning |
| --- | --- |
| `/S` | silent: no start notice, no monitor warning, no key press to start |
| `/V` | debug log in `VALIDATE.DBG`: the ROM, the BIOS calls, registers and timing, each result line whole, the planar bytes read back, the cursor registers of each AH=01h shape, the geometry and colours of each AH=0Eh text test and the first wrong pixel of each cell it or the BIOS output test reads |
| `/G tag[,tag...]` | run only these test groups (below) |
| `/H`, `/?` | the help |

Example, the run RUNTESTS.BAT makes: `VALIDATE /V /S > VALIDATE.LOG`

Environment check: VALIDATE and S3TESTS call the video BIOS through INT 10h and judge what it does,
so no program resident in DOS may sit between them and the BIOS. In run 765_013 (8 December 2026)
DISPLAY.SYS with `MODE CON CP SELECT` loaded its code page font after every mode set, and the video
save pointer test failed with bits 2 and 8 on a ROM that had passed it on the same card. Before the
tests, and before a tool hooks INT 10h itself (`/V`, S3TESTS `/O`), both follow the INT 10h chain
(`envchk`, [src/tools/common/toolbox.inc](src/tools/common/toolbox.inc)): it must end in the video
ROM (C0000h up to its size; a shadowed or cached ROM stays at that address) or at the INT 6Dh entry
the BIOS sets, passing only VGALOG, which RUNTESTS loads. Then the log says
`Environment check OK` after the header. Otherwise it names the handler in the way and says how to
find and remove it (`MEM /C`), the error goes to stderr too, no test runs and the exit code is 2.
With `/V` a `D:ENV ENVCHK` record gives the result. The emulator checks it with a resident
INT 10h hook of its own, alone and behind VGALOG (`tool.validate.environment_check`).

The VGA mode lines (`Mode nnh`, pass 1 and pass 2) compare the AH=1Bh state block with VGATEST's
records, but not at offsets 20h and 21h (0040:0065h and 0040:0066h, the CGA mode and colour select
copies) in modes 0Dh-13h: a mode set of those modes leaves both bytes as they were (bios-rules B0B-8,
BDA-10, BDA-11), and VGATEST's colour and mono runs show there what the mode before left. So the mode
set (`vmset`, [src/tools/validate/vtshared.inc](src/tools/validate/vtshared.inc)) puts 5Ah into both
bytes first, and in 0Dh-13h the line expects 5Ah there (fail bit 2, the detail `DS+20=1E(5A)`). Our
ROM writes the bytes in those modes until issue #411 is fixed, so those seven lines fail bit 2 (the
suite lists them in `EXPECTED_FAIL`). Ported from the cleanroom export 89e28ec (issue #413).

AH=0Eh text in the 256-colour and direct colour modes (issues #74, #77): one line `AH=0Eh text in
mode xxxx` for each packed mode at 8 bits a pixel and each direct colour mode the BIOS lists and
supports. The test prints with AH=0Eh, reads the cells back through the bank window and compares
every pixel with the INT 43h glyph in the DAC entry (at 8 bits a pixel) or the DAC colour packed by
the mode's masks. It covers a cell across a window boundary, the scroll below the last row, the
cursor, and the caller's bank (4F05h). A BIOS that draws nothing gets WARN 1 when ModeAttributes
D2 = 0 (VBE 1.2 allows it) and FAIL 40h when D2 = 1. The fail bits are in the comment of `dtext` in
[src/tools/validate/validate.asm](src/tools/validate/validate.asm). On the current ROM every line
passes, in the emulator (`validate.vesafn`, negative controls in `tool.validate.vesa_text`) and on the
cards.

The other BIOS output calls in the same modes (issue #74): one line `BIOS output in mode xxxx` after
each AH=0Eh line, when ModeAttributes D2 = 1 (a SKIP line when D2 = 0, which VBE 1.2 allows). After a
fresh mode set it checks AH=09h (colour BL on background BH, CX cells), AH=08h, AH=0Ch/0Dh at the last
pixel (its bytes in video memory too), and AH=06h up and AH=07h down on a window across the middle
column, with the new lines' colour BH and the cells beside the window; all read back through the
bank window, and the caller's bank (4F05h) must survive the calls. The fail bits are in the comment
of `doone` in [src/tools/validate/validate.asm](src/tools/validate/validate.asm). On the current ROM
every line passes in the emulator (`validate.vesafn`; negative control in `tool.validate.vesa_text`, AH=07h
a no-op fails every line with 10h) and on the cards.

The logical line and the state classes against spec C (issue #390): in 101h `4F06 logical width
1024/2048/max` also sets 320 pixels, below the screen width, which must give the screen's own line,
BX = CX = 640 with DX >= 480 (FAIL 8; VBE 1.2 6.8 "the next larger value", spec C VBE-61), and 8184
pixels, which must be refused or leave DX >= 480: a set whose 480 lines do not fit the memory is WARN
1 (spec C VBE-62 is a should). `4F04 state masks` asks the size of CX = 0010h, a reserved class: an
answer of 004Fh is WARN 1 (spec C VBE-70, a should). Until ROM 0.9.24 the ROM refused the 320 and
set the 8184 on 1 and 2 MB cards, and ignored the reserved CX bits. The bits are in the comments of
`vesa_func` and `vesa_more` in [src/tools/validate/validate.asm](src/tools/validate/validate.asm). On
the current ROM both lines pass in the emulator (`validate.vesafn`).

Window B and VBE calls in a standard mode: one line `VBE window B, 4F05-4F07 in std modes` in the
`vesafn` group. In 101h, on a BIOS with one window (4F01h WinBAttributes bit 0 clear), 4F05h for
window B (BX = 0001h set, 0101h get) and the window function with BL = 1 must be refused and leave
the bank of window A alone (read through video memory: banks 0-3 each hold a mark); in modes 03h and
13h, 4F05h, 4F06h and 4F07h must be refused and leave CR0C, CR0D and CR13 alone (VBE 1.2 6.7; spec C
VBE-50 and VBE-6). A call that is accepted is a WARN, since VBE 1.2 does not say a BIOS must refuse
it; a change is a FAIL. PC Player Benchmark sets window B after window A on every bank (VGALOG run
in 86Box, 1 December 2026), so a program relies on it. A BIOS that offers window B gets the line
with "window B offered" and only the standard mode part. On the current ROM the line passes in the
emulator (`validate.vesafn`; negative controls in `tool.validate.window_b_faults`: WARN 55 and FAIL 00A2) and on the
cards. The bits are in the comment of `vesa_more` in
[src/tools/validate/validate.asm](src/tools/validate/validate.asm). The bank register CR6A and
CR31, CR35, CR51 after the same calls are S3TESTS's line `VBE window B, std modes: S3 registers`
(`tool.s3tests.window_b_faults`).

### S3TESTS

Tests an S3 Trio64-family video BIOS against the chip data books: the S3 registers, which VALIDATE
leaves alone (issue #253). One result line per test, as VALIDATE, in the
same groups but `biosfn` (the VGA BIOS functions read no S3 register). The header of
[src/tools/s3tests/s3tests.asm](src/tools/s3tests/s3tests.asm) lists every VALIDATE line or bit
that moved here and its new line; the fail and warn bits keep their values. The S3 lock registers
(SR08, CR38, CR39) are put back as found at the end (CONV-8).

```
S3TESTS [/Q] [/V] [/S] [/G tag[,tag...]] [/O reg] > S3TESTS.LOG
```

| Option | Meaning |
| --- | --- |
| `/Q` | skip the 2 MB video memory test |
| `/S` | silent: no start notice, no monitor warning, no key press to start |
| `/V` | debug log in `S3TESTS.DBG`: the ROM, the BIOS calls, registers and timing, each result line whole, the VRAM test by data bit and byte lane, CR6A of each planar page, the horizontal pulses of each VESA mode, the PIT counts of each engine fill run, and the DDC wiring probe (below) |
| `/G tag[,tag...]` | run only these test groups: `post` (chip ID, POST MCLK and memory type, the memory above TotalMemory, MCLK PLL, SR1A, PCI subsystem ID), `core` (engine fill speed, planar scroll in mode 6Ah), `vgamodes` (the S3 extensions off after every VGA and Mode X mode set), `vesamodes` (every VESA mode against the data book rules, the Trio64V2 mode list, mode 6Ah through AH=00h on the Trio64V2, 49h and 4Bh against 101h and 103h on the other chips, a WARN on a BIOS without them; there also 4F02h with BH = 0 and 49h or 4Bh against AH=00h (S3M-4), and 4F02h and 4F01h with 0201h and 0203h against 0101h and 0103h (S3M-7), below), `vesafn` (4F08h 6 bits, the 4F06h pitch and 4F07h start in the CRTC, the S3 registers after 4F04h, the VRAM test, window B in CR6A, DPMS in SR0D, 4F14h, the DCLK VCO), `bench` (the 4F07h start and the planar pages in the S3 registers), `pass2` (the S3 extensions off after a VESA mode), `764` and `765` (the display FIFO M of each VESA mode against the bound of that chip, below; in `765` also the Streams Processor registers after POST and after the mode sets and the LPB (MMFF00), below; one SKIP line on another chip) |
| `/O reg` | a bench switch, not a test: a register override after every VESA mode set (4F02h with a mode of 100h or more that returns 004Fh) and every S3 mode set through AH=00h (AL bits 6-0 above 13h), never in the standard modes 00h-13h. `SRxx`, `CRxx`, `GRxx` or `ARxx`, hex; `=` writes the value, `+` sets its bits, `-` clears them (`/O CR31+04`, `/O SR15-80`, `/O CR54=18`; `ARxx` takes `=` only). Up to 8, repeat `/O`; one log line names them. The tests judge the registers with the override in place. S3TESTS hooks INT 10h for the run and puts the vector back at the end |
| `/H`, `/?` | the help |

Example, the run RUNTESTS.BAT makes: `S3TESTS /V /S > S3TESTS.LOG`

DDC wiring probe (`/V` only, Trio32, Trio64 and Trio64V+; issue #282, from cleanroom export
94d83ea): which General Output Port (CR5C) bits a board wires to the DDC lines of the VGA connector
and which General Input Port bits (3C8h read with CR55 bit 2 = 1) read them back. It toggles one GOP
bit at a time, reads the GIP at once, after about 20 us, 1 ms and 10 ms, and after the restore, and
logs the raw bytes as `D:DDC` and `D:DDCGOP` records ([src/tools/common/vdebug.inc](src/tools/common/vdebug.inc)).
Nothing on stdout, no verdict; CR55, CR5C, the DAC write index and the locks are left as found. A
board without the GIP buffer can echo the GOP value on the floating data lines, so a bit that follows
at every read time still needs a continuity check. CR6F is not read (issue #267). On the other chips
one `D:DDC skip` record.

The `/O` switch and the probe came to S3TESTS, not VALIDATE as in the export, because VALIDATE
touches no S3 register (issue #253).

S3 mode numbers through 4F02h, in the `vesamodes` group after the `AH=00 49h` and `4Bh` lines, on
every chip but the Trio64V2:

- `4F02 0049h = AH=00 49h` and `4F02 004Bh = AH=00 4Bh` (spec C S3M-4, VBE-42; VBE 1.2 section 4:
  "OEM-defined modes may be initialized in the same way", BH = 0): from mode 03h each way, the S3
  registers and 0040:0049h compared. Fail bits: 1 4F02h not 004Fh, 2 registers differ, 4 0040:0049h
  differs. INFO when the BIOS has no such AH=00h number. Expected: PASS.
- `4F02 0201h = VESA 0101` and `4F02 0203h = VESA 0103` (spec C S3M-7, from RBIL table 00084; the
  Windows 98 SE S3 driver asks for 8201h before 8101h, spec A CONV-3 (b)): against 4F02h 0101h and
  0103h. 4F03h afterwards must return the VESA number, 0101h or 0103h: S3M-7 as amended by decision
  S3-2XX-2, the answer to Q-2026-12-05-1 (issue #369; the state after 0201h equals the state after
  0101h, and MODE-150 leaves no register to record the difference). Warn bits: 1 4F02h refused the
  number (a BIOS without it; the others but 20 not tested), 2 4F03h returned the number set, 0201h or
  0203h (S3M-7 before the amendment), instead of the VESA number. Fail bits: 2 registers or
  0040:0049h differ, 4 4F01h with the number not 004Fh or its block not that of the VESA mode, 8 the
  bit 15 set (8201h, 8203h) refused or video memory not kept, 10 4F03h neither the VESA number nor
  the number set, 20 the next number (0202h, 0204h) accepted by 4F02h or 4F01h, or 4F03h or
  0040:0049h changed by it. Expected on the current ROM: PASS. The emulator test
  `tool.s3tests.s3_mode_numbers` checks each bit with faults on the INT 10h entry.

DAC width, the first line of the `vesafn` group, `4F08 DAC 6 bit only` (spec C VBE-80, VBE-81; issue
#514): in 101h, 4F08h BL = 00h with BH = 8, then BL = 01h, then BL = 00h with BH = 0, 5 and 7, and the
width put back to 6. The line shows AX of the BH = 8 set, BH of the get, then each BH asked and the
BH answered (`0>06 5>06 7>06`; FF when refused). FAIL 01: BH = 8 set 8 bits, the get reports other
than 6, or BH = 7 is accepted with BH other than 6 (the DAC of the family is 6 bits, data books;
VBE 1.2 6.10 gives the next lower width the BIOS can select). WARN 01: BH = 0 or 5 refused or
answered with BH other than 6. That answer is VBE-80's should, a project design choice: VBE 1.2
names no value below the lowest width, and 4 of 30 vendor BIOSes refuse every BH and 3 accept BH = 6
only (cleanroom export 9e824e4), so a refusal is a WARN, not a FAIL. Refusing BH = 7 or 8 is allowed.
Expected on the current ROM: PASS. The emulator test `tool.s3tests.dac_width` checks each bit with
faults on the INT 10h entry; `bios.vbe.functions` checks the ROM's answer for BH = 0 and 4 to 8.

Memory above TotalMemory (issue #331): the first line of the `post` group's second phase, `Memory
above TotalMemory (POST sizing)`. The VRAM test stops at 4F00h's TotalMemory, so a ROM that sized a
2 MB card as 1 MB passed every line. In mode 101h S3TESTS sets the next larger size in CR36 bits 7-5
(T32/64 7.1; for 4 MB SRA bit 6 = 1) and tests its last 64 KB page as POST does (spec A POST-16):
pattern A there, its complement in the last page of the size found and in page 0, then all three read
back through CR6A. FAIL 01: the larger size holds, the card has memory the ROM did not find. FAIL 02:
4F02h 101h failed. PASS: the page is absent or wraps. The line gives the size found and the size
tried. CR36, SRA, CR31 and CR6A are put back, the pages zeroed and mode 03h set. 2 MB is tried above
1 MB, and 4 MB above 2 MB on a Trio64 with fast page memory (T64-MEM-3) and on a Trio64V+ or UV+
(POST-48); otherwise, and at 4 MB, a SKIP line. The emulator's negative control (`@memsmall`)
leaves CR36 at 1 MB after POST, or doubles the model's memory behind a 1 MB POST.

Graphics engine fill speed (issue #157): two INFO lines in the `core` group, `Engine fill: column,
4 KB apart` and `Engine fill: row, 128 KB in one`, each with the MCLKs a pixel, the time of the best
of three runs and the MCLK. In mode 101h with the screen off, the engine fills 8192 pixels of 2 bytes
as 32 one-pixel columns of 256 lines 4 KB apart, so every pixel opens a new DRAM page (an entry
cycle, 6 to 9 MCLKs, T32/64 7.4), and 65536 pixels (128 KB in a row) as one fill of 2048 by 32
(page mode cycles). The row is one command, timed from that command, so the CPU is not in its time.
A run ends when GP_STAT (9AE8h) reads bits 10-9 = 10b: bit 9 (busy) 0 and bit 10 1 (every FIFO slot
empty). A command written but not yet started reads 00b, so before issue #530 a wait on bit 9 alone
could end a run before its fill had run (ENG-5).
Before issue #493 the row line was `Engine fill: row, one run`: 32 fills of 256 pixels, each shorter
for the engine than the loop that gave it, so it timed the CPU (about 182 us on every board at
normal speed, 795 us on the slowed machine of 764p_036). This is the measurement
#157 plans for the POST to choose the display FIFO M from; the card runs set its speed classes, so
nothing is judged. An engine that does not finish within about 27 ms gives `engine did not finish`.
Routine block of `t_efill` in [src/tools/s3tests/s3tests.asm](src/tools/s3tests/s3tests.asm).
The /V line `D:EFL` gives CR68, the DRAM timing, as found, not as the strapping. They are the same
only while the BIOS writes none of it. POST-18 (decision CR68-BOARD) lets POST write bits 3-0 as a
per-board build input, and 4 of the 17 Trio64 BIOSes the dirty side ran write one fixed value
whatever the strapping (spec A POST-18's black-box observation). Our chip images write none of CR68
(#420); a board build with `--hardcode-cr68` does (the ECS VI-941B's, #435, #505). CR58 bit 7 and CR6B are BIOS-programmed, not straps (spec A open question 22, decision
STRAP-OBS): S3TESTS only compares them with their values at the start of the run.
In the emulator (`tool.s3tests.engine_fill`) the values mean nothing: the model has no memory timing
(every fill takes its bytes / 128 PIT counts).

Display FIFO M (issue #293): groups `764` (on the Trio64) and `765` (on the Trio64V+), one line
`FIFO M mmmm` for every packed and direct colour VESA mode, after a 4F02h of that mode, and one
SKIP line for the planar and text modes, which read through the VGA path. The line gives M (CR54),
its bound (`max`, Trio64) or the one value of MODE-153 (`want 6`, Trio64V+), the FIFO, the memory
(4F00h), the bytes a second the mode reads (the predicted refresh times the total pixels and lines
times the bytes a pixel), the MCLK (SR10/SR11) and N (CR60). The FIFO is 64 bytes with 1 MB and
128 with 2 or 4 MB, and an entry cycle may take 9 MCLKs (T32/64 7.4); B = the MCLKs the FIFO lasts.
On the Trio64 M is the 8-byte cycles less one (CR54 bits 7-3), bound floor(B / 9) - 1, at most 31.
On the Trio64V+ M is a count of MCLKs with bit 2 as its sixth bit (db018 CR54, 7.5), the LPB mode
taken (a tool may not read CR6F, #267), and MODE-153 gives one CR54 in every mode, 30h (M = 6;
decision VP-FIFO-2, issue #364): there the streams FIFO thresholds of MM81EC, not M, keep the
display from running dry (V+ 7.5). From #293 to #364 the V+ line had a bound of floor(B) - 9, at
most 63. WARN 01 (Trio64): M above the bound, the FIFO may run empty while the CPU or the engine
draws (the 764 cards streaked under Windows 98, #156); a WARN, as the bound takes the slowest entry
cycle. WARN 02 (Trio64): the reserved bits 2-0 set and written by the mode set. WARN 04 (Trio64V+):
CR54 bits 7-2 not 30h (MODE-153 is a should rule; both V+ boards read 30h with their own BIOSes).
FAIL 02 (Trio64V+): bits 1-0 swap the bytes of CPU accesses. When bits 2-0 read set on the Trio64, S3TESTS writes CR54 again
with them 0, reads it, and puts the value found back: bits that read 0 then were stored, so the mode
set wrote them (WARN 02); bits still set are shown by the chip whatever is written, and the line is
INFO with `chip sets bits 2-0` (WARN 01 still comes first). INFO also for a mode the BIOS does not
offer or set. Issue #311: on the 2 MB Trio64 cards (VI-941B, DSP-3364P) 107h reads CR54 = 31h. The
ROM writes 30h once in that mode set (VGALOG /T), as in 112h, which reads back 30h; 107h still read
31h with 30h written after the mode set (`/O CR54=30`), with clock doubling off (`/O SR18-80`) and
with 3 refreshes a line (`/O CR3A=17`) (764x_005, CR54TEST.BAT on the share). Read again at once
after `fifo_res` writes it with bits 2-0 0, CR54 shows all three set (`cr54w=37` after 31h, `2F`
after 29h, `47` after 41h: the 107h record of every 2 MB RUNTESTS run since 764p_021, both boards,
50.11 to 69.80 MHz); the emulator model shows bit 0 only. The chip shows bit 0 in some state of 107h not yet found; the ROM writes no reserved bit. On the current ROM every line
passes on both chips in the emulator, as on the Trio64V+ cards before #364 (1 MB 765_011, 2 MB 765_012), and on the
2 MB Trio64 cards every line but 107h, which is INFO. With /V a D:FIF record a mode, its `cr54w=` the
read after that write (`--` when not made). Routine blocks of `s3_fifo` and `fifo_res`.

Streams Processor (issue #314): group `765` on the Trio64V+, after its FIFO M lines. S3TESTS reads
the 22 registers of MM8180-MM81FC as VGAREGS `/M` does (below), through the new MMIO by INT 15h
AH=87h in a mode with the enhanced functions on; the code is shared
([src/tools/common/streams.inc](src/tools/common/streams.inc)). It only reads them. The first line,
`Streams as found, in 101h`, reads them after 4F02h 8101h, as the run before left them, and WARN 01
when MM81EC is not 3000h, its power-on value, which POST leaves (POST-49) and MODE-153 has every mode
set write back (since the cleanroom export of 12 December 2026). Our ROM writes it at POST only: its
write in every mode set (ROM 0.9.18, #364) locked Windows 98 on the STB (#372). A WARN, as both rules
are should rules and a driver's value may stay until the next POST. Then one line per mode set, `Streams after mode 03h`, `12h`,
`13h` (AH=00h, then 4F02h 8101h for the read: in mode 03h a read hung the STB) and `Streams after 4F02
0101h`, `8111h`, `8114h` (the two a display driver sets at a switch to full screen and back), each
against the first read: FAIL 01 when MM81EC changed (MODE-153), WARN 02 when another register with a
power-on value changed. A mode set writes none of the other registers (MODE-162, a should rule, so a
WARN); our ROM writes none of them, by POST or by a mode set ([bios.md](bios.md)). Each
register is compared in the fields the data book defines (section 21): the reserved bits read 1 after
a power-on but not always later. The mode lines judge only the fields with a power-on value: MM8180
to MM81A0 and MM81E0 to MM81EC, MM81CC bits 7-0 and MM81DC bits 31-30. The book leaves the others
undefined after a power-on (MM81C0-MM81C8, MM81D0-MM81D8, MM81F0-MM81FC and the rest of MM81CC and
MM81DC), and they can change with no write: on the STB MM81C0 bit 4 read 0, then 1 five times, then
0 again in one run (765_016, issue #325). They get one INFO line after the mode lines, `Streams
without a power-on value`: in how many of the 6 reads one of them differed from the first read, and
the first such change (`5 of 6 reads changed, first after mode 03h: MM81C0=003FD050(003FD040)`).
A mode line prints `MM81EC=actual(expected)`, and with WARN 02 the first other register that
changed and how many did. INFO when the mode set is refused or a copy fails (INT 15h's status), or
when nothing answers at the new MMIO (`no answer at the new MMIO (MM81EC FFFFFFFFh)`, issue #316);
after an INFO first line, one SKIP line for the mode lines. With /V a D:SPR record a read, with all 22
values and MMFF00 (`lpb=`). Expected on the current ROM: PASS on every line and the INFO line. Routine block of
`s3_streams`. In the
emulator the registers start as the STB read them after a power-on (`s3tests.765`), and
`chip.streams_kept` checks the ROM alone: POST writes MM81EC = 00003000h by one 32-bit write through the
Trio64-type window with CR40 bit 0 = 1 and no other register, and a pattern in the registers, a driver's
MM81EC among them, is still there after each of these mode sets, with nothing written or read through
the window and CR53 00h after each (#372). `tool.s3tests.streams_drift` changes a register between the reads with no write:
MM81C0 bit 4 as on the STB (every line PASS, the INFO line 5 of 6) and MM8180 bit 24 (WARN 02).

LPB (issue #424): from the first read, the line `LPB as found, in 101h` prints MMFF00, the LPB mode
register (data book 22, power-on 00000000h), and WARN 01 when its bit 0 is set: the LPB on after
POST. POST-49 has the LPB off after POST, its power-on value, which POST does not write; the book
says that once enabled the LPB is reset by a system reset or by bit 4. Whether a warm boot after a
driver that turned it on resets it is open (spec A open question 16), so the check is a WARN, a
should rule. After an INFO first line it is a SKIP line. Expected on the current ROM: PASS after a
power-on. The bench check for #424: a Windows 98 SE session with a video overlay on the STB, VGAREGS
`/N` in a windowed DOS box (the `MMFF00:` line shows whether the driver turned the LPB on), then a
restart and S3TESTS `/G 765`. In the emulator `tool.s3tests.lpb_on` sets bit 0 (WARN 01).

### VBESHOW

Shows the VESA modes the BIOS reports. Each mode shows a white frame and a pattern, and VBESHOW
measures its refresh, line frequency and total lines. The VESA text modes (108h-10Ch) get the same
picture in character cells: a frame of white full blocks, 16 colour bars of full blocks above and of
the 50 % shade below, and the info box in the middle; their result line says `text`. On the current
ROM 108h shows at 59.9 Hz and 109h-10Ch at 70.7 Hz (10Ch at 60.5 Hz). The emulator test
`tool.vbeshow.text_modes` checks all five. In the 256-colour and direct colour modes VBESHOW
also prints `INT 10h AH=0Eh text` through the BIOS teletype, one text row below the info box, white
on black (issues #74, #77): on the current ROM the line is there in every such mode; a BIOS without it
leaves the place empty, which VBE 1.2 allows. The emulator test `tool.vbeshow.tty_line` checks it.

```
VBESHOW                 list the VESA modes the BIOS reports
VBESHOW mode [/L]       show one mode; any key returns
VBESHOW /I [/L]         interactive: arrows select a mode, Enter shows it, Esc quits
VBESHOW /A [/L]         every mode in turn, a key for the next, summary at the end
VBESHOW /R [/L]         robot: as /A, each mode about 0.5 s, no keys (Esc stops)
```

| Option | Meaning |
| --- | --- |
| `mode` | the VESA mode to show, in hex (`101`, `0x101`, `101h`) |
| `/I` | interactive mode list |
| `/A` | every mode in turn (text modes too), waiting for a key after each |
| `/R` | robot: every mode for about 0.5 s, for logs of every mode switch |
| `/L` | a 1-pixel vertical line pattern instead of the colour bars (LCD clock and phase adjustment) |
| `/O reg=val` | override a register after each mode set, before the picture and the measurement: `SRxx`, `CRxx`, `GRxx` or `ARxx`, index and value in hex with 1-2 digits, up to 8 (repeat `/O`). The S3 extended registers are unlocked for the write and the locks put back. CR00-CR07 are locked by CR11 bit 7, which every mode sets: VBESHOW clears that bit for the write and puts CR11 back as found, so an `/O CR11` given before stays as given (the overrides are applied in order; issue #52) |
| `/O reg+val`, `/O reg-val` | the same, but read, modify, write: `+` sets the value's bits and keeps the others, `-` clears them (`/O CR31+04`, `/O SR15-80`), for a bit whose register differs by ROM (issue #282). SR, CR and GR only: reading AR needs the palette address source bit cleared, which blanks the screen |
| `/V` | debug log in `VBESHOW.DBG`: the ROM version, the BIOS calls, registers and timing |
| `/S` | silent: no monitor warning, no key press before the modes |
| `/H`, `/?`, `/HELP` | the help |

Examples: `VBESHOW 101`, `VBESHOW 111 /L`, `VBESHOW /R /V /S > VBESHOW.LOG`,
`VBESHOW 101 /O SR18=40`, `VBESHOW 101 /S /O CR03=82` (a CR00-CR07 override, #50)

### VGASHOW, EGASHOW, CGASHOW

Show the standard modes 00h-13h, split by the adapter that brought them: a checker in the text
modes, 16 bars in the graphics modes, and a box with the mode, resolution and the measured
refresh, line frequency and total lines. On return each prints a result line for the mode. Before
every mode set the tool selects its scan lines with INT 10h AH=12h BL=30h, so the text modes are
shown as that adapter showed them; at the end it puts back the BIOS data it changed (0040:0088h,
0040:0089h) and returns to mode 03h. The three share their code
([src/tools/common/stdshow.inc](src/tools/common/stdshow.inc)).

| Tool | Modes | Expected on the current ROM |
| --- | --- | --- |
| CGASHOW | 00h-03h at 200 lines (320x200, 640x200, 8x8 cells), 04h, 05h, 06h | all 70 Hz, 31.5 kHz, 449 lines |
| EGASHOW | 00h-03h and 07h at 350 lines (320x350, 640x350, 720x350), 0Dh, 0Eh, 0Fh, 10h | all 70 Hz, 31.5 kHz, 449 lines |
| VGASHOW | 00h-03h and 07h at 400 lines (360x400, 720x400), 11h, 12h, 13h | 11h and 12h 60 Hz, 525 lines; the others 70 Hz, 449 lines |

A graphics mode is the same at every scan line choice, so each is shown by one tool only. 07h has
no 200-line form and is not in CGASHOW. A mode a tool does not show is refused with exit code 1.

```
VGASHOW                 list the tool's modes with resolution and colour depth
VGASHOW mode [/S]       show one mode; any key returns
VGASHOW /A [/S]         every mode in turn, a key for the next, summary at the end
VGASHOW /R [/S]         robot: as /A, each mode about 0.5 s, no keys (Esc stops)
VGASHOW /I [/S]         interactive: arrows select a mode, Enter shows it, Esc quits
```

EGASHOW and CGASHOW take the same options.

| Option | Meaning |
| --- | --- |
| `mode` | the mode to show, in hex (`0D`, `0x0D`, `0Dh`) |
| `/A`, `/R`, `/I` | as in VBESHOW |
| `/V` | debug log in `VGASHOW.DBG` (`EGASHOW.DBG`, `CGASHOW.DBG`): the ROM version, the BIOS calls, registers and timing |
| `/S` | silent: no key waits |
| `/H`, `/?`, `/HELP` | the help |

Examples: `VGASHOW 13`, `EGASHOW 10`, `CGASHOW 3`, `VGASHOW /R /V /S > VGASHOW.LOG`

### DACDUMP

Prints the miscellaneous output register (read at 3C2h and 3CCh) and the 256 DAC entries, one line
`nn: RR GG BB` each. It only reads: the DAC read index is set to 0 at 3C7h and 768 bytes are read
from 3C9h. Exit code 0 always.

| Option | Meaning |
| --- | --- |
| (none) | the dump |
| `/H`, `/?` | the help |

Example: `DACDUMP > DAC.TXT`

### WRSOAK

A soak test of CPU writes to video memory, for minutes to hours: the writes games and drivers make,
each checked byte for byte against what the VGA write path must leave (Ferraro 7.5). It tests the
memory timing the ROM chose for the card, the memory clock and SRA bit 7 (2-MCLK CPU writes, issue
#467): a write the card drops or garbles at that timing shows as a byte that differs. It reads and
writes no S3 register, so it runs on any VGA; its second line is the video ROM's build text and
CRC-32, which tell apart two images that differ only in a build option (`build.py --sra7`).
RUNTESTS.BAT does not run it.

The ten tests, each for an equal share of the time:

| Test | What it does |
| --- | --- |
| 13h 8-, 16-, 32-bit writes | mode 13h: 64 KB of random bytes copied to A000:0000 with `rep movsb`, `movsw` or `movsd`, read back and compared |
| Mode X 8-bit latch copies, write mode 1 | mode 13h unchained (SR4 = 06h, CR14 = 00h, CR17 = E3h): a byte read loads the latches, a byte write stores them in the planes the map mask enables |
| Mode X 32-bit writes, write mode 0 | the same planes, dword writes in write mode 0 |
| 12h 8-, 16-, 32-bit writes, write mode 0 | mode 12h, write mode 0 |
| 12h 8-bit writes, write mode 2 and 3 | mode 12h, write modes 2 and 3 |

A planar test fills the four planes with random bytes and checks them, then runs passes of 32 blocks.
Each block picks random registers (set/reset, set/reset enable, rotate, function, bit mask, map mask,
as far as the write mode uses them), a source, a destination and CPU data, and runs "read a byte at
the source, write a byte, word or dword at the destination" 1 to 1024 times. The written range is
read back from each plane and compared with the tool's own copy of the planes, updated by the same
rules in the same order; at the end of a pass all 256 KB are compared. A word or dword write is
modelled as that many byte writes with the same latches. A test stops at its first difference. The
random numbers start from the same seed in every run, so two runs make the same writes.

| Option | Meaning |
| --- | --- |
| (none) | ten minutes, one minute a test |
| `/T n` | `n` minutes in all (1-600), shared by the ten tests |
| `/P n` | `n` passes of each test (1-9999), whatever the time |
| `/H`, `/?` | the help |

Esc stops the run after the block or pass in progress; the tests not run print SKIP lines. Output on
stdout: when it is a file each line is written and committed as it is printed, so a hang leaves the
log up to the test that hung; on the console the lines are printed after the screen is back in mode
03h. Each test prints a result line, `VGA  <test> ....  PASS` or `FAIL <bits>`, and its passes and
KB written; a FAIL adds the first difference (pass, block, plane, offset, the byte read and the one
expected) and the block's registers. Fail bits: `0001` a byte of a block (or of the 13h copy or the
planar fill) differs, `0002` a byte outside the blocks changed (the compare at the end of a pass).
The summary line is VALIDATE's; exit code 0 when nothing failed, 1 otherwise.

To judge a timing, run the same WRSOAK on two images that differ only in it (for example
`make profile-rom PROFILE=bench/boards/dsp3364p.prf SRA7=off` and without `SRA7`), each after a cold
boot: `WRSOAK /T 60 > SOAK.LOG`. It is a test of correct writes, not of speed: most of each pass is
the read-back and compare, so the passes hardly follow the write speed (VIDSPEED measures that).

On the card: the DSP-3364P at 69.80 MHz passed all ten tests in 60 minutes with SRA bit 7 on, after a
cold boot and again warm, and with it off (18 December 2026, issue #467). With the bit off only the
13h 32-bit test made fewer passes, 3 % (22396 against 23102).

### DDCREAD

Reads a DDC2 monitor's EDID block 0 through the serial port register MMFF20 of a Trio64V+, Trio64V2
or Trio64UV+, driving the I2C transfer itself (START, A0h, offset 00h, repeated START, A1h, 128
bytes, STOP), with no BIOS call. It tells whether a board's DDC lines reach the connector, and what a
BIOS's 4F15h BL=01h should return, whatever ROM is on the card (#136). Ported from cleanroom export
94d83ea (issue #282). It judges only the EDID header and checksum.

| Option | Meaning |
| --- | --- |
| (none) | the passes below, into the log |
| `/H`, `/?` | the help |

The first lines name the chip and CR2E, CR2F, CR6F, CR53, CR5C, SR0D and SR1C as found. Passes 1 to
8 use the MMIO window (A000:FF20, CR53 bits 5-3 = 010b for the pass): 1 as found, 2 with SR0D bits
1-0 cleared and CR5C bits 1-0 set (the DDC setup), 3 with SR0D and SR1C bits 1-0 cleared, 4 and 5
with one SR0D bit cleared, 6 to 8 with CR5C bits 1-0 = 01b, 10b and 00b (which SR0D bit and which
GOP pins a board needs). Passes 9 and 10 use the I/O port E8h or E2h, only on the Trio64V2 with
CR6F bit 2 = 0. On the Trio64V+ and UV+ CR6F is not read (issue #267: on the Trio64V+ a read sets
CR38 and CR39 to 10h until the next POST; the UV+ book makes bits 2-1 reserved), so one SKIP line
stands for passes 9 and 10; both of our Trio64V+ boards read CR6F = 1Eh, which has no I/O port
anyway. Each pass prints the raw MMFF20 values (as found, after the enable, idle, with SCL and SDA
driven low), the acknowledge of A0h, 00h and A1h, the 128 bytes and their sum and header, and a
result line. The last line counts the passes that read a valid EDID (sum 00, header
`00 FF FF FF FF FF FF 00`). Everything is put back. On a Trio32 or Trio64 (no MMFF20; their boards
wire DDC, if at all, through the General Output and Input Ports, S3TESTS `/V`) it probes nothing and
exits with 1; else exit code 0.

Run it with and without the monitor attached: a pass that reads an EDID only with the monitor is
the board's DDC wiring. RUNTESTS.BAT runs it once, last, into `DDCREAD.LOG`.

Example: `DDCREAD > DDCREAD.LOG`

### S3MCLK

Shows, sets or tests the memory clock (MCLK, SR10/SR11). A bench utility, not a BIOS test: it
measures what the card's memory takes, whatever ROM is on it. Ported from the cleanroom export
89e28ec (issue #413), where it is MCLK.COM; renamed S3_MCLK, as it programs the S3 chips' MCLK PLL
(owner, 17 December 2026), and S3MCLK, without the underscore (owner, 21 December 2026). With MCLK-RANGE (spec A POST-22, POST-23) any clock in the chip's data
book range is ours to choose per board, and the boards' own BIOSes run 50.11 to 69.80 MHz (spec A
open question 4); S3MCLK tries a board at another clock without a new ROM image, and `/T` shows how
far its memory goes.

| Option | Meaning |
| --- | --- |
| (none) | report only: the chip (by PCI ID), the memory size (VBE 4F00h, else CR36) and type (CR36 bits 3-2), the clock as found and the data book range of the chip and memory type; writes nothing |
| `/S MHz` | load the highest PLL pair at or below MHz (from [src/tools/common/pll.inc](src/tools/common/pll.inc), 50.11 MHz up to the data book maximum + 25 %), read SR10/SR11 back; above the maximum only after a Y on the question |
| `/T` | step from 50.11 MHz up to the cap in 0.5 MHz steps (the next pair up where the table has none within 0.5 MHz, up to 651 kHz above 60 MHz; the last step the highest pair at or below the cap), test the whole video memory at each (patterns, inverse, alternating bits, a row ping-pong, and the reads and writes across the step), report the highest clean step and a recommended maximum at least 1 % below it, then put the clock found back; the screen is blank while it runs, Esc stops it |
| `/P` | with `/T`: steps of about 0.1 MHz |
| `/I MHz` | with `/T`: start at MHz |
| `/A 0` or `/A 1` | with `/S` or `/T`: clear or set SRA bit 7 (2-MCLK writes) for the run |
| `/D ms` | with `/S` or `/T`: wait ms after each PLL load before the memory is touched (default two BIOS ticks) |
| `/Y` | answer the question with Y, for a batch file |
| `/H`, `/?` | the help |

The question goes to stderr and reads the BIOS keyboard (INT 16h), so a redirected stdin cannot
answer it. Exit code 0 for a report, a clock set and read back, or a `/T` run with a step that
passed; 1 otherwise. The BIOS loads its own clock again at the next boot. RUNTESTS.BAT runs the
report alone, first, into `S3MCLK.LOG`, so each results archive records the memory clock the card ran
at; never `/S` or `/T` (they change the clock, and `/T` is slow on purpose).

Example: `S3MCLK /T > MCLKT.LOG`, then `S3MCLK /S 59.96` and the card run at that clock.

### S3ALIAS

A TSR that lets Pinball Illusions' S3 driver run on an S3 card whose BIOS gives those mode numbers
other modes or none (milestone 8, DOS games). The game sets its 640x480 table in 256 colours with INT 10h AH=00h AL=49h and its 800x600
table with AL=4Bh, numbers an S3 BIOS of its day gave those modes (spec C S3M-2, a black-box
observation of the game; RBIL table 00010). S3ALIAS turns them into VBE 4F02h 101h and 103h, whose
numbers the VBE standard fixes: AL bit 7 (keep video memory) becomes BX bit 15, the caller gets its
registers back, and when 4F02h fails the original call goes to the BIOS unchanged. Every other call
goes to the BIOS unchanged. Our own ROM gives 49h and 4Bh these modes itself (spec C S3M-2). Ported from the cleanroom export 9e824e4 (issue #502).

| Option | Meaning |
| --- | --- |
| (none) | install; stays resident (about 300 bytes); a second install is refused; only on an S3 card other than PCI 5333:8811h (below) |
| `/U` | unload (only while S3ALIAS is the last program that hooked INT 10h) |
| `/H`, `/?`, `/HELP` | the help |

It installs only where it does something (owner, 21 December 2026). It reads the PCI ID of the
display card (the first VGA-class device of the PCI BIOS, INT 1Ah AX=B103h, then its configuration
dword 0): another vendor than S3 (5333h), or no PCI BIOS, is refused; on PCI 5333:8811h, the Trio32,
Trio64 and Trio64V+, it ends without installing, as our ROM for them sets 49h and 4Bh as VESA 101h
and 103h itself (S3M-2). So it is for the other S3 cards, the Trio64V2 among them.

Exit code 0 when installed, unloaded or not needed (8811h), 1 when refused or on a bad argument. Run
VALIDATE without it: VALIDATE checks the BIOS's own AH=00h modes. Not run by RUNTESTS.BAT.

### WRENCH

The GDI and DirectDraw test for Windows 98 SE: function checks with exact pixel comparisons, timed
workloads with the median of several passes, scores against a baseline, and a log in
`wroutput\<chip>_<nnn>.log` next to the EXE. It tests the ROM through the display driver, where our
DOS tools cannot look: the desktop fills and blits of the POST-63 fault (#503) showed there
([fact-base/s3/results/490-WRENCH](fact-base/s3/results/490-WRENCH/)). From the dirty side
(cleanroom export 9e824e4, issue #502); its switches, checks and log are in
[src/tools/wrench/README.md](src/tools/wrench/README.md).

`WRENCH [/G] [/D] [/V] [/B] [/P 1..10]`: `/G` GDI only, `/D` DirectDraw only, `/V` the owner-guided
pictures, `/B` record a baseline (`BASE.TXT`), `/P` the passes of each timed step (3 by default). Esc
or Alt+F4 stops it with the log kept.

It runs only with our own ROM (decision WR-3): before any test it looks for our sign-on's build line,
`Build reinVGA-`, in the ROM at C0000h, and refuses any other ROM with no log written. Needs
`msvcrt.dll` 6.00.9782.0 or newer (the Visual C++ 6.0 SP6 `vcredist.exe`) and DirectX 5 or later.
For a run that judges a ROM, start Windows straight after a cold boot with nothing before it that
uses the graphics engine or sets a VESA mode (#503: one engine command in DOS hides that fault).
WRENCH logs go back to the dirty side as card logs, as WRENCH writes them.

### PROFILER

Writes the board profile to stdout as `key=value` lines: what the card is and how its BIOS left it,
in a form a program can read later. A user or tester runs it on the card as it is, usually with the
card's own (vendor) BIOS, and attaches the file to an issue. From the profiles we decide a board's
memory values, its memory clock and, for a board whose straps float, the strapped registers; a
per-board build input is to be read from them (issue #413). It only reads (VBE 4F00h, the PCI BIOS,
the S3 registers with their locks and indexes put back) and prints no PASS/FAIL lines.

It first asks two questions on the screen (stderr, answered at the keyboard, so `> file` does not
catch them): the card's name (maker and model as printed on the card) and the DRAM part number (as
printed on the memory chips). Enter alone gives `unknown`. `/N` asks nothing: the rest of the command
line is the card name (by the same rules: at most 40 characters, no `=`), and `dram` is `unknown`.
RUNTESTS.BAT runs `PROFILER /N <label> > PROFILE.TXT` (issue #431), so every results archive holds
the profile of the card and the ROM that ran.

What a vendor BIOS left is observed, never copied (owner, 17 December 2026; the open-source rules of
[fact-base/common/clean-room.md](fact-base/common/clean-room.md): facts may be taken, a
vendor's strings and sets of choices may not):

- format 3 (as format 2 before it) prints only what a build or a board decision uses (owner, 17 December 2026): no PCI IDs,
  chip ID registers, CR36, CR37 or PLL values, and of the video ROM only whether it is ours;
- the chip and the memory type and size are facts of the board;
- CR68 is read whatever ROM ran, but a vendor BIOS may write it, so it is used only for a board known
  to leave its straps floating (`build.s3.trio64.hardcode_cr68`, issue #435);
- `mclk.khz` is the memory clock that BIOS chose: one observation per board, weighed with the DRAM
  part's data sheet and `S3MCLK /T`;
- nothing of a vendor ROM's content is printed: no text, CRC or byte sum;
- `bios=` on the third line says which ROM ran. The exception for PROFILER in
  [AGENTS.md](AGENTS.md) covers a profile with `bios=vendor` alone; a board's build input (issue #435)
  is made only from a profile with `bios=ours`.

| Option | Meaning |
| --- | --- |
| (none) | the two questions, then the profile |
| `/N [name]` | no questions: `card_name` is `name` (`unknown` without it), `dram` is `unknown` |
| `/H`, `/?` | the help |

Format 3: one `key=value` per line, keys in lower case with dots or `_`, register values in hex (two
digits per byte, no suffix), counts and clocks in decimal, `none` where a value is not available. The
first line is `profiler=<version>`, the second `format=3`, the last `end=1` (a file without it was cut
short). A reader skips keys it does not know; a change an old reader would misread gets a new format
number. A key of one chip family is named for it, `<maker>.<family>.<name>`: `s3.trio64.cr68`, and
`build.s3.trio64.` for such a build key, so a profile of another family's card can hold its own keys
next to the shared ones (`cirrus.gd5446.` for example; owner, 18 December 2026). Format 2 (PROFILER
1.2.3 builds before 18 December 2026) had the same keys with `cr68` for `s3.trio64.cr68`;
`build.py --board` reads a format 2 profile's `cr68` and `build.mclk_skip` as
the format 3 names. Format 1 (PROFILER 1.2.2 and before) also had `chip.name`, the `pci.` keys, `cr2d`-`cr30`,
`cr6f`, `cr36`, `cr37`, `mem.cr36.kb`, `sr10`, `sr11`, `mclk.n`/`.r`/`.m` and `rom.sig`, `rom.size`,
`rom.sum`, `rom.crc` and `rom.id`; a format 1 profile still builds (`build.py --board` skips them).

| Key | Value |
| --- | --- |
| `profiler` | the tool version |
| `format` | `3` |
| `bios` | the video ROM: `ours` (it holds our build line, as `rom.ours=1`), `vendor` (an option ROM without it) or `none` (no `AA55` at C000:0000) |
| `date` | the DOS date the profile was taken (INT 21h AH=2Ah), `YYYY-MM-DD` |
| `card_name` | the card's name as typed or given after `/N` (at most 40 characters, no `=`); `unknown` when none was given |
| `dram` | the DRAM part number as typed; `unknown` when none was given (Enter alone, or `/N`) |
| `chip` | the chip code, as NEXTNAME's (`764X`, `764P`, `764`, `765`, `775`, ...); `NONE` when no Trio64-family chip is found, and then the keys up to `mclk.khz` are left out |
| `s3.trio64.cr68` | CR68 as found: the strapping unless the BIOS wrote it; bits 3-0 the DRAM timing (our POST writes none of it; a board build may write bits 3-2, issue #435). With our standard ROM its strapped bits are as read at power-on, so the profile keeps no power-on copy (issue #436) |
| `mem.kb` | video memory by VBE 4F00h, in KB; `none` when 4F00h fails |
| `mem.type` | CR36 bits 3-2 by chip: `fpm` (fast page), `edo` (Trio32/64), `edo1` (1-cycle EDO), `edo2` (2-cycle EDO), `sgram`, `reserved` |
| `mclk.khz` | the memory clock from the PLL as the BIOS loaded it (SR10/SR11), (14318 x (M + 2) / (N + 2)) >> R, as S3MCLK and VALIDATE compute it |
| `rom.ours` | `1` when the video ROM (`AA55` at C000:0000) holds our build line, else `0` |
| `end` | `1` |

Exit code 0, 1 when no Trio64-family chip is found or on an unknown option.

Example: `PROFILER > STB765.TXT`. [CONTRIBUTING.md](CONTRIBUTING.md) is the guide for the users and
testers who run it.

The test cards' profiles are kept in `bench/boards/<board>.prf` (8.3 names), the input of
`make bench-roms` ([bios.md](bios.md), "How to build"). Each comes from a PROFILER run or from the
results archive named by `source=` (a key PROFILER does not write; a reader skips it), with our ROM
(`bios=ours`) or, on the 775 boards, the card's own (`bios=vendor`); a value no run shows is
`unknown`. `s3.trio64.cr68` is as read. Any profile builds with `make profile-rom
PROFILE=<file>`. The keys PROFILER never writes are the build's: `build.mclk` (MHz),
`build.overclock=1` above 60 MHz, `build.s3.trio64.mclk_skip=allow` for a clock from 55 to 57 MHz, which only
the ECS VI-940's bench profile has (a project decision, [bios.md](bios.md)), and
`build.s3.trio64.hardcode_cr68=<bits>`, CR68 bits 3-0 as four binary digits written by POST, the
per-board DRAM timing of POST-18 for floating or too short straps (decision CR68-BOARD), which only
the ECS VI-941B's has, `0000` ([getting-started.md](getting-started.md), "Workaround for a rare
hardware issue"; [bios.md](bios.md), "How to build"), and
`build.s3.trio64.sra7=on|off`, SRA bit 7 on or off in place of the default (on, POST-20): off, a departure from POST-20, for a card with glitches above 55 MHz (no bench profile
has it; [bios.md](bios.md), "How to build").

### VGALOG

A resident logger of INT 10h calls: the mode sets (AH=00h) and VBE 4F01h, 4F02h and 4F06h, written
to `VGALOG.BIN` in the current folder. In memory mode it keeps the calls in RAM until `/D`, which
also works under Windows 9x.

| Option | Meaning |
| --- | --- |
| (none) | install; `VGALOG.BIN` is created new and written as the calls come |
| `/M` | install in memory mode: the last 1024 INT 10h calls in RAM (text and pixel calls only counted) |
| `/M /XL` | as `/M` with a 128 KB ring: the last 4096 calls |
| `/T` | as `/M`, and every VGA and S3 port access of the mode sets (AH=00h, 4F02h). Loaded before Windows 98 it also traces the mode sets the display driver makes through INT 10h (seen on the STB Powergraph 64, issue #313). A traced mode set runs many times slower, a trap after every instruction, so a fault that needs two writes to follow each other quickly shows under `/T` and not at full speed: ROMs before 0.9.13 stopped the Hercules Terminator 64's pixel clock in a traced 103h mode set (issue #320) |
| `/P` | as `/T`, and the port accesses of the program itself for a while after its 4F02h |
| `/W` | as `/M`, and the far calls through the window function (4F01h WinFuncPtr); `/W` is itself memory mode, so `/M` and `/W` together are refused (exit code 1, nothing installed) |
| `/D` | memory mode: write the calls, the trace and the text call counts to `VGALOG.BIN` |
| `/U` | unload: INT 10h put back, `VGALOG.BIN` closed |
| `/H`, `/?`, `/HELP` | the help |

Example:

```
VGALOG /M /XL
VGASHOW /R /S
VGALOG /D
VGALOG /U
```

### VGAREGS

Appends one snapshot of the registers (sequencer, CRTC, graphics controller, PCI) to `VGAREGS.TXT`.
CR45, CR4A and CR4B, and their mirrors from CR80 on, are not read and show as `--`: a read moves the
hardware cursor colour stack. On a Trio64V+, CR6F and CREF are not read either. On the STB Powergraph 64
a read of CR6F leaves CR38 = CR39 = 10h until the next POST, which no restore undoes (issue #267). The
`/V` debug dumps of the other tools skip CR6F on the Trio64V+ too, and the chip lookup reads it only on the
Trio64V2, the one chip that needs it.

On a card without a Trio64-family chip (no Trio64-family PCI device found) VGAREGS reads the standard VGA
registers only: SR00-SR04, CR00-CR18 and GR00-GR08. The rest show as `--`, and it writes no lock
register, because SR08, CR38 and CR39 may mean something else on another chip (issue #269). VGAREGSW
does the same.

With `/M` on a Trio64V+, VGAREGS also reads the Streams Processor registers (issue #314): the 22
that the Trio64V+ data book lists between MM8180 and MM81FC (table A-6). It prints them after `PCI00:`
as an `MMSRC:` line with the address, then four lines `MM8180:`, `MM81A0:`, `MM81C0:` and `MM81E0:` of
eight dwords, with `--------` for the dwords between the registers, which it does not read, and an
`MMFF00:` line, the LPB mode register (data book 22, bit 0 = 1 the LPB on; issue #424), read the same
way, `--------` when not read. It reads
them the way the display driver reaches them, through the new MMIO at BAR0 + 01000000h + offset (data
book 15.3.2, table 15-2; E5008180h for MM8180 on the STB Powergraph 64). Each register is copied as two
words by INT 15h AH=87h, which a memory manager such as EMM386 carries out (the code S3TESTS's
group `765` shares, [src/tools/common/streams.inc](src/tools/common/streams.inc)). For the copies it sets
VESA mode 101h (the enhanced functions on, the video memory kept) and turns on the new MMIO and linear
addressing (CR53 bits 4-3 = 01b, CR58 bit 4 = 1, the chip's PCI power-on state). Then it puts CR58
and CR53 back and sets mode 03h, which clears the screen. Our mode sets write no MM81xx register, so
the values are the ones found. A failed copy shows as `, error xx` on the `MMSRC:` line, with INT 15h's
status. When every copy works but nothing answers at the address, MM81EC reads FFFFFFFFh. That cannot
be a register value: its FIFO allocation 11111b is reserved and must not be programmed (data book
21-13). The `MMSRC:` line then ends in `, no answer (MM81EC FFFFFFFFh)` and every MM81xx dword shows
`--------`, and so does `MMFF00:`. This happened on the STB after "Restart in MS-DOS mode" from Windows 98 (issue #316).
S3TESTS gives an INFO line for this case. The values are what POST, a mode set or a driver left
there; after a power-on several are undefined. They are only meaningful in plain DOS: after boot, after leaving Windows or "Restart in
MS-DOS mode". VGAREGSW does not print these lines.

With `/N` instead (issue #313) VGAREGS reads the same registers as the Windows display driver holds
them, from a windowed DOS box on the Windows 9x desktop while a video overlay is on: the same copies,
but no mode set and no write of CR53 or CR58. The driver keeps the new MMIO and linear addressing on
(CR53 = 08h, CR58 = 11h on the STB Powergraph 64 under the Windows 98 driver, VGAREGSW of 11 December
2026). The `MMSRC:` line then has `, as found` after the address. Windows may show a DOS box virtual
VGA registers, so CR2F may not name the Trio64V+ there: `/N` reads on a Trio64V+ and on any PCI 8811h
whose CR2F chipfind cannot classify (the `PCI00:` line then reads ` n/a`). Whether Windows 98 carries
out INT 15h AH=87h for a DOS box was not known when `/N` was added: a failed copy shows as `, error xx`,
the new MMIO off as `, no answer`. The emulator test `tool.vgaregs.streams_as_found` checks it.

Why not the Trio64-type window (CR53 bits 4-3 = 10b, the registers at A8000h + offset, data book
15.3.1), which DDCREAD uses for MMFF20. On the STB (6 December 2026), in mode 03h it read MMFF20 but
hung the machine at the first read of MM8180. In mode 101h it read them, but 16-bit reads repeated the
low word in the high word, and byte reads gave wrong low bytes (MM81C0 D0C0h against D050h). The new
MMIO gave the data book's power-on values: MM8180-MM8194 0, K1, K2 and the DDA accumulator 0, MM81EC
3000h. The emulator test `tool.vgaregs.streams` checks the lines against a model of the registers.

| Option | Meaning |
| --- | --- |
| `label` | an optional label for the snapshot, up to 60 characters |
| `/M` | on a Trio64V+, the Streams Processor registers as well, through the new MMIO (before the label); sets mode 101h, then mode 03h |
| `/N` | the same registers as the display driver left them, for a windowed DOS box on the Windows desktop: no mode set, CR53 and CR58 not written (before the label) |
| `/H`, `/?`, `/HELP` | the help |

Examples: `VGAREGS before VALIDATE`, `VGAREGS /M after windows`, `VGAREGS /N video zoomed`

### VGAREGSW

The same snapshot as VGAREGS, in the same format, from a Windows 9x console (a Win32 program).

The display driver uses the same index ports (3C4h, 3CEh, 3D4h) on the desktop, and may move an
index between VGAREGSW's index write and its data read; the value read is then another register's.
So VGAREGSW reads the index back after each data read and reads again, at most 8 times, while it no
longer holds the index written (issue #344). Before that fix a `/W` watch on the Hercules Terminator 64
logged changes that never happened, for one sample each: `CRD4 FC->E1` (CR30's value) and CRF1-CRFF
`FF->C0`.

| Option | Meaning |
| --- | --- |
| `label` | an optional label for the snapshot |
| `/W n` | the snapshot, then every register change for `n` seconds, checked every 100 ms |
| `/E` | the graphics engine's state as well, two more lines in each snapshot (below); goes with `/W` |
| `/H`, `/?` | the help |

Examples: `VGAREGSW desktop 1024x768`, `VGAREGSW /W 30 mode switch`, `VGAREGSW /E bad desktop`

With `/E` (issue #342) each snapshot ends in two more lines after `PCI00:`:

```
ENGINE: GP_STAT=0400 SUBSYS_STAT=0000 SR09=80
BEE8RD: 0=0000 1=0000 2=0000 3=0257 4=031F A=0000 E=0000 9AE8=0400 42E8=0000 46E8=0000 D=0000
```

`ENGINE:` gives GP_STAT (9AE8h) and SUBSYS_STAT (42E8h) as found, and SR09. `BEE8RD:` gives the
registers the engine reads back through READ_SEL (BEE8h index Fh = 0, then eleven reads of BEE8h; data
books T32/64 and V+, RD_REG_DT and READ_SEL): BEE8h index 0 (MIN_AXIS_PCNT), 1-4 (the scissors top,
left, bottom, right), A (PIX_CNTL), E (MULT_MISC), then 9AE8h, 42E8h, 46E8h and BEE8h index D
(MULT_MISC2). The MB fields that decide where the engine draws and reads on a 2 MB card are in
MULT_MISC2 (bits 2-0 destination, 6-4 source) and in MULT_MISC (bits 1-0 and 3-2).

What the Hercules Terminator 64 (86C765) read under the Windows 98 driver at 800x600 in 64K colours,
idle (9 December 2026, ten snapshots, issue #342): each BEE8h register comes back with its index in
bits 15-12 (`1=1000`, `E=E000`, `D=D000`), and the scissors at the whole 2 MB (`3=351D`: bottom
1309, the last of 1310 lines of 1600 bytes; `4=431F`: right 799). The value under `9AE8=` is the
last command written (`00B3`, `00F3`, `13B3`, bits 15-13 cleared), not GP_STAT, which read `0400` at
the same time. SUBSYS_STAT read `0470`; the `42E8=` and `46E8=` read-backs `0000`.

Only with the engine registers open (CR40 bit 0 = 1, as a display driver leaves them); otherwise the
line reads `ENGINE: closed (CR40 bit 0 = 0), not read` and no engine port is touched. The Windows 98
driver on the Trio64V+ sets SR09 bit 7 (MMIO only: the engine ignores port I/O while MMIO is on, V+
SR9), so VGAREGSW clears that bit for the reads and puts it back; the driver's MMIO keeps working.
The read-back waits for an idle engine with its FIFO empty (9AE8h bit 9 = 0, bit 10 = 1, at most
1000 reads), else the line says `not read, the engine busy` with the last GP_STAT. Writing READ_SEL
is the only write to the engine.

### NEXTNAME

Names RUNTESTS.BAT's next results archive, `RESULTS\<code>_<nnn>.ZIP`, and writes the name to
`ZIPNAME.BAT` as `set ZIPNAME=RESULTS\764P_004.ZIP` (a .COM program cannot set the environment of
the batch file that runs it, so RUNTESTS runs `ZIPNAME.BAT` with `CALL`). The code is the chip on
the card, found as S3TESTS finds it ([src/tools/common/chip.inc](src/tools/common/chip.inc)):

| Code | Chip |
| --- | --- |
| `764X` | Trio64 with CR2F 20h, the 86C764X (the DSP-3364P card) |
| `764P` | Trio64 with CR2F 02h, the 86C764-P (both 764-P cards) |
| `764` | another Trio64 |
| `765`, `775`, `785` | Trio64V+, Trio64V2/DX, Trio64V2/GX (CR6F bit 0) |
| `732`, `767` | Trio32, Trio64UV+ |
| `3D`, `3D2X` | Trio3D, Trio3D/2X |
| `NONE` | no chip found |

CR2F 20h and 02h are what our cards read (card runs of 25 November 2026), as in S3TESTS's MCLK
board policy; the codes have at most four characters so that the name fits DOS's 8.3 names. `nnn` is
one more than the highest number already in `RESULTS` for that code, `001` when there is none; only
names of exactly that form count. An old `ZIPNAME.BAT` is deleted first. When `RESULTS` already
holds the code's `_999.ZIP`, NEXTNAME writes no `ZIPNAME.BAT` and ends with exit code 1, as it
does when the file cannot be written; else exit code 0. It does not make `RESULTS` (RUNTESTS does).

`/R` is RUNTESTS' gate (issue #502), as WRENCH's: the test run is only for our ROM, so with `/R`
NEXTNAME names nothing and ends with exit code 2 unless the video ROM at C000h is ours: AA55h at
C000:0000 and the build line of our sign-on, `Build reinVGA-<version>-<sha>`, in the image (`romidtx`,
[src/tools/common/romid.inc](src/tools/common/romid.inc), as PROFILER's `rom.ours`). It prints
nothing of any other ROM. Without `/R` the ROM is not looked at, so a run with a board's own BIOS
can still name its archive.

| Option | Meaning |
| --- | --- |
| (none) | find the name, write `ZIPNAME.BAT` |
| `/R` | the same, only when the video ROM is ours; exit code 2 and no `ZIPNAME.BAT` otherwise |
| `/H`, `/?` | the help |

### RUNTESTS.BAT

The test run for a real card. It runs `PROFILER /N` with the label into `PROFILE.TXT` and `S3MCLK`
(the report: the chip, the memory and the memory clock POST left), both before VGALOG is loaded, then VALIDATE, S3TESTS, `VBESHOW /R`, `VGASHOW /R`, `EGASHOW /R`
and `CGASHOW /R`, each with `/V /S` and under `VGALOG /M /XL`, then DDCREAD (no BIOS call, so not
under VGALOG), takes a VGAREGS snapshot before each tool and at the end,
and packs the logs with `ZIP.EXE` (Info-ZIP Zip 3.0 for DOS) into a new archive in the `RESULTS` folder,
which it makes if needed. It writes the names of the files to `ZIPLIST.TXT` and packs them with one
`zip -q -@` call: Zip 3.0 stops with "Zip file structure invalid" when a second call adds to an
archive (run 764p_038 kept only the first six logs). Zip 2.32, used before 20 December 2026, stopped
with Invalid Opcode under FreeDOS. Copy `TOOLS.ZIP`'s files to one folder on the DOS machine and run it there,
optionally with a label naming the card (up to nine words):

```
RUNTESTS DSP-3364P 2MB 70MHz
```

The archive's name comes from NEXTNAME, before any test: the chip code read from the card and a
run number, `RESULTS\764X_001.ZIP` for the first run, then `764X_002.ZIP` and so on, so no run
overwrites an earlier one. The name is printed at the end. The label goes to `CARD.TXT`, so every
results archive says which card it came from. Without a label `CARD.TXT` says `no label` and the
run goes on. RUNTESTS stops before any test when NEXTNAME finds no name (999 reached).
Its first line is the gate (issue #502): `NEXTNAME /R` ends with exit code 2 when the video ROM is
not ours, and RUNTESTS then stops with a message, before it makes `RESULTS` or runs anything else.
The archive holds `VALIDATE.LOG`, `S3TESTS.LOG`, `VBESHOW.LOG`, `VGASHOW.LOG`, `EGASHOW.LOG`,
`CGASHOW.LOG`, their `.DBG` files, `VGAREGS.TXT`, `VGALOG.BIN`, `VGALOG1.BIN` (VALIDATE),
`VGALOG2.BIN` (VBESHOW), `VGALOG3.BIN` (VGASHOW), `VGALOG4.BIN` (EGASHOW), `VGALOG5.BIN` (CGASHOW),
`VGALOG6.BIN` (S3TESTS, which runs right after VALIDATE; the number is the next free one),
`DDCREAD.LOG`, `S3MCLK.LOG`, `PROFILE.TXT` and `CARD.TXT`. `PROFILE.TXT` identifies the run in one
file a program can read: the date, the label, the chip, CR68, the memory, the memory clock and whether
the ROM was ours (issue #431). The `.DBG` files name the ROM that ran
(`D:ENV VROMID=` and the `CRC=` of the `D:ENV ... VROM=` record,
[src/tools/common/vdebug.inc](src/tools/common/vdebug.inc)).

## Requirements

- NASM 3.02: `nasm/nasm-3.02/nasm` if present, else `nasm` from PATH; override with
  `NASM=/path/to/nasm`. The build stops if the assembler is not 3.02.
- `zip`, for `TOOLS.ZIP`.

The tool version printed by every tool is set in `src/tools/common/version.inc`. In a git clone the
Makefile appends the commit the tools were built from, git's 8-digit short SHA of HEAD, with a `+`
when `src/tools` has changes not committed: `VALIDATE 1.0.0-33154bba`. A log then names the build
that wrote it, as the build line of the ROM's sign-on (`Build reinVGA-0.9.19-<sha>`) names the ROM.

## Tests

The emulator suite (`src/emu/tests.py`, `make check`) runs DACDUMP, WRSOAK, DDCREAD, S3MCLK, S3ALIAS, PROFILER, NEXTNAME, VGAREGS, VGAREGSW,
VGASHOW, EGASHOW, CGASHOW, VBESHOW, VGALOG, VALIDATE (`validate.*`) and S3TESTS (`s3tests.*`, one
result per check) against the ROM, with the tools built in `build/` (`--build`).
The generic VGA planar memory operations live in [src/emu/vgaplanar.py](src/emu/vgaplanar.py);
the chip model still owns the window mapping and timing. `model.planar_memory` checks the
read and write modes, masks, latches, wrap and fitted memory limit without a ROM or S3 registers.
[src/emu/vgaregs.py](src/emu/vgaregs.py) handles standard VGA port selection, CRTC write
protection, simple register accesses, attribute index/data and DAC index advancement.
The chip model retains the timing, extended registers and clock-dependent inhibitions.
`model.vga_registers` checks these operations without a ROM or S3 registers.
DDCREAD and the 4F15h test `bios.vbe.ddc` run on the model's DDC lines (`Machine.attach_ddc` with a
`DdcMonitor` in [src/emu/vgaemu.py](src/emu/vgaemu.py), on the Trio64V+, V2 and UV+ models only);
`bios.vbe.ddc` passes on the Trio64V+ model and is an expected failure on the V2 and UV+ models, which this
image does not serve (`CHIP_EXPECTED_FAIL`).

VALIDATE's tests are divided into eight groups, each with a tag (the header of
[src/tools/validate/validate.asm](src/tools/validate/validate.asm)): `post` (ROM checksum), `core`
(the phase 1 BIOS checks), `vgamodes` (the VGA modes and Mode X against the IBM tables), `biosfn`
(the VGA BIOS functions), `vesamodes` (4F00h, the VESA modes), `vesafn` (the VBE functions), `bench`
(the bench observations) and `pass2` (the VGA modes right after a VESA mode). S3TESTS has the
same groups but `biosfn` ([src/tools/s3tests/s3tests.asm](src/tools/s3tests/s3tests.asm)), and two
chip groups, `764` and `765`, for the rules of one chip: on any other chip each is one SKIP line.
VALIDATE has no chip groups: it judges no S3 register (issue #253). `/G
tag[,tag...]` runs only the groups named, setup and cleanup always; each group left out is one SKIP
line. The emulator suite has one test per group of each tool, `validate.<tag>` and
`s3tests.<tag>`, and CI runs each in a process of its own ([src/emu/suite.py](src/emu/suite.py)).
The two tools share their framework ([src/tools/common/toolbox.inc](src/tools/common/toolbox.inc),
[src/tools/common/testkit.mac](src/tools/common/testkit.mac)) and some test routines
([src/tools/validate/vtshared.inc](src/tools/validate/vtshared.inc)).

Every run of VALIDATE or S3TESTS in the suite, whichever test makes it, the fault runs included, is
also checked for its summary and exit code (`tool_summary`, `Machine.on_exit`, issue #331): the
`Passed`, `Failed`, `Warnings`, `Info` and `Skipped` counts and the summary by category equal the
lines the run printed, the exit code is 1 exactly when a line failed, and a run without a summary
printed no result line (exit code 2 after the environment check's error). The test `tool.common.summary`
shows that each of these faults is found. The check found #334: the `Info` total left out the
INFO lines of the chip, memory and timing lines.

Every result line of both tools is also shown to fail (issue #331): `NEG_CONTROLS` in
[src/emu/tests_tool_groups.py](src/emu/tests_tool_groups.py) has a row for each line, a fault of the BIOS and the FAIL or WARN
the line must then give, and the tests `negctl.<tool>.<tag>` run the group once for each fault. The
faults: an INT 10h function made a no-op (every function the ROM offers has one: each, taken away,
fails at least one line), a VBE function that returns 004Fh with nothing done, an S3TESTS `/O`
override after the mode sets (CR12 and CR67 against the VESA mode lines, CR54 against FIFO M, CR13
against `4F07 start`; `4F06 pitch` is not reached by `/O`, as 4F06h writes CR13 after the mode set),
and a few fixtures (the ROM checksum byte, SR10/SR11, the DAC pixel mask). The faults are coarse: they
show that a line can fail, not each of its bits. A few lines have their controls in a test of their own
(`tool.validate.window_b_faults`, `tool.s3tests.window_b_faults`, `tool.s3tests.s3_mode_numbers`, `tool.s3tests.streams_drift`), and two have none, with
the reason: VALIDATE's `Banked window and LFB same memory` (the model has no linear frame buffer) and
S3TESTS's VESA text mode lines (they judge the refresh prediction alone, which the model's clock
always meets). Each `validate.<tag>` and `s3tests.<tag>` test checks that every line it judged has
a control (`<tool>.<tag>.negctl`), so a new line comes with its control. The controls found #350:
VALIDATE crashed when AH=13h failed on page 1.

## CI

GitHub Actions (`.github/workflows/build.yml`) builds the tools on every pull request (the `tools`
job, [CI.md](CI.md)) and publishes them as the `tools-<version>-<shortsha>.zip` artifact
(`build/TOOLS.ZIP`, uploaded as the file itself); NASM 3.02 comes from the `ci_files` release. The
`emu-suite` job then runs the emulator suite on the tools from that zip (see [bios.md](bios.md) "CI").
