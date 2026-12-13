; vga/gfx/pixel.inc - INT 10h AH=0Ch write pixel and AH=0Dh read pixel, in every graphics mode.
; Layer: generic
;
; Background: a pixel is CX columns and DX rows from the screen's upper left corner, and where it
; is in video memory depends on the mode's memory model (vga/mode/modes.inc; Ferraro 7.4.3-7.4.16):
;   256-colour (13h)  the byte at A000:(DX x 320 + CX), all 8 bits its colour (B0C-2)
;   CGA (04h-06h)     at B800h, the even rows from 0000h and the odd ones from 2000h, 80 bytes a
;                     row; 4 pixels a byte (2 bits each) in 04h/05h, 8 (1 bit) in 06h, the
;                     leftmost in the high bits (B0C-3)
;   planar (0Dh-12h)  one bit of the byte DX x the bytes of a row + CX / 8 in each of the four
;                     planes at A000h, bit 7 - (CX mod 8) (B0C-4), on page BH in the modes with
;                     more than one page (B0C-6, gfx_page)
; Reading: Ferraro 11.9.1 (AH=0Ch), 11.9.2 (AH=0Dh); RBIL INT 10/AH=0Ch, 0Dh. The rules are
; B0C-n and B0Dh-1, B0D-2, B0D-3 of bios-rules.md.
;
; A planar pixel is written through the set/reset registers (Ferraro 10.5): GR00 holds the
; colour, GR01 = 0Fh takes every plane's bit from it, the bit mask GR08 leaves the byte's other
; 7 pixels as the latches hold them, and GR03 picks replace or XOR (B0C-5). A read of the byte
; first loads the latches. SR02 is left as the caller has it, so only the planes it enables
; change (B0C-4). A planar pixel is read one plane at a time with read mode 0 and the read map
; select GR04 (Ferraro 10.5). The graphics controller is put back as the caller had it (gfx_begin,
; gfx_return in vga/gfx/gfx.inc; the project choice described there).
;
; In a text mode both functions are not defined (B0C-7, B0D-3): they do nothing (project
; choice: no video memory or register changes where no rule says what to do).
;
; Speed: programs plot with AH=0Ch one pixel a call, so the address is computed with shifts and
; one multiply, and the CGA and 13h paths write without touching a register.
;
; Routines: i10_write_pixel (AH=0Ch), i10_read_pixel (AH=0Dh), pixel_at.

