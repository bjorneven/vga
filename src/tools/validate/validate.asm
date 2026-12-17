; VALIDATE.COM - the clean compatibility and conformance tests for VGA and VESA video BIOSes: 386+
;
; EVERY expectation in this tool comes from a public source or is pure observation: the IBM VGA
; standard (VGATEST's published tables, vgaref.inc), the VESA VBE 2.0 specification, VESA DMT, the
; PCI specification, or zero-error/observation checks. No expected value, tolerance, table or
; observation comes from a vendor BIOS image. The tolerances are project test choices, since no
; standard gives one: a measured refresh within 1.5 Hz of the IBM rate, a measured refresh within 2 %
; (at least 1 Hz) of the rate the standard CRTC and clock registers predict, a factor 2 either way a
; WARN (a doubled or halved scan), and the DAC tolerance per component that each DAC check states.
; This tool IS allowed for the clean-room implementation team
; (cleanroom-facts/common/cleanroom/allowlist.md). It runs on any ROM - a stock BIOS, a clean ROM or ours.
;
; VALIDATE is chip-free (issue #253): it reads only the registers of the IBM VGA (MISC, FEAT, SR00-04,
; CR00-18, GR00-08, AR00-14, the DAC) and calls only INT 10h, the VESA BIOS and INT 15h AH=87h; it
; names no chip and unlocks no extension. The checks of a chip family's own registers and data book
; rules are in that family's tool: S3TESTS.COM for the S3 Trio64 family (src/tools/s3tests/s3tests.asm,
; its header lists what moved there from VALIDATE on 2 December 2026, with nothing left out).
;
; What runs (one run, two phases):
;   First, after the header: the environment check (envchk, src/tools/common/toolbox.inc), not a
;     result line. INT 10h must lead to the video BIOS with no resident program in between but
;     VGALOG: 'Environment check OK', or the error, no test run and exit code 2.
;   Phase 1: the 8-bit checksum of C000:0000-7FFF, the VGA mode-set clear, font load, mode 13h/text/
;     planar scrolls, AH=09h and the INFO timing lines.
;   Phase 2: the IBM reference comparisons of every VGA mode (62 registers + AH=1Bh blocks per mode,
;     the DAC; in 0Dh-13h state block offsets 20h/21h against the marker vmset puts in, B0B-8: FAIL 2
;     on the current ROM, which writes 0040:0065h/0066h there, issue #411), the BIOS function tests, every listed VESA mode banked and linear, the VBE 2.0
;     functions, AH=0Eh text in every packed and direct colour mode (issues #74, #77, dtext: all PASS
;     on the current ROM, WARN 1 on a BIOS that draws nothing there with D2 = 0) and the other output
;     calls there (issue #74, doone: all PASS on the current ROM, SKIP where D2 = 0), the bench
;     observation section, and pass 2 (VGA modes right after a VESA mode: the one prevesa asks for
;     when 4F01h offers it, else the same mode banked, else 0101h; the line names the mode it set,
;     and a 4F02h refusal of a mode 4F01h offered is named on the line and fails with bit 80h, also
;     when it comes on the second mode set of a DAC check; a banked choice needs ModeAttributes
;     D6 clear, windowed access available).
;
; Test groups (/G): the tests are divided into eight groups, each named by its tag, so that a run
;   can be split (the emulator suite runs each group in a process of its own, src/emu/tests.py
;   validate.<tag>). Setup (the initial state, the mode 03h baseline, VRAM zeroed) and cleanup
;   (mode 03h vs the baseline) run in every run; no group reads what another one leaves behind.
;     post       the ROM checksum
;     core       phase 1 BIOS checks: mode-set clear, font load, scrolls, AH=09h, INFO timing lines
;     vgamodes   pass 1: every VGA mode and the Mode X family vs the IBM reference tables
;     biosfn     the VGA BIOS function tests
;     vesamodes  4F00h information, every listed VESA mode banked and linear
;     vesafn     the VBE function tests
;     bench      the bench observations (4F07 display start near the end, planar 102h pages)
;     pass2      pass 2: the VGA modes set right after a VESA mode
;   Without /G every group runs. A group left out prints one SKIP line at the start ("Group <tag>:
;   ...  SKIP: not selected (/G)"), so the summary counts it.
;
; Usage
;   VALIDATE [/V] [/S] [/G tag[,tag...]] > VALIDATE.LOG
;   /H (or /?) prints the parameters and the monitor note.
;   /S  silent: no start notice and monitor warning on stderr, no key press (for batch runs).
;   /V  debug log in VALIDATE.DBG (records: src/tools/common/vdebug.inc).
;   /G tag[,tag...]  run only these test groups (above); /G may be given more than once, an unknown
;   tag is a bad argument.
;   (The 2 MB VRAM test and its /Q moved to S3TESTS; a /Q given to VALIDATE is ignored.)
;   When stdout is a file, every test line is written and committed (INT 21h AH=40h then AH=68h)
;   before the next test starts, so after a freeze the last line in the log names the hung test.
;   Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = the environment check failed (no test ran).
;   Every test or step left out prints a line with its name, "SKIP:" and the reason, not counted as
;   a result; the summary line counts them ("Skipped: N").
;   Monitor: the test sets every listed VESA mode at its default rate (75 kHz at 1600x1200 at 60 Hz)
;   and the DPMS test stops the syncs for a moment. LCDs refuse what they cannot show; an old
;   fixed-frequency or low-end CRT can be damaged by a line frequency above its range. The start
;   notice on stderr says so and waits for a key (Esc cancels); /S skips both.
;
; Result lines:  <category column> <test name> ... <details>  PASS | FAIL xxxx | WARN xx | INFO
;   Categories: ROM (the image), MDA CGA EGA VGA (the IBM BIOS standards), VBE (VESA).
;
bits 16
org 0x100
%include "version.inc"
%include "vdebug.mac"
%include "testkit.mac"
; Test groups (/G, see the header): a bit each in [groups]
G_POST  equ 0x01
G_CORE  equ 0x02
G_VGAMODES equ 0x04
G_BIOSFN equ 0x08
G_VESAMODES equ 0x10
G_VESAFN equ 0x20
G_BENCH equ 0x40
G_PASS2 equ 0x80
G_VBE   equ G_VESAMODES|G_VESAFN|G_BENCH|G_PASS2   ; the groups that need a VESA BIOS

start:  jmp tk_main                     ; toolbox.inc: options, notice, /V, then tool_run

; tool_run: the header, the SKIP lines of the groups left out, then both phases (tk_main).
tool_run:
        PS 'VALIDATE ',VERSION,' - VGA/SVGA/VESA conformance test for video BIOSes',13,10
        PS 'Category column: ROM (image), MDA CGA EGA VGA (IBM BIOS standards), VBE (VESA).',13,10
        PS 'Values in detail lines: REG=actual(expected), masked to the bits under test.',13,10
        PS 'This tool holds only public-source checks; the chip checks are in the chip tool (S3TESTS).',13,10
        call envrep                     ; the environment check (toolbox.inc): failed, no test
        jc .r
        call gskips                     ; /G: a SKIP line per group left out
        call phase1
        call compat_run                 ; phase 2
.r:     ret

; tool_done: nothing of VALIDATE's own to put back (it changes no lock). mset_hook: nothing after a
; VGA mode set (vtshared.inc vmset).
tool_done:
mset_hook:
        ret

; tool_opt: VALIDATE has no options of its own (toolbox.inc tk_main): every other letter is ignored.
tool_opt:
        clc
        ret

; Phase 1: the POST and core BIOS tests.
phase1: test byte [groups],G_POST
        jz .core
        call t_rom
.core:  test byte [groups],G_CORE
        jz .r
        call t_vclr
        call t_font
        call t_scr13
        call t_txscr
        call t_ah09
        call t_plscr
        call t_time
.r:     ret

; Phase 2: the rest of the tests, as one run; each part runs when /G selects its
; group (the header), setup and cleanup always. The cut-down emulator builds (src/emu/tests.py,
; build_validate_*) cut this file at the same call lines.
compat_run:
        call setup
        mov byte [pass],1
        test byte [groups],G_VGAMODES
        jz .nv
        PS 13,10,'--- VGA BIOS modes vs IBM reference tables (VGATEST, IBM parameter table) ---',13,10
        call vga_pass
        call modex_all
.nv:    test byte [groups],G_BIOSFN
        jz .nf
        PS 13,10,'--- VGA BIOS functions ---',13,10
        call bios_tests
        call bios_more
.nf:    test byte [groups],G_VBE        ; none of the VESA groups: no VESA section
        jz .clean
        PS 13,10,'--- VESA BIOS ---',13,10
        cmp byte [novesa],1             ; no VESA BIOS (setup's 4F00): the 4F00 line, then one
        jne .vesa                       ; SKIP for the VBE tests and pass 2, which need VBE modes
        call novesa_lines
        jmp .clean
.vesa:  test byte [groups],G_VESAMODES
        jz .nm
        call vesa_global
        PS 13,10,'--- VESA modes (every listed mode, banked and linear) ---',13,10
        call vesa_modes                 ; reads the mode list vesa_global copied
.nm:    test byte [groups],G_VESAFN
        jz .nn
        PS 13,10,'--- VESA functions ---',13,10
        call vesa_func
        call vesa_more
.nn:    GCALL G_BENCH,bench_more        ; the bench observations
        test byte [groups],G_PASS2
        jz .clean
        mov byte [pass],2
        PS 13,10,'--- Pass 2: VGA modes set right after a VESA mode (leftover state) ---',13,10
        call vga_pass
        call modex_all
.clean:
        call cleanup
        ret

; ---------------- ROM checksum ----------------
; The 8-bit sum of C000:0000-7FFF (PCI 2.3 6.3.3.1.3, spec A ROM-1). VALIDATE reads no version text:
; the ROM's identification string is the ROM's own choice (spec A ROM-8), and a search for a vendor's
; sign-on convention stays on the dirty side (leak review of 21 November 2026).

t_rom:  push ds
        mov ax,0xC000
        mov ds,ax
        xor si,si
        xor bl,bl
        mov cx,0x8000
.s:     lodsb
        add bl,al
        loop .s
        pop ds
        mov dx,s_cks
        call puts
        mov al,bl
        call phex2
        cmp bl,0
        sete al
        call result
        ret

t_vclr: VS 'D:TEST vga clear'
        call vnl
        call vflush
        push es
        mov byte [tmp],0
        mov ax,0x0013
        int 0x10
        mov ax,0xA000
        mov es,ax
        xor di,di
        mov cx,0x8000
        mov ax,0x5555
        rep stosw
        mov ax,0x0013
        int 0x10
        xor di,di
        mov cx,0x8000
        xor ax,ax
        repe scasw
        je .m12
        or byte [tmp],1
.m12:   mov ax,0x0012
        int 0x10
        xor di,di                       ; write mode 0, map mask 0Fh: all planes
        mov cx,0x8000
        mov ax,0xAAAA
        rep stosw
        mov ax,0x0012
        int 0x10
        mov bl,0
.pl:    mov dx,0x3CE
        mov al,0x04
        mov ah,bl
        out dx,ax                       ; read map = plane BL
        xor di,di
        mov cx,0x8000
        xor ax,ax
        repe scasw
        je .pn
        or byte [tmp],2
.pn:    inc bl
        cmp bl,4
        jb .pl
        mov ax,0x0003
        int 0x10
        mov ax,0xB800
        mov es,ax
        xor di,di
        mov cx,0x4000
        mov ax,0x55AA
        rep stosw
        mov ax,0x0003
        int 0x10
        xor di,di
        mov cx,0x4000
        mov ax,0x0720
        repe scasw
        je .e
        or byte [tmp],4
.e:     pop es
        mov dx,s_vclr
        jmp bits_result

; ---------------- font load (p12: 32-bit) ----------------
; Mode 03h with AX=1114h: plane 2 holds the 8x16 font of AX=1130h BH=06h at 32 bytes per character;
; after AX=1112h the 8x8 font of BH=03h (8 bytes per character). The mode set loads the font with the
; same routine, plus the 9x16 alternates in 9-dot modes, which is why 1114h is used for the check. Plane 2 is read with SR04 = 06h, GR04 = 02h,
; GR05 = 00h, GR06 = 04h; the next mode set puts them back. Fail bits: 1 8x16, 2 8x8.

t_font: VS 'D:TEST font load'
        call vnl
        call vflush
        mov byte [tmp],0
        mov ax,0x0003
        int 0x10
        mov ax,0x1114                   ; 8x16 (the mode set adds the 9x16 alternates in 9-dot modes)
        xor bl,bl
        int 0x10
        mov bh,6
        mov cx,16
        call fchk
        jz .f8
        or byte [tmp],1
.f8:    mov ax,0x1112
        xor bl,bl
        int 0x10
        mov bh,3
        mov cx,8
        call fchk
        jz .e
        or byte [tmp],2
.e:     mov ax,0x0003
        int 0x10
        mov dx,s_font
        jmp bits_result

; Plane 2 against the BIOS font table BH (AX=1130h), CX bytes per character -> ZF=1 when equal.

fchk:   push ds
        push es
        push cx
        mov ax,0x1130
        int 0x10                        ; ES:BP = table
        pop cx
        push es
        pop ds
        mov si,bp
        push cx
        mov dx,0x3C4
        mov ax,0x0604
        out dx,ax
        mov dx,0x3CE
        mov ax,0x0204
        out dx,ax
        mov ax,0x0005
        out dx,ax
        mov ax,0x0406
        out dx,ax
        pop cx
        mov ax,0xA000
        mov es,ax
        xor di,di
        mov bx,256
.c:     push cx
        push di
        repe cmpsb
        pop di
        pop cx
        jne .r
        add di,32
        dec bx
        jnz .c
.r:     pop es
        pop ds
        ret

; ---------------- mode 13h scroll ----------------
; A000 is filled with (7x + 13y) mod 256, then each case is checked pixel by pixel against the same
; formula: A AH=06h AL=1 full screen, fill 1Fh; B AH=06h AL=2 rows 3-10, columns 5-20, fill 05h;
; C AH=07h AL=1 the same window, fill 44h; D AH=06h AL=0 rows 1-3, columns 2-4, fill 33h; E an
; AH=0Eh line feed on the last row, which scrolls the screen too: EAX bits 31-16 must come back as the
; caller had them (5A5Ah), as in the other cases (the caller's registers are kept, project design choice).
; Fail bits 1 A, 2 B, 4 C, 8 D, 10h E.

t_scr13:
        VS 'D:TEST mode 13h scroll'
        call vnl
        call vflush
        mov byte [tmp],0
        mov si,scrtab
.n:     cmp word [si],0
        je .e
        push si
        mov ax,0x0013
        int 0x10
        call fill13
        mov ax,[si]
        mov bx,[si+2]
        mov cx,[si+4]
        mov dx,[si+6]
        int 0x10
        pop si
        push si
        call chk13
        pop si
        jz .ok
        mov al,[si+19]                  ; fail bit (the byte after the 0 at +18)
        or [tmp],al
.ok:    add si,20
        jmp .n
.e:     mov ax,0x0013                   ; E: AH=0Eh line feed on the last row keeps EAX bits 31-16
        int 0x10
        mov ah,0x02
        xor bh,bh
        mov dx,0x1827
        int 0x10
        mov eax,0x5A5A0E0A
        mov bx,0x0007
        int 0x10
        shr eax,16
        cmp ax,0x5A5A
        je .ee
        or byte [tmp],0x10
.ee:    mov dx,s_scr
        jmp bits_result

fill13: push es
        mov ax,0xA000
        mov es,ax
        xor di,di
        xor dx,dx                       ; y
.y:     mov ax,dx
        imul ax,ax,13
        mov cx,320
.x:     stosb
        add al,7
        loop .x
        inc dx
        cmp dx,200
        jb .y
        pop es
        ret

; SI = case: +8 x0, +10 x1, +12 y0, +14 y1, +16 shift (lines, + = up, - = down), +3 fill (BH). ZF=1 when
; every pixel is as expected.

chk13:  push es
        mov ax,0xA000
        mov es,ax
        xor di,di
        xor bp,bp                       ; y
.y:     xor cx,cx                       ; x
.x:     mov bx,bp                       ; BX = source line for an unchanged pixel
        cmp cx,[si+8]
        jb .p
        cmp cx,[si+10]
        ja .p
        cmp bp,[si+12]
        jb .p
        cmp bp,[si+14]
        ja .p
        mov ax,[si+16]
        or ax,ax
        js .dn
        mov bx,[si+14]                  ; up: lines y0..y1-shift come from y+shift, the rest is fill
        sub bx,ax
        cmp bp,bx
        jg .fl
        mov bx,bp
        add bx,ax
        jmp .p
.dn:    neg ax                          ; down: lines y0+shift..y1 come from y-shift
        mov bx,[si+12]
        add bx,ax
        cmp bp,bx
        jl .fl
        mov bx,bp
        sub bx,ax
.p:     mov ax,bx                       ; expected (7x + 13 * source line) mod 256
        imul ax,ax,13
        mov dx,cx
        imul dx,dx,7
        add ax,dx
        jmp .c
.fl:    mov al,[si+3]
.c:     cmp al,[es:di]
        jne .r
        inc di
        inc cx
        cmp cx,320
        jb .x
        inc bp
        cmp bp,200
        jb .y
        xor ax,ax                       ; ZF=1
.r:     pop es
        ret

scrtab: ;   AX      BX      CX      DX      x0  x1   y0  y1   shift  -   bit
        dw 0x0601, 0x1F00, 0x0000, 0x1827, 0,  319, 0,  199,  8
        db 0, 1
        dw 0x0602, 0x0500, 0x0305, 0x0A14, 40, 167, 24, 87,   16
        db 0, 2
        dw 0x0701, 0x4400, 0x0305, 0x0A14, 40, 167, 24, 87,   -8
        db 0, 4
        dw 0x0600, 0x3300, 0x0102, 0x0304, 16, 39,  8,  31,   24
        db 0, 8
        dw 0

; ---------------- text scroll (p13: 32-bit fills and window moves) ----------------
; Mode 03h. B800 is filled with the cell word P(c, r) = (7c + 13r) mod 256 | ((5c + 11r) mod 128) << 8,
; then each case is checked cell by cell against the same formula (fill: 20h with attribute BH):
; A AH=06h AL=1 full screen, fill 1Fh; B AH=07h AL=2 full screen, fill 07h; C AH=06h AL=2 rows 3-10,
; columns 5-20 (even width), fill 70h; D AH=07h AL=1 rows 3-10, columns 5-21 (odd width), fill 4Eh;
; E AH=06h AL=0 rows 1-3, columns 2-4, fill 33h; F AH=06h AL=0 full screen, fill 07h; G AH=07h AL=3
; rows 2-9, column 1 (one cell wide), fill 2Ah. Fail bits 1 A, 2 B, 4 C, 8 D, 10h E, 20h F, 40h G.

t_txscr:
        VS 'D:TEST text scroll'
        call vnl
        call vflush
        mov byte [tmp],0
        mov si,txstab
.n:     cmp word [si],0
        je .e
        push si
        mov ax,0x0003
        int 0x10
        call filltx
        mov ax,[si]
        mov bx,[si+2]
        mov cx,[si+4]
        mov dx,[si+6]
        int 0x10
        pop si
        push si
        call chktx
        pop si
        jz .ok
        mov al,[si+19]                  ; fail bit (the byte after the 0 at +18)
        or [tmp],al
.ok:    add si,20
        jmp .n
.e:     mov ax,0x0003
        int 0x10
        mov dx,s_txs
        jmp bits_result

; B800:0000 = P(c, r) for 80 x 25 cells.

filltx: push es
        mov ax,0xB800
        mov es,ax
        xor di,di
        xor dx,dx                       ; r
.r:     xor cx,cx                       ; c
.c:     call ptx
        stosw
        inc cx
        cmp cx,80
        jb .c
        inc dx
        cmp dx,25
        jb .r
        pop es
        ret

; AX = P(CX, DX) (column CX, row DX)

ptx:    push bx
        mov ax,cx
        imul ax,ax,7
        mov bx,dx
        imul bx,bx,13
        add al,bl                       ; character
        mov bx,cx
        imul bx,bx,5
        push dx
        imul dx,dx,11
        add bl,dl
        pop dx
        and bl,0x7F
        mov ah,bl                       ; attribute
        pop bx
        ret

; SI = case: +8 c0, +10 c1, +12 r0, +14 r1, +16 shift (rows, + = up, - = down, 99 = clear), +3 fill
; attribute (BH). ZF=1 when every cell is as expected.

chktx:  push es
        mov ax,0xB800
        mov es,ax
        xor di,di
        xor dx,dx                       ; r
.r:     xor cx,cx                       ; c
.c:     push dx                         ; DX = source row for an unchanged cell
        cmp cx,[si+8]
        jb .p
        cmp cx,[si+10]
        ja .p
        cmp dx,[si+12]
        jb .p
        cmp dx,[si+14]
        ja .p
        mov ax,[si+16]
        or ax,ax
        js .dn
        mov bx,[si+14]                  ; up: rows r0..r1-shift come from r+shift, the rest is fill
        sub bx,ax
        cmp dx,bx
        jg .fl
        add dx,ax
        jmp .p
.dn:    neg ax                          ; down: rows r0+shift..r1 come from r-shift
        mov bx,[si+12]
        add bx,ax
        cmp dx,bx
        jl .fl
        sub dx,ax
.p:     call ptx
        jmp .k
.fl:    mov al,0x20
        mov ah,[si+3]
.k:     pop dx
        cmp ax,[es:di]
        jne .x
        add di,2
        inc cx
        cmp cx,80
        jb .c
        inc dx
        cmp dx,25
        jb .r
        xor ax,ax                       ; ZF=1
.x:     pop es
        ret

txstab: ;   AX      BX      CX      DX      c0  c1  r0  r1  shift  -   bit
        dw 0x0601, 0x1F00, 0x0000, 0x184F, 0,  79, 0,  24, 1
        db 0, 1
        dw 0x0702, 0x0700, 0x0000, 0x184F, 0,  79, 0,  24, -2
        db 0, 2
        dw 0x0602, 0x7000, 0x0305, 0x0A14, 5,  20, 3,  10, 2
        db 0, 4
        dw 0x0701, 0x4E00, 0x0305, 0x0A15, 5,  21, 3,  10, -1
        db 0, 8
        dw 0x0600, 0x3300, 0x0102, 0x0304, 2,  4,  1,  3,  99
        db 0, 0x10
        dw 0x0600, 0x0700, 0x0000, 0x184F, 0,  79, 0,  24, 99
        db 0, 0x20
        dw 0x0703, 0x2A00, 0x0201, 0x0901, 1,  1,  2,  9,  -3
        db 0, 0x40
        dw 0

; ---------------- AH=09h in text modes (p13: 32-bit stores) ----------------
; Mode 03h, B800 filled with P(c, r) as in the text scroll test. AH=09h 'Q' attribute 1Eh at row 5,
; column 10 with CX = 1, 2, 3, 5 and 80 (fail bits 1, 2, 4, 8, 10h), and on page 1 (B800:1000) with
; CX = 3 (fail bit 20h, the BIOS's code path for pages above 0): CX cells become 1E51h, every other
; cell keeps P(c, r) (the cells of a count running past the row continue on the next rows, as on
; the IBM BIOS).

t_ah09: VS 'D:TEST AH=09h text'
        call vnl
        call vflush
        mov byte [tmp],0
        mov si,ah09tab
.n:     cmp word [si],0
        je .e
        push si
        mov ax,0x0003
        int 0x10
        call filltx
        mov ax,[si+4]                   ; page
        mov ah,0x05
        int 0x10
        mov ah,0x02
        mov bh,[si+4]
        mov dx,0x050A
        int 0x10
        mov ax,0x0951
        mov bl,0x1E
        mov bh,[si+4]
        mov cx,[si]
        int 0x10
        mov ax,0x0500
        int 0x10
        pop si
        push si
        call chk09
        pop si
        jz .ok
        mov al,[si+2]
        or [tmp],al
.ok:    add si,6
        jmp .n
.e:     mov ax,0x0003
        int 0x10
        mov dx,s_ah09
        jmp bits_result

; SI = case: +0 count, +4 page. Page 0 cells are P(c, r) except the CX cells from (10, 5); page 1
; (filltx only filled B800:0000-0F9F, page 1 starts at 1000h): its CX cells from (10, 5) are 1E51h.

chk09:  push es
        mov ax,0xB800
        mov es,ax
        cmp byte [si+4],0
        jne .pg1
        xor di,di
        xor dx,dx
.r:     xor cx,cx
.c:     mov ax,dx                       ; cell index r * 80 + c
        imul ax,ax,80
        add ax,cx
        sub ax,5 * 80 + 10
        jb .p
        cmp ax,[si]
        jae .p
        mov ax,0x1E51
        jmp .k
.p:     call ptx
.k:     cmp ax,[es:di]
        jne .x
        add di,2
        inc cx
        cmp cx,80
        jb .c
        inc dx
        cmp dx,25
        jb .r
        xor ax,ax
        jmp .x
.pg1:   mov di,0x1000 + (5 * 80 + 10) * 2
        mov cx,[si]
.q:     cmp word [es:di],0x1E51
        jne .x
        add di,2
        loop .q
        xor ax,ax
.x:     pop es
        ret

ah09tab: ;  count, fail bit, 0, page
        dw 1
        db 1, 0
        dw 0
        dw 2
        db 2, 0
        dw 0
        dw 3
        db 4, 0
        dw 0
        dw 5
        db 8, 0
        dw 0
        dw 80
        db 0x10, 0
        dw 0
        dw 3
        db 0x20, 0
        dw 1
        dw 0

; ---------------- planar scroll (p13: 32-bit set/reset fills) ----------------
; Modes 12h (80 bytes x 480 lines, 16-line characters) and 0Dh (40 x 200, 8-line characters), with
; the geometry taken from the BIOS data area (44Ah columns, 485h character height, 484h rows - 1).
; Every plane p is filled with Q(p, x, y) = (7x + 13y + 85p) mod 256 (x byte column, y scan line), then
; each case is checked byte by byte in all four planes (fill: FFh in the planes of the colour BH, else
; 00h). Mode 12h: A AH=06h AL=1 full screen, colour 0Eh; B AH=07h AL=2 full screen, 05h; C AH=06h
; AL=3 rows 3-10, columns 5-20, 0Ah; D AH=07h AL=1 rows 3-10, columns 5-22 (18 bytes, not a multiple of
; 4), 03h; E AH=06h AL=0 rows 1-3, columns 2-4, 0Fh; F AH=06h AL=0 full screen, 09h. Mode 0Dh: G AH=06h
; AL=1 full screen, 0Ch; H AH=07h AL=1 rows 3-10, columns 5-22, 06h. Fail bits 1 A, 2 B, 4 C, 8 D,
; 10h E, 20h F, 40h G, 80h H.

t_plscr:
        VS 'D:TEST planar scroll'
        call vnl
        call vflush
        mov si,plstab
        mov dx,s_pls
        jmp plrun                       ; vtshared.inc (S3TESTS runs the S3 mode 6Ah cases)

plstab: ;   AX      BX      CX      DX      c0  c1  r0  r1  shift  -   bit  mode
        dw 0x0601, 0x0E00, 0x0000, 0x1D4F, 0,  79, 0,  29, 1
        db 0, 1
        dw 0x12
        dw 0x0702, 0x0500, 0x0000, 0x1D4F, 0,  79, 0,  29, -2
        db 0, 2
        dw 0x12
        dw 0x0603, 0x0A00, 0x0305, 0x0A14, 5,  20, 3,  10, 3
        db 0, 4
        dw 0x12
        dw 0x0701, 0x0300, 0x0305, 0x0A16, 5,  22, 3,  10, -1
        db 0, 8
        dw 0x12
        dw 0x0600, 0x0F00, 0x0102, 0x0304, 2,  4,  1,  3,  99
        db 0, 0x10
        dw 0x12
        dw 0x0600, 0x0900, 0x0000, 0x1D4F, 0,  79, 0,  29, 99
        db 0, 0x20
        dw 0x12
        dw 0x0601, 0x0C00, 0x0000, 0x1827, 0,  39, 0,  24, 1
        db 0, 0x40
        dw 0x0D
        dw 0x0701, 0x0600, 0x0305, 0x0A16, 5,  22, 3,  10, -1
        db 0, 0x80
        dw 0x0D
        dw 0
t_time: VS 'D:TEST timings'
        call vnl
        call vflush
        mov byte [vquiet],1
        call pit2
        mov dx,s_t03
        mov bx,tm_03
        call time3
        mov dx,s_t101
        mov bx,tm_101
        call time3
        mov ax,0x4F02
        mov bx,0x0101
        int 0x10
        mov dx,s_t05
        mov bx,tm_05
        call time3
        mov ax,0x0013
        int 0x10
        mov dx,s_tscr
        mov bx,tm_scr
        call time3
        mov ax,0x0003
        int 0x10
        mov dx,s_ttcl
        mov bx,tm_tcl
        call time3
        mov ax,0x0012
        int 0x10
        mov dx,s_tpcl
        mov bx,tm_pcl
        call time3
        mov ax,0x0003
        int 0x10
        mov byte [vquiet],0
        call pit3                       ; /V keeps mode 2 for its call timing (vdone restores)
        ret

; DX = line text, BX = routine to time. Prints "text <ms or us with one decimal>  INFO".

time3:  push dx
        mov dword [tmin],0xFFFFFFFF
        mov cx,3
.l:     push cx
        push bx
        call tstamp
        mov [tst],eax
        call bx
        call tstamp
        sub eax,[tst]
        cmp eax,[tmin]
        jae .n
        mov [tmin],eax
.n:     pop bx
        pop cx
        loop .l
        pop dx
        call puts
        mov eax,[tmin]                  ; tenths: counts * 10000 / 1193182
        mov ecx,10000
        mul ecx
        mov ecx,1193182
        div ecx
        call pdec10
        mov al,2
        call ccount
        mov dx,s_tinfo
        call puts
        ret

; EAX = BIOS tick * 65536 + PIT channel 0 counts elapsed in this tick (mode 2: counts down by 1).

tstamp: push es
        push bx
        push dx
        xor ax,ax
        mov es,ax
.r:     mov bx,[es:0x46C]
        call rdcnt
        mov dx,ax
        cmp bx,[es:0x46C]
        jne .r
        mov ax,bx
        shl eax,16
        mov ax,0xFFFF
        sub ax,dx
        pop dx
        pop bx
        pop es
        ret

tm_03:  mov ax,0x0003
        int 0x10
        ret

tm_101: mov ax,0x4F02
        mov bx,0x0101
        int 0x10
        ret

tm_05:  mov cx,1000
.l:     push cx
        mov ax,0x4F05
        xor bx,bx
        mov dx,cx
        and dx,7
        int 0x10
        pop cx
        loop .l
        ret

tm_scr: mov ax,0x0601
        mov bx,0x0700
        xor cx,cx
        mov dx,0x1827
        int 0x10
        ret

tm_tcl: mov ax,0x0600
        mov bx,0x0700
        xor cx,cx
        mov dx,0x184F
        int 0x10
        ret

tm_pcl: mov ax,0x0600
        mov bx,0x0100
        xor cx,cx
        mov dx,0x1D4F
        int 0x10
        ret

; Known starting point. INFO: the registers as found. Then mode 03, a baseline snapshot of the
; registers in statelist, and all of VRAM zeroed through the 64 KB window (fail bit 1: 4F02 101h failed).

setup:  ; log what the card looked like, then put it into a known state
        TB C_VGA,'Initial state: mode '
        mov al,[omode]
        call phex2
        PS ' rows '
        movzx eax,byte [orows]
        inc eax
        call pdec
        call sp1
        mov si,showlist
.l:     lodsw
        cmp ax,0xFFFF
        je .d
        push ax
        call pname
        mov al,'='
        call putc
        pop ax
        call readreg
        call phex2
        call sp1
        cmp byte [col],70
        jb .l
        PS 13,10,'      '
        jmp .l
.d:     mov byte [infoflag],1
        call tend
        TB C_VGA,'Setup: mode 03, baseline, VRAM zeroed'
        call flush
        mov ax,3
        int 0x10
        mov si,statelist
        mov cx,STATEN
        mov di,basesnap
        call snap
        mov dword [vbeinfo],'VESA'
        mov ax,0x4F00
        mov di,vbeinfo
        int 0x10
        mov [novax],ax
        cmp ax,0x004F
        je .v
        mov byte [novesa],1             ; no VESA BIOS: no banked window to zero VRAM through, and
        mov word [banks],0              ; no memory size from 4F00
        mov ax,3
        int 0x10
        call tdots
        PS 'VRAM not zeroed: no VESA BIOS (4F00)'
        mov byte [infoflag],1
        call tend
        ret
.v:     mov ax,[vbeinfo+0x12]
        mov [banks],ax
        mov ax,[vbeinfo+4]              ; VBE version: the VBE 2.0 functions are tested from 2.0 on
        mov [vbever],ax
        call zero_vram
        jnc .z
        FAILB 1
.z:     mov ax,3
        int 0x10
        call tdots
        movzx eax,word [banks]
        shl eax,6
        call pdec
        PS 'KB zeroed'
        call tend
        ret

; Leave the card in a known state. Mode 03 must give the same registers as the baseline from setup
; (WARN 01 if not, the differences are printed), then VRAM is zeroed again (fail 1) and mode 03 set.
; The standard registers only: the S3 extensions after the tests (the old fail 4 here) and the S3
; registers against their baseline are S3TESTS's cleanup.

cleanup:
        PS 13,10,'--- Final state ---',13,10
        TB C_VGA,'Mode 03 after all tests vs baseline'
        call flush
        mov ax,3
        int 0x10
        call tdots
        mov si,statelist
        mov cx,STATEN
        mov di,snapA
        call snap
        mov si,statelist
        mov cx,STATEN
        mov bx,snapA
        mov di,basesnap
        mov dx,0
        call cmpsnap
        cmp byte [mm_n],0
        je .s
        PS 'leftover from the tests'
        WARNB 1
.s:     call tend
        TB C_VGA,'Cleanup: VRAM zeroed, mode 03'
        call flush
        cmp byte [novesa],1             ; no VESA BIOS: no banked window, VRAM left as it is
        je .nz
        call zero_vram
        jnc .z
        FAILB 1
.z:     mov ax,3
        int 0x10
        call tdots
        call tend
        ret
.nz:    mov ax,3
        int 0x10
        call tdots
        PS 'VRAM not zeroed: no VESA BIOS (4F00)'
        mov byte [infoflag],1
        call tend
        ret

; No VESA BIOS (setup's 4F00 did not return 004Fh): the 4F00 line fails once with what came back,
; and the VBE tests and pass 2 (VGA modes after a VESA mode) are one SKIP line instead of a FAIL
; per test read from a block the BIOS never filled.
novesa_lines:
        TB C_VBE,'4F00 VESA BIOS information'
        call tdots
        PS 'no VESA BIOS (AX='
        mov ax,[novax]
        call phex4
        PS ')'
        FAILB 1
        call tend
        SKIPL C_VBE,'VESA modes, functions, bench, pass 2','no VESA BIOS (4F00)'
        ret

; The /G tags and their bits (the header lists what each group holds); dw 0 ends the table.
grptab: dw G_POST,gt_post, G_CORE,gt_core, G_VGAMODES,gt_vgamodes, G_BIOSFN,gt_biosfn
        dw G_VESAMODES,gt_vesamodes, G_VESAFN,gt_vesafn, G_BENCH,gt_bench, G_PASS2,gt_pass2
        dw 0
gt_post db 'post',0
gt_core db 'core',0
gt_vgamodes db 'vgamodes',0
gt_biosfn db 'biosfn',0
gt_vesamodes db 'vesamodes',0
gt_vesafn db 'vesafn',0
gt_bench db 'bench',0
gt_pass2 db 'pass2',0

; gskips: one SKIP line for each group /G leaves out (nothing is left out silently), in the category
; of most of its tests. Keeps no registers.
gskips: test byte [groups],G_POST
        jnz .1
        SKIPL 0,'Group post: ROM checksum','not selected (/G)'
.1:     test byte [groups],G_CORE
        jnz .2
        SKIPL C_VGA,'Group core: mode-set clear, font load, scrolls, AH=09h, timing','not selected (/G)'
.2:     test byte [groups],G_VGAMODES
        jnz .3
        SKIPL C_VGA,'Group vgamodes: VGA modes and Mode X vs IBM tables','not selected (/G)'
.3:     test byte [groups],G_BIOSFN
        jnz .4
        SKIPL C_VGA,'Group biosfn: VGA BIOS functions','not selected (/G)'
.4:     test byte [groups],G_VESAMODES
        jnz .5
        SKIPL C_VBE,'Group vesamodes: 4F00h, VESA modes','not selected (/G)'
.5:     test byte [groups],G_VESAFN
        jnz .6
        SKIPL C_VBE,'Group vesafn: VESA functions','not selected (/G)'
.6:     test byte [groups],G_BENCH
        jnz .7
        SKIPL C_VBE,'Group bench: bench observations','not selected (/G)'
.7:     test byte [groups],G_PASS2
        jnz .8
        SKIPL C_VGA,'Group pass2: VGA modes after a VESA mode','not selected (/G)'
.8:     ret

; registers shown in the initial state line: the standard ones a mode set programs (the S3 registers
; are in S3TESTS's initial state line)
showlist: db 0,0, 2,0x01, 2,0x04, 3,0x09, 3,0x13, 3,0x14, 3,0x17, 5,0x05, 5,0x06
        dw 0xFFFF
; registers compared between the start and the end (mode 03 both times): MISC, SR01-04, CR00-18,
; GR05, GR06 and AR10 (the S3 part of the old list is S3TESTS's: s3state)

statelist: db 0,0, 2,1, 2,2, 2,3, 2,4
%assign i 0
%rep 25
        db 3,i
%assign i i+1
%endrep
        db 5,5, 5,6, 4,0x10
STATEN  equ ($-statelist)/2

; ======================================================================
; VGA pass

; All entries of vgaref: modes 00h-06h, 0Dh, 0Eh, 10h-13h at 400/480 lines, then 07h and 0Fh last (a
; mono mode changes the 0065h/0066h the next mode set leaves). VGATEST has no 350-line variants, so
; vgaref has none since the leak review of 21 November 2026 (a memtype with bit 7 set would still be
; set at 350 lines below). Run twice: pass 1 from a clean state, pass 2 right after a VESA mode (prevesa).

vga_pass:
        mov word [vi],0
.l:     mov ax,[vi]
        cmp ax,VGAN
        jae .d
        imul si,ax,VENT
        add si,vgaref
        mov [ent],si
        call vga_one
        inc word [vi]
        jmp .l
.d:     ret

; One VGA mode against the IBM reference. Fail bits:
;   1  MISC, FEAT or CRTC register (CR00-18) differs from IBM: the 27 places vgamask marks, the
;      registers VGATEST's tables give (detail lines show which); VGATEST gives no sequencer,
;      attribute or graphics controller values, so those are not compared (leak review, 21 Nov 2026)
;   2  AH=1Bh state block differs from IBM (bit 4 of +2Dh ignored), or AH=0Fh mode/columns/page wrong;
;      in 0Dh-13h offsets 20h and 21h (0040:0065h, 0040:0066h) must hold the marker BDAMARK that vmset
;      puts in before the mode set: a mode set of those modes leaves both bytes as they were (B0B-8,
;      BDA-10, BDA-11, decision B0B-KEEP). Source: VGATEST itself; its colour and mono runs give
;      different values for the same modes there (1Eh/3Fh, set by 06h, the mode before 0Dh in
;      DSTATE.COL; 29h/30h, set by 07h, in DSTATE.MON)
;   4  (not used since issue #253: an S3 extension still on is S3TESTS's line of the mode)
;   8  measured refresh more than 1.5 Hz from the reference (70 Hz, 60 Hz for 11h/12h)
;   10 memory test of the mode's video memory failed
;   20 default DAC not loaded as IBM does: 256-colour table (13h), CGA palette (04h-06h, 0Dh, 0Eh),
;      EGA palette (all others, also in 350-line text); the same entry wrong on a second read and
;      again after the mode set is made a second time (dac_mode). In 07h and 0Fh a palette other
;      than the mono formula (dac_mono) is warn bit 1 instead
;   40 measured refresh does not match the rate predicted from the standard CRTC and clock
;      registers (predict: MISC clock select 0 or 1, SR01, CR00, CR06, CR07)
;   80 pass 2: 4F02h refused the VESA mode set before, which 4F01h reported as supported (pvchk)
; Warn bit 1: mode 10h and 0Fh report 21 rows / 16 lines in AH=1Bh, a BIOS without an 8x14 font
;   (IBM's MODE-5 text grid of the 350-line graphics modes is 25 rows / 14 lines); in 07h and
;   0Fh also a default DAC that is not the mono palette (dac_mono: IBM's is not published).
; Warn bit 2: a default DAC entry read wrong once, right on the second read (a port read glitch).
; Warn bit 4: a default DAC entry wrong on two reads, right after the mode set again (a DAC write
;   that did not land once). Neither is the BIOS's table: it loaded the right value the second time.
; An entry with memtype bit 7 would select 350 scan lines with AH=12h BL=30h AL=01h first (none now).
; Expect PASS for every entry: the ROM has the 8x14 font and AH=1Bh, so no WARN 01 either.

vga_one:
        mov si,[ent]
        mov al,[si]
        call modecat
        TBK 'Mode '
        mov si,[ent]
        mov al,[si]
        call phex2
        PS 'h'
        test byte [si+1],0x80
        jz .s1
        PS ' 350'
.s1:    cmp byte [pass],2
        jne .s2
        mov si,[vi]
        shl si,1
        mov ax,[prevesa+si]
        call pvset                      ; the VESA mode it sets before (4F01 list), printed
.s2:    call flush
        call pvclr
        call vmset
        call pvchk
        call tdots
        ; standard registers vs IBM
        mov si,vgalist
        mov cx,62
        mov di,snapA
        call snap
        mov si,vgalist
        mov cx,62
        mov bx,snapA
        mov di,[ent]
        add di,5
        mov dx,1
        mov bp,vgamask                  ; only the places VGATEST establishes
        call cmpsnapm
        ; AH=1B dynamic state vs IBM
        mov di,dsbuf
        mov cx,32
        xor ax,ax
        rep stosw
        mov di,dsbuf
        xor bx,bx
        mov ah,0x1B
        int 0x10
        mov dword [vtag],'1B  '         ; /V: the state block
        mov si,dsbuf
        mov cx,64
        call vblk
        mov si,dsbuf+4
        mov di,[ent]
        add di,67
        mov cx,47
        mov bl,4
.dl:    mov al,[si]
        mov ah,[di]
        cmp bl,0x20                     ; 20h/21h (0040:0065h/0066h) in 0Dh-13h: the marker vmset
        jb .dk                          ; put in before the mode set, kept (B0B-8); VGATEST's
        cmp bl,0x21                     ; records there are what the mode before them left
        ja .dk
        push si
        mov si,[ent]
        cmp byte [si],0x0D
        pop si
        jb .dk
        mov ah,BDAMARK
.dk:    cmp bl,0x2D
        jne .dc
        and ax,0xEFEF                   ; bit 4 cursor emulation flag: reporting detail
.dc:    cmp al,ah
        je .dn
        push si
        mov si,[ent]
        cmp byte [si],0x10
        je .d10
        cmp byte [si],0x0F
        pop si
        jne .dfl
        jmp .dfont
.d10:   pop si
.dfont: cmp bl,0x22
        je .dkn
        cmp bl,0x23
        jne .dfl
.dkn:   WARNB 1                         ; mode 10h and 0Fh: the 8x14 font of the 350-line modes
        jmp .dn                          ; is missing, the 8x16 font gives 21 rows / 16 lines (known)
.dfl:   push bx
        mov bh,ah                       ; expected (the marker at 20h/21h in 0Dh-13h)
        mov ah,bl
        mov bl,al
        mov al,6
        call mm_add
        pop bx
        FAILB 2
.dn:    inc si
        inc di
        inc bl
        loop .dl
        ; AH=0F
        mov ah,0x0F
        int 0x10
        mov si,[ent]
        mov cl,[si+68]                  ; columns from AH=1B reference
        cmp al,[si]
        jne .f0
        cmp ah,cl
        jne .f0
        or bh,bh
        jz .ext
.f0:    FAILB 2
        mov bl,al
        mov bh,[si]
        mov ax,0x0007
        call mm_add
        ; refresh
.ext:   call measure
        mov [hz],ax
        mov si,[ent]
        movzx bx,byte [si+2]
        imul bx,bx,10
        sub ax,bx
        jns .p
        neg ax
.p:     cmp ax,15
        jbe .m1
        FAILB 8
.m1:    call predict
        mov [phz],ax
        call cmphz                      ; -> fail 40 / warn
        jnc .m2
        FAILB 0x40
.m2:    PS 'Hz '
        movzx eax,word [hz]
        call pdec10
        mov al,'/'
        call putc
        movzx eax,word [phz]
        call pdec10
        call lineinfo
        ; default DAC loaded by the mode set, as the IBM VGA BIOS does it:
        ; 13h the 256-colour table, 04h-06h/0Dh/0Eh (200 lines) the CGA palette, 07h/0Fh the mono
        ; palette (dac_mono; another palette is warned, not failed), all others the EGA palette
        mov si,[ent]
        mov al,[si]
        cmp al,0x13
        jne .d0
        call dac_256
        jmp .mem
.d0:    cmp al,0x07
        je .dm
        cmp al,0x0F
        je .dm
.dg:    mov byte [cgapal],0
        cmp al,4
        jb .de
        cmp al,6
        jbe .dcg
        cmp al,0x0D
        jb .de
        cmp al,0x0E
        ja .de
.dcg:   mov byte [cgapal],1
.de:    call dac_ega
        jmp .mem
.dm:    call dac_mono
        test word [fails],0x20
        jz .mem
        and word [fails],0xFFDF        ; another mono palette: WARN, not FAIL
        WARNB 1                         ; IBM's mode 07h/0Fh DAC is not published (dac_mono): warn not fail
.mem:   mov si,[ent]
        mov al,[si+1]
        and al,0x7F
        mov cx,[si+3]
        call memtest
        jnc .e
        FAILB 0x10
.e:     call pvchk                      ; a refusal of the DAC check's second mode set
        mov si,[ent]
        test byte [si+1],0x80
        jz .e5
        mov ax,0x1202                   ; back to 400 scan lines for the following modes
        mov bl,0x30
        int 0x10
.e5:    call tend
        ret

; DAC 0-63 after the mode set. [cgapal]=0: EGA 64-colour palette, colour bits 5-0 = r g b R G B,
; component = 2Ah * (R, G or B bit 2-0) + 15h * (r, g or b bit 5-3).
; [cgapal]=1: CGA palette of the 200-line modes, bits 2-0 = R G B, bit 4 = intensity (+15h on all
; three), bits 3 and 5 ignored, and colour 6 is brown (green 15h instead of 2Ah).
; Builds the 64 expected entries in dacexp, then dac_mode checks them (fail 20, warn 2/4).

dac_ega:
        xor bx,bx
        mov di,dacexp
.l:     mov ax,0x2004                   ; red: 2Ah if bit 2, 15h if bit 5
        call dexp
        mov [di],dl
        mov ax,0x1002                   ; green: bits 1 and 4
        call dexp
        cmp byte [cgapal],1
        jne .g
        mov cl,bl
        and cl,0x17
        cmp cl,6
        jne .g
        mov dl,0x15                     ; CGA brown
.g:     mov [di+1],dl
        mov ax,0x0801                   ; blue: bits 0 and 3
        call dexp
        mov [di+2],dl
        add di,3
        inc bx
        cmp bx,64
        jb .l
        mov si,dacexp
        mov cx,64
        jmp dac_mode

; Modes 07h/0Fh: the mono palette, a formula: entry i grey (R=G=B) = 2Ah if bit 3 + 15h if bit 4. In
; these modes the palette registers put out bit 3 video and bit 4 intensify (Ferraro Tables 6.4, 8.3,
; 11.8: AR 08h normal, 18h intense), at the two levels of the EGA palette (Ferraro 8.2.11). VGATEST's
; DAC.MON is a ramp for the 16-colour values 00h-0Fh, whose entries 08h/18h (0Eh/1Ch) make
; MDA text dark, so it is not the reference. IBM's mode 07h DAC is not published: another palette is
; WARN 1, not FAIL (vga_one). Entries 0-63, as dac_ega does.

dac_mono:
        xor bx,bx
        mov di,dacexp
        mov byte [cgapal],0
.l:     mov ax,0x1008                   ; 2Ah if bit 3, 15h if bit 4
        call dexp
        mov [di],dl
        mov [di+1],dl
        mov [di+2],dl
        add di,3
        inc bx
        cmp bx,64
        jb .l
        mov si,dacexp
        mov cx,64
        jmp dac_mode

; Mode 13h: DAC 0-247 must equal IBM's default table (248-255 are 0 in IBM and not compared).

dac_256:
        mov si,dac_col
        mov cx,248
        ; fall through

; Default DAC of the mode just set against the expected table (vga_one, bit 20 and warn 2/4).
; In: SI -> expected entries (R, G, B), CX = number of entries from 0. dacconf reads the DAC; a
; mismatch is read a second time and, if still there, the mode is set again (vmset) and read once
; more. Only a mismatch on all three reads is a FAIL: then the BIOS loaded a wrong value twice. A
; byte wrong once (a port read or a DAC write that did not land, seen on the cards once per run at
; most) is WARN 2 (right on the second read) or WARN 4 (right after the mode set
; again). The first mismatch is printed: " DAC#xx=rr,gg,bb exp rr,gg,bb" and the outcome (dacrep);
; on a FAIL of the EGA/CGA check " not EGA" or " not CGA" follows.

dac_mode:
        push bp
        xor dl,dl
        mov bp,vmset
        call dacconf
        pop bp
        or al,al
        jz .r
        call dacrep
        cmp al,1
        jne .n1
        WARNB 2
        ret
.n1:    cmp al,2
        jne .n2
        WARNB 4
        ret
.n2:    FAILB 0x20
        mov si,[ent]
        cmp byte [si],0x13
        je .r
        cmp byte [cgapal],1
        je .bc
        PS ' not EGA'
        ret
.bc:    PS ' not CGA'
.r:     ret

; Compare DAC entries 0 to CX-1 with an expected table, one read through 3C7h/3C9h.
; In: SI -> expected (R, G, B per entry), CX = entries (at most 256), DL = tolerance per component.
; Out: CF clear when every component is within DL; CF set: BX = first entry outside, dacbuf holds
; the read. Keeps SI, CX, DX and DI; changes AX and BX.

dacchk: push cx
        push di
        mov di,dacbuf
        xor al,al
        call dacread
        pop di
        pop cx
        push cx
        imul cx,cx,3
        xor bx,bx
.l:     mov al,[dacbuf+bx]
        sub al,[si+bx]                  ; 6-bit values: the difference fits in a signed byte
        jns .p
        neg al
.p:     cmp al,dl
        ja .bad
        inc bx
        loop .l
        pop cx
        clc
        ret
.bad:   mov ax,bx
        mov bl,3
        div bl
        movzx bx,al
        pop cx
        stc
        ret

; Check the DAC (dacchk) and confirm a mismatch before it counts as the BIOS's: read again, then
; repeat the BIOS call (BP -> a routine that keeps all registers) and check a third time.
; In: SI, CX, DL as dacchk, BP. Out: AL = 0 all within DL on the first read, 1 right on the second
; read, 2 right after the call again, 3 still wrong. AL nonzero: [dacbad] = first read's entry,
; [dacv1] its R, G, B; for 3 also [dacbad2] and dacbuf = the third read. Keeps SI, CX, DX, BP.
; /V: one D:DAC record per read (try=n, "ok" or the entry with got= and exp=).

dacconf:
        push bx
        mov al,1
        call .try
        jnc .ok0
        mov [dacbad],bl
        imul bx,bx,3
        mov ax,[dacbuf+bx]
        mov [dacv1],ax
        mov al,[dacbuf+bx+2]
        mov [dacv1+2],al
        mov al,2
        call .try
        mov al,1
        jnc .r
        call bp
        mov al,3
        call .try
        mov al,2
        jnc .r
        mov [dacbad2],bl
        mov al,3
        jmp .r
.ok0:   xor al,al
.r:     pop bx
        ret
.try:   VS 'D:DAC try='                 ; AL = try number -> CF, BX as dacchk
        call vhex2
        call dacchk
        jc .tb
        VS ' ok'
        call vnl
        clc
        ret
.tb:    pushf
        push ax
        push di
        VS ' i='
        mov al,bl
        call vhex2
        VS ' got='
        imul di,bx,3
        push di
        add di,dacbuf
        call .v3
        VS ' exp='
        pop di
        add di,si
        call .v3
        call vnl
        pop di
        pop ax
        popf
        ret
.v3:    mov al,[di]                     ; DI -> 3 bytes, logged as "rr gg bb"
        call vhex2
        VS ' '
        mov al,[di+1]
        call vhex2
        VS ' '
        mov al,[di+2]
        jmp vhex2

; Print the outcome of dacconf: " DAC#xx=rr,gg,bb exp rr,gg,bb" for the first read's entry, then
; AL=1 " ok on 2nd read", AL=2 " ok after the call again", AL=3 " again same" when the third read is
; wrong at the same entry with the same value, else " again DAC#yy=rr,gg,bb".
; In: AL (1-3), SI -> expected table, dacconf's results. Keeps all registers.

dacrep: pusha
        mov dl,al
        PS ' DAC#'
        mov al,[dacbad]
        call phex2
        PS '='
        mov di,dacv1
        call .p3
        PS ' exp '
        movzx di,byte [dacbad]
        imul di,di,3
        add di,si
        call .p3
        cmp dl,1
        jne .n1
        PS ' ok on 2nd read'
        jmp .r
.n1:    cmp dl,2
        jne .n2
        PS ' ok after the call again'
        jmp .r
.n2:    PS ' again '
        movzx di,byte [dacbad2]
        imul di,di,3
        add di,dacbuf
        mov al,[dacbad2]
        cmp al,[dacbad]
        jne .d
        mov ax,[di]
        cmp ax,[dacv1]
        jne .d
        mov al,[di+2]
        cmp al,[dacv1+2]
        jne .d
        PS 'same'
        jmp .r
.d:     PS 'DAC#'
        mov al,[dacbad2]
        call phex2
        PS '='
        call .p3
.r:     popa
        ret
.p3:    mov al,[di]                     ; DI -> 3 bytes, printed as "rr,gg,bb"
        call phex2
        mov al,','
        call putc
        mov al,[di+1]
        call phex2
        mov al,','
        call putc
        mov al,[di+2]
        jmp phex2

; expected component for DAC entry BL: AL = bit worth 2Ah, AH = bit worth 15h (EGA); CGA uses bit 4 for 15h

dexp:   mov dl,0
        test bl,al
        jz .1
        add dl,0x2A
.1:     cmp byte [cgapal],1
        jne .2
        mov ah,0x10
.2:     test bl,ah
        jz .3
        add dl,0x15
.3:     ret

; Read CX DAC entries from index AL into DI (R, G, B, 6 bit each).

dacread:                                ; AL = first, CX = count, DI = dest
        push dx
        mov dx,0x3C7
        out dx,al
        mov dx,0x3C9
        imul cx,cx,3
.l:     in al,dx
        stosb
        loop .l
        pop dx
        ret

; Video memory test of a VGA mode: write an address-derived pattern and read it back.
; Text and CGA modes at B800 (the mode's page size), planar modes plane by plane at A000, chain-4 64 KB.

memtest:                                ; AL type, CX bytes -> CF on error
        cmp al,1
        je .lin8
        cmp al,2
        je .lin8
        cmp al,3
        je mplan
        cmp al,5
        je .linB
        mov ax,0xA000
        xor cx,cx                       ; 65536
        jmp mlin
.lin8:  mov ax,0xB800
        jmp mlin
.linB:  mov ax,0xB000                   ; mono text mode 07h: the window is B000h, 32 KB
        jmp mlin

mlin:   push es
        mov es,ax
        mov [mlen],cx
        xor di,di
.w:     mov ax,di
        xor al,ah
        add al,0x5B
        stosb
        dec word [mlen]
        jnz .w
        mov [mlen],cx
        xor di,di
.r:     mov ax,di
        xor al,ah
        add al,0x5B
        cmp al,[es:di]
        jne .bad
        inc di
        dec word [mlen]
        jnz .r
        pop es
        clc
        ret
.bad:   pushad                          ; /V: first mismatch
        movzx ebx,al
        movzx ecx,byte [es:di]
        mov ax,es
        movzx eax,ax
        shl eax,4
        movzx edx,di
        add eax,edx
        call vmem
        popad
        pop es
        stc
        ret

mplan:  push es
        mov ax,0xA000
        mov es,ax
        mov dx,0x3CE
        mov ax,0x0005
        out dx,ax
        mov ax,0x0003
        out dx,ax
        mov ax,0xFF08
        out dx,ax
        mov ax,0x0001
        out dx,ax
        xor bx,bx
.wp:    mov dx,0x3C4
        mov ah,1
        mov cl,bl
        shl ah,cl
        mov al,2
        out dx,ax
        xor di,di
.w:     mov ax,di
        xor al,ah
        add al,bl
        add al,0x37
        stosb
        or di,di
        jnz .w
        inc bx
        cmp bx,4
        jb .wp
        mov dx,0x3C4
        mov ax,0x0F02
        out dx,ax
        xor bx,bx
.rp:    mov dx,0x3CE
        mov al,4
        mov ah,bl
        out dx,ax
        xor di,di
.r:     mov ax,di
        xor al,ah
        add al,bl
        add al,0x37
        cmp al,[es:di]
        jne .bad
        inc di
        jnz .r
        inc bx
        cmp bx,4
        jb .rp
        mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        pop es
        clc
        ret
.bad:   pushad                          ; /V: first mismatch, address = plane:offset
        movzx ecx,byte [es:di]
        movzx edx,bx                    ; plane
        movzx ebx,al                    ; expected
        mov eax,edx
        shl eax,16
        mov ax,di
        call vmem
        popad
        mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        pop es
        stc
        ret

; Mode X family (unchained 256-colour modes made from 13h by register writes, as games do) and
; 80x50 text (AX=1112h). Fail bits: 1 font height (CR09) wrong in 80x50, 2 BIOS data rows/height
; wrong, 8 refresh off by more than 1.5 Hz, 10 planar memory test, 40 refresh vs register
; prediction, 80 pass 2: 4F02h refused the VESA mode set before, which 4F01h reported as supported
; (pvchk). Expect PASS. Bit 4 (an S3 extension left on) is S3TESTS's since issue #253.

modex_all:
        mov si,mxtab
.l:     cmp byte [si],0
        je .t
        mov [ent],si
        call modex_one
        mov si,[ent]
        call mxnext
        jmp .l
.t:     ; 80x50 text
        TB C_VGA,'Text 80x50 (AX=1112)'
        cmp byte [pass],2
        jne .t1
        PS ' (pass 2)'
.t1:    call flush
        mov ax,3
        int 0x10
        mov ax,0x1112
        xor bl,bl
        int 0x10
        call tdots
        push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x484]
        mov ah,[es:0x485]
        pop es
        cmp ax,0x0831
        je .t2
        FAILB 2
.t2:    RC 9
        and al,0x1F
        cmp al,7
        je .t3
        FAILB 1
.t3:    call measure
        mov [hz],ax
        sub ax,701
        jns .t4
        neg ax
.t4:    cmp ax,15
        jbe .t5
        FAILB 8
.t5:    PS 'Hz '
        movzx eax,word [hz]
        call pdec10
        call tend
        mov ax,3
        int 0x10
        ret

; One Mode X variant: mode 13h, then sequencer/misc/CRTC writes from mxtab, measure, memory test.

modex_one:
        mov byte [tcat],C_VGA           ; Mode X / Mode Y
        call tbeginx
        mov si,[ent]
        call mxname
        call puts
        cmp byte [pass],2
        jne .n2
        mov ax,0x4101
        call pvset                      ; 4101h, or the mode the 4F01 list offers instead
.n2:    call flush
        call mxset                      ; vtshared.inc: 13h and the entry's register writes
        call pvchk
        call tdots
        call measure
        mov [hz],ax
        mov si,[ent]
        sub ax,[si+1]
        jns .p
        neg ax
.p:     cmp ax,15
        jbe .q
        FAILB 8
.q:     call predict
        mov [phz],ax
        call cmphz
        jnc .q2
        FAILB 0x40
.q2:    PS 'Hz '
        movzx eax,word [hz]
        call pdec10
        mov al,'/'
        call putc
        movzx eax,word [phz]
        call pdec10
        call lineinfo
        call mplan
        jnc .m
        FAILB 0x10
.m:
        call tend
        ret

; ======================================================================
; VGA BIOS function tests (after VGATEST)

; VGA BIOS functions, after VGATEST tests 2-12. Each test is one result line; fail bits per test:
;   AH=01/02/03 cursor   1 CR0A/CR0B not 0D/0E for shape 0607h (emulation), 2 AH=03 shape,
;                        4 CR0E/CR0F or AH=03 position, 8 emulation off (AH=12 BL=34) not honoured,
;                        10 cursor off: CX = 2000h with emulation on gives CR0A/CR0B other than
;                        1Eh/00h (IBM's value as VGATEST test 16 expects it; bios-rules B01-7, must);
;                        WARN 01 another cursor-off shape (CH bits 6-5 = 01b: 2607h, 3F00h with
;                        emulation on, 2F0Fh off) not 1Eh/00h, WARN 02 CH bits 6-5 = 10b or 11b
;                        (4607h, 6000h, 7F1Fh, emulation on and off) not written to CR0A/CR0B as
;                        given, unscaled (B01-7, should: black-box observation of IBM's BIOS).
;                        CR0A bits 5-0 and CR0B bits 4-0 are compared (B01-7 leaves the CR0B skew
;                        bits open). Mode 03h only, the shapes in curtab; with /V a D:CUR record each
;   AH=04 light pen      1 a light pen reported (the VGA has none)
;   AH=05 pages          1 CR0C/CR0D start address not 40:4E, 2 40:62 not the page or 40:4E not page *
;                        page size of the IBM BIOS (mode 03h: 1000h, 0Dh: 2000h), so a call that does
;                        nothing fails too

bios_tests:
        ; ---- cursor
        mov ax,3
        int 0x10
        TB C_CGA,'AH=01/02/03 cursor + emulation'
        call tdots
        mov ah,1
        mov cx,0x0607
        int 0x10
        RC 0x0A
        and al,0x1F
        mov bl,al
        mov bh,0x0D
        cmp bl,bh
        je .c1
        mov ax,0x0A03
        call mm_add
        FAILB 1
.c1:    RC 0x0B
        and al,0x1F
        mov bl,al
        mov bh,0x0E
        cmp bl,bh
        je .c2
        mov ax,0x0B03
        call mm_add
        FAILB 1
.c2:    mov ah,3
        xor bh,bh
        int 0x10
        cmp cx,0x0607
        je .c3
        FAILB 2
.c3:    mov ah,2
        xor bh,bh
        mov dx,0x0510
        int 0x10
        RC 0x0E
        mov ah,al
        push ax
        RC 0x0F
        pop bx
        mov bl,al
        cmp bx,5*80+16
        je .c4
        FAILB 4
.c4:    mov ah,3
        xor bh,bh
        int 0x10
        cmp dx,0x0510
        je .c5
        FAILB 4
.c5:    mov ax,0x1201                   ; emulation off
        mov bl,0x34
        int 0x10
        cmp al,0x12
        je .c6
        FAILB 8
.c6:    mov ah,1
        mov cx,0x0607
        int 0x10
        RC 0x0A
        and al,0x1F
        cmp al,6
        jne .c7
        RC 0x0B
        and al,0x1F
        cmp al,7
        je .c8
.c7:    FAILB 8
.c8:    mov si,curtab                   ; cursor off and CH bits 6-5 = 10b/11b (B01-7)
.co:    mov al,[si]
        cmp al,0xFF
        je .cz
        mov ah,0x12                     ; AL = 0 emulation on, 1 off
        mov bl,0x34
        int 0x10
        mov ah,1
        mov cx,[si+1]
        int 0x10
        RC 0x0A
        and al,0x3F                     ; cursor off (bit 5) and start
        mov dl,al
        RC 0x0B
        and al,0x1F                     ; end, without the skew bits
        mov dh,al
        VS 'D:CUR emu='
        mov al,[si]
        call vhex2
        VS ' CX='
        mov ax,[si+1]
        call vhex4
        VS ' CR0A='
        mov al,dl
        call vhex2
        VS ' CR0B='
        mov al,dh
        call vhex2
        call vnl
        cmp dx,[si+3]                   ; DL = CR0A, DH = CR0B against the table's pair
        je .cn
        mov bl,dl
        mov bh,[si+3]
        mov ax,0x0A03
        call mm_add
        mov bl,dh
        mov bh,[si+4]
        mov ax,0x0B03
        call mm_add
        mov al,[si+5]
        or [fails],al
        mov al,[si+6]
        or [warns],al
.cn:    add si,7
        jmp .co
.cz:    mov ax,0x1200
        mov bl,0x34
        int 0x10
        call tend
        ; ---- light pen
        TB C_CGA,'AH=04 light pen not present'
        call tdots
        mov ah,4
        int 0x10
        or ah,ah
        jz .l1
        FAILB 1
.l1:    call tend
        ; ---- pages
        TB C_CGA,'AH=05 pages (mode 03 p3, mode 0D p7)'
        call tdots
        mov ax,3
        int 0x10
        mov ax,0x0503
        int 0x10
        mov ax,0x0003                   ; page 3, start 3 * 1000h
        mov cx,0x3000
        call pgchk
        mov ax,0x0D
        int 0x10
        mov ax,0x0507
        int 0x10
        mov ax,0x0007                   ; page 7, start 7 * 2000h
        mov cx,0xE000
        call pgchk
        mov ax,0x0500
        int 0x10
        call tend
        ; ---- scroll
        call scroll_test
        ; ---- text I/O
        call textio
        ; ---- pixels
        call pixels
        ; ---- palette
        call palette_tests
        ; ---- save/restore
        call saverest
        ; ---- fonts
        call fonts
        ; ---- alternate select
        call altsel
        ; ---- DCC, static table, EGA info
        call misc_bios
        ; ---- AH=0Bh, PEL mask, text font loads
        call bios_gaps
        ret

; Functions no other test checks (each one turned into a call that does nothing passed every test at
; the time). Expected values from the IBM PC AT/PS/2 BIOS interface and the cleared rules of
; docs/bios-rules.md (mode 04h: AR00 00h, AR01-03 13h/15h/17h = palette 1 with intensity, B0B-5 and
; B0B-6; BDA 466h 30h, B0B-8).
;   AH=0Bh CGA colours    mode 04h: 1 BH=1 BL=0: AR01-03 = 12h/14h/16h (palette 0, intensity kept),
;                         2 BDA 466h bit 5 = 0, 4 BH=1 BL=1: AR01-03 = 13h/15h/17h and bit 5 = 1,
;                         8 BH=0 BL=01h: background AR00 = 01h, 10h border AR11 = 01h, 20h BDA 466h
;                         = 21h (colour 1, palette 1, BL bit 4 = 0: intensity off) and AR01-03 =
;                         03h/05h/07h; mode 03h: 40h BH=0 BL=04h: border AR11 = 04h
;   AX=1018h/1019h PEL    1 AX=1018h BL=0Fh: 3C6h = 0Fh, 2 AX=1019h returns BL = 0Fh, 4 BL=FFh back
;   AX=1100h/1101h fonts  mode 03h: 1 AX=1100h (ES:BP glyph, CX=1, DX=41h, BL=0, BH=16): plane 2 at
;                         41h * 32 holds the glyph, 2 AX=1101h BL=0: 'A' there is the glyph of the
;                         8x14 table of AX=1130h BH=2 (CX bytes, 16 when BH=2 gives the 8x16 table:
;                         a BIOS without an 8x14 font, the WARN of the font tests; 'A' is overwritten with AAh
;                         first, so a call that does nothing fails), 4 AX=1102h: the 8x8 glyph of
;                         AX=1130h BH=3, 8 AX=1104h: the 8x16 glyph of BH=6, 10h AX=1110h (8x8 user
;                         glyph): in plane 2, 20h and recalculated: BDA 485h = 8, 484h = 49, CR09 = 7,
;                         40h AX=1103h: SR03 = the block specifier BL (05h, then 00h)
;   AH=12h BL=20h         WARN 1 INT 05h (cleared first) does not point into the video BIOS,
;                         segments C000h-C7FFh (not the INT 10h segment: /V and VGALOG hook INT 10h)

bios_gaps:
        mov ax,4
        int 0x10
        TB C_CGA,'AH=0B CGA background, border, palette'
        call tdots
        mov ax,0x0B00                   ; palette 0 (intensity of the mode set kept)
        mov bx,0x0100
        int 0x10
        mov si,cgap0
        call ar13
        je .a1
        FAILB 1
.a1:    call rd466
        test al,0x20
        jz .a2
        FAILB 2
.a2:    mov ax,0x0B00                   ; palette 1
        mov bx,0x0101
        int 0x10
        mov si,cgap1
        call ar13
        jne .a3
        call rd466
        test al,0x20
        jnz .a4
.a3:    FAILB 4
.a4:    mov ax,0x0B00                   ; background blue, BL bit 4 = 0: intensity off
        mov bx,0x0001
        int 0x10
        mov ax,0x0004                   ; AR00
        call readreg
        cmp al,0x01
        je .a5
        FAILB 8
.a5:    mov ax,0x1104                   ; AR11 overscan
        call readreg
        cmp al,0x01
        je .a6
        FAILB 0x10
.a6:    call rd466
        and al,0x3F
        cmp al,0x21
        jne .a7
        mov si,cgap1n
        call ar13
        je .a8
.a7:    FAILB 0x20
.a8:    mov ax,3
        int 0x10
        mov ax,0x0B00
        mov bx,0x0004
        int 0x10
        mov ax,0x1104
        call readreg
        cmp al,0x04
        je .a9
        FAILB 0x40
.a9:    mov ax,3
        int 0x10
        call tend
        TB C_VGA,'AX=1018/1019 PEL mask'
        call tdots
        mov ax,0x1018
        mov bl,0x0F
        int 0x10
        mov dx,0x3C6
        in al,dx
        cmp al,0x0F
        je .p1
        FAILB 1
.p1:    mov ax,0x1019
        xor bx,bx
        int 0x10
        cmp bl,0x0F
        je .p2
        FAILB 2
.p2:    mov ax,0x1018
        mov bl,0xFF
        int 0x10
        mov dx,0x3C6
        in al,dx
        cmp al,0xFF
        je .p3
        FAILB 4
.p3:    call tend
        TB C_EGA,'AX=1100-1104, 1110 text fonts'
        call tdots
        mov ax,3
        int 0x10
        mov bp,g16                      ; ES:BP = our glyph
        call ld1
        mov si,g16
        mov cx,16
        call pl2cmp
        je .f1
        FAILB 1
.f1:    mov bp,aa16                     ; 'A' = AAh, then the ROM 8x14 font into block 0
        call ld1
        mov ax,0x1101
        xor bl,bl
        int 0x10
        mov bh,6                        ; BH=2 = the 8x16 table: a BIOS without an 8x14 font
        call fptr
        push dx                         ; (not in [tmpd]: fptr uses it)
        push ax
        mov bh,2
        call fptr
        pop bx
        pop si
        mov cx,14
        cmp ax,bx
        jne .f1b
        cmp dx,si
        jne .f1b
        mov cx,16
.f1b:   mov bh,2
        call romglyph
        je .f2
        FAILB 2
.f2:    mov bp,aa16                     ; AX=1102h: the 8x8 font
        call ld1
        mov ax,0x1102
        xor bl,bl
        int 0x10
        mov bh,3
        mov cx,8
        call romglyph
        je .f3
        FAILB 4
.f3:    mov bp,aa16                     ; AX=1104h: the 8x16 font
        call ld1
        mov ax,0x1104
        xor bl,bl
        int 0x10
        mov bh,6
        mov cx,16
        call romglyph
        je .f4
        FAILB 8
.f4:    push cs                         ; AX=1110h: a user 8x8 glyph with recalculation
        pop es
        mov bp,g8
        mov ax,0x1110
        mov bx,0x0800
        mov cx,1
        mov dx,0x41
        int 0x10
        mov si,g8
        mov cx,8
        call pl2cmp
        je .f5
        FAILB 0x10
.f5:    push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x484]               ; 484h rows - 1, 485h height
        pop es
        cmp ax,0x0831                   ; 400 lines / 8 = 50 rows
        jne .f6
        RC 9
        and al,0x1F
        cmp al,7
        je .f7
.f6:    FAILB 0x20
.f7:    mov ax,3
        int 0x10
        mov ax,0x1103                   ; AX=1103h: block specifier into SR03
        mov bl,0x05
        int 0x10
        RS 3
        cmp al,0x05
        jne .f8
        mov ax,0x1103
        xor bl,bl
        int 0x10
        RS 3
        or al,al
        jz .f9
.f8:    FAILB 0x40
.f9:    mov ax,3
        int 0x10
        call tend
        TB C_EGA,'AH=12 BL=20 alternate print screen'
        call tdots
        push es
        xor ax,ax
        mov es,ax
        mov eax,[es:0x14]               ; INT 05h, cleared for the test
        mov [tmpd],eax
        mov dword [es:0x14],0
        mov ah,0x12
        mov bl,0x20
        int 0x10
        mov ax,[es:0x16]                ; the segment of INT 05h in the video BIOS, C000h-C7FFh
        sub ax,0xC000                   ; (IBM 'Adapter ROM': C0000h); not compared with INT 10h,
        cmp ax,0x0800                   ; which /V, VGALOG or a TSR may have hooked
        jb .r2
.r1:    PS 'not implemented (IBM sets INT 05h)'  ; (a reference-ROM remark removed in the split)
        WARNB 1
.r2:    mov eax,[tmpd]
        mov [es:0x14],eax
        pop es
        call tend
        ret

; BH = AX=1130h font, CX = its bytes per character (AX=1130h returns the current height in CX, not
; the font's): 'A' in plane 2 (block 0) must be its glyph -> ZF

romglyph:
        mov [tmpw],cx
        call fptr                       ; DX:AX table
        mov cx,[tmpw]
        push ds
        mov ds,dx
        imul si,cx,0x41
        add si,ax
        mov di,palbuf2
        push cs
        pop es
        rep movsb
        pop ds
        mov si,palbuf2
        mov cx,[tmpw]
        call pl2cmp
        ret

; AX=1100h: one glyph (ES:BP, 16 bytes) for 'A' in block 0

ld1:    push cs
        pop es
        mov ax,0x1100
        mov bx,0x1000
        mov cx,1
        mov dx,0x41
        int 0x10
        ret

; BDA 466h (CGA palette register value) -> AL

rd466:  push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x466]
        pop es
        ret

; AR01-AR03 against the 3 bytes at SI -> ZF

ar13:   mov ah,1
.l:     mov al,4
        push ax
        call readreg
        mov bl,al
        pop ax
        cmp bl,[si]
        jne .x
        inc si
        inc ah
        cmp ah,4
        jb .l
.x:     ret

; plane 2 at 41h * 32 (the font of 'A' in block 0) against CX bytes at SI -> ZF

pl2cmp: push es
        mov dx,0x3C4
        mov ax,0x0402
        out dx,ax
        mov ax,0x0704
        out dx,ax
        mov dx,0x3CE
        mov ax,0x0204
        out dx,ax
        mov ax,0x0005
        out dx,ax
        mov ax,0x0406
        out dx,ax
        mov ax,0xA000
        mov es,ax
        mov di,0x41*32
        repe cmpsb
        pushf
        mov dx,0x3C4                    ; back to text mode access
        mov ax,0x0302
        out dx,ax
        mov ax,0x0304
        out dx,ax
        mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        mov ax,0x1005
        out dx,ax
        mov ax,0x0E06
        out dx,ax
        popf
        pop es
        ret

cgap0   db 0x12,0x14,0x16
cgap1   db 0x13,0x15,0x17
cgap1n  db 0x03,0x05,0x07
aa16    times 16 db 0xAA

; AL = page, CX = its start (IBM page size): 40:62 and 40:4E must say so (FAILB 2), and the start in
; CR0C/CR0D must equal 40:4E (halved in word mode; FAILB 1).

pgchk:  push es
        push ax
        xor ax,ax
        mov es,ax
        pop ax
        cmp al,[es:0x462]
        jne .bd
        cmp cx,[es:0x44E]
        je .bk
.bd:    FAILB 2
.bk:
        mov bl,[es:0x462]
        mov cx,[es:0x44E]
        pop es
        mov [tmpw],cx
        RC 0x0C
        mov ah,al
        push ax
        RC 0x0D
        pop dx
        mov dl,al                       ; DX = start register
        RC 0x17
        mov cx,[tmpw]
        test al,0x40
        jnz .b
        shr cx,1                        ; word mode
.b:     cmp dx,cx
        je .ok
        FAILB 1
        PS ' start='
        mov ax,dx
        call phex4
        PS '('
        mov ax,cx
        call phex4
        PS ')'
.ok:    ret

; fill text rows with 'A'+row

tfill:  push es
        mov ax,0xB800
        mov es,ax
        xor di,di
        mov dl,0
.r:     mov cx,80
        mov al,'A'
        add al,dl
        mov ah,7
        rep stosw
        inc dl
        cmp dl,25
        jb .r
        pop es
        ret

tget:   ; DH row DL col -> AX char/attr
        push es
        push bx
        mov ax,0xB800
        mov es,ax
        movzx bx,dh
        imul bx,bx,80
        movzx ax,dl
        add bx,ax
        shl bx,1
        mov ax,[es:bx]
        pop bx
        pop es
        ret

texp:   ; DX pos, BX expected
        call tget
        cmp ax,bx
        je .ok
        FAILB 1
        PS ' @'
        mov ax,dx
        call phex4
.ok:    ret

; More VGA BIOS functions, after bios_tests. Expected values from the IBM PC AT and PS/2 BIOS interface
; (IBM PS/2 Technical Reference, INT 10h): string output, CGA graphics scroll layout, XOR characters,
; the font functions AX=1120h-1124h and the video save pointer table at 0040:00A8.
;   AH=13h write string        1 AL=0 characters and attribute BL (CR, LF, BS act as in AH=0Eh, BEL is
;                              not written), 2 AL=0 left the cursor moved, 4 AL=1 cursor not after the
;                              string, 8 AL=2/AL=3 attributes not taken from the string (a control
;                              character has no attribute byte there, as in the IBM BIOS), 10h wrap at the
;                              line end, 20h the last line not scrolled up at the end of the screen,
;                              40h page 1: not written there, its cursor not moved, or page 0 touched,
;                              80h mode 12h: the character does not read back with AH=08h
;   CGA scroll 04h/06h         every byte of B800 (even lines at 0000h, odd at 2000h, 80 bytes a line,
;                              8 lines a row; 2 bytes a column in 04h, 1 in 06h) after AH=06h/07h, full
;                              screen and windows, fill = BH: 1 mode 04h AH=06h full, 2 04h AH=07h
;                              window, 4 06h AH=06h window, 8 06h AH=07h AL=0 full screen
;   AH=09h/0Ah graphics XOR    per mode 04h, 06h, 0Dh, 12h, 11h: the glyph of AX=1130h written with
;                              AH=09h (pixels by AH=0Dh: the foreground where the font bit is set, 0
;                              elsewhere), the same with BL bit 7 set leaves the cell 0 (XOR), AH=0Ah
;                              writes the glyph too: fail bits 1, 2, 4, 8, 10h (one per mode). The
;                              foreground is BL in 04h, 0Dh and 12h; the 2-colour modes take none from
;                              BL bits 6-0 (VGATEST test 6 writes there with BL = 00h and reads the
;                              characters back): 06h is written with BL = 00h and 11h with BL = 02h,
;                              and the foreground is 1 in 06h and 0Fh (every plane) in 11h
;   AX=1120h-1124h fonts       1 1120h: INT 1Fh vector (put back as found after the check, #288),
;                              2 1121h: INT 43h, BDA 485h height, 484h rows-1
;                              for BL=1-3 (14, 25, 43 rows), 4 BL=0 rows from DL, 8 1122h/1123h/1124h:
;                              INT 43h = the 8x14/8x8/8x16 table of AX=1130h, height 14/8/16 and 25
;                              rows; WARN 01: 1122h gives height 16 with the 8x16 table (a BIOS
;                              without an 8x14 font)
;   Video save pointer table   a copy of the table with: 1 a dynamic save area that the mode set fills
;                              with AR00-0Fh and the overscan (AR11h) of the mode, 2 an alphanumeric
;                              character set override (2 user glyphs of 16 lines, mode 03h at 400 lines;
;                              the BIOS skips 14-line alphanumeric overrides in 400-line modes, they are
;                              for 350 lines) loaded into plane 2, 4 its character height in BDA 485h,
;                              8 a graphics character
;                              set override (mode 12h): INT 43h = the user table, 10h its height and
;                              rows in BDA 485h/484h. The original pointer is put back

bios_more:
        call t13
        call tcgas
        call txor
        call tfont
        call tsave
        mov ax,3
        int 0x10
        ret

; ---------------------------------------------------------------- AH=13h

t13:    mov ax,3
        int 0x10
        TB C_CGA,'AH=13h write string'
        call tdots
        call tfill
        mov ah,2                        ; cursor at (5,10)
        xor bh,bh
        mov dx,0x050A
        int 0x10
        mov ax,0x1300                   ; AL=0: BL attribute, cursor not moved
        mov bx,0x001E
        mov cx,s13a_n
        mov dx,0x050A
        mov bp,s13a
        int 0x10
        mov si,e13a
        call texps
        jz .a1
        FAILB 1
.a1:    mov ah,3
        xor bh,bh
        int 0x10
        cmp dx,0x050A
        je .a2
        FAILB 2
.a2:    mov ax,0x1301                   ; AL=1: cursor after the string
        mov bx,0x001E
        mov cx,s13a_n
        mov dx,0x050A
        mov bp,s13a
        int 0x10
        mov ah,3
        xor bh,bh
        int 0x10
        cmp dx,0x0603
        je .a3
        FAILB 4
.a3:    call tfill                      ; AL=2 and AL=3: character, attribute pairs
        mov ax,0x1302
        xor bx,bx
        mov cx,3
        mov dx,0x0A05
        mov bp,s13b
        int 0x10
        mov ax,0x1303
        xor bx,bx
        mov cx,3
        mov dx,0x0B05
        mov bp,s13b
        int 0x10
        mov si,e13b
        call texps
        jz .a4
        FAILB 8
.a4:    mov ax,0x1301                   ; wrap at the line end
        mov bx,0x0007
        mov cx,4
        mov dx,0x034E
        mov bp,s13c
        int 0x10
        mov si,e13c
        call texps
        jz .a5
        FAILB 0x10
.a5:    call tfill                      ; the end of the screen: the screen scrolls up one line
        mov ax,0x1301
        mov bx,0x0007
        mov cx,2
        mov dx,0x184F
        mov bp,s13d
        int 0x10
        mov si,e13d
        call texps
        jz .a6
        FAILB 0x20
.a6:    call tfill                      ; page 1
        push es
        mov ax,0xB800
        mov es,ax
        mov di,0x1000
        mov ax,0x0720
        mov cx,2000
        rep stosw
        pop es
        mov ax,0x1301
        mov bx,0x0170
        mov cx,2
        mov dx,0x0203
        mov bp,s13e
        int 0x10
        push es
        mov ax,0xB800
        mov es,ax
        cmp word [es:0x1000+(2*80+3)*2],0x7050
        jne .a6p
        cmp word [es:0x1000+(2*80+4)*2],0x7047
.a6p:   pop es                          ; before the jump: ES off the stack on both paths (#350)
        jne .a7
        push es
        xor ax,ax
        mov es,ax
        cmp word [es:0x452],0x0205      ; page 1 cursor
        pop es
        jne .a7
        mov dx,0x0203                   ; page 0 not touched
        mov bx,0x0743
        call texp1
        jz .a8
.a7:    FAILB 0x40
.a8:    mov ax,0x12                     ; graphics
        int 0x10
        mov ax,0x1301
        mov bx,0x000E
        mov cx,1
        mov dx,0x0304
        mov bp,s13f
        int 0x10
        mov ah,2
        xor bh,bh
        mov dx,0x0304
        int 0x10
        mov ah,8
        xor bh,bh
        int 0x10
        cmp al,'Q'
        je .a9
        FAILB 0x80
.a9:    mov ax,3
        int 0x10
        call tend
        ret

; SI = list of (row, column, char, attr) ended by FFh; ZF=1 when all cells match

texps:  lodsb
        cmp al,0xFF
        je .ok
        mov dh,al
        lodsb
        mov dl,al
        lodsw
        mov bx,ax
        call texp1
        jz texps
        ret
.ok:    xor al,al
        ret

texp1:  call tget                       ; DX position, BX expected; ZF=1 when equal
        cmp ax,bx
        ret

s13a    db 'AB',13,'C',10,'D',8,'E',7,'F'
s13a_n  equ $-s13a
e13a    db 5,10,'A',0x1E, 5,11,'B',0x1E, 5,0,'C',0x1E, 6,1,'E',0x1E, 6,2,'F',0x1E, 6,3,'G',7, 0xFF
s13b    db 'X',0x1F,13,'Y',0x2E          ; control characters carry no attribute byte (IBM)
e13b    db 10,5,'X',0x1F, 10,0,'Y',0x2E, 11,5,'X',0x1F, 11,0,'Y',0x2E, 0xFF
s13c    db 'WXYZ'
e13c    db 3,78,'W',7, 3,79,'X',7, 4,0,'Y',7, 4,1,'Z',7, 0xFF
s13d    db 'PQ'
e13d    db 23,79,'P',7, 24,0,'Q',7, 23,0,'Y',7, 0,0,'B',7, 0xFF
s13e    db 'PG'
s13f    db 'Q'

; ---------------------------------------------------------------- CGA graphics scroll

tcgas:  TB C_CGA,'AH=06/07 CGA graphics scroll 04h/06h'
        call tdots
        mov si,cgatab
.n:     cmp word [si],0
        je .e
        push si
        mov ax,[si+20]                  ; mode
        int 0x10
        call cgafill
        pop si
        push si
        mov ax,[si]
        mov bx,[si+2]
        mov cx,[si+4]
        mov dx,[si+6]
        int 0x10
        pop si
        push si
        call cgachk
        pop si
        jz .ok
        mov al,[si+19]
        xor ah,ah
        or [fails],ax
.ok:    add si,22
        jmp .n
.e:     call tend
        ret

; B800 line y (0-199), byte x (0-79): (y & 1) * 2000h + (y >> 1) * 80 + x; Q(x, y) = (7x + 13y) mod 256

cgafill:
        push es
        mov ax,0xB800
        mov es,ax
        xor dx,dx
.y:     xor cx,cx
.x:     call cgaadr
        mov al,cl
        imul ax,ax,7
        mov bl,dl
        imul bx,bx,13
        add al,bl
        mov [es:di],al
        inc cx
        cmp cx,80
        jb .x
        inc dx
        cmp dx,200
        jb .y
        pop es
        ret

cgaadr: mov di,dx                       ; CX = x, DX = y -> DI
        shr di,1
        imul di,di,80
        add di,cx
        test dl,1
        jz .r
        add di,0x2000
.r:     ret

; SI = case: +8 c0, +10 c1, +12 r0, +14 r1 (character cells), +16 shift (rows, + up, - down, 99 clear),
; +3 fill (BH), +18 bytes per column, +19 fail bit, +20 mode. ZF=1 when every byte is as expected.

cgachk: push es
        push bp
        mov ax,0xB800
        mov es,ax
        xor dx,dx                       ; y
.y:     mov bp,dx                       ; BP = character row
        shr bp,3
        xor cx,cx                       ; x (byte)
.x:     push dx
        mov ax,cx                       ; character column of the byte
        cmp byte [si+18],2
        jne .c1
        shr ax,1
.c1:    cmp ax,[si+8]
        jb .q
        cmp ax,[si+10]
        ja .q
        cmp bp,[si+12]
        jb .q
        cmp bp,[si+14]
        ja .q
        mov ax,[si+16]
        or ax,ax
        js .dn
        mov bx,[si+14]
        sub bx,ax
        cmp bp,bx
        jg .fl
        shl ax,3
        add dx,ax
        jmp .q
.dn:    neg ax
        mov bx,[si+12]
        add bx,ax
        cmp bp,bx
        jl .fl
        shl ax,3
        sub dx,ax
.q:     mov al,cl                       ; Q(x, source line)
        imul ax,ax,7
        mov bl,dl
        imul bx,bx,13
        add al,bl
        jmp .k
.fl:    mov al,[si+3]
.k:     pop dx
        push ax
        call cgaadr
        pop ax
        cmp al,[es:di]
        jne .x0
        inc cx
        cmp cx,80
        jb .x
        inc dx
        cmp dx,200
        jb .y
        xor ax,ax
.x0:    pop bp
        pop es
        ret

cgatab: ;   AX      BX      CX      DX      c0  c1  r0  r1  shift / bytes per column, bit / mode
        dw 0x0601, 0x5500, 0x0000, 0x1827, 0,  39, 0,  24, 1
        db 2, 1
        dw 0x04
        dw 0x0702, 0xAA00, 0x0305, 0x0A14, 5,  20, 3,  10, -2
        db 2, 2
        dw 0x04
        dw 0x0603, 0xFF00, 0x020A, 0x0C32, 10, 50, 2,  12, 3
        db 1, 4
        dw 0x06
        dw 0x0700, 0x0000, 0x0000, 0x184F, 0,  79, 0,  24, 99
        db 1, 8
        dw 0x06
        dw 0

; ---------------------------------------------------------------- AH=09h/0Ah XOR in graphics modes

txor:   TB C_CGA,'AH=09/0A graphics glyph and XOR'
        call tdots
        mov si,xortab
.m:     cmp byte [si],0
        je .e
        push si
        mov ah,[si+1]
        mov [tmpb],ah                   ; BL
        mov ah,[si+3]
        mov [xfg],ah                    ; the foreground it draws
        mov al,[si]
        xor ah,ah
        int 0x10
        push es
        xor ax,ax
        mov es,ax
        movzx ax,byte [es:0x485]
        pop es
        mov [tmpb2],al                  ; character height
        mov [xh],ax
        mov bh,3                        ; 8x8 font, or 8x16 for 16-line modes
        cmp al,16
        jne .f
        mov bh,6
.f:     push es
        push bp
        mov ax,0x1130
        int 0x10
        mov [xfont],bp
        mov [xfont+2],es
        pop bp
        pop es
        mov dx,0x0202                   ; AH=09h 'M' at row 2, column 2
        mov al,'M'
        mov ah,0x09
        call xwrite
        call xcheck                     ; ZF=1: the glyph is there
        jnz .bad
        or byte [tmpb],0x80             ; the same with XOR: cell 0
        mov dx,0x0202
        mov al,'M'
        mov ah,0x09
        call xwrite
        and byte [tmpb],0x7F
        mov dx,0x0202
        mov al,0                        ; glyph of char 0: empty
        call xcheckc
        jnz .bad
        mov dx,0x0204                   ; AH=0Ah at column 4
        mov al,'M'
        mov ah,0x0A
        call xwrite
        mov dx,0x0204
        mov al,'M'
        call xcheckc
        jz .ok
.bad:   pop si
        push si
        mov al,[si+2]                   ; the mode's fail bit
        xor ah,ah
        or [fails],ax
.ok:    pop si
        add si,4
        jmp .m
.e:     call tend
        ret

; AH=09h/0Ah: AH function, AL char at DX, colour [tmpb], count 1

xwrite: push ax
        mov ah,2
        xor bh,bh
        int 0x10
        pop ax
        mov bl,[tmpb]
        xor bh,bh
        mov cx,1
        int 0x10
        ret

; pixels of the cell at row 2, column 2 against the glyph of 'M': ZF=1 when equal

xcheck: mov dx,0x0202
        mov al,'M'
; AL = char, DX = cell: every pixel (AH=0Dh) is the foreground [xfg] where the glyph bit is set, else 0

xcheckc:
        push es
        movzx si,al
        movzx ax,byte [tmpb2]
        imul si,ax
        les bx,[xfont]
        add bx,si                       ; ES:BX = glyph
        movzx cx,dh
        imul cx,ax                      ; first line of the cell
        mov [xy0],cx
        movzx cx,dl
        shl cx,3
        mov [xx0],cx
        xor si,si                       ; line in the cell
.l:     mov ah,[es:bx+si]
        mov [xbits],ah
        xor di,di
.p:     push bx
        mov cx,[xx0]
        add cx,di
        mov dx,[xy0]
        add dx,si
        mov ah,0x0D
        xor bh,bh
        push es
        int 0x10
        pop es
        pop bx
        xor ah,ah
        shl byte [xbits],1
        jnc .z
        mov ah,[xfg]
.z:     cmp al,ah
        jne .x
        inc di
        cmp di,8
        jb .p
        inc si
        cmp si,[xh]
        jb .l
        xor ax,ax
.x:     pop es
        ret

i1fsave: dd 0                          ; tfont: the INT 1Fh vector as found (#288)
xortab: ;  mode, BL, fail bit, the foreground drawn
        db 0x04,3,1,3, 0x06,0,2,1, 0x0D,0x0C,4,0x0C, 0x12,0x0E,8,0x0E, 0x11,2,0x10,0x0F, 0

; The AH=01h shapes of the cursor test (bios_tests, B01-7) in mode 03h: emulation (AX=1200h + this,
; 0 on, 1 off), CX, CR0A bits 5-0 and CR0B bits 4-0 expected, fail bit, warn bit. CH bits 6-5 = 01b
; hide the cursor with 1Eh/00h (start above end, B01-6) whatever the rest of CX, unscaled; 10b and
; 11b go to the registers as given (11b sets CR0A bit 5, so that cursor is off as well)
%macro CURT 6                           ; emulation, CX, CR0A, CR0B, fail bit, warn bit
        db %1
        dw %2
        db %3,%4,%5,%6
%endmacro
curtab: CURT 0, 0x2000, 0x1E,0x00, 0x10,0       ; the must: VGATEST test 16's call and value
        CURT 0, 0x2607, 0x1E,0x00, 0,1
        CURT 0, 0x3F00, 0x1E,0x00, 0,1
        CURT 1, 0x2F0F, 0x1E,0x00, 0,1
        CURT 0, 0x4607, 0x06,0x07, 0,2          ; emulation on, but not scaled to 0Dh/0Eh
        CURT 1, 0x6000, 0x20,0x00, 0,2
        CURT 0, 0x7F1F, 0x3F,0x1F, 0,2
        db 0xFF

; ---------------------------------------------------------------- AX=1120h-1124h

tfont:  TB C_EGA,'AX=1120-1124 graphics fonts'
        call tdots
        mov ax,0x12
        int 0x10
        push es
        xor ax,ax
        mov es,ax
        mov eax,[es:0x7C]               ; INT 1Fh as found: put back after the check (#288; a mode
        mov [i1fsave],eax               ; set does not reset INT 1Fh, and fntuser is freed at exit)
        pop es
        push es                         ; 1120h: INT 1Fh = ES:BP
        push bp
        mov bp,fntuser
        mov ax,0x1120
        int 0x10
        pop bp
        pop es
        push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x7C]
        mov dx,[es:0x7E]
        mov ebx,[i1fsave]               ; INT 1Fh back
        mov [es:0x7C],ebx
        pop es
        cmp ax,fntuser
        jne .f1
        mov ax,ds
        cmp dx,ax
        je .b
.f1:    FAILB 1
.b:     mov si,f21tab                   ; 1121h BL=1-3
.b1:    lodsw                           ; AL = BL, AH = rows
        or al,al
        jz .c
        push ax
        mov bl,al
        mov cx,8
        mov bp,fntuser
        mov ax,0x1121
        int 0x10
        pop ax
        call f43chk
        jz .b1
        FAILB 2
        jmp .b1
.c:     mov bl,0                        ; BL=0: rows from DL
        mov dl,20
        mov cx,8
        mov bp,fntuser
        mov ax,0x1121
        int 0x10
        mov ax,0x1400
        call f43chk
        jz .d
        FAILB 4
.d:     mov si,f2xtab                   ; 1122h, 1123h, 1124h with BL=2 (25 rows)
.d1:    lodsw                           ; AL = function, AH = AX=1130h BH
        or al,al
        jz .e
        mov [tmpw],ax
        lodsb
        mov [xh],al                     ; the height of that ROM font (IBM: 14, 8, 16)
        push es
        push bp
        mov bh,ah
        mov ax,0x1130
        int 0x10
        mov [xfont],bp
        mov [xfont+2],es
        pop bp
        pop es
        mov al,[tmpw]
        mov ah,0x11
        mov bl,2
        int 0x10
        push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x10C]
        mov dx,[es:0x10E]
        mov bl,[es:0x485]
        mov bh,[es:0x484]
        pop es
        cmp ax,[xfont]
        jne .d2
        cmp dx,[xfont+2]
        jne .d2
        cmp bh,24
        jne .d2
        cmp bl,[xh]
        je .d1
        cmp byte [tmpw],0x22            ; 1122h with the 8x16 table: a BIOS without an 8x14 font
        jne .d2
        cmp bl,16
        jne .d2
        WARNB 1
        jmp .d1
.d2:    FAILB 8
        jmp .d1
.e:     mov ax,3
        int 0x10
        call tend
        ret

; AH = rows expected: INT 43h = DS:fntuser, BDA 485h = 8, 484h = rows - 1. ZF=1 when so.

f43chk: push es
        push ax
        xor ax,ax
        mov es,ax
        pop ax
        cmp word [es:0x10C],fntuser
        jne .r
        mov dx,ds
        cmp [es:0x10E],dx
        jne .r
        cmp byte [es:0x485],8
        jne .r
        dec ah
        cmp [es:0x484],ah
.r:     pop es
        ret

f21tab: db 1,14, 2,25, 3,43, 0,0

f2xtab: db 0x22,2,14, 0x23,3,8, 0x24,6,16, 0,0

; ---------------------------------------------------------------- video save pointer table

tsave:  TB C_EGA,'Video save pointer table 0040:00A8'
        call tdots
        push es
        xor ax,ax
        mov es,ax
        mov eax,[es:0x4A8]
        mov [svold],eax
        push ds
        lds si,[es:0x4A8]               ; copy the 7 pointers
        mov di,svtab
        push cs
        pop es
        mov cx,14
        rep movsw
        pop ds
        mov word [svtab+4],svdyn        ; 1: dynamic save area
        mov [svtab+6],ds
        mov word [svtab+8],svalpha      ; 2: alphanumeric character set override
        mov [svtab+10],ds
        mov word [svtab+12],svgfx       ; 3: graphics character set override
        mov [svtab+14],ds
        mov [svalpha+8],ds              ; segment of the user glyphs
        mov [svgfx+5],ds
        mov di,svdyn
        mov cx,128
        xor ax,ax
        rep stosw
        xor ax,ax
        mov es,ax
        mov word [es:0x4A8],svtab
        mov [es:0x4AA],ds
        pop es
        mov ax,3
        int 0x10
        mov si,svdyn                    ; palette registers and overscan of mode 03h
        mov di,palbuf2
        mov cx,16
        xor bl,bl
.p:     push cx
        mov ax,0x1007
        int 0x10
        pop cx
        mov [di],bh
        inc di
        inc bl
        loop .p
        mov ax,0x1008
        int 0x10
        mov [di],bh
        mov si,svdyn
        mov di,palbuf2
        mov cx,17
        repe cmpsb
        je .s1
        FAILB 1
.s1:    push es                         ; plane 2: the user glyph of 'A' (char 41h, 32 bytes each)
        mov dx,0x3C4
        mov ax,0x0402
        out dx,ax
        mov ax,0x0704
        out dx,ax
        mov dx,0x3CE
        mov ax,0x0204
        out dx,ax
        mov ax,0x0005
        out dx,ax
        mov ax,0x0406
        out dx,ax
        mov ax,0xA000
        mov es,ax
        mov si,svglyph
        mov di,0x41*32
        mov cx,16
        repe cmpsb
        mov dx,0x3C4                    ; back to text mode access
        mov ax,0x0302
        out dx,ax
        mov ax,0x0304
        out dx,ax
        mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        mov ax,0x1005
        out dx,ax
        mov ax,0x0E06
        out dx,ax
        pop es
        je .s2
        FAILB 2
.s2:    push es
        xor ax,ax
        mov es,ax
        cmp byte [es:0x485],16
        pop es
        je .s3
        FAILB 4
.s3:    mov ax,0x12
        int 0x10
        push es
        xor ax,ax
        mov es,ax
        cmp word [es:0x10C],svglyph
        jne .s4
        mov ax,ds
        cmp [es:0x10E],ax
        je .s5
.s4:    FAILB 8
.s5:    cmp byte [es:0x485],16
        jne .s6
        cmp byte [es:0x484],29
        je .s7
.s6:    FAILB 0x10
.s7:    mov eax,[svold]                 ; the original table back
        mov [es:0x4A8],eax
        pop es
        mov ax,3
        int 0x10
        call tend
        ret

svold   dd 0
svtab   times 14 dw 0
svdyn   times 256 db 0
; alphanumeric override: bytes per char, block, count, first char, font (far), rows (FFh: from the
; table), modes (FFh ends the list)
svalpha db 16, 0
        dw 2, 0x41
        dw svglyph, 0
        db 0xFF, 0x03, 0xFF
; graphics override: rows, bytes per char, font (far), modes
svgfx   db 30
        dw 16
        dw svglyph, 0
        db 0x12, 0xFF
svglyph db 0x81,0x42,0x24,0x18,0x18,0x24,0x42,0x81,0xFF,0x00,0xFF,0x00,0x3C,0x3C,0x00,0x7E
        db 0x7E,0x00,0x3C,0x3C,0x00,0xFF,0x00,0xFF,0x81,0x42,0x24,0x18,0x18,0x24,0x42,0x81
fntuser times 8 db 0x55
xfont   dd 0
xx0     dw 0
xy0     dw 0
xh      dw 0
xbits   db 0
xfg     db 0

; AH=06/07 scroll up/down, whole screen and a window. Fail bit 1: a character/attribute at a checked
; position differs (blank lines must carry the fill attribute).

scroll_test:
        mov ax,3
        int 0x10
        TB C_CGA,'AH=06/07 scroll full and window'
        call tdots
        call tfill
        mov ax,0x0601
        mov bh,0x1E
        xor cx,cx
        mov dx,0x184F
        int 0x10
        mov dx,0x0000
        mov bx,0x0742
        call texp
        mov dx,0x174F
        mov bx,0x0759
        call texp
        mov dx,0x1800
        mov bx,0x1E20
        call texp
        mov ax,0x0701
        mov bh,0x07
        xor cx,cx
        mov dx,0x184F
        int 0x10
        mov dx,0x0000
        mov bx,0x0720
        call texp
        mov dx,0x0105
        mov bx,0x0742
        call texp
        call tfill
        mov ax,0x0602
        mov bh,0x70
        mov cx,0x0505
        mov dx,0x0A0A
        int 0x10
        mov dx,0x0505
        mov bx,0x0748
        call texp
        mov dx,0x0504
        mov bx,0x0746
        call texp
        mov dx,0x090A
        mov bx,0x7020
        call texp
        mov dx,0x0B05
        mov bx,0x074C
        call texp
        call tend
        ret

; AH=08/09/0A/0E in text modes 01h and 03h. Fail bits: 1 AH=09 char+attribute or count,
; 2 AH=0A keeps the attribute, 4 AH=0Eh teletype position. Graphics modes 04h, 0Dh, 12h, 13h:
; AH=09 then AH=08 must read the same character back (fail 1).

textio: mov byte [tmpb],1
.m:     mov al,[tmpb]
        call modecat
        TBK 'AH=08/09/0A/0E text I/O mode '
        mov al,[tmpb]
        call phex2
        call flush
        movzx ax,byte [tmpb]
        int 0x10
        call tdots
        mov ah,2
        xor bh,bh
        mov dx,0x0203
        int 0x10
        mov ax,0x0951
        mov bx,0x001E
        mov cx,3
        int 0x10
        mov dx,0x0205
        call rdch
        cmp ax,0x1E51
        je .a
        FAILB 1
.a:     mov dx,0x0206
        call rdch
        cmp ax,0x0720
        je .b
        FAILB 1
.b:     mov ah,2
        xor bh,bh
        mov dx,0x0206
        int 0x10
        mov ax,0x0A52
        xor bh,bh
        mov cx,1
        int 0x10
        mov dx,0x0206
        call rdch
        cmp ax,0x0752
        je .c
        FAILB 2
.c:     mov ah,2
        xor bh,bh
        mov dx,0x0300
        int 0x10
        mov ax,0x0E5A
        xor bx,bx
        int 0x10
        mov ah,3
        xor bh,bh
        int 0x10
        cmp dx,0x0301
        je .d
        FAILB 4
.d:     mov dx,0x0300
        call rdch
        cmp al,'Z'
        je .e
        FAILB 4
.e:     call tend
        add byte [tmpb],2
        cmp byte [tmpb],5
        jb .m
        ; graphics modes: write char, read back via font match
        mov si,gtmodes
.g:     lodsb
        or al,al
        jz .gd
        mov [tmpb],al
        push si
        call modecat
        TBK 'AH=09/08 graphics char mode '
        mov al,[tmpb]
        call phex2
        call flush
        movzx ax,byte [tmpb]
        int 0x10
        call tdots
        mov ah,2
        xor bh,bh
        mov dx,0x0101
        int 0x10
        mov ax,0x0941
        mov bx,0x0003
        mov cx,1
        int 0x10
        mov dx,0x0101
        call rdch
        cmp al,'A'
        je .g1
        FAILB 1
.g1:    call tend
        pop si
        jmp .g
.gd:    ret
gtmodes db 4,0x0D,0x12,0x13,0

rdch:   mov ah,2
        xor bh,bh
        int 0x10
        mov ah,8
        xor bh,bh
        int 0x10
        ret

; ---- pixels: mode, colours, maxx, maxy

pxtab:  db 4,4
        dw 319,199
        db 6,2
        dw 639,199
        db 0x0D,16
        dw 319,199
        db 0x0E,16
        dw 639,199
        db 0x10,16
        dw 639,349
        db 0x11,2
        dw 639,479
        db 0x12,16
        dw 639,479
        db 0x13,0
        dw 319,199
        db 0xFF

; AH=0C/0D in modes 04h, 06h, 0Dh, 0Eh, 10h, 11h, 12h, 13h at corners and inner points.
; Fail bits: 1 read back differs, 2 XOR write (colour bit 7) did not clear the pixel,
; 4 mode 13h pixel not at A000:y*320+x.

pixels: mov si,pxtab
.m:     cmp byte [si],0xFF
        je .d
        mov [ent],si
        mov al,[si]
        call modecat
        TBK 'AH=0C/0D pixels mode '
        mov si,[ent]
        mov al,[si]
        call phex2
        call flush
        mov si,[ent]
        movzx ax,byte [si]
        int 0x10
        call tdots
        mov word [vi],0
.p:     cmp word [vi],6
        jae .x
        call pxy
        call pcol
        mov [tmpb],al
        mov ah,0x0C
        xor bh,bh
        int 0x10
        call pxy
        mov ah,0x0D
        xor bh,bh
        int 0x10
        cmp al,[tmpb]
        je .n
        FAILB 1
.n:     inc word [vi]
        jmp .p
.x:     mov si,[ent]
        cmp byte [si+1],0
        je .m13
        mov word [vi],2                 ; XOR the same colour onto point 2 -> 0
        call pcol
        or al,0x80
        push ax
        call pxy
        pop ax
        mov ah,0x0C
        xor bh,bh
        int 0x10
        call pxy
        mov ah,0x0D
        xor bh,bh
        int 0x10
        or al,al
        jz .e
        FAILB 2
        jmp .e
.m13:   push es                         ; mode 13: pixel (100,50) lives at A000:50*320+100
        mov ax,0xA000
        mov es,ax
        mov al,[es:50*320+100]
        pop es
        mov [tmpb],al
        mov word [vi],5
        call pcol
        cmp al,[tmpb]
        je .e
        FAILB 4
.e:     call tend
        mov si,[ent]
        add si,6
        jmp .m
.d:     ret

pcol:   mov al,[vi]                     ; -> AL colour for point [vi]
        mov ah,5
        mul ah
        add al,3
        mov si,[ent]
        mov ah,[si+1]
        or ah,ah
        jz .r
        dec ah
        and al,ah
.r:     ret

pxy:    mov si,[ent]                    ; -> CX,DX for point [vi]
        mov bx,[vi]
        xor cx,cx
        xor dx,dx
        cmp bx,0
        je .r
        mov cx,1
        cmp bx,1
        je .r
        mov cx,2
        mov dx,1
        cmp bx,2
        je .r
        mov cx,[si+2]
        mov dx,[si+4]
        cmp bx,3
        je .r
        dec cx
        cmp bx,4
        je .r
        mov cx,100
        mov dx,50
.r:     ret

; Palette and DAC functions. Fail bits per test:
;   1000/1007   1 AR register not written, 2 read back wrong
;   1001/1008   1 overscan AR11 not written, 2 read back wrong
;   1002/1009   1 the 17 registers read back differ
;   1003        1 blink off not in AR10 bit 3, 2 blink on not set
;   1010/1015, 1012/1017   1 single DAC entry, 2 block read back, 4 hardware readback via 3C7/3C9
;   3C6/3C7     1 pixel mask not FFh, 2 status not 3 after a read index, 4 status not 0 after write index
;   1013/101A   1 colour page select not read back
;   101B        1 grey value of an entry more than 1 off (30R+59G+11B)/100 of IBM's default, on a
;                 second read and after mode 13h and AX=101Bh again too (dacconf)
;               warn 2 such an entry right on the second read, warn 4 right after the call again

palette_tests:
        mov ax,0x12
        int 0x10
        TB C_EGA,'AX=1000/1007 palette register'
        call tdots
        mov ax,0x1000
        mov bx,0x0502
        int 0x10
        mov ax,0x0204
        call readreg
        cmp al,5
        je .a
        FAILB 1
.a:     mov ax,0x1007
        mov bl,2
        int 0x10
        cmp bh,5
        je .b
        FAILB 2
.b:     call tend
        TB C_EGA,'AX=1001/1008 overscan'
        call tdots
        mov ax,0x1001
        mov bh,0x0F
        int 0x10
        mov ax,0x1104
        call readreg
        cmp al,0x0F
        je .c
        FAILB 1
.c:     mov ax,0x1008
        int 0x10
        cmp bh,0x0F
        je .d
        FAILB 2
.d:     mov ax,0x1001
        xor bh,bh
        int 0x10
        call tend
        TB C_EGA,'AX=1002/1009 all palette regs'
        call tdots
        mov ax,0x1002
        mov dx,paltab
        int 0x10
        mov di,palrd
        mov ax,0x1009
        mov dx,di
        int 0x10
        mov si,paltab
        mov di,palrd
        mov cx,17
        repe cmpsb
        je .e
        FAILB 1
.e:     call tend
        mov ax,3
        int 0x10
        TB C_EGA,'AX=1003 blink/intensity'
        call tdots
        mov ax,0x1003
        xor bl,bl
        int 0x10
        mov ax,0x1004
        call readreg
        test al,8
        jz .f
        FAILB 1
.f:     mov ax,0x1003
        mov bl,1
        int 0x10
        mov ax,0x1004
        call readreg
        test al,8
        jnz .g
        FAILB 2
.g:     call tend
        TB C_VGA,'AX=1010/1015, 1012/1017 DAC'
        call tdots
        mov ax,0x1010
        mov bx,5
        mov dh,0x11
        mov cx,0x2233
        int 0x10
        mov ax,0x1015
        mov bx,5
        int 0x10
        cmp dh,0x11
        jne .h1
        cmp cx,0x2233
        je .h
.h1:    FAILB 1
.h:     mov di,dacpat                   ; block of 16 at index 0x20
        mov cx,48
        xor al,al
.hp:    stosb
        add al,7
        and al,0x3F
        loop .hp
        mov ax,0x1012
        mov bx,0x20
        mov cx,16
        mov dx,dacpat
        int 0x10
        mov ax,0x1017
        mov bx,0x20
        mov cx,16
        mov dx,dacbuf
        int 0x10
        mov si,dacpat
        mov di,dacbuf
        mov cx,48
        repe cmpsb
        je .i
        FAILB 2
.i:     mov di,dacbuf                   ; hardware readback
        mov al,0x20
        mov cx,16
        call dacread
        mov si,dacpat
        mov di,dacbuf
        mov cx,48
        repe cmpsb
        je .j
        FAILB 4
.j:     call tend
        TB C_VGA,'DAC mask/status regs 3C6/3C7'
        call tdots
        mov dx,0x3C6
        in al,dx
        cmp al,0xFF
        je .k
        FAILB 1
.k:     mov dx,0x3C7
        xor al,al
        out dx,al
        in al,dx
        and al,3
        cmp al,3
        je .k2
        FAILB 2
.k2:    mov dx,0x3C8
        xor al,al
        out dx,al
        mov dx,0x3C7
        in al,dx
        and al,3
        jz .k3
        FAILB 4
.k3:    call tend
        mov ax,0x12
        int 0x10
        TB C_VGA,'AX=1013/101A colour paging'
        call tdots
        mov ax,0x1013
        mov bx,0x0100
        int 0x10
        mov ax,0x1013
        mov bx,0x0301
        int 0x10
        mov ax,0x101A
        mov bx,0xFFFF                   ; a call that does nothing must not pass
        int 0x10
        cmp bx,0x0301
        je .l
        FAILB 1
.l:     mov ax,0x1013
        mov bx,0x0000
        int 0x10
        mov ax,0x1013
        mov bx,0x0001
        int 0x10
        call tend
        TB C_VGA,'AX=101B grey summing vs IBM'
        call tdots
        mov di,dac_col                  ; expected: the grey of each IBM entry in all three components
        mov bx,dacexp
        mov cx,248                      ; entries 0-247 (248-255 are 0 in IBM)
.gy:    call greyof
        mov [bx],al
        mov [bx+1],al
        mov [bx+2],al
        add di,3
        add bx,3
        loop .gy
        call grey13
        mov si,dacexp
        mov cx,248
        mov dl,1                        ; each component within 1 of the formula
        push bp
        mov bp,grey13
        call dacconf
        pop bp
        or al,al
        jz .m2
        call dacrep
        cmp al,1
        jne .m0
        WARNB 2                         ; right on the second read
        jmp .m2
.m0:    cmp al,2
        jne .m1
        WARNB 4                         ; right after mode 13h and AX=101Bh again
        jmp .m2
.m1:    FAILB 1
.m2:    call tend
        ret

; Mode 13h (IBM's 256-colour table), then AX=101Bh on all 256 entries: the BIOS call of the
; 'AX=101B grey summing vs IBM' line, also its second try in dacconf. Keeps all registers.

grey13: pusha
        mov ax,0x13
        int 0x10
        mov ax,0x101B
        xor bx,bx
        mov cx,256
        int 0x10
        popa
        ret

; IBM grey summing formula for one DAC entry of dac_col.

greyof: ; DI -> component inside dac_col: AL = (30R+59G+11B+50)/100 of that entry
        push bx
        push dx
        push di
        mov ax,di
        sub ax,dac_col
        mov bl,3
        div bl
        movzx ax,al
        imul ax,ax,3
        add ax,dac_col
        mov di,ax
        movzx ax,byte [di]
        imul ax,ax,30
        mov bx,ax
        movzx ax,byte [di+1]
        imul ax,ax,59
        add bx,ax
        movzx ax,byte [di+2]
        imul ax,ax,11
        add ax,bx
        add ax,50
        mov bl,100
        div bl
        pop di
        pop dx
        pop bx
        ret
paltab  db 0,1,2,3,4,5,0x14,7,0x38,0x39,0x3A,0x3B,0x3C,0x3D,0x3E,0x3D,0

; AH=1Ch save state in mode 03 (cursor 5,5, DAC entry 1 changed), mode 13h, restore. Fail bits:
; 1 AH=1Ch not supported, 2 registers after restore differ from the same 62 registers read just before
; the save (a self-comparison: the restore must give back the state the save took, RBIL INT 10/AH=1Ch),
; 4 BIOS mode byte not 03, 8 DAC entry 1 not restored.

saverest:
        mov ax,3
        int 0x10
        TB C_VGA,'AH=1C save/restore video state'
        call tdots
        mov ax,0x1C00
        mov cx,7
        int 0x10
        cmp al,0x1C
        je .a
        FAILB 1
        jmp .x
.a:     mov [tmpw],bx
        PS 'size '
        movzx eax,word [tmpw]
        shl eax,6
        call pdec
        mov ah,2
        xor bh,bh
        mov dx,0x0505
        int 0x10
        mov ax,0x1010
        mov bx,1
        mov dh,1
        mov cx,0x0203
        int 0x10
        mov si,vgalist                  ; the state before the save: what the restore must give back
        mov cx,62
        mov di,snapB
        call snap
        push es
        mov es,[scrseg]
        xor bx,bx
        mov ax,0x1C01
        mov cx,7
        int 0x10
        pop es
        mov ax,0x13
        int 0x10
        push es
        mov es,[scrseg]
        xor bx,bx
        mov ax,0x1C02
        mov cx,7
        int 0x10
        pop es
        mov si,vgalist
        mov cx,62
        mov di,snapA
        call snap
        mov si,vgalist
        mov cx,62
        mov bx,snapA
        mov di,snapB
        mov dx,2
        call cmpsnap
        push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x449]
        pop es
        cmp al,3
        je .b
        FAILB 4
.b:     mov ax,0x1015
        mov bx,1
        int 0x10
        cmp dh,1
        jne .c
        cmp cx,0x0203
        je .x
.c:     FAILB 8
.x:     call tend
        ret

; Font information and loading. Fail bits per test:
;   1130 BH=3   1 CX/DL wrong (16 / 24 rows), 2 glyph 1 not the IBM 8x8 smiley
;   1130 BH=4   1 upper-half 8x8 table blank at glyph 80h; WARN 02 glyph 80h not the IBM design (a
;               BIOS with another font)
;   1130 BH=6   2 glyph 1 not the IBM 8x16 smiley
;   1130 BH=2   WARN 01 when the 8x14 pointer equals the 8x16 one (a BIOS without an 8x14 font)
;   1130 BH=1   1 INT 43h in mode 13h not the 8x8 font
;   1111/1112/1114 load   1 BIOS rows/height wrong, 2 CR09 character height wrong

fonts:  mov ax,3
        int 0x10
        TB C_EGA,'AX=1130 BH=3 8x8 font'
        call tdots
        mov bh,3
        call fptr
        mov [f8],ax
        mov [f8+2],dx
        cmp cx,16
        jne .f1
        cmp bl,24
        je .f1b
.f1:    FAILB 1
.f1b:   mov si,g8
        mov bx,8
        mov cx,8
        call fcmp
        jz .f2
        FAILB 2
.f2:    call tend
        TB C_EGA,'AX=1130 BH=4 8x8 upper half'
        call tdots
        mov bh,4
        call fptr
        mov si,g8u
        xor bx,bx
        mov cx,8
        call fcmp
        jz .u2
        push ds                         ; not IBM's glyph 80h: blank is a wrong table (FAIL), another
        mov ds,dx                       ; font design WARN 02
        mov si,ax
        lodsd
        or eax,[si]
        pop ds
        jnz .u1
        FAILB 1
        jmp .u2
.u1:    PS 'glyph 80h not the IBM design'
        WARNB 2
.u2:    call tend
        TB C_EGA,'AX=1130 BH=6 8x16 font'
        call tdots
        mov bh,6
        call fptr
        mov [f16],ax
        mov [f16+2],dx
        mov si,g16
        mov bx,16
        mov cx,16
        call fcmp
        jz .f3
        FAILB 2
.f3:    call tend
        TB C_EGA,'AX=1130 BH=2 8x14 font'
        call tdots
        mov bh,2
        call fptr
        cmp ax,[f16]
        jne .f4
        PS 'same as 8x16 (no 8x14 font)'
        WARNB 1
        call tend
        SKIPL C_EGA,'8x14 glyphs (AX=1101h, 1111h, 1122h)','no 8x14 font in this BIOS: the 8x16 font is checked'
        jmp .f4b
.f4:    call tend
.f4b:
        mov ax,0x13
        int 0x10
        TB C_EGA,'AX=1130 BH=1 INT43 in mode 13'
        call tdots
        mov bh,1
        call fptr
        cmp ax,[f8]
        jne .f5
        cmp dx,[f8+2]
        je .f6
.f5:    FAILB 1
.f6:    call tend
        ; font loads
        mov word [vi],0
.ld:    mov si,[vi]
        imul si,si,5
        add si,fldtab
        mov [ent],si
        mov ax,3
        int 0x10
        mov si,[ent]
        mov ax,[si]
        xor bl,bl
        int 0x10
        mov si,[ent]
        mov al,[si+4]                   ; the category from fldtab
        mov [tcat],al
        TBK 'AX='
        mov si,[ent]
        mov ax,[si]
        call phex4
        PS ' font load rows/height'
        call tdots
        push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x484]
        mov ah,[es:0x485]
        pop es
        mov si,[ent]
        cmp ax,[si+2]
        je .l1
        FAILB 1
.l1:    RC 9
        and al,0x1F
        inc al
        mov si,[ent]
        cmp al,[si+3]
        je .l2
        FAILB 2
.l2:    call tend
        inc word [vi]
        cmp word [vi],3
        jb .ld
        mov ax,3
        int 0x10
        ret
fldtab  dw 0x1111                       ; AX, rows - 1, height, category
        db 27,14,C_EGA
        dw 0x1112
        db 49,8,C_EGA
        dw 0x1114
        db 24,16,C_VGA
g8      db 0x7E,0x81,0xA5,0x81,0xBD,0x99,0x81,0x7E
g8u     db 0x78,0xCC,0xC0,0xCC,0x78,0x18,0x0C,0x78
g16     db 0x00,0x00,0x7E,0x81,0xA5,0x81,0x81,0xBD,0x99,0x81,0x81,0x7E,0x00,0x00,0x00,0x00

; AX=1130h: BH = font -> DX:AX pointer, CX bytes per character, BL = rows - 1.

fptr:   push es                         ; BH -> DX:AX font ptr, CX, BL=DL
        push bp
        mov ax,0x1130
        int 0x10
        mov ax,bp
        mov [tmpd],ax
        mov [tmpd+2],es
        mov bl,dl
        pop bp
        pop es
        mov ax,[tmpd]
        mov dx,[tmpd+2]
        ret

fcmp:   ; DX:AX font, BX = bytes/char, SI = expected glyph 1, CX = len -> ZF
        push es
        push di
        mov es,dx
        mov di,ax
        add di,bx
        repe cmpsb
        pop di
        pop es
        ret

; AH=12h alternate select. Fail bits per test:
;   BL=30 scan lines  1 not supported, 2 350 lines not set (CR12) or 40:85 not 14, 4 400 not restored
;   BL=30 mode 07h    1 not 350 lines (CR12), 2 not 9 dots wide (SR01 bit 0), 4 40:84 not 24, 40:85
;                     not 14 or 40:63 not 3B4h (B12.30-1; MODE-3: 9x14 cells, 720x350; MODE-12;
;                     BDA-12, BDA-13; MODE-14)
;   BL=31 palette     1 not supported, 2 palette reloaded although disabled, 4 not reloaded when enabled
;   BL=32 video       1 not supported or CR01 changed
;   BL=35 switch      mode 03h, a 160-byte buffer of 55h at ES:DX, AX=1202h (active video off,
;                     state saved), AH=02h (cursor to row 10, column 5) while off, AX=1203h (on
;                     again, state back) (IBM PS/2 BIOS reference INT 10H AH=12H BL=35H; Ferraro
;                     11.13.8): 1 AL not 12h after 02h or 03h, 2 nothing written in the first 128
;                     bytes, 4 a byte past 128 written (the state is at most 128 bytes), 8 the chip
;                     does not answer after 03h (SR index 01h does not read back), 10h a register of
;                     the 62 not back, 20h the BIOS data 0040:0049h-0066h not back, 40h AX=1201h or
;                     AX=1280h (nothing to switch) did not return AL as given or wrote the buffer;
;                     WARN 1 the chip still answered between 02h and 03h (its decoders stayed on:
;                     a board that decodes 3C3h, CR65 bit 2 = 1, gets the switch through 3C3h,
;                     issue #143). /V: D:DSW
;   BL=33 grey        1 not supported, 2 grey summing not applied in 13h, 4 still applied after off
;   BL=36 screen      1 SR01 bit 5 not set/cleared

altsel: TB C_VGA,'AH=12 BL=30 350 / 400 scan lines'
        call tdots
        mov ax,0x1201
        mov bl,0x30
        int 0x10
        cmp al,0x12
        je .a
        FAILB 1
.a:     mov ax,3
        int 0x10
        call getvde
        cmp ax,350
        je .b
        FAILB 2
.b:     push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x485]
        pop es
        cmp al,14
        je .c
        FAILB 2
.c:     mov ax,0x1202
        mov bl,0x30
        int 0x10
        mov ax,3
        int 0x10
        call getvde
        cmp ax,400
        je .d
        FAILB 4
.d:     call tend
        TB C_MDA,'AH=12 BL=30 mode 07h at 350 lines'
        call tdots
        mov ax,0x1201
        mov bl,0x30
        int 0x10
        mov ax,7
        int 0x10
        call getvde                     ; the mono CRTC at 3B4h (readreg follows MISC bit 0)
        cmp ax,350
        je .m1
        FAILB 1
.m1:    RS 1
        test al,1                       ; SR01 bit 0 = 0: 9-dot characters
        jz .m2
        FAILB 2
.m2:    push es
        xor ax,ax
        mov es,ax
        cmp byte [es:0x484],24
        jne .m3x
        cmp byte [es:0x485],14
        jne .m3x
        cmp word [es:0x463],0x3B4
        je .m3
.m3x:   FAILB 4
.m3:    pop es
        mov ax,0x1202
        mov bl,0x30
        int 0x10
        mov ax,3
        int 0x10
        call tend
        TB C_VGA,'AH=12 BL=31 default palette loading'
        call tdots
        mov ax,0x1201
        mov bl,0x31
        int 0x10
        cmp al,0x12
        je .e
        FAILB 1
.e:     mov ax,0x1010
        mov bx,1
        mov dh,1
        mov cx,0x0203
        int 0x10
        mov ax,3
        int 0x10
        mov ax,0x1015
        mov bx,1
        int 0x10
        cmp dh,1
        jne .f
        cmp cx,0x0203
        je .g
.f:     FAILB 2
.g:     mov ax,0x1200
        mov bl,0x31
        int 0x10
        mov ax,3
        int 0x10
        mov ax,0x1015
        mov bx,1
        int 0x10
        cmp dh,0
        jne .h
        cmp cx,0x002A
        je .i
.h:     FAILB 4
.i:     call tend
        TB C_VGA,'AH=12 BL=32 video disable/enable'
        call tdots
        mov ax,0x1201
        mov bl,0x32
        int 0x10
        mov [tmpb],al
        mov ax,0x1200
        mov bl,0x32
        int 0x10
        cmp al,0x12
        jne .j
        cmp byte [tmpb],0x12
        jne .j
        RC 1
        cmp al,0x4F
        je .k
.j:     FAILB 1
.k:     call tend
        call dswitch
        TB C_VGA,'AH=12 BL=33 grey summing on mode set'
        call tdots
        mov ax,0x1200
        mov bl,0x33
        int 0x10
        cmp al,0x12
        je .l
        FAILB 1
.l:     mov ax,0x13
        int 0x10
        mov di,dacbuf
        mov al,1
        mov cx,1
        call dacread
        mov di,dac_col+3
        call greyof
        mov ah,al
        mov si,dacbuf
        mov cx,3
.gc:    mov al,[si]
        sub al,ah
        jns .gp
        neg al
.gp:    cmp al,1
        jbe .gn
        FAILB 2
.gn:    inc si
        loop .gc
.m:     mov ax,0x1201
        mov bl,0x33
        int 0x10
        mov ax,0x13
        int 0x10
        mov di,dacbuf
        mov al,1
        mov cx,1
        call dacread
        mov si,dacbuf
        mov di,dac_col+3
        mov cx,3
        repe cmpsb
        je .n
        FAILB 4
.n:     call tend
        mov ax,3
        int 0x10
        TB C_VGA,'AH=12 BL=36 screen off/on (SR01.5)'
        call tdots
        mov ax,0x1201
        mov bl,0x36
        int 0x10
        cmp al,0x12
        jne .o
        RS 1
        test al,0x20
        jz .o
        mov ax,0x1200
        mov bl,0x36
        int 0x10
        RS 1
        test al,0x20
        jz .p
.o:     FAILB 1
.p:     call tend
        ret

; AH=12h BL=35h display switch (bits: the altsel legend above). The calls between AX=1202h and
; AX=1203h print nothing: the card may decode nothing then.
dswitch:
        mov ax,3
        int 0x10
        TB C_VGA,'AH=12 BL=35 display switch'
        call tdots
        mov si,vgalist                  ; the state before the switch: what AX=1203h must give back
        mov cx,62
        mov di,snapB
        call snap
        call bdasnap
        push ds
        pop es
        mov di,cmpbuf
        mov al,0x55
        mov cx,160
        rep stosb
        mov ax,0x1202
        mov bl,0x35
        mov dx,cmpbuf
        int 0x10
        mov [tmpb],al
        call seqans
        mov [tmpb2],al                  ; SR index read back while off
        mov ah,2
        xor bh,bh
        mov dx,0x0A05
        int 0x10
        push ds
        pop es
        mov ax,0x1203
        mov bl,0x35
        mov dx,cmpbuf
        int 0x10
        mov [tmpw],ax
        call seqans
        mov [tmpw2],ax
        VS 'D:DSW a2='
        mov al,[tmpb]
        call vhex2
        VS ' off='
        mov al,[tmpb2]
        call vhex2
        VS ' a3='
        mov al,[tmpw]
        call vhex2
        VS ' on='
        mov al,[tmpw2]
        call vhex2
        call vnl
        cmp byte [tmpb],0x12
        jne .f1
        cmp byte [tmpw],0x12
        je .s
.f1:    FAILB 1
.s:     mov si,cmpbuf
        mov cx,128
.s1:    cmp byte [si],0x55
        jne .g
        inc si
        loop .s1
        FAILB 2
.g:     mov si,cmpbuf+128
        mov cx,32
.g1:    cmp byte [si],0x55
        je .g2
        FAILB 4
        jmp .on
.g2:    inc si
        loop .g1
.on:    mov al,[tmpw2]
        and al,0x1F
        cmp al,1
        je .off
        FAILB 8
.off:   mov al,[tmpb2]
        and al,0x1F
        cmp al,1
        jne .r
        WARNB 1
.r:     mov si,vgalist
        mov cx,62
        mov di,snapA
        call snap
        mov si,vgalist
        mov cx,62
        mov bx,snapA
        mov di,snapB
        mov dx,0x10
        call cmpsnap
        call bdacmp
        je .n
        FAILB 0x20
.n:     mov si,cmpbuf                   ; AL=01h and 80h: nothing to switch, AL back as given
        mov di,palbuf
        mov cx,160
        rep movsb
        mov byte [tmpb],0x01
.n1:    push ds
        pop es
        mov al,[tmpb]
        mov ah,0x12
        mov bl,0x35
        mov dx,cmpbuf
        int 0x10
        cmp al,[tmpb]
        jne .nf
        push ds
        pop es
        mov si,cmpbuf
        mov di,palbuf
        mov cx,160
        repe cmpsb
        je .nn
.nf:    FAILB 0x40
.nn:    cmp byte [tmpb],0x80
        je .x
        mov byte [tmpb],0x80
        jmp .n1
.x:     call tend
        mov ax,3
        int 0x10
        ret

; seqans: AL = the sequencer index read back after writing 01h to 3C4h: 01h in bits 4-0 when the
; chip decodes its ports, FFh from an empty bus when it does not (the test the ROM's wake-up makes).
seqans: mov dx,0x3C4
        mov al,1
        out dx,al
        in al,dx
        ret

; bdasnap / bdacmp: the video BIOS data 0040:0049h-0066h into dsbuf / compared with it (ZF = 1:
; equal). Change: AX, CX, SI, DI.
bdasnap:
        push ds
        push es
        push ds
        pop es
        push 0x40
        pop ds
        mov si,0x49
        mov di,dsbuf
        mov cx,0x66-0x49+1
        rep movsb
        pop es
        pop ds
        ret
bdacmp: push ds
        push es
        push ds
        pop es
        push 0x40
        pop ds
        mov si,0x49
        mov di,dsbuf
        mov cx,0x66-0x49+1
        repe cmpsb
        pop es
        pop ds
        ret

; Fail bit 1 per test: AH=1Ah display combination not 08h (VGA colour) or set not accepted;
; AH=1Ah also: 2 an entry of the DCC table (0040:00A8h -> save pointer table +10h -> secondary
; table +02h; IBM PS/2 BIOS reference Figure 3-21, TAB-22: each entry the alternate display type,
; then the active one) set with AX=1A01h (BL = the active, BH = the alternate), 0040:008Ah spoiled
; to FFh first, did not give AL = 1Ah, 0040:008Ah = the entry's number and AX=1A00h the same pair,
; or no table was found; WARN 1 the pair 0Bh/0Ch (two MCGA displays, no table holds it) did not
; return AL = 1Ah or changed 0040:008Ah or AX=1A00h (B1A01-1: a pair no entry holds is accepted
; and records nothing); WARN 2 0040:008Ah was not 0Bh before the test's first AX=1A01h, the entry
; of a VGA with a colour display in IBM's table (BDA-18; a game reads the byte itself, issue #176);
; 0040:008Ah is put back as found;
; AH=12h BL=10h not 'colour, 256 KB' (BX=0003h); AH=1Bh static table not the IBM modes mask
; (FFh E0h 0Fh) and 7 scan line flags.
;   AH=14h-19h no action  in mode 03h, each AH from 14h to 19h called with AL=FFh and a pattern in
;                         BX, CX, DX, SI, DI and BP: 1 a register came back changed (AX, BX, CX,
;                         DX, SI, DI, BP, DS or ES), 2 the video BIOS data 0040:0049h-0066h changed.
;                         The AH values that failed are printed. IBM PS/2 and PC BIOS Interface
;                         Technical Reference (1987), INT 10H pp. 2-10, 2-37, 2-38: 14h (LCD font)
;                         and 15h (physical display parameters) are PC Convertible functions, "for
;                         all others no action is performed"; 16h-19h are reserved. AL=FFh is a no
;                         operation even for the Convertible's 14h.

; dccset: fail bit 2 and warn bit 1 of the AH=1Ah test (above).
dccset: xor ax,ax
        mov fs,ax
        mov al,[fs:0x48A]
        mov [tmpb2],al                  ; the index as found
        les si,[fs:0x4A8]               ; the save pointer table
        les si,[es:si+0x10]             ; the secondary save pointer table
        mov ax,es
        or ax,si
        jz .none
        les si,[es:si+2]                ; the DCC table
        mov ax,es
        or ax,si
        jz .none
        movzx cx,byte [es:si]
        jcxz .none
        cmp cx,16
        jbe .k
        mov cx,16
.k:     xor dx,dx                       ; DL = the entry's number
.l:     mov bx,[es:si+4]
        xchg bl,bh                      ; BL = the active, BH = the alternate display
        mov [tmpw],bx
        mov byte [fs:0x48A],0xFF
        push cx
        push dx
        push si
        push es
        mov ax,0x1A01
        int 0x10
        mov [tmpb],al
        mov ax,0x1A00
        int 0x10
        pop es
        pop si
        pop dx
        pop cx
        xor ax,ax
        mov fs,ax
        cmp byte [tmpb],0x1A
        jne .f
        cmp [fs:0x48A],dl
        jne .f
        cmp bx,[tmpw]
        je .ok
.f:     FAILB 2
.ok:    add si,2
        inc dx
        loop .l
        jmp .u
.none:  FAILB 2
.u:     push ds
        pop es
        mov ax,0x1A01                   ; the VGA's pair again, then one no table holds
        mov bx,0x0008
        int 0x10
        xor ax,ax
        mov fs,ax
        mov al,[fs:0x48A]
        mov [tmpb],al
        mov ax,0x1A01
        mov bx,0x0C0B
        int 0x10
        cmp al,0x1A
        jne .w
        xor ax,ax
        mov fs,ax
        mov al,[fs:0x48A]
        cmp al,[tmpb]
        jne .w
        mov ax,0x1A00
        int 0x10
        cmp bx,0x0008
        je .x
.w:     WARNB 1
.x:     xor ax,ax
        mov fs,ax
        mov al,[tmpb2]
        mov [fs:0x48A],al
        ret

misc_bios:
        mov ax,3
        int 0x10
        TB C_VGA,'AH=1A display combination code'
        call tdots
        xor ax,ax
        mov fs,ax
        cmp byte [fs:0x48A],0x0B        ; the index POST left (BDA-18)
        je .p
        WARNB 2
.p:     mov ax,0x1A00
        int 0x10
        cmp al,0x1A
        jne .a
        cmp bx,0x0008
        jne .a
        mov ax,0x1A01
        mov bx,0x0008
        int 0x10
        cmp al,0x1A
        je .b
.a:     FAILB 1
.b:     call dccset
        call tend
        TB C_EGA,'AH=12 BL=10 EGA info'
        call tdots
        mov ah,0x12
        mov bl,0x10
        int 0x10
        cmp bx,0x0003
        je .c
        FAILB 1
.c:     call tend
        TB C_VGA,'AH=1B static functionality table'
        call tdots
        mov di,dsbuf
        xor bx,bx
        mov ah,0x1B
        int 0x10
        cmp al,0x1B
        jne .d
        push es
        les si,[dsbuf]
        mov eax,[es:si]
        mov bl,[es:si+7]
        pop es
        mov [tmpd],eax
        mov al,[tmpd]
        call phex2
        mov al,[tmpd+1]
        call phex2
        mov al,[tmpd+2]
        call phex2
        and dword [tmpd],0x00FFFFFF
        cmp dword [tmpd],0x000FE0FF
        jne .d
        cmp bl,7
        je .e
.d:     FAILB 1
.e:     call tend
        TB C_VGA,'AH=14-19 no action, registers kept'
        call tdots
        push ds                         ; snapshot of the video BIOS data
        push 0x40
        pop ds
        mov si,0x49
        mov di,dsbuf
        mov cx,0x66-0x49+1
        rep movsb
        pop ds
        mov byte [tmpb],0x14
.u:     mov ah,[tmpb]
        mov al,0xFF
        mov [u10ax],ax
        push bp
        mov bx,0x1234
        mov cx,0x5678
        mov dx,0x9ABC
        mov si,0x1357
        mov di,0x2468
        mov bp,0x0ACE
        int 0x10
        mov [cs:u10ds],ds
        push cs
        pop ds
        mov [u10es],es
        push cs
        pop es
        mov byte [tmpb2],0
        cmp ax,[u10ax]
        jne .ur
        cmp bx,0x1234
        jne .ur
        cmp cx,0x5678
        jne .ur
        cmp dx,0x9ABC
        jne .ur
        cmp si,0x1357
        jne .ur
        cmp di,0x2468
        jne .ur
        cmp bp,0x0ACE
        jne .ur
        mov ax,cs
        cmp [u10ds],ax
        jne .ur
        cmp [u10es],ax
        je .ub
.ur:    FAILB 1
        mov byte [tmpb2],1
.ub:    pop bp
        push ds
        push 0x40
        pop ds
        mov si,0x49
        mov di,dsbuf
        mov cx,0x66-0x49+1
        repe cmpsb
        pop ds
        je .uc
        FAILB 2
        mov byte [tmpb2],1
.uc:    cmp byte [tmpb2],0
        je .un
        mov al,[tmpb]
        call phex2
        call sp1
.un:    inc byte [tmpb]
        cmp byte [tmpb],0x19
        jbe .u
        call tend
        ret

; Vertical display end from CR12 and CR07 bits 1/6, plus 1 (the standard bits: the VGA modes these
; tests set have no S3 overflow bit on, S3TESTS checks it).

getvde: RC 0x12                         ; -> AX = vertical display end + 1
        movzx bx,al
        RC 7
        test al,2
        jz .1
        or bh,1
.1:     test al,0x40
        jz .2
        or bh,2
.2:     mov ax,bx
        inc ax
        ret

; ======================================================================
; VESA global

; VBE functions that do not depend on a mode. Fail/warn bits per test:
;   4F00 VESA   fail 1 status, signature or version < 1.2; warn 1 wrote past 256 bytes, warn 2 mode
;               list inside the caller's buffer
;   OEM string  INFO
;   4F00 VBE2   fail 1 status/signature or wrote past 512 bytes; vendor/product/revision printed
;   modes       INFO, the standard modes 100h-107h and 110h-11Ah missing from the list (VBE requires
;               no mode; the Trio64V2 rule that its BIOS lists them all is S3TESTS's)
;   4F08        fail 1 BL=01h (get) does not report the width BL=00h BH=08h set (status 004Fh, BH = the
;               width), or not 6 bits when that set was refused (the VGA DAC's width). The width is
;               put back to 6 bits. That the S3 DAC is 6 bits only (no 8-bit claim) is S3TESTS's
;   4F04        fail 1 state buffer size call failed
;   4F0A        fail 1 no protected mode interface
;   4F01 guard  fail 1 4F01 writes past 256 bytes

vesa_global:
        ; 4F00 with VESA signature: must not write past 256 bytes
        mov di,vbeinfo
        mov cx,768
        mov al,0xCC
        rep stosb
        mov dword [vbeinfo],'VESA'
        mov ax,0x4F00
        mov di,vbeinfo
        int 0x10
        mov [tmpw],ax
        mov dword [vtag],'4F00'         ; /V: the info block
        mov si,vbeinfo
        mov cx,256
        call vblk
        TB C_VBE,'4F00 VESA sig: '
        mov ax,[vbeinfo+4]
        mov al,ah
        call phex2
        mov al,'.'
        call putc
        mov al,[vbeinfo+4]
        call phex2
        call sp1
        movzx eax,word [vbeinfo+0x12]
        shl eax,6
        call pdec
        PS 'KB'
        call tdots
        cmp word [tmpw],0x004F
        jne .f0
        cmp dword [vbeinfo],'VESA'
        jne .f0
        cmp word [vbeinfo+4],0x0102
        jb .f0
        jmp .g0
.f0:    FAILB 1
.g0:    mov si,vbeinfo+256
        mov cx,512
.gl:    cmp byte [si],0xCC
        jne .gw
        inc si
        loop .gl
        jmp .gm
.gw:    PS 'wrote past 256 bytes '
        WARNB 1
.gm:    ; mode list must not live inside the caller's buffer for VBE 1.x callers
        mov ax,[vbeinfo+0x10]
        mov bx,ds
        cmp ax,bx
        jne .gn
        PS 'mode list inside buffer '
        WARNB 2
.gn:    call tend
        ; no VESA BIOS (4F00 not 004Fh or no VESA signature): the block holds the CCh fill, so
        ; nothing is taken from it - no mode list, no banks (the VRAM test would walk CCCCh banks),
        ; no VBE version, no OEM string
        cmp word [tmpw],0x004F
        jne .nov
        cmp dword [vbeinfo],'VESA'
        je .vok
.nov:   mov word [mlist],0xFFFF
        mov word [banks],0
        mov word [vbever],0
        jmp .oemd
.vok:   push ds                         ; copy mode list
        lds si,[vbeinfo+0x0E]
        mov di,mlist
        mov cx,127
.cp:    lodsw
        stosw
        cmp ax,0xFFFF
        je .cd
        loop .cp
        mov ax,0xFFFF
        stosw
.cd:    pop ds
        mov ax,[vbeinfo+0x12]
        mov [banks],ax
        mov ax,[vbeinfo+4]              ; VBE version: the VBE 2.0 functions are tested from 2.0 on
        mov [vbever],ax
        ; OEM string (ES:SI; DS stays the tool's segment, putc is DS-relative)
        TB C_VBE,'OEM string: '
        push es
        mov ax,[vbeinfo+8]
        mov es,ax
        mov si,[vbeinfo+6]
        mov cx,48
        call putf
        pop es
        mov byte [infoflag],1
        call tend
.oemd:  ; 4F00 with VBE2 signature
        mov di,vbe2buf
        mov cx,768
        mov al,0xCC
        rep stosb
        mov dword [vbe2buf],'VBE2'
        mov ax,0x4F00
        mov di,vbe2buf
        int 0x10
        mov [tmpw],ax
        mov dword [vtag],'VBE2'         ; /V: the 512-byte info block
        mov si,vbe2buf
        mov cx,512
        call vblk
        TB C_VBE,'4F00 VBE2 sig, 512 byte block'
        call tdots
        cmp word [tmpw],0x004F
        jne .v1
        cmp dword [vbe2buf],'VESA'
        jne .v1
        mov si,vbe2buf+512
        mov cx,256
.vl:    cmp byte [si],0xCC
        jne .v1
        inc si
        loop .vl
        jmp .v2
.v1:    FAILB 1
        jmp .v4                         ; no VBE 2.0 block: its string pointers are fill
.v2:    cmp word [vbe2buf+4],0x0200
        jb .v4
        mov si,0x16                     ; vendor, product, revision strings
.v3:    push si
        call sp1
        mov al,'"'
        call putc
        push es                         ; ES:SI = the string (DS stays, putc is DS-relative)
        mov ax,[vbe2buf+si+2]
        mov es,ax
        mov ax,[vbe2buf+si]
        mov si,ax
        mov ax,es
        or ax,si
        jz .vz
        mov cx,32
        call putf
.vz:    pop es
        mov al,'"'
        call putc
        pop si
        add si,4
        cmp si,0x22
        jb .v3
.v4:    call tend
        ; required standard modes present
        TB C_VBE,'Standard modes 100-107,110-11A listed'
        call tdots
        mov si,reqmodes
.rq:    lodsw
        cmp ax,0xFFFF
        je .rqd
        mov bx,ax
        push si
        mov si,mlist
.sr:    lodsw
        cmp ax,0xFFFF
        je .miss
        cmp ax,bx
        je .fnd
        jmp .sr
.miss:  mov ax,bx
        call phex4
        call sp1
        mov byte [infoflag],1           ; VBE requires no mode: a BIOS lists the modes it implements
.fnd:   pop si
        jmp .rq
.rqd:   call tend
        ; 4F08: the width set is the width read back
        TB C_VBE,'4F08 DAC width set/get'
        call tdots
        mov ax,0x4F08
        mov bx,0x0800
        int 0x10
        mov [tmpw],ax
        mov [tmpw2],bx
        mov ax,0x4F08
        mov bx,0x0001
        int 0x10
        mov [tmpw3],bx
        mov ax,0x4F08                   ; back to 6 bits
        mov bx,0x0600
        int 0x10
        mov ax,[tmpw]
        call phex4
        call sp1
        mov al,[tmpw3+1]
        call phex2
        mov al,6                        ; refused: the VGA DAC's 6 bits
        cmp word [tmpw],0x004F
        jne .o8
        mov al,[tmpw2+1]                ; set: the width it reported
.o8:    cmp [tmpw3+1],al
        je .r8
        FAILB 1
.r8:    call tend
        ; 4F04 size
        TB C_VBE,'4F04 state buffer size'
        call tdots
        mov ax,0x4F04
        xor dl,dl
        mov cx,0x000F
        int 0x10
        mov [tmpw],ax
        mov [sbsize],bx
        movzx eax,word [sbsize]
        shl eax,6
        call pdec
        PS ' bytes'
        cmp word [tmpw],0x004F
        je .s4
        FAILB 1
.s4:    call tend
        ; 4F0A
        TB C_VBE,'4F0A protected mode interface'
        call tdots
        call vbe1x
        jc .ra
        push es
        mov ax,0x4F0A
        xor bl,bl
        int 0x10
        mov [tmpw],ax
        mov [tmpw2],cx
        pop es
        mov ax,[tmpw]
        call phex4
        call sp1
        mov ax,[tmpw2]
        call phex4
        cmp word [tmpw],0x004F
        jne .fa
        cmp word [tmpw2],0
        jne .ra
.fa:    FAILB 1
.ra:    call tend
        ; 4F01 guard
        TB C_VBE,'4F01 writes 256 bytes only'
        call tdots
        mov di,mibuf
        mov cx,512
        mov al,0xCC
        rep stosb
        mov ax,0x4F01
        mov cx,0x101
        mov di,mibuf
        int 0x10
        mov si,mibuf+256
        mov cx,256
.mg:    cmp byte [si],0xCC
        jne .mgf
        inc si
        loop .mg
        jmp .mgo
.mgf:   FAILB 1
.mgo:   call tend
        ret
reqmodes dw 0x100,0x101,0x102,0x103,0x104,0x105,0x106,0x107
        dw 0x110,0x111,0x112,0x113,0x114,0x115,0x116,0x117,0x118,0x119,0x11A,0xFFFF

; ======================================================================
; Every mode in the 4F00 list: vesa_one (banked), then vesa_lfb when 4F01 offers a linear buffer.

vesa_modes:
        mov word [mi],0
.l:     mov si,[mi]
        shl si,1
        mov ax,[mlist+si]
        cmp ax,0xFFFF
        je .d
        mov [vm],ax
        mov byte [lfbmode],0
        call vesa_one
        cmp byte [lfbav],0
        je .n
        mov byte [lfbmode],1
        call vesa_lfb
.n:     inc word [mi]
        jmp .l
.d:     ret

; One VESA mode, banked. Fail bits:
;   1  4F01 failed            2  window A not 64 KB granularity/size at A000h, readable+writable
;   4  4F01 layout implausible (pitch < width, size > memory, colour masks not 5:5:5, 5:6:5 or 8:8:8)
;   8  4F02 failed or 4F03 reports another mode     10 refresh outside 56-90 Hz (an interlaced mode's
;                                                      field rate is measured)
;   20 first/last byte through the window wrong (planar: per plane at every bank, see planchk)
;   40 4F06 BL=1 pitch differs from 4F01            80 4F07 start get/set or 4F09 8-bit palette wrong
; The bits 100 (CRTC geometry), 200 (data book colour mode and clock rules), 400 (refresh against the
; CRTC and PLL prediction), 800 (memory mapping), 1000 (register rules) and the warn bits (prediction
; off by a factor 2, DCLK above the data book maximum, CR50, VCO, interlace, LFB on a planar mode,
; the DMT horizontal pulses, register rules) read the S3 registers: since issue #253 they are on
; S3TESTS's line of the mode, with the same bit values. The line ends with the measured refresh. The
; default refresh rate of a mode is the BIOS's choice: VALIDATE measures it but does not judge it
; against a rate. INFO for modes the BIOS marks unsupported. Expect PASS.

vesa_one:
        mov byte [lfbav],0
        mov ax,[vm]
        mov dl,0                        ; 'VESA mmmm'
        mov byte [tcat],C_VBE
        call tbvesa
        call getinfo
        jnc .i1
        call tdots
        FAILB 1
        jmp .end
.i1:    call presmode
        call flush
        call tdots
        test byte [mibuf],1
        jnz .sup
        PS 'not supported'
        mov byte [infoflag],1
        jmp .end
.sup:   test byte [mibuf],0x80
        jz .nl
        cmp dword [mibuf+0x28],0
        je .nl
        mov byte [lfbav],1
.nl:    mov byte [istext],0
        test byte [mibuf],0x10
        jnz .gfx
        mov byte [istext],1
        jmp .set
.gfx:   mov al,[mibuf+2]                ; window A
        and al,7
        cmp al,7
        jne .wf
        cmp word [mibuf+4],64
        jne .wf
        cmp word [mibuf+6],64
        jne .wf
        cmp word [mibuf+8],0xA000
        je .lay
.wf:    FAILB 2
.lay:   call layout
.set:   mov ax,0x4F02
        mov bx,[vm]
        int 0x10
        cmp ax,0x004F
        jne .sf
        mov ax,0x4F03
        int 0x10
        and bx,0x3FFF
        cmp bx,[vm]
        je .s2
.sf:    FAILB 8
        jmp .end
.s2:    call measure
        mov [hz],ax
        cmp ax,560                      ; an interlaced mode's field rate (S3TESTS names one, WARN
        jb .hf                          ; 10 there) is measured, inside 56-90 Hz too
        cmp ax,900
        jbe .k4
.hf:    FAILB 0x10
.k4:    cmp byte [istext],1
        je .rep
        cmp byte [mibuf+0x1B],3
        jne .pk
        call planchk                    ; 16-colour modes: every plane, every bank
        jnc .g6
        jmp .mf
.pk:    xor ebx,ebx                     ; first and last visible bytes via window A
        call bankrw
        jc .mf
        call lastoff
        call bankrw
        jnc .g6
.mf:    FAILB 0x20
.g6:    mov ax,0x4F06
        mov bl,1
        int 0x10
        cmp ax,0x004F
        jne .f6
        cmp bx,[mibuf+0x10]
        je .g7
.f6:    FAILB 0x40
.g7:    mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        mov dx,1
        int 0x10
        mov [tmpw],ax
        mov ax,0x4F07
        mov bx,1
        int 0x10
        mov [tmpw2],dx
        mov [tmpw3],cx
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        xor dx,dx
        int 0x10
        cmp word [tmpw],0x004F
        jne .f7
        cmp word [tmpw2],1
        jne .f7
        cmp word [tmpw3],0
        jne .f7
        call vbeq                       ; 4F09 is VBE 2.0
        jc .ds
        cmp byte [mibuf+0x19],8
        jne .ds
        cmp byte [mibuf+0x1B],4
        jne .ds
        mov dword [pal],0x00030201
        mov ax,0x4F09
        xor bl,bl
        mov cx,1
        mov dx,7
        mov di,pal
        int 0x10
        mov [tmpw],ax
        mov dword [pal2],0
        mov ax,0x4F09
        mov bl,1
        mov cx,1
        mov dx,7
        mov di,pal2
        int 0x10
        cmp word [tmpw],0x004F
        jne .f7
        mov eax,[pal2]
        and eax,0x00FFFFFF
        cmp eax,0x00030201
        je .ds
.f7:    FAILB 0x80
.ds:
.rep:   PS ' Hz '
        movzx eax,word [hz]
        call pdec10
.end:   call tend
        ret

; 16-colour modes: a different byte per plane at the start and end of every 64 KB bank, read back
; with read map select. Catches bank or plane mixups. Fail bit 20 of vesa_one; the line names the
; first wrong plane and offset. Every byte is read back even after a wrong one: /V logs each wrong
; byte (D:PLN; the value read tells which plane and offset it came from, pval and pbank), with a
; register dump at the first, while its bank is still selected.

planchk:                                ; CF on error
        movzx eax,word [mibuf+0x10]
        movzx edx,word [mibuf+0x14]
        imul eax,edx
        mov [psize],eax
        mov di,offl
        xor ecx,ecx
.b:     cmp ecx,[psize]
        jae .e
        mov [di],ecx
        add di,4
        mov eax,ecx
        add eax,0xFFFF
        cmp eax,[psize]
        jae .n
        mov [di],eax
        add di,4
.n:     add ecx,0x10000
        jmp .b
.e:     mov eax,[psize]
        dec eax
        mov [di],eax
        add di,4
        mov [offend],di
        mov dx,0x3CE                    ; write mode 0, no set/reset, no rotate, all bits
        mov ax,0x0005
        out dx,ax
        mov ax,0x0001
        out dx,ax
        mov ax,0x0003
        out dx,ax
        mov ax,0xFF08
        out dx,ax
        mov word [cur],offl
.w:     mov si,[cur]
        cmp si,[offend]
        jae .r0
        call pbank                      ; -> DI offset in window, BL base value
        xor cx,cx
.wp:    mov dx,0x3C4
        mov ah,1
        shl ah,cl
        mov al,2
        out dx,ax
        call pval                       ; AL = value for plane CL
        push es
        push word 0xA000
        pop es
        mov [es:di],al
        pop es
        inc cx
        cmp cx,4
        jb .wp
        add word [cur],4
        jmp .w
.r0:    mov dx,0x3C4
        mov ax,0x0F02
        out dx,ax
        mov byte [plbad],0
        mov word [cur],offl
.r:     mov si,[cur]
        cmp si,[offend]
        jae .ok
        call pbank
        xor cx,cx
.rp:    mov dx,0x3CE
        mov al,4
        mov ah,cl
        out dx,ax
        call pval
        mov ah,al
        push es
        push word 0xA000
        pop es
        mov al,[es:di]
        pop es
        cmp al,ah
        je .rn
        call plwrong
.rn:    inc cx
        cmp cx,4
        jb .rp
        add word [cur],4
        jmp .r
.ok:    mov dx,0x3CE
        mov ax,0x0004
        out dx,ax
        cmp byte [plbad],0
        jne .bad
        clc
        ret
.bad:   PS 'plane '
        mov al,[plcl]
        call phex2
        PS ' @'
        mov si,[plcur]
        mov ax,[si+2]
        call phex4
        mov ax,[si]
        call phex4
        call sp1
        stc
        ret

plwrong:                                ; planchk: AH expected, AL read, CL plane, [cur] the offset
        VS 'D:PLN p='
        push ax
        mov al,cl
        call vhex2
        VS ' a='
        push eax
        push si
        mov si,[cur]
        mov eax,[si]
        call vhex8
        pop si
        pop eax
        VS ' exp='
        mov al,ah
        call vhex2
        pop ax
        VS ' got='
        call vhex2
        call vnl
        cmp byte [plbad],0
        jne .r
        mov byte [plbad],1              ; the first: the line names it
        mov [plcl],cl
        push si
        mov si,[cur]
        mov [plcur],si
        pop si
        call vregs                      ; /V: the registers with the mode and this bank still set
.r:     ret

pval:   ; BL base, CL plane -> AL = BL + CL*47h
        mov al,0x47
        mul cl
        add al,bl
        ret

pbank:  ; SI -> offset entry: set bank, DI = offset in window, BL = pattern base for this entry
        mov ebx,[si]
        mov di,bx
        push si
        mov esi,ebx
        shr esi,16
        call setbank
        pop si
        mov ax,si
        sub ax,offl
        shr ax,2
        mov bl,0x1D
        mul bl
        add al,0x5A
        mov bl,al
        ret

; Printed after the refresh of a VGA mode line: line frequency in kHz, H = total pixels per line (the
; 'clock' value an LCD's manual adjustment wants) and V = total lines, from the standard registers
; CR00/CR06/CR07 and SR01 (8 or 9 dots, dot clock / 2). The S3 overflow bits (CR5D, CR5E) are not
; read: S3TESTS checks that they are off in the VGA modes, and prints the line of each VESA mode.

lineinfo:
        RC 0
        movzx ecx,al
        add ecx,5                       ; character clocks per line
        RS 1
        mov bl,9
        test al,1
        jz .c9
        mov bl,8
.c9:    movzx ebx,bl
        imul ecx,ebx
        test al,8
        jz .c1
        shl ecx,1
.c1:    mov [li_h],cx
        RC 6
        movzx ebx,al
        RC 7
        test al,1
        jz .v1
        add bx,0x100
.v1:    test al,0x20
        jz .v2
        add bx,0x200
.v2:    add bx,2
        mov [li_v],bx
        movzx eax,word [hz]             ; kHz*10 = Hz*10 * lines / 1000
        movzx ebx,bx
        imul eax,ebx
        xor edx,edx
        mov ebx,1000
        div ebx
        call sp1
        call pdec10
        PS 'kHz H'
        movzx eax,word [li_h]
        call pdec
        PS ' V'
        movzx eax,word [li_v]
        call pdec
        ret

; One VESA mode with the linear frame buffer (mode | 4000h). Fail bits: 8 set failed or 4F03 has no
; linear bit, 20 first/last dword through the LFB (INT 15h AH=87h copies) wrong. Warn 20: INT 15h
; AH=87h not available (LFB not testable). The memory mapping rules (fail 800, warn 20 LFB on a
; planar mode) are on S3TESTS's 'VESA mmmm linear' line since issue #253.

vesa_lfb:
        mov ax,[vm]
        or ax,0x4000
        mov dl,' '                      ; 'VESA mmmm linear'
        mov byte [tcat],C_VBE
        call tbvesa
        call flush
        call tdots
        mov ax,0x4F02
        mov bx,[vm]
        or bx,0x4000
        int 0x10
        cmp ax,0x004F
        jne .f
        mov ax,0x4F03
        int 0x10
        mov ax,bx
        and ax,0x3FFF
        cmp ax,[vm]
        jne .f
        test bx,0x4000
        jnz .ok
.f:     FAILB 8
        jmp .end
.ok:    xor ebx,ebx
        call lfbrw
        jc .w
        jnz .mf
        call lastoff
        call lfbrw
        jc .w
        jz .end
.mf:    FAILB 0x20
        jmp .end
.w:     PS 'INT 15h AH=87 failed (no LFB access) '
        WARNB 0x20
.end:   call tend
        ret

; 4F01 layout plausibility

; 4F01 plausibility: bytes per line >= XRes * bpp, the page fits in memory, direct colour masks.

layout: movzx eax,word [mibuf+0x12]
        movzx ebx,byte [mibuf+0x19]
        imul eax,ebx
        add eax,7
        shr eax,3
        mov bl,[mibuf+0x1B]
        cmp bl,3
        jne .np
        movzx eax,word [mibuf+0x12]
        shr eax,3
.np:    movzx ecx,word [mibuf+0x10]
        cmp ecx,eax
        jb .lf
        movzx eax,word [mibuf+0x10]
        movzx edx,word [mibuf+0x14]
        imul eax,edx
        cmp bl,3
        jne .np2
        shl eax,2
.np2:   movzx edx,byte [mibuf+0x1D]
        inc edx
        imul eax,edx
        movzx edx,word [banks]
        shl edx,16
        cmp eax,edx
        ja .lf
        cmp bl,6
        jne .ok
        movzx eax,byte [mibuf+0x1F]
        movzx edx,byte [mibuf+0x21]
        add eax,edx
        mov dl,[mibuf+0x23]
        add eax,edx
        movzx edx,byte [mibuf+0x19]
        cmp dl,24
        jbe .mk
        mov dl,24
.mk:    cmp eax,edx
        jne .lf
        mov si,pos24                    ; field sizes/positions: R, G, B
        cmp byte [mibuf+0x19],24
        jae .fp
        mov si,pos16
        cmp byte [mibuf+0x21],6
        je .fp
        mov si,pos15
.fp:    mov di,mibuf+0x1F
        mov cx,6
        repe cmpsb
        je .ok
        PS 'masks '
.lf:    FAILB 4
.ok:    ret
pos15   db 5,10,5,5,5,0
pos16   db 5,11,6,5,5,0
pos24   db 8,16,8,8,8,0

; Refresh predicted from the standard registers: the clock of MISC clock select 0 (25.175 MHz) or 1
; (28.322 MHz), SR01 dot clock divide and 8/9 dots, the horizontal total CR00 and the vertical total
; CR06/CR07. Clock select 2 or 3 (a chip's own clock) is unknown: AX = 0, the line is not judged.
; The S3 PLL, SR15 bit 4, the overflow bits CR5D/CR5E and the clocks a pixel of CR67/SR0B are
; S3TESTS's prediction (the VESA modes); S3TESTS checks that they are off in the VGA modes.

predict:                                ; -> AX = Hz*10 (0 = unknown)
        mov ax,0x0000
        call readreg
        shr al,2
        and al,3
        mov bl,al                       ; BL = the clock select
        mov eax,25175
        cmp bl,0
        je .c
        cmp bl,1
        jne .u
        mov eax,28322
.c:     mov [tmpd],eax
        RS 1
        mov [tmpb],al
        test al,8
        jz .c1
        shr dword [tmpd],1
.c1:    RC 0
        movzx ecx,al
        add ecx,5
        mov ebx,9
        test byte [tmpb],1
        jz .c4
        mov ebx,8
.c4:    imul ecx,ebx
        mov [tmpd2],ecx
        RC 6
        movzx ecx,al
        RC 7
        test al,1
        jz .v1
        add ecx,0x100
.v1:    test al,0x20
        jz .v2
        add ecx,0x200
.v2:    add ecx,2
        imul ecx,[tmpd2]
        mov eax,[tmpd]
        mov ebx,10000
        mul ebx
        div ecx
        ret
.u:     xor ax,ax
        ret

setm:   mov ax,0x4F02
        int 0x10
        ret

; vesa_winb: the 'VBE window B, 4F05-4F07 in std modes' test of vesa_more (its bits are in the
; vesa_more block). Ends in 101h, as the tests after it expect. The bank window A shows is read
; through video memory (wbmark, wbseen: banks 0-3 each hold their number at offset 0), not from a
; chip register: the S3 bank register CR6A after the same calls is S3TESTS's line (issue #253).
vesa_winb:
        TB C_VBE,'VBE window B, 4F05-4F07 in std modes'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F01
        mov cx,0x101
        mov di,palbuf2
        int 0x10
        test byte [palbuf2+3],1         ; 03h: WinBAttributes, bit 0 = window B supported
        jz .wb0
        PS 'window B offered '
        jmp .wb5
.wb0:   mov eax,[palbuf2+0x0C]          ; 0Ch: WinFuncPtr
        mov [winfn],eax
        call wbmark
        mov ax,0x4F05                   ; window A at bank 1
        xor bx,bx
        mov dx,1
        int 0x10
        call wbseen
        mov [tmpw],ah                   ; the bank window A shows: 1
        mov ax,0x4F05
        mov bx,0x0001                   ; set window B to bank 2
        mov dx,2
        int 0x10
        cmp ax,0x004F
        jne .wb1
        WARNB 1
.wb1:   call wbseen
        cmp ah,[tmpw]
        je .wb2
        FAILB 2
        call wbbank
.wb2:   mov ax,0x4F05
        mov bx,0x0101                   ; get window B
        int 0x10
        cmp ax,0x004F
        jne .wb3
        WARNB 4
.wb3:   cmp dword [winfn],0
        je .wb5                         ; no window function: '4F05 bank set/get + WinFuncPtr' fails
        mov ax,0x4F05                   ; window A at bank 1 again, so bit 8 is the far call's alone
        xor bx,bx
        mov dx,1
        int 0x10
        call wbseen
        mov [tmpw],ah
        mov bx,0x0001
        mov dx,3
        call far [winfn]
        call wbseen
        cmp ah,[tmpw]
        je .wb5
        FAILB 8
        call wbbank
.wb5:   mov ax,0x0003
        mov dl,0x10
        call vbestd
        mov ax,0x0013
        mov dl,0x40
        call vbestd
        mov bx,0x101
        call setm
        call tend
        ret

; wbmark: in 101h, banks 0-3 (window A, 4F05h) get 5742h:bank at offset 0; window A back at bank 0.
; wbseen: AH = the bank window A shows (its mark), FFh when it shows no mark. Kept: all but AX.
wbmark: push si
        push es
        push word 0xA000
        pop es
        xor si,si
.m:     call setbank
        mov word [es:0],si
        mov word [es:2],0x5742
        inc si
        cmp si,4
        jb .m
        xor si,si
        call setbank
        pop es
        pop si
        ret
wbseen: push es
        push word 0xA000
        pop es
        mov ah,0xFF
        cmp word [es:2],0x5742
        jne .r
        mov ah,[es:0]
.r:     pop es
        ret

; wbbank: the detail of FAIL 2 and FAIL 8 of vesa_winb: ' bank=' the bank window A shows after the
; window B call, then in brackets the one before it. In: AH = after, [tmpw] = before. Kept: AX.
wbbank: push ax
        PS ' bank='
        mov al,ah
        call phex2
        PS '('
        mov al,[tmpw]
        call phex2
        PS ')'
        pop ax
        ret

; vbestd: the standard mode part of 'VBE window B, 4F05-4F07 in std modes'. Sets mode AX (AH=00h),
; then makes each call of stdvbe: one that returns AX = 004Fh sets warn bit DL, a change of the
; standard registers of stdcr (the display start CR0C/CR0D and the offset CR13, read before and
; after) fail bit DL x 2. The S3 registers after the same calls (CR31, CR35, CR51, CR6A) are
; S3TESTS's. In: AX = the mode, DL = the warn bit. Out: [warns], [fails]. Kept: DL.
vbestd: int 0x10
        mov di,crsnap
        call rdstdcr
        mov si,stdvbe
.call:  mov ax,[si]
        or ax,ax
        jz .cmp
        mov bx,[si+2]
        mov cx,[si+4]
        push si
        push dx
        mov dx,1
        int 0x10
        pop dx
        pop si
        add si,6
        cmp ax,0x004F
        jne .call
        xor ah,ah
        mov al,dl
        or [warns],ax
        jmp .call
.cmp:   mov di,crsnap+STDCRN
        call rdstdcr
        mov si,crsnap
        mov di,crsnap+STDCRN
        mov cx,STDCRN
        push es
        push ds
        pop es
        repe cmpsb
        pop es
        je .ok
        xor ah,ah
        mov al,dl
        add ax,ax
        or [fails],ax
.ok:    ret

; rdstdcr: the CRTC registers of stdcr into DI (STDCRN bytes). Kept: DX.
rdstdcr:
        mov si,stdcr
        mov cx,STDCRN
.r:     mov ah,[si]
        mov al,3
        call readreg
        mov [di],al
        inc si
        inc di
        dec cx
        jnz .r
        ret

; More VBE functions, after vesa_func (expected values from the VBE 2.0, VBE/PM 1.0 and VBE/DDC 1.0
; specifications). Fail and warn bits:
;   4F00 capabilities vs 4F08   1 capability bit 0 (DAC switchable to 8 bits) disagrees with what 4F08
;                               BH=8 does, 2 bit 1 set (controller not VGA compatible)
;   4F04 state masks            1 a size query (CX = 1, 2, 4, 8) failed, gave 0 or more than CX = 0Fh,
;                               2 mask 4 (DAC) restore did not bring DAC entry 7 back, 4 mask 2 (BIOS
;                               data) did not bring the cursor position back, 8 mask 1 (hardware) did
;                               not bring the display start (CR0C/CR0D) back, 10h the DAC-only restore
;                               changed the display start, 20h mask 8 (SVGA) save/restore failed,
;                               40h DL = 3 accepted; WARN 1 a size query with a reserved class (CX =
;                               0010h) answered 004Fh (spec C VBE-70 should: 014Fh; issue #390)
;   VBE invalid subfunctions    each must not return 004Fh: 1 4F05 BH=2, 2 4F09 BL=2 and 4 BL=3
;                               (secondary palette, not offered), 8 4F0A BL=1, 10h 4F06 BL=4,
;                               20h 4F07 BL=2, 40h 4F08 BL=2, 80h 4F10 BL=3
;   VBE window B, std modes     VBE 1.2 6.7 and the VBE-50 and VBE-6 rules of spec C: a BIOS with one
;                               window (4F01h WinBAttributes bit 0 clear) refuses window B, and
;                               4F05h-4F07h refuse in a standard mode, with nothing changed. A call
;                               not refused is a WARN (VBE 1.2 does not say a BIOS must refuse it;
;                               PC Player Benchmark sets window B after window A on every bank, 1 December
;                               2026); a change is a FAIL. In 101h: WARN 1 4F05h BX = 0001h (set window
;                               B) not refused, FAIL 2 it moved window A's bank (the bank's mark seen at
;                               A000h:0, wbseen), WARN 4 4F05h BX = 0101h (get window B) not refused,
;                               FAIL 8 the window function with BL = 1 moved it; each of the two prints
;                               bank=after(before). In modes 03h and
;                               13h each of 4F05h BH = 0 and 1, 4F06h BL = 0 and 1, 4F07h BL = 0 and
;                               1: WARN 10h (03h) and 40h (13h) one not refused,
;                               FAIL 20h (03h) and 80h (13h) one changed CR0C, CR0D or CR13 (the S3
;                               registers CR31, CR35, CR51 and CR6A: S3TESTS). With window B offered
;                               the 101h part is not run: the
;                               line says "window B offered"
;   VBE undefined functions     4F0Bh-4F13h and 4F16h-4F1Fh (not 4F14h, the OEM function): 1 one
;                               returned 004Fh, 2 the mode (4F03) changed
;   4F0A table layout           1 the three code offsets not inside the table (8 up to CX), 2 the port
;                               list or the memory list after it not ended by FFFFh inside the table
;   4F10 power management       INFO when not offered. 1 a state the capabilities offer is refused or
;                               4F10 BL=2 reads back another state, 4 back on: the state not 0. The
;                               monitor sees the syncs stop for a moment. Bit 2 and the SR0D part of
;                               bit 4 (the S3 sync control, Trio64V+ datasheet section 12.2) are
;                               S3TESTS's '4F10 DPMS sync control (SR0D)' since issue #253
;   4F15 DDC EDID               INFO when DDC2 is not offered, WARN 2 when 4F15 is not supported at all
;                               (AL not 4Fh; VBE/DDC is optional, this BIOS has it). WARN 1 the EDID read failed (can be the
;                               monitor or cable), FAIL 2 the 128 bytes read have no EDID header or a
;                               wrong checksum

vesa_more:
        mov bx,0x101
        call setm
        ; ---- capabilities vs 4F08
        TB C_VBE,'4F00 capabilities vs 4F08'
        call tdots
        mov di,palbuf2
        mov dword [di],'VBE2'
        mov ax,0x4F00
        int 0x10
        mov eax,[palbuf2+0x0A]
        mov [tmpw],ax
        PS 'caps '
        mov ax,[tmpw]
        call phex4
        mov ax,0x4F08
        mov bx,0x0800
        int 0x10
        mov [tmpw2],bx
        mov [tmpw3],ax
        mov ax,0x4F08                   ; back to 6 bits
        mov bx,0x0600
        int 0x10
        mov al,[tmpw]
        and al,1                        ; 1: switchable
        xor ah,ah                       ; AH = 1 when 4F08 really set 8 bits
        cmp word [tmpw3],0x004F
        jne .c0
        cmp byte [tmpw2+1],8
        sete ah
.c0:    cmp al,ah
        je .c1
        FAILB 1
.c1:    test byte [tmpw],2
        jz .c2
        FAILB 2
.c2:    call tend
        ; ---- 4F04 state masks
        TB C_VBE,'4F04 state masks'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F04
        xor dl,dl
        mov cx,0x0F
        int 0x10
        mov [tmpw3],bx                  ; size of everything
        mov cx,1
.sz:    push cx
        mov ax,0x4F04
        xor dl,dl
        int 0x10
        pop cx
        cmp ax,0x004F
        jne .szf
        or bx,bx
        jz .szf
        cmp bx,[tmpw3]
        jbe .szn
.szf:   FAILB 1
.szn:   shl cx,1
        cmp cx,0x10
        jb .sz
        ; mask 4: DAC entry 7 = 01 02 03, save, change to 1E 1F 20 and the display start, restore
        mov ax,0x1010
        mov bx,7
        mov dh,1
        mov cx,0x0203
        int 0x10
        mov dl,1
        mov cx,4
        call st4f04
        mov ax,0x1010
        mov bx,7
        mov dh,0x1E
        mov cx,0x1F20
        int 0x10
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        mov dx,40
        int 0x10
        call rdstart
        mov [tmpw],ax                   ; start after the change
        mov dl,2
        mov cx,4
        call st4f04
        mov ax,0x1015
        mov bx,7
        int 0x10
        cmp dh,1
        jne .m4f
        cmp cx,0x0203
        je .m4
.m4f:   FAILB 2
.m4:    call rdstart
        cmp ax,[tmpw]
        je .m2
        FAILB 0x10
.m2:    ; mask 2: cursor at row 3, column 5, save, move it, restore
        mov ah,2
        xor bh,bh
        mov dx,0x0305
        int 0x10
        mov dl,1
        mov cx,2
        call st4f04
        mov ah,2
        xor bh,bh
        mov dx,0x0A14
        int 0x10
        mov dl,2
        mov cx,2
        call st4f04
        push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x450]
        pop es
        cmp ax,0x0305
        je .m1
        FAILB 4
.m1:    ; mask 1: display start 0, save, start at line 40, restore
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        xor dx,dx
        int 0x10
        call rdstart
        mov [tmpw],ax
        mov dl,1
        mov cx,1
        call st4f04
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        mov dx,40
        int 0x10
        mov dl,2
        mov cx,1
        call st4f04
        call rdstart
        cmp ax,[tmpw]
        je .m8
        FAILB 8
.m8:    mov dl,1                        ; mask 8: save and restore must work
        mov cx,8
        call st4f04
        jne .m8f
        mov ax,0x4F05
        xor bx,bx
        mov dx,5
        int 0x10
        mov dl,2
        mov cx,8
        call st4f04
        je .md
.m8f:   FAILB 0x20
.md:    mov ax,0x4F04
        mov dl,3
        mov cx,0x0F
        int 0x10
        cmp ax,0x004F
        jne .m9
        FAILB 0x40
.m9:    mov ax,0x4F04                   ; a reserved class (CX bit 4): 014Fh (spec C VBE-70, should)
        xor dl,dl
        mov cx,0x10
        int 0x10
        cmp ax,0x004F
        jne .m10
        WARNB 1
.m10:   mov bx,0x101
        call setm
        call tend
        ; ---- invalid subfunctions
        TB C_VBE,'VBE invalid subfunctions refused'
        call tdots
        mov bx,0x101
        call setm
        mov si,badsub
.bs:    lodsw
        or ax,ax
        jz .bse
        mov bx,[si]
        mov dl,[si+2]
        add si,3
        push si
        push dx
        xor cx,cx
        xor dx,dx
        mov di,palbuf2
        int 0x10
        pop dx
        pop si
        cmp ax,0x004F
        jne .bs
        mov al,dl
        xor ah,ah
        or [fails],ax
        jmp .bs
.bse:   mov ax,0x4F10                   ; 4F10 BL=3 may have changed nothing, but make sure: on
        mov bx,0x0001
        int 0x10
        call tend
        call vesa_winb
        ; ---- undefined functions
        TB C_VBE,'VBE undefined functions 4F0B-4F1F'
        call tdots
        mov bx,0x101
        call setm
        mov cx,0x0B
.uf:    cmp cx,0x10
        je .un
        cmp cx,0x14
        je .un
        cmp cx,0x15
        je .un
        push cx
        mov ax,0x4F00
        or al,cl
        xor bx,bx
        xor dx,dx
        mov di,palbuf2
        push cx
        xor cx,cx
        int 0x10
        pop cx
        cmp ax,0x004F
        jne .uo
        FAILB 1
        mov ax,cx
        call phex2
        call sp1
.uo:    pop cx
.un:    inc cx
        cmp cx,0x20
        jb .uf
        mov ax,0x4F03
        int 0x10
        and bx,0x3FFF
        cmp bx,0x101
        je .ud
        FAILB 2
.ud:    call tend
        ; ---- 4F0A table
        TB C_VBE,'4F0A table layout'
        call tdots
        call vbe1x
        jc .tx1
        push es
        mov ax,0x4F0A
        xor bl,bl
        int 0x10
        cmp ax,0x004F
        jne .tf
        mov bx,cx                       ; BX = table length
        PS 'size '
        mov ax,bx
        call phex4
        call sp1
        mov si,di                       ; ES:SI = table
        mov cx,3
.to:    mov ax,[es:si]
        cmp ax,8
        jb .tfo
        cmp ax,bx
        jb .tok
.tfo:   FAILB 1
.tok:   add si,2
        loop .to
        mov ax,[es:si]                  ; port and memory list
        or ax,ax
        jz .tx
        mov si,di
        add si,ax
        mov dx,di
        add dx,bx                       ; DX = end of the table
.pl:    cmp si,dx
        jae .tf2
        lodsw
        cmp ax,0xFFFF
        jne .pl
.ml:    cmp si,dx
        jae .tf2
        mov ax,[es:si]
        cmp ax,0xFFFF
        je .tx
        add si,6                        ; 4-byte address, 2-byte length
        jmp .ml
.tf:    FAILB 1
        jmp .tx
.tf2:   FAILB 2
.tx:    pop es
.tx1:   call tend
        ; ---- 4F10
        TB C_VBE,'4F10 power management (DPMS)'
        call tdots
        mov ax,0x4F10
        xor bl,bl
        xor di,di
        push es
        int 0x10
        pop es
        cmp ax,0x004F
        je .pm
        PS 'not offered'
        mov byte [infoflag],1
        jmp .pe
.pm:    mov [tmpw],bx
        PS 'version '
        mov al,[tmpw]
        call phex2
        PS ' states '
        mov al,[tmpw+1]
        call phex2
        call sp1
        mov cl,1                        ; states 1 standby, 2 suspend, 4 off
.ps:    test [tmpw+1],cl
        jz .pn
        push cx
        mov ax,0x4F10
        mov bh,cl
        mov bl,1
        int 0x10
        pop cx
        cmp ax,0x004F
        jne .pf1
        push cx
        mov ax,0x4F10
        mov bx,0xFF02                   ; BH = FFh: a get that does nothing must not pass
        int 0x10
        pop cx
        cmp ax,0x004F
        jne .pf1
        cmp bh,cl
        je .pr
.pf1:   FAILB 1
.pr:
.pn:    shl cl,1
        cmp cl,8
        jb .ps
        mov ax,0x4F10                   ; on
        mov bx,0x0001
        int 0x10
        mov ax,0x4F10
        mov bx,0xFF02
        int 0x10
        cmp ax,0x004F
        jne .pf4
        or bh,bh
        jz .pe
.pf4:   FAILB 4
.pe:    mov bx,0x101
        call setm
        call tend
        ; ---- 4F15
        TB C_VBE,'4F15 DDC EDID'
        call tdots
        mov ax,0x4F15
        xor bl,bl
        xor cx,cx
        xor di,di
        push es
        int 0x10
        pop es
        cmp al,0x4F
        je .dq
        PS 'not supported (AL='         ; VBE/DDC is optional, but this BIOS has it
        call phex2
        PS ') '
        WARNB 2
        jmp .de
.dq:    cmp ax,0x004F
        jne .dn
        mov [tmpw],bx
        PS 'caps '
        mov ax,[tmpw]
        call phex4
        call sp1
        test byte [tmpw],2
        jnz .dr
.dn:    PS 'DDC2 not offered'
        mov byte [infoflag],1
        jmp .de
.dr:    mov di,palbuf2
        mov cx,128
        xor al,al
        rep stosb
        mov ax,0x4F15
        mov bl,1
        xor cx,cx
        xor dx,dx
        mov di,palbuf2
        int 0x10
        cmp ax,0x004F
        je .dh
        PS 'read '
        call phex4
        WARNB 1
        jmp .de
.dh:    mov si,palbuf2
        cmp dword [si],0xFFFFFF00
        jne .df
        cmp dword [si+4],0x00FFFFFF
        jne .df
        mov cx,128
        xor ah,ah
.ds:    lodsb
        add ah,al
        loop .ds
        or ah,ah
        jnz .df
        PS 'EDID ok, ID '
        mov ax,[palbuf2+8]
        xchg al,ah
        call phex4
        jmp .de
.df:    FAILB 2
.de:    call tend
        call dtext
        ret

; AH=0Eh text in the packed and direct colour modes (issues #74, #77): DOS prints its console output
; through INT 10h AH=0Eh, and VBE 1.2 makes the BIOS output functions optional in a VESA mode (VBE12
; 6.3, ModeAttributes D2). Our ROM draws in these modes with D2 = 1 (issue #74, Q-2026-11-25-6,
; the ROM's vesa_teletype; the other output calls: doone below): the glyph of INT 43h, its 1 bits
; DAC entry BL (at 8 bits a pixel) or its colour packed by the mode's masks, its 0 bits 0, and
; below the last row the text rows move up one row. One line per packed mode at 8 bits a pixel (memory model 4) and per
; direct colour mode (memory model 6, 15 to 32 bits a pixel) in the 4F00h list that 4F01h marks
; supported, read back through window A (B when A cannot be read):
;   "Hi" at row 0 in colour 0Fh with the caller's bank 1 set (4F05h); a cell in the last column of
;   the row whose lines cross the first window boundary (granularity), in colour 07h; then "X" at
;   row last, column 5, "Q" in the last column and "R", which wraps below the last row: the scroll.
; The expected pixel: at 8 bits the DAC entry; else the DAC entry's 6-bit red, green and blue
; (AX=1015h) widened to 8 bits with their top bits repeated below, the top MaskSize bits of each at
; its FieldPosition (4F01h, VBE12 6.3); the glyph from the INT 43h vector and 0040:0085h, the cell from 0040:004Ah and 0040:0084h.
; Fail bits:
;   1 a pixel of "Hi" not the glyph in colour 0Fh (something was drawn), 2 the cursor not after "Hi"
;   (0002h) or not at the start of the next row after the last column, 4 the cell across the window
;   boundary wrong, 8 after the scroll a cell not one row up ("Z", "X", "Q"), "R" not on the last
;   row, or row 0 column 0 and the last row column 5 not blank, 10h the cursor after the scroll not
;   at the last row, column 1, 20h the caller's bank (4F05h BH=1) changed by AH=0Eh, 40h nothing drawn
;   although D2 = 1 (the BIOS says its output functions work), 80h 4F02h refused the mode
; Warn bits: 1 nothing drawn and D2 = 0: VBE 1.2 allows it, a stock BIOS does so ("nothing drawn")
; SKIP when the 4F00h list has no packed or direct colour mode or the mode has no readable window.
; /V: D:DTX records (vdebug.inc), the geometry and colours of each mode and the first wrong pixel
; of each cell.

dtext:  push cs
        pop es
        mov di,palbuf2
        mov dword [di],'VBE2'
        mov ax,0x4F00
        int 0x10
        mov di,dtlist                   ; the mode list, copied: 4F01h may reuse the block
        cmp ax,0x004F
        jne .ce
        push ds
        lds si,[palbuf2+0x0E]
        mov cx,63
.cp:    lodsw
        cmp ax,0xFFFF
        je .cd
        stosw
        dec cx
        jnz .cp
.cd:    pop ds
.ce:    mov word [di],0xFFFF
        mov word [dtn],0
        mov si,dtlist
.m:     lodsw
        cmp ax,0xFFFF
        je .end
        push si
        mov [vm],ax
        call getinfo
        jc .nx
        mov al,[mibuf]                  ; supported, graphics
        and al,0x11
        cmp al,0x11
        jne .nx
        mov al,[mibuf+0x19]
        cmp byte [mibuf+0x1B],4         ; packed pixel at 8 bits
        jne .dc
        cmp al,8
        je .one
        jmp .nx
.dc:    cmp byte [mibuf+0x1B],6         ; direct colour
        jne .nx
        cmp al,15
        jb .nx
        cmp al,32
        ja .nx
.one:   inc word [dtn]
        call dtone
        call doone
.nx:    pop si
        jmp .m
.end:   cmp word [dtn],0
        jne .r
        SKIPL C_VBE,'AH=0Eh text in VESA modes','no packed or direct colour mode in the 4F00 list'
.r:     mov ax,0x0003
        int 0x10
        ret

; One packed or direct colour mode, [vm] with its 4F01h block in mibuf. [dtok] = 1 once the mode is
; set and the fields below are read (doone runs then).
dtone:  mov byte [dtok],0
        mov byte [dtwin],0              ; the window to read through: A, else B
        mov ax,[mibuf+8]
        mov dl,[mibuf+2]
        and dl,3
        cmp dl,3
        je .w
        mov byte [dtwin],1
        mov ax,[mibuf+0x0A]
        mov dl,[mibuf+3]
        and dl,3
        cmp dl,3
        je .w
        SKIPL C_VBE,'AH=0Eh text in a VESA mode','no readable window (4F01)'
        ret
.w:     mov [dtseg],ax
        TB C_VBE,'AH=0Eh text in mode '
        mov ax,[vm]
        call phex4
        call tdots
        mov bx,[vm]
        call setm
        cmp ax,0x004F
        je .set
        PS 'set '
        call phex4
        FAILB 0x80
        jmp tend
.set:   mov byte [dtok],1
        movzx eax,word [mibuf+4]        ; granularity KB, 0 taken as 64
        or ax,ax
        jnz .g
        mov ax,64
.g:     shl eax,10
        mov [dtgran],eax
        movzx eax,word [mibuf+0x10]
        mov [dtbpl],eax
        movzx ax,byte [mibuf+0x19]
        add ax,7
        shr ax,3
        mov [dtpb],ax
        push es
        xor ax,ax
        mov es,ax
        mov ax,[es:0x44A]
        mov [dtcols],ax
        movzx ax,byte [es:0x484]
        mov [dtlast],ax
        movzx ax,byte [es:0x485]
        mov [dtch],ax
        mov eax,[es:0x43*4]
        mov [dtfont],eax
        pop es
        mov dword [dtwhite],0x0F        ; at 8 bits a pixel the DAC entry is the pixel
        mov dword [dtgrey],0x07
        cmp word [dtpb],1
        je .col
        mov al,0x0F
        call dtcolour
        mov [dtwhite],edx
        mov al,0x07
        call dtcolour
        mov [dtgrey],edx
.col:
        VS 'D:DTX mode='
        mov ax,[vm]
        call vhex4
        VS ' cols='
        mov ax,[dtcols]
        call vhex4
        VS ' last='
        mov ax,[dtlast]
        call vhex4
        VS ' cell='
        mov ax,[dtch]
        call vhex4
        VS ' bpl='
        mov eax,[dtbpl]
        call vhex8
        VS ' gran='
        mov eax,[dtgran]
        call vhex8
        VS ' win='
        mov al,[dtwin]
        call vhex2
        VS ' fg='
        mov eax,[dtwhite]
        call vhex8
        VS ' grey='
        mov eax,[dtgrey]
        call vhex8
        VS ' font='
        mov eax,[dtfont]
        call vhex8
        call vnl
        ; "Hi" at the top left, the caller's bank 1
        call dtbank1
        xor dx,dx
        call dtcur
        mov ax,0x0E48
        call dtput
        mov ax,0x0E69
        call dtput
        call dtbchk
        xor ax,ax
        mov [dtr],ax
        mov [dtc],ax
        mov al,'H'
        mov edx,[dtwhite]
        call dtcell
        jnc .h1
        cmp byte [dtany],0
        jne .hf
        test byte [mibuf],4             ; nothing drawn: D2 says whether the BIOS should have
        jz .nd2
        PS 'nothing drawn, D2 = 1'
        FAILB 0x40
        jmp tend
.nd2:   PS 'nothing drawn (D2 = 0)'     ; the cursor and the bank are not judged then
        mov word [fails],0
        WARNB 1
        jmp tend
.hf:    FAILB 1
.h1:    mov word [dtc],1
        mov al,'i'
        mov edx,[dtwhite]
        call dtcell
        jnc .h2
        FAILB 1
.h2:    call dtpos
        cmp ax,0x0002
        je .h3
        FAILB 2
.h3:    ; the cell in the last column of the row that crosses the first window boundary
        mov eax,[dtgran]
        xor edx,edx
        movzx ebx,word [dtch]
        imul ebx,[dtbpl]
        div ebx
        mov [dtrow],ax
        or ax,ax
        jz .sc
        cmp ax,[dtlast]
        jae .sc
        call dtbank1
        mov dh,al
        mov dl,[dtcols]
        dec dl
        call dtcur
        mov ax,0x0E5A
        mov bl,0x07
        call dtputc
        call dtbchk
        call dtpos
        mov dx,[dtrow]
        inc dx
        shl dx,8
        cmp ax,dx
        je .z1
        FAILB 2
.z1:    mov ax,[dtrow]
        mov [dtr],ax
        mov ax,[dtcols]
        dec ax
        mov [dtc],ax
        mov al,'Z'
        mov edx,[dtgrey]
        call dtcell
        jnc .sc
        FAILB 4
.sc:    ; the scroll: "X" on the last row, "Q" in its last column, "R" wraps below it
        call dtbank1
        mov dh,[dtlast]
        mov dl,5
        call dtcur
        mov ax,0x0E58
        call dtput
        mov dh,[dtlast]
        mov dl,[dtcols]
        dec dl
        call dtcur
        mov ax,0x0E51
        call dtput
        mov ax,0x0E52
        call dtput
        call dtbchk
        call dtpos
        mov dh,[dtlast]
        mov dl,1
        cmp ax,dx
        je .s1
        FAILB 0x10
.s1:    mov ax,[dtrow]                  ; "Z" one row up, when it was drawn
        or ax,ax
        jz .s2
        cmp ax,[dtlast]
        jae .s2
        dec ax
        mov [dtr],ax
        mov ax,[dtcols]
        dec ax
        mov [dtc],ax
        mov al,'Z'
        mov edx,[dtgrey]
        call dtcell8
.s2:    mov ax,[dtlast]
        dec ax
        mov [dtr],ax
        mov word [dtc],5
        mov al,'X'
        mov edx,[dtwhite]
        call dtcell8
        mov ax,[dtcols]
        dec ax
        mov [dtc],ax
        mov al,'Q'
        call dtcell8
        inc word [dtr]
        mov word [dtc],0
        mov al,'R'
        call dtcell8
        mov word [dtc],5
        mov al,' '
        call dtcell8
        mov word [dtr],0
        mov word [dtc],0
        call dtcell8
        jmp tend

; ---------------------------------------------------------------------------
; VBE  BIOS output in mode xxxx (issue #74, Q-2026-11-25-6): with ModeAttributes D2 = 1 the BIOS
; supports every output function in the mode (VBE12 6.3, VBE-31). After dtone, in each packed and
; direct colour mode it tested, a fresh 4F02h, read back through the same window (rdvb, dtcell),
; the calls drawing as in mode 13h (B09-13 background BH, B08-5, B0C-2, B06-7):
;   AH=09h "A" in colour 0Fh on background 01h, CX = 2, at row 2 column 3 (the third cell left as
;   it was); "C" in 0Fh on 0 at row 4 column 6, then AH=08h there; AH=0Ch colour 0Eh at the last
;   pixel (XResolution - 1, YResolution - 1), its bytes in video memory (DX x the bytes of a line +
;   CX x the bytes of a pixel) and AH=0Dh there; rows 6, 7 and 8 "K", "L", "M" across the screen,
;   then AH=06h up 1 (BH = 02h) and AH=07h down 1 (BH = 0Eh) on the window of rows 6-8 and the four
;   columns around the middle, where a scan line of two engine lines splits (our ROM moves lines
;   with the graphics engine, vesa_scroll).
; The expected pixel of a colour: dtpix (as dtext's). The caller's bank (4F05h, 1) is set before
; AH=09h and each scroll and must be there after them.
; Fail bits:
;   1 a cell of AH=09h wrong (the glyph in 0Fh on 01h) or the third cell drawn, 2 AH=08h did not return
;   "C", 4 the pixel of AH=0Ch wrong in video memory or AH=0Dh not 0Eh, 8 after AH=06h a cell of the
;   window not one row up, its new row not colour 02h or a cell beside it changed, 10h after AH=07h a
;   cell not one row down or the new row not colour 0Eh, 20h the caller's bank changed by a call,
;   80h 4F02h refused the mode
; SKIP when the mode reports D2 = 0 (VBE 1.2 allows a BIOS without output functions there); nothing
; when dtone could not set or read the mode (its own line says why).
; /V: the first wrong pixel of each cell (D:DTX, dtcell).
; ---------------------------------------------------------------------------
doone:  cmp byte [dtok],0
        je .r
        test byte [mibuf],4
        jnz .go
        SKIPL C_VBE,'BIOS output in a VESA mode','ModeAttributes D2 = 0'
.r:     ret
.go:    TB C_VBE,'BIOS output in mode '
        mov ax,[vm]
        call phex4
        call tdots
        mov bx,[vm]
        call setm
        cmp ax,0x004F
        je .set
        PS 'set '
        call phex4
        FAILB 0x80
        jmp tend
.set:   mov word [dtcurb],0xFFFF        ; the bank rdvb set is gone
        ; AH=09h: "A" twice in 0Fh on 01h
        call dtbank1
        mov dx,0x0203
        call dtcur
        mov ax,0x0941
        mov bx,0x010F
        mov cx,2
        int 0x10
        call dtbchk
        mov al,0x01
        call dtpix
        mov [dtbgp],edx
        mov word [dtr],2
        mov word [dtc],3
        mov al,'A'
        mov edx,[dtwhite]
        call dtcell
        jc .f1
        inc word [dtc]
        call dtcell
        jc .f1
        mov dword [dtbgp],0
        inc word [dtc]
        mov al,' '
        call dtcell
        jnc .t2
.f1:    FAILB 1
.t2:    mov dword [dtbgp],0
        ; AH=08h on "C" in 0Fh on 0
        mov dx,0x0406
        call dtcur
        mov ax,0x0943
        mov bx,0x000F
        mov cx,1
        int 0x10
        mov ax,0x0800
        xor bh,bh
        int 0x10
        cmp al,'C'
        je .t4
        FAILB 2
.t4:    ; AH=0Ch/0Dh at the last pixel
        mov cx,[mibuf+0x12]
        dec cx
        mov dx,[mibuf+0x14]
        dec dx
        mov ax,0x0C0E
        xor bh,bh
        int 0x10
        mov ax,0x0D00
        int 0x10
        cmp al,0x0E
        jne .f4
        movzx eax,dx                    ; the pixel's bytes: DX x the line + CX x the pixel
        imul eax,[dtbpl]
        movzx ecx,cx
        movzx ebx,word [dtpb]
        imul ecx,ebx
        add eax,ecx
        mov edi,eax
        mov ecx,ebx
        xor edx,edx
.pb:    dec ecx
        lea eax,[edi+ecx]
        call rdvb
        shl edx,8
        mov dl,al
        or ecx,ecx
        jnz .pb
        push edx
        mov al,0x0E
        call dtpix
        pop eax
        cmp eax,edx
        je .t8
.f4:    FAILB 4
.t8:    ; rows 6-8: "K", "L", "M"
        xor si,si
.row:   mov dx,si
        add dx,6
        shl dx,8
        call dtcur
        mov ax,si
        add ax,0x094B
        mov bx,0x000F
        mov cx,[dtcols]
        int 0x10
        inc si
        cmp si,3
        jb .row
        mov ax,[dtcols]
        shr ax,1
        sub ax,2
        mov [dtwl],ax
        call dtbank1
        mov ax,0x0601
        mov bh,0x02
        call dtwin4
        call dtbchk
        mov word [dtr],6                ; up 1: "L" on row 6, "M" on row 7, row 8 colour 02h
        mov ax,[dtwl]
        mov [dtc],ax
        mov al,'L'
        mov edx,[dtwhite]
        call dtcell
        jc .f8
        mov word [dtr],7
        add word [dtc],3
        mov al,'M'
        call dtcell
        jc .f8
        mov word [dtr],6                ; beside the window: "K" as it was
        inc word [dtc]
        mov al,'K'
        call dtcell
        jc .f8
        sub word [dtc],5
        call dtcell
        jc .f8
        mov word [dtr],8
        inc word [dtc]
        mov al,0x02
        call dtpix
        mov [dtbgp],edx
        mov al,' '
        call dtcell
        mov dword [dtbgp],0
        jnc .t10
.f8:    FAILB 8
.t10:   call dtbank1
        mov ax,0x0701
        mov bh,0x0E
        call dtwin4
        call dtbchk
        mov word [dtr],7                ; down 1: "L" on row 7, "M" on row 8, row 6 colour 0Eh
        mov ax,[dtwl]
        mov [dtc],ax
        mov al,'L'
        mov edx,[dtwhite]
        call dtcell
        jc .f10
        mov word [dtr],8
        add word [dtc],3
        mov al,'M'
        call dtcell
        jc .f10
        mov word [dtr],6
        mov al,0x0E
        call dtpix
        mov [dtbgp],edx
        mov al,' '
        call dtcell
        mov dword [dtbgp],0
        jnc .end
.f10:   FAILB 0x10
.end:   jmp tend

dtwin4: mov ch,6                        ; AX, BH: scroll the window of rows 6-8, columns [dtwl] to +3
        mov cl,[dtwl]
        mov dh,8
        mov dl,cl
        add dl,3
        int 0x10
        ret

dtpix:  movzx edx,al                    ; AL = DAC entry -> EDX = its pixel (at 8 bits the entry)
        cmp word [dtpb],1
        je .r
        pushad
        call dtcolour
        mov [dtwant],edx
        popad
        mov edx,[dtwant]
.r:     ret

dtput:  mov bl,0x0F                     ; AL the character in colour 0Fh
dtputc: xor bh,bh                       ; AL the character in colour BL
        int 0x10
        ret

dtcur:  mov ah,2                        ; the cursor of page 0 to DX
        xor bh,bh
        int 0x10
        ret

dtpos:  push es                         ; AX = the cursor of page 0 (0040:0050h)
        xor ax,ax
        mov es,ax
        mov ax,[es:0x450]
        pop es
        ret

dtbank1:                                ; the caller's bank: 1 in the read window
        pusha
        mov ax,0x4F05
        xor bh,bh
        mov bl,[dtwin]
        mov dx,1
        mov [dtcurb],dx
        int 0x10
        popa
        ret

dtbchk: pusha                           ; fail 20h when the window's bank is no longer 1
        mov ax,0x4F05
        mov bh,1
        mov bl,[dtwin]
        int 0x10
        cmp dx,1
        je .o
        FAILB 0x20
.o:     popa
        ret

dtcell8:                                ; dtcell, fail 8 when wrong; keeps AL and EDX
        call dtcell
        jnc .o
        FAILB 8
.o:     ret

; AL = DAC entry -> EDX = its pixel in the mode of mibuf (the header above). Clobbers EAX, EBX, ECX, SI.
dtcolour:
        movzx bx,al
        mov ax,0x1015
        int 0x10
        mov [dtrgb],dh
        mov [dtrgb+1],ch
        mov [dtrgb+2],cl
        xor edx,edx
        xor si,si
.c:     mov al,[dtrgb+si]
        and al,0x3F
        mov ah,al
        shl al,2
        shr ah,4
        or al,ah                        ; the 6 bits as 8
        mov bx,si
        add bx,bx
        mov cl,8
        sub cl,[mibuf+0x1F+bx]          ; RedMaskSize, then green, then blue
        shr al,cl
        movzx eax,al
        mov cl,[mibuf+0x20+bx]          ; RedFieldPosition
        shl eax,cl
        or edx,eax
        inc si
        cmp si,3
        jb .c
        ret

; The cell at row [dtr], column [dtc]: CF when a pixel is not the glyph of AL from the INT 43h font,
; its 1 bits EDX and its 0 bits [dtbgp] (0 but in doone); [dtany] = 1 when any pixel of the cell is not 0. The first wrong
; pixel goes to /V as D:DTX r= c= l= x= got= exp=. Keeps every register.
dtcell: pushad
        push fs
        mov [dtwant],edx
        mov byte [dtany],0
        mov byte [dtbad],0
        movzx ax,al
        mul word [dtch]
        add ax,[dtfont]
        mov si,ax
        mov fs,[dtfont+2]
        mov word [dtl],0
.l:     movzx eax,word [dtr]            ; EDI = the cell's first pixel on line [dtl]
        movzx ecx,word [dtch]
        imul eax,ecx
        movzx ecx,word [dtl]
        add eax,ecx
        imul eax,[dtbpl]
        movzx ecx,word [dtc]
        shl ecx,3
        movzx edx,word [dtpb]
        imul ecx,edx
        add eax,ecx
        mov edi,eax
        mov bx,[dtl]
        mov bl,[fs:si+bx]
        mov [dtg],bl
        mov word [dtx],0
.p:     movzx ecx,word [dtpb]           ; EDX = the pixel, its bytes little-endian
        xor edx,edx
.b:     dec ecx
        lea eax,[edi+ecx]
        call rdvb
        shl edx,8
        mov dl,al
        or ecx,ecx
        jnz .b
        or edx,edx
        jz .z
        mov byte [dtany],1
.z:     mov ebx,[dtbgp]                 ; a 0 bit: the background
        shl byte [dtg],1
        jnc .e
        mov ebx,[dtwant]
.e:     cmp edx,ebx
        je .ok
        cmp byte [dtbad],0
        jne .ok
        mov byte [dtbad],1
        VS 'D:DTX r='
        mov ax,[dtr]
        call vhex4
        VS ' c='
        mov ax,[dtc]
        call vhex4
        VS ' l='
        mov ax,[dtl]
        call vhex4
        VS ' x='
        mov ax,[dtx]
        call vhex4
        VS ' got='
        mov eax,edx
        call vhex8
        VS ' exp='
        mov eax,ebx
        call vhex8
        call vnl
.ok:    movzx eax,word [dtpb]
        add edi,eax
        inc word [dtx]
        cmp word [dtx],8
        jb .p
        inc word [dtl]
        mov ax,[dtl]
        cmp ax,[dtch]
        jb .l
        pop fs
        popad
        cmp byte [dtbad],1              ; CF = [dtbad]
        cmc
        ret

; EAX = offset in video memory -> AL = the byte there, read through the window [dtwin] at [dtseg]
; (the bank set by 4F05h when it changes). Keeps every other register but the top of EAX.
rdvb:   push edx
        push bx
        push si
        xor edx,edx
        div dword [dtgran]
        cmp ax,[dtcurb]
        je .s
        mov [dtcurb],ax
        push dx
        mov dx,ax
        mov ax,0x4F05
        xor bh,bh
        mov bl,[dtwin]
        int 0x10
        pop dx
.s:     push es
        mov es,[dtseg]
        mov si,dx
        mov al,[es:si]
        pop es
        pop si
        pop bx
        pop edx
        ret

; AX = display start address CR0C:CR0D (CRTC at 3D4h)

rdstart:
        push dx
        mov dx,0x3D4
        mov al,0x0C
        out dx,al
        inc dx
        in al,dx
        mov ah,al
        dec dx
        mov al,0x0D
        out dx,al
        inc dx
        in al,dx
        pop dx
        ret

stdvm:  db 0x03, 0x12, 0x13              ; the standard modes of the 4F02 standard VGA modes test
STDVMN  equ $ - stdvm

stdcr:  db 0x0C, 0x0D, 0x13                  ; what a refused call must leave (vbestd)
STDCRN  equ $ - stdcr

badsub: ;   AX      BX      fail bit
        dw 0x4F05, 0x0200
        db 1
        dw 0x4F09, 0x0002
        db 2
        dw 0x4F09, 0x0003
        db 4
        dw 0x4F0A, 0x0001
        db 8
        dw 0x4F06, 0x0004
        db 0x10
        dw 0x4F07, 0x0002
        db 0x20
        dw 0x4F08, 0x0002
        db 0x40
        dw 0x4F10, 0x0003
        db 0x80
        dw 0

; VBE functions in 640x480x8 (101h). Fail bits per test:
;   invalid mode 17Fh   1 4F01 accepted, 2 4F02 accepted, 4 current mode changed
;   clear / D15         1 memory cleared despite D15, 2 not cleared without it
;   standard VGA modes  from 101h, 4F02h with BX = 0003h, 0012h and 0013h (VBE 1.2 section 4: "regular
;                       VGA modes may be initialized through VESA BIOS function 02h ... placing the
;                       mode number in BL and clearing the upper byte (BH)"; issue #223): 1 not AX =
;                       004Fh, 2 0040:0049h not the mode, 4 the 62 standard registers not those of
;                       AH=00h with the same mode from 101h, 8 4F03h not BX = the mode (VBE 1.2 6.5)
;   4F05 + WinFuncPtr   1 get bank, 2 no WinFuncPtr, 4 far call does not switch, 8 get after far call
;                       (the gets start with DX = FFFFh and must return AX = 004Fh, so a no-op fails;
;                       the same for the 4F07 and 4F10 gets: CX/DX, BH = FFh first)
;   4F06                1 set 1024 pixels, 2 set 2048 bytes,
;                       4 BL=3 maximum not min(8184, memory / 480) rounded down to 8 (p8 fix),
;                       8 set 320 pixels (below the width) not AX = 004Fh, BX = CX = 640, DX >= 480
;                       (VBE12 6.8, spec C VBE-61); WARN 1 set 8184 pixels answered 004Fh with DX
;                       below 480, the screen's lines past the memory (spec C VBE-62 should: 014Fh;
;                       issue #390)
;   4F07                1 start not accepted or not read back (lines 100 and memory / 640 - 480, the
;                       last full frame: above 256 KB from 1 MB up, issue #102; line 3000, past
;                       1 MB but inside the 20-bit start address, accepted with any memory, spec C
;                       VBE-65, issue #278), 4 wait-for-retrace set
;   4F09                1 set, 2 get differs, 4 DAC hardware differs, 8 set during retrace
;   4F04 round trip     1 save/restore failed, 2 standard registers differ (statelist), 4 DAC entry,
;                       8 mode not 101h
; Then the banked/LFB cross check. Since issue #253 the S3 parts are S3TESTS's: the 4F06 pitch in
; CR13/CR51/CR43, the 4F07 start in CR0C/CR0D/CR69, the S3 registers after the 4F04 round trip and
; the 2 MB VRAM test (with its /Q).

vesa_func:
        mov word [vm],0x101
        call getinfo
        ; invalid mode
        TB C_VBE,'4F01/4F02 reject invalid mode 17Fh'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F01
        mov cx,0x17F
        mov di,dsbuf
        int 0x10
        cmp ax,0x004F
        jne .a
        FAILB 1
.a:     mov ax,0x4F02
        mov bx,0x17F
        int 0x10
        cmp ax,0x004F
        jne .b
        FAILB 2
.b:     mov ax,0x4F03
        int 0x10
        and bx,0x3FFF
        cmp bx,0x101
        je .c
        FAILB 4
.c:     call tend
        ; clear / don't clear
        TB C_VBE,'4F02 clear / D15 keep memory'
        call tdots
        mov bx,0x101
        call setm
        call marks
        mov bx,0x8101
        call setm
        mov ax,0x4F03
        int 0x10
        mov [tmpw],bx
        PS '4F03='
        mov ax,[tmpw]
        call phex4
        call sp1
        call markchk
        cmp eax,0x55AA33CC
        jne .d1
        cmp edx,0x0FF0C33C
        je .d2
.d1:    FAILB 1
.d2:    mov bx,0x101
        call setm
        call markchk
        or eax,edx
        jz .d3
        FAILB 2
.d3:    call tend
;   4F02h with a standard VGA mode number: the same mode as AH=00h
        TB C_VBE,'4F02 standard VGA modes 03h/12h/13h'
        call tdots
        mov si,stdvm
.s0:    mov [tmpw3],si                  ; the mode in stdvm
        mov bx,0x101
        call setm
        mov si,[tmpw3]
        movzx ax,byte [si]
        int 0x10                        ; AH=00h: the reference
        mov si,vgalist
        mov cx,62
        mov di,snapB
        call snap
        mov bx,0x101
        call setm
        mov si,[tmpw3]
        movzx bx,byte [si]
        call setm                       ; 4F02h BX = 00xxh
        cmp ax,0x004F
        je .s1
        FAILB 1
.s1:    mov si,[tmpw3]
        mov al,[si]
        push es
        xor bx,bx
        mov es,bx
        cmp al,[es:0x449]
        pop es
        je .s2
        FAILB 2
.s2:    mov si,vgalist
        mov cx,62
        mov di,snapA
        call snap
        mov si,vgalist
        mov cx,62
        mov bx,snapA
        mov di,snapB
        mov dx,4
        call cmpsnap
        mov ax,0x4F03
        int 0x10
        mov si,[tmpw3]
        movzx ax,byte [si]
        cmp bx,ax
        je .s3
        FAILB 8
.s3:    mov si,[tmpw3]
        inc si
        cmp si,stdvm + STDVMN
        jb .s0
        call tend
        ; banking
        TB C_VBE,'4F05 bank set/get + WinFuncPtr'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F05
        xor bx,bx
        mov dx,7
        int 0x10
        mov ax,0x4F05
        mov bx,0x0100
        mov dx,0xFFFF                   ; a get that does nothing must not pass
        int 0x10
        cmp ax,0x004F
        jne .e0
        cmp dx,7
        je .e
.e0:    FAILB 1
.e:     mov eax,[mibuf+0x0C]
        or eax,eax
        jnz .e1
        FAILB 2
        jmp .e3
.e1:    mov [winfn],eax
        xor bx,bx
        mov dx,9
        call far [winfn]
        push es
        mov ax,0xA000
        mov es,ax
        mov dword [es:0x10],0x13579BDF
        pop es
        mov si,8
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov dword [es:0x10],0x2468ACE0
        pop es
        xor bx,bx
        mov dx,9
        call far [winfn]
        push es
        mov ax,0xA000
        mov es,ax
        mov eax,[es:0x10]
        pop es
        cmp eax,0x13579BDF
        je .e2
        FAILB 4
.e2:    mov ax,0x4F05
        mov bx,0x0100
        mov dx,0xFFFF
        int 0x10
        cmp ax,0x004F
        jne .e2f
        cmp dx,9
        je .e3
.e2f:
        FAILB 8
.e3:    call tend
        ; logical scan line
        TB C_VBE,'4F06 logical width 1024/2048/max'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F06
        xor bl,bl
        mov cx,1024
        int 0x10
        cmp ax,0x004F
        jne .f1
        cmp bx,1024
        jne .f1
        cmp cx,1024
        jne .f1
        cmp dx,480
        jb .f1
        mov [tmpw],dx
        PS 'lines '
        movzx eax,word [tmpw]
        call pdec
        call sp1
        jmp .f2
.f1:    FAILB 1
.f2:    mov ax,0x4F06                   ; below the screen width: the screen's own line (VBE12
        xor bl,bl                       ;   6.8, spec C VBE-61)
        mov cx,320
        int 0x10
        cmp ax,0x004F
        jne .f2w
        cmp bx,640
        jne .f2w
        cmp cx,640
        jne .f2w
        cmp dx,480
        jae .f2m
.f2w:   FAILB 8
.f2m:   mov ax,0x4F06                   ; 8184 bytes: refused, or 480 lines of it fit the memory
        xor bl,bl                       ;   (spec C VBE-62, should)
        mov cx,8184
        int 0x10
        cmp ax,0x004F
        jne .f2v
        cmp dx,480
        jae .f2v
        WARNB 1
.f2v:   call vbeq                       ; BL=2 and BL=3 are VBE 2.0
        jnc .f2a
        PS 'BL=2/3 not in VBE 1.x '
        jmp .f6
.f2a:   mov ax,0x4F06
        mov bl,2
        mov cx,2048
        int 0x10
        cmp ax,0x004F
        jne .f3
        cmp bx,2048
        jne .f3
        cmp cx,2048
        je .f4
.f3:    FAILB 2
.f4:    mov ax,0x4F06
        mov bl,3
        int 0x10
        mov [tmpw],bx
        mov [tmpw2],cx
        cmp ax,0x004F
        jne .f5
        PS 'max '
        movzx eax,word [tmpw]
        call pdec
        mov al,'/'
        call putc
        movzx eax,word [tmpw2]
        call pdec
        movzx eax,word [banks]          ; expected: min(8184, memory / 480 lines) rounded to 8, pixels = bytes at 8 bpp
        shl eax,16
        xor edx,edx
        mov ecx,480
        div ecx
        cmp eax,8184
        jbe .f4a
        mov eax,8184
.f4a:   and al,0xF8
        cmp ax,[tmpw]
        jne .f5
        cmp ax,[tmpw2]
        je .f6
.f5:    FAILB 4                         ; VBE 2.0 'get maximum scan line length' wrong
.f6:    mov ax,0x4F06
        xor bl,bl
        mov cx,640
        int 0x10
        call tend
        ; display start
        TB C_VBE,'4F07 start set/get above 256K'
        call tdots
        mov bx,0x101
        call setm
        mov cx,8
        mov dx,100
        call startchk
        movzx eax,word [banks]          ; the top line of the last full frame (issue #102)
        shl eax,16
        xor edx,edx
        mov ecx,640
        div ecx
        sub eax,480
        cmp eax,410                     ; line 410: the first above 256 KB
        jge .f7
        PS 'no line above 256K in memory '
        jmp .f8
.f7:    xor cx,cx
        mov dx,ax
        call startchk
.f8:    xor cx,cx                       ; line 3000, offset 1,920,000: past 1 MB of memory but
        mov dx,3000                     ; inside the 20-bit start address, so set with any memory
        call startchk                   ; (spec C VBE-65, issue #278)
        call vbeq                       ; BL=80h (set during retrace) is VBE 2.0
        jc .g1
        mov ax,0x4F07
        mov bx,0x0080
        xor cx,cx
        xor dx,dx
        int 0x10
        cmp ax,0x004F
        je .g1
        FAILB 4
.g1:    call tend
        ; palette
        TB C_VBE,'4F09 256 entries, DAC readback'
        call tdots
        call vbe1x
        jc .p7
        mov bx,0x101
        call setm
        mov di,palbuf
        xor cx,cx
.p:     mov al,cl
        and al,0x3F
        stosb
        mov al,cl
        shr al,2
        stosb
        mov al,cl
        xor al,0x2A
        and al,0x3F
        stosb
        xor al,al
        stosb
        inc cx
        cmp cx,256
        jb .p
        mov ax,0x4F09
        xor bl,bl
        mov cx,256
        xor dx,dx
        mov di,palbuf
        int 0x10
        cmp ax,0x004F
        je .p1
        FAILB 1
.p1:    mov di,palbuf2
        mov cx,512
        xor ax,ax
        rep stosw
        mov ax,0x4F09
        mov bl,1
        mov cx,256
        xor dx,dx
        mov di,palbuf2
        int 0x10
        mov si,palbuf
        mov di,palbuf2
        mov cx,256
.p2:    mov eax,[si]
        xor eax,[di]
        and eax,0x00FFFFFF
        jz .p3
        FAILB 2
.p3:    add si,4
        add di,4
        loop .p2
        mov di,dacbuf                   ; hardware: R,G,B order
        xor al,al
        mov cx,256
        call dacread
        mov si,palbuf
        mov di,dacbuf
        mov cx,256
.p4:    mov al,[si+2]
        cmp al,[di]
        jne .p5
        mov al,[si+1]
        cmp al,[di+1]
        jne .p5
        mov al,[si]
        cmp al,[di+2]
        je .p6
.p5:    FAILB 4
.p6:    add si,4
        add di,3
        loop .p4
        mov ax,0x4F09
        mov bl,0x80
        mov cx,1
        mov dx,3
        mov di,palbuf
        int 0x10
        cmp ax,0x004F
        je .p7
        FAILB 8
.p7:    call tend
        ; save / restore
        TB C_VBE,'4F04 save/restore round trip'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        mov dx,40
        int 0x10
        mov ax,0x1010
        mov bx,7
        mov dh,1
        mov cx,0x0203
        int 0x10
        mov si,statelist
        mov cx,STATEN
        mov di,snapA
        call snap
        RC 0x0C
        mov [tmpw],ax
        RC 0x0D
        mov [tmpw+1],al
        push es
        mov es,[scrseg]
        xor bx,bx
        mov ax,0x4F04
        mov dl,1
        mov cx,0x0F
        int 0x10
        pop es
        cmp ax,0x004F
        je .r1
        FAILB 1
.r1:    mov ax,3
        int 0x10
        push es
        mov es,[scrseg]
        xor bx,bx
        mov ax,0x4F04
        mov dl,2
        mov cx,0x0F
        int 0x10
        pop es
        cmp ax,0x004F
        je .r2
        FAILB 1
.r2:    mov si,statelist
        mov cx,STATEN
        mov di,snapB
        call snap
        mov si,statelist
        mov cx,STATEN
        mov bx,snapB
        mov di,snapA
        mov dx,2
        call cmpsnap
        mov ax,0x1015
        mov bx,7
        int 0x10
        cmp dh,1
        jne .r3
        cmp cx,0x0203
        je .r4
.r3:    FAILB 4
.r4:    mov ax,0x4F03
        int 0x10
        and bx,0x3FFF
        cmp bx,0x101
        je .r5
        FAILB 8
.r5:    call tend
        call lfb_cross
        mov ax,3
        int 0x10
        ret

; 4F07 to (x, y) in 101h: accepted (004Fh), and 4F07 BL=1 must return x and y (fail 1). Where the
; CRTC holds the start (CR0C/CR0D/CR69, (y*640+x)/4) is S3TESTS's check since issue #253.

startchk:                               ; CX=x DX=y in 101h, pitch 640
        mov [tmpw],cx
        mov [tmpw2],dx
        mov ax,0x4F07
        xor bx,bx
        int 0x10
        cmp ax,0x004F
        jne .f
        mov ax,0x4F07
        mov bx,1
        mov cx,0xFFFF                   ; a get that does nothing must not pass
        mov dx,cx
        int 0x10
        cmp ax,0x004F
        jne .f
        cmp cx,[tmpw]
        jne .f
        cmp dx,[tmpw2]
        jne .f
        ret
.f:     FAILB 1
        PS 'y='
        movzx eax,word [tmpw2]
        call pdec
        call sp1
        ret

marks:  xor si,si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov dword [es:0],0x55AA33CC
        pop es
        mov si,[banks]
        dec si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov dword [es:0xFFFC],0x0FF0C33C
        pop es
        ret

markchk:                                ; -> EAX, EDX
        xor si,si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov eax,[es:0]
        pop es
        push eax
        mov si,[banks]
        dec si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov edx,[es:0xFFFC]
        pop es
        pop eax
        ret

; banked write at bank 5 visible through the LFB, LFB write at the end visible through banks. A SKIP
; line when 4F01 offers 101h no linear frame buffer (ModeAttributes bit 7; VBE 1.x BIOSes)

; The banked window and the LFB must be the same memory: write at bank 5 and read through the LFB,
; write the last 256 bytes through the LFB and read through the last bank. Fail bits 1 and 2;
; WARN 01 when INT 15h AH=87h is not available.

lfb_cross:
        mov ax,0x4F01                   ; an LFB for 101h at all?
        mov cx,0x101
        mov di,mibuf
        int 0x10
        cmp ax,0x004F
        jne .nolfb
        test byte [mibuf],0x80
        jnz .go
.nolfb: SKIPL C_VBE,'Banked window and LFB same memory','no linear frame buffer in 101h (4F01)'
        ret
.go:    TB C_VBE,'Banked window and LFB same memory'
        call tdots
        mov bx,0x101
        call setm
        mov si,5
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov di,0x100
        mov cx,64
        mov eax,0x10203040
.w:     stosd
        add eax,0x01010101
        loop .w
        pop es
        mov bx,0xC101
        call setm
        mov eax,[mibuf+0x28]
        add eax,0x50100
        mov [lfbsrc],eax
        call bufphys
        mov edx,eax                     ; dst = cmpbuf
        mov eax,[lfbsrc]
        mov cx,128
        call xfer
        jc .x
        mov si,cmpbuf
        mov cx,64
        mov eax,0x10203040
.c:     cmp [si],eax
        jne .f1
        add eax,0x01010101
        add si,4
        loop .c
        jmp .lw
.f1:    FAILB 1
.lw:    mov di,cmpbuf                   ; LFB write at the last 256 bytes
        mov cx,64
        mov eax,0xA0B0C0D0
.w2:    stosd
        add eax,0x00010203
        loop .w2
        movzx edx,word [banks]
        shl edx,16
        sub edx,256
        add edx,[mibuf+0x28]
        call bufphys
        mov cx,128
        call xfer
        jc .x
        mov bx,0x8101
        call setm
        mov si,[banks]
        dec si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov di,0xFF00
        mov cx,64
        mov eax,0xA0B0C0D0
.c2:    cmp [es:di],eax
        jne .f2
        add eax,0x00010203
        add di,4
        loop .c2
        pop es
        jmp .e
.f2:    pop es
        FAILB 2
        jmp .e
.x:     PS 'INT 15h AH=87 failed '
        WARNB 1
.e:     call tend
        ret

; ======================================================================
; Bench observations for the card questions: the 4F07 wrap and the planar pages (plain BIOS
; behaviour, quick).

bench_more:
        PS 13,10,'--- Bench observations ---',13,10
        call start_wrap
        call planar_pages
        mov ax,3
        int 0x10
        ret

; The display start near the end of memory: 4F07 sets the start at three
; offsets at the top of the frame buffer (the last full 640x480 frame, the last bank, the last
; dword) and the get must return it again. Fail bit 1: the get differs. (Bit 2, the CRTC
; CR0C/CR0D/CR69 not holding it, is S3TESTS's line since issue #253.)

start_wrap:
        TB C_VBE,'4F07 display start near the end of memory'
        call tdots
        mov bx,0x101
        call setm
        movzx eax,word [banks]
        shl eax,16                       ; the end of memory in bytes
        mov edx,eax
        sub edx,640*480
        mov [wrapofs],edx
        mov edx,eax
        sub edx,0x10000
        mov [wrapofs+4],edx
        sub eax,4
        mov [wrapofs+8],eax
        mov byte [wrapi],0
.l:     mov bl,[wrapi]
        xor bh,bh
        shl bx,2
        mov eax,[wrapofs+bx]
        mov [wrapcur],eax
        xor edx,edx
        mov ecx,640
        div ecx                          ; EAX = y, EDX = x
        mov cx,dx                        ; x
        mov dx,ax                        ; y
        mov ax,0x4F07
        xor bx,bx
        int 0x10
        cmp ax,0x004F
        jne .f1
        mov ax,0x4F07
        mov bx,1
        mov cx,0xFFFF
        mov dx,cx
        int 0x10
        cmp ax,0x004F
        jne .f1
        movzx eax,cx                     ; the start read back: y*640+x
        movzx edx,dx
        imul edx,edx,640
        add eax,edx
        cmp eax,[wrapcur]
        jne .f1
        inc byte [wrapi]
        cmp byte [wrapi],3
        jb .l
        call tend
        ret
.f1:    FAILB 1
        PS 'start '
        mov eax,[wrapcur]
        call phex8
        PS ' not read back'
        call sp1
        jmp .nx
.nx:    inc byte [wrapi]
        cmp byte [wrapi],3
        jb .l
        call tend
        ret

; The planar window pages past 256 KB per plane: in 102h 4F05 selects the page
; in all four planes at once. Every bank gets a distinct dword at offset 0, then each is read back:
; a bank not showing its own dword is an alias (fail 1). With no page past 256 KB/plane (1 MB or
; less) a SKIP line. /V: every bank's dword (D:PPG; an alias shows the dword of the bank it reached)
; and, after a fail, a register dump while 102h is still set. That the S3 bank register CR6A holds
; bank*4 (the old WARN 01 here) is S3TESTS's line since issue #253.

planar_pages:
        mov ax,[banks]
        shr ax,2                        ; the planar banks: one 64 KB window page per plane
        mov [ppbanks],ax
        cmp ax,5                        ; a page past 256 KB/plane needs more than 1 MB
        jae .go
        SKIPL C_VBE,'Planar 102h pages past 256 KB/plane','no page past 256 KB/plane (4F00)'
        ret
.go:    TB C_VBE,'Planar 102h pages past 256 KB/plane'
        call tdots
        mov bx,0x102
        call setm
        mov dword [pperr],0
        xor si,si
.w:     call setbank
        push es
        mov ax,0xA000
        mov es,ax
        movzx ebx,si
        mov eax,0x5A5A0000
        or eax,ebx
        mov [es:0],eax
        pop es
        inc si
        cmp si,[ppbanks]
        jb .w
        xor si,si
.r:     call setbank
        push es
        mov ax,0xA000
        mov es,ax
        movzx ebx,si
        or ebx,0x5A5A0000               ; the dword written to this bank
        mov edx,[es:0]
        pop es
        cmp edx,ebx
        je .cr
        inc dword [pperr]
.cr:    VS 'D:PPG bank='
        mov ax,si
        call vhex2
        VS ' exp='
        mov eax,ebx
        call vhex8
        VS ' got='
        mov eax,edx
        call vhex8
        call vnl
        inc si
        cmp si,[ppbanks]
        jb .r
        mov eax,[pperr]
        or eax,eax
        jz .pe
        FAILB 1
        mov eax,[pperr]
        call pdec
        PS ' aliased banks'
        call sp1
.pe:    mov eax,[pperr]
        or eax,eax
        jz .pr
        call vregs                      ; /V: the registers while 102h is still set
.pr:    xor si,si                       ; bank 0 and text mode, as vesa_func leaves it
        call setbank
        mov ax,3
        int 0x10
        call tend
        ret

bufphys:                                ; EAX = physical address of cmpbuf
        movzx eax,word [cs:segds]
        mov ax,ds
        movzx eax,ax
        shl eax,4
        add eax,cmpbuf
        ret

; INT 15h AH=87h block move (the only way to reach the LFB from real mode without a DOS extender).

xfer:   ; EAX src phys, EDX dst phys, CX words -> CF
        push si
        push es
        push ds
        pop es
        mov di,gdt
        push cx
        push eax
        mov cx,24
        xor ax,ax
        push di
        rep stosw
        pop di
        pop eax
        pop cx
        mov word [gdt+0x10],0xFFFF
        mov [gdt+0x12],ax
        ror eax,16
        mov [gdt+0x14],al
        mov byte [gdt+0x15],0x93
        mov [gdt+0x17],ah
        mov word [gdt+0x18],0xFFFF
        mov [gdt+0x1A],dx
        ror edx,16
        mov [gdt+0x1C],dl
        mov byte [gdt+0x1D],0x93
        mov [gdt+0x1F],dh
        push ds
        pop es
        mov si,gdt
        mov ah,0x87
        int 0x15
        pop es
        pop si
        ret

lfbrw:  ; EBX = offset in LFB: write 4 bytes then read back -> CF xfer error, ZF ok
        mov eax,0xC33C5AA5
        xor eax,ebx
        mov [cmpbuf],eax
        mov [lfbpat],eax
        mov edx,[mibuf+0x28]
        add edx,ebx
        mov [lfbsrc],edx
        call bufphys
        mov cx,2
        call xfer
        jc .r
        mov dword [cmpbuf],0
        mov edx,0
        call bufphys
        mov edx,eax
        mov eax,[lfbsrc]
        mov cx,2
        call xfer
        jc .r
        mov eax,[cmpbuf]
        cmp eax,[lfbpat]
        clc
.r:     ret

%include "toolbox.inc"

%include "vdebug.inc"
%include "vtshared.inc"
%include "vgaref.inc"

; ---- data ----
s_cks   db 'ROM  ROM checksum (C000:0000-7FFF) = $'
s_vclr  db 'VGA  VGA mode set clear 13h 12h 03h ..... $'
s_font  db 'EGA  Font load 8x16 and 8x8 in plane 2 .. $'
s_scr   db 'VGA  Mode 13h scroll AH=06h/07h/0Eh .... $'
s_txs   db 'CGA  Text scroll AH=06h/07h cells ....... $'
s_ah09  db 'CGA  AH=09h text char/attribute count ... $'
s_pls   db 'EGA  Planar scroll 12h/0Dh AH=06h/07h ... $'
s_t03   db 'CGA  Time: mode set 03h (ms) ............ $'
s_t101  db 'VBE  Time: 4F02 101h with clear (ms) .... $'
s_t05   db 'VBE  Time: 4F05 set window (us) ......... $'
s_tscr  db 'VGA  Time: mode 13h scroll AH=06h (ms) .. $'
s_ttcl  db 'CGA  Time: text clear AH=06h AL=0 (ms) .. $'
s_tpcl  db 'VGA  Time: mode 12h clear AH=06h AL=0 (ms) $'
s_tinfo db '  INFO',13,10,'$'

tmin    dd 0
tst     dd 0

s_badarg db 'VALIDATE ',VERSION,': bad argument. VALIDATE /H for help.',13,10,'$'
s_start db 'VALIDATE ',VERSION,': the test takes about 1 minute. The screen will change modes',13,10
        db 'constantly. Wait for the DOS prompt to come back.',13,10
        db 'Monitor: line frequencies up to 75 kHz (1600x1200 at 60 Hz). An LCD shows out of',13,10
        db 'range and takes no harm; an old fixed-frequency or low-end CRT can be damaged by a',13,10
        db 'line frequency above its range: do not use one.',13,10
        db 'Press any key to continue, Esc to cancel.',13,10
s_start_len equ $-s_start
s_help  db 'VALIDATE ',VERSION,' - VGA / SVGA / VESA conformance test for video BIOSes',13,10
        db '  VALIDATE [/V] [/S] [/G tag[,tag...]] > VALIDATE.LOG',13,10
        db '  /S                  silent: no start notice and monitor warning, no key press',13,10
        db '  /V                  debug log in VALIDATE.DBG (BIOS calls, registers, timing)',13,10
        db '  /G tag[,tag...]     run only these test groups (default all): post core vgamodes',13,10
        db '                      biosfn vesamodes vesafn bench pass2',13,10
        db '  /H, /?              this help',13,10
        db 'About 1 minute; a key starts it, Esc cancels. Exit code 0 = no FAIL, 1 = a FAIL,',13,10
        db '2 = a resident program hooks INT 10h (no test run).',13,10
        db 'The chip checks are in the chip tool (S3TESTS for the S3 Trio64 family).',13,10
        db 'Monitor: line frequencies up to 75 kHz (1600x1200 at 60 Hz). An LCD shows out of',13,10
        db 'range and takes no harm; an old fixed-frequency or low-end CRT can be damaged by a',13,10
        db 'line frequency above its range: do not use one.',13,10,'$'

align 4
wrapi   db 0                            ; the 4F07 wrap offset under test
align 4
wrapofs times 3 dd 0                    ; the 4F07 wrap start offsets
wrapcur dd 0                            ; the start under test
ppbanks dw 0                            ; the planar bank count (window pages per plane)
pperr   dd 0                            ; planar pages: aliased banks
novesa  db 0                            ; 1: setup's 4F00 failed, no VESA BIOS
novax   dw 0                            ; what setup's 4F00 returned in AX
mi      dw 0
im      db 0
mlen    dw 0
tmpb    db 0
cgapal  db 0                            ; 1 = expect the CGA palette in dac_ega
dacbad  db 0                            ; dacconf: first read's bad entry
dacbad2 db 0                            ; dacconf: third read's bad entry
dacv1   db 0,0,0                        ; dacconf: first read's R, G, B of that entry
tmpb2   db 0
tmpw    dw 0
tmpw2   dw 0
tmpw3   dw 0
u10ax   dw 0                            ; misc_bios AH=14h-19h: AX sent, DS and ES returned
u10ds   dw 0
u10es   dw 0
istext  db 0
lfbav   db 0
lfbmode db 0
sbsize  dw 0
align 4
tmpd    dd 0
tmpd2   dd 0
psize   dd 0
offl    times 40 dd 0
offend  dw 0
cur     dw 0
plbad   db 0                            ; planchk: a wrong byte seen
plcl    db 0                            ; planchk: the first wrong byte's plane
plcur   dw 0                            ; planchk: and its offl entry
li_h    dw 0
li_v    dw 0
pal     dd 0
pal2    dd 0
winfn   dd 0
lfbsrc  dd 0
lfbpat  dd 0
f8      dd 0
f16     dd 0
align 4
gdt     times 48 db 0
snapA   times 128 db 0
basesnap times 128 db 0
snapB   times 128 db 0
dsbuf   times 64 db 0
palrd   times 20 db 0
dacpat  times 48 db 0
dacbuf  times 768 db 0
dacexp  times 744 db 0           ; expected DAC entries 0-247 (dac_ega, AX=101B)
cmpbuf  times 256 db 0
palbuf  times 1024 db 0
palbuf2 times 1024 db 0
crsnap  times 2*STDCRN db 0               ; vbestd: stdcr before, then after
vbeinfo times 768 db 0
mlist   times 256 db 0
dtlist  times 64 dw 0                   ; dtext: the 4F00h mode list
dtgran  dd 0                            ; dtext, dtone, dtcell: the window granularity in bytes,
dtbpl   dd 0                            ; the bytes of a scan line, the font (INT 43h),
dtfont  dd 0                            ; the pixels of 0Fh and 07h, the expected 1 bits
dtwhite dd 0
dtgrey  dd 0
dtwant  dd 0
dtseg   dw 0                            ; the read window's segment and its bank now
dtcurb  dw 0
dtpb    dw 0                            ; bytes a pixel
dtcols  dw 0                            ; 0040:004Ah, 0084h, 0085h
dtlast  dw 0
dtch    dw 0
dtrow   dw 0                            ; the row across the first window boundary
dtr     dw 0                            ; the cell checked, its line and pixel
dtc     dw 0
dtl     dw 0
dtx     dw 0
dtn     dw 0                            ; the modes tested
dtwin   db 0
dtbgp   dd 0                            ; dtcell: the pixel of a 0 bit
dtwl    dw 0                            ; doone: the scroll window's left column
dtok    db 0                            ; dtone set the mode and read its fields
dtany   db 0
dtbad   db 0
dtg     db 0
dtrgb   times 3 db 0
s_vname db 'VALIDATE.DBG',0

obuf:   ; the output buffer: last, so it can grow to the top of the segment

