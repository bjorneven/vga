; DDCREAD.COM - read a DDC2 monitor's EDID through the serial port register MMFF20, without the BIOS
; (DOS, 386+)
;
; Purpose
;   Shows whether a monitor answers DDC2 on a board's DDC lines, and reads its EDID block 0, by driving
;   the I2C transfer through the serial port register MMFF20 of a Trio64V+, Trio64V2 or Trio64UV+
;   directly. No INT 10h call is made, so the answer does not depend on the BIOS on the card: it tells
;   whether the board's DDC lines reach the connector, and what a BIOS's 4F15h BL=01h should return.
;   On the Trio64V2 MMFF20 drives the chip's own SPCLK and SPD pins (V2-DDC-1); on the Trio64V+ it
;   works in LPB mode (VP-DDC-1), and the board decides whether the pins reach the connector.
;   Sources (all public):
;   - MMFF20 (cleanroom-facts/s3/cleanroom/primary-extracts/trio64vplus-serial-port-and-mmio-window.md, the Trio64V+
;     data book 12.6, 15.3.1, CR53, CR6F, MMFF20): bit 0 SCW (0 drives SPCLK low, 1 releases it), bit 1
;     SDW (the same for SPD), bit 2 SCR and bit 3 SDR (the pins as read), bit 4 SPE (enables bits 1-0);
;     reachable at A0000h + FF20h through the Trio64-type MMIO window (CR53 bits 4-3 = 10b, bit 5 = 0),
;     and at the I/O port E8h (CR6F bit 1 = 0) or E2h (bit 1 = 1) when CR6F bit 2 = 0 (strapped from
;     PD26-PD25).
;   - The transfer (cleanroom-facts/common/cleanroom/primary-extracts/i2c-bus-standard-mode.md, the I2C-bus
;     specification; spec C VBE-103, the DDC2B read of the EDID): START, A0h, word offset 00h, repeated
;     START, A1h, 128 bytes (ACK after each but the last, which gets a NACK), STOP. Each half bit takes
;     at least 20 reads of port 61h (about 20 us, slower than the 100 kHz of Standard mode), and the
;     clock is polled after each release (clock stretching).
;   - The EDID (VESA EDID, as RBIL table 00127 gives it): the header 00 FF FF FF FF FF FF 00 and a sum
;     of the 128 bytes of 00h modulo 256.
;   - The chip: src/tools/common/chip.inc (PCI device and CR2E/CR2F, the data books).
;   Ported from cleanroom export 94d83ea (issue #282). Our changes: CR6F is read on the Trio64V2 only
;   (chip.inc chipidregs): on the Trio64V+ a CR6F read sets CR38 = CR39 = 10h until the next POST
;   (issue #267, both of our boards), and the Trio64UV+ book makes CR6F bits 2-1 reserved (UV-DDC-1).
;   So on the Trio64V+ and UV+ the chip line shows CR6F=-- and passes 9 and 10 are skipped (both of
;   our Trio64V+ boards read CR6F = 1Eh, bit 2 = 1: no I/O port, VP-DDC-1).
;
; Usage
;   DDCREAD > DDCREAD.LOG       no switches; plain DOS, in the text mode DOS leaves
;   DDCREAD /H                  the help
;   Exit code 0 when at least one pass ran, 1 when the chip has no MMFF20 (Trio32, Trio64: there DDC
;   lines, if a board wires them, go through the General Output and Input Ports, S3TESTS /V's D:DDC
;   records) or no card.
;
; The passes (each one written and committed to the log before it starts, so after a hang the last
; line names it)
;   1  MMIO, all registers as found
;   2  MMIO, SR0D bits 1-0 cleared and CR5C bits 1-0 set for this test pass.
;   3  MMIO, SR0D and SR1C bits 1-0 cleared, CR5C as found (the GOP pins not driven from CR5C)
;   4  MMIO, as 2 with only SR0D bit 0 cleared     } which SR0D bit holds the clock pin
;   5  MMIO, as 2 with only SR0D bit 1 cleared     }
;   6  MMIO, as 2 with CR5C bits 1-0 = 01b         } which GOP pin a board's DDC path needs high
;   7  MMIO, as 2 with CR5C bits 1-0 = 10b         } (passes 3 to 8 are a diagnostic)
;   8  MMIO, as 2 with CR5C bits 1-0 = 00b         }
;   9  I/O port E8h or E2h, as pass 2               only on the Trio64V2 with CR6F bit 2 = 0
;   10 I/O port E8h or E2h, as pass 3               (else one SKIP line names the reason)
;   A pass whose idle levels read SDA low (bit 3 = 0) and needed the recovery pulses may show ACK
;   everywhere and a block of 00h: SDA held low (a GOP-switched board with a GOP pin low), not a
;   monitor.
;   Each pass, with interrupts off (about 0.1 s):
;     MMFF20 as found (low byte), then 13h written (enabled, both lines released) and read back;
;     the idle levels; SCL driven low (12h) and read; SDA driven low (11h) and read; idle again;
;     when SDA reads low with both lines released: up to 9 clock pulses to free the bus;
;     the I2C read above, with the acknowledge bit of A0h, 00h and A1h;
;     MMFF20 written back to the value found, then CR5C, SR1C, SR0D and CR53 back, the locks and the
;     indexes back.
;
; Output (all values hex, raw; one block per pass)
;   DDCREAD <version> - EDID through the serial port register MMFF20, no BIOS call
;   Chip: Trio64V+  CR2E=11 CR2F=40 CR6F=-- (xx on the Trio64V2) CR53=xx CR5C=xx SR0D=xx SR1C=xx
;   Pass 1: MMIO A000:FF20, CR5C=xx SR0D=xx SR1C=xx (as found)
;     CR53=10 MMFF20 found=xx enable=13 read=1F idle=1F sclLow=1A sdaLow=15 idle=1F recovery=0
;   (with pull-ups on both lines and nothing driving them, by MMFF20's bits: 13h written reads 1Fh,
;   12h, SCL driven low, reads 1Ah, 11h, SDA driven low, reads 15h)
;     A0h=ACK 00h=ACK A1h=ACK
;     EDID 00: 00 FF FF FF FF FF FF 00 ...       (8 lines of 16 bytes, only after an ACK of A1h)
;     EDID sum=00 header=ok
;     Result: answer at A0h, EDID read (sum 00, header ok)
;   A pass whose "read" after writing 13h is FFh did not reach the register (MMIO window or port not
;   decoded). "sclLow" with bit 2 = 1 means the clock write does not reach the pin. Released lines read
;   1 only through a pull-up; with no monitor and no pull-up on the board they may read either way.
;   A wired board with a DDC2 monitor attached gives ACK at A0h and a 128-byte EDID with sum 00 and the
;   header 00 FF FF FF FF FF FF 00. NACK at A0h with the monitor attached, in every pass: the lines do
;   not reach the connector (or no monitor answers DDC2).
;   Final line: "Summary: <n> of <m> passes read an EDID"; a pass counts only with the sum 00 and
;   the header ok. A pass that reads bytes without both prints "Result: bytes read but no valid EDID,
;   not counted" (SDA held low gives ACK everywhere and 128 bytes of 00h, sum 00).
;
; Run it with and without the monitor attached: a pass that reads an EDID only with the monitor is the
; board's DDC wiring. It observes and judges nothing. RUNTESTS.BAT runs it once (DDCREAD.LOG), on
; every chip: on a Trio64 it prints the chip line and exits 1.
bits 16
org 0x100
cpu 386
%include "version.inc"

