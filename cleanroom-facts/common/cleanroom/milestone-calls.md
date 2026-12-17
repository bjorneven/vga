# The INT 10h calls of the milestone programs (card record of 2 November 2026)

What the host BIOS and the programs of milestones 2-4 ask of the video BIOS
([`cleanroom-facts/common/clean-room.md`](../clean-room.md) "Decisions", #145); milestones 2-4 were recorded on a card with VGALOG
in memory mode on 2 November 2026, and recorded again, with milestone 2 widened to the programs of
M2-SCOPE, on 20 November 2026 (M2-REC). "The contract" lists the calls as the programs make them: inputs only, and
what the standards say they must return. It crosses to the clean side after the leak review. The
provenance and what our ROMs answered stay on the dirty side.

Milestone 2 is recorded for the programs of M2-SCOPE: the shell, `DIR /P`, `DIR /W`, MORE
through redirection and through a pipe, EDIT, and CTMOUSE with EDIT (below). Owner policy M2-BOOT
(`decisions-milestones-1-4.md`): acceptance boots without `CONFIG.SYS` /
`AUTOEXEC.BAT` and with an empty PATH, so shell surround (CLS, DOSKEY, ...) is out of the contract; the shell's own calls are in it.

## The contract (crosses after the leak review)

Partial black-box call observations for milestones 2-4, with required outputs from the cited public
interfaces. Counts and caller ordering describe those observations; they do not prescribe the BIOS's
internal implementation order. OBS-EDIT means the recorded card run of 2 November 2026; OBS-M2-DIRP,
OBS-M2-DIRW, OBS-M2-MORE, OBS-M2-PIPE, OBS-M2-EDIT, OBS-M2-MOUSE0 (CTMOUSE loaded) and OBS-M2-MOUSE
(CTMOUSE with EDIT) mean those of 20 November 2026; OBS-M3, OBS-M4-320 and OBS-M4-640 mean the runs of
2 November 2026 and their repetition of 20 November 2026, which logged the same calls with the same
counts (inputs and counts only). The logger omitted AH=02h, 03h, 08h, 09h, 0Ah, 0Ch, 0Dh, 0Eh and 13h;
the runs of 20 November 2026 count them, and the counts are given below. Each count covers the whole
recording, from the boot to the dump, so the shell's own text output is in it. The logger does not see
direct port writes unless `/P` or `/W` is used as noted.
Milestone 1 has no card run: its contract is the standard text set named below, from the public
sources only (decision M1-SRC).

Owner policy for 100h, and for AH=0Fh after 101h (AL = 40h):
`decisions-milestones-1-4.md`.

### Milestone 1: the host BIOS at POST (the standard text set)

Milestone 1 is the card posts: cold power-on, the host BIOS's POST text legible on the colour
monitor ([`../clean-room.md`](../clean-room.md) "Decisions", milestone 1). No card run is recorded
for it, and no graphics mode is required (no full-screen logo; decision M1-TEXT). The contract is
the standard text set below: the text functions of AH=00h and 01h-0Eh and 13h, with the POST state
the host reads from the BIOS data area and the published vectors and tables. The host's power-on
mode on a colour display is mode 03h: the IBM BIOS reference states "The power-on default mode
with a color display attached is 3" (Figure 2-4 notes, item 5, page 2-13; extract
[`primary-extracts/ibm-bios-power-on-mode-and-mono-state.md`](primary-extracts/ibm-bios-power-on-mode-and-mono-state.md)),
and milestones 1-4 run on a colour monitor (M-SENSE: no monitor sense at POST). So AH=00h with
AL=03h is the mode the POST itself needs in particular; the other standard text modes 00h-02h and
07h are supported as part of the milestone too, as the table lists. The option ROM envelope is
PCI 2.3 section 6.3 (spec A ROM-1 to ROM-9, POST-1); every other source below is public (bios-rules,
VGADOC, RBIL, the IBM book as VGATEST cites it).

