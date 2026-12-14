; vga/text/tty.inc - INT 10h AH=0Eh (teletype) and AH=13h (write string) in the text modes, and the
; teletype rules both follow: CR, LF, BS and BEL act as on a terminal, the cursor moves on after
; each character and the page scrolls up below the last row (Ferraro 11.9.3, 11.14; RBIL INT
; 10/AH=0Eh, 13h). The teletype is the path DOS and the system BIOS print through, so it is the
; ROM's hot path, together with the scroll at the bottom of the screen (scroll_page_up,
; vga/text/text.inc). In the graphics modes the same calls go on in vga/gfx/gfx.inc.
; Layer: generic
;
; Routines: i10_teletype, i10_write_string; tty_cursor, tty_control, tty_advance, tty_line_feed.

; ---------------------------------------------------------------------------
; AH=0Eh (B0E-1 to B0E-13; Ferraro 11.9.3), text modes: AL at the cursor of the active page
; (B0E-2), the character byte only (B0E-3); CR, LF, BS, BEL as a terminal does (tty_control);
; after the last column the next row; below the last row the page scrolls up one line; then the
; cursor as AH=02h sets it (B0E-12). Graphics modes: gfx_teletype.
; ---------------------------------------------------------------------------
i10_teletype:
        call text_wr
        jc gfx_teletype
        mov es, ax
        call tty_cursor
        mov al, [bp+CALLER_AL]
        call tty_control
        jnc .cursor
        push di
        mov ax, di
        call cell_offset
        mov al, [bp+CALLER_AL]
        mov [es:di], al
        pop di
        call tty_advance
.cursor:
        call set_cursor
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=13h (B13-1 to B13-7; Ferraro 11.14.1), text modes: CX characters of the string at ES:BP from
; row DH, column DL of page BH. AL bit 1 = 0: each written with the attribute BL; bit 1 = 1: each
; followed in the string by its attribute. CR, LF, BS and BEL act as in AH=0Eh and are not
; written (and have no attribute byte after them). Wrap as in AH=0Eh; below the last row page BH
; scrolls up (a project choice: IBM scrolls the active page, B13-8). AL bit 0 = 1: the cursor of
; page BH is left after the last character, else it is unchanged. Graphics modes:
; gfx_write_string.
; ---------------------------------------------------------------------------
STRING_PAGE_START equ -2        ; [bp+STRING_PAGE_START]: the start of page BH

i10_write_string:
        call text_wr
        jc gfx_write_string
        mov es, ax
        mov fs, [bp+CALLER_ES]  ; FS:SI = the string, the caller's ES:BP
        mov si, [bp+CALLER_BP]
        call caller_page
        call page_start
        push ax                 ; [bp+STRING_PAGE_START]
        mov dx, [bp+CALLER_DX]  ; DH, DL = row, column
        mov cx, [bp+CALLER_CX]
        test cx, cx
        jz .end
.next:  mov al, [fs:si]
        inc si
        mov di, [bp+STRING_PAGE_START]
        call tty_control
        jnc .loop
        mov ah, [bp+CALLER_BL]  ; the attribute BL ...
        test byte [bp+CALLER_AL], 0x02
        jz .put
        mov ah, [fs:si]         ; ... or the string's attribute byte
        inc si
.put:   push ax
        mov ax, di
        call cell_offset
        pop ax
        mov [es:di], ax
        mov di, [bp+STRING_PAGE_START]
        call tty_advance
.loop:  dec cx
        jnz .next
.end:   test byte [bp+CALLER_AL], 0x01
        jz .done
        call set_cursor         ; the cursor of page BX = DX
.done:  jmp int10_return        ; which drops [bp+STRING_PAGE_START]

; tty_cursor: where AH=0Eh writes in every mode (text here, gfx_teletype, vesa_teletype): BX = the
; active page (B0E-2), DX = its cursor, DI = its start. In: DS = 0040h. Kept: everything but BX,
; DX, DI.
tty_cursor:
        movzx bx, byte [BDA_ACTIVE_PAGE]
        and bx, 7
        call cursor_of_page
        mov di, [BDA_PAGE_START]
        ret

; ---------------------------------------------------------------------------
; The teletype rules both AH=0Eh and AH=13h follow. In: DX = the cursor (DH row, DL column),
; DI = the start of its page, ES = the text buffer, DS = 0040h.
; tty_control:   AL = CR column 0 (B0E-6), LF one row down (B0E-7), BS one column left but not
;                past column 0 (B0E-8), BEL the speaker (B0E-9). CF = 1 if AL is none of them
;                (then nothing is done). Kept: everything but DX.
; tty_advance:   one column on; after the last column, column 0 of the next row (B0E-5).
; tty_line_feed: one row down; below the last row the cursor stays on it and the page scrolls
;                up one line (B0E-10). Both kept: everything but DX.
; ---------------------------------------------------------------------------
tty_control:
        cmp al, 0x0D
        jbe .control            ; every code above CR is a character: the common case falls
        stc                     ; through (a taken jump costs 3 clocks, i486 PRM)
        ret
.control:
        je .cr
        cmp al, 0x0A
        je .lf
        cmp al, 0x08
        je .bs
        cmp al, 0x07
        je .bel
        stc                     ; 00h-06h, 09h, 0Bh, 0Ch: characters too
        ret
.cr:    xor dl, dl
        jmp .done
.lf:    call tty_line_feed
        jmp .done
.bs:    or dl, dl
        jz .done
        dec dl
        jmp .done
.bel:   pusha
        call beep
        popa
.done:  clc
        ret

tty_advance:
        inc dl
        cmp dl, [BDA_COLUMNS]
        jb .done
        xor dl, dl
        jmp tty_line_feed
.done:  ret

tty_line_feed:
        inc dh
        cmp dh, [BDA_LAST_ROW]
        jbe .done
        mov dh, [BDA_LAST_ROW]
        call scroll_page_up
.done:  ret
