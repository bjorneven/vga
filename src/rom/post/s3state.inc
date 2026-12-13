; post/s3state.inc - the last POST steps: the graphics engine reset and closed, the S3 registers
; after POST, the BIOS data area and video vectors, and the registers locked with the indexes
; on standard registers (POST-30 to POST-33, POST-36, POST-37, POST-8, CONV-14).
; The order of all the steps is in post/chip.inc.
;
; Routines: post_engine_wait and post_mmio_off (before the memory clock, post/chip.inc),
; post_engine, engine_close (also the end of every VGA mode set, MODE-149), post_s3_state,
; post_streams (86c765.vbi), post_bda, post_lock.

; ---------------------------------------------------------------------------
; post_engine_wait: let a command the graphics engine may still be running end before the memory
; clock changes. Project choice (owner, 28 November 2026): a warm boot (Ctrl-Alt-Del, a restart
; from Windows) can find a command a display driver started, and the engine runs on the MCLK
; (POST-30), so post_mclk should not change the clock under it, nor mem_size test the memory. The
; data books ask for an idle engine only before CR40 bit 0 is cleared and before linear
; addressing is turned on (T32/64 11.2.2; V+ 13.2.2, 15.1), not before an MCLK change. After a
; cold boot the engine has run nothing, and the first read shows it idle. CR40 bit 0 = 1 opens
; the engine registers (9AE8h); the wait is engine_idle's, bounded (110 to 220 ms, POST-33;
; hw/engine.inc), and an engine still busy after it is reset (engine_abort, the reset of
; POST-30). CR40 bit 0 stays 1: post_engine opens it anyway. Clobbers: AX, BX, ECX, DX.
; ---------------------------------------------------------------------------
post_engine_wait:
        MOD_CR 0x40, 0x00, 0x01
        call engine_idle
        jnc .idle
        call engine_abort
.idle:  ret