| Call | What the caller needs | Source |
| --- | --- | --- |
| AH=00h, AL=00h-03h or 07h (AL=03h is the power-on mode) | every standard text mode set: registers, BIOS data area, vectors and tables, fonts, screen cleared (AL bit 7 = 0) or preserved (bit 7 = 1) | bios-rules B00-1 to B00-22, MODE-1 to MODE-16, TAB-13; VGADOC/RBIL AH=00h; IBM (VGATEST); IBM power-on mode (extract above) |
| AH=0Fh | current mode, columns, active page | bios-rules B0F; VGADOC/RBIL AH=0Fh |
| AH=01h | cursor shape (CH bit 5 = cursor off) | bios-rules B01; VGADOC/RBIL AH=01h |
| AH=02h | set cursor position | bios-rules B02; VGADOC/RBIL AH=02h |
| AH=03h | read cursor position and shape | bios-rules B03; VGADOC/RBIL AH=03h |
| AH=05h | select active display page | bios-rules B05; VGADOC/RBIL AH=05h |
| AH=06h, AH=07h | scroll the window; AL=00h over the full window clears it | bios-rules B06, B07; VGADOC/RBIL AH=06h/07h |
| AH=08h | read character and attribute at the cursor | bios-rules B08; VGADOC/RBIL AH=08h |
| AH=09h, AH=0Ah | write character (and attribute) at the cursor, CX times | bios-rules B09, B0A; VGADOC/RBIL AH=09h/0Ah |
| AH=0Eh | teletype output, the usual POST text path | bios-rules B0E; VGADOC/RBIL AH=0Eh |
| AH=13h | write string | bios-rules B13; VGADOC/RBIL AH=13h |

The published POST state the host relies on after the option ROM init: INT 10h vector, INT 1Dh
parameter table with the pointer at 0040:00A8h, INT 1Fh and INT 43h font vectors, the BIOS data area
fields (BDA-14 to BDA-19, B00-19) and the 8x16 font (TAB-28, POST-37; the sign-on per decision
M1-SIGNON).

Out of scope for milestone 1: every graphics mode (04h-06h, 0Dh-13h, no logo), AH=0Bh and AH=10h (the
default DAC palette is used), AH=0Ch and AH=0Dh, AH=11h, AH=12h, AH=1Ah/1Bh/1Ch and every AX=4Fxxh.
No counts are prescribed for milestone 1: the functions and their required outputs are the contract.

### Milestone 2: the shell, DIR, MORE and CTMOUSE

No mode set. In the runs booted with a one-line `AUTOEXEC.BAT` (the logger), the shell (COMMAND.COM)
made the pair AH=0Fh, AH=01h two to four times per run, at the start and at the end of the recording.
OBS-M2-EDIT was booted without `CONFIG.SYS` and `AUTOEXEC.BAT`, as M2-BOOT, with the logger started at
the prompt, and shows no shell call at all; whether the shell makes the pair on the acceptance boot
with `DIR` or MORE is not settled by these runs, so it is listed, and the clean ROM answers it. `DIR /P` and `DIR /W` make no logged call of
their own, and their text goes through the counted functions.

| Call | Input | Count | What the program needs | Source |
| --- | --- | --- | --- | --- |
| AH=0Fh | AL=00h as given | 2-4 per run | current mode (03h, 80 columns) and active page | OBS-M2-DIRP, OBS-M2-DIRW, OBS-M2-MORE, OBS-M2-PIPE, OBS-M2-MOUSE0, OBS-M2-MOUSE; VGADOC/RBIL AH=0Fh |
| AH=01h | CX=0D0Eh (AL=02h as given) | the same, each right after that AH=0Fh | cursor shape lines 13-14 | the same runs; bios-rules B01; VGADOC/RBIL AH=01h |
| AH=0Fh | AL=01h as given | 1 | current mode and columns (MORE, both runs) | OBS-M2-MORE, OBS-M2-PIPE; VGADOC/RBIL AH=0Fh |
| AX=1A00h | | 1 | AL=1Ah when supported; BL=08h for analogue-colour VGA (CTMOUSE, at load) | OBS-M2-MOUSE0, OBS-M2-MOUSE; VGADOC/RBIL AX=1A00h |

Counted, not logged (AH=02h / 03h / 0Eh); no run counted AH=08h, 09h, 0Ah, 0Ch, 0Dh or 13h:

