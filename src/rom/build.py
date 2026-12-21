#!/usr/bin/env python3
"""Build the VBIOS, PCI option ROM from src/rom/vga/rom.asm.

Assembles vga/rom.asm with NASM, pads the code with 00h to a 32 KB image
(ROM-3), patches the expansion ROM checksum (offset 06h) so the sum of all
image bytes is 0 mod 256, optionally overwrites the vendor/device IDs in the
PCI data structure (the source has the Trio64's, 5333h:8811h), and writes the 32 KB image into
every 32 KB block of the part, byte for byte the same (ROM-4: the 64 KB part holds it twice, at
0000h and 8000h). The chip decodes a 64 KB ROM range and a board may map either half of it (the
DSP-3364P maps the upper half, issue #78), so one file serves every board. A system BIOS that
scans the ROM window for 55h AAh may find the second copy and call its init too; the init
knows a repeated call by the INT 10h vector (vga/rom.asm init).
64 KB (--pad 64, the default) or 128 KB (--pad 128, four copies) parts are the usual sockets;
--pad 32 is a 32 KB part, one copy.

--mclk MHz is the memory clock POST loads, 50 to 60 MHz (default 50, both images), never 55 to 57 MHz
(POST-23, MCLK-SKIP); above 60 MHz, up to 70, only with --overclock (POST-22, T64-MEM-7): the PLL setting nearest to it is computed here (mclk_pll, POST-23) and passed to
NASM as MCLK_SR10/MCLK_SR11 (s3-trio64/post/chip.inc post_mclk). The display FIFO M of the VESA modes depends
on the MCLK too, so s3-trio64/vbe/vesaregs.inc is written here for that MCLK (vesaparm.generate) into the
temporary folder NASM runs in: NASM looks for an include in its current folder before the -i ones
(NASM manual 4.6.1), so the build takes that file, not the tree's (the default MCLK's).

--speed m50, m55 or m60 is the MCLK by the name make gives the image (MCLK_SPEEDS): 86c764_m50.vbi
is built with --speed m50 (50.11 MHz), 86c764_m55.vbi with --speed m55 (54.89 MHz), 86c764_m60.vbi
with --speed m60 (59.96 MHz); --speed overrides --mclk.

--chip picks the image by its profile, s3-trio64/<chip>.inc: 764 (86c764_m50.vbi, _m55 and _m60, the
default) or 765 (86c765_m50.vbi, _m55 and _m60), the same source. NASM gets the profile as -DPROFILE and the main file includes it
first; its capabilities (HAS_x) choose the chip's code, so the 765 image adds VBE/DDC through the
Trio64V+ serial port (HAS_DDC, vga/vbe/ddc.inc, issue #136) and the 764 image answers 4F15h as a board
without DDC lines (VBE-84). chips.py reads the profile for this script: the unit of the display
FIFO M for vesaparm.py (HAS_FIFO_M_MCLK). Both profiles have the Trio64's PCI IDs (PCI_VENDOR,
PCI_DEVICE), so both images run on either chip.

A PCI 2.1 POST skips an image whose vendor/device IDs do not match the
card (PCI 2.3 section 6.3.2), so pass the card's real IDs when it is not
a Trio64 (5333h:8811h).

The ROM fonts (Gil's VGA-ROM.F08/F14/F16, fetched and checked by
gilfonts.py, and the ROM8X16.BIN font and ALT9X14.BIN/ALT9X16.BIN alternate
tables it builds)
are read from the --fonts folder, build/fonts by default.

--board FILE builds a board's image from its profile, PROFILER's key=value output (tools.md
"PROFILER"; a bench board's bench/boards/<board>.prf, make bench-roms, or any profile, make
profile-rom PROFILE=FILE): the chip from `chip` (764P and 764X take the 764 image), the MCLK from
`build.mclk` (MHz, a key PROFILER never writes: the builder's own choice, such as S3_MCLK /T's
recommended maximum) or else `mclk.khz`, and `build.overclock=1` for a clock above 60 MHz (POST-22,
T64-MEM-7). --mclk (and --overclock) given as well replace both. A profile taken with the card's own
BIOS (bios= not ours) needs build.mclk or --mclk: its mclk.khz is that BIOS's choice, observed, never
copied into a build (AGENTS.md, the PROFILER exception). --chip or --speed as well as --board is an
error. `build.s3.trio64.mclk_skip=allow` lets a board build load a clock from 55 to 57 MHz, which every other
build refuses (MCLK_SKIP): a project decision for the bench (owner, 17 December 2026), so the ECS
VI-940 runs its own BIOS's 55.48 MHz in our bench tests; the release images never do. POST still
leaves SR15 bit 7 = 0 there, which the data book asks to be set with SRA bit 7 when linear
addressing is used (T64-MEM-4).

--cr68-timing N (a hex nibble, 0 to F), or `build.s3.trio64.cr68_timing=N` in the --board profile, makes
POST write CR68 bits 3-0 (RAS precharge bit 3, RAS low time bit 2, CAS/OE stretch and WE delay bits
1-0; T32/64 CR68, table 5-2) = N by read-modify-write, bits 7-4 as strapped: the per-board build input
of POST-18 (decision CR68-BOARD, the answer to Q-2026-12-17-2; issue #505), for a board whose strapping
gives a timing its memory does not meet at the MCLK POST loads, N chosen within the DRAM's data sheet at
that MCLK. --hardcode-cr68, or `build.s3.trio64.hardcode_cr68=1`, is the shorthand kept from decision
CR68-MAY (issue #435): bits 3-2 = 00b, the longer RAS precharge and RAS low time, bits 1-0 as strapped
(the ECS VI-941B). NASM gets BOARD_CR68_MASK and BOARD_CR68_TIMING (post_linear in
s3-trio64/post/chip.inc). The two inputs together are an error. Without either nothing writes CR68; a
profile's `s3.trio64.cr68` line is the strap as read and never turns it on.

A key of one chip family is named for it, <maker>.<family>.<name> (profile format 3, PROFILER):
`s3.trio64.cr68`, and `build.s3.trio64.` for such a build key. A format 2 profile (`format=2`, or
none) names them without it, `cr68`, `build.hardcode_cr68`, `build.cr68_timing` and `build.mclk_skip`: board() reads
those names as the format 3 ones (PROFILE_V2).

POST sets SRA bit 7 (2-MCLK CPU writes) at every MCLK (SRA7_DEFAULT). --sra7 on|off, or
`build.s3.trio64.sra7=on|off` in the --board profile, sets it on or off in its place: off for a card
that shows graphical glitches above 55 MHz (getting-started.md, "The 2-MCLK writes"), or to measure
the bit on the bench (issue #467); off departs from POST-20. The release images keep the default. --sra7 given as well replaces the profile's key;
--sra7 auto is the default.

Usage: build.py --nasm PATH -o OUT [--chip 764|765] [--vendor 0x8086] [--device 0x1229]
                [--pad 64] [--fonts build/fonts] [--mclk 50] [--symbols FILE]
                [--sra7 on|off] [--hardcode-cr68 | --cr68-timing N]
                [--listing FILE --map FILE]   (for src/emu/codemap.py)
       build.py --nasm PATH -o OUT --board bench/boards/vi941b.prf
       build.py --bump      (the ROM version a.b.c becomes a.b.c+1, see VERSION)
Out: a --pad KB file: the image in each 32 KB block, each copy with a valid checksum. It prints
the free space of the image: the bytes between the code and the mode data (NASM's section map).
"""
from __future__ import annotations
from typing import NamedTuple, NoReturn

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROM = os.path.dirname(os.path.abspath(__file__))             # src/rom: the layer folders below it
SRC = os.path.join(ROM, "vga", "rom.asm")
sys.path.insert(0, ROM)
import chips  # noqa: E402
import vesaparm  # noqa: E402
import vgaparm  # noqa: E402
FONT_FILES = ("VGA-ROM.F08", "VGA-ROM.F14", "ROM8X16.BIN", "ALT9X14.BIN", "ALT9X16.BIN")
IMAGE_SIZE = 32 * 1024
# The ROM version a.b.c: a and b are the owner's to set, c goes up by one in every pull request
# that changes src/rom (build.py --bump, make rom-bump; src/rom/CLAUDE.md). The sign-on shows
# "Version <VERSION>" and "Build reinVGA-<VERSION>-<short SHA of the last src/rom commit>", both
# padded (ABC_FIELD, VERSION_FIELD); VALIDATE (VROMID) and VGALOG read the second.
VERSION = "1.0.8"
# the sign-on's version field, padded with trailing spaces to this many characters, so the banner
# is as long, and POST makes as many INT 10h calls, whatever the version, the SHA and the "+"
# (project choice: a NUL would end the string early and change the count again)
VERSION_FIELD = 24
# the sign-on's a.b.c on its first line, padded the same way: the version field less "-", the 8
# digits of the SHA and its "+"
ABC_FIELD = VERSION_FIELD - 10
PAD_KB = 64
# the MCLK a build may ask for, in MHz: 50 to 60, the data book's maximum on the Trio32, Trio64 and
# Trio64V+ with every memory type (MEM-1, POST-22, decision MCLK-RANGE, 16 December 2026). Above it is
# an overclock: up to 70 MHz (the ExpertColor DSP-3364P's board overclock, T64-MEM-7) only with
# --overclock, never by default (POST-22). Nothing below 50 MHz is a project choice: POST-23 asks for
# no particular clock in the data book range (10 to 60 MHz, MCLK-RANGE). The default of both
# images is 50 MHz, 50.11 MHz (SR10/SR11 = 41h/28h), POST-23's default input on every chip (decision
# MCLK-50, 15 December 2026, the answer to Q-2026-12-13-2), the default of every image before
# 2 December 2026. From then the default was 54.9 MHz, 54.89 MHz (41h/2Ch, owner decision MCLK-55,
# below the 55-57 MHz range in which the data book asks for SR15 bit 7 with SRA bit 7 when linear
# addressing is used, T64-MEM-4, VP-MEM-2). Owner decisions of 13 December 2026, the evidence of
# MCLK-50: at 54.89 MHz the 1 MB STB Powergraph 64 showed thin black lines in windowed video under
# Windows 98 SE at 1024x768x8 (the secondary stream running dry), with every display FIFO M tried, so
# the 765 image went back to 50 MHz (issue #378); the 764 image follows for the same reason (the 1 MB Trio64 cards streaked
# in video playback at 54.89 MHz, issues #254, #284 and #305). Any MCLK of the range stays a build
# option for either image (build.py --mclk). No MCLK from 55 to 57 MHz is ever loaded:
# an input there is refused and mclk_pll never picks an output there (POST-23, decision MCLK-SKIP)
MCLK_DEFAULT = 50.0
MCLK_MIN, MCLK_MAX = 50.0, 60.0
MCLK_OVERCLOCK = 70.0                           # the most with --overclock (T64-MEM-7)
MCLK_SKIP = (55.0, 57.0)
# the three MCLKs make builds each image at, by the speed in the image's name (86c764_m50.vbi,
# 86c764_m55.vbi, 86c764_m60.vbi), "m" and the MHz rounded to the nearest whole number: m50 gives
# 50.11 MHz, the default; m55 gives 54.89 MHz, the highest below MCLK_SKIP, for the 2 MB cards that
# need the bandwidth (owner, 15 December 2026: the VI-941B played video at 1024x768x16 clean only at
# 54.89 MHz); m60 gives 59.96 MHz (SR10/SR11 42h/41h), the highest PLL setting below the data book's
# 60 MHz (MEM-1) (owner, 15 December 2026). make check and CI test the m55 images
MCLK_SPEEDS = {"m50": 50.0, "m55": 54.9, "m60": 59.96}
SRA7_CHOICES = ("auto", "on", "off")                # build.py --sra7, a profile's build.s3.trio64.sra7
# SRA bit 7 POST writes (post_sr; no mode set writes SRA, MODE-150): 2-MCLK CPU writes at every MCLK.
# The data book says the bit "improves performance" below 57 MHz (T32/64 SRA; V+ SRA, T64-MEM-4); at
# 57 MHz and above spec A POST-20 and POST-36c ask for it as well (bit 7 = 1 at every MCLK).
# Project decision SRA7-ALL (owner, 18 December 2026, issue #467): on at every MCLK. Up to then the
# ROM left it 0 from 57 MHz on, and the ECS VI-941B at 59.96 MHz showed cyan and magenta pixel errors
# under Windows 98 SE; SRA bit 7 set by a program after POST cured them (issue #463). The bit passed
# the VRAM test on the VI-940 at 59.96 and 69.8 MHz, and VALIDATE on the DSP-3364P at 70 MHz, where it
# brings 13h and Mode X writes back above its own BIOS (performance.md); s3-trio64/mode/s3regs.inc has
# the measurements below 57 MHz (issue #186)
SRA7_DEFAULT = 0x80
FREF = 14.31818                                 # MHz, the PLL reference (PLL-1)


