; vtshared.inc - test routines VALIDATE and S3TESTS both run (issue #253): the planar scroll
; runner (VALIDATE's modes 12h/0Dh, S3TESTS's S3 mode 6Ah), the VGA mode set of a vgaref entry and
; pass 2's choice of the VESA mode set before it (pvset, pvmset, pvchk), the Mode X family (mxtab,
; mxset) and the 62 standard registers (vgalist). Include it in the code part of the tool, after
; toolbox.inc.

VENT    equ 114                         ; bytes of a vgaref.inc entry

; SI = table, DX = result text

plrun:  mov byte [tmp],0
        push dx
.n:     cmp word [si],0
        je .e
        push si
        mov ax,[si+20]                  ; mode
        int 0x10
        push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x44A]
        mov [plbpl],ax
        movzx ax,byte [es:0x485]
        mov [plchh],ax
        movzx bx,byte [es:0x484]
        inc bx
        mul bx
        mov [pllines],ax
        pop es
        call fillpl
        mov ax,[si]
        mov bx,[si+2]
        mov cx,[si+4]
        mov dx,[si+6]
        int 0x10
        pop si
        push si
        call chkpl
        pop si
        jz .ok
        mov al,[si+19]                  ; fail bit (the byte after the 0 at +18)
        or [tmp],al
.ok:    add si,22
        jmp .n
.e:     mov ax,0x0003
        int 0x10
        pop dx
        jmp bits_result

; Q(p, x, y) into AL: plane [plp], CX = x, DX = y

qpl:    push bx
        mov ax,cx
        imul ax,ax,7
        mov bx,dx
        imul bx,bx,13
        add al,bl
        mov bl,[plp]
        imul bx,bx,85
        add al,bl
        pop bx
        ret

; Fill the four planes with Q: write mode 0, no set/reset, bit mask FFh, one plane at a time.

fillpl: push es
        mov ax,0xA000
        mov es,ax
        mov dx,0x3CE
        mov ax,0x0005
        out dx,ax
        mov ax,0x0001
        out dx,ax
        mov ax,0x0003
        out dx,ax
        mov ax,0xFF08
        out dx,ax
        mov byte [plp],0
.p:     mov dx,0x3C4
        mov ah,1
        mov cl,[plp]
        shl ah,cl
        mov al,0x02
        out dx,ax
        xor di,di
        xor dx,dx                       ; y
.y:     xor cx,cx                       ; x
.x:     call qpl
        stosb
        inc cx
        cmp cx,[plbpl]
        jb .x
        inc dx
        cmp dx,[pllines]
        jb .y
        inc byte [plp]
        cmp byte [plp],4
        jb .p
        mov dx,0x3C4
        mov ax,0x0F02
        out dx,ax
        pop es
        ret

; SI = case (as txstab, in character cells; +3 colour). ZF=1 when every byte of every plane is as
; expected. Uses read map select (GR04) per plane and puts it back to 0.

chkpl:  push es
        push bp
        mov ax,0xA000
        mov es,ax
        mov byte [plp],0
.p:     mov dx,0x3CE
        mov ah,[plp]
        mov al,0x04
        out dx,ax
        xor di,di
        xor dx,dx                       ; y
.y:     mov ax,dx                       ; BP = character row of y
        push dx
        xor dx,dx
        div word [plchh]
        mov bp,ax
        pop dx
        xor cx,cx                       ; x
.x:     push dx                         ; DX = source line for an unchanged byte
        cmp cx,[si+8]
        jb .q
        cmp cx,[si+10]
        ja .q
        cmp bp,[si+12]
        jb .q
        cmp bp,[si+14]
        ja .q
        mov ax,[si+16]
        or ax,ax
        js .dn
        mov bx,[si+14]                  ; up: rows r0..r1-shift come from r+shift, the rest is fill
        sub bx,ax
        cmp bp,bx
        jg .fl
        imul ax,[plchh]
        add dx,ax
        jmp .q
.dn:    neg ax                          ; down: rows r0+shift..r1 come from r-shift
        mov bx,[si+12]
        add bx,ax
        cmp bp,bx
        jl .fl
        imul ax,[plchh]
        sub dx,ax
.q:     call qpl
        jmp .k
.fl:    mov bl,[si+3]
        mov al,0
        push cx
        mov cl,[plp]
        shr bl,cl
        pop cx
        test bl,1
        jz .k
        mov al,0xFF
.k:     pop dx
        cmp al,[es:di]
        jne .x0
        inc di
        inc cx
        cmp cx,[plbpl]
        jb .x
        inc dx
        cmp dx,[pllines]
        jb .y
        inc byte [plp]
        cmp byte [plp],4
        jb .p
        xor ax,ax                       ; ZF=1
.x0:    pushf
        mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        popf
        pop bp
        pop es
        ret


prevesa dw 0x4101,0x0111,0x0105,0x0103,0x4111,0x0101,0x0112,0x0107,0x4103,0x0131,0x0133,0x0102,0x0120
        dw 0x0101,0x0101                   ; 07h and 0Fh (the last two entries)


