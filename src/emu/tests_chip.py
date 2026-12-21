"""tests_chip.py - chip: the chip data book rules the ROM keeps.

Rules of one chip of the family that the ROM must keep (writes, power-on states, the
Streams Processor), judged in the emulator.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  chip.v2_write_rules
      (emulator only, Trio64V2 model) the datasheet rules about writes (docs/chip-rules.md):
      CR26 = 00h after CR39 = A5h on every mode set, with CR23 = 00h at that moment although
      CR23 was 5Ah before the mode set (V2-REG-5, p19), CR40 bit 0 and CR66 bit 0 changed
      only with the screen off or in vertical retrace (V2-REG-6); modes 03h, 12h, 13h, 101h,
      111h, 112h
  chip.v2_subsystem_id
      (emulator only, Trio64V2 model) V2-PCI-1: CR37 bit 2 powers up 1, so a PCI read of
      2Ch before the BIOS clears it returns the ROM bytes C000:0040-0043, not CR81-CR84;
      after POST (the BIOS copied C0040-C0043 to CR81-CR84 and cleared the bit) 2Ch is
      CR81-CR84
  chip.engine_init
      (emulator only, Trio64V+/UV+/V2 models) a BIOS that uses the graphics engine writes
      BEE8h index D and E before its first command (ENG-1); skipped when it uses none
  chip.engine_two_step
      (emulator only, Trio64V+/UV+/V2 models) POST issues a graphics engine command after its
      last engine reset and its last BEE8h index D or E write, and reads GP_STAT after it (spec A
      POST-63, chip-rules ENG-6; fails when POST issues no command at all; issue #502, from the
      cleanroom export 9e824e4); passes since #503 (post_engine's draw-off fill)
  chip.engine_queued_wait
      (emulator only) the engine waits end on 9AE8h bits 10-9 = 10b, not on bit 9 alone (spec A
      POST-64, chip-rules ENG-5; issue #499): with the first GP_STAT read after each command
      reading 0000h (written, not started), POST, AH=00h 03h, 4F02h 101h and 102h (the engine
      clear) and AX=0601h in 117h (the engine scroll) read GP_STAT idle after every command
      before the next engine write, CR40 bit 0 = 0 or the return
  chip.streams_kept
      (emulator only, Trio64V+/V2/UV+ models) the Streams Processor registers (#314, #364,
      #372): POST writes MM81EC = 00003000h by one 32-bit write through the A8000h window
      with CR40 bit 0 = 1, and none of the others (POST-49, POST-61); AH=00h 03h, 12h, 13h and
      4F02h 101h, 8111h, 8114h write and read none of them (a driver's MM81EC stays; MODE-153,
      MODE-162, decision VP-FIFO-5), CR53 = 00h after each;
      on the Trio64 model the image never opens the window
"""
from __future__ import annotations
import struct

from unicorn.x86_const import UC_X86_REG_AX, UC_X86_REG_DI, UC_X86_REG_ECX
from vgaemu import CHIPS, Machine
from testkit import Ctx, Skip, TestFn, check, word


