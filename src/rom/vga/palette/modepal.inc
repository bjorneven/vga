; vga/palette/modepal.inc - the palette steps of a mode set: the default colour palettes loaded into the
; DAC, the copy of the palette registers in the dynamic save area, and the user palette profile.
; Layer: generic
;
; Background: a VGA turns a pixel or text attribute into a colour in two steps. The attribute
; controller's 16 palette registers (AR00-0Fh, from the parameter table) map the attribute to a
; 6-bit DAC index, and the DAC (256 entries of 6-bit red, green, blue) gives the colour (Ferraro
; 8.1 "Color Palette", 8.3 "Color Registers"). The EGA had no DAC: its palette registers drove
; the six colour lines rgbRGB directly. A VGA BIOS loads DAC entries 00h-3Fh with the 64 colours
; those six lines give, so the EGA and CGA palette values in AR00-0Fh show as they did on an EGA
; (B00-11; Ferraro 8.2.11, 8.2.12).
;
; Mode 13h uses all 256 DAC entries directly (the attribute controller passes the pixel byte
; through), and its default palette is IBM's published table (B00-10; vga/tables/dac256.inc).
;
; The DAC is loaded through three ports: the write index (3C8h), then red, green, blue of each
; entry in turn at the data port (3C9h), the index stepping by itself (Ferraro 10.7.1, 10.7.3).
; A table goes out with one REP OUTSB where nothing has to be computed per entry (dac_table;
; src/assembly.md "Port I/O": no call per entry for a block).
;
; AH=10h (vga/palette/attr.inc, vga/palette/dac.inc), the program's interface to the same registers, uses
; dac_rgb and dac_grey from here.
;
; Routines: load_palette, dac_start, dac_ega, dac_cga, dac_mono, dac_256, dac_table, dac_rgb
; (one entry, with grey summing), dac_grey; save_area_fill (the dynamic save area), pal_profile
; (the user palette profile).

; load_palette: the DAC, unless default palette loading is off: entries 00h-3Fh get the CGA
; palette in 04h-06h, 0Dh and 0Eh, the EGA palette in the colour text modes and in 10h-12h
; (B00-10, B00-11), the mono palette in 07h and 0Fh (dac_mono); all 256 entries get the 256-colour defaults
; in 13h (B00-10; dac_256 below). The colour text modes at 200 lines get the CGA palette: B00-10
; names none for them, and their entries' AR00-0Fh are the CGA values 00h-07h, 10h-17h of
; Ferraro Table 9.6, as in 0Dh and 0Eh, which B00-10 gives the CGA palette (project choice).
; Clobbers: AX, BX, CX, DX, DI, FS.
load_palette:
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_NO_PAL
        jnz .done
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_MONO
        jnz .mono
        test byte [cs:di+TM_FLAGS], TM_256
        jnz .c256
        test byte [cs:di+TM_FLAGS], TM_CGA_DAC
        jnz .cga
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS | TM_VESA
        jnz .ega                ; a VESA text mode has its own lines: the EGA palette its
                                ;   entry's AR00-0Fh name (project choice: they are EGA
                                ;   values, vesaparm.py)
        mov al, [BDA_VGA_FLAGS] ; a text mode: at 200 lines (bits 7 and 4 = 10b) ...
        and al, VGA_FLAGS_200 | VGA_FLAGS_400
        cmp al, VGA_FLAGS_200
        je .cga                 ; ... the CGA palette
.ega:   jmp dac_ega
.cga:   jmp dac_cga
.c256:  jmp dac_256
.mono:  jmp dac_mono
.done:  ret

; dac_start: PEL mask FFh (every DAC address bit used; B1018-2: the BIOS initialises it to FFh;
; at every palette load of a mode set and not with default palette loading off: project choice
; for bios-rules open question 5 (AH=00h)), write index 0, DX = the data port, ready for red,
; green, blue of entry 0, 1, ... (Ferraro 10.7.1, 10.7.3, 10.7.5). Clobbers: AL, DX.
dac_start:
        mov dx, DAC_MASK
        mov al, 0xFF
        out dx, al
        mov dx, DAC_WRITE_INDEX
        xor al, al
        out dx, al
        mov dx, DAC_DATA
        ret

