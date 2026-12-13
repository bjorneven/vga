; vga/hw/timer.inc - waits and the speaker, on the 8254 programmable interval timer (PIT).
; Layer: generic
;
; Routines:
;   pit_read     AX = the PIT channel 0 count (latched read)
;   pit_delay    wait at least CX counts of channel 0 (the DRAM power-up pause, POST-41)
;   wait_pit     wait CX wraps of channel 0 (a short, rough wait: the teletype's BEL)
;   hold         wait CX periods of 54.9 ms, timed on channel 2 (the sign-on hold)
;   beep         the BEL tone (B0E-9)
;
; Why no interrupts: the system BIOS may call an option ROM with interrupts off and no timer
; tick running (PCI 2.3 6.3.3.1 promises no interrupt state), so no wait here depends on IRQ 0
; or the BIOS tick count; every wait reads the PIT counter itself and ends after a bounded
; number of reads even if the counter never moves (CONV-5, CONV-6).
;
; How the PIT is used: channel 0 is the system timer; we only latch and read it (command 00h to
; port 43h), never reprogram it, because its mode and divisor belong to the system BIOS. Channel 2
; drives the speaker; we program it for the tone and for the exact hold, and put the speaker gate
; (port 61h) back as found. The 8254's command word and latch protocol: the PoC notes ("What the
; code relies on": the latch command, the command word to 43h before the count at 42h, port 61h as
; found) and the allowlist's public PC facts (the 8254 PIT, port 61h).

; pit_read: AX = the current count of channel 0 (it counts down). Kept: everything but AX.
pit_read:
        mov al, 0x00            ; counter latch command, channel 0
        out PIT_CMD, al
        in al, PIT_CH0          ; low byte first
        mov ah, al
        in al, PIT_CH0
        xchg al, ah             ; AX = high byte in AH, low byte in AL
        ret

; pit_delay: wait until channel 0 has counted at least CX units. A unit is 1/1193182 s, or half
; of that when channel 0 runs in mode 3 (it then counts by 2), so CX units last at least CX/2
; PIT periods whatever the system BIOS chose. A counter that does not move ends the wait after
; 65536 reads. Clobbers: AX, BX, CX, DX, DI.
pit_delay:
        call pit_read
        mov bx, ax              ; BX = the last count
        xor di, di              ; DI = reads left (65536)
.wait:  call pit_read
        mov dx, bx
        sub dx, ax              ; DX = units since the last read (mod 65536: a wrap is fine)
        mov bx, ax
        sub cx, dx
        jbe .done               ; counted down to (or past) zero
        dec di
        jnz .wait
.done:  ret

; wait_pit: wait CX wraps of channel 0. How long a wrap takes depends on how the system BIOS
; programmed channel 0 (54.9 ms with the count 65536 in mode 2, half that in mode 3, less with a
; smaller count), so this is a rough wait only; hold times exactly. A wrap shows as the count
; going up instead of down; a counter that has stopped also ends a wait, so it cannot hang.
; Clobbers: AX, BX, CX.
wait_pit:
        call pit_read
        mov bx, ax              ; BX = the last count
.next:  call pit_read
        cmp ax, bx
        jb .next                ; still counting down
        mov bx, ax              ; went up (a wrap) or did not move (stopped)
        dec cx
        jnz .next
        ret

; hold: wait CX periods of 54.9 ms (65536 PIT clocks each), measured on channel 2, which is
; programmed here: mode 2 (rate generator) with the count 0 (65536), gate on (port 61h bit 0)
; and speaker data off (bit 1), so the channel counts and nothing is heard. Port 61h is put back
; as found. A counter that never moves ends the hold after about 4 million reads.
; Clobbers: EAX, BX, CX, EDX.
hold:   in al, SPEAKER_PORT
        push ax                 ; the gate and speaker bits as found
        and al, 0xFC            ; gate off while the channel is set up
        out SPEAKER_PORT, al
        mov al, 0xB4            ; channel 2, low then high byte, mode 2, binary
        out PIT_CMD, al
        xor al, al
        out PIT_CH2, al         ; count 0000h = 65536
        out PIT_CH2, al
        in al, SPEAKER_PORT
        and al, 0xFC
        or al, 0x01             ; gate on, speaker off: counting, silent
        out SPEAKER_PORT, al
        mov edx, 0x400000       ; the bound on reads
        call .read
        mov bx, ax              ; BX = the last count
.next:  call .read
        cmp ax, bx              ; not below the last count: the channel wrapped
        mov bx, ax
        jb .bound
        dec cx
        jz .done
.bound: dec edx
        jnz .next
.done:  pop ax
        out SPEAKER_PORT, al
        ret
.read:  mov al, 0x80            ; counter latch command, channel 2
        out PIT_CMD, al
        in al, PIT_CH2
        mov ah, al
        in al, PIT_CH2
        xchg al, ah             ; AX = the count
        ret

; beep: the speaker at 896 Hz for about two channel 0 wraps (about 110 ms with the usual
; 54.9 ms wrap), the speaker bits as found afterwards (B0E-9). Channel 2 gets the command word
; first: it selects channel 2, mode 3 (square wave) and the low-then-high byte order, so the
; count bytes that follow land as meant whatever the system BIOS left in channel 2.
; The tone: B0E-9 prescribes none. 896 Hz (count 1331) is the bell of IBM's PC system BIOS, kept
; by the owner's choice (13 December 2026: IBM may be named and followed, as the IBM mark of the
; header); the IBM reference we hold (IBM) does not give it.
; Clobbers: AX, BX, CX.
BEEP_HZ equ 896

beep:   in al, SPEAKER_PORT
        push ax                 ; the gate and speaker bits as found
        mov al, 0xB6            ; channel 2, low then high byte, mode 3, binary
        out PIT_CMD, al
        mov ax, PIT_HZ / BEEP_HZ
        out PIT_CH2, al
        mov al, ah
        out PIT_CH2, al
        in al, SPEAKER_PORT
        or al, 0x03             ; gate and speaker on
        out SPEAKER_PORT, al
        mov cx, 2
        call wait_pit
        pop ax
        out SPEAKER_PORT, al
        ret
