; defs.inc - the names the ROM uses for I/O ports, BIOS data area fields, interrupt
; vectors and the INT 10h caller frame, and the register access macros.
; Layer: mixed
;
; No code and no data: only EQUs and macros, so every other file can use them. The names are
; this project's own; the port addresses, field offsets and bit meanings are public facts with
; the source given next to each group.
;
; For a newcomer: a VGA is programmed through a handful of I/O ports. Most of them are
; "index/data" pairs: write a register number to the index port, then read or write its value at
; the next port up (Ferraro 10.1.2, "Accessing the Registers"; T32/64 section 14). The S3
; extensions use the same pairs with higher register numbers (T32/64 sections 15-17).

; ---------------------------------------------------------------------------
; VGA ports (Ferraro chapter 10; T32/64 section 14)
; ---------------------------------------------------------------------------
ATTR_PORT       equ 0x03C0      ; attribute controller: index and data share this port (Ferraro 10.6.1)
ATTR_DATA_READ  equ 0x03C1      ; attribute controller data, read (Ferraro 10.6.1)
MISC_WRITE      equ 0x03C2      ; miscellaneous output register, write (Ferraro 10.2.1)
SEQ_INDEX       equ 0x03C4      ; sequencer index, data at 3C5h (Ferraro 10.3)
SEQ_DATA        equ 0x03C5
DAC_MASK        equ 0x03C6      ; PEL mask (Ferraro 10.7.5)
DAC_READ_INDEX  equ 0x03C7      ; PEL address, read mode (Ferraro 10.7.2)
DAC_WRITE_INDEX equ 0x03C8      ; PEL address, write mode (Ferraro 10.7.1)
DAC_DATA        equ 0x03C9      ; PEL data: red, green, blue in turn (Ferraro 10.7.3)
MISC_READ       equ 0x03CC      ; miscellaneous output register, read back
GC_INDEX        equ 0x03CE      ; graphics controller index, data at 3CFh (Ferraro 10.5)
CRTC_MONO       equ 0x03B4      ; CRT controller index when MISC bit 0 = 0 (Ferraro 10.2.1)
CRTC_COLOR      equ 0x03D4      ; CRT controller index when MISC bit 0 = 1
CRTC_TO_STATUS1 equ 6           ; input status 1 = CRTC index + 6 (3DAh/3BAh); reading it resets
                                ; the attribute controller's index/data flip-flop (Ferraro 10.2.4)

; ---------------------------------------------------------------------------
; S3 Trio64 ports (T32/64 11.1 chip wake-up, 14.6 setup registers, section 18 enhanced commands)
; ---------------------------------------------------------------------------
S3_SUBSYS_ENABLE equ 0x46E8     ; video subsystem enable: setup mode, decoders on/off (14.6)
S3_SETUP_OPTION  equ 0x0102     ; setup option select: the chip responds when bit 0 = 1 (14.6)
VGA_ENABLE       equ 0x03C3     ; video subsystem enable, bit 0 (Ferraro 3.x); the S3 setup register
                                ; instead of 46E8h when CR65 bit 2 = 1 (14.6, CR65)
S3_SUBSYS_CTRL   equ 0x42E8     ; graphics engine reset/enable, interrupt control (section 18)
S3_ADV_FUNC      equ 0x4AE8     ; advanced function control: VGA or enhanced mode (section 18)
S3_MULTIFUNC     equ 0xBEE8     ; multifunction control, indexed by bits 15-12 (section 18)
S3_GP_STAT       equ 0x9AE8     ; graphics processor status, bit 9 = busy (section 18); a write
                                ;   is the drawing command (CMD)
