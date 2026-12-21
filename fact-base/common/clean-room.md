# A clean-room Trio64 BIOS

Notes begun on 31 October 2026 on writing an independent Trio64 video BIOS. The owner's decisions are identified by their dates. No lawyer assesses the process. The owner describes it as a hobby project with no monetary gain or loss for any party (NO-COUNSEL, 21 November 2026).

## The idea

The project's patched Trio64 video BIOS contains vendor code. A clean implementation needs its own code that behaves the same towards programs, drivers and the card:

- the **dirty side** (this repository, riplin's annotated disassembly, the reference ROMs, everyone
  and every agent who has read them) writes a specification of the behaviour, with no code in it;
- the **clean side** (a separate AI agent in a separate session, with no access to the dirty
  material) implements the BIOS from that specification, the public standards and the data book,
  and checks it with black-box tests.

## Why riplin's repository cannot be the clean base

riplin's repository is an annotated disassembly of the Phoenix 1.5-07 EDO build: it holds Phoenix's
code as instructions, which is exactly what the clean side must never see. Its MIT licence covers
riplin's annotations, not the Phoenix bytes (AGENTS.md). Forking it and adding information would
make the base itself dirty. It stays what it is today: a map for the dirty side, used to find
routines and data while writing the specification.

## The process

1. **Specification.** The dirty side writes what each interface does, as behaviour: inputs, outputs,
   side effects, error cases and timing requirements. No instruction sequences, no routine
   structure, no copied tables or byte values except facts from public standards (IBM, VESA) or the
   data book.
2. **Leak review.** Before handing it over, someone who did not write it reads the specification for
   anything that expresses Phoenix's or S3's code or data rather than behaviour, and removes it. Only
   such a leak blocks; a weak source is a note for the author. Clearance is per rule ID, and a later
   review reads only what changed (`docs/cleanroom/LEAK-REVIEW.md`).
3. **Separate repository.** The specification, the public documents and the clean tests go into a
   repository of their own. The clean agent works only there, with no access to this repository,
   riplin's, or the reference ROMs.
4. **Questions go through the wall.** When the clean side needs to know something, it asks; the
   dirty side answers with behaviour (for example "4F01 for 103h returns WinGranularity 64"), and
   the answer is added to the specification, where the leak review sees it.
5. **Black-box oracle.** The reference ROM may be run in the emulator on the dirty side to answer
   behaviour questions and to compare results; only pass/fail and observed behaviour go across.
6. **Similarity check.** The finished ROM is compared with Phoenix's 1.5-07 and S3's ROMs for long
   identical byte runs; any found is investigated.

A caveat: no one can prove that an AI agent never saw Phoenix or S3 BIOS code in its training. The
separate session and the similarity check reduce that risk; they do not remove it.

## Public documents for the clean side

The reading order, and which guide outranks which, is
[`fact-base/common/cleanroom/readings.md`](cleanroom/readings.md). Ralf Brown's Interrupt List outranks
Ferraro's book; both outrank VGADOC (6 November 2026).

The clean side may read the IBM VGA references, the Trio64 data book, and the parts of the VESA
standards that one of our BIOSes implements: VBE 2.0 and VBE 1.2, VBE/DDC
1.0 (4F15) with the DDC1 and DDC2B signalling of DDC 1.0 to 3, VBE/PM 1.0 (4F10) with DPMS 1.0, DMT
1.0 Rev. 10 and GTF 1.1 for the timings, and the Mode 6Ah standard; of the further VESA and secondary
references, the first VBE (VS891001) and Haakenson's article on the changes from VBE
1.2 to 2.0, which describe behaviour our BIOSes have; VBE 1.2 is at hand as a retyped text. VGADOC
([`standards/thoegersen/`](../../standards/thoegersen/), freeware whose licence allows any use of its information) describes the
standard INT 10h functions, the VGA, EGA and CGA registers and the S3 registers. Nothing beyond what our BIOSes
do concerns the clean-room implementation: VBE 3.0, VBE/SCI, VBE/AF and the EDID structure stay out
of its specification. The timing values of the ROM can then come from DMT and GTF instead of from
Phoenix's tables. VESA allows only VBE 2.0 to be posted online, so the others go to the clean side as
files of their own, not in a public repository.

