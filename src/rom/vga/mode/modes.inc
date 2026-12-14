; vga/mode/modes.inc - the standard modes this ROM sets, and what the rest of the ROM asks about the
; current mode: is it text or graphics, where is its video memory, where is a cell in it.
; Layer: generic
;
; Background: a VGA BIOS mode is more than its register values (those are the video parameter
; table, vga/tables/vgaparm.inc). The BIOS must also know the memory model of each mode, because the
; text calls work differently in each (Ferraro chapter 7 "Graphics Processing": 7.4 "Graphics
; Display Modes" and the memory organization of each mode, 7.4.3-7.4.16; 6.4.8 for the text modes):
;   text            two bytes a cell, character then attribute, at B800h (B000h in mode 07h)
;   CGA graphics    2 or 1 bits a pixel, at B800h, the even and odd lines in two halves (04h-06h)
;   planar          four planes behind A0000h, one bit of a pixel's colour in each (0Dh-12h)
;   256-colour      a byte a pixel at A0000h, chain 4 (13h)
; std_modes holds that per mode, so every function asks this one table instead of testing
; mode numbers itself, and a new mode is one row here plus its parameter table entries.
;
; Routines:
;   mode_row, current_mode_row   the std_modes row of a mode, or of the current mode
;   vesa_row, vesa_fits          the vesa_modes row of a VESA number; does its picture fit
;   text_seg                     the text buffer of the current mode, or CF = 1 in graphics
;   gfx_mode, gfx_model          CF = 0 in a graphics mode; the memory model of the current mode
;   caller_page, page_start, cell_offset    text modes: pages and cells in the text buffer
;   gfx_page, gfx_page_mask, gfx_cw, gfx_cell    graphics modes: pages, cells

; ---------------------------------------------------------------------------
; The standard modes (MODE-1 to MODE-5, TAB-15, BDA-10, BDA-11). One 8-byte row per mode number
; 00h-13h, so the row of mode n is at std_modes + 8 n; the numbers 08h-0Ch, which no VGA sets
; (RBIL INT 10/AH=00h: PCjr and reserved modes), have rows whose TM_MODE is FFh. Columns:
; ---------------------------------------------------------------------------
TM_MODE     equ 0               ; the mode number (FFh: not a mode)
TM_ENTRY400 equ 1               ; its parameter table entry at 400 scan lines (TAB-15)
TM_ENTRY350 equ 2               ; its entry at 350 scan lines
TM_ENTRY200 equ 3               ; its entry at 200 scan lines
TM_CGA_MODE equ 4               ; 0040:0065h, the CGA mode select copy (BDA-10 for 00h-07h;
                                ;   0Dh-13h IBM's, VGATEST DSTATE.COL/.MON offset 20h, as
                                ;   src/tools/validate/vgaref.inc carries it)
TM_CGA_PAL  equ 5               ; 0040:0066h, the CGA colour select copy (BDA-11, B0B-8; but 07h
                                ;   and 0Fh take 30h from VGATEST DSTATE.MON offset 21h, where
                                ;   B0B-8 gives DSTATE.COL's 48h and 75h: those two .COL records
                                ;   are not state blocks; issue #389, asked as Q-2026-12-14-2)
TM_FLAGS    equ 6               ; the memory model and the palette, below
TM_STATE    equ 7               ; colours, pages and scan lines for AH=1Bh (vga/info/info.inc), below
TM_ROW      equ 8               ; bytes per row
TM_ROW_SHIFT equ 3              ; log2 TM_ROW
TM_LAST     equ 0x13            ; the highest mode number with a row
TM_MONO     equ 0x01            ; TM_FLAGS: monochrome (07h, 0Fh): CRTC at 3B4h, the mono palette
TM_PLANAR   equ 0x02            ; TM_FLAGS: a planar graphics mode: four planes at A000h
TM_256      equ 0x04            ; TM_FLAGS: mode 13h: a byte a pixel at A000h (chain 4), 256 colours
TM_CGA      equ 0x08            ; TM_FLAGS: a CGA graphics mode (04h-06h): B800h (MODE-2)
TM_CGA_DAC  equ 0x10            ; TM_FLAGS: the CGA palette in the DAC (04h-06h, 0Dh, 0Eh; B00-10)
TM_BANKED   equ 0x20            ; TM_FLAGS: a VESA packed or direct colour mode (100h, 101h, 103h,
                                ;   105h, 107h, 10Dh-117h, with TM_256 and TM_VESA): the text and
                                ;   pixel calls draw through the banked window (vga/gfx/vesa.inc;
                                ;   ModeAttributes D2 = 1, issues #74 and #77)
TM_VESA     equ 0x40            ; TM_FLAGS: a VESA mode (vga/vbe/vbe.inc, vga/vbe/vesamodes.inc): its
                                ;   registers come from its vesa_modes row, not from the video
                                ;   parameter table. With
                                ;   TM_256 a packed or direct colour mode in the S3 enhanced mapping
                                ;   (a byte or more a pixel through the banked 64 KB window), with
                                ;   TM_PLANAR a 16-colour mode on the VGA's planar path, with neither
                                ;   a text mode at B800h. The text and pixel calls draw in the text
                                ;   ones and in those with TM_OUTPUT or TM_BANKED, not in the others
                                ;   (gfx_mode)
TM_OUTPUT   equ 0x80            ; TM_FLAGS: a VESA graphics mode the text and pixel calls draw in, as
                                ;   in a standard mode (gfx_mode; ModeAttributes D2 = 1, VBE12 6.3):
                                ;   102h, VESA's mode 6Ah (VBE12 4), whose 60000 bytes a plane lie in
                                ;   the window's first 64 KB. They draw through the window at A0000h
                                ;   as it is, bank 0 after the mode set (project choice)
TM_GRAPHICS equ TM_PLANAR | TM_256 | TM_CGA
CGA_LINE    equ 80              ; the CGA modes: the bytes of a scan line (Ferraro 7.4.3, 7.4.6)
CGA_ODD     equ 0x2000          ; the CGA modes: the odd scan lines from B800:2000h (Ferraro 7.4.3)
; TM_STATE: the AH=1Bh state block bytes 27h-2Ah of the mode (B1B-7 to B1B-9). Bits 7-4: the
; colours as a power of two (0: monochrome, 0000h); bits 3-2: the scan line code of a graphics
; mode (a text mode's comes from the CRTC, as it has three); bits 1-0: the pages as a power of two.
ST_MONO     equ 0x00            ; 0000h colours: monochrome (B1B-7)
ST_COL2     equ 0x10
ST_COL4     equ 0x20
ST_COL16    equ 0x40
ST_COL256   equ 0x80
ST_200      equ 0x00            ; scan line code 00h: 200 lines (B1B-9)
ST_350      equ 0x04            ; 01h: 350
ST_400      equ 0x08            ; 02h: 400
ST_480      equ 0x0C            ; 03h: 480, and the VESA modes of more lines (project choice: the
                                ;   largest code B1B-9 has)
ST_COL32K   equ 0xF0            ; 2^15 colours, the 15-bit VESA modes; 2^16 and 2^24 do not fit the
                                ;   state block's colour word, whose low 16 bits are 0000h (ST_MONO;
                                ;   project choice)
ST_PAGES1   equ 0x00            ; pages (B1B-8)
ST_PAGES2   equ 0x01
ST_PAGES4   equ 0x02
ST_PAGES8   equ 0x03
; Modes 00h-03h at 200 lines are entries 00h-03h (8x8 cells, Ferraro Table 9.6 with its errata,
; TAB-31; vgaparm.py text200). Mode 07h at 350 lines is entry 07h (720x350, 9x14 cells; vgaparm.py builds it);
; 07h has no 200-line form (MODE-3, B12.30-4); with the 200-line choice it is set at 400 lines
; (project choice: 400 is the VGA default, MODE-3). A
; graphics mode has one entry whatever the scan line choice (MODE-13), so all three columns
; name it: 0Fh and 10h use entries 11h and 12h, those of a VGA with more than 64 KB, and 11h
; uses 1Ah (TAB-15). The CGA copies of the graphics modes are IBM's state block bytes 20h and
; 21h (VGATEST DSTATE.COL/.MON offsets 20h, 21h; src/tools/validate/vgaref.inc carries them;
; 07h and 0Fh: TM_CGA_PAL above, issue #389).
section modedata                ; the mode data sits below the fonts (vga/rom.asm)
std_modes:
        db 0x00, 0x17, 0x13, 0x00, 0x2C, 0x30, 0, ST_COL16 | ST_PAGES8
        db 0x01, 0x17, 0x14, 0x01, 0x28, 0x30, 0, ST_COL16 | ST_PAGES8
        db 0x02, 0x18, 0x15, 0x02, 0x2D, 0x30, 0, ST_COL16 | ST_PAGES8
        db 0x03, 0x18, 0x16, 0x03, 0x29, 0x30, 0, ST_COL16 | ST_PAGES8
        db 0x04, 0x04, 0x04, 0x04, 0x2A, 0x30, TM_CGA | TM_CGA_DAC, ST_COL4 | ST_200 | ST_PAGES1     ; 320x200
        db 0x05, 0x05, 0x05, 0x05, 0x2E, 0x30, TM_CGA | TM_CGA_DAC, ST_COL4 | ST_200 | ST_PAGES1     ; 320x200
        db 0x06, 0x06, 0x06, 0x06, 0x1E, 0x3F, TM_CGA | TM_CGA_DAC, ST_COL2 | ST_200 | ST_PAGES1     ; 640x200
        db 0x07, 0x19, 0x07, 0x19, 0x29, 0x30, TM_MONO, ST_MONO | ST_PAGES8
        times 5 db 0xFF, 0, 0, 0, 0, 0, 0, 0                                            ; 08h-0Ch: none
        db 0x0D, 0x0D, 0x0D, 0x0D, 0x1E, 0x3F, TM_PLANAR | TM_CGA_DAC, ST_COL16 | ST_200 | ST_PAGES8 ; 320x200
        db 0x0E, 0x0E, 0x0E, 0x0E, 0x1E, 0x3F, TM_PLANAR | TM_CGA_DAC, ST_COL16 | ST_200 | ST_PAGES4 ; 640x200
        db 0x0F, 0x11, 0x11, 0x11, 0x29, 0x30, TM_PLANAR | TM_MONO, ST_MONO | ST_350 | ST_PAGES2     ; 640x350
        db 0x10, 0x12, 0x12, 0x12, 0x1E, 0x3F, TM_PLANAR, ST_COL16 | ST_350 | ST_PAGES2              ; 640x350
        db 0x11, 0x1A, 0x1A, 0x1A, 0x1E, 0x3F, TM_PLANAR, ST_COL2 | ST_480 | ST_PAGES1               ; 640x480
        db 0x12, 0x1B, 0x1B, 0x1B, 0x1E, 0x3F, TM_PLANAR, ST_COL16 | ST_480 | ST_PAGES1    ; 640x480
        db 0x13, 0x1C, 0x1C, 0x1C, 0x1E, 0x3F, TM_256, ST_COL256 | ST_200 | ST_PAGES1      ; 320x200
%if $ - std_modes != (TM_LAST + 1) * TM_ROW
%error "std_modes: one row per mode number 00h-13h"
%endif
; The VESA modes (vga/vbe/vbe.inc): one VM_ROW-byte row each in vesa_modes (vga/vbe/vesamodes.inc, generated
; by vesaparm.py), whose first TM_ROW bytes are a row as above, so every routine here takes it as it
; takes a standard mode's: TM_MODE is the ROM's own AH=00h number (40h for 101h, spec C VBE-45,
; decision Q0F; 6Ah for 102h, VBE12 4; 4Bh for 103h, S3M-2; the others 41h-56h, VBE12 3 leaves them
; to the BIOS; vesaparm.py), the
; parameter table columns are 0 (VM_PARMS names the entry), the CGA copies those of 13h in a
; graphics mode and of 03h in a text mode (project choice). Then:
VM_NUMBER   equ 8               ; word: the VESA mode number (VBE12 4)
VM_INFO     equ 10              ; word: its ModeInfoBlock bytes 00h-27h (VBE12 6.3)
VM_PARMS    equ 12              ; word: its parameter table entry (PT_*, vga/defs.inc)
VM_IMAGE    equ 14              ; dword: the bytes of one picture, all planes (0: a text mode)
VM_ROW      equ 18
; The chip's registers of each mode are its family's, a table in the same order (on the S3 Trio64
; ext_modes, s3-trio64/vbe/vesaregs.inc).
AH00_101    equ 0x40            ; 101h's AH=00h number (VBE-45)
section modedata
%include "vga/vbe/vesamodes.inc"
section .text

; mode_row: DI = the row of mode AL in std_modes, or in vesa_modes for the ROM's VESA numbers;
; CF = 1 if this ROM does not set mode AL. AL = AH00_101_ALIAS, the family's second number of 101h
; (on the S3 Trio64 49h, which Pinball Illusions' S3 driver sets 640x480 in 256 colours with,
; S3M-2, S3M-5), becomes 40h, 101h's own: the mode set keeps that in 0040:0049h, so the BIOS
; data, AH=0Fh and 4F03h are as after a set with 40h; no row has the alias (vesaparm.py).
; current_mode_row: the same for the mode in 0040:0049h (DS = 0040h).
; Kept: everything but DI and AL.
current_mode_row:
        mov al, [BDA_MODE]
mode_row:
        cmp al, TM_LAST
        ja .vesa
        movzx di, al
        shl di, TM_ROW_SHIFT
        add di, std_modes
        cmp al, [cs:di+TM_MODE]
        jne .none               ; 08h-0Ch
        clc
        ret
.vesa:  cmp al, AH00_101_ALIAS
        jne .find
        mov al, AH00_101
.find:  mov di, vesa_modes
.row:   cmp al, [cs:di+TM_MODE]
        je .done                ; CF = 0 (equal)
        add di, VM_ROW
        cmp di, vesa_modes + VESA_MODES * VM_ROW
        jb .row
.none:  stc
.done:  ret

; vesa_row: DI = the vesa_modes row of VESA mode BX (bits 8-0 the mode, bits 14-9 0, bit 15
; ignored: VBE12 4, 6.4); CF = 1 when no row has it, so also when a reserved bit 14-9 is set
; (VBE-30, VBE-41: no VESA number has them). The family's alias numbers VESA_ALIAS_101 and
; VESA_ALIAS_103, each 100h above its mode (on the S3 Trio64 0201h and 0203h, S3M-7, owner decision
; S3-2XX), give the rows of 0101h and 0103h, so 4F01h and 4F02h take them as those; 4F03h then
; returns 0101h or 0103h (owner decision S3-2XX-2, Q-2026-12-05-1, spec C open question 17;
; issue #280: no BIOS data or register
; may tell the two sets apart, S3M-7, and MODE-150 keeps the BIOS flag registers out of a mode set).
; Kept: everything but DI.
vesa_row:
        push bx
        and bh, 0x7F
        cmp bx, VESA_ALIAS_101
        je .alias
        cmp bx, VESA_ALIAS_103
        jne .find
.alias: dec bh                  ; the alias, 100h above its mode
.find:  mov di, vesa_modes
.row:   cmp bx, [cs:di+VM_NUMBER]
        je .done                ; CF = 0
        add di, VM_ROW
        cmp di, vesa_modes + VESA_MODES * VM_ROW
        jb .row
        stc
.done:  pop bx
        ret

; vesa_fits: CF = 0 when one picture of the VESA mode of row DI fits the installed memory (spec C
; VBE-11: BytesPerScanLine x YResolution, x 4 planes in a planar mode; a text mode always fits),
; else CF = 1. Any DS. Kept: everything.
vesa_fits:
        push eax
        push edx
        call vram_bytes         ; EAX = the installed memory in bytes
        mov edx, [cs:di+VM_IMAGE]
        cmp eax, edx            ; CF = 1: the memory is smaller than the picture
        pop edx
        pop eax
        ret

; ---------------------------------------------------------------------------
; text_seg: AX = the text buffer of the current mode, B800h, or B000h in a monochrome text mode
; (07h); CF = 1 in a graphics mode (or a mode this ROM does not set). In: DS = 0040h.
; Clobbers: AX.
; ---------------------------------------------------------------------------
text_seg:
        push di
        call current_mode_row
        jc .done
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jnz .graphics
        mov ax, 0xB800
        test byte [cs:di+TM_FLAGS], TM_MONO     ; CF = 0
        jz .done
        mov ax, 0xB000
        jmp .done
.graphics:
        stc
.done:  pop di
        ret

; ---------------------------------------------------------------------------
; gfx_mode:  CF = 0 if the current mode is a graphics mode (the text calls draw in every one:
;            vga/gfx/gfx.inc), else CF = 1; also CF = 1 in a VESA graphics mode (TM_VESA) other than
;            102h (TM_OUTPUT) and the packed and direct colour ones (TM_BANKED, vga/gfx/vesa.inc), that
;            is in 104h, where they draw nothing (ModeAttributes D2 = 0, spec C VBE-31). With
;            CF = 0, DI = the mode's row (the functions test TM_BANKED there).
;            In: DS = 0040h. Kept: everything but AL, DI.
; gfx_model: AL = the TM_FLAGS of the current mode, the memory model; CF = 1 if this ROM does
;            not set the mode (AL = 0 then). In: DS = 0040h. Kept: everything but AL.
; ---------------------------------------------------------------------------
gfx_mode:
        call current_mode_row
        jc .done
        test byte [cs:di+TM_FLAGS], TM_VESA
        jz .std
        test byte [cs:di+TM_FLAGS], TM_OUTPUT | TM_BANKED
        jz .none                ; a VESA mode without BIOS output (ModeAttributes D2 = 0, VBE-31)
.std:   test byte [cs:di+TM_FLAGS], TM_GRAPHICS ; CF = 0
        jnz .done
.none:  stc
.done:  ret

gfx_model:
        push di
        call current_mode_row
        mov al, 0
        jc .done
        mov al, [cs:di+TM_FLAGS]
.done:  pop di
        ret

; ---------------------------------------------------------------------------
; Text modes: a page is a slice of the text buffer 0040:004Ch bytes long, and a cell two bytes,
; row after row (Ferraro 6.4.8 "Determining a Physical Memory Address", 6.4.9).
; caller_page: BX = the caller's BH, the page, 0-7 (eight pages, B02-4). Kept: everything else.
; page_start:  AX = the offset of page BX in the buffer, BX x 0040:004Ch. Kept: everything else.
; cell_offset: DI = AX + 2 x (row DH x columns + column DL): the cell's byte offset in the
;              buffer, AX = the start of its page. The columns are a BIOS data field
;              (0040:004Ah) a program may change, so no shift or LEA chain fits every value: one
;              MUL (13-18 clocks on a 486, i486 PRM) per call, outside every loop.
;              Kept: everything but DI.
; ---------------------------------------------------------------------------
caller_page:
        movzx bx, byte [bp+CALLER_BH]
        and bx, 7
        ret

page_start:
        mov ax, bx
        imul ax, [BDA_PAGE_SIZE]
        ret

cell_offset:
        push ax
        mov al, dh
        mul byte [BDA_COLUMNS]  ; AX = row x columns
        movzx di, dl
        add di, ax
        add di, di              ; two bytes per cell
        pop ax
        add di, ax
        ret

; ---------------------------------------------------------------------------
; Graphics modes: a character cell is 8 pixels wide and 0040:0085h scan lines high (Ferraro
; 7.1.5-7.1.7, 11.7.2; the terms of bios-rules.md "Cursor, pages and character output"):
;   planar (0Dh-12h)  8 pixels a byte, so a cell is 1 byte of each scan line, and a scan line is
;                     the columns (0040:004Ah) in bytes: 40 in 0Dh, 80 in the others
;   256-colour (13h)  a byte a pixel, so a cell is 8 bytes, a scan line 320
;   CGA (04h-06h)     2 bits a pixel in 04h/05h, so a cell is 2 bytes, 1 bit in 06h, 1 byte;
;                     a scan line is 80 bytes; the even lines are at B800:0000h, the odd ones at
;                     B800:2000h (Ferraro 7.4.3, 7.4.4, 7.4.6), so the 8 lines of a text row are 4
;                     lines in each half, and a row is 4 x 80 bytes into each half
; gfx_page: AX = the offset of page BX (0-7) in video memory: BX x 0040:004Ch, the page length,
;           in the modes with more than one page (0Dh, 0Eh, 0Fh, 10h; B09-10, B0C-6, B05-5),
;           the page masked to the pages the mode has; 0 in the modes with one page, where the
;           page selects nothing. In: DS = 0040h. Kept: everything but AX.
; gfx_page_mask: AX = the pages of the current mode less 1 (00h, 01h, 03h or 07h), the mask of a
;           page number (TM_STATE). In: DS = 0040h. Kept: everything but AX.
; gfx_cw:   AX = the bytes a cell is wide in the current mode: 8 in the 256-colour mode, 2 in the
;           4-colour CGA modes, else 1. In: DS = 0040h. Kept: everything but AX.
; gfx_cell: DI = AX + the offset of the top scan line of the cell at row DH, column DL, AX being
;           the start of its page: DH x the bytes of a text row + DL x the bytes a cell is wide.
;           A text row is the columns x the bytes a cell is wide x 0040:0085h scan lines, half of
;           that in a CGA mode, whose cell is in the even half (B800:0000h). In: DS = 0040h.
;           Kept: everything but DI.
; ---------------------------------------------------------------------------
gfx_page:
        call gfx_page_mask
        and ax, bx              ; the page, 0 in a mode with one page
        imul ax, [BDA_PAGE_SIZE]
        ret

gfx_page_mask:
        push cx
        push di
        call current_mode_row
        mov cl, [cs:di+TM_STATE]
        and cl, 0x03            ; the pages as a power of two (TM_STATE)
        mov ax, 1
        shl ax, cl
        dec ax
        pop di
        pop cx
        ret

gfx_cw: push di
        call current_mode_row
        mov ax, 8
        test byte [cs:di+TM_FLAGS], TM_256
        jnz .done
        mov al, 2
        test byte [cs:di+TM_FLAGS], TM_CGA
        jz .one
        test byte [cs:di+TM_STATE], ST_COL4
        jnz .done               ; 04h, 05h
.one:   mov al, 1
.done:  pop di
        ret

gfx_cell:
        push ax                 ; the start of the page
        push cx
        call gfx_cw
        mov cx, ax              ; CX = the bytes a cell is wide
        mov al, [BDA_COLUMNS]
        mul byte [BDA_CHAR_HEIGHT]
        imul ax, cx             ; AX = the bytes of one text row
        push ax
        call gfx_model
        test al, TM_CGA
        pop ax
        jz .row
        shr ax, 1               ; CGA: half the lines in each half of B800h
.row:   movzx di, dh
        imul di, ax
        movzx ax, dl
        imul ax, cx
        add di, ax
        pop cx
        pop ax
        add di, ax
        ret
