; PROFILER.COM - the board profile: the card's name and DRAM part as the tester types them, the chip,
; its strapping, memory and memory clock, as key=value lines for a program to read (DOS, 386+)
;
; Purpose
;   A user or community tester runs "PROFILER > CARDNAME.TXT" on the card as it is, usually with its
;   own (vendor) video BIOS, and attaches the file to an issue. The profile is what we decide a
;   board's memory size and type, memory clock and, for a board whose straps float, the strapped
;   registers from (issue #413, discussion and owner decisions of 17 December 2026); a per-board
;   build input (a boards/<name> profile next to the chip profiles) is to be read from it.
;   Informational, like DACDUMP and NEXTNAME: no PASS/FAIL lines. It only reads: the S3 locks, the
;   CRTC and sequencer indexes are put back as found, and the only BIOS calls are VBE 4F00h (no mode
;   set), the PCI BIOS reads and the keyboard.
;   What a vendor BIOS left is observed, never copied (fact-base/common/clean-room.md, open-
;   source rules: facts may be taken, a vendor's strings and sets of choices may not; owner, 17
;   December 2026). Format 2 and 3 print only what a build or a board decision uses (owner, 17
;   December 2026): no PCI IDs or chip ID registers beyond the chip code, no CR36, CR37, SR10 or SR11, and
;   nothing of the video ROM but whether it is ours:
;   - the chip, the memory type (CR36 bits 3-2) and size are facts of the board;
;   - CR68 is read whatever ROM ran, but a vendor BIOS may write it: its value is used only for a
;     board known to leave its straps floating (build.s3.trio64.hardcode_cr68 or cr68_timing, issues #435, #505);
;   - the memory clock (mclk.khz) is the clock that BIOS chose: one observation per board, next to the
;     DRAM part's data sheet and S3_MCLK /T; the PLL values themselves are not printed;
;   - nothing of a vendor ROM's content is printed: no text, no CRC and no byte sum;
;   - bios= says on the third line which ROM ran: the exception for PROFILER in AGENTS.md covers a
;     profile with bios=vendor alone, and a board's build input is made only from one with bios=ours
;     (issue #435).
;
; Questions (on stderr, answered at the keyboard through INT 16h; Enter alone gives "unknown")
;   Card name          the maker and model as printed on the card            -> card_name=
;   DRAM part number   as printed on the memory chips                        -> dram=
;   At most 40 printable characters each, no '='; Backspace deletes.
;   /N asks nothing: the card name is the rest of the command line after /N (RUNTESTS.BAT passes its
;   label), "unknown" when there is none, and dram=unknown.
;   The same rules apply to the name taken from the command line: at most 40 characters, '=' and
;   control characters left out, no leading or trailing blanks.
;
; Output format (format=3)
;   One "key=value" per line, CR LF, on stdout. Keys are lower case, with dots or '_'; a value runs
;   to the end of the line and has no '='. Register values are hex, two digits per byte, upper case,
;   no suffix ("D2"); counts and clocks are decimal (kHz, KB, bytes); "none" when the value is not
;   available. The first line names the tool and its version, the last is "end=1": a file without
;   it was cut short. A reader skips keys it does not know; a change that would make an old reader
;   misread a key gets a new format number. A key of one chip family is named for it,
;   <maker>.<family>.<name> (s3.trio64.cr68), so a profile of another family's card can carry its own
;   keys next to the shared ones (format 3, owner 18 December 2026).
;     profiler=<VERSION>      the tool version (version.inc)
;     format=3                this layout (format 2, PROFILER 1.2.3 builds before 18 December
;                             2026, had cr68= for s3.trio64.cr68=; format 1, PROFILER 1.2.2 and
;                             before, also had the PCI
;                             IDs, CR2D-CR30, CR6F, CR36, CR37, SR10/SR11 and the ROM's size, sum,
;                             CRC-32 and build line)
;     bios=ours               the video ROM at C000h: ours (it holds our build line, as rom.ours=1),
;                             vendor (an option ROM, AA55, without it) or none (no AA55)
;     date=2026-12-17         the DOS date the profile was taken (INT 21h AH=2Ah), YYYY-MM-DD
;     card_name=STB Powergraph 64   as typed, or given after /N; "unknown" when none was given
;     dram=V53C16258H50       as typed; "unknown" when none was given (Enter alone, or /N)
;     chip=765                the chip code (chipcode, chip.inc; NEXTNAME's archive code), NONE
;                             when no Trio64-family chip is found: then the lines up to mclk.khz
;                             are left out
;     s3.trio64.cr68=8D       CR68 as found: the strapping unless the BIOS wrote it; bits 3-0 the
;                             DRAM timing (POST-18: our POST writes no part of it; a board build
;                             may write bits 3-2, issue #435). With our standard ROM (no board
;                             build) its strapped bits are as read at power-on, so no power-on copy
;                             is kept (issue #436)
;     mem.kb=2048             video memory by VBE 4F00h (TotalMemory x 64 KB), "none" when 4F00h
;                             fails
;     mem.type=edo2           CR36 bits 3-2 by chip: fpm (fast page), edo (Trio32/64), edo1 (1-cycle
;                             EDO), edo2 (2-cycle EDO), sgram (Trio64V2/GX), reserved (T64-MEM-5,
;                             VP-MEM-3, V2-MEM-2)
;     mclk.khz=50113          the memory clock from SR10/SR11 (N, R, M):
;                             (14318 x (M + 2) / (N + 2)) >> R, the tools' integer formula (PLL-1,
;                             VALIDATE pllcalc, S3_MCLK)
;     rom.ours=1              1 when the video ROM (AA55 at C000:0000) holds our build line
;                             (romidtx, romid.inc), else 0
;     end=1
;
; Usage
;   PROFILER > CARD.TXT   the two questions, then the profile on stdout
;   PROFILER /N [name] > PROFILE.TXT   no questions: card_name= the rest of the line, dram=unknown
;   PROFILER /H, /?       this help
;   Exit code 0 when a chip was found, 1 when none was (no Trio64-family chip) or on an unknown
;   option. RUNTESTS.BAT runs "PROFILER /N <label> > PROFILE.TXT" first, so every results archive
;   holds the profile of the card and ROM that ran (issue #431).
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
        cmp al,'n'
        jne bad
        mov [tail],si                   ; /N: the card name is the rest of the line
        jmp run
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
        mov al,'3'
        stosb
        call nl
        KEY 'bios'
        call romkind
        mov si,t_none                   ; no AA55
        cmp byte [romsig],0
        je .bios
        mov si,t_vendor
        cmp byte [ours],0
        je .bios
        mov si,t_ours
.bios:  call cpy
        call nl
        call dateline
        KEY 'card_name'
        mov si,[tail]
        test si,si
        jz .ask
        call tailline                   ; /N: the rest of the command line, no questions
        KEY 'dram'
        mov si,t_unknown                ; not asked
        call cpy
        call nl
        jmp .chip
.ask:   mov si,s_askcard
        call askline
        KEY 'dram'
        mov si,s_askdram
        call askline
.chip:        call chipfind                   ; CF=1: [chip] = CHIP_NONE
        setc [code]
        KEY 'chip'
        call chipcode
        call cpy
        call nl
        cmp byte [chip],CHIP_NONE
        je .rom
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

; cr68 (the registers open, s3open); [cr36] for memlines.
reglines:
        mov al,0x36
        call rdcr
        mov [cr36],al
        KEY 's3.trio64.cr68'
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

; mem.kb, mem.type.
memlines:
        KEY 'mem.kb'
        mov eax,[memkb]
        test eax,eax
        jz .nv
        call decnl
        jmp .ty
.nv:    call none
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

; mclk.khz, from SR10 (N bits 4-0, R bits 6-5) and SR11 (M bits 6-0).
mclklines:
        mov al,0x10
        call rdsr
        mov cl,al
        mov al,0x11
        call rdsr
        mov ch,al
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

; romkind: [romsig] = 1 when C000:0000 holds AA55, [ours] = 1 when that ROM holds our build line
; (romidtx). Keeps DI; changes AX, BX, CX, DX, SI.
romkind:
        push ds
        push di
        mov ax,0xC000
        mov ds,ax
        xor bx,bx
        cmp word [0],0xAA55
        jne .r
        inc bh
        call romidtx                    ; BL = 1 for our build line
.r:     pop di
        pop ds
        mov [romsig],bh
        mov [ours],bl
        ret

; rom.ours, from romkind.
romlines:
        KEY 'rom.ours'
        mov al,'0'
        add al,[ours]
        stosb
        jmp nl

; dateline: "date=YYYY-MM-DD" and CR LF, the DOS date (INT 21h AH=2Ah). Changes AX, BX, CX, DX.
dateline:
        KEY 'date'
        mov ah,0x2A                     ; CX = year, DH = month, DL = day
        int 0x21
        mov ax,cx
        mov bl,100
        div bl                          ; AL = century, AH = year in it
        mov bl,ah
        call dd2
        mov al,bl
        call dd2
        mov al,'-'
        stosb
        mov al,dh
        call dd2
        mov al,'-'
        stosb
        mov al,dl
        call dd2
        jmp nl
; dd2: AL (0-99) as two decimal digits. Changes AX.
dd2:    aam                             ; AH = tens, AL = ones
        add ax,'00'
        xchg al,ah
        stosw
        ret

; tailline: the command line from SI to its CR -> [DI] by the rules of a typed answer (takec), then
; CR LF; "unknown" when nothing is left. Changes AX, BX, DX, SI.
tailline:
        mov bx,di                       ; the start of the value
.l:     lodsb
        cmp al,13
        je askline.t
        call takec
        jmp .l

; takec: AL -> [DI] when a value may hold it: 20h-7Eh but '=', no leading blank (BX = the value's
; start), at most ASKMAX characters. CF = 1 when it was taken. Changes DX.
takec:  cmp al,' '
        jb .no
        ja .c
        cmp di,bx                       ; no leading blank
        je .no
.c:     cmp al,0x7E
        ja .no
        cmp al,'='
        je .no
        mov dx,di
        sub dx,bx
        cmp dx,ASKMAX
        jae .no
        stosb
        stc
        ret
.no:    clc
        ret

; askline: the question at SI (ASCIZ) on stderr, then a line typed at the keyboard (INT 16h, so a
; redirected stdin cannot answer it) -> [DI], echoed on stderr, and CR LF; "unknown" when the line
; is empty. Printable characters only (20h-7Eh) but '=', at most ASKMAX, no leading or trailing blanks
; (takec); Backspace deletes, Enter ends. Changes AX, BX, CX, DX, SI.
ASKMAX  equ 40
askline:
        call errz
        mov bx,di                       ; the start of the value
.k:     xor ah,ah
        int 0x16
        cmp al,13
        je .e
        cmp al,8
        je .bs
        call takec
        jnc .k
        mov [echo],al
        mov si,echo
        call errz
        jmp .k
.bs:    cmp di,bx
        je .k
        dec di
        mov si,s_bs
        call errz
        jmp .k
.e:     mov si,t_crlf
        call errz
.t:     cmp di,bx                       ; no trailing blanks
        je .no
        cmp byte [di-1],' '
        jne .ok
        dec di
        jmp .t
.ok:    jmp nl
.no:    mov si,t_unknown
        call cpy
        jmp nl

; errz: the ASCIZ text at SI to stderr. Keeps every register.
errz:   pusha
        mov dx,si
.l:     lodsb
        or al,al
        jnz .l
        mov cx,si
        sub cx,dx
        dec cx
        mov bx,2
        mov ah,0x40
        int 0x21
        popa
        ret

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
t_unknown db 'unknown',0
t_ours  db 'ours',0
t_vendor db 'vendor',0
t_crlf  db 13,10,0
s_bs    db 8,' ',8,0
s_askcard db 'Card name (maker and model, as printed on the card; Enter if unknown): ',0
s_askdram db 'DRAM part number (printed on the memory chips; Enter if unknown): ',0
echo    db 0,0

s_ver   db VERSION,0
s_use   db 'PROFILER ',VERSION,' - the board profile as key=value lines',13,10
        db '  PROFILER > CARD.TXT   asks for the card name and DRAM part number, then writes them',13,10
        db '                        with the chip, CR68, memory and MCLK',13,10
        db '  PROFILER /N [name] > PROFILE.TXT   no questions: the card name as given, no DRAM part',13,10
        db '  PROFILER /H           this help',13,10
        db 'Reads only. Exit 0, 1 when no Trio64-family chip is found.',13,10,'$'

code    db 0                            ; the exit code
tail    dw 0                            ; /N: the card name in the command line, 0 without /N
memkb   dd 0
crport  dw 0
cridx   db 0
cr38    db 0
cr39    db 0
cr36    db 0
romsig  db 0
ours    db 0
sridx   db 0
sr08    db 0

section .bss
vbebuf  resb 512
obuf    resb 2048
