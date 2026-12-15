# Questions to the dirty side

Questions from the clean side that only the dirty side can answer, through the wall. The return
export carries this file as `questions/QUESTIONS.md`, in the format its specification requires
(RX-19 to RX-21 in [return-export.md](../cleanroom-facts/s3/cleanroom/return-export.md)): one
section per question, headed `## Q-<date>-<n>`, with the fields Milestone, Rules, Question,
Observed, Tried and Wanted. A question asks for behaviour a program can see, never for how a vendor
BIOS does something inside, and carries no clean ROM source, pseudo-code or design notes. An answer
comes back only through the cleanroom export, as rule text after the leak review; when it has, the
question gets a **Status** line naming and linking the rule that answers it, and the answer is recorded
in the clean side's notes ([question-notes.md](question-notes.md)). An answered question is taken out
of this file once the ROM meets its rule.

## Q-2026-11-22-1

**Status:** answered (cleanroom export b88fe46, 24 November 2026) by MODE-17 to MODE-27 in [bios-rules.md, "Sequencer, graphics and attribute controller values of the standard modes"](../cleanroom-facts/s3/bios-rules.md#sequencer-graphics-and-attribute-controller-values-of-the-standard-modes), and MODE-12 (AR10 = 08h at 350 and 200 lines) in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md). The older 19-mode `vgaref.inc` does not cross and is not needed.

**Milestone:** later

**Rules:** B00-7, MODE-12

**Question:** Right after INT 10h AH=00h sets each standard mode 00h-13h, including modes 00h-03h
and 07h at 350 lines (0040:0089h bit 7 = 0 and bit 4 = 0 before the call), what must a program
read in SR01-04, AR00-14h and GR00-08h? VGATEST names its SEQUENCE and ATTRIB tables, but the
allowlisted VGATEST2.ZIP does not hold them and has no graphics controller table, and the 19-mode
`vgaref.inc` of earlier exports, which has these registers and the 350-line text entries, is not
in the current export. If that file, or the public source its values rest on, is cleared to cross,
saying so answers this question.

**Observed:** For every mode but the four cells of Q-2026-11-22-2 the clean ROM sets SR, AR and GR
to Ferraro Table 9.6's values. At 400 lines, modes 00h-03h get 9-dot characters (SR01 bit 0 = 0,
AR10 = 0Ch), the EGA palette values in AR00-0Fh and AR13 = 08h. At 350 lines, modes 00h-03h get
Table 9.6's 200-line text values for SR, AR10-13 and GR, the EGA palette values in AR00-0Fh, CR09 =
4Dh and CR0A/0B = 0Bh/0Ch. Mode 07h gets AR13 = 08h at 350 and 400 lines.

**Tried:** Ferraro Table 9.6 (pages 303-305, checked against the page images, 22 November 2026):
the 200-line, 8-dot text columns only; Ferraro 11.2 Table 11.2: the display modes, no register
values; the IBM BIOS Interface Technical Reference (April 1987) and VGADOC VGABIOS.TXT: the
parameter table's layout, no values; VGATEST2.ZIP (the allowlisted SimTel distribution): CRTC,
GENERAL, DSTATE and DAC tables only; The Programmer's Corner VGATEST.ZIP: answered 503 on
22 November 2026.

**Wanted:** a rule: the SR01-04, AR00-14h and GR00-08h values of each standard mode at 200, 350
and 400 lines, or the name of a cleared source that gives them.

## Q-2026-11-22-2

**Status:** answered (export b88fe46) by MODE-21 (GR05 = 00h in 0Dh and 10h), MODE-23 (GR07 = 01h in 11h, and 0Fh in 0Dh and 10h) and MODE-27 (AR13 = 08h in 07h) in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md#sequencer-graphics-and-attribute-controller-values-of-the-standard-modes); the Ferraro Table 9.6 errata are "Sources disagree" 13 of that part. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags GR07 in 0Dh, 10h and 11h.

**Milestone:** later

**Rules:** B00-7

**Question:** Right after INT 10h AH=00h sets mode 0Dh or 10h, what must a program read in GR05?
After mode 11h, in GR07? After mode 07h, in AR13?

**Observed:** The clean ROM leaves GR05 = 00h after modes 0Dh and 10h, GR07 = 00h after mode 11h,
and AR13 = 08h after mode 07h. Ferraro Table 9.6 prints GR05 = 10h (odd/even) for 0Dh and 10h,
GR07 = 05h for 11h, and AR13 = 00h in every mode.

**Tried:** Ferraro Table 9.6, checked against the printed pages, 22 November 2026: rows as printed,
modes 00h-07h, 0Dh-13h: GR05 10 10 10 10 30 30 00 10 10 00 00 10 00 00 40; GR07 00 00 00 00 00 00
00 00 00 0F 05 00 05 0F 0F; AR13 00h in every mode. VGATEST2.ZIP: no graphics controller or
attribute table. The IBM BIOS Interface Technical Reference and VGADOC: no values.

**Wanted:** a value for each of the four cells (GR05 in 0Dh and 10h, GR07 in 11h, AR13 in 07h).

## Q-2026-11-22-3

**Status:** closed, cannot be answered (export b88fe46): open question 22 in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md) (the dirty side cannot observe the EPoX POST; a system BIOS that loads its logo glyphs with AH=11h gets the AH=11h rules).

**Milestone:** later

**Rules:** none

**Question:** Which INT 10h calls (AX, BX, CX, DX and ES:BP in), port writes to 3C4h/3C5h and
3CEh/3CFh and video memory writes does the system BIOS POST of the EPoX MVP3GM-2 (Award 4.51PG,
BIOS dated 02/02/2000, "For Apollo MVP3 AGP/PCIset") make between the video BIOS init and the end
of its POST screen, and in what order? What must each call return, and what must the video memory
and registers hold, for its logo to show: the icon in the two cells at the top left and the Energy
Star logo at the top right?

**Observed:** On the EPoX with the clean ROM the two cells at the top left where the icon belongs
are blank, and nothing shows at the top right. A diagnostic run on the EPoX read SR02 = 0Fh after
the logo was drawn. Under the Award 4.51PG of the DFI K6BV3+ in 86Box, which loads the logo glyphs
with INT 10h AH=11h, the same ROM shows the icon and the Energy Star logo.

**Tried:** RBIL INT 10h AH=11h; Ferraro 11.12; the milestone 1 contract (milestone-calls.md), which
has no logo and no AH=11h.

**Wanted:** a call contract in the form of the milestone contracts (milestone-calls.md): the calls
with their inputs and order, and what a program must see after each.

## Q-2026-11-22-4

**Status:** answered (export b88fe46) by TAB-31 (entries 00h-03h: Table 9.6's 200-line columns with its errata, CR0E = CR0F = 00h), TAB-32 (08h-0Ch) and TAB-33 (0Fh, 10h; 64 zero bytes are valid) in [bios-rules.md, "Video parameter table and save pointer table"](../cleanroom-facts/s3/bios-rules.md#video-parameter-table-and-save-pointer-table), and MODE-28 (CR0E = CR0F = 00h after every mode set) in the section above it. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags CR0F in entries 00h-03h.

**Milestone:** later

**Rules:** TAB-13, TAB-14, TAB-15, B00-7, MODE-3

**Question:** A program that reads the video parameter table through 0040:00A8h (the save pointer
table's first pointer) right after POST: what must it read in the 64 bytes of entries 00h-03h
(modes 00h-03h at 200 lines), 08h-0Ch (unused on a VGA) and 0Fh-10h (modes 0Fh and 10h with 64 KB)?
And right after AH=12h BL=30h AL=00h (200 lines) and AH=00h with mode 00h, 01h, 02h or 03h, what
must it read in 0040:004Ah, 004Ch, 0084h and 0085h, and in MISC, SR01-04, CR00-18h, AR00-14h and
GR00-08h?

**Observed:** The clean ROM's table holds Ferraro Table 9.6's 200-line register values in entries
00h-03h, with bytes 00h-04h those of the 400-line forms but the character height 8, and 64 zero
bytes in entries 08h-0Ch, 0Fh and 10h.

**Tried:** Ferraro Table 9.6 (pages 303-305, checked against the page images, 22 November 2026):
the register values of 00h-03h at 200 lines (8-dot, CR09 = C7h, AR00-0Fh the CGA values 00h-07h,
10h-17h), but not the entry's bytes 00h-04h, and no column for the 64 KB forms of 0Fh and 10h;
RBIL MEM 0040:00A8h (#M0041, #M0042) and VGADOC VGABIOS.TXT: the entry order and layout, no values;
VGATEST2.ZIP (the allowlisted SimTel distribution): no 200-line or 64 KB tables.

**Wanted:** a rule: the 64 bytes of each of entries 00h-03h, 08h-0Ch, 0Fh and 10h as a program reads
them, or the name of a cleared source that gives them; and whether Table 9.6's 200-line columns are
what a program reads after a 200-line mode set of 00h-03h.

## Q-2026-11-23-1

**Status:** answered (export b88fe46) by B09-12 (and B0A-2, B09-6 as amended) in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md): in 06h and 11h BL bits 6-0 do not change the drawing, the character always appears (pixel value 0Fh in 11h), bit 7 XORs. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM.

**Milestone:** later

**Rules:** B09-6, B0A-2, B08-2, B08-5

**Question:** In the 2-colour graphics modes 06h and 11h, what must a program see after INT 10h
AH=09h writes a character with BL = 00h (colour 0, bit 7 clear) on a blank screen: is the cell
blank, so that AH=08h at the same cursor returns AL = 00h, or does the character's pattern appear,
so that AH=08h returns the character? And with BL = 02h in mode 06h (bit 0 clear, bit 1 set)?

**Observed:** The allowlisted VGATEST.EXE (VGATEST2.ZIP), run in the emulator with its IBM tables,
writes 'A' to 'Z' with AH=09h and BL counting 00h, 01h, 02h, ... modulo the mode's colours, then
reads each back with AH=08h (test 6, "Read/Write ChAttr"). In modes 04h, 05h, 0Dh, 0Eh, 10h, 12h
and 13h it accepts a blank cell for the characters written in colour 0. In modes 06h and 11h (BL
alternating 00h, 01h) it expects every character back, those written with BL = 00h included,
and reports "Mode 6h Read/Write ChAttr: expected char=65, got char=0" (and so on for 67, 69, ...,
and for mode 11h) when the cell is blank. The clean ROM draws the cell as B09-6 says, font bit 1
in the colour BL bit 0 (06h) or BL bits 3-0 (11h), font bit 0 in colour 0, so a character written
with BL = 00h leaves the cell blank and reads back as 00h. VGATEST calls AH=09h with BL = 00h and
01h and AH=0Ah with BL = 07h in both modes. In a second emulator run, where each AH=09h call in
06h and 11h with BL = 00h was given BL = 01h, test 6 reported no error line: VGATEST checks the
character AH=08h returns, not the colour of the cell, so it does not tell whether a BIOS draws
the character whatever BL holds or draws BL = 00h in another colour.

**Tried:** B09-6 (Ferraro 11.7.2 and VGATEST as cited there) names the colour bits per mode but
not the 2-colour modes' handling of colour 0; Ferraro 11.7.2 and 11.7.1, RBIL INT 10/AH=08h,
09h: no statement for colour 0 in modes 06h and 11h; VGATEST's printed article (PC Tech Journal,
November 1988): no table for these modes.

**Wanted:** a rule for AH=09h/0Ah in modes 06h and 11h: which pixels of the cell get which
colour for each value of BL bits 3-0 (BL bit 7 clear), or the statement that B09-6 stands as it is
and VGATEST's expectation there is not a requirement.

## Q-2026-11-23-2

**Status:** answered (export b88fe46) by B0B-13 in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md): mode 05h acts exactly as 04h; CT770R's labels describe the CGA, not a VGA BIOS. The ROM meets it.

**Milestone:** later

**Rules:** B0B-5, B0B-6, B0B-8, B0B-10

**Question:** In mode 05h, which colours must the four pixel values show after INT 10h AH=0Bh
BH=01h BL=00h and BL=01h, and after BH=00h BL=10h? B0B-6 gives modes 04h and 05h the same
palettes (green, red, brown or cyan, magenta, white); must mode 05h follow BL there, or show one
fixed set whatever BL is?

