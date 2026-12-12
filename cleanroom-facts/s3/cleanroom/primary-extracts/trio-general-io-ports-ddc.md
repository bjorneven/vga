# The General Input and Output Ports of the Trio family, and the Trio64UV+ serial port (extract)

Sources:

- S3 Trio32/Trio64 Integrated Graphics Accelerators, data book 358/357,
  [`datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf`](../../../../datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf):
  section 3 (pins GD[7:0], SD[15:8], SD[7:0], STWR, STRD), 10.3 and 10.4 (pages 10-3 to 10-6, figures
  10-4 to 10-9), the RAMDAC Write Index register 3C8H (page 14-50), CR55 (page 17-4), CR5C (page 17-8).
- S3 Trio64V+, DB018-A, July 1995,
  [`datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf`](../../../../datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_Accelerator_Jul95.pdf):
  1.4, table 3-1 (pins STWR, GOP[1:0], GPIOSTR), 12.3, 12.4, SR1C (page 16-20), MMFF1C.
- S3 Trio64V2/DX & GX,
  [`datasheets/s3/pdf/trio64v2-dx-gx.pdf`](../../../../datasheets/s3/pdf/trio64v2-dx-gx.pdf): table 2-1
  (GOP[1:0], STWR), 4.1 (SR1C, CR52).
- S3 Trio64UV+, DB024-A, March 1996,
  [`datasheets/s3/pdf/DB024-A_Trio64UV+_UMA_Graphics_Video_Accelerator_Mar1996.pdf`](../../../../datasheets/s3/pdf/DB024-A_Trio64UV+_UMA_Graphics_Video_Accelerator_Mar1996.pdf):
  1 (feature list), table 2-1 (GOP[1:0], STWR, SPCLK, SPD), 4.1 (SR1C, CR6F).

