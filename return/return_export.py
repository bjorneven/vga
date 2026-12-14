#!/usr/bin/env python3
"""return_export.py - the return export: what the clean side sends back to the dirty side.

    make return-export DIR=<folder> [ROMDIR=<folder>] [CARDLOGS=<folder>] [QUESTIONS=<file>] [ALLOW_MODIFIED=1]
    python3 return/return_export.py --dir <folder> --romdir <folder> [--cardlogs <folder>]
                                    [--questions <file>] [--allow-modified] [--nasm PATH] ...

Implements the specification in cleanroom-facts/s3/cleanroom/return-export.md (requirements RX-1 to
RX-21; the IDs below are its). The export carries outputs and questions only: the ROM images, their
build record, the emulator test output, the card logs and the questions file. It never carries
the ROM's source.

The export carries every ROM image of the clean build: each *.vbi in --romdir (make return-export:
build/video/rein, 86c764_m50.vbi, 86c764_m55.vbi, 86c765_m50.vbi and 86c765_m55.vbi, built first), where
RX-3 names one ROM=<image>; the chip and the memory clock of each image are in its name,
86c<chip>_<speed>.vbi (build.py --chip and --speed).

The command
- reads the commit (HEAD) and refuses a working tree with modified tracked files (exit code 2)
  unless --allow-modified, which makes a trial export that says so in its manifest (RX-2);
- builds each ROM image again from the committed source (git archive HEAD) in a temporary folder
  and requires the image given to be identical, byte for byte (RX-6, RX-15);
- runs the emulator tests there on each image, with the emulator's model of its chip, and keeps
  their output in logs/emu/<image>/ (RX-9);
- copies the card run folders, each with its RUN.txt naming one of the images (RX-8), and the
  questions file (RX-10);
- checks the export: allowed files only (RX-14), no source line (RX-16), no path, user or host
  name of this machine (RX-17), the questions' format and no code in them (RX-18, RX-19);
- writes MANIFEST.txt (RX-11) and <folder>.zip, the file that is handed over (RX-1);
- tags the commit return-export-<date>-<n> (RX-13), not for a trial export.

Exit code 0 when the export is written and every check passed, 1 when a check failed (the folder
and the archive are then removed), 2 for a usage error (RX-4).

The build and the emulator tests default to this repository's (make vbios and
src/emu/rom_test.py, src/emu/tests.py -t clean); --build-cmd and --emu-cmd replace them, which the
tests of the exporter (return/test_return_export.py) use on small fixture repositories.
"""
from __future__ import annotations

import argparse
import datetime
import getpass
import hashlib
import io
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from typing import NamedTuple

# the build: placeholders {nasm} {fonts} {out} {sha8} {pad} {ids}, run in the committed tree;
# {sha8} is the last commit that changed src/rom (the sign-on's commit, build.py), not the export's
DEFAULT_BUILD = ('python3 src/rom/build.py --nasm {nasm} --fonts {fonts} -o {out} --sha {sha8}'
                 ' --pad {pad}{ids}')
# the images in --romdir, and the chip in the name the build gives one (build.py --chip, the
# Makefile's build/video/rein/86c<chip>_<speed>.vbi; a name without _<speed> is the default MCLK)
ROM_EXT = '.vbi'
ROM_NAME = re.compile(r'86c(\d+)(?:_(m\d+))?\.vbi', re.I)
# the emulator tests: NAME=command, placeholders {nasm} {rom} {logs} {jobs} {chip} (the emulator's model:
# 764p for the 86c764_* images, 765 for 86c765_*); output to logs/emu/<image>/NAME.txt,
# the files the command writes to {logs} to logs/emu/<image>/NAME/ (<image>: 86c764_m55 for 86c764_m55.vbi)
DEFAULT_EMU = [
    'rom_test=python3 src/emu/rom_test.py {rom} --chip {chip}',
    'tests=make -s tools NASM={nasm} && python3 src/emu/tests.py --nasm {nasm} --rom {rom} --chip {chip}'
    ' --build build -t clean -j {jobs} --logs {logs}',
]
DEFAULT_QUESTIONS = os.path.join('return', 'dirty-side-questions.md')

