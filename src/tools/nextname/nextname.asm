; NEXTNAME.COM - the name of the next results archive in RESULTS, from the chip on the card (DOS, 386+)
;
; Purpose
;   RUNTESTS.BAT packs each test run into its own archive, RESULTS\<code>_<nnn>.ZIP, and never
;   overwrites an earlier one. NEXTNAME finds that name: the chip code from the card (chipfind,
;   chip.inc), and nnn one more than the highest number already in RESULTS for that code (001 when
;   there is none). It writes the name to ZIPNAME.BAT as "set ZIPNAME=RESULTS\764P_004.ZIP", which
;   RUNTESTS runs with CALL (a .COM program cannot set its caller's environment; and the batch file
;   has another name than this program, as DOS runs NEXTNAME.COM before a NEXTNAME.BAT).
;   An old ZIPNAME.BAT is deleted first, so a failed NEXTNAME leaves none behind.
;   /R is RUNTESTS' gate, as WRENCH's (issue #502): the run is only for our ROM, so with /R NEXTNAME
;   names nothing unless the video ROM at C000h is ours: AA55h at C000:0000 and the build line of
;   our sign-on, "Build reinVGA-<version>-<sha>", in the image (romidtx, romid.inc, as PROFILER's
;   rom.ours). Nothing of any other ROM is printed. Without /R the ROM is not looked at.
;
; Chip codes: chipcode in chip.inc (764X, 764P, 764, 765, 775, 785, 755, 732, 767, 3D, 3D2X, NONE).
;
; Usage
;   NEXTNAME          the tool version, the chip, then the name; writes ZIPNAME.BAT
;   NEXTNAME /R       the same, only when the video ROM is ours (RUNTESTS)
;   NEXTNAME /H, /?   this help
;   Exit code 0 when ZIPNAME.BAT was written; 1 when RESULTS already holds <code>_999.ZIP, when
;   ZIPNAME.BAT cannot be written, or on an unknown option; 2 with /R when the ROM is not ours
;   (no ZIPNAME.BAT). Only files named exactly
;   <code>_<three digits>.ZIP count; RESULTS itself is not made here (RUNTESTS makes it).
;
; Emulator test: t_nextname in src/emu/tests.py: the first name (001), the next after the highest
;   (with names that do not count beside them), the code of the modelled chip and CR2F, a stale
;   ZIPNAME.BAT deleted, 999 refused with exit 1, ZIPNAME.BAT committed (AH=68h) and closed;
;   /R names the same with our ROM and refuses with exit 2 (no ZIPNAME.BAT) a ROM without our
;   build line or without AA55h, which NEXTNAME without /R still names.
;
bits 16
org 0x100
cpu 386
%include "version.inc"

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
        cmp al,'r'
        jne bad
        mov byte [needrom],1
        jmp .op
bad:    mov si,s_use                    ; an unknown option: the help, exit 1
        call puts
        mov al,1
        jmp quit

help:   mov si,s_use
        call puts
        xor al,al
        jmp quit

run:    mov si,s_title
        call puts
        mov ah,0x41                     ; an old ZIPNAME.BAT must not name an old archive
        mov dx,s_bat
        int 0x21                        ; CF when there is none: nothing to do
        cmp byte [needrom],0
        je .any
        call romours                    ; CF=1: not our ROM
        jnc .any
        mov si,s_notours
        call puts
        mov al,2
        jmp quit
.any:        mov ah,0x1A                     ; the DTA here, away from the command tail at 80h
        mov dx,dta
        int 0x21
        call chipfind                   ; CF=1: [chip] = CHIP_NONE, the code is NONE
        call chipcode
        mov [codep],si
        mov si,s_chip                   ; "chip: <name> (CR2F xxh), code <code>"
        call puts
        call chipname
        mov ah,9
        int 0x21
        cmp byte [chip],CHIP_NONE
        je .nocr
        mov di,s_cr2fh
        mov al,[chipcr2f]
        call phex
        mov si,s_cr2f
        call puts
.nocr:  mov si,s_code
        call puts
        mov si,[codep]
        call puts
        mov si,s_crlf
        call puts

        mov di,pattern                  ; RESULTS\<code>_*.ZIP
        mov si,s_dir
        call cpy
        mov si,[codep]
        call cpy
        mov [codeend],di                ; the name part after RESULTS\ is <code>_nnn.ZIP
        mov si,s_wild
        call cpy
        mov byte [di],0
        sub di,pattern
        add di,2                        ; "_*.ZIP" is 6 long, "_nnn.ZIP" 8
        sub di,s_dirlen
        mov [namelen],di
        xor bp,bp                       ; the highest number found
        mov ah,0x4E
        xor cx,cx                       ; normal files
        mov dx,pattern
        int 0x21
.find:  jc .found
        call numof
        jc .next
        cmp ax,bp
        jbe .next
        mov bp,ax
.next:  mov ah,0x4F
        int 0x21
        jmp .find

.found: inc bp
        cmp bp,999
        ja full
        mov di,[codeend]                ; pattern -> RESULTS\<code>_nnn.ZIP
        mov al,'_'
        stosb
        mov ax,bp
        mov bl,100
        div bl                          ; AL = hundreds, AH = tens and units
        add al,'0'
        stosb
        mov al,ah
        aam                             ; AH = tens, AL = units
        add ax,'00'
        xchg al,ah
        stosw
        mov si,s_zip
        call cpy
        mov ax,0x0A0D
        stosw
        mov [lineend],di

        mov ah,0x3C                     ; ZIPNAME.BAT: "set ZIPNAME=RESULTS\..." CR LF
        xor cx,cx
        mov dx,s_bat
        int 0x21
        jc nowrite
        mov bx,ax
        mov ah,0x40
        mov dx,s_set
        mov cx,[lineend]
        sub cx,dx
        int 0x21
        jc .close
        cmp ax,cx
        jne .close
        mov ah,0x68                     ; commit, then close
        int 0x21
        mov ah,0x3E
        int 0x21
        jc nowrite
        mov si,s_next                   ; "next: RESULTS\...ZIP, in ZIPNAME.BAT"
        call puts
        mov si,[lineend]
        mov byte [si-2],0
        mov si,pattern
        call puts
        mov si,s_inbat
        call puts
        xor al,al
        jmp quit
.close: mov ah,0x3E                     ; a short write: close, delete, report
        int 0x21
        mov ah,0x41
        mov dx,s_bat
        int 0x21
nowrite:
        mov si,s_nowr
        call puts
        mov al,1
        jmp quit

full:   mov si,s_full1
        call puts
        mov si,[codep]
        call puts
        mov si,s_full2
        call puts
        mov al,1

; quit: commit stdout, reset the disk and end with exit code AL.
quit:   push ax
        mov bx,1
        mov ah,0x68
        int 0x21
        mov ah,0x0D
        int 0x21
        pop ax
        mov ah,0x4C
        int 0x21

; romours: CF=0 when the video ROM at C000h is ours: AA55h at C000:0000 and our build line
; (romidtx); CF=1 otherwise. Changes AX, BX, CX, DX, SI, DI.
romours:
        push ds
        mov ax,0xC000
        mov ds,ax
        xor bl,bl
        cmp word [0],0xAA55
        jne .r
        call romidtx                    ; BL = 1 for our build line
.r:     pop ds
        cmp bl,1                        ; CF=1 when BL = 0
        ret

; numof: the find result in the DTA -> AX = its number and CF=0 when the name is exactly
; <code>_nnn.ZIP ([namelen] long, three digits); CF=1 otherwise. The name may carry a path (only
; the part after the last backslash counts). Changes BX, CX, DX, SI.
numof:  mov si,dta+0x1E
        mov bx,si                       ; the start of the name
.s:     lodsb
        cmp al,'\'
        jne .n
        mov bx,si
.n:     or al,al
        jnz .s
        sub si,bx
        dec si                          ; the name's length
        cmp si,[namelen]
        jne .bad
        mov si,[namelen]
        lea si,[bx+si-7]                ; the first digit
        xor ax,ax
        mov cx,3
.d:     movzx dx,byte [si]
        sub dl,'0'
        cmp dl,9
        ja .bad
        imul ax,ax,10
        add ax,dx
        inc si
        loop .d
        cmp dword [si],'.ZIP'
        jne .bad
        clc
        ret
.bad:   stc
        ret

; puts: the ASCIZ string at SI to stdout (AH=40h, so "> file" gets it). Keeps BX, DI, BP.
puts:   push bx
        mov dx,si
.l:     lodsb
        or al,al
        jnz .l
        mov cx,si
        sub cx,dx
        dec cx
        mov bx,1
        mov ah,0x40
        int 0x21
        pop bx
        ret

; cpy: the ASCIZ string at SI -> [DI], without its 0; DI after it. Keeps CX, DX.
cpy:    lodsb
        or al,al
        jz .e
        stosb
        jmp cpy
.e:     ret

; phex: AL -> two upper-case hex digits at [DI], DI += 2.
phex:   push ax
        shr al,4
        call .nib
        pop ax
        and al,0x0F
.nib:   cmp al,10
        jb .d
        add al,7
.d:     add al,'0'
        stosb
        ret

%include "chip.inc"
%include "romid.inc"

s_title db 'NEXTNAME ',VERSION,13,10,0
s_chip  db 'chip: ',0
s_cr2f  db ' (CR2F '
s_cr2fh db '00h)',0
s_code  db ', code ',0
s_crlf  db 13,10,0
s_dir   db 'RESULTS\',0
s_dirlen equ $-s_dir-1
s_wild  db '_*.ZIP',0
s_zip   db '.ZIP',0
s_bat   db 'ZIPNAME.BAT',0
s_next  db 'next: ',0
s_inbat db ', in ZIPNAME.BAT',13,10,0
s_nowr  db 'NEXTNAME: ZIPNAME.BAT could not be written',13,10,0
s_full1 db 'NEXTNAME: RESULTS already holds ',0
s_notours db 'NEXTNAME: the video ROM at C000h is not the reinVGA ROM (no "Build reinVGA-" line);',13,10
        db 'the test run is only for it',13,10,0
s_full2 db '_999.ZIP; move the archives out first',13,10,0
s_use   db 'NEXTNAME ',VERSION,' - the name of the next results archive, RESULTS\<code>_<nnn>.ZIP',13,10
        db '  NEXTNAME      finds the chip and the highest <nnn> for it in RESULTS, then writes',13,10
        db '                ZIPNAME.BAT: set ZIPNAME=RESULTS\<code>_<nnn+1>.ZIP (001 when none)',13,10
        db '  NEXTNAME /R   the same, only when the video ROM at C000h is ours (RUNTESTS)',13,10
        db '  NEXTNAME /H   this help',13,10
        db 'Codes: 764X (Trio64, CR2F 20h), 764P (CR2F 02h), 764, 765, 775, 785 (V2/GX),',13,10
        db '       755 (PCI 8900h), 732, 767, 3D, 3D2X, NONE (no chip found).',13,10
        db 'Exit 0 when ZIPNAME.BAT was written, 1 otherwise (999 reached, a write error),',13,10
        db '2 with /R when the ROM is not ours.',13,10,0

needrom db 0
codep   dw 0
codeend dw 0
namelen dw 0
lineend dw 0
dta     times 64 db 0
s_set   db 'set ZIPNAME='
pattern times 40 db 0
