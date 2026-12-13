; vga/gfx/col256.inc - the text calls in the 256-colour mode 13h: draw a glyph, read a cell's pattern.
; vga/gfx/gfx.inc holds the INT 10h functions and calls these in mode 13h; its scroll moves and fills
; this mode's lines as plain bytes (bytes_move, bytes_fill).
; Layer: generic
;
; Background: one byte a pixel, 320 bytes a scan line at A0000h, chain 4 putting each byte in
; the plane its address picks without the program seeing planes (Ferraro 7.4.15-7.4.16), 40
; columns by 25 rows of 8x8 cells (MODE-5). A cell is 8 bytes wide; the colour BL is all 8 bits
; and there is no XOR (B09-8). These routines write video memory with plain CPU moves and
; change no register.
;
; Routines: draw_256, pattern_256.

; draw_256: the glyph at FS:SI in colour BL at the cell at DI, the 256-colour mode (13h): each of
; the cell's 8 bytes a scan line gets BL for font bit 1 or BH for font bit 0 (B09-6, B09-8,
; B09-13; no XOR in this mode). AH=09h and 0Ah pass the caller's BH, AH=0Eh and 13h BH = 0 (BH
; is a page for them). No branch per pixel: with BL = colour xor background, ADD AH,AH moves the
; next font bit into CF, SBB AL,AL makes it FFh or 00h, AND AL,BL and XOR AL,BH the pixel, 1 clock
; each on a 486 (i486 PRM), where a branch on the font bit would be taken half the time (3
; clocks) and mispredicted on a Pentium (P5 opt). The 8 pixels of a scan line are unrolled.
; In: ES = A000h, DS = 0040h. Kept: BX, DX, DI. Clobbers: AX, CX, SI.
draw_256:
        push bx
        push dx
        push di
        xor bl, bh              ; BL = the colour xor the background
        mov dx, [BDA_COLUMNS]
        shl dx, 3
        sub dx, 8               ; DX = from the end of the cell's scan line to the next one
        movzx cx, byte [BDA_CHAR_HEIGHT]
.line:  mov ah, [fs:si]         ; AH = the glyph byte, bit 7 the leftmost pixel
        inc si
%rep 8
        add ah, ah              ; CF = the next font bit
        sbb al, al              ; AL = FFh or 00h
        and al, bl
        xor al, bh              ; AL = the colour or the background
        mov [es:di], al
        inc di
%endrep
        add di, dx
        dec cx
        jnz .line
        pop di
        pop dx
        pop bx
        ret


; pattern_256: the cell at DI as a pattern, one byte per scan line, a bit 1 for each pixel not of
; colour 0 (B08-2, B08-5). In: ES = A000h, DS = 0040h, CX = the scan lines, SS:SI = the pattern
; buffer. Clobbers: AX, BX, CX, SI, DI.
pattern_256:
        mov bx, [BDA_COLUMNS]
        shl bx, 3               ; BX = the bytes in a scan line
.line:  push cx
        push di
        mov cx, 8
.pixel: cmp byte [es:di], 1     ; CF = 1 for a pixel of colour 0 ...
        cmc                     ; ... so 1 for a pixel of the character
        adc ah, ah              ; shifted in from the right (ADC 1 clock, RCL 3: i486 PRM)
        inc di
        dec cx
        jnz .pixel
        mov [ss:si], ah
        inc si
        pop di
        pop cx
        add di, bx
        dec cx
        jnz .line
        ret
