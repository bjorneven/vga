; vga/palette/cgapal.inc - INT 10h AH=0Bh, the CGA palette call.
; Layer: generic
;
; AH=0Bh is the CGA's colour select register (3D9h) as a BIOS call: a background or border colour
; and the choice of the two 4-colour palettes of modes 04h/05h. A VGA has no such register, so
; the BIOS puts the colours into the attribute controller's palette registers and keeps the CGA
; value in 0040:0066h (Ferraro 11.8, 9.3.2; RBIL INT 10/AH=0Bh; IBM section 2, "Interrupt 10H -
; Video", page 2-10 on). The rules are B0B-n.
;
; Routines: i10_cga_palette (AH=0Bh); attr_return (the end of a function that selected an
; attribute register, here and in vga/palette/attr.inc). pal_write is in vga/palette/attr.inc, the
; attribute controller access (attr_get, attr_set, attr_done) in vga/hw/regs.inc.

; ---------------------------------------------------------------------------
; AH=0Bh (B0B-1 to B0B-12; Ferraro 11.8): BH=00h sets the colour BL, BH=01h the palette BL.
; 0040:0066h, the CGA colour select copy, takes BL bits 4-0 (BH=00h) or BL bit 0 as bit 5 (BH=01h),
; its other bits kept (B0B-7); the attribute registers get a colour in RGBI coding, BL bits 2-0
; as bits 2-0 and the intensity BL bit 3 as bit 4 (B0B-2), through pal_write, so the dynamic save
; area follows (B0B-11).
;   BH=00h, text modes: the border, AR11, only (B0B-3).
;   BH=00h, 04h/05h: the background AR00 and the border AR11 (B0B-4), and AR01-03 the colours of
;     the current palette with BL bit 4 as their intensity (B0B-5).
;   BH=01h, 04h/05h: AR01-03 = 02h/04h/06h (palette 0) or 03h/05h/07h (palette 1), plus 10h when
;     0040:0066h bit 4, the intensity, is set (B0B-6); AR00 and AR11 stay.
;   05h acts exactly as 04h (B0B-13): a VGA does not show the CGA's 05h colours.
; Project choices where B0B-10 leaves the other graphics modes open (the function was made for
; 04h/05h):
;   BH=00h, 06h: the foreground AR01 only, as the CGA's colour select register sets the
;     foreground in 640x200 (VGADOC CGA.TXT, 3D9h "640x200 mode: ForeGround"); background and
;     border stay black, as on a CGA.
;   BH=00h, 0Dh-13h: the background AR00 and the border AR11, as RBIL INT 10/AH=0Bh/BH=00h
;     describes the graphics modes.
;   BH=01h outside 04h/05h changes 0040:0066h only, as the palettes of B0B-6 are those of modes
;     04h/05h. BH above 01h: nothing, as RBIL documents only 00h and 01h.
; Every register comes back as given (B0B-12).
; ---------------------------------------------------------------------------
i10_cga_palette:
        call current_mode_row
        jc int10_return
        mov cl, [cs:di+TM_FLAGS]        ; CL = the memory model
        mov ch, [cs:di+TM_STATE]        ; CH = the colours (ST_COL4: 04h, 05h with TM_CGA)
        mov bl, [bp+CALLER_BL]
        mov al, [BDA_CGA_PALETTE]
        cmp byte [bp+CALLER_BH], 0x01
        je .palette
        ja int10_return
        and al, 0xE0            ; BH=00h: bits 4-0 = BL bits 4-0 (B0B-7)
        mov ah, bl
        and ah, 0x1F
        or al, ah
        mov [BDA_CGA_PALETTE], al
        mov ah, bl
        and ah, 0x07            ; RGBI: BL bits 2-0 ...
        test bl, 0x08
        jz .rgbi
        or ah, 0x10             ; ... and the intensity as bit 4 (B0B-2)
.rgbi:  test cl, TM_CGA
        jz .border
        test ch, ST_COL2
        jz .border
        mov al, 0x01            ; 06h: the foreground (project choice, above)
        call pal_write
        jmp attr_return
.border:
        mov al, 0x11
        call pal_write          ; the border (B0B-3, B0B-4)
        test cl, TM_GRAPHICS
        jz attr_return          ; a text mode: the border only (B0B-3)
        mov al, 0x00
        call pal_write          ; the background (B0B-4)
        jmp .fore
.palette:
        and al, 0xDF            ; BH=01h: bit 5 = BL bit 0 (B0B-7)
        test bl, 0x01
        jz .pal0
        or al, 0x20
.pal0:  mov [BDA_CGA_PALETTE], al
.fore:  test cl, TM_CGA
        jz attr_return
        test ch, ST_COL4
        jz attr_return          ; the foreground colours are those of 04h/05h only
        mov ah, [BDA_CGA_PALETTE]
        and ah, 0x10            ; AH = the intensity, bit 4 ...
        test byte [BDA_CGA_PALETTE], 0x20
        jz .base
        inc ah                  ; ... plus 1 for palette 1 (cyan, magenta, white)
.base:  mov al, 0x01            ; AR01-03 = 02h/04h/06h or 03h/05h/07h (B0B-5, B0B-6)
.fg:    add ah, 2
        call pal_write
        inc al
        cmp al, 0x03
        jbe .fg
        ; fall through

; attr_return: the end of a function that selected an attribute register: the palette back to
; the display (attr_done: PAS = 1, B10-3), then int10_return.
attr_return:
        call attr_done
        jmp int10_return
