"""tests_tool_vgaregs.py - tool.vgaregs, tool.vgaregsw: VGAREGS and VGAREGSW.

The register snapshot tools, DOS and Win32.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  tool.vgaregs.snapshot
      VGAREGS.COM and VGAREGSW.EXE (the Win32 one on a 32-bit CPU with the same register
      model, vgaemu.run_pe32) write the same snapshot, keep indexes and locks, and
      VGAREGSW /W logs register changes with their time (cursor registers ignored)
  tool.vgaregs.pci_devices
      VGAREGS and VGAREGSW find PCI devices 8813h, 8905h-890Fh and 8900h (The PCI ID
      Repository) on the model whose registers they borrow, and not 8910h
  tool.vgaregs.append
      a second VGAREGS run keeps the first snapshot and appends one of the same layout
  tool.vgaregs.no_s3_device
      VGAREGS and VGAREGSW without a Trio64-family PCI device (#269): no SR or CR data
      register written (no S3 lock touched), SR00-04, CR00-18 and GR00-08 read as the
      model holds them, "--" for the rest, the same snapshot from both
  tool.vgaregs.streams
      VGAREGS /M on the Trio64V+ (#314): the Streams Processor registers of table A-6
      from the emulator's model (vgaemu attach_streams) through the new MMIO by INT 15h
      AH=87h, an MMSRC line and four MM81xx lines as the model holds them; mode 03h and
      the locks as found after; without /M, and on the other chips, no MM line; all
      registers FFFFFFFFh (nothing answers, #316): ", no answer" on MMSRC, no values
  tool.vgaregs.streams_as_found
      VGAREGS /N on the Trio64V+ (#313): the same MM81xx lines as /M, ", as found" on MMSRC,
      but no mode set and no CR53/CR58 write, as a display driver left the card; also with a
      virtual CR2F (a windowed DOS box) on the 8811h; MMIO off: a failed copy, no values;
      the other chips: no MM line
  tool.vgaregsw.engine
      VGAREGSW /E (#342): GP_STAT, SUBSYS_STAT, SR09 and the eleven BEE8h read-back registers
      as the model holds them, with SR09 = 80h (MMIO only) cleared for the reads and put back;
      a busy engine is not read back, a closed one (CR40 bit 0 = 0) not touched
  tool.vgaregsw.index_race
      VGAREGSW (#344): a driver that moves the SR, CR or GR index between the tool's index
      write and data read does not put another register's value in the snapshot or the watch
"""
from __future__ import annotations
import os
from typing import Any

from vgaemu import CHIPS, Machine, STREAMS_REGS
from testkit import Ctx, Skip, TestFn, check


