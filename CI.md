# CI

Two GitHub Actions workflows, on Python 3.15: `build`, in [.github/workflows/build.yml](.github/workflows/build.yml),
on every pull request, and `coverage`, in [.github/workflows/coverage.yml](.github/workflows/coverage.yml),
only when started by hand ("Coverage" below). The comments in those files are the detailed
reference; this is the summary.

## When it runs

- On every pull request, and by hand (workflow_dispatch, Actions tab, "Run workflow").
- Not on a push to main. The pull request's run already built and tested the merge
  (`refs/pull/N/merge`), so a run on the merge commit would repeat the same work a minute later.
- So a commit pushed straight to main is not built or tested by CI, and neither is the code on
  main after a merge when main moved between the pull request's run and its merge. Whether a
  change goes through a pull request or straight to main is the developer's choice; the workflow
  can be started by hand on main when a run is wanted there.
- Artifacts (the ROM and tools zips) come from the pull request runs; main itself publishes none
  unless the workflow is started by hand.
- A pull request that changes only Markdown files (`*.md`) does not run it: no NASM build, no
  emulator suite. The filter is `on.pull_request.paths`: every file, then not `**.md`, then
  `fact-base/**` again (the last matching pattern wins).
- Markdown under [fact-base/](fact-base/) still runs it, because those files are inputs:
  [src/rom/vgaparm.py](src/rom/vgaparm.py) builds the ROM's tables from the Ferraro table extracts in
  `fact-base/common/cleanroom/primary-extracts/`, and [src/emu/rom_test.py](src/emu/rom_test.py)
  and [src/emu/tests.py](src/emu/tests.py) check against them.
- For a pull request, the filter looks at every file the pull request changes, so a pull request
  with one code change and many Markdown changes runs it.
- main has no required status checks, so a pull request whose workflow is skipped can still be
  merged.

## Inputs

None of these is in git. They come from the `ci_files` release of this repository, and each one is
checked against the SHA-256 in its `<file>_SHA256.txt` in the same release:

- `nasm-3.02-linux-x86_64.tgz`: NASM 3.02 ([tools.md](tools.md), the nasm skill).
- `FNTCOL16.ZIP`: Gil's fonts, used by the ROM build ([src/rom/gilfonts.py](src/rom/gilfonts.py)
  also checks the files in it).

`VGATEST2.ZIP`, for the vgatest test, is in git ([standards/](standards/)).

WRENCH.EXE's cross toolchain (mingw-lite 16.2.0-r1, 103 MB) is not in `ci_files`: make downloads it
from the mingw-lite release into `cache/` and checks its SHA-256
([src/tools/wrench/toolchain.sh](src/tools/wrench/toolchain.sh)); the tools job keeps `cache/` in the
Actions cache, keyed on toolchain.sh.

## Jobs

| Job | Needs | Does | Publishes |
| --- | --- | --- | --- |
| typecheck | | `make typecheck`: mypy and the function length check ([python-conventions.md](python-conventions.md)) | |
| tools | | `make build/TOOLS.ZIP`, the DOS tools and WRENCH.EXE (its CPU and import gates) | `tools-<version>-<shortsha>.zip` |
| rom | | ROM version check, `make vbios` | `rom-<version>-<shortsha>.zip` |
| emu-suite (vga 1/2), (vga 2/2), (vbe), (tools) | tools, rom | the emulator suite on the two zips above, one job per domain, vga in two parts | `emu-suite-<tag>`: vga-1, vga-2, vbe, tools (output and logs) |

- typecheck, tools and rom run side by side; emu-suite waits for tools and rom. A mypy error or a
  function over 120 lines fails typecheck, and so the build.
- emu-suite is four jobs side by side, one per domain (`suite.py --domain`, `DOMAINS`): `vga` (POST,
  the ROM's own tests, the standard modes and BIOS functions, MDA, CGA and EGA), `vbe` (the VESA BIOS
  and what depends on the memory size) and `tools` (the DOS tools themselves and the negative
  controls of their lines). Each test is in one domain, the first that matches its tags, so the
  jobs run what one suite run does (`make check` still runs all of it in one), and a red
  job names the area. One failing job does not cancel the others (`fail-fast: false`).
- `vga` runs as two jobs, `suite.py --part 1/2` and `--part 2/2`: alone it took 10 minutes against
  the 4 of `vbe` and `tools` (run 50142893419). Its processes are split by their time
  (`suite.py SECONDS`), each process, slowest first, to the part with the least time so far, so
  each process runs in one part. The slowest tests have processes of their own so the parts can
  balance: `rom.post.signon_timing` (also as `765_signon_timing` on the Trio64V+) and
  `rom.image.cr68_build`. When the parts drift apart, refresh `SECONDS` from the "ended" lines of
  a CI run.
