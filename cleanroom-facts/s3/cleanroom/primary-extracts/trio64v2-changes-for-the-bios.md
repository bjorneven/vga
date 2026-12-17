# Trio64V2/DX & GX data book: the changes from the Trio64V+ that a BIOS meets (extract)

Source: S3 Trio64V2/DX & GX Graphics/Video Accelerators, preliminary, April 1997,
[`datasheets/s3/pdf/trio64v2-dx-gx.pdf`](../../../../datasheets/s3/pdf/trio64v2-dx-gx.pdf): the
feature list (page 1-2), 1.4 and 1.5 (pages 1-4, 1-5), table 2-1 SPCLK and SPD (page 2-7), 3.1 and
3.1.2 (pages 3-1, 3-2), 3.2.5 (page 3-4), 3.5 and 3.6 (page 3-6), section 4.1 (pages 4-1 to 4-5,
the rows a BIOS meets), section 4.2 (pages 4-6 to 4-13, the registers a BIOS meets) and table 5-7
with its notes (page 5-4). Used for [`cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) V2-ID-1, V2-PLL-1
to V2-PLL-3, V2-CLK-1, V2-CLK-2, V2-MEM-1, V2-MEM-2, V2-MEM-4, V2-REG-1 to V2-REG-6 and V2-DDC-1,
part A POST-51 to POST-60, part B MODE-154 to MODE-161 and part C VBE-121 to VBE-127 (milestone 7).
The PCI subsystem ID (3.8) is in its own extract,
[`trio64v2-3.8-pci-subsystem-id.md`](trio64v2-3.8-pci-subsystem-id.md). The SGRAM rows (3.1.1, CR88,
CR68 bits 3-2, CR6F bit 3) are left out: the GX is outside the project's target.

ASCII transcription of the text layer (a division sign the text layer drops is written "/"). Prefer
the PDF on any conflict.

## Feature list (page 1-2), "High-Performance Memory Interface"

"64-bit interface
Supports 1-, 2-, or 4-MByte frame buffer (4 MBytes only with fast page/EDO DRAMs)
Supports fast page mode DRAM (66 MHz), 1-cycle EDO DRAM (60 MHz - 480 MB/s bandwidth), 256Kx32
SGRAM (66 MHz - 528 MB/s bandwidth)"

"High Non-Interlaced Screen Resolution Support: 1280x1024x256 colors at 85 Hz refresh;
1024x768x64K colors at 85 Hz refresh; 800x600x16.7M colors at 85 Hz refresh"

## 1.4 Changes from the Trio64V+ (pages 1-4, 1-5)

"The Trio64V2/DX is a pin-compatible and software-backward-compatible upgrade to the Trio64V+. It
has the same DRAM options as the Trio64V+ and is designed primarily to provide improved video
performance."

"Fast page mode operation is supported at 66 MHz and 1-cycle EDO operation is supported at 60 MHz."

"The following Trio64V+ features are not supported: VL-Bus; CL-480 interface; Trio64-compatible VAFC;
Trio64-compatible mode"

## 1.5 About this data booklet (page 1-5)

"For the most part, this data booklet describes how the Trio64V2 differs from the Trio64V+.
Therefore, users will also need the Trio64V+ data book."

## Table 2-1, pin descriptions (page 2-7)

"SPCLK I/O Serial Port Clock. This is the clock for serial data transfer, either for I2C or DDC2
monitor data communications. As an output, it is programmed via MMFF20_0. As an input, its status
is read via MMFF20_2. In either case the serial port must be enabled by setting MMFF20_4 to 1.

SPD I/O Serial Port Data. This is the data signal for serial data transfer, either for I2C or DDC2
monitor data communications. As an output, it is programmed via MMFF20_1. As an input, its status
is read via MMFF20_3. In either case the serial port must be enabled by setting MMFF20_4 to 1."

## 3.1 Memory support (page 3-1) and 3.1.2 DRAM speed (page 3-2)

"Fast page or EDO DRAMs are still supported as an alternative and can be operated at a higher MCLK
speed than allowed by the Trio64V+. This is true for both the Trio64V2/DX and Trio64V2/GX."

"3.1.2 DRAM Speed. The maximum MCLK rate is 66 MHz for fast page operation and 60 MHz for 1-cycle
EDO operation."

## 3.2.5 FIFO fetching enhancements (page 3-4)

"Several enhancements have been added to optimize the use of memory bandwidth for display FIFO
fetching when a secondary video window is displayed.

In full Streams Processor mode (CR67_3-2 = 11b), display FIFO fetching automatically begins as soon
as possible after the start of blanking. This starting position can be delayed by number of
character clocks programmed in CR85_2-0. In other Streams modes, FIFO fetch start is controlled as
for the Trio64V+ via CR3B.

A separate register (CR72_7-0) is provided for a Secondary Stream N value. This is used to ensure
that adequate secondary stream pixel data is fetched each line to prevent display problems.

L parameters, which control the length of FIFO fetches, have been added for both the primary and
secondary stream FIFOs. See the descriptions of CR90, CR91, CR92 and CR93. Use of these registers
eliminates unnecessary FIFO fetches."

## 3.5 1-cycle linear addressing and 3.6 DCLK PLL frequency (page 3-6)

"Setting CR87_1 to 1 enables 1-cycle linear addressing of video memory. The memory must be capable
of supporting this mode of operation. The default (CR87_1 = 0) is 2-cycle operation if SRA_7 and
SR15_7 are set to 1."

"The maximum DCLK PLL frequency has been increased to 340 MHz. The DCLK PLL R divider field has been
increased to 3 bits by adding SR12_7. When SR12_7-5 = 100b, the frequency divider is 16."

## 4.1 Registers changed (pages 4-1 to 4-5), the rows a BIOS meets

| Register | Bit(s) | Description |
| --- | --- | --- |
| SR1 | 4 | "When this bit is set, up to 3 HSYNCs may elapse before the screen is turned off. Software must be careful to allow this amount of time to pass before writing to registers that must be programmed during screen off." (The CR40 and CR66 rows below name the screen-off bit SR1_5; see [`cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) "Datasheet errors and gaps".) |
| SRA | 4-0 | "LPB N parameter. These are the 5 low order bits of a six bit value controlling the time the LPB has control of the memory bus. The most significant bit of this field is always 1." |
| SRD | 1 | "0 = No function (Trio64-compatible VAFC feature connector eliminated)" |
| SR12 | 7 | "Third bit of the PLL R divider. When SR12_7-5 = 100b, the frequency divider is 16." |
| SR1C | 1-0 | "The VL-Bus selections are eliminated." |
| CR2D | 7-0 | "Device ID High = 89H" |
| CR2E | 7-0 | "Device ID Low = 01H" |
| CR2F | 7-0 | "Revision ID = xxH (varies with stepping)" |
| CR32 | 3 | "Reserved = 0. This bit should never be set to 1." |
| CR36 | 1-0 | "Reserved - Hardwired to boot in PCI mode" |
| CR36 | 3-2 | "00 = 1-cycle EDO; 01 = SGRAM; 10 = 2-cycle EDO; 11 = Fast page" |
| CR36 | 4 | "Reserved (no VL-Bus)" |
| CR37 | 0, 4 | "Reserved (no VL-Bus)" |
| CR37 | 1 | "NAND Tree Testing: 0 = Enable NAND tree testing; 1 = Normal operation" |
| CR37 | 2 | "Subsystem ID Source" (the 3.8 extract) |
| CR40 | 0 | "This bit must only be programmed during screen off (SR1_5 = 1) or during the vertical retrace period. Setting SR1_5 to 1 may take up to 3 HSYNCs to take effect." |
| CR40 | 4 | "Reserved (no VL-Bus)" |
| CR52 | 2 | "No VL-Bus General Input Port" |
| CR53 | 4-3 | "No VL-Bus power-on default" |
| CR54 | 2 | "This is the lsb of the M parameter (not the msb as before)" |
| CR58 | 3 | "Reserved (no VL-Bus)" |
| CR66 | 0 | "This bit must only be programmed during screen off (SR1_5 = 1) or during the vertical retrace period. Setting SR1_5 to 1 may take up to 3 HSYNCs to take effect." |
| CR68 | 7 | "Reserved" |
| CR69 | 3 | "Reserved (2 MByte maximum memory)" |
| CR6A | 5 | "Reserved (2 MByte maximum memory)" |
| CR6F | 0 | "0 = Trio64V2/DX mode and pinout; 1 = Trio64V2/GX mode and pinout" |
| BEE8H_D | | "The power-on default value is changed to 'Undefined'." |
| BEE8H_E | | "The power-on default value is changed to 'Undefined'. Software must initialize this register appropriately before the Graphics Engine is used. This is a two step process as explained in the description for BEE8H, read only." |
| MM81EC | 4-0 | "Streams FIFO Sizes: 00000 = Primary Stream = 64 slots; Secondary Stream_NEXT = 0 slots; ..." (eight codes for 64 slots and two codes for a 90-slot FIFO "when vertical filtering is disabled") "Each slot holds one quadword." |
| MM81EC | 14-10 | "Value = (# of primary stream FIFO slots)/F, where F = 2 if the primary stream is using the 64-slot FIFO and 4 if it is using the 90-slot FIFO." |
| PCI Index 02H | 15-0 | "Device ID = 8901H" |
| PCI Index 08H | 7-0 | "Revision ID = xxH (varies with stepping)" |

