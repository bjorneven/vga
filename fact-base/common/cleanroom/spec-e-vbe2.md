# Clean-room specification, part E: VBE 2.0 with a linear frame buffer (general rules)

The rules of part E that do not depend on the chip: the VBE 2.0 functions, the 2.0 information
blocks, 4F09h and the protected mode interface. Part E is a later milestone, not a current one.
Where the linear frame buffer lies on the S3 Trio64 family and how the chips map it, their DAC
width and the differences between the Trio chips are in
[docs-s3/cleanroom/spec-e-vbe2.md](../../s3/cleanroom/spec-e-vbe2.md).

Split on 12 December 2026 into the general rules (`fact-base/common/`) and the S3 ones (`fact-base/s3/`). Every
rule keeps its ID and its wording, and every open question its number; a number missing here is
in the other file.

## Conventions

- **Sources.** Short names as in part C ([`spec-c-vbe.md`](spec-c-vbe.md) "Conventions"), and:

  | Short name | Document |
  | --- | --- |
  | VBE20 | VESA BIOS Extension Core Functions 2.0, Rev. 1.1 ([`standards/vesa/vbe20.pdf`](../../../standards/vesa/vbe20.pdf); extract [`primary-extracts/vbe-2.0-lfb-palette-pm-interface.md`](primary-extracts/vbe-2.0-lfb-palette-pm-interface.md)), by the PDF's section numbers: 3 mode numbers, 4.1 status, 4.3 function 00h, 4.4 01h, 4.5 02h, 4.6 03h, 4.8 05h, 4.9 06h, 4.10 07h, 4.11 08h, 4.12 09h, 4.13 0Ah, A4.x Appendix 4. In this part VBE20 is the source of the 2.0 features too |
  | RBIL | Ralf Brown's Interrupt List, [`standards/rbil-all/INTERRUP.A`](../../../standards/rbil-all/INTERRUP.A), INT 10h AX=4F00h-4F0Ah (tables 00077-00087, 04082, 04085) |
  | T32/64 | S3 Trio32/Trio64 data book, March 1995; extract [`primary-extracts/trio-linear-addressing-window.md`](../../s3/cleanroom/primary-extracts/trio-linear-addressing-window.md) (13.1, CR58, CR59-5A, 4AE8h, Base Address 0, 3C9h) |
  | V+ | S3 Trio64V+ data book DB018-A (15.1, 15.3.2, CR53, CR58, CR59-5A, Base Address 0; same extract) |
  | V2 | S3 Trio64V2/DX & GX data book (3.5, CR87; same extract) |
  | part A, B, C | [`spec-a-post.md`](spec-a-post.md), [`spec-b-modeset.md`](spec-b-modeset.md), [`spec-c-vbe.md`](spec-c-vbe.md), by rule ID |

