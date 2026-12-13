; gfx/vesa.inc - the INT 10h text and pixel calls in the VESA packed and direct colour modes
; (TM_BANKED in mode/modes.inc: 100h, 101h, 103h, 105h and 107h at 8 bits a pixel, 10Dh-117h at
; 15, 16 and 32): AH=06h/07h, 08h, 09h/0Ah, 0Ch/0Dh, 0Eh and 13h, with ModeAttributes D2 = 1
; (issues #74, #77).
;
; Background: VBE 1.2 makes the BIOS output functions optional in a VESA mode, and a BIOS that
; reports D2 = 1 supports all of them (VBE12 6.3, VBE-31; spec C open question 16, Q-2026-11-25-6:
; a BIOS that draws in these modes reports D2 = 1 and supports all of them). DOS prints its console
; output through AH=0Eh (RBIL INT 29h, the fast console output; issue #77 saw it in MS-DOS 7.10), so
; a program that ends or crashes in such a mode leaves its messages on the screen (Settlers II in
; 101h, issue #73). The rules of these calls are written for the standard modes; here they work
; as in the 256-colour mode 13h (gfx/col256.inc, gfx/pixel.inc, gfx/scroll.inc; project choice,
; the owner's, issue #74, as the rules leave these modes open):
;   - one page: BH as a page selects nothing, the cursor is that of page 0 (gfx_cursor), and
;     AH=05h changes nothing in these modes (text/cursor.inc)
;   - a colour is a DAC entry, all 8 bits of it, no XOR (B09-8, B0C-2): at 8 bits a pixel it is
;     the pixel; in a direct colour mode its red, green and blue are packed into a pixel by the
;     mode's masks (direct_colour, gfx/vesadraw.inc), so DOS's 07h is light grey and 0Fh white as
;     in a text mode (project choice, the owner's, issue #77)
;   - a character: its glyph from INT 43h (the font the mode set installs, VBE-45), a 1 bit in
;     colour BL, a 0 bit in the background: BH for AH=09h and 0Ah (B09-13), pixel 0 (black) for
;     AH=0Eh and 13h, as the teletype's scroll fills (BH is a page for them)
;   - AH=08h: the code of the first glyph whose pattern the cell matches, a pixel being set when
;     it is not 0 (B08-5); 00h when none does
;   - AH=0Ch, 0Dh: the pixel at column CX, row DX; nothing is written or read past the installed
;     video memory (AH=0Dh then returns AL as given). AH=0Dh returns the byte at 8 bits a pixel,
;     and in a direct colour mode the first DAC entry whose colour packs to the pixel (its red,
;     green and blue fields; 00h when no entry does)
;   - AH=06h, 07h: the cells of the window move with all their lines, the new lines get colour BH
;     (B06-7); the teletype's scroll gives them pixel 0, as the other graphics modes colour 0
;   - where: a cell's top line is row x 0040:0085h lines x the bytes of a line (the CRTC offset,
;     as 4F06h reads it) + column x the bytes of 8 pixels, a pixel row DX x the bytes of a line +
;     column CX x the bytes of a pixel, from video memory offset 0. The display start (4F07h) is
;     not followed (project choice, as 102h draws from bank 0)
; The CPU reaches video memory through the 64 KB window at A0000h with the bank in CR6A (T32/64
; CR6A), set again where an address crosses into the next 64 KB (gfx/vesadraw.inc); the scroll
; moves the lines with the graphics engine (gfx/vesascroll.inc). The caller's CR6A, CR35, CR51,
; CR40, CR50, the CRTC index and the S3 keys come back as found (CONV-8, CONV-9). The DAC read
; index is left after the last entry read, as AH=10h 15h leaves it (palette/dac.inc), and the
; engine's drawing registers as the scroll left them (project choice: a program that draws with
; the engine does not print through the BIOS in the middle of a command).
;
; Speed: a character is 8 or 16 lines of 8 pixels, written by the CPU as bytes, words or dwords;
; the bank is set only when it changes, which for a cell is at most once a line (port I/O is the
; dear part, src/assembly.md). A line feed on the last row is one BitBLT in the engine and a CPU
; fill of the last row instead of a CPU copy through the banks (BitBLT of 640x464 at 8 bits a pixel
; about 2 ms on the 764 cards, measured in issue #74).
;
; Routines: vesa_begin, vesa_return, vesa_teletype, vesa_write_char, vesa_write_string,
; vesa_read_char, vesa_write_pixel, vesa_read_pixel, vesa_scroll_call.

; The locals of these functions, right below BP. AH=08h alone reserves the 32 bytes of the cell's
; pattern below them (DV_PATTERN, for glyph_match in gfx/gfx.inc), so the other functions,
; the deepest of them a line feed on the last row, take no stack for it.
DV        equ 0
DV_KEYS   equ DV - 4            ; dword: ESI of s3_open (the CRTC index and the keys)
DV_STEP   equ DV - 8            ; dword: the bytes of a line
DV_FG     equ DV - 12           ; dword: the pixel of the colour xor that of the background
DV_BG     equ DV - 16           ; dword: the pixel of the background
DV_FILL   equ DV - 20           ; dword: the scroll's colour, its pixel in every place of a dword
DV_X0     equ DV - 24           ; dword: the scroll window's left edge in bytes
DV_NB     equ DV - 28           ; dword: its width in bytes
DV_SRC    equ DV - 32           ; dword: a BitBLT's source in video memory (gfx/vesascroll.inc)
DV_DST    equ DV - 36           ; dword: its destination
DV_SL     equ DV - 38           ; the scroll: the first line that moves, the source
DV_DL     equ DV - 40           ; its destination
DV_FL     equ DV - 42           ; the first line that comes in
DV_MOVE   equ DV - 44           ; the lines that move
DV_IN     equ DV - 46           ; the lines that come in
DV_W      equ DV - 48           ; the engine's width
DV_CMD    equ DV - 50           ; the BitBLT command
DV_CR6A   equ DV - 51           ; the caller's CR6A, CR35 and CR51
DV_CR35   equ DV - 52
DV_CR51   equ DV - 53
DV_BANK   equ DV - 54           ; the 64 KB bank in CR6A now, FFh before the first
DV_LINES  equ DV - 55           ; the lines of a glyph left
DV_WIDE   equ DV - 56           ; FFh at 8 bits a pixel, 0 at 15 and 16, 1 at 32
DV_SHIFT  equ DV - 57           ; log2 of the bytes of 8 pixels: 3, 4 or 5
DV_CR50   equ DV - 58           ; CR50 for the engine's width
DV_LOCALS equ 58 - DV
DV_PATTERN equ -DV_LOCALS - 32  ; AH=08h: the cell's pattern, up to 32 lines

; ---------------------------------------------------------------------------
; vesa_begin: the start of these functions, after SUB SP, DV_LOCALS: the S3 registers open, the
; caller's CR6A, CR35 and CR51 kept, the old bank fields of CR35 and CR51 0 so that CR6A alone
; banks, also bank 0 (VBE-53); the geometry of the mode in the locals; ES = A000h.
; vesa_return: the end of these functions: the registers back as found, then int10_return.
; In: DS = 0040h, a TM_BANKED mode. Clobbers: EAX, BX, CX, ESI, DI.
; ---------------------------------------------------------------------------
vesa_begin:
        call s3_open
        mov [bp+DV_KEYS], esi
        mov al, 0x6A
        call cr_get
        mov [bp+DV_CR6A], ah
        mov al, 0x35
        call cr_get
        mov [bp+DV_CR35], ah
        mov al, 0x51
        call cr_get
        mov [bp+DV_CR51], ah
        MOD_CR 0x35, 0x0F, 0x00
        MOD_CR 0x51, 0x0C, 0x00
        mov byte [bp+DV_BANK], 0xFF
        call vbe_geometry       ; CL = log2 of the bits of a pixel, CH = 3
        call line_bytes         ; EAX = the bytes of a line
        mov [bp+DV_STEP], eax
        mov [bp+DV_SHIFT], cl   ; 8 pixels are 2^CL bytes
        sub cl, 4
        mov [bp+DV_WIDE], cl
        push word 0xA000
        pop es
        ret

vesa_return:
        mov ah, [bp+DV_CR51]
        mov al, 0x51
        call cr_set
        mov ah, [bp+DV_CR35]
        mov al, 0x35
        call cr_set
        mov ah, [bp+DV_CR6A]
        mov al, 0x6A
        call cr_set
        mov esi, [bp+DV_KEYS]
        call s3_close
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=0Eh (B0E-1, B0E-4 to B0E-10, B0E-12): from gfx_teletype. AL at the cursor of the active page
; in colour BL on pixel 0; CR, LF, BS, BEL and the cursor as in a text mode (tty_control,
; tty_advance; below the last row scroll_page_up, which comes to vesa_scroll).
; ---------------------------------------------------------------------------
vesa_teletype:
        sub sp, DV_LOCALS
        call vesa_begin
        mov al, [bp+CALLER_BL]
        call vesa_colour0
        movzx bx, byte [BDA_ACTIVE_PAGE]
        and bx, 7
        call cursor_of_page     ; DX = the cursor
        mov di, [BDA_PAGE_START]
        mov al, [bp+CALLER_AL]
        call tty_control
        jnc .cursor
        pusha
        call vesa_char
        popa
        call tty_advance
.cursor:
        call set_cursor         ; the BIOS data only, as in every graphics mode
        jmp vesa_return

; ---------------------------------------------------------------------------
; AH=09h, 0Ah (B09-5, B09-8, B09-9, B09-13, B0A-2): from gfx_write_char. The character AL in colour
; BL on background BH, CX times from the cursor of page 0 on, the cells following each other to
; the right and after the last column on the next row (as the cells of a text mode follow each
; other in memory, B09-2; project choice), none below the last row; the cursor stays. 0Ah draws
; exactly as 09h.
; ---------------------------------------------------------------------------
vesa_write_char:
        sub sp, DV_LOCALS
        call vesa_begin
        mov ax, [bp+CALLER_BX]  ; AL = the colour, AH = the background
        call vesa_colours
        call gfx_cursor         ; DX = the cursor of page 0
        mov cx, [bp+CALLER_CX]
        test cx, cx
        jz .done
.next:  push cx
        push dx
        mov al, [bp+CALLER_AL]
        call vesa_char
        pop dx
        pop cx
        inc dl                  ; the next cell to the right ...
        cmp dl, [BDA_COLUMNS]
        jb .more
        xor dl, dl              ; ... or the first of the next row
        inc dh
        cmp dh, [BDA_LAST_ROW]
        ja .done
.more:  dec cx
        jnz .next
.done:  jmp vesa_return

; ---------------------------------------------------------------------------
; AH=13h (B13-1 to B13-7, B13-9): from gfx_write_string. As in a text mode (i10_write_string), the
; characters drawn as AH=0Eh draws them, in colour BL or in the string's attribute byte, on
; pixel 0; the cursor of page BH is left after the last one when AL bit 0 = 1.
; ---------------------------------------------------------------------------
vesa_write_string:
        sub sp, DV_LOCALS
        call vesa_begin
        mov gs, [bp+CALLER_ES]  ; GS:SI = the string, the caller's ES:BP (FS is the font's)
        mov si, [bp+CALLER_BP]
        call caller_page        ; BX = page BH, for its cursor
        xor di, di              ; the start of the page: one page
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
        push ax
        mov al, ah
        call vesa_colour0
        pop ax
        call vesa_char
        popa
        call tty_advance
.loop:  dec cx
        jnz .next
.end:   test byte [bp+CALLER_AL], 0x01
        jz .done
        call set_cursor         ; the cursor of page BX = DX
.done:  jmp vesa_return

; ---------------------------------------------------------------------------
; AH=08h (B08-2, B08-4, B08-5): from gfx_read_char. AL = the code of the first glyph of INT 43h
; whose pattern equals the cell at the cursor of page 0 (vesa_pattern, glyph_match), 00h when
; none does; AH comes back as given (B08-6).
; ---------------------------------------------------------------------------
vesa_read_char:
        sub sp, DV_LOCALS + 32  ; the locals and the pattern
        call vesa_begin
        call gfx_cursor         ; DX = the cursor of page 0
        call vesa_pattern
        movzx dx, byte [BDA_CHAR_HEIGHT]        ; DX = the bytes of a glyph
        lea si, [bp+DV_PATTERN]
        call glyph_match
        mov [bp+CALLER_AL], bl
        jmp vesa_return

; ---------------------------------------------------------------------------
; AH=0Ch (B0C-1, B0C-2): from i10_write_pixel. The pixel at column CX, row DX gets colour AL, all
; 8 bits of it (no XOR); in a direct colour mode the pixel of DAC entry AL (vesa_pixel).
; ---------------------------------------------------------------------------
vesa_write_pixel:
        sub sp, DV_LOCALS
        call vesa_begin
        call vesa_pixel_at      ; EAX = the pixel's address
        jc vesa_return          ; past video memory
        call vesa_at
        mov al, [bp+CALLER_AL]
        call vesa_pixel         ; EBX = the pixel
        cmp byte [bp+DV_WIDE], 0
        jg .d32
        jl .d8
        mov [es:di], bx
        jmp vesa_return
.d8:    mov [es:di], bl
        jmp vesa_return
.d32:   mov [es:di], ebx
        jmp vesa_return

; ---------------------------------------------------------------------------
; AH=0Dh (B0D-1, B0D-2): from i10_read_pixel. AL = the pixel at column CX, row DX: the byte at 8
; bits a pixel; in a direct colour mode the first DAC entry whose pixel (vesa_pixel) equals its
; red, green and blue fields (the ModeInfoBlock's MaskSize and FieldPosition, VBE12 6.3; the
; reserved bits do not count), 00h when none does. AH comes back as given.
; ---------------------------------------------------------------------------
vesa_read_pixel:
        sub sp, DV_LOCALS
        call vesa_begin
        call vesa_pixel_at
        jc vesa_return          ; past video memory: AL as given
        call vesa_at
        cmp byte [bp+DV_WIDE], 0
        jge .direct
        mov al, [es:di]
        jmp .done
.direct:
        movzx edx, word [es:di] ; 15 and 16 bits ...
        je .fields
        mov edx, [es:di]        ; ... or 32
.fields:
        call vbe_geometry       ; SI = the ModeInfoBlock head
        add si, 0x1F            ; RedMaskSize, RedFieldPosition, then green, then blue
        xor eax, eax            ; EAX = the bits of the three fields
        mov ch, 3
.field: mov cl, [cs:si]
        mov ebx, 1
        shl ebx, cl
        dec ebx                 ; MaskSize ones ...
        mov cl, [cs:si+1]
        shl ebx, cl             ; ... at FieldPosition
        or eax, ebx
        add si, 2
        dec ch
        jnz .field
        and edx, eax            ; EDX = the pixel without its reserved bits
        xor al, al              ; from entry 0 on
.entry: call vesa_pixel
        cmp ebx, edx
        je .done
        inc al
        jnz .entry              ; after FFh: none, AL = 00h
.done:  mov [bp+CALLER_AL], al
        jmp vesa_return

; ---------------------------------------------------------------------------
; AH=06h, 07h (B06-5, B06-7): from gfx_scroll, with the window clipped to the screen: CH, CL = top,
; left; DH, DL = bottom, right; BH = the lines to scroll (1 to the window's height). The cells
; of the window move with all their lines (vesa_scroll), the new lines in colour BH.
; ---------------------------------------------------------------------------
vesa_scroll_call:
        sub sp, DV_LOCALS
        pusha
        call vesa_begin
        mov al, [bp+CALLER_BH]
        call vesa_pixel
        call vesa_spread
        mov [bp+DV_FILL], ebx
        popa
        mov bl, [bp+CALLER_AH]  ; BL = 06h up, 07h down
        call vesa_scroll
        jmp vesa_return
