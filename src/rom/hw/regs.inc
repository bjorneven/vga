; hw/regs.inc - access to the VGA and S3 registers and to PCI configuration space.
; Layer: mixed
;
; Routines:
;   crtc_port          DX = the CRTC index port the hardware decodes now (3D4h or 3B4h)
;   cr_get, cr_set, cr_mod     CRTC registers      (AL = index; AH = value or bits to clear;
;   sr_get, sr_set, sr_mod     sequencer registers   BL = bits to set for the _mod forms)
;   gr_get, gr_set     graphics controller registers (AL = index; AH = value)
;   reg_table          apply a table of (index, clear, set) rows to the CRTC or the sequencer
;   gr_table           write a table of (index, value) pairs to the graphics controller;
;                      gr_plain, the one for plain CPU access to A0000h
;   load_regs, regs_save   write or read a run of registers from or to memory (mode set, AH=1Ch)
;   attr_get, attr_set, attr_done, attr_index_put   attribute controller registers (the
;                      index/data flip-flop)
;   s3_unlock          the S3 register keys open (POST-3); post_lock closes them (post/s3state.inc)
;   s3_open, s3_close  the CRTC keys open for one INT 10h call, then back as found (CONV-8, CONV-9)
;   s3_open_call       call a routine with the S3 registers open, keys and indexes kept (CONV-8, CONV-9)
;   s3_vga_writable    clear the S3 write protections of the standard registers (POST-35)
;   ext_old_bank_off   CR35 and CR51's old bank fields 0, so CR6A alone banks (VBE-53)
;   screen_off, screen_set   SR01 bit 5, the screen off and on (B10-13, B12.36-1)
;   vga_enable         the chip's address decoders on, through 46E8h or 3C3h (POST-2, issue #58)
;   pci_read           read a PCI configuration dword (PCI 2.3 3.2.2.3.2, mechanism 1)
;
; Background: the S3 registers are locked at power-up and need "keys" written to CR38, CR39
; and SR08 before they can be read or written (T32/64 11.2, "Register Access"; primary extracts
; trio32-64-14.2-sr8-lock.md). The CRTC moves between 3B4h and 3D4h with MISC bit 0, so the
; port is read from MISC instead of being assumed (Ferraro 10.2.1); a routine that writes many
; CRTC registers reads it once (reg_table).
;
; Port I/O is the slowest thing the BIOS does: an IN or OUT takes 14 to 16 clocks on a 486 in
; real mode before the bus cycle, which costs more (i486 PRM, instruction timing appendix). So an
; index register is written together with its data by one 16-bit OUT (index in AL, data in AH,
; T32/64 14.1; Ferraro 10.1.2), and the routines that run many times per mode set select the
; port once.

; crtc_port: DX = the CRTC index port, 3D4h when MISC bit 0 = 1, else 3B4h (MISC is 00h at
; power-on, so before the first mode set the CRTC is at 3B4h). Kept: everything but DX.
crtc_port:
        push ax
        mov dx, MISC_READ
        in al, dx
        mov dx, CRTC_MONO
        test al, 0x01
        jz .done
        mov dx, CRTC_COLOR
.done:  pop ax
        ret

; cr_get / sr_get / gr_get: AH = the register AL. Kept: everything but AH.
gr_get: push dx
        mov dx, GC_INDEX
        jmp reg_get
cr_get: push dx
        call crtc_port
        jmp reg_get
sr_get: push dx
        mov dx, SEQ_INDEX
reg_get:                        ; DX = index port (DX of the caller on the stack)
        out dx, al
        inc dx
        xchg al, ah
        in al, dx
        xchg al, ah
        pop dx
        ret

; cr_set / sr_set / gr_set: the register AL = AH, one 16-bit write (index, then data at
; index + 1). Kept: everything.
cr_set: push dx
        call crtc_port
        out dx, ax
        pop dx
        ret
sr_set: push dx
        mov dx, SEQ_INDEX
        out dx, ax
        pop dx
        ret
gr_set: push dx
        mov dx, GC_INDEX
        out dx, ax
        pop dx
        ret

; cr_mod / sr_mod: read-modify-write: the register AL = (value and not AH) or BL. Used where
; only some bits of a register belong to us and the rest must be kept. The index is selected
; once, then the data port is read and written (three port accesses). Kept: everything.
cr_mod: push dx
        call crtc_port
        jmp reg_mod
sr_mod: push dx
        mov dx, SEQ_INDEX
reg_mod:                        ; DX = index port (DX of the caller on the stack)
        push ax
        out dx, al
        inc dx
        in al, dx
        not ah                  ; AH = the bits to keep
        and al, ah
        or al, bl
        out dx, al
        pop ax
        pop dx
        ret

