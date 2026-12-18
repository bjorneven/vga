# Milestones

The state of the clean ROM's milestones. The pass condition of each one is in
[fact-base/common/clean-room.md](fact-base/common/clean-room.md), "Milestones"; this file records
only where each one stands. A milestone counts as met when the owner says so. Where a dated
checklist exists, it is linked here.

State as of 18 December 2026 (owner). Milestone 7 is split in two by chip (owner, 18 December
2026): 7a is DDC on the Trio64V+, 7b on the Trio64V2/DX, the card the pass condition names.

| # | Milestone | State | Evidence and what is left |
|---|---|---|---|
| 1 | The card posts | met | owner, 18 December 2026 |
| 2 | MS-DOS 6.22 and EDIT | met | owner, 18 December 2026 |
| 3 | Superscape 3D Bench 1.0c | met | owner, 18 December 2026 |
| 4 | Chris's 3D Benchmark | met | owner, 18 December 2026 |
| 5 | The monitor sense | dropped | decision M5-DROP, 24 November 2026 |
| 6 | FreeDOS 1.4 | partly | see below |
| 7a | DDC (VBE 4F15h) with interrupts enabled, on the Trio64V+ (86C765) | met | owner, 18 December 2026. DDC is in the ROM ([#136](https://github.com/reinvga/vga/issues/136)); the STB Powergraph 64 and the Hercules Terminator 64 reach the monitor (spec C VBE-110 to VBE-115) |
| 7b | DDC (VBE 4F15h) with interrupts enabled, on the Trio64V2/DX (86C775) | not met | the GW503A, the card the pass condition names; no ROM of ours targets that chip yet ([#260](https://github.com/reinvga/vga/issues/260)) |
| 8 | DOS games | met | owner, 18 December 2026 |
| 9 | Windows 98 SE in safe mode | met | owner, 18 December 2026 |
| 10 | Windows 98 SE at 800x600 in 256 colours | met | owner, 18 December 2026 |
| 11 | Faster banked VESA modes | not started | the owner wants it (18 December 2026); what it needs is asked in Q-2026-12-18-2 ([return/dirty-side-questions.md](return/dirty-side-questions.md)) |

## Milestone 6: FreeDOS 1.4

Run in 86Box only, in [#81](https://github.com/reinvga/vga/issues/81): the survey of 24 November
2026 (ROM from main 7c91c30) and the retest of 1 December 2026 (ROM 0.8.5). The VM was
`rein_2_freedos` (emulated K6-2 550, S3 Trio64 PCI with our ROM). FreeDOS T2610 was used, the
development build after 1.4, full install. The owner accepts T2610 in place of 1.4
(18 December 2026).

| Check | State |
|---|---|
| FreeDOS 1.4, English, installer defaults, `FDCONFIG.SYS` and `FDAUTO.BAT` as written | T2610 accepted |
| Cold boot with the boot menu's default entry | open: #81 booted option 2 (JEMMEX), not shown to be the default |
| Every line of boot text legible | passed in 86Box |
| Prompt legible, typed text at the cursor | passed in 86Box |
| `TYPE` of a file of about three screens, legible to its last lines | passed in 86Box |
| FreeDOS EDIT: a line changed, a line inserted, a line deleted, the screen exact after each; saved; `TYPE` shows the changes | partly: #81 inserted a line, deleted characters, saved, and `TYPE` showed the change |
| EDIT with the mouse: the cursor moves, text selected, copied and pasted through the Edit menu | open: not recorded in #81 |
| Nothing hangs, reboots or shows an error caused by the video BIOS | passed in 86Box |
| On two hosts, a Pentium 75 class machine and the K6-400, with the card | open: 86Box only |
| A dated checklist per host and the VGALOG recording of the same boot | open |

What is left: the run on the card on both hosts, the default boot entry, the whole EDIT check with
the mouse, and the checklists with their VGALOG recordings.
