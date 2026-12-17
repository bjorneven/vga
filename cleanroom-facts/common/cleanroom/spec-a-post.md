# Part A: POST, caller conventions and the option ROM (general rules)

The rules of part A that do not depend on the chip: the BIOS data area and the vectors at POST,
the conventions every INT 10h call keeps, and the PCI option ROM image. The chip's own start-up
(identification, unlock, memory, clocks and the chip's registers after POST) is chip-specific: for
the S3 Trio64 family it is in
[docs-s3/cleanroom/spec-a-post.md](../../s3/cleanroom/spec-a-post.md).

Split on 12 December 2026 into the general rules (`cleanroom-facts/common/`) and the S3 ones (`cleanroom-facts/s3/`). Every
rule keeps its ID and its wording, and every open question its number; a number missing here is
in the other file.

## Conventions

- **IDs.** `POST-n` the start-up, `CONV-n` the conventions other software relies on, `ROM-n` the option
  ROM image. An ID is never reused for another rule.
- **Sources.** T32/64: S3 Trio32/Trio64 Integrated Graphics Accelerators, March 1995, cited by section
  or register (for example "T32/64 11.2.1", "T32/64 CR36"). Rule IDs of [`cleanroom-facts/s3/chip-rules.md`](../../s3/chip-rules.md)
  (`PLL-1`, `T64-MEM-3`, ...) and [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) (`BDA-14`, `B00-9`, ...) stand for the source
  those files give. PCI 2.3: PCI Local Bus Specification revision 2.3, section 6.3 (expansion ROMs:
  the ROM header, the PCI data structure, the initialisation entry and the device address in AX,
  shadowing); [`standards/pci/pci23.pdf`](../../../standards/pci/pci23.pdf) and extract
  [`primary-extracts/pci-2.3-section-6.3.md`](primary-extracts/pci-2.3-section-6.3.md)
  (added as the source on 2 November 2026,
  #145; the PDF landed in-tree
  5 November 2026). The subsection numbers cited (6.3.1.1, 6.3.1.2, 6.3.3.1) are the same in
  revision 2.1, which the rules first cited. V53C16256H: Mosel Vitelic V53C16256H data sheet,
  Rev. 2.3, June 1998, a DRAM of the test cards
  ([`datasheets/dram/V53C16256H.PDF`](../../../datasheets/dram/V53C16256H.PDF); extract
  [`primary-extracts/v53c16256h-power-up-and-refresh.md`](primary-extracts/v53c16256h-power-up-and-refresh.md)).
  The other DRAMs fitted on the test cards: Hitachi HM514260A, Mitsubishi M5M44260CJ, Toshiba
  TC514256AP and Mosel Vitelic V53C16258H, in [`datasheets/dram/`](../../../datasheets/dram/); extract
  [`primary-extracts/dram-power-up-initialization.md`](primary-extracts/dram-power-up-initialization.md).
  VGADOC: Finn Thoegersen's VGADOC 4b,
  [`standards/thoegersen/`](../../../standards/thoegersen/) (PCI.TXT, S3.TXT). VBE 1.2: the VESA BIOS
  Extension 1.2 ([`standards/vesa/vbe12.txt`](../../../standards/vesa/vbe12.txt); extract
  [`primary-extracts/vbe-1.2-status-and-ah0f.md`](primary-extracts/vbe-1.2-status-and-ah0f.md)).
  "README Windows 9x": the black-box record of S3's Windows 9x driver in
  [README.md](../../../README.md), section "Windows 9x driver test" (kept by the project owner). "Project rule": a decision of
  this project recorded in AGENTS.md ("Hard rules for the ROM"); it is
  binding for our ROMs but is not a data book requirement.
- **Strength.** *must*: the data book says must, never or illegal, or a program or driver fails
  without it, or a project rule; a violation is a FAIL. *should*: documented good practice, or the
  data book's power-on value where it states no requirement; a WARN at most. *note*: information the
  implementer needs; never a FAIL.
- **Checked by.** An existing test (S3ROM or VALIDATE result line, emulator test in [`src/emu/tests.py`](../../../src/emu/tests.py)),
  or "not checked" with the test that would check it. S3ROM and VALIDATE run on the card and in the
  emulator; the emulator's Trio64 model (`--chip 764`) has limits listed under "Emulator limits".

## Memory: size, type and the strapped timings

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-42 | POST performs no monitor sense (M-SENSE): the SENSE mechanism of the data book (the RAMDAC analog comparators drive the internal SENSE signal active low when any AR, AG or AB output exceeds 330 mV +/- 20%; read at STATUS_0 (3C2h) bit 4, Monitor Sense Status; the book says the information "can be used to detect the existence and type of monitor") is not used, and monochrome output is not supported in milestones 1-4. POST behaves as on a colour monitor: the power-on mode is 03h (POST-34), 0040:0089h bit 2 (monochrome display) = 0 and bit 1 (grey summing) = 0 (BDA-16), 0040:0087h bit 1 (mono monitor) = 0 (BDA-14). A program can still turn grey summing on for its own mode sets (AH=12h BL=33h, B00-12). The sense itself is milestone 5 | project design choice (`decisions-milestones-1-4.md` M-SENSE); T32/64 8.4, section 14 STATUS_0 (the mechanism, permissive); bios-rules BDA-14, BDA-16, B00-12 | must | emu t_post (0040:0089h bits 2 and 1 and 0040:0087h bit 1 after POST) |

## Enhanced registers and the graphics engine at POST

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-34 | POST ends in mode 03h, set as by INT 10h AH=00h AL=03h with the clear (B00 rules of [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md)), after the S3 registers hold the values of POST-36. Mode 03h is the power-on default mode on a colour display: the IBM BIOS reference, Figure 2-4 notes item 5, page 2-13: "The power-on default mode with a color display attached is 3" (extract [`primary-extracts/ibm-bios-power-on-mode-and-mono-state.md`](primary-extracts/ibm-bios-power-on-mode-and-mono-state.md)) | bios-rules B00-1 to B00-22, BDA-2; IBM power-on mode (the extract) | must | emu t_post (POST returns, INT 10h vector at C000h); VALIDATE 'Mode 03h' (run after POST) |

### BIOS data area, vectors and the sign-on at POST

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-37 | POST sets up the VGA fields of the BIOS data area and the video vectors as [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) describes: 0040:0087h-008Ah (BDA-14, BDA-15, BDA-16, BDA-18), 0040:00A8h (BDA-19), INT 10h, INT 1Fh, INT 43h (TAB-28) and INT 42h/INT 6Dh (TAB-30), then the mode 03h of POST-34 sets the per-mode fields (B00-19) | BDA-14 to BDA-19, TAB-28, TAB-30, B00-19 | must | emu t_post (INT 10h vector at C000h); not checked: the whole 0040:0049h-00ABh after POST against the IBM state block of mode 03h |
| POST-38 | POST writes no S3-specific field into the BIOS data area or into memory outside the VGA fields of BDA-20: no public source defines one for an S3 BIOS, and the memory size is reported as POST-19 says | BDA-20; VGADOC S3.TXT (no BIOS data area field) | must | not checked: an emulator comparison of 0040:0000h-00FFh before and after POST, outside the BDA-20 fields |

## Conventions other software relies on

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| CONV-4 | Project design choice: 32-bit callers: every INT 10h function returns the bits 31-16 of EAX, EBX, ECX, EDX, ESI, EDI, EBP and ESP as the caller gave them, and DS and ES unchanged, unless the function defines a 32-bit or segment result. A function that calls the PCI BIOS restores what that call may change ("EAX, EBX, ECX and EDX may be modified") | AGENTS Clean-room rules: Project choices and Assembly conventions; this specification's explicit register-preservation/bounded-wait policy; VGADOC PCI.TXT (INT 1Ah B109h notes) | must | emu t_windows (the dirty-upper-halves run: callers that pass 32-bit registers) |
| CONV-5 | Project design choice: Every INT 10h function returns when called with interrupts disabled and with no timer tick arriving: no wait (PLL settling, retrace, engine idle) depends on IRQ 0 or the BIOS tick count at 0040:006Ch alone; waits end on a bounded count of I/O reads or on a hardware status | AGENTS Clean-room rules: Project choices and Assembly conventions; this specification's explicit register-preservation/bounded-wait policy | must | emu t_windows (IF = 0, no tick, every call returns) |
| CONV-6 | POST obeys the same: no wait in POST depends on the BIOS tick (the system BIOS may run option ROMs with interrupts off) | Project design choice (as CONV-5); PCI 2.3 6.3.3.1 (no interrupt state is promised to the initialisation code) | should | not checked: run `m.post()` with the model's tick frozen (`m._ticks = lambda: 0`) |
| CONV-7 | After supported graphics calls, AH=00h AL=03h restores the standard mode-03h registers, palette and BIOS state. AL=83h preserves text memory and sets 0040:0087h bit 7 as B00-4 specifies. Hardware DAC width remains 6-bit; implementing 4F08h is not required for this rule | B00-4, B00-11, B00-22 | must | not checked: AH=00h AL=03h after mode 13h and after 4F02h 101h |
| CONV-9 | This ROM chooses to preserve the index registers it touches (at least the sequencer index 3C4h; also 3CEh and the CRTC index at 3D4h/3B4h as found). The standard attribute-controller behavior is specified separately by B00-9 and B10-4. DAC read and write indexes are not covered | project rule (AGENTS.md); `decisions-milestones-1-4.md` | must (3C4h), should (3CEh, 3D4h) | S3ROM 'VBE 4F05 regs, SR index, CR6A, planar, LFB' (fail 2: 3C4h after 4F05) |
| CONV-14 | After POST the index registers point at standard registers, not at a lock key register: 3C4h = 04h (SR04), 3CEh = 06h (GR06) and 3D4h = 0Fh (CR0F). A program that writes 3C5h, 3CFh or 3D5h before setting the index then writes a standard register, as on the cards such programs were written for. The values were observed after DOS had started (DOS prints through INT 10h before a program runs), which CONV-9 does not change | Black-box observation (the three index values a program reads after DOS has started); project design choice (index registers on standard registers, not lock keys); decision IDX-POST | should | not checked |

## The option ROM image

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| ROM-1 | Expansion ROM header: offset 00h-01h = 55h AAh; 02h = the image length in 512-byte units, 40h for 32 KB; 03h = the initialisation entry (called far by the system BIOS, returns far); 18h-19h = the offset of the PCI data structure. The 8-bit sum of all bytes of the length given at 02h is 00h | PCI 2.3 6.3.1.1, 6.3.3.1 and 6.3.3.1.3 | must | S3ROM 'ROM ROM checksum (C000:0000-7FFF) = ' (sum over the 32 KB at C000h, read after POST); not checked in the image: a build test |
| ROM-3 | The 32 KB image is padded to its full 32768 bytes (unused bytes 00h) and the checksum of ROM-1 covers them all | Project fixed 32 KB image policy; PCI 2.3 section 6.3.3.1.3 checksum requirement | must | S3ROM 'ROM ROM checksum (C000:0000-7FFF) = ' |
| ROM-5 | Because the PCI data structure declares one 32 KB image with the last-image bit, firmware that reads the ROM through the ROM base register uses the first 32 KB of the window and ignores the copy | PCI 2.3 6.3.1 (image chaining by length and indicator) | note | not checked |
| ROM-6 | If INIT modifies its shadowed image, it must leave a correct byte checksum over the runtime length. This project keeps the size byte 40h and its PCIR structure fixed; PCI 2.3 itself permits a smaller runtime length. | Project fixed 32 KB image policy; PCI 2.3 section 6.3.3.1.3 checksum requirement | must | S3ROM 'ROM ROM checksum (C000:0000-7FFF) = ' (reads the shadowed copy after POST) |
| ROM-7 | The ROM's code and data fit the 32 KB image with real-mode code for a 486 or later: 32-bit registers and operands in real mode are allowed, no instruction newer than the 486 (no CPUID, RDTSC or CMOVcc), and no switch to protected mode (callers may run in virtual-8086 mode); the image runs from C000h after the system BIOS has copied it there | Milestone 1-4 owner decision; the 486 minimum: **project design choice** (CPU-486 in decisions-milestones-1-4.md, 19 November 2026); PCI 2.3 section 6.3.3.1 (VGA execution at C0000h); project image budget | must | the build (size check) |
| ROM-8 | The ROM uses its own identification wording and version. Any project version suffix is an explicit naming policy (AGENTS.md -pN). No reference BIOS wording, "Version " literal, or byte placement in the first 256 ROM bytes is prescribed | project rule (AGENTS.md); `decisions-milestones-1-4.md` | should | not checked: a build or card check of the clean ROM's chosen sign-on |
| ROM-9 | The image may carry the three bytes "IBM" (49h 42h 4Dh) at 1Eh-20h, where Ferraro Table 9.23 places the IBM compatibility mark that, it says, several software products test; allowed, not required, since no public standard or demonstrated client requires it (open question 13). No other identification field or placement is prescribed | Ferraro Table 9.23; **project design choice** (decision ROM-IBM in `decisions-milestones-1-4.md`, 15 December 2026; Q-2026-12-13-1) | note | not checked |
| ROM-10 | Neither the ROM image nor its source names a BIOS vendor or carries a BIOS vendor's brand or trademark: not the image's strings, and not the source's code, comments, identifiers, file names or build scripts. Both may name the chip maker and the chip ("S3", "Trio64", "86C764X"); the identification text of ROM-8 and POST-39 names them, so that hardware information tools that read the video BIOS text (HWiNFO, for example) identify the card. The mark at 1Eh that ROM-9 allows is the one exception: it names IBM as the compatibility mark, not as the maker of this ROM | **project design choice** (decision ROM-NAMES in `decisions-milestones-1-4.md`, 21 November 2026); the chip names: T32/64, PCI-IDS | should | not checked: a build check that searches the built image and the source tree for BIOS vendor names (the list the clean side's own, from its public sources) and fails on a hit |