; dac_ega: DAC entries 00h-3Fh = the EGA palette (B00-11, a formula, so no table): for entry i,
; red = 2Ah if bit 2 + 15h if bit 5, green = 2Ah if bit 1 + 15h if bit 4, blue = 2Ah if bit 0 +
; 15h if bit 3; grey with grey summing on (dac_rgb). In: DS = 0040h. Clobbers: AX, BL, CX, DX.
; EGA_LEVEL low, high: AL = 2Ah if BL has the bit "low", + 15h if it has the bit "high". A TEST
; with a constant mask is 1 clock where BT is 3 (i486 PRM). Kept: everything but AL.
%macro EGA_LEVEL 2
        xor al, al
        test bl, %1
        jz %%high
        mov al, 0x2A
%%high: test bl, %2
        jz %%done
        add al, 0x15
%%done:
%endmacro
dac_ega:
        call dac_start
        xor bl, bl              ; BL = the entry
.entry: EGA_LEVEL 0x01, 0x08    ; bits 0 and 3: blue
        mov ch, al
        EGA_LEVEL 0x02, 0x10    ; bits 1 and 4: green
        mov ah, al
        EGA_LEVEL 0x04, 0x20    ; bits 2 and 5: red
        call dac_rgb
        inc bl
        cmp bl, 0x40
        jb .entry
        ret

; dac_cga: DAC entries 00h-3Fh = the CGA palette (B00-11, a formula): for entry i, n = 15h if
; bit 4, else 0; red = 2Ah if bit 2 + n, green = 2Ah if bit 1 + n, blue = 2Ah if bit 0 + n; but
; green = 15h when bits 4 and 2-0 are 0 and 110b (brown, Ferraro Table 8.14 entry 6). Grey with
; grey summing on (dac_rgb). In: DS = 0040h. Clobbers: AX, BX, CX, DX.
; CGA_LEVEL bit: AL = BH + 2Ah if BL has the bit (BH = n). Kept: everything but AL.
%macro CGA_LEVEL 1
        mov al, bh
        test bl, %1
        jz %%done
        add al, 0x2A
%%done:
%endmacro
dac_cga:
        call dac_start
        xor bl, bl              ; BL = the entry
.entry: xor bh, bh              ; BH = n, the intensity
        test bl, 0x10
        jz .rgb
        mov bh, 0x15
.rgb:   CGA_LEVEL 0x01          ; bit 0: blue
        mov ch, al
        CGA_LEVEL 0x02          ; bit 1: green
        mov ah, bl
        and ah, 0x17
        cmp ah, 0x06            ; brown: green 15h
        jne .green
        mov al, 0x15
.green: mov ah, al
        CGA_LEVEL 0x04          ; bit 2: red
        call dac_rgb
        inc bl
        cmp bl, 0x40
        jb .entry
        ret

; dac_rgb: one DAC entry at the data port DX: red AL, green AH, blue CH (6 bits each). With grey
; summing on (0040:0089h bit 1, B12.33-2, B10-9; Ferraro 11.13.6) all three get the grey value of
; dac_grey. dac_rgb_if: grey when 0040:0089h has any bit of CL set (AX=1010h: bit 1 or bit 2, the
; monochrome display, B10-15). In: DS = 0040h. Clobbers: AX, CH; dac_rgb CL as well.
dac_rgb:
        mov cl, VGA_FLAGS_GREY
dac_rgb_if:
        test [BDA_VGA_FLAGS], cl
        jz .out
        call dac_grey
.out:   out dx, al
        mov al, ah
        out dx, al
        mov al, ch
        out dx, al
        ret

