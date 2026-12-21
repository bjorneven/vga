# The crossing allowlist

What may cross to the clean side, per the second-pass leak review of 7 November 2026
(commit `b257fd66d1cef746fc15d61f5ac4c22da9911c37`, review record
"Independent second-pass review - 2026-11-07") and the delta leak review of
18 November 2026 (base `b257fd66d1cef746fc15d61f5ac4c22da9911c37`, head
`754934f28d5603186489610509d7162e92ed6dde`, review record "Independent delta
review - 2026-11-18", PR #315). This file is the
export control document for the clean repository: **a rule ID crosses only if it is
listed here as cleared**, and only after its named conditions are applied to the
crossing copy. Since 17 November 2026 (LEAK-REVIEW.md "What is reviewed"): a
condition that is a reviewer's exact rewrite is met when the crossing copy carries that text
verbatim, with no further review; an author's own rewrite needs a second-reader pass on the changed
rows only. Clearance is per rule ID: a held ID holds only the IDs that cite it.

The 7 November review cleared **nothing unconditionally**. `complete_implementation_handoff_cleared`
is false; no unchanged full source file may cross. The 18 November delta review clears units (rule
IDs and prose sections), never a whole file. Everything not listed below stays on the dirty side.

**Basis, 17 November 2026 (owner decisions).** Earlier that day (#305) the reviews of 2 and
7 November were to be abandoned as the clearance basis, because the second pass's exact-rewrite
conditions could not be met. The leak review rules LR-1 to LR-10 of the same day
(decisions-milestones-1-4.md, PR #307) remove that reason and
replace the abandonment: a reviewer's exact rewrite applied verbatim clears its row (LR-4), the
source returns are notes that do not hold an ID (LR-1), and clearance is per rule ID (LR-3). The
7 November review therefore stays the basis, and the next review is a delta review of current
`main` against it (LR-5), with `cleanroom_export.py --scan` and the `make cleanroom-export` gate
as the automated pre-check of check 1 (LR-7). That delta review is the one of 18 November 2026; its
selectors are "The clearance table" below.

## Cleared to cross, conditionally

### fact-base/s3/chip-rules.md - 29 rule IDs and four prose sections

The 24 IDs of 7 November (cleared after the CH-1..CH-8 edits and cuts, applied by #204; the full
record's "Independent part B and chip-rule second-reader review"), confirmed by the delta review of
18 November 2026, and the five IDs the in-scope rows of the parts cite, cleared by that review:
`T64-ID-1`, `VP-ID-1`, `T64-PCI-1`, `PLL-1`, `PLL-2`, `CLK-1`, `CLK-2`, `CLK-3`,
`CLK-6`, `MEM-1`, `T64-PLL-1`, `T64-CLK-1`, `T64-CLK-2`, `T64-MEM-1`, `T64-MEM-2`,
`T64-MEM-3`, `T64-MEM-5`, `T64-MEM-6`, `T64-MEM-7`, `REG-1`, `REG-3`, `T64-REG-1`,
`T64-REG-2`, `T64-ENG-1`, and new `REG-4`, `CLK-7`, `ENG-2`, `ENG-3`, `ENG-4`. Prose: the sections
"Trio64 family: chip rules for video BIOS code", "Conventions", "Documents" and "Interface between
the PC and the card". The mixed section "Datasheet errors and gaps" does not cross. The citations of
V2-CLK-1, V2-PLL-1, VP-MEM-5, VP-MEM-2 and T64-MEM-4 may stand (`allow-cite:`): they are other-chip
or contrast examples and do not clear those rows.

The other 57 rule IDs of the file, the whole OEM / Vision864 / Vision968 sections among them, are
cut (CH-8) or outside milestones 1-4 and do not cross. T64-SENSE-1 (added 13 November 2026 for milestone 5,
`spec-d-sense.md`) is not among the cleared 29, and since milestone 5 is dropped (M5-DROP,
24 November 2026) it does not cross. The ID-INF owner decision additionally cuts
the driver-INF identification material (T64-ID-2, AV-ID-1, T3D-ID-1, T3D2X-ID-1 and the
INF parts of VP-ID-1/V2-ID-1), agreeing with CH-2.

### milestone-calls.md - the contract text only

The call contract is cleared as independently safe requirements text, only after the
MC-2, MC-2b, MC-3 and MC-4 edits (exact Source replacements, the EDIT CX=0607h row
without B01-4's returned exact scaling, the banking bullet with CR6A/CR51/CR35/CR31
values and sources, and the cut of "The run", the S3REGS 4F03h instrumentation and the
richer-shell aside). It has no native rule IDs. The observations are partial black-box
counts and cross as such; the dirty-side run material does not cross. The delta review of
18 November 2026 confirmed those edits and cleared all seven sections, the introduction and the
milestone-1 section of #311 included.

### fact-base/common/bios-rules.md - all 325 rule IDs

Cleared by the delta review of 18 November 2026, with no held ID and no held question: every rule ID
of the file, and the prose of the 33 sections its selectors name (the four repeated "Open questions"
and "Sources disagree" headings qualified by their parent). The review's source notes (B00-18 and
B12.30-2, B01-4, B00-5/B06-8/B09-6, Conventions > Sources) are wording improvements that do not hold
anything; they are not applied. TAB-9 clears the mapping and interface statement, not a glyph asset.

### spec-a-post.md - 88 rule IDs

Cleared by the delta review of 18 November 2026: POST-1 to POST-42 (POST-36a to POST-36z included),
CONV-1, 2, 4 to 11, 13 and ROM-1 to ROM-9, and the eight prose sections the selectors name. CONV-3
and CONV-12 (Windows scope cuts, A-11) and open questions 1, 2 and 11 are held by scope. Open
questions 12 and 13 were held for the review's exact rewrites A-D1 and A-D2; the rewrites are applied
verbatim by commit `aefcfd4` (#316), which clears them (LR-4), so all eight prose sections cross with
questions 12 and 13 in their new text.

### spec-b-modeset.md - 49 rule IDs

Cleared by the delta review of 18 November 2026: MODE-101 to MODE-150 (MODE-102 and MODE-137 do not
exist), and the seven prose sections the selectors name; nothing at and after "Later milestones".
Open questions 1, 2, 9, 10, 13 and 15 are held by scope. The citation of V2-REG-6 in question 14 may
stand (`allow-cite:`). MODE-151 was cleared as a prose block; the review's optional table header,
which makes it a row, is applied verbatim by commit `aefcfd4` (#316), which clears MODE-151 as a row (LR-4),
so the file crosses with 49 rule IDs.

### spec-c-vbe.md - 38 rule IDs

Cleared by the delta review of 18 November 2026: VBE-1 to VBE-6, VBE-10 to VBE-12, VBE-20 to VBE-27,
VBE-30 to VBE-37, VBE-40, 41, 43, 44, 45, 47, VBE-50, 51 and VBE-53 to VBE-57, and the seven prose
sections the selectors name. Open questions 1, 2, 4, 6, 8 and 10 to 15 are held by scope (8 concerns
the unimplemented 4F04h); questions 3, 5, 7 and 9 cross. The later-milestone IDs stay uncleared.

### Public sources cleared to cross

- The **VGATEST distribution** — PCTECHline's VGATEST, mirrored on the SimTel CD-ROM as
  [VGATEST2.ZIP](http://cd.textfiles.com/simtel/simtel/DISK2/DISC1/VGA/VGATEST2.ZIP)
  (also at The Programmer's Corner:
  [pcorner.com/list/GRAPHUTI/VGATEST.ZIP](https://www.pcorner.com/list/GRAPHUTI/VGATEST.ZIP/)) —
  is allowlisted material (owner decision). It contains the IBM reference
  tables (CRTC.COL, GENERAL.COL, DSTATE.COL, DAC.COL and the .MON variants), the READ.ME
  and the test executables; the article is "The VGA Compatibility Test", Ed McNierney and
  Kent Quirk, PC Tech Journal, November 1988, p. 48 (issue text at
  [pcjs.org](https://www.pcjs.org/documents/magazines/pctj/)). The shipped tables verified
  the citations that name them (see the VGATEST-PUB decision); the table files cross as
  public exhibits with the bios-rules citations that depend on them. VGATEST.EXE was run
  in the emulator on 14 November 2026 (src/emu/tests.py t_vgatest, the #200 exhibit check);
  its results are recorded in the VGATEST-PUB decision and in bios-rules B00-5, B06-8
  and B09-6. The ZIP itself is tracked in the repository since 14 November 2026
  (commit "vgatest2"), so the check runs in CI (t_vgatest SKIPs only in older checkouts).
- IBM, "Personal System/2 and Personal Computer BIOS Interface Technical Reference",
  April 1987 — allowlisted by the owner. A scanned copy is at the
  Internet Archive:
  [archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663](https://archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663)
  ([readings.md](readings.md) row 8). It crosses as a public source for the clean side
  (INT 10h and the BIOS data area), alongside the other public sources named in
  [clean-room.md](../clean-room.md) "Public documents for the clean side"; the
  project's own extract of it
  ([primary-extracts/ibm-bios-power-on-mode-and-mono-state.md](primary-extracts/ibm-bios-power-on-mode-and-mono-state.md))
  crosses with it. The book's own text is public; this entry clears the source, not any
  rule ID derived from it — those follow the per-file decisions above.
- **Joseph (Yossi) Gil's EGA/VGA screen font collection**, FNTCOL16.ZIP version 1.6, at its public
  origin, the x2ftp mirror:
  [`http://ftp.lanet.lv/ftp/mirror/x2ftp/msdos/programming/misc/fntcol16.zip`](http://ftp.lanet.lv/ftp/mirror/x2ftp/msdos/programming/misc/fntcol16.zip).
  Owner decision, 18 November 2026: the clean side downloads it there itself; no font file, font
  table or font build script crosses from this repository. The link and the hashes below are what
  crosses. Gil's notice (`COPYLEFT.TXT` in the archive) governs the use of the fonts and is kept
  whole with them. Which files of the collection the clean ROM uses, and how it builds its 8-dot
  and 9-dot tables, is the clean side's own choice from the public sources (bios-rules TAB-9 clears
  the mapping and interface statement, not a glyph asset); our own composition of the tables stays
  dirty. The archive as fetched on 18 November 2026, and the three files the collection describes
  as the VGA built-in fonts at heights 8, 14 and 16, with Gil's notice:

  | File | Bytes | SHA-256 |
  | --- | --- | --- |
  | fntcol16.zip | 462046 | cc09ae76c9ec2ec83b2687a9f7886c65053d12bb6c08d52cea09fb6833485eb2 |
  | VGA-ROM.F08 | 2048 | 75c79a7e7fa423dda67ec6d6d76cec86b63f85677726368750c75b0920ddf319 |
  | VGA-ROM.F14 | 3584 | 657ca6588b6bf729f0ed71a3d3c781a465bd30cdfb11eb5fc7e27594c0717ea1 |
  | VGA-ROM.F16 | 4096 | c7dd5990fa5401649cf69e9bbb4c8a51f86865939b9318281a27de7f314eda3a |
  | COPYLEFT.TXT | 10052 | 78ebe6ef468ecf5ee74f05ec79bb85e3131eda16748e6c2d10b582212ade765b |

  A mirror may repackage the archive (another zip hash); the file hashes are the check.

### Tools

- **VALIDATE** ([src/tools/validate/](https://github.com/reinvga/tools/tree/main/src/tools/validate) with its
  [vgaref.inc](https://github.com/reinvga/tools/blob/main/src/tools/validate/vgaref.inc), and the shared includes
  [src/tools/common/toolbox.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/toolbox.inc),
  [vdebug.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/vdebug.inc), [version.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/version.inc),
  romver.inc,
  [pll.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/pll.inc) and
  [chip.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/chip.inc) assembled without `CHIPVAR`) - allowed for the
  clean-room implementation team, on the same condition as DACDUMP: every expectation in it comes
  from a public source - the IBM VGATEST tables shipped in vgaref.inc, the VBE specification, the
  Trio64-family data books, PCI 2.3 - no reference-ROM or patched-ROM values or offsets, no S3
  driver/INF material, no riplin annotations. This is the clean half of the old S3COMPAT plus the
  public-source half of the old S3TEST (#201); the ROM-of-ours half stays in S3ROM, listed under
  "Not cleared" below. The 2026-11-16 audit (#301, recorded in README.md) removed what
  did not meet that condition (the BIOS-image mode map `s3map`, a mode-list FAIL that rested on one
  BIOS's choice, driver-derived comments and dead strings); the crossing copy is now assembled
  mechanically, see "The tool crossing copies" below. VALIDATE, the other tools, the shared includes
  and the clean emulator core cross as they are at the commit of their last review ("The pinned
  tool files" below). The tool delta #332 review of 20 November 2026
  verified the three exact #329 comment rewrites and cleared VALIDATE at the common pin.
  This is the decision through 20 November. Use the current review record for the first whole-file decision on VALIDATE.
- **DACDUMP** (a DAC dump tool) - allowed for the clean-room implementation, on the condition
  recorded in [clean-room.md](../clean-room.md) "Public documents for the clean side": no S3
  secrets in it, only plain PCI/VGA public material (PCI 2.3 configuration access, the standard
  DAC ports 3C6h-3C9h, VBE 4F08h/4F09) and S3 facts the Trio64 data book states - no
  reference-ROM values or offsets, no S3 driver/INF material, no riplin annotations. Written
  dirty-side first, only a copy meeting that condition crosses, after a fresh leak review like
  any other entry here.
- **The PoC PCI option ROM** ([src/rom/s3trio64.asm](https://github.com/reinvga/bios/blob/main/src/rom/s3trio64.asm),
  [build.py](https://github.com/reinvga/bios/blob/main/src/rom/build.py) and [fact-base/s3/86c764-rom.md](../../s3/86c764-rom.md); the clean emulator's
  `rom_test.py` runs it) - owner decision of 19 November 2026, cleared by the leak review of that day
  at commit `0712f4d` (review record "Leak review of the PoC option ROM - 2026-11-19"). A
  generic PCI option ROM with no VGA code, from PCI 2.3 section 6.3 (the primary extract), the
  cleared rules ROM-1 to ROM-4, ROM-6 and CONV-6, and public PC facts (the 8254 PIT, port 61h, the
  BIOS data area). A change to these files needs a delta review before it crosses again; until
  then the export carries them as they are at the common pin (the same text as reviewed at
  `0712f4d`, "The pinned tool files" below).

- **VGALOG** ([src/tools/vgalog/vgalog.asm](https://github.com/reinvga/tools/blob/main/src/tools/vgalog/vgalog.asm), with the shared
  [version.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/version.inc)) - owner decision of 19 November 2026 that it
  crosses, so the clean side can record the INT 10h calls made to its own ROM on a card the way the
  milestone recordings are made (M2-REC). A resident INT 10h logger: it records the calls a program
  makes and what they return, with `/T` and `/P` also the port accesses during mode sets, and reads
  the chip identification, the memory configuration and the ROM's version string (the PCI and CR
  registers of the data books, and the ROM's text at C000h). On
  the same condition as VALIDATE: nothing in it may come from a reference or patched ROM. Cleared on its
  first leak review by the release delta review of v1.0.6 (20 November 2026, #328), which accepts
  the ROM-text identification of the version field as the owner allowed it.
  The emulator's `vgalog*` tests are clean-tagged; they SKIP in the distribution until VGALOG.COM
  is built there.

- **VGAREGS and VGAREGSW** ([src/tools/vgaregs/vgaregs.asm](https://github.com/reinvga/tools/blob/main/src/tools/vgaregs/vgaregs.asm) for
  DOS, [vgaregsw.asm](https://github.com/reinvga/tools/blob/main/src/tools/vgaregs/vgaregsw.asm) for the Windows 9x desktop, with the shared
  [version.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/version.inc) and [chip.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/chip.inc)
  assembled without `CHIPVAR`) - owner decision of 19 November 2026 that they cross, so the clean side
  can take register snapshots of a card running its own ROM (after POST, after a mode set, before and
  after a program). They were S3REGS and S3REGS32 until 19 November 2026, renamed when they were
  allowed to cross (the Windows one is VGAREGSW, W for Windows: VGAREGS32 would not fit an 8.3 file
  name); the code is unchanged, only the name, the output file (VGAREGS.TXT) and the header comments
  changed. A snapshot of SR00-SR1F, CR00-CRFF, GR00-GR08, MISC, FEAT, the PEL mask,
  the BIOS and VBE mode and the card's PCI configuration (the registers of the data books, the PCI
  configuration space of PCI 2.3, VBE 4F03h): they read and print, and compare with nothing, so they
  carry no expected values. On the same condition as VALIDATE: nothing in them may come from a
  reference or patched ROM. Snapshots of our ROMs are dirty run material, as the milestone runs are:
  the tools cross, our snapshots do not. Cleared on their first leak review by the release delta
  review of v1.0.6 (20 November 2026, #328; the 22-byte match in VGAREGSW's PE header is standard
  section flags and zero padding, accounted for there). The emulator's `vgaregs` test is clean-tagged; it SKIPs in the distribution until the tools are built
  there.

- **RUNTESTS.BAT** ([src/tools/runtests.bat](https://github.com/reinvga/tools/blob/main/src/tools/runtests.bat)) - owner decision of
  19 November 2026: RUNALL.BAT without S3ROM and REPORT, so the clean side runs its card tests the way
  ours are run: VALIDATE, `VBESHOW /R` and `VGASHOW /R` with `/V /S`, under `VGALOG /M /XL`, with a
  VGAREGS snapshot before each tool and at the end. It calls only tools listed here and packs nothing.
  Cleared on its first leak review with VGALOG and VGAREGS by the release delta review of v1.0.6
  (20 November 2026, #328). All five tools use the common pin.
- **ZIP.EXE** (Info-ZIP zip 2.32 for DOS, unchanged, with its licence ZIP-LICENSE.txt) - owner
  decision of 22 November 2026: third-party material, not our text, so the clean side can pack its
  card logs on the test machine for the return export ([return-export.md](return-export.md)). The
  export puts it in `src/tools/zip/`, checked against its SHA-256; the gate does not search it.
  REPORT, which calls it on the dirty side, does not cross.
- **DDCREAD** (`src/tools/ddcread/ddcread.asm`, with the shared
  [version.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/version.inc) and [chip.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/chip.inc)
  assembled without `CHIPVAR`) - owner decision of 3 December 2026 that it crosses, so the clean side
  can see on a card whether a DDC2 monitor answers on the board's DDC lines and what its EDID holds,
  independently of the ROM on the card (milestone 7). It drives the I2C read of the EDID (spec C
  VBE-103) through the serial port register MMFF20 of the Trio64V+, Trio64V2 and Trio64UV+ itself and
  calls no BIOS function; it reads and prints, and judges only the EDID header and checksum (VESA EDID
  as RBIL gives it). Its sources are the primary extracts
  [i2c-bus-standard-mode.md](primary-extracts/i2c-bus-standard-mode.md),
  [trio64vplus-serial-port-and-mmio-window.md](../../s3/cleanroom/primary-extracts/trio64vplus-serial-port-and-mmio-window.md)
  and [trio-general-io-ports-ddc.md](../../s3/cleanroom/primary-extracts/trio-general-io-ports-ddc.md), which cross with it
  under the same decision; the emulator's DDC model (`vgaemu.py` `attach_ddc`, `DdcMonitor`) and its
  clean-tagged tests `ddcread` and `vbe_ddc` cross with the emulator core's next delta review. On the
  same condition as VALIDATE: nothing in it may come from a reference or patched ROM. Written dirty-side
  first (from the bench probe B410DDC of #410, spec C open question 21, which it replaces and which
  never crossed); only a copy meeting that condition crosses, after its first leak review. Awaiting its first leak review (`commit: unreviewed` in
  export-control.md); the tests SKIP in the distribution until DDCREAD.COM is built
  there.
- **S3ALIAS** (src/tools/s3alias/s3alias.asm, with the shared
  [version.inc](https://github.com/reinvga/tools/blob/main/src/tools/common/version.inc)) - owner decision of 4 December 2026 that it
  crosses, so the clean side can run Pinball Illusions' S3 driver (milestone 8, DOS games) on any VBE
  BIOS, the clean ROM included. A TSR: INT 10h AH=00h AL=49h becomes AX=4F02h BX=0101h and AL=4Bh
  becomes BX=0103h, AL bit 7 becomes BX bit 15; when 4F02h does not return 004Fh the original call
  goes to the BIOS unchanged. Its sources: the game's two calls (black-box observation of the game,
  spec C S3M-2), RBIL tables 00010, 00083 and 04082 and the 4F02h entry (VESA mode numbers 101h and
  103h, bit 15), the IBM meaning of AL bit 7. On the same condition as VALIDATE: nothing
  in it may come from a reference or patched ROM. The emulator's `s3alias` test, which judged the old
  mapping in dirty-tests.py, is now in tests.py and clean-tagged (VBE 4F03h after the call, and the
  memory and mode the same as after the matching 4F02h call); it SKIPs in the distribution until
  S3ALIAS.COM is built there. Awaiting its first leak review (`commit: unreviewed` in
  export-control.md).
- **W9XBENCH** (src/w9xbench/: WRENCH.EXE's C source, resource script and
  icon, the two build gates, the toolchain installer, its README, and the export lists of the import
  gate, names only; not its to-do list, which stays behind by decision WR-3) - owner decision of 17
  December 2026 that it crosses, so the clean side can measure GDI and DirectDraw speed under
  Windows 98 and compare ROMs (issue #455); by WR-3 the clean side runs it on its own ROM only.
  WRENCH.EXE reads the video
  ROM at run time and logs its size, checksum, CRC-32 and sign-on; the source holds no ROM text. On
  the same condition as VALIDATE: nothing in it may come from a reference or patched ROM or from a
  vendor driver. Awaiting its first leak review (`commit: unreviewed` in
  export-control.md); the generated Makefile builds it only once that review
  clears a rule for it.

### The tool crossing copies (make cleanroom-export, #301)

The crossing copies of the allowlisted tools no longer exist only as a manual task:
`make cleanroom-export DIR` (`src/cleanroom/cleanroom_export.py`, run by the CI job `cleanroom`) assembles
them into DIR - the VALIDATE, VBESHOW, VGASHOW and DACDUMP sources and the PoC option ROM
(`src/poc-pci-rom/`, with `fact-base/s3/86c764-rom.md`) with the shared includes of
`src/tools/common/`, **chip.inc with its whole `%ifdef CHIPVAR` block cut** (the condition "assembled
without CHIPVAR" applied to the crossing copy; the driver-derived `chippart`/`chipvar` tables sit in
that block), the clean emulator core (`src/emu/tests.py`, `vgaemu.py`, `monitor.py`, `codemap.py`,
`rom_test.py`) **without the dirty-*.py files**, the tracked public sources of
`standards/` and `datasheets/`, the cleared units of the rule files (see "The clearance table"
below), and the process docs (`fact-base/common/clean-room.md`, this file, `readings.md`, `primary-extracts/`). It then writes a Makefile into DIR (`make tools`,
`make check ROM=...`, `make vbios-86c775-test`) and runs the leak gate over every exported file we authored: the
LEAK-REVIEW.md step-1 name and offset searches plus patterns for driver-INF
material and BIOS-image offsets, failing the export on any hit not in the gate's documented
allowlist (`ALLOW` in `src/cleanroom/cleanroom_export.py`, each entry with its reason; the public documents in
`standards/`/`datasheets/` and the process narrative are not searched, they cross as licensed
exhibits and name the dirty material only to keep it out). The emulator tests carry the explicit
`clean` / `vendor` tags next to `cleanroom` (src/emu/tests.py TAGS, kept in sync by an assert), so the
distribution's `check` runs the crossing set with `-t clean` and a vendor-tagged test cannot be
selected there. A fresh leak review of a changed crossing file is still required before it crosses,
as above; the gate is the automated pre-check, not the review. Since 19 November 2026 the export
enforces that for the tool files: it copies each one as it is at its pinned, reviewed commit ("The
pinned tool files" below), not from the working tree.

## The clearance table (read by the export)

The rule files cross as their cleared units only, never as whole files (LR-3).
`make cleanroom-export` reads the block below with
src/cleanroom/rowselect.py and writes into the export only the
units that meet all of the following:

- **Cleared.** A table row is cleared by its ID (`ids:`). A piece of prose (a paragraph, a list item,
  a table without an ID column) is cleared through the section it sits directly under
  (`section:`, the heading text; `A > B` names subsection B of A where a heading repeats). A numbered
  item of a cleared section can be held (`hold: <section> #<n>`).
- **Unchanged.** Its text is identical to its text at the commit the clearance names (`commit:`). A
  unit changed since then needs a delta review (LR-5), so it stays behind.
- **No held citation.** It cites no rule ID that stays behind (LR-3), unless the record lets that
  citation stand (`allow-cite:`).

Everything else stays on the dirty side, headings with nothing cleared under them included.
`python3 src/cleanroom/cleanroom_export.py --rows` prints what crosses and why each other listed unit
does not; the export's MANIFEST.txt carries the same list.

The author updates this block from each review record. A reviewer's exact rewrite, applied verbatim,
is cleared at the commit that applies it (LR-4), so after applying a record's rewrites the author
sets `commit:` to that commit. A file may have more than one block, each with its own commit.

The entries below are the delta review of 18 November 2026, copied verbatim from its record's
"Exact current-head clearance selectors" at its pinned commit `754934f`; they replace the 7 November
entries, which they include. The release delta review of v1.0.6 (20 November 2026, review #328, record
"Release delta review - v1.0.6 - 2026-11-20") cleared the same selections at
the tag commit `c6c35b3`, which adds ROM-7 (the CPU-486 decision) to what crosses, and one more
section of milestone-calls.md (`Milestone 2: the shell, DIR, MORE and CTMOUSE`), so the blocks that
named `754934f` name `c6c35b3` now, with that section added. The 18 November review's two exact rewrites of part A (questions 12 and 13) and the
MODE-151 table header were applied after that commit, by #316 (commit `aefcfd4` on `main`; the two
blocks after the part A and part B blocks name that commit and clear exactly those units (LR-4), and
the holds of questions 12 and 13 are removed from the part A block. Every commit a block names must
be reachable from `main`, because `rowselect.py` reads the file at it with `git show`: a block names
a commit as it is on `main`, never a branch commit that a squash or rebase merge replaces (#317, where
the branch commit `2a1bbcc` was named first). The export fails when a named commit is not an ancestor
of the commit it exports.

```clearance
file: docs/chip-rules.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
ids: T64-ID-1 VP-ID-1 T64-PCI-1 PLL-1 PLL-2 CLK-1 CLK-2 CLK-3 CLK-6 MEM-1 T64-PLL-1 T64-CLK-1
  T64-CLK-2 T64-MEM-1 T64-MEM-2 T64-MEM-3 T64-MEM-5 T64-MEM-6 T64-MEM-7 REG-1 REG-3 T64-REG-1 T64-REG-2 T64-ENG-1
  REG-4 CLK-7 ENG-2 ENG-3 ENG-4
section: Trio64 family: chip rules for video BIOS code
section: Conventions
section: Documents
section: Interface between the PC and the card
allow-cite: V2-CLK-1 V2-PLL-1 VP-MEM-5 VP-MEM-2 T64-MEM-4

file: docs/bios-rules.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
ids: MODE-1 MODE-2 MODE-3 MODE-4 MODE-5 MODE-6 MODE-7 MODE-8 MODE-9 MODE-10 MODE-11 MODE-12
  MODE-13 MODE-14 MODE-15 MODE-16 B00-1 B00-2 B00-3 B00-4 B00-5 B00-6 B00-7 B00-8
  B00-9 B00-10 B00-11 B00-12 B00-13 B00-14 B00-15 B00-16 B00-17 B00-18 B00-19 B00-20
  B00-21 B00-22 B00-23 B0F-1 B0F-2 B0F-3 B0F-4 B0F-5 B0F-6 BDA-1 BDA-2 BDA-3
  BDA-4 BDA-5 BDA-6 BDA-7 BDA-8 BDA-9 BDA-10 BDA-11 BDA-12 BDA-13 BDA-14 BDA-15
  BDA-16 BDA-17 BDA-18 BDA-19 BDA-20 TAB-13 TAB-14 TAB-15 TAB-16 TAB-17 TAB-18 TAB-19
  TAB-20 TAB-21 TAB-22 TAB-23 TAB-24 TAB-25 TAB-26 TAB-27 TAB-28 TAB-29 TAB-30 B01-1
  B01-2 B01-3 B01-4 B01-5 B01-6 B01-7 B01-8 B02-1 B02-2 B02-3 B02-4 B02-5
  B03-1 B03-2 B03-3 B03-4 B04-1 B04-2 B05-1 B05-2 B05-3 B05-4 B05-5 B05-6
  B06-1 B06-2 B06-3 B06-4 B06-5 B06-6 B06-7 B06-8 B06-9 B08-1 B08-2 B08-3
  B08-4 B08-5 B08-6 B08-7 B09-1 B09-2 B09-3 B09-4 B09-5 B09-6 B09-7 B09-8
  B09-9 B09-10 B09-11 B0A-1 B0A-2 B0C-1 B0C-2 B0C-3 B0C-4 B0C-5 B0C-6 B0C-7
  B0Dh-1 B0D-2 B0D-3 B0E-1 B0E-2 B0E-3 B0E-4 B0E-5 B0E-6 B0E-7 B0E-8 B0E-9
  B0E-10 B0E-11 B0E-12 B0E-13 B13-1 B13-2 B13-3 B13-4 B13-5 B13-6 B13-7 B13-8
  B13-9 B13-10 B0B-1 B0B-2 B0B-3 B0B-4 B0B-5 B0B-6 B0B-7 B0B-8 B0B-9 B0B-10
  B0B-11 B0B-12 B10-1 B10-2 B10-3 B10-4 B10-5 B10-6 B10-7 B10-8 B10-9 B10-10
  B10-11 B10-12 B1000-1 B1000-2 B1000-3 B1001-1 B1002-1 B1002-2 B1003-1 B1003-2 B1003-3 B1003-4
  B1007-1 B1008-1 B1009-1 B1010-1 B1012-1 B1012-2 B1013-1 B1013-2 B1013-3 B1013-4 B1015-1 B1015-2
  B1017-1 B1017-2 B1018-1 B1018-2 B1019-1 B101A-1 B101A-2 B101Bh-1 B101B-2 B101B-3 B1100-1 B1100-2
  B1100-3 B1100-4 B1100-5 B1100-6 B1100-7 B1103-1 B1103-2 B1110-1 B1110-2 B1110-3 B1110-4 B1110-5
  B1110-6 B1110-7 B1110-8 B1110-9 B1120-1 B1120-2 B1121-1 B1121-2 B1121-3 B1121-4 B1130-1 B1130-2
  B1130-3 B1130-4 B1130-5 B11-1 B12.10-1 B12.10-2 B12.10-3 B12.10-4 B12.20-1 B12.20-2 B12.20-3 B12.30-1
  B12.30-2 B12.30-3 B12.30-4 B12.31-1 B12.31-2 B12.32-1 B12.32-2 B12.33-1 B12.33-2 B12.34-1 B12.35-1 B12.35-2
  B12.35-3 B12.36-1 B12.36-2 B12-1 B1A00-1 B1A00-2 B1A00-3 B1A01-1 B1A-1 B1A-2 B1B-1 B1B-2
  B1B-3 B1B-4 B1B-5 B1B-6 B1B-7 B1B-8 B1B-9 B1B-10 B1B-11 B1B-12 B1B-13 B1B-14
  B1C-1 B1C00-1 B1C00-2 B1C01-1 B1C02-1 B1C-2 B1C-3 B1C-4 B1C-5 B1C-6 B1C-7 B1C-8
  B1C-9 TAB-1 TAB-2 TAB-3 TAB-4 TAB-5 TAB-6 TAB-7 TAB-8 TAB-9 TAB-10 TAB-11
  TAB-12
section: Standard video BIOS: behaviour rules (CGA, EGA, VGA functions of INT 10h)
section: Conventions
section: Mode set and the state it leaves (AH=00h, AH=0Fh, BIOS data area, published tables)
section: INT 10h AH=00h: set video mode
section: INT 10h AH=0Fh: get current video mode
section: BIOS data area fields of a VGA BIOS
section: Video parameter table and save pointer table
section: Mode set and the state it leaves (AH=00h, AH=0Fh, BIOS data area, published tables) > Open questions
section: Mode set and the state it leaves (AH=00h, AH=0Fh, BIOS data area, published tables) > Sources disagree
section: Cursor, pages and character output (AH=01h-0Eh, 13h)
section: AH=01h: set cursor shape
section: AH=02h: set cursor position
section: AH=06h and AH=07h: scroll a window up or down
section: AH=0Eh: teletype output
section: Cursor, pages and character output (AH=01h-0Eh, 13h) > Open questions
section: Cursor, pages and character output (AH=01h-0Eh, 13h) > Sources disagree
section: Colours: AH=0Bh and AH=10h
section: INT 10h AH=0Bh: CGA background, border and palette
section: INT 10h AH=10h: rules for every subfunction
section: AX=1000h: set one palette register
section: AX=1018h, AX=1019h: PEL mask
section: Colours: AH=0Bh and AH=10h > Open questions
section: Colours: AH=0Bh and AH=10h > Sources disagree
section: Fonts, alternate select and state (AH=11h, 12h, 1Ah, 1Bh, 1Ch)
section: AX=1100h-1104h: load a text font into plane 2 (no recalculation)
section: AX=1103h: set block specifier
section: AX=1110h-1114h: load a text font and recalculate
section: AX=1120h-1124h: graphics-mode fonts
section: AX=1130h: get font information
section: AH=1Bh: functionality/state information
section: AH=1Ch: save/restore video state
section: Fonts, alternate select and state (AH=11h, 12h, 1Ah, 1Bh, 1Ch) > Open questions
section: Fonts, alternate select and state (AH=11h, 12h, 1Ah, 1Bh, 1Ch) > Sources disagree

file: docs/cleanroom/spec-a-post.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
ids: POST-1 POST-2 POST-3 POST-4 POST-5 POST-6 POST-7 POST-8 POST-9 POST-10 POST-11 POST-12
  POST-13 POST-14 POST-15 POST-16 POST-17 POST-18 POST-19 POST-41 POST-42 POST-20 POST-21 POST-22
  POST-23 POST-24 POST-25 POST-26 POST-27 POST-28 POST-29 POST-30 POST-31 POST-32 POST-33 POST-34
  POST-35 POST-36 POST-36a POST-36b POST-36c POST-36d POST-36e POST-36f POST-36g POST-36h POST-36i POST-36j
  POST-36k POST-36l POST-36m POST-36n POST-36o POST-36p POST-36q POST-36r POST-36s POST-36t POST-36u POST-36v
  POST-36w POST-36x POST-36y POST-36z POST-37 POST-38 POST-39 POST-40 CONV-1 CONV-2 CONV-4 CONV-5
  CONV-6 CONV-7 CONV-8 CONV-9 CONV-10 CONV-11 CONV-13 ROM-1 ROM-2 ROM-3 ROM-4 ROM-5
  ROM-6 ROM-7 ROM-8 ROM-9
section: Part A: chip start-up at POST, conventions, and the option ROM (Trio64, 86C764X)
section: Conventions
section: Emulator limits for these rules
section: State of the S3 registers after POST (mode 03h)
section: Missing documents
section: Open questions
section: Sources disagree, gaps
section: Tests to add (traceability)
hold: Open questions #1
hold: Open questions #2
hold: Open questions #11

# the reviewer's exact rewrites A-D1 and A-D2 (questions 12 and 13), cleared at the applying commit (LR-4)
file: docs/cleanroom/spec-a-post.md
commit: aefcfd4b276af5484e323cb1e442df22e5450255
record: "Independent delta review - 2026-11-18"
section: Open questions
hold: Open questions #1
hold: Open questions #2
hold: Open questions #11

file: docs/cleanroom/spec-b-modeset.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
ids: MODE-101 MODE-103 MODE-104 MODE-105 MODE-106 MODE-107 MODE-108 MODE-109 MODE-110 MODE-111 MODE-112 MODE-113
  MODE-114 MODE-115 MODE-116 MODE-117 MODE-118 MODE-119 MODE-120 MODE-121 MODE-122 MODE-123 MODE-124 MODE-125
  MODE-126 MODE-127 MODE-128 MODE-129 MODE-130 MODE-131 MODE-132 MODE-133 MODE-134 MODE-135 MODE-136 MODE-138
  MODE-139 MODE-140 MODE-141 MODE-142 MODE-143 MODE-144 MODE-145 MODE-146 MODE-147 MODE-148 MODE-149 MODE-150
section: Part B, item 2: the S3 mode set (VBE 1.2 packed modes) and the return to VGA
section: Conventions
section: Terms
section: Mode table
section: Order of the programming
section: Open questions
section: Sources disagree
hold: Open questions #1
hold: Open questions #2
hold: Open questions #9
hold: Open questions #10
hold: Open questions #13
hold: Open questions #15
allow-cite: V2-REG-6

# the reviewer's exact MODE-151 table header, cleared at the applying commit (LR-4)
file: docs/cleanroom/spec-b-modeset.md
commit: aefcfd4b276af5484e323cb1e442df22e5450255
record: "Independent delta review - 2026-11-18"
ids: MODE-151

file: docs/cleanroom/spec-c-vbe.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
ids: VBE-1 VBE-2 VBE-3 VBE-4 VBE-5 VBE-6 VBE-10 VBE-11 VBE-12 VBE-20 VBE-21 VBE-22
  VBE-23 VBE-24 VBE-25 VBE-26 VBE-27 VBE-30 VBE-31 VBE-32 VBE-33 VBE-34 VBE-35 VBE-36
  VBE-37 VBE-40 VBE-41 VBE-43 VBE-44 VBE-45 VBE-47 VBE-50 VBE-51 VBE-53 VBE-54 VBE-55
  VBE-56 VBE-57
section: Clean-room specification, part C: VBE 1.2 and the S3 extensions (Trio64)
section: Conventions
section: Open questions
section: Sources disagree
section: The mode list and the modes (4F00h list, 4F01h, 4F02h)
section: INT 10h AX=4F00h: return Super VGA information
section: INT 10h AX=4F01h: return Super VGA mode information
hold: Open questions #1
hold: Open questions #2
hold: Open questions #4
hold: Open questions #6
hold: Open questions #8
hold: Open questions #10
hold: Open questions #11
hold: Open questions #12
hold: Open questions #13
hold: Open questions #14
hold: Open questions #15

file: docs/cleanroom/milestone-calls.md
commit: c6c35b3ec17d8555c8a884af4db69cc846f4a870
record: "Release delta review - v1.0.6 - 2026-11-20"
section: The INT 10h calls of the milestone programs (card record of 2 November 2026)
section: The contract (crosses after the leak review)
section: Milestone 1: the host BIOS at POST (the standard text set)
section: Milestone 2 boot policy (no shell surround)
section: Milestone 2: the shell, DIR, MORE and CTMOUSE
section: Milestone 2: MS-DOS 6.22 EDIT
section: Milestone 3: Superscape 3D Bench 1.0c
section: Milestone 4: Chris's 3D Benchmark

```


## The pinned tool files (read by the export)

The tool sources, the shared includes, the clean emulator core and the PoC option ROM cross whole,
but only as they are at the commit of their last leak review. `make cleanroom-export` reads the
blocks below and copies each listed file with `git show <commit>:<file>`, not from the working tree.
A file changed on `main` since its pin stays on the dirty side in its new form: the export still
carries the pinned text, and reports the file as pending a delta review (on its output and in
MANIFEST.txt). `python3 src/cleanroom/cleanroom_export.py --pending` lists those files, and
`--pending --diff` prints `git diff <pin> HEAD` for them, which is what the reviewer reads (LR-5).
Before this (19 November 2026) the export copied the working tree, so a tool change such as #314
would have crossed unreviewed.

Rules for the blocks:

- every file the export carries as a tool, emulator or PoC file (`PINNED_FILES` in
  `src/cleanroom/cleanroom_export.py`) is pinned exactly once; the export fails on a missing, a
  doubled or an unknown entry;
- `commit:` is a commit on `main`, as for the clearance table: the export fails when it is not an
  ancestor of the commit it exports (#317);
- `record:` names the review record that cleared the files;
- **a file the owner allowed to cross that has had no leak review yet** goes into a block whose
  `commit:` reads `unreviewed`: the export leaves it out and lists it as awaiting its first review,
  and `--pending --diff` prints the whole file for the reviewer. When the review clears it, it moves
  into the common block;
- **one pin for all files.** A delta review is briefed at one commit on `main` (the latest before
  the review starts) and reviews `git diff <pin> <that commit>` of the pinned files; when it clears
  them, every pin moves to that commit together. A pin moves only after the review: pinning a newer
  commit before then would let unreviewed changes cross. A second block exists only while the
  review holds a file: the held file keeps the old pin until its rewrite is applied. A reviewer's
  exact rewrite, applied verbatim, is cleared at the commit that applies it (LR-4), the same as a
  rule row; when nothing else pinned changed in between, all pins can move to that commit.

This dated crossing copy records the reviews through 20 November 2026. For later exports, the manifest identifies the selected rule units, the reviewed tool and document versions, and any items withheld. The exporter reads its current control table on the dirty side.

```pinned
commit: d1003a7041e536a4d8be1119b004bafcba1eeb37
record: "Tool delta review - PR #332 - 2026-11-20"; "Release delta review - v1.0.6 - 2026-11-20"; "Audit of the allowlisted tools - 2026-11-16 (#301)"; "Leak review of the PoC option ROM - 2026-11-19"
files: src/tools/validate/validate.asm
  src/tools/validate/vgaref.inc
  src/tools/vbeshow/vbeshow.asm
  src/tools/vgashow/vgashow.asm
  src/tools/dacdump/dacdump.asm
  src/tools/vgalog/vgalog.asm
  src/tools/vgaregs/vgaregs.asm
  src/tools/vgaregs/vgaregsw.asm
  src/tools/runtests.bat
  src/tools/common/toolbox.inc
  src/tools/common/vdebug.inc
  src/tools/common/vdebug.mac
  src/tools/common/version.inc
  src/tools/common/romver.inc
  src/tools/common/chip.inc
  src/tools/common/pll.inc
  src/emu/tests.py
  src/emu/vgaemu.py
  src/emu/monitor.py
  src/emu/codemap.py
  src/emu/rom_test.py
  src/poc-pci-rom/hello.asm
  src/poc-pci-rom/build.py
  docs/poc-rom.md
```


## Not cleared (do not cross)

- **S3ROM** is **not allowed for the clean-room implementation team**: it contains checks tied to particular ROMs. Its companion emulator modules stay on the dirty side. Use only tool and emulator versions cleared by the current review record.
- [spec-a-post.md](spec-a-post.md): CONV-3, CONV-12, open questions 1, 2 and 11 (scope). The
  7 November returns (A-1, A-5b,
  the A-12 dependency hold) are notes under LR-1.
- [spec-b-modeset.md](spec-b-modeset.md): everything at and after "Later milestones", open questions
  1, 2, 9, 10, 13 and 15 (scope). The returns
  B-1, B-3 and B-4 are notes under LR-1.
- [spec-c-vbe.md](spec-c-vbe.md): everything at and after "Later milestones", the later-milestone IDs,
  open questions 1, 2, 4, 6, 8 and 10 to 15. The C-10 dependency hold is settled under LR-1.
- spec-d-sense.md - new 13 November 2026 (part D, milestone 5), not reviewed. Milestone 5 is dropped (owner decision 24 November 2026, M5-DROP), so nothing in it crosses: the clean ROM performs no monitor sense (part A POST-42).
- [bios-rules.md](../bios-rules.md): nothing held; every rule ID is cleared (above). The returns R1,
  R2 and R3 are notes under LR-1.
- freedos-1.4.md - milestone 6 opened 13 November 2026, in the clean side's milestone set since
  24 November 2026; its first review is pending (delta-review-brief-2026-11-24-milestones.md), and
  nothing here crosses until that review clears it. Its measurements of our ROMs moved to a
  dirty-side file the same day.
- Decision 15 November 2026 (#200): the first milestone set for the clean side is **1-4**; milestone 5 and milestone 6 are deferred, so spec-d-sense.md and the FreeDOS docs above stay uncrossed, and their remaining card items are tracked in #293.
- Decision 24 November 2026 (M5-DROP, M6-PASS, M7-DDC, M8-GAMES, M9-SAFE, M10-S3DRV): the clean side's milestones are **1-4 and 6-10**; milestone 5 is dropped. The pass conditions of milestones 6 to 10 are in [clean-room.md](../clean-room.md) "Scope" and cross with that file once a delta review clears its changed lines; the clean side records the calls of milestones 6 to 10 itself, in 86Box with the clean ROM (86BOX-CONTRACT), and the rules the dirty side writes for them cross after their own review.
- Our font files, their build script and the asset manifest (src/roms/fonts/,
  asset-manifest.md) do not cross, and no legal/release clearance is granted.
  The clean side gets Gil's collection from its public origin itself (owner decision 18 November
  2026; "Public sources cleared to cross" above).
- BRIEF.md: dirty (owner decision 18 November 2026). It instructs the dirty-side
  specification writers, including running the reference ROMs in the emulator, so it never
  crosses and the clean repository carries no link to it.
- **CHIPID and ROMVER** stay on the dirty side. CHIPID uses identification information from vendor drivers. ROMVER depends on a vendor-specific text convention. The clean side identifies hardware from the data books and the public PCI ID database. The export excludes the driver-derived block in the shared chip include.

## What must happen before this allowlist is usable

1. **Owner decisions on the open returns** - done, recorded in
   decisions-milestones-1-4.md (A-1, A-5b, B-1, B-3/Q8,
   B-4, R1, R2, R3, VGATEST-PUB; MC-2b needed none; the A-12/C-10 holds resolve with
   them). Under LR-1 these were notes in any case.
2. **Apply the review's exact rewrites and cuts** - done on 17 November 2026 (#204). See "The
   rewrites as applied" below for which rows carry the reviewer's text verbatim and which the author
   wrote. Dirty material moved out of the crossing files: the driver identification rows to
   `docs-s3/chip-rules-dirty.md`, "The run" to milestone-run.md;
   the out-of-scope rows of parts B and C to a "Later milestones" section at the end of each file
   (not reviewed, does not cross).
3. **A delta leak review** of the rows the author rewrote, and of rows never reviewed, against
   LEAK-REVIEW.md as revised 17 November 2026: source gaps (A-1, A-5b, B-1, B-3,
   B-4, R1-R3) are notes, settled by the owner decisions already recorded or by a project-choice
   label, and do not hold an ID. The reviewer's brief, with the row lists, is
   delta-review-brief.md. Rows cleared then cross: the author enters them in "The clearance
   table" above, and `make cleanroom-export` writes the cleared units of each rule file (since
   17 November 2026; before that the rule files did not cross at all). Done on 18 November 2026
   (PR #315, review record "Independent delta review - 2026-11-18"); its selectors
   are entered in "The clearance table", and its three step-1 false positives are in `ALLOW` of
   `src/cleanroom/cleanroom_export.py`.
4. **Name the commit of the 18 November rewrites.** Part A questions 12 and 13 (A-D1, A-D2) and the
   MODE-151 table header are applied verbatim, so they are cleared at the commit that applies them
   (LR-4). Done on 18 November 2026: a block for spec-a-post.md (`section: Open questions` with the
   holds of questions 1, 2 and 11) and one for spec-b-modeset.md (`ids: MODE-151`) name commit
   `aefcfd4` on `main` (#316; #317 replaced the squashed branch commit first named), and the holds of questions 12 and 13 are gone.
5. **Create the clean repository** at a fixed commit carrying this allowlist, the
   reviewed copies and the public sources ([clean-room.md](../clean-room.md)): `make cleanroom-export`
   on an unmodified checkout of a commit on `main`. The export's MANIFEST.txt names that commit and
   says "working tree unmodified"; an export from a modified tree says so and is not a fixed commit.
   The v1.0.6 review (#328) moved the six rule selections and 23 tool pins to `c6c35b3`.
   The tool delta #332 review of 20 November 2026 confirmed the #329
   rewrites and moved all 24 tool pins to `d1003a7`.

### The rewrites as applied (17 November 2026)

Verbatim, so cleared under LR-4 once the delta review confirms the text matches (a check of the diff,
not a review):

- chip-rules: CH-1 (MEM-1), CH-3 (VP-ID-1), CH-4 (T64-MEM-2), CH-5 (PLL-2, REG-3 sources, the
  introductory sentence), CH-6 (the CR6B datasheet note); CH-2 and CH-8 as moves or uncleared rows.
- milestone-calls: MC-2 sources, MC-2b (EDIT CX=0607h row), MC-3 (banking bullet), MC-4 (The run and
  the instrumentation and richer-shell sentences out).
- spec A: POST-4 (A-6), POST-6 (A-3), POST-15 first four sentences (A-5a), POST-36p (A-13), POST-40
  (A-7), ROM-6 (A-10), the introduction (A-4), the source additions of A-9, A-10, A-14 and ROM-7,
  the cross-reference fixes of POST-13 and POST-36z.
- spec B: MODE-101 (B-8), MODE-130 (B-2), MODE-139 (B-6), MODE-143 (B-5), MODE-112/115 sources and
  MQ-16 (B-9), the introduction (B-7).
- spec C: VBE-1 last sentence, VBE-3 (C-2), VBE-30, VBE-31 (C-3), VBE-53, VBE-55 (C-7), the VBE-56
  deletion and source (C-8), the CR35 note (C-9), the introduction (C-1).
- bios-rules: W1-W11 rule and source texts, W12 introductory sentence, the CUT Checked-by edits.

Written by the author from the review's instructions, so they need the delta review (LR-5):

- chip-rules: the Conventions sentence pointing to chip-rules-dirty.md; the V+ CR2F datasheet note.
- milestone-calls: the introduction (no link to The run).
- spec A: the A-5b sentence kept in POST-15; POST-22 and POST-27 cuts (A-2, A-11); POST-30 readiness
  wording (A-7); POST-32 (A-11); CONV-4/5/6 (A-8: prefix and sources as given, the Checked-by
  wording ours); ROM-1 parenthetical and ROM-2 (A-9: as given); ROM-4 cut; open questions 4, 10, 11
  and the Sources disagree edits.
- spec B: the 101h-only forms of MODE-104, 106, 109, 113, 119, 120, 122, 124, 125, 126 (B-8 lists the
  consequences; the sentences are ours), MODE-128, MODE-107/116/123/134 trims, MODE-131 source,
  MODE-140 strength, MODE-150, the reduced tables and their introductions.
- spec C: VBE-11, VBE-12, VBE-24, VBE-33, VBE-34, VBE-35, VBE-37, VBE-40, VBE-41, VBE-43, VBE-44 (the
  review gave the content, the sentences are ours), VBE-2/5 source and strength, VBE-54, the reduced
  mode and 4F01h tables, the moved Sources disagree notes.
- bios-rules: B00-8 source wording, B09-2, B101B-2, B12.30-2, MODE-11 and TAB-13 citations, the
  Sources disagree bullets 1, 6 and 7 (AH=08h-0Eh) and 5 (AX=1010h-101Bh), the second copy of the
  general rule.

### The rewrites of the delta review, as applied (18 November 2026)

Verbatim from the review record "Independent delta review - 2026-11-18", so cleared at the
commit that applies them, `aefcfd4` on `main` (#316; LR-4; step 4 above):

- spec A: open question 12 (A-D1) and open question 13 (A-D2), each replacing the whole numbered
  item. The survey details they drop (the snapshot register values, the dump and string details, the
  sign-on location) moved to the dirty oracle-a-post.md, "Survey details moved
  out of part A questions 12 and 13".
- spec B: the table header inserted immediately before the MODE-151 row.

Not applied: the review's source notes on bios-rules (B00-18, B12.30-2, B01-4, B00-5/B06-8/B09-6,
Conventions > Sources), the B questions 11/12 wording and the chip-rules notes. They are notes that
hold nothing; an exact replacement among them would clear verbatim, an author's wording would need a
second-reader pass on the changed rows.

Nothing in this file overrides the review record; it extracts
`clearance.json` (2026-11-07) and the full record's conditions. Created 8 November 2026.