- rom does not run `make vbios-test`: the emulator suite has every rom_test.py test as
  `rom.<name>`, on 86c764_m55.vbi with the Trio64 model and on 86c765_m55.vbi with the Trio64V+ model (the
  765_rom group), so emu-suite runs them on the zip rom published.
- The tools version comes from [src/tools/common/version.inc](src/tools/common/version.inc), the ROM
  version from `VERSION` in [src/rom/build.py](src/rom/build.py). Each zip name carries the version
  and the 8-digit SHA its contents print. For the ROM that is the last commit that changed src/rom,
  as in the sign-on, so a commit elsewhere leaves the image as it was.
- The tools zip holds the tools flat, as in `build/TOOLS.ZIP`.
- The ROM zip holds, flat, the six ROMs, `86c764_m50.vbi`, `_m55` and `_m60` for the Trio64 and
  `86c765_m50.vbi`, `_m55` and `_m60` for the Trio64V+ (the same source, with VBE/DDC in the 765 ones;
  _m50, _m55 and _m60 the memory clock, 50.11, 54.89 and 59.96 MHz; each image in both halves of the 64 KB
  file, built with the Trio64's IDs, 5333:8811, the default, which the Trio64V+ shares),
  `COPYLEFT.TXT` and `FONTS.TXT`, as the font licence asks. What the ROM does is in
  [features.md](features.md).
- Both zips are uploaded as they are (`archive: false`), not zipped again.

## ROM version check

In a pull request, the rom job fails if src/rom changed (its Markdown files apart) and `VERSION` in
[src/rom/build.py](src/rom/build.py) is the same as on the base. Fix: `make rom-bump`
([src/rom/CLAUDE.md](src/rom/CLAUDE.md)).

## Emulator suite

- [src/emu/suite.py](src/emu/suite.py) runs [src/emu/tests.py](src/emu/tests.py) on the _m55 ROMs
  (the _m50 and _m60 ones differ only in the memory clock and the display FIFO M it gives; owner, 15 December
  2026) and the tools the other two jobs built, once: every test on the 86C764P model (`--chip 764p`), and the
  tests whose result depends on the chip model (`CHIP_GROUPS` in suite.py) once more on the
  Trio64V+ model, in the `765` group; the Trio64-only tests are in the `764` group. A test of
  another chip SKIPs.
- `86c765_m55.vbi` gets two more groups on the Trio64V+ model: `765_rom` (the emulator tests of the
  ROM's code: POST, INT 10h, VBE, every standard mode, the fonts and tables as INT 10h returns
  them) and `765_tools` (the VALIDATE and S3TESTS groups `post`, `core`, `vgamodes`, `biosfn` and
  `vesafn`). The two images share their data (the fonts and the mode and parameter tables, the
  last 13 KB, are at the same addresses), but the 765 profile's code early in POST moves nearly every
  routine after it, so the code of the 765 image is a build of its own and is tested as one. A
  third group, `765_on_764`, runs the 765 image on the Trio64 model, where it may boot (the same PCI
  IDs), only as far as DOS: POST returns and the sign-on (that no streams register is written there
  is checked by `chip.streams_kept` in the `765` group). The
  group `764_on_765` runs the 764 image on the Trio64V+ model, the likelier mix-up: POST, the
  sign-on, a warm boot, the VBE functions, the FIFO M and the VALIDATE and S3TESTS groups `post` and
  `vesafn` (not DDC, the MM81EC write or 4 MB, which the Trio64 image lacks). The tests take what the
  image does from its profile (`testkit.rom_has`, tests.py `--rom-chip`, else the image's name) and
  the hardware from the model. The
  tests of the tools themselves and the long runs (VGATEST, VBESHOW, the whole VALIDATE runs) stay
  on `86c764_m55.vbi` alone. On the two-core runner the two groups add about 35 s.
- The tests whose result depends on the video memory size (`VRAM_GROUPS` in suite.py: the VBE
  functions, CR31 by mode, the sign-on, the clock loads, the BIOS output in the VESA modes, the
  engine model, VALIDATE's VESA text modes, S3TESTS `/O`) run once more at 1 MB (`--vram 1`), on
  each image: the `764_1mb` and `765_1mb` groups; and at 4 MB (`--vram 4`) with POST's state and
  S3TESTS `post`: the `764_4mb` and `765_4mb` groups. The rest of the suite runs at 2 MB only; the
  VALIDATE and S3TESTS groups of the VESA modes have their own `_1mb` runs.
- The `764x` group runs the tests whose result depends on the chip model on the 86C764X model
  (`--chip 764x`, CR2F = 20h, the DSP-3364P).
- `validate.whole` and `s3tests.whole` run each tool whole, as RUNTESTS.BAT does, and compare every
  result line with the runs of one group at a time (`/G`): a group whose result depends on what
  another group left shows there (issue #331).
- It splits the tests over several emulator processes: each VALIDATE and S3TESTS test group
  (`validate.<tag>`, `s3tests.<tag>`, `/G <tag>`) in one of its own, the longest other tests alone
  or in small parts (`REST_PARTS`), and the rest in one more. It runs as many of them at a time as
  the runner has cores (`--at-once`), the slowest first. Each process keeps its own output and
  logs (`emu-logs/<name>.txt`, `emu-logs/<name>/`); suite.py prints the outputs one after the other,
  then a table of the groups (the counts of each process, `ok` or `FAIL`, so a failure confined to
  the `765` group is seen at once) and one summary line that adds them up.
- The tests of the DOS tools use the tools from the tools zip, unpacked into `build/` (`--build
  build`, as `make check`); the tests that assemble a cut-down VALIDATE or S3TESTS or a ROM use
  NASM 3.02, and `rom.image.mclk_build`, which builds ROMs at other MCLKs, uses the fonts in `build/fonts`
  (`make fonts` from the `ci_files` copy of FNTCOL16.ZIP, checked against its SHA-256, as the rom
  job does).
- A SKIP on our ROM that `EXPECTED_SKIP` in tests.py does not list is a FAIL (issue #331): a test
  left out because an input is missing (a tool not built, NASM, the fonts) or because the ROM lost
  what it needs would otherwise pass unseen; `rom.image.mclk_build` skipped in CI for want of the fonts until
  then. `EXPECTED_SKIP` lists the SKIPs of the chip models, memory sizes and images the suite runs,
  each with why.
- Tests that need more than the ROM has yet are in `EXPECTED_FAIL` in tests.py and report XFAIL.
  An entry for a VALIDATE line can name the fail bits it covers (`EXPECTED_BITS`): a line that fails
  another bit is a FAIL. A test that judges many checks (VALIDATE's lines, the modes, VGATEST's 18
  tests) has a result per check, so one entry names one check.
- Only a new failure fails the job: a FAIL, an XPASS (a test now passes: remove its entry), or a
  process that ended without its summary.
- The results go to the job summary (the table of the groups and the summary line, then failures,
  unexpected passes and skips, then every result) and to the `emu-suite-<tag>` artifact (`emu-suite.txt`, `emu-logs/`), also when the
  suite fails.

## Coverage

The ROM's test coverage requirement (AGENTS.md): the emulator suite executes at least 90 % of the
code of each image it tests, `86c764_m55.vbi` and `86c765_m55.vbi`.

- Locally: `make coverage` (with `NASM=` as for `make check`). It builds the tools, the ROMs and
  their NASM listings (`build/listing/`), runs the suite of `make check` with `suite.py --coverage`,
  and measures each image with [src/emu/codemap.py](src/emu/codemap.py). It prints one line per
  image and fails when a test fails or an image is under `COVER_MIN` (90):

      build/video/rein/86c764_m55.vbi: code 13147 bytes (from the NASM listing), executed by the tests 13102 bytes: 99.7%
      build/video/rein/86c765_m55.vbi: code 14038 bytes (from the NASM listing), executed by the tests 13965 bytes: 99.5%

  `build/coverage/` keeps the suite's output (`suite.txt`, `logs/`), the coverage files (one per
  process, and one per image, `86c<chip>_m55.cov`) and, in `86c<chip>_m55.txt`, the code no test
  executes, as address ranges with the label before them. That list shows which routine needs a test.
- In CI: the `coverage` workflow runs `make coverage` in one job. It does not run on pull requests,
  because recording slows the suite down. Start it from the Actions tab ("coverage", "Run
  workflow") on main or a branch. The figures go to the job summary, and `build/coverage/` to the
  `coverage` artifact.
- How it counts: each tests.py process records only the machines that run its own image (tests that
  build other images, such as the MCLK variants, are left out), and the code is every byte NASM's
  listing of that build lists for an instruction in `.text` (data rows and the `modedata` and `fonts`
  sections are not code). A listing from another build is refused. Issue #394 has the background.
- Compare two images only by this measure, each built and run from its own checkout.

## Running it locally

- `make check` builds the tools and the ROM and runs the tests tagged `clean` on it through
  suite.py, as CI does (the 765 group on the Trio64V+ model with `86c765_m55.vbi` included), with the
  bundled NASM 3.02 (`ROM=<image>` and `ROM765=<image>` for other images); tests.py refuses another
  NASM version.
- Every test: `python3 src/emu/tests.py --rom build/video/rein/86c764_m55.vbi -j $(nproc)` (and
  `--rom build/video/rein/86c765_m55.vbi --chip 765` for the Trio64V+ image).
  `--list` lists the tests, `-k`, `-t` and `--tests` select them, `--logs` keeps the tools' output.
- As CI does: `python3 src/emu/suite.py --out emu-logs --rom765 build/video/rein/86c765_m55.vbi -- --rom build/video/rein/86c764_m55.vbi`.
