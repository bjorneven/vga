# Flashing the ROM to a card

How to put the reinVGA ROM on a real card: burn the image to a spare ROM chip with an EEPROM
programmer and fit that chip in place of the card's own. Try the ROM in 86Box first ("Try it in an
emulator first" in [getting-started.md](../getting-started.md)); a real card is the step after.

## The image

- The file is `86c764_m50.vbi`, `_m55` or `_m60` for a Trio64 card (86C764-P, 86C764X) and
  `86c765_m50.vbi`, `_m55` or `_m60` for a Trio64V+ card (86C765): _m50 loads a 50.11 MHz memory
  clock, for 1 MB cards, _m55 54.89 MHz, for 2 MB cards that need the bandwidth, _m60 59.96 MHz, for
  memory that takes it ("Which ROM image" in
  [getting-started.md](../getting-started.md)). They are in `rom-<version>.zip` from [Releases](https://github.com/reinvga/vga/releases), or
  in `build/video/rein/` after `make` ([bios.md](../bios.md)).
- It is a raw binary of 65536 bytes (64 KB), with no header: load it into the programmer as a
  plain binary file at address 0, the whole chip.
- It holds the 32 KB ROM twice, at 0000h and 8000h, because a board may map either half of a 64 KB
  chip ("Image" in [bios.md](../bios.md)). Either file runs on every supported card, but only
  the 86c765 images read the monitor's EDID (VBE/DDC) on a Trio64V+.
- A card with a 32 KB chip takes a 32 KB image: build it with `make PAD=32` (`make clean` first,
  [bios.md](../bios.md)).

## The chip

The cards carry a 64 KB (512 Kbit) parallel ROM, an EPROM or an EEPROM ("Image" in
[bios.md](../bios.md)), on cards of this age often a 28-pin DIP in a socket. Read the marking on
your card's chip and get a spare of the same size and pinout. The common example is the 27C512
type: a UV-erasable EPROM (with a window), the one-time programmable kind, or an electrically
erasable part that is pin compatible with it. We use the Winbond W27C512-70 (64 KB, 70 ns,
electrically erasable, so it can be burnt again without a UV eraser). If your card's chip is of
another type, its marking decides.

If the chip is soldered to the board, not in a socket, fitting a socket is a soldering job outside
this guide.

## The programmer

Use a universal programmer that supports parallel 28-pin EPROMs and EEPROMs and lists your part, for
example the XGecu TL866II Plus or the T48. On Linux the open-source
[minipro](https://gitlab.com/DavidGriffith/minipro) drives these; its README covers the use and
the list of supported parts. A CH341A programmer does not fit: it is made for serial (SPI and I2C)
flash chips, not for these parallel parts.

The steps, in the programmer's software or with minipro:

1. Pick the exact part on the chip's marking.
2. Blank check the spare chip. A UV EPROM that is not blank must be erased under UV light first; an
   EEPROM is erased by the programmer.
3. Load the image for your card (`86c764_m50.vbi`, `_m55` or `_m60`, or `86c765_m50.vbi`, `_m55`
   or `_m60`) as a binary file and program it.
4. Verify: read the chip back and compare it with the file. Most programmers do this after
   programming; do not skip it.

## Safety

- **Keep the original.** Before anything else, read the card's own chip in the programmer and save
  the dump; read it twice and compare the two files. Keep the original chip itself, labelled, and
  burn our ROM only to the spare. Putting the original back undoes everything.
- **Power off.** Switch the PC off and unplug it before you take the card out or put it in, and
  never take a chip out of, or put one into, a card or a programmer that has power.
- **Handle with care.** Ground yourself before touching the card or the chip. Lift the chip out with
  an IC extractor or a small flat screwdriver, working from both ends a little at a time, so no pin
  bends. Fit the new chip the same way round as the old one: the notch or dot on the chip at the
  same end as the notch in the socket.
- **Verify the write** (step 4 above) before the chip goes into the card.
- **Use a safe monitor.** The test tools set modes up to a 91 kHz line frequency; use an LCD or a
  multisync CRT, never an old fixed-frequency CRT ("Monitor warning" in [tools.md](../tools.md)).

## After flashing

Switch the PC on. The ROM's sign-on shows for about 2 seconds: the chip and the version
(`S3 86C765 Video BIOS. Version 0.9.19`), then the chip's revision, the memory size
and type, the memory clock and the DRAM timing. Then run the tests ("Your first test run" in [tools.md](../tools.md)).

If the screen stays black, switch off and go back to the card's own BIOS (below). Report what you
saw, with the card's name and chip, as an issue on [reinvga/vga](https://github.com/reinvga/vga/issues).

## Going back to the card's own BIOS

Keep a copy of your card's original ROM: the dump from "Keep the original" above, and the original
chip itself if you burnt our ROM to a spare. With it you can always go back, whatever our ROM does:

- **Our ROM is on a spare chip** (as this guide recommends): switch off, take our chip out and put
  the original chip back.
- **Our ROM is on the card's own chip**: take the chip out and restore the original ROM by flashing
  the saved dump back to the EEPROM, as in "The programmer" above: erase it (a UV EPROM under UV
  light), program the dump, and verify the chip against the dump. Then fit it again.

The card does not have to work for either: the chip is programmed in the programmer, not in the
card, so a black screen with our ROM is no obstacle. Keep the dump somewhere other than the PC the
card sits in. The project cannot send you a copy of a vendor BIOS (the clean-room rules keep vendor
ROMs out of it, [cleanroom-process.md](../cleanroom-process.md)), so your own dump or chip is the
only way back.
