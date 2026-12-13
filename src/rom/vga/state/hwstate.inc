; vga/state/hwstate.inc - the hardware class of AH=1Ch (B1C-2, B1C-3; RBIL #00049): the VGA's index
; registers, MISC, feature control, the sequencer, CRT controller, attribute and graphics
; controller registers, and the four latches, saved into and restored from the hardware block
; (HS_* in vga/defs.inc). The function, the buffer and the other classes are in vga/state/state.inc;
; the project choices for this class are listed there.
; Layer: generic
;
; Reading: Ferraro chapter 10 (one section per register), Ferraro 10.5 and T32/64 CR22 for the
; latches.
;
; Routines: hw_save, hw_restore, hw_indexes, latch_restore.

; hw_save: the hardware block at ES:DI. The index registers are read first and written back
; last, so the caller finds them as they were. Kept: DI. Clobbers: AX, BX, CX, DX.
hw_save:
        mov dx, SEQ_INDEX
        in al, dx
        mov [es:di+HS_SEQ_INDEX], al
        mov dx, GC_INDEX
        in al, dx
        mov [es:di+HS_GC_INDEX], al
        mov dx, ATTR_PORT       ; a read of 3C0h gives the index (T32/64 3C0h)
        in al, dx
        mov [es:di+HS_ATTR_INDEX], al
        mov dx, FEATURE_READ
        in al, dx
        mov [es:di+HS_FEATURE], al
        mov dx, MISC_READ
        in al, dx
        mov [es:di+HS_MISC], al
        call crtc_port
        in al, dx
        mov [es:di+HS_CRTC_INDEX], al
        mov [es:di+HS_CRTC_PORT], dl
        mov [es:di+HS_CRTC_PORT+1], dh
        mov cx, 0x1900          ; CR00-CR18
        lea bx, [di+HS_CRTC]
        call regs_save
        mov dx, SEQ_INDEX
        mov cx, 0x0501          ; SR01-SR04
        lea bx, [di+HS_SEQ]
        call regs_save
        mov dx, GC_INDEX
        mov cx, 0x0900          ; GR00-GR08
        lea bx, [di+HS_GC]
        call regs_save
        xor bx, bx              ; AR00-AR13
.attr:  mov al, bl
        call attr_get
        mov [es:di+bx+HS_ATTR], ah
        inc bx
        cmp bl, 0x14
        jb .attr
        xor bx, bx              ; the latches: CR22 reads the one GR04 selects (T32/64 CR22)
.latch: mov al, 0x04
        mov ah, bl
        call gr_set
        mov al, CR_LATCH
        call cr_get
        mov [es:di+bx+HS_LATCH], ah
        inc bx
        cmp bl, 4
        jb .latch
        mov al, 0x04            ; GR04 as it was
        mov ah, [es:di+HS_GC+4]
        call gr_set
        jmp hw_indexes

; hw_restore: the hardware block at ES:DI into the registers. The latches first: loading them
; needs a memory read with registers of our own, which the block then overwrites. Then the
; registers in the mode set's order (vga/mode/modeset.inc): the sequencer and MISC, the CRTC, the
; attribute and graphics controllers; SR01 last, as the mode set's loader leaves the screen off
; (load_seq_misc). Kept: DI. Clobbers: EAX, BX, CX, DX, SI, FS.
hw_restore:
        call latch_restore
        push di
        mov si, di
        call load_seq_misc      ; also MISC: the CRTC is at the saved port from here on
        call load_crtc
        pop di
        call crtc_port
        add dx, CRTC_TO_STATUS1
        in al, dx               ; the attribute flip-flop to "index" (Ferraro 10.6.1)
        mov al, [es:di+HS_FEATURE]
        out dx, al              ; feature control is written at input status 1's port (Ferraro 10.2.2)
        mov dx, ATTR_PORT       ; AR00-AR13: index (palette address source 0), then data
        mov cx, 0x1400
        call attr_range         ; ES:SI = the block, in the entry's layout (vga/mode/vgaregs.inc)
        push di
        call load_gc            ; GR00-GR08
        pop di
        mov al, 0x01
        mov ah, [es:di+HS_SEQ]  ; SR01: the screen on or off as saved
        call sr_set
        ; fall through: the index registers

; hw_indexes: the sequencer, CRTC, graphics and attribute indexes from the block at ES:DI, and
; the attribute flip-flop at "index" (B10-4). Kept: DI. Clobbers: AX, DX.
hw_indexes:
        mov dx, SEQ_INDEX
        mov al, [es:di+HS_SEQ_INDEX]
        out dx, al
        mov dx, GC_INDEX
        mov al, [es:di+HS_GC_INDEX]
        out dx, al
        call crtc_port
        mov al, [es:di+HS_CRTC_INDEX]
        out dx, al
        mov al, [es:di+HS_ATTR_INDEX]
        jmp attr_index_put      ; vga/hw/regs.inc

; latch_restore: the four latches = the bytes at HS_LATCH of the block at ES:DI. The latches
; take what a CPU read of video memory finds in the four planes, and a write in write mode 0
; with all bits enabled leaves them alone (Ferraro 10.5). So, with planar access to A0000h:
; keep the four bytes at A000:FFFFh (a read per plane, GR04), write the saved latch values there
; (a write per plane, SR02), read the address once to load the latches, and write the kept
; bytes back. The video memory ends as it was. The registers set here are the block's own
; afterwards (hw_restore). Kept: DI. Clobbers: EAX, BX, ECX, DX, SI, FS.
LATCH_ADDR equ 0xFFFF           ; the last byte of the 64 KB at A0000h: past the text pages and
                                ; the graphics screens of every VGA mode (MODE-1; MODE-8 page
                                ; lengths x B05-5 pages: every planar mode's last displayed
                                ; byte is below FF40h)
latch_restore:
        SET_SR 0x04, 0x06       ; planar: no chain 4, no odd/even (Ferraro 10.3.5)
        mov si, gr_plain        ; read and write mode 0, A0000h-AFFFFh, every bit from the CPU
        call gr_table           ;   (vga/hw/regs.inc)
        push word 0xA000
        pop fs
        xor bx, bx              ; ECX = the four bytes at LATCH_ADDR, plane 0 in CL
.keep:  mov al, 0x04
        mov ah, bl
        call gr_set
        mov al, [fs:LATCH_ADDR]
        mov cl, al
        ror ecx, 8
        inc bx
        cmp bl, 4
        jb .keep
        call .planes            ; the saved latch values into the planes
        mov al, [fs:LATCH_ADDR] ; the read that loads them into the latches
        xor bx, bx              ; the kept bytes back
.back:  mov al, 0x02
        mov ah, 1
        push cx
        mov cl, bl
        shl ah, cl              ; SR02 = plane BL alone
        pop cx
        call sr_set
        mov [fs:LATCH_ADDR], cl
        ror ecx, 8
        inc bx
        cmp bl, 4
        jb .back
        ret
.planes:
        xor bx, bx
.plane: mov al, 0x02
        mov ah, 1
        push cx
        mov cl, bl
        shl ah, cl              ; SR02 = plane BL alone
        pop cx
        call sr_set
        mov al, [es:di+bx+HS_LATCH]
        mov [fs:LATCH_ADDR], al
        inc bx
        cmp bl, 4
        jb .plane
        ret