; pvset: pass 2 picks the VESA mode it sets before a VGA mode and prints it. In: AX = the
; wanted mode (prevesa, or 4101h before Mode X). Out: [pvmode] = the mode to set: the wanted one when
; 4F01h reports it as supported (ModeAttributes bit 0; with bit 14, a linear request, also bit 7, linear
; frame buffer available, without it bit 6 clear, windowed access available, VBE 2.0), else the same mode banked, else 0101h, else 0 (none: the VGA mode
; is then set from the state it is in). Prints " after <mode>", " after <mode> (<wanted> not
; offered)" or " after no VESA mode (<wanted> not offered)". Earlier, pass 2 set the wanted mode
; without looking at the 4F02h result, so on a BIOS without a linear frame buffer or the S3 mode
; numbers (such as a VBE 1.2 BIOS) a line said "after 4101" when 4F02h had refused it. Keeps all
; registers.

pvset:  pusha
        mov [pvwant],ax
        mov cx,ax
        call pvok
        jnc .y
        and cx,0xBFFF                   ; the same mode banked
        call pvok
        jnc .y
        mov cx,0x0101
        call pvok
        jnc .y
        xor cx,cx
.y:     mov [pvmode],cx
        PS ' after '
        jcxz .none
        mov ax,cx
        call phex4
        cmp cx,[pvwant]
        je .x
        jmp .nl
.none:  PS 'no VESA mode'
.nl:    PS ' ('
        mov ax,[pvwant]
        call phex4
        PS ' not offered) '             ; the space: a long line runs past the dots
.x:     popa
        ret

; pvok: CX = mode (bit 14 = linear) -> CF clear when 4F01h returns 004Fh with ModeAttributes bit 0
; set, and for a linear request bit 7 set too, for a banked request bit 6 clear (D6 = 1: windowed
; memory mode not available, VBE 2.0 Function 01h; a VBE 1.2 BIOS returns the bit as 0). Keeps all
; registers. Earlier, a banked request did not look at D6, so the banked fallback could pick a
; mode that has only a linear frame buffer.

pvok:   pusha
        mov dx,cx
        and cx,0x01FF
        mov di,mibuf
        mov byte [di],0
        mov ax,0x4F01
        int 0x10
        cmp ax,0x004F
        jne .no
        test byte [mibuf],1
        jz .no
        test dh,0x40
        jz .bk
        test byte [mibuf],0x80
        jz .no
        jmp .ok
.bk:    test byte [mibuf],0x40          ; banked: D6 = 1 is no windowed access
        jnz .no
.ok:    popa
        clc
        ret
.no:    popa
        stc
        ret

; pvmset: in pass 2, 4F02h with BX = [pvmode], the mode pvset chose (no call when it is 0). Out:
; [pvax] = the AX of the first refused 4F02h call since pvclr, 004Fh while none was refused: a
; mode line sets the VESA mode again for the second try of a DAC check (dac_mode), and earlier
; a refusal there was overwritten or never checked. Keeps all registers.

pvmset: pusha
        cmp byte [pass],2
        jne .x
        mov bx,[pvmode]
        or bx,bx
        jz .x
        mov ax,0x4F02
        int 0x10
        cmp ax,0x004F
        je .x
        cmp word [pvax],0x004F
        jne .x                          ; keep the first refusal of the line
        mov [pvax],ax
.x:     popa
        ret

; pvclr: at the start of a VGA or Mode X line: no refusal yet, none reported. Keeps all registers.

pvclr:  mov word [pvax],0x004F
        mov byte [pvrep],0
        ret

; pvchk: after pvmset, fail bit 80h when 4F02h refused a mode that 4F01h had reported as supported
; (pvok: ModeAttributes D0, and D7 for a linear request or D6 clear for a banked one; VBE 2.0
; functions 01h and 02h, status 004Fh): prints " 4F02h AX=<status>", once per line (pvrep), so it
; can run again after the DAC check. Keeps all registers.

pvchk:  cmp word [pvax],0x004F
        je .x
        cmp byte [pvrep],0
        jne .x
        mov byte [pvrep],1
        push ax
        PS ' 4F02h AX='
        mov ax,[pvax]
        call phex4
        PS ' '
        pop ax
        FAILB 0x80
.x:     ret


; Mode set of the current entry [ent], as vga_one makes it: in pass 2 first the VESA mode pvset
; chose ([pvmode], none when 0), for a 350-line entry AH=12h BL=30h AL=01h, then BDAMARK into
; 0040:0065h and 0040:0066h, then AH=00h, then the tool's hook (mset_hook: S3TESTS unlocks the S3
; registers, VALIDATE does nothing). A mode set of 00h-07h writes both bytes, one of 0Dh-13h leaves
; them as they were (bios-rules B0B-8, BDA-10, BDA-11), so vga_one finds the marker there in those
; modes. Also the second try of a DAC check (dac_mode). In: [ent], [pass], [pvmode]. Keeps all
; registers.

BDAMARK equ 0x5A                        ; the value vmset puts in 0040:0065h and 0040:0066h (B0B-8)

