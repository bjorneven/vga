; vga/font/fontload.inc - the fonts in video memory: the ROM font a text mode set loads into plane 2,
; the character set overrides a program may install for a mode set, and the routines that put
; glyphs into plane 2, which AH=11h (vga/font/font.inc) uses as well.
; Layer: generic
;
; Background: in a VGA text mode the character generator reads the glyphs from plane 2 of video
; memory, not from ROM: the BIOS copies them there at every mode set. Each glyph has a 32-byte
; slot (one byte per scan line, up to 32 lines), 256 slots make a block (B1100-2, B1100-3;
; Ferraro 6.4.4 "Fonts in Display Memory", 6.7.2, 11.12.1 "Display Memory Affected"). In the
; 9-dot modes a few glyphs (the ones drawn better nine columns wide) are replaced by wider forms
; from the alternate tables (TAB-10; Ferraro 6.2.8, 6.2.10; which glyphs: src/rom/gilfonts.py).
; The fonts themselves are Gil's FNTCOL16 1.6 (allowlist.md, "Public sources cleared to cross";
; fetched by src/rom/gilfonts.py), at the end of the image (vga/rom.asm).
;
; Routines: font_load, font_overrides (mode set steps); rom_font, font_put, plane2_open,
; font_copy.

; font_load: the ROM font of the entry's character height into block 0 of plane 2 (B00-14):
; 8x16, 8x14 or 8x8; in a 9-dot mode (the entry's SR01 bit 0 = 0, MODE-12) the 9x16 or 9x14
; alternates over their glyphs. The caller writes SR02-04 and GR00-08 of the mode again after.
; In: ES:SI = the entry; DF = 0. Clobbers: AX, BX, CX, DX, DI, FS.
font_load:
        call plane2_open
        push si
        mov bh, [es:si+PT_CHAR_HEIGHT]  ; BH = 16, 14 or 8, the bytes of a glyph
        mov dl, [es:si+PT_SEQ]  ; DL bit 0 = SR01 bit 0: 1 = 8-dot characters
        push dx
        push cs
        pop fs                  ; FS:SI = the font in the ROM; 8x8 at 200 lines: always 8-dot
        call rom_font           ;   (SR01 bit 0 = 1), no alternates
        mov si, ax
        xor bl, bl              ; block 0 ...
        xor dx, dx              ; ... from code 00h ...
        mov cx, 256             ; ... all 256 glyphs
        call font_copy
        pop dx
        test dl, 0x01           ; 8-dot characters: no alternates
        jnz .done
        mov si, alt9x16
        cmp bh, 16
        je .alt
        mov si, alt9x14
.alt:   movzx dx, byte [cs:si]  ; a code byte, 00h ends the table
        or dx, dx
        jz .done
        inc si
        mov cx, 1
        call font_copy          ; the wide glyph over the narrow one; SI to the next code byte
        jmp .alt
.done:  pop si
        ret

; font_overrides: the character set overrides a program may install in the save pointer table,
; after the mode's own font and BIOS data, each only in the modes its list holds (B00-15, B00-16,
; TAB-25). A text mode: the alphanumeric override (TAB-18, TAB-19) is loaded as AX=1110h loads a
; font, its glyphs into its block and the rows, BIOS data and CRTC recalculated for its height
; (font_recalc); a row count other than FFh then gives 0040:0084h = rows - 1. Then the second
; alphanumeric override (TAB-23): its 256 glyphs into its block, which SR03 selects for the
; characters with attribute bit 3 set, block 0 staying for the others (B1103-1), so 512
; characters show. A graphics mode: the graphics override (TAB-20) sets INT 43h, 0040:0085h and
; 0040:0084h = rows - 1.
; Project choices for bios-rules open questions 13-15 (AH=00h), each the reading that adds
; no condition the tables do not state: an override is loaded whatever its height and the scan
; line choice; the graphics override applies in 04h-06h too; a height of 0 loads nothing, as
; AX=1110h with BH = 0 (font_text).
; In: ES:SI = the entry, DS = 0040h; DF = 0. Kept: ES, SI. Clobbers: AX, BX, CX, DX, DI, FS.
font_overrides:
        push es
        push si
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jnz .graphics
        mov bx, SPT_ALPHA
        mov cx, AO_MODES
        call override_get       ; ES:DI = the override (vga/mode/modeset.inc)
        jc .second
        cmp byte [es:di+AO_HEIGHT], 0
        je .second
        mov bh, [es:di+AO_HEIGHT]
        mov bl, [es:di+AO_BLOCK]
        mov cx, [es:di+AO_COUNT]
        mov dx, [es:di+AO_FIRST]
        mov al, [es:di+AO_ROWS]
        push ax
        lfs si, [es:di+AO_FONT]
        call font_put           ; ES:SI = the parameter table entry from here on
        call font_recalc        ; with BH = the height
        pop ax
        cmp al, 0xFF
        je .second
        dec al
        mov [BDA_LAST_ROW], al
.second:
        mov bx, SP2_ALPHA2
        mov cx, A2_MODES
        call override2_get
        jc .done
        cmp byte [es:di+A2_HEIGHT], 0
        je .done
        mov bh, [es:di+A2_HEIGHT]
        mov bl, [es:di+A2_BLOCK]
        and bl, 0x07
        mov cx, 256
        xor dx, dx
        lfs si, [es:di+A2_FONT]
        call font_put
        mov ah, bl              ; SR03 bits 3-2 = the block's bits 1-0, bit 5 = its bit 2
        and ah, 0x03            ;   (font_put leaves SR03 alone)
        shl ah, 2
        test bl, 0x04
        jz .sr03
        or ah, 0x20