- **IDs.** `V2E-n`, never reused (the `V2-` prefix of [`fact-base/s3/chip-rules.md`](../../s3/chip-rules.md) is the
  Trio64V2 data book's; `V2E-` is new).
- **Strength, Checked by, general rule** (registers not named as outputs come back as given, the
  upper halves included; the direction flag is kept): as part C.
- **Terms.** As part C, and:
  - *Linear mode*: the current mode when it was set by 4F02h with BX bit 14 = 1. *Banked mode*: a
    VESA mode set with bit 14 = 0.
  - *LFB-capable mode*: a listed mode with memory model 04h (packed) or 06h (direct colour).
  - *Base*: the address PCI Base Address 0 (BAR0, configuration offset 10h) holds, bits 3-0 cleared;
    after POST CR59/CR5A, read as bits 31-16, hold the same value (part A POST-11). *No base*: BAR0
    reads 00000000h (POST-12).
  - *Window of milestone 11*: the 64 KB linear window at A0000h of part C VBE-85 to VBE-90.

## General rules

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-1 | Status in AX as part C VBE-1, with the two VBE 2.0 codes used where this part names them: AX = 024Fh (not supported in the current hardware configuration: 4F06h with a line too long, 4F09h secondary palette) and AX = 034Fh (invalid in the current video mode: 4F05h and the window function in a linear mode, 4F08h and 4F09h in a direct colour mode, 4F05h-4F07h in a standard mode). Every failure changes nothing (VBE-2). A program treats any AH other than 00h as a failure and may rely only on that, not on which non-zero code it gets | VBE20 4.1 ("Applications should treat any non-zero value in the AH register as a general failure condition"), A4.4.1 (no codes of the BIOS's own) | must (AH = 00h only on success), should (which non-zero code) | not checked: a test of each failure case named here comparing AX |
| V2E-2 | A BIOS that reports VbeVersion 0200h implements functions 00h to 0Ah, each as this part and part C say. Every other function number is answered as part C says: refused as VBE-3 says (AL other than 4Fh, nothing changed; 4F15h before milestone 7 may also return AX = 014Fh), except a function part C offers itself (4F10h, VBE-92; 4F14h once offered, part C OEM-1; 4F15h from milestone 7, VBE-3) | VBE20 A4.1.1 ("VBE Functions 00h-0Ah are required; all other functions are optional"), A4.1.2, 4.12 and 4.13 ("This required function"); part C VBE-3 | must | VALIDATE 'VBE undefined functions 4F0B-4F1F'; VALIDATE '4F0A protected mode interface' (fail 1) |

## INT 10h AX=4F00h: return VBE controller information

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-10 | Input ES:DI. When the four bytes at ES:DI are 'VBE2' (56h 42h 45h 32h) on entry, exactly 512 bytes are written (the 2.0 VbeInfoBlock); with any other content ('VESA' or anything else) exactly 256 bytes are written, as a 1.x program's buffer may be only 256 bytes. Output AX = 004Fh, every other register as given | VBE20 4.3 ("256 bytes for VBE 1.x, and 512 bytes for VBE 2.0"; 'VBE2' "to indicate VBE 2.0 information is desired and the information block is 512 bytes in size"; "All other registers are preserved"); RBIL table 00077; project design choice (any signature other than 'VBE2' takes the 256-byte answer) | must | VALIDATE '4F00 VBE2 sig, 512 byte block' (fail 1 past 512); VALIDATE '4F00 VESA sig' (warn 1 past 256) |
| V2E-11 | In both answers: VbeSignature = 'VESA' on return, VbeVersion = 0200h (the level the BIOS implements, whatever the caller put in the signature field) | VBE20 4.3 ("Upon return ... always be set to 'VESA'"; VbeVersion "specifies what level of the VBE standard is implemented in the software"; "The BCD value for VBE 2.0 is 0200h") | must | VALIDATE '4F00 VESA sig' (fail 1); VALIDATE '4F00 VBE2 sig, 512 byte block' |
| V2E-13 | OemStringPtr: in the 256-byte answer as part C VBE-23 (a far pointer into the ROM, a NUL-terminated string of this BIOS's own wording). In the 512-byte answer the string is copied into the OemData area (offset 100h to 1FFh of the caller's block) and OemStringPtr points at that copy, segment ES and offset DI plus the string's place in the block, so a protected mode program can turn it into an offset inside the block | VBE20 4.3 ("VBE 2.0 BIOS implementations must place this string in the OemData area within the VbeInfoBlock if 'VBE2' is preset ... convert the RealMode address to an offset within the VbeInfoBlock"); part C VBE-23 | must | not checked: a test checking that the 'VBE2' answer's four pointers have segment ES and offsets DI + 100h to DI + 1FFh |
| V2E-14 | OemSoftwareRev (offset 14h), 512-byte answer only: the BIOS's own revision in BCD (high byte major, low byte minor); its value is the clean side's **project design choice**. In the 256-byte answer offset 14h is 0000h | VBE20 4.3 ("only filled in when 'VBE2' is preset"); project design choice (value) | must (BCD, only with 'VBE2'), note (value) | VALIDATE '4F00 VBE2 sig, 512 byte block' (prints the strings) |
| V2E-15 | OemVendorNamePtr, OemProductNamePtr, OemProductRevPtr (16h, 1Ah, 1Eh), 512-byte answer only: far pointers to NUL-terminated ASCII strings, each copied into OemData as V2E-13 does for the OEM string, so all four strings and their terminators fit the 256 bytes of OemData together. The wording is this BIOS's own (vendor: who made the BIOS or board; product: names the chip family, for example "Trio64"; revision: the BIOS's revision text), never another BIOS's strings. In the 256-byte answer 16h-21h are 00h | VBE20 4.3 (each: "may be contained in the VbeInfoBlock or the VBE implementation"; summed length within 256 bytes "to allow for return in the OemData field"; OemData: the three strings "are copied into this area"); [`fact-base/common/clean-room.md`](../clean-room.md) item 2 (own OEM strings); project design choice (all four in OemData, the wording) | must (NUL-terminated, own wording, sum within 256), should (in OemData) | VALIDATE '4F00 VBE2 sig, 512 byte block' (prints the three strings) |
| V2E-16 | VideoModePtr and TotalMemory as part C VBE-25 (the list kept in the ROM, never built in the caller's block) and VBE-26. Every byte not named above is 00h: 22h-FFh (Reserved) and the unused part of OemData in the 512-byte answer; 14h-FFh in the 256-byte answer | VBE20 4.3 (mode list "in the Reserved area ... or ... statically stored within the VBE implementation"), A4.4.2 ("fill any unused portion of the structure with zeros"); part C VBE-25, VBE-26 | must (list, memory), should (zeros) | VALIDATE '4F00 VESA sig' (warn 2 list inside the buffer) |

## INT 10h AX=4F01h: return VBE mode information

The 256-byte ModeInfoBlock of part C with the 2.0 fields at 28h-31h; 32h-FFh stay 00h.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-20 | CX: bits 8-0 the mode, bits 13-9 reserved; bits 14 and 15 are ignored (4F01h for 4101h or C101h answers as for 0101h), as programs pass the number they will set. Otherwise part C VBE-30 | VBE20 3 (bit 14 and 15 are mode set flags), RBIL table 04082; project design choice (part C VBE-30 already ignores bit 15) | should | not checked: 4F01h with CX = 4101h compared with CX = 0101h |
| V2E-24 | OffScreenMemOffset (2Ch) and OffScreenMemSize (30h) in an LFB-capable mode that fits (D0 = 1): offset = BytesPerScanLine x YResolution (the default pitch of the table, the first image), size = (M - offset) / 1024 rounded down. Examples, 101h (640 x 480 = 307200 bytes): offset 0004B000h, size 724 with 1 MB, 1748 with 2 MB, 3796 with 4 MB. The values describe the default pitch; a program that changes the pitch with 4F06h computes its own | VBE20 4.4 (OffScreenMemOffset "offset from the start of the frame buffer memory"; OffScreenMemSize "available, contiguous off-screen memory in 1k units"; NumberOfImagePages versus off-screen memory); project design choice (the off-screen memory starts after the first image; open question 3) | must (within memory), should (values) | not checked: a test comparing offset + size x 1024 with M in every listed mode |
| V2E-25 | OffScreenMemOffset = 0 and OffScreenMemSize = 0 in a mode that does not fit (D0 = 0), in the planar modes and in the text modes (open question 3) | VBE20 4.4 note (unused fields zero); project design choice | should | not checked |
| V2E-26 | Every other field as part C (the window fields, WinFuncPtr, NumberOfImagePages VBE-34, the direct colour fields); they describe the mode whether it is then set banked or linear. 32h-FFh = 00h | VBE20 4.4 (one ModeInfoBlock per mode; unused fields zero, "exactly 256 bytes") | must | VALIDATE '4F01 writes 256 bytes only' |

## INT 10h AX=4F02h with BX bit 14, and AX=4F03h

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-30 | BX bit 14 = 1 (with or without bit 15) is accepted for a listed LFB-capable mode that fits, when a base exists. It fails with AX = 014Fh and no change for: a planar mode (4102h, 4104h), a text mode, BH = 0 (standard and OEM 7-bit modes, 4003h, 4013h), the S3 numbers 0201h and 0203h of part C S3M-7 (open question 5), a mode that does not fit, and any mode when there is no base. Bits 13-9 stay reserved (part C VBE-41). The Windows 98 SE S3 Trio32/64 display driver sets 101h with BX = C101h on a BIOS that reports VBE 2.0, so that number must work | VBE20 3, 4.5 ("If D14 is set, and a linear frame buffer model is not available then the call will fail"; "If the requested mode number is not available, then the call will fail, returning AH=01h"); V2E-21, V2E-23; **black-box observation** (the driver's C101h, README; part C open question 6); project design choice (S3 numbers) | must | VALIDATE 'VESA nnnn linear' (fail 8 set failed); not checked: the refusals (a test of 4102h, 4013h and 4101h with no base) |
| V2E-32 | What a program may rely on in a linear mode: video memory byte n (0 <= n < M) is at physical address PhysBasePtr + n, the same byte that bank n / 65536, offset n mod 65536 shows in the banked mode; the pixel layout is the mode's (BytesPerScanLine, the colour fields of 4F01h). Addresses from PhysBasePtr + M up to the end of the window are not video memory: a program does not use them. A0000h-AFFFFh is not video memory in a linear mode (the window function and 4F05h refuse, V2E-40); a program must not assume the A0000h window works there although WinASegment still says A000h. Reaching memory above 1 MB needs a protected mode, unreal mode or INT 15h AH=87h program: the data book says linear addressing beyond 64 KB needs the CPU in protected mode | T32/64 13.1 ("Linear addressing of more than 64 KBytes requires that the CPU be operated in 386 protected mode"), CR58 bit 4 ("Enabling linear addressing disables access to the A000H-AFFFH region unless ..."), CR6A; VBE20 4.4 (PhysBasePtr), A5.2.3 | must | VALIDATE 'Banked window and LFB same memory' (fail 1, 2); VALIDATE 'VESA nnnn linear' (fail 20 first/last dword through the LFB) |
| V2E-34 | The clear (bit 15 = 0), banked and linear alike: video memory from 0 to (NumberOfImagePages + 1) x BytesPerScanLine x YResolution - 1 (per plane in the planar modes) is written with 00h; part C VBE-43 clears all M bytes instead, which a 1.2 BIOS may do but VBE 2.0 does not allow ("Memory over and above the reported image pages will not be changed"). Bit 15 = 1: memory is not written (VBE 2.0 calls it undefined; not writing meets that). 0040:0087h bit 7 = bit 15 as VBE-43 | VBE20 4.5 (the clear and the note on 40:87); part C VBE-43 | should | VALIDATE '4F02 clear / D15 keep memory' (fail 1, 2); not checked: a mark above the image pages kept across a clearing set |
| V2E-36 | BIOS data after a linear set: as after the banked set of the same mode (part C VBE-45), so AH=0Fh returns the same 7-bit number. AH=00h with that number sets the banked mode: a VBE-unaware program that restores the mode it read with AH=0Fh gets the banked version | VBE20 A4.2 (AH=0Fh's number "must correctly reinitialize the graphics mode through VGA BIOS Function 00h"; VBE-aware programs use 02h and 03h); part C VBE-45; project design choice (one 7-bit number per mode) | should | not checked |
| V2E-37 | 4F03h: BX = the number given to the last successful 4F02h, bits 13-0, with bit 14 = 1 after a linear set and bit 15 = 1 after a set without the clear (C101h returns C101h, 8101h returns 8101h, 4101h returns 4101h). After 0201h or 0203h, the VESA number part C S3M-7 gives, 0101h or 0103h, with bit 15 as after that number (8201h returns 8101h; "Sources disagree"). After AH=00h, part C VBE-48 (00xxh, or the VESA number of an S3 number), bits 14 and 15 = 0. AX = 004Fh, every other register as given | VBE20 4.6 (D14, D15; "Version 2.x Note: ... the memory clear flag will be returned"; "The mode number returned must be the same mode number used in the VBE Function 02h mode set"; results unspecified when the mode was not set with 02h), RBIL 4F03h | must | VALIDATE 'VESA nnnn linear' (fail 8: 4F03 has no linear bit); VALIDATE '4F02 clear / D15 keep memory' (prints 4F03 after 8101h) |

## INT 10h AX=4F05h to 4F08h with VBE 2.0

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-40 | 4F05h (BH = 00h and 01h) in a linear mode: AX = 034Fh, nothing changed (CR6A, CR58, CR59/CR5A, DX as given). The window function called in a linear mode changes nothing and returns AX = 034Fh. In banked modes part C VBE-50 to VBE-57 apply | VBE20 4.8 ("If this function is called while in a linear frame buffer memory model, this function must fail with completion code AH=03h") | must | not checked: 4F05h and the far call after 4F02h 4101h |
| V2E-41 | The window function (WinFuncPtr) returns the status in AX as 4F05h does (004Fh, 014Fh, 034Fh); AX and DX may be changed, the other registers as part C VBE-56 | VBE20 4.4 (WinFuncPtr "for VBE 2.0 implementations will return the correct Return Status"), 4.8 | must | VALIDATE '4F05 bank set/get + WinFuncPtr' (fail 4, 8) |
| V2E-42 | 4F05h, 4F06h and 4F07h called in a standard mode 00h-13h: AX = 034Fh rather than part C VBE-6's 014Fh; nothing changed | VBE20 4.1 (AH = 03h "invalid in current video mode"); part C VBE-6 | should | not checked (as VBE-6) |
| V2E-45 | 4F06h BL = 00h or 02h with a line too long (beyond the hardware's longest line, or YResolution lines no longer fitting the memory): AX = 024Fh, nothing changed (part C VBE-62 gives 014Fh). BL = 04h-FFh: 014Fh (VBE-63 for BL = 02h, 03h no longer applies) | VBE20 4.9 ("will fail with error code 02h"); part C VBE-62, VBE-63 | should | emu t_errors ('4F06 CX=FFF8h': accepted or refused, the result within memory) |
| V2E-47 | 4F07h BL = 80h: sets the start as BL = 00h (part C VBE-64, VBE-65) with the registers written while the vertical retrace is in progress (3DAh bit 3 = 1), so the new start takes effect without a torn frame; the call returns once they are written. The wait polls 3DAh, does not depend on interrupts (part C VBE-4) and ends after a bounded time even when no retrace comes; the start is then written anyway (open question 4). Part C VBE-66, VBE-68 and open question 12 read accordingly | VBE20 4.10 ("80h Set Display Start during Vertical Retrace"), RBIL 4F07h ("subfunction 80h waits until vertical retrace before changing the display start address (VBE v2.0+)"); T32/64 3DAh (Input Status 1) bit 3; part C VBE-4; project design choice (bounded wait) | must (accepted, same result), should (timing) | VALIDATE '4F07 start incl. CR69 above 256K' (fail 4 wait-for-retrace set) |
| V2E-48 | 4F08h in a direct colour mode (memory model 06h, banked or linear): BL = 00h and 01h return AX = 034Fh, BH as given (part C VBE-82 reads accordingly). In every other mode part C VBE-80, VBE-81, VBE-83 (BH = 06h; the DAC is fixed at 6 bits) | VBE20 4.11 ("This function will return failure code AH=03h if called in a direct color or YUV mode"); part C VBE-80 to VBE-83 | must | VALIDATE '4F08 DAC width (6 bit hardware)'; not checked: 4F08h in 111h |

## INT 10h AX=4F09h: set/get palette data

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-50 | Input BL subfunction, CX = number of entries (0 to 256), DX = first entry, ES:DI = the table. DX + CX above 256 (or DX above 255 with CX > 0): AX = 014Fh, nothing written. CX = 0: AX = 004Fh, nothing written (project design choice). Every register other than AX as given; the caller's table is not written by BL = 00h and 80h | VBE20 4.12 (CX "to a maximum of 256"); VBE-2; project design choice (CX = 0) | must | VALIDATE 'VBE invalid subfunctions refused'; not checked: DX = 255 with CX = 2 |
| V2E-52 | BL = 00h (set primary palette) writes the entries into the DAC at any time; BL = 01h (get primary palette) reads them into the table; AX = 004Fh. A get after a set returns the values set (bits 5-0) | VBE20 4.12 | must | VALIDATE '4F09 256 entries, DAC readback' (fail 1 set, 2 get differs) |
| V2E-53 | BL = 80h: the same entries and result as BL = 00h, written only while the RAMDAC's BLANK input is asserted: during vertical retrace (3DAh bit 3 = 1, bounded wait as V2E-47) or with the screen off (SR01 bit 5 = 1, returned to its value found). A program sees the palette changed and the screen as before | VBE20 4.12 ("Set Palette Data during Vertical Retrace with Blank Bit on"; "will program the DAC with blanking on"); T32/64 14.7 3C9h (retrace intervals, or SR1 bit 5) | must (result), should (timing) | VALIDATE '4F09 256 entries, DAC readback' (fail 8 set during retrace) |
| V2E-54 | BL = 02h and 03h (secondary palette, which these chips do not have): AX = 024Fh, nothing changed. Any other BL: AX = 014Fh | VBE20 4.12 ("if a secondary palette does not exist ... will return error code 02h") | must (not 004Fh), should (02h) | VALIDATE 'VBE invalid subfunctions refused' (fail 2, 4) |
| V2E-55 | Modes: 4F09h works in every mode whose pixels go through the DAC: the standard modes, the planar modes (it loads the 256 DAC entries; the attribute controller's palette registers that pick entries in the 16-colour modes are not changed), the packed modes and the text modes, banked or linear alike. In a direct colour mode (the DAC is bypassed, part C VBE-36: "colour ramp fixed") BL = 00h, 01h and 80h return AX = 034Fh and change nothing, as 4F08h does there (open question 6) | VBE20 4.4 (DirectColorModeInfo D0: a programmable ramp "can be loaded by using VBE Function 09h"), 4.11 (03h in direct colour modes), 4.1; T32/64 8.1.5 (LUT bypass); project design choice (034Fh) | should | not checked: 4F09h in 111h and in 12h |

## INT 10h AX=4F0Ah: return the protected mode interface

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-60 | 4F0Ah is required for 0200h: VBE 2.0 calls it "This required function call" (4.13) and lists 00h-0Ah as required (A4.1.1, A4.1.2 "must be implemented in the ROM"). A BIOS that answers 4F0Ah with AX = 014Fh or part C VBE-3's refusal while reporting 0200h does not meet VBE 2.0, although a careful program, which checks AX (VBE20 4.1), still works with it. Input BL = 00h: AX = 004Fh, ES:DI = the table (real mode address in the ROM), CX = its length in bytes, code and lists included, so a program may copy CX bytes from ES:DI. BL other than 00h (the 2.0 beta form passed BX = 0001h, 0002h or 0003h): AX = 014Fh. Other registers as given. The table is the same in every mode | VBE20 4.13, A4.1.1, A4.1.2, 4.1; RBIL 4F0Ah (tables 00087, 00088: the beta form) | must | VALIDATE '4F0A protected mode interface' (fail 1); VALIDATE 'VBE invalid subfunctions refused' (fail 8: 4F0Ah BL = 1) |
| V2E-61 | Table layout (offsets from ES:DI): +00h word, offset in the table of the code for function 05h (set window); +02h word, function 07h (set display start); +04h word, function 09h (set primary palette data); +06h word, offset of the port and memory list, or 0000h for none; the code and the list follow. Each offset is at least 0008h and below CX | VBE20 4.13; RBIL table 00087 | must | VALIDATE '4F0A table layout' (fail 1 offsets) |
| V2E-62 | The port and memory list, when +06h is not 0000h: the I/O ports (words) the three code fragments use, then FFFFh; then memory regions (4-byte physical address, 2-byte length), then FFFFh. The fragments of this BIOS use I/O ports only, so the memory part is empty (the list ends FFFFh FFFFh) and the frame buffer is never listed. Which ports are listed: every port a fragment reads or writes, VGA ports included (the 4.2 wording asks the program's I/O permission map to follow this list) - **project design choice**; open question 7 | VBE20 4.13 (sub-table format, examples; "does not include the Frame Buffer Memory location"; "If the memory location is zero, then only I/O mapped ports will be used"), 4.2; RBIL table 04085 | must (format, both FFFFh ends), should (contents) | VALIDATE '4F0A table layout' (fail 2 list or memory list not ended inside the table) |
| V2E-63 | Calling convention a program may rely on: each fragment is 32-bit code (assembled for a 32-bit code segment), called with a near CALL and returning with a near RET, runnable in place in the ROM or from a copy anywhere (position independent: no absolute address of its own, no data of its own). Functions 05h and 09h take the registers of their real mode call, AX included (AX = 4F05h, BH, BL, DX; AX = 4F09h, BL = 00h or 80h, CX, DX, ES:EDI the table, ES a selector the program set up). Function 07h takes AX = 4F07h, BL = 00h or 80h, CX = bits 15-0 and DX = bits 31-16 of the display start address (its unit: open question 8). Undefined registers may be changed except ESI, EBP, DS and SS; the fragments keep the direction flag and IF as found | VBE20 4.13 ("near RET", "32-bit code segment", "same registers ... includes the AX register", the 07h format, "may be destroyed with the exception of ESI, EBP, DS and SS"), 4.2, A4.3.1 ("without the use of any local data"); project design choice (EDI, flags) | must | not checked: no protected mode in the emulator; a DPMI test program calling the three fragments |
| V2E-64 | What the code may and may not touch: only the I/O ports of V2E-62 and the program's table (09h); never video memory, the BIOS data area, the interrupt vectors, a segment register load, a software interrupt, CLI/STI/HLT or any instruction that needs a privilege the program may not have, and no memory-mapped register (the BIOS enables no MMIO, V2E-31). Index registers and the S3 locks it touches are left as found (part C VBE-5, a **project design choice**). The fragments do not wait without a bound (BL = 80h: as V2E-47) | VBE20 4.13, 4.2 (I/O privilege from the sub-table; "If the memory location is zero, then only I/O mapped ports will be used"), A4.3.1, A4.4.1 ("preservation of the Graphics Controller indexes"); part C VBE-5 | must | not checked (as V2E-63) |
| V2E-65 | What the fragments do: 05h does in the current mode what 4F05h BH = 00h does (part C VBE-51, VBE-52, VBE-54), and in a linear mode changes nothing (V2E-40; a status in AX is not promised); 07h writes the display start as 4F07h BL = 00h or 80h does for the same start (V2E-47); 09h writes palette entries as 4F09h BL = 00h or 80h (V2E-51, V2E-53), in a direct colour mode nothing. Out-of-range input: VBE 2.0 says "unpredictable results"; this BIOS changes nothing it cannot hold (**project design choice**) | VBE20 4.13 (function 5 "Set Window", 7 "set Display Start", 9 "set Primary Palette data"; "If a value that is out of range is programmed, unpredictable results will occur") | must (05h, 09h), should (07h until open question 8) | not checked (as V2E-63) |

## The smallest set for VbeVersion 0200h

VBE 2.0 requires functions, not modes or capabilities: "There are no absolutely required modes, or mode
capabilities" (VBE20 A4.1.1). What a program may rely on from a BIOS that reports 0200h is therefore:

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| V2E-80 | The minimum a program may rely on when VbeVersion is 0200h: (a) 4F00h as V2E-10 to V2E-16 (the 512-byte block with 'VBE2', the OEM string in OemData, the three 2.0 strings, a non-empty mode list: an empty list marks a stub that is not 2.0); (b) 4F01h with the 2.0 fields valid in every listed mode (V2E-20 to V2E-26), where PhysBasePtr = 0 and D7 = 0 are a valid answer; (c) 4F02h with bit 14 either working where D7 = 1 or failing (V2E-30), and the clear limited to the image pages (V2E-34); (d) 4F03h returning bits 14 and 15 (V2E-37); (e) 4F04h as part C VBE-70 to VBE-75; (f) 4F05h-4F08h with the 2.0 answers (V2E-40 to V2E-48); (g) 4F09h BL = 00h, 01h, 80h and the 02h answer for 02h/03h (V2E-50 to V2E-55); (h) 4F0Ah with a valid table (V2E-60 to V2E-65). So a 2.0 BIOS without a linear frame buffer is possible (D7 = 0 everywhere); the owner's target adds D7 = 1 in the LFB-capable modes (V2E-21, V2E-22, V2E-31, V2E-32). A program may not rely on any particular mode, on an 8-bit DAC, on a secondary palette or on 4F10h-4F15h | VBE20 A4.1.1, A4.1.2, 4.3 (stub note), 4.4 (PhysBasePtr zero when not available), 4.5 | must | VALIDATE's VESA global and function tests on a 0200h BIOS |
| V2E-81 | Mode 81FFh (all video memory, contents kept): VBE 2.0 section 3 says the mode "is required", a ModeInfoBlock "must be defined for it" and it "should not appear in the VideoModeList"; RBIL: "For VBE 2.0+, it is required that the VBE implement the mode". Its form on these chips (packed, the resolution and pitch it reports, banked or linear) is open question 9; until the owner answers, 4F01h and 4F02h with 81FFh follow the general refusal of part C VBE-30, VBE-41 | VBE20 3, A4.4.4, A5.2.4; RBIL table 00083 note | should | not checked |

## Rows of parts A, B and C that read differently with part E

Listed for a pointer in those parts; part E does not edit them.

| Row | With VbeVersion 0200h |
| --- | --- |
| C VBE-1 | 024Fh and 034Fh are used where V2E-1 names them |
| C VBE-3 | 09h and 0Ah are implemented (V2E-2) |
| C VBE-6 | 034Fh instead of 014Fh (V2E-42) |
| C VBE-21, VBE-22 | 512 bytes with 'VBE2', VbeVersion 0200h in both answers (V2E-10, V2E-11) |
| C VBE-23 | the OEM string also in OemData with 'VBE2' (V2E-13) |
| C VBE-24 | Capabilities D2 = 1 (V2E-12) |
| C VBE-30 | CX bit 14 ignored (V2E-20) |
| C VBE-31 | D5, D6, D7 (V2E-21) |
| C VBE-40, VBE-41 | bit 14 no longer reserved (V2E-30) |
| C VBE-43 | the clear covers the image pages only (V2E-34) |
| C VBE-46, VBE-48 | the BIOS keeps and 4F03h returns bits 14 and 15 (V2E-37) |
| C VBE-50, VBE-51, VBE-56, VBE-57 | 034Fh in a linear mode; the window function returns the status (V2E-40, V2E-41) |
| C VBE-62, VBE-63 | 024Fh for a line too long; BL = 02h and 03h implemented (V2E-43 to V2E-45) |
| C VBE-66, VBE-68, open question 12 | BL = 80h accepted (V2E-47) |
| C VBE-82 | 034Fh in direct colour modes (V2E-48) |
| C VBE-85, VBE-86, VBE-89, VBE-90 | banked modes only; linear sets restore the base; PhysBasePtr kept (V2E-22, V2E-38) |
| C S3M-7 | 4F03h after 8201h and 8203h returns 8101h and 8103h (V2E-37) |
| C open question 6 | answered: C101h is accepted (V2E-30) |
| A POST-12 | no base: no linear frame buffer (V2E-23) |
| A CONV-1, CONV-2 | a linear mode is the second exception: CR58 bit 4 = 1 at the program's request, CR59/CR5A keep the base (V2E-31, V2E-35) |
| B MODE-131, MODE-146, MODE-144 | unchanged for banked and VGA sets, also after a linear mode (V2E-35) |
| B MODE-132 | 4AE8h bit 4 stays 0 in a linear mode; linear addressing comes from CR58 bit 4 (V2E-31) |

## Sources disagree

- **The 4F09h entry order.** VBE20 4.12 gives "Alignment byte, Red byte, Green byte, Blue byte";
  RBIL table 00086 and VGADOC VESA.TXT list red at offset 0, green, blue, alignment at 3. V2E-51
  reads VBE20 as a doubleword with the alignment byte high, so blue is at offset 0. VBE 3.0 (the
  owner's copy, [`readings.md`](readings.md) item 6) is read where it clarifies 2.0 and may confirm it.
- **The OEM strings.** VBE20 4.3 says the vendor, product and revision strings "may be contained in the
  VbeInfoBlock or the VBE implementation", and also that they "are copied into this area" (OemData).
  V2E-15 copies them, which meets both readings.
- **Setting modes not in the list.** VBE20 3 says modes "may only be set if the mode exists in the
  VideoModeList" (81FFh excepted) and 4.5 "should not set modes not listed", while 3 also lets the
  standard modes be set with BH = 0. Part C VBE-42 and S3M-7 keep their answers; bit 14 with them is
  refused (V2E-30).
- **4F07h near the end of memory.** VBE20 4.10 says the set "should fail" when the start coordinates "do
  not allow for a full page of video memory or the hardware does not support memory wrapping". Part
  C VBE-65 accepts a start inside the register range, also when the page runs past the end of the
  memory, and V2E-46 and V2E-47 keep VBE-65's limits; a BIOS that refuses such a start follows 4.10
  more closely.
- **ModeInfoBlock offset 1Eh.** VBE20 4.4 says the reserved byte "will always be set to one"; RBIL
  table 00079 says 00h for VBE 1.0-2.0. Part C keeps 01h.

## Open questions

Observable black-box questions and owner choices only; they are not requirements. None blocks the
clean side: each row names the answer it uses until the owner decides.

3. **[Open decision (owner), with an observation]** OffScreenMemOffset and OffScreenMemSize (V2E-24,
   V2E-25): the memory after the first image (this part), after all NumberOfImagePages + 1 images,
   or 0 and 0; and in the planar modes, per-plane values or 0 (this part). The VBE 2.0 BIOS of the
   section above reports OffScreenMemOffset = 0 and OffScreenMemSize = 0 in every mode.
4. **[Open observation - card/bench]** 4F07h and 4F09h BL = 80h (V2E-47, V2E-53): the bound of the
   retrace wait (for example two frames of the slowest listed mode), and whether a whole 256-entry
   load fits one vertical retrace interval of the listed modes on these chips or needs the screen-off
   bit.

<!-- -->

6. **[Open decision (owner), with an observation]** 4F09h in a direct colour mode (V2E-55): 034Fh
   (this part, as 4F08h), or 004Fh writing the DAC although the picture does not use it, for
   programs that load a palette after every mode set and stop on an error. The VBE 2.0 BIOS of the
   section above accepts 4F09h BL = 00h in a direct colour mode (AX = 004Fh).
7. **[Open decision (owner), with an observation]** The 4F0Ah port list (V2E-62): every port the
   fragments use, VGA ports included (this part), or only non-VGA ports (the intro of 4.13), which
   for these fragments leaves the list empty (+06h = 0000h). The VBE 2.0 BIOS of the section above
   gives no list (+06h = 0000h).
8. **[Open question - sources]** The unit of the display start address in the protected mode 07h call
   (V2E-63): a byte offset in video memory, or the value the CRTC start registers hold (4-byte units
   in the packed and direct modes). VBE20 says only "display start address" and that the program
   "must keep track of the color depth and scan line length"; a public client that uses the call, or
   the VBE 3.0 wording, would settle it.
9. **[Open decision (owner), with an observation]** Mode 81FFh (V2E-81): offered or not, and its
   ModeInfoBlock (packed, 1 byte per pixel, a width and pitch that cover M, windows as 101h, D7 as
   the LFB-capable modes). The VBE 2.0 BIOS of the section above does not implement 81FFh as a mode
   of its own.
