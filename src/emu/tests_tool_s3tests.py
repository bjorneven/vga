"""tests_tool_s3tests.py - tool.s3tests: S3TESTS itself.

The tool, not the ROM: its chip identification, options, debug log, and its lines
under faults put into the model.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  tool.s3tests.chip_id
      chipfind on PCI devices 8811h, 8813h and 8905h-890Fh (T64-ID-1, VP-ID-1, POST-44,
      The PCI ID Repository), through S3TESTS's chip ID and MCLK lines: on 8811h and
      8813h CR2E 10h/11h with CR2F 00h give the Trio32/Trio64 and a judged MCLK, on
      8811h CR2F 40h, 41h, 54h and 55h (bit 6 set) the Trio64V+, 8905h and 890Fh the
      Trio64V+ (8900h: tool.nextname.run); CR2F 80h, CR2F 40h on 8813h, CR2E 12h and device 8910h
      are not classified: chip n/a, the POST MCLK line INFO with the limit
      n/a, the phase-2 MCLK test a SKIP and no result (no chip limit is judged); classified:
      one phase-2 MCLK result and no SKIP. SKIP on a model that
      is no 8811h chip (the Trio64V2, the Trio64UV+)
  tool.s3tests.engine_fill
      S3TESTS's engine fill speed lines (#157) alone: two S3 INFO lines with MCLKs a
      pixel, the time and the MCLK, and a D:EFL record with ok=1; with the engine stuck
      from the first fill both say 'engine did not finish' (D:EFL ok=0) and S3TESTS ends
      cleanly; with 4F02h 101h a no-op one SKIP line; with the first GP_STAT read after
      each command 0000h (queued, ENG-5) the row runs take as long and no column run less
      (the idle wait ends on bits 10-9 = 10b, #530). The values are not judged (the model
      has no memory timing)
  tool.s3tests.mclk_board
      S3TESTS's POST and phase-2 MCLK lines on a Trio64 with CR2F 20h (86C764X): 70 MHz
      is INFO with 'board max 70000' (T64-MEM-7, the owner's decision of 25 November
      2026), 72.4 MHz and 70 MHz with CR2F 02h (86C764-P) WARN 02, 50 MHz PASS. SKIP on
      the other chip models
  tool.s3tests.cr54_reserved
      S3TESTS group 764 when the reserved CR54 bits 2-0 read set (issue #311): a model
      that shows bit 0 in 107h gives that line INFO with 'chip sets bits 2-0', /O CR54+01
      (written, stored) WARN 02 on every FIFO M line. SKIP on the other chip models
  tool.s3tests.debug_log
      S3TESTS /V with the same groups and faults: the VRAM test's D:VRS (clean: no error;
      faulty: lane 5 bit 15, adding up to the VRAM line) and D:PPG with CR6A = bank*4
  tool.s3tests.window_b_faults
      the same fixtures on S3TESTS's window B line: nothing changed PASS, CR6A and CR51
      changed FAIL 00A2 (CR6A=02(01)), CR6A bits 7-6 flipped PASS
  tool.s3tests.s3_mode_numbers
      S3TESTS's lines '4F02 0049h/004Bh = AH=00 49h/4Bh' (S3M-4) and '4F02 0201h/0203h
      = VESA 0101/0103' (S3M-7) alone: PASS with the ROM intact (4F03h 0101h/0103h, S3M-7
      amended by S3-2XX-2, Q-2026-12-05-1), and under fixtures on the INT 10h entry each
      fail and warn bit (0049h refused FAIL 0007, 8201h clearing FAIL 0008, 0204h accepted
      FAIL 0020, 0201h refused WARN 01, an empty 4F01h 0203h block FAIL 0004, 4F03h 0201h
      after 0201h WARN 02, 4F03h 0105h after 0203h FAIL 0010)
  tool.s3tests.ddc_probe
      S3TESTS /V's DDC wiring probe (issue #282): on the Trio32, Trio64 and Trio64V+ models
      one D:DDC record (no CR6F, #267), eight D:DDCGOP records (GOP bit n toggled in the
      CR5C found) and a D:DDC end record with CR55, CR5C and the DAC write index as
      found; one D:DDC skip record on the other chips; CR55 and CR5C as found after the
      run and the same log as without /V
  tool.s3tests.override
      S3TESTS /O (issue #282) with /G vesamodes: the overrides (CR54=A7, CR31+04, SR15-80)
      after every VESA mode set that returns 004Fh and every S3 mode set through AH=00h,
      once per outermost call (not inside a nested mode set), never after a standard or
      refused one; the override line, the INT 10h vector back at the end; '+' on AR
      refused
  tool.s3tests.dac_width
      S3TESTS's line '4F08 DAC 6 bit only' (VBE-80, VBE-81; #514) under fixtures on
      4F08h BL = 00h: the ROM intact PASS (BH = 0, 5, 7 each 06h), BH = 7 accepted as 7
      FAIL 0001, BH = 0 and 5 refused WARN 01, every BH but 6 refused WARN 01
  tool.s3tests.quick
      S3TESTS /Q /G vesafn: the VRAM test one SKIP line, every other line as without /Q
  tool.s3tests.streams_drift
      S3TESTS group 765 on the Trio64V+ model with a Streams register that changes
      between reads with no write (#325): MM81C0 bit 4 (no power-on value) as on the
      STB, every line PASS and the INFO line 5 of 6 reads changed; MM8180 bit 24 (a
      power-on value) WARN 02 on the mode lines it differs in
  tool.s3tests.streams_none
      S3TESTS group 765 on the Trio64V+ model when nothing answers at the new MMIO (#316):
      every register FFFFFFFFh gives the INFO line "no answer at the new MMIO (MM81EC
      FFFFFFFFh)" and one SKIP line for the mode lines and the LPB line
  tool.s3tests.lpb_on
      S3TESTS group 765 on the Trio64V+ model with MMFF00 bit 0 = 1 (the LPB on, #424): the
      line "LPB as found, in 101h" WARN 01 with MMFF00=00000001, every Streams line PASS
"""
from __future__ import annotations
import os, re, struct, tempfile
from typing import Any, Callable

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_AX, UC_X86_REG_BP, UC_X86_REG_BX, UC_X86_REG_SS
from vgaemu import CHIPS, Machine
from testkit import (FIFO_M, Ctx, STREAMS_STB_POWER_ON, STREAMS_UNDEF_RE, Skip, TestFn, VLOG_GROUPS, bda,
                     build_validate_cut, check, check_dbg, fifo_cr54, no_time, skips_counted, tagged, tool_lines,
                     vbe_fixture, vlog_run)


def build_s3tests_vbe(tmp: str) -> bytes:
    """S3TESTS with only the VBE function lines of s3_vesa_more (window B and the standard modes in the
    S3 registers, the DPMS sync in SR0D, 4F14h, the DCLK VCO)."""
    cuts = [("        call phase1\n", ""),
            ("        call setup\n        GCALL G_POST,post_tests\n", ""),
            ("        mov byte [pass],1\n", "        mov byte [pass],1\n        call s3_vesa_more\n        jmp emu_end\n"),
            ("        call cleanup\n", "        call cleanup\nemu_end:\n")]
    return build_validate_cut(tmp, 's3vbe', cuts, 's3tests')


