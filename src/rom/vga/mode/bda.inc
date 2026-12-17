; vga/mode/bda.inc - the BIOS data area fields a mode set fills, and INT 43h in a graphics mode
; (B00-16 to B00-19, BDA-1 to BDA-14; IBM section 3 "Data Areas and ROM Tables", "BIOS Data
; Area" page 3-3; RBIL MEMORY.LST
; 0040:0049h-0089h; Ferraro 9.3.2). The order of the mode set is in vga/mode/modeset.inc.
; Layer: generic
;
; Routines: mode_bda.

; mode_bda: the BIOS data of the mode (B00-17 to B00-19, BDA-1 to BDA-13, 0040:0087h bit 1 of BDA-14).
; 0040:0065h and 0040:0066h only in 00h-07h and the VESA text modes (B0B-8).
; In: ES:SI = the entry, DS = 0040h. Clobbers: EAX, BH, DX, DI.
; The entry's bytes 00h-04h go to 004Ah, 0084h, 0085h and 004Ch (TAB-13).
mode_bda:
        movzx ax, byte [es:si+PT_COLUMNS]
        mov [BDA_COLUMNS], ax
        mov ax, [es:si+PT_PAGE_SIZE]
        mov [BDA_PAGE_SIZE], ax
        mov word [BDA_PAGE_START], 0    ; page start, cursors, active page 0 (B00-17)
        xor eax, eax            ; the eight cursor positions
        mov [BDA_CURSOR_POS], eax
        mov [BDA_CURSOR_POS+4], eax
        mov [BDA_CURSOR_POS+8], eax
        mov [BDA_CURSOR_POS+12], eax
        mov al, [es:si+PT_CRTC+0x0B]    ; cursor end (0060h) = CR0B (B00-18)
        mov ah, [es:si+PT_CRTC+0x0A]    ; cursor start (0061h) = CR0A
        mov [BDA_CURSOR_SHAPE], ax
        mov byte [BDA_ACTIVE_PAGE], 0
        call crtc_port
        mov [BDA_CRTC_PORT], dx ; 3D4h, or 3B4h in mode 07h (BDA-9, MODE-14)
        call current_mode_row
        mov al, [cs:di+TM_CGA_MODE]
        or al, al                       ; 0: 0Dh-13h and the VESA graphics modes leave 0065h
        jz .cga                         ;   and 0066h as they were (B0B-8, B00-19, B0B-KEEP)
        mov [BDA_CGA_MODE], al                  ; BDA-10
        mov al, [cs:di+TM_CGA_PAL]
        mov [BDA_CGA_PALETTE], al               ; BDA-11, B0B-8
.cga:   mov al, [es:si+PT_LAST_ROW]
        mov [BDA_LAST_ROW], al
        movzx ax, byte [es:si+PT_CHAR_HEIGHT]
        mov [BDA_CHAR_HEIGHT], ax
        and byte [BDA_EQUIPMENT], 0xCF  ; equipment bits 5-4 (BDA-1): 10b colour 80x25,
        mov al, 0x20                    ; 11b for mode 07h (monochrome)
        and byte [BDA_VIDEO_CTL], ~VIDEO_CTL_MONO & 0xFF        ; 0087h bit 1 follows the mode,
        test byte [cs:di+TM_FLAGS], TM_MONO                     ;   1 after 07h and 0Fh, 0 after
        jz .equip                                               ;   any other (BDA-14, decision
        or byte [BDA_VIDEO_CTL], VIDEO_CTL_MONO                 ;   MONO-BIT; no monitor sense)
        mov al, 0x30
.equip: or [BDA_EQUIPMENT], al
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jz .done
        mov bh, [es:si+PT_CHAR_HEIGHT]  ; a graphics mode: INT 43h = the ROM font of the cell
        call rom_font                   ;   height, 8x16 in 11h and 12h, 8x14 in 0Fh and 10h,
        mov dx, ROMSEG                  ;   8x8 in the others (B00-16); AH=09h draws from it
        mov di, VEC_INT43               ;   (vga/gfx/gfx.inc)
        call set_vector
.done:  ret
