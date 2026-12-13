; s3-trio64/family.inc - the S3 Trio64 family: its contract and its code, which a profile of the
; family (764.inc, 765.inc) brings into the image with its chip_code macro.
; Layer: S3 Trio64 family
;
; The generic main file (vga/rom.asm) never names this folder: it includes the profile, and the
; profile's chip_code expands here, in .text after the generic code (src/rom/CLAUDE.md, "Layers").

%include "s3-trio64/hooks.inc"   ; the family's own capabilities and values, checked
%include "s3-trio64/defs.inc"    ; the family's names
%include "s3-trio64/hw/ext.inc"  ; the keys, the write protections, the wake-up
%include "s3-trio64/hw/engine.inc"      ; the graphics engine's steps
%include "s3-trio64/post/chip.inc"      ; chip_post: the chip's POST steps
%include "s3-trio64/post/memsize.inc"   ; the memory size
%include "s3-trio64/post/s3state.inc"   ; the engine, the S3 registers after POST, chip_lock
%include "s3-trio64/post/signon.inc"    ; chip_signon_name, chip_signon
%include "s3-trio64/mode/s3regs.inc"    ; chip_mode_prepare, chip_mode_ext: the mode set's S3 registers
%include "s3-trio64/mode/clear.inc"     ; chip_clear_vram: the clear of a VESA graphics mode
%include "s3-trio64/state/svga.inc"     ; chip_state_save, chip_state_restore: 4F04h's Super VGA class
%include "s3-trio64/gfx/vesa.inc"       ; chip_vesa_open, chip_vesa_close, chip_bank: the VESA output
%include "s3-trio64/gfx/vesascroll.inc" ; chip_vesa_scroll: its scroll with the graphics engine
%include "s3-trio64/vbe/vbe.inc"        ; VBE's window, line, start, memory size, DAC width
%include "s3-trio64/vbe/pm.inc"         ; chip_dpms_set, chip_dpms_get: VBE/PM's syncs
section modedata
%include "s3-trio64/vbe/vesaregs.inc"   ; the S3 registers of each VESA mode (vesaparm.py)
section .text
%if HAS_DDC_SERIAL
%include "s3-trio64/765/ddcserial.inc"  ; the DDC hooks through the Trio64V+'s serial port
%elif HAS_DDC
%error "HAS_DDC needs the family's DDC lines: the S3 Trio64 family has them as HAS_DDC_SERIAL"
%endif