def t_vgaregs(c: Ctx) -> str:
    """VGAREGS (DOS) and VGAREGSW (Win32, run on the same register model) write the same snapshot of SR, CR,
    GR and PCI, leave indexes and locks as found, and VGAREGSW /W logs register changes."""
    com, exe = c.tool('VGAREGS.COM'), c.tool('VGAREGSW.EXE')
    m = c.machine()
    m.int10(0x4F02, bx=0x0101)
    # SR8 by its key bits 3-0 only: bits 7-4 are reserved and read 0 on the Trio64 model
    # (T64-REG-1, #455), so a read-modify-write of SR8 clears them there; the lock is the key
    key8 = lambda mm: mm.r['seq'].get(8, 0) & 0x0F
    before = (m.r['si'], m.r['gi'], m.r['ci'], m.r['crtc'].get(0x38), m.r['crtc'].get(0x39), key8(m))
    r = m.run_com(com, 'test label')
    check(r.exit == ('exit', 0), 'VGAREGS ended with %s' % (r.exit,))
    dos = r.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    r32 = m.run_pe32(exe, 'VGAREGSW.EXE test label')
    check(r32.exit == ('exit', 0), 'VGAREGSW ended with %s' % (r32.exit,))
    win = r32.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    check('VGAREGS.TXT' in r.synced and 'VGAREGS.TXT' in r32.synced, 'VGAREGS.TXT closed without a commit: '
          'DOS (AH=68h or AH=0Dh) %s, Win32 (FlushFileBuffers) %s' % ('VGAREGS.TXT' in r.synced, 'VGAREGS.TXT' in r32.synced))
    after = (m.r['si'], m.r['gi'], m.r['ci'], m.r['crtc'].get(0x38), m.r['crtc'].get(0x39), key8(m))
    check(before == after, 'indexes or locks changed: %s -> %s' % (before, after))
    check(dos[0].startswith('VGAREGS ') and dos[0].endswith('[test label] DOS') and win[0].endswith('[test label] Win32'),
          'header lines: %r %r' % (dos[0], win[0]))
    def rows(ls: list[str]) -> list[str]:                       # SR17 (the clock synthesizer test counter) runs: not compared
        out = [l for l in ls if l[:2] in ('SR', 'CR', 'GR') or l.startswith('PCI00:')]
        return [l[:6 + 3 * 7] + 'xx' + l[6 + 3 * 7 + 2:] if l.startswith('SR10:') else l for l in out]
    check(rows(dos) == rows(win) and len(rows(dos)) == 2 + 16 + 1 + 1, 'DOS and Win32 snapshots differ:\n%s\n%s'
          % ('\n'.join(rows(dos)), '\n'.join(rows(win))))
    sr, cr = dict(m.r['seq']), dict(m.r['crtc'])   # the values the model holds (the BIOS set them)
    want = ['SR10: %02X %02X' % (sr.get(0x10, 0), sr.get(0x11, 0)),
            'CR50: ' + ' '.join('%02X' % cr.get(0x50 + i, 0) for i in range(11))]
    check(all(w in '\n'.join(dos) for w in want), 'snapshot values (SR10/11, CR50-5A in 101h) not as the '
          'registers hold them: %s' % want)
    for snap in (dos, win):                     # CRC5, CRCA, CRCB: CR45, CR4A, CR4B on a Trio64 (#74)
        crc0 = [l for l in snap if l.startswith('CRC0:')][0].split()[1:]
        check([crc0[i] for i in (5, 10, 11)] == ['--'] * 3, 'CRC5, CRCA, CRCB read: %s' % crc0)

    def hook(ms: int) -> None:
        if ms == 300:
            m.r['seq'][0x10], m.r['seq'][0x11] = 0x41, 0x28
        if ms == 500:
            m.r['crtc'][0x54], m.r['crtc'][0x47] = 0x10, 0x05
    rw = m.run_pe32(exe, '"C:\\TOOLS\\VGAREGSW.EXE" /W 1 watch', sleep_hook=hook)
    text = rw.files['VGAREGS.TXT'].decode('latin1')
    ch = text[text.index('WATCH'):text.index('END OF WATCH')].split('\r\n')[1:-1]
    exp = ['+300 SR10 %02X->41' % sr.get(0x10, 0), '+300 SR11 %02X->28' % sr.get(0x11, 0),
           '+500 CR54 %02X->10' % cr.get(0x54, 0)]
    if Machine.chip in ('trio64', 'trio32'):    # CR80-CRFF mirror CR00-CR7F there: CRD4 is CR54; CRC7 (CR47,
        exp += ['+500 CRD4 %02X->10' % cr.get(0x54, 0)]  # the cursor) is ignored like CR47 (#74)
    exp = [e for e in exp if e[10:12] != e[14:16]]  # a register that already held the value: no line
    check(ch == exp, 'watch lines: %s, expected %s' % (ch, exp))
    rh = m.run_pe32(exe, 'VGAREGSW /?')
    check(b'/W n' in rh.stdout, 'VGAREGSW /? shows no parameter list')
    open(os.path.join(c.logs, 'VGAREGS.TXT'), 'wb').write(r.files['VGAREGS.TXT'] + r32.files['VGAREGS.TXT'] + rw.files['VGAREGS.TXT'])
    return 'DOS and Win32 snapshots equal, watch logs 3 changes'


# The PCI devices the snapshot tools find besides the CHIPS ones, by the model whose registers they borrow:
# 8813h (Trio32/64 vers 3), 8905h-890Fh (the Trio64V+ family, both ends) and 8900h (the 86C755 Trio64V2/DX),
# all from The PCI ID Repository; 8910h is past the range and must not be found.
VGAREGS_PCI = {'trio64': (0x8813,), 'trio32': (0x8813,), 'vplus': (0x8905, 0x890F, 0x8910), 'v2': (0x8900,)}


