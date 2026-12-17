---
name: refactor-video-rom
description: Use when asked to refactor, clean up, reorganize or shrink the video ROM source (src/rom). Sets the aim (short, easy-to-change code), keeps the documentation, and gives the trade-off between free ROM space, speed and legibility, with rules for when repeated code becomes a shared routine, how many calls a path may take, and how code moves into its layer (generic, chip family, chip).
---

# Refactoring the video ROM

The rules in [AGENTS.md](../../../AGENTS.md), [src/rom/CLAUDE.md](../../../src/rom/CLAUDE.md) and
[src/assembly.md](../../../src/assembly.md) apply as always: citations, one topic per file, the
image layout, shared routines, the hot paths, the speed rules, and the emulator comparison with
the image before. This skill adds the owner's aims for a refactor and how to weigh them.

## Aim

1. **Easy to change.** A reader sees which part does what, how it follows the project's rules,
   and where to change it. Aim for short code: fewer lines that say the same thing, not dense lines.
2. **Reorganize when needed, not only tidy.** Every refactor reconsiders how the code is grouped
   into folders, files and routines, and regroups it where that better reaches the three aims of
   the trade-off below: more free space, the speed of the hot paths, and legibility.
   As modes and features grow, the old boundaries may no longer fit the topics. Moving a routine
   to the file of its topic, merging or splitting files, or splitting a function into steps, is
   part of the job. A refactor also checks each piece's layer (src/rom/CLAUDE.md, "Layers"):
   code in the wrong layer is moved, and a chip difference is put in the first form that fits.
3. **Keep every bit of documentation.** No comment, citation, reader note or source pointer is
   lost. Comments move with their code; a comment on two merged copies goes into the shared
   routine, with both callers' reasons if they differ. Rewrite a comment only when the code it
   describes changed.

## The trade-off: free space, speed, legibility

The owner wants free space back, balanced against speed and legibility. In order of weight:

