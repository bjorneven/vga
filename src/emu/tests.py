#!/usr/bin/env python3
"""tests.py - emulator tests for the S3 Trio64-family VBIOS and the DOS tools (needs python3 and unicorn).

    python3 src/emu/tests.py --rom build/video/rein/86c764_m55.vbi [--build build] [-k name] [-v]
                                   (--chip 764p, the default)
    python3 src/emu/tests.py --rom ... --tests bios.text.tty,bios.gfx.pixel
    python3 src/emu/tests.py --rom ... -k bios.vbe.      (every test of a group: the name contains it)
    make check                     (-t clean through suite.py on the _m55 ROMs built here, 86c764_m55.vbi, and 86c765_m55.vbi for the 765 group)
    make check ROM=<image> CHIP=764x

--rom takes the 64 KB image (make vbios builds it). The tools run with /V;
their output (NAME.LOG) and debug files (NAME.DBG, VGALOG.BIN) are kept in src/emu/logs (--logs).
Run against a stock BIOS with --stock: the tests tagged patch run there too and describe it. The tools are taken from
--build (run make first). Each test prints PASS, FAIL (with the reason) or SKIP, and a test that
judges many checks (VALIDATE's lines, the modes of vgaref.inc, VGATEST's 18 tests) a line per check
below it, indented, under the check's own name (validate.vgamodes.vga.mode_03h, ref.vgatest.07, ...).
EXPECTED_FAIL names the tests and checks (fnmatch patterns) that need more than the ROM has now:
their failures report XFAIL with what they need, and one that passes XPASS. The exit code is 1 when
a test or check FAILs or XPASSes, so only a new failure, or a fix still listed there, fails the run;
the last line counts the results. On our ROM a SKIP that EXPECTED_SKIP does not list (the chip
model's, the memory size's and the tools' own SKIPs) is a FAIL too: a missing input (a tool not built,
NASM, build/fonts) does not leave a test out unseen. The emulator models the VGA/S3 registers, the card's video memory (1, 2 or 4 MB)
behind the banked A0000 window, and a virtual clock that drives the PIT, the BIOS tick and the
retrace bit (see vgaemu.py). It has no linear frame buffer (INT 15h AH=87h) and no real bus speed,
so the LFB lines and the banked write throughput stay with the hardware runs.

Groups
A test's name says what it tests: <area>.<group>.<test>. Each group lives in a module of its own,
whose header describes every test of it; testkit.py holds what the modules share.

  rom.image.*        the 32 KB image as built: header, checksum, build options     tests_rom.py
  rom.post.*         POST: chip wake-up, memory size, clocks, sign-on, warm boots   tests_rom.py
  bios.call.*        INT 10h calling convention: vector, registers, stack, BDA      tests_bios_call.py
  bios.mode.*        standard mode sets (AH=00h): modes 00h-13h, their registers    tests_bios_mode.py
  bios.text.*        text output and the cursor (AH=01h-0Eh, 13h, print screen)     tests_bios_text.py
  bios.gfx.*         pixels and text in the standard graphics modes                 tests_bios_gfx.py
  bios.font.*        AH=11h and the font tables                                     tests_bios_font.py
  bios.palette.*     default palettes, AH=10h, AH=0Bh                               tests_bios_palette.py
  bios.state.*       AH=12h, 1Ah, 1Bh, 1Ch and the save pointer table               tests_bios_state.py
  bios.vbe.*         VESA BIOS extension: 4F00h-4F08h, 4F15h, the VESA modes        tests_bios_vbe.py
  app.*              the INT 10h call sequences of real programs                    tests_app.py
  chip.*             chip data book rules the ROM keeps                             tests_chip.py
  model.*            the emulator model itself (no ROM behaviour judged)            tests_model.py
  validate.<group>   VALIDATE /G <group> on the ROM, each result line a check;      tests_tool_groups.py
  s3tests.<group>    the same for S3TESTS; validate.whole and s3tests.whole: the
  negctl.*           whole runs against the group runs; negctl.<tool>.<group>: the
                     negative controls, each line shown to fail
  tool.validate.*    VALIDATE itself (options, debug log, faults, env. check)       tests_tool_validate.py
  tool.s3tests.*     S3TESTS itself                                                 tests_tool_s3tests.py
  tool.vbeshow.*     VBESHOW, VGASHOW, EGASHOW, CGASHOW (tool.stdshow: the three)   tests_tool_viewers.py
  tool.vgalog.*      VGALOG                                                         tests_tool_vgalog.py
  tool.vgaregs.*     VGAREGS and VGAREGSW (tool.vgaregsw.*)                         tests_tool_vgaregs.py
  tool.common.*      what every tool keeps; DACDUMP, NEXTNAME, DDCREAD, RUNTESTS    tests_tool_misc.py
  ref.*              third-party test programs (IBM's VGATEST)                      tests_ref.py

The rom.* and bios.* tests of the RomTest kind call the ROM directly through a Recorder (testkit.py);
rom_test.py (make vbios-test) runs those alone.

Categories (-t, --list): see the TAGS comment below.

Options
  -t cga,vbe
    run only the tests with one of these categories (TAGS: mda cga ega vga vbe s3 rom
    patch 765 764 call tools card emu vram cleanroom clean vendor; --list shows them;
    vram = depends on the memory size; cleanroom/clean = every expected value from a public
    source or pure observation, no expectation or tolerated line from a vendor BIOS image,
    so the test may cross to the clean side (a clean-room distribution runs
    -t clean); vendor = the test carries vendor-derived material and stays on the dirty side)
  --chip 775|765|767|764|764x|764p|732
    the chip of the model by its S3 part number (default 764p, the Trio64 86C764-P)
  --rom-chip 764|765
    the profile the image was built with (src/rom/s3-trio64/<code>.inc): the tests take what
    the image does from it (testkit.rom_has) and what the hardware does from --chip. Default:
    the image's name (86c765_*.vbi), else --chip when it has a profile, else 764
  --vram 1|2|4
    the video memory size in MB (CR36 and Machine.vram: 2 the card, 4 the chip maximum,
    1 the smallest). The BIOS finds the size at POST; the model answers with the size given
    here and keeps that many megabytes behind the banked A0000 window (no LFB)
  -j N
    run N tests at a time in separate processes (make check uses every CPU); each
    process runs POST once and starts every machine from a snapshot of it (POST_CACHE)
  --tests a,b
    run these tests in this order; -x stops at the first failure
  --noop SPEC
    mutation test: INT 10h calls matching SPEC return unchanged
  --profile FILE
    per test: the INT 10h calls and the ROM bytes it executes or reads
  --call-limit N
    instructions an INT 10h call of a test may take (default 50 million)
  --coverage FILE
    records the ROM bytes all tests execute and read, for src/emu/codemap.py (test coverage); only the
    machines running the --rom image count, not those of tests that run another image
"""
import argparse, fnmatch, importlib, os, re, shutil, subprocess, sys, time
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testkit  # noqa: E402
from testkit import GROUPS, HERE, NASM, SRC, Ctx, Result, Skip, TestFn  # noqa: E402
from vgaemu import CHIP_CODES, CHIP_CR2F, Machine  # noqa: E402


