#!/usr/bin/env python3
"""suite.py - the emulator suite as CI runs it: the tests split over several emulator processes, run
side by side, then one result from all of them.

    python3 src/emu/suite.py --out emu-logs [--at-once N] [--rom765 IMAGE] [--domain vga|vbe|tools] [--part K/N] -- <tests.py arguments>

--domain runs the tests of one domain alone (DOMAINS below; CI runs one job per domain), each process
with only its tests of that domain; without it every test runs. --part K/N runs part K of N of the
processes, split by their time (SECONDS): each process, slowest first, goes to the part with the
least time so far, so the N parts together run every process once (CI runs the vga domain as two
jobs, --part 1/2 and 2/2, each about as long as the vbe and tools jobs).

The tests.py arguments (--rom, --chip, --build, --nasm, ...) go to every process. The processes:
each VALIDATE and S3TESTS group (tests.py validate.<tag> and s3tests.<tag>, /G <tag>) as "tests.py
--tests validate.<tag>" (s3tests.<tag>);
each part of REST_PARTS (the slow tests outside the groups, the longest alone) as "tests.py --tests <its
tests>"; each group of CHIP_GROUPS (764, 765), the tests whose result depends on the chip model, as "tests.py
--tests <its tests> --chip <its chip>"; and "rest", every other test, as "tests.py --skip <all of
those>", so a test that is new or renamed still runs there. There is one tested image per chip, 86c764_m55.vbi
(--rom) and 86c765_m55.vbi (--rom765, the same source with VBE/DDC, build.py --chip 765); every other
test runs once, with --rom on the model --chip names (764p, the default), the Trio64-only tests in
the 764 group, and only the 765 groups run on the Trio64V+ model, with the --rom765 image when given
(else --rom): 765, the tests whose result depends on the chip; 765_rom and 765_tools, the tests that
run the ROM's code (POST, INT 10h, VBE, the modes) alone and through VALIDATE and S3TESTS, since the
86c765_*.vbi code is at other addresses than 86c764_*.vbi's. Each group of VRAM_GROUPS (764_1mb, 765_1mb, 764_4mb, 765_4mb)
runs the tests whose result depends on the memory size once more, with --vram 1 or 4, on its chip. Each group of REV_GROUPS
(765_cr2f54, 765_cr2f41) runs the tests whose result may depend on the Trio64V+'s revision once more,
with --cr2f (and --pci-rev) of one of the project's two boards. At most --at-once processes run at a time (default: the number of
cores, 4 on a four-core machine), each with tests.py -j 1; a process that ends lets the next one start
at once. They start the slowest first (SECONDS), so that a long one does not start last and hold up
the end. Each process writes its own output, <out>/<name>.txt (stdout and stderr), and its tool
logs to <out>/<name>/ (tests.py --logs).

With --coverage DIR each process records the ROM bytes its tests execute on its own image
(tests.py --coverage DIR/<process>.cov), and at the end the files of each image are merged into
DIR/<image name>.cov, for src/emu/codemap.py (make coverage, CI.md "Coverage").

When all have ended, the outputs are printed one after the other, then the combined summary line,
in tests.py's form (the counts added up), so the result lines and the last line read as one
tests.py run. Above that line a table has the counts of each process (each group), so a run whose
failures are all in one group (765, say) shows it at a glance. The exit code is 1 when a process found a FAIL or an XPASS, ended without its
summary line (a crash) or with an exit code other than 0 or 1, else 0.
"""
import argparse, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS_PY = os.path.join(HERE, 'tests.py')
SUMMARY = re.compile(r'^(\d+) passed, (\d+) failed, (\d+) expected failures, (\d+) unexpected passes, '
                     r'(\d+) skipped;', re.M)
