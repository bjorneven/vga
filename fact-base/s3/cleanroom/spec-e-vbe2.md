# Clean-room specification, part E: VBE 2.0 with a linear frame buffer (Trio64 family)

**Later milestone, not a current milestone.** Written 2 December 2026 in answer to Q-2026-11-29-1 (the
owner wants the ROM to become a minimal VBE 2.0 BIOS with a linear frame buffer on the 86C764X,
86C764-P, 86C765 and 86C775). The owner schedules the milestone; until then these rows are not
reviewed and not cleared, and the VBE 1.2 rows of [`spec-c-vbe.md`](spec-c-vbe.md) stay the contract.
When a ROM reports VbeVersion 0200h, this part applies on top of part C: a part C row named in "Rows
of parts A, B and C that read differently with part E" of the common part E
([`fact-base/common/cleanroom/spec-e-vbe2.md`](../../common/cleanroom/spec-e-vbe2.md)) reads as this part says, every other part C row is
unchanged. Behaviour only: what a program sees and may rely on, and the data book facts the clean
side needs to choose its own design.

The rules of this part that do not depend on the chip (the VBE 2.0 functions, the 2.0 information
blocks, 4F09h, the protected mode interface) and the conventions are in
[docs/cleanroom/spec-e-vbe2.md](../../common/cleanroom/spec-e-vbe2.md).

Split on 12 December 2026 into the general rules (`fact-base/common/`) and the S3 ones (`fact-base/s3/`). Every
rule keeps its ID and its wording, and every open question its number; a number missing here is
in the other file.