def t_vgaregs_pci(c: Ctx) -> str:
    """VGAREGS (chipfind) and VGAREGSW (its own scan of ports CF8h/CFCh) find the PCI devices of
    VGAREGS_PCI that suit the modelled chip: the PCI00 line of both snapshots starts with the device and
    vendor; 8910h gives n/a in both. SKIP on a model without such devices (the Trio64UV+)."""
    devs = VGAREGS_PCI.get(Machine.chip)
    if not devs:
        raise Skip('no extra PCI device for the %s model' % CHIPS[Machine.chip]['name'])
    com, exe = c.tool('VGAREGS.COM'), c.tool('VGAREGSW.EXE')
    chip = CHIPS[Machine.chip]
    old = chip['dev']
    try:
        for dev in devs:
            chip['dev'] = dev
            m = c.machine()
            r, r32 = m.run_com(com, 'pci'), m.run_pe32(exe, 'VGAREGSW.EXE pci')
            check(r.exit == ('exit', 0) and r32.exit == ('exit', 0), '%04Xh: exits %s %s' % (dev, r.exit, r32.exit))
            want = 'PCI00: n/a' if dev == 0x8910 else 'PCI00: %04X5333 ' % dev
            for tool, res in (('VGAREGS', r), ('VGAREGSW', r32)):
                pci = [l for l in res.files['VGAREGS.TXT'].decode('latin1').split('\r\n') if l.startswith('PCI00:')]
                check(len(pci) == 1 and pci[0].startswith(want), '%04Xh: %s %s, expected %r' % (dev, tool, pci, want))
    finally:
        chip['dev'] = old
    return ', '.join('%04Xh' % d for d in devs)


def t_vgaregs_append(c: Ctx) -> str:
    """VGAREGS appends (issue #331: only a first snapshot into a new file was run): a second run with
    VGAREGS.TXT already there keeps the first snapshot byte for byte and adds one of the same number
    of lines, with its own label; the file is committed again."""
    com = c.tool('VGAREGS.COM')
    r1 = c.machine().run_com(com, 'first snapshot')
    first = r1.files.get('VGAREGS.TXT')
    check(r1.exit == ('exit', 0) and first, 'VGAREGS first run: exit %s, no VGAREGS.TXT' % (r1.exit,))
    assert first is not None
    m = c.machine()
    m.int10(0x0012)                                     # another mode: the second snapshot differs
    r2 = m.run_com(com, 'second snapshot', files={'VGAREGS.TXT': bytes(first)})
    c.save('VGAREGS-APPEND', r2)
    both = r2.files.get('VGAREGS.TXT')
    check(r2.exit == ('exit', 0) and both is not None and both[:len(first)] == first,
          'VGAREGS second run: exit %s, the first snapshot %s' % (r2.exit, 'kept' if both and both[:len(first)] == first
                                                                 else 'changed or gone'))
    assert both is not None
    added = bytes(both[len(first):])
    check(b'second snapshot' in added and b'first snapshot' not in added
          and added.count(b'\r\n') == bytes(first).count(b'\r\n') and added != bytes(first),
          'VGAREGS second snapshot: %d lines (the first has %d), label %s'
          % (added.count(b'\r\n'), bytes(first).count(b'\r\n'), b'second snapshot' in added))
    check('VGAREGS.TXT' in r2.synced, 'VGAREGS.TXT closed without a commit after the append')
    return '%d + %d bytes' % (len(first), len(added))


