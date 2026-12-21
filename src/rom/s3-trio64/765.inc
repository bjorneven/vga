; s3-trio64/765.inc - the profile of the 86c765.vbi image: the S3 Trio64V+ (86C765)
; Layer: 86C765
;
; The one place that says what this image does differently from the other chips of the family:
; build.py --chip 765 passes -DPROFILE="s3-trio64/765.inc" and the main file includes it first.
; Every capability is 0 or 1 and is tested with %if HAS_x (or %if HAS_x == 0), never %ifdef;
; every profile defines all of them, with the same meaning (src/rom/CLAUDE.md, "Layers").
; src/rom/chips.py reads these %define lines for build.py, vesaparm.py and the tests.
; The Trio64V+ rows of POST are built in with no chip test and no CR6F read: a CR6F read changes
; CR38/CR39 on both boards (issue #267, decision LOCK-READ), and no project V+ runs in
; Trio64-compatible mode (VBE-119); this departs from POST-44's CR6F test. Each capability below
; names its rule.

; The PCI IDs of the PCIR header and post_pci: S3, 86C764 Trio64, which the Trio64V+ shares
; (PCI-IDS; ROM-2), so this image also boots on a Trio64 (bios.md).
%define PCI_VENDOR       0x5333
%define PCI_DEVICE       0x8811

; The chip IDs ext_chip_match compares (s3-trio64/post/chip.inc), after CR38 is unlocked: CR30 = E1h and
; CR2E = 11h on the Trio64 and the Trio64V+ alike (T64-ID-1, POST-44); CR2F bit 6 = 1 on a Trio64V+, whatever its other bits (POST-44).
%define CHIP_CR30        0xE1
%define CHIP_CR2E        0x11
%define CHIP_CR2F_MASK   0x40
%define CHIP_CR2F_BITS   0x40

%define HAS_DDC          1      ; 4F15h reads the monitor's EDID (vga/vbe/ddc.inc, issue #136)
%define HAS_DDC_SERIAL   1      ; through the serial port, on a Trio64V+ alone (ext_chip_match, POST-44)
%define HAS_3C3_WAKE     1      ; 3C3h = 01h after the unlock, whatever the chip answered (POST-46)
%define HAS_EDO1         1      ; CR36 bits 3-2 = 00b is 1-cycle EDO (POST-47)
%define HAS_4MB_EDO      1      ; 4 MB tried with either memory type (POST-48)
%define HAS_STREAMS      1      ; the streams FIFO MM81EC = 00003000h (its power-on value)
                                ;   written once at POST, and in no mode set (POST-49, MODE-153;
                                ;   decision VP-FIFO-5, issue #372)
%define HAS_FIFO_M_MCLK  1      ; the display FIFO M in MCLKs, one value in every mode (MODE-153)
%define HAS_FC_LPB       1      ; SRD bits 1-0 = 11b after POST, on a Trio64V+ alone (ext_chip_match;
                                ;   POST-36e, decision SRD-LPB, issue #504)
%define HAS_CR66_ENH     1      ; a VGA mode set clears CR66 bit 0 as well as 4AE8h bit 0
                                ;   (MODE-163, VP-REG-1; issue #500)

; CR54 in the VGA modes (s3-trio64/mode/s3regs.inc): 30h, M = 6 MCLKs, the value of every mode on the
; Trio64V+ (CR54 bit 2 the sixth bit, V+ CR54, 7.5; MODE-153, decision VP-FIFO-2; issue #364), as
; vesaparm.py writes it for the VESA modes (VPLUS_M).
%define VGA_CR54         0x30

; The family's and the chip's code (chip_code, in .text after the generic code) and mode data
; (chip_data, in modedata; empty until the move into layers reaches it).
%macro chip_code 0
%include "s3-trio64/family.inc"
%endmacro
%macro chip_data 0
%endmacro