TEXT_EXT = ('.txt', '.log', '.dbg', '.md')
RUN_KEYS = ('Date', 'Card', 'Monitor', 'ROM SHA-256', 'Command')
Q_FIELDS = ('Milestone', 'Rules', 'Question', 'Observed', 'Tried', 'Wanted')
# a rule ID in the Rules field: a prefix, any further hyphenated parts and dotted numbers, then -n
# (MODE-135, B12.35-4, T64-ID-1, V2-PCI-1; issue #108), and the qualifier in brackets some rows of
# part B carry, a row of its own ("MODE-102 (all modes)", spec-b-modeset.md; issue #206); a letter
# after the number (POST-36c), a range of rows ("B06-5 to B06-8") and any text in the qualifier
# ("MODE-145 (SRA in a mode set)"; issue #261)
RULE_ONE = r'[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)*(?:\.[A-Z0-9]+)*-\d+[a-z]?'
RULE_ID = r'%s(?: to %s)?(?: \([^()\n]+\))?' % (RULE_ONE, RULE_ONE)
MIN_LINE = 20                     # RX-16: lines this long or longer are compared
# RX-18: an instruction with a register or memory first operand ("mov al, 3", "out dx, al")
ASM = re.compile(r'\b(?:mov|movzx|movsx|out|in|push|pop|xor|and|or|add|adc|sub|sbb|cmp|test|shl|shr'
                 r'|sar|rol|ror|lea|les|lds|xchg|inc|dec|neg|not|mul|imul|div|idiv)\s+'
                 r'(?:e?[abcd]x|[abcd][lh]|e?[sd]i|e?[sb]p|[cdefgs]s|(?:byte|word|dword)?\s*\[[^\]]*\])'
                 r'\s*(?:,|$)', re.I | re.M)
# RX-17: an absolute path of this machine (the repository's own path is <repo> by then)
UNIX_PATH = re.compile(r'(?<![\w<>.~/\\-])/(?:[\w.+-]+/)+[\w.+-]*')
WIN_HOME = re.compile(r'\b[A-Za-z]:\\(?:Users|Documents and Settings)\\', re.I)


class CheckFailed(Exception):
    """A check of RX-8, RX-14 to RX-18: exit code 1, nothing handed over."""


class Usage(Exception):
    """A usage error: exit code 2."""


class Image(NamedTuple):
    """A ROM image of --romdir: its path, its file name, its chip (None: not a name the build
    gives, which only a --build-cmd export takes) and the speed in its name (build.py --speed;
    None: none in the name)."""
    path: str
    name: str
    chip: str | None
    speed: str | None = None


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 16), b''):
            h.update(block)
    return h.hexdigest()


def git(repo: str, *args: str) -> str:
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def read_text(path: str) -> str:
    """A text file as the DOS tools or the emulator wrote it: UTF-8, else code page 437."""
    with open(path, 'rb') as f:
        data = f.read()
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return data.decode('cp437')


def run(cmd: str, cwd: str, out: str | None = None, tmp: str | None = None) -> tuple[int, str]:
    """Run a shell command in cwd; its output (stdout and stderr) to out if given. With tmp, the
    command's temporary files go there (TMPDIR), inside the tree, so that their paths in its
    output become <repo> (RX-17) like the others."""
    env = None
    if tmp:
        os.makedirs(tmp, exist_ok=True)
        env = dict(os.environ, TMPDIR=tmp, TMP=tmp, TEMP=tmp)
    r = subprocess.run(['bash', '-c', cmd], cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, env=env)
    text = r.stdout.decode('utf-8', 'replace')
    if out:
        with open(out, 'w') as f:
            f.write(text)
    return r.returncode, text


def fill(template: str, **values: str) -> str:
    return template.format(**{k: shlex.quote(v) if k != 'ids' else v for k, v in values.items()})


