; s3-trio64/hw/ext.inc - the S3 Trio64's own registers: the keys that open them, the write
; protections of the standard registers, the old bank fields, and the wake-up of the chip.
; Layer: S3 Trio64 family
;
; Routines:
;   ext_unlock         the S3 register keys open (POST-3); post_lock closes them (s3-trio64/post/s3state.inc)
;   chip_open, chip_close   the CRTC keys open for one INT 10h call, then back as found (CONV-8,
;                      CONV-9; hooks of vga/hooks.inc)
;   chip_open_call     call a routine with the S3 registers open, keys and indexes kept (CONV-8,
;                      CONV-9; a hook)
;   chip_std_unlock    clear the S3 write protections of the standard registers (POST-35; a hook)
;   ext_old_bank_off   CR35 and CR51's old bank fields 0, so CR6A alone banks (VBE-53)
;   chip_video_off     the chip's address decoders off, 46E8h and 3C3h (AH=12h BL=32h, 35h; a hook)
;   chip_video_on      the chip's address decoders on, through 46E8h or 3C3h (POST-2, issue #58;
;                      a hook)
;
; Background: the S3 registers are locked at power-up and need "keys" written to CR38, CR39
; and SR08 before they can be read or written (T32/64 11.2, "Register Access"; primary extracts
; trio32-64-14.2-sr8-lock.md). The access itself is the generic helpers' (vga/hw/regs.inc).

; ext_unlock: write the keys that open the S3 registers (POST-3; T32/64 11.2.1; CR38, CR39, SR8):
; CR38 = 48h opens CR30-CR3F, CR39 = A5h opens CR40-CR6C, SR08 = 06h opens SR09-SR18.
; Clobbers: AX.
ext_unlock:
        SET_CR 0x38, 0x48
        SET_CR 0x39, 0xA5
        SET_SR 0x08, 0x06
        ret

; chip_open_call: call the routine BX with the S3 registers open (ext_unlock), and put the
; sequencer, graphics and CRTC indexes and the three keys back as found after it (CONV-8,
; CONV-9): a program may be in the middle of its own register accesses when it calls us. The
; CRTC index goes to the CRTC's port after the routine, which may have moved it (MISC bit 0).
; In: BX; DI, DS, ES for the routine. Clobbers: AX, DX and what the routine clobbers.
chip_open_call:
        mov dx, SEQ_INDEX
        in al, dx
        push ax
        mov dx, GC_INDEX
        in al, dx
        push ax
        call crtc_port
        in al, dx
        push ax
        mov al, 0x08
        call sr_get
        push ax
        mov al, 0x38
        call cr_get
        push ax
        mov al, 0x39
        call cr_get
        push ax
        call ext_unlock
        call bx
        pop ax
        mov al, 0x39
        call cr_set
        pop ax
        mov al, 0x38
        call cr_set
        pop ax
        mov al, 0x08
        call sr_set
        pop ax
        call crtc_port
        out dx, al
        pop ax
        mov dx, GC_INDEX
        out dx, al
        pop ax
        mov dx, SEQ_INDEX
        out dx, al
        ret

; chip_open: open the S3 CRTC registers for one call: CR38 = 48h (CR30-CR3F), CR39 = A5h (CR40 and
; up; T32/64 11.2.1). A program may have the keys open or closed, and the CRTC index selected,
; as it likes, so all three come back as found (CONV-8, CONV-9): chip_close puts back what chip_open
; returns. Out: ESI bits 23-16 the CRTC index, bits 15-8 CR39, bits 7-0 CR38, as found.
; Kept: everything but ESI.
chip_open:
        push ax
        push dx
        call crtc_port
        in al, dx
        movzx esi, al
        shl esi, 16
        mov al, 0x39
        call cr_get
        mov dl, ah              ; DL = CR39
        mov al, 0x38
        call cr_get
        mov al, ah
        mov ah, dl
        mov si, ax              ; SI = CR39:CR38
        SET_CR 0x38, 0x48
        SET_CR 0x39, 0xA5
        pop dx
        pop ax
        ret

