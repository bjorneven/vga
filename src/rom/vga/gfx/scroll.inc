; vga/gfx/scroll.inc - INT 10h AH=06h/07h in the graphics modes 04h-06h and 0Dh-13h: the cells of
; a window move with all their scan lines and planes, and the new lines get a colour (B06-5 to
; B06-8; Ferraro 11.6). The teletype's scroll in a graphics mode comes here too
; (scroll_page_up, vga/text/text.inc). The CGA modes and 13h are plain memory to the CPU, so their
; lines move and fill as bytes here (bytes_move, bytes_fill); the planar modes go through the
; latches (vga/gfx/planar.inc). The other text calls of the graphics modes are in vga/gfx/gfx.inc.
; Layer: generic
;
; Speed: the plain-memory scroll moves and fills 4 bytes at a time (REP MOVSD, REP STOSD; i486
; PRM).
;
; Routines: gfx_scroll, gfx_scroll_window, bytes_move, bytes_fill.

; ---------------------------------------------------------------------------
; AH=06h/07h in the graphics modes (B06-5 to B06-8), from i10_scroll with the window clipped to
; the screen: CH, CL = top, left; DH, DL = bottom, right; BH = the lines to scroll (1 to the
; window's height). The cells of the active page (B06-5) move with all their scan lines and
; planes; the new lines get colour BH.
; ---------------------------------------------------------------------------
gfx_scroll:
        call gfx_mode
        jc int10_return
        test byte [cs:di+TM_FLAGS], TM_BANKED
        jnz vesa_scroll_call          ; a VESA packed or direct colour mode: vga/gfx/vesa.inc
        sub sp, GFX_SAVED
        call gfx_begin
        mov ah, [bp+CALLER_BH]  ; AH = the colour of the new lines
        mov bl, [bp+CALLER_AH]  ; BL = 06h up, 07h down
        mov di, [BDA_PAGE_START]
        call gfx_scroll_window
        jmp gfx_return

; gfx_scroll_window: scroll_window (vga/text/text.inc) for the graphics modes, in scan lines: a text row
; is 0040:0085h scan lines, a cell gfx_cw bytes of each. In: CH, CL = top, left; DH, DL =
; bottom, right (on the screen, not empty); BH = the text rows to scroll, 1 to the window's
; height; BL = 06h up or 07h down; AH = the colour of the new lines; DI = the start of the page;
; ES = the video memory (gfx_begin); DS = 0040h; DF = 0.
; Planar (0Dh-12h): the lines move with write mode 1, which copies the four latches a read loaded
; into the four planes (Ferraro 10.5), so byte by byte; the new lines are filled as B06-7 says:
; FFh in the planes of the colour, 00h in the others. 256-colour (13h) and CGA (04h-06h): plain
; moves, 4 bytes at a time and the rest by bytes, and every byte of the new lines is the colour
; byte: in 13h the colour (B06-7), in the CGA modes the byte BH as it is (B06-8). A CGA mode
; scrolls each half of B800h on its own, 4 of the 8 lines of a text row being in each (B06-6).
; Clobbers: AX, BX, CX, DX, SI, DI; the registers gfx_begin keeps.
GS_COLOUR equ -1                ; [bp+GS_COLOUR]: the colour of the new lines
GS_MODEL  equ -4                ; [bp+GS_MODEL]: the memory model (TM_FLAGS, gfx_model)
GS_WIDTH  equ -6                ; [bp+GS_WIDTH]: the window's width in bytes
GS_LINE   equ -8                ; [bp+GS_LINE]: the bytes in a scan line
GS_HEIGHT equ -10               ; [bp+GS_HEIGHT]: the scan lines of a text row (in each half)

gfx_scroll_window:
        push bp
        mov bp, sp
        push ax                 ; GS_COLOUR (AH)
        call gfx_model
        push ax                 ; GS_MODEL
        call gfx_cw
        mov si, ax              ; SI = the bytes a cell is wide
        mov al, dl
        sub al, cl
        inc al
        movzx ax, al
        imul ax, si
        push ax                 ; GS_WIDTH
        mov ax, [BDA_COLUMNS]
        imul ax, si
        push ax                 ; GS_LINE
        movzx ax, byte [BDA_CHAR_HEIGHT]
        test byte [bp+GS_MODEL], TM_CGA
        jz .height
        shr ax, 1               ; CGA: half the lines of a row in each half
.height:
        push ax                 ; GS_HEIGHT
        mov ax, di              ; the start of the page
        push dx
        mov dx, cx
        call gfx_cell           ; DI = the window's top left byte
        pop dx
        mov al, dh
        sub al, ch
        inc al
        sub al, bh
        mul byte [bp+GS_HEIGHT]
        mov cx, ax              ; CX = the scan lines that move
        movzx ax, bh
        mul byte [bp+GS_HEIGHT]
        mov dx, ax              ; DX = the scan lines that come in
        test byte [bp+GS_MODEL], TM_CGA
        jz .last
        pusha
        call .lines             ; the even half ...
        popa
        add di, CGA_ODD         ; ... then the odd half
.last:  call .lines
        mov sp, bp
        pop bp
        ret

; .lines: the window's scan lines from DI on: CX move, DX come in; BL = 06h or 07h. The order
; and the step are scroll_lines' (vga/text/text.inc), with a scan line for a line.
.lines: mov ax, [bp+GS_LINE]
        call scroll_lines       ; DI, SI, BX: the first line, its source, the step
        test cx, cx
        jz .blank
        push ds
        push es
        pop ds                  ; DS:SI = the source, in video memory
        mov ax, [bp+GS_WIDTH]
        test byte [bp+GS_MODEL], TM_PLANAR
        jz .plain
        call planar_scroll_move
        jmp .moved
.plain: call bytes_move         ; 256 colours, CGA
.moved: pop ds
.blank: test dx, dx
        jz .done
        mov cx, [bp+GS_WIDTH]
        mov ah, [bp+GS_COLOUR]
        test byte [bp+GS_MODEL], TM_PLANAR
        jz .bytes
        jmp planar_scroll_fill
.bytes: mov al, ah              ; every byte of the new lines = the colour byte (B06-7, B06-8)
        jmp bytes_fill
.done:  ret

; bytes_move: CX scan lines of AX bytes from DS:SI to ES:DI, the step from line to line BX
; (negative going up): 4 bytes at a time, then the rest (src/assembly.md, REP MOVSD). A line
; of the CGA modes or 13h is at most 320 bytes and stays inside its 64 KB, so no dword crosses
; offset FFFFh. Plain memory only: 13h and the CGA modes. Clobbers: CX, SI, DI.
bytes_move:
        test cx, cx
        jz .done
.line:  push cx
        push si
        push di
        mov cx, ax
        shr cx, 2
        rep movsd
        mov cx, ax
        and cx, 3
        rep movsb
        pop di
        pop si
        pop cx
        add si, bx
        add di, bx
        dec cx
        jnz .line
.done:  ret

; bytes_fill: AL into DX scan lines of CX bytes from ES:DI on, step BX: 4 bytes at a time, then
; what is left of the width (in planar write mode 0 a dword goes into every enabled plane as
; bytes do, so planar_scroll_fill uses it too). Kept: everything but EAX.
bytes_fill:
        push cx
        push dx
        push di
        mov ah, al
        push ax
        shl eax, 16
        pop ax                  ; EAX = AL in all four bytes
        test dx, dx
        jz .done
.line:  push di
        push cx
        shr cx, 2
        rep stosd
        pop cx
        push cx
        and cx, 3
        rep stosb               ; on from where the dwords ended
        pop cx
        pop di
        add di, bx
        dec dx
        jnz .line
.done:  pop di
        pop dx
        pop cx
        ret
