---
name: 86box-rein
description: Use when running the clean ROM (build/video/rein/86c765_m55.vbi on the Trio64V+, 86c764_m55.vbi on the Trio64) in 86Box - booting a scratch copy of the rein_1 DOS 7.1 VM with the ROM as the BIOS of the S3 Trio64V+ PCI card ("reinVGA Trio64V+", the default) or the S3 Trio64 PCI card ("reinVGA Trio64") in our 86Box fork (../86Box), checking that no other video ROM can load (86BOX-HOST), verifying the ROM at C0000h, reading INT 10h information (only with the clean ROM), copying the tools (src/tools) to C:\TOOLS, driving the guest over the automation socket (keys, screen, memory, ports, PCI), reading the VM's config and disk, and keeping our ROM entry out of upstream 86Box pull requests.
---

# Running the clean ROM in 86Box

This skill runs the clean ROM in 86Box. Read the clean-room conditions first (86BOX-HOST in
[cleanroom-facts/common/clean-room.md](../../../cleanroom-facts/common/clean-room.md)): 86Box runs with no
video ROM but the clean ROM, on a board without onboard video, and the system BIOS is only run, never read, disassembled or compared.

`rein86.py` (next to this file) does the steps. Run it from the repository root:

    S=.claude/skills/86box-rein/rein86.py

### Testing a pull request: run it from the PR's worktree

`rein86.py` takes everything from the checkout it lies in (the root three folders above it):
the ROM (`build/video/rein/86c765_m55.vbi`, or `86c764_m55.vbi` for the Trio64; `REIN_SPEED=m50` or `m60` for the others), the tools (`make tools`, then `build/*.COM`, `*.EXE`,
`*.BAT`) and the scratch VM (`build/86box-vm/`). To test a branch, run the copy in its worktree,
from the worktree's root, so the VM gets that branch's ROM and that branch's tools:

    cd ../vga-<branch>                              # the PR's worktree, next to this checkout
    S=.claude/skills/86box-rein/rein86.py
    make vbios                                      # the branch's ROM
    python3 $S prepare                              # a fresh scratch VM
    python3 $S tools                                # make tools here, copy them to C:\TOOLS
    python3 $S start

