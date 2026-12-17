#!/usr/bin/env python3
"""The mechanical part of a cleanroom import (SKILL.md in this folder): bring the docs/ and docs-s3/
of a new cleanroom export into cleanroom-facts/common and cleanroom-facts/s3, take its datasheets
under their new names and its MANIFEST.txt as it is, check the links and list what else changed.

Usage, at the top of the import worktree:
    python3 .claude/skills/cleanroom-import/import_export.py [--export ../cleanroom-export]
        [--base HEAD~1] [--new HEAD] [--dry-run]

The export keeps the general rules in docs/ and those of the S3 Trio64 family in docs-s3/ (split on
12 December 2026). Here docs/<x> is cleanroom-facts/common/<x> and docs-s3/<x> is
cleanroom-facts/s3/<x>. For each file of those two trees the export changed between --base and --new,
both export versions are first turned into our layout (convert: every relative link resolved to the
file it names and written again from our copy's place; display paths `docs/x` and `docs-s3/x` of files
the export holds become `cleanroom-facts/common/x` and `cleanroom-facts/s3/x`), then merged into our
file with `git merge-file`, so our own edits stay and the export's new text gets our links. A file the
export added is written converted. A file the export moved from docs/ to docs-s3/ (moved()) is merged
from its old place. Conflicts are left in the file with ours/base/theirs markers and listed at the end.
"""
import argparse
import filecmp
import os
import re
import shutil
import subprocess
import sys
import tempfile

COMMON = 'cleanroom-facts/common'
S3 = 'cleanroom-facts/s3'
TREES = (('docs/', COMMON + '/'), ('docs-s3/', S3 + '/'))
# export paths that are not <tree>/<x> -> <ours>/<x>; None: report only, never merge
SPECIAL: dict[str, str | None] = {
    'docs/poc-rom.md': S3 + '/86c764-rom.md',     # the 86C764 card's PoC ROM notes (owner, 17 Dec 2026)
    'docs/cleanroom/clean-room-process.md': None,   # our cleanroom-process.md has its own text
}
# where a link to a report-only file points here
LINK_TARGET = {'docs/cleanroom/clean-room-process.md': 'cleanroom-process.md'}
MAIN_CHECKOUT = os.path.expanduser('~/devel/rein/vga')    # standards/ files not tracked in git
# datasheets of the export we never take (owner, 12 December 2026): the ViRGE books, and the HTML
# conversion of the Trio64V+ book (its markdown copy is the one we read)
IGNORED_DATASHEET = re.compile(r'(?i)virge|/db019-|/vx-integrated-|/db018-a-.*\.pdf\.html$')
LINK = re.compile(r'\]\(([^)\s]+)\)')
DISPLAY = re.compile(r'`(docs(?:-s3)?/[^`\s]*)`')


def git(repo: str, *args: str) -> str:
    """Run git in repo and return its output."""
    return subprocess.run(['git', '-C', repo, *args], check=True, capture_output=True,
                          text=True).stdout


def show(repo: str, rev: str, path: str) -> str:
    """The text of path at rev in repo."""
    return git(repo, 'show', '%s:%s' % (rev, path))


def manifest_files(export: str, rev: str) -> set[str]:
    """The files the export's MANIFEST.txt at rev lists (the indented paths of its file list)."""
    out = set()
    for line in show(export, rev, 'MANIFEST.txt').splitlines():
        m = re.match(r'  (\S+)$', line)
        if m and '/' in m.group(1):
            out.add(m.group(1))
    return out


def moved(export: str, base: str, new: str) -> dict[str, str]:
    """The docs/ files of the base export that the new one lists under docs-s3/ only (the split of
    12 December 2026 moved chip-rules.md and the S3 primary extracts): old path -> new path."""
    old, cur = manifest_files(export, base), manifest_files(export, new)
    out = {}
    for p in old:
        if p.startswith('docs/') and p not in cur and 'docs-s3/' + p[5:] in cur:
            out[p] = 'docs-s3/' + p[5:]
    return out


def ours_path(export_path: str, mv: dict[str, str] | None = None) -> str | None:
    """Where an export file (or directory, without its slash) lives here, or None for one that is
    reported only. Paths outside docs/ and docs-s3/ are the same here."""
    p = (mv or {}).get(export_path, export_path)
    if p in SPECIAL:
        return SPECIAL[p]
    for tree, here in TREES:
        if p == tree[:-1]:
            return here[:-1]
        if p.startswith(tree):
            return here + p[len(tree):]
    return p


