---
name: cleanroom-import
description: Use when a new cleanroom export has arrived from the dirty side (a new commit in ../cleanroom-export) and is to be processed - "process the new cleanroom-export", "import the export". Merges its docs/ into cleanroom-facts/common and its docs-s3/ into cleanroom-facts/s3, takes its datasheets under their new names, records its answers to our return questions in return/, and files GitHub issues for every findings.md row and new rule the ROM fails, for the work the answers leave, and for tool changes worth porting.
---

# Importing a cleanroom export

The dirty side sends its rules, findings and answers to our questions as a commit in
`../cleanroom-export` (its `MANIFEST.txt` lists what crossed). An import brings that commit into this
repository as one pull request and turns everything that needs work into issues. The import PR
changes no ROM behaviour, tool or emulator code: fixes come later, one issue at a time.

What is new is the diff between the export's last commit and the commit of the previous import:
normally `HEAD~1..HEAD` in `../cleanroom-export` (check `git log` there; the previous import's
commit message names the export commit it took, `cleanroom-facts: the cleanroom export of <date>
(<sha>)`).

## Rules that hold throughout

- Read [AGENTS.md](../../../AGENTS.md) first. We are the clean side: never read dirty-side material
  beyond what the export carries.
- `MANIFEST.txt` at the top of this repository and the crossing allowlist are the dirty side's.
  `MANIFEST.txt` is the export's latest, copied in unmodified at each import (owner, 12 December
  2026), never edited here. The allowlist changes only through the merge of the export's own copy.
- Issues and the questions file name no clean ROM source or design in what goes back to the dirty
  side; issues may cite our source (they stay here).
- Generated text: no long dashes, no emoji, no accented letters (AGENTS.md "Documentation").

## 1. Read the export

In `../cleanroom-export`:

    git log --oneline -5
    git diff HEAD~1 HEAD --stat -M
    git diff HEAD~1 HEAD -- MANIFEST.txt

Then read the whole diff of every changed file but the PDFs. Large files go through the Read tool
in pages. Note in particular:
- `docs/cleanroom/findings.md`: the new rows of its table are the dirty side's check of our ROM, and
  its intro names the ROMs and bench runs checked.
- New and changed rule rows (an ID column) in bios-rules, chip-rules, spec A, B, C, and any new
  part (spec E and later).
- Open questions marked **[Answered ...]**: those that name one of our `Q-<date>-<n>` are answers
  to our return questions.
- `src/`: the dirty side's copy of the tools and the emulator. Only a source change there matters
  (a `version.inc` bump alone ports nothing).

## 2. Worktree

As AGENTS.md asks, a new worktree and branch rebased on the remote main:

    git fetch origin
    git worktree add -b import/export-<sha> ../vga-import-<sha> origin/main
    export NASM=/home/perhenden/devel/rein/nasm/nasm-3.02/nasm   # a worktree has no nasm/

## 3. Merge docs/ and take the datasheets

At the top of the worktree:

    python3 .claude/skills/cleanroom-import/import_export.py --export ../cleanroom-export --dry-run
    python3 .claude/skills/cleanroom-import/import_export.py --export ../cleanroom-export

The script ([import_export.py](import_export.py)) does the mechanical part:
- **Mapping.** Since 12 December 2026 the export keeps the general rules in `docs/` and those of
  the S3 Trio64 family in `docs-s3/`, and so do we (owner, 17 December 2026): `docs/x` goes to
  `cleanroom-facts/common/x`, `docs-s3/x` to `cleanroom-facts/s3/x`, and `docs/poc-rom.md` to
  `cleanroom-facts/s3/86c764-rom.md` (the PoC ROM of the 86C764 card: S3, though the export keeps it
  in `docs/`; owner, 17 December 2026). `docs/cleanroom/clean-room-process.md` is reported only:
  our `cleanroom-process.md` has its own text. Each spec (A, B, C, E) is split in two files of the
  same name, one in each tree; a rule ID and an open question number live in one of them.
- **Merge.** Both export versions are first converted to our layout: every relative link is
  resolved to the file it names and written again from our copy's place, and a display path
  `` `docs/x` `` or `` `docs-s3/x` `` of a file the export holds becomes `` `cleanroom-facts/common/x` ``
  or `` `cleanroom-facts/s3/x` ``. Then `git merge-file` merges them into our file, which keeps
  our own edits (rows we added, "Checked by" cells, GitHub links). Files the export added are
  written converted; a file it moved from `docs/` to `docs-s3/` is merged from its old place.
  A rule the export moves from one half of a spec to the other shows as a conflict when we had
  edited it: put our edit into the half that has the rule now.
- **Datasheets.** A PDF the export renamed is `git mv`ed to the new name when ours has the old name
  and the same bytes, and a new one is copied in. The owner wants the export's file names. The
  markdown copies under `datasheets/s3/markdown/` keep the names the export gives them. The ViRGE
  books and the HTML conversion of the Trio64V+ book (`db018-...-jul95.pdf.html`) are ignored by
  the owner's decision (`IGNORED_DATASHEET` in the script).
