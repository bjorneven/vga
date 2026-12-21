; s3-trio64/765/ddcserial.inc - the DDC lines of VBE/DDC (vga/vbe/ddc.inc) through the Trio64V+'s
; serial port MMFF20, in an image whose profile has HAS_DDC_SERIAL (86c765.vbi).
; Layer: 86C765
;
; The Trio64V+ in LPB mode drives the lines from its Serial Port register MMFF20 (V+ 12.6, 22
; MMFF20; extract trio64vplus-serial-port-and-mmio-window.md; VBE-110): bit 4 enables the port,
; bit 0 and bit 1 drive the clock and data pins LOW when 0 and release them when 1, bits 2 and 3
; read the two pins. Both of our V+ boards strap CR6F bit 2 = 1 (VBE-111's black-box
; observation), so MMFF20 has no I/O port there
; and is reached through the Trio64-type MMIO window only: CR53 bits 5-3 = 010b puts the registers
; at A8000h-AFFFFh and MMFF20 at A000:FF20h (V+ 15.3.1, CR53; VBE-111 (a), VBE-125). The STB
; Powergraph 64 wires the pins to the connector directly, the Hercules Terminator 64 through a
; board switch (VBE-115); both read the Dell 2001FP's EDID through MMFF20 (DDCREAD, runs 765_003
; and 765_004) with CR5C bits 1-0 at every value, so the switch needs no General Output Port
; setting there. VBE-114 asks for a board's switch setting only as a board input, and for our
; boards there is none: the Hercules needs none while SR1C bits 1-0 = 00b, as POST leaves them, and
; SRD bit 0 = 0, as chip_ddc_open makes it for the transfer (POST leaves 11b in bits 1-0,
; post_fc_lpb), so CR5C and SR1C are not touched (VBE-114, decision DDC-BOARD-1).
;
; The Trio64V+ is told by ext_chip_match (s3-trio64/post/chip.inc: CR30, CR2E, CR2F bit 6) and taken to be in
; LPB mode without a read of CR6F (VBE-110, decision DDC-LPB-1): on both of our boards a CR6F
; read leaves CR38 = CR39 = 10h until the next POST (issue #267; VBE-113, decision LOCK-READ),
; and no project V+ runs in Trio64-compatible mode (VBE-119). On such a chip there is no MMFF20,
; so nothing acknowledges and the answers are VBE-84's again.
;
; Interrupts (VBE-105, VBE-106): each access to MMFF20 turns them off around itself only: CR39
; opened, the MMIO window opened, one byte read or written at A000:FF20h, the window and CR39 put
; back as found (VBE-112). So an interrupt handler never meets the window over video memory, and
; finds every register a program reads as the caller left it but SR0D (below) and the index
; registers.
;
; State: the feature connector is off for the transfer, SR0D bits 1-0 = 0 (VBE-131, VP-DDC-2: with
; it on, SPCLK could stay HIGH). On return, as found: CR38, CR39, SR08 (each opened only around its
; own accesses), CR53, SR0D, CR6F (never read or written here), CR5C, SR1C and SR09 (not touched),
; MMFF20 bit 4 and its reserved bits 7-5, with both lines released (bits 1-0 = 11b), and the CRTC
; and sequencer indexes (VBE-113).
;
; Routines: chip_ddc_open, chip_ddc_close, chip_ddc_set, chip_ddc_get (hooks of vga/hooks.inc);
; sp_write, sp_read, win_open, win_close (the accesses).

SP_REG          equ 0xFF20      ; MMFF20 in the window at A000h (V+ 15.3.1)
SP_SCL          equ 0x01        ; MMFF20 bit 0 SCW: 0 drives the clock LOW, 1 releases it
SP_SDA          equ 0x02        ;   bit 1 SDW: the same for the data
SP_SCL_IN       equ 0x04        ;   bit 2 SCR: the clock pin as read
SP_SDA_IN       equ 0x08        ;   bit 3 SDR: the data pin as read
SP_ENABLE       equ 0x10        ;   bit 4 SPE: the port on
SP_RESERVED     equ 0xE0        ;   bits 7-5, kept as found (VBE-113)

; The chip's locals in the frame of 4F15h, below DDC_CHIP (vga/vbe/ddc.inc).
DDC_CRTC        equ DDC_CHIP - 2    ; word: the CRTC index port
DDC_CI          equ DDC_CHIP - 3    ; the CRTC index as found
DDC_SI          equ DDC_CHIP - 4    ; the sequencer index as found
DDC_C39         equ DDC_CHIP - 5    ; CR39 as found
DDC_C53         equ DDC_CHIP - 6    ; CR53 as found
DDC_S08         equ DDC_CHIP - 7    ; SR08 as found
DDC_S0D         equ DDC_CHIP - 8    ; SR0D as found
DDC_SP0         equ DDC_CHIP - 9    ; MMFF20 (low byte) as found
DDC_SPV         equ DDC_CHIP - 10   ; MMFF20 as last written
DDC_CHIP_LOCALS equ 10              ; a family value of the contract (vga/hooks.inc)

; chip_ddc_open: with interrupts off, keep what the call changes (the indexes, CR39, CR53, SR08, SR0D)
; in the locals, tell the chip (ext_chip_match: CR38 = 48h around it), turn the feature connector off
; (SR0D bits 1-0 = 0, VBE-131; SR08 = 06h around the write), give the caller's IF back
; (VBE-105), then enable MMFF20 with both lines released, its reserved bits as found. Out: ZF = 1
; on a Trio64V+, FS = A000h; ZF = 0 on any other chip, with every register back as found.
; Clobbers: AX, BL, DX.
chip_ddc_open:
        call crtc_port
        mov [bp+DDC_CRTC], dx
        in al, dx
        mov [bp+DDC_CI], al
        mov dx, SEQ_INDEX
        in al, dx
        mov [bp+DDC_SI], al
        mov al, 0x38
        call cr_get
        push ax                         ; CR38 as found
        SET_CR 0x38, 0x48               ; CR2E-CR30 readable (POST-3)
        call ext_chip_match
        pop ax
        pushf                           ; ZF: a Trio64V+
        mov al, 0x38
        call cr_set
        popf
        jnz index_back
        mov al, 0x39
        call cr_get
        mov [bp+DDC_C39], ah
        SET_CR 0x39, 0xA5               ; CR53 readable (T32/64 11.2.1)
        mov al, 0x53
        call cr_get
        mov [bp+DDC_C53], ah
        mov ah, [bp+DDC_C39]
        mov al, 0x39
        call cr_set
        mov al, 0x08
        call sr_get
        mov [bp+DDC_S08], ah
        SET_SR 0x08, 0x06               ; SR0D writable (T32/64 11.2.1)
        mov al, 0x0D
        call sr_get
        mov [bp+DDC_S0D], ah
        test ah, 0x03
        jz .lock
        MOD_SR 0x0D, 0x03, 0x00         ; the feature connector off (VBE-131)
.lock:  mov ah, [bp+DDC_S08]
        mov al, 0x08
        call sr_set
        push word 0xA000
        pop fs
        test word [bp+CALLER_FLAGS], CALLER_IF
        jz .port
        sti                             ; on between the accesses (VBE-105)
.port:  call sp_read
        mov [bp+DDC_SP0], al
        and al, SP_RESERVED
        or al, SP_ENABLE | SP_SDA | SP_SCL
        call sp_write                   ; the port on, both lines released
        cmp al, al                      ; ZF = 1
        ret

; chip_ddc_close: both lines released, MMFF20 bit 4 and bits 7-5 as found (VBE-113), then with
; interrupts off SR0D (SR08 = 06h around the write) and the two indexes as found. Clobbers: AX,
; DX.
chip_ddc_close:
        mov al, [bp+DDC_SP0]
        or al, SP_SDA | SP_SCL
        call sp_write
        cli
        test byte [bp+DDC_S0D], 0x03
        jz index_back                   ; SR0D not changed
        SET_SR 0x08, 0x06
        mov ah, [bp+DDC_S0D]
        mov al, 0x0D
        call sr_set
        mov ah, [bp+DDC_S08]
        mov al, 0x08
        call sr_set
index_back:                             ; the CRTC and sequencer indexes as found (VBE-5)
        mov dx, [bp+DDC_CRTC]
        mov al, [bp+DDC_CI]
        out dx, al
        mov dx, SEQ_INDEX
        mov al, [bp+DDC_SI]
        out dx, al
        ret                             ; keeps ZF from the jnz/jz that came here

; chip_ddc_set: the lines from AL (DDC_SCL, DDC_SDA: 1 released, 0 driven LOW) into MMFF20 bits
; 0 and 1, its other bits as last written. chip_ddc_get: AL = the pins as read, MMFF20 bits 2 and 3
; as DDC_SCL and DDC_SDA. One access to MMFF20 each (VBE-105). Kept: everything but AL and the
; flags.
chip_ddc_set:
        push ax
        mov ah, [bp+DDC_SPV]
        and ah, ~(SP_SCL | SP_SDA)
        or al, ah
        call sp_write
        pop ax
        ret
chip_ddc_get:
        call sp_read
        shr al, 2
        and al, DDC_SCL | DDC_SDA
        ret

; sp_write: MMFF20 (its low byte) = AL. sp_read: AL = MMFF20 (its low byte).
sp_write:
        mov [bp+DDC_SPV], al
        call win_open
        mov [fs:SP_REG], al
        jmp win_close
sp_read:
        call win_open
        mov al, [fs:SP_REG]
        jmp win_close

; win_open: interrupts off, CR39 = A5h, CR53 bits 5-3 = 010b (the registers at A8000h-AFFFFh,
; VBE-111 (a)), its other bits as found. win_close: CR53 and CR39 as found, interrupts as the
; caller had them (VBE-112). The index stays at 39h: an index needs no restore until the call
; returns (VBE-106). Both keep every register but the flags.
win_open:
        cli
        push ax
        push dx
        mov dx, [bp+DDC_CRTC]
        mov ax, 0xA539
        out dx, ax
        mov ah, [bp+DDC_C53]
        and ah, ~0x38
        or ah, 0x10
        mov al, 0x53
        out dx, ax
        pop dx
        pop ax
        ret
win_close:
        push ax
        push dx
        mov dx, [bp+DDC_CRTC]
        mov ah, [bp+DDC_C53]
        mov al, 0x53
        out dx, ax
        mov ah, [bp+DDC_C39]
        mov al, 0x39
        out dx, ax
        pop dx
        pop ax
        test word [bp+CALLER_FLAGS], CALLER_IF
        jz .x
        sti
.x:     ret
