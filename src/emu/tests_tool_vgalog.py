"""tests_tool_vgalog.py - tool.vgalog: VGALOG.

The INT 10h logger: install, the log file, memory mode, traces.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  tool.vgalog.install
      VGALOG installs, writes the file header with the chip and ROM block (CR2D-CR30, CR36,
      ROM size, SR10/SR11, the ROM version: what follows the sign-on's build line "Build reinVGA-") and
      logs 32 bytes per call, returns the BIOS results with the caller's interrupt flag;
      second install refused, /H, /U closes the file and unhooks (nothing logged after
      it, a second /U refused); /M and /T files carry the same block
  tool.vgalog.memory
      VGALOG /M keeps the calls in memory (the text/pixel calls AH=02h,03h,08h,09h,0Ah,0Ch,
      0Dh,0Eh,13h skipped but counted, nested BIOS calls with their depth,
      registers in and out, SR10/SR11 and CR58-5A/6D after), /D writes them in call order
      plus a VGALOGC1 part with the nine counts at the end and a VGALOGX1 part with
      those made in an extended mode (the first 64 also kept as records: AH=0Eh in
      101h is, in 03h it is not),
      the S3 locks are put back, /U unhooks, /D afterwards is refused; /D commits the file
      and resets the disk before it says it is written; a program's mode 07h and 03h
      (M7.COM) loaded where /D runs next are logged
  tool.vgalog.large_ring
      VGALOG /M /XL installs with a 128 KB ring (4096 slots): the message says 4096 and
      128 KB, /D then writes more than 1024 records (the default ring caps at 1024);
      /XL without a memory mode is refused
  tool.vgalog.trace
      VGALOG /T: every OUT the BIOS makes in the mode sets AX=0003h and 4F02h 101h is in the
      trace in order with its value, behind the marker of its call; other calls not traced,
      INT 1 put back after each mode set, the trap flag clear on return
  tool.vgalog.window_function
      VGALOG /W: 4F01h's WinFuncPtr points to VGALOG, far calls through it set the bank the
      BIOS's routine sets and return to the caller, the first 64 are records, all counted
      with the BIOS's routine in the chip and ROM block; /U gives the BIOS's address back;
      /M and /W together are refused (exit code 1, INT 10h not hooked)
  tool.vgalog.program_trace
      VGALOG /P: after a program's 4F02h its own OUTs are traced in order (also after an
      INT 21h), its mode 03h ends the trace, INT 1 put back; the trace stops by itself
      after 12288 events and before 0F 01h (a protected mode switch)
"""
from __future__ import annotations
import os, struct
from typing import Any

from unicorn import UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_INS_OUT, UC_X86_REG_BX, UC_X86_REG_CS, UC_X86_REG_DX, UC_X86_REG_IP,
                               UC_X86_REG_SP, UC_X86_REG_SS)
from vgaemu import ComResult, Machine, chip_ids
from testkit import Ctx, Skip, TOOLS, TestFn, check, vendor_checks


def rom_version(rom: bytes) -> bytes:
    """VGALOG's ROM version field (block +8): the version and commit after our sign-on's "Build reinVGA-",
    up to 15 characters, zero-padded to 16 bytes (empty for a ROM without the sign-on)."""
    i = rom.find(b'Build reinVGA-')
    word = rom[i + 14:].split(b' ')[0].split(b'\r')[0].split(b'\0')[0][:15] if i >= 0 else b''
    return word.ljust(16, b'\0')


def vgalog_info(c: Ctx, m: Machine, blk: bytes, what: str, tail: bytes = bytes(8)) -> None:
    """Check the hardware fields, the ROM version and the /W trailer of the 32-byte VGALOG block."""
    ids = chip_ids()
    cr36 = {1: 0xD2, 2: 0x92, 4: 0x12}[Machine.vram]
    if Machine.chip in ('trio64', 'trio32'):
        cr36 |= 0x0C if Machine.vram == 4 else 0x08
    hardware = bytes(ids) + bytes([cr36, c.rom[2], m.r['seq'].get(0x10, 0), m.r['seq'].get(0x11, 0)])
    check(len(blk) == 32 and blk[:8] == hardware and blk[24:] == tail,
          '%s: unexpected chip, ROM-size, clock or window-function fields: %s' % (what, blk.hex(' ')))
    check(blk[8:24] == rom_version(c.rom), '%s: ROM version field %r, expected %r (issue #170)'
          % (what, blk[8:24].rstrip(bytes(1)), rom_version(c.rom).rstrip(bytes(1))))


