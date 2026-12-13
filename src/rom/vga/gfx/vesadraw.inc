; vga/gfx/vesadraw.inc - the drawing of the VESA packed and direct colour modes (vga/gfx/vesa.inc holds the
; INT 10h functions and their rules): the colours, a character cell drawn and read, the address of
; a pixel, the bank.
; Layer: generic
;
; Background: these modes put 1, 2 or 4 bytes a pixel in a line of video memory (the enhanced
; mapping, MODE-127), and the CPU sees 64 KB of it at a time at A0000h, the bank the chip's
; (chip_bank; VBE-53). A pixel's bytes never cross a bank (64 KB is a multiple of 4), nor do a
; cell line's dwords: a cell line starts at a multiple of 8 bytes (4F06h counts lines in 8 bytes,
; VBE-61: the bytes rounded up to a multiple of 8; a cell column is 8, 16 or 32 bytes). A line
; of a cell can cross a bank between two pixels, where the bank is set again.
; Reading: VBE12 5 (CPU video memory windows), 6.3 (the ModeInfoBlock, its direct colour
; fields); T32/64 CR31, CR6A.
;
; All routines here use the locals of vga/gfx/vesa.inc (vesa_begin) and run with DS = 0040h and
; ES = A000h.
;
; Routines: vesa_colours, vesa_pixel, vesa_spread, direct_colour, vesa_cell, vesa_char,
; vesa_pattern, vesa_pixel_at, vesa_at, vesa_next, vesa_bank.

; ---------------------------------------------------------------------------
; vesa_colours: DV_BG = the pixel of DAC entry AH, the background; DV_FG = that of entry AL xor
; DV_BG, so that a glyph bit picks one of the two with AND and XOR (vesa_char).
; vesa_colour0: the same on pixel 0 (black in every mode), the background of AH=0Eh and 13h.
; Both kept: everything but EBX.
; vesa_pixel: EBX = the pixel of DAC entry AL: AL at 8 bits a pixel, else direct_colour.
; Kept: everything but EBX.
; vesa_spread: EBX = the pixel in EBX in every place of a dword: four times at 8 bits a pixel,
; twice at 15 and 16. Kept: everything but EBX.
; ---------------------------------------------------------------------------
vesa_colours:
        push ax
        mov al, ah
        call vesa_pixel
        pop ax
        jmp vesa_fg
vesa_colour0:
        xor ebx, ebx
vesa_fg:
        mov [bp+DV_BG], ebx
        call vesa_pixel
        xor ebx, [bp+DV_BG]
        mov [bp+DV_FG], ebx
        ret

vesa_pixel:
        movzx ebx, al
        cmp byte [bp+DV_WIDE], 0
        jl .done                ; 8 bits: the entry is the pixel
        push eax
        push cx
        push dx
        push si
        push di
        push ax
        call vbe_geometry       ; SI = the ModeInfoBlock head
        pop ax
        call direct_colour
        pop di
        pop si
        pop dx
        pop cx
        pop eax
.done:  ret

vesa_spread:
        cmp byte [bp+DV_WIDE], 0
        jg .done                ; 32 bits: one pixel a dword
        jz .word
        mov bh, bl
.word:  push bx
        shl ebx, 16
        pop bx
.done:  ret

; ---------------------------------------------------------------------------
; direct_colour: EBX = the pixel of DAC entry AL in the current direct colour mode. The DAC holds
; 6 bits of red, green and blue (VBE-24); each is read (3C7h, then three reads of 3C9h, Ferraro
; 10.7.2), widened to 8 bits with its top bits repeated below (3Fh is FFh, 00h stays 00h: project
; choice, so white stays white at every mask size), its top MaskSize bits put at its
; FieldPosition (VBE12 6.3: RedMaskSize at 1Fh to BlueFieldPosition at 24h, in DAC order).
; In: SI = the ModeInfoBlock head (vga/vbe/vesamodes.inc). Clobbers: EAX, CX, DX, SI.
; ---------------------------------------------------------------------------
direct_colour:
        mov dx, DAC_READ_INDEX
        out dx, al
        mov dx, DAC_DATA
        xor ebx, ebx
        add si, 0x1F            ; RedMaskSize, RedFieldPosition, then green, then blue
        mov ch, 3
.part:  in al, dx
        and al, 0x3F
        mov ah, al
        shl al, 2
        shr ah, 4
        or al, ah               ; AL = the 6 bits as 8
        mov cl, 8
        sub cl, [cs:si]
        shr al, cl              ; the top MaskSize bits
        movzx eax, al
        mov cl, [cs:si+1]
        shl eax, cl
        or ebx, eax
        add si, 2
        dec ch
        jnz .part
        ret

; ---------------------------------------------------------------------------
; vesa_cell: EDX = the address in video memory of the top line of the cell at row DH, column DL:
; row x 0040:0085h lines x the bytes of a line + column x the bytes of 8 pixels.
; Clobbers: EAX, EDX.
; ---------------------------------------------------------------------------
vesa_cell:
        movzx eax, dh
        imul ax, [BDA_CHAR_HEIGHT]
        imul eax, [bp+DV_STEP]
        movzx edx, dl
        push cx
        mov cl, [bp+DV_SHIFT]
        shl edx, cl
        pop cx
        add edx, eax
        ret

