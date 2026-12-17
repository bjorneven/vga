# src/rom: rules for the video BIOS source

Project-wide rules, including the hard rules for the ROM, are in [../../AGENTS.md](../../AGENTS.md).
The assembly and speed rules:

@../assembly.md

## ROM source

The ROM is a clean-room work, and its source has to show that. Readability and simplicity come
before speed and size there.

- The comments prove that the ROM rests on clean-room information alone, so a reader or leak
  reviewer can check each choice. Every comment that explains why the code does something, and
  every value or register sequence, cites its clean-side source:
  - first the clean-room rule: the S3 facts of [cleanroom-facts/s3/](../../cleanroom-facts/s3/)
    (chip rules `T64-...`, `PLL-n`, `REG-n`, and the S3 rules of specs A, B, C and E) or the
    general facts of [cleanroom-facts/common/](../../cleanroom-facts/common/): the generic VGA BIOS
    rules of [bios-rules.md](../../cleanroom-facts/common/bios-rules.md) (`Bxx-n`, `BDA-n`,
    `TAB-n`, `MODE-1` to `MODE-28`) and the general rules of the specs (spec A `POST-n`, `ROM-n`;
    spec B `MODE-101` and up; spec C `VBE-n`; each spec is split in two, a rule ID lives in one
    half); checked to exist there;
  - then, where it helps the reader verify, the allowlisted public source the rule rests on, by
    section, table or register (`T32/64 11.1`, `PCI 2.3 6.3.1.2`, `Ferraro 11.13.7`, `RBIL`,
    `VBE12 n`, `DMT`, `VGATEST`);
  - or "project choice" with the reason, or the decision or question (`Q-yyyy-mm-dd-n`) where no
    source settles it.

  Give enough to look it up and follow the code: the ID, the section, the register and bit
  names, and in a few words what the rule requires. Don't copy paragraphs, tables or register
  descriptions from the rules or the sources. The citation legend and the provenance statement
  are at the top of [vga/rom.asm](vga/rom.asm); keep them current, and add a source to the
  legend only if [readings.md](../../cleanroom-facts/common/cleanroom/readings.md) or the allowlist
  names it.
- Nothing comes from a vendor BIOS: no code, tables, strings, labels, routine structure or comments
  from a vendor ROM, its disassembly or its source. Neither the source nor the image names a BIOS
  vendor (rule ROM-10); the chip maker and the chip ("S3", "Trio64") may be named. A system BIOS
  seen on a real board is described by what it does, not by its maker.
- Help the reader who has not written an option ROM or a VGA BIOS before: a short note at the top
  of a file or routine on what is going on and where to read about it (a chapter or section of
  PCI 2.3, the S3 data book, Ferraro, RBIL or the IBM reference). Point to the book; do not repeat
  it beyond the minimum needed to follow the code.
- Use the names in [vga/defs.inc](vga/defs.inc) (ports, BIOS data area fields, the INT 10h
  caller frame `[bp+CALLER_xx]`, the `SET_CR`/`MOD_CR`/`SET_SR`/`MOD_SR` macros) instead of bare
  numbers.
- One topic per file: the main file ([vga/rom.asm](vga/rom.asm)) holds the header, the init outline and the include list,
  and its file map lists every file; the files of a topic are in a folder (`hw/`, `post/`,
  `mode/`, `palette/`, `font/`, `text/`, `gfx/`, `info/`, `state/`, `vbe/`, `tables/`), and the
  topic folders sit inside the folder of their layer ("Layers" below). Each
  `.inc` file starts with its path, what it holds and the sources it rests on. A file that grows
  past about 400 lines and holds more than one topic is split at its topic seams. A new INT 10h
  function goes into the file of its group and into `int10_table` ([vga/int10.inc](vga/int10.inc)).