; dac_grey: AL, AH, CH = the grey value of red AL, green AH, blue CH (6 bits each):
; 0.30 red + 0.59 green + 0.11 blue, rounded, (30 R + 59 G + 11 B + 50) / 100 (B101B-2; Ferraro
; 11.11.7 Equation 11.1). The weights sum to 1, so a grey entry keeps its value. Kept: everything
; else.
dac_grey:
        push bx
        push dx
        movzx dx, al
        imul dx, dx, 30
        movzx bx, ah
        imul bx, bx, 59
        add dx, bx
        movzx bx, ch
        imul bx, bx, 11
        add dx, bx
        add dx, 50              ; rounded
        mov ax, dx
        mov bl, 100
        div bl                  ; AL = grey
        mov ah, al
        mov ch, al
        pop dx
        pop bx
        ret

; dac_256: DAC entries 00h-FFh = the 256-colour defaults of mode 13h, dac_col_tab
; (vga/tables/dac256.inc, generated by vgaparm.py --dac256), grey with grey summing on. In: DS = 0040h.
; Clobbers: AX, CX, DX, FS.
dac_256:
        push si
        call dac_start
        push cs
        pop fs
        mov si, dac_col_tab
        mov cx, 256
        call dac_table
        pop si
        ret

; dac_mono: DAC entries 00h-3Fh = the monochrome palette of modes 07h and 0Fh (a formula, so no
; table): for entry i, grey = 2Ah if bit 3 + 15h if bit 4, on red, green and blue alike. In these
; modes the palette registers put out the MDA attribute as two bits, bit 3 video and bit 4
; intensify (Ferraro 6.3.1 Table 6.4, 8.2.2 Table 8.3, 11.10 Table 11.8): AR = 00h black, 08h
; normal, 18h intense, so attribute 07h shows as 2Ah grey, the light grey of attribute 07h in
; the colour text modes, and 0Fh as 3Fh white. Bit 4 alone (attribute 08h) is 15h, the dark grey
; of attribute 08h there. The two levels are those of the EGA palette (B00-11; Ferraro 8.2.11).
; A project choice: B00-10 names no palette for 07h and 0Fh. VGATEST's DAC.MON, loaded here
; before, is a ramp for the 16-colour attribute values 00h-0Fh; its entries 08h and 18h are 0Eh
; and 1Ch, so mode 07h text came out dark (CT770R CT 7 in 86Box, issue #54). The entries are
; grey, so grey summing leaves them as they are. In: DS = 0040h. Clobbers: AL, BL, DX.
dac_mono:
        call dac_start
        xor bl, bl              ; BL = the entry
.entry: EGA_LEVEL 0x08, 0x10    ; bit 3 video, bit 4 intensify
        out dx, al              ; red
        out dx, al              ; green
        out dx, al              ; blue
        inc bl
        cmp bl, 0x40
        jb .entry
        ret

; dac_table: CX DAC entries (1-65535) of red, green, blue at FS:SI to the DAC data port DX,
; which dac_start or a write index has readied: the ROM's tables (FS = CS) and a program's
; (AX=1012h, the user palette profile). With grey summing off and at most 256 entries (the DAC's
; size: a whole palette or part of one) the table goes out as it is, one REP OUTSB of 3 x CX bytes
; (src/assembly.md "Port I/O": a block, not a call per entry); with grey summing on, or a longer
; count, entry by entry through dac_rgb_if (the DAC's index steps on past FFh to 00h, B1012-2).
; dac_table_if: grey when 0040:0089h has any bit of BL set (AX=1012h: bit 1 or bit 2, the
; monochrome display, B10-15); the mode set and the user palette profile take bit 1 alone.
; In: DS = 0040h. Out: SI after the table. Clobbers: AX, BL, CX.
dac_table:
        mov bl, VGA_FLAGS_GREY
dac_table_if:
        test [BDA_VGA_FLAGS], bl
        jnz .entry
        cmp cx, 256
        ja .entry
        mov ax, cx
        add cx, cx
        add cx, ax              ; 3 bytes an entry
        push ds
        push fs
        pop ds                  ; DS:SI = the table
        rep outsb
        pop ds
        ret
.entry: push cx
        mov al, [fs:si]         ; red
        mov ah, [fs:si+1]       ; green
        mov ch, [fs:si+2]       ; blue
        mov cl, bl
        call dac_rgb_if
        add si, 3
        pop cx
        dec cx
        jnz .entry
        ret

; save_area_fill: the mode's AR00-0Fh and overscan AR11 (the entry at ES:SI) into the dynamic
; save area, when there is one and default palette loading is on (B00-12, B10-7, TAB-17; not
; filled with it off: project choice for bios-rules open question 23 (AH=10h)): what load_attr
; just wrote. In: ES:SI = the entry, DS = 0040h. Clobbers: AX, BX, CX, DI.
save_area_fill:
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_NO_PAL
        jnz .done
        push fs
        lfs di, [BDA_SAVE_PTR]
        lfs di, [fs:di+SPT_DYN_SAVE]    ; FS:DI = the dynamic save area
        mov ax, fs
        or ax, di
        jz .none
        xor cx, cx
.copy:  mov bx, cx
        mov al, [es:si+PT_ATTR+bx]
        mov [fs:di+bx], al
        inc cx
        cmp cx, 0x10
        jb .copy
        mov al, [es:si+PT_ATTR+0x11]
        mov [fs:di+0x10], al    ; the overscan at offset 10h
.none:  pop fs
.done:  ret

; pal_profile: the user palette profile of the secondary save pointer table (B00-13, TAB-24),
; when it lists the mode, over the defaults the mode set loaded: the attribute registers it
; names (index 0-15 AR00-0Fh, 16 the overscan AR11), the DAC entries it names (grey with grey
; summing on, dac_rgb), and in a text mode the underline (CR14 bits 4-0): 01h on, at the bottom
; line of the cell (0040:0085h - 1), FFh off (1Fh), 00h as the mode set it (the parameter table
; has it on in the monochrome text mode only). The dynamic save area keeps the defaults (B10-7).
; Project choices for bios-rules open question 16 (AH=00h): with default palette loading
; off the whole profile is left out, as the palette is (B12.31-2); "on" is the cell's last line,
; as in the parameter table's monochrome text entries (CR14 = 0Dh with 14-line cells), "off" the
; colour text entries' 1Fh; the attribute registers stop at index 16 and the DAC entries at FFh;
; a graphics mode takes the palette but has no underline.
; In: DS = 0040h. Kept: ES, SI. Clobbers: AX, BX, CX, DX, DI, FS.
pal_profile:
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_NO_PAL
        jnz .ret
        push es
        push si
        mov bx, SP2_PROFILE
        mov cx, UP_MODES
        call override2_get      ; ES:DI = the profile (vga/mode/modeset.inc)
        jc .done
        mov bl, [es:di+UP_UNDERLINE]
        push di
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        pop di
        jnz .attr
        cmp bl, 0x01
        je .on
        cmp bl, 0xFF
        jne .attr
        mov bl, 0x1F            ; off: below every cell line
        jmp .ul
.on:    mov bl, [BDA_CHAR_HEIGHT]
        dec bl
.ul:    MOD_CR 0x14, 0x1F, bl
.attr:  mov cx, [es:di+UP_AR_COUNT]
        test cx, cx
        jz .dac
        mov bl, [es:di+UP_AR_FIRST]
        lfs si, [es:di+UP_AR_VALUES]
.areg:  cmp bl, 0x10
        ja .adone               ; past the overscan
        mov al, bl
        jb .aset
        mov al, 0x11            ; index 16: the overscan
.aset:  mov ah, [fs:si]
        call attr_set
        inc si
        inc bl
        dec cx
        jnz .areg
.adone: call attr_done
.dac:   mov bx, [es:di+UP_DAC_COUNT]
        or bx, bx
        jz .done
        mov ax, [es:di+UP_DAC_FIRST]
        cmp ax, 0xFF
        ja .done
        add ax, bx
        cmp ax, 0x100
        jbe .count
        mov bx, 0x100           ; the entries up to FFh
        sub bx, [es:di+UP_DAC_FIRST]
.count: mov dx, DAC_WRITE_INDEX
        mov al, [es:di+UP_DAC_FIRST]
        out dx, al
        mov dx, DAC_DATA
        lfs si, [es:di+UP_DAC_VALUES]
        mov cx, bx
        call dac_table
.done:  pop si
        pop es
.ret:   ret

