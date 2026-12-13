; s3-trio64/family.inc - the S3 Trio64 family: its contract and its code, which a profile of the
; family (764.inc, 765.inc) brings into the image with its chip_code macro.
; Layer: S3 Trio64 family
;
; The generic main file (vga/rom.asm) never names this folder: it includes the profile, and the
; profile's chip_code expands here, in .text after the generic code (src/rom/CLAUDE.md, "Layers").

%include "s3-trio64/hooks.inc"   ; the family's own capabilities and values, checked
%include "s3-trio64/defs.inc"    ; the family's names
%include "s3-trio64/hw/ext.inc"  ; the keys, the write protections, the wake-up