def unpack_commit(repo: str, commit: str, dest: str) -> None:
    """The committed tree (git archive), not the working tree."""
    data = subprocess.run(['git', '-C', repo, 'archive', '--format=tar', commit],
                          capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(dest, filter='data')


# --- the parts of the export -------------------------------------------------------------------

def rom_commit(repo: str, commit: str) -> str:
    """The last commit at or before commit that changed src/rom: the one the sign-on names
    (build.py), so a commit outside src/rom leaves the image as it was (issue #34)."""
    return git(repo, 'log', '-1', '--format=%H', commit, '--', 'src/rom') or commit


def build_image(a: argparse.Namespace, tree: str, export: str, source: str, image: Image) -> list[str]:
    """RX-5, RX-6, RX-7, RX-15: one image as given, its fresh build compared, its BUILD.txt lines."""
    out_rel = os.path.join('build', 'video', 'rein', image.name) if a.build_cmd is None \
        else os.path.join('build', 'return-export-rebuild', image.name)
    ids = ''.join(' --%s %s' % (k, shlex.quote(v)) for k, v in
                  (('chip', image.chip), ('vendor', a.vendor), ('device', a.device),
                   ('speed', image.speed), ('mclk', None if image.speed else a.mclk)) if v)
    values = dict(nasm=a.nasm, fonts=os.path.abspath(a.fonts), out=out_rel, sha8=source[:8],
                  pad=str(a.pad), ids=ids)
    template = a.build_cmd if a.build_cmd is not None else DEFAULT_BUILD
    cmd = fill(template, **values)
    os.makedirs(os.path.join(tree, os.path.dirname(out_rel)), exist_ok=True)
    code, output = run(cmd, tree, tmp=os.path.join(tree, 'build', 'return-export', 'tmp'))
    if code:
        raise CheckFailed('RX-15: the build of %s failed (exit code %d):\n%s'
                          % (image.name, code, output))
    with open(image.path, 'rb') as f:
        given = f.read()
    with open(os.path.join(tree, out_rel), 'rb') as f:
        built = f.read()
    if given != built:
        first = next((i for i, (x, y) in enumerate(zip(given, built)) if x != y),
                     min(len(given), len(built)))
        raise CheckFailed('RX-15: %s is not the image commit %s builds (%d and %d bytes, first'
                          ' difference at offset %Xh)' % (image.path, source[:8], len(given),
                                                          len(built), first))
    shutil.copyfile(image.path, os.path.join(export, 'rom', image.name))
    lines = ['Image: %s, %d bytes, SHA-256 %s' % (image.name, len(given), hashlib.sha256(given).hexdigest()),
             '  Build command: %s' % cmd,
             '  Rebuild: the image is identical to a fresh build of the commit (RX-15)',
             '  Build result:']
    return lines + ['    ' + line for line in output.splitlines() if line.strip()]


def build_rom(a: argparse.Namespace, tree: str, export: str, commit: str) -> None:
    """RX-5 to RX-7, RX-15: every image of --romdir in rom/, and rom/BUILD.txt for them all."""
    source = rom_commit(a.repo, commit)
    os.makedirs(os.path.join(export, 'rom'))
    _, nasm_version = run('%s -v' % shlex.quote(a.nasm), tree)
    lines = [
        'Clean commit: %s' % commit,
        'ROM source commit: %s (the last commit that changed src/rom, named in the sign-on)' % source,
        'Assembler: %s' % (nasm_version.strip() or 'unknown'),
    ]
    if a.build_cmd is None:
        lines.append('Fonts (build input, %s):' % os.path.relpath(a.fonts, a.repo))
        for name in sorted(os.listdir(a.fonts)):
            p = os.path.join(a.fonts, name)
            if os.path.isfile(p):
                lines.append('  %s %d bytes SHA-256 %s' % (name, os.path.getsize(p), sha256(p)))
    for image in a.images:
        lines += build_image(a, tree, export, source, image)
    with open(os.path.join(export, 'rom', 'BUILD.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


def emu_tests(a: argparse.Namespace, tree: str, export: str) -> list[str]:
    """RX-9: run the emulator tests on each image; their output and the files they write, in
    logs/emu/<image>/."""
    summary = []
    for image in a.images:
        stem = os.path.splitext(image.name)[0]
        rom = os.path.join(tree, 'build', 'return-export', image.name)
        os.makedirs(os.path.dirname(rom), exist_ok=True)
        shutil.copyfile(image.path, rom)
        emu_dir = os.path.join(export, 'logs', 'emu', stem)
        os.makedirs(emu_dir)
        for spec in (a.emu_cmd if a.emu_cmd is not None else DEFAULT_EMU):
            name, _, template = spec.partition('=')
            if not name or not template:
                raise Usage('--emu-cmd needs NAME=command, not %r' % spec)
            logs = os.path.join(tree, 'build', 'return-export', 'logs', stem, name)
            os.makedirs(logs, exist_ok=True)
            cmd = fill(template, nasm=a.nasm, rom=rom, logs=logs, jobs=str(os.cpu_count() or 1),
                       chip='765' if image.chip == '765' else '764p')
            code, _ = run(cmd, tree, os.path.join(emu_dir, name + '.txt'),
                          tmp=os.path.join(tree, 'build', 'return-export', 'tmp'))
            summary.append('%s %s: exit code %d' % (image.name, name, code))
            if os.listdir(logs):
                shutil.copytree(logs, os.path.join(emu_dir, name))
    return summary


def card_logs(a: argparse.Namespace, export: str, rom_shas: set[str]) -> None:
    """RX-8: each run folder as the DOS tools wrote it, with a RUN.txt naming one of the images."""
    src = a.cardlogs
    runs = [src] if os.path.isfile(os.path.join(src, 'RUN.txt')) else \
        sorted(os.path.join(src, d) for d in os.listdir(src) if os.path.isdir(os.path.join(src, d)))
    if not runs:
        raise CheckFailed('RX-8: %s has no run folder (a folder with RUN.txt)' % src)
    loose = [f for f in os.listdir(src) if os.path.isfile(os.path.join(src, f))] if runs[0] != src else []
    if loose:
        raise CheckFailed('RX-8: files outside a run folder in %s: %s' % (src, ', '.join(sorted(loose))))
    for run_dir in runs:
        name = os.path.basename(os.path.normpath(run_dir))
        run_txt = os.path.join(run_dir, 'RUN.txt')
        if not os.path.isfile(run_txt):
            raise CheckFailed('RX-8: run folder %s has no RUN.txt' % name)
        fields = {}
        for line in read_text(run_txt).splitlines():
            key, sep, value = line.partition(':')
            if sep:
                fields[key.strip()] = value.strip()
        missing = [k for k in RUN_KEYS if not fields.get(k)]
        if missing:
            raise CheckFailed('RX-8: %s/RUN.txt lacks %s' % (name, ', '.join(missing)))
        if fields['ROM SHA-256'].lower() not in rom_shas:
            raise CheckFailed('RX-8: run %s was made with ROM SHA-256 %s, not an exported image (%s)'
                              % (name, fields['ROM SHA-256'], ', '.join(sorted(rom_shas))))
        dest = os.path.join(export, 'logs', 'card', name)
        for root, _, files in os.walk(run_dir):
            for f in files:
                if f.lower().endswith('.zip'):
                    print('return_export: %s: the archive is not exported, its unpacked files are'
                          % os.path.join(name, os.path.relpath(os.path.join(root, f), run_dir)))
                    continue
                rel = os.path.relpath(os.path.join(root, f), run_dir)
                os.makedirs(os.path.dirname(os.path.join(dest, rel)), exist_ok=True)
                shutil.copyfile(os.path.join(root, f), os.path.join(dest, rel))


# --- the checks --------------------------------------------------------------------------------

def export_files(export: str) -> list[str]:
    return sorted(os.path.relpath(os.path.join(r, f), export)
                  for r, _, fs in os.walk(export) for f in fs)


def check_allowed(export: str, rom_names: list[str]) -> None:
    """RX-14: every file under rom/, logs/, questions/ or MANIFEST.txt, of an allowed kind."""
    bad = []
    for rel in export_files(export):
        parts = rel.split(os.sep)
        low = parts[-1].lower()
        ok = (rel in [os.path.join('rom', n) for n in rom_names]
              or rel in (os.path.join('rom', 'BUILD.txt'), os.path.join('questions', 'QUESTIONS.md'),
                         'MANIFEST.txt')
              or (parts[0] == 'logs' and (low.endswith(TEXT_EXT[:3])
                                          or (low.startswith('vgalog') and low.endswith('.bin')))))
        if not ok:
            bad.append(rel)
    if bad:
        raise CheckFailed('RX-14: files not allowed in the export: %s' % ', '.join(bad))


def text_files(export: str) -> list[str]:
    return [rel for rel in export_files(export) if rel.lower().endswith(TEXT_EXT)]


def source_lines(tree: str, source_dirs: list[str]) -> set[str]:
    """RX-16: the lines of the ROM's source files (as committed), spaces trimmed."""
    lines = set()
    for d in source_dirs:
        for root, _, files in os.walk(os.path.join(tree, d)):
            for f in files:
                with open(os.path.join(root, f), 'rb') as fh:
                    data = fh.read()
                if b'\0' in data:
                    continue                    # a binary file (a font): no text lines
                for line in data.decode('utf-8', 'replace').splitlines():
                    line = line.strip()
                    if comparable(line):
                        lines.add(line)
    return lines


def comparable(line: str) -> bool:
    """RX-16: a line that is compared: 20 or more characters, at least one a letter or digit. A
    line of punctuation alone (a Markdown table separator, a ruler of dashes) carries nothing of
    the ROM and may occur in any document (issue #323)."""
    return len(line) >= MIN_LINE and any(c.isalnum() for c in line)


def check_no_source(export: str, lines: set[str]) -> None:
    """RX-16: no exported text line of 20 or more characters, with a letter or digit, is a whole
    source line."""
    hits = []
    for rel in text_files(export):
        for n, line in enumerate(read_text(os.path.join(export, rel)).splitlines(), 1):
            line = line.strip()
            if comparable(line) and line in lines:
                hits.append('%s:%d' % (rel, n))
    if hits:
        raise CheckFailed('RX-16: lines of the ROM source in the export: %s' % ', '.join(hits[:20]))


def scrub_and_check_paths(export: str, repo_paths: list[str]) -> None:
    """RX-17: the repository's path becomes <repo>; any other path of this machine, the user
    name or the host name fails."""
    home = os.path.expanduser('~')
    user = getpass.getuser()
    host = socket.gethostname().split('.')[0]
    words = [re.compile(r'(?<![\w-])%s(?![\w-])' % re.escape(w), re.I)
             for w in (user, host) if len(w) >= 3]
    hits = []
    for rel in text_files(export):
        path = os.path.join(export, rel)
        text = read_text(path)
        new = text
        for p in sorted(set(repo_paths), key=len, reverse=True):
            new = new.replace(p, '<repo>')
        if new != text:
            with open(path, 'w') as f:
                f.write(new)
        for n, line in enumerate(new.splitlines(), 1):
            if (home in line or UNIX_PATH.search(line) or WIN_HOME.search(line)
                    or any(w.search(line) for w in words)):
                hits.append('%s:%d' % (rel, n))
    if hits:
        raise CheckFailed('RX-17: a path, user name or host name of this machine in: %s'
                          % ', '.join(hits[:20]))


def check_questions(path: str, export: str) -> None:
    """RX-18, RX-19: one section per question, Q-<date>-<n>, every field, and no code."""
    text = read_text(path)
    errors = []
    if '```' in text or '~~~' in text:
        errors.append('a code block')
    for hit in ASM.finditer(text):
        errors.append('an instruction: %r' % hit.group(0).strip())
    sections = re.split(r'^(?=## )', text, flags=re.M)
    questions = [s for s in sections if s.startswith('## ')]
    if not questions:
        errors.append('no question (## Q-<date>-<n>)')
    exported = set(export_files(export))
    for s in questions:
        head = s.splitlines()[0][3:].strip()
        m = re.fullmatch(r'Q-(\d{4}-\d{2}-\d{2})-(\d+)', head)
        if not m:
            errors.append('a section headed %r, not Q-<date>-<n>' % head)
            continue
        try:
            datetime.date.fromisoformat(m.group(1))
        except ValueError:
            errors.append('%s: not a date' % head)
        values = {}
        for f in Q_FIELDS:
            fm = re.search(r'^\*\*%s:\*\*[ \t]*(.*?)(?=^\*\*\w+:\*\*|\Z)' % f, s, re.M | re.S)
            if not fm or not fm.group(1).strip():
                errors.append('%s: no %s field' % (head, f))
            else:
                values[f] = fm.group(1).strip()
        # Milestone: any value, but not empty (above). RX-19 lists "1-4, or later"; the project's
        # milestones run past 4 (7 is the Trio64V+), so any milestone passes (owner, 6 December 2026)
        rules = values.get('Rules', '')
        if rules and rules.lower() != 'none' and not re.fullmatch(
                r'%s(?:\s*,\s*%s)*' % (RULE_ID, RULE_ID), rules):
            errors.append('%s: Rules is %r, not rule IDs or none' % (head, rules))
        cites = re.findall(r'((?:logs|rom)/[\w./-]+):\d+', values.get('Observed', ''))
        if values.get('Observed') and not any(c in exported for c in cites):
            print('return_export: warning: %s: Observed cites no file of this export by file and'
                  ' line (RX-19)' % head)
    if errors:
        raise CheckFailed('RX-18/RX-19: %s: %s' % (os.path.basename(path), '; '.join(errors)))


def write_manifest(export: str, commit: str, trial: bool, when: str, emu: list[str]) -> None:
    """RX-11: every file with its size and SHA-256, the commit, the tree state and the time."""
    lines = ['Return export of clean commit %s' % commit,
             'Working tree: %s' % ('MODIFIED - a trial export (ALLOW_MODIFIED=1), not to be handed'
                                   ' over' if trial else 'unmodified'),
             'Made: %s UTC' % when,
             'Emulator tests: %s' % '; '.join(emu),
             '',
             'SHA-256 bytes file']
    for rel in export_files(export):
        p = os.path.join(export, rel)
        lines.append('%s %d %s' % (sha256(p), os.path.getsize(p), rel.replace(os.sep, '/')))
    with open(os.path.join(export, 'MANIFEST.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


def write_zip(export: str) -> str:
    """RX-1: one archive of the folder, <folder>.zip, next to it."""
    path = export.rstrip(os.sep) + '.zip'
    base = os.path.basename(export.rstrip(os.sep))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel in export_files(export):
            z.write(os.path.join(export, rel), os.path.join(base, rel))
    return path


def tag(repo: str, commit: str, date: str) -> str:
    """RX-13: return-export-<date>-<n>, the next free n."""
    prefix = 'return-export-%s-' % date
    taken = git(repo, 'tag', '--list', prefix + '*').split()
    n = 1 + max((int(t[len(prefix):]) for t in taken if t[len(prefix):].isdigit()), default=0)
    name = prefix + str(n)
    git(repo, 'tag', name, commit)
    return name


# --- the command -------------------------------------------------------------------------------

def parse() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description='the return export (return-export.md)')
    ap.add_argument('--dir', required=True, help='the export folder: new or empty, outside the repository')
    ap.add_argument('--romdir', required=True, help='the ROM images as built: every *%s in the folder'
                    % ROM_EXT)
    ap.add_argument('--cardlogs', help='the card runs: a run folder, or a folder of run folders')
    ap.add_argument('--questions', help='the questions file (default %s)' % DEFAULT_QUESTIONS)
    ap.add_argument('--no-questions', action='store_true', help='export no questions file')
    ap.add_argument('--allow-modified', action='store_true', help='a trial export of a modified tree')
    ap.add_argument('--nasm', default='nasm', help='NASM 3.02')
    ap.add_argument('--fonts', default=os.path.join('build', 'fonts'), help='the ROM fonts (gilfonts.py -o)')
    ap.add_argument('--vendor', help='the PCI vendor ID the image was built with (build.py --vendor)')
    ap.add_argument('--device', help='the PCI device ID the image was built with (build.py --device)')
    ap.add_argument('--mclk', help='the MCLK in MHz an image without a speed in its name was built'
                    ' with (build.py --mclk; not given: the default)')
    ap.add_argument('--pad', type=int, default=64, help='build.py --pad (default 64)')
    ap.add_argument('--build-cmd', help='the build, run in the committed tree: placeholders {nasm}'
                    ' {fonts} {out} {sha8} {pad} {ids}')
    ap.add_argument('--emu-cmd', action='append', help='NAME=command, repeatable: placeholders {nasm}'
                    ' {rom} {logs} {jobs} {chip}')
    ap.add_argument('--source', action='append', help='the ROM source folders for RX-16 (default src/rom)')
    return ap.parse_args()


def rom_images(a: argparse.Namespace) -> list[Image]:
    """The images of --romdir, each with the chip and speed its name gives (86c<chip>_<speed>.vbi)."""
    if not os.path.isdir(a.romdir):
        raise Usage('ROMDIR %s is not a folder' % a.romdir)
    images = []
    for name in sorted(os.listdir(a.romdir)):
        path = os.path.join(a.romdir, name)
        if not name.lower().endswith(ROM_EXT) or not os.path.isfile(path):
            continue
        m = ROM_NAME.fullmatch(name)
        if not m and a.build_cmd is None:
            raise Usage('%s: not a name the build gives an image (86c<chip>_<speed>%s)' % (path, ROM_EXT))
        images.append(Image(path, name, m.group(1) if m else None, m.group(2) if m else None))
    if not images:
        raise Usage('ROMDIR %s has no *%s image' % (a.romdir, ROM_EXT))
    return images


def main() -> int:
    a = parse()
    try:
        try:
            a.repo = git(os.getcwd(), 'rev-parse', '--show-toplevel')
        except subprocess.CalledProcessError:
            raise Usage('not in a git repository')
        export = os.path.abspath(a.dir)
        if os.path.commonpath([export, a.repo]) == a.repo:
            raise Usage('%s is inside the repository' % a.dir)
        if os.path.exists(export) and (not os.path.isdir(export) or os.listdir(export)):
            raise Usage('%s is not a new or empty folder' % a.dir)
        if os.path.exists(export + '.zip'):
            raise Usage('%s.zip exists already' % a.dir)
        a.images = rom_images(a)
        if a.cardlogs and not os.path.isdir(a.cardlogs):
            raise Usage('CARDLOGS %s is not a folder' % a.cardlogs)
        if not a.no_questions:
            a.questions = a.questions or os.path.join(a.repo, DEFAULT_QUESTIONS)
            if not os.path.isfile(a.questions):
                raise Usage('QUESTIONS %s not found' % a.questions)
        if a.build_cmd is None and not os.path.isdir(a.fonts):
            raise Usage('fonts folder %s not found: run make fonts first' % a.fonts)
        modified = git(a.repo, 'status', '--porcelain', '--untracked-files=no')
        if modified and not a.allow_modified:
            raise Usage('the working tree has modified tracked files (RX-2); commit them, or set'
                        ' ALLOW_MODIFIED=1 for a trial export:\n' + modified)
    except Usage as e:
        print('return_export: %s' % e, file=sys.stderr)
        return 2

    trial = bool(modified)
    commit = git(a.repo, 'rev-parse', 'HEAD')
    now = datetime.datetime.now(datetime.timezone.utc)
    created = not os.path.exists(export)
    os.makedirs(export, exist_ok=True)
    zip_path = None
    try:
        with tempfile.TemporaryDirectory(prefix='return-export-') as tree:
            unpack_commit(a.repo, commit, tree)
            build_rom(a, tree, export, commit)
            emu = emu_tests(a, tree, export)
            if a.cardlogs:
                card_logs(a, export, {sha256(i.path) for i in a.images})
            if a.questions and not a.no_questions:
                os.makedirs(os.path.join(export, 'questions'))
                shutil.copyfile(a.questions, os.path.join(export, 'questions', 'QUESTIONS.md'))
            check_allowed(export, [i.name for i in a.images])
            check_no_source(export, source_lines(tree, a.source or [os.path.join('src', 'rom')]))
            scrub_and_check_paths(export, [tree, os.path.realpath(tree), a.repo,
                                           os.path.realpath(a.repo)])
            if a.questions and not a.no_questions:
                check_questions(os.path.join(export, 'questions', 'QUESTIONS.md'), export)
        write_manifest(export, commit, trial, now.strftime('%Y-%m-%d %H:%M:%S'), emu)
        zip_path = write_zip(export)
    except (CheckFailed, Usage, subprocess.CalledProcessError, OSError) as e:
        print('return_export: %s' % e, file=sys.stderr)
        print('return_export: nothing to hand over; %s removed' % a.dir, file=sys.stderr)
        if created:
            shutil.rmtree(export, ignore_errors=True)
        else:
            for entry in os.listdir(export):
                p = os.path.join(export, entry)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        if zip_path and os.path.exists(zip_path):
            os.remove(zip_path)
        return 2 if isinstance(e, Usage) else 1

    print('return_export: %s written (%s)' % (zip_path, '; '.join(emu)))
    if trial:
        print('return_export: a TRIAL export of a modified tree: not to be handed over')
    else:
        print('return_export: commit %s tagged %s' % (commit[:8], tag(a.repo, commit, now.strftime('%Y-%m-%d'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