; ---------------------------------------------------------------------------
; pixel_at: where the caller's pixel is: ES:DI = its byte, AH = the mask of its bits in that byte,
; CL = the bit position of its lowest bit, AL = the memory model (TM_FLAGS). In: CX = column,
; DX = row (the caller's), BX = the caller's BH, the page; ES = the video memory (gfx_begin);
; DS = 0040h. Clobbers: BX, CX.
; ---------------------------------------------------------------------------
pixel_at:
        call gfx_model
        test al, TM_256
        jz .cga
        imul di, dx, 320        ; 13h: DX x 320 + CX (B0C-2), one page
        add di, cx
        mov ah, 0xFF
        mov cl, 0
        ret
.cga:   test al, TM_CGA
        jz .planar
        mov di, dx
        shr di, 1
        imul di, di, CGA_LINE   ; the row in its half ...
        test dl, 1
        jz .even
        add di, CGA_ODD         ; ... the odd rows from 2000h (B0C-3)
.even:  push ax
        call gfx_cw             ; AX = 2 (04h, 05h: 4 pixels a byte) or 1 (06h: 8)
        cmp al, 2
        pop ax
        jne .cga1
        mov bx, cx
        shr bx, 2
        add di, bx              ; DI = the byte, CX / 4 bytes in
        and cl, 3
        neg cl
        add cl, 3
        add cl, cl              ; CL = (3 - CX mod 4) x 2, pixel 0 in bits 7-6
        mov ah, 0x03
        shl ah, cl
        ret
.cga1:  mov bx, cx
        shr bx, 3
        add di, bx              ; DI = the byte, CX / 8 bytes in
        jmp .bit
.planar:
        push ax
        call gfx_page           ; AX = the start of page BH (B0C-6)
        mov di, ax
        mov ax, [BDA_COLUMNS]   ; the bytes of a scan line, a byte a cell (vga/mode/modes.inc)
        imul ax, dx
        add di, ax
        mov bx, cx
        shr bx, 3
        add di, bx              ; DI = the byte, CX / 8 bytes in the row (B0C-4)
        pop ax
.bit:   and cl, 7
        neg cl
        add cl, 7               ; CL = 7 - CX mod 8, the leftmost pixel in bit 7
        mov ah, 0x01
        shl ah, cl
        ret

; ---------------------------------------------------------------------------
; AH=0Ch (B0C-1 to B0C-7): the pixel at column CX, row DX (of page BH in the modes with more than
; one page) gets colour AL. AL bit 7 = 1 XORs the colour into the pixel, except in 13h (B0C-5,
; B0C-2). Nothing is returned.
; ---------------------------------------------------------------------------
i10_write_pixel:
        call gfx_mode
        jc int10_return         ; a text mode: not defined (B0C-7)
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_write_pixel          ; a VESA packed or direct colour mode: vga/gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        movzx bx, byte [bp+CALLER_BH]
        call pixel_at
        mov bl, [bp+CALLER_AL]  ; BL = the colour
        test al, TM_256
        jz .cga
        mov [es:di], bl         ; 13h: all 8 bits, no XOR (B0C-2)
        jmp .done
.cga:   test al, TM_CGA
        jz .planar
        mov al, bl
        shl al, cl
        and al, ah              ; AL = the colour bits at the pixel's place (B0C-3)
        test bl, 0x80
        jnz .cxor
        not ah
        and [es:di], ah         ; the pixel's bits cleared ...
        or [es:di], al          ; ... and set to the colour
        jmp .done
.cxor:  xor [es:di], al         ; the colour XORed into the pixel (B0C-5)
        jmp .done
.planar:
        mov bh, ah              ; BH = the pixel's bit
        SET_GR 0x05, 0x00       ; write mode 0
        mov ah, bl
        and ah, 0x0F
        mov al, 0x00            ; GR00, set/reset = the colour ...
        call gr_set
        SET_GR 0x01, 0x0F       ; ... for every plane (B0C-4)
        mov ah, 0x00            ; GR03 = replace ...
        test bl, 0x80
        jz .func
        mov ah, 0x18            ; ... or XOR with the latches (B0C-5)
.func:  mov al, 0x03
        call gr_set
        mov ah, bh
        mov al, 0x08            ; GR08, bit mask = the pixel alone
        call gr_set
        mov al, [es:di]         ; load the latches: the byte's other pixels
        mov [es:di], al         ; the data comes from set/reset
.done:  jmp gfx_return

; ---------------------------------------------------------------------------
; AH=0Dh (B0Dh-1, B0D-2, B0D-3): AL = the colour of the pixel at column CX, row DX (of page BH in
; the modes with more than one page, B0D-2): the byte in 13h, 0-3 in 04h/05h, 0-1 in 06h, the
; bits of planes 0-3 as bits 0-3 in the planar modes. AH comes back as given (project choice:
; bios-rules open question 24 (AH=01h-0Eh, 13h) leaves it open).
; ---------------------------------------------------------------------------
i10_read_pixel:
        call gfx_mode
        jc int10_return         ; a text mode: not defined (B0D-3)
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_read_pixel          ; a VESA packed or direct colour mode: vga/gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        movzx bx, byte [bp+CALLER_BH]
        call pixel_at
        test al, TM_256
        jz .cga
        mov al, [es:di]         ; 13h: the byte
        jmp .done
.cga:   test al, TM_CGA
        jz .planar
        mov al, [es:di]
        and al, ah
        shr al, cl              ; the pixel's bits as bits 1-0 (or 0)
        jmp .done
.planar:
        mov bh, ah              ; BH = the pixel's bit
        mov bl, 0               ; BL = the colour, one plane's bit at a time
        SET_GR 0x05, 0x00       ; read mode 0
        mov cl, 3               ; from plane 3 down to plane 0
.plane: mov ah, cl
        mov al, 0x04            ; GR04, read map select = plane CL
        call gr_set
        add bl, bl
        test [es:di], bh
        jz .zero
        inc bl                  ; the plane's bit of the pixel is 1
.zero:  dec cl
        jns .plane
        mov al, bl
.done:  mov [bp+CALLER_AL], al
        jmp gfx_return