; reg_table: apply the rows (index, bits to clear, bits to set) at CS:SI to the registers
; behind the index port DX (SEQ_INDEX, or the CRTC port from crtc_port), up to the index FFh. A
; table keeps a long list of register settings readable, one register per line with its source.
; A row that clears every bit (clear = FFh) sets the register outright, so its old value is not
; read (the mode set has many such rows; port I/O above).
; In: DX, SI. Clobbers: AX, BX, SI.
reg_table:
.next:  mov al, [cs:si]
        cmp al, 0xFF
        je .done
        mov bx, [cs:si+1]       ; BL = the bits to clear, BH = the bits to set
        add si, 3
        out dx, al              ; the index
        inc dx
        mov al, bh
        cmp bl, 0xFF
        je .write               ; every bit given by the row
        in al, dx
        not bl
        and al, bl
        or al, bh
.write: out dx, al
        dec dx
        jmp .next
.done:  ret

; gr_table: write the (index, value) pairs at CS:SI to the graphics controller, up to the
; index FFh. Clobbers: AX, DX, SI.
gr_table:
        mov dx, GC_INDEX
.next:  mov ax, [cs:si]
        cmp al, 0xFF
        je .done
        out dx, ax
        add si, 2
        jmp .next
.done:  ret

; gr_plain: the graphics controller for plain CPU access to a 64 KB window at A0000h, for the
; memory test (mem_size, post/memsize.inc) and for loading the latches (latch_restore,
; state/hwstate.inc): GR01 = 00h no set/reset, GR03 = 00h no rotate and no logical function, GR05
; = 00h read and write mode 0, GR06 = 05h graphics at A0000h-AFFFFh, GR08 = FFh every bit written
; (Ferraro 10.5).
gr_plain:
        db 0x01, 0x00
        db 0x03, 0x00
        db 0x05, 0x00
        db 0x06, 0x05
        db 0x08, 0xFF
        db 0xFF

; load_regs: the registers CL to CH-1 behind the index port DX = the bytes at ES:DI on, one
; 16-bit write each. regs_save: the other way round, the registers CL to CH-1 behind the index
; port DX into ES:BX on.
; load_regs clobbers: AX, CL, DI. regs_save clobbers: AL, BX, CL.
load_regs:
.next:  mov al, cl
        mov ah, [es:di]
        out dx, ax
        inc di
        inc cl
        cmp cl, ch
        jb .next
        ret

regs_save:
.next:  mov al, cl
        out dx, al
        inc dx
        in al, dx
        dec dx
        mov [es:bx], al
        inc bx
        inc cl
        cmp cl, ch
        jb .next
        ret

; ---------------------------------------------------------------------------
; The attribute controller has one port, 3C0h, for index and data: a flip-flop says which a
; write is, and reading input status 1 (3DAh or 3BAh) sets it to "index". Bit 5 of the index,
; the palette address source (PAS), gives the palette registers to the host (0) or to the
; display (1); while it is 0 the screen shows only the overscan colour, so whatever selects an
; attribute register sets PAS = 1 again when it is done (Ferraro 10.6.1; B10-3, B10-4).
; attr_index: the flip-flop to "index", then the index AL with PAS = 0 (AL = 00h-14h), so the
;             next 3C0h write is the register's data and 3C1h reads it. Kept: everything.
; attr_get:   AH = the attribute register AL (00h-14h). Leaves PAS = 0. Kept: everything but AH.
; attr_set:   the attribute register AL (00h-14h) = AH. Leaves PAS = 0. Kept: everything.
; attr_done:  PAS = 1, the palette back to the display: the flip-flop to "index", then the
;             index 20h. Kept: everything.
; ---------------------------------------------------------------------------
attr_index:
        push dx
        push ax
        call crtc_port
        add dx, CRTC_TO_STATUS1
        in al, dx
        pop ax
        mov dx, ATTR_PORT
        out dx, al
        pop dx
        ret

attr_get:
        call attr_index
        push dx
        mov dx, ATTR_DATA_READ
        xchg al, ah
        in al, dx
        xchg al, ah
        pop dx
        ret

attr_set:
        call attr_index
        push dx
        mov dx, ATTR_PORT
        xchg al, ah
        out dx, al
        xchg al, ah
        pop dx
        ret

attr_done:
        push ax
        mov al, 0x20
        call attr_index
        pop ax
        ret

; attr_index_put: the attribute index = AL as it is (palette address source included), and the
; flip-flop at "index" again (AH=1Ch puts a saved index back, state/state.inc). Kept: everything.
attr_index_put:
        call attr_index         ; flip-flop to "index", index = AL; the flip-flop is at "data" now
        push ax
        push dx
        call crtc_port
        add dx, CRTC_TO_STATUS1
        in al, dx               ; the flip-flop to "index" (Ferraro 10.6.1)
        pop dx
        pop ax
        ret

; screen_off: SR01 bit 5 (Screen Off; Ferraro 11.13.9) = 1 by read-modify-write, the other SR01
; bits and the sequencer index as found (CONV-9): the screen off, for a DAC block transfer (B10-13,
; decision DAC-BLANK). Out: AL = SR01 bit 5 as found (20h or 00h), for screen_set.
; screen_set: SR01 bit 5 = AL (20h off, 00h on), the rest as screen_off: the end of a DAC block
; transfer, and AH=12h BL=36h. Kept: everything but AX.
screen_off:
        mov al, 0x20