; chip_close: CR38, CR39 and the CRTC index back as chip_open found them. In: ESI from chip_open.
; Kept: everything.
chip_close:
        push eax
        push dx
        mov eax, esi
        mov al, 0x39            ; AH = CR39
        call cr_set
        mov eax, esi
        mov ah, al
        mov al, 0x38
        call cr_set
        mov eax, esi
        shr eax, 16             ; AL = the CRTC index
        call crtc_port
        out dx, al
        pop dx
        pop eax
        ret

; chip_std_unlock: clear the S3 write protections a warm boot may leave set, before any
; standard VGA register is written (POST-35; T32/64 11.2.3 table 11-1): CR33 bits 6, 4, 1 = 0
; (palette, RAMDAC and CR07 writes as on a VGA), CR35 bits 5-4 = 0 (timing registers writable).
; Needs ext_unlock first. Clobbers: AX, BL.
chip_std_unlock:
        MOD_CR 0x33, 0x52, 0x00
        MOD_CR 0x35, 0x30, 0x00
        ret

; ext_old_bank_off: CR35 bits 3-0 and CR51 bits 3-2 = 0. While CR6A bits 5-0 are 0 the chip takes
; the page from these old bank fields instead (T32/64 CR6A; VBE-53, VBE-55), so with them 0 CR6A
; alone gives the page, also page 0 (issue #355). In: the S3 registers open. Clobbers: AX, BL.
ext_old_bank_off:
        MOD_CR 0x35, 0x0F, 0x00
        MOD_CR 0x51, 0x0C, 0x00
        ret

; chip_video_on: the chip's I/O and memory decoders on. 46E8h = 08h first (T32/64 11.1, 14.6). With
; CR65 bit 2 = 1 the setup register is 3C3h instead and the 46E8h write reaches nothing (T32/64
; 14.6, CR65), but CR65 cannot be read while the chip is off, so the sequencer index is the test:
; written 01h, it reads back 01h in bits 4-0 from an awake chip and FFh from no chip at all. Only
; when the test fails is 3C3h = 01h written (Video Subsystem Enable, Ferraro 3.1.1 and Figure 3.1;
; V+ 13.1, 3C3h; POST-46), so a board that wakes through 46E8h never sees a 3C3h write (project
; choice: 3C3h may reach a second VGA card, spec A open question 3). The data book gives CR65 =
; 00h at power-on; the DSP-3364P (86C764X PnP) comes up with 04h and woke on 3C3h = 01h alone
; (card run, issue #58).
; The 86c765.vbi image's POST writes 3C3h = 01h after the unlock as well (post_wake, POST-46).
; The sequencer index is kept. Clobbers: AL, DX.
chip_video_on:
        mov dx, S3_SUBSYS_ENABLE
        mov al, 0x08            ; address decoders on, operational mode
        out dx, al
        push ax
        mov dx, SEQ_INDEX
        in al, dx
        mov ah, al              ; AH = the sequencer index, kept
        mov al, 0x01
        out dx, al
        in al, dx
        and al, 0x1F
        cmp al, 0x01
        je .awake
        mov dx, VGA_ENABLE
        mov al, 0x01            ; video subsystem enabled
        out dx, al
        mov dx, SEQ_INDEX
.awake: mov al, ah
        out dx, al
        pop ax
        ret

; chip_video_off: the chip's address decoders off (AH=12h BL=32h AL=01h, BL=35h; B12.32-1): 00h to
; both 46E8h and 3C3h, since CR65 bit 2 says which one the chip decodes (T32/64 14.6, CR65) and it
; is not read here; a board whose setup register is 3C3h (the DSP-3364P) ignores 46E8h, so both
; are needed (issue #143). The 3C3h write on a 46E8h board is undone by chip_video_on at the next
; "on" (issue #58). Clobbers: AL, DX.
chip_video_off:
        xor al, al
        mov dx, S3_SUBSYS_ENABLE
        out dx, al
        mov dx, VGA_ENABLE
        out dx, al
        ret
