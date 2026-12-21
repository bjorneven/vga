# Getting started

The path from first look to an upgraded video card. [README.md](README.md) says what the project is.

1. (Optional) Read [features.md](features.md) to see what the ROM and the tools do.
2. (Optional) Try the ROM in 86Box ("Try it in an emulator first", below).
3. Get the ROM and the tools: download the prebuilt zips from
   [Releases](https://github.com/reinvga/vga/releases) (`rom-<version>_m<memory MHz>.zip` and
   `tools-<version>.zip`), or build them with `make` ([bios.md](bios.md), [tools.md](tools.md)).
4. Keep a copy of your card's original ROM, burn our ROM to an EEPROM and put it on your card
   ([docs/flashing.md](docs/flashing.md); "Going back to the card's own BIOS" there restores the
   original).
5. Run RUNTESTS.BAT "card name" on your DOS machine to test the rom ("Your first test run" in
   [tools.md](tools.md)).

To help without flashing anything, profile your card with PROFILER and send us the file
([CONTRIBUTING.md](CONTRIBUTING.md)).

## What you need

- One of the supported graphics card chips from [features.md](features.md)
- For the tools on a real card: a DOS machine with a 386 or later (realstically a 486 with PCI)
- For a real card: an EEPROM programmer for parallel ROM chips like the card's own, and a spare 64 KB
  (512 Kbit) EEPROM or EPROM, so the card's own chip is kept as it is
  ([docs/flashing.md](docs/flashing.md)).
- To build from source: NASM 3.02, Python 3.14 or later, `zip` for the tools archive, and network
  access to GitHub for the first build (the fonts, [bios.md](bios.md)). Those files can also be downloaded up-front and transferred.

## Get NASM 3.02

The ROM and the tools build with NASM 3.02 and no other version: the build checks it and stops with
`NASM 3.02 needed` otherwise. Most systems' packages have another version. First get the source of
this project:

```
git clone https://github.com/reinvga/vga.git
cd vga
```

**Windows and macOS:** NASM's own build of 3.02.

