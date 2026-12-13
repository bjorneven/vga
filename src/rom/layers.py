#!/usr/bin/env python3
"""layers.py - check the ROM source against its layer rules (src/rom/CLAUDE.md, "Layers").

    python3 src/rom/layers.py        (make layers; make check and CI run it)

The ROM is one source in three layers: generic (vga/), the chip family (s3-trio64/) and what one
chip does differently (its profile, s3-trio64/<code>.inc, and s3-trio64/<code>/). Each .inc file
says its layer on a "; Layer: ..." line in its header: generic, the family's name, a chip (86C765),
or mixed while it still holds more than one layer. Checked, each failure printed as file:line:
  - every .inc file has a Layer line, and the layer fits the file's folder (vga/: generic;
    s3-trio64/: the family or a chip; s3-trio64/<code>/: a chip); a file in a topic folder outside
    them is one the move has not reached yet
  - no conditional on a chip number (%if/%ifdef with 764, 765, CHIP_...) and no %ifdef HAS_x
    (capabilities are 0 or 1 and tested with %if)
  - code in a generic file names nothing of the S3 family: no S3_/s3_ name, no CRTC register from
    CR2D up or sequencer register from SR08 up in SET_CR/MOD_CR/SET_SR/MOD_SR, no label of a
    family or chip file but a chip_ hook, no capability of the family's own (s3-trio64/hooks.inc)
  - every hook the contract lists (vga/hooks.inc, "Hooks") is a label of the family, every
    chip_ label is in the contract, and every family value it lists ("Family values", the only
    names of the family generic code may use besides the hooks) is defined by the family
  - every profile defines every capability and value of the contract (chips.py)
  - every .inc path a ROM source, a Markdown file or a test names exists (relative to the repository,
    src/rom or the naming file's folder): the move renames files, and a stale path is a broken link
Printed besides: where each capability is tested, and which files are still mixed.
Exit code 0 when every check holds, else 1.
"""
from __future__ import annotations

import os
import re
import sys

ROM = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(ROM))
sys.path.insert(0, ROM)
import chips  # noqa: E402

GENERIC, MIXED = 'generic', 'mixed'
FAMILY = 'S3 Trio64 family'
CHIP = re.compile(r'^86C7\d\d$')
FOLDERS = {'vga': GENERIC, chips.FAMILY: FAMILY}
CHIP_IF = re.compile(r'^\s*%(?:if|ifdef|ifndef|elif|elifdef|elifndef)\b.*\b(?:CHIP_\w+|7[36][0-9]|7[78]5)\b')
IFDEF_HAS = re.compile(r'^\s*%(?:ifdef|ifndef|elifdef|elifndef)\s+HAS_')
EXT_MACRO = re.compile(r'\b(SET|MOD)_(CR|SR)\s+(0x[0-9A-Fa-f]+|\d+)')
LABEL = re.compile(r'^([A-Za-z_]\w*):|^([A-Za-z_]\w*)\s+equ\b', re.I)
INC_PATH = re.compile(r'(?<![\w/.-])((?:[\w.-]+/)*[\w-]+\.inc)\b')
SKIP_MD = ('standards', 'datasheets', 'cleanroom-facts', 'build', 'node_modules', '.git')
# the plan of the move names the files it will make; layers-map.md is that plan, and these are the
# files src/rom/CLAUDE.md names as examples of the layers. Take a path out once the move makes it.
PLAN = os.path.join('.claude', 'skills', 'refactor-video-rom', 'layers-map.md')
PLANNED = {'s3-trio64/765/ddcserial.inc', 'vga/vbe/ddcnone.inc'}


def code_of(line: str) -> str:
    """The line without its comment (and without strings, where a ; does not start one)."""
    return re.sub(r'"[^"]*"|\'[^\']*\'', '""', line).split(';', 1)[0]


def sources() -> dict[str, list[str]]:
    """Every .inc and .asm file of the ROM, by its path relative to src/rom: its lines."""
    out = {}
    for d, dirs, files in os.walk(ROM):
        dirs[:] = sorted(x for x in dirs if not x.startswith(('.', '__')))
        for f in sorted(files):
            if f.endswith(('.inc', '.asm')):
                p = os.path.relpath(os.path.join(d, f), ROM)
                out[p] = open(os.path.join(ROM, p)).read().split('\n')
    return out