class Layout:
    """How the export's paths read here: the files the new export holds (for the display paths) and
    the files it moved."""

    def __init__(self, exported: set[str], mv: dict[str, str]) -> None:
        self.exported = exported
        self.dirs = set()
        for p in exported:
            while '/' in p:
                p = os.path.dirname(p)
                self.dirs.add(p)
        self.mv = mv

    def known(self, p: str) -> bool:
        """Does the export (as of the new commit) hold this file or directory?"""
        p = self.mv.get(p.rstrip('/'), p.rstrip('/'))
        return p in self.exported or p in self.dirs

    def target(self, p: str) -> str:
        """Our path for the export path p (a link target)."""
        p = p.rstrip('/')
        if p in LINK_TARGET:
            return LINK_TARGET[p]
        return ours_path(p, self.mv) or p

    def convert(self, text: str, src: str, dest: str) -> str:
        """An export text in our layout. src: its path in the export, dest: its path here. Every
        relative link is resolved from src, mapped, and written relative to dest (a trailing slash
        kept); a display path `docs/x` or `docs-s3/x` of a file the export holds becomes our path."""
        def link(m: re.Match[str]) -> str:
            target = m.group(1)
            if '://' in target or target.startswith(('#', 'mailto:')):
                return m.group(0)
            path, sep, anchor = target.partition('#')
            resolved = os.path.normpath(os.path.join(os.path.dirname(src), path))
            if not path or resolved.startswith('..'):
                return m.group(0)
            rel = os.path.relpath(self.target(resolved), os.path.dirname(dest))
            return '](' + rel + ('/' if path.endswith('/') else '') + sep + anchor + ')'

        def display(m: re.Match[str]) -> str:
            p = m.group(1)
            if not self.known(p):
                return m.group(0)
            return '`' + self.target(p) + ('/' if p.endswith('/') else '') + '`'

        return DISPLAY.sub(display, LINK.sub(link, text))


def changed(export: str, base: str, new: str, *prefixes: str) -> list[tuple[str, str, str]]:
    """(status, old path, new path) of every file under the prefixes the export changed."""
    out = []
    for line in git(export, 'diff', '--name-status', '-M', base, new, '--', *prefixes).splitlines():
        parts = line.split('\t')
        out.append((parts[0][0], parts[1], parts[-1]))
    return out


def merge_one(export: str, revs: tuple[str, str], lay: Layout, old: str, path: str,
              target: str) -> int:
    """Merge one changed export file into target (old: its path at the base commit, '' for a new
    file); returns git merge-file's code (0 clean, else the number of conflicts)."""
    base, new = revs
    theirs = lay.convert(show(export, new, path), path, target)
    if not os.path.exists(target):
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'w', encoding='utf-8') as f:
            f.write(theirs)
        return 0
    tmp = tempfile.mkdtemp(prefix='cleanroom-import-')
    b, t = os.path.join(tmp, 'base'), os.path.join(tmp, 'theirs')
    with open(b, 'w', encoding='utf-8') as f:
        f.write(lay.convert(show(export, base, old), old, target) if old else '')
    with open(t, 'w', encoding='utf-8') as f:
        f.write(theirs)
    return subprocess.run(['git', 'merge-file', '-L', 'ours', '-L', 'base', '-L', 'theirs',
                           target, b, t]).returncode


def merge_docs(export: str, revs: tuple[str, str], lay: Layout, dry: bool) -> list[str]:
    """Merge every changed docs/ and docs-s3/ file; returns the files left with conflicts."""
    conflicts = []
    back = {v: k for k, v in lay.mv.items()}
    for status, old, path in changed(export, revs[0], revs[1], 'docs', 'docs-s3'):
        target = ours_path(path)
        if target is None:
            print('report only (not merged): %s %s' % (status, path))
            continue
        if status == 'D':
            print('deleted in the export, kept here: %s' % target)
            continue
        if status == 'A' and path in back:
            old, status = back[path], 'M'       # moved from docs/ by the split: merge from there
        elif status == 'A':
            old = ''
        print('%s %s -> %s' % (status, path, target))
        if dry:
            continue
        r = merge_one(export, revs, lay, old, path, target)
        if r:
            conflicts.append('%s (%d)' % (target, r))
    return conflicts


