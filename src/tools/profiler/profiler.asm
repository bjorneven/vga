; PROFILER.COM - the board profile: the chip, its strapping, memory, memory clock and video ROM, as
; key=value lines for a program to read (DOS, 386+)
;
; Purpose
;   A community tester runs "PROFILER > CARDNAME.TXT" and attaches the file to an issue; a later
;   per-board build input (a boards/<name> profile next to the chip profiles) is read from it
;   (issue #413, discussion of 17 December 2026). Informational, like DACDUMP and NEXTNAME: no
;   PASS/FAIL lines. It only reads: the S3 locks, the CRTC and sequencer indexes are put back as
;   found, and the only BIOS calls are VBE 4F00h (no mode set) and the PCI BIOS reads. A profile
;   counts only from a run with our ROM on the card (rom.ours=1; the clean-room rule of AGENTS.md:
;   never a profile with the board's own BIOS).
;
; Output format (format=1)
;   One "key=value" per line, CR LF, on stdout. Keys are lower case, with dots; a value runs to the
;   end of the line and has no '='. Register values are hex, two digits per byte, upper case, no
;   suffix ("D2"); counts and clocks are decimal (kHz, KB, bytes); "none" when the value is not
;   available. The first line names the tool and its version, the last is "end=1": a file without
;   it was cut short. A reader skips keys it does not know; a change that would make an old reader
;   misread a key gets a new format number.
;     profiler=<VERSION>      the tool version (version.inc)
;     format=1                this layout
;     chip=765                the chip code (chipcode, chip.inc; NEXTNAME's archive code), NONE
;                             when no Trio64-family chip is found: then the lines up to mclk.khz
;                             are left out
;     chip.name=Trio64V+      the chip's name (chipname)
;     pci.bdf=00:09.0         bus:device.function (hex) of the card
;     pci.id=5333:8811        vendor:device, configuration register 00h
;     pci.rev=40              revision ID, register 08h
;     pci.subsys=0000:0000    subsystem vendor:subsystem ID, register 2Ch (0 on chips before the
;                             Trio64V2, which have no subsystem ID register)
;     cr2d= cr2e= cr2f= cr30= the chip ID registers (chipidregs)
;     cr6f=                   CR6F on the Trio64V2 (DX/GX strap, bit 0); "none" on the others: on
;                             the Trio64V+ a read sets CR38 = CR39 = 10h until the next POST (#267)
;     cr36=                   CR36 as found: bits 7-5 the memory size POST wrote (T64-MEM-5:
;                             written after reset), bits 4-0 the strapping
;     cr36.boot=none          CR36 as read at power-on, before POST wrote bits 7-5: "none" until
;                             the ROM keeps it (issue #436)
;     cr37=                   CR37 as found: the strapping (our POST never writes it)
;     cr68=                   CR68 as found: the strapping; bits 3-0 the DRAM timing (POST-18: POST
;                             writes no part of it)
;     mem.kb=2048             video memory by VBE 4F00h (TotalMemory x 64 KB), "none" when 4F00h
;                             fails
;     mem.cr36.kb=2048        the size code in CR36 bits 7-5 (T64-MEM-5; UV-MEM-1 on the Trio64UV+),
;                             "reserved" for a reserved code
;     mem.type=edo2           CR36 bits 3-2 by chip: fpm (fast page), edo (Trio32/64), edo1 (1-cycle
;                             EDO), edo2 (2-cycle EDO), sgram (Trio64V2/GX), reserved (T64-MEM-5,
;                             VP-MEM-3, V2-MEM-2)
;     sr10= sr11=             the MCLK PLL as found (what POST loaded)
;     mclk.n= mclk.r= mclk.m= its N (SR10 bits 4-0), R (bits 6-5) and M (SR11 bits 6-0), decimal
;     mclk.khz=50113          (14318 x (M + 2) / (N + 2)) >> R, the tools' integer formula (PLL-1,
;                             VALIDATE pllcalc, S3_MCLK)
;     rom.sig=AA55            the word at C000:0000 (AA55 is an option ROM, PCI 2.3 6.3.1)
;     rom.size=32768          bytes, from its header (byte 2 x 512); with rom.sum, rom.crc, rom.id
;                             "none" when rom.sig is not AA55
;     rom.sum=00              the byte sum over that size (00 for a valid ROM)
;     rom.crc=1A2B3C4D        the CRC-32 over that size, as zip (romcrc, romid.inc; VALIDATE /V's
;                             D:ENV CRC=)
;     rom.id=reinVGA-0.9.26-1a2b3c4d   the build line of our ROM, else the ROM's first run of 12
;                             printable characters (romidtx; VALIDATE /V's D:ENV VROMID=)
;     rom.ours=1              1 when rom.id is our ROM's build line
;     end=1
;
; Usage
;   PROFILER > CARD.TXT   the profile, on stdout
;   PROFILER /H, /?       this help
;   Exit code 0 when a chip was found, 1 when none was (no Trio64-family chip) or on an unknown
;   option. Not part of RUNTESTS.BAT.
;
; Emulator test: t_profiler in src/emu/tests_tool_misc.py.
;
bits 16
org 0x100
cpu 386
%include "version.inc"

; KEY 'name': appends "name=" to the output at DI.
%macro KEY 1
        call putkey
        db %1,'=',0
%endmacro

start:  cld
        mov si,0x81
.op:    lodsb
        cmp al,13
        je run
        cmp al,' '
        je .op
        cmp al,9
        je .op
        cmp al,'/'
        je .sw
        cmp al,'-'
        jne bad
.sw:    lodsb
        or al,0x20
        cmp al,'h'
        je help
        cmp al,'?'
        je help
bad:    mov byte [code],1               ; an unknown option: the help, exit 1
help:   mov dx,s_use
        mov ah,9
        int 0x21
        jmp quit

run:    mov di,obuf
        KEY 'profiler'
        mov si,s_ver
        call cpy
        call nl
        KEY 'format'
        mov al,'1'
        stosb
        call nl
        call chipfind                   ; CF=1: [chip] = CHIP_NONE
        setc [code]
        KEY 'chip'
        call chipcode
        call cpy
        call nl
        cmp byte [chip],CHIP_NONE
        je .rom
        call pcilines
        call vbemem                     ; before s3open: a BIOS call may lock the S3 registers again
        call s3open
        call reglines
        call memlines
        call mclklines
        call s3close
.rom:   call romlines
        KEY 'end'
        mov al,'1'
        stosb
        call nl
        mov ah,0x40                     ; one write to stdout, so "> file" gets it all
        mov bx,1
        mov cx,di
        sub cx,obuf
        mov dx,obuf
        int 0x21

; quit: commit stdout, reset the disk and end with exit code [code].
quit:   mov bx,1
        mov ah,0x68
        int 0x21
        mov ah,0x0D
        int 0x21
        mov al,[code]
        mov ah,0x4C
        int 0x21

; ---------------------------------------------------------------------------
; the lines; each appends at DI

; chip.name, pci.bdf, pci.id, pci.rev, pci.subsys.
pcilines:
        KEY 'chip.name'
        call chipname
        mov si,dx
.n:     lodsb
        cmp al,'$'
        je .ne
        stosb
        jmp .n
.ne:    call nl
        KEY 'pci.bdf'                   ; BH bus, BL device (bits 7-3) and function (bits 2-0)
        mov bx,[chipbx]
        mov al,bh
        call hex2
        mov al,':'
        stosb
        mov al,bl
        shr al,3
        call hex2
        mov al,'.'
        stosb
        mov al,bl
        and al,7
        add al,'0'
        stosb
        call nl
        KEY 'pci.id'
        mov ax,0x00
        call pcidw
        call pair
        KEY 'pci.rev'
        mov al,[chiprev]
        call hex2
        call nl
        KEY 'pci.subsys'
        mov ax,0x2C
        call pcidw
        ; fall through
; pair: ECX -> "llll:hhhh" (low word first: vendor:device) and CR LF.
pair:   mov ax,cx
        call hex4
        mov al,':'
        stosb
        shr ecx,16
        mov ax,cx
        call hex4
        jmp nl

; pcidw: AX = configuration register -> ECX, the dword there (INT 1Ah B10Ah). 0 when the call fails.
; Keeps DI.
pcidw:  push di
        mov di,ax
        mov bx,[chipbx]
        mov ax,0xB10A
        int 0x1A
        jnc .r
        xor ecx,ecx
.r:     pop di
        ret

; cr2d-cr30, cr6f, cr36, cr36.boot, cr37, cr68 (the registers open, s3open).
reglines:
        KEY 'cr2d'
        mov al,[chipcr2d]
        call hexnl
        KEY 'cr2e'
        mov al,[chipcr2e]
        call hexnl
        KEY 'cr2f'
        mov al,[chipcr2f]
        call hexnl
        KEY 'cr30'
        mov al,[chipcr30]
        call hexnl
        KEY 'cr6f'
        cmp byte [chip],CHIP_T64V2      ; read by chipidregs on the Trio64V2 only (#267)
        je .v2
        call none
        jmp .cr36
.v2:    mov al,[chipcr6f]
        call hexnl
.cr36:  KEY 'cr36'
        mov al,0x36
        call rdcr
        mov [cr36],al
        call hexnl
        KEY 'cr36.boot'
        call none
        KEY 'cr37'
        mov al,0x37
        call rdcr
        call hexnl
        KEY 'cr68'
        mov al,0x68
        call rdcr
        jmp hexnl

; vbemem: [memkb] = the video memory by VBE 4F00h (TotalMemory, 64 KB blocks, in KB), 0 when the
; call fails. Changes EAX, BX, CX, DX, SI.
vbemem: mov dword [memkb],0
        push di
        mov di,vbebuf
        mov dword [di],'VBE2'           ; a VBE 2.0 caller (VBE 2.0, 4F00h)
        mov ax,0x4F00
        int 0x10
        pop di
        cmp ax,0x004F
        jne .r
        cmp dword [vbebuf],'VESA'
        jne .r
        movzx eax,word [vbebuf+0x12]
        shl eax,6
        mov [memkb],eax
.r:     ret

; mem.kb, mem.cr36.kb, mem.type.
memlines:
        KEY 'mem.kb'
        mov eax,[memkb]
        test eax,eax
        jz .nv
        call decnl
        jmp .sz
.nv:    call none
.sz:    KEY 'mem.cr36.kb'
        movzx bx,byte [cr36]
        shr bx,5                        ; bits 7-5
        add bx,bx
        mov ax,[szkb+bx]
        cmp byte [chip],CHIP_T64UVP
        jne .kb
        mov ax,[uvkb+bx]
.kb:    test ax,ax
        jz .res
        movzx eax,ax
        call decnl
        jmp .ty
.res:   mov si,t_res
        call cpy
        call nl
.ty:    KEY 'mem.type'
        movzx bx,byte [cr36]
        shr bx,2
        and bx,3                        ; bits 3-2
        add bx,bx
        mov si,typev2                   ; Trio64V2, UV+, Trio3D: V2-MEM-2
        cmp byte [chip],CHIP_T64VP
        jne .t64
        mov si,typevp                   ; VP-MEM-3
.t64:   cmp byte [chip],CHIP_T64
        je .t3
        cmp byte [chip],CHIP_T32
        jne .tt
.t3:    mov si,type64                   ; T64-MEM-5
.tt:    mov si,[si+bx]
        call cpy
        jmp nl

; sr10, sr11, mclk.n, mclk.r, mclk.m, mclk.khz.
mclklines:
        KEY 'sr10'
        mov al,0x10
        call rdsr
        mov cl,al
        call hexnl
        KEY 'sr11'
        mov al,0x11
        call rdsr
        mov ch,al
        call hexnl
        KEY 'mclk.n'
        movzx eax,cl
        and al,0x1F
        call decnl
        KEY 'mclk.r'
        movzx eax,cl
        shr al,5
        and al,3
        call decnl
        KEY 'mclk.m'
        movzx eax,ch
        and al,0x7F
        call decnl
        KEY 'mclk.khz'
        movzx eax,ch                    ; 14318 x (M + 2) / (N + 2), then >> R
        and al,0x7F
        add eax,2
        imul eax,eax,14318
        movzx ebx,cl
        and bl,0x1F
        add ebx,2
        xor edx,edx
        div ebx
        shr cl,5
        and cl,3
        shr eax,cl
        jmp decnl

; rom.sig, rom.size, rom.sum, rom.crc, rom.id, rom.ours, from the video ROM at C000h.
romlines:
        push ds
        mov ax,0xC000
        mov ds,ax
        KEY 'rom.sig'
        mov ax,[0]
        call hex4
        call nl
        cmp word [0],0xAA55
        je .rom
        mov si,k_noroms                 ; rom.size= to rom.id=, each "none"
.k:     cmp byte [cs:si],0
        je .no
        call putkz
        call none
        jmp .k
.no:    pop ds
        KEY 'rom.ours'
        mov al,'0'
        stosb
        jmp nl
.rom:   KEY 'rom.size'
        movzx eax,byte [2]
        shl eax,9
        call decnl
        KEY 'rom.sum'
        movzx ecx,byte [2]
        shl ecx,9
        xor si,si
        xor al,al
        jecxz .se
.s:     add al,[si]
        inc si
        dec ecx
        jnz .s
.se:    call hexnl
        KEY 'rom.crc'
        call romcrc
        push eax
        shr eax,16
        call hex4
        pop eax
        call hex4
        call nl
        KEY 'rom.id'
        push di
        call romidtx                    ; SI, CX = the text, BL = 1 for our build line
        pop di
        test cx,cx
        jnz .id
        pop ds
        call none
        jmp .ours
.id:    rep movsb
        pop ds
        call nl
.ours:  KEY 'rom.ours'
        mov al,'0'
        add al,bl
        stosb
        jmp nl

; ---------------------------------------------------------------------------
; the S3 registers

; s3open: the CRTC port, its index, CR38, CR39, the sequencer index and SR08 kept, then CR30-CR3F,
; CR40-CRFF, CR36, CR37, CR68 and the extended SR opened (CR38 = 48h, CR39 = A5h, SR08 = 06h;
; T64-REG-1). Changes AX, DX.
s3open: mov dx,0x3CC
        in al,dx
        mov dx,0x3B4
        test al,1
        jz .c
        mov dx,0x3D4
.c:     mov [crport],dx
        in al,dx
        mov [cridx],al
        mov al,0x38
        call rdcr
        mov [cr38],al
        mov al,0x39
        call rdcr
        mov [cr39],al
        mov ax,0x4838
        out dx,ax
        mov ax,0xA539
        out dx,ax
        mov dx,0x3C4
        in al,dx
        mov [sridx],al
        mov al,0x08
        call rdsr
        mov [sr08],al
        mov ax,0x0608
        out dx,ax
        ret

; s3close: SR08, the sequencer index, CR39, CR38 and the CRTC index back as s3open found them.
; Changes AX, DX.
s3close:
        mov dx,0x3C4
        mov al,0x08
        mov ah,[sr08]
        out dx,ax
        mov al,[sridx]
        out dx,al
        mov dx,[crport]
        mov al,0x39
        mov ah,[cr39]
        out dx,ax
        mov al,0x38
        mov ah,[cr38]
        out dx,ax
        mov al,[cridx]
        out dx,al
        ret

; rdcr: AL = CRTC index -> AL = the register, DX = the CRTC index port. Keeps the other registers.
rdcr:   mov dx,[crport]
        out dx,al
        inc dx
        in al,dx
        dec dx
        ret

; rdsr: AL = sequencer index -> AL = the register, DX = 3C4h. Keeps the other registers.
rdsr:   mov dx,0x3C4
        out dx,al
        inc dx
        in al,dx
        dec dx
        ret

; ---------------------------------------------------------------------------
; output helpers: each appends at DI (ES = CS) and moves DI on

; putkey: the zero-terminated key after the call (KEY) -> [DI]; returns after it. Keeps the other
; registers.
putkey: push bp
        mov bp,sp
        push si
        mov si,[bp+2]
        call putkz
        mov [bp+2],si
        pop si
        pop bp
        ret

; putkz: the zero-terminated text at CS:SI -> [DI]; SI past its 0. Keeps the other registers.
putkz:  push ax
.l:     mov al,[cs:si]
        inc si
        or al,al
        jz .e
        stosb
        jmp .l
.e:     pop ax
        ret

; cpy: the ASCIZ text at DS:SI -> [DI], without its 0. Keeps the other registers but SI.
cpy:    push ax
.l:     lodsb
        or al,al
        jz .e
        stosb
        jmp .l
.e:     pop ax
        ret

; none: "none" and CR LF. hexnl: AL as hex and CR LF. decnl: EAX in decimal and CR LF.
none:   push si
        mov si,t_none
        call putkz
        pop si
        jmp nl
hexnl:  call hex2
        jmp nl
decnl:  call dec32
nl:     push ax
        mov ax,0x0A0D
        stosw
        pop ax
        ret

; hex4: AX as four hex digits; hex2: AL as two. Keep every register.
hex4:   push ax
        mov al,ah
        call hex2
        pop ax
hex2:   push ax
        shr al,4
        call .nib
        pop ax
        push ax
        and al,0x0F
        call .nib
        pop ax
        ret
.nib:   cmp al,10
        jb .d
        add al,'A'-10
        jmp .p
.d:     add al,'0'
.p:     stosb
        ret

; dec32: EAX in decimal. Keeps every register.
dec32:  push eax
        push ecx
        push edx
        push ebx
        xor cx,cx
        mov ebx,10
.a:     xor edx,edx
        div ebx
        push dx
        inc cx
        test eax,eax
        jnz .a
.b:     pop ax
        add al,'0'
        stosb
        dec cx
        jnz .b
        pop ebx
        pop edx
        pop ecx
        pop eax
        ret

%include "chip.inc"
%include "romid.inc"

; CR36 bits 7-5 -> KB, 0 reserved: T64-MEM-5 (4 MB Trio64 only, 0.5 MB Trio32 only; the Trio64V+
; and Trio64V2 take the same codes), UV-MEM-1 on the Trio64UV+.
szkb    dw 4096, 0, 0, 0, 2048, 0, 1024, 512
uvkb    dw 0, 0, 0, 0, 2048, 1536, 1024, 512
; CR36 bits 3-2 -> the type
type64  dw t_res, t_res, t_edo, t_fpm           ; Trio32, Trio64 (T64-MEM-5)
typevp  dw t_edo1, t_res, t_edo2, t_fpm         ; Trio64V+ (VP-MEM-3)
typev2  dw t_edo1, t_sgram, t_edo2, t_fpm       ; Trio64V2 (V2-MEM-2), UV+, Trio3D
t_res   db 'reserved',0
t_edo   db 'edo',0
t_edo1  db 'edo1',0
t_edo2  db 'edo2',0
t_fpm   db 'fpm',0
t_sgram db 'sgram',0
t_none  db 'none',0
k_noroms db 'rom.size=',0,'rom.sum=',0,'rom.crc=',0,'rom.id=',0,0

s_ver   db VERSION,0
s_use   db 'PROFILER ',VERSION,' - the board profile as key=value lines',13,10
        db '  PROFILER > CARD.TXT   the chip, PCI IDs, CR36/CR37/CR68, memory, MCLK and video ROM',13,10
        db '  PROFILER /H           this help',13,10
        db 'Reads only. Exit 0, 1 when no Trio64-family chip is found.',13,10,'$'

code    db 0                            ; the exit code
memkb   dd 0
crport  dw 0
cridx   db 0
cr38    db 0
cr39    db 0
cr36    db 0
sridx   db 0
sr08    db 0

section .bss
vbebuf  resb 512
obuf    resb 2048