def layer_of(lines: list[str]) -> str | None:
    """The layer the Layer line of a header names (its words before any parenthesis)."""
    for line in lines[:20]:
        m = re.match(r';\s*Layer:\s*([^(]+)', line)
        if m:
            return m.group(1).strip()
    return None


def folder_layer(path: str) -> str | None:
    """The layer a file's folder asks for, None outside the layer folders (not moved yet)."""
    parts = path.split('/')
    if len(parts) < 2 or parts[0] not in FOLDERS:
        return None
    if parts[0] == chips.FAMILY and (len(parts) > 2 or re.fullmatch(r'\d\w*\.inc', parts[1])):
        return 'chip'                                    # s3-trio64/<code>/ and the profiles
    return FOLDERS[parts[0]]


def check_layers(src: dict[str, list[str]], layers: dict[str, str], err: list[str]) -> None:
    """The Layer lines and the folders."""
    for p, lines in src.items():
        layer = layer_of(lines)
        if layer is None:
            err.append('%s:1: no "; Layer: ..." line in the header' % p)
            continue
        layers[p] = layer
        if layer not in (GENERIC, MIXED, FAMILY) and not CHIP.match(layer):
            err.append('%s: unknown layer %r' % (p, layer))
        want = folder_layer(p) if layer != MIXED else None     # a mixed file is not judged by its folder
        if want == 'chip' and not CHIP.match(layer) and layer != FAMILY:
            err.append('%s: layer %r in the family folder' % (p, layer))
        elif want in (GENERIC, FAMILY) and want != layer and not (want == FAMILY and CHIP.match(layer)):
            err.append('%s: layer %r in a folder of layer %r' % (p, layer, want))


def labels(src: dict[str, list[str]]) -> dict[str, str]:
    """Every global label and EQU name: the file that defines it."""
    out = {}
    for p, lines in src.items():
        for line in lines:
            m = LABEL.match(line)
            if m:
                out[m.group(1) or m.group(2)] = p
    return out


def check_code(src: dict[str, list[str]], layers: dict[str, str], err: list[str]) -> None:
    """Conditionals everywhere; what generic code may name."""
    where = labels(src)
    values = family_values(src)
    family_labels = {n for n, p in where.items() if (layers.get(p, '') == FAMILY or CHIP.match(layers.get(p, '')))
                     and n not in values}
    family_caps = set(chips.contract_of(chips.FAMILY + '/hooks.inc', 'CAPABILITY'))
    for p, lines in src.items():
        generic = layers.get(p) == GENERIC
        for n, line in enumerate(lines, 1):
            if CHIP_IF.match(line):
                err.append('%s:%d: a conditional on a chip number: %s' % (p, n, line.strip()))
            if IFDEF_HAS.match(line):
                err.append('%s:%d: a capability is tested with %%if, not %%ifdef: %s' % (p, n, line.strip()))
            if not generic:
                continue
            code = code_of(line)
            for m in EXT_MACRO.finditer(code):
                idx = int(m.group(3), 0)
                if (m.group(2) == 'CR' and idx >= 0x2D) or (m.group(2) == 'SR' and idx >= 0x08):
                    err.append('%s:%d: generic code writes an extension register: %s' % (p, n, m.group(0)))
            for name in re.findall(r'\b[A-Za-z_]\w*\b', code):
                if name.startswith(('S3_', 's3_')):
                    err.append('%s:%d: generic code names %s, an S3 name' % (p, n, name))
                elif name in family_labels and not name.startswith('chip_'):
                    err.append('%s:%d: generic code reaches %s of %s, not through a chip_ hook'
                               % (p, n, name, where[name]))
                elif name in family_caps:
                    err.append('%s:%d: generic code tests %s, a capability of the family' % (p, n, name))


def family_values(src: dict[str, list[str]]) -> set[str]:
    """The names of the contract's family values (vga/hooks.inc, "Family values"), which generic code
    may use."""
    text = '\n'.join(src.get('vga/hooks.inc', []))
    block = text.split('; Family values', 1)[1].split('\n; Hooks', 1)[0] if '; Family values' in text else ''
    return set(re.findall(r'^;\s+([A-Z][A-Z0-9_]+)\b', block, re.M))


