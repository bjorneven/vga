; vga/text/cursor.inc - INT 10h AH=01h-05h: cursor shape, cursor position, light pen, display page.
; Layer: generic
;
; Background: the BIOS keeps a cursor position for each of the eight text pages in the BIOS data
; area (0040:0050h); only the active page's cursor is shown, by the CRTC's cursor location
; registers CR0Eh/CR0Fh, and its shape by CR0Ah/CR0Bh (Ferraro 6.6 "The Cursor", 10.4.11-10.4.16;
; BIOS calls: Ferraro 11.3, 11.5). A page is a slice of the text buffer; the CRTC's start address
; CR0Ch/CR0Dh selects which one is shown (Ferraro 6.4, 11.5.1).
;
; Routines: i10_cursor_shape, i10_set_cursor, i10_get_cursor, i10_light_pen, i10_set_page;
; set_cursor, cursor_of_page, crtc_write_pair.

; ---------------------------------------------------------------------------
; AH=01h (B01-1 to B01-10; Ferraro 11.3.1): the cursor shape, CH = start line (bits 6-5 = 01b:
; cursor off), CL = end line. CX goes to 0040:0060h as given (B01-2); in a text mode CR0Ah/CR0Bh
; get it, 1E00h for a cursor that is off, scaled to the character height when cursor emulation is
; on (cursor_emulate).
; ---------------------------------------------------------------------------
i10_cursor_shape:
        mov cx, [bp+CALLER_CX]
        mov [BDA_CURSOR_SHAPE], cx
        call text_seg           ; text modes only (B01-8)
        jc int10_return
        call cursor_emulate
        mov al, 0x0A            ; CR0Ah = CH, CR0Bh = CL
        call crtc_write_pair
        jmp int10_return

; cursor_emulate: CX = the shape as programs give it for an 8-line CGA cell, made the CR0Ah/CR0Bh
; pair. CH bits 6-5 = 01b (cursor off): 1E00h, a start line above the end line (B01-6), whatever
; the rest of CX and emulation on or off; 10b or 11b: CX as given, never scaled (B01-7). 00b:
; adjusted to the character height H (0040:0085h) when emulation is on (0040:0087h bit 0 = 0;
; B01-4, B01-5; Ferraro 11.13.7, Tables 11.23 and 11.24), with start s = CH bits 4-0 and end
; e = CL bits 4-0, the first case that matches:
;   e = 0: unchanged (B01-10);
;   s above e: e to the last line, CL / H - 1 (B01-10, decision CUR-WRAP);
;   e = H - 1 with H = 8 or 16, a shape already made for this cell: unchanged (B01-9, CUR-0F);
;   an overbar (e <= 3): unchanged (B01-5);
;   an underline (s + 2 >= e): the same thickness, ending on line H - 2 (0607h -> 0D0Eh at 16
;     lines, VGATEST's IBM default, B00-18; 0B0Ch at 14, the project's 350-line default,
;     B00-18), on H - 1 in an 8-line cell (B01-5, CUR-8);
;   a full block (s <= 2): from the start to the last line;
;   otherwise a half block: from line H / 2 to the last line.
; The 8-line cell of the 200-line modes is adjusted too (B01-5, decision CUR-8).
; Clobbers: AX, BL, DL.
cursor_emulate:
        mov al, ch
        and al, 0x60
        jz .emul                ; 00b: a cursor that shows
        cmp al, 0x20
        jne .done               ; 10b, 11b: as given (B01-7)
        mov cx, 0x1E00          ; 01b, off: start 1Eh above end 00h (B01-7)
        ret
.emul:  test byte [BDA_VIDEO_CTL], VIDEO_CTL_NO_EMUL
        jnz .done               ; emulation off: as given (B01-3)
        mov bl, [BDA_CHAR_HEIGHT]
        mov dl, bl
        dec dl                  ; DL = the last line of the cell
        mov al, ch
        and al, 0x1F            ; AL = start
        mov ah, cl
        and ah, 0x1F            ; AH = end
        jz .done                ; end line 0 (B01-10)
        cmp al, ah
        ja .wrap
        cmp ah, dl
        jne .adjust
        cmp bl, 8
        je .done                ; ends on the last of 8 lines (B01-9)
        cmp bl, 16
        je .done                ; ends on the last of 16 lines (B01-9)
.adjust:
        cmp ah, 3
        jbe .done               ; overbar
        sub ah, al              ; AH = end - start
        cmp ah, 2
        ja .block               ; start + 2 below end: a block
        cmp bl, 8
        je .under               ; an 8-line cell: the underline ends on its last line
        dec dl                  ; others on the line above it
.under: mov cl, dl
        mov ch, dl
        sub ch, ah              ; the same thickness as given
        ret
.wrap:  mov ch, ah              ; start above end: CL to the last line (B01-10)
        mov cl, dl
        ret
.block: mov cl, dl              ; a block ends on the last line
        cmp al, 2
        jbe .done               ; full block: its start stays
        mov ch, bl              ; half block: from the middle
        shr ch, 1
