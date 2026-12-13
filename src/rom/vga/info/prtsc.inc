; vga/info/prtsc.inc - INT 10h AH=12h BL=20h and the INT 05h print-screen routine it installs.
; Layer: generic
;
; INT 05h prints the screen on the first printer. The keyboard handler (INT 09h) calls it for the
; PrtSc key, and programs may call it themselves. The system BIOS has a routine of its own, which
; usually prints 25 rows; AH=12h BL=20h points INT 05h at this one, which prints as many rows as
; the mode has (B12.20-1). It reads each cell through INT 10h AH=08h, so it works in the graphics
; modes as well, and sends the characters to the printer with INT 17h AH=00h. Its status byte at
; 0050:0000h tells programs whether a print is running or ended with an error (B12.20-2).
; Reading: RBIL INT 05 "PRINT SCREEN", INT 10/AH=12h/BL=20h, INT 17/AH=00h (status #00631) and
; MEMORY.LST 0050h:0000h; Ferraro 11.13.2.
;
; Routines: alt_print_screen (AH=12h BL=20h), print_screen (the INT 05h handler), prtsc_char,
; prtsc_newline.

; ---------------------------------------------------------------------------
; AH=12h BL=20h (B12.20-1; RBIL INT 10/AH=12h/BL=20h): INT 05h = print_screen. Returns nothing:
; every register as it came, AL too (RBIL "Return: nothing"; B12-1 is for BL=30h-36h; project
; choice: bios-rules open question 13 (AH=11h-1Ch) leaves AL open).
; ---------------------------------------------------------------------------
alt_print_screen:
        xor ax, ax
        mov es, ax
        cli                     ; both words of the vector together: a PrtSc key in between
        mov word [es:VEC_INT05], print_screen   ; would jump to half a vector (project choice)
        mov [es:VEC_INT05+2], cs
        jmp int10_return        ; IRET puts the caller's interrupt flag back

; ---------------------------------------------------------------------------
; print_screen, the INT 05h handler: prints rows 0 to 0040:0084h of the active page, each with
; the columns AH=0Fh reports, as one printer line ended by CR LF, after a CR LF that starts the
; print at the left margin (B12.20-1). The status byte 0040:0100h (0050:0000h) is 01h while it
; prints, then 00h, or FFh when the printer reported an error (B12.20-2). The cursor of the page
; is put back where it was. Every register and flag is kept.
;
; Project choices (bios-rules open question 18 (AH=11h-1Ch) leaves these open):
; - A call while the status is 01h returns at once: the PrtSc key pressed again during a print
;   does not start a second print inside the first.
; - An INT 05h raised by a failed BOUND instruction (80186 and later) is not a print request: the
;   return address points at the BOUND opcode 62h, and the handler returns without printing
;   (RBIL INT 05: a print handler that does not check this prints on every retry of the BOUND).
; - Cells holding 00h or a code that moves the printer's head or paper or starts a printer
;   command (07h-0Dh: bell, backspace, tab, line feed, vertical tab, form feed, carriage
;   return; 1Bh, escape) are printed as spaces, so each row stays one line of the same width.
; - Interrupts are enabled while printing: INT 17h waits on the printer, and the timer and the
;   keyboard must run meanwhile.
; ---------------------------------------------------------------------------
print_screen:
        sti
        push bp
        mov bp, sp              ; [bp+2] = the caller's IP, [bp+4] its CS
        pusha
        push ds
        push es
        lds si, [bp+2]
        cmp byte [si], 0x62     ; a BOUND that failed: not a print request
        je .out
        push word BDA_SEG
        pop ds
        cmp byte [BDA_PRTSC_STATUS], PRTSC_BUSY
        je .out                 ; a print is running
        mov byte [BDA_PRTSC_STATUS], PRTSC_BUSY
        mov ah, 0x0F
        int 0x10                ; AH = columns, BH = the active page
        mov bl, ah
        mov ah, 0x03
        int 0x10                ; DX = the cursor of page BH (CX = its shape)
        push dx                 ; the cursor, put back at the end
        mov cl, bl              ; CL = columns
        mov ch, [BDA_LAST_ROW]  ; CH = the last row
        call prtsc_newline
        jc .error
        xor dh, dh              ; DH = row
.row:   xor dl, dl              ; DL = column
.cell:  mov ah, 0x02
        int 0x10                ; the cursor of page BH to DH, DL
        mov ah, 0x08
        int 0x10                ; AL = the character there
        or al, al
        jz .space
        cmp al, 0x1B
        je .space
        cmp al, 0x07
        jb .print
        cmp al, 0x0D
        ja .print
.space: mov al, ' '
.print: call prtsc_char
        jc .error
        inc dl
        cmp dl, cl
        jb .cell
        call prtsc_newline
        jc .error
        inc dh
        cmp dh, ch
        jbe .row
        mov bl, PRTSC_IDLE
        jmp .done
.error: mov bl, PRTSC_ERROR
.done:  pop dx
        mov ah, 0x02
        int 0x10                ; the cursor back
        mov [BDA_PRTSC_STATUS], bl
.out:   pop es
        pop ds
        popa
        pop bp
        iret

; prtsc_newline: CR LF to the printer, as prtsc_char. Out: CF = 1 on a printer error.
; Clobbers: AX.
prtsc_newline:
        mov al, 0x0D
        call prtsc_char
        jc .ret
        mov al, 0x0A
        jmp prtsc_char
.ret:   ret

; prtsc_char: AL to the first printer (INT 17h AH=00h, DX = 0). Out: CF = 1 when the status in AH
; has timeout, I/O error or out of paper set (RBIL INT 17/AH=00h, table #00631). Clobbers: AX;
; BX and DX are kept here, as some print spoolers change BX (RBIL INT 17/AH=00h, "BUGS").
prtsc_char:
        push bx
        push dx
        xor dx, dx              ; printer 0
        xor ah, ah              ; AH=00h: write the character in AL
        int 0x17
        pop dx
        pop bx
        test ah, 0x29           ; bits 5, 3, 0 (TEST clears CF)
        jz .ret
        stc
.ret:   ret