S3_CUR_Y         equ 0x82E8     ; the engine's current Y position (section 18)
S3_CUR_X         equ 0x86E8     ; the engine's current X position (section 18)
S3_DESTY         equ 0x8AE8     ; the BitBLT destination Y (DESTY_AXSTP, section 18)
S3_DESTX         equ 0x8EE8     ; the BitBLT destination X (DESTX_DIASTP, section 18)
S3_MAJ_AXIS      equ 0x96E8     ; major axis pixel count: a rectangle's width - 1 (section 18)
S3_FRGD_COLOR    equ 0xA6E8     ; foreground colour (section 18)
S3_WRT_MASK      equ 0xAAE8     ; bit plane write mask (section 18)
S3_FRGD_MIX      equ 0xBAE8     ; foreground mix: colour source and mix type (section 18)

; ---------------------------------------------------------------------------
; PC platform ports: the PIT (8254), the speaker gate, PCI configuration mechanism 1
; (PIT and speaker: RBIL PORTS.A 0040h-0043h, 0061h; PCI: PCI 2.3 section 3.2.2.3.2)
; ---------------------------------------------------------------------------
PIT_CH0         equ 0x40        ; PIT channel 0 counter (the system timer, never reprogrammed here)
PIT_CH2         equ 0x42        ; PIT channel 2 counter (the speaker tone; free for our timing)
PIT_CMD         equ 0x43        ; PIT mode/command register
SPEAKER_PORT    equ 0x61        ; bit 0 = channel 2 gate, bit 1 = speaker data
PCI_CONFIG_ADDR equ 0x0CF8
PCI_CONFIG_DATA equ 0x0CFC

PIT_HZ          equ 1193182     ; PIT input clock, Hz

