"""tests_bios_call.py - bios.call: how INT 10h is called.

The calling convention of every INT 10h function: the vector, the registers and
segments a call keeps, the stack it uses, the BIOS data it must leave alone.

tests.py runs these tests (its header: every group, the options, how CI splits them).

Tests
  bios.call.vector
      INT 10h hooked into C000h (SKIP while the ROM has no INT 10h
      handler)
  bios.call.unused_function
      one INT 10h call with an unused AH gives every register (all
      32 bits) and the flags back as given
  bios.call.segments_kept
      FS, GS, DS, ES and bits 31-16 of EAX-EBP come back as given
      from the calls that load FS or GS inside (AH=00h, 10h, 11h,
      13h in a graphics mode, 1Bh, 4Fh), CONV-4 and spec C's
      "General rule" (issue #47: X-VESA keeps its screen in FS)
  bios.call.registers_kept
      every call of int10_stack's lists keeps the registers that are no output of it,
      the high halves, DS, ES, FS, GS and the BIOS data outside the video fields
      (BDA-20); AH = 1Dh-4Eh and 50h-FFh change nothing at all
  bios.call.stack_depth
      no INT 10h call uses more than STACK_LIMIT (176) bytes of the caller's stack: every
      standard and VESA mode set, in each mode the teletype, string and AH=06h/07h scrolls
      from the bottom right corner, the cell, pixel, cursor and page calls, and the font,
      palette, state (1Ch, 4F04h) and VBE calls in mode 03h; the stack below 0000:7000 is
      filled with a pattern before each call and read after it; the limit is a ratchet,
      the deepest use rounded up to 16 (owner's decision, 5 December 2026)
  bios.call.ipc_area
      POST and the INT 10h calls AH=0Fh, 03h, 0Eh, 00h, AX=1A00h,
      4F00h leave the inter-applications area 0040:00F0h-00FFh as
      they found it (BDA-20, issue #86)
"""
from __future__ import annotations
import struct

from unicorn.x86_const import (UC_X86_REG_AX, UC_X86_REG_DS, UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX,
                               UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EFLAGS,
                               UC_X86_REG_ES, UC_X86_REG_ESI, UC_X86_REG_FS, UC_X86_REG_GS)
from vgaemu import Machine
from testkit import FIFO_M, Recorder, RomCtx, RomTest, TestFn, check, i10x


def t_int10_hook(c: RomCtx) -> None:
    """INT 10h hooked into C000h (SKIP while the ROM has no INT 10h handler)."""
    _, vec = c.hooked()
    check(vec[0] == 0xC000, 'INT 10h vector %04X:%04X' % vec)


def t_int10_regs(c: RomCtx) -> None:
    """One INT 10h call with an unused AH gives every register (all 32 bits) and the flags back as
    given."""
    m, _ = c.hooked()
    # one INT 10h with every 32-bit register and DS/ES set to known values, the flags with CF
    # and ZF set: everything must come back as given (the skeleton carries out no function)
    regs = {UC_X86_REG_EAX: 0x1234AB55, UC_X86_REG_EBX: 0x89ABCDEF, UC_X86_REG_ECX: 0x13579BDF,
            UC_X86_REG_EDX: 0x2468ACE0, UC_X86_REG_ESI: 0x0F1E2D3C, UC_X86_REG_EDI: 0x4B5A6978,
            UC_X86_REG_EBP: 0x8796A5B4, UC_X86_REG_DS: 0x1234, UC_X86_REG_ES: 0x5678}
    for r, v in regs.items():
        m.mu.reg_write(r, v)
    m.far_call(b'\xF9\x9C\x58\x0C\x40\x50\x9D'      # stc ; pushf ; pop ax ; or al,40h ;
               b'\xB4\x55\xCD\x10\xF4')               # push ax ; popf (CF, ZF) ; mov ah,55h ;
    fl = m.mu.reg_read(UC_X86_REG_EFLAGS)                 # int 10h ; hlt
    want = dict(regs)
    want[UC_X86_REG_EAX] = (m.mu.reg_read(UC_X86_REG_EAX) & 0xFFFF00FF) | 0x5500
    got = {r: m.mu.reg_read(r) for r in regs}
    bad = ['%d: %08X, expected %08X' % (r, got[r], want[r]) for r in regs
           if r != UC_X86_REG_EAX and got[r] != want[r]]
    check(not bad, 'registers changed by INT 10h: %s' % ', '.join(bad))
    check(got[UC_X86_REG_EAX] >> 8 & 0xFF == 0x55, 'AH changed by INT 10h')
    check(fl & 0x41 == 0x41, 'CF or ZF changed by INT 10h (flags %04X)' % fl)


