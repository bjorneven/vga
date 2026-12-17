# VBE 2.0: the 2.0 information blocks, the linear frame buffer, functions 09h and 0Ah (extract)

Source: VESA BIOS Extension (VBE) Core Functions, Version 2.0, Document Revision 1.1
([`standards/vesa/vbe20.pdf`](../../../../standards/vesa/vbe20.pdf)), sections 3, 4.1, 4.3 to 4.13
and Appendix 4 (A4.1, A4.2, A4.4). Used for part E
([`spec-e-vbe2.md`](../spec-e-vbe2.md)), the VBE 2.0 rows V2E-n.

ASCII transcription of the rule-carrying sentences (quoted) with short paraphrase between them.
Section numbers are those of the PDF (4.3 is function 00h, 4.4 function 01h, and so on). Prefer the
PDF on any conflict.

## 3 VBE mode numbers: bit 14

D0-D8 mode number; D9-D13 "Reserved by VESA for future expansion (= 0)"; "D14 = Linear/Flat Frame
Buffer Select. If D14 == 0, Use VGA Frame Buffer. If D14 == 1, Use Linear/Flat Frame Buffer"; D15
preserve display memory.

"Note that modes may only be set if the mode exists in the VideoModeList pointed to by the
VideoModePTR returned in Function 00h. The exception to this requirement is the mode number 81FFh."
Mode 81FFh "is a special mode designed to preserve the current memory contents and give access to
the entire video memory ... It is recommended that this mode be packed pixel in format, and a
ModeInfoBlock must be defined for it. However, it should not appear in the VideoModeList."

## 4.1 Return status

AL == 4Fh: function is supported; AL != 4Fh: not supported. AH == 00h successful, 01h failed,
"02h: Function is not supported in the current hardware configuration", "03h: Function call invalid
in current video mode". "Applications should treat any non-zero value in the AH register as a
general failure condition".

## 4.3 Function 00h: the VbeInfoBlock

"The VbeInfoBlock information block size is 256 bytes for VBE 1.x, and 512 bytes for VBE 2.0."
Input ES:DI; "VbeSignature should be set to 'VBE2' when function is called to indicate VBE 2.0
information is desired and the information block is 512 bytes in size". "All other registers are
preserved."

Layout: 00h VbeSignature (4 bytes), 04h VbeVersion (word, 0200h), 06h OemStringPtr (dword),
0Ah Capabilities (4 bytes), 0Eh VideoModePtr (dword), 12h TotalMemory (word); added for 2.0:
14h OemSoftwareRev (word), 16h OemVendorNamePtr, 1Ah OemProductNamePtr, 1Eh OemProductRevPtr
(dwords), 22h Reserved (222 bytes, "Reserved for VBE implementation scratch area"), 100h OemData
(256 bytes, "Data Area for OEM Strings").

- VbeSignature: "Upon return from VBE Function 00h, this field should always be set to 'VESA' by
  the VBE implementation."
- VbeVersion: "a BCD value which specifies what level of the VBE standard is implemented in the
  software ... The BCD value for VBE 2.0 is 0200h".
- OemStringPtr: "This pointer may point into either ROM or RAM ... VBE 2.0 BIOS implementations must
  place this string in the OemData area within the VbeInfoBlock if 'VBE2' is preset in the
  VbeSignature field on entry to Function 00h. This makes it possible to convert the RealMode address
  to an offset within the VbeInfoBlock for Protected mode applications." A length below 256 bytes is
  recommended.
- Capabilities: D0 = 0 DAC fixed at 6 bits per primary, 1 switchable to 8; D1 = 0 controller is VGA
  compatible, 1 not; D2 = 0 normal RAMDAC operation, 1 "When programming large blocks of information
  to the RAMDAC, use the blank bit in Function 09h"; D3-31 reserved. "The DAC must always be restored
  to 6 bits per primary as default upon a mode set." D2 is "for older style RAMDACs, where
  programming the RAM values during display time causes a 'snow-like' effect".
- VideoModePtr: "VBE 2.0 BIOS implementations must place this mode list in the Reserved area of the
  VbeInfoBlock or have it statically stored within the VBE implementation if 'VBE2' is preset".
- OemSoftwareRev: BCD, high byte major, low byte minor; "This field is only filled in when 'VBE2'
  is preset".
