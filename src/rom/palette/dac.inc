; palette/dac.inc - INT 10h AH=10h, AL=10h-1Bh: the subfunctions that set and read the DAC, the
; 256 colour registers of 6-bit red, green and blue (AL=13h and 1Ah, the colour paging, are in
; palette/attr.inc: they are attribute controller registers). The dispatch by AL and the project
; choices of AH=10h are in palette/attr.inc.
;
; The DAC is reached through a write index (3C8h), a read index (3C7h) and the data port (3C9h),
; red, green, blue of each entry in turn, the index stepping by itself (Ferraro 10.7). Reading:
; Ferraro 11.11; RBIL INT 10/AX=1010h-101Bh. The rules are B10-n and B10xx-n of bios-rules.md.
;
; The block calls (AL=12h, 17h, 1Bh) with CX = 0 change nothing, and a block that runs past entry
; FFh continues at 00h, as the DAC's own index does (B1012-2, B1017-2, B101B-3; decisions DAC-WRAP,
; DAC-WRAP-2). With CX other than 0 they turn the screen off for the whole transfer and then put
; SR01 bit 5 back as the caller had it (B10-13, decision DAC-BLANK; dac_off, dac_on): a screen that
; AH=12h BL=36h turned off stays off. AL=10h and 15h, one entry each, do not
; touch SR01. AL=10h and 12h sum to grey with grey summing on (0040:0089h bit 1, B10-9) and also
; with a monochrome display (bit 2, B10-15, decision DAC-MONO).
;
; Routines: dac_set_one, dac_set_block, dac_get_one, dac_get_block, dac_set_mask, dac_get_mask,
; dac_grey_block, dac_off, dac_on. dac_table, dac_rgb and dac_grey are in palette/modepal.inc.

; AL=10h (B1010-1, B10-9, B10-15; Ferraro 11.11.1): DAC entry BL = red DH, green CH, blue CL; grey
; with grey summing on or a monochrome display (dac_rgb_if).
dac_set_one:
        mov dx, DAC_WRITE_INDEX
        mov al, [bp+CALLER_BL]
        out dx, al
        mov dx, DAC_DATA
        mov al, [bp+CALLER_DH]
        mov ah, [bp+CALLER_CH]
        mov ch, [bp+CALLER_CL]
        mov cl, VGA_FLAGS_GREY | VGA_FLAGS_MONO
        call dac_rgb_if
        jmp int10_return

; AL=12h (B1012-1, B1012-2, B10-9, B10-13, B10-15; Ferraro 11.11.2): CX entries from BL = the red,
; green, blue triples at ES:DX; grey with grey summing on or a monochrome display; the screen off
; for the transfer. The DAC's write index steps by itself after each triple (Ferraro 10.7.1).
; dac_table_if (palette/modepal.inc) sends them, as one REP OUTSB when it can.
dac_set_block:
        mov cx, [bp+CALLER_CX]  ; CX = the count
        test cx, cx
        jz int10_return         ; CX = 0: nothing (B1012-2)
        call dac_off
        push ax
        mov dx, DAC_WRITE_INDEX
        mov al, [bp+CALLER_BL]
        out dx, al
        mov dx, DAC_DATA
        mov fs, [bp+CALLER_ES]
        mov si, [bp+CALLER_DX]
        mov bl, VGA_FLAGS_GREY | VGA_FLAGS_MONO
        call dac_table_if
        jmp dac_block_end

; AL=15h (B1015-1; Ferraro 11.11.4): DH = red, CH = green, CL = blue of DAC entry BL, 6 bits.
dac_get_one:
        mov dx, DAC_READ_INDEX
        mov al, [bp+CALLER_BL]
        out dx, al
        mov dx, DAC_DATA
        in al, dx
        and al, 0x3F
        mov [bp+CALLER_DH], al
        in al, dx
        and al, 0x3F
        mov [bp+CALLER_CH], al
        in al, dx
        and al, 0x3F
        mov [bp+CALLER_CL], al
        jmp int10_return