def t_vgalog(c: Ctx) -> str | None:
    """VGALOG: installs resident, writes the file header with the chip and ROM block, logs 32 bytes per
    INT 10h call (a B and an A record each) and returns the BIOS results with the caller's interrupt
    flag; a second install is refused, /H, /U closes the file and puts the INT 10h vector back,
    nothing is logged after it, and a second /U is refused."""
    if not os.path.exists(os.path.join(TOOLS, 'vgalog', 'vgalog.asm')):
        raise Skip('no src/tools/vgalog/ in this tree')
    com = c.tool('VGALOG.COM')
    m = c.machine()
    ri = r = m.run_com(com, '', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG did not stay resident: %s' % (r.exit,))
    log = r.files.get('VGALOG.BIN')
    check(log is not None, 'VGALOG.BIN not created')
    assert log is not None
    check(log[:16] == b'VGALOGF1' + bytes(8), 'no file-mode header: %r' % bytes(log[:16]))
    vgalog_info(c, m, bytes(log[16:48]), 'file mode')
    del log[:48]                                # the records follow
    m.com = r                                   # keep collecting the resident copy's DOS writes
    m.stdout_is_file = True
    m.psp = 0x2000
    m.handles = {5: 'VGALOG.BIN'}
    calls = [(0x0003, 0, 0x0003), (0x4F02, 0x101, 0x004F), (0x4F01, 0x101, 0x004F), (0x0E41, 0, None)]
    for ax, bx, want in calls:
        res = m.int10(ax, bx=bx, cx=0x101, es=0x3000)
        check(res['flags'] & 0x200, 'AX=%04X returned with interrupts disabled' % ax)
        if want is not None:
            check(res['ax'] == want, 'AX=%04X returned AX=%04X' % (ax, res['ax']))
    m.com = None
    c.save('VGALOG', ri)
    check(len(log) == 3 * 32, 'VGALOG.BIN has %d bytes after the header, expected 96 (3 logged calls)' % len(log))
    recs = [log[i:i + 16] for i in range(0, len(log), 16)]
    check([x[0] for x in recs] == [ord('B'), ord('A')] * 3, 'records not B/A pairs')
    rh = m.run_com(com, '/H', seg=0x4000)
    if b'/U' not in rh.stdout:
        return 'no /U in this version'
    r = m.run_com(com, '', seg=0x4000)
    check(r.exit == ('exit', 1), 'second install not refused: %s' % (r.exit,))
    r = m.run_com(com, '/U', seg=0x4000)
    check(r.exit == ('exit', 0), '/U failed: %s %r' % (r.exit, bytes(r.stdout)))
    check(5 not in m.handles, 'VGALOG.BIN not closed by /U')
    seg, off = struct.unpack('<HH', m.mem(0x42, 2) + m.mem(0x40, 2))
    check(seg == 0xC000, 'INT 10h vector not restored: %04X:%04X' % (seg, off))
    n = len(log)
    m.com, m.handles = ri, {5: 'VGALOG.BIN'}   # a resident copy would write here again
    m.int10(0x0003)
    m.com = None
    check(len(log) == n, 'still logging after /U')
    r = m.run_com(com, '/U', seg=0x4000)
    check(r.exit == ('exit', 1), 'second /U not refused: %s' % (r.exit,))
    return None


def vgalog_dump(m: Machine, com: bytes, what: str = 'VGALOG.BIN has no memory-mode header',
                seg: int = 0x4000) -> tuple[ComResult, bytes, int, int, int]:
    """VGALOG /D on m, loaded at seg (above the resident copy and its ring: /M /XL at 2000h reaches
    409Bh): its run and VGALOG.BIN of the memory mode, with the header's total calls, record count and
    flags; what: the failure when there is no such file."""
    rd = m.run_com(com, '/D', seg=seg)
    check(rd.exit == ('exit', 0), '/D ended with %s' % (rd.exit,))
    b = rd.files.get('VGALOG.BIN')
    check(b is not None and b[:8] == b'VGALOGM2', what)
    assert b is not None
    total, n, flags = struct.unpack_from('<IHH', b, 8)
    return rd, bytes(b), total, n, flags


def t_vgalog_mem(c: Ctx) -> str:
    """VGALOG /M keeps INT 10h calls in its ring buffer (text output skipped but counted, nested BIOS
    calls with their depth, registers in and out, SR10/SR11 and CR58-5A/6D after); /D writes them in call
    order plus the VGALOGC1 counter part and the VGALOGX1 part (the calls in an extended mode, the
    first of them kept as records: AH=0Eh in 101h, not in 03h) at the end, and with
    no call yet it writes no file and says so. /D commits the file and resets the disk before it reports
    success; a program's mode sets (M7.COM) at the segment /D runs at next are in it.
    With another INT 10h hook after it (Windows in a DOS box)
    /D and the install check still find it, /U refuses."""
    com = c.tool('VGALOG.COM')
    m = c.machine()
    # AX=1130h BH=2 on this ROM without VGALOG: VGALOG must not change the result (a self-comparison)
    m0 = c.machine()
    for ax, kw in ((0x0003, {}), (0x0E41, dict(bx=7)), (0x4F02, dict(bx=0x0101)), (0x4F05, dict(bx=0, dx=2)),
                   (0x0E42, dict(bx=7))):
        m0.int10(ax, **kw)                          # the calls before AX=1130h below
    f0 = m0.int10(0x1130, bx=0x0200)
    r = m.run_com(com, '/M', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /M did not stay resident: %s' % (r.exit,))
    r0 = m.run_com(com, '/D', seg=0x4000)           # no call yet: no file, a message instead
    check(r0.exit == ('exit', 0) and 'VGALOG.BIN' not in r0.files
          and b'No events registered, not writing output file' in r0.stdout,
          '/D with no calls: exit %s, files %s, output %r' % (r0.exit, sorted(r0.files), r0.stdout[-80:]))
    calls = [(0x0003, {}), (0x0E41, dict(bx=7)), (0x4F02, dict(bx=0x0101)), (0x4F05, dict(bx=0, dx=2)),
             (0x0E42, dict(bx=7)), (0x1130, dict(bx=0x0200)), (0x0007, {}), (0x0003, {}), (0x0E43, dict(bx=7))]
    ret = {}
    for ax, kw in calls:
        res = m.int10(ax, **kw)
        ret[ax] = res
        check(res['flags'] & 0x200, 'AX=%04X returned with interrupts disabled' % ax)
        if ax == 0x4F02:                # what the record of this call must hold: the registers after it
            sr, cr = m.r['seq'], m.r['crtc']
            after = bytes([sr.get(0x10, 0), sr.get(0x11, 0), cr.get(0x58, 0), cr.get(0x59, 0), cr.get(0x5A, 0)])
        if ax == 0x0007:                # mono: the CRTC is at 3B4h now, VGALOG must follow MISC bit 0
            sr, cr = m.r['seq'], m.r['crtc']
            after7 = bytes([sr.get(0x10, 0), sr.get(0x11, 0), cr.get(0x58, 0), cr.get(0x59, 0), cr.get(0x5A, 0)])
    check(all(ret[0x1130][k] == f0[k] for k in ('es', 'bp', 'cx', 'dx')),
          'AX=1130h result changed by VGALOG: %s, without it %s' % (ret[0x1130], f0))
    rd, b, total, n, flags = vgalog_dump(m, com)
    check(flags == 0, 'header flags %04X without /T' % flags)
    vgalog_info(c, m, bytes(b[16:48]), '/M')
    recs = [b[48 + 32 * i:80 + 32 * i] for i in range(n)]
    check(len(b) == 48 + 32 * n + 88, 'VGALOG.BIN is %d bytes for %d records' % (len(b), n))
    c1 = 48 + 32 * n
    check(b[c1:c1 + 8] == b'VGALOGC1', 'no text-call counter part after the %d records' % n)
    cntr = struct.unpack_from('<9I', b, c1 + 8)
    check(cntr[7] >= 3, "the counters missed the caller's AH=0Eh calls: %s" % (list(cntr),))
    check(b[c1 + 44:c1 + 52] == b'VGALOGX1', 'no extended-mode counter part after the VGALOGC1 part')
    cntx = struct.unpack_from('<9I', b, c1 + 52)
    check(1 <= cntx[7] < cntr[7], 'extended-mode counters %s: the AH=0Eh in 101h only' % (list(cntx),))
    top = [struct.unpack_from('<H', x, 2)[0] for x in recs if x[23] == 0]
    check(top == [0x0003, 0x4F02, 0x4F05, 0x0E42, 0x1130, 0x0007, 0x0003],
          'calls at depth 0: %s (AH=0Eh kept in 101h only)' % ['%04X' % a for a in top])
    nested = [x for x in recs if x[23] > 0]
    # a BIOS may make INT 10h calls of its own inside a call (VGALOG records them with their depth);
    # which calls, if any, is the BIOS's choice: a nested record comes after a depth-0 record
    check(not recs or recs[0][23] == 0, 'the first record is nested (depth %d)' % (recs[0][23] if recs else 0))
    # the test's name before 11 December 2026: the dirty side's vendor_checks knows it by that name
    vendor_checks(c, 'vgalog_mem', nested=nested)
    r101 = next(x for x in recs if x[23] == 0 and struct.unpack_from('<HH', x, 2) == (0x4F02, 0x0101))
    check(struct.unpack_from('<H', r101, 14)[0] == 0x004F and r101[26:31] == after,
          '4F02 101h record: AX out, SR10/11 or CR58/59/5A wrong: %s (registers %s)' % (r101.hex(), after.hex()))
    r07 = [x for x in recs if x[23] == 0 and struct.unpack_from('<H', x, 2)[0] == 0x0007][0]
    check(r07[26:31] == after7, 'mode 07h record: SR10/11 or CR58/59/5A wrong (CRTC read at the colour '
          'address?): %s (registers %s)' % (r07[26:31].hex(), after7.hex()))
    check(m.r['crtc'].get(0x38) != 0x48 or m.r['seq'].get(8, 0) & 0x0F != 0x06,
          'S3 registers left unlocked (SR8 key %s)' % (m.r['seq'].get(8, 0) & 0x0F))  # key bits 3-0 only (#237)
    check('VGALOG.BIN' in rd.synced, '/D closed VGALOG.BIN without a commit (AH=68h) or disk reset (AH=0Dh): '
          'a reset right after it lost the file')
    # A program's own mode sets (M7.COM: AX=0007h, AX=0003h, INT 20h), loaded at the segment /D
    # runs at next, as DOS does: /D must run its own code there and log both calls
    rp = m.run_com(bytes.fromhex('b80700cd10b80300cd10cd20'), seg=0x4000, name='M7.COM')
    check(rp.exit == ('exit', 0), 'M7.COM ended with %s' % (rp.exit,))
    r7 = m.run_com(com, '/D', seg=0x4000)
    b7 = r7.files.get('VGALOG.BIN')
    check(r7.exit == ('exit', 0) and b7 is not None and b'ring buffer written' in r7.stdout,
          '/D after M7.COM: exit %s, files %s, output %r' % (r7.exit, sorted(r7.files), bytes(r7.stdout)[-80:]))
    assert b7 is not None
    n7 = struct.unpack_from('<H', b7, 12)[0]
    top7 = [struct.unpack_from('<H', b7, 50 + 32 * i)[0] for i in range(n7) if b7[48 + 32 * i + 23] == 0]
    check(top7[-2:] == [0x0007, 0x0003], 'M7.COM calls at depth 0 not last in VGALOG.BIN: %s'
          % ['%04X' % a for a in top7[-4:]])
    # 70 more AH=0Eh calls in 101h: all counted in VGALOGX1, but only XMAX (64) in all kept as records
    m.int10(0x4F02, bx=0x0101)
    for _ in range(70):
        m.int10(0x0E2E, bx=7)
    m.int10(0x0003)
    _, bx, _, nx, _ = vgalog_dump(m, com)
    kept = sum(1 for i in range(nx) if bx[48 + 32 * i + 23] == 0 and bx[48 + 32 * i + 3] == 0x0E)
    x1 = 48 + 32 * nx + 44
    cx7 = struct.unpack_from('<9I', bx, x1 + 8)[7] if bx[x1:x1 + 8] == b'VGALOGX1' else -1
    check(kept == 64 and cx7 == 71, 'AH=0Eh in 101h: %d records kept (64 expected), %d counted (71 expected)'
          % (kept, cx7))
    # Another program hooks INT 10h after VGALOG, as Windows 9x does in a DOS box: /D and the install
    # check find the resident copy through the MCB chain, /U (only as the last hook) refuses
    vec = m.mem(0x40, 4)
    m.mu.mem_write(0x0600, b'\xEA' + vec)              # 0060:0000 jmp far to VGALOG
    m.mu.mem_write(0x40, struct.pack('<HH', 0, 0x0060))
    rw = m.run_com(com, '/D', seg=0x4000)
    bw = rw.files.get('VGALOG.BIN')
    check(rw.exit == ('exit', 0) and bw is not None and bw[:8] == b'VGALOGM2',
          '/D behind another INT 10h hook: exit %s, output %r' % (rw.exit, bytes(rw.stdout)[-100:]))
    assert bw is not None
    rt = m.run_com(com, '/M', seg=0x4000)
    check(rt.exit == ('exit', 1), 'second /M behind another hook not refused: %s' % (rt.exit,))
    rn = m.run_com(com, '/U', seg=0x4000)
    check(rn.exit == ('exit', 1), '/U behind another INT 10h hook not refused: %s' % (rn.exit,))
    m.mu.mem_write(0x40, vec)
    ru = m.run_com(com, '/U', seg=0x4000)
    check(ru.exit == ('exit', 0), '/U ended with %s' % (ru.exit,))
    rd2 = m.run_com(com, '/D', seg=0x4000)
    check(rd2.exit == ('exit', 1), '/D after /U not refused')
    c.save('VGALOGM', rd)
    return '%d calls, %d of them nested' % (n, len(nested))


def t_vgalog_xl(c: Ctx) -> str:
    """VGALOG /M /XL installs with a 128 KB ring (4096 slots): the install message says 4096 and 128 KB,
    and /D writes more than 1024 records when more than 1024 calls were made (the default /M ring caps at
    1024). The ring starts at its own 16-aligned segment and spans two 64 KB segments with /XL, so the
    test logs 2600 calls - past slot 2048, where a 16-bit ring offset from the PSP used to wrap into the
    resident code and hang the machine (the /XL lockup on the card) - and checks a record from the
    second segment; then 2000 calls more wrap it, and /D writes the last 4096 calls oldest first. The
    default ring after 1500 calls holds the last 1024, oldest first. /XL without a memory mode is
    refused with exit code 1."""
    com = c.tool('VGALOG.COM')
    m = c.machine()
    rx = m.run_com(com, '/XL', seg=0x2000)
    check(rx.exit == ('exit', 1), '/XL without /M not refused: %s' % (rx.exit,))
    r = m.run_com(com, '/M /XL', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /M /XL did not stay resident: %s' % (r.exit,))
    check(b'4096' in r.stdout and b'128 KB' in r.stdout,
          '/XL install message without 4096/128 KB: %r' % bytes(r.stdout)[-120:])
    for i in range(2600):
        m.int10(0x0F00)                 # AH=0Fh: logged in memory mode, cheap
    rd, b, total, n, flags = vgalog_dump(m, com, 'no memory-mode VGALOG.BIN after /M /XL', seg=0x6000)
    check(total == 2600 and n == 2600, '/XL ring did not keep all 2600 calls: total=%d n=%d' % (total, n))
    check(len(b) == 48 + 32 * n + 88, 'VGALOG.BIN is %d bytes for %d records' % (len(b), n))
    # record k = slot k (2600 < 4096, nothing wrapped yet): call number k, AX=0F00h; 2500 is in the
    # ring's second 64 KB segment
    bad = [k for k in (0, 1, 1000, 2047, 2048, 2500, 2599)
           if struct.unpack_from('<H', b, 48 + k * 32)[0] != k or
              struct.unpack_from('<H', b, 48 + k * 32 + 2)[0] != 0x0F00]
    check(not bad, 'records wrong (call number/AX) at slots %s' % bad)
    vgalog_info(c, m, bytes(b[16:48]), '/M /XL')
    # 2000 calls more: 4600 in all, past the 4096 slots, so the ring wraps; /D writes the last 4096,
    # oldest first: call numbers 504-4599
    for i in range(2000):
        m.int10(0x0F00)
    _, bw, totalw, nw, _ = vgalog_dump(m, com, 'no VGALOG.BIN after the /XL ring wrapped', seg=0x6000)
    nums = [struct.unpack_from('<H', bw, 48 + k * 32)[0] for k in range(nw)]
    check(totalw == 4600 and nw == 4096 and nums == list(range(504, 4600)),
          '/XL ring after it wrapped: total=%d n=%d, call numbers %s ... %s, expected 504 ... 4599'
          % (totalw, nw, nums[:3], nums[-3:]))
    ru = m.run_com(com, '/U', seg=0x6000)
    check(ru.exit == ('exit', 0), '/U ended with %s' % (ru.exit,))
    r = m.run_com(com, '/M', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /M did not stay resident: %s' % (r.exit,))
    check(b'1024' in r.stdout and b'4096' not in r.stdout,
          'default /M install message: %r' % bytes(r.stdout)[-120:])
    for i in range(1500):
        m.int10(0x0F00)
    rd2 = m.run_com(com, '/D', seg=0x4000)
    b2 = rd2.files.get('VGALOG.BIN')
    check(b2 is not None, 'default /M: /D wrote no VGALOG.BIN')
    assert b2 is not None
    total2, n2, _ = struct.unpack_from('<IHH', b2, 8)
    check(total2 == 1500 and n2 == 1024, 'default /M ring did not cap at 1024: total=%d n=%d' % (total2, n2))
    nums2 = [struct.unpack_from('<H', b2, 48 + k * 32)[0] for k in range(n2)]
    check(nums2 == list(range(476, 1500)), 'default /M ring after it wrapped: call numbers %s ... %s, expected '
          '476 ... 1499, oldest first' % (nums2[:3], nums2[-3:]))
    c.save('VGALOGXL', rd)
    return '/XL kept %d of %d calls, /M caps at %d' % (n, total, n2)


def t_vgalog_trace(c: Ctx) -> str:
    """VGALOG /T traces the port accesses of the mode sets: every OUT the BIOS makes during AX=0003h and
    4F02h 101h is in the trace, in order and with its value (the model's own record of the OUTs as the
    reference), behind a marker that names the call's record; the reads are there (kind 1), polling loops
    take one event with repeats (a long one saturates at 63), other calls (AH=0Eh, 4F05h) are not traced, INT 1 is put back after each
    mode set and /U unloads."""
    com = c.tool('VGALOG.COM')
    m = c.machine()
    i1 = m.mem(4, 4)
    r = m.run_com(com, '/T', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /T did not stay resident: %s' % (r.exit,))
    check(b'port trace' in bytes(r.stdout), '/T install message: %r' % bytes(r.stdout)[-120:])

    def want(port: int) -> bool:
        return 0x3B0 <= port <= 0x3DF or 0xCF8 <= port <= 0xCFF or port & 0x3FD == 0x2E8
    seen: dict[int, list[tuple[int, int, int]]] = {}   # call -> the BIOS's OUTs as (port, value, kind), not VGALOG's own
    cur: list[int | None] = [None]

    def out(uc: Any, port: int, size: int, val: int, ud: Any) -> None:
        if cur[0] is None or uc.reg_read(UC_X86_REG_CS) == 0x2000:
            return
        ev = seen.setdefault(cur[0], [])
        if want(port):
            ev.append((port, val & 0xFF, 0))
        if size >= 2 and want(port + 1):
            ev.append((port + 1, (val >> 8) & 0xFF, 2))
    h = m.mu.hook_add(UC_HOOK_INSN, out, None, 1, 0, UC_X86_INS_OUT)
    calls = [(0x0003, {}), (0x0E41, dict(bx=7)), (0x4F02, dict(bx=0x0101)), (0x4F05, dict(bx=0, dx=1))]
    # VGALOG single-steps every call (INT 1 after each instruction, each REP iteration too), so 4F02's
    # clear of 4 MB takes more than the 50 million of --call-limit (stopped at VGALOG's trap handler);
    # 400 million passes with 4 MB
    limit = Machine.call_limit
    Machine.call_limit = max(limit, 400_000_000)
    try:
        for ax, kw in calls:
            cur[0] = ax
            res = m.int10(ax, **kw)
            check(not res['flags'] & 0x100, 'AX=%04X returned with the trap flag set' % ax)
            check(m.mem(4, 4) == i1, 'AX=%04X: INT 1 not put back after the call' % ax)
    finally:
        Machine.call_limit = limit
    cur[0] = None
    m.mu.hook_del(h)
    rd, b, total, n, flags = vgalog_dump(m, com)
    check(flags == 1, 'header flags %04X with /T, expected 0001 (trace part follows)' % flags)
    vgalog_info(c, m, bytes(b[16:48]), '/T')
    recs = [b[48 + 32 * i:80 + 32 * i] for i in range(n)]
    t = 48 + 32 * n
    check(b[t:t + 8] == b'VGALOGT1', 'no trace part after the %d calls' % n)
    ttot, tn = struct.unpack_from('<II', b, t + 8)
    check(len(b) == t + 16 + 4 * tn + 88 and tn == ttot, 'trace part: %d events in total, %d in the file, %d bytes'
          % (ttot, tn, len(b) - t - 16))
    check(b[t + 16 + 4 * tn:t + 16 + 4 * tn + 8] == b'VGALOGC1', 'no counter part after the trace part')
    evs = [struct.unpack_from('<HBB', b, t + 16 + 4 * i) for i in range(tn)]
    # split at the markers: call number -> events (repeats expanded)
    bycall: dict[int, list[tuple[int, int, int]]] = {}
    num: int | None = None
    reads, reps = 0, 0
    for port, val, k in evs:
        if k & 3 == 3:
            num = port
            continue
        check(num is not None, 'trace events before the first marker')
        assert num is not None
        # a read may saturate (63 = 63 or more, vgalog.asm): the engine clear polls 9AE8h for longer
        # (s3-trio64/hw/engine.inc engine_idle), and reads are only counted here; an OUT may not, its events
        # are compared one by one below
        check(k & 3 == 1 or k >> 2 < 63, 'a repeat count of an OUT saturated (%04X)' % port)
        reps += k >> 2
        if k & 3 == 1:
            reads += 1 + (k >> 2)
            continue
        bycall.setdefault(num, []).extend([(port, val, k & 3)] * (1 + (k >> 2)))
    marked = {struct.unpack_from('<H', x, 0)[0]: struct.unpack_from('<H', x, 2)[0] for x in recs}
    top = {struct.unpack_from('<H', x, 2)[0]: struct.unpack_from('<H', x, 0)[0] for x in recs if x[23] == 0}
    check(set(bycall) <= set(marked), 'markers name no logged call: %s' % sorted(set(bycall) - set(marked)))
    traced = sorted('%04X' % marked[k] for k in bycall if marked[k] in (0x0E41, 0x4F05))
    check(not traced, 'calls traced that are no mode set: %s' % traced)
    for ax in (0x0003, 0x4F02):
        # the call's own events and those of the calls the BIOS made from inside it, in program order
        got, on = [], False
        for port, val, k in evs:
            if k & 3 == 3:
                on = port == top[ax] or (on and port != top[ax] and marked.get(port) not in (0x0003, 0x4F02, 0x0E41, 0x4F05))
                continue
            if on and k & 3 != 1:
                got.extend([(port, val, k & 3)] * (1 + (k >> 2)))
        exp = seen.get(ax, [])
        first = next((i for i, (a, e) in enumerate(zip(got, exp)) if a != e), None)
        check(got == exp and exp, 'AX=%04X: %d OUT events traced, %d made by the BIOS; first difference at %s: '
              '%s / %s' % (ax, len(got), len(exp), first, got[first] if first is not None and first < len(got) else '-',
                           exp[first] if first is not None and first < len(exp) else '-'))
    ru = m.run_com(com, '/U', seg=0x4000)
    check(ru.exit == ('exit', 0), '/U ended with %s' % (ru.exit,))
    c.save('VGALOGT', rd)
    return '%d events: %d OUTs in 0003h, %d in 4F02h 101h, %d reads, %d repeats merged' % (
        tn, len(seen.get(0x0003, [])), len(seen.get(0x4F02, [])), reads, reps)


def t_vgalog_win(c: Ctx) -> str:
    """VGALOG /W hooks the window function: the WinFuncPtr a 4F01h returns points to VGALOG, a far call
    through it reaches the BIOS's routine (the bank 4F05h BH=1 then reads back is the one set) and
    returns to the caller with the stack as it was; the first 64 far calls are records (AX=4F05h, BX,
    DX, the return address, depth byte 80h), all are counted in the chip and ROM block with the BIOS's
    routine; the INT 10h calls before them stay in the ring, and after /U 4F01h returns the BIOS's own
    address again. /M and /W together are refused with exit code 1 and nothing installed, in either
    order and with /XL between them (the first used to install and the other was lost)."""
    com = c.tool('VGALOG.COM')
    m = c.machine()
    vec = m.mem(0x40, 4)
    for args in ('/M /W', '/W /M', '/M /XL /W', '-w -m'):
        rx = m.run_com(com, args, seg=0x2000)
        check(rx.exit == ('exit', 1), 'VGALOG %s not refused: %s' % (args, rx.exit))
        check(b'choose one of the two' in bytes(rx.stdout), 'VGALOG %s message: %r' % (args, bytes(rx.stdout)[-120:]))
        check(m.mem(0x40, 4) == vec, 'VGALOG %s hooked INT 10h' % args)
    rom = m.int10(0x4F01, cx=0x0101, es=0x3000, di=0)
    rof, rsg = struct.unpack('<HH', m.mem(0x3000C, 4))
    if rom['ax'] != 0x004F or not (rof or rsg):
        raise Skip('4F01h 101h gives no window function on this BIOS')
    r = m.run_com(com, '/W', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /W did not stay resident: %s' % (r.exit,))
    check(b'window function hook' in bytes(r.stdout), '/W install message: %r' % bytes(r.stdout)[-120:])
    m.int10(0x4F02, bx=0x0101)
    m.int10(0x4F01, cx=0x0101, es=0x3000, di=0)
    off, seg = struct.unpack('<HH', m.mem(0x3000C, 4))
    check(seg == 0x2000 and (off, seg) != (rof, rsg), 'WinFuncPtr after 4F01h %04X:%04X, expected VGALOG '
          '(2000:xxxx; the BIOS gives %04X:%04X)' % (seg, off, rsg, rof))
    m.int10(0x4F01, cx=0x0101, es=0x3000, di=0x100)     # a second 4F01h: the same BIOS routine, hooked too
    check(m.mem(0x3010C, 4) == m.mem(0x3000C, 4), 'second 4F01h: WinFuncPtr %s, expected %s'
          % (m.mem(0x3010C, 4).hex(), m.mem(0x3000C, 4).hex()))
    m.mu.mem_write(0x7D10, b'\x9A' + struct.pack('<HH', off, seg) + b'\xF4')
    n = 70
    for i in range(n):
        bank = (i % 4) + 1
        m.mu.reg_write(UC_X86_REG_BX, 0)
        m.mu.reg_write(UC_X86_REG_DX, bank)
        m.mu.reg_write(UC_X86_REG_CS, 0)
        m.mu.reg_write(UC_X86_REG_SS, 0)
        m.mu.reg_write(UC_X86_REG_SP, 0x7000)
        m.mu.emu_start(0x7D10, 0x7D15, count=100000)
        ip, sp = m.mu.reg_read(UC_X86_REG_IP), m.mu.reg_read(UC_X86_REG_SP)
        check(ip == 0x7D15 and sp == 0x7000, 'far call %d did not return to the caller: IP %04X SP %04X' % (i, ip, sp))
        got = m.int10(0x4F05, bx=0x0100, dx=0xFFFF)
        check(got['ax'] == 0x004F and got['dx'] == bank, 'far call %d BX=0 DX=%d: 4F05h get AX=%04X DX=%04X'
              % (i, bank, got['ax'], got['dx']))
    rd, b, total, nrec, flags = vgalog_dump(m, com)
    check(flags == 2, 'header flags %04X with /W, expected 0002' % flags)
    vgalog_info(c, m, bytes(b[16:48]), '/W', struct.pack('<IHH', n, rof, rsg))
    recs = [b[48 + 32 * i:80 + 32 * i] for i in range(nrec)]
    far = [x for x in recs if x[23] & 0x80]
    check(len(far) == 64, '%d far call records, expected the first 64 of %d' % (len(far), n))
    for i, x in enumerate(far):
        ax, bx, cx, dx, cs, ip = struct.unpack_from('<6H', x, 2)
        check((ax, bx, dx, cs, ip, x[23]) == (0x4F05, 0, (i % 4) + 1, 0, 0x7D15, 0x80) and not any(x[14:23])
              and not any(x[26:32]), 'far call record %d: %s' % (i, x.hex(' ')))
    top = [struct.unpack_from('<H', x, 2)[0] for x in recs if x[23] == 0]
    check(top[:3] == [0x4F02, 0x4F01, 0x4F01], 'INT 10h calls before the far calls: %s' % ['%04X' % a for a in top[:3]])
    ru = m.run_com(com, '/U', seg=0x4000)
    check(ru.exit == ('exit', 0), '/U ended with %s' % (ru.exit,))
    m.int10(0x4F01, cx=0x0101, es=0x3000, di=0)
    check(struct.unpack('<HH', m.mem(0x3000C, 4)) == (rof, rsg), 'after /U 4F01h WinFuncPtr is not the BIOS\'s')
    c.save('VGALOGW', rd)
    return '%d far calls through %04X:%04X, %d records' % (n, rsg, rof, len(far))


def vgalog_trace_part(b: bytes | bytearray) -> tuple[list[bytes | bytearray], list[tuple[int, int, int]]]:
    """The records and the trace events of a VGALOG.BIN with a trace part: (records, [(port, value,
    kind byte)])."""
    n = struct.unpack_from('<H', b, 12)[0]
    recs = [b[48 + 32 * i:80 + 32 * i] for i in range(n)]
    t = 48 + 32 * n
    check(b[t:t + 8] == b'VGALOGT1', 'no trace part after the %d calls' % n)
    tn = struct.unpack_from('<I', b, t + 12)[0]
    return recs, [struct.unpack_from('<HBB', b, t + 16 + 4 * i) for i in range(tn)]


def t_vgalog_post(c: Ctx) -> str:
    """VGALOG /P traces the program after its 4F02h: the program's own OUTs (CR6A through 3D4h/3D5h, the
    DAC index 3C8h) follow the 4F02h's events in the trace, also after an INT 21h; its next mode set ends
    it (OUTs after mode 03h are not traced), INT 1 is put back and the trap flag clear when the program
    ends; the trace stops by itself after 12288 new events and before an instruction that would switch
    to protected mode (0F 01h)."""
    com = c.tool('VGALOG.COM')
    m = c.machine()
    i1 = m.mem(4, 4)
    r = m.run_com(com, '/P', seg=0x2000)
    check(r.exit and r.exit[0] == 'tsr', 'VGALOG /P did not stay resident: %s' % (r.exit,))
    check(b'of the program after 4F02h' in bytes(r.stdout), '/P install message: %r' % bytes(r.stdout)[-140:])
    head = bytes.fromhex('b8024fbb0101cd10 90')            # AX=4F02h BX=0101h, INT 10h; NOP (runs untrapped)
    tail = bytes.fromhex('b80300cd10')                     # AX=0003h, INT 10h
    p1 = head + bytes.fromhex('bad403b86a01ef b86a02ef bac803b005ee b430cd21 bad403b86a03ef') + tail + \
        bytes.fromhex('bad403b86a04ef cd20')
    p2 = head + bytes.fromhex('b9c832bac803 88c8ee e2fb') + tail + bytes.fromhex('cd20')  # 13000 OUTs to 3C8h
    p3 = head + bytes.fromhex('bac803b007ee 0f01e0 b008ee') + tail + bytes.fromhex('cd20')  # SMSW AX between
    limit = 2_000_000_000
    res = []
    for name, prog in (('P1.COM', p1), ('P2.COM', p2), ('P3.COM', p3)):
        rp = m.run_com(prog, seg=0x5000, name=name, max_insn=limit)
        check(rp.exit == ('exit', 0), '%s ended with %s' % (name, rp.exit))
        check(m.mem(4, 4) == i1, '%s: INT 1 not put back after the program' % name)
        rd = m.run_com(com, '/D', seg=0x4000)
        check(rd.exit == ('exit', 0), '/D after %s ended with %s' % (name, rd.exit))
        b = rd.files.get('VGALOG.BIN')
        check(b is not None, '/D after %s wrote no VGALOG.BIN' % name)
        assert b is not None
        flags = struct.unpack_from('<H', b, 14)[0]
        check(flags == 5, 'header flags %04X with /P, expected 0005' % flags)
        recs, evs = vgalog_trace_part(b)
        num = {struct.unpack_from('<H', x, 2)[0]: struct.unpack_from('<H', x, 0)[0] for x in recs if x[23] == 0}
        # the events from the program's last 4F02h marker to the marker of its mode 03h
        start = max(i for i, e in enumerate(evs) if e[2] & 3 == 3 and e[0] == num[0x4F02])
        end = max(i for i, e in enumerate(evs) if e[2] & 3 == 3 and e[0] == num[0x0003])
        outs = [(p, v, k & 3) for p, v, k in evs[start + 1:end] if k & 3 in (0, 2) for _ in range(1 + (k >> 2))]
        after = [(p, v, k & 3) for p, v, k in evs[end + 1:] if k & 3 in (0, 2)]
        res.append((name, outs, after, evs, start))
    _, o1, a1, _, _ = res[0]
    want = [(0x3D4, 0x6A, 0), (0x3D5, 1, 2), (0x3D4, 0x6A, 0), (0x3D5, 2, 2), (0x3C8, 5, 0), (0x3D4, 0x6A, 0), (0x3D5, 3, 2)]
    check(o1[-len(want):] == want, 'P1: the program\'s OUTs after 4F02h not traced in order: %s' % o1[-10:])
    check(a1[-2:] != [(0x3D4, 0x6A, 0), (0x3D5, 4, 2)], 'P1: the OUT after mode 03h was traced')
    _, o2, _, _, _ = res[1]
    dac = [x for x in o2 if x[0] == 0x3C8]
    check(len(dac) > 1000 and len(dac) < 13000, 'P2: %d OUTs to 3C8h traced of 13000, expected the trace to stop '
          'after 12288 events' % len(dac))
    _, o3, _, _, _ = res[2]
    check(o3[-1:] == [(0x3C8, 7, 0)], 'P3: the trace did not stop before 0F 01h (the program\'s last OUTs '
          'traced: %s)' % o3[-4:])
    ru = m.run_com(com, '/U', seg=0x4000)
    check(ru.exit == ('exit', 0), '/U ended with %s' % (ru.exit,))
    return 'P1 %d OUTs, P2 %d of 13000 DAC OUTs before the stop, P3 stopped at 0F 01h' % (len(o1), len(dac))


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('tool.vgalog.install', t_vgalog, 'tools card cleanroom clean'),
    ('tool.vgalog.memory', t_vgalog_mem, 'tools card cleanroom clean'),
    ('tool.vgalog.large_ring', t_vgalog_xl, 'tools card cleanroom clean'),
    ('tool.vgalog.trace', t_vgalog_trace, 'tools card cleanroom clean'),
    ('tool.vgalog.window_function', t_vgalog_win, 'tools card cleanroom clean'),
    ('tool.vgalog.program_trace', t_vgalog_post, 'tools card cleanroom clean'),
]