# every test: its name, the test, its categories, from the modules of the groups (testkit.GROUPS)
GROUP_MODULES = [importlib.import_module(g) for g in GROUPS]
TESTS: list[tuple[str, TestFn]] = [(n, f) for mod in GROUP_MODULES for n, f, _ in mod.TESTS]
TAGS: dict[str, str] = {n: tags for mod in GROUP_MODULES for n, _, tags in mod.TESTS}
assert len(TAGS) == len(TESTS), 'a test name used twice'

# Categories of each test (tests.py -t, --list): the standard the expected values come from (mda, cga,
# ega, vga = the IBM BIOS of that adapter; vbe = VESA; s3 = the chip and its datasheet; rom = the image
# itself), patch (our changes to the BIOS; the test runs on our Trio64V+ ROM when tagged 765 too and on
# our Trio64 ROM when tagged 764), call (how the BIOS is called: registers, flags, invalid input),
# tools (our DOS tools, not the BIOS), and where it runs: card = a tool that also runs on the card,
# whose hardware log decides; emu = only in the emulator. vram: the result depends on the video
# memory size (the VESA mode list, 4F06 maximum, the mode set clear of the whole memory, the
# LFB window size in CR58); a run with --vram 4 checks these again, and VALIDATE's groups among them
# run at 1 MB as well in every run (VALIDATE_MB). The others (VGA modes and
# functions, the tools) give the same output with 2 and 4 MB.
# cleanroom / clean: every expected value comes from a public source (IBM, VESA, the data book,
# The PCI ID Repository, Microsoft's documented interfaces, the PCI 2.3 extract) or is pure observation;
# no expectation or tolerated line derives from a vendor BIOS image, so the test may cross to the
# clean side. clean is the explicit positive tag of cleanroom (kept in sync by the assert
# below): a clean-room distribution runs its tests with -t clean. vendor: the test carries
# patch expectations (tagged patch), vendor-derived tolerances or a vendor sign-on convention; the
# tests tagged vendor live in the dirty-*.py files (see the dirty-side section at the bottom of this
# file), which do not cross, and no test here is tagged both.

# The tests and checks (Ctx.sub) that are expected to fail on the current ROM level, as fnmatch
# patterns, with what they need: a FAIL they name is XFAIL, a PASS XPASS. An XPASS fails the run
# like a FAIL, so a fixed failure has its entry removed and cannot come back unseen.
EXPECTED_FAIL: dict[str, str] = {
}