; AL=17h (B1017-1, B1017-2, B10-13; Ferraro 11.11.5): ES:DX -> 3 x CX bytes = red, green, blue of
; CX entries from BL, the screen off for the transfer. The DAC's read index steps by itself after
; each triple (Ferraro 10.7.2).
dac_get_block:
        mov bx, [bp+CALLER_CX]  ; BX = the count
        or bx, bx
        jz int10_return         ; CX = 0: nothing (B1017-2)
        call dac_off
        push ax
        mov dx, DAC_READ_INDEX
        mov al, [bp+CALLER_BL]
        out dx, al
        mov dx, DAC_DATA
        mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_DX]
.next:  in al, dx
        and al, 0x3F
        stosb
        in al, dx
        and al, 0x3F
        stosb
        in al, dx
        and al, 0x3F
        stosb
        dec bx
        jnz .next
        jmp dac_block_end

; AL=18h (B1018-1): the PEL mask (3C6h) = BL.
dac_set_mask:
        mov dx, DAC_MASK
        mov al, [bp+CALLER_BL]
        out dx, al
        jmp int10_return

; AL=19h (B1019-1): BL = the PEL mask; BH as given.
dac_get_mask:
        mov dx, DAC_MASK
        in al, dx
        mov [bp+CALLER_BL], al
        jmp int10_return

; AL=1Bh (B101Bh-1, B101B-2, B101B-3, B10-11, B10-13; Ferraro 11.11.7): CX entries from BL become grey,
; whether grey summing is on or not: each entry is read, summed (dac_grey) and written back, the
; screen off for the transfer.
dac_grey_block:
        mov si, [bp+CALLER_CX]  ; SI = the count
        or si, si
        jz int10_return         ; CX = 0: nothing (B101B-3)
        call dac_off
        push ax
        mov bl, [bp+CALLER_BL]  ; BL = the entry
.next:  mov dx, DAC_READ_INDEX
        mov al, bl
        out dx, al
        mov dx, DAC_DATA
        in al, dx
        and al, 0x3F
        mov bh, al              ; BH = red
        in al, dx
        and al, 0x3F
        mov ah, al              ; AH = green
        in al, dx
        and al, 0x3F
        mov ch, al              ; CH = blue
        mov al, bh
        call dac_grey
        mov bh, al
        mov dx, DAC_WRITE_INDEX
        mov al, bl
        out dx, al
        mov dx, DAC_DATA
        mov al, bh
        out dx, al
        out dx, al
        out dx, al
        inc bl
        dec si
        jnz .next
dac_block_end:                  ; the end of a block call: SR01 bit 5 as the caller had it
        pop ax
        call dac_on
        jmp int10_return

; dac_off: the screen off for a DAC block transfer (B10-13, decision DAC-BLANK; Ferraro 11.13.9,
; SR01 bit 5 Screen Off): SR01 bit 5 = 1 by read-modify-write, the other SR01 bits and the
; sequencer index as found (CONV-9). Out: AL = SR01 bit 5 as found (20h or 00h), for dac_on.
; dac_on: SR01 bit 5 = AL as dac_off returned it, the rest as dac_off. Kept: everything but AX.
dac_off:
        mov al, 0x20
dac_on: push bx
        push dx
        mov bl, al              ; BL = the new bit 5
        mov dx, SEQ_INDEX
        in al, dx
        mov bh, al              ; BH = the index as found
        mov al, 0x01
        out dx, al
        inc dx
        in al, dx
        mov ah, al              ; AH = SR01 as found
        and al, 0xDF
        or al, bl
        out dx, al
        dec dx
        mov al, bh
        out dx, al              ; the index as found (CONV-9)
        mov al, ah
        and al, 0x20            ; AL = bit 5 as found
        pop dx
        pop bx
        ret
