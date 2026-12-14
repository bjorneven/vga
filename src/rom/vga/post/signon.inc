; vga/post/signon.inc - the sign-on POST prints (POST-39, decision M1-SIGNON), and the teletype output
; routines it uses.
; Layer: generic
;
; The sign-on is three lines, every chip value read while the chip's registers are unlocked (the
; chip's parts by the family, s3-trio64/post/signon.inc):
;   S3 86C765 Video BIOS. Version 0.9.19
;   Trio64V+ rev 54, 2MB 1-cycle EDO at 50.1MHz, RAS 3.5+4.5 CAS +6.5ns
;   Build reinVGA-0.9.19-a76af67e
; (an 86C764-P: "S3 86C764-P ...", "Trio64 rev 02, 2MB FPM at 50.1MHz, RAS 3.5+4.5 CAS +6.5ns").
; Line 1 names the chip maker and the chip part so hardware information tools identify the card
; (ROM-10 allows the chip names) and gives the version a.b.c; line 2 the chip family, its revision
; (T32/64 CR2F), the memory and its clock (POST-39), and the DRAM timing the strapping set (CR68,
; owner, 14 December 2026); line 3 the build: the ROM's name, the version
; and the short SHA of the last commit that changed src/rom, "+" when src/rom had changes not
; committed (build.py; ROM-8), the identification the tools read (s_build). The version and the
; build are padded with trailing spaces to a fixed width, so the sign-on's length never changes
; (build.py ABC_FIELD, VERSION_FIELD). The wording is a project choice (owner, 13 December 2026;
; ROM-8 prescribes none).
; Why the hold: the system BIOS clears the screen soon after the option ROM returns, so init
; holds the screen for about 4 s (hold, vga/hw/timer.inc) to make the sign-on readable, also on an
; LCD that takes a second or two to show the picture after power-on.
;
; Routines: signon; puts, putc, putdec, puthex, puthex2 (all print with INT 10h AH=0Eh, which is
; this ROM's own handler by then; Ferraro 11.9.3).

; ---------------------------------------------------------------------------
; signon: the three lines; the chip's part of the first two is the family's (chip_signon_name,
; chip_signon). In: DS = CS, the chip's registers unlocked. Clobbers: EAX, EBX, ECX, EDX, SI, DI.
; ---------------------------------------------------------------------------
signon:
        call chip_signon_name   ; "S3 86C764-P": the chip maker and part; DI = line 2's start
        mov si, s_version
        call puts
        call chip_signon        ; line 2: the chip, its revision, memory and clock
        mov si, s_build
        jmp puts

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
s_version:    db " Video BIOS. Version ", REIN_ABC, 0x0D, 0x0A, 0