# The slow tests outside the VALIDATE groups, in processes of their own, the longest alone, so that no
# process holds up the end of the run while the others are done (a process takes about 1 s to start);
# each name is used only when tests.py --list has it (a chip can leave a test out).
REST_PARTS = {
    'tool.validate.dac_retry': ('tool.validate.dac_retry',),            # whole VALIDATE runs, one a process
    'tool.validate.pass2_faults': ('tool.validate.pass2_faults',),
    'rom.post.signon_timing': ('rom.post.signon_timing',),             # the sign-on's hold at each MCLK
    'rom.image.cr68_build': ('rom.image.cr68_build',),                 # its own ROMs, 30 POSTs
    'validate_runs': ('tool.common.summary', 'tool.validate.group_option', 'tool.validate.debug_log'),  # the other VALIDATE runs
    's3tests_runs': ('tool.s3tests.chip_id', 'tool.s3tests.debug_log', 'tool.s3tests.window_b_faults', 'tool.s3tests.quick'),  # and S3TESTS runs
    'ref.vgatest': ('ref.vgatest',),                                   # IBM's VGATEST
    'tool.vgalog.program_trace': ('tool.vgalog.program_trace',),                 # VGALOG's POST trace
    'tool.vbeshow.run': ('tool.vbeshow.run', 'tool.vgalog.trace', 'tool.vbeshow.picture'),     # the other long tool runs
    'vbe_rom': ('bios.vbe.modes', 'rom.post.signon_chips', 'rom.post.memsize', 'tool.vgashow.run'),
    'stdshow': ('tool.cgashow.run', 'tool.egashow.run', 'tool.stdshow.picture'),              # CGASHOW and EGASHOW /R, the bars
    # the negative controls of the VALIDATE and S3TESTS lines (tests.py NEG_CONTROLS, issue #331): a
    # run of the group for each fault
    'negctl_vgamodes': ('negctl.validate.vgamodes',),
    'negctl_biosfn': ('negctl.validate.biosfn', 'negctl.validate.vesamodes', 'negctl.validate.vesafn'),
    'negctl_runs': ('negctl.validate.core', 'negctl.validate.pass2', 'negctl.validate.post', 'negctl.validate.bench',
                    'negctl.table', 'negctl.s3tests.post', 'negctl.s3tests.core', 'negctl.s3tests.vgamodes',
                    'negctl.s3tests.vesamodes', 'negctl.s3tests.vesafn', 'negctl.s3tests.bench',
                    'negctl.s3tests.pass2', 'negctl.s3tests.764'),
}
# The tests whose result depends on the chip model, in a group (a process) of their own that runs
# them with --chip <chip> (CI's 764p and 765 runs of the whole suite differed in these alone, run
# 46251253971): 'only' runs on that model alone, so the other processes leave it out; 'also' runs
# on the --chip model as well. 764: the Trio64-only tests, the SR8 readback of bits 7-4 (T64-REG-1, #455)
# the MCLK board policy and the reserved CR54 bits of S3TESTS's group 764 (#311), which SKIP on another chip. 765: chip.engine_init (its first engine
# commands are a Trio64V+ family rule, it SKIPs on a Trio64) and bios.vbe.ddc_faults (86c765_*.vbi's DDC paths) alone; also the code each tool reports
# (NEXTNAME), the SR8 lock, the S3 locks a viewer leaves (tool.common.locks_kept) and the CR6F reads of the tools (tool.common.no_cr6f_read), the extra PCI devices (VGAREGS), the Trio64V+ CR66 rules of S3TESTS's
# VESA modes (VALIDATE's VESA modes, chip-free, as a cross-check), S3_MCLK's report of the chip and memory type (tool.s3_mclk.run), PROFILER's board profile (tool.profiler.run), the sign-on and the memory sizing (1-cycle EDO, POST-44, POST-47),
# the display FIFO M of the Trio64V+ (bios.vbe.fifo_m, S3TESTS's group 765, issues #293, #364), and the
# Streams Processor registers after POST and the mode sets (chip.streams_kept, issues #314, #364), and
# S3TESTS's lines when one of them changes between reads (tool.s3tests.streams_drift, #325) or nothing
# answers at the new MMIO (tool.s3tests.streams_none, #316), the LPB on (tool.s3tests.lpb_on, #424), VGAREGS /M and /N on them (tool.vgaregs.streams,
# tool.vgaregs.streams_as_found), and the negative controls of group 765 (the
# Trio64V+ FIFO M, negctl.s3tests.765, and VALIDATE's 4F15h line, negctl.validate.vesafn).
CHIP_GROUPS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {     # group: (chip, only, also)
    '764': ('764p', ('model.sr8_readback', 'tool.s3tests.mclk_board', 'tool.s3tests.cr54_reserved'), ()),
    '765': ('765', ('chip.engine_init', 'chip.engine_two_step', 'bios.vbe.ddc_faults'),
            ('tool.nextname.run', 'model.sr8_lock', 'tool.common.locks_kept', 'tool.common.no_cr6f_read', 'tool.ddcread.run', 'tool.s3_mclk.run', 'tool.profiler.run', 'bios.vbe.ddc', 'tool.s3tests.ddc_probe', 'tool.vgaregs.pci_devices', 'validate.vesamodes', 's3tests.vesamodes',
             'rom.post.signon', 'rom.post.memsize', 'bios.vbe.fifo_m', 's3tests.765', 's3tests.765_1mb', 'chip.streams_kept', 'tool.s3tests.streams_drift',
             'tool.s3tests.streams_none', 'tool.s3tests.lpb_on', 'tool.vgaregs.streams', 'tool.vgaregs.streams_as_found', 'negctl.s3tests.765', 'negctl.validate.vesafn', 's3tests.whole', 'rom.post.memsize_bank')),
    # the 86C764X (CR2F 20h, the DSP-3364P) on 86c764_*.vbi: the tests whose result depends on the chip
    # model (issue #331: CI ran no 764X before; the whole suite on it gave the 764p results), and
    # PROFILER's chip code (764X by CR2F)
    '764x': ('764x', (), ('tool.profiler.run', 'rom.post.signon', 'rom.post.memsize', 'rom.post.warm_boot_state', 'bios.vbe.fifo_m', 's3tests.post', 's3tests.764',
                          'model.sr8_readback', 'tool.s3tests.mclk_board', 'tool.s3tests.cr54_reserved', 's3tests.whole')),
    # The 86c765_*.vbi image's own build: its data (the fonts, the mode and parameter tables, the
    # last 13 KB) is where 86c764_*.vbi has it, but the 765 profile's code early in POST (s3-trio64/post/chip.inc)
    # moves nearly every routine after it, so the tests that run the ROM's code run once more on
    # this image (POST, INT 10h, VBE, the modes and the tables as INT 10h returns them).
    # 765_rom: the emulator tests of the ROM alone, rom.*, bios.* and app.* (a name ending in a dot
    # takes every test it starts); 765_tools: the VALIDATE and S3TESTS groups of the standard modes and BIOS functions,
    # the same code reached through the DOS tools. A test an earlier group on the chip has runs once.
    # rom.post.signon_timing, the slowest of them (156 s on CI), in a group of its own before 765_rom
    '765_signon_timing': ('765', (), ('rom.post.signon_timing',)),
    '765_rom': ('765', (),
                ('rom.', 'bios.', 'app.', 'model.engine', 'model.a0000_window')),
    '765_tools': ('765', (),
                  ('validate.post', 'validate.core', 'validate.vgamodes', 'validate.biosfn', 'validate.vesafn',
                   's3tests.post', 's3tests.core', 's3tests.vgamodes', 's3tests.vesafn')),
    # 86c765_*.vbi on the Trio64 model (86C764-P), a chip of its family that shares its PCI IDs
    # (POST-43): only that it reaches DOS, so that RUNTESTS can run on a card flashed with the wrong
    # image (owner, 17 December 2026): POST returns and the sign-on. That POST opens no streams window
    # there (ext_chip_match) is checked by chip.streams_kept in the 765 group, on a Trio64 model of its
    # own. The tests take the image from its profile (testkit.rom_has).
    '765_on_764': ('764p', (), ('rom.post.wake_and_return', 'rom.post.signon')),
    # 86c764_*.vbi on the Trio64V+ model, the likelier mix-up in practice (owner, 17 December 2026):
    # POST, the sign-on, the compatible mode, a warm boot, the VBE functions, the display FIFO M and
    # the post and vesafn groups of S3TESTS and VALIDATE. Left out, as the Trio64 image lacks the
    # capability: 4F15h DDC (bios.vbe.ddc), the MM81EC write at POST (chip.streams_kept) and 4 MB on
    # the Trio64V+'s 1-cycle EDO, whose CR36 bits 3-2 = 00b the image reads as reserved (T64-MEM-5),
    # so it never tries 4 MB there (rom.post.memsize).
    '764_on_765': ('765', (),
                   ('rom.post.wake_and_return', 'rom.post.signon', 'rom.post.trio64vplus', 'rom.post.warm_boot_state',
                    'bios.vbe.functions', 'bios.vbe.fifo_m', 's3tests.post', 'validate.vesafn')),
}
# the groups that run 86c765_*.vbi (--rom765) whatever chip model they are on
ROM765_GROUPS = ('765', '765_signon_timing', '765_rom', '765_tools', '765_on_764', '765_1mb', '765_4mb', '765_cr2f54', '765_cr2f41')
# The tests whose result depends on the video memory size, run once more at 1 MB (tests.py --vram 1),
# and at 4 MB (the groups at the end),
# on each image, besides their run at the size the suite is given (issue #331: the whole suite at 1 MB
# found tests that assumed 2 MB): the VBE functions and the window banks, CR31 by mode, the sign-on,
# the pixel clock loads and the BIOS output in the VESA modes the memory offers, the engine model,
# VALIDATE's VESA text modes and S3TESTS's /O mode sets; on the Trio64V+ also rom.post.trio64vplus's sign-on.
# Only these: the VALIDATE and S3TESTS groups of the VESA modes already have their _1mb runs
# (tests.py VALIDATE_MB), and the rest of the suite gives the same result at 1 MB.
VRAM_GROUPS: dict[str, tuple[str, int, tuple[str, ...]]] = {     # group: (chip, MB, tests)
    '764_1mb': ('764p', 1, ('bios.vbe.functions', 'bios.mode.cr31_memory_path', 'rom.post.signon', 'rom.post.dclk_load', 'model.engine', 'bios.vbe.output',
                            'tool.validate.vesa_text', 'tool.s3tests.override')),
    '765_1mb': ('765', 1, ('bios.vbe.functions', 'bios.mode.cr31_memory_path', 'rom.post.signon', 'rom.post.trio64vplus', 'rom.post.dclk_load', 'model.engine',
                           'bios.vbe.output', 'tool.validate.vesa_text', 'tool.s3tests.override')),
    # and at 4 MB (issue #331: CI ran nothing at 4 MB; the whole suite at 4 MB differs from 2 MB in
    # these and in rom.post.warm_boot_state, SRA bit 6 for 4 MB)
    '764_4mb': ('764p', 4, ('bios.vbe.functions', 'bios.mode.cr31_memory_path', 'rom.post.signon', 'rom.post.dclk_load', 'rom.post.warm_boot_state', 'model.engine',
                            'bios.vbe.output', 'tool.validate.vesa_text', 'tool.s3tests.override',
                            's3tests.post', 'validate.vesamodes', 's3tests.vesamodes', 'validate.vesafn')),
    '765_4mb': ('765', 4, ('bios.vbe.functions', 'bios.mode.cr31_memory_path', 'rom.post.signon', 'rom.post.trio64vplus', 'rom.post.dclk_load', 'rom.post.warm_boot_state',
                           'model.engine', 'bios.vbe.output', 'tool.validate.vesa_text', 'tool.s3tests.override',
                           's3tests.post', 'validate.vesafn')),
}
# The tests whose result may depend on the Trio64V+'s revision, CR2F and the PCI revision (the
# identification of spec A POST-44, the engine start of POST-63, which ENG-6 observed on a board
# reading CR2F = 54h), run once more on 86c765_*.vbi with the project's two boards' values: the
# Hercules Terminator 64 (CR2F and PCI revision 54h) and the STB Powergraph 64 (CR2F 41h, PCI
# revision 40h); the 765 group runs them with the data book's 40h. From the cleanroom export 9e824e4,
# where they are the tests tagged rev (issue #502).
REV_TESTS = ('chip.engine_init', 'chip.engine_two_step', 'rom.post.signon', 'tool.vgaregs.snapshot', 'validate.post', 's3tests.post')
REV_GROUPS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {     # group: (chip, tests.py args, tests)
    '765_cr2f54': ('765', ('--cr2f', '54'), REV_TESTS),
    '765_cr2f41': ('765', ('--cr2f', '41', '--pci-rev', '40'), REV_TESTS),
}
# tests a group's prefixes (765_rom) leave out: rom.post.signon_chips runs every chip model on the one
# image (its own loop), so a second run on 86c765_*.vbi adds nothing; rom.image.mclk_build builds images of
# its own, so does rom.image.listing (both chips), and rom.image.dmt_timings checks the tables of the
# generator, none runs the image's code
CHIP_SKIP = ('rom.post.signon_chips', 'rom.image.mclk_build', 'rom.image.cr68_build', 'rom.image.listing', 'rom.image.dmt_timings')
# Seconds each process took, to start the slowest first and for --part: the processes of the vga
# domain as CI's vga job ran them (4 at a time on its 4-core runner, run 50142893419; rest and 765_rom
# less the tests since in processes of their own), the others on two cores (taskset -c 0,1, 3 at a
# time, as on CI's former 2-core runner, with fastuc.py); a process not listed counts as the slowest
# (not measured yet). The vbe and tools jobs have processes of the same name with other tests, so
# these times are the vga domain's. Refresh from the "ended" lines of a CI run when they shift.
SECONDS = {'ref.vgatest': 158, '765': 96, '765_rom': 257, '765_signon_timing': 156, '765_tools': 57, '765_on_764': 13, '764_on_765': 63,
           '764': 13, 'tool.validate.pass2_faults': 57, 'validate_runs': 47, 'tool.validate.dac_retry': 46, 'rest': 212,
           'rom.post.signon_timing': 115, 'rom.image.cr68_build': 102,
           'tool.vgalog.program_trace': 32, 'vbe_rom': 97, 'tool.vbeshow.run': 26,
           'validate.pass2': 17, 'validate.vgamodes': 33, 'validate.core': 23, 'validate.vesamodes': 5,
           'validate.vesamodes_1mb': 4, 'validate.biosfn': 12, 'validate.vesafn': 3, 'validate.vesafn_1mb': 2,
           'validate.post': 10, 'validate.bench': 1, 'validate.bench_1mb': 1}
