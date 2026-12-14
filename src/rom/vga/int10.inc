; vga/int10.inc - the INT 10h handler: entry, dispatch by AH, exit.
; Layer: generic
;
; INT 10h is the video BIOS's interface to programs: AH selects the function, the other
; registers carry its inputs and outputs. The functions and their registers are IBM's (IBM BIOS
; Interface Technical Reference, section 2, "Interrupt 10H - Video", page 2-10; Ferraro chapter
; 11, one section per AH; RBIL INTERRUP.A, INT 10). bios-rules.md collects them as rules (Bxx-n,
; one family per AH).
;
; The functions, by the file that has them (in src/rom):
;   00h set mode, 0Fh get mode     vga/mode/modeset.inc (the steps: mode/, vga/palette/modepal.inc,
;                                                     vga/font/fontload.inc)
;   01h-05h cursor and page        vga/text/cursor.inc
;   06h-0Ah text output            vga/text/text.inc; in the graphics modes vga/gfx/gfx.inc, vga/gfx/scroll.inc
;   0Bh CGA palette                vga/palette/cgapal.inc
;   0Ch, 0Dh write, read pixel     vga/gfx/pixel.inc
;   0Eh teletype, 13h string       vga/text/tty.inc; in the graphics modes vga/gfx/gfx.inc
;   10h palette registers, DAC     vga/palette/attr.inc, vga/palette/dac.inc
;   11h fonts                      vga/font/font.inc
;   12h alternate select           vga/info/alt.inc; BL=20h, print screen, vga/info/prtsc.inc
;   1Ah display combination,       vga/info/info.inc
;   1Bh functionality/state
;   1Ch save/restore video state   vga/state/state.inc, vga/state/hwstate.inc
;   4Fh VBE 1.2                    vga/vbe/vbe.inc
; Most functions first ask what the current mode is (vga/mode/modes.inc): text or graphics, its memory
; model, where its pages and cells are.
; An AH it does not handle returns with every register and flag as the caller gave them, not
; passed to INT 42h as TAB-30 describes (project choice: the system BIOS's handler knows no VGA
; function; TAB-30's test t_errors checks this); an unhandled subfunction of AH=12h or 1Ah
; likewise (B12-1, B1A-1: change nothing).
;
; Register convention (CONV-4): the handler saves all registers (32 bits) and DS, ES, FS and GS
; on entry and restores them on exit. FS and GS: CONV-4 names only DS and ES, but spec C's
; "General rule" gives back every register a function does not name, and 386 programs keep
; segments there across INT 10h (X-VESA keeps its screen segment in FS); functions here load FS
; and GS for fonts and strings (project choice, issue #47). A function reads its inputs from,
; and writes its outputs into, the saved copies ([bp+CALLER_xx], vga/defs.inc), so it may use any
; register freely. Functions run with DS = 0040h (the BIOS data area) and DF = 0, and end with
; "jmp int10_return", which drops what a function left on the stack below the frame (its locals).

int10:  push fs                 ; FS and GS first: the CALLER_xx offsets (vga/defs.inc) stay
        push gs                 ; as they are
        pushad
        push ds
        push es
        mov bp, sp              ; BP = the caller frame
        push word BDA_SEG
        pop ds
        cld
        cmp ah, INT10_LAST
        ja .high
        movzx bx, ah
        add bx, bx
        jmp [cs:int10_table+bx]
.high:  cmp ah, 0x4F            ; 4Fh, VBE, the one function above the table (a table up to 4Fh
        je i10_vbe              ;   would be 50 words of int10_return)
        ; fall through: not handled

int10_return:
        mov sp, bp              ; the frame: a function's locals are gone
        pop es
        pop ds
        popad
        pop gs
        pop fs
        iret

; The functions by AH, 00h-1Ch; 4Fh is tested before the table. int10_return: not handled,
; returns as it came.
int10_table:
        dw i10_set_mode         ; 00h
        dw i10_cursor_shape     ; 01h
        dw i10_set_cursor       ; 02h
        dw i10_get_cursor       ; 03h
        dw i10_light_pen        ; 04h
        dw i10_set_page         ; 05h
        dw i10_scroll           ; 06h, scroll up
        dw i10_scroll           ; 07h, scroll down
        dw i10_read_char        ; 08h
        dw i10_write_char       ; 09h, character and attribute
        dw i10_write_char       ; 0Ah, character only
        dw i10_cga_palette      ; 0Bh, CGA palette
        dw i10_write_pixel      ; 0Ch, write pixel
        dw i10_read_pixel       ; 0Dh, read pixel
        dw i10_teletype         ; 0Eh
        dw i10_get_mode         ; 0Fh
        dw i10_palette          ; 10h
        dw i10_font             ; 11h
        dw i10_alt_select       ; 12h
        dw i10_write_string     ; 13h
        dw int10_return         ; 14h-19h: no VGA function
        dw int10_return
        dw int10_return
        dw int10_return
        dw int10_return
        dw int10_return
        dw i10_dcc              ; 1Ah
        dw i10_state            ; 1Bh
        dw i10_video_state      ; 1Ch, save/restore video state
INT10_LAST equ ($ - int10_table) / 2 - 1
        dw 0                    ; not an entry: marks the table's end for src/emu/codemap.py,
                                ; which reads a jump table until a word is no code address