**Observed:** CT.EXE 7.70 (CT770R, a public CGA test program run in 86Box on the clean ROM; its
README says its labels give "colors as they must be on original CGA" and that "on real CGA card
palettes do not switch in this mode; EGA cards sometimes switch palettes") labels mode 05h's three
colours Cyan, Red, Grey for palette 0 and palette 1 alike, and Cyan HI, Red HI, White with the
intensity. The clean ROM, following B0B-6, shows green, red, brown for palette 0 and cyan,
magenta, grey for palette 1 in mode 05h, as in mode 04h.

**Tried:** B0B-6 (Ferraro 11.8, IBM VGATEST mode 04h tables); VGADOC CGA.TXT (3D9h bit 5 selects
the palette, no note for mode 05h); RBIL INT 10/AH=0Bh/BH=01h: no note for mode 05h.

**Wanted:** a rule for AH=0Bh BH=00h/01h in mode 05h (the AR01-03 values), or the statement that
B0B-6 stands for 05h as it is.

## Q-2026-11-23-3

**Status:** answered (export b88fe46) by MODE-112 in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md): the blank ends at HT - 2 (22h in 101h), never HT - 1. The ROM meets it (PR #51).

**Milestone:** 4

**Rules:** MODE-112, MODE-113

**Question:** In VESA mode 101h (HT = 100 character clocks, HA = 80, Start Horizontal Blank CR02 =
50h), at which character clock must End Horizontal Blank (CR03 bits 4-0, CR05 bit 7) end the
blank so that all 640 pixels of every line show on an 86C764-P? MODE-112 asks for HT - 1 (99,
6-bit value 23h).

**Observed:** On an 86C764-P card (1 MB, and 2 MB with the 64-bit interleave jumper), with CR5D =
00h: the blank end 23h (HT - 1) leaves the left 280 pixels of every line black (character
clocks 0-34), the rest of the line right; VBESHOW 101, PC Player Benchmark at 101h and Chris's 3D
Benchmark at 640x480 all show it. The blank end 22h (HT - 2, CR03 = 82h, the end every standard
VGA mode with HT = 100 has) and 18h (character clock 88) show the whole picture with the frame on
all four edges. CR5D bit 3 = 1 makes the screen black (blank end 63h) or darkens its lower half
(blank end 58h). CR33 bit 5 = 1 with the blank end 23h does not bring the left part back. 86Box
shows the picture whole with every one of these values.

**Tried:** T32/64 table 11-2 and CR3, CR5D ("least significant six bits of the character clock
counter value at which horizontal blanking ends"; CR5D bit 3 "BLANK pulse extended by 64
DCLKs"); VGATEST's register values of the standard modes (the blank end at HT - 2 throughout).

**Wanted:** a rule for the blank end of 101h, and of the later VESA modes, that shows the whole
line on the Trio64 family (for example HT - 2), or the statement that the clean ROM's HT - 2 meets
MODE-112's intent.

## Q-2026-11-23-4

**Status:** answered (export b88fe46) by B01-7 in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md) (open question 2 of AH=01h marked answered): CH bits 6-5 = 01b gives CR0Ah/CR0Bh = 1Eh/00h with emulation on and off; 10b and 11b are written as given, unscaled. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM.

**Milestone:** later

**Rules:** B01-4, B01-5, B01-7

**Question:** With cursor emulation on (0040:0087h bit 0 = 0) in mode 03h at 400 lines, what must
a program read in CR0Ah and CR0Bh after INT 10h AH=01h with CX = 2000h (CH bits 6-5 = 01b, cursor
off)? B01-7 asks for CR0Ah bit 5 = 1 and B01-5 (Ferraro table 11.23) for no adjustment of a
cursor that is off, which gives 20h/00h.

**Observed:** The allowlisted VGATEST.EXE (VGATEST2.ZIP), run in the emulator with its IBM tables
(test 16, "Hardware: CRTC Registers"), switches emulation on with AX=1200h BL=34h, sets mode 03h
and calls AH=01h with CX = 2000h, then 0001h, 0C0Ch, 000Ch and 0408h, then with emulation off
0001h, 0F0Fh, 000Fh and 080Fh, and reads CR0Ah/CR0Bh after each call. It reports "Cursor
Emulation error: should be (30, 0) -- got (32, 0)", the values in decimal: it expects CR0Ah = 1Eh
and CR0Bh = 00h, a start line above the end line, which hides the cursor on a VGA (B01-6),
where the clean ROM writes 20h/00h as B01-5 and B01-7 say. VGATEST reports no other line for
test 16.

**Tried:** B01-4 to B01-7; Ferraro 11.3.1, 11.13.7 and tables 11.23 and 11.24; RBIL INT 10/AH=01h
(#00013) and AH=12h BL=34h: none gives a value other than CH for a cursor that is off with
emulation on.

**Wanted:** a rule for AH=01h with CH bit 5 set while emulation is on (the CR0Ah/CR0Bh values, and
whether CH bits 6-5 = 11b gives the same), or the statement that B01-7 stands as it is and
VGATEST's expectation there is not a requirement.

## Q-2026-11-23-5

**Status:** answered (export b88fe46) in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md): (a) B1C-2, B1C-3 (MISC at offset 09h is valid, the restore puts MISC back); (b) B1C-4; (c) B1C00-2 (no fixed BX); (d) B1C-1 (CX bits 3-15 may be ignored, CX = 0 saves nothing); (e) B1C-5 (saved mode and write address; the read address stays open question 29). The ROM's choices meet them.

**Milestone:** later

**Rules:** B1C-1, B1C-3, B1C-4, B1C-5, B1C00-1, B1C00-2

**Question:** For INT 10h AH=1Ch, what must a program see in these cases?
(a) The byte at offset 09h of the video hardware state that AX=1C01h CX=0001h writes: sequencer
register 0, or the miscellaneous output register? After a save in mode 07h, a mode 03h set and
AX=1C02h CX=0001h, must MISC bit 0 and the CRTC port be those of mode 07h again?
(b) The BIOS data class: after AX=1C01h CX=0002h, a change of 0040:006Ch (the timer count) or of
the keyboard buffer pointers 0040:001Ah-001Dh and 0040:0080h-0083h, and AX=1C02h CX=0002h, must
those fields keep their new values? Must INT 1Fh and INT 43h, and the video bits 5-4 of 0040:0010h,
come back with the class?
(c) The BX that AX=1C00h returns for CX = 0001h, 0002h, 0004h and 0007h: is there a value
programs rely on (a buffer they allocate by a fixed size), or is any BX large enough for the save
correct?
(d) CX = 0000h, CX with bits 3-15 set, and AL = 03h-FFh: is AL = 1Ch returned, and is anything
saved, restored or written?
(e) After AX=1C02h CX=0004h, is the DAC in the saved read or write mode with the saved pixel
address?

**Observed:** The clean ROM, with project choices for each case: (a) offset 09h holds the
miscellaneous output register, and the restore gives MISC and the CRTC port of the saved mode;
(b) the class holds 0040:0049h-0066h, 0040:0084h-008Ah, 0040:00A8h-00ABh, the bits 5-4 of
0040:0010h and the INT 1Fh and INT 43h vectors; the timer and keyboard fields keep their new values;
(c) BX = 2, 1, 13 and 14 (46h, 32h, 304h bytes per class); (d) CX bits 3-15 are ignored, CX = 0000h
returns AL = 1Ch and BX = 0 and touches nothing, AL = 03h-FFh returns with every register as given;
(e) the DAC is left in the saved mode at the saved pixel address. A save changes no register,
index, latch or byte of video memory.

**Tried:** RBIL INT 10/AH=1Ch (#00048-#00050: offset 09h "sequencer register 0"; "the BIOS data
area consists of the 96 bytes from 0040h:0049h-00A8h", which would include the timer count at
006Ch); VGADOC VGABIOS.TXT (the same layout); Ferraro 11.15.3 (the calls and CX only, no layout and
no sizes); the IBM BIOS Interface Technical Reference (no layout found).

**Wanted:** a rule for each of (a) to (e), or the statement that the clean ROM's choice meets the
rules' intent. The rules leave these cases open (open questions 24-29 of AH=1Ch).

## Q-2026-11-23-6

**Status:** answered (export b88fe46) by B12.35-4 in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md) (open question 17 marked answered): AL = 01h and 80h are no-ops, 46E8h bit 3 switches the video, restoring the saved state with AL = 03h is a valid choice. The ROM's choices meet it.

**Milestone:** later

**Rules:** B12.35-1, B12.35-2, B12.35-3, B12-1

**Question:** For INT 10h AH=12h BL=35h on a PCI VGA card in a system with no planar (motherboard)
video: what must a program see after AL = 01h (initial planar video on), and after AL = 80h? For
AL = 00h and 02h, which port must switch the card's video off (46E8h bit 3, 3C3h bit 0, or another),
and must AL = 03h switch it on through the same port and give back the state that AL = 00h or 02h
saved, the BIOS data at 0040:0049h onward included?

**Observed:** The clean ROM, with project choices: AL = 00h and 02h save the card's register state
and video BIOS data into the 128-byte buffer at ES:DX (120 bytes written) and write 00h to 46E8h;
AL = 03h writes 08h to 46E8h and gives the saved state back, the BIOS data included (a mode 13h set
between AL = 02h and 03h is undone); all three return AL = 12h. AL = 01h, 80h and the other values
return with every register as given. On the card the call is not run, as AL = 02h turns the video
off.

**Tried:** RBIL INT 10/AH=12h BL=35h (AL = 00h-03h with the 128-byte buffer at ES:DX; AL = 80h
"undocumented: set system board video active flag"); VGADOC VGABIOS.TXT (buffer for AL = 00h, 02h,
03h only); Ferraro 11.13.8 (AL = 00h and 01h save the state, AL = 03h initialises no buffer; no
buffer layout, no ports); T32/64 14.6 (46E8h bit 3, the video subsystem enable).

**Wanted:** a rule for AL = 01h and 80h on a card without planar video, the port that switches the
video off and on, and what AL = 03h must give back; or the statement that the clean ROM's choices
meet B12.35-1's intent. The rules leave this open (open question 17).

## Q-2026-11-24-1

