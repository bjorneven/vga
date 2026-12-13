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

## Moving code into its layer

The rules are in src/rom/CLAUDE.md ("Layers: generic, family, chip"); where each piece of
today's code goes, with its hook and new name, and how far the move has come, is in
[layers-map.md](layers-map.md). Asked to refactor the ROM, do the first task of "Doing it" if it
is still there, then the next stage the status in layers-map.md shows; a general clean-up of a
file comes on top of its stage, not instead of it. One stage (or one PR of stage 3) per PR, and
the PR updates the status.

1. **Profiles.** `s3-trio64/764.inc` and `765.inc` with every capability and the chip values
   (PCI IDs), `chips.py` reading them, `-DPROFILE` instead of `-DCHIP_765`, the ten
   `CHIP_765` blocks as capability tests, and vesaparm.py taking the FIFO unit, not the chip.
   `chip_code` and `chip_data` stay empty macros until stage 3. Rewrite the comments that name
   `CHIP_765` (the code they describe changed). Check: `make rom-compare BASE=<ref>`; do the
   `rom-bump` as the PR's last commit.
2. **Tools and contract:**
   - The `Layer:` lines (`mixed` for files to split), `vga/hooks.inc`, `s3-trio64/hooks.inc`.
   - `make layers` (in `make check` and CI), going by the `Layer:` lines and skipping `mixed`
     files: they match their folders; no chip-number conditional, no `%ifdef HAS_`; generic
     files use no S3 name and call no family routine but a `chip_*` hook; every hook is defined
     by every family and every `chip_` label is in the contract; every profile defines every
     capability; every path a comment, Markdown file or test names (`vga/mode/clear.inc`) exists.
     It prints where each `HAS_x` is tested and which files are still `mixed`.
   - The emulator fails a run when code in a generic file touches an extension register (CR2D
     and up, SR08 and up, 46E8h, 4AE8h, the engine; `codemap.py` maps addresses to files).
   - The emulator tests take what the image does (the 3C3h write, 4F15h, 1-cycle EDO) from its
     profile through `chips.py`, and the hardware from the model (`--chip`); they stop assuming
     one from the other (`Machine.chip == 'vplus'` stands for both today), and a new run puts
     the 765 image on the Trio64 model, where 4F15h answers "no DDC" (`ext_chip_match`).
3. **The moves,** one topic per commit, in three PRs each with its own card run, so a regression
   points at few topics: POST and the mode set; text and graphics output; VBE and DDC. The first
   move makes the Makefile's `ROM_INCS` take `.inc` files at every depth. A move updates every
   path that names the moved file in the same commit (about 450 today: ROM comments, bios.md,
   tools.md, ideas.md, docs/, the tests; `make layers` finds the rest). Report the free space
   after each commit; the whole move may cost at most 200 bytes, and more is the owner's
   decision.

A refactor leaves the DOS tools (src/tools) and what the tests expect unchanged: the tools' card
results and the emulator tests' expectations are the proof that the behaviour stayed. What the
move needs of them comes in stage 2: there the four tool
comments that name a ROM file by path (s3tests.asm on `engine_clear`, validate.asm on
`vga/gfx/vesa.inc` and `s3-trio64/gfx/vesascroll.inc`) name the routine instead, in a PR of their own with no
tools version bump (src/tools/CLAUDE.md). A stage 3 PR changes no file in src/tools and, in the
tests, only paths.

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
- In the PR body: free space before and after, the coverage numbers of the coverage run, and the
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
