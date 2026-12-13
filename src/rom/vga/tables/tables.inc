; vga/tables/tables.inc - the tables a VGA BIOS publishes through 0040:00A8h: the save pointer table,
; the secondary save pointer table, the display combination code (DCC) table, and the video
; parameter table (vga/tables/vgaparm.inc); and the static functionality table AH=1Bh points to.
; Layer: generic
;
; Why they exist: programs (and the mode set itself, B00-21) find the parameters of each mode and
; the font overrides through these pointers instead of through INT 10h, and may point 0040:00A8h
; at a RAM copy to change a mode. The layouts are IBM's published ones (RBIL MEMORY.LST #M0037-
; #M0040 at 0040:00A8h; Ferraro 9.2.2, 9.5.5 Tables 9.29-9.31; TAB-13 to TAB-26).
; All pointers are far pointers, offset first, into the ROM at ROMSEG.

; The save pointer table (TAB-16). No dynamic save area and no character set overrides are
; installed, so those pointers are 0 (TAB-26). A program that installs them in a RAM copy gets
; them used at the next mode set (save_area_fill, pal_profile in vga/palette/modepal.inc, font_overrides
; in vga/font/fontload.inc).
save_ptr_table:
        dw vgaparm, ROMSEG      ; 00h: the video parameter table
        dd 0                    ; 04h: dynamic save area: none
        dd 0                    ; 08h: alphanumeric character set override: none
        dd 0                    ; 0Ch: graphics character set override: none
        dw save_ptr_table2, ROMSEG      ; 10h: the secondary save pointer table
        dd 0, 0                 ; 14h, 18h: reserved

; The secondary save pointer table (TAB-21).
save_ptr_table2:
        dw 0x1A                 ; 00h: length, this word included
        dw dcc_table, ROMSEG    ; 02h: the display combination code table
        dd 0                    ; 06h: second alphanumeric character set override: none
        dd 0                    ; 0Ah: user palette profile: none
        dd 0, 0, 0              ; 0Eh, 12h, 16h: reserved

; The display combination code table (TAB-22; RBIL #M0039, #M0040), read by AX=1A00h and
; searched by AX=1A01h (vga/info/info.inc). The IBM list in IBM's order (IBM PS/2 and PC BIOS Interface
; Technical Reference, April 1987, Figure 3-21; decision DCC-IBM): programs read 0040:008Ah
; directly and expect the VGA with a colour display at entry 0Bh (BDA-18). Each entry is stored
; as the figure prints it: the alternate display type, then the active one.
dcc_table:
        db 16                   ; 00h: number of entries
        db 1                    ; 01h: version
        db 0x08                 ; 02h: highest display type code in the table
        db 0                    ; 03h: reserved
        db 0x00, 0x00           ; entry 00h: no displays
        db 0x00, 0x01           ; entry 01h: MDA
        db 0x00, 0x02           ; entry 02h: CGA
        db 0x02, 0x01           ; entry 03h: MDA, CGA alternate
        db 0x00, 0x04           ; entry 04h: EGA, colour
        db 0x04, 0x01           ; entry 05h: MDA, EGA alternate
        db 0x00, 0x05           ; entry 06h: EGA, mono
        db 0x02, 0x05           ; entry 07h: EGA mono, CGA alternate
        db 0x00, 0x06           ; entry 08h: PGC
        db 0x01, 0x06           ; entry 09h: PGC, MDA alternate
        db 0x05, 0x06           ; entry 0Ah: PGC, EGA mono alternate
        db 0x00, 0x08           ; entry 0Bh: VGA, analogue colour (POST, BDA-18)
        db 0x01, 0x08           ; entry 0Ch: VGA colour, MDA alternate
        db 0x00, 0x07           ; entry 0Dh: VGA, analogue mono
        db 0x02, 0x07           ; entry 0Eh: VGA mono, CGA alternate
        db 0x02, 0x06           ; entry 0Fh: PGC, CGA alternate (as Figure 3-21 prints it)

; The static functionality table (TAB-1 to TAB-7; RBIL #00045-#00047; Ferraro 9.4.4, Tables
; 9.16-9.20): what this ROM supports, for programs that ask through AH=1Bh (its offset 00h points
; here, vga/info/info.inc). It never changes (TAB-7).
static_func_table:
        db 0xFF, 0xE0, 0x0F     ; 00h-02h: modes 00h-07h, 0Dh-13h, none of 08h-0Ch (TAB-2, MODE-1)
        db 0, 0, 0, 0           ; 03h-06h: reserved, no extended modes listed (TAB-3)
        db 0x07                 ; 07h: text at 200, 350 and 400 scan lines (TAB-2, B12.30-1)
        db 8                    ; 08h: character blocks in text modes: plane 2 holds eight
        db 2                    ; 09h: of which two show at once, 512 characters (TAB-5: RBIL's
                                ;   field names; project choice over Ferraro's example 2, 8)
        db 0xFF                 ; 0Ah: all modes on all displays, grey summing, font loading,
                                ;   default palette on/off, cursor emulation, AX=1000h-1003h, the
                                ;   DAC, colour paging (TAB-4)
        db 0x0E                 ; 0Bh: AH=1Ch save/restore, AX=1003h blink/intensity, AH=1Ah;
                                ;   no light pen (AH=04h): IBM's 0Eh (TAB-4)
        dw 0                    ; 0Ch-0Dh: reserved (TAB-3)
        db 0x3F                 ; 0Eh: the save pointer functions this ROM uses (TAB-6, RBIL
                                ;   #00047): the 512-character set and second font override,
                                ;   dynamic save area, both font overrides, palette profile and
                                ;   a DCC table of the program's (vga/font/fontload.inc,
                                ;   vga/palette/modepal.inc, vga/info/info.inc); project choice
                                ;   over Ferraro's 00h: the functions this ROM implements
        db 0                    ; 0Fh: reserved (TAB-3)

; The video parameter table: 64 bytes per mode (PT_* in vga/defs.inc), the register values of the
; standard modes from VGATEST's published tables and Ferraro Table 9.6, with the table's errata
; (bios-rules "Sources disagree" 13): SR, GR and AR by MODE-17 to MODE-27, CR0E = CR0F = 00h
; (MODE-28), entries 00h-03h by TAB-31. Generated by vgaparm.py, see its header.
%include "vga/tables/vgaparm.inc"

; The 256-colour default palette of mode 13h (B00-10), generated by vgaparm.py --dac256.
%include "vga/tables/dac256.inc"
