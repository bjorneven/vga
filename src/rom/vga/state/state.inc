; vga/state/state.inc - INT 10h AH=1Ch (save/restore video state), the state blocks AH=12h BL=35h
; (the display switch, vga/info/alt.inc) keeps in its 128-byte buffer, and the same classes for VBE
; 4F04h (vga/vbe/vbe.inc), which adds a fourth, the chip's registers (the Super VGA state: the hooks
; chip_state_save and chip_state_restore; s3-trio64/state/svga.inc).
; Layer: generic
;
; What it is for: a program that takes the screen over for a while (a TSR, a debugger, a task
; switcher) saves the whole video state into a buffer of its own, sets whatever mode it needs,
; and later puts the old state back as if nothing had happened (Ferraro 11.15.3). CX chooses
; the classes (B1C-1): the hardware (the VGA registers and the latches), the BIOS data, the DAC.
; AX=1C00h tells how big the buffer must be, 1C01h saves, 1C02h restores. The buffer is the
; BIOS's own (B1C-6): the caller keeps it whole and restores with the CX it saved with.
; Reading: Ferraro 11.15.3; RBIL INT 10/AH=1Ch with tables #00048-#00050; for the registers,
; Ferraro chapter 10 (one section each), for the latches Ferraro 10.5 and T32/64 CR22.
;
; The buffer: the classes CX names, each right after the one before, in the order hardware,
; BIOS data, DAC (project choice: no header, the CX of the restore finds the blocks):
;   hardware   HS_BYTES (46h) bytes, RBIL #00049 (B1C-2, B1C-3; HS_* in vga/defs.inc)
;   BIOS data  BS_BYTES (32h) bytes, bda_fields below (B1C-4)
;   DAC        DS_BYTES (304h) bytes, RBIL #00050 (B1C-5; DS_* in vga/defs.inc)
;   Super VGA  SVGA_STATE_BYTES bytes, the family's (1Fh on the S3 Trio64), 4F04h only (CX bit 3,
;              VBE12 6.6; s3-trio64/state/svga.inc)
; The three of AH=1Ch: 37Ch bytes, 14 blocks of 64 (B1C00-1, B1C00-2); all four: 39Bh bytes, 15
; blocks. Every access to the buffer is a
; byte access, so a buffer that runs past offset FFFFh wraps in its segment with no word access
; across the end (assembly.md).
;
; The cases the rules settle (B1C-1 to B1C-5, B1C00-2, answering the AH=1Ch open questions of
; bios-rules.md, section AH=11h-1Ch), and the project choices where they still leave one open
; (the open questions below are that section's):
;   Hardware offset 09h: the miscellaneous output register, not SR00 (B1C-3 allows it; RBIL and
;     VGADOC name SR00). It is offset 09h of a parameter table entry, which the rest of the block
;     follows byte for byte, and the restore puts MISC back with its CRTC address (3B4h/3D4h) and
;     clock (B1C-2). SR00 needs no saving: the restore leaves the sequencer running (03h), as
;     every mode does (B00-8: "the sequencer runs (SR00=03h)").
;   The attribute index (bios-rules open question 26 (AH=11h-1Ch)) is saved and restored with
;     its palette address source bit (project choice); the index/data flip-flop is left at
;     "index", as every call here leaves it (B10-4).
;   BIOS data (B1C-4): not RBIL's 96 bytes from 0040:0049h as they are. That range holds the
;     timer count (006Ch), the keyboard buffer pointers (0080h-0083h) and the disk status bytes
;     too, and putting old values back into them would stop the clock and lose keys. Kept
;     instead: the video fields 0049h-0066h, 0084h-008Ah, the save pointer 00A8h, the equipment
;     word's video bits (0010h bits 5-4: the mode set writes them, B00-19, BDA-1; B1C-4 names
;     them) and the font pointers INT 1Fh and INT 43h (TAB-11, B1C-4; the mode set writes
;     INT 43h, B00-16).
;   DAC (B1C-5): the restore leaves the DAC in the saved mode with the saved pixel address; a
;     triple the caller had half read or written starts again at red. In read mode, which entry
;     the next read gives is open (bios-rules open question 29 (AH=11h-1Ch)); this gives the
;     saved address.
;   CX (B1C-1): only bits 0-2 count; the reserved bits 3-15 are ignored (B1C-1 allows it; bit 3,
;     the Super VGA class, is 4F04h's alone: AH=1Ch keeps the VGA's buffer, VBE12 6.6 notes). With
;     none of bits 0-2 set, AX=1C00h returns BX = 0 (B1C-1 leaves it open, project choice) and
;     AX=1C01h, 1C02h touch nothing; all return AL = 1Ch.
;   The sizes (B1C00-2): no fixed BX is required; each class is as long as its layout.
;   Saving changes nothing (bios-rules open question 27 (AH=11h-1Ch), B1C-7): every index
;     register and the DAC state are put back.
;   The latches are read through CR22 (T32/64 CR22) without a memory read; the restore loads
;     them with a read of A000:FFFFh in planar mode and puts the four bytes there back
;     (bios-rules open question 27 (AH=11h-1Ch)).
;   The chip's registers are not saved: the classes are the VGA's (B1C-2). A state saved in a VGA
;     mode restores in any VGA mode, as each VGA mode set puts the chip's registers back to their VGA
;     values (vga/mode/modeset.inc); one saved in a VESA mode restores its VGA part only.

