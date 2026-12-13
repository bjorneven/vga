; vga/hooks.inc - the contract between the generic ROM and a chip family: the capabilities and
; values every profile gives, and the chip_ routines generic code calls in the family.
; Layer: generic
;
; The ROM is built once per chip from one source in three layers (src/rom/CLAUDE.md, "Layers"):
; generic code (what any VGA does, and the VBE frame), the family's code, and what one chip does
; differently, set by its profile (s3-trio64/764.inc, 765.inc). Generic code knows a family only
; through this file: it tests the capabilities below, uses the values, and calls the hooks, each
; a plain near call under the hot-path rules (none per pixel, character or line). Every family
; provides every hook; nothing else is named chip_. make layers (src/rom/layers.py) checks it.
;
; Capabilities (generic code tests them with %if; every profile defines each, 0 or 1):
;   HAS_DDC     the family provides the DDC hooks (VBE/DDC, 4F15h); with 0, 4F15h answers as a
;               board without DDC lines (VBE-84)
; Values (every profile defines them):
;   PCI_VENDOR, PCI_DEVICE   the PCI IDs of the PCIR header (PCI 2.3 6.3.1.2; ROM-2)
; Hooks (in, out and kept registers; the move into layers adds the rest with their topics,
; .claude/skills/refactor-video-rom/layers-map.md):
;   chip_open        the chip's extension registers open for one INT 10h call, as a program may
;                    have left them closed. Out: ESI, what chip_close puts back. Kept: all but ESI.
;   chip_close       the keys and the CRTC index back as chip_open found them (CONV-8, CONV-9).
;                    In: ESI from chip_open. Kept: everything.
;   chip_open_call   call the routine BX with the extension registers open, then the keys and the
;                    sequencer, graphics and CRTC indexes back as found (CONV-8, CONV-9). In: BX;
;                    DI, DS, ES for the routine. Clobbers: AX, DX and what the routine clobbers.
;   chip_std_unlock  clear the chip's write protections of the standard registers, before they are
;                    written (POST-35). In: the extension registers open. Clobbers: AX, BL.

; CAPABILITY name: the profile defines name, 0 or 1; VALUE name: the profile defines name as a
; number (src/rom/chips.py reads these lines too). NASM expands a defined name in the argument, so
; a name that is still no number is one the profile does not define.
%macro CAPABILITY 1
%ifnnum %1
%error the profile defines no %1 (vga/hooks.inc, s3-trio64/hooks.inc)
%elif (%1) != 0 && (%1) != 1
%error the capability of this CAPABILITY line is neither 0 nor 1
%endif
%endmacro
%macro VALUE 1
%ifnnum %1
%error the profile defines no %1 (vga/hooks.inc, s3-trio64/hooks.inc)
%endif
%endmacro

CAPABILITY HAS_DDC
VALUE PCI_VENDOR
VALUE PCI_DEVICE
