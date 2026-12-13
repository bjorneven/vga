; vga/hw/regs.inc - access to the VGA registers and to PCI configuration space.
; Layer: generic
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
;   screen_off, screen_set   SR01 bit 5, the screen off and on (B10-13, B12.36-1)
;   pci_read           read a PCI configuration dword (PCI 2.3 3.2.2.3.2, mechanism 1)
; The chip's own registers (its keys, its wake-up) are the family's: s3-trio64/hw/ext.inc. These
; helpers take any register, an extension one too, from a caller in the family.
;
; Background: the CRTC moves between 3B4h and 3D4h with MISC bit 0, so the
; port is read from MISC instead of being assumed (Ferraro 10.2.1); a routine that writes many
; CRTC registers reads it once (reg_table).
;
; Port I/O is the slowest thing the BIOS does: an IN or OUT takes 14 to 16 clocks on a 486 in
; real mode before the bus cycle, which costs more (i486 PRM, instruction timing appendix). So an
; index register is written together with its data by one 16-bit OUT (index in AL, data in AH;
; Ferraro 10.1.2 the index/data pairs, 12.9 an OUT DX,AX example), and the routines that run many
; times per mode set select the port once.

; crtc_port: DX = the CRTC index port, 3D4h when MISC bit 0 = 1, else 3B4h (MISC is 00h at
; power-on, T32/64 14.1 MISC, so before the first mode set the CRTC is at 3B4h). Kept: everything
; but DX.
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
; memory test (mem_size, s3-trio64/post/memsize.inc) and for loading the latches (latch_restore,
; vga/state/hwstate.inc): GR01 = 00h no set/reset, GR03 = 00h no rotate and no logical function, GR05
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
; flip-flop at "index" again (AH=1Ch puts a saved index back, vga/state/state.inc). Kept: everything.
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

; screen_off: SR01 bit 5 (Screen Off; Ferraro 10.3.2, 11.13.9) = 1 by read-modify-write, the
; other SR01 bits and the sequencer index as found (CONV-9): the screen off, for a DAC block
; transfer (B10-13, decision DAC-BLANK). Out: AL = SR01 bit 5 as found (20h or 00h), for
; screen_set.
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