# EXPECTED_FAIL entries for one chip model only (Machine.chip), merged in by main.
CHIP_EXPECTED_FAIL: dict[str, dict[str, str]] = {
    chip: {'bios.vbe.ddc': 'VBE/DDC 4F15h on the %s model: 86c765_*.vbi reads the EDID on the Trio64V+ only and on any '
                      'other chip answers as a board without DDC lines (VBE-84, vga/vbe/ddc.inc); the Trio64V2 gets '
                      'its own image (POST-51, issue #260)' % name}
    for chip, name in (('v2', 'Trio64V2'), ('uvplus', 'Trio64UV+'))
}


# The fail bits an EXPECTED_FAIL entry of a VALIDATE result line covers: such a line that fails
# another bit as well ("FAIL 00C4" where 00C0 is covered) stays a FAIL, so one entry for every VESA
# mode line hides no new failure of any of them. 4F06h and 4F07h (bits 40h, 80h) are in the ROM, and
# VALIDATE runs its 4F09h check only on a VBE 2.0 BIOS.
EXPECTED_BITS: dict[str, int] = {
}


# The SKIPs a run on our ROM may give, as fnmatch patterns over "<test or check>: <reason>", each with
# why. On our ROM (its image has reinVGA) any other SKIP is a FAIL (issue #331): a test left out
# because an input is missing (a tool not built, NASM, build/fonts, a file of the checkout) or because
# the ROM lost what the test needs would otherwise pass unseen; rom.image.mclk_build skipped in CI for want of
# the fonts. The list covers both images on every --chip and --vram (a sweep of 8 December 2026). On
# another ROM (--stock, the dirty side's) a SKIP describes that BIOS and is not judged.
EXPECTED_SKIP = {
    # the chip model (--chip): a rule, a register or a device of other chips
    'chip.v2_write_rules: Trio64V2 rules (--chip 775)': 'the Trio64V2 rules',
    'chip.v2_subsystem_id: Trio64V2 PCI rule V2-PCI-1 (--chip 775)': 'the Trio64V2 rules',
    'chip.engine_init: Trio64V+ family rule (--chip 765, 767 or 775)': 'the Trio64V+ family rules',
    'chip.engine_two_step: Trio64V+ family rule (--chip 765, 767 or 775)': 'the Trio64V+ family rules',
    'model.sr8_readback: Trio64 SR8 readback (--chip 764, 764x or 764p)': 'the Trio64 rules',
    'tool.s3tests.mclk_board: the board policy is for the Trio64 (--chip 764, 764x or 764p)': 'the Trio64 rules',
    'tool.s3tests.cr54_reserved: group 764 is the Trio64 FIFO M (--chip 764, 764x or 764p)': 'the Trio64 rules',
    'tool.s3tests.chip_id: the * model is no PCI device 8811h': 'S3TESTS without the chip it knows needs a model '
                                                                'with the Trio64 PCI ID',
    'chip.streams_kept: no Streams Processor on the * model': 'the Streams Processor is the Trio64V+ family\'s',
    'tool.s3tests.streams_drift: no Streams Processor lines on the * model (group 765)': 'group 765 is the Trio64V+\'s',
    'tool.s3tests.streams_none: no Streams Processor lines on the * model (group 765)': 'group 765 is the Trio64V+\'s',
    'tool.s3tests.lpb_on: no Streams Processor lines on the * model (group 765)': 'group 765 is the Trio64V+\'s',
    'bios.vbe.ddc: no serial port register MMFF20 on the * model *': 'DDC through MMFF20 is the Trio64V+ family\'s; '
                                                                     'the other DDC lines are not modelled',
    'bios.vbe.ddc_faults: the image has no VBE/DDC (its profile: HAS_DDC = 0)*': 'the DDC paths of an image '
                                                                                 'whose profile has HAS_DDC',
    'tool.vgaregs.pci_devices: no extra PCI device for the * model': 'the model has a second PCI function only on some chips',
    'bios.mode.cr66_enh_off: the image does not clear CR66 bit 0 (its profile: HAS_CR66_ENH = 0*':
        'CR66 bit 0 in a VGA mode set is the Trio64V+ image\'s (MODE-163)',
    # the tools' own SKIP lines for another chip (src/tools/CLAUDE.md: a SKIP, not a silent gap)
    's3tests.*.group_764_the_trio64_display_fifo_m: not a Trio64 (chip)': 'S3TESTS group 764 on another chip',
    's3tests.*.group_765_the_trio64v_display_fifo_m_streams_processor: not a Trio64V+ (chip)':
        'S3TESTS group 765 on another chip',
    's3tests.post.s3.pci_subsystem_id_rom_40h_cr81_84: CR81-CR84 are Trio64V2 registers': 'a Trio64V2 rule',
    's3tests.post.s3.sr1a_bit_4_fctd_set_at_post: SR1A is a Trio64V2 register': 'a Trio64V2 rule',
    's3tests.vesamodes*.standard_modes_listed_trio64v2_rule: a Trio64V2 rule': 'a Trio64V2 rule',
    's3tests.vesamodes*.vesa_lines_rules_of_other_chips: *': 'the VESA mode registers of the chips this is not',
    # the negative controls of the chip groups (NEG_CONTROLS) run on their chip alone
    'negctl.s3tests.764: no negative control of S3TESTS group 764 on the * model': 'group 764 is the Trio64\'s',
    'negctl.s3tests.765: no negative control of S3TESTS group 765 on the * model': 'group 765 is the Trio64V+\'s',
    # the tools' own SKIP lines by design or for the memory size
    's3tests.*.fifo_m_of_the_planar_and_text_modes: the VGA memory path, not this bound':
        'the FIFO M bound is for the packed and direct colour modes',
    '*.planar_102h_pages*: no page past 256 KB/plane (4F00)': '102h has no second page with 1 MB',
    's3tests.post.s3.memory_above_totalmemory_post_sizing: no larger size on this chip and memory':
        'no larger size to probe: 4 MB, or 2 MB of EDO memory on a Trio64 (T64-MEM-3)',
    # what the ROM does not have yet
    'validate.vesafn*.banked_window_and_lfb_same_memory: no linear frame buffer in 101h (4F01)':
        'no linear frame buffer (issue #224)',
}