**Status:** answered (export b88fe46) by MODE-109 (all modes) in [spec-b-modeset.md, "Later milestones"](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md#later-milestones-not-reviewed-for-milestones-1-4-does-not-cross): 4 pixels a character clock in colour modes 9 and 10, 8 in modes 0, 8 and 13. The ROM meets it.

**Milestone:** later

**Rules:** MODE-109, MODE-111, CLK-1

**Question:** In colour modes 9 and 10 (CR67 bits 7-4 = 0011b, 0101b: 15 and 16 bits a pixel) with
the DCLK at the pixel clock, how many pixels does one horizontal character clock of CR00-CR05 span:
8, as in colour mode 0, or 4? And in colour mode 13 (32 bits a pixel), and in colour mode 8 with
SR15 bit 4 = 1? A program that measures the line rate after 4F02h of 110h-117h sees which totals?

**Observed:** The clean ROM programs 640x480 in 16 bits a pixel (110h, 111h) with HT = 200
character clocks at a 25.06 MHz DCLK (counting 4 pixels a character clock), 112h (32 bits) with
HT = 100, and 107h (colour mode 8, SR15 bit 4 = 1) with HT = 211 for 1688 pixels. In the emulator
the line rate is 31.3 kHz in each; no card run yet.

**Tried:** T32/64 table 8-1 and 8.1.1-8.1.5 (pixels per VCLK, not per character clock); table
11-2 (character clocks, no word on the colour modes); CR43 bit 7 (horizontal counter double mode);
spec B MODE-109 "checked by" (VALIDATE's refresh prediction doubles the rate in colour modes 8, 9
and 10 and passed for 110h-117h on the DSP-3364P).

**Wanted:** a rule: the pixels a character clock spans in colour modes 8, 9, 10 and 13, or the
statement that VALIDATE's prediction states it.

## Q-2026-11-24-2

**Status:** answered (export b88fe46) by MODE-113 (all modes) in [spec-b-modeset.md, "Later milestones"](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md#later-milestones-not-reviewed-for-milestones-1-4-does-not-cross): CR5D bits 3 and 5 stay 0, the sync is DMT's width or 32 character clocks, the blank at most 64. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags 113h, 114h (sync 31 for 32) and 116h, 117h (sync 31, blank 63).

**Milestone:** later

**Rules:** MODE-112, MODE-113, MODE-114

**Question:** When the DMT horizontal blank is longer than 63 character clocks or the sync longer
than 31 (1024x768 at 60 Hz in 16 bits a pixel: blank 80, sync 34; 800x600: sync 32), what must
CR5D bit 3 (EHB+64) and bit 5 (EHS+32) do: add 64 or 32 character clocks to the pulse, or act as
bit 6 of the blank end and bit 5 of the sync end compare? Must a mode keep DMT's sync width, or is
a sync of 31 character clocks (124 pixels for DMT's 128 or 136) acceptable?

**Observed:** The clean ROM leaves CR5D bits 3 and 5 at 0 and ends the blank 63 character clocks
after it starts and the sync 31 after it starts in 113h, 114h (sync 31 for 32) and 116h, 117h (blank
63 for 78, sync 31 for 34); the overscan colour AR11 = 00h shows in the rest of the blank. Issue #50
saw CR5D bit 3 black or darken the screen on the 764-P card. No card run of these modes yet.

**Tried:** T32/64 table 11-2 and CR5D ("extended by 64 DCLKs", "extended by 32 DCLKs"); VGADOC
S3.TXT CR5D (asks itself whether the bits extend the pulse or are a 6th compare bit); spec B
MODE-113.

**Wanted:** a rule for CR5D bits 3 and 5, and whether a shorter sync than DMT's is allowed.

## Q-2026-11-24-3

**Status:** answered for 109h and 10Ah (export 7851ace, 28 November 2026) by open question 1 of [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md): 70.53 Hz, 449 lines a frame (31.67 kHz), 400 displayed lines in 109h and 345 in 10Ah; any 132-column line that gives these rates with a DCLK of at most 40 MHz meets the intent, the cell width and horizontal totals are the ROM's own choice. 10Bh and 10Ch stay open (a project choice; the data book names 132x43 as its limit).

**Milestone:** later

**Rules:** MODE-104, MODE-106, MODE-119

**Question:** For the VBE 1.2 text modes 109h-10Ch (132x25, 132x43, 132x50, 132x60), which timing
must a program and a monitor see: pixel clock, horizontal total, sync position and width, cell
width (8 or 9 dots), and the vertical timing of each row count? The DMT and the IBM tables have no
132-column timing.

**Observed:** The clean ROM shows 132 columns of 8 dots (1056 pixels) in a 1320-pixel line at a
41.52 MHz DCLK (31.46 kHz), sync from pixel 1080 for 160 pixels, with the IBM 400-line vertical
timing for 132x25 (8x16 cells) and 132x50 (8x8), the IBM 350-line timing for 132x43 (8x8, 70 Hz)
and DMT 640x480's for 132x60 (8x8, 60 Hz); CR31 bit 6 and CR3A bit 5 = 1 (above 40 MHz). The data
book says "Extended VGA text modes up to 132 columns by 43 rows are possible". Card runs on the
DSP-3364P: these settings lock up the machine, and the modes are held back for now (Q-2026-11-24-5,
issue #98).

**Tried:** DMT 1.0 rev. 13 (no 1056 or 1188-pixel timing); VBE12 4 (the mode numbers only); T32/64
1.6, CR31 bit 6, CR3A bit 5; VGADOC VESA.TXT.

**Wanted:** the timing of each of 109h-10Ch, or the statement that the 640-pixel line times 132 / 80
meets the rules' intent; and whether 132x50 and 132x60, beyond the data book's 132x43, may be listed.

## Q-2026-11-24-4

**Status:** answered (export b88fe46) by MODE-102 (all modes) in [spec-b-modeset.md, "Later milestones"](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md#later-milestones-not-reviewed-for-milestones-1-4-does-not-cross): 106h is not offered; 4F01h and 4F02h return AX = 014Fh. The ROM meets it.

**Milestone:** later

**Rules:** CLK-1, MODE-104, MODE-105

**Question:** Must 4F00h list VBE 1.2 mode 106h (1280x1024, 16 colours, planar)? Its DMT 60 Hz pixel
clock is 108 MHz, above the 80 MHz the data book gives a planar (colour mode 0) mode, while the data
book's resolution table (T32/64 1.6, table 1-2) lists 1280x1024x4 on 1, 2 and 4 MB without marking
it interlaced. If it must be listed, at which timing?

**Observed:** The clean ROM lists 100h-105h, 107h-117h and not 106h, 118h-11Bh; 4F01h and 4F02h of
106h return AX = 014Fh.

**Tried:** T32/64 table 8-1, table 1-2; DMT 1.0 rev. 13 (1280x1024 at 60 Hz, 108 MHz; no lower
1280x1024 rate); spec B MODE-105 (never interlaced).

**Wanted:** yes or no for 106h, and its timing if yes.

## Q-2026-11-24-5

**Status:** answered (export 7851ace, 28 November 2026) by open question 18 of [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md): a 132-column text mode runs its DCLK at 40 MHz or below, with CR31 bit 6 = 0 and CR3A bit 5 = 0 (T64-CLK-2); what a DCLK above 40 MHz needs is not answered and not asked for.

**Milestone:** later

**Rules:** MODE-119, MODE-121

**Question:** On a Trio64 (86C764X), what does a 132-column text mode at a DCLK above 40 MHz need
besides CR31 bit 6 (high speed text font fetch) and CR3A bit 5 (high speed text font writing), so
that the CPU can still reach video memory? Or must a 132-column text mode on this chip run its DCLK
at 40 MHz or below?

**Observed:** ExpertColor DSP-3364P (86C764X, 2 MB fast page, MCLK 50.1 MHz), 132 columns of 8 dots
in a 1320-pixel line at a 41.52 MHz DCLK (31.46 kHz) from the PLL (SR12 = 43h, SR13 = 38h, loaded
with SR15 bit 5), 8x16 cells (132x25) and 8x8 cells (132x43, 132x50, 132x60). INT 10h AX=4F02h
returns 004Fh within one timer tick in each of the four modes. With CR31 bit 6 = 1 and CR3A bit
5 = 1 the machine locks up with a black picture, at the latest at the next write to video memory
(BIOS text output) or the next mode set; reading the VGA registers and 3DAh for half a second
before that works. With CR31 bit 6 = 0 written right after the mode set nothing locks up (with
CR3A bit 5 = 0 or 1), but the text is garbled in all four modes (tried with CR3A bit 5 = 1). With
CR3A bit 5 = 0 and CR31 bit 6 = 1 the machine locks up. The graphics modes 102h, 103h, 105h and
107h (40-108 MHz) set and keep their timing on the same card.

**Tried:** T32/64 CR31 bit 6 and CR3A bit 5 ("only required for DCLK rates greater than 40 MHz");
T32/64 1.6 ("Extended VGA text modes up to 132 columns by 43 rows are possible"); chip-rules
T64-CLK-2; spec B MODE-119 to MODE-121 (the PLL and its load); the bits written in each
combination right after the mode set, on the card.

**Wanted:** the registers and values, with their order against the clock change and the font
load, that a 132-column text mode above 40 MHz needs on the Trio64; or the statement that these
modes run at 40 MHz or below, with the timing a monitor must see.

## Q-2026-11-25-1

**Status:** withdrawn by the owner, 28 November 2026: the clean side follows ROM-4 in [spec-a-post.md](../cleanroom-facts/s3/cleanroom/spec-a-post.md) as it stands. The 64 KB file holds the 32 KB image twice, and the file with the image in the upper half alone is no longer built. No answer is wanted; the question is removed after the next return export.

**Milestone:** later

**Rules:** ROM-4

**Question:** May ROM-4 ask for one 32 KB image per EEPROM file, at the block the board maps,
instead of the image twice? The clean side now builds two 64 KB files: one with the image at
0000h-7FFFh and FFh above it, and one with FFh below and the image at 8000h-FFFFh, for a board
that maps the upper half of its part.

**Observed:** With the image written twice (both halves byte for byte the same, indicator 80h,
last image, in both PCIR structures), a system BIOS that scans the whole ROM window for 55h AAh
ran both copies at POST: the init ran twice and the machine beeped twice. With one image at the
mapped block and FFh in the other half, the init runs once on that machine and the picture comes
up on the board that maps the upper half.

**Tried:** PCI 2.3 6.3.1 (the image chain: the indicator bit 7 marks the last image, so a
compliant POST stops after the first); T32/64 10.1.4 and 19 (the chip decodes a 64 KB ROM range);
both layouts on the card.

**Wanted:** ROM-4 revised to one image per file at the mapped block (with the file for each
mapping), or the reason the image must be in both halves of one file despite the double run.

## Q-2026-11-25-2

**Status:** answered (export 7851ace, 28 November 2026) by T64-MEM-7 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md) (owner decision CR2F-NONE): no data book register tells the 86C764X from the 86C764-P, the 70 MHz is cited for the DSP-3364P only, and a program judges every Trio64 against MEM-1 (60 MHz).

**Milestone:** later

**Rules:** T64-ID-1, MEM-1, T64-MEM-7

**Question:** Can a program tell an 86C764X from an 86C764-P (both PCI device 8811h, CR2E = 11h) by
CR2F or another register it can read, and which values does each read? Does the 70 MHz MCLK of
T64-MEM-7 hold for 86C764X cards in general, and not only for the DSP-3364P?

**Observed:** Card runs of 25 November 2026 (VALIDATE 1.0.1): the ExpertColor DSP-3364P (86C764X,
2 MB fast page) reads CR2D-CR30 = 88h 11h 20h E1h, PCI revision 00h. Two 86C764-P cards (1 MB and
2 MB fast page) read 88h 11h 02h E1h, PCI revision 00h. The owner reports that some 86C764X cards
shipped with a 70 MHz MCLK. VALIDATE now gives INFO, not WARN 02, for an MCLK from 60 MHz up to
70 MHz on a Trio64 with CR2F = 20h, and cites this observation.

**Tried:** T32/64 11.3 and T64-ID-1 (CR2E tells the Trio32 from the Trio64, CR2F is not given per
part); MEM-1 (60 MHz on the Trio32/64); T64-MEM-7 (70 MHz on the DSP-3364P as a board overclock).

**Wanted:** a rule naming the CR2F values (or another readable register) of the 86C764X and the
86C764-P, and whether T64-MEM-7's 70 MHz may be cited for every 86C764X card.

## Q-2026-11-25-3

**Status:** answered (export 7851ace, 28 November 2026) by POST-6, POST-43 and POST-44 in [spec-a-post.md](../cleanroom-facts/s3/cleanroom/spec-a-post.md) (decision VP-A3): one ROM for the Trio64 and the Trio64V+; a V+ is CR30 = E1h, CR2E = 11h and CR2F bit 6 = 1, then CR6F bit 0 picks LPB or Trio64-compatible mode; the sign-on names it. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the sign-on (POST-44, POST-39).

**Milestone:** later

**Rules:** POST-6, VP-ID-1, T64-ID-1

**Question:** Is the Trio64V+ (86C765) now inside the target of spec A, so that one clean ROM
image is built for it (PCI 5333h:8811h, the same IDs as the Trio64)? If so, which values of
CR2D-CR30 must a program read to call the chip a Trio64V+, and does that test take every 5xh
revision (the Hercules Terminator 64 reads 54h) as well as 4xh?

**Observed:** No card run of the clean ROM on a Trio64V+ yet; the two test cards are an STB
Powergraph 64 and a Hercules Terminator 64, both 2 MB. In the emulator's Trio64V+ model
(CR2D-CR30 = 88h 11h 40h E1h) the clean ROM's POST and INT 10h calls run, and its sign-on names
the chip "Trio64 86C764 rev 40", because it tells the chips apart by CR2E alone.

**Tried:** V+ 13.3 ("Testing for the Presence of a Trio64V+ Chip": CR2E = 11h, then CR2F masked
with 40h, so bit 6 alone; the note that CR2F may differ from 4xh); V+ CR2F ("differentiated from
the Trio64 by a 4 in the upper nibble"); V+ CR30 ("should use CR2D, CR2E and CR2F"); T32/64 11.3
and T64-ID-1 (CR2E only); VP-ID-1 (54h observed, other 5xh codes not established);
Q-2026-11-25-2 (the 86C764X reads CR2F = 20h, the 86C764-P 02h: bit 6 is 0 on both).

**Wanted:** POST-6 revised to name the Trio64V+ as a target, or the statement that it stays
outside; and a rule giving the CR2E/CR2F test that identifies a Trio64V+ (upper nibble 4h, bit 6,
or a list of revisions), with what a program must do with a revision the rule does not list.

## Q-2026-11-25-4

**Status:** answered in part (export 7851ace, 28 November 2026) by POST-45 to POST-50 in [spec-a-post.md](../cleanroom-facts/s3/cleanroom/spec-a-post.md) ("The Trio64V+ (86C765): milestone 7") and VP-SYS-1, VP-CLK-1, VP-CLK-2, VP-MEM-1, VP-MEM-3 to VP-MEM-5, VP-MEM-7, REG-2, ENG-1 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md). Since the cleanroom export 5bf2ef3 (12 December 2026): open question 15 (the black picture after POST on the LPB-strapped board) is answered by the owner with no dirty-side answer: a regression in this ROM, to be found by bisecting the clean ROM builds on the Hercules Terminator 64, a series of cold boots per build, best with that board as the only VGA card. Open question 16 is answered in part: MM81EC reads 00003000h after a warm boot as after a power-on (POST-49 holds); still open are MMFF00 after a warm boot and what MM81EC and MMFF00 read after POST with the boards' own BIOSes. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags POST-46 (3C3h) and POST-47 (1-cycle EDO in the sign-on).

**Milestone:** later

**Rules:** POST-2, POST-3, POST-9, POST-11, POST-14, POST-15, POST-16, POST-17, POST-21, POST-22,
POST-23, POST-24, POST-25, POST-26, POST-27, POST-36, T64-PCI-1, T64-REG-1, T64-CLK-1, T64-PLL-1, T64-MEM-3, T64-MEM-5, T64-ENG-1

**Question:** Which of the POST rules that rest on T32/T64-only chip rules hold unchanged on a
Trio64V+, and what must a program read after POST where they differ? In particular: (1) the
power-on MCLK and DCLK and the MCLK load sequence; (2) the unlock keys (CR38, CR39, SR08) and the
PCI command and CR66 bit 7 order; (3) the memory type codes of CR36 bits 3-2 (00b 1-cycle EDO,
10b 2-cycle EDO, 11b fast page on the V+, where 00b is reserved on the Trio64) and the sizing
with SRA bit 6 for 4 MB; (4) the values POST must leave in the registers the Trio64 does not have
or uses differently: SR1A-SR1C, CR67 bits 3-2 (Streams Processor mode), the LPB enable (MMFF00
bit 0), CR54 bit 2 (the high bit of the 6-bit M parameter) and CR65; (5) what a program must read
after POST, for the picture to show, in 3C3h (bit 0, video subsystem enable), SRD bits 1-0, SR18
bit 5 and the LPB enable on a card strapped for LPB mode (CR6F bit 0 = 0); and whether a Trio64V+
answers at 3C4h/3C5h and 3D4h/3D5h while 3C3h bit 0 is still 0.

**Observed:** In the emulator's Trio64V+ model the clean ROM's POST runs the Trio64 rules
unchanged, leaves CR67 = 00h (POST-36), finds 2 MB, and its sign-on shows no memory type for CR36
bits 3-2 = 00b, which it reads as the Trio64's reserved code.
First card run, 28 November 2026 (issue #182): a Hercules Terminator 64, CR2D-CR30 = 88h 11h 54h
E1h, CR36 = 92h (2 MB, 1-cycle EDO), CR37 = FFh, CR68 = FFh, CR6F = 1Eh (bit 0 = 0, LPB mode),
clean ROM 0.1.30. The system BIOS finds the card and runs the clean ROM, the monitor gets a
signal, and VALIDATE, run blind, passes all 158 tests with the refresh rates of the 86C764X; but
the picture stays black from POST on. With its own BIOS the same card, cable and
monitor show a picture. After the clean ROM's POST: SR0D = 00h, SR18 = 00h, CR65 = 04h (as on
the 86C764X), CR67 = 00h, DAC mask 3C6h = FFh; 3C3h and MMFF00 were not read. The clean ROM writes 3C3h = 01h
only when the sequencer index does not read back after the 46E8h wake-up; one boot with 3C3h = 01h
always written was also black, but the card was badly seated then, so it does not decide.

**Tried:** V+ 13.1 (Chip Wakeup), 13.3, table 5-1 (CR36 strapping: bits 3-2 00b 1-cycle EDO,
10b 2-cycle EDO, 11b fast page), section 7 (memory configurations, SRA bit 6 and pin 50), CR54,
CR67, SR1C and the LPB register; chip-rules REG-1, REG-4, MEM-1, CLK-1, CLK-3, CLK-7 (which name
the V+ already); spec A POST-6. For (5): V+ 16 (3C3h, SRD, SR18), 19 (CR65, CR6F), 12.5 (the
feature connector: LPB and the Streams Processor must be off for the Trio64-type path), table 5-1
(CR6F bit 0 strapping); none of them says which state shows the picture on an LPB-strapped card.

**Wanted:** for each POST rule listed, "holds on the V+" or the V+ form of it, and the values a
program must read after POST in 3C3h, SRD, SR18, SR1A-SR1C, CR67, CR54, CR65 and the LPB enable on
a Trio64V+, for a card strapped for LPB mode (CR6F bit 0 = 0) and for Trio64-compatible mode.

## Q-2026-11-25-5

**Status:** answered (export 7851ace, 28 November 2026) by MODE-153 in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md) (decision VP-FIFO), with VP-MEM-5, VP-MEM-7 and VP-CLK-2 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md): the mode set writes the Trio64 registers (CR54 bit 2 = 0, CR60 = FFh, CR3B as MODE-134) and leaves MM81EC as POST left it.

**Milestone:** later

**Rules:** MODE-135, MODE-148, T64-MEM-1, T64-MEM-2, T64-CLK-2, MEM-1, CLK-1

**Question:** On a Trio64V+ with 2 MB of 1-cycle EDO (and of fast page) memory at the MCLK of
POST-23 (50.11 MHz), what must a program read in the display FIFO and memory control registers
(CR54 with its 6-bit M, CR60, CR3B, CR5D bit 6, CR34 bit 4) after setting each VESA mode of the
clean ROM's list? Do T64-MEM-1 and T64-MEM-2 (the FIFO must not underrun; CR3B inside horizontal
blanking, typically CR00 - 5) hold on the V+? Does T64-CLK-2 (CR31 bit 6 and CR3A bit 5 above a
40 MHz DCLK in text modes) hold on the V+, or is a different limit given?

**Observed:** No card run on a Trio64V+ yet. The clean ROM sets the FIFO values of MODE-135 and
MODE-148 on every chip; the emulator does not model a FIFO underrun, so it cannot judge them.

**Tried:** V+ section 7.5 (the M and N parameters), CR54 (bits 7-3 and bit 2: "maximum number of
MCLKs that the LPB, CPU and Graphics Engine can use"), CR60 (N parameter), CR3B, CR5D; chip-rules
CLK-1 (maximum DCLK per colour mode, V+ included) and MEM-1 (60 MHz MCLK, 50 MHz EDO in the V+
feature list).

**Wanted:** a rule with the V+ values (or the formula and its limits) for CR54, CR60 and CR3B per
colour mode and memory type, or the statement that MODE-135 and MODE-148 hold unchanged; and the
V+ form of T64-MEM-1, T64-MEM-2 and T64-CLK-2.

## Q-2026-11-25-6

**Status:** answered (export 7851ace, 28 November 2026) by open question 16 of [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md) (owner decision): VBE-31 unchanged, D2 = 0 in the 256-colour VESA modes, and no standard output function has to draw there.

**Milestone:** later

**Rules:** VBE-31, B06-1, B09-8, B0C-2, B0E-1, BDA-2

**Question:** In the VESA 256-colour modes 100h, 101h, 103h, 105h and 107h, on a BIOS that reports
ModeAttributes D2 = 1 (the standard output functions supported, VBE 1.2 6.3), what must a program see?

1. After 4F02h: 0040:004Ah (columns), 0040:0084h (rows - 1), 0040:0085h (character height),
   0040:004Ch (page size) and the font INT 43h points to, in each mode.
2. AH=09h, 0Ah, 0Eh and 13h: is BL the 8-bit colour of the character pixels with bit 7 part of the
   colour, as B09-8 says for mode 13h? What do AH=09h and AH=0Eh leave in a character cell's
   background pixels: colour 0, or the pixels as they were?
3. AH=06h and AH=07h: is BH the 8-bit fill colour of the new lines? How are the window's rows and
   columns counted (character cells of the height in 1)?
4. AH=05h and the BH page of AH=02h, 09h, 0Ch, 0Dh and 0Eh: is there one page only, and what do
   these calls do with a BH other than 0?
5. AH=08h (read character) in these modes: is it required with D2 = 1, and what does it return in
   a cell whose pixels match no character of the font?

**Observed:** The clean ROM reports D2 = 0 in these modes and draws nothing there (issues #74, #77):
DOS console text after a program sets one of them is not shown (86Box, MS-DOS 7.10, main 18cbacd).
It reports D2 = 1 and draws in 102h only.

**Tried:** VBE 1.2 6.3 (D2 "output functions supported by BIOS", no per-mode behaviour); spec C
VBE-31 (D2 = 0 unless all standard output functions are implemented); bios-rules B06-1, B09-8, B0C-2
and B0E-1 (the standard modes; B09-8 and B0C-2 name mode 13h only); RBIL INT 10/AH=09h ("in
256-color graphics mode") and AH=0Eh; Ferraro 11.9.3; VBE 2.0 and 3.0 (the same D2 wording, no
behaviour per mode).

**Wanted:** rules for these five points in the VESA 256-colour modes, or the statement that the mode
13h rules (B09-8, B0C-2 and the rest) apply unchanged with the cell height and the columns of each
mode.

## Q-2026-11-25-7

**Status:** answered (export 7851ace, 28 November 2026) by S3M-7 and open question 17 of [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md) (owner decision S3-2XX): 0201h and 0203h set the modes of 0101h and 0103h, 4F03h returns the number set, every other 02xxh is refused; VBE-30 and VBE-41 name the exception.

**Milestone:** later

**Rules:** VBE-2, VBE-12, VBE-47

**Question:** At Windows 98 SE start-up, the display driver Windows installs for the Trio64 ("S3
Trio32/64 PCI (732/764)", s3.drv 4.10.00.1686 with the mini-VDD s3.vxd) calls INT 10h AX=4F02h
with BX = 8201h first, and only when that fails with BX = 8101h (640x480, 256 colours, memory not
cleared). What must a program see for 4F02h with a mode number outside the VESA list?

1. Which mode numbers outside the VESA list (201h and any others) must 4F02h accept on the Trio64,
   and what does each one give: the resolution, the colours, the pixel layout and the BIOS data, as
   a program reads them afterwards?
2. Must 4F01h answer for those numbers, and must the 4F00h mode list contain them?
3. Is a driver that gets AX = 014Fh for 201h expected to behave as it does with the clean ROM
   (fall back to the VESA number), or does it lose a function (a refresh rate, a mode) when the
   number is refused?

**Observed:** 86Box (our fork, S3 Trio64 PCI with the clean ROM 0.1.24 at C0000h, checked), board
k6bv3p_a, Windows 98 SE, the INT 10h calls logged by VGALOG /M /XL loaded in AUTOEXEC.BAT. At boot:
4F15h BL=00h (AX = 014Fh), 4F10h BL=00h (AX = 0100h), mode 10h, AX=1202h BL=30h, mode 03h,
AX=1130h BH=06h, AX=1A00h, then 4F02h BX = 8201h, which the clean ROM fails with AX = 014Fh and
VBE-2, then 4F02h BX = 8101h, which succeeds; the desktop comes up at 640x480 in 256 colours. Later
changes in Display Properties use VESA numbers only, after a 4F00h: 8103h, 8114h, 8115h, 8117h and
8107h, all successful, and the desktop works at 800x600 (256, 64K and 16.8M colours), 1024x768 (64K)
and 1280x1024 (256). No 4F14h call was seen. The DirectDraw tests of DxDiag pass.

**Tried:** VBE 1.2 section 4 (D0-D8 the mode number, D8 = 1 a VESA mode; D9-D14 reserved, = 0;
OEM modes 14h-7Fh, set through 4F02h with BH = 0), so 201h uses a reserved bit; VBE 2.0 section 3.0
(the same format; a mode may be set only if it is in the 4F00h VideoModeList, 81FFh excepted); spec
C VBE-2, VBE-12, VBE-47; VGADOC S3.TXT and VESA.TXT (no S3 mode numbers); the Trio32/Trio64 data
book (registers only, no BIOS mode numbers).

**Wanted:** a rule: the list of non-VESA mode numbers a program can set on the Trio64 through 4F02h
(with what each one gives), and whether 4F01h and the 4F00h list must report them; or the statement
that refusing them with AX = 014Fh is correct.

## Q-2026-11-26-1

**Status:** answered (export 7851ace, 28 November 2026) by MODE-115 in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md) (decision VBLANK-2): CR16 = the low 8 bits of Vtotal - 2.

**Milestone:** later

**Rules:** MODE-115, MODE-112

**Question:** MODE-115 ends the vertical blank of the VESA modes at the frame's last line (End
Vertical Blank CR16 = the low 8 bits of Vtotal - 1). On a Trio64 card this blank end is not met in
800x600 and 1024x768. Should MODE-115 end the vertical blank at Vtotal - 2 instead, as MODE-112 does
for the horizontal blank (HT - 2)?

**Observed:** ExpertColor DSP-3364P (86C764X, 2 MB fast page), plain DOS, clean ROM 0.1.26, the
EIZO FlexScan S2134, 26 November 2026. VBESHOW draws a 1-pixel white frame on the edges of the
visible area. With CR16 = Vtotal - 1 (the ROM's value) 103h (800x600, 256 colours, CR16 = 73h),
105h (1024x768, 256 colours, CR16 = 25h) and 114h (800x600, 64K colours, CR16 = 73h) show a black
band at the top of the screen; VBESHOW with /O CR16 = Vtotal - 2 (72h, 24h, 72h), written after
the mode set, shows the whole picture with the frame. 101h and 111h (640x480, Vtotal 525, CR16 =
0Ch) show the whole picture with 0Ch and with 0Bh. VBESHOW's register dump after the 114h runs
(/V) shows CR16 as the only register that differs (73h and 72h) and the same frame period in both
(about 60.5 Hz). Under Windows 98 SE with its S3 display driver,
which sets its modes through 4F02h, the same card showed a much taller band at 800x600 than at
640x480 (where plain DOS shows none; not yet explained).
A band that runs from the frame's start until the line counter's low 8 bits equal CR16 would be
115 lines at 800x600 (Vtotal 628) and 37 at 1024x768 (Vtotal 806), which fits what was seen.
Clean ROM 0.1.27 sets CR16 = Vtotal - 2 in every VESA mode (results 764x_008: CR16 is the only
VESA register that changed against 0.1.26). With it the Windows 98 bands are gone on the
DSP-3364P at 640x480 and 800x600 (26 November 2026), and every VESA mode keeps its frame rate in
VALIDATE. The 86C764-P cards (ECS VI-940 and VI-941B) were not checked for the band under
Windows 98, with either value.

**Tried:** the Trio32/Trio64 data book table 11-2 (End Vertical Blank: the low 8 bits of the line
counter value at which vertical blanking ends; nothing on a value at the frame's last line); VGADOC
VGAREGS.TXT CR16; VESA DMT 1.13 (the line totals); MODE-112 (the horizontal case, from the 86C764-P
card runs).

**Wanted:** a rule for End Vertical Blank in the VESA modes (Vtotal - 2, or another value that ends
the blank inside the frame's last lines), or the statement that the VESA modes may end it at
Vtotal - 2.

## Q-2026-11-26-2

**Status:** answered (export 7851ace, 28 November 2026) by MODE-136, MODE-137 (all modes), MODE-103 and MODE-148 in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md) (decision FIFO-9): M = floor(F x MCLK / (9 x P x B)) - 1, limited to 0-31, in the packed and direct modes; 102h, 104h and the VGA modes keep M = 31. T64-MEM-8 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md) records the cost figures.

**Milestone:** later

**Rules:** MODE-136, MODE-103, MODE-148, T64-MEM-1

**Question:** We saw streaks on the screen while drawing in the VESA modes and took them for
display FIFO underruns. The Trio32/Trio64 data book discusses the display FIFO M parameter (CR54
bits 7-3) in that context, so we tried other M values in the VESA modes, and they made a clear
difference. What M value must a program read after INT 10h AX=4F02h sets each packed and direct
colour VESA mode (100h-107h, 10Dh-117h) on a Trio64? Does it depend on the installed memory (1 MB
with a 32-bit memory bus, or 2 MB), on the MCLK, or on the strapped DRAM timing (CR68 bits 3-0)?

**Observed:** Windows 98 SE with its S3 Trio32/64 display driver, which sets its modes through
4F02h and keeps the CR54 the ROM wrote. Moving the mouse pointer leaves horizontal streaks on the
screen at 256, 64K and 16M colours, at 640x480 and 800x600, on every Trio64 card tested (clean ROM
0.1.27 and 0.1.28, which follow MODE-136, 26 November 2026, MCLK 50.11 MHz):
- ECS VI-940, 86C764-P, 1 MB fast page, CR36 = CEh, CR68 = 00h: the most streaks.
- ECS VI-941B, 86C764-P, 2 MB fast page, CR68 bits 3-0 floating between Dh, 4h and 0h from boot to
  boot: fewer.
- ExpertColor DSP-3364P, 86C764X, 2 MB fast page, CR68 bits 3-0 = Dh: fewer.
On the VI-940, ROM builds that differ from 0.1.28 only in CR54 in the VESA modes gave:
- M halved (101h and 103h: 15, 105h: 10, 110h-112h: 13, 113h-115h: 7): bad streaks.
- M = 7 in every VESA mode: streaks, a little fewer.
- 100h and 101h: 13, 103h: 7, 105h: 4, 107h: 5, 110h-112h: 6, 113h-115h: 3, 116h and 117h: 4
  (the data book's 9 MCLKs for every one of the M+1 cycles, against the time the FIFO lasts at
  the mode's pixel rate): no streaks at all.
On the VI-941B (2 MB), the M = 7 build gave no streaks at 800x600 with 64K colours (114h), where the
same build streaks on the VI-940 (1 MB). The M-halved build on the VI-941B: 114h (M = 7) no streaks,
1024x768 with 64K colours (117h, M = 10) a few streaks, 800x600 with 16M colours (115h, M = 7) more.
RUNTESTS on the VI-940 with ROM 0.1.28 (results 764p_008): VALIDATE 148 PASS / 0 FAIL, with the
video memory test clean in every bank.
Clean ROM 0.1.29 sets M from the 9-MCLK worst case for every VESA mode, by the installed memory
(the FIFO of 64 bytes with 1 MB, 128 with 2 MB):

| Modes | 1 MB | 2 MB | 0.1.28 |
| --- | --- | --- | --- |
| 100h, 101h, 10Dh, 10Eh | 13 | 27 | 31 |
| 103h | 7 | 16 | 31 |
| 105h | 4 | 9 | 20 |
| 107h | - | 5 | 25 |
| 10Fh, 110h, 111h | 6 | 13 | 27 |
| 112h | - | 6 | 27 |
| 113h, 114h | 3 | 7 | 15 |
| 115h | - | 3 | 15 |
| 116h, 117h | - | 4 | 20 |

102h, 104h and 108h keep M = 31. Windows 98 with 0.1.29, 27 November 2026: no streaks on any of
the three cards. On the VI-941B and the DSP-3364P that holds at every resolution and colour depth
tried, 640x480 and 800x600 at 256 colours (M = 27 and 16) included, and on the DSP-3364P also
while playing video. RUNTESTS with 0.1.29 (results 764x_009, 764p_009 on the VI-941B, 764p_010
on the VI-940): VALIDATE 158, 158 and 148 PASS / 0 FAIL, line for line the same as with 0.1.27
and 0.1.28 apart from timing, and CR54 read after each 4F02h as in the table.

**Tried:** the Trio32/Trio64 data book section 7.4 (Display Memory Access Control: M "should be
maximized" without a FIFO underrun; the FIFO filling bandwidth of 120 MB/s with 1 MB and 240 MB/s
with 2 or 4 MB; "One entry cycle requires 6-9 MCLKs; one page mode cycle requires 2 MCLKs"), the
CR54, CR60 and CR68 register descriptions, T64-MEM-1, MODE-103, MODE-136 and MODE-148.

**Wanted:** a rule for M in each VESA mode: a value per mode, or a bound by the mode's pixel rate,
the installed memory, the MCLK and the DRAM timing straps.

## Q-2026-11-27-1

**Status:** answered (export 7851ace, 28 November 2026) by MODE-152 in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md) (owner decision DRV-1): besides MODE-143 and MODE-145 to MODE-149 the mode set writes CR45 bits 0 and 4 = 0 and CR53 = 00h; the registers it lists may keep the driver's values. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) records that the ROM meets it (bench run #391). MQ-17 (the garbled shutdown picture) stays an open observation.

**Milestone:** later

**Rules:** MODE-144, MODE-145, MODE-146, MODE-147, MODE-149, MODE-143, POST-36, B00-22

**Question:** After a display driver has programmed the Trio64 and then hands the screen back to DOS
through INT 10h, which S3 extension registers must a program read with defined values after
AH=00h (and after 4F02h with a VESA mode), whatever the driver left in them, so that the result is
the same as the same mode set after POST? MODE-144 asks for a clean result after a packed mode
set by the BIOS itself, and MODE-145 to MODE-149 list the registers such a mode changes. Does
MODE-144 also hold after a driver, and if so, which registers does it add: for example the
hardware cursor (CR45-CR4F), memory-mapped I/O and the linear window (CR53, CR58-CR5A), the
graphics engine (CR40, 4AE8h, the engine registers), CR55 and the general output port CR5C?

**Observed:** Windows 98 SE with its S3 Trio32/64 display driver, on the ExpertColor DSP-3364P
(86C764X), the ECS VI-940 (86C764-P, 1 MB) and in 86Box with the clean ROM. Windows' exit
("Restart in MS-DOS mode") calls AH=00h AL=03h twice; its switch of an MS-DOS Prompt to full screen
calls AX=0083h only. Three cases where the result depended on what the driver left:
- 86Box, clean ROM 0.1.24 and 0.1.25: after "Restart in MS-DOS mode" the prompt was in video memory
  but the screen stayed black. The attribute controller held index 14h with the palette address
  source (bit 5) at 0, and AR14 = 20h. The clean ROM's mode set since 0.1.26 reads Input Status 1
  before its last 3C0h write, and the prompt shows (on the cards too, ROM 0.1.29).
- 86Box, clean ROM 0.1.25: CR45 = 01h (hardware cursor on, as the driver set it) at the DOS prompt
  and after 4F02h with 101h. The clean ROM's mode sets write CR45 bit 0 = 0 since 0.1.26; on the
  DSP-3364P with 0.1.29 VBESHOW's 101h picture after the restart shows no cursor.
- DSP-3364P and an 86C764-P card, clean ROM 0.1.27: after "Restart in MS-DOS mode" (and on the
  DSP-3364P in the full-screen MS-DOS box) the text was unreadable; on the DSP-3364P every
  character showed the same pattern. VGAREGS there read CR53 = 10h (memory-mapped I/O on), left by
  the driver, with SR09 = 00h; writing CR53 = 00h and then `mode co80` gave a correct prompt. The clean ROM's mode sets write CR53 = 00h since 0.1.28.
RUNTESTS after a Windows session (results 764x_008 and 764p_008, 26 November 2026) shows driver
values in CR46-CR4F in mode 03h (`01 D1 D0 2A` and `01 5E 58 48` in CR46-CR49), where runs after a
plain boot read `07 FF F8 FF`. VGAREGS reads neither the engine registers nor the memory-mapped
registers, so what the driver leaves there has not been seen.

**Tried:** the Trio32/Trio64 data book 11.2 (register access and the locks), 11.4.3 (the hardware
cursor "only works in Enhanced mode"), 13.3.1 (image transfers through the memory-mapped window),
the CR40, CR45-CR4F, CR53, CR55, CR58-CR5A and CR5C descriptions; spec B MODE-143 to MODE-149; spec A
POST-36 (the values POST leaves); bios-rules B00-22; IBM's references, which have no extension
registers.

**Wanted:** a rule: the S3 registers (with their values, or "any value") that a program reads after
AH=00h and after 4F02h whatever state a driver left, or the statement that MODE-145 to MODE-149 are
the complete list, with the registers MODE-144 adds after a driver.

## Q-2026-11-27-2

**Status:** answered (export 7851ace, 28 November 2026) by MODE-102 (all modes) in [spec-b-modeset.md](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md) and VBE-10 in [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md) (owner decision M10F-1): 10Fh is not offered on the Trio64 (not listed, 4F01h and 4F02h return 014Fh); 10Dh and 10Eh may be offered. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM (M10F-1).

**Milestone:** later

**Rules:** CLK-7, MODE-102, MODE-109, MODE-120, MODE-124, CLK-1, PLL-1

**Question:** How does a Trio64 show a 320x200 picture in colour mode 13 (CR67 bits 7-4 = 1101b,
four bytes a pixel), as VESA mode 10Fh needs? MODE-102 (MQ-9) gives the 12.59 MHz pixel clock of
320x200 at 70 Hz as a 25.175 MHz DCLK halved by SR15 bit 4 (CLK-7), and that works in colour modes
9 and 10, but not in colour mode 13 on our cards. Does SR15 bit 4 work in colour mode 13 at all? If
it does, what else must a program read after INT 10h AX=4F02h with 10Fh (for example in CR67,
CR43, SR01, the horizontal CRTC values or the pitch)? If it does not, how is the pixel clock of
such a mode made, or is 10Fh a mode a Trio64 BIOS does not offer?

**Observed:** Clean ROM 0.1.29, 27 November 2026, `VBESHOW 10F` (it writes the picture byte by byte
through the bank window, as for every other VESA mode). After 4F02h with 10Fh: CR67 = D0h, SR15 =
12h, SR12 = 61h, SR13 = 28h (25.06 MHz before the halving), CR00-CR06 = 2Dh 27h 28h 90h 29h 8Fh BFh,
CR13 = A0h, CR51 = 00h (1280 bytes a line), CR50 = 30h, CR3A = 17h, CR3B = 28h, CR43 = 00h,
SR01 = 01h. Measured on the cards: 69.7 Hz, 31.2 kHz, 449 lines: the timing is right.
- ExpertColor DSP-3364P (86C764X, 2 MB, CR36 = 8Eh): each line shows the same short slice from its
  left end, about 32 pixels, about ten times across the screen. The vertical layout is right.
- ECS VI-940 (86C764-P, 1 MB, 32-bit memory bus, CR36 = CEh, CR68 = 00h): narrow copies of the
  white frame across the screen, the bars black, the white shown cyan.
- CR54 = F8h or 00h written after the mode set gives the same picture. SR15 = 02h (no halving)
  gives a line rate the monitor rejects.
- 10Dh and 10Eh (the same timing and SR15 value in colour modes 9 and 10, CR00 = 5Fh, CR01 =
  4Fh) show their pictures correctly on the VI-940. 112h (640x480, colour mode 13, SR15 bit 4 =
  0) is correct on both cards.
- Later the same day: the number of copies is the display FIFO's size (T32/64 7.4: 16 x 8 bytes,
  32 pixels, on 2 MB; 16 x 4 bytes, 16 pixels, on 1 MB). In 10Fh CR3B (28h, CR00 - 5 by MODE-134)
  equals CR02, the blank start; in every other mode CR00 - 5 lies 10 character clocks past it. On
  the DSP-3364P, `VBESHOW 10F` with CR3B = 2Ah, 2Ch or 2Fh written after the mode set, or with
  CR34 = 00h, showed the whole picture; CR3B = 20h (before the display end) did not. Clean ROM
  0.1.30 sets CR3B = 2Ch in 10Fh: CR00 - 5, but at least CR02 + 4.

**Tried:** the Trio32/Trio64 data book 8.1.5 (colour mode 13: "One pixel is transferred to the
DACs each VCLK"), 9.3 (VCLK; the SR15 bit 4 uses it names are colour mode 8 and the VGA 256-colour
modes), table 8-1 (50 MHz in colour mode 13), the SR15, SR01, CR43 and CR67 descriptions; spec B
MODE-102, MODE-109, MODE-124 and CLK-7.

**Wanted:** a rule: the registers a program reads after 4F02h with 10Fh on a Trio64, or the
statement that colour mode 13 does not run with SR15 bit 4 and that 10Fh is not offered; in
particular, the CR3B a mode needs when CR00 - 5 falls on or before the blank start (MODE-134).

## Q-2026-11-27-3

**Status:** answered (export 7851ace, 28 November 2026) by VBE-32 and VBE-50 in [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md) (owner decision WINB-1): one window A, no window B, 4F05h with BL = 01h refused. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) records that the ROM meets it.

**Milestone:** later

**Rules:** VBE-32, VBE-50, VBE-37, VBE-56

**Question:** What does a program read about window B on a Trio64 in the VESA modes: after INT 10h
AX=4F01h, WinBAttributes and WinBSegment (mode information +03h and +0Ah), and after AX=4F05h with
BL = 01h (BH = 00h set, BH = 01h get), the AX that comes back? VBE-32 says there is no window B
(WinBAttributes 00h, WinBSegment 0000h) and VBE-50 that BL = 01h is refused with AX = 014Fh. Do
these hold for what a Trio64 BIOS shows a program, or does it describe a second window, for
example one that overlaps window A at A000h (VBE 1.2 5.2.2.1), and accept BL = 01h?

**Observed:** Clean ROM 0.1.29 in 86Box (DFI K6BV3+, 27 November 2026), VGALOG /M recordings of 44
DOS games. SimCity 2000 calls 4F01h and 4F02h with 101h, then changes the bank with a pair of 4F05h
calls each time: BX = 0000h (window A) and DX = the bank, answered AX = 004Fh, then BX = 0001h
(window B) with the same DX, answered AX = 014Fh: every window B call, half of the 4F05h calls
(16 of the first 32, 512 of the last 1024 kept of 1432 calls). The picture is right, as the game
draws through window A. No other game in
the recordings asks for window B. Transport Tycoon and Transport Tycoon Deluxe use 101h without
4F05h in the logged calls.

**Tried:** VBE 1.2 (vbe12.txt) 5.2.1, 5.2.2 and 5.2.2.1 (single and dual window systems, read
and write windows sharing A000h), 6.3 (WinAAttributes and WinBAttributes bit 0, "window
supported"), 6.7 (4F05h); the Trio32/Trio64 data book 13-1 (one 64 KB page through CR6A bits 5-0
with CR31 bit 0) and the CR31, CR35, CR51 and CR6A descriptions: one bank for both reads and
writes; spec C VBE-32 and VBE-50.

**Wanted:** a rule: the window B fields of 4F01h and the answer to 4F05h with BL = 01h on a Trio64,
or the statement that VBE-32 and VBE-50 already describe what a program sees there.

## Q-2026-11-28-1

**Status:** answered (export 7851ace, 28 November 2026) by TAB-22, BDA-18 and B1A01-1 in [bios-rules.md](../cleanroom-facts/s3/bios-rules.md) (decision DCC-IBM), with the primary extract [ibm-bios-dcc-table.md](../cleanroom-facts/s3/cleanroom/primary-extracts/ibm-bios-dcc-table.md): the 16 entries of IBM's Figure 3-21 in their order, 0040:008Ah = 0Bh after POST, a pair absent from the table returns AL = 1Ah and records nothing. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM.

**Milestone:** later

**Rules:** BDA-18, TAB-22, B1A00-3, B1A01-1

**Question:** On a Trio64 with a colour analogue display and no second display, what does a program
read at 0040:008Ah after POST, and what is the display combination code table it finds through
0040:00A8h (save pointer table offset 10h, then offset 02h): the number of entries, the version,
the highest display type code, and every entry's pair in order? BDA-18 and TAB-22 give the table's
layout and that 0040:008Ah is the number of the active entry, but not which entries the table holds
or where the VGA colour entry sits, so a value for 0040:008Ah cannot be derived from them.

**Observed:** Clean ROM 0.1.29 in 86Box (DFI K6BV3+, 100 MHz, 27 and 28 November 2026), VGALOG /M
recordings of 406 shareware games. After POST 0040:008Ah = 00h and the DCC table has one entry,
08h 00h (VGA with colour display, no second display); AX=1A00h returns AL = 1Ah, BX = 0008h. The
game Fallout! (1991 and 1992 versions) calls AX=1A00h, ignores what it returns, reads 0040:008Ah
itself and stops with "A Color VGA or MCGA video card is required to run FallOut" unless the byte
is 07h or more (seen in its LZEXE-unpacked program: it calls INT 10h function 1Ah subfunction 00h,
then compares the byte at 0040:008Ah with 7 and skips the message only when it is not less). No
other game of the 406 reads it this way.
Issue #176.

**Tried:** RBIL MEM 0040:008Ah, MEM 0040:00A8h, tables #M0037 to #M0040 (the layouts and the display
type codes, no entry list); VGADOC VGABIOS.TXT; Ferraro 9.4.6 and 11.15.1; spec B BDA-18, TAB-22,
B1A00-1 to B1A00-3, B1A01-1.

