#!/usr/bin/env python3
"""The chip profiles of the ROM (src/rom/s3-trio64/<code>.inc) as typed records for the Python side.

A profile is the one source of what differs by chip (src/rom/CLAUDE.md, "Layers"): the chip
values (VALUES: the PCI IDs, the IDs ext_chip_match compares, CR54 of the VGA modes) and the
capabilities HAS_x (CAPS), each 0 or 1, as %define lines. Which names a profile must define is
the contract's: the CAPABILITY and VALUE lines of vga/hooks.inc and s3-trio64/hooks.inc. build.py passes the profile to NASM
(-DPROFILE) and takes what it writes for the chip from here (vesaparm.py's FIFO unit); nothing
on the Python side decides by chip number.

    python3 src/rom/chips.py            print every profile
"""
from __future__ import annotations

import dataclasses
import os
import re

ROM = os.path.dirname(os.path.abspath(__file__))
FAMILY = 's3-trio64'                                # the one family so far
DEFINE = re.compile(r'^%define\s+(\w+)\s+(\S+)')
# the contract files: the generic one and the family's, each with its CAPABILITY and VALUE lines
HOOKS = ('vga/hooks.inc', FAMILY + '/hooks.inc')


def contract_of(path: str, kind: str) -> tuple[str, ...]:
    """The names of the CAPABILITY or VALUE lines of one contract file, in their order."""
    with open(os.path.join(ROM, path)) as f:
        return tuple(m.group(1) for m in (re.match(r'^%s\s+(\w+)' % kind, line) for line in f) if m)


def contract(kind: str) -> tuple[str, ...]:
    """The names of the CAPABILITY or VALUE lines of all the contract files."""
    return tuple(n for path in HOOKS for n in contract_of(path, kind))


CAPS = contract('CAPABILITY')                       # HAS_DDC, HAS_DDC_SERIAL, ...: 0 or 1
VALUES = contract('VALUE')                          # the PCI IDs, the chip IDs, ...


@dataclasses.dataclass(frozen=True)
class Profile:
    code: str                                       # the NEXTNAME chip code: 764, 765
    path: str                                       # the -DPROFILE value, relative to src/rom
    pci_vendor: int
    pci_device: int
    caps: dict[str, int]                            # every name of CAPS: 0 or 1
    values: dict[str, int]                          # every name of VALUES

    def has(self, cap: str) -> bool:
        return bool(self.caps[cap])


def codes() -> list[str]:
    """The chip codes that have a profile, sorted."""
    return sorted(f[:-4] for f in os.listdir(os.path.join(ROM, FAMILY)) if re.fullmatch(r'\d\w*\.inc', f))


def load(code: str) -> Profile:
    """The profile of chip code; ValueError when a capability is missing or not 0 or 1."""
    path = FAMILY + '/' + code + '.inc'
    values: dict[str, int] = {}
    with open(os.path.join(ROM, path)) as f:
        for line in f:
            m = DEFINE.match(line)
            if m:
                values[m.group(1)] = int(m.group(2), 0)
    missing = [c for c in CAPS + VALUES if c not in values]
    if missing:
        raise ValueError('%s: no %s' % (path, ', '.join(missing)))
    bad = [c for c in CAPS if values[c] not in (0, 1)]
    if bad:
        raise ValueError('%s: %s not 0 or 1' % (path, ', '.join(bad)))
    return Profile(code, path, values['PCI_VENDOR'], values['PCI_DEVICE'], {c: values[c] for c in CAPS},
                   {v: values[v] for v in VALUES})


def main() -> None:
    for code in codes():
        p = load(code)
        print('%s  %s  PCI %04X:%04X  %s' % (p.code, p.path, p.pci_vendor, p.pci_device,
                                              ' '.join(c for c in CAPS if p.has(c)) or '-'))


if __name__ == '__main__':
    main()