`tools` prints the listing of `C:\TOOLS` afterwards: the programs should carry today's date
(the guest's own clock is not synced, so check the dates there, not in the guest). Running the
main checkout's `rein86.py` instead would test main's ROM and tools, not the branch's. `prepare`
starts from the VM's own disk, so run `tools` again after every `prepare`.

## 86Box: our fork

Our fork's `vid_s3.c` is modified on purpose: it has an entry of its own for the clean ROM, a
Trio64 loading `roms/video/rein/86c764.vbi`, so that no other ROM can be loaded by
accident under a name 86Box already uses for a vendor ROM. Never reuse such a name for convenience. The entry is
the BIOS choice "reinVGA Trio64" of the S3 Trio64 PCI card; in a VM config, under
`[S3 Trio64 PCI #1]` (86Box adds the `#1`), `bios = rein_trio64_pci`. It is in
the fork's `master` ([reinvga/86Box#1](https://github.com/reinvga/86Box/pull/1)): a build of
`master` has it. A second entry, the BIOS choice "reinVGA Trio64V+" of the S3 Trio64V+ PCI card
(`bios = rein_trio64vplus_pci` under `[S3 Trio64V+ PCI #1]`), loads `roms/video/rein/86c765.vbi`,
the image with VBE/DDC, on 86Box's Trio64V+ (86C765) model. `rein86.py` sets
up, checks and runs the Trio64V+ by default; `prepare 764` (or
`prepare trio64`) picks the Trio64 instead, and every later command (`check`, `start`, `int10`...)
takes the card of the scratch VM, so the choice is made once, at `prepare`.

We run our fork of 86Box, [reinvga/86Box](https://github.com/reinvga/86Box), checked out next to
this repository, at `../86Box` (the folder that holds this checkout, called the rein directory
below). Build it there with the
automation socket on:

    cd ../86Box
    cmake -B build -S . -D AUTOMATION=ON
    cd build
    make -j 10

The binary is `build/src/86Box`. 86Box searches `roms/` next to the binary, so
`build/src/roms` must be a link to a ROM set without video ROMs (the check below fails
otherwise; set the link up as the user says, never point it at a full ROM set). Rebuild after
pulling the fork.

**Never use a system-installed 86Box** (a package, a Flatpak, an AppImage, `86Box` on `PATH`) nor
any other 86Box build: only our fork in the rein directory, `../86Box`, or a worktree of it, `../86Box-<branch>`.
`rein86.py` refuses any other binary, also through `BOX86`.

To change files in the fork (a `vid_s3.c` entry for our ROM, for one), never edit the
`master` checkout: make a worktree off `master` for the change, on a branch of its own, and
build and run that worktree (`BOX86=<worktree>/build/src/86Box`, with its own `build/src/roms`
link):

    cd ../86Box
    git worktree add -b <branch> ../86Box-<branch> master
    cd ../86Box-<branch>
    cmake -B build -S . -D AUTOMATION=ON
    cd build
    make -j 10

### Known 86Box bugs and shortcomings

We keep a list of the bugs and shortcomings found in 86Box (its S3 Trio64 model and the rest) in
[reinvga/86Box#2](https://github.com/reinvga/86Box/issues/2). Read it before taking a result in
86Box for a ROM bug: a difference between 86Box and the card, or between 86Box and the emulator in
`src/emu/`, may be one already listed there. When a run shows a new one, add it to that issue
with what was seen, the run (ROM version, commit) and why it is 86Box and not the ROM.

### Pull requests to upstream 86Box

A pull request to upstream 86Box ([86Box/86Box](https://github.com/86Box/86Box)) must never
include our ROM's entry: commit `41e6e0083c5c1178f3ec4cffccb33618476b82f8` ("S3 Trio64 PCI: add
the reinVGA Trio64 BIOS", `vid_s3.c`), nor its merge into our `master` (`bbdfae09a`), nor the
Trio64V+ entry (`3ed43aa0a`, "S3 Trio64V+ PCI: add the reinVGA Trio64V+ BIOS choice"), nor the
changes of the entries' ROM file name (`3385d5b36`, `abf962446`, `181c4d2c3`). Our
`master` has them all, so an upstream branch never starts from it:

    git remote add upstream https://github.com/86Box/86Box.git   # once
    git fetch upstream
    git switch -c <branch> upstream/master                       # or a worktree off upstream/master
    # ... commit the change; bring a commit from our fork over with git cherry-pick <commit>

Before pushing it and opening the pull request, check that the commit is not in it, and that
the branch has only the commits meant for upstream:

    git merge-base --is-ancestor 41e6e0083c5c1178f3ec4cffccb33618476b82f8 HEAD && echo "STOP: our ROM entry is in it"
    git merge-base --is-ancestor 3ed43aa0a HEAD && echo "STOP: our V+ ROM entry is in it"
    git merge-base --is-ancestor 3385d5b36 HEAD && echo "STOP: our V+ ROM file name is in it"
    git merge-base --is-ancestor abf962446 HEAD && echo "STOP: our Trio64 ROM file name is in it"
    git merge-base --is-ancestor 181c4d2c3 HEAD && echo "STOP: our one ROM file name is in it"
    git log --oneline upstream/master..HEAD
    git diff upstream/master...HEAD -- src/video/vid_s3.c | grep -i rein    # must print nothing

If any of them shows it, stop and tell the user; never open the pull request.

## What it uses

| | Default | Override |
|---|---|---|
| 86Box, our fork (built with `-D AUTOMATION=ON`) | `../86Box/build/src/86Box` | `BOX86` |
| The VM to copy | `~/.local/share/86Box/Virtual Machines/rein_1` | `REIN_VM` |
| The card: `765` the S3 Trio64V+ PCI, `764` the S3 Trio64 PCI, each with our BIOS choice | `765` | `prepare [board] 764\|765` (names `trio64v+`, `trio64` too), or `REIN_CARD` when `prepare` is given none; later commands take the scratch VM's card |
| The clean ROM, built by `make` | `build/video/rein/86c765_m55.vbi` (Trio64V+) and `86c764_m55.vbi` (Trio64), copied to `build/86box-roms/video/rein/86c765.vbi` and `86c764.vbi`, found through `-R build/86box-roms` | `REIN_SPEED=m50` or `m60`: those images |
| The tools, built by `make tools` | `build/*.COM`, `*.EXE`, `*.BAT` of the same checkout | |

Everything it writes goes to `build/86box-vm/` (a scratch VM, not an 86Box build: 86Box is
never built or copied into this repository; it is built in `../86Box`): the scratch VM `vm/` (the
VM's config, CMOS and disk, copied), the automation socket and the log. The VM itself is never
run or changed. In the scratch config: `gfxcard = s3_trio64vplus_pci` with
`bios = rein_trio64vplus_pci` ("reinVGA Trio64V+"), or for the Trio64 `gfxcard = s3_trio64_pci`
with `bios = rein_trio64_pci` ("reinVGA Trio64"), `time_sync = disabled` (for repeatable runs), the disk copy, and no floppy or
CD image. Every check copies the clean ROMs to `build/86box-roms/video/rein/` under the names our
fork's entries load, `86c765.vbi` and `86c764.vbi` (from `build/video/rein/86c765_m55.vbi` and
`86c764_m55.vbi`, or the _m50 or _m60 images with `REIN_SPEED=m50` or `m60`), and 86Box gets `build/86box-roms` as a
ROM path (`-R`); it maps the file's first 32 KB, the ROM image, at C0000h.

## Steps

1. Build the ROM: `make vbios`; build 86Box if it is not built (above).
2. `python3 $S prepare`: a fresh scratch VM with the Trio64V+, then the check;
   `python3 $S prepare 764` for the Trio64. The scratch VM it replaces is not checked first, so
   one left with the other card does not stop it. `python3 $S prepare k6bv3p_a` (with a card
   too, in either order: `prepare k6bv3p_a 764`)
   runs the scratch VM on the DFI K6BV3+ (VIA MVP3, Award 4.51PG, K6-2/400, 64 MB, fresh CMOS:
   POST stops at "Press F1 to continue"), close to the owner's EPoX MVP3GM-2 test machine. Run it again for a clean
   VM or a new ROM (then `tools` again).
3. `python3 $S check`: the full check (also done by `prepare` and `start`). Every command, `cmd`
   and `disk` included, first checks (86BOX-HOST), and halts with an error if one fails:
   - The ROM set: no ROM path 86Box searches (the executable's `roms/`, the VM's `roms/`, the XDG
     data directories) may have a `video` directory holding anything but the clean ROM (a file
     byte for byte one of the six `build/video/rein/86c76x_m50.vbi`/`_m55.vbi`/`_m60.vbi` images passes;
     `build/86box-roms/video/rein/` must hold the card's clean ROM, and nothing but the two clean
     ROMs), and the executable's `roms/` must exist. The clean ROM's place is `video/rein/`: the
     check copies the images there afresh each time, so `-R build/86box-roms` is a ROM path with the
     clean ROM in it, and the only `video/` there.
   - The VM's config, and the scratch VM's: the board must be one checked to have no onboard video
     (`ninja`, or `k6bv3p_a`, the DFI K6BV3+ with an Award BIOS: `prepare k6bv3p_a`); `gfxcard` must be `none` or the card (the scratch VM: the card), `s3_trio64vplus_pci`
     with the BIOS choice "reinVGA Trio64V+" (`bios = rein_trio64vplus_pci` under
     `[S3 Trio64V+ PCI #1]`) or `s3_trio64_pci` with "reinVGA Trio64" (`bios = rein_trio64_pci`
     under `[S3 Trio64 PCI #1]`;
     unset means 86Box's default, Phoenix, and fails, as do the others); no second card (`gfxcard_2`...); and every ROM file
     a device loads (`bios_fn`..., e.g. an ISA ROM card) must be the clean ROM.

   If a check fails, stop and tell the user; never work around it.
4. `python3 $S tools`: runs `make tools` in this repository (the tools are in
   [src/tools](../../../src/tools/), built in `build/`) and copies the programs (`build/*.COM`,
   `*.EXE`, `*.BAT`) to `C:\TOOLS` on the scratch disk, replacing older copies. 86Box must be stopped: the disk is converted to raw, written with mtools, and
   converted back to a dynamic VHD, with the original footer geometry (1024/255/63) put back,
   since qemu-img writes its own. `prepare` starts from the VM's disk again, so run `tools` after
   each `prepare`.
5. `python3 $S start`: launches 86Box held (no emulated time passes until asked), with the
   automation socket at `build/86box-vm/automation.sock`, seed 1, `-R build/86box-roms`, log in
   `build/86box-vm/86box.log`, and `--assume_copied_vm`. A window opens.

   `--assume_copied_vm` is needed: the scratch VM is a copy of `rein_1` (its `uuid`, in another
   folder), and without it 86Box stops at a "This machine might have been moved or copied"
   dialog before it runs, so automation requests get no answer. As a copy it gets a new `uuid`
   and network MAC, so it never clashes with `rein_1` running at the same time. If 86Box does not
   answer after `start`, look for a dialog on the screen and tell the user.
6. Boot to the DOS prompt. The clean ROM draws the screen (text mode 3, 720x400), so wait for
   the prompt (tested 22 November 2026: the prompt after 14.8 s of emulated time; `"matched":
   false` means it timed out: take a screenshot and look):

       python3 $S cmd wait text 60000 Now you are in MS-DOS 7.10 prompt

   If the screen does not show (`"frames": 0`, or a blank screenshot, e.g. after a change that
   breaks the ROM's video code), check the boot through the disk instead:

       python3 $S cmd step 60000
       python3 $S type 'echo booted > c:\booted.txt\n'
       python3 $S cmd step 3000
       python3 $S disk get /BOOTED.TXT          # "booted": DOS ran the command

   `cmd regs` shows how far it got: `cr0` with bit 31 and EFLAGS with VM (bit 17) mean EMM386
   is running, so `CONFIG.SYS` was processed.
7. `python3 $S verify`: C0000h-C7FFFh must equal the clean ROM's first 32 KB before any trace or
   result is used (86BOX-HOST).
8. Work, then `python3 $S cmd quit`.

## INT 10h information

Reading INT 10h information from 86Box (the INT 10h, 1Fh, 43h and 6Dh vectors, the BIOS data
area's video fields, traces of INT 10h calls, registers and memory around them) is allowed only
while 86Box runs our clean ROM as the video ROM. It is not allowed if a vendor video ROM is
loaded by 86Box: that is observing the vendor's ROM (dirty-side work, 86BOX-HOST in
[cleanroom-facts/common/clean-room.md](../../../cleanroom-facts/common/clean-room.md)).

`python3 $S int10` reads it the allowed way: it runs `check` again, makes sure the running
machine's card is the scratch VM's (`s3_trio64vplus_pci` or `s3_trio64_pci`), runs `verify` (C0000h is the clean ROM), and only then reads
the vectors and the BIOS data area; if any of them fails, nothing is read. Read INT 10h
information by hand (`cmd memr`, `cmd regs`) only after the same three have passed in this run.
Tested 22 November 2026: at the DOS prompt, INT 10h and INT 6Dh are the clean ROM's (C000:0DE9),
INT 1Fh and 43h point at its fonts, mode 3, CRTC at 3D4h.

## Automation requests

`python3 $S cmd <request>` sends one line and prints the JSON reply. The protocol is
`doc/specifications/automation.md` in the 86Box tree; the ones used most:

| Request | |
|---|---|
| `status`, `info` | time, frames, held; the machine, cards, media |
| `step <ms>` | run that much emulated time |
| `wait text <timeout_ms> <text>` | run until the text is on the text screen |
| `text` | the text screen: `mode`, `cursor`, `chars`/`attrs` as hex per row (CP437) |
| `screenshot <path>` | PNG of the last frame (use an absolute path, then read the PNG) |
| `key down\|up <scancode>...` | set-1 make codes; `0x100` + code for E0 keys |
| `memr <addr> <len>`, `ior <port> <width> [<count>]`, `pcir <bus> <dev> <func> <reg> [<len>]` | read memory, ports, PCI config |
| `regs` | CPU registers |
| `reset hard`, `reset cad`, `quit` | |

`memr` takes its length in decimal (`memr 0xC0000 32768`): this 86Box reads it with `atoi`, so
`0x8000` is 0 and fails, although the protocol document says C syntax. INT 10h information
(vectors, the BIOS data area's video fields) only as in "INT 10h information" above.

To type a command, `python3 $S type 'dir /w\n'` (US layout, Shift where needed, `\n` is Enter);
then `cmd step 500` or `cmd wait text ...` and `cmd text` or `cmd screenshot` to see the result.

### Typing speed

Keys typed faster than the guest reads them are lost. The BIOS keyboard buffer holds 15 keys; on
a machine that is not held, the `key` requests arrive in real time, in a burst, and whatever is
typed while the previous command still runs (a COPY, a program loading) overflows it. Seen
24 November 2026 in FreeDOS: `md`, `copy` and `edit c:\m6\t.txt` typed in one go reached the
guest as `edit c:\m6\t.tx`, and EDIT opened an empty file. So:

- `type` runs 33 ms of emulated time after each key press and release (`TYPE_GAP_MS` in
  `rein86.py`). 40 ms lost no key; 33 ms types 20 % faster (27 November 2026). A client of its
  own (a script on the socket) does the same: `step 33` after each `key down` and `key up`.
- Type one command, then let it finish (`cmd step <ms>` or `cmd wait text ...`) before typing the
  next; the gap does not cover a long command.
- Check the echoed command line on the screen before trusting the result.

### DOS paths: one backslash

A DOS path has a single `\` between its parts: `\rein`, `c:\rein\tmp`. Write it so in every
command, and keep the shell or Python from changing it: in bash, single quotes pass it as is
(`python3 $S type 'md c:\rein\tmp\n'`); in Python, a raw string (`r'c:\rein\tmp'`), never
`'c:\\rein\\tmp'` written through a double-quoted `python3 -c "..."`, where each layer of escaping
can leave a doubled or a missing backslash. The same goes for `cmd wait text` (`C:\>`). Check the
echoed command line on the guest's screen.

To restart the guest from its DOS prompt: `python3 $S type 'shutdown r\n'`, then wait for the
prompt again as in step 6 (`reset hard` and `reset cad` restart it from outside).

## Reading the VM's config

`python3 $S config` sums up the VM's own config (`REIN_VM`/`86box.cfg`), `python3 $S config scratch`
the scratch VM's: machine, CPU, memory, `time_sync`, video cards, ROM files, disks and media,
network; then the config check above. The config is an INI file: `[Section]` lines, then
`key = value`. The sections that matter: `[Machine]` (`machine`, `cpu_family`, `cpu_speed`,
`mem_size`, `time_sync`), `[Video]` (`gfxcard`, `gfxcard_2`...), `[Hard disks]` (`hdd_01_fn`, the
disk image), `[Floppy and CD-ROM drives]` (`fdd_01_fn`, `cdrom_01_image_path`), `[Network]`, and a
section per device with settings (an ISA ROM card's `bios_fn`). To read it whole, read the file;
never edit the VM's own config, only the scratch copy, and only through `prepare`.

## Reading the VM's disk

`python3 $S disk ls [dir]` and `python3 $S disk get <file>...` read C: of the scratch VM from a
snapshot (copy, `qemu-img convert` to raw, mtools at the first partition), so they are safe while
86Box runs; what the guest has not flushed yet is not there. Needs `qemu-img` and mtools.
To read the VM's own `CONFIG.SYS` and `AUTOEXEC.BAT`, read its disk the same way (`REIN_VM`
unchanged, then `prepare`, then `disk get`).

## Don't

- Run 86Box with a vendor video ROM, or a board with onboard video, or read the system BIOS.
- Read INT 10h information unless the clean ROM is the video ROM, checked in this run.
- Use a system-installed 86Box or any build but our fork's (`../86Box`, or a worktree of it).
- Reuse a vendor ROM's file name for the clean ROM.
- Start `86Box` by hand without `-R build/86box-roms`, `--assume_copied_vm` and a passing `check`.
- Run the VM `rein_1` itself: always the scratch copy.
- Work around a failed check: stop and tell the user.
- Open a pull request to upstream 86Box that contains any of the commits above (`41e6e0083`,
  `3ed43aa0a`, `3385d5b36`, `abf962446`, `181c4d2c3`).
