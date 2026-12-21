# Milestones

The state of the clean ROM's milestones. The pass condition of each one is in
[fact-base/common/clean-room.md](fact-base/common/clean-room.md), "Milestones"; this file records
only where each one stands. A milestone counts as met when the owner says so. Where a dated
checklist exists, it is linked here.

State as of 20 December 2026 (owner). Milestone 7 is split by chip (owner, 18 December 2026,
decision M7-SPLIT): 7a is DDC on the Trio64V+, 7b on the Trio64V2/DX, the card the pass condition
names, and 7c on a Trio64 (added by the owner; cleanroom export 9e824e4).

| # | Milestone | State | Evidence and what is left |
|---|---|---|---|
| 1 | The card posts | met | owner, 18 December 2026 |
| 2 | MS-DOS 6.22 and EDIT | met | owner, 18 December 2026 |
| 3 | Superscape 3D Bench 1.0c | met | owner, 18 December 2026 |
| 4 | Chris's 3D Benchmark | met | owner, 18 December 2026 |
| 5 | The monitor sense | dropped | decision M5-DROP, 24 November 2026 |
| 6 | FreeDOS 1.4 | met | owner, 20 December 2026: every check passed; see below |
| 7a | DDC (VBE 4F15h) with interrupts enabled, on the Trio64V+ (86C765) | met | owner, 18 December 2026. DDC is in the ROM ([#136](https://github.com/reinvga/vga/issues/136)); the STB Powergraph 64 and the Hercules Terminator 64 reach the monitor (spec C VBE-110 to VBE-115) |
| 7b | DDC (VBE 4F15h) with interrupts enabled, on the Trio64V2/DX (86C775) | not met | the GW503A, the card the pass condition names; no ROM of ours targets that chip yet ([#260](https://github.com/reinvga/vga/issues/260)) |
| 7c | DDC (VBE 4F15h) with interrupts enabled, on a Trio64 (86C764) | not met | waits for a Trio64 board whose DDC wiring to the General Output Port is known (chip-rules T64-DDC-2); none of the project's three Trio64 boards wires the lines (spec C VBE-119) |
| 8 | DOS games | met | owner, 18 December 2026 |
| 9 | Windows 98 SE in safe mode | met | owner, 18 December 2026 |
| 10 | Windows 98 SE at 800x600 in 256 colours | met | owner, 18 December 2026 |
| 11 | Faster banked VESA modes | not started | the owner wants it (18 December 2026); the rules are VBE-85 to VBE-90 and VBE-137 to VBE-146 (answer to Q-2026-12-18-2, [#508](https://github.com/reinvga/vga/issues/508)); judged with VIDSPEED on the DSP-3364P and the K6-2: 32-bit writes 1.25 times those of the same ROM built without the window, and the window off under Windows ([#487](https://github.com/reinvga/vga/issues/487)) |
| 12 | The Trio64UV+ (86C767) | not started | opened 18 December 2026 (M12-CHIPS): milestones 1 to 4 on a Trio64UV+ board with a socketed video ROM and a CRT ([#516](https://github.com/reinvga/vga/issues/516)) |
| 13 | The Aurora64V+ (86CM65) | not started | opened 18 December 2026 (M13-AURORA): milestones 1 to 4 on its CRT output; the flat panel is not judged ([#517](https://github.com/reinvga/vga/issues/517)) |

## Milestone 6: FreeDOS 1.4

Met (owner, 20 December 2026): every check of the pass condition passed.

The earlier runs were in 86Box only, in [#81](https://github.com/reinvga/vga/issues/81): the survey
of 24 November 2026 (ROM from main 7c91c30) and the retest of 1 December 2026 (ROM 0.8.5). The VM
was `rein_2_freedos` (emulated K6-2 550, S3 Trio64 PCI with our ROM). FreeDOS T2610 was used, the
development build after 1.4, full install. The owner accepts T2610 in place of 1.4
(18 December 2026).

| Check | State |
|---|---|
| FreeDOS 1.4, English, installer defaults, `FDCONFIG.SYS` and `FDAUTO.BAT` as written | passed (T2610 accepted) |
| Cold boot with the boot menu's default entry | passed |
| Every line of boot text legible | passed |
| Prompt legible, typed text at the cursor | passed |
| `TYPE` of a file of about three screens, legible to its last lines | passed |
| FreeDOS EDIT: a line changed, a line inserted, a line deleted, the screen exact after each; saved; `TYPE` shows the changes | passed |
| EDIT with the mouse: the cursor moves, text selected, copied and pasted through the Edit menu | passed |
| Nothing hangs, reboots or shows an error caused by the video BIOS | passed |
| On two hosts, a Pentium 75 class machine and the K6-400, with the card | passed |
| A dated checklist per host and the VGALOG recording of the same boot | passed |