def t_int10_segs(c: RomCtx) -> None:
    """FS, GS, DS, ES and bits 31-16 of EAX-EBP come back as given from the calls that load FS or GS
    inside (AH=00h, 10h, 11h, 13h in a graphics mode, 1Bh, 4Fh), CONV-4 and spec C's "General
    rule" (issue #47: X-VESA keeps its screen in FS)."""
    m, _ = c.hooked()
    buf = 0x8000                                 # 0800:0000h, a free buffer for ES:BP, ES:DX, ES:DI
    m.mu.mem_write(buf, b'FSGS!' + bytes(0x1000 - 5))
    # (AX, BX, CX, DX, the low words of SI, DI, BP): the font, string and palette paths load FS
    # or GS for the caller's data (font.inc, text.inc, gfx.inc, modepal.inc), a mode set too
    calls = [(0x0003, 0, 0, 0, 0, 0, 0),
             (0x1100, 0x0A00, 0x0100, 0, 0, 0, 0),     # 8x10 user font from ES:BP, as X-VESA
             (0x1002, 0, 0, 0, 0, 0, 0),               # the palette from ES:DX
             (0x1B00, 0, 0, 0, 0, 0, 0),               # the state block to ES:DI
             (0x0012, 0, 0, 0, 0, 0, 0),
             (0x1300, 0x000F, 5, 0, 0, 0, 0),          # a string from ES:BP in a graphics mode
             (0x4F01, 0, 0x0101, 0, 0, 0, 0),
             (0x4F02, 0x0101, 0, 0, 0, 0, 0),
             (0x4F05, 0, 0, 0, 0, 0, 0)]
    segs = {UC_X86_REG_FS: 0x1357, UC_X86_REG_GS: 0x2468, UC_X86_REG_DS: 0x0123,
            UC_X86_REG_ES: buf >> 4}
    names = {UC_X86_REG_FS: 'FS', UC_X86_REG_GS: 'GS', UC_X86_REG_DS: 'DS', UC_X86_REG_ES: 'ES'}
    wide = ((UC_X86_REG_EAX, 'EAX'), (UC_X86_REG_EBX, 'EBX'), (UC_X86_REG_ECX, 'ECX'),
            (UC_X86_REG_EDX, 'EDX'), (UC_X86_REG_ESI, 'ESI'), (UC_X86_REG_EDI, 'EDI'),
            (UC_X86_REG_EBP, 'EBP'))
    for ax, bx, cx, dx, si, di, bp in calls:
        for (r, _), low, high in zip(wide, (ax, bx, cx, dx, si, di, bp), range(0xA1B2, 0xA1B9)):
            m.mu.reg_write(r, high << 16 | low)
        for r, v in segs.items():
            m.mu.reg_write(r, v)
        m.far_call(b'\xCD\x10\xF4')                 # int 10h ; hlt
        bad = ['%s %04X, expected %04X' % (names[r], m.mu.reg_read(r), v) for r, v in segs.items()
               if m.mu.reg_read(r) != v]
        bad += ['%s bits 31-16 %04X, expected %04X' % (n, m.mu.reg_read(r) >> 16, high)
                for (r, n), high in zip(wide, range(0xA1B2, 0xA1B9)) if m.mu.reg_read(r) >> 16 != high]
        check(not bad, 'AX=%04Xh changed %s (CONV-4)' % (ax, ', '.join(bad)))


STACK_BUF = 0x2000                               # ES of the buffers the calls fill (2000:0000)


