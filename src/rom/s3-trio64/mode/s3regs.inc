; s3-trio64/mode/s3regs.inc - the S3 registers of a mode set: back to the VGA values for a standard mode,
; the enhanced memory mapping and clocks of a VESA mode, and the graphics engine's mode register
; (spec B MODE-104 to MODE-153; T32/64 sections 12 "VGA Compatibility" and 15-17 for the
; registers). The order of the mode set is in vga/mode/modeset.inc.
; Layer: S3 Trio64 family
;
; Routines: chip_mode_prepare (load_engine, load_dclk), chip_mode_ext (hooks of vga/hooks.inc);
; the tables mode_vga_cr, mode_vga_sr, mode_enh_cr, mode_enh_sr. No mode set writes the Trio64V+ streams FIFO register MM81EC: POST does
; (post_streams in s3-trio64/post/s3state.inc; issue #372). CR66 is written by a VGA mode set on the
; Trio64V+ alone, bit 0 (load_engine; MODE-163, VP-REG-1, issue #500): MODE-150 lists CR66 among the
; registers no mode set writes, and MODE-163, the later and narrower rule, takes bit 0 out of it.

; chip_mode_prepare: the mode set's first chip steps, before MISC and the standard registers:
; the engine's mode (load_engine) and a VESA mode's pixel clock (load_dclk). In: DS = 0040h, the
; S3 registers unlocked. Clobbers: AX, BX, CX, DX, DI.
chip_mode_prepare:
        call load_engine        ; 4AE8h first, before MISC (issue #220)
        jmp load_dclk           ; a VESA mode's SR12/SR13 before MISC (MODE-121)

; load_engine: the graphics engine's mode register 4AE8h, written only while CR40 bit 0 opens the
; engine registers (T32/64 11.2.2, 4AE8h; MODE-132, MODE-146). The mode set calls it first, before
; MISC and every other register (MODE-142 prescribes no order among them): under Windows 98 the
; full-screen DOS box switch calls AX=0083h, and on the Trio64V+ (both boards) MISC and CR58 read
; Windows' own values again (MISC 2Fh, its 40 MHz clock: "signal out of range") from this step's
; 4AE8h write or 9AE8h read on; done first, the registers after it are ours (VGALOG port trace,
; issue #220; project choice, the same on every chip).
;   packed and direct colour VESA modes (TM_VESA with TM_256): 4AE8h = 0001h (enhanced, 8 or
;              more bits a pixel, no linear addressing, no MMIO), and CR40 bit 0 stays 1, so a
;              program may use the engine at once (MODE-132; MQ-7, answered: left 1)
;   the other modes: 4AE8h = 0000h, then CR40 bit 0 = 0 again once the engine is idle (MODE-146,
;              MODE-149; MQ-7: a text mode set closes it), as POST leaves it (engine_close). The
;              planar VESA modes run on the VGA's 4-bit path: the graphics engine does not draw
;              in them (T32/64 12.2). On the Trio64V+ (HAS_CR66_ENH) CR66 bit 0 = 0 too, the
;              other CR66 bits kept: the V+ book calls it a duplicate of 4AE8h bit 0 (V+ CR66),
;              but on the Hercules Terminator 64 a CR66 bit 0 = 1 that a display driver left
;              kept acting after a 4AE8h = 0000h, and the VGA mode had wrong colours (MODE-163,
;              VP-REG-1; issue #500). Here, in the engine step before MISC, so a driver's
;              put-back at this step (issue #220) comes before the mode's registers. The packed
;              modes leave CR66 as found (MODE-132 asks nothing of it there; MQ-20, issue #501)
; In: DS = 0040h, the S3 registers unlocked. Clobbers: AX, BL, CX, DX, DI.
load_engine:
        call current_mode_row
        mov cl, [cs:di+TM_FLAGS]
        and cl, TM_VESA | TM_256
        call engine_open
        mov dx, S3_ADV_FUNC
        xor ax, ax
        cmp cl, TM_VESA | TM_256
        jne .vga
        inc ax                  ; 0001h: enhanced mode (MODE-132)
        out dx, ax
        ret
.vga:   out dx, ax              ; 0000h: VGA (MODE-146)
%if HAS_CR66_ENH
        MOD_CR 0x66, 0x01, 0x00 ; CR66 bit 0 = 0 as well (MODE-163, VP-REG-1)
%endif
        jmp engine_close        ; MODE-149 (s3-trio64/hw/engine.inc)

; load_dclk: a VESA mode's pixel clock in SR12 and SR13 before MISC (MODE-121: SR12 and SR13 are
; written, then MISC bits 3-2 = 11b, then the load). With SR15 bit 1 = 1 (POST-25, MODE-121) the
; MISC write itself loads SR12/SR13 into the DCLK PLL (T64-PLL-1, POST-24), so they hold the
; mode's own values by then, not the previous mode's or POST's. Written before MISC, the window in
; which the PLL ran on other values is gone: on the Hercules Terminator 64 the PLL stopped in it
; when the mode set ran single-stepped (VGALOG /T) and POST had left 00h/00h there (issue #320).
; Only the SR12 and SR13 rows of the mode's own list (EXT_SR); chip_mode_ext writes them again with the
; SR15 bit 5 load (MODE-121). The other modes use a fixed VGA clock (MISC bits 3-2 = 00b or 01b)
; and keep SR12/SR13 as they are.
; In: DS = 0040h, the S3 registers unlocked. Clobbers: AX, BX, DI.
load_dclk:
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_VESA
        jz .done
        push si
        call ext_row
        mov si, [cs:di+EXT_SR]
.row:   mov al, [cs:si]
        cmp al, 0xFF
        je .end
        mov bx, [cs:si+1]       ; BL = the bits to clear, BH = the bits to set (reg_table's rows)
        add si, 3
        cmp al, 0x12
        je .set
        cmp al, 0x13
        jne .row
.set:   mov ah, bl              ; the bits to clear ...
        mov bl, bh              ; ... and to set, as sr_mod takes them
        call sr_mod
        jmp .row
.end:   pop si
.done:  ret

; chip_mode_ext: the S3 registers of the mode, after CR00-CR18 (the registers to set: the tables
; below):
;   packed and direct colour VESA modes (TM_VESA with TM_256): the enhanced list (mode_enh_cr,
;              mode_enh_sr), then the mode's own (its ext_modes row's EXT_CR, EXT_SR; with 1 MB
;              CR54 from EXT_FIFO1, the display FIFO M for the 64-byte FIFO, issue #156)
;   the other modes: the VGA list (mode_vga_cr, mode_vga_sr), then, in a planar or text VESA
;              mode, the mode's own (its clock, mapping and overflow bits)
; In: DS = 0040h, the S3 registers unlocked. Kept: ES, SI. Clobbers: AX, BX, CX, DX, DI.
chip_mode_ext:
        push si
        call current_mode_row
        mov cl, [cs:di+TM_FLAGS]
        and cl, TM_VESA | TM_256
        call crtc_port
        mov si, mode_vga_cr
        cmp cl, TM_VESA | TM_256
        jne .cr
        mov si, mode_enh_cr
.cr:    call reg_table
        test cl, TM_VESA
        jz .sr
        call ext_row            ; DI = the mode's row of ext_modes
        mov si, [cs:di+EXT_CR]
        call reg_table
        call chip_vram_blocks        ; the FIFO M of 1 MB: half the FIFO on its 32-bit bus (T32/64 7.4;
        cmp ax, 16              ;   issue #156; vga/vbe/vbe.inc)
        ja .sr
        mov ah, [cs:di+EXT_FIFO1]
        mov al, 0x54
        call cr_set
.sr:    mov dx, SEQ_INDEX
        mov si, mode_vga_sr
        cmp cl, TM_VESA | TM_256
        jne .sr2
        mov si, mode_enh_sr
.sr2:   call reg_table
        test cl, TM_VESA
        jz .done
        mov si, [cs:di+EXT_SR]
        call reg_table
.done:  pop si
        ret

; ext_row: DI = the ext_modes row (s3-trio64/vbe/vesaregs.inc) of the VESA mode whose vesa_modes row
; (vga/vbe/vesamodes.inc) is DI: the table holds the same modes in the same order, so the mode's
; index finds it, and the generic row needs no pointer. Kept: everything but DI.
EXT_CR      equ 0               ; word: the mode's S3 CRTC registers, a reg_table list
EXT_SR      equ 2               ; word: its S3 sequencer registers, a reg_table list
EXT_FIFO1   equ 4               ; byte: CR54 (display FIFO M) with 1 MB; EXT_CR's list has the 2 and
                                ;   4 MB value (issue #156)
EXT_ROW     equ 5
ext_row:
        push ax
        push bx
        mov ax, di
        sub ax, vesa_modes
        mov bl, VM_ROW
        div bl                  ; AL = the mode's index in vesa_modes
        mov bl, EXT_ROW
        mul bl
        add ax, ext_modes
        mov di, ax
        pop bx
        pop ax
        ret

; The S3 registers of a standard VGA mode (MODE-145 to MODE-148), rows of (index, bits to
; clear, bits to set): no colour mode, no clock doubling, the VGA memory mapping with the 256 KB
; wrap, no extended timing, the display FIFO. Register meanings: T32/64 sections 15-17.
;
; Two speed bits for CPU access to video memory (issue #186), both measured with VIDSPEED on the
; VI-940 (1 MB, 55 MHz MCLK) with our ROM, each alone and both together, against ROM 0.8.5 without them:
;   CR31 bit 2, the 16-bit VGA memory path: with it 0, "8-bit memory bus operation", and the data
;     book gives it for the text modes (T32/64 CR31; MODE-146: bits 0 and 2 may be 1; MQ-8: safe
;     in the planar modes). It doubled the 16- and 32-bit writes and the reads of the text modes,
;     04h and 13h (odd/even and chain 4), and changed nothing in the planar modes; set in every
;     standard mode, and in 102h and 104h (s3-trio64/vbe/vesaregs.inc), so all of them share one value. In
;     the packed and direct colour VESA modes too (mode_enh_cr below).
;   SRA bit 7, 2-MCLK CPU writes instead of 3, which "improves performance for systems using an
;     MCLK less than 57 MHz" (T32/64 SRA; V+ SRA; spec A POST-20 and its open question 5: the
;     VRAM test passed with it on the VI-940 at 50.1, 60 and 69.8 MHz). It made 16- and 32-bit
;     writes 31-45 % faster in every mode, also on top of CR31 bit 2 (32-bit writes in text and
;     13h +39-44 %). POST sets it (post_sr, s3-trio64/post/s3state.inc), at every MCLK, as POST-20
;     and POST-36c ask (decision SRA7-ALL, owner, 18 December
;     2026: with the bit 0 at 59.96 MHz the VI-941B showed pixel errors under Windows that the bit
;     cured, issue #463; build.py SRA7_DEFAULT). A mode set never writes SRA (MODE-150, issue #365;
;     from ROM 0.8.9 to 0.9.17 both tables wrote bit 7), so a value a driver left there stays.
;     SR15 bit 7, its pair for linear addressing, stays 0 (POST-25): the ROM has no linear window.
;   Both on: 16- and 32-bit writes faster than with either alone in every standard mode; 8-bit
;   writes the same, at the bus limit.
section modedata
mode_vga_cr:
        db 0x67, 0xFF, 0x00     ; CR67 = 00h: colour mode 0 (MODE-145)
        db 0x33, 0x08, 0x00     ; CR33 bit 3 = 0: VCLK as the VGA modes need (MODE-145)
        db 0x31, 0xFF, 0x04     ; CR31 = 04h: IBM mapping, the 16-bit VGA memory path (MODE-146;
                                ;   above)
        db 0x32, 0xFF, 0x40     ; CR32 = 40h: wrap at 256 KB (MODE-146)
        db 0x35, 0x0F, 0x00     ; CR35 bits 3-0 = 0 (MODE-146)
        db 0x51, 0xFF, 0x00     ; CR51 = 00h (MODE-146)
        db 0x69, 0xFF, 0x00     ; CR69 = 00h (MODE-146)
        db 0x6A, 0xFF, 0x00     ; CR6A = 00h (MODE-146)
        db 0x58, 0x10, 0x00     ; CR58 bit 4 = 0: no linear addressing (MODE-146)
        db 0x50, 0xFF, 0x00     ; CR50 = 00h (MODE-146)
        db 0x43, 0xFF, 0x00     ; CR43 = 00h (MODE-146)
        db 0x5D, 0xFF, 0x00     ; CR5D = 00h (MODE-147)
        db 0x5E, 0xFF, 0x00     ; CR5E = 00h (MODE-147)
        db 0x42, 0xFF, 0x00     ; CR42 = 00h (MODE-147)
        db 0x3C, 0xFF, 0x00     ; CR3C = 00h (MODE-147)
        db 0x34, 0x10, 0x00     ; CR34 bit 4 = 0: the VGA's own fetch start (MODE-147)
        db 0x3A, 0x3F, 0x00     ; CR3A bits 5-2 = 0: 4-bit path, 3 refreshes (MODE-147); bits
                                ;   1-0 = 0, as POST leaves them (they count only with bit 2 = 1,
                                ;   which the enhanced VESA modes set): the same state as from
                                ;   power-on (MODE-144)
        db 0x54, 0xFF, VGA_CR54 ; CR54: the display FIFO M of the profile, F8h (M = 31, MODE-148)
                                ;   or on the Trio64V+ 30h (M = 6 MCLKs, MODE-153), screen off
        db 0x60, 0xFF, 0xFF     ; CR60 = FFh (MODE-148)
        db 0x45, 0xFF, 0x00     ; CR45 = 00h: hardware cursor off, as POST leaves it (MODE-152:
                                ;   a driver's cursor must not outlive our mode set; the whole
                                ;   byte is written, as reading CR45 moves the cursor stack,
                                ;   T32/64 CR45; issue #149)
        db 0x53, 0xFF, 0x00     ; CR53 = 00h: no memory-mapped I/O, as POST leaves it (MODE-152:
                                ;   with bit 4 on, writes to A0000h-A7FFFh go to the
                                ;   graphics engine, T32/64 13.3.1, so the font load to plane 2
                                ;   never reached memory after Windows 98's S3 driver; issue #153)
        db 0xFF
mode_vga_sr:
        db 0x15, 0x71, 0x02     ; SR15 bits 6, 5, 4, 0 = 0, bit 1 = 1 (MODE-145)
        db 0x18, 0x80, 0x00     ; SR18 bit 7 = 0: no clock doubling (MODE-145)
        db 0x0B, 0xF8, 0x00     ; SRB bits 7-3 = 0 (MODE-145)
        db 0xFF                 ; not SRA or SRD (MODE-150): POST's values, a driver's, or the
                                ;   power state 4F10h set stay (VBE-135; issue #365)

; The S3 registers every packed and direct colour VESA mode shares (spec B MODE-104 to MODE-136;
; part C VBE-44): with each mode's own list (s3-trio64/vbe/vesaregs.inc: CR67, CR51, CR50, CR5D, CR5E, CR3B,
; CR3A, CR54, the clock) every register of the VGA table above is set, so the result does not
; depend on the mode before (VBE-47, MODE-144 the other way round).
;
; CR31 bit 2, the 16-bit memory path of the VGA table above, is on here too (MODE-127 allows bit 2
; = 0 or 1, owner decision CR31-2 on Q-2026-12-01-3; T32/64 CR31: with it 0, "8-bit memory
; bus operation"). Without it the packed and direct colour modes stopped at the planar modes'
; write speed, about 20000 bytes/ms whatever the resolution, and 32-bit writes were no faster than
; 16-bit ones. With it, on the DSP-3364P (2 MB, 70 MHz MCLK; VIDSPEED, issue #186): 32-bit writes
; +101 % to +114 % in every such mode (640x400x256 40320 bytes/ms, as 13h's 40655), 16-bit writes
; +33 % to +93 %, 16- and 32-bit reads about +80 %; 8-bit access the same. VALIDATE, VBESHOW
; (every mode's picture) and VGASHOW passed.
mode_enh_cr:
        db 0x33, 0x08, 0x00     ; CR33 bit 3 = 0, as in the VGA modes (CR3A bit 4 = 1 keeps the
                                ;   VCLK undivided, MODE-133)
        db 0x31, 0xFF, 0x0D     ; CR31 = 0Dh: enhanced mapping, the fixed 64 KB window at A0000h,
                                ;   the bank from CR6A (MODE-127), the 16-bit path (above)
        db 0x32, 0xFF, 0x00     ; CR32 = 00h: no wrap at 256 KB (MODE-129)
        db 0x35, 0x0F, 0x00     ; CR35 bits 3-0 = 0: bank 0 (MODE-128, VBE-53)
        db 0x69, 0xFF, 0x00     ; CR69 = 00h: display start 0 (MODE-128)
        db 0x6A, 0xFF, 0x00     ; CR6A = 00h: bank 0 in the window (MODE-128, VBE-44)
        db 0x58, 0x10, 0x00     ; CR58 bit 4 = 0: banked, no linear addressing (MODE-131)
        db 0x43, 0xFF, 0x00     ; CR43 = 00h: no horizontal counter doubling (MODE-110)
        db 0x42, 0xFF, 0x00     ; CR42 = 00h: not interlaced (MODE-105)
        db 0x3C, 0xFF, 0x00     ; CR3C = 00h (MODE-105)
        db 0x34, 0x10, 0x10     ; CR34 bit 4 = 1: the FIFO fetch start of CR3B on (MODE-134)
        db 0x60, 0xFF, 0xFF     ; CR60 = FFh: N (MODE-135)
        db 0x45, 0xFF, 0x00     ; CR45 = 00h: hardware cursor off, as in the VGA table above
                                ;   (MODE-152; issue #149)
        db 0x53, 0xFF, 0x00     ; CR53 = 00h: no memory-mapped I/O, so the bank window at A0000h
                                ;   holds video memory, as in the VGA table above (MODE-152;
                                ;   T32/64 13.3.1; issue #153)
        db 0xFF
mode_enh_sr:
        db 0x18, 0x80, 0x00     ; SR18 bit 7 = 0: no clock doubling (MODE-122; 107h sets it again)
        db 0x0B, 0xFF, 0x00     ; SRB = 00h (MODE-123)
        db 0xFF                 ; not SRA or SRD, as in the VGA table above (MODE-150)
section .text
