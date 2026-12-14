; vga/vbe/pm.inc - INT 10h AX=4F10h, VBE/PM: the display power state through the sync signals.
; Layer: generic
;
; For a newcomer: a DPMS monitor reads its power state from the two sync lines of the VGA
; connector. Both running is On; the horizontal sync stopped is Standby, the vertical sync stopped
; Suspend, both stopped Off (DPMS page: standards/vesa/DPMS monitor specification.html, its sync
; table; readings.md row 15; the level names X11's, row 14). A power manager asks the BIOS for a
; state with 4F10h (VBEPM 3.2; VBE20 5.7.1, appendix 3; RBIL INT 10h AX=4F10h) and needs no
; knowledge of the chip. The chip holds or runs the syncs (chip_dpms_set, chip_dpms_get; on the
; S3 Trio64 in SR0D, s3-trio64/vbe/pm.inc).
;
; Offered by spec C VBE-92 (decision VBE-PM; VBE-3's refusal does not apply to 4F10h): a power
; manager that calls 4F10h gets a picture back from it, and does not leave a screen that only a
; reset brings back. The call:
;   BL=00h  capabilities: AX = 004Fh, BL = 10h (VBE/PM 1.0), BH = 07h (standby, suspend, off; no
;           reduced on, which is for flat panels, VBEPM 3.2.1). ES:DI and CX are not read (VBE-92).
;   BL=01h  set the state in BH: 00h on, 01h standby, 02h suspend, 04h off (VBE-133, decision
;           PM-STATES). Any other BH (08h reduced on included) fails, AX = 014Fh, with SR0D
;           unchanged (VBE-136; VBEPM 3.2.2).
;   BL=02h  get the state into BH, read back from the chip's registers: so a state that a program
;           wrote there itself reads back too (VBE-134; VBEPM 3.2.3).
;   others  AX = 014Fh, nothing changed (VBE-136, VBE-1, VBE-2).
; CX, the controller number, is not checked: a board with this chip has one controller, so any CX
; gives the result of CX = 0 (VBE-136; VBEPM 3.2). A stopped sync is held at 0 (VBE-133, decision
; PM-SYNC); the chip's keys and the index registers come back as found (CONV-8, CONV-9).
;
; The state lasts until 4F10h BL=01h sets another, a 4F04h restore of a state saved before it, or
; POST (VBE-135, decision PM-LASTS): no mode set writes the syncs' register (MODE-150; SR0D on the
; S3 Trio64), nor AH=12h BL=36h, AH=11h
; or AX=1C02h. A program that wants the picture back after a mode set calls 4F10h BL=01h with BH
; = 00h. In ROM 0.9.16 and 0.9.17 every mode set ran the syncs again (issue #365).
;
; Routines: vbe_pm.

VBE_PM          equ 0x10        ; 4F10h, VBE/PM (RBIL INT 10h AX=4F10h)
PM_STATES       equ 0x07        ; BH of BL=00h: bit 0 standby, 1 suspend, 2 off (VBEPM 3.2.1)
PM_VERSION      equ 0x10        ; BL of BL=00h: VBE/PM 1.0, major in bits 7-4 (VBEPM 3.2.1)

; ---------------------------------------------------------------------------
; 4F10h: the subfunction in BL, the state in BH. A set's state is checked before the chip is asked,
; so a refused state touches nothing.
; ---------------------------------------------------------------------------
vbe_pm:
        mov cx, [bp+CALLER_BX]          ; CL = the subfunction, CH = the state
        test cl, cl
        jnz .regs
        mov word [bp+CALLER_BX], (PM_STATES << 8) | PM_VERSION
        jmp vbe_ok
.regs:  cmp cl, 2
        ja vbe_fail                     ; BL=03h-FFh: not defined (VBEPM 3.2), refused (VBE-136)
        je .get                         ; BL=02h: get
        mov al, ch
        cmp al, 2
        jbe .set                        ; 00h on, 01h standby, 02h suspend
        cmp al, 4
        jne vbe_fail                    ; 03h, 08h reduced on, the rest (VBE-136; VBEPM 3.2.2)
.set:   call chip_dpms_set              ; a set: BH as the caller gave it (VBEPM 3.2.2)
        jmp vbe_ok
.get:   call chip_dpms_get
        mov [bp+CALLER_BH], al
        jmp vbe_ok