SECONDS.update({'validate.whole': 140, '764x': 89, '764_4mb': 32, '765_4mb': 49, 'negctl_vgamodes': 40, 'negctl_biosfn': 46, 'negctl_runs': 60,
                '764_1mb': 17, '765_1mb': 37, 's3tests_runs': 14, 's3tests.vesamodes': 8, 's3tests.vesafn': 8, 's3tests.pass2': 6,
                's3tests.post': 10, 's3tests.core': 17, 's3tests.vgamodes': 10})
KEYS = ('passed', 'failed', 'expected failures', 'unexpected passes', 'skipped')


def cores() -> int:
    """The cores this process may run on (the affinity mask, as a container limits it), else all."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count() or 1


def test_names(targs: list[str]) -> dict[str, list[str]]:
    """The tests that tests.py --list names, in its order, with their tags."""
    out = subprocess.run([sys.executable, TESTS_PY, '--list'] + targs, capture_output=True, text=True, check=True).stdout
    return {l.split()[0]: l.split()[1:] for l in out.splitlines() if l and not l.startswith(' ')}


# The domains (--domain): CI runs the suite as one job per domain, so that a failure is seen by its
# area at once and the jobs run side by side. Each test is in one domain, the first that matches
# its tags (tests.py TAGS): tools, the DOS tools themselves and the negative controls of their lines;
# vbe, the VESA BIOS and what depends on the memory size; vga, the rest: POST, the ROM's own tests,
# the standard VGA modes and BIOS functions and what came before (MDA, CGA, EGA).
DOMAINS = ('vga', 'vbe', 'tools')


def domain_of(name: str, tags: list[str]) -> str:
    """The domain of a test (DOMAINS) from its name and tags."""
    if 'tools' in tags or name.startswith(('negctl', 'tool.common.', 'tool.runtests')):
        return 'tools'
    if 'vbe' in tags or 'vram' in tags:
        return 'vbe'
    return 'vga'


def in_domain(jobs: list[tuple[str, list[str]]], tags: dict[str, list[str]], domain: str) -> list[tuple[str, list[str]]]:
    """jobs with only the tests of domain in their --tests lists; a job left with none is dropped."""
    out = []
    for name, extra in jobs:
        i = extra.index('--tests')
        keep = [t for t in extra[i + 1].split(',') if domain_of(t, tags.get(t, [])) == domain]
        if keep:
            out.append((name, extra[:i + 1] + [','.join(keep)] + extra[i + 2:]))
    return out


def part_of(jobs: list[tuple[str, list[str]]], k: int, n: int) -> list[tuple[str, list[str]]]:
    """--part k/n: the jobs (sorted slowest first) of part k of n, each job to the part with the least
    time (SECONDS) so far, the first such part on a tie; an unmeasured job counts as SECONDS' slowest."""
    worst = max(SECONDS.values())
    load, out = [0.0] * n, []
    for job in jobs:
        p = load.index(min(load))
        load[p] += SECONDS.get(job[0], worst)
        if p == k - 1:
            out.append(job)
    return out