## Open questions

13. **[Answered - public-source survey, 14 November 2026]** (#200 E1) **Additional identification fields.** Ferraro Table 9.23 describes an IBM compatibility mark in the public VGA ROM layout, but the survey identified no milestone-1-4 client requiring this ROM to reproduce it. ROM-9 remains the project decision: no additional identification bytes or placement are prescribed. The ROM uses its own identification text under ROM-8. Revisited 15 December 2026 (Q-2026-12-13-1, decision ROM-IBM): the ROM may carry the mark (ROM-9); still no program is known to test it.

## Tests to add (traceability)

- A build test: header, PCI data structure, checksum, padding and the two identical halves (ROM-1 to
  ROM-4).

## Missing documents

PCI 2.3 section 6.3 (ROM-1, ROM-2, ROM-5, ROM-6, POST-1) is in
[`standards/pci/pci23.pdf`](../../../standards/pci/pci23.pdf) with extract
[`primary-extracts/pci-2.3-section-6.3.md`](primary-extracts/pci-2.3-section-6.3.md). The V53C16256H
sheet (POST-41, MODE-130) is in [`datasheets/dram/V53C16256H.PDF`](../../../datasheets/dram/V53C16256H.PDF);
the other fitted DRAM sheets (POST-41) are beside it, with extract
[`primary-extracts/dram-power-up-initialization.md`](primary-extracts/dram-power-up-initialization.md).
VGADOC PCI.TXT still covers the PCI BIOS calls and the configuration header, not the ROM format.
