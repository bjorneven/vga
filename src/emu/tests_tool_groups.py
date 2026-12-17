"""tests_tool_groups.py - validate.<group>, s3tests.<group>, negctl.*: VALIDATE's and S3TESTS's results on the ROM.

VALIDATE and S3TESTS run on the ROM one /G group at a time, each result line a check;
the whole runs against the group runs; and the negative controls, which show that each
line can fail.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  validate.<group>
      VALIDATE on every ROM and chip (a stock BIOS, a clean ROM, ours), one test per test
      group of VALIDATE (/G <tag>, validate.asm header: post core vgamodes biosfn
      vesamodes vesafn bench pass2), each on a machine of its own and with its own log
      (VALIDATE-<GROUP>.LOG): the other seven groups are SKIP lines, the ROM checksum line
      is there in post alone and no version line anywhere (the identification string
      is the ROM's own, spec A ROM-8), every check from a public source passes, one
      check each (validate.<tag>.<category>.<check>; pass2 also validate.pass2.after_vesa):
      no FAIL line, with or without a bit mask, and exit code 0, except the 4F02h clear
      test on a BIOS that clears with the graphics engine, which the model does not run;
      VALIDATE is chip-free: no line in the S3 category (issue #253), and every VGA and
      Mode X line has a refresh prediction from the standard registers (no 'Hz m/0.0').
      And every line judged has a negative control (<tool>.<tag>.negctl): a row of
      NEG_CONTROLS, a test of its own (NEG_ELSEWHERE) or a reason none can fail it (NEG_NONE).
      src/emu/suite.py (CI) runs each of these in a process of its own
      Some lines are held to more than "no FAIL" (STRICT_GROUPS): in vgamodes, biosfn and bench every
      line PASS or INFO (a WARN 01 on the mono palette of modes 07h and 0Fh apart), in vesafn the VBE
      function lines (4F00 capabilities to 4F15 DDC, each exactly once) and one 'AH=0Eh text' line
      for each packed and direct colour mode the ROM offers, PASS or INFO; vgamodes has at least 21
      VGA and Mode X lines, each in the category of its mode, biosfn at least 35 function lines;
      and INT 1Fh is as before the run (#288). validate.vesafn keeps the names of the former test
      validate_vbe for the dirty side (legacy_validate_vbe): the check validate_vbe.4f15 and its
      vendor_checks under 'validate_vbe'; t_validate_vga and t_validate_vbe run the groups that
      replaced those tests
  s3tests.<group>
      S3TESTS the same way, one test per group (post core vgamodes vesamodes vesafn bench
      pass2 764 765; S3TESTS-<TAG>.LOG), one check each (s3tests.<tag>.<category>.<check>):
      no FAIL line and exit code 0; vesamodes, vesafn, bench, 764 and 765 also at 1 MB
      (_1mb). The chip groups 764 and 765 (issue #293): on another chip one SKIP line
      alone; on theirs FIFO M lines, none WARN or FAIL on our ROM, and one SKIP line
      for the planar and text modes
      in vesafn the four S3 VBE function lines (window B, 4F10 DPMS, 4F14, DCLK VCO) each exactly once,
      PASS or INFO
  negctl.<tool>.<group>
      the negative controls of VALIDATE's and S3TESTS's lines (issue #331), one test per
      group: each fault of the group's NEG_CONTROLS rows in a run of its own (/S /G <tag>):
      an INT 10h function a no-op, accepted with nothing done, an S3TESTS /O register
      override after the mode sets, or a fixture (the ROM checksum, the MCLK PLL, ...); the
      lines each row names are there and FAIL or WARN as it gives. The chip groups run on
      their chip; group 765 also in suite.py's 765 group
  negctl.table
      NEG_CONTROLS itself: groups, faults and patterns, and a no-op row for every INT 10h
      function the ROM offers (AH=00h-1Ch, 4F00h-4F08h, 4F15h; NEG_NOOP_OK the others)
  validate.whole
      VALIDATE whole (no /G), as RUNTESTS.BAT runs it, against VALIDATE /G of each group on
      machines of their own: the same result lines with the same statuses (issue #331)
  s3tests.whole
      the same for S3TESTS
"""
from __future__ import annotations
import re, struct
from typing import Callable

from vgaemu import Machine
from testkit import (Ctx, ENV_OK, GROUP_SKIP, STREAMS_STB_POWER_ON, STREAMS_UNDEF_RE, Skip, TOOL_GROUPS,
                     TTY_MODES, TestFn, VALIDATE_MB, check, mode_cat, skips_counted, slug, tagged, tool_lines,
                     tty_text_lines, validate_results, validate_subs, vbe_fixture, vendor_checks,
                     vesa_supported)


