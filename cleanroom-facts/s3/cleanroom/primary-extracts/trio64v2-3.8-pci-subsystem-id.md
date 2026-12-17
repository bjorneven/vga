# Trio64V2/DX & GX data book, section 3.8: the PCI subsystem ID (extract)

Source: S3 Trio64V2/DX & GX Graphics/Video Accelerators, preliminary, April 1997,
[`datasheets/s3/pdf/trio64v2-dx-gx.pdf`](../../../../datasheets/s3/pdf/trio64v2-dx-gx.pdf):
section 3.8 "PCI Subsystem ID" (pages 3-6 and 3-7), the CR37 bit 2 entry of section 4.1 (page
4-1), the registers CR81-CR84 of section 4.2 (pages 4-8 and 4-9) and the PCI Configuration Space
Subsystem ID register (page 4-15). Used for [`cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) V2-PCI-1,
part A POST-53 and ROM-13 (milestone 7), with
[`pci-2.3-section-6.2.4-subsystem-ids.md`](../../../common/cleanroom/primary-extracts/pci-2.3-section-6.2.4-subsystem-ids.md).

ASCII transcription of the text layer. Prefer the PDF on any conflict.

## 3.8 PCI Subsystem ID (pages 3-6, 3-7)

"The Subsystem ID and Subsystem Vendor ID are located in a 32-bit read only register at PCI
Configuration Space Index 2C. These registers reflect the content of 4 new read/write CR registers as
follows:

| Register | CR Space | PCI Configuration Space |
| --- | --- | --- |
| Subsystem Vendor ID Low Byte | CR81 | Index 2CH |
| Subsystem Vendor ID High Byte | CR82 | Index 2DH |
| Subsystem ID Low Byte | CR83 | Index 2EH |
| Subsystem ID High Byte | CR84 | Index 2FH |

These registers allow identification of particular vendors using the same graphics chip. The
following design allows the subsystem identification to be handled by software (no hardwiring).

For add-in card cases, the system BIOS will typically attempt to read the subsystem ID information
before the video BIOS is run. When this occurs, Trio64V2 will check a read/write Subsystem ID Source
bit (CR37_2), which defaults to 1 on power-up. This bit is defined as follows:

CR37_2 - Subsystem ID Source
0 = Read subsystem ID information from chip registers
1 = Read subsystem ID information from BIOS

On power-up, with this bit set to 1, the following occurs:

1. The PCI bus is claimed and held by the Trio64V2 when an attempt to read the subsystem ID occurs.
2. Video ROM BIOS locations C0040-C0043 are read, depending on which BE[0:3] lines are enabled. For
   example, if only BE0 is enabled, then the byte at C0040 will be read. The information in
   C0040-C0043 is editable using S3's Video BIOS edit utility, and thus can be tailored by each
   vendor.
3. The PCI bus is released.
4. (Some time later) The video BIOS is run. This copies the information in C0040-C0043 to CR81-CR83
   (and the mirrored PCI2C-PCI2F). It also resets CR37_2 to 0. Until this step is taken, all
   subsystem register accesses will generate the sequence listed in steps 1-3 above.

From this point on until the next hard re-boot, all subsystem register accesses will be directed to
the PCI subsystem registers. A soft reset (e.g., CTL-ALT-DEL) does not change the state of CR37_2 and
thus does not affect the subsystem ID read process.

Motherboard designs incorporate the video BIOS and system BIOS in the same ROM, so care must be taken
that the Trio64V2 does not generate a video ROM access cycle. To accomplish this, PD10 is pulled low
at reset to latch a 0 in CR37_2. The system BIOS must then load the subsystem ID information in the
Trio64V2 before any ID scanning takes place. To do this, it must turn on the Trio64V2, enable I/O
accesses in the PCI configuration space, unlock the CR registers, program the subsystem ID
information in the registers described above, then turn off the Trio64V2."

Note: step 4 names "CR81-CR83"; the table above it and the four bytes C0040-C0043 give CR81-CR84
([`cleanroom-facts/s3/chip-rules.md`](../../chip-rules.md) "Datasheet errors and gaps").

## 4.1 Registers changed: CR37 bit 2 (page 4-1)

"CR37 2 Subsystem ID Source
0 = Read subsystem ID information from chip registers
1 = Read subsystem ID information from BIOS"

## 4.2 New registers: CR81-CR84 (pages 4-8, 4-9)

Each: Read/Write, Address: 3?5H, Index 81H (82H, 83H, 84H), Power-On Default: 00H.

- CR81, PCI Subsystem Vendor ID Shadow Low Register: "This register shadows the byte at PCI
  configuration space index 2CH."
- CR82, PCI Subsystem Vendor ID Shadow High Register: "... index 2DH."
- CR83, PCI Subsystem ID Shadow Low Register: "... index 2EH."
- CR84, PCI Subsystem ID Shadow High Register: "... index 2FH."

## PCI Configuration Space Subsystem ID (page 4-15)

"Read Only Address: 2CH
Power-On Default: 00000000H
This register is a shadow of CR81-CR84.
Bits 15-0 SUBSYSTEM VENDOR ID
Bits 31-16 SUBSYSTEM ID"
