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

Checked on 15 December 2026 on the two ROMs of the return export of clean commit
`f4155473b08bd3cf286344983e6a22a0a9ea1913`: `86c764.vbi` (SHA-256
`b9dff0c31d17f20660f3e6cc26f486dfbd4b3bee96f20a6450f0e0a5600d7d8e`, model 86C764-P) and `86c765.vbi`
(SHA-256 `39e28ccdc3318e46d5b86d1c37bba31d438958c80abe9fb43a01bc668009b854`, model Trio64V+), 1 and
2 MB. Both meet MODE-137 (all modes) and MODE-153 in all 27 calls each, and MODE-150 and VBE-135 in all
75 cases per image and memory size (AX=4F10h BL=01h with BH = 01h, 02h and 04h, then AH=00h with AL =
00h-07h, 0Dh-13h, 83h and 92h or 4F02h with 0100h, 0101h, 0103h, 0105h, 0111h, 0114h, 8101h and 8103h:
SR0D unchanged and BL = 02h returns the state set), so those four rows are taken out. One finding added:
both images are built without an MCLK input and load 50.11 MHz where POST-23 gives the default input
54.9 MHz; the clean side's question Q-2026-12-13-2 asks for that default to change.

The same day the owner made 50 MHz the default MCLK input on every chip (decision MCLK-50, POST-23), so
both images meet POST-23 as changed and the row is taken out; and decided that a mode set of 0Dh-13h
leaves 0040:0065h and 0040:0066h as they were (decision B0B-KEEP, B0B-8). Both images write them in
those modes: one finding added.

Checked on 20 December 2026 on the reinVGA 1.0.5 ROM `86c765_m50.vbi` (sign-on `reinVGA-1.0.5-3966934e`,
SHA-256 `84d580c837cba97a59e27a60363083aa8f1683d3d964fcf59236b83f3219287b`), model Trio64V+ with CR2F =
54h, 1 and 2 MB, against POST-63, added the same day for ENG-6 (the data book update ER010-B item 4:
BEE8h index D and E reach the engine only with a command issued after the write), which crosses with it;
and on a Trio64V+ board reading CR2F = 54h with the same ROM (#490). One finding added.

Checked on 20 December 2026 on the two ROMs of the return export of clean commit
`8384db8d54a3b54b73ba31fccf76526a150c767c`: `86c764_m50.vbi` (SHA-256
`fde9eb9d83a311646cd83acee9a40a45d57d0e958941d97d14c6e08f144e8ab9`, model 86C764-P) and `86c765_m50.vbi`
(the image above, model Trio64V+), 1 and 2 MB. Both meet B0B-8: with 5Ah put in 0040:0065h and
0040:0066h, AH=00h with AL = 0Dh, 0Eh, 0Fh, 10h, 11h, 12h or 13h leaves 5Ah in both bytes, and 00h, 03h and 07h
give the values B0B-8 and BDA-10 ask; the row is taken out. `86c765_m50.vbi` still fails POST-63, with
CR2F = 54h and 41h, 1 and 2 MB, in all 20 calls: the row stands, restated for that image.

| Rule | Call and inputs | The clean ROM returned | A program must see |
| --- | --- | --- | --- |
| POST-63 | `86c765_m50.vbi`, model Trio64V+ with CR2F = 54h and 41h, 1 and 2 MB: POST, then 4F02h with BX = 8101h, 8114h, 8111h and 8103h (memory not cleared, as the Windows 98 S3 display driver calls it); count the graphics engine commands (9AE8h, by OUT or through the Trio64-type MMIO window, CR53 bit 4; the model has no linear address space, so it does not see the new MMIO) after the last engine reset (42E8h bits 15-14 = 10b) and the last BEE8h index D or E write. Also 4F02h 0101h and 0111h (memory cleared) and AH=00h 03h. On the boards: POST, then Windows 98 SE with its S3 display driver, on the one reading CR2F = 54h (Hercules Terminator 64) and the one reading 41h (STB Powergraph 64) | No engine command at all at POST, so none after the engine reset and the BEE8h index D and E writes; none in those mode sets either (each returns AX = 004Fh), and none resets the engine again. 4F02h 0101h and 0111h, which clear memory, each issue one engine command after the reset and the D/E writes; AH=00h 03h issues none. On the CR2F = 54h board the driver's fills and screen-to-screen blits did not land while its CPU writes did, on most boots. Each of these, done in DOS before Windows started, made them land on every boot tried: one engine command by OUT 9AE8h or through the Trio64-type MMIO window, with draw on or off; 4F02h 0101h with the clear, then mode 03h. An engine reset by CR66 without a command did not. The CR2F = 41h board does not show the fault (owner, 20 December 2026). Card runs on the CR2F = 54h board, WRENCH with GDI and DirectDraw, 3 passes ([results/490-WRENCH](../../s3/results/490-WRENCH/)): the clean ROM ERRORS 35 (`765-HERC-REIN`); each fill, blit and frame test that fails there passes with the board's own BIOS in a run of the same EXE, and the video memory check fails with both (`765-HERC-STOCK/STOCK.txt`, which also gives that BIOS's scores and step rates); the clean ROM with one engine command in DOS before Windows ERRORS 0 (`765-HERC-REIN-CMD`) | After the engine reset and the BEE8h D/E writes, POST issues one graphics engine command and waits until the engine is idle (POST-63, POST-33, ENG-6) |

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
decisions VBE-PM, PM-STATES, PM-LASTS and PM-SYNC, which cross with them; MODE-137 (all modes), MODE-153, MODE-150 and VBE-135
taken out and POST-23 added with the export of f4155473 on 15 December 2026; POST-23 taken out and B0B-8 added the same day for the decisions MCLK-50 and B0B-KEEP, which cross with them; POST-63 added on 20 December 2026 for the rule of that day for ENG-6 (the update ER010-B item 4), which crosses with it; B0B-8 taken out with the export of 8384db8d the same day.
