; info/alt.inc - INT 10h AH=12h, alternate select: EGA information, the scan lines, palette
; loading, grey summing and cursor emulation of the next mode set, video on and off, the display
; switch and the screen on and off; BL selects the subfunction.
;
; Why it is here: a system BIOS asks it at POST to find out whether the card has a VGA BIOS of
; its own; with no answer it tries to set the card up itself (a mainboard's POST was seen
; turning the screen off and on with BL=36h). Every subfunction not here returns as it came
; (B12-1). BL=20h installs the print-screen routine of info/prtsc.inc; BL=35h keeps its state
; with the routines of AH=1Ch (state/state.inc).
; Reading: Ferraro 11.13 (one section per BL); RBIL INT 10/AH=12h.
;
; Routines: i10_alt_select (the dispatch), alt_done, and one routine per subfunction.

; ---------------------------------------------------------------------------
; AH=12h: the subfunction is in BL.
; ---------------------------------------------------------------------------
i10_alt_select:
        mov al, [bp+CALLER_BL]
        cmp al, 0x10
        je alt_ega_info
        cmp al, 0x20
        je alt_print_screen
        cmp al, 0x36
        je alt_screen
        sub al, 0x30
        cmp al, 0x35 - 0x30
        ja int10_return
        movzx bx, al
        add bx, bx
        mov ah, [bp+CALLER_AL]  ; AH = the caller's AL, the choice
        jmp [cs:.table+bx]
.table: dw alt_scan_lines       ; 30h
        dw alt_palette_loading  ; 31h
        dw alt_video_enable     ; 32h
        dw alt_grey_summing     ; 33h
        dw alt_cursor_emulation ; 34h
        dw alt_display_switch   ; 35h
        dw 0                    ; the table's end, for src/emu/codemap.py (int10.inc)

; The BL=30h-36h calls return AL = 12h when they did what was asked (B12-1).
alt_done:
        mov byte [bp+CALLER_AL], 0x12
        jmp int10_return

; BL=10h (B12.10-1 to B12.10-3; Ferraro 11.13.1), EGA information: BH = 00h with the CRTC at
; 3Dxh, 01h at 3Bxh; BL = the memory code, 0040:0087h bits 6-5 (03h, 256 KB, on a VGA);
; CH = 0040:0088h bits 7-4 (feature bits), CL = bits 3-0 (switches). AL and AH are kept.
alt_ega_info:
        xor ah, ah              ; AH = BH: 00h colour
        cmp word [BDA_CRTC_PORT], CRTC_MONO
        jne .colour
        inc ah                  ; 01h mono
.colour:
        mov al, [BDA_VIDEO_CTL]
        shr al, 5
        and al, 0x03            ; AL = BL: the memory code
        mov [bp+CALLER_BX], ax
        mov al, [BDA_SWITCHES]
        mov ah, al
        shr ah, 4               ; CH = the feature bits
        and al, 0x0F            ; CL = the switches
        mov [bp+CALLER_CX], ax
        jmp int10_return

; BL=30h (B12.30-1, B12.30-3; Ferraro 11.13.3): AL = 00h 200, 01h 350, 02h 400 scan lines for
; the next text mode set: 0040:0089h bits 7 and 4 = 10b, 00b, 01b; for 200 and 350 lines the
; switch nibble 0040:0088h bits 3-0 = 8h (CGA emulation) or 9h (EGA). In: AH = the caller's AL.
alt_scan_lines:
        cmp ah, 0x02
        ja int10_return
        mov bl, VGA_FLAGS_400   ; 02h: 400 lines, switches kept
        mov bh, 0
        je .set
        mov bl, 0x00            ; 01h: 350 lines, the EGA switch nibble 9h
        mov bh, 0x09
        cmp ah, 0x01
        je .set
        mov bl, VGA_FLAGS_200   ; 00h: 200 lines, the CGA emulation nibble 8h
        mov bh, 0x08
.set:   and byte [BDA_VGA_FLAGS], ~(VGA_FLAGS_200 | VGA_FLAGS_400) & 0xFF
        or [BDA_VGA_FLAGS], bl
        or bh, bh
        jz alt_done
        and byte [BDA_SWITCHES], 0xF0
        or [BDA_SWITCHES], bh
        jmp alt_done

