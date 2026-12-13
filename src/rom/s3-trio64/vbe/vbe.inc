; s3-trio64/vbe/vbe.inc - the chip's part of VBE 1.2 (vga/vbe/vbe.inc holds the functions and their
; rules): the window's bank (4F05h), the CRTC offset (4F06h) and start address (4F07h) in the S3
; registers, the installed memory, the DAC width and the OEM string.
; Layer: S3 Trio64 family
;
; On the Trio64 the window is the "enhanced" memory mapping, CR31 bit 3, with the bank in CR6A
; (CR31 bit 0); the older bank fields CR35 bits 3-0 and CR51 bits 3-2 count when CR6A is 0
; (T32/64 CR31, CR35, CR51, CR6A). The planar 16-colour modes (102h, 104h) stay on the VGA's own
; planar path and bank the same CR6A, whose pages count video memory: 64 KB of each plane is 4
; pages. They keep the IBM mapping (CR31 = 05h): with the enhanced mapping (bit 3) or the high
; speed font fetch (bit 6) their window wrapped at 256 KB on the cards whatever the bank (issue
; #99, vesaparm.py).
;
; Routines: chip_window, chip_line_set, chip_line_get, chip_start_set, chip_start_get,
; chip_vram_blocks (hooks of vga/hooks.inc). Values: DAC_BITS, vbe_oem_string.

; DAC_BITS: the Trio64's DAC has 6-bit look-up tables (T32/64 8: "three 256 6-bit word color look-up
; table (LUT) RAMs"), so 6 bits is its only width (4F08h, VBE-24).
DAC_BITS equ 6

; chip_window: 4F05h's set (BH = 00h) or get (BH = 01h) of window A's bank DX, once window_ctl
; (vga/vbe/vbe.inc) has checked the mode and BL. DX counts 64 KB of the window (WinGranularity,
; VBE12 5.1.2): a CR6A page in the packed and direct colour modes, 4 pages in the planar ones,
; whose window holds 64 KB of each plane (the pages count video memory, T32/64 CR6A; VALIDATE's
; planar pages test: CR6A = bank x 4).
;   set: DX below the installed banks (VBE-51, VBE-54): the pages, a quarter of them in a planar
;       mode; CR6A bits 5-0 = the page, bits 7-6 kept; for bank 0 also CR35 bits 3-0 and CR51 bits
;       3-2 = 0, as a program may have banked through them itself, and they count while CR6A is 0
;       (VBE-53)
;   get: the page in CR6A bits 5-0 when not 0, else CR35 bits 3-0 with CR51 bits 3-2 as bits 5-4
;       (VBE-55): the bank a program set through either is found; a quarter of it in a planar mode
; The CRTC index and the CR38/CR39 keys come back as found (VBE-5, CONV-8, CONV-9); the sequencer
; is not touched: no SR08 key, one read-modify-write per register.
; In: AL = the mode's TM_FLAGS, BH, DX. Out: CF = 0 and DX = the bank (a get) or as it came (a
; set); CF = 1 refused, nothing changed. Kept: everything but AX, DX.
chip_window:
        push bx
        push cx
        push dx                 ; the caller's DX, which a set gives back
        mov ch, 0               ; CH = log2 of the CR6A pages of a bank: 0, or 2 when planar
        test al, TM_PLANAR
        jz .range
        mov ch, 2
.range: mov cl, ch
        test bh, bh
        jnz .open
        call chip_vram_blocks
        shr ax, cl              ; AX = the banks
        cmp dx, ax
        jae .no
.open:  shl dx, cl
        mov bl, dl              ; BL = the page of a set (BL, the window, is 0; BX comes back)
        push esi
        call chip_open
        test bh, bh
        jnz .get
        MOD_CR 0x6A, 0x3F, bl
        test bl, bl
        jnz .close
        call ext_old_bank_off   ; bank 0: CR6A alone (VBE-53)
        jmp .close
.get:   mov al, 0x6A
        call cr_get
        and ah, 0x3F
        mov bl, ah              ; (MOV leaves the flags of the AND)
        jnz .bank
        mov al, 0x35
        call cr_get
        and ah, 0x0F
        mov bl, ah
        mov al, 0x51
        call cr_get
        and ah, 0x0C
        shl ah, 2
        or bl, ah
.bank:  shr bl, cl              ; BL = the bank of a get
.close: call chip_close
        pop esi
        pop dx
        test bh, bh
        jz .done
        movzx dx, bl            ; a get: DX = the bank
.done:  pop cx
        pop bx
        clc
        ret
.no:    pop dx
        pop cx
        pop bx
        stc
        ret


; ---------------------------------------------------------------------------
; chip_line_set: the CRTC offset EAX (4F06h: units of 8 bytes of pixels) when it fits the chip's 10
; bits: CR13 = bits 7-0 and CR51 bits 5-4 = bits 9-8, CR43 bit 2 = 0 so that CR51 alone gives bits
; 9-8 (CR43 bit 2 is bit 8 while those are 0; T32/64 CR13, CR51, CR43). Out: CF = 1 when EAX is
; past 3FFh, nothing written; else CF = 0 and EAX = the bytes of the line (chip_line_get). In: CH
; from vbe_geometry, the registers open (chip_open). Clobbers: BL, DX.
; ---------------------------------------------------------------------------
chip_line_set:
        cmp eax, 0x3FF
        ja .no
        mov dx, ax
        mov ah, al
        mov al, 0x13
        call cr_set
        mov bl, dh
        shl bl, 4               ; offset bits 9-8 to CR51 bits 5-4
        mov ax, 0x3051
        call cr_mod
        MOD_CR 0x43, 0x04, 0x00
        call chip_line_get
        clc
        ret
