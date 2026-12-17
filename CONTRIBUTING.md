# Contributing

Thank you for helping reinVGA. [README.md](README.md) says what the project is, and
[getting-started.md](getting-started.md) is the path from a first look to a tested card.

You can help in three ways:

- **Profile your card with PROFILER** (below). You don't need our ROM, an EEPROM programmer or any
  changes to your card: PROFILER runs with the card's own BIOS. It's the easiest way to help, and every
  board we hear about helps.
- **Test our ROM on your card**: put our ROM on a spare EEPROM, run RUNTESTS.BAT and open an issue
  with the results archive ([getting-started.md](getting-started.md), and "Your first test run" in
  [tools.md](tools.md)).
- **Change the code or the documentation**: read [AGENTS.md](AGENTS.md) first. Its rules apply to
  everyone, human or AI agent, and include the clean-room rules this project depends on.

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
4. If you can, power the PC off and on and run it again two more times, into new files
   (`STB765B.TXT`, `STB765C.TXT`). On some boards the strapping pins are left floating and read
   differently from one power-on to the next. Only a cold start (power off, then on) shows this; a
   reset or Ctrl+Alt+Del does not.

PROFILER finishes in a second. It exits with code 1 and writes `chip=NONE` when it finds no
Trio64-family chip.

### Send it to us

Open an [issue](https://github.com/reinvga/vga/issues/new) titled `Board profile: <card name>` and
attach the text files. A photo of the card, with the memory chips' markings readable, helps us check
the DRAM part. Also say whether the card works normally with its own BIOS (any picture faults, in
which modes), and which ROM it ran: its own, or ours and which version.

### What PROFILER reads, and what it doesn't

PROFILER only reads. It changes nothing on the card, it sets no video mode, and it sends nothing
anywhere: you decide what to attach. A profile holds:

- the card name and DRAM part number you typed;
- the chip and its PCI IDs;
- the chip's strapping registers (CR36, CR37, CR68);
- the amount and type of video memory;
- the memory clock the BIOS set;
- whether the video ROM is ours. It contains nothing of any other ROM: no text from it and no
  checksum.

Every line is `key=value`, in a format a program can read. [tools.md](tools.md), "PROFILER", lists
every key.

How we use profiles made with a card's own BIOS is set out in [AGENTS.md](AGENTS.md): we take the
facts about the board from them, never anything of the vendor BIOS itself. This keeps our ROM a
clean-room work ([cleanroom-process.md](cleanroom-process.md)).
