# The return export: what the clean side sends back to the dirty side

Specification, 22 November 2026. Written on the dirty side for the clean side, which implements it
in the clean repository. It crosses after a leak review, like the other process documents. It
describes a process and file formats only: no BIOS material.

## Purpose

The clean-room export carries the specification, the tools and the tests from the dirty side to the
clean side. The return export is the way back. It carries what the dirty side needs to check the
clean ROM and to answer the clean side's questions:

- the built ROM image, for the similarity check against the vendor BIOSes, the comparison with the
  dirty side's records of how those BIOSes behave, and runs on the card;
- the clean side's test results: the emulator run and the logs of the DOS tools;
- questions to the dirty side.

It never carries the clean ROM's source code or anything else that shows how the clean ROM is
built inside. The dirty side judges the clean ROM as a black box, by its behaviour, and answers in
behaviour ([clean-room-process.md](../../../cleanroom-process.md) "The wall"). A dirty-side reader who saw
the clean source could, when replying, steer its implementation towards a vendor BIOS's internals.
Keeping the source out removes that channel.

## Requirements

Each requirement has an ID (RX-n), so that the leak review and the clean side's tests can refer to
it. *must* is binding; *should* is the default unless the clean side records why it differs.

### The command

| ID | Requirement | Strength |
| --- | --- | --- |
| RX-1 | The clean repository has one command for the export, `make return-export DIR=<folder>`. It writes the export to a new or empty folder outside the repository. It also writes one archive file of that folder, `<folder>.zip`, which is what is handed over | must |
| RX-2 | The export is made from a committed state: the working tree has no modified tracked files, or the command refuses with exit code 2. `ALLOW_MODIFIED=1` makes a trial export, which says so in its manifest and is not handed over | must |
| RX-3 | The command takes the inputs by name: `ROM=<image>` (required), `CARDLOGS=<folder>` (optional, the logs of one or more card runs) and `QUESTIONS=<file>` (optional). It runs the emulator tests itself (RX-9). Nothing else is taken from the working tree | must |
| RX-4 | Exit code 0 when the export is written and every check of RX-14 to RX-18 passed; 1 when a check failed (the folder is then removed, and nothing is handed over); 2 for a usage error | must |

### What the export carries

| ID | Requirement | Strength |
| --- | --- | --- |
| RX-5 | `rom/` holds the ROM image exactly as built, byte for byte, under the name the clean build gives it | must |
| RX-6 | `rom/BUILD.txt` names the clean commit the image was built from, the build command, the assembler and its version, and the image's size and SHA-256. The image must be the one that commit builds: the command builds the ROM again from the committed source into a temporary folder and compares the two images byte for byte (RX-15) | must |
| RX-7 | `rom/BUILD.txt` also gives the build's result lines: the size check and the checksum line. It does not give the assembler listing, a map file, symbol names or source lines | must |
| RX-8 | `logs/card/<run>/` holds the files of each card run as the DOS tools wrote them (for example VALIDATE.LOG, VBESHOW.LOG, VGASHOW.LOG, the .DBG files, VGAREGS.TXT, the VGALOG*.BIN files, as RUNTESTS.BAT leaves them). Each run folder has a `RUN.txt`: the date, the card, the monitor, the ROM image's SHA-256 and the command run. A run folder whose ROM SHA-256 differs from the image in `rom/` is refused. The files may come from the test machine packed by the clean-room distribution's `src/tools/zip/ZIP.EXE` (Info-ZIP zip 2.32 for DOS); `CARDLOGS` then names the unpacked folder, and the archive itself is not exported | must |
| RX-9 | `logs/emu/` holds the output of `make check ROM=<image>` run by the command on that image: the summary line of every test, and the tool output and debug logs in the folder the tests write | must |
| RX-10 | `questions/` holds the questions file (format below), when given | must |
| RX-11 | `MANIFEST.txt` lists every other file of the export (all but itself) with its size and SHA-256, the clean commit, whether the tree was unmodified, and the time the export was made (UTC) | must |
| RX-12 | Nothing else: no source file of the clean ROM (assembly, includes, scripts that generate code or tables), no listing, map or symbol file, no specification drafts, no notes of the clean side's design. The export carries outputs and questions only | must |
| RX-13 | The clean side keeps every exported state: the commit is tagged `return-export-<date>-<n>` in the clean repository, so that a question or a finding about the export can be traced to its source by the clean side, without the source leaving it | should |

### The checks before anything is handed over

