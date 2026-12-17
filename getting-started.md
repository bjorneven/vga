# Getting started

The path from first look to a tested card. [README.md](README.md) says what the project is.

1. Read [features.md](features.md) to see what the ROM and the tools do.
2. Try the ROM in 86Box, with no risk to a card ("Try it in an emulator first", below).
3. Get the ROM and the tools: download the prebuilt zips from
   [Releases](https://github.com/reinvga/vga/releases) (`rom-<version>.zip` and
   `tools-<version>.zip`), or build them with `make` ([bios.md](bios.md), [tools.md](tools.md)).
4. Burn the ROM to an EEPROM and put it on your card ([docs/flashing.md](docs/flashing.md)).
5. Run RUNTESTS.BAT on your DOS machine and read the logs ("Your first test run" in
   [tools.md](tools.md)).

To help without flashing anything, profile your card with PROFILER and send us the file
([CONTRIBUTING.md](CONTRIBUTING.md)).

## What you need

- One of the supported cards ([features.md](features.md), "Chips"; the test cards are the ECS VI-940 and VI-941B, the
  ExpertColor DSP-3364P, the STB Powergraph 64 and the Hercules Terminator 64), or just 86Box.
- For the tools on a real card: a DOS machine with a 386 or later, and a floppy, USB stick or CF
  card to carry the tools zip to it.
- For a real card: an EEPROM programmer for parallel ROM chips like the card's own, and a spare 64 KB
  (512 Kbit) EEPROM or EPROM, so the card's own chip is kept as it is
  ([docs/flashing.md](docs/flashing.md)).
- To build from source: NASM 3.02, Python 3.12 or later, `zip` for the tools archive, and network
  access to GitHub for the first build (the fonts, [bios.md](bios.md)).

## Which ROM image

The release has three images for each chip: `86c764_m50.vbi`, `_m55` and `_m60` for the Trio64
(86C764) cards, `86c765_m50.vbi`, `_m55` and `_m60` for the Trio64V+ (86C765) cards. Pick the chip on
your card, then the memory clock: _m50 (50.11 MHz) for a card with 1 MB, _m55 (54.89 MHz) for a 2 MB
card that needs the bandwidth, such as for video playback at 1024x768 with 64K colours, _m60 (59.96
MHz) only for a card whose memory takes it (its data sheet; "Memory clock" in [bios.md](bios.md)).
In an emulator any one does.

A Trio64V+ can be strapped on the board (CR6F bit 0) to run as a Trio64. Such a card needs our
Trio64 image, `86c764_m50.vbi` or `86c764_m55.vbi`. This does not appear to be common. If your card calls itself a Trio64
at boot but the chip on the board is labeled Trio64V+ (86C765), this may be your card: use the
Trio64 image. Check this with the card's original BIOS.

## Try it in an emulator first

86Box runs the ROM with no risk to a card. A released 86Box
([86Box documentation](https://86box.readthedocs.io/)) is enough: nothing has to be built. Our ROM
takes the place of the Phoenix BIOS that 86Box has for its S3 Trio64 and S3 Trio64V+ PCI cards.

1. Set up 86Box's ROM set ([86Box/roms](https://github.com/86Box/roms)) next to the binary, as
   for any 86Box install.
2. Copy the images from the latest release of reinVGA, `rom-<version>.zip`, over the two Phoenix BIOS
   files of the ROM set, keeping their names: `86c764_m55.vbi` over `roms/video/s3/86c764x1.bin` (Trio64)
   and `86c765_m55.vbi` over `roms/video/s3/octekmirage64.VBI` (Trio64V+). Keep a copy of the two original files if you want the
   Phoenix BIOS back.
3. Make a PCI machine. Under Display, pick the "S3 Trio64V+ PCI" card (or the "S3 Trio64 PCI" card)
   and, in its settings, the BIOS "Phoenix", the default.
4. Start it. The ROM's sign-on shows for about 4 seconds: the chip and the version
   (`S3 86C765 Video BIOS. Version 0.9.19`), then the chip's revision, the memory size and
   type, the memory clock and the DRAM timing. The system BIOS then goes on in 80x25 text (mode 03h). If the Phoenix sign-on shows
   instead, the file was not replaced.

86Box models the chip, but not every detail of it: a few VALIDATE and S3TESTS results differ in
86Box from the real cards, and the cause is the model, not the ROM. The real cards decide.
