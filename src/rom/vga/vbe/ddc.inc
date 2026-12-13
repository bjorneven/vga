; vbe/ddc.inc - INT 10h AX=4F15h, VBE/DDC: the monitor's EDID over DDC2B, on the Trio64V+. In an
; image whose profile has HAS_DDC (86c765.vbi; the lines through the serial port, HAS_DDC_SERIAL);
; the others (86c764.vbi) have vga/vbe/vbe.inc's VBE-84 answers in its place.
; Layer: mixed
;
; For a newcomer: a DDC2B monitor holds a 128-byte description of itself (the EDID: its name, its
; sizes, the timings it takes) in a small memory on the two DDC lines of the VGA connector, pin 15
; the clock (SCL) and pin 12 the data (SDA). The lines are an I2C bus: the BIOS is the only
; controller, the monitor answers at the address A0h (write) and A1h (read). Each line is pulled
; HIGH by a resistor and driven only LOW, so either side can hold it down. A transfer is START
; (SDA falls while SCL is HIGH), bytes of eight bits, most significant first, each followed by an
; acknowledge bit from the receiver (LOW = ACK), then STOP (SDA rises while SCL is HIGH). The
; I2C-bus specification (extract cleanroom-facts/s3/cleanroom/primary-extracts/i2c-bus-standard-mode.md)
; 3.1 gives the conditions, 6.1 table 11 the standard-mode times; RBIL INT 10h AX=4F15h the call,
; and RBIL table 00127 the EDID record.
;
; The Trio64V+ in LPB mode drives the lines from its Serial Port register MMFF20 (V+ 12.6, 22
; MMFF20; extract trio64vplus-serial-port-and-mmio-window.md; VBE-110): bit 4 enables the port,
; bit 0 and bit 1 drive the clock and data pins LOW when 0 and release them when 1, bits 2 and 3
; read the two pins. Both of our V+ boards strap CR6F bit 2 = 1, so MMFF20 has no I/O port there
; and is reached through the Trio64-type MMIO window only: CR53 bits 5-3 = 010b puts the registers
; at A8000h-AFFFFh and MMFF20 at A000:FF20h (V+ 15.3.1, CR53; VBE-111 (a), VBE-125). The STB
; Powergraph 64 wires the pins to the connector directly, the Hercules Terminator 64 through a
; board switch (VBE-115); both read the Dell 2001FP's EDID through MMFF20 (DDCREAD, runs 765_003
; and 765_004) with CR5C bits 1-0 at every value, so the switch needs no General Output Port
; setting there. VBE-114 asks for a board's switch setting only as a board input, and for our
; boards there is none: the Hercules needs none while SR1C bits 1-0 = 00b and SRD bit 0 = 0, as
; POST leaves them, so CR5C and SR1C are not touched (VBE-114, decision DDC-BOARD-1).
;
; What the call does (spec C VBE-100 to VBE-106, VBE-110 to VBE-115, VBE-131; issue #136):
;   BL=00h  capabilities: START, A0h, STOP. A device acknowledges: AX = 004Fh, BX = 0102h (BL bit 1
;           DDC2, bits 0 and 2 = 0: no DDC1, the screen not blanked; BH = 1 second for a block,
;           VBE-101). None, or not a Trio64V+: AX = 004Fh, BX = 0000h (VBE-84, VBE-112).
;   BL=01h  CX = DX = 0000h: block 0 into the 128 bytes at ES:DI (VBE-102, VBE-103): START, A0h,
;           the offset 00h, repeated START, A1h, 128 bytes (ACK after each but the last, NACK),
;           STOP; AX = 004Fh when the 128 bytes sum to 00h. The bytes are written as they come,
;           not checked or changed otherwise. A failed read (a NACK, a clock held LOW, a bad sum)
;           is tried again, three reads in all; then AX = 014Fh. With no device nothing is written
;           at ES:DI; a read that failed past the address may leave part of a block (VBE-102).
;           CX or DX other than 0000h: AX = 014Fh, nothing done.
;   BL=02h-FFh  AX = 014Fh, nothing done (VBE-100).
; The Trio32 and Trio64, on which the image runs as well, have no DDC pins, and none of our
; Trio64 boards wires the General Output and Input Ports to the connector (VBE-116, VBE-119), so
; they keep VBE-84's answers above, with no register touched.
;
; The Trio64V+ is told by ext_chip_match (s3-trio64/post/chip.inc: CR30, CR2E, CR2F bit 6) and taken to be in
; LPB mode without a read of CR6F (VBE-110, decision DDC-LPB-1): on both of our boards a CR6F
; read leaves CR38 = CR39 = 10h until the next POST (issue #267; VBE-113, decision LOCK-READ),
; and no project V+ runs in Trio64-compatible mode (VBE-119). On such a chip there is no MMFF20,
; so nothing acknowledges and the answers are VBE-84's again.
;
; Interrupts (VBE-105, VBE-106, owner decision M7-DDC): the one place in the ROM that enables them
; (otherwise VBE-4). With the caller's IF = 1 they are on between the accesses to MMFF20, so the
; BIOS clock and serial input keep running during the call; each access turns them off around
; itself only: CR39 opened, the MMIO window opened, one byte read or written at A000:FF20h, the
; window and CR39 put back as found (VBE-112). So an interrupt handler never meets the window over
; video memory, and finds every register a program reads as the caller left it but SR0D (below)
; and the index registers. With the caller's IF = 0 they stay off. The IRET gives the caller's
; IF back.
;
; Timing (VBE-104): every wait is at least 12 units of PIT channel 0 (pit_read, vga/hw/timer.inc),
; 6 PIT clocks or more whether channel 0 counts by 1 (mode 2) or by 2 (mode 3), so 5.0 us or more:
; past the 4.7 us of tLOW, tSU;STA and tBUF, and the 4.0 us of tHIGH, tHD;STA and tSU;STO. The
; clock runs below 100 kHz on any CPU, and no wait depends on IRQ 0 or the BIOS tick (CONV-5). A
; wait ends after a bounded number of PIT reads, a stopped counter included (CONV-6). A clock a
; device holds LOW (clock stretching) is waited for 400 waits, 2 ms or more, then the transfer
; fails; before each read a data line held LOW gets up to nine clock pulses and a STOP (bus clear,
; I2C 3.1.16). The read of 128 bytes takes a few tens of milliseconds.
;
; State: the feature connector is off for the transfer, SR0D bits 1-0 = 0 (VBE-131, VP-DDC-2: with
; it on, SPCLK could stay HIGH). On return, as found: CR38, CR39, SR08 (each opened only around its
; own accesses), CR53, SR0D, CR6F (never read or written here), CR5C, SR1C and SR09 (not touched),
; MMFF20 bit 4 and its reserved bits 7-5, with both lines released (bits 1-0 = 11b), and the CRTC
; and sequencer indexes (VBE-113).
;
; Routines: vbe_ddc (the call), ddc_open and ddc_close (the state around it), ddc_probe and
; edid_read (the two transfers), bus_free, i2c_start, i2c_stop, i2c_put, i2c_get (the bus), scl_lo,
; scl_hi, sda_lo, sda_hi, sp_write, sp_read, win_open, win_close (the accesses), ddc_wait.

DDC_READ        equ 0x01        ; BL=01h, read EDID; 00h capabilities, 02h and up refused
DDC_CAPS        equ 0x0102      ; BX for BL=00h: BH = 1 second a block, BL bit 1 DDC2 (VBE-101)
DDC_TRIES       equ 3           ; reads of a block before the call fails (VBE-102)
EDID_WRITE      equ 0xA0        ; the EDID device's address, write (VBE-103)
EDID_READ       equ 0xA1        ;   read
EDID_SIZE       equ 128         ; block 0 (RBIL table 00127)
SP_REG          equ 0xFF20      ; MMFF20 in the window at A000h (V+ 15.3.1)
SP_SCL          equ 0x01        ; MMFF20 bit 0 SCW: 0 drives the clock LOW, 1 releases it
SP_SDA          equ 0x02        ;   bit 1 SDW: the same for the data
SP_SCL_IN       equ 0x04        ;   bit 2 SCR: the clock pin as read
SP_SDA_IN       equ 0x08        ;   bit 3 SDR: the data pin as read
SP_ENABLE       equ 0x10        ;   bit 4 SPE: the port on
SP_RESERVED     equ 0xE0        ;   bits 7-5, kept as found (VBE-113)
DDC_UNITS       equ 12          ; PIT units in a wait: 5.0 us or more (header)
DDC_WAIT_READS  equ 1000        ; the bound on PIT reads in a wait
DDC_STRETCH     equ 400         ; waits for a clock held LOW: 2 ms or more (VBE-104)

; The call's locals, below the caller frame (int10_return drops them).
DDC_CRTC        equ -2          ; word: the CRTC index port
DDC_CI          equ -3          ; the CRTC index as found
DDC_SI          equ -4          ; the sequencer index as found
DDC_C39         equ -5          ; CR39 as found
DDC_C53         equ -6          ; CR53 as found
DDC_S08         equ -7          ; SR08 as found
DDC_S0D         equ -8          ; SR0D as found
DDC_SP0         equ -9          ; MMFF20 (low byte) as found
DDC_SPV         equ -10         ; MMFF20 as last written
DDC_LOCALS      equ 10

; ---------------------------------------------------------------------------
; 4F15h (RBIL INT 10h AX=4F15h; header). In: BL the subfunction, CX, DX, ES:DI for BL=01h.
; ---------------------------------------------------------------------------
vbe_ddc:
        mov al, [bp+CALLER_BL]
        cmp al, DDC_READ
        ja vbe_fail                     ; BL=02h (VDIF) and up: refused (VBE-100)
        jb .lines
        mov ax, [bp+CALLER_CX]
        or ax, [bp+CALLER_DX]
        jnz vbe_fail                    ; BL=01h: only CX = DX = 0000h, block 0 (VBE-102)
.lines: sub sp, DDC_LOCALS
        call ddc_open
        jnz .none                       ; no DDC lines this ROM reaches (VBE-84)
        cmp byte [bp+CALLER_BL], 0
        jne .read
        xor bx, bx                      ; no DDC level (VBE-84, VBE-112)
        call ddc_probe
        jc .caps
        mov bx, DDC_CAPS                ; a device at A0h: DDC2 (VBE-101)
.caps:  call ddc_close
        mov [bp+CALLER_BX], bx
        jmp vbe_ok
.read:  mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_DI]
        mov cx, DDC_TRIES
.try:   call edid_read
        jnc .done
        dec cx
        jnz .try
.done:  pushf                           ; CF = 1: no read succeeded
        call ddc_close
        popf
        jc vbe_fail
        jmp vbe_ok
.none:  cmp byte [bp+CALLER_BL], 0
        jne vbe_fail                    ; BL=01h: no EDID, nothing written (VBE-84)
        mov word [bp+CALLER_BX], 0      ; BL=00h: no DDC1 or DDC2, BH = 0 seconds (VBE-84)
        jmp vbe_ok

; ddc_open: with interrupts off, keep what the call changes (the indexes, CR39, CR53, SR08, SR0D)
; in the locals, tell the chip (ext_chip_match: CR38 = 48h around it), turn the feature connector off
; (SR0D bits 1-0 = 0, VBE-131; SR08 = 06h around the write), give the caller's IF back
; (VBE-105), then enable MMFF20 with both lines released, its reserved bits as found. Out: ZF = 1
; on a Trio64V+, FS = A000h; ZF = 0 on any other chip, with every register back as found.
; Clobbers: AX, BL, DX.
ddc_open:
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

; ddc_close: both lines released, MMFF20 bit 4 and bits 7-5 as found (VBE-113), then with
; interrupts off SR0D (SR08 = 06h around the write) and the two indexes as found. Clobbers: AX,
; DX.
ddc_close:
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

; ---------------------------------------------------------------------------
; The two transfers (VBE-101, VBE-103). Both keep every register but AX and the flags.
; ---------------------------------------------------------------------------

; ddc_probe: CF = 0 when a device acknowledges A0h: the bus freed, START, A0h, STOP.
ddc_probe:
        call bus_free
        jc .x
        call i2c_start
        jc .stop
        mov al, EDID_WRITE
        call i2c_put
.stop:  pushf                           ; CF = 1: no acknowledge
        call i2c_stop
        popf
.x:     ret

; edid_read: one read of block 0 into the 128 bytes at ES:DI. CF = 0 when all came and their sum
; is 00h modulo 256 (RBIL table 00127, offset 7Fh).
edid_read:
        push bx
        push cx
        push di
        call bus_free
        jc .x
        call i2c_start
        jc .stop
        mov al, EDID_WRITE
        call i2c_put
        jc .stop
        xor al, al                      ; the word offset 00h
        call i2c_put
        jc .stop
        call i2c_start                  ; repeated START
        jc .stop
        mov al, EDID_READ
        call i2c_put
        jc .stop
        xor bl, bl                      ; BL = the sum
        mov cx, EDID_SIZE
.byte:  xor ah, ah                      ; ACK
        cmp cx, 1
        jne .get
        inc ah                          ; the last byte: NACK
.get:   call i2c_get
        jc .stop
        mov [es:di], al                 ; a byte at a time: DI wraps at the segment's end
        inc di
        add bl, al
        dec cx
        jnz .byte
        call i2c_stop
        cmp bl, 1                       ; CF = 1 when the sum is 00h
        cmc
        jmp .x
.stop:  call i2c_stop
        stc
.x:     pop di
        pop cx
        pop bx
        ret

; ---------------------------------------------------------------------------
; The I2C bus (I2C 3.1, VBE-103, VBE-104). Every routine keeps every register but AX and the
; flags; the lines' value written last is [bp+DDC_SPV]. CF = 1 after a clock held LOW for 2 ms.
; ---------------------------------------------------------------------------

; bus_free: both lines released; if SDA reads LOW, up to nine clock pulses until it reads HIGH,
; then a STOP (I2C 3.1.16, VBE-104). CF = 1 when SDA stays LOW.
bus_free:
        push cx
        call sda_hi
        call scl_hi
        jc .x
        call ddc_wait
        mov cx, 10                      ; the first look and nine pulses
.look:  call sp_read
        test al, SP_SDA_IN
        jnz .free
        dec cx
        stc
        jz .x
        call scl_lo
        call ddc_wait
        call scl_hi
        jc .x
        call ddc_wait
        jmp .look
.free:  cmp cx, 10
        je .x                           ; free at once: CF = 0
        call i2c_stop                   ; after the pulses
        clc
.x:     pop cx
        ret

; i2c_start: a START, or a repeated START after a byte: SDA released, SCL released, tSU;STA,
; SDA LOW, tHD;STA, SCL LOW.
i2c_start:
        call sda_hi
        call ddc_wait
        call scl_hi
        jc .x
        call ddc_wait
        call sda_lo
        call ddc_wait
        call scl_lo
        clc
.x:     ret

; i2c_stop: SCL LOW, SDA LOW, SCL released, tSU;STO, SDA released, tBUF. A clock held LOW does
; not stop it: the lines are released all the same.
i2c_stop:
        call scl_lo
        call sda_lo
        call ddc_wait
        call scl_hi
        call ddc_wait
        call sda_hi
        jmp ddc_wait

; i2c_put: the byte AL, most significant bit first, then the receiver's acknowledge. CF = 1 on a
; NACK or a clock held LOW.
i2c_put:
        push cx
        mov ah, al
        mov cx, 8
.bit:   add ah, ah                      ; CF = the next bit
        jc .one
        call sda_lo
        jmp .clk
.one:   call sda_hi
.clk:   call ddc_wait                   ; tLOW, the data set up
        call scl_hi
        jc .x
        call ddc_wait                   ; tHIGH
        call scl_lo
        dec cx
        jnz .bit
        call sda_hi                     ; SDA to the receiver for its acknowledge
        call ddc_wait
        call scl_hi
        jc .x
        call ddc_wait
        call sp_read
        mov ah, al
        call scl_lo
        test ah, SP_SDA_IN              ; CF = 0
        jz .x                           ; LOW: ACK
        stc
.x:     pop cx
        ret

; i2c_get: AL = a byte, most significant bit first, then the acknowledge AH = 0 (ACK) or not 0
; (NACK) sent. CF = 1 on a clock held LOW.
i2c_get:
        push bx
        push cx
        mov bh, ah
        call sda_hi                     ; SDA to the device
        mov cx, 8
.bit:   call ddc_wait                   ; tLOW
        call scl_hi
        jc .x
        call ddc_wait                   ; tHIGH, the bit valid (tVD;DAT)
        call sp_read
        and al, SP_SDA_IN
        add al, 0x100 - SP_SDA_IN       ; CF = 1 when SDA was HIGH
        adc bl, bl                      ; the bit in at the bottom
        call scl_lo
        dec cx
        jnz .bit
        test bh, bh
        jnz .ack                        ; NACK: SDA stays released
        call sda_lo                     ; ACK
.ack:   call ddc_wait
        call scl_hi
        jc .x
        call ddc_wait
        call scl_lo
        call sda_hi
        mov al, bl
        clc
.x:     pop cx
        pop bx
        ret

; ---------------------------------------------------------------------------
; The lines: each routine below is one access to MMFF20 (VBE-105), all keep every register but
; the flags (sp_read, and the four line routines: AL). scl_hi waits for the clock to read HIGH
; (a device may hold it LOW: clock stretching, I2C 3.1.9) and sets CF after DDC_STRETCH waits.
; ---------------------------------------------------------------------------
scl_lo: mov al, [bp+DDC_SPV]
        and al, ~SP_SCL
        jmp sp_write
sda_lo: mov al, [bp+DDC_SPV]
        and al, ~SP_SDA
        jmp sp_write
sda_hi: mov al, [bp+DDC_SPV]
        or al, SP_SDA
        jmp sp_write
scl_hi: mov al, [bp+DDC_SPV]
        or al, SP_SCL
        call sp_write
        push cx
        mov cx, DDC_STRETCH
.look:  call sp_read
        test al, SP_SCL_IN              ; CF = 0
        jnz .x
        call ddc_wait
        dec cx
        jnz .look
        stc
.x:     pop cx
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

; ddc_wait: at least DDC_UNITS units of PIT channel 0 (header). The count goes down; one that went
; up was reloaded, and only the units down to that reload are counted, so a wait is never short
; whatever count the system BIOS chose. Kept: everything but the flags.
ddc_wait:
        push ax
        push bx
        push cx
        push dx
        push si
        mov cx, DDC_UNITS
        call pit_read
        mov bx, ax                      ; BX = the last count
        mov si, DDC_WAIT_READS
.next:  call pit_read
        mov dx, bx
        sub dx, ax                      ; DX = the units since the last read
        jae .count
        mov dx, bx                      ; reloaded: at least the units down to 0
.count: mov bx, ax
        sub cx, dx
        jbe .x
        dec si
        jnz .next
.x:     pop si
        pop dx
        pop cx
        pop bx
        pop ax
        ret