- OemVendorNamePtr, OemProductNamePtr, OemProductRevPtr: pointers to null-terminated strings (vendor
  of the board product; product name of the board; "revision or manufacturing level of the display
  controller board product"). Each: "(This string may be contained in the VbeInfoBlock or the VBE
  implementation.) This field is only filled in when 'VBE2' is preset ... the length of the strings
  OemProductRev, OemProductName and OemVendorName (including terminators) summed, must fit within a
  256 byte buffer; this is to allow for return in the OemData field if necessary."
- Reserved: "a space reserved for dynamically building the VideoModeList if necessary ... Application
  software should not assume that information in this field is valid."
- OemData: "used to return OEM information returned by VBE Function 00h when 'VBE2' is preset ...
  The OemVendorName string, OemProductName string and OemProductRev string are copied into this area
  by the VBE implementation. This area will only be used by VBE implementations 2.0 and above when
  'VBE2' is preset".
- A4.4.2: "VBE should fill any unused portion of the structure with zeros." "If the RAMDAC is an
  older style RAMDAC with the possibility of 'snow' during programming, the VBE 2.0 implementation
  must place a 1 in bit 2 of the Capabilities field."

## 4.4 Function 01h: the ModeInfoBlock (2.0 fields)

ModeAttributes, new bits: D5 "VGA compatible mode" (0 = yes, 1 = no: "no assumptions should be made
about the availability of any VGA registers"); D6 "VGA compatible windowed memory mode is available"
(0 = yes, 1 = no); D7 "Linear frame buffer mode is available" (0 = no, 1 = yes): "If this bit is set,
the display controller can be put into a flat memory model by setting the mode (VBE Function 02h)
with the Flat Memory Model bit set." Table: D7 D6 = 0 0 windowed only, 0 1 n/a, 1 0 both windowed
and linear, 1 1 linear only. D8-D15 reserved.

Mandatory for VBE 2.0 and above: 28h PhysBasePtr (dword) "a 32-bit physical address of the start of
frame buffer memory when the controller is in flat frame buffer memory mode. If this mode is not
available, then this field will be zero."; 2Ch OffScreenMemOffset (dword) "a 32-bit offset from the
start of the frame buffer memory. Extra off-screen memory that is needed by the controller may be
located either before or after this off screen memory"; 30h OffScreenMemSize (word) "the amount of
available, contiguous off-screen memory in 1k units, which can be used by the application";
32h Reserved, 206 bytes. NumberOfImagePages "should only be used for determining the additional
display pages ... to determine the available off screen memory, use OffScreenMemOffset and
OffScreenMemSize". Unused fields are zeroed, "always returning exactly 256 bytes".

## 4.5 Function 02h: bit 14 and the clear

"If bit D14 is set, the mode will be initialized for use with a flat frame buffer model. The base
address of the frame buffer can be determined from the extended mode information returned by VBE
Function 01h. If D14 is set, and a linear frame buffer model is not available then the call will
fail." "If bit D15 is not set, all reported image pages, based on Function 00h returned information
NumberOfImagePages, will be cleared to 00h in graphics mode, and 20 07 in text mode. Memory over and
above the reported image pages will not be changed. If bit D15 is set, then the contents of the frame
buffer after the mode change is undefined." "VBE BIOS 2.0 implementations should also update the BIOS
Data Area 40:87 memory clear bit so that VBE Function 03h can return this flag."

## 4.6 Function 03h

Output BX: D0-D13 mode number; "D14 = 0 Windowed frame buffer model, =1 Linear/flat frame buffer
model"; "D15 = 0 Memory cleared at last mode set, =1 Memory not cleared at last mode set". "Version
2.x Note: Unlike version 1.x VBE implementations, the memory clear flag will be returned." "The mode
number returned must be the same mode number used in the VBE Function 02h mode set."

## 4.8 Function 05h in a linear mode; the far call

"VBE BIOS Implementation Note: If this function is called while in a linear frame buffer memory
model, this function must fail with completion code AH=03h." The direct far call "uses the same
parameters as VBE Function 05h including AX and for VBE 2.0 implementations will return the correct
Return Status" (4.4, WinFuncPtr); "In VBE 2.0 implementations, the BIOS will return the correct Return
Status, and therefore the application must assume that AX and DX will be destroyed."

## 4.9 Function 06h: BL = 02h and 03h

BL = 02h "Set Scan Line Length in Bytes" (CX = desired width in bytes); BL = 03h "Get Maximum Scan
Line Length". Output for all: BX bytes per scan line, CX actual pixels per scan line, DX maximum
number of scan lines. "The next larger value will be selected that will accommodate the desired
number of pixels or bytes". "On a failure to set scan line length by setting a CX value too large,
the function will fail with error code 02h." "The value returned when BL=03h is the lesser of either
the maximum line length that the hardware can support, or the longest scan line length that would
support the number of lines in the current video mode."

## 4.10 Function 07h: BL = 80h

BL = 00h set, 01h get, "80h Set Display Start during Vertical Retrace". "If the requested Display
Start coordinates do not allow for a full page of video memory or the hardware does not support
memory wrapping, the Function call should fail and no changes should be made."

## 4.11 Function 08h

"This function will return failure code AH=03h if called in a direct color or YUV mode." "If the
display controller hardware is not capable of selecting the requested palette width, then the next
lower value that the hardware is capable of will be selected."

## 4.12 Function 09h: set/get palette data

"This required function ...". Input: BL = 00h set palette data, 01h get palette data, 02h set
secondary palette data, 03h get secondary palette data, 80h "Set Palette Data during Vertical Retrace
with Blank Bit on"; CX number of palette registers to update ("to a maximum of 256"); DX first of the
palette registers to update; ES:DI table of palette values. "Format of Palette Values: Alignment
byte, Red byte, Green byte, Blue byte". "if a secondary palette does not exist in a implementation
and these calls are made, the VBE implementation will return error code 02h." "When in 6 bit mode,
the format of the 6 bits is LSB". "When this [80h] is requested the VBE implementation will program
the DAC with blanking on."

## 4.13 Function 0Ah: the protected mode interface

"This required function call returns a pointer to a table that contains code for a 32-bit protected
mode interface that can either be copied into local 32-bit memory space or can be executed from ROM
providing the calling application sets all required selectors and I/O access correctly." Input
AX = 4F0Ah, BL = 00h. Output AX status, ES real mode segment of the table, DI its offset, CX "Length
of Table including protected mode code in bytes (for copying purposes)".

Table: +00h word offset (in the table) of the protected mode code for function 5 (set window);
+02h for function 7 (set display start); +04h for function 9 (set primary palette data); +06h word
offset of the ports and memory locations "that the application may need I/O privilege for.
(Optional: if unsupported this must be 0000h)"; then the rest of the table and the code. Sub-table:
ports (words), terminated by FF FF; then memory locations (4 bytes) with a length (2 bytes),
terminated by FF FF (examples: `DE 03 DF 03 FF FF 00 E8 0D 00 00 02 FF FF`, `DE 03 DF 03 FF FF FF
FF`). The intro calls them "Non-VGA Port and Memory locations"; 4.2: "the current I/O permission bit
map must allow access to the I/O ports that the VBE may need to access. This can be found in the
Sub-Table".

Notes: "All protected mode functions should end with a near RET (as opposed to FAR RET)"; the Sub-table
"does not include the Frame Buffer Memory location"; "The protected mode code is assembled for a
32-bit code segment"; "If the memory location is zero, then only I/O mapped ports will be used";
"Currently undefined registers may be destroyed with the exception of ESI, EBP, DS and SS";
"Applications must use the same registers for the Function 05h and Function 09h protected mode
interface that it would use in a real mode call. This includes the AX register." Function 07h in
protected mode: AX = 4F07h, BL = 00h or 80h, "CX = Bits 0-15 of display start address, DX = Bits
16-31 of display start address. The protected mode application must keep track of the color depth
and scan line length to calculate the new start address."

## Appendix 4: what a 2.0 implementation must have

- A4.1.1: "VBE Functions 00h-0Ah are required; all other functions are optional. There are no
  absolutely required modes, or mode capabilities, since these will vary according to the hardware
  and applications."
- A4.1.2: "For compliance certification, Functions 00-0Ah must be implemented in the ROM." A "stub"
  (an empty mode list, only function 00h) is "not VBE 2.0 compliant".
- A4.3.1: "each VBE function must be implemented without the use of any local data."
- A4.4.1: "BIOS developers should refrain from defining their own return codes"; "VESA strongly
  recommends the preservation of the Graphics Controller indexes."
- A4.4.4: "If D7 is set for an IBM compatible mode when calling this function, this mode set should
  fail."
- A4.2: "If a BIOS offers only the flat frame buffer version of one of the modes which have
  VESA-defined numbers, it may be advisable to use an OEM-defined number for that mode instead."
