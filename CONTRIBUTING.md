# Contributing

You can contribute by testing. We are looking for test data from cards with S3 Trio-family chips:
the Trio32, Trio64, Trio64V+, Trio64V2 and Trio64UV+. Cards differ from board to board, and data
from boards we don't have shows us how to support them. [README.md](README.md) says what the
project is.

There are two ways to test:

- **Profile your card with PROFILER** (below). You don't need our ROM, an EEPROM programmer or any
  changes to your card: PROFILER runs with the card's own BIOS. It's the easiest way to help, and every
  board we hear about helps.
- **Test our ROM on your card**: put our ROM on a spare EEPROM, run RUNTESTS.BAT and open an issue
  with the results archive ([getting-started.md](getting-started.md), and "Your first test run" in
  [tools.md](tools.md)). Keep a copy of your card's original ROM so you can go back
  ([docs/flashing.md](docs/flashing.md), "Going back to the card's own BIOS").

You can also contribute code and documentation ("Contributing code", at the end).

## Profile your card with PROFILER

S3 Trio64-family cards differ from board to board: the amount and type of video memory, the memory
chips and how fast they can run, and on some boards strapping pins that are left floating. PROFILER
records these things in a small text file. From the profiles we choose the memory clock and settings
of each board, and can later build a ROM image tailored to it.

### What you need

- A card with an S3 Trio64-family chip: Trio32, Trio64, Trio64V+, Trio64V2 or Trio64UV+
  ([features.md](features.md), "Chips"). The chip's name is printed on the largest chip on the card
  (86C764, 86C765, 86C775 and so on).
- A PC with a 386 or later that boots plain DOS (MS-DOS, FreeDOS, or Windows 9x restarted in
  MS-DOS mode). Don't run it in a DOS box under Windows.