; ---------------------------------------------------------------------------
; BIOS data area, segment 0040h (IBM BIOS Interface Technical Reference, section 3, "BIOS Data
; Area"; RBIL MEMORY.LST, tables #M0024-#M0027 and #M0037; bios-rules BDA-n)
; A VGA BIOS keeps the state of the current mode here; programs read these fields directly,
; so they are as much an interface as the INT 10h calls (Ferraro 9.3.2).
; ---------------------------------------------------------------------------
BDA_SEG          equ 0x0040
BDA_EQUIPMENT    equ 0x10       ; equipment word; bits 5-4 = initial video mode (BDA-1)
BDA_MODE         equ 0x49       ; current video mode (BDA-2)
BDA_COLUMNS      equ 0x4A       ; word: text columns (BDA-3)
BDA_PAGE_SIZE    equ 0x4C       ; word: bytes per display page (BDA-4)
BDA_PAGE_START   equ 0x4E       ; word: offset of the active page in the buffer (BDA-5)
BDA_CURSOR_POS   equ 0x50       ; 8 words: the cursor of each page, low byte column, high byte row (BDA-6)
BDA_CURSOR_SHAPE equ 0x60       ; word: cursor end line (60h), start line (61h) (BDA-7)
BDA_ACTIVE_PAGE  equ 0x62       ; active display page (BDA-8)
BDA_CRTC_PORT    equ 0x63       ; word: CRTC index port, 3D4h or 3B4h (BDA-9)
BDA_CGA_MODE     equ 0x65       ; the CGA mode select register as last written (BDA-10)
BDA_CGA_PALETTE  equ 0x66       ; the CGA colour select register as last written (BDA-11)
BDA_LAST_ROW     equ 0x84       ; text rows - 1 (BDA-12)
BDA_CHAR_HEIGHT  equ 0x85       ; word: scan lines per character (BDA-13)
BDA_VIDEO_CTL    equ 0x87       ; EGA/VGA control byte (BDA-14)
BDA_SWITCHES     equ 0x88       ; EGA/VGA switches and feature bits (BDA-15)
BDA_VGA_FLAGS    equ 0x89       ; VGA mode set options (BDA-16)
BDA_DCC_INDEX    equ 0x8A       ; display combination code table index (BDA-18)
BDA_SAVE_PTR     equ 0xA8       ; far pointer: the save pointer table (BDA-19, TAB-16)
BDA_PRTSC_STATUS equ 0x100      ; print-screen status, 0050:0000h = 0040:0100h (B12.20-2; RBIL MEM 0050h:0000h):
PRTSC_IDLE       equ 0x00       ;   not active
PRTSC_BUSY       equ 0x01       ;   printing
PRTSC_ERROR      equ 0xFF       ;   the last print ended with a printer error
VIDEO_CTL_KEEP_MEM equ 0x80     ; 0087h bit 7: the last mode set kept video memory (B00-4)
VIDEO_CTL_MONO     equ 0x02     ; 0087h bit 1: the mode set was 07h or 0Fh (BDA-14, decision MONO-BIT)
VIDEO_CTL_NO_EMUL  equ 0x01     ; 0087h bit 0: cursor emulation off (B01-3)
VGA_FLAGS_200      equ 0x80     ; 0089h bit 7: 200 scan lines for the text modes (B12.30-1)
VGA_FLAGS_400      equ 0x10     ; 0089h bit 4: 400 scan lines (bits 7, 4 = 00b: 350)
VGA_FLAGS_NO_PAL   equ 0x08     ; 0089h bit 3: default palette loading off (B12.31-1)
VGA_FLAGS_MONO     equ 0x04     ; 0089h bit 2: monochrome display (RBIL #M0027; B10-15)
VGA_FLAGS_GREY     equ 0x02     ; 0089h bit 1: grey summing on (B12.33-1)

; ---------------------------------------------------------------------------
; Interrupt vectors, segment 0000h, 4 bytes each, offset first (RBIL INT 05, 1F, 42, 43, 6D; TAB-28, TAB-30)
; ---------------------------------------------------------------------------
VEC_INT05       equ 0x05 * 4    ; print screen: our routine after AH=12h BL=20h (info/prtsc.inc)
VEC_INT10       equ 0x10 * 4    ; video services: our handler
VEC_INT1F       equ 0x1F * 4    ; the 8x8 glyphs of codes 80h-FFh
VEC_INT42       equ 0x42 * 4    ; the system BIOS's video handler that we replaced
VEC_INT43       equ 0x43 * 4    ; the 8x8 font
VEC_INT6D       equ 0x6D * 4    ; our INT 10h entry again (many VGA BIOSes provide it)

; The ROM is copied to and run at C000h (PCI 2.3 6.3.3.1); the far pointers it publishes use it.
ROMSEG          equ 0xC000

; ---------------------------------------------------------------------------
; The video parameter table entry: 64 bytes per mode (TAB-13 to TAB-15; RBIL #M0041;
; Ferraro 9.2.2). tables/vgaparm.inc holds the table.
; ---------------------------------------------------------------------------
PT_COLUMNS      equ 0x00        ; text columns
PT_LAST_ROW     equ 0x01        ; text rows - 1
PT_CHAR_HEIGHT  equ 0x02        ; scan lines per character
PT_PAGE_SIZE    equ 0x03        ; word: bytes per page
PT_SEQ          equ 0x05        ; SR01-SR04
PT_MISC         equ 0x09        ; miscellaneous output register
PT_CRTC         equ 0x0A        ; CR00-CR18
PT_ATTR         equ 0x23        ; AR00-AR13
PT_GC           equ 0x37        ; GR00-GR08
PT_ENTRY_SIZE   equ 64

; ---------------------------------------------------------------------------
; The AH=1Ch state classes (B1C-1; RBIL INT 10/AH=1Ch, #00048-#00050) and the blocks state/state.inc
; keeps them in. The hardware block is RBIL's #00049 (B1C-3); from 05h to 3Fh it has the layout
; of a parameter table entry (PT_SEQ to PT_GC above), so the mode set's loaders restore it.
; ---------------------------------------------------------------------------
STATE_HW        equ 0x01        ; CX bit 0: the video hardware
STATE_BDA       equ 0x02        ; CX bit 1: the BIOS data
STATE_DAC       equ 0x04        ; CX bit 2: the DAC and the colour select
STATE_ALL       equ 0x07
STATE_S3        equ 0x08        ; 4F04h CX bit 3: the Super VGA state, the S3 registers (VBE12 6.6)
STATE_VBE       equ 0x0F        ; the classes of 4F04h
HS_SEQ_INDEX    equ 0x00        ; hardware block: the sequencer index
HS_CRTC_INDEX   equ 0x01        ;   the CRTC index
HS_GC_INDEX     equ 0x02        ;   the graphics controller index
HS_ATTR_INDEX   equ 0x03        ;   the attribute controller index, palette address source included
HS_FEATURE      equ 0x04        ;   feature control
HS_SEQ          equ PT_SEQ      ;   SR01-SR04
HS_MISC         equ PT_MISC     ;   the miscellaneous output register (project choice,
                                ;   state/state.inc)
HS_CRTC         equ PT_CRTC     ;   CR00-CR18
HS_ATTR         equ PT_ATTR     ;   AR00-AR13
HS_GC           equ PT_GC       ;   GR00-GR08
HS_CRTC_PORT    equ 0x40        ;   word: the CRTC index port, 3D4h or 3B4h
HS_LATCH        equ 0x42        ;   the latches of planes 0-3
HS_BYTES        equ 0x46
BS_BYTES        equ 0x32        ; BIOS data block (state/state.inc, bda_fields)
DS_MODE         equ 0x00        ; DAC block (B1C-5): 00h DAC in write mode, 03h in read mode
DS_INDEX        equ 0x01        ;   the pixel address
DS_MASK         equ 0x02        ;   the pixel mask
DS_COLOURS      equ 0x03        ;   256 colours, red, green, blue each
DS_COLOUR_SEL   equ 0x303       ;   AR14, the colour select
DS_BYTES        equ 0x304
SS_BYTES        equ S3_STATE_REGS + 1   ; S3 block (state/svga.inc): the registers of
                                ;   s3_state_regs, then the byte 4AE8h was set to
FEATURE_READ    equ 0x03CA      ; feature control, read; written at input status 1's port (Ferraro 10.2.2)
CR_LATCH        equ 0x22        ; CR22: the CPU latch GR04 bits 1-0 select, read only (T32/64 14-32)

; ---------------------------------------------------------------------------
; The save pointer table at 0040:00A8h and the tables it leads to (TAB-16 to TAB-24; RBIL
; #M0037, #M0038, #M0045-#M0049; Ferraro 9.2.2). tables/tables.inc holds the ROM's own; a program
; may install a RAM copy with the optional ones (an override is used only in the modes it lists).
; ---------------------------------------------------------------------------
SPT_PARMS       equ 0x00        ; far pointer: the video parameter table
SPT_DYN_SAVE    equ 0x04        ; far pointer: the dynamic save area (TAB-17), or 0
SPT_ALPHA       equ 0x08        ; far pointer: alphanumeric character set override (TAB-18), or 0
SPT_GRAPHICS    equ 0x0C        ; far pointer: graphics character set override (TAB-20), or 0
SPT_SECONDARY   equ 0x10        ; far pointer: the secondary save pointer table (TAB-21)
SP2_LENGTH      equ 0x00        ; secondary table: word, its length in bytes
SP2_DCC         equ 0x02        ; far pointer: the display combination code table (TAB-22)
SP2_ALPHA2      equ 0x06        ; far pointer: second alphanumeric override (TAB-23), or 0
SP2_PROFILE     equ 0x0A        ; far pointer: user palette profile (TAB-24), or 0
AO_HEIGHT       equ 0x00        ; alphanumeric override (TAB-18): bytes per character
AO_BLOCK        equ 0x01        ;   the block of plane 2 to load
AO_COUNT        equ 0x02        ;   word: number of characters
AO_FIRST        equ 0x04        ;   word: the first character code
AO_FONT         equ 0x06        ;   far pointer: the glyphs
AO_ROWS         equ 0x0A        ;   displayable rows, FFh: as calculated
AO_MODES        equ 0x0B        ;   the modes, FFh ends the list
GO_ROWS         equ 0x00        ; graphics override (TAB-20): displayable rows
GO_HEIGHT       equ 0x01        ;   word: bytes per character
GO_FONT         equ 0x03        ;   far pointer: the font
GO_MODES        equ 0x07        ;   the modes, FFh ends the list
A2_HEIGHT       equ 0x00        ; second alphanumeric override (TAB-23): bytes per character
A2_BLOCK        equ 0x01        ;   the block of plane 2 to load
A2_FONT         equ 0x03        ;   far pointer: the 256 glyphs
A2_MODES        equ 0x07        ;   the modes, FFh ends the list
UP_UNDERLINE    equ 0x00        ; user palette profile (TAB-24): 01h, 00h or FFh
UP_AR_COUNT     equ 0x04        ;   word: number of attribute registers (0-17)
UP_AR_FIRST     equ 0x06        ;   word: the first (0-16; 16 is the overscan AR11)
UP_AR_VALUES    equ 0x08        ;   far pointer: their values
UP_DAC_COUNT    equ 0x0C        ;   word: number of DAC entries (0-256)
UP_DAC_FIRST    equ 0x0E        ;   word: the first
UP_DAC_VALUES   equ 0x10        ;   far pointer: red, green, blue of each
UP_MODES        equ 0x14        ;   the modes, FFh ends the list

; ---------------------------------------------------------------------------
; The INT 10h caller frame. int10 saves every register (FS, GS, PUSHAD, then DS and ES) and points
; BP at the copy; a function reads its inputs and writes its outputs there, and the exit restores
; them all, so every register a function does not name comes back as the caller gave it
; (CONV-4). [bp+CALLER_xx] is the caller's register xx.
; ---------------------------------------------------------------------------
CALLER_ES       equ 0
CALLER_DS       equ 2
CALLER_DI       equ 4           ; PUSHAD order, last pushed first: EDI, ESI, EBP, ESP, EBX, EDX, ECX, EAX
CALLER_SI       equ 8
CALLER_BP       equ 12
CALLER_BX       equ 20
CALLER_DX       equ 24
CALLER_CX       equ 28
CALLER_AX       equ 32
CALLER_AL       equ CALLER_AX
CALLER_AH       equ CALLER_AX + 1
CALLER_BL       equ CALLER_BX
CALLER_BH       equ CALLER_BX + 1
CALLER_CL       equ CALLER_CX
CALLER_CH       equ CALLER_CX + 1
CALLER_DL       equ CALLER_DX
CALLER_DH       equ CALLER_DX + 1
CALLER_FLAGS    equ 44          ; the caller's FLAGS, pushed by the INT itself below CS:IP (after FS, GS)
CALLER_IF       equ 0x0200      ;   its bit 9, IF: the caller had interrupts enabled

; ---------------------------------------------------------------------------
; Register access macros, for constant indexes and values (the routines are in hw/regs.inc).
;   SET_CR index, value          CRn = value
;   MOD_CR index, clear, set     CRn = (CRn and not clear) or set
;   SET_SR, MOD_SR               the same for the sequencer
;   SET_GR                       the same for the graphics controller (Ferraro 10.5)
; They load AX (and BL for MOD_xx) and keep every other register.
; ---------------------------------------------------------------------------
%macro SET_CR 2
        mov ax, ((%2) << 8) | (%1)
        call cr_set
%endmacro
%macro MOD_CR 3
        mov ax, ((%2) << 8) | (%1)
        mov bl, %3
        call cr_mod
%endmacro
%macro SET_SR 2
        mov ax, ((%2) << 8) | (%1)
        call sr_set
%endmacro
%macro MOD_SR 3
        mov ax, ((%2) << 8) | (%1)
        mov bl, %3
        call sr_mod
%endmacro
%macro SET_GR 2
        mov ax, ((%2) << 8) | (%1)
        call gr_set
%endmacro
; OUTW port, value: a 16-bit write to a constant port. Clobbers AX, DX.
%macro OUTW 2
        mov dx, %1
        mov ax, %2
        out dx, ax
%endmacro