- **Legibility everywhere but the hot paths.** A shared routine that names one task ("set the
  CRTC from a table", "wait for vertical retrace") reads better than the same eight lines twice.
  Reuse is the normal way to both save space and improve legibility.
- **Speed on the hot paths** (src/assembly.md lists them). They may stay more complicated than
  the rest of the code, as now. Space is saved there only where it costs no speed.
- **Space** is what we look for, actively: search for repeated and nearly repeated code, not
  only what turns up while reading.

### When repeated code becomes a shared routine

A near CALL is 3 bytes, the RET 1, and register setup for parameters adds more. On a 486 the
CALL/RET pair costs about 8 clocks (i486 PRM: CALL near 3, RET near 5), and a reader has to
jump away and back. Merging k copies of B bytes saves about (k - 1) x B - 3k - 1 bytes, less
the parameter setup; the ROM's code averages 2 to 2.5 bytes an instruction. So the size a copy
needs depends on how many copies there are:

- **Always allowed:** the register access helpers (`cr_get`, `cr_set`, `cr_mod`, `sr_set`,
  `gr_set`, `crtc_port`, `attr_get` and their kind), the ROM's basic tools; and extra entry
  points into one body (`cr_get` sets the port and jumps into `reg_get`).
- **Shared routines from repeated code:** with 2 copies, about 15 instructions (about 35 bytes)
  or more per copy; with 3 or more copies, about 8 instructions (about 18 bytes) or more.
- **Small helpers** below those sizes only when all three hold: the helper names one idea the
  reader would otherwise work out at each place (`caller_page`, `cursor_of_page`), it has 4 or
  more callers, and no caller calls it inside a hot loop. Otherwise short repeated code stays
  inline, or becomes a macro if the repetition itself hurts reading (a macro saves no space).
- **Existing small helpers** stay as they are unless the refactor touches their code anyway; no
  mass inlining.
- **Near-copies:** two pieces that differ in a constant, a port or a table pointer become one
  routine with the difference in a register. If merging needs a flag that switches between two
  different behaviours inside the routine, keep them apart: that reads worse.
- **One task per routine,** named after what it does, with the in/out/kept registers in its
  comment (src/assembly.md). If it cannot be named without "and", it is two routines or none.

### How many calls a path may take

- **Depth:** below an INT 10h function, at most three levels of helpers, not counting the
  toolbox: `hw/` and the mode lookup (`current_mode_row`, `mode_row`). Extra entry points into
  one body count as one level with it. A deeper chain is fixed by folding a helper that has one
  caller.
- **The toolbox** (`hw/`) is read by name: every routine there states what goes in, what comes
  out and which registers it keeps, and calls at most two levels itself. Code goes there only
  when it is about the hardware.
- **The stack** is checked by the emulator test `int10_stack` (src/emu/rom_test.py) against
  `STACK_LIMIT`: the deepest use today, rounded up to 16 bytes. When a change makes the ROM
  shallower, lower the limit to the new maximum, rounded up to 16. Raising it is the owner's
  decision.
- **Hot paths:** a shared routine is called once per call or per block, never per character,
  pixel, line or register inside a loop. A helper that would be called per line is inlined into
  the loop, or the loop goes into the helper. A function looks up the mode once and passes the
  row on (DI), rather than each helper calling `current_mode_row` again.
- **Mode set:** its port writes cost 16+ clocks each plus the bus cycle, so a call per register
  group (the CRTC, the sequencer, the S3 extensions) costs nothing that matters; a call per
  single register write in a loop does.
- **Cold code** (POST, the information functions, error paths, AH=1Bh/1Ch, VBE 4F00h/4F01h):
  calls are free; reuse as much as reads well.

### Choices to avoid

- Saving bytes with tricks that need a comment to be understood (reusing flags across a call,
  jumping into the middle of another routine, shared tails by fall-through between functions),
  outside the hot paths.
- A new routine with one short caller: it saves no space and adds a jump (a long step of a
  function, such as a POST step, may stand alone for structure).
- Splitting a hot loop over routines to save space.

## Keeping code in its layer

The rules are in src/rom/CLAUDE.md ("Layers: generic, family, chip"). The move into layers is done
(issue #307): every file is generic (`vga/`), the S3 Trio64 family's (`s3-trio64/`) or one chip's
(`s3-trio64/<code>/`, the profiles), and no file is `mixed`. A refactor keeps it so:

- Code goes into the most general layer that covers it; generic code reaches the family only
  through a `chip_*` hook or a family value of the contract (vga/hooks.inc, "Hooks" and "Family
  values"). A new hook or value goes into the contract in the same commit, with its registers.
- `make layers` (src/rom/layers.py, in `make check` and CI) checks the source;
  `rom.image.layers` (src/emu/layercheck.py) checks what runs: no extension register touched by
  generic code. The suite runs the 765 image on the Trio64 model (`765_on_764`) and the 764 image on the
  Trio64V+ model (`764_on_765`) too.
- A frame that generic code and the family share has the generic locals first, the family's
  below a `*_CHIP` mark, its size a family value (`VESA_CHIP_LOCALS`, `DDC_CHIP_LOCALS`).
- What is left for a second family: the VESA modes' AH=00h numbers (S3M-4) are generated into
  the generic rows (vesaparm.py), and `chip_data` is empty (the family switches to `modedata`
  in its own files).

A refactor leaves the DOS tools (src/tools) and what the tests expect unchanged: the tools' card
results and the emulator tests' expectations are the proof that the behaviour stayed. A tool
comment that names a ROM file or routine the refactor renames names what the ROM does instead,
with no tools version bump when the tools stay byte-identical (src/tools/CLAUDE.md).

A shared routine is merged within a layer, or from the family into generic when a generic source
covers it; two families' copies of one idea are not merged. Free space and coverage are reported
per image, and chip-only code counts only in its own image's coverage.

## Doing it

- Record the free space build.py prints before starting; build after each step and keep a
  step only if it saves space or reads better (ideally both).
- Do the work by topic, one commit each, so each step can be compared in the emulator on its own
  (AGENTS.md, "Verifying a change").
- Rewrite where it reads better; the images need not stay byte-identical, the behaviour must.
  Each commit: `make check` green and `make rom-compare BASE=<the commit before>` "the same"
  (src/emu/romcompare.py: byte for byte, else every call of its lists side by side on every
  model). Add to its lists the calls a rewrite's edge cases need, in the same commit; a
  difference it shows is a bug or a behaviour change, and a behaviour change is no refactor.
  Mind the machine: the comparison keeps one call's state at a time (about 400 MB a process);
  never keep every step's video memory.
- In the PR body: free space before and after, the coverage of each image before and after
  (`make coverage`, each run from its own checkout), and the
  shared routines added or removed with their callers.
- Add what the refactor taught about the rules to src/rom/CLAUDE.md or this skill, in the same PR.
- A refactor needs a card run afterwards: the emulator models neither timing nor the display
  FIFO, and moved code changes the hot paths' alignment. As the last step, once the PR is open,
  open a GitHub issue for the card run (REST API), labelled with the chip code of every image
  that changed (`764`, `765`, later `775`). It names the PR and the ROM version, asks for
  RUNTESTS on every test card of those chips (AGENTS.md, "Project context"), and says what to compare: VALIDATE and S3TESTS
  counts and lines against each card's previous run on the share (`<chip>_<counter>.zip`), all
  of which should be equal apart from the version and the sign-on. Link the issue in the PR
  body; it is closed when every card's run is explained.
