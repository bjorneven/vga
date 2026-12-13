; reinVGA, the clean-room video BIOS for the S3 Trio64 (86C764) and Trio64V+ (86C765), one image
; for both: a PCI option ROM that brings the chip up at power-on and provides the INT 10h video
; services of a VGA BIOS.
; Layer: mixed (generic once POST calls the family through chip_post, the move into layers)
;
; ===========================================================================================
; Provenance
; ===========================================================================================
; This ROM is written from scratch on the clean side of the project's clean room
; (cleanroom-process.md, cleanroom-facts/s3/clean-room.md). Its only inputs are:
;   - the cleared behaviour specification in cleanroom-facts/s3/ (rules with IDs, each naming
;     its public source), and
;   - the public standards and data books the specification cites, ranked in
;     cleanroom-facts/s3/cleanroom/readings.md.
; It contains no code, tables, strings, labels, routine structure or comments of any vendor's
; video BIOS, and was not written from a disassembly or from any vendor's BIOS source material.
; Where it must match what programs expect of a VGA BIOS, the values come from public sources
; (IBM's published tables via VGATEST, the S3 data book, RBIL, Ferraro) or from a formula. By
; owner decision ROM-NAMES (rule ROM-10), neither this source nor the image names a BIOS vendor;
; they name only the chip maker and the chip, which programs use to identify the card.
;
; Every "why" in the comments points at its source, so a reader (or a leak reviewer) can check
; that each choice comes from the clean side. The citation forms:
;   POST-n, CONV-n, ROM-n         spec A: cleanroom-facts/s3/cleanroom/spec-a-post.md
;   MODE-101 to MODE-151          spec B: cleanroom-facts/s3/cleanroom/spec-b-modeset.md
;   VBE-n                         spec C: cleanroom-facts/s3/cleanroom/spec-c-vbe.md
;   Bxx-n (B00-, B0E-, B12.30-...), the standard VGA BIOS rules, one family per INT 10h function:
;   MODE-1 to MODE-16, TAB-n,     cleanroom-facts/s3/bios-rules.md
;   BDA-n
;   T64-ID-n, T64-MEM-n, PLL-n,   chip rules: cleanroom-facts/s3/chip-rules.md
;   REG-n, MEM-n
;   decision X, A-n, M1-xxx       owner decisions as the rules above record them (spec A
;                                 "Open questions"; cleanroom/milestone-calls.md)
;   T32/64 n.n, T32/64 CRnn       S3 Trio32/Trio64 data book, March 1995, section or register
;                                 (datasheets/s3/pdf/DB014-B_Trio32_Trio64_Graphics_Accelerators_
;                                 Mar1995.pdf)
;   V+ n.n, V+ CRnn, V+ MMFFnn    S3 Trio64V+ data book DB018-A, July 1995, section or register
;                                 (datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_
;                                 Accelerator_Jul95.pdf; extract cleanroom-facts/s3/cleanroom/
;                                 primary-extracts/trio64vplus-serial-port-and-mmio-window.md)
;   I2C n.n                       NXP UM10204, the I2C-bus specification, section or table
;                                 (extract cleanroom-facts/s3/cleanroom/primary-extracts/
;                                 i2c-bus-standard-mode.md)
;   PCI 2.3 n.n                   PCI Local Bus Specification 2.3 (standards/pci/pci23.pdf;
;                                 extract cleanroom-facts/s3/cleanroom/primary-extracts/)
;   Ferraro n.n                   R. F. Ferraro, Programmer's Guide to the EGA, VGA, and Super
;                                 VGA Cards, 3rd edition, 1994, section or table
;   RBIL                          Ralf Brown's Interrupt List, release 61 (standards/rbil-all/):
;                                 INTERRUP.A for INT 10h, MEMORY.LST for the BIOS data area
;   IBM                           IBM PS/2 and PC BIOS Interface Technical Reference, April 1987
;   VBE12 n, VBE20 n.n            VESA BIOS Extension 1.2 (standards/vesa/vbe12.txt), and 2.0
;                                 (standards/vesa/vbe20.pdf) for the definitions 1.2 shares
;   VBEPM n.n.n                   VESA BIOS Extensions / Power Management 1.0, February 1994
;                                 (standards/vesa/VBEPM10.pdf), section
;   DPMS page                     "PC Monitor DPMS specification explanation" (standards/vesa/
;                                 DPMS monitor specification.html; readings.md row 15): the sync
;                                 lines of each power state
;   DMT                           VESA Display Monitor Timing 1.0 rev. 13 (standards/vesa/
;                                 VESA-DMT-1.13.pdf; public copy at glenwing.github.io/docs)
;   VGATEST                       PC Tech Journal's VGA Compatibility Test, November 1988
;   VGADOC xx.TXT                 Finn Thoegersen's VGADOC 4b (standards/vgadoc4b.zip), the chip's
;                                 file (S3.TXT), as spec B cites it (MODE-131)
;   V53C16256H                    the card's DRAM data sheet (datasheets/dram/)
;   i486 PRM                      Intel486 Microprocessor Family Programmer's Reference Manual,
;                                 the instruction timing appendix and the real-address mode
;                                 chapter (why a faster instruction form is chosen)
;   P5 opt                        Intel's Pentium processor optimization manual (pairing, branch
;                                 prediction)
;   Agner                         Agner Fog, "Instruction tables" (clock counts across CPUs)
;   project choice                no public source settles it; the rule says why it was chosen
;   Q-yyyy-mm-dd-n                a question to the dirty side about that choice
;                                 (return/dirty-side-questions.md)
;
; ===========================================================================================
; For a newcomer: what this program is, and where to read about it
; ===========================================================================================
; A PCI option ROM is code on the card that the system BIOS runs during its power-on self test.
; The system BIOS finds the image by its 55h AAh signature and its "PCIR" data structure, copies
; a video ROM to C0000h, and far-calls offset 3 (PCI 2.3 section 6.3, "Expansion ROMs": 6.3.1.1
; the header, 6.3.1.2 the data structure, 6.3.3.1 the PC-compatible start-up; IBM section 4,
; "Adapter ROM", page 4-12). The init code wakes the chip up, sets INT 10h to point at this ROM
; and leaves the screen in text mode 03h; from then on DOS and programs draw through INT 10h.
;
; A VGA BIOS also carries the older adapters' interfaces: the CGA and EGA modes (00h-06h,
; 0Dh-10h), the BIOS data area fields they defined, and their palettes, because DOS programs
; still use them (Ferraro chapters 1-2 for the history; chapter 6 text modes, chapter 7 graphics
; modes, chapter 8 colour, chapter 10 the registers, chapter 11 the BIOS calls). The S3 chip is
; a VGA with extensions; its data book says how to start it (T32/64 section 11 "Software
; Setup") and which extensions must be put back to VGA values (section 12 "VGA Compatibility").
;
; ===========================================================================================
; The files (src/rom/): one topic per file, the files of a topic in a folder; in the order this
; file includes them
; ===========================================================================================
;   vga/defs.inc            names: ports, BIOS data area fields, vectors, the INT 10h caller frame;
;                       macros
;   (here)              the option ROM header, the PCI data structure, init (the POST outline),
;                       the interrupt vectors
;   hw/                 the hardware
;     regs.inc          register access: CRTC, sequencer, graphics and attribute controllers, S3
;                       keys, register blocks, PCI
;     timer.inc         PIT waits and the speaker
;     engine.inc        the graphics engine steps the clear, the VESA scroll, the mode set and
;                       POST share: its registers opened and closed, the bounded idle wait, the
;                       reset, the register lists
;   post/               the power-on self test
;     chip.inc          the order of the steps; wake-up, PCI, linear addressing, memory clock
;     memsize.inc       the DRAM power-up and the memory size
;     s3state.inc       the graphics engine, the S3 registers after POST (on the V+ also
;                       MM81EC), the BIOS data, the locks and indexes POST leaves
;     signon.inc        the sign-on and the teletype print routines
;   int10.inc           the INT 10h entry and the dispatch table by AH
;   mode/               the modes and AH=00h, 0Fh, the mode set
;     modes.inc         the standard modes and their memory models (std_modes), the VESA modes'
;                       rows; where a page, a cell or a character cell is in video memory; the
;                       questions every function asks
;     modeset.inc       AH=00h, 0Fh; the order of a mode set, the parameter table entry, the
;                       optional tables of 0040:00A8h
;     vgaregs.inc       the standard registers from the entry
;     clear.inc         the clear of video memory
;     bda.inc           the BIOS data of the mode
;     s3regs.inc        the S3 registers of a mode
;   palette/            colour
;     modepal.inc       the palette steps of a mode set: default DAC palettes, save area, profile
;     cgapal.inc        AH=0Bh: the CGA palette
;     attr.inc          AH=10h: the dispatch, the palette registers and colour paging
;     dac.inc           AH=10h: the DAC
;   font/               fonts
;     fontload.inc      plane 2: the font load of a mode set, the overrides, the glyph copy
;     font.inc          AH=11h: fonts
;   text/               the text modes
;     cursor.inc        AH=01h-05h: cursor and page
;     text.inc          AH=06h-0Ah: scrolling, reading and writing characters
;     tty.inc           AH=0Eh, 13h: teletype and string output
;   gfx/                the same in the graphics modes 04h-06h, 0Dh-13h, and the pixels
;     gfx.inc           AH=08h, 09h/0Ah, 0Eh, 13h: characters drawn as pixels
;     scroll.inc        AH=06h/07h
;     planar.inc, col256.inc, cga.inc    one file per memory model (0Dh-12h, 13h, 04h-06h)
;     pixel.inc         AH=0Ch, 0Dh: write and read a pixel in every graphics mode
;     vesa.inc          the same in the VESA packed and direct colour modes (issues #74, #77)
;     vesadraw.inc      their drawing: colours, cells, pixels, the bank
;     vesascroll.inc    their scroll, with the graphics engine
;   info/               what a program asks about the adapter
;     alt.inc           AH=12h: alternate select
;     info.inc          AH=1Ah, 1Bh: display combination, state information
;     prtsc.inc         the INT 05h print-screen routine that AH=12h BL=20h installs
;   state/              AH=1Ch: save/restore video state (and the state of AH=12h BL=35h), 4F04h
;     state.inc         the function, the buffer, the BIOS data and DAC classes
;     hwstate.inc       the hardware class and the latches
;     svga.inc          the S3 class of 4F04h
;   vbe/                AH=4Fh: the VESA BIOS Extension 1.2, VBE/PM (pm.inc) and VBE/DDC
;     vbe.inc           the functions 4F00h-4F08h and the dispatch
;     pm.inc            4F10h, VBE/PM: the display power state through the syncs (SR0D)
;     ddc.inc           4F15h, VBE/DDC: the monitor's EDID through the Trio64V+ serial port
;                       (in an image whose profile has HAS_DDC, 86c765.vbi)
;   s3-trio64/          the chip profiles: what each image does differently (build.py --chip
;     764.inc, 765.inc  passes one as PROFILE, included first): the PCI IDs and the HAS_x
;                       capabilities
; and at the end of the image, below 8000h:
;   the mode data  std_modes (mode/modes.inc) and the VESA modes (vbe/vesaparm.inc, written by
;                  vesaparm.py from DMT and IBM timings), the S3 registers of a VGA mode and
;                  of the enhanced VESA modes (mode/s3regs.inc), the VBE blocks (vbe/vbe.inc),
;                  and tables/tables.inc: the published tables (save pointer table, DCC table,
;                  the video parameter table tables/vgaparm.inc, the mode 13h palette
;                  tables/dac256.inc)
;   the fonts      incbin, from build/fonts (the last lines of this file)
;
; How a call travels, for a first reading: int10 (int10.inc) saves the caller's registers and
; jumps by AH to a function; the function asks mode/modes.inc what the current mode is, works on
; the registers through vga/hw/regs.inc or on video memory directly, writes its results into the
; saved registers, and returns through int10_return.
;
; ===========================================================================================
; The image and the build
; ===========================================================================================
; The image is exactly 32 KB: the header's size byte and the PCIR image length say so, and
; build.py pads the code with 00h and patches the checksum byte at offset 6 so all 32768 bytes
; sum to 0 (ROM-1, ROM-3; PCI 2.3 6.3.3.1.3). build.py writes the image into a 64 KB file
; twice, at 0000h and 8000h, so a board may map either half (ROM-4). The
; vendor/device IDs are the Trio64's, 5333h:8811h (PCI-IDS; ROM-2); a PCI 2.1 POST skips an image
; whose IDs do not match the card (PCI 2.3 6.3.2), so build.py --vendor/--device write another
; card's IDs. The image itself is never written at run time, so its sum stays 0 (ROM-6).
;
; Build: make vbios (src/rom/build.py, NASM 3.02, -f bin). Real-mode code for a 486 or
; later (ROM-7; src/assembly.md "Assembly conventions"): 32-bit registers where they help, no
; instruction newer than the 486, no self-modifying code (the shadowed image may be read-only).
;
; Speed (src/assembly.md "CPU targets and fast code"): fast on the 486 first, then on the Pentium,
; correct up to the Pentium 4. Readability comes first everywhere but on the hot paths: the
; text output and scrolling (text/, gfx/), the clears, fills and block moves, the DAC and font
; loads and the register writes of a mode set (mode/, palette/modepal.inc, font/fontload.inc,
; vga/hw/regs.inc). There the faster form is used and its comment says why, citing i486 PRM, P5 opt or
; Agner: REP MOVSD/STOSD for blocks, one 16-bit OUT for index and data, REP OUTSB for a DAC
; table, DEC/JNZ for loops (LOOP is 6-7 clocks on a 486), TEST with a mask rather than BT, no
; branch per pixel. No wait is timed by counting instructions: the waits read the PIT
; (hw/timer.inc), and a loop that polls the hardware has a bound on its reads only so it cannot
; hang.

bits 16
cpu 486
org 0

; The 32 KB image is three NASM sections (bin format, NASM manual 8.1.3 "Multisection Support"):
; the code from offset 0, the mode data (modedata: the mode table of mode/modes.inc and the
; tables of tables/tables.inc) ending where the fonts start, and the fonts (at the end of this
; file) in the last bytes, up to 7FFFh. So the free space of the image is one block of 00h between
; the code and the mode data (project choice: room to grow in one place); build.py prints its size
; after each build, from NASM's section map. If the code grows into the
; mode data, NASM stops with "sections overlap"; MODEDATA_BYTES and FONT_BYTES (from build.py) place
; the two.
IMAGE_BYTES equ 0x8000
section .text start=0
section modedata start=(IMAGE_BYTES-FONT_BYTES-MODEDATA_BYTES)
modedata_start:
section fonts start=(IMAGE_BYTES-FONT_BYTES)
section .text

; The chip profile (s3-trio64/764.inc or 765.inc, build.py --chip): the PCI IDs and the HAS_x
; capabilities that choose the chip's code, so no file tests a chip number (src/rom/CLAUDE.md,
; "Layers").
%ifndef PROFILE
%error "PROFILE: build with build.py --chip, which passes the chip's profile"
%endif
%include PROFILE
%include "vga/hooks.inc"         ; the contract: the capabilities and values every profile gives
%include "vga/defs.inc"

; ---------------------------------------------------------------------------
; Expansion ROM header (PCI 2.3 6.3.1.1 and 6.3.3.1, PC-compatible; ROM-1). 07h-17h are free for
; the ROM's own use; the pointer to the PCI data structure is at 18h.
; ---------------------------------------------------------------------------
        db 0x55, 0xAA           ; 00h: signature
        db 0x40                 ; 02h: initialization size, 512-byte units (32 KB)
        jmp near init           ; 03h: init entry point (3 bytes, to 06h)
        db 0                    ; 06h: checksum (patched by build.py)
        times 17 db 0           ; 07h-17h: reserved (application unique data)
        dw pcir                 ; 18h: offset of the PCI data structure
        times 4 db 0            ; 1Ah-1Dh
; The IBM mark at 1Eh (Ferraro 9, Table 9.23 "IBM Logo"): programs that test for an EGA or a
; compatible read it there. Project choice (owner, 13 December 2026), allowed by the test of ROM-14;
; asked as Q-2026-12-13-1.
        db "IBM"                ; 1Eh-20h
        times 3 db 0            ; 21h-23h: pad to the DWORD-aligned PCIR

; ---------------------------------------------------------------------------
; PCI data structure (PCI 2.3 6.3.1.2; ROM-2): 18h bytes, DWORD aligned. One 32 KB x86 image,
; the last (only) one. The class code 030000h is a VGA-compatible display controller, the chip's
; own class (T32/64 section 19): the system BIOS takes the image for the card's video BIOS,
; copies it to C0000h and runs it first.
; ---------------------------------------------------------------------------
pcir:   db "PCIR"               ; 00h: signature
        dw PCI_VENDOR           ; 04h: vendor ID, the profile's (build.py --vendor overrides)
        dw PCI_DEVICE           ; 06h: device ID, the profile's (build.py --device overrides)
        dw 0                    ; 08h: reserved (VPD pointer in PCI 2.0)
        dw 0x18                 ; 0Ah: length of this data structure
        db 0                    ; 0Ch: revision of this data structure
        db 0x00                 ; 0Dh: class code, programming interface 00h (VGA)
        db 0x00                 ; 0Eh: class code, sub-class 00h (VGA-compatible)
        db 0x03                 ; 0Fh: class code, base class 03h (display controller)
        dw 0x40                 ; 10h: image length, 512-byte units (32 KB)
        dw 0                    ; 12h: revision level of the code
        db 0                    ; 14h: code type 0: Intel x86, PC-AT compatible
        db 0x80                 ; 15h: indicator: last image
        dw 0                    ; 16h: reserved

; ---------------------------------------------------------------------------
; init: the entry the system BIOS far-calls at offset 3 (PCI 2.3 6.3.3.1.2). In real mode, from
; the RAM copy; AX = the card's PCI address (bus in AH, device/function in AL). Every register is
; kept; returns by RETF with CF = 0 (success).
;
; The steps: hook INT 10h, wait the power-up pause, run the POST steps (post/chip.inc, the order
; of POST-40), set mode 03h through our own INT 10h (the power-on mode on a colour display,
; POST-34), print the sign-on (POST-39), lock the S3 registers again (POST-8) and point the index
; registers at standard registers (CONV-14), and hold the screen about 1.9 s, silently, so the
; sign-on can be read before the system BIOS goes on.
;
; The power-up pause: at least 2 ms, measured on the PIT, before the first access to the chip,
; so the DRAM and the chip are ready after power-on. The DRAM sheets of the boards ask for at
; most 500 us after VCC before the memory is relied on (POST-41: 100 us HM514260A, 200 us
; TC514256AP and the Vitelic parts, 500 us M5M44260CJ), and the ROM must make sure of it itself
; rather than count on the system BIOS's time before the call. The 2 ms is the owner's choice
; (28 November 2026): four times the DRAM's longest, and room for the chip, the Trio64V+ above
; all, to come up after reset; neither data book gives a time for that. 4800 counts of channel
; 0 last at least 2 ms whether it counts by 1 or by 2 (pit_delay, hw/timer.inc). Every call
; waits: it costs 2 to 4 ms and no flag is needed to skip it.
;
; Every call runs the whole POST, cold or warm (POST-27, POST-34): the memory clock, the S3 state
; and mode 03h are set again even when INT 10h already points at an int10 of ours (a BIOS may call
; the entry twice, the old PCI BIOS convention). Two steps are first-call only, by init_once: the
; INT 10h hook, because hooking again would save our own handler as the system BIOS's (INT 42h,
; TAB-30) and AH values we pass on would loop; and the 1.9 s hold, because the sign-on of the first
; call has been read by then (project choice). The entry does not test CF, because not every
; system BIOS sets it for the first call (project choice; PCI 2.3 6.3.3.1.2). A warm reset puts the
; system BIOS's INT 10h vector back, so the next call is a first call again. No flag in RAM: the
; BIOS data area outside the video fields is not ours (BDA-20, issue #86).
; The image is never written (ROM-6): all state lives in RAM or on the stack.
; ---------------------------------------------------------------------------
INIT_AX equ 18                  ; [bp+INIT_AX] = AX at entry: PUSHA (8 words), DS, ES
POWER_UP_PAUSE equ 4800         ; PIT counts: at least 2 ms in mode 2 or 3 (2386 PIT clocks)
INIT_AGAIN equ -2               ; [bp+INIT_AGAIN] = FFFFh when POST ran already since the last reset

init:   pusha
        push ds
        push es
        mov bp, sp
        call init_once          ; CF = 1: POST ran already since the last reset
        sbb ax, ax
        push ax                 ; [bp+INIT_AGAIN]
        jnz .again              ; INT 10h is ours already: not hooked twice
        call hook_int10
.again: push cs
        pop ds                  ; DS = the ROM, for the sign-on strings
        mov cx, POWER_UP_PAUSE
        call pit_delay          ; POST-41: the power-up pause
        call post_wake          ; POST-2, POST-3, POST-35
        call post_dclk_pll      ; project choice: restart the pixel clock PLL (#182)
        mov bx, [bp+INIT_AX]
        call post_pci           ; POST-1, POST-9; CF = 1: not our device
        call post_linear        ; POST-11, POST-13
        call post_engine_wait   ; project choice: a warm boot's engine command ends first
        call post_mmio_off      ; POST-40, POST-31, POST-36r: A0000h is video memory (#330)
        call post_mclk          ; POST-21 to POST-27, POST-29
        call mem_size           ; POST-41, POST-14 to POST-17
        call post_engine        ; POST-30 to POST-33
        call post_s3_state      ; POST-36
%if HAS_STREAMS
        call post_streams       ; POST-49: MM81EC, at POST only (#372)
%endif
        call post_bda           ; POST-37
        mov ax, 0x0003          ; mode 03h, cleared (POST-34)
        int 0x10
        call signon             ; POST-39
        call post_lock          ; POST-8, CONV-14
        cmp word [bp+INIT_AGAIN], 0
        jne .done               ; a repeated call: no second hold
        mov cx, 73              ; 73 x 54.9 ms: 4.01 s, so the sign-on can be read on an LCD that
                                ;   takes a second or two to show the picture after power-on
                                ;   (owner, 13 December 2026; 1.92 s from 28 November)
        call hold
.done:  mov sp, bp              ; drop INIT_AGAIN
        pop es
        pop ds
        popa
        clc                     ; CF = 0: success
        retf

; init_once: CF = 1 if this ROM's POST already ran since the last reset, that is if INT 10h points
; at int10 in some copy of the image (C000h-EFFFh); otherwise CF = 0. The vector is the only
; mark: it is ours once hook_int10 has run, and the system BIOS sets its own at every reset (BDA-20
; leaves us no byte of RAM for a flag, issue #86). Clobbers: AX.
init_once:
        push ds
        xor ax, ax
        mov ds, ax              ; DS = 0000h: the interrupt vectors
        cmp word [VEC_INT10], int10
        jne .first
        cmp word [VEC_INT10+2], 0xC000
        jb .first
        cmp word [VEC_INT10+2], 0xF000
        jae .first
        pop ds
        stc
        ret
.first: pop ds
        clc
        ret

; hook_int10: INT 42h = the system BIOS's INT 10h handler that we replace (TAB-30), INT 10h = our
; handler in the copy the system BIOS runs (CS). Clobbers: EAX.
hook_int10:
        push ds
        xor ax, ax
        mov ds, ax
        pushf
        cli                     ; no INT 10h through a half-written vector
        mov eax, [VEC_INT10]
        mov [VEC_INT42], eax
        mov word [VEC_INT10], int10
        mov [VEC_INT10+2], cs
        popf
        pop ds
        ret

; set_vector: the interrupt vector at 0000:DI = DX:AX, written with interrupts off so that no
; interrupt sees half of it (POST, the mode set and AH=11h set the font vectors with it).
; Kept: everything.
set_vector:
        push ds
        push word 0
        pop ds
        pushf
        cli
        mov [di], ax
        mov [di+2], dx
        popf
        pop ds
        ret

%include "vga/hw/regs.inc"
%include "hw/timer.inc"
%include "hw/engine.inc"
%include "post/chip.inc"
%include "post/memsize.inc"
%include "post/s3state.inc"
%include "post/signon.inc"
%include "int10.inc"
%include "mode/modes.inc"
%include "mode/modeset.inc"
%include "mode/vgaregs.inc"
%include "mode/clear.inc"
%include "mode/bda.inc"
%include "mode/s3regs.inc"
%include "palette/modepal.inc"
%include "palette/cgapal.inc"
%include "palette/attr.inc"
%include "palette/dac.inc"
%include "font/fontload.inc"
%include "font/font.inc"
%include "text/cursor.inc"
%include "text/text.inc"
%include "text/tty.inc"
%include "gfx/gfx.inc"
%include "gfx/scroll.inc"
%include "gfx/planar.inc"
%include "gfx/col256.inc"
%include "gfx/cga.inc"
%include "gfx/pixel.inc"
%include "gfx/vesa.inc"
%include "gfx/vesadraw.inc"
%include "gfx/vesascroll.inc"
%include "info/alt.inc"
%include "info/info.inc"
%include "info/prtsc.inc"
%include "state/state.inc"
%include "state/hwstate.inc"
%include "state/svga.inc"
%include "vbe/vbe.inc"
%include "vbe/pm.inc"
%if HAS_DDC
%include "vbe/ddc.inc"
%endif
chip_code                       ; the profile's family and chip code (empty so far)
section modedata
%include "tables/tables.inc"
chip_data                       ; the profile's family mode data (empty so far)
section .text

; ---------------------------------------------------------------------------
; ROM fonts: the VGA built-in fonts of Joseph (Yossi) Gil's FNTCOL16 collection, version 1.6,
; fetched from its public origin and checked against the allowlist hashes by src/rom/gilfonts.py
; (build.py passes the folder to NASM with -i). 256 glyphs each, one byte per scan line, bit 7
; the leftmost pixel (Ferraro 6.2). Gil's notice, COPYLEFT.TXT, governs their use and ships next
; to the ROM. The 9-dot alternate tables (TAB-10: code byte, 14 or 16 glyph bytes, ..., 00h) are
; NOT Gil's: they are our modification, glyphs of VGA-ROM.F14 widened by the rule in
; gilfonts.py. The 8x16 table is ROM8X16.BIN, VGA-ROM.F16 with the 18 characters Gil draws 8
; columns wide there (and 7 in VGA-ROM.F14) narrowed by one column, also our modification; the
; 9x16 table holds Gil's unmodified wide forms of them. The IBM layout: 8-dot fonts, wide
; alternates for the 9-dot modes (FONTS.TXT says which tables are whose, next to the ROM).
;
; They are the last bytes of the 32 KB image, their own section ending at 7FFFh, with the mode
; data right below them (see the sections at the top). build.py passes their total size in
; FONT_BYTES.
; ---------------------------------------------------------------------------
section modedata
MODEDATA_BYTES equ $ - modedata_start
;
; The alternate tables come first, so the three full fonts, 9728 bytes together, end at 7FFFh and
; each starts on a multiple of 4: font_copy loads them into plane 2 as dwords (font/fontload.inc).
section fonts
alt9x14:  incbin "ALT9X14.BIN"   ; 9x14 alternates (AX=1130h BH=05h)
alt9x16:  incbin "ALT9X16.BIN"   ; 9x16 alternates (AX=1130h BH=07h): Gil's wide glyphs
font8x8:  incbin "VGA-ROM.F08"   ; 2048 bytes
font8x14: incbin "VGA-ROM.F14"   ; 3584 bytes
font8x16: incbin "ROM8X16.BIN"   ; 4096 bytes: VGA-ROM.F16, 18 glyphs narrowed (ours)
