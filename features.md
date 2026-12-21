# Features

reinVGA is an open source video BIOS for PCI graphics cards with the S3 Trio64 and Trio64V+ chips,
with DOS tools that test a video BIOS on a real card. This page describes what the ROM and the
tools do. For details, see [bios.md](bios.md) and [tools.md](tools.md).

## Chips

Six ROM images, one source: `86c764_m50.vbi`, `_m55` and `_m60` for the Trio64 cards (86C764-P,
86C764X) and `86c765_m50.vbi`, `_m55` and `_m60` for the Trio64V+ cards (86C765), each chip's at a
50.11, 54.89 and 59.96 MHz memory clock. The chips share the PCI IDs 5333:8811, and the ROM tells them 
apart by their revision register (CR2F). The 765 image adds VBE/DDC.

| Chip | ROM | Tools | Test cards |
| --- | --- | --- | --- |
| 86C764-P, Trio64 | Yes | Yes | ECS VI-941B (2 MB), two ECS VI-940 (1 MB) |
| 86C764X, Trio64 PnP | Yes | Yes | ExpertColor DSP-3364P (2 MB) |
| 86C765, Trio64V+ | Yes | Yes | STB Powergraph 64 (1 MB), Hercules Terminator 64 (2 MB) |
| 86C775, Trio64V2/DX (86C785 GX) | No | Yes | Gainward GW503A, ST775C |
| 86C732 Trio32, 86C767 Trio64UV+ | No, no card to test on | Found and named | none |

All three supported chips get the same features, apart from VBE/DDC (4F15h), which only the 765
image has. The few places where the ROM acts differently by
chip are noted below.

## The ROM (the bios)

- Very good compatibility with MSDOS games. 

- Good [performance](performance.md).

- VGA, EGA, CGA, MGA, VBE 1.2 supported. 

- Compatible with all 600+ DOS-games tried.

- Supports different memory speeds. 

- A ROM for one card, built from its PROFILER profile: that board's memory clock and, for a board
  whose DRAM timing straps float, a fixed CR68 timing (`make profile-rom`, `make bench-roms`;
  [getting-started.md](getting-started.md), "A ROM for your card").

- 2-MCLK CPU writes (SRA bit 7) at every memory clock, which cures pixel errors at 57 MHz and above;
  a build option turns them off for a card that shows glitches with them on.

