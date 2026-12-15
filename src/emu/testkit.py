"""testkit.py - what the emulator tests share (tests.py and its tests_*.py modules, rom_test.py)."""
from __future__ import annotations
import copy, functools, os, re, shutil, struct, subprocess, sys, zlib
from typing import Any, Callable

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_BX, UC_X86_REG_CS, UC_X86_REG_CX, UC_X86_REG_DI,
                               UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EFLAGS, UC_X86_REG_ES, UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS)
from vgaemu import ComResult, Machine, chip_ids


# The modules of the test groups, in the order tests.py lists them (tests.py, rom_test.py). Each has
# TESTS: (name, test, categories) for every test of its group or groups.
GROUPS = ('tests_rom', 'tests_bios_call', 'tests_bios_mode', 'tests_bios_text', 'tests_bios_gfx', 'tests_bios_font',
          'tests_bios_palette', 'tests_bios_state', 'tests_bios_vbe', 'tests_app', 'tests_chip', 'tests_model',
          'tests_tool_groups', 'tests_tool_validate', 'tests_tool_s3tests', 'tests_tool_viewers', 'tests_tool_vgalog',
          'tests_tool_vgaregs', 'tests_tool_misc', 'tests_ref')
HERE = os.path.dirname(os.path.abspath(__file__))


REPO = os.path.dirname(os.path.dirname(HERE))   # this file is src/emu/testkit.py
sys.path.insert(0, os.path.join(REPO, 'src', 'rom'))
import chips  # noqa: E402

# The profile of the image under test (src/rom/s3-trio64/<code>.inc): what the image does is its
# profile's (the 3C3h write, 4F15h, 1-cycle EDO, the FIFO M), what the hardware does the model's
# (--chip); the 86c765_*.vbi image may run on the Trio64 model. tests.py and rom_test.py set it
# (rom_chip).
ROM_PROFILE: chips.Profile = chips.load('764')


def rom_chip(given: str | None, rom: str, chip: str) -> str:
    """The profile of the image under test: given (--rom-chip), else the one its name says
    (86c765_m55.vbi, also 86c765.vbi), else the model's chip when it has a profile, else 764."""
    codes = chips.codes()
    named = re.fullmatch(r'86c(\w+?)(?:_m\d+)?\.vbi', os.path.basename(rom).lower())
    return given or (named.group(1) if named and named.group(1) in codes else chip if chip in codes else '764')


def rom_has(cap: str) -> bool:
    """The image under test has the capability cap (its profile's HAS_x)."""
    return ROM_PROFILE.has(cap)


TOOLS = os.path.join(REPO, 'src', 'tools')


ROMS = os.path.join(REPO, 'src', 'roms')


# the font tables of our ROMs are dirty-side and imported only by the dirty-*.py
# fragments; the clean runner does not need them.
# SRC is the repository root (legacy name used throughout this file for path joins)
SRC = REPO


# the assembler for the tests that build code (--nasm, make NASM=...): $NASM, else the bundled NASM 3.02
# of the Makefile (nasm/nasm-3.02/nasm) when it is unpacked, else nasm from PATH; main() refuses
# another version than 3.02 (nasm 3.01 assembles "jmp near" as a short jump)
NASM_LOCAL = os.path.join(REPO, 'nasm', 'nasm-3.02', 'nasm')


NASM = os.environ.get('NASM') or (NASM_LOCAL if os.path.isfile(NASM_LOCAL) else 'nasm')


class Skip(Exception):
    pass


def check(cond: object, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def read_vgaref() -> tuple[list[tuple[int, int, list[int], list[int]]], bytes]:
    t = open(os.path.join(TOOLS, 'validate', 'vgaref.inc')).read()
    lines = [l.strip() for l in t.split('\n')]
    ents = []
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('db') and 'mode, memtype' in l:
            f = l.split(';')[0].split()[1].split(',')
            mode, memtype = int(f[0], 16), int(f[1], 0)
            regs = [int(x, 16) for x in lines[i + 2].split(';')[0][3:].split(',')]
            ds = [int(x, 16) for x in lines[i + 3].split(';')[0][3:].split(',')]
            ents.append((mode, memtype, regs, ds))
            i += 4
        else:
            i += 1
    k = t.index('dac_col:')
    dac = []
    for l in t[k:].split('\n')[1:]:
        l = l.strip()
        if not l.startswith('db'):
            break
        dac += [int(x, 16) for x in l[2:].split(',')]
    return ents, bytes(dac)


def mono(i: int) -> int:
    """The mono palette grey of DAC entry i (modes 07h, 0Fh): 2Ah for bit 3 (video), 15h for bit 4."""
    return (0x2A if i & 8 else 0) + (0x15 if i & 0x10 else 0)


def cga(i: int) -> tuple[int, int, int]:
    n = 0x15 if i & 0x10 else 0
    r, g, b = (0x2A if i & 4 else 0) + n, (0x2A if i & 2 else 0) + n, (0x2A if i & 1 else 0) + n
    if (i & 0x17) == 6:
        g = 0x15
    return (r, g, b)


# One POST snapshot per process, keyed by (chip, memory size, ROM): Ctx.machine starts every Machine
# from it instead of running the ROM initialisation again (Machine.post_snapshot/load_post_snapshot).
# Off when a profile, a call list or a noop mutation is recorded (POST_CACHE_OFF): those must see
# POST run in the machine under test. Coverage keeps it: the machine that runs POST for the cache is
# recorded too, and the union is the same (about 2.5 times faster). With -j, main() primes the cache before the worker
# processes are forked, so they inherit it.
POST_CACHE: dict[tuple[str, Any, bytes], dict[str, Any]] = {}


POST_CACHE_OFF = False


ROM_POST_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}     # the same for rom_test's Recorder (_rom_test)


# one result line: (name, status, detail)
Result = tuple[str, str, str]


class Ctx:
    def __init__(self, rom: str, build: str, verbose: bool, logs: str) -> None:
        self.rom = open(rom, 'rb').read()
        self.build = build
        self.verbose = verbose
        self.logs = logs
        # which ROM of the dirty side's this is, if any: the clean tests do not ask; identify_rom (a
        # dirty-*.py hook, a no-op here) sets these for the dirty tests (leak review of 21 November 2026)
        self.ours = self.vours = self.tours = False
        identify_rom(self)
        os.makedirs(logs, exist_ok=True)
        self.subs: list[Result] = []    # (name, status, detail) of the running test's checks (sub)

    def sub(self, name: str, status: str, detail: object = '') -> None:
        """One result of a test that judges many checks (VALIDATE's lines, the modes, VGATEST's
        tests): PASS, FAIL or SKIP under its own name, so that EXPECTED_FAIL can name one check."""
        self.subs.append((name, status, ' '.join(str(detail).split())))

    def checks(self, prefix: str) -> tuple[Callable[[str, object, str], None], Callable[[], None]]:
        """Named checks of a test, one result each (c.sub): chk(name, cond, what) records what as a
        failure of prefix.name when cond is false; report() gives each name PASS or FAIL with its
        failures, in the order the names were first checked."""
        fails: dict[str, list[str]] = {}

        def chk(name: str, cond: object, what: str) -> None:
            fails.setdefault(prefix + '.' + name, [])
            if not cond:
                fails[prefix + '.' + name].append(what)

        def report() -> None:
            for name, f in fails.items():
                self.sub(name, 'FAIL' if f else 'PASS', '; '.join(f))
        return chk, report

    def save(self, name: str, res: ComResult) -> None:
        """Keep a tool run in the log folder: NAME.LOG (stdout and stderr) and every file it created or
        changed. A file put on the disk before the run (files=) and left as it was is not kept: it is
        input, not a log (VGATEST's IBM tables are not of a kind the return export allows, RX-14)."""
        with open(os.path.join(self.logs, name + '.LOG'), 'wb') as f:
            f.write(bytes(res.stdout))
            if res.stderr:
                f.write(b'\r\n--- stderr ---\r\n' + bytes(res.stderr))
        for fn, data in res.files.items():
            if res.given.get(fn) == bytes(data):
                continue
            with open(os.path.join(self.logs, name + '-' + fn if not fn.startswith(name) else fn), 'wb') as f:
                f.write(bytes(data))

    def machine(self, keys: list[int] | None = None) -> Machine:
        if POST_CACHE_OFF:
            m = Machine(self.rom, keys)
            m.post()
            return m
        key = (Machine.chip, Machine.vram, self.rom)
        snap = POST_CACHE.get(key)
        if snap is None:
            m = Machine(self.rom, keys)
            m.post()
            POST_CACHE[key] = snap = m.post_snapshot()
            return m
        m = Machine(self.rom, keys)
        m.load_post_snapshot(snap)
        return m

    def tool(self, name: str) -> bytes:
        p = os.path.join(self.build, name)
        if not os.path.exists(p):
            raise Skip('%s not built (run make)' % p)
        return open(p, 'rb').read()


