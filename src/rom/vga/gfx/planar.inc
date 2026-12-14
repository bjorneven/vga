; vga/gfx/planar.inc - the text calls in the planar graphics modes 0Dh-12h: draw a glyph, read a
; cell's pattern, move and blank the lines of a scroll. vga/gfx/gfx.inc holds the INT 10h functions and
; calls these for a planar mode.
; Layer: generic
;
; Background: four planes behind A0000h, one bit of each pixel's colour in each plane, 8 pixels a
; byte with the leftmost in bit 7, so a cell is one byte of each scan line and a scan line is the
; columns (0040:004Ah) in bytes (Ferraro 7.4.10-7.4.14). The CPU reaches the planes through the
; graphics controller and the sequencer's map mask SR02 (Ferraro 10.5, 10.3): with write mode 0 a
; byte goes into each plane SR02 enables; a read loads the four latches, which write mode 1
; writes back to all four planes at once, and which the XOR function (GR03 = 18h) combines with
; the CPU's byte; read mode 1 returns, for each of a byte's 8 pixels, whether its colour equals
; GR02 in the planes GR07 names (colour compare). The registers changed here are put back by the
; INT 10h function (gfx_begin, gfx_return in vga/gfx/gfx.inc).
;
; Routines: draw_planar, planar_pattern, planar_scroll_move, planar_scroll_fill.

; draw_planar: the glyph at FS:SI in colour BL at the cell at DI, a planar mode: write
; mode 0, no set/reset, every bit from the CPU, SR02 choosing the planes (Ferraro 10.5, 10.3).
; BL bit 7 = 0: the whole cell is replaced, font bit 1 gives colour BL bits 3-0, font bit 0
; colour 0 (B09-6): the planes of the colour get the glyph, then the other planes get 00h. In the
; 2-colour mode 11h BL bits 6-0 do not count: the colour is 0Fh, every plane (B09-12).
; BL bit 7 = 1: the colour is XORed into the pixels whose font bit is 1, the others keep theirs
; (B09-7): with the XOR function (GR03 = 18h) each glyph byte is combined with the latches a read
; just loaded, in the planes of the colour. Only this path reads video memory; replacing needs
; no latches. In: ES = A000h, DS = 0040h. Kept: BX, DX, DI. Clobbers: AX, CX, SI.
draw_planar:
        push bx
        push dx
        push di
        cmp byte [BDA_MODE], 0x11
        jne .colour
        or bl, 0x0F             ; 11h: every plane (B09-12)
.colour:
        SET_GR 0x05, 0x00       ; write mode 0
        SET_GR 0x01, 0x00       ; no set/reset
        SET_GR 0x08, 0xFF       ; every bit from the CPU
        mov ah, bl
        and ah, 0x0F
        mov al, 0x02            ; SR02 = the planes of the colour
        call sr_set
        mov dx, [BDA_COLUMNS]   ; DX = the bytes of a scan line, one a cell
        movzx cx, byte [BDA_CHAR_HEIGHT]
        test bl, 0x80
        jnz .xor
        SET_GR 0x03, 0x00       ; replace
.glyph: mov al, [fs:si]         ; the glyph bytes, one per scan line
        inc si
        mov [es:di], al
        add di, dx
        dec cx
        jnz .glyph
        mov ah, bl
        not ah
        and ah, 0x0F
        mov al, 0x02            ; SR02 = the other planes ...
        call sr_set
        pop di
        push di
        movzx cx, byte [BDA_CHAR_HEIGHT]
.zero:  mov byte [es:di], 0     ; ... get 00h
        add di, dx
        dec cx
        jnz .zero
        jmp .done
.xor:   SET_GR 0x03, 0x18       ; XOR with the latches
.xline: mov al, [es:di]         ; load the latches
        mov al, [fs:si]
        inc si
        mov [es:di], al
        add di, dx
        dec cx
        jnz .xline
.done:  pop di
        pop dx
        pop bx
        ret


; planar_pattern: the cell at DI as a pattern, one byte per scan line, a bit 1 for each pixel not
; of colour 0 (B08-2, B08-5): read mode 1 compares each pixel with colour 0 in all four planes
; (Ferraro 10.5), and the result is inverted. In: ES = A000h, DS = 0040h, CX = the scan lines,
; SS:SI = the pattern buffer. Clobbers: AX, CX, SI, DI.
planar_pattern:
        SET_GR 0x05, 0x08       ; read mode 1
        SET_GR 0x02, 0x00       ; compare with colour 0 ...
        SET_GR 0x07, 0x0F       ; ... in all four planes
.line:  mov al, [es:di]         ; a bit = 1 for each pixel of colour 0 ...
        not al                  ; ... so 1 for each pixel of the character
        mov [ss:si], al
        inc si
        add di, [BDA_COLUMNS]
        dec cx
        jnz .line
        ret

; planar_scroll_move: CX scan lines of AX bytes from DS:SI to ES:DI, the step from line to line
; BX (negative going up). Write mode 1 copies the four latches a read loaded into the four
; planes (Ferraro 10.5), so a byte at a time: a wider read would load the latches for its last
; byte only (src/assembly.md). Clobbers: AX, CX, SI, DI.
planar_scroll_move:
        push dx
        push ax
        SET_GR 0x05, 0x01       ; write mode 1: the latches into the four planes
        SET_SR 0x02, 0x0F
        pop dx                  ; DX = the width
.line:  push cx
        push si
        push di
        mov cx, dx
        rep movsb
        pop di
        pop si
        pop cx
        add si, bx
        add di, bx
        dec cx
        jnz .line
        pop dx
        ret

; planar_scroll_fill: DX scan lines of CX bytes from ES:DI on, step BX, in colour AH, as B06-7
; says: FFh in the planes of the colour, 00h in the others, with write mode 0, every bit from
; the CPU (Ferraro 10.5, 10.3). Clobbers: AX.
planar_scroll_fill:
        push ax
        SET_GR 0x05, 0x00       ; write mode 0, every bit from the CPU, replace
        SET_GR 0x01, 0x00
        SET_GR 0x03, 0x00
        SET_GR 0x08, 0xFF
        pop ax
        push ax
        and ah, 0x0F
        mov al, 0x02            ; SR02 = the planes of the colour ...
        call sr_set
        mov al, 0xFF            ; ... get FFh
        call bytes_fill
        pop ax
        not ah
        and ah, 0x0F
        mov al, 0x02            ; SR02 = the other planes ...
        call sr_set
        xor al, al              ; ... get 00h
        jmp bytes_fill