**Wanted:** a rule: the DCC table a Trio64 BIOS offers (its header bytes and the pairs in order),
and the value of 0040:008Ah after POST with a colour display; or, if it varies, at least the entry
number of the pair 08h 00h.

## Q-2026-11-28-2

**Status:** answered (export 7851ace, 28 November 2026) by VBE-84 and VBE-3 in [spec-c-vbe.md](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md) (owner decision DDC-NONE): on a board without reachable DDC lines BL = 00h returns AX = 004Fh, BX = 0000h; BL = 01h and 02h-FFh return 014Fh, and nothing changes. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM.

**Milestone:** later

**Rules:** VBE-2, VBE-3, VBE-4, POST-36

**Question:** What does a program see from INT 10h AX=4F15h (VBE/DDC) on the Trio64 (86C764X and
86C764-P) boards we test: the ExpertColor DSP-3364P, the ECS VI-940 and the ECS VI-941B? In
particular: (1) with BL = 00h, the AX, BL (DDC1, DDC2, screen blanked) and BH (seconds for one
block) that come back, with a DDC2 monitor attached and with none; (2) with BL = 01h, CX = 0 and
DX = 0, whether the 128-byte EDID block comes back at ES:DI, and the AX with no monitor or a
monitor without DDC; (3) on each board, which bits that a program can read or write carry the DDC
clock and data lines to the monitor (VGA connector pins 15 and 12, and VSYNC for DDC1), or the
statement that a board has no DDC path; (4) whether the screen, the BIOS time of day and serial
input carry on while a block is read.