- **Manifest.** `MANIFEST.txt` is replaced by the export's, byte for byte.
- **Report.** The lines that still name a renamed datasheet, the export's `src/` and `standards/`
  changes, links in cleanroom-facts/ and return/ that do not resolve, and conflicts.

Resolve every conflict by hand. Usually it is a line both sides changed, and the result is the
export's text in our link form. Fix every reference the script lists. A reference in `src/rom` (the
citation key in `src/rom/vga/rom.asm`) changes the ROM image, so run `make rom-bump`
([src/rom/CLAUDE.md](../../../src/rom/CLAUDE.md)). A new file the export cites from `standards/`
goes in with a line in `standards/README.md`.

Check that the merge kept our edits: for each merged file, the lines that differ between our file
and the converted new export file should equal those that differed from the converted old one.

## 4. Check the ROM against what is new

For every findings.md row, and every new or changed rule row with strength must or should, read the
ROM source and decide: met, not met, or met by a deliberate owner choice against the rule (find the
issue that made the choice). Build first (`make`) when an answer needs the image: the first bytes
for a ROM-layout row, the mode list for a 4F00h row, and so on. The emulator answers the rest
(`python3 src/emu/tests.py --rom build/video/rein/86c764_m55.vbi -k <test>`, `--chip 765` with
86c765_m55.vbi). Keep a list: rule, met or not, where in the source, and the issue that will fix it.

## 5. return/

[return/dirty-side-questions.md](../../../return/dirty-side-questions.md), for each of our
questions the export answers:
- if the ROM already meets the answer's rules, take the question out (its text stays in git history);
- otherwise give it a `**Status:**` line under its heading: answered (cleanroom export <sha>,
  <date>) by <rule IDs> in <linked spec>, what the answer says in a sentence, and that findings.md
  flags the ROM if it does. No issue numbers and no clean source here: the file goes to the dirty side.

Update the Status lines of questions answered in part. Then add a section to
[return/question-notes.md](../../../return/question-notes.md) before the numbered notes,
`### Answers in the cleanroom export of <date> (<sha>)`, with:
- a paragraph naming the questions answered, the dirty-side commit and the ROMs findings.md checked;
- a table `| Question | Rule | ROM |`, the ROM column saying "meets it; question taken out" or
  "to change: ... (issue #N)";
- the findings rows not met, with their issues.

Check the questions file and the return export:

    python3 -c "import sys; sys.path.insert(0,'return'); import return_export as r, tempfile; r.check_questions('return/dirty-side-questions.md', tempfile.mkdtemp())"
    make return-export-test

## 6. Issues

Create them with `gh issue create -R reinvga/vga` (the account `perhenden`, `gh auth status`). Edit
a body with `gh api -X PATCH repos/reinvga/vga/issues/<n> -F body=@file`. Labels: `fix`, `question`,
`enhancement`, and the chip codes `764`, `765`, `775` of each image concerned. The format of the
issues of earlier imports (#278 to #282, #364 to #369):

- **One issue per finding or group of related rules the ROM fails.** Group rows with one cause or
  one fix. Sections:
  - **What is wrong.** The rule IDs, their strength and decision, linked to the spec on main
    (`../blob/main/cleanroom-facts/common/...` or `.../s3/...`, the half that has the rule); the
    values findings.md gives.
  - **Cause.** The source file and routine; the PR or issue that made it so.
  - **Effect of the fix.**
  - **How it is tested.** Emulator test, VALIDATE or S3TESTS line, card runs.

  End with "Found by the import of the cleanroom export <sha> (<date>)." A deviation that is an
  owner's choice gets `question` and "What to decide" (keep it and ask the dirty side, or follow
  the rule) instead of a fix.
- **One issue for each answered question** (owner, 17 December 2026; until then one issue for all of
  them, as #369): what the answer says, its rules, whether the ROM meets them, and a checklist of
  what is left: tests and expected values that still follow the old rule, `EXPECTED_FAIL` entries,
  citations in the ROM, open issues the answer settles, later work it schedules. Point to the fix
  issues instead of repeating them. A question answered only in part gets one too.
- **One issue for porting the tool and emulator changes** when the export's `src/` changed (as #282):
  what each change does, whether we need it, and that it is ported by diff, never copied over our
  newer files. The owner wants the relevant ones ported right after the import (17 December 2026),
  in a pull request of their own that names the issue.

## 7. Commit, check and the pull request

One commit, `cleanroom-facts: the cleanroom export of <date> (<sha>)`, with a body naming the merge
base, the new files, the datasheets, the return/ changes and the issue numbers.

Then run `make` and `make typecheck` (mypy from `/tmp/mypyvenv` if needed). With a ROM change (a
bumped citation), also run `make check`, and compare the images with main's: only the version
string and the checksum may differ. Push the branch and open the PR against main.

The PR body:
- what was imported and from which dirty-side commit;
- the cleanroom-facts changes and the new rules;
- the return/ changes;
- the issues, one line each;
- the checks run.

The owner merges it.
