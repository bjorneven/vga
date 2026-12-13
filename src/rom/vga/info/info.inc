; vga/info/info.inc - INT 10h AH=1Ah (display combination code) and AH=1Bh (functionality/state
; information). AH=12h is in vga/info/alt.inc, AH=1Ch in vga/state/state.inc.
; Layer: generic
;
; AX=1A00h is the usual VGA presence test (RBIL INT 10/AX=1A00h; Ferraro 9.5.1 "Testing for
; Adapters"); a system BIOS asks it at POST. AH=1Bh is how a program asks a VGA for its whole
; state at once: one 64-byte block with the mode's BIOS data, colours, pages and scan lines, and a
; pointer to what the BIOS supports (Ferraro 9.4.3, 9.4.4). It is a standard VGA call (B1B-1).
; Every subfunction not here returns as it came (B1A-1).
; Reading: Ferraro 11.15.1 (AH=1Ah), 9.4.6 (the DCC), 11.15.2 and Tables 9.10-9.17 (AH=1Bh).
;
; Routines: i10_dcc, dcc_set, dcc_table_ptr, dcc_get, i10_state, state_word, mode_state,
; save_ptr_state.

; ---------------------------------------------------------------------------
; AH=1Ah (B1A-1; Ferraro 11.15.1): AL = 00h reads, AL = 01h sets the display combination; any
; other AL returns as it came (B1A-1).
;
; AX=1A00h (B1A00-1 to B1A00-3): AL = 1Ah, BL = the active display code, BH = the alternate one:
; the pair 0040:008Ah selects in the DCC table, found through 0040:00A8h -> the secondary save
; pointer table (offset 10h) -> the DCC table (offset 02h). An index past the table's end gives
; FFh, FFh (unknown, B1A00-2's code; project choice: bios-rules open question 19 (AH=11h-1Ch)
; leaves it open).
;
; AX=1A01h (B1A01-1, BDA-18): BL = the active, BH = the alternate display code. 0040:008Ah = the
; number of the table entry that holds the pair, and AL = 1Ah. An entry stores the alternate
; display type, then the active one (TAB-22; primary-extracts/ibm-bios-dcc-table.md), so the
; pair has to match in that order. A pair no
; entry holds also returns AL = 1Ah but records nothing: 0040:008Ah keeps its value (B1A01-1).
; ---------------------------------------------------------------------------
i10_dcc:
        mov al, [bp+CALLER_AL]
        cmp al, 0x01
        je dcc_set
        cmp al, 0x00
        jne int10_return
        call dcc_get
        mov [bp+CALLER_BX], ax
.done:  mov byte [bp+CALLER_AL], 0x1A
        jmp int10_return

dcc_set:
        call dcc_table_ptr      ; ES:SI = the DCC table
        mov ax, [bp+CALLER_BX]  ; AL = active, AH = alternate
        xchg al, ah             ; as the table stores them: alternate, active
        movzx cx, byte [es:si]  ; CX = the entries
        xor bx, bx              ; BL = the entry number
.next:  cmp bx, cx
        jae i10_dcc.done        ; in no entry: nothing recorded (B1A01-1)
        cmp [es:si+4], ax       ; the pair of entry BL
        je .found
        inc bx
        add si, 2
        jmp .next
.found: mov [BDA_DCC_INDEX], bl
        jmp i10_dcc.done

; dcc_table_ptr: ES:SI = the DCC table: 0040:00A8h -> the save pointer table, its offset 10h ->
; the secondary save pointer table, its offset 02h -> the DCC table (B1A00-3). In: DS = 0040h.
dcc_table_ptr:
        les si, [BDA_SAVE_PTR]  ; the save pointer table
        les si, [es:si+SPT_SECONDARY]   ; the secondary save pointer table
        les si, [es:si+SP2_DCC] ; the DCC table
        ret

; dcc_get: AL = the active display code, AH = the alternate one, from the DCC table (FFh, FFh
; past its end: project choice, above). In: DS = 0040h. Clobbers: BX, SI.
dcc_get:
        push es
        call dcc_table_ptr
        mov ax, 0xFFFF
        movzx bx, byte [BDA_DCC_INDEX]
        cmp bl, [es:si]
        jae .done               ; past the end: unknown
        add bx, bx
        mov ax, [es:si+4+bx]    ; AL = alternate, AH = active (TAB-22)
        xchg al, ah
.done:  pop es
        ret

; ---------------------------------------------------------------------------
; AH=1Bh, BX = 0000h (B1B-1 to B1B-14; Ferraro 11.15.2, Table 9.10; RBIL INT 10/AH=1Bh, #00040):
; the state of the current mode into the 64 bytes at ES:DI, and AL = 1Bh. Another BX (an
; implementation type no VGA defines) returns as it came (project choice: B1B-1 defines
; BX = 0000h only, and bios-rules open question 21 (AH=11h-1Ch) leaves the rest open). The
; block, by offset:
;   00h  far pointer to the static functionality table (vga/tables/tables.inc; B1B-2)
;   04h  0040:0049h-0066h as they are: mode, columns, page length and start, the eight cursor
;        positions, cursor type, active page, CRTC port, CGA mode and colour copies (B1B-3)
;   22h  rows (0040:0084h + 1); 23h character height, word (B1B-4, B1B-5)
;   25h  active and 26h alternate display code, as AX=1A00h (B1B-6)
;   27h  colours, word; 29h pages; 2Ah scan line code (B1B-7 to B1B-9)
;   2Bh, 2Ch  the character blocks SR03 selects (B1B-10)
;   2Dh  flags; 31h memory code; 32h save pointer state (B1B-11, B1B-13, B1B-14)
;   2Eh-30h, 33h-3Fh  00h (B1B-13)
; The block is written a byte at a time from ES:DI up, so a buffer that runs past offset FFFFh
; wraps in its segment as byte stores do, with no word access across the end (assembly.md). The
; sequencer and CRTC indexes come back as found (CONV-9).
; ---------------------------------------------------------------------------
i10_state:
        cmp word [bp+CALLER_BX], 0
        jne int10_return
        mov dx, SEQ_INDEX
        in al, dx
        push ax                 ; the sequencer index as found
        call crtc_port
        in al, dx
        push ax                 ; the CRTC index as found
        mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_DI]
        mov ax, static_func_table       ; 00h: the static functionality table
        call state_word
        mov ax, ROMSEG
        call state_word
        mov si, BDA_MODE        ; 04h-21h: the BIOS data of the mode
        mov cx, BDA_CGA_PALETTE + 1 - BDA_MODE
        rep movsb
        mov al, [BDA_LAST_ROW]  ; 22h: rows
        inc ax
        stosb
        mov ax, [BDA_CHAR_HEIGHT]       ; 23h: character height
        call state_word
        call dcc_get            ; 25h, 26h: the display codes
        call state_word
        call mode_state         ; 27h: colours, 29h: pages, 2Ah: scan lines
        mov ax, cx
        call state_word
        mov ax, dx
        call state_word
        mov al, 0x03            ; 2Bh, 2Ch: the character blocks of SR03 (B1B-10; Ferraro 10.3.4):
        call sr_get             ;   attribute bit 3 clear selects SR03 bits 4, 1, 0 ...
        mov al, ah
        and al, 0x03
        mov bl, ah
        shr bl, 2
        and bl, 0x04
        or al, bl
        stosb
        mov cl, al              ;   (kept for 32h bit 0)
        mov al, ah              ;   ... set selects bits 5, 3, 2
        shr al, 2
        and al, 0x03
        shr ah, 3
        and ah, 0x04
        or al, ah
        stosb
        xor al, cl
        mov cl, al              ; CL = 0 when one block shows all 256 characters
        mov al, 0x10            ; 2Dh: bit 5 = AR10 bit 3, attribute bit 7 blinks (B1003-3)
        call attr_get
        call attr_done
        mov al, ah
        and al, 0x08
        shl al, 2
        mov ah, [BDA_VGA_FLAGS] ;   bits 3-0 = 0040:0089h bits 3-0: all modes on all displays,
        and ah, 0x0F            ;   grey summing, mono display, no default palette (B1B-11)
        or al, ah
        test byte [BDA_VIDEO_CTL], VIDEO_CTL_NO_EMUL
        jnz .flags              ;   bit 4 = cursor emulation on (B1B-12: RBIL's and VGADOC's
        or al, 0x10             ;   meaning; IBM's state blocks show 0, VALIDATE ignores it)
.flags: stosb
        xor ax, ax              ; 2Eh-30h: 00h
        stosb
        call state_word
        mov al, [BDA_VIDEO_CTL] ; 31h: the memory code, 0040:0087h bits 6-5 (B1B-13)
        shr al, 5
        and al, 0x03
        stosb
        call save_ptr_state     ; 32h: the save pointer state (B1B-14)
        stosb
        xor al, al              ; 33h-3Fh: 00h, no flat panel (B1B-13)
        mov cx, 0x40 - 0x33
        rep stosb
        pop ax
        call crtc_port
        out dx, al              ; the CRTC index back
        pop ax
        mov dx, SEQ_INDEX
        out dx, al              ; the sequencer index back
        mov byte [bp+CALLER_AL], 0x1B
        jmp int10_return

; state_word: the word AX to ES:DI as two byte stores, DI += 2. Kept: everything but DI.
state_word:
        stosb
        xchg al, ah
        stosb
        xchg al, ah
        ret

; mode_state: the AH=1Bh bytes 27h-2Ah of the current mode (B1B-7 to B1B-9) from its std_modes
; row (TM_STATE, vga/mode/modes.inc): CX = the colours (0 monochrome), DL = the pages, DH = the scan
; line code (00h 200, 01h 350, 02h 400, 03h 480 lines). A text mode has three line counts, so its
; code comes from the CRTC: 350 displayed lines (CR12 with CR07 bits 1, 6; Ferraro 10.4.21, 10.4.8)
; are 01h, 480 (VESA 108h, 10Ch) 03h; 400 lines with double scanning (CR09 bit 7; Ferraro 10.4.10)
; show 200 lines, 00h; others 02h. All 0 in a mode this ROM does not set. In: DS = 0040h. Clobbers:
; AX, BX.
mode_state:
        push di
        xor cx, cx
        xor dx, dx
        call current_mode_row
        jc .done
        mov al, [cs:di+TM_STATE]
        mov cl, al
        and cl, 0x03
        mov dl, 1
        shl dl, cl              ; DL = the pages
        mov dh, al
        shr dh, 2
        and dh, 0x03            ; DH = the scan line code of a graphics mode
        xor cx, cx
        shr al, 4
        jz .lines               ; CX = 0: monochrome
        mov cl, al
        mov ax, 1
        shl ax, cl
        mov cx, ax              ; CX = 2^(bits 7-4) colours
.lines: test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jnz .done
        mov al, 0x07
        call cr_get             ; AH = CR07: bit 1 = line count bit 8, bit 6 = bit 9
        mov bh, ah
        and bh, 0x02
        shr bh, 1
        and ah, 0x40
        shr ah, 5
        or bh, ah
        mov al, 0x12
        call cr_get
        mov bl, ah              ; BX = the last displayed line
        mov dh, 0x01
        cmp bx, 350 - 1
        je .done
        mov dh, 0x03            ; 480 lines: the VESA text modes 108h and 10Ch
        cmp bx, 480 - 1
        je .done
        mov al, 0x09
        call cr_get
        mov dh, 0x02
        test ah, 0x80
        jz .done
        mov dh, 0x00
.done:  pop di
        ret

; save_ptr_state: AL = the AH=1Bh byte 32h (B1B-14; RBIL #00043): a bit for each table a
; program has installed through 0040:00A8h: 1 dynamic save area, 2 alphanumeric font override,
; 3 graphics font override, 4 user palette profile, 5 a DCC table other than the ROM's; bit 0 a
; 512-character set (two character blocks shown). 00h with the ROM's own tables. In: CL = 0 when
; one character block shows all 256 characters, DS = 0040h. Clobbers: AX, SI.
save_ptr_state:
        push es
        xor al, al
        or cl, cl
        jz .dyn
        or al, 0x01
.dyn:   les si, [BDA_SAVE_PTR]
        cmp dword [es:si+SPT_DYN_SAVE], 0
        je .alpha
        or al, 0x02
.alpha: cmp dword [es:si+SPT_ALPHA], 0
        je .gfx
        or al, 0x04
.gfx:   cmp dword [es:si+SPT_GRAPHICS], 0
        je .two
        or al, 0x08
.two:   les si, [es:si+SPT_SECONDARY]
        cmp dword [es:si+SP2_PROFILE], 0
        je .dcc
        or al, 0x10
.dcc:   cmp word [es:si+SP2_DCC], dcc_table
        jne .own
        cmp word [es:si+SP2_DCC+2], ROMSEG
        je .done
.own:   or al, 0x20
.done:  pop es
        ret
