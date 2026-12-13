; gfx/gfx.inc - INT 10h text output in the graphics modes 04h-06h and 0Dh-13h: AH=08h read
; character, 09h/0Ah write character, 0Eh teletype, 13h write string, the characters drawn as
; pixels; AH=06h/07h, the scroll, is in gfx/scroll.inc.
;
; Background: a graphics mode has no text buffer; the BIOS draws each character's pattern from
; the graphics font as pixels and keeps the cursor in the BIOS data area only (B02-5, B01-8;
; Ferraro 7.1.5-7.1.7, 11.7.2). A cell is 8 pixels wide and 0040:0085h scan lines high; where it
; is in video memory is in mode/modes.inc (gfx_cell), and the modes 0Dh-10h have more than one page
; (B05-5), each 0040:004Ch bytes long (gfx_page, B09-10).
;
; This file holds the INT 10h functions, the same for every graphics mode: the cursor, the page,
; the control codes, the font. What depends on the memory model (mode/modes.inc, TM_FLAGS) is in
; a file per model, which the functions here and the scroll (gfx/scroll.inc) call: drawing a
; glyph, reading a cell's pattern, moving and blanking the lines of a scroll.
;   gfx/cga.inc      CGA (04h-06h): packed pixels at B800h, the even and odd lines in two halves
;   gfx/planar.inc   planar (0Dh-12h): four planes behind A000h
;   gfx/col256.inc   256-colour (13h): a byte a pixel at A000h
; AH=0Ch and 0Dh, the pixel calls, are in gfx/pixel.inc and share gfx_begin and gfx_return.
;
; Why it is here: programs print with AH=09h and 0Eh in every graphics mode (a system BIOS setup
; or logo screen in mode 12h; CGA programs and test programs such as VGATEST, whose test 5 scrolls
; and reads back in every mode, in the others).
;
; The functions keep the caller's sequencer and graphics controller state (gfx_begin,
; gfx_return): a program drawing on its own may call them between its own register writes,
; as CONV-9 has it for the index registers (project choice extending CONV-9 to the data
; registers these functions change).
;
; Speed: a character is 8 to 16 scan lines of video memory writes, so the loops keep the scan
; line step in a register and read video memory only where the latches must be loaded (the XOR
; draw, the planar scroll, AH=08h).
;
; Routines: gfx_read_char, gfx_write_char, gfx_teletype, gfx_write_string; gfx_begin,
; gfx_return, gfx_draw.

; ---------------------------------------------------------------------------
; gfx_begin: keep the state these functions change in the GFX_SAVED bytes below BP, which the
; function has reserved (sub sp, GFX_SAVED): the sequencer and graphics controller indexes, SR02
; and the graphics controller registers of gfx_regs; then ES = the video memory of the mode,
; B800h in a CGA mode, else A000h (mode/modes.inc). In: BP = the INT 10h frame, DS = 0040h.
; Kept: everything but AX, ES.
; gfx_return: the end of these functions: the kept state written back, then int10_return.
; ---------------------------------------------------------------------------
gfx_regs:                       ; set/reset, set/reset enable, colour compare, function, read
        db 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x07, 0x08       ; map, mode, colour don't care,
GFX_NGR equ $ - gfx_regs                                        ; bit mask (gfx/pixel.inc uses
                                                                ;   00h, 04h)
GFX_GR equ -3 - GFX_NGR         ; [bp-1] SR index, [bp-2] GR index, [bp-3] SR02, [bp+GFX_GR] on
GFX_SAVED equ 12                ;   the GRs of gfx_regs: 3 + GFX_NGR bytes, rounded up to words
%if GFX_SAVED < 3 + GFX_NGR
%error "GFX_SAVED: too small for gfx_regs"
%endif

gfx_begin:
        push dx
        push si
        mov dx, SEQ_INDEX
        in al, dx
        mov [bp-1], al
        mov dx, GC_INDEX
        in al, dx
        mov [bp-2], al
        mov al, 0x02
        call sr_get
        mov [bp-3], ah
        xor si, si
.next:  mov al, [cs:gfx_regs+si]
        call gr_get
        mov [bp+si+GFX_GR], ah
        inc si
        cmp si, GFX_NGR
        jb .next
        pop si
        pop dx
        call gfx_model
        test al, TM_CGA
        mov ax, 0xA000
        jz .es
        mov ax, 0xB800
.es:    mov es, ax
        ret

gfx_return:
        xor si, si
.next:  mov al, [cs:gfx_regs+si]
        mov ah, [bp+si+GFX_GR]
        call gr_set
        inc si
        cmp si, GFX_NGR
        jb .next
        mov al, 0x02
        mov ah, [bp-3]
        call sr_set
        mov dx, GC_INDEX
        mov al, [bp-2]
        out dx, al
        mov dx, SEQ_INDEX
        mov al, [bp-1]
        out dx, al
        jmp int10_return

; ---------------------------------------------------------------------------
; gfx_draw: character AL in colour BL at the cell at DI (B09-5 to B09-8, B09-12), its glyph from
; the graphics font, one byte per scan line, bit 7 the leftmost pixel: INT 43h, or in the CGA modes
; INT 43h for codes 00h-7Fh and INT 1Fh for 80h-FFh (B09-5, B08-3); drawn by the routine of the
; mode's memory model. In: ES = the video memory (gfx_begin), DS = 0040h. Kept: BX, DX, DI.
; Clobbers: AX, CX, SI, FS.
; ---------------------------------------------------------------------------
gfx_draw:
        mov cl, al              ; CL = the character
        call gfx_model
        mov ch, al              ; CH = the memory model
        movzx ax, cl
        push ds
        push word 0
        pop ds
        lfs si, [VEC_INT43]     ; FS:SI = the graphics font (B09-5)
        test ch, TM_CGA
        jz .glyph
        cmp al, 0x80
        jb .glyph
        lfs si, [VEC_INT1F]     ; CGA, 80h-FFh: the second half (B08-3)
        sub al, 0x80
.glyph: pop ds
        mul byte [BDA_CHAR_HEIGHT]
        add si, ax              ; FS:SI = the glyph of the character
        test ch, TM_256
        jnz draw_256
        test ch, TM_CGA
        jnz draw_cga
        jmp draw_planar

; gfx_cursor: BX = page BH, 0 in a mode with one page (04h-06h, 11h-13h), AX = the start of
; that page and DX = its cursor. So in a one-page mode AH=09h and 0Ah write at the cursor of page
; 0 whatever BH holds (B09-1, B09-10, decision B09-PAGE0), and AH=08h reads there too: project
; choice, so a character reads back with the BX that wrote it. Kept: everything but AX, BX, DX.
gfx_cursor:
        call caller_page
        call gfx_page_mask
        and bx, ax              ; the page, 0 in a mode with one page
        call gfx_page
        jmp cursor_of_page

; ---------------------------------------------------------------------------
; AH=08h in the graphics modes (B08-2 to B08-5): AL = the code of the first glyph of the graphics
; font whose pattern equals the cell at the cursor of page BH, a pixel counting as set when its
; colour is not 0; AL = 00h when none matches. The font: 256 codes at INT 43h, or in the CGA
; modes 00h-7Fh at INT 43h and 80h-FFh at INT 1Fh (B08-3). AH is not defined (B08-6) and comes
; back as given. The routine of the memory model reads the cell's pattern (planar_pattern,
; pattern_256, cga_pattern, vesa_pattern), which is kept on the stack below the saved registers
; (in a VESA mode below the locals of gfx/vesa.inc, DV_PATTERN).
; ---------------------------------------------------------------------------
GFX_PATTERN equ -GFX_SAVED - 32 ; [bp+GFX_PATTERN]: the cell's pattern, up to 32 lines

gfx_read_char:
        call gfx_mode
        jc int10_return
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_read_char          ; a VESA packed or direct colour mode: gfx/vesa.inc
        sub sp, GFX_SAVED + 32
        call gfx_begin
        call gfx_cursor         ; AX = the start of page BH, DX = its cursor
        call gfx_cell
        movzx dx, byte [BDA_CHAR_HEIGHT]        ; DX = the bytes of a glyph
        mov cx, dx
        lea si, [bp+GFX_PATTERN]
        call gfx_model
        test al, TM_256
        jz .cga
        call pattern_256
        jmp .match
.cga:   test al, TM_CGA
        jz .planar
        call cga_pattern
        jmp .match
.planar:
        call planar_pattern
.match: lea si, [bp+GFX_PATTERN]
        call glyph_match
        mov [bp+CALLER_AL], bl
        jmp gfx_return

; glyph_match: BL = the code of the first glyph of the graphics font (B08-3, above) whose DX
; bytes equal the pattern at SS:SI, 00h when none does. In: DS = 0040h.
; Clobbers: AX, BX, CX, DI, ES, FS.
glyph_match:
        call gfx_model
        mov ah, al              ; AH = the memory model
        push ds
        push word 0
        pop fs
        les di, [fs:VEC_INT43]  ; ES:DI = the graphics font
        push ss
        pop ds                  ; DS:SI = the pattern
        xor bx, bx              ; BL = the code