def pick(wanted: tuple[str, ...], names: list[str]) -> list[str]:
    """The tests of names that wanted lists, in the order of wanted: a name as it is, a name ending in
    a dot every test it starts (in tests.py's order) but those of CHIP_SKIP; each test once."""
    out: list[str] = []
    for w in wanted:
        if w.endswith('.'):
            got = [t for t in names if t.startswith(w) and t not in CHIP_SKIP]
        else:
            got = [w] if w in names else []
        out += [t for t in got if t not in out]
    return out


def run(name: str, extra: list[str], targs: list[str], out: str) -> tuple[str, int, float]:
    """One tests.py process: -> (name, exit code, seconds). Its output goes to <out>/<name>.txt."""
    t0 = time.time()
    with open(os.path.join(out, name + '.txt'), 'wb') as f:
        code = subprocess.run([sys.executable, '-u', TESTS_PY] + targs + extra + ['--logs', os.path.join(out, name)],
                              stdout=f, stderr=subprocess.STDOUT).returncode
    print('%-20s ended, exit code %d, %4.0fs' % (name, code, time.time() - t0), flush=True)
    return name, code, time.time() - t0


def print_groups(rows: list[tuple[str, list[int]]], names: list[str]) -> None:
    """The table of the processes (the groups): pass, fail, xfail, xpass and skip counts of each, and
    FAIL for a group with a FAIL or an XPASS, or no summary line (a process missing from rows)."""
    print('\n%-22s %6s %6s %6s %6s %6s  result' % ('group', 'pass', 'fail', 'xfail', 'xpass', 'skip'))
    counts = dict(rows)
    for name in names:
        c = counts.get(name)
        if c is None:
            print('%-22s %6s %6s %6s %6s %6s  FAIL (no summary line)' % (name, '-', '-', '-', '-', '-'))
        else:
            print('%-22s %s  %s' % (name, ' '.join('%6d' % n for n in c), 'FAIL' if c[1] or c[3] else 'ok'))
    print()


