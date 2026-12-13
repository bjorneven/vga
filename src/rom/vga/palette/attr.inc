; vga/palette/attr.inc - INT 10h AH=10h, the calls that set and read the palette registers and the
; DAC: the dispatch by AL, and the subfunctions of the attribute controller (AL=00h-09h, and the
; colour paging AL=13h, 1Ah). The DAC subfunctions are in vga/palette/dac.inc.
; Layer: generic
;
; Background: a pixel or text attribute becomes a colour in two steps, the attribute
; controller's palette registers AR00-0Fh and then the DAC (vga/palette/modepal.inc says more;
; Ferraro 8.1, 8.3). AH=10h lets a program change both: AL=00h-09h the attribute controller's
; registers, AL=10h-1Bh the DAC. Reading: Ferraro 11.10 (palette registers) and 11.11 (colour
; registers, the DAC), 10.6 (the attribute controller registers) and 10.7 (the DAC ports); RBIL
; INT 10/AX=1000h-101Bh; IBM section 2, "Interrupt 10H - Video" (AH=10h from page 2-20). The
; rules are B10-n and B10xx-n of bios-rules.md.
;
; Routines: i10_palette (AH=10h, the dispatch); pal_write (an attribute register and its copy in
; the dynamic save area); pal_set_reg, pal_set_border, pal_set_all, pal_blink, pal_get_reg,
; pal_get_border, pal_get_all, pal_paging, pal_get_paging. attr_return is in vga/palette/cgapal.inc,
; the attribute controller access (attr_get, attr_set, attr_done) in vga/hw/regs.inc.

; ---------------------------------------------------------------------------
; AH=10h: the subfunction is in AL (B10-1). Only the registers a subfunction names as outputs
; change (B10-2: the caller frame, vga/int10.inc). Default palette loading (0040:0089h bit 3) is for
; mode sets only: every subfunction writes with it off as well (B10-12).
;
; The attribute controller has one port for index and data, and a flip-flop says which a write
; to 3C0h is; reading input status 1 sets it to "index" (B10-4; Ferraro 10.6.1). Bit 5 of the
; index, the palette address source (PAS), gives the palette to the host (0) or to the display
; (1). The palette registers are written with PAS = 0, and every subfunction that selects an
; attribute register sets PAS = 1 again before it returns, or the screen shows no picture
; (B10-3; Ferraro 10.6.1).
;
; The EGA's registers cannot be read, so programs find the last values written in the dynamic
; save area, when the save pointer table has one (B10-5, TAB-17). This ROM's own table has none
; (vga/tables/tables.inc); a program may install a RAM copy with one.
;
; Project choices where the specification leaves a question open (bios-rules open question n
; (AH=10h), given as (n) below), each the reading that changes the least:
;   AL=00h, 07h with BL above 14h: nothing written or returned, as for an unsupported AL (15).
;   AL=00h, 02h, 13h in mode 13h: carried out like in every other mode (13, 21).
;   AL=00h with BL=10h-14h: only the overscan, BL=11h, goes into the save area, at offset 10h,
;     where AX=1001h puts it (14); AR10 and AR12-14 have no place there (TAB-17).
;   AL=03h, 13h with BL other than 00h/01h: nothing (16, 21); AX=1013h BL=00h uses BH bit 0, and
;     the page of BL=01h is masked to the 2 or 4 bits of the paging mode (21).
;   No wait for the vertical retrace in AH=0Bh and AX=1000h-1003h (11; project choice: the
;     attribute registers take writes at any time, Ferraro 10.6.1); the DAC block calls turn the
;     screen off instead (B10-13, vga/palette/dac.inc).
; Settled by rules: AL=10h, 12h, 15h, 17h, 1Bh: BL is the DAC entry and BH is ignored (B10-14,
; decision DAC-BH).
; ---------------------------------------------------------------------------
i10_palette:
        mov al, [bp+CALLER_AL]
        cmp al, 0x1B
        ja int10_return         ; B10-1: an AL outside the list changes nothing
        movzx bx, al
        add bx, bx
        jmp [cs:.table+bx]
.table: dw pal_set_reg          ; 00h
        dw pal_set_border       ; 01h
        dw pal_set_all          ; 02h
        dw pal_blink            ; 03h
        dw int10_return         ; 04h-06h: not in the list (B10-1)
        dw int10_return
        dw int10_return
        dw pal_get_reg          ; 07h
        dw pal_get_border       ; 08h
        dw pal_get_all          ; 09h
        dw int10_return         ; 0Ah-0Fh: not in the list
        dw int10_return
        dw int10_return
        dw int10_return
        dw int10_return
        dw int10_return
        dw dac_set_one          ; 10h
        dw int10_return         ; 11h: not in the list
        dw dac_set_block        ; 12h
        dw pal_paging           ; 13h
        dw int10_return         ; 14h: not in the list
        dw dac_get_one          ; 15h
        dw int10_return         ; 16h: not in the list
        dw dac_get_block        ; 17h
        dw dac_set_mask         ; 18h
        dw dac_get_mask         ; 19h
        dw pal_get_paging       ; 1Ah
        dw dac_grey_block       ; 1Bh
        dw 0                    ; the table's end, for src/emu/codemap.py (vga/int10.inc)