# rough run times (s, 2 MB) to start the long tests first when they run in parallel
DURATION = {'validate.vgamodes': 50, 'validate.biosfn': 40, 'validate.vesamodes': 50, 'validate.vesafn': 40,
            'validate.pass2': 50, 'validate.bench': 20, 'validate.core': 10, 's3tests.vesamodes': 50,
            's3tests.vesafn': 60, 's3tests.pass2': 20, 's3tests.vgamodes': 10,
            'tool.validate.group_option': 20, 'tool.validate.debug_log': 40, 'tool.validate.pass2_faults': 120,
            'tool.validate.environment_check': 40, 'tool.validate.window_b_faults': 10,
            'tool.s3tests.debug_log': 30, 'tool.s3tests.chip_id': 30,
            'tool.s3tests.engine_fill': 10, 'tool.s3tests.mclk_board': 30, 'tool.s3tests.cr54_reserved': 10,
            'tool.vbeshow.run': 60, 'tool.vgashow.run': 60, 'tool.egashow.run': 60, 'tool.cgashow.run': 60,
            'tool.stdshow.picture': 60, 'ref.vgatest': 40}


def base_only(c: Ctx, name: str, msg: str) -> int:
    """The number of failure lines when every one is a known failure of the base BIOS of our Trio64V+
    or Trio64 ROM, else 0. Clean default: 0 - the known-base tables (VPLUS_BASE, T64_BASE) are
    dirty-side and live in dirty-expect.py, which overrides this when the dirty-*.py files
    are present."""
    return 0


def base_label(c: Ctx) -> str:
    """The name printed for the base BIOS whose known failure lines a test passes with (when
    base_only > 0). Clean default: generic; the vendor-BIOS names live in dirty-expect.py."""
    return 'the base BIOS'


def skip_reason(c: Ctx, name: str, tags: list[str]) -> str | None:
    """A reason to skip test name on this ROM, or None. Clean default: none."""
    return None


def describe_rom(c: Ctx) -> None:
    """A note printed before the run about the ROM under test. Clean default: none."""


# --stock: read by the dirty-side hooks (the tests tagged patch also run on a ROM that is not ours)
STOCK = False


# our ROM is under test (main): a SKIP must be listed in EXPECTED_SKIP (judge)
SKIP_STRICT = False


def expected(name: str) -> str | None:
    """The reason in EXPECTED_FAIL whose fnmatch pattern names this test or check, or None."""
    for pat, why in EXPECTED_FAIL.items():
        if fnmatch.fnmatchcase(name, pat):
            return why
    return None


def judge(name: str, status: str, detail: str) -> Result:
    """A result against EXPECTED_FAIL: a FAIL it names is XFAIL, a PASS it names XPASS; a FAIL whose
    VALIDATE bit mask has a bit EXPECTED_BITS does not cover stays a FAIL. On our ROM (SKIP_STRICT) a
    SKIP that EXPECTED_SKIP does not list is a FAIL."""
    if status == 'SKIP':
        listed = any(fnmatch.fnmatchcase('%s: %s' % (name, detail), pat) for pat in EXPECTED_SKIP)
        if SKIP_STRICT and not listed:
            return name, 'FAIL', 'unexpected SKIP: %s (not in EXPECTED_SKIP)' % detail
        return name, status, detail
    why = expected(name)
    if why and status == 'FAIL':
        cover = next((b for pat, b in EXPECTED_BITS.items() if fnmatch.fnmatchcase(name, pat)), None)
        mm = re.search(r'\bFAIL ([0-9A-F]{4})\b', detail)
        if cover is not None and mm and int(mm.group(1), 16) & ~cover:
            return name, 'FAIL', '%s (fail bits %04X: only %04X expected, %s)' % (
                detail, int(mm.group(1), 16), cover, why)
        return name, 'XFAIL', '%s: %s' % (why, detail)
    if why and status == 'PASS':
        return name, 'XPASS', 'passes now, remove its EXPECTED_FAIL entry (%s)' % why
    return name, status, detail


