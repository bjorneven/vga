# Trio32/Trio64, Trio64V+ and Trio64V2: linear addressing, the window registers, PCI Base Address 0 (extract)

Sources:
- S3 Trio32/Trio64 Integrated Graphics Accelerators, March 1995,
  [`datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf`](../../../../datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf)
  (13.1, CR58, CR59-5A, CR6A, 4AE8h, PCI Base Address 0, 14.7 3C9h);
- S3 Trio64V+ data book DB018-A, July 1995,
  [`datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf`](../../../../datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf)
  (15.1, 15.3.2, CR53, CR58, CR59-5A, Base Address 0);
- S3 Trio64V2/DX & GX data book ([`datasheets/s3/markdown/trio64v2-dx-gx.pdf.md`](../../../../datasheets/s3/markdown/trio64v2-dx-gx.pdf.md),
  3.5, CR87).

Used for part E ([`spec-e-vbe2.md`](../spec-e-vbe2.md)): the state of linear addressing after a VBE 2.0
linear mode set and the differences between the chips. ASCII transcription (the scans' OCR errors
lightly corrected); prefer the PDFs on any conflict.

## Trio32/Trio64 13.1: direct bitmap accessing, linear addressing

"Enhanced mode operation must be enabled before linear addressing is enabled. This means that bit 0
of 4AE8H is set to 1 to enable Enhanced mode functions and bit 3 of CR31 is set to 1 to specify
Enhanced mode memory mapping."

"The Trio32 provides linear addressing of up to 2 MBytes of display memory. The Trio64 provides
linear addressing of up to 4 MBytes of display memory. Linear addressing of more than 64 KBytes
requires that the CPU be operated in 386 protected mode."

"The Graphics Engine busy flag, bit 9 of 9AE8H, should be verified to be 0 (not busy) before linear
addressing is enabled by setting bit 4 of CR58 or bit 4 of 4AE8H to 1. The size of the linear
address window is set via bits 1-0 of CR58. The base address for the linear addressing window is set
via CR59 and CR5A (or via the Base Address 0 (Index 10H) PCI configuration register for PCI systems)."

"The linear addressing window size can be set to 64 KBytes. The base address for the window is set
by programming bits 31-16 of the window position in CR59-CR5A. This allows the CPU to be operated in
real mode. If bit 0 of CR31 is set to 1, the memory page offset (64K bank) specified in bits 5-0 of
CR6A is added to the linear addressing window position base address".

## Trio32/Trio64 CR58 (Linear Address Window Control), power-on default 00h

- Bits 1-0 LAW-SIZE: 00 = 64 KBytes (default), 01 = 1 MByte, 10 = 2 MBytes, 11 = 4 MBytes "(Trio64
  only - not a valid setting for the Trio32)".
- Bit 4 ENB LA: 0 = disable linear addressing (default), 1 = enable. "Enabling linear addressing
  disables access to the A000H-AFFFH region unless banking is enabled via bit 0 of CR31, the window
  size is set to 64K via bits 1-0 of this register and A000H is specified as the base in CR59-5A."
- Bit 3 address latch delay (VL-Bus only); bit 7 RAS precharge adjust; bits 2, 6-5 reserved.

VGADOC S3.TXT, CR58 bits 0-1 ([`standards/thoegersen/S3.TXT`](../../../../standards/thoegersen/S3.TXT)):
"Linear Address Window Size. Must be less than or equal to video memory size."

## Trio32/Trio64 CR59-CR5A (Linear Address Window Position), power-on default 0000h

"CR59 contains the upper byte (15-8) and CR5A contains the lower byte (7-0). These registers specify
the Linear Address Window Position in 32-bit CPU address space. The Linear Address Window resides on
a 64KB, 1MB, 2MB or 4MB (Trio64 only) memory boundary (size-aligned boundary). Some LSBs of this
register ... are ignored because of the size-aligned boundary scheme." (1 MB: position bits 19-16
ignored; 2 MB: bits 20-16; 4 MB: bits 21-16.)

"Bits 31-23 are common with bits 31-23 of the base address programmed into the PCI Base Address 0
register at address 10H-12H. Writes to these bits in either register will also be written to the
other. In general, the bits should be programmed via the PCI configuration register. Writes to CR59
and CR5A should be read-modify-writes that do not change bits 31-23."

"If a 64K window is specified and bit 0 of CR31 is set to 1, bits 5-0 of CR6A specify the 64K page
of display memory to be accessed through a 64K window located at the address specified in these
registers."

## Trio32/Trio64 4AE8h (Advanced Function Control), read/write, power-on default 0000h

- Bit 0: 0 = enable VGA and VESA planar (4 bits/pixel) modes; 1 = enable all other modes (Enhanced
  and VESA non-planar).
- Bit 2: 0 = 8 or more bits/pixel enhanced modes; 1 = 4 bits/pixel enhanced modes.
- Bit 4 LA, enable linear addressing: "This bit is ORed with bit 4 of CR58 and is equivalent to it."
- Bit 5 MIO, enable memory mapped I/O: "This bit is ORed with bit 4 of CR53 and is equivalent to it."