def stack_mode_calls(m: Recorder) -> list[tuple[str, dict[str, int]]]:
    """The calls of one mode that go deepest: the teletype, the string write and AH=06h/07h scroll the
    whole screen from the bottom right corner (through the engine in the VESA modes), the cell and
    pixel functions, the cursor and the page."""
    rows, cols = m.mem(0x484, 1)[0], struct.unpack('<H', m.mem(0x44A, 2))[0]
    corner = rows << 8 | (cols - 1) & 0xFF
    m.mu.mem_write(STACK_BUF * 16, b'stack' * 8)
    return [('02h cursor', {'ax': 0x0200, 'dx': corner}), ('0Eh scroll', {'ax': 0x0E41, 'bx': 0x0007}),
            ('02h cursor', {'ax': 0x0200, 'dx': corner}), ('0Eh LF', {'ax': 0x0E0A, 'bx': 0x0007}),
            ('06h', {'ax': 0x0601, 'bx': 0x0700, 'dx': corner}), ('07h', {'ax': 0x0701, 'bx': 0x0700, 'dx': corner}),
            ('09h', {'ax': 0x0941, 'bx': 0x0007, 'cx': 3}), ('0Ah', {'ax': 0x0A41, 'cx': 3}),
            ('08h', {'ax': 0x0800}), ('0Ch', {'ax': 0x0C05, 'cx': 10, 'dx': 10}),
            ('0Dh', {'ax': 0x0D00, 'cx': 10, 'dx': 10}), ('03h', {'ax': 0x0300}), ('05h', {'ax': 0x0500}),
            ('13h', {'ax': 0x1301, 'bx': 0x0007, 'cx': 40, 'dx': corner, 'es': STACK_BUF, 'bp': 0})]


# the calls that are not about one mode, made in mode 03h: the font, palette, state and VBE functions
STACK_CALLS: list[tuple[str, dict[str, int]]] = [
    ('1104h', {'ax': 0x1104, 'bx': 0}), ('1114h', {'ax': 0x1114, 'bx': 0}), ('1130h', {'ax': 0x1130, 'bx': 0x0600}),
    ('1012h', {'ax': 0x1012, 'bx': 0, 'cx': 256, 'es': STACK_BUF, 'dx': 0}),
    ('1017h', {'ax': 0x1017, 'bx': 0, 'cx': 256, 'es': STACK_BUF, 'dx': 0}),
    ('1002h', {'ax': 0x1002, 'es': STACK_BUF, 'dx': 0}), ('1A00h', {'ax': 0x1A00}),
    ('1B00h', {'ax': 0x1B00, 'bx': 0, 'es': STACK_BUF, 'di': 0}),
    ('12h BL=10h', {'ax': 0x1200, 'bx': 0x0010}), ('12h BL=30h', {'ax': 0x1202, 'bx': 0x0030}),
    ('1C01h', {'ax': 0x1C01, 'cx': 7, 'es': STACK_BUF, 'bx': 0}),
    ('1C02h', {'ax': 0x1C02, 'cx': 7, 'es': STACK_BUF, 'bx': 0}),
    ('4F00h', {'ax': 0x4F00, 'es': STACK_BUF, 'di': 0}), ('4F01h', {'ax': 0x4F01, 'cx': 0x101, 'es': STACK_BUF, 'di': 0}),
    ('4F03h', {'ax': 0x4F03}), ('4F04h save', {'ax': 0x4F04, 'dx': 1, 'cx': 0x0F, 'es': STACK_BUF, 'bx': 0}),
    ('4F04h restore', {'ax': 0x4F04, 'dx': 2, 'cx': 0x0F, 'es': STACK_BUF, 'bx': 0}),
]


# KEEP_REGS: the 32-bit registers and segments of a full call (call_all), with the sentinels they get
KEEP_REGS = {'eax': UC_X86_REG_EAX, 'ebx': UC_X86_REG_EBX, 'ecx': UC_X86_REG_ECX, 'edx': UC_X86_REG_EDX,
             'esi': UC_X86_REG_ESI, 'edi': UC_X86_REG_EDI, 'ebp': UC_X86_REG_EBP, 'ds': UC_X86_REG_DS,
             'es': UC_X86_REG_ES, 'fs': UC_X86_REG_FS, 'gs': UC_X86_REG_GS}


KEEP_HIGH = {'eax': 0xA1A1, 'ebx': 0xB2B2, 'ecx': 0xC3C3, 'edx': 0xD4D4, 'esi': 0xE5E5, 'edi': 0xF6F6,
             'ebp': 0x1717}


