; streams.inc - the Trio64V+ Streams Processor registers MM8180-MM81FC and the LPB mode register
; MMFF00, read through the new MMIO by INT 15h AH=87h (issues #314, #424): VGAREGS /M and S3TESTS
; group 765.
;
; The data book lists 22 of the 32 dwords from MM8180 to MM81FC (V+ table A-6, section 21); the
; other 10 are not registers and are not read. The new MMIO puts them at BAR0 + 01000000h + offset
; (V+ 15.3.2, table 15-2, the little-endian half), the way the display driver reaches them. A
; real-mode program cannot address that, so each register is copied as two words by INT 15h AH=87h,
; which a memory manager such as EMM386 carries out for a program in V86 mode. Why not the
; Trio64-type window (CR53 bits 4-3 = 10b, A8000h + offset, V+ 15.3.1): on the STB Powergraph 64
; (6 December 2026) the first read of MM8180 in mode 03h hung the machine (after a good read of
; MMFF20); in mode 101h 16-bit reads repeated the low word in the high word and byte reads gave
; wrong low bytes, while the new MMIO gave the data book's power-on values. The reads need the
; enhanced functions on (a VESA mode such as 101h, which sets 4AE8h bit 0); the callers set one.
; In Trio64-compatible mode (CR6F bit 0 = 1, which a tool does not read, #267) the chip has no
; Streams Processor and the values mean nothing.
; Needs chip.inc ([chipbx]).

; mmsread - on a Trio64V+ in a mode with the enhanced functions on, with the S3 registers unlocked:
; the registers of mmstab into mmsbuf (one dword per offset from 8180h, 32 in all), [mmshave] = 1 for
; each one read; after them MMFF00 (V+ 22, the LPB mode register, power-on 00000000h; bit 0 = 1 the
; LPB on) into [mmslpb], [mmslpbok] = 1 when read (#424: whether the LPB a driver turned on is still
; on after a warm boot). For the copies CR53 bits 4-3 = 01b (new MMIO) and CR58 bit 4 = 1 (linear
; addressing), the chip's PCI power-on state (POST-50 (a), (b)); then both as found. With [mmskeep]
; = 1 neither is read or written: the registers are read as a display driver left them (VGAREGS /N
; in a Windows DOS box, issue #313), with whatever MMIO it has on. Out: [mmsbase]
; = BAR0 + 01000000h; [mmserr] = AH of a failed copy (FFh when the call gave none; the registers
; after it are not read), 0 when every copy worked; [mmsnone] = 1 when every copy worked but MM81EC
; read FFFFFFFFh: nothing answered at the address (issue #316), and mmsbuf holds no register values;
; CF set in both cases. Why MM81EC: its bits 4-0 = 11111b is a FIFO allocation the data book
; reserves ("must not be programmed", V+ 21-13; power-on 00003000h), so it is no register value. On
; the STB Powergraph 64 after "Restart in MS-DOS mode" from Windows 98 (7 December 2026) every copy
; reported success and every register read FFFFFFFFh. Keeps DI and BP.
mmsread:
        push di
        mov di,mmshave                  ; nothing read yet
        mov cx,32
        xor al,al
.z:     mov [di],al
        inc di
        loop .z
        mov [mmslpbok],al
        mov byte [mmserr],0
        mov byte [mmsnone],0
        mov bx,[chipbx]                 ; BAR0, PCI configuration 10h
        mov di,0x10
        mov ax,0xB10A
        int 0x1A
        and ecx,0xFFFFFFF0
        add ecx,0x01000000
        mov [mmsbase],ecx
        cmp byte [mmskeep],0            ; /N: CR53 and CR58 as found, not touched
        jne .rd
        mov dx,0x3D4
        mov al,0x53
        out dx,al
        inc dx
        in al,dx
        mov [mmscr53],al
        dec dx
        mov al,0x58
        out dx,al
        inc dx
        in al,dx
        mov [mmscr58],al
        dec dx
        mov ah,[mmscr53]
        and ah,0xE7                     ; bits 4-3 = 01b: the new MMIO
        or ah,0x08
        mov al,0x53
        out dx,ax
        mov ah,[mmscr58]
        or ah,0x10                      ; linear addressing on
        mov al,0x58
        out dx,ax
.rd:    mov si,mmstab
.r:     lodsw
        or ax,ax
        jz .lpb
        mov bx,ax
        xor edx,edx                     ; destination: its dword in mmsbuf, physical
        mov dx,ds
        shl edx,4
        movzx ecx,bx
        sub ecx,0x8180
        add ecx,mmsbuf
        add edx,ecx
        movzx eax,bx                    ; source: BAR0 + 01000000h + offset
        add eax,[mmsbase]
        mov cx,2
        push si
        push bx
        call mmsxfer
        pop bx
        pop si
        jc .e
        sub bx,0x8180
        shr bx,2
        mov byte [mmshave+bx],1
        jmp .r
.lpb:   xor edx,edx                     ; MMFF00 into mmslpb
        mov dx,ds
        shl edx,4
        add edx,mmslpb
        mov eax,0xFF00
        add eax,[mmsbase]
        mov cx,2
        call mmsxfer
        jc .e
        mov byte [mmslpbok],1
        jmp .d
.e:     or ah,ah                        ; the status; FFh when the call gave none
        jnz .es
        mov ah,0xFF
.es:    mov [mmserr],ah
.d:     cmp byte [mmskeep],0
        jne .dk
        mov dx,0x3D4
        mov ah,[mmscr58]
        mov al,0x58
        out dx,ax
        mov ah,[mmscr53]
        mov al,0x53
        out dx,ax
.dk:    pop di
        cmp byte [mmserr],0
        jne .f                          ; a copy failed
        cmp dword [mmsbuf+0x81EC-0x8180],0xFFFFFFFF
        jne .k                          ; every copy worked, so MM81EC was read
        mov byte [mmsnone],1            ; FIFO allocation 11111b: nothing answered (#316)
.f:     stc
        ret
.k:     clc
        ret

; mmsxfer - INT 15h AH=87h block move of CX words from physical EAX to physical EDX (as VALIDATE's).
; The source and destination descriptors take bases bits 23-0 at +2 and bits 31-24 at +7. Out:
; CF, AH the status. Clobbers AX, CX, DX, DI, the high words of EAX and EDX.
mmsxfer:
        push si
        push es
        push ds
        pop es
        mov di,mmsgdt
        push cx
        push eax
        mov cx,24
        xor ax,ax
        rep stosw
        pop eax
        pop cx
        mov word [mmsgdt+0x10],0xFFFF
        mov [mmsgdt+0x12],ax
        ror eax,16
        mov [mmsgdt+0x14],al
        mov byte [mmsgdt+0x15],0x93
        mov [mmsgdt+0x17],ah
        mov word [mmsgdt+0x18],0xFFFF
        mov [mmsgdt+0x1A],dx
        ror edx,16
        mov [mmsgdt+0x1C],dl
        mov byte [mmsgdt+0x1D],0x93
        mov [mmsgdt+0x1F],dh
        mov si,mmsgdt
        mov ah,0x87
        int 0x15
        pop es
        pop si
        ret

; the Streams Processor registers of the data book (V+ table A-6), 0 ends
mmstab   dw 0x8180,0x8184,0x8190,0x8194,0x8198,0x81A0
        dw 0x81C0,0x81C4,0x81C8,0x81CC,0x81D0,0x81D4,0x81D8,0x81DC
        dw 0x81E0,0x81E4,0x81E8,0x81EC,0x81F0,0x81F4,0x81F8,0x81FC,0
mmserr   db 0
mmskeep  db 0                           ; 1: CR53 and CR58 not touched (VGAREGS /N)
mmsnone  db 0
mmscr53  db 0
mmscr58  db 0
align 4
mmsbase  dd 0
mmsbuf   times 32 dd 0
mmslpb   dd 0                           ; MMFF00
mmslpbok db 0
mmshave  times 32 db 0
mmsgdt   times 48 db 0