**Observed:** Clean ROM 0.1.30 answers every 4F15h subfunction with AX = 014Fh and reads no EDID.
VALIDATE gives `4F15 DDC EDID  DDC2 not offered  INFO` on all three cards (runs 764x_010, 764p_011
and 764p_012, 28 November 2026). Windows 98 SE calls 4F15h BL=00h at start-up (Q-2026-11-25-7).
The test monitors, the EIZO FlexScan S2134 and the Dell 2001FP, are DDC2 monitors; the Dell gives
its EDID over DDC2 under Windows 98. The Trio64 has no serial port pins; the bits a board can wire
to the DDC lines are the General Output Port CR5C (output only, latched externally) and the General
Input Port at 3C8h with CR55 bit 2 = 1, and POST-36w leaves CR5C's wiring open (spec A open
question 9). The wiring of the three boards has not been measured.

**Tried:** VESA VBE/DDC Standard 1.1 (18 November 1999, VBEDDC11.PDF from VESA's public standards
collection): 3.1 (status in AX), 3.2.1 (BL = 00h: BL bits 0-2 DDC1, DDC2, screen blanked; BH the
time for one block), 3.2.2 (BL = 01h: CX the port, DX the block number, 128 bytes at ES:DI); VBE
3.0 (function 15h optional, defined in VBE/DDC); E-DDC 1.2 (DDC2B at I2C address A0h/A1h); E-EDID
A2 (the block format); RBIL INT 10h AX=4F15h; the Trio32/Trio64 data book 10.3 and 10.4 (General
Input and Output Ports) and the CR5C and CR55 descriptions; spec A POST-36w and open question 9;
spec C VBE-2, VBE-3 and VBE-4.

