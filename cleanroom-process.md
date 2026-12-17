# The clean-room process

This document describes the process by how the three parties - cleanroom, dirty side and leak reviewer 
work together to produce a clean implementation of video bios code. 

Written on the dirty side on 21 November 2026 from the dirty side's records and checked against them,
then read by the leak reviewer, who did not write it, in the final delta review. It describes the
process only: it holds no BIOS code, offsets, tables, strings or observed values. The statements on
access and visibility are the owner's. This is not legal advice, and no lawyer assesses the process:
this is a hobby project with no monetary gain or loss for any party.

## Why a clean room

The dirty side project's ROMs for the S3 Trio64 family are the vendors' video BIOSes (Phoenix's for the Trio64,
S3's for the Trio64V+ and the Trio64V2) with patches, so they cannot be given away. The clean ROM is
to replace the vendor bios: a new video BIOS, written from scratch and
released under the MIT licence, that behaves the same towards programs, drivers and the card. It has
no base code: no code of any vendor BIOS, open-source BIOS or emulator goes into it.

The legal basis the process works to: copyright protects the expression of a program, not the ideas,
principles, functionality and facts behind it (Software Directive 2009/24/EC, Article 1(2); CJEU
C-406/10, SAS Institute v World Programming), and observing, studying and testing a program while
running it, to learn its ideas and principles, is allowed (Article 5(3)). A single value that a
program sees from outside is such a fact; a table or a set of choices taken over whole may be
expression.

## Age of the hardware and the BIOSes

The S3 Trio64 family chips came out from 1994 to 1996 (the Trio32/Trio64 data book is dated March
1995, the Trio64V+ data book July 1995), 30 to 32 years ago. That is longer than the 20-year term of
a patent (European Patent Convention, Article 63) and the 10-year term of protection for the
topography of a semiconductor product (Directive 87/54/EEC, Article 7). The vendor BIOSes for these
chips were built from 1995 to 1997 and are about 30 years old. Copyright in a computer program lasts
longer than that: in the EU and the EEA, 70 years after the death of the author (Directive
2006/116/EC, Article 1). The process does not rely on the age of the BIOSes.

## The two sides

- **The dirty side** is the project's own repository and everyone, person or agent session, who has
  read it or a third-party annotated disassembly of a vendor BIOS. The repository holds the vendor
  BIOS images the project works from, the patched ROMs and their code, the notes on what the
  reference BIOSes do when they are run (the oracle notes), the test tools whose expectations come
  from vendor or patched ROMs, the issue tracker and the review records. The dirty side writes the
  specification, as behaviour.
- **The clean side** is a separate agent session with no access to the dirty material. It
  implements the BIOS from the cleared specification, the public standards and the data books, and
  tests it as a black box. A session that has been on the dirty side does not act as a clean
  implementer.
- **The wall.** What the dirty side writes for the clean side (the specification, the test tools,
  the process documents) reaches it only through the export, after a leak review. A question from
  the clean side is answered with behaviour; the answer is added to the specification, where the
  leak review sees it.

### Separation

The dirty repository is private, uses different credentials from the clean repositories, and is inaccessible to the clean side. 
The clean repositories were created after a special cleanroom-export, after being reviewed by a third party for leaks. 
The dirty repository was public under a different account 27- October 20 November 2026. The owner dates the change to private to about an hour before the first push to the 
clean repositories. In other words, the clean room code was created after it went private. Their contents and the outstanding handover are described below.

Some material the dirty side works with is public, and is kept from the clean side by rule rather
than by access: vendor BIOS images on ROM archive sites, the third-party disassembly, the source code
of open-source BIOSes and emulators (rules below), and S3's driver source code in a Windows
development kit. Nothing from that driver source is quoted, copied or cited, the leak reviewer does
not read it, and the dirty side deleted the project's copies on 17 November 2026.

The dirty-side use Mistral.ai as an agent (previously cursor.ai), while the clean-room side uses Claude.ai

## How the specification was written

The dirty side wrote the specification as rule tables (ID, rule, source, strength, checked by) under
a written brief:

- **Behaviour only.** Registers, values, ranges, formulas, inputs and outputs, error cases, and an
  order of steps only where a standard or the data book requires it. No instruction sequences, no
  routine structure, and no ROM offsets, routine names, labels, strings or private data layouts of
  any BIOS.
- **A source for every rule.** Each rule names a public source: the S3 data books, the PCI Local Bus
  Specification 2.3, the card's DRAM data sheet, VBE 1.2 and 2.0, VESA DMT, IBM's BIOS Interface
  Technical Reference of April 1987, VGATEST, Ralf Brown's Interrupt List, Ferraro or VGADOC. Where
  no public source settles a behaviour, the rule is labelled **project design choice**, or
  **black-box observation** (one value a program can see from outside, needed for compatibility),
  or it becomes a numbered open question.
- **No whole tables or sets.** A single observed value may be stated with its label; a whole table or
  a set of vendor choices may not (per-mode register blocks, FIFO values per mode, clock pairs per
  frequency, default refresh rates, the mode list with its attributes). Such values are derived from
  the standards and the data book instead, the timings from VESA DMT.
- **Observations stay dirty.** The writers could run the reference BIOSes in the project's emulator
  to check behaviour. Apart from the single labelled values above, what a reference BIOS did went
  only into the oracle notes, which are used later to check the clean ROM and never cross.
- **Forbidden reading.** The brief barred the writers from Phoenix's BIOS source material and the
  third-party disassembly. Identification facts taken from S3's driver files stay on the dirty side.
- **Primary extracts.** The pages of public sources that rules rest on are extracted into
  `primary-extracts/` ([general](cleanroom-facts/common/cleanroom/primary-extracts/), [S3](cleanroom-facts/s3/cleanroom/primary-extracts/)), so that a citation can be checked without the whole document.
- **Milestone contracts.** Milestone 1 uses the host POST text contract from public sources. The dirty side recorded caller activity for milestones 2-4 on a card on 2 and 20 November. The reviewed contract gives the calls, counting limits and acceptance criteria. The run files stay on the dirty side. For milestones 6 to 10 the clean side records the calls itself, in 86Box with the clean ROM (owner decision 86BOX-CONTRACT, 24 November 2026; [clean-room.md](cleanroom-facts/common/clean-room.md) "Group B").
- **Scope.** What has crossed covers milestones 1 to 4: the card posts with legible text; MS-DOS 6.22
  with EDIT, DIR, MORE and the CTMOUSE mouse driver; Superscape 3D Bench 1.0c; Chris's 3D Benchmark,
  which uses VESA mode 101h. Milestone 5 (the monitor sense) is dropped (24 November 2026). The
  rules for milestone 6 (FreeDOS 1.4) are written but not reviewed, and have not crossed. Milestone 7
  (DDC through VBE 4F15h, judged on the Trio64V2/DX, with the same ROM running on the Trio64,
  Trio64V+ and Trio64V2/DX), milestone 8 (DOS games under MS-DOS 6.22), milestone 9 (Windows 98 SE
  in safe mode) and milestone 10 (Windows 98 SE at 800x600 in 256 colours with its S3 driver) have
  pass conditions in [clean-room.md](cleanroom-facts/common/clean-room.md) "Scope"; their rules are still to be written.

## Open-source BIOSes and emulators

They are read for facts only, and only where the data book, VBE, Ralf Brown's list, Ferraro and
VGATEST are silent or unclear. Nothing is copied from them: no code, comments, identifiers, order of
routines, dispatch scheme or table layout, and nothing that may come from a vendor BIOS (mode tables,
register value tables, OEM strings, sets of vendor choices). Where a source and the data book differ,
the data book decides. A reading log records the file, the commit, the lines, the reason and the fact
taken.

- **Group A, BIOS implementations** (SeaVGABIOS, the Bochs VGABios, the INT 10h code of DOSBox-X and
  DOSBox Staging). Only the dirty side reads them: the specification writers, and the leak reviewer.
  A fact from them enters the specification only with a public source that confirms it, or as a
  labelled project design choice. The clean side does not read their source; it may run SeaVGABIOS
  as a black box.
- **Group B, hardware models** (the S3 models of DOSBox-X, DOSBox Staging and 86Box). Both sides may
  read them for chip behaviour.

## Project-owner decisions

Where a review found a gap that no public source closes, the owner decided it, and the rules carry
the decision as a labelled project design choice instead of a guess by the writer. Examples:

- the empty base and the MIT licence (2 November 2026);
- identification facts from S3's driver files stay on the dirty side (8 November);
- milestones 1 to 4 do without the monitor sense and always behave as on a colour monitor
  (8 November);
- the display FIFO setting of mode 101h was a provisional project choice, not a proved bound, until
  card runs under Windows 98 replaced it with a computed bound (issue #156);
- the fonts are Joseph Gil's public domain collection, which the clean side downloads from its public
  origin itself and checks against the file hashes in the allowlist; no font file, font table or font
  build script crosses (18 November);
- the clean ROM is real-mode code for a 486 or later (19 November);
- neither the clean ROM image nor its source (code, comments, identifiers, file names, build
  scripts) names a BIOS vendor or carries a BIOS vendor's brand or trademark. The rule requires a build
  check. Both may name the chip maker and the chip ("S3", "Trio64"), and the ROM's
  identification text does, so that hardware information tools such as HWiNFO identify the card
  (21 November). Noted neutrally, with no claim made on it: the Phoenix name
  is still in use as a brand and trademark for BIOS firmware, which is still being made (Phoenix
  Technologies' firmware business was acquired by Lenovo in April 2026), while the S3 name has not
  been used for graphics products since S3 Graphics was acquired by HTC in 2011.

## The leak review

The reviewer is a person or an agent session that did not write the file under review. The reviewer
is on the dirty side and never writes to the clean side. The reviewer may read anything except
Phoenix's BIOS source material, the third-party disassembly and S3's driver source code; reading one
of them by mistake is recorded and does not void the review. The reviewer's copies of the dirty
material and the review's evidence stay private: never in a public repository, on a public file
host, behind a link anyone can open, or in a public archive. The evidence goes to the owner or into
the review record, and the reviewer deletes their own copies once the record is written.

The rule-file reviews cover the selected milestone 1-4 units. The 21 November review read the previously audited tools, shared includes and emulator files in full, along with the process documents and primary extracts. Earlier reviews cover the PoC and the other tools. A question answered through the wall enters the specification only after review. The 21 November record distinguishes cleared versions, exact rewrites and files requiring another review. The author applied the exact rewrites verbatim and corrected the six returned files the same day, and a delta review of their own cleared the corrections that day, three of the files at the commit that applied its exact rewrites.

A leak blocks crossing: a ROM offset, routine name, label or string from a BIOS; an instruction
sequence, a routine's structure or an order of operations that no standard requires; a BIOS's table
layout; a table or a set of vendor choices copied whole; a byte run shared with a vendor BIOS that no
public source explains. A missing or weak source is not a leak. It is recorded as a note for the
author, who settles it with a citation, a label or an open question.

The checks, in order:

1. a mechanical search for names and offsets, the same one the export's gate runs;
2. the sources (a gap is a note, not a block);
3. where every value, table, timing and constant comes from;
4. expression: instruction sequences, routine structure, an order of operations that no standard
   requires, table layouts, copied comments and strings;
5. sentences about what a named BIOS does: kept only when a program can see it from outside and the
   clean side needs it, and then without the BIOS's name where the behaviour alone is enough;
6. every literal table longer than 32 bytes, compared with the vendor BIOS images.

Clearance is per rule ID, and a held ID holds only the IDs that cite it. A reviewer's exact rewrite,
applied verbatim, clears its row without another pass; an author's own rewrite is read again. After
the first full passes, each review reads only what changed since the commit of the last review. Each
review is recorded with its date, the reviewed commit, the reviewer, a statement that the reviewer is
not the author, the IDs cleared and held, and every finding with its decision.

### The reviews

| Date (2026) | Review | Result |
| --- | --- | --- |
| 1 November | Search of the first specification files by the dirty side, before any independent review | References to dirty-side documents removed; superseded by the review of 2 November |
| 2 November | Outside feasibility review by a separate agent session, which read dirty material and so may not act as a clean implementer | A clean ROM is feasible for one board, the ExpertColor DSP-3364P; correct the specifications and the acceptance tests first |
| 2 November | First independent leak review, sessions that had not written the files | All six in-scope files returned. No rule ID cleared and no copied expression found. Later-milestone material was deferred. |
| 7 November | Second pass, fresh sessions that had not written the files | 24 chip rules and the milestone call contract cleared on conditions (exact rewrites and cuts, applied later); the other files returned |
| 16 November | Audit of the tools, includes and emulator core allowed to cross, by the leak reviewer, not an author of the files | Cut a mode map taken from a BIOS image; turned a failure that rested on one BIOS's choice into a warning; moved driver-derived tables into the block the export cuts; removed driver-derived comments; the export and its gate added |
| 17 November | The owner's leak review rules | Only a leak blocks; clearance per rule ID; verbatim rewrites; delta reviews; the first check automated |
| 18 November | Delta review, OpenAI Codex in three assignments, none an author of the files | 528 rule IDs cleared; two held open questions settled by the reviewer's exact rewrites, applied verbatim afterwards |
| 19 November | First review of the PoC PCI option ROM, a Claude Code session that did not write it | All three files cleared |
| 20 November | Release delta review of v1.0.6, OpenAI Codex, not an author of the files | 529 rule IDs and 348 prose blocks cleared; VGALOG, VGAREGS, VGAREGSW and RUNTESTS.BAT cleared on their first review; VALIDATE held for three exact comment rewrites |
| 20 November | Tool delta review, OpenAI Codex, not an author of the files | The three rewrites verified and VALIDATE cleared at the common reviewed commit; the changes to VGASHOW and the emulator tests kept 

Note: the first cleanroom-export was done after this review. Later, the reviews have continued, as the clean room side asks questions and the dirty side answers. This process uses the "returns export" for the 
data sent from the clean side to the dirty side. And a "cleanroom-export" for the updated full set of data going from the dirty side to the clean side. The cleanroom-export is verified by a third party, the Leak reviewer. Both exports are automatically verified by tools as well.

Later reviews are not recorded here, but are available in git history for the cleanroom-export repository.

## The export

`make cleanroom-export DIR` assembles the crossing material into a directory, mechanically, from a
control file on the dirty side, which holds the clearance table and the pinned files and never
crosses. The crossing [`allowlist.md`](cleanroom-facts/common/cleanroom/allowlist.md) is a reviewed, dated snapshot of the decisions,
pinned like the other process documents. The dirty side's continuous integration runs the export on
every change to the control file, the tools, the emulator or the export script.

| Material | How it crosses |
| --- | --- |
| Chip rules (29 IDs), standard BIOS rules (325), part A (89), part B (49), part C (38), and the milestone contract | The 21 November review clears 530 IDs including ROM-10. Only selected rule and prose units may cross. |
| DOS tools and shared includes | As at their reviewed pin. A file a review holds is left out, and so is every tool that needs it |
| Emulator core and tests | As at their reviewed pin; a held file is left out. Test tags select which tests run |
| PoC option ROM and description | Copies at their reviewed pins. |
| Public standards and data books | As published. |
| Process documents and primary extracts | Whole-file pins are required. Each file must clear before the owner includes it. |
| The fonts | Not as files: the public origin and the file hashes only |

How the export enforces the review:

- **Cleared units only.** A rule row crosses only if its ID is cleared in the control file's clearance table, its text is identical to its text at the commit that clearance names, and each citation is cleared or expressly permitted by the review record. Prose crosses by the section it sits in, on the same conditions. Every commit a clearance names must be an ancestor of the exported commit.
- **Reviewed versions only.** Each tool, include, emulator, PoC, process document and primary extract
  file, named one by one, is copied as it was at the commit of its last review, not from the working
  tree. A newer version waits for a delta review; a file not yet reviewed, or held by a review, is
  left out, and the generated build leaves out every tool or test target that needs it.
- **Mechanical cuts.** The shared chip include crosses with its whole driver-derived block cut. The
  emulator tests carry `clean` and `vendor` tags, and the exported tests run only the `clean` set.
- **Never exported:** the vendor BIOS images, the patched ROMs and their code, the oracle notes, the
  dirty-side tools (S3ROM, CHIPID, ROMVER, MCLK), the writers' brief, the leak review procedure and
  its records, and the dirty side's font tables.
- **The leak gate.** The export checks authored code, selected rule text and primary extracts for names, offsets and driver material. The four reviewed process documents are checked with the same scanner at each review and may cross only as pinned files. The published standards and data books are outside this search. An unexpected hit or a prohibited file fails the export.
- **Manifest.** The export writes `MANIFEST.txt`: the source commit, whether the working tree was
  unmodified, every pinned file with its commit, the files waiting for a review, the held files and
  the tools not built because of them. The export refuses a working tree with modified tracked
  files, unless it is asked for a trial export, which its manifest then marks; a handover never uses
  one.
- **Review and export commits.** The 21 November record names the commit the reviewers read. The author applied its per-file decisions the same day: the pins name the reviewed commit, or the commit that applied an exact rewrite. The six returned files were left out until the delta review of the corrections cleared them, and the pins then moved to its reviewed commit or to the commit that applied its exact rewrites. The owner then held the emulator tests again, because one test failed on the dirty side's ROM build after those rewrites; the corrected tests went to a delta review of their own, and the export left them out until it cleared them the same day; the six pins then moved to that review's reviewed commit. Material with a known hold stays out of handover.

## The handover

The owner copied the export into three clean repositories:

| Repository | Holds |
| --- | --- |
| reinvga/docs | The rule files and specifications, the primary extracts, the process documents, the public standards and data books |
| reinvga/tools | The DOS test tools and their shared includes, with the rule files and specifications |
| reinvga/bios | The clean emulator core and its tests, and the PoC option ROM |

The three repositories were later merged into this one ("[Note on git history](#note-on-git-history)" below).

The first export on 20 November came from a modified local checkout. It omitted emulator and PoC files and differed from the main-branch export in generated files and the allowlist. Early pushes also included a dirty-side working note and a manifest with private paths and commit messages. The owner reports that the export was replaced and the history force-pushed on 21 November, with no reference to the old history remaining. The replacement export's manifest was edited before its first commit: the owner tried a list of renamed and deleted files in it, then decided against the list. That departed from the procedure, which commits the export unmodified; the owner states that nothing in the edit came from the dirty side. No clean-side session read the two stray items of the first export before it was replaced (the owner's statement). The earlier full-export clean test run is recorded separately. The review decisions are applied (21 November), and the delta review of the corrections to the six returned files cleared them the same day. The owner recreates the clean repositories from an unmodified export and records its source commit, manifest and test result. The corrections that followed the correctness notes were cleared by a delta review of their own the same day. Later changes on the dirty side wait for a delta review; until it has cleared them, the export carries the reviewed versions.


### Note on git history

After the export, the files were split into three repositories. 
Those repositories were later merged again. Git history was mostly preserved, but not entirely. 
Dates before 2026-11-22 on commits may be wrong.


## What the clean side may and may not do

May:

- read the public sources in the order of [`readings.md`](cleanroom-facts/common/cleanroom/readings.md): the data books, PCI 2.3,
  the PCI ID database, the DRAM data sheet, VBE 1.2 and 2.0, VESA DMT, the IBM reference and
  VGATEST first, then Ralf Brown's list, Ferraro and VGADOC;
- read the Group B hardware models for chip behaviour;
- run SeaVGABIOS as a black box, and run 86Box and DOSBox-X with the clean ROM;
- trace the INT 10h calls made to the clean ROM in 86Box, with no other video ROM present, a host
  board without onboard video whose system BIOS is run but never read, and the ROM in memory compared
  with the clean image before a trace is used;
- ask questions through the wall.

May not:

- read the dirty side's repository or any of its material;
- read Group A source code;
- run an emulator with a vendor video ROM, or read the results of runs of the vendor BIOSes;
- take an emulator's answer as an expected value in a test;
- take font data from anywhere but Gil's collection at its public origin.

## Checking the clean ROM

The dirty side checks the clean ROM when there is one: with the emulator tests; against the oracle
notes (where the specification deliberately differs from a vendor BIOS, the specification wins);
with a similarity check that lists every byte run of 32 bytes or more that the clean ROM shares with
the vendor BIOSes, apart from the fonts and the tables a public standard defines, and investigates
each one; and on the card, with a way back to the card's own BIOS. Only pass or fail and observed
behaviour go back to the clean side, as answers through the wall.

## Limits and open items

No one can prove that an AI agent never saw vendor BIOS code in its training. The separate session
  and the similarity check reduce that risk; they do not remove it. For the project's own dirty
  material, the dirty-side repository is opted out of the GitHub Archive Program, which copies public
  repositories into long-term archives, and the GitHub Copilot setting "Allow GitHub to use my data
  for AI model training" is disabled on the GitHub account that owns the dirty-side repository, and
  was disabled before that repository was created.
