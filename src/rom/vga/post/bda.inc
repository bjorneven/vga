; vga/post/bda.inc - what POST leaves for programs: the VGA fields of the BIOS data area and the
; video vectors (POST-37), and the index registers on standard registers at its end (CONV-14).
; Layer: generic
;
; For a newcomer: the BIOS data area is IBM section 3, "BIOS Data Area" (page 3-3), Ferraro 9.3.2
; and Table 9.8, and RBIL MEMORY.LST #M0024-#M0027.
;
; Routines: post_bda, post_indexes.

; ---------------------------------------------------------------------------
; post_bda: the VGA fields of the BIOS data area and the video vectors (POST-37). The mode set
; fills the fields that belong to a mode; these are the ones that describe the adapter.
;   0087h = 60h: 256 KB (bits 6-5, POST-19), colour display (bit 1 = 0, POST-42), cursor
;           emulation on (bit 0 = 0), the video system active (BDA-14)
;   0088h = 09h: switch setting 9h (BDA-15: RBIL and VGADOC give 9h on a VGA); bits 7-4, the
;           feature connector bits, 0: POST reads no feature connector (project choice)
;   0089h = 11h: 400 lines for the text modes (bits 7, 4 = 01b), VGA active (bit 0); default
;           palette loading on, grey summing off, colour display (bits 3-1 = 0) (BDA-16,
;           POST-42)
;   008Ah = 0Bh: the DCC table entry of a VGA with a colour display, no alternate (BDA-18, TAB-22)
;   00A8h: the save pointer table in the ROM (BDA-19, TAB-16; vga/tables/tables.inc)
; INT 1Fh: the 8x8 glyphs of codes 80h-FFh; INT 43h: the 8x8 font (TAB-28).
; INT 6Dh: our INT 10h entry (TAB-30). INT 42h was set when init hooked INT 10h.
; Clobbers: AX, DX, DI.
; ---------------------------------------------------------------------------
post_bda:
        push ds
        mov ax, BDA_SEG
        mov ds, ax
        mov byte [BDA_VIDEO_CTL], 0x60
        mov byte [BDA_SWITCHES], 0x09
        mov byte [BDA_VGA_FLAGS], 0x11
        mov byte [BDA_DCC_INDEX], 0x0B
        mov word [BDA_SAVE_PTR], save_ptr_table
        mov word [BDA_SAVE_PTR+2], ROMSEG
        pop ds
        mov dx, ROMSEG
        mov ax, font8x8 + 128*8
        mov di, VEC_INT1F
        call set_vector
        mov ax, font8x8
        mov di, VEC_INT43
        call set_vector
        mov ax, int10
        mov di, VEC_INT6D
        jmp set_vector

; ---------------------------------------------------------------------------
; post_indexes: the very end of POST, after the chip's registers are locked (chip_lock): the three
; index registers on standard registers, SR04, GR06 and CR0F (CONV-14), not on the lock keys the
; writes before left them at: a program that writes 3C5h, 3CFh or 3D5h without setting the index
; first then changes a standard register, as on the cards such programs were written for. INT 10h
; keeps them so afterwards (CONV-9). Clobbers: AX, DX.
; ---------------------------------------------------------------------------
post_indexes:
        mov dx, SEQ_INDEX
        mov al, 0x04
        out dx, al
        mov dx, GC_INDEX
        mov al, 0x06
        out dx, al
        call crtc_port
        mov al, 0x0F
        out dx, al
        ret