DLY     equ 20                          ; port 61h reads per I2C delay step (about 1 us each)
STRETCH equ 4000                        ; polls of SCL after releasing it (clock stretching)

start:  cld
        mov si,0x81
.a:     lodsb
        cmp al,13
        je .go
        cmp al,'/'
        jne .a
        lodsb
        cmp al,'?'
        je help
        and al,0xDF
        cmp al,'H'
        je help
        mov dx,s_bad
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
.go:    call isfile                     ; stdout a file? then commit after every block
        mov di,obuf
        mov si,s_title
        call cpy
        call flushb
        call chipfind                   ; src/tools/common/chip.inc
        jc .none
        mov si,s_chip
        call cpy
        call chipname
        mov si,dx
        call cpyd
        mov si,s_cr2e
        call cpy
        mov al,[chipcr2e]
        call hex2
        mov si,s_cr2f
        call cpy
        mov al,[chipcr2f]
        call hex2
        mov si,s_cr6f
        call cpy
        cmp byte [chip],CHIP_T64V2      ; CR6F read on the Trio64V2 only (chip.inc, issue #267)
        jne .n6f
        mov al,[chipcr6f]
        call hex2
        jmp .c6f
.n6f:   mov ax,'--'
        stosw
.c6f:        call unlock
        mov al,0x53
        call rdcr
        mov [cr53_0],al
        mov al,0x5C
        call rdcr
        mov [cr5c_0],al
        mov al,0x0D
        call rdsr
        mov [sr0d_0],al
        mov al,0x1C
        call rdsr
        mov [sr1c_0],al
        call relock
        mov si,s_cr53
        call cpy
        mov al,[cr53_0]
        call hex2
        mov si,s_cr5c
        call cpy
        mov al,[cr5c_0]
        call hex2
        mov si,s_sr0d
        call cpy
        mov al,[sr0d_0]
        call hex2
        mov si,s_sr1c
        call cpy
        mov al,[sr1c_0]
        call hex2
        call crlf
        mov al,[chip]
        cmp al,CHIP_T64VP
        je .ok
        cmp al,CHIP_T64V2
        je .ok
        cmp al,CHIP_T64UVP
        je .ok
        mov si,s_nomm
        call cpy
        call flushb
        mov ax,0x4C01
        int 0x21
.none:  mov si,s_nochip
        call cpy
        call flushb
        mov ax,0x4C01
        int 0x21
.ok:    call flushb
        mov byte [path],0               ; passes 1-8: MMIO
        mov si,ptab
        mov cx,PT_MMIO
        call passes
        mov si,s_no6f
        cmp byte [chip],CHIP_T64V2      ; CR6F not read on the Trio64V+ and UV+ (issue #267)
        jne .skio
        test byte [chipcr6f],0x04       ; CR6F bit 2 = 0: the I/O port too
        jnz .noio
        mov word [ioport],0xE8
        test byte [chipcr6f],0x02
        jz .io
        mov word [ioport],0xE2
.io:    mov byte [path],1               ; passes 9 and 10: the I/O port
        mov si,ptab_io
        mov cx,PT_IO
        call passes
        jmp .sum
.noio:  mov si,s_noio
.skio:  call cpy
.sum:   mov si,s_sum1
        call cpy
        movzx eax,byte [nedid]
        call pdec
        mov si,s_sum2
        call cpy
        movzx eax,byte [npass]
        call pdec
        mov si,s_sum3
        call cpy
        call flushb
        mov ax,0x4C00
        int 0x21

; passes - CX passes from the table at SI (entries of 6 bytes: SR0D bits to clear, SR1C bits to
; clear, CR5C AND mask, CR5C OR mask, label address), with [path] as set. Keeps nothing.
passes: mov ax,[si]
        mov [clr],ax                    ; [clr] and [clr1c]
        mov ax,[si+2]
        mov [gand],ax                   ; [gand] and [gor]
        mov ax,[si+4]
        mov [lbl],ax
        add si,6
        push si
        push cx
        call pass
        pop cx
        pop si
        loop passes
        ret

; pvals - the register values of a pass: [v5c] CR5C (as found AND [gand] OR [gor]), [v0d] SR0D
; (as found without the bits [clr]), [v1c] SR1C (as found without the bits [clr1c]). Keeps all
; registers but AL.
pvals:  mov al,[cr5c_0]
        and al,[gand]
        or al,[gor]
        mov [v5c],al
        mov al,[clr]
        not al
        and al,[sr0d_0]
        mov [v0d],al
        mov al,[clr1c]
        not al
        and al,[sr1c_0]
        mov [v1c],al
        ret

help:   mov dx,s_help
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21

; pass - one pass with [path] (0 MMIO, 1 the I/O port [ioport]) and the register values of pvals.
; Writes the header line and commits it, runs the probe with interrupts off, then writes the values.
pass:   inc byte [npass]
        mov si,s_pass
        call cpy
        movzx eax,byte [npass]
        call pdec
        mov si,s_mmio
        cmp byte [path],0
        je .h1
        mov si,s_iop
        call cpy
        mov ax,[ioport]
        call hex2
        mov al,'h'
        stosb
        jmp .h2
.h1:    call cpy
.h2:    call pvals                      ; [v5c], [v0d], [v1c]: the values of this pass
        mov si,s_cr5ceq
        call cpy
        mov al,[v5c]
        call hex2
        mov si,s_sr0d
        call cpy
        mov al,[v0d]
        call hex2
        mov si,s_sr1c
        call cpy
        mov al,[v1c]
        call hex2
        mov si,[lbl]
        call cpy
        call flushb                     ; the header is on the disk before the probe runs

        mov di,res                      ; clear the results (DI is set again from [optr] below)
        mov cx,res_len
        xor al,al
        rep stosb
        mov byte [ack0],2               ; 2: not sent
        mov byte [ack1],2
        mov byte [ack2],2

        pushf
        cli
        call unlock
        mov ah,[v0d]                    ; SR0D, SR1C and CR5C for this pass
        mov al,0x0D
        call wrsr
        mov ah,[v1c]
        mov al,0x1C
        call wrsr
        mov ah,[v5c]
        mov al,0x5C
        call wrcr
        mov al,[cr53_0]
        cmp byte [path],0
        jne .m
        and al,0xC7                     ; Trio64-type MMIO at A8000h-AFFFFh: bits 5-3 = 010b
        or al,0x10
.m:     mov [cr53_p],al
        mov ah,al
        mov al,0x53
        call wrcr
        call sp_r
        mov [r_found],al
        mov al,0x13                     ; enabled, both lines released
        mov [spv],al
        call sp_w
        call delay
        call sp_r
        mov [r_en],al
        call delay
        call sp_r
        mov [r_idle],al
        mov al,0x12                     ; SCL low
        call sp_w
        call delay
        call sp_r
        mov [r_scl],al
        mov al,0x13
        call sp_w
        call delay
        mov al,0x11                     ; SDA low
        call sp_w
        call delay
        call sp_r
        mov [r_sda],al
        mov al,0x13
        call sp_w
        call delay
        call sp_r
        mov [r_idle2],al
        cmp byte [r_en],0xFF            ; nothing decoded there: no I2C
        je .rs
        test al,0x08                    ; SDA held low with both released: clock it free
        jnz .i2c
        mov cx,9
.rc:    inc byte [r_rec]
        call scl_lo
        call delay
        call scl_hi
        jc .rs
        call delay
        call sp_r
        test al,0x08
        jnz .i2c
        loop .rc
.i2c:   call i_start
        jc .stk
        mov al,0xA0
        call i_wbyte
        jc .stk
        mov [ack0],ah
        or ah,ah
        jnz .stop
        xor al,al                       ; word offset 0
        call i_wbyte
        jc .stk
        mov [ack1],ah
        call i_start                    ; repeated START
        jc .stk
        mov al,0xA1
        call i_wbyte
        jc .stk
        mov [ack2],ah
        or ah,ah
        jnz .stop
        mov di,edid
        mov cx,128
.rd:    mov ah,0                        ; ACK
        cmp cx,1
        jne .rd1
        mov ah,1                        ; the last byte: NACK
.rd1:   call i_rbyte
        jc .stk
        stosb
        loop .rd
        mov byte [gotedid],1
.stop:  call i_stop
        jmp .rs
.stk:   mov byte [stuck],1
.rs:    mov al,[r_found]                ; MMFF20 as found, then CR5C, CR53, locks
        call sp_w
        mov ah,[cr5c_0]
        mov al,0x5C
        call wrcr
        mov ah,[sr1c_0]                 ; SR1C and SR0D as found
        mov al,0x1C
        call wrsr
        mov ah,[sr0d_0]
        mov al,0x0D
        call wrsr
        mov ah,[cr53_0]
        mov al,0x53
        call wrcr
        call relock
        popf

        mov di,[optr]                   ; the values
        mov si,s_l1
        call cpy
        mov al,[cr53_p]
        call hex2
        mov si,s_l2
        call cpy
        mov al,[r_found]
        call hex2
        mov si,s_l3
        call cpy
        mov al,[r_en]
        call hex2
        mov si,s_l4
        call cpy
        mov al,[r_idle]
        call hex2
        mov si,s_l5
        call cpy
        mov al,[r_scl]
        call hex2
        mov si,s_l6
        call cpy
        mov al,[r_sda]
        call hex2
        mov si,s_l4
        call cpy
        mov al,[r_idle2]
        call hex2
        mov si,s_l7
        call cpy
        mov al,[r_rec]
        add al,'0'
        stosb
        call crlf
        mov si,s_a0
        call cpy
        mov al,[ack0]
        call ackname
        mov si,s_a1
        call cpy
        mov al,[ack1]
        call ackname
        mov si,s_a2
        call cpy
        mov al,[ack2]
        call ackname
        cmp byte [stuck],1
        jne .ns
        mov si,s_stuck
        call cpy
.ns:    call crlf
        cmp byte [gotedid],1
        jne .noed
        mov si,edid                     ; 8 lines of 16 bytes
        xor bx,bx
.el:    push si
        mov si,s_edid
        call cpy
        pop si
        mov al,bl
        call hex2
        mov al,':'
        stosb
        mov cx,16
.eb:    mov al,' '
        stosb
        lodsb
        call hex2
        loop .eb
        call crlf
        add bl,16
        cmp bl,128
        jb .el
        mov si,edid                     ; the sum and the header
        mov cx,128
        xor ah,ah
.su:    lodsb
        add ah,al
        loop .su
        mov [esum],ah
        mov si,edid
        mov bx,hdr
        mov cx,8
        mov byte [hdrok],1
.hd:    lodsb
        cmp al,[bx]
        je .hd1
        mov byte [hdrok],0
.hd1:   inc bx
        loop .hd
        mov si,s_sum
        call cpy
        mov al,[esum]
        call hex2
        mov si,s_hdr
        call cpy
        mov si,s_ok
        cmp byte [hdrok],1
        je .h5
        mov si,s_bad2
.h5:    call cpy
        call crlf
        mov si,s_res_nv                 ; counted only with sum 00 and the header ok (export 94d83ea: SDA held
        cmp byte [esum],0               ; low gives ACK everywhere and a block of 00h, sum 00)
        jne .h7
        cmp byte [hdrok],1
        jne .h7
        inc byte [nedid]
        mov si,s_res_ed
.h7:    call cpy
        mov al,[esum]
        call hex2
        mov si,s_res_ed2
        call cpy
        mov si,s_ok
        cmp byte [hdrok],1
        je .h6
        mov si,s_bad2
.h6:    call cpy
        mov al,')'
        stosb
        jmp .end
.noed:  mov si,s_res_dec
        cmp byte [r_en],0xFF
        je .r1
        mov si,s_res_stk
        cmp byte [stuck],1
        je .r1
        mov si,s_res_ack
        cmp byte [ack0],0
        je .r1
        mov si,s_res_no
.r1:    call cpy
.end:   call crlf
        call flushb
        ret

; ackname - AL 0 ACK, 1 NACK, 2 not sent -> the word at DI
ackname:
        mov si,s_ack
        cmp al,0
        je .w
        mov si,s_nack
        cmp al,1
        je .w
        mov si,s_dash
.w:     jmp cpy

; ---------------------------------------------------------------- I2C on MMFF20
; [spv] is the value last written (bit 4 SPE, bit 1 SDA, bit 0 SCL; 1 = released). All keep every
; register except AX and the flags unless they say so.

; sp_w - AL -> MMFF20 (low byte), through the MMIO window or the I/O port. Keeps all registers.
sp_w:   mov [spv],al
        cmp byte [path],0
        jne .io
        push es
        push bx
        mov bx,0xA000
        mov es,bx
        mov [es:0xFF20],al
        pop bx
        pop es
        ret
.io:    push dx
        mov dx,[ioport]
        out dx,al
        pop dx
        ret

; sp_r - MMFF20 (low byte) -> AL. Keeps the other registers.
sp_r:   cmp byte [path],0
        jne .io
        push es
        push bx
        mov bx,0xA000
        mov es,bx
        mov al,[es:0xFF20]
        pop bx
        pop es
        ret
.io:    push dx
        mov dx,[ioport]
        in al,dx
        pop dx
        ret

; delay - DLY reads of port 61h, about DLY microseconds on an ISA bus. Keeps all registers.
delay:  push ax
        push cx
        mov cx,DLY
.l:     in al,0x61
        loop .l
        pop cx
        pop ax
        ret

scl_lo: mov al,[spv]
        and al,0xFE
        jmp sp_w
sda_lo: mov al,[spv]
        and al,0xFD
        jmp sp_w
sda_hi: mov al,[spv]
        or al,0x02
        jmp sp_w
; scl_hi - release SCL and wait until it reads high (a slave may stretch the clock). CF when it
; stays low for STRETCH polls.
scl_hi: push cx
        mov al,[spv]
        or al,0x01
        call sp_w
        mov cx,STRETCH
.w:     call sp_r
        test al,0x04
        jnz .ok
        loop .w
        pop cx
        stc
        ret
.ok:    pop cx
        clc
        ret

; i_start - START (or repeated START): SDA released, SCL released, then SDA low, then SCL low. CF
; when SCL stays low.
i_start:
        call sda_hi
        call delay
        call scl_hi
        jc .x
        call delay
        call sda_lo
        call delay
        call scl_lo
        call delay
        clc
.x:     ret

; i_stop - STOP: SDA low, SCL released, then SDA released.
i_stop: call sda_lo
        call delay
        call scl_hi
        call delay
        call sda_hi
        call delay
        ret

; i_wbyte - AL out, most significant bit first, then the acknowledge bit read. Out: AH = 0 ACK, 1
; NACK; CF when SCL stays low. Keeps CX.
i_wbyte:
        push cx
        mov ah,al
        mov cx,8
.b:     shl ah,1
        jc .one
        call sda_lo
        jmp .clk
.one:   call sda_hi
.clk:   call delay
        call scl_hi
        jc .x
        call delay
        call scl_lo
        loop .b
        call sda_hi                     ; release SDA for the acknowledge
        call delay
        call scl_hi
        jc .x
        call delay
        call sp_r
        mov ah,0
        test al,0x08
        jz .ack
        mov ah,1
.ack:   push ax
        call scl_lo
        call delay
        pop ax
        clc
.x:     pop cx
        ret

; i_rbyte - one byte in, most significant bit first, then AH = 0 sends ACK, 1 NACK. Out: AL; CF
; when SCL stays low. Keeps CX.
i_rbyte:
        push cx
        push bx
        mov bh,ah                       ; the acknowledge to send
        call sda_hi
        xor bl,bl
        mov cx,8
.b:     call delay
        call scl_hi
        jc .x
        call delay
        call sp_r
        shl bl,1
        test al,0x08
        jz .z
        or bl,1
.z:     call scl_lo
        loop .b
        or bh,bh
        jnz .nk
        call sda_lo
        jmp .ak
.nk:    call sda_hi
.ak:    call delay
        call scl_hi
        jc .x
        call delay
        call scl_lo
        call sda_hi
        call delay
        mov al,bl
        clc
.x:     pop bx
        pop cx
        ret

; ---------------------------------------------------------------- helpers
; Output: the text is built at DI from obuf (at the very end of the program); flushb writes it to
; stdout, commits it when stdout is a file ([tofile], set by isfile) and starts again at obuf.
;   cpy    SI 0-terminated -> DI          cpyd   SI '$'-terminated -> DI (both keep AX)
;   crlf   CR LF -> DI                    hex2   AL -> 2 hex digits at DI (keeps AX)
;   hex4   AX -> 4 hex digits (keeps AX)  pdec   EAX unsigned decimal -> DI (keeps EAX)
;   flushb write, commit, DI = [optr] = obuf (keeps every register but DI)
;   isfile [tofile] = 1 when stdout is a file (INT 21h AX=4400h)
; Registers: unlock (CR38 = 48h, CR39 = A5h, SR08 = 06h; the old values and the 3D4h/3C4h indexes
; kept), relock (all of them back); rdcr/wrcr CR[AL] -> AL / AH -> CR[AL]; rdsr/wrsr the same for
; the sequencer. The CRTC is taken at 3D4h (DOS's colour text mode).

isfile: push ax
        push bx
        push dx
        mov ax,0x4400
        mov bx,1
        int 0x21
        jc .x
        test dl,0x80
        jnz .x
        mov byte [tofile],1
.x:     pop dx
        pop bx
        pop ax
        ret

cpy:    push ax
.l:     lodsb
        or al,al
        jz .x
        stosb
        jmp .l
.x:     pop ax
        ret
cpyd:   push ax
.l:     lodsb
        cmp al,'$'
        je .x
        stosb
        jmp .l
.x:     pop ax
        ret
crlf:   push ax
        mov ax,0x0A0D
        stosw
        pop ax
        ret
hex4:   xchg al,ah
        call hex2
        xchg al,ah
hex2:   push ax
        shr al,4
        call .n
        pop ax
        push ax
        and al,0x0F
        call .n
        pop ax
        ret
.n:     add al,'0'
        cmp al,'9'
        jbe .o
        add al,7
.o:     stosb
        ret
pdec:   push eax
        push ebx
        push cx
        push edx
        mov ebx,10
        xor cx,cx
.d:     xor edx,edx
        div ebx
        push dx
        inc cx
        or eax,eax
        jnz .d
.p:     pop ax
        add al,'0'
        stosb
        loop .p
        pop edx
        pop cx
        pop ebx
        pop eax
        ret
flushb: push ax
        push bx
        push cx
        push dx
        mov cx,di
        sub cx,obuf
        jz .c
        mov dx,obuf
        mov bx,1
        mov ah,0x40
        int 0x21
.c:     cmp byte [tofile],1
        jne .x
        mov bx,1
        mov ah,0x68
        int 0x21
.x:     mov di,obuf
        mov [optr],di
        pop dx
        pop cx
        pop bx
        pop ax
        ret

unlock: push ax
        push dx
        mov dx,0x3D4
        in al,dx
        mov [b_idx3d4],al
        mov dx,0x3C4
        in al,dx
        mov [b_idx3c4],al
        mov al,0x38
        call rdcr
        mov [b_cr38],al
        mov al,0x39
        call rdcr
        mov [b_cr39],al
        mov al,0x08
        call rdsr
        mov [b_sr08],al
        mov dx,0x3D4
        mov ax,0x4838
        out dx,ax
        mov ax,0xA539
        out dx,ax
        mov dx,0x3C4
        mov ax,0x0608
        out dx,ax
        pop dx
        pop ax
        ret
relock: push ax
        push dx
        mov dx,0x3C4
        mov al,0x08
        mov ah,[b_sr08]
        out dx,ax
        mov al,[b_idx3c4]
        out dx,al
        mov dx,0x3D4
        mov al,0x39
        mov ah,[b_cr39]
        out dx,ax
        mov al,0x38
        mov ah,[b_cr38]
        out dx,ax
        mov al,[b_idx3d4]
        out dx,al
        pop dx
        pop ax
        ret
rdcr:   push dx
        mov dx,0x3D4
        out dx,al
        inc dx
        in al,dx
        pop dx
        ret
wrcr:   push dx
        mov dx,0x3D4
        out dx,ax
        pop dx
        ret
rdsr:   push dx
        mov dx,0x3C4
        out dx,al
        inc dx
        in al,dx
        pop dx
        ret
wrsr:   push dx
        mov dx,0x3C4
        out dx,ax
        pop dx
        ret

tofile   db 0
optr     dw obuf
b_idx3d4 db 0
b_idx3c4 db 0
b_cr38   db 0
b_cr39   db 0
b_sr08   db 0
%include "chip.inc"

s_title db 'DDCREAD ',VERSION,' - EDID through the serial port register MMFF20, no BIOS call',13,10,0
s_chip  db 'Chip: ',0
s_cr2e  db '  CR2E=',0
s_cr2f  db ' CR2F=',0
s_cr6f  db ' CR6F=',0
s_cr53  db ' CR53=',0
s_cr5c  db ' CR5C=',0
s_sr0d  db ' SR0D=',0
s_sr1c  db ' SR1C=',0
s_nochip db 'No Trio64-family card found (PCI 5333h). Nothing probed.',13,10,0
s_nomm  db 'This chip has no serial port register MMFF20: on a Trio32 or Trio64 the DDC lines, if wired,',13,10
        db 'go through the General Output and Input Ports (S3TESTS /V, D:DDC records). Nothing probed.',13,10,0
s_noio  db 'Passes 9 and 10 (I/O port) SKIP: CR6F bit 2 = 1, MMFF20 has no I/O port on this board.',13,10,0
s_no6f  db 'Passes 9 and 10 (I/O port) SKIP: CR6F is not read on this chip (issue #267), so the',13,10
        db 'I/O port of MMFF20 is not known; MMIO only.',13,10,0
s_pass  db 'Pass ',0
s_mmio  db ': MMIO A000:FF20',0
s_iop   db ': I/O port ',0
s_cr5ceq db ', CR5C=',0
s_found db ' (as found)',13,10,0
s_setup db ' (SR0D bits 1-0 cleared, CR5C bits 1-0 set: the DDC setup)',13,10,0
s_c1c   db ' (SR0D and SR1C bits 1-0 cleared, CR5C as found)',13,10,0
s_c0d1  db ' (SR0D bit 0 cleared, CR5C bits 1-0 set)',13,10,0
s_c0d2  db ' (SR0D bit 1 cleared, CR5C bits 1-0 set)',13,10,0
s_g0    db ' (SR0D bits 1-0 cleared, CR5C bits 1-0 = 01b)',13,10,0
s_g1    db ' (SR0D bits 1-0 cleared, CR5C bits 1-0 = 10b)',13,10,0
s_g00   db ' (SR0D bits 1-0 cleared, CR5C bits 1-0 = 00b)',13,10,0

; The passes (export 94d83ea): SR0D bits to clear, SR1C bits to clear, CR5C AND mask, CR5C OR mask, label
ptab    db 0,0,0xFF,0x00
        dw s_found                      ; 1 as found
        db 3,0,0xFC,0x03
        dw s_setup                      ; 2 the DDC setup
        db 3,3,0xFF,0x00
        dw s_c1c                        ; 3 SR1C bits 1-0 cleared: GOP pins not driven from CR5C
        db 1,0,0xFC,0x03
        dw s_c0d1                       ; 4 SR0D bit 0 only
        db 2,0,0xFC,0x03
        dw s_c0d2                       ; 5 SR0D bit 1 only
        db 3,0,0xFC,0x01
        dw s_g0                         ; 6 GOP0 high, GOP1 low
        db 3,0,0xFC,0x02
        dw s_g1                         ; 7 GOP0 low, GOP1 high
        db 3,0,0xFC,0x00
        dw s_g00                        ; 8 both low
PT_MMIO equ ($-ptab)/6
ptab_io db 3,0,0xFC,0x03
        dw s_setup                      ; 9 the DDC setup
        db 3,3,0xFF,0x00
        dw s_c1c                        ; 10 as pass 3
PT_IO   equ ($-ptab_io)/6
s_l1    db '  CR53=',0
s_l2    db ' MMFF20 found=',0
s_l3    db ' enable=13 read=',0
s_l4    db ' idle=',0
s_l5    db ' sclLow=',0
s_l6    db ' sdaLow=',0
s_l7    db ' recovery=',0
s_a0    db '  A0h=',0
s_a1    db ' 00h=',0
s_a2    db ' A1h=',0
s_ack   db 'ACK',0
s_nack  db 'NACK',0
s_dash  db '-',0
s_stuck db '  SCL stuck low (no clock edge within the stretch limit)',0
s_edid  db '  EDID ',0
s_sum   db '  EDID sum=',0
s_hdr   db ' header=',0
s_ok    db 'ok',0
s_bad2  db 'not 00 FF FF FF FF FF FF 00',0
s_res_ed db '  Result: answer at A0h, EDID read (sum ',0
s_res_ed2 db ', header ',0
s_res_nv db '  Result: bytes read but no valid EDID, not counted (sum ',0
s_res_dec db '  Result: MMFF20 reads FFh after the enable write: not reached on this path',0
s_res_stk db '  Result: SCL stuck low, no I2C cycle',0
s_res_ack db '  Result: ACK at A0h but no EDID (NACK at A1h)',0
s_res_no db '  Result: no answer at A0h',0
s_sum1  db 'Summary: ',0
s_sum2  db ' of ',0
s_sum3  db ' passes read an EDID',13,10,0
s_bad   db 'DDCREAD ',VERSION,': bad argument. DDCREAD /H for help.',13,10,'$'
s_help  db 'DDCREAD ',VERSION,' - reads a DDC2 monitor',39,'s EDID through the serial port register MMFF20',13,10
        db 'of a Trio64V+, Trio64V2 or Trio64UV+, without a BIOS call. Passes: the MMIO window',13,10
        db '(A000:FF20): as found, then with SR0D bits 1-0 cleared and CR5C bits 1-0 set (the DDC',13,10
        db 'setup), then variants that name the SR0D bit and the GOP pins a board needs; on the',13,10
        db 'Trio64V2 with CR6F bit 2 = 0 also the I/O port E8h or E2h.',13,10
        db 'Everything is put back.',13,10
        db '  DDCREAD > DDCREAD.LOG      run it with and without the monitor attached',13,10
        db '  DDCREAD /H                 this help',13,10,'$'
hdr     db 0x00,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0x00

path    db 0                            ; 0 MMIO, 1 the I/O port
gand    db 0                            ; CR5C AND mask of the pass (with gor: one word)
gor     db 0                            ; CR5C OR mask of the pass
lbl     dw 0                            ; the label of the pass
npass   db 0
nedid   db 0
spv     db 0
cr53_0  db 0
cr5c_0  db 0
sr0d_0  db 0
sr1c_0  db 0
clr     db 0                            ; the SR0D bits (of bits 1-0) the pass clears
clr1c   db 0                            ; the SR1C bits (of bits 1-0) the pass clears (with clr: one word)
v5c     db 0
v0d     db 0
v1c     db 0
cr53_p  db 0
esum    db 0
hdrok   db 0
ioport  dw 0
res:                                    ; cleared at the start of each pass
r_found db 0
r_en    db 0
r_idle  db 0
r_scl   db 0
r_sda   db 0
r_idle2 db 0
r_rec   db 0
ack0    db 0
ack1    db 0
ack2    db 0
stuck   db 0
gotedid db 0
res_len equ $-res
edid    times 128 db 0
obuf:                                   ; the output buffer (at most one pass, under 1.5 KB)