| ID | Requirement | Strength |
| --- | --- | --- |
| RX-14 | Allowed files only: every file in the export is under `rom/`, `logs/`, `questions/` or is `MANIFEST.txt`, and has an extension of an allowed kind (the ROM image, .txt, .log, .dbg, .bin from VGALOG, .md for the questions). An assembly, include or script file anywhere in the export fails the check | must |
| RX-15 | The ROM in `rom/` is identical to a fresh build of the named commit (RX-6) | must |
| RX-16 | No source text: no line of the clean ROM's source files occurs in any exported text file. The check compares every exported text line of 20 or more characters, as a whole line, with every line of the source files, both with their spaces trimmed; a match fails. A tool's output line that quotes a value the ROM returns (an identification string, for example) is not a source line and passes. The check finds whole copied lines only: a shorter, edited or binary copy is not found by it, and RX-12 forbids it all the same | must |
| RX-17 | No personal or machine data: no absolute path of the machine that made the export (a home directory, a user name, a host name) in an exported text file; the command replaces the repository's own path with `<repo>` in the emulator logs and fails on any other absolute path | must |
| RX-18 | The questions file has the format below; a question that contains code (an instruction sequence, a code block) fails the check | must |

### The questions file

| ID | Requirement | Strength |
| --- | --- | --- |
| RX-19 | `questions/QUESTIONS.md` has one section per question, headed `## Q-<date>-<n>`, with these fields: **Milestone** (1-4, or later); **Rules** (the rule IDs the question concerns, for example MODE-136, POST-23, or "none"); **Question** (what the clean side wants to know, as behaviour a program can see: registers, values, flags, BIOS data, video memory, timing); **Observed** (what the clean ROM does now, from the logs in this export, by file and line); **Tried** (the public sources read: data book section, VBE, Ferraro, RBIL, VGADOC, VGATEST); **Wanted** (the form of the answer: a value, a rule, a yes or no) | must |
| RX-20 | A question asks for behaviour, never for how a vendor BIOS does something inside: not its code, tables, offsets, routine order or strings. A question that asks "what does the reference BIOS do" is rewritten as "what must a program see" before it is sent | must |
| RX-21 | A question carries no clean ROM source, pseudo-code or design notes. It may name the clean ROM's behaviour (Observed) and the rule it reads (Rules) | must |

## On the dirty side

These are the dirty side's duties, stated so that the clean side knows what comes back and what
does not.

| ID | Requirement | Strength |
| --- | --- | --- |
| RX-22 | The dirty side stores each export as received, under its archive name, with the archive's SHA-256, in a dirty-side folder; nothing of it is changed | must |
| RX-23 | The dirty side checks the manifest (RX-11) and the run folders (RX-8) before it uses an export, and refuses an export whose checks fail | must |
| RX-24 | The dirty side reads no clean source. If an export carries a file RX-12 forbids, it is not opened: the export is refused, and the clean side is told which file broke which requirement | must |
| RX-25 | The dirty side uses the ROM image for the similarity check against the vendor BIOSes, the comparison with its records of how those BIOSes behave, and runs on the card with the project's tools | must |
| RX-26 | Answers go back only through the clean-room export: as rule text in the specification (a new or changed rule, an answered open question) after a leak review, with the question's ID (Q-<date>-<n>) in the rule's source or the question's record. There is no direct reply: no message, issue comment or note to the clean side outside the export | must |
| RX-27 | Findings of the similarity check or of that comparison go back as behaviour only: the failing rule ID, the call and its inputs, what the clean ROM returned, what a program must see. A finding never names a vendor BIOS's code, table, offset or bytes, and never suggests a code change | must |
| RX-28 | Card runs the dirty side makes of the clean ROM go back as the unedited tool logs of those runs (the same layout as RX-8), through the clean-room export after the leak review; the dirty side adds no comment to them beyond RX-27. A WRENCH log goes back with its driver and path lines held by the dirty side's tool (decision WR-1), never edited by hand; of a stock-ROM WRENCH run only what decision WR-2 names goes back | should |

## Tests of the exporter

The clean side tests its implementation with these cases, each on a small fixture repository:

1. A committed tree, a ROM built from it, no card logs, no questions: exit code 0, a manifest
   with every other file and its SHA-256 (RX-1 to RX-11).
2. A modified tracked file: exit code 2 without `ALLOW_MODIFIED=1`; with it, the manifest says
   it is a trial export (RX-2).
3. A ROM image that differs in one byte from the fresh build: exit code 1 (RX-15).
4. An assembly file placed in `logs/card/`: exit code 1 (RX-14).
5. A log line copied from a source file: exit code 1 (RX-16); a log line that quotes the
   identification string the ROM returns: exit code 0.
6. A log with the machine's home directory in it: exit code 1, unless it is the repository's
   path, which becomes `<repo>` (RX-17).
7. A card run folder with another ROM SHA-256 in its RUN.txt: exit code 1 (RX-8).
8. A question with a code block, or without the Rules field: exit code 1 (RX-18, RX-19).

Written 22 November 2026.