| Run | AH=02h | AH=03h | AH=0Eh |
| --- | --- | --- | --- |
| OBS-M2-DIRP (`DIR /P`, paged to the end) | 57 | 59 | 472 |
| OBS-M2-DIRW (`DIR /W`) | 57 | 59 | 1015 |
| OBS-M2-MORE (`MORE < file`) | 27 | 31 | 488 |
| OBS-M2-PIPE (`TYPE file \| MORE`) | 71 | 73 | 434 |
| OBS-M2-EDIT (EDIT alone) | 20 | 2 | 228 |
| OBS-M2-MOUSE0 (CTMOUSE loaded) | 81 | 84 | 420 |
| OBS-M2-MOUSE (CTMOUSE, then EDIT with the mouse) | 503 | 263 | 841 |

`DIR /P` and MORE page by the screen's rows; the counts do not show whether they read the rows from
the BIOS data area (0040:0084h) or ask the BIOS, so both are covered by the cleared bios-rules. CTMOUSE's
text cursor is written into text memory, and EDIT's mouse calls are INT 33h; neither is an INT 10h
call.

### Milestone 2: MS-DOS 6.22 EDIT

EDIT started, used and left (no mode set). Text itself may go to B800h or through omitted text APIs.
The same calls in the same order in all three runs, with and without CTMOUSE; only the number of
cursor shape changes follows what was done in the editor.

| Call | Input | Count | What the program needs | Source |
| --- | --- | --- | --- | --- |
| AX=1A00h | | 1 | AL=1Ah when supported; BL=08h for analogue-colour VGA | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AX=1A00h |
| AH=0Fh | AL=1Ah as given | 1 | current mode (03h, 80 columns) | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AH=0Fh |
| AX=1130h | BH=00h | 1 | font info: CX bytes/char, DL=rows-1; ES:BP INT 1Fh | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AX=1130h |
| AX=1003h | BL=00h | 1 | blink off | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AX=1003h |
| AH=01h | CX=2000h | 9, 14 and 12 (OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE) | cursor off (CH bit 5) | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AH=01h |
| AH=01h | CX=0607h | 6, 7 and 3 (the same runs) | Apply the documented cursor-emulation semantics to the supplied 8-line-cell shape; no exact resulting CR0A/CR0B pair is specified by this contract. | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; RBIL INT 10h AH=12h BL=34h; bios-rules B12.34-1 |
| AX=1003h | BL=01h | 1 | blink on at exit | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AX=1003h |
| AH=01h | CX=0D0Eh | 1 | cursor shape lines 13-14 at exit | OBS-EDIT, OBS-M2-EDIT, OBS-M2-MOUSE; VGADOC/RBIL AH=01h |

Some BIOSes are called with AL=current mode on AH=01h (EDIT passes AL=03h); the clean ROM ignores AL in
AH=01h.

### Milestone 3: Superscape 3D Bench 1.0c

| Call | Input | Count | What the program needs | Source |
| --- | --- | --- | --- | --- |
| AH=00h | AL=13h | 1 | mode 13h, 320x200x256, screen cleared | OBS-M3; VGADOC/RBIL AH=00h |
| AX=1012h | BX=0, CX=0100h, ES:DX=table | 5 | DAC block load of 256 entries | OBS-M3; B1012 |
| AH=00h | AL=03h | 1 | back to 80x25 text | OBS-M3; VGADOC/RBIL AH=00h |

No VBE INT 10h call was recorded. Logger limits prevent treating this as exhaustive. Counted, not
logged (20 November 2026): AH=02h 8, AH=03h 10, AH=0Eh 194, nothing else.

### Milestone 4: Chris's 3D Benchmark

320x200 run:

