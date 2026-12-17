; vga/vbe/ddc.inc - INT 10h AX=4F15h, VBE/DDC: the monitor's EDID over DDC2B (VBE-103). In an
; image whose profile has HAS_DDC (86c765.vbi), with the lines the chip's (chip_ddc_open,
; chip_ddc_close, chip_ddc_set, chip_ddc_get; on the Trio64V+ its serial port,
; s3-trio64/765/ddcserial.inc); the others (86c764.vbi) answer as a board without DDC lines
; (vga/vbe/ddcnone.inc).
; Layer: generic
;
; For a newcomer: a DDC2B monitor holds a 128-byte description of itself (the EDID: its name, its
; sizes, the timings it takes) in a small memory on the two DDC lines of the VGA connector, pin 15
; the clock (SCL) and pin 12 the data (SDA) (VBE-103, VGADOC PINOUT.TXT). The lines are an I2C
; bus: the BIOS is the only controller, the monitor answers at the address A0h (write) and A1h
; (read) (VBE-103). Each line is pulled HIGH by a resistor and driven only LOW, so either side can
; hold it down (I2C 3.1.1). A transfer is START
; (SDA falls while SCL is HIGH), bytes of eight bits, most significant first, each followed by an
; acknowledge bit from the receiver (LOW = ACK), then STOP (SDA rises while SCL is HIGH). The
; I2C-bus specification (extract cleanroom-facts/common/cleanroom/primary-extracts/i2c-bus-standard-mode.md)
; 3.1 gives the conditions, 6.1 table 11 the standard-mode times; RBIL INT 10h AX=4F15h the call,
; and RBIL table 00127 the EDID record.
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
; A chip whose lines the family cannot reach (chip_ddc_open, ZF = 0) keeps VBE-84's answers above,
; with no register touched.
;
; Interrupts (VBE-105, VBE-106, owner decision M7-DDC): the one place in the ROM that enables them
; (otherwise VBE-4). With the caller's IF = 1 they are on between the accesses to the lines, so
; the BIOS clock and serial input keep running during the call; the chip turns them off around
; each access of its own (chip_ddc_set, chip_ddc_get) and finds every register a program reads as
; the caller left it (VBE-106, VBE-112). With the caller's IF = 0 they stay off. The IRET gives the
; caller's IF back.
;
; Timing (VBE-104): every wait is at least 12 units of PIT channel 0 (pit_read, vga/hw/timer.inc),
; 6 PIT clocks or more whether channel 0 counts by 1 (mode 2) or by 2 (mode 3, timer.inc
; pit_delay), so 5.0 us or more: past the 4.7 us of tLOW, tSU;STA and tBUF, the 4.0 us of tHIGH,
; tHD;STA and tSU;STO, and the 3.45 us of tVD;DAT (I2C 6.1 table 11). The
; clock runs below 100 kHz on any CPU, and no wait depends on IRQ 0 or the BIOS tick (CONV-5). A
; wait ends after a bounded number of PIT reads, a stopped counter included (CONV-5). A clock a
; device holds LOW (clock stretching) is waited for 400 waits, 2 ms or more, then the transfer
; fails; before each read a data line held LOW gets up to nine clock pulses and a STOP (bus clear,
; I2C 3.1.16). The read of 128 bytes takes a few tens of milliseconds.
;
; State: the chip's registers as found on return (chip_ddc_close, VBE-113).
;
; Routines: vbe_ddc (the call), ddc_probe and edid_read (the two transfers), bus_free, i2c_start,
; i2c_stop, i2c_put, i2c_get (the bus), scl_lo, scl_hi, sda_lo, sda_hi, ddc_lines (the lines),
; ddc_wait.

