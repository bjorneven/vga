#!/usr/bin/env python3
"""Fetch Joseph (Yossi) Gil's FNTCOL16 font collection for the ROM fonts.

The ROM fonts are the VGA built-in fonts of Gil's EGA/VGA screen font
collection, FNTCOL16.ZIP version 1.6, from its public origin, the x2ftp
mirror (docs: fact-base/common/cleanroom/allowlist.md, "Public sources
cleared to cross", owner decision 18 November 2026). This script downloads
the copy of the archive in this repository's ci_files release (or reads a
copy given with --zip, or the origin's with --url; a copy in the download cache,
cache/FNTCOL16.ZIP, with the archive's pinned SHA-256 is used without a download), checks the files
against the SHA-256 hashes of that entry and writes them to the output
folder, where vga/rom.asm includes them:

  VGA-ROM.F08   8x8, 256 glyphs of 8 bytes (2048 bytes)
  VGA-ROM.F14   8x14, 256 glyphs of 14 bytes (3584 bytes)
  VGA-ROM.F16   8x16, 256 glyphs of 16 bytes (4096 bytes)
  COPYLEFT.TXT  Gil's notice, which governs the use of the fonts and is
                kept whole with them (it ships next to the ROM)

and builds the ROM's 8x16 table and the 9-dot alternate tables from them
(bios-rules TAB-10: entries of one character code byte and 14 or 16 glyph
bytes, ended by a 00h byte):

  ROM8X16.BIN   the ROM's 8x16 font: VGA-ROM.F16 with 18 glyphs narrowed
  ALT9X14.BIN   9x14 alternates (AX=1130h BH=05h)
  ALT9X16.BIN   9x16 alternates (AX=1130h BH=07h)

The layout is IBM's: the 8x8, 8x14 and 8x16 fonts are drawn for 8-dot
character cells (the graphics modes, 8-dot text), where a glyph must leave
column 7 blank to keep a gap to its neighbour; the alternate tables hold
the wider forms of the characters that need them, for the 9-dot text modes,
where the VGA adds a ninth column (blank outside the line graphics codes
C0h-DFh), so a glyph may use all eight columns and still keep a gap.

Gil draws some characters 8 columns wide in one size and 7 in the other:
M T V W X Y Z m v w x 0 and six more are 8 columns wide in VGA-ROM.F16 and
7 in VGA-ROM.F14. Those 18 characters (outside C0h-DFh, wide in VGA-ROM.F16
and narrow in VGA-ROM.F14) get:

- 8x14: Gil's narrow glyph; 9x14 alternate: it widened by one column:
  - a glyph of odd width centred on column 3 (columns 0-6, 1-5, 2-4; M, V,
    W) gets column 3 doubled: columns 0-3 stay, 3-6 move to 4-7;
  - a glyph of even width in columns 1-6 (T, Y) gets its edges copied
    outward: column 1 to column 0 and column 6 to column 7;
  - any other glyph is left out;
- 8x16 (ROM8X16.BIN): Gil's wide glyph narrowed by one column: columns 3
  and 4 merged into one (ORed), columns 5-7 moved to 4-6, column 7 blank;
  for 14 of the 18 the two columns are equal, so this only drops the
  doubled one; 9x16 alternate: Gil's wide glyph, unmodified.

With the files of the allowlist that gives 18 characters in each table.
The widened 9x14 glyphs and the narrowed 8x16 glyphs are modified versions
of Gil's glyphs, and his notice asks that modified versions of his fonts not
cause confusion: they are labelled as ours wherever they appear (FONTS.TXT
ships next to the ROM, see also bios.md and vga/rom.asm). The 8x8 and
8x14 fonts and the 9x16 alternates are his glyphs, unmodified.

A mirror may repackage the archive, so the file hashes are the check, not
the hash of the zip. The downloaded zip is kept in the output folder and
used again while its files pass the check.

Usage: gilfonts.py -o OUTDIR [--zip PATH] [--url URL] [--cache DIR]
The --zip copy may be named in any case (the ci_files release has FNTCOL16.ZIP).
"""
from __future__ import annotations
from typing import NoReturn

import argparse
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

# the copy in our ci_files release, which CI uses too; the files in it are those of the public
# origin, ORIGIN_URL, and are checked against the allowlist hashes below wherever they come from
URL = "https://github.com/reinvga/vga/releases/download/ci_files/FNTCOL16.ZIP"
ORIGIN_URL = "http://ftp.lanet.lv/ftp/mirror/x2ftp/msdos/programming/misc/fntcol16.zip"
ZIPNAME = "FNTCOL16.ZIP"
# the archive itself, as the ci_files release has it (its FNTCOL16.ZIP_SHA256.txt): a copy in the cache
# folder with this hash is used without a download
ZIP_SHA256 = "10204dec39122dc6aea8493b32dc0e93a0335456fd4f4246146537a6eadb587f"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cache")

# name in the archive: (bytes, SHA-256), from the allowlist entry
FILES = {
    "VGA-ROM.F08": (2048, "75c79a7e7fa423dda67ec6d6d76cec86b63f85677726368750c75b0920ddf319"),
    "VGA-ROM.F14": (3584, "657ca6588b6bf729f0ed71a3d3c781a465bd30cdfb11eb5fc7e27594c0717ea1"),
    "VGA-ROM.F16": (4096, "c7dd5990fa5401649cf69e9bbb4c8a51f86865939b9318281a27de7f314eda3a"),
    "COPYLEFT.TXT": (10052, "78ebe6ef468ecf5ee74f05ec79bb85e3131eda16748e6c2d10b582212ade765b"),
}


def die(msg: str) -> NoReturn:
    sys.exit("gilfonts.py: " + msg)