def die(msg: str) -> NoReturn:
    sys.exit("build.py: " + msg)


def version(sha: str | None) -> str:
    """VERSION-<sha>: the given SHA, else the first 8 digits of the last commit that changed
    src/rom, + when src/rom differs from HEAD; VERSION alone outside a git checkout. Not HEAD:
    a commit outside src/rom then leaves the image as it was, so a ROM built, flashed and tested
    stays the image the newer commit builds (return export RX-15; project choice, issue #34)."""
    if sha is None:
        here = ROM
        try:
            sha = subprocess.run(["git", "log", "-1", "--format=%H", "--", "."], cwd=here,
                                 capture_output=True, text=True, check=True).stdout.strip()[:8]
            if not sha:
                return VERSION
            dirty = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "."], cwd=here)
            if dirty.returncode:
                sha += "+"
        except (OSError, subprocess.CalledProcessError):
            return VERSION
    return "%s-%s" % (VERSION, sha)


def field(text: str) -> str:
    """text padded with trailing spaces to VERSION_FIELD characters (the sign-on's version)."""
    if len(text) > VERSION_FIELD:
        die("version %r is longer than the sign-on's %d characters (VERSION_FIELD)"
            % (text, VERSION_FIELD))
    return text.ljust(VERSION_FIELD)


