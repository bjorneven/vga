; vga/vbe/ddcnone.inc - INT 10h AX=4F15h, VBE/DDC, in an image whose profile has no HAS_DDC
; (86c764.vbi): the answers of a board whose DDC lines the BIOS cannot reach (VBE-84). With
; HAS_DDC the family's DDC is in its place (vga/vbe/ddc.inc).
; Layer: generic

; ---------------------------------------------------------------------------
; 4F15h (VBE/DDC, RBIL INT 10h AX=4F15h) in an image whose profile has no HAS_DDC (86c764.vbi), for
; boards whose DDC lines the BIOS cannot reach (VBE-84): BL=00h reports no DDC level, every other
; subfunction fails, and nothing else changes. With HAS_DDC (86c765.vbi) vga/vbe/ddc.inc is in its place.
; ---------------------------------------------------------------------------
vbe_ddc:
        cmp byte [bp+CALLER_BL], 0
        jne vbe_fail                    ; BL=01h read EDID, 02h-FFh: failed (VBE-84)
        mov word [bp+CALLER_BX], 0      ; BL=00h: no DDC1 or DDC2, BH = 0 seconds (VBE-84)
        jmp vbe_ok
