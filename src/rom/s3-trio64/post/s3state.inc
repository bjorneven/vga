; s3-trio64/post/s3state.inc - the last POST steps of the chip: the graphics engine reset, given
; one command and closed, the S3 registers after POST, and the registers locked again (POST-30 to
; POST-33, POST-63, POST-36, POST-8). The order of all the steps is chip_post's (s3-trio64/post/chip.inc).
; Layer: S3 Trio64 family
;
; For a reader new to the chip: T32/64 sections 14-18 (the registers with their power-on
; values; section 18 the engine's command registers) and 13 (the graphics engine); on the
; Trio64V+, V+ 21 (MM81EC) and 7.5 (the streams FIFO).
;
; Routines: post_engine_wait and post_mmio_off (before the memory clock), post_engine,
; post_s3_state, post_streams (HAS_STREAMS), post_fc_lpb (HAS_FC_LPB), chip_lock (a hook, after
; the sign-on).

; ---------------------------------------------------------------------------
; post_engine_wait: let a command the graphics engine may still be running end before the memory
; clock changes. Project choice (owner, 28 November 2026): a warm boot (Ctrl-Alt-Del, a restart
; from Windows) can find a command a display driver started, and the engine runs on the MCLK
; (POST-30), so post_mclk should not change the clock under it, nor mem_size test the memory. The
; data books ask for an idle engine only before CR40 bit 0 is cleared and before linear
; addressing is turned on (T32/64 11.2.2; V+ 13.2.2, 15.1), not before an MCLK change. After a
; cold boot the engine has run nothing, and the first read shows it idle. CR40 bit 0 = 1 opens
; the engine registers (9AE8h); the wait is engine_idle's, bounded (110 to 220 ms, POST-33;
; s3-trio64/hw/engine.inc), and an engine still busy after it is reset (engine_abort, the reset of
; POST-30). CR40 bit 0 stays 1: post_engine opens it anyway. Clobbers: AX, BX, ECX, DX.
; ---------------------------------------------------------------------------
post_engine_wait:
        call engine_open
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
; post_engine: the graphics engine (POST-30 to POST-33, POST-63; T32/64 section 13 and the
; command registers of section 18; primary extract trio32-64-enhanced-mode-graphics-engine.md).
; CR40 bit 0 = 1 opens the engine registers. The engine is reset (42E8h bits 15-14 = 10b), then
; enabled (01b), with its interrupts off (bits 11-8 = 0) and their status cleared (bits 3-0 = 1);
; 4AE8h = 0 (VGA, no linear addressing, no MMIO); BEE8h index Dh and Eh at their power-on values
; (POST-32), with the rest of a fill's registers (engine_fill_regs, s3-trio64/hw/engine.inc).
; Then the second step: one command, so that the D and E values reach the engine. On the Trio64V+
; family their power-on values are undefined and a written value takes effect only with a command
; issued after the write (POST-63, ENG-6; the update ER010-B item 4, "two step method"). Without
; it the Windows 98 S3 display driver's fills and blits did not land on the Hercules Terminator 64
; (CR2F = 54h) on most boots, and that driver sets its modes with 4F02h BX bit 15 = 1, so no mode
; set clear issues a command for it (findings.md POST-63; issues #342, #503). The command is a 1x1
; rectangle fill at 0,0 with draw off (9AE8h bit 4 = 0; T32/64 18: bit 4 = 0 only moves the
; current position), so it writes no pixel, and with 4AE8h = 0 as the command that fixed the
; Hercules in DOS ran (black-box observation, findings.md POST-63). The Trio64 gets it too, where D
; and E have defined power-on values: it changes nothing there and keeps the code shared (project
; choice). It waits for an idle engine first (ENG-3) and is left out if the engine never is
; (POST-33). CR40 bit 0 goes back to 0 only once the engine reports idle with nothing queued
; (9AE8h bits 10-9 = 10b, POST-64, ENG-5) within a bounded number of reads (POST-8); if it never
; does, CR40 bit 0 stays 1 rather than hang (POST-33). Clobbers: AX, BX, ECX, DX, SI.
; ---------------------------------------------------------------------------
post_engine:
        call engine_open
        OUTW S3_SUBSYS_CTRL, 0x800F     ; reset
        OUTW S3_SUBSYS_CTRL, 0x400F     ; enable
        OUTW S3_ADV_FUNC, 0x0000
        mov si, engine_fill_regs        ; BEE8h D and E = 000h among them (POST-32)
        call port_words
        call engine_idle        ; the FIFO empty again before the command (8 slots on the Trio32)
        jc .close
        mov si, post_engine_cmd
        call port_words         ; the second step (POST-63, ENG-6)
.close: jmp engine_close        ; CR40 bit 0 = 0 once idle (POST-33; s3-trio64/hw/engine.inc)

; The command of the second step (T32/64 18): 1 line (MIN_AXIS_PCNT, BEE8h index 0, = 0) of 1
; pixel (MAJ_AXIS_PCNT = 0) at 0,0, then 40A1h: rectangle fill (bits 15-13 = 010b), +Y +X (bits
; 7-5 = 101b), draw off (bit 4 = 0), bit 0 = 1 (T64-ENG-1).
section modedata
post_engine_cmd:
        dw S3_MULTIFUNC, 0x0000, S3_CUR_X, 0, S3_CUR_Y, 0, S3_MAJ_AXIS, 0, S3_GP_STAT, 0x40A1, 0
section .text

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
; Here, and in no mode set: POST-49 and MODE-153 as changed by decision VP-FIFO-5 (15 December
; 2026, the answer to Q-2026-12-12-2): POST writes it once, and a mode set leaves it as POST or a
; display driver left it (MODE-162). ROM 0.9.18 wrote it in the mode set (#364), as MODE-153 then
; asked (decision VP-FIFO-4); on the STB Powergraph 64 (1 MB) Windows 98 then locked hard at or a
; second after the login, with the write first in the mode set and with it after CR67, CR54 and
; CR60 alike, and logged in with the write at POST only (test images w365a, w365d, w365e, 13
; December 2026; issue #372), the evidence of VP-FIFO-5. None of MM81EC bits 15-18 (the timing
; overrides) is set: the power-on value stays (decision MM81EC-OBS). On a chip that is not a Trio64V+
; (ext_chip_match, s3-trio64/post/chip.inc; the image may boot on a Trio64, which shares its PCI ID)
; nothing is written.
; In: the S3 registers unlocked (CR38 = 48h). Clobbers: AX, BL, CX, DX.
post_streams:
        call ext_chip_match
        jnz .done
        call engine_open        ; the enhanced registers open (V+ 15.3.1)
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

%if HAS_FC_LPB
; ---------------------------------------------------------------------------
; post_fc_lpb: the Trio64V+ feature connector left on, SRD bits 1-0 = 11b, as the boards' own BIOSes
; leave it (owner, 21 December 2026, issue #504). POST-36e allows it on the Trio64V+ in LPB mode
; (decision SRD-LPB, the answer to Q-2026-12-17-1; spec A open question 21: five of the project's
; eight V+ BIOS images leave 11b after POST and in every mode, three 10b). Bit 1 = 1 selects the LPB
; feature connector, bit 0 = 1 turns feature connector operation on and drives ENFEAT (pin 151)
; low with SR1C bits 1-0 = 00b, as POST leaves them (V+ SRD; 12.5, table 12-3). With bit 1 = 1 the
; 32-bit PD bus of the Trio64-compatible connector does not apply (V+ 12.5), nor does the OE1 rule of
; VP-MEM-4 (bit 1 = 0 only), so 2 and 4 MB keep their 64-bit bus (POST-48 forbids bit 0 only for the
; Trio64-compatible connector). V+ 12.5 asks for LPB operation off (MMFF00 bit 0 = 0, its power-on
; value; POST never turns it on and does not read it, decision MMIO-OLD) and the Streams Processor
; off (CR67 bits 3-2 = 00b, post_s3_state's CR67 = 00h) before the connector is turned on: so here,
; after post_s3_state. The image is taken to be on a V+ in LPB mode without a CR6F read (765.inc;
; VBE-110, decision DDC-LPB-1). Takes POST-50 (g)'s place: SRD bit 1 = 1, not 0. While SRD bit 1 = 1
; the DDC clock pin may not follow MMFF20 (VP-DDC-2, open question 21), so 4F15h clears bits 1-0 for
; its transfer and puts them back (VBE-131, s3-trio64/765/ddcserial.inc); no mode set writes SRD
; (MODE-150), and 4F10h keeps bits 3-0 (s3-trio64/vbe/pm.inc). On a chip that is not a Trio64V+
; (ext_chip_match, s3-trio64/post/chip.inc; the image may boot on a Trio64, which shares its PCI ID)
; SRD stays 00h: there bit 0 = 1 would force the 32-bit PD bus (POST-36e, T32/64 10.2).
; In: the S3 registers unlocked (SR08 = 06h). Clobbers: AX, BL.
; ---------------------------------------------------------------------------
post_fc_lpb:
        call ext_chip_match
        jnz .done
        MOD_SR 0x0D, 0x03, 0x03 ; SRD bit 1 = 1 (LPB connector), bit 0 = 1 (connector on)
.done:  ret
%endif

; ---------------------------------------------------------------------------
; post_s3_state: the S3 registers after POST that no step above set (POST-36, rows b to z: the data
; book's power-on values, T32/64 sections 14-18). The mode set (vga/mode/modeset.inc) writes the
; rest. The Trio64V+ forms of the rows (POST-50) are in the same tables: CR65 bits 4-3 (the BLANK
; delay, 00b, POST-50d) are cleared on every chip, power-on 00h on both; bit 2, the Trio64's setup
; port select, stays as the chip's own reset leaves it (spec A open question 3), and bits 2-0 are
; reserved on the V+. CR66 bit 3 (V+) is cleared in a write of its own before bits 7-6, the order
; REG-2 asks for (bit 3 = 1 with bit 7 = 0 hangs the system); on the Trio64 it is one of the
; reserved bits 5-0, 0 at power-on (POST-36x). Clobbers: AX, BX, DX, SI.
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
                                ;   bit 7 = 1, 2-MCLK CPU writes at every MCLK (POST-20 and 36c,
                                ;   decision SRA7-ALL; T64-MEM-4; issues #186, #463 and #467;
                                ;   s3-trio64/mode/s3regs.inc says why), here since the mode set
                                ;   writes no SRA (#365)
        db 0x0B, 0xFF, 0x00     ; SRB = 00h (36d)
        db 0x0D, 0xFF, 0x00     ; SRD = 00h: syncs normal, feature connector off (36e);
                                ;   post_fc_lpb then turns it on (HAS_FC_LPB)
        db 0x14, 0xFF, 0x00     ; SR14 = 00h: both PLLs on (36g)
        db 0x18, 0xFF, 0x00     ; SR18 = 00h (36h)
        db 0xFF

; ---------------------------------------------------------------------------
; chip_lock: the S3 registers locked, the very end of POST after the sign-on: SR08, CR38, CR39 =
; 00h, the power-on (locked) state (POST-8). init then leaves the index registers on standard
; registers (post_indexes, vga/post/bda.inc). Clobbers: AX.
; ---------------------------------------------------------------------------
chip_lock:
        SET_SR 0x08, 0x00
        SET_CR 0x38, 0x00
        SET_CR 0x39, 0x00
        ret