.done:  ret

; ---------------------------------------------------------------------------
; AH=02h (B02-1 to B02-4; Ferraro 11.3.2): the cursor of page BH (0-7) = DX (row DH, column DL);
; the hardware cursor follows when BH is the active page in a text mode.
; ---------------------------------------------------------------------------
i10_set_cursor:
        call caller_page
        mov dx, [bp+CALLER_DX]
        call set_cursor
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=03h (B03-1, B03-2; Ferraro 11.3.3): DX = the cursor of page BH, CX = the cursor shape, both
; from the BIOS data area.
; ---------------------------------------------------------------------------
i10_get_cursor:
        call caller_page
        call cursor_of_page
        mov [bp+CALLER_DX], dx
        mov ax, [BDA_CURSOR_SHAPE]
        mov [bp+CALLER_CX], ax
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=04h (B04-1; Ferraro 11.4.1): a VGA has no light pen input: AH = 00h (not triggered), every
; other register as given.
; ---------------------------------------------------------------------------
i10_light_pen:
        mov byte [bp+CALLER_AH], 0
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=05h (B05-1 to B05-5; Ferraro 11.5.1): the active page AL. 0040:0062h = AL, 0040:004Eh = AL x
; 0040:004Ch, the CRTC start address CR0Ch/CR0Dh = that offset in the planar modes, whose CRTC
; is in byte mode (CR17 bit 6 = 1), or that offset / 2 in the others (word mode), and
; the hardware cursor at that page's cursor (set_cursor moves it in a text mode only). Video
; memory is not changed (B05-4). In a graphics mode the page is masked to the pages the mode has
; (B05-5; gfx_page_mask), so a mode with one page stays on page 0 (project choice where B05-6
; leaves a page the mode does not have undefined).
; ---------------------------------------------------------------------------
i10_set_page:
        call current_mode_row
        jc int10_return         ; a mode this ROM does not set
        movzx bx, byte [bp+CALLER_AL]
        and bx, 7
        mov dl, [cs:di+TM_FLAGS]        ; DL = the memory model
        test dl, TM_BANKED
        jnz int10_return        ; a VESA packed or direct colour mode: one page, and the display
                                ; start is 4F07h's (project choice, vga/gfx/vesa.inc)
        test dl, TM_GRAPHICS
        jz .set
        call gfx_page_mask
        and bx, ax
.set:   mov [BDA_ACTIVE_PAGE], bl
        call page_start
        mov [BDA_PAGE_START], ax
        mov cx, ax
        test dl, TM_PLANAR
        jnz .bytes              ; the planar modes count in bytes ...
        shr cx, 1               ; ... the others in words
.bytes: mov al, 0x0C            ; CR0Ch = start address high, CR0Dh = low
        call crtc_write_pair
        call cursor_of_page
        call set_cursor         ; the hardware cursor at the new page's cursor (B05-3)
        jmp int10_return

; ---------------------------------------------------------------------------
; set_cursor: the cursor of page BX (0-7) = DX (BDA-6). For the active page in a text mode the
; hardware cursor follows: CR0Eh/CR0Fh = (0040:004Eh + 2 x (row x columns + column)) / 2
; (B02-2). Kept: BX, DX, SI, DI. Clobbers: AX, CX.
; ---------------------------------------------------------------------------
set_cursor:
        push si
        mov si, bx
        add si, si
        mov [BDA_CURSOR_POS+si], dx
        pop si
        cmp bl, [BDA_ACTIVE_PAGE]
        jne .done
        call text_seg
        jc .done
        push dx
        push di
        mov ax, [BDA_PAGE_START]
        call cell_offset        ; DI = the cell's byte offset in the buffer
        mov cx, di
        shr cx, 1               ; the CRTC counts in cells
        mov al, 0x0E            ; CR0Eh = location high, CR0Fh = low
        call crtc_write_pair
        pop di
        pop dx
.done:  ret

; cursor_of_page: DX = the cursor of page BX (0-7), from 0040:0050h. Kept: everything but DX.
cursor_of_page:
        push bx
        add bx, bx
        mov dx, [BDA_CURSOR_POS+bx]
        pop bx
        ret

; crtc_write_pair: CR(AL) = CH, CR(AL+1) = CL, the high and low halves of a CRTC address
; (cursor shape, start address, cursor location), at the CRTC port in 0040:0063h, its index kept
; (CONV-9). Nothing is written if 0040:0063h holds neither 3D4h nor 3B4h (project choice: no
; rule covers a corrupt CRTC port).
; Kept: everything but AX, DX.
crtc_write_pair:
        mov dx, [BDA_CRTC_PORT]
        cmp dx, CRTC_COLOR
        je .write
        cmp dx, CRTC_MONO
        jne .done
.write: push bx
        mov bl, al
        in al, dx
        push ax                 ; the CRTC index as found
        mov al, bl
        mov ah, ch
        out dx, ax
        inc al
        mov ah, cl
        out dx, ax
        pop ax
        out dx, al
        pop bx
.done:  ret