; ---------------------------------------------------------------------------
; AH=1Ch: AL = 00h size, 01h save, 02h restore (B1C-8: any other AL returns as it came); CX =
; the classes; ES:BX = the buffer.
; ---------------------------------------------------------------------------
i10_video_state:
        mov al, [bp+CALLER_AL]
        cmp al, 0x02
        ja int10_return
        mov cl, [bp+CALLER_CL]
        and cl, STATE_ALL       ; the reserved bits 3-15 are ignored (B1C-1, above)
        call state_call
        mov byte [bp+CALLER_AL], 0x1C
        jmp int10_return

; state_call: what AH=1Ch and 4F04h share. In: AL = 00h size (B1C00-1: the caller's BX = the
; blocks of 64 bytes), 01h save (B1C01-1), 02h restore (B1C02-1); CL = the classes; the caller's
; ES:BX = the buffer; DS = 0040h. Clobbers: EAX, BX, CX, DX, SI, DI, ES, FS.
state_call:
        mov es, [bp+CALLER_ES]
        mov di, [bp+CALLER_BX]
        cmp al, 0x01
        jb .size
        mov bx, STATE_SAVE
        je state_walk
        mov bx, STATE_RESTORE
        jmp state_walk
.size:  call state_size
        add ax, 63
        shr ax, 6
        mov [bp+CALLER_BX], ax
        ret

; The classes in the order of the buffer (above): the Super VGA class last, so a restore writes
; the chip's write protections (on the S3 Trio64 CR33, CR35) after the VGA registers and the DAC
; they guard (project choice; T32/64 11.2.3). state_classes: a row of two words a class, its CX bit and its bytes;
; state_fns: the same rows, the routine that saves it and the one that restores it (column
; STATE_SAVE or STATE_RESTORE).
STATE_SAVE      equ 0
STATE_RESTORE   equ 2
state_classes:
        dw STATE_HW,  HS_BYTES
        dw STATE_BDA, BS_BYTES
        dw STATE_DAC, DS_BYTES
        dw STATE_SVGA,  SVGA_STATE_BYTES
STATE_ROWS equ $ - state_classes
state_fns:
        dw hw_save,  hw_restore
        dw bda_save, bda_restore
        dw dac_save, dac_restore
        dw chip_state_save,  chip_state_restore
        dw 0
%if $ - 2 - state_fns != STATE_ROWS
%error "state_fns: one row for each row of state_classes"
%endif

; state_size: AX = the bytes the classes CL take. Kept: everything but AX.
state_size:
        push si
        xor ax, ax
        xor si, si              ; SI = the row
.next:  test cl, [cs:si+state_classes]
        jz .skip
        add ax, [cs:si+state_classes+2]
.skip:  add si, 4
        cmp si, STATE_ROWS
        jb .next
        pop si
        ret

; state_walk: the classes CL into the buffer at ES:DI (BX = STATE_SAVE) or from it (BX =
; STATE_RESTORE), each block after the one before. In: DS = 0040h. Clobbers: EAX, BX, CX, DX, SI,
; DI, FS.
state_walk:
        xor si, si              ; SI = the row
.next:  test cl, [cs:si+state_classes]
        jz .skip
        pusha                   ; the class routines keep DI, not BX, CX, SI
        call [cs:bx+si+state_fns]
        popa
        add di, [cs:si+state_classes+2]
.skip:  add si, 4
        cmp si, STATE_ROWS
        jb .next
        ret

