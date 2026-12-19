<p align="center"><img src="reinvga-banner.svg" alt="reinVGA, the open source PCI VGA BIOS" width="100%"></p>

> ## New here? Start with [Getting started](getting-started.md)
>
> Try the ROM in 86Box, get the ROM and the tools, flash a card and run the tests:
> **[getting-started.md](getting-started.md)**.
>
> Have an S3 Trio64-family card? Profile it with PROFILER, no flashing needed:
> **[CONTRIBUTING.md](CONTRIBUTING.md)**.

# What this project does

reinVGA is an open source video BIOS (VGA BIOS) for graphics cards with the S3 Trio64 chips. The
[video BIOS](bios.md) is the small program on the card that starts the card when the PC is switched on and
gives programs the screen modes and text and graphics functions they expect. It is developed and tested on a collection of real hardware, and with extensive use of AI agents. The generated code is designed to be useful and legible to humans. 

We write it from scratch, using only public sources: the chip makers' data books, the VESA and IBM
standards, and other published references. No code from the original video BIOSes is used, nor modern video BIOSes from emulators and such. A
clean-room process keeps the proprietary and public information apart: one side studies the original behaviour and writes a specification, the other side
writes the code from that specification and the public sources alone. The process is described in
[cleanroom-process.md](cleanroom-process.md).

A large part of the work is [documentation](docs.md), automated tests and [test tools](tools.md).

Most of the video BIOS is general CGA, EGA and VGA code and tables: the standard modes, text
output, fonts, palettes and the BIOS data. This part works the same on any VGA chip and can be
reused for other chips. Only the chip setup, the memory clock and the VESA modes are specific to
the S3 Trio64. A possible future feature is support for other chip families, such as the Cirrus
Logic CL-GD543x.

The specification the ROM is written from ([fact-base/](fact-base/): the general rules in `common/`, those of the S3 chips in `s3/`) has 597
rules, each naming its public source. 427 of them (about 70 %) describe a general video BIOS: 344
for the CGA, EGA and VGA functions and tables, 61 for VESA VBE 1.2 and 22 for the PCI option ROM
and its calling conventions. The other 170 (about 30 %) are specific to the S3 chips: the chip
rules, the power-on setup of the chip and the register setup of the VESA modes.

Developers are welcome to take the [clean-room export](https://github.com/reinvga/cleanroom-export) (the specification, the rules, the test
tools and the emulator) and build their own software from it,
including video BIOSes of their own, for these chips or others.

# Our goals:

1. **Public code and documentation for everyone** to use in their own projects. That includes
   people who write emulators and need video ROM code they can read, debug and learn from. Every
   rule names its public source, and the code comments say what each part does and why, with the
   source, so the ROM can be understood and checked.
2. **Great compatibility with DOS games.**
3. **Better speed** than the original Trio64 video BIOSes.


# Why it matters

- Free for anyone to use. The ROM is written from scratch and released under the MIT licence. Emulators, hobbyists and hardware makers can read it, change it and ship it, in free and commercial products alike. The ROM fonts keep their author's own notice (bios.md, "Fonts").
- Tested on real hardware. It runs on real S3 Trio64 and Trio64V+ cards and in 86Box, and has run every one of the 600+ DOS games tried, and Windows 98.
- The VGA documentation of the 1990s, made into code. Finn Thøgersen's VGADOC and the FreeVGA Project described how VGA works. reinVGA turns that public knowledge into a working ROM: each of the 597 rules of its specification names its public source, and the code comments say what each part does and why. People and AI models can learn from it.
- A bridge to FPGA VGA cards. A new VGA card built on an FPGA needs a video BIOS that its maker may ship. About 70 % of the specification is general CGA, EGA and VGA behaviour that works on any VGA chip, and VALIDATE tests a BIOS with only the standard VGA registers, INT 10h and VBE. The ROM, the specification and the tools can serve as a starting point and a test bench for such cards.
- The code is readable for humans. Effort has gone into making it meaningful, helpful and well-structured.


# Supported chips

- 86c764-p, the first Trio64
- 86c764x, the second Trio64
- 86c765, Trio64v+

## Planned

- 86c775, Trio64v2
- 86c767, Trio64uv+
- 86CM65, Aurora64v+
- Virge family
- Cirrus Logic GD5446

# How it is checked

- Emulator: every ROM feature above has a test in [src/emu/](src/emu/). The tests run on a model
  of the Trio64 and, where the result depends on the chip, of the Trio64V+ (`make check`, CI).
- 86Box: the VESA modes, Windows 98 and DOS games, using our 86Box fork's "reinVGA" cards.
- Real cards: RUNTESTS.BAT on the test cards listed in "Chips".