def t_vgaregs_plain(c: Ctx) -> str:
    """Issue #269: on a card without a Trio64-family chip VGAREGS (chipfind) and VGAREGSW (its PCI scan)
    write no lock register, since SR08, CR38 and CR39 may mean something else on another chip, and read
    the standard VGA registers only: SR00-SR04, CR00-CR18, GR00-GR08; the rest show as "--". The
    model's device ID is set to 8910h, which neither tool takes for the family (t_vgaregs_pci)."""
    com, exe = c.tool('VGAREGS.COM'), c.tool('VGAREGSW.EXE')
    chip = CHIPS[Machine.chip]
    old = chip['dev']
    try:
        chip['dev'] = 0x8910
        m = c.machine()
        sr, cr, gr = dict(m.r['seq']), dict(m.r['crtc']), dict(m.r['gc'])
        before = (m.r['si'], m.r['gi'], m.r['ci'])
        m.wlog = []
        r, r32 = m.run_com(com, 'plain'), m.run_pe32(exe, 'VGAREGSW.EXE plain')
        check(r.exit == ('exit', 0) and r32.exit == ('exit', 0), 'exits %s %s' % (r.exit, r32.exit))
        check(m.wlog == [], 'SR or CR data registers written: %s' % ['%s%02X=%02X' % w[:3] for w in m.wlog])
        check((m.r['si'], m.r['gi'], m.r['ci']) == before, 'indexes changed: %s -> %s'
              % (before, (m.r['si'], m.r['gi'], m.r['ci'])))
    finally:
        chip['dev'] = old
    want = {'SR00:': [sr.get(i, 0) for i in range(5)] + [None] * 11, 'SR10:': [None] * 16,
            'GR00:': [gr.get(i, 0) for i in range(9)]}
    for row in range(16):
        want['CR%X0:' % row] = [cr.get(16 * row + i, 0) if 16 * row + i <= 0x18 else None for i in range(16)]
    want_rows = sorted(k + ' ' + ' '.join('--' if v is None else '%02X' % v for v in vals) for k, vals in want.items())
    for tool, res in (('VGAREGS', r), ('VGAREGSW', r32)):
        lines = res.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
        got = sorted(l for l in lines if l[:2] in ('SR', 'CR', 'GR'))
        check(got == want_rows, '%s snapshot:\n%s\nexpected:\n%s' % (tool, '\n'.join(got), '\n'.join(want_rows)))
        check('PCI00: n/a' in lines, '%s: PCI line %s' % (tool, [l for l in lines if l.startswith('PCI')]))
    return 'no lock written, SR00-04 CR00-18 GR00-08 read, the rest "--", DOS and Win32 equal'