; The hardware class (B1C-2, B1C-3; RBIL #00049): vga/state/hwstate.inc. The Super VGA class
; (4F04h): the family's, s3-trio64/state/svga.inc.

; ---------------------------------------------------------------------------
; The BIOS data class (B1C-4; the fields: above).
; ---------------------------------------------------------------------------

; bda_save / bda_restore: the fields of bda_fields to / from the block at ES:DI. The restore
; puts back the equipment word's bits 5-4 only; its other bits are the system's. In: DS =
; 0040h. Kept: DI, DS. Clobbers: AX, BX, CX, SI.
bda_save:
        push ds
        push di
        xor ax, ax
        mov ds, ax              ; the fields by their address in segment 0000h
        mov bx, bda_fields
.next:  mov si, [cs:bx]
        mov cx, [cs:bx+2]
        jcxz .equip
        rep movsb
        add bx, 4
        jmp .next
.equip: mov al, [BDA_SEG * 16 + BDA_EQUIPMENT]
        mov [es:di], al
        pop di
        pop ds
        ret

bda_restore:
        push ds
        push di
        xor ax, ax
        mov ds, ax
        mov si, di              ; DS:DI = a field, ES:SI = its bytes in the block
        mov bx, bda_fields
.next:  mov di, [cs:bx]
        mov cx, [cs:bx+2]
        jcxz .equip
.copy:  mov al, [es:si]
        mov [di], al
        inc si
        inc di
        dec cx
        jnz .copy
        add bx, 4
        jmp .next
.equip: mov al, [es:si]
        and al, 0x30
        and byte [BDA_SEG * 16 + BDA_EQUIPMENT], 0xCF
        or [BDA_SEG * 16 + BDA_EQUIPMENT], al
        pop di
        pop ds
        ret

; ---------------------------------------------------------------------------
; The DAC class (B1C-5; RBIL #00050).
; ---------------------------------------------------------------------------

; dac_save: the DAC block at ES:DI: the DAC's mode (3C7h bits 1-0: 00b write, 11b read, T32/64
; 3C7h; Ferraro 10.7.4 has the two values the other way round, the data book is the chip's),
; the pixel address (3C8h, T32/64 3C8h), the mask, the 256 colours, and AR14. The colours are read
; through the read index, so the mode and address are put back after (dac_state). Kept: DI.
; Clobbers: AX, CX, DX.
dac_save:
        push di
        mov dx, DAC_READ_INDEX
        in al, dx
        and al, 0x03
        mov [es:di+DS_MODE], al
        mov dx, DAC_WRITE_INDEX
        in al, dx
        mov [es:di+DS_INDEX], al
        mov dx, DAC_MASK
        in al, dx
        mov [es:di+DS_MASK], al
        mov dx, DAC_READ_INDEX
        xor al, al
        out dx, al
        mov dx, DAC_DATA
        mov cx, 256 * 3
        add di, DS_COLOURS
        rep insb                ; byte reads: the buffer may wrap at FFFFh
        pop di
        call dac_state
        mov dx, ATTR_PORT
        in al, dx               ; the attribute index, to put back
        push ax
        mov al, 0x14
        call attr_get
        mov [es:di+DS_COLOUR_SEL], ah
        pop ax
        jmp attr_index_put

; dac_restore: the DAC block at ES:DI into the DAC and AR14. Kept: DI. Clobbers: AX, CX, DX, SI.
dac_restore:
        mov dx, DAC_WRITE_INDEX
        xor al, al
        out dx, al
        inc dx                  ; DAC_DATA
        mov cx, 256 * 3
        lea si, [di+DS_COLOURS]
        push ds
        push es
        pop ds
        rep outsb               ; a table into the DAC (assembly.md, "Port I/O")
        pop ds
        mov dx, DAC_MASK
        mov al, [es:di+DS_MASK]
        out dx, al
        mov dx, ATTR_PORT
        in al, dx               ; the attribute index, to put back
        push ax
        mov al, 0x14
        mov ah, [es:di+DS_COLOUR_SEL]
        call attr_set
        pop ax
        call attr_index_put
        ; fall through: the mode and address

; dac_state: the DAC's mode and pixel address from the block at ES:DI: the address goes to the
; read index (3C7h) when the DAC was in read mode, else to the write index (3C8h) (Ferraro
; 10.7.1, 10.7.2). Kept: everything but AX, DX.
dac_state:
        mov dx, DAC_WRITE_INDEX
        cmp byte [es:di+DS_MODE], 0x03
        jne .out
        mov dx, DAC_READ_INDEX
.out:   mov al, [es:di+DS_INDEX]
        out dx, al
        ret

section modedata
; The BIOS data fields of the BIOS data class, by their address in segment 0000h, and their
; bytes; a count of 0 ends the list. 49 bytes, and the equipment byte after them: BS_BYTES.
bda_fields:
        dw BDA_SEG * 16 + BDA_MODE, 0x67 - BDA_MODE     ; 0049h-0066h: mode to CGA palette (BDA-2 to BDA-11)
        dw BDA_SEG * 16 + BDA_LAST_ROW, 0x8B - BDA_LAST_ROW     ; 0084h-008Ah: rows to DCC index (BDA-12 to BDA-18)
        dw BDA_SEG * 16 + BDA_SAVE_PTR, 4               ; the save pointer (BDA-19)
        dw VEC_INT1F, 4                                 ; INT 1Fh, INT 43h: the font pointers (TAB-11, B1C-4)
        dw VEC_INT43, 4
        dw 0, 0
section .text
%if (0x67 - BDA_MODE) + (0x8B - BDA_LAST_ROW) + 4 + 4 + 4 + 1 != BS_BYTES
%error "bda_fields and BS_BYTES differ"
%endif