def run_test(c: Ctx, name: str, fn: TestFn, verbose: bool) -> tuple[list[Result], float]:
    """One test: returns its results, [(name, status, detail)]: the test's own, then its checks
    (Ctx.sub), each judged against EXPECTED_FAIL; and the seconds it took."""
    t0 = time.time()
    c.subs = []
    Machine.pll_bad = []
    try:
        tags = TAGS[name].split()
        why = skip_reason(c, name, tags)
        if why:
            raise Skip(why)
        note = fn(c)
        res = judge(name, 'PASS', note or '')
    except Skip as e:
        res = judge(name, 'SKIP', str(e))
    except Exception as e:  # noqa: BLE001 - report every kind of failure as a test result
        n = base_only(c, name, str(e))
        if n:
            res = (name, 'PASS', '%d line%s as in %s' % (n, 's' if n > 1 else '', base_label(c)))
        else:
            res = judge(name, 'FAIL', str(e) or type(e).__name__)
        if verbose:
            import traceback
            traceback.print_exc()
    if Machine.pll_bad:                 # an invalid DCLK PLL load anywhere in the test (#320)
        c.subs.append(('%s pll_load' % name, 'FAIL', '%d: %s' % (len(Machine.pll_bad),
                                                                   '; '.join(Machine.pll_bad[:3]))))
    return [res] + [judge(*r) for r in c.subs], time.time() - t0


def result_text(res: list[Result], dt: float) -> str:
    """The printed result of one test, after its name: the test's status and detail with its time,
    then a line per check."""
    _, status, detail = res[0]
    first, _, rest = detail.partition('\n')
    out = '%-5s %-54s %5.0fs' % (status, first, dt) + ('\n' + rest if rest else '')
    for rname, status, detail in res[1:]:
        out += '\n  %-48s %-5s %s' % (rname, status, detail)
    return out


COUNTED = ('PASS', 'FAIL', 'XFAIL', 'XPASS', 'SKIP')


def _worker(args: tuple[Ctx, str, bool]) -> tuple[str, list[Result], float, int]:
    c, name, verbose = args
    print('%-*s started' % (NAME_W, name), flush=True)
    res, dt = run_test(c, name, dict(TESTS)[name], verbose)
    return name, res, dt, Machine.noop_hits


def run_parallel(c: Ctx, tests: list[tuple[str, TestFn]], a: argparse.Namespace, counts: dict[str, int]) -> None:
    """Run the tests in a.j processes (fork: the Machine settings are inherited), the long ones
    first; prints each result when it is done and adds it to counts."""
    import multiprocessing
    order = sorted(tests, key=lambda t: -DURATION.get(t[0], 5))
    hits = 0
    ctx = multiprocessing.get_context('fork')
    with ctx.Pool(a.j) as pool:
        for name, res, dt, h in pool.imap_unordered(_worker, [(c, n, a.v) for n, _ in order]):
            hits += h
            for r in res:
                counts[r[1]] += 1
            print('%-*s %s' % (NAME_W, name, result_text(res, dt)), flush=True)
            if a.x and (counts['FAIL'] or counts['XPASS']):
                pool.terminate()
                break
    if a.noop:
        print('noop: %d INT 10h calls matched %s' % (hits, a.noop))


# The tests and expectations that derive from a reference or patched ROM live in dirty-*.py files in
# this folder and do not cross to the clean side. Each is executed here in this namespace, and its
# DIRTY_TESTS/DIRTY_TAGS/DIRTY_DURATION/DIRTY_EXPECTED_FAIL (and DIRTY_EXPECTED_SKIP) merge into ours; dirty-expect.py also
# overrides base_only above. A copy of src/emu/ without the dirty-*.py files runs the clean set standalone.
# The fragments see every name of testkit and of the group modules here, as when they were all in this
# file, and their identify_rom and vendor_checks go to testkit.HOOKS, where the tests call them.
import glob as _glob

for _mod in [testkit] + GROUP_MODULES:
    globals().update({_k: _v for _k, _v in vars(_mod).items() if not _k.startswith('__') and _k not in globals()})
