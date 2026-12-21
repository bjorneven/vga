; s3-trio64/764.inc - the profile of the 86c764.vbi image: the S3 Trio64 (86C764-P, 86C764X)
; Layer: 86C764
;
; The one place that says what this image does differently from the other chips of the family:
; build.py --chip 764 passes -DPROFILE="s3-trio64/764.inc" and the main file includes it first.
; Every capability is 0 or 1 and is tested with %if HAS_x (or %if HAS_x == 0), never %ifdef;
; every profile defines all of them, with the same meaning (src/rom/CLAUDE.md, "Layers").
; src/rom/chips.py reads these %define lines for build.py, vesaparm.py and the tests.

; The PCI IDs of the PCIR header and post_pci: S3, 86C764 Trio64 (PCI-IDS; ROM-2). The Trio64V+
; has the same IDs, so this image also boots on it (bios.md).
%define PCI_VENDOR       0x5333
%define PCI_DEVICE       0x8811

; The chip IDs ext_chip_match compares (s3-trio64/post/chip.inc), after CR38 is unlocked: CR30 = E1h and
; CR2E = 11h on the Trio64 and the Trio64V+ alike (T64-ID-1, POST-44); a Trio64 reads CR2F bit 6 = 0 (POST-44).
%define CHIP_CR30        0xE1
%define CHIP_CR2E        0x11
%define CHIP_CR2F_MASK   0x40
%define CHIP_CR2F_BITS   0x00

%define HAS_DDC          0      ; 4F15h answers as a board without DDC lines (VBE-84, vga/vbe/vbe.inc)
%define HAS_DDC_SERIAL   0      ; no serial port for the DDC lines (V+ only, vga/vbe/ddc.inc)
%define HAS_3C3_WAKE     0      ; 3C3h only when the chip does not answer 46E8h (chip_video_on, #58)
%define HAS_EDO1         0      ; CR36 bits 3-2 = 00b is reserved, not 1-cycle EDO (POST-14, T64-MEM-5)
%define HAS_4MB_EDO      0      ; 4 MB tried on fast page memory only (T64-MEM-3)
%define HAS_STREAMS      0      ; no streams processor: no MM81EC at POST
%define HAS_FIFO_M_MCLK  0      ; the display FIFO M by MODE-137's bound per mode (CR54 bits 7-3)
%define HAS_FC_LPB       0      ; SRD = 00h after POST: the feature connector off (POST-36e)
%define HAS_CR66_ENH     0      ; CR66 bits 5-0 are reserved on the Trio64 (T32/64 CR66): no EN ENH

; CR54 in the VGA modes (s3-trio64/mode/s3regs.inc): F8h, the display FIFO M = 31 (MODE-148).
%define VGA_CR54         0xF8

; The family's and the chip's code (chip_code, in .text after the generic code) and mode data
; (chip_data, in modedata; empty until the move into layers reaches it).
%macro chip_code 0
%include "s3-trio64/family.inc"
%endmacro
%macro chip_data 0
%endmacro