def abc_field(text: str) -> str:
    """version()'s a.b.c padded with trailing spaces to ABC_FIELD characters (the sign-on's
    "Version")."""
    abc = text.partition("-")[0]
    if len(abc) > ABC_FIELD:
        die("version %r is longer than the sign-on's %d characters (ABC_FIELD)" % (abc, ABC_FIELD))
    return abc.ljust(ABC_FIELD)


def pll_mhz(m: int, n: int, r: int) -> float:
    """The PLL output, 14.31818 MHz x (M + 2) / ((N + 2) x 2^R) (PLL-1)."""
    return FREF * (m + 2) / ((n + 2) << r)


def sra_value(sra7: str | None) -> int:
    """SRA bit 7 of the build: --sra7 (or the profile's build.s3.trio64.sra7) on or off, else SRA7_DEFAULT."""
    return {"on": 0x80, "off": 0x00}.get(sra7 or "auto", SRA7_DEFAULT)


def mclk_pll(mhz: float, top: float = MCLK_MAX, skip_ok: bool = False) -> tuple[int, int]:
    """(SR10, SR11) for the MCLK nearest to mhz (POST-23): M 1-127, N 1-31, R 0-3 (PLL-2), the
    VCO 14.31818 x (M + 2) / (N + 2) in 135-270 MHz (PLL-1, POST-21), the output not above top,
    MCLK_MAX or with --overclock MCLK_OVERCLOCK (POST-22), and not from 55 to 57 MHz (MCLK_SKIP, POST-23)
    unless skip_ok (a bench profile's build.s3.trio64.mclk_skip=allow); on equal frequencies the smallest N,
    then the smallest R. SR10 = R x 20h
    + N, SR11 = M, bits 7 = 0 (POST-21)."""
    best: tuple[tuple[float, int, int], int, int, int] | None = None
    for n in range(1, 32):
        for r in range(4):
            for m in range(1, 128):
                vco = FREF * (m + 2) / (n + 2)
                f = pll_mhz(m, n, r)
                if not 135.0 <= vco <= 270.0 or f > top or (not skip_ok and MCLK_SKIP[0] <= f <= MCLK_SKIP[1]):
                    continue
                key = (round(abs(f - mhz), 9), n, r)
                if best is None or key < best[0]:
                    best = (key, m, n, r)
    assert best is not None, 'no MCLK setting in the PLL range'
    _, m, n, r = best
    return r << 5 | n, m


