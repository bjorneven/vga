; romid.inc - which video ROM is at C000h: its CRC-32 and its identification text (vdebug.inc's
; D:ENV CRC= and VROMID= records, PROFILER's rom.ours= line, NEXTNAME /R's gate). Include it once, in the
; code part of a tool; it needs no other include.
;
; romcrc   DS = C000h -> EAX = the CRC-32 (IEEE 802.3, reflected, as zip and Python's zlib.crc32) of
;          the video ROM over the size in its header (byte 2, in 512-byte units). Compare it with the
;          CRC of a ROM image to know which ran. Keeps every other register.
; romidtx  DS = C000h -> SI = the ROM's identification text, CX = its length (0: none found), BL = 1
;          when it is our ROM's build line, else 0. In our own ROM the build line of its sign-on,
;          "Build reinVGA-<a.b.c>-<SHA>": the text from "reinVGA-" to the first blank or CR, at most
;          64 characters (src/rom/vga/post/signon.inc). In any other ROM the first run of 12 or more
;          printable characters (20h-7Eh), at most 64 of them, trailing spaces dropped: a sign-on or
;          copyright string names the ROM. Raw text for the reader: no tool checks it, and no wording
;          or place is expected (spec A ROM-8: the identification is the ROM's own choice).
;          Changes AX, DX, DI; keeps the others.

romcrc: push ecx
        push edx
        push si
        movzx ecx,byte [2]
        shl ecx,9
        xor si,si
        mov eax,0xFFFFFFFF
        jecxz .d
.b:     xor al,[si]
        inc si
        mov dl,8
.k:     shr eax,1
        jnc .n
        xor eax,0xEDB88320
.n:     dec dl
        jnz .k
        dec ecx
        jnz .b
.d:     not eax
        pop si
        pop edx
        pop ecx
        ret

romidtx:
        push bx
        movzx cx,byte [2]
        shl cx,9
        dec cx                          ; the last byte (FFFFh for a 64 KB ROM)
        mov bx,cx
        sub bx,13                       ; the last place "Build reinVGA-" (14 bytes) fits
        xor si,si
.b:     cmp dword [si],'Buil'
        jne .bn
        cmp dword [si+4],'d re'
        jne .bn
        cmp dword [si+8],'inVG'
        jne .bn
        cmp word [si+12],'A-'
        je .bf
.bn:    inc si
        cmp si,bx
        jbe .b
        xor si,si
.s:     xor bx,bx                       ; length of the run at SI
        xor di,di                       ; the same without its trailing spaces
.l:     mov dx,si
        add dx,bx
        jc .e
        cmp dx,cx
        ja .e                           ; the run ends with the ROM
        mov al,[si+bx]
        cmp al,0x20
        jb .e
        cmp al,0x7E
        ja .e
        inc bx
        cmp al,' '
        je .sp
        mov di,bx
.sp:    cmp bx,64
        jb .l
.e:     cmp di,12
        jae .f
        add si,bx                       ; past the run and the byte that ended it
        add si,1
        jc .no
        cmp si,cx
        ja .no
        jmp .s
.f:     mov cx,di
        pop bx
        xor bl,bl
        ret
.no:    xor cx,cx
        pop bx
        xor bl,bl
        ret
.bf:    add si,6                        ; past "Build ": reinVGA-<a.b.c>-<SHA>
        mov di,si
.bc:    cmp byte [di],' '               ; ends at the padding blank or the CR
        jbe .be
        inc di
        mov cx,di
        sub cx,si
        cmp cx,64
        jb .bc
.be:    mov cx,di
        sub cx,si
        pop bx
        mov bl,1
        ret
