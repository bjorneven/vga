; VGAREGS.COM - register snapshot of a Trio64-family card (Trio32, Trio64, Trio64V+, Trio64V2) for comparing states (DOS)
;
; Purpose
;   Appends the registers a BIOS or a display driver programs to VGAREGS.TXT, in the same text format
;   as VGAREGSW.EXE writes from the Windows 9x desktop, so two states can be compared: after POST and
;   after a mode set, before and after a program, or what a driver left behind. Among them the memory
;   clock (SR10/SR11), the clocks, FIFO and memory arbitration (CR54, CR60, CR90-CR93), linear
;   addressing (CR58-CR5A, CR6D), CR87 and SR15. Runs on any VGA; it changes nothing and leaves every
;   index and lock as it was. It only reads and prints: it compares nothing and expects nothing.
;   On a card without a Trio64-family chip (chipfind finds none) it reads the standard VGA registers
;   only, SR00-SR04, CR00-CR18 and GR00-GR08, and writes no lock register: SR08, CR38 and CR39 may mean
;   something else on another chip (#269).
;
; Usage
;   VGAREGS [label]        append one snapshot with the label (up to 60 characters) to VGAREGS.TXT
;   VGAREGS /M [label]     the same, and on a Trio64V+ the Streams Processor registers MM8180-MM81FC
;                          through the new MMIO (below; issue #314). It sets VESA mode 101h for the
;                          reads and mode 03h after them, so the screen is cleared
;   VGAREGS /N [label]     the Streams Processor registers as a display driver left them (issue #313): no
;                          mode set, no lock and no CR53/CR58 written for them; for a windowed DOS box
;                          on the Windows 9x desktop while the driver has an overlay on (below)
;   VGAREGS /H, /?, /HELP  parameter list
;   The snapshot is committed (INT 21h AH=68h) and the disk reset (AH=0Dh) before VGAREGS exits.
;   Useful places: plain DOS after boot; after "Restart in MS-DOS mode" or exiting Windows (what the
;   Windows display driver left); in a full-screen and a windowed DOS box (Windows may show virtual
;   values there when its driver traps the VGA ports of DOS boxes). Exit code 0 = written, 1 = error.
;
; What is read
;   MISC (3CCh), FEAT (3CAh), PEL mask (3C6h), BIOS video mode (0040:0049), VBE mode (4F03h), BIOS tick
;   SR00-SR1F   with SR08 = 06h for the extended ones, SR08 restored (no Trio64-family card: SR00-SR04)
;   CR00-CRFF   (no Trio64-family card: CR00-CR18) with CR38 = 48h and CR39 = A5h, both restored; CR45, CR4A and CR4B are not read (a read
;               moves the hardware cursor colour stack) and show as "--", as do CRC5, CRCA and CRCB (the
;               same registers on the Trio32/Trio64, which decode CRTC index bits 6-0 only, #74).
;               On a Trio64V+ CR6F and CREF are not read either ("--"): on the STB Powergraph 64 a
;               CR6F read sets CR38 = CR39 = 10h until the next POST, which no restore undoes, and
;               VGAREGS must leave the card as found (issue #267)
;   GR00-GR08
;   PCI configuration 00h-3Fh of the card (the S3 device chipfind finds, src/tools/common/chip.inc),
;   read through the PCI BIOS (INT 1Ah B10Ah)
;   MM8180-MM81FC, the Streams Processor registers, with /M on a Trio64V+ only: the 22 the data book
;               lists (V+ table A-6); the 10 offsets between them print "--------" and are not read.
;               Through the new MMIO, the way the display driver reaches them: at BAR0 + 01000000h +
;               offset (V+ 15.3.2, table 15-2, the little-endian half), each register copied as two
;               words by INT 15h AH=87h, which a memory manager such as EMM386 carries out for a
;               program in V86 mode. For the copies VESA mode 101h (4F02h 8101h: the enhanced functions
;               on, the video memory kept), CR53 bits 4-3 = 01b (new MMIO) and CR58 bit 4 = 1 (linear
;               addressing), the chip's PCI power-on state; then CR58 and CR53 as found and mode 03h by
;               AH=00h. Our mode sets write no MM81xx register, so the values are those found. Why not
;               the Trio64-type window (CR53 bits 4-3 = 10b, A8000h + offset, V+ 15.3.1), on the STB
;               Powergraph 64 (6 December 2026): in mode 03h the first read of MM8180 hung the machine
;               (after a good read of MMFF20); in mode 101h 16-bit reads repeated the low word in the
;               high word and byte reads gave wrong low bytes, while the new MMIO gave the data book's
;               power-on values. Issue #314: what POST, a mode set or a driver leaves there. Only in
;               plain DOS. In Trio64-compatible mode (CR6F bit 0 = 1, not read here, #267) the chip
;               has no Streams Processor and the values mean nothing
;               With /N instead (issue #313) the same copies without the mode sets and without CR53 and
;               CR58 (mmskeep): the registers as the Windows display driver holds them, read from a
;               windowed DOS box while its new MMIO and linear addressing are on (CR53 = 08h, CR58 =
;               11h on the STB Powergraph 64 under the Windows 98 driver, VGAREGSW). In such a box
;               Windows may show virtual VGA registers, so CR2F may not name the Trio64V+: /N reads on
;               a Trio64V+ or on any PCI 8811h that chipfind could not classify. Whether Windows 98
;               carries out INT 15h AH=87h for a DOS box is not known yet; a failed copy shows as
;               ", error xx", MMIO that is off as ", no answer"
;   MMFF00, the LPB mode register (V+ 22), with /M or /N after MM8180-MM81FC by the same kind of copy
;               (issue #424): bit 0 = 1 the LPB on; "--------" when not read
;   The attribute controller is not read: reading AR00-0F needs the palette address source bit
;   cleared, which blanks the screen, and it touches the 3C0h flip-flop a driver may be using.
;   The 3C4h, 3CEh and 3D4h index registers are put back.
;
; Format of one snapshot (hex, upper case; lines end in CR LF, an empty line ends the snapshot)
;   VGAREGS <version> [<label>] DOS
;   MISC=mm FEAT=ff PEL=pp MODE=bb VBE=vvvv TICK=tttttttt
;                                                      MODE: 0040:0049; VBE: BX of 4F03h, "----" when
;                                                      4F03h does not return 004Fh; TICK: 0040:006C
;   (VGAREGSW: "VGAREGSW <version> [<label>] Win32", then "MISC=mm FEAT=ff PEL=pp TICK=tttttttt"
;   with the Windows tick count in ms, no MODE and no VBE)
;   SR00: 16 bytes, SR10: 16 bytes                     SR08 as found; "--" for registers not read
;   CR00: 16 bytes ... CRF0: 16 bytes                  CR38 and CR39 as found; "--" for registers not read
;   GR00: GR00 to GR08, 9 bytes
;   PCI00: 16 dwords, configuration 00h-3Ch            " n/a" when no Trio64-family card is found
;   MMSRC: new MMIO <address> by INT 15h AH=87h        /M on a Trio64V+ only, /N (", as found" follows
;                                                      the address with /N; ", error xx" when a copy
;                                                      failed: AH of INT 15h; ", no answer (MM81EC
;                                                      FFFFFFFFh)" when every copy worked but nothing
;                                                      answered, every MM81xx then "--------", #316),
;                                                      then
;   MM8180: 8 dwords, MM81A0, MM81C0, MM81E0 likewise  (VGAREGSW never writes them)
;   MMFF00: 1 dword                                    the LPB mode register, after them (#424)
;   ENGINE: GP_STAT=gggg SUBSYS_STAT=ssss SR09=nn      VGAREGSW /E only (issue #342); " n/a" without a
;                                                      Trio64-family card, " closed (CR40 bit 0 = 0),
;                                                      not read" with the engine registers closed
;   BEE8RD: 0=.. 1=.. 2=.. 3=.. 4=.. A=.. E=.. 9AE8=.. 42E8=.. 46E8=.. D=..   (4 hex digits each) the
;                                                      READ_SEL reads, or " not read, the engine busy
;                                                      (GP_STAT=gggg after 1000 reads)
bits 16
org 0x100
cpu 386
%include "version.inc"

start:  cld
        mov si,0x81                     ; command line: /H or a label
.sk:    lodsb
        cmp al,' '
        je .sk
        cmp al,9
        je .sk
        dec si
        cmp al,'/'
        jne .lab
        mov al,[si+1]
        or al,0x20
        cmp al,'h'
        je help
        cmp al,'?'
        je help
        mov ah,1
        cmp al,'m'                      ; /M: the Streams Processor registers too (#314)
        je .opt
        mov ah,2
        cmp al,'n'                      ; /N: the same as a driver left them, no mode set (#313)
        jne .lab
.opt:   mov [mflag],ah
        add si,2
        jmp .sk
.lab:   mov di,label                    ; copy the label up to CR, 60 characters
        mov cx,60
.lc:    lodsb
        cmp al,13
        je .ld
        stosb
        loop .lc
.ld:    mov byte [di],0
        cmp byte [mflag],0              ; /M: say so before the snapshot, with the registers as found
        je .sn
        mov dx,s_rdmm
        mov ah,9
        int 0x21
.sn:    mov di,obuf
        call snapshot
        ; append to VGAREGS.TXT
        mov ax,0x3D01                   ; open for writing
        mov dx,fname
        int 0x21
        jnc .op
        mov ah,0x3C                     ; or create it
        xor cx,cx
        mov dx,fname
        int 0x21
        jc ferr
.op:    mov bx,ax
        mov ax,0x4202                   ; to the end
        xor cx,cx
        xor dx,dx
        int 0x21
        mov cx,di
        sub cx,obuf
        mov dx,obuf
        mov ah,0x40
        int 0x21
        jc ferr
        mov ah,0x68                     ; commit VGAREGS.TXT
        int 0x21
        mov ah,0x3E
        int 0x21
        mov ah,0x0D                     ; SMARTDRV
        int 0x21
        mov dx,s_ok
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21
ferr:   mov dx,s_ferr
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
help:   mov dx,s_use
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21

; Snapshot into DS:DI (advanced). Keeps the indexes and the S3 lock registers as found. Without a
; Trio64-family card ([chip] = CHIP_NONE) it reads SR00-SR04, CR00-CR18 and GR00-GR08 only and writes
; no lock register (#269).
snapshot:
        mov si,s_head
        call str
        mov si,label
        call str
        mov si,s_dos
        call str
        mov si,s_misc                   ; MISC FEAT PEL MODE VBE TICK
        call str
        mov dx,0x3CC
        in al,dx
        mov [misc],al
        ; CRTC port from MISC bit 0; the indexes are saved before the INT 10h AX=4F03h below, which
        ; may move them (a BIOS may leave the CRTC index changed)
        mov word [crtc],0x3B4
        test byte [misc],1
        jz .c
        mov word [crtc],0x3D4
.c:     mov dx,0x3C4
        in al,dx
        mov [sri],al
        mov dx,0x3CE
        in al,dx
        mov [gri],al
        mov dx,[crtc]
        in al,dx
        mov [cri],al
        mov al,[misc]
        call hex2
        mov si,s_feat
        call str
        mov dx,0x3CA
        in al,dx
        call hex2
        mov si,s_pel
        call str
        mov dx,0x3C6
        in al,dx
        call hex2
        mov si,s_mode
        call str
        push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x449]
        mov ebx,[es:0x46C]
        pop es
        call hex2
        mov si,s_vbe
        call str
        push bx
        push di
        mov ax,0x4F03
        int 0x10
        mov dx,bx
        pop di
        pop bx
        cmp ax,0x004F
        jne .nv
        mov ax,dx
        call hex4
        jmp .tk
.nv:    mov si,s_dash4
        call str
.tk:    mov si,s_tick
        call str
        mov eax,ebx
        call hex8
        call crlf
        call chipfind                   ; [chip]: CR6F is skipped on the Trio64V+ (#267); PCI below
        cmp byte [chip],CHIP_NONE       ; another card: no S3 lock is touched, standard registers only
        je .sr0
        ; save the locks
        mov al,0x38
        call rdcr
        mov [cr38],ah
        mov al,0x39
        call rdcr
        mov [cr39],ah
        mov dx,0x3C4
        mov al,0x08
        out dx,al
        inc dx
        in al,dx
        mov [sr08],al
        mov al,0x06                     ; unlock
        out dx,al
        mov dx,[crtc]
        mov ax,0x4838
        out dx,ax
        mov ax,0xA539
        out dx,ax
        ; SR00-SR1F
.sr0:   xor bl,bl
.sr:    test bl,15
        jnz .sr1
        mov si,s_sr
        call str
        mov al,bl
        call hex2
        mov al,':'
        stosb
.sr1:   mov al,' '
        stosb
        cmp bl,0x04                     ; SR00-SR04: every VGA
        jbe .srd
        cmp byte [chip],CHIP_NONE
        je .srs
.srd:   mov dx,0x3C4
        mov al,bl
        out dx,al
        inc dx
        in al,dx
        cmp bl,0x08
        jne .sr2
        mov al,[sr08]                   ; SR08 as found, not our unlock value
.sr2:   call hex2
        jmp .sr4
.srs:   mov ax,'--'
        stosw
.sr4:   inc bl
        test bl,15
        jnz .sr3
        call crlf
.sr3:   cmp bl,0x20
        jb .sr
        ; CR00-CRFF
        xor bl,bl
.cr:    test bl,15
        jnz .cr1
        mov si,s_cr
        call str
        mov al,bl
        call hex2
        mov al,':'
        stosb
.cr1:   mov al,' '
        stosb
        cmp bl,0x18                     ; CR00-CR18: every VGA
        jbe .crd
        cmp byte [chip],CHIP_NONE
        je .skp
        mov al,bl                       ; CR80-CRFF are CR00-CR7F on the Trio32/Trio64 (#74)
        and al,0x7F
        cmp al,0x45
        je .skp
        cmp al,0x4A
        je .skp
        cmp al,0x4B
        je .skp
        cmp al,0x6F                     ; CR6F on a Trio64V+: a read sets CR38/CR39 = 10h until POST (#267)
        jne .crd
        cmp byte [chip],CHIP_T64VP
        je .skp
.crd:   mov al,bl
        call rdcr
        mov al,ah
        cmp bl,0x38
        jne .cr2
        mov al,[cr38]
.cr2:   cmp bl,0x39
        jne .cr3
        mov al,[cr39]
.cr3:   call hex2
        jmp .cr4
.skp:   mov ax,'--'
        stosw
.cr4:   inc bl
        test bl,15
        jnz .cr5
        call crlf
.cr5:   or bl,bl
        jnz .cr
        ; GR00-GR08
        mov si,s_gr
        call str
        xor bl,bl
.gr:    mov al,' '
        stosb
        mov dx,0x3CE
        mov al,bl
        out dx,al
        inc dx
        in al,dx
        call hex2
        inc bl
        cmp bl,9
        jb .gr
        call crlf
        call streams                    ; Trio64V+: MM8180-MM81FC into mmsbuf, still unlocked (#314)
        ; restore locks (only unlocked on a Trio64-family card) and indexes
        cmp byte [chip],CHIP_NONE
        je .ri
        mov dx,[crtc]
        mov al,0x39
        mov ah,[cr39]
        out dx,ax
        mov al,0x38
        mov ah,[cr38]
        out dx,ax
        mov dx,0x3C4
        mov al,0x08
        mov ah,[sr08]
        out dx,ax
.ri:    mov dx,[crtc]
        mov al,[cri]
        out dx,al
        mov dx,0x3C4
        mov al,[sri]
        out dx,al
        mov dx,0x3CE
        mov al,[gri]
        out dx,al
        ; PCI configuration of the card (5333:8901, 8811 or 8814, src/tools/common/chip.inc)
        mov si,s_pci
        call str
        cmp byte [chip],CHIP_NONE       ; chipfind ran at the start of the snapshot
        je .np
        mov bx,[chipbx]
        xor si,si
.pc:    mov al,' '
        stosb
        push di
        mov di,si
        mov ax,0xB10A
        int 0x1A
        pop di
        mov eax,ecx
        call hex8
        add si,4
        cmp si,0x40
        jb .pc
        jmp .pe
.np:    mov si,s_na
        call str
.pe:    call crlf
        cmp byte [mmok],0               ; MM8180-MM81FC, read by streams
        je .ne
        mov si,s_mmsrc                  ; MMSRC: where they were read
        call str
        mov eax,[mmsbase]
        add eax,0x8180
        call hex8
        mov si,s_i15
        call str
        cmp byte [mflag],2              ; /N: no mode set, CR53 and CR58 as found
        jne .sf
        mov si,s_asf
        call str
.sf:    cmp byte [mmserr],0
        je .se
        mov si,s_i15e
        call str
        mov al,[mmserr]
        call hex2
.se:    cmp byte [mmsnone],0            ; every copy worked, nothing answered (#316)
        je .sc
        mov si,s_none
        call str
.sc:    call crlf
        mov si,mmsbuf
        mov bl,0x80
.ml:    push si
        mov si,s_mm
        call str
        pop si
        mov al,bl
        call hex2
        mov al,':'
        stosb
        mov cx,8
.md:    mov al,' '
        stosb
        push si
        sub si,mmsbuf
        shr si,2
        cmp byte [mmshave+si],0         ; not a register of the data book: not read
        pop si
        je .mn
        mov eax,[si]
        call hex8
        jmp .mx
.mn:    push si
        mov si,s_mmno
        call str
        pop si
.mx:    add si,4
        loop .md
        call crlf
        add bl,0x20                     ; 80h, A0h, C0h, E0h, then 00h ends
        jnz .ml
        mov si,s_mmlpb                  ; MMFF00, the LPB mode register (#424)
        call str
        mov si,s_mmno
        cmp byte [mmslpbok],0
        je .lp
        mov eax,[mmslpb]
        call hex8
        jmp .lc
.lp:    call str
.lc:    call crlf
.ne:    call crlf
        ret

; streams - with /M on a Trio64V+, the Streams Processor registers of the data book (mmstab: 22 of
; the 32 dwords from MM8180 to MM81FC, V+ table A-6) into mmsbuf, [mmshave] = 1 for each, [mmok] =
; 1: VESA mode 101h, the copies (mmsread, src/tools/common/streams.inc), mode 03h; [mmshave] all 0
; when nothing answered ([mmsnone], #316), so no failed read prints as a value. With /N the copies
; only, CR53 and CR58 untouched ([mmskeep]), on a Trio64V+ or an unclassified PCI 8811h (virtual
; registers in a DOS box, #313). The header says why the new MMIO and not the Trio64-type window.
; Called by snapshot after its reads, while the S3 registers are unlocked, before it puts the locks
; and the indexes back. Keeps DI.
streams:
        cmp byte [mflag],0
        je .x
        cmp byte [chip],CHIP_T64VP
        je .v
        cmp byte [mflag],2              ; /N: an 8811h chipfind could not classify as well
        jne .x
        cmp byte [chip],CHIP_NONE
        jne .x
        cmp word [chipdev],0x8811
        jne .x
.v:     push di
        cmp byte [mflag],2              ; /N: no mode set
        je .n
        mov ax,0x4F02                   ; VESA mode 101h, memory kept: the enhanced functions on
        mov bx,0x8101
        int 0x10
        call unlockx                    ; a mode set leaves the locks as found; open them again
.n:     mov al,[mflag]                  ; /N (2): CR53 and CR58 as found ([mmskeep] = 1)
        shr al,1
        mov [mmskeep],al
        call mmsread                    ; streams.inc
        mov byte [mmok],1
        cmp byte [mmsnone],0            ; nothing answered: no register values (#316)
        je .t
        mov di,mmshave                  ; DI is restored below
        mov cx,32
        xor al,al
        rep stosb
        mov [mmslpbok],al
.t:     cmp byte [mflag],2
        je .p
        mov ax,0x0003                   ; back to text
        int 0x10
        call unlockx
.p:     pop di
.x:     ret

; unlockx - CR38 = 48h, CR39 = A5h, SR08 = 06h again after the mode sets of streams (snapshot
; puts the values it found back at its end). Keeps all registers but the flags.
unlockx:
        push ax
        push dx
        mov dx,[crtc]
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

rdcr:   mov dx,[crtc]                   ; CR index AL -> AH (index register left at AL)
        out dx,al
        inc dx
        in al,dx
        mov ah,al
        ret

str:    lodsb                           ; copy the 0-terminated string at SI to DI
        or al,al
        jz .e
        stosb
        jmp str
.e:     ret
crlf:   mov ax,0x0A0D
        stosw
        ret
hex8:   push eax
        shr eax,16
        call hex4
        pop eax
hex4:   push ax
        mov al,ah
        call hex2
        pop ax
hex2:   push ax
        shr al,4
        call .n
        pop ax
        push ax
        and al,15
        call .n
        pop ax
        ret
.n:     add al,'0'
        cmp al,'9'
        jbe .o
        add al,7
.o:     stosb
        ret

fname   db 'VGAREGS.TXT',0
s_head  db 'VGAREGS ',VERSION,' [',0
s_dos   db '] DOS',13,10,0
s_misc  db 'MISC=',0
s_feat  db ' FEAT=',0
s_pel   db ' PEL=',0
s_mode  db ' MODE=',0
s_vbe   db ' VBE=',0
s_tick  db ' TICK=',0
s_dash4 db '----',0
s_sr    db 'SR',0
s_cr    db 'CR',0
s_gr    db 'GR00:',0
%include "chip.inc"
%include "streams.inc"
s_pci   db 'PCI00:',0
s_na    db ' n/a',0
s_mm    db 'MM81',0
s_mmno  db '--------',0
s_mmlpb db 'MMFF00: ',0
s_mmsrc db 'MMSRC: new MMIO ',0
s_i15   db ' by INT 15h AH=87h',0
s_i15e  db ', error ',0
s_asf   db ', as found',0
s_none  db ', no answer (MM81EC FFFFFFFFh)',0
s_rdmm  db 'VGAREGS ',VERSION,': reading MM8180-MM81FC',13,10,'$'
s_ok    db 'VGAREGS ',VERSION,': snapshot appended to VGAREGS.TXT',13,10,'$'
s_ferr  db 'VGAREGS ',VERSION,': cannot write VGAREGS.TXT',13,10,'$'
s_use   db 'VGAREGS ',VERSION,' - Trio64-family register snapshot, appended to VGAREGS.TXT',13,10
        db '  VGAREGS [label]      one snapshot with an optional label (up to 60 characters)',13,10
        db '  VGAREGS /M [label]   the same, with the Trio64V+ Streams Processor registers',13,10
        db '                       (new MMIO, INT 15h AH=87h; sets mode 101h, then mode 03h)',13,10
        db '  VGAREGS /N [label]   the same registers as the display driver left them: no mode',13,10
        db '                       set (for a windowed DOS box on the Windows desktop)',13,10
        db '  VGAREGS /H, /?, /HELP  this help',13,10
        db 'For the Windows 9x desktop use VGAREGSW.EXE (same format).',13,10,'$'
misc    db 0
sri     db 0
gri     db 0
cri     db 0
cr38    db 0
cr39    db 0
sr08    db 0
crtc    dw 0x3D4
mflag   db 0
mmok    db 0
label   times 62 db 0
obuf:
