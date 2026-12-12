#!/usr/bin/env python3
"""The mechanical part of a cleanroom import (SKILL.md in this folder): bring the docs/ of a new
cleanroom export into cleanroom-facts/s3, take its datasheets under their new names and its
MANIFEST.txt as it is, check the links and list what else changed.

Usage, at the top of the import worktree:
    python3 .claude/skills/cleanroom-import/import_export.py [--export ../cleanroom-export]
        [--base HEAD~1] [--new HEAD] [--dry-run]

For each docs/ file the export changed between --base and --new, both export versions are first
turned into our layout (convert: links one directory deeper, display paths under
docs/cleanroom-facts/s3/), then merged into our file with `git merge-file`, so our own edits stay
and the export's new text gets our links. A file the export added is written converted. Conflicts
are left in the file with ours/base/theirs markers and listed at the end.
"""
import argparse
import filecmp
import os
import re
import shutil
import subprocess
import sys
import tempfile

FACTS = 'cleanroom-facts/s3'
# export docs/ paths that are not docs/<x> -> cleanroom-facts/s3/<x>; None: report only, never merge
SPECIAL: dict[str, str | None] = {
    'docs/poc-rom.md': FACTS + '/86c764-rom.md',
    'docs/cleanroom/clean-room-process.md': None,   # our cleanroom-process.md has its own text
}
DISPLAY = ('clean-room.md', 'chip-rules.md', 'bios-rules.md', 'poc-rom.md', 'cleanroom/')
MAIN_CHECKOUT = os.path.expanduser('~/devel/rein/vga')    # standards/ files not tracked in git
# datasheets of the export we never take (owner, 12 December 2026): the ViRGE books, and the HTML
# conversion of the Trio64V+ book (its markdown copy is the one we read)
IGNORED_DATASHEET = re.compile(r'(?i)virge|/db019-|/vx-integrated-|/db018-a-.*\.pdf\.html$')


def git(repo: str, *args: str) -> str:
    """Run git in repo and return its output."""
    return subprocess.run(['git', '-C', repo, *args], check=True, capture_output=True,
                          text=True).stdout


def show(repo: str, rev: str, path: str) -> str:
    """The text of path at rev in repo."""
    return git(repo, 'show', '%s:%s' % (rev, path))


def convert(text: str, depth: int) -> str:
    """An export docs/ text in our layout. depth: the directories below docs/ (docs/x.md is 0).
    A relative link that leaves docs/ (depth + 1 times ..) gets one .. more; display paths
    `docs/x` become `docs/cleanroom-facts/s3/x`, as the earlier imports wrote them."""
    up = '../' * (depth + 1)

    def link(m: re.Match[str]) -> str:
        target = m.group(1)
        if target.startswith(up) and not target.startswith(up + '../') \
                and not target[len(up):].startswith('docs/'):
            target = '../' + target.rstrip('/')    # our copies link directories without the slash
        return '](' + target + ')'

    text = re.sub(r'\]\(([^)\s]+)\)', link, text)
    for name in DISPLAY:
        text = text.replace('`docs/' + name, '`docs/cleanroom-facts/s3/' + name)
    return text


def ours_path(export_path: str) -> str | None:
    """Where an export docs/ file lives here, or None for one that is reported only."""
    if export_path in SPECIAL:
        return SPECIAL[export_path]
    return FACTS + '/' + export_path[len('docs/'):]


def changed(export: str, base: str, new: str, prefix: str) -> list[tuple[str, str, str]]:
    """(status, old path, new path) of every file under prefix the export changed."""
    out = []
    for line in git(export, 'diff', '--name-status', '-M', base, new, '--', prefix).splitlines():
        parts = line.split('\t')
        status = parts[0][0]
        out.append((status, parts[1], parts[-1]))
    return out


def merge_docs(export: str, base: str, new: str, dry: bool) -> list[str]:
    """Merge every changed docs/ file; returns the files left with conflicts."""
    conflicts = []
    tmp = tempfile.mkdtemp(prefix='cleanroom-import-')
    for status, old, path in changed(export, base, new, 'docs'):
        target = ours_path(path)
        if target is None:
            print('report only (not merged): %s %s' % (status, path))
            continue
        depth = path.count('/') - 1
        if status == 'D':
            print('deleted in the export, kept here: %s' % target)
            continue
        theirs = convert(show(export, new, path), depth)
        print('%s %s -> %s' % (status, path, target))
        if dry:
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if status == 'A' or not os.path.exists(target):
            with open(target, 'w', encoding='utf-8') as f:
                f.write(theirs)
            continue
        b, t = os.path.join(tmp, 'base'), os.path.join(tmp, 'theirs')
        with open(b, 'w', encoding='utf-8') as f:
            f.write(convert(show(export, base, old), old.count('/') - 1))
        with open(t, 'w', encoding='utf-8') as f:
            f.write(theirs)
        r = subprocess.run(['git', 'merge-file', '-L', 'ours', '-L', 'base', '-L', 'theirs',
                            target, b, t])
        if r.returncode:
            conflicts.append('%s (%d)' % (target, r.returncode))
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
    for top in (FACTS, 'return'):
        for root, _, files in os.walk(top):
            for name in files:
                if not name.endswith('.md'):
                    continue
                p = os.path.join(root, name)
                with open(p, encoding='utf-8') as f:
                    text = f.read()
                for m in re.finditer(r'\]\(([^)\s]+)\)', text):
                    target = m.group(1).split('#')[0]
                    if not target or '://' in target or target.startswith('mailto:'):
                        continue
                    q = os.path.normpath(os.path.join(root, target))
                    if not os.path.exists(q) and not os.path.exists(os.path.join(MAIN_CHECKOUT, q)):
                        bad.append('%s: %s' % (p, target))
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--export', default='../cleanroom-export')
    ap.add_argument('--base', default='HEAD~1', help='the export commit of the previous import')
    ap.add_argument('--new', default='HEAD', help='the export commit to import')
    ap.add_argument('--dry-run', action='store_true', help='list what would change, change nothing')
    a = ap.parse_args()
    if not os.path.isdir(FACTS):
        print('run at the top of the vga worktree', file=sys.stderr)
        return 2
    conflicts = merge_docs(a.export, a.base, a.new, a.dry_run)
    renamed = take_datasheets(a.export, a.base, a.new, a.dry_run)
    take_manifest(a.export, a.new, a.dry_run)
    old_name_refs(renamed)
    for status, _, path in changed(a.export, a.base, a.new, 'src'):
        print('src changed in the export (tool port?): %s %s' % (status, path))
    for status, _, path in changed(a.export, a.base, a.new, 'standards'):
        print('standards changed in the export: %s %s' % (status, path))
    bad = [] if a.dry_run else broken_links()
    for line in bad:
        print('broken link: ' + line)
    for c in conflicts:
        print('CONFLICT: ' + c)
    return 1 if conflicts or bad else 0


if __name__ == '__main__':
    sys.exit(main())
