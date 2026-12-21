; vga/mode/modeset.inc - INT 10h AH=00h (set video mode) for the standard VGA modes 00h-07h and 0Dh-13h,
; and AH=0Fh (get mode).
; Layer: generic
;
; A newcomer's map of a VGA mode set: every standard mode is one 64-byte entry of the video
; parameter table (vga/tables/tables.inc, PT_* in vga/defs.inc): the values of the miscellaneous output
; register and of the sequencer, CRT controller, attribute controller and graphics controller
; registers, plus the text geometry for the BIOS data area. Setting a mode is writing those
; registers in a safe order (screen off, sequencer held in reset around MISC), loading the colour
; palette (DAC) and, in a text mode, the font into plane 2, clearing the screen, and filling the
; BIOS data area. Last come the optional tables a program may have installed through 0040:00A8h:
; the dynamic save area gets a copy of the palette registers, and font and palette overrides that
; list the mode replace the defaults (Ferraro 9.2.2; RBIL MEM 0040:00A8h).
; Reading: Ferraro 11.2.1 (AH=00h) and chapter 10 (the registers, one section each); chapter 6
; (text modes: 6.4 display memory and planes, 6.5 the text modes, 6.7 fonts); chapter 7 (graphics
; modes: 7.4.10-7.4.14 the planar modes, four planes behind A0000h, 8 pixels a byte); RBIL INT
; 10/AH=00h; IBM section 2, "Interrupt 10H - Video" (page 2-10 on, AH=00h and AH=0Fh).
; A chip adds its own registers, which its family's steps put back to VGA values or set for a
; VESA mode (the hooks chip_mode_prepare and chip_mode_ext; on the S3 Trio64 T32/64 12.1 "VGA
; Compatibility", spec B "Return to a standard VGA mode", s3-trio64/mode/s3regs.inc).
;
; The same mode set also sets the VESA modes (4F02h, or AH=00h with the ROM's own numbers 40h-56h
; and 6Ah; spec B, spec C VBE-44/VBE-45, vesaparm.py): the standard registers of each are one
; entry in the parameter table's layout (vga/vbe/vesamodes.inc), its chip registers the family's
; (chip_mode_ext), and the clear of a graphics one covers all of video memory (chip_clear_vram).
;
; The rules: bios-rules B00-n (AH=00h), MODE-1 to MODE-16, TAB-13 to TAB-15; spec B MODE-104 to
; MODE-149 for the chip's registers, the VESA modes' timings and the order of the programming.
;
; Every standard graphics mode (MODE-1): the CGA modes 04h-06h, the EGA and VGA planar modes
; 0Dh-12h and the 256-colour mode 13h. AH=00h programs their parameter table entry, palette, INT
; 43h font, video memory and BIOS data area as the B00 rules say; the text calls draw in all of
; them (vga/gfx/gfx.inc), and AH=0Ch/0Dh set and read their pixels (vga/gfx/pixel.inc).

; The files of a mode set (src/rom/vga/mode/), in its order: this one (i10_set_mode, set_mode,
; program_mode, the outline; mode_entry, the parameter table entry; override_get, override2_get,
; the optional tables of 0040:00A8h; i10_get_mode, AH=0Fh), vgaregs.inc (the standard registers
; from the entry), clear.inc (video memory) and bda.inc (the BIOS data); the chip's registers are
; its family's (s3-trio64/mode/s3regs.inc). The palette steps are in vga/palette/modepal.inc, the font steps in vga/font/fontload.inc, the
; modes and their memory models in vga/mode/modes.inc (std_modes).
;
; Speed: a mode set is mostly port writes, the slowest thing the BIOS does (vga/hw/regs.inc), so the
; register blocks go out as one 16-bit OUT per register (index and data together) and the
; register tables select the CRTC port once (reg_table). Everything else runs once per mode set and is
; written plainly.

; ---------------------------------------------------------------------------
; AH=00h: set mode AL (bits 6-0); AL bit 7 = 1 keeps video memory (B00-1, B00-4). 49h sets 101h
; as 40h does (mode_row, S3M-2).
; ---------------------------------------------------------------------------
i10_set_mode:
        mov al, [bp+CALLER_AL]
        and al, 0x7F
        call mode_row
        jc int10_return         ; not a mode of std_modes: nothing changes, AX included (B00-23)
        test byte [cs:di+TM_FLAGS], TM_VESA
        jz .set
        call vesa_fits          ; a VESA mode whose picture does not fit: returns as it came, as
        jc int10_return         ;   4F02h refuses it (spec C VBE-12; project choice for AH=00h)
.set:   mov ah, [bp+CALLER_AL]
        and ah, VIDEO_CTL_KEEP_MEM
        or al, ah               ; AL = the mode's own number (mode_row), the caller's bit 7
        call set_mode
        jmp int10_return

; ---------------------------------------------------------------------------
; AH=0Fh (B0F-1, B0F-2; Ferraro 11.9.4): AL = the mode (0040:0049h) with bit 7 from 0040:0087h
; bit 7 (the last mode set kept memory), AH = columns, BH = the active page.
; ---------------------------------------------------------------------------
i10_get_mode:
        mov al, [BDA_VIDEO_CTL]
        and al, VIDEO_CTL_KEEP_MEM
        or al, [BDA_MODE]
        mov ah, [BDA_COLUMNS]
        mov [bp+CALLER_AX], ax
        mov al, [BDA_ACTIVE_PAGE]
        mov [bp+CALLER_BH], al
        jmp int10_return

; ---------------------------------------------------------------------------
; set_mode: set a mode of std_modes or vesa_modes (mode_row). In: AL = the mode, bit 7 = keep
; video memory; DS = 0040h. The index registers and the chip's locks come back as found (CONV-8,
; CONV-9; through chip_open_call): a program may be in the middle of its own register accesses
; when it calls us.
; Clobbers: EAX, EBX, ECX, EDX, ESI, EDI, ES, FS.
; ---------------------------------------------------------------------------
set_mode:
        mov bl, al
        and al, 0x7F
        mov [BDA_MODE], al      ; the mode (BDA-2; a VESA mode's 7-bit number, VBE-45, S3M-1); from
                                ;   here on the row is found through it
        and byte [BDA_VIDEO_CTL], ~VIDEO_CTL_KEEP_MEM & 0xFF
        and bl, VIDEO_CTL_KEEP_MEM
        or [BDA_VIDEO_CTL], bl  ; 0087h bit 7 = this mode set keeps memory (B00-4)
        mov bx, program_mode
        jmp chip_open_call      ; the extension registers open around it (vga/hooks.inc)

; program_mode: the mode set proper, in the order spec B and the B00 rules require.
; In: DS = 0040h, 0040:0049h = the mode. Clobbers: EAX, EBX, ECX, EDX, ESI, EDI, ES, FS.
; The chip's registers are open (chip_open_call, MODE-139).
program_mode:
        call chip_std_unlock    ; POST-35
        MOD_SR 0x01, 0x00, 0x20 ; screen off (SR01 bit 5) until the end (MODE-140)
        call chip_mode_prepare  ; the chip's steps before MISC: its engine (issue #220), a VESA
                                ;   mode's pixel clock (MODE-121)
        call mode_entry         ; ES:SI = the parameter table entry
        call load_seq_misc      ; MISC and the sequencer (MODE-141, B00-8)
        call load_crtc          ; CR00-CR18
        call chip_mode_ext      ; the chip's registers of the mode, a VESA mode's clock
        call load_attr          ; AR00-AR14 (B00-7, B00-9, B00-10)
        call save_area_fill     ; their copy in the dynamic save area (B00-12; vga/palette/modepal.inc)
        call load_palette       ; the DAC (B00-10, B00-11; vga/palette/modepal.inc)
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_GRAPHICS
        jnz .regs               ; text modes only (B00-14); graphics modes use INT 43h (B00-16)
        call font_load          ; plane 2: the font (B00-14; vga/font/fontload.inc)
.regs:  call load_seq          ; SR02-04 and GR00-08 from the entry: font_load changed them
        call load_gc
        call attr_done          ; video on: palette address source (AR index bit 5) = 1 (B00-8),
                                ;   after a read of input status 1, so the 20h lands as the index
                                ;   whatever moved the flip-flop since load_attr (B00-9; issue #148)
        test byte [BDA_VIDEO_CTL], VIDEO_CTL_KEEP_MEM
        jnz .keep
        call clear_buffer       ; B00-5
.keep:  call mode_bda           ; B00-17 to B00-19
        call font_overrides     ; the character set overrides (B00-15, B00-16; vga/font/fontload.inc)
        call pal_profile        ; the user palette profile (B00-13; vga/palette/modepal.inc)
        mov al, 0x01            ; screen on: SR01 from the entry (B00-8)
        mov ah, [es:si+PT_SEQ]
        call sr_set
        ret

; mode_entry: ES:SI = the parameter table entry of the current mode, read through 0040:00A8h at
; every call so a RAM copy of the tables takes effect (B00-21): the row's entry for the scan
; line choice in 0040:0089h bits 7 and 4 (BDA-16): 01b 400 lines, 10b 200, 00b 350; with bit 4
; set the 400-line entry whatever bit 7 says (project choice: 11b has no meaning in BDA-16, and
; 400 lines is the VGA default). A VESA mode has one entry, in the ROM (its row's VM_PARMS): the
; parameter table holds the standard modes only (TAB-15), so a RAM copy does not change it, and
; the scan line choice does not apply to it (as to every graphics mode, MODE-13; the VESA text
; modes have their own line counts, VBE12 4).
; Clobbers: AX, DI.
mode_entry:
        call current_mode_row
        test byte [cs:di+TM_FLAGS], TM_VESA
        jz .table
        push cs
        pop es
        mov si, [cs:di+VM_PARMS]
        ret
.table: les si, [BDA_SAVE_PTR]  ; ES:SI = the save pointer table (BDA-19)
        les si, [es:si+SPT_PARMS]       ; ES:SI = the parameter table (TAB-16)
        movzx ax, byte [cs:di+TM_ENTRY400]
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_400
        jnz .entry
        movzx ax, byte [cs:di+TM_ENTRY200]
        test byte [BDA_VGA_FLAGS], VGA_FLAGS_200
        jnz .entry
        movzx ax, byte [cs:di+TM_ENTRY350]
.entry: imul ax, ax, PT_ENTRY_SIZE
        add si, ax
        ret

; override_get, override2_get: ES:DI = an optional table of the save pointer table (TAB-16) or of
; the secondary save pointer table (TAB-21), found through 0040:00A8h at every call (B00-21),
; when its pointer is not 0 and its mode list holds the current mode (TAB-25); CF = 1 when not.
; A secondary table whose length word (TAB-21) does not reach the pointer has none (project
; choice: a program's shorter copy). In: BX = the offset of the pointer in its table, CX = the
; offset of the mode list in the table it points to, DS = 0040h. Clobbers: AX.
override2_get:
        les di, [BDA_SAVE_PTR]
        les di, [es:di+SPT_SECONDARY]
        lea ax, [bx+4]
        cmp ax, [es:di+SP2_LENGTH]
        ja override_none
        jmp override_ptr
override_get:
        les di, [BDA_SAVE_PTR]
override_ptr:
        les di, [es:di+bx]
        mov ax, es
        or ax, di
        jz override_none
        push di
        add di, cx
        mov al, [BDA_MODE]
.next:  mov ah, [es:di]
        cmp ah, 0xFF
        je .unlisted
        inc di
        cmp ah, al
        jne .next
        pop di
        clc
        ret
.unlisted:
        pop di
override_none:
        stc
        ret