for _f in sorted(_glob.glob(os.path.join(HERE, 'dirty-*.py'))):
    _src = open(_f).read()
    if 'DIRTY_TESTS' not in _src and 'def base_only' not in _src:
        continue                      # a standalone dirty tool (dirty-refcompare.py, dirty-similarity.py),
                                      # run as a script, not a test fragment
    exec(compile(_src, _f, 'exec'), globals())
    _g = globals()                    # the fragment's names, which mypy cannot see
    if 'DIRTY_TESTS' in _g:
        TESTS += _g.pop('DIRTY_TESTS')
        TAGS.update(_g.pop('DIRTY_TAGS'))
        DURATION.update(_g.pop('DIRTY_DURATION'))
        EXPECTED_FAIL.update(_g.pop('DIRTY_EXPECTED_FAIL'))
        EXPECTED_SKIP.update(_g.pop('DIRTY_EXPECTED_SKIP', {}))
if globals()['identify_rom'] is not testkit.identify_rom:
    testkit.HOOKS['identify_rom'] = globals()['identify_rom']
if globals()['vendor_checks'] is not testkit.vendor_checks:
    testkit.HOOKS['vendor_checks'] = globals()['vendor_checks']
# the width of the name column of the results and --list
NAME_W = max(len(n) for n, _ in TESTS)


# tag invariants: clean and vendor exclude each other, and every cleanroom-tagged test is
# tagged clean too, so -t clean selects exactly the crossing set
for _n, _tags in TAGS.items():
    _s = set(_tags.split())
    assert not ('clean' in _s and 'vendor' in _s), '%s is tagged both clean and vendor' % _n
    if 'cleanroom' in _s:
        assert 'clean' in _s, '%s is tagged cleanroom but not clean' % _n




def summary(counts: dict[str, int], logs: str) -> None:
    """The last line: the results of the tests and their checks. A FAIL or an XPASS fails the run
    (exit code 1), so only a new failure, or a fixed one still listed in EXPECTED_FAIL, does."""
    print('%d passed, %d failed, %d expected failures, %d unexpected passes, %d skipped; '
          'tool output and /V debug logs in %s'
          % (counts['PASS'], counts['FAIL'], counts['XFAIL'], counts['XPASS'], counts['SKIP'], logs))


def hexbyte(t: str) -> int:
    """An argparse type: a byte in hex, 00 to FF."""
    v = int(t, 16)
    if not 0 <= v <= 0xFF:
        raise argparse.ArgumentTypeError('%s is not a byte in hex (00 to FF)' % t)
    return v