# a test: its note for the result line, or None
TestFn = Callable[[Ctx], str | None]


def has_verbose() -> bool:
    return os.path.exists(os.path.join(TOOLS, 'common', 'vdebug.inc'))


def check_dbg(dbg: bytes | bytearray | None, name: str) -> list[str]:
    """A /V debug file: first line D:ENV NASM=<version>, every line a D: record, INT 10h records balanced, ends with D:END lost=0."""
    check(dbg is not None, '%s was not created' % name)
    assert dbg is not None
    lines = dbg.decode('latin1').split('\r\n')
    if lines and lines[-1] == '':
        lines.pop()
    check(lines, '%s is empty' % name)
    check(lines[0].startswith('D:ENV NASM=') and
          re.fullmatch(r'[0-9]+(\.[0-9]+)+', lines[0][len('D:ENV NASM='):]),
          '%s: first line %r, expected D:ENV NASM=<version>' % (name, lines[0]))
    bad = [l for l in lines if not l.startswith('D:')]
    check(not bad, '%s: line without D: tag: %r' % (name, bad[:1]))
    n_in = sum(1 for l in lines if l.startswith('D:I10>'))
    n_out = sum(1 for l in lines if l.startswith('D:I10<'))
    check(n_in == n_out, '%s: %d INT 10h calls but %d returns' % (name, n_in, n_out))
    check(lines[-1] == 'D:END lost=0', '%s: last line %r, expected D:END lost=0' % (name, lines[-1]))
    for l in lines:
        if l.startswith('D:I10<') and 'T=' in l:
            t = int(l.split('T=')[1])
            check(t < 50_000_000, '%s: implausible call duration %r' % (name, l))
    return lines


# the category column of the tools' result lines (toolbox.inc): ROM (the image), MDA CGA EGA VGA
# (the IBM BIOS standards), VBE (VESA), S3 (the chip)
CATS = ('ROM', 'MDA', 'CGA', 'EGA', 'VGA', 'VBE', 'S3')


RESULT_RE = r'  (PASS|FAIL [0-9A-F]+|FAIL|WARN [0-9A-F]+|INFO)$'


def tagged(text: str, tool: str) -> list[tuple[str, str]]:
    """The result lines of VALIDATE as (category, line without the category column); every
    result line must start with a category in a 5-column field, and the summary by category at the
    end must count the same lines."""
    lines = text.split('\r\n')
    out = []
    last = None                                     # the test line a continuation line belongs to
    for l in lines:
        m = re.match(r'^(%s) +(?=\S)' % '|'.join(CATS), l)
        if m and m.end() == 5:
            last = m.group(1)
        if re.search(RESULT_RE, l.rstrip()):
            if l.startswith('      ') and last:     # the result after detail lines (VALIDATE initial state)
                out.append((last, l.strip()))
                continue
            check(m and m.end() == 5, '%s: result line without a category column: %r' % (tool, l))
            assert m is not None
            out.append((m.group(1), l[5:].rstrip()))
    sums = {}
    for l in lines:
        m = re.match(r'^(%s) +PASS (\d+)  FAIL (\d+)(?:  WARN (\d+))?  INFO (\d+)$' % '|'.join(CATS), l)
        if m:
            sums[m.group(1)] = (int(m.group(2)), int(m.group(3)), int(m.group(4) or 0), int(m.group(5)))
    if sums:
        got: dict[str, list[int]] = {}
        for cat, l in out:
            k = 0 if l.endswith('PASS') else 1 if re.search(r'FAIL( [0-9A-F]+)?$', l) else 2 if 'WARN' in l[-8:] else 3
            got.setdefault(cat, [0, 0, 0, 0])[k] += 1
        check({k: tuple(v) for k, v in got.items()} == sums, '%s: summary by category %s, the lines give %s'
              % (tool, sums, got))
    return out


def skips_counted(text: str, tool: str) -> list[str]:
    """The SKIP lines (tests and steps the chip, its ROM or the memory leave out) and the 'Skipped: N' of
    the summary agree; returns the SKIP lines."""
    lines = [l for l in text.split('\r\n') if '  SKIP: ' in l]
    m = re.search(r'Skipped: (\d+)', text)
    check(m and int(m.group(1)) == len(lines), '%s: summary %s, %d SKIP lines' % (tool, m and m.group(0), len(lines)))
    return lines


# the first line of VALIDATE and S3TESTS (and of the variants the tests build from their source), and
# their summary line (toolbox.inc)
TOOL_HEAD = re.compile(rb'(VALIDATE|S3TESTS) [0-9]')


TOOL_SUMMARY = re.compile(r'^Passed: (\d+)  Failed: (\d+)  Warnings: (\d+)  Info: (\d+)  Skipped: (\d+)\r?$', re.M)


def tool_summary(r: ComResult) -> None:
    """Machine.on_exit, after every program run (issue #331): a VALIDATE or S3TESTS run that ended
    with AH=4Ch has the exit code of its results (src/tools/CLAUDE.md: 0 when nothing failed, 1
    otherwise), its summary counts the result lines, in all (PASS, FAIL, WARN, INFO) and by category
    (tagged), and the SKIP lines (skips_counted). A run without a summary printed no result line, and
    ended with 2 when its environment check failed (#328). Every run is checked here, the fault
    runs included, so a test need not ask for it."""
    hm = TOOL_HEAD.match(bytes(r.stdout))
    if hm is None or not r.exit or r.exit[0] != 'exit':
        return
    tn = hm.group(1).decode()
    out = r.stdout.decode('latin1')
    sm = TOOL_SUMMARY.search(out)
    if sm is None:
        res = [l for l in out.split('\r\n') if re.search(RESULT_RE, l.rstrip())]
        check(not res, '%s: %d result lines and no summary, first %r' % (tn, len(res), res[:1]))
        check(r.exit == ('exit', 2) or not ENV_ERROR.search(out),
              '%s: the environment check failed, exit %s (expected 2)' % (tn, r.exit[1]))
        return
    tl = tagged(out[:sm.start()], tn)
    got = [sum(1 for _, l in tl if l.endswith('PASS')), sum(1 for _, l in tl if re.search(r'FAIL( [0-9A-F]+)?$', l)),
           sum(1 for _, l in tl if re.search(r'WARN [0-9A-F]+$', l)), sum(1 for _, l in tl if l.endswith('INFO'))]
    want = [int(x) for x in sm.groups()[:4]]
    check(got == want, '%s: summary Passed, Failed, Warnings, Info %s, the result lines give %s' % (tn, want, got))
    skips_counted(out[:sm.end()], tn)
    check(r.exit == ('exit', 1 if want[1] else 0), '%s: exit %s with %d FAIL' % (tn, r.exit[1], want[1]))


Machine.on_exit = tool_summary


VALIDATE_HEAD = re.compile(r'^(ROM|MDA|CGA|EGA|VGA|VBE|S3) +(\S.*)$')


VALIDATE_STATUS = re.compile(r'\s(PASS|FAIL(?: [0-9A-F]+)?|WARN(?: \S+)?|INFO)\s*$')


def validate_results(text: str) -> list[tuple[str, str, str, str]]:
    """VALIDATE's result lines: (category, check, status, detail), status PASS, FAIL [mask],
    WARN mask or SKIP. The status ends the line, or the last of its continuation lines (6 spaces);
    INFO lines are left out, and so is the count per category after the "Passed:" summary."""
    items = []                                   # category, the line, its continuation lines
    for line in text.replace('\r', '').split('\n'):
        if line.startswith('Passed:'):
            break
        mm = VALIDATE_HEAD.match(line)
        if mm:
            items.append([mm.group(1), mm.group(2).rstrip(), ''])
        elif line.startswith('      ') and items:
            items[-1][2] += ' ' + line.strip()
    out = []
    for cat, head, more in items:
        name = re.split(r' \.{2,}| {2,}| = ', head)[0].strip()
        skip = re.search(r'\bSKIP: (.*)$', head)
        st = VALIDATE_STATUS.search(head) or VALIDATE_STATUS.search(more)
        if skip:
            out.append((cat, name, 'SKIP', skip.group(1)))
        elif st and st.group(1) != 'INFO':
            rest = head[len(name):st.start()] if st.string == head else head[len(name):]
            status = st.group(1)
            detail = ' '.join(rest.strip(' .').split())
            if status != 'PASS':
                detail = ('%s %s%s' % (status, detail, more if status.startswith('FAIL') else '')).strip()
            out.append((cat, name, status, detail))
    return out


