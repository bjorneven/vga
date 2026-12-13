; s3-trio64/gfx/vesascroll.inc - the scroll of the VESA packed and direct colour modes: AH=06h/07h and the
; teletype's scroll below the last row (vga/gfx/vesa.inc holds the INT 10h functions and their rules).
; Layer: S3 Trio64 family
;
; Background: the lines of a window move with the graphics engine, which copies within video
; memory by x and y (T32/64 13.3.3.6 BitBLT), so the move needs no bank, which the CPU could not
; do with one window for reading and writing. The engine runs at 1 byte a pixel on lines of one
; of CR50's widths: the widest w that divides the bytes of a scan line, which is then k = bytes / w
; engine lines (640 bytes: one line 640 wide; 2560: two lines 1280 wide; 2048: two 1024 wide). At
; 1 byte a pixel a pixel of any depth moves as its bytes, and that is the engine setup engine_clear
; runs on both 764 cards (s3-trio64/mode/clear.inc; MODE-151); the engine's own 16 and 32 bits a
; pixel are not used (the plan of issue #76). With k = 1 the window's lines are one rectangle and
; move in one BitBLT; otherwise each line moves on its own, in pieces that end where an engine line
; ends. The lines that come in are filled by the CPU through the window (any colour at any depth;
; the engine's colour at 1 byte a pixel is one byte).
; Not scrolled (project choice: the text drawn on, rather than the CPU copying through the banks):
; a line no width divides (4F06h counts 8 bytes), a window past video memory or past the engine's
; 4096 lines, and an engine that never goes idle (reset then, as engine_clear does).
;
; Routines: chip_vesa_scroll, vesa_move, vesa_blt, vesa_fill.

; ---------------------------------------------------------------------------
; chip_vesa_scroll: the window CH, CL (top, left) to DH, DL (bottom, right) by BH text rows (1 to its
; height), up (BL = 06h) or down (07h), as scroll_lines orders it (vga/text/text.inc): up, the lines
; BH rows below move to the top and the bottom ones come in; down the other way round. The lines
; that come in get DV_FILL. In: the locals of vga/gfx/vesa.inc, DS = 0040h, ES = A000h.
; Clobbers: EAX, EBX, ECX, EDX, ESI, EDI.
; ---------------------------------------------------------------------------
chip_vesa_scroll:
        movzx eax, cl
        movzx esi, dl
        sub esi, eax
        inc esi                 ; ESI = the window's columns
        push cx
        mov cl, [bp+DV_SHIFT]
        shl eax, cl
        shl esi, cl
        pop cx
        mov [bp+DV_X0], eax     ; its left edge in bytes
        mov [bp+DV_NB], esi     ; its width in bytes
        mov si, [BDA_CHAR_HEIGHT]       ; SI = the lines of a text row
        movzx ax, bh
        imul ax, si
        mov [bp+DV_IN], ax      ; the lines that come in
        mov al, dh
        sub al, ch
        inc al
        movzx di, al
        imul di, si
        sub di, [bp+DV_IN]
        mov [bp+DV_MOVE], di    ; the lines that move
        movzx ax, ch
        imul ax, si             ; AX = the window's top line
        mov cx, ax
        add cx, [bp+DV_IN]      ; CX = top + the lines that come in
        mov dx, ax
        add dx, di              ; DX = top + the lines that move
        mov word [bp+DV_CMD], 0xC0B1    ; BitBLT (bits 15-13 = 110b), +Y +X, draw, bit 0 (T64-ENG-1)
        cmp bl, 0x07
        je .down
        mov [bp+DV_SL], cx      ; up: from top + in to top, the new lines after them
        mov [bp+DV_DL], ax
        mov [bp+DV_FL], dx
        jmp .bound
.down:  mov [bp+DV_SL], ax      ; down: from top to top + in, the new lines at the top
        mov [bp+DV_DL], cx
        mov [bp+DV_FL], ax
        mov byte [bp+DV_CMD], 0x31      ; -Y: from the bottom line up (bit 7 = 0)
.bound: add dx, [bp+DV_IN]      ; DX = the line after the window
        movzx esi, dx
        imul esi, [bp+DV_STEP]  ; ESI = the end of the window's lines
        call vram_bytes         ; EAX = the installed memory in bytes
        cmp esi, eax
        ja .done                ; past video memory
        cmp word [bp+DV_MOVE], 0
        je .fill                ; the whole window comes in
        call vesa_move
        jc .done
.fill:  movzx eax, word [bp+DV_FL]
        imul eax, [bp+DV_STEP]
        add eax, [bp+DV_X0]     ; EAX = the first new line's left edge
        mov cx, [bp+DV_IN]
.line:  push eax
        push cx
        call vesa_fill
        pop cx
        pop eax
        add eax, [bp+DV_STEP]
        dec cx
        jnz .line
.done:  ret

; ---------------------------------------------------------------------------
; vesa_move: the DV_MOVE lines of the window from line DV_SL to line DV_DL with the engine (the
; header above). CR40 and CR50 come back as found. CF = 1 when nothing moved: no width divides
; the line, the lines reach past the engine's 4096, or the engine did not go idle (then reset,
; engine_abort, and the lines may have moved in part). Clobbers: EAX, EBX, ECX, EDX, ESI, EDI.
; ---------------------------------------------------------------------------
vesa_move:
        mov eax, [bp+DV_STEP]
        mov si, engine_widths
.width: movzx ebx, word [cs:si] ; EBX = w
        test bx, bx
        stc
        jz .ret                 ; no width divides the line
        push eax
        xor edx, edx
        div ebx
        pop eax
        add si, 4
        test edx, edx
        jnz .width
        mov [bp+DV_W], bx
        mov al, [cs:si-2]       ; the width's CR50: bit 0, bits 7-6; bits 5-4 = 00b, 1 byte a pixel
        mov [bp+DV_CR50], al
        mov ax, [bp+DV_SL]      ; the lines' end, from the lower of source and destination
        cmp ax, [bp+DV_DL]
        jae .end
        mov ax, [bp+DV_DL]
.end:   add ax, [bp+DV_MOVE]
        movzx eax, ax
        imul eax, [bp+DV_STEP]
        shl ebx, 12             ; 4096 engine lines of w bytes
        cmp ebx, eax
        jb .ret                 ; CF = 1: past them
        mov al, 0x40
        call cr_get
        push ax                 ; CR40 as found
        mov al, 0x50
        call cr_get
        push ax                 ; CR50 as found
        mov ah, [bp+DV_CR50]
        mov al, 0x50
        call cr_set
        call engine_open
        call engine_idle
        jc .reset
        mov si, engine_fill_regs        ; scissors 0-4095, FRGD_MIX, every plane (s3-trio64/hw/engine.inc)
        call port_words
        OUTW S3_FRGD_MIX, 0x0067        ; the colour source display memory (bits 6-5 = 11b), NEW
        movzx eax, word [bp+DV_SL]
        movzx edx, word [bp+DV_DL]
        mov ecx, [bp+DV_STEP]   ; ECX = from a line to the next one moved
        movzx ebx, word [bp+DV_MOVE]
        test byte [bp+DV_CMD], 0x80
        jnz .first
        lea eax, [eax+ebx-1]    ; -Y: the bottom lines first
        lea edx, [edx+ebx-1]
        neg ecx
.first: imul eax, [bp+DV_STEP]
        imul edx, [bp+DV_STEP]
        add eax, [bp+DV_X0]
        add edx, [bp+DV_X0]
        mov [bp+DV_SRC], eax
        mov [bp+DV_DST], edx
        movzx eax, word [bp+DV_W]
        cmp eax, [bp+DV_STEP]
        jne .lines
        mov cx, bx              ; k = 1: all the lines in one BitBLT
        call vesa_blt
        jmp .moved
.lines: sub ecx, [bp+DV_NB]
        mov esi, ecx            ; ESI = from the end of a line's bytes to the next line's start
.line:  push bx
        mov cx, 1               ; one line, in pieces
        call vesa_blt
        pop bx
        jc .moved
        add [bp+DV_SRC], esi
        add [bp+DV_DST], esi
        dec bx
        jnz .line
        clc                     ; done (the ADDs of a negative step leave CF = 1)
.moved: jnc .back
.reset: call engine_abort
.back:  sbb di, di              ; DI = FFFFh when CF = 1
        pop ax
        mov al, 0x50
        call cr_set             ; CR50 back
        pop ax
        mov al, 0x40
        call cr_set             ; CR40 back
        neg di                  ; CF as before
.ret:   ret

; ---------------------------------------------------------------------------
; vesa_blt: BitBLT of CX lines of DV_NB bytes from video memory address DV_SRC to DV_DST with the
; command DV_CMD, in pieces that end where an engine line of DV_W bytes ends (CUR_X, CUR_Y, DESTX,
; DESTY, MAJ_AXIS_PCNT, BEE8h index 0 MIN_AXIS_PCNT, then the command; T32/64 18). w divides the
; bytes of a line and the source and destination are whole lines apart, so both are at the same
; x. Each piece waits for the engine (engine_idle). DV_SRC and DV_DST end DV_NB bytes further.
; CF = 1 when the engine did not finish. Clobbers: EAX, EBX, EDX, EDI.
; ---------------------------------------------------------------------------
vesa_blt:
        mov edi, [bp+DV_NB]     ; EDI = the bytes left
.piece: movzx ebx, word [bp+DV_W]
        mov eax, [bp+DV_SRC]
        xor edx, edx
        div ebx                 ; EAX = the source's engine line, EDX = its x
        push ax
        mov eax, [bp+DV_DST]
        push edx
        xor edx, edx
        div ebx                 ; EAX = the destination's engine line
        pop edx
        sub ebx, edx            ; EBX = the bytes to the end of the engine line ...
        cmp ebx, edi
        jbe .size
        mov ebx, edi            ; ... or the bytes left: the piece
.size:  push ax
        mov ax, dx
        mov dx, S3_CUR_X
        out dx, ax
        mov dx, S3_DESTX
        out dx, ax
        pop ax
        mov dx, S3_DESTY
        out dx, ax
        pop ax
        mov dx, S3_CUR_Y
        out dx, ax
        lea ax, [bx-1]
        mov dx, S3_MAJ_AXIS
        out dx, ax
        mov ax, cx
        dec ax                  ; bits 15-12 = 0: index 0
        mov dx, S3_MULTIFUNC
        out dx, ax
        mov ax, [bp+DV_CMD]
        mov dx, S3_GP_STAT
        out dx, ax
        push ebx
        push cx
        call engine_idle
        pop cx
        pop ebx
        jc .done
        add [bp+DV_SRC], ebx
        add [bp+DV_DST], ebx
        sub edi, ebx            ; CF = 0: the piece is at most what is left
        jnz .piece
.done:  ret

; ---------------------------------------------------------------------------
; vesa_fill: DV_NB bytes of DV_FILL from the address EAX in video memory, by the CPU through the
; window, a bank at a time (REP STOSD, src/assembly.md). The address and the width are multiples
; of 8 (a cell column is 8 bytes or more, 4F06h counts lines in 8), so no dword crosses a bank.
; Clobbers: EAX, ECX, EDX, DI.
; ---------------------------------------------------------------------------
vesa_fill:
        mov edx, [bp+DV_NB]     ; EDX = the bytes left
.part:  call vesa_at
        movzx ecx, di
        neg ecx
        add ecx, 0x10000        ; ECX = the bytes to the end of the bank ...
        cmp ecx, edx
        jbe .size
        mov ecx, edx            ; ... or the bytes left
.size:  add eax, ecx
        sub edx, ecx
        push eax
        mov eax, [bp+DV_FILL]
        shr ecx, 2
        rep stosd
        pop eax
        test edx, edx
        jnz .part
        ret

; The engine widths of CR50 at 1 byte a pixel (T32/64 CR50: bit 0, bits 7-6 = 110b 1600, 011b
; 1280, 100b 1152, 000b 1024, 010b 800, 001b 640), the widest first: (width, CR50).
section modedata
engine_widths:
        dw 1600, 0x81, 1280, 0xC0, 1152, 0x01, 1024, 0x00, 800, 0x80, 640, 0x40, 0
section .text