DDC_READ        equ 0x01        ; BL=01h, read EDID; 00h capabilities, 02h and up refused
DDC_CAPS        equ 0x0102      ; BX for BL=00h: BH = 1 second a block, BL bit 1 DDC2 (VBE-101)
DDC_TRIES       equ 3           ; reads of a block before the call fails (VBE-102)
EDID_WRITE      equ 0xA0        ; the EDID device's address, write (VBE-103)
EDID_READ       equ 0xA1        ;   read
EDID_SIZE       equ 128         ; block 0 (RBIL table 00127)
DDC_UNITS       equ 12          ; PIT units in a wait: 5.0 us or more (header)
DDC_WAIT_READS  equ 1000        ; the bound on PIT reads in a wait (CONV-5)
DDC_STRETCH     equ 400         ; waits for a clock held LOW: 2 ms or more (VBE-104)

; The call's locals, below the caller frame (int10_return drops them): the lines as last set, then
; the chip's, DDC_CHIP_LOCALS bytes from DDC_CHIP down (s3-trio64/765/ddcserial.inc).
DDC_LINES       equ -1          ; the lines as last set: DDC_SCL, DDC_SDA (1: released); -2 free
DDC_CHIP        equ -2          ; the chip's locals below here (a family value: DDC_CHIP_LOCALS)
DDC_LOCALS      equ 2 + DDC_CHIP_LOCALS
DDC_SCL         equ 0x01        ; the clock line, in DDC_LINES and in chip_ddc_set's and _get's AL
DDC_SDA         equ 0x02        ; the data line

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
        call chip_ddc_open
        jnz .none                       ; no DDC lines this ROM reaches (VBE-84)
        mov byte [bp+DDC_LINES], DDC_SCL | DDC_SDA      ; both released
        cmp byte [bp+CALLER_BL], 0
        jne .read
        xor bx, bx                      ; no DDC level (VBE-84, VBE-112)
        call ddc_probe
        jc .caps
        mov bx, DDC_CAPS                ; a device at A0h: DDC2 (VBE-101)
.caps:  call chip_ddc_close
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
        call chip_ddc_close
        popf
        jc vbe_fail
        jmp vbe_ok
.none:  cmp byte [bp+CALLER_BL], 0
        jne vbe_fail                    ; BL=01h: no EDID, nothing written (VBE-84)
        mov word [bp+CALLER_BX], 0      ; BL=00h: no DDC1 or DDC2, BH = 0 seconds (VBE-84)
        jmp vbe_ok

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
; flags; the lines as last set are [bp+DDC_LINES]. CF = 1 after a clock held LOW for 2 ms.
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
.look:  call chip_ddc_get
        test al, DDC_SDA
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
        call chip_ddc_get
        mov ah, al
        call scl_lo
        test ah, DDC_SDA              ; CF = 0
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
.bit:   call ddc_wait                   ; tLOW, and the device's bit valid (tVD;DAT)
        call scl_hi
        jc .x
        call ddc_wait                   ; tHIGH
        call chip_ddc_get
        and al, DDC_SDA
        add al, 0x100 - DDC_SDA       ; CF = 1 when SDA was HIGH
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
; The lines: each routine below changes one line in DDC_LINES and sets both through the chip
; (chip_ddc_set: one access, VBE-105); all keep every register but the flags and AL. scl_hi waits
; for the clock to read HIGH (a device may hold it LOW: clock stretching, I2C 3.1.9) and sets CF
; after DDC_STRETCH waits.
; ---------------------------------------------------------------------------
scl_lo: mov al, [bp+DDC_LINES]
        and al, ~DDC_SCL
        jmp ddc_lines
sda_lo: mov al, [bp+DDC_LINES]
        and al, ~DDC_SDA
        jmp ddc_lines
sda_hi: mov al, [bp+DDC_LINES]
        or al, DDC_SDA
        jmp ddc_lines
scl_hi: mov al, [bp+DDC_LINES]
        or al, DDC_SCL
        call ddc_lines
        push cx
        mov cx, DDC_STRETCH
.look:  call chip_ddc_get
        test al, DDC_SCL                ; CF = 0
        jnz .x
        call ddc_wait
        dec cx
        jnz .look
        stc
.x:     pop cx
        ret
ddc_lines:
        mov [bp+DDC_LINES], al
        jmp chip_ddc_set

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