- The image layout is fixed and stays so (owner's decision): the code from offset 0, then the one
  block of free space (00h), then the mode data (the `modedata` section: the mode tables and the
  published tables of tables/), and the fonts last, ending at 7FFFh. New code goes in `.text`, new
  mode data in `modedata`, a new font in `fonts`; nothing goes after the fonts, and the free
  space stays one block between the code and the mode data. The sections are set at the top of
  [vga/rom.asm](vga/rom.asm), and build.py prints the free space after each build.
- Shared routines: code that two or more places repeat, or nearly repeat with a parameter, goes
  into one routine when that saves space and reads at least as well; a routine with no caller is
  removed, and one left with a single short caller is folded back into it. The hot paths
  (character output, scrolling, the per-pixel and per-line loops) call no new routine inside
  their loops: a shared routine is called once per call or per block there, not per line.
- A jump table ends with `dw 0`, so `src/emu/codemap.py` sees where it ends when it has to guess the
  code of an image without a listing (`make coverage` takes the code from the NASM listing).

## Layers: generic, family, chip

The ROM is built once per chip (86c764, 86c765, each at three memory clocks, _m50, _m55 and _m60; later
the 86C775 and chips of other vendors) from one source. Every piece of code belongs to one of three layers, from the most
general to the most specific. There is no vendor layer: nothing is shared between families.

| Layer | Holds | Where | Rests on |
| --- | --- | --- | --- |
| generic | what any VGA does, and the VBE frame: INT 10h, BIOS data, standard modes, fonts, text and pixel output, the VBE functions' checks and blocks, the DDC2B protocol | `vga/` | `Bxx`, `BDA`, `TAB`, `MODE-1` to `MODE-28`, `VBE-n`; IBM, Ferraro, VGADOC, RBIL, VBE, I2C |
| family | all the vendor's code the family's book gives for every chip: POST, unlock, chip ID, clocks, banking, extended CRTC, display FIFO, graphics engine, memory sizing | `s3-trio64/` | T32/64 and the spec rows built on it |
| chip | what one chip, or some chips, of the family do differently | profile values, `%if HAS_x` in family files, files of their own | the chip's book (db018) and its spec rows |

**Where code goes**

- In the most general layer that covers every chip using it. What the code relies on decides,
  not which images need it today, and not a citation's ID (POST-46 is an 86C765 row). A generic
  file may cite a chip's book for how a VGA register behaves there (CR22 in vga/state/hwstate.inc).
- Generic code touches no register or port the IBM VGA lacks: on the Trio64 CR2D and up, SR08
  and up, 46E8h, 4AE8h and the engine (CR22, CR24, CR26 are the VGA's). It calls a hook. The
  access macros and helpers (`SET_CR`, `cr_get`, ...) are generic.
- A fact of the family that generic code needs is a family value, not a number in generic code:
  `DAC_BITS` (6, the Trio64's LUT width) for 4F08h and the VbeInfoBlock.
- A chip difference takes the first form that fits: (1) a value in the profile or a table row;
  (2) a `%if HAS_x` of at most about 6 lines in the family file, citing each branch; (3) a file
  named after its capability, in the chip folder (`s3-trio64/765/ddcserial.inc`) while one chip
  has it and in the family folder, under the same name, once a second chip has it. Never two
  copies.
- An image never branches on the chip to choose a behaviour. Chips of a family can share a PCI
  ID (5333:8811 for the 764 and the 765), so an image may boot on another chip of its family; a
  chip-only feature that could misbehave there checks `ext_chip_match` (the chip's IDs are
  profile values) and acts as if its capability were 0 when it fails. Runtime tests are
  otherwise for what varies between the boards of one image (setup register, memory).
- Each `.inc` header has a `Layer:` line after its path (`Layer: generic`,
  `Layer: S3 Trio64 family`, `Layer: 86C765`); the main file's file map groups files by layer.
  A file that still holds more than one layer says `Layer: mixed`, until it is split.

**How an image is put together**

- The profile `s3-trio64/<code>.inc` is the one source of what differs by chip: it `%define`s
  every capability and the chip's values (the PCI IDs of the PCIR header and `post_pci`, the IDs
  `ext_chip_match` compares). `src/rom/chips.py` reads those lines into a typed record for the
  Python side: build.py, vesaparm.py, the emulator tests and `make layers`. Nothing else decides
  by chip number (no `%if`/`%ifdef` on a chip, no `chip == "765"`).
- build.py passes `-DPROFILE="s3-trio64/765.inc"`. The generic main file includes it first,
  never naming a family folder; besides the `%define`s, its macros
  `chip_code` (family and chip code, expanded in `.text` after the generic code) and `chip_data`
  (the family's mode data, in `modedata`; the fonts stay last) bring the family in.
- Capabilities are `HAS_x`, 0 or 1, tested with `%if HAS_x` / `%if HAS_x == 0`, never `%ifdef`.
  Generic ones (in `vga/hooks.inc`; `HAS_DDC`: the family provides the DDC hooks, else
  `vga/vbe/ddcnone.inc` answers 4F15h) are tested by generic code; a family's own (in
  `s3-trio64/hooks.inc`; `HAS_DDC_SERIAL`, `HAS_EDO1`, `HAS_4MB_EDO`, `HAS_3C3_WAKE`,
  `HAS_STREAMS`, `HAS_FIFO_M_MCLK`) only by its code, with `%error` where one needs a generic one. Every
  profile defines all of them.
- `vga/hooks.inc` is the contract: every routine generic code calls in a family, with its in,
  out and kept registers. Every family provides every hook (those of a generic capability where
  the profile sets it). A hook is a plain near call under the hot-path rules above: none per
  pixel, character or line; a bank hook only on a bank change.
- `make layers` checks these rules (the first step of the move, in the refactor-video-rom
  skill), and a
  change is checked on every image it reaches: generic code on all, family code on the family's,
  chip code on that chip's.

**The same thing has the same name**

- Every layer has the same topic folders (`hw/`, `post/`, `mode/`, `gfx/`, `vbe/`, ...), and
  files that share one job between layers have the same name (`vga/mode/clear.inc`, the CPU
  clear; `s3-trio64/mode/clear.inc`, the engine clear).
- Every routine generic code calls in a family is `chip_<task>`, one name in every family;
  nothing else starts with `chip_`. Family routines are named for their task, with `ext_` for
  the extension registers or the topic (`ext_unlock`, `mem_size`), never the vendor, the chip
  or `vga_`. The same task has the same name in two families, and two chips' versions of one
  routine the same label.
- One `HAS_x` name per capability in every family; profile `<code>.inc` and chip folder
  `<code>/` by the NEXTNAME chip code ([tools.md](../../tools.md)); one name per register in a
  family, after the data book's.

**What the move taught** (issue #307)

- A hook is a near call; most cost 3 to 10 bytes where they replace code in place. The whole move
  cost 99 bytes in the 86c764 image and 131 in the 86c765 image; a split that needs a hook per line or per
  bit belongs inside the family instead (`chip_clear_vram` takes the whole VESA clear,
  `chip_window` the whole bank set and get).
- Where generic code and the family share a frame (the VESA output, 4F15h), the generic locals
  come first and the family's below a `*_CHIP` mark; the size of the family's part is a family
  value, so the frame and the stack stay as they were.
- A family routine may call a hook of its own family (`chip_post` runs `chip_video_on`).
- A refactor is checked by `make rom-compare BASE=<ref>`: the writes to the registers in their
  order too, not only the state they leave (issue #220 was an order of a mode set's steps).

## Rules from card runs

What the cards showed that the data book and the emulators do not; each comes with its issue.

- The horizontal blank ends before the line's last character clock: End Horizontal Blank (CR03
  bits 4-0, CR05 bit 7) at HT - 2 or earlier, never HT - 1. On the 764-P a blank end of HT - 1
  never matched, so blanking ran on into the next line and the left of every line stayed black;
  86Box and our emulator show the picture whole either way, so only a card run catches it. Every
  standard mode ends at HT - 2 (VGATEST). Leave CR5D bit 3 (blank + 64) at 0: on the card it
  blacked or darkened the screen. Issue #50; the dirty side made both rules from it: MODE-112
  (the blank ends at HT - 2) and MODE-113 (CR5D bits 3 and 5 stay 0) in
  [spec-b-modeset.md](../../cleanroom-facts/s3/cleanroom/spec-b-modeset.md).
- The vertical blank ends before the frame's last line: End Vertical Blank (CR16) at the low 8 bits
  of VT - 2, never VT - 1. On the DSP-3364P (86C764X) a blank end of
  VT - 1 in 103h, 105h and 114h (800x600 and 1024x768) was not met: blanking ran on into the next
  frame until the line counter's low 8 bits came round to CR16, a black band at the top of the
  screen, the same under the Windows 98 S3 driver (it sets its modes through 4F02h). `VBESHOW mode
  /O CR16=` with VT - 2 showed the whole picture. 101h and 111h (640x480) showed it whole either
  way. Issue #152; sent to the dirty side as Q-2026-11-26-1, which made MODE-115 (CR16 at VT - 2,
  decision VBLANK-2) in [spec-b-modeset.md](../../cleanroom-facts/s3/cleanroom/spec-b-modeset.md).
- The display FIFO fetch start CR3B (with CR34 bit 4 on) lies past the blank start: CR00 - 5
  (MODE-134), but at least CR02 + 4. In 10Fh, whose 50-character line puts CR00 - 5 on the blank
  start itself (CR02 = CR3B = 28h), the 764X and the 764-P showed the first FIFO's worth of each
  line again and again across the screen (128 bytes on 2 MB, 64 on 1 MB); `VBESHOW 10F /O CR3B=`
  2Ah, 2Ch, 2Fh and `/O CR34=00` showed the whole picture, 20h (before the display end) did not.
  86Box and our emulator do not model the FIFO, so only a card run catches it. Issue #165; sent to
  the dirty side as Q-2026-11-27-2.
- A board can choose 3C3h as the chip's setup register. The data book gives CR65 = 00h at
  power-on (setup register 46E8h), but the DSP-3364P (86C764X PnP) comes up with CR65 = 04h: the
  46E8h wake-up reaches nothing, every VGA port and B800h read FFh, and the picture stays black
  although the ROM runs. 3C3h = 01h wakes it. PCI does not move these ports; CR65 bit 2 is the
  only choice. `chip_video_on` ([s3-trio64/hw/ext.inc](s3-trio64/hw/ext.inc)) writes 46E8h, tests the sequencer index and writes 3C3h
  only when the chip does not answer. The emulator models such a board with
  `Machine.setup_3c3` (rom_test `wake3c3`). Issue #58. The 86c765 images (the Trio64V+) also write 3C3h = 01h
  after the unlock, whatever the chip answered (POST-46, `post_wake` in [s3-trio64/post/chip.inc](s3-trio64/post/chip.inc), rom_test `vplus`).
- No text mode above 40 MHz. The data book asks for CR31 bit 6 (high speed text font fetch)
  and CR3A bit 5 above 40 MHz (T64-CLK-2). On the DSP-3364P, 132-column text at 41.5 MHz with
  CR31 bit 6 on locked up the machine soon after the mode set (at the latest at the next write to
  video memory or mode set); with it off the text was garbled (issue #98), so 109h-10Ch were held
  back (`HELD` in [vesaparm.py](vesaparm.py)). They now run at 39.375 MHz with both bits 0, as spec
  C open question 18 (Q-2026-11-24-5) answers; `bios.vbe.modes` checks it (issue #232).
- The planar VESA modes (102h, 104h) keep the IBM mapping: CR31 = 05h (bit 2, the 16-bit VGA
  memory path, as in the standard modes, issue #186), bit 3 (the enhanced mapping) and bit 6 (high
  speed text font fetch) off, with the bank in CR6A = bank x 4. With bit
  3 on (ROM 0.1.17, after reading VGADOC S3.TXT CR31 bit 3 "Set to enable access to video memory
  above 256k") the window wrapped at 256 KB of memory whatever the bank register; CR31 = 01h
  reached every bank (VALIDATE /V D:PPV, late and early 764-P). Bit 6 does the same: with CR31 =
  41h (the ROM before 0.1.17, bit 6 from the 40 MHz rule) every bank aliased on the early 764-P and
  the 764X, and on the early 764-P the probe's 41h aliased where 01h reached every bank. The data
  book says none of this. The emulator wraps the planar window at 256 KB while bit 3 or bit 6 is
  1. Issue #99.
- A mode set writes every S3 register a display driver leaves on that breaks our modes, not only
  those the spec lists, with POST's value. Windows 98's S3 driver leaves CR45 = 01h (hardware
  cursor, #149) and CR53 = 10h (memory-mapped I/O). With CR53 bit 4 on, writes to A0000h-A7FFFh
  go to the graphics engine (T32/64 13.3.1), so mode 3's font load never reached plane 2: after
  "Restart in MS-DOS mode" every cell showed the same striped glyph, on the 764X and the 764-P,
  from 16 and 32 bits a pixel. Clearing CR53 with DEBUG before `mode co80` gave a clean prompt
  (VGAREGS on the 764X: CR53 10h before, 00h after). 86Box loads the font either way, so only a
  card run shows it; the emulator turns the A0000h window off while CR53 bit 4 or 4AE8h bit 5 is
  1 (rom_test `int10_cr53`). Issue #153. POST turns it off too, before the memory test
  (`post_mmio_off`, [s3-trio64/post/s3state.inc](s3-trio64/post/s3state.inc)): a warm boot reaches POST before any
  mode set, and with it on no size held and a 2 MB card got the 1 MB code (rom_test `memsize`,
  issue #330).
- The display FIFO M (CR54 bits 7-3) of a VESA mode is checked with drawing traffic, not on a still
  picture. MODE-136's M = 31 and its 9 + 2M MCLK method passed `VBESHOW` on the cards but streaked
  under Windows 98 when the mouse moved, on every 764 card, worst on the 1 MB VI-940 (32-bit bus,
  64-byte FIFO, the slowest DRAM straps). M is now the bound for an entry cycle of 9 MCLKs on each
  of the M + 1 cycles (T32/64 7.4, "6-9 MCLKs") within the time the installed memory's FIFO lasts,
  so two values a mode (the 1 MB one in ext_modes, rom_test `vbe_fifo_m`), at the MCLK of the build
  (MODE-137): build.py writes s3-trio64/vbe/vesaregs.inc for its `--mclk` (tests.py `rom.image.mclk_build`). Test builds on the cards: at the
  bound clean, above it streaks. Issue #156; a measured M is planned in #157; Q-2026-11-26-2.
  Video playback writes harder than the desktop: in Windows Media Player at 800x600x16 the 1 MB
  VI-940 streaked at the bound's M = 3 (MPG much more than AVI) and was acceptable at 2 (issue
  #254); the 2 MB cards and the other modes were clean. 111h (640x480x16) streaked there at the
  bound's M = 6 and at 5 (issue #305). Those runs were at 54.89 MHz, and up to ROM 0.9.22 114h took
  M = 2 and 111h M = 4 with 1 MB, below the bound (issues #284, #305, #366). From 0.9.23 the default
  MCLK is 50.11 MHz, as on the Trio64V+ for issue #378, and every mode and memory size takes
  MODE-137's bound, with no exception (owner, 13 December 2026).
  The 86c765 images write one value in every mode, VGA and VESA, with every memory size:
  CR54 = 30h, M = 6 MCLKs in the Trio64V+'s units (CR54 bit 2 the sixth bit, db018 CR54, 7.5;
  MODE-153, decision VP-FIFO-2; issue #364), the value both V+ boards read with their own BIOSes.
  On the V+ the streams FIFO thresholds, not M, keep the display from running dry (V+ 7.5); POST
  writes MM81EC = 00003000h (next rule). From 0.9.10 to 0.9.17 the image wrote the Trio64's bound
  in MCLKs, up to 63 (issue #293). Windows 98 under load with 30h: clean on the Hercules (2 MB);
  the STB (1 MB) is #308.
- No mode set writes the Trio64V+ streams FIFO register MM81EC; POST writes it once
  (`post_streams` in [s3-trio64/post/s3state.inc](s3-trio64/post/s3state.inc)), as POST-49 and MODE-153 have it
  since decision VP-FIFO-5 (15 December 2026, the answer to Q-2026-12-12-2). ROM 0.9.18 wrote it in every mode
  set, as MODE-153 then asked (#364, decision VP-FIFO-4): one 32-bit write of 00003000h through the A8000h MMIO window. On
  the STB Powergraph 64 (1 MB) Windows 98 then locked hard at the login (keyboard dead), and a
  second after it with the write moved after CR67, CR54 and CR60 and the engine idle. With the
  write at POST only, or none, Windows logged in; the Hercules and the VI-940 never locked.
  DOS (RUNTESTS, the 4F10h tests) never showed it: only a mode set made under the Windows
  display driver does. Found with test images on the card (w365a-e on the share, 13 December
  2026). Issue #372, the evidence of VP-FIFO-5.
- POST restarts the pixel clock PLL. On the Hercules Terminator 64 (86C765) the DCLK PLL does not
  run after some power-ons, on every ROM up to 0.8.0: the picture stays black with sync, 3DAh does
  not change (VALIDATE measures 0.0 Hz in every mode), AR00-AR0F read 00h and the DAC reads 3Fh
  and takes no write, while every register a program reads equals a good boot's and video memory
  and the graphics engine (MCLK) work (run 765_007). Loading a new frequency does not start it;
  waits before the first palette writes (0.7.5) and the DAC mask before them did not help. A
  power-down and power-up of the PLL (SR14 bit 0, "for S3 test purposes only"), typed in DEBUG on
  a black boot, brought the picture back, and a test ROM with it gave the picture on 10 of 10 cold
  boots there (765_008), with the VI-940 as a control (764p_013). We found it from the data books
  (V+ SR14 and SR18, the only clock and RAMDAC controls besides RESET, V+ 5 and 9.2) and bench tests
  on the card with our own ROM only: its VALIDATE and VGAREGS logs on good and black boots, test
  ROMs that ruled causes out, then the SR14 bit typed in DEBUG. `post_dclk_pll`
  ([s3-trio64/post/chip.inc](s3-trio64/post/chip.inc)) does it on every chip (owner); the emulator models such a board
  with `Machine.dclk_dead` (rom_test `dclk_pll`). Issue #182.
- The pixel clock PLL never runs on an invalid SR12/SR13. With SR15 bit 1 = 1 a MISC write with
  clock select 11b loads SR12/SR13 into the PLL (T64-PLL-1, POST-24). The VESA mode set wrote MISC
  before the mode's SR12/SR13, so the PLL ran for a moment on what they held, after POST 00h/00h
  (N = 0, a VCO of about 14 MHz). At full speed that lasted microseconds; single-stepped by
  `VGALOG /T` (DOS, or Windows 98 with it in AUTOEXEC.BAT) it stopped the Hercules Terminator 64's
  PLL on almost every 103h mode set: no sync, the monitor's LED amber, and in Windows the machine
  frozen, until the next POST (as #182). The STB Powergraph 64 never showed it. Found with test ROMs
  on the card: one per suspect change since the last good Windows run, then `VGALOG /T` and
  `VBESHOW 103` in plain DOS, then POST writing a valid SR12/SR13 (the picture on every try). Now
  POST writes 61h/28h there (25.057 MHz, not loaded while MISC selects a fixed clock), and
  `load_dclk` ([s3-trio64/mode/s3regs.inc](s3-trio64/mode/s3regs.inc)) writes the mode's own SR12/SR13 before MISC in
  every VESA mode set (MODE-121's order), whatever a program left there; rom_test `dclk_load`.
  Issue #320.
- The mode set touches the graphics engine first (4AE8h, the 9AE8h idle wait, CR40), before MISC
  and the other registers. Under Windows 98 the full-screen DOS box switch calls AX=0083h, and on
  the Trio64V+ (the STB and the Hercules) MISC read Windows' 2Fh (its 40 MHz clock in SR12/SR13)
  and CR58 its 12h again from our 4AE8h/9AE8h step on: with the step last, mode 03h ran on
  Windows' clock and the monitor said "signal out of range" (VGALOG `/T` loaded before Windows).
  The data book has no such effect, so it is the Windows driver's doing; the 764 cards, with their
  own driver, never showed it. With the step first the full-screen box shows the text on the STB.
  A V+ only route (CR66 bit 0, the book's duplicate of 4AE8h bit 0, and no 9AE8h wait) left the
  picture black from Windows startup on. The emulator models the driver with `r['putback']`
  (tests.py `bios.mode.driver_putback`). Issue #220.
- Trying a register value on a card before changing the ROM: `VBESHOW mode /S /O CRxx=yy`. For
  CR00-CR07 VBESHOW lifts the CR11 bit 7 lock for the write (issue #52; before that fix the chip
  dropped the write without a sign). Confirm an override took effect with `/V`
  (`VBESHOW.DBG` dumps the registers) before reading the picture as a result.

## ROM version

The ROM version is a.b.c, `VERSION` in [build.py](build.py). The sign-on shows it on its first
line, and on its last the build: `reinVGA-<a.b.c>-<short SHA of the last commit that changed
src/rom>`, the build number being the SHA. Both are padded with spaces to a fixed width.

- a and b are the owner's: never change them. An agent never sets them, not even to reset c.
- c goes up by one in every pull request that changes anything in src/rom but its Markdown files:
  run `make rom-bump` once in the branch and commit the change with the rest. CI fails a pull
  request that changes src/rom, the .md files apart, with the version of its base. A change to
  the notes alone (this file, say) keeps the version (owner's decision, PR #53).
- Two open pull requests may bump to the same c; the one merged second then conflicts on the
  `VERSION` line. Rebase it on main and run `make rom-bump` again.
