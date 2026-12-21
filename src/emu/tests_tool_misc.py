"""tests_tool_misc.py - tool.dacdump, tool.wrsoak, tool.nextname, tool.ddcread, tool.s3_mclk, tool.s3alias, tool.profiler, tool.runtests_bat, tool.common: the other tools and what all tools share.

DACDUMP, WRSOAK, NEXTNAME, DDCREAD, S3_MCLK, S3ALIAS, PROFILER and RUNTESTS.BAT; tool.common: rules every tool keeps
(the summary line and exit code, the S3 locks, no CR6F read).

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  tool.dacdump.run
      DACDUMP.COM prints 3C2h, 3CCh and all 256 DAC entries it reads; the DAC model after POST is
      the reference, so the printed palette must equal it byte for byte.
  tool.wrsoak.run
      WRSOAK.COM /P 1: the ten tests PASS in order on the model's write path (write modes 0-3,
      latches, Mode X), the ROM line with our build text and CRC-32, the summary, exit 0; a byte
      changed between two blocks of the Mode X test gives that test a FAIL with its first
      difference and exit 1; /H, and /P 0, /X, /T 601 refused
  tool.nextname.run
      NEXTNAME.COM names RUNTESTS' next archive, RESULTS\\<code>_<nnn>.ZIP, in ZIPNAME.BAT: the
      modelled chip's code, 001 first, the highest nnn + 1 (other names ignored), a stale
      ZIPNAME.BAT deleted and 999 refused with exit 1, the file committed; /R (RUNTESTS' gate,
      #502) names the same with our ROM, exit 2 and no ZIPNAME.BAT without our build line or AA55
  tool.ddcread.run
      DDCREAD.COM (issue #282) with the emulator's MMFF20 and DDC2 monitor model (vgaemu
      attach_ddc, DdcMonitor) on the Trio64V+, V2 and UV+: every pass reads the monitor's
      128 bytes (sum 00, header ok); with no monitor NACK at A0h in every pass; on a board
      gating the lines with CR5C bits 1-0 only passes 2, 4 and 5 (and 9 on the V2); passes
      9 and 10 (I/O port) only on the V2, a SKIP line on the V+ and UV+ (CR6F not read,
      #267); CR38/39/53/5C, SR0D/1C, the 3D4h index and MMFF20 left as found. On the
      Trio32 and Trio64: nothing probed, exit 1
  tool.s3_mclk.run
      S3_MCLK.COM (issue #413, from the cleanroom export 89e28ec, where it is MCLK.COM): /H; the
      report gives the clock POST loaded (SR10/SR11 by the PLL formula) and writes nothing; /S 52 loads the highest pair at or
      below 52 MHz and reads it back (OK, exit 0); /S 70 /Y above the data book maximum, confirmed
      by /Y; /T /I 71 /Y steps up to the cap with every step PASS on the model, across pll.inc's
      gaps over 0.5 MHz (71039 to 71590 to 72186 kHz, #437) to the highest pair at or below the
      cap as its last step, names a recommended maximum and puts the clock found at the start back. SR08, CR38 and CR39 as found after each
  tool.s3alias.run
      S3ALIAS.COM (issue #502, from the cleanroom export 9e824e4): AH=00h AL=49h and 4Bh become VBE
      4F02h 101h and 103h (4F03h names them), AL bit 7 becomes BX bit 15 (the first byte of video
      memory as after 4F02h 8101h and 8103h), the caller's AX comes back, mode 03h is the BIOS's own;
      /H, /U without a copy refused, a second install refused, /U puts the INT 10h vector back.
      Where it installs: on the model's own PCI 5333:8811h it ends at once (exit 0, nothing hooked),
      with another vendor's ID it is refused (exit 1); the install runs with the ID read as
      5333:8901h
  tool.profiler.run
      PROFILER.COM (issue #413): every line key=value, first profiler=, then format=3 and bios=,
      last end=1, the two questions on stderr; exactly the format 3 keys (the S3 one s3.trio64.cr68), each value against the
      model (bios=ours, date=, card_name and dram, chip code, CR68, the memory, the clock,
      rom.ours); typed answers; the CRTC and sequencer registers and indexes as found; /N: no
      questions, the card name from the command line. A ROM without our build line: bios=vendor,
      rom.ours=0; no AA55: bios=none, rom.ours=0. No chip: exit 1, chip=NONE. /H, /X
  tool.runtests_bat
      RUNTESTS.BAT read as text: every file it writes zipped (named in ZIPLIST.TXT, one ZIP -@
      call) and nothing else, the header names them, every DOS tool runs (RUNTESTS_NOT_RUN apart), VGALOG /M, /D, /U in turn,
      S3_MCLK with no switch (the report, which changes nothing) before the first VGALOG /M,
      PROFILER /N with the label into PROFILE.TXT before it too (issue #431); the gate first:
      NEXTNAME /R, exit code 2 to a label that runs nothing (#502)
  tool.common.summary
      every VALIDATE and S3TESTS run of every test (Machine.on_exit, tool_summary): the exit
      code is 1 exactly when a line FAILs (2 when the environment check failed), the summary
      counts the result lines in all and by category and the SKIP lines; this test shows
      that a count one off, a FAIL line, a wrong exit code or a missing summary fails it
  tool.common.locks_kept
      VBESHOW, VGASHOW, EGASHOW and CGASHOW with /V, and VALIDATE and S3TESTS /V /G post,
      each on a locked card and with the S3 keys open: SR08 bits 3-0, CR38 and CR39 after
      the run as before it (issue #225: the /V register dump left them unlocked)
  tool.common.no_cr6f_read
      no tool reads CR6F on the Trio64V+ (VGAREGS and /V dumps show "--"; issue #267: on the STB
      Powergraph 64 a CR6F read leaves CR38 = CR39 = 10h until POST); on other models the dumps
      read it, and chipfind (NEXTNAME) on the Trio64V2 only
"""
from __future__ import annotations
import os, re, zlib

from vgaemu import CHIPS, DOS_DATE, ComResult, DdcMonitor, Machine, chip_ids
from testkit import Ctx, TOOL_SUMMARY, TestFn, check, ddc_edid, tool_summary


def t_dacdump(c: Ctx) -> str:
    """DACDUMP.COM prints 3C2h, 3CCh and all 256 DAC entries it reads; the DAC model after POST is
    the reference, so the printed palette must equal it byte for byte."""
    com = c.tool('DACDUMP.COM')
    m = c.machine()
    r = m.run_com(com, '', name='DACDUMP.COM')
    check(r.exit == ('exit', 0), 'DACDUMP ended with %s, stdout %r' % (r.exit, bytes(r.stdout)[:120]))
    lines = bytes(r.stdout).replace(b'\r\n', b'\n').split(b'\n')
    check(lines[0].startswith(b'DACDUMP '), 'title %r' % lines[:1])
    check(re.fullmatch(rb'3C2h=[0-9A-F]{2} 3CCh=[0-9A-F]{2}', lines[1]), 'header %r' % lines[1])
    ents = lines[2:2 + 256]
    pat = re.compile(rb'[0-9A-F]{2}: [0-9A-F]{2} [0-9A-F]{2} [0-9A-F]{2}')
    check(len(ents) == 256 and all(pat.fullmatch(l) for l in ents),
          'entry lines malformed: %r' % [l for l in ents if not pat.fullmatch(l)][:3])
    got = bytes(int(l[4 + 3 * k:6 + 3 * k], 16) for l in ents for k in range(3))
    want = m.dac_bytes()
    check(got == want, 'palette differs from the DAC model, first at byte %s' %
          next((i for i in range(len(want)) if got[i] != want[i]), '?'))
    h = m.run_com(com, '/H', name='DACDUMP.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'DACDUMP '),
          '/H ended with %s, %r' % (h.exit, bytes(h.stdout)[:60]))
    return '256 entries match the DAC model, header %r' % lines[1]


