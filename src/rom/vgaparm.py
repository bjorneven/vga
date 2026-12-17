#!/usr/bin/env python3
"""Write src/rom/vga/tables/vgaparm.inc, the video parameter table, from VGATEST's tables and Ferraro Table 9.6.

    python3 src/rom/vgaparm.py [-o src/rom/vga/tables/vgaparm.inc]
    python3 src/rom/vgaparm.py --check     exit 1 when vgaparm.inc differs from what it generates
    python3 src/rom/vgaparm.py --dac256 src/rom/vga/tables/dac256.inc   (the mode 13h palette only)

Two public sources, both in this repository, and the rules below; no other value:

- VGATEST (Kent Quirk and Ed McNierney, PC Tech Journal, November 1988; the allowlisted
  VGATEST2.ZIP) as src/tools/validate/vgaref.inc carries it: MISC, CR00-18 and the AH=1Bh state
  block of modes 00h-07h and 0Dh-13h at their default scan lines (400 lines for the text modes
  including 07h, 350 for 0Fh and 10h).
- Ferraro Table 9.6, "Control Register Initial Values: VGA" (the cleared extract,
  cleanroom/primary-extracts/ferraro-table-9-6-control-register-initial-values.md): SR, CRTC, GR
  and AR of the same modes; its text columns 00h-03h are the 200-line, 8-dot forms.

The entries (TAB-14, TAB-15) and the rule each follows:

- 04h-06h, 0Dh, 0Eh, 11h, 12h (modes 0Fh, 10h with more than 64 KB), 1Ah-1Ch (modes 11h-13h):
  MISC and CR00-18 from VGATEST, SR01-04, AR00-13 and GR00-08 from Table 9.6 (graphics), but for
  the cells in OVERRIDES.
- 00h-03h, modes 00h-03h at 200 lines: every register from Table 9.6 with its errata, CR0E = CR0F
  = 00h (TAB-31, OVERRIDES) (text200).
- 17h, 18h, modes 00h/01h and 02h/03h at 400 lines: MISC and CRTC from VGATEST, SR02-04 and GR from
  Table 9.6, with SR01 bit 0 clear and AR10 = 0Ch for 9-dot characters (MODE-12), AR00-0Fh the
  EGA palette (B00-11) and AR13 = 08h (NINE_DOT_PAN) (text400).
- 19h, mode 07h at 400 lines: MISC and CRTC from VGATEST's mono record, SR, GR and AR from Table
  9.6's column 07h, with AR13 = 08h (mono400).
- 13h-16h, modes 00h-03h at 350 lines: the same mode's 400-line CRTC from VGATEST with the
  vertical timing and MISC of mode 10h (VGATEST's 350-line mode; project choice: no public source
  prints these registers; MODE-11: 350-line text has 350 lines at 70 Hz, as 10h), the 14-line
  cell in CR09-0B and the cursor 0Bh/0Ch (B00-18, project choice); SR, AR10-13 and GR from Table
  9.6's 200-line column of the mode (8 dots, MODE-12), AR00-0Fh the EGA palette (text350).
- 07h, mode 07h at 350 lines: from entries 19h and 16h (mono07_350).
- 08h-0Ch (no VGA modes, MODE-1) and 0Fh, 10h (modes 0Fh, 10h with 64 KB; a VGA has 256 KB,
  TAB-15): 64 zero bytes (project choice: TAB-15, a VGA uses 11h and 12h).

Bytes 00h-04h (columns, rows - 1, character height, page length) come from VGATEST's state block
of the mode; at 200 and 350 lines the character height is the cell's (MODE-3: 8 and 14 lines) and
the rest that of the 400-line form (a scan line choice changes neither the text geometry nor the
buffer, MODE-3); TAB-31 gives the same bytes for entries 00h-03h. SR, AR and GR of every entry
follow MODE-17 to MODE-27 (issue #26).

Entry (TAB-13), 64 bytes: 00h columns, 01h rows - 1, 02h character height, 03h-04h page length,
05h-08h SR01-04, 09h MISC, 0Ah-22h CR00-18, 23h-36h AR00-13, 37h-3Fh GR00-08.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FERRARO = os.path.join(HERE, '../../cleanroom-facts/common/cleanroom/primary-extracts/'
                       'ferraro-table-8-14-color-register-defaults.md')
FERRARO_9_6 = os.path.join(HERE, '../../cleanroom-facts/common/cleanroom/primary-extracts/'
                           'ferraro-table-9-6-control-register-initial-values.md')
VGAREF = os.path.join(HERE, '../tools/validate/vgaref.inc')
OUT = os.path.join(HERE, 'vga', 'tables', 'vgaparm.inc')

# TAB-14/TAB-15: parameter table entry -> (rule, mode); entries not named are 64 zero bytes
ENTRIES = {
    0x00: ('text200', 0x00), 0x01: ('text200', 0x01), 0x02: ('text200', 0x02), 0x03: ('text200', 0x03),
    0x04: ('graphics', 0x04), 0x05: ('graphics', 0x05), 0x06: ('graphics', 0x06),
    0x07: ('mono350', 0x07),
    0x0D: ('graphics', 0x0D), 0x0E: ('graphics', 0x0E),
    0x11: ('graphics', 0x0F), 0x12: ('graphics', 0x10),
    0x13: ('text350', 0x00), 0x14: ('text350', 0x01), 0x15: ('text350', 0x02), 0x16: ('text350', 0x03),
    0x17: ('text400', 0x01), 0x18: ('text400', 0x03),
    0x19: ('mono400', 0x07),
    0x1A: ('graphics', 0x11), 0x1B: ('graphics', 0x12), 0x1C: ('graphics', 0x13),
}
ZERO = {0x08: 'unused on a VGA', 0x09: 'unused on a VGA', 0x0A: 'unused on a VGA',
        0x0B: 'unused on a VGA', 0x0C: 'unused on a VGA',
        0x0F: 'mode 0Fh with 64 KB', 0x10: 'mode 10h with 64 KB'}
TITLE = {'text200': 'mode %02Xh at 200 lines', 'text350': 'mode %02Xh at 350 lines',
         'text400': 'mode %02Xh at 400 lines', 'mono400': 'mode %02Xh at 400 lines',
         'mono350': 'mode %02Xh at 350 lines', 'graphics': 'mode %02Xh'}

# The cells where the rules replace Table 9.6's value, {(mode, register): value}: the errata of
# bios-rules "Sources disagree" 13 (answers to Q-2026-11-22-2 and Q-2026-11-22-4). GR05 = 00h in
# the planar modes 0Dh and 10h (MODE-21: the inverse of SR04 bit 2; the table prints 10h); GR07 =
# 0Fh in the 16-colour modes 0Dh and 10h (MODE-23; the table prints 00h) and 01h in 11h, whose
# colour bit is in plane 0 (MODE-23; the table prints 05h); CR0E = CR0F = 00h in the 200-line text
# columns (MODE-28, TAB-31: the cursor at row 0, column 0; the table prints 31h and 59h in CR0F).
OVERRIDES = {(0x0D, 'GR05'): 0x00, (0x10, 'GR05'): 0x00,
             (0x0D, 'GR07'): 0x0F, (0x10, 'GR07'): 0x0F, (0x11, 'GR07'): 0x01,
             **{(mode, cr): 0x00 for mode in range(4) for cr in ('CR0E', 'CR0F')}}
# AR13 in a 9-dot text mode: 08h shifts the picture by no dot, 00h by one (MODE-27; T32/64 AR13,
# page 14-45: "9 pixel/char." 1000b = 0, 0000b = 1). Table 9.6 prints 00h in every column.
NINE_DOT_PAN = 0x08
# AR00-0Fh in the 16-colour modes at 350 and 400 lines: the EGA palette values (B00-11), as Table
# 9.6's column of mode 10h prints them
EGA_PALETTE = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x14, 0x07,
               0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F]
# the vertical timing of a 350-line mode (CR06, CR07, CR10-12, CR15, CR16), as mode 10h has it
VERTICAL = (0x06, 0x07, 0x10, 0x11, 0x12, 0x15, 0x16)


def parse(path: str) -> dict[int, tuple[list[int], list[int]]]:
    """vgaref.inc entries: {mode: (62 register values, 47 state block bytes)}."""
    lines = open(path).read().splitlines()
    out = {}
    for i, line in enumerate(lines):
        m = re.match(r'\s*db 0x([0-9a-f]+),(\d+),(\d+) ; mode, memtype', line)
        if not m:
            continue
        regs = [int(x, 16) for x in re.findall(r'0x([0-9a-f]+)', lines[i + 2])]
        state = [int(x, 16) for x in re.findall(r'0x([0-9a-f]+)', lines[i + 3])]
        assert len(regs) == 62 and len(state) == 47, (m.group(1), len(regs), len(state))
        out[int(m.group(1), 16)] = (regs, state)
    return out


def dac_col(path: str) -> list[int]:
    """The 256 entries (768 bytes) of vgaref.inc's dac_col table, IBM's 256-colour default palette
    of mode 13h, checked entry for entry against Ferraro Table 8.14 as the cleared extract carries
    it (B00-10: the two public sources are identical)."""
    t = open(path).read()
    i = t.index('dac_col:')
    vals = [int(x, 16) for x in re.findall(r'0x([0-9a-f]+)', t[i:])][:256 * 3]
    assert len(vals) == 768 and all(v < 64 for v in vals)
    ferraro: list[int] = []
    for line in open(FERRARO):
        cells = [c.strip() for c in line.strip().strip('|').split('|')] if line.startswith('| ') else []
        for k in range(0, len(cells) - 1, 2):
            if cells[k].isdigit():
                assert int(cells[k]) == len(ferraro) // 3, (cells[k], len(ferraro))
                ferraro += [int(v) for v in cells[k + 1].split()]
    assert ferraro == vals, 'vgaref.inc dac_col and Ferraro Table 8.14 differ'
    return vals


def write_dac256(vgaref: str, path: str) -> None:
    """src/rom/vga/tables/dac256.inc: dac_col_tab, the 256-colour default palette of mode 13h (dac_col)."""
    col = dac_col(vgaref)
    out = ['; vga/tables/dac256.inc - the 256-colour default DAC palette of mode 13h (B00-10), entries',
           '; 00h-FFh, red, green, blue (6 bits): VGATEST DAC.COL as src/tools/validate/vgaref.inc carries',
           '; it (dac_col), checked entry for entry against Ferraro Table 8.14 (cleanroom/primary-extracts).',
           '; 16 CGA colours, 16 greys, then nine hue rings. Written by src/rom/vgaparm.py --dac256; do not',
           '; edit.',
           '; Layer: generic',
           '; For a newcomer: the colour registers and their defaults are Ferraro 8.3, 8.3.5.',
           'dac_col_tab:']
    for k in range(0, 256 * 3, 12):
        out.append('        db ' + ','.join('0x%02X' % b for b in col[k:k + 12]))
    open(path, 'w').write('\n'.join(out) + '\n')
    print('vgaparm.py: %s, 256 entries' % path)


def table_9_6() -> dict[str, dict[int, dict[int, int]]]:
    """Ferraro Table 9.6 from the extract: {group: {mode: {index: value}}}, the groups 'general',
    'sequence', 'crtc', 'graphics' and 'attribute' (the extract's headings)."""
    groups = {'General': 'general', 'Sequence': 'sequence', 'CRTC': 'crtc',
              'Graphics': 'graphics', 'Attribute': 'attribute'}
    out: dict[str, dict[int, dict[int, int]]] = {}
    group: str | None = None
    modes: list[int] | None = None
    for line in open(FERRARO_9_6):
        if line.startswith('### '):
            group = groups[line[4:].split()[0]]
            out[group] = {}
            continue
        if group is None or not line.startswith('| '):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if cells[0] == 'Index':
            modes = [int(c, 16) for c in cells[1:]]
        elif cells[0] != '---':
            assert modes is not None, 'a Table 9.6 row before its Index row'
            for m, v in zip(modes, cells[1:]):
                out[group].setdefault(m, {})[int(cells[0], 16)] = int(v, 16)
    assert all(len(out[g][0x03]) == n for g, n in
               (('general', 4), ('sequence', 5), ('crtc', 25), ('graphics', 9), ('attribute', 21)))
    return out


class Sources:
    """VGATEST (vgaref.inc) and Table 9.6, read once."""

    def __init__(self, vgaref: str):
        self.ref = parse(vgaref)
        self.t96 = table_9_6()
        assert [self.t96['attribute'][0x10][i] for i in range(16)] == EGA_PALETTE

    def geometry(self, mode: int) -> list[int]:
        """Bytes 00h-04h from VGATEST's state block (offset 04h on): columns, rows - 1, character
        height, page length."""
        st = self.ref[mode][1]
        cols = st[0x05 - 4] | st[0x06 - 4] << 8
        page = st[0x07 - 4] | st[0x08 - 4] << 8
        height = st[0x23 - 4] | st[0x24 - 4] << 8
        return [cols, st[0x22 - 4] - 1, height, page & 0xFF, page >> 8]

    def misc(self, mode: int) -> int:
        return self.ref[mode][0][0]

    def crtc(self, mode: int) -> list[int]:
        """CR00-18 from VGATEST."""
        return self.ref[mode][0][7:32]

    def table(self, group: str, mode: int, n: int) -> list[int]:
        """n registers of a Table 9.6 group, with the OVERRIDES applied."""
        prefix = {'sequence': 'SR', 'crtc': 'CR', 'graphics': 'GR', 'attribute': 'AR'}[group]
        return [OVERRIDES.get((mode, '%s%02X' % (prefix, i)), self.t96[group][mode][i]) for i in range(n)]


def build(geom: list[int], sr: list[int], misc: int, cr: list[int], ar: list[int], gr: list[int]) -> list[int]:
    e = geom + sr[1:5] + [misc] + cr + ar[:0x14] + gr
    assert len(e) == 64
    return e


def graphics(s: Sources, mode: int) -> list[int]:
    """A graphics mode: MISC and CRTC from VGATEST, SR, AR and GR from Table 9.6."""
    return build(s.geometry(mode), s.table('sequence', mode, 5), s.misc(mode), s.crtc(mode),
                 s.table('attribute', mode, 0x14), s.table('graphics', mode, 9))


def text200(s: Sources, mode: int) -> list[int]:
    """Text mode 00h-03h at 200 lines: every register from Table 9.6; the geometry of the 400-line
    form with the 8-line cell of CR09 (MODE-3)."""
    cr = s.table('crtc', mode, 0x19)
    geom = s.geometry(mode)
    geom[2] = (cr[0x09] & 0x1F) + 1
    assert geom[2] == 8, geom[2]
    return build(geom, s.table('sequence', mode, 5), s.t96['general'][mode][0], cr,
                 s.table('attribute', mode, 0x14), s.table('graphics', mode, 9))


def text400(s: Sources, mode: int) -> list[int]:
    """Text mode 00h-03h at 400 lines: MISC and CRTC from VGATEST; SR, GR and AR11-12 from Table
    9.6's column of the mode; 9-dot characters (SR01 bit 0 clear, AR10 = 0Ch, MODE-12; AR13 =
    NINE_DOT_PAN) and the EGA palette (B00-11)."""
    sr = s.table('sequence', mode, 5)
    sr[1] &= ~0x01
    ar = EGA_PALETTE + [0x0C] + s.table('attribute', mode, 0x14)[0x11:0x13] + [NINE_DOT_PAN]
    return build(s.geometry(mode), sr, s.misc(mode), s.crtc(mode), ar, s.table('graphics', mode, 9))


def mono400(s: Sources, mode: int) -> list[int]:
    """Mode 07h at 400 lines: MISC and CRTC from VGATEST's mono record, SR, GR and AR from Table
    9.6's column 07h (9 dots already: SR01 = 00h), AR13 = NINE_DOT_PAN."""
    e = graphics(s, mode)
    assert e[0x05] & 0x01 == 0
    e[0x23 + 0x13] = NINE_DOT_PAN
    return e


def text350(s: Sources, mode: int) -> list[int]:
    """Text mode 00h-03h at 350 lines, 8x14 cells (MODE-3) at 640 or 320 dots (MODE-12): the
    400-line CRTC of the mode from VGATEST (the horizontal timing of the 640-dot line is the same,
    Table 9.6's 200-line column agrees in CR00-05), with the vertical timing (VERTICAL) and MISC
    (A3h: the 25 MHz clock, 350-line sync polarities) of mode 10h, VGATEST's 350-line mode
    (project choice: no public source prints these registers; MODE-11: 350-line text has 350
    lines at 70 Hz, as 10h). CR09 keeps the 400-line bits 7-5 with a 14-line cell; the cursor
    (CR0A/0B) sits on the same lines from the bottom of the cell as VGATEST's 400-line cursor does
    (0Dh/0Eh in 16 lines, so 0Bh/0Ch in 14; B00-18, project choice). SR, AR10-13 and GR from Table 9.6's 200-line column of the mode (8 dots), AR00-0Fh the
    EGA palette (B00-11)."""
    cr = s.crtc(mode)
    cr10 = s.crtc(0x10)
    for i in VERTICAL:
        cr[i] = cr10[i]
    h400 = (cr[0x09] & 0x1F) + 1
    assert h400 == 16 and (cr[0x0A], cr[0x0B]) == (h400 - 3, h400 - 2)
    cr[0x09] = cr[0x09] & 0xE0 | (14 - 1)
    cr[0x0A], cr[0x0B] = 14 - 3, 14 - 2
    assert cr[0:6] == s.table('crtc', mode, 6)
    geom = s.geometry(mode)
    geom[2] = 14
    ar = EGA_PALETTE + s.table('attribute', mode, 0x14)[0x10:]
    return build(geom, s.table('sequence', mode, 5), s.misc(0x10), cr, ar, s.table('graphics', mode, 9))


def mono07_350(m07: list[int], m03: list[int]) -> list[int]:
    """Entry 07h, mode 07h at 350 lines, from entry 19h (07h at 400 lines) and entry 16h (03h at 350
    lines). Both are 80 columns of 720 dots at the 28 MHz clock with the same horizontal timing
    (CR00-05), and a 350-line mode differs from the 400-line one in its vertical timing and cell
    height only (MODE-3: 9x14 cells, 720x350; MODE-12: 07h stays 9 dots wide at 350 lines). So
    entry 19h is taken with, from entry 16h: the character height (02h), the sync polarities of
    MISC (bits 7-6: 350 lines), and CR06, CR07, CR09-0B, CR10-12, CR15 and CR16; and CR14, the
    underline line, on the last line of the 14-line cell (0Dh), as entry 19h has it on the last
    line of its 16-line cell (0Fh). SR01 (9 dots), the attribute and graphics registers and the
    page length stay those of entry 19h."""
    e = list(m07)
    e[0x02] = m03[0x02]                                  # character height 14
    e[0x09] = m03[0x09] & 0xC0 | m07[0x09] & 0x3F        # MISC: 350-line sync polarities
    for cr in (0x06, 0x07, 0x09, 0x0A, 0x0B, 0x10, 0x11, 0x12, 0x15, 0x16):
        e[0x0A + cr] = m03[0x0A + cr]
    assert m07[0x0A + 0x14] == m07[0x02] - 1             # 19h: underline on the cell's last line
    e[0x0A + 0x14] = e[0x02] - 1
    assert e[0x0A:0x0A + 6] == m03[0x0A:0x0A + 6]        # the same horizontal timing
    return e


def generate(vgaref: str) -> str:
    s = Sources(vgaref)
    rules = {'graphics': graphics, 'text200': text200, 'text350': text350, 'text400': text400,
             'mono400': mono400}
    entries = {n: rules[r](s, m) for n, (r, m) in ENTRIES.items() if r in rules}
    entries[0x07] = mono07_350(entries[0x19], entries[0x16])
    assert entries[0x18][:5] == [80, 24, 16, 0x00, 0x10], entries[0x18][:5]   # 03h: 80x25, 9x16, 1000h
    out = ['; vga/tables/vgaparm.inc - the video parameter table (bios-rules TAB-13 to TAB-15): 29 entries',
           '; of 64 bytes.',
           '; Layer: generic',
           '; Written by src/rom/vgaparm.py from VGATEST\'s published tables (PC Tech Journal, November',
           '; 1988; src/tools/validate/vgaref.inc: MISC, CRTC and the geometry) and Ferraro Table 9.6',
           '; (SR, AR and GR; every register at 200 lines) with the errata of bios-rules "Sources',
           '; disagree" 13 (MODE-17 to MODE-28, TAB-31), by the rules in its header; the rule of each',
           '; entry is named in its comment. Do not edit: change the script and run it again.',
           '; Entry: 00h columns, 01h rows - 1, 02h character height, 03h-04h page length, 05h-08h SR01-04,',
           '; 09h MISC, 0Ah-22h CR00-18, 23h-36h AR00-13, 37h-3Fh GR00-08.',
           '; For a newcomer: the table and its pointers are Ferraro 9.2.2 and 9.5.5, Tables 9.29-9.31.',
           'vgaparm:']
    for n in range(0x1D):
        if n in ZERO:
            out.append('        times 64 db 0           ; %02Xh: %s' % (n, ZERO[n]))
            continue
        rule, mode = ENTRIES[n]
        out.append('        ; %02Xh: %s (vgaparm.py %s)' % (n, TITLE[rule] % mode, rule))
        e = entries[n]
        for k in range(0, 64, 16):
            out.append('        db ' + ','.join('0x%02X' % b for b in e[k:k + 16]))
    return '\n'.join(out) + '\n'


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('-o', default=OUT)
    ap.add_argument('--check', action='store_true', help='exit 1 when -o differs from what is generated')
    ap.add_argument('--dac256', metavar='FILE',
                    help='write only the 256-colour default palette (dac_col_tab) to FILE, src/rom/vga/tables/dac256.inc')
    a = ap.parse_args()
    if a.dac256:
        write_dac256(VGAREF, a.dac256)
        return
    text = generate(VGAREF)
    if a.check:
        if open(a.o).read() != text:
            print('vgaparm.py: %s differs from what vgaparm.py generates' % a.o)
            sys.exit(1)
        print('vgaparm.py: %s as generated' % a.o)
        return
    open(a.o, 'w').write(text)
    print('vgaparm.py: %s, %d entries' % (a.o, 0x1D))


if __name__ == '__main__':
    main()