# the outputs of each call of stack_mode_calls and STACK_CALLS (by their first word), the registers
# that may change: AX only where the function returns in it (B0F-5 and RBIL for each function); the
# mode sets (AH=00h, 4F02h) may change AX (RBIL #00010: some BIOSes return AL)
KEEP_OUT = {'set': ('ax',), '08h': ('ax',), '0Dh': ('ax',), '03h': ('cx', 'dx'),
            '1130h': ('cx', 'dx', 'es', 'bp'), '1A00h': ('ax', 'bx'), '1B00h': ('ax',),
            '12h': ('ax', 'bx', 'cx'), '1C01h': ('ax',), '1C02h': ('ax',), '4F00h': ('ax',), '4F01h': ('ax',),
            '4F03h': ('ax', 'bx'), '4F04h': ('ax', 'bx')}


# BDA-20: the bytes of 0040:0000h-00FFh the VGA BIOS owns (and 0010h, whose video bits it owns)
BDA_OWNED = {*range(0x49, 0x67), *range(0x84, 0x8B), *range(0xA8, 0xAC), 0x10}


def call_all(m: Recorder, regs: dict[str, int]) -> dict[str, int]:
    """INT 10h with regs (ax, bx, cx, dx, si, di, bp, es: low 16 bits) and every other register and its
    high half a sentinel (KEEP_HIGH; DS 1234h, ES 5678h, FS 2345h, GS 3456h unless given); -> every
    register of KEEP_REGS after it, and 'flags'."""
    seg = {'ds': 0x1234, 'es': regs.get('es', 0x5678), 'fs': 0x2345, 'gs': 0x3456}
    for name, r in KEEP_REGS.items():
        if name in seg:
            m.mu.reg_write(r, seg[name])
        else:
            low = regs.get(name[1:], 0x5A5A if name in ('esi', 'edi', 'ebp') else 0)
            m.mu.reg_write(r, KEEP_HIGH[name] << 16 | low & 0xFFFF)
    m.far_call(b'\xCD\x10\xF4', limit=Machine.call_limit)
    out = {n: m.mu.reg_read(r) for n, r in KEEP_REGS.items()}
    out['flags'] = m.mu.reg_read(UC_X86_REG_EFLAGS)
    return out


def keep_check(m: Recorder, what: str, fn: str, regs: dict[str, int]) -> list[str]:
    """One call of t_int10_keep, named what, of the function fn (a key of KEEP_OUT, or none): the
    registers that are no output of it, the high halves of all, and 0040:0000h-00FFh outside
    BDA_OWNED as before (BDA-20)."""
    bda = m.mem(0x400, 0x100)
    want = {n: (KEEP_HIGH[n] << 16 | regs.get(n[1:], 0x5A5A if n in ('esi', 'edi', 'ebp') else 0) & 0xFFFF)
            if n in KEEP_HIGH else {'ds': 0x1234, 'es': regs.get('es', 0x5678), 'fs': 0x2345, 'gs': 0x3456}[n]
            for n in KEEP_REGS}
    got = call_all(m, regs)
    outs = KEEP_OUT.get(fn.split()[0], ())
    err = []
    for n in KEEP_REGS:
        mask = 0xFFFF0000 if n in KEEP_HIGH and n[1:] in outs else 0xFFFFFFFF
        if n in outs and n not in KEEP_HIGH:
            continue
        if got[n] & mask != want[n] & mask:
            err.append('%s: %s %X, expected %X' % (what, n.upper(), got[n], want[n]))
    after = m.mem(0x400, 0x100)
    changed = [a for a in range(0x100) if a not in BDA_OWNED and after[a] != bda[a]]
    if changed:
        err.append('%s: 0040:%s changed (BDA-20)' % (what, ' '.join('%04Xh' % a for a in changed[:6])))
    return err


