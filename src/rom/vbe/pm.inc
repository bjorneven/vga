; vbe/pm.inc - INT 10h AX=4F10h, VBE/PM: the display power state through the sync signals.
; Layer: mixed
;
; For a newcomer: a DPMS monitor reads its power state from the two sync lines of the VGA
; connector. Both running is On; the horizontal sync stopped is Standby, the vertical sync stopped
; Suspend, both stopped Off (DPMS page: standards/vesa/DPMS monitor specification.html, the table
; of the X.Org DPMS extension; readings.md row 15). A power manager asks the BIOS for a state with
; 4F10h (VBEPM 3.2; VBE20 5.7.1, appendix 3; RBIL INT 10h AX=4F10h) and needs no knowledge of
; the chip. On the Trio64 SR0D bits 5-4 hold HSYNC and bits 7-6 VSYNC: 00b runs the signal, 01b
; holds it at 0, 10b at 1 (T32/64 10.2 "Green PC support", SR0D; V+ SRD; the V2 book lists only
; SRD bit 1 as changed, so bits 7-4 keep the V+ description). SR0D is behind the SR08 key.
;
; Offered by spec C VBE-92 (decision VBE-PM; VBE-3's refusal does not apply to 4F10h): a power
; manager that calls 4F10h gets a picture back from it, and does not leave a screen that only a
; reset brings back. The call:
;   BL=00h  capabilities: AX = 004Fh, BL = 10h (VBE/PM 1.0), BH = 07h (standby, suspend, off; no
;           reduced on, which is for flat panels, VBEPM 3.2.1). ES:DI and CX are not read (VBE-92).
;   BL=01h  set the state in BH: 00h on, 01h standby, 02h suspend, 04h off (VBE-133, decision
;           PM-STATES). Any other BH (08h reduced on included) fails, AX = 014Fh, with SR0D
;           unchanged (VBE-136; VBEPM 3.2.2).
;   BL=02h  get the state into BH, read back from SR0D bits 7-4: so a state that a program wrote
;           to SR0D itself reads back too (VBE-134; VBEPM 3.2.3).
;   others  AX = 014Fh, nothing changed (VBE-136, VBE-1, VBE-2).
; CX, the controller number, is not checked: a board with this chip has one controller, so any CX
; gives the result of CX = 0 (VBE-136; VBEPM 3.2). SR0D bits 3-0 (the feature connector, LPB on
; the V+) are kept, and a stopped sync is held at 0 in both lines (01b) whatever MISC bits 7-6
; hold (VBE-133, decision PM-SYNC). The S3 keys and the index registers
; come back as found (chip_open_call, CONV-8, CONV-9).
;
; The state lasts until 4F10h BL=01h sets another, a 4F04h restore of a state saved before it, or
; POST (VBE-135, decision PM-LASTS): no mode set writes SR0D (MODE-150), nor AH=12h BL=36h, AH=11h
; or AX=1C02h. A program that wants the picture back after a mode set calls 4F10h BL=01h with BH
; = 00h. In ROM 0.9.16 and 0.9.17 every mode set ran the syncs again (issue #365).
;
; Routines: vbe_pm, pm_regs.

VBE_PM          equ 0x10        ; 4F10h, VBE/PM (RBIL INT 10h AX=4F10h)
PM_STATES       equ 0x07        ; BH of BL=00h: bit 0 standby, 1 suspend, 2 off (VBEPM 3.2.1)
PM_VERSION      equ 0x10        ; BL of BL=00h: VBE/PM 1.0, major in bits 7-4 (VBEPM 3.2.1)
PM_SYNC         equ 0xF0        ; SR0D bits 7-4: VSYNC and HSYNC control (T32/64 SR0D)
PM_HSYNC_0      equ 0x10        ; SR0D bits 5-4 = 01b: HSYNC held at 0
PM_VSYNC_0      equ 0x40        ; SR0D bits 7-6 = 01b: VSYNC held at 0

; ---------------------------------------------------------------------------
; 4F10h: the subfunction in BL, the state in BH. A set's state is checked and turned into the
; SR0D bits before the registers are opened, so a refused state touches nothing.
; ---------------------------------------------------------------------------
vbe_pm:
        mov cx, [bp+CALLER_BX]          ; CL = the subfunction, CH = the state
        test cl, cl
        jnz .regs
        mov word [bp+CALLER_BX], (PM_STATES << 8) | PM_VERSION
        jmp vbe_ok
.regs:  cmp cl, 2
        ja vbe_fail                     ; BL=03h-FFh: not defined (VBEPM 3.2)
        je .call                        ; BL=02h: get
        mov al, ch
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
        cmp al, 4
        jne vbe_fail                    ; 03h, 08h reduced on, the rest (VBEPM 3.2.2)
.call:  mov bx, pm_regs
        call chip_open_call             ; the extension registers open around it (vga/hooks.inc)
        cmp cl, 2
        jne vbe_ok                      ; a set: BH as the caller gave it (VBEPM 3.2.2)
        mov [bp+CALLER_BH], ch
        jmp vbe_ok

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