def t_vgaregs_streams(c: Ctx) -> str:
    """VGAREGS /M reads the Trio64V+ Streams Processor registers of table A-6 (issue #314) through the
    new MMIO (V+ 15.3.2, table 15-2: BAR0 + 01000000h + offset) by INT 15h AH=87h copies (vgaemu
    _streams_move), in VESA mode 101h, and prints an MMSRC line with the address, then four lines
    MM8180/MM81A0/MM81C0/MM81E0 of eight dwords after PCI00, "--------" for the dwords between the
    registers, which are not read. The expected values are those the model holds (a pattern unlike any
    register's reset value). After it: mode 03h, CR53 bits 4-3 and CR58 bit 4 = 0 (mode 03h's own
    values), the locks and the indexes as found. Without /M, or on a chip without the Streams
    Processor, no MMSRC or MM81xx line and no copy. When nothing answers at the new MMIO (every
    register reads FFFFFFFFh, issue #316): the MMSRC line ends in ', no answer (MM81EC FFFFFFFFh)' and
    every MM81xx dword prints '--------'. After the MM81E0 line an MMFF00 line (the LPB mode register,
    #424), the model's lpb, '--------' with no answer."""
    com = c.tool('VGAREGS.COM')
    m = c.machine()
    vplus = Machine.chip == 'vplus'
    want = {o: 0x1000_0000 * (o >> 2 & 7) + 0x0101_0101 * (o >> 2 & 0x1F) + o for o in range(0x8180, 0x8200, 4)}
    if vplus:
        m.attach_streams(want)
        m.lpb = 0x1234_5679
    plain = m.run_com(com, 'no streams')
    check(plain.exit == ('exit', 0) and b'\r\nMM' not in plain.files['VGAREGS.TXT'] and b'MM8180' not in bytes(plain.stdout),
          'VGAREGS without /M: exit %s, MM lines or the reading line' % (plain.exit,))
    before = (m.r['si'], m.r['gi'], m.r['ci'], m.r['crtc'].get(0x38), m.r['crtc'].get(0x39))
    r = m.run_com(com, '/M streams')
    check(r.exit == ('exit', 0), 'VGAREGS /M ended with %s' % (r.exit,))
    lines = r.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    open(os.path.join(c.logs, 'VGAREGS-STREAMS.TXT'), 'wb').write(r.files['VGAREGS.TXT'])
    after = (m.r['si'], m.r['gi'], m.r['ci'], m.r['crtc'].get(0x38), m.r['crtc'].get(0x39))
    check(before == after, 'indexes or locks changed: %s -> %s' % (before, after))
    check(lines[0].endswith('[streams] DOS'), 'label with /M: %r' % lines[0])
    mm = [l for l in lines if l.startswith('MM')]
    if not vplus:
        check(not mm, 'MM lines on the %s: %s' % (Machine.chip, mm[:1]))
        return 'no MM line on the %s' % CHIPS[Machine.chip]['name']
    def cell(o: int) -> str:
        return '%08X' % want[o] if o in STREAMS_REGS else '--------'
    exp = ['MM81%02X: ' % (0x80 + 0x20 * k) + ' '.join(cell(0x8180 + 0x20 * k + 4 * i) for i in range(8))
           for k in range(4)]
    pci = next(i for i, l in enumerate(lines) if l.startswith('PCI00:'))
    src = 'MMSRC: new MMIO %08X by INT 15h AH=87h' % ((int(lines[pci].split()[5], 16) & 0xFFFFFFF0) + 0x01008180)
    exp.append('MMFF00: 12345679')
    check(lines[pci + 1] == src and lines[pci + 2:pci + 7] == exp and lines[pci + 7] == '',
          'MMSRC, MM81xx and MMFF00 lines after PCI00:\n%s\nexpected\n%s' % ('\n'.join(lines[pci + 1:pci + 8]),
                                                                              '\n'.join([src] + exp)))
    check(m.streams == want, 'VGAREGS or its mode set wrote a Streams Processor register (#372)')
    check(m.streams_undef == 0, 'VGAREGS read %d times between the registers of table A-6' % m.streams_undef)
    check(b'reading MM8180-MM81FC' in bytes(r.stdout), 'VGAREGS /M printed no "reading MM8180-MM81FC" line')
    check(m.r['crtc'].get(0x53, 0) & 0x18 == 0 and m.r['crtc'].get(0x58, 0) & 0x10 == 0 and m.mem(0x449, 1) == b'\x03',
          'after /M: CR53 %02Xh, CR58 %02Xh (MMIO or linear addressing left on), mode %s' % (
              m.r['crtc'].get(0x53, 0), m.r['crtc'].get(0x58, 0), m.mem(0x449, 1).hex()))
    # nothing answers at the new MMIO (#316): every copy works, every register reads FFFFFFFFh
    m = c.machine()
    m.attach_streams(want)
    m.streams_mute = True
    r = m.run_com(com, '/M')
    lines = r.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    pci = next(i for i, l in enumerate(lines) if l.startswith('PCI00:'))
    exp = [src + ', no answer (MM81EC FFFFFFFFh)'] + ['MM81%02X: ' % (0x80 + 0x20 * k) + ' '.join(['--------'] * 8)
                                                   for k in range(4)] + ['MMFF00: --------']
    check(r.exit == ('exit', 0) and lines[pci + 1:pci + 7] == exp,
          'VGAREGS /M with no answer: exit %s, lines after PCI00:\n%s\nexpected\n%s' % (
              r.exit, '\n'.join(lines[pci + 1:pci + 7]), '\n'.join(exp)))
    return 'MMSRC, 4 MM81xx lines and MMFF00 as the model holds them, mode 03h after; no answer: no values'


