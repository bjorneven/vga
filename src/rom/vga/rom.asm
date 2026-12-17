; vga/rom.asm - reinVGA, the clean-room video BIOS for the S3 Trio64 (86C764) and Trio64V+
; (86C765): a PCI option ROM that brings the chip up at power-on and provides the INT 10h video
; services of a VGA BIOS. One source, an image for each chip by its profile (s3-trio64/764.inc,
; 765.inc; build.py --chip), each running on either chip of the family.
; Layer: generic
;
; ===========================================================================================
; Provenance
; ===========================================================================================
; This ROM is written from scratch on the clean side of the project's clean room
; (cleanroom-process.md, cleanroom-facts/common/clean-room.md). Its only inputs are:
;   - the cleared behaviour specification in cleanroom-facts/common/ (the general rules) and
;     cleanroom-facts/s3/ (those of the S3 Trio64 family), rules with IDs, each naming its public
;     source, and
;   - the public standards and data books the specification cites, ranked in
;     cleanroom-facts/common/cleanroom/readings.md.
; It contains no code, tables, strings, labels, routine structure or comments of any vendor's
; video BIOS, and was not written from a disassembly or from any vendor's BIOS source material.
; Where it must match what programs expect of a VGA BIOS, the values come from public sources
; (IBM's published tables via VGATEST, the S3 data book, RBIL, Ferraro) or from a formula. By
; owner decision ROM-NAMES (rule ROM-10), neither this source nor the image names a BIOS vendor;
; they name only the chip maker and the chip, which programs use to identify the card.
;
; Every "why" in the comments points at its source, so a reader (or a leak reviewer) can check
; that each choice comes from the clean side. The citation forms:
;   POST-n, CONV-n, ROM-n         spec A: cleanroom-facts/common/cleanroom/spec-a-post.md (the
;                                 general rules) and cleanroom-facts/s3/cleanroom/spec-a-post.md
;                                 (the S3 ones); each spec is split so, a rule ID lives in one half
;   MODE-101 to MODE-162          spec B: cleanroom-facts/{common,s3}/cleanroom/spec-b-modeset.md
;   MQ-n                          spec B's open questions (its section "Open questions")
;   VBE-n, S3M-n, OEM-n           spec C: cleanroom-facts/{common,s3}/cleanroom/spec-c-vbe.md
;   Bxx-n (B00-, B0E-, B12.30-...), the standard VGA BIOS rules, one family per INT 10h function:
;   MODE-1 to MODE-28, TAB-n,     cleanroom-facts/common/bios-rules.md
;   BDA-n
;   T64-xxx-n, VP-xxx-n,          chip rules: cleanroom-facts/s3/chip-rules.md ("Conventions",
;   PLL-n, CLK-n, MEM-n,          IDs: T64- the Trio32/64 book, VP- the Trio64V+ book, no prefix
;   REG-n, ENG-n, PCI-IDS         more than one chip; PCI-IDS the pci.ids database, readings.md
;                                 row 2a)
;   FD-n                          FreeDOS 1.4's needs: cleanroom-facts/common/cleanroom/freedos-1.4.md
;   decision X, A-n, M1-xxx       an owner decision, as the rule that cites it records it (spec A,
;                                 bios-rules); M1-xxx also cleanroom/milestone-calls.md
;   open question n               an open question of a rule file, named with its file and
;                                 section; the code's answer is a project choice
;   T32/64 n.n, T32/64 CRnn       S3 Trio32/Trio64 data book, March 1995, section or register
;                                 (datasheets/s3/pdf/DB014-B_Trio32_Trio64_Graphics_Accelerators_
;                                 Mar1995.pdf)
;   V+ n.n, V+ CRnn, V+ MMFFnn    S3 Trio64V+ data book DB018-A, July 1995, section or register
;                                 (datasheets/s3/pdf/DB018-A_Trio64V+_Integrated_Graphics_Video_
;                                 Accelerator_Jul95.pdf; extract cleanroom-facts/s3/cleanroom/
;                                 primary-extracts/trio64vplus-serial-port-and-mmio-window.md)
;   I2C n.n                       NXP UM10204, the I2C-bus specification, section or table
;                                 (extract cleanroom-facts/common/cleanroom/primary-extracts/
;                                 i2c-bus-standard-mode.md)
;   PCI 2.3 n.n                   PCI Local Bus Specification 2.3 (standards/pci/pci23.pdf;
;                                 extract cleanroom-facts/common/cleanroom/primary-extracts/)
;   Ferraro n.n                   R. F. Ferraro, Programmer's Guide to the EGA, VGA, and Super
;                                 VGA Cards, 3rd edition, 1994, section, table or figure
;   RBIL                          Ralf Brown's Interrupt List, release 61 (standards/rbil-all/):
;                                 INTERRUP.A for INT 10h, MEMORY.LST for the BIOS data area
;   IBM                           IBM PS/2 and PC BIOS Interface Technical Reference, April 1987,
;                                 section, page or figure
;   VBE12 n.n, VBE20 n.n          VESA BIOS Extension 1.2 (standards/vesa/vbe12.txt), and 2.0
;                                 (standards/vesa/vbe20.pdf) for the definitions 1.2 shares
;   VBEPM n.n.n                   VESA BIOS Extensions / Power Management 1.0, February 1994
;                                 (standards/vesa/VBEPM10.pdf), section
;   DPMS page                     "PC Monitor DPMS specification explanation" (standards/vesa/
;                                 DPMS monitor specification.html; readings.md row 15): the sync
;                                 lines of each power state
;   DMT                           VESA Display Monitor Timing 1.0 rev. 13 (standards/vesa/
;                                 VESA-DMT-1.13.pdf; public copy at glenwing.github.io/docs)
;   VGATEST                       PC Tech Journal's VGA Compatibility Test, November 1988
;   VGADOC xx.TXT                 Finn Thoegersen's VGADOC 4b (standards/thoegersen/, readings.md
;                                 row 11), the chip's file (S3.TXT), as spec B cites it (MODE-131)
;   V53C16256H, V53C16258H, ...   the DRAM data sheets of the parts fitted on the cards
;                                 (datasheets/dram/; POST-41)
;   PoC notes                     cleanroom-facts/s3/86c764-rom.md, the allowlisted notes of the
;                                 project's first option ROM (the init call, the PIT, port 61h)
;   project choice                no public source settles it; the rule says why it was chosen
;   owner, date                   an owner's choice, recorded in the issue or the notes
;   issue #n                      the project's GitHub issue: a card run with this ROM or an
;                                 owner's choice
;   Q-yyyy-mm-dd-n                a question to the dirty side about that choice
;                                 (return/dirty-side-questions.md)
; CPU and assembler references, for speed and syntax choices only (not behaviour sources):
;   src/assembly.md "section"     the project's CPU and coding rules
;   i486 PRM                      Intel486 Microprocessor Family Programmer's Reference Manual,
;                                 the instruction timing appendix and the real-address mode
;                                 chapter (why a faster instruction form is chosen)
;   P5 opt                        Intel's Pentium processor optimization manual (pairing, branch
;                                 prediction)
;   Agner                         Agner Fog, "Instruction tables" (clock counts across CPUs)
;   NASM manual n.n.n             the NASM 3.02 manual (the output format and its sections)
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
; still use them (Ferraro chapter 2 and 3.2 for the adapters; chapter 6 text modes, chapter 7
; graphics modes, chapter 8 colour, chapter 10 the registers, chapter 11 the BIOS calls). A chip
; is a VGA with extensions; its data book says how to start it and which extensions must be put
; back to VGA values (on the S3 Trio64: T32/64 section 11 "Software Setup", section 12 "VGA
; Compatibility"), which its family's code does (s3-trio64/).
;
; ===========================================================================================
; The files (src/rom/): one topic per file, in topic folders inside the folder of their layer
; (src/rom/CLAUDE.md, "Layers"); make layers (src/rom/layers.py) checks the rules
; ===========================================================================================
; The generic layer, vga/: what any VGA does, and the VBE frame. This file includes them, in
; this order:
;   (here)              the option ROM header, the PCI data structure, init (the POST outline),
;                       the interrupt vectors
;   hooks.inc           the contract: the capabilities, the values and the chip_ hooks a family
;                       gives generic code
;   defs.inc            names: ports, BIOS data area fields, vectors, the INT 10h caller frame;
;                       macros
;   hw/regs.inc         register access: CRTC, sequencer, graphics and attribute controllers,
;                       register blocks, the screen bit, PCI
;   hw/timer.inc        PIT waits and the speaker
;   post/bda.inc        the BIOS data and vectors POST leaves, the indexes at its end
;   post/signon.inc     the sign-on and the teletype print routines
;   int10.inc           the INT 10h entry and the dispatch table by AH
;   mode/               the modes and AH=00h, 0Fh, the mode set: modes.inc (the standard modes
;                       and their memory models, the VESA modes' rows; where a page, a cell or a
;                       character cell is in video memory), modeset.inc (AH=00h, 0Fh; the order
;                       of a mode set), vgaregs.inc (the standard registers), clear.inc (the
;                       clear of video memory), bda.inc (the BIOS data of the mode)
;   palette/            colour: modepal.inc (the palette steps of a mode set), cgapal.inc
;                       (AH=0Bh), attr.inc and dac.inc (AH=10h)
;   font/               fonts: fontload.inc (plane 2 at a mode set), font.inc (AH=11h)
;   text/               the text modes: cursor.inc (AH=01h-05h), text.inc (AH=06h-0Ah),
;                       tty.inc (AH=0Eh, 13h)
;   gfx/                the same in the graphics modes, and the pixels: gfx.inc, scroll.inc,
;                       planar.inc, col256.inc, cga.inc, pixel.inc; vesa.inc and vesadraw.inc in
;                       the VESA packed and direct colour modes (issues #74, #77)
;   info/               alt.inc (AH=12h), info.inc (AH=1Ah, 1Bh), prtsc.inc (INT 05h)
;   state/              state.inc (AH=1Ch and 4F04h's classes), hwstate.inc (the hardware class)
;   vbe/                AH=4Fh, VBE 1.2: vbe.inc (4F00h-4F08h), pm.inc (4F10h, VBE/PM), ddc.inc
;                       (4F15h, VBE/DDC, with HAS_DDC) or ddcnone.inc (without), vesamodes.inc
;                       (the VESA modes' rows, written by vesaparm.py)
;   tables/             the published tables: tables.inc, vgaparm.inc (the video parameter table),
;                       dac256.inc (the mode 13h palette)
; The S3 Trio64 family, s3-trio64/: the profile (PROFILE, first) brings it in with its chip_code
; macro, after the generic code (family.inc includes the rest):
;   764.inc, 765.inc    the profiles: the PCI IDs, the chip values, the HAS_x capabilities
;   family.inc          the family's include list
;   hooks.inc, defs.inc the family's own capabilities and values; its port names
;   hw/                 ext.inc (the keys, the write protections, the wake-up), engine.inc (the
;                       graphics engine's steps)
;   post/               chip.inc (chip_post: the chip's POST steps), memsize.inc, s3state.inc
;                       (the engine, the S3 registers after POST, chip_lock), signon.inc (the
;                       chip's lines of the sign-on)
;   mode/               s3regs.inc (the S3 registers of a mode set), clear.inc (the clear of a
;                       VESA graphics mode)
;   state/              svga.inc (4F04h's Super VGA class)
;   gfx/                vesa.inc (the VESA output's registers and bank), vesascroll.inc (its
;                       scroll with the graphics engine)
;   vbe/                vbe.inc (the window, line, start, memory size, DAC width), pm.inc (the
;                       syncs of VBE/PM), vesaregs.inc (the S3 registers of each VESA mode)
;   765/                the 86C765's own: ddcserial.inc, the DDC lines through its serial port
;                       (HAS_DDC_SERIAL)
; and at the end of the image, below 8000h:
;   the mode data  std_modes (vga/mode/modes.inc) and the VESA modes (vga/vbe/vesamodes.inc and
;                  s3-trio64/vbe/vesaregs.inc, written by vesaparm.py from DMT and IBM timings),
;                  the S3 registers of a VGA mode and of the enhanced VESA modes
;                  (s3-trio64/mode/s3regs.inc), the VBE blocks (vga/vbe/vbe.inc), and
;                  vga/tables/tables.inc: the published tables (save pointer table, DCC table,
;                  the video parameter table vga/tables/vgaparm.inc, the mode 13h palette
;                  vga/tables/dac256.inc)
;   the fonts      incbin, from build/fonts (the last lines of this file)
;
; How a call travels, for a first reading: int10 (vga/int10.inc) saves the caller's registers and
; jumps by AH to a function; the function asks vga/mode/modes.inc what the current mode is, works on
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
; vendor/device IDs are the profile's (PCI_VENDOR, PCI_DEVICE: the Trio64's 5333h:8811h for both
; images; PCI-IDS; ROM-2); a PCI 2.1 POST skips an image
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
; loads and the register writes of a mode set (mode/, vga/palette/modepal.inc, vga/font/fontload.inc,
; vga/hw/regs.inc). There the faster form is used and its comment says why, citing i486 PRM, P5 opt or
; Agner: REP MOVSD/STOSD for blocks, one 16-bit OUT for index and data, REP OUTSB for a DAC
; table, DEC/JNZ for loops (LOOP is 6-7 clocks on a 486), TEST with a mask rather than BT, no
; branch per pixel. No wait is timed by counting instructions: the waits read the PIT
; (vga/hw/timer.inc), and a loop that polls the hardware has a bound on its reads only so it cannot
; hang.

bits 16
cpu 486
org 0

; The 32 KB image is three NASM sections (bin format, NASM manual 8.1.3 "Multisection Support"):
; the code from offset 0, the mode data (modedata: the mode table of vga/mode/modes.inc and the
; tables of vga/tables/tables.inc) ending where the fonts start, and the fonts (at the end of this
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
; The IBM mark at 1Eh (Ferraro 9.5.1, Table 9.23 "IBM Logo"): programs that test for an EGA or a
; compatible read it there. Allowed, not required (ROM-9 at 1Eh-20h; ROM-10 makes it the one exception
; to "no BIOS vendor name": it names IBM as the compatibility mark, not as the ROM's maker; decision
; ROM-IBM, 15 December 2026, the answer to Q-2026-12-13-1). ROM-14 (no board maker or board name in
; the first 320 bytes) is read as not covering it: IBM is not a maker of these boards (owner,
; 17 December 2026, issue #415).
        db "IBM"                ; 1Eh-20h
        times 3 db 0            ; 21h-23h: pad to the DWORD-aligned PCIR

; ---------------------------------------------------------------------------
; PCI data structure (PCI 2.3 6.3.1.2; ROM-2): 18h bytes, DWORD aligned. One 32 KB x86 image,
; the last (only) one. The class code 030000h is a VGA-compatible display controller, the chip's
; own class (T32/64 section 19): the system BIOS takes the image for the card's video BIOS,
; copies it to C0000h (PCI 2.3 6.3.3.1.1) and scans it first (IBM page 4-12: C0000h-C7FFFh).
; ---------------------------------------------------------------------------
pcir:   db "PCIR"               ; 00h: signature
        dw PCI_VENDOR           ; 04h: vendor ID, the profile's (build.py --vendor overrides)
        dw PCI_DEVICE           ; 06h: device ID, the profile's (build.py --device overrides)
        dw 0                    ; 08h: reserved (the VPD pointer in earlier PCI revisions)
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
; init: the entry the system BIOS far-calls at offset 3 (PCI 2.3 6.3.3.1, 6.3.3.1.1). In real
; mode, from the RAM copy; AX = the card's PCI address (bus in AH, device/function in AL; PCI 2.3
; 6.3.3.1.2). Every register is kept; returns by RETF with CF = 0, success (project choice, as the
; PoC notes, "What the code relies on").
;
; The steps: hook INT 10h, run the chip's POST steps (chip_post, the family's: the power-up pause
; and the steps of POST-40), fill the BIOS data (POST-37), set mode 03h through our own INT 10h
; (the power-on mode on a colour display, POST-34), print the sign-on (POST-39), lock the chip's
; registers again (chip_lock, POST-8) and point the index registers at standard registers
; (CONV-14), and hold the screen about 4 s, silently, so the sign-on can be read before the system
; BIOS goes on.
;
; Every call runs the whole POST, cold or warm (POST-27, POST-34): the memory clock, the chip's state
; and mode 03h are set again even when INT 10h already points at an int10 of ours (a BIOS may call
; the entry twice, the old PCI BIOS convention of the PoC notes). Two steps are first-call only, by
; init_once: the INT 10h hook, because hooking again would store our own handler as the system
; BIOS's in INT 42h (TAB-30); and the 4 s hold, because the sign-on of the first call has been read
; by then (project choice). The entry does not test CF, because not every system BIOS sets it for
; the first call (project choice, as the PoC notes; PCI 2.3 6.3.3.1.2 gives only the AX contents,
; nothing of CF). A warm reset puts the system BIOS's INT 10h vector back, so the next call is a
; first call again. No flag in RAM: the BIOS data area outside the video fields is not ours
; (BDA-20, issue #86).
; The image is never written (ROM-6): all state lives in RAM or on the stack.
; ---------------------------------------------------------------------------
INIT_AX equ 18                  ; [bp+INIT_AX] = AX at entry: PUSHA (8 words), DS, ES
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
        mov bx, [bp+INIT_AX]
        call chip_post          ; the chip's steps: the pause, the wake-up, PCI, clocks, memory
        call post_bda           ; POST-37
        mov ax, 0x0003          ; mode 03h, cleared (POST-34)
        int 0x10
        call signon             ; POST-39
        call chip_lock          ; POST-8
        call post_indexes       ; CONV-14
        cmp word [bp+INIT_AGAIN], 0
        jne .done               ; a repeated call: no second hold
        mov cx, 73              ; 73 x 54.9 ms: 4.01 s, so the sign-on can be read on an LCD that
                                ;   takes a second or two to show the picture after power-on
                                ;   (project choice: owner, 13 December 2026; 1.92 s from 28
                                ;   November)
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
%include "vga/hw/timer.inc"
%include "vga/post/bda.inc"
%include "vga/post/signon.inc"
%include "vga/int10.inc"
%include "vga/mode/modes.inc"
%include "vga/mode/modeset.inc"
%include "vga/mode/vgaregs.inc"
%include "vga/mode/clear.inc"
%include "vga/mode/bda.inc"
%include "vga/palette/modepal.inc"
%include "vga/palette/cgapal.inc"
%include "vga/palette/attr.inc"
%include "vga/palette/dac.inc"
%include "vga/font/fontload.inc"
%include "vga/font/font.inc"
%include "vga/text/cursor.inc"
%include "vga/text/text.inc"
%include "vga/text/tty.inc"
%include "vga/gfx/gfx.inc"
%include "vga/gfx/scroll.inc"
%include "vga/gfx/planar.inc"
%include "vga/gfx/col256.inc"
%include "vga/gfx/cga.inc"
%include "vga/gfx/pixel.inc"
%include "vga/gfx/vesa.inc"
%include "vga/gfx/vesadraw.inc"
%include "vga/info/alt.inc"
%include "vga/info/info.inc"
%include "vga/info/prtsc.inc"
%include "vga/state/state.inc"
%include "vga/state/hwstate.inc"
%include "vga/vbe/vbe.inc"
%include "vga/vbe/pm.inc"
%if HAS_DDC
%include "vga/vbe/ddc.inc"
%else
%include "vga/vbe/ddcnone.inc"  ; 4F15h without DDC lines (VBE-84)
%endif
chip_code                       ; the profile's family and chip code (s3-trio64/family.inc)
section modedata
%include "vga/tables/tables.inc"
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
; each starts on a multiple of 4: font_copy loads them into plane 2 as dwords (vga/font/fontload.inc).
section fonts
alt9x14:  incbin "ALT9X14.BIN"   ; 9x14 alternates (AX=1130h BH=05h)
alt9x16:  incbin "ALT9X16.BIN"   ; 9x16 alternates (AX=1130h BH=07h): Gil's wide glyphs
font8x8:  incbin "VGA-ROM.F08"   ; 2048 bytes
font8x14: incbin "VGA-ROM.F14"   ; 3584 bytes
font8x16: incbin "ROM8X16.BIN"   ; 4096 bytes: VGA-ROM.F16, 18 glyphs narrowed (ours)