## 4.2 New registers (pages 4-6 to 4-13), the registers a BIOS meets

- **SR1A**, Extended Sequencer 1A, Read/Write, 3C5H index 1AH, Power-On Default 00H. Bits 1-0 MCLK
  PLL Adjust and bits 3-2 DCLK PLL Adjust: "PLL gain adjustment factor. This function is used for S3
  testing." Bit 4 FCTD, Filter Capacitor Test Disable: "0 = No effect; 1 = Filter capacitor test mode
  disabled. This function is used for S3 testing. Note: This bit must be set to 1 by the BIOS upon
  reset." Bit 5 BP, BLANK Pedestal: "0 = No BLANK pedestal; 1 = Add BLANK Pedestal to RAMDAC output".
  Bits 7-6 reserved.
- **SR1B**, Read/Write, index 1BH, Power-On Default 00H. Bits 2-0 DAC OUTPUT, RAMDAC Output Current
  Control: "The higher the value in this field, the lower the maximum DAC output current. This
  function is used for S3 testing." Bits 7-3 reserved.
- **CR23**, Synchronization 1, Read/Write, Power-On Default 00H: "This register must be 00H before
  CR26 is written. For this to be effective, A5H must first be programmed into CR39." Bits 7-0
  reserved.
- **CR26**, Synchronization 2, Read Only, Power-On Default 00H: "The BIOS must write 00H to this
  register upon each mode set (assuming CR23 is at its default value of 00H). Drivers should write
  00H to this register after writing 00H to CR23 before enabling vertical interpolation. For this to
  be effective, A5H must first be programmed into CR39." Bits 7-0 reserved.
