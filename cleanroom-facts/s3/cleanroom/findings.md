# Findings on the clean ROM

What the dirty side found when it checked the clean ROM of a return export, in the form
[return-export.md](return-export.md) RX-27 sets: the rule that fails, the call and its inputs, what
the clean ROM returned, and what a program must see. A finding is behaviour only. It says nothing
about how any BIOS is built and suggests no change to the clean ROM's code. The rule it names is the
requirement; the finding only points at it. A finding is taken out of this list once a later return
export shows the clean ROM meeting the rule.

Checked: the ROM of the return export of clean commit `8d8adeb317469bd703c3ae623f6b7aef4131f894`
(`86c764p.vbi`, SHA-256 `08e6b05046f426f211ce269483bd44a5ee88e83fbf854fd5800e5890469177dd`), in the
emulator, model 86C764-P, 2 MB, on 25 November 2026. It meets every rule of the earlier findings
(MODE-23, MODE-28, TAB-31, B09-12, B01-7, BDA-20, MODE-113 (all modes)), so they are taken out.

Checked again with a wider set of probes on 26 November 2026 (the same ROM, models 86C764-P and
86C764, 1, 2 and 4 MB). Each finding below was reproduced by two independent probes.

Checked again on 28 November 2026 on the ROM of the return export of clean commit
`81c6ea155f8633bf49e6cb7f405106d54c4bcb99` (`86c764p.vbi`, SHA-256
`607c912f0954fb3bc727608ed4081b67399cefd5789674f6f2cd54740a84b384`), model 86C764-P, 2 MB: every
finding below still holds, with the same values.

Checked again on 28 November 2026 on the ROM of the return export of clean commit
`6f49759adb5ece92413ca21aa3e9fc94bde62dde` (`86c764p.vbi`, SHA-256
`f816b36eceb317fefce612675b22a9a95c768c4b3ef86b26b97c22f89428056f`), model 86C764-P, 1 and 2 MB:
every finding below still holds, the nine of the issue 384 decisions included, with the same values.