vmset:  pusha
        call pvmset                     ; pass 2: the VESA mode pvset chose, its 4F02h result in [pvax]
        mov si,[ent]
        test byte [si+1],0x80
        jz .s400
        mov ax,0x1201                   ; 350-line variant: alternate select 350 scan lines
        mov bl,0x30
        int 0x10
        mov si,[ent]
.s400:  push es
        push word 0x40
        pop es
        mov word [es:0x65],BDAMARK*0x101 ; 0040:0065h, 0066h: the marker (B0B-8)
        pop es
        movzx ax,byte [si]
        int 0x10
        call mset_hook
        popa
        ret


; ======================================================================
; Mode X family: misc, hz10, count, regs...

mxtab:  db 0x63
        dw 701
        db 2
        dw 0x0014,0xE317
        db 'Mode Y 320x200 unchained$'
        db 0xE3
        dw 599
        db 10
        dw 0x0D06,0x3E07,0x4109,0xEA10,0xAC11,0xDF12,0x0014,0xE715,0x0616,0xE317
        db 'Mode X 320x240$'
        db 0x63
        dw 701
        db 3
        dw 0x4009,0x0014,0xE317
        db 'Mode X 320x400$'
        db 0xE7
        dw 602
        db 17                           ; 17 register writes (the 0 word after them is padding)
        dw 0x6B00,0x5901,0x5A02,0x8E03,0x5E04,0x8A05,0x0D06,0x3E07,0x4109,0xEA10,0xAC11,0xDF12,0x2D13,0x0014,0xE715,0x0616,0xE317
        dw 0x0000
        db 'Mode X 360x240$'
        db 0xE7
        dw 602
        db 17
        dw 0x6B00,0x5901,0x5A02,0x8E03,0x5E04,0x8A05,0x0D06,0x3E07,0x4009,0xEA10,0xAC11,0xDF12,0x2D13,0x0014,0xE715,0x0616,0xE317
        dw 0x0000
        db 'Mode X 360x480$'
        db 0


; mxset: the Mode X variant at [ent] (mxtab), set as games do: mode 13h, then the sequencer, MISC
; and CRTC writes of the entry (CR11 bit 7 cleared first). In pass 2 the VESA mode pvset chose comes
; first (pvmset, its result in [pvax]). Keeps no registers.
mxset:  call pvclr
        call pvmset                     ; pass 2: the VESA mode pvset chose, its 4F02h result in [pvax]
        mov ax,0x13
        int 0x10
        call mset_hook                  ; S3TESTS: the S3 registers unlocked
        mov si,[ent]
        mov dx,0x3C4
        mov ax,0x0604
        out dx,ax
        mov ax,0x0100
        out dx,ax
        mov dx,0x3C2
        mov al,[si]
        out dx,al
        mov dx,0x3C4
        mov ax,0x0300
        out dx,ax
        mov dx,0x3D4
        mov al,0x11
        out dx,al
        inc dx
        in al,dx
        and al,0x7F
        out dx,al
        dec dx
        movzx cx,byte [si+3]
        add si,4
.r:     lodsw
        out dx,ax
        loop .r
        ret

; mxname: SI = an mxtab entry -> DX = its name ('$' string). mxnext: SI = the entry after it, AL = its
; first byte (0 = the end of the table).
mxname: push cx
        push si
        movzx cx,byte [si+3]
        add si,4
        shl cx,1
        add si,cx
        cmp word [si],0
        jne .n
        add si,2
.n:     mov dx,si
        pop si
        pop cx
        ret
mxnext: movzx cx,byte [si+3]
        add si,4
        shl cx,1
        add si,cx
.s:     lodsb
        cmp al,'$'
        jne .s
        mov al,[si]
        ret

; ---- data ----
stdvbe: ;   AX      BX      CX: the calls vbestd makes in a standard mode (DX = 1)
        dw 0x4F05, 0x0000, 0
        dw 0x4F05, 0x0100, 0
        dw 0x4F06, 0x0000, 640
        dw 0x4F06, 0x0001, 0
        dw 0x4F07, 0x0000, 0
        dw 0x4F07, 0x0001, 0
        dw 0
vgalist: db 0,0, 1,0
%assign i 0
%rep 5
        db 2,i
%assign i i+1
%endrep
%assign i 0
%rep 25
        db 3,i
%assign i i+1
%endrep
%assign i 0
%rep 21
        db 4,i
%assign i i+1
%endrep
%assign i 0
%rep 9
        db 5,i
%assign i i+1
%endrep
plbpl   dw 0                            ; planar scroll test: bytes per line, character height, lines
plchh   dw 0
pllines dw 0
plp     db 0                            ; plane
pass    db 0
ent     dw 0
vi      dw 0
pvwant  dw 0                            ; pass 2: the VESA mode prevesa asks for (pvset)
pvmode  dw 0                            ; pass 2: the VESA mode set before the VGA mode, 0 = none
pvax    dw 0x004F                       ; pass 2: the AX of the line's first refused 4F02h call (pvmset), 004Fh = none
pvrep   db 0                            ; pass 2: the refusal of this line is reported (pvchk)
