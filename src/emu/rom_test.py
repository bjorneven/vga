#!/usr/bin/env python3
"""rom_test.py - the emulator tests that call the VBIOS directly, alone (needs python3 and unicorn).

    python3 src/emu/rom_test.py [ROM image, default build/video/rein/86c764_m55.vbi] [--chip 764p] (86c765_m55.vbi with --chip 765) [--rom-chip 764|765] [-k name] [-v] [-j N, tests at once, default the number of cores]
    make vbios-test   (this, with the Trio64 model and then with --chip 765)

These are the tests of the RomTest kind of the group modules (testkit.GROUPS: rom.image, rom.post,
bios.call, bios.mode, bios.text, bios.gfx, bios.font, bios.palette, bios.state, bios.vbe); each module's
header describes them, and tests.py runs them too, with all the others. The Machine (testkit.Recorder)
loads the image at C0000 and post() far-calls C000:0003 like a system BIOS, with AX = 0048h, the
card's PCI address, and with CF clear (the emulator does not use the old PCI BIOS CF convention, and
neither must the ROM). The tests watch what the ROM does on the way: the INT 10h calls it makes (the
emulator's IRET stub stays behind the vector, so the text is recorded, not shown), what it programs
into PIT channel 2 (ports 43h/42h), the speaker gate at port 61h and the machine time it spends.
Each test prints PASS, FAIL (with the reason) or SKIP (with what the ROM does not have yet); the exit
code is 1 when a test failed. -k takes the names tests.py uses (rom.post.signon, bios.text.tty).
"""
from __future__ import annotations
import argparse, concurrent.futures, importlib, os, sys, traceback
from typing import Any, Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testkit  # noqa: E402
from testkit import GROUPS, RomCtx, RomTest, Skip, set_image_mclk  # noqa: E402
from vgaemu import Machine, CHIP_CODES, CHIP_CR2F  # noqa: E402

# the RomTest tests of the group modules, in tests.py's order
TESTS: list[tuple[str, Callable[[RomCtx], object]]] = [
    (n, f.fn) for g in GROUPS for n, f, _ in importlib.import_module(g).TESTS if isinstance(f, RomTest)]
_W: dict[str, Any] = {}                          # the worker's ROM and POST snapshot cache


def _init(chip: str, rom_chip: str, data: bytes) -> None:
    Machine.chip = CHIP_CODES[chip]
    Machine.cr2f = CHIP_CR2F.get(chip)
    testkit.ROM_PROFILE = testkit.chips.load(rom_chip)    # what the image does, as tests.py
    set_image_mclk(data)                        # FIFO_M for the MCLK the image loads
    _W.update(data=data, cache={})


def _run(name: str, verbose: bool) -> tuple[str, str]:
    """One test on a machine of its own (POST from the worker's snapshot, as tests.py does)."""
    c = RomCtx(_W['data'], _W['cache'])
    try:
        dict(TESTS)[name](c)
        return 'PASS', '; '.join(c.notes)
    except Skip as e:
        return 'SKIP', str(e)
    except Exception as e:                       # an assertion, or POST that did not return
        if verbose:
            traceback.print_exc()
        return 'FAIL', str(e) or type(e).__name__


def main() -> int:
    ap = argparse.ArgumentParser(description='emulator tests for the VBIOS, PCI option ROM')
    ap.add_argument('rom', nargs='?', default='build/video/rein/86c764_m55.vbi', help='ROM file')
    ap.add_argument('--chip', choices=sorted(CHIP_CODES), default='764p',
                    help='the chip model (default 764p: the 86C764-P, a Trio64; 765 the Trio64V+)')
    ap.add_argument('--rom-chip', help='the profile the image was built with (src/rom/s3-trio64/<code>.inc); '
                    'default: from its name, 86c<code>.vbi, else --chip when it has a profile, else 764')
    ap.add_argument('-k', action='append', help='run only these tests (repeatable)')
    ap.add_argument('-v', action='store_true', help='print the traceback of a failure')
    ap.add_argument('-j', type=int, default=os.cpu_count() or 1,
                    help='tests run at once, each in a process of its own (default: the number of cores)')
    a = ap.parse_args()
    with open(a.rom, 'rb') as f:
        data = f.read()
    rom_chip = testkit.rom_chip(a.rom_chip, a.rom, a.chip)
    names = [n for n, _ in TESTS if not a.k or n in a.k]
    if a.k and len(names) != len(set(a.k)):
        ap.error('unknown test in -k; tests: ' + ', '.join(n for n, _ in TESTS))
    counts = {'PASS': 0, 'FAIL': 0, 'SKIP': 0}
    width = max((len(n) for n in names), default=0)
    with concurrent.futures.ProcessPoolExecutor(max(1, min(a.j, len(names))), initializer=_init,
                                                initargs=(a.chip, rom_chip, data)) as pool:
        futs = [pool.submit(_run, n, a.v) for n in names]
        for name, fut in zip(names, futs):       # printed in the order of TESTS
            res, why = fut.result()
            counts[res] += 1
            print('%-4s %-*s %s' % (res, width, name, why), flush=True)
    print('%d passed, %d failed, %d skipped' % (counts['PASS'], counts['FAIL'], counts['SKIP']))
    return 1 if counts['FAIL'] else 0


if __name__ == '__main__':
    sys.exit(main())