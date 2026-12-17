# PCI Local Bus 2.3 section 6.2.4: Subsystem Vendor ID and Subsystem ID (extract)

Source: PCI Local Bus Specification, Revision 2.3,
[`standards/pci/pci23.pdf`](../../../../standards/pci/pci23.pdf), section 6.2.4 "Miscellaneous
Registers", the paragraph "Subsystem Vendor ID and Subsystem ID" (document pages 204-205), and
section 6.1 (the sentence under Figure 6-1). Used for part A POST-53 and ROM-13 (the
Trio64V2/DX subsystem ID, milestone 7) next to the Trio64V2 data book section 3.8
([`trio64v2-3.8-pci-subsystem-id.md`](../../../s3/cleanroom/primary-extracts/trio64v2-3.8-pci-subsystem-id.md)).

ASCII transcription. Prefer the PDF on any conflict.

## 6.1 (under Figure 6-1)

"All PCI compliant devices must support the Vendor ID, Device ID, Command, Status, Revision ID,
Class Code, and Header Type fields in the header. Refer to Section 6.2.4. for the requirements for
Subsystem ID and Subsystem Vendor ID."

## 6.2.4 Subsystem Vendor ID and Subsystem ID (pages 204-205)

"These registers are used to uniquely identify the add-in card or subsystem where the PCI device
resides. They provide a mechanism for add-in card vendors to distinguish their add-in cards from one
another even though the add-in cards may have the same PCI controller on them (and, therefore, the
same Vendor ID and Device ID).

Implementation of these registers is required for all PCI devices except those that have a base
class 6 with sub class 0-4 (0, 1, 2, 3, 4), or a base class 8 with sub class 0-3 (0, 1, 2, 3).
Subsystem Vendor IDs can be obtained from the PCI SIG and are used to identify the vendor of the
add-in card or subsystem. Values for the Subsystem ID are vendor specific.

Values in these registers must be loaded and valid prior to the system BIOS or any system software
accessing the PCI Configuration Space. How these values are loaded is not specified but could be
done during the manufacturing process or loaded from external logic (e.g., strapping options,
serial ROMs, etc.). These values must not be loaded using expansion ROM software because expansion
ROM software is not guaranteed to be run during POST in all systems. Devices are responsible for
guaranteeing the data is valid before allowing reads to these registers to complete. This can be
done by responding to any accesses with Retry until the data is valid.

If a device is designed to be used exclusively on the system board, the system vendor may use
system specific software to initialize these registers after each power-on."

Footnote 44 (page 205): "A company requires only one Vendor ID. That value can be used in either the
Vendor ID field of configuration space (offset 00h) or the Subsystem Vendor ID field of
configuration space (offset 2Ch). It is used in the Vendor ID field (offset 00h) if the company built
the silicon. It is used in the Subsystem Vendor ID field (offset 2Ch) if the company built the add-in
card. If a company builds both the silicon and the add-in card, then the same value would be used in
both fields."

The Subsystem Vendor ID is the 16-bit field at configuration offset 2Ch, the Subsystem ID the 16-bit
field at 2Eh (Figure 6-1, Type 00h Configuration Space Header).
