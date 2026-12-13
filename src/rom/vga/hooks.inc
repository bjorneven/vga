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
; Family values (EQUs the family defines; generic code may use these names of the family alone):
;   SVGA_STATE_BYTES   the bytes of 4F04h's Super VGA class (VBE12 6.6), chip_state_save's block
;   VESA_CHIP_LOCALS   the bytes of the chip's locals in the frame of the VESA text and pixel
;                      calls, below DV_CHIP (vga/gfx/vesa.inc)
;   DAC_BITS           the DAC's width in bits a colour (4F08h, VBE-24)
;   AH00_101_ALIAS     a second AH=00h number of 101h, set as 40h (mode_row)
;   VESA_ALIAS_101     VESA numbers that give 0101h and 0103h, each 100h above its mode (vesa_row)
;   VESA_ALIAS_103     (both: the chip's drivers' numbers, on the S3 Trio64 S3M-2, S3M-7)
;   DDC_CHIP_LOCALS    with HAS_DDC: the bytes of the chip's locals in 4F15h's frame, below
;                      DDC_CHIP (vga/vbe/ddc.inc)
;   vbe_oem_string     the VbeInfoBlock's OEM string (VBE-23), a label in the mode data
; Hooks (in, out and kept registers; the move into layers adds the rest with their topics,
; .claude/skills/refactor-video-rom/layers-map.md):
;   chip_post        the chip's POST steps, from the power-up pause to its registers after POST
;                    (POST-40), before init fills the BIOS data. In: BX = the card's PCI address
;                    as the system BIOS passed it, DS = CS. Clobbers: EAX, EBX, ECX, EDX, SI, DI,
;                    ES.
;   chip_signon_name the sign-on's line 1 up to " Video BIOS": the chip maker and part (POST-39).
;                    In: DS = CS. Out: DI = the start of line 2 for chip_signon (a string, or 0).
;                    Clobbers: AX, BX, CX, SI.
;   chip_signon      the sign-on's line 2 (POST-39). In: DI from chip_signon_name, DS = CS.
;                    Clobbers: EAX, EBX, ECX, EDX, SI.
;   chip_lock        the chip's registers locked again at the end of POST (POST-8). Clobbers: AX.
;   chip_mode_prepare  a mode set's first chip steps, before MISC and the standard registers
;                    (the S3 family: its engine's mode, issue #220; a VESA mode's pixel clock,
;                    MODE-121). In: DS = 0040h, inside chip_open_call. Clobbers: AX, BX, CX, DX, DI.
;   chip_mode_ext    the chip's registers of the mode, after CR00-CR18 (spec B). In: DS = 0040h,
;                    inside chip_open_call. Kept: ES, SI. Clobbers: AX, BX, CX, DX, DI.
;   chip_clear_vram  all of video memory to 00h in a VESA graphics mode (B00-5, VBE-43). In: DI =
;                    the mode's row, DS = 0040h, the mode's registers loaded. Clobbers: EAX, ECX, DI.
;   chip_state_save, chip_state_restore   4F04h's Super VGA class (VBE12 6.6): the chip's
;                    registers into or from the SVGA_STATE_BYTES at ES:DI. In: DS = 0040h.
;                    Kept: DI. Clobbers: AX, BX, DX, SI.
;   chip_video_on, chip_video_off   the chip's address decoders on, off (AH=12h BL=32h, 35h;
;                    B12.32-1): on, as at POST, whatever port the board's chip decodes. Keep the
;                    sequencer index. Clobbers: AL, DX.
;   chip_vesa_open, chip_vesa_close   around each VESA text or pixel call (vga/gfx/vesa.inc): the
;                    chip's registers open, its window at A0000h at bank 0 with nothing else banking
;                    it (VBE-53); then back as found (CONV-8, CONV-9). In: BP = that call's frame,
;                    the chip's locals below DV_CHIP. Clobbers: AX, BL, ESI.
;   chip_bank        the 64 KB bank AL in the window at A0000h (VBE-53); called on a bank change
;                    only. Kept: everything.
;   chip_vesa_scroll the scroll of a window in a VESA packed or direct colour mode (AH=06h, 07h,
;                    the teletype): CH, CL to DH, DL by BH rows, BL = 06h up, 07h down, the lines
;                    that come in DV_FILL (vga/gfx/vesa.inc's frame). In: DS = 0040h, ES = A000h.
;                    Clobbers: EAX, EBX, ECX, EDX, ESI, EDI.
;   chip_vram_blocks AX = the installed video memory in 64 KB blocks, as POST found it (VBE-26).
;                    Any DS. Kept: everything but AX.
;   chip_window      4F05h's set (BH = 00h) or get (BH = 01h) of window A's bank DX (VBE-50 to
;                    VBE-57), the mode and BL checked. In: AL = the mode's TM_FLAGS. Out: CF = 0
;                    and DX = the bank (a get) or as it came; CF = 1 refused, nothing changed.
;                    Kept: everything but AX, DX.
;   chip_line_set, chip_line_get   4F06h's CRTC offset (units of 8 bytes of pixels): set EAX, CF
;                    = 1 when past the chip's offset; both out EAX = the bytes of a line. In: CH
;                    from vbe_geometry, inside chip_open. set clobbers: BL, DX.
;   chip_start_set, chip_start_get   4F07h's CRTC start address EDX (units of 4 bytes of pixels):
;                    set, CF = 1 when past the chip's address; get. Inside chip_open. Clobbers:
;                    AX (set: BL, EDX too).
;   chip_dpms_set, chip_dpms_get   VBE/PM's display power state (VBEPM 3.2.2, 3.2.3): set AL
;                    (00h on, 01h standby, 02h suspend, 04h off, checked), get it into AL, in
;                    the chip's sync controls; indexes and keys as found. Clobbers: AX, BX, CX, DX.
;   chip_ddc_open, chip_ddc_close   with HAS_DDC, around 4F15h's transfers (VBE-105, VBE-113):
;                    open: ZF = 1 when the chip reaches the DDC lines, both released, the caller's
;                    IF back; ZF = 0 with nothing changed. close: the chip's registers and the
;                    indexes as found. In: BP = 4F15h's frame. Clobbers: AX, BL, DX.
;   chip_ddc_set, chip_ddc_get   with HAS_DDC: the lines from AL (DDC_SCL, DDC_SDA: 1 released, 0
;                    LOW), or the pins as read into AL; one access each, interrupts off around it
;                    only (VBE-105). Kept: everything but AL and the flags.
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