def extract(data: bytes) -> dict[str, bytes]:
    """The checked files of the archive; dies when one is missing or differs."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        die("not a zip archive")
    names = {n.upper(): n for n in zf.namelist()}    # DOS names, any case
    out = {}
    for name, (size, sha) in FILES.items():
        if name not in names:
            die("%s is not in the archive" % name)
        body = zf.read(names[name])
        if len(body) != size or hashlib.sha256(body).hexdigest() != sha:
            die("%s: %d bytes, SHA-256 %s; expected %d bytes, %s"
                % (name, len(body), hashlib.sha256(body).hexdigest(), size, sha))
        out[name] = body
    return out


def glyphs(font: bytes, height: int) -> list[bytes]:
    return [font[c * height:(c + 1) * height] for c in range(256)]


def widen(glyph: bytes) -> bytes | None:
    """The glyph one column wider (module docstring), or None if the rule
    does not apply. Bit 7 is column 0, the leftmost pixel."""
    cols = 0
    for b in glyph:
        cols |= b
    if not cols or cols & 1:
        return None
    first = 8 - cols.bit_length()               # leftmost column used
    last = max(i for i in range(8) if cols & (0x80 >> i))
    out = []
    if (first + last) == 6:                     # odd width, centred on column 3
        for b in glyph:                         # columns 0-3 stay, 3-6 to 4-7
            out.append((b & 0xF0) | ((b >> 1) & 0x0F))
    elif (first, last) == (1, 6):               # even width in columns 1-6
        for b in glyph:                         # column 1 to 0, column 6 to 7
            out.append(b | ((b << 1) & 0x80) | ((b >> 1) & 0x01))
    else:
        return None
    return bytes(out)


def narrow(glyph: bytes) -> bytes:
    """The glyph one column narrower (module docstring): columns 3 and 4
    merged, columns 5-7 moved to 4-6, column 7 blank."""
    return bytes((b & 0xE0) | ((b | (b << 1)) & 0x10) | ((b << 1) & 0x0E) for b in glyph)


def split16(f16: list[bytes], f14: list[bytes]) -> tuple[bytes, bytes]:
    """The ROM's 8x16 font and the 9x16 alternate table: the characters
    outside C0h-DFh that are wide (column 7 used) in VGA-ROM.F16 and narrow
    in VGA-ROM.F14 are narrowed in the font, and their unmodified glyphs go
    into the alternate table."""
    font, table = bytearray(), bytearray()
    for c in range(256):
        g = f16[c]
        if c and not 0xC0 <= c <= 0xDF and any(b & 1 for b in g) \
                and not any(b & 1 for b in f14[c]):
            font += narrow(g)
            table += bytes([c]) + g
        else:
            font += g
    return bytes(font), bytes(table) + b"\x00"


def alternates(own: list[bytes], other: list[bytes]) -> bytes:
    """The 9-dot alternate table of a size: the characters outside C0h-DFh
    that are narrow (column 7 blank) in it and wide in the other size,
    widened; then the 00h end byte."""
    wide = [any(b & 1 for b in g) for g in other]
    table = bytearray()
    for c in range(1, 256):                     # code 00h would end the table
        if 0xC0 <= c <= 0xDF or not wide[c] or any(b & 1 for b in own[c]):
            continue
        g = widen(own[c])
        if g is not None:
            table += bytes([c]) + g
    return bytes(table) + b"\x00"


def archive(local: str | None, url: str, cache: str) -> bytes:
    """The archive's bytes: the --zip copy when given; else the cache's FNTCOL16.ZIP when its SHA-256 is
    ZIP_SHA256; else downloaded from url and, when it has that hash, kept in the cache for the next build.
    extract() checks the files in it whichever way it came."""
    if local:
        with open(local, "rb") as f:
            return f.read()
    cached = os.path.join(cache, ZIPNAME)
    if os.path.exists(cached):
        with open(cached, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() == ZIP_SHA256:
            return data
        print("gilfonts.py: %s has another SHA-256, downloading it again" % cached)
    print("gilfonts.py: downloading %s" % url)
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
    except OSError as e:
        die("download failed: %s (fetch the archive by hand and pass --zip,"
            " or FONTZIP= to make)" % e)
    if hashlib.sha256(data).hexdigest() == ZIP_SHA256:
        os.makedirs(cache, exist_ok=True)
        with open(cached, "wb") as f:
            f.write(data)
    else:
        print("gilfonts.py: the download is not the pinned archive (SHA-256), so it is not cached")
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", required=True, help="output folder")
    ap.add_argument("--zip", help="a local copy of fntcol16.zip (no download)")
    ap.add_argument("--cache", default=CACHE, help="the download cache: FNTCOL16.ZIP there with the pinned SHA-256 "
                    "is used without a download, and a download with it is kept there (default: cache/ of the checkout)")
    ap.add_argument("--url", default=URL, help="where to download the archive (default the ci_files copy; the public origin is " + ORIGIN_URL + ")")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    files = extract(archive(args.zip, args.url, args.cache))
    f14 = glyphs(files["VGA-ROM.F14"], 14)
    f16 = glyphs(files["VGA-ROM.F16"], 16)
    files["ALT9X14.BIN"] = alternates(f14, f16)
    files["ROM8X16.BIN"], files["ALT9X16.BIN"] = split16(f16, f14)

    for name, body in files.items():
        with open(os.path.join(args.out, name), "wb") as f:
            f.write(body)
    print("gilfonts.py: %s checked, written to %s" % (", ".join(FILES), args.out))
    print("gilfonts.py: 9-dot alternates: %d characters 9x14, %d 9x16"
          % ((len(files["ALT9X14.BIN"]) - 1) // 15, (len(files["ALT9X16.BIN"]) - 1) // 17))


if __name__ == "__main__":
    main()
