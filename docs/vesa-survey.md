# BIOS output in VESA graphics modes: what real programs use, 2 December 2026

Which INT 10h text and pixel calls DOS programs make after they set a VESA graphics mode, from the
survey of [issue #73](https://github.com/reinvga/vga/issues/73). It was meant to decide how much of
the VBE 1.2 output support to build ([issue #74](https://github.com/reinvga/vga/issues/74) for the
256-colour modes, [issue #75](https://github.com/reinvga/vga/issues/75) for the planar 104h), under
the plan of [issue #76](https://github.com/reinvga/vga/issues/76).

In short:

- No program in the survey drew text or pixels through the BIOS in a VESA graphics mode. Every
  program draws into video memory itself.
- No program set 104h. As a project decision, the ROM does not support the output functions
  there (see "What was decided").
- The one real use is DOS console text. DOS prints through AH=0Eh, so the messages a program prints
  through DOS after it sets a VESA mode, or as it exits with an error, only show if the BIOS draws in
  that mode.

## Why it was asked

VBE 1.2 section 6.3 recommends the standard output functions in VESA modes, but does not require
them. A mode that reports ModeAttributes D2 = 1 must support all of them (VBE-31 in
[spec-c-vbe.md](../cleanroom-facts/common/cleanroom/spec-c-vbe.md)), so a mode gets all of them or none.
When the survey started, the ROM had them in 102h only.

## Method

- Programs were run under VGALOG ([src/tools/vgalog](../src/tools/vgalog/)) in memory mode
  (`VGALOG /M`, or `/M /XL` for a ring of 4096 calls), in 86Box with the clean ROM (the 86box-rein
  skill) and, for some games, on the cards.
- Memory mode counts the output calls AH=02h, 03h, 08h, 09h, 0Ah, 0Ch, 0Dh, 0Eh and 13h instead of
  logging them (the VGALOGC1 part).
- Since pull request #236 (1 December 2026) VGALOG also counts those made while an extended mode is
  set, in the VGALOGX1 part, and keeps the first 64 of them as records. A program printing in a
  VESA mode shows there.
- For logs made before that, the output counts of a whole session were compared with a short run of
  the same program: calls that do not grow with the time spent in the VESA mode are DOS text at the
  prompt.
- Third-party programs are black boxes: they were run and their INT 10h calls and screens looked
  at, never their code.

## Results

| Program | VESA modes set | BIOS output in the VESA mode | Where run |
| --- | --- | --- | --- |
| SimCity 2000 | 101h | none seen | 86Box |
| Transport Tycoon, Transport Tycoon Deluxe | 101h | none seen | 86Box |
| Duke Nukem 3D (800x600) | 103h | none | 86Box, card |
| Blood (800x600) | 103h | none | 86Box, card |
| Descent 1.5 (`-640x480`, double buffered) | 101h | none | 86Box, card |
| The Settlers II Gold 1.51 | 101h (menus), 105h (game) | not shown (`/M` log before VGALOGX1) | 86Box, card |
| Warcraft II | 101h | none (session counts, gameplay on the card) | 86Box, card |
| Quake 1 (through UniVBE 6.7) | 105h | none | 86Box |
| Alien Trilogy | 110h | none (VGALOGX1 = 0) | 86Box |
| X-Men: Children of the Atom | 101h | none (VGALOGX1 = 0) | 86Box |
| 496 recordings, [86box-games-int10.md](86box-games-int10.md) | 101h only | none | 86Box |
| Stash (The Black Lotus, 1997) | 10Eh (320x200, 16 bpp) | none seen | 86Box |
| State of Mind (Bomb, 1998) | 10Eh | none seen | 86Box |
| Heaven Seven, Kkowboy, Moral Hard Candy (1999-2000) | none on the ROM (they want a linear frame buffer) | none | 86Box |
| 6 other demos (Second Reality, Memories, TUBE, PULS, FastTracker 2, Area 5150), [86box-games-int10.md](86box-games-int10.md) | none | none | 86Box |
| 446 shareware games 1983-1992, [issue #249](https://github.com/reinvga/vga/issues/249) | none (4F00h and 4F03h only) | none | 86Box |
| VGA-only games: Commander Keen 4-6, Keen Dreams, Jazz Jackrabbit, Mario!!!, DUFF, Boulderoid, Prehistorik 2, Jurassic Park, Lollypop | none | none (VGALOGX1 = 0) | 86Box |

Notes on the table:

- **"none seen":** recorded before VGALOGX1, with no output call that could only come from the
  VESA mode.
- **Duke Nukem 3D and Blood:** both also try 4F0Ah, which VBE 1.2 does not have. They then bank
  through INT 10h 4F05h.
- **Quake:** it lists VESA modes only with a VBE 2.0 BIOS. On the ROM alone it stays in 13h and
  Mode X. With UniVBE in front of the ROM it draws through UniVBE's linear frame buffer
  ([issue #224](https://github.com/reinvga/vga/issues/224)).
- **The demos:** from [issue #222](https://github.com/reinvga/vga/issues/222), on ROM 0.8.3 and
  0.8.4, before VGALOGX1, details in [86box-games-int10.md](86box-games-int10.md). Stash banks
  through 4F05h; State of Mind through the window function. Heaven Seven, Kkowboy and Moral Hard
  Candy read the mode list and set no mode; under UniVBE they set linear frame buffer modes
  ([issue #224](https://github.com/reinvga/vga/issues/224)).
- **X-Men:** it has SciTech Display Doctor built in. It sets 101h through the ROM and banks through
  its own driver.
- **Warcraft II on the card:** VI-940 (86C764-P, 1 MB), ROM 0.9.0, 2 December 2026. The session made
  about 53,000 calls, nearly all 4F05h (window A, banks 0-4), in a long stretch of gameplay; every
  4Fxxh call returned 004Fh and the picture was right. Its VGALOG.COM predates VGALOGX1. Over the
  whole session it counted AH=0Eh 382, AH=02h 13 and AH=03h 16, and 0 of the other output calls.
  That is about the count of the startup-only run of 1 December (327, 20, 23), so the gameplay added
  no output.
- **The Settlers II:** its counted output calls (318 AH=0Eh) may be DOS text in mode 3. A run with
  the current VGALOG would show whether it prints in 101h or 105h.

FreeDOS sets no VESA graphics mode itself. Its console stays in text mode, and its kernel prints
through AH=0Eh as MS-DOS does. So under FreeDOS too, VESA output matters only for the programs run
on it. The FreeDOS sources and links are in issue #73.

## What was decided

The scope was set by the owner's choice on Q-2026-11-25-6 rather than by the use counts. That
question is in [return/dirty-side-questions.md](../return/dirty-side-questions.md). Spec C open
question 16 says that a BIOS that draws in these modes must report D2 = 1 and support all the
output functions. The ROM already drew AH=0Eh there for DOS text
([issue #77](https://github.com/reinvga/vga/issues/77)), so it now supports all of them.

| Modes | Output functions | D2 | Since |
| --- | --- | --- | --- |
| text modes 108h-10Ch | all | 1 | before the survey |
| 102h (800x600, 16 colours) | all | 1 | before the survey |
| 100h, 101h, 103h, 105h, 107h (256 colours) | all | 1 | ROM 0.8.9, pull request #238 (#74) |
| 10Dh-117h (direct colour) | all | 1 | ROM 0.8.9, pull request #238 (#74, #77) |
| 104h (1024x768, 16 colours) | none | 0 | project decision, 2 December 2026 (#75) |

- **In the 256-colour and direct colour modes:** behaviour follows mode 13h. The project choices
  are in the header of [src/rom/vga/gfx/vesa.inc](../src/rom/vga/gfx/vesa.inc).
- **Card checks:** the VALIDATE line `BIOS output in mode xxxx` passes on all five cards (runs
  764p_001 to 764p_003, 764x_001 and 765_001, 1 December 2026).
- **104h, a project decision (owner, 2 December 2026):** the ROM does not support the output
  functions in 104h, because the mode is not commonly used by games: no program in this survey
  sets it. 104h reports D2 = 0, as VBE 1.2 allows (the output functions are optional, section
  6.3), and the calls draw nothing there. Its output would also be the costliest to build: a plane
  of 104h is 98,304 bytes, so every call would have to switch banks at line 512 in CPU code, since
  the graphics engine does not draw in planar modes. [Issue #75](https://github.com/reinvga/vga/issues/75)
  is closed as not planned. Q-2026-12-01-1 to the dirty side stays open: its answer (what a stock
  BIOS of these chips does in 104h) is still wanted for the record.