screen_set:
        push bx
        push dx
        mov bl, al              ; BL = the new bit 5
        mov dx, SEQ_INDEX
        in al, dx
        mov bh, al              ; BH = the index as found
        mov al, 0x01
        out dx, al
        inc dx
        in al, dx
        mov ah, al              ; AH = SR01 as found
        and al, 0xDF
        or al, bl
        out dx, al
        dec dx
        mov al, bh
        out dx, al              ; the index as found (CONV-9)
        mov al, ah
        and al, 0x20            ; AL = bit 5 as found
        pop dx
        pop bx
        ret

; s3_unlock: write the keys that open the S3 registers (POST-3; T32/64 11.2.1; CR38, CR39, SR8):
; CR38 = 48h opens CR30-CR3F, CR39 = A5h opens CR40-CR6C, SR08 = 06h opens SR09-SR18.
; Clobbers: AX.
s3_unlock:
        SET_CR 0x38, 0x48
        SET_CR 0x39, 0xA5
        SET_SR 0x08, 0x06
        ret

; s3_open_call: call the routine BX with the S3 registers open (s3_unlock), and put the
; sequencer, graphics and CRTC indexes and the three keys back as found after it (CONV-8,
; CONV-9): a program may be in the middle of its own register accesses when it calls us. The
; CRTC index goes to the CRTC's port after the routine, which may have moved it (MISC bit 0).
; In: BX; DI, DS, ES for the routine. Clobbers: AX, DX and what the routine clobbers.
s3_open_call:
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
        call s3_unlock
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

; s3_open: open the S3 CRTC registers for one call: CR38 = 48h (CR30-CR3F), CR39 = A5h (CR40 and
; up; T32/64 11.2.1). A program may have the keys open or closed, and the CRTC index selected,
; as it likes, so all three come back as found (CONV-8, CONV-9): s3_close puts back what s3_open
; returns. Out: ESI bits 23-16 the CRTC index, bits 15-8 CR39, bits 7-0 CR38, as found.
; Kept: everything but ESI.
s3_open:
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

; ext_old_bank_off: CR35 bits 3-0 and CR51 bits 3-2 = 0. While CR6A bits 5-0 are 0 the chip takes
; the page from these old bank fields instead (T32/64 CR6A; VBE-53, VBE-55), so with them 0 CR6A
; alone gives the page, also page 0 (issue #355). In: the S3 registers open. Clobbers: AX, BL.
ext_old_bank_off:
        MOD_CR 0x35, 0x0F, 0x00
        MOD_CR 0x51, 0x0C, 0x00
        ret

; s3_close: CR38, CR39 and the CRTC index back as s3_open found them. In: ESI from s3_open.
; Kept: everything.
s3_close:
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

; s3_vga_writable: clear the S3 write protections a warm boot may leave set, before any
; standard VGA register is written (POST-35; T32/64 11.2.3 table 11-1): CR33 bits 6, 4, 1 = 0
; (palette, RAMDAC and CR07 writes as on a VGA), CR35 bits 5-4 = 0 (timing registers writable).
; Needs s3_unlock first. Clobbers: AX, BL.
s3_vga_writable:
        MOD_CR 0x33, 0x52, 0x00
        MOD_CR 0x35, 0x30, 0x00
        ret

; vga_enable: the chip's I/O and memory decoders on. 46E8h = 08h first (T32/64 11.1, 14.6). With
; CR65 bit 2 = 1 the setup register is 3C3h instead and the 46E8h write reaches nothing (T32/64
; 14.6, CR65), but CR65 cannot be read while the chip is off, so the sequencer index is the test:
; written 01h, it reads back 01h in bits 4-0 from an awake chip and FFh from no chip at all. Only
; when the test fails is 3C3h = 01h written (video subsystem enabled, Ferraro 3.x), so a board
; that wakes through 46E8h never sees a 3C3h write (project choice: 3C3h may reach a second VGA
; card, spec A open question 3). The data book gives CR65 = 00h at power-on; the DSP-3364P
; (86C764X PnP) comes up with 04h and woke on 3C3h = 01h alone (card run, issue #58).
; The 86c765.vbi image's POST writes 3C3h = 01h after the unlock as well (post_wake, POST-46).
; The sequencer index is kept. Clobbers: AL, DX.
vga_enable:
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

; pci_read: EAX = the configuration dword at register CL (a multiple of 4) of the device BX (bus
; in BH, device/function in BL, the form the system BIOS passes in AX at the ROM's init, PCI 2.3
; 6.3.3.1.2). Mechanism 1: address with bit 31 set to 0CF8h, data at 0CFCh. Leaves 0CF8h
; pointing at the register, so a write to 0CFCh that follows goes to it. Clobbers: EAX, DX.
pci_read:
        movzx eax, bx
        shl eax, 8              ; bus in bits 23-16, device/function in bits 15-8
        mov al, cl
        or eax, 0x80000000      ; the enable bit
        mov dx, PCI_CONFIG_ADDR
        out dx, eax
        mov dx, PCI_CONFIG_DATA
        in eax, dx
        ret