- `PROFILER.COM` from the tools zip of a [release](https://github.com/reinvga/vga/releases)
  (`tools-<version>.zip`), or built with `make` ([tools.md](tools.md)).

### Run it

1. Copy `PROFILER.COM` to the DOS machine.
2. Run it, with the output going to a file named after your card:

   ```
   PROFILER > STB765.TXT
   ```

3. Answer the two questions on the screen and press Enter after each. Press Enter alone if you don't
   know an answer.
   - **Card name**: the maker and model, as printed on the card or its box (`STB Powergraph 64`).
   - **DRAM part number**: the code printed on the video memory chips, the small chips around the S3
     chip (`V53C16258H50`). If the chips have different codes, type the one most of them carry.
4. If your card misbehaves in a way that comes and goes from one power-on to the next, also do
   "Optional: profile it after several power-ons" below.

PROFILER finishes in a second. It exits with code 1 and writes `chip=NONE` when it finds no
Trio64-family chip.

### Optional: profile it after several power-ons

You need this only if your card has a fault that changes from one power-on to the next: the picture
is fine one day and shows sparkles, streaks or wrong colours the next, or the PC hangs on some starts
and not on others, with nothing changed in between.

What can cause it: at power-on the S3 chip reads a few settings from pins on the board, the
"strapping pins": among them the memory timing, the bus type and the monitor type. The board maker
ties each pin high or low with a resistor. On some boards some of these pins are left unconnected,
so they read differently on each power-on. The one that matters is the memory timing (register
CR68): if it comes up shorter than the memory needs, the memory gives errors. This is a fault of the
board, but not an unusual one. Three of our seven test boards have floating pins, and on one of
them, the ECS VI-941B, it is the memory timing that moves; on the other two (the ExpertColor
DSP-3364P and the ECS VI-940) only pins a PCI card does not use move. And 4 of the 17 Trio64 BIOSes
we know of write a fixed memory timing at start-up whatever the pins say. Our ROM leaves the timing as the pins set it, so a board with
floating pins needs a build of its own. A profile records these pins, and several profiles from
separate power-ons show whether they move.

1. Power the PC off, wait a few seconds, and power it on again. A reset or Ctrl+Alt+Del is not
   enough: the pins are read only when the power comes on.
2. Run PROFILER into a new file each time: `PROFILER > STB765B.TXT`, then `STB765C.TXT`, and so on.
   You can press Enter at both questions; the first file already has the answers.
3. Repeat until you have five files, the first one included, and attach them all to the same issue.

### Optional: how fast your card's memory goes (with our ROM)

If you run our ROM on your card (the second way to test, above), `S3_MCLK /T` measures how fast the
card's video memory can run. It helps us choose the memory clock for your board:

```
S3_MCLK /T > MCLKT.LOG
```

It asks once whether to go on: press Y. The screen stays blank while it runs, which can take a
while; Esc stops it. It raises the memory clock step by step, tests the memory at each step, and
puts the clock back when it ends. At a high step the PC may hang: then power it off and on. Nothing
is stored on the card; the next power-on loads the normal clock. Attach `MCLKT.LOG` with your
results. Run it with our ROM only, not with the card's own BIOS: [AGENTS.md](AGENTS.md) allows only
PROFILER's profile from a card's own BIOS.

### Send it to us

Open an [issue](https://github.com/reinvga/vga/issues/new) titled `Board profile: <card name>` and
attach the text files. A photo of the card, with the memory chips' markings readable, helps us check
the DRAM part. Also say whether the card works normally with its own BIOS (any picture faults, in
which modes). The profile itself records which ROM ran (`bios=ours` or `bios=vendor`).
A RUNTESTS.BAT results archive already holds a profile of the run, `PROFILE.TXT`.

### What PROFILER reads, and what it doesn't

PROFILER only reads. It changes nothing on the card, it sets no video mode, and it sends nothing
anywhere: you decide what to attach. A profile holds:

- the card name and DRAM part number you typed;
- the chip and its PCI IDs;
- the chip's strapping registers (CR36, CR37, CR68);
- the amount and type of video memory;
- the memory clock the BIOS set;
- whether the video ROM is ours (`bios=`). It contains nothing of any other ROM: no text from it
  and no checksum.

Every line is `key=value`, in a format a program can read. [tools.md](tools.md), "PROFILER", lists
every key.

How we use profiles made with a card's own BIOS is set out in [AGENTS.md](AGENTS.md): we take the
facts about the board from them, never anything of the vendor BIOS itself. This keeps our ROM a
clean-room work ([cleanroom-process.md](cleanroom-process.md)).

## Contributing code

Code and documentation come as a pull request against main. The ROM is a clean-room work
([cleanroom-process.md](cleanroom-process.md)), so a contribution must meet the same rules on
sources as the rest of the project. The full rules are in [AGENTS.md](AGENTS.md) and, for the ROM
source, [src/rom/CLAUDE.md](src/rom/CLAUDE.md); this is the short form.

### Who may write ROM code

ROM code may come only from someone who has never read dirty material. The project holds itself to
the same rule: everyone, person or agent session, who has read it is on the dirty side and does not
write the ROM ([cleanroom-process.md](cleanroom-process.md), "The two sides"). Dirty material is:

- a vendor video BIOS of any S3 Trio-family card: its code as a disassembly or a hex dump, its
  tables or its strings, also a ROM image looked at in an editor or a debugger;
- riplin's annotated disassembly of the Phoenix Trio64 BIOS, and any other disassembly or source
  of a vendor video BIOS;
- the dirty side's repository (public under another account from 27 October to 20 November 2026)
  and its notes on what the vendor BIOSes do;
- the source code of the BIOS implementations of group A: SeaVGABIOS, the Bochs VGABios and the
  INT 10h code of DOSBox-X and DOSBox Staging;
- S3's driver source code from a Windows development kit;
- register dumps, logs, traces or measurements taken on a card running its own BIOS, other than a
  PROFILER profile.

Running a card with its own BIOS, as a user or to make a PROFILER profile, does not make you dirty;
reading what that BIOS is made of does. If you have read any of the above, you can still help: test
cards, send profiles and results, report bugs and write documentation. Say in your pull request
that you have read none of it; a ROM change without that statement is not merged. If you are not
sure whether something you read counts, ask in an issue before you write code.

ROM code from a clean author must also meet three conditions:

- it follows the provenance rules: every choice has a source to point to ("A source to point to",
  below);
- it rests on the allowed sources only ("Allowed sources", below);
- it is general: it implements what the standards, the data books and the fact base describe, and
  is not tied to how a vendor ROM behaves. Where the code needs to know what a card's own BIOS does,
  that comes from the dirty side as rule text in the fact base, never from your own look at a
  vendor ROM.

### Allowed sources

Use only:

- the fact base, [fact-base/](fact-base/): the rules of the specification (spec A to E, the chip
  rules, the generic VGA BIOS rules), by rule ID;
- the public standards and the data books ([standards/](standards/), [datasheets/](datasheets/)),
  in the order of [readings.md](fact-base/common/cleanroom/readings.md): the S3 data books, PCI,
  VBE, VESA DMT, the IBM reference, VGATEST, Ralf Brown's list, Ferraro, VGADOC and the DRAM data
  sheets;
- the S3 hardware models of 86Box, DOSBox-X and DOSBox Staging, for chip behaviour only;
- what our ROM does when run, on a real card or in an emulator;
- third-party test programs run as black boxes, judged by what they show; their documentation may
  be read.

Never use:

- anything from a vendor video BIOS: its code, a disassembly, tables, strings, labels, the order of
  its routines or its comments;
- data read from a card running its own BIOS (register dumps, logs, traces, measurements), apart
  from a PROFILER profile ([AGENTS.md](AGENTS.md));
- the source code of other VGA BIOSes (SeaVGABIOS, the Bochs VGABios, the INT 10h code of DOSBox-X
  and DOSBox Staging), or of the third-party test programs;
- an emulator's answer as the expected value of a test;
- font data from anywhere but Gil's font collection at its public origin ([bios.md](bios.md), "Fonts").

### A source to point to

Every choice in the code must have a source to point to. Every value, register sequence and comment
that says why the code does something cites one:

- first the fact-base rule, by its ID (`T64-REG-2`, `MODE-131`, `VBE-85`), checked to exist;
- then, where it helps the reader check it, the public source by section, table or register
  (`T32/64 11.1`, `PCI 2.3 6.3.1.2`, `VBE12 n`, `Ferraro 11.13.7`);
- or `project choice` with the reason, or the owner decision or question (`Q-yyyy-mm-dd-n`) where no
  source settles it.

Cite; don't copy paragraphs, tables or register descriptions. A test's expected values come from an
independent reference (the IBM tables of VGATEST, VBE, VESA DMT, the data book or a formula), never
from the ROM under test ([src/tools/CLAUDE.md](src/tools/CLAUDE.md)). Code with no source to point
to can not be merged. If the fact base does not cover what you need, open an issue: the question goes to
the dirty side as a return question ([return/dirty-side-questions.md](return/dirty-side-questions.md)),
and the answer comes back as rule text.

### Checks

Run `make`, `make typecheck` and, for a ROM change, `make check` before you push. New behaviour in
the ROM comes with a test ([AGENTS.md](AGENTS.md), "Verifying a change").