Used for [`docs/cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) T64-GOP-1, T64-GIP-1, T64-DDC-2, VP-GOP-1,
V2-GOP-1, UV-GOP-1 and UV-DDC-1, and through them for part C VBE-116 to VBE-119 and VBE-128 to
VBE-130 ([`spec-c-vbe.md`](../spec-c-vbe.md)). ASCII transcription of the OCR text, lightly
corrected; prefer the PDF on any conflict.

## Trio32/Trio64

### Pins (section 3, "General Data Port")

- GD[7:0] (PCI) "General Data Bus. These signals carry data for BIOS ROM reads, General Output Port
  output and General Input Port input."
- SD[15:8] (VL) "When data is written to the General Output Port register (CR5C), STWR is asserted to
  strobe the contents of this register into the external GOP register. The data is driven via
  SD[15:8]."
- STWR, pin 147: "General Output Port Write Strobe. Write strobe for the General Output Port (CR5C)
  buffer."
- SD[7:0] (VL) "When bit 2 of CR55 is set to 1 to enable the General Input Port function, a read of
  3C8H asserts STRD. This strobes the GIP buffer and drives the contents of this buffer onto SD[7:0]."
- STRD, pin 146: "General Input Port Read Strobe. This signal is asserted to strobe the General Input
  Port buffer when bit 2 of CR55 is set to 1 and the 3C8H port is read."

### 10.3 General Input Port

"The Trio32/Trio64 provides an 8-bit General Input Port (GIP). [...] Bit 2 of the Extended DAC
Control register (CR55) is set to 1 to enable the GIP read function. The data is read from an
external buffer by an I/O read of port 3C8H (the same as the DAC Write Index off-chip register).
When STRD is asserted for a PCI configuration, this data is driven to the Trio32/Trio64 via GD[7:0]
and latched by the rising edge of the internal MCLK preceding deassertion of STRD. The data then
appear almost immediately on AD[7:0]. [...] The entire cycle from assertion of FRAME until data
appears on AD[7:0] is approximately 22-24 SCLKs. When STRD is asserted for a VL-Bus configuration,
the data is immediately placed on SD[7:0]. [...] The entire cycle from assertion of SADS to data
being available on SD[7:0] takes approximately 18-20 SCLKs."

Figure 10-4 (PCI): the GOP latch takes GD[7:0] and is clocked by STWR; its outputs DOUT[7:0] are
"OEM definable data". The GIP buffer takes "OEM definable data" DIN[7:0], its output enable is STRD,
and it drives GD[7:0]. Figure 10-5 (VL-Bus): the same with SD[15:8] into the latch and SD[7:0] out
of the buffer. AC timing table: "General Input Port GD[7:0] setup" 5 ns (the hold time is illegible in this scan; the Trio64V2 book gives 7 ns).

### 10.4 General Output Port

"The Trio32/Trio64 provides an 8-bit General Output Port (GOP). [...] The General Output Port
register (CR5C) can be set to any value by a CPU write. This causes the STWR signal to be asserted
and then deasserted. Deassertion latches data into the GOP latch. For a PCI configuration, the
programmed values are provided to the latch via GD[7:0]. [...] The entire cycle from assertion of
FRAME until latching of data in the GIP [sic] buffer is approximately 8-10 SCLKs. For a VL-Bus
configuration, the programmed values are provided to the latch via SD[15:8]. [...] The entire cycle
from assertion of SADS to latching of data in the GOP buffer takes approximately 6-8 SCLKs. One use
of the GOP is to provide programmable control of external logic."

### RAMDAC Write Index register (3C8H), page 14-50

"If bit 2 of the Extended RAMDAC Control register (CR55) is set to 1 to enable the General I/O Port
read function, a read of 3C8H retrieves data from an external input buffer. The data is transmitted
via GD[7:0] to AD[7:0] for a PCI bus configuration and directly to SD[7:0] for a VL-Bus
configuration."

### CR55, Extended RAMDAC Control Register (EX_DAC_CT), page 17-4

Read/Write, address 3?5H index 55H, power-on default 00H.

"Bit 2 ENB GIR - Enable General Input Port Read. 0 = RAMDAC reads enabled. 1 = General Input Port
read enabled. When this bit is set to 1, the STRD strobe for reading General Input Port data is
generated when 3C8H is read. The data is transmitted via GD[7:0] to AD[7:0] for PCI configurations
and directly to SD[7:0] for VL-Bus configurations." Bits 1-0, 3, 6-5 reserved; bit 4 the hardware
cursor MS/X11 mode; bit 7 TOFF VCLK.

### CR5C, General Output Port Register (GOUT_PORT), page 17-8

Read/Write, address 3?5H index 5CH, power-on default 00H.

"Bits 7-0 GENERAL-OUT-PORT. These bits are user definable. For a PCI configuration, they are driven
onto GD[7:0] when written. For a VL-Bus configuration, they are driven onto SD[15:8] when written.
Writing to this register automatically generates the external buffer strobe STWR."

## Trio64V+

### 1.4 Changes from the Trio64

"The Trio64V+ comes in two configurations, selectable by power-on strapping. Compatible Mode
(compatibility with Trio64); Local Peripheral Bus (LPB) Mode. [...] This data book describes only
how the Trio64V+ operates in LPB mode. In compatible mode, the physical and functional
characteristics of the Trio64V+ are the same as described for the Trio64 in the Trio32/Trio64
Graphics Accelerators Data Book (DB014-A)."

### SR1C, Extended Sequencer register 1C, page 16-20

Read/Write, address 3C5H index 1CH, power-on default 00H. "The bits in this register are effective
only in LPB mode."

Bits 1-0 SIGSEL, Signal Select. For VL: 00 pin 151 ENFEAT, pin 153 ROMCS; 01 pin 151 GPIOSTR, pin
153 ROMCS; 10 pin 151 GOP0, pin 153 ROMCS; 11 pin 151 GOP0, pin 153 GOP1. For PCI: 00 pin 151
ENFEAT, pin 153 ROMEN, pin 190 STWR; 01 pin 151 reserved, pin 153 ROMEN, pin 190 STWR; 10 pin 151
GOP0, pin 153 ROMEN, pin 190 GOP1; 11 pin 151 GOP0, pin 153 ROMEN, pin 190 GOP1. "GOP0 and GOP1 are
bits 0-1 of the General Output Port register (CR5C). When the system powers up with a default value
of 00b for bits 1-0, both pin 151 and pin 153 will be driven high (logic 1)." Bits 7-2 reserved.

### 12.3 General Input Port

"The Trio64V+ provides a 4-bit General Input Port (GIP) for PCI configurations as part of its LPB
function. [...] 1. Disable all other LPB uses. 2. Enable driving of the desired input data onto
LD[7:4]. 3. If the LPB General Output Port function is also in use, ensure that the correct output
data is programmed in MMFF1C_3-0. 4. Program SR1C_1-0 to 01b. 5. Write (anything) to CR5C. The data
on LD[7:4] are latched 2 DCLKs later into MMFF1C_7-4. (This also drives the contents of MMFF1C_3-0
onto LD[3:0] and generates the STWR pulse on pin 190. The input data is latched on the rising edge
of STWR.) 6. Disable driving of input data onto LD[7:4]."

"The Trio64V+ provides an 8-bit GIP for VL-Bus configurations. [...] 1. Set bit 2 of CR55 to 1 to
enable the GIP read function. 2. Program SR1C_1-0 to 01b to enable output of GPIOSTR on pin 151.
3. The data is read from an external buffer by a read of port 3C8H (the same as the DAC Write Index
off-chip register). When GPIOSTR is asserted, the data is immediately placed on SD[7:0]. [...]
approximately 18-20 SCLKs."

### 12.4 General Output Port

"The Trio64V+ provides a 4-bit General Output Port (GOP) for PCI configurations as part of its LPB
function. [...] 1. Disable all other LPB uses. 2. Program the desired output in MMFF1C_4-0 [sic]. 4.
Program SR1C_1-0 to 01b to enable output of STWR on pin 190. 5. Write (anything) to CR5C. The data in
MMFF1C_3-0 are immediately driven onto LD[3:0] and the STWR pulse is generated. The rising edge of
STWR (2 DCLKs after it is asserted) can be used to latch the data into an external device. The data
is held valid for 1/2 DCLK after this edge."

"The Trio64V+ also provides a 2-bit GOP on dedicated pins for PCI configurations. To implement this:
1. Set SR1C_1 to 1. 2. Program the desired output in CR5C_1-0. This statically drives the state of
CR5C_0 onto pin 151 and the state of CR5C_1 onto pin 190. These pins will continue to reflect the
register bit states as long as SR1C_1 = 1. The values in CR5C_1-0 can be reprogrammed at any time."

"The Trio64V+ provides an 8-bit GOP for VL-Bus configurations. [...] Whatever is programmed to
CR5C_7-0 is immediately provided to the latch via SD[15:8]. [...] approximately 6-8 SCLKs. [...] The
Trio64V+ also provides a 2-bit GOP on dedicated pins for VL-Bus configurations. [...] Set SR1C_1-0
to 11b [...] CR5C_0 onto pin 151 and [...] CR5C_1 onto pin 153 [...] If ROMCS is required, a 1-bit
GOP is available by programming SR1C_1-0 to 10b. [...] Pins 151 and 190 are driven high on power-up
for PCI configurations. Thus, external devices with active low enables will not be enabled when
connected to these pins."

### MMFF1C, LPB General Input/Output Port

Read/Write (see bits), address FF1CH, power-on default undefined. "This register is available only
for PCI bus configurations." Bits 3-0 "LPB General Purpose Output Data Port. These bits are driven
onto the LPB LD[3:0] lines whenever a write is performed to CR5C. STWR is asserted (low) at this
time for use as an enable strobe for latching the data into an external buffer." Bits 7-4 "LPB
General Purpose Input Data Port (Read only). Whenever a write is performed to CR5C, STWR is asserted
(low). This strobe can be used to enable a register to drive data onto any or all of the LD[7:4]
lines. This data is then latched into these bits." Bits 31-8 reserved.

## Trio64V2/DX & GX

Table 2-1: "GOP[1:0] O General Output Port Bits 1-0. If SR1C_1 is set to 1, the value of CR5C_0 is
output on pin 151 (GOP0) and the value of CR5C_1 is output on pin 190 (GOP1)." "STWR O Strobe Write.
If SR1C_1 is cleared to 0, this signal is asserted whenever a write is made to CR5C. It is used to
enable a General Output Port latch."

4.1 Register changes: "SR1C 1-0 The VL-Bus selections are eliminated." "CR52 2 No VL-Bus General
Input Port."

## Trio64UV+

Section 1, feature list: "Relocation of Serial Port register to I/O port via power-on strapping".

Table 2-1: "GOP[1:0] O General Output Port Bits 1-0. If SR1C_1 is set to 1, the value of CR5C_0 is
output on pin 196 (GOP0) and the value of CR5C_1 is output on pin 198 (GOP1)." "STWR O Strobe Write.
If SR1C_1 is cleared to 0, this signal is asserted whenever a write is made to CR5C. It is used to
enable a General Output Port latch." "SPCLK I/O Serial Port Clock. This is the clock for serial data
transfer, either for I2C or DDC2 monitor data communications. As an output, it is programmed via
MMFF20_0. As an input, its status is read via MMFF20_2. In either case the serial port must be
enabled by setting MMFF20_4 to 1." "SPD I/O Serial Port Data. [...] As an output, it is programmed
via MMFF20_1. As an input, its status is read via MMFF20_3. In either case the serial port must be
enabled by setting MMFF20_4 to 1."

4.1 Registers changed: "SR1C 1-0 The VL-Bus selections are eliminated." "CR6F 0 Reserved
(hardwired to select LPB mode)." "CR6F 2-1 Reserved (with no strapping, remapping the Serial Port
register to an I/O port is not useful)."

The feature list and 4.1 disagree on the I/O relocation of MMFF20 on the Trio64UV+.