## INT 10h AX=4F00h: return VBE controller information

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-12 | Capabilities: D0 = 0 (the DAC is fixed at 6 bits per primary, part C VBE-24); D1 = 0 (VGA compatible: all standard IBM VGA modes, fonts and I/O ports); D2 = 1 (the data book asks for the RAMDAC's BLANK input to be asserted while the DAC data port is read or written, "to prevent snow flicker", so programs that load large blocks use 4F09h BL = 80h, V2E-53); D3-D31 = 0. Open question 1 | VBE20 4.3 (D0-D2), A4.4.2 ("If the RAMDAC is an older style RAMDAC with the possibility of 'snow' during programming, the VBE 2.0 implementation must place a 1 in bit 2"); T32/64 14.7 3C9h; V+ 3C9h | must (D0, D1), should (D2) | VALIDATE '4F00 capabilities vs 4F08' (fail 1 bit 0, 2 bit 1) |

## INT 10h AX=4F01h: return VBE mode information

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-21 | ModeAttributes in every listed mode: D5 = 0 (VGA registers and the window at WinASegment usable), D6 = 0 (the banked window exists), D7 = 1 exactly when the mode is LFB-capable and a base exists (V2E-23); D7 = 0 in the planar modes 102h and 104h, the VESA text modes 108h-10Ch and the standard modes; D8-D15 = 0. D0-D4 as part C VBE-31. D7 does not depend on D0: a mode that does not fit (D0 = 0) still reports D7 as above | VBE20 4.4 (D5, D6, D7 and the D7/D6 table: 1 0 = "Both Windowed and Linear"); T32/64 13.1 (linear addressing needs 4AE8h bit 0 = 1 and CR31 bit 3 = 1, enhanced mode, which the VGA planar and text modes do not use: 4AE8h bit 0 "0 = Enable VGA and VESA planar (4 bits/pixel) modes"); part B MODE-146 | must | VALIDATE 'VESA nnnn' (pvok: D0, D7 for a linear request, D6 for a banked one; warn 20 LFB offered on a planar mode) |
| V2E-22 | PhysBasePtr (28h): in an LFB-capable mode with a base, the base: the physical address at which byte 0 of video memory appears in a linear mode (V2E-32). It is the same in every mode, and it is the base the card holds at the time of the call, so it follows a base that system software assigned after POST. While the window of milestone 11 is in use (BAR0 and CR59/CR5A then read 0 and 000Ah, part C VBE-90), PhysBasePtr is still the base the card held before the window was put in place, never 000A0000h or 0; how the BIOS keeps it is the clean side's **project design choice**. In every mode with D7 = 0: 00000000h | VBE20 4.4 (PhysBasePtr "physical address of the start of frame buffer memory when the controller is in flat frame buffer memory mode. If this mode is not available, then this field will be zero"); T32/64 CR59-CR5A and Base Address 0; part A POST-11; part C VBE-90 | must | VALIDATE 'VESA nnnn linear' (fail 800: CR59/CR5A equal PhysBasePtr after the set); VALIDATE 'Banked window and LFB same memory' |
| V2E-23 | No base (BAR0 reads 00000000h after POST, part A POST-12): D7 = 0 and PhysBasePtr = 0 in every mode, and 4F02h with bit 14 fails (V2E-30). The BIOS does not assign a base itself | VBE20 4.4, 4.5 ("If D14 is set, and a linear frame buffer model is not available then the call will fail"); part A POST-12; T32/64 CR59-CR5A ("In general, the bits should be programmed via the PCI configuration register"); project design choice (no self-assigned base) | must | not checked: emu with BAR0 = 0, 4F01h D7 and 4F02h 4101h |

## INT 10h AX=4F02h with BX bit 14, and AX=4F03h

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-31 | State after a successful linear set, besides everything the banked set of the same mode gives (part B timing and registers, part C VBE-43 to VBE-45 except as V2E-34 says): linear addressing on, CR58 bit 4 = 1; 4AE8h bit 4 = 0 (the BIOS uses CR58 bit 4; the data book ORs the two, so a program may rely only on linear addressing being on, CR58 bit 4 OR 4AE8h bit 4 = 1); CR58 bits 1-0 name a window of at least M bytes (01b, 10b or 11b; 11b only on the Trio64 and its successors; which one: open question 2), CR58 bits 7 and 3 kept as found; CR59/CR5A = the base (bits 31-16) and BAR0 = the base, written only through BAR0 or by read-modify-write that keeps bits 31-23 (T64-REG-2); enhanced mode on (4AE8h bit 0 = 1, CR31 bit 3 = 1), CR31 bit 0 as the banked set; CR6A = 00h; memory mapped I/O off (4AE8h bit 5 = 0, CR53 bit 4 = 0; on the V+ and V2 CR53 bits 4-3 = 00b, V2E-72); the graphics engine idle | T32/64 13.1, CR58, CR59-CR5A, 4AE8h bits 0, 4, 5, Base Address 0; chip-rules T64-REG-2, ENG-3; VGADOC S3.TXT CR58 ("Must be less than or equal to video memory size"); part B MODE-127, MODE-132; project design choice (CR58 rather than 4AE8h, MMIO off) | must (linear on, base, enhanced), should (the rest) | VALIDATE 'VESA nnnn linear' (fail 800 mapping: CR58 bit 4 with CR31 bit 3, window size, CR59/CR5A = PhysBasePtr) |
| V2E-33 | Order constraints the data book sets inside a linear set: enhanced mode is on before linear addressing is turned on, and the graphics engine is idle (9AE8h bit 9 = 0, with a bounded wait, part A POST-33) before it. Once linear addressing is on with a window other than 64 KB at A0000h, video memory is no longer reachable at A0000h, so the clear of V2E-34 is done before linear addressing is turned on, or with the graphics engine (part B MODE-151, chip-rules ENG-2) | T32/64 13.1, CR58 bit 4; chip-rules T64-REG-2, ENG-2, ENG-3; part A POST-33 | must | not checked: emu write log of 4AE8h, CR58 and the engine commands in order |
| V2E-35 | The next mode set after a linear mode (AH=00h, 4F02h of a banked mode or a standard mode) gives exactly what it gives after POST: CR58 bit 4 = 0 and bits 1-0 as POST left them (part B MODE-131, MODE-146), 4AE8h bit 4 = 0, CR59/CR5A and BAR0 = the base (part A CONV-1), CR87 as found (V2E-73); or, in a banked mode of part C VBE-85, the window of milestone 11 (V2E-38). The result does not depend on the previous mode | part C VBE-47, VBE-89; part B MODE-131, MODE-144, MODE-146; part A CONV-1, CONV-2; bios-rules B00-22 | must | not checked: CR58, CR59/CR5A after 4F02h 4101h then 0101h, then AH=00h 03h, against their values after POST |
| V2E-38 | Milestone 11 and the linear frame buffer use the same registers (CR58 bit 4, bits 1-0, CR59/CR5A, BAR0) and never at the same time. A linear set made while the window of milestone 11 is in use leaves CR59/CR5A and BAR0 holding the base again (V2E-31), whatever the window did to them. In a linear mode the window is never put in place: VBE-85 and VBE-86 apply to banked modes only, and 4F05h and the window function refuse there (V2E-40). PhysBasePtr and D7 do not change while the window is in use (V2E-22). A program that wants the frame buffer address takes PhysBasePtr from 4F01h, not BAR0 or CR59/CR5A, which read 0 and 000Ah while the window is in use (VBE-90) | T32/64 CR58, CR59-CR5A; part C VBE-85 to VBE-90; VBE20 4.4 | must | not checked: emu 4F02h 0101h (window in use), 4F01h PhysBasePtr, 4F02h 4101h, then CR59/CR5A and BAR0 against the value after POST |

## INT 10h AX=4F05h to 4F08h with VBE 2.0

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-43 | 4F06h BL = 02h, set in bytes, CX = desired bytes per line: the line is the smallest the hardware takes that holds max(CX, XResolution x Bpp) bytes, a multiple of 8 in the packed and direct modes (CR13 with CR51 bits 5-4, as part C VBE-61), max(CX, XResolution / 8) rounded up to a multiple of 2 in the planar modes. Output as BL = 01h (part C VBE-60): BX bytes, CX the whole pixels per line, DX the lines that fit | VBE20 4.9 ("The next larger value will be selected that will accommodate the desired number of pixels or bytes"); part C VBE-60, VBE-61; T32/64 CR13, CR51 | must | VALIDATE '4F06 logical width 1024/2048/max' (fail 2: set 2048 bytes) |
| V2E-44 | 4F06h BL = 03h, get maximum: BX = the smaller of the hardware's longest line (8184 bytes in the packed and direct modes, 2046 per plane in the planar modes, part C VBE-62) and the longest line whose YResolution lines fit the plane memory, rounded down to the step (8 or 2 bytes); CX = BX / Bpp (planar: BX x 8); DX = plane memory / BX rounded down. Nothing changes | VBE20 4.9 ("the lesser of either the maximum line length that the hardware can support, or the longest scan line length that would support the number of lines in the current video mode"); part C VBE-62 | must | VALIDATE '4F06 logical width 1024/2048/max' (fail 4: BL=3 maximum not min(8184, memory / 480) rounded down to 8) |
| V2E-46 | 4F06h and 4F07h work in a linear mode as in the banked mode of the same number: the same registers, units and limits (part C VBE-60 to VBE-67) | VBE20 4.9, 4.10 (no linear exception); T32/64 CR13, CR0C/CR0D, CR69 (the same registers whatever the CPU access path) | must | not checked: 4F06h and 4F07h after 4F02h 4101h compared with 0101h |

## INT 10h AX=4F09h: set/get palette data

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-51 | Entry format: 4 bytes per entry, at ES:DI + 4 x i for entry DX + i; in memory order blue, green, red, alignment (the VBE 2.0 "Alignment byte, Red byte, Green byte, Blue byte" read as a doubleword, alignment in the high byte; "Sources disagree"). With the 6-bit DAC (4F08h always reports 6, V2E-48) each colour value is in bits 5-0 ("the format of the 6 bits is LSB"); on a set bits 7-6 are ignored, on a get they are 0 and the alignment byte is written as 00h. There is no 8-bit width on these chips | VBE20 4.12; T32/64 section 8, 14.7 (3C8h/3C9h: "The least significant 6 bits of each byte"); part C VBE-24, VBE-80; project design choice (alignment 00h on a get) | should (order), must (stride, 6 bits) | VALIDATE '4F09 256 entries, DAC readback' (fail 4: the DAC registers against the table in this order) |

## Differences between the chips

Written from the T32/64, V+ and V2 books; the Trio64V2 book does not redefine CR58 or CR59/CR5A
(chip-rules "Inheritance").

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-70 | Trio32 (86C732): at most 2 MB (chip-rules T64-MEM-5), linear addressing up to 2 MB, CR58 bits 1-0 = 11b is not valid (01b or 10b), CR6A bit 5 = 0. With 0.5 MB the smallest window above 64 KB is 1 MB and a program uses only M bytes of it (V2E-32). The Trio32 stays outside the target policy (part A POST-6); these rows hold if it is supported | T32/64 13.1, CR58 bits 1-0, CR6A; chip-rules T64-MEM-5, UV-MEM-1 (the same rule for the UV+'s 0.5 and 1.5 MB) | must | not checked (emu `--chip 732`) |
| V2E-71 | Trio64 (86C764X, 86C764-P): linear addressing up to 4 MB (4 MB is fast page memory only, T64-MEM-3); windows 1, 2 or 4 MB; BAR0 bits 31-23 are the base (an 8 MB aligned base). The data book's 2-MCLK write rule for linear addressing (SR15 bit 7 with SRA bit 7 for an MCLK between 55 and 57 MHz, T64-MEM-4) applies only to a ROM that runs the MCLK in that range | T32/64 13.1, CR58, Base Address 0; chip-rules T64-MEM-3, T64-MEM-4 | must | VALIDATE 'VESA nnnn linear' |
| V2E-72 | Trio64V+ (86C765) on PCI powers up with CR58 bit 4 = 1 and CR53 bits 4-3 = 01b (new MMIO), which POST clears (part A POST-50). A linear set uses the Trio64-compatible scheme of V2E-31 with CR53 bits 4-3 = 00b: the window at CR59/CR5A, 1, 2 or 4 MB, the frame buffer at the base. With the new MMIO on, which a program may set itself, the frame buffer is at the base too (offset 0 of the little endian half) but the 64 KB window, and so the window of milestone 11, is not available. CR53 bits 2-1 and 6 (byte and nibble swaps for linear accesses) are 0. The V+ BAR0 decodes the base from bits 31-26 by its bit diagram ("Sources disagree"); PhysBasePtr is the base BAR0 holds either way. A V+ in Trio64-compatible mode (CR6F bit 0 = 1) takes the Trio64 rules (VP-SYS-1) | V+ 15.1, 15.3.2, CR53, CR58 ("The 64K window is not available if new MMIO is enabled"), CR59-5A, Base Address 0; part A POST-50; chip-rules VP-SYS-1 | must (CR53 bits 4-3, swaps 0), note (BAR0 width) | not checked: emu `--chip 765`, CR53 and CR58 after 4F02h 4101h |
| V2E-73 | Trio64V2 (86C775): as the Trio64V+ (inherited), plus CR87 bit 1 (1-cycle linear addressing write operation, "the video memory must be capable of supporting 1-cycle operation", chip-rules V2-MEM-4). The BIOS leaves CR87 bit 1 as found (power-on 0) in every mode set, linear ones included; a program that wants 1-cycle linear writes sets it itself. **Black-box observation:** the project has a card observation against enabling it on its Trio64V2/DX card (the system stopped responding with the bit set) | V2 3.5, CR87; chip-rules V2-MEM-4; **black-box observation** (the project's 86C775 card) | should | not checked |

## Sources disagree

- **4F03h after an S3 number.** VBE20 4.6 says "The mode number returned must be the same mode number
  used in the VBE Function 02h mode set". Part C S3M-7 returns the VESA number after 0201h and 0203h,
  because the state is the same as after 0101h and 0103h and MODE-150 leaves no register to record
  the difference; V2E-37 keeps that answer and adds bit 15 as for the VESA number.
- **The Trio64V+ BAR0.** Its bit diagram and first sentence map bits 31-26 to CR59 bits 7-2; its bit
  list and the CR59-5A text say bits 31-23, as on the Trio64. V2E-22 takes the base from BAR0 itself,
  which works under both.

## A contemporary VBE 2.0 BIOS on the Trio64V+

**Black-box observation** (emulator, Trio64V+ model with 2 MB, 5 December 2026): a contemporary VBE
2.0 BIOS for the Trio64V+, run with VALIDATE and single calls. Notes, not requirements. Where this
part asks for more than that BIOS gives, the difference shows what one BIOS did, not what the
programs of its time relied on; the rule of this part stays the target unless the owner relaxes it.

- V2E-13, V2E-15: with 'VBE2' it leaves the four string pointers in the ROM, not in OemData.
- V2E-30: it accepts bit 14 for the planar modes 102h and 104h. Refusing them, as this part does, is
  not known to break a program.
- V2E-37: it does not return bit 15 in 4F03h (after C101h 4F03h returns 4101h, after 8101h 0101h).
- V2E-42: 4F05h, 4F06h and 4F07h in a standard mode return AX = 004Fh.
- Open questions 1, 3, 6, 7 and 9: what it gives is stated with each question.

## Open questions

1. **[Open decision (owner), with an observation]** Capabilities D2 (V2E-12): the data book asks for
   BLANK during DAC accesses to avoid snow, so this part says D2 = 1. Does writing the DAC during
   active display show snow on the four chips (a card observation)? If not, the owner may prefer
   D2 = 0, which spares programs the retrace wait of 4F09h BL = 80h. The VBE 2.0 BIOS of the section
   above reports D2 = 0 (Capabilities 00000000h).
2. **[Open decision (owner)]** The window size in a linear mode (V2E-31): equal to the installed
   memory (VGADOC: "less than or equal to video memory size", so 1 MB on a 1 MB card), or at least
   2 MB (VALIDATE's mapping check now asks for 2 MB or more and would fail a 1 MB window on a 1 MB
   card). A program sees no difference within M bytes.

<!-- -->

5. **[Open decision (owner)]** 4F02h with 4201h and 4203h (the S3 numbers of S3M-7 with bit 14):
   refused here. Does a known program ask for them?