def check_hooks(src: dict[str, list[str]], layers: dict[str, str], err: list[str]) -> None:
    """The contract's hooks against the chip_ labels; the profiles against the contract."""
    text = '\n'.join(src.get('vga/hooks.inc', []))
    block = text.split('; Hooks', 1)[1].split('\n\n', 1)[0] if '; Hooks' in text else ''
    contract = {n for names in re.findall(r'^;\s+(chip_\w+(?:,\s*chip_\w+)*)', block, re.M)
                for n in re.split(r',\s*', names)}
    where = labels(src)
    for hook in sorted(contract):
        p = where.get(hook)
        if p is None or not (layers.get(p) == FAMILY or CHIP.match(layers.get(p, ''))):
            err.append('vga/hooks.inc: the hook %s is not a label of the family (%s)' % (hook, p or 'not defined'))
    for value in sorted(family_values(src)):
        p = where.get(value)
        if p is None or not (layers.get(p) == FAMILY or CHIP.match(layers.get(p, ''))):
            err.append('vga/hooks.inc: the family value %s is not defined by the family (%s)' % (value, p or 'not defined'))
    for name, p in sorted(where.items()):
        if name.startswith('chip_') and name not in contract:
            err.append('%s: %s is named chip_ but is no hook of the contract (vga/hooks.inc)' % (p, name))
    for code in chips.codes():
        try:
            chips.load(code)
        except ValueError as e:
            err.append(str(e))


def md_files() -> list[str]:
    """The Markdown files of the repository that are ours (not the standards, data books or exports)."""
    out = []
    for d, dirs, files in os.walk(REPO):
        rel = os.path.relpath(d, REPO)
        dirs[:] = sorted(x for x in dirs if x not in SKIP_MD and not (rel == '.' and x.startswith('vga-')))
        out += [os.path.join(d, f) for f in sorted(files) if f.endswith('.md')]
    return out


def check_paths(err: list[str]) -> None:
    """Every .inc path named in the ROM sources, our Markdown files and the tests exists."""
    named = [os.path.join(ROM, p) for p in sources()] + [f for f in md_files() if not f.endswith(PLAN)]
    named += [os.path.join(REPO, 'src', 'emu', f) for f in os.listdir(os.path.join(REPO, 'src', 'emu')) if f.endswith('.py')]
    named += [os.path.join(ROM, f) for f in os.listdir(ROM) if f.endswith('.py')]
    for f in named:
        for n, line in enumerate(open(f, encoding='utf-8', errors='replace'), 1):
            for m in INC_PATH.finditer(line):
                p = m.group(1)
                if '/' not in p or p in PLANNED:
                    continue                             # a bare name: the file's own folder or a -i one
                bases = (REPO, ROM, os.path.join(REPO, 'src', 'tools'), os.path.dirname(f))
                if not any(os.path.exists(os.path.normpath(os.path.join(b, p))) for b in bases):
                    err.append('%s:%d: names %s, which does not exist' % (os.path.relpath(f, REPO), n, p))


def report(src: dict[str, list[str]], layers: dict[str, str]) -> None:
    """Where each capability is tested, and the files still mixed."""
    py = {f: open(os.path.join(ROM, f)).read().split('\n') for f in os.listdir(ROM) if f.endswith('.py') and f != 'layers.py'}
    for cap in chips.CAPS:
        at = ['%s:%d' % (p, n) for p, lines in src.items() for n, line in enumerate(lines, 1)
              if re.match(r'\s*%(?:if|elif)\b', line) and re.search(r'\b%s\b' % cap, line)]
        at += ['%s:%d' % (p, n) for p, lines in py.items() for n, line in enumerate(lines, 1)
               if re.search(r"has\(['\"]%s['\"]\)" % cap, line)]
        print('layers.py: %-16s tested at %s' % (cap, ', '.join(at) or '-'))
    mixed = sorted(p for p, l in layers.items() if l == MIXED)
    print('layers.py: %d files still mixed: %s' % (len(mixed), ', '.join(mixed) or '-'))


def main() -> int:
    src = sources()
    layers: dict[str, str] = {}
    err: list[str] = []
    check_layers(src, layers, err)
    check_code(src, layers, err)
    check_hooks(src, layers, err)
    check_paths(err)
    report(src, layers)
    for e in err:
        print('layers.py: ' + e)
    print('layers.py: %s' % ('%d problems' % len(err) if err else 'the layers hold'))
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main())
