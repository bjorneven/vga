; s3-trio64/defs.inc - the names of the S3 Trio64 family's ports and blocks.
; Layer: S3 Trio64 family
;
; Only EQUs, the family's counterpart of vga/defs.inc (the VGA's names and the access macros, which
; the family uses as well). s3-trio64/family.inc includes it; an EQU may be used before its
; definition, so the mixed files that still name these assemble before it.

; ---------------------------------------------------------------------------
; S3 Trio64 ports (T32/64 11.1 chip wake-up, 14.6 setup registers, section 18 enhanced commands)
; ---------------------------------------------------------------------------
S3_SUBSYS_ENABLE equ 0x46E8     ; video subsystem enable: setup mode, decoders on/off (14.6)
S3_SETUP_OPTION  equ 0x0102     ; setup option select: the chip responds when bit 0 = 1 (14.6)
S3_SUBSYS_CTRL   equ 0x42E8     ; graphics engine reset/enable, interrupt control (section 18)
S3_ADV_FUNC      equ 0x4AE8     ; advanced function control: VGA or enhanced mode (section 18)
S3_MULTIFUNC     equ 0xBEE8     ; multifunction control, indexed by bits 15-12 (section 18)
S3_GP_STAT       equ 0x9AE8     ; graphics processor status, bit 9 = busy, bit 10 = FIFO empty
                                ;   (section 18, ENG-5); a write is the drawing command (CMD)
S3_CUR_Y         equ 0x82E8     ; the engine's current Y position (section 18)
S3_CUR_X         equ 0x86E8     ; the engine's current X position (section 18)
S3_DESTY         equ 0x8AE8     ; the BitBLT destination Y (DESTY_AXSTP, section 18)
S3_DESTX         equ 0x8EE8     ; the BitBLT destination X (DESTX_DIASTP, section 18)
S3_MAJ_AXIS      equ 0x96E8     ; major axis pixel count: a rectangle's width - 1 (section 18)
S3_FRGD_COLOR    equ 0xA6E8     ; foreground colour (section 18)
S3_WRT_MASK      equ 0xAAE8     ; bit plane write mask (section 18)
S3_FRGD_MIX      equ 0xBAE8     ; foreground mix: colour source and mix type (section 18)

; ---------------------------------------------------------------------------
; The S3 drivers' alias numbers of the VESA modes (values of the contract, vga/hooks.inc)
; ---------------------------------------------------------------------------
AH00_101_ALIAS  equ 0x49        ; 101h's second AH=00h number, which Pinball Illusions' S3 driver sets
                                ;   640x480 in 256 colours with (S3M-2, S3M-5)
VESA_ALIAS_101  equ 0x0201      ; the S3 numbers of 0101h and 0103h (S3M-7, owner decision S3-2XX),
VESA_ALIAS_103  equ 0x0203      ;   each 100h above its mode

; ---------------------------------------------------------------------------
; The save/restore block of the S3 registers (VBE 4F04h CX bit 3, s3-trio64/state/svga.inc)
; ---------------------------------------------------------------------------
SVGA_STATE_BYTES equ S3_STATE_REGS + 1  ; the block of 4F04h's Super VGA class (a value of the contract,
                                        ;   vga/hooks.inc): the registers of s3_state_regs, then
                                        ;   the byte 4AE8h was set to