def t_vgaregs_streams_as_found(c: Ctx) -> str:
    """VGAREGS /N (issue #313) reads the Streams Processor registers as a display driver left them,
    from a windowed DOS box on the Windows desktop: the copies of /M (INT 15h AH=87h, new MMIO) with no
    mode set and no write of CR53 or CR58. The card is set up as the Windows 98 driver leaves the STB
    Powergraph 64 (VGAREGSW, 11 December 2026): mode 101h, CR53 = 08h (new MMIO), CR58 = 11h. Expected:
    the model's values, an MMSRC line ending in ', as found', the BIOS mode, CR53 and CR58 unchanged, no
    CR53 or CR58 write, and the model's MMFF00 (the LPB on, 00000001h) on the MMFF00 line. In a windowed DOS box Windows may show virtual registers; with CR2F reading
    A8h (bit 6 clear: chipfind does not classify the 8811h) /N still reads. With the new MMIO off
    (CR53 = 00h) the copy fails: ', as found, error xx' and no values. On the chips without the
    Streams Processor no MM line."""
    com = c.tool('VGAREGS.COM')
    m = c.machine()
    vplus = Machine.chip == 'vplus'
    want = {o: 0x2000_0000 + 0x0001_0001 * (o >> 2 & 0x1F) + o for o in range(0x8180, 0x8200, 4)}
    if vplus:
        m.attach_streams(want)
        m.lpb = 0x0000_0001                     # the LPB on, as a driver with a video overlay may have it
    m.int10(0x4F02, bx=0x0101)
    m.r['crtc'][0x53], m.r['crtc'][0x58] = 0x08, 0x11

    def run(label: str) -> list[str]:
        mode = m.mem(0x449, 1)
        m.wlog = []
        r = m.run_com(com, '/N ' + label)
        check(r.exit == ('exit', 0), 'VGAREGS /N %s ended with %s' % (label, r.exit))
        bad = [w[:3] for w in m.wlog if w[0] == 'CR' and w[1] & 0x7F in (0x53, 0x58)]
        check(not bad, 'VGAREGS /N %s wrote CR53 or CR58: %s' % (label, bad))
        check(m.mem(0x449, 1) == mode and m.r['crtc'][0x53] == 0x08 and m.r['crtc'][0x58] == 0x11,
              'VGAREGS /N %s: mode %s (was %s), CR53 %02Xh, CR58 %02Xh' % (
                  label, m.mem(0x449, 1).hex(), mode.hex(), m.r['crtc'][0x53], m.r['crtc'][0x58]))
        m.wlog = None
        return r.files.pop('VGAREGS.TXT').decode('latin1').split('\r\n')
    lines = run('driver')
    mm = [l for l in lines if l.startswith('MM')]
    if not vplus:
        check(not mm, 'MM lines on the %s: %s' % (Machine.chip, mm[:1]))
        return 'no MM line on the %s' % CHIPS[Machine.chip]['name']
    exp = ['MM81%02X: ' % (0x80 + 0x20 * k) + ' '.join('%08X' % want[o] if o in STREAMS_REGS else '--------'
           for o in range(0x8180 + 0x20 * k, 0x81A0 + 0x20 * k, 4)) for k in range(4)] + ['MMFF00: 00000001']
    src = 'MMSRC: new MMIO %08X by INT 15h AH=87h, as found' % ((m._pci_read(0x10) & 0xFFFFFFF0) + 0x01008180)
    pci = next(i for i, l in enumerate(lines) if l.startswith('PCI00:'))
    check(lines[pci + 1:pci + 7] == [src] + exp, 'VGAREGS /N lines after PCI00:\n%s\nexpected\n%s' % (
        '\n'.join(lines[pci + 1:pci + 7]), '\n'.join([src] + exp)))
    check(m.streams == want, 'VGAREGS /N wrote a Streams Processor register')
    old = Machine.cr2f
    try:
        Machine.cr2f = 0xA8                     # a virtual CRTC register of a windowed DOS box
        lines = run('virtual')
    finally:
        Machine.cr2f = old
    check('PCI00: n/a' in lines and lines[lines.index('PCI00: n/a') + 1:][:6] == [src] + exp,
          'VGAREGS /N with CR2F A8h: %s' % lines[-8:])
    m.r['crtc'][0x53] = 0x00                    # the new MMIO off: INT 15h AH=87h finds nothing
    mode = m.mem(0x449, 1)
    m.wlog = []
    r = m.run_com(com, '/N off')
    check(r.exit == ('exit', 0) and m.mem(0x449, 1) == mode and m.r['crtc'][0x53] == 0x00
          and not [w for w in m.wlog if w[0] == 'CR' and w[1] & 0x7F in (0x53, 0x58)],
          'VGAREGS /N with MMIO off: exit %s, mode or CR53/CR58 touched' % (r.exit,))
    m.wlog = None
    lines = r.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    pci = next(i for i, l in enumerate(lines) if l.startswith('PCI00:'))
    check(lines[pci + 1].startswith(src + ', error ') and lines[pci + 2:pci + 7] == [
          'MM81%02X: ' % (0x80 + 0x20 * k) + ' '.join(['--------'] * 8) for k in range(4)] + ['MMFF00: --------'],
          'VGAREGS /N with MMIO off:\n%s' % '\n'.join(lines[pci + 1:pci + 7]))
    return 'MM81xx as found, no mode set, no CR53/CR58 write; virtual CR2F read too; MMIO off: error'


