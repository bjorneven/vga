# Trio64V+ data book DB018-A: the serial port MMFF20 and the Trio64-type MMIO window (extract)

Source: S3 Trio64V+ Integrated Graphics/Video Accelerator, DB018-A, July 1995,
[`datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf`](../../../../datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf):
12.6 "Serial Communications Port" (page 12-11), 15.3.1 (pages 15-4, 15-5: table 15-1 and the
Trio64-type MMIO window), BEE8H index E bit 9 (page 20-19), CR53 bits 5-3 (page 19-3), CR6F bits 2-1
(page 19-16) and the Serial Port register MMFF20 (pages 22-9, 22-10). The Trio64V2/DX & GX book does
not redefine any of these (its 4.1 changes CR6F bits 0 and 3 only, CR53 bits 4-3 only for the
VL-Bus, and of BEE8H index E only the power-on default), so they hold on the Trio64V2 too
([`cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) "Inheritance"). Used for chip-rules VP-DDC-1, V2-DDC-1
and part C VBE-121 to VBE-127 (4F15h on the Trio64V2/DX, milestone 7), and for part B MODE-153 and
part A open question 16 (MM81EC written through the window, never read there; the access widths of
page 15-5 are given for the Enhanced command registers, not for MM81EC).

ASCII transcription of the scan's text layer (OCR errors such as "12C" for I2C and "Tri064" for
Trio64 corrected). Prefer the PDF on any conflict.

## 12.6 Serial communications port (page 12-11)

"A serial communications port is implemented in the MMFF20 register. Bit 4 is set to 1 to enable the
interface. The clock is written to bit 0 (= 0) and data to bit 1 (= 0), driving the SPCLK and SPD
pins low respectively. The state of the SPCLK pin can be read via bit 2 and the state of the SPD pin
can be read via bit 3. ...

Typical uses for the serial port are for DDC monitor communications and I2C interfacing. ...

If PD26 is strapped low at reset, strapping of PD25 selects either E2H (PD25 pulled high) or E8H
(PD25 pulled low) as the I/O port address for the serial port register MMFF20. This allows the ports
to be used for serial communications, typically I2C, when the Trio64V+ is not enabled."

## Serial Port (MMFF20) (pages 22-9, 22-10)

"Read/Write Address: FF20H Power-on Default: 00000000H
This register can also be accessed at I/O ports E2H or E8H. See the Serial Communications Port
description in Section 4."

- Bit 0 SCW, Serial Clock Write: "0 = Pin 205 is driven low; 1 = Pin 205 is tri-stated. Pin 205
  carries the DDC/I2C clock ... When pin 205 is tri-stated, other devices may drive this line. The
  actual state of the pin is read via bit 2 of this register."
- Bit 1 SDW, Serial Data Write: "0 = Pin 206 is driven low; 1 = Pin 206 is tri-stated" (the data
  line, read via bit 3).
- Bit 2 SCR, Serial Clock Read (Read Only): "0 = Pin 205 is low; 1 = Pin 205 is tri-stated (no
  device is driving this line)".
- Bit 3 SDR, Serial Data Read (Read Only): "0 = Pin 206 is low; 1 = Pin 206 is tri-stated (no device
  is driving this line)".
- Bit 4 SPE, Serial Port Enable: "0 = Use of bits 1-0 of this register disabled; 1 = Use of bits 1-0
  of this register enabled".
- Bits 7-5 reserved; bits 12-8 B0M-B4M, read-only mirrors of bits 4-0; bits 31-13 reserved.

## CR6F bits 2-1 (page 19-16; strapped from PD26-PD25 at reset)

"Bit 1 IOSEL - Serial Port I/O Address Select (read/write): 0 = MMFF20 is accessed at I/O address
000E8H; 1 = MMFF20 is accessed at I/O address 000E2H. Bit 2 of this register must be cleared to 0
for this bit to have effect.

Bit 2 IOEN - Serial Port Address Type Select (read/write): 0 = MMFF20 is accessed at the I/O port
defined in bit 1 of this register or at its MMIO address; 1 = MMFF20 is accessed at its MMIO address
only (no I/O). Enabling I/O access allows the serial port to be used for I2C communications when the
Trio64V+ is disabled."

## 15.3.1 and CR53: the Trio64-type MMIO window (pages 15-4, 15-5, 19-3)

Table 15-1 gives each enhanced register's memory address as "MMIO = Axxxx", xxxx being its I/O
address.

"Accesses to the Enhanced command registers are made to particular locations in the A8000H to AFFFFH
address range as shown in Table 15-1. Both 16-bit reads and writes are supported. Only 32-bit writes
(bit 9 of BEE8H_E set to 1) are supported." (page 15-5)

BEE8H index E, bit 9, CMR 32B, "Select 32-Bit Command Registers": "This bit applies to programmed
I/O accesses only and is a don't care for MMIO accesses." (page 20-19)

"The Trio64V+ supports the Trio64 MMIO scheme when bits 4-3 of CR53 are programmed to 10b and bit 5
of CR53 is cleared to 0. In addition, the new LPB and Streams Processor registers are also accessible
in the A8000H - AFFFFH window. If bit 5 of CR53 is set to 1, the registers are accessible in the
B8000H - BFFFFH window. However, image writes cannot be made to B0000H - B7FFFH. This region and the
entire A0000H - AFFFFH region are left free for VGA memory and other uses."

CR53 bits 4-3, MMIO SELECT: "00 = Disable MMIO (Default for VL-Bus); 01 = New MMIO (relocatable)
enabled (Default for PCI); 10 = Trio64-type MMIO enabled at window selected by bit 5 of this
register; 11 = Trio64-type MMIO and new MMIO enabled". Bit 5, MMIO WIN: "0 = Trio64-type MMIO window
enabled at A8000H - AFFFFH. A0000H - A7FFF available for image transfers (Default); 1 =
Trio64-type MMIO window enabled at B8000H - BFFFFH. A0000H - B7FFFH are not used (no image transfer
area). Bits 4-3 of this register must be programmed to 10b for this bit to be effective."