In the repository (5 November 2026): VBE 1.2 as [`standards/vesa/vbe12.txt`](../../standards/vesa/vbe12.txt)
(VS911022; its mode table restates 6Ah as 102h, which with VBE 2.0 covers the Mode 6Ah standard),
PCI Local Bus Specification 2.3 as [`standards/pci/pci23.pdf`](../../standards/pci/pci23.pdf) (the option
ROM header, the start-up call and the VGA palette snoop). DMT 1.0 Rev. 10 was there too until
6 November 2026; it is read from its public copy now
([VESA-DMT-1.10.pdf](https://glenwing.github.io/docs/VESA-DMT-1.10.pdf)). Clean-room extracts of
the pages the leak review needs are under
[`fact-base/common/cleanroom/primary-extracts/`](cleanroom/primary-extracts/).

Ralf Brown's Interrupt List (release 61) is in the repository since 8 November 2026
([`standards/rbil-all/`](../../standards/rbil-all/)): its notice permits use and redistribution in any way,
including format conversion, with Ralf Brown's name and addresses, the contributor credits and the
release information preserved, and waives the credit requirement for excerpts under 2000 lines. Not
public domain, but its terms allow posting; the notice is in [`INTERRUP.1ST`](../../standards/rbil-all/INTERRUP.1ST).

The PCI ID database (`pci.ids`, version 2026.11.09, SHA-256
`78ad8a9c006924ea1ec7932e481eaa4c85ceb7fd59b8722c8a08e2f24fadf90e`) is read at its source, [github.com/pciutils/pciids](https://github.com/pciutils/pciids/blob/master/pci.ids); the
repository kept a copy from 10 to 22 November 2026 and removed it (owner decision: the file is
GPL 2 or higher or 3-clause BSD, and no GPL file is part of our distribution). It is a public source for the clean side (owner decision): the PCI
vendor:device IDs and names are hardware facts, so they may be cited (as PCI-IDS) and cross - for
example vendor 5333 "S3 Graphics Ltd." with devices 8811, 8812, 8814, 8901, 8904 and 8A13 for the
Trio32/64, Aurora64V+, Trio64UV+, Trio64V2, Trio3D and Trio3D/2X. What it does not give is anything
about a specific silicon revision (CR2F) or a board: that material stays where it is.

Still owner's copies outside the repository unless their terms allow posting: VBE 3.0, IBM's
"Personal System/2 and Personal Computer BIOS Interface Technical Reference"
(April 1987: the INT 10h functions at first hand; allowlisted for the clean side on
8 November 2026 — a scanned copy is at the Internet Archive:
[archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663](https://archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663)), the PCI BIOS Specification 2.1, GTF 1.1 and
Ferraro's "Programmer's Guide to the EGA, VGA and Super VGA Cards" (a copyrighted book, not posted
here; a readable copy is at the Internet Archive:
[archive.org/details/programmersguidetotheegavgaandsupervgacardsbyrichardf.ferraro19943rdedition](https://archive.org/details/programmersguidetotheegavgaandsupervgacardsbyrichardf.ferraro19943rdedition)).
VBE/PM 1.0 (4F10h) is summarised
in VBE 2.0 and 3.0, and the standard itself (February 1994) is in hand as
`standards/vesa/VBEPM10.pdf` (readings.md row 5a); VBE/DDC (4F15h) is described in VBE 3.0, and VBE 1.1 and the Mode 6Ah standard are
restated in VBE 1.2 and 2.0, so none of them is needed on its own. E-DDC 1.2 (2007) describes DDC2B;
it drops DDC1, for which DDC 1.0 or 2.0 is still missing; hardwarebook.info's "VGA (VESA DDC)" page
gives the connector pins, and Joe Miseli's Xorg talk of 2007 the history of EDID and DDC. VESA's DPM
Standard Release A (2003, https://web.archive.org/web/20100628042359/http://www.vesa.org/summary/sumdpm.mht)
replaces DPMS 1.0 and keeps only On and Off; for Standby and Suspend, which 4F10h sets, the X Window
System's DPMS extension (https://xorg.freedesktop.org/docs/Xext/DPMS.pdf) stands in for DPMS 1.0.
The charter.net DPMS page gives the same table (copy in `standards/vesa/DPMS monitor specification.html`,
readings.md row 15). A link collection for that subject, not itself a standard, is
https://grokipedia.com/page/VESA_Display_Power_Management_Signaling . Its sync table cites the
X.Org extension: On both active, Standby horizontal inactive and vertical pulsed, Suspend horizontal
pulsed and vertical inactive, Off both inactive. The reading order is
[`fact-base/common/cleanroom/readings.md`](cleanroom/readings.md).

### The X11 project

The X.Org X11 project is a source of information about DPMS and about the other display material it
publishes (the DPMS extension document above, and the EDID and DDC notes already cited from the 2007
Xorg conference). Its DPMS client, read 6 November 2026, is Digital Equipment Corporation, 1996, under
the notice in those files: `dpms.h`, `dpmsconst.h`, `dpmsproto.h` and `DPMS.c`. The facts are used;
the code is not copied into a ROM.

What those files state:

- The extension name is "DPMS" and the version is 1.2.
- The levels are On 0, Standby 1, Suspend 2 and Off 3 (`dpmsconst.h`). `DPMS.c` rejects any other level.
- Timeouts are ordered: if off is not 0 it is at least suspend, and if suspend is not 0 it is at least
  standby. Zero means that timeout is unused.
- They do not say which sync signals Standby, Suspend or Off turn off. VBE 4F10h, as VGADOC
  [`standards/thoegersen/VESA.TXT`](../../standards/thoegersen/VESA.TXT) records it, uses 00h On, 01h
  Standby, 02h Suspend and 04h Off, so Off is not the same number as in the X11 client.

A black-box tool that dumps the DAC (dacdump) is allowed in the clean-room implementation under
the same rule as VBESHOW and VGASHOW (AGENTS.md): it may use only plain PCI and
VGA material that is public - PCI configuration access per
[`standards/pci/pci23.pdf`](../../standards/pci/pci23.pdf), the standard DAC ports 3C6h-3C9h (IBM
VGA, VGATEST's shipped DAC.COL, VGADOC) and the VBE DAC functions 4F08h and 4F09 - plus S3 facts
the Trio64 data book states (the RAMDAC registers, the monitor sense at STATUS_0 3C2h bit 4,
SR18, CR55). No reference-ROM values or offsets, no S3 driver or INF material, no riplin
annotations. Every expectation in it comes from those public sources or from pure observation,
and its emulator test keeps the `cleanroom` tag only while that holds.

## What we have

- [`fact-base/common/bios-rules.md`](bios-rules.md): the rules for the standard functions (INT 10h AH=00h-1Ch, the BIOS data
  area, the published tables) from public sources, with the open questions still to settle in the
  emulator: the start of item 1 below.
- [`fact-base/s3/chip-rules.md`](../s3/chip-rules.md): the chip rules, from the data books and the PCI ID database
  (PCI-IDS, a public source since 10 November 2026) apart from the CR2F variant-name table taken from
  S3's drivers (marked *derived*; dirty-side only per the ID-INF decision): clock
  limits, memory timing, register meanings, each with its source.
- S3ROM and VALIDATE: checks against the IBM VGA tables, the VBE 2.0 specification, VESA DMT and
  the data book, written to the AGENTS.md rule that expected values come from independent sources.
- The emulator ([exported emulator files](cleanroom/allowlist.md)): our own code, a VGA and S3 register model with a small DOS. Its tests need
  a review first: some expectations were taken from the reference ROMs' behaviour (for example the
  Trio64 base lists), and `refcompare` uses the reference ROM as its oracle, which is acceptable
  only on the dirty side.
- Card observations and vendor driver findings stay on the dirty side.

## What is missing, in order of size

The plan of 31 October 2026. Written since: item 1 in [`fact-base/common/bios-rules.md`](bios-rules.md) and parts A
and B, item 2 in part C, item 3 in part B, item 4 in part A, the monitor sense in part D ("The parts of
the clean ROM" below, `fact-base/common/cleanroom/`); item 6 is closed. What is still open is
tracked by the project owner.

1. **A function-by-function interface specification.** For every INT 10h function and subfunction
   the ROM supports: the registers in and out, the BIOS data area fields written, what happens to
   video memory, the DAC and the VGA and S3 registers, the error returns, and which registers are
   left as found (the AGENTS.md index register rule). The AH=1Bh state table and the AH=1Ch save
   buffer formats belong here.
2. **The VBE specification.** The version reported, our own OEM strings, the exact mode list with
   the memory each mode needs, the field values of each mode's information block (4F01), the window
   semantics of 4F05, and which of 4F06-4F10 and 4F15 are supported and how.
3. **Per-mode register rules.** Timings named as VESA DMT or IBM entries, not as Phoenix's bytes.
   The S3 extended registers (CR31-CR6A, SR15, SR18 and the rest) as data book formulas: for
   example CR3B = CR00 - 5, and the display FIFO M and N values (CR54, CR60) from the bandwidth of
   the mode and the MCLK (data book section 7.4, #75).
4. **The POST procedure.** Chip detection, the PCI setup, memory sizing (1, 2 and 4 MB; 4 MB fast
   page only), loading the MCLK, keeping the board's strapping (CR36, CR68), the interrupt vectors,
   the BIOS data area, the sign-on, the PCI ROM header and the checksum.
5. **The conventions other software relies on.** Which state must the BIOS preserve for drivers and utilities? Document a convention only when a public source defines it or a labelled observation shows that a client depends on it.
6. **Fonts.** Phoenix's and S3's font bitmaps are not ours to give away. Chosen on
   2 November 2026 (#145): the five Joseph Gil FNTCOL16 files in
   `src/roms/fonts/` (#141), with ROM tables built by `fonts.py`.
   Owner decision: that source is **closed** for the project (Gil notice + generated
   tables; see `docs/cleanroom/asset-manifest.md`). The clean side
   downloads Gil's collection from its public origin itself and builds its own tables (owner decision
   18 November 2026; origin and file hashes in [`fact-base/common/cleanroom/allowlist.md`](cleanroom/allowlist.md)
   "Public sources cleared to cross"); our `src/roms/fonts/` and `fonts.py` stay on the dirty side.
7. **A card configuration table.** The values that differ from one card maker to the next (the
   MCLK, CR5C's General Output Port value, the timing bytes) as inputs of the build, like today's
   `MCLK=` option.
8. **The non-functional requirements.** 32 KB of ROM, real mode, a 486 or later (owner decision of
   19 November 2026, CPU-486; rule ROM-7), the speed goals
   (32-bit stores, the booster), and the AGENTS.md hard rules for the ROM.
9. **A traceability matrix.** Each specification item mapped to the test that checks it, so the
   clean side knows when it is done and the dirty side can see what is untested.

## Decisions (#145)

The owner's answers to the outside review (`docs/cleanroom/review-2026-11-02.md`,
#145). They replace the plan of 31 October 2026 where the two differ; that plan is kept as the record of
how the decision was reached (`docs/clean-room-archive.md`, "Scope, base and licence").

- **Base: empty.** The clean ROM is a full new video BIOS, written from scratch by the clean side from
  the specification, the public standards and the data book. No code of SeaVGABIOS, the Bochs VGABios,
  an emulator or a vendor BIOS goes into it.
- **SeaVGABIOS** is a comparison implementation: a source of facts and a ROM to test the
  specification and the tests against, not a base.
- **Fonts:** Joseph Gil's FNTCOL16 files in `src/roms/fonts/`, as our patched ROMs use them since
  #141, with tables generated by `fonts.py`. Closed for the project on
  5 November 2026 (`docs/cleanroom/asset-manifest.md`): Gil's notice is the
  permissive basis; FreeDOS cpidos is not an alternative. The clean side takes the collection from
  its public origin, not from this repository (18 November 2026, see item 6 above).
- **Size budget:** 28 KB for the whole BIOS, leaving about 4 KB of the 32 KB image free for
  fixes and improvements (owner decision; the earlier budget was the whole 32 KB).
  The fonts take about 9.7 KB (8x8 2048, 8x14 3584 and 8x16
  4096 bytes, plus the 9-dot alternates), which leaves about 18 KB for code and tables. Not measured
  yet; a milestone that does not fit says so before the next one starts. Later milestones may improve
  on size usage if needed.
- **Release terms: the MIT licence** for our original code, tests and specifications, and for the clean
  ROM. This replaces the owner's earlier public domain wish (`docs/clean-room-archive.md`). An MIT ROM can carry the Gil
  fonts under that folder's notice; it cannot carry LGPL or GPL code, which stays a source of facts
  only, as before. The MIT licence file is `LICENSE.md`; the asset manifest is
  `docs/cleanroom/asset-manifest.md`.
- **Distribution:** the project distributes only ROM images built from the clean sources in
  [reinvga/bios](https://github.com/reinvga/bios); no reference ROM and no patched ROM image is
  distributed.
- **Scope: milestones 1-4 and 6-13; milestone 5 is dropped** (the
  first four decided in #145, answering the review's F5; the monitor sense inserted as milestone 5 and dropped on
  24 November 2026; the DDC milestone 7 added in #117 as an idea and opened on 24 November 2026 together with
  milestones 8, 9 and 10; the decisions of that day are M5-DROP, M6-PASS, M7-DDC, M8-GAMES, M9-SAFE
  and M10-S3DRV; milestone 11 opened on 29 November 2026, M11-WINDOW; milestones 12 and 13 opened on
  18 December 2026, M12-CHIPS and M13-AURORA, in
  `docs/cleanroom/decisions-milestones-1-4.md`). All but milestones 7, 12 and 13 are judged on the DSP-3364P,
  in a host from an Intel Pentium 75 to an AMD K6-400 (the project's target machines, recorded
  8 November 2026; performance reasoning for the ROMs assumes that range, not the 80486 of the
  VIDSPEED run), in order:
  1. **Milestone 1: the card posts.** The computer is powered on cold, and the colour monitor shows a
     picture: the system BIOS's POST text, legible (every character line readable as text, no
     garbling, missing rows or unreadable distortion). Some graphical glitches are allowed. Nothing
     after POST is required. (Sharpened 8 November 2026 from "a picture with readable text" so the
     clean side can self-check: the criterion is the POST text on the colour monitor, legible.)
  2. **Milestone 2: MS-DOS 6.22 and EDIT.** MS-DOS 6.22 boots on the card; the MS-DOS EDIT program
     starts, loads a file, edits it and saves it, without significant graphical glitches or other
     problems. Widened 19 November 2026 (M2-SCOPE in
     `docs/cleanroom/decisions-milestones-1-4.md`): also
     `DIR /P` and `DIR /W` on a directory longer than one screen, MORE through redirection and through
     a pipe, paged to the end, and the CTMOUSE mouse driver (loaded at the prompt) in EDIT: the mouse
     cursor moves, text is selected with the mouse, copied and pasted through the Edit menu.
  3. **Milestone 3: Superscape 3D Bench 1.0c.** Under MS-DOS, the benchmark loads and runs without
     significant graphical glitches.
  4. **Milestone 4: Chris's 3D Benchmark.** Under MS-DOS, the benchmark loads and runs without
     significant graphical glitches in both its 320x200 mode and its 640x480 VESA mode.
  5. **Milestone 5 (the monitor sense): dropped** (owner decision 24 November 2026, M5-DROP). The
     clean ROM performs no monitor sense and does not support monochrome output: POST always behaves
     as on a colour monitor (part A POST-42, decision M-SENSE). The number stays unused, so that
     the later milestones keep theirs. Part D (`docs/cleanroom/spec-d-sense.md`) is kept on the dirty side as
     a record and does not cross.
  6. **Milestone 6: FreeDOS 1.4** (opened 13 November 2026; the pass condition made exact on
     24 November 2026, M6-PASS). FreeDOS 1.4 is installed in English with the installer's defaults, and
     `FDCONFIG.SYS` and `FDAUTO.BAT` stay as the installer writes them (they load the CTMOUSE mouse
     driver). After a cold boot with the boot menu's default entry, the milestone passes when all of
     these hold:
     - every line of text written during the boot (the system BIOS's POST text, the boot menu, the
       kernel and the programs `FDAUTO.BAT` runs) is legible, as milestone 1 defines legible;
     - the command prompt is legible, and typed text appears at the cursor;
     - `TYPE` of a text file of about three screens scrolls it legibly to its end, and the last
       screen shows the file's last lines;
     - FreeDOS EDIT loads that file; a line is changed, a line inserted and a line deleted, and after
       each change the screen shows exactly the file's text (no character changed, missing, doubled
       or out of place); the file is saved, EDIT is left to a legible prompt, and `TYPE` shows the
       saved changes;
     - in EDIT the mouse cursor moves with the mouse, text is selected with the mouse, copied and
       pasted through the Edit menu, and the screen shows exactly the file's text afterwards;
     - nothing hangs, reboots or shows an error message caused by the video BIOS.

     The milestone passes only when the run passes on two hosts, one at each end of the target
     range: a Pentium 75 class machine and the K6-400. The evidence is a dated checklist per host
     (the card, the ROM and its version, the host, the FreeDOS 1.4 build, and each check above marked
     passed or failed) and the VGALOG recording of the same boot. Only the text mode the boot leaves
     (03h, 80x25) is needed; the VESA text modes are outside this milestone. FreeDOS defects unrelated
     to the video BIOS do not add requirements to the clean ROM (M6-NOTOURS). What FreeDOS 1.4 asks of
     the video BIOS is in `fact-base/common/cleanroom/freedos-1.4.md`.
  7. **Milestone 7: DDC (VBE 4F15h) with interrupts enabled between hardware accesses** (an idea from
     #117, opened 24 November 2026, M7-DDC). Reading a monitor's EDID must not stop BIOS timekeeping
     or lose serial input. The Trio64 has no DDC pins (the data book leaves the wiring to the board,
     and the project's Trio64 boards have none), while the Trio64V2/DX (86C775) has its own, so this
     milestone's DDC is judged on the Trio64V2/DX card, the Gainward GW503A with 2 MB. Milestone 7
     therefore depends on one clean ROM running on three chips: the 86C764X (Trio64, the DSP-3364P),
     the 86C765 (Trio64V+, one of the project's two V+ cards, the STB Powergraph 64 or the Hercules
     Terminator 64) and the 86C775 (Trio64V2/DX, the GW503A). On each of the three cards the card
     posts, MS-DOS 6.22 boots to a legible prompt (milestones 1 and 2's boot), and 4F15h returns
     without hanging and without disturbing the display; the Trio64V+ and Trio64V2 chip rules the ROM
     needs are reviewed for this milestone. Only DDC2B is required (DDC1 is not). Under MS-DOS 6.22 on
     one host of the target range, with a DDC2B monitor on the GW503A (the bench's Dell 2001FP), the
     milestone passes when, besides the three cards' boots, all of these hold:
     - 4F15h BL=00h returns AX=004Fh and reports DDC2 support;
     - 4F15h BL=01h for block 0 returns AX=004Fh and the monitor's 128-byte EDID block: the header
       00h FFh FFh FFh FFh FFh FFh 00h, a byte sum of 00h modulo 256, and the same 128 bytes on ten
       calls in a row;
     - while a program calls BL=01h in a loop for at least 10 seconds, the BIOS tick count at
       0040:006Ch keeps pace with the real-time clock (at most 2 ticks behind over the run).

     Interrupts stay enabled between the accesses to the DDC lines and are disabled, if at all, only
     within a single access, never for a whole byte or the whole call; the emulator checks this, the
     card checks the tick count. The evidence is a dated checklist (the card, the ROM and its
     version, the host, the monitor, each check passed or failed) and the log of the program that ran
     the checks. Windows acceptance stays out of scope.

     Milestone 7 is in three parts (18 December 2026, M7-SPLIT; 7a and 7b as the clean side split it,
     7c added by the owner):
     - **7a: DDC on the Trio64V+.** The checks above with the DDC2B monitor on one of the project's
       Trio64V+ cards instead of the GW503A. Passed by the clean side's account.
     - **7b: DDC on the Trio64V2/DX.** The checks above as written, on the GW503A. Not passed yet.
     - **7c: DDC on the Trio64.** The checks above with the DDC2B monitor on a Trio64 card. The
       Trio64 has no DDC pins of its own: the board wires the lines to the General Output Port, so
       7c needs a board whose wiring is known (chip-rules T64-DDC-2). None of the project's three
       Trio64 boards wires the lines to the chip (S3 part C open question 24, answered 3 December
       2026), so 7c waits for another Trio64 board. Not recorded as passed.
  8. **Milestone 8: DOS games** (opened 24 November 2026, M8-GAMES). Under MS-DOS 6.22, booted as
     milestone 2 boots (M2-BOOT) plus only what a game's own documentation requires, each of these
     games runs without error: SimCity (the first, 1989), Commander Keen 1, Commander Keen 4,
     Duke Nukem (1991), Duke Nukem 3D, Doom, Doom II, Quake, and Jones in the Fast Lane (the EGA
     version).
     - **Modes** (M8-MODES): each game runs in the lowest- and in the highest-resolution video mode
       that both the game and the card offer (fewest and most pixels; when several modes tie, each of
       them). The card is the DSP-3364P with 2 MB; a mode it offers is one it can display within the
       data book's limits, so modes no VGA has (Hercules, Tandy and similar) are not offered. A game
       with one such mode runs in that mode.
     - **Without error:** the game starts and shows its title and menu, a game is started and played
       for at least five minutes, and the game is left through its own menu to a legible MS-DOS
       prompt; no crash, hang, error message or significant graphical glitch, judged as in
       milestones 3 and 4. Sound is not judged.
     - **Speed** (M8-SLOW): on a fast host a game may run under FreeDOS's SLOWDOWN.EXE, loaded under
       MS-DOS 6.22 before the game, to be playable. Speed is not judged, and needing SLOWDOWN is not
       a fault of the ROM.

     The versions, and the modes each game runs in, are named in the milestone-8 contract when it is
     recorded. Milestone 8 brings in the CGA and EGA graphics modes these games use, mode 13h with the
     games' own register programming on top of it, and the VESA modes of the highest-resolution runs;
     their rules are reviewed for this milestone.
  9. **Milestone 9: Windows 98 SE in safe mode** (opened 24 November 2026, M9-SAFE). Windows 98 SE
     (English) installed on the host; from the Startup Menu (F8 at boot), Safe mode. Safe mode runs
     Windows' standard VGA driver (640x480, 16 colours), so this milestone needs no chip driver. It
     passes when all of these hold:
     - the Startup Menu and every line of text before the desktop are legible, as milestone 1
       defines legible;
     - the desktop appears with readable text, visible window frames and menus, and the mouse cursor
       follows the mouse;
     - the Start menu and one of its submenus open and are readable; My Computer and a folder open
       in Explorer windows; Notepad opens, typed text appears, and the file is saved through the File
       menu; Display Properties opens; a window is dragged and resized without leaving wrong pixels
       behind;
     - colours: in Paint the colour box shows the 16 standard VGA colours, each one right (black,
       white, the two greys, and the dark and bright red, green, yellow, blue, magenta and cyan), none
       swapped or missing, and the default Windows colour scheme looks right (teal desktop, grey window
       faces, blue title bars);
     - Shut Down ends Windows cleanly, without a hang or an error caused by the video BIOS.

     One host of the target range. The evidence is a dated checklist (the card, the ROM and its
     version, the host, the Windows build, each check passed or failed) and the VGALOG recording of
     the same boot.
  10. **Milestone 10: Windows 98 SE at 800x600 in 256 colours** (opened 24 November 2026, M10-S3DRV).
     Windows 98 SE in normal mode with its own S3 Trio32/64 display driver, the one on the Windows 98
     SE CD that Plug and Play installs for the card, set to 800x600 at 8 bits per pixel (256 colours)
     at the driver's default refresh rate. The milestone passes when milestone 9's checks hold in
     this mode (the boot text, the desktop, the same actions, Shut Down), Display Properties shows
     800x600 and 256 colours, and the colours are right: Paint's colour box shows its colours
     correctly, and a 256-colour gradient bitmap shows no wrong or flickering colours. One host;
     the evidence as in milestone 9. This milestone brings in what that driver asks of the video
     BIOS (the mode set it calls and the state it expects); its rules are reviewed for it.
  11. **Milestone 11: faster banked VESA modes** (opened 29 November 2026, M11-WINDOW). The clean
     ROM puts a 64 KB linear address window at A0000h behind the banked window in the banked VESA
     modes with packed or direct colour pixels, never in the standard modes 00h-13h and never while
     Windows runs in enhanced mode (part C VBE-85 to VBE-90). The window changes the PCI Base
     Address 0 register while it is in use (VBE-90); how the ROM handles that is the clean side's
     project decision (M11-BAR0). On the DSP-3364P with 2 MB, on the K6-2 (the host of the VIDSPEED
     baseline of 15 December 2026), the milestone passes when all of these hold:
     - under MS-DOS 6.22, booted as milestone 2 boots, 32-bit writes through the banked window in
       101h and in every other banked VESA mode the ROM lists are at least 1.25 times as fast as (25 % more than)
       with the same ROM built without the window, measured with VIDSPEED on the same host
       (M11-VIDSPEED; the measurement is described below);
     - the window is on under plain MS-DOS only, never while Windows runs (VBE-88): under Windows
       98 SE as milestone 10 sets it up, VIDSPEED run in a full-screen MS-DOS box gives, in every
       judged mode, a 32-bit write figure less than 1.1 times the figure of the image without the
       window under plain MS-DOS;
     - milestones 4, 8 and 10 still pass with this ROM (milestone 8 includes the games that program
       mode 13h unchained, which must keep the VGA path);
     - under Windows 98 SE as milestone 10 sets it up, a full-screen MS-DOS box that shows VESA 101h
       is left with Alt+Tab and brought back three times, and shows its picture each time.

     **The comparison build** (M11-VIDSPEED). The clean side provides a build input that leaves the
     window out: the image built with it is the same ROM, same version, same memory clock and same
     modes, but every banked VESA mode uses the banked window alone, and
     nothing touches the PCI Base Address 0 register. Both images, with and without the window, go
     to the dirty side in the same return export, named so that each says which it is.

     **The measurement.** The owner runs VIDSPEED (`VIDSPEED > file`) on the card under MS-DOS 6.22,
     once with each image, cold boot each time. VIDSPEED prints a block of three lines per mode; the
     third line gives the 32-bit figures, writes first, in bytes per millisecond (the number before
     `W`). For each mode VIDSPEED labels `(S-VGA)` with 256 colours or 15-, 16- or 24-bit colour (for
     example `640x480x256 (S-VGA)`, `1024x768x16bit (S-VGA)`), the 32-bit write figure with the window
     must be at least 1.25 times the figure without it (M11-PASS-25). The other blocks are not judged: the text,
     CGA, EGA and `(VGA/MCGA)` modes (mode 13h among them) and the planar 2- and 16-colour `(S-VGA)`
     modes. A mode VIDSPEED skips (more memory than the card has) is not judged. For the Windows
     check above, the owner runs VIDSPEED the same way in a full-screen MS-DOS box under Windows 98 SE,
     with the image with the window.

     The evidence is a dated checklist (the card, the ROM and its version, the host, each check passed
     or failed) and the three VIDSPEED logs (plain MS-DOS with and without the window, the MS-DOS box
     under Windows with it), which go back to the clean side as card logs after a leak
     review.
  12. **Milestone 12: the Trio64UV+** (opened 18 December 2026, M12-CHIPS). The clean ROM is brought to the Trio64UV+ (86C767, PCI
     5333:8814, unified memory taken from system memory, UV+ book). The board available to the project
     has a socketed video ROM (M12-ROM), so the image goes into that socket as on the other cards, not
     into a system BIOS; it is named here when it is at hand. On that board, with a colour CRT monitor
     (M12-CRT), the milestone passes when milestones 1 to 4 pass on it as they are written for the
     DSP-3364P (M12-PASS): the card posts with the POST text legible (1); MS-DOS 6.22 boots and EDIT,
     `DIR /P`, `DIR /W`, MORE and CTMOUSE work as milestone 2 asks (2); Superscape 3D Bench 1.0c runs
     (3); Chris's 3D Benchmark runs in its 320x200 and its 640x480 VESA mode (4). If the board is a
     main board, as a Trio64UV+ with unified memory is, it is the host, and the target range of the
     other milestones does not apply to it.

     The image's PCI data structure carries device ID 8814h, as the Trio64V2/DX's carries its own
     (part A ROM-11); whether it shares its source with the other chips' images is the clean side's
     choice. The chip rules the ROM needs (UV+ unified memory and its registers) are written and
     reviewed for this milestone. What else the chip adds to or removes from the Trio64V+ is open (S3
     part A open question 23). The evidence is a dated checklist (the board, the ROM and its version,
     each check of milestones 1 to 4 passed or failed) and the VGALOG recordings the checks make.
  13. **Milestone 13: the Aurora64V+** (opened 18 December 2026, M13-AURORA). The clean ROM is brought
     to the Aurora64V+ (86CM65, PCI 5333:8812, a Trio64V+-class part with a flat panel interface and
     dual display, AV book). The board available to the project has a socketed video ROM (M12-ROM).
     On that board, with a colour CRT monitor on its CRT output, the milestone passes when milestones 1
     to 4 pass on it as milestone 12 asks of the Trio64UV+ (M12-PASS), with the host as there. The display is the CRT
     (M12-CRT): driving the flat panel, alone or with the CRT, is optional and not judged, because
     notebooks with that chip are uncommon and hard to find. The image carries device ID 8812h (chip-rules
     AV-ID-1). The chip rules the ROM needs for the CRT output are written and reviewed for this
     milestone; what else the chip adds to or removes from the Trio64V+ is open (S3 part A open
     question 24). The evidence as in milestone 12.

  Milestone 3 needs only standard VGA: mode 13h and the DAC block load AX=1012h. Milestone 4 is the
  first that needs VBE: VESA mode 101h (640x480 in 256 colours, banked; recorded on a card on
  2 November 2026, [`fact-base/common/cleanroom/milestone-calls.md`](cleanroom/milestone-calls.md)). It brings in part C (4F00h, 4F01h for 100h
  and 101h, 4F02h, the window function, which the program reaches without an INT 10h call) and part
  B's mode set for that one mode. Everything else stays outside the current scope: the S3 and VESA
  modes no milestone names, 132 columns and 50 lines, games other than milestone 8's, and Windows
  beyond milestones 9 and 10;
  those documents are kept for later milestones. One idea is recorded for later still, outside every
  milestone so far
  (#115): converter-friendly modes next to
  the VESA ones, on every chip and ROM of ours (Trio64 764, Trio64V+ 765, Trio64V2 775) — 1280x720 at 60 Hz (720p), 1920x1080 interlaced at 60 fields per second (1080i) and
  320x240 at 15.7 kHz (240p), CEA-861 timings a converter or upscaler takes without scaling, at 8 and
  16 bpp (VESA defines no mode number for them, so they need OEM numbers); it waits until a display or
  converter is at hand to test against.
- **Milestone contracts.** Milestone 1 takes its host POST text contract from public sources. The dirty side recorded caller activity for milestones 2-4 on 2 November 2026 and repeated the runs, including the expanded milestone 2 programs, on 20 November. The reviewed contract gives the calls and the logger's limits in [milestone-calls.md](cleanroom/milestone-calls.md).
  Milestone 2 acceptance boots without `CONFIG.SYS` / `AUTOEXEC.BAT` and with an empty PATH (M2-BOOT in
  `docs/cleanroom/decisions-milestones-1-4.md`), so CLS / DOSKEY
  surround is out of the contract. Text-output functions VGALOG omits still come from the standard or a
  fuller trace where EDIT needs them.
  Milestones 6 to 10 get no recording from the dirty side first (owner decision 86BOX-CONTRACT,
  24 November 2026): the clean side records the INT 10h calls of their programs itself, in 86Box
  with the clean ROM under the conditions of "Group B" below (VGALOG inside the virtual machine, or
  an emulator trace). Those traces are the clean side's own records and need no review. The pass
  conditions above are the requirement, and the pass runs are made on the card.
- **Scope of the leak review:** a clean-room implementation of milestones 1-4 and 6-13 (milestone 5 is
  dropped). What has crossed so far covers milestones 1-4, the first milestone set for the clean side
  (decision of 15 November 2026, #200). The rules of milestone 6 are written but not reviewed, and
  cross when a review clears them ([`fact-base/common/cleanroom/allowlist.md`](cleanroom/allowlist.md) "Not
  cleared"); milestones 7 to 10, 12 and 13 cross first as the pass conditions above, and their rules and
  contracts are written and reviewed as they are recorded (`docs/cleanroom/LEAK-REVIEW.md` "Scope of
  this review").

## Rules for the open-source BIOSes and emulators

Owner decision. These rules cover SeaVGABIOS, the Bochs VGABios, DOSBox-X,
DOSBox Staging and 86Box. Where the table "Open-source programs as secondary sources" below says
otherwise, these rules apply; that table stays as the record. Reading these sources is lawful: their
licences set conditions on copying, changing and distributing code, not on reading or running it,
and ideas, principles and facts are not protected (Software Directive 2009/24/EC, Article 1(2); CJEU
C-406/10, SAS Institute v World Programming). The rules exist so that the clean ROM can be shown to
be written from scratch, with no expression taken from any of these sources or, through them, from S3
or Phoenix.

The sources fall into two groups by what they are, not by project:

- **Group A, BIOS implementations:** SeaVGABIOS (`vgasrc/`), the Bochs VGABios, and the INT 10h code
  of DOSBox-X and DOSBox Staging (`src/ints/int10*.cpp`). They are programs of the same kind as the
  clean ROM, so their structure (dispatch, the order of a mode set, table layouts) is what a reader
  could take over without noticing.
- **Group B, hardware models:** DOSBox-X `src/hardware/vga_s3.cpp`, DOSBox Staging
  `src/hardware/video/vga_s3.cpp` (only where DOSBox-X says nothing) and 86Box `src/video/vid_s3.c`.
  They model the chip, so what they hold is mostly facts about it.

**For every source, both groups.**

May:

- Take facts: a formula, a mode number, a calling convention, a register's meaning or side effect, a
  return value.
- Run the emulators with the clean ROM.
- Use a source only where the data book, VBE, RBIL, Ferraro and VGATEST are silent or unclear.

Cannot:

- Copy code, comments, identifiers, the order of routines, a dispatch scheme or a table layout, or
  translate their C into assembly.
- Copy anything that may come from an S3 or other vendor video BIOS (condition 3 below): tables
  (mode lists and S3 mode numbers as tables, CRTC, sequencer and PLL value tables, per-card setup
  tables, VBE mode information contents), strings (OEM, vendor, product, sign-on), the order of
  register writes and waits that no data book requires, sets of vendor choices (FIFO values, PLL
  values per clock, default refresh rates, the set of modes and their attributes), private data
  layouts (a save area beyond IBM's, private use of the BDA, CMOS or scratch registers), reproduced
  quirks, and code translated from a BIOS. DOSBox-X and DOSBox Staging include vendor identification text in their INT 10h implementations. The same exclusion applies to identification text in 86Box. A single fact a program depends on may be cited as
  observed BIOS behaviour (`docs/cleanroom/LEAK-REVIEW.md` check 5); the
  text, the order and the full set never go into the specification or the ROM. The ROM's timings
  come from DMT and GTF, its other values from the data book.
- Have a source open while writing ROM code: read it, write the fact down in your own words, close
  the source, then work from the note or the specification.
- Prefer a source's value to the data book's. Where they differ, the data book decides and the
  difference is recorded.
- Use what an emulator returns as an expected value in a test (AGENTS.md, "Test
  tools").

Must:

- Keep a reading log: the file, the commit, the lines, why, and the fact taken.

**Group A.**

The clean implementers may:

- Run SeaVGABIOS as a black box in the emulator and compare what it returns with the specification.
- Read the SeaBIOS project documentation and the notes on its PCI option ROM header.

The clean implementers cannot:

- Read Group A source. Only the spec writers on the dirty side read it, and the facts reach the
  clean side through the specification after the leak review.
- Take a mode table format, a save area layout or an INT 10h dispatch scheme from these sources;
  IBM's public layouts are the source for those.
- Take font data from any of them. The fonts come only from Gil's FNTCOL16 collection, fetched from
  its public origin ([`fact-base/common/cleanroom/allowlist.md`](cleanroom/allowlist.md) "Public sources cleared to cross").

This replaces the earlier "the emulator to read first" for DOSBox-X's `int10_vesa.cpp` and
`int10_modes.cpp`: they implement the VBE and VGA functions, which makes them Group A. DOSBox-X's
`vga_s3.cpp` stays the first emulator source for the chip.

**Group B.**

The clean implementers may:

- Read the source for chip behaviour: register side effects, the PLL, CR67 and the colour modes, the
  graphics engine, the RAMDAC.
- Run DOSBox-X with the clean ROM (`vga bios use rom image`, `vga bios rom image`) and change its VBE
  settings to put test programs into other VBE environments.
- Run 86Box with the clean ROM under the conditions below.
- Trace every INT 10h call made to the clean ROM in 86Box, from the system BIOS's first call during
  POST onwards (owner decision 86BOX-HOST, 19 November 2026). The conditions: no video ROM in any ROM
  path 86Box searches except the clean ROM under the card's file name; a board without onboard video,
  whose system BIOS runs as the host only (run, never read, disassembled or compared); the ROM at
  C0000h read back and compared with the clean image before a trace is used. The trace shows what is
  asked of the clean ROM; a difference from the contract goes back as a question through the wall.
  For milestones 6 to 10 this trace is the contract (86BOX-CONTRACT): run each milestone's programs
  (FreeDOS 1.4, the milestone-8 games, Windows 98 SE in safe and normal mode) in 86Box with the clean
  ROM and record their calls; obtain the programs yourselves. A program may take another path when
  the clean ROM answers differently (a shorter mode list, for example), so the pass run on the card
  decides; mouse input needs a manual 86Box session.

The clean implementers cannot:

- Run 86Box or DOSBox-X with a vendor ROM: the S3, Phoenix and Cardex images, 86Box's video ROMs
  (`roms/video/`) and any machine ROM with onboard video, and the Phoenix 1.5-07 file DOSBox-X loads
  by default for `machine=svga_s3`. The one exception is the host's system BIOS from 86Box's ROM
  set, for a board without onboard video (86BOX-HOST above). Watching a vendor ROM run
  is observing it, which is dirty-side work (the oracles).
- Read the result archives of runs of the reference ROMs (`results/`, kept local and untracked).

**The leak reviewer** may read these sources, Group A included, and their tables (revised
17 November 2026): the reviewer never writes to the clean side, and having read a source helps to
see what a specification took from it. The short list the reviewer must not read is in
`docs/cleanroom/LEAK-REVIEW.md` "What the reviewer may read, and what not".

**The spec writers (dirty side)** may read Group A for facts. A fact from there goes into the
specification only with a public source that confirms it (the data book page, VBE, RBIL, Ferraro,
VGATEST), or labelled as a project design choice; never as code, and never as a table taken over.

## The parts of the clean ROM

What the clean ROM has to do besides the standard VGA functions (INT 10h AH=00h-1Ch,
[`fact-base/common/bios-rules.md`](bios-rules.md)), numbered as the specifications cite them. Parts A, B and C of
[`fact-base/common/cleanroom/`](cleanroom/) specify them (part D, the monitor sense, belonged to the dropped milestone 5 and does not cross); the milestones above decide which are needed when.

1. **Chip start-up at POST** (part A): the S3 register unlock and the lock left as found, the memory
   size, the memory clock, the PCI base, the enhanced mode set-up and the graphics engine reset. The
   memory type (CR36 bits 3-2) and the strapped timings (CR68) are the board's and left alone (POST
   may write CR68 bits 3-2, part A POST-18). The memory clock is a build input with a default of 50.11
   MHz (owner's decision MCLK-50, 15 December 2026; part A, POST-23).
2. **The S3 mode set** (part B): the packed VBE 1.2 modes 100h-117h and the return to the standard
   modes 00h-13h.
3. **VBE 1.2** (part C): 4F00h-4F08h, version 0102h, the window (bank) function, the logical scan
   line and display start, the DAC width.
4. **The conventions programs and drivers rely on** (part A): the PCI base in CR59/CR5A, the register
   state after a mode set, the indexes as found after every call.
5. **The S3 mode numbers and 4F14h** (part C, a later step): AH=00h with S3 mode numbers and the S3
   OEM functions.
6. **The PCI option ROM header and the sign-on** (part A).

Scope of the first version: the standard VGA functions; VBE 1.2 for the packed modes 100h-117h that
the card can show at 60 Hz or more, never interlaced, banked through a 64 KB window at A0000h; no VBE 2.0, no 4F15h (DDC); 4F10h
(power management, VBE/PM 1.0) since 12 December 2026 (owner decision VBE-PM); a 32 KB image, built twice into the 64 KB EEPROM image (the board
maps the upper half, #78). Optional later: a 64 KB linear window for the banked modes (milestone 11 since 29 November 2026), VBE 2.0, 4F15h.

## Secondary sources (31 October and 1 November 2026)

- **More sources the clean side may read:**
  - Michael Abrash's Graphics Programming Black Book (freely published by the author, hosted by
    Dr. Dobb's: [web.archive.org/web/20250308094138/https://www.drdobbs.com/parallel/graphics-programming-black-book/184404919](https://web.archive.org/web/20250308094138/https://www.drdobbs.com/parallel/graphics-programming-black-book/184404919)): the VGA
    hardware (latches, write modes, Mode X), not the BIOS functions.
  - David Brackeen, "256-Color VGA Programming in C", 1996 ([web.archive.org/web/20251115151342/http://www.brackeen.com/vga/](https://web.archive.org/web/20251115151342/http://www.brackeen.com/vga/)):
    a mode 13h and unchained-mode programming tutorial, mostly how a program drives the modes
    rather than how the hardware works. A check of what programs assume of the VGA modes.
  - Francois Gervais, "Programmation des cartes graphiques CGA, EGA, VGA" (Sybex): the BIOS
    functions and registers.
  - DOSEMU 1.0.1 source: its VGA emulation and video BIOS tables and formulas, as facts.
- **Open-source programs as secondary sources** (checked 1 November 2026). They are public and the
  clean side may read them, but they rank below the standards and the data book, as VGADOC does:
  where they disagree, the standard or the data book decides. Three conditions:
  1. Facts (a formula, a mode number, a calling convention, a timing) may be cited in the
     specification. No code of theirs goes into the ROM, which is MIT and written from scratch
     ("Decisions").
  2. An emulator models what programs needed, not the chip: no display FIFO, no memory timing,
     simplified CRTC values. Its values are checked against the data book before they are used.
  3. A secondary source may carry content taken from a vendor's video BIOS: tables (mode lists,
     register value tables, per-card setup), strings (OEM, vendor, product, sign-on), the order of
     register writes and waits that no data book requires, sets of vendor choices (FIFO values, PLL
     values per clock, default refresh rates, the set of modes and their attributes), private data
     layouts, reproduced quirks, and code translated from a BIOS. Cite single facts from it as
     observed BIOS behaviour (`docs/cleanroom/LEAK-REVIEW.md`, check 5), and
     only where a program depends on them; never copy the text, the order or the full set. Facts any
     compatible BIOS must match stay allowed this way: an S3 mode number a program sets, an OEM
     function number, a return value programs test, a quirk a named program needs.

  | Source | Licence | Use |
  | --- | --- | --- |
  | SeaBIOS and SeaVGABIOS (the comparison implementation, the upstream SeaBIOS source) | LGPLv3 | Group A ("Rules for the open-source BIOSes and emulators" above): spec writers only. The PCI option ROM call (AX = bus, device and function) and the "PCIR" data structure its build script writes; the standard INT 10h functions and IBM's parameter tables; facts only, no code goes into the ROM (owner decision) |
  | DOSBox-X (`src/hardware/vga_s3.cpp`, `src/ints/int10_vesa.cpp`, `int10_modes.cpp`) | GPL 2 or later (file headers) | `int10*.cpp` is Group A and `vga_s3.cpp` Group B ("Rules for the open-source BIOSes and emulators" above). The emulator to read first (owner decision): cross-check of the S3 PLL formula, CR67 and the high-colour modes, the S3 mode numbers and the VBE functions. Closer to our chips than DOSBox Staging: it models the Vision864, Trio32/Trio64 and Trio64V+ as separate cards (CR2E 11h for the Trio64, revision 40h for the Trio64V+) and cites the Vision864 and Trio32/Trio64 data books in its comments; condition 3 for its mode tables |
  | DOSBox Staging (`src/hardware/video/vga_s3.cpp`, `src/ints/int10_vesa.cpp`, `int10_modes.cpp`) | GPL 2 or later (SPDX header) | `int10*.cpp` is Group A and `vga_s3.cpp` Group B ("Rules for the open-source BIOSes and emulators" above). Lower tier: read only where DOSBox-X says nothing. Cross-check of the S3 PLL formula, CR67 and the high-colour modes, the S3 mode numbers and the VBE functions; condition 3 for its mode tables |
  | X.Org server `hw/xfree86/common/vesamodes` | XFree86 Project licence (MIT style) | 34 modelines "distilled from" VESA DMT 1.0 Rev. 0.8 (1998): pixel clock, horizontal and vertical totals, sync positions and polarities, for example 640x480 at 60 Hz (25.175 MHz, 800 x 525), 800x600 at 60 Hz (40 MHz, 1056 x 628), 1024x768 at 60 Hz (65 MHz, 1344 x 806). A stand-in for DMT until DMT itself is at hand |
  | X.Org xf86-video-s3 | See the licence in each file | The public data books and cleared chip rules supply the PLL ranges needed here. The leak reviewer does not read S3's own driver source. |
  | Linux `drivers/gpu/drm/drm_edid.c`, the table `drm_dmt_modes[]` | MIT | The DMT modes as a second copy, to check `vesamodes` against |
  | Linux `drivers/video/fbdev/core/modedb.c`, `vesa_modes[]` | GPL 2 (the kernel's COPYING) | DMT timings, facts only (GPL 2 only) |
  | 86Box `src/video/vid_s3.c` (from PCem) | GPL 2 (COPYING; the file header states no "or later") | Group B ("Rules for the open-source BIOSes and emulators" above). A closer model of the Trio64 than DOSBox (register behaviour, the high-colour modes); facts only |
  | FreeDOS MODE (`modevga.c`, `modecon.c`, github.com/FDOS/mode) | GPL 2 ("GPL (v2)" in the headers, no "or later"): facts only | A client of the standard functions: 25, 28, 43 and 50 lines through the AH=11h font loads and AH=12h BL=30h scan lines, 40 and 80 columns, and 132 columns through the VBE text modes: it lists 4F00h, takes every mode whose 4F01h attributes say supported text mode (XResolution and YResolution in characters) and sets it with 4F02h. A BIOS without VBE text modes (108h-10Ch) gives no `MODE CON COLS=132` |
  | FreeDOS DISPLAY (github.com/FDOS/display) | GPL 2 or later | Code page switching on CGA, EGA and VGA: which font loads (AX=1100h, 1110h) it makes and how it reloads the font after a mode set; what DOS programs expect of AH=00h and the font functions |
  | FreeDOS GRAPHICS (github.com/FDOS/graphics) | GPL 2 (COPYING): facts only | Screen printing: the memory layout of the CGA, EGA and VGA graphics modes and of MDA/Hercules, read pixel by pixel; a check of the mode table's memory organisation |
  | FreeDOS NANSI (github.com/FDOS/ansi) | GPL 2 or later | An ANSI console driver: its use of the BIOS text output (AH=02h, 06h, 07h, 09h, 0Eh) and of the BIOS data area fields (columns, rows at 0040:0084h, cursor positions, active page) |
  | FreeDOS FDAPM (`dpmsfunc.asm`, github.com/FDOS/fdapm) | GPL 2 or later | Monitor power states through VBE/PM 4F10h; for when 4F10h comes into scope |

  None of them answers the memory refresh, the board's CR5C wiring or the memory timing: those need the
  datasheet of the card's memory chips and the board itself.
