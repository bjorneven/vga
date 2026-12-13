; s3-trio64/vbe/pm.inc - the chip's part of VBE/PM (vga/vbe/pm.inc holds 4F10h and its rules): the
; display power state in the S3 Trio64's sync controls.
; Layer: S3 Trio64 family
;
; On the Trio64 SR0D bits 5-4 hold HSYNC and bits 7-6 VSYNC: 00b runs the signal, 01b holds it at
; 0, 10b at 1 (T32/64 10.2 "Green PC support", SR0D; V+ SRD; the V2 book lists only SRD bit 1 as
; changed, so bits 7-4 keep the V+ description). SR0D is behind the SR08 key, which chip_open_call
; opens. SR0D bits 3-0 (the feature connector, LPB on the V+) are kept, and a stopped sync is held
; at 0 in both lines (01b) whatever MISC bits 7-6 hold (VBE-133, decision PM-SYNC).
;
; Routines: chip_dpms_set, chip_dpms_get (hooks of vga/hooks.inc), pm_regs.

PM_SYNC         equ 0xF0        ; SR0D bits 7-4: VSYNC and HSYNC control (T32/64 SR0D)
PM_HSYNC_0      equ 0x10        ; SR0D bits 5-4 = 01b: HSYNC held at 0
PM_VSYNC_0      equ 0x40        ; SR0D bits 7-6 = 01b: VSYNC held at 0

; chip_dpms_set: the display power state AL, checked by vbe_pm (00h on, 01h standby, 02h suspend,
; 04h off), as SR0D bits 7-4. chip_dpms_get: AL = the state read back from them. The S3 keys and
; the index registers come back as found (chip_open_call, CONV-8, CONV-9).
; Clobbers: AX, BX, CX, DX.
chip_dpms_set:
        xor ch, ch                      ; 00h on: both syncs run
        test al, al
        jz .call
        mov ch, PM_HSYNC_0              ; 01h standby: HSYNC stopped
        cmp al, 1
        je .call
        mov ch, PM_VSYNC_0              ; 02h suspend: VSYNC stopped
        cmp al, 2
        je .call
        mov ch, PM_HSYNC_0 | PM_VSYNC_0 ; 04h off: both stopped
.call:  mov cl, 1
        mov bx, pm_regs
        jmp chip_open_call

chip_dpms_get:
        mov cl, 2
        mov bx, pm_regs
        call chip_open_call
        mov al, ch
        ret

; pm_regs: with SR0D open, CL = 1 writes CH into SR0D bits 7-4 (bits 3-0 kept), CL = 2 reads the
; state into CH: HSYNC held (01b or 10b) is standby's bit 0, VSYNC held suspend's bit 1, both off
; (04h). Kept: CL, BX. Clobbers: AX, CH on a get.
pm_regs:
        mov al, 0x0D
        cmp cl, 1
        jne .get
        push bx
        mov bl, ch
        mov ah, PM_SYNC
        call sr_mod
        pop bx
        ret
.get:   call sr_get                     ; AH = SR0D
        xor ch, ch
        test ah, PM_HSYNC_0 * 3
        jz .vs
        or ch, 1
.vs:    test ah, PM_VSYNC_0 * 3
        jz .both
        or ch, 2
.both:  cmp ch, 3
        jne .done
        mov ch, 4
.done:  ret