def t_vgaregsw_engine(c: Ctx) -> str:
    """VGAREGSW /E (issue #342): an ENGINE line with GP_STAT, SUBSYS_STAT and SR09 as found, and a BEE8RD
    line with the eleven READ_SEL reads of BEE8h (index 0-4, A, E, 9AE8h, 42E8h, 46E8h, D; T32/64 and V+
    READ_SEL), as the Windows 98 driver leaves the card: CR40 bit 0 = 1, the new MMIO on (CR53 = 08h)
    and SR09 = 80h (MMIO only on the V+ family, so the reads need SR09 bit 7 cleared; vgaemu
    _mmio_only). The expected values are the ones the model holds. SR09, CR40, the locks and the
    indexes are as found afterwards. A busy engine: GP_STAT, no BEE8h read; CR40 bit 0 = 0: "closed",
    no engine port touched. Without /E no ENGINE line."""
    exe = c.tool('VGAREGSW.EXE')
    m = c.machine()
    m.int10(0x4F02, bx=0x0101)
    vals = {0: 0x05A, 1: 0x000, 2: 0x000, 3: 0x257, 4: 0x31F, 0xA: 0x000, 0xE: 0x003, 0xD: 0x011}
    m.engine.bee8.update(vals)
    m.r['crtc'][0x40] = m.r['crtc'].get(0x40, 0) | 1
    m.r['crtc'][0x53], m.r['seq'][9] = 0x08, 0x80
    key8 = lambda mm: mm.r['seq'].get(8, 0) & 0x0F
    state = lambda mm: (mm.r['si'], mm.r['gi'], mm.r['ci'], mm.r['crtc'].get(0x38), mm.r['crtc'].get(0x39),
                        key8(mm), mm.r['seq'].get(9), mm.r['crtc'].get(0x40))
    before = state(m)

    def eng(r: Any) -> list[str]:
        check(r.exit == ('exit', 0), 'VGAREGSW ended with %s' % (r.exit,))
        return [l for l in r.files['VGAREGS.TXT'].decode('latin1').split('\r\n') if l.startswith(('ENGINE:', 'BEE8RD:'))]
    got = eng(m.run_pe32(exe, 'VGAREGSW.EXE /E idle'))
    check(state(m) == before, 'indexes, locks, SR09 or CR40 changed: %s -> %s' % (before, state(m)))
    rd = ' '.join('%s=%04X' % (n, v) for n, v in zip(('0', '1', '2', '3', '4', 'A', 'E', '9AE8', '42E8', '46E8', 'D'),
                  [i << 12 | vals[i] for i in (0, 1, 2, 3, 4, 0xA, 0xE)] + [m.engine.last_cmd & 0x1FFF, 0, 0, 0xD000 | vals[0xD]]))
    want = ['ENGINE: GP_STAT=0400 SUBSYS_STAT=0470 SR09=80', 'BEE8RD: ' + rd]
    check(got == want, 'idle engine: %s, expected %s' % (got, want))
    m.engine.stuck = True
    got = eng(m.run_pe32(exe, 'VGAREGSW.EXE /e busy'))
    want = ['ENGINE: GP_STAT=FAFF SUBSYS_STAT=0470 SR09=80',
            'BEE8RD: not read, the engine busy (GP_STAT=FAFF after 1000 reads)']
    check(got == want, 'busy engine: %s, expected %s' % (got, want))
    check(m.engine.bee8.get(0xF) is None or m.engine.bee8[0xF] == 0xB, 'busy engine: READ_SEL written')
    m.engine.stuck = False
    m.r['crtc'][0x40] &= 0xFE
    m.engine.bee8.pop(0xF, None)
    got = eng(m.run_pe32(exe, 'VGAREGSW.EXE /W 1 /E closed'))
    want = ['ENGINE: closed (CR40 bit 0 = 0), not read'] * 2
    check(got == want, 'closed engine (/W 1 /E, two snapshots): %s, expected %s' % (got, want))
    check(0xF not in m.engine.bee8, 'closed engine: READ_SEL written')
    check(eng(m.run_pe32(exe, 'VGAREGSW.EXE plain')) == [], 'without /E: an ENGINE line')
    return 'idle: 11 BEE8h reads; busy: GP_STAT only; closed: not read'