1. Download the zip for your system from nasm.us into the `vga` folder:
   - Windows: [`nasm-3.02-win64.zip`](https://www.nasm.us/pub/nasm/releasebuilds/3.02/win64/nasm-3.02-win64.zip)
   - macOS: [`nasm-3.02-macosx.zip`](https://www.nasm.us/pub/nasm/releasebuilds/3.02/macosx/nasm-3.02-macosx.zip)
2. Unzip it there. It unpacks to a folder `nasm-3.02` with the binary in it:

   ```
   unzip nasm-3.02-win64.zip       (Windows: nasm-3.02/nasm.exe)
   unzip nasm-3.02-macosx.zip      (macOS:   nasm-3.02/nasm)
   ```

3. Point the build to that binary with `NASM=` on every `make` command:

   ```
   make profile-rom PROFILE=MYCARD.TXT NASM=nasm-3.02/nasm.exe     (Windows)
   make profile-rom PROFILE=MYCARD.TXT NASM=nasm-3.02/nasm         (macOS)
   ```

   `nasm-3.02/nasm -v` (`nasm-3.02/nasm.exe -v` on Windows) must print `NASM version 3.02`. If macOS
   refuses to run a downloaded program, `xattr -d com.apple.quarantine nasm-3.02/nasm` allows it.

**Linux on x86-64:** use the NASM 3.02 the project builds with, a prebuilt
`nasm-3.02-linux-x86_64.tgz`. It is in the [`ci_files` release](https://github.com/reinvga/vga/releases/tag/ci_files) of this
repository, with its SHA-256 in `nasm-3.02-linux-x86_64_SHA256.txt`.

1. Download the tarball and its checksum into the `vga` folder, and check it:

   ```
   curl -LO https://github.com/reinvga/vga/releases/download/ci_files/nasm-3.02-linux-x86_64.tgz
   curl -LO https://github.com/reinvga/vga/releases/download/ci_files/nasm-3.02-linux-x86_64_SHA256.txt
   sha256sum -c nasm-3.02-linux-x86_64_SHA256.txt
   ```

   `sha256sum` must print `nasm-3.02-linux-x86_64.tgz: OK`. With the GitHub CLI,
   `gh release download ci_files -R reinvga/vga -p 'nasm-3.02-linux-x86_64*'` downloads both.

2. Leave the tarball where it is. The first `make` checks its SHA-256 again, unpacks it to
   `nasm/nasm-3.02/nasm` and uses it from then on; `make clean` keeps both. `NASM=` is then optional:
   `NASM=nasm/nasm-3.02/nasm` names the same file. To check it, `nasm/nasm-3.02/nasm -v` after the
   first build prints `NASM version 3.02`.


## Which ROM image

The release has three images for each chip: `86c764_m50.vbi`, `_m55` and `_m60` for the Trio64
(86C764) cards, `86c765_m50.vbi`, `_m55` and `_m60` for the Trio64V+ (86C765) cards. Pick the chip on
your card, then the memory clock: _m50 (50.11 MHz) for a card with 1 MB, _m55 (54.89 MHz) for a 2 MB
card that needs the bandwidth, such as for video playback at 1024x768 with 64K colours, _m60 (59.96
MHz) only for a card whose memory takes it (its data sheet; "Memory clock" in [bios.md](bios.md)).
In an emulator any one does.

The PROFILER tells you what memory clock your card uses. It's safe to round down, e.g. 56.3 to 55. 
See instructions in ([CONTRIBUTING.md](CONTRIBUTING.md)). 
If none of the premade rom builds fit your card, build one for it ("A ROM for your card", below).
Building the rom yourself means you can choose the best memory clock setting for your card.


### Uncommon: Trio64v+ hardware locked to Trio64v-mode
A Trio64V+ can be configured in hardware to run as a Trio64 (strapped on the board (CR6F bit 0)). Such a card needs our
Trio64 image, `86c764_m50.vbi` or `86c764_m55.vbi`. This case does not appear to be common. If your card calls itself a Trio64
at boot but the chip on the board is labeled Trio64V+ (86C765), you likely need to use our 
Trio64 image. Check this with the card's original BIOS.

## A ROM for your card

`make profile-rom` builds a ROM for one card from its PROFILER profile: the right chip, the memory
clock you choose and, if your board needs it, a fixed DRAM timing. You need the build tools ("What
you need", above) and the profile:

1. On the card, run PROFILER and keep its output: `PROFILER > MYCARD.TXT` (CONTRIBUTING.md,
   "Profile your card with PROFILER"). With our ROM on the card the profile has the memory clock
   our ROM ran (`bios=ours`); with the card's own BIOS you must give the clock yourself
   (`build.mclk=` in the file, or `MCLK=`; "Find the highest memory clock", below).
2. Copy the file to the build machine and run:

   ```
   make profile-rom PROFILE=MYCARD.TXT [MCLK=<MHz>] [OVERCLOCK=1] [HARDCODE_CR68=1 | CR68_TIMING=<N>] [SRA7=off]
   ```

   The ROM is `build/profile/rom/mycard.vbi`. Burn it as any other image
   ([docs/flashing.md](docs/flashing.md)); the sign-on shows the memory clock and the DRAM timing.

| Option | Meaning |
| --- | --- |
| `PROFILE=` | the PROFILER profile (required) |
| `MCLK=` | the memory clock in MHz, 50 to 60 but not 55 to 57; the nearest clock the chip can make is taken (`MCLK=54.9` gives 54.89 MHz, `MCLK=60` 59.96 MHz). Without it, the profile's `build.mclk=`, else the clock in the profile |
| `OVERCLOCK=1` | allow a clock above 60 MHz, up to 70: beyond the data book, at your own risk (the same as `build.overclock=1` in the file) |
| `NASM=` | the NASM 3.02 binary, if it is not `nasm/nasm-3.02/nasm` in the checkout ([bios.md](bios.md), "Requirements") |
| `HARDCODE_CR68=1` | the workaround for floating DRAM timing straps ("Workaround for a rare hardware issue", below): POST sets the longest RAS precharge and RAS low time (CR68 bits 3-2 = 00b). Off by default; `build.s3.trio64.hardcode_cr68=1` in the profile does the same |
| `CR68_TIMING=<N>` | the DRAM timing for a card whose straps give a timing its memory does not meet at the memory clock: POST writes CR68 bits 3-0 = N, a hex digit 0 to F (RAS precharge, RAS low time, CAS/OE stretch; the Trio64 data book's CR68 and table 5-2), chosen from the memory's data sheet at that clock. Off by default; `build.s3.trio64.cr68_timing=<N>` in the profile does the same; not together with `HARDCODE_CR68=1` ([bios.md](bios.md), "How to build") |
| `SRA7=off` | turns off the 2-MCLK CPU writes (SRA bit 7), a performance boost the ROM turns on at every memory clock. Turn it off if you see graphical glitches and the memory clock is above 55 MHz ("The 2-MCLK writes", below). `build.s3.trio64.sra7=off` in the profile does the same |

**The memory clock.** A higher clock gives the display more memory bandwidth (fewer streaks in video
playback at high resolutions), but your memory has to take it: its data sheet and `S3_MCLK /T` on
the card ([tools.md](tools.md), "S3_MCLK") tell you how far it goes. 50.11 MHz is the safe default.

**The 2-MCLK writes.** The ROM sets SRA bit 7 at every boot: the CPU writes to video memory in 2
memory clocks instead of 3, a performance boost (16- and 32-bit writes about a third faster in the
standard VGA modes). The data book promises it below 57 MHz; the project's rules ask for it above that too, and our
test cards ran clean with it (on the ECS VI-941B at 59.96 MHz it cured pixel errors under Windows, and
the DSP-3364P passed an hour of WRSOAK at 69.80 MHz). If your card shows graphical glitches, such
as single pixels of a wrong colour or trails left behind windows, and its memory clock is above 55 MHz,
turn it off: add a line to the profile before `end=1`,

```
build.s3.trio64.sra7=off
```

and build again (`SRA7=off` on the command line does the same for one build). If the glitches stay,
the bit is not the cause: turn it back on and lower the memory clock instead.

### Find the highest memory clock

S3_MCLK, in the tools zip, tests the card's whole video memory at one clock after another and tells
you the highest that passed. It runs with any ROM on the card, ours or the card's own, and changes
nothing permanent: the next boot loads the ROM's clock again.

1. Boot plain DOS (no Windows, no memory manager that maps the video memory) and run:

   ```
   S3_MCLK /T /A 1 > MCLKT.LOG
   ```

   `/T` steps from 50.11 MHz upward in 0.5 MHz steps (`/P` for steps of about 0.1 MHz) and tests the
   memory at each. `/A 1` tests with the 2-MCLK CPU writes our ROM sets at every clock, so the result
   holds for the ROM you will build. The screen stays blank while it runs; Esc stops it. If you are
   going to build with the CR68 workaround (below), run it on a ROM built that way, since the DRAM timing
   changes how fast the memory can go.
2. Read the end of `MCLKT.LOG`. Use the `Recommended max` line, not `Highest`: it is at least 1 %
   below the highest step that passed, as a margin. Say the run ends with:

   ```
   Highest 63.011 MHz
   Recommended max 62.300 MHz
   ```

   So 62.3 MHz is the clock to build.
3. Put that clock in your profile. Open `MYCARD.TXT` in a text editor and add two lines before
   `end=1`:

   ```
   build.mclk=62.3
   build.overclock=1
   ```

   `build.mclk` is the clock in MHz the ROM loads at every boot; leave `mclk.khz` as PROFILER wrote
   it. `build.overclock=1` is needed because 62.3 MHz is above the data book's 60 MHz; below 60 MHz
   leave it out. A clock from 55 to 57 MHz is refused (the chip needs settings there that our ROM
   does not use); take one just below 55 instead. The build goes up to 70 MHz.
4. Build the ROM again from a clean tree, with your NASM 3.02 ("Get NASM 3.02", above):

   ```
   make clean
   make profile-rom PROFILE=MYCARD.TXT NASM=nasm/nasm-3.02/nasm
   ```

   `make clean` empties `build/` but keeps the NASM tarball and `nasm/`, so the same `NASM=` works
   after it. On Windows use `NASM=nasm-3.02/nasm.exe`, on macOS `NASM=nasm-3.02/nasm` ("Get NASM
   3.02", above).

   The build prints the clock it took, the nearest the chip can make:
   `build.py: MCLK 62.28 MHz (asked 62.3), ...`. The sign-on shows it at every boot (`at 62.3MHz`,
   to one decimal).
5. Burn the ROM, boot, and run RUNTESTS.BAT ([tools.md](tools.md), "Your first test run"). If
   anything fails or the picture shows errors, go back a step or two (for example `build.mclk=61.5`)
   and build again.

### Workaround for a rare hardware issue

A few cards have a hardware fault: strapping pins on the board that should be tied high or low are
left floating. The chip reads them at power-on into CR68, and bits 3-2 of it set the DRAM timing (the
RAS precharge and RAS low time). On such a card the timing changes from one power-on to the next,
and in some boots it is shorter than the memory needs. Of our test cards the ECS VI-941B does this:
its CR68 timing reads Dh, 4h, 2h or 0h from boot to boot. Our ROM normally leaves CR68 as the board
straps it, so it cannot fix this by itself; a ROM built for the card can.

**Is your card one of them?** The sign-on shows the timing at every boot, as `RAS p+l`: for example
`RAS 3.5+4.5` or `RAS 2.5+3.5`. Power the machine off and on a few times (a real power-off, not a
reset) and watch that part of the sign-on, or run PROFILER after each power-on into a new file
(CONTRIBUTING.md, "Optional: profile it after several power-ons") and compare the `s3.trio64.cr68` lines (`cr68` in a profile
from a PROFILER built before 18 December 2026). If
`RAS` changes, or bits 3-2 of that value differ between the files, the pins float. Random memory errors
or picture faults that come and go between boots are what it looks like in use.

**The workaround.** Add one line to the card's profile, before `end=1`:

```
build.s3.trio64.hardcode_cr68=1
```

and build the ROM again (`make profile-rom PROFILE=MYCARD.TXT`; `HARDCODE_CR68=1` on the command
line does the same for one build). That ROM writes CR68 bits 3-2 = 00b at every boot, before the
memory is used: the longest RAS precharge and RAS low time the data book gives. The sign-on then
shows `RAS 3.5+4.5` on every boot.

It is safe on any card: the memory can only get more time than the straps give, never less. It costs
a little memory bandwidth. Only bits 3-2 are written; the other strapped bits, and CR37, stay as the
board sets them. Leave it out on a card whose timing holds from boot to boot: there the straps are
the board maker's choice.

**Example: the STB Powergraph 64** (Trio64V+, 1 MB 1-cycle EDO). Its straps hold, and with 1 MB it
stays at the default clock (`build.mclk=50.11` in its profile), so the profile alone is enough:

```
make profile-rom PROFILE=bench/boards/stb.prf
```

This builds `build/profile/rom/stb.vbi`, the Trio64V+ image at 50.11 MHz with no CR68 write; the
sign-on shows `1MB 1-cycle EDO at 50.1MHz`.

**Example: the ECS VI-941B** (Trio64, 2 MB fast page). Its CR68 timing straps float (they read Dh,
4h, 2h or 0h from boot to boot), so its profile has `build.s3.trio64.hardcode_cr68=1`. It also needs more than
50.11 MHz for video at 1024x768 with 64K colours: it streaked at 50.11 MHz and played clean at 54.89
MHz. Its profile holds `build.mclk=59.96`, the clock we chose for it (issue #422):

```
make profile-rom PROFILE=bench/boards/vi941b.prf
```

This builds `build/profile/rom/vi941b.vbi`, the Trio64 image at 59.96 MHz that writes CR68 bits 3-2 =
00b at every boot; the sign-on shows `at 60.0MHz, RAS 3.5+4.5` whatever the straps say. `MCLK=54.9`
on the same line builds it at 54.89 MHz instead.

Both profiles are in [bench/boards/](bench/boards/), the profiles of our test cards. `make bench-roms`
builds a ROM for each of them into `build/bench/rom/`, each at the clock in its profile.

## Try it in an emulator 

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
