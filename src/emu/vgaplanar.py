"""Generic VGA graphics-controller and sequencer planar memory operations (#462).

The caller supplies the mapped plane base, addressable plane size and fitted
memory limit. No S3 registers, Unicorn hooks, bank mapping or virtual clock
are needed here. The interleaved memory layout remains vram[4 * address + plane].
"""
from __future__ import annotations

from typing import Sequence

# Write mode, mask, set/reset enable and value, map mask, rotate, function, enabled planes,
# plain write, plane size, read map, read mode, colour compare and colour don't care.
PlanarConfig = tuple[int, int, int, int, int, int, int, tuple[int, ...], bool, int, int, int, int, int]

_BYTES = [bytes((v,)) for v in range(256)]


def decode_planar(gc: dict[int, int], sr: dict[int, int], psize: int) -> PlanarConfig:
    """Decode the VGA registers; the chip model supplies the addressable plane size."""
    g3, g5, mask, sr_en, mapmask = gc.get(3, 0), gc.get(5, 0), gc.get(8, 0xFF), gc.get(1, 0), sr.get(2, 0x0F)
    mode, rot, fn = g5 & 3, g3 & 7, (g3 >> 3) & 3
    return (mode, mask, sr_en, gc.get(0, 0), mapmask, rot, fn,
            tuple(p for p in range(4) if mapmask & (1 << p)),
            mode == 0 and fn == 0 and rot == 0 and mask == 0xFF and not sr_en,
            psize, gc.get(4, 0) & 3, g5 & 0x08, gc.get(2, 0), gc.get(7, 0x0F))


def write_planar(vm: bytearray, latch: Sequence[int], cfg: PlanarConfig, base: int,
                 lim: int, addr: int, size: int, val: int) -> None:
    """Write the CPU bytes through VGA write modes 0-3 and the sequencer map mask."""
    mode, mask, sr_en, sr_val, mapmask, rot, fn, on, plain, psize = cfg[:10]
    if plain:
        # the common case (the mode set clears, plane writes): every mapped plane gets the CPU byte
        for k in range(size):
            o = 4 * ((base + ((addr + k) & 0xFFFF)) % psize)
            if o >= lim:
                continue                            # outside the fitted memory limit
            cpu = (val >> (8 * k)) & 0xFF
            if mapmask == 0x0F:
                vm[o:o + 4] = bytes((cpu,) * 4)
            else:
                for p in on:
                    vm[o + p] = cpu
        return
    for k in range(size):
        off = (base + ((addr + k) & 0xFFFF)) % psize
        if 4 * off >= lim:
            continue
        cpu = (val >> (8 * k)) & 0xFF
        if rot:
            cpu = ((cpu >> rot) | (cpu << (8 - rot))) & 0xFF
        for p in range(4):
            if not mapmask & (1 << p):
                continue
            if mode == 1:
                d = latch[p]
            else:
                m = mask
                if mode == 2:
                    d = 0xFF if cpu & (1 << p) else 0
                elif mode == 3:                     # set/reset as data, GR8 AND the rotated byte as mask (Ferraro 7.5.13)
                    d = 0xFF if sr_val & (1 << p) else 0
                    m = mask & cpu
                elif sr_en & (1 << p):
                    d = 0xFF if sr_val & (1 << p) else 0
                else:
                    d = cpu
                if fn == 1:
                    d &= latch[p]
                elif fn == 2:
                    d |= latch[p]
                elif fn == 3:
                    d ^= latch[p]
                d = (d & m) | (latch[p] & ~m & 0xFF)
            vm[4 * off + p] = d


def read_planar(vm: bytearray, latch: list[int] | bytearray, cfg: PlanarConfig, base: int,
                addr: int, size: int) -> tuple[bytes, list[int] | bytearray]:
    """Read through VGA read modes 0 and 1; return the bytes and last loaded latches."""
    psize, plane, cmode, ccol, cdc = cfg[9:]
    if size == 1 and not cmode:                     # the common case: one byte of the read map
        o = 4 * ((base + (addr & 0xFFFF)) % psize)
        return _BYTES[vm[o + plane]], vm[o:o + 4]
    data = bytearray()
    for k in range(size):
        o = 4 * ((base + ((addr + k) & 0xFFFF)) % psize)
        latch = vm[o:o + 4]
        if cmode:
            v = 0xFF
            for p in range(4):
                if cdc & (1 << p):
                    v &= ~(latch[p] ^ (0xFF if ccol & (1 << p) else 0)) & 0xFF
            data.append(v)
        else:
            data.append(latch[plane])
    return bytes(data), latch
