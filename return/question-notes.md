# The clean side's notes on its questions to the dirty side

The background to the questions in [dirty-side-questions.md](dirty-side-questions.md): what the clean
side found, the sources it checked against its own ROM source, and its plans while a question is
open. These notes stay on the clean side: the return export carries the questions file only, and
the questions file names no clean source and no design (RX-21 in
[return-export.md](../fact-base/common/cleanroom/return-export.md)).

The notes below are the questions file as it stood on 22 November 2026, before the questions were
rewritten in the return export's format. Its question 1 became Q-2026-11-22-1 and Q-2026-11-22-2,
its question 2 became Q-2026-11-22-3. When a question is answered, record here the date and the
rule the answer became.

### Answers in the cleanroom export of 24 November 2026 (b88fe46)

The export (dirty-side commit dd8ae74) answered every question but Q-2026-11-24-3 (the 132-column
text timing), which stays open. The rules are in [bios-rules.md](../fact-base/common/bios-rules.md)
and [spec-b-modeset.md](../fact-base/s3/cleanroom/spec-b-modeset.md); the dirty side's check of
the ROM of the return export of 7c91c30 is in
[findings.md](../fact-base/common/cleanroom/findings.md). The sections below keep their "open"
titles as the record of what was asked.

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-11-22-1 | MODE-12, MODE-17 to MODE-27 | meets them; emu test mode_rules (issue #87) |
| Q-2026-11-22-2 | MODE-21, MODE-23, MODE-27; Sources disagree 13 (Table 9.6 errata) | meets them: GR07 = 0Fh in 0Dh and 10h, 01h in 11h since ROM 0.1.15 (issue #87) |
| Q-2026-11-22-3 | open question 22: cannot be answered | nothing to do |
| Q-2026-11-22-4 | TAB-31 to TAB-33, MODE-28 | meets them: CR0F = 00h in entries 00h-03h (was 31h, 59h) since ROM 0.1.15 (issue #87) |
| Q-2026-11-23-1 | B09-12, B0A-2 | to change: 06h and 11h draw the character whatever BL bits 6-0 are, 0Fh in 11h (issue #88) |
| Q-2026-11-23-2 | B0B-13 | meets it; citations and tests in issue #91 |
| Q-2026-11-23-3 | MODE-112 (HT - 2) | meets it; the project choice in [vbe.inc](../src/rom/vga/vbe/vbe.inc) becomes the rule; citations and tests in issue #91 |
| Q-2026-11-23-4 | B01-7 | to change: CH bits 6-5 = 01b gives 1Eh/00h; 10b and 11b written unscaled (issue #89) |
| Q-2026-11-23-5 | B1C-1 to B1C-5, B1C00-2 | meets them; citations and tests in issue #91 |
| Q-2026-11-23-6 | B12.35-4 | meets it; citations and tests in issue #91 |
| Q-2026-11-24-1 | MODE-109 (all modes) | meets it |
| Q-2026-11-24-2 | MODE-113 (all modes) | meets it: sync 32 CC in 113h-114h and 116h-117h, blank 64 in 116h-117h; emu test vbe_modes (issue #90) |
| Q-2026-11-24-4 | MODE-102 (all modes) | meets it (106h not listed) |

findings.md also flags BDA-20, which no question asked: the ROM writes 0040:00F8h (one higher after
each INT 10h call) and 0040:00FFh at POST, in the inter-applications area 0040:00F0h-00FFh that
belongs to programs (issue #86).

### Answers in the cleanroom export of 28 November 2026 (7851ace)

The export (dirty-side commit 101e717) answered every question from Q-2026-11-24-3 on but
Q-2026-11-25-1 (ROM-4, one image per EEPROM file; withdrawn by the owner on 28 November 2026, when
the build went to ROM-4's two copies), and part of Q-2026-11-25-4
(the black picture on the LPB-strapped Trio64V+ and the LPB registers after a warm boot, open
questions 15 and 16 of [spec-a-post.md](../fact-base/s3/cleanroom/spec-a-post.md)). Its
[findings.md](../fact-base/common/cleanroom/findings.md) is the dirty side's check of the ROM of
6f49759. The ROM column is the clean side's reading of src/rom at 6f49759, with emulator runs.

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-11-24-3 | spec C open question 1 (109h, 10Ah: 70.53 Hz, 449 lines) | the 132-column modes stay held back (issue #98) |
| Q-2026-11-24-5 | spec C open question 18 (DCLK at most 40 MHz, CR31 bit 6 = CR3A bit 5 = 0) | as Q-2026-11-24-3 |
| Q-2026-11-25-2 | T64-MEM-7 (CR2F-NONE) | nothing to change in the ROM |
| Q-2026-11-25-3 | POST-6, POST-43, POST-44 | to change: the sign-on names a Trio64V+ as such (findings POST-44) |
| Q-2026-11-25-4 | POST-45 to POST-50, the VP- chip rules | to change: 3C3h = 01h (POST-46), 1-cycle EDO in the sign-on (POST-47), 4 MB with EDO on the V+ (POST-48), CR65 bits 4-3 and CR66 bit 3 = 0 (POST-50 d, e) |
| Q-2026-11-25-5 | MODE-153 | meets it |
| Q-2026-11-25-6 | spec C open question 16 (D2 = 0 in the 256-colour modes) | meets it |
| Q-2026-11-25-7 | S3M-7 | meets it but for 4F03h, which returns 0101h or 0103h after 0201h or 0203h (owner decision S3-2XX-2 of 5 December 2026, issue #280; asked back as Q-2026-12-05-1) |
| Q-2026-11-26-1 | MODE-115 (CR16 at Vtotal - 2) | meets it; the comments in [vesaparm.py](../src/rom/vesaparm.py) still call it a choice against MODE-115 |
| Q-2026-11-26-2 | MODE-136, MODE-137 (all modes), MODE-148 | meets them at the default MCLK; a build with another MCLK keeps the values of 50.11 MHz (lower M, safe) |
| Q-2026-11-27-1 | MODE-152 | meets it (findings: bench run #391) |
| Q-2026-11-27-2 | MODE-102 (all modes), M10F-1 | not changed: the owner keeps 10Fh as a project decision (28 November 2026); sent back as Q-2026-11-28-3 |
| Q-2026-11-27-3 | VBE-32, VBE-50 | meets them |
| Q-2026-11-28-1 | TAB-22, BDA-18, B1A01-1 | to change (findings) |
| Q-2026-11-28-2 | VBE-84 | meets it from issue #189 group H: BL = 00h returns 004Fh, BX = 0000h (it returned 014Fh) |

Besides the questions, the export brings rules no question asked that the ROM does not meet yet:
the findings rows CONV-9, CONV-14, B01-5, B01-9, B01-10, POST-1, POST-17, POST-27/POST-34, BDA-14,
B1013-2, B09-1/B09-10, B09-13; POST-41 (500 us after power-on, then eight CAS-before-RAS refresh
cycles before the memory test); and the 4F04h-4F07h rows VBE-61 (a CX below XResolution), VBE-62
(the memory refusal), VBE-64 (BH not judged), VBE-65 (a start past the memory accepted), VBE-70 (CX
bits 15-4) and VBE-74 (CR45-CR4F and 4AE8h in the Super VGA state).
Since ROM 0.9.25 (PR #396, 14 December 2026) it meets POST-41 (eight refresh cycles: mode 03h's
timing and three horizontal blanks before the memory test, issue #388) and VBE-61, VBE-62 and VBE-70
(issue #390).

### Answers in the cleanroom export of 4 December 2026 (94d83ea)

The export (dirty-side commit 6e95a41) answered Q-2026-11-28-3, Q-2026-11-28-4, Q-2026-12-01-1,
Q-2026-12-01-3, Q-2026-12-01-4, Q-2026-12-02-1 and Q-2026-12-02-2, and Q-2026-11-29-2 in part (4 MB
on a Trio64V2/DX and the BX of 4F15h BL = 00h stay open). Q-2026-11-29-1 (VBE 2.0) stays open: the
export names a part E (`spec-e-vbe2.md`) and two primary extracts for it, but holds all three back.
Its [findings.md](../fact-base/common/cleanroom/findings.md) is the dirty side's check of the ROM
of fd847a9a, in the emulator and on the cards (bench run #411). The ROM column is the clean side's
reading of src/rom at main 24332ad (ROM 0.9.4). The four questions whose rule the ROM meets are
taken out of [dirty-side-questions.md](dirty-side-questions.md); their text stays in its history.

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-11-28-3 | MODE-102 (all modes), VBE-10, MODE-134 (owner decision M10F-2) | meets them: 10Fh listed since PR #169, CR3B at least CR02 + 4; question taken out |
| Q-2026-11-28-4 | VBE-100 to VBE-106, VBE-110 to VBE-115, spec C open question 21; VP-DDC-1 to VP-DDC-3, VP-GOP-1 | to change: 4F15h through MMFF20 on the Trio64V+ in LPB mode (issue #136, tools #282); the 764 boards keep VBE-84 (VBE-116, VBE-119: none of the project's Trio64 boards wires DDC) |
| Q-2026-11-29-2 | POST-51 to POST-60, ROM-11 to ROM-13 (SUBSYS-1: 5333h:8901h), MODE-154 to MODE-161, VBE-121 to VBE-127 | to add: the 86C775 image (issue #260) |
| Q-2026-12-01-1 | spec C open question 19 (VBE-31, VBE-10 stand: D2 = 0 in 104h) | meets it (issue #75); question taken out |
| Q-2026-12-01-3 | MODE-127 (owner decision CR31-2: bit 2 = 0 or 1) | meets it: CR31 = 0Dh since PR #250; the ROM comments still call it a choice against MODE-127; question taken out |
| Q-2026-12-01-4 | spec A open question 17, POST-20, POST-23 (MCLK-55, MCLK-SKIP), T64-MEM-4 | SRA bit 7 above 57 MHz is now a free project choice (issue #186); POST-23 to change: the default build loads 55.04 MHz, inside the range the build must skip (findings) |
| Q-2026-12-02-1 | the 20 `V2-` rows of chip-rules.md, CLK-1 (V2-CLK-1 in its place) | to use for the 86C775 image (issue #260) |
| Q-2026-12-02-2 | spec C open question 20 (VBE-64 stands) | meets it; question taken out |

The findings rows the ROM does not meet yet: POST-23 (the default MCLK, issue #279), MODE-137 (all
modes) (CR54 = 10h, M = 2, in 113h and 114h with 1 MB, where the bound gives 18h, M = 3; the owner's
choice of #254, issue #281) and VBE-65 (with 1 MB 4F07h refuses a start past the installed memory;
the rule refuses only a start past the 20-bit register, issue #278). Besides the findings, the new
rows S3M-2 and S3M-4 (AH=00h 49h and 4Bh as 101h and 103h, 4F02h with an S3 number) and VBE-42, and
the older S3M-7 (0201h, 0203h), were not met (issue #280); they are met now but for S3M-7's 4F03h,
which returns 0101h or 0103h after 0201h or 0203h by the owner's decision S3-2XX-2 of 5 December 2026 (the
row asks for registers and BIOS data equal to a 0101h set, so nothing records the number set, and
MODE-150 keeps the BIOS flag registers out of a mode set; asked back as Q-2026-12-05-1). The tool and emulator changes of the
export (DDCREAD, the MMFF20 DDC monitor model, the /O overrides and the DDC wiring probe) are
issue #282.

### Answers in the cleanroom export of 12 December 2026 (5bf2ef3)

The export (dirty-side commit 6020022) answered Q-2026-11-29-1 (VBE 2.0: part E,
[spec-e-vbe2.md](../fact-base/common/cleanroom/spec-e-vbe2.md), now crosses with its two primary extracts),
Q-2026-12-05-1, Q-2026-12-05-2, Q-2026-12-06-1, Q-2026-12-07-1, Q-2026-12-10-1, Q-2026-12-10-2,
Q-2026-12-10-3 and Q-2026-12-12-1. It also answered Q-2026-11-25-4 further: open question 15 of part A
was answered by the owner, and open question 16 in part. Q-2026-11-29-2 gained black-box observations,
and its two open points stay open. Its [findings.md](../fact-base/common/cleanroom/findings.md) is the dirty
side's check of the ROMs of cefce1d8, 4b2203f6 and ab80517f, in the emulator and on the cards (bench
run #441). The ROM column is the clean side's reading of src/rom at main ab80517 (ROM 0.9.16). The six
questions whose rules the ROM meets are taken out of
[dirty-side-questions.md](dirty-side-questions.md); their text stays in its history. Issue #369 lists
the work each answer leaves.

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-11-25-4 | spec A open question 15 (owner: a regression in this ROM, to find by bisecting the builds on the Hercules Terminator 64), open question 16 (MM81EC reads 00003000h after a warm boot; MMFF00 still open) | bench plan or close (issue #369) |
| Q-2026-11-29-1 | part E, V2E-1 to V2E-81 (V2E-80 the smallest set for VbeVersion 0200h) | VBE 1.2; the milestone is the owner's to schedule (issue #224) |
| Q-2026-12-05-1 | S3M-7 amended (decision S3-2XX-2): 4F03h returns 0101h or 0103h after 0201h or 0203h | meets it; the emulator check s3m7_4f03 and S3TESTS expect it since issue #369; question taken out |
| Q-2026-12-05-2 | VBE-110 (DDC-LPB-1), VBE-113 (LOCK-READ), VBE-114 (DDC-BOARD-1) | meets them: no CR6F read, CR5C and SR1C untouched; question taken out |
| Q-2026-12-06-1 | POST-61, MODE-162, MODE-153 (VP-FIFO-4), spec A open question 16 | meets POST-61, MODE-162 and MODE-153's CR54 = 30h since #364 (ROM 0.9.18); MM81EC is written at POST only, not in each mode set, since #372: the mode set's write locked Windows 98 on the STB, asked as Q-2026-12-12-2; question taken out |
| Q-2026-12-07-1 | spec B open question 20: MODE-152 and CONV-15 stand; no change to the answer to Q-2026-12-06-1 | meets them; question taken out |
| Q-2026-12-10-1 | POST-62 (decision A-5c; A-5b stands): stay installed, report nothing, also below 1 MB | meets it (emulator: `rom.post.memsize_none`, a model whose memory keeps nothing or 512 KB, issue #369); question taken out |
| Q-2026-12-10-2 | B00-23 (decision B00-NONE): nothing changes, every register back as given | meets it; question taken out |
| Q-2026-12-10-3 | B1012-2 (DAC-WRAP), B1017-2 and B101B-3 (DAC-WRAP-2) | meets them; question taken out |
| Q-2026-12-12-1 | VBE-92, VBE-133 to VBE-136 (VBE-PM, PM-STATES, PM-LASTS, PM-SYNC); CONV-16 | meets them since #365 (ROM 0.9.18): no mode set writes SR0D, so the state lasts; question taken out |

The findings rows the ROM does not meet yet:
- MODE-137 (all modes): 111h and 114h with 1 MB on the 86c764 image, the owner's choices of #284 and #305, kept as a project decision (owner, 12 December 2026, issue #366); the card evidence goes back as Q-2026-12-12-3.
- MODE-153: the 86c765 image; CR54 met since #364 (ROM 0.9.18); MM81EC at POST only, not in mode sets (#372, Q-2026-12-12-2).
- MODE-150 and VBE-135: met since #365 (ROM 0.9.18); no mode set writes SRA either.

Besides the findings, the export's new rows VBE-132 (a second FFFFh after the mode list, issue #367), B10-13 and B10-15 (the screen off during DAC block transfers, grey with a monochrome display, issue #368) are not met. ROM-14, B10-14, POST-61 and POST-62 are. The export changes no tool source (only version.inc, 1.0.6 to 1.1.0), so there is nothing to port this time.

### Answers in the cleanroom export of 17 December 2026 (89e28ec)

The export (dirty-side commit ed42d9e) splits every rule file into the general rules (`docs/`, here
[fact-base/common/](../fact-base/common/)) and those of the S3 Trio64 family (`docs-s3/`,
here [fact-base/s3/](../fact-base/s3/)); every rule keeps its ID. It answered
Q-2026-12-12-2, Q-2026-12-13-1, Q-2026-12-13-2, Q-2026-12-14-1, Q-2026-12-14-2, Q-2026-12-14-3,
Q-2026-12-15-1, Q-2026-12-15-2 and Q-2026-12-15-3, Q-2026-12-13-3 in part, and Q-2026-11-25-4 further
(open question 16 of [spec-a-post.md (S3)](../fact-base/s3/cleanroom/spec-a-post.md)). The
VIDSPEED logs of Q-2026-12-15-3 are in
[fact-base/s3/results/456-M1-STOCK/](../fact-base/s3/results/456-M1-STOCK/). Its
[findings.md](../fact-base/common/cleanroom/findings.md) is the dirty side's check of the two
ROMs of the return export of f4155473, 1 and 2 MB, in the emulator. The ROM column is the clean
side's reading of src/rom at main 40678bf (ROM 0.9.29). Seven questions whose rules the ROM meets
are taken out of [dirty-side-questions.md](dirty-side-questions.md); their text stays in its history.
Each answer has an issue of its own (owner, 17 December 2026).

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-11-25-4 | spec A open question 16 (MM81EC and MMFF00 after POST with the boards' own BIOSes, cold and warm; decision MM81EC-OBS) | meets POST-49; the MMFF00 warm-boot point closed by the clean side, as no driver of ours turns the LPB on (below, issue #424); question taken out |
| Q-2026-12-12-2 | POST-49, MODE-153, MODE-162, POST-57 (decision VP-FIFO-5): MM81EC written once at POST, never in a mode set | meets it since #372; citations updated (issue #414, PR #429); question taken out |
| Q-2026-12-13-1 | ROM-9, ROM-10 (decision ROM-IBM): "IBM" at 1Eh-20h allowed, not required | meets it; citations updated, ROM-14 not amended and read as not covering the mark (owner, issue #415, PR #429); question taken out |
| Q-2026-12-13-2 | POST-23 (decision MCLK-50): the default 50 MHz on every chip | meets it since #378; citations updated (issue #416, PR #429); question taken out |
| Q-2026-12-13-3 | spec A open question 21 (c): the boards' own BIOSes leave SRD bits 1-0 = 11b or 10b; POST-36e stands | meets POST-36e; (a), (b), (d) still open (issue #417, #387) |
| Q-2026-12-14-1 | B0D-1, B101B-1, B12.32-1, VBE-25, VBE-34, readings rows 7 and 10 | meets them; the two IDs renamed in our citations (issue #418, PR #429); question taken out |
| Q-2026-12-14-2 | B0B-8, BDA-10, BDA-11, B00-19 (decision B0B-KEEP) | meets it since #411 (PR #427): a mode set of 0Dh-13h leaves 0040:0065h and 0040:0066h; question taken out |
| Q-2026-12-14-3 | POST-18 (decision CR68-MAY): CR68 bits 3-2 may be written 00b, bits 7-4 and 1-0 and CR37 never; CR58 bit 7 = 0 | meets it; whether to write CR68 bits 3-2 on the VI-941B is the owner's (issue #420); question taken out |
| Q-2026-12-15-1 | spec A open question 22 (decision STRAP-OBS): the strapped registers after POST per board | meets POST-14 and POST-18; notes for the 86C775 image (issue #421); question taken out |
| Q-2026-12-15-2 | spec A open question 4 (MCLK-OBS), POST-22, POST-23, POST-45, POST-56, T64-MEM-7 (MCLK-RANGE), open question 16 (MM81EC-OBS) | meets it since #412 (PR #428): `--mclk` above 60 MHz builds only with `--overclock`; each board's image is the owner's (issue #422); question taken out |
| Q-2026-12-15-3 | the VIDSPEED 4.0 logs of the seven boards with their own BIOSes (results/456-M1-STOCK) | a baseline; our ROM's runs to make and compare (issue #423); question taken out |

The findings row the ROM did not meet, B0B-8 (with BDA-10, BDA-11 and B00-19: both images wrote
1Eh/3Fh, 29h/30h in 0Fh, in 0Dh-13h), is fixed by #411 (PR #427).

Besides the findings, the new POST-22 and POST-23 text (decision MCLK-RANGE) asks for an overclock flag
above the chip's 60 MHz, which the build now has (`--overclock`, #412, PR #428). The export also changes
the tools: VALIDATE checks B0B-8 with a marker in 0040:0065h/0066h, and a new tool, MCLK.COM, shows,
sets and tests the memory clock; both are ported, the tool as S3_MCLK.COM (issue #413, PR #426), S3MCLK.COM since 21 December 2026.

The last open point of Q-2026-11-25-4, MMFF00 after a warm boot that followed a driver session with
the LPB on, is closed on the clean side, with no dirty-side answer (owner, 17 December 2026; issue
#424). On the STB Powergraph 64 with our ROM, Windows 98 SE's display driver plays windowed video
through the Streams Processor (CR67 = 5Ch, the secondary stream window set, MM81EC = 0000A10Ch) with
the LPB off: VGAREGS `/N` in a DOS box during playback read MMFF00 = 00000000h. After the restart
S3TESTS `/G 765` passed every line, MM81EC back to 00003000h and MMFF00 = 00000000h (the `LPB as
found` line, PR #440). So in the project's use nothing turns the LPB on, and POST-49 cannot be
broken by a warm boot; what the chip does after a warm boot with the LPB on stays unknown. The
question is taken out.

### Answers in the cleanroom export of 20 December 2026 (9e824e4)

The export (dirty-side commit db80891) answered Q-2026-12-17-1, Q-2026-12-17-2, Q-2026-12-18-1,
Q-2026-12-18-2, Q-2026-12-18-3, Q-2026-12-18-4, Q-2026-12-18-5, Q-2026-12-19-1, Q-2026-12-19-2,
Q-2026-12-19-3 and Q-2026-12-19-4, and Q-2026-12-17-3 in part (points 1-4). Its
[findings.md](../fact-base/common/cleanroom/findings.md) is the dirty side's check of the two ROMs of
the return export of 8384db8d (ROM 1.0.5, `86c764_m50.vbi` and `86c765_m50.vbi`, 1 and 2 MB) in the
emulator, and of `86c765_m50.vbi` on the Hercules Terminator 64 under Windows 98 SE with WRENCH (the
logs in [fact-base/s3/results/490-WRENCH/](../fact-base/s3/results/490-WRENCH/)). The ROM column is
the clean side's reading of src/rom at main 114078d (ROM 1.0.5). Ten questions whose rules the ROM
meets are taken out of [dirty-side-questions.md](dirty-side-questions.md); their text stays in its
history. Each answer has an issue of its own.

| Question | Rule | ROM |
| --- | --- | --- |
| Q-2026-12-17-1 | POST-36e (decision SRD-LPB): SRD bits 1-0 may be 11b after POST on the Trio64V+ in LPB mode; spec A open question 21 | meets it (SRD = 00h at POST, VBE-131 in 4F15h); question taken out (issue #504) |
| Q-2026-12-17-2 | POST-18 (decision CR68-BOARD): CR68 bits 3-0 as a per-board build input, bits 7-4 and CR37 never; T64-MEM-6 settled (CR68, the CR6B text an OCR error) | meets it; to change: the build input for bits 3-0 and the citations (issue #505); question taken out |
| Q-2026-12-17-3 | spec A open question 17 (decision SRA-OBS), points 1-4 | meets POST-20; points 5 and 6 still open (issue #506) |
| Q-2026-12-18-1 | POST-20, POST-36c (decisions SRA-OBS, SRA7-ALL): SRA bit 7 = 1 at every MCLK | meets it since 1.0.5; citations to update (issue #507); question taken out |
| Q-2026-12-18-2 | VBE-137 to VBE-146, spec C open questions 27 and 28 (decision M11-RULES); milestone 11 judged with VIDSPEED, 1.25 times (M11-VIDSPEED) | to change: milestone 11 not implemented (issues #508, #487) |
| Q-2026-12-18-3 | V2E-47: 3DAh | the ROM is VBE 1.2 (issue #509); question taken out |
| Q-2026-12-18-4 | BDA-2: the 7-bit VESA and OEM numbers too | meets it (issue #510); question taken out |
| Q-2026-12-18-5 | spec A open questions 1, 2; spec B MQ-1, MQ-10, MQ-13, MQ-15; spec C open questions 4, 6, 8, 10, 11, 12, 15 | meets the answered ones; MQ-10 a card observation we can make (issue #511); question taken out |
| Q-2026-12-19-1 | chip-rules OEM-n and part C OEM-n, V2E-2 | no 4F14h (issue #512); question taken out |
| Q-2026-12-19-2 | spec C "IDs.": the numbers never used | cites none (issue #513); question taken out |
| Q-2026-12-19-3 | VBE-80: BH = 0 to 5 gets BH = 06h | meets it; a test of BH = 0 to 5 to add (issue #514); question taken out |
| Q-2026-12-19-4 | spec E pointer, T64-DDC-2, POST-29, B1C, spec A question 11 | meets them (issue #515); question taken out |

The findings row the ROM did not meet, POST-63 (with ENG-6: no graphics engine command after the
BEE8h index D/E writes at POST; on the Hercules the Windows 98 driver's fills and blits did not land,
the fault of #342), is issue #503. B0B-8 is taken out: both images meet it since #411.

New rules the ROM does not meet besides the findings: POST-64 and ENG-5 (the engine waits end on
9AE8h bit 9 alone, issue #499) and MODE-163 with VP-REG-1 (a VGA mode set on the Trio64V+ leaves
CR66 bit 0, issue #500). Spec B MQ-20 (CR66 bits 7 and 3 in the packed modes, VP-REG-2) is an open
owner decision (issue #501). Milestones 12 (Trio64UV+) and 13 (Aurora64V+, AV-ID-1) are opened
(issues #516, #517), and milestone 7 is split into 7a, 7b and 7c. The export's tools now carry
S3ALIAS and WRENCH (src/w9xbench), and its emulator counts engine commands through the MMIO window
and takes the chip revision as an option: issue #502.

### 1. The full vgaref.inc, with the sequencer, attribute and graphics values (open, 22 November 2026)

**Asked:** the version of VALIDATE's `vgaref.inc` that holds every register of the standard modes,
and the source file or files it was generated from, with its generator if there is one, so that the
clean side can check [src/rom/vga/tables/vgaparm.inc](../src/rom/vga/tables/vgaparm.inc) against IBM's values. The owner is sure that
this file was made from data files of the VGATEST distribution.

**Why:** [src/rom/vgaparm.py](../src/rom/vgaparm.py) builds the ROM's video parameter table
from the `vgaref.inc` that [src/tools/validate/vgaref.py](../src/tools/validate/vgaref.py)
generates from [standards/VGATEST2.ZIP](../standards/VGATEST2.ZIP) alone (MISC, CRTC and the
state block of 15 modes; the sequencer, attribute and graphics controller registers set to
00h, and no 350-line text entries) and from Ferraro Table 9.6, with written rules for the 350-
and 400-line text forms. Its SR01-04, AR00-13 and GR00-08 values and its entries 07h and
13h-16h therefore rest on Table 9.6 and those rules, not on an IBM table.
Four cells differ from Table 9.6 (below).

**What the clean side has found:**

- An older `vgaref.inc` exists in local copies of earlier exports (19 modes, the 350-line text
  variants flagged by memtype bit 7, every register filled). Its header says the sequencer,
  attribute and graphics values come from IBM's parameter table as the IBM BIOS Interface Technical
  Reference (April 1987) and Ferraro Table 11.2 publish it, cross-checked against VGATEST, and that
  its generator was not kept. The clean side has not used it: the cleanroom export replaced it, and
  whether it is cleared is not recorded.
- The allowlisted `VGATEST2.ZIP` (SHA-256 148bba53...9278f17, from the SimTel CD) contains CRTC,
  GENERAL, DSTATE and DAC tables (.COL and .MON) and no others. `VGATEST.EXE` names six tables:
  GENERAL, DAC, SEQUENCE, CRTC, ATTRIB and DSTATE, each as .COL and .MON, so SEQUENCE.COL/.MON
  and ATTRIB.COL/.MON exist for the program but are not in this distribution. No graphics
  controller table is named.
- SEQUENCE.COL/.MON and ATTRIB.COL/.MON are taken to be lost (owner decision, 22 November 2026):
  no distribution in hand has them. The allowlist's other copy, The Programmer's Corner
  `VGATEST.ZIP` (pcorner.com/list/GRAPHUTI/VGATEST.ZIP), answered 503 on 22 November 2026. So
  the question is not where to find those tables, but what the older `vgaref.inc` was made from and
  whether it, or its sources, can cross.
- Ferraro Table 11.2, which that header names, lists the display modes (resolution, cell size,
  colours, pages) and no register values; the IBM BIOS Interface Technical Reference gives the
  parameter table's layout and no values; VGADOC (VGABIOS.TXT) gives the layout too.
- Ferraro Table 9.6 ("Control Register Initial Values: VGA", in the allowlisted full text) gives
  the general, sequencer, CRTC, graphics and attribute registers of modes 00h-13h; its text columns
  are the 200-line, 8-dot forms (CR09 = C7h, CGA palette). With VGATEST and the rules of
  `vgaparm.py` it accounts for every byte of `vgaparm.inc` but four:
  - graphics modes: MISC and CRTC from VGATEST, SR, AR and GR from Table 9.6;
  - 400-line text (entries 17h and 18h): CRTC and MISC from VGATEST; SR02-04, GR and AR11-12 from
    Table 9.6; SR01 and AR10 = 0Ch for 9-dot characters (MODE-12); AR00-0Fh the EGA palette values
    (B00-11); AR13 = 08h, which leaves a 9-dot character unshifted (T32/64 AR13);
  - mode 07h at 400 lines (entry 19h): CRTC and MISC from VGATEST's mono record; SR, AR and GR
    from Table 9.6's column 07h, but AR13 = 08h;
  - 350-line text (entries 13h-16h): the mode's 400-line CRTC from VGATEST with the vertical timing
    (CR06, CR07, CR10-12, CR15, CR16) and MISC A3h of mode 10h in VGATEST; CR09 = 4Dh is the
    14-line cell, CR0A/0B = 0Bh/0Ch the cursor on the same lines from the bottom of the cell as
    VGATEST's 400-line 0Dh/0Eh; SR, AR10-13 and GR from Table 9.6's 200-line text column;
    AR00-0Fh the EGA palette values;
  - mode 07h at 350 lines (entry 07h): entry 19h with the character height, the vertical timing,
    the cell and cursor (CR09-0B) and the MISC sync polarities of entry 16h, the same horizontal
    timing, and the underline (CR14) on the last line of the 14-line cell.

  The four cells where Table 9.6 and `vgaparm.inc` disagree, and nothing else in hand decides:
  GR05 in modes 0Dh and 10h (Table 9.6: 10h, odd/even, against 00h), GR07 in mode 11h (Table 9.6:
  05h, against 00h), and AR13 in mode 07h (Table 9.6: 00h, against 08h, the value that leaves a
  9-dot character unshifted, T32/64 AR13). Which are IBM's?

  The owner checked the printed pages (Ferraro pages 303-305, page images of 22 November 2026)
  against the OCR'd full text: the transcription is right, and the four cells are printed so in the
  book, not misread. Rows as printed, modes 00h-07h, 0Dh-13h: GR05 `10 10 10 10 30 30 00 10 10
  00 00 10 00 00 40`; GR07 `00 00 00 00 00 00 00 00 00 0F 05 00 05 0F 0F`; AR13 00h in every
  mode. Column 0Eh has GR07 = 0Fh, as `vgaparm.inc` has; the CRTC column of 07h and most of 0Fh
  print FFh, values not given.
- The cleanroom export received on 22 November 2026 (from commit c856891) has the same
  `vgaref.inc`, the same `VGATEST2.ZIP` and the same primary extracts: none of the above.

**So the questions are:**

1. Where did the older `vgaref.inc`'s sequencer, attribute and graphics values and its 350-line
   text entries come from? The dirty side has the same `VGATEST2.ZIP` (owner, 22 November 2026),
   so not from that distribution, and the sources its header names (the IBM BIOS Interface
   Technical Reference, Ferraro Table 11.2) print no register values. If that file, or the source
   it rests on, can cross, it gives IBM's values for what `vgaparm.inc` takes from Table 9.6 and
   the rules.
2. In the four cells above, which values are IBM's?

**Meanwhile:** `vgaparm.py` builds `vgaparm.inc` from VGATEST (`vgaref.inc`), the cleared extract
of Ferraro Table 9.6 and the rules listed above, each rule a written project choice, with the four
cells as listed values until question 2 is answered.

**The four cells can also be decided by test, on the clean side:** build ROMs with each candidate
value and compare on the card and in the emulator, with the clean tools only:

- GR05 in 0Dh and 10h: with bit 4 (odd/even) set, a planar mode's CPU writes and reads pair the
  planes; VALIDATE's planar checks ('AH=0C/0D pixels', 'Planar scroll 12h/0Dh') and a program
  drawing in 0Dh/10h show which value works as a VGA mode must.
- GR07 in 11h: it changes only read mode 1 (colour compare), so the default is
  invisible on the screen; a test that reads with read mode 1 right after the mode set, without
  setting GR07 itself, tells the values apart. Programs that rely on the default are the case to
  look for.
- AR13 in mode 07h: in a 9-dot mode the panning value 08h leaves characters where they are and 00h
  shifts the picture by one dot; the screen, a line-graphics border at the left edge, shows which
  is right.

A test settles what works, not what IBM's table holds; where both values work, the answer to
question 2 still decides.

### 2. What the Award 4.51PG POST of the EPoX MVP3GM-2 calls for its logo (open, 22 November 2026)

**Asked:** a recording of the INT 10h calls (and, if the recorder can, the port writes to
3C4h/3C5h, 3CEh/3CFh and the video memory writes) that the system BIOS POST of the owner's EPoX
MVP3GM-2 makes from the video BIOS init to the end of its POST screen, with a reference video BIOS
on the same card, as the milestone 2-4 caller recordings were made. Inputs and order only, as the
milestone contracts give them.

**Why:** with the clean ROM (PR #10, AH=11h) the EPoX's Award 4.51PG POST (BIOS dated 02/02/2000,
"For Apollo MVP3 AGP/PCIset") shows no logo: the two cells at the top left where its icon belongs
are blank, and nothing shows at the top right. The same ROM shows the icon and the Energy Star logo
under the Award 4.51PG of the DFI K6BV3+ in 86Box, which loads the logo glyphs with AH=11h. An
earlier diagnostic run on the EPoX saw SR02 = 0Fh left after the logo was drawn. The clean side
cannot tell which calls or direct register writes the EPoX build relies on.

### 3. The horizontal blank end of mode 101h (Q-2026-11-23-3, open, 23 November 2026)

**Asked:** at which character clock the blank of 101h must end so that the whole line shows on an
86C764-P; MODE-112 asks for HT - 1.

**Why:** on the 764-P the ROM's blank end of HT - 1 left the left 280 pixels of every line black
(issue #50). The clean side fixed it in PR #51 with HT - 2 (CR03 = 82h), the end of every
standard mode in VGATEST, without a rule from the dirty side; the choice is marked as a project
choice in [src/rom/vga/vbe/vbe.inc](../src/rom/vga/vbe/vbe.inc).

**What the clean side has found:** card runs with VBESHOW overrides (CR11 = 0Ch first, so CR03 and
CR05 can be written): blank ends 22h (HT - 2) and 18h show the whole picture, 23h (HT - 1) the
black strip; CR5D bit 3 = 1 blacks or darkens the screen; CR33 bit 5 = 1 does not help. Ruled out
on the way: CR34/CR3B, CR54, the memory bus width (1 MB and 2 MB), CR33 bit 3, AR10 bit 6, CR3A
bit 4, 4AE8h bit 0; CR0D = 28h showed the strip stays at its screen position while the picture
moves. The T32/64 data book's table 11-2 ("least significant six bits of the character clock
counter value at which horizontal blanking ends") does not say that the last clock of the line
is not compared. Earlier runs in the same session seemed to rule the blank end out, because
VBESHOW's /O cannot write CR00-CR07 while CR11 bit 7 is set (issue #52).

**Plan while open:** HT - 2 for 101h and for every later VESA mode (src/rom/CLAUDE.md, "Rules from
card runs"). When the answer comes, record the rule here and replace the project choice in
vbe.inc with it.

### 4. AH=09h with colour 0 in modes 06h and 11h (Q-2026-11-23-1, open, 23 November 2026)

**Asked:** which pixels of the cell get which colour when AH=09h/0Ah write with BL bits 3-0 = 0 in
the 2-colour modes; B09-6 gives the colour bits per mode but says nothing of colour 0 there.

**Why:** VGATEST test 6 (`vgatest.06` in `EXPECTED_FAIL` of [src/emu/tests.py](../src/emu/tests.py))
expects every character written in 06h and 11h to read back, those written with BL = 00h
included; the ROM draws them in colour 0, so they read back as 00h.

**What the clean side has found:** an emulator run with the INT 10h entry hooked (23 November
2026) shows VGATEST's calls in these modes: AH=09h with BL = 00h and 01h, AH=0Ah with BL = 07h.
With BL = 00h turned into 01h on the way in, test 6 has no error line, so test 6 judges the
character only. Two rules would pass it: draw the glyph whatever BL holds in a 2-colour mode, or
draw BL = 00h in colour 1. VGATEST cannot tell them apart and no public source in hand does.

**Plan while open:** keep B09-6 as written; `vgatest.06` stays in `EXPECTED_FAIL`.

### 5. The cursor off with emulation on (Q-2026-11-23-4, open, 23 November 2026)

**Asked:** what CR0Ah/CR0Bh hold after AH=01h CX = 2000h with cursor emulation on.

**Why:** VGATEST test 16 (`vgatest.16` in `EXPECTED_FAIL`) wants 1Eh/00h; the ROM writes 20h/00h,
as B01-5 and B01-7 say. The entry in `EXPECTED_FAIL` had read "the graphics modes (past
milestone 1)" since before the graphics modes were done; the run of 23 November 2026 showed the
one line of test 16 is the cursor.

**What the clean side has found:** the INT 10h calls of test 16, from the hooked emulator run:
AX=1200h BL=34h, then AH=01h with 2000h, 0001h, 0C0Ch, 000Ch, 0408h, then AX=1201h BL=34h and
0001h, 0F0Fh, 000Fh, 080Fh, an AH=03h after each. Only the first gives an error line, so the
ROM's scaling of the other shapes (B01-4, B01-5) matches what VGATEST expects. 1Eh/00h and
20h/00h both hide the cursor on a VGA (B01-6, B01-7); they differ only in what a program reads
from the CRTC. The owner chose to ask before changing the ROM (23 November 2026), as B01-7 and
the check in [src/emu/rom_test.py](../src/emu/rom_test.py) (CX = 2000h sets CR0Ah bit 5) would
have to change with it.

**Plan while open:** the ROM keeps 20h/00h; `vgatest.16` stays in `EXPECTED_FAIL`.

### 6. AH=1Ch save/restore and AH=12h BL=35h display switch (Q-2026-11-23-5, Q-2026-11-23-6, open, 23 November 2026)

**Asked:** the open questions 17 and 24-29 of bios-rules.md for AH=1Ch and BL=35h, as behaviour a
program sees.

**Why:** both calls are in the ROM from 0.1.6 ([src/rom/vga/state/state.inc](../src/rom/vga/state/state.inc),
[src/rom/vga/info/alt.inc](../src/rom/vga/info/alt.inc)), and the public sources leave the cases asked open. The
ROM takes the project choices its header lists until the answers come back: offset 09h is MISC
(it is offset 09h of a parameter table entry, which the rest of the block follows, and the
restore needs the CRTC port and clock); the BIOS data class keeps the video fields only, as RBIL's
96 bytes would put the timer and keyboard pointers back; BL=35h AL = 01h is refused, as a PCI card
has no planar video to switch on.

**Plan while open:** the emulator tests `video_state` and `display_switch` in
[src/emu/tests.py](../src/emu/tests.py) check the choices; when an answer comes back as a rule,
change the ROM and the tests to it and record the rule here.

### Q-2026-11-24-1 to Q-2026-11-24-4: the VBE 1.2 modes past 101h (open, 24 November 2026)

**Background:** the owner asked on 24 November 2026 for every VBE 1.2 mode left. Spec B and C carry
the rules for 101h only ("Later milestones" does not cross), so the modes rest on spec B's
formulas applied to DMT and IBM timings in [src/rom/vesaparm.py](../src/rom/vesaparm.py), whose
header names the rule of each value. The choices the questions ask about:

- Q-2026-11-24-1: `Mode.__init__`, PPC 4 in colour modes 9 and 10 (VALIDATE's predict and the
  emulator's `frame()` count the same way, so only a card run can contradict it). If the answer is
  8 pixels, the 16-bit modes' horizontal values halve and CR13 stays.
- Q-2026-11-24-2 (answered by MODE-113 (all modes): the blank up to 64 and the sync up to 32 with
  CR5D bits 3 and 5 at 0, done in issue #90): the clips in `Mode.__init__`. If CR5D bit
  5 adds 32 character clocks, 116h and 117h can have DMT's sync of 34; if bit 3 is safe after all,
  the blank of 78.
- Q-2026-11-24-3: TEXT132 in `modes()`. An answer with another timing changes only those four rows.
- Q-2026-11-24-4: 106h is absent from `modes()`; a yes adds one row.

**Card run wanted:** VBESHOW /R and VALIDATE on the 764-P (1 MB) and DSP-3364P (2 MB) cards, which
see 107h, 112h and 115h-117h, and the 132-column text modes on both monitors.

### Q-2026-11-25-3 to Q-2026-11-25-5: the Trio64V+ (86C765) (open, 25 November 2026)

**Background:** the owner asked on 25 November 2026 what supporting the Trio64V+ takes. A first
look: the V+ has the Trio64's PCI IDs, so `post_pci` already accepts it, and `make check CHIP=765`
passes but for `rom.memsize`, a model gap (the V+ model offers no fast page memory, though V+ table
5-1 has it). What blocks a V+ image is the specification: POST-6 leaves the V+ outside the target,
and the POST and FIFO rules the ROM cites are T32/T64-only. The questions:

- Q-2026-11-25-3: the target and the identification. Issue #109 (the sign-on names the 764-P,
  764X and V+) waits on it and on Q-2026-11-25-2. V+ 13.3 tests CR2F bit 6 alone, which takes
  the Hercules card's 54h as well; the 764X (20h) and 764-P (02h) have bit 6 = 0.
- Q-2026-11-25-4: which POST rules hold on the V+, and the V+-only registers (SR1A-SR1C, the
  Streams Processor in CR67 bits 3-2, the LPB, CR54 bit 2). POST already writes CR67 = 00h.
  Extended 28 November 2026 with the first card run and part (5): the registers that decide
  whether the picture shows (3C3h, SRD, SR18, the LPB enable on an LPB-strapped card), issue #182.
- Q-2026-11-25-5: the display FIFO values per mode on the V+ (1-cycle EDO), and T64-CLK-2.

**Card run:** the Hercules Terminator 64 ran the common image (0.1.30, 28 November 2026, run
765_001): the ROM runs and VALIDATE passes blind (158/0/0), but the picture stays black (#182).
The STB Powergraph 64 is not run yet.

### Q-2026-11-27-1: the registers a mode set defines after a display driver (open, 27 November 2026)

**Background:** three bugs came from state Windows 98's S3 driver left behind that our mode set
did not overwrite: the attribute controller flip-flop (#148), the hardware cursor in CR45 (#149)
and memory-mapped I/O in CR53 (#153). Each was fixed only after it was seen (ROM 0.1.26 and
0.1.28). MODE-144 covers a standard mode set after one of our own packed modes, not after a driver,
so the question asks for the whole list instead of waiting for the next leftover to show.

**Plan while open:** the mode sets keep writing what MODE-145 to MODE-149 name, plus CR45 bit 0 = 0
and CR53 = 00h. When the rule comes back, add every register it names to the VGA and VESA mode
sets, and an emulator test per register that presets a driver's value and checks it after
AH=00h and 4F02h (as `int10_cr45` and `int10_cr53` do).

**Not asked, public documents wanted instead:** the VBE/DDC standard (4F15h, #136) and the VBE/PM
standard (4F10h, #81, FDAPM VGAOFF). VBE 3.0 refers to both for the details, and both are VESA
documents, so they belong in [standards/vesa/](../standards/vesa/) rather than in a question. Both
are in VESA's own public standards collection, kept at the Internet Archive (item
VESAPublicStandards, files `VBE/VBEDDC11.PDF`, VBE/DDC 1.1 of 18 November 1999, and
`VBE/VBEPM10.pdf`, VBE/PM 1.0 of 4 February 1994); copies sit in the main checkout's
standards/vesa/, not yet added to the repository. VGADOC's
[VESA.TXT](../standards/thoegersen/VESA.TXT) also covers 4F10h. The wiring of the DDC lines on each board (#136) can be measured at the general output port
pins.

### Q-2026-11-28-2: 4F15h (VBE/DDC) on the 764 boards (answered, 28 November 2026)

**Background:** issue #136 wants a real EDID read. The function itself is defined by VBE/DDC 1.1,
which the question cites although the copy is not committed to this repository (owner, 28 November
2026). What only the dirty side can say is how 4F15h behaves on our three 764 boards and which bits
carry the DDC lines there. The answer may be that the boards have no DDC path; then the 764 keeps
the AX = 014Fh stub and #136 covers the V+ and V2 (the MMFF20h serial port) only.

**Answer:** VBE-84 (export 7851ace, owner decision DDC-NONE): without reachable DDC lines BL =
00h returns AX = 004Fh, BX = 0000h, and every other subfunction 014Fh. The ROM does so from issue
#189 group H. The board wiring can still be measured at the general output port pins (spec A open
question 9).

**Deferred, not asked yet (owner, 28 November 2026):** AH=0Eh in the direct colour modes (#77;
the owner wants it, the question waits) and 4F10h (VBE/PM, #81, FDAPM VGAOFF). Output in 104h
(#75) is asked only if the survey #73 finds programs that use it. The survey found none, and the
owner asked it all the same on 1 December 2026, after Q-2026-11-25-6 led to D2 = 1 in the packed and
direct colour modes (PR #238): Q-2026-12-01-1.

### Q-2026-11-28-4: 4F15h (VBE/DDC) on the Trio64V+ boards (open, 28 November 2026)

**Background:** issue #136. Both V+ boards are strapped for LPB mode (CR6F = 1Eh), where the V+ has
its Serial Port register for DDC2 and I2C (V+ 12.6, MMFF20), so VBE-84 does not cover them and the
ROM's "no DDC" answer rests on no rule there. Milestone 7 judges DDC on the 775 (GW503A); the
Trio64V2 has the same serial port, so one DDC2 routine may serve both chips. The owner chose to ask
(28 November 2026) after the V+ features were reviewed: the graphics engine, the streams processor,
the LPB itself, packed 24 bits/pixel and the host pass-through are left to drivers, and DDC is the
one V+ addition for the ROM.

**Plan while open:** keep VBE-84's answers on the V+. CR6F bit 2 = 1 on both boards, so the register
is at its MMIO address only unless bit 2 is cleared; in real mode the old MMIO window (CR53 bits 4-3
= 10b, A8000h-AFFFFh, V+ 15.3.1) reaches offset FF20h at AFF20h. Part (3) can also be answered on
the clean side: drive MMFF20 bits 1-0 on a card and read the lines, or trace pins 205 and 206 to
the connector.

### Q-2026-11-29-1: a minimal VBE 2.0 with a linear frame buffer (open, 29 November 2026)

**Background:** the owner asked (29 November 2026) what a minimal VBE 2.0 would cost and chose to
ask for its rules; this lifts the scope of 24 November 2026 (VBE 1.2 only, the linear frame buffer
off) once the rules come back. The ROM had about 4.3 KB free at 0.8.0 (main 02f86c6, 2FD0h-40BAh);
the estimate for 4F00h, 4F01h, 4F02h/4F03h with bit 14, 4F05h and 4F07h in a linear mode, 4F09h and
4F0Ah is 700 to 1,000 bytes, 4F0Ah (32-bit code for 4F05h, 4F07h and 4F09h) the largest part. All
four chips have linear addressing (Trio32/64 13.1, V+ CR58, V2 3.5).

**Plan while open:** nothing changes in the ROM. The tools need a way to reach the linear window
above 1 MB (INT 15h AH=87h) to check it on the cards, and the emulator a linear frame buffer to
judge it there; both can be prepared without the rules.

### Q-2026-11-29-2: support for the Trio64V2/DX (86C775) (open, 29 November 2026)

**Background:** the owner asked (29 November 2026) for a question on how to support the 775; the
775 cards are out of the current card runs. Two facts from the V2 book make it more than a new ID
check: the PCI device ID 8901h does not match our image's 8811h (a PCI 2.1 system BIOS skips the
image), and the subsystem ID is read from ROM bytes C0040h-C0043h until the video BIOS copies them
to CR81-CR84 and clears CR37 bit 2 (V2 3.8), where our image has code.

**Plan while open:** nothing changes in the ROM or the card runs. The emulator's Trio64V2 model
(`--chip 775`) stays as it is.

**Update, 2 December 2026:** issue #260 makes the 775 a target: its own image (`.vbi`) and make
target, reusing the 764/765 code. The question was narrowed: part (1), one image for all three
chips, is withdrawn; the GX (86C785) is left out (no card); the V2 data book already gives the
CR36 bits 3-2 memory types, the 2 MB limit (CR69 bit 3 reserved), the MCLK limits (3.1.2), the
340 MHz DCLK PLL (3.6), the subsystem ID mechanism (3.8), the serial port at MMFF20 and its own
"the BIOS must" lines (SR1A bit 4 = 1 at reset, CR26 = 00h at each mode set after CR39 = A5h),
and the clean side cites the book for those. The V2 chip rows went to a question of their own,
Q-2026-12-02-1.

**Plan while open (from 2 December 2026):** the make target, the 8901h PCI data structure and what
the data book requires can be built and run in the emulator (`--chip 775`) before the answer; no
775 card run has been made yet.

### Q-2026-12-02-2: where 4F07h puts the start's bits 19-16 (open, 2 December 2026)

**Background:** issue #266 item 1 and reinvga/86Box#4. 86Box lost a CR69 start after a CR31 or CR51
write; the fix is 86Box/86Box#9304, which follows the data book and stands whatever the answer. In
86Box only the clean ROM showed the fault in Descent: every stock BIOS of the Trio64, Trio64V+ and
Trio64V2/DX cards showed the picture right (picture only, 2 December 2026). The owner asked whether
that hints at a rule we follow differently from the stock BIOSes, or a missing rule. CR69TEST (the
register test sent with the 86Box pull request) shows the 86Box fault with any BIOS, so the fault is
86Box's; the question is only about what the ROM should leave in the registers.

**Plan while open:** nothing changes in the ROM. If the answer gives the old fields (or both), the
4F07h set and get (VBE-64, VBE-67) change, with VALIDATE's '4F07 start' test.

### Q-2026-12-02-1: the Trio64V2 chip rows (open, 2 December 2026)

**Background:** issue #260. The cleanroom export of 28 November 2026 (7851ace) has no `V2-` row in
[chip-rules.md](../fact-base/s3/chip-rules.md): its allowlist lets the citations of V2-CLK-1, V2-PLL-1 and V2-REG-6 stand without
clearing the rows, and the other chip rows outside milestones 1-4 did not cross (CH-8). The ID-INF
owner decision cuts the INF parts of VP-ID-1 and V2-ID-1. With the 775 now a target the scope
reason no longer holds, so the question asks for every `V2-` row, not only the four whose IDs leaked
through as citations, and for CLK-1 on the Trio64V2 (its chip column stops at UV+).

**Plan while open:** where a V2 rule is needed before the answer, the ROM cites the V2 data book
section directly ([src/rom/CLAUDE.md](../src/rom/CLAUDE.md) allows a data book section as the source).

### Q-2026-12-01-3: CR31 bit 2 in the packed and direct colour modes (open, 1 December 2026)

**Background:** issue #186. With CR31 = 09h (MODE-127) the packed and direct colour modes wrote no
faster than the planar modes; CR31 = 0Dh (bit 2, the 16-bit path the standard modes have had since
0.8.9) doubled their 32-bit writes on the DSP-3364P and passed VALIDATE and VBESHOW there. MODE-127
gives bit 2 = 0 as a "should", and the data book names the bit only for text modes.

**Plan while open:** the ROM sets CR31 = 0Dh in these modes as a project choice (owner, 1 December
2026; the ROM pull request after PR #245), with card runs on the VI-940 (1 MB), the VI-941B and a
Trio64V+ before the issue is closed. If the answer says bit 2 must be 0 there, the ROM goes back to
09h.

### Q-2026-12-01-4: SRA bit 7 at 57 MHz and above (open, 1 December 2026)

**Background:** issue #186. The build turns SRA bit 7 off from 57 MHz on (`build.py mclk_sra`, the
data book's "less than 57 MHz"; spec A open question 5 records it as allowed but not needed there
on the VI-940, but that board has only run at 55 MHz or below in our card runs (owner, 1 December
2026), so the DSP-3364P is the only evidence above 57 MHz: RUNTESTS 183/0/0 and every picture right
with the bit on at 70 MHz). On the DSP-3364P at 70 MHz the bit decides whether the clean ROM is slower or faster than
the stock BIOS in the standard modes (test image `x70s.vbi`). The usual builds run at 55 or 60 MHz,
and 60 MHz is above the limit too.

**Plan while open:** nothing changes in the ROM. Card runs of a 60 MHz pair (bit off and on) on the
VI-940 and the DSP-3364P gather more evidence for the answer.

### Q-2026-12-07-1: the Trio64V+ overlay after a desktop mode change (open, 7 December 2026)

**Background:** issues #297, #313 and #314. On 7 December 2026 the owner reproduced both faults
on the STB with ROM 0.9.12 and found neither with the card's own BIOS. Only that pass or fail
result was used. The VGALOG and VGAREGS files of the stock BIOS run were deleted unread
([cleanroom-process.md](../cleanroom-process.md): the clean side does not read the results of runs of the vendor BIOSes). The
#297 bar shows with no INT 10h call at the switch to full screen, so the cause is state the ROM
leaves, not what it does at that moment. The first suspect is CR53 = 00h in the mode set (MODE-152,
CONV-15): it turns off the new MMIO (bit 3), through which the driver reaches the Streams
Processor. Overlay writes the driver makes before it turns it on again would be lost. MODE-152 gives
its reason for bit 4 only (the MMIO window over A0000h-AFFFFh); the new MMIO sits at the linear base
plus 16 MB. The other candidates are CR67 bits 3-2 = 00b and the MM8180-MM81FC registers the ROM
never writes (Q-2026-12-06-1). The VGAREGS `/M` read after Restart in MS-DOS mode that was meant to
show the Streams Processor after fault B failed (issue #316).

**Plan while open:** no ROM change before the answer or an owner decision. On the card with the
clean ROM: VGAREGSW `/W` running in Windows during the reproduction, to see whether and when the
driver sets CR53, CR58 and CR67 again after each mode set; the same steps on the Hercules Terminator
64. If the driver relies on the new MMIO staying on, a test ROM that keeps CR53 bit 3 as found in a
VESA mode set while Windows runs (bit 4 still 0) would need an owner decision against MODE-152.

### Q-2026-12-10-1: a ROM that finds too little memory (open, 10 December 2026)

**Background:** the owner asked whether a PCI option ROM can report a failure to the system BIOS
when the card has less memory than the chip's smallest size. PCI 2.3 6.3.3.1.2 gives one way only:
setting the size byte to 00h removes the ROM. There is no return code. For the primary VGA that probably leaves
no video at all, which may be worse than A-5b's 1 MB fallback with a working text console. `mem_size`
([memsize.inc](../src/rom/s3-trio64/post/memsize.inc)) has no failure exit: when the 1 MB candidate fails,
the code stays and POST goes on. Nothing on the card catches a ROM that finds too little memory.
S3TESTS's VRAM test stops at TotalMemory. The emulator returns the strapped size whatever CR36
holds (POST-15's "not checked"), so it cannot show the case either.

**Plan while open:** no ROM change. Once answered: an emulator model whose memory ends at the fitted
size (reads past it float, as POST-15's row asks for), a rom_test of the answer, and a post-run check
in the tools that the page above TotalMemory is absent or aliased. If the answer is "remove itself",
first find out on the test machine with a test ROM what its system BIOS does with a VGA ROM of size 0.

### Q-2026-12-13-1: the ROM's identification and compatibility (answered, 17 December 2026)

**Background:** does the identification a video ROM carries, such as the mark Ferraro Table 9.23
gives at C000:001Eh, affect compatibility? ROM-9 and spec A open question 13 left it out, because
no client was known to need it; the clean side never looked for one. From 0.9.19 the ROM carries
"IBM" at 1Eh anyway (owner, 13 December 2026), and the PCI data structure moved from 20h to 24h to
make room ([vga/rom.asm](../src/rom/vga/rom.asm) header). The test `rom.image.driver_reads`
allows these three bytes in ROM-14's first 320.

**Plan while open:** the ROM keeps the mark; the answer is to name the programs and record the mark
in the rules.

**Answer:** ROM-9 and ROM-10 (export 89e28ec, decision ROM-IBM, 15 December 2026): the image may
carry "IBM" at 1Eh-20h, allowed, not required, and it is the one exception to ROM-10's "no BIOS
vendor name". The answer names no program that tests the mark, and ROM-14 was not amended. The
owner keeps the mark and accepts the answer (17 December 2026): ROM-14 is read as not covering
"IBM", which makes none of these boards. The ROM, `rom.image.driver_reads` and bios.md cite it
(issue #415, PR #429).

### Q-2026-12-18-1: SRA bit 7 above 57 MHz in every write path (open, 18 December 2026)

**Background:** issue #467. With the performance priorities set (performance.md, "What we tune
for": VESA first, then 13h and Mode X), the DSP-3364P at 69.80 MHz is the one board where our 13h
and Mode X writes are well below stock (-16 % to -21 %). The cause is SRA bit 7 off above 57 MHz.
Open question 17 (Q-2026-12-01-4) allows the bit there. The data book's "less than 57 MHz", read
with SR15 bit 7 bypassing "the VGA logic", suggests the bound lies in the VGA write path. That is
the path Mode X latch copies and the planar modes use, and our tests do not run it for long.

**Plan while open:** nothing changes in the default ROM. Under #467, a test build with the bit on
at the board's clock is run on the DSP-3364P: VIDSPEED, RUNTESTS and a long latch-copy and
write-mode soak. The VI-941B waits for Q-2026-12-17-3.

**Card run:** decision SRA7-ALL (owner, 18 December 2026) sets the bit at every MCLK from ROM 1.0.5.
WRSOAK found no wrong byte on the DSP-3364P at 69.80 MHz (#467) and on the VI-941B at 59.96 MHz
(#463), three 60-minute runs each: cold, warm, and with the bit cleared after POST.

### Q-2026-12-18-2: what milestone 11 needs (open, 18 December 2026)

**Background:** the owner wants milestone 11, the 64 KB linear window at A0000h behind the banked
window in the packed and direct colour VESA modes (spec C VBE-85 to VBE-90; clean-room.md,
milestone 11). The VESA modes come first in performance.md's "What we tune for", and VBE-85 gives
about three times the 32-bit write speed. The specification leaves open how the window sits with
T64-REG-2 (CR59/CR5A unchanged), BAR0 while the window is in use (VBE-90, a project choice), the
Trio64V+ and 1 MB boards, and 4F04h, 4F06h, 4F07h and text output with the window in use.
VBE-87 keeps mode 13h and Mode X on the VGA path, so the window does nothing for them.

**Plan while open:** nothing changes in the ROM. The answer decides the design. Then an issue
implements it: the window, BAR0 handling (M11-BAR0) and the milestone's evidence.

### Q-2026-12-18-3 to Q-2026-12-18-5: fact-base review of issue #473 (open, 18 December 2026)

**Background:** issue #473, a read-only review of fact-base/. Checked against main (bc995be) and the
export 89e28ec: the "3?Ah" typo (V2E-47), BDA-2 against VBE-45 and S3M-1 on 0040:0049h, and the
cited open questions that no file holds are all in the export as well, so an edit in fact-base/ only
would be overwritten at the next import. The missing questions were never on the clean side
(`git log -G` over every spec A/B/C file finds no entry for them), contrary to the issue's "after the
common/s3 split". The issue's fourth point, mode 81FFh (V2E-81), is spec E open question 9, an owner
decision, and is not asked here: the ROM reports VBE 1.2 (VBE-22), so V2E-2 and 81FFh do not apply
yet.

**Plan while open:** no ROM change; the ROM already does what VBE-45 and S3M-1 ask for 0040:0049h.
Close #473's points 1-3 when the answers are imported.

### Q-2026-12-19-1 to Q-2026-12-19-4: fact-base defects of issue #475 (open, 19 December 2026)

**Background:** issue #475, the documentation defects split out of the velocity9x source check
(#474: B17, B18, B20, B22, C17, D10 and the VBE-80 and VBE-132 entries). Checked against main
(0a9685b) and the export 89e28ec: every defect is in the export as well, so an edit in fact-base/
only would be overwritten at the next import. None was asked before. The two OEM-n sets describe the
same 4F14h functions twice, so the question asks for the duplicates to be marked. The undefined VBE
IDs (more than the issue lists: also VBE-7 to -9, -13 to -19, -29, -38, -39) are not cited anywhere;
the question asks whether they were withdrawn. VBE-132 and part A question 11 disagree only when the
0.9.15 observation is read as the present ROM.

**Plan while open:** no ROM change. The ROM already answers 4F08h with BH = 06h for every BH (VBE-80
as written) and ends the mode list with two FFFFh words (VBE-132). If the answer to Q-2026-12-19-3
is 014Fh for BH = 0 to 5, an issue changes vbe_dac. Close #475 when the answers are imported.
