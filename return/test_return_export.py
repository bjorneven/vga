#!/usr/bin/env python3
"""Tests of the return export (return_export.py), the cases of return-export.md "Tests of the
exporter", each on a small fixture repository.

    python3 -m unittest return/test_return_export.py
    make return-export-test

The fixture's "ROM" is its source file copied (the build command), alone in its ROM folder (test 10:
two images); its emulator tests (EMU) print a summary line and write one log; its fake assembler prints
a version line.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

EXPORTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'return_export.py')
RULER = '; ' + '-' * 40               # a line of punctuation: not compared by RX-16 (issue #323)
SOURCE = ('; the fixture ROM source, a line long enough to compare\n'
          'mov al, 03h            ; set the mode the fixture sets\n' + RULER + '\n')
# the stand-in for the emulator tests (DEFAULT_EMU's "tests", tests.py): a summary line and one log
EMU = 'tests=echo "1 passed, 0 failed, 0 skipped"; echo PASS > {logs}/T.LOG'
QUESTIONS = """# Questions

## Q-2026-11-22-1

**Milestone:** 1

**Rules:** POST-1, B00-7

**Question:** What must a program read in GR05 after AH=00h sets mode 0Dh?

**Observed:** GR05 = 00h (logs/emu/rom/tests.txt:1).

**Tried:** Ferraro Table 9.6.