def build_s3tests_post(tmp: str) -> bytes:
    """S3TESTS with only the chip ID and POST MCLK lines of phase 1 and the POST tests of phase 2
    (setup, post_tests, cleanup): the paths that read chipfind's result."""
    cuts = [("        call t_post\n", "        call t_post\n        ret\n"),
            ("        GCALL G_POST,post_tests\n", "        GCALL G_POST,post_tests\n        jmp emu_end\n"),
            ("        call cleanup\n", "emu_end:\n        call cleanup\n")]
    return build_validate_cut(tmp, 's3post', cuts, 's3tests')


def t_s3tests_nochip(c: Ctx) -> str:
    """chipfind's classification of PCI devices 8811h and 8813h by CR2E and CR2F (T64-ID-1, VP-ID-1)
    and of 8905h-890Fh by the device alone ("Trio 64V+ family" in The PCI ID Repository), seen through
    S3TESTS's chip ID and MCLK lines: CR2E 10h Trio32 and 11h Trio64 with CR2F bits 7-6 clear on
    8811h and 8813h; on 8811h every CR2F with bit 6 set the Trio64V+ (spec A POST-44; 40h the data
    book's, 41h and 54h our two boards', 55h one the old nibble test missed); 8905h and 890Fh, the
    ends of the range, the Trio64V+. 8900h is a Trio64V2, whose limits this register model fails:
    t_nextname checks it on the Trio64V2 model. CR2F 80h (bit 7 alone), CR2F 40h on 8813h (no Trio64V+ test
    there), CR2E 12h with CR2F 00h and device 8910h (past the range) have no public source and are
    not classified, so no chip limit is judged: the chip ID shows n/a, the POST MCLK line is INFO with
    the limit n/a, and the phase-2 MCLK test is a SKIP. Only on a model with device 8811h, whose
    register model the other devices borrow."""
    chip = CHIPS[Machine.chip]
    if chip['dev'] != 0x8811:
        raise Skip('the %s model is no PCI device 8811h' % chip['name'])
    with tempfile.TemporaryDirectory() as tmp:
        com = build_s3tests_post(tmp)
    ids, old_cr2f = chip['ids'], Machine.cr2f      # Machine.cr2f (a fixture override) wins over ids: set both
    cases = (((0x8811, 0x10, 0x00), 'Trio32'), ((0x8811, 0x11, 0x00), 'Trio64'),
             ((0x8811, 0x11, 0x40), 'Trio64V+'), ((0x8811, 0x11, 0x41), 'Trio64V+'),
             ((0x8811, 0x11, 0x54), 'Trio64V+'), ((0x8811, 0x11, 0x55), 'Trio64V+'),
             ((0x8811, 0x11, 0x80), None), ((0x8811, 0x12, 0x00), None),
             ((0x8813, 0x10, 0x00), 'Trio32'), ((0x8813, 0x11, 0x02), 'Trio64'), ((0x8813, 0x11, 0x40), None),
             ((0x8905, 0x11, 0x00), 'Trio64V+'), ((0x890F, 0x11, 0x00), 'Trio64V+'), ((0x8910, 0x11, 0x40), None))
    try:
        for (dev, cr2e, cr2f), name in cases:
            m = c.machine()
            chip['dev'], chip['ids'], Machine.cr2f = dev, (ids[0], cr2e, cr2f, ids[3]), cr2f
            r = m.run_com(com, '/S')
            chip['dev'], chip['ids'], Machine.cr2f = 0x8811, ids, old_cr2f
            what = 'device %04X CR2E %02X CR2F %02X' % (dev, cr2e, cr2f)
            c.save('S3C%04X%02X%02X' % (dev & 0xFFF, cr2e, cr2f), r)
            check(r.exit == ('exit', 0), '%s: S3TESTS did not end cleanly: %s' % (what, r.exit))
            out = r.stdout.decode('latin1')
            skips = skips_counted(out, 'S3TESTS')
            lines = [l.rstrip() for _, l in tagged(out, 'S3TESTS')]
            cid = [l for l in lines if 'PCI' in l and l.endswith('INFO')]
            mclk = [l for l in lines if 'MCLK SR10 SR11' in l]
            check(len(mclk) == 1, '%s: no POST MCLK line: %s' % (what, lines))
            pll = [l for l in skips if 'MCLK PLL (SR10/SR11) vs datasheet' in l]
            pllr = [l for l in lines if l.startswith('MCLK PLL (SR10/SR11) vs datasheet')]
            if name:
                check(any(l.endswith(name + '  INFO') or (name + ' ') in l for l in cid),
                      '%s: the chip ID line does not name the %s: %s' % (what, name, cid))
                check(not mclk[0].endswith('INFO') and 'n/a' not in mclk[0],
                      '%s: the MCLK line is not judged: %r' % (what, mclk[0]))
                check(not pll, '%s: the phase-2 MCLK test was skipped: %s' % (what, pll))
                check(len(pllr) == 1, '%s: not one phase-2 MCLK result line: %s' % (what, pllr))
            else:
                check(any('n/a' in l for l in cid), '%s: the chip ID line names a chip: %s' % (what, cid))
                check(mclk[0].endswith('  INFO') and '/n/a kHz' in mclk[0],
                      '%s: the MCLK line judges a limit: %r' % (what, mclk[0]))
                check(len(pll) == 1 and 'SKIP: no chip classified' in pll[0],
                      '%s: no SKIP line for the phase-2 MCLK test: %s' % (what, skips))
                check(not pllr, '%s: the phase-2 MCLK test is judged next to its SKIP: %s' % (what, pllr))
    finally:
        chip['dev'], chip['ids'], Machine.cr2f = 0x8811, ids, old_cr2f
    return '%d cases' % len(cases)


def build_s3tests_efill(tmp: str) -> bytes:
    """S3TESTS with only the engine fill speed lines (t_efill, issue #157) of phase 1 and no phase 2."""
    cuts = [("        call t_pl6a\n", ""),
            ("        call compat_run\n", "")]
    return build_validate_cut(tmp, 's3efill', cuts, 's3tests')


EFILL_RE = re.compile(r'^Engine fill: (column, 4 KB apart|row, 128 KB in one) \.+ (.*)  INFO$')


def efill_lines(out: str, what: str) -> dict[str, str]:
    """S3TESTS's two engine fill lines (category S3, INFO), {kind: the details}."""
    got = {}
    for cat, l in tagged(out, 'S3TESTS'):
        mm = EFILL_RE.match(l.rstrip())
        if mm:
            check(cat == 'S3', '%s: engine fill line in category %s' % (what, cat))
            check(mm.group(1) not in got, '%s: engine fill %s twice' % (what, mm.group(1)))
            got[mm.group(1)] = mm.group(2)
    check(len(got) == 2, '%s: not both engine fill lines: %s' % (what, got))
    return got


