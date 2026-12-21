# Standard video BIOS: behaviour rules (CGA, EGA, VGA functions of INT 10h)

This file describes what a VGA-compatible video BIOS must do, function by function, as behaviour a
caller can observe: registers in and out, flags, the BIOS data area, video memory, the I/O port state
and the interrupt vectors. It covers the IBM-compatible part of our ROMs, INT 10h AH=00h-1Ch, the BIOS
data area and the tables a VGA BIOS publishes; no VBE and no S3 registers (those are in
[`fact-base/s3/chip-rules.md`](../s3/chip-rules.md)). Like [chip-rules.md](../s3/chip-rules.md) it is meant as part of a clean-room specification
([`fact-base/common/clean-room.md`](clean-room.md)): someone who has never seen a BIOS image or BIOS source should be able to
write a compatible BIOS from it.

## Conventions

- **Sources.** Every rule rests on a public source: Ferraro (R. Ferraro, Programmer's Guide to the
  EGA, VGA and Super VGA Cards, 3rd edition, 1994; cited by section), RBIL (Ralf Brown's Interrupt
  List, release 61, 2000; cited by entry and table number), VGADOC (Finn Thoegersen's VGADOC 4b,
  [`standards/thoegersen/`](../../standards/thoegersen/)), or IBM (the IBM VGA BIOS behaviour as VGATEST, PC Tech Journal, November
  1988, "The VGA Compatibility Test" by Ed McNierney and Kent Quirk, page 48, gives it; VGATEST is a public source per the
  owner decision of 8 November 2026, a mass-market magazine publication, its issue text in hand from
  [pcjs.org](https://www.pcjs.org/documents/magazines/pctj/); the distribution itself, the SimTel mirror VGATEST2.ZIP, is allowlisted material in hand
  (owner decision, 8 November 2026), and its shipped tables (CRTC.COL, GENERAL.COL, DSTATE.COL, DAC.COL)
  verified the citations that name them). IBM behavior claims cite a named public publication and its precise passage or table. Project test encodings are checks only and are not provenance. Where the public exhibit is unavailable or insufficient, the claim remains returned or an open question. Nothing here comes from a
  BIOS image or BIOS source. Behaviour no public source settles is listed under "Open questions" in
  each section, to be answered by running the reference ROMs in the emulator, not written as a rule.
- **IDs.** `B` + AH in hex (`B00-1`); with an AL subfunction `B` + AX (`B1012-1`); for AH=12h, whose
  subfunction is in BL, `B12.30-1`; `BDA-n` the BIOS data area; `TAB-n` the published tables (TAB-1
  to TAB-12 the font and functionality tables in the section on AH=11h-1Ch, TAB-13 on the parameter
  and save pointer tables in the section on the mode set); `MODE-n` the mode definitions. An ID is
  never reused for another rule.
- **Strength.** *must*: IBM behaviour that programs rely on; a violation is a FAIL. *should*:
  documented, but BIOSes differ; a WARN at most. *note*: a known difference between BIOSes or
  documents; never a FAIL.
- **Checked by.** The VALIDATE line, S3ROM line or emulator test ([`src/emu/tests.py`](https://github.com/reinvga/bios/blob/main/src/emu/tests.py)) that checks the
  rule, or "not checked". `make 775-ref-compare` compares every call in the CGA, EGA and MDA modes with
  the unpatched reference BIOS: it finds regressions, it does not prove IBM behaviour.
- **General rule.** Project design choice: a register not named as an output is returned as the caller gave it, except where a rule explicitly specifies otherwise. This preservation contract is not inferred solely from a public source listing no output.
- **Sources disagree** lists, per section, where Ferraro, RBIL and VGADOC differ and which the rule
  follows.

Written 31 October 2026 from the sources above. Open questions remain open until answered with a
cited public source or a leak-reviewed observation; they are not requirements. Independent-review
returns of 2 November 2026 for B00-5, B09-11, B10-1, B11-1, B12-1, B1A-1, B1C-8, TAB-9 and selected
open questions were applied 5 November 2026.

## Mode set and the state it leaves (AH=00h, AH=0Fh, BIOS data area, published tables)

What a mode set must produce: the standard modes 00h-13h, what AH=00h does to the registers, video
memory, palette, font, cursor and the BIOS data area, how AH=0Fh reports the mode, every BIOS data area
field a VGA BIOS owns, and the tables it publishes through 0040:00A8h. Terms used below:

- 0040:00xxh is the BIOS data area, 0000:00xxh an interrupt vector. **Text modes**: 00h-03h and 07h.
  **Graphics modes**: 04h-06h, 0Dh-13h. **Monochrome modes**: 07h and 0Fh; all others are colour modes.
- **Scan line choice**: 200, 350 or 400 lines, selected with AH=12h BL=30h for the next text mode set
  (B12.30-1) and kept in 0040:0089h bits 7 and 4 and 0040:0088h (BDA-15, BDA-16).
- **Parameter table entry**: the 64-byte entry of the video parameter table that a mode set uses
  (TAB-13 to TAB-15). **State block**: the buffer AH=1Bh fills (RBIL #00040); IBM's state blocks per
  mode (VGATEST) are the reference for many BIOS data area values below, because the state block copies
  them (offset 04h = 0040:0049h, 05h = 004Ah, 07h = 004Ch, 09h = 004Eh, 0Bh = 0050h, 1Bh = 0060h,
  1Dh = 0062h, 1Eh = 0063h, 20h = 0065h, 21h = 0066h, 23h = 0085h).
- A register not named in a rule's outputs is returned as the caller gave it.
- The `TAB-` rules of this section are numbered from TAB-13 on, after the font and functionality table
  rules TAB-1 to TAB-12 of the section on AH=11h-1Ch.

The VALIDATE lines named below also run in the emulator (emu t_validate_vga). 'Mode nnh' means the
VALIDATE lines "Mode nnh" of the VGA mode pass (modes 00h-07h, 0Dh-0Fh, 10h-13h at 400/480 lines and
00h-03h at 350 lines, each run twice: from a clean state and right after a VESA mode); their fail bits
are 1 registers vs IBM, 2 BIOS data/AH=0Fh/AH=1Bh, 8 refresh, 10 memory, 20 default DAC (wrong on a
second read and after the mode set again; wrong once only is warn 2 or 4). Modes 07h and 0Fh are in vgaref.inc too, from VGATEST's .MON tables (allowlisted
VGATEST2.ZIP) with Ferraro Table 11.2 as the named parameter-table source; emu t_mono also covers them. `make 775-ref-compare` compares the ROM with
the unpatched reference BIOS in modes 00h-07h and 0Dh-10h at 200, 350 and 400 lines, with and without
the clear; it finds regressions, it does not prove IBM behaviour.

### Mode definitions (00h-13h)

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-1 | A VGA BIOS supports modes 00h-07h and 0Dh-13h. 08h-0Ch are no VGA modes (08h-0Ah PCjr/Tandy, 0Bh and 0Ch reserved for the EGA BIOS); the static functionality table marks them unsupported (TAB-2) | RBIL INT 10/AH=00h (#00010); Ferraro 11.2 Table 11.2, Table 9.18; VGADOC VGABIOS.TXT (AH=00h) | must | VALIDATE 'Mode nnh' (00h-06h, 0Dh, 0Eh, 10h-13h); emu t_mono (07h, 0Fh); VALIDATE 'AH=1B static functionality table' |
| MODE-2 | Video buffer: B800h for 00h-06h, B000h for 07h, A000h for 0Dh-13h | RBIL #00010; VGADOC VGABIOS.TXT; Ferraro 11.2 | must | VALIDATE 'Mode nnh' fail 10 (memory test in the mode's window); emu t_mono (B000h in 07h) |
| MODE-3 | Text modes: 00h and 01h are 40x25, 02h, 03h and 07h 80x25 characters. Character cell and screen: at 400 lines (the VGA default) 9x16, 360x400 (40 columns) or 720x400 (80 columns); at 350 lines 8x14 in 00h-03h (320x350, 640x350) and 9x14 in 07h (720x350); at 200 lines 8x8 (320x200, 640x200), shown double-scanned on 400 lines. 07h has no 200-line form | Ferraro 11.2 Table 11.2; RBIL #00010; RBIL MEM 0040:0088h note (#M0025: "200-line CGA in 400-line double scan"); Ferraro 11.13.3 | must | VALIDATE 'Mode nnh' and 'Mode nnh 350' fail 1 (00h-03h); emu t_mono (07h at 400 and 350 lines); make 775-ref-compare (200, 350, 400 lines) |
| MODE-4 | Graphics modes: 04h and 05h 320x200 in 4 colours, 06h 640x200 in 2, 0Dh 320x200 in 16, 0Eh 640x200 in 16, 0Fh 640x350 monochrome (planes 0 and 2: black, video, blink, intensified), 10h 640x350 in 16, 11h 640x480 in 2, 12h 640x480 in 16, 13h 320x200 in 256 colours | Ferraro 11.2 Table 11.2; RBIL #00010; VGADOC VGABIOS.TXT | must | VALIDATE 'Mode nnh'; emu t_mono (0Fh pixel values 0, 1, 4, 5) |
| MODE-5 | Text grid of the graphics modes (for AH=02h, 09h, 0Eh): 40x25 in 04h, 05h, 0Dh and 13h; 80x25 in 06h, 0Eh, 0Fh and 10h; 80x30 in 11h and 12h. Cell 8 pixels wide; 8 lines high in 04h-06h, 0Dh, 0Eh, 13h, 14 in 0Fh and 10h, 16 in 11h and 12h | Ferraro 11.2 Table 11.2; Ferraro 11.9.4 Table 11.6 (columns); IBM (VGATEST state block 22h, 23h) | must | VALIDATE 'Mode nnh' fail 2 (state block columns, rows, height) |
| MODE-6 | 00h, 02h and 05h are the "black and white" forms of 01h, 03h and 04h. On a VGA they program the same registers and the same default palette as their colour forms; they differ only in the CGA mode select copy 0040:0065h (bit 2) and in the mode number | Ferraro 11.2 ("these modes are identical"); IBM (VGATEST: the same register and DAC tables for 00h/01h, 02h/03h, 04h/05h; 0065h = 2Ch/28h, 2Dh/29h, 2Ah/2Eh) | must | VALIDATE 'Mode nnh' fail 1, 2, 20 |
| MODE-7 | Display pages: 8 in 00h-03h and 07h (at every scan line count), 1 in 04h-06h, 8 in 0Dh, 4 in 0Eh, 2 in 0Fh and 10h, 1 in 11h-13h | Ferraro 11.2 Table 11.2; IBM (VGATEST state block 29h) | must | VALIDATE 'Mode nnh' fail 2 (state block 29h; 07h and 0Fh included) |
| MODE-8 | Page length (0040:004Ch, from the parameter table): 0800h in 00h/01h, 1000h in 02h/03h and 07h, 4000h in 04h-06h, 2000h in 0Dh, 4000h in 0Eh, 8000h in 0Fh and 10h, A000h in 11h and 12h, 2000h in 13h; page p starts at p times this length (AH=05h, B05-1). The same values at 200, 350 and 400 lines | IBM (VGATEST state block 07h); Ferraro Table 9.3 (07h, 0Fh); RBIL INT 1D (#01263: 0800h, 1000h, 4000h) | must | VALIDATE 'Mode nnh' fail 2 (07h and 0Fh included) |
| MODE-9 | The published VGA state example gives 2000h as mode13h's page-length field even though 320x200 one-byte pixels occupy 64000 bytes. A program must not size the visible mode13h buffer from 0040:004Ch. | Ferraro Table 9.15, mode 13h (printed p314); MODE-4 and the one-byte pixel format | note | VALIDATE 'Mode 13h' fail 2 (2000h is expected) |
| MODE-10 | Colours (AH=1Bh state block 27h): 16 in the text modes 00h-03h and in 0Dh, 0Eh, 10h, 12h; 4 in 04h, 05h; 2 in 06h, 11h; 256 in 13h; 0000h (monochrome) in 07h and 0Fh | IBM (VGATEST state block 27h); RBIL #00040 ("0000h = mono") | must (should for 07h, 0Fh) | VALIDATE 'Mode nnh' fail 2 |
| MODE-11 | Scan lines and refresh: 200-line graphics modes (04h-06h, 0Dh, 0Eh, 13h) are double-scanned to 400 lines; 0Fh, 10h and 350-line text have 350 lines; 400-line text 400; 11h and 12h 480. The vertical rate is 70 Hz for 200, 350 and 400 lines and 60 Hz for 480 lines | IBM (VGATEST register tables: CR09 bit 7, CR12); Ferraro 11.2 Table 11.2 | must | VALIDATE 'Mode nnh' fail 1 (registers), 8 (refresh within 1.5 Hz), 40 (refresh vs CRTC and clock) |
| MODE-12 | Character width: the 400-line text modes are 9 dots wide (SR01 bit 0 = 0); at 350 lines 00h-03h are 8 dots wide and 07h 9 dots; at 200 lines 8 dots. In the colour text modes at 400 lines AR10 = 0Ch (blink, line graphics: the ninth column of characters C0h-DFh repeats the eighth); at 350 and 200 lines, with 8-dot characters, AR10 = 08h (blink; line graphics acts on the ninth dot only, MODE-25) | Ferraro 11.2 Table 11.2; RBIL #00010; IBM (VGATEST SR01, AR10); T32/64 AR10 bit 2; Q-2026-11-22-1 | must | VALIDATE 'Mode nnh', 'Mode nnh 350' fail 1 |
| MODE-13 | The scan line choice (B12.30-1) affects only the text modes; every graphics mode has a fixed number of lines (MODE-11) | Ferraro 11.13.3; RBIL INT 10/AH=12h/BL=30h | must | VALIDATE 'AH=12 BL=30 350 / 400 scan lines' |
| MODE-14 | Monochrome addressing: in 07h and 0Fh the CRTC and input status 1 are at 3B4h/3BAh (MISC bit 0 = 0) and 0040:0063h = 3B4h; in every other mode at 3D4h/3DAh (MISC bit 0 = 1) and 0040:0063h = 3D4h | RBIL MEM 0040:0063h; Ferraro 9.5.3; IBM (VGATEST MISC and state block 1Eh = 3D4h) | must | emu t_mono (07h, 0Fh and back, a sequence of mono and colour modes); VALIDATE 'Mode nnh' fail 1, 2 |
| MODE-15 | A VGA sets every mode on whatever display is attached ("all modes on all displays", AH=1Bh state block 2Dh bit 0 = 1); a monochrome mode on a colour display, or a colour mode on a monochrome display, is not refused | IBM (VGATEST state block 2Dh: 21h text, 01h graphics); RBIL #00041 bit 0; RBIL MEM 0040:0089h bit 0 | should | VALIDATE 'Mode nnh' fail 2 (2Dh); emu t_mono (07h on a colour equipment word) |
| MODE-16 | 43- and 50-line text are not modes: a program sets 03h (07h) and then loads the 8x8 font with AX=1112h (at 350 or 400 lines). AH=0Fh still reports 03h (07h) | RBIL #00010 note [17]; RBIL INT 10/AH=0Fh | note | VALIDATE 'Text 80x50 (AX=1112)' |

### INT 10h AH=00h: set video mode

Programs the hardware for a mode and resets the BIOS state that belongs to it.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B00-1 | Input AL bits 6-0 = mode, AL bit 7 = 1 keeps the video memory (B00-4). No output is defined: IBM documents "Output: none" | Ferraro 11.2.1 ("Output Parameters: None"); RBIL INT 10/AH=00h | must | VALIDATE 'Mode nnh'; emu t_windows (AL=83h) |
| B00-2 | BX, CX, DX, SI, DI, BP, DS and ES come back as the caller gave them | Ferraro 11.2.1 (no output); RBIL INT 10/AH=00h; project design choice (register preservation) | should | make 775-ref-compare (registers against the reference BIOS) |
| B00-3 | AL on return differs between BIOSes: some return 30h (modes 00h-05h, 07h), 3Fh (06h) or 20h (above 07h), one returns the CRT mode byte, others AL unchanged. A program must not depend on AL | RBIL INT 10/AH=00h; VGADOC VGABIOS.TXT | note | make 775-ref-compare (AL against the reference BIOS) |
| B00-4 | AL bit 7 = 1: the mode is set as usual (registers, BIOS data, palette, font, cursor), but video memory is not erased. 0040:0049h receives the mode without bit 7, and 0040:0087h bit 7 is set; a mode set with AL bit 7 = 0 clears 0040:0087h bit 7 again | Ferraro 11.2.1 ("Erasure During Mode Change"); RBIL INT 10/AH=00h note ("IBM standard modes do not clear the screen if the high bit of AL is set"); RBIL MEM 0040:0087h bit 7 (#M0024); Ferraro Table 9.26 bit 7 | must | emu t_windows (AL=83h: text kept, 0049h = 03h, 0087h bit 7 set; then AL=03h clears and resets the bit); make 775-ref-compare (AL bit 7 in 00h-07h, 0Dh-10h) |
| B00-5 | AL bit 7 = 0: video memory is erased (Ferraro 11.2.1, legible: "If the most significant bit of AL is set to 1, the display memory is not erased after a mode change. If the most significant bit of AL is reset to 0, the display memory is erased after a mode change."). The exact fill values and extents are published in VGATEST ("The VGA Compatibility Test", PC Tech Journal, November 1988, page 48; a public source per the owner decision of 8 November 2026, the issue text in hand from [pcjs.org](https://www.pcjs.org/documents/magazines/pctj/)). The printed article describes the test suite but not the numeric values; they are test logic inside VGATEST.EXE, which is allowlisted and in hand (the SimTel distribution, 8 November 2026) — the values below are the project's encoding of the test results, checked by running the shipped EXE in the emulator on 14 November 2026 (src/emu/tests.py t_vgatest: our 1.5-07-p6, 2.04.07-p28 and 1.03-08N-p11 and the stock 2.04.07, 1.03-08N and 1.5-07, all 18 tests with -f and the shipped IBM tables on the disk; no error lines outside test 12's mode-10h font lines and the emulator model's test-13 lines; with AH=00h a no-op, test 1 fails per mode). The project fills: text modes blanks (character 20h, attribute 07h) through B800:0000h-7FFFh (B000:0000h-7FFFh in 07h); graphics modes pixel value 0 through B800:0000h-7FFFh in 04h-06h and all four planes of A000h in 0Dh-13h. The S3ROM lines check those fills; they are not themselves the source | Ferraro 11.2.1 (erased/not erased by AL bit 7); VGATEST (public per the owner decision of 8 November 2026; the printed article in hand; the shipped EXE run in the emulator 14 November 2026, t_vgatest) | must (erased), should (fill values and extents) | S3ROM 'VGA mode set clear 13h 12h 03h' (fail 1 A000h 00h in 13h, 2 all planes 00h in 12h, 4 B800:0000h-7FFFh 0720h in 03h) |
| B00-6 | Text modes keep the font in plane 2 whatever bit 7 says: the clear writes planes 0 and 1 only (B00-14 loads the font). With bit 7 = 1 the character codes and attributes stay in planes 0 and 1, so a change from a text to a graphics mode without the clear shows them, and the font, as pixels | Ferraro 11.2.1 ("the character ASCII codes, attributes, and the current character fonts are loaded into the four planes") | should | S3ROM 'Font load 8x16 and 8x8 in plane 2' (after a mode set); make 775-ref-compare (the four planes) |
| B00-7 | Registers: MISC, SR01-04, CRTC 00h-18h, AR00-13h and GR00-08h get the values of the mode's parameter table entry (TAB-13, TAB-15); for the standard modes these are the publicly documented initial values. AR14h (colour select) = 00h and the feature control register = 00h | RBIL MEM 0040:00A8h (#M0041, #M0042); Ferraro 9.2.2, Table 9.31; Ferraro Table 9.6 "Control Register Initial Values: VGA" (modes 00h-13h, legible in the owner-supplied full text, 8 November 2026); the full table, checked against the printed pages, at [`cleanroom/primary-extracts/ferraro-table-9-6-control-register-initial-values.md`](cleanroom/primary-extracts/ferraro-table-9-6-control-register-initial-values.md) — where the project's 400-line choices differ from a table entry, the project choice is labelled as such | must | VALIDATE 'Mode nnh' fail 1 (62 registers); emu t_vga_registers; make 775-ref-compare |
| B00-8 | When the call returns, the screen is on (SR01 bit5=0), the sequencer runs (SR00=03h), and the attribute controller permits normal display (PAS=1). CR11 bit7 is set in the standard-mode state; a program clears it before writing CR00-07. This rule specifies the observable final state, not an implementation-wide register-write order. | Public register definitions; Ferraro Table 9.6 (standard mode defaults); Ferraro 10.6.1 (PAS) | must | VALIDATE 'Mode nnh' fail 1; S3ROM 'VGA ATC flip-flop reset by mode set' |
| B00-9 | Before its first access to 3C0h, a BIOS establishes a known attribute flip-flop state by reading Input Status 1. A caller must likewise read 3BAh/3DAh before its next access; this rule specifies no final flip-flop state | Ferraro 10.6.1; VGADOC VGAREGS.TXT (3C0h) | should | S3ROM ATC flip-flop lines (pre-access sync only; no final-state claim) |
| B00-10 | Default palette (0040:0089h bit 3 = 0): AR00-0Fh and the overscan AR11 come from the parameter table and the DAC is loaded: in 13h the 256-colour defaults; in 04h-06h, 0Dh, 0Eh the CGA palette; in 00h-03h at 350 and 400 lines and in 10h-12h the EGA palette. The 256-colour defaults of 13h are publicly documented in full and doubly verified: Ferraro 8.3.5 Table 8.14 (extracted with verification at [`cleanroom/primary-extracts/ferraro-table-8-14-color-register-defaults.md`](cleanroom/primary-extracts/ferraro-table-8-14-color-register-defaults.md)) and VGATEST's shipped DAC.COL are byte-for-byte identical, all 256 entries (checked 8 November 2026 against the allowlisted SimTel distribution); the per-mode selection is the project's, consistent with the preload function of Ferraro 11.13.4 | Ferraro 8.3.5 Table 8.14 (the full 256-entry extract) and VGATEST DAC.COL (allowlisted distribution; identical, verified 8 November 2026); Ferraro 11.13.4 (the preload function); project choice (the per-mode selection) | must | VALIDATE 'Mode nnh' fail 20 (first 64 entries; 13h the whole table); emu t_vga_palettes |
| B00-11 | EGA palette, DAC entry i (0-3Fh), 6-bit values: red = 2Ah if bit 2 + 15h if bit 5, green = 2Ah if bit 1 + 15h if bit 4, blue = 2Ah if bit 0 + 15h if bit 3 — the public derivation: two bits per primary at 0/33/66/100 % saturation (Ferraro 8.2.11 Table 8.10), so 15h = 21/63 (33 %), 2Ah = 42/63 (66 %), 3Fh = 63. CGA palette, entry i: n = 15h if bit 4 else 0; red = 2Ah if bit 2 + n, green = 2Ah if bit 1 + n, blue = 2Ah if bit 0 + n, except that i with bits 4, 2-0 = 0, 110b (brown) has green 15h — the brown exception is publicly documented: Ferraro 8.3.5 Table 8.14's entry 6 is (42, 21, 0) decimal = 2Ah, 15h, 00h, the halved green. The EGA formula reproduces Table 8.14's entries 0-15 exactly at the default palette values 00h-05h, 14h, 07h, 38h-3Fh (verified 8 November 2026 against the full extract at [`cleanroom/primary-extracts/ferraro-table-8-14-color-register-defaults.md`](cleanroom/primary-extracts/ferraro-table-8-14-color-register-defaults.md)): attribute 6's default value 14h routes around the brown DAC entry, which is the exception the value exists for; VGATEST's shipped DAC.COL is byte-for-byte the same table, all 256 entries (the allowlisted SimTel distribution, verified 8 November 2026) | Ferraro 8.2.11 Table 8.10 and 8.3.5 Table 8.14 (the full extract, 8 November 2026); VGATEST DAC.COL (allowlisted distribution; identical to Table 8.14, verified 8 November 2026) | must (EGA), project choice (the encoding) | VALIDATE 'Mode nnh' fail 20; emu t_vga_palettes |
| B00-12 | With grey summing on (0040:0089h bit 1 = 1) the DAC is loaded with grey values (B12.33-2); with default palette loading disabled the palette registers, the overscan and the DAC are left unchanged (B12.31-2). The dynamic save area receives the mode's AR00-0Fh and AR11 (B10-7) | Ferraro 11.13.4, 11.13.6; RBIL MEM 0040:0089h (#M0027) | must | VALIDATE 'AH=12 BL=31 default palette loading', 'AH=12 BL=33 grey summing on mode set', 'Video save pointer table 0040:00A8' fail 1 |
| B00-13 | After the defaults, a user palette profile (TAB-24) whose mode list holds the mode overrides the attribute and DAC registers it names | RBIL MEM 0040:00A8h (#M0038 offset 0Ah, #M0049) | should | not checked |
| B00-14 | Text modes: the ROM font of the cell height is loaded into block 0 of plane 2 (8x8 at 200 lines, 8x14 at 350, 8x16 at 400), each glyph in a 32-byte slot; in the 9-dot modes (07h at 350 lines, every text mode at 400) the 9x14 or 9x16 alternate glyphs replace their 8-dot ones. SR03 (character map select) = 00h | Ferraro 11.2 Table 11.2 (cell sizes), 11.12.1 (32-byte slots); RBIL INT 10/AX=1130h (#00021, the alternate tables); IBM (VGATEST SR03 = 00h) | must | S3ROM 'Font load 8x16 and 8x8 in plane 2' (checked after AX=1114h); VALIDATE 'Mode nnh' fail 1 (SR03); make 775-ref-compare (plane 2) |
| B00-15 | After the ROM font, an alphanumeric character set override (TAB-18, TAB-19) and a second alphanumeric override (TAB-23) whose mode lists hold the mode are loaded | RBIL MEM 0040:00A8h (#M0037, #M0046, #M0047) | should | VALIDATE 'Video save pointer table 0040:00A8' fail 2, 4 (mode 03h at 400 lines) |
| B00-16 | Graphics modes: INT 43h (0000:010Ch) points to the ROM font of the cell height: 8x8 in 04h-06h, 0Dh, 0Eh and 13h, 8x14 in 0Fh and 10h, 8x16 in 11h and 12h; unless a graphics character set override (TAB-20) lists the mode, then to its font | RBIL INT 43 ("graphics data for characters 00h-7Fh of the current font in 8x8 dot modes, graphics data for all characters in 8x14 and 8x16 modes"); Ferraro 11.12.15; IBM (VGATEST state block 23h: 8, 14, 16) | must | VALIDATE 'AX=1130 BH=1 INT43 in mode 13'; VALIDATE 'Video save pointer table 0040:00A8' fail 8, 10h (mode 12h override) |
| B00-17 | Cursor: all eight cursor positions (0040:0050h-005Fh) = 0000h, active page 0040:0062h = 0, page start 0040:004Eh = 0000h and the CRTC start address CR0Ch/CR0Dh = 0 | Ferraro 11.2.1 ("Host Memory Affected": 44Eh, 450h, 462h); IBM (VGATEST state block 09h-1Ah, 1Dh; CR0C/CR0D = 00h) | must | VALIDATE 'Mode nnh' fail 1, 2 |
| B00-18 | Cursor shape: 0040:0060h and CR0Ah/CR0Bh get the mode's cursor start and end lines from the parameter table (0040:0061h = start, 0040:0060h = end); 0000h in the graphics modes, which show no cursor. The 400-line pair 0Dh/0Eh is **verified from the shipped VGATEST table** (CRTC.COL, modes 00h-03h, CR0A/CR0B = 0Dh/0Eh; the allowlisted SimTel distribution, 8 November 2026); the 350-line pair 0Bh/0Ch is not in the shipped tables: it is a project choice, the cursor on the same lines from the bottom of the 14-line cell as VGATEST's 0Dh/0Eh are in the 16-line cell (src/rom/vgaparm.py text350; no rule gives the IBM value: MODE-17 to MODE-28, which answered Q-2026-11-22-1, cover SR, GR, AR and CR0E/CR0F only). Ferraro Table 9.6's CRTC rows 0A/0B show 06h/07h for the text modes (its 350-line examples); the disagreement between the two public sources is recorded, and the rule follows VGATEST's table | Ferraro 11.2.1 ("460 = Cursor mode"); Ferraro Table 9.6 CRTC rows 0A/0B (legible, 8 November 2026); VGATEST CRTC.COL (allowlisted distribution, verified 8 November 2026) | must | VALIDATE 'Mode nnh', 'Mode nnh 350' fail 1, 2; emu t_vga_registers |
| B00-19 | BIOS data set by every mode set: 0040:0049h, 004Ah, 004Ch, 004Eh, 0050h-005Fh, 0060h, 0062h, 0063h, 0065h and 0066h (in modes 00h-07h only: a mode set of 0Dh-13h leaves these two as they were, B0B-8), 0084h, 0085h, 0087h bit 7, and the equipment word bits 5-4 (0040:0010h); the values are those of BDA-1 to BDA-13 | Ferraro 11.2.1 ("Host Memory Affected"); RBIL MEM 0040:0049h-0066h, 0084h, 0085h | must | VALIDATE 'Mode nnh' fail 2; emu t_mono |
| B00-20 | BIOS data a mode set keeps: the cursor emulation flag (0040:0087h bit 0), the scan line choice, palette loading, grey summing and display switching bits of 0040:0089h, 0040:008Ah and 0040:00A8h. They are choices for later mode sets (AH=12h BL=30h-35h, AX=1A01h) | RBIL INT 10/AH=12h BL=30h-35h ("at next mode set"); RBIL MEM 0040:0087h-008Ah; Ferraro 11.13.3-11.13.7 | should | VALIDATE 'AH=12 BL=31 default palette loading', 'AH=12 BL=33 grey summing on mode set' (kept across mode 03h); emu t_mono (0040:008Ah) |
| B00-21 | The mode set reads the parameter table and the overrides through the pointer at 0040:00A8h at each call, so a program can change a mode by pointing 0040:00A8h at a RAM copy of the tables | RBIL MEM 0040:00A8h (#M0037 note "copy to RAM to alter, then update 40h:A8h") | should | VALIDATE 'Video save pointer table 0040:00A8' (overrides through a RAM copy; the parameter table pointer is copied unchanged) |
| B00-22 | For the same standard-mode input and documented control flags, the fields that B00-7 and B00-17 through B00-19 specify as initialized by AH=00h take their documented mode values after a preceding standard VGA mode or mode 101h. Preserve or override video memory, palettes, fonts and control state as B00-4 and B00-10 through B00-16 and B00-20 through B00-21 specify. This requirement does not erase state that those rules explicitly retain | AGENTS.md Hard rules (standard VGA compatibility) as a project postcondition; public sources cited by B00-4, B00-7 and B00-10 through B00-21 | must (project postcondition) | VALIDATE pass 2 mode-after-mode lines |
| B00-23 | A mode number the BIOS has no mode for (AL bits 6-0 = 08h-0Ch, or 14h-7Fh where the BIOS has no extended mode of that number; AL bit 7 either value): nothing a program reads changes. The registers of the chip, the BIOS data area, video memory, the DAC and the fonts stay as before; every register comes back as given, AX included; AH=0Fh still reports the previous mode | RBIL #00010 (08h-0Ch not VGA modes); RBIL INT 10/AH=05h note (verify with AH=0Fh); black-box observation (14h-7Fh: ten vendor BIOSes for the Trio64 family, with AL bit 7 = 0 and 1); project design choice (08h-0Ch: those BIOSes do not produce a usable mode); decision B00-NONE | should | emu t_errors (AL = 14h-18h, 1Bh, 1Fh, 20h, 60h, 7Fh: the video state does not change); not checked: 08h-0Ch, AL bit 7 = 1, the registers returned |

### Sequencer, graphics and attribute controller values of the standard modes

What a program reads in SR01-04, GR00-08 and AR00-14h, and in the cursor location CR0E/CR0F, right
after AH=00h sets a standard mode (default palette loading on). B00-7 says that these registers take
the mode's values; these rules give the values. Each value is derived from the register definitions
of the T32/64 data book, chapter 14 (VGA standard register descriptions), and the mode definitions
MODE-1 to MODE-16. Ferraro Table 9.6 is cited only where it agrees: it has errors, and where it
disagrees with the data book or with itself the rules follow the data book (Sources disagree 13).
SR03 is 00h in every mode (B00-14), so with MODE-17 to MODE-19 every sequencer register SR01-04 is given. These rules are the answer for these registers; the earlier 19-mode reference table of VALIDATE, whose sequencer, attribute and graphics values had no recorded public source, does not cross and is not needed. "At 200, 350 and 400 lines" names the text forms of 00h-03h (MODE-3); 07h has a 350- and a 400-line
form; every graphics mode has one form (MODE-11). Written 23 November 2026 for later milestones (not
needed for milestones 1-6), answering Q-2026-11-22-1, Q-2026-11-22-2 and Q-2026-11-22-4.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-17 | SR01 (clocking mode): bit 0 = 0 (9-dot characters) in 07h and in 00h-03h at 400 lines, 1 (8 dots) in every other mode; bit 3 = 1 (character clock = DCLK / 2) in the 40-column text modes 00h and 01h and the 320-pixel modes 04h, 05h and 0Dh, 0 otherwise (13h gets its 320 pixels from AR10 bit 6, MODE-133); bits 2 and 4 = 0; bit 5 = 0 at the return (B00-8). So: 00h and 01h 08h at 400 lines, 09h at 350 and 200; 02h and 03h 00h at 400 lines, 01h at 350 and 200; 07h 00h; 04h, 05h and 0Dh 09h; 06h, 0Eh, 0Fh and 10h-13h 01h | T32/64 SR1; MODE-3, MODE-4, MODE-12; MODE-133 (13h) | must | not checked (VALIDATE compares MISC, FEAT and CR00-18 only) |
| MODE-18 | SR02 (write plane enable): 03h in the text modes and in 04h and 05h (character and attribute bytes, or the CGA pixel bytes, in planes 0 and 1 under odd/even addressing; the font in plane 2 is written by the font load only, B00-14); 01h in 06h (one plane); 0Fh in 0Dh-13h, so that the planar write modes reach every plane (in 0Fh only planes 0 and 2 are shown, MODE-26) | T32/64 SR2, SR4 bit 2; MODE-4; B00-14 | must | not checked |
| MODE-19 | SR04 (memory mode): bit 1 = 1 in every mode (256 KB: the data book's "Required for VGA"); bit 2 = 0 (odd/even) in the text modes and in 04h and 05h, 1 (sequential) in 06h and 0Dh-13h; bit 3 = 1 (chain 4) in 13h only; bit 0 is reserved = 0. So: 02h in the text modes, 04h and 05h; 06h in 06h and 0Dh-12h; 0Eh in 13h | T32/64 SR4; MODE-133 (13h) | must (bits 3-1), note (bit 0, Sources disagree 14) | not checked |
| MODE-20 | GR00-GR04 = 00h and GR08 = FFh in every standard mode: set/reset off, colour compare 0, no rotation or logical operation, read plane 0, every bit writable | T32/64 GR0-GR4, GR8; project design choice (the neutral state of the write and read paths) | must | not checked |
| MODE-21 | GR05 (graphics mode): write mode 0 and read mode 0 (bits 3 and 1-0 = 0) in every mode; bit 4 (odd/even) = the inverse of SR04 bit 2 (MODE-19), so 1 in the text modes and in 04h and 05h, 0 in 06h and 0Dh-13h; bit 5 (CGA 2-bit pixels) = 1 in 04h and 05h only; bit 6 (256-colour shift) = 1 in 13h only. So: 10h in the text modes, 30h in 04h and 05h, 00h in 06h and 0Dh-12h (0Dh and 10h included), 40h in 13h | T32/64 GR5 (bit 4: "The value of this bit should be the inverted value programmed in bit 2 of the Sequencer Memory Mode register"); MODE-19; Q-2026-11-22-2 | must | not checked |
| MODE-22 | GR06 (miscellaneous): bit 0 = 1 in the graphics modes; bit 1 (chain odd/even) = 1 where SR04 bit 2 = 0 (the text modes, 04h, 05h); bits 3-2 the window of MODE-2: 11b (B8000h) in 00h-06h, 10b (B0000h) in 07h, 01b (A0000h, 64 KB) in 0Dh-13h. So: 0Eh in 00h-03h, 0Ah in 07h, 0Fh in 04h and 05h, 0Dh in 06h, 05h in 0Dh-13h | T32/64 GR6; MODE-2; MODE-19 | must | VALIDATE 'Mode nnh' fail 10 (the memory test in the mode's window) |
| MODE-23 | GR07 (colour don't care, read mode 1): one bit per plane that holds a bit of the pixel's colour: 0Fh in the 16-colour modes 0Dh, 0Eh, 10h and 12h and in 13h; 05h in 0Fh (planes 0 and 2, MODE-4); 01h in 11h (two colours, 0 and 1: the colour bit is in plane 0); 00h in the text modes and in 04h-06h, where read mode 1 is not used | T32/64 GR7, GR5 bit 3; MODE-4; Q-2026-11-22-2 | should | not checked |
| MODE-24 | AR00-0Fh (palette registers): in 00h-03h at 350 and 400 lines and in 10h and 12h the EGA defaults 00h-05h, 14h, 07h, 38h-3Fh (B00-10, B00-11); in 00h-03h at 200 lines and in 0Dh and 0Eh 00h-07h, 10h-17h; in 04h and 05h 00h, 13h, 15h, 17h, 02h, 04h, 06h, 07h, 10h-17h; in 06h 00h, then 17h fifteen times; in 07h 00h, 08h seven times, 10h, 18h seven times; in 0Fh 00h, 08h, 00h, 00h, 18h, 18h, 00h, 00h, 00h, 08h, 00h, 00h, 00h, 18h, 00h, 00h; in 11h 00h, then 3Fh fifteen times; in 13h 00h-0Fh (MODE-133) | Ferraro Table 9.6 (the columns of 00h-03h at 200 lines, 04h-07h and the graphics modes); B00-10, B00-11 (the EGA palette); MODE-133 | must | not checked |
| MODE-25 | AR10 (attribute mode control): bit 0 = 1 in the graphics modes; bit 1 (monochrome attributes) = 1 in 07h and 0Fh; bit 2 (line graphics) = 1 with 9-dot characters (07h, 00h-03h at 400 lines), 0 otherwise: the bit acts on the ninth dot only (MODE-12); bit 3 (blink) = 1 in the text modes and in 0Fh, whose pixel values include blink (MODE-4); bit 6 = 1 in 13h only; bits 5 and 7 = 0. So: 0Ch in 00h-03h at 400 lines, 08h at 350 and 200 lines; 0Eh in 07h; 01h in 04h-06h, 0Dh, 0Eh and 10h-12h; 0Bh in 0Fh; 41h in 13h | T32/64 AR10; MODE-4, MODE-12; MODE-133 (13h); Q-2026-11-22-1 | must | VALIDATE 'Mode nnh' and 'Mode nnh 350' fail 1 (AR10 through the blink and line graphics checks), otherwise not checked |
| MODE-26 | AR11 (overscan) = 00h and AR14 (colour select) = 00h in every mode (B00-7, B00-10). AR12 (colour plane enable) = 0Fh except: 03h in 04h and 05h (two bits per pixel, planes 0 and 1), 01h in 06h (plane 0), 05h in 0Fh (planes 0 and 2) | T32/64 AR11, AR12, AR14; MODE-4; Ferraro Table 9.6; B00-7 | must | not checked |
| MODE-27 | AR13 (horizontal pixel panning) = 08h with 9-dot characters (07h at 350 and 400 lines, 00h-03h at 400 lines): in a 9-dot text mode the value 1000b is a shift of 0 pixels and 0000b a shift of 1. AR13 = 00h in every other mode | T32/64 AR13 (the panning table: 9 pixels/char, 1000b = 0, 0000b = 1); MODE-12; Q-2026-11-22-1, Q-2026-11-22-2 | must | not checked |
| MODE-28 | CR0E and CR0F (cursor location) = 00h after every mode set, at 200, 350 and 400 lines: the cursor is at row 0, column 0 of page 0 and the page starts at offset 0 (B00-17) | B00-17; T32/64 CR0E, CR0F; VGATEST CRTC.COL (CR0E = CR0F = 00h in 00h-03h at 400 lines, the allowlisted distribution); Q-2026-11-22-4 | must | VALIDATE 'Mode nnh' fail 1 (at 400 lines); not checked at 350 and 200 lines |

### INT 10h AH=0Fh: get current video mode

Reports the mode, the number of columns and the active page from the BIOS data area.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0F-1 | No input. Output AL = current mode (0040:0049h), AH = number of character columns (low byte of 0040:004Ah), BH = active page (0040:0062h) | RBIL INT 10/AH=0Fh; Ferraro 11.9.4 (Table 11.5); VGADOC VGABIOS.TXT | must | VALIDATE 'Mode nnh' fail 2 (AL = mode, AH = columns, BH = 0); make 775-ref-compare |
| B0F-2 | AL bit 7 is 1 when the last mode set was made with AL bit 7 = 1 (no clear), as 0040:0087h bit 7 records it | RBIL INT 10/AH=0Fh note; Ferraro 11.9.4; RBIL MEM 0040:0087h bit 7 | must | not checked (emu t_windows checks 0040:0087h bit 7, not AH=0Fh) |
| B0F-3 | Columns: 40 in 00h, 01h, 04h, 05h, 0Dh, 13h; 80 in 02h, 03h, 06h, 07h, 0Eh-12h | Ferraro Table 11.6; RBIL #00010 | must | VALIDATE 'Mode nnh' fail 2 |
| B0F-4 | In 43- and 50-line text AL is 03h (07h on monochrome): the font functions change the rows, not the mode number | RBIL INT 10/AH=0Fh note | should | not checked |
| B0F-5 | BL, CX, DX, SI, DI, BP, DS, ES come back as given | RBIL INT 10/AH=0Fh (returns AX and BH only); project design choice (register preservation) | should | make 775-ref-compare (AX=0F00h in modes 00h-07h, 0Dh-10h) |
| B0F-6 | The values come from the BIOS data area, not from the hardware: after a program has programmed the registers itself, AH=0Fh reports the last BIOS mode | Ferraro 9.3.2 (the BIOS keeps its state in host memory); Ferraro 11.9.4 (Table 11.5) | note | not checked |

### BIOS data area fields of a VGA BIOS

What each field holds, who writes it and when. A VGA BIOS keeps its state here and reads it back
(the EGA registers were write-only); a program that changes the hardware directly must keep these
fields consistent or set the mode again.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| BDA-1 | 0040:0010h (equipment word) bits 5-4, initial video mode: 00b adapter with its own BIOS, 01b 40x25 colour, 10b 80x25 colour, 11b 80x25 monochrome. A VGA mode set makes them 11b for 07h and 0Fh and 10b for every colour mode, so that programs that read the equipment word find the active display | RBIL MEM 0040:0010h (#M0006); VGADOC VGABIOS.TXT (0:410h) | should | emu t_mono (30h after 07h and 0Fh, 20h after 01h, 03h, 12h, 13h, whatever the word held before) |
| BDA-2 | 0040:0049h (byte): current mode, without the no-clear bit. After a standard mode set (AH=00h with 00h-13h) it holds 00h-13h. After a VESA or OEM mode set, by 4F02h or by AH=00h with the mode's 7-bit number, it holds that number in 14h-7Fh (spec C VBE-45, S3M-1; 40h for 101h). Written only by a mode set (AH=00h, 4F02h) | RBIL MEM 0040:0049h; Ferraro 11.2.1, Table 9.8; VGADOC VGABIOS.TXT; spec C VBE-45, S3M-1 (the VESA and OEM numbers, which this file's scope leaves to spec C) | must | VALIDATE 'Mode nnh' fail 2 (state block 04h); emu t_mono, t_windows (03h after AL=83h) |
| BDA-3 | 0040:004Ah (word): number of character columns (MODE-3, MODE-5). Written by AH=00h | RBIL MEM 0040:004Ah; Ferraro 11.2.1, 9.5.3 | must | VALIDATE 'Mode nnh' fail 2 (state block 05h) |
| BDA-4 | 0040:004Ch (word): length of one page in bytes (MODE-8). Written by AH=00h; in text modes also by the font functions that recalculate (AX=1110h-1114h) | RBIL MEM 0040:004Ch; Ferraro 11.2.1; RBIL INT 10/AX=1110h | must | VALIDATE 'Mode nnh' fail 2 (state block 07h) |
| BDA-5 | 0040:004Eh (word): offset of the active page in the video buffer, in bytes. 0 after AH=00h; AH=05h sets it to page x 0040:004Ch | RBIL MEM 0040:004Eh; Ferraro 9.5.3, 11.2.1 | must | VALIDATE 'Mode nnh' fail 2 (state block 09h); VALIDATE 'AH=05 pages (mode 03 p3, mode 0D p7)' |
| BDA-6 | 0040:0050h-005Fh (8 words): cursor position of pages 0-7, column in the low byte (0050h + 2p), row in the high byte (0051h + 2p). All 0000h after AH=00h; written by AH=02h and by the output functions that move the cursor (AH=0Eh, AH=13h AL bit 0 = 1) | RBIL MEM 0040:0050h; VGADOC VGABIOS.TXT ("col, row"); Ferraro 11.3.2 | must | VALIDATE 'Mode nnh' fail 2 (state block 0Bh-1Ah); VALIDATE 'AH=01/02/03 cursor + emulation' |
| BDA-7 | 0040:0060h (word): cursor shape as AH=01h received it in CX: 0040:0060h = end line (CL), 0040:0061h = start line (CH). Set by AH=00h (B00-18) and AH=01h (B01-2) | RBIL MEM 0040:0060h (start and end line); VGADOC VGABIOS.TXT ("hi=startline, lo=endline"); IBM (VGATEST state block 1Bh) | must | VALIDATE 'Mode nnh' fail 2 (state block 1Bh); VALIDATE 'AH=01/02/03 cursor + emulation' fail 2 |
| BDA-8 | 0040:0062h (byte): active display page. 0 after AH=00h; written by AH=05h | RBIL MEM 0040:0062h; Ferraro 9.5.5 | must | VALIDATE 'Mode nnh' fail 2 (state block 1Dh); VALIDATE 'AH=05 pages ...' |
| BDA-9 | 0040:0063h (word): CRTC index port, 3B4h in 07h and 0Fh, 3D4h otherwise (MODE-14). Written by AH=00h | RBIL MEM 0040:0063h; Ferraro 9.5.3; VGADOC VGABIOS.TXT | must | emu t_mono; VALIDATE 'Mode nnh' fail 2 (state block 1Eh) |
| BDA-10 | 0040:0065h (byte): copy of the CGA/MDA mode select register (3D8h/3B8h): bit 0 80-column text, 1 graphics, 2 black and white, 3 video enabled, 4 640-pixel graphics, 5 blink. After AH=00h: 2Ch, 28h, 2Dh, 29h, 2Ah, 2Eh, 1Eh in modes 00h-06h and 29h in 07h; a mode set of 0Dh-13h leaves it as it was (B0B-8). AX=1003h changes bit 5 (B1003-2) | RBIL MEM 0040:0065h (#M0018); IBM (VGATEST state block 20h, modes 00h-06h) | must (00h-06h), should (07h) | VALIDATE 'Mode nnh' fail 2 (state block 20h) |
| BDA-11 | 0040:0066h (byte): copy of the CGA colour select register (3D9h): bits 3-0 colour, 4 intensity, 5 palette. After AH=00h: 30h in 00h-05h and 07h, 3Fh in 06h; a mode set of 0Dh-13h leaves it as it was (B0B-8); AH=0Bh updates it (B0B-7) | RBIL MEM 0040:0066h (#M0019); IBM (VGATEST state block 21h) | must | VALIDATE 'Mode nnh' fail 2 (state block 21h) |
| BDA-12 | 0040:0084h (byte): number of character rows minus one: 24 in every standard mode except 11h and 12h (29). Written by AH=00h and by the font functions that recalculate (AX=1110h-1114h, 1121h-1124h) | RBIL MEM 0040:0084h; Ferraro 9.5.3; IBM (VGATEST state block 22h, which holds the rows: 25, 30) | must | VALIDATE 'Mode nnh' fail 2 (state block 22h); emu t_mono (24 in 07h) |
| BDA-13 | 0040:0085h (word): character height in scan lines (bytes per glyph): 16, 14 or 8 in the text modes after the scan line choice; 8, 14 or 16 in the graphics modes (MODE-5). Written by AH=00h and the font functions | RBIL MEM 0040:0085h; Ferraro 9.5.3; IBM (VGATEST state block 23h) | must | VALIDATE 'Mode nnh' fail 2 (state block 23h); emu t_mono (14 at 350 lines, 16 at 400) |
| BDA-14 | 0040:0087h (byte), video control: bit 7 last mode set without clear (B00-4); bits 6-5 video memory (n + 1) x 64 KB, 11b on a VGA; bit 4 reserved; bit 3 = 1 video system inactive; bit 2 wait for display enable; bit 1 monochrome display; bit 0 = 1 cursor emulation disabled (AH=12h BL=34h). Set up at POST; bit 7 is written by every mode set, bit 0 only by AH=12h BL=34h. Bit 1 is also written by every mode set: 1 after a set of mode 07h or 0Fh, 0 after a set of any other mode, so it follows the mode's display type and not a sensed monitor (there is no monitor sense, M-SENSE; decision MONO-BIT) | RBIL MEM 0040:0087h (#M0024); VGADOC VGABIOS.TXT; Ferraro Table 9.26; black-box observation (bit 1 after each mode set; decision MONO-BIT) | must (bits 7, 6-5, 0), should (others) | emu t_windows (bit 7); make 775-ref-compare (whole data area) |
| BDA-15 | 0040:0088h (byte), switches: bits 3-0 the EGA configuration switches (#M0026), bits 7-4 the feature connector bits read at POST. With 0040:0089h bit 4 = 0 the next text mode set gives 350 lines if bits 3-0 are 3h or 9h and 200 lines otherwise; RBIL and VGADOC say the VGA sets the low nibble to 9h after a mode set | RBIL MEM 0040:0088h (#M0025, #M0026); VGADOC VGABIOS.TXT; Ferraro Table 9.27 | should | make 775-ref-compare (whole data area) |
| BDA-16 | 0040:0089h (byte), mode set options: bits 7 and 4 the scan line choice (00b 350, 01b 400, 10b 200); bit 6 display switching enabled; bit 5 reserved; bit 3 = 1 default palette loading disabled; bit 2 monochrome display; bit 1 grey summing on; bit 0 = 1 VGA active (all modes on all displays). Written at POST and by AH=12h BL=30h, 31h, 33h, 35h | RBIL MEM 0040:0089h (#M0027); VGADOC VGABIOS.TXT | must | VALIDATE 'AH=12 BL=30 ...', 'AH=12 BL=31 ...', 'AH=12 BL=33 ...'; emu t_vga_registers (state block 2Dh, which repeats bits 0-3) |
| BDA-17 | RBIL and VGADOC add that a VGA mode set resets bit 7 and sets bit 4 of 0040:0089h; that would make a 200- or 350-line choice last one mode set only. Programs repeat AH=12h BL=30h before each mode set when they need a scan line count | RBIL MEM 0040:0089h (#M0027 notes); VGADOC VGABIOS.TXT | note | not checked |
| BDA-18 | 0040:008Ah (byte): index of the active display combination in the DCC table (TAB-22). Set at POST and by AX=1A01h (B1A01-1); AX=1A00h reads the pair through it. After POST it is the number of the entry that holds the pair 08h/00h (VGA with analog colour display, no alternate; POST always behaves as on a colour display, M-SENSE): 0Bh in the table of TAB-22. Programs read the byte directly: one game compares it with 07h and stops below that, whatever AX=1A00h returns (Q-2026-11-28-1; decision DCC-IBM) | RBIL MEM 0040:008Ah; VGADOC VGABIOS.TXT; black-box observation (0Bh after POST; the game's comparison); decision DCC-IBM | should | emu t_mono (AX=1A01h, every pair) |
| BDA-19 | 0040:00A8h (dword): far pointer to the save pointer table (TAB-16). Set at POST to the table in the ROM; a program may point it to a copy in RAM, and the BIOS then uses the copy at the next call (B00-21) | RBIL MEM 0040:00A8h (#M0037 note); VGADOC VGABIOS.TXT; Ferraro 9.2.2 | must | VALIDATE 'Video save pointer table 0040:00A8' (points it to a RAM copy and back) |
| BDA-20 | The VGA BIOS owns only 0040:0049h-0066h, 0084h-008Ah and 00A8h, and the video bits of 0040:0010h; it does not write 0040:0067h-0083h or 008Bh-00A7h (cassette/restart, keyboard, disk and timer data of the system BIOS), and it writes no byte of the inter-applications communication area 0040:00F0h-00FFh, which belongs to programs, at POST or in any INT 10h call | RBIL MEM 0040:0067h ff., MEM 0040:00F0h ("Inter-Application Communications Area"); Ferraro 9.3.2, Table 9.8 | must | make 775-ref-compare (the whole 0040:0000h-00FFh page against the reference BIOS) |

### Video parameter table and save pointer table

The tables a VGA BIOS publishes through 0040:00A8h. They start in ROM; the BIOS reads them at every
mode set, and a program alters them by copying them to RAM and changing the pointer to them.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| TAB-13 | Parameter table entry, 64 bytes: 00h columns, 01h rows minus one, 02h character height, 03h-04h page length (word), 05h-08h SR01-04, 09h MISC, 0Ah-22h CRTC 00h-18h, 23h-36h AR00-13h, 37h-3Fh GR00-08h. Bytes 00h-04h are copied to 0040:004Ah, 0084h, 0085h and 004Ch at the mode set | RBIL MEM 0040:00A8h (#M0042); VGADOC VGABIOS.TXT; Ferraro Table 9.2, Table 9.31 | must | not checked directly; VALIDATE 'Mode nnh' fail 1, 2 (the values that come from it) |
| TAB-14 | Entry order, 29 entries on a VGA (23 on an EGA): 00h-03h modes 00h-03h at 200 lines; 04h-0Eh modes 04h-0Eh (08h-0Ch unused on a VGA); 0Fh-10h modes 0Fh-10h with 64 KB; 11h-12h modes 0Fh-10h with more than 64 KB; 13h-16h modes 00h-03h at 350 lines; 17h modes 00h/01h at 400 lines; 18h modes 02h/03h at 400 lines; 19h mode 07h at 400 lines; 1Ah-1Ch modes 11h-13h | RBIL MEM 0040:00A8h (#M0041); VGADOC VGABIOS.TXT; Ferraro Table 9.30 (EGA part) | must | not checked |
| TAB-15 | Entry of a mode: 00h-03h: the mode number at 200 lines, mode + 13h at 350, 17h (00h, 01h) or 18h (02h, 03h) at 400; 07h: 07h at 350 lines, 19h at 400; 04h-06h, 0Dh, 0Eh: the mode number; 0Fh, 10h: 11h, 12h (a VGA has 256 KB); 11h-13h: 1Ah-1Ch | RBIL #M0041; VGADOC VGABIOS.TXT | must | not checked |
| TAB-16 | Save pointer table, 7 doublewords (far pointers, offset first): 00h parameter table (always valid); 04h dynamic save area or 0; 08h alphanumeric character set override or 0; 0Ch graphics character set override or 0; 10h secondary save pointer table (VGA, always valid); 14h and 18h reserved, 0 | RBIL MEM 0040:00A8h (#M0037); VGADOC VGABIOS.TXT; Ferraro 9.2.2, Table 9.29 | must | VALIDATE 'Video save pointer table 0040:00A8' (copies the 7 pointers and uses 04h, 08h, 0Ch) |
| TAB-17 | Dynamic save area, 256 bytes: 00h-0Fh the last values written to AR00-0Fh, 10h the overscan AR11, 11h-FFh reserved. Filled by mode sets and the palette functions when its pointer is not 0 (B10-5, B10-7) | RBIL #M0045; VGADOC VGABIOS.TXT | must | VALIDATE 'Video save pointer table 0040:00A8' fail 1 |
| TAB-18 | Alphanumeric character set override: 00h bytes per character, 01h block to load (0 normal), 02h-03h number of characters, 04h-05h first character code, 06h-09h far pointer to the glyphs, 0Ah displayable rows (FFh: as calculated), 0Bh onward the modes it applies to, ended by FFh | RBIL #M0046 | must | VALIDATE 'Video save pointer table 0040:00A8' fail 2 |
| TAB-19 | At a mode set of a listed text mode, the override is loaded after the ROM font as AX=1110h loads a font (block, count, first code, height; the BIOS data and the CRTC follow the height, B1110-1); a row count other than FFh sets the rows (0040:0084h = rows - 1) | RBIL #M0046; RBIL INT 10/AX=1110h | should | VALIDATE 'Video save pointer table 0040:00A8' fail 2 (glyphs in plane 2), 4 (0040:0085h = 16) |
| TAB-20 | Graphics character set override: 00h displayable rows, 01h-02h bytes per character, 03h-06h far pointer to the font, 07h onward the modes, ended by FFh. At a mode set of a listed graphics mode: INT 43h = the pointer, 0040:0085h = bytes per character, 0040:0084h = rows - 1 | RBIL #M0048; Ferraro Table 9.29 ("aux char generator") | should | VALIDATE 'Video save pointer table 0040:00A8' fail 8 (INT 43h), 10h (0040:0085h, 0040:0084h) |
| TAB-21 | Secondary save pointer table (VGA): 00h length in bytes including this word (1Ah); 02h DCC table (always valid); 06h second alphanumeric character set override or 0; 0Ah user palette profile or 0; 0Eh, 12h, 16h reserved, 0 | RBIL #M0038; VGADOC VGABIOS.TXT | must | emu t_mono (reaches the DCC table through it) |
| TAB-22 | DCC table: 00h number of entries, 01h version, 02h highest display type code in the table, 03h reserved, 04h onward one byte pair per entry (display types of #M0040). AX=1A00h/1A01h use it (B1A00-3). The table holds the IBM list in its IBM order, the 16 entries 0-15 of IBM's Figure 3-21 ([`primary-extracts/ibm-bios-dcc-table.md`](cleanroom/primary-extracts/ibm-bios-dcc-table.md)), each stored as the two bytes the figure prints: 00,00 no displays; 00,01; 00,02; 02,01; 00,04; 04,01; 00,05; 02,05; 00,06; 01,06; 05,06; 00,08 (entry 11, 0Bh: VGA with colour display, BDA-18); 01,08; 00,07; 02,07; 02,06. Header: number of entries 16 (10h), highest display type code 08h, reserved 00h, version 01h (decision DCC-IBM; Q-2026-11-28-1) | RBIL #M0039, #M0040; IBM PS/2 and PC BIOS Interface Technical Reference (April 1987), Figure 3-21, pages 3-13 and 3-14 (the entry list and its order); black-box observation (the version number 01h, which the figure names but does not give) | must (layout), should (the IBM list) | emu t_mono (every pair) |
| TAB-23 | Second alphanumeric character set override (IBM layout): 00h bytes per character, 01h block to load (normally not 0), 02h reserved, 03h-06h far pointer to the font, 07h onward the modes, ended by FFh. It adds a second 256-character set, for 512 characters in a listed text mode | RBIL #M0047 (with the note that "authorities differ" on the layout) | should | not checked |
| TAB-24 | User palette profile: 00h underlining (01h on in all text modes, 00h on in monochrome text modes only, FFh off in all text modes); 01h-03h reserved; 04h-05h number of attribute registers (0-17); 06h-07h first attribute register (0-16; 16 is the overscan); 08h-0Bh far pointer to their values; 0Ch-0Dh number of DAC registers (0-256); 0Eh-0Fh first DAC register; 10h-13h far pointer to their values, three bytes (red, green, blue) each; 14h onward the modes, ended by FFh | RBIL #M0049; RBIL #M0045 (the 17 attribute values: 16 palette registers and the overscan) | should | not checked |
| TAB-25 | Every mode list in these tables ends with FFh; a mode not in the list leaves the override unused for that mode set | RBIL #M0046-#M0049 | must | VALIDATE 'Video save pointer table 0040:00A8' (overrides listed for one mode) |
| TAB-26 | The BIOS writes none of these tables except the dynamic save area; they may be in ROM. The pointers 08h, 0Ch of the save pointer table and 06h, 0Ah of the secondary table are 0 unless a program installs an override | RBIL #M0037, #M0038 notes ("table initially in ROM, copy to RAM to alter") | should | not checked |

### Font vectors INT 1Fh and INT 43h

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| TAB-27 | INT 1Fh (0000:007Ch) and INT 43h (0000:010Ch) are data pointers, not handlers; a program must not call them | RBIL INT 43 ("this is not a callable vector"); RBIL INT 1F ("SYSTEM DATA") | must | not checked |
| TAB-28 | After POST, INT 43h points to the ROM 8x8 font (codes 00h-7Fh are what CGA graphics modes take from it) and INT 1Fh to 1024 bytes of 8x8 glyphs for codes 80h-FFh; the VGA BIOS sets both when it initialises the video vectors | Ferraro 11.1 ("initializes the video vectors"), Table 9.7; RBIL INT 1F, INT 43 | should | VALIDATE 'AX=1120-1124 graphics fonts' fail 1 (INT 1Fh after AX=1120h only) |
| TAB-29 | AH=00h sets INT 43h in the graphics modes only (B00-16); no public source says what it holds after a text mode set, or whether a mode set touches INT 1Fh | RBIL INT 43; Ferraro 11.12.10, 11.12.15 | note | not checked |
| TAB-30 | INT 42h holds the system BIOS's INT 10h handler that an EGA or VGA adapter BIOS replaced (not on the PS/2 built-in VGA); many VGA BIOSes also point INT 6Dh to their own entry. Calls with an AH the adapter does not handle go to INT 42h | RBIL INT 42 ("relocated default INT 10 video services"), INT 6D ("many VGA - video BIOS entry point"); Ferraro 11.1 (AH above 1Ch "another interrupt is invoked. This interrupt is number 42 hex"), Table 9.7 | note | emu t_errors (undefined AH values return every register unchanged) |
| TAB-31 | Entries 00h-03h (modes 00h-03h at 200 lines). Bytes 00h-04h: columns 28h (00h, 01h) or 50h (02h, 03h), rows minus one 18h, character height 08h, page length 0800h (00h, 01h) or 1000h (02h, 03h). Bytes 05h-3Fh: the registers of the 200-line form as TAB-13 lays them out: SR01-04 and AR00-13h and GR00-08h by MODE-17 to MODE-27, MISC and CR00-18h as Ferraro Table 9.6's 200-line text columns print them (MISC = 63h, CR09 = C7h: 8-line cells double-scanned to 400 lines, CR0A/CR0B = 06h/07h), except CR0E = CR0F = 00h (MODE-28). So Table 9.6's 200-line columns are what a program reads after a 200-line mode set of 00h-03h, with the errata of Sources disagree 13 applied. After AH=12h BL=30h AL=00h and AH=00h with mode 00h-03h a program reads these values back: 0040:004Ah, 004Ch, 0084h and 0085h from bytes 00h-04h (TAB-13), and MISC, SR01-04, CR00-18h, AR00-13h and GR00-08h as the entry holds them, with AR14h = 00h (B00-7) | RBIL MEM 0040:00A8h (#M0041, #M0042); MODE-3, MODE-5, MODE-8, MODE-11; MODE-17 to MODE-28; Ferraro Table 9.6 (the 200-line text columns, MISC and CRTC) with its errata (Sources disagree 13); Q-2026-11-22-4 | must | not checked |
| TAB-32 | Entries 08h-0Ch: no mode set reads them on a VGA (TAB-14, TAB-15) and no public source gives their contents. A program must not use them. Project design choice: their bytes are not specified; 64 zero bytes per entry are a valid content | TAB-14, TAB-15; RBIL #M0041 (08h-0Ch not VGA modes); project design choice; Q-2026-11-22-4 | note | not checked |
| TAB-33 | Entries 0Fh and 10h (modes 0Fh and 10h with 64 KB): a VGA has 256 KB, so TAB-15 never selects them; a program must not use them. Project design choice: their bytes are not specified; 64 zero bytes per entry are a valid content | TAB-14, TAB-15; RBIL #M0041; project design choice; Q-2026-11-22-4 | note | not checked |

### Open questions

Open questions about externally observable behaviour. These are not requirements. Any answer proposed
for the clean specification must state its source and pass leak review.

1. **[Answered by B00-23: ignored, nothing changed; decision B00-NONE]** AH=00h with an unsupported mode
   number (08h-0Ch, 14h-7Fh, and with AL bit 7 set, 88h-8Ch, 94h-FFh): is it ignored with every register
   and the whole video state unchanged, or is it mapped to another mode? Does it set 0040:0087h bit 7 or
   0040:0049h before it gives up?
2. AH=00h: what does AL hold on return for each mode (unchanged, 20h/30h/3Fh, or something else)? Are
   bits 31-16 of the 32-bit registers kept?
3. Mode 07h or 0Fh set while the equipment word (0040:0010h bits 5-4) says colour, and a colour mode
   while it says monochrome: is the requested mode set as asked (the CRTC moved to 3B4h/3D4h), or is it
   replaced by mode 00h or 07h? Is the equipment word changed in either case? Partially answered on the V1-940 (15 November 2026, #200 H4 run): setting 07h on a colour display sets the mode as asked, moves the CRTC to 3B4h, changes the equipment word bits 5-4 to 11b (27h -> 37h) and sets 0040:0087h bit 1 = 1, while 0040:0089h bit 2 stays 0 (set by the POST sense, not by the mode set). The 0Fh and colour-while-monochrome cases stay open.
4. Which DAC does a mode set load in 07h and 0Fh (a monochrome palette, or the EGA palette), in the
   200-line text modes (CGA or EGA palette), and what do entries 40h-FFh hold after a mode set of a mode
   other than 13h (left as they were, or written)? Partially answered on the V1-940 (15 November 2026, #200 H4): a 07h mode set loads the monochrome grey ramp in DAC entries 0-63 and leaves entries 64-255 at 00 00 00. The 0Fh and 200-line cases stay open.
5. Does every mode set with default palette loading on also set the PEL mask (3C6h) to FFh, and does it
   do so with palette loading disabled?
6. Does the clear erase all of video memory (every plane of A000h-BFFFh, 256 KB) or only the mode's
   window? In 04h-06h, is B800:0000h-7FFFh written as 0000h, and does the clear of a text mode write
   0720h in every page of B800:0000h-7FFFh?
7. Which documented scan-line selection bits and switch fields are retained or changed after a mode
   set, and for how long does an AH=12h BL=30h choice persist? Identify differences by mode and by the
   public sources BDA-15 through BDA-17.
8. 0040:0087h after a mode set: are bits 3 (inactive), 2 (wait for display enable) and 1 (monochrome
   display) cleared or set according to the mode, or left as POST set them? Is 0040:0089h bit 2
   changed by the mode set of 07h or 0Fh? One data point on the V1-940 (15 November 2026, #200 H4 run): after a 07h set, 0040:0087h = 62h (bit 1 = 1, set per the mode) and 0040:0089h bit 2 stays 0.
9. Mode 07h with 200 lines selected (AH=12h BL=30h AL=00h): 350 or 400 lines, and which font?
10. 0040:0060h and CR0Ah/CR0Bh after a mode set of a 200-line text mode: 0607h (the 8x8 cell), or the
    400-line value 0D0Eh? And after 07h at 350 and 400 lines? Is cursor emulation applied to the
    mode's own cursor value?
11. **[Answered 15 December 2026: left from the previous mode, B0B-8, BDA-10, BDA-11]** 0040:0065h and
    0040:0066h after a mode set of 0Dh-13h: written (1Eh and 3Fh, as IBM's state blocks
    show) or left from the previous mode? The IBM values could be what mode 06h left before.
12. INT 43h after a mode set of a text mode: unchanged, or set to a ROM font? Does any mode set
    change INT 1Fh?
13. Alphanumeric override: is it applied when its height does not match the scan line choice (a
    14-line font in a 400-line mode)? Is its row byte stored in 0040:0084h as rows or rows - 1? Is the
    font loaded with recalculation (CRTC changed) as AX=1110h, or without as AX=1100h?
14. Graphics override: is its row byte stored as rows - 1, and does it apply in modes 04h-06h, where
    the glyphs of codes 80h-FFh come from INT 1Fh?
15. Second alphanumeric override: is it loaded only when its height equals 0040:0085h, and which bits of
    SR03 select its block (attribute bit 3 = 1)?
16. User palette profile: is the underline byte applied when default palette loading is disabled, and
    what value goes into CR14h (character height - 1 for "on", 1Fh for "off")? Is the attribute index
    16 written to AR11h (overscan), skipping AR10h? Is the profile applied in a mode without underline
    (graphics modes)?
17. Does the mode set keep AL bit 7 of 0040:0087h when it is called through AH=11h (the font functions
    that "cause a mode set")? 
18. Does the published video parameter table follow the public entry order and field layout in
    TAB-13 through TAB-15, including unused entries?
19. Which public save-pointer and secondary-table fields are valid after POST, and which optional
    interfaces are absent?
20. Does a mode set with interrupts disabled by the caller leave IF as found? Does it enable interrupts
    during the clear?
21. AH=0Fh: is BL returned unchanged, and is AH the low byte of 0040:004Ah even when the word is above
    255?
22. **[Cannot be answered]** (Q-2026-11-22-3) Which INT 10h calls, sequencer and graphics controller
    writes and video memory writes does a system BIOS make during its own POST to draw its logo, on the
    EPoX MVP3GM-2 with its Award 4.51PG BIOS of 02/02/2000, and what must each return for the logo to
    show? This needs the calls observed during a system BIOS's POST on that physical board. The dirty
    side has no equipment to observe them there, and no public source gives them, so no call contract
    can be given; the question stays open, outside milestones 1-6. What does hold: a system BIOS that
    loads its logo glyphs with AH=11h gets the behaviour of the AH=11h rules (B1100-1 to B1110-9).

### Sources disagree

1. Cursor positions 0040:0050h: Ferraro 9.5.4 puts the row in the even byte and the column in the odd
   one; RBIL and VGADOC give the column in the low (even) byte, as AH=02h's DL/DH order does. The rules
   follow RBIL (BDA-6).
2. Cursor shape 0040:0060h: Ferraro 9.5.4 says the low byte holds the start line; VGADOC says
   "hi=startline, lo=endline", RBIL calls the word big-endian, and IBM's state block 1Bh (0D0Eh with
   CR0Ah = 0Dh start, CR0Bh = 0Eh end) has the end line in the low byte. The rules follow VGADOC and
   IBM (BDA-7).
3. Cursor emulation bit 0040:0087h bit 0: Ferraro Table 9.26 gives 1 = emulate; RBIL and VGADOC give
   1 = emulation disabled, as AH=12h BL=34h uses it. The rules follow RBIL (BDA-14).
4. Pages of 02h/03h: VGADOC gives 4 pages (the CGA value); Ferraro Table 11.2, RBIL #00010 (EGA, VGA)
   and IBM's state block give 8. The rules follow IBM (MODE-7).
5. Pages of 0Fh/10h: Ferraro Table 11.7 (OCR) reads "F-10: 0-7"; his Table 11.2, RBIL and VGADOC give
   2 pages. The rules follow Table 11.2 (MODE-7).
6. Page lengths: Ferraro Table 9.3 prints 16,386 for 4000h and 8,196 for 2000h (misprints of 16,384 and
   8,192). The rules use the hex values of IBM's state blocks (MODE-8).
7. Ferraro Table 11.2 gives mode 03h at 200 lines as 720 by 200 pixels; with an 8x8 cell and 80
   columns it is 640x200, as RBIL has it (MODE-3).
8. Ferraro Table 11.6 lists mode 5 among both the 40- and the 80-column modes; RBIL #00010 and IBM's
   state block give 40 columns (B0F-3).
9. The 0040:00A8h pointer: Ferraro 9.2.2 and RBIL describe a pointer to the save pointer table; Ferraro
   Table 9.29 lists the pointers themselves at 0000:04A8h-04B7h, and calls the fourth a "text" auxiliary
   character generator. The rules follow RBIL and Ferraro 9.2.2 (BDA-19, TAB-16, TAB-20).
10. AH=1Bh offset 22h: RBIL #00040 calls it "number of rows - 1"; IBM's state blocks hold 25 and 30, the
    rows, while 0040:0084h holds 24 and 29. BDA-12 uses IBM's values.
11. 0040:0089h after a mode set: RBIL and VGADOC say bit 7 is reset and bit 4 set (BDA-17), which would
    undo a 200- or 350-line choice after one mode set, while Ferraro 11.13.3 and RBIL INT 10/AH=12h
    BL=30h describe the choice as taking effect "at the next mode set" without saying how long it
    lasts. BDA-17 is a note; open question 7 settles it on our ROMs.
12. Return value of AH=00h: Ferraro gives no output; RBIL and VGADOC list AL values of some BIOSes. The
    rule is a note (B00-3).
13. Errata of Ferraro Table 9.6 ("Control Register Initial Values: VGA"), checked against the T32/64
    data book and against the table's own columns. The cell, what the table prints, the value of the
    rules and why:
    - GR05 in 0Dh and 10h: printed 10h (odd/even); the rules give 00h. The same columns give SR04 =
      06h (sequential addressing), and the data book requires GR5 bit 4 to be the inverse of SR4 bit
      2; the table's own 0Eh and 12h columns, with the same memory layout, print 00h (MODE-21).
    - GR07 in 0Dh and 10h: printed 00h; the rules give 0Fh. Both are 16-colour planar modes, like 0Eh
      and 12h, for which the table prints 0Fh; GR07 selects the planes read mode 1 compares
      (MODE-23).
    - GR07 in 11h: printed 05h (planes 0 and 2, the layout of 0Fh); the rules give 01h. 11h has two
      colours, 0 and 1, whose bit is in plane 0 (MODE-23).
    - AR13 in 07h: printed 00h; the rules give 08h. 07h has 9-dot characters, and in a 9-dot mode the
      data book's panning table makes 0000b a shift of one pixel and 1000b no shift (MODE-27).
    - Cursor location CR0E/CR0F: the rules give 00h after every mode set (MODE-28), whatever a column
      of the table prints there.
    - Missing columns: the table prints 00h-03h at 200 lines only. The 350- and 400-line forms follow
      from MODE-12, MODE-17, MODE-25 and MODE-27, and their palette from B00-10.
    Only these cells were checked; the cells the rules take from the table are cited where they use
    it (MODE-24, MODE-26, TAB-31). Recorded 23 November 2026 for Q-2026-11-22-1, Q-2026-11-22-2 and
    Q-2026-11-22-4.
14. SR04 bit 0: VGADOC VGAREGS.TXT gives it the EGA meaning ("Set if in an alphanumeric mode, clear in
    graphics modes"); the T32/64 data book gives "Reserved = 0". The rules follow the data book
    (MODE-19). A program must not depend on the bit.

## Cursor, pages and character output (AH=01h-0Eh, 13h)

The text cursor, the display pages, scrolling, character and pixel output and the string functions.
Terms used below:

- **Text modes**: 00h-03h (B800h) and 07h (B000h). **CGA graphics modes**: 04h/05h (4 colours, 2 bits a
  pixel) and 06h (2 colours, 1 bit a pixel), packed at B800h with the even scan lines from B800:0000h and
  the odd ones from B800:2000h, 80 bytes a line, pixel 0 in the high bits of a byte (Ferraro 7.4.3,
  7.4.4, 7.4.6). **Planar modes**: 0Dh, 0Eh, 0Fh, 10h, 11h, 12h at A000h. **256-colour mode**: 13h at
  A000h, one byte a pixel, 320 bytes a line.
- **Cursor of page p**: the word at 0040:0050h + 2*p, column in the low byte, row in the high byte
  (Ferraro 11.3.2, RBIL MEM 0040:0050h). **Active page**: 0040:0062h. **Page start**: 0040:004Eh.
  **Page length**: 0040:004Ch. **Columns**: 0040:004Ah. **Last row**: 0040:0084h (rows minus one).
  **Character height**: 0040:0085h. **CRTC**: the port in 0040:0063h (3D4h, or 3B4h in modes 07h and 0Fh).
- **Cell** in a graphics mode: one character position, 8 pixels wide and 0040:0085h scan lines high
  (Ferraro 6.7.12 table 6.17: 8 in 04h-06h, 0Dh, 0Eh, 13h; 14 in 0Fh, 10h; 16 in 11h, 12h).
- **Graphics font**: in modes 04h-06h the 8x8 patterns of codes 00h-7Fh are at the INT 43h vector
  (0000:010Ch) and those of 80h-FFh at the INT 1Fh vector (0000:007Ch), at (code - 80h) * 8; in the other
  graphics modes INT 43h points to all 256 patterns, 0040:0085h bytes each (Ferraro 6.7.6, 6.7.12, 7.1.5,
  7.1.6; RBIL INT 1F "SYSTEM DATA", INT 43 "VIDEO DATA").

### AH=01h: set cursor shape

Sets the first and last scan line of the text cursor, scaled to the character height when cursor
emulation is on.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B01-1 | Input CH = start line (bits 4-0) and cursor options (bits 6-5), CL = end line (bits 4-0). Nothing is returned | Ferraro 11.3.1; RBIL INT 10/AH=01h (#00013); VGADOC VGABIOS.TXT | must | VALIDATE 'AH=01/02/03 cursor + emulation' |
| B01-2 | CX is stored as given in 0040:0060h (CL, end line, at 0060h; CH, start line, at 0061h), before any scaling: AH=03h returns the caller's value, not the one written to the CRTC. There is one shape for all pages | Ferraro 11.3.1 (host memory 460h/461h), 9.3 table; RBIL INT 10/AH=01h note ("returns unmapped cursor shape"); RBIL MEM 0040:0060h | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 2 (0607h back after emulation) |
| B01-3 | The shape goes to CR0Ah (cursor start: bits 4-0, bit 5 = cursor off) and CR0Bh (cursor end: bits 4-0). With cursor emulation off (0040:0087h bit 0 = 1, set by AX=1201h BL=34h) the values go there unchanged: CX = 0607h gives CR0Ah = 06h, CR0Bh = 07h | Ferraro 11.3.1 ("Registers Affected: Cursor Start, Cursor End"), 11.13.7; RBIL MEM 0040:0087h bit 0; RBIL INT 10/AH=12h BL=34h | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 8 |
| B01-4 | With cursor emulation on (0040:0087h bit 0 = 0) in a text mode, CX is taken as a shape in an 8-line CGA cell and scaled to the character height (0040:0085h) before it goes to CR0Ah/CR0Bh. The scaling behaviour is publicly documented by both Ferraro 11.13.7 (see B01-5) and VGATEST's article (quoted: "If an application sets an underline cursor on the CGA by setting the cursor to start on line 6 and end on line 7 ... For a 14-line font, the BIOS translates a start-at-line-6 request for the cursor into a start-at-line-12 request"), and by RBIL ("remap cursor start/end according to the current character height in text modes"); the exact result for CX = 0607h in mode 03h at 400 lines — the 0Dh/0Eh pair — is the project's encoding of VGATEST's results (the printed article carries the mechanism, not the numeric result; the milestone contract's EDIT row still promises no exact pair, MC-2b) | Ferraro 11.13.7 (legible, 8 November 2026; the mechanism); VGATEST, PC Tech Journal, November 1988, p. 48 (public; the translation rule quoted); RBIL INT 10/AH=12h BL=34h | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 1; 775-ref-compare (AX=0100h CX=0607h in modes 00h-07h, 0Dh-10h) |
| B01-5 | Cursor emulation scaling, from Ferraro 11.13.7 (legible copy supplied by the owner, 8 November 2026, replacing the garbled scan; quoted): "The cursor shape is initialized to be a horizontal line two scan lines wide at the bottom of the character box. If the emulation mode is active, the cursor will be drawn according to the current character height." Cursor types (Table 11.23 "Cursor Type During Cursor Emulation"): no cursor (CH bit 5 = 1) — no adjustment; overbar ("Start End <= 3") — no adjustment; underline ("Start+2 >= End") — adjustable; full block — adjustable; half block — adjustable. Adjustments (Table 11.24 "Start and End Cursor Adjustments"): full block — "Modify End to the last line in the character box"; half block — "Modify Start to be equal to the scan line half way in the character height. Modify End to the bottom scan line of the box"; height > 16 — "An underline cursor is positioned on the last line in the character box." Adjustments continue "until neither the Start Cursor nor End Cursor occur out of bounds." The owner-supplied text's Table 11.23 parameter cells for the underline and full-block rows were partly garbled ("Start <= 2 or End <", "Start > 2 Half"); the readable PDF of the book at the Internet Archive (readings.md row 10) carries the tables ungarbled, so a reader of the cited public copy can inspect the exact boundary inequalities — no reconstruction from implementation or test expectations is used The adjustments apply with every character height, the 8-line cell of the 200-line modes included, where no scaling is needed: a shape is adjusted all the same (with an 8-line cell CX = 0004h gives 00h/07h, 0306h gives 04h/07h, 0506h gives 06h/07h, while 0607h stays 06h/07h; decision CUR-8) | Ferraro 11.13.7 (AH=12h BL=34h Cursor Emulation), Tables 11.23 and 11.24 (owner-supplied text plus the readable Internet Archive PDF, readings.md row 10); RBIL AH=12h/BL=34h; black-box observation (the 8-line examples); decision CUR-8 | should | only CX = 0607h (VALIDATE); 775-ref-compare for 0607h |
| B01-6 | On a VGA a start line greater than the end line shows no cursor (on an EGA the cursor wraps into two parts); with cursor emulation off the BIOS writes such a value without correcting it (with emulation on: B01-10) | Ferraro 11.3.1, 6.6.3 | note | not checked |
| B01-7 | CH bits 6-5 = 01b (for example CX = 2000h) hides the cursor: CR0Ah = 1Eh and CR0Bh = 00h, a start line above the end line (B01-6), whatever CH bits 4-0 and CL hold. This holds with cursor emulation on and off and in every text mode; the value is not scaled (B01-5: a cursor that is off gets no adjustment). 0040:0060h keeps CX as given (B01-2). With CH bits 6-5 = 10b or 11b, CR0Ah = CH and CR0Bh = CL as given, without the scaling of B01-4, with emulation on as well (11b so sets CR0Ah bit 5, which hides the cursor) | IBM (VGATEST test 16 "Hardware: CRTC Registers": with emulation on, AX=1200h BL=34h, in mode 03h, AH=01h CX = 2000h, it expects CR0Ah/CR0Bh = 1Eh/00h; the allowlisted distribution, the shipped EXE run in the emulator); RBIL (#00013), Ferraro 11.3.1 (CH bits 6-5 the cursor on/off field); black-box observation (emulation off, the other text modes, CH bits 4-0 and CL not used, CH bits 6-5 = 10b and 11b); Q-2026-11-23-4 | must (1Eh/00h for CX = 2000h with emulation on in 03h), should (the rest) | VGATEST test 16 in the emulator (emu t_vgatest) |
| B01-8 | In graphics modes no cursor is shown; the shape is still stored in 0040:0060h | Ferraro 11.3.1 | should | not checked |
| B01-9 | Cursor emulation on, a text mode with an 8-line or a 16-line character cell (0040:0085h = 8: the 200-line modes; 16: the 400-line modes 03h and 07h), CH bits 6-5 = 00b: with CH bits 4-0 not above CL and CL = the last line of the cell (07h or 0Fh), CH and CL go to CR0Ah/CR0Bh unchanged, as a shape already given for this cell (CX = 0E0Fh gives 0Eh/0Fh and 0F0Fh gives 0Fh/0Fh with 16 lines; 0307h gives 03h/07h with 8 lines). The scaling and adjustments of B01-4 and B01-5 apply to the other values (CX = 0607h gives 0Dh/0Eh with 16 lines). With a 14-line cell a CL of 0Dh is not always kept (open question 1) | black-box observation (the 8-line and 16-line cells, CL = the last line); decision CUR-0F | should | not checked |
| B01-10 | Cursor emulation on, a text mode with any character cell (8, 14 or 16 lines), CH bits 6-5 = 00b: with CH bits 4-0 above CL and CL not 0, CR0Ah = CL and CR0Bh = the last line of the cell (07h, 0Dh or 0Fh): CX = 0201h gives 01h/0Fh with 16 lines, 01h/0Dh with 14 and 01h/07h with 8; with 16 lines 0706h gives 06h/0Fh, 0F08h 08h/0Fh, 1F10h 10h/0Fh. With CL = 0 the values go unchanged (B01-6). 0040:0060h keeps CX as given (B01-2) | black-box observation (start above end, the three cell heights); decision CUR-WRAP | should | not checked |

### AH=02h: set cursor position

Sets the cursor of one page; the hardware cursor follows when that page is displayed.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B02-1 | Input BH = page, DH = row, DL = column. DL goes to 0040:0050h + 2*BH, DH to 0040:0051h + 2*BH. Nothing is returned | Ferraro 11.3.2; RBIL INT 10/AH=02h; RBIL MEM 0040:0050h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 4; 775-ref-compare |
| B02-2 | When BH is the active page (0040:0062h) in a text mode, the cursor location CR0Eh (high byte) / CR0Fh (low byte) becomes 0040:004Eh / 2 + DH * 0040:004Ah + DL (the page start in characters plus the position in the page), at the CRTC of 0040:0063h | Ferraro 11.3.2 ("Registers Affected: Cursor Location High, Cursor Location Low"), 11.3.3 | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 4 (mode 03h: 5*80+16); emu t_mono (mode 07h, CRTC at 3B4h) |
| B02-3 | For a page other than the active one only the BIOS data area changes; the hardware cursor stays where it is (the cursor of a page that is not displayed is not visible) | Ferraro 11.3.2 | must | not checked |
| B02-4 | Eight positions are kept, one per page 0-7, whatever the mode; RBIL names the pages 0-7 in modes 00h/01h, 0-3 in 02h/03h (CGA) and 0 in graphics modes | Ferraro 11.3.2 ("eight sections"); RBIL INT 10/AH=02h | should | not checked |
| B02-5 | In graphics modes the position is kept although no cursor is shown: AH=08h, 09h, 0Ah, 0Eh and 13h use it | Ferraro 11.3.1, 11.3.2 | must | VALIDATE 'AH=09/08 graphics char mode 04/0D/12/13' |

### AH=03h: read cursor position and shape

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B03-1 | Input BH = page. Output DH = row, DL = column from 0040:0050h + 2*BH; CH = start line, CL = end line from 0040:0060h (the value given to AH=01h, B01-2) | RBIL INT 10/AH=03h; VGADOC VGABIOS.TXT; Ferraro 11.3.3 | must | VALIDATE 'AH=01/02/03 cursor + emulation' fail 2, 4 |
| B03-2 | The position comes from the BIOS data area, not from CR0Eh/CR0Fh, so the cursor of a page that is not displayed comes back as set | Ferraro 11.3.3 | must | not checked |
| B03-3 | Some BIOSes change AX during AH=03h, including returning AX=0000h. A caller must not depend on AX; the documented outputs are those of B03-1. | RBIL INT 10/AH=03h; VGADOC VGABIOS.TXT | note | not checked |
| B03-4 | Many BIOSes return the colour default 0607h while a monochrome display is attached (RBIL: a bug); the rule is B03-1, the stored value | RBIL INT 10/AH=03h note | note | not checked |

### AH=04h: read light pen position

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B04-1 | The cited standard light-pen interface excludes VGA. Project design choice for AH=04h on this VGA implementation: return AH=00h (no light-pen trigger); preserve other registers under the general project rule. | RBIL INT 10/AH=04h (except VGA); Ferraro 11.4.1; project design choice | must | VALIDATE 'AH=04 light pen not present' |
| B04-2 | With AH = 00h, BX, CX and DX carry no data. On an EGA with AH = 01h: DH, DL = character row, column; CH = pixel row (modes 04h-06h) or CX = pixel row (modes with more than 200 lines); BX = pixel column | RBIL INT 10/AH=04h; Ferraro 11.4.1 | note | not checked |

### AH=05h: select active display page

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B05-1 | Input AL = page. The BIOS sets 0040:0062h = AL and 0040:004Eh = AL * 0040:004Ch, and the CRTC start address CR0Ch (high) / CR0Dh (low) to 0040:004Eh in byte mode (CR17h bit 6 = 1, the planar modes) or 0040:004Eh / 2 in word mode (CR17h bit 6 = 0, the text modes). Nothing is returned | Ferraro 11.5.1; RBIL INT 10/AH=05h; RBIL MEM 0040:004Eh, 0040:0062h | must | VALIDATE 'AH=05 pages (mode 03 p3, mode 0D p7)' fail 1, 2; 775-ref-compare |
| B05-2 | Page starts are multiples of the page length: mode 03h page 3 at 3000h (length 1000h), mode 0Dh page 7 at E000h (length 2000h) | IBM (VGATEST); Ferraro 7.3.2 tables 7.7 and 7.9 | must | VALIDATE 'AH=05 pages (mode 03 p3, mode 0D p7)' fail 2 |
| B05-3 | The hardware cursor moves to the saved position of the new page (0040:0050h + 2*AL), computed as in B02-2 | Ferraro 11.3.3 ("the Cursor Location Registers store the location of the cursor associated with the current display page") | must | 775-ref-compare (AX=0501h, 0500h: CR00-18h) |
| B05-4 | Video memory is not changed: the new page shows what was written to it before | Ferraro 11.5.1 | must | 775-ref-compare (video memory after AX=0501h) |
| B05-5 | Pages per mode: 8 in 00h/01h, 8 in 02h/03h and 07h on EGA/VGA (4 on a CGA), 8 in 0Dh, 4 in 0Eh, 2 in 0Fh and 10h, 1 in 04h-06h and 11h-13h | Ferraro tables 7.7, 7.8, 7.9; RBIL (#00010) | should | VALIDATE 'AH=05 pages' (mode 03h page 3, mode 0Dh page 7) |
| B05-6 | A page number the mode does not have: what the BIOS does is not defined; RBIL tells programs to read the page back with AH=0Fh | RBIL INT 10/AH=05h note | note | not checked |

### AH=06h and AH=07h: scroll a window up or down

AH=06h scrolls up, AH=07h down, on the active page; AL=0 clears the window.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B06-1 | Input AL = number of lines, BH = fill attribute (text) or colour (graphics), CH, CL = row, column of the upper-left corner, DH, DL = row, column of the lower-right corner, both inclusive, in character cells. AH=06h moves the contents of the window up by AL rows and blanks the AL rows at its bottom; AH=07h moves them down and blanks the AL rows at its top. Nothing is returned | Ferraro 11.6.1, 11.6.2; RBIL INT 10/AH=06h, 07h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=06/07 scroll full and window'; S3ROM 'Text scroll AH=06h/07h cells'; 775-ref-compare (AL = 0, 1, 2, 5, random windows) |
| B06-2 | AL = 0 blanks the whole window | Ferraro 11.6.1, 11.6.2; RBIL INT 10/AH=06h, 07h | must | S3ROM 'Text scroll AH=06h/07h cells', 'Planar scroll 12h/0Dh AH=06h/07h' (fail 10h, 20h), 'Mode 13h scroll AH=06h/07h/0Eh' (fail 8); VALIDATE 'AH=06/07 CGA graphics scroll 04h/06h' (fail 8) |
| B06-3 | Text modes: a blank cell is the character 20h with attribute BH, at B800h (B000h in mode 07h) | Ferraro 11.6.1 ("blank lines with a new attribute"); RBIL INT 10/AH=06h | must | VALIDATE 'AH=06/07 scroll full and window'; emu t_mono (mode 07h, every cell) |
| B06-4 | Only the window changes: every cell (text) or byte of every plane (graphics) outside it keeps its value | Ferraro 11.6.1 ("without disturbing the rest of the screen") | must | S3ROM 'Text scroll AH=06h/07h cells', 'Planar scroll 12h/0Dh AH=06h/07h', 'Mode 13h scroll AH=06h/07h/0Eh' (every cell, byte or pixel); emu t_mono |
| B06-5 | The page scrolled is the active page (from 0040:004Eh); there is no page input | RBIL INT 10/AH=06h, 07h note; VGADOC VGABIOS.TXT | must | not checked on pages other than 0 |
| B06-6 | Graphics modes: the window is in cells (8 pixels wide, 0040:0085h scan lines high); every scan line and every plane of a cell moves with it. In mode 13h a cell is 8 bytes by 8 lines; in modes 04h/05h 2 bytes by 8 lines, in 06h 1 byte by 8 lines, 4 lines in each interleaved half of B800h | Ferraro 11.6.1, 6.7.12 table 6.17, 7.4.3 | must | VALIDATE 'AH=06/07 CGA graphics scroll 04h/06h'; S3ROM 'Planar scroll 12h/0Dh AH=06h/07h', 'Mode 13h scroll AH=06h/07h/0Eh'; emu t_mono (mode 0Fh); 775-ref-compare |
| B06-7 | Graphics fill: BH is the colour of the blank pixels. Planar modes: each byte of the blank area is FFh in the planes whose bit in BH is 1 and 00h in the others; mode 13h: each byte is BH | Ferraro 11.6.1 (BH fills the new lines); RBIL INT 10/AH=06h | must | S3ROM 'Planar scroll 12h/0Dh AH=06h/07h' (every byte of the four planes), 'Mode 13h scroll AH=06h/07h/0Eh' |
| B06-8 | Modes 04h-06h: the blank lines get the new attribute (Ferraro 11.6.1, legible: "it outputs blank lines with a new attribute"); that BH is stored as a byte in every byte of the blank area — in 04h/05h a pattern of four 2-bit pixels (BH = 55h: colour 1 everywhere), in 06h of eight 1-bit pixels — is recorded by VGATEST (public per the owner decision of 8 November 2026; the byte-level value is test logic inside VGATEST.EXE, which is allowlisted and in hand, the SimTel distribution, checked by running the shipped EXE in the emulator on 14 November 2026, src/emu/tests.py t_vgatest: test 5 scrolls in all 13 modes and reads the cells back with AH=08h; no error lines on our ROMs or the stock references, and with AH=06h a no-op test 5 fails per mode); Ferraro 11.6.1 describes the attribute blanking but does not establish the raw repeated-byte fill in CGA graphics, so the byte-level statement rests on VGATEST | Ferraro 11.6.1 (blank lines with a new attribute, legible, 8 November 2026); VGATEST (public; the shipped EXE run in the emulator 14 November 2026, t_vgatest) | should | VALIDATE 'AH=06/07 CGA graphics scroll 04h/06h' (every byte of B800h); 775-ref-compare |
| B06-9 | BX, CX, DX, SI, DI, BP, DS and ES come back as the caller gave them (RBIL names destroying BP a bug) | RBIL INT 10/AH=06h, 07h BUGS; project design choice (register preservation) | should | 775-ref-compare (registers); emu t_rom_patches (bits 31-16 of EAX, ECX, ESI, EDI) |

### AH=08h: read character and attribute at the cursor

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B08-1 | Input BH = page. Text modes: AL = character, AH = attribute of the cell at the cursor of page BH, read from B800h (B000h in mode 07h) + BH * 0040:004Ch + 2 * (row * 0040:004Ah + column) | Ferraro 11.7.1; RBIL INT 10/AH=08h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03'; emu t_mono (mode 07h: 7051h); 775-ref-compare |
| B08-2 | Graphics modes: the BIOS compares the pixels of the cell at the cursor with the patterns of the graphics font and returns the code of the first that matches in AL; AL = 00h when none matches | Ferraro 11.7.1; RBIL INT 10/AH=08h note | must | VALIDATE 'AH=09/08 graphics char mode 04/0D/12/13'; emu t_mono (mode 0Fh) |
| B08-3 | The patterns compared are those of the graphics font (see the terms above): in modes 04h-06h codes 00h-7Fh from INT 43h and 80h-FFh from INT 1Fh, in the other graphics modes 256 codes from INT 43h | Ferraro 11.7.1, 6.7.12, 7.1.5; RBIL INT 43 | should | codes below 80h only (VALIDATE 'AH=09/08 graphics char mode 04/0D/12/13') |
| B08-4 | A cell of background pixels only reads as 00h, not 20h: a space cannot be read in a graphics mode | Ferraro 11.7.1 ("Reading a Space") | should | 775-ref-compare (modes 04h-06h, 0Dh-10h) |
| B08-5 | A pixel counts as part of the character when its colour is not 0: a glyph written by AH=09h in colour 3 reads back in modes 04h, 0Dh, 12h and 13h | IBM (VGATEST); Ferraro 11.7.1 (colour compare) | should | VALIDATE 'AH=09/08 graphics char mode 04/0D/12/13' |
| B08-6 | Graphics modes return no attribute: AH has no defined value | Ferraro 11.7.1; RBIL INT 10/AH=08h ("text mode only") | note | not checked |
| B08-7 | BX, CX, DX, SI, DI, BP, DS and ES come back as given (RBIL: some BIOSes destroy BP in graphics modes, some clones SI or DI, and DOS saves them for that reason) | RBIL INT 10/AH=08h notes and BUG; project design choice (register preservation) | should | 775-ref-compare |

### AH=09h: write character and attribute at the cursor

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B09-1 | Input AL = character, BL = attribute (text) or colour (graphics), BH = page, CX = count. The character is written CX times from the cursor of page BH; the cursor does not move. Nothing is returned. In the one-page graphics modes 04h-06h, 11h, 12h and 13h the cursor of page 0 is used whatever BH holds (B09-10) | Ferraro 11.7.2; RBIL INT 10/AH=09h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03' fail 1; S3ROM 'AH=09h text char/attribute count'; emu t_mono |
| B09-2 | Text modes: CX consecutive cells get character AL and attribute BL; a count that runs past the end of the row continues at the start of the next row (the cells follow each other in memory). Every other cell keeps its value | Ferraro 11.7.2 | must | S3ROM 'AH=09h text char/attribute count' (CX = 1, 2, 3, 5, 80, every cell); VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03' |
| B09-3 | Control codes are not interpreted: 07h, 08h, 0Ah and 0Dh are written as characters, and the cursor does not move | RBIL INT 10/AH=09h note | must | 775-ref-compare (random AL) |
| B09-4 | The page need not be the active one: the cells are on page BH (B800h + BH * 0040:004Ch in text modes) | Ferraro 11.7.2; RBIL INT 10/AH=09h | must | S3ROM 'AH=09h text char/attribute count' fail 20h (page 1) |
| B09-5 | Graphics modes: the pattern of AL comes from the graphics font (terms above) and fills the cell at the cursor, one font byte per scan line | Ferraro 7.1.5, 7.1.6, 11.7.2 | must | VALIDATE 'AH=09/0A graphics glyph and XOR' (the glyph of AX=1130h), 'Video save pointer table 0040:00A8' (graphics font override) |
| B09-6 | Graphics modes, BL bit 7 = 0: the glyph is drawn foreground-only (Ferraro 11.7.2, legible: "the characters are written into the display memory as a sequence of foreground dots"; "this function ignores all of the background pixels and writes only the foreground pixels"). The project's choice: the whole cell is replaced — pixels whose font bit is 1 get the colour (BL bits 1-0 in 04h/05h, bits 3-0 in the planar modes; the 2-colour modes 06h and 11h take no colour from BL, B09-12), pixels whose font bit is 0 get colour 0 (in mode 13h colour BH instead, B09-13) — the IBM behaviour recorded by VGATEST (public per the owner decision of 8 November 2026; test logic inside VGATEST.EXE, which is allowlisted and in hand, the SimTel distribution, checked by running the shipped EXE in the emulator on 14 November 2026, src/emu/tests.py t_vgatest: test 6 writes characters and reads them back in all modes incl. the graphics ones; no error lines on our ROMs or the stock references, and with AH=09h a no-op test 6 fails per write; the printed article's table 4 records a BIOS failing this test in mode 0Dh when the glyph background was written wrong), which differs from Ferraro's documented transparency (background pixels untouched); the disagreement between the two public sources is recorded, not resolved | Ferraro 11.7.2 (foreground-only drawing, legible, 8 November 2026); VGATEST (public; the shipped EXE run in the emulator 14 November 2026, t_vgatest) | should | VALIDATE 'AH=09/0A graphics glyph and XOR' fail 1, 2, 4, 8 (modes 04h, 06h, 0Dh, 12h); 775-ref-compare |
| B09-7 | Graphics modes other than 13h, BL bit 7 = 1: the colour is XORed into the pixels whose font bit is 1; the other pixels keep their value. Writing the same character twice so restores the cell | Ferraro 11.7.2, 7.1.7; RBIL INT 10/AH=09h | must | VALIDATE 'AH=09/0A graphics glyph and XOR' |
| B09-8 | Mode 13h: BL is the 8-bit colour of the character pixels; bit 7 is part of the colour, not an XOR flag | RBIL INT 10/AH=09h ("in <256-color graphics mode") | should | not checked |
| B09-9 | Graphics modes: the CX cells follow each other to the right along the row; a count larger than the cells left in the row gives an undefined picture | Ferraro 11.7.2; RBIL INT 10/AH=09h note; VGADOC VGABIOS.TXT | note | not checked |
| B09-10 | Graphics modes with more than one page (0Dh, 0Eh, 0Fh, 10h): the cell is on page BH (A000h + BH * 0040:004Ch); in modes with one page BH selects nothing. In the one-page modes 04h, 05h, 06h, 11h, 12h and 13h the character goes to the cell at the cursor of page 0 (0040:0050h) on the visible screen, whatever BH holds and wherever the cursor of page BH is; BH moves neither the cell nor its address (decision B09-PAGE0) | Ferraro 11.7.2; black-box observation (the cursor of page 0 in 04h, 06h and 13h); project design choice (11h and 12h); decision B09-PAGE0 | should | not checked |
| B09-11 | BX, CX, DX, SI, DI, BP, DS and ES come back as given. Ferraro and RBIL document no outputs in those registers for AH=09h; full preservation is a project design choice (this file's general rule), not a claim about another BIOS's dispatcher | Ferraro 11.7.2 (outputs named for AH=09h); RBIL INT 10/AH=09h; project design choice | should | 775-ref-compare; emu t_rom_patches (bits 31-16) |
| B09-12 | The 2-colour modes 06h and 11h, BL bit 7 = 0: BL bits 6-0 do not change the drawing. Pixels whose font bit is 1 get the foreground, pixels whose font bit is 0 get colour 0; the foreground is pixel value 1 in 06h and, in 11h, the bit set in every plane (pixel value 0Fh). So a character written with BL = 00h or BL = 02h appears, and AH=08h at the cursor returns it. BL bit 7 = 1 XORs the same foreground into the pixels whose font bit is 1 (B09-7), whatever BL bits 6-0 are; writing the character twice restores the cell | IBM (VGATEST test 6 "Read/Write ChAttr": in 06h and 11h it writes 'A' to 'Z' with BL alternating 00h and 01h and expects AH=08h to return every character; the allowlisted distribution, the shipped EXE run in the emulator); black-box observation (the plane value 0Fh in 11h, BL = 02h, the XOR); Q-2026-11-23-1 | must (the character appears), should (the plane value in 11h) | VGATEST test 6 in the emulator (emu t_vgatest); VALIDATE 'AH=09/0A graphics glyph and XOR' fail 2 (mode 06h) |
| B09-13 | Mode 13h: the pixels of the cell whose font bit is 0 get colour BH, the pixels whose font bit is 1 get colour BL (B09-8): BH is the background colour there, not a page (B09-10). With BH = 0 the background is colour 0, as B09-6 gives for the other modes. RBIL reports the same use of BH for the ET4000 BIOS (open question 19, answered; decision B09-BG13) | RBIL INT 10/AH=09h note (the ET4000 BIOS); black-box observation (BH = 01h and 05h); decision B09-BG13 | should | not checked |

### AH=0Ah: write character only at the cursor

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0A-1 | As AH=09h (B09-1, B09-2, B09-3, B09-4), but in text modes only the character byte of each cell is written; the attribute bytes keep their values and BL is not used | Ferraro 11.7.3; RBIL INT 10/AH=0Ah; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03' fail 2; 775-ref-compare |
| B0A-2 | Graphics modes: exactly as AH=09h (B09-5 to B09-10, B09-12): BL is the colour and bit 7 the XOR flag; in 06h and 11h only bit 7 acts (B09-12) | Ferraro 11.7.3; RBIL INT 10/AH=0Ah | must | VALIDATE 'AH=09/0A graphics glyph and XOR' (AH=0Ah writes the glyph too) |

### AH=0Ch: write pixel

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0C-1 | Input AL = colour, BH = page, CX = column, DX = row, in pixels from the upper-left corner. One pixel is written; the cursor and the active page do not change. Nothing is returned. The function is for graphics modes only | Ferraro 11.9.1; RBIL INT 10/AH=0Ch; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=0C/0D pixels mode 04/06/0D/0E/10/11/12/13'; emu t_mono (mode 0Fh); 775-ref-compare |
| B0C-2 | Mode 13h: AL (all 8 bits) is stored at A000:(DX * 320 + CX); there is no XOR | RBIL INT 10/AH=0Ch ("except in 256-color modes"); IBM (VGATEST) | must | VALIDATE 'AH=0C/0D pixels mode 13' fail 4 |
| B0C-3 | Modes 04h/05h: AL bits 1-0, mode 06h: AL bit 0, go into the packed byte of the pixel at B800h (B800:0000h for even DX, B800:2000h for odd DX, 80 bytes a line, CX / 4 or CX / 8 bytes in) | Ferraro 7.4.3, 7.4.4, 7.4.6 | must | VALIDATE 'AH=0C/0D pixels mode 04/06' |
| B0C-4 | Planar modes: AL bits 3-0 are the pixel's bits in planes 0-3, at byte DX * bytes per line + CX / 8, bit 7 - (CX mod 8); only the planes the Map Mask register enables are changed | Ferraro 11.9.1; Ferraro 7.4.10-7.4.14 | must | VALIDATE 'AH=0C/0D pixels mode 0D/0E/10/11/12'; emu t_mono (mode 0Fh, colours 0, 1, 4, 5) |
| B0C-5 | AL bit 7 = 1 (all modes but 13h): the colour bits are XORed into the pixel; writing the same value twice restores it | RBIL INT 10/AH=0Ch; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=0C/0D pixels mode ...' fail 2 |
| B0C-6 | Modes with more than one page (0Dh, 0Eh, 0Fh, 10h): the pixel is on page BH, BH * 0040:004Ch bytes into A000h, displayed or not. In modes with one page BH is ignored | Ferraro 11.9.1; RBIL INT 10/AH=0Ch note; VGADOC VGABIOS.TXT | should | not checked (page 0 only) |
| B0C-7 | In text modes the function is not defined | RBIL INT 10/AH=0Ch ("valid only in graphics modes") | note | not checked |

### AH=0Dh: read pixel

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0D-1 | Input BH = page, CX = column, DX = row. Output AL = the colour of the pixel: the byte in mode 13h, 0-3 in modes 04h/05h, 0-1 in 06h, the bits of planes 0-3 as bits 0-3 in the planar modes (the pixel addressed as in B0C-2 to B0C-4) | Ferraro 11.9.2; RBIL INT 10/AH=0Dh; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=0C/0D pixels mode ...' fail 1; emu t_mono; 775-ref-compare |
| B0D-2 | The page is chosen as in B0C-6: a pixel of a page that is not displayed can be read | Ferraro 11.9.2 | should | not checked |
| B0D-3 | Graphics modes only (as B0C-7) | RBIL INT 10/AH=0Dh | note | not checked |

### AH=0Eh: teletype output

Writes one character at the cursor and moves the cursor on, as a terminal does.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0E-1 | Input AL = character, BL = foreground colour (graphics modes only), BH = page (see B0E-2). A printable character is written at the cursor and the cursor moves one column right. Nothing is returned | Ferraro 11.9.3; RBIL INT 10/AH=0Eh; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03' fail 4; emu t_mono |
| B0E-2 | The character goes to the active page (0040:0062h) at its cursor | Ferraro 11.9.3 ("on the active page"); RBIL INT 10/AH=0Eh (BH = page; IBM ROMs of 1981 need BH = the active page) | should | 775-ref-compare (random BH in modes 00h-07h, 0Dh-10h) |
| B0E-3 | Text modes: only the character byte is written; the attribute of the cell keeps its value | Ferraro 11.9.3 | must | emu t_mono (5A70h after AH=09h left attribute 70h); 775-ref-compare |
| B0E-4 | Graphics modes: the character is drawn in colour BL as AH=09h with CX = 1 draws it | Ferraro 11.9.3; RBIL INT 10/AH=0Eh | must | 775-ref-compare (modes 04h-06h, 0Dh-10h) |
| B0E-5 | After a printable character in the last column (0040:004Ah - 1) the cursor goes to column 0 of the next row | Ferraro 11.9.3 | must | VALIDATE 'AH=13h write string' fail 10h (the same handling) |
| B0E-6 | CR (0Dh): the cursor goes to column 0 of the same row; nothing is written | RBIL INT 10/AH=0Eh ("do the expected things"); IBM VGATEST (PC Tech Journal, November 1988); Ferraro table 11.4 differs (see "Sources disagree") | must | VALIDATE 'AH=13h write string' fail 1 |
| B0E-7 | LF (0Ah): the cursor goes one row down in the same column; nothing is written | Ferraro 11.9.3 table 11.4 | must | VALIDATE 'AH=13h write string' fail 1 |
| B0E-8 | BS (08h): the cursor goes one column left, not past column 0; nothing is written or erased | Ferraro 11.9.3 table 11.4 | must | VALIDATE 'AH=13h write string' fail 1 |
| B0E-9 | BEL (07h): the speaker sounds; nothing is written and the cursor stays | Ferraro 11.9.3 table 11.4; RBIL INT 10/AH=0Eh | must | VALIDATE 'AH=13h write string' fail 1 (BEL not written) |
| B0E-10 | A line feed on the last row (0040:0084h), or a wrap past the last column of the last row, scrolls the whole screen (rows 0 to 0040:0084h, columns 0 to 0040:004Ah - 1) of the active page up one line; the cursor stays on the last row | Ferraro 11.9.3; RBIL MEM 0040:0084h | must | VALIDATE 'AH=13h write string' fail 20h; S3ROM 'Mode 13h scroll AH=06h/07h/0Eh' fail 10h |
| B0E-11 | Text modes: the new line gets the attribute of the far-left character of the bottom line (one attribute a line is assumed) | Ferraro 11.9.3 table 11.4 | should | 775-ref-compare |
| B0E-12 | The new cursor is stored in 0040:0050h + 2 * page and, in text modes, written to CR0Eh/CR0Fh as AH=02h does | Ferraro 11.9.3 | must | VALIDATE 'AH=08/09/0A/0E text I/O mode 01/03' fail 4 |
| B0E-13 | BX, CX, DX, SI, DI, BP, DS and ES come back as given, also when the screen scrolled (RBIL: destroying BP there is a bug) | RBIL INT 10/AH=0Eh BUG; project design choice (register preservation) | should | S3ROM 'Mode 13h scroll AH=06h/07h/0Eh' fail 10h (EAX bits 31-16); emu t_rom_patches; 775-ref-compare |

### AH=13h: write string

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B13-1 | Input AL = write mode (bit 0: move the cursor, bit 1: the string holds character, attribute pairs), BH = page, BL = attribute (AL bit 1 = 0), CX = number of characters, DH, DL = row, column of the first character, ES:BP = string. Nothing is returned | RBIL INT 10/AH=13h; Ferraro 11.14.1 table 11.25; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=13h write string' |
| B13-2 | AL = 0 or 1: every printable character is written with attribute BL (character and attribute, as AH=09h with CX = 1). AL = 2 or 3: each printable character is followed in the string by its attribute byte, and is written with it | Ferraro 11.14.1; RBIL INT 10/AH=13h | must | VALIDATE 'AH=13h write string' fail 1, 8 |
| B13-3 | CR, LF, BS and BEL act as in AH=0Eh (B0E-6 to B0E-9) and are not written; with AL = 2 or 3 they have no attribute byte: the next byte is the next character | Ferraro 11.14.1; RBIL INT 10/AH=13h ("recognizes CR, LF, BS, and bell") | must | VALIDATE 'AH=13h write string' fail 1, 8 |
| B13-4 | CX counts characters, control characters included, not bytes | RBIL INT 10/AH=13h; Ferraro 11.14.1 | must | VALIDATE 'AH=13h write string' |
| B13-5 | Writing starts at DH, DL on page BH, which need not be the displayed page; other pages are not written | Ferraro 11.14.1 ("directs the output to the selected page"); RBIL INT 10/AH=13h | must | VALIDATE 'AH=13h write string' fail 40h (page 1) |
| B13-6 | The cursor moves on as in AH=0Eh: wrap at the end of a row, and a line feed or wrap on the last row scrolls the screen up one line | Ferraro 11.14.1 | must | VALIDATE 'AH=13h write string' fail 10h, 20h |
| B13-7 | AL bit 0 = 1: the cursor of page BH is left after the last character (0040:0050h + 2*BH; CR0Eh/CR0Fh when BH is the active page). AL bit 0 = 0: the cursor of page BH is as it was before the call | Ferraro 11.14.1 table 11.25; RBIL INT 10/AH=13h | must | VALIDATE 'AH=13h write string' fail 2, 4, 40h |
| B13-8 | When the string scrolls, the IBM VGA scrolls the active page, also when BH names another page | RBIL INT 10/AH=13h BUG; Ferraro 11.14.1 | note | not checked |
| B13-9 | Graphics modes: printable characters are drawn as AH=09h draws them, in colour BL (or the attribute byte) | RBIL INT 10/AH=13h; Ferraro 11.14.1 | should | VALIDATE 'AH=13h write string' fail 80h (mode 12h: the character reads back with AH=08h) |
| B13-10 | AL bits 7-2 are reserved (0); IBM documents AL = 10h, 11h, 20h and 21h as private | RBIL INT 10/AH=13h | note | not checked |

### Open questions

Open questions about externally observable behaviour. These are not requirements. Any answer proposed
for the clean specification must state its source and pass leak review.

1. **[Answered by B01-9, B01-10 and B01-5 (8-line cell), except a CL of 0Dh with the 14-line cell, which stays open]** AH=01h with emulation on: what goes to CR0Ah/CR0Bh for a start line above the end line, for CL = 0,
   for CH or CL of 20h or more, for the 8-line fonts of the 200-line modes and for the 14-line fonts?
2. **[Answered by B01-7 for CH; the CR0Bh skew bits stay open]** (Q-2026-11-23-4) AH=01h: does CH with bits 6-5 = 10b or 11b (40h-7Fh) hide the cursor (RBIL #00013) or show it at CH
   bits 4-0? Are CR0Bh bits 6-5 (cursor skew) written as 0?
3. AH=01h in a graphics mode: is the value scaled, and are CR0Ah/CR0Bh written at all?
4. Which registers not documented as outputs remain unchanged after each function in this group?
5. AH=02h and AH=03h in modes 04h-06h with BH not 0: which page's position is stored and returned?
6. AH=02h: are a row past 0040:0084h or a column past 0040:004Ah - 1 stored unchanged, and what goes to
   CR0Eh/CR0Fh? In graphics modes, are CR0Eh/CR0Fh written?
7. AH=03h with BH above 7: what comes back?
8. AH=04h: do BX, CX and DX come back as given when AH = 00h?
9. AH=05h with a page the mode does not have (AL above the page count, or above 7, or above 0 in modes
   04h-06h and 11h-13h): is it refused (0040:0062h unchanged) or taken?
10. AH=06h/07h with AL larger than the window height: is the whole window blanked as with AL = 0?
11. AH=06h/07h with the lower-right corner beyond the screen, or the upper-left corner below or right of
    the lower-right one: is the window clipped, ignored, or written past the screen?
12. AH=06h/07h in mode 13h: is the cell height 8 whatever 0040:0085h holds? In the planar modes, are BH
    bits 7-4 ignored, and which values do SR02h and GR00h-GR08h hold afterwards?
13. Are the externally visible results of AH=06h, AH=07h and AH=13h independent of the caller's
    direction flag, and what flag state is returned?
14. AH=08h in modes 04h-06h while the INT 1Fh vector is 0000:0000h: are codes 80h-FFh compared at all?
15. AH=08h in graphics modes: is AH returned as 00h? Are GR05h and GR07h (read mode, colour don't care)
    back at their mode-set values afterwards?
16. AH=09h and AH=0Ah with CX = 0: is nothing written, or 65536 characters?
17. AH=09h and AH=0Ah in text modes with a count that runs past the end of the page or of the video
    buffer: where do the extra cells go?
18. AH=09h in the planar modes: are all four planes written whatever the Map Mask register holds
    (Ferraro 11.7.2 says only the enabled planes), and which value does SR02h hold afterwards?
19. **[Answered by B09-13 and B09-10: colour BH; BH is no page there]** AH=09h in mode 13h: do the background pixels of the cell get colour 0, colour BH (as RBIL reports of
    the ET4000 BIOS), or keep their value? Is BH ignored as a page there?
20. AH=09h in modes 04h-06h for codes 80h-FFh while the INT 1Fh vector is 0000:0000h: which pattern is
    drawn?
21. AH=09h, 0Ah, 0Ch, 0Dh in graphics modes with more than one page: is page BH honoured in modes 0Dh,
    0Eh, 0Fh and 10h?
22. AH=0Ch and AH=0Dh in a text mode: is anything written, and what is AL after AH=0Dh?
23. AH=0Ch and AH=0Dh with CX or DX outside the screen: is the pixel written into the memory past the
    page (or the next line), or refused?
24. AH=0Dh: what is AH on return?
25. AH=0Eh: does BH select the page, or is the active page always used? In modes 04h-06h?
26. AH=0Eh in text modes when the screen scrolls: is the fill attribute that of the far-left character
    of the bottom line (Ferraro), or that of the cell at the cursor after the line feed? In graphics
    modes, is the new line filled with colour 0?
27. AH=0Eh in graphics modes: does BL bit 7 XOR the character as in AH=09h?
28. What public compatibility requirement, if any, constrains the BEL sound and preservation of the
    caller's speaker/timer state?
29. AH=0Eh with the cursor below the last row (row above 0040:0084h): does the screen scroll, and where
    does the cursor end?
30. AH=13h with CX = 0, or with AL bits 7-2 not 0: is nothing done, the cursor unchanged?
31. AH=13h to a page that is not displayed: when the string scrolls, from which page does the fill
    attribute come, and where does that page's cursor end?
32. AH=13h: do ES and BP come back as given?
33. Do these functions preserve the upper halves of 32-bit registers that are not documented outputs?

### Sources disagree

1. CR in AH=0Eh: Ferraro table 11.4 moves the cursor to column 0 of the next line; RBIL and VGADOC say
   only "do the expected things". B0E-6 takes column 0 of the same row (a CR LF pair would otherwise
   skip a line); no public exhibit settles it against Ferraro, so the disagreement stays unresolved.
2. The page of AH=0Eh: Ferraro writes on the active page; RBIL and VGADOC list BH = page number (and the
   1981 IBM PC ROMs need BH to be the active page). B0E-2 follows Ferraro; open question 25.
3. The page of AH=13h: Ferraro 11.14.1 lists BH as the page the output goes to, but its text says that on
   an 80286 AT BH is ignored and the active page written; RBIL says BH is the page and only the scroll
   acts on the active page (an IBM VGA bug). B13-5 and B13-8 follow RBIL and Ferraro's parameter list.
4. The background of a character in graphics modes (AH=09h/0Ah): Ferraro 11.7.2 (legible, 8 November
   2026) says background pixels are not written ("this function ignores all of the background pixels and
   writes only the foreground pixels"; "writing a space ... has no effect"); VGATEST (a public source
   per the owner decision of 8 November 2026; its EXE run in the emulator on 14 November 2026, src/emu/tests.py t_vgatest: test 6 passes on our ROM, which replaces the whole cell) shows the IBM behaviour writing
   them as colour 0 when bit 7 is clear. B09-6 follows VGATEST; the disagreement between the two public
   sources is recorded, not resolved.
5. XOR in mode 13h: RBIL limits the XOR bit of AH=09h, 0Ah and 0Ch to graphics modes with fewer than 256
   colours; VGADOC says "in graphics mode". B09-8 and B0C-2 follow RBIL.
6. Matching in AH=08h: RBIL says only characters drawn with white pixels are matched in graphics modes;
   Ferraro describes a compare against the background colour, and VALIDATE reads back a character drawn in
   colour 3 in modes 04h, 0Dh, 12h and 13h. B08-5 follows Ferraro.
7. The count of AH=09h/0Ah in text modes: Ferraro limits it to the end of the page; RBIL is silent;
   the IBM BIOS lets a count run on into the next rows. B09-2 follows Ferraro 11.7.2 within the
   page; open question 17 asks about the end of the page.
8. The upper 128 characters in graphics modes: Ferraro 11.7.1 and 11.7.2 say only codes 00h-7Fh are
   reachable through the BIOS font in graphics modes unless INT 1Fh is set, without naming modes; Ferraro
   6.7.12 and 7.1.5 limit INT 1Fh to modes 04h-06h; RBIL INT 43 says the vector holds codes 00h-7Fh "in
   8x8 dot modes" (which would include 0Dh, 0Eh and 13h). The rules follow Ferraro 6.7.12 and 7.1.5: INT
   43h holds all 256 codes outside modes 04h-06h.
9. AH=03h input: Ferraro 11.3.3 lists no input register; RBIL and VGADOC take the page in BH. B03-1
   follows RBIL.
10. AH=04h outputs: Ferraro 11.4.1 calls BX the "vertical pixel column" and CX the "horizontal pixel
    raster line" and does not separate CH from CX; RBIL gives CH (modes 04h-06h) or CX (more than 200
    lines) as the pixel row and BX as the pixel column. B04-2 follows RBIL; a VGA returns AH = 00h anyway.
11. CH bits 6-5 of AH=01h: RBIL (#00013) says any value other than 00b hides the cursor on EGA/VGA, while
    the VGA CRTC has only one cursor-off bit (CR0Ah bit 5, Ferraro 6.6.3). B01-7 settles all three
    values: 01b gives CR0Ah/CR0Bh = 1Eh/00h, 10b and 11b are written as given, so the cursor is hidden
    with 01b and 11b (CR0Ah bit 5) and shown, unscaled, with 10b (open question 2, answered).
12. Pages of modes 02h/03h: VGADOC's mode table gives 4 pages (an EGA line); Ferraro table 7.9 and RBIL
    (#00010) give 8 on EGA and VGA. B05-5 follows Ferraro and RBIL.

## Colours: AH=0Bh and AH=10h

The functions that set and read the colour registers: the CGA palette call AH=0Bh, the attribute
controller palette registers (AX=1000h-1009h) and the DAC colour registers (AX=1010h-101Bh). Terms
used below: ARxx is attribute controller register xx (written through port 3C0h, read through 3C1h);
PAS is bit 5 of the attribute address register at 3C0h (palette address source); the DAC is the
256-entry colour table at 3C7h-3C9h; the dynamic save area is the buffer that the doubleword at offset
04h of the save pointer table (0040:00A8h) points to, when that doubleword is not zero.

The VALIDATE lines named below also run in the emulator (emu t_validate_vga). `make 775-ref-compare`
compares the ROM with the unpatched reference BIOS, not with IBM: it finds regressions, it does not
prove IBM behaviour.

### INT 10h AH=0Bh: CGA background, border and palette

Sets the background and border colour (BH=00h) or selects one of the two CGA palettes (BH=01h), as
the CGA colour select register (3D9h) did.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B0B-1 | Input BH=00h: BL bits 3-0 = colour (bit 0 blue, 1 green, 2 red, 3 intensity), BL bit 4 = intensity select (in 320x200 graphics: the intensified foreground colours). BH=01h: BL = palette ID, 00h background/green/red/brown, 01h background/cyan/magenta/white. No output | RBIL INT 10/AH=0Bh/BH=00h and BH=01h; Ferraro 11.8; VGADOC CGA.TXT (3D9h) | must | VALIDATE 'AH=0B CGA background, border, palette'; make 775-ref-compare (BX=0005h and 0101h in modes 00h-07h, 0Dh-10h) |
| B0B-2 | The colour goes into the attribute registers in their RGBI coding: BL bits 2-0 as bits 2-0 and the intensity (BL bit 3) as bit 4 (BL=01h gives 01h, BL=09h gives 11h in bits 4-0) | Ferraro 11.10.1 Table 11.8 (RGBI monitor column); IBM (VGATEST) mode 04h-06h tables (intense colours 10h-17h) | should | VALIDATE 'AH=0B ...' (BL=01h and 04h only, no BL with bit 3 set) |
| B0B-3 | BH=00h in a text mode (00h-03h, 07h): the colour goes into the border only, AR11 (overscan); AR00-0Fh are not changed | RBIL INT 10/AH=0Bh/BH=00h ("border only in text modes") | must | VALIDATE 'AH=0B ...' fail 40h (AR11 = 04h in mode 03h; AR00 unchanged is not checked); make 775-ref-compare |
| B0B-4 | BH=00h in modes 04h and 05h: the colour goes into the background, AR00, and the border, AR11 | VGADOC CGA.TXT (3D9h in 320x200: bits 3-0 the background colour); RBIL INT 10/AH=0Bh/BH=00h | must | VALIDATE 'AH=0B ...' fail 8 (AR00), 10h (AR11) |
| B0B-5 | BH=00h in modes 04h and 05h: BL bit 4 sets the intensity of the three foreground colours: AR01-03 become the colours of the current palette (0040:0066h bit 5) with bit 4 = BL bit 4. Palette 1, BL=01h: AR01-03 = 03h/05h/07h | VGADOC CGA.TXT (3D9h bit 4 "alt. intens. colors"); IBM (VGATEST) mode 04h (AR01-03 = 13h/15h/17h with 0066h = 30h) | should | VALIDATE 'AH=0B ...' fail 20h |
| B0B-6 | BH=01h in modes 04h and 05h: AR01-03 = 02h/04h/06h (palette 0: green, red, brown) or 03h/05h/07h (palette 1: cyan, magenta, white), each plus 10h when the intensity bit 0040:0066h bit 4 is set. Only BL bit 0 is defined. AR00 and AR11 are not changed | Ferraro 11.8 (the colours), Ferraro Table 11.8 (coding); IBM (VGATEST) mode 04h (13h/15h/17h after the mode set) | must | VALIDATE 'AH=0B ...' fail 1 (palette 0: 12h/14h/16h), 4 (palette 1: 13h/15h/17h) |
| B0B-7 | 0040:0066h (copy of the CGA colour select value): BH=00h replaces bits 4-0 with BL bits 4-0; BH=01h replaces bit 5 with BL bit 0. The other bits are kept | RBIL MEM 0040h:0066h (#M0019); Ferraro 11.8 ("466 hex current color"), Ferraro 9.3.2 Table 9.8 | must | VALIDATE 'AH=0B ...' fail 2 and 4 (bit 5), 20h (bits 5-0 = 21h after BH=01h BL=01h, then BH=00h BL=01h) |
| B0B-8 | After a mode set 0040:0066h is 30h in modes 00h-05h (palette 1, intensity) and 07h, and 3Fh in 06h. A mode set of 0Dh-13h (0Fh included) leaves 0040:0066h as it was before the call, as it leaves 0040:0065h (B00-19, BDA-10, BDA-11); a program that needs a value there in those modes sets it with AH=0Bh (B0B-7). VGATEST's two runs give different values for the same modes 0Dh-13h at state block 20h and 21h: DSTATE.COL 1Eh and 3Fh, the values mode 06h sets, which that run sets before 0Dh; DSTATE.MON 29h and 30h, the values of mode 07h, which that run sets before 0Dh. So IBM's mode set of 0Dh-13h does not write these bytes, and a fixed value (Ferraro Table 9.15's 30h included) is what the mode before left. DSTATE.COL's records for 07h and 0Fh are not state blocks (record 7 holds DOS directory entries, record 10 the mode byte 00h and a CRTC address of 0801h), so the 48h and 75h read from them earlier are withdrawn | IBM (VGATEST DSTATE.COL records 00h-06h, 0Dh, 0Eh, 10h-13h and DSTATE.MON records 07h, 0Dh-13h, offsets 20h and 21h of the AH=1Bh state block; the allowlisted distribution, records checked byte for byte 15 December 2026); RBIL MEM 0040:0066h (#M0019), INT 10/AH=1Bh (#00040); backed by a **black-box observation** (emulator, 15 December 2026: eight BIOSes of Trio64, Trio64V+ and Trio64V2/DX boards from five makers, with 0040:0065h and 0040:0066h = 5Ah put in before each mode set, return 30h in 00h-05h and 07h, 3Fh in 06h, and 5Ah in both bytes in 0Dh-13h); project decision B0B-KEEP (`decisions-milestones-1-4.md`, 15 December 2026; Q-2026-12-14-2) | must | VALIDATE 'Mode nnh' fail 2 (state block 20h and 21h; in 0Dh-13h against the value put in before the mode set) |
| B0B-9 | AH=1Bh state block offset 21h ("current setting of port 3x9h") returns 0040:0066h, so it follows every AH=0Bh call | RBIL INT 10/AH=1Bh (#00040) | should | not checked after AH=0Bh |
| B0B-10 | The function was made for modes 04h and 05h; in mode 06h and the EGA/VGA graphics modes (0Dh-13h) BIOSes differ, and a program should not rely on AH=0Bh there | Ferraro 11.8 (modes 4 and 5; mode 6 "in some nonstandard EGA implementations"); RBIL INT 10/AH=0Bh/BH=01h note ("newer cards support it in many or all graphics modes") | note | make 775-ref-compare (modes 06h, 0Dh-10h: the same as the reference BIOS) |
| B0B-11 | Every attribute register value AH=0Bh writes (AR00-0Fh, AR11) is also stored in the dynamic save area, when there is one (offsets 00h-0Fh, 10h; see B10-5) | RBIL MEM 0040h:00A8h (#M0045: "last data written to" the palette and overscan registers) | should | not checked |
| B0B-12 | Every register comes back as the caller gave it | RBIL INT 10/AH=0Bh ("Return: nothing"); project design choice (register preservation) | should | make 775-ref-compare (registers against the reference BIOS) |
| B0B-13 | Mode 05h on a VGA: AH=0Bh BH=00h and BH=01h act exactly as in 04h (B0B-5, B0B-6): BH=01h BL=00h gives AR01-03 = 02h/04h/06h (or 12h/14h/16h with the intensity), BL=01h gives 03h/05h/07h (or 13h/15h/17h), and BH=00h BL bit 4 sets the intensity of the current palette. 05h differs from 04h only in 0040:0065h and the mode number (MODE-6). The original CGA's 05h, which turned off its colour burst, showed other colours on its own monitors; a VGA does not reproduce that, and a CGA test program's labels for 05h describe the CGA, not a VGA BIOS | MODE-6 (Ferraro 11.2: "these modes are identical"; IBM VGATEST: the same register and DAC tables for 04h and 05h); VGADOC CGA.TXT (3D8h bit 2, "BW mode if set"); black-box observation (AR01-03 after AH=0Bh in 05h equal those in 04h); Q-2026-11-23-2 | must | VALIDATE 'AH=0B ...' (mode 04h); not checked in 05h |

### INT 10h AH=10h: rules for every subfunction

What all the palette and DAC subfunctions share: the subfunction list, registers, the attribute
controller state they leave, the dynamic save area, and how grey summing and default palette loading
(AH=12h BL=33h, BL=31h) act on them.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B10-1 | Public supported AL values: 00h-03h, 07h-09h, 10h, 12h, 13h, 15h, 17h-1Bh (RBIL). Other AL values are outside that list; RBIL does not define a failure-state contract for them. Project choice for unsupported AL (04h-06h, 0Ah-0Fh, 11h, 14h, 16h, 1Ch-FFh): change nothing (registers, BIOS data, video memory, video registers); AX and every other register returned as given | RBIL INT 10/AX=1000h-101Bh (supported list); project design choice (unsupported no-op) | should | emu t_errors (AL=04h-06h, 0Bh-0Fh, 11h, 14h, 16h, 1Ch, 1Dh, 1Fh) |
| B10-2 | Only the registers named as outputs change: BH for 07h and 08h, DH/CH/CL for 15h, BL for 19h, BX for 1Ah. All others, AX included, come back as given | RBIL INT 10/AX=1000h-101Bh (returns); RBIL AX=1015h ("AX destroyed by some BIOSes") shows that BIOSes differ; project design choice (register preservation) | should | make 775-ref-compare (AX=1000h, 1001h, 1003h, 1007h, 1010h, 1013h against the reference BIOS) |
| B10-3 | The calls that write the palette registers (AL=00h, 02h, and AH=0Bh) do it with PAS = 0, and every subfunction that selects an attribute register leaves PAS = 1 before it returns, so that the display uses the palette again (with PAS = 0 the screen shows no picture) | Ferraro 10.6.1 (PAS: 0 host access, 1 display access); VGADOC VGAREGS.TXT (3C0h bit 5) | must | not checked |
| B10-4 | A subfunction works whatever state the caller left the attribute flip-flop in: the BIOS resets it by reading Input Status 1 (3BAh/3DAh) before its first access to 3C0h. The state it leaves is not defined by any public source: a program reads 3BAh/3DAh before its own next use of 3C0h | Ferraro 10.6.1 and chapter 10 introduction (the flip-flop "cannot be interrogated or saved"); VGADOC VGAREGS.TXT (3C0h) | should (reset before use), note (state left) | not checked (S3ROM 'VGA ATC flip-flop reset by mode set' covers the mode set only) |
| B10-5 | Dynamic save area: when the save pointer table holds one (0040:00A8h, offset 04h not zero), every write of AR00-0Fh or AR11 by AL=00h-02h (and AH=0Bh) is also stored there: offsets 00h-0Fh = AR00-0Fh, offset 10h = AR11 (overscan). The area exists because the EGA registers cannot be read | RBIL MEM 0040h:00A8h (#M0037, #M0045); VGADOC VGABIOS.TXT (save area) | should | not checked (VALIDATE 'Video save pointer table 0040:00A8' checks only what the mode set stores) |
| B10-6 | IBM's original VGA BIOS stores the AX=1001h border at offset 11h of the save area instead of 10h, so a program may find it at either offset | RBIL INT 10/AX=1001h ("BUG"); VGADOC VGABIOS.TXT (AX=1001h) | note | not checked |
| B10-7 | A mode set with default palette loading on fills the dynamic save area with the AR00-0Fh and AR11 values of the mode. When a user palette profile overrides the defaults, the area gets the defaults, not the profile values | RBIL MEM 0040h:00A8h (#M0045 and its note) | should | VALIDATE 'Video save pointer table 0040:00A8' fail 1 (mode 03h) |
| B10-8 | The read subfunctions (07h-09h, 15h, 17h, 19h, 1Ah) read the hardware registers, so they also return values a program wrote to the ports itself; they do not read the save area | Ferraro 11.10.5 (palette registers readable on the VGA), 11.11.4 | must | VALIDATE 'AX=1010/1015, 1012/1017 DAC' fail 4 (direct readback through 3C7h/3C9h agrees) |
| B10-9 | Grey summing on (0040:0089h bit 1 = 1, set by AH=12h BL=33h AL=00h): AX=1010h and AX=1012h store the grey value of B101B-2 in all three components of each entry instead of the given red, green and blue | Ferraro 11.13.6 (summing "during Mode Set and during calls that affect the Color Registers"); RBIL INT 10/AH=12h/BL=33h; RBIL MEM 0040h:0089h bit 1 | should | not checked (VALIDATE 'AH=12 BL=33 grey summing on mode set' checks the mode set only) |
| B10-10 | Grey summing acts on the DAC only: AL=00h-03h, 13h, 18h and AH=0Bh work the same with it on. AX=1015h and 1017h return what the DAC holds (the grey values after a summed write) | Ferraro 11.13.6 ("Registers affected: if enabled, all 256 Color Registers") | should | not checked |
| B10-11 | AX=101Bh sums whether grey summing is on or off | Ferraro 11.11.7 (the summing "occurs automatically when this call is invoked") | must | VALIDATE 'AX=101B grey summing vs IBM' (summing off) |
| B10-12 | Default palette loading (AH=12h BL=31h, 0040:0089h bit 3) concerns mode sets only: with it disabled, AH=0Bh and every AH=10h subfunction still write the registers | Ferraro 11.13.4 ("during following mode sets"); RBIL INT 10/AH=12h/BL=31h | should | VALIDATE 'AH=12 BL=31 default palette loading' fail 2 (AX=1010h with loading disabled, kept by mode 03h, read by AX=1015h) |
| B10-13 | AX=1012h, AX=1017h and AX=101Bh with CX other than 0 turn the screen off (SR01 bit 5 = 1) for the whole block transfer, whatever the count, and afterwards put SR01 bit 5 back as the caller had it; the other SR01 bits are not changed. So a screen that AH=12h BL=36h AL=01h turned off stays off, and one that was on comes back on. With CX = 0 the three calls change nothing (B1012-2, B1017-2, B101B-3) and do not write SR01. AX=1010h and AX=1015h, one entry each, do not change SR01 | Ferraro 11.13.9 (the Screen Off field of the Clocking Mode Register); RBIL AH=12h/BL=36h; black-box observation (ten vendor BIOSes for the Trio64 family turn the screen off during these three calls for every count tried, 1 to 256 entries, and keep the other SR01 bits; AX=1010h and 1015h leave SR01 alone); project design choice (bit 5 as the caller had it: all ten clear it at the end, which turns on a screen the caller had turned off; CX = 0: no transfer, so the screen is not turned off, as decisions DAC-WRAP and DAC-WRAP-2 leave CX = 0 changing nothing); decision DAC-BLANK | should | not checked |
| B10-14 | AX=1010h, 1012h, 1015h, 1017h and 101Bh take the entry, or the first entry, from BL alone and ignore BH: BX = 0105h or FF05h acts as BX = 0005h. BX comes back as given | RBIL INT 10/AX=1015h (BL, see "Sources disagree" 3); black-box observation (ten vendor BIOSes for the Trio64 family, BH = 01h and FFh); decision DAC-BH | should | not checked |
| B10-15 | AX=1010h and AX=1012h also sum to grey when 0040:0089h bit 2 (monochrome display) is set and bit 1 is clear: each entry written gets the grey value of B101B-2 in all three components, as with grey summing on (B10-9). With bits 2 and 1 both clear, the given red, green and blue are stored | RBIL MEM 0040:0089h (#M0027: bit 2 monochrome display, bit 1 grey summing); black-box observation (ten vendor BIOSes for the Trio64 family: red 63, 0, 0 is stored as 19, 19, 19 with bit 2 set, as with bit 1 set); decision DAC-MONO | should | not checked |

### AX=1000h: set one palette register

Writes one attribute register; mostly used for the 16 palette registers.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1000-1 | BL = register 00h-0Fh, BH = value (6 bits, 00h-3Fh): ARxx = BH. Other attribute registers are not changed | Ferraro 11.10.1, 10.6.2; RBIL INT 10/AX=1000h | must | VALIDATE 'AX=1000/1007 palette register' fail 1 (mode 12h); make 775-ref-compare (BX=0302h) |
| B1000-2 | BL = 10h-14h writes the other attribute registers: 10h mode control, 11h overscan, 12h colour plane enable, 13h horizontal panning, 14h colour select. RBIL calls this undocumented and advises leaving AR10 to the BIOS | Ferraro 11.10.1 (the call covers every attribute register); RBIL INT 10/AX=1000h (#00017) | should | not checked |
| B1000-3 | In mode 13h the palette registers form the low 4 bits of the DAC address and should not be changed by a program; whether the BIOS refuses AX=1000h there is not stated | Ferraro 11.10 (256-color mode) | note | not checked |

### AX=1001h: set the overscan (border) register

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1001-1 | BH = border colour 00h-3Fh, in the palette register coding: AR11 = BH. Other attribute registers are not changed | Ferraro 11.10.2; RBIL INT 10/AX=1001h | must | VALIDATE 'AX=1001/1008 overscan' fail 1; make 775-ref-compare (BX=0400h) |

### AX=1002h: set all palette registers and the overscan

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1002-1 | ES:DX -> 17 bytes: bytes 00h-0Fh go into AR00-0Fh, byte 10h into AR11. The table, ES and DX are not changed | Ferraro 11.10.3; RBIL INT 10/AX=1002h (#00018) | must | VALIDATE 'AX=1002/1009 all palette regs' fail 1 |
| B1002-2 | RBIL advises callers to pass BH=00h to avoid problems on some adapters. The public entry does not establish behavior for other BH values. | RBIL INT 10/AX=1002h | note | not checked |

### AX=1003h: blink or background intensity

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1003-1 | BL=00h: AR10 bit 3 = 0 (attribute bit 7 selects 16 background colours); BL=01h: AR10 bit 3 = 1 (attribute bit 7 blinks, 8 background colours). The other AR10 bits are not changed | Ferraro 11.10.4 (Table 11.11), 10.6.3 (B/I); RBIL INT 10/AX=1003h | must | VALIDATE 'AX=1003 blink/intensity' fail 1, 2 (mode 03h); make 775-ref-compare (BX=0000h, 0001h) |
| B1003-2 | 0040:0065h bit 5 shows the state (1 = blinking) | RBIL INT 10/AX=1003h note, RBIL MEM 0040h:0065h (#M0018); VGADOC VGABIOS.TXT (AX=1003h) | should | not checked |
| B1003-3 | AH=1Bh state block offset 2Dh bit 5 shows the state (0 intensity, 1 blinking); after a mode set it equals AR10 bit 3 of the mode | RBIL INT 10/AX=1003h note, AH=1Bh (#00041); IBM (VGATEST) state blocks (2Dh = 21h in text modes, 01h in graphics modes) | should | emu t_vga_registers (offset 2Dh after mode sets only); not checked after AX=1003h |
| B1003-4 | BH is no input; RBIL advises BH=00h because of some adapters | RBIL INT 10/AX=1003h | note | not checked |

### AX=1007h: read one palette register

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1007-1 | BL = register 00h-0Fh (palette) or 10h-14h (the other attribute registers); returns BH = its current value. Only BH changes | Ferraro 11.10.5; RBIL INT 10/AX=1007h (#00017) | must | VALIDATE 'AX=1000/1007 palette register' fail 2; make 775-ref-compare (BL=03h) |

### AX=1008h: read the overscan register

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1008-1 | Returns BH = AR11 (00h-3Fh). Only BH changes | Ferraro 11.10.6; RBIL INT 10/AX=1008h | must | VALIDATE 'AX=1001/1008 overscan' fail 2 |

### AX=1009h: read all palette registers and the overscan

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1009-1 | ES:DX -> 17-byte buffer: bytes 00h-0Fh get AR00-0Fh, byte 10h gets AR11 (the AX=1002h layout). Only those 17 bytes are written; ES and DX are not changed | Ferraro 11.10.7; RBIL INT 10/AX=1009h (#00018) | must | VALIDATE 'AX=1002/1009 all palette regs' fail 1 |

### AX=1010h: set one DAC colour register

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1010-1 | BX = entry 00h-FFh, DH = red, CH = green, CL = blue, each 0-63: the entry gets these values (6 bits; the DAC keeps bits 5-0). With grey summing on, see B10-9 | Ferraro 11.11.1; RBIL INT 10/AX=1010h; VGADOC VGAREGS.TXT (3C9h bits 5-0) | must | VALIDATE 'AX=1010/1015, 1012/1017 DAC' fail 1; make 775-ref-compare (BX=5) |

### AX=1012h: set a block of DAC colour registers

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1012-1 | BX = first entry, CX = number of entries, ES:DX -> 3 x CX bytes, red, green, blue per entry (0-63 each). Entries BX to BX+CX-1 get the triples in order; the table, ES, DX, BX and CX are not changed. With grey summing on, see B10-9 | Ferraro 11.11.2 (Table 11.12); RBIL INT 10/AX=1012h | must | VALIDATE 'AX=1010/1015, 1012/1017 DAC' fail 2 (16 entries at 20h, read by AX=1017h), 4 (read back through 3C7h/3C9h) |
| B1012-2 | Any start, and a block that runs past entry FFh wraps: entry (BX + k) AND FFh gets triple k, for k = 0 to CX - 1 in order, so with CX above 256 later triples replace earlier ones (BX = 0, CX = 272 leaves entries 00h-0Fh with triples 256-271; BX = F0h, CX = 32 sets F0h-FFh from triples 0-15 and 00h-0Fh from triples 16-31). With grey summing on, every entry written is grey (B10-9), the wrapped ones too. CX = 0: nothing changes | Ferraro 11.11.2 ("any number of registers, up to the maximum of 256 ... starting at an arbitrary register number"); VGADOC VGAREGS.TXT (3C8h: the write index is 8 bits wide and steps to the next entry after each triple); black-box observation (the wrap, CX above 256 and grey summing: ten vendor BIOSes for the Trio64 family; the wrap and CX = 257 on the project's seven boards of the three chips with their makers' BIOSes, 12 December 2026); project design choice (CX = 0: those BIOSes take it as 65536 entries, read from a table that wraps within ES, which no program can rely on); decision DAC-WRAP | should | on the cards: the clean ROM's wrap on five boards of two chips (bench run #441, 12 December 2026, findings.md); not checked in the emulator tests |

### AX=1013h: select the colour paging mode or the colour page

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1013-1 | BL=00h selects the paging mode from BH: BH=00h four pages of 64 entries (AR10 bit 7 = 0), BH=01h sixteen pages of 16 (AR10 bit 7 = 1). The other AR10 bits are not changed | Ferraro 11.11.3 (Table 11.13), 10.6.3 (IPS); RBIL INT 10/AX=1013h; VGADOC VGAREGS.TXT (3C0h index 10h bit 7) | must | VALIDATE 'AX=1013/101A colour paging' fail 1; make 775-ref-compare (BX=0100h) |
| B1013-2 | BL=01h selects page BH: with four pages, page 0-3 goes into AR14 bits 3-2 (DAC address bits 7-6); with sixteen pages, page 0-15 goes into AR14 bits 3-0 (DAC address bits 7-4). With four pages AR14 bits 1-0 are 0 after the call, whatever they held before (for example AR14 = 0Fh, then four pages and page 2 give AR14 = 08h), so AX=1007h BL=14h and AX=101Ah after a switch back to sixteen pages see 0 there (decision AR14-4P) | Ferraro 11.11.3, 10.6.3 (IPS and the colour select fields); black-box observation (bits 1-0 with four pages) | must (the page bits), should (bits 1-0 with four pages) | VALIDATE 'AX=1013/101A colour paging' fail 1 (sixteen pages, page 3) |
| B1013-3 | After a mode set: four pages, page 0 (AR10 bit 7 = 0, AR14 = 00h in every standard mode) | Ferraro Table 9.6, Attribute Controller Registers (printed p305): AR10 bit 7 clear and AR14 = 00h in the listed standard modes | must | emu t_vga_registers (AR10, AR14); VALIDATE 'Mode nnh' lines fail 1 |
| B1013-4 | Not valid in mode 13h, where the 8-bit pixel value addresses the DAC; what a BIOS does there is not stated | RBIL INT 10/AX=1013h note; VGADOC VGABIOS.TXT (AX=1013h) | note | not checked |

### AX=1015h: read one DAC colour register

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1015-1 | BX = entry (pass BH = 00h, see "Sources disagree"); returns DH = red, CH = green, CL = blue, each 0-63 (bits 7-6 zero) | Ferraro 11.11.4; RBIL INT 10/AX=1015h; VGADOC VGAREGS.TXT (3C9h) | must | VALIDATE 'AX=1010/1015, 1012/1017 DAC' fail 1; VALIDATE 'AH=12 BL=31 default palette loading' fail 2, 4 |
| B1015-2 | AX, BX and DL come back unchanged on most BIOSes, but some destroy AX (Tseng ET4000 8.00n returns AX=00C9h): a caller does not rely on AX | RBIL INT 10/AX=1015h | note | not checked |

### AX=1017h: read a block of DAC colour registers

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1017-1 | BX = first entry, CX = number of entries, ES:DX -> buffer of 3 x CX bytes, which gets red, green, blue (0-63 each) of entries BX to BX+CX-1. Only those bytes are written; ES, DX, BX and CX are not changed | Ferraro 11.11.5; RBIL INT 10/AX=1017h | must | VALIDATE 'AX=1010/1015, 1012/1017 DAC' fail 2 |
| B1017-2 | Any start, and a block that runs past entry FFh wraps: triple k of the buffer gets entry (BX + k) AND FFh, for k = 0 to CX - 1 in order, so with CX above 256 the entries repeat (BX = F0h, CX = 32 gives F0h-FFh, then 00h-0Fh; BX = 0, CX = 257 gives 00h-FFh, then 00h again). CX = 0: nothing is written and nothing changes | Ferraro 11.11.5; VGADOC VGAREGS.TXT (3C7h: the read index is 8 bits wide and steps after three reads); black-box observation (the wrap and CX above 256: ten vendor BIOSes for the Trio64 family); project design choice (CX = 0: those BIOSes take it as 65536 entries, 196608 bytes written into the 64 KB segment of ES, which no program can rely on); decision DAC-WRAP-2 | should | not checked |

### AX=1018h, AX=1019h: PEL mask

Undocumented in IBM's references, but in RBIL and VGADOC and used by programs.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1018-1 | AX=1018h: BL is written to the PEL mask, port 3C6h, which is ANDed with every pixel's DAC index | RBIL INT 10/AX=1018h; VGADOC VGABIOS.TXT, VGAREGS.TXT (3C6h) | should | VALIDATE 'AX=1018/1019 PEL mask' fail 1 (0Fh), 4 (FFh) |
| B1018-2 | The BIOS initialises the PEL mask to FFh; a mask set with AX=1018h stays until the BIOS sets it again | Ferraro 10.7.5; VGADOC VGAREGS.TXT (3C6h: "should be set to FFh") | should | not checked |
| B1019-1 | AX=1019h: returns BL = the PEL mask read from 3C6h | RBIL INT 10/AX=1019h; VGADOC VGABIOS.TXT | should | VALIDATE 'AX=1018/1019 PEL mask' fail 2 |

### AX=101Ah: read the colour paging state

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B101A-1 | Returns BL = paging mode (AR10 bit 7: 00h four pages of 64, 01h sixteen pages of 16) and BH = current page (AR14 bits 3-2 with four pages, AR14 bits 3-0 with sixteen) | Ferraro 11.11.6, 10.6.3; RBIL INT 10/AX=101Ah | must | VALIDATE 'AX=1013/101A colour paging' fail 1 (BX = 0301h after AX=1013h BX=0100h and 0301h; BX = FFFFh on entry, so a call that does nothing fails) |
| B101A-2 | The result follows the registers, so it also reflects AR10 and AR14 written by AX=1000h (BL=10h, 14h) or by a program | Ferraro 11.11.6 (the paging mode "is determined by" the IPS field) | should | not checked |

### AX=101Bh: sum DAC colour registers to grey

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B101B-1 | BX = first entry, CX = number of entries: red, green and blue of each entry BX to BX+CX-1 are replaced by one grey value G. Other entries and all registers are not changed | Ferraro 11.11.7; RBIL INT 10/AX=101Bh | must | VALIDATE 'AX=101B grey summing vs IBM' (all 256 entries of the mode 13h table) |
| B101B-2 | G = 0.30 x red + 0.59 x green + 0.11 x blue of the entry's 6-bit values, within 1 of (30 R + 59 G + 11 B + 50) / 100; G is 0-63, and an entry that is already grey keeps its value (the weights sum to 1) | Ferraro 11.11.7 (Equation 11.1), 11.13.6 (Equation 11.6); the tolerance of 1 is the project's permitted numerical tolerance | must | VALIDATE 'AX=101B grey summing vs IBM' fail 1 (every entry within 1 of the formula applied to IBM's default table; wrong once only: warn 2/4) |
| B101B-3 | Any start, and a block that runs past entry FFh wraps: entries (BX + k) AND FFh are summed for k = 0 to CX - 1 (BX = F0h, CX = 32 sums F0h-FFh and 00h-0Fh). With CX above 256 an entry is summed again, which keeps the grey value it got (B101B-2). CX = 0: nothing changes | Ferraro 11.11.7 ("any number of Color Registers, up to the maximum of 256 ... beginning at any Color Register index"); black-box observation (the wrap and CX above 256: ten vendor BIOSes for the Trio64 family); project design choice (CX = 0: those BIOSes take it as 65536 entries, which sums every entry); decision DAC-WRAP-2 | should | not checked |

### Open questions

Open questions about externally observable behaviour. These are not requirements. Any answer proposed
for the clean specification must state its source and pass leak review.

AH=0Bh:

1. BH=00h with BL bits 7-5 not zero: are they ignored, or do they reach 0040:0066h (BL bit 5 then
   changing the palette bit)?
2. BH=00h with BL bit 3 set: does the attribute register value keep bit 3 as well as getting the
   intensity in bit 4 (BL=08h giving 18h), or only bit 4 (10h)?
3. BH=00h in modes 0Dh-13h: which of AR00, AR01-03 and AR11 change? Does the call also rewrite AR01-03
   with CGA palette colours in the planar and 256-colour modes?
4. BH=00h in mode 06h: does BL set the background (AR00), as in modes 04h/05h, or the foreground
   (AR01), as the CGA colour select register does in 640x200?
5. BH=00h in text modes: does BL bit 4 change anything besides 0040:0066h (for example AR10 bit 3, as
   the CGA's intense background bit would)?
6. BH=01h in text modes 00h-03h and in mode 07h: are AR01-03 changed, and is 0040:0066h bit 5 updated?
7. BH=01h in modes 06h and 0Dh-13h: are AR01-03 rewritten (in mode 06h that changes the foreground
   colour, which is AR01-0Fh = 17h after the mode set)?
8. BH=01h with BL other than 00h/01h: is only bit 0 used? BH other than 00h/01h: ignored, or treated
   like 01h?
9. Does AH=0Bh store what it writes in the dynamic save area, and the border at offset 10h or 11h?

AH=10h:

10. What externally observable attribute-controller index, palette-address-source and flip-flop state
    does each subfunction leave, and does software rely on any of it?
11. Do AH=0Bh and AX=1000h-1003h wait for the vertical retrace before writing (up to one frame per
    call)?
12. **[Answered by B10-13: the screen off during the transfer, SR01 bit 5 then as the caller had it;
    decision DAC-BLANK]** Do AX=1012h, 1017h and 101Bh blank the screen while they run, and if so,
    do they leave SR01 bit 5 (screen off) as the caller had it, or always cleared (turning on a
    screen that AH=12h BL=36h AL=01h had turned off)?
13. AX=1000h and AX=1002h in mode 13h: refused, or carried out?
14. AX=1000h with BL=10h-14h: is the dynamic save area written, and at which offset (BL=10h at offset
    10h would overwrite the saved overscan)? BL=11h: offset 10h or 11h?
15. AX=1000h and AX=1007h with BL = 15h-FFh: what is written or returned?
16. AX=1003h with BL other than 00h/01h: only bit 0 used? Does it update 0040:0065h bit 5? Does it
    act in graphics modes too?
17. **[Answered by B10-14: BH is ignored; decision DAC-BH]** AX=1010h, 1012h, 1015h, 1017h, 101Bh
    with BH not zero (BX > FFh): is BH ignored?
18. **[Answered by B1012-2, B1017-2 and B101B-3: CX = 0 changes nothing, the transfer wraps to entry
    00h; decisions DAC-WRAP and DAC-WRAP-2]** AX=1012h, 1017h, 101Bh with CX = 0: nothing, or 65536
    entries (the whole table 256 times)? With CX > 256, or BX+CX > 256: does the transfer continue
    at entry 00h?
19. **[Answered by B10-15: summed to grey; decision DAC-MONO]** AX=1010h and AX=1012h with
    0040:0089h bit 2 (monochrome display) set and bit 1 clear: are the values summed to grey?
20. AX=1019h: is BH returned as given, or as 00h?
21. AX=1013h with BL other than 00h/01h; with BL=00h and BH above 01h (only bit 0 used?); with BL=01h
    and a page above 3 in four-page mode (masked to 2 bits?); and in mode 13h: what happens?
22. Does the result remain within the publicly stated tolerance of B101B-2 for every input colour, and
    is any stricter rounding requirement established by a public source or compatibility need?
23. A mode set with default palette loading disabled (AH=12h BL=31h AL=01h): is the dynamic save area
    still filled, and is the PEL mask still set to FFh?
24. AH=10h with 0040:0087h bit 3 set (video system inactive): does any subfunction act?
25. **[Answered by B10-2: every subfunction keeps AX; black-box observation, ten vendor BIOSes for
    the Trio64 family, all 16 supported subfunctions; decision DAC-AX]** Do all subfunctions keep AX
    (AX=1015h in particular, see B1015-2)?

### Sources disagree

1. Ferraro 11.10.2 calls the overscan register "Attribute Register 10 hex"; it is 11h (Ferraro
   10.6.4, RBIL #00017, VGADOC VGAREGS.TXT). The rules use 11h.
2. The save area offset of the border: RBIL #M0045 and VGADOC put the overscan at offset 10h, and
   both say IBM's original VGA BIOS writes the AX=1001h border at 11h. The rules follow 10h (B10-5)
   and list IBM's offset as a note (B10-6).
3. AX=1015h input: Ferraro gives BX, RBIL and VGADOC give BL. B1015-1 follows Ferraro and asks callers
   for BH=00h, which works either way (open question 17).
4. AX=1017h: Ferraro lists ES:DX under "Output Parameters" and calls BX/CX "Color Register to set";
   RBIL and VGADOC give ES:DX as an input buffer. The rule follows RBIL.
5. AX=101Bh: Ferraro's Listing 11.1 truncates the grey value (a C conversion to unsigned char) and
   loops from start_reg to number_regs inclusive, a wrong count; whether IBM rounds or truncates is not
   established by a public source. B101B-2 follows Ferraro 11.11.7 Equation 11.1 with a tolerance of 1
   (the project's permitted numerical tolerance), which covers truncation and rounding, and the count
   of Ferraro's text and RBIL.
6. AX=1013h in mode 13h: RBIL and VGADOC say the call is not valid there; Ferraro says nothing. B1013-4
   is a note (open question 21).
7. AH=0Bh: Ferraro 11.8 limits it to modes 4 and 5 (mode 6 in some implementations) and says to use it
   only in an EGA mode; RBIL documents BH=00h for text modes (border only) and notes that newer cards
   support BH=01h in many or all graphics modes. The rules follow RBIL for text modes (B0B-3) and IBM
   mode 04h for the graphics side, and leave the other graphics modes as a note (B0B-10).
8. AH=0Bh palette 0: Ferraro names colour 3 brown, RBIL "brown/yellow". Both are right: the IBM CGA
   palette shows 06h as brown and the intensified 16h as yellow. The rules give the attribute values.
9. AX=1003h state: VGADOC says there is no function to read it and points to 0040:0065h bit 5; RBIL
   adds that on the VGA AH=1Bh offset 2Dh bit 5 gives it. Both are rules (B1003-2, B1003-3).
10. AX=1018h/1019h: RBIL and VGADOC mark them undocumented, Ferraro leaves them out. They are should
    rules, not must.
11. Ferraro 10.6.3 (IPS) describes the two segmentations the wrong way round in its first paragraph
    (the "first" one, sixteen groups, is then explained with the six palette bits and C67, which is
    the four-group case); its field values (0: palette bits 5-4 give DAC bits 5-4, 1: C45 gives them)
    and Table 11.13 are consistent with RBIL. The rules follow the field values.

## Fonts, alternate select and state (AH=11h, 12h, 1Ah, 1Bh, 1Ch)

Notation: 0040:00xxh is the BIOS data area, 0000:00xxh an interrupt vector. "Text modes" are 00h-03h
and 07h; "200/350/400 lines" is the scan line count chosen with AH=12h BL=30h for the next text mode
set. Project design choice: a register not named as an output is returned as the caller gave it, except
where a rule explicitly specifies otherwise (the general rule of this document). Rules about the font tables and the static functionality table are `TAB-` rules at
the end of this section.

### AX=1100h-1104h: load a text font into plane 2 (no recalculation)

Load a user font (00h) or a ROM font (01h 8x14, 02h 8x8, 04h 8x16) into a character block.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1100-1 | AX=1100h: ES:BP = user table, CX = number of characters, DX = first character code, BL = block (0-7 on a VGA), BH = bytes per character (at most 32). The table holds CX glyphs of BH bytes each, one after the other. Returns nothing | RBIL INT 10/AX=1100h; Ferraro 11.12.1; VGADOC VGABIOS.TXT | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 1) |
| B1100-2 | Glyph k of the table goes to plane 2 at the block's base + (DX + k) x 32: every character has a 32-byte slot whatever its height; the first BH bytes of the slot are written | Ferraro 11.12.1 ("Display Memory Affected") | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 1: glyph 41h of block 0) |
| B1100-3 | Block n (BL) lies in plane 2 at 0K, 16K, 32K, 48K for n = 0-3 and at 8K, 24K, 40K, 56K for n = 4-7, the places character map n has for SR03 | VGADOC VGAREGS.TXT (3C4h index 3); Ferraro 11.12.1 (eight 8 KB blocks on the VGA) | must | VALIDATE and S3ROM (block 0 only) |
| B1100-4 | AX=1101h, 1102h, 1104h: BL = block; load all 256 glyphs of the ROM 8x14 (01h), 8x8 (02h) or 8x16 (04h) font, the tables AX=1130h BH=02h, 03h (with 04h) and 06h point to | RBIL AX=1101h, 1102h, 1104h; Ferraro 11.12.2, 11.12.3, 11.12.5 | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 2, 4, 8); S3ROM 'Font load 8x16 and 8x8 in plane 2' (1104h is checked through 1114h) |
| B1100-5 | For text modes only. The text in planes 0 and 1 is kept (the video buffer is not cleared), and afterwards the sequencer and graphics controller again give the mode's normal text access at B000h/B800h. RBIL, VGADOC and Ferraro describe this as "a mode set without clearing the buffer" | RBIL AX=1100h ("will cause a mode set ... without clearing the video buffer"); VGADOC VGABIOS.TXT; Ferraro 11.12.1 | should | `make 775-ref-compare` (1111h-1114h); not checked against IBM |
| B1100-6 | AL=00h-04h do not recalculate: 0040:0084h, 0040:0085h, 0040:004Ch and the CRTC keep their values (only AL=10h-14h recalculate, B1110-*) | RBIL AX=1110h ("equivalent to AX=110xh except that ..."); VGADOC VGABIOS.TXT | should | not checked |
| B1100-7 | The 8x14 font of AX=1101h is the plain 8x14 table; whether the 9x14 alternates (AX=1130h BH=05h) are applied is not settled (see "Sources disagree") | RBIL AX=1101h ("the monochrome patterns are 8x14") | note | not checked |

### AX=1103h: set block specifier

Select the character blocks used for attribute bit 3 = 0 and 1.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1103-1 | BL is written to the character map select register SR03 unchanged: bits 1-0 and 4 select the block for characters with attribute bit 3 clear, bits 3-2 and 5 the block for attribute bit 3 set. Nothing else changes; returns nothing | RBIL AX=1103h (#00020); VGADOC VGABIOS.TXT, VGAREGS.TXT; Ferraro 11.12.4 | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 40: SR03 = 05h, then 00h) |
| B1103-2 | With two different blocks selected, attribute bit 3 chooses the block and still also feeds the colour; to get 8 colours with 512 characters the caller sets the colour plane enable register (AX=1000h BL=12h BH=07h) itself; AX=1103h does not | Ferraro 11.12.4 | note | not checked |

### AX=1110h-1114h: load a text font and recalculate

As AX=1100h-1104h (same inputs, same plane 2 contents), then the screen geometry is adapted to the
new character height. Meant to be called right after a mode set, with page 0 active.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1110-1 | AX=1110h, 1111h, 1112h, 1114h load plane 2 exactly as AX=1100h, 1101h, 1102h, 1104h (B1100-1 to B1100-4) | RBIL AX=1110h; VGADOC VGABIOS.TXT; Ferraro 11.12.6-11.12.9 | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 10); S3ROM 'Font load 8x16 and 8x8 in plane 2' |
| B1110-2 | The caller has set the mode just before and page 0 is active; results are not defined otherwise | RBIL AX=1110h; Ferraro 11.12.6 | must (caller) | not checked |
| B1110-3 | 0040:0085h (word) = the new height H (BH for 1110h; 14, 8, 16 for 1111h, 1112h, 1114h) | RBIL AX=1110h ("bytes/character is recalculated"); RBIL MEM 0040:0085h | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (fail 20), 'AX=1111 font load rows/height', 'AX=1112 ...', 'AX=1114 ...' (fail 1) |
| B1110-4 | 0040:0084h = rows - 1, rows = scan lines / H rounded down, scan lines = 400, 350 or 200 as the text mode was set (mode 03h at 400 lines: 8x8 gives 49, 8x14 27, 8x16 24) | RBIL AX=1110h ("max character rows is recalculated"); Ferraro 11.12.6 (Equation 11.4) | must | VALIDATE 'AX=1111/1112/1114 font load rows/height' (fail 1), 'AX=1100-1104, 1110 text fonts' (fail 20: 0484h = 49) |
| B1110-5 | CR09 bits 4-0 (maximum scan line) = H - 1 | Ferraro 11.12.6 ("Maximum Scan Line Register"); RBIL AX=1110h (R09) | must | VALIDATE 'AX=1111/1112/1114 font load rows/height' (fail 2), 'AX=1100-1104, 1110 text fonts' (fail 20: CR09 = 7) |
| B1110-6 | Vertical display end (CR12 with CR07 bits 1 and 6) = rows x H - 1 in 350- and 400-line modes, rows x H x 2 - 1 in 200-line (double-scanned) modes: the lines left over below the last full row are not displayed | Ferraro 11.12.6 (Equations 11.2, 11.3, Overflow Register); RBIL AX=1110h (R12) | must | not checked (VALIDATE reads CR12 only for AH=12h BL=30h) |
| B1110-7 | The cursor is set to the bottom of the new cell: CR0A (cursor start) = H - 2, CR0B (cursor end) = H - 1 | Ferraro 11.12.6 (VGA values) | should | not checked |
| B1110-8 | 0040:004Ch (page length) is recalculated from the new row count: rows x columns (0040:004Ah) x 2 | Ferraro 11.12.6 (Equation 11.5); RBIL AX=1110h ("CRT buffer length is recalculated") | should | not checked |
| B1110-9 | Text in planes 0 and 1 is kept; the mode number (0040:0049h) and columns stay | RBIL AX=1110h; Ferraro 11.12.6 | must | VALIDATE 'AX=1100-1104, 1110 text fonts' (mode 03h, 50 rows after 1110h) |

### AX=1120h-1124h: graphics-mode fonts

Set the font the graphics modes use for character output (AH=09h, 0Ah, 0Eh). No video memory is
loaded: the pointer is kept in a vector.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1120-1 | AX=1120h: ES:BP = a table of 128 8x8 glyphs for character codes 80h-FFh; the BIOS stores it in the INT 1Fh vector (0000:007Ch = BP, 0000:007Eh = ES). Nothing else changes | RBIL AX=1120h; Ferraro 11.12.10, Table 9.7 | must | VALIDATE 'AX=1120-1124 graphics fonts' (fail 1) |
| B1120-2 | AX=1121h: ES:BP = user font, CX = bytes per character, BL = row specifier; AX=1122h, 1123h, 1124h: the ROM 8x14, 8x8 and 8x16 fonts (the tables of AX=1130h BH=02h, 03h, 06h) with BL. The pointer goes into the INT 43h vector (0000:010Ch offset, 0000:010Eh segment) | RBIL AX=1121h-1124h; Ferraro 11.12.11-11.12.14, Table 9.7 | must | VALIDATE 'AX=1120-1124 graphics fonts' (fail 2, 8) |
| B1121-1 | Row specifier BL: 01h 14 rows, 02h 25 rows, 03h 43 rows; 0040:0084h = rows - 1 | RBIL AX=1121h; Ferraro Tables 11.17-11.20 | must | VALIDATE 'AX=1120-1124 graphics fonts' (fail 2: BL=1-3) |
| B1121-2 | BL=00h: the row count is DL (0040:0084h = DL - 1) | RBIL AX=1121h; VGADOC VGABIOS.TXT | should | VALIDATE 'AX=1120-1124 graphics fonts' (fail 4: DL=20) |
| B1121-3 | 0040:0085h = the font height: CX for 1121h, 14, 8, 16 for 1122h, 1123h, 1124h | RBIL MEM 0040:0085h; RBIL AX=1121h (CX) | must | VALIDATE 'AX=1120-1124 graphics fonts' (fail 2, 8) |
| B1121-4 | Neither the CRTC nor video memory changes: these calls only record a pointer and the row count. They are meant to be called right after a graphics mode set; results at other times are not defined | RBIL AX=1120h-1124h ("results are unpredictable at other times"); Ferraro 11.12.10-11.12.14 (no registers affected) | should | not checked |

### AX=1130h: get font information

Return a font pointer and the current text geometry.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1130-1 | BH = pointer specifier; returns ES:BP: 00h the INT 1Fh vector (0000:007Ch), 01h the INT 43h vector (0000:010Ch), 02h ROM 8x14 font, 03h ROM 8x8 font (characters 00h-7Fh), 04h ROM 8x8 font characters 80h-FFh, 05h ROM 9x14 alternate table, 06h ROM 8x16 font, 07h ROM 9x16 alternate table | RBIL AX=1130h; VGADOC VGABIOS.TXT; Ferraro 11.12.15, Table 11.21 | must | VALIDATE 'AX=1130 BH=3 8x8 font', 'AX=1130 BH=4 8x8 upper half', 'AX=1130 BH=6 8x16 font', 'AX=1130 BH=2 8x14 font' (WARN 01: 8x16 table, no 8x14 font), 'AX=1130 BH=1 INT43 in mode 13' |
| B1130-2 | For BH=00h and 01h the pointer is the vector's current content, whatever set it (AX=1120h-1124h, a mode set, a program) | RBIL AX=1130h; Ferraro 11.12.15 | must | VALIDATE 'AX=1130 BH=1 INT43 in mode 13', 'AX=1120-1124 graphics fonts' |
| B1130-3 | CX = 0040:0085h, the height of the font on the screen now, not that of the requested font | RBIL AX=1130h ("not the requested font!") | must | VALIDATE 'AX=1130 BH=3 8x8 font' (fail 1: CX = 16 in mode 03h) |
| B1130-4 | DL = 0040:0084h, the highest row number (rows - 1). The IBM EGA returned the row count instead; a VGA BIOS returns rows - 1 | RBIL AX=1130h (BUG note); VGADOC VGABIOS.TXT; Ferraro 11.12.15 | must | VALIDATE 'AX=1130 BH=3 8x8 font' (fail 1: DL = 24) |
| B1130-5 | The ROM pointers (BH=02h-07h) are the same on every call and in every mode | Ferraro 11.12.15 (pointers into the BIOS ROM) | should | VALIDATE (the font tests compare pointers between calls) |

### AH=11h: other AL values

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B11-1 | Public supported AL values: 00h-04h, 10h-12h, 14h, 20h-24h and 30h (RBIL, Ferraro). Other AL values have no public failure-state contract. Project choice for unsupported AL: change nothing (registers, BIOS data, video memory, video registers) | RBIL INT 10/AH=11h entries (supported list); Ferraro 11.12; project design choice (unsupported no-op) | should | emu t_errors (AL = 05h, 06h, 0Fh, 13h, 15h, 1Fh, 25h, 2Fh, 31h, 40h) |

### AH=12h BL=10h: get EGA information

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.10-1 | Returns BH = 00h when the colour CRTC address (3Dxh) is in use, 01h when the mono address (3Bxh) is; BH is always changed (callers test for an EGA or later by calling with BH = FFh) | RBIL AH=12h/BL=10h; Ferraro 11.13.1 | must | VALIDATE 'AH=12 BL=10 EGA info' (BX = 0003h in mode 03h) |
| B12.10-2 | BL = memory code from 0040:0087h bits 6-5: 00h 64 KB, 01h 128 KB, 02h 192 KB, 03h 256 KB; a VGA returns 03h | RBIL AH=12h/BL=10h, MEM 0040:0087h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=12 BL=10 EGA info' |
| B12.10-3 | CH = feature connector bits (0040:0088h bits 7-4 moved to bits 3-0), CL = configuration switches (0040:0088h bits 3-0) | RBIL AH=12h/BL=10h (#00022, #00023), MEM 0040:0088h; VGADOC VGABIOS.TXT | should | `make 775-ref-compare` does not call it; not checked |
| B12.10-4 | Some BIOSes change AH on this call; a caller cannot rely on AH | RBIL AH=12h/BL=10h ("AH destroyed ... Tseng") | note | not checked |

### AH=12h BL=20h: select alternate print screen

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.20-1 | Sets the INT 05h vector (0000:0014h) to a print-screen routine in the video BIOS that prints the number of rows the screen has (0040:0084h + 1), not only 25 | RBIL AH=12h/BL=20h; VGADOC VGABIOS.TXT | should | VALIDATE 'AH=12 BL=20 alternate print screen' (WARN 1 when INT 05h does not point into the video BIOS segment); emu int10.prtsc (25 and 50 rows printed) |
| B12.20-2 | The routine keeps the print-screen status in 0050:0000h: 01h while printing, 00h when done, FFh after an error | RBIL MEM 0050:0000h; Ferraro 11.13.2, Table 11.22 | should | emu int10.prtsc (00h after a print, FFh after a printer timeout) |
| B12.20-3 | Some adapters disable print-screen instead of enhancing it | RBIL AH=12h/BL=20h | note | not checked |

### AH=12h BL=30h: select scan lines for text modes

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.30-1 | AL = 00h 200, 01h 350, 02h 400 scan lines; returns AL = 12h. Takes effect at the next mode set of a text mode (00h-03h, 07h); the current screen and the graphics modes do not change | RBIL AH=12h/BL=30h; VGADOC VGABIOS.TXT; Ferraro 11.13.3 | must | VALIDATE 'AH=12 BL=30 350 / 400 scan lines' (fail 1 AL, 2 350 lines, 4 400 lines); VALIDATE 'Mode xxh 350' lines; emu t_mono (mode 07h at 350 lines) |
| B12.30-2 | After AL=01h, mode 03h has 350 displayed lines (vertical display end 349) and 0040:0085h = 14; after AL=02h, 400 lines and 16 | IBM (VGATEST: the 350-line entries of its shipped CRTC tables); Ferraro 11.13.3 | must | VALIDATE 'AH=12 BL=30 350 / 400 scan lines'; emu t_vga_registers |
| B12.30-3 | The choice is kept in the BIOS data area: 0040:0089h bits 7 and 4 = 00b 350, 01b 400, 10b 200 lines; for 350 and 200 lines the switch nibble 0040:0088h bits 3-0 says EGA (3h or 9h: 350) or CGA emulation (any other: 200) | RBIL MEM 0040:0088h, 0040:0089h (#M0025, #M0027); VGADOC VGABIOS.TXT | should | not checked |
| B12.30-4 | 200 lines cannot be used for mode 07h | Ferraro 11.13.3 | note | not checked |

### AH=12h BL=31h: default palette loading on mode set

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.31-1 | AL = 00h enable, 01h disable; returns AL = 12h. Kept in 0040:0089h bit 3 (1 = loading disabled) | RBIL AH=12h/BL=31h, MEM 0040:0089h; VGADOC VGABIOS.TXT; Ferraro 11.13.4 | must | VALIDATE 'AH=12 BL=31 default palette loading' (fail 1) |
| B12.31-2 | While disabled, a mode set leaves the palette registers (AR00-0Fh), the overscan register and the DAC unchanged; enabled again, the next mode set loads the defaults | Ferraro 11.13.4; RBIL AH=12h/BL=31h | must | VALIDATE 'AH=12 BL=31 default palette loading' (fail 2, 4: DAC entry 1 in mode 03h) |

### AH=12h BL=32h: video enable/disable

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.32-1 | AL = 00h enable, 01h disable CPU access to the video memory and the I/O registers (the video subsystem enable, 3C3h or 46E8h); returns AL = 12h | RBIL AH=12h/BL=32h; VGADOC VGABIOS.TXT; Ferraro 11.13.5; Ferraro 3.1.1 and Figure 3.1 "Wake-up Registers" (3C3h, 46E8h) | should | VALIDATE 'AH=12 BL=32 video disable/enable' (fail 1: AL = 12h both ways, CR01 unchanged after enable) |
| B12.32-2 | Disable then enable gives the same video state as before | Ferraro 11.13.5 | must | VALIDATE 'AH=12 BL=32 video disable/enable' |

### AH=12h BL=33h: grey-scale summing

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.33-1 | AL = 00h enable, 01h disable; returns AL = 12h. Kept in 0040:0089h bit 1 (1 = enabled) | RBIL AH=12h/BL=33h, MEM 0040:0089h; VGADOC VGABIOS.TXT; Ferraro 11.13.6 | must | VALIDATE 'AH=12 BL=33 grey summing on mode set' (fail 1) |
| B12.33-2 | No colour register changes at the call. While enabled, every later mode set and every DAC load through the BIOS writes grey = 0.30 R + 0.59 G + 0.11 B into all three components; disabled again, a mode set loads the colours | Ferraro 11.13.6 (Equation 11.6); IBM (VGATEST grey summing formula) | must | VALIDATE 'AH=12 BL=33 grey summing on mode set' (fail 2: mode 13h entry 1 within 1 of the formula, 4: colour back after disable) |

### AH=12h BL=34h: cursor emulation

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.34-1 | AL = 00h enable, 01h disable cursor emulation (AH=01h cursor shapes given for an 8-line cell are scaled to the character height); returns AL = 12h. Kept in 0040:0087h bit 0 (1 = disabled) | RBIL AH=12h/BL=34h, MEM 0040:0087h; VGADOC VGABIOS.TXT; Ferraro 11.13.7 | must | `make 775-ref-compare` (AX=1200h BL=34h); not checked against IBM |

### AH=12h BL=35h: display switch

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.35-1 | AL = 00h initial adapter video off, 01h initial planar video on, 02h switch active video off, 03h switch inactive video on; ES:DX = a 128-byte buffer in which the BIOS saves or from which it restores the switched video state; returns AL = 12h when supported | RBIL AH=12h/BL=35h; VGADOC VGABIOS.TXT; Ferraro 11.13.8 | should | emu t_display_switch (AL=02h: AL = 12h and the buffer written; on the card AL=02h turns the video off, so not run there) |
| B12.35-2 | The BIOS writes no more than 128 bytes at ES:DX | RBIL AH=12h/BL=35h; Ferraro 11.13.8 | must | not checked (t_display_switch fills exactly 128 bytes) |
| B12.35-3 | Switching between two adapters only matters where both decode the same addresses (a planar video and an adapter); a single-card system rarely uses it | Ferraro 11.13.8 | note | not checked |
| B12.35-4 | On a card in a system without planar video: AL = 01h and AL = 80h have nothing to switch; they return AL other than 12h and change no register, BIOS data, vector or video memory (project design choice, as B12-1's unsupported no-op). AL = 00h and 02h switch the card's video off through the video subsystem enable (46E8h bit 3 = 0 on the Trio64), AL = 03h on through the same bit; restoring with AL = 03h the state that AL = 00h or 02h saved, the BIOS data included, is a valid choice. No public source gives what AL = 03h must give back beyond the switch, and no program of milestones 1-6 calls BL=35h | RBIL AH=12h/BL=35h; Ferraro 11.13.8, 3.x (3C3h, 46E8h); T32/64 14.6 (46E8h bit 3); project design choice; Q-2026-11-23-6 | should | emu t_display_switch |

### AH=12h BL=36h: video screen on/off

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12.36-1 | AL = 00h screen on (SR01 bit 5 = 0), 01h screen off (SR01 bit 5 = 1); returns AL = 12h. Video memory, the mode and the other registers are kept | Ferraro 11.13.9 ("Screen Off (SO) field of the Clocking Mode Register"); RBIL AH=12h/BL=36h; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=12 BL=36 screen off/on (SR01.5)' (fail 1) |
| B12.36-2 | With the screen off, the screen shows a single colour; RBIL says the colour of DAC entry 0, so a blank screen needs DAC 0 black | RBIL AH=12h/BL=36h | note | not checked |

### AH=12h: other BL values

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B12-1 | The standard VGA functions BL=30h-36h return AL=12h when supported; BL=10h and BL=20h have the outputs specified by B12.10-1 through B12.10-4 and B12.20-1 through B12.20-3. Project design choice for a BL value this implementation does not support: leave every register and all BIOS data, video memory and video-register state unchanged. Consequently an unsupported call entered with AL=12h also returns AL=12h; callers must not use that value alone as proof of support for an invalid input. | RBIL INT 10/AH=12h/BL=10h,20h,30h-36h; Ferraro 11.13.3-11.13.9; project design choice (unsupported no-op) | should | emu t_errors (BL = 00h, 0Fh, 11h, 1Fh, 21h, 2Fh, 37h, 3Fh, 40h, FFh) |

### AX=1A00h, 1A01h: display combination code

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1A00-1 | AX=1A00h returns AL = 1Ah, BL = active display code, BH = alternate display code | RBIL AX=1A00h; VGADOC VGABIOS.TXT; Ferraro 11.15.1 | must | VALIDATE 'AH=1A display combination code' (BX = 0008h on a colour VGA alone) |
| B1A00-2 | Codes: 00h no display, 01h MDA with mono display, 02h CGA with colour display, 04h EGA colour, 05h EGA mono, 06h PGA, 07h VGA with analog mono display, 08h VGA with analog colour display, 0Ah-0Ch MCGA, FFh unknown; 03h and 09h reserved | RBIL #00039, #M0040; VGADOC VGABIOS.TXT | must | VALIDATE 'AH=1A display combination code' |
| B1A00-3 | The pair comes from the display combination code table (save pointer table 0040:00A8h -> secondary save pointer table, offset 02h -> DCC table: byte 00h number of entries, 04h onward one byte pair per entry), entry number 0040:008Ah | RBIL MEM 0040:008Ah, MEM 0040:00A8h (#M0037, #M0038, #M0039) | should | emu t_mono (every pair of the table) |
| B1A01-1 | AX=1A01h: BL = active, BH = alternate display code; returns AL = 1Ah. The BIOS records the combination: 0040:008Ah = the number of the table entry that holds the pair, so that AX=1A00h returns it. A pair that is not in the table also returns AL = 1Ah, and nothing is recorded: 0040:008Ah keeps its value, so AX=1A00h still returns the pair before the call (for example BX = 0801h after BX = 0108h leaves 0108h; answers open question 20; decision DCC-IBM) | RBIL AX=1A01h, MEM 0040:008Ah; VGADOC VGABIOS.TXT; Ferraro 11.15.1; black-box observation (a pair absent from the table) | must (a pair in the table), should (a pair absent from it) | VALIDATE 'AH=1A display combination code' (AL = 1Ah); emu t_mono (read back, 0040:008Ah) |
| B1A-1 | Supported inputs are AL=00h (query) and AL=01h (set); success returns AL=1Ah. Project design choice for unsupported inputs AL=02h-FFh: leave every register and all BIOS data, video memory and video-register state unchanged. This includes input AL=1Ah, so a returned AL=1Ah does not by itself prove support when the input was invalid. | RBIL INT 10/AX=1A00h and AX=1A01h; project design choice (unsupported no-op) | should | emu t_errors (AX=1A02h, 1AFFh) |
| B1A-2 | AX=1A00h is the usual VGA presence test; a VGA BIOS supports it | RBIL AX=1A00h | must | VALIDATE 'AH=1A display combination code' |

### AH=1Bh: functionality/state information

Fill a 64-byte buffer with the current state and a pointer to the static functionality table.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1B-1 | BX = 0000h (implementation type), ES:DI = 64-byte buffer; returns AL = 1Bh and the buffer filled. Exactly 64 bytes are written | RBIL AH=1Bh; VGADOC VGABIOS.TXT; Ferraro 11.15.2 | must | VALIDATE 'AH=1B static functionality table' (AL), 'Mode xxh' lines (fail 2) |
| B1B-2 | Offset 00h: far pointer (offset, then segment) to the static functionality table (TAB-1) | RBIL #00040; VGADOC; Ferraro Table 9.10 | must | VALIDATE 'AH=1B static functionality table' |
| B1B-3 | Offsets 04h-21h: the BIOS data 0040:0049h-0066h in the same order: mode, columns (word), page length (word), page start (word), cursor positions of pages 0-7 (8 words), cursor type (word), active page, CRTC address (word), the 3x8h and 3x9h settings | RBIL #00040; VGADOC VGABIOS.TXT (state table and Memory list); Ferraro Table 9.10 | must | VALIDATE 'Mode xxh' lines (fail 2, against IBM for modes 00h-06h, 0Dh-13h and the 350-line text modes); emu t_vga_registers |
| B1B-4 | Offset 22h: number of character rows (0040:0084h + 1), 25 in mode 03h | IBM (VGATEST); VGADOC VGABIOS.TXT; Ferraro Table 9.10 note 2 | must | VALIDATE 'Mode xxh' lines (fail 2; WARN 1 for mode 10h with the 8x16 font) |
| B1B-5 | Offset 23h: character height (word, 0040:0085h) | RBIL #00040; IBM (VGATEST) | must | VALIDATE 'Mode xxh' lines (fail 2) |
| B1B-6 | Offsets 25h, 26h: active and alternate display codes, as AX=1A00h returns in BL and BH (08h and 00h for a colour VGA alone) | RBIL #00040; Ferraro Table 9.10; IBM (VGATEST) | must | VALIDATE 'Mode xxh' lines (fail 2); emu t_vga_registers skips 26h |
| B1B-7 | Offset 27h: colours of the mode (word): 16 in 00h-03h, 0Dh, 0Eh, 10h, 12h; 4 in 04h, 05h; 2 in 06h, 11h; 256 in 13h; 0 (monochrome) in 07h and 0Fh | IBM (VGATEST) (all but 07h, 0Fh); Ferraro Table 9.15 (07h, 0Fh); RBIL #00040 ("0000h = mono") | must | VALIDATE 'Mode xxh' lines (fail 2) |
| B1B-8 | Offset 29h: display pages of the mode: 8 in 00h-03h, 07h, 0Dh; 4 in 0Eh; 2 in 0Fh, 10h; 1 in 04h-06h, 11h-13h | IBM (VGATEST); Ferraro Table 9.15 (07h, 0Fh) | must | VALIDATE 'Mode xxh' lines (fail 2) |
| B1B-9 | Offset 2Ah: scan line code 00h 200, 01h 350, 02h 400, 03h 480. Text modes at 400 lines 02h, at 350 lines 01h; 04h-06h, 0Dh, 0Eh, 13h 00h; 0Fh, 10h 01h; 11h, 12h 03h | IBM (VGATEST); RBIL #00040; Ferraro Table 9.11 | must | VALIDATE 'Mode xxh' lines (fail 2) |
| B1B-10 | Offsets 2Bh, 2Ch: the character blocks of SR03: 2Bh the block for attribute bit 3 clear (SR03 bits 4, 1, 0), 2Ch the block for attribute bit 3 set (SR03 bits 5, 3, 2); both 00h after a mode set | RBIL AX=1100h note ("offsets 2Bh and 2Ch"), #00020, #00040; IBM (VGATEST: 00h) | should | VALIDATE 'Mode xxh' lines (fail 2, only the 00h of a fresh mode) |
| B1B-11 | Offset 2Dh, miscellaneous flags: bits 3-0 = 0040:0089h bits 3-0 (0 all modes on all displays / VGA active, 1 grey summing on, 2 mono display, 3 default palette loading disabled); bit 5 = 1 when attribute bit 7 means blink (AR10 bit 3), 0 for background intensity; bits 7-6 = 0. IBM: 21h (text) and 01h (graphics) with bit 4 masked | RBIL #00041; VGADOC VGABIOS.TXT (0040:0089h); IBM (VGATEST) | must | VALIDATE 'Mode xxh' lines (fail 2, bit 4 ignored); emu t_vga_registers skips 2Dh |
| B1B-12 | Offset 2Dh bit 4 = cursor emulation enabled (0040:0087h bit 0 clear) by RBIL and VGADOC. **Verified from the shipped VGATEST table** (DSTATE.COL, the text-mode state blocks: offset 2Dh = 21h, bit 4 = 0, with emulation enabled — the allowlisted SimTel distribution, 8 November 2026), contrary to the bit's definition; programs must not depend on the bit | RBIL #00041; VGADOC VGABIOS.TXT; VGATEST DSTATE.COL (allowlisted distribution, verified 8 November 2026) | note | VALIDATE 'Mode xxh' lines ignore it |
| B1B-13 | Offsets 2Eh-30h: 00h. Offset 31h: memory code as AH=12h BL=10h (0040:0087h bits 6-5; 03h = 256 KB on a VGA). Offsets 33h-3Fh: 00h on a VGA without flat panel (RBIL defines 33h for flat-panel PS/2 systems) | RBIL #00040, #00044; VGADOC VGABIOS.TXT; IBM (VGATEST: 31h = 03h) | must | VALIDATE 'Mode xxh' lines (fail 2: 2Eh-32h) |
| B1B-14 | Offset 32h, save pointer state flags: bit 0 512-character set active, 1 dynamic save area present, 2 alphanumeric font override active, 3 graphics font override active, 4 palette override active, 5 DCC override active (the save pointer table at 0040:00A8h and its secondary table); 00h with the BIOS's own tables | RBIL #00043; VGADOC VGABIOS.TXT; IBM (VGATEST: 00h) | should | VALIDATE 'Mode xxh' lines (fail 2: 00h only) |

### AH=1Ch: save/restore video state

Save the video hardware, BIOS data and DAC into a caller's buffer and restore them later.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| B1C-1 | CX selects the state classes: bit 0 video hardware, bit 1 BIOS data area, bit 2 DAC state and colour registers; bits 3-15 reserved (0). Any combination of bits 0-2 is valid. A caller gives bits 3-15 = 0; what a BIOS does when they are set is not specified, and ignoring them is a valid choice. With CX = 0 (no class), AX=1C01h and 1C02h return AL = 1Ch and save, restore and write nothing; the BX that AX=1C00h returns for CX = 0 is not specified | RBIL AH=1Ch (#00048); VGADOC VGABIOS.TXT; Ferraro 11.15.3; black-box observation (CX = 0); project design choice (bits 3-15 ignored); Q-2026-11-23-5 | must | VALIDATE 'AH=1C save/restore video state' (CX = 7) |
| B1C00-1 | AX=1C00h: returns AL = 1Ch and BX = the buffer size for the classes in CX, in 64-byte blocks | RBIL AH=1Ch; VGADOC; Ferraro 11.15.3 | must | VALIDATE 'AH=1C save/restore video state' (fail 1; the size is printed) |
| B1C00-2 | The size is large enough: AX=1C01h with the same CX writes no more than BX x 64 bytes at ES:BX. No fixed value of BX is required: programs allocate the size the call reports, and any BX for which this holds is correct | RBIL AH=1Ch ("number of 64-byte blocks needed"); project design choice (no fixed value); Q-2026-11-23-5 | must | not checked |
| B1C01-1 | AX=1C01h: ES:BX = buffer; saves the classes in CX; returns AL = 1Ch | RBIL AH=1Ch; Ferraro 11.15.3 | must | VALIDATE 'AH=1C save/restore video state' |
| B1C02-1 | AX=1C02h: ES:BX = a buffer saved before with the same CX; restores those classes; returns AL = 1Ch. After a save in one mode, a mode set and the restore, the video state is the saved one | RBIL AH=1Ch; Ferraro 11.15.3 | must | VALIDATE 'AH=1C save/restore video state' (mode 03h with cursor 5,5 and DAC entry 1 changed, mode 13h, restore: fail 2 registers, 4 mode byte, 8 DAC entry 1) |
| B1C-2 | Hardware class: the index registers of the sequencer, CRTC, graphics controller and attribute controller, feature control, SR01-SR04, CR00-CR18, AR00-AR13 (palette AR00-0Fh, then AR10-AR13), GR00-GR08, the CRTC base address (3B4h/3D4h) and the four latches; the restore puts all of them back, including the latches. The restore also puts back the miscellaneous output register: after a save in mode 07h, a mode 03h set and the restore, MISC (bit 0, the I/O address select, included) and the CRTC port are those of mode 07h | RBIL #00049; VGADOC VGABIOS.TXT; black-box observation (MISC); Q-2026-11-23-5 | must | VALIDATE 'AH=1C save/restore video state' (fail 2: 62 standard registers against IBM mode 03h) |
| B1C-3 | Hardware class layout as RBIL gives it: 00h-03h indexes (sequencer, CRTC, graphics, attribute), 04h feature control, 05h-08h SR01-SR04, 09h (see open questions), 0Ah-22h CR00-CR18, 23h-32h AR00-0Fh, 33h-36h AR10-13h, 37h-3Fh GR00-08h, 40h-41h CRTC base address, 42h-45h latches of planes 0-3. What offset 09h holds is not specified (RBIL and VGADOC name it sequencer register 0); no program may rely on it (B1C-6), and the miscellaneous output register there is a valid choice. The MISC restore is B1C-2's | RBIL #00049; VGADOC VGABIOS.TXT; Q-2026-11-23-5 | should | not checked (the buffer is used as a whole) |
| B1C-4 | BIOS data class: the restore puts back the video BIOS data the VGA BIOS owns (BDA-20): 0040:0049h-0066h (mode, columns, page data, cursor, CRTC address, mode control and palette bytes), 0084h-008Ah (rows, height, control and switch bytes, the display combination index) and the save pointer 00A8h-00ABh, the video bits 5-4 of 0040:0010h, and the INT 1Fh and INT 43h vectors (the graphics fonts, TAB-11). It does not put back the system BIOS's data inside RBIL's span 0040:0049h-00A8h: the timer count 006Ch-0070h and the keyboard buffer pointers 0080h-0083h, like 001Ah-001Dh outside it, keep the values they have at the restore | RBIL AH=1Ch note ("the 96 bytes from 0040h:0049h-00A8h"); BDA-20; black-box observation (0040:0010h bits 5-4, the INT 1Fh and INT 43h vectors); Q-2026-11-23-5 | must | VALIDATE 'AH=1C save/restore video state' (fail 4: 0040:0049h = 03h; the cursor through CR0E/CR0F) |
| B1C-5 | DAC class layout: 00h DAC read/write mode, 01h pixel address, 02h pixel mask, 03h-302h 256 colour triples, 303h colour select (AR14); the restore loads all 256 entries and these registers. After the restore the DAC is in the saved mode (3C7h bits 1-0 read as at the save); in write mode the next 3C9h write goes to the saved pixel address. In read mode, which entry the next 3C9h read returns is open (open question 29) | RBIL #00050; VGADOC VGABIOS.TXT; black-box observation (the mode and the write address after the restore); Q-2026-11-23-5 | must | VALIDATE 'AH=1C save/restore video state' (fail 8: DAC entry 1) |
| B1C-6 | Where the classes lie in the buffer, and anything else in it, is the BIOS's own: a caller keeps the buffer as an opaque block and restores with the CX it saved with | RBIL AH=1Ch (only the class formats are given) | should | not checked |
| B1C-7 | Saving may disturb the video registers; a program should restore right after saving (the saved data are correct) | RBIL AH=1Ch note ("many BIOSes corrupt the video registers when saving the state") | note | VALIDATE restores after the mode set; not checked separately |
| B1C-8 | Supported inputs are AL=00h-02h; success returns AL=1Ch. Project design choice for unsupported inputs AL=03h-FFh: leave every register and all BIOS data, video memory and video-register state unchanged. This includes input AL=1Ch, so a returned AL=1Ch does not by itself prove support when the input was invalid. | RBIL INT 10/AH=1Ch; Ferraro 11.15.3; project design choice (unsupported no-op) | should | emu t_errors (AX=1C03h: no state change) |
| B1C-9 | AX=1C00h with CX nonzero is a better VGA presence test than AX=1A00h (some EGA cards answer 1A00h) | RBIL AH=1Ch, AX=1A00h | note | not checked |

### AH=F4h and AH=F5h: the EGA Register Interface Library (not a video BIOS function)

AH=F0h-F7h and AH=FAh are the EGA Register Interface Library (RIL), a driver interface for keeping
copies of the EGA's write-only registers. RBIL names its providers: EGA.SYS, the Microsoft Mouse driver,
the OS/2 compatibility box and others; a video BIOS is not among them. Milestone 6 needs the two calls
FreeDOS 1.4's CTMOUSE makes in modes 0Dh-12h ([`fact-base/common/cleanroom/freedos-1.4.md`](cleanroom/freedos-1.4.md)
FD-19). The `-1` rows give the public interface, the `-2` rows and BFA-1 this project's choice.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| BF4-1 | Public interface: AH=F4h, read register set. CX = the number of registers (more than 1), ES:BX = a table of 4-byte records: offset 00h a word, the group index (00h CRTC, 08h sequencer, 10h graphics controller, 18h attribute controller, 20h miscellaneous output, 28h feature control, 30h and 38h the graphics position registers), 02h a byte, the register number (0 for the single registers), 03h a byte, the value. Return: the values filled in. No status is defined: no register reports success or failure, so a caller cannot tell from the return whether a RIL served the call | RBIL INT 10h AH=F4h "EGA Register Interface Library - READ REGISTER SET" and table 00224 ("the RIL is provided by EGA.SYS, the Microsoft Mouse driver, the OS/2 compatibility box, and others") | note | - |
| BF5-1 | Public interface: AH=F5h, write register set. CX = the number of registers (more than 1), ES:BX = a table of records as BF4-1. Return: nothing. No status is defined | RBIL INT 10h AH=F5h "EGA Register Interface Library - WRITE REGISTER SET", table 00224 | note | - |
| BF4-2 | The video BIOS provides no RIL. INT 10h with AH=F4h, in any mode (0Dh-12h included), returns with every register as the caller gave it (the upper halves of the 32-bit registers, DS, ES and the direction flag included) and changes nothing: no byte of the record table at ES:BX (the values are not filled in), no video register, no video memory, no BIOS data. The BIOS answers the call itself rather than passing it to the INT 42h handler (TAB-30), so the result does not depend on the system BIOS | **project design choice** (FreeDOS 1.4 CTMOUSE as shipped calls AH=F4h in modes 0Dh-12h and needs a return without side effect, [`fact-base/common/cleanroom/freedos-1.4.md`](cleanroom/freedos-1.4.md) FD-19); RBIL AH=F4h (a driver function, no status) | must (project) | emu t_errors (AH=50h-FFh in mode 03h return every register and leave the video state); not checked: AH=F4h in modes 0Dh-12h with a record table, comparing the table, the registers and the VGA registers |
| BF5-2 | AH=F5h, in any mode (0Dh-12h included), returns with every register as the caller gave it and writes no register named in the record table at ES:BX, nor any other video register, video memory or BIOS data; the BIOS answers it itself, as BF4-2 | **project design choice** (FD-19, as BF4-2); RBIL AH=F5h (a driver function, no status) | must (project) | as BF4-2 |
| BFA-1 | AH=FAh with BX = 0000h is the RIL presence check: BX = 0000h on return means no RIL is present, otherwise ES:BX points to its version (byte 0 major, byte 1 minor). The video BIOS handles AH=FAh as BF4-2 (every register kept, nothing changed), so the check reads "not present" whenever no driver has installed a RIL | RBIL INT 10h AH=FAh BX=0000h "EGA Register Interface Library - INTERROGATE DRIVER" ("BX = 0000h if RIL driver not present"); **project design choice** (the no-op) | should | emu t_errors (AH=FAh among AH=50h-FFh in mode 03h) |

### Static functionality table (the table AH=1Bh points to)

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| TAB-1 | 16 bytes: 00h-02h supported modes (one bit a mode: 00h bits 0-7 modes 00h-07h, 01h modes 08h-0Fh, 02h bits 0-3 modes 10h-13h), 03h-06h reserved, 07h text scan lines supported (bit 0 200, 1 350, 2 400), 08h character blocks available in text modes, 09h maximum active character blocks, 0Ah-0Bh miscellaneous function flags (word), 0Ch-0Dh reserved, 0Eh save pointer function flags, 0Fh reserved | RBIL #00045; VGADOC VGABIOS.TXT; Ferraro Table 9.16 | must | VALIDATE 'AH=1B static functionality table' (bytes 00h-02h and 07h) |
| TAB-2 | A VGA: 00h-02h = FFh, E0h, 0Fh (modes 00h-07h, 0Dh-0Fh, 10h-13h; no 08h-0Ch) and 07h = 07h | Ferraro Table 9.17, Table 9.18; IBM (VGATEST mode set) | must | VALIDATE 'AH=1B static functionality table' (fail 1) |
| TAB-3 | 03h-06h, 0Ch, 0Dh, 0Fh are 00h on IBM's VGA; some vendors use 03h-06h for their extended mode numbers | RBIL #00045 (IBM reserved, Tseng) | note | not checked |
| TAB-4 | 0Ah-0Bh, bit set = supported: 0 all modes on all displays, 1 grey summing, 2 font loading, 3 palette loading enable/disable, 4 cursor emulation, 5 EGA palette (AX=1000h-1003h), 6 colour palette (DAC), 7 colour register paging, 8 light pen, 9 save/restore (AH=1Ch), 10 intensity/blink (AX=1003h), 11 display combination code (AH=1Ah). A VGA: FFh, 0Eh (no light pen) | RBIL #00046; VGADOC VGABIOS.TXT; Ferraro Tables 9.17, 9.20 | should | not checked |
| TAB-5 | 08h and 09h: Ferraro's VGA example gives 2 and 8 (in that order); RBIL's field names suggest 8 blocks available and 2 active for a VGA. Programs should not depend on them | Ferraro Table 9.17; RBIL #00045 | note | not checked |
| TAB-6 | 0Eh, save pointer function flags (bit 0 512-character set, 1 dynamic save area, 2 alphanumeric font override, 3 graphics font override, 4 palette override, 5 DCC extension); Ferraro's example gives 00h | RBIL #00047; VGADOC VGABIOS.TXT; Ferraro Table 9.17 | note | not checked |
| TAB-7 | The table is static: the same contents (and pointer) whatever the mode or state | Ferraro 9.4.4 ("the values do not change during the operation of the VGA") | should | not checked |

### Font tables (AX=1130h, INT 1Fh, INT 43h)

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| TAB-8 | ROM fonts 8x8 (BH=03h), 8x14 (02h) and 8x16 (06h): one glyph of N bytes (8, 14, 16) per character, top scan line first, character c at offset c x N, bit 7 the leftmost pixel, 1 = foreground; 256 characters (the 8x8 font in two halves of 128, B1130-1) | Ferraro 11.12.1, 11.12.15; RBIL AX=1130h | must | VALIDATE 'AX=1130 BH=3 8x8 font', 'AX=1130 BH=6 8x16 font' (glyph 01h), 'AX=1130 BH=4 8x8 upper half' (glyph 80h) |
| TAB-9 | Character codes use the IBM PC CP437 mapping: code c selects glyph slot c. This specifies the code mapping only, not a glyph bitmap design. Font assets must come from the separately approved project asset package and its provenance record; this rule does not authorize copying any reference-BIOS glyph bytes. | IBM code page 437 (PC character set); Ferraro 11.12.1 (code-indexed glyph slots) | should | VALIDATE 'AX=1130 BH=3/6' (fail 2: sample CP437 slot checks), 'AX=1130 BH=4 8x8 upper half' (WARN 02 for another design, FAIL when blank) |
| TAB-10 | Alternate tables (BH=05h 9x14, 07h 9x16): entries of one byte character code followed by N glyph bytes (14 or 16); a code byte 00h ends the table. They replace the 8-dot glyphs of characters that need the ninth column in 9-dot text modes | RBIL AX=1130h (#00021); Ferraro 11.12.1 | must | not checked |
| TAB-11 | INT 1Fh (0000:007Ch) points to 128 8x8 glyphs for codes 80h-FFh, used in the CGA graphics modes 04h-06h; INT 43h (0000:010Ch) to the graphics-mode font (the 8x8 lower half or a 256-character font of 0040:0085h bytes) | Ferraro 11.12.10, 11.12.15, Table 9.7 | must | VALIDATE 'AX=1120-1124 graphics fonts', 'AX=1130 BH=1 INT43 in mode 13' |
| TAB-12 | After a mode set of 13h the INT 43h vector points to the ROM 8x8 font (the BH=03h table) | Ferraro 11.12.15; IBM (VGATEST: 0040:0085h = 8 in mode 13h) | must | VALIDATE 'AX=1130 BH=1 INT43 in mode 13' (fail 1) |

### Open questions

Open questions about externally observable behaviour. These are not requirements. Any answer proposed
for the clean specification must state its source and pass leak review.

1. Does AX=1100h-1104h (and 1110h-1114h before their recalculation) reprogram the whole mode (CRTC,
   attribute registers, DAC, cursor, BIOS data) as a mode set would, or only put back the sequencer
   and graphics registers it changed to reach plane 2?
2. Which registers does a text font load leave changed: SR02, SR04, GR04, GR05, GR06 back at the
   mode's values; is the screen blanked during the load and turned on again afterwards?
3. In each 32-byte character slot, are the bytes after the first BH left as they were or cleared?
4. AX=1100h/1110h edge cases: CX = 0 (nothing, 256, or 65536 characters?), CX above 256 or DX + CX
   above 256 (wrap within the block, stop, or write into the next block?), DX above 255, BH = 0,
   BH above 32, BL above 7 (masked to 3 bits?).
5. AX=1101h-1104h and 1111h-1114h in a graphics mode: do they load plane 2 anyway, change nothing, or
   change the BIOS data?
6. Does AX=1101h/1111h apply the 9x14 alternates in a 9-dot mode, or load the plain 8x14 font only?
7. After a recalculating font load, what public requirement determines page length, active page, page
   start and cursor state? Compare observable results with the geometry formulas in B1110-3 through
   B1110-8.
8. AX=1110h-1114h: is CR14 (underline location) changed, and to H - 1 or H? Are CR09 bits 7-5 kept?
   Are 0040:0084h, 0040:0085h and CR09 recalculated in mode 07h the same way as in mode 03h?
9. Do the undefined AL values of AH=11h (05h-0Fh, 13h, 15h-1Fh, 25h-2Fh, 31h-FFh) change nothing
   and keep AL, or does any of them act as a defined subfunction?
10. AX=1121h-1124h with BL above 03h: what row count results, and is 0040:0084h changed? Does
    AX=1121h write only the low byte of 0040:0085h (CL) or the whole word (CX)?
11. AX=1130h with BH = 08h-FFh: what comes back in ES:BP, and do CX and DL change? Are AX, BX and DH
    kept on every BH?
12. Is there a public guarantee or demonstrated software compatibility need for the two 8x8 font
    pointers to identify adjacent halves of one table? Otherwise callers must use each published
    pointer for its documented half.
13. AH=12h BL=10h and BL=20h: is AL changed (to 12h or anything else), and are all registers other
    than BX and CX kept by BL=10h?
14. AH=12h BL=30h with AL = 03h-FFh: refused (AL not 12h), or taken as one of 200/350/400? With a
    mono display active, is the switch nibble of 0040:0088h still written?
15. AH=12h BL=31h, 33h, 34h, 36h with AL = 02h-FFh: refused, or treated as 01h (any nonzero AL)?
16. AH=12h BL=32h: which register does the BIOS write (3C3h bit 0 or 46E8h bit 3), and on a card that
    cannot disable itself, does the call still return AL = 12h?
17. **[Answered by B12.35-4]** (Q-2026-11-23-6) AH=12h BL=35h: which documented buffer extent and public AL operations are defined, and what
    externally observable changes (registers, BDA, vectors) does each supported AL produce? Until a
    public layout or necessary outside observation is cited, do not assume private buffer fields or
    internal vector-swapping/calling behaviour.
18. AH=12h BL=20h: the alternate print-screen routine prints rows 0 to 0040:0084h of the active page
    with 0040:004Ah columns; does it replace codes 00h, 0Ah-0Dh by spaces, put the cursor back, and
    ignore an INT 05h while 0050:0000h = 01h?
19. How are active and alternate display codes reported for documented monochrome and colour
    configurations? What public failure contract, if any, applies when the stored table index is out
    of range?
20. **[Answered by B1A01-1: AL = 1Ah, nothing recorded; decision DCC-IBM]** What externally visible result is defined when AX=1A01h receives a display combination absent from
    the public table?
21. AH=1Bh with BX not 0000h: is the buffer written, and what is AL? What is AH on return (unchanged,
    or another value)? Does the call leave the attribute controller index (and its palette address
    source bit) and the other index registers as it found them?
22. Which public interpretation of AH=1Bh offset 2Dh bit 4 applies, given the documented disagreement
    in B1B-12, and are reserved bits zero?
23. Do the public static functionality fields accurately report the implementation's supported
    functions (TAB-4 through TAB-6)?
24. **[Answered by B1C00-2]** (Q-2026-11-23-5) For each supported state-class combination, does AX=1C00h report enough storage for a successful
    save and restore? Treat inter-class placement and any private header as opaque unless a public
    standard or demonstrated compatibility need requires them.
25. **[Answered by B1C-1 and B1C-8]** (Q-2026-11-23-5) AH=1Ch with CX = 0, or with reserved CX bits 3-15 set: is AL = 1Ch returned, and is anything
    saved, restored or written? What is AL for AX=1C03h-1CFFh?
26. **[Answered by B1C-2 and B1C-3, but for the attribute index]** (Q-2026-11-23-5) AH=1Ch hardware class offset 09h: SR00 (as RBIL and VGADOC name it) or the miscellaneous output
    register (as offset 09h of a parameter table entry is)? Are the attribute index and the palette
    address source bit restored?
27. Does saving the hardware state change caller-visible video memory or display-enable state, and is
    such a side effect required or warned about by a public source?
28. **[Answered by B1C-4]** (Q-2026-11-23-5) Which documented video BDA fields and video interrupt vectors must a BIOS-data save/restore
    preserve? Distinguish the public preservation contract from the private representation in its
    buffer.
29. **[Answered by B1C-5 for the mode and the write address; open for the read address]** (Q-2026-11-23-5) AH=1Ch restore of the DAC class: is the DAC left in the saved read or write mode with the saved
    pixel address (adjusted for the auto-increment in read mode)?
30. Are BX, CX and DX kept by AX=1C01h and 1C02h, and BX by AH=12h BL=30h-36h?

### Sources disagree

- AH=1Bh offset 22h: RBIL #00040 says "number of rows - 1"; VGADOC says "number of rows", Ferraro
  Table 9.10 note 2 says one more than the EGA's 0040:0084h, and the IBM reference data (VGATEST)
  have 19h (25) in mode 03h. The rule (B1B-4) follows IBM: rows.
- AH=1Bh offset 31h: Ferraro Table 9.13 gives 0 = 64 KB, 1 = 128 KB, 2 = 256 KB, 3 = 384 KB; RBIL,
  VGADOC and Ferraro 11.13.1 itself give 03h = 256 KB, and IBM has 03h. The rule (B1B-13) follows
  RBIL.
- AH=1Bh offset 2Dh bit 3: Ferraro Table 9.12 reads "1 = palette and colour registers loaded"; RBIL
  and VGADOC "default palette loading disabled" (0040:0089h bit 3). The rule (B1B-11) follows RBIL.
- AH=1Bh offset 2Dh bit 4: RBIL and VGADOC say "cursor emulation enabled", and Ferraro's typical
  values (Table 9.15: 31h in text, 11h in graphics) have it set; the IBM reference data have 21h and
  01h. The rule is a note (B1B-12); VALIDATE ignores the bit.
- Static functionality table 08h/09h: Ferraro Table 9.17 has 2 blocks available and 8 active, the
  reverse of what RBIL's field names suggest for a VGA. Note (TAB-5).
- Static functionality table 0Eh: Ferraro's example has 00h; RBIL defines the bits without a value.
  Note (TAB-6).
- AH=1Bh offset 33h: RBIL defines a display information byte (flat panel) and 12 reserved bytes;
  VGADOC 13 reserved bytes. Both give 00h for a VGA without flat panel (B1B-13).
- AX=1130h CX: RBIL "bytes/character of on-screen font (not the requested font!)"; Ferraro 11.12.15
  "the number of bytes per character in the selected character set"; VGADOC "bytes/character". The
  rule (B1130-3) follows RBIL.
- AX=1130h specifiers: Ferraro 11.12.10 and 11.12.11 say the AX=1120h and 1121h pointers are read
  with BH=01h, and 11.12.14 says the 8x16 pointer with BH=08h; Ferraro Table 11.21, RBIL and VGADOC
  give BH=00h INT 1Fh, 01h INT 43h, 06h 8x16. The rule (B1130-1) follows the table.
- AX=1121h-1124h with BL=00h: Ferraro 11.12.11-11.12.13 allow it on the EGA only (but Table 11.20
  lists it for 1124h); RBIL and VGADOC list it without restriction. The rule (B1121-2) follows RBIL,
  as *should*.
- AX=1121h-1124h, what changes: Ferraro names "the Graphics Mode Auxiliary Character Generator Table"
  as the host memory affected; RBIL and Ferraro's own text (11.12.11) put the pointer into the INT 43h
  vector. The rule (B1120-2) follows RBIL.
- AX=1110h-1114h cursor: RBIL and VGADOC give CR0A = H - 2 and CR0B = 0 (the EGA's values); Ferraro
  11.12.6 gives the VGA CR0A = H - 2, CR0B = H - 1. The rule (B1110-7) follows Ferraro, as *should*.
- AX=1110h-1114h CR09: RBIL and VGADOC write "R09 = bytes/char - 1 (mode 7 only)"; Ferraro sets the
  maximum scan line in every text mode. The rule (B1110-5) follows Ferraro; VALIDATE checks it in
  mode 03h.
- AX=1110h-1114h CR14: RBIL and VGADOC give R14 = bytes/char ("BUG: should be 1 less"); Ferraro does
  not mention CR14. No rule; open question 8.
- AX=1101h: Ferraro 11.12.2 calls it the 9x14 monochrome set (the 8x14 font with the 9x14
  supplement); RBIL says the patterns are 8x14. The rule (B1100-4, B1100-7) follows RBIL; open
  question 6.
- AH=12h BL=20h: Ferraro 11.13.2 says the programmer supplies the print handler and loads INT 05h;
  RBIL and VGADOC say the call installs the video BIOS's own routine. The rule (B12.20-1) follows
  RBIL.
- Print-screen status: Ferraro 11.13.2 puts it at 500h, Ferraro 9.3.2 at 0000:0100; RBIL at
  0050:0000h (= 0000:0500h). The rule (B12.20-2) follows RBIL.
- AH=12h BL=30h: Ferraro 11.13.3 lists the miscellaneous output register as affected; RBIL (and
  Ferraro's own text) say the choice takes effect at the next mode set. The rule (B12.30-1) follows
  RBIL.
- AH=12h BL=35h buffer: RBIL uses ES:DX for AL=00h-03h, VGADOC for AL=00h, 02h, 03h, Ferraro 11.13.8
  for AL=00h and 01h (and none for 03h). The rule (B12.35-1) follows RBIL; open question 17.
- Display combination codes: Ferraro Table 11.26 lists codes 0 and 1 as the MDA (0 with no monitor);
  RBIL, VGADOC and Ferraro Table 9.21 have 00h = no display. The rule (B1A00-2) follows RBIL.
- AH=1Ch hardware state: RBIL and VGADOC write "0Ah 25 BYTEs CRTC registers 0-8", an evident misprint
  for CR00-CR18 (25 bytes, the next field at 23h); both name offset 09h "sequencer register 0" (open
  question 26). Ferraro gives no layout. B1C-2 and B1C-3 read the CRTC field as CR00-CR18.
- AH=1Ch BIOS data class: RBIL says "the 96 bytes from 0040h:0049h-00A8h"; no other source gives its
  contents. B1C-4 states only what the tests can check (open question 28, answered by B1C-4).