; BL=31h (B12.31-1; Ferraro 11.13.4): AL = 00h, 01h: default palette loading on, off;
; 0040:0089h bit 3 = AL.
alt_palette_loading:
        cmp ah, 0x01
        ja int10_return
        and byte [BDA_VGA_FLAGS], ~VGA_FLAGS_NO_PAL & 0xFF
        shl ah, 3
        or [BDA_VGA_FLAGS], ah
        jmp alt_done

; BL=32h (B12.32-1, B12.32-2; Ferraro 11.13.5): AL = 00h, 01h: video on, off, at once.
; On: vga_enable, 46E8h = 08h and, if the chip still does not answer, 3C3h = 01h (T32/64 14.6,
; POST-2). Off: 00h to both, 46E8h and 3C3h, since CR65 bit 2 says which one the chip decodes
; and it is not read here; the 3C3h write on a 46E8h board is undone by vga_enable at the next
; "on" (issue #58).
alt_video_enable:
        cmp ah, 0x01
        ja int10_return
        je alt_video_off
        call vga_enable
        jmp alt_done
alt_video_off:                  ; BL=35h comes here too
        xor al, al
        mov dx, S3_SUBSYS_ENABLE
        out dx, al
        mov dx, VGA_ENABLE
        out dx, al
        jmp alt_done

; BL=33h (B12.33-1; Ferraro 11.13.6): AL = 00h, 01h: grey summing on, off for the next mode set;
; 0040:0089h bit 1 = 1, 0 (dac_rgb, palette/modepal.inc).
alt_grey_summing:
        cmp ah, 0x01
        ja int10_return
        or byte [BDA_VGA_FLAGS], VGA_FLAGS_GREY
        or ah, ah
        jz alt_done
        and byte [BDA_VGA_FLAGS], ~VGA_FLAGS_GREY & 0xFF
        jmp alt_done

; BL=34h (B12.34-1; Ferraro 11.13.7): AL = 00h, 01h: cursor emulation on, off;
; 0040:0087h bit 0 = AL (cursor_emulate, text/cursor.inc).
alt_cursor_emulation:
        cmp ah, 0x01
        ja int10_return
        and byte [BDA_VIDEO_CTL], ~VIDEO_CTL_NO_EMUL & 0xFF
        or [BDA_VIDEO_CTL], ah
        jmp alt_done

; BL=35h (B12.35-1 to B12.35-4; Ferraro 11.13.8; RBIL INT 10/AH=12h BL=35h): the display switch,
; for a system with two video systems at the same addresses (a planar video and an adapter), of
; which one at a time may decode them. AL = 00h (initial adapter video off) and 02h (switch the
; active video off): this card's state into the 128 bytes at ES:DX, then its address decoders
; off with the code of BL=32h, 46E8h and 3C3h (B12.35-4); AL = 03h (switch the inactive video on):
; the decoders on through vga_enable, as BL=32h does, and the state back from ES:DX, the BIOS data
; included (B12.35-4 allows it). A board whose setup register is 3C3h (CR65 bit 2 = 1, the
; DSP-3364P) ignores 46E8h, so both ports are needed (T32/64 14.6; issue #143). The state
; is the hardware and BIOS data blocks of AH=1Ch (state/state.inc), 78h bytes (B12.35-2: no more
; than 128). AL = 01h (initial planar video on) and 80h return as they came, as this card has no
; planar video to switch (B12.35-4); any other AL too (B12-1). In: AH = the caller's AL.
alt_display_switch:
        cmp ah, 0x03
        ja int10_return
        cmp ah, 0x01
        je int10_return
        mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_DX]
        mov cl, STATE_HW | STATE_BDA
        cmp ah, 0x03
        je .on
        mov bx, STATE_SAVE
        call state_walk
        jmp alt_video_off
.on:    call vga_enable
        mov bx, STATE_RESTORE
        call state_walk
        jmp alt_done
%if HS_BYTES + BS_BYTES > 128
%error "the display switch state is larger than its 128-byte buffer (B12.35-2)"
%endif

; BL=36h (B12.36-1; Ferraro 11.13.9): AL = 00h screen on, 01h screen off: SR01 bit 5 and nothing
; else (the sequencer index comes back as found, CONV-9).
alt_screen:
        mov bl, [bp+CALLER_AL]
        cmp bl, 0x01
        ja int10_return
        mov dx, SEQ_INDEX
        in al, dx
        push ax                 ; the index as found
        mov al, 0x01
        out dx, al
        inc dx
        in al, dx
        and al, 0xDF            ; screen on ...
        shl bl, 5
        or al, bl               ; ... or off
        out dx, al
        dec dx
        pop ax
        out dx, al
        jmp alt_done