def efl_counts(efl: list[str]) -> tuple[list[int], list[int]] | None:
    """The PIT counts of the column and the row runs of the one D:EFL record, None without one."""
    m = re.search(r' col=([\d,]+) row=([\d,]+) ', efl[0]) if len(efl) == 1 else None
    if m is None:
        return None
    return [int(n) for n in m.group(1).split(',')], [int(n) for n in m.group(2).split(',')]


def t_s3tests_engine_fill(c: Ctx) -> str:
    """S3TESTS's engine fill speed lines (t_efill, issue #157): INFO only, never a verdict. On the
    model both lines give MCLKs a pixel, the time and the MCLK, the /V record D:EFL has the three
    runs of each kind and ok=1; with the engine stuck from the test's first fill both lines say it
    did not finish and S3TESTS ends cleanly (the 42E8h reset); with 4F02h refused there is one SKIP
    line and no engine fill line. With the first GP_STAT read after each command reading 0000h (a
    command queued, not started; Engine.queue_read) the row runs take the same PIT counts and no
    column run fewer (one more GP_STAT read a command there): the idle wait ends on 9AE8h bits 10-9 =
    10b, not on bit 9 alone (ENG-5, issue #530). The model has no memory timing (every fill takes its bytes / 128
    PIT counts), so the values are not checked: the card runs give them."""
    with tempfile.TemporaryDirectory() as tmp:
        com = build_s3tests_efill(tmp)
    m = c.machine()
    r = m.run_com(com, '/S /V /G core')
    c.save('S3EFILL', r)
    check(r.exit == ('exit', 0), 'S3TESTS did not end cleanly: %s' % (r.exit,))
    out = r.stdout.decode('latin1')
    lines = efill_lines(out, 'clean')
    for kind, d in lines.items():
        check(re.fullmatch(r'\d+\.\d MCLK/px, \d+\.\d us at \d+ kHz', d) is not None and not d.startswith('0.0'),
              'clean: engine fill %s: %r' % (kind, d))
    dbg = check_dbg(r.files.get('S3TESTS.DBG'), 'S3TESTS.DBG')
    efl = [l for l in dbg if l.startswith('D:EFL ')]
    check(len(efl) == 1 and re.match(r'D:EFL mclk=\d+ col=\d+,\d+,\d+ row=\d+,\d+,\d+ ok=1 cr31=[0-9A-F]{2} '
                                      r'cr50=[0-9A-F]{2} sr01=[0-9A-F]{2} cr68=[0-9A-F]{2}$', efl[0]) is not None,
          'D:EFL records: %s' % efl)
    m = c.machine()
    m.engine.queue_read = True
    r = m.run_com(com, '/S /V /G core')
    c.save('S3EFILL-QUEUED', r)
    efq = [l for l in check_dbg(r.files.get('S3TESTS.DBG'), 'S3TESTS.DBG (queued)') if l.startswith('D:EFL ')]
    clean, queued = efl_counts(efl), efl_counts(efq)
    check(clean is not None and queued is not None and queued[1] == clean[1]
          and all(q >= n for q, n in zip(queued[0], clean[0])),
          'the first GP_STAT read after each command 0000h (queued, ENG-5, #530): D:EFL %s, without it %s'
          % (efq, efl))
    m = c.machine()
    write = m.engine.write
    stuck_once: list[int] = []

    def stick(mm: Any, port: int, size: int, val: int) -> None:
        # stuck from t_efill's first fill on (a command with CR31 bit 1 set): the 101h mode set's
        # engine clear before it would reset the engine (42E8h) and clear the fault
        if mm.r['crtc'].get(0x31, 0) & 0x02 and port == 0x9AE8 and not stuck_once:
            mm.engine.stuck = True
            stuck_once.append(port)
        write(mm, port, size, val)
    m.engine.write = stick  # type: ignore[method-assign, assignment]
    r = m.run_com(com, '/S /V /G core')
    c.save('S3EFILL-STUCK', r)
    check(r.exit == ('exit', 0), 'stuck engine: S3TESTS did not end cleanly: %s' % (r.exit,))
    bad = {k: d for k, d in efill_lines(r.stdout.decode('latin1'), 'stuck engine').items()
           if d != 'engine did not finish'}
    check(not bad, 'stuck engine: lines that do not say so: %s' % bad)
    efl = [l for l in check_dbg(r.files.get('S3TESTS.DBG'), 'S3TESTS.DBG (stuck)') if l.startswith('D:EFL ')]
    check(len(efl) == 1 and ' ok=0 ' in efl[0], 'stuck engine: D:EFL records: %s' % efl)
    old_noop = Machine.noop
    try:
        Machine.noop = [{'ax': 0x4F02, 'bx': 0x0101}]
        m = Machine(c.rom, keys=[])
        m.post()
        r = m.run_com(com, '/S /G core')
    finally:
        Machine.noop = old_noop
    c.save('S3EFILL-NO101', r)
    check(r.exit == ('exit', 0), '4F02h refused: S3TESTS did not end cleanly: %s' % (r.exit,))
    out = r.stdout.decode('latin1')
    sk = [l for l in skips_counted(out, 'S3TESTS') if 'Engine fill' in l]
    check(len(sk) == 1 and sk[0].rstrip().endswith('SKIP: 4F02h 101h refused'), '4F02h refused: SKIP lines %s' % sk)
    check(not [l for _, l in tagged(out, 'S3TESTS') if l.startswith('Engine fill')],
          '4F02h refused: an engine fill result line')
    return ', '.join('%s %s' % (k.split(',')[0], d.split(',')[0]) for k, d in lines.items())