; pal_write: the attribute register AL (00h-14h) = AH through attr_set, and the value into the
; dynamic save area when there is one (B10-5, TAB-17; RBIL #M0045): AR00-0Fh at offsets
; 00h-0Fh, the overscan AR11 at offset 10h. 0040:00A8h points at the save pointer table, whose
; dword at 04h is the area, 0 for none. In: DS = 0040h. Kept: everything.
pal_write:
        call attr_set
        push es
        push bx
        push dx
        push di
        movzx bx, al
        cmp al, 0x10
        jb .area
        cmp al, 0x11
        jne .done               ; AR10, AR12-14: no place in the area (project choice, above)
        dec bx                  ; the overscan at offset 10h
.area:  les di, [BDA_SAVE_PTR]
        les di, [es:di+SPT_DYN_SAVE]    ; ES:DI = the dynamic save area
        mov dx, es
        or dx, di
        jz .done                ; none
        mov [es:di+bx], ah
.done:  pop di
        pop dx
        pop bx
        pop es
        ret

; AL=00h (B1000-1, B1000-2; Ferraro 11.10.1): the attribute register BL = BH.
; AL=01h (B1001-1; Ferraro 11.10.2): the overscan (border) register AR11 = BH.
pal_set_reg:
        mov ax, [bp+CALLER_BX]  ; AL = BL, the register; AH = BH, the value
        cmp al, 0x14
        ja int10_return         ; no attribute register above 14h (project choice, above)
        jmp pal_set_one
pal_set_border:
        mov al, 0x11
        mov ah, [bp+CALLER_BH]
pal_set_one:
        call pal_write
        jmp attr_return

; AL=02h (B1002-1; Ferraro 11.10.3): ES:DX -> 17 bytes, AR00-0Fh, then AR11.
pal_set_all:
        mov es, [bp+CALLER_ES]
        mov si, [bp+CALLER_DX]
        xor al, al
.next:  mov ah, [es:si]
        call pal_write
        inc si
        inc al
        cmp al, 0x10
        jb .next
        mov ah, [es:si]
        mov al, 0x11
        call pal_write
        jmp attr_return

; AL=03h (B1003-1, B1003-2; Ferraro 11.10.4): BL=00h intensity, AR10 bit 3 = 0; BL=01h blink,
; AR10 bit 3 = 1. 0040:0065h bit 5 follows the state. The other AR10 bits are kept.
pal_blink:
        mov bl, [bp+CALLER_BL]
        cmp bl, 0x01
        ja int10_return         ; project choice (above)
        mov al, 0x10
        call attr_get           ; AH = AR10
        and ah, 0xF7
        and byte [BDA_CGA_MODE], 0xDF
        or bl, bl
        jz .set
        or ah, 0x08
        or byte [BDA_CGA_MODE], 0x20
.set:   call attr_set
        jmp attr_return

; AL=07h (B1007-1; Ferraro 11.10.5): BH = the attribute register BL.
; AL=08h (B1008-1; Ferraro 11.10.6): BH = the overscan register AR11.
pal_get_reg:
        mov al, [bp+CALLER_BL]
        cmp al, 0x14
        ja int10_return         ; project choice (above)
        jmp pal_get_one
pal_get_border:
        mov al, 0x11
pal_get_one:
        call attr_get
        mov [bp+CALLER_BH], ah
        jmp attr_return

; AL=09h (B1009-1; Ferraro 11.10.7): ES:DX -> 17 bytes = AR00-0Fh, then AR11.
pal_get_all:
        mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_DX]
        xor al, al
.next:  call attr_get
        mov [es:di], ah
        inc di
        inc al
        cmp al, 0x10
        jb .next
        mov al, 0x11
        call attr_get
        mov [es:di], ah
        jmp attr_return

; AL=13h (B1013-1, B1013-2; Ferraro 11.11.3, 10.6.3): BL=00h the paging mode, AR10 bit 7 = BH
; (0 four pages of 64 entries, 1 sixteen of 16); BL=01h the page BH, in AR14 bits 3-2 with four
; pages, bits 3-0 with sixteen. With four pages AR14 bits 1-0 become 0 (B1013-2, decision
; AR14-4P), so AX=1007h BL=14h and AX=101Ah see 0 there. The other bits of AR10 and AR14 are kept.
pal_paging:
        mov bx, [bp+CALLER_BX]
        cmp bl, 0x01
        ja int10_return         ; project choice (above)
        mov al, 0x10
        call attr_get           ; AH = AR10
        or bl, bl
        jnz .page
        and ah, 0x7F
        test bh, 0x01
        jz .set
        or ah, 0x80
        jmp .set
.page:  mov cl, ah              ; CL = AR10
        mov al, 0x14
        call attr_get           ; AH = AR14
        test cl, 0x80
        jnz .sixteen
        and ah, 0xF0            ; four pages: bits 3-2, bits 1-0 = 0 (B1013-2)
        and bh, 0x03
        shl bh, 2
        or ah, bh
        jmp .set
.sixteen:
        and ah, 0xF0            ; sixteen pages: bits 3-0
        and bh, 0x0F
        or ah, bh
.set:   call attr_set
        jmp attr_return

; AL=1Ah (B101A-1, B101A-2; Ferraro 11.11.6): BL = the paging mode (AR10 bit 7), BH = the page
; (AR14 bits 3-2 with four pages, bits 3-0 with sixteen), from the registers.
pal_get_paging:
        mov al, 0x10
        call attr_get
        mov bl, ah              ; BL = AR10
        mov al, 0x14
        call attr_get
        call attr_done
        mov bh, ah              ; BH = AR14
        and bh, 0x0F
        test bl, 0x80
        mov bl, 0x01            ; sixteen pages
        jnz .store
        shr bh, 2               ; four pages
        xor bl, bl
.store: mov [bp+CALLER_BX], bx
        jmp int10_return
