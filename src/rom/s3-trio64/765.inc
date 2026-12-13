; s3-trio64/765.inc - the profile of the 86c765.vbi image: the S3 Trio64V+ (86C765)
; Layer: 86C765
;
; The one place that says what this image does differently from the other chips of the family:
; build.py --chip 765 passes -DPROFILE="s3-trio64/765.inc" and the main file includes it first.
; Every capability is 0 or 1 and is tested with %if HAS_x (or %if HAS_x == 0), never %ifdef;
; every profile defines all of them, with the same meaning (src/rom/CLAUDE.md, "Layers").
; src/rom/chips.py reads these %define lines for build.py, vesaparm.py and the tests.
; The Trio64V+ rows of POST are built in with no chip test and no CR6F read (#267): each
; capability below names its rule.

; The PCI IDs of the PCIR header and post_pci: S3, 86C764 Trio64, which the Trio64V+ shares
; (PCI-IDS; ROM-2), so this image also boots on a Trio64 (bios.md).
%define PCI_VENDOR       0x5333
%define PCI_DEVICE       0x8811

%define HAS_DDC          1      ; 4F15h reads the monitor's EDID (vbe/ddc.inc, issue #136)
%define HAS_DDC_SERIAL   1      ; through the serial port, on a Trio64V+ alone (vplus_id, POST-44)
%define HAS_3C3_WAKE     1      ; 3C3h = 01h after the unlock, whatever the chip answered (POST-46)
%define HAS_EDO1         1      ; CR36 bits 3-2 = 00b is 1-cycle EDO (POST-47)
%define HAS_4MB_EDO      1      ; 4 MB tried with either memory type (POST-48)
%define HAS_STREAMS      1      ; the streams FIFO MM81EC written at POST (POST-49, issue #372)
%define HAS_FIFO_M_MCLK  1      ; the display FIFO M in MCLKs, one value in every mode (MODE-153)

; The family's and the chip's code and mode data: empty until the code moves into its layer
; (.claude/skills/refactor-video-rom, stage 3).
%macro chip_code 0
%endmacro
%macro chip_data 0
%endmacro