.code:  mov cx, dx
        push si
        push di
        repe cmpsb
        pop di
        pop si
        je .found
        add di, dx              ; the next glyph
        inc bl
        jz .found               ; after FFh: none matched, BL = 00h
        cmp bl, 0x80
        jne .code
        test ah, TM_CGA
        jz .code
        les di, [fs:VEC_INT1F]  ; CGA: 80h-FFh from the second half (B08-3)
        jmp .code
.found: pop ds
        ret

; ---------------------------------------------------------------------------
; AH=09h, 0Ah in the graphics modes (B09-5 to B09-13, B0A-2): the character AL in colour BL, CX
; times from the cursor of page BH on, on page BH (B09-10; page 0 and its cursor in a mode with
; one page, gfx_cursor), the cells following each other to the right (B09-9); the cursor stays.
; In mode 13h BH is the background colour instead (B09-13, draw_256). 0Ah draws exactly as 09h.
; ---------------------------------------------------------------------------
gfx_write_char:
        call gfx_mode
        jc int10_return
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_write_char          ; a VESA packed or direct colour mode: gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        call gfx_cursor         ; AX = the start of page BH, DX = its cursor
        call gfx_cell
        call gfx_cw
        mov dx, ax              ; DX = the bytes a cell is wide
        mov cx, [bp+CALLER_CX]
        test cx, cx
        jz .done
        mov bx, [bp+CALLER_BX]  ; BL = the colour, BH = the background in mode 13h (B09-13)
.next:  push cx
        mov al, [bp+CALLER_AL]
        call gfx_draw
        pop cx
        add di, dx              ; the next cell to the right
        dec cx
        jnz .next
.done:  jmp gfx_return

; ---------------------------------------------------------------------------
; AH=0Eh in the graphics modes (B0E-1, B0E-2, B0E-4 to B0E-10, B0E-12): AL at the cursor of the
; active page, drawn in colour BL as AH=09h with CX = 1 draws it; CR, LF, BS, BEL and the cursor
; as in a text mode (tty_control, tty_advance; below the last row the active page scrolls up,
; scroll_page_up). The VESA packed and direct colour modes: vesa_teletype (gfx/vesa.inc).
; ---------------------------------------------------------------------------
gfx_teletype:
        call gfx_mode
        jc int10_return
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_teletype          ; a VESA packed or direct colour mode: gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        movzx bx, byte [BDA_ACTIVE_PAGE]
        and bx, 7
        call cursor_of_page     ; DX = the cursor
        mov di, [BDA_PAGE_START]        ; DI = the start of the active page (B0E-2)
        mov al, [bp+CALLER_AL]
        call tty_control
        jnc .cursor
        push bx
        push di
        mov ax, di
        call gfx_cell
        mov al, [bp+CALLER_AL]
        mov bl, [bp+CALLER_BL]
        call gfx_draw
        pop di
        pop bx
        call tty_advance
.cursor:
        call set_cursor         ; the BIOS data only: no hardware cursor in graphics
        jmp gfx_return

; ---------------------------------------------------------------------------
; AH=13h in the graphics modes (B13-1 to B13-7, B13-9): as in a text mode (i10_write_string), on
; page BH (B13-5), the characters drawn as AH=09h draws them, in colour BL or in the string's
; attribute byte.
; ---------------------------------------------------------------------------
gfx_write_string:
        call gfx_mode
        jc int10_return
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_write_string          ; a VESA packed or direct colour mode: gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        mov gs, [bp+CALLER_ES]  ; GS:SI = the string, the caller's ES:BP (FS is the font's)
        mov si, [bp+CALLER_BP]
        call caller_page        ; BX = page BH, for its cursor
        call gfx_page
        mov di, ax              ; DI = the start of page BH
        mov dx, [bp+CALLER_DX]  ; DH, DL = row, column
        mov cx, [bp+CALLER_CX]
        test cx, cx
        jz .end
.next:  mov al, [gs:si]
        inc si
        call tty_control
        jnc .loop
        mov ah, [bp+CALLER_BL]  ; the colour BL ...
        test byte [bp+CALLER_AL], 0x02
        jz .put
        mov ah, [gs:si]         ; ... or the string's attribute byte
        inc si
.put:   pusha
        mov bl, ah              ; BL = the colour
        mov cl, al              ; CL = the character
        mov ax, di
        call gfx_cell
        mov al, cl
        call gfx_draw
        popa
        call tty_advance
.loop:  dec cx
        jnz .next
.end:   test byte [bp+CALLER_AL], 0x01
        jz .done
        call set_cursor         ; the cursor of page BX = DX
.done:  jmp gfx_return