# t_wrsoak: the result lines WRSOAK prints, in its order
WRSOAK_TESTS = ('13h 8-bit writes', '13h 16-bit writes', '13h 32-bit writes', 'Mode X 8-bit latch copies, write mode 1',
                'Mode X 32-bit writes, write mode 0', '12h 8-bit writes, write mode 0',
                '12h 16-bit writes, write mode 0', '12h 32-bit writes, write mode 0',
                '12h 8-bit writes, write mode 2', '12h 8-bit writes, write mode 3')


def t_wrsoak(c: Ctx) -> str:
    """WRSOAK.COM /P 1, one pass of each test: the ten result lines PASS in order, each with its count
    line, the ROM line names our ROM by its build text and its CRC-32 (zlib.crc32 of the image's
    first 32 KB, romid.inc), the summary counts 10 passed, exit code 0; the model's write path (write
    modes 0-3, the latches, Mode X) is the reference the tool's own copy of the planes must match.
    A fault the card could make is found: a byte of plane 1 changed in the Mode X latch test (at the
    tool's tenth keyboard poll, between two blocks) gives that test a FAIL with its first difference,
    the others still PASS, and exit code 1.
    /H prints the help with exit 0, /P 0, /X and /T 601 are refused with exit 1."""
    com = c.tool('WRSOAK.COM')
    m = c.machine()
    r = m.run_com(com, '/P 1', name='WRSOAK.COM')
    out = bytes(r.stdout).decode('latin1')
    check(r.exit == ('exit', 0), 'WRSOAK /P 1 ended with %s, stdout %r' % (r.exit, out[-600:]))
    lines = out.split('\r\n')
    check(lines[0].startswith('WRSOAK '), 'title %r' % lines[:1])
    crc = '%08X' % (zlib.crc32(bytes(m.rom[:0x8000])) & 0xFFFFFFFF)
    check(lines[1].startswith('ROM reinVGA-') and lines[1].endswith(', CRC-32 ' + crc),
          'ROM line %r, expected our build text and CRC-32 %s' % (lines[1], crc))
    res = [l for l in lines if l.startswith('VGA  ')]
    names = [re.sub(r' \.* .*$', '', l[5:]) for l in res]
    check(names == list(WRSOAK_TESTS), 'tests %r' % names)
    check(all(l.endswith(' PASS') for l in res), 'not all PASS: %s' % ([l for l in res if not l.endswith(' PASS')]
          + [l for l in lines if l.startswith('     first') or l.startswith('     write') or l.startswith('     source')]))
    counts = [l for l in lines if re.fullmatch(r'     1 passes, \d+ KB written', l)]
    check(len(counts) == len(WRSOAK_TESTS), 'count lines %r' % counts)
    check('Passed: 10  Failed: 0  Warnings: 0  Info: 0  Skipped: 0' in lines, 'summary missing: %r' % lines[-4:])
    polls = [0]
    f = c.machine()

    def flip() -> None:
        polls[0] += 1
        if polls[0] == 10:
            f.vram[4 * 0xFFF0 + 1] ^= 0x5A          # plane 1, offset FFF0h

    f.on_key = flip
    r = f.run_com(com, '/P 1', name='WRSOAK.COM')
    lines = bytes(r.stdout).decode('latin1').split('\r\n')
    bad = [l for l in lines if l.startswith('VGA  ') and not l.endswith(' PASS')]
    check(r.exit == ('exit', 1) and len(bad) == 1 and bad[0].startswith('VGA  ' + WRSOAK_TESTS[3])
          and re.search(r' FAIL 000[12]$', bad[0]) is not None
          and any(l.startswith('     first difference: pass 1 ') and ' plane 1 offset FFF0h ' in l for l in lines)
          and all(re.fullmatch(r'VGA  .* \.+  (PASS|FAIL 000[12])', l) for l in lines if l.startswith('VGA  ')),
          'a changed byte in the Mode X test: exit %s, %r' % (r.exit, [l for l in lines if l.startswith(('VGA', '     f'))]))
    h = m.run_com(com, '/H', name='WRSOAK.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'WRSOAK '), '/H: %s' % (h.exit,))
    for opt in ('/P 0', '/X', '/T 601'):
        b = m.run_com(com, opt, name='WRSOAK.COM')
        check(b.exit == ('exit', 1), '%s: %s, expected exit 1' % (opt, b.exit))
    return '10 tests PASS in one pass each, ROM CRC-32 %s; a changed byte found; /H, /P 0, /X, /T 601' % crc


def t_nextname(c: Ctx) -> str:
    """NEXTNAME.COM writes ZIPNAME.BAT, "set ZIPNAME=RESULTS\\<code>_<nnn>.ZIP": the code of the modelled chip
    (764X/764P by CR2F 20h/02h on a Trio64, else 764; 765, 775, 732, 767), nnn one more than the highest
    <code>_<three digits>.ZIP in RESULTS (001 when there is none); other names do not count. With 999 there it
    ends with exit 1 and leaves no ZIPNAME.BAT, not even a stale one. The file is committed before the exit.
    On the Trio64V2 model with PCI device 8900h (the 86C755) chipfind names the Trio64V2/DX and the code
    is 755. /R, RUNTESTS' gate (#502), names the same with our ROM; with our build line gone or no AA55
    at C000:0000 it ends with exit 2 and no ZIPNAME.BAT, where NEXTNAME without /R names the archive."""
    com = c.tool('NEXTNAME.COM')
    code = chip_code()
    other = '775' if code != '775' else '765'
    def run(names: list[str], stale: bool = False, args: str = '',
            patch: tuple[int, bytes] | None = None) -> tuple[ComResult, str | None]:
        files = {'RESULTS\\' + n: b'PK' for n in names}
        if stale:
            files['ZIPNAME.BAT'] = b'set ZIPNAME=RESULTS\\OLD.ZIP\r\n'
        m = c.machine()
        if patch is not None:
            m.mu.mem_write(0xC0000 + patch[0], patch[1])
        r = m.run_com(com, args, name='NEXTNAME.COM', files=files)
        bat = r.files.get('ZIPNAME.BAT')
        return r, None if bat is None else bytes(bat).decode('latin1')
    r, bat = run([])
    want = 'set ZIPNAME=RESULTS\\%s_001.ZIP\r\n' % code
    check(r.exit == ('exit', 0) and bat == want, 'empty RESULTS: exit %s, ZIPNAME.BAT %r, expected %r; stdout %r'
          % (r.exit, bat, want, bytes(r.stdout)))
    out = bytes(r.stdout).decode('latin1')
    check(out.startswith('NEXTNAME ') and ', code %s\r\n' % code in out, 'stdout %r: no title or code %s' % (out, code))
    check('ZIPNAME.BAT' in r.synced, 'ZIPNAME.BAT closed without a commit (AH=68h or AH=0Dh)')
    r, bat = run(['%s_003.ZIP' % code, '%s_099.ZIP' % code, '%s_12.ZIP' % code, '%s_ABC.ZIP' % code,
                  '%s_5000.ZIP' % code, '%s_500.ZIP' % other], stale=True)
    want = 'set ZIPNAME=RESULTS\\%s_100.ZIP\r\n' % code
    check(r.exit == ('exit', 0) and bat == want, 'after 099: exit %s, ZIPNAME.BAT %r, expected %r' % (r.exit, bat, want))
    r, bat = run(['%s_999.ZIP' % code], stale=True)
    check(r.exit == ('exit', 1) and bat is None, 'with 999: exit %s, ZIPNAME.BAT %r, expected exit 1 and none'
          % (r.exit, bat))
    r, bat = run(['%s_003.ZIP' % code], args='/R')
    want = 'set ZIPNAME=RESULTS\\%s_004.ZIP\r\n' % code
    check(r.exit == ('exit', 0) and bat == want, '/R, our ROM: exit %s, ZIPNAME.BAT %r, expected %r' % (r.exit, bat, want))
    for what, patch in (('no build line', (c.rom.find(b'Build reinVGA-'), b'Built')), ('no AA55', (0, b'\0\0'))):
        r, bat = run([], stale=True, args='/R', patch=patch)
        out = bytes(r.stdout).decode('latin1')
        check(r.exit == ('exit', 2) and bat is None and 'not the reinVGA ROM' in out,
              '/R, %s: exit %s, ZIPNAME.BAT %r, stdout %r; expected exit 2 and none' % (what, r.exit, bat, out))
        r, bat = run([], patch=patch)
        check(r.exit == ('exit', 0) and bat is not None, 'no /R, %s: exit %s, ZIPNAME.BAT %r' % (what, r.exit, bat))
    h = c.machine().run_com(com, '/H', name='NEXTNAME.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'NEXTNAME '), '/H ended with %s' % (h.exit,))
    if Machine.chip == 'v2':
        CHIPS['v2']['dev'] = 0x8900
        try:
            r, bat = run([])
        finally:
            CHIPS['v2']['dev'] = 0x8901
        want = 'set ZIPNAME=RESULTS\\755_001.ZIP\r\n'
        check(r.exit == ('exit', 0) and bat == want, 'device 8900h: ZIPNAME.BAT %r, expected %r' % (bat, want))
        out = bytes(r.stdout).decode('latin1')
        check('chip: Trio64V2/DX' in out, 'device 8900h: stdout %r does not name the Trio64V2/DX' % out)
        code += ', 755 on 8900h'
    return 'code %s: 001, 100 after 099, 999 refused, /R gate' % code


def ddcread_board(c: Ctx, com: bytes, name: str, mon: bool, gate: bool, edids: tuple[int, ...]) -> str:
    """One DDCREAD run of t_ddcread on a fresh machine with attach_ddc(monitor if mon, gate): the passes
    in edids read the 128 bytes, every other pass gets NACK at A0h, and the registers are left as
    found."""
    edid = ddc_edid()
    want = ''.join('  EDID %02X: %s\r\n' % (o, ' '.join('%02X' % b for b in edid[o:o + 16])) for o in range(0, 128, 16))
    v2 = Machine.chip == 'v2'
    m = c.machine()
    d = m.attach_ddc(DdcMonitor(edid) if mon else None, gate)
    cr, sq = m.r['crtc'], m.r['seq']
    if gate:                        # the board's lines start disconnected (whatever POST left in CR5C)
        cr[0x5C] = cr.get(0x5C, 0) & ~3
    before = {k: cr.get(k, 0) for k in (0x38, 0x39, 0x53, 0x5C)}
    sbefore = {k: sq.get(k, 0) for k in (0x0D, 0x1C)}
    idx = m.r.get('ci')
    r = m.run_com(com, '', name='DDCREAD.COM')
    c.save('DDCREAD-' + name, r)
    out = bytes(r.stdout).decode('latin1')
    check(r.exit == ('exit', 0), '%s: exit %s' % (name, r.exit))
    check(out.startswith('DDCREAD '), '%s: first line %r, expected the version line' % (name, out[:60]))
    hdr = 'CR6F=%s CR53=%02X CR5C=%02X SR0D=%02X SR1C=%02X\r\n' % (
        '%02X' % cr.get(0x6F, 0) if v2 else '--', before[0x53], before[0x5C], sbefore[0x0D], sbefore[0x1C])
    check(hdr in out, '%s: chip line without %r: %r' % (name, hdr, out[:200]))
    n = 10 if v2 else 8
    blocks = out.split('Pass ')[1:]
    check(len(blocks) == n, '%s: %d passes, expected %d' % (name, len(blocks), n))
    check(v2 or 'Passes 9 and 10 (I/O port) SKIP: CR6F is not read' in out,
          '%s: no SKIP line for passes 9 and 10 (CR6F not read, #267)' % name)
    for k, b in enumerate(blocks, 1):
        if k in edids:
            check('A0h=ACK 00h=ACK A1h=ACK' in b and want in b and 'EDID sum=00 header=ok' in b,
                  '%s pass %d: no EDID read:\n%s' % (name, k, b))
        else:
            check('A0h=NACK' in b and 'EDID 00:' not in b and 'no answer at A0h' in b,
                  '%s pass %d: expected NACK at A0h:\n%s' % (name, k, b))
    check('Summary: %d of %d passes read an EDID' % (len(edids), n) in out, '%s: summary: %r' % (name, out[-80:]))
    if d.monitor is not None:
        acks = d.monitor.acks
        check(acks.count(0xA0) == len(edids) and acks.count(0xA1) == len(edids),
              '%s: the monitor acknowledged %s, expected A0h and A1h %d times'
              % (name, ' '.join('%02X' % a for a in acks), len(edids)))
    after = {k: cr.get(k, 0) for k in before}
    safter = {k: sq.get(k, 0) for k in sbefore}
    check(after == before and safter == sbefore and d.mmff20 == 0 and m.r.get('ci') == idx,
          '%s: left CR38/39/53/5C %s (found %s), SR0D/1C %s (found %s), MMFF20 %02X, 3D4h index %s (found %s)'
          % (name, after, before, safter, sbefore, d.mmff20, m.r.get('ci'), idx))
    return '%s %d EDID' % (name, len(edids))


def t_ddcread(c: Ctx) -> str:
    """DDCREAD.COM (issue #282) on a model with the serial port register MMFF20 (Machine.attach_ddc) and
    a DDC2 monitor on its lines (DdcMonitor, ddc_edid): on the Trio64V+, V2 and UV+ models every pass
    gets ACK at A0h, 00h and A1h and prints the 128 bytes, the sum 00 and the header ok (MMIO: 1 as
    found, 2 SR0D bits 1-0 cleared and CR5C bits 1-0 set, 3 SR0D and SR1C bits 1-0 cleared, 4 and 5 one
    SR0D bit, 6 to 8 CR5C bits 1-0 = 01b, 10b, 00b; on the Trio64V2 also the I/O port E8h: 9 as 2, 10
    as 3; on the Trio64V+ and UV+ CR6F is not read (#267), so passes 9 and 10 are one SKIP line; the
    model does not hold the clock with SR0D, so every pass reads); with no monitor every pass prints
    NACK at A0h and no EDID; on a board that connects the lines only while CR5C bits 1-0 = 11b (a test
    fixture, which starts with them clear) only passes 2, 4, 5 (and 9) read it. DDCREAD leaves CR53,
    CR5C, SR0D, SR1C, CR38, CR39, the 3D4h index and MMFF20 as found. On the Trio32 and Trio64 models
    (no MMFF20, the data books) it probes nothing and exits 1. Every expectation is the EDID the
    fixture holds, the EDID header and checksum (VESA) and MMFF20 as the data book defines it."""
    com = c.tool('DDCREAD.COM')
    h = c.machine().run_com(com, '/H', name='DDCREAD.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'DDCREAD '),
          '/H ended with %s, %r' % (h.exit, bytes(h.stdout)[:60]))
    if not CHIPS[Machine.chip]['mmff20']:
        r = c.machine().run_com(com, '', name='DDCREAD.COM')
        c.save('DDCREAD', r)
        out = bytes(r.stdout).decode('latin1')
        check(r.exit == ('exit', 1) and 'no serial port register MMFF20' in out,
              'on %s: exit %s, output %r' % (Machine.chip, r.exit, out[-200:]))
        check(out.startswith('DDCREAD '), 'first line %r, expected the version line' % out[:60])
        return 'no MMFF20 on the %s: nothing probed, exit 1' % CHIPS[Machine.chip]['name']
    v2 = Machine.chip == 'v2'
    every = tuple(range(1, 11 if v2 else 9))
    gated = (2, 4, 5, 9) if v2 else (2, 4, 5)
    return ', '.join(ddcread_board(c, com, name, mon, gate, edids) for name, mon, gate, edids in (
        ('monitor', True, False, every), ('none', False, False, ()), ('gated', True, True, gated)))


def mclk_khz(sr10: int, sr11: int) -> int:
    """The MCLK in kHz of an SR10/SR11 pair by the tools' integer formula (pll.inc, VALIDATE pllcalc,
    PLL-1): (14318 x (M + 2) / (N + 2)) >> R."""
    n, r, m = sr10 & 0x1F, (sr10 >> 5) & 3, sr11 & 0x7F
    return (14318 * (m + 2) // (n + 2)) >> r


def pll_khz() -> list[int]:
    """The clocks of pll.inc in kHz, in its rising order."""
    with open(PLL_INC) as f:
        return [int(k) for k in re.findall(r'^\s*dd (\d+)', f.read(), re.M)]


def mclk_run(c: Ctx, com: bytes, args: str) -> tuple[str, tuple[int, int], tuple[int, int]]:
    """S3_MCLK with args on a fresh machine: (its output, SR10/SR11 before, after). Checks the exit
    code 0 and that SR08, CR38 and CR39 are as found."""
    m = c.machine()
    seq, crtc = m.r['seq'], m.r['crtc']
    locks = (seq.get(8, 0) & 0x0F, crtc.get(0x38, 0), crtc.get(0x39, 0))
    before = (seq.get(0x10, 0), seq.get(0x11, 0))
    r = m.run_com(com, args, name='S3_MCLK.COM', max_insn=4_000_000_000)
    c.save('S3MCLK%d' % len(args), r)
    out = bytes(r.stdout).decode('latin1')
    check(r.exit == ('exit', 0), 'S3_MCLK %s: exit %s, output %r' % (args, r.exit, out[-200:]))
    check((seq.get(8, 0) & 0x0F, crtc.get(0x38, 0), crtc.get(0x39, 0)) == locks,
          'S3_MCLK %s: the S3 locks not as found' % args)
    return out, before, (seq.get(0x10, 0), seq.get(0x11, 0))


def t_mclk(c: Ctx) -> str:
    """S3_MCLK.COM: the report, /S and /T on the model (the tests in this module's header)."""
    com = c.tool('S3_MCLK.COM')
    h = c.machine().run_com(com, '/H', name='S3_MCLK.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'S3_MCLK '), '/H: %s' % (h.exit,))
    out, before, after = mclk_run(c, com, '')
    check(out.startswith('S3_MCLK '), 'first line %r, expected the version line' % out[:40])
    khz = mclk_khz(*before)
    check('Memory clock: %d.%03d MHz' % (khz // 1000, khz % 1000) in out,
          'report: %r, expected the POST clock %d kHz' % (out, khz))
    check(after == before, 'the report changed SR10/SR11: %s to %s' % (before, after))
    out, _, after = mclk_run(c, com, '/S 52')
    mm = re.search(r'set to (\d+)\.(\d{3}) MHz \(requested 52\.000 MHz, SR10=([0-9A-F]{2}) SR11=([0-9A-F]{2}) '
                   r'read back\): OK', out)
    check(mm is not None, '/S 52: no OK line in %r' % out[-300:])
    assert mm is not None
    got = int(mm.group(1)) * 1000 + int(mm.group(2))
    check(after == (int(mm.group(3), 16), int(mm.group(4), 16)) and mclk_khz(*after) == got and 51000 < got <= 52000,
          '/S 52: %d kHz, SR10/SR11 %s' % (got, after))
    out, _, after = mclk_run(c, com, '/S 70 /Y')
    check('Confirmed: /Y given' in out and ': OK' in out and 69000 < mclk_khz(*after) <= 70000,
          '/S 70 /Y: %r, SR10/SR11 %s' % (out[-300:], after))
    out, before, after = mclk_run(c, com, '/T /I 71 /Y')
    steps = re.findall(r'^STEP .* (PASS|FAIL)\r?$', out, re.M)
    check(steps and set(steps) == {'PASS'}, '/T: steps %s' % steps)
    khzs = [round(float(f) * 1000) for f in re.findall(r'^STEP ([\d.]+) MHz .* PASS\r?$', out, re.M)]
    top = max(k for k in pll_khz() if k <= 75000)       # the cap: the 60 MHz maximum + 25 %
    check({71590, 72186} <= set(khzs) and khzs[-1] == top,
          '/T: steps %s kHz, expected 71590 and 72186 (gaps over 0.5 MHz) and %d last (#437)' % (khzs, top))
    check('Recommended max ' in out and 'Restored ' in out and after == before,
          '/T: %r, SR10/SR11 %s after, %s before' % (out[-300:], after, before))
    return 'report %d kHz, /S 52 %d kHz, /S 70 /Y, /T %d steps' % (khz, got, len(steps))


def chip_code() -> str:
    """The chip code chipcode (chip.inc) gives the model's chip: NEXTNAME's archive code, PROFILER's chip=."""
    return {'v2': '775', 'vplus': '765', 'trio32': '732', 'uvplus': '767'}.get(
        Machine.chip, {0x20: '764X', 0x02: '764P'}.get(chip_ids()[2], '764'))


PROFILE_LINE = re.compile(r'[a-z][a-z0-9._]*=[^=\r\n]*')


def profile_run(c: Ctx, m: Machine, name: str, want_exit: int, args: str = '') -> dict[str, str]:
    """PROFILER args on m: checks the exit code, the line format (key=value, CR LF, the first line profiler=,
    the last end=1, no key twice), the two questions on stderr and not on stdout (none with /N), and that the CRTC and
    sequencer registers and indexes are as found (SR08 bits 3-0: bits 7-4 do not read back on the Trio64
    model); returns the keys and values."""
    crtc, seq = dict(m.r['crtc']), dict(m.r['seq'])
    idx = (m.r.get('ci'), m.r.get('si'))
    r = m.run_com(c.tool('PROFILER.COM'), args, name='PROFILER.COM')
    c.save(name, r)
    out = bytes(r.stdout).decode('latin1')
    check(r.exit == ('exit', want_exit), '%s: exit %s, expected %d; output %r' % (name, r.exit, want_exit, out[-200:]))
    check(out.endswith('\r\n'), '%s: output does not end with CR LF' % name)
    lines = out[:-2].split('\r\n')
    bad = [l for l in lines if not PROFILE_LINE.fullmatch(l)]
    check(not bad, '%s: lines not key=value: %r' % (name, bad[:3]))
    keys = [l.split('=', 1)[0] for l in lines]
    check(len(set(keys)) == len(keys), '%s: a key twice: %s' % (name, keys))
    check(keys[:3] == ['profiler', 'format', 'bios'] and lines[-1] == 'end=1',
          '%s: first keys %r, last line %r' % (name, keys[:3], lines[-1]))
    err = bytes(r.stderr).decode('latin1')
    if args.upper().startswith('/N'):
        check(err == '', '%s: /N asks nothing, stderr %r' % (name, err[:200]))
    else:
        check(err.startswith('Card name ') and '\r\nDRAM part number ' in err and 'Card name' not in out,
              '%s: the questions not on stderr alone: stderr %r' % (name, err[:200]))
    seq8 = seq.get(8, 0) & 0x0F, m.r['seq'].get(8, 0) & 0x0F
    m.r['seq'][8], seq[8] = seq8
    check(m.r['crtc'] == crtc and m.r['seq'] == seq and (m.r.get('ci'), m.r.get('si')) == idx,
          '%s: registers changed: CR %s, SR %s, indexes %s -> %s' % (
              name, {k: v for k, v in m.r['crtc'].items() if crtc.get(k) != v},
              {k: v for k, v in m.r['seq'].items() if seq.get(k) != v}, idx, (m.r.get('ci'), m.r.get('si'))))
    return dict(l.split('=', 1) for l in lines)


def profile_want(c: Ctx, m: Machine) -> dict[str, str]:
    """What PROFILER should print on m, from the model and the ROM image (t_profiler), but profiler=."""
    crtc, seq = m.r['crtc'], m.r['seq']
    cr36 = crtc.get(0x36, 0)
    types = {'trio64': ('reserved', 'reserved', 'edo', 'fpm'), 'trio32': ('reserved', 'reserved', 'edo', 'fpm'),
             'vplus': ('edo1', 'reserved', 'edo2', 'fpm')}.get(Machine.chip, ('edo1', 'sgram', 'edo2', 'fpm'))
    sr10, sr11 = seq.get(0x10, 0), seq.get(0x11, 0)
    return {'format': '3', 'bios': 'ours', 'date': '%04d-%02d-%02d' % DOS_DATE, 'card_name': 'unknown', 'dram': 'unknown',
            'chip': chip_code(), 's3.trio64.cr68': '%02X' % crtc.get(0x68, 0), 'mem.kb': str(m.vlim >> 10),
            'mem.type': types[(cr36 >> 2) & 3], 'mclk.khz': str(mclk_khz(sr10, sr11)), 'rom.ours': '1', 'end': '1'}


def t_s3alias(c: Ctx) -> str:
    """S3ALIAS.COM: AH=00h AL=49h and 4Bh become VBE 4F02h 101h and 103h (VESA mode numbers, RBIL table
    00083), AL bit 7 becomes BX bit 15 (preserve display memory, RBIL table 04082), the caller's AX comes
    back; every other AH=00h call goes to the BIOS unchanged; a second install is refused; /U restores
    INT 10h. Expectations from VBE and the tool's own interface only, no BIOS mode numbering (spec C
    S3M-2; ported from the cleanroom export 9e824e4, issue #502). It installs only on an S3 card that
    is not PCI 5333:8811h (our ROM gives 49h and 4Bh there itself): the model's 8811h ends it at once,
    another vendor's ID is refused, and the rest of the test reads the ID as 5333:8901h (the PCI BIOS
    model's configuration dword 0, _pci_cfg, replaced on this machine)."""
    com = c.tool('S3ALIAS.COM')
    m = c.machine()
    runs: list[bytes] = []
    model_cfg = m._pci_cfg

    def pci_id(dword: int) -> None:
        m._pci_cfg = lambda reg: dword if reg == 0 else model_cfg(reg)     # type: ignore[method-assign]

    def logged(tail: str, seg: int) -> ComResult:
        r = m.run_com(com, tail, seg=seg, name='S3ALIAS.COM')
        runs.append(('S3ALIAS %s' % tail).encode() + b' -> ' + repr(r.exit).encode() + b'\r\n' + bytes(r.stdout))
        with open(os.path.join(c.logs, 'S3ALIAS.LOG'), 'wb') as f:
            f.write(b'\r\n'.join(runs))
        return r
    r = logged('/H', 0x3000)
    check(r.exit == ('exit', 0) and bytes(r.stdout).startswith(b'S3ALIAS ') and b'/U' in bytes(r.stdout),
          '/H: %s %r' % (r.exit, bytes(r.stdout)[:60]))
    r = logged('/U', 0x3000)
    check(r.exit == ('exit', 1), '/U without an installed copy: %s' % (r.exit,))
    vec = m.mem(0x40, 4)
    r = logged('', 0x2000)
    check(r.exit == ('exit', 0) and b'not needed' in bytes(r.stdout) and m.mem(0x40, 4) == vec,
          'PCI 5333:8811h: %s %r, expected exit 0, "not needed" and INT 10h not hooked' % (r.exit, bytes(r.stdout)[:80]))
    pci_id(0x47521002)
    r = logged('', 0x2000)
    check(r.exit == ('exit', 1) and b'not an S3 card' in bytes(r.stdout) and m.mem(0x40, 4) == vec,
          'PCI 1002:4752: %s %r, expected exit 1, "not an S3 card" and INT 10h not hooked' % (r.exit, bytes(r.stdout)[:80]))
    pci_id(0x89015333)
    r = logged('', 0x2000)
    check(r.exit is not None and r.exit[0] == 'tsr', 'install: %s' % (r.exit,))
    check(m.mem(0x40, 4) != vec, 'install: INT 10h not hooked')

    def vbe_mode() -> int | None:
        q = m.int10(0x4F03)
        return q['bx'] & 0x3FFF if q['ax'] == 0x004F else None
    for al, want in ((0x49, 0x101), (0x4B, 0x103)):
        q = m.int10(al)
        check(q['ax'] == al, "AH=00h AL=%02Xh: AX=%04Xh back, expected the caller's %04Xh" % (al, q['ax'], al))
        got = vbe_mode()
        check(got == want, 'AH=00h AL=%02Xh: 4F03h gives %s, expected VBE %03Xh'
              % (al, '%03Xh' % got if got is not None else None, want))

    # bit 7 (keep video memory) must reach the BIOS as BX bit 15: AL=C9h and 49h leave the first byte of
    # video memory as 4F02h 8101h and 0101h do (what the BIOS does with bit 15 is the BIOS's matter); the
    # marker goes through the A0000 window, as a program writes it (Machine.sync)
    def after(ax: int, bx: int) -> tuple[int, int | None]:
        m.int10(0x4F02, bx=0x0101)
        m.sync()
        m.mu.mem_write(0xA0000, b'\x5a')
        m.int10(ax, bx=bx)
        m.sync()
        return m.vram[0], vbe_mode()
    for al, bx in ((0xC9, 0x8101), (0x49, 0x0101), (0xCB, 0x8103), (0x4B, 0x0103)):
        seen, ref = after(al, 0), after(0x4F02, bx)
        check(seen == ref, 'AH=00h AL=%02Xh: first byte %02Xh and mode %s, 4F02h %04Xh gives %02Xh and %s'
              % (al, seen[0], seen[1], bx, ref[0], ref[1]))
    m.int10(0x03)
    check(m.mem(0x449, 1)[0] == 0x03 and vbe_mode() == 0x03, 'mode 03h changed by S3ALIAS')
    r = logged('', 0x4000)
    check(r.exit == ('exit', 1), 'second install not refused: %s' % (r.exit,))
    r = logged('/U', 0x4000)
    check(r.exit == ('exit', 0), '/U failed: %s %r' % (r.exit, bytes(r.stdout)))
    check(m.mem(0x40, 4) == vec, '/U: INT 10h vector %s, expected %s' % (m.mem(0x40, 4).hex(), vec.hex()))
    return '8811h not needed, another vendor refused; 49h -> 101h, 4Bh -> 103h, bit 7 -> bit 15, AX kept, /U restores INT 10h'


def t_profiler(c: Ctx) -> str:
    """PROFILER.COM (issue #413): every line key=value (profile_run), each value against the model
    (profile_want), exactly the keys of format 3 (owner, 17 December 2026: only what a build or a board
    decision uses): card_name and dram unknown when Enter alone answers, the chip code (as NEXTNAME's),
    CR68 as POST left it, bios=ours, the memory by POST's size and CR36's type codes (T64-MEM-5,
    VP-MEM-3, V2-MEM-2), the clock by the PLL formula from SR10/SR11, rom.ours=1; nothing changed;
    date= the emulated DOS date (DOS_DATE). Typed answers: leading and trailing blanks dropped,
    Backspace, '=' refused. /N: no questions, card_name the rest of the command line by the same rules
    (unknown when empty, '=' left out, at most 40 characters), dram=unknown. A ROM without
    our build line stands for a vendor ROM: bios=vendor, rom.ours=0 and no other rom. key
    (no vendor ROM content, AGENTS.md, owner 17 December 2026); with no AA55 at C000:0000 bios=none and
    rom.ours=0. With no chip
    found (a PCI device ID chipfind does not search) exit 1 and chip=NONE, no CR68, memory or clock
    lines, rom.ours still there.
    /H exits 0, an unknown option 1."""
    com = c.tool('PROFILER.COM')
    m = c.machine()
    want = profile_want(c, m)
    p = profile_run(c, m, 'PROFILER', 0)
    diff = {k: (p.get(k), v) for k, v in want.items() if p.get(k) != v}
    check(not diff, 'values (got, expected): %s' % diff)
    check(p['profiler'].startswith('1.') and set(p) == set(want) | {'profiler'},
          'keys not expected: %s, missing: %s' % (sorted(set(p) - set(want) - {'profiler'}), sorted(set(want) - set(p))))
    typed = [ord(ch) for ch in '  STB Powergraph 64X'] + [0x0E08] + [ord(ch) for ch in '  '] + [0x1C0D] + \
            [ord(ch) for ch in 'V53C=16258H50'] + [0x1C0D]
    q = profile_run(c, c.machine(typed), 'PROFILER-TYPED', 0)
    check((q['card_name'], q['dram']) == ('STB Powergraph 64', 'V53C16258H50'),
          'typed answers: card_name %r dram %r' % (q['card_name'], q['dram']))
    for args, card in (('/N', 'unknown'), ('/n   DSP-3364P 2MB=70MHz  ', 'DSP-3364P 2MB70MHz'), ('/N ' + 'x' * 50, 'x' * 40)):
        q = profile_run(c, c.machine(), 'PROFILER-N', 0, args)
        check({k: v for k, v in q.items() if k != 'profiler'} == dict(want, card_name=card),
              '%r: card_name %r dram %r, other values %s' % (args, q['card_name'], q['dram'],
                                                            {k: v for k, v in q.items() if want.get(k, v) != v}))
    rom = c.rom
    b = rom.find(b'Build reinVGA-')
    m = c.machine()
    m.mu.mem_write(0xC0000 + b, b'Built')
    q = profile_run(c, m, 'PROFILER-NOTOURS', 0)
    check(q['bios'] == 'vendor' and {k: v for k, v in q.items() if k.startswith('rom.')} == {'rom.ours': '0'},
          'ROM without our build line: %s' % {k: v for k, v in q.items() if k == 'bios' or k.startswith('rom.')})
    m = c.machine()
    m.mu.mem_write(0xC0000, b'\x00\x00')
    q = profile_run(c, m, 'PROFILER-NOROM', 0)
    check(q['bios'] == 'none' and {k: v for k, v in q.items() if k.startswith('rom.')} == {'rom.ours': '0'},
          'no AA55 at C000:0000: %s' % q)
    dev = CHIPS[Machine.chip]['dev']
    CHIPS[Machine.chip]['dev'] = 0x1234
    try:
        n = profile_run(c, c.machine(), 'PROFILER-NONE', 1)
    finally:
        CHIPS[Machine.chip]['dev'] = dev
    check(n['chip'] == 'NONE' and not {'s3.trio64.cr68', 'mem.kb', 'mem.type', 'mclk.khz'} & set(n) and n['rom.ours'] == '1',
          'no chip: %s' % n)
    h = c.machine().run_com(com, '/H', name='PROFILER.COM')
    check(h.exit == ('exit', 0) and bytes(h.stdout).startswith(b'PROFILER '), '/H: %s' % (h.exit,))
    h = c.machine().run_com(com, '/X', name='PROFILER.COM')
    check(h.exit == ('exit', 1), '/X: %s, expected exit 1' % (h.exit,))
    return 'chip=%s s3.trio64.cr68=%s mclk.khz=%s; typed, /N, not ours, no ROM, no chip, /H, /X' % (
        p['chip'], p['s3.trio64.cr68'], p['mclk.khz'])


# the DOS tools of TOOLS.ZIP that RUNTESTS.BAT does not run, with why (t_runtests_bat)
RUNTESTS_NOT_RUN = {'DACDUMP': 'a bench dump of the DAC by hand; VALIDATE and S3TESTS read the DAC themselves',
                    'WRSOAK': 'a soak run of minutes to hours, started by hand (WRSOAK > SOAK.LOG)',
                    'VGAREGSW': 'the Win32 build of VGAREGS, for a DOS box under Windows',
                    'S3ALIAS': "a TSR for Pinball Illusions' S3 driver, loaded by hand before the game (not on 8811h)"}


PLL_INC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'common', 'pll.inc')


RUNTESTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'runtests.bat')


MAKEFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Makefile')


def t_runtests_bat(c: Ctx) -> str:
    """RUNTESTS.BAT, read as text (issue #331; the emulator runs no COMMAND.COM): every file the run
    writes is named in ZIPLIST.TXT, which one ZIP -@ call packs (Zip 3.0 cannot add to an archive):
    the redirections, the REN targets, the .DBG of each tool run with /V, VGAREGS.TXT, VGALOG.BIN,
    CARD.TXT, and nothing else is; the header names the same files, every DOS tool of the
    Makefile's TOOLS runs (RUNTESTS_NOT_RUN apart), every VGALOG /M is followed by /D and /U, and S3_MCLK
    runs as a report only (no /S or /T: the memory clock stays the one POST loaded for every test after
    it) before the first VGALOG /M, so its 4F00h call is in no VGALOG file; PROFILER runs once, as
    "PROFILER /N %1 ... > PROFILE.TXT" (no questions, the label as the card name), before it too (#431).
    The gate comes first (#502): NEXTNAME /R, and its exit code 2 jumps to a label that only prints and
    ends, before RESULTS is made or anything else runs."""
    lines = [l.strip() for l in open(RUNTESTS, encoding='latin1') if l.strip()]
    head = ' '.join(l[4:] for l in lines if l.lower().startswith('@rem'))
    body = [l.lstrip('@') for l in lines if not l.lower().startswith('@rem')]
    zips = [l for l in body if l.lower().startswith('zip ')]
    check(zips == ['zip -q -@ %ZIPNAME% < ziplist.txt'],
          'RUNTESTS.BAT packs not with one "zip -q -@ %%ZIPNAME%% < ziplist.txt" (Zip 3.0 cannot add to an archive): %s'
          % zips)
    zipped = {mm.group(1).upper() for l in body for mm in [re.fullmatch(r'echo ([^\s>]+)>>? ziplist\.txt', l, re.I)] if mm}
    written = {l.split('>')[-1].strip().upper() for l in body if '>' in l and not l.lower().startswith('echo')}
    written |= {mm.group(1).upper() for l in body for mm in [re.search(r'\bren \S+ (\S+)$', l, re.I)] if mm}
    written |= {l.split()[0].upper() + '.DBG' for l in body if ' /V' in l.upper()}
    written |= {'VGAREGS.TXT', 'VGALOG.BIN', 'CARD.TXT'}
    check(written <= zipped, 'RUNTESTS.BAT writes files no ZIP line packs: %s' % sorted(written - zipped))
    check(zipped <= written, 'RUNTESTS.BAT packs files the run does not write (stale ones from before): %s'
          % sorted(zipped - written))
    named = {w.upper() for w in re.findall(r'\b(\w+\.(?:LOG|DBG|TXT|BIN))\b', head, re.I)}
    named |= {t + '.DBG' for t in ('VALIDATE', 'S3TESTS', 'VBESHOW', 'VGASHOW', 'EGASHOW', 'CGASHOW')
              if 'the .DBG files' in head}
    check(zipped - {'CARD.TXT'} <= named, 'RUNTESTS.BAT header does not name %s' % sorted(zipped - named - {'CARD.TXT'}))
    tools = re.search(r'^TOOLS = (.*)$', open(MAKEFILE).read(), re.M)
    assert tools is not None
    dos = {os.path.splitext(os.path.basename(t))[0].upper() for t in tools.group(1).split()} - {'RUNTESTS'}
    ran = {l.split()[0].upper() for l in body}
    missing = sorted(dos - ran - set(RUNTESTS_NOT_RUN))
    check(not missing, 'RUNTESTS.BAT does not run %s (nor does RUNTESTS_NOT_RUN say why)' % missing)
    check(not set(RUNTESTS_NOT_RUN) & ran, 'RUNTESTS_NOT_RUN lists tools it runs: %s' % sorted(set(RUNTESTS_NOT_RUN) & ran))
    vl = [l.split()[1].upper() for l in body if l.lower().startswith('vgalog ')]
    order = ''.join({'/M': 'M', '/D': 'D', '/U': 'U'}.get(a, '?') for a in vl)
    check(re.fullmatch(r'(MDU)+', order) is not None, 'VGALOG /M, /D, /U order in RUNTESTS.BAT: %s' % order)
    mclk = [i for i, l in enumerate(body) if l.split()[0].upper() == 'S3_MCLK']
    first_log = next(i for i, l in enumerate(body) if l.lower().startswith('vgalog /m'))
    check(all([w.upper() for w in body[i].split()[1:]] == ['>', 'S3_MCLK.LOG'] and i < first_log for i in mclk),
          'S3_MCLK in RUNTESTS.BAT not "S3_MCLK > S3_MCLK.LOG" before the first VGALOG /M: %s' % [body[i] for i in mclk])
    prof = [i for i, l in enumerate(body) if l.split()[0].upper() == 'PROFILER']
    check(len(prof) == 1 and re.fullmatch(r'PROFILER /N( %[1-9])+ > PROFILE\.TXT', body[prof[0]], re.I) is not None
          and prof[0] < first_log,
          'PROFILER in RUNTESTS.BAT not once as "PROFILER /N %%1 ... > PROFILE.TXT" before the first VGALOG /M: %s'
          % [body[i] for i in prof])
    gate = re.fullmatch(r'if errorlevel 2 goto (\w+)', body[1], re.I)
    check(body[0].upper() == 'NEXTNAME /R' and gate is not None,
          'RUNTESTS.BAT does not start with the gate "NEXTNAME /R", "IF ERRORLEVEL 2 GOTO ...": %s' % body[:2])
    assert gate is not None
    at = [l.lower() for l in body].index(':' + gate.group(1).lower())
    tail = next(l for l in body[at + 1:] if not l.lower().startswith('echo '))
    check(tail.lower() == 'goto end', 'RUNTESTS.BAT gate label :%s runs %r, not only messages' % (gate.group(1), tail))
    return '%d files zipped, %d tools run, %d VGALOG runs' % (len(zipped), len(dos & ran), order.count('M'))


def t_tool_summary(c: Ctx) -> str:
    """tool_summary (Machine.on_exit) on runs of VALIDATE and S3TESTS /G post: the runs as they are
    pass it, and each fault fails it (issue #331): a summary count one off (Passed, Failed, Warnings,
    Info, Skipped), a PASS line turned FAIL with the summary and the exit code left, the exit code
    1 with no FAIL, the summary gone after the result lines, and the environment check's error with
    exit code 0."""
    n = 0
    for tool in ('VALIDATE', 'S3TESTS'):
        Machine.on_exit = None                      # the faults are judged here, not at the run
        try:
            r = c.machine().run_com(c.tool(tool + '.COM'), '/S /G post')
        finally:
            Machine.on_exit = tool_summary
        tool_summary(r)
        out = r.stdout.decode('latin1')
        sm = TOOL_SUMMARY.search(out)
        check(sm is not None, '%s: no summary line' % tool)
        assert sm is not None
        line = sm.group(0).rstrip('\r')
        faults = []
        for i, field in enumerate(('Passed', 'Failed', 'Warnings', 'Info', 'Skipped')):
            v = int(sm.group(i + 1))
            faults.append(('%s + 1' % field, out.replace(line, line.replace('%s: %d' % (field, v), '%s: %d' % (field, v + 1))),
                           r.exit))
        pl = next(l for l in out.split('\r\n') if l.endswith('  PASS'))
        faults += [('a PASS line FAIL 0001', out.replace(pl, pl[:-4] + 'FAIL 0001', 1), r.exit),
                   ('exit 1 with no FAIL', out, ('exit', 1)),
                   ('no summary', out[:sm.start()], ('exit', 1)),
                   ('environment error, exit 0', out.split('\r\n')[0] + '\r\nEnvironment check: ERROR, INT 10h is '
                    'hooked by a program resident in DOS at 1234:0000.\r\n', ('exit', 0))]
        for what, text, ex in faults:
            f = ComResult()
            f.stdout, f.exit = bytearray(text.encode('latin1')), ex
            try:
                tool_summary(f)
            except AssertionError:
                n += 1
                continue
            raise AssertionError('%s /G post, %s: tool_summary did not fail it' % (tool, what))
    return '%d faults found on runs of VALIDATE and S3TESTS /G post' % n


def t_tool_locks(c: Ctx) -> str:
    """Issue #225: a viewer run with /V leaves the S3 locks as it found them. The /V register dump
    (common/vdebug.inc vregs) unlocks SR08, CR38 and CR39 for its reads; it puts them back with the
    index registers. Each viewer runs once on the card as POST leaves it (locked) and once with the
    keys open (SR08 = 06h, CR38 = 48h, CR39 = A5h); after it SR08 bits 3-0 (the key; bits 7-4 are
    not stored on the card, T40 bench run on the 764-P) and CR38, CR39 are as before the run. VALIDATE
    and S3TESTS (/G post, with /V) too: VALIDATE unlocks nothing, S3TESTS puts the locks back at its
    end (CONV-8, issue #253)."""
    runs = (('VBESHOW', '101 /S /V'), ('VGASHOW', '03 /S /V'), ('EGASHOW', '10 /S /V'), ('CGASHOW', '04 /S /V'),
            ('VALIDATE', '/S /V /G post'), ('S3TESTS', '/S /V /G post'))
    for tool, args in runs:
        for keys in ((None, None, None), (0x06, 0x48, 0xA5)):
            m = c.machine()
            if keys[0] is not None:
                m.r['seq'][8], m.r['crtc'][0x38], m.r['crtc'][0x39] = keys
            before = (m.r['seq'].get(8, 0) & 0x0F, m.r['crtc'].get(0x38, 0), m.r['crtc'].get(0x39, 0))
            r = m.run_com(c.tool(tool + '.COM'), args)
            check(r.exit == ('exit', 0), '%s %s ended with %s' % (tool, args, r.exit))
            after = (m.r['seq'].get(8, 0) & 0x0F, m.r['crtc'].get(0x38, 0), m.r['crtc'].get(0x39, 0))
            check(after == before, '%s %s: SR08 key, CR38, CR39 %02X %02X %02X after the run, %02X %02X %02X '
                  'before (issue #225)' % ((tool, args) + after + before))
    return '%d tools, locked and open: the S3 locks as found' % len(runs)


def t_tool_cr6f(c: Ctx) -> str:
    """Issue #267: on the STB Powergraph 64 (Trio64V+, CR2F 41h) a read of CR6F leaves CR38 = CR39 = 10h
    until the next POST, whatever is written to them (DEBUG probes T38E and T38F on the card). On the
    Trio64V+ model no tool reads CR6F: VGAREGS and the /V D:REG dump show it as "--". On the other models
    the dumps read it (VGAREGS, and VALIDATE, S3TESTS, VBESHOW with /V), and chipfind (NEXTNAME, DDCREAD)
    only on the Trio64V2, for the DX/GX split. The model counts the CR6F reads."""
    vp, v2 = Machine.chip == 'vplus', Machine.chip == 'v2'
    runs = (('NEXTNAME', '', v2), ('DDCREAD', '', v2), ('VGAREGS', 'T', True), ('S3TESTS', '/S /V /G post', True),
            ('VALIDATE', '/S /V /G post', True), ('VBESHOW', '101 /S /V', True))
    for tool, args, reads in runs:
        m = c.machine()
        m.r['cr6f_reads'] = 0                           # counted from here on: the tools' reads alone
        r = m.run_com(c.tool(tool + '.COM'), args, name=tool + '.COM')
        n = m.r.get('cr6f_reads', 0)
        want = reads and not vp
        check(r.exit is not None and r.exit[0] == 'exit' and (n > 0) == want,
              '%s %s: %d CR6F reads, expected %s (exit %s)' % (tool, args, n, 'some' if want else 'none', r.exit))
        if tool == 'VGAREGS':
            dump = bytes(r.files.get('VGAREGS.TXT', b'')).decode('latin1')
            rows = [l.split() for l in dump.splitlines() if l.startswith(('CR60:', 'CRE0:'))]
            check(len(rows) == 2 and all((row[16] == '--') == vp for row in rows),
                  'VGAREGS: CR6F and CREF %r, expected "--" only on the Trio64V+' % rows)
    return '%d tools: CR6F %s' % (len(runs), 'read by none (V+)' if vp else 'read by the dumps'
                                  + (' and chipfind' if v2 else ''))


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('tool.dacdump.run', t_dacdump, 'tools card cleanroom clean'),
    ('tool.wrsoak.run', t_wrsoak, 'tools card cleanroom clean'),
    ('tool.nextname.run', t_nextname, 'tools s3 card cleanroom clean'),
    ('tool.ddcread.run', t_ddcread, 'vbe s3 tools card cleanroom clean'),
    ('tool.s3_mclk.run', t_mclk, 's3 tools card cleanroom clean'),
    ('tool.s3alias.run', t_s3alias, 'vbe tools card cleanroom clean'),
    ('tool.profiler.run', t_profiler, 's3 tools card cleanroom clean'),
    ('tool.runtests_bat', t_runtests_bat, 'tools card cleanroom clean'),
    ('tool.common.summary', t_tool_summary, 'tools cleanroom clean'),
    ('tool.common.locks_kept', t_tool_locks, 'tools s3 emu cleanroom clean'),
    ('tool.common.no_cr6f_read', t_tool_cr6f, 'tools s3 emu cleanroom clean'),
]
