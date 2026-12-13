; post/signon.inc - the sign-on POST prints (POST-39, decision M1-SIGNON), and the teletype output
; routines it uses.
; Layer: mixed
;
; The sign-on is three lines, every chip value read while the S3 registers are unlocked:
;   S3 86C765 Video BIOS. Version 0.9.19
;   Trio64V+ rev 54, 2MB 1-cycle EDO at 50.1MHz
;   Build reinVGA-0.9.19-a76af67e
; (an 86C764-P: "S3 86C764-P ...", "Trio64 rev 02, 1MB EDO at 50.1MHz").
; Line 1 names the chip maker and the chip part so hardware information tools identify the card
; (ROM-10 allows the chip names) and gives the version a.b.c; line 2 the chip family, its revision
; (CR2F), the memory and its clock (POST-39); line 3 the build: the ROM's name, the version and the
; short SHA of the last commit that changed src/rom, "+" when src/rom had changes not committed
; (build.py; ROM-8), the identification the tools read (s_build). The version and the build are
; padded with trailing spaces to a fixed width, so the sign-on's length never changes (build.py
; ABC_FIELD, VERSION_FIELD). The wording is a project choice (owner, 13 December 2026; ROM-8
; prescribes none).
; Why print it at all: the system BIOS clears the screen soon after the option ROM returns, so
; init holds the screen for about 4 s (hold, hw/timer.inc) to make the sign-on readable, also on an
; LCD that takes a second or two to show the picture after power-on.
;
; Routines: signon; puts, putc, putdec, puthex, puthex2 (all print with INT 10h AH=0Eh, which is
; this ROM's own handler by then).

; ---------------------------------------------------------------------------
; signon. In: DS = CS, the S3 registers unlocked. Clobbers: EAX, EBX, ECX, EDX, SI, DI.
; ---------------------------------------------------------------------------
signon:
        mov si, s_s3
        call puts
        call signon_chip        ; the part; DI = the family's name, or 0
        push di
        mov si, s_version
        call puts
        pop si
        test si, si
        jz .rev                 ; no family: line 2 starts with the revision
        call puts
.rev:   mov si, s_rev
        call puts
        mov al, 0x2F
        call cr_get
        mov al, ah
        call puthex2            ; CR2F
        call signon_memory
        call signon_mclk
        mov si, s_build
        call puts
        ret

; signon_chip: the chip's part and its family (POST-5; T64-ID-1; T32/64 11.3 "Testing for the
; Presence of a Trio32/64", CR2D-CR30). CR30 bits 7-4 = Eh says CR2D-CR2F hold an ID; then
; CR2E = 11h is the Trio64 (86C764), 10h the Trio32 (86C732). Any other chip shows "chip ID" and
; CR2D/CR2E and no family. Out: DI = the family's name, 0 for none. Clobbers: AX, BX, CX, SI.
; A Trio64 with CR2F bit 6 = 1 is the Trio64V+ (86C765), named as such (POST-44, POST-39; V+
; 13.3: the data book's own test masks bit 6 alone). The name takes the ID alone: a Trio64V+ in
; the Trio64-compatible mode (CR6F bit 0 = 1) is still a Trio64V+, in either image.
; The Trio64 part from CR2F: 20h the 86C764X, 02h the 86C764-P, as our card runs of 25 November
; 2026 read them (ExpertColor DSP-3364P; two plain 86C764-P cards). The data book gives no
; per-part values (T64-ID-1) and the ROM need not tell them apart (POST-6): this is a project
; choice (owner, 25 November 2026, issue #109), so a card run log names its part; the answer to
; Q-2026-11-25-2 confirms that no data book register tells the two apart (T64-MEM-7). Any other
; CR2F shows the plain "86C764".
signon_chip:
        mov al, 0x30
        call cr_get
        and ah, 0xF0
        cmp ah, 0xE0
        jne .other
        mov al, 0x2E
        call cr_get
        mov si, s_86c732
        mov di, s_trio32
        cmp ah, 0x10
        je .name
        cmp ah, 0x11
        jne .other
        mov al, 0x2F
        call cr_get
        mov si, s_86c765
        mov di, s_trio64vp
        test ah, 0x40
        jnz .name               ; CR2F bit 6 = 1: the Trio64V+ (POST-44)
        mov si, s_86c764
        mov di, s_trio64
        call puts
        mov al, 0x2F
        call cr_get
        mov si, s_764x          ; the part's suffix
        cmp ah, 0x20
        je .name
        mov si, s_764p
        cmp ah, 0x02
        je .name
        ret                     ; no known part: "86C764" alone
.other: xor di, di
        mov si, s_chip_id
        call puts
        mov al, 0x2D
        call cr_get
        mov bl, ah
        mov al, 0x2E
        call cr_get
        mov al, ah
        mov ah, bl              ; AX = CR2D:CR2E
        jmp puthex
.name:  jmp puts

; signon_memory: the size POST found, CR36 bits 7-5 (110b 1 MB, 100b 2 MB, 000b 4 MB; POST-15) and the
; strapped type, CR36 bits 3-2 (10b EDO, 11b fast page; POST-14, T64-MEM-5). 00b is 1-cycle EDO
; on a Trio64V+ (the 86c765.vbi image, HAS_EDO1; POST-47, VP-MEM-3), whose 10b is 2-cycle EDO,
; shown as "EDO" as POST-47 names it. The reserved codes show no type: 01b, and 00b without
; HAS_EDO1 (86c764.vbi).
signon_memory:
        mov al, 0x36
        call cr_get
        push ax                 ; AH = CR36
        and ah, 0xE0
        mov si, s_1mb
        cmp ah, 0xC0
        je .size
        mov si, s_2mb
        cmp ah, 0x80
        je .size
        mov si, s_4mb
        test ah, ah
        jz .size
        mov si, s_unknown_mb
.size:  call puts
        pop ax
        and ah, 0x0C
        mov si, s_edo
        cmp ah, 0x08
        je .type
        mov si, s_fpm
        cmp ah, 0x0C
        je .type
%if HAS_EDO1
        test ah, ah
        jnz .done               ; 01b: reserved
        mov si, s_edo1          ; 00b: 1-cycle EDO (POST-47)
%else
        jmp .done               ; 01b, and 00b on a Trio64: reserved
%endif
.type:  call puts
.done:  ret

; signon_mclk: the memory clock read back from SR10/SR11, in MHz with one decimal:
; 14.31818 MHz x (M + 2) / ((N + 2) x 2^R), M = SR11 bits 6-0, N = SR10 bits 4-0,
; R = SR10 bits 6-5 (PLL-1; T32/64 9.1), rounded to 0.1 MHz.
signon_mclk:
        mov si, s_at
        call puts
        mov al, 0x10
        call sr_get
        mov bl, ah              ; BL = SR10
        mov al, 0x11
        call sr_get
        movzx eax, ah
        and al, 0x7F
        add eax, 2
        imul eax, eax, 14318180 ; fREF x (M + 2), in Hz
        movzx ecx, bl
        and cl, 0x1F
        add cx, 2               ; CX = N + 2
        shr bl, 5
        and bl, 0x03            ; BL = R
        xchg cl, bl
        xor bh, bh
        shl bx, cl              ; BX = (N + 2) x 2^R
        movzx ebx, bx
        xor edx, edx
        div ebx                 ; EAX = MCLK in Hz
        add eax, 50000
        xor edx, edx
        mov ecx, 100000
        div ecx                 ; EAX = MCLK in 0.1 MHz, rounded
        xor dx, dx
        mov cx, 10
        div cx                  ; AX = MHz, DX = tenths
        push dx
        call putdec
        mov al, '.'
        call putc
        pop ax
        add al, '0'
        call putc
        mov si, s_mhz
        call puts
        ret

; ---------------------------------------------------------------------------
; Teletype output: every character goes through INT 10h AH=0Eh, page 0, attribute 07h.
; puts:    the 0-terminated string at DS:SI.   Clobbers: AX, BX, SI.
; putc:    the character AL.                    Clobbers: AH, BX.
; putdec:  AX in decimal, no leading zeros.     Clobbers: AX, BX, CX, DX.
; puthex:  AX as four hex digits.               Clobbers: AX, BX, CX.
; puthex2: AL as two hex digits.                Clobbers: AX, BX, CX.
; ---------------------------------------------------------------------------
puts:   lodsb
        or al, al
        jz .done
        call putc
        jmp puts
.done:  ret

putc:   mov ah, 0x0E
        mov bx, 0x0007
        int 0x10
        ret

putdec: xor cx, cx
        mov bx, 10
.div:   xor dx, dx
        div bx
        push dx                 ; the digits, last first
        inc cx
        or ax, ax
        jnz .div
.out:   pop ax
        add al, '0'
        call putc
        dec cx
        jnz .out
        ret

puthex2:
        mov ah, al              ; the two digits in AH, printed from the top
        mov cx, 2
        jmp puthex.digit
puthex: mov cx, 4
.digit: rol ax, 4               ; the next digit into AL bits 3-0
        push ax
        and al, 0x0F
        add al, '0'
        cmp al, '9'
        jbe .out
        add al, 'A' - '9' - 1   ; 0Ah-0Fh: 'A'-'F'
.out:   call putc
        pop ax
        dec cx
        jnz .digit
        ret

; The strings. ROM-8: the ROM's own wording; ROM-10: the chip maker and chip, no BIOS vendor.
%ifndef REIN_VERSION
%define REIN_VERSION "0.1.0"    ; build.py passes "<a.b.c>-<short SHA of the last src/rom commit>", padded
%endif
%ifndef REIN_ABC
%define REIN_ABC "0.1.0"        ; build.py passes <a.b.c>, padded
%endif
; s_build, the sign-on's build line, is one string in the image: the tools find our ROM by its
; "Build reinVGA-". VALIDATE's D:ENV VROMID= (src/tools/common/vdebug.inc vromid) shows what follows
; "Build ", and VGALOG's ROM version field what follows "Build reinVGA-" (vgalog.asm).
s_build:      db "Build reinVGA-", REIN_VERSION, 0x0D, 0x0A, 0
s_s3:         db "S3 ", 0
s_version:    db " Video BIOS. Version ", REIN_ABC, 0x0D, 0x0A, 0
s_86c764:     db "86C764", 0
s_86c765:     db "86C765", 0
s_86c732:     db "86C732", 0
s_764x:       db "X", 0
s_764p:       db "-P", 0
s_trio64:     db "Trio64 ", 0
s_trio64vp:   db "Trio64V+ ", 0
s_trio32:     db "Trio32 ", 0
s_chip_id:    db "chip ID ", 0
s_rev:        db "rev ", 0
s_1mb:        db ", 1MB", 0
s_2mb:        db ", 2MB", 0
s_4mb:        db ", 4MB", 0
s_unknown_mb: db ", ?MB", 0
s_edo:        db " EDO", 0
%if HAS_EDO1
s_edo1:       db " 1-cycle EDO", 0
%endif
s_fpm:        db " FPM", 0
s_at:         db " at ", 0
s_mhz:        db "MHz", 0x0D, 0x0A, 0