**Wanted:** a value.
"""


def read(path: str) -> str:
    with open(path) as f:
        return f.read()


def read_bytes(path: str) -> bytes:
    with open(path, 'rb') as f:
        return f.read()


def git(repo: str, *args: str) -> None:
    subprocess.run(['git', '-C', repo, *args], check=True, capture_output=True)


class ReturnExport(unittest.TestCase):

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix='rx-test-')
        self.repo = os.path.join(self.tmp, 'repo')
        os.makedirs(os.path.join(self.repo, 'src', 'rom'))
        with open(os.path.join(self.repo, 'src', 'rom', 'rom.asm'), 'w') as f:
            f.write(SOURCE)
        with open(os.path.join(self.repo, 'questions.md'), 'w') as f:
            f.write(QUESTIONS)
        git(self.repo, 'init', '-q')
        git(self.repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '.')
        git(self.repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'fixture')
        self.romdir = os.path.join(self.tmp, 'roms')
        os.makedirs(self.romdir)
        self.rom = os.path.join(self.romdir, 'rom.vbi')
        shutil.copyfile(os.path.join(self.repo, 'src', 'rom', 'rom.asm'), self.rom)
        self.nasm = os.path.join(self.tmp, 'nasm')
        with open(self.nasm, 'w') as f:
            f.write('#!/bin/sh\necho "NASM version 3.02 (fixture)"\n')
        os.chmod(self.nasm, 0o755)
        self.out = os.path.join(self.tmp, 'out')

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def export(self, *extra: str, questions: str | None = None,
               emu: str = EMU) -> subprocess.CompletedProcess[str]:
        args = [sys.executable, EXPORTER, '--dir', self.out, '--romdir', self.romdir,
                '--nasm', self.nasm, '--build-cmd', 'cp src/rom/rom.asm {out}',
                '--emu-cmd', emu,
                '--questions', questions or os.path.join(self.repo, 'questions.md'), *extra]
        return subprocess.run(args, cwd=self.repo, capture_output=True, text=True)

    def card_run(self, log_text: str = 'VALIDATE 1.0\nMode 03h  PASS\n', rom_sha: str | None = None) -> str:
        run = os.path.join(self.tmp, 'cards', 'run1')
        os.makedirs(run)
        with open(os.path.join(run, 'RUN.txt'), 'w') as f:
            f.write('Date: 2026-11-22\nCard: fixture\nMonitor: none\nROM SHA-256: %s\n'
                    'Command: RUNTESTS\n' % (rom_sha or hashlib.sha256(read_bytes(self.rom)).hexdigest()))
        with open(os.path.join(run, 'VALIDATE.LOG'), 'w') as f:
            f.write(log_text)
        return os.path.join(self.tmp, 'cards')

    def assertExit(self, r: subprocess.CompletedProcess[str], code: int) -> None:
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)

    def test_1_committed_tree(self) -> None:
        r = self.export()
        self.assertExit(r, 0)
        manifest = read(os.path.join(self.out, 'MANIFEST.txt'))
        for rel in ('rom/rom.vbi', 'rom/BUILD.txt', 'logs/emu/rom/tests.txt', 'logs/emu/rom/tests/T.LOG',
                    'questions/QUESTIONS.md'):
            p = os.path.join(self.out, rel)
            self.assertIn(hashlib.sha256(read_bytes(p)).hexdigest() + ' ', manifest, rel)
        self.assertIn('Working tree: unmodified', manifest)
        build = read(os.path.join(self.out, 'rom', 'BUILD.txt'))
        self.assertIn('NASM version 3.02', build)
        self.assertNotIn('mov al', build)
        with zipfile.ZipFile(self.out + '.zip') as z:
            self.assertIn('out/MANIFEST.txt', z.namelist())
        tags = subprocess.run(['git', '-C', self.repo, 'tag'], capture_output=True, text=True).stdout
        self.assertRegex(tags, r'return-export-\d{4}-\d{2}-\d{2}-1')

    def test_2_modified_tree(self) -> None:
        with open(os.path.join(self.repo, 'questions.md'), 'a') as f:
            f.write('\n')
        self.assertExit(self.export(), 2)
        self.assertFalse(os.path.exists(self.out))
        r = self.export('--allow-modified')
        self.assertExit(r, 0)
        self.assertIn('trial export', read(os.path.join(self.out, 'MANIFEST.txt')))

    def test_3_rom_differs(self) -> None:
        data = bytearray(read_bytes(self.rom))
        data[5] ^= 1
        with open(self.rom, 'wb') as f:
            f.write(data)
        self.assertExit(self.export(), 1)
        self.assertFalse(os.path.exists(self.out) or os.path.exists(self.out + '.zip'))

    def test_4_assembly_file_in_card_logs(self) -> None:
        cards = self.card_run()
        shutil.copyfile(self.rom, os.path.join(cards, 'run1', 'ROM.ASM'))
        self.assertExit(self.export('--cardlogs', cards), 1)

    def test_5_source_line(self) -> None:
        self.assertExit(self.export('--cardlogs', self.card_run(
            'mov al, 03h            ; set the mode the fixture sets\n')), 1)
        shutil.rmtree(os.path.join(self.tmp, 'cards'))
        self.assertExit(self.export('--cardlogs', self.card_run(
            'Identification: reinVGA fixture identification string\n')), 0)
        shutil.rmtree(os.path.join(self.tmp, 'cards'))
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        self.assertExit(self.export('--cardlogs', self.card_run(RULER + '\n')), 0)     # issue #323

    def test_6_home_directory(self) -> None:
        home = os.path.expanduser('~')
        self.assertExit(self.export('--cardlogs', self.card_run('log at %s/x.log\n' % home)), 1)
        shutil.rmtree(os.path.join(self.tmp, 'cards'))
        r = self.export('--cardlogs', self.card_run('built in %s/build\n' % self.repo))
        self.assertExit(r, 0)
        log = read(os.path.join(self.out, 'logs', 'card', 'run1', 'VALIDATE.LOG'))
        self.assertEqual(log, 'built in <repo>/build\n')

    def test_7_other_rom_in_run(self) -> None:
        self.assertExit(self.export('--cardlogs', self.card_run(rom_sha='0' * 64)), 1)

    def test_8_question_format(self) -> None:
        bad = os.path.join(self.tmp, 'q-code.md')
        with open(bad, 'w') as f:
            f.write(QUESTIONS + '\n```\nout dx, al\n```\n')
        self.assertExit(self.export(questions=bad), 1)
        bad = os.path.join(self.tmp, 'q-rules.md')
        with open(bad, 'w') as f:
            f.write(QUESTIONS.replace('**Rules:** POST-1, B00-7\n', ''))
        self.assertExit(self.export(questions=bad), 1)
        bad = os.path.join(self.tmp, 'q-qualifier.md')      # a qualifier needs an ID before it
        with open(bad, 'w') as f:
            f.write(QUESTIONS.replace('POST-1, B00-7', 'POST-1, (all modes)'))
        self.assertExit(self.export(questions=bad), 1)
        good = os.path.join(self.tmp, 'q-chip-rules.md')    # issue #108: chip-rules IDs pass
        with open(good, 'w') as f:
            f.write(QUESTIONS.replace('POST-1, B00-7', 'T64-ID-1, VP-ID-1, V2-PCI-1, B12.35-4'))
        self.assertExit(self.export(questions=good), 0)
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        good = os.path.join(self.tmp, 'q-qualified.md')     # issue #206: a qualified row passes
        with open(good, 'w') as f:
            f.write(QUESTIONS.replace('POST-1, B00-7', 'M10F-1, MODE-102 (all modes), VBE-10'))
        self.assertExit(self.export(questions=good), 0)
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        bad = os.path.join(self.tmp, 'q-range.md')          # a range needs an ID after "to"
        with open(bad, 'w') as f:
            f.write(QUESTIONS.replace('POST-1, B00-7', 'B06-5 to 8'))
        self.assertExit(self.export(questions=bad), 1)
        good = os.path.join(self.tmp, 'q-ranges.md')        # issue #261: lettered rows, ranges
        with open(good, 'w') as f:
            f.write(QUESTIONS.replace('POST-1, B00-7', 'POST-36c, B06-5 to B06-8,\nMODE-145 (SRA in a'
                                      ' mode set)'))
        self.assertExit(self.export(questions=good), 0)
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        good = os.path.join(self.tmp, 'q-milestone.md')     # any milestone passes (owner, 6 December 2026)
        with open(good, 'w') as f:
            f.write(QUESTIONS.replace('**Milestone:** 1', '**Milestone:** 7'))
        self.assertExit(self.export(questions=good), 0)
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        bad = os.path.join(self.tmp, 'q-no-milestone.md')   # but not an empty one
        with open(bad, 'w') as f:
            f.write(QUESTIONS.replace('**Milestone:** 1', '**Milestone:**'))
        self.assertExit(self.export(questions=bad), 1)

    def test_9_commit_outside_rom_source(self) -> None:
        """Issue #34: the image names the last src/rom commit, like the sign-on (build.py), so a
        commit elsewhere leaves it the image the export builds; a src/rom commit does not."""
        def commit(path: str, text: str) -> None:
            with open(os.path.join(self.repo, path), 'a') as f:
                f.write(text)
            git(self.repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-am', path)

        def head() -> str:
            return subprocess.run(['git', '-C', self.repo, 'rev-parse', 'HEAD'],
                                  capture_output=True, text=True, check=True).stdout.strip()
        build = '(cat src/rom/rom.asm; echo {sha8}) > {out}'
        source = head()
        with open(self.rom, 'a') as f:
            f.write(source[:8] + '\n')
        commit('questions.md', '\n')
        r = self.export('--build-cmd', build)
        self.assertExit(r, 0)
        self.assertIn('ROM source commit: %s' % source, read(os.path.join(self.out, 'rom', 'BUILD.txt')))
        self.assertIn('Clean commit: %s' % head(), read(os.path.join(self.out, 'rom', 'BUILD.txt')))
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        commit(os.path.join('src', 'rom', 'rom.asm'), '; a change of the ROM source\n')
        self.assertExit(self.export('--build-cmd', build), 1)


    def test_10_every_image_of_the_rom_folder(self) -> None:
        """Every *.vbi of the ROM folder is exported, each built again with the chip and speed of its
        name (86c<chip>_<speed>.vbi) and run in the emulator with its chip's model; a card run may
        name any of them."""
        os.remove(self.rom)
        build = '(cat src/rom/rom.asm; echo chip{ids}) > {out}'
        names = ('86c764_m50', '86c764_m55', '86c764_m60', '86c765_m50', '86c765_m55', '86c765_m60')
        for name in names:
            chip, speed = name[3:].split('_')
            with open(os.path.join(self.romdir, name + '.vbi'), 'w') as f:
                f.write(SOURCE + 'chip --chip %s --speed %s\n' % (chip, speed))
        with open(os.path.join(self.romdir, 'README.txt'), 'w') as f:
            f.write('not an image\n')
        self.rom = os.path.join(self.romdir, '86c765_m55.vbi')    # the card run's image
        r = self.export('--build-cmd', build, '--cardlogs', self.card_run(),
                        questions=self.write_questions('logs/emu/86c765_m55/tests.txt:1'),
                        emu='tests=echo model {chip}')
        self.assertExit(r, 0)
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, 'rom'))),
                         [n + '.vbi' for n in names] + ['BUILD.txt'])
        for name in names:
            self.assertEqual(read(os.path.join(self.out, 'logs', 'emu', name, 'tests.txt')),
                             'model %s\n' % ('765' if name.startswith('86c765') else '764p'))
        build_txt = read(os.path.join(self.out, 'rom', 'BUILD.txt'))
        for name in names:
            self.assertIn('Image: %s.vbi' % name, build_txt)
        self.assertIn('86c765_m55.vbi tests: exit code 0', read(os.path.join(self.out, 'MANIFEST.txt')))
        shutil.rmtree(self.out)
        os.remove(self.out + '.zip')
        with open(os.path.join(self.romdir, '86c764_m50.vbi'), 'a') as f:    # one image not the build's
            f.write('x')
        self.assertExit(self.export('--build-cmd', build), 1)

    def test_11_rom_folder_names(self) -> None:
        """Without --build-cmd, an image named otherwise than 86c<chip>_<speed>.vbi, or no image at all,
        is a usage error."""
        def export() -> subprocess.CompletedProcess[str]:
            return subprocess.run([sys.executable, EXPORTER, '--dir', self.out, '--romdir', self.romdir,
                                   '--nasm', self.nasm, '--no-questions'],
                                  cwd=self.repo, capture_output=True, text=True)
        r = export()
        self.assertExit(r, 2)
        self.assertIn('86c<chip>_<speed>.vbi', r.stderr)
        os.remove(self.rom)
        r = export()
        self.assertExit(r, 2)
        self.assertIn('no *.vbi image', r.stderr)

    def write_questions(self, cite: str) -> str:
        path = os.path.join(self.tmp, 'q-cite.md')
        with open(path, 'w') as f:
            f.write(QUESTIONS.replace('logs/emu/rom/tests.txt:1', cite))
        return path


if __name__ == '__main__':
    unittest.main()