Checked on 28 November 2026 against the rules of the decisions M10F-1, DDC-NONE (VBE-84) and VP-A3
(part A POST-39, POST-44 to POST-50), the same ROM (6f49759a), models 86C764-P and Trio64V+, 2 MB: the
five findings in the last rows below. It meets POST-49 (CR67 = 00h) and POST-50 (CR53 = 00h and
CR58 bit 4 = 0 after POST, also from the Trio64V+'s PCI power-on values CR53 = 08h and CR58 = 10h),
and on the card MODE-152 (bench run #391) and WINB-1 (VBE-32, VBE-50).

Checked on 2 December 2026 on the ROM of the return export of clean commit
`fd847a9aaa20bde57eb35df55614e7de50b578b6` (`86c764_or_765.vbi`, SHA-256
`ab5bab50c93f7f1f8d17813357f8f14d3803c32a41d8f4beee77b786d0ec550b`), models 86C764-P and Trio64V+, 1 and
2 MB: it meets the rules of every earlier finding but M10F-1 (CONV-9, B01-5, POST-27, POST-34, POST-17,
POST-1, BDA-18, TAB-22, B1A01-1, CONV-14, BDA-14, B1013-2, B01-9, B01-10, B09-10, B09-1, B09-13, VBE-84,
POST-44, POST-39, POST-47, POST-46), so they are taken out. Two findings added on "should" rows:
POST-23 (the MCLK of the default build) and MODE-127 (CR31 bit 2 in the packed and direct colour
modes, which the clean side's question Q-2026-12-01-3 asks about).

On 2 December 2026 the owner withdrew M10F-1 (decision M10F-2: 10Fh may be offered), so the clean ROM of
fd847a9a meets that rule as changed and the row is taken out. The same day the owner made 54.9 MHz the
default MCLK input (decision MCLK-55, POST-23: 54.89 MHz, below the data book's 55-57 MHz range of
T64-MEM-4); the clean ROM of fd847a9a loads 55.04 MHz without an MCLK input, so the POST-23 row stays.
A further check of the same ROM added MODE-137 (all modes) (the display FIFO of 113h and 114h with
1 MB) and widened MODE-127 to every packed and direct colour mode.

Checked on the cards on 3 December 2026 (bench run #411: the same ROM of fd847a9a on two Trio64V+
cards with 2 MB and three Trio64 cards with 1 and 2 MB): POST-23, MODE-127 and MODE-137 (all modes)
hold there with the same values. One finding added: VBE-65 with 1 MB, seen on the 1 MB card and in the
emulator, models 86C764-P and Trio64V+.

On 4 December 2026 the owner allowed CR31 bit 2 = 1 in the packed and direct colour modes (decision
CR31-2, MODE-127), so the clean ROM of fd847a9a meets that rule as changed and the MODE-127 row is
taken out. The same day the owner made the build skip the memory clocks from 55 to 57 MHz (decision
MCLK-SKIP, POST-23): the 55.04 MHz of the POST-23 row lies in that range.

Checked on 8 December 2026 on the two ROMs of the return export of clean commit
`cefce1d837b33d763b50f3ac3baa60825663818e`, one image per chip: `86c764.vbi` (SHA-256
`842d21e0f9b685bf557ca3bb74916c5e39966a924568c920b4421e4732089a64`, model 86C764-P) and `86c765.vbi`
(SHA-256 `de62cacf85dfc2dbdea716a86ab6a1612fae63c8226256be09f5128caf6aa0dd`, model Trio64V+), 1 and
2 MB. Both meet POST-23 (SR10 = 41h, SR11 = 2Ch: 54.89 MHz) and VBE-65 (the set with DX = 3000 in 101h
is accepted with 1 and 2 MB, the start above FFFFFh is refused), so those rows are taken out. MODE-137
(all modes) still fails with the 86c764 image, now in other modes than before. One finding added for the
86c765 image: MODE-153. The same day the owner had the Trio64V+ display FIFO rule revisited (decision
VP-FIFO-2): MODE-153 now gives one CR54, 30h, in every mode, and the row states the finding against
that rule (the clean ROM fails it as it failed the rule before).

Checked again on 11 December 2026 on the two ROMs of the return export of clean commit
`4b2203f65e9e2cde3a4b078382925a255d8db43f`: `86c764.vbi` (SHA-256
`9503cf9a84c0da8d0ddd1447dc5ec97e119ce83045112cb0a188c78f6b4f58e8`, model 86C764-P) and `86c765.vbi`
(SHA-256 `edab816f18528150363fd611661ee139124985d0f25e491933fe8e9d7c0a1d25`, model Trio64V+), 1 and
2 MB. Both rows hold for them with the same values; every other rule checked passes.

Checked on the cards on 12 December 2026 (bench run #441: the two ROMs of 4b2203f6). The 86c764 image
on two 86C764-P cards, one with 1 MB and one with 2 MB, and an 86C764X card with 2 MB: CR54 after
every 4F02h of VBESHOW's mode list (13 modes with 1 MB, 18 with 2 MB) equals the emulator's run of the
same image with the same memory, so MODE-137 (all modes) holds on the 1 MB card with the same values.
VALIDATE /V /S gives no FAIL on any of the three. With both images, AX=1012h wraps past entry FFh on
five cards of the two chips, as B1012-2 asks. MODE-153 was not checked on the cards: it waits for an
image that meets it.

Checked again on 12 December 2026 on the two ROMs of the return export of clean commit
`ab80517ff748aae58bdb7a15b86e0742c2b5a435`: `86c764.vbi` (SHA-256
`e462fead987fc4b172b16f97864fcdc094677932bb718da5e0543c34b49748b8`, model 86C764-P) and `86c765.vbi`
(SHA-256 `c7ae53bc7e9fd0f2279ec9f92d48ed234efe5d5a2aa1278e32dc8b17e5faae0f`, model Trio64V+), 1 and
2 MB. Both rows hold for them with the same values; every other rule checked passes.

Checked on 12 December 2026 against the rules of the decisions VBE-PM, PM-STATES, PM-LASTS and
PM-SYNC (part C VBE-92 and VBE-133 to VBE-136), the same two ROMs of `ab80517f`, the 86c764 image
with model 86C764-P and the 86c765 image with model Trio64V+, 1 and 2 MB. Both meet VBE-92 (BX =
0710h, nothing changed), VBE-133 (SR0D bits 7-4 = 0001b, 0100b and 0101b after POST and in modes
03h, 12h, 101h, 103h and 105h, whatever MISC bits 7-6 hold; bits 3-0 kept; no other register
changed), VBE-134 and VBE-136 (BH = 03h, 05h, 08h, 10h, 80h and FFh and BL = 03h, 04h, 80h and FFh
give 014Fh and change nothing; CX = 0001h, 0002h, 00FFh and FFFFh give the result of CX = 0000h; the
indexes and the locks as found). They meet VBE-135 for the 49 other INT 10h calls tried (AH=01h to 1Ch,
4F00h, 4F01h, 4F03h to 4F0Ah and 4F15h; AH=12h BL=36h and AH=11h among them), for AX=1C02h, for a
refused mode set (AH=00h with AL = 7Fh, 4F02h with 017Fh) and for a 4F04h restore. Two findings added, on one behaviour: a mode
set clears SR0D bits 7-4, so it writes SRD (MODE-150) and the power state ends there (VBE-135).

| Rule | Call and inputs | The clean ROM returned | A program must see |
| --- | --- | --- | --- |
| MODE-137 (all modes) | 1 MB of video memory, the 86c764 image, model 86C764-P; AX=4F02h with BX = 0111h or 0114h; read CR54 | 0111h: CR54 = 20h (M = 4); 0114h: CR54 = 10h (M = 2). The 15-bit modes of the same resolutions, 0110h and 0113h, give the M of the bound (30h, 18h), and so does every other packed and direct colour mode with 1 and 2 MB | 0111h: CR54 = 30h (M = 6), the bound with F = 64, P = 25.057 MHz (640x480 as programmed, MODE-119), B = 2 at the MCLK POST loaded (54.89 MHz); 0114h: CR54 = 18h (M = 3) with P = 40.091 MHz (800x600). The row gives M as the value of the bound, not as an upper limit |
| MODE-153 | The 86c765 image, model Trio64V+ (LPB mode), 1 and 2 MB; AX=4F02h with BX = each packed and direct colour mode 4F00h lists, and AH=00h with 03h, 12h and 13h; read CR54 | CR54 other than 30h in all 27 VESA calls, with bit 2 = 1 in 26 of them. 2 MB: FCh (V+ M = 63) in 100h, 101h, 103h, 105h, 10Dh-111h, 113h, 114h; BCh (55) in 107h; ECh (61) in 112h; 14h (34) in 115h; 64h (44) in 116h and 117h. 1 MB: FCh (63) in 100h, 101h, 103h, 10Dh, 10Eh; ECh (61) in 10Fh, 110h; 64h (44) in 105h; 24h (36) in 111h; 14h (34) in 113h; 90h (18) in 114h. The VGA modes give F8h (31) | CR54 = 30h in every mode, VGA and VESA, with 1 and 2 MB: the 6-bit V+ M = 6 MCLKs, bit 2 = 0 (MODE-153 as changed by decision VP-FIFO-2, 8 December 2026) |
| MODE-150 | Both images, models 86C764-P and Trio64V+, 1 and 2 MB; SR0D bits 7-4 = 0001b, 0100b or 0101b (set with AX=4F10h BL=01h and BH = 01h, 02h or 04h, or written with SR8 unlocked), then AH=00h with AL = 00h-07h, 0Dh-13h, 83h or 92h, or AX=4F02h with BX = each mode 4F00h lists, also with bit 15 set; read SR0D | SR0D bits 7-4 = 0000b after every one of these mode sets that succeeds; bits 3-0 as before (5Fh before gives 0Fh; 0Fh, 03h, 02h and 01h before stay as they were). A 4F02h refused with 014Fh leaves SR0D as it was | SR0D as it was before the mode set, all eight bits: a mode set does not write SRD (MODE-150) |
| VBE-135 | Both images, models 86C764-P and Trio64V+, 1 and 2 MB; AX=4F10h BL=01h with BH = 01h, 02h or 04h, then one of the mode sets of the MODE-150 row, then AX=4F10h BL=02h | AX = 004Fh, BH = 00h (on), SR0D bits 7-4 = 0000b: the mode set ended the state | BH = the state set before the mode set (01h, 02h or 04h), with SR0D bits 7-4 unchanged: the state lasts through AH=00h and 4F02h, with or without bit 7 or bit 15 (VBE-135, should) |

Written 23 November 2026; emptied with the export of 8d8adeb3 on 25 November 2026; five findings added
on 26 November 2026; checked again with the export of 81c6ea15 on 28 November 2026; nine findings added on 28 November 2026
for the rules of the issue 384 decisions (decisions-milestones-1-4.md), which cross with them; all fourteen
checked again with the export of 6f49759a on 28 November 2026; five findings added the same day for the rules of the
decisions M10F-1, DDC-NONE and VP-A3, which cross with them; eighteen taken out with the export of fd847a9a on
2 December 2026 and two added (POST-23, MODE-127); M10F-1 taken out the same day with the decision
M10F-2; POST-23 kept with the decision MCLK-55 (54.9 MHz), MODE-127 widened and MODE-137 (all modes)
added the same day; checked on the cards with bench run #411 and VBE-65 added on 3 December 2026; MODE-127
taken out with the decision CR31-2 on 4 December 2026; POST-23 and VBE-65 taken out, MODE-137 (all modes)
changed and MODE-153 added with the export of cefce1d8 on 8 December 2026; the MODE-153 row restated the
same day for the decision VP-FIFO-2; checked on the cards with bench run #441 on 12 December 2026, and
with the export of ab80517f the same day; MODE-150 and VBE-135 added the same day for the rules of the
decisions VBE-PM, PM-STATES, PM-LASTS and PM-SYNC, which cross with them.