.sr03:  mov al, 0x03
        call sr_set
        jmp .done
.graphics:
        mov bx, SPT_GRAPHICS
        mov cx, GO_MODES
        call override_get
        jc .done
        mov ax, [es:di+GO_HEIGHT]
        mov [BDA_CHAR_HEIGHT], ax
        mov al, [es:di+GO_ROWS]
        dec al
        mov [BDA_LAST_ROW], al
        mov ax, [es:di+GO_FONT]
        mov dx, [es:di+GO_FONT+2]
        mov di, VEC_INT43
        call set_vector
.done:  pop si
        pop es
        ret

; rom_font: AX = the ROM font of glyphs BH lines high: font8x16 for 16, font8x14 for 14, else
; font8x8 (the ROM has these three, vga/rom.asm). Kept: everything but AX.
rom_font:
        mov ax, font8x16
        cmp bh, 16
        je .done
        mov ax, font8x14
        cmp bh, 14
        je .done
        mov ax, font8x8
.done:  ret

; font_put: CX glyphs of BH bytes from FS:SI into block BL of plane 2, the first at code DX
; (font_copy), with plane 2 opened for it (plane2_open); then the text mode's own access again
; (B1100-5): SR02, SR04 and GR00-08 from the entry. SR03 is left as it is, so the blocks a
; program chose with AX=1103h stay chosen. What AX=1100h/1110h and the font overrides do.
; In: DS = 0040h; DF = 0. Out: ES:SI = the parameter table entry of the current mode
; (mode_entry). Kept: BX. Clobbers: AX, CX, DX, DI, SI, ES.
font_put:
        push dx
        call plane2_open
        pop dx
        call font_copy
        call mode_entry
        mov al, 0x02
        mov ah, [es:si+PT_SEQ+1]
        call sr_set
        mov al, 0x04
        mov ah, [es:si+PT_SEQ+3]
        call sr_set
        jmp load_gc             ; vga/mode/vgaregs.inc

; plane2_open: plane 2 for the CPU at A000h, byte for byte: SR02 = 04h write plane 2 only, SR04 =
; 07h no odd/even, no chain 4, extended memory (Ferraro 10.3.3 Map Mask, 10.3.5 Memory Mode), and
; the graphics controller of font_load_gr. Clobbers: AX, DX.
plane2_open:
        SET_SR 0x02, 0x04
        SET_SR 0x04, 0x07
        push si
        mov si, font_load_gr
        call gr_table
        pop si
        ret

; The graphics controller for writing plane 2 byte for byte (Ferraro 10.5.4 Enable Set/Reset,
; 10.5.6 Data Rotate, 10.5.7 Read Map Select, 10.5.8 Mode, 10.5.9 Miscellaneous, 10.5.11 Bit
; Mask): GR04 = 02h read
; plane 2, GR05 = 00h write mode 0, GR06 = 04h A0000h with no odd/even, GR01 = 00h no
; set/reset, GR03 = 00h no rotate and replace, GR08 = FFh every bit from the CPU. A program may
; have left any of them changed; a stale bit mask would keep most of each glyph byte from the
; latches.
font_load_gr:
        db 0x04, 0x02
        db 0x05, 0x00
        db 0x06, 0x04
        db 0x01, 0x00
        db 0x03, 0x00
        db 0x08, 0xFF
        db 0xFF

; font_copy: CX glyphs of BH bytes each, from FS:SI on, into block BL (0-7) of plane 2, the first
; at code DX: glyph k into the 32-byte slot of code DX + k (B1100-2). Blocks 0-3 start at 0, 16,
; 32 and 48 KB, blocks 4-7 8 KB above them, where SR03 finds character map n (B1100-3).
; Glyphs whose height is a multiple of 4 (8 and 16, the usual ones) from a source aligned to 4
; (the ROM fonts are, vga/rom.asm) are copied as dwords, a quarter of the moves and of the bus
; transfers into video memory (REP MOVSD, i486 PRM); with SR04 = 07h (plane2_open) a dword goes
; to four consecutive bytes of plane 2 as bytes would. Any other source goes byte by byte: an
; unaligned dword could cross offset FFFFh, which faults in real mode on a 386 or later (i486
; PRM, interrupt 13), where bytes wrap.
; In: plane 2 open (plane2_open); DF = 0. Out: SI after the last glyph.
; Kept: BX, DX. Clobbers: AX, CX, DI.
font_copy:
        push es
        push ds
        push word 0xA000
        pop es
        push fs
        pop ds                  ; DS:SI = the glyphs
        movzx di, bl
        and di, 3
        shl di, 14              ; blocks 0-3 ...
        test bl, 4
        jz .slot
        add di, 0x2000          ; ... and 4-7
.slot:  mov ax, dx
        shl ax, 5
        add di, ax              ; DI = the slot of code DX
        test cx, cx
        jz .done
        test bh, 3
        jnz .glyph
        test si, 3
        jz .dwords
.glyph: push cx                 ; any height: byte by byte
        push di
        movzx cx, bh
        rep movsb
        pop di
        pop cx
        add di, 32
        dec cx
        jnz .glyph
        jmp .done
.dwords:
        movzx ax, bh
        shr ax, 2               ; AX = the dwords of a glyph
.dglyph:
        push cx
        push di
        mov cx, ax
        rep movsd
        pop di
        pop cx
        add di, 32
        dec cx
        jnz .dglyph
.done:  pop ds
        pop es
        ret