def t_vgaregsw_index_race(c: Ctx) -> str:
    """Issue #344: on the Windows desktop the display driver uses the index ports too. A driver that
    moves the index between VGAREGSW's index write and its data read (here once each for SR0D, CR54,
    CRD4 and GR05, to another register with another value) must not put that register's value into the
    snapshot: the tool reads the index back and reads again. The snapshot holds the model's values,
    and a /W watch over the same moves logs no change."""
    exe = c.tool('VGAREGSW.EXE')
    m = c.machine()
    m.int10(0x4F02, bx=0x0101)
    r = m.r
    r['seq'][0x0D], r['crtc'][0x54], r['gc'][5] = 0x00, 0x5C, 0x40
    moves = {0x3C5: ('si', 0x0D, 0x01), 0x3CF: ('gi', 0x05, 0x06)}
    crtc_moves = [0x54, 0xD4]
    pending: list[tuple[int, str, int, int]] = []
    plain_in = m._in

    def arm() -> None:
        pending[:] = [(p, k, i, j) for p, (k, i, j) in moves.items()] + [(0x3D5, 'ci', i, 0x30) for i in crtc_moves]

    def racing_in(uc: Any, port: int, size: int, ud: Any) -> int:
        for n, (p, key, idx, other) in enumerate(pending):
            if port == p and r[key] == idx:
                r[key] = other                  # the driver's index write, between the tool's two accesses
                del pending[n]
                break
        return plain_in(uc, port, size, ud)
    m._in = racing_in                           # type: ignore[method-assign]
    want = {'SR00:': ('seq', 0x00), 'CR50:': ('crtc', 0x50), 'CRD0:': ('crtc', 0x50 if Machine.chip in ('trio64', 'trio32') else 0xD0),
            'GR00:': ('gc', 0x00)}
    arm()
    res = m.run_pe32(exe, 'VGAREGSW.EXE race')
    check(res.exit == ('exit', 0), 'VGAREGSW ended with %s' % (res.exit,))
    check(not pending, 'the driver moves were not all made: %s' % pending)
    lines = res.files['VGAREGS.TXT'].decode('latin1').split('\r\n')
    for row, (bank, base) in want.items():
        got = [l for l in lines if l.startswith(row)][0].split()[1:]
        exp = ['%02X' % r[bank].get(base + i, 0) for i in range(len(got))]
        bad = [(i, g, e) for i, (g, e) in enumerate(zip(got, exp)) if g != e and g != '--']
        check(not bad, '%s (index, read, model) differ: %s' % (row, bad))

    def hook(ms: int) -> None:
        if ms == 300:
            arm()
    res = m.run_pe32(exe, 'VGAREGSW.EXE /W 1 race', sleep_hook=hook)
    text = res.files['VGAREGS.TXT'].decode('latin1')
    ch = text[text.index('WATCH'):text.index('END OF WATCH')].split('\r\n')[1:-1]
    check(not pending and ch == [], 'watch over the moves: %s (moves left %s)' % (ch, pending))
    return 'SR0D, CR54, CRD4, GR05 read again after the index moved; watch logs no change'


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('tool.vgaregs.snapshot', t_vgaregs, 'tools s3 card cleanroom clean'),
    ('tool.vgaregs.pci_devices', t_vgaregs_pci, 'tools s3 cleanroom clean'),
    ('tool.vgaregs.append', t_vgaregs_append, 'tools card cleanroom clean'),
    ('tool.vgaregs.no_s3_device', t_vgaregs_plain, 'tools cleanroom clean'),
    ('tool.vgaregs.streams', t_vgaregs_streams, 'tools s3 card cleanroom clean'),
    ('tool.vgaregs.streams_as_found', t_vgaregs_streams_as_found, 'tools s3 card cleanroom clean'),
    ('tool.vgaregsw.engine', t_vgaregsw_engine, 'tools s3 cleanroom clean'),
    ('tool.vgaregsw.index_race', t_vgaregsw_index_race, 'tools s3 cleanroom clean'),
]
