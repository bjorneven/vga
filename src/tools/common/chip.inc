; chip.inc - which Trio64-family chip the card has, and that chip's limits (S3TESTS, VGAREGS,
; NEXTNAME, DDCREAD, S3_MCLK, PROFILER). Include it once, in the code part of a tool; it needs no
; other include.
;
; chipfind   finds the card through the PCI BIOS (INT 1Ah AX=B102h, vendor 5333h; the device IDs are
;            hardware facts of The PCI ID Repository, pci-ids.ucw.cz): 8901h Trio64V2/DX/GX, 8A13h
;            Trio3D/2X, 8904h Trio3D, 8814h Trio64UV+;
;            8900h Trio64V2/DX ("86c755 [Trio 64V2/DX]" in The PCI ID Repository; no data book or
;            card of ours has one): the V2 limits, and CR6F bit 0 names DX or GX as on the 8901h;
;            8905h-890Fh Trio64V+ ("Trio 64V+ family" in The PCI ID Repository, no part number; no
;            data book or card of ours has one);
;            8811h: Trio64V+ when CR2F has bit 6 set, whatever its other bits (spec A POST-44: the
;            data book's own test masks bit 6 alone; our two boards read 41h and 54h, VP-ID-1),
;            Trio32 or Trio64 by CR2E 10h/11h when CR2F has bits 7-6 clear (T64-ID-1);
;            8813h ("86c764_3 [Trio 32/64 vers 3]" in The PCI ID Repository; no data book or card of
;            ours has one): split by CR2E as the 8811h Trio32/Trio64, without the Trio64V+ test.
;            An 8811h whose CR2F has bit 7 set and bit 6 clear, an 8813h with CR2F bit 7 or 6 set, or
;            either with bits 7-6 clear and a CR2E other than 10h and 11h, is not classified: no
;            public source names it, so chipfind reports no chip and no chip limit is judged on it.
;            cleanroom-facts/s3/chip-rules.md T64-ID-1, VP-ID-1; cleanroom-facts/s3/cleanroom/spec-a-post.md
;            POST-44.
;            On a find it also runs chipidregs.
;            Out: CF=1 when none of them is found ([chip] = CHIP_NONE); else CF=0 and [chip] = CHIP_*,
;            [chipbx] = the PCI bus/device/function (BX of the PCI BIOS), [chipdev], [chiprev],
;            [chipcr2d]-[chipcr30] and the limits below. Keeps every register except flags.
; chipidregs reads CR2D-CR30 into [chipcr2d]..[chipcr30] and CR6F into [chipcr6f] (CR6F bit 0 is the
;            Trio64V2/DX vs /GX strap, data book), CR6F on the Trio64V2 only (PCI 8901h, 8900h;
;            else [chipcr6f] = 00h). Why: on the STB Powergraph 64 (Trio64V+) a CR6F read sets
;            CR38 = CR39 = 10h until the next POST, so the tool would not leave the card as found
;            (issue #267). CR38 and CR39 are unlocked and restored with the CRTC index (colour or
;            mono). Used by chipfind.
;            Keeps every register except flags.
; chipname   DX -> the '$' string with the chip's market name ([chip]). On CHIP_T64V2, CR6F bit 0
;            selects Trio64V2/DX vs Trio64V2/GX.
; chipcode   SI -> the chip's code (ASCIZ, at most four characters, so that NEXTNAME's archive names
;            fit DOS's 8.3; NEXTNAME and PROFILER print it), from [chip], [chipcr2f], [chipcr6f] and
;            [chipdev]: the S3 part numbers, with
;              764X   Trio64 with CR2F 20h, the 86C764X (ExpertColor DSP-3364P; card runs of 25 November
;                     2026)
;              764P   Trio64 with CR2F 02h, the 86C764-P (both 764-P cards; the same card runs)
;              764    another Trio64
;              765    Trio64V+          775   Trio64V2/DX        785   Trio64V2/GX (CR6F bit 0, data book)
;              755    Trio64V2/DX on PCI device 8900h (86C755 in The PCI ID Repository), whatever CR6F
;                     holds
;              732    Trio32            767   Trio64UV+          3D, 3D2X   Trio3D, Trio3D/2X (PCI 8904h,
;                     8A13h)
;              NONE   no chip that chipfind classifies (no S3 card, or an 8811h or 8813h it does not name)
;            CR2F 20h and 02h are card observations, as in S3TESTS's mclkbrd and the emulator's
;            CHIP_CR2F. Keeps every other register.
; The S3 part numbers and the variant names of the CR2F code are not in the clean tools
; (cleanroom-facts/common/cleanroom/allowlist.md).
;
; Limits per chip (kHz), rule IDs from cleanroom-facts/s3/chip-rules.md:
;   [vcomin]   DCLK PLL VCO minimum below which a VCO in the datasheet range is a WARN: 135 MHz on every
;              chip (datasheet section 9.1, PLL-1, worded "should": "Programmed PLL M and PLL N values
;              should be consistent with the following constraints: 1. 135 MHz < (M+2)fREF/(N+2) < 270 MHz").
;              The Trio64V2 datasheet raises only the DCLK PLL maximum, 340 MHz (section 3.6), and states no
;              minimum (V2-PLL-2), so its minimum is the same 135 MHz
;   [vcodsmin] DCLK PLL VCO minimum the datasheet gives: 135 MHz on every chip (the Trio64V2 datasheet
;              changes only the maximum, section 3.6). A VCO from [vcodsmin] up to [vcomin] is a WARN
;   [vcomax]   DCLK PLL VCO maximum: 270 MHz, 340 MHz on the Trio64V2 (section 3.6, V2-PLL-1)
;   [mvcomax]  MCLK PLL VCO maximum: 270 MHz on every chip (the Trio64V2 raises the DCLK PLL only)
;   [r3bit]    1 when SR12 bit 7 is the third bit of the DCLK post divider R (Trio64V2 only; SR10 bit 7
;              stays reserved, V2-PLL-3)
;   [dsingle]  highest DCLK without clock doubling (8 and 15/16 bpp), [ddouble] the pixel rate of
;              clock-doubled 8 bpp, [dpack24] packed 24 bpp, [d32] 32 bpp: Trio32/Trio64 and Trio64V+
;              table 8-1 (80, 135, 75, 50 MHz); Trio64V2 table 5-7 note 2 (95, 170 MHz)
;   [dstream]  highest single-clocked DCLK with the Streams Processor on (CR67 bits 3-2 = 11b): 80 MHz
;              (Trio64V2 table 5-7 note 2, V2-CLK-2; the same as [dsingle] on the other chips)
;   [mclkmax]  highest MCLK: 60 MHz (16.67 ns cycle) on the Trio32, Trio64 and Trio64V+ (clock tables
;              4-6, MEM-1), 66.67 MHz (15 ns) on the Trio64UV+ (table 6-7); on the Trio64V2 the memory
;              type decides (60 MHz 1-cycle EDO, else 66.67 MHz, V2-MEM-1), this field holds the higher
;              one (MEM-1). The 70 MHz of the DSP-3364P board policy (T64-MEM-7) is no chip limit and
;              not here. The Trio3D and Trio3D/2X have no row in the chip rules: their MCLK is not
;              assessed (FFFFFFFFh)
; The Trio64UV+ book lists only its changes from the Trio64V+: its PLL and colour mode limits are the
; Trio64V+ ones (cleanroom-facts/s3/chip-rules.md, inheritance).

CHIP_NONE   equ 0
CHIP_T32    equ 1
CHIP_T64    equ 2
CHIP_T64VP  equ 3
CHIP_T64V2  equ 4
CHIP_T64UVP equ 5
CHIP_T3D    equ 6                       ; Trio3D, PCI 8904h
CHIP_T3D2X  equ 7                       ; Trio3D/2X, PCI 8A13h

chipfind:
        pushad
        mov byte [chip],CHIP_NONE
        mov si,chipdevs
.d:     lodsw
        or ax,ax
        jz .no
        mov cx,ax
        push si
        mov dx,0x5333
        mov ax,0xB102
        xor si,si
        int 0x1A
        pop si
        jc .d
        or ah,ah
        jnz .d
        mov [chipbx],bx
        mov [chipdev],cx
        mov ax,0xB108                   ; revision ID (configuration byte 08h) -> CL
        mov di,8
        int 0x1A
        mov [chiprev],cl
        call chipidregs                 ; CR2D-CR30 (also CR2E for the 8811 Trio32/Trio64 split)
        mov al,CHIP_T64V2
        cmp word [chipdev],0x8901
        je .set
        cmp word [chipdev],0x8900       ; 86C755 Trio64V2/DX (The PCI ID Repository)
        je .set
        mov al,CHIP_T3D2X               ; 8A13h Trio3D/2X (PCI ID)
        cmp word [chipdev],0x8A13
        je .set
        mov al,CHIP_T3D                 ; 8904h Trio3D (PCI ID)
        cmp word [chipdev],0x8904
        je .set
        mov al,CHIP_T64UVP
        cmp word [chipdev],0x8814
        je .set
        mov al,CHIP_T64VP               ; 8905h-890Fh: "Trio 64V+ family" (The PCI ID Repository)
        mov cx,[chipdev]
        sub cx,0x8905
        cmp cx,0x890F-0x8905
        jbe .set
        cmp word [chipdev],0x8813       ; 8813h: Trio32/64 vers 3, no Trio64V+ test
        je .t64
        test byte [chipcr2f],0x40       ; 8811: CR2F bit 6 set is the Trio64V+ (POST-44)
        jnz .set
.t64:   test byte [chipcr2f],0xC0       ; bit 7 or 6 set otherwise: no public source
        jnz .no
        mov al,CHIP_T32                 ; else CR2E: 10h Trio32, 11h Trio64 (T64-ID-1)
        cmp byte [chipcr2e],0x10
        je .set
        mov al,CHIP_T64
        cmp byte [chipcr2e],0x11
        jne .no                         ; another CR2E: no public source, not classified
.set:   mov [chip],al
        movzx si,al                     ; the limits of that chip
        dec si
        imul si,si,CHIPLIM
        add si,chiplims
        mov di,vcomin
        mov cx,CHIPLIM
.cp:    mov al,[si]
        mov [di],al
        inc si
        inc di
        loop .cp
        popad
        clc
        ret
.no:    popad
        stc
        ret

; CR2D-CR30 -> [chipcr2d]..[chipcr30], CR6F -> [chipcr6f] on the Trio64V2 only (#267); CR38/CR39 and
; the CRTC index restored.
chipidregs:
        pusha
        mov dx,0x3CC
        in al,dx
        mov dx,0x3B4
        test al,1
        jz .c1
        mov dx,0x3D4
.c1:    in al,dx
        push ax                         ; the CRTC index
        mov al,0x38
        out dx,al
        inc dx
        in al,dx
        mov bl,al                       ; CR38 as found
        mov al,0x48
        out dx,al
        dec dx
        mov al,0x39
        out dx,al
        inc dx
        in al,dx
        mov bh,al                       ; CR39 as found
        mov al,0xA5
        out dx,al
        dec dx
        mov si,chipcr2d
        mov al,0x2D
.rd:    out dx,al
        inc dx
        push ax
        in al,dx
        mov [si],al
        inc si
        pop ax
        dec dx
        inc al
        cmp al,0x31
        jb .rd
        mov byte [chipcr6f],0
        cmp word [chipdev],0x8901       ; CR6F on the Trio64V2 only (why: see the header)
        je .v2
        cmp word [chipdev],0x8900
        jne .lk
.v2:    mov al,0x6F                     ; CR6F bit 0 = Trio64V2/GX (data book)
        out dx,al
        inc dx
        in al,dx
        mov [chipcr6f],al
        dec dx
.lk:    mov al,0x39
        mov ah,bh
        out dx,ax
        mov al,0x38
        mov ah,bl
        out dx,ax
        pop ax
        out dx,al
        popa
        ret

chipname:
        push bx
        cmp byte [chip],CHIP_T64V2      ; V2: CR6F bit 0 is GX (data book)
        jne .t
        mov dx,s_chipt64v2dx
        test byte [chipcr6f],1
        jz .e
        mov dx,s_chipt64v2gx
        jmp .e
.t:     movzx bx,byte [chip]
        shl bx,1
        mov dx,[chipnames+bx]
.e:     pop bx
        ret

chipcode:
        push bx
        movzx bx,byte [chip]
        add bx,bx
        mov si,[chipcodes+bx]
        cmp byte [chip],CHIP_T64
        jne .v2
        cmp byte [chipcr2f],0x20        ; the 86C764X (card observation)
        jne .p
        mov si,c_764x
        jmp .e
.p:     cmp byte [chipcr2f],0x02        ; the 86C764-P (card observation)
        jne .e
        mov si,c_764p
        jmp .e
.v2:    cmp byte [chip],CHIP_T64V2      ; CR6F bit 0: the GX (data book)
        jne .e
        cmp word [chipdev],0x8900       ; the 86C755 (The PCI ID Repository)
        jne .gx
        mov si,c_755
        jmp .e
.gx:    test byte [chipcr6f],1
        jz .e
        mov si,c_785
.e:     pop bx
        ret

chipdevs    dw 0x8901, 0x8900, 0x8A13, 0x8904, 0x8811, 0x8813, 0x8814, 0x8905, 0x8906, 0x8907, 0x8908, \
               0x8909, 0x890A, 0x890B, 0x890C, 0x890D, 0x890E, 0x890F, 0
chipnames   dw s_chipnone, s_chipt32, s_chipt64, s_chipt64vp, s_chipt64v2dx, s_chipt64uvp, \
               s_chipt3d, s_chipt3d2x
s_chipnone  db 'no Trio64-family chip found$'
s_chipt32   db 'Trio32$'
s_chipt64   db 'Trio64$'
s_chipt64vp db 'Trio64V+$'
s_chipt64v2dx db 'Trio64V2/DX$'           ; CR6F bit 0 clear (data book)
s_chipt64v2gx db 'Trio64V2/GX$'           ; CR6F bit 0 set
s_chipt64uvp db 'Trio64UV+$'
s_chipt3d   db 'Trio3D$'                  ; PCI 8904h
s_chipt3d2x db 'Trio3D/2X$'               ; PCI 8A13h
chipcodes   dw c_none, c_732, c_764, c_765, c_775, c_767, c_3d, c_3d2x      ; by CHIP_*
c_none  db 'NONE',0
c_732   db '732',0
c_764   db '764',0
c_764x  db '764X',0
c_764p  db '764P',0
c_765   db '765',0
c_755   db '755',0
c_775   db '775',0
c_785   db '785',0
c_767   db '767',0
c_3d    db '3D',0
c_3d2x  db '3D2X',0

; vcomin, vcomax, dsingle, ddouble, dpack24, d32 (dd, kHz), r3bit (db), vcodsmin, mvcomax, dstream,
; mclkmax (dd, kHz): one row per chip, CHIP_T32 first. Trio3D / Trio3D/2X: no row in the chip rules;
; their MCLK is not assessed (FFFFFFFFh), the other values are the Trio64V2's.
chiplims:
        dd 135000, 270000, 80000, 135000, 75000, 50000      ; Trio32
        db 0
        dd 135000, 270000, 80000, 60000
CHIPLIM equ $-chiplims
        dd 135000, 270000, 80000, 135000, 75000, 50000      ; Trio64
        db 0
        dd 135000, 270000, 80000, 60000                     ; MCLK 60 MHz (MEM-1)
        dd 135000, 270000, 80000, 135000, 75000, 50000      ; Trio64V+
        db 0
        dd 135000, 270000, 80000, 60000
        dd 135000, 340000, 95000, 170000, 75000, 50000      ; Trio64V2/DX/GX
        db 1
        dd 135000, 270000, 80000, 66667
        dd 135000, 270000, 80000, 135000, 75000, 50000      ; Trio64UV+
        db 0
        dd 135000, 270000, 80000, 66667
        dd 135000, 340000, 95000, 170000, 75000, 50000      ; Trio3D
        db 0
        dd 135000, 270000, 80000, 0xFFFFFFFF                ; MCLK not assessed
        dd 135000, 340000, 95000, 170000, 75000, 50000      ; Trio3D/2X
        db 0
        dd 135000, 270000, 80000, 0xFFFFFFFF

chip    db CHIP_NONE
chiprev db 0
chipbx  dw 0
chipdev dw 0
chipcr2d db 0                           ; CR2D-CR30 from chipidregs / chipfind
chipcr2e db 0
chipcr2f db 0
chipcr30 db 0
chipcr6f db 0                           ; CR6F: V2 DX/GX strap (bit 0)
vcomin  dd 135000                       ; the V2 values until chipfind ran
vcomax  dd 340000
dsingle dd 95000
ddouble dd 170000
dpack24 dd 75000
d32     dd 50000
r3bit   db 1
vcodsmin dd 135000
mvcomax dd 270000
dstream dd 80000
mclkmax dd 66667
