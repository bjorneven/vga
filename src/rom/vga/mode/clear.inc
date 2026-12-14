; vga/mode/clear.inc - the clear of video memory at a mode set (B00-5), for every memory model:
; the text buffer, the CGA buffer, the 64 KB of a planar or 256-colour mode (Ferraro 6.4, 7.4), and
; all of video memory in a VESA graphics mode, which the chip's family clears its own way
; (chip_clear_vram). The order of the mode set is in vga/mode/modeset.inc.
; Layer: generic
;
; Routines: clear_buffer.

; clear_buffer: erase video memory as the mode needs (B00-5). A text mode: the buffer's 32 KB to
; blanks 0720h (space, light grey on black), B800:0000-7FFF, or B000:0000-7FFF in mode 07h. A
; CGA graphics mode (04h-06h): B800:0000-7FFF to 00h, pixel value 0. A planar mode: all four
; planes of A000:0000-FFFF to 00h, pixel value 0; the entry's SR02 = 0Fh (every plane), GR05 =
; 00h (write mode 0), GR01 = GR03 = 00h and GR08 = FFh are loaded by now, so each byte written
; goes into the four planes as it is (Ferraro 10.5). Mode 13h: A000:0000-FFFF
; to 00h the same way; with chain 4 (the entry's SR04 = 0Eh) each byte goes to the plane of its
; address bits 1-0, so the 64 KB written are every pixel of the screen and more.
; A VESA graphics mode: all of video memory to 00h (VBE-43: project choice, all M bytes, so the
; pages off the screen are clean too), by the chip (chip_clear_vram: on the S3 Trio64 one graphics
; engine fill, else the CPU through its banks; s3-trio64/mode/clear.inc). A planar one has the
; same registers loaded as the planar standard modes above. REP STOSD for every CPU clear (i486
; PRM: about a dword per clock plus the bus).
; A VESA text mode clears its 32 KB buffer as the standard text modes do: the font is in plane 2
; by now (project choice). The standard modes keep the CPU clear: 32 to 64 KB, where the engine
; gains about a millisecond and in mode 12h was slower: 5 ms against 2 ms (card run with our ROM
; on both 764 cards, the engine test tool ENGPOC, 25 November 2026; issue #72, PR #134).
; Clobbers: EAX, ECX, DI.
clear_buffer:
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_VESA
        jz .std
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jnz .vesa
.std:   push es
        mov cx, 0x8000 / 4      ; 32 KB: the text and CGA buffers
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jz .text
        xor eax, eax            ; pixel value 0
        push word 0xB800
        pop es
        test byte [cs:di+TM_FLAGS], TM_CGA
        jnz .fill
        push word 0xA000        ; planar and 13h: the 64 KB at A0000h
        pop es
        mov cx, 0x10000 / 4
        jmp .fill
.text:  call text_seg
        mov es, ax
        mov eax, 0x07200720     ; blanks
.fill:  xor di, di
        rep stosd
        pop es
        ret
.vesa:  jmp chip_clear_vram     ; all of video memory, the family's way (s3-trio64/mode/clear.inc)