.no:    stc
        ret

; chip_line_get: EAX = the bytes per line the CRTC offset gives (4F06h; CR13 with CR51 bits 5-4,
; or CR43 bit 2 while those are 0), CH from vbe_geometry. Needs chip_open. Kept: everything but EAX.
chip_line_get:
        push cx
        push dx
        mov al, 0x51
        call cr_get
        mov dl, ah
        shr dl, 4
        and dl, 0x03            ; DL = offset bits 9-8
        jnz .low
        mov al, 0x43
        call cr_get
        mov dl, ah
        shr dl, 2
        and dl, 0x01            ; CR43 bit 2: offset bit 8
.low:   mov al, 0x13
        call cr_get
        mov al, ah
        mov ah, dl
        movzx eax, ax
        mov cl, ch
        shl eax, cl
        pop dx
        pop cx
        ret

; ---------------------------------------------------------------------------
; chip_start_set: the CRTC start address EDX (4F07h: units of 4 bytes of pixels) when it fits the
; chip's 20 bits: CR0D bits 7-0, CR0C bits 15-8 and CR69 bits 19-16; CR69 replaces the old bits
; 19-16 (CR31 bits 5-4 as 17-16, CR51 bits 1-0 as 19-18) when it is not 0, so a set clears those
; (T32/64 CR31, CR51, CR69; spec B MODE-128). Out: CF = 1 when EDX is past FFFFFh, nothing
; written. In: the registers open (chip_open). Clobbers: AX, BL, EDX.
; chip_start_get: EDX = the start address, CR69 bits 3-0 as bits 19-16, or the old bits when CR69
; is 0. Clobbers: AX.
; ---------------------------------------------------------------------------
chip_start_set:
        cmp edx, 0xFFFFF
        ja .no                  ; past the 20-bit register (VBE-65)
        mov ah, dl
        mov al, 0x0D
        call cr_set
        mov ah, dh
        mov al, 0x0C
        call cr_set
        shr edx, 16
        mov bl, dl
        mov ax, 0x0F69          ; CR69 bits 3-0 = address bits 19-16
        call cr_mod
        MOD_CR 0x51, 0x03, 0x00
        MOD_CR 0x31, 0x30, 0x00
        clc
        ret
.no:    stc
        ret

chip_start_get:
        mov al, 0x69
        call cr_get
        mov dl, ah
        and dl, 0x0F            ; DL = address bits 19-16
        jnz .low
        mov al, 0x31
        call cr_get
        mov dl, ah
        shr dl, 4
        and dl, 0x03            ; CR31 bits 5-4: address bits 17-16
        mov al, 0x51
        call cr_get
        and ah, 0x03
        shl ah, 2               ; CR51 bits 1-0: address bits 19-18
        or dl, ah
.low:   movzx edx, dl
        shl edx, 16
        mov al, 0x0C
        call cr_get
        mov dh, ah
        mov al, 0x0D
        call cr_get
        mov dl, ah              ; EDX = the start address
        ret

; ---------------------------------------------------------------------------
; chip_vram_blocks: AX = the installed video memory in 64 KB blocks, from the size code POST wrote to
; CR36 bits 7-5 (POST-14 to POST-17; T64-MEM-5: 000b 4 MB, 100b 2 MB, 110b 1 MB, 111b 0.5 MB on a
; Trio32; a reserved code counts as 1 MB, the smallest Trio64 size, project choice). CR36 needs
; the CR38 key; the CRTC index and CR38 come back as found (CONV-8, CONV-9). Any DS.
; Kept: everything but AX.
; ---------------------------------------------------------------------------
chip_vram_blocks:
        push bx
        push dx
        call crtc_port
        in al, dx
        push ax                 ; the CRTC index as found
        mov al, 0x38
        call cr_get
        push ax                 ; CR38 as found
        SET_CR 0x38, 0x48
        mov al, 0x36
        call cr_get
        shr ah, 5
        movzx bx, ah
        pop ax
        mov al, 0x38
        call cr_set
        pop ax
        out dx, al
        movzx ax, byte [cs:vram_size_blocks+bx]
        pop dx
        pop bx
        ret

section modedata
; The installed 64 KB blocks by the CR36 bits 7-5 code (chip_vram_blocks).
vram_size_blocks:
        db 64, 16, 16, 16, 32, 16, 16, 8

; vbe_oem_string: the OEM string of the VbeInfoBlock, this ROM's own words naming the chip maker
; and the chip (VBE-23, open question 3: programs look for "Trio64" and "S3" in it; ROM-10).
vbe_oem_string:
        db "reinVGA S3 Trio64", 0

section .text