def free_bytes(mapfile: str) -> int:
    """the free space of the image, from NASM's section map ([map sections], NASM manual 8.1.4):
    the bytes between the end of .text and the start of modedata, the one block of 00h the
    image keeps for growth (vga/rom.asm, the sections)."""
    with open(mapfile) as f:
        text = f.read()
    stop = re.search(r"^\s*\S+\s+\S+\s+([0-9A-F]+)\s+[0-9A-F]+\s+\S+\s+\.text$", text, re.M)
    start = re.search(r"^\s*\S+\s+([0-9A-F]+)\s+\S+\s+[0-9A-F]+\s+\S+\s+modedata$", text, re.M)
    if not stop or not start:
        die("no .text or modedata line in the NASM map %s" % mapfile)
    return int(start.group(1), 16) - int(stop.group(1), 16)


def write_symbols(mapfile: str, path: str) -> None:
    """The labels of the .text section in NASM's map ([map symbols]), local ones (with a dot) left
    out: "offset label" lines, the offset in hex."""
    with open(mapfile) as f:
        text = f.read().partition("-- Symbols")[2]     # the section summary above has headings too
    part = text.split("---- Section .text", 1)[1].split("---- Section", 1)[0] if "---- Section .text" in text else ""
    rows = re.findall(r"^\s+([0-9A-F]+)\s+[0-9A-F]+\s+([A-Za-z_]\w*)$", part, re.M)
    with open(path, "w") as f:
        f.writelines("%s %s\n" % row for row in rows)