def keep_unknown(m: Recorder) -> list[str]:
    """t_int10_keep: AH = 1Dh-4Eh and 50h-FFh in mode 03h change nothing at all."""
    err = []
    for ah in [*range(0x1D, 0x4F), *range(0x50, 0x100)]:
        m.sync()
        before = m.snapshot(), dict(m.r['crtc']), dict(m.r['seq']), m.mem(0x400, 0x100), bytes(m.vram), m.dac_bytes()
        regs = {'ax': ah << 8 | 0x5A, 'bx': 0x1234, 'cx': 0x2345, 'dx': 0x3456, 'si': 0x4567, 'di': 0x5678, 'bp': 0x6789}
        got = call_all(m, regs)
        m.sync()
        after = m.snapshot(), dict(m.r['crtc']), dict(m.r['seq']), m.mem(0x400, 0x100), bytes(m.vram), m.dac_bytes()
        want = {n: (KEEP_HIGH[n] << 16 | regs[n[1:]]) if n in KEEP_HIGH else
                {'ds': 0x1234, 'es': 0x5678, 'fs': 0x2345, 'gs': 0x3456}[n] for n in KEEP_REGS}
        bad = [n.upper() for n in KEEP_REGS if got[n] != want[n]]
        bad += [w for w, a, b in zip(('VGA registers', 'CRTC', 'sequencer', 'BIOS data', 'video memory', 'DAC'),
                                     after, before) if a != b]
        if bad:
            err.append('AH=%02Xh changed %s' % (ah, ', '.join(bad)))
    return err


def t_int10_keep(c: RomCtx) -> None:
    """Every call of t_int10_stack's lists (the standard and VESA mode sets, stack_mode_calls in each
    mode, STACK_CALLS in mode 03h) keeps the registers that are no output of it (KEEP_OUT), the high
    halves of the 32-bit registers, DS, ES, FS and GS, and the BIOS data area outside the video fields
    (BDA-20). AH = 1Dh-4Eh and 50h-FFh, functions the ROM does not have: every register, the flags,
    the standard and S3 registers, the BIOS data and video memory as before."""
    m, _ = c.hooked()
    err: list[str] = []
    vesa = sorted(set(FIFO_M) | {0x109, 0x10A, 0x10B, 0x10C})
    try:
        for mode in [*range(0x08), *range(0x0D, 0x14), *vesa]:
            name = ('%03Xh' if mode > 0xFF else '%02Xh') % mode
            regs = {'ax': 0x4F02, 'bx': mode} if mode > 0xFF else {'ax': mode}
            err += keep_check(m, '%s set' % name, 'set', regs)
            if mode > 0xFF and m.mu.reg_read(UC_X86_REG_AX) != 0x004F:
                continue
            for what, call in stack_mode_calls(m):
                err += keep_check(m, '%s %s' % (name, what), what, call)
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
        for what, call in STACK_CALLS:
            err += keep_check(m, what, what, call)
        err += keep_unknown(m)
    finally:
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    check(not err, '%d: %s' % (len(err), '; '.join(err[:6])))


# The most of the caller's stack one INT 10h call may use, in bytes, the int10 caller frame included.
# The ROM runs on the stack of whoever calls INT 10h, which may be small (an interrupt handler, a
# TSR); no source gives a size a video BIOS may count on (VBE20 asks only for a stack "large enough
# for use by VBE and by potential interrupt handlers"). So the limit is a ratchet (owner's decision,
# 5 December 2026): the deepest use, rounded up to 16 bytes, lowered when the ROM gets shallower and
# raised only by the owner. 200 bytes on 5 December 2026: a line feed on the last row in a VESA mode
# (the engine scroll; every VESA text function reserved the 32-byte AH=08h pattern in its locals).
# 162 bytes on 13 December 2026, AH=08h in a VESA mode, once AH=08h alone reserved the pattern
# (vga/gfx/vesa.inc, DV_PATTERN; issue #307).
STACK_LIMIT = 176


STACK_LO, STACK_TOP = 0x6000, 0x7000             # Machine.int10 starts at SS:SP = 0000:7000


def stack_use(m: Recorder, **regs: int) -> int:
    """The bytes of stack below 0000:7000 one Machine.int10 call wrote, the deepest of two runs with
    the area filled with A5h, then 5Ah (a byte the ROM writes may equal one fill, not both)."""
    used = 0
    for fill in (0xA5, 0x5A):
        m.mu.mem_write(STACK_LO, bytes([fill]) * (STACK_TOP - STACK_LO))
        m.int10(**regs)
        mem = m.mem(STACK_LO, STACK_TOP - STACK_LO)
        low = next((i for i, b in enumerate(mem) if b != fill), STACK_TOP - STACK_LO)
        used = max(used, STACK_TOP - STACK_LO - low)
    return used