def make_parser() -> argparse.ArgumentParser:
    """The command line of main()."""
    ap = argparse.ArgumentParser(description='emulator tests for the S3 Trio64-family VBIOS and the DOS tools')
    ap.add_argument('--rom', required=True, help='64 KB VBIOS image')
    ap.add_argument('--build', default=os.path.join(SRC, 'build'), help='folder with the built .COM files')
    ap.add_argument('--nasm', default=NASM, help='NASM 3.02, executable or path, for the tests that assemble code '
                    '(default: $NASM, else nasm/nasm-3.02/nasm when unpacked, else nasm on the PATH)')
    ap.add_argument('-k', default='', help='run only tests whose name contains this text')
    ap.add_argument('-t', default='', help='run only tests with one of these categories (comma list: mda, cga, '
                    'ega, vga, vbe, s3, rom, patch, call, tools, card, emu, vram, cleanroom, clean, vendor)')
    ap.add_argument('--list', action='store_true', help='list the tests with their categories')
    ap.add_argument('-v', action='store_true', help='print tracebacks')
    ap.add_argument('--logs', default=os.path.join(HERE, 'logs'),
                    help='folder for the tool output and /V debug files (default src/emu/logs)')
    ap.add_argument('--coverage', metavar='FILE',
                    help='record which ROM bytes the tests execute and read into FILE, all machines running the --rom '
                         'image together (those running another image are left out) '
                         '(32 KB of code flags, then 32 KB of data flags, for src/emu/codemap.py)')
    ap.add_argument('--tests', default='', help='comma list: run these tests in this order (default all)')
    ap.add_argument('--skip', default='', help='comma list: leave these tests out (CI runs the longest ones in a '
                    'job of their own)')
    ap.add_argument('-x', action='store_true', help='stop at the first failure')
    ap.add_argument('--stock', action='store_true', help='run the tests tagged patch on a ROM that is not ours '
                    '(a stock BIOS) too: failures are expected, the logs describe that BIOS')
    ap.add_argument('--noop', default='', metavar='SPEC',
                    help='mutation test: INT 10h calls matching SPEC do nothing, e.g. "ah=06" or '
                         '"ax=4F14,bl=02" (hex values; several patterns separated by ";")')
    ap.add_argument('--calls', metavar='FILE', help='write every distinct INT 10h call after POST (AX BX DL, '
                    'hex, one per line) to FILE (which functions the tests call)')
    ap.add_argument('--profile', metavar='FILE', help='write per test the INT 10h calls and the ROM bytes of the '
                    'lower 32 KB it executes or reads to FILE (JSON, which tests can see a change)')
    ap.add_argument('--call-limit', type=int, default=Machine.call_limit,
                    help='instructions an INT 10h call of a test may take before it counts as a hang (default %d; '
                         'the 4F15h EDID read of the windows test has its own 200 million)' % Machine.call_limit)
    ap.add_argument('-j', type=int, default=1, metavar='N',
                    help='run N tests at a time, each in its own process (default 1; not with --coverage, '
                         '--profile or --calls). Each test prints a line when it starts and its result when done')
    ap.add_argument('--chip', choices=sorted(CHIP_CODES), default='764p',
                    help='the chip the model is, by its S3 part number (vgaemu.CHIP_CODES): 775 = Trio64V2/DX, '
                         '765 = Trio64V+, 767 = Trio64UV+, 764 (764x, 764p) = Trio64 (764p the default), 732 = Trio32; ID registers, '
                         'PCI device and the PLL post divider follow it')
    ap.add_argument('--rom-chip', choices=testkit.chips.codes(),
                    help='the profile the image was built with (src/rom/s3-trio64/<code>.inc), what the image '
                         'does; default: from its name, 86c<code>.vbi, else --chip when it has a profile, else 764')
    ap.add_argument('--vram', type=int, choices=(1, 2, 4), default=2,
                    help='video memory size in MB (CR36 bits 7-5 after POST, and the size of Machine.vram): '
                         '2 (the card, default), 4 (the maximum of every Trio64-family chip but the Trio32; on '
                         'the Trio64 a run by hand only, as no 4 MB Trio64 card was built and make check and '
                         'CI stop at 2 MB there) '
                         'or 1 (the smallest configuration of every chip); seen through the banked A0000 '
                         'window (no LFB)')
    ap.add_argument('--cr2f', type=hexbyte, metavar='HH',
                    help="CR2F (chip revision) of the model in hex, in place of the chip's value (40h on the "
                         "Trio64V+, the data book's); the PCI revision follows it unless --pci-rev is given. "
                         'suite.py runs the tests of REV_GROUPS again with 54 and with 41 --pci-rev 40, the '
                         "project's two Trio64V+ boards (spec A POST-44)")
    ap.add_argument('--pci-rev', type=hexbyte, metavar='HH',
                    help='PCI revision ID (configuration 08h) of the model in hex; default: --cr2f when given, '
                         "else the chip's CR2F")
    return ap


COV_OTHER = [0]            # --coverage: the machines left out, as they run another image than --rom


def install_recorders(a: argparse.Namespace, prof: dict[str, dict[str, Any]], cur: list[str],
                      covs: list[tuple[bytearray, bytearray]]) -> None:
    """--profile, --calls, --noop and --coverage: what every Machine of the run records or skips."""
    if a.profile:
        init0 = Machine.__init__

        def init_prof(self: Machine, *args: Any, **kw: Any) -> None:
            init0(self, *args, **kw)
            prof.setdefault(cur[0], {'cov': [], 'calls': set()})['cov'].append(self.track_coverage())
        setattr(Machine, '__init__', init_prof)
        Machine.calls = set()
    if a.calls:
        Machine.calls = set()
    if a.noop:
        Machine.noop = [{k.strip().lower(): int(v, 16) for k, v in (f.split('=') for f in pat.split(','))}
                        for pat in a.noop.split(';')]
    if a.coverage:
        init = Machine.__init__
        with open(a.rom, 'rb') as f:
            image = f.read(0x8000)

        def init_cov(self: Machine, *args: Any, **kw: Any) -> None:
            """Only the machines that run the --rom image: some tests run other images (the MCLK
            variants, the hang ROM, the other chip's image) whose bytes are laid out differently."""
            init(self, *args, **kw)
            if bytes(self.rom[:0x8000]) == image:
                covs.append(self.track_coverage())
            else:
                COV_OTHER[0] += 1
        setattr(Machine, '__init__', init_cov)


def write_profile(path: str, prof: dict[str, dict[str, Any]]) -> None:
    """--profile FILE: per test its INT 10h calls and the runs of ROM bytes it executed or read (JSON)."""
    import json
    out = {}
    for name, d in prof.items():
        touched = bytearray(0x8000)
        for cc, dd in d['cov']:
            for i in range(0x8000):
                if cc[i] or dd[i]:
                    touched[i] = 1
        runs, i = [], 0
        while i < 0x8000:
            if touched[i]:
                j = i
                while j < 0x8000 and touched[j]:
                    j += 1
                runs.append([i, j - 1])
                i = j
            else:
                i += 1
        out[name] = {'calls': sorted(d['calls']), 'rom': runs}
    with open(path, 'w') as f:
        json.dump(out, f)


