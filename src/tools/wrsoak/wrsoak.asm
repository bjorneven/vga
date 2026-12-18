; WRSOAK.COM - soak test of CPU writes to video memory: 13h, Mode X and 12h (DOS, 386+)
;
; Purpose
;   A long run of the writes games and drivers make, each checked byte for byte against what the
;   VGA write path must leave (Ferraro 7.5: write modes 0-3, set/reset, rotate, the logical
;   function, the bit mask, the map mask, the latches). It tests the memory timing the ROM chose
;   for the card (POST: the MCLK and SRA bit 7, 2-MCLK CPU writes; issue #467, Q-2026-12-18-1): a
;   write the card drops or garbles at that timing shows as a byte that differs. No S3 register is
;   read or written, so it runs on any VGA. The ROM's CRC-32 and build text are printed first, to
;   tell apart two images that differ only in a build option (build.py --sra7).
;
;   The tests, in this order, each for an equal share of the time (/T) or for /P passes:
;     13h 8-bit, 16-bit, 32-bit writes   mode 13h: 64 KB of random bytes copied to A000:0000 with
;                                        rep movsb, movsw or movsd, then read back and compared
;     Mode X 8-bit latch copies          mode 13h unchained (SR4 = 06h, CR14 = 00h, CR17 = E3h):
;                                        write mode 1, a byte read loads the latches, a byte write
;                                        stores them in the planes the map mask enables
;     Mode X 32-bit writes, mode 0       write mode 0, dword writes
;     12h 8-, 16-, 32-bit writes, mode 0 mode 12h, write mode 0
;     12h 8-bit writes, mode 2 and 3     write modes 2 and 3
;   A planar test (Mode X, 12h) first fills the four planes with random bytes (map mask one plane
;   at a time, rep movsd) and checks them. A pass is then 32 blocks: each block picks random
;   registers (set/reset, set/reset enable, rotate, function, bit mask, map mask, as the write mode
;   uses them), a random source, destination and CPU data, and runs the loop "read a byte at the
;   source (loads the latches), write a byte, word or dword of CPU data at the destination" for
;   1 to 1024 writes; the written range is read back from each plane and compared with the
;   program's own copy of the planes, which it updates by the same rules in the same order. At the
;   end of the pass all 256 KB are compared, which finds a write that landed outside its block.
;   A test stops at its first difference.
;
;   Modelled as in Ferraro 7.5.10-7.5.13 (writing to display memory): write mode 0 rotates the
;   CPU byte (GR3 bits 2-0), takes set/reset (GR0) in the planes set/reset enable (GR1) selects,
;   applies the function (GR3 bits 4-3: copy, AND, OR, XOR with the latch) and the bit mask (GR8:
;   0 keeps the latch bit); write mode 1 writes the latches, nothing else applies; write mode 2
;   spreads CPU bit p over plane p, then function and bit mask (rotate and set/reset enable left
;   0); write mode 3 writes set/reset through function and a bit mask of GR8 AND the rotated CPU
;   byte. A word or dword write is that many byte writes at rising addresses with the same latches.
;   Mode X and 12h address 64 KB of each plane through A000:0000-FFFF (GR6 = 05h).
;
; Usage
;   WRSOAK            ten minutes, one minute a test
;   WRSOAK /T n       n minutes in all (1-600), shared equally by the tests
;   WRSOAK /P n       n passes of each test (1-9999), whatever the time (the emulator tests use it)
;   WRSOAK /H, /?     this help
;   Esc stops the run after the block or pass in progress; the tests not run print SKIP lines.
;   Output on stdout: "> SOAK.LOG" keeps it. When stdout is a file each line is written and
;   committed as it is printed, so a hang leaves the log up to the test that hung; on the console
;   the lines are held and printed after the screen is back in mode 03h.
;
; Output: a result line per test, "VGA  <test> ....  PASS" or "FAIL <bits>", then a line with its
;   passes and KB written; on a FAIL the first difference (pass, block, plane, offset, read and
;   expected byte) and the block's registers. Fail bits:
;     0001  a byte of a block (or of the 13h copy, or of the planar fill) differs as read back
;     0002  a byte outside the blocks changed (the compare of all 256 KB at the end of a pass)
;   Then "Passed: n  Failed: n  Warnings: 0  Info: 0  Skipped: n" (Skipped: tests not run after
;   Esc). Exit code 0 when nothing failed, 1 otherwise.
;
; Expected on the current ROM: every test PASS in the emulator (tool.wrsoak.run); not yet run on a
;   card the DSP-3364P at 69.80 MHz, 60 minutes (/T 60) each, every test PASS: with SRA bit 7 on
;   after a cold boot and again warm, and with it off (ROM 1.0.3 SRA7=on build, bit cleared by a
;   program, 18 December 2026; issue #467). Memory: 384 KB above the program (four planes and the CPU data).
;
bits 16
org 0x100
cpu 386
%include "version.inc"

NTESTS  equ 10
NBLOCKS equ 32                          ; blocks a pass (planar tests)
MAXN    equ 1024                        ; writes a block, at most
TICKS_MIN equ 1092                      ; BIOS ticks a minute (18.2065 Hz)
F_BLOCK equ 0x0001
F_STRAY equ 0x0002

; a test (the table tests): its name, the mode (0 13h chained, 1 Mode X, 2 12h), the write width
; in bytes, the write mode
T_NAME  equ 0
T_MODE  equ 2
T_WID   equ 3
T_WM    equ 4
T_SIZE  equ 6

section .text
start:  cld
        mov si,0x81
.op:    lodsb
        cmp al,13
        je .opd
        cmp al,'/'
        jne .op
        lodsb
        cmp al,'?'
        je help
        and al,0xDF
        cmp al,'H'
        je help
        cmp al,'T'
        je .ot
        cmp al,'P'
        jne bad
        call getnum
        jc bad
        cmp ax,9999
        ja bad
        mov [npass],ax
        jmp .op
.ot:    call getnum
        jc bad
        cmp ax,600
        ja bad
        mov [mins],ax
        jmp .op
.opd:   mov ax,cs                       ; the planes and the CPU data, 64 KB each, above the program
        add ax,0x1000
        mov di,pseg
        mov cx,5
.sg:    mov [di],ax
        add di,2
        add ax,0x1000
        dec cx
        jnz .sg
        cmp ax,[2]                      ; the PSP's top of memory
        jbe .mem
        mov dx,s_nomem
        mov ah,9
        int 0x21
        mov ax,0x4C02
        int 0x21
.mem:   mov ax,0x4400                   ; stdout a file? then each line goes out as printed
        mov bx,1
        int 0x21
        jc .nf
        test dl,0x80
        jnz .nf
        mov byte [tofile],1
.nf:    mov word [bp_],obuf
        mov si,s_title
        call putz
        call romline
        mov si,s_seed
        call putz
        mov eax,[seed]
        call phex8
        cmp word [npass],0
        je .tm
        mov si,s_passes
        call putz
        movzx eax,word [npass]
        call pdec
        mov si,s_pass2
        call putz
        jmp .hd
.tm:    mov si,s_mins
        call putz
        movzx eax,word [mins]
        call pdec
        mov si,s_mins2
        call putz
        movzx eax,word [mins]           ; the ticks a test may run
        imul eax,eax,TICKS_MIN
        xor edx,edx
        mov ecx,NTESTS
        div ecx
        mov [share],eax
.hd:    call crlf
        call crlf
        call flush
        mov bx,tests
        mov cx,NTESTS
.t:     push bx
        push cx
        cmp byte [stopped],1
        je .sk
        call runtest
        jmp .tn
.sk:    call skipline
.tn:    pop cx
        pop bx
        add bx,T_SIZE
        dec cx
        jnz .t
        mov ax,0x0003
        int 0x10
        cmp byte [stopped],1
        jne .sum
        mov si,s_esc
        call putz
.sum:   call crlf
        mov si,s_sum1
        call putz
        movzx eax,word [npassd]
        call pdec
        mov si,s_sum2
        call putz
        movzx eax,word [nfail]
        call pdec
        mov si,s_sum3
        call putz
        movzx eax,word [nskip]
        call pdec
        call crlf
        mov byte [tofile],1             ; the console's held lines too
        call flush
        mov bx,1                        ; commit stdout, reset the disk (SMARTDRV)
        mov ah,0x68
        int 0x21
        mov ah,0x0D
        int 0x21
        mov ax,0x4C00
        cmp word [nfail],0
        je .x
        mov al,1
.x:     int 0x21

help:   mov dx,s_help
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21
bad:    mov dx,s_bad
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21

; getnum: the decimal number after the option letter at SI (spaces or a colon first) -> AX, SI past
; it; CF when there is none or it is 0 or over 65535.
getnum: push bx
        push cx
.s:     lodsb
        cmp al,' '
        je .s
        cmp al,':'
        je .s
        xor bx,bx
        xor cx,cx                       ; digits seen
.d:     sub al,'0'
        cmp al,9
        ja .e
        movzx ax,al
        imul bx,bx,10
        jc .bad
        add bx,ax
        jc .bad
        inc cx
        lodsb
        jmp .d
.e:     dec si
        test cx,cx
        jz .bad
        test bx,bx
        jz .bad
        mov ax,bx
        clc
        jmp .x
.bad:   stc
.x:     pop cx
        pop bx
        ret

; romline: "ROM <text>, CRC-32 xxxxxxxx" for the video ROM at C000h (romid.inc).
romline:
        push ds
        mov ax,0xC000
        mov ds,ax
        call romcrc
        mov [cs:rcrc],eax
        call romidtx
        pop ds
        push si
        mov si,s_rom
        call putz
        pop si
        push ds
        mov ax,0xC000
        mov ds,ax
.c:     test cx,cx
        jz .d
        lodsb
        call putc_far
        dec cx
        jmp .c
.d:     pop ds
        mov si,s_crc
        call putz
        mov eax,[rcrc]
        call phex8
        jmp crlf

; ---------------------------------------------------------------------------------------------
; runtest: the test at BX (T_*): set its mode, run its passes, print its lines.
runtest:
        mov [tst],bx
        xor eax,eax
        mov [fails],ax
        mov [passes],ax
        mov [kbytes],eax
        mov [blk],ax
        call tickrd
        mov [t0],eax
        movzx ax,byte [bx+T_MODE]
        mov [mode],al
        mov al,[bx+T_WID]
        mov [wid],al
        mov al,[bx+T_WM]
        mov [wm],al
        cmp byte [mode],0
        je .m13
        call planar_init
        jmp .p
.m13:   mov ax,0x0013
        int 0x10
.p:     cmp word [fails],0
        jne .end
        inc word [passes]
        cmp byte [mode],0
        jne .pl
        call pass13
        jmp .nx
.pl:    call pass_planar
.nx:    cmp word [fails],0
        jne .end
        cmp byte [stopped],1            ; Esc inside the pass
        je .end
        call esckey
        jc .esc
        mov ax,[npass]
        test ax,ax
        jz .tm
        cmp [passes],ax
        jb .p
        jmp .end
.tm:    call tickrd
        sub eax,[t0]
        cmp eax,[share]
        jb .p
        jmp .end
.esc:   mov byte [stopped],1
.end:   call resline
        ret

; esckey: CF when the key waiting was Esc; a key waiting is taken, one a call (as rwait in
; stdshow.inc).
esckey: mov ah,1
        int 0x16
        jz .no
        xor ah,ah
        int 0x16
        cmp al,27
        jne .no
        stc
        ret
.no:    clc
        ret

; resline: the test's result line, its count line and, on a FAIL, the difference lines.
resline:
        call testname
        cmp word [fails],0
        jne .f
        mov si,s_pass
        call putz
        inc word [npassd]
        jmp .c
.f:     mov si,s_fail
        call putz
        mov ax,[fails]
        call phex4
        inc word [nfail]
.c:     call crlf
        mov si,s_cnt1
        call putz
        movzx eax,word [passes]
        call pdec
        mov si,s_cnt2
        call putz
        mov eax,[kbytes]
        shr eax,10
        call pdec
        mov si,s_cnt3
        call putz
        call crlf
        cmp word [fails],0
        je .x
        mov si,diffl                    ; the difference lines, kept by differ
        call putz
        mov byte [col],0                ; they end with CR LF
.x:     jmp flush

; testname: "VGA  <name> " and dots to column 52; the result follows after two spaces.
testname:
        mov si,s_cat
        call putz
        mov bx,[tst]
        mov si,[bx+T_NAME]
        call putz
        mov al,' '
        call putc
.d:     cmp byte [col],52
        jae .x
        mov al,'.'
        call putc
        jmp .d
.x:     ret

skipline:
        mov [tst],bx
        call testname
        mov si,s_skip
        call putz
        call crlf
        inc word [nskip]
        jmp flush

; ---------------------------------------------------------------------------------------------
; pass13: mode 13h (chain 4): 64 KB of random bytes copied to A000:0000 in [wid]-byte writes, read
; back and compared (F_BLOCK).
pass13: mov es,[pseg]
        call fillrnd
        push ds
        mov ax,0xA000
        mov es,ax
        mov cx,0x8000                   ; a half, 32 KB, in writes of [wid] bytes
        mov bl,[wid]
        mov ds,[pseg]
        xor si,si
        xor di,di
        cmp bl,2
        je .w2
        ja .w4
        rep movsb
        mov cx,0x8000
        rep movsb
        jmp .w
.w2:    shr cx,1
        rep movsw
        mov cx,0x4000
        rep movsw
        jmp .w
.w4:    shr cx,2
        rep movsd
        mov cx,0x2000
        rep movsd
.w:     pop ds
        add dword [kbytes],0x10000
        mov ax,0xA000                   ; compare: DS:SI the card, ES:DI the copy
        mov es,[pseg]
        mov byte [plane],0
        call cmpall
        jnc .x
        mov word [fails],F_BLOCK
        call differ
.x:     ret

; cmpall: 64 KB at AX:0000 against ES:0000 -> CF and [doff], [dread], [dwant] at the first
; difference.
cmpall: push ds
        mov ds,ax
        xor si,si
        xor di,di
        mov cx,0x4000
        repe cmpsd
        je .ok
        sub si,4
        sub di,4
.b:     mov al,[si]
        cmp al,[es:di]
        jne .f
        inc si
        inc di
        jmp .b
.f:     mov bl,[es:di]
        pop ds
        mov [doff],di
        mov [dread],al
        mov [dwant],bl
        stc
        ret
.ok:    pop ds
        clc
        ret

; ---------------------------------------------------------------------------------------------
; planar_init: Mode X (13h unchained) or 12h; random planes written and checked (F_BLOCK).
planar_init:
        cmp byte [mode],1
        jne .m12
        mov ax,0x0013
        int 0x10
        mov dx,0x3C4
        mov ax,0x0604                   ; SR4: chain 4 off, odd/even off (Mode X)
        out dx,ax
        mov dx,0x3D4
        mov ax,0x0014                   ; CR14: no doubleword addressing
        out dx,ax
        mov ax,0xE317                   ; CR17: byte mode
        out dx,ax
        jmp .g5
.m12:   mov ax,0x0012
        int 0x10
.g5:    mov dx,0x3CE                    ; GR5 as the mode set left it, write and read mode 0
        mov al,5
        out dx,al
        inc dx
        in al,dx
        and al,0x70
        mov [gr5],al
        xor bx,bx                       ; fill and write each plane
.pl:    push bx
        add bx,bx
        mov es,[pseg+bx]
        call fillrnd
        pop bx
        call defregs
        mov cl,bl
        mov ah,1
        shl ah,cl
        mov al,2
        mov dx,0x3C4
        out dx,ax                       ; SR2: this plane only
        push ds
        mov ax,0xA000
        mov es,ax
        mov si,bx
        add si,si
        mov ds,[pseg+si]
        xor si,si
        xor di,di
        mov cx,0x4000
        rep movsd
        pop ds
        inc bx
        cmp bx,4
        jb .pl
        mov es,[pseg+8]                 ; the CPU data of the blocks
        call fillrnd
        add dword [kbytes],0x40000
        call verify_all
        jnc .x
        mov word [fails],F_BLOCK
        mov word [blk],0
        call differ
.x:     ret

; defregs: GR0, GR1, GR3 = 0, GR5 = [gr5] (write mode 0), GR8 = FFh, SR2 = 0Fh.
defregs:
        push bx
        mov byte [b_sr],0
        mov byte [b_sre],0
        mov byte [b_g3],0
        mov byte [b_bm],0xFF
        mov byte [b_mm],0x0F
        mov bl,0
        call setregs
        pop bx
        ret

; setregs: GR0 = [b_sr], GR1 = [b_sre], GR3 = [b_g3], GR5 = [gr5] | BL (the write mode),
; GR8 = [b_bm], SR2 = [b_mm].
setregs:
        mov dx,0x3CE
        mov ah,[b_sr]
        mov al,0
        out dx,ax
        mov ah,[b_sre]
        mov al,1
        out dx,ax
        mov ah,[b_g3]
        mov al,3
        out dx,ax
        mov ah,[gr5]
        or ah,bl
        mov al,5
        out dx,ax
        mov ah,[b_bm]
        mov al,8
        out dx,ax
        mov dx,0x3C4
        mov ah,[b_mm]
        mov al,2
        out dx,ax
        ret

; verify_all: the four planes against the copies (GR4 = each plane) -> CF and the difference, its
; plane in [plane].
verify_all:
        xor bx,bx
.p:     mov [plane],bl
        mov dx,0x3CE
        mov ah,bl
        mov al,4
        out dx,ax
        mov si,bx
        add si,si
        mov es,[pseg+si]
        mov ax,0xA000
        push bx
        call cmpall
        pop bx
        jc .x
        inc bx
        cmp bx,4
        jb .p
        clc
.x:     ret

; pass_planar: NBLOCKS random blocks, each checked (F_BLOCK), then all four planes (F_STRAY).
pass_planar:
        mov word [blk],0
.b:     inc word [blk]
        call newblock
        mov bl,[wm]
        call setregs
        call hwblock
        call model
        call verify_block
        jnc .n
        mov word [fails],F_BLOCK
        jmp differ
.n:     call esckey
        jnc .k
        mov byte [stopped],1
        ret
.k:     cmp word [blk],NBLOCKS
        jb .b
        call verify_all
        jnc .x
        mov word [fails],F_STRAY
        mov word [blk],0
        call differ
.x:     ret

; newblock: the block's registers and addresses at random, as the write mode uses them; [kbytes]
; counts its bytes.
newblock:
        call rnd
        mov [b_s],ax                    ; the latch source: any byte
        shr eax,16
        movzx bx,byte [wid]
        dec bx
        not bx
        and ax,bx
        mov [b_d],ax                    ; the destination: aligned to the width, so no write crosses FFFFh
        call rnd
        and ax,0xFFFC
        mov [b_k],ax                    ; the CPU data in [pseg+8], aligned to 4
        shr eax,16
        and ax,MAXN-1
        inc ax
        mov [b_n],ax
        movzx ebx,byte [wid]
        movzx eax,ax
        imul eax,ebx
        add [kbytes],eax
        call rnd
        mov bl,al                       ; the map mask: 1-0Fh
        and bl,0x0F
        jnz .mm
        mov bl,0x0F
.mm:    mov [b_mm],bl
        mov [b_bm],ah
        shr eax,16
        mov bl,al
        and bl,0x0F
        mov [b_sr],bl
        mov bl,al
        shr bl,4
        mov [b_sre],bl
        and ah,0x1F                     ; GR3: function bits 4-3, rotate bits 2-0
        mov [b_g3],ah
        mov al,[wm]
        cmp al,1
        je .wm1
        cmp al,0
        je .x
        mov byte [b_sre],0              ; write modes 2 and 3: no set/reset enable
        cmp al,3
        je .x
        and byte [b_g3],0x18            ; write mode 2: no rotate
        ret
.wm1:   mov byte [b_sre],0              ; write mode 1: the latches alone (Ferraro 7.5.11)
        mov byte [b_g3],0
        mov byte [b_bm],0xFF
        mov byte [b_sr],0
.x:     ret

; hwblock: the block on the card: [b_n] times read a byte at the source (the latches), write
; [wid] bytes of CPU data at the destination.
hwblock:
        mov si,[b_s]
        mov di,[b_d]
        mov bx,[b_k]
        mov cx,[b_n]
        mov fs,[pseg+8]
        mov dl,[wid]
        push ds
        mov ax,0xA000
        mov ds,ax
        cmp dl,2
        je .l2
        ja .l4
.l1:    mov al,[si]
        mov al,[fs:bx]
        mov [di],al
        inc si
        inc bx
        inc di
        dec cx
        jnz .l1
        pop ds
        ret
.l2:    mov al,[si]
        mov ax,[fs:bx]
        mov [di],ax
        add si,2
        add bx,2
        add di,2
        dec cx
        jnz .l2
        pop ds
        ret
.l4:    mov al,[si]
        mov eax,[fs:bx]
        mov [di],eax
        add si,4
        add bx,4
        add di,4
        dec cx
        jnz .l4
        pop ds
        ret

; model: the same block on the copies of the planes, in the same order (hwblock).
model:  mov si,[b_s]
        mov di,[b_d]
        mov bx,[b_k]
        mov cx,[b_n]
        mov fs,[pseg+8]
.el:    push bx                         ; the latches: the source byte of each plane
        xor bx,bx
.lt:    mov bp,bx
        add bp,bp
        mov es,[ds:pseg+bp]
        mov al,[es:si]
        mov [lat+bx],al
        inc bx
        cmp bx,4
        jb .lt
        pop bx
        movzx bp,byte [wid]
.by:    mov al,[fs:bx]
        mov [cbyte],al
        push bx
        xor bx,bx
.pl:    mov al,1
        push cx
        mov cl,bl
        shl al,cl
        pop cx
        test [b_mm],al
        jz .np
        mov [pmask],al
        call wbyte
        push bp
        mov bp,bx
        add bp,bp
        mov es,[ds:pseg+bp]
        pop bp
        mov [es:di],al
.np:    inc bx
        cmp bx,4
        jb .pl
        pop bx
        inc di
        inc bx
        dec bp
        jnz .by
        movzx ax,byte [wid]
        add si,ax
        dec cx
        jnz .el
        ret

; wbyte: the byte the write leaves in plane BL (its bit in [pmask]), from [cbyte], the latch
; [lat+bx] and the block's registers -> AL. Keeps BX, CX, SI, DI, BP.
wbyte:  push cx
        mov dl,[lat+bx]                 ; DL the latch
        mov dh,[b_bm]                   ; DH the bit mask
        mov al,[wm]
        cmp al,1
        jne .n1
        mov al,dl                       ; write mode 1: the latch (Ferraro 7.5.11)
        jmp .x
.n1:    mov ah,[pmask]
        cmp al,2
        jne .n2
        xor al,al                       ; write mode 2: CPU bit p over the byte (Ferraro 7.5.12)
        test [cbyte],ah
        jz .fn
        dec al
        jmp .fn
.n2:    mov cl,[b_g3]                   ; write modes 0 and 3: the CPU byte rotated (GR3 bits 2-0)
        and cl,7
        mov ch,[cbyte]
        ror ch,cl
        cmp al,3
        jne .m0
        and dh,ch                       ; write mode 3: bit mask AND rotated byte, set/reset as data
        xor al,al                       ; (Ferraro 7.5.13)
        test [b_sr],ah
        jz .fn
        dec al
        jmp .fn
.m0:    mov al,ch                       ; write mode 0: set/reset where enabled (Ferraro 7.5.10)
        test [b_sre],ah
        jz .fn
        xor al,al
        test [b_sr],ah
        jz .fn
        dec al
.fn:    mov cl,[b_g3]                   ; the function, GR3 bits 4-3: copy, AND, OR, XOR the latch
        shr cl,3
        and cl,3
        jz .bm
        cmp cl,2
        je .or
        ja .xor
        and al,dl
        jmp .bm
.or:    or al,dl
        jmp .bm
.xor:   xor al,dl
.bm:    and al,dh                       ; the bit mask: a 0 bit keeps the latch
        not dh
        and dl,dh
        or al,dl
.x:     pop cx
        ret

; verify_block: the block's bytes in each plane against the copies -> CF and the difference.
verify_block:
        movzx cx,byte [wid]
        imul cx,[b_n]
        xor bx,bx
.p:     mov [plane],bl
        mov dx,0x3CE
        mov ah,bl
        mov al,4
        out dx,ax
        mov si,bx
        add si,si
        mov es,[pseg+si]
        mov si,[b_d]
        mov di,si
        push cx
        push ds
        mov ax,0xA000
        mov ds,ax
        repe cmpsb                      ; byte by byte: SI and DI wrap at FFFFh with the block
        je .ok
        dec si
        dec di
        mov al,[si]
        mov ah,[es:di]
        pop ds
        pop cx
        mov [doff],di
        mov [dread],al
        mov [dwant],ah
        stc
        ret
.ok:    pop ds
        pop cx
        inc bx
        cmp bx,4
        jb .p
        clc
        ret

; differ: the difference lines into diffl: where, then the block's registers (a block only).
differ: push word [bp_]
        push word [col]                 ; col and the byte after it, bp_ is restored after
        mov word [bp_],diffl
        mov si,s_d1
        call putz
        movzx eax,word [passes]
        call pdec
        cmp word [blk],0
        je .nb
        mov si,s_d2
        call putz
        movzx eax,word [blk]
        call pdec
.nb:    cmp byte [mode],0
        je .np
        mov si,s_d3
        call putz
        movzx eax,byte [plane]
        call pdec
.np:    mov si,s_d4
        call putz
        mov ax,[doff]
        call phex4
        mov si,s_d5
        call putz
        mov al,[dread]
        call phex2
        mov si,s_d6
        call putz
        mov al,[dwant]
        call phex2
        mov al,'h'
        call putc
        call crlf
        cmp word [blk],0
        je .x
        mov si,s_r1
        call putz
        movzx eax,byte [wm]
        call pdec
        mov si,s_r2
        call putz
        movzx eax,byte [wid]
        shl eax,3
        call pdec
        mov si,s_r3
        call putz
        mov al,[b_sr]
        call phex2
        mov si,s_r4
        call putz
        mov al,[b_sre]
        call phex2
        mov si,s_r5
        call putz
        mov al,[b_g3]
        call phex2
        mov si,s_r6
        call putz
        mov al,[b_bm]
        call phex2
        mov si,s_r7
        call putz
        mov al,[b_mm]
        call phex2
        call crlf
        mov si,s_r8
        call putz
        mov ax,[b_s]
        call phex4
        mov si,s_r9
        call putz
        mov ax,[b_d]
        call phex4
        mov si,s_r10
        call putz
        mov ax,[b_k]
        call phex4
        mov si,s_r11
        call putz
        movzx eax,word [b_n]
        call pdec
        call crlf
.x:     mov bx,[bp_]
        mov byte [bx],0
        pop word [col]
        pop word [bp_]
        ret

; ---------------------------------------------------------------------------------------------
; rnd: the next xorshift32 number (Marsaglia 2003: 13, 17, 5) -> EAX. Keeps the others.
rnd:    push edx
        mov eax,[seed]
        mov edx,eax
        shl edx,13
        xor eax,edx
        mov edx,eax
        shr edx,17
        xor eax,edx
        mov edx,eax
        shl edx,5
        xor eax,edx
        mov [seed],eax
        pop edx
        ret

; fillrnd: 64 KB of random dwords at ES:0000.
fillrnd:
        xor di,di
        mov cx,0x4000
.f:     call rnd
        stosd
        dec cx
        jnz .f
        ret

; tickrd: the BIOS tick count (0040:006Ch) -> EAX.
tickrd: push es
        push word 0x40
        pop es
        mov eax,[es:0x6C]
        pop es
        ret

; ---------------------------------------------------------------------------------------------
; Output. putc appends AL at [bp_] and counts the column; flush writes the buffer to stdout and
; commits it when [tofile] (else it holds it for the end, on the console the screen is the test's).
putc:   push bx
        mov bx,[bp_]
        mov [bx],al
        inc word [bp_]
        inc byte [col]
        pop bx
        ret
putc_far:                               ; AL with DS anywhere: the buffer is in CS
        push ds
        push cs
        pop ds
        call putc
        pop ds
        ret
putz:   lodsb                           ; the 0-terminated string at SI
        test al,al
        jz .x
        call putc
        jmp putz
.x:     ret
crlf:   mov al,13
        call putc
        mov al,10
        call putc
        mov byte [col],0
        ret
phex8:  push eax
        shr eax,16
        call phex4
        pop eax
phex4:  push ax
        mov al,ah
        call phex2
        pop ax
phex2:  push ax
        shr al,4
        call .n
        pop ax
.n:     push ax
        and al,0x0F
        cmp al,10
        jb .d
        add al,7
.d:     add al,'0'
        call putc
        pop ax
        ret
pdec:   push eax                        ; EAX unsigned, decimal
        push ebx
        push edx
        push cx
        mov ebx,10
        xor cx,cx
.d:     xor edx,edx
        div ebx
        push dx
        inc cx
        test eax,eax
        jnz .d
.p:     pop ax
        add al,'0'
        call putc
        dec cx
        jnz .p
        pop cx
        pop edx
        pop ebx
        pop eax
        ret
flush:  cmp byte [tofile],1
        jne .x
        pusha
        mov cx,[bp_]
        sub cx,obuf
        jz .e
        mov dx,obuf
        mov bx,1
        mov ah,0x40
        int 0x21
        mov bx,1
        mov ah,0x68                     ; commit: the log survives a hang in the next test
        int 0x21
.e:     mov word [bp_],obuf
        popa
.x:     ret

%include "romid.inc"

section .data
tests:  dw n_w8
        db 0,1,0,0
        dw n_w16
        db 0,2,0,0
        dw n_w32
        db 0,4,0,0
        dw n_xl
        db 1,1,1,0
        dw n_x32
        db 1,4,0,0
        dw n_p8
        db 2,1,0,0
        dw n_p16
        db 2,2,0,0
        dw n_p32
        db 2,4,0,0
        dw n_m2
        db 2,1,2,0
        dw n_m3
        db 2,1,3,0
n_w8    db '13h 8-bit writes',0
n_w16   db '13h 16-bit writes',0
n_w32   db '13h 32-bit writes',0
n_xl    db 'Mode X 8-bit latch copies, write mode 1',0
n_x32   db 'Mode X 32-bit writes, write mode 0',0
n_p8    db '12h 8-bit writes, write mode 0',0
n_p16   db '12h 16-bit writes, write mode 0',0
n_p32   db '12h 32-bit writes, write mode 0',0
n_m2    db '12h 8-bit writes, write mode 2',0
n_m3    db '12h 8-bit writes, write mode 3',0

s_title db 'WRSOAK ',VERSION,' - soak test of CPU writes to video memory',13,10,0
s_rom   db 'ROM ',0
s_crc   db ', CRC-32 ',0
s_seed  db 'Seed ',0
s_passes db ', ',0
s_pass2 db ' passes a test (/P)',0
s_mins  db ', ',0
s_mins2 db ' minutes in all (/T)',0
s_cat   db 'VGA  ',0
s_pass  db '  PASS',0
s_fail  db '  FAIL ',0
s_skip  db '  SKIP: stopped by Esc',0
s_cnt1  db '     ',0
s_cnt2  db ' passes, ',0
s_cnt3  db ' KB written',0
s_d1    db '     first difference: pass ',0
s_d2    db ' block ',0
s_d3    db ' plane ',0
s_d4    db ' offset ',0
s_d5    db 'h read ',0
s_d6    db 'h expected ',0
s_r1    db '     write mode ',0
s_r2    db ', ',0
s_r3    db '-bit, GR0=',0
s_r4    db ' GR1=',0
s_r5    db ' GR3=',0
s_r6    db ' GR8=',0
s_r7    db ' SR2=',0
s_r8    db '     source ',0
s_r9    db 'h, destination ',0
s_r10   db 'h, CPU data ',0
s_r11   db 'h, writes ',0
s_esc   db 'Stopped by Esc.',13,10,0
s_sum1  db 'Passed: ',0
s_sum2  db '  Failed: ',0
s_sum3  db '  Warnings: 0  Info: 0  Skipped: ',0
s_nomem db 'WRSOAK ',VERSION,': not enough memory (384 KB above the program)',13,10,'$'
s_bad   db 'WRSOAK ',VERSION,': bad option; WRSOAK /H for help',13,10,'$'
s_help  db 'WRSOAK ',VERSION,' - soak test of CPU writes to video memory',13,10
        db '  WRSOAK          ten minutes, one minute a test',13,10
        db '  WRSOAK /T n     n minutes in all (1-600), shared by the 10 tests',13,10
        db '  WRSOAK /P n     n passes of each test (1-9999)',13,10
        db '  WRSOAK /H       this help',13,10
        db 'Tests 13h 8/16/32-bit writes, Mode X latch copies and 32-bit writes, and 12h',13,10
        db 'write modes 0, 2 and 3, each byte checked. Esc stops. WRSOAK > SOAK.LOG keeps',13,10
        db 'the log. Exit 0 when nothing failed, 1 otherwise.',13,10,'$'

seed    dd 1                            ; the xorshift32 state: the same sequence every run
mins    dw 10
npass   dw 0
share   dd 0
tofile  db 0
stopped db 0
col     db 0
bp_     dw 0
npassd  dw 0
nfail   dw 0
nskip   dw 0

section .bss
pseg    resw 5                          ; planes 0-3, then the CPU data
rcrc    resd 1
tst     resw 1
mode    resb 1
wid     resb 1
wm      resb 1
gr5     resb 1
fails   resw 1
passes  resw 1
blk     resw 1
kbytes  resd 1
t0      resd 1
plane   resb 1
pmask   resb 1
cbyte   resb 1
lat     resb 4
doff    resw 1
dread   resb 1
dwant   resb 1
b_s     resw 1
b_d     resw 1
b_k     resw 1
b_n     resw 1
b_sr    resb 1
b_sre   resb 1
b_g3    resb 1
b_bm    resb 1
b_mm    resb 1
diffl   resb 400
obuf    resb 8192