def merge_coverage(folder: str, jobs: list[tuple[str, list[str]]], targs: list[str]) -> None:
    """--coverage: the coverage files of the processes that ran one image, ORed byte by byte (tests.py
    --coverage: 32 KB of code flags, then 32 KB of data flags) into <folder>/<image name>.cov."""
    images: dict[str, bytearray] = {}
    for name, extra in jobs:
        args = targs + extra
        rom = args[len(args) - 1 - args[::-1].index('--rom') + 1]      # the last --rom is the process's
        path = os.path.join(folder, name + '.cov')
        if not os.path.exists(path):
            continue                            # a process that crashed before writing it
        with open(path, 'rb') as f:
            cov = f.read()
        acc = images.setdefault(os.path.splitext(os.path.basename(rom))[0], bytearray(len(cov)))
        for i, b in enumerate(cov):
            acc[i] |= b
    for image, acc in sorted(images.items()):
        with open(os.path.join(folder, image + '.cov'), 'wb') as f:
            f.write(acc)
        print('suite: coverage of %s in %s: %d bytes executed' % (image, os.path.join(folder, image + '.cov'),
                                                                 sum(b & 1 for b in acc[:0x8000])))


def main() -> None:
    ap = argparse.ArgumentParser(description='the emulator suite split over several processes')
    ap.add_argument('--out', default=os.path.join(HERE, 'logs'), help='folder for the outputs and logs of each process')
    ap.add_argument('--at-once', type=int, default=cores(), metavar='N',
                    help='processes run at a time (default: the number of cores, here %d)' % cores())
    ap.add_argument('--rom765', help='the ROM image of the 765 group (86c765_*.vbi; default: the --rom of tests.py)')
    ap.add_argument('--domain', choices=DOMAINS, help='run only the tests of this domain (DOMAINS; default: all)')
    ap.add_argument('--part', metavar='K/N', help='run part K of N of the processes, split by their time (SECONDS)')
    ap.add_argument('--coverage', metavar='DIR',
                    help='each process records the ROM bytes its tests execute (tests.py --coverage, only the machines '
                         'running its image) to DIR/<process>.cov; then the files of each image are merged into '
                         'DIR/<image name>.cov, for src/emu/codemap.py')
    ap.add_argument('targs', nargs=argparse.REMAINDER, help='-- then the arguments for tests.py')
    a = ap.parse_args()
    targs = a.targs[1:] if a.targs[:1] == ['--'] else a.targs
    os.makedirs(a.out, exist_ok=True)
    tags = test_names(targs)
    names = list(tags)
    jobs = [(g, ['--tests', g]) for g in names if g.startswith(('validate.', 's3tests.'))]
    for part, tests in REST_PARTS.items():
        have = [t for t in tests if t in names]
        if have:
            jobs.append((part, ['--tests', ','.join(have)]))
    named = [t for _, e in jobs for t in e[1].split(',')]
    taken: dict[str, list[str]] = {}            # chip: the tests its groups run
    for group, (chip, only, also) in CHIP_GROUPS.items():
        if group in ROM765_GROUPS and chip != '765' and not a.rom765:
            continue                            # the 765 image on another model: none given
        key = chip + ('/765' if group in ROM765_GROUPS else '')    # once per chip model and image
        have = [t for t in pick(only + also, names) if t not in taken.setdefault(key, [])]
        taken[key] += have
        if have:
            rom = ['--rom', a.rom765] if group in ROM765_GROUPS and a.rom765 else []
            jobs.append((group, ['--tests', ','.join(have), '--chip', chip] + rom))
        named += [t for t in only if t in names]
    for group, (chip, mb, tests) in VRAM_GROUPS.items():
        have = pick(tests, names)
        if have:
            rom = ['--rom', a.rom765] if group in ROM765_GROUPS and a.rom765 else []
            jobs.append((group, ['--tests', ','.join(have), '--chip', chip, '--vram', str(mb)] + rom))
    for group, (chip, args, tests) in REV_GROUPS.items():
        have = pick(tests, names)
        if have:
            rom = ['--rom', a.rom765] if a.rom765 else []
            jobs.append((group, ['--tests', ','.join(have), '--chip', chip] + list(args) + rom))
    if a.domain:
        jobs.append(('rest', ['--tests', ','.join(t for t in names if t not in named)]))
        jobs = in_domain(jobs, tags, a.domain)
    else:
        jobs.append(('rest', ['--skip', ','.join(named)]))
    jobs.sort(key=lambda j: -SECONDS.get(j[0], 1e9))
    if a.part:
        k, n = (int(v) for v in a.part.split('/'))
        if not 1 <= k <= n:
            ap.error('--part K/N needs 1 <= K <= N')
        jobs = part_of(jobs, k, n)
    print('suite: %s%s%d processes, %d at a time, slowest first: %s; outputs in %s'
          % ('domain %s, ' % a.domain if a.domain else '', 'part %s, ' % a.part if a.part else '', len(jobs), a.at_once, ' '.join(n for n, _ in jobs), a.out),
          flush=True)
    if a.coverage:
        os.makedirs(a.coverage, exist_ok=True)
        jobs = [(n, e + ['--coverage', os.path.join(a.coverage, n + '.cov')]) for n, e in jobs]
    with ThreadPoolExecutor(max(1, a.at_once)) as pool:
        futs = [pool.submit(run, n, e + ['-j', '1'], targs, a.out) for n, e in jobs]
        ended = {f.result()[0]: f.result()[1] for f in futs}
    totals, bad, rows = [0] * len(KEYS), [], []
    for name, _ in jobs:
        text = open(os.path.join(a.out, name + '.txt'), encoding='latin1').read()
        print('\n=== %s (%s) ===' % (name, os.path.join(a.out, name + '.txt')))
        print(text.rstrip('\n'))
        m = None
        for m in SUMMARY.finditer(text):
            pass
        if not m:
            bad.append('%s: no summary line (exit code %d)' % (name, ended[name]))
            continue
        totals = [t + int(v) for t, v in zip(totals, m.groups())]
        rows.append((name, [int(v) for v in m.groups()]))
        if ended[name] not in (0, 1):
            bad.append('%s: exit code %d' % (name, ended[name]))
    print_groups(rows, [n for n, _ in jobs])
    if a.coverage:
        merge_coverage(a.coverage, jobs, targs)
    for b in bad:
        print('suite: %s' % b)
    print('%d passed, %d failed, %d expected failures, %d unexpected passes, %d skipped; '
          'tool output and /V debug logs in %s/<process>/ (%d processes)' % (*totals, a.out, len(jobs)))
    sys.exit(1 if bad or totals[1] or totals[3] else 0)


if __name__ == '__main__':
    main()
