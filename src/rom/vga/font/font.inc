; vga/font/font.inc - INT 10h AH=11h: load a text font, select the character blocks, set the
; graphics font, report the fonts. The fonts in plane 2 and the routines that load them are in
; vga/font/fontload.inc.
; Layer: generic
;
; AH=11h lets a program put glyphs of its own into plane 2 (a system BIOS POST seen on a real
; mainboard draws its logo in text mode this way, as characters whose glyphs it loads), load
; another ROM font with the rows and the CRTC recalculated for its height (43- and 50-line text,
; MODE-16), choose the blocks of plane 2 the characters come from (SR03), point the graphics
; modes at another font (INT 43h, INT 1Fh), and find the ROM fonts (AX=1130h). Reading: Ferraro
; 11.12 (one section per AL); RBIL INT 10/AH=11h; IBM section 2, "Interrupt 10H - Video" (page
; 2-10 on); the rules B1100-n to B1130-n, B11-1.
;
; Routines: i10_font, font_text, font_recalc, font_block, font_graphics, font_info; the table
; font_ptrs.

; ---------------------------------------------------------------------------
; AH=11h (B11-1; Ferraro 11.12): AL selects the function. The high nibble is the group: 00h load
; a text font, 10h load a text font and recalculate the rows, 20h set the graphics font, 30h get
; font information; the low nibble the font: 0 the caller's, 1 ROM 8x14, 2 ROM 8x8, 4 ROM 8x16 in
; the text groups (3 in group 00h: select the blocks), 0 INT 1Fh, 1 the caller's, 2 ROM 8x14, 3
; ROM 8x8, 4 ROM 8x16 in group 20h. Any other AL changes nothing (B11-1).
; ---------------------------------------------------------------------------
i10_font:
        mov al, [bp+CALLER_AL]
        cmp al, 0x03
        je font_block
        cmp al, 0x30
        je font_info
        mov ah, al
        and ah, 0xF0            ; AH = the group
        and al, 0x0F            ; AL = the font
        cmp al, 0x04
        ja int10_return
        cmp ah, 0x20
        je font_graphics
        cmp al, 0x03
        je int10_return         ; 13h: no function
        cmp ah, 0x10
        jbe font_text
        jmp int10_return

; ---------------------------------------------------------------------------
; AX=1100h-1102h, 1104h (B1100-1 to B1100-6) and 1110h-1112h, 1114h (B1110-1 to B1110-9), text
; modes only (B1100-5): glyphs into block BL of plane 2, the caller's (AL = 00h, 10h: CX glyphs
; of BH bytes at ES:BP, the first at code DX) or all 256 of a ROM font; the text in planes 0 and
; 1 stays. The 8x14 font is the plain table, without the 9x14 alternates (B1100-7 leaves it open;
; project choice). Then the mode's own plane access again (font_put), and in group 10h the
; rows and the CRTC for the new height (font_recalc). AX=1110h with BH = 0 changes nothing: there
; are no rows of height 0 (project choice). The index registers come back as found (CONV-9).
; In: AH = the group (00h, 10h), AL = the font (0, 1, 2, 4).
; ---------------------------------------------------------------------------
font_text:
        cmp ax, 0x1000
        jne .text
        cmp byte [bp+CALLER_BH], 0
        je int10_return
.text:  push ax                 ; [bp-2]: AL = the font, [bp-1] = AH, the group
        call text_seg
        jc .end
        mov dx, SEQ_INDEX       ; the index registers as found (CONV-9)
        in al, dx
        push ax
        mov dx, GC_INDEX
        in al, dx
        push ax
        call crtc_port
        in al, dx
        push ax
        mov bl, [bp+CALLER_BL]  ; BL = the block
        mov al, [bp-2]
        or al, al
        jnz .rom
        mov fs, [bp+CALLER_ES]  ; the caller's glyphs
        mov si, [bp+CALLER_BP]
        mov cx, [bp+CALLER_CX]
        mov dx, [bp+CALLER_DX]
        mov bh, [bp+CALLER_BH]
        jmp .load
