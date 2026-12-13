; s3-trio64/state/svga.inc - the Super VGA class of VBE 4F04h (CX bit 3, VBE12 6.6): the S3
; registers a mode set writes (s3-trio64/mode/s3regs.inc, s3-trio64/vbe/vesaregs.inc), saved into and
; restored from the S3 block (SVGA_STATE_BYTES in s3-trio64/defs.inc). The function is
; vga/vbe/vbe.inc's, the buffer and the other three classes are vga/state/state.inc's: AH=1Ch saves the
; VGA's registers only, and VBE 1.2 adds this class so that CX = 000Fh saves the whole state but
; video memory (VBE12 6.6).
; Layer: S3 Trio64 family
;
; What is in the block (project choice: VBE 1.2 leaves the contents to the BIOS):
;   the registers of s3_state_regs, a byte each in the list's order: every S3 register the
;     mode sets and POST give a value that may differ between modes, the graphics engine's
;     register lock CR40, the DPMS syncs SR0D and SRA (its bit 7, the 2-MCLK writes, set by
;     POST, s3-trio64/post/s3state.inc) among them (T32/64 sections 15-17)
;   the value the last mode set wrote to the graphics engine's 4AE8h: 01h in a packed or direct
;     colour VESA mode, else 00h (MODE-132, MODE-146), from the mode in 0040:0049h. The data
;     book has 4AE8h read/write (T32/64 18), but no card run has read it back yet, and a wrong
;     value restored could turn on linear addressing or MMIO (bits 4, 5), so the block keeps
;     what this ROM wrote (project choice).
; Not in it: the S3 keys SR08, CR38, CR39 (a save and a restore leave them as found, as every
; call does, CONV-8), the hardware cursor (CR45-CR4F: reading CR45 moves the cursor's stack
; pointer, T32/64 CR45, so the save would change the state; this ROM never uses the cursor),
; the PLL and memory clock registers POST sets once (SR10, SR11, SR14), and the graphics engine's
; drawing registers.
;
; Saving changes nothing: the registers are only read, and the indexes and keys go back as
; found (chip_open_call). The restore writes the list, loads the pixel clock of SR12 and SR13 with
; a pulse of SR15 bit 5 (MODE-121, REG-1: the bit never stays 1), and writes 4AE8h with CR40 bit
; 0 open for the write (MODE-132), then CR40 as saved.
;
; Routines: chip_state_save, chip_state_restore (hooks of vga/hooks.inc), s3_regs_save,
; s3_regs_restore, s3_list_save, s3_list_load.

; chip_state_save / chip_state_restore: the S3 block at ES:DI to / from the registers.
; In: DS = 0040h. Kept: DI. Clobbers: AX, BX, DX, SI.
chip_state_save:
        mov bx, s3_regs_save
        jmp chip_open_call      ; s3-trio64/hw/ext.inc
chip_state_restore:
        mov bx, s3_regs_restore
        jmp chip_open_call

s3_regs_save:
        push di
        call s3_list_save
        push di
        call current_mode_row
        mov al, [cs:di+TM_FLAGS]
        pop di
        and al, TM_VESA | TM_256
        cmp al, TM_VESA | TM_256
        sete [es:di]            ; 4AE8h as chip_mode_ext set it (s3-trio64/mode/s3regs.inc)
        pop di
        ret

s3_regs_restore:
        push di
        call s3_list_load
        mov al, 0x15            ; the clock of SR12, SR13 in (MODE-121, REG-1)
        call sr_get
        or ah, 0x20
        call sr_set
        and ah, ~0x20 & 0xFF
        call sr_set
        mov al, 0x40            ; 4AE8h, written while CR40 bit 0 opens it (MODE-132)
        call cr_get
        push ax
        or ah, 0x01
        call cr_set
        mov dx, S3_ADV_FUNC
        movzx ax, byte [es:di]
        out dx, ax
        pop ax
        call cr_set             ; CR40 as saved
        pop di
        ret

; s3_list_save / s3_list_load: the registers of s3_state_regs into / from the bytes at ES:DI
; on; DI ends after them. Clobbers: AX, DX, SI.
s3_list_save:
        call crtc_port
        mov si, s3_state_regs
.next:  mov al, [cs:si]
        inc si
        cmp al, 0xFF
        je .sr
        out dx, al
        inc dx
        in al, dx
        dec dx
        mov [es:di], al
        inc di
        jmp .next
.sr:    cmp dx, SEQ_INDEX
        je .done
        mov dx, SEQ_INDEX       ; the second list: the sequencer
        jmp .next
.done:  ret

s3_list_load:
        call crtc_port
        mov si, s3_state_regs
.next:  mov al, [cs:si]
        inc si
        cmp al, 0xFF
        je .sr
        mov ah, [es:di]
        inc di
        out dx, ax
        jmp .next
.sr:    cmp dx, SEQ_INDEX
        je .done
        mov dx, SEQ_INDEX
        jmp .next
.done:  ret

section modedata
; The registers of the S3 block: the CRTC's, FFh, the sequencer's, FFh. The write protections
; CR33 and CR35 come last of the CRTC's, so a restore writes them after the registers they could
; guard (T32/64 11.2.3 table 11-1); SR15 after SR12 and SR13, whose clock it loads.
s3_state_regs:
        db 0x31, 0x32, 0x34, 0x3A, 0x3B, 0x3C, 0x40, 0x42, 0x43, 0x50, 0x51, 0x53, 0x54, 0x55
        db 0x58, 0x5D, 0x5E, 0x60, 0x67, 0x69, 0x6A, 0x33, 0x35, 0xFF
        db 0x0A, 0x0B, 0x0D, 0x12, 0x13, 0x15, 0x18, 0xFF
S3_STATE_REGS equ $ - s3_state_regs - 2
section .text
