; s3-trio64/gfx/vesa.inc - the chip's part of the VESA text and pixel calls (vga/gfx/vesa.inc): its
; registers opened and put back around each call, and the bank of the window at A0000h
; (T32/64 CR6A, CR35, CR51; VBE-53, VBE-55; CONV-8, CONV-9).
; Layer: S3 Trio64 family
;
; Routines: chip_vesa_open, chip_vesa_close, chip_bank (hooks of vga/hooks.inc). The chip's locals
; are below DV_CHIP of the generic frame (vga/gfx/vesa.inc), VESA_CHIP_LOCALS bytes: these, and
; those of the scroll (s3-trio64/gfx/vesascroll.inc).

DV_KEYS   equ DV_CHIP - 4       ; dword: ESI of chip_open (the CRTC index and the keys)
DV_X0     equ DV_CHIP - 8       ; dword: the scroll window's left edge in bytes
DV_NB     equ DV_CHIP - 12      ; dword: its width in bytes
DV_SRC    equ DV_CHIP - 16      ; dword: a BitBLT's source in video memory (s3-trio64/gfx/vesascroll.inc)
DV_DST    equ DV_CHIP - 20      ; dword: its destination
DV_SL     equ DV_CHIP - 22      ; the scroll: the first line that moves, the source
DV_DL     equ DV_CHIP - 24      ; its destination
DV_FL     equ DV_CHIP - 26      ; the first line that comes in
DV_MOVE   equ DV_CHIP - 28      ; the lines that move
DV_IN     equ DV_CHIP - 30      ; the lines that come in
DV_W      equ DV_CHIP - 32      ; the engine's width
DV_CMD    equ DV_CHIP - 34      ; the BitBLT command
DV_CR6A   equ DV_CHIP - 35      ; the caller's CR6A, CR35 and CR51
DV_CR35   equ DV_CHIP - 36
DV_CR51   equ DV_CHIP - 37
DV_CR50   equ DV_CHIP - 38      ; CR50 for the engine's width
VESA_CHIP_LOCALS equ 38         ; a family value of the contract (vga/hooks.inc)

; ---------------------------------------------------------------------------
; chip_vesa_open: the S3 registers open (chip_open), the caller's CR6A, CR35 and CR51 kept, the old
; bank fields of CR35 and CR51 0 so that CR6A alone banks, also bank 0 (VBE-53).
; chip_vesa_close: CR51, CR35, CR6A as found, then the keys and the CRTC index (chip_close).
; In: BP = the frame of vga/gfx/vesa.inc. chip_vesa_open clobbers: AX, BL, ESI; chip_vesa_close:
; AX, ESI.
; ---------------------------------------------------------------------------
chip_vesa_open:
        call chip_open
        mov [bp+DV_KEYS], esi
        mov al, 0x6A
        call cr_get
        mov [bp+DV_CR6A], ah
        mov al, 0x35
        call cr_get
        mov [bp+DV_CR35], ah
        mov al, 0x51
        call cr_get
        mov [bp+DV_CR51], ah
        jmp ext_old_bank_off

chip_vesa_close:
        mov ah, [bp+DV_CR51]
        mov al, 0x51
        call cr_set
        mov ah, [bp+DV_CR35]
        mov al, 0x35
        call cr_set
        mov ah, [bp+DV_CR6A]
        mov al, 0x6A
        call cr_set
        mov esi, [bp+DV_KEYS]
        jmp chip_close

; ---------------------------------------------------------------------------
; chip_bank: the 64 KB bank AL in the window at A0000h: CR6A bits 5-0 = AL (bits 7-6 kept, T32/64
; CR6A; VBE-53). Kept: everything.
; ---------------------------------------------------------------------------
chip_bank:
        push ax
        push bx
        mov bl, al
        and bl, 0x3F
        mov ax, 0x3F6A          ; CR6A bits 5-0
        call cr_mod
        pop bx
        pop ax
        ret
