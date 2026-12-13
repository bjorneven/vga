; vga/gfx/cga.inc - the text calls in the CGA graphics modes 04h-06h: draw a glyph, read a cell's
; pattern, step from one scan line of a cell to the next. vga/gfx/gfx.inc holds the INT 10h functions
; and calls these in a CGA mode; its scroll moves and fills these modes' lines as plain bytes,
; each half of B800h on its own (bytes_move, bytes_fill).
; Layer: generic
;
; Background: packed pixels at B800h, 2 bits a pixel in 04h/05h (320x200, 4 colours) and 1 bit in
; 06h (640x200, 2 colours), the leftmost pixel in the high bits of a byte, 80 bytes a scan line,
; the even lines from B800:0000h and the odd ones from B800:2000h (Ferraro 7.4.3, 7.4.4, 7.4.6).
; A cell is 8x8 pixels, 2 bytes wide in 04h/05h and 1 in 06h, its 8 lines alternating between
; the two halves. The font is split: codes 00h-7Fh at INT 43h, 80h-FFh at INT 1Fh (B08-3, B09-5;
; gfx_draw in vga/gfx/gfx.inc picks the half). These routines write video memory with plain CPU moves
; and change no register.
;
; Routines: draw_cga, cga_pattern, cga_next_line.

; draw_cga: the glyph at FS:SI in colour BL at the cell at DI, a CGA mode (04h-06h). The cell's
; lines alternate between the halves of B800h: after a line in the even half the next is at the
; same offset in the odd half (2000h higher), after one in the odd half at the next 80 bytes of
; the even half (Ferraro 7.4.3). BL bit 7 = 0: the whole cell is replaced, font bit 1 giving the
; colour (BL bits 1-0 in 04h/05h; in 06h always 1, BL bits 6-0 do not count, B09-12) and font
; bit 0 colour 0 (B09-6); BL bit 7 = 1: the colour is XORed into the pixels whose font bit is 1
; (B09-7).
; 04h/05h: a glyph byte becomes a word, each font bit 2 bits, its high nibble the first byte
; (pixels 0-3) and its low nibble the second, through cga_spread; ANDed with the colour in every
; 2-bit pixel (colour x 5555h) that is the line's two bytes. 06h: the glyph byte as it is.
; In: ES = B800h, DS = 0040h. Kept: BX, DX, DI. Clobbers: AX, CX, SI.
cga_spread:                     ; a nibble, bit 3 the leftmost pixel, as four 2-bit pixels
%assign n 0
%rep 16
        db ((n & 8) ? 0xC0 : 0) | ((n & 4) ? 0x30 : 0) | ((n & 2) ? 0x0C : 0) | ((n & 1) ? 0x03 : 0)
%assign n n + 1
%endrep

draw_cga:
        push bx
        push dx
        push di
        movzx cx, byte [BDA_CHAR_HEIGHT]
        call gfx_cw
        cmp al, 2
        jne .mono
        movzx dx, bl
        and dl, 0x03
        imul dx, dx, 0x5555     ; DX = the colour in all 8 pixels of a line
        test bl, 0x80
        jnz .xor2
.put2:  call .spread
        and ax, dx              ; the colour where the font bit is 1, colour 0 elsewhere
        mov [es:di], ax
        call cga_next_line
        jnz .put2
        jmp .done
.xor2:  call .spread
        and ax, dx
        xor [es:di], ax         ; the colour XORed into the font's pixels
        call cga_next_line
        jnz .xor2
        jmp .done
.mono:  test bl, 0x80          ; 06h: font bit 1 is pixel value 1 (B09-12)
        jnz .xor1
.put1:  mov al, [fs:si]
        inc si
        mov [es:di], al
        call cga_next_line
        jnz .put1
        jmp .done
.xor1:  mov al, [fs:si]
        inc si
        xor [es:di], al
        call cga_next_line
        jnz .xor1
.done:  pop di
        pop dx
        pop bx
        ret
; .spread: AX = the glyph byte at FS:SI (SI on) as four 2-bit pixels in AL and four in AH.
; Clobbers: BX.
.spread:
        movzx bx, byte [fs:si]
        inc si
        mov ah, bl
        and ah, 0x0F
        shr bx, 4
        mov al, [cs:cga_spread+bx]      ; pixels 0-3, from font bits 7-4
        movzx bx, ah
        mov ah, [cs:cga_spread+bx]      ; pixels 4-7, from font bits 3-0
        ret
; cga_next_line: DI = the next scan line of a cell, CX one less (ZF = 1 after the last). After a
; line in the even half the next is at the same offset in the odd half; after one in the odd
; half, the next 80 bytes on in the even half (Ferraro 7.4.3). A cell's top line is in the even
; half (gfx_cell). Kept: everything but CX, DI.
cga_next_line:
        xor di, CGA_ODD         ; even half -> odd half, or odd -> even ...
        test di, CGA_ODD
        jnz .count
        add di, CGA_LINE        ; ... and then one line down
.count: dec cx
        ret

; cga_pattern: the cell at DI as a pattern, one byte per scan line, a bit 1 for each pixel not of
; colour 0 (B08-2, B08-5): in 06h the line's byte as it is, in 04h/05h one bit for each 2-bit
; pixel of its two bytes. In: ES = B800h, DS = 0040h, CX = the scan lines, SS:SI = the pattern
; buffer. Clobbers: AX, BX, CX, SI, DI.
cga_pattern:
        call gfx_cw
        mov bx, ax              ; BL = 2 (04h, 05h) or 1 (06h), BH = 0
.line:  mov ax, [es:di]         ; AL = the line's first byte, AH the second
        cmp bl, 2
        je .two
        mov [ss:si], al         ; 06h: a pixel not 0 is a 1 bit already
        jmp .next
.two:   push cx
        xchg al, ah             ; AX = the 8 pixels, pixel 0 in bits 15-14
        mov cx, 8
.pair:  add bh, bh              ; BH = the pattern so far, one bit on
        test ah, 0xC0
        jz .zero
        inc bh                  ; a pixel not 0
.zero:  shl ax, 2
        dec cx
        jnz .pair
        mov [ss:si], bh
        mov bh, 0
        pop cx
.next:  inc si
        call cga_next_line
        jnz .line
        ret
