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

%define HAS_DDC          0      ; 4F15h answers as a board without DDC lines (VBE-84, vbe/vbe.inc)
%define HAS_DDC_SERIAL   0      ; no serial port for the DDC lines (V+ only: vplus_id, vbe/ddc.inc)
%define HAS_3C3_WAKE     0      ; 3C3h only when the chip does not answer 46E8h (vga_enable, #58)
%define HAS_EDO1         0      ; CR36 bits 3-2 = 00b is reserved, not 1-cycle EDO (POST-14, T64-MEM-5)
%define HAS_4MB_EDO      0      ; 4 MB tried on fast page memory only (T64-MEM-3)
%define HAS_STREAMS      0      ; no streams processor: no MM81EC at POST
%define HAS_FIFO_M_MCLK  0      ; the display FIFO M by MODE-137's bound per mode (CR54 bits 7-3)

; The family's and the chip's code and mode data: empty until the code moves into its layer
; (.claude/skills/refactor-video-rom, stage 3).
%macro chip_code 0
%endmacro
%macro chip_data 0
%endmacro