; ---------------------------------------------------------------------------
; post_mmio_off: memory-mapped I/O off before mem_size reaches video memory through A0000h
; (POST-40: usable addressing before memory accesses). A warm boot can find a display driver's
; values: the Windows 98 S3 driver leaves CR53 = 10h (issue #153). With CR53 bit 4 or 4AE8h bit 5
; (ORed with it) = 1, CPU accesses to A0000h-A7FFFh reach the engine, not video memory (T32/64
; 13.3.1, CR53, 4AE8h), so no memory size would hold and the 1 MB code would be kept (issue #330).
; 4AE8h = 0000h is POST-31's value (enhanced functions, linear addressing and MMIO off), CR53 =
; 00h POST-36r's (with POST-50a's bits 4-3 on the Trio64V+); post_engine and post_s3_state write
; them again. Needs CR40 bit 0 = 1 and an idle engine, as post_engine_wait leaves them.
; Clobbers: AX, DX.
; ---------------------------------------------------------------------------
post_mmio_off:
        OUTW S3_ADV_FUNC, 0x0000
        SET_CR 0x53, 0x00
        ret

; ---------------------------------------------------------------------------
; post_engine:the graphics engine (POST-30 to POST-33; T32/64 section 13 and the command
; registers of section 18; primary extract trio32-64-enhanced-mode-graphics-engine.md).
; CR40 bit 0 = 1 opens the engine registers. The engine is reset (42E8h bits 15-14 = 10b), then
; enabled (01b), with its interrupts off (bits 11-8 = 0) and their status cleared (bits 3-0 = 1);
; 4AE8h = 0 (VGA, no linear addressing, no MMIO); BEE8h index Dh and Eh at their power-on
; values. CR40 bit 0 goes back to 0 only once the engine reports idle (9AE8h bit 9 = 0) within a
; bounded number of reads (POST-8); if it never does, CR40 bit 0 stays 1 rather than hang
; (POST-33). Clobbers: AX, BL, CX, DX.
; ---------------------------------------------------------------------------
post_engine:
        MOD_CR 0x40, 0x00, 0x01
        OUTW S3_SUBSYS_CTRL, 0x800F     ; reset
        OUTW S3_SUBSYS_CTRL, 0x400F     ; enable
        OUTW S3_ADV_FUNC, 0x0000
        OUTW S3_MULTIFUNC, 0xD000
        OUTW S3_MULTIFUNC, 0xE000
        ; fall through

; engine_close: CR40 bit 0 = 0, the engine registers closed, once the engine reports idle (9AE8h
; bit 9 = 0) within a bounded number of reads; if it never does, CR40 bit 0 stays 1 rather than
; hang (POST-33; T32/64 11.2.2). POST and every VGA mode set end with it (MODE-149).
; Clobbers: AX, BL, CX, DX.
engine_close:
        mov dx, S3_GP_STAT
        mov cx, 10000
.idle:  in ax, dx
        test ax, 0x0200
        jz .lock
        dec cx
        jnz .idle
        ret                     ; never idle: CR40 bit 0 stays 1
.lock:  MOD_CR 0x40, 0x01, 0x00
        ret

%if HAS_STREAMS
; ---------------------------------------------------------------------------
; post_streams (HAS_STREAMS, 86c765.vbi): the Trio64V+ streams FIFO register MM81EC = 00003000h, its power-on
; value (all 24 slots to the primary stream, its threshold 12, none of the timing overrides; V+
; MM81EC, POST-49), so that a warm boot does not keep an allocation a display driver left (spec A
; open question 16). On the V+ these thresholds, not the display FIFO M of CR54, keep the display
; from running dry (V+ 7.5). One 32-bit write at A000:81ECh through the Trio64-type MMIO window,
; CR53 = 10h (VBE-111 (a); V+ 15.3.1: the enhanced registers there take 32-bit writes but no
; 32-bit reads, and a dword read there stopped both project boards, decision MMIO-OLD), with
; CR40 bit 0 = 1; then CR53 = 00h (POST-50 (a)) and CR40 bit 0 = 0 again (engine_close). The
; register is never read, and no other streams register is written (POST-61).
; Here, and in no mode set: project choice (issue #372) against MODE-153, which has every mode set
; write it. ROM 0.9.18 did (#364); on the STB Powergraph 64 (1 MB) Windows 98 then locked hard at or
; a second after the login, with the write first in the mode set and with it after CR67, CR54 and
; CR60 alike, and logged in with the write at POST only (test images w365a, w365d, w365e, 13
; December 2026). The Trio64V+ BIOSes of the MODE-153 evidence write it at POST too. Asked back as
; Q-2026-12-12-2. On a chip that is not a Trio64V+ (ext_chip_match, post/chip.inc; the image may boot on
; a Trio64, which shares its PCI ID) nothing is written.
; In: the S3 registers unlocked (CR38 = 48h). Clobbers: AX, BL, CX, DX.
post_streams:
        call ext_chip_match
        jnz .done
        MOD_CR 0x40, 0x00, 0x01 ; the enhanced registers open (V+ 15.3.1)
        push es
        SET_CR 0x53, 0x10       ; the Trio64-type MMIO window at A8000h-AFFFFh (CR53 bits 5-3 = 010b)
        mov ax, 0xA000
        mov es, ax
        mov dword [es:0x81EC], 0x00003000
        SET_CR 0x53, 0x00       ; video memory at A0000h again (POST-50 (a))
        pop es
        jmp engine_close        ; CR40 bit 0 = 0, as POST leaves it
.done:  ret
%endif

; ---------------------------------------------------------------------------
; post_s3_state: the S3 registers after POST that no step above set (POST-36, rows b to z: the
; data book's power-on values, T32/64 sections 15-17). The mode set (mode/modeset.inc) writes the
; rest. The Trio64V+ forms of the rows (POST-50) are in the same tables: CR65 bits 4-3 (the BLANK
; delay, 00b, POST-50d) are cleared on every chip, power-on 00h on both; bit 2, the Trio64's
; setup port select, stays as the chip's own reset leaves it (spec A open question 3), and bits
; 2-0 are reserved on the V+. CR66 bit 3 (V+) is cleared in a write of its own before bits 7-6,
; the order REG-2 asks for (bit 3 = 1 with bit 7 = 0 hangs the system); on the Trio64 it is one
; of the reserved bits 5-0, 0 at power-on (POST-36x). Clobbers: AX, BX, DX, SI.
; ---------------------------------------------------------------------------
post_s3_state:
        call crtc_port
        mov si, post_cr
        call reg_table
        mov dx, SEQ_INDEX
        mov si, post_sr
        call reg_table
        ret

; Rows: index, bits to clear, bits to set; FFh ends the table. The letter is the POST-36 row.
post_cr:
        db 0x31, 0xFF, 0x00     ; CR31 = 00h: IBM mapping, no display start bits (36i)
        db 0x32, 0xFF, 0x00     ; CR32 = 00h: no interrupt generation (36j)
        db 0x33, 0xFF, 0x00     ; CR33 = 00h (36k)
        db 0x35, 0xFF, 0x00     ; CR35 = 00h (36k)
        db 0x34, 0x17, 0x00     ; CR34 bits 4, 2-0 = 0 (36l)
        db 0x3A, 0xBF, 0x00     ; CR3A bits 7, 5-0 = 0: bursts on, VGA path, 3 refreshes (36m)
        db 0x40, 0xC0, 0x20     ; CR40 bits 7-6 = 0, bit 5 = 1, bit 4 kept (36n)
        db 0x42, 0xFF, 0x00     ; CR42 = 00h: non-interlaced (36o)
        db 0x43, 0xFF, 0x00     ; CR43 = 00h (36o)
        db 0x45, 0xFF, 0x00     ; CR45 = 00h: hardware cursor off (36p)
        db 0x50, 0xFF, 0x00     ; CR50 = 00h (36q)
        db 0x51, 0xFF, 0x00     ; CR51 = 00h (36q)
        db 0x53, 0xFF, 0x00     ; CR53 = 00h: no MMIO (36r)
        db 0x55, 0xFF, 0x00     ; CR55 = 00h: 3C8h reads the RAMDAC (36t)
        db 0x56, 0xFF, 0x00     ; CR56 = 00h (36u)
        db 0x57, 0xFF, 0x00     ; CR57 = 00h (36u)
        db 0x63, 0xFF, 0x00     ; CR63 = 00h (36u)
        db 0x65, 0x18, 0x00     ; CR65 bits 4-3 = 0: no BLANK delay (36x, 50d)
        db 0x66, 0x08, 0x00     ; CR66 bit 3 = 0, before bit 7 (50e, REG-2)
        db 0x66, 0xC0, 0x00     ; CR66 bits 7-6 = 0: no disconnects, pixel bus driven (36x)
        db 0x67, 0xFF, 0x00     ; CR67 = 00h: colour mode 0 (36s)
        db 0x69, 0xFF, 0x00     ; CR69 = 00h (36y)
        db 0x6A, 0xFF, 0x00     ; CR6A = 00h (36y)
        db 0xFF
post_sr:
        db 0x09, 0xFF, 0x00     ; SR09 = 00h (36b)
        db 0x0A, 0xBF, MCLK_SRA ; SRA bits 5-0 = 0; bit 6 as mem_size left it, 1 for 4 MB (36c);
                                ;   bit 7, open in POST-20 (its open question 5): 2-MCLK CPU writes
                                ;   below 57 MHz MCLK (project choice, issue #186; mode/s3regs.inc
                                ;   says why), here since the mode set writes no SRA (#365)
        db 0x0B, 0xFF, 0x00     ; SRB = 00h (36d)
        db 0x0D, 0xFF, 0x00     ; SRD = 00h: syncs normal, feature connector off (36e)
        db 0x14, 0xFF, 0x00     ; SR14 = 00h: both PLLs on (36g)
        db 0x18, 0xFF, 0x00     ; SR18 = 00h (36h)
        db 0xFF

; ---------------------------------------------------------------------------
; post_bda: the VGA fields of the BIOS data area and the video vectors (POST-37). The mode set
; fills the fields that belong to a mode; these are the ones that describe the adapter.
;   0087h = 60h: 256 KB (bits 6-5, POST-19), colour display (bit 1 = 0, POST-42), cursor
;           emulation on (bit 0 = 0), the video system active (BDA-14)
;   0088h = 09h: switch setting 9h, no feature connector bits (BDA-15)
;   0089h = 11h: 400 lines for the text modes (bits 7, 4 = 01b), VGA active (bit 0); default
;           palette loading on, grey summing off, colour display (bits 3-1 = 0) (BDA-16)
;   008Ah = 0Bh: the DCC table entry of a VGA with a colour display, no alternate (BDA-18, TAB-22)
;   00A8h: the save pointer table in the ROM (BDA-19, TAB-16; tables/tables.inc)
; INT 1Fh: the 8x8 glyphs of codes 80h-FFh; INT 43h: the 8x8 font (TAB-28).
; INT 6Dh: our INT 10h entry (TAB-30). INT 42h was set when init hooked INT 10h.
; Clobbers: AX, DX, DI.
; ---------------------------------------------------------------------------
post_bda:
        push ds
        mov ax, BDA_SEG
        mov ds, ax
        mov byte [BDA_VIDEO_CTL], 0x60
        mov byte [BDA_SWITCHES], 0x09
        mov byte [BDA_VGA_FLAGS], 0x11
        mov byte [BDA_DCC_INDEX], 0x0B
        mov word [BDA_SAVE_PTR], save_ptr_table
        mov word [BDA_SAVE_PTR+2], ROMSEG
        pop ds
        mov dx, ROMSEG
        mov ax, font8x8 + 128*8
        mov di, VEC_INT1F
        call set_vector
        mov ax, font8x8
        mov di, VEC_INT43
        call set_vector
        mov ax, int10
        mov di, VEC_INT6D
        jmp set_vector

; ---------------------------------------------------------------------------
; post_lock: the very end of POST, after the sign-on. SR08, CR38, CR39 = 00h, the power-on
; (locked) state (POST-8). Then the three index registers on standard registers, SR04, GR06 and
; CR0F (CONV-14), not on the lock keys the writes before left them at: a program that writes
; 3C5h, 3CFh or 3D5h without setting the index first then changes a standard register, as on
; the cards such programs were written for. INT 10h keeps them so afterwards (CONV-9).
; Clobbers: AX, DX.
; ---------------------------------------------------------------------------
post_lock:
        SET_SR 0x08, 0x00
        SET_CR 0x38, 0x00
        SET_CR 0x39, 0x00
        mov dx, SEQ_INDEX
        mov al, 0x04
        out dx, al
        mov dx, GC_INDEX
        mov al, 0x06
        out dx, al
        call crtc_port
        mov al, 0x0F
        out dx, al
        ret