**Wanted:** a rule for 4F15h on these boards: the answers to BL = 00h and BL = 01h, and for each
board the readable and writable bits that carry the DDC lines (or "no DDC path, 4F15h fails with
AX = 014Fh"); and whether interrupts may be enabled during the read (VBE-4).

## Q-2026-11-28-4

**Status:** answered (cleanroom export 94d83ea, 4 December 2026) by VBE-100 to VBE-106 and VBE-110 to VBE-115 in [spec-c-vbe.md, "INT 10h AX=4F15h: VBE/DDC (milestone 7)"](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md#int-10h-ax4f15h-vbeddc-milestone-7), with open question 21 of that part, VP-DDC-1 to VP-DDC-3 and VP-GOP-1 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md#monitor-communication-ddc) and the primary extracts [trio64vplus-serial-port-and-mmio-window.md](../cleanroom-facts/s3/cleanroom/primary-extracts/trio64vplus-serial-port-and-mmio-window.md) and [i2c-bus-standard-mode.md](../cleanroom-facts/s3/cleanroom/primary-extracts/i2c-bus-standard-mode.md): on a Trio64V+ in LPB mode the BIOS tries DDC2 through MMFF20, opening and closing the MMIO window within a single access and leaving CR53, CR58, CR59/CR5A, CR6F and MMFF20 as found (VBE-111 to VBE-113). Both boards gave a 128-byte EDID from the Dell 2001FP; the STB wires pins 205 and 206 straight to the connector, the Hercules through a board switch (VBE-114). Still open: the BL = 00h layout and the CX/DX of BL = 01h beyond 0000h (open questions 22 and 23, the VBE/DDC standard has no extract yet). The ROM does not meet these rows yet (it answers as VBE-84).

**Milestone:** later

**Rules:** VBE-84, VBE-3, VBE-4, VP-DDC-1, VP-SYS-1, POST-44, POST-49

**Question:** What does a program see from INT 10h AX=4F15h (VBE/DDC) on the project's two
Trio64V+ (86C765) boards, the STB Powergraph 64 and the Hercules Terminator 64? Both are strapped
for LPB mode (CR6F bit 0 = 0), so VBE-84, which covers a Trio64 and a Trio64V+ in Trio64-compatible
mode, does not name them, and VP-DDC-1 gives them a Serial Port register (MMFF20). In particular:
(1) with BL = 00h, the AX, BL (DDC1, DDC2, screen blanked) and BH (seconds for one block) that come
back, with a DDC2 monitor attached and with none; (2) with BL = 01h, CX = 0 and DX = 0, whether the
128-byte EDID block comes back at ES:DI, and the AX with no monitor or a monitor without DDC;
(3) on each board, whether pins 205 (clock) and 206 (data) reach the VGA connector's DDC pins 15
and 12, and whether a General Output Port bit (SR1C, V+ 12.6) must have a given value for that, or
the statement that a board has no DDC path; (4) at which addresses a program reaches the Serial
Port register on these boards after POST (MMIO offset FF20h, or I/O E2h or E8h by CR6F bits 2-1),
and which registers (CR53, CR58, CR6F bits 2-1, MMFF20, SR1C) read the same before and after a
4F15h call; (5) whether the screen, the BIOS time of day and serial input carry on while a block is
read.

**Observed:** Clean ROM 0.7.4 answers 4F15h on these boards as VBE-84 gives it: BL = 00h AX =
004Fh, BX = 0000h; BL = 01h and 02h-FFh AX = 014Fh. VALIDATE gives
`VBE  4F15 DDC EDID  caps 0000 DDC2 not offered  INFO` on both (runs 765_002, Hercules, CR2F = 54h,
and 765_003, STB, CR2F = 41h with PCI revision 40h, 28 November 2026). Both boards read CR6F = 1Eh
after POST: bit 0 = 0 (LPB mode), bit 2 = 1 (the Serial Port register at its MMIO address only, no
I/O), bit 1 = 1. The Serial Port register has not been read or driven on either board, and the
pins have not been traced. The test monitors, the EIZO FlexScan S2134 and the Dell 2001FP, are DDC2
monitors; the Dell gives its EDID over DDC2 under Windows 98.

**Tried:** the Trio64V+ data book DB018-A: 1.4 (the serial port is an LPB-mode feature), 12.6 (the
serial communications port, the General Output Port selecting I2C or DDC lines), 15.3.1 and
15.3.2 (the memory-mapped register windows), CR53, CR6F and MMFF20 (section 22); VESA VBE/DDC
Standard 1.1: 3.2.1 (BL = 00h) and 3.2.2 (BL = 01h); E-DDC 1.2 (DDC2B at I2C address A0h/A1h);
chip rules VP-DDC-1 and VP-SYS-1; spec A POST-44, POST-49 and open question 15 (SR1C); spec C
VBE-84, VBE-3 and VBE-4; milestone 7 (M7-DDC); Q-2026-11-28-2 and its answer.

**Wanted:** the milestone 7 rows of 4F15h for a Trio64V+ in LPB mode, which VBE-84 says are still
to be written: the answers to BL = 00h and BL = 01h on each of the two boards; whether each board
wires pins 205 and 206 to the monitor and any General Output Port value that needs; the address a
program may use for the Serial Port register and the registers a 4F15h call must leave as found;
and whether interrupts may be enabled during the read (VBE-4). If a board has no DDC path, the
statement that VBE-84's answers hold on it.

## Q-2026-11-29-1

**Status:** answered (cleanroom export 5bf2ef3, 12 December 2026) by part E, [spec-e-vbe2.md](../cleanroom-facts/s3/cleanroom/spec-e-vbe2.md) (V2E-1 to V2E-81, with "Rows of parts A, B and C that read differently with part E"), and the primary extracts [vbe-2.0-lfb-palette-pm-interface.md](../cleanroom-facts/s3/cleanroom/primary-extracts/vbe-2.0-lfb-palette-pm-interface.md) and [trio-linear-addressing-window.md](../cleanroom-facts/s3/cleanroom/primary-extracts/trio-linear-addressing-window.md). V2E-80 is the smallest set for VbeVersion 0200h; part C stays the contract until the ROM reports 0200h, and the owner schedules the milestone. Open in part E: its open questions 1 to 9 (owner decisions and card observations). The ROM is still a VBE 1.2 BIOS.

**Milestone:** later

**Rules:** VBE-3, VBE-21, VBE-22, VBE-30, VBE-31, VBE-40, VBE-63, VBE-66, VBE-68, VBE-82, MODE-131,
MODE-132, MODE-146, POST-11, POST-12, POST-13, POST-33, CONV-1, CONV-2, T64-REG-2

**Question:** The owner wants the ROM to become a minimal VBE 2.0 BIOS with a linear frame buffer
on the Trio64 family (86C764X, 86C764-P, 86C765, 86C775). What must a VBE 2.0 program see, and may
rely on, from such a BIOS on these chips? In particular: (1) 4F00h with 'VBE2' in the signature
field: the 512-byte VbeInfoBlock, VbeVersion 0200h, OemSoftwareRev, the OemVendorNamePtr,
OemProductNamePtr and OemProductRevPtr strings (where they may point, and whether they must also be
in the OemData area), the fields with no signature or 'VESA', and how VBE-21 and VBE-22 change;
(2) 4F01h: ModeAttributes D7 (linear frame buffer available), PhysBasePtr, OffScreenMemOffset and
OffScreenMemSize in each listed mode, and what they read when BAR0 is 00000000h (POST-12) or the
installed memory is 1 MB; (3) 4F02h with BX bit 14 = 1: which modes accept it (the packed and
direct modes, the planar 102h and 104h, the text modes), the state of linear addressing a program
may then rely on (CR58 bit 4 and window size bits 1-0 or 4AE8h bit 4, CR59/CR5A, the A0000h
window, the engine and enhanced mode of T64-REG-2), how MODE-131, MODE-146, CONV-1 and CONV-2 read
for a linear mode set and for the next banked or VGA mode set, and what 4F03h returns in BX bit 14
afterwards; (4) 4F05h, 4F06h, 4F07h and 4F08h in a linear mode: which answers change (VBE 2.0's
AH = 03h, 4F06h BL = 02h and 03h of VBE-63, 4F07h BL = 80h of VBE-66 and open question 12, VBE-82);
(5) 4F09h (set and get palette data, BL = 00h, 01h, 02h, 03h, 80h): the entry format, the 6-bit
and 8-bit DAC widths of 4F08h, and the answers in the planar and direct modes; (6) 4F0Ah: the
table a program may rely on (the offsets of the 4F05h, 4F07h and 4F09h code and of the port and
memory list), what that code may and may not touch, and whether a BIOS may return AX = 014Fh or
VBE-3's refusal instead and still report 0200h; (7) any difference between the four chips (the
Trio32's 2 MB limit, the Trio64V+ powering up with CR58 bit 4 = 1 and CR53 bits 4-3 = 01b, POST-50;
the Trio64V2's 1-cycle linear addressing, CR87 bit 1).

**Observed:** Clean ROM 0.8.0 (main 02f86c6) is a VBE 1.2 BIOS: 4F00h writes 256 bytes with
VESAVersion 0102h whatever the signature field holds; 4F01h reports ModeAttributes D7 = 0 and 00h
from 28h on; 4F02h with BX bit 14 = 1 returns AX = 014Fh (a reserved bit, VBE-40); 4F09h and 4F0Ah
return AX = 0100h (VBE-3). After POST CR58 bit 4 = 0 and CR59/CR5A hold BAR0 bits 31-23 (POST-11,
POST-13). Linear addressing has not been turned on, on any card or in the emulator; the emulator
has no linear frame buffer.

**Tried:** VESA VBE Core Functions 2.0 (vbe20.pdf): 4.2 to 4.11 (the 512-byte VbeInfoBlock, the
2.0 ModeInfoBlock fields, mode number bit 14, functions 09h and 0Ah, and the "required function"
wording for both), 5.3; VBE 3.0 (vbe3.pdf) for the later wording of the same fields; Haakenson,
DDJ July 1995; the Trio32/64 data book 13.1 (linear addressing, CR58 bit 4 or 4AE8h bit 4, the
window size in CR58 bits 1-0, the base in CR59/CR5A, up to 2 MB on the Trio32 and 4 MB on the
Trio64), CR58, CR59-CR5A, 4AE8h and 19 (Base Address 0); the Trio64V+ data book CR53, CR58; the
Trio64V2/DX/GX data book 3.5 (1-cycle linear addressing, CR87); chip rules T64-REG-2, ENG-2,
ENG-3; spec A POST-11 to POST-13, POST-33, POST-50, CONV-1, CONV-2; spec B MODE-131, MODE-132,
MODE-146; spec C VBE-3, VBE-21, VBE-22 and its source legend ("never a source of a 2.0-only
feature").

**Wanted:** rows of a VBE 2.0 part for these chips: 4F00h, 4F01h and 4F02h/4F03h as above, the
changes to the 1.2 rows they replace (VBE-21, VBE-22, VBE-40, MODE-131, CONV-1, CONV-2 and the
others listed), 4F09h and 4F0Ah, and the rows that differ by chip; and the smallest set of these
that a program may rely on for a BIOS to report VbeVersion 0200h.

## Q-2026-11-29-2

**Status:** answered in part (cleanroom export 94d83ea, 4 December 2026) by POST-51 to POST-60 in [spec-a-post.md, "The Trio64V2/DX (86C775): milestone 7"](../cleanroom-facts/s3/cleanroom/spec-a-post.md#the-trio64v2dx-86c775-milestone-7) with ROM-11 to ROM-13 (an image of its own with device ID 8901h; subsystem IDs 5333h:8901h, owner decision SUBSYS-1, open questions 18 and 19 of part A), MODE-154 to MODE-161 in [spec-b-modeset.md, "The Trio64V2/DX (86C775): milestone 7"](../cleanroom-facts/s3/cleanroom/spec-b-modeset.md#the-trio64v2dx-86c775-milestone-7), and VBE-121 to VBE-127 in [spec-c-vbe.md, "INT 10h AX=4F15h on a Trio64V2/DX: milestone 7"](../cleanroom-facts/s3/cleanroom/spec-c-vbe.md#int-10h-ax4f15h-on-a-trio64v2dx-milestone-7). Still open: 4 MB on a Trio64V2/DX (open question 20 of part A) and the BX of 4F15h BL = 00h (open question 23 of part C). The cleanroom export 5bf2ef3 (12 December 2026) adds black-box observations to both (two Trio64V2/DX BIOSes allow for 4 MB in the emulator; on both project boards CR6A bit 5 and CR69 bit 3 hold a written value; 4F15h BL = 00h gives BX = 0102h with a DDC2 monitor), and both stay open. The ROM has no 86C775 image yet.

**Milestone:** later

**Rules:** POST-43, POST-44, POST-46, POST-47, POST-50, POST-22, POST-23, POST-25, POST-36, ROM-2,
ROM-4, CLK-1, PLL-1, VP-SYS-1, VBE-84, MODE-136, MODE-153, V2-ID-1, V2-CLK-1, V2-PLL-1, V2-REG-6

**Question:** The owner wants the ROM to support the Trio64V2/DX (86C775), the third chip of
milestone 7, after the Trio64 and the Trio64V+ (issue #260). Spec A says "The 86C775 rows are still
to be written". The owner has decided that the 775 gets an image of its own, built next to the
764/765 image, so the question of one image for all three chips is withdrawn; the GX (86C785) is
left out, as the project has no GX card to test SGRAM on. The V2 chip rows themselves are asked
for in Q-2026-12-02-1. What must a program, and the system BIOS before the ROM runs, see on a
Trio64V2/DX card for the ROM to support it? In particular: (1) the image: the ROM-2 and ROM-4 rows
for a 775 image (PCI data structure with device ID 8901h); (2) the PCI subsystem ID (V2 3.8): with
CR37 bit 2 = 1 at power-on, the chip answers the system BIOS's reads of configuration 2Ch-2Fh from
ROM bytes C0040h-C0043h, until the video BIOS copies them to CR81-CR84 and clears CR37 bit 2. What
must those four bytes hold in an image of ours, which values a program may then read at 2Ch-2Fh and
in CR81-CR84, whether a warm boot changes them, and whether a display driver depends on them; (3)
the identification (CR2D = 89h, CR2E = 01h, CR2F by stepping) and the Trio64V+ rows (POST-44 to
POST-50, POST-25) that hold on a Trio64V2/DX as written, and those that change; (4) memory: the
size detection and memory test with 1 MB and 2 MB (V2 4.1 makes CR69 bit 3 reserved, 2 MB at
most), and the memory clock and DRAM timing a program may rely on with the CR36 bits 3-2 memory
types (V2 3.1.2 gives the limits, 66 MHz fast page and 60 MHz 1-cycle EDO, not the value to use);
(5) the mode set: the display FIFO values per mode (MODE-136, MODE-153; V2 4.1 moves the CR54 M
bits, CR54 bit 2 now the lsb; V2 3.2.5 adds CR85 and the L parameters of CR90-CR93, which it ties
to the Streams Processor), and the VESA modes and refresh rates the chip allows with 1 MB and 2 MB
of EDO; (6) DDC: decision M7-DDC judges DDC on the 775 (the GW503A); the answers of 4F15h (VBE-84
for a Trio64V2), with the serial port at MMFF20 as on the Trio64V+ (Q-2026-11-28-4).

**Observed:** Clean ROM 0.8.1 (main 9b489d4) has no Trio64V2 code: its PCI data structure has
5333h:8811h, POST identifies a Trio64 (CR2E 10h/11h) or a Trio64V+ (CR2F bit 6), and bytes
40h-43h of the image are code (19h C0h 50h 75h), not subsystem IDs. Neither 775 card, the Gainward
GW503A (2 MB EDO, PCI 5333:8901) and the ST775C (rev C, 1 MB EDO), has run it. The emulator has a
Trio64V2 model (`--chip 775`: CR2D-CR30 = 89h 01h 06h E1h, PCI 8901h); with the device ID patched
(build.py --device 0x8901) the ROM runs POST and INT 10h there and signs on with "S3 chip ID 8901
rev 06", no chip name, which says nothing about the card. Main 620e472 (ROM 0.9.2) is the same in
all of this.

**Tried:** the Trio64V2/DX & GX preliminary data book (trio64v2-dx-gx.pdf): 3.1 (memory, DRAM
speed), 3.2.5 (FIFO fetching), 3.5 (1-cycle linear addressing, CR87 bit 1), 3.6 (DCLK PLL 340 MHz,
SR12 bit 7), 3.8 (PCI subsystem ID, CR37 bit 2, C0040h-C0043h, CR81-CR84), 4.1 (the registers
changed from the Trio64V+: SR1, SRA, SRD, SR12, SR1C, CR2D-CR2F, CR32, CR36, CR37, CR40, CR54,
CR66, CR68, CR69 and more), 4.2 (the new registers: SR1A, SR1B, CR23, CR26, CR72, CR80-CR88,
CR90-CR93), and the pin description of SPCLK and SPD (the serial port enabled by MMFF20 bit 4). The book's own "the BIOS
must" lines (SR1A bit 4 = 1 at reset, CR26 = 00h at each mode set) the clean side takes from the
book. The Trio64V+ data book DB018-A and the Trio64UV+ book for the inherited rows (chip-rules.md,
"Inheritance"); PCI 2.3 6.3.1.2 (one vendor and device ID per PCI data structure); The PCI ID
Repository (8901h: Trio64V2/DX or /GX); spec A POST-43 to POST-50, ROM-2, ROM-4; spec C VBE-84;
milestone 7 scope and decision M7-DDC (clean-room.md).

**Wanted:** the 86C775 rows of spec A (POST, identification, memory, clocks, the subsystem ID),
spec B (the mode set rows that differ on a Trio64V2/DX) and spec C (4F15h and the mode list), and
the ROM-2 and ROM-4 rows for a 775 image of its own; with each row the program-visible behaviour a
ROM must give.

## Q-2026-12-01-4

**Status:** answered (cleanroom export 94d83ea, 4 December 2026) by open question 17 of [spec-a-post.md](../cleanroom-facts/s3/cleanroom/spec-a-post.md#open-questions) and POST-23 (owner decisions MCLK-55 and MCLK-SKIP), with T64-MEM-4 in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md#memory): SRA bit 7 is allowed at 57 MHz and above and setting it there is a project design choice (POST-20); most stock BIOSes that load 57 MHz or more leave it 1, none sets SR15 bit 7. The default build loads 54.89 MHz (input 54.9 MHz) and the build refuses an input from 55 to 57 MHz, so the 55-57 MHz clause never arises. [findings.md](../cleanroom-facts/s3/cleanroom/findings.md) flags the ROM (POST-23: the default build loads 55.04 MHz).

**Milestone:** later

**Rules:** POST-20, POST-36c, POST-23, MODE-145 (SRA in a mode set)

**Question:** On the Trio64 family, may SRA bit 7 (2-MCLK CPU writes to memory) be 1 at a memory
clock of 57 MHz or more, up to the 70 MHz a build may load (POST-23), and should a BIOS set it
there? In particular: (1) does a program see anything different with the bit on above 57 MHz: the
bytes it writes and reads back through the VGA and VESA windows with 8-, 16- and 32-bit accesses,
the graphics engine's results and the picture; (2) does that depend on the chip (86C764-P, 86C764X,
86C765), the memory type and speed (fast page 70 ns, EDO), or the memory size (1, 2, 4 MB); (3) the
data book asks for SR15 bit 7 with it between 55 and 57 MHz when linear addressing is used; is there
a corresponding condition above 57 MHz; (4) as a black-box observation, what value of SRA a program
reads after POST and after a mode set (03h, 12h, 13h, 4F02h 101h) on the stock BIOS of the
DSP-3364P, which runs its memory clock at about 70 MHz, and on the stock BIOSes of the other cards.

**Observed:** Clean ROM sets SRA bit 7 = 1 in every mode set below 57 MHz and 0 from 57 MHz on
(build input, issue #186). On the DSP-3364P (86C764X, 2 MB fast page) at 70 MHz, VIDSPEED (bytes per
millisecond, 32-bit writes, stock BIOS / clean ROM with the bit 0 / clean ROM with the bit 1): 80x25
text 51200 / 39384 / 56888, mode 13h 51360 / 40554 / 58724, mode 12h 25533 / 20310 / 29344, 800x600
16 colours 27876 / 19418 / 28029, 640x480x256 29069 / 40127 / 57838; the bit adds 30-45 % to
16- and 32-bit writes in every mode and changes no read speed. With the bit 0 the stock BIOS was
17-33 % faster in the planar modes and 21-24 % on 32-bit writes in text and 13h; with it 1 the clean
ROM is at or above the stock BIOS in every mode but 1024x768 16 colours (-4 %, where the stock BIOS
runs interlaced at 33 kHz). With the bit on at 70 MHz on the same card (SRA = 80h read back), the
clean side's tests pass: VALIDATE 183 PASS / 0 FAIL / 0 WARN (its video memory, VBE window and
graphics engine checks included), and the VGASHOW, EGASHOW, CGASHOW and VBESHOW pictures of every
mode were right. This card is the only one the clean side has run above 55 MHz.

**Tried:** the Trio32/64 data book SRA bit 7 ("Setting this bit to 1 improves performance for
systems using an MCLK less than 57 MHz. For MCLK frequencies between 55 and 57 MHz, bit 7 of SR15
should also be set to 1 if linear addressing is being used") and SR15 bit 7; section 7.3 (memory
cycle timing); the Trio64V+ data book SRA; spec A POST-20, POST-23 and open question 5 (answered
"allowed and not needed above 57 MHz", from a VRAM test it records on the VI-940 at 59.96 and 69.8
MHz; the clean side's card runs of that board are all at 55 MHz or below, so that bench is not
confirmed).

**Wanted:** a rule for SRA bit 7 by memory clock: whether a BIOS of these chips may (or should) set
it at 57 MHz and above, and any chip, memory type or size where it must stay 0 there; and as a
black-box observation, SRA after POST and after the mode sets above on the stock BIOSes of the
DSP-3364P (at its 70 MHz) and the other cards.

## Q-2026-12-02-1

**Status:** answered (cleanroom export 94d83ea, 4 December 2026): the `V2-` rows (V2-ID-1 without its INF parts, V2-CLK-1, V2-CLK-2, V2-PLL-1 to V2-PLL-3, V2-MEM-1 to V2-MEM-4, V2-REG-1 to V2-REG-7, V2-PCI-1, V2-GOP-1, V2-DDC-1) crossed in [chip-rules.md](../cleanroom-facts/s3/chip-rules.md), with the primary extracts [trio64v2-changes-for-the-bios.md](../cleanroom-facts/s3/cleanroom/primary-extracts/trio64v2-changes-for-the-bios.md) and [trio64v2-3.8-pci-subsystem-id.md](../cleanroom-facts/s3/cleanroom/primary-extracts/trio64v2-3.8-pci-subsystem-id.md); CLK-1 names the V2 through V2-CLK-1. The ROM has no 86C775 image yet (Q-2026-11-29-2).

**Milestone:** later

**Rules:** V2-ID-1, V2-CLK-1, V2-PLL-1, V2-REG-6, CLK-1, PLL-1, VP-ID-1

**Question:** May the Trio64V2 rows of chip-rules.md (prefix `V2-`) cross now that the 86C775 is a
target of the clean ROM (issue #260, milestone 7)? The clean side has the IDs of four of them only
as citations (V2-ID-1, V2-CLK-1, V2-PLL-1, V2-REG-6) and does not know whether there are more. In
particular: (1) every `V2-` row, with its text and sources; (2) V2-ID-1 without its driver-INF
parts, which the ID-INF decision cuts; (3) whether CLK-1, whose chip column names T32, T64, V+ and
UV+, holds on the Trio64V2/DX, or what V2-CLK-1 gives in its place (the highest DCLK per colour
mode, CR67 bits 7-4); (4) any row of the "Inheritance" rule (Trio64V+ rows that hold on a
Trio64V2, or not) that names the Trio64V2.

**Observed:** The cleanroom export of 28 November 2026 (7851ace) has no `V2-` row in chip-rules.md.
Its allowlist says the citations of V2-CLK-1 and V2-PLL-1 "may stand (`allow-cite:`): they are
other-chip or contrast examples and do not clear those rows", and the same for V2-REG-6 in spec B
question 14; the other rule IDs of chip-rules.md "are cut (CH-8) or outside milestones 1-4 and do
not cross". The ID-INF decision cuts "the INF parts of VP-ID-1/V2-ID-1". The tools and the
emulator of the export cite V2-PLL-1 (the 340 MHz DCLK VCO limit) and V2-REG-6 (SR01 bit 5, the
screen off up to 3 HSYNCs later) without the rows.

**Tried:** the cleanroom exports of 24 November (b88fe46) and 28 November 2026 (7851ace):
chip-rules.md, its "Inheritance" and "Documents" sections, the allowlist; the Trio64V2/DX & GX
preliminary data book (trio64v2-dx-gx.pdf), section 3 (changes from the Trio64V+) and section 4
(register changes), which the clean side can read but which does not say which Trio64V+ rows still
hold; Q-2026-11-29-2, which asks for the behaviour and points here for the rows.

**Wanted:** the `V2-` rows of chip-rules.md cleared to cross, V2-ID-1 without its INF parts, and
CLK-1 with the Trio64V2/DX in its chip column or V2-CLK-1 in its place; or, for any row that may not
cross, the reason.

## Q-2026-12-12-2

**Milestone:** later

**Rules:** MODE-153, POST-49, MODE-162, POST-61

**Question:** MODE-153 (decision VP-FIFO-4) has every mode set on a Trio64V+ in LPB mode write MM81EC
= 00003000h by one 32-bit write through the Trio64-type window. On one of the two project boards that
write, made by a mode set under Windows 98 SE with its S3 Trio32/64 display driver, locks the machine
(below). May a ROM write MM81EC at POST only, and leave it as found in every mode set? POST-49 says POST
writes neither MMFF00 nor MM81EC: may POST make this one write, so that a warm boot does not keep an
allocation a display driver left (open question 16)?

**Observed:** STB Powergraph 64 (Trio64V+, PCI revision 40h, 1 MB 1-cycle EDO), Windows 98 SE with its
S3 Trio32/64 display driver, 12 and 13 December 2026, test images of the clean ROM that differ in this
write only:
- the write in every mode set, first thing in the mode set: the machine stops at the Windows login,
  keyboard dead (Caps Lock does not toggle);
- the write in every mode set, after CR67 bits 3-2 = 00b, CR54 and CR60 are written and the graphics
  engine reports idle: the machine stops about one second after the login, the same way;
- the write at POST only, never in a mode set: Windows logs in and works;
- no write at all: Windows logs in and works.

Removing the stale display adapters from the Windows device list did not change it. In plain DOS every
form passes VALIDATE and S3TESTS (bench run 765_024) and no mode set stops the machine. The Hercules
Terminator 64 (Trio64V+, revision 54h, 2 MB) runs Windows with the write in every mode set, with no stop.

**Tried:** MODE-153 and its source (four Trio64V+ BIOSes write MM81EC at POST through that window; the
BIOSes observed write no streams register in a mode set), MODE-162, POST-49, POST-61; V+ section 21
(MM81EC) and 15.3.1 (the window: 32-bit writes only).

**Wanted:** MODE-153 changed to a write at POST (and POST-49 to allow it), or a rule for a mode set that
the display driver of milestone 10 survives on both project boards.

## Q-2026-12-12-3

**Status:** withdrawn by the owner, 13 December 2026: from ROM 0.9.23 the default memory clock is 50.11 MHz on every chip (Q-2026-12-13-2) and the clean side follows MODE-137 as it stands, the bound in every mode with every memory size, 111h and 114h with 1 MB included.

**Milestone:** later

**Rules:** MODE-137 (all modes), MODE-136, T64-MEM-1

**Question:** The owner keeps two display FIFO values below the MODE-137 bound in the 86c764 image
with 1 MB of video memory, as a project decision: M = 4 (CR54 = 20h) in 111h, where the bound is 6,
and M = 2 (CR54 = 10h) in 114h, where it is 3. Every other packed and direct colour mode, and every
mode with 2 MB, takes the bound. Can MODE-137 record these two as a project design choice (an
exception with 1 MB in 111h and 114h, or M below the bound allowed where a card shows streaks at
it), so that the findings no longer flag them? If not, what may a ROM do within the rules when a
card streaks at the bound?

**Observed:** ECS VI-940 (86C764-P, 1 MB fast page memory, MCLK 54.89 MHz), Windows 98 SE with its
S3 Trio32/64 display driver:
- 800x600 in 64K colours (114h): windowed MPEG playback in Windows Media Player streaked heavily at
  M = 3, AVI playback less; at M = 2 both were acceptable. In the same run 1024x768 in 256 colours
  showed minor white pixel noise and 640x480 in 64K colours none. Not reproduced under Windows ME;
  under a reduced Windows 98 install not on every run.
- 640x480 in 64K colours (111h): streaks at M = 6 and at M = 5, none at M = 4.
- At the bound VALIDATE, S3TESTS and VBESHOW pass in both modes (bench run 764p_005); the streaks
  show only under Windows load. The 2 MB cards (VI-941B, DSP-3364P) are clean at the bound.

**Tried:** MODE-137's bound in every other mode (clean); T32/64 7.4 (the 6-9 MCLK entry cycle the
bound takes at 9). Not tried yet: the bound with CR31 bit 2 = 0 or SRA bit 7 = 0 in these two modes
with 1 MB.

**Wanted:** MODE-137 amended to allow these two values with 1 MB, or a rule for what a ROM does when
a card streaks at the bound.

## Q-2026-12-13-1

**Milestone:** later

**Rules:** ROM-9, ROM-8, ROM-10, ROM-14, POST-39

**Question:** (Spec A open question 13.) Does the identification a video ROM carries affect compatibility? Which programs that
run with Trio64 and Trio64V+ cards (DOS programs and games, display drivers, Windows, system BIOSes)
read identification bytes or text from the video ROM, which bytes or text do they look for and at
which offsets, and what does each do differently when it finds them or not? In particular:
(1) Ferraro 9 (Table 9.23, "IBM Logo") puts the characters "IBM" at C000:001Eh and says that several
software products test them to decide that an EGA or a compatible is present: which programs do, and
does any of them behave differently with the mark there? (2) Does any program look for other
identification text (a copyright notice, the word "VGA" or "compatible", a date) at a fixed place
in the ROM? (3) ROM-10 and ROM-14 keep names out of the image and its first 320 bytes: can they
record Ferraro's mark as allowed?

**Observed:** From 0.9.19 the clean ROM carries "IBM" at 1Eh-20h, as Ferraro Table 9.23 places it,
as a project choice; to make room, its PCI data structure moved from 20h to 24h (the pointer at 18h
says 0024h). Apart from those three bytes and the PCI data structure, its first 320 bytes hold no
text. Its POST prints its own identification.

**Tried:** Ferraro 9 (the EGA identification text and Table 9.23); spec A ROM-8, ROM-9 and open
question 13 (answered 14 November 2026: no milestone 1-4 client found that needs the mark); PCI 2.3
6.3.1.1 and 6.3.1.2 (the ROM header and the PCI data structure).

**Wanted:** a rule: which identification bytes or text the ROM should carry, where, and for which
programs, with "IBM" at C000:001Eh recorded in ROM-9, ROM-10 and ROM-14.

## Q-2026-12-13-2

**Milestone:** later

**Rules:** POST-23, POST-22, CONV-12, MODE-153, MODE-137

**Question:** POST-23 gives the default build 54.9 MHz (54.89 MHz) for every chip. On a Trio64V+ with
1 MB, windowed video under Windows 98 SE shows thin black lines at that memory clock and none at 50 MHz
(below). May the default for a Trio64V+, and for a Trio64, be 50 MHz (50.11 MHz, SR10/SR11 = 41h/28h),
or 50 MHz with 1 MB only? Which memory clock does a program read after POST on a Trio64V+ board with its own BIOS, with 1 MB
and with 2 MB?

**Observed:** STB Powergraph 64 (Trio64V+, PCI revision 40h, 1 MB 1-cycle EDO), stock Windows 98 SE
with its S3 Trio32/64 display driver, a windowed movie at 1024x768 in 256 colours, 13 December 2026,
the clean ROM:
- at 54.89 MHz (41h/2Ch): thin black lines that move up and down inside the video window, with every
  display FIFO M tried (CR54 = 08h, 20h, 30h, 64h, FCh: M = 1, 4, 6, 44, 63 MCLKs);
- at 50.11 MHz (41h/28h), CR54 = 30h (MODE-153): no lines.
At 54.89 MHz, 640x480x8, 800x600x8 and 800x600x16 played clean, and so did full-screen playback. During
windowed playback the display driver turns the Streams Processor on (CR67 = 0Ch) and sets MM81EC =
0000A10Ch itself; SR10/SR11 stay as POST left them (CONV-12). The 2 MB boards (Hercules Terminator 64,
a 2 MB Trio64 card) play clean at 54.89 MHz. The clean ROM now defaults to 50 MHz on the Trio64V+, and
from 0.9.23 on the Trio64 too: at 54.89 MHz a 1 MB Trio64 (ECS VI-940, 86C764-P) streaked in windowed
video playback under Windows 98 SE in 640x480 and 800x600 in 64K colours at MODE-137's display FIFO
bound (Q-2026-12-12-3).

**Tried:** POST-21 to POST-23, CONV-12, MODE-153 and its source, VP-MEM-5 (V+ 7.5: "The N and M
parameter settings will normally have little effect"), the V+ data book's MCLK limit (60 MHz) and the
memory timing registers (CR58 bit 7, CR68, MM81EC bits 15-16).

**Wanted:** POST-23 with a default memory clock for the Trio64V+ and the Trio64 (by memory size if
needed), and the memory clock the boards' own BIOSes load, as a black-box observation.

## Q-2026-12-13-3

**Milestone:** later

**Rules:** POST-36e, POST-50, MODE-150, VBE-131, VP-DDC-2

**Question:** On each of the two project Trio64V+ boards (STB Powergraph 64, Hercules Terminator 64), both
in LPB mode (CR6F bit 0 = 0), the Trio64V+ data book says the chip drives a VESA Advanced Feature
Connector with its own video signal when a program sets SRD bit 0 = 1 (ENFEAT, pin 151, driven low)
and SRD bit 1 = 1 (the LPB feature connector), with SR1C bits 1-0 = 00b, the LPB off (MMFF00 bit 0 = 0)
and the Streams Processor off (CR67 bits 3-2 = 00b): with EVIDEO (pin 203), ESYNC (pin 183) and EVCLK
(pin 204) high, PA 15-0 (pins 201-199, 189-185, 202, 184, 175, 174, 155, 154, 147, 146) are the pixel
data outputs and VCLK (pin 148), HSYNC (pin 149), VSYNC (pin 150) and BLANK (pin 206) are outputs
(V+ 12.5, table 12-3, SRD). (1) Do the two boards route those pins to a connector on the card, with
EVIDEO, ESYNC and EVCLK pulled up there (a continuity measurement, as the probe of open question 24)?
(2) Is that programming alone enough for the connector to carry the video signal of the current mode
with the VGA connector's picture unchanged, and what SRD bits 1-0 does a program read after POST, and
after a mode set, on a board with its own BIOS, in a mode with a dot clock at or below 37.5 MHz and in
one above it (the book limits the connector clock VFCVCLK/DCLK to 37.5 MHz, table 4-15 note 2)? (3) On
the 2 MB Hercules with the LPB feature connector enabled, is the 32-bit PD bus restriction the book
gives for the Trio64-compatible connector (SRD bit 1 = 0, force CR68 bit 7 = 0) absent, so CR36, CR68
and SRA read as with the connector off and the picture is unchanged?

**Observed:** The clean ROM leaves SRD = 00h at POST (POST-36e) and no mode set writes an SRD bit
(MODE-150; issue #365 keeps a 4F10h power state through a mode set); its 4F15h clears SRD bits 1-0 for
a DDC transfer and restores them after (VBE-131, VP-DDC-2: with the connector enabled, SPCLK on pin
206, shared with BLANK, could stay high while MMFF20 asks for a low clock). Both project V+ boards
read CR6F bit 0 = 0 (LPB mode; VBE-119). Whether the two boards wire the feature connector pins of
table 12-3 to a connector on the card is not known on the clean side; the probe of open question 24
reached only the VGA connector's pins 12 and 15 against the General Output and Input Port pins. No
feature connector register has been written on a card yet.

**Tried:** V+ data book 12.5 (the feature connector interface and its enable sequence, "For a VAFC
implementation, VFCESYNC and EVFCVCLK are pulled up"), table 12-3 (the LPB PCI pins), table 3-1, the
SRD, SR1C and SRB register descriptions (section 16), tables 4-14 and 4-15 (the output timing and the
37.5 MHz limit), section 7.1 (memory configurations: the 32-bit PD restriction only with SRD bit 1 = 0,
and never with 4 MB); spec A POST-36e, POST-48 and POST-50; spec C VBE-110 to VBE-119 and VBE-131; chip
rules VP-DDC-2, VP-GOP-1 and VP-MEM-4.

**Wanted:** (a) a board input, as VBE-114 gives the Hercules' switch setting: whether each project
Trio64V+ board routes the table 12-3 pins to a physical connector and pulls EVIDEO, ESYNC and EVCLK up
there; (b) a rule that setting SRD bits 1-0 = 11b with SR1C bits 1-0 = 00b, MMFF00 bit 0 = 0 and CR67
bits 3-2 = 00b is enough for the connector to carry the mode's video signal with the VGA picture
unchanged, or the further observable state a program must set; (c) as a black-box observation, the SRD
bits 1-0 a board's own BIOS leaves after POST and after a mode set, in modes at or below and above
37.5 MHz dot clock; (d) confirmation that on 2 MB in LPB mode the connector needs no CR68 bit 7 = 0
and changes no register a program reads.

## Q-2026-12-14-1

**Milestone:** later

**Rules:** B0D-1, B101B-1, B12.32-1, VBE-25, VBE-34

**Question:** The rule files say different things in the places below (issue #391, found in the
clean-room pass of #307). Which reading is correct in each?
(1) bios-rules.md spells two rule IDs `B0Dh-1` (line 494) and `B101Bh-1` (line 797), while their
siblings are `B0D-2`, `B0D-3`, `B101B-2` and `B101B-3`: are the IDs `B0D-1` and `B101B-1`?
(2) B12.32-1 cites "Ferraro 11.13.5, 3.x (3C3h, 46E8h)": is the section for 3C3h Ferraro 3.1.1 and
Figure 3.1 "Wake-up Registers"?
(3) Spec C cites "VBE20 4.2" for the VbeInfoBlock (VBE-25) and "VBE20 4.3" for the ModeInfoBlock (VBE-34
and the ModeInfoBlock heading), while spec E (V2E-10 to V2E-16) cites VBE20 4.3 for the VbeInfoBlock:
are the sections 4.3 (Function 00h) and 4.4 (Function 01h)?
(4) readings.md row 7 names VESA DMT 1.0 Rev. 10 as the source and calls DMT 1.13 "a check only", while
the owner permits DMT 1.13 as a clean source (standards/vesa/VESA-DMT-1.13.pdf): is DMT 1.13 a
source?
(5) readings.md row 10 calls the owner's full text of Ferraro (3rd edition) a "dirty-side copy", while
the owner considers the book a clean source (13 December 2026), kept untracked and not distributed: is
the copy clean?

**Observed:** The clean ROM cites the IDs as spelt (`B0Dh-1`, `B101Bh-1`), Ferraro 3.1.1 and Figure 3.1
for 3C3h, VBE20 4.3 for the VbeInfoBlock and 4.4 for the ModeInfoBlock, and DMT 1.13 for its timing
legend.

**Tried:** vbe20.pdf (4.2 is "Protected Mode Considerations", 4.3 Function 00h, 4.4 Function 01h);
Ferraro 3rd edition, 3.1.1, Figure 3.1 and 11.13.5; standards/vesa/VESA-DMT-1.13.pdf; bios-rules.md,
spec-c-vbe.md, spec-e-vbe2.md and readings.md as exported.

**Wanted:** for each of (1) to (5), the correct text as corrected rule text in a cleanroom export
(the rule ID, the section number, the readings row), or a yes or no.

## Q-2026-12-14-2

**Milestone:** later

**Rules:** B0B-8, BDA-11

**Question:** B0B-8 says that after a mode set 0040:0066h is 48h in mode 07h and 75h in mode 0Fh,
from VGATEST's DSTATE.COL (offset 21h of the AH=1Bh state block of each mode). Is 30h correct for
modes 07h and 0Fh, the value of the DSTATE.MON records, as for modes 00h-05h (issue #389, found in
the clean-room pass of #307)?

**Observed:** In the allowlisted VGATEST2.ZIP (SHA-256
148bba53e402632cf10da9d7ae70efdb044843a4a45adc9e961766a0a9278f17; DSTATE.COL and DSTATE.MON
960 bytes each: 15 records of 64 bytes, modes 00h-07h and 0Dh-13h) every record but two begins with
the static functionality table pointer (bytes 5Fh 30h 00h E0h) and holds the mode number at offset
04h. The two exceptions are DSTATE.COL's records for 07h and 0Fh. The 07h record is two DOS directory
entries in ASCII, `CMD     EXE` and `SHELL   EXE`; its offset 20h-21h is "SH" (53h 48h), the 48h that
B0B-8 gives. The 0Fh record (C8h 01h 83h 80h ...) has the mode byte 00h and the CRTC address 0801h at
1Eh; its 21h is the 75h that B0B-8 gives. DSTATE.MON's records for 07h and 0Fh are state blocks:
mode 07h and 0Fh, CRTC address 03B4h, 0040:0065h = 29h, 0040:0066h = 30h. The clean ROM leaves 30h
in 0040:0066h after modes 07h and 0Fh, and VALIDATE compares offset 21h with the DSTATE.MON records
for those two modes.

**Tried:** DSTATE.COL and DSTATE.MON of VGATEST2.ZIP, byte by byte; RBIL INT 10/AH=1Bh (table 00040,
the state block layout); Ferraro Table 9.15 (30h for 0Dh-12h).

**Wanted:** corrected B0B-8 text in a cleanroom export: the values for 07h and 0Fh (30h, or what the
dirty side finds), and a note that the DSTATE.COL records for 07h and 0Fh are not state blocks; or,
if 48h and 75h stand, the source they come from.

## Q-2026-12-14-3

**Milestone:** later

**Rules:** POST-18, POST-13, MEM-2, T64-MEM-6, CONV-10, MODE-137

**Question:** POST-18 says CR68 is never written, so the board's DRAM timing is what the strapping
pins PD16-PD19 latch at reset (CR68 bits 1-0 CAS/OE stretch, bit 2 RAS low time, bit 3 RAS
precharge). After POST on a Trio64 (86C764) card with its own BIOS, what must a program read in
CR68 bits 3-0, and in CR58 bit 7 (MEM-2): always the strapped value, or a value POST writes? If
POST writes them, what values does it write, and on what do they depend: the MCLK, the memory size
or type in CR36, the strapped value itself? We ask because on one of our boards those strapping
pins float.

**Observed:** On the ECS VI-941B (86C764-P, 2 MB fast page, Toshiba TC514256AJ-70), CR68 bits 3-0
read after our POST change from boot to boot. CR68 is never written: clean ROM 0.9.25, POST-18,
MODE-150. The values were Dh, 4h and 0h in the runs of Q-2026-11-26-2 (November 2026), and 0h in 7
of the 8 runs from 764p_006 to 764p_026 (ROM 0.9.7 to 0.9.25), 2h in the other (764p_017).
CR36 bit 4, CR37 bits 0, 4 and 7-5 and CR68 bits 6-4 float too. The bus, memory type and size bits
(CR36 = 8Eh, CR37 bits 1 and 3, CR68 bit 7) read the same in every run.

The data sheet of the DRAM (TC514256AJ-70) gives these minimums: tRP 50 ns, tRAS 70 ns, tRC 130 ns
and tPC 40 ns. At our MCLK of 50.11 MHz (19.96 ns), with the CR68 description's MCLK counts:

| CR68 bits 3-0 | RAS precharge | RAS low | RAS cycle | Against the data sheet |
| --- | --- | --- | --- | --- |
| 0h | 3.5 MCLKs, 69.8 ns | 4.5 MCLKs, 89.8 ns | 159.7 ns | within it |
| 2h | 3.5 MCLKs, 69.8 ns | 4.5 MCLKs, 89.8 ns | 159.7 ns | within it, less CAS/OE stretch |
| 4h | 3.5 MCLKs, 69.8 ns | 3.5 MCLKs, 69.8 ns | 139.7 ns | RAS low 0.2 ns short |
| Dh | 2.5 MCLKs, 49.9 ns | 3.5 MCLKs, 69.8 ns | 119.8 ns | tRP 0.1 ns and tRAS 0.2 ns short, tRC 10.2 ns short |

So in some boots the board runs its DRAM faster than its data sheet allows. With the timing at 0h,
Windows 98 SE at 1024x768 with 64K colours (117h, display FIFO M = 4 by MODE-137) shows streaks when
a window playing video is moved (ROM 0.9.25, 14 December 2026). The other modes tried play clean.

**Tried:** the Trio32/Trio64 data book: table 5-2 (PD[23:0] strapping), the CR68, CR58 and CR39
descriptions, and section 7.4 ("one page mode cycle requires 2 MCLKs");
T64-MEM-6 (the CR68 and CR6B conflict); the TC514256AP/AJ/AZ data sheet (AC characteristics).

**Wanted:** a rule for CR68 bits 3-0 and CR58 bit 7 after POST: keep the strapping (POST-18 stands),
or the values POST writes and what they depend on. If the rule allows POST to write CR68, it should
also say whether T64-MEM-6 is settled for CR68 bits 1-0.

## Q-2026-12-15-1

**Milestone:** later

**Rules:** POST-7, POST-13 to POST-15, POST-18, POST-47, POST-49, POST-53, POST-54, MODE-150,
VP-SYS-1, VP-MEM-3, T64-MEM-5, T64-MEM-6, V2-MEM-2

**Question:** For each of the project's test boards with its own BIOS, what must a program read
after POST in the registers that come from the power-on strapping, and which of those values did
POST write rather than leave as the pins latched them? The registers: CR36 (all bits), CR37 (all
bits), CR68 (all bits), CR58 bit 7, CR6B (T64-MEM-6), and on the Trio64V+ and Trio64V2/DX CR6F
bits 2-0 and CR81-CR84 with CR37 bit 2 (POST-53). The memory clock (SR10, SR11) too, since the
strapped DRAM timing only means something at a given MCLK. Where POST writes a value, on what does
it depend (the chip, the revision in CR2F, the strapped value itself, the memory type or size, the
MCLK)? Where a board's pins float (below), does its own BIOS read the same value after every boot,
and which? This widens Q-2026-12-14-3, which stays open for the CR68 rule itself, to every
strapped register and every board. We ask for all of the values the dirty side has, so the clean
ROM can leave each board in the state a program sees with the board's own BIOS.

The boards:
- ExpertColor DSP-3364P (86C764X, Trio64 PnP, 2 MB fast page, CR2F = 20h)
- ECS VI-940 (86C764-P, 1 MB fast page, early revision; two boards taken as one)
- ECS VI-941B (86C764-P, 2 MB fast page, late revision, Toshiba TC514256AJ-70; CR2F = 02h on
  both ECS boards)
- STB Powergraph 64 (86C765, CR2F = 41h, PCI revision 40h; 1 MB now, 2 MB before run 765_011)
- Hercules Terminator 64 (86C765, CR2F = 54h, 2 MB)
- Gainward GW503A (86C775, board ICUVGA-GW503A, 2 MB EDO 40 ns, PCI 5333:8901)
- ST775C revision C (86C775, 1 MB EDO)

**Observed:** With the clean ROM, which writes none of CR37, CR68 and CR36 bits 4-0 (POST-14,
POST-18, MODE-150), these registers read as follows after POST:
- DSP-3364P: CR36 CR37 CR68 = 8Eh 0Eh 8Dh in most boots, 9Eh 7Fh FDh, 8Eh 0Fh 8Dh or 9Eh 3Fh 8Dh in
  others. Only the VL-Bus bits (CR36 bit 4, CR37 bits 0 and 4) and the monitor ID bits (CR37 bits
  6-5, CR68 bits 6-4) change; CR68 bits 3-0 stay Dh. CR69 bits 6-5 and CR6A bit 6 follow the CR68
  monitor ID bits (E0h C0h with FDh, 80h 80h with 8Dh).
- VI-940: CR36 CR37 = CEh 0Bh, CEh 0Ah, DEh 2Bh, DEh 7Bh, DEh 3Bh or DEh FBh; CR68 = 00h in every
  boot.
- VI-941B: CR36 = 8Eh with bit 4 floating; CR37 floating; CR68 bits 3-0 = Dh, 4h, 2h or 0h,
  bits 6-4 floating, bit 7 steady (Q-2026-12-14-3 has the runs).
- STB Powergraph 64: CR36 = D2h (1 MB), 92h with 2 MB; CR6F bit 0 = 0 (LPB mode).
- Hercules Terminator 64: CR36 bits 3-2 = 00b (2 MB, 1-cycle EDO); CR6F bit 0 = 0 (LPB mode).
- GW503A and ST775C: CR36 bits 3-2 = 00b (1-cycle EDO) on both (V2-MEM-2).
Where a value is not listed, we have not recorded it with the clean ROM.

**Tried:** the Trio32/Trio64 data book, table 5-2 (PD[23:0] strapping) and the CR36, CR37, CR58,
CR68 and CR6B descriptions; the Trio64V+ data book, table 5-1 and the CR36, CR37, CR68 and CR6F
descriptions; the Trio64V2/DX data book, 3.8 and 4.1 (CR36, CR37, CR68, CR81-CR84). They give
what each pin selects, not what a board straps or what its BIOS writes over the straps.

**Wanted:** a table for each board, as black-box observations in a cleanroom export (like POST-47's
"both project Trio64V+ boards strap 00b"): register, bits, the value after POST with the board's
own BIOS, and whether that value is the strapping's or written by POST. Where POST writes, a rule
saying what the value depends on, so it holds for a board strapped another way. Where pins float,
whether the board's own BIOS reads the same value after every boot.

## Q-2026-12-15-2

**Milestone:** later

**Rules:** POST-23, POST-22, POST-20, POST-49, MODE-137, MODE-153, VP-MEM-5, VP-MEM-6, T64-MEM-7, MEM-1

**Question:** Does the memory clock a board's own BIOS loads at POST (SR10, SR11) depend on anything
the BIOS reads or measures, or is it one fixed value per board? For each project test board, does
SR10/SR11 after POST with its own BIOS change with: (1) the installed memory size (CR36 bits 7-5;
the STB Powergraph 64 has run with 2 MB and with 1 MB); (2) the memory type and DRAM timing straps
(CR36 bits 3-2, CR68 bits 3-0, CR58 bit 7), in particular on the boards whose straps float (ECS
VI-941B, ExpertColor DSP-3364P); (3) the chip and its revision (CR2E, CR2F, the PCI revision);
(4) anything POST times on the machine (the PCI clock, the CPU speed), so that the same board loads
another value in another machine; (5) a cold or a warm boot? The same for the MM81EC value the
Trio64V+ BIOSes write at POST (spec A open question 16: bit 15 set by all four, bits 16 and 18
varying): which of these inputs decides bits 15, 16 and 18?

**Observed:** With the clean ROM, which loads one memory clock per build, the two directions conflict
between boards, under stock Windows 98 SE with its S3 Trio32/64 display driver:
- ECS VI-941B (86C764-P, 2 MB fast page, Toshiba TC514256AJ-70, CR68 bits 3-0 = 0h in most boots):
  clean at MODE-137's display FIFO bound at 54.89 MHz in every mode it offers, 117h included (the
  owner, Q-2026-12-12-3). At 50.11 MHz (ROM 0.9.25,
  14 December 2026) 1024x768 in 64K colours (117h, M = 4 by MODE-137) streaks when a window playing
  video is moved; the other modes tried play clean (Q-2026-12-14-3).
- STB Powergraph 64 (86C765, PCI revision 40h, 1 MB 1-cycle EDO): thin black lines in windowed video
  at 1024x768 in 256 colours at 54.89 MHz with every display FIFO M tried, none at 50.11 MHz
  (Q-2026-12-13-2).
- ECS VI-940 (86C764-P, 1 MB fast page): streaks in windowed video in 111h and 114h at the bound at
  54.89 MHz (Q-2026-12-12-3).
So the 1 MB boards play clean at 50.11 MHz and not at 54.89 MHz, the 2 MB fast page board at 54.89 MHz
and not at 50.11 MHz: no single default serves all of them. MODE-137 makes M scale with the memory clock, so a lower clock lowers
both the bandwidth and the bound.

**Tried:** POST-20 to POST-23 (one default per build), MODE-137 (M from the MCLK, the FIFO size and
the mode, nothing else), MODE-153, VP-MEM-5 and VP-MEM-6 (MM81EC bit 15, the RAS low time override),
T64-MEM-7 (70 MHz on the DSP-3364P as a board setting), MEM-1 (60 MHz on the Trio32/64); the
Trio32/Trio64 data book, SR10, SR11, CR68 and section 7.4; the Trio64V+ data book, section 7.5 and
MM81EC.

**Wanted:** as black-box observations in a cleanroom export, for each board: SR10/SR11 (and on the
Trio64V+ MM81EC) after POST with its own BIOS, and whether the value changed with any of (1) to (5).
Where it does, a POST-23 rule saying what the memory clock (and MM81EC) depends on, so it holds for a
board strapped or fitted another way; where it does not, POST-23 with a default by chip and memory
size (and type) that the boards above play clean with.

## Q-2026-12-15-3

**Milestone:** later

**Rules:** POST-20, POST-23, MODE-137, MODE-146

**Question:** How fast can a program write and read video memory on each project test board with the
board's own BIOS, in each mode VIDSPEED tests? We ask for VIDSPEED's figures from each board, run as
below, as a baseline for the clean ROM's speed on the same boards: the clean side does not measure a
board with its own BIOS.

The benchmark: VIDSPEED 4.0 by John Bridges ("Video memory performance test, Version 4.0 - Oct 06
1992"; VIDSPEED.EXE, SHA-256 3372a4b8a849b77cb3f6326b19f74ba267ce1e2596b615334ecb895c4cdb41b8), run
as `VIDSPEED * + > <board>.SPD` from plain DOS after a cold boot, with no memory manager, no display
or mouse driver and no resident program loaded, and no key touched while it runs (its documentation
says the keyboard handler skews the figures). `*` measures normal RAM for comparison, `+` every
video mode it finds valid. Each mode gives bytes per millisecond for 8-, 16- and 32-bit writes and
reads, and the horizontal and vertical rates it measured.

The boards:
- ExpertColor DSP-3364P (86C764X, 2 MB fast page)
- ECS VI-940 (86C764-P, 1 MB fast page)
- ECS VI-941B (86C764-P, 2 MB fast page)
- STB Powergraph 64 (86C765, 1 MB 1-cycle EDO)
- Hercules Terminator 64 (86C765, 2 MB 1-cycle EDO)
- Gainward GW503A (86C775, 2 MB EDO)
- ST775C revision C (86C775, 1 MB EDO)

**Observed:** The clean ROM's figures with the same command on the project test machine (AMD K6-2,
CPUID 058Ch, plain DOS) are in the clean side's own runs; none of them can be compared with the
boards' own BIOSes. The figures depend on the memory clock (POST-23), SRA bit 7 (2-MCLK CPU writes,
POST-20), CR31 bit 2 (16-bit CPU access, MODE-146) and, in the packed and direct colour modes, the
display FIFO M (MODE-137) and the mode's timing, so a board's own BIOS may differ in any of these.

**Tried:** the Trio32/Trio64 data book, 7.4 and 7.5 (memory cycles; no CPU throughput figure); the
Trio64V+ and Trio64V2/DX data books (the same); VIDSPEED's documentation (how to read its output, no
figures for these chips).

**Wanted:** as black-box observations in a cleanroom export, for each board: VIDSPEED's whole output
as above, with the machine it ran on (CPU, its clock, the chipset and the PCI clock), the memory clock
the board's own BIOS left (SR10, SR11) and its PCI revision. Best on the project test machine (AMD
K6-2) so the clean ROM's figures compare directly; if another machine, also its normal RAM line.
