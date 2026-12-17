# Ranked information sources for the clean room

What the clean side may rely on, in order of authority, for a Trio64 ROM and milestones 1-4
on the DSP-3364P. Recorded 6 November 2026. The process is in
[`cleanroom-facts/common/clean-room.md`](../clean-room.md). Copies kept in this repository are catalogued in
[`docs.md`](../../../docs.md) "Third-party reference texts" and [`datasheets/`](../../../datasheets).

A source counts only for its own subject. When two sources disagree, the one that owns the
subject wins. A guide does not add a requirement the standard does not have.

Among the VGA behaviour guides, Ralf Brown's Interrupt List outranks Ferraro's book (owner,
6 November 2026). Both outrank VGADOC. None of those three outranks the S3 data book, the PCI
specification, a VESA standard, the card's DRAM data sheet, or the IBM BIOS technical reference.

## 1. Standards and data books

Cite these first.

| Order | Source | Authority for |
| --- | --- | --- |
| 1 | S3 Trio32/Trio64 data book, March 1995, in [`datasheets/`](../../../datasheets/) | The chip: wake-up, unlock, PCI configuration, memory, clocks, registers |
| 1a | S3 Trio64V+ data book, DB018-A, July 1995, and the Trio64V2/DX & GX preliminary book, both in [`datasheets/`](../../../datasheets/) | The Trio64V+ and Trio64V2 registers and limits. The V2 book's section 4 is titled "Register Changes from the Trio64V+": it lists only what differs, and a register it does not list keeps its Trio64V+ book description (the Inheritance convention of [`cleanroom-facts/s3/chip-rules.md`](../../s3/chip-rules.md)) |
| 2 | PCI Local Bus Specification 2.3, section 6.3, [`standards/pci/pci23.pdf`](../../../standards/pci/pci23.pdf). Extract: [`primary-extracts/pci-2.3-section-6.3.md`](primary-extracts/pci-2.3-section-6.3.md) | The option ROM image: header, PCIR, initialisation entry, AX = bus/device/function, checksum |
| 2a | The PCI ID database `pci.ids`, version 2026.11.09, [github.com/pciutils/pciids](https://github.com/pciutils/pciids/blob/master/pci.ids), not kept in this repository (SHA-256 `78ad8a9c006924ea1ec7932e481eaa4c85ceb7fd59b8722c8a08e2f24fadf90e`; GPL 2+ or 3-clause BSD per the file header; public source for the clean side, owner decision) | The PCI vendor:device IDs and names (vendor 5333 "S3 Graphics Ltd.": 8811, 8812, 8814, 8901, 8904, 8A13). Hardware facts, cited as PCI-IDS. Not a source for silicon revisions (CR2F) or boards |
| 3 | The DRAM data sheet of the parts on the card. V53C16256H for the DSP-3364P is in [`datasheets/`](../../../datasheets/) | Power-up and refresh, and how high the memory clock may go on that card. The chip book still sets the chip's own maximum |
| 4 | VBE 1.2, VS911022, [`standards/vesa/vbe12.txt`](../../../standards/vesa/vbe12.txt) | The VBE version this ROM reports. Milestone 4 calls (4F00h, 4F01h, 4F02h, the window) |
| 5 | VBE 2.0, [`standards/vesa/vbe20.pdf`](../../../standards/vesa/vbe20.pdf) | Read with 1.2. It clarifies those functions and records what 2.0 added. Milestone 4 does not take a 2.0-only requirement from it |
| 5a | VBE/PM 1.0, VESA BIOS Extensions / Power Management, approved 4 February 1994, [`standards/vesa/VBEPM10.pdf`](../../../standards/vesa/VBEPM10.pdf) (in the main checkout; VESA standards are clean sources, owner's decision) | 4F10h at first hand: section 3.2, subfunctions 00h (capabilities: BL the version, BH the states), 01h (set: 00h On, 01h Standby, 02h Suspend, 04h Off, 08h Reduced On; 014Fh when a state is not available), 02h (get). VBE 2.0 5.7.1 and appendix 3 summarise it. It leaves the sync signals of each state to DPMS 1.0 |
| 6 | VBE 3.0, owner's copy `vbe3.pdf` (September 1998). Not posted here: VESA allows only VBE 2.0 online | Read where it clarifies VBE 2.0. It does not add VBE 3 functions to milestones 1-4 |
| 7 | VESA DMT 1.0 Rev. 10, [VESA-DMT-1.10.pdf](https://glenwing.github.io/docs/VESA-DMT-1.10.pdf) (public copy), and VESA DMT 1.13, a source as well (owner decision SRC-DMT, 15 December 2026) | 640x480 at 60 Hz, and later DMT modes |
| 8 | IBM "Personal System/2 and Personal Computer BIOS Interface Technical Reference", April 1987; a scanned copy is at the Internet Archive: [archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663](https://archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663) | INT 10h and the BIOS data area, where that book states them |
| 8a | Ed McNierney and Kent Quirk, "The VGA Compatibility Test", PC Tech Journal, November 1988, page 48 — VGATEST, declared a **public source** by the owner (a mass-market magazine publication, not vendor material). The magazine is downloadable from [pcjs.org/documents/magazines/pctj](https://www.pcjs.org/documents/magazines/pctj/) (the project holds the full issue text, 8 November 2026). The test distribution itself — PCTECHline's VGATEST, mirrored on the SimTel CD-ROM as [VGATEST2.ZIP](http://cd.textfiles.com/simtel/simtel/DISK2/DISC1/VGA/VGATEST2.ZIP) — is **allowlisted material** (owner decision); it also survives at The Programmer's Corner BBS archive ([pcorner.com/list/GRAPHUTI/VGATEST.ZIP](https://www.pcorner.com/list/GRAPHUTI/VGATEST.ZIP/); READ.ME dated 08-Nov-1988, copyright 1988 Ziff Communications Co.). The project holds the ZIP's contents (CRTC.COL, GENERAL.COL, DSTATE.COL, DAC.COL + .MON variants, READ.ME, VGATEST.EXE, ROMDATE.EXE), fetched 8 November 2026 and verified: DAC.COL is byte-for-byte Ferraro Table 8.14 (all 256 entries), CRTC.COL carries the 400-line cursor pair 0Dh/0Eh for modes 00h-03h, and DSTATE.COL's state blocks give the 0040:0066h and offset-2Dh values cited in bios-rules. VGATEST.EXE itself was run in the emulator on 14 November 2026 (src/emu/tests.py t_vgatest, the #200 exhibit check): all 18 tests pass on our ROMs and the stock references except the known model and mode-10h font lines (see the VGATEST-PUB decision) | The IBM VGA behaviour that only it publishes: the mode-set clear fills and extents, the state block 1Bh cursor pairs and 0040:0066h values, the CGA graphics scroll fill, the graphics glyph background, and the cursor-emulation translation rule (quoted in B01-4) |

VESA DPMS 1.0 (August 1993) is not in hand. When it is, it sits in this group for the sync states of 4F10h. Until then the DPMS notes in section 3 (row 15) are the stand-in; the ROM's 4F10h (owner's decision of 12 December 2026) rests on them for which sync each state stops, and on the data books for how SR0D stops it.

## 2. Guides to those standards

Use these when the standard is silent or hard to apply.

| Order | Source | Sits under |
| --- | --- | --- |
| 9 | Ralf Brown's Interrupt List, release 61 (16 July 2000), in [`standards/rbil-all/`](../../../standards/rbil-all/) (the BIOS data area in `MEMORY.LST`, tables M0024-M0027; the notice in `INTERRUP.1ST`); official source: [www.cs.cmu.edu/~ralf/files.html](https://www.cs.cmu.edu/~ralf/files.html) | The first guide for INT 10h and the BIOS data area |
| 10 | Ferraro, "Programmer's Guide to the EGA, VGA, and Super VGA Cards", 3rd edition (1994, ISBN 0-201-62490-7); a readable copy is at the Internet Archive: [archive.org/details/programmersguidetotheegavgaandsupervgacardsbyrichardf.ferraro19943rdedition](https://archive.org/details/programmersguidetotheegavgaandsupervgacardsbyrichardf.ferraro19943rdedition); the owner supplied the full text on 8 November 2026 (a public book, so the copy is clean: owner decision SRC-FERRARO, 15 December 2026; kept untracked and not distributed; the tables cited in bios-rules were read legible from it) | The same VGA behaviour, where the Interrupt List is silent. Table 9.23 documents the bytes `IBM` at `C000:001E` |
| 11 | [Finn Thøgersen's VGADOC](https://web.archive.org/web/20081217030257/http://home.worldonline.dk/finth/), 4b, the nine files in [`standards/thoegersen/`](../../../standards/thoegersen/) | VBE, the VGA registers, and the S3 book. It has errors; the standard wins. `VESA.TXT` records 4F10h as 00h On, 01h Standby, 02h Suspend, 04h Off |
| 12 | Brad Haakenson, "Examining the VESA VBE 2.0 Specification", Dr. Dobb's Journal, July 1995 ([jacobfilipp.com/DrDobbs/articles/DDJ/1995/9507/9507h/9507h.htm](https://jacobfilipp.com/DrDobbs/articles/DDJ/1995/9507/9507h/9507h.htm)); the author was the manager of advanced software research at Cirrus Logic and a member of the VESA Software Standards Committee | A guide to VBE 2.0 by a VESA committee member: the mode-attribute flags, the linear-frame-buffer and clear-memory bits (it documents the pre-2.0 bit-7 ambiguity: "some programs were written using bit 7 when setting a single-byte mode"), 4F04h/4F05h/4F06h/4F07h and the protected-mode interface. Read under VBE 1.2/2.0; milestones 1-4 take no 2.0-only requirement from it |
| 12a | VBE 1.0 (VS891001) and Brad Haakenson, "Examining the VESA VBE 2.0 Specification" (July 1995) | How VBE 1.2 and 2.0 relate. They sit under the VBE 2.0 text, which is row 5 |
| 13 | The CGA Compatibility Tester ([github.com/MobyGamer/CGACompatibilityTester](https://github.com/MobyGamer/CGACompatibilityTester)): tests ISA video cards for register-level compatibility with CGA. **A reading only — not allowlisted** (owner note): a modern third-party test tool, useful to compare what a compatibility suite checks (its CGA register and behaviour coverage) against VGATEST's; no citation of it as a source of IBM behaviour, and nothing from it crosses to the clean side unless separately allowlisted after review |
| 13a | X-VESA 2.0.0 by Marco Pistella ([github.com/Marco-Pistella/X-VESA](https://github.com/Marco-Pistella/X-VESA); GPL-3.0; announced on the FreeDOS mailing list, [sourceforge.net/p/freedos/mailman/message/59344451](https://sourceforge.net/p/freedos/mailman/message/59344451/)): a DOS diagnostic for VBE 1.0 to 3.0 on real hardware. It lists and decodes every VESA mode, and runs functional tests and measurements: VRAM speed and reliability, scan timing, virtual resolutions, and the EDID. **A reading only, not allowlisted** (owner, 23 November 2026), like row 13: useful to compare what a VBE test suite checks with VALIDATE and VBESHOW, and to run against the clean ROM on a card. It is not cited as a source of VBE behaviour: the VBE texts (rows 4-6) are the source. Its source code is a third-party program, not a BIOS; nothing from it crosses unless separately allowlisted after review. Its video BIOS ROM dump is never run on a card with a vendor BIOS on the clean side. Its timing and VRAM results mean nothing in an emulator (the author's note) |
| 13b | CT.EXE, "CGA/MDA/HGC card modes test" v7.70R, (c) 2023 Emil Mammadov (the VOGONS user i386; [vogons.org/viewtopic.php?t=96231](https://www.vogons.org/viewtopic.php?t=96231), the post [p=1194507](https://www.vogons.org/viewtopic.php?p=1194507#p1194507); the distribution CT770R.zip, [vogons.org/download/file.php?id=173930](https://www.vogons.org/download/file.php?id=173930), SHA-256 `1a195474d56ccf2d84a27c52d86d77da6beb601be85b88c67dabcccd8dd69652`, holds the EXE, its MASM 5.1 source and test images): visual tests of CGA, MDA and Hercules cards, and of how well an EGA or VGA matches the original CGA. It is not public domain: it carries a copyright notice and no licence terms, so it is not kept in this repository and is not redistributed; each side downloads it from that link. **A reading only, not allowlisted** (owner, 23 November 2026), like rows 13 and 13a: run on the clean ROM on a card, it shows by eye how the CGA modes (00h-06h) and the monochrome text mode (07h) look; it is not cited as a source of IBM behaviour, and nothing from it crosses unless separately allowlisted after review. Its Hercules tests run only on a Hercules card and do not apply to a VGA |

## 3. Secondary explanations

Useful, and not a specification.

| Order | Source | What it is good for |
| --- | --- | --- |
| 14 | X11 DPMS client, 1996 (`dpms.h`, `dpmsconst.h`, `dpmsproto.h`, `DPMS.c`). What it states: [`cleanroom-facts/common/clean-room.md`](../clean-room.md) "The X11 project" | Level names only: version 1.2, On 0, Standby 1, Suspend 2, Off 3, and the timeout order. Off is 04h in 4F10h. No sync-line behaviour |
| 15 | DPMS explanations, not the 1993 standard. The charter.net page ("PC Monitor DPMS specification explanation", archived 22 June 2018 at the Wayback Machine; copy in [`standards/vesa/DPMS monitor specification.html`](<../../../standards/vesa/DPMS monitor specification.html>), in the main checkout), and the link collection at [VESA Display Power Management Signaling](https://grokipedia.com/page/VESA_Display_Power_Management_Signaling) | The sync map: On both active, Standby horizontal inactive and vertical pulsed, Suspend horizontal pulsed and vertical inactive, Off both inactive. The collection cites the X.Org DPMS extension for that table. It is a finding aid, not a text to implement from |
| 16 | Toby Opferman, "How To Use Super VGA (VESA 1.x Non-Linear)" | How a program calls 4F02h and 4F05h. An application note, below VBE 1.2 |
| 17 | Michael Abrash, Graphics Programming Black Book (1997; the author published it freely, Dr. Dobb's hosts the chapters: [web.archive.org/web/20250308094138/https://www.drdobbs.com/parallel/graphics-programming-black-book/184404919](https://web.archive.org/web/20250308094138/https://www.drdobbs.com/parallel/graphics-programming-black-book/184404919)) | How the VGA hardware behaves, from the programmer who programs it directly: latches, write modes, chain-four and unchained memory, the CRTC behind Mode X and 360x480, the split screen, the DAC. IBM's VGA only: no BIOS functions, nothing SVGA or S3. It sits under the data book and IBM's technical reference, and it says nothing a BIOS implementer needs beyond the hardware facts |
| 18 | David Brackeen, "256-Color VGA Programming in C", 1996 ([web.archive.org/web/20251115151342/http://www.brackeen.com/vga/](https://web.archive.org/web/20251115151342/http://www.brackeen.com/vga/)) | A five-part C tutorial: mode 13h pixels, lines, bitmaps, the DAC palette, then unchained mode. It teaches how a program drives the modes, not how the hardware works, and its own author disclaims its accuracy and its code. A low check of what programs assume, below Abrash |

## 4. Authoritative in their own subject, not for milestones 1-4

GTF 1.1, E-DDC 1.2, DDC/CI 1.1 ([VESA-DDCCI-1.1.pdf](https://glenwing.github.io/docs/VESA-DDCCI-1.1.pdf), public copy, 29 October 2004: the I2C command channel over DDC, used with MCCS below), E-EDID Release A Revision 2, Joe Miseli's 2007 Xorg EDID talk, VBE/SCI 1.0, and VBE/AF 0.7. Keep them for later timings, DDC, or EDID. VBE/SCI and VBE/AF are not functions of this ROM.

CVT 1.2 (copyright 2003-2013; the file checked 6 November 2026) is not a source for a 1995-1999 VGA BIOS. It defines timings from 2003 onward. It does not contain the IBM VGA timings or a video BIOS. The one occurrence of "VGA" in it is the name "quarter-VGA" for 320x240. A second copy of the same PDF adds nothing.

MCCS 2.2a (VESA Monitor Control Command Set, 13 January 2011, copyright 2006-2011) is not a source for that BIOS either. It is VCP codes a monitor accepts over DDC/CI. It has no VGA mode set and no option ROM.

A monitor made after 2003, including one from 2013, does not change this when it is plugged into the VGA connector. It locks to the timings the card already sends (IBM and DMT). It does not ask the BIOS to compute CVT timings. MCCS is only for optional controls such as brightness, and the picture does not depend on it.

## 5. Not a behaviour source

- Gil's FNTCOL16 collection (public origin and file hashes: [allowlist.md](allowlist.md) "Public sources cleared to cross"; the clean side fetches it there) is the glyph bits, with his notice. It does not say how a mode set loads a font.
- A reference BIOS image, an oracle, or a Phoenix observation checks a result. It is not a source to cite.

## How to use the order

Milestone 1 reads rows 1, 2, 3 and 8, then 9 and 10. VBE and DMT are not required for POST text.

Milestone 4 reads rows 4, 5 and 7 with those: VBE 1.2 for the calls, VBE 2.0 beside it, and DMT for 640x480 at 60 Hz. VBE 3.0 (row 6) is read with VBE 2.0 where it clarifies 2.0, and it adds no milestone 1-4 function.