def t_s3tests_mclk_board(c: Ctx) -> str:
    """S3TESTS's two MCLK lines against the 86C764X board policy (mclkbrd: T64-MEM-7 and the owner's
    decision of 25 November 2026): on a Trio64 with CR2F 20h, the 86C764X of the card runs, an MCLK
    above the data book's 60 MHz (MEM-1) up to 70 MHz is INFO with ' board max 70000', not WARN 02;
    above 70 MHz, and with CR2F 02h (the 86C764-P cards) at 70 MHz, it stays WARN 02; 50 MHz is a
    PASS. SR10/SR11 are set after POST to the POST-23 values. Only on the Trio64 model."""
    if Machine.chip != 'trio64':
        raise Skip('the board policy is for the Trio64 (--chip 764, 764x or 764p)')
    with tempfile.TemporaryDirectory() as tmp:
        com = build_s3tests_post(tmp)
    chip = CHIPS[Machine.chip]
    ids, old_cr2f = chip['ids'], Machine.cr2f
    # CR2F, SR10, SR11 (MCLK kHz), the verdict of both lines
    cases = ((0x20, 0x27, 0x56, 'INFO'),        # 70.0 MHz on the 86C764X: the board policy
             (0x02, 0x27, 0x56, 'WARN 02'),     # 70.0 MHz on the 86C764-P: above MEM-1
             (0x20, 0x27, 0x59, 'WARN 02'),     # 72.4 MHz on the 86C764X: above the policy
             (0x20, 0x41, 0x28, 'PASS'))        # 50.1 MHz
    try:
        for cr2f, sr10, sr11, verdict in cases:
            chip['ids'], Machine.cr2f = (ids[0], 0x11, cr2f, ids[3]), cr2f
            m = c.machine()
            m.r['seq'][0x10], m.r['seq'][0x11] = sr10, sr11
            r = m.run_com(com, '/S')
            what = 'CR2F %02X SR10/SR11 %02X/%02X' % (cr2f, sr10, sr11)
            c.save('S3MCLK%02X%02X%02X' % (cr2f, sr10, sr11), r)
            check(r.exit == ('exit', 0), '%s: S3TESTS did not end cleanly: %s' % (what, r.exit))
            lines = [l.rstrip() for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS')]
            got = [l for l in lines if 'MCLK SR10 SR11' in l or l.startswith('MCLK PLL (SR10/SR11)')]
            check(len(got) == 2, '%s: not two MCLK lines: %s' % (what, lines))
            for l in got:
                check(l.endswith('  ' + verdict), '%s: expected %s: %r' % (what, verdict, l))
                check(('board max 70000' in l) == (verdict == 'INFO'), '%s: board note: %r' % (what, l))
    finally:
        chip['dev'], chip['ids'], Machine.cr2f = 0x8811, ids, old_cr2f
    return '%d cases' % len(cases)


def t_s3tests_cr54_reserved(c: Ctx) -> str:
    """S3TESTS group 764 when CR54 bits 2-0, reserved on the Trio64 (T32/64 CR54), read back set (issue
    #311). fifo_res writes CR54 again with them 0 and reads it: (1) a model that shows bit 0 in 107h
    whatever is written (CR67 = 10h, 107h's colour mode alone; the 2 MB Trio64 cards read 31h after
    the ROM's 30h at 54.89 MHz): the 107h line is INFO with ' chip sets bits 2-0', its D:FIF record
    cr54 and cr54w the ROM's value (FIFO_M) with bit 0, the other lines PASS with cr54w=--; (2) /O CR54+01, bit 0 written and stored: every
    FIFO M line WARN 02 without the note, cr54w with bits 2-0 0. Only on the Trio64 model, 2 MB."""
    if Machine.chip != 'trio64':
        raise Skip('group 764 is the Trio64 FIFO M (--chip 764, 764x or 764p)')
    com = c.tool('S3TESTS.COM')
    saved = Machine.vram
    Machine.vram = 2
    try:
        res = []
        for shown, tail in ((True, ''), (False, ' /O CR54+01')):
            m = c.machine()
            if shown:
                m.cr_shown[0x54] = lambda r: 1 if r['crtc'].get(0x67, 0) == 0x10 else 0
            r = m.run_com(com, '/S /V /G 764' + tail, max_insn=6_000_000_000)
            what = 'S3TESTS /G 764' + tail + (' (bit 0 shown in 107h)' if shown else '')
            c.save('S3CR54R' if shown else 'S3CR54W', r)
            check(r.exit is not None and r.exit[0] == 'exit', '%s did not end: %s' % (what, r.exit))
            fifo = [l.rstrip() for cat, l in tagged(r.stdout.decode('latin1'), 'S3TESTS') if l.startswith('FIFO M ')]
            fif = {l.split()[1][5:]: l for l in check_dbg(r.files.get('S3TESTS.DBG'), 'S3TESTS.DBG')
                   if l.startswith('D:FIF ')}
            check(len(fifo) > 1 and '0107' in fif, '%s: FIFO M lines %s, D:FIF modes %s' % (what, fifo, sorted(fif)))
            for l in fifo:
                mode = l.split()[2]
                rec = fif.get(mode, '')
                if shown and mode == '0107':
                    check(l.endswith(' chip sets bits 2-0  INFO'), '%s: 107h line %r' % (what, l))
                    check(' cr54=%02X cr54w=%02X ' % ((fifo_cr54(FIFO_M[0x107][1]) | 1,) * 2) in rec,
                          '%s: 107h record %r' % (what, rec))
                elif shown:
                    check(l.endswith('  PASS') and ' cr54w=-- ' in rec, '%s: %r, %r' % (what, l, rec))
                else:
                    w = re.search(r'  WARN ([0-9A-F]{2})$', l)
                    cw = re.search(r' cr54w=([0-9A-F]{2}) ', rec)
                    check(w is not None and int(w.group(1), 16) & 2 and 'chip sets' not in l,
                          '%s: expected WARN 02: %r' % (what, l))
                    check(cw is not None and not int(cw.group(1), 16) & 7, '%s: record %r' % (what, rec))
            res.append(len(fifo))
    finally:
        Machine.vram = saved
    return '%d and %d FIFO M lines' % tuple(res)


def t_s3tests_vlog(c: Ctx) -> str:
    """S3TESTS /V /S /G vesamodes,vesafn,bench, the records that diagnose a card run: as tool.validate.debug_log
    (the ROM, D:RES, D:TEST VESA, the console run), and the VRAM test's D:VRS summary, clean (no error)
    and with the faults of the 25 November card runs (vlog_faults: bit 15 of the upper dword in byte
    lane 5, also at 1 MB), and the planar pages' D:PPG records with CR6A = bank*4."""
    return vlog_run(c, 's3tests', VLOG_GROUPS)


def t_s3tests_winb(c: Ctx) -> str:
    """Negative controls of S3TESTS's 'VBE window B, std modes: S3 registers' line (the run with the
    ROM intact is s3tests.vesafn), fixtures on the INT 10h entry:
    - accepted, nothing changed: 4F05h BL = 1 and 4F06h/4F07h in modes 03h and 13h return 004Fh at
      once: PASS (the calls not refused are VALIDATE's warn bits);
    - accepted with a change: 4F05h BL = 1 runs as BL = 0 (it moves window A, CR6A), 4F06h/4F07h in
      modes 03h and 13h return 004Fh with CR51 changed: FAIL 00A2 (2, 20h, 80h), the line showing the
      bank moved from 1 to 2 as CR6A=02(01);
    - 4F05h BL = 1 refused but CR6A bits 7-6 flipped, reserved (T32/64 table A-17), as the DSP-3364P
      read them (41h before, 81h after, 764x_015): PASS, the bank bits 5-0 only are compared."""
    with tempfile.TemporaryDirectory() as tmp:
        com = build_s3tests_vbe(tmp)
    res = []
    for change, want in ((False, 'PASS'), (True, 'FAIL 00A2'), (None, 'PASS')):
        def fix(m: Machine, regs: dict[str, int]) -> dict[str, int] | None:
            if regs['ax'] == 0x4F05 and regs['bx'] & 0xFF == 1:
                if change is None:
                    m.r['crtc'][0x6A] = m.r['crtc'].get(0x6A, 0) ^ 0xC0
                    return {'ax': 0x014F}
                if not change:
                    return {'ax': 0x004F}
                m.mu.reg_write(UC_X86_REG_BX, regs['bx'] & 0xFF00)
                return None
            if change is None:
                return None
            if regs['ax'] in (0x4F06, 0x4F07) and bda(m, 0x49) in (0x03, 0x13):
                if change:
                    m.r['crtc'][0x51] = 0x30     # the extended offset bits, 0 in modes 03h and 13h
                return {'ax': 0x004F}
            return None
        m = c.machine()
        vbe_fixture(m, fix)
        r = m.run_com(com, '/S')
        c.save('S3WINB-%s-%s' % (want.split()[0], {False: 'N', True: 'C', None: 'F'}[change]), r)
        check(r.exit and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
        lines = [l.strip() for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS') if l.startswith('VBE window B')]
        check(len(lines) == 1 and lines[0].endswith('  ' + want), 'expected one line ending %s: %s' % (want, lines))
        check(('CR6A=02(01)' in lines[0]) == bool(change), 'CR6A=02(01) expected on the FAIL line only: %s' % lines)
        res.append(want)
    return ', '.join(res)


def build_s3tests_s3num(tmp: str) -> bytes:
    """S3TESTS with only its section 'S3 SVGA modes via INT 10h AH=00' (svga_modes: the AH=00h lines,
    4F02h with BH = 0, 0201h and 0203h)."""
    cuts = [("        call phase1\n", ""),
            ("        call setup\n        GCALL G_POST,post_tests\n", ""),
            ("        mov byte [pass],1\n", "        mov byte [pass],1\n        call svga_modes\n        jmp emu_end\n"),
            ("        call cleanup\n", "        call cleanup\nemu_end:\n")]
    return build_validate_cut(tmp, 's3num', cuts, 's3tests')


# S3NUM_RUNS: the fixtures of t_s3tests_s3numbers, each with the result it wants on the lines
# 4F02 0049h, 4F02 004Bh, 4F02 0201h, 4F02 0203h. Faults (fixture keys): 'bh0' 4F02h 0049h refused;
# 'keep' 8201h runs as 0201h (memory cleared); 'next' 0204h runs as 0103h (accepted); 'no201' 4F02h
# and 4F01h with 0201h/8201h refused; 'mib203' 4F01h 0203h returns 004Fh with no block; 'cur' 4F03h
# after 0201h returns 0201h (the S3 number, S3M-7 before S3-2XX-2: WARN 02) and after 0203h returns
# 0105h. The ROM's own 4F03h, 0101h or 0103h, is S3M-7 as amended by S3-2XX-2 (Q-2026-12-05-1): PASS.
S3NUM_RUNS: tuple[tuple[str, tuple[str, ...], tuple[str, str, str, str]], ...] = (
    ('intact', (), ('PASS', 'PASS', 'PASS', 'PASS')),
    ('A', ('bh0', 'keep', 'next'), ('FAIL 0007', 'PASS', 'FAIL 0008', 'FAIL 0020')),
    ('B', ('no201', 'mib203'), ('PASS', 'PASS', 'WARN 01', 'FAIL 0004')),
    ('C', ('cur',), ('PASS', 'PASS', 'WARN 02', 'FAIL 0010')))


def s3num_fixture(faults: tuple[str, ...]) -> Callable[[Machine, dict[str, int]], dict[str, int] | None]:
    """The INT 10h fixture of one S3NUM_RUNS entry: the faults named, on top of the ROM."""
    last = [0]                          # the number of the last 4F02h, bit 15 clear (0: an AH=00h set)

    def fix(m: Machine, regs: dict[str, int]) -> dict[str, int] | None:
        ax, bx, cx = regs['ax'], regs['bx'], regs['cx']
        if ax >> 8 == 0:
            last[0] = 0
        if ax == 0x4F02:
            if 'bh0' in faults and bx == 0x0049:
                return {'ax': 0x014F}
            if 'no201' in faults and bx & 0x7FFF == 0x0201:
                return {'ax': 0x014F}
            if 'keep' in faults and bx == 0x8201:
                m.mu.reg_write(UC_X86_REG_BX, 0x0201)
            if 'next' in faults and bx == 0x0204:
                m.mu.reg_write(UC_X86_REG_BX, 0x0103)
            if bx & 0x7FFF not in (0x0202, 0x0204):
                last[0] = bx & 0x7FFF
        if ax == 0x4F01 and cx == 0x0201 and 'no201' in faults:
            return {'ax': 0x014F}
        if ax == 0x4F01 and cx == 0x0203 and 'mib203' in faults:
            return {'ax': 0x004F}
        if ax == 0x4F03 and 'cur' in faults and last[0] in (0x0201, 0x0203):
            return {'ax': 0x004F, 'bx': 0x0201 if last[0] == 0x0201 else 0x0105}
        return None
    return fix


def t_s3tests_s3numbers(c: Ctx) -> str:
    """S3TESTS's lines '4F02 0049h/004Bh = AH=00 49h/4Bh' (spec C S3M-4, VBE-42) and '4F02 0201h/0203h
    = VESA 0101/0103' (S3M-7) with the ROM intact (PASS: 4F03h returns 0101h/0103h, S3M-7 as amended
    by decision S3-2XX-2, Q-2026-12-05-1) and under the fault fixtures of S3NUM_RUNS on the INT 10h
    entry, so that each fail and warn bit, a 4F03h of 0201h (WARN 02) among them, is seen to work. The
    lines 'AH=00 49h/4Bh' are not touched by the faults and PASS in every run."""
    with tempfile.TemporaryDirectory() as tmp:
        com = build_s3tests_s3num(tmp)
    names = ('4F02 0049h', '4F02 004Bh', '4F02 0201h', '4F02 0203h')
    res = []
    for run, faults, want in S3NUM_RUNS:
        m = c.machine()
        if faults:
            vbe_fixture(m, s3num_fixture(faults))
        r = m.run_com(com, '/S')
        c.save('S3NUM-%s' % run.upper(), r)
        check(r.exit and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
        lines = [l.strip() for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS')]
        for name, w in zip(names, want):
            got = [l for l in lines if l.startswith(name)]
            check(len(got) == 1 and got[0].endswith('  ' + w), 'run %s: expected one %s line ending %s: %s'
                  % (run, name, w, got))
        ah00 = [l for l in lines if l.startswith('AH=00 ')]
        check(len(ah00) == 2 and all(l.endswith('  PASS') for l in ah00), 'run %s: AH=00 lines %s' % (run, ah00))
        res.append('%s %s' % (run, '/'.join(w.split()[-1] for w in want)))
    return ', '.join(res)


def check_ddcprobe(dl: list[str]) -> str:
    """S3TESTS /V's DDC wiring probe (ddcprobe, issue #282): on a Trio32, Trio64 or Trio64V+ model one
    D:DDC record with the values found (no CR6F: #267), eight D:DDCGOP records (bit n toggled in the
    value found, the GIP read at once, after about 20 us, 1 ms and 10 ms and after the restore) and a
    D:DDC end record whose CR55, CR5C and DAC write index equal the values found (the probe leaves
    them as found); on the other chips one D:DDC skip record and nothing else."""
    rec = [l.split() for l in dl if l.startswith('D:DDC')]
    if Machine.chip not in ('trio32', 'trio64', 'vplus'):
        check(len(rec) == 1 and rec[0][1] == 'skip', 'D:DDC: expected one skip record, got %r' % rec)
        return 'skip record'

    def kv(r: list[str]) -> dict[str, str]:
        return dict(f.split('=', 1) for f in r if '=' in f)
    first = [kv(r) for r in rec if r[0] == 'D:DDC' and r[1].startswith('chip=')]
    end = [kv(r) for r in rec if r[0] == 'D:DDC' and r[1] == 'end']
    gop = [kv(r) for r in rec if r[0] == 'D:DDCGOP']
    check(len(first) == 1 and len(end) == 1 and len(gop) == 8, 'D:DDC records: %r' % rec)
    f, e = first[0], end[0]
    check('cr6f' not in f, 'D:DDC reads CR6F (#267): %r' % f)
    for k in ('cr55', 'cr5c', 'idx'):
        check(f[k] == e[k], 'D:DDC end %s=%s, found %s' % (k, e[k], f[k]))
    for n, g in enumerate(gop):
        check(int(g['b'], 16) == n and int(g['gop'], 16) == int(f['cr5c'], 16) ^ (1 << n),
              'D:DDCGOP %d: %r' % (n, g))
        check(all(k in g for k in ('g0', 'gip', 'g1m', 'g10m', 'back')),
              'D:DDCGOP %d: the GIP read times g0, gip, g1m, g10m, back: %r' % (n, g))
    return '%d D:DDCGOP records' % len(gop)


def t_s3tests_ddcprobe(c: Ctx) -> str:
    """S3TESTS /V's DDC wiring probe (issue #282, from VALIDATE of cleanroom export 94d83ea): the D:DDC
    records of check_ddcprobe, CR55, CR5C and the 3D4h index as found after the run, and the same
    output as without /V (the probe writes nothing to the log)."""
    com = c.tool('S3TESTS.COM')
    m = c.machine()
    cr = m.r['crtc']
    before = {k: cr.get(k, 0) for k in (0x55, 0x5C)}
    r = m.run_com(com, '/S /V /G post')
    c.save('S3DDC', r)
    check(r.exit is not None and r.exit[0] == 'exit', 'S3TESTS /V did not end: %s' % (r.exit,))
    res = check_ddcprobe(check_dbg(r.files.get('S3TESTS.DBG'), 'S3TESTS.DBG'))
    after = {k: cr.get(k, 0) for k in before}
    check(after == before, 'S3TESTS /V left CR55/CR5C %s, found %s' % (after, before))
    r0 = c.machine().run_com(com, '/S /G post')
    check(no_time(r0.stdout) == no_time(r.stdout), 'S3TESTS output differs with /V (the DDC probe)')
    return res


def build_s3tests_map(tmp: str) -> tuple[bytes, dict[str, int]]:
    """S3TESTS as built, with a NASM symbol map, for t_s3tests_override. Returns the program and
    {symbol: offset in its segment}."""
    com = build_validate_cut(tmp, 's3over', [('bits 16\norg 0x100\n', '[map symbols s3over.map]\nbits 16\norg 0x100\n')],
                             's3tests')
    syms = {}
    for l in open(os.path.join(tmp, 's3over.map')):
        f = l.split()
        if len(f) == 3 and re.fullmatch('[0-9A-F]+', f[0]) and re.fullmatch('[0-9A-F]+', f[1]):
            syms[f[2]] = int(f[1], 16)
    return com, syms


def t_s3tests_override(c: Ctx) -> str:
    """S3TESTS /O (issue #282, from VALIDATE of cleanroom export 94d83ea), with /G vesamodes (its VESA
    mode sets and the S3 modes through AH=00h): the overrides are applied after every VESA mode set
    that returns 004Fh and every S3 mode set through AH=00h (AL bits 6-0 above 13h), when the outermost
    mode set returns, and never after a standard mode set, a refused 4F02h or a mode set the BIOS makes
    inside another one. Code hooks on the hook's own labels (from a NASM map): at ovi10.go the call
    must be one of those mode sets; at ovi10.na ovapply must have run exactly when the depth is 0 and
    the call succeeded, and then CR54 = A7h (=), CR31 bit 2 = 1 (+) and SR15 bit 7 = 0 (-). The run
    ends cleanly with the INT 10h vector the BIOS had, the log names the overrides once, and at least
    one S3 mode set went through AH=00h (6Ah on the Trio64V2, 49h and 4Bh on the others, #280)."""
    with tempfile.TemporaryDirectory() as tmp:
        com, syms = build_s3tests_map(tmp)
    m = c.machine()
    seg = 0x2000
    ivt10 = bytes(m.mem(0x40, 4))
    go, na, ap, dep = (seg * 16 + syms[k] for k in ('ovi10.go', 'ovi10.na', 'ovapply', 'ovdepth'))
    ev: dict[str, Any] = {'go': [], 'na': [], 'applied': 0}

    def at_go(uc: Any, addr: int, size: int, ud: Any) -> None:
        ev['go'].append((uc.reg_read(UC_X86_REG_AX), uc.reg_read(UC_X86_REG_BX)))

    def at_ap(uc: Any, addr: int, size: int, ud: Any) -> None:
        ev['applied'] += 1

    def at_na(uc: Any, addr: int, size: int, ud: Any) -> None:
        ss, bp = uc.reg_read(UC_X86_REG_SS), uc.reg_read(UC_X86_REG_BP)
        fn = struct.unpack('<H', uc.mem_read(ss * 16 + ((bp + 2) & 0xFFFF), 2))[0]
        cr, sr = m.r['crtc'], m.r['seq']
        ev['na'].append((fn, uc.reg_read(UC_X86_REG_AX), uc.mem_read(dep, 1)[0], ev['applied'],
                         cr.get(0x54, 0), cr.get(0x31, 0), sr.get(0x15, 0)))
        ev['applied'] = 0
    for a, f in ((go, at_go), (na, at_na), (ap, at_ap)):
        m.mu.hook_add(UC_HOOK_CODE, f, None, a, a)
    r = m.run_com(com, '/O CR54=A7 /O CR31+04 /O SR15-80 /V /S /G vesamodes', seg=seg)
    c.save('S3OVER', r)
    check(r.exit is not None and r.exit[0] == 'exit', 'S3TESTS /O did not end: %s' % (r.exit,))
    lines = [l for l in r.stdout.decode('latin1').split('\r\n') if l.startswith('Register overrides')]
    check(lines == ['Register overrides after every VESA and S3 mode set (/O): CR54=A7 CR31+04 SR15-80'],
          '/O log line: %r' % lines)
    check(bytes(m.mem(0x40, 4)) == ivt10, 'INT 10h vector after the run %s, the BIOS had %s'
          % (bytes(m.mem(0x40, 4)).hex(), ivt10.hex()))
    for ax, bx in ev['go']:
        ok = (ax == 0x4F02 and (bx & 0x1FF) >= 0x100) or (ax >> 8 == 0 and (ax & 0x7F) > 0x13)
        check(ok, 'ovi10 took AX=%04X BX=%04X as a mode set to override' % (ax, bx))
    check(len(ev['na']) == len(ev['go']), '%d mode sets entered, %d left' % (len(ev['go']), len(ev['na'])))
    done = 0
    for fn, ax, depth, applied, cr54, cr31, sr15 in ev['na']:
        want = depth == 0 and (fn != 0x4F02 or ax == 0x004F)
        check(applied == (1 if want else 0), 'function %04X returned AX=%04X at depth %d: ovapply ran %d times'
              % (fn, ax, depth, applied))
        if want:
            done += 1
            check(cr54 == 0xA7 and cr31 & 0x04 and not sr15 & 0x80,
                  'after function %04X: CR54=%02X CR31=%02X SR15=%02X, expected A7, bit 2 set, bit 7 clear'
                  % (fn, cr54, cr31, sr15))
    check(done > 0, 'no mode set was overridden')
    s3 = sum(1 for fn, *_ in ev['na'] if fn >> 8 == 0)
    check(s3 > 0, 'no S3 mode set through AH=00h (6Ah, 49h, 4Bh)')
    bad = c.machine().run_com(com, '/O AR10+01 /S /G post')
    check(bad.exit == ('exit', 1), "S3TESTS /O AR10+01: '+' on AR not refused (%s)" % (bad.exit,))
    return '%d mode sets overridden (%d through AH=00h), %d not' % (done, s3, len(ev['na']) - done)


def t_s3tests_dac(c: Ctx) -> str:
    """S3TESTS's line '4F08 DAC 6 bit only' (VBE-80, VBE-81; issue #514) with /S /Q /G vesafn, under
    fixtures on the INT 10h entry for 4F08h BL = 00h:
    - the ROM intact: PASS, every BH asked (0, 5, 7) answered with 06h;
    - BH = 7 accepted as 7 bits: FAIL 0001 (the DAC of the family is 6 bits);
    - BH = 0 and 5 refused: WARN 01 (VBE-80's should), FF on the line for each;
    - every BH but 6 refused, as 3 of 30 vendor BIOSes do: WARN 01, not FAIL (8 and 7 may be refused)."""
    com = c.tool('S3TESTS.COM')
    res = []
    cases: tuple[tuple[str, dict[int, int | None] | None, str, str], ...]
    cases = (('intact', None, 'PASS', '0>06 5>06 7>06'),
             ('bh7', {7: 0x0700}, 'FAIL 0001', '0>06 5>06 7>07'),
             ('low', {0: None, 5: None}, 'WARN 01', '0>FF 5>FF 7>06'),
             ('six', {0: None, 5: None, 7: None, 8: None}, 'WARN 01', '0>FF 5>FF 7>FF'))
    for name, refuse, want, shown in cases:
        def fix(m: Machine, regs: dict[str, int], refuse: dict[int, int | None] | None = refuse
                ) -> dict[str, int] | None:
            if refuse is None or regs['ax'] != 0x4F08 or regs['bx'] & 0xFF or regs['bx'] >> 8 not in refuse:
                return None
            bx = refuse[regs['bx'] >> 8]
            return {'ax': 0x014F} if bx is None else {'ax': 0x004F, 'bx': bx}
        m = c.machine()
        if Machine.chip == 'vplus':
            m.attach_streams(STREAMS_STB_POWER_ON)
        vbe_fixture(m, fix)
        r = m.run_com(com, '/S /Q /G vesafn', max_insn=12_000_000_000)
        c.save('S3DAC-' + name, r)
        check(r.exit and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
        lines = [l.strip() for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS') if l.startswith('4F08 DAC')]
        check(len(lines) == 1 and lines[0].endswith(' ' + shown + '  ' + want),
              '%s: expected one line ending %s  %s: %s' % (name, shown, want, lines))
        res.append('%s %s' % (name, want))
    return ', '.join(res)


def t_s3tests_q(c: Ctx) -> str:
    """S3TESTS /Q (issue #331: not run anywhere): with /G vesafn the VRAM test is one SKIP line,
    'VRAM test ... SKIP: option /Q', instead of its PASS line, and every other result line is as in
    the run without /Q."""
    com = c.tool('S3TESTS.COM')
    without = tool_lines(c, com, 's3tests', '/S /G vesafn', 'S3TESTS-NOQ')
    withq = tool_lines(c, com, 's3tests', '/S /Q /G vesafn', 'S3TESTS-Q')
    vram = [n for n in without if n.startswith('VRAM all banks')]
    check(vram and all(without[n] == {'PASS'} for n in vram), 'without /Q: VRAM lines %s' % {n: without[n] for n in vram})
    check(not any(n in withq for n in vram) and withq.get('VRAM test') == {'SKIP'},
          'with /Q: VRAM lines %s, VRAM test %s' % ({n: withq.get(n) for n in vram}, withq.get('VRAM test')))
    rest = {n: st for n, st in without.items() if n not in vram}
    diff = sorted(n for n in set(withq) | set(rest) if n not in vram and n != 'VRAM test' and withq.get(n) != rest.get(n))
    check(not diff, 'with /Q other lines differ: %s' % diff[:4])
    return '%d lines, the VRAM test SKIP' % len(withq)


def t_s3tests_streams_drift(c: Ctx) -> str:
    """S3TESTS group 765 when a Streams Processor register changes between its reads with no write (issue
    #325), on the Trio64V+ model from STREAMS_STB_POWER_ON (vgaemu streams_on_copy changes it after a
    whole read). As on the STB (765_016): MM81C0 bit 4, without a power-on value (V+ 21), 0 in the first
    read, 1 in the next five and 0 in the last: every line PASS and the INFO line 'Streams without a
    power-on value' gives 5 of 6 reads changed, first after mode 03h, MM81C0=003FD050(003FD040). The
    same with MM8180 bit 24 (power-on value 0): the five mode lines between WARN 02 with
    MM8180=01000000(00000000), the last PASS, and the INFO line 0 of 6."""
    if Machine.chip != 'vplus':
        raise Skip('no Streams Processor lines on the %s model (group 765)' % CHIPS[Machine.chip]['name'])
    com = c.tool('S3TESTS.COM')

    def run(reg: int, bit: int) -> list[str]:
        m = c.machine()
        st = m.attach_streams(STREAMS_STB_POWER_ON)
        st[reg] &= ~bit
        reads = [0]

        def on_copy(off: int) -> None:          # MM81FC is the last register of a read (mmstab)
            if off == 0x81FC:
                reads[0] += 1
                st[reg] = st[reg] | bit if 1 <= reads[0] <= 5 else st[reg] & ~bit
        m.streams_on_copy = on_copy
        r = m.run_com(com, '/S /G 765', max_insn=6_000_000_000)
        c.save('S3TESTS-DRIFT-%04X' % reg, r)
        check(r.exit is not None and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
        check(reads[0] == 7, 'S3TESTS read the Streams registers %d times, not 7' % reads[0])
        return [l for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS') if l.startswith('Streams ')]
    sp = run(0x81C0, 0x10)
    check(len(sp) == 8 and all(l.endswith('  PASS') for l in sp[:7]),
          'MM81C0 drifting: Streams lines not all PASS: %s' % [l for l in sp[:7] if not l.endswith('  PASS')])
    check(re.match(STREAMS_UNDEF_RE % (5, 6) + r', first after mode 03h: MM81C0=003FD050\(003FD040\)  INFO$', sp[7])
          is not None, 'MM81C0 drifting: the INFO line: %r' % sp[7])
    sp = run(0x8180, 0x0100_0000)
    want = ['WARN 02'] * 5 + ['PASS']
    got = [l.rsplit('  ', 1)[1] for l in sp[1:7]]
    check(len(sp) == 8 and sp[0].endswith('  PASS') and got == want
          and all('MM8180=01000000(00000000) 1 changed' in l for l in sp[1:6]),
          'MM8180 changed: the mode lines: %s' % sp[1:7])
    check(re.match(STREAMS_UNDEF_RE % (0, 6) + r'  INFO$', sp[7]) is not None, 'MM8180 changed: the INFO line: %r' % sp[7])
    return 'MM81C0 bit 4 drifting: PASS and INFO 5 of 6; MM8180 bit 24: WARN 02 on 5 mode lines'


def t_s3tests_streams_none(c: Ctx) -> str:
    """S3TESTS group 765 when nothing answers at the new MMIO (issue #316): every copy works and every
    Streams Processor register reads FFFFFFFFh, as on the STB after "Restart in MS-DOS mode" from
    Windows 98. MM81EC = FFFFFFFFh has the reserved FIFO allocation 11111b (V+ 21-13), so it is no
    register value: the first line is INFO 'no answer at the new MMIO (MM81EC FFFFFFFFh)', not a
    WARN or FAIL against the power-on value, and the mode lines are one SKIP line."""
    if Machine.chip != 'vplus':
        raise Skip('no Streams Processor lines on the %s model (group 765)' % CHIPS[Machine.chip]['name'])
    m = c.machine()
    m.attach_streams(STREAMS_STB_POWER_ON)
    m.streams_mute = True               # every copy reads FFh; the ROM's MM81EC write still lands (#364)
    r = m.run_com(c.tool('S3TESTS.COM'), '/S /G 765', max_insn=6_000_000_000)
    c.save('S3TESTS-NONE', r)
    check(r.exit is not None and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
    out = r.stdout.decode('latin1')
    sp = [l for _, l in tagged(out, 'S3TESTS') if l.startswith('Streams ')]
    check(len(sp) == 1 and re.match(r'Streams as found, in 101h +no answer at the new MMIO \(MM81EC FFFFFFFFh\)  INFO$',
                                    sp[0]) is not None, 'the Streams lines with no answer: %s' % sp)
    check(re.search(r'Streams after the mode sets +SKIP: no first read', out) is not None, 'no SKIP line for the mode lines')
    check(re.search(r'LPB as found, in 101h +SKIP: no first read', out) is not None, 'no SKIP line for the LPB line')
    return 'INFO no answer, the mode lines and the LPB line one SKIP line each'


def t_s3tests_lpb_on(c: Ctx) -> str:
    """S3TESTS group 765 with the LPB on after POST (issue #424): MMFF00 = 00000001h in the model, as a
    driver could leave it if a warm boot does not reset it (spec A open question 16). The LPB line WARN 01
    with MMFF00=00000001 (POST-49: the LPB off after POST), the Streams lines all PASS."""
    if Machine.chip != 'vplus':
        raise Skip('no Streams Processor lines on the %s model (group 765)' % CHIPS[Machine.chip]['name'])
    m = c.machine()
    m.attach_streams(STREAMS_STB_POWER_ON)
    m.lpb = 0x0000_0001
    r = m.run_com(c.tool('S3TESTS.COM'), '/S /G 765', max_insn=6_000_000_000)
    c.save('S3TESTS-LPB', r)
    check(r.exit is not None and r.exit[0] == 'exit', 'S3TESTS did not end: %s' % (r.exit,))
    tl = [l for _, l in tagged(r.stdout.decode('latin1'), 'S3TESTS')]
    lpb = [l for l in tl if l.startswith('LPB ')]
    check(len(lpb) == 1 and re.match(r'LPB as found, in 101h +MMFF00=00000001  WARN 01$', lpb[0]) is not None,
          'the LPB line with MMFF00 bit 0 = 1: %s' % lpb)
    bad = [l for l in tl if l.startswith('Streams ') and l.endswith(('WARN 01', 'WARN 02', 'FAIL 01'))]
    check(not bad, 'Streams lines not PASS: %s' % bad[:3])
    return 'LPB WARN 01, MMFF00=00000001'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('tool.s3tests.chip_id', t_s3tests_nochip, 's3 card cleanroom clean'),
    ('tool.s3tests.engine_fill', t_s3tests_engine_fill, 's3 card cleanroom clean'),
    ('tool.s3tests.mclk_board', t_s3tests_mclk_board, 's3 card cleanroom clean'),
    ('tool.s3tests.cr54_reserved', t_s3tests_cr54_reserved, 's3 card cleanroom clean'),
    ('tool.s3tests.debug_log', t_s3tests_vlog, 'vbe s3 tools card vram cleanroom clean'),
    ('tool.s3tests.window_b_faults', t_s3tests_winb, 's3 vbe card cleanroom clean'),
    ('tool.s3tests.s3_mode_numbers', t_s3tests_s3numbers, 's3 vbe card cleanroom clean'),
    ('tool.s3tests.ddc_probe', t_s3tests_ddcprobe, 's3 tools card cleanroom clean'),
    ('tool.s3tests.override', t_s3tests_override, 'vbe s3 tools card cleanroom clean'),
    ('tool.s3tests.dac_width', t_s3tests_dac, 's3 vbe card cleanroom clean'),
    ('tool.s3tests.quick', t_s3tests_q, 's3 vbe tools card cleanroom clean'),
    ('tool.s3tests.streams_drift', t_s3tests_streams_drift, 's3 tools card cleanroom clean'),
    ('tool.s3tests.streams_none', t_s3tests_streams_none, 's3 tools card cleanroom clean'),
    ('tool.s3tests.lpb_on', t_s3tests_lpb_on, 's3 tools card cleanroom clean'),
]