def write_coverage(path: str, covs: list[tuple[bytearray, bytearray]]) -> None:
    """--coverage FILE: the ROM bytes all machines executed, then those they read (src/emu/codemap.py)."""
    code, data = bytearray(0x8000), bytearray(0x8000)
    for cc, dd in covs:
        for i in range(0x8000):
            code[i] |= cc[i]
            data[i] |= dd[i]
    open(path, 'wb').write(bytes(code) + bytes(data))
    print('coverage of %d machines in %s: %d bytes executed, %d read as data (%d machines running another '
          'image left out)' % (len(covs), path, sum(b & 1 for b in code), sum(data), COV_OTHER[0]))


def main() -> None:
    ap = make_parser()
    a = ap.parse_args()
    if CHIP_CODES[a.chip] == 'trio32' and a.vram == 4:
        ap.error('--vram 4: the Trio32 takes at most 2 MB (CR36 bits 7-5 = 000b is reserved on it)')
    Machine.vram = a.vram
    Machine.chip = CHIP_CODES[a.chip]
    Machine.cr2f = CHIP_CR2F.get(a.chip) if a.cr2f is None else a.cr2f
    Machine.pci_rev = a.pci_rev if a.pci_rev is not None else a.cr2f
    testkit.ROM_PROFILE = testkit.chips.load(testkit.rom_chip(a.rom_chip, a.rom, a.chip))
    EXPECTED_FAIL.update(CHIP_EXPECTED_FAIL.get(Machine.chip, {}))
    assert set(TAGS) == {n for n, _ in TESTS}, 'TAGS and TESTS differ'
    if a.list:
        for n, _ in TESTS:
            print('%-*s %s' % (NAME_W, n, TAGS[n]))
        return
    Machine.call_limit = a.call_limit
    prof: dict[str, dict[str, Any]] = {}
    cur = ['']
    covs: list[tuple[bytearray, bytearray]] = []
    install_recorders(a, prof, cur, covs)
    testkit.NASM = nasm = os.path.abspath(a.nasm) if os.sep in a.nasm or '/' in a.nasm else a.nasm
    if shutil.which(nasm):              # without an assembler the tests that need one SKIP
        ver = subprocess.run([nasm, '-v'], capture_output=True, text=True).stdout.strip()
        if not re.search(r'version 3\.02\b', ver):
            ap.error('NASM 3.02 needed (--nasm), %s is: %s' % (nasm, ver or 'no version'))
    c = Ctx(a.rom, a.build, a.v, a.logs)
    testkit.set_image_mclk(c.rom)           # FIFO_M for the MCLK the image loads (86c764_m50/_m55.vbi)
    testkit.POST_CACHE_OFF = bool(a.profile or a.calls or a.noop)
    counts = dict.fromkeys(COUNTED, 0)          # the results of the tests and their checks
    tests = TESTS
    if a.tests:
        byname = dict(TESTS)
        tests = [(t, byname[t]) for t in a.tests.split(',')]
    tests = [(n, f) for n, f in tests if a.k in n and (not a.t or set(a.t.split(',')) & set(TAGS[n].split()))
             and n not in a.skip.split(',')]
    global STOCK, SKIP_STRICT
    STOCK = a.stock
    SKIP_STRICT = b'reinVGA' in c.rom
    describe_rom(c)

    if a.j > 1 and not (a.coverage or a.profile or a.calls):
        if not testkit.POST_CACHE_OFF:
            c.machine()                     # prime the POST cache; the forked workers inherit it
        run_parallel(c, tests, a, counts)
        summary(counts, a.logs)
        sys.exit(1 if counts['FAIL'] or counts['XPASS'] else 0)
    for name, fn in tests:
        if a.x and (counts['FAIL'] or counts['XPASS']):
            break
        cur[0] = name
        if a.profile:
            Machine.calls = prof.setdefault(name, {'cov': [], 'calls': set()})['calls']
        print('%-*s ' % (NAME_W, name), end='', flush=True)       # the test that is running now
        res, dt = run_test(c, name, fn, a.v)
        for r in res:
            counts[r[1]] += 1
        print(result_text(res, dt), flush=True)
    summary(counts, a.logs)
    if a.calls:
        with open(a.calls, 'w') as f:
            for ax, bx, dl in sorted(Machine.calls or ()):
                f.write('%04X %04X %02X\n' % (ax, bx, dl))
    if a.noop:
        print('noop: %d INT 10h calls matched %s' % (Machine.noop_hits, a.noop))
    if a.profile:
        write_profile(a.profile, prof)
    if a.coverage:
        write_coverage(a.coverage, covs)
    sys.exit(1 if counts['FAIL'] or counts['XPASS'] else 0)


if __name__ == '__main__':
    main()
