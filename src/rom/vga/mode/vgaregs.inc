; vga/mode/vgaregs.inc - the standard VGA registers of a mode set, written from the mode's entry of
; the video parameter table (PT_* in vga/defs.inc; Ferraro 9.2.2, chapter 10 for the registers):
; MISC and the sequencer with the sequencer held in reset, the CRT controller, the attribute
; controller and the graphics controller. The AH=1Ch hardware block has the entry's layout, so
; vga/state/hwstate.inc restores it with the same routines. The order of the mode set is in
; vga/mode/modeset.inc.
; Layer: generic
;
; Speed: a mode set is mostly port writes, the slowest thing the BIOS does (vga/hw/regs.inc), so a
; register block goes out as one 16-bit OUT per register, index and data together (load_regs).
;
; Routines: load_seq_misc, load_seq, load_gc, load_crtc, load_attr, attr_range.

; load_seq_misc: the sequencer is held in synchronous reset (SR00 = 01h) while MISC changes the
; clock and the CRTC address (MODE-141; Ferraro 10.3.1 "Reset Register"), then SR01 (screen still
; off), SR02-04 from the entry, and the sequencer runs again (SR00 = 03h). In: ES:SI = the entry.
; Clobbers: AX, CX, DX, DI.
load_seq_misc:
        SET_SR 0x00, 0x01
        mov al, [es:si+PT_MISC]
        mov dx, MISC_WRITE
        out dx, al              ; the CRTC is at its new port from here on
        mov ah, [es:si+PT_SEQ]
        or ah, 0x20
        mov al, 0x01
        call sr_set
        call load_seq
        SET_SR 0x00, 0x03
        ret

; load_seq: SR02-SR04 from the entry at ES:SI. load_gc: GR00-GR08 from it. The AH=1Ch hardware
; block has the entry's layout there (vga/state/hwstate.inc), so they load it too. Clobbers: AX, CX, DX,
; DI.
load_seq:
        mov dx, SEQ_INDEX
        mov cx, 0x0502
        lea di, [si+PT_SEQ+1]
        jmp load_regs
load_gc:
        mov dx, GC_INDEX
        mov cx, 0x0900
        lea di, [si+PT_GC]
        jmp load_regs

; load_crtc: CR00-CR18 from the entry. CR11 bit 7 protects CR00-CR07 and is cleared first
; (MODE-139: 0 while CR00-CR07 are written, 1 at the end; Ferraro 10.4.18, "Vertical Retrace End
; Register"); the entry's CR11 sets it again.
; In: ES:SI = the entry. Clobbers: AX, BL, CX, DX, DI.
load_crtc:
        MOD_CR 0x11, 0x80, 0x00
        call crtc_port
        mov cx, 0x1900
        lea di, [si+PT_CRTC]
        call load_regs
        ret

; load_attr: the attribute controller. Its index and data share port 3C0h and a flip-flop says
; which comes next; reading input status 1 sets it to "index" (B00-9; Ferraro 10.6.1; vga/hw/regs.inc).
; The index is written without bit 5 (palette address source), which blanks the screen until
; the mode set ends. With default palette loading off (0040:0089h bit 3) the palette AR00-0Fh
; and the overscan AR11 are left as they are (B00-12, B12.31-2). AR14 = 00h (B00-7).
; In: ES:SI = the entry. Clobbers: AX, BX, CX, DX.
load_attr:
        call crtc_port
        add dx, CRTC_TO_STATUS1
        in al, dx               ; the flip-flop to "index"
        mov dx, ATTR_PORT
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_NO_PAL
        jnz .mode
        mov cx, 0x1000          ; AR00-0Fh: the palette
        call attr_range
.mode:  mov cx, 0x1110          ; AR10: mode control
        call attr_range
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_NO_PAL
        jnz .rest
        mov cx, 0x1211          ; AR11: the overscan colour
        call attr_range
.rest:  mov cx, 0x1412          ; AR12-13: colour plane enable, horizontal pixel panning
        call attr_range
        mov al, 0x14            ; AR14 = 00h: colour select
        out dx, al
        xor al, al
        out dx, al
        ret

; attr_range: AR(CL) to AR(CH - 1) from the entry at ES:SI (or the AH=1Ch hardware block, which
; has its layout): index, then data, at DX = ATTR_PORT with the flip-flop at "index"; the index
; is written with the palette address source 0 (load_attr). Clobbers: AL, BX.
attr_range:
        movzx bx, cl
.next:  mov al, bl
        out dx, al
        mov al, [es:si+PT_ATTR+bx]
        out dx, al
        inc bx
        cmp bl, ch
        jb .next
        ret