def take_datasheets(export: str, base: str, new: str, dry: bool) -> list[tuple[str, str]]:
    """Datasheets: a rename is done here with git mv when our file has the old name and the same
    bytes, a new file is copied in. Returns the (old, new) names renamed, for the reference check."""
    renamed = []
    for status, old, path in changed(export, base, new, 'datasheets'):
        if IGNORED_DATASHEET.search(path):
            print('ignored datasheet: %s' % path)
            continue
        src = os.path.join(export, path)
        if status != 'D' and os.path.exists(path) and filecmp.cmp(path, src, shallow=False):
            print('already here: %s' % path)
        elif status == 'R' and os.path.exists(old) and filecmp.cmp(old, src, shallow=False):
            print('rename %s -> %s' % (old, path))
            renamed.append((old, path))
            if not dry:
                git('.', 'mv', old, path)
        elif status == 'A' and not os.path.exists(path):
            print('add %s' % path)
            if not dry:
                shutil.copyfile(src, path)
                git('.', 'add', path)
        else:
            print('datasheet left to do by hand: %s %s -> %s' % (status, old, path))
    return renamed


def take_manifest(export: str, new: str, dry: bool) -> None:
    """MANIFEST.txt at the top: the export's latest, unmodified (owner, 12 December 2026)."""
    text = show(export, new, 'MANIFEST.txt')
    with open('MANIFEST.txt', encoding='utf-8') as f:
        same = f.read() == text
    print('MANIFEST.txt %s' % ('unchanged' if same else 'replaced by the export\'s'))
    if not dry and not same:
        with open('MANIFEST.txt', 'w', encoding='utf-8') as f:
            f.write(text)


def old_name_refs(renamed: list[tuple[str, str]]) -> None:
    """Every line that still names a renamed datasheet. The name is searched by its first 20
    characters, as a comment may break it across lines. MANIFEST.txt is the dirty side's, and the
    markdown copies keep the old names: both are left out."""
    for old, _ in renamed:
        stem = os.path.basename(old)[:20]
        hits = subprocess.run(['git', 'grep', '-n', '-F', stem], capture_output=True,
                              text=True).stdout.splitlines()
        for h in hits:
            if not h.startswith('MANIFEST.txt:') and 'markdown/' not in h:
                print('still names %s: %s' % (stem, h[:160]))


def broken_links() -> list[str]:
    """Relative links in cleanroom-facts/ and return/ whose target exists neither here nor in the
    main checkout (standards/ files that git does not track)."""
    bad = []
    for top in ('cleanroom-facts', 'return'):
        for root, _, files in os.walk(top):
            for name in files:
                if not name.endswith('.md'):
                    continue
                p = os.path.join(root, name)
                with open(p, encoding='utf-8') as f:
                    text = f.read()
                for m in LINK.finditer(text):
                    target = m.group(1).split('#')[0]
                    if not target or '://' in target or target.startswith('mailto:'):
                        continue
                    q = os.path.normpath(os.path.join(root, target))
                    if not os.path.exists(q) and not os.path.exists(os.path.join(MAIN_CHECKOUT, q)):
                        bad.append('%s: %s' % (p, target))
    return bad


def report_other(export: str, base: str, new: str) -> None:
    """What the export changed outside docs/, docs-s3/ and datasheets/: the tools and the emulator
    (a port to consider), standards/ and anything else (results/, the Makefile, README.md)."""
    for status, _, path in changed(export, base, new, '.'):
        if path.startswith(('docs/', 'docs-s3/', 'datasheets/')) or path == 'MANIFEST.txt':
            continue
        if path.startswith('src/'):
            print('src changed in the export (tool port?): %s %s' % (status, path))
        elif path.startswith('standards/'):
            print('standards changed in the export: %s %s' % (status, path))
        else:
            print('other change in the export: %s %s' % (status, path))


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or '').splitlines()[0])
    ap.add_argument('--export', default='../cleanroom-export')
    ap.add_argument('--base', default='HEAD~1', help='the export commit of the previous import')
    ap.add_argument('--new', default='HEAD', help='the export commit to import')
    ap.add_argument('--dry-run', action='store_true', help='list what would change, change nothing')
    a = ap.parse_args()
    if not os.path.isdir(S3) or not os.path.isdir(COMMON):
        print('run at the top of the vga worktree', file=sys.stderr)
        return 2
    lay = Layout(manifest_files(a.export, a.new), moved(a.export, a.base, a.new))
    conflicts = merge_docs(a.export, (a.base, a.new), lay, a.dry_run)
    renamed = take_datasheets(a.export, a.base, a.new, a.dry_run)
    take_manifest(a.export, a.new, a.dry_run)
    old_name_refs(renamed)
    report_other(a.export, a.base, a.new)
    bad = [] if a.dry_run else broken_links()
    for line in bad:
        print('broken link: ' + line)
    for c in conflicts:
        print('CONFLICT: ' + c)
    return 1 if conflicts or bad else 0


if __name__ == '__main__':
    sys.exit(main())