- The VESA Advanced Feature Connector (VAFC) on the Trio64V+, 765 image only. Untested: no device has
  been on the connector yet. POST turns the LPB feature connector on (SRD bits 1-0 = 11b) and every
  mode keeps it on, so the connector should carry the picture of every mode with a pixel clock of
  37.5 MHz or less, the VAFC maximum: 100h, 101h, 108h, 10Dh-112h and all the standard modes. The
  faster modes (102h-105h, 107h, 109h-10Ch, 113h-117h) are out of the connector's range, though it
  stays on there too ([bios.md](bios.md), "POST"; issue #387).


No support for: 

- Monochrome monitors (not planned)
- Vbe2 
- Vbe3 (not feasible)
- The VESA Advanced Feature Connector on the Trio64 (764 image)


### Standard VGA modes

All of 00h-13h at the IBM timings: text at 200, 350 and 400 lines, monochrome 07h, CGA 04h-06h,
EGA 0Dh-10h, and 11h, 12h and 13h. AH=11h gives 43 and 50 line text.

### INT 10h functions

| AH | Function | Notes |
| --- | --- | --- |
| 00h, 0Fh | Set and get mode | |
| 01h-03h | Cursor shape and position | Cursor emulation at every character height |
| 04h | Light pen | Reports no light pen |
| 05h | Active page | |
| 06h, 07h | Scroll window | Text and graphics modes |
| 08h-0Ah | Read and write character | Text and graphics modes |
| 0Bh | CGA palette | |
| 0Ch, 0Dh | Write and read pixel | |
| 0Eh, 13h | Teletype, write string | Text and graphics modes |
| 10h | Palette registers and DAC | The block transfers of the DAC (AL=12h, 17h, 1Bh) turn the screen off while they run; AL=10h and 12h store grey with a monochrome display too |
| 11h | Fonts | 8x8, 8x14 and 8x16 fonts, 9-dot alternates |
| 12h | Alternate select | BL=10h, 20h (print screen), 30h-36h; BL=35h switches the display through 46E8h and 3C3h |
| 1Ah | Display combination | Get and set, IBM's 16-entry table |
| 1Bh | Functionality and state | |
| 1Ch | Save and restore video state | |
| 4Fh | VESA BIOS Extension 1.2 | Below |

Any other function returns with every register unchanged.

### VESA BIOS Extension 1.2

| Function | Notes |
| --- | --- |
| 4F00h | Controller information, VBE version 1.2 |
| 4F01h | Mode information |
| 4F02h | Set mode, with or without clearing video memory |
| 4F03h | Current mode |
| 4F04h | Save and restore state: the AH=1Ch classes and the S3 registers |
| 4F05h | Window A bank, also through the far window function |
| 4F06h | Logical scan line length |
| 4F07h | Display start anywhere in the 20-bit start address, past the installed memory too |
| 4F08h | DAC width, always 6 bits |
| 4F10h | VBE/PM 1.0: standby, suspend and off by stopping the sync signals (SR0D); every mode set runs them again |
| 4F15h | VBE/DDC: with the 86c765 images on a Trio64V+, the monitor's EDID over DDC2B (BL=00h reports DDC2, BL=01h reads block 0); on a Trio64, whose boards have no DDC lines, answers as a board without them |

Not supported: VBE 2.0 and later (no linear frame buffer, no 4F09h or 4F0Ah), and Reduced On in
VBE/PM (a flat panel state).

### VESA modes

23 modes, at 60 Hz VESA DMT timings, the IBM 400-line 70 Hz timing, or a 70 Hz line of our own
for 132 columns:

| Mode | Picture | Colours | Memory |
| --- | --- | --- | --- |
| 100h | 640x400 | 256 | 1 MB |
| 101h | 640x480 | 256 | 1 MB |
| 102h | 800x600 | 16 | 1 MB |
| 103h | 800x600 | 256 | 1 MB |
| 104h | 1024x768 | 16 | 1 MB |
| 105h | 1024x768 | 256 | 1 MB |
| 107h | 1280x1024 | 256 | 2 MB |
| 108h | 80x60 text | 16 | 1 MB |
| 109h-10Ch | 132x25, 132x43, 132x50, 132x60 text | 16 | 1 MB |
| 10Dh-10Fh | 320x200 | 32K, 64K, 16.8M | 1 MB |
| 110h, 111h | 640x480 | 32K, 64K | 1 MB |
| 112h | 640x480 | 16.8M | 2 MB |
| 113h, 114h | 800x600 | 32K, 64K | 1 MB |
| 115h | 800x600 | 16.8M | 2 MB |
| 116h, 117h | 1024x768 | 32K, 64K | 2 MB |

Not offered: 106h and 118h-11Bh, whose pixel clocks are above the chip's limit. A mode that needs
2 MB is listed on a 1 MB card, marked as not supported, and cannot be set. On the Trio64 the display
FIFO is set for each mode and the build's memory clock. The Trio64V+ uses one display FIFO setting
in every mode, and POST puts its streams FIFO back as after power-on.

Each mode also has an AH=00h number of its own; 49h and 4Bh set 101h and 103h, as some games' S3
drivers expect. 4F02h takes these numbers too, and the S3 numbers 0201h and 0203h as 0101h and
0103h.

### Output in VESA modes and the graphics engine

- The BIOS text and pixel calls (AH=06h-0Eh, 13h) work in every VESA mode except 104h: the text
  modes, 102h, the 256-colour modes and the direct colour modes. So DOS output can be seen there.
  In 104h the mode information says the calls are not supported, as VBE 1.2 allows.
- The graphics engine clears video memory at a VESA mode set and moves the lines of a scroll in
  the 256-colour and direct colour modes. If the engine does not finish a clear, the CPU clears
  instead. A scroll the engine cannot do is left undone, and the text is drawn over the old lines:
  when the engine does not finish (it is reset), when the line width after 4F06h fits no engine
  width, or when the window reaches past video memory.

## The tools

DOS programs for a 386 or later. Each runs with any VGA BIOS, a card's own ROM included, and on
every chip in "Chips", and names the chip it finds. Details and options: [tools.md](tools.md).

| Tool | What it does |
| --- | --- |
| VALIDATE | Tests a video BIOS against public sources, using only the standard VGA registers, INT 10h and VBE: every VGA mode against the IBM reference, the BIOS functions, every VESA mode and VBE function, and the BIOS text and pixel calls in VESA modes. One PASS, FAIL, WARN, INFO or SKIP line per test |
| S3TESTS | Tests an S3 Trio64-family BIOS against the chip data books: chip ID, memory clock and type, the S3 registers in every VGA and VESA mode, clocks and memory mapping, the S3 side of the VBE functions, a video memory test and the graphics engine fill speed; with `/V` a probe of the board's DDC wiring, and register overrides for bench runs (`/O`) |
| VBESHOW | Shows each VESA mode the BIOS lists with a frame and a pattern, and measures its refresh, line frequency and total lines. One mode, every mode in turn, or interactive; register overrides (`/O`) and an LCD phase pattern (`/L`) |
| VGASHOW, EGASHOW, CGASHOW | The same for the standard modes 00h-13h, grouped by adapter: 400-line text and 11h-13h, 350-line text and 0Dh-10h, 200-line text and 04h-06h |
| DACDUMP | Prints the miscellaneous output register and the 256 DAC entries |
| VGALOG | Resident INT 10h logger: mode sets and VBE calls, to a file or a RAM ring, with optional port traces of mode sets and window function calls |
| VGAREGS | Appends a snapshot of the sequencer, CRTC, graphics controller and PCI registers to `VGAREGS.TXT` |
| VGAREGSW | The same snapshot from a Windows 9x console, and a watch of register changes over time |
| DDCREAD | Reads a DDC2 monitor's EDID through the serial port register MMFF20 of a Trio64V+, V2 or UV+, without a BIOS call |
| S3MCLK | Shows, sets or tests the memory clock (SR10/SR11): the report, `/S` to load a clock, `/T` to find how far the card's memory goes |
| S3ALIAS | Resident: INT 10h AH=00h 49h and 4Bh, the mode numbers of Pinball Illusions' S3 driver, set as VESA 101h and 103h through 4F02h, so the game runs on an S3 card whose BIOS does not give those numbers. Installs only on an S3 card other than PCI 5333:8811h (the Trio64 and Trio64V+, where our ROM gives them itself). `/U` unloads it. Not run by RUNTESTS.BAT |
| PROFILER | Prints the board profile as `key=value` lines for a program to read: the card name and DRAM part as typed, the chip, CR68, the memory size and type, the memory clock and whether our ROM ran, from a card with any BIOS. A profile is the input of a ROM built for that card |
| WRSOAK | Soak test of CPU writes to video memory for minutes to hours: copies and writes in 13h, Mode X and 12h (write modes 0, 2 and 3), each byte checked against the tool's own copy. Finds writes a card drops or garbles at its memory clock and timing; any VGA. Not run by RUNTESTS.BAT |
| WRENCH | Windows 98 SE: tests the ROM through the display driver with GDI and DirectDraw: function checks with exact pixel comparisons, timed workloads and scores, in a log per run. Runs only with our own ROM. Not run by RUNTESTS.BAT |
| NEXTNAME | Names the next results archive by the chip on the card (`764P`, `764X`, `765`, ...) and a run number |
| RUNTESTS.BAT | The full card run: the S3MCLK report, then VALIDATE, S3TESTS and every viewer under VGALOG, then DDCREAD, with VGAREGS snapshots, packed into a numbered archive in `RESULTS` |