; ---------------------------------------------------------------------------
; vesa_char: the character AL at the cell of row DH, column DL, its 1 bits in the pixel of the
; colour and its 0 bits in that of the background (vesa_colours). The glyph is 0040:0085h bytes
; at INT 43h (B09-5), bit 7 the leftmost pixel. A pixel is 0 or all ones from the font bit (ADD,
; SBB: no branch per pixel, src/assembly.md), ANDed with DV_FG and XORed with DV_BG. Where a line
; of the cell runs into the next bank, the offset comes back to 0 and the next bank is set.
; Clobbers: EAX, EBX, ECX, EDX, SI, DI, FS.
; ---------------------------------------------------------------------------
vesa_char:
        movzx ax, al
        mul byte [BDA_CHAR_HEIGHT]
        push ds
        push word 0
        pop ds
        lfs si, [VEC_INT43]     ; FS:SI = the font (B09-5)
        pop ds
        add si, ax              ; FS:SI = the glyph
        call vesa_cell          ; EDX = the line's address in video memory
        mov al, [BDA_CHAR_HEIGHT]
        mov [bp+DV_LINES], al
        mov ebx, [bp+DV_FG]
.line:  mov eax, edx
        call vesa_at
        mov cl, [fs:si]         ; CL = the glyph's line, bit 7 the leftmost pixel
        inc si
        mov ch, 8
        cmp byte [bp+DV_WIDE], 0
        jg .px32
        jl .px8
.px16:  add cl, cl              ; CF = the pixel's bit
        sbb eax, eax            ; 0 or all ones (SBB, not SETcc, src/assembly.md)
        and eax, ebx
        xor ax, [bp+DV_BG]
        mov [es:di], ax
        add di, 2
        jz .wrap16              ; the line runs into the next bank
.next16:
        dec ch
        jnz .px16
        jmp .down
.wrap16:
        call vesa_next
        jmp .next16
.px32:  add cl, cl
        sbb eax, eax
        and eax, ebx
        xor eax, [bp+DV_BG]
        mov [es:di], eax
        add di, 4
        jz .wrap32
.next32:
        dec ch
        jnz .px32
        jmp .down
.wrap32:
        call vesa_next
        jmp .next32
.px8:   add cl, cl
        sbb al, al
        and al, bl
        xor al, [bp+DV_BG]
        mov [es:di], al
        inc di
        jz .wrap8
.next8: dec ch
        jnz .px8
        jmp .down
.wrap8: call vesa_next
        jmp .next8
.down:  add edx, [bp+DV_STEP]
        dec byte [bp+DV_LINES]
        jnz .line
        ret

; ---------------------------------------------------------------------------
; vesa_pattern: the cell at row DH, column DL as a pattern at [bp+DV_PATTERN], one byte a line,
; bit 7 the leftmost pixel, a bit 1 for each pixel that is not 0 (B08-5). The pixels are read one
; at a time, each through vesa_at (AH=08h is no hot path). Clobbers: EAX, BL, ECX, EDX, SI, DI.
; ---------------------------------------------------------------------------
vesa_pattern:
        call vesa_cell          ; EDX = the cell's top line
        lea si, [bp+DV_PATTERN]
        mov al, [BDA_CHAR_HEIGHT]
        mov [bp+DV_LINES], al
        mov cl, [bp+DV_SHIFT]
        sub cl, 3               ; CL = log2 of the bytes of a pixel
.line:  push edx
        mov ch, 8
.px:    mov eax, edx
        call vesa_at
        cmp byte [bp+DV_WIDE], 0
        jg .r32
        jl .r8
        cmp word [es:di], 1     ; CF = 1 for a pixel 0 ...
        jmp .bit
.r8:    cmp byte [es:di], 1
        jmp .bit
.r32:   cmp dword [es:di], 1
.bit:   cmc                     ; ... so 1 for a pixel of the character
        adc bl, bl
        mov eax, 1
        shl eax, cl
        add edx, eax            ; the next pixel
        dec ch
        jnz .px
        mov [ss:si], bl
        inc si
        pop edx
        add edx, [bp+DV_STEP]
        dec byte [bp+DV_LINES]
        jnz .line
        ret

; ---------------------------------------------------------------------------
; vesa_pixel_at: EAX = the address in video memory of the caller's pixel, column CX, row DX: DX x
; the bytes of a line + CX x the bytes of a pixel; CF = 1 when it lies past the installed video
; memory (vram_bytes). Clobbers: EBX, CL.
; ---------------------------------------------------------------------------
vesa_pixel_at:
        movzx eax, word [bp+CALLER_DX]
        imul eax, [bp+DV_STEP]
        movzx ebx, word [bp+CALLER_CX]
        mov cl, [bp+DV_SHIFT]
        sub cl, 3
        shl ebx, cl
        add eax, ebx
        push eax
        call vram_bytes
        mov ebx, eax            ; EBX = the installed memory in bytes
        pop eax
        cmp eax, ebx
        cmc                     ; CF = 1 at or past the end
        ret

; ---------------------------------------------------------------------------
; vesa_at: DI = the offset in the window of the address EAX in video memory, its bank set unless
; it is there already (DV_BANK). Kept: everything but DI.
; vesa_next: the bank after the one in the window, where a line of a glyph crosses into it.
; vesa_bank: the bank AL in the window (chip_bank, only on a bank change), and DV_BANK = AL.
; Both kept: everything.
; ---------------------------------------------------------------------------
vesa_at:
        push eax
        mov di, ax
        shr eax, 16
        cmp al, [bp+DV_BANK]
        je .done
        call vesa_bank
.done:  pop eax
        ret

vesa_next:
        push ax
        mov al, [bp+DV_BANK]
        inc al
        call vesa_bank
        pop ax
        ret

vesa_bank:
        mov [bp+DV_BANK], al
        jmp chip_bank