- **CR72**, Extended Memory Control 5, Read/Write, Power-On Default 00H. Bits 7-0 Secondary Stream
  FIFO N Parameter: "Number of MCLKs allocated to screen refresh FIFO filling before control of the
  memory bus is relinquished. This value is effective only when the FIFO is at or above its threshold
  value (low priority)."
- **CR80**, Drive Current Control, Read/Write, Power-On Default 00H. Bit 4 PDD: "0 = PD[63:0] drive
  current is 8 ma; 1 = PD[63:0] drive current is 4 ma". Other bits reserved.
- **CR85**, FIFO Fetch Delay, Read/Write, Power-On Default 00H. Bits 2-0: "number of character clocks
  to delay start of FIFO fetching. This value only applies to full Streams Processor mode
  (CR67_3-2 = 11b), where FIFO fetching automatically begins as soon as feasible after the start of
  blanking." Bits 7-3 reserved.
- **CR86**, DAC Power Up, Read/Write, Power-On Default 00H. Bits 6-0, DAC power up time: "number of
  character clocks from the start of blanking at which the internal DACs are powered up. This value
  must be at least 1 less than the End Horizontal Blank value programmed in CR5D_3, CR5_7 and
  CR3_4-0. A value of 1 less starts DAC power up 1 character clock before the end of blanking. ...
  When the DACs power up, there is a voltage spike that affects the RGB outputs if they are active."
  Bit 7 DPSD: "0 = RAMDAC power saving enabled (DAC turned off at BLANK start and on at position
  programmed in bits 6-0 of this register; 1 = RAMDAC power saving disabled (RAMDAC never powered
  down)".
- **CR87**, Miscellaneous Control, Read/Write, Power-On Default 00H. Bit 0 DUV, Drop UV/CbCr (live
  video). Bit 1 1LA: "0 = Disable 1-cycle linear addressing; 1 = Enable 1-cycle linear addressing
  write operation. If this bit is set, the video memory must be capable of supporting 1-cycle
  operation." Bits 7-2 reserved.
- **CR88**, Synchronous DRAM Control, Power-On Default 00H: "This register is valid only for the
  Trio64V2/GX."
- **CR90**, Primary Stream FIFO Fetch Control 1, Read/Write, Power-On Default 00H. Bits 2-0: bits
  10-8 of the primary stream L1 parameter. Bit 7 EL1: "0 = Primary stream display fetch length
  control (L1 parameter) disabled; 1 = ... enabled". Bits 6-3 reserved.
- **CR91**, Primary Stream FIFO Fetch Control 2, Read/Write, Power-On Default 00H: "These are the
  lower 8 bits of an 11-bit value used in conjunction with the M and N parameters to optimize
  performance. If the primary stream display FIFO is being filled when this value is reached, FIFO
  filling will be stopped and memory control will be switched to the M parameter. The upper three
  bits are bits 2-0 of CR90." "11-bit Value = [(number of bytes of displayed pixels per scan line) /
  8] - 1."
- **CR92** and **CR93**, Secondary Stream FIFO Fetch Control 1 and 2: the same for the secondary
  stream L2 parameter, with bit 7 of CR92 (EL2) its enable. Power-On Default 00H.

## Table 5-7, clock waveform timing (page 5-4)

| Parameter | Min | Max | Units | Notes |
| --- | --- | --- | --- | --- |
| SCLK Cycle Time | 30 | 125 | ns | 1 |
| MCLK Cycle Time (fast page) | 15 | 100 | ns | |
| MCLK Cycle Time (1-cycle EDO) | 16.67 | 100 | ns | |
| DCLK Cycle Time (VGA Mode) | 25 | 100 | ns | 1 |
| DCLK Cycle Time (Enhanced Mode) | 12.5 | 100 | ns | 1, 2 |

Notes:

1. "fDCLK >= 1/2 fSCLK to ensure valid writes to the PLLs."
2. "The maximimum DCLK with the Streams Processor enabled and single clocking is 80 MHz. With the
   Streams Processor disabled and single clocking, the maximum DCLK is 95 MHz. The maximum DCLK rate
   with clock doubling is 170 MHz, with two 8-bit pixels clocked into the RAMDAC each clock at
   85 MHz."