| Call | Input | Count | What the program needs | Source |
| --- | --- | --- | --- | --- |
| AX=1A00h | | 1 | display combination; BL=08h for analogue-colour VGA | OBS-M4-320; VGADOC/RBIL AX=1A00h |
| AH=00h | AL=03h | 2 | 80x25 text | OBS-M4-320; bios-rules B00-1/B00-22 |
| AH=12h BL=34h | AL=00h | 1 | cursor emulation on; AL=12h back | OBS-M4-320; VGADOC INT 10h AH=12h BL=34h; bios-rules B12.34-1 |
| AH=00h | AL=13h | 1 | mode 13h | OBS-M4-320; VGADOC/RBIL AH=00h |
| AH=00h | AL=03h | 2 | back to text | OBS-M4-320; bios-rules B00-1/B00-22 |
| AH=12h BL=34h | AL=00h | 1 | cursor emulation on | OBS-M4-320; VGADOC INT 10h AH=12h BL=34h; bios-rules B12.34-1 |
| AH=08h | (counted, not logged) | 4 | read character and attribute at the cursor (the count does not show in which mode) | OBS-M4-320; bios-rules B08; VGADOC/RBIL AH=08h |

Counted, not logged (20 November 2026): AH=02h 8, AH=03h 9, AH=08h 4, AH=0Eh 183, nothing else.

640x480 VESA run:

| Call | Input | Count | What the program needs | Source |
| --- | --- | --- | --- | --- |
| AX=1A00h; AH=00h AL=03h; AH=12h BL=34h | as above | 1 each | as above | OBS-M4-640; VGADOC/RBIL AX=1A00h, AH=00h, AH=12h BL=34h |
| AH=0Fh | | 1 | current text mode | OBS-M4-640; VGADOC/RBIL AH=0Fh |
| AX=4F00h | ES:DI=256-byte buffer | 3 | VBE information block; AX=004Fh | OBS-M4-640; VBE 1.2 6.1/6.2 |
| AX=4F01h | CX=0100h then 0101h | 2 each | mode info; AX=004Fh; see Q100 for 100h support bit | OBS-M4-640; VBE 1.2 section 6.3; decisions Q100; part C VBE-10/30/31 |
| AX=4F02h | BX=0101h | 1 | set 101h banked, memory cleared (bit 15 clear); AX=004Fh | OBS-M4-640; VBE 1.2 section 6.4; part C VBE-40/41/43/44 |
| AH=0Fh | | 1 | after 101h; AL = 40h (this ROM's number for banked 101h) | OBS-M4-640; VBE 1.2 3; decisions Q0F |
| AH=00h | AL=03h | 2 | back to text | OBS-M4-640; bios-rules B00-1/B00-22 |
| AH=12h BL=34h | AL=00h | 1 | cursor emulation on | OBS-M4-640; VGADOC INT 10h AH=12h BL=34h; bios-rules B12.34-1 |
| AH=08h | (counted, not logged) | 4 | read character and attribute at the cursor (the count does not show in which mode) | OBS-M4-640; bios-rules B08; VGADOC/RBIL AH=08h |

Counted, not logged (20 November 2026): AH=02h 10, AH=03h 13, AH=08h 4, AH=0Eh 265, nothing else.

What follows for the clean ROM:
- **VESA mode 101h** is settable. **100h** is queryable with truthful geometry; ModeAttributes D0
  clear so it is not settable in milestones 1-4 (`decisions-milestones-1-4.md`).
- **Banking:** No 4F05h or WinFuncPtr call was observed during drawing in the recorded window-call
  trace. The program uses direct CR35 banking. After 4F02h 101h, require CR6A = 00h, CR51 bits 3-2 = 0,
  CR35 bits 3-0 = 0, and CR31 bits 0 and 3 = 1. Sources: observed client interface requirement; T32/64
  CR31/35/51/6A; part C VBE-44/VBE-53. The 4F01h window fields and far entry must describe the
  implemented interface truthfully.
- **AH=0Fh after 101h:** AL = 40h. AH=00h with AL = 40h sets banked 101h again (Q0F).
- No BIOS palette call was logged; absence of a port trace does not prove direct DAC writes.

### Milestone 2 boot policy (no shell surround)

Acceptance for milestone 2 boots MS-DOS 6.22 with **no** `CONFIG.SYS`, **no** `AUTOEXEC.BAT`, and an
**empty PATH** (M2-BOOT). The clean contract is the milestone 2 tables above only: the shell's calls at
in them, no other shell surround.