.rom:   push cs                 ; a ROM font, all 256 glyphs (B1100-4): AL = 1 8x14, 2 8x8,
        pop fs                  ;   4 8x16
        mov cx, 256
        xor dx, dx
        mov bh, 14
        cmp al, 0x01
        je .font
        mov bh, 8
        cmp al, 0x02
        je .font
        mov bh, 16
.font:  call rom_font
        mov si, ax
.load:  call font_put           ; ES:SI = the parameter table entry of the mode
        cmp byte [bp-1], 0x10
        jne .index
        call font_recalc        ; with BH = the height
.index: pop ax                  ; the index registers as found
        call crtc_port
        out dx, al
        pop ax
        mov dx, GC_INDEX
        out dx, al
        pop ax
        mov dx, SEQ_INDEX
        out dx, al
.end:   pop ax
        jmp int10_return

; font_recalc: the text geometry for characters BH (1-32) lines high, at the scan lines the mode
; was set with, the entry's rows x character height (400, 350 or 200):
;   0040:0085h = H (B1110-3); rows = scan lines / H, 0040:0084h = rows - 1 (B1110-4);
;   0040:004Ch = rows x columns x 2 (B1110-8); CR09 bits 4-0 = H - 1 (B1110-5);
;   vertical display end = rows x H - 1, or rows x H x 2 - 1 in a double-scanned 200-line mode
;   (the entry's CR09 bit 7), in CR12 and CR07 bits 1 (bit 8) and 6 (bit 9) (B1110-6);
;   the cursor at the bottom of the cell, CR0A bits 4-0 = H - 2, CR0B bits 4-0 = H - 1 (B1110-7).
; CR07 is write-protected while CR11 bit 7 = 1 (Ferraro 10.4.18); CR11 comes back as found.
; In: BH = H, ES:SI = the entry, DS = 0040h. Clobbers: AX, BX, CX, DX, DI.
font_recalc:
        movzx di, bh            ; DI = H
        mov [BDA_CHAR_HEIGHT], di
        mov al, [es:si+PT_LAST_ROW]
        inc al
        mul byte [es:si+PT_CHAR_HEIGHT] ; AX = the mode's scan lines
        xor dx, dx
        div di                  ; AX = rows
        mov cx, ax
        dec al
        mov [BDA_LAST_ROW], al
        mov ax, cx
        mul word [BDA_COLUMNS]
        add ax, ax
        mov [BDA_PAGE_SIZE], ax
        mov ax, cx
        mul di                  ; AX = rows x H
        test byte [es:si+PT_CRTC+0x09], 0x80
        jz .end_line
        add ax, ax              ; double scan: each line shown twice
.end_line:
        dec ax
        mov cx, ax              ; CX = the vertical display end
        mov al, 0x12
        mov ah, cl
        call cr_set
        mov al, 0x11
        call cr_get
        push ax                 ; CR11 as found
        MOD_CR 0x11, 0x80, 0x00
        xor bl, bl
        test ch, 0x01
        jz .bit9
        or bl, 0x02             ; bit 8 into CR07 bit 1
.bit9:  test ch, 0x02
        jz .cr07
        or bl, 0x40             ; bit 9 into CR07 bit 6
.cr07:  MOD_CR 0x07, 0x42, bl
        pop ax
        mov al, 0x11
        call cr_set
        mov bx, di
        dec bl                  ; BL = H - 1
        MOD_CR 0x09, 0x1F, bl
        MOD_CR 0x0B, 0x1F, bl
        dec bl
        and bl, 0x1F            ; BL = H - 2
        MOD_CR 0x0A, 0x1F, bl
        ret

; ---------------------------------------------------------------------------
; AX=1103h (B1103-1): SR03 (character map select) = BL; the sequencer index comes back as found
; (CONV-9).
; ---------------------------------------------------------------------------
font_block:
        mov dx, SEQ_INDEX
        in al, dx
        push ax
        mov al, 0x03
        mov ah, [bp+CALLER_BL]
        call sr_set
        pop ax
        out dx, al
        jmp int10_return

; ---------------------------------------------------------------------------
; AX=1120h-1124h (B1120-1, B1120-2, B1121-1 to B1121-4): only pointers and BIOS data change.
; 1120h: INT 1Fh = ES:BP (the 8x8 glyphs of codes 80h-FFh). 1121h-1124h: INT 43h = the caller's
; font ES:BP of CX lines, or the ROM 8x14, 8x8, 8x16 font; 0040:0085h = its height; 0040:0084h =
; rows - 1, the rows BL = 01h 14, 02h 25, 03h 43, 00h DL. Another BL leaves 0040:0084h as it is
; (project choice: no public source names more).
; In: AL = the font (0-4).
; ---------------------------------------------------------------------------
font_graphics:
        or al, al
        jnz .font
        mov ax, [bp+CALLER_BP]
        mov dx, [bp+CALLER_ES]
        mov di, VEC_INT1F
        call set_vector
        jmp int10_return
.font:  mov cx, [bp+CALLER_CX]  ; 1121h: the caller's font of CX lines
        cmp al, 0x01
        jne .rom
        mov ax, [bp+CALLER_BP]
        mov dx, [bp+CALLER_ES]
        jmp .set
.rom:   mov cl, 14              ; the ROM fonts (B1120-2: the tables of AX=1130h BH=02h, 03h,
        cmp al, 0x02            ;   06h): AL = 2 8x14, 3 8x8, 4 8x16
        je .height
        mov cl, 8
        cmp al, 0x03
        je .height
        mov cl, 16
.height:
        xor ch, ch
        mov bh, cl
        call rom_font
        mov dx, ROMSEG
.set:   mov di, VEC_INT43
        call set_vector
        mov [BDA_CHAR_HEIGHT], cx
        mov al, [bp+CALLER_DX]  ; DL: the rows when BL = 00h
        mov ah, [bp+CALLER_BL]
        or ah, ah
        jz .rows
        mov al, 14
        cmp ah, 0x01
        je .rows
        mov al, 25
        cmp ah, 0x02
        je .rows
        mov al, 43
        cmp ah, 0x03
        jne int10_return
.rows:  dec al
        mov [BDA_LAST_ROW], al
        jmp int10_return

; ---------------------------------------------------------------------------
; AX=1130h (B1130-1 to B1130-5): ES:BP = the font BH names: 00h the INT 1Fh vector, 01h the INT 43h
; vector (their contents now), 02h ROM 8x14, 03h ROM 8x8, 04h its codes 80h-FFh, 05h the 9x14
; alternates, 06h ROM 8x16, 07h the 9x16 alternates; CX = 0040:0085h, the height on the screen
; now; DL = 0040:0084h, rows - 1. BH above 07h changes nothing (project choice, as B11-1).
; ---------------------------------------------------------------------------
font_info:
        movzx bx, byte [bp+CALLER_BH]
        cmp bx, 0x07
        ja int10_return
        cmp bl, 0x01
        ja .rom
        mov di, VEC_INT1F
        jb .vector
        mov di, VEC_INT43
.vector:
        push ds
        push word 0
        pop ds
        mov ax, [di]
        mov dx, [di+2]
        pop ds
        jmp .out
.rom:   add bx, bx
        mov ax, [cs:font_ptrs+bx-4]
        mov dx, ROMSEG
.out:   mov [bp+CALLER_BP], ax
        mov [bp+CALLER_ES], dx
        mov ax, [BDA_CHAR_HEIGHT]
        mov [bp+CALLER_CX], ax
        mov al, [BDA_LAST_ROW]
        mov [bp+CALLER_DX], al
        jmp int10_return

; The ROM fonts of AX=1130h BH=02h-07h.
font_ptrs:
        dw font8x14, font8x8, font8x8 + 128*8, alt9x14, font8x16, alt9x16
