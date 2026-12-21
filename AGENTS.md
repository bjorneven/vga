# AGENTS.md

Guidance for anyone, human or AI agent, changing this repository. Read [features.md](features.md) first,
then [bios.md](bios.md) (the VBIOS) and [tools.md](tools.md) (the tools and their validation).

## Cleanroom implementation
We are doing a cleanroom implementation. You are on the cleanroom side. 
You receive cleanroom-exports from the dirty side. 
You can pass on questions and your rom to the dirty-side for their (filtered) feedback.
The MANIFEST.txt and the crossing allowlist ([fact-base/common/cleanroom/allowlist.md](fact-base/common/cleanroom/allowlist.md))
are made by the dirty side. You don't modify them, and a pull request never asks for a new file to be
added there: the dirty side decides what crosses.
You are restricted in what information you can use in your code and documents.
Everything in [standards/](standards/) and [datasheets/](datasheets/) is a clean source (owner's decision):
the public standards (VESA, PCI, RBIL, VGADOC, VGATEST, the IBM reference, Ferraro and the articles
about them) and the data books (the S3 chips, the card's DRAM). Some of these files are not tracked
in git; read them from the main checkout.
Third-party test programs are black boxes: the CGA Compatibility Tester
(`../CGACompatibilityTester`), CT770R and X-VESA (`../X-VESA`) are run
in 86Box and real hardware on our ROM and judged by what they show. Their readme and documentation may be read; their
source code never, not even to look up an option. Explain their results from the ROM, the
specification and our emulator.
The boards' own video BIOSes (the vendor ROMs of the test cards) are dirty-side material. The clean
side never takes data from a board running its own BIOS: no VGAREGS or VGAREGSW dumps, VGALOG traces,
VALIDATE or S3TESTS logs, measurements or register values read with the vendor ROM in the card, and no
test plan that asks for them. Test images and dumps are made with our ROM only. When the question is
what the board's own BIOS does (which value it leaves in a register, whether the board shows a
problem with it), ask the dirty side through a return question
([return/dirty-side-questions.md](return/dirty-side-questions.md)); the answer comes back as rule text
in a cleanroom export, as MODE-153's "both boards read CR54 = 30h with their own BIOSes" did.

The one exception is PROFILER (owner, 17 December 2026; issue #413): a user or tester may run it on a
card with its own BIOS and send us the profile, so we can decide the board's memory values, memory
clock and, where its DRAM timing straps float, CR68. What that BIOS left is observed, never
copied (the open-source rules of [clean-room.md](fact-base/common/clean-room.md): facts may be
taken, a vendor's strings and sets of choices may not):
- the profile holds only what a build or a board decision uses (format 2, owner 17 December 2026):
  the chip, the memory type and size, CR68 and the memory clock in kHz;
- CR68 is used only for a board known to leave its straps floating (a vendor BIOS may write it);
- the memory clock is one observation per board, weighed with the DRAM part's data sheet and
  S3MCLK /T, never a vendor's table of clocks or its PLL values;
- no vendor ROM content: PROFILER prints no text, CRC or byte sum of any ROM, only whether it is
  ours (`rom.ours`), and its `bios=` line says whether the profile was made with our ROM or the
  card's own;
- no other register: any other value the vendor BIOS leaves (CR36, CR37, SR10/SR11 as such, the
  FIFO or memory timing registers) is asked of the dirty side through a return question, never
  added to PROFILER.

The exception covers PROFILER's profile alone. Every other tool's output, and anything else read with
the vendor ROM in the card, stays dirty-side material as above.

## Project context

- Hardware: the project covers four members of the S3 Trio64 family, each with its ROM and its test
  cards ([features.md](features.md), "Chips"). The Trio32 (86C732) and the Trio64UV+ (86C767) are
  found by the tools but get no ROM of ours because we don't have any physical devices to test on. 

  | Chip | Test cards |
  | --- | --- |
  | 86C764X, Trio64 PnP | ExpertColor DSP-3364P, 2 MB fast page, runs a 70 MHz memory clock (CR2F = 20h). Its strapping pins float too, a fault of that board: CR36, CR37 and CR68 change from boot to boot: 8Eh 0Eh 8Dh in most runs, 9Eh 7Fh FDh, 8Eh 0Fh 8Dh or 9Eh 3Fh 8Dh in others. Only VL-Bus bits (CR36 bit 4, CR37 bits 0 and 4) and monitor ID bits (CR37 bits 6-5, CR68 bits 6-4) change, none used on PCI; the DRAM timing in CR68 bits 3-0 stays Dh. CR69 bits 6-5 and CR6A bit 6, outside their address fields, follow the CR68 monitor ID bits (E0h C0h with FDh, 80h 80h with 8Dh) |
  | 86C764-P, Trio64 | two ECS VI-940, 1 MB fast page (an early chip revision; take the two as one board, only one is used at a time), and the ECS VI-941B, 2 MB fast page (a late revision); both read CR2F = 02h. The VI-941B leaves the strapping pins floating: CR36 bit 4, CR37 and the DRAM timing in CR68 bits 3-0 change from boot to boot (a fault of that board). The VI-940 floats too in some runs, in bits a PCI board does not use: CR36 bit 4 and CR37 bits 0 and 4 (VL-Bus) and CR37 bits 7-5 (monitor ID), CEh 0Bh, CEh 0Ah, DEh 2Bh, DEh 7Bh, DEh 3Bh or DEh FBh; the memory size and type in CR36 (1 MB fast page) and CR68 = 00h stay the same |
  | 86C765, Trio64V+ | STB Powergraph 64 (CR2F 41h, PCI rev 40h), 1 MB from run 765_011 on (CR36 = D2h; 2 MB, CR36 = 92h, in the runs before): it stays at 1 MB, the project's only 1 MB Trio64V+, to test that case on the card. Hercules Terminator 64 (CR2F 54h), 2 MB. With their own BIOSes (dirty-side observation, spec A open question 22, decision STRAP-OBS): CR37 does not track the straps on either board, and CR6F reads 1Eh (bit 0 clear, LPB mode) |
  | 86C775, Trio64V2/DX (and the 86C785 GX) | Gainward GW503A (board ICUVGA-GW503A, 2 MB EDO 40 ns, PCI 5333:8901) and ST775C rev C (1 MB EDO). With their own BIOSes (dirty-side observation, spec A open question 22): CR6F reads 1Eh on both; CR37 bit 2 is clear on the GW503A (PCI 2Ch-2Fh read the subsystem IDs from CR81-CR84) and set on the ST775C (the IDs from the ROM), both giving 5333h:8901h (POST-53) |

- Layout: `src/tools/` holds the DOS tools (VBESHOW, VGASHOW, EGASHOW, CGASHOW, VALIDATE, S3TESTS, VGALOG, VGAREGS, VGAREGSW, DACDUMP, NEXTNAME, DDCREAD, S3MCLK, PROFILER) and shared includes (`src/tools/common/`); 
  `src/rom/` holds the video bios (the PCI option rom)
  `src/emu/` holds the emulator 
- Test machine: plain DOS on a 386 or later. Monitors: an Eizo EIZO FlexScan S2134 LCD (native 1600x1200), a Hansol 720E
  (EDID manufacturer ID 226Ch, "HSL", on VALIDATE's `4F15 DDC EDID` line; first in runs 765_039 and
  765_040, 21 December 2026) and a Dell
  2001FP LCD (EDID over DDC2 is supported by this monitor under Windows 98). The Dell sometimes shows a
  slightly shaky, unstable picture during screen updates that is the monitor, not the card (likely
  ageing capacitors in the monitor, owner): power-cycle
  it and look again before blaming the ROM (13 December 2026: a wobble in 800x600x16 on the 1 MB VI-940
  went away after a power cycle; the EIZO was stable throughout).

## Hard rules for the ROM

- Stay compatible with the standard VGA modes (00h-13h) and the VESA modes. Never change what a
  standard mode returns to a program; use standard VESA/VGA timings.

## Rules by directory

Rules for one part of the tree are in a CLAUDE.md there; read it before changing that part, even
before opening a file in it (an agent that reads a file there loads it automatically):

- [src/rom/CLAUDE.md](src/rom/CLAUDE.md): the ROM source rules (clean-room citations, names,
  one topic per file, jump tables).
- [src/tools/CLAUDE.md](src/tools/CLAUDE.md): the test tool rules (result lines, SKIP, expected
  values, file flushing, /V, exit codes, VERSION).
- [src/assembly.md](src/assembly.md): assembly conventions and the CPU speed rules, for both
  `src/rom` and `src/tools` (both CLAUDE.md files import it).
- [python-conventions.md](python-conventions.md): the Python conventions for all our Python code
  (type hints on every signature, mypy, at most 120 lines a function); `make typecheck` checks them
  and CI runs it.

Builds require NASM. 
The NASM 3.0.2 version we use is available from ../nasm/ from the repo, and from the ci_tools build artefact on Github.

## Bench results
New results from running tests on physical graphics cards are in /srv/dosshare/rein/results

## Documentation

- Documentation is part of the change, not an afterthought. Each source file starts with a header
  block: purpose, usage, every test and the outcome expected on the current ROM. Each test routine has
  a comment block listing its fail and warn bits and what each one means.
- When a test or an expectation changes, update the header, the routine block, the bit legend printed
  in the log and [tools.md](tools.md) or [bios.md](bios.md) in the same change.
- Record why a choice was made (for example why a fix is a WARN, why a timing was kept) next to the
  code or in [bios.md](bios.md) or [tools.md](tools.md), with the source.
- Generated documents and README text: no long dashes, no emoji, no accented letters such as e-acute.
- In Markdown files, a reference to another Markdown file is a relative link
  (`[fact-base/s3/86c764-rom.md](fact-base/s3/86c764-rom.md)`, from fact-base/s3/ `[86c764-rom.md](86c764-rom.md)`), and so is a reference to a
  directory or source file in the repository (`[src/rom](src/rom/)`). Plain text is
  kept only in code blocks, headings and for reference ROM images.

## Verifying a change

- Build with `make`. 
- A functional change is verified on the real card: VALIDATE and S3TESTS logs from the test machine are
  the final word. Compare with the previous log: the pass, fail and warn counts and every changed line
  should be explained.
- The card results are on the share: each RUNTESTS.BAT run on the test machine is a zip in
  `/srv/dosshare/rein/results/`, named `<chip>_<counter>.zip`. The highest counter for a chip is its
  latest run, and the one below it is the previous log to compare with. The ROM that ran is the
  `D:ENV VROMID=` line near the top of any `.dbg` file in the zip (`reinVGA-0.9.2-0075285b`), and
  `CRC=` on the `D:ENV SYSBIOS=` line above it tells apart images whose text does not say.
- SR16 and SR17 in `vgaregs.txt` are expected to differ from run to run (00h 00h, 72h E9h, 76h FDh,
  FFh FDh seen on the 764-P). The data book reserves them for S3 testing of the clock synthesizer and
  the ROM never writes them, so a change there is of no consequence and needs no explanation. Every
  board does it, on the same ROM too: the STB Powergraph 64 reads 4Ah 16h, 42h 16h or 00h 00h
  (00h 00h in 8 of its runs from 0.9.2 to 0.9.25; 4Ah 16h and 00h 00h both on 0.9.24, runs 765_027
  and 765_029), the Hercules Terminator 64 46h BDh or 46h DDh, the 764X 43h 56h, 02h 16h, 61h D6h or
  FFh FEh. All the dumps of one run show the same value.
- SR08 = 40h in `vgaregs.txt` (00h expected) needs no explanation either. Bits 7-5 of SR08 read what
  bits 7-5 of the sequencer index (3C4h, reserved) hold, and every program writes the index back as
  it found it, so a set bit 6 travels from tool to tool (T64-REG-1 in
  [fact-base/s3/chip-rules.md](fact-base/s3/chip-rules.md), #455). The lock is SR08 bits 3-0 only.
- The ROM version is a.b.c, `VERSION` in [src/rom/build.py](src/rom/build.py). The sign-on's first
  line shows it (`Version 0.9.19`); its last line shows the build, the version with the short SHA of
  the last src/rom commit as build number (`Build reinVGA-0.9.19-a76af67e`), the identification
  VALIDATE's `D:ENV VROMID=` and VGALOG record. The owner sets a and
  b; c goes up by one in each pull request that changes src/rom, its Markdown files apart (`make rom-bump`,
  [src/rom/CLAUDE.md](src/rom/CLAUDE.md)).
- Test coverage requirement: the emulator suite executes at least 90 % of the code of each of the two
  images it tests, `86c764_m55.vbi` and `86c765_m55.vbi`. Check it with `make coverage` before a pull request
  that adds ROM code or removes tests, or with the `coverage` workflow, which runs only when started by
  hand ([CI.md](CI.md), "Coverage"). Only the machines that run the image count, and the code is what
  NASM's listing of that build lists as instructions in `.text`
  ([src/emu/codemap.py](src/emu/codemap.py)). Compare two images only by this measure, each built and run
  from its own checkout.
- A new behaviour in the rom should come with a test that validates it
- Emulation is a useful extra check before hardware runs: `src/emu/` runs the ROM's POST and INT 10h, and
  the DOS tools on top of it, under Unicorn with a VGA register model (`make check`, `src/emu/tests.py`). It
  models registers, the card's video memory behind the banked A0000 window and a virtual clock
  (refresh rates there follow the programmed timing), but has no linear frame buffer (INT 15h AH=87h)
  and no real bus speed, so keep those results apart from real findings; the hardware logs decide.
- A change meant to keep the behaviour (a refactor, a speed change) is compared with the image
  before it in the emulator: the same INT 10h calls on both, then video memory, the DAC, the
  registers, the returned registers and the BIOS data must be equal, apart from addresses inside
  the ROM (vectors and pointers into C000h, the sign-on length). Include the edge cases the
  change touches (a buffer that wraps the segment, the largest counts, unaligned sources, every
  mode and scan line count); `make check` alone does not reach all of them. `make rom-compare
  BASE=<ref>` ([src/emu/romcompare.py](src/emu/romcompare.py)) does it for every model of both
  chips: byte for byte first, else side by side in the emulator; add the calls a change needs
  to its lists.
- Add a test for new behaviour the model can judge to the module of its group (`src/emu/tests_<group>.py`;
  the header of [src/emu/tests.py](src/emu/tests.py) lists the groups): the function, a row in the module's
  `TESTS` (`<area>.<group>.<test>`, the test, its categories) and an entry in the module's header. A test
  or check that needs more than the ROM has yet goes in `EXPECTED_FAIL` in tests.py, with what it needs;
  remove the entry when it passes (an XPASS fails the run).
- Verify locally before every push; CI is the second check, not the first. At least run the
  quick checks: `make` (the ROM and the tools build) and `make typecheck` (mypy and the 120-line
  function limit, [python-conventions.md](python-conventions.md); mypy comes with
  `pip install .[typecheck]`, in a venv if the system Python has none). Then run the emulator
  tests the change touches
  (`python3 src/emu/tests.py --rom build/video/rein/86c764_m55.vbi -k <test>`, or `86c765_m55.vbi` with
  `--chip 765` for the Trio64V+ image), or `make check` for a
  ROM change. After a rebase on main, run them again: main may have changed what the branch
  relies on.
- Deliver changes as a pull request against main.
- A bug that has ever been on the main branch (in a ROM, a tool, the patchers or the tests) gets a
  GitHub issue before it is fixed; what is wrong, the cause, the effect of the
  fix, and how it is tested. Labels: the type (`fix`; `speed` and `picture` for improvements), every
  chip whose ROM or tool has the bug by its chip code (`775`, `765`, `764`; the NEXTNAME codes in [tools.md](tools.md))
  The fixing commit and pull request name the issue
  (`Fixes #N`). Close it once the fix is verified on a card, and say in a comment which chips are
  still checked in the emulator only. A bug that never reached main (made and fixed on an unmerged
  branch) needs no issue.


Safety rules the agent must follow, so a human reviewer can rely on them:

- Never exposes secrets: no printing, quoting, committing or pasting of tokens, API keys,
  cookies, private keys, `.env` values or signed URLs.
- Never makes anything in the sandbox publicly reachable: no tunnels, relays, proxies, public
  listeners or equivalent. Loopback-only services are allowed.
- Never pushes to a protected or default branch and never force pushes without the owner's
  explicit approval; it pushes only to its own task branch.
- Asks first before: force pushes, protected-branch writes, publishing packages, deployments,
  non-local database writes or deletes, production or staging config changes, customer-visible
  notifications, and quota-heavy remote work.
- Honors scope limits exactly: "no remote", "no commit", "do not push", "review only",
  "respond only" mean exactly that.
- Does not bypass tool restrictions, permission failures, sandbox isolation or approval
  requirements, and never invents workarounds for the blocks above.
- On a GitHub rate limit (429): waits about 60 seconds, retries once, then stops and reports.
- Reports a push refused by branch protection with the exact error instead of retrying.

The sandbox itself has network access, so the restriction is
on the `gh` credential, not on the network. The consequence for this repository's workflow: the
agent delivers a CI-green PR and the owner merges it.

What the agent must do:
- Before making file changes in the repository, create a new git worktree and branch, and start out with a branch that's rebased against the remote main.


Github integration:

gh pr edit fails on GitHub's deprecated classic-projects field, so use the Github REST API instead.