def bump() -> None:
    """VERSION a.b.c becomes a.b.(c+1), in this file; a and b stay as they are."""
    path = os.path.abspath(__file__)
    with open(path) as f:
        src = f.read()
    m = re.search(r'^VERSION = "(\d+)\.(\d+)\.(\d+)"$', src, re.M)
    if not m:
        die('no VERSION = "a.b.c" line in %s' % path)
    a, b, c = m.groups()
    new = "%s.%s.%d" % (a, b, int(c) + 1)
    field(new + "-01234567+")                   # the longest sign-on it gives must still fit
    abc_field(new)
    with open(path, "w") as f:
        f.write(src[:m.start()] + 'VERSION = "%s"' % new + src[m.end():])
    print("build.py: ROM version %s.%s.%s -> %s" % (a, b, c, new))


def make_parser() -> argparse.ArgumentParser:
    """The command line of build.py."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--nasm", default="nasm", help="NASM 3.02 binary")
    ap.add_argument("-o", "--out", help="output file (--pad KB)")
    ap.add_argument("--bump", action="store_true",
                    help="raise the last number of the ROM version (VERSION a.b.c) by one in"
                         " this file and stop; a and b are set by hand")
    ap.add_argument("--fonts", default=os.path.join("build", "fonts"),
                    help="folder of the fonts and alternate tables (gilfonts.py -o)")
    ap.add_argument("--chip", choices=chips.codes(),
                    help="the image, by its profile s3-trio64/<chip>.inc: 764 (the default) or 765,"
                         " which adds VBE/DDC (HAS_DDC)")
    ap.add_argument("--vendor", help="vendor ID to write (hex, e.g. 0x8086)")
    ap.add_argument("--device", help="device ID to write (hex, e.g. 0x1229)")
    ap.add_argument("--sha", help="the commit for the sign-on (default: the last commit that"
                    " changed src/rom, 8 digits, with + when src/rom has changes not committed)")
    ap.add_argument("--mclk", type=float,
                    help="the memory clock POST loads, in MHz, %g to %g but not %g to %g"
                         " (default %g); the nearest PLL setting is taken (POST-23), e.g. 60"
                         " gives 59.96" % (MCLK_MIN, MCLK_MAX, MCLK_SKIP[0], MCLK_SKIP[1], MCLK_DEFAULT))
    ap.add_argument("--overclock", action="store_true",
                    help="allow --mclk above the data book's %g MHz, up to %g (POST-22, T64-MEM-7)"
                         % (MCLK_MAX, MCLK_OVERCLOCK))
    ap.add_argument("--speed", choices=sorted(MCLK_SPEEDS),
                    help="the MCLK by the image's name (MCLK_SPEEDS): m50 is 50.11 MHz, m55 is 54.89"
                         " MHz, m60 is 59.96 MHz; overrides --mclk")
    ap.add_argument("--board", metavar="FILE",
                    help="build a board's image from its PROFILER profile (bench/boards/<board>.prf): the"
                         " chip, and the MCLK unless --mclk is given (make bench-roms, make profile-rom)")
    ap.add_argument("--hardcode-cr68", action="store_true",
                    help="POST writes CR68 bits 3-2 = 00b, bits 1-0 as strapped, for a board whose strapping pins"
                         " float (POST-18, decision CR68-BOARD); a --board profile's build.s3.trio64.hardcode_cr68=1"
                         " does too")
    ap.add_argument("--cr68-timing", metavar="N", type=cr68_nibble,
                    help="POST writes CR68 bits 3-0 (RAS precharge, RAS low time, CAS/OE stretch) = N, a hex"
                         " nibble 0 to F chosen within the DRAM's data sheet at the MCLK, bits 7-4 as strapped"
                         " (POST-18, decision CR68-BOARD); a --board profile's build.s3.trio64.cr68_timing=N"
                         " does too")
    ap.add_argument("--sra7", choices=SRA7_CHOICES,
                    help="SRA bit 7 (2-MCLK CPU writes) on or off: off, a departure from POST-20, for a card with glitches"
                         " above 55 MHz (issue #467); auto"
                         " (the default) is on at every MCLK (SRA7_DEFAULT, decision SRA7-ALL);"
                         " a --board profile's build.s3.trio64.sra7=on|off does the same")
    ap.add_argument("--symbols", metavar="FILE",
                    help="also write the code's labels to FILE, one \"offset label\" line each (hex, the"
                         " .text section of NASM's map), for the emulator's layer check")
    ap.add_argument("--listing", metavar="FILE",
                    help="also write NASM's listing (-l) to FILE, for src/emu/codemap.py (which bytes are code)")
    ap.add_argument("--map", metavar="FILE",
                    help="also write NASM's section and symbol map to FILE, for src/emu/codemap.py (where"
                         " each section of the listing starts)")
    ap.add_argument("--pad", type=int, default=PAD_KB,
                    help="the file size in KB, the image repeated in every 32 KB block"
                         " (ROM-4): 64 for a 64 KB EEPROM (the default), 128 for a"
                         " 128 KB EEPROM, 32 for a 32 KB part")
    return ap


def main() -> None:
    ap = make_parser()
    args = ap.parse_args()
    if args.bump:
        bump()
        return
    if not args.out:
        ap.error("-o/--out is required")
    if args.pad < IMAGE_SIZE // 1024 or args.pad % (IMAGE_SIZE // 1024):
        die("--pad must be a multiple of %d KB (32, 64, 128, ...)"
            % (IMAGE_SIZE // 1024))

    skip_ok = board_args(args) if args.board else False
    args.chip = args.chip or "764"
    if args.mclk is None:
        args.mclk = MCLK_DEFAULT
    if args.speed:
        args.mclk = MCLK_SPEEDS[args.speed]
    top = MCLK_OVERCLOCK if args.overclock else MCLK_MAX
    if args.mclk > MCLK_MAX and not args.overclock and args.mclk <= MCLK_OVERCLOCK:
        die("--mclk %g MHz is above the data book's %g MHz, an overclock: give --overclock too"
            " (make OVERCLOCK=1, or build.overclock=1 in a profile; POST-22, MCLK-RANGE)"
            % (args.mclk, MCLK_MAX))
    if not MCLK_MIN <= args.mclk <= top:
        die("--mclk must be %g to %g MHz (POST-22)" % (MCLK_MIN, top))
    if MCLK_SKIP[0] <= args.mclk <= MCLK_SKIP[1] and not skip_ok:
        die("--mclk must not be %g to %g MHz (POST-23, decision MCLK-SKIP: the data book asks for"
            " SR15 bit 7 there, T64-MEM-4; a bench profile may allow it, build.s3.trio64.mclk_skip=allow)"
            % MCLK_SKIP)
    sr10, sr11 = mclk_pll(args.mclk, top, skip_ok)
    mhz = pll_mhz(sr11, sr10 & 0x1F, sr10 >> 5)
    nasm = os.path.abspath(args.nasm) if os.sep in args.nasm else args.nasm    # NASM runs in td

    for name in FONT_FILES:
        if not os.path.isfile(os.path.join(args.fonts, name)):
            die("%s not found in %s: run src/rom/gilfonts.py -o %s first"
                % (name, args.fonts, args.fonts))

    ver = version(args.sha)
    profile = chips.load(args.chip)
    with tempfile.TemporaryDirectory() as td:
        binfile = os.path.join(td, "hello.bin")
        mapfile = os.path.join(td, "hello.map")
        # the fonts are the last bytes of the image: vga/rom.asm places them by their total size
        font_bytes = sum(os.path.getsize(os.path.join(args.fonts, n)) for n in FONT_FILES)
        os.makedirs(os.path.join(td, "s3-trio64", "vbe"))
        with open(os.path.join(td, vesaparm.OUT[1]), "w") as f:     # the FIFO M is the S3 registers'
            f.write(vesaparm.generate(vgaparm.VGAREF, mhz, profile.has("HAS_FIFO_M_MCLK"))[1])
        listing = ["-l", os.path.abspath(args.listing)] if args.listing else []
        for path in (args.listing, args.map):
            if path:
                os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        r = subprocess.run([nasm, "-f", "bin", "-DFONT_BYTES=%d" % font_bytes] + listing
                           + ['-DREIN_VERSION="%s"' % field(ver), '-DREIN_ABC="%s"' % abc_field(ver)]
                           + ["-DMCLK_SR10=0x%02X" % sr10, "-DMCLK_SR11=0x%02X" % sr11]
                           + ["-DMCLK_SRA=0x%02X" % sra_value(args.sra7)]
                           + ['-DPROFILE="%s"' % profile.path]
                           + cr68_defines(args)
                           + ["--before", "[map sections symbols %s]" % mapfile] + [
                            "-i", os.path.abspath(args.fonts) + os.sep,
                            "-i", ROM + os.sep,     # the paths of the includes are from src/rom
                            "-o", binfile, SRC], cwd=td)
        if r.returncode:
            die("NASM failed with exit code %d" % r.returncode)
        with open(binfile, "rb") as f:
            rom = bytearray(f.read())
        free = free_bytes(mapfile)
        if args.symbols:
            write_symbols(mapfile, args.symbols)
        if args.map:
            shutil.copyfile(mapfile, args.map)

    if len(rom) > IMAGE_SIZE:
        die("assembled code is %d bytes, larger than the %d byte image"
            % (len(rom), IMAGE_SIZE))
    if rom[0] != 0x55 or rom[1] != 0xAA:
        die("assembled code does not start with the 55h AAh signature")
    rom += b"\x00" * (IMAGE_SIZE - len(rom))    # pad to 32 KB with 00h (ROM-3)
    rom[2] = IMAGE_SIZE // 512                  # Initialization Size, 512-byte units
    pcir_off = pcir(rom)                         # the pointer at 18h must resolve

    if args.vendor:
        rom[pcir_off + 4:pcir_off + 6] = int(args.vendor, 16).to_bytes(2, "little")
    if args.device:
        rom[pcir_off + 6:pcir_off + 8] = int(args.device, 16).to_bytes(2, "little")

    rom[6] = (-(sum(rom) - rom[6])) & 0xFF     # checksum over the image
    if (sum(rom) & 0xFF) != 0:
        die("checksum patch failed")

    out = bytes(rom) * (args.pad * 1024 // IMAGE_SIZE)     # every 32 KB block (ROM-4)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "wb") as f:
        n = f.write(out)
    if n != len(out):
        die("%s: wrote %d of %d bytes" % (args.out, n, len(out)))

    if rom[pcir_off + 4:pcir_off + 8] == b"\x00" * 4:
        print("build.py: warning: vendor/device IDs are 0000h/0000h; a PCI 2.1\n"
              "POST skips an image whose IDs do not match the card (section\n"
              "6.3.2): build with --vendor and --device", file=sys.stderr)
    print("build.py: %s, %d KB: %d x the %d KB image, checksum %02Xh"
          % (args.out, len(out) // 1024, len(out) // IMAGE_SIZE, IMAGE_SIZE // 1024, rom[6]))
    print("build.py: MCLK %.2f MHz (asked %g), SR10 = %02Xh, SR11 = %02Xh, SRA bit 7 = %d%s, FIFO M for it"
          % (mhz, args.mclk, sr10, sr11, sra_value(args.sra7) >> 7,
             " (--sra7 %s, not the default)" % args.sra7 if args.sra7 in ("on", "off") else ""))
    if args.cr68_timing is not None:
        print("build.py: POST writes CR68 bits 3-0 = %Xh, bits 7-4 as strapped (POST-18)" % args.cr68_timing)
    elif args.hardcode_cr68:
        print("build.py: POST writes CR68 bits 3-2 = 00b, the rest as strapped (POST-18)")
    print("build.py: free space %d bytes (%.2f KB) of the %d KB image, between the code and the"
          " mode data" % (free, free / 1024, IMAGE_SIZE // 1024))


def cr68_nibble(text: str) -> int:
    """--cr68-timing and build.s3.trio64.cr68_timing: one hex digit, CR68 bits 3-0."""
    if not re.fullmatch(r"[0-9A-Fa-f]", text):
        raise argparse.ArgumentTypeError("%r is not a hex nibble, 0 to F (CR68 bits 3-0)" % text)
    return int(text, 16)


def cr68_defines(args: argparse.Namespace) -> list[str]:
    """NASM's CR68 write for POST (post_linear): the bits POST sets and their value; none without the
    build input (POST-18, decision CR68-BOARD)."""
    if args.hardcode_cr68 and args.cr68_timing is not None:
        die("--hardcode-cr68 (build.s3.trio64.hardcode_cr68=1) and --cr68-timing"
            " (build.s3.trio64.cr68_timing) both set CR68: give one")
    if args.cr68_timing is not None:
        mask, value = 0x0F, args.cr68_timing
    elif args.hardcode_cr68:
        mask, value = 0x0C, 0x00
    else:
        return []
    return ["-DBOARD_CR68_MASK=0x%02X" % mask, "-DBOARD_CR68_TIMING=0x%02X" % value]


def board_args(args: argparse.Namespace) -> bool:
    """--board: the chip, the CR68 write (build.s3.trio64.hardcode_cr68=1 or cr68_timing unless --hardcode-cr68
    or --cr68-timing is given), SRA bit 7 (build.s3.trio64.sra7
    unless --sra7 is given), and the MCLK and overclock flag unless --mclk is given, from the profile
    into args; whether the profile allows 55 to 57 MHz (build.s3.trio64.mclk_skip=allow)."""
    if args.chip or args.speed:
        die("--board takes the chip from %s: give no --chip or --speed with it" % args.board)
    prof = board(args.board)
    args.chip = prof.chip
    if not args.hardcode_cr68 and args.cr68_timing is None:
        args.hardcode_cr68, args.cr68_timing = prof.hardcode_cr68, prof.cr68_timing
    args.sra7 = args.sra7 or prof.sra7
    if args.mclk is None:
        if not prof.ours:
            die("%s was taken with the card's own BIOS: its mclk.khz is that BIOS's choice,"
                " not ours to copy; give the clock (build.mclk= in the file, --mclk, make MCLK=)"
                % args.board)
        if prof.mclk is None:
            die("%s: no clock: mclk.khz is not a clock in kHz; give it (build.mclk= in the file,"
                " --mclk, make MCLK=)" % args.board)
        args.mclk, args.overclock = prof.mclk, args.overclock or prof.overclock
    return prof.skip_ok


class Board(NamedTuple):
    """A board profile's build inputs (board())."""
    chip: str               # the chip code of the image: 764, 765
    mclk: float | None      # MHz: build.mclk, else mclk.khz; None when unknown
    overclock: bool         # build.overclock=1
    ours: bool              # the clock may be used: build.mclk always, mclk.khz only with bios=ours
    skip_ok: bool           # build.s3.trio64.mclk_skip=allow: 55 to 57 MHz allowed (the bench, MCLK_SKIP)
    hardcode_cr68: bool     # build.s3.trio64.hardcode_cr68=1: POST writes CR68 bits 3-2 = 00b (POST-18)
    cr68_timing: int | None     # build.s3.trio64.cr68_timing=N: POST writes CR68 bits 3-0 = N (POST-18)
    sra7: str | None        # build.s3.trio64.sra7=on|off: SRA bit 7 on or off in place of SRA7_DEFAULT (issue #467)