def t_int10_stack(c: RomCtx) -> None:
    """No INT 10h call uses more than STACK_LIMIT bytes of the caller's stack: every standard and VESA
    mode set, the calls of stack_mode_calls in each mode, and STACK_CALLS (owner's decision 5 December
    2026; .claude/skills/refactor-video-rom)."""
    m, _ = c.hooked()
    deep: dict[str, int] = {}
    vesa = sorted(set(FIFO_M) | {0x109, 0x10A, 0x10B, 0x10C})
    try:
        for mode in [*range(0x08), *range(0x0D, 0x14), *vesa]:
            name = ('%03Xh' if mode > 0xFF else '%02Xh') % mode
            regs = {'ax': 0x4F02, 'bx': mode} if mode > 0xFF else {'ax': mode}
            deep[name + ' set'] = stack_use(m, **regs)
            if mode > 0xFF and m.mu.reg_read(UC_X86_REG_AX) != 0x004F:
                continue                         # not in this build or memory size
            for what, call in stack_mode_calls(m):
                deep[name + ' ' + what] = max(deep.get(name + ' ' + what, 0), stack_use(m, **call))
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
        for what, call in STACK_CALLS:
            deep[what] = stack_use(m, **call)
    finally:
        m.far_call(b'\xB8\x03\x00\xCD\x10\xF4')
    worst = max(deep, key=lambda k: deep[k])
    c.note('deepest %d bytes: %s' % (deep[worst], worst))
    over = ['%s %d' % (k, v) for k, v in sorted(deep.items(), key=lambda kv: -kv[1]) if v > STACK_LIMIT]
    check(not over, 'over %d bytes of stack: %s' % (STACK_LIMIT, ', '.join(over[:8])))


IPC = 0x4F0                                      # 0040:00F0h-00FFh, the inter-applications area


def t_ipc_area(c: RomCtx) -> None:
    """POST and the INT 10h calls AH=0Fh, 03h, 0Eh, 00h, AX=1A00h, 4F00h leave the
    inter-applications area 0040:00F0h-00FFh as they found it (BDA-20, issue #86)."""
    # BDA-20: the area belongs to programs; a pattern there before POST must still be there after
    # POST and after the calls of the dirty side's finding (findings.md, BDA-20)
    m = Recorder(c.rom)
    pat = bytes(range(0xA0, 0xB0))
    m.mu.mem_write(IPC, pat)
    m.post()
    check(m.mem(IPC, 16) == pat, 'POST changed 0040:00F0h-00FFh: %s' % m.mem(IPC, 16).hex(' '))
    for name, code in (('AH=0Fh', i10x(0x0F)), ('AH=03h', i10x(0x03)), ('AX=1A00h', i10x(0x1A)),
                       ('AH=0Eh', i10x(0x0E, al=ord('A'))), ('AH=00h', i10x(0x00, al=0x03)),
                       ('AX=4F00h', b'\x31\xFF\x8E\xC7\xBF\x00\x80' + i10x(0x4F))):
        m.far_call(code + b'\xF4')
        check(m.mem(IPC, 16) == pat, '%s changed 0040:00F0h-00FFh: %s' % (name, m.mem(IPC, 16).hex(' ')))


# the tests of this module: name, test, categories (tests.py TAGS)
TESTS: list[tuple[str, TestFn, str]] = [
    ('bios.call.vector', RomTest(t_int10_hook), 'rom emu cleanroom clean'),
    ('bios.call.unused_function', RomTest(t_int10_regs), 'rom emu cleanroom clean'),
    ('bios.call.segments_kept', RomTest(t_int10_segs), 'rom emu cleanroom clean'),
    ('bios.call.registers_kept', RomTest(t_int10_keep), 'rom emu cleanroom clean'),
    ('bios.call.stack_depth', RomTest(t_int10_stack), 'rom emu cleanroom clean'),
    ('bios.call.ipc_area', RomTest(t_ipc_area), 'rom emu cleanroom clean'),
]