def vesa_fit(m: Machine, mode: int) -> tuple[bool, int | None, str]:
    """Why a VESA mode does or does not fit: 'WxHxBPP needs N KB (bytes per line x lines[ x 4 planes]),
    the BIOS reports M KB' from 4F01h and 4F00h's TotalMemory; uses 3000:0000-05FF. Also returns whether it
    fits and 4F01h's attributes (None when 4F01h does not know the mode)."""
    m.mu.mem_write(0x30000, b'VBE2' + bytes(508))
    m.int10(0x4F00, es=0x3000, di=0)
    mem = word(m, 0x30012) * 0x10000
    r = m.int10(0x4F01, cx=mode, es=0x3000, di=0x400)
    if r['ax'] != 0x004F:
        return False, None, '4F01h does not know %03Xh (AX=%04Xh)' % (mode, r['ax'])
    mi = m.mem(0x30400, 0x20)
    planes = 4 if mi[0x1B] == 3 else 1
    bpl, x, y, bpp = word(m, 0x30410), word(m, 0x30412), word(m, 0x30414), mi[0x19]
    need = bpl * y * planes
    return need <= mem, mi[0], '%03Xh, %dx%dx%d, needs %d KB (%d bytes x %d lines%s), the BIOS reports %d KB' % (
        mode, x, y, bpp, -(-need // 1024), bpl, y, ' x 4 planes' if planes == 4 else '', mem // 1024)


def refusal(m: Machine, mode: int, ax: int) -> str:
    """One line saying why 4F02h refused a VESA mode, for the test output: the return code, then the
    memory arithmetic (vesa_fit), then whether 4F01h marks the mode as not supported."""
    fit, attr, why = vesa_fit(m, mode)
    if attr is None:
        return '4F02h refused %03Xh with AX=%04Xh: %s' % (mode, ax, why)
    cause = 'too large for the memory' if not fit else 'not for lack of memory'
    mark = '4F01h marks it not supported' if not attr & 1 else '4F01h marks it supported'
    return '4F02h refused %s with AX=%04Xh: %s; %s (attributes %02Xh)' % (why, ax, cause, mark, attr)


def t_v2_writes(c: Ctx) -> str:
    """Trio64V2 datasheet rules about writes, which only the model can see (docs/chip-rules.md):
    V2-REG-5: the BIOS writes 00h to CR26 on each mode set, with A5h in CR39 first ('Synchronization 2',
    section 4.2), and CR23 must be 00h when CR26 is written: CR23 is set to 5Ah before each mode set (a
    driver may leave it set after vertical interpolation, section 3.2.2), so the BIOS has to clear it
    first; V2-REG-6: CR40 bit 0 and CR66 bit 0 change only with the screen off (SR01 bit 5) or in
    vertical retrace (section 4.1). Checked for VGA modes 03h, 12h, 13h and the VESA modes 101h, 111h
    and 112h; a VESA mode 4F02h refuses (112h with 1 MB: it needs 1.2 MB) is skipped and named. Only on
    the Trio64V2 model (--chip 775)."""
    if Machine.chip != 'v2':
        raise Skip('Trio64V2 rules (--chip 775)')
    m = c.machine()
    errs = []
    sets = [('03h', lambda: m.int10(0x03)), ('12h', lambda: m.int10(0x12)), ('13h', lambda: m.int10(0x13)),
            ('101h', lambda: m.int10(0x4F02, bx=0x101)), ('111h', lambda: m.int10(0x4F02, bx=0x111)),
            ('112h', lambda: m.int10(0x4F02, bx=0x112))]
    skipped = []
    for name, fn in sets:
        m.r['crtc'][0x23] = 0x5A                # as a driver may leave it (vertical interpolation)
        m.wlog = []
        res = fn()
        log, m.wlog = m.wlog, None
        if name.endswith('h') and len(name) == 4 and res['ax'] != 0x004F:
            skipped.append(refusal(m, int(name[:-1], 16), res['ax']))   # 112h with 1 MB: needs 1200 KB
            continue
        if not any(reg == 'CR' and i == 0x26 and v == 0 and cr39 == 0xA5
                   for reg, i, v, old, sr01, vr, cr39 in log):
            errs.append('%s: no CR26 = 00h with CR39 = A5h (V2-REG-5)' % name)
        cr23 = 0x5A
        for reg, i, v, old, sr01, vr, cr39 in log:
            if reg == 'CR' and i == 0x23 and cr39 == 0xA5:
                cr23 = v
            elif reg == 'CR' and i == 0x26 and cr23:
                errs.append('%s: CR26 written with CR23 = %02Xh (V2-REG-5)' % (name, cr23))
                break
        for reg, i, v, old, sr01, vr, cr39 in log:
            if reg == 'CR' and i in (0x40, 0x66) and (v ^ old) & 1 and not sr01 & 0x20 and not vr:
                errs.append('%s: CR%02X bit 0 %d->%d with the screen on outside retrace (V2-REG-6)'
                            % (name, i, old & 1, v & 1))
    m.int10(0x03)
    check(not errs, '%d: %s' % (len(errs), '; '.join(errs[:8])))
    return '%d mode sets%s' % (len(sets) - len(skipped), ''.join('; skipped: ' + t for t in skipped))


def t_v2_subsys(c: Ctx) -> str:
    """V2-PCI-1 (docs/chip-rules.md): on the Trio64V2, CR37 bit 2 powers up 1, and while it is 1 a PCI
    config read of 2Ch makes the chip return the ROM bytes C000:0040-0043 itself, not CR81-CR84; the
    video BIOS copies C0040-C0043 to CR81-CR84 and clears the bit during POST, and from then on 2Ch
    returns the latched CR81-CR84. Model check on a fresh machine (pre-POST): CR37 bit 2 is set and an
    INT 1A B10A read of 2Ch returns the ROM bytes even with CR81-CR84 changed; with the bit cleared,
    2Ch is CR81-CR84; after POST the ROM has made the copy and cleared the bit.
    Trio64V2 model only (--chip 775)."""
    if Machine.chip != 'v2':
        raise Skip('Trio64V2 PCI rule V2-PCI-1 (--chip 775)')
    rom = c.rom
    want_rom = struct.unpack('<I', rom[0x40:0x44])[0]
    m = Machine(rom)                                    # no POST: the power-up state
    check(m.r['crtc'].get(0x37, 0) & 0x04,
          'pre-POST CR37 = %02Xh, bit 2 must power up 1 (V2-PCI-1)' % m.r['crtc'].get(0x37, 0))
    for i, v in enumerate((0x11, 0x22, 0x33, 0x44)):
        m.r['crtc'][0x81 + i] = v                       # CR81-CR84 differ from the ROM bytes
    m.mu.reg_write(UC_X86_REG_AX, 0xB10A)               # PCI BIOS: read config dword at DI
    m.mu.reg_write(UC_X86_REG_DI, 0x2C)
    m._intr(m.mu, 0x1A, None)
    ecx = m.mu.reg_read(UC_X86_REG_ECX)
    check(ecx == want_rom,
          'pre-POST INT 1A B10A 2Ch: ECX = %08X, expected the ROM bytes C000:0040-0043 = %08X (V2-PCI-1)'
          % (ecx, want_rom))
    m.r['crtc'][0x37] &= ~0x04                          # as the video BIOS clears it
    check(m._pci_cfg(0x2C) == 0x44332211,
          'PCI 2Ch with CR37 bit 2 = 0: %08X, expected CR81-CR84 = 44332211h (V2-PCI-1)' % m._pci_cfg(0x2C))
    m.post()
    check(not m.r['crtc'].get(0x37, 0) & 0x04,
          'POST left CR37 bit 2 set: %02Xh (the BIOS must clear it, V2-PCI-1)' % m.r['crtc'].get(0x37, 0))
    cr = bytes(m.r['crtc'].get(0x81 + i, 0) for i in range(4))
    check(m._pci_cfg(0x2C) == struct.unpack('<I', cr)[0],
          'post-POST PCI 2Ch = %08X, CR81-CR84 = %s' % (m._pci_cfg(0x2C), cr.hex()))
    check(cr == rom[0x40:0x44],
          'POST copied %s to CR81-CR84, ROM C0040-C0043 = %s' % (cr.hex(), rom[0x40:0x44].hex()))
    return 'pre-POST 2Ch = ROM 40h-43h %s, post-POST = CR81-CR84 %s' % (rom[0x40:0x44].hex(), cr.hex())


def t_engine_init(c: Ctx) -> str:
    """ENG-1 (docs/chip-rules.md): the power-on values of BEE8h index D and E are undefined, so software
    writes both before the first graphics engine command (Trio64UV+ update ER010-B item 4, about the
    Trio64V+ data book; Trio64V2 section 4.1). Through POST, mode 03h and the VESA modes 101h, 103h,
    105h, 111h, 112h: when the BIOS issues an engine command (9AE8h), BEE8h index D and E were written
    before the first one. Trio64V+, Trio64UV+ and Trio64V2 models; skipped when the BIOS uses no engine."""
    if Machine.chip not in ('vplus', 'uvplus', 'v2'):
        raise Skip('Trio64V+ family rule (--chip 765, 767 or 775)')
    m = c.machine()
    m.int10(0x03)
    for mode in (0x101, 0x103, 0x105, 0x111, 0x112):
        m.int10(0x4F02, bx=mode)
    m.int10(0x03)
    if not m.ge_cmds:
        raise Skip('the BIOS issues no graphics engine command')
    assert m.ge_first is not None                   # set at the first command
    missing = {0xD, 0xE} - m.ge_first
    check(not missing, 'first engine command without BEE8h index %s written before (ENG-1)'
          % ' and '.join('%X' % i for i in sorted(missing)))
    return '%d engine commands, BEE8h D and E written first' % m.ge_cmds


def t_engine_two_step(c: Ctx) -> str:
    """Spec A POST-63, chip-rules ENG-6: on the Trio64V+, Trio64UV+ and Trio64V2 the power-on values of
    BEE8h index D and E are undefined, and a written value reaches the engine's "working" copy only with
    a graphics engine command issued after the write, so POST initialises them in two steps (data book
    update ER010-B item 4, about the Trio64V+ book: "Software must use this two step method"). After
    POST: at least one engine command (9AE8h, by OUT or through the Trio64-type MMIO window) after the
    last engine reset (42E8h bits 15-14 = 10b, or CR66 bit 1) and after the last write of BEE8h index D
    or E, and at least one GP_STAT read after the last command (the wait of POST-33). A POST that issues
    no command at all fails too: POST-63 asks for the command whether or not POST resets the engine.
    The fault behind the rule (ENG-6, findings.md POST-63): on the Hercules Terminator 64 (CR2F = 54h)
    the Windows 98 S3 display driver's fills failed on most boots after a BIOS that reset the engine and
    wrote D and E without a command. Trio64V+, Trio64UV+ and Trio64V2 models; from the cleanroom export
    9e824e4 (issue #502)."""
    if Machine.chip not in ('vplus', 'uvplus', 'v2'):
        raise Skip('Trio64V+ family rule (--chip 765, 767 or 775)')
    m = c.machine()
    last = max(a for a in (m.ge_reset_at, m.ge_de_at, 0) if a is not None)
    after = m.ge_all - last
    what = ' and '.join(w for w, a in (('engine reset', m.ge_reset_at), ('BEE8h index D/E write', m.ge_de_at))
                        if a is not None) or 'start of POST'
    check(after >= 1, 'no graphics engine command after the last %s (POST-63)' % what)
    check(m.gp_reads >= 1, 'no GP_STAT read after the last engine command: no wait for idle (POST-63, POST-33)')
    return '%d engine command%s after the last %s, %d GP_STAT read%s after the last command' % (
        after, '' if after == 1 else 's', what, m.gp_reads, '' if m.gp_reads == 1 else 's')


def t_engine_queued(c: Ctx) -> str:
    """Spec A POST-64, chip-rules ENG-5: 9AE8h bit 9 (HDW BSY) is 1 while a command runs and bit 10
    (AE) is 1 when every FIFO slot is empty, so a command written but not yet started reads bits 10-9
    = 00b, and a wait on bit 9 alone ends before it has run. The model reads 0000h at the first GP_STAT
    read after each command (Engine.queue_read), then 0400h once the command is done. After each
    command the ROM has to read bits 10-9 = 10b before it writes an engine register, clears CR40 bit 0
    or returns: in POST (post_engine's draw-off fill, POST-63), the mode sets AH=00h 03h and 4F02h
    101h and 102h (the engine clear, MODE-151), and AX=0601h in 117h (the engine scroll), 2 MB. Every
    model; issue #499, from the cleanroom export 9e824e4."""
    saved = Machine.vram
    try:
        Machine.vram = 2
        m = Machine(c.rom)
        m.engine.queue_read = True
        steps: list[str] = []
        bad: list[str] = []

        def step(what: str, n: int) -> None:
            e = m.engine
            if e.early or e.unseen:
                first = e.early[0] if e.early else 'the return'
                more = ' (and %d more)' % (len(e.early) - 1) if len(e.early) > 1 else ''
                bad.append('%s: %s%s before 9AE8h read bits 10-9 = 10b after a command' % (what, first, more))
            e.early, e.unseen = [], False
            steps.append('%s %d' % (what, m.ge_all - n))

        n = m.ge_all
        m.post()
        step('POST', n)
        for name, ax, bx in (('AH=00h 03h', 0x0003, 0), ('4F02h 101h', 0x4F02, 0x101),
                             ('4F02h 102h', 0x4F02, 0x102), ('4F02h 117h', 0x4F02, 0x117)):
            n = m.ge_all
            m.int10(ax, bx=bx)
            step(name, n)
        n = m.ge_all
        m.int10(0x0601, bx=0x0700, cx=0, dx=47 << 8 | 127)
        step('AX=0601h in 117h', n)
        cmds = m.ge_all
    finally:
        Machine.vram = saved
    check(not bad, '; '.join(bad))
    check(cmds > 0, 'no engine command at all')
    return 'engine commands: ' + ', '.join(steps)


def t_streams_kept(c: Ctx) -> str:
    """(emulator only) The Trio64V+ Streams Processor registers MM8180-MM81FC after POST and after the
    mode sets of DOS and of a display driver (issues #314, #364, #372). POST writes MM81EC = 00003000h,
    its power-on value, by one 32-bit write at 81ECh with CR53 = 10h (the A8000h window, VBE-111 (a))
    and CR40 bit 0 = 1, and no other streams register (POST-49, POST-61). No mode set writes any of
    them, so a driver's MM81EC stays (MODE-153, MODE-162, as changed by decision VP-FIFO-5, the answer
    to Q-2026-12-12-2): ROM 0.9.18's write in every mode set, which MODE-153 asked before, locked
    Windows 98 on the STB (#372). The model holds a pattern unlike any power-on value from before POST
    (attach_streams, which also sees writes and reads through the Trio64-type window), and before each
    mode set a driver's MM81EC. After AH=00h 03h, 12h, 13h, 4F02h 101h, 8111h, 8114h and AH=00h 03h
    again: every register as before, nothing written or read through the window, CR53 = 00h (POST-50
    (a), MODE-152). The image on the Trio64 model, which has no such register (it may boot on a
    Trio64, the same PCI ID), never opens the window (ext_chip_match)."""
    if not CHIPS[Machine.chip]['mmff20']:
        raise Skip('no Streams Processor on the %s model' % CHIPS[Machine.chip]['name'])
    want = {o: 0x1000_0000 * (o >> 2 & 7) + 0x0101_0101 * (o >> 2 & 0x1F) + o for o in range(0x8180, 0x8200, 4)}
    m = Machine(c.rom)
    st = m.attach_streams(want)
    m.post()
    log = m.streams_win_log
    check(len(log) == 1 and log[0][:3] == (0x81EC, 4, 0x3000) and log[0][4] & 1 and log[0][5] == 0x10,
          'POST: the writes through the window (offset, size, value, SR01, CR40, CR53): %s, expected one 32-bit'
          ' 00003000h at 81ECh with CR40 bit 0 = 1 and CR53 = 10h (POST-49, VP-FIFO-5)' % log)
    diff = ['MM%04X=%08X(%08X)' % (o, st[o], v) for o, v in want.items() if o != 0x81EC and st[o] != v]
    check(not diff and st[0x81EC] == 0x3000, 'after POST: MM81EC %08Xh, other registers changed: %s'
          % (st[0x81EC], ' '.join(diff[:4])))
    calls = [('AH=00h %02Xh' % a, a, 0) for a in (3, 0x12, 0x13)] + [
        ('4F02h %04Xh' % b, 0x4F02, b) for b in (0x101, 0x8111, 0x8114)] + [('AH=00h 03h again', 3, 0)]
    for name, ax, bx in calls:
        before = dict(st)
        before[0x81EC] = st[0x81EC] = want[0x81EC]      # a display driver's allocation stays (#372)
        del log[:]
        r = m.int10(ax, bx)
        check(ax != 0x4F02 or r['ax'] & 0xFFFF == 0x004F, '%s returned AX = %04Xh' % (name, r['ax'] & 0xFFFF))
        diff = ['MM%04X=%08X(%08X)' % (o, st[o], v) for o, v in before.items() if st[o] != v]
        check(not diff and not log, '%s: %d writes through the window, registers changed: %s'
              % (name, len(log), ' '.join(diff[:4])))
        check(m.streams_win_reads == 0, 'after %s %d reads through the Trio64-type window at 8180h-81FFh'
              % (name, m.streams_win_reads))
        check(m.r['crtc'].get(0x53, 0) == 0, 'after %s CR53 = %02Xh' % (name, m.r['crtc'].get(0x53, 0)))
    saved = Machine.chip
    try:
        Machine.chip = 'trio64'
        t = Machine(c.rom)
        t.wlog = []
        t.post()
        for _, ax, bx in calls:
            t.int10(ax, bx)
        opened = sum(1 for w in t.wlog if w[:2] == ('CR', 0x53) and w[2] & 0x18)
        check(not opened, 'on the Trio64 model POST and the mode sets opened the MMIO window %d times' % opened)
    finally:
        Machine.chip = saved
    return 'MM81EC 00003000h by one dword at POST; %d mode sets write none, CR53 = 00h' % len(calls)


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('chip.v2_write_rules', t_v2_writes, 's3 emu vram cleanroom clean'),
    ('chip.v2_subsystem_id', t_v2_subsys, 's3 emu'),
    ('chip.engine_init', t_engine_init, 's3 emu cleanroom clean'),
    ('chip.engine_two_step', t_engine_two_step, 's3 emu cleanroom clean'),
    ('chip.engine_queued_wait', t_engine_queued, 's3 emu cleanroom clean'),
    ('chip.streams_kept', t_streams_kept, 'rom s3 emu cleanroom clean'),
]
