; s3-trio64/hw/engine.inc - the graphics engine steps that the clear (vga/mode/clear.inc), the VESA
; scroll (s3-trio64/gfx/vesascroll.inc) and POST (s3-trio64/post/s3state.inc) share: the bounded wait for an
; idle engine, its reset, the register list writer, and the fill registers (T32/64 section 13 and
; the command registers of section 18; primary extract trio32-64-enhanced-mode-graphics-engine.md).
; Layer: S3 Trio64 family
;
; Background: the engine draws inside the chip (rectangle fill, BitBLT) from commands written to
; its I/O registers. A command is queued in a FIFO and runs while the CPU goes on, so every step
; waits for the engine to be idle before it writes (ENG-3), and the wait has a bound so a stopped
; engine cannot hang the BIOS (POST-33). Idle is 9AE8h bits 10-9 = 10b: bit 9 (HDW BSY) 0 and
; bit 10 (AE) 1, every FIFO slot empty. A command written but not yet started reads bits 10-9 =
; 00b, so bit 9 alone could end a wait before it has run (ENG-5, POST-64; V+ 9AE8h GP_STAT read). CR40 bit 0 = 1 opens the registers (engine_open); POST
; and every VGA mode set close them again (engine_close, MODE-149).
;
; Routines:
;   engine_open   CR40 bit 0 = 1: the engine registers open (T32/64 11.2.2)
;   engine_close  CR40 bit 0 = 0 once the engine is idle (POST-33, MODE-149)
;   engine_idle   wait until the engine is idle, CF = 1 if it never is (ENG-3, POST-33)
;   engine_abort  reset an engine that did not go idle (POST-30)
;   port_words    OUT DX, AX for each (port, word) of a list at CS:SI
; Data: engine_fill_regs, the setup of a fill (mode data).

; engine_open: CR40 bit 0 = 1, the engine registers open (9AE8h and the others of T32/64
; section 18; T32/64 11.2.2). In: the S3 registers unlocked. Clobbers: AX, BL.
engine_open:
        MOD_CR 0x40, 0x00, 0x01
        ret

; engine_close: CR40 bit 0 = 0, the engine registers closed, once the engine reports idle (9AE8h
; bits 10-9 = 10b, ENG-5, POST-64) within a bounded number of reads; if it never does, CR40 bit 0
; stays 1 rather than hang (POST-33; T32/64 11.2.2). POST and every VGA mode set end with it
; (MODE-149). Clobbers: AX, BL, CX, DX.
engine_close:
        mov dx, S3_GP_STAT
        mov cx, 10000
.idle:  in ax, dx
        and ah, 0x06
        cmp ah, 0x04            ; bits 10-9 = 10b: idle, nothing queued (ENG-5, POST-64)
        je .lock
        dec cx
        jnz .idle
        ret                     ; never idle: CR40 bit 0 stays 1
.lock:  MOD_CR 0x40, 0x01, 0x00
        ret

; engine_abort: reset an engine that did not go idle (42E8h bits 15-14 = 10b, then 01b; interrupts
; off, their status cleared; POST-30). Out: CF = 1. Clobbers: AX, DX.
engine_abort:
        OUTW S3_SUBSYS_CTRL, 0x800F
        OUTW S3_SUBSYS_CTRL, 0x400F
        stc
        ret

; engine_idle: wait until the engine is idle with nothing queued, 9AE8h bits 10-9 = 10b (ENG-3,
; ENG-5, POST-64). CF = 1 when it is still
; busy after about 262144 units of PIT channel 0 (110 to 220 ms, vga/hw/timer.inc pit_delay; a 4 MB
; fill takes about 20 ms) or 65536 reads, whichever comes first, so a stopped counter cannot hang
; it (POST-33, CONV-5). Clobbers: AX, BX, ECX, DX.
engine_idle:
        push si
        call pit_read
        mov bx, ax              ; BX = the last count
        mov ecx, 0x40000        ; ECX = the units left
        xor si, si              ; SI = the reads left (65536)
.poll:  mov dx, S3_GP_STAT
        in ax, dx
        and ah, 0x06
        cmp ah, 0x04            ; bits 10-9 = 10b: idle, nothing queued (CMP equal clears CF)
        je .done
        call pit_read
        mov dx, bx
        sub dx, ax              ; DX = the units since the last read
        mov bx, ax
        movzx edx, dx
        sub ecx, edx
        jbe .late
        dec si
        jnz .poll
.late:  stc
.done:  pop si
        ret

; port_words: OUT DX, AX for each (port, word) at CS:SI, up to a port 0. Clobbers: AX, DX, SI.
port_words:
        mov dx, [cs:si]
        test dx, dx
        jz .end
        mov ax, [cs:si+2]
        out dx, ax
        add si, 4
        jmp port_words
.end:   ret

; engine_fill_regs: the registers of a fill at 1 byte a pixel (T32/64 18, 13.3.3.3), for
; port_words: the scissors 0-4095 (BEE8h index 1-4), FRGD_MIX always (PIX_CNTL, index A = 000h),
; both MB fields 0 (index D, E = 000h, the power-on values, POST-32), every plane written
; (WRT_MASK), FRGD_MIX: the colour source FRGD_COLOR with the mix NEW (0027h), colour 0. The
; clear (engine_clear) writes it before its fill; the VESA scroll (vesa_move) too, then its own
; FRGD_MIX for a BitBLT.
section modedata
engine_fill_regs:
        dw S3_MULTIFUNC, 0x1000, S3_MULTIFUNC, 0x2000, S3_MULTIFUNC, 0x3FFF, S3_MULTIFUNC, 0x4FFF
        dw S3_MULTIFUNC, 0xA000, S3_MULTIFUNC, 0xD000, S3_MULTIFUNC, 0xE000
        dw S3_WRT_MASK, 0xFFFF, S3_FRGD_MIX, 0x0027, S3_FRGD_COLOR, 0x0000, 0
section .text