def slug(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')


def validate_subs(c: Ctx, prefix: str, text: str, ok: Callable[[str, str, str], bool]) -> int:
    """One check per VALIDATE result line, <prefix>.<category>.<check> (a repeated name gets .2,
    .3, ...): SKIP as VALIDATE says, else PASS when ok(category, check, status). Returns the
    number of checks that are not PASS or SKIP."""
    seen: dict[str, int] = {}
    bad = 0
    for cat, name, status, detail in validate_results(text):
        key = '%s.%s.%s' % (prefix, cat.lower(), slug(name))
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            key += '.%d' % seen[key]
        st = 'SKIP' if status == 'SKIP' else 'PASS' if ok(cat, name, status) else 'FAIL'
        bad += st == 'FAIL'
        c.sub(key, st, detail)
    return bad


# The test groups of VALIDATE and S3TESTS (/G, the headers of src/tools/validate/validate.asm and
# src/tools/s3tests/s3tests.asm), in their run order; validate.<tag> and s3tests.<tag> run one of
# them (src/emu/suite.py runs each in a process of its own). S3TESTS has no biosfn: the VGA BIOS
# functions read no S3 register (issue #253)
VALIDATE_GROUPS = ('post', 'core', 'vgamodes', 'biosfn', 'vesamodes', 'vesafn', 'bench', 'pass2')


S3TESTS_GROUPS = ('post', 'core', 'vgamodes', 'vesamodes', 'vesafn', 'bench', 'pass2', '764', '765')


# The Trio64V+ Streams Processor registers as the STB Powergraph 64 with the clean ROM read them through
# the new MMIO after a power-on (VGAREGS /M, 6 and 7 December 2026, the same both times; issue #314):
# the data book's power-on values where it gives them (V+ 21), but MM8198 = 00000400h and MM81A0 =
# FFFFFFFFh, and the reserved bits read 1. S3TESTS's group 765 runs on these on the Trio64V+ model
STREAMS_STB_POWER_ON = {
    0x8180: 0, 0x8184: 0, 0x8190: 0, 0x8194: 0, 0x8198: 0x0000_0400, 0x81A0: 0xFFFF_FFFF,
    0x81C0: 0x0FFF_D050, 0x81C4: 0x0FFF_FFFF, 0x81C8: 0x0FFF_01F0, 0x81CC: 0x0FFF_FF00,
    0x81D0: 0x0FFF_FFFF, 0x81D4: 0x0FFF_FFFF, 0x81D8: 0x0FFF_FFFF, 0x81DC: 0x1FFF_FFFF,
    0x81E0: 0x1FFF_F800, 0x81E4: 0x1FFF_F800, 0x81E8: 0x1FFF_F000, 0x81EC: 0x1FF0_3000,
    0x81F0: 0x1FFF_37FF, 0x81F4: 0x1FFF_37FF, 0x81F8: 0x1FFF_37FF, 0x81FC: 0x1FFF_37FF}


# S3TESTS's INFO line after the Streams mode lines (#325): % (changed reads, reads)
STREAMS_UNDEF_RE = r'Streams without a power-on value +%d of %d reads changed'


TOOL_GROUPS = {'validate': VALIDATE_GROUPS, 's3tests': S3TESTS_GROUPS}


GROUP_SKIP = re.compile(r'^\S+ +Group (\w+): .*  SKIP: not selected \(/G\)\r?$', re.M)


# the groups whose results depend on the memory size, run again at 1 MB whatever --vram is: the
# 1 MB cards (the 764-P, the ST775C) fail what the 2 MB default does not show (issue #102); the same
# three groups of both tools
VALIDATE_MB = (('vesamodes', 1), ('vesafn', 1), ('bench', 1), ('764', 1), ('765', 1))


def tool_lines(c: Ctx, com: bytes, tool: str, args: str, save: str) -> dict[str, set[str]]:
    """One run of tool (VALIDATE or S3TESTS) with args on a machine of its own: {line name: the
    statuses it had} of its result lines, the SKIP lines of groups left out not counted."""
    m = c.machine()
    if tool == 's3tests' and Machine.chip == 'vplus':
        m.attach_streams(STREAMS_STB_POWER_ON)
    r = m.run_com(com, args, max_insn=12_000_000_000)
    c.save(save, r)
    check(r.exit and r.exit[0] == 'exit', '%s %s did not end: %s' % (tool.upper(), args, r.exit))
    out: dict[str, set[str]] = {}
    for _, name, st, _ in validate_results(GROUP_SKIP.sub('', r.stdout.decode('latin1'))):
        out.setdefault(name, set()).add(st)
    return out


def no_time(out: bytes | bytearray) -> bytes:
    """The output without the 'Time spent:' line of VALIDATE (the run time differs with /V)."""
    return re.sub(rb'Time spent: [0-9.]+ s\r\n', b'', bytes(out))


def need_nasm() -> str:
    """The assembler's path (--nasm); a SKIP without one."""
    nasm = shutil.which(NASM)
    if not nasm:
        raise Skip('%s not found (--nasm)' % NASM)
    return nasm


def build_validate_cut(tmp: str, name: str, cuts: list[tuple[str, str]], tool: str = 'validate') -> bytes:
    """VALIDATE (or S3TESTS, tool) assembled in tmp as name.asm with each cut (a text found once in
    the tool's source, its replacement) made: the builds below, each a part of the tool alone."""
    nasm = need_nasm()
    t = open(os.path.join(TOOLS, tool, tool + '.asm')).read()
    for a, b in cuts:
        check(t.count(a) == 1, 'cannot cut %s.asm at %r' % (tool, a[:40]))
        t = t.replace(a, b)
    src = os.path.join(tmp, name + '.asm')
    open(src, 'w').write(t)
    out = os.path.join(tmp, name.upper() + '.COM')
    inc = [os.path.join(TOOLS, d) + os.sep for d in ('common', 'validate')]
    subprocess.run([nasm, '-f', 'bin'] + ['-i' + i for i in inc] + ['-o', out, src], check=True, cwd=tmp)
    return open(out, 'rb').read()


ENV_OK = 'Environment check OK'


ENV_ERROR = re.compile(r'^Environment check: ERROR, INT 10h is hooked by a program resident in DOS at '
                       r'([0-9A-F]{4}):[0-9A-F]{4}(\r\n\(behind VGALOG, which RUNTESTS loads and the check allows\))?\.\r?$', re.M)


VLOG_GROUPS = '/V /S /G vesamodes,vesafn,bench'   # the VRAM test, the planar modes and the planar pages


def rom_id(rom: bytes) -> str:
    """What VALIDATE's D:ENV VROMID= names (vdebug.inc vromid): in our ROM the build line after
    "Build ", up to the first blank or CR (at most 64); else the first run of 12 or more printable
    characters (20h-7Eh, at most 64, trailing spaces off) in the ROM's size, or 'none'."""
    last = (rom[2] * 512 or 0x10000) - 1
    b = rom.find(b'Build reinVGA-', 0, last + 1)
    if b >= 0:
        return re.split(rb'[\x00-\x20]', rom[b + 6:b + 6 + 64])[0].decode('ascii')
    i = 0
    while i <= last:
        n = d = 0
        while i + n <= last and n < 64 and 0x20 <= rom[i + n] <= 0x7E:
            n += 1
            if rom[i + n - 1] != 0x20:
                d = n
        if d >= 12:
            return rom[i:i + d].decode('ascii')
        i += n + 1
    return 'none'


def vlog_faults(m: Machine) -> None:
    """The two faults of the 25 November 2026 card runs, put into the model: the planar window shows
    bank 0 whatever the page (every planar bank aliased, issue #99) and, in the packed window, bit 15 of
    the upper dword of each 64-bit memory word reads 0 (byte 5, bit 7: the 2 MB 764-P card)."""
    wkey = m._wkey

    def aliased() -> tuple[str, int]:
        kind, base = wkey()
        return (kind, 0) if kind == 'planar' else (kind, base)

    def md47(uc: Any, acc: int, addr: int, size: int, val: int, ud: Any) -> None:
        if m.win[0] != 'packed':
            return
        for a in range(addr, addr + size):
            if a % 8 == 5:
                b = uc.mem_read(a, 1)[0]
                if b & 0x80:
                    uc.mem_write(a, bytes([b & 0x7F]))
    setattr(m, '_wkey', aliased)
    m.mu.hook_add(UC_HOOK_MEM_READ, md47, None, 0xA0000, 0xAFFFF)


def vlog_lines(out: str, dl: list[str], what: str) -> None:
    """Every result line of stdout is a whole D:RES record (the name, the details and the verdict),
    apart from the timed lines (nothing is logged in timed code) and the SKIP lines (D:SKIP)."""
    res = {l[len('D:RES '):] for l in dl if l.startswith('D:RES ')}
    lines = [l for l in out.split('\r\n') if re.match(r'(%s) +\S' % '|'.join(CATS), l)
             and re.search(r'  (PASS|FAIL [0-9A-F]{4}|WARN [0-9A-F]{2}|INFO)$', l) and 'Time:' not in l]
    check(lines, '%s: no result lines' % what)
    miss = [l for l in lines if l not in res]
    check(not miss, '%s: %d result lines not a D:RES record, first %r' % (what, len(miss), miss[:1]))
    dbl = [l for l in dl if l.startswith('D:RES') and 'D:RES' in l[5:]]
    check(not dbl, '%s: D:RES record with a second D:RES in it: %r' % (what, dbl[:1]))


def vlog_clean(c: Ctx, out: str, dl: list[str], tool: str = 'validate') -> None:
    """A run without faults: the ROM named, every result a D:RES record, the VESA tests named with
    their mode; VALIDATE: no D:PLN and each planar page read back right (D:PPG); S3TESTS: D:VRS with no
    error and CR6A = bank*4 in each planar page (D:PPG)."""
    size = c.rom[2] * 512 or 0x10000
    env = [l for l in dl if l.startswith('D:ENV SYSBIOS=')]
    check(env and env[0].endswith(' CRC=%08X' % zlib.crc32(c.rom[:size])), 'D:ENV CRC wrong: %r' % env[:1])
    check('D:ENV VROMID=' + rom_id(c.rom) in dl, 'no D:ENV VROMID=%s' % rom_id(c.rom))
    vlog_lines(out, dl, 'clean run')
    vesa = [l for l in dl if l.startswith('D:TEST VESA')]
    check(vesa and all(re.fullmatch(r'D:TEST VESA [0-9A-F]{4}( linear)?', l) for l in vesa),
          'D:TEST VESA without the mode: %r' % [l for l in vesa if not re.fullmatch(r'D:TEST VESA [0-9A-F]{4}.*', l)][:1])
    if tool == 's3tests':
        vrs = [l for l in dl if l.startswith('D:VRS')]
        check([l.split()[1] for l in vrs] == ['pat=00000000', 'pat=FFFFFFFF'], 'D:VRS records: %r' % vrs)
        check(all(' err=0 or=00000000:00000000 lanes=0 0 0 0 0 0 0 0' in l for l in vrs), 'D:VRS errors: %r' % vrs)
        for l in dl:
            if l.startswith('D:PPG'):
                m = re.fullmatch(r'D:PPG bank=([0-9A-F]{2}) CR6A=([0-9A-F]{2})', l)
                check(m is not None and int(m.group(2), 16) & 0x3F == int(m.group(1), 16) * 4, 'D:PPG %r' % l)
        return
    check(not [l for l in dl if l.startswith('D:PLN')], 'D:PLN without a planar error')
    for l in dl:
        if l.startswith('D:PPG'):
            m = re.fullmatch(r'D:PPG bank=([0-9A-F]{2}) exp=([0-9A-F]{8}) got=([0-9A-F]{8})', l)
            check(m is not None and m.group(2) == m.group(3) == '5A5A00' + m.group(1), 'D:PPG %r' % l)


def vlog_faulty(out: str, dl: list[str], tool: str = 'validate') -> None:
    """The faulty run. S3TESTS: D:VRS names bit 15 of the upper dword in byte lane 5 alone, with the
    count the VRAM line prints. VALIDATE: the planar check logs its wrong bytes (D:PLN) and the planar
    pages every bank (D:PPG, all showing bank 0's last write), each followed by a register dump in the
    mode."""
    vlog_lines(out, dl, 'faulty run')
    if tool == 's3tests':
        vr = re.search(r'VRAM all banks.* ([0-9]+) errors, first at', out)
        check(vr is not None, 'the VRAM test found no error')
        assert vr is not None
        vrs = [re.fullmatch(r'D:VRS pat=([0-9A-F]{8}) err=([0-9]+) or=([0-9A-F:]{17}) lanes=0 0 0 0 0 ([0-9]+) 0 0', l)
               for l in dl if l.startswith('D:VRS')]
        check(len(vrs) == 2 and all(m and m.group(3) == '00008000:00000000' and m.group(2) == m.group(4) for m in vrs),
              'D:VRS records do not name bit 15 of the upper dword in lane 5: %r' % [l for l in dl if l.startswith('D:VRS')])
        check(sum(int(m.group(2)) for m in vrs if m) == int(vr.group(1)), 'D:VRS errors do not add up to the VRAM line')
        return
    pl = [i for i, l in enumerate(dl) if l.startswith('D:PLN')]
    if re.search(r'VESA 0104 .*plane 00 @00000000 .*FAIL 0020', out):
        check(pl and dl[pl[0] + 1].startswith('D:REG'), 'no D:PLN record or no register dump after the first')
    pg = [i for i, l in enumerate(dl) if l.startswith('D:PPG')]
    if Machine.vram >= 2:
        check(len(pg) == Machine.vram * 4, '%d D:PPG records, expected %d' % (len(pg), Machine.vram * 4))
        last = '5A5A%04X' % (len(pg) - 1)
        check(all(dl[i].split()[3] == 'got=' + last for i in pg), 'D:PPG: not every bank shows %s' % last)
        check(dl[pg[-1] + 1].startswith('D:REG'), 'no register dump after the planar pages: %r' % dl[pg[-1] + 1])


def vlog_run(c: Ctx, tool: str, groups: str) -> str:
    """t_validate_vlog and t_s3tests_vlog: tool (validate or s3tests) /V with groups, clean, on the
    console, with the faults of vlog_faults and with them at 1 MB."""
    tn = tool.upper()
    com = c.tool(tn + '.COM')
    dbg = tn + '.DBG'
    r0 = c.machine().run_com(com, groups)
    c.save(tn[:3] + 'VLOG', r0)
    check(r0.exit and r0.exit[0] == 'exit', '%s did not end: %s' % (tn, r0.exit))
    out0 = r0.stdout.decode('latin1')
    d0 = check_dbg(r0.files.get(dbg), dbg)
    vlog_clean(c, out0, d0, tool)
    r1 = c.machine().run_com(com, groups, stdout_is_file=False)
    check(no_time(r1.stdout) == no_time(r0.stdout), '%s on the console prints other text than to a file' % tn)
    d1 = check_dbg(r1.files.get(dbg), dbg + ' (console)')
    check([l for l in d1 if l.startswith('D:RES')] == [l for l in d0 if l.startswith('D:RES')],
          'the D:RES records differ on the console')
    m = c.machine()
    vlog_faults(m)
    r2 = m.run_com(com, groups)
    c.save(tn[:3] + 'VLOGF', r2)
    check(r2.exit and r2.exit[0] == 'exit', '%s did not end with the faults: %s' % (tn, r2.exit))
    vlog_faulty(r2.stdout.decode('latin1'), check_dbg(r2.files.get(dbg), dbg + ' (faults)'), tool)
    saved = Machine.vram                        # the 1 MB cards: no planar pages test
    Machine.vram = 1
    try:
        m = c.machine()
        vlog_faults(m)
        r3 = m.run_com(com, groups)
        c.save(tn[:3] + 'VLOGF1', r3)
        check(r3.exit and r3.exit[0] == 'exit', '%s did not end with the faults at 1 MB: %s' % (tn, r3.exit))
        out3 = r3.stdout.decode('latin1')
        if tool == 'validate':
            check(re.search(r'VESA 0104 .*plane 00 @00000000 .*FAIL 0020', out3) is not None, '1 MB: 0104 does not fail')
        vlog_faulty(out3, check_dbg(r3.files.get(dbg), dbg + ' (faults, 1 MB)'), tool)
    finally:
        Machine.vram = saved
    return '%d D:RES records' % sum(1 for l in d0 if l.startswith('D:RES'))


def ddc_edid() -> bytes:
    """A test EDID block 0 for the DdcMonitor: the header 00 FF FF FF FF FF FF 00, 119 bytes that differ
    from one another in a fixed pattern, and the last byte making the sum of the 128 bytes 00h (VESA
    EDID, RBIL table 00127). Not a real monitor's EDID: the tests only follow the bytes through."""
    edid = bytearray([0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00] + [(i * 37 + 11) & 0xFF for i in range(8, 127)])
    edid.append(-sum(edid) & 0xFF)
    return bytes(edid)


def vesa_listed(m: Machine, limit: int) -> list[int]:
    """The 4F00h mode list, its first `limit` entries (up to the FFFFh end), in list order and with
    repeats; uses 3000:0000-01FF."""
    m.mu.mem_write(0x30000, b'VBE2' + bytes(508))
    m.int10(0x4F00, es=0x3000, di=0)
    loff, lseg = struct.unpack('<HH', m.mem(0x3000E, 4))
    out = []
    for k in range(limit):
        v = word(m, lseg * 16 + loff + 2 * k)
        if v == 0xFFFF:
            break
        out.append(v)
    return out


def vbe_fixture(m: Machine, fn: Callable[[Machine, dict[str, int]], dict[str, int] | None]) -> None:
    """A test fixture on the INT 10h entry of machine m (after POST): fn(m, regs) sees each call
    (regs: 'ax', 'bx', 'cx', 'es', 'di') and returns None to let the BIOS run it, or a dict of
    registers ('ax' ...) to return at once with those set, as if the BIOS had done so."""
    seg, off = m.post_entry
    entry = seg * 16 + off
    def hit(uc: Any, addr: int, size: int, ud: Any) -> None:
        g = lambda n: uc.reg_read(n)
        regs = {'ax': g(UC_X86_REG_AX), 'bx': g(UC_X86_REG_BX), 'cx': g(UC_X86_REG_CX),
                'es': g(UC_X86_REG_ES), 'di': g(UC_X86_REG_DI)}
        ret = fn(m, regs)
        if ret is None:
            return
        for k, v in ret.items():
            uc.reg_write({'ax': UC_X86_REG_AX, 'bx': UC_X86_REG_BX}[k], v)
        ss, sp = g(UC_X86_REG_SS), g(UC_X86_REG_SP)
        ip, cs, fl = struct.unpack('<HHH', uc.mem_read(ss * 16 + sp, 6))
        uc.reg_write(UC_X86_REG_SP, (sp + 6) & 0xFFFF)
        uc.reg_write(UC_X86_REG_EFLAGS, (g(UC_X86_REG_EFLAGS) & ~0xFFFF) | fl)
        uc.reg_write(UC_X86_REG_CS, cs)
        uc.reg_write(UC_X86_REG_IP, ip)
    m.mu.hook_add(UC_HOOK_CODE, hit, None, entry, entry)
    m.mu.ctl_remove_cache(entry, entry + 1)


def vesa_supported(m: Machine) -> list[int]:
    """The modes of the 4F00h list that 4F01h marks as supported; uses 3000:0000-05FF."""
    m.mu.mem_write(0x30000, b'VBE2' + bytes(508))
    m.int10(0x4F00, es=0x3000, di=0)
    loff, lseg = struct.unpack('<HH', m.mem(0x3000E, 4))
    out = []
    for k in range(120):
        v = word(m, lseg * 16 + loff + 2 * k)
        if v == 0xFFFF:
            break
        r = m.int10(0x4F01, cx=v, es=0x3000, di=0x400)
        if r['ax'] == 0x004F and m.mem(0x30400, 1)[0] & 1:
            out.append(v)
    return out


def mode_cat(mode: int) -> str:
    """The category of a BIOS mode: the IBM adapter that introduced it, VBE for VESA modes."""
    if mode >= 0x100:
        return 'VBE'
    mode &= 0x7F
    return 'MDA' if mode in (7, 0x0F) else 'CGA' if mode <= 6 else 'EGA' if 0x0D <= mode <= 0x10 else 'VGA'


def tty_text_lines(lines: list[str], what: str, name: str = 'AH=0Eh text') -> dict[int, str]:
    """VALIDATE's 'AH=0Eh text in mode xxxx' result lines (dtext, issue #77), or those of another name
    ('BIOS output', doone, issue #74), by mode, each mode once."""
    out: dict[int, str] = {}
    for l in lines:
        mm = re.match(re.escape(name) + r' in mode ([0-9A-F]{4}) .*  (PASS|FAIL [0-9A-F]+|WARN [0-9A-F]+|INFO)$', l)
        if mm:
            k = int(mm.group(1), 16)
            check(k not in out, '%s: %s in mode %04X twice' % (what, name, k))
            out[k] = l.strip()
    return out


def vbe_version(m: Machine) -> int:
    """The VBE version 4F00h reports (0 when it fails); uses 3000:0000-01FF."""
    m.mu.mem_write(0x30000, b'VBE2' + bytes(508))
    r = m.int10(0x4F00, es=0x3000, di=0)
    return word(m, 0x30004) if r['ax'] == 0x004F else 0


def word(m: Machine, a: int) -> int:
    return struct.unpack('<H', m.mem(a, 2))[0]


class RomTest:
    """A test of the rom_test.py kind: it calls the ROM directly through a Recorder (RomCtx) and
    returns nothing. tests.py runs it on a machine of its own, from the POST snapshot of ROM_POST_CACHE
    (none when POST_CACHE_OFF); rom_test.py (make vbios-test) runs fn alone."""

    def __init__(self, fn: Callable[[RomCtx], object]) -> None:
        self.fn = fn

    def __call__(self, c: Ctx) -> str:
        rc = RomCtx(c.rom, None if POST_CACHE_OFF else ROM_POST_CACHE)
        self.fn(rc)
        return '; '.join(rc.notes)


def bda(m: Machine, off: int, n: int = 1) -> int:
    """The byte (n=1) or word (n=2) at 0040:off."""
    return int.from_bytes(m.mem(0x400 + off, n), 'little')


# mode: text or graphics, columns, rows, character height, width, height, buffer, refresh (Hz);
# IBM VGA BIOS (the PS/2 modes; 200-line modes double scanned to 400 lines at 70 Hz)
MODES = {
    0x00: ('text', 40, 25, 16, 360, 400, 0xB8000, 70),
    0x01: ('text', 40, 25, 16, 360, 400, 0xB8000, 70),
    0x02: ('text', 80, 25, 16, 720, 400, 0xB8000, 70),
    0x03: ('text', 80, 25, 16, 720, 400, 0xB8000, 70),
    0x04: ('gfx', 40, 25, 8, 320, 200, 0xB8000, 70),
    0x05: ('gfx', 40, 25, 8, 320, 200, 0xB8000, 70),
    0x06: ('gfx', 80, 25, 8, 640, 200, 0xB8000, 70),
    0x07: ('text', 80, 25, 16, 720, 400, 0xB0000, 70),
    0x0D: ('gfx', 40, 25, 8, 320, 200, 0xA0000, 70),
    0x0E: ('gfx', 80, 25, 8, 640, 200, 0xA0000, 70),
    0x0F: ('gfx', 80, 25, 14, 640, 350, 0xA0000, 70),
    0x10: ('gfx', 80, 25, 14, 640, 350, 0xA0000, 70),
    0x11: ('gfx', 80, 30, 16, 640, 480, 0xA0000, 60),
    0x12: ('gfx', 80, 30, 16, 640, 480, 0xA0000, 60),
    0x13: ('gfx', 40, 25, 8, 320, 200, 0xA0000, 70),
}


def ega64(i: int) -> list[int]:
    """The EGA colour i (bits rgbRGB): primary bits add 2Ah, secondary bits 15h."""
    return [(i >> b & 1) * 0x2A + (i >> (b + 3) & 1) * 0x15 for b in (2, 1, 0)]


# The VBE 1.2 modes this ROM lists (VBE12 4, standards/vesa/vbe12.txt), in the order of the list,
# and what each must be, from the public sources and the project's choices, not from the ROM's
# generator (src/rom/vesaparm.py): XResolution, YResolution (characters in a text mode), the memory
# model, BitsPerPixel, the timing (pixel clock in MHz, pixels and lines a frame, the polarities of
# HSYNC and VSYNC) and the cell height. Timings: DMT 1.0 rev. 13 at 60 Hz (checked against dmt113.py by
# rom.image.dmt_timings), the
# IBM 400- and 350-line timings (VGATEST, bios-rules MODE-11), the 320x200 modes as the 400-line
# timing at half the pixel clock, double-scanned, and the 132-column text modes on a line of 1240
# pixels at the pixel clock for spec C's measured 70.53 Hz at 449 lines (open question 1; 132
# character clocks, front porch 3, sync 12, back porch 8, project choice), at most 40 MHz (open
# question 18, issue #232). Not listed: 106h, 118h and 119h-11Bh (their DMT pixel clocks are above
# the data book's limits, T32/64 table 8-1, CLK-1). VBE12_HELD: none now; 109h-10Ch were held back
# from ROM 0.1.16 (issue #98: at 41.5 MHz they locked up the DSP-3364P with CR31 bit 6 on and showed
# a garbled picture without it) until issue #232.
_T480 = (25.175, 800, 525, '-', '-')


_T400 = (25.175, 800, 449, '-', '+')


_T600 = (40.000, 1056, 628, '+', '+')


_T768 = (65.000, 1344, 806, '-', '-')


_T1024 = (108.000, 1688, 1066, '+', '+')


_T132 = 1240 * 449 * 70.53 / 1e6


_T320 = (25.175 / 2, 400, 449, '-', '+')


VBE12_MODES = {
    0x100: (640, 400, 4, 8, _T400, 16), 0x101: (640, 480, 4, 8, _T480, 16),
    0x102: (800, 600, 3, 4, _T600, 16), 0x103: (800, 600, 4, 8, _T600, 16),
    0x104: (1024, 768, 3, 4, _T768, 16), 0x105: (1024, 768, 4, 8, _T768, 16),
    0x107: (1280, 1024, 4, 8, _T1024, 16),
    0x108: (80, 60, 0, 4, _T480, 8), 0x109: (132, 25, 0, 4, (_T132, 1240, 449, '-', '+'), 16),
    0x10A: (132, 43, 0, 4, (_T132, 1240, 449, '+', '-'), 8), 0x10B: (132, 50, 0, 4, (_T132, 1240, 449, '-', '+'), 8),
    0x10C: (132, 60, 0, 4, (_T132, 1240, 525, '-', '-'), 8),
    0x10D: (320, 200, 6, 15, _T320, 8), 0x10E: (320, 200, 6, 16, _T320, 8), 0x10F: (320, 200, 6, 32, _T320, 8),
    0x110: (640, 480, 6, 15, _T480, 16), 0x111: (640, 480, 6, 16, _T480, 16), 0x112: (640, 480, 6, 32, _T480, 16),
    0x113: (800, 600, 6, 15, _T600, 16), 0x114: (800, 600, 6, 16, _T600, 16), 0x115: (800, 600, 6, 32, _T600, 16),
    0x116: (1024, 768, 6, 15, _T768, 16), 0x117: (1024, 768, 6, 16, _T768, 16),
}


VBE12_HELD: tuple[int, ...] = ()


VBE12_LISTED = sorted(set(VBE12_MODES) - set(VBE12_HELD))


# the colour fields 1Fh-26h (VBE12 6.3): 1:5:5:5, 5:6:5, 8:8:8 with a reserved byte at the top
VBE12_MASKS = {15: (5, 10, 5, 5, 5, 0, 1, 15), 16: (5, 11, 6, 5, 5, 0, 0, 0), 32: (8, 16, 8, 8, 8, 0, 8, 24)}


# the modes the text and pixel calls draw in through the banks (vga/gfx/vesa.inc, issues #74 and #77):
# packed at 8 bits and direct colour
TTY_MODES = [mode for mode in VBE12_LISTED if VBE12_MODES[mode][2] == 6 or VBE12_MODES[mode][2:4] == (4, 8)]


def tty_bytes(bpp: int) -> int:
    """The bytes of a pixel at bpp bits in a TTY_MODES mode."""
    return {8: 1, 15: 2, 16: 2, 32: 4}[bpp]


def tty_pixel(m: Machine, index: int, bpp: int) -> int:
    """The pixel of DAC entry index in a TTY_MODES mode of bpp bits: at 8 bits the entry itself (issue
    #74); in a direct colour mode (issue #77) each 6-bit DAC value (AH=10h AL=15h: DH red, CH green, CL
    blue) widened to 8 bits with its top bits repeated below, its top MaskSize bits at FieldPosition
    (VBE12 6.3, VBE12_MASKS)."""
    if bpp == 8:
        return index
    r = m.int10(0x1015, bx=index)
    rgb = (r['dx'] >> 8 & 0x3F, r['cx'] >> 8 & 0x3F, r['cx'] & 0x3F)
    masks = VBE12_MASKS[bpp]
    pixel = 0
    for k, v in enumerate(rgb):
        size, pos = masks[2 * k], masks[2 * k + 1]
        pixel |= ((v << 2 | v >> 4) >> (8 - size)) << pos
    return pixel


def tty_cell(m: Machine, mode: int, row: int, col: int, code: int, pixel: int, bg: int = 0) -> str:
    """'' when the cell at row, col of TTY_MODES mode mode holds the INT 43h glyph of code, its 1
    bits pixel and its 0 bits bg, else what differs (the lines from video memory offset 0, 4F06h's
    bytes a line as the mode set leaves them). Code 0, the blank glyph, checks a cell filled with bg."""
    x, _, _, bpp, _, cell = VBE12_MODES[mode]
    pb = tty_bytes(bpp)
    off, seg = struct.unpack('<HH', m.mem(0x43 * 4, 4))
    glyph = m.mem(seg * 16 + off + code * cell, cell)
    m.sync()
    for line in range(cell):
        for i in range(8):
            a = ((row * cell + line) * x + col * 8 + i) * pb
            got = int.from_bytes(m.vram[a:a + pb], 'little')
            want = pixel if glyph[line] & (0x80 >> i) else bg
            if got != want:
                return 'cell %d,%d (%02Xh): line %d pixel %d is %X, not %X' % (row, col, code, line, i, got, want)
    return ''


# Hooks the dirty-*.py files may replace: they are executed into tests.py's namespace, and tests.py
# puts their versions of these two in HOOKS. The clean tests make no difference between ROMs, so
# without them these are no-ops (leak review of 21 November 2026).
HOOKS: dict[str, Callable[..., None]] = {}


def identify_rom(ctx: Ctx) -> None:
    """Set ctx.ours/vours/tours for the dirty tests. Clean default: nothing."""
    if 'identify_rom' in HOOKS:
        HOOKS['identify_rom'](ctx)


def vendor_checks(c: Ctx, test: str, **data: Any) -> None:
    """Extra checks of the dirty side for a clean test (test = its name, data = what it measured).
    The three tests the dirty side checks pass the names they had before 11 December 2026, which it
    knows them by: 'validate_vbe' (validate.vesafn), 'vbeshow' (tool.vbeshow.run) and 'vgalog_mem'
    (tool.vgalog.memory). Clean default: none."""
    if 'vendor_checks' in HOOKS:
        HOOKS['vendor_checks'](c, test, **data)


IMAGE = 32 * 1024


CALL = 0x7D00                                    # where the extra far calls are placed


class Recorder(Machine):
    """Machine that records port 42h/43h/61h writes and INT 10h calls. The
    unicorn hooks hold the bound methods from __init__, so recording has to
    happen in overrides, not by swapping attributes after the fact."""

    def __init__(self, rom: bytes) -> None:
        self.p43: list[int] = []
        self.p42: list[int] = []
        self.p61: list[int] = []
        self.raw: list[tuple[int, int]] = []
        self.p46e8: list[int] = []               # Video Subsystem Enable writes (AH=12h BL=32h)
        self.p3c3: list[int] = []                # 3C3h writes (chip_video_on, AH=12h BL=32h; issue #58)
        self.wake: list[tuple[int, int]] = []    # 46E8h, 102h, 3C3h writes before the chip is used
        self.used = False                        # a sequencer or CRTC data write was seen
        self.t_wake: int | None = None           # the machine time of the first 46E8h write
        self.i10: list[int] = []                 # AH of every INT 10h call
        self.tty = bytearray()                   # AL of every AH=0Eh call
        self.tlog: list[tuple[int, int, int, int]] | None = None   # (time, port, size, value) of OUTs
        super().__init__(rom)

    def _out(self, uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        if port == 0x43:
            self.p43.append(val)
        elif port == 0x42:
            self.p42.append(val)
        elif port == 0x61:
            self.p61.append(val)
        elif port == 0x46E8:
            self.p46e8.append(val)
            if self.t_wake is None:
                self.t_wake = self.t
        elif port == 0x3C3:
            self.p3c3.append(val)
        if port in (0x3C5, 0x3D5, 0x3B5) or (port in (0x3C4, 0x3D4, 0x3B4) and size == 2):
            self.used = True                     # a data write, also as the high byte of an index word
        elif port in (0x46E8, 0x102, 0x3C3) and not self.used:
            self.wake.append((port, val))
        if port in (0x42, 0x43):
            self.raw.append((port, val))
        if self.tlog is not None:
            self.tlog.append((self.t, port, size, val))
        return Machine._out(self, uc, port, size, val, ud)

    def _intr(self, uc: Any, n: int, ud: Any) -> None:
        if n == 0x10:
            ax = uc.reg_read(UC_X86_REG_AX)
            self.i10.append(ax >> 8)
            if ax >> 8 == 0x0E:
                self.tty.append(ax & 0xFF)
        return Machine._intr(self, uc, n, ud)

    def far_call(self, code: bytes, limit: int = 50_000_000) -> None:
        """Run code (ending in HLT) at 0000:7D00 on a fresh stack."""
        self.mu.mem_write(CALL, code)
        # unicorn keeps the code it translated at CALL for an earlier call: drop it, or a second
        # far call runs (part of) the first one's code
        self.mu.ctl_remove_cache(CALL, CALL + 0x100)
        for reg, v in ((UC_X86_REG_CS, 0), (UC_X86_REG_SS, 0), (UC_X86_REG_SP, 0x7000),
                       (UC_X86_REG_EFLAGS, 0x202)):
            self.mu.reg_write(reg, v)
        self.mu.emu_start(CALL, CALL + len(code) - 1, count=limit)
        ip = self.mu.reg_read(UC_X86_REG_IP)
        check(self.mu.reg_read(UC_X86_REG_CS) == 0 and ip == CALL + len(code) - 1,
              'the call did not return (stopped at %04X:%04X)'
              % (self.mu.reg_read(UC_X86_REG_CS), ip))


# what Recorder records (the port writes and INT 10h calls of POST), kept with a POST snapshot
RECORDED = ('p43', 'p42', 'p61', 'raw', 'p46e8', 'p3c3', 'wake', 'used', 'i10', 'tty')


class RomCtx:
    """The ROM file, and one machine that has run POST (shared by the tests that only look).
    cache: POST snapshots by model and ROM (tests.py passes its own): a Recorder starts from one,
    with what POST recorded, instead of running POST again."""

    def __init__(self, data: bytes, cache: dict[tuple[Any, ...], dict[str, Any]] | None = None) -> None:
        self.data = data
        self.rom = data[:IMAGE]                  # the image the BIOS copies
        self._m: Recorder | None = None
        self._vec: tuple[int, int] | None = None
        self.notes: list[str] = []
        self.cache = cache

    def posted(self) -> tuple[Recorder, tuple[int, int]]:
        if self._m is None:
            self._m = Recorder(self.rom)
            key = (Machine.chip, chip_ids(), Machine.vram, Machine.fast_page, self.rom)
            snap = None if self.cache is None else self.cache.get(key)
            if snap is None:
                self._vec = self._m.post()
                if self.cache is not None:
                    self.cache[key] = {'post': self._m.post_snapshot(),
                                       'rec': copy.deepcopy({k: getattr(self._m, k) for k in RECORDED})}
            else:
                self._vec = self._m.load_post_snapshot(snap['post'])
                for k, v in copy.deepcopy(snap['rec']).items():
                    setattr(self._m, k, v)
        assert self._vec is not None
        return self._m, self._vec

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    def hooked(self) -> tuple[Recorder, tuple[int, int]]:
        m, vec = self.posted()
        if vec[0] != 0xC000:
            raise Skip('the ROM has no INT 10h handler yet (vector %04X:%04X)' % vec)
        return m, vec


def i10x(ah: int, al: int = 0, bh: int = 0, cx: int = 0, dx: int = 0) -> bytes:
    """mov bh,BH ; mov cx,CX ; mov dx,DX ; mov ax,AH:AL ; int 10h"""
    return (bytes([0xB7, bh, 0xB9]) + struct.pack('<H', cx) + bytes([0xBA]) + struct.pack('<H', dx)
            + bytes([0xB8, al, ah, 0xCD, 0x10]))


def font_call(m: Recorder, ax: int, bx: int = 0, cx: int = 0, dx: int = 0, es: int = 0,
              bp: int = 0) -> list[int]:
    """INT 10h with these registers; AX, BX, CX, DX, BP, ES as returned."""
    def w(v: int) -> bytes:
        return struct.pack('<H', v)
    m.far_call(b'\xB8' + w(es) + b'\x8E\xC0\xBD' + w(bp) + b'\xBB' + w(bx) + b'\xB9' + w(cx)
               + b'\xBA' + w(dx) + b'\xB8' + w(ax) + b'\xCD\x10\xF4')
    return [m.mu.reg_read(r) & 0xFFFF for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                                                 UC_X86_REG_EDX, UC_X86_REG_EBP, UC_X86_REG_ES)]


def fonts(m: Recorder) -> None:
    """The checks of t_int10_fonts (its entry in the module docstring)."""
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    call = functools.partial(font_call, m)

    def bda(a: int, n: int = 1) -> int:
        """The BIOS data at 0040:a, n bytes."""
        return int.from_bytes(m.mem(0x400 + a, n), 'little')

    def plane2(off: int, n: int) -> bytes:
        """n bytes of plane 2 from off."""
        return bytes(m.planes[2][off:off + n])

    def vector(n: int) -> tuple[int, int]:
        """Interrupt vector n as (segment, offset)."""
        off, seg = struct.unpack('<HH', m.mem(n * 4, 4))
        return seg, off

    cr, sr, gc = m.r['crtc'], m.r['seq'], m.r['gc']
    # AX=1130h (B1130-1 to B1130-4)
    ptr = {}
    for bh in range(8):
        ax, bx, cx, dx, bp, es = call(0x1130, bx=bh << 8, dx=0xFF00)
        check(cx == 16 and dx == 0xFF18, 'AX=1130h BH=%02Xh: CX %04X DX %04X, expected 16 and DH as given, '
              'DL 18h' % (bh, cx, dx))
        ptr[bh] = (es, bp)
    check(ptr[0] == vector(0x1F) and ptr[1] == vector(0x43),
          'AX=1130h BH=00h/01h are not the INT 1Fh/43h vectors: %s %s' % (ptr[0], ptr[1]))
    check(all(ptr[bh][0] == 0xC000 for bh in range(2, 8)) and len({ptr[bh] for bh in range(2, 8)}) == 6,
          'AX=1130h BH=02h-07h: %s' % [ptr[bh] for bh in range(2, 8)])
    check(ptr[4][1] == ptr[3][1] + 1024, 'AX=1130h BH=04h is not BH=03h + 1024')
    f16, f14, f8 = (m.mem(ptr[bh][0] * 16 + ptr[bh][1], 4096) for bh in (6, 2, 3))
    check(f16[0x41 * 16:0x42 * 16] == plane2(0x41 * 32, 16) != bytes(16),
          'AX=1130h BH=06h: glyph 41h is not the one mode 03h loaded')
    ax, bx, cx, dx, bp, es = call(0x1130, bx=0x0800, cx=0x1234, dx=0x5678, es=0x1111, bp=0x2222)
    check((bx, cx, dx, bp, es) == (0x0800, 0x1234, 0x5678, 0x2222, 0x1111), 'AX=1130h BH=08h changed registers')

    # AX=1100h (B1100-1 to B1100-6): 2 glyphs of 16 bytes for codes 80h, 81h of block BL
    user = bytes(range(1, 33))
    m.mu.mem_write(0x6000, user)
    m.mu.mem_write(0xB8000, b'T\x1ET\x1E')        # text, kept by the load
    for bl, base in ((0, 0), (2, 0x8000), (5, 0x6000)):
        p2 = bytearray(m.planes[2][0:0x10000])   # slots 7Fh-82h EEh, through the planes setter, which
        p2[base + 0x7F * 32:base + 0x83 * 32] = b'\xEE' * 128      # keeps the model's window in step
        m.planes = [m.planes[0][0:0x10000], m.planes[1][0:0x10000], p2]
        # the caller's sequencer index 01h, graphics controller index 05h: kept (CONV-9)
        m.far_call(b'\xBA\xC4\x03\xB0\x01\xEE\xBA\xCE\x03\xB0\x05\xEE\xF4')
        call(0x1100, bx=0x1000 | bl, cx=2, dx=0x80, bp=0x6000)
        slot = base + 0x80 * 32
        check(plane2(slot, 16) == user[:16] and plane2(slot + 32, 16) == user[16:],
              'AX=1100h BL=%d: the glyphs are not at %05Xh' % (bl, slot))
        check(plane2(slot + 16, 16) == b'\xEE' * 16 and plane2(base + 0x7F * 32, 32) == b'\xEE' * 32
              and plane2(base + 0x82 * 32, 32) == b'\xEE' * 32, 'AX=1100h BL=%d wrote outside its glyphs' % bl)
        check((m.r['si'], m.r['gi']) == (1, 5), 'AX=1100h: indexes %02X %02X, expected 01 05'
              % (m.r['si'], m.r['gi']))
    check(m.mem(0xB8000, 4) == b'T\x1ET\x1E', 'AX=1100h changed the text')
    got = [sr.get(i, 0) for i in (2, 3, 4)] + [gc.get(i, 0) for i in (4, 5, 6)] + [bda(0x85, 2), bda(0x84)]
    check(got == [0x03, 0x00, 0x02, 0x00, 0x10, 0x0E, 16, 24], 'after AX=1100h: SR02-04, GR04-06, '
          'height, rows - 1 %s, expected the mode\'s 3 0 2 0 10 E, 10, 18' % ['%X' % v for v in got])

    # AX=1103h (B1103-1)
    m.far_call(b'\xBA\xC4\x03\xB0\x01\xEE\xF4')
    call(0x1103, bx=0x0005)
    check(sr.get(3) == 0x05 and m.r['si'] == 1, 'AX=1103h BL=05h: SR03 %02Xh, index %02Xh'
          % (sr.get(3, 0), m.r['si']))
    call(0x1103, bx=0x0000)

    # AX=1111h, 1112h, 1114h (B1110-1 to B1110-9): font, height, rows at 400 lines
    for ax, font, h in ((0x1112, f8, 8), (0x1111, f14, 14), (0x1114, f16, 16)):
        # CR07 bit 1 (vertical display end bit 8) cleared first, so the recalculation has to write
        # CR07 past the CR11 protection: mov dx,3D4h ; mov ax,0E11h ; out dx,ax (CR11 bit 7 = 0) ;
        # mov ax,1D07h ; out dx,ax ; mov ax,8E11h ; out dx,ax (protected again)
        m.far_call(b'\xBA\xD4\x03\xB8\x11\x0E\xEF\xB8\x07\x1D\xEF\xB8\x11\x8E\xEF\xF4')
        call(ax, bx=0)
        rows = 400 // h
        end = rows * h - 1
        what = 'AX=%04Xh' % ax
        check(plane2(0x41 * 32, h) == font[0x41 * h:0x42 * h], '%s: glyph 41h is not the ROM font\'s' % what)
        sizes = (bda(0x85, 2), bda(0x84), bda(0x4C, 2))
        check(sizes == (h, rows - 1, rows * 160), '%s: height, rows - 1, page length %s, expected %s'
              % (what, sizes, (h, rows - 1, rows * 160)))
        vde = cr.get(0x12, 0) | (cr.get(0x07, 0) >> 1 & 1) << 8 | (cr.get(0x07, 0) >> 6 & 1) << 9
        check(cr.get(0x09, 0) & 0x1F == h - 1 and vde == end and cr.get(0x11, 0) & 0x80,
              '%s: CR09 %02Xh, vertical display end %d (expected %d), CR11 %02Xh'
              % (what, cr.get(0x09, 0), vde, end, cr.get(0x11, 0)))
        check((cr.get(0x0A, 0) & 0x1F, cr.get(0x0B, 0) & 0x1F) == (h - 2, h - 1), '%s: CR0A/0B %02X/%02X'
              % (what, cr.get(0x0A, 0), cr.get(0x0B, 0)))
        _, _, cx, dx, _, _ = call(0x1130, bx=0x0000)
        check(cx == h and dx & 0xFF == rows - 1, '%s, then AX=1130h: CX %d DL %d' % (what, cx, dx & 0xFF))
    m.far_call(b'\xB4\x0F\xCD\x10\xF4')
    check(m.mu.reg_read(UC_X86_REG_EAX) & 0xFFFF == 0x5003, 'AH=0Fh after AX=1114h is not mode 03h')
    call(0x1110, bx=0x0000, cx=1, dx=0x41, bp=0x6000)       # BH = 0: nothing
    check(bda(0x85, 2) == 16 and plane2(0x41 * 32, 16) == f16[0x41 * 16:0x42 * 16], 'AX=1110h BH=0 changed something')

    # AX=1120h-1124h (B1120-1, B1120-2, B1121-1 to B1121-3)
    call(0x1120, es=0x1234, bp=0x5678)
    check(vector(0x1F) == (0x1234, 0x5678), 'AX=1120h: INT 1Fh %04X:%04X' % vector(0x1F))
    for ax, bl, dl, cx, want, h, rows in ((0x1121, 0, 20, 10, (0x2000, 0x0100), 10, 20),
                                          (0x1122, 2, 0, 0, ptr[2], 14, 25),
                                          (0x1123, 3, 0, 0, ptr[3], 8, 43),
                                          (0x1124, 1, 0, 0, ptr[6], 16, 14)):
        call(ax, bx=bl, cx=cx, dx=dl, es=0x2000, bp=0x0100)
        check(vector(0x43) == want and bda(0x85, 2) == h and bda(0x84) == rows - 1,
              'AX=%04Xh BL=%d: INT 43h %04X:%04X, height %d, rows - 1 %d; expected %04X:%04X, %d, %d'
              % ((ax, bl) + vector(0x43) + (bda(0x85, 2), bda(0x84)) + want + (h, rows - 1)))

    # undefined AL: nothing changes (B11-1)
    m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    before = plane2(0, 0x2000), bda(0x84), bda(0x85, 2), dict(sr), dict(gc)
    for ax in (0x1105, 0x1113, 0x1115, 0x1125, 0x1131, 0x1140):
        got = call(ax, bx=0x1000, cx=1, dx=0x41, bp=0x6000)
        check(got[:4] == [ax, 0x1000, 1, 0x41] and (plane2(0, 0x2000), bda(0x84), bda(0x85, 2), dict(sr),
              dict(gc)) == before, 'AX=%04Xh changed something' % ax)


# The display FIFO M after 4F02h (CR54 bits 7-3) by mode, with 1 MB and with 2 or 4 MB: each of M + 1
# cycles an entry cycle of 9 MCLKs (T32/64 7.4) within the time the 64- or 128-byte FIFO lasts at
# the MCLK the image under test loads (MODE-137; issue #156: at the bound the cards were clean, above
# it they streaked; MODE-136's old M = 31 streaked), every mode and memory size at the bound (owner,
# 13 December 2026). The planar and text modes keep the VGA modes' 31 (MODE-148). None: the mode
# needs more than 1 MB. set_image_mclk fills it for the image (tests.py, rom_test.py): make builds
# each image at 50.11, 54.89 and 59.96 MHz (86c764_m50.vbi, _m55, _m60; build.py MCLK_SPEEDS) and make
# check tests the _m55 ones. The values here are 50.11 MHz's, the default build's, until then. Other
# MCLKs: tests.py rom.image.mclk_build.
FIFO_M: dict[int, tuple[int | None, int]] = {0x100: (13, 27), 0x101: (13, 27), 0x102: (31, 31), 0x103: (7, 16), 0x104: (31, 31),
          0x105: (4, 9), 0x107: (None, 5), 0x108: (31, 31), 0x10D: (13, 27), 0x10E: (13, 27),
          0x10F: (6, 13), 0x110: (6, 13), 0x111: (6, 13), 0x112: (None, 6), 0x113: (3, 7),
          0x114: (3, 7), 0x115: (None, 3), 0x116: (None, 4), 0x117: (None, 4)}
IMAGE_MCLK = 50.11                          # MHz, the MCLK the image under test loads (set_image_mclk)


def fifo_m_table(mhz: float) -> dict[int, tuple[int | None, int]]:
    """FIFO_M's values for an MCLK of mhz: the M vesaparm.py writes for each mode (MODE-137, MODE-148)."""
    import vesaparm, vgaparm  # noqa: E401 (src/rom, on the path: the build's own computation)
    s = vgaparm.Sources(vgaparm.VGAREF)
    out: dict[int, tuple[int | None, int]] = {}
    for row in vesaparm.modes(s):
        if row[0] in FIFO_M:
            m = vesaparm.Mode(s, *row, mclk=mhz)
            out[row[0]] = (m.fifo_m1 if m.fits1mb else None, m.fifo_m)
    return out


def set_image_mclk(rom: bytes) -> float:
    """POST the image once and set IMAGE_MCLK to the MCLK it loads (SR10/SR11, PLL-1) and FIFO_M to
    that MCLK's values. Returns the MHz."""
    global IMAGE_MCLK
    m = Recorder(rom[:IMAGE])
    m.post()
    sr10, sr11 = m.r['seq'][0x10], m.r['seq'][0x11]
    IMAGE_MCLK = 14.31818 * ((sr11 & 0x7F) + 2) / (((sr10 & 0x1F) + 2) << ((sr10 >> 5) & 3))
    FIFO_M.update(fifo_m_table(IMAGE_MCLK))
    return IMAGE_MCLK


# The Trio64V+ image (86c765_m50.vbi, 86c765_m55.vbi) writes one M in every mode, VGA and VESA, with every memory size and
# MCLK: 6 MCLKs, CR54 = 30h (MODE-153, decision VP-FIFO-2; issue #364). ROM 0.9.10 to 0.9.17 wrote the
# Trio64's bound in MCLKs there (issue #293).
FIFO_M_VPLUS = 6


def fifo_cr54(m: int) -> int:
    """CR54 for a FIFO M: bits 7-3 its low 5 bits, bit 2 the sixth (db018 CR54; T32/64 CR54 below 32)."""
    return (m & 0x1F) << 3 | (m >> 5) << 2
