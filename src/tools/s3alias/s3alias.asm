; S3ALIAS.COM - mode number alias TSR for Pinball Illusions' S3 driver, through VBE 4F02h
;
; Purpose
;   Pinball Illusions' S3 driver sets its 640x480 screen in 256 colours with INT 10h AH=00h AL=49h and
;   its 800x600 screen in 256 colours with AL=4Bh (black-box observation of the game; RBIL INTERRUP.A
;   table 00010 lists 4Bh as 800x600 graphics at A000h on the Diamond Stealth64 Video 2xx1). These are
;   OEM mode numbers (00h-FFh, RBIL table 00083): a BIOS may give them other modes or none, and then
;   the game gets a wrong picture. S3ALIAS sets the two screens through the VESA modes instead, whose
;   numbers the VBE standard fixes: 101h = 640x480x256 and 103h = 800x600x256 (RBIL table 00083).
;   It uses no BIOS's own mode numbering, so it works with any VBE BIOS. It is a TSR and not part of a
;   ROM because giving 49h and 4Bh these modes in a ROM would change what that BIOS's own numbers do
;   (project design choice).
;
; Ported from the cleanroom export 9e824e4 (issue #502); tools.md "S3ALIAS".
;
; Where it installs (owner, 21 December 2026): only where it does something. Before installing it
;   reads the PCI ID of the display card, the first VGA-class device the PCI BIOS finds (INT 1Ah
;   AX=B103h, class 030000h, index 0; AX=B10Ah, configuration dword 0). A card whose vendor is not
;   S3 (5333h), or no PCI BIOS or VGA device, is refused (exit 1): the game's S3 driver needs an S3
;   card. On PCI 5333:8811h, the Trio32, Trio64 and Trio64V+ (chip-rules T64-ID-1, VP-ID-1), it
;   ends early without installing (exit 0): our ROM for them sets 49h and 4Bh itself as VESA 101h
;   and 103h (spec C S3M-2, vga/vbe/vesamodes.inc), so the TSR has nothing to do there.
;
; Usage
;   S3ALIAS              install (before starting the game); stays resident, about 300 bytes; only on
;                        an S3 card other than PCI 5333:8811h (above)
;   S3ALIAS /U           unload it again
;   S3ALIAS /H, /?, /HELP  parameter list
;   A second install is refused while S3ALIAS is resident. Unloading only works while S3ALIAS is the
;   last program that hooked INT 10h; otherwise it says so and stays resident (unload the later TSR
;   first, or reboot). Exit code 0 = done, or not needed on PCI 5333:8811h; 1 = refused (another
;   vendor, no PCI BIOS, already installed) or a bad argument.
;
; What it does and the expected outcome
;   INT 10h AH=00h with AL = 49h becomes AX=4F02h BX=0101h, AL = 4Bh becomes AX=4F02h BX=0103h. Bit 7
;   of AL (do not clear video memory, IBM) becomes bit 15 of BX (preserve display memory, VBE; RBIL
;   table 04082). On success (AX = 004Fh, VBE status) the caller gets every register back as it passed
;   it, AX included (AH=00h has no defined return in the IBM BIOS; project design choice). When 4F02h
;   fails (no VBE BIOS, or the mode is not supported), the original AH=00h call goes to the BIOS
;   unchanged, as without S3ALIAS. Every other call goes to the BIOS unchanged.
;   Expect: "S3ALIAS <version>: installed ..." at install and "S3ALIAS <version>: unloaded" with /U; Pinball
;   Illusions shows its tables in 640x480 and 800x600 with correct colours; after the game's mode set,
;   AX=4F03h returns BX = 0101h or 0103h. Run VALIDATE without S3ALIAS: it checks the BIOS's own
;   AH=00h modes, and with S3ALIAS resident 49h and 4Bh are not the BIOS's own.
;
; How a resident copy is found
;   The INT 10h vector must point to offset isr in a segment that holds the signature at offset sig.
;   That segment is the resident copy's PSP; /U puts its saved INT 10h vector back and frees it.
bits 16
org 0x100
%include "version.inc"
start:  jmp init
old10   dd 0
sig     db 'S3ALIAS2'           ; identifies a resident copy (see the header); 2 = the VBE version
SIGLEN  equ 8
; resident INT 10h handler
isr:    or ah,ah
        jnz .chain
        push ax
        and al,0x7F
        cmp al,0x49
        je .m49
        cmp al,0x4B
        je .m4b
        pop ax
.chain: jmp far [cs:old10]
.m49:   push bx
        mov bx,0x0101           ; VESA 640x480x256
        jmp .set
.m4b:   push bx
        mov bx,0x0103           ; VESA 800x600x256
.set:   push bp
        mov bp,sp               ; [bp+2] = caller's BX, [bp+4] = caller's AX
        test byte [bp+4],0x80
        jz .clr
        or bh,0x80              ; AL bit 7 (keep video memory) -> BX bit 15
.clr:   mov ax,0x4F02
        pushf
        call far [cs:old10]
        cmp ax,0x004F
        pop bp
        pop bx
        pop ax                  ; the caller's AX, also when 4F02h failed
        jne .chain              ; failed: the original AH=00h call, as without S3ALIAS
        iret
resend:                         ; everything from here is freed after installation

; ---------------- command line ----------------
init:   mov si,0x81
.p:     lodsb
        cmp al,13
        je install
        cmp al,' '
        je .p
        cmp al,9
        je .p
        cmp al,'/'
        je .sw
        cmp al,'-'
        jne bad
.sw:    lodsb
        or al,0x20
        mov ah,al
.sk:    mov al,[si]             ; skip the rest of the switch word (/help)
        cmp al,' '
        je .sd
        cmp al,13
        je .sd
        cmp al,'/'
        je .sd
        inc si
        jmp .sk
.sd:    cmp ah,'u'
        je unload
        cmp ah,'h'
        je help
        cmp ah,'?'
        je help
bad:    mov dx,s_bad
        mov ah,9
        int 0x21
        mov dx,s_use
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
help:   mov dx,s_use
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21

; ---------------- resident copy? -> ZF=1 and ES = its segment ----------------
findres:
        mov ax,0x3510
        int 0x21
        cmp bx,isr
        jne .r
        mov si,sig
        mov di,sig
        mov cx,SIGLEN
        repe cmpsb              ; DS:SI = our signature, ES:DI = the same offset in the hook's segment
.r:     ret

; ---------------- install ----------------
install:
        call cardchk            ; returns only for an S3 card that needs it
        call findres
        jne .go
        mov dx,s_twice
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
.go:    mov ax,0x3510           ; hook INT 10h
        int 0x21
        mov [old10],bx
        mov [old10+2],es
        mov dx,isr
        mov ax,0x2510
        int 0x21
        mov es,[0x2C]           ; free the environment copy, the resident part does not need it
        mov ah,0x49
        int 0x21
        mov word [0x2C],0
        mov dx,s_inst
        mov ah,9
        int 0x21
        mov dx,resend+15        ; keep PSP + handler, in paragraphs
        shr dx,4
        mov ax,0x3100
        int 0x21

; ---------------- the card: S3, and not 8811h -> returns; else ends the program ----------------
cardchk:
        mov ax,0xB101           ; PCI BIOS present: EDX = 'PCI '
        xor edi,edi
        int 0x1A
        jc .nopci
        cmp edx,0x20494350
        jne .nopci
        mov ax,0xB103           ; the first VGA-class device: base class 03h, sub-class 00h, interface 00h
        mov ecx,0x00030000
        xor si,si
        int 0x1A
        jc .nopci
        mov ax,0xB10A           ; its configuration dword 0: device ID (high word), vendor ID (low word)
        xor di,di
        int 0x1A
        jc .nopci
        cmp cx,0x5333
        jne .nots3
        shr ecx,16
        cmp cx,0x8811
        je .trio
        ret
.nopci: mov dx,s_nopci
        jmp .fail
.nots3: mov dx,s_nots3
.fail:  mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
.trio:  mov dx,s_trio
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21

; ---------------- unload ----------------
unload: call findres
        je .go
        mov dx,s_notres         ; not installed, or not the last INT 10h hook
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21
.go:    push ds                 ; ES = resident copy: put its saved vector back
        lds dx,[es:old10]
        mov ax,0x2510
        int 0x21
        pop ds
        mov bx,[es:0x2C]        ; environment (0 when freed at install)
        or bx,bx
        jz .fp
        push es
        mov es,bx
        mov ah,0x49
        int 0x21
        pop es
.fp:    mov ah,0x49             ; the resident PSP and handler
        int 0x21
        jc .fe
        mov dx,s_unl
        mov ah,9
        int 0x21
        mov ax,0x4C00
        int 0x21
.fe:    mov dx,s_free
        mov ah,9
        int 0x21
        mov ax,0x4C01
        int 0x21

s_use   db 'S3ALIAS ',VERSION,' - INT 10h AH=00 mode alias for Pinball Illusions',13,10
        db '  S3ALIAS             install: mode 49h -> VBE 101h (640x480x8), 4Bh -> VBE 103h (800x600x8)',13,10
        db '  S3ALIAS /U          unload',13,10
        db '  S3ALIAS /H, /?, /HELP  this help',13,10,'$'
s_bad   db 'S3ALIAS ',VERSION,': bad argument.',13,10,13,10,'$'
s_inst  db 'S3ALIAS ',VERSION,': installed, mode 49h->VBE 101h (640x480x8), 4Bh->VBE 103h (800x600x8)',13,10,'$'
s_twice db 'S3ALIAS ',VERSION,': already installed.',13,10,'$'
s_unl   db 'S3ALIAS ',VERSION,': unloaded.',13,10,'$'
s_notres db 'S3ALIAS ',VERSION,': not unloaded: S3ALIAS is not installed, or another program hooked INT 10h',13,10
        db 'after it (unload that one first).',13,10,'$'
s_nopci db 'S3ALIAS ',VERSION,': no PCI BIOS or no VGA card found, not installed.',13,10,'$'
s_nots3 db 'S3ALIAS ',VERSION,': the display card is not an S3 card (PCI vendor 5333h), not installed.',13,10,'$'
s_trio  db 'S3ALIAS ',VERSION,': not needed on this card (PCI 5333:8811h, a Trio32, Trio64 or Trio64V+):',13,10
        db 'its BIOS sets modes 49h and 4Bh itself. Not installed.',13,10,'$'
s_free  db 'S3ALIAS ',VERSION,': INT 10h restored, but its memory could not be freed.',13,10,'$'