## Trio32/Trio64 PCI Base Address 0 (configuration offset 10h), power-on default 00000000h

"The Trio32/Trio64 maps the upper 9 bits of the register to the Linear Address Window Position
registers CR59-CR5A. Bit 23 maps to bit 7 of CR5A and bits [31:24] map to bits 7-0 of CR59.
Consequently, these bits map to system address bits [31:23]." Bit 0 memory space indicator (0,
hardwired); bits 2-1 type 00 (anywhere in 32-bit space, hardwired); bit 3 prefetchable 0 (hardwired);
bits 22-4 reserved; bits 31-23 base address 0. "Writes to CR59 and CR5A will also update this field."

## Trio32/Trio64 14.7, 3C9h (DAC data)

"To prevent 'snow flicker' on the screen, an application reading data from or writing data to the
DAC Data register should ensure that the BLANK input to the RAMDAC is asserted. This can be
accomplished either by restricting data transfers to retrace intervals, checking bit 3 of the Input
Status 1 register (3?AH) to determine when retrace is occurring, or by using the screen-off bit in the
Clocking Mode register of the sequencer (bit 5 of SR1)." The 3C8h/3C7h descriptions: "The least
significant 6 bits of each byte" are transferred. (The Trio64V+ book's 3C9h has the same paragraph.)

## Trio64V+ 15.1 and 15.3.2

15.1 repeats 13.1 ("The Trio64V+ provides linear addressing of up to 4 MBytes"; for real mode the
64 KB window is set to A0000H "by programming bits 31-16 of the window position in CR59-CR5A to
000AH") and adds: "The above discussion applies when the Trio64V+ is programmed for
backwards-compatible MMIO operation."

15.3.2 New MMIO: "available for PCI configurations and provides a 64-MByte addressing window starting
at the base address specified in CR59-5A", 32 MB little endian and 32 MB big endian; in the little
endian half, offset 000 0000h-0FF FFFFh is linear addressing (16M), then image data transfer, PCI
configuration registers, enhanced and streams registers. "The new MMIO (only) is enabled by setting
bits 4-3 of CR53 to 01b ... This is the default for a PCI bus configuration ... VL-Bus configurations
power up with bits 4-3 of CR53 cleared to 00b". "A maximum of 4 MBytes of each address space ... is
usable with the Trio64V+. The base address is taken from bits 31-26 of the linear address window
position (bits 7-2 of CR59 or the high order 6 bits of the PCI Base Address 0) ... the programmer must
also enable linear addressing and specify the window size exactly as required for the old linear
addressing. Note that since only bits 31-26 are used to specify the base address, A0000H cannot be
specified and the 64K banking scheme possible with the old linear addressing cannot be used with the
new linear addressing."

## Trio64V+ CR53 (Extended Memory Control 1)

Bits 4-3 MMIO SELECT: 00 = disable MMIO (default for VL-Bus), 01 = new MMIO (relocatable) enabled
(default for PCI), 10 = Trio64-type MMIO at the window of bit 5, 11 = Trio64-type and new MMIO.
Bits 2-1 big endian byte swap for linear addressing (00 = no swap, default); bit 6 swap nibbles
(0 = no swap, default).

## Trio64V+ CR58 and CR59-5A

CR58 power-on default "See the bit descriptions": bits 1-0 LAW-SIZE 00 = 64 KBytes (default),
01 = 1 MB, 10 = 2 MB, 11 = 4 MB, "The 64K window is not available if new MMIO is enabled (CR53_3 =
1)"; bit 4 ENB LA "0 = Disable linear addressing (Default for VL-Bus) 1 = Enable linear addressing
(Default for PCI Bus)", with the same A000H sentence as the Trio64. CR59-5A: as the Trio64 (bits
31-23 common with Base Address 0, read-modify-write), plus "If new MMIO is enabled (CR53_3 = 1), the
address is taken from bits 31-26 (CR59_7-2) or the high order 6 bits of the PCI Base Address 0
register."

Trio64V+ Base Address 0: "The Trio64V+ maps the upper 6 bits of the register to the Linear Address
Window Position register CR59_7-2. Consequently, these bits map to system address bits [31:26]." Its
bit diagram shows bits 31-26 as the base and bits 25-4 reserved; its text says "Bits 22-4 Reserved,
Bits 31-23 BASE ADDRESS 0".

## Trio64V2/DX & GX 3.5 and CR87

3.5: "Setting CR87_1 to 1 enables 1-cycle linear addressing of video memory. The memory must be
capable of supporting this mode of operation. The default (CR87_1 = 0) is 2-cycle operation if SRA_7
and SR15_7 are set to 1."

CR87 (Miscellaneous Control), power-on default 00h: bit 1 1LA, "0 = Disable 1-cycle linear
addressing, 1 = Enable 1-cycle linear addressing write operation. If this bit is set, the video
memory must be capable of supporting 1-cycle operation." The V2 book does not redefine CR58 or
CR59-5A (its CR58 bit 3 is reserved: no VL-Bus).