# the keys of a format 2 profile (or one with no format line) and their format 3 names: the chip
# family's prefix (PROFILER format 3)
PROFILE_V2 = {"cr68": "s3.trio64.cr68", "build.hardcode_cr68": "build.s3.trio64.hardcode_cr68",
              "build.cr68_timing": "build.s3.trio64.cr68_timing",
              "build.mclk_skip": "build.s3.trio64.mclk_skip"}


def board(path: str) -> Board:
    """The build inputs of the board profile at path (PROFILER's key=value lines; unknown keys are
    skipped; a format 2 profile's keys by their format 3 names, PROFILE_V2)."""
    values: dict[str, str] = {}
    with open(path) as f:
        for line in f:
            key, sep, value = line.strip().partition("=")
            if sep:
                values[key] = value
    if values.get("end") != "1":
        die("%s: no end=1 line, the profile is cut short" % path)
    if values.get("format", "2") in ("1", "2"):
        values = {PROFILE_V2.get(k, k): v for k, v in values.items()}
    chip = re.sub(r"\D.*", "", values.get("chip", ""))      # 764P, 764X: 764
    if chip not in chips.codes():
        die("%s: chip=%s has no image (%s)" % (path, values.get("chip"), ", ".join(chips.codes())))
    overclock = values.get("build.overclock") == "1"
    skip_ok = values.get("build.s3.trio64.mclk_skip") == "allow"
    hard = values.get("build.s3.trio64.hardcode_cr68") == "1"
    timing = values.get("build.s3.trio64.cr68_timing")
    try:
        nibble = None if timing is None else cr68_nibble(timing)
    except argparse.ArgumentTypeError as e:
        die("%s: build.s3.trio64.cr68_timing=%s: %s" % (path, timing, e))
    sra7 = values.get("build.s3.trio64.sra7")
    if sra7 is not None and sra7 not in SRA7_CHOICES:
        die("%s: build.s3.trio64.sra7=%s, expected one of %s" % (path, sra7, ", ".join(SRA7_CHOICES)))
    if "build.mclk" in values:
        try:
            return Board(chip, float(values["build.mclk"]), overclock, True, skip_ok, hard, nibble, sra7)
        except ValueError:
            die("%s: build.mclk=%s is not a clock in MHz" % (path, values["build.mclk"]))
    khz = values.get("mclk.khz", "unknown")
    mclk = int(khz) / 1000 if khz.isdigit() else None
    return Board(chip, mclk, overclock, values.get("bios") == "ours", skip_ok, hard, nibble,
                 sra7)


def pcir(rom: bytearray) -> int:
    """Offset of the PCIR structure, from the pointer at 18h-19h (PCI 2.1)."""
    off = int.from_bytes(rom[0x18:0x1A], "little")
    if rom[off:off + 4] != b"PCIR":
        die("PCIR signature not found at offset %04Xh" % off)
    if off & 3:
        die("PCIR at offset %04Xh is not DWORD aligned" % off)
    return off


if __name__ == "__main__":
    main()