# Negative controls of VALIDATE's and S3TESTS's result lines (issue #331): each line is shown to
# fail (or warn) under a fault of the BIOS, so a check that cannot fail does not pass unseen. One
# row: the tool, its group (/G), the fault, the lines (re.match on the line's name, validate_results)
# and the status each of them must then have (re.fullmatch), the chip model the row needs ('' any).
# Every line the row names must be there under the fault and have that status. The faults (neg_fault):
#   'AH=0E', 'AX=4F06', 'AX=4F05 BH=02'  INT 10h calls whose registers match return at the entry with
#                                         nothing done and every register kept (a no-op)
#   '... ok'                             the same calls return AX = 004Fh at once (accepted, nothing done)
#   '/O ...'                             S3TESTS's register overrides after every VESA and S3 mode set
#   '@name'                              NEG_FIXTURES[name], on the machine before the run
# A row for every INT 10h function the ROM offers is a no-op of it (NEG_FUNCTIONS), so each
# function, taken away, fails at least one line. The faults are coarse (a whole function gone, a
# register overwritten after the mode set): they show that a line can fail, not each of its bits.
NEG_CONTROLS: list[tuple[str, str, str, str, str, str]] = [
    # VALIDATE post: the ROM checksum, the setup and cleanup of every group
    ('validate', 'post', '@romsum', r'ROM checksum', r'FAIL', ''),
    ('validate', 'post', 'AX=4F02', r'Setup: mode 03|Cleanup: VRAM zeroed', r'FAIL 0001', ''),
    ('validate', 'post', 'AH=00', r'Mode 03 after all tests', r'WARN 01', ''),
    # core: the mode set clear, the scrolls, AH=09h, the font load
    ('validate', 'core', 'AH=00', r'VGA mode set clear', r'FAIL.*', ''),
    ('validate', 'core', 'AH=06', r'Text scroll AH=06h/07h|Planar scroll 12h/0Dh|Mode 13h scroll', r'FAIL.*', ''),
    ('validate', 'core', 'AH=07', r'Text scroll AH=06h/07h|Planar scroll 12h/0Dh|Mode 13h scroll', r'FAIL.*', ''),
    ('validate', 'core', 'AH=09', r'AH=09h text char', r'FAIL.*', ''),
    ('validate', 'core', 'AH=11', r'Font load 8x16', r'FAIL.*', ''),
    # vgamodes: every mode against the IBM tables; AH=0Fh and AH=1Bh read the mode back
    ('validate', 'vgamodes', 'AH=00', r'Mode [0-9A-F]{2}h$|Mode X 320x400|Mode Y', r'FAIL.*', ''),
    ('validate', 'vgamodes', 'AH=0F', r'Mode [0-9A-F]{2}h$', r'FAIL.*', ''),
    ('validate', 'vgamodes', 'AH=1B', r'Mode [0-9A-F]{2}h$', r'FAIL.*', ''),
    ('validate', 'vgamodes', 'AH=11', r'Text 80x50', r'FAIL.*', ''),
    ('validate', 'vgamodes', '@modex', r'Mode X 320x240|Mode X 360x', r'FAIL.*', ''),
    # biosfn: each function taken away fails its own lines
    ('validate', 'biosfn', 'AH=01', r'AH=01/02/03 cursor', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=02', r'AH=01/02/03 cursor|AH=08/09/0A/0E text I/O', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=03', r'AH=08/09/0A/0E text I/O|AH=13h write string', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=04', r'AH=04 light pen', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=05', r'AH=05 pages', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=06', r'AH=06/07 scroll full', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=07', r'AH=06/07 ', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=08', r'AH=08/09/0A/0E text I/O|AH=13h write string', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=09', r'AH=09/08 graphics char|AH=09/0A graphics glyph', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=0A', r'AH=08/09/0A/0E text I/O', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=0B', r'AH=0B CGA', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=0C', r'AH=0C/0D pixels', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=0D', r'AH=0C/0D pixels mode (0[46DE]|1[012])|AH=09/0A graphics glyph', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=0E', r'AH=08/09/0A/0E text I/O', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=10', r'AX=10|Video save pointer table', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=11', r'AX=11(00|11|12|20)|AX=1130 BH=[36]', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=00', r'AX=1114|AX=1130 BH=1 ', r'FAIL.*', ''),     # 1114h and INT 43h kept from before
    ('validate', 'biosfn', 'AH=11', r'AX=1130 BH=[24]', r'WARN 0[12]', ''),
    ('validate', 'biosfn', 'AH=12', r'AH=12 BL=(10|3)', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=12', r'AH=12 BL=20', r'WARN 01', ''),
    ('validate', 'biosfn', 'AH=13', r'AH=13h write string', r'FAIL.*', ''),
    ('validate', 'biosfn', '@ah14', r'AH=14-19 no action', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=1A', r'AH=1A display combination', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=1B', r'AH=1B static functionality', r'FAIL.*', ''),
    ('validate', 'biosfn', 'AH=1C', r'AH=1C save/restore', r'FAIL.*', ''),
    ('validate', 'biosfn', '@pel', r'DAC mask/status regs', r'FAIL.*', ''),
    # vesamodes: 4F00h-4F08h and every VESA mode line
    ('validate', 'vesamodes', 'AX=4F00', r'4F00 VESA BIOS information', r'FAIL.*', ''),
    ('validate', 'vesamodes', '@4f00past', r'4F00 VBE2 sig', r'FAIL.*', ''),
    ('validate', 'vesamodes', '@4f00past', r'4F00 VESA sig', r'WARN 01', ''),
    ('validate', 'vesamodes', '@4f01past', r'4F01 writes 256 bytes only', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F01', r'VESA 01', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F02', r'VESA 01', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F04', r'4F04 state buffer size', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F06', r'VESA 01[01][0-9A-F] [0-9]+x[0-9]+x(8|15|16|32)$', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F07', r'VESA 01[01][0-9A-F] [0-9]+x[0-9]+x(8|15|16|32)$', r'FAIL.*', ''),
    ('validate', 'vesamodes', 'AX=4F08', r'4F08 DAC width', r'FAIL.*', ''),
    # vesafn: the VBE functions, and the AH=0Eh text and BIOS output in the VESA modes
    ('validate', 'vesafn', 'AX=4F03', r'4F01/4F02 reject|4F02 standard VGA modes|VBE undefined functions', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F02', r'4F02 clear', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F04', r'4F04 save/restore round trip|4F04 state masks', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F05', r'4F05 bank set/get', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F06', r'4F06 logical width', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F07', r'4F07 start set/get', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F08 ok', r'4F00 capabilities vs 4F08', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F05 BH=02 ok', r'VBE invalid subfunctions', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AX=4F10 BL=01 ok', r'4F10 power management', r'FAIL 0001', ''),
    ('validate', 'vesafn', 'AX=4F15', r'4F15 DDC EDID', r'WARN 02', 'vplus'),
    ('validate', 'vesafn', 'AH=0E', r'AH=0Eh text in mode', r'FAIL.*', ''),
    ('validate', 'vesafn', 'AH=08', r'BIOS output in mode', r'FAIL.*', ''),
    # bench
    ('validate', 'bench', 'AX=4F05', r'Planar 102h pages', r'FAIL.*', ''),
    ('validate', 'bench', 'AX=4F07', r'4F07 display start near the end', r'FAIL.*', ''),
    # pass2: every mode after a VESA mode
    ('validate', 'pass2', 'AH=00', r'Mode [0-9A-F]{2}h after|Mode X 320x400|Mode Y', r'FAIL.*', ''),
    ('validate', 'pass2', 'AH=11', r'Text 80x50', r'FAIL.*', ''),
    ('validate', 'pass2', 'AX=4F02', r'Mode X 320x240|Mode X 360x', r'FAIL.*', ''),
    # S3TESTS post: the MCLK, the setup and cleanup
    ('s3tests', 'post', '@mclkfast', r'MCLK SR10 SR11 kHz/chip max', r'WARN 02', ''),
    ('s3tests', 'post', '@mclkvco', r'MCLK PLL \(SR10/SR11\)', r'FAIL 0001', ''),
    ('s3tests', 'post', 'AX=4F02', r'Setup: S3 baseline|Cleanup: VRAM zeroed', r'FAIL.*', ''),
    ('s3tests', 'post', '@memsmall', r'Memory above TotalMemory', r'FAIL 0001', ''),
    ('s3tests', 'post', 'AH=00', r'Mode 03 after all tests', r'FAIL.*', ''),
    # core, vgamodes, pass2: the S3 extensions left on after a standard mode set
    ('s3tests', 'core', 'AH=07', r'Planar scroll S3 6Ah', r'FAIL.*', ''),
    ('s3tests', 'vgamodes', 'AH=00', r'Mode |Text 80x50', r'FAIL.*', ''),
    ('s3tests', 'pass2', 'AH=00', r'Mode |Text 80x50', r'FAIL.*', ''),
    # vesamodes: the VESA graphics mode lines against the data book, with S3TESTS /O (issue #331):
    # the vertical display end in CR12 (geometry vs 4F01h, fail 100), the colour mode in CR67 (fail
    # 200; 1280x1024x8 takes CR67 = 10h, so not 107h). The text modes: NEG_NONE
    ('s3tests', 'vesamodes', '/O CR12=10', r'VESA 01(0[0-7]|0[D-F]|1[0-7])', r'FAIL 0100', ''),
    ('s3tests', 'vesamodes', '/O CR67=10', r'VESA 01(0[0-5]|0[D-F]|1[0-7])', r'FAIL 0200', ''),
    # vesafn and bench: a VBE call accepted with nothing done leaves the S3 registers as they were
    ('s3tests', 'vesafn', 'AX=4F04 ok', r'4F04 save/restore: S3 registers', r'FAIL.*', ''),
    ('s3tests', 'vesafn', 'AX=4F06 ok', r'4F06 1024 pitch', r'FAIL.*', ''),
    ('s3tests', 'vesafn', 'AX=4F07 ok', r'4F07 start in CR0C', r'FAIL.*', ''),
    # /O CR13 does not reach '4F06 1024 pitch' (4F06h writes CR13 after the mode set) but the start
    # 4F07h computes from the pitch the mode set left
    ('s3tests', 'vesafn', '/O CR13=10', r'4F07 start in CR0C', r'FAIL 0001', ''),
    ('s3tests', 'vesafn', 'AX=4F08', r'4F08 DAC 6 bit only', r'FAIL.*', ''),
    ('s3tests', 'vesafn', 'AX=4F10 BL=01 ok', r'4F10 DPMS sync control', r'FAIL 0002', ''),
    ('s3tests', 'vesafn', 'AX=4F05', r'VRAM all banks', r'FAIL.*', ''),
    ('s3tests', 'bench', 'AX=4F07 ok', r'4F07 start near the end', r'FAIL.*', ''),
    ('s3tests', 'bench', 'AX=4F05', r'Planar 102h pages: CR6A', r'WARN 01', ''),
    # the chip groups (/O CR54, issue #331): on the Trio64 M = 31 is above the bound of every mode; on
    # the Trio64V+ M = 63 (bit 2 the high bit) is not MODE-153's 30h in any mode (#364), and CR54 bits
    # 1-0 (byte swap) fail every mode
    ('s3tests', '764', '/O CR54=F8', r'FIFO M 01', r'WARN 01', 'trio64'),
    ('s3tests', '765', '/O CR54=FC', r'FIFO M 01', r'WARN 04', 'vplus'),
    ('s3tests', '765', '/O CR54+03', r'FIFO M 01', r'FAIL 0002', 'vplus'),
]


# The INT 10h functions each of which needs a no-op row (any group), or a reason here why a no-op
# of it is no fault of our ROM
NEG_FUNCTIONS = ['AH=%02X' % ah for ah in range(0x1D)] + ['AX=4F%02X' % f for f in (*range(0x0B), 0x10, 0x15)]


NEG_NOOP_OK = {
    **{'AH=%02X' % ah: 'reserved, no action (IBM): a no-op is what the BIOS does; '
                       "VALIDATE's 'AH=14-19 no action' line is shown to fail by @ah14" for ah in range(0x14, 0x1A)},
    'AX=4F09': 'VBE 2.0, not offered by our ROM (4F00h VBE 1.2): unsupported, as a no-op answers',
    'AX=4F0A': 'VBE 2.0, not offered by our ROM (4F00h VBE 1.2): unsupported, as a no-op answers',
    'AX=4F10': 'VBE/PM is optional (VBEPM 1.0): a no-op answers AL = 10h, "not offered", an INFO by '
               "design; 'AX=4F10 BL=01 ok' shows the lines fail when a set does nothing",
}


def _neg_past(fn: int, off: int) -> Callable[[Machine, list[int]], None]:
    """@4f00past, @4f01past: function fn writes a byte at ES:DI+off, past the block the
    specification gives it, and then runs as the BIOS has it."""
    def fix(m: Machine, hits: list[int]) -> None:
        def f(m: Machine, regs: dict[str, int]) -> None:
            if regs['ax'] == fn:
                hits[0] += 1
                m.mu.mem_write(regs['es'] * 16 + ((regs['di'] + off) & 0xFFFF), b'\x00')
        vbe_fixture(m, f)
    return fix


def _neg_seq(sr10: int, sr11: int) -> Callable[[Machine, list[int]], None]:
    """@mclkfast, @mclkvco: SR10/SR11 (the MCLK PLL) set after POST."""
    def fix(m: Machine, hits: list[int]) -> None:
        m.r['seq'][0x10], m.r['seq'][0x11] = sr10, sr11
        hits[0] += 1
    return fix


def _neg_romsum(m: Machine, hits: list[int]) -> None:
    """@romsum: one bit of the ROM's last byte flipped, C000:7FFFh (the checksum byte, never run)."""
    m.mu.mem_write(0xC7FFF, bytes([m.mem(0xC7FFF, 1)[0] ^ 1]))
    hits[0] += 1


def _neg_memsmall(m: Machine, hits: list[int]) -> None:
    """@memsmall: a card with more memory than POST found (S3TESTS 'Memory above TotalMemory'): on a
    larger model CR36 bits 7-5 = 110b (1 MB) after POST, as a ROM whose sizing found too little leaves
    them, and 4F00h's TotalMemory follows; on the 1 MB model the card's memory doubled behind the
    1 MB that POST found."""
    if Machine.vram == 1:
        m.sync()
        m.vram.extend(bytes(len(m.vram)))
    else:
        m.r['crtc'][0x36] = m.r['crtc'].get(0x36, 0) & 0x1F | 0xC0
    hits[0] += 1


def _neg_noop(m: Machine, pat: dict[str, int], ret: dict[str, int], hits: list[int]) -> None:
    """A fixture on the INT 10h entry: the calls whose registers match pat return at once with ret
    set (ret = {}: a no-op); hits[0] counts them."""
    def f(m: Machine, regs: dict[str, int]) -> dict[str, int] | None:
        v = {'ax': regs['ax'], 'ah': regs['ax'] >> 8, 'bx': regs['bx'], 'bh': regs['bx'] >> 8, 'bl': regs['bx'] & 0xFF}
        if all(v[k] == x for k, x in pat.items()):
            hits[0] += 1
            return ret
        return None
    vbe_fixture(m, f)


def _neg_ah14(m: Machine, hits: list[int]) -> None:
    """@ah14: AH=14h returns at once with BX changed (VALIDATE: registers kept, BX = 1234h)."""
    _neg_noop(m, {'ah': 0x14}, {'bx': 0x4321}, hits)


def _neg_pel(m: Machine, hits: list[int]) -> None:
    """@pel: the DAC pixel mask 3C6h set to 0Fh, and the mode sets (AH=00h and 4F02h load FFh) and
    AX=1018h (which sets it) no-ops."""
    m.r['pel'] = 0x0F
    for pat in ({'ah': 0x00}, {'ax': 0x4F02}, {'ax': 0x1018}):
        _neg_noop(m, pat, {}, hits)


def _neg_modex(m: Machine, hits: list[int]) -> None:
    """@modex: mode 13h, which Mode X starts from, a no-op that leaves the dot clock halved (SR01 =
    09h, as in modes 0Dh and 0Eh)."""
    def f(m: Machine, regs: dict[str, int]) -> dict[str, int] | None:
        if regs['ax'] != 0x0013:
            return None
        hits[0] += 1
        m.r['seq'][0x01] = 0x09
        return {}
    vbe_fixture(m, f)


NEG_FIXTURES: dict[str, Callable[[Machine, list[int]], None]] = {
    'romsum': _neg_romsum, 'ah14': _neg_ah14, 'memsmall': _neg_memsmall, 'pel': _neg_pel, 'modex': _neg_modex,
    '4f00past': _neg_past(0x4F00, 600), '4f01past': _neg_past(0x4F01, 256),
    'mclkfast': _neg_seq(0x27, 0x59),       # 72.4 MHz: above every chip's MCLK limit and the 70 MHz board policy
    'mclkvco': _neg_seq(0x63, 0x7F),        # VCO 14.318 * 129 / 5 = 369 MHz, above the PLL range; MCLK 46 MHz
}


def t_negctl_table(c: Ctx) -> str:
    """NEG_CONTROLS itself: every group a tool has, every fault known (NEG_FIXTURES, an /O of S3TESTS
    alone), every pattern compiles; and every INT 10h function of NEG_FUNCTIONS has a no-op row or a
    reason in NEG_NOOP_OK (no row and a reason both is an error too)."""
    for tool, group, fault, line, want, chip in NEG_CONTROLS:
        check(group in TOOL_GROUPS[tool], '%s has no group %s' % (tool, group))
        check(not fault.startswith('@') or fault[1:] in NEG_FIXTURES, 'no fixture %s' % fault)
        check(not fault.startswith('/O') or tool == 's3tests', '/O is S3TESTS\'s: %s' % fault)
        check(chip in ('', 'trio64', 'vplus', 'uvplus', 'v2', 'trio32'), 'chip %r' % chip)
        re.compile(line)
        re.compile(want)
    noops = {f for _, _, f, _, _, _ in NEG_CONTROLS if re.fullmatch(r'A[HX]=[0-9A-F]+', f)}
    missing = [f for f in NEG_FUNCTIONS if f not in noops and f not in NEG_NOOP_OK]
    both = [f for f in NEG_NOOP_OK if f in noops]
    check(not missing, 'INT 10h functions without a no-op row or a reason: %s' % missing)
    check(not both, 'a no-op row and a reason in NEG_NOOP_OK: %s' % both)
    return '%d rows, %d functions with a no-op row' % (len(NEG_CONTROLS), len(noops))


def t_tool_whole(c: Ctx, tool: str) -> str:
    """<tool>_whole (issue #331): VALIDATE or S3TESTS run whole (no /G), as RUNTESTS.BAT runs them,
    against the same tool run one group at a time (/G, each on a fresh machine): every result line of
    the one is in the other, with the same statuses. A line that differs shows a group whose result
    depends on what an earlier group left (or a test the group runs miss)."""
    tn = tool.upper()
    com = c.tool(tn + '.COM')
    whole = tool_lines(c, com, tool, '/S', '%s-WHOLE' % tn)
    groups: dict[str, set[str]] = {}
    for g in TOOL_GROUPS[tool]:
        for name, st in tool_lines(c, com, tool, '/S /G %s' % g, '%s-WHOLE-G-%s' % (tn, g.upper())).items():
            groups.setdefault(name, set()).update(st)
    only_whole = sorted(set(whole) - set(groups))
    only_groups = sorted(set(groups) - set(whole))
    differ = sorted(n for n in set(whole) & set(groups) if whole[n] != groups[n])
    check(not (only_whole or only_groups or differ),
          '%s whole against /G: only whole %s; only in the group runs %s; statuses differ %s'
          % (tn, only_whole[:4], only_groups[:4],
             ['%s %s/%s' % (n, sorted(whole[n]), sorted(groups[n])) for n in differ[:4]]))
    return '%d lines, the same whole and by group' % len(whole)


# S3TESTS's chip groups (issue #293): the model chip each judges; on another chip the group is one SKIP
CHIP_GROUPS = {'764': ('trio64', r'Group 764: the Trio64 display FIFO M +SKIP: not a Trio64 \(chip\)'),
               '765': ('vplus', r'Group 765: the Trio64V\+ display FIFO M, Streams Processor +SKIP: not a Trio64V\+ \(chip\)')}


def chip_group_checks(c: Ctx, out: str, tl: list[tuple[str, str]], group: str, skips: int) -> str:
    """S3TESTS /G 764 or 765 alone (issue #293): on its chip FIFO M lines, none WARN or FAIL on our ROM
    (INFO for a mode the memory does not hold; on another ROM WARN 01, M above the bound, is no failed
    check: the bound takes the slowest entry cycle), and one SKIP line for the planar and text modes; on another chip the group's SKIP
    line and nothing else. Group 765 on its chip also: the 7 Streams Processor lines (issue #314), read
    from STREAMS_STB_POWER_ON, all PASS on our ROM, MM81EC = 00003000h on the first, and after them
    the INFO line of the registers without a power-on value (#325): none changed in the 6 reads; and
    the LPB line (#424), MMFF00=00000000, PASS on our ROM."""
    chip, skip = CHIP_GROUPS[group]
    fifo = [l for cat, l in tl if l.startswith('FIFO M ')]
    if Machine.chip != chip:
        check(re.search(skip, out) is not None and not fifo, 'S3TESTS /G %s on the %s model: expected only %r, got %d FIFO M lines'
              % (group, Machine.chip, skip, len(fifo)))
        return 'one SKIP: not this chip'
    check(fifo, 'S3TESTS /G %s: no FIFO M lines' % group)
    sp = [l for cat, l in tl if l.startswith('Streams ')]
    if group == '765':
        check(len(sp) == 8 and sp[0].startswith('Streams as found, in 101h') and 'MM81EC=00003000(00003000)' in sp[0]
              and re.match(STREAMS_UNDEF_RE % (0, 6), sp[7]) is not None,
              'S3TESTS /G 765: the Streams Processor lines: %s' % sp)
        sp = sp[:7]
        lpb = [l for cat, l in tl if l.startswith('LPB ')]
        check(len(lpb) == 1 and re.match(r'LPB as found, in 101h +MMFF00=00000000  ', lpb[0]) is not None,
              'S3TESTS /G 765: the LPB line: %s' % lpb)
        sp += lpb
    if b'Build reinVGA-' in c.rom:      # our ROM: the build line of its sign-on
        bad = [l for l in sp if not l.endswith('  PASS')]
        check(not bad, 'S3TESTS /G %s: Streams Processor lines not PASS on our ROM: %s' % (group, bad[:3]))
        bad = [l for l in fifo if re.search(r'  (WARN|FAIL) [0-9A-F]+$', l)]
        check(not bad, 'S3TESTS /G %s: FIFO M lines WARN or FAIL on our ROM: %s' % (group, bad[:3]))
        check('FIFO M of the planar and text modes' in out, 'S3TESTS /G %s: no SKIP line for the planar and '
              'text modes' % group)
    return '%d FIFO M lines, %d Streams lines, %d SKIP' % (len(fifo), len(sp), skips)


# Lines whose negative controls are in a test of their own (tool, line, the test)
NEG_ELSEWHERE: list[tuple[str, str, str]] = [
    ('validate', r'VBE window B', 'tool.validate.window_b_faults'),
    ('s3tests', r'VBE window B', 'tool.s3tests.window_b_faults'),
    ('s3tests', r'4F02 00(49|4B)h|AH=00 (49|4B)h|4F02 020[13]h', 'tool.s3tests.s3_mode_numbers'),
    ('s3tests', r'Streams ', 'tool.s3tests.streams_drift'),
    ('s3tests', r'LPB as found', 'tool.s3tests.lpb_on'),
]


# Lines no fault of the model can fail, with why
NEG_NONE: list[tuple[str, str, str]] = [
    ('validate', r'Banked window and LFB same memory', 'the model has no linear frame buffer'),
    ('s3tests', r'VESA 010[89A-C] ', 'the VESA text modes: S3TESTS judges their refresh prediction alone, and the '
                                     "model's refresh follows the registers as the prediction reads them; VALIDATE's "
                                     'line of each is shown to fail (AX=4F01, AX=4F02)'),
]


def neg_uncovered(tool: str, names: list[str]) -> list[str]:
    """The line names (validate_results) of a tool that no NEG_CONTROLS row, NEG_ELSEWHERE or NEG_NONE
    entry names."""
    pats = ([r[3] for r in NEG_CONTROLS if r[0] == tool] + [p for t, p, _ in NEG_ELSEWHERE if t == tool]
            + [p for t, p, _ in NEG_NONE if t == tool])
    return [n for n in names if not any(re.match(p, n) for p in pats)]


# The lines of a group run held to more than "no FAIL" (the cut-down builds of VALIDATE and S3TESTS
# that ran these parts alone judged them so until 11 December 2026): (tool, group) -> the labels of
# the lines (all lines: empty), which must be PASS or INFO, and the labels each there exactly once.
# In the mono modes a palette other than the mono formula (VALIDATE dac_mono) is a WARN 01, as IBM's
# is not published (another BIOS may load another).
STRICT_GROUPS: dict[tuple[str, str], tuple[tuple[str, ...], tuple[str, ...]]] = {
    ('validate', 'vgamodes'): ((), ()),
    ('validate', 'biosfn'): ((), ()),
    ('validate', 'bench'): ((), ()),
    ('validate', 'vesafn'): (('4F00 capabilities', '4F04 state masks', 'VBE invalid', 'VBE window B', 'VBE undefined',
                              '4F0A table', '4F10 power', '4F15 DDC', 'AH=0Eh text'),
                             ('4F00 capabilities', '4F04 state masks', 'VBE invalid', 'VBE window B', 'VBE undefined',
                              '4F0A table', '4F10 power', '4F15 DDC')),
    ('s3tests', 'vesafn'): (('VBE window B, std modes: S3', '4F10 DPMS sync control', '4F14 S3 OEM', 'DCLK VCO'),
                            ('VBE window B, std modes: S3', '4F10 DPMS sync control', '4F14 S3 OEM', 'DCLK VCO')),
}
MONO_WARN = (('Mode 07h', 'WARN 01'), ('Mode 0Fh', 'WARN 01'))


def strict_ok(tool: str, group: str, name: str, status: str) -> bool:
    """A line of a group run is as STRICT_GROUPS wants it (a line it does not name: True)."""
    rule = STRICT_GROUPS.get((tool, group))
    if rule is None or (rule[0] and not name.startswith(rule[0])):
        return True
    return status.startswith(('PASS', 'INFO')) or any(name.startswith(a) and status == b for a, b in MONO_WARN)


def strict_counts(c: Ctx, tool: str, group: str, lines: list[str]) -> None:
    """The lines STRICT_GROUPS wants once are there once; VALIDATE's vgamodes and biosfn have their
    lines (each mode line in its mode's category) and vesafn an AH=0Eh text line for each packed and
    direct colour mode the ROM offers."""
    once = STRICT_GROUPS.get((tool, group), ((), ()))[1]
    count = {n: sum(1 for l in lines if l.startswith(n)) for n in once}
    wrong = ['%s x%d' % (n, k) for n, k in count.items() if k != 1]
    check(not wrong, '%s /G %s: lines not there exactly once: %s' % (tool.upper(), group, ', '.join(wrong)))
    if tool != 'validate':
        return
    if group == 'vgamodes':
        vga = [l for l in lines if l.startswith(('Mode ', 'Text 80x50'))]
        check(len(vga) >= 15 + 6, 'only %d VGA/Mode X lines' % len(vga))
    if group == 'biosfn':
        func = [l for l in lines if l.startswith(('AH=', 'AX=', 'DAC '))]
        check(len(func) >= 35, 'only %d VGA BIOS function lines' % len(func))
    if group == 'vesafn':
        direct = tty_text_lines(lines, 'validate.vesafn')
        want = [mode for mode in vesa_supported(c.machine()) if mode in TTY_MODES]
        check(sorted(direct) == want, 'AH=0Eh text lines for %s, not the packed and direct colour modes %s'
              % (['%03Xh' % k for k in sorted(direct)], ['%03Xh' % k for k in want]))


def legacy_validate_vbe(c: Ctx, lines: list[str]) -> None:
    """The names of the former test validate_vbe (VALIDATE's VBE function lines, built alone), which
    validate.vesafn took over on 11 December 2026. The dirty side uses them, so they stay: its
    vendor_checks hook is called with the test name 'validate_vbe' and the lines of VBE function tests,
    and the 4F15h line is also the check validate_vbe.4f15, which its expectations can name alone
    (PASS or INFO; the same line is judged under validate.vesafn too)."""
    tests = [l for l in lines if l.startswith(STRICT_GROUPS[('validate', 'vesafn')][1])]
    ddc = [l.strip() for l in tests if l.startswith('4F15 DDC')]
    c.sub('validate_vbe.4f15', 'PASS' if ddc and all(l.endswith(('PASS', 'INFO')) for l in ddc) else 'FAIL',
          '; '.join(ddc) or 'no 4F15 DDC line')
    vendor_checks(c, 'validate_vbe', tests=tests)


def validate_group_run(c: Ctx, group: str, name: str, tool: str = 'validate') -> str:
    """t_validate_group at the current Machine.vram; name: the test's name after <tool>."""
    tn = tool.upper()
    com = c.tool(tn + '.COM')
    m = c.machine()
    if tool == 's3tests' and group == '765' and Machine.chip == 'vplus':
        m.attach_streams(STREAMS_STB_POWER_ON)          # the Streams Processor lines read them
    i1f = bytes(m.mem(0x7C, 4))
    r = m.run_com(com, '/S /G %s' % group, max_insn=6_000_000_000)
    c.save('%s-%s' % (tn, name.upper()), r)
    # the machine as found (src/tools/CLAUDE.md): INT 1Fh back as before the run (#288: the AX=1120h
    # test left it pointing into VALIDATE)
    check(bytes(m.mem(0x7C, 4)) == i1f, '%s left INT 1Fh at %04X:%04X, found %04X:%04X (#288)'
          % ((tn,) + struct.unpack('<HH', bytes(m.mem(0x7C, 4)))[::-1] + struct.unpack('<HH', i1f)[::-1]))
    check(r.exit and r.exit[0] == 'exit', '%s did not end: %s' % (tn, r.exit))
    out = r.stdout.decode('latin1')
    check('Passed:' in out, 'no summary line')
    # no resident program hooks INT 10h here: the environment check passes (tool.validate.environment_check)
    check(ENV_OK in out.split('Group ', 1)[0], '%s: no %r after the header' % (tn, ENV_OK))
    tl = tagged(out, tn)
    left = GROUP_SKIP.findall(out)
    check(sorted(left) == sorted(g for g in TOOL_GROUPS[tool] if g != group),
          '%s /G %s: the groups left out are %s' % (tn, group, left))
    # every FAIL, with or without a bit mask, is a failed check (WARN is not); a model limit, not
    # the BIOS: a BIOS whose engine clear the model dropped (Machine.engine_strict = False,
    # engine.skipped; engine.py runs only the rectangle fill) fails the 4F02h clear test here
    limit = []

    def ok(cat: str, name: str, status: str) -> bool:
        if (tool == 'validate' and m.engine.skipped and name.startswith('4F02 clear / D15 keep memory')
                and status == 'FAIL 0002'):
            limit.append(name)
            return True
        return not status.startswith('FAIL') and strict_ok(tool, group, name, status)
    # the SKIP lines of the groups left out are no checks of this test
    bad = validate_subs(c, tool + '.' + name, GROUP_SKIP.sub('', out), ok)
    # every line judged has a negative control (NEG_CONTROLS, issue #331)
    judged = [n for _, n, st, _ in validate_results(GROUP_SKIP.sub('', out)) if st != 'SKIP']
    un = neg_uncovered(tool, judged)
    c.sub('%s.%s.negctl' % (tool, name), 'FAIL' if un else 'PASS',
          'lines without a negative control (NEG_CONTROLS): %s' % '; '.join(un[:5]) if un else '%d lines' % len(judged))
    check(r.exit == ('exit', 0) or (r.exit == ('exit', 1) and (bad or limit)),
          '%s ended with %s, with %d checks FAIL' % (tn, r.exit, bad))
    skips = skips_counted(out, tn)
    lines = [l for _, l in tl]
    strict_counts(c, tool, group, lines)
    for cat, l in tl:                   # VALIDATE files each mode line under its mode's adapter
        mm = re.match(r'Mode ([0-9A-F]{2})h', l)
        check(tool != 'validate' or not mm or cat == mode_cat(int(mm.group(1), 16)),
              '%s: %s in category %s' % (tn, l[:12], cat))
    cks = [l for cat, l in tl if cat == 'ROM' and 'checksum' in l.lower()]
    check(len(cks) == (group == 'post' and tool == 'validate'), '%s /G %s: ROM checksum lines: %s' % (tn, group, cks))
    check(not any('ROM version' in l for _, l in tl), '%s: a ROM version line (it reads no sign-on)' % tn)
    check(not any('ROM signature' in l for _, l in tl), '%s: a ROM signature check ran (it judges no one ROM)' % tn)
    if tool == 'validate':
        # VALIDATE is chip-free (issue #253): no line in the S3 category
        s3 = [l for cat, l in tl if cat == 'S3'] + [l for l in skips if l.startswith('S3 ')]
        check(not s3, 'VALIDATE: lines in the S3 category: %s' % s3[:3])
        # the refresh of every VGA and Mode X line is predicted from the standard registers (fail
        # bit 40h): 'Hz measured/0.0' is a line the prediction left unjudged
        nopred = [l for _, l in tl if re.search(r' Hz [\d.]+/0\.0 ', l)]
        check(not nopred, 'VALIDATE: no refresh prediction on %d lines, first %r' % (len(nopred), nopred[:1]))
    if tool == 'validate' and name == 'vesafn':
        legacy_validate_vbe(c, lines)
    results = [l for cat, l in tl if l.endswith(('PASS', 'FAIL'))]
    if tool == 's3tests' and group in CHIP_GROUPS:
        return chip_group_checks(c, out, tl, group, len(skips) - len(left))
    check(results, 'no result lines')
    if group == 'pass2':
        # pass 2 sets only a VESA mode that 4F01h offers and names it: on a BIOS without a linear
        # frame buffer or the S3 mode numbers (such as a VBE 1.2 BIOS) the line names the mode it
        # fell back to
        p2 = out.split('--- Pass 2:', 1)
        after = re.findall(r' after ([0-9A-F]{4})\b', p2[1]) if len(p2) == 2 else []
        unset = sorted({a for a in after if int(a, 16) & 0x1FF not in vesa_supported(c.machine())})
        c.sub(tool + '.pass2.after_vesa', 'PASS' if len(p2) == 2 and len(after) >= 20 and not unset else 'FAIL',
              'no pass 2 section' if len(p2) != 2 else
              'only %d lines name the VESA mode set before' % len(after) if len(after) < 20 else
              'modes 4F01h does not offer: %s' % unset if unset else '%d lines' % len(after))
    return '%d results, %d SKIP%s' % (len(results), len(skips) - len(left), ', 1 model limit' if limit else '')


def t_validate_group(c: Ctx, group: str, mb: int = 0, tool: str = 'validate') -> str:
    """VALIDATE (or S3TESTS, tool), test group group alone
    (/G), on every ROM and chip (a stock BIOS, a clean ROM, ours): every other group is a SKIP line,
    the ROM checksum line is there in VALIDATE's post alone, and every check from a public source
    passes, one check each (<tool>.<group>.<category>.<check>); no test tied to one ROM runs here.
    Neither tool reads a version text (spec A ROM-8: the identification string is the ROM's own
    choice). mb: the video memory size for this run (<tool>.<group>_<mb>mb, VALIDATE_MB), else
    --vram's."""
    saved = Machine.vram
    if mb:
        Machine.vram = mb
    try:
        return validate_group_run(c, group, '%s_%dmb' % (group, mb) if mb else group, tool)
    finally:
        Machine.vram = saved


# The functions of the former tests validate_vga and validate_vbe, which ran VALIDATE's VGA parts and
# its VBE function tests built alone until 11 December 2026. The dirty side names them (its rule tables
# cite "emu t_validate_vga" and "emu t_validate_vbe" as where a rule is checked), so they stay, not as
# tests of their own: each runs the groups that took them over.
def t_validate_vga(c: Ctx) -> str:
    """VALIDATE's VGA modes, Mode X and VGA BIOS functions: validate.vgamodes and validate.biosfn."""
    return '; '.join('%s: %s' % (g, t_validate_group(c, g)) for g in ('vgamodes', 'biosfn'))


def t_validate_vbe(c: Ctx) -> str:
    """VALIDATE's VBE function tests: validate.vesafn."""
    return t_validate_group(c, 'vesafn')


def _group_test(group: str, mb: int = 0, tool: str = 'validate') -> TestFn:
    """<tool>.<group>: t_validate_group for one group (at mb MB of video memory when not 0)."""
    return lambda c: t_validate_group(c, group, mb, tool)


VALIDATE_TESTS: list[tuple[str, TestFn]] = [
    ('%s.%s' % (tool, g), _group_test(g, 0, tool)) for tool, groups in TOOL_GROUPS.items() for g in groups] + [
    ('%s.%s_%dmb' % (tool, g, mb), _group_test(g, mb, tool)) for tool in TOOL_GROUPS for g, mb in VALIDATE_MB
    if g in TOOL_GROUPS[tool]]


def neg_fault(m: Machine, fault: str, hits: list[int]) -> str:
    """Put fault (a NEG_CONTROLS fault) on machine m after POST; returns the tool arguments it adds."""
    if fault.startswith('/O'):
        hits[0] += 1
        return fault
    if fault.startswith('@'):
        NEG_FIXTURES[fault[1:]](m, hits)
        return ''
    words = fault.split()
    pat = {k.lower(): int(v, 16) for k, v in (w.split('=') for w in words if '=' in w)}
    _neg_noop(m, pat, {'ax': 0x004F} if 'ok' in words else {}, hits)
    return ''


def neg_rows(tool: str, group: str) -> list[tuple[str, str, str, str, str, str]]:
    """The rows of NEG_CONTROLS for tool and group (the _1mb runs share their group's) that run on
    this chip model."""
    return [r for r in NEG_CONTROLS if r[:2] == (tool, group) and r[5] in ('', Machine.chip)]


def t_negctl(c: Ctx, tool: str, group: str) -> str:
    """negctl.<tool>.<group>: the NEG_CONTROLS rows of one group, each fault a run of its own (/S /G
    <group>; one check per fault, negctl.<tool>.<group>.<fault>): the fault was hit, every line the
    row names is there and has the row's status. tool_summary judges each run's exit code and counts."""
    rows = neg_rows(tool, group)
    if not rows:
        raise Skip('no negative control of %s group %s on the %s model' % (tool.upper(), group, Machine.chip))
    com = c.tool(tool.upper() + '.COM')
    faults = list(dict.fromkeys(r[2] for r in rows))
    for fault in faults:
        m = c.machine()
        if tool == 's3tests' and group == '765' and Machine.chip == 'vplus':
            m.attach_streams(STREAMS_STB_POWER_ON)
        hits = [0]
        args = neg_fault(m, fault, hits)
        r = m.run_com(com, ('%s /S /G %s' % (args, group)).strip(), max_insn=6_000_000_000)
        c.save('NEG-%s-%s-%s' % (tool.upper(), group.upper(), slug(fault).upper()), r)
        res = validate_results(GROUP_SKIP.sub('', r.stdout.decode('latin1')))
        bad = [] if r.exit and r.exit[0] == 'exit' else ['%s did not end: %s' % (tool.upper(), r.exit)]
        if not hits[0]:
            bad.append('the fault was never hit')
        for _, _, _, line, want, _ in (x for x in rows if x[2] == fault):
            got = [(n, s) for _, n, s, _ in res if re.match(line, n)]
            if not got:
                bad.append('no line %r' % line)
            bad += ['%r: %s, expected %s' % (n, s, want) for n, s in got if not re.fullmatch(want, s)]
        c.sub('negctl.%s.%s.%s' % (tool, group, slug(fault)), 'FAIL' if bad else 'PASS', '; '.join(bad[:4]))
    return '%d faults, %d rows' % (len(faults), len(rows))


def _negctl_test(tool: str, group: str) -> TestFn:
    return lambda c: t_negctl(c, tool, group)


NEG_TESTS: list[tuple[str, TestFn]] = [('negctl.%s.%s' % (tool, g), _negctl_test(tool, g))
                                       for tool, groups in TOOL_GROUPS.items() for g in groups]


# the categories of VALIDATE's and S3TESTS's groups: those of their checks (tests.py TAGS); the
# negative controls run the emulator's faults, so emu, not card
GROUP_TAGS = {'validate.' + g: tags + ' card cleanroom clean' for g, tags in (
    ('post', 'rom'), ('core', 'cga ega vga'), ('vgamodes', 'mda cga ega vga'), ('biosfn', 'cga ega vga'),
    ('vesamodes', 'vbe vram'), ('vesafn', 'vbe vram'), ('bench', 'vbe vram'), ('pass2', 'vga vbe'))}
GROUP_TAGS.update({'s3tests.' + g: tags + ' card cleanroom clean' for g, tags in (
    ('post', 's3'), ('core', 's3'), ('vgamodes', 's3 vga'), ('vesamodes', 's3 vbe vram'),
    ('vesafn', 's3 vbe vram'), ('bench', 's3 vbe vram'), ('pass2', 's3 vga vbe'), ('764', 's3 vbe'),
    ('765', 's3 vbe'))})
GROUP_TAGS.update({'%s.%s_%dmb' % (tool, g, mb): GROUP_TAGS['%s.%s' % (tool, g)] for tool in TOOL_GROUPS
                   for g, mb in VALIDATE_MB if g in TOOL_GROUPS[tool]})

# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = (
    [(n, f, GROUP_TAGS[n]) for n, f in VALIDATE_TESTS] + [
        ('validate.whole', lambda c: t_tool_whole(c, 'validate'), 'rom vga vbe tools card vram cleanroom clean'),
        ('s3tests.whole', lambda c: t_tool_whole(c, 's3tests'), 'rom s3 vbe tools card vram cleanroom clean'),
        ('negctl.table', t_negctl_table, 'tools emu cleanroom clean')] +
    [(n, f, GROUP_TAGS[n[len('negctl.'):]].replace('card', 'emu')) for n, f in NEG_TESTS])
