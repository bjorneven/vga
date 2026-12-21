; S3TESTS.COM - the clean tests of an S3 Trio64-family video BIOS against the chip's data books: 386+
;
; The chip half of what VALIDATE.COM tested until 2 December 2026 (issue #253): VALIDATE now holds
; the chip-free checks (the IBM VGA registers, the VESA BIOS), and this tool every check that reads an
; S3 register or judges against an S3 data book. The two are run one after the other (RUNTESTS.BAT);
; between them every check VALIDATE had is still made (the table below).
;
; EVERY expectation in this tool comes from a public source or is pure observation: the chip data
; books (fact-base/s3/chip-rules.md), the VESA VBE 2.0 specification, VESA DMT,
; the PCI specification, or zero-error/observation checks. No expected value, tolerance, table or
; observation comes from a vendor BIOS image. The tolerances are project test choices, as VALIDATE's:
; a measured refresh within 2 % (at least 1 Hz) of the rate the CRTC and clock registers predict, a
; factor 2 either way a WARN (a doubled or halved scan), a measured 4F14h rate within 1.5 Hz. This
; tool IS allowed for the clean-room implementation team
; (fact-base/common/cleanroom/allowlist.md). It runs on any ROM - a stock BIOS, a clean ROM or ours -
; on every chip of the family (chipfind, src/tools/common/chip.inc); on a chip it does not classify no
; chip limit is judged.
;
; What moved from VALIDATE (its line or bit then -> the line here; the bit values are kept):
;   post   S3 Chip ID, S3 MCLK SR10 SR11, S3 CR36 memory type (phase 1, INFO and WARN 02), MCLK PLL
;          (SR10/SR11) vs datasheet, SR1A bit 4 (FCTD) set at POST, PCI subsystem ID: ROM 40h, CR81-84
;          -> the same lines
;   core   Engine fill: column, row (INFO, #157); Planar scroll S3 6Ah -> the same lines
;   setup  the S3 registers of the 'Initial state' line -> 'Initial S3 state' (INFO); the S3
;          registers of the mode 03 baseline and fail 4 of 'Mode 03 after all tests vs baseline'
;          (an S3 extension on) -> this tool's lines of the same names
;   vgamodes, pass2   fail 4 of every 'Mode xxh' and Mode X line and of 'Text 80x50' (an S3 extension
;          still on after the mode set, vgaext) -> 'Mode xxh' lines in category S3 (fail 4; in pass 2
;          also fail 80, the VESA mode set before refused, pvchk)
;   vesamodes  'Standard modes 100-107,110-11A listed' WARN 01 on the Trio64V2 -> 'Standard modes
;          listed (Trio64V2 rule)'; 'VESA lines: rules of other chips' SKIP; on 'VESA mmmm' the
;          bits 100 200 400 800 1000 and every warn bit (1 2 4 8 10 20 40 80), the DCLK, the line
;          frequency and the HS/HB pulses -> 'VESA mmmm' in category S3; on 'VESA mmmm linear' fail 800
;          and warn 20 (mapchk) -> 'VESA mmmm linear' in category S3; 'AH=00 6Ah = VESA 0102' (and its
;          INFO on other chips) -> the same line
;   vesafn  '4F08 DAC width (6 bit hardware)' -> '4F08 DAC 6 bit only'; the CR13/CR51 part of fail 1
;          of '4F06 logical width' -> '4F06 1024 pitch in CR13/CR51/CR43'; the CR0C/CR0D/CR69 part of
;          fail 1 of '4F07 start incl. CR69 above 256K' -> '4F07 start in CR0C/CR0D/CR69'; the S3
;          registers of fail 2 of '4F04 save/restore round trip' -> '4F04 save/restore: S3 registers';
;          'VRAM all banks, 2 patterns (MCLK)' and its /Q -> the same; the CR6A part of fail 2 and 8 and
;          the CR31/CR35/CR51/CR6A part of fail 20 and 80 of 'VBE window B, 4F05-4F07 in std modes' ->
;          'VBE window B, std modes: S3 registers'; fail 2 and the SR0D part of fail 4 of '4F10 power
;          management (DPMS)' -> '4F10 DPMS sync control (SR0D)'; '4F14 S3 OEM functions', 'DCLK VCO at
;          every refresh rate' -> the same lines
;   bench  fail 2 of '4F07 display start near the end of memory' -> '4F07 start near the end: CRTC';
;          WARN 01 of 'Planar 102h pages past 256 KB/plane (CR6A)' -> 'Planar 102h pages: CR6A bank'
;   Not moved: the VGA BIOS function tests (biosfn) read no S3 register; their 'call unlock' was only
;   for the register snapshots, which VALIDATE takes of the standard registers.
;
; What runs (one run, two phases; groups as VALIDATE's):
;     post       chip ID (INFO), POST MCLK and memory type (phase 1), the memory above TotalMemory
;                (memabove, issue #331: PASS on our ROM; a SKIP line where no larger size exists),
;                MCLK PLL, SR1A, PCI subsystem ID
;     core       engine fill speed (INFO), planar scroll in S3 mode 6Ah
;     vgamodes   every VGA mode (vgaref.inc), the Mode X family and 80x50 text: S3 extensions off
;     vesamodes  the Trio64V2 mode list rule, every listed VESA mode banked and linear against the
;                data book rules, the S3 mode 6Ah via AH=00h on the Trio64V2, 49h and 4Bh on the
;                other chips (issue #280); there also 4F02h with BH = 0 and 49h, 4Bh (S3M-4) and the
;                S3 VBE numbers 0201h, 0203h (S3M-7). Expected on the current ROM: PASS, 4F03h
;                returning 0101h/0103h (S3M-7 amended by decision S3-2XX-2, Q-2026-12-05-1)
;     vesafn     4F08 6 bits, 4F06 pitch, 4F07 start, 4F04 S3 registers, the VRAM test (unless /Q),
;                window B and 4F05h-4F07h in standard modes, DPMS sync, 4F14h, the DCLK VCO
;     bench      the 4F07 start near the end of memory in the CRTC, the planar 102h pages in CR6A
;     764, 765   the chip groups (issue #293): the display FIFO M (CR54) of every packed and direct
;                colour VESA mode: against the most the FIFO allows, in the Trio64's units (764, on a
;                Trio64), or CR54 = 30h, the one value of MODE-153 (765, on a Trio64V+, the LPB mode
;                taken; issue #364); on any other chip one SKIP line each. Expected on the current
;                ROM: PASS (s3_fifo), but INFO for 107h on the 2 MB Trio64 cards, whose chip shows
;                CR54 bit 0 there (issue #311). 765 also reads
;                the Streams Processor registers MM8180-MM81FC (issue #314) as found and after the
;                mode sets 03h, 12h, 13h, 101h, 8111h and 8114h: MM81EC 3000h and kept, the others
;                with a power-on value kept; those without one (undefined, V+ 21) on an INFO line
;                (issue #325); and with the first read MMFF00: the LPB off (issue #424). Expected
;                on the current ROM: PASS and the INFO line (s3_streams)
;     pass2      the VGA modes set right after a VESA mode: S3 extensions off
;   Setup (the initial S3 state, the mode 03h S3 baseline, VRAM zeroed) and cleanup (mode 03h S3
;   registers vs the baseline, the S3 extensions off) run in every run. Every line but the INFO
;   lines is expected to PASS on the current ROM (it does not offer 0106, whose DCLK is above the
;   Trio64 maximum).
;
; Usage
;   S3TESTS [/Q] [/V] [/S] [/G tag[,tag...]] [/O reg] > S3TESTS.LOG
;   /H (or /?) prints the parameters and the monitor note.
;   /S  silent: no start notice and monitor warning on stderr, no key press (for batch runs).
;   /Q  skip the 2 MB VRAM test.  /V  debug log in S3TESTS.DBG (records: src/tools/common/vdebug.inc).
;       /V also runs the DDC wiring probe on a Trio32, Trio64 or Trio64V+ (ddcprobe: D:DDC and
;       D:DDCGOP records, nothing on stdout; issue #282, from cleanroom export 94d83ea).
;   /O  a register override after every VESA mode set (4F02h with a mode number of 100h or more that
;       returns 004Fh) and every S3 extended mode set (AH=00h, AL bits 6-0 above 13h), never in the
;       standard modes 00h-13h: /O CR31+04 sets CR31 bit 2, /O SR15-80 clears SR15 bit 7, /O CR54=18
;       writes CR54 (SRxx, CRxx, GRxx or ARxx, hex; ARxx only with =). Up to 8, repeat /O; one log line
;       names them. A bench switch, not a test: the tests see the overridden registers. It hooks
;       INT 10h for the run (ovi10). Issue #282, from VALIDATE of cleanroom export 94d83ea.
;   /G tag[,tag...]  run only these test groups (above); /G may be given more than once, an unknown
;   tag is a bad argument. A group left out is one SKIP line.
;   When stdout is a file, every test line is written and committed before the next test starts.
;   Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = the environment check failed (no test ran):
;   INT 10h must lead to the video BIOS with no resident program in between but VGALOG (envchk,
;   src/tools/common/toolbox.inc; 'Environment check OK' after the header).
;   Monitor: the test sets line frequencies up to 91 kHz (1280x1024 at 85 Hz in the 4F14 refresh
;   test) and 75 kHz (1600x1200 at 60 Hz), and the DPMS test stops the syncs for a moment. LCDs
;   refuse what they cannot show; an old fixed-frequency or low-end CRT can be damaged by a line
;   frequency above its range. The start notice on stderr says so and waits for a key (Esc
;   cancels); /S skips both.
;   The S3 lock registers (SR08, CR38, CR39) are put back as found at the end (CONV-8).
;
; Result lines:  <category column> <test name> ... <details>  PASS | FAIL xxxx | WARN xx | INFO
;   Categories: S3 (the chip's data books and registers), VBE (the VESA side of a chip line).
;
bits 16
org 0x100
%include "version.inc"
%include "vdebug.mac"
%include "testkit.mac"
; Test groups (/G, see the header): a bit each in [groups]
G_POST  equ 0x01
G_CORE  equ 0x02
G_VGAMODES equ 0x04
G_VESAMODES equ 0x10
G_VESAFN equ 0x20
G_BENCH equ 0x40
G_PASS2 equ 0x80
G_764   equ 0x100                       ; the chip groups: a chip's own rules, SKIP on the other chips
G_765   equ 0x200
G_VBE   equ G_VESAMODES|G_VESAFN|G_BENCH|G_PASS2|G_764|G_765   ; the groups that need a VESA BIOS

start:  jmp tk_main                     ; toolbox.inc: options, notice, /V, then tool_run

; tool_run: the S3 locks as found, the chip, the header, the SKIP lines of the groups left out, then
; both phases (tk_main).
tool_run:
        call save_locks                 ; SR08, CR38, CR39 as found: put back at exit (tool_done)
        call chipfind                   ; the chip and its datasheet limits (src/tools/common/chip.inc)
        call ddcprobe                   ; /V only: the DDC wiring probe (D:DDC records, no output)
        call ovhook                     ; /O: the INT 10h hook, on top of /V's (ovunhook in tool_done)
        PS 'S3TESTS ',VERSION,' - S3 Trio64-family video BIOS tests against the chip data books',13,10
        PS 'Chip: '
        call chipname
        call psd
        PS 13,10
        PS 'Category column: S3 (chip data books and registers), VBE (VESA).',13,10
        PS 'Values in detail lines: REG=actual(expected), masked to the bits under test.',13,10
        PS 'This tool holds only public-source checks; the chip-free ones are VALIDATE.',13,10
        call envrep                     ; the environment check (toolbox.inc): failed, no test
        jc .r
        call ovprint                    ; /O: the overrides, one line
        call gskips
        call phase1
        call compat_run
.r:     ret

; tool_done: the S3 locks as the card had them before the run. mset_hook: after each VGA mode set
; (vtshared.inc), the S3 registers unlocked for the reads.
tool_done:
        call ovunhook                   ; /O: before vdone, which puts back the vector it found
        jmp restore_locks

; tool_opt: /O CR31+04 (toolbox.inc tk_main passes every letter it does not know): a register
; override after every VESA and S3 mode set (ovparse, ovi10). Other letters are ignored.
tool_opt:
        cmp al,'O'
        je ovparse
        clc
        ret
mset_hook:
        jmp unlock

; ddcprobe - /V only: the DDC wiring probe of a Trio32/Trio64 board (and a Trio64V+, either mode).
; Ported from VALIDATE of cleanroom export 94d83ea (issue #282); here because VALIDATE reads no S3
; register (issue #253). Pure observation for the clean-room question on which General Output Port and General Input Port
; bits a board wires to the VGA connector's DDC lines (pins 12 and 15). The data book gives the ports
; (T32/64 10.3, 10.4: a CR5C write strobes STWR and latches GOP bits 7-0 on GD7-0; with CR55 bit 2 = 1
; an I/O read of 3C8h strobes STRD and reads the GIP buffer) but leaves the bits to the board
; (fact-base/s3/chip-rules.md T64-DDC-1). The probe toggles one GOP bit at a time around the value found, reads the
; GIP at once after each write, after about 20 us, 1 ms and 10 ms more, and again after the restore,
; and logs the raw bytes; no verdict, no result line, nothing on stdout. A wired open-collector DDC
; line shows as a GIP bit that follows a GOP bit (driven low reads 0, released reads 1 through the
; pull-up) and holds that value at every read time. A board without the buffer reads the DAC write
; index or the floating GD[7:0] lines, and those still carry the value the CR5C write put on them
; (the data book: GD[7:0] carries the BIOS ROM data, the GOP output and the GIP input, and nothing
; else), so a GIP bit can follow its own GOP bit with no wiring at all. The dirty side's bench runs
; showed that echo on every board (5 to 8 bits following at once). The four read times tell the two
; apart where the floating line drifts (leakage on a line with no driver) within the 10 ms; a driven
; input does not drift. A bit that still follows at 10 ms stays open; a continuity check of the board
; settles it.
; Records (all hex):
;   D:DDC chip=n cr55=xx cr5c=xx idx=xx gip=xx   as found: chip class (chip.inc), CR55, CR5C, the
;                       DAC write index (3C8h with CR55 bit 2 = 0) and one GIP read. No CR6F (the
;                       export logged it): on the Trio64V+ a CR6F read sets CR38 = CR39 = 10h until
;                       the next POST (issue #267)
;   D:DDCGOP b=n gop=xx g0=xx gip=xx g1m=xx g10m=xx back=xx   GOP bit n toggled: the value written
;                       to CR5C; the GIP read at once (g0, no other access between the write and the
;                       read), after about 20 us (gip), 1 ms more (g1m) and 10 ms more (g10m); the GIP
;                       read about 20 us after CR5C is written back to the value found (back). The
;                       times are counts of port 61h reads (20, 1000, 10000; about 1 us each on the
;                       ISA side), not measured
;   D:DDC end cr55=xx cr5c=xx idx=xx     read back after the restore (must equal the values found)
;   D:DDC skip chip=n   not a Trio32, Trio64 or Trio64V+ (the Trio64V2 and UV+ have the serial port)
; Left as found: CR55, CR5C, the DAC write index, CR38, CR39 and the 3D4h index. Interrupts are off
; while a bit is probed (about 11 ms each); between the bits CR55 is back at the value found and the
; interrupt flag as found, so the timer tick is not held off for the whole probe (about 90 ms). In:
; nothing. Out: nothing. Keeps all registers.
ddcprobe:
        cmp byte [vflag],1
        jne .r0
        pushad
        mov al,[chip]
        cmp al,CHIP_T32
        je .go
        cmp al,CHIP_T64
        je .go
        cmp al,CHIP_T64VP
        je .go
        VS 'D:DDC skip chip='
        call vhex2
        call vnl
        jmp .r
.go:    pushf
        cli
        mov dx,0x3D4
        in al,dx
        mov [.idx3d4],al
        mov al,0x38
        call .rdcr
        mov [.cr38],al
        mov al,0x39
        call .rdcr
        mov [.cr39],al
        mov ax,0x4838                   ; unlock: CR38 = 48h, CR39 = A5h
        out dx,ax
        mov ax,0xA539
        out dx,ax
        mov al,0x55
        call .rdcr
        mov [.cr55],al
        mov al,0x5C
        call .rdcr
        mov [.cr5c],al
        mov dx,0x3C8                    ; the DAC write index (CR55 bit 2 = 0 here)
        in al,dx
        mov [.dacidx],al
        mov ah,[.cr55]                  ; CR55 bit 2 = 1: 3C8h reads the GIP
        or ah,4
        mov al,0x55
        mov dx,0x3D4
        out dx,ax
        mov si,20
        call .gip
        mov [.gip0],al
        VS 'D:DDC chip='
        mov al,[chip]
        call vhex2
        VS ' cr55='
        mov al,[.cr55]
        call vhex2
        VS ' cr5c='
        mov al,[.cr5c]
        call vhex2
        VS ' idx='
        mov al,[.dacidx]
        call vhex2
        VS ' gip='
        mov al,[.gip0]
        call vhex2
        call vnl
        xor cx,cx                       ; CL = bit number 0-7
.bit:   mov ah,1
        shl ah,cl
        xor ah,[.cr5c]
        mov bl,ah                       ; BL = the value written
        mov al,0x5C
        mov dx,0x3D4
        out dx,ax
        mov dx,0x3C8                    ; g0: at once, no access between the write and the read
        in al,dx
        mov [.g0],al
        mov si,20
        call .gip
        mov bh,al                       ; BH = GIP with the bit toggled, after about 20 us
        mov si,1000
        call .gip
        mov [.g1m],al                   ; about 1 ms more
        mov si,10000
        call .gip
        mov [.g10m],al                  ; about 10 ms more
        mov ah,[.cr5c]
        mov al,0x5C
        mov dx,0x3D4
        out dx,ax
        mov si,20
        call .gip
        push ax
        VS 'D:DDCGOP b='
        mov al,cl
        call vhex2
        VS ' gop='
        mov al,bl
        call vhex2
        VS ' g0='
        mov al,[.g0]
        call vhex2
        VS ' gip='
        mov al,bh
        call vhex2
        VS ' g1m='
        mov al,[.g1m]
        call vhex2
        VS ' g10m='
        mov al,[.g10m]
        call vhex2
        VS ' back='
        pop ax
        call vhex2
        call vnl
        mov dx,0x3D4                    ; between the bits: CR55 as found (DAC reads), IF as found
        mov ah,[.cr55]
        mov al,0x55
        out dx,ax
        popf
        pushf
        cli
        mov ah,[.cr55]                  ; CR55 bit 2 = 1 again for the next bit
        or ah,4
        mov al,0x55
        out dx,ax
        inc cl
        cmp cl,8
        jb .bit
        mov dx,0x3D4                    ; restore CR55 (GIP off), CR5C, the DAC write index
        mov ah,[.cr55]
        mov al,0x55
        out dx,ax
        mov ah,[.cr5c]
        mov al,0x5C
        out dx,ax
        mov dx,0x3C8
        mov al,[.dacidx]
        out dx,al
        VS 'D:DDC end cr55='
        mov al,0x55
        call .rdcr
        call vhex2
        VS ' cr5c='
        mov al,0x5C
        call .rdcr
        call vhex2
        VS ' idx='
        mov dx,0x3C8
        in al,dx
        call vhex2
        call vnl
        mov dx,0x3D4                    ; the locks and the index as found
        mov ah,[.cr39]
        mov al,0x39
        out dx,ax
        mov ah,[.cr38]
        mov al,0x38
        out dx,ax
        mov al,[.idx3d4]
        out dx,al
        popf
.r:     popad
.r0:    ret
.rdcr:  ; AL = CR index -> AL = value; DX = 3D4h on return
        mov dx,0x3D4
        out dx,al
        inc dx
        in al,dx
        dec dx
        ret
.gip:   ; SI = number of port 61h reads to wait first (about 1 us each) -> AL = 3C8h read; keeps the rest
        push cx
        push dx
        mov cx,si
.gw:    in al,0x61
        loop .gw
        mov dx,0x3C8
        in al,dx
        pop dx
        pop cx
        ret
.idx3d4 db 0
.cr38   db 0
.cr39   db 0
.cr55   db 0
.cr5c   db 0
.dacidx db 0
.gip0   db 0
.g0     db 0
.g1m    db 0
.g10m   db 0

; ---------------- /O register overrides ----------------
; /O applies register values after every VESA and S3 mode set of the run, for bench runs that look
; at a register the BIOS sets (CR31 bit 2 in the packed and direct colour modes; SR15 bit 7 with
; linear addressing). Ported from VALIDATE of cleanroom export 94d83ea (issue #282); here because it
; writes S3 registers, which VALIDATE does not touch (issue #253). It is a bench switch, not a test:
; S3TESTS judges what it reads with the override in place, so a register test of an overridden
; register reports the override, and the mode 03 line at the end may show an extended register that
; the BIOS's mode 03 set leaves as the override left it.
; Without /O nothing here runs and INT 10h is not hooked by it.

; ovparse - one /O token at SI (after the O, spaces skipped): SR, CR, GR or AR, a 1-2 digit hex index,
; then '=' (write the value), '+' (set the value's bits in what the register holds) or '-' (clear
; them), a 1-2 digit hex value, and a space, a tab, '/' or the end of the line. No '|' or '&': DOS's
; COMMAND.COM takes '|' as a pipe. ARxx takes '=' only (reading AR00-0F needs the palette address
; source bit clear, which blanks the screen). Up to 8 tokens, applied in the order given; [ovtab]
; holds kind letter, index, operation and value per token.
; In: SI. Out: SI on the delimiter, CF on a bad token or a ninth one. Keeps the other registers.
ovparse:
        push ax
        push bx
        push cx
        push dx
        push di
.sp:    cmp byte [si],' '
        je .sp1
        cmp byte [si],9
        jne .k
.sp1:   inc si
        jmp .sp
.k:     lodsb                           ; the kind letter
        and al,0xDF
        cmp al,'S'
        je .k1
        cmp al,'C'
        je .k1
        cmp al,'G'
        je .k1
        cmp al,'A'
        jne .bad
.k1:    mov bl,al
        lodsb                           ; 'R'
        and al,0xDF
        cmp al,'R'
        jne .bad
        call ovhex
        jc .bad
        mov bh,al                       ; the index
        lodsb                           ; the operation
        cmp al,'='
        je .o
        cmp bl,'A'
        je .bad
        cmp al,'+'
        je .o
        cmp al,'-'
        jne .bad
.o:     mov cl,al
        call ovhex
        jc .bad
        mov ch,al                       ; the value
        mov al,[si]                     ; a delimiter must follow
        cmp al,' '
        je .st
        cmp al,9
        je .st
        cmp al,'/'
        je .st
        cmp al,13
        jne .bad
.st:    movzx di,byte [ovcnt]
        cmp di,8
        jae .bad
        inc byte [ovcnt]
        shl di,2
        mov [ovtab+di],bl
        mov [ovtab+di+1],bh
        mov [ovtab+di+2],cl
        mov [ovtab+di+3],ch
        clc
        jmp .r
.bad:   stc
.r:     pop di
        pop dx
        pop cx
        pop bx
        pop ax
        ret

; ovhex - 1-2 hex digits at SI -> AL, SI on the byte after them. CF when there is no digit.
; Uses DX; keeps the other registers.
ovhex:  xor dx,dx                       ; DL the value so far, DH the digits seen
.h:     lodsb
        cmp al,'0'
        jb .e
        cmp al,'9'
        jbe .d
        and al,0xDF
        cmp al,'A'
        jb .e
        cmp al,'F'
        ja .e
        sub al,'A'-10
        jmp .n
.d:     sub al,'0'
.n:     shl dl,4
        or dl,al
        inc dh
        cmp dh,2
        jb .h
        mov al,dl
        clc
        ret
.e:     dec si                          ; the byte that ended the number
        or dh,dh
        jz .bad
        mov al,dl
        clc
        ret
.bad:   stc
        ret

; ovprint - /O: one line in the log naming the overrides, before the first test:
; "Register overrides after every VESA and S3 mode set (/O): CR31+04 SR15+80". Keeps all registers.
ovprint:
        cmp byte [ovcnt],0
        je .x
        pusha
        PS 'Register overrides after every VESA and S3 mode set (/O):'
        xor bx,bx
        movzx cx,byte [ovcnt]
.l:     mov al,' '
        call putc
        mov al,[ovtab+bx]
        call putc
        mov al,'R'
        call putc
        mov al,[ovtab+bx+1]
        call phex2
        mov al,[ovtab+bx+2]
        call putc
        mov al,[ovtab+bx+3]
        call phex2
        add bx,4
        loop .l
        PS 13,10
        popa
.x:     ret

; ovhook / ovunhook - /O: hook INT 10h with ovi10, and put the vector back. ovhook runs in tool_run,
; after vinit, so ovi10 sits on top of /V's hook; ovunhook runs in tool_done, before vdone, and puts
; /V's hook (or the BIOS's vector) back, so vdone finds the vector it set.
; Both do nothing without /O. Keep all registers.
ovhook: cmp byte [ovcnt],0
        je .x
        pusha
        push es
        mov ax,0x3510
        int 0x21
        mov [ovold10],bx
        mov [ovold10+2],es
        mov dx,ovi10
        mov ax,0x2510
        int 0x21
        mov byte [ovhooked],1
        pop es
        popa
.x:     ret

ovunhook:
        cmp byte [ovhooked],1
        jne .x
        pusha
        push ds
        lds dx,[ovold10]
        mov ax,0x2510
        int 0x21
        pop ds
        mov byte [ovhooked],0
        popa
.x:     ret

; ovi10 - /O: the INT 10h hook. Every call goes to the BIOS. After a VESA mode set (AX = 4F02h with
; BX bits 8-0 at least 100h, and AX = 004Fh back) or an S3 extended mode set (AH = 00h with AL bits 6-0
; above 13h) it applies the overrides (ovapply). The standard modes 00h-13h are never overridden.
; A mode set the BIOS makes through INT 10h inside another one (a 4F02h that calls its own AH=00h)
; is not overridden: [ovdepth] counts the mode sets under way, and only the outermost one applies
; the overrides, once the BIOS has finished all of its work.
; The caller gets the BIOS's registers and flags, with its own IF.
ovi10:  cmp ax,0x4F02
        je .v
        or ah,ah
        jnz .ch
        push ax
        and al,0x7F
        cmp al,0x13
        pop ax
        ja .go
.ch:    jmp far [cs:ovold10]
.v:     push bx
        and bx,0x01FF
        cmp bx,0x0100
        pop bx
        jb .ch
.go:    push ax                         ; the function, to judge the result
        inc byte [cs:ovdepth]
        pushf
        call far [cs:ovold10]
        push bp
        mov bp,sp                       ; [bp+2] function, [bp+4] IP, [bp+6] CS, [bp+8] caller's flags
        pushf                           ; [bp-2]: the BIOS's flags
        dec byte [cs:ovdepth]
        jnz .na                         ; inside another mode set: that one applies them
        cmp word [bp+2],0x4F02
        jne .ap
        cmp ax,0x004F
        jne .na
.ap:    call ovapply
.na:    push ax
        mov ax,[bp-2]                   ; the BIOS's flags with the caller's IF
        and ax,0xFDFF
        test byte [bp+9],0x02
        jz .ni
        or ah,0x02
.ni:    mov [bp+8],ax
        pop ax
        add sp,2
        pop bp
        add sp,2
        iret

; ovapply - the overrides of [ovtab] on the current mode, in the order given. SR08 = 06h and CR38 =
; 48h, CR39 = A5h unlock the extended registers for the writes; the locks and the 3C4h, 3CEh and CRTC
; index registers are put back as found. The CRTC is at 3D4h or 3B4h by MISC bit 0. '=' writes the
; value; '+' and '-' read the register, set or clear the value's bits and write it back. ARxx is
; written through the 3C0h flip-flop (reset by an input status read, index bit 5 set so the screen
; stays on); the flip-flop is left at the index. Uses only CS: data (it runs inside INT 10h).
; In: nothing. Out: nothing. Keeps all registers and the flags.
ovapply:
        pushf
        pusha
        mov dx,0x3CC
        in al,dx
        mov dx,0x3B4
        test al,1
        jz .m
        mov dx,0x3D4
.m:     mov [cs:ov_crt],dx
        in al,dx
        mov [cs:ov_cri],al
        mov dx,0x3C4
        in al,dx
        mov [cs:ov_sri],al
        mov dx,0x3CE
        in al,dx
        mov [cs:ov_gri],al
        mov dx,0x3C4
        mov al,8
        out dx,al
        inc dx
        in al,dx
        mov [cs:ov_sr08],al
        mov al,6
        out dx,al                       ; unlock the extended SRs
        mov dx,[cs:ov_crt]
        mov al,0x38
        out dx,al
        inc dx
        in al,dx
        mov [cs:ov_cr38],al
        mov al,0x48
        out dx,al
        dec dx
        mov al,0x39
        out dx,al
        inc dx
        in al,dx
        mov [cs:ov_cr39],al
        mov al,0xA5
        out dx,al                       ; unlock the extended CRs
        xor bx,bx
        movzx cx,byte [cs:ovcnt]
.l:     mov al,[cs:ovtab+bx]
        cmp al,'A'
        je .ar
        mov dx,0x3C4
        cmp al,'S'
        je .w
        mov dx,0x3CE
        cmp al,'G'
        je .w
        mov dx,[cs:ov_crt]
.w:     mov al,[cs:ovtab+bx+1]
        out dx,al
        inc dx
        in al,dx
        mov ah,[cs:ovtab+bx+2]
        cmp ah,'='
        jne .w1
        mov al,[cs:ovtab+bx+3]
        jmp .w3
.w1:    cmp ah,'+'
        jne .w2
        or al,[cs:ovtab+bx+3]
        jmp .w3
.w2:    mov ah,[cs:ovtab+bx+3]
        not ah
        and al,ah
.w3:    out dx,al
        jmp .n
.ar:    mov dx,[cs:ov_crt]
        add dx,6                        ; 3DAh or 3BAh: the flip-flop to the index
        in al,dx
        mov dx,0x3C0
        mov al,[cs:ovtab+bx+1]
        or al,0x20
        out dx,al
        mov al,[cs:ovtab+bx+3]
        out dx,al
.n:     add bx,4
        loop .l
        mov dx,[cs:ov_crt]              ; the locks and the indexes back
        mov al,0x39
        mov ah,[cs:ov_cr39]
        out dx,ax
        mov al,0x38
        mov ah,[cs:ov_cr38]
        out dx,ax
        mov al,[cs:ov_cri]
        out dx,al
        mov dx,0x3C4
        mov al,8
        mov ah,[cs:ov_sr08]
        out dx,ax
        mov al,[cs:ov_sri]
        out dx,al
        mov dx,0x3CE
        mov al,[cs:ov_gri]
        out dx,al
        popa
        popf
        ret

; Phase 1: the POST and core tests.
phase1: test byte [groups],G_POST
        jz .core
        call t_chip
        call t_post
.core:  test byte [groups],G_CORE
        jz .r
        call t_efill                    ; engine fill speed, INFO (#157)
        call t_pl6a
.r:     ret

; Phase 2: the rest, as one run; each part runs when /G selects its group, setup and cleanup always.
; The cut-down emulator builds (src/emu/tests.py, build_s3tests_*) cut this file at these call lines.
compat_run:
        call setup
        GCALL G_POST,post_tests
        mov byte [pass],1
        test byte [groups],G_VGAMODES
        jz .nv
        PS 13,10,'--- VGA BIOS modes: S3 extensions off ---',13,10
        call s3_vga_pass
.nv:    test word [groups],G_VBE        ; none of the VESA groups: no VESA section
        jz .clean
        PS 13,10,'--- VESA BIOS ---',13,10
        cmp byte [novesa],1             ; no VESA BIOS (setup's 4F00): one SKIP for the VBE groups
        jne .vesa
        SKIPL C_VBE,'VESA modes, functions, bench, pass 2, FIFO M','no VESA BIOS (4F00)'
        jmp .clean
.vesa:  test byte [groups],G_VESAMODES
        jz .nm
        call vesa_v2list
        PS 13,10,'--- VESA modes: data book rules (every listed mode, banked and linear) ---',13,10
        call rskips                     ; the register rules of other chips, named once
        call s3_vesa_modes
        PS 13,10,'--- S3 SVGA modes via INT 10h AH=00 (same registers as the VESA set) ---',13,10
        call svga_modes
.nm:    test byte [groups],G_VESAFN
        jz .nn
        PS 13,10,'--- VESA functions: S3 registers ---',13,10
        call s3_vesa_func
        call s3_vesa_more
.nn:    GCALL G_BENCH,s3_bench          ; the bench observations
        call s3_fifo                    ; groups 764 and 765: the display FIFO M of each chip
        test byte [groups],G_PASS2
        jz .clean
        mov byte [pass],2
        PS 13,10,'--- Pass 2: VGA modes set right after a VESA mode: S3 extensions off ---',13,10
        call s3_vga_pass
.clean:
        call cleanup
        ret

; Unlock the S3 extended registers: SR08 = 06h, CR38 = 48h, CR39 = A5h (T64-REG-1: T32/64 data
; book 11.2, SR8, CR38, CR39). While SR08 holds no key a write to SR09 and above is dropped (REG-4).
unlock: push ax
        push dx
        mov dx,0x3C4
        mov ax,0x0608
        out dx,ax
        mov dx,0x3D4
        mov ax,0x4838
        out dx,ax
        mov ax,0xA539
        out dx,ax
        pop dx
        pop ax
        ret

; Read CRTC register AL into AH (port 3D4h/3D5h).
rdcr:   push dx
        mov dx,0x3D4
        out dx,al
        inc dx
        in al,dx
        mov ah,al
        pop dx
        ret

; Read sequencer register AL into AH (port 3C4h/3C5h).
rdsr:   push dx
        mov dx,0x3C4
        out dx,al
        inc dx
        in al,dx
        mov ah,al
        pop dx
        ret

; setm: 4F02h with BX = the mode, then the S3 registers unlocked. Out: AX = 4F02h's status.
setm:   mov ax,0x4F02
        int 0x10
        push ax
        call unlock
        pop ax
        ret

; ---------------- chip identification (INFO) ----------------
; CR2D/CR2E = device ID (89h 01h on the V2), CR2F = revision ID (varies with stepping, datasheet
; section 4.1; equals PCI configuration byte 08h), CR30 = chip ID (E1h), then the PCI device and
; revision from chipfind and the chip's market name from chipname. Values come from
; src/tools/common/chip.inc (chipfind already ran chipidregs).
; Prints one line ending in INFO; it is not a test and not counted.
t_chip: mov dx,s_chip
        call puts
        call chipfind                   ; refreshes PCI + chipidregs (CR2D-30; CR6F on the V2)
        mov al,[chipcr2d]
        call phex2
        call sp1
        mov al,[chipcr2e]
        call phex2
        call sp1
        mov al,[chipcr2f]
        call phex2
        call sp1
        mov al,[chipcr30]
        call phex2
        mov dx,s_pci
        call puts
        cmp byte [chip],CHIP_NONE
        je .np
        mov ax,[chipdev]
        call phex4
        mov dx,s_rev
        call puts
        mov al,[chiprev]
        call phex2
        call sp1
        call chipname
        call puts
        jmp .e
.np:    mov dx,s_na
        call puts
.e:     mov al,2
        call ccount
        mov dx,s_info
        call puts
        ret

; ---------------- POST state: MCLK vs the datasheet PLL rules, memory type ----------------
; SR10/SR11 set MCLK from the reference clock and the M, N and R fields (PLL-1, PLL-2).
; Project test policy: FAIL if the calculated VCO is outside 135 MHz to [mvcomax].
; WARN 01 for a reserved SR10 bit 7 or an N/M field below the documented range.
; WARN 02 for MCLK above [mclkmax] for the chip and strapped memory type (MEM-1, V2-MEM-1).
; INFO instead of WARN 02 for an MCLK above it inside a board policy (mclkbrd: the 86C764X up to
; 70 MHz); the line shows ' board max 70000'.
; No chip classified (CHIP_NONE): the values are printed, the limit as n/a, and the line is INFO;
; no chip limit is judged (chip.inc). Report the memory type as INFO.

t_post: call unlock
        mov al,0x59                     ; the real LFB base, as the system BIOS assigned it (PCI BAR0)
        call rdcr
        mov [base],ah
        mov dx,s_mclk
        call puts
        mov al,0x10
        call rdsr
        mov bl,ah
        mov al,ah
        call phex2
        call sp1
        mov al,0x11
        call rdsr
        mov bh,ah
        mov al,ah
        call phex2
        call sp1
        movzx eax,bh                    ; VCO kHz = 14318 x (M+2) / (N+2)
        and al,0x7F
        add eax,2
        imul eax,eax,14318
        movzx ecx,bl
        and cl,0x1F
        add ecx,2
        xor edx,edx
        div ecx
        mov [mvco],eax
        mov cl,bl
        shr cl,5
        and cl,3
        shr eax,cl                      ; f = VCO / 2^R
        mov [mkhz],eax
        call pdec
        mov al,'/'
        call putc
        call mclklim                    ; EAX = the limit (kHz), FFFFFFFFh = not assessed
        mov [mlim],eax
        cmp eax,0xFFFFFFFF
        jne .lim
        mov dx,s_na                     ; no chip limit: 'n/a'
        call puts
        jmp .lk
.lim:   call pdec
.lk:    mov dx,s_khz
        call puts
        mov byte [tcat],C_S3
        cmp byte [chip],CHIP_NONE       ; no chip classified: no chip limit is judged, the
        jne .judge                      ; line is INFO (chip.inc)
        mov al,2
        call ccount
        mov dx,s_info
        call puts
        jmp .mem
.judge:
        xor dx,dx                       ; DH = warn bits, DL = verdict (EAX is used for the limits)
        mov dl,1                        ; PASS unless the VCO is out of range
        mov byte [mbrd],0
        test bl,0x80                    ; SR10 bit 7 reserved (V2-PLL-3): WARN
        jz .c1
        or dh,1
.c1:    test bl,0x1F                    ; N in the data book range 1-31: WARN when 0
        jnz .c2
        or dh,1
.c2:    test bh,0x7F                    ; M in the data book range 1-127: WARN when 0
        jnz .c3
        or dh,1
.c3:    cmp dword [mvco],135000         ; VCO hard range 135 MHz to [mvcomax] (PLL-1, PLL-2):
        jb .mf                          ; outside it the PLL cannot lock: FAIL
        mov eax,[mvcomax]
        cmp [mvco],eax
        ja .mf
        mov eax,[mkhz]
        cmp eax,[mlim]
        jbe .mr
        call mclkbrd                    ; inside a board policy (86C764X up to 70 MHz): INFO
        jnc .mw
        mov byte [mbrd],1
        jmp .mr
.mw:    or dh,2                         ; above the data book maximum (MEM-1/V2-MEM-1): WARN,
        jmp .mr                         ; stock BIOSes and cards run higher
.mf:    xor dl,dl
.mr:    cmp dl,1                        ; a warning with an otherwise valid PLL is a WARN line,
        jne .go                         ; not a PASS
        test dh,dh
        jz .bi
        mov dl,2
        jmp .go
.bi:    cmp byte [mbrd],1               ; a valid PLL above the chip limit, inside the board policy
        jne .go
        mov dx,s_mbrd
        call puts
        mov al,2
        call ccount
        mov dx,s_info
        call puts
        jmp .mem
.go:    mov ax,dx                       ; resultw: AL = verdict, AH = warn bits
        call resultw
.mem:   mov dx,s_edo                    ; memory type: INFO
        call puts
        mov al,0x36
        call rdcr
        mov al,ah
        call phex2
        call sp1
        shr ah,2
        and ah,3
        movzx bx,ah
        shl bx,1
        mov dx,[memnames+bx]
        cmp byte [chip],CHIP_T64        ; Trio32/64: 10b is EDO (one EDO mode), 00b/01b reserved
        je .t64
        cmp byte [chip],CHIP_T32
        jne .mn
.t64:   mov dx,[memn64+bx]
.mn:    call puts
        mov al,2
        call ccount
        mov dx,s_info
        call puts
        ret

; mclkbrd: CF=1 when an MCLK above the chip's data book maximum is inside a board MCLK policy, and
; the MCLK lines are INFO instead of WARN 02: a Trio64 (T64-ID-1) with CR2F = 20h, the 86C764X, up
; to MCLKBRD kHz. T64-MEM-7 allows 70 MHz on the ExpertColor DSP-3364P as a board overclock and keeps
; the data book's 60 MHz (MEM-1) as the chip limit. The owner decided on 25 November 2026 to accept
; 70 MHz on every 86C764X, because some 86C764X cards shipped with it. CR2F = 20h is a card observation:
; the 86C764X card (DSP-3364P) read 20h and both 86C764-P cards read 02h (card runs of 25 November
; 2026). The question for a rule: return/dirty-side-questions.md Q-2026-11-25-2.
; In: EAX = MCLK (kHz). Keeps every register.
MCLKBRD equ 70000                       ; T64-MEM-7: above 70 MHz only as an explicit overclock
mclkbrd:
        cmp byte [chip],CHIP_T64
        jne .no
        cmp byte [chipcr2f],0x20
        jne .no
        cmp eax,MCLKBRD
        ja .no
        stc
        ret
.no:    clc
        ret

; mclklim: EAX = the MCLK limit (kHz) for [chip] and the strapped memory type: [mclkmax], on the
; Trio64V2 60 MHz for 1-cycle EDO (CR36 bits 3-2 = 00b) and 66.67 MHz otherwise (MEM-1, V2-MEM-1).
; FFFFFFFFh = not assessed: no chip classified (CHIP_NONE) or no row in the chip rules (Trio3D,
; Trio3D/2X). Keeps every register except EAX and flags.
mclklim:
        push bx
        mov eax,0xFFFFFFFF              ; no chip classified: not assessed (chip.inc)
        cmp byte [chip],CHIP_NONE
        je .r
        mov eax,[mclkmax]
        cmp byte [chip],CHIP_T64V2      ; Trio64V2: by the memory type (V2-MEM-1)
        jne .r
        push eax
        mov al,0x36
        call rdcr
        mov bl,ah
        pop eax
        test bl,0x0C
        jnz .r                          ; SGRAM, 2-cycle EDO, fast page: 66.67 MHz
        mov eax,60000                   ; 1-cycle EDO
.r:     pop bx
        ret

; S3 mode 6Ah (800x600x4, 100 bytes a line, 16-line characters, all in the first 64 KB of each plane)

plst6a: dw 0x0601, 0x0E00, 0x0000, 0x2463, 0,  99, 0,  36, 1
        db 0, 1
        dw 0x6A
        dw 0x0702, 0x0500, 0x0305, 0x1440, 5,  64, 3,  20, -2
        db 0, 2
        dw 0x6A
        dw 0x0600, 0x0B00, 0x0102, 0x0503, 2,  3,  1,  5,  99
        db 0, 4
        dw 0x6A
        dw 0

; ---------------- graphics engine fill speed (INFO, issue #157) ----------------
; How long the graphics engine takes to write video memory, in MCLKs a pixel: the measurement #157
; plans for the POST to choose the display FIFO M (CR54 bits 7-3) from. Observation only, two INFO
; lines, no verdict: the limits of the speed classes are to be set from these card runs (#157 step
; 6). The engine writes memory inside the chip, so the result does not depend on the CPU or the bus;
; the PIT (1.193 MHz on every machine) times it.
;   column  32 fills 1 pixel wide and 256 lines high, side by side (8192 pixels). The engine
;           lines are 4 KB apart (CR50: 1024 pixels of 2 bytes, CR31 bit 1 = 1 makes 1024 read as
;           2048; T32/64 CR50, CR31), more than a DRAM page, so every pixel is an entry cycle: 6-9
;           MCLKs (T32/64 7.4, by the DRAM timing in CR68 as found).
;   row     one fill 2048 pixels wide and 32 lines high (65536 pixels, 128 KB): the lines are
;           4 KB, the same as the engine's line pitch, so the fill writes 128 KB in a row, in page
;           mode cycles of 2 MCLKs each (T32/64 7.4), several pixels a cycle on the 32 or 64 bit
;           memory bus. It checks the column result (#157 step 2). One command, so the CPU's
;           command loop is not in the time: the 32 row fills of 256 pixels used before took the
;           engine less time each than the loop that gave them, which timed the CPU (issue #493).
; Each line: MCLKs a pixel = PIT counts x MCLK / (1193.182 kHz x the pixels), then the time of the
; best of 3 runs (the shortest) and the MCLK from SR10/SR11 (PLL-1, as t_post). The column time
; includes the 32 commands' register writes; the next command goes into the FIFO while one runs (5
; slots free, 9AE8h bit 3 = 0, T32/64 18 GP_STAT), so only the first one's and the last idle read
; are not hidden. The row time starts at its one command, with the other registers written before.
; Both end at the first idle read, one GP_STAT and PIT read (a few us) after the engine finishes.
; Idle is GP_STAT bits 10-9 = 10b: bit 9 (busy) 0 and bit 10 (every FIFO slot empty) 1. A command
; written but not yet started reads 00b, so bit 9 alone could end a run before its fill (ENG-5,
; issue #530).
; The run is in mode 101h with the screen off (SR01 bit 5, T32/64 SR1), so no display fetch takes
; memory cycles (#157 step 1), and interrupts off.
; Engine programming as the ROM's engine_clear: CR40 bit 0 = 1, 4AE8h = 0001h (the engine draws in
; enhanced mode, T32/64 11.4.2), BEE8h index D and E written (POST-32, ENG-1), command bit 0 = 1
; (T64-ENG-1), the rectangle fill 40B1h (T32/64 13.3.3.3).
; Not judged, an INFO line saying so: 4F02h 101h refused (a SKIP line), the engine not idle or
; not finishing within EF_BOUND PIT counts (about 27 ms; each run should take 1 to 2 ms).
; CR31, CR40, CR50 and SR01 are put back, then mode 03h.
; /V: D:EFL mclk= col= row= ok= (the PIT counts of the three runs each, decimal; 1 when all finished)
; and the registers as found (CR31, CR50, SR01) and CR68 as found, the DRAM timing. That is the
; strapping only while the BIOS writes none of it. POST-18 (decision CR68-BOARD) lets POST write bits
; 3-0 as a per-board build input. 4 of the 17 Trio64 BIOSes the dirty side ran write one fixed
; value whatever the strapping (POST-18's black-box observation). So the line names no strap.

EF_CMDS  equ 32                         ; column fills a run
EF_PX    equ EF_CMDS*256                ; pixels a column run
EF_DEN   equ (1193182*EF_PX+5000)/10000 ; tenths of an MCLK a pixel = counts x kHz / EF_DEN
EF_RW    equ 2048                       ; the row fill: pixels wide (one engine line, 4 KB)
EF_RH    equ 32                         ;   and lines high
EF_RDEN  equ (1193182*EF_RW*EF_RH+5000)/10000 ; EF_DEN of the row run
EF_BOUND equ 0x8000                     ; PIT counts a run may take (27 ms)
ENG_CUR_Y   equ 0x82E8                  ; T32/64 section 18
ENG_CUR_X   equ 0x86E8
ENG_MAJ     equ 0x96E8
ENG_CMD     equ 0x9AE8                  ; written: CMD; read: GP_STAT
ENG_FCOLOR  equ 0xA6E8
ENG_WMASK   equ 0xAAE8
ENG_FMIX    equ 0xBAE8
ENG_MULTI   equ 0xBEE8
ENG_ADVFN   equ 0x4AE8

t_efill:
        VS 'D:TEST engine fill'
        call vnl
        call vflush
        call unlock
        mov ax,0x4F02
        mov bx,0x0101
        int 0x10
        cmp ax,0x004F
        je .go
        SKIPL C_S3,'Engine fill: column and row','4F02h 101h refused'
        jmp .m3
.go:    call mclkrd
        mov [efmk],eax
        mov al,0x31                     ; the registers as found, put back after the runs
        call rdcr
        mov [efcr31],ah
        mov al,0x40
        call rdcr
        mov [efcr40],ah
        mov al,0x50
        call rdcr
        mov [efcr50],ah
        mov al,0x01
        call rdsr
        mov [efsr01],ah
        mov dx,0x3C4                    ; screen off (SR01 bit 5)
        mov al,0x01
        or ah,0x20
        out dx,ax
        mov dx,0x3D4
        mov al,0x40                     ; the engine registers open (CR40 bit 0)
        mov ah,[efcr40]
        or ah,0x01
        out dx,ax
        mov al,0x31                     ; CR31 bit 1: the engine's 1024 reads as 2048
        mov ah,[efcr31]
        or ah,0x02
        out dx,ax
        mov ax,0x1050                   ; CR50: 1024 (2048) wide, 2 bytes a pixel
        out dx,ax
        mov dx,ENG_ADVFN                ; enhanced mode: the engine draws
        mov ax,0x0001
        out dx,ax
        call pit2
        xor di,di                       ; 65536 status reads at most (a stopped PIT)
        mov dword [efel],0
        pushf
        cli
        call rdcnt
        mov [eflast],ax
        mov ax,0x0200                   ; idle before the setup (ENG-3)
        call efwait
        jc .nidle
        mov si,efregs
.rg:    mov dx,[si]
        test dx,dx
        jz .rgd
        mov ax,[si+2]
        out dx,ax
        add si,4
        jmp .rg
.rgd:   mov ax,0x0600                   ; idle again: 10 writes, the Trio32 FIFO has 8 slots
        call efwait                     ;   (T32/64 9AE8h)
        jc .nidle
        popf
        jmp .runs
.nidle: popf
        jmp .fail
.runs:  mov si,efcnt                    ; 3 column runs, then 3 row runs
        mov cx,6
.r1:    push cx
        cmp cx,3
        seta al                         ; AL = 1 column (the first three), 0 row
        call efrun
        mov [si],eax
        pop cx
        jc .fail
        add si,4
        loop .r1
        mov byte [efok],1
        jmp .back
.fail:  mov byte [efok],0
        mov dx,0x42E8                   ; reset the engine (POST-30)
        mov ax,0x800F
        out dx,ax
        mov ax,0x400F
        out dx,ax
.back:  mov dx,0x3D4                    ; the registers back
        mov al,0x50
        mov ah,[efcr50]
        out dx,ax
        mov al,0x31
        mov ah,[efcr31]
        out dx,ax
        mov al,0x40
        mov ah,[efcr40]
        out dx,ax
        mov dx,0x3C4
        mov al,0x01
        mov ah,[efsr01]
        out dx,ax
        call pit3
        call efvlog
        mov dx,s_efcol
        mov si,efcnt
        mov ebx,EF_DEN
        call efline
        mov dx,s_efrow
        mov si,efcnt+12
        mov ebx,EF_RDEN
        call efline
.m3:    mov ax,0x0003
        int 0x10
        ret

; efrun: one timed run. AL = 1 column (EF_CMDS fills, fill k at x = k, 1 x 256), 0 row (one fill
; EF_RW x EF_RH at 0,0). Out: EAX = PIT counts from before the first command (column) or the
; command (row) to idle, CF = 1 when the engine took EF_BOUND counts (or 65536 status reads in the
; run: a stopped PIT). Interrupts off inside.
; Clobbers: EBX, CX, DX, DI.
efrun:  mov bl,al
        xor di,di
        mov dword [efel],0
        pushf
        cli
        call rdcnt
        mov [eflast],ax
        test bl,bl
        jz .row
        xor cx,cx                       ; CX = the fill
.c:     mov ax,0x0008                   ; 5 FIFO slots free (GP_STAT bit 3 = 0)
        call efwait
        jc .r
        mov dx,ENG_CUR_X                ; x = k, y = 0, 1 wide, 256 high
        mov ax,cx
        out dx,ax
        mov dx,ENG_CUR_Y
        xor ax,ax
        out dx,ax
        mov dx,ENG_MAJ
        out dx,ax
        mov dx,ENG_MULTI                ; MIN_AXIS_PCNT, BEE8h index 0
        mov ax,255
        out dx,ax
        mov dx,ENG_CMD                  ; rectangle fill, +X +Y, draw, bit 0 = 1
        mov ax,0x40B1
        out dx,ax
        inc cx
        cmp cx,EF_CMDS
        jb .c
        jmp .idle
.row:   mov ax,0x0008                   ; 5 FIFO slots free, not timed
        call efwait
        jc .r
        mov dx,ENG_CUR_X                ; x = 0, y = 0, EF_RW wide, EF_RH high
        xor ax,ax
        out dx,ax
        mov dx,ENG_CUR_Y
        out dx,ax
        mov dx,ENG_MAJ
        mov ax,EF_RW-1
        out dx,ax
        mov dx,ENG_MULTI
        mov ax,EF_RH-1
        out dx,ax
        mov dword [efel],0              ; the time starts at the command
        call rdcnt
        mov [eflast],ax
        mov dx,ENG_CMD
        mov ax,0x40B1
        out dx,ax
.idle:  mov ax,0x0600                   ; idle (GP_STAT bits 10-9 = 10b, ENG-5)
        call efwait
.r:     mov eax,[efel]
        jc .late
        popf
        clc
        ret
.late:  popf
        stc
        ret

; efwait: read GP_STAT until the bits in AX read 0, bit 10 (AE, every FIFO slot empty) inverted
; so that it counts as 0 when set (ENG-5), adding the PIT counts to [efel] ([eflast] = the last
; count). CF = 1 when [efel] reaches EF_BOUND or DI (the reads left, 0 = 65536) runs out.
; Clobbers: AX, DX.
efwait: push bx
        push cx
        mov bx,ax
.p:     mov dx,ENG_CMD
        in ax,dx
        xor ax,0x0400                   ; bit 10 = 1: the FIFO empty, read as 0
        mov cx,ax
        call rdcnt
        mov dx,[eflast]
        mov [eflast],ax
        sub dx,ax                       ; mode 2 counts down
        movzx edx,dx
        add [efel],edx
        test cx,bx                      ; (clears CF)
        jz .r
        cmp dword [efel],EF_BOUND
        jae .late
        dec di
        jnz .p
.late:  stc
.r:     pop cx
        pop bx
        ret

; efline: DX = the line text, SI = the three PIT counts of a run kind, EBX = its EF_DEN. Prints
; the line with the MCLKs a pixel and the time of the shortest run and the MCLK, or 'engine did not
; finish', INFO.
efline: call puts
        cmp byte [efok],1
        je .m
        PS 'engine did not finish'
        jmp .i
.m:     mov eax,[si]                    ; the shortest of the three
        cmp eax,[si+4]
        jbe .a
        mov eax,[si+4]
.a:     cmp eax,[si+8]
        jbe .b
        mov eax,[si+8]
.b:     push eax
        mul dword [efmk]                ; tenths of an MCLK a pixel
        div ebx
        call pdec10
        PS ' MCLK/px, '
        pop eax
        mov ecx,10000000                ; tenths of a us
        mul ecx
        mov ecx,1193182
        div ecx
        call pdec10
        PS ' us at '
        mov eax,[efmk]
        call pdec
        PS ' kHz'
.i:     mov al,2
        call ccount
        mov dx,s_tinfo
        call puts
        ret

; efvlog: /V record D:EFL mclk= col= row= cr31= cr50= sr01= cr68= (see the routine block above).
efvlog: cmp byte [vflag],1
        jne .r
        VS 'D:EFL mclk='
        mov eax,[efmk]
        call vdec
        VS ' col='
        mov si,efcnt
        call .three
        VS ' row='
        call .three
        VS ' ok='
        movzx eax,byte [efok]
        call vdec
        VS ' cr31='
        mov al,[efcr31]
        call vhex2
        VS ' cr50='
        mov al,[efcr50]
        call vhex2
        VS ' sr01='
        mov al,[efsr01]
        call vhex2
        VS ' cr68='
        mov al,0x68
        call rdcr
        mov al,ah
        call vhex2
        call vnl
.r:     ret
.three: mov cx,3
.t:     mov eax,[si]
        call vdec
        add si,4
        dec cx
        jz .tr
        VS ','
        jmp .t
.tr:    ret

; mclkrd: EAX = MCLK (kHz) from SR10/SR11: VCO = 14318 x (M+2) / (N+2), MCLK = VCO / 2^R (PLL-1,
; PLL-2; as t_post). The S3 registers unlocked. Keeps the other registers.
mclkrd: push bx
        push cx
        push edx
        mov al,0x10
        call rdsr
        mov bl,ah
        mov al,0x11
        call rdsr
        movzx eax,ah
        and al,0x7F
        add eax,2
        imul eax,eax,14318
        movzx ecx,bl
        and cl,0x1F
        add ecx,2
        xor edx,edx
        div ecx
        mov cl,bl
        shr cl,5
        and cl,3
        shr eax,cl
        pop edx
        pop cx
        pop bx
        ret

; The fill registers (as the ROM's engine_clear and engine_fill_regs): the scissors 0-4095 (BEE8h index
; 1-4), PIX_CNTL 0 (index A), both MB fields 0 (index D, E), every plane written, FRGD_MIX: the
; foreground colour with the mix NEW (0027h), colour 0.
efregs: dw ENG_MULTI,0x1000, ENG_MULTI,0x2000, ENG_MULTI,0x3FFF, ENG_MULTI,0x4FFF
        dw ENG_MULTI,0xA000, ENG_MULTI,0xD000, ENG_MULTI,0xE000
        dw ENG_WMASK,0xFFFF, ENG_FMIX,0x0027, ENG_FCOLOR,0x0000, 0

; ======================================================================
; Phase 2: the POST tests
post_tests:
        call memabove                   ; the memory size POST found (issue #331)
        call unlock
; MCLK PLL check: FAIL 01 for a VCO outside [vcodsmin] to [mvcomax] (PLL-1, PLL-2).
; WARN 01 for SR10 bit 7 set or N/M below the specified field ranges.
; WARN 02 for MCLK above the chip and memory rating (MEM-1, V2-MEM-1); INFO instead, with
; ' board max 70000', for an MCLK inside a board policy (mclkbrd) when nothing else warns or fails.
; No chip classified (CHIP_NONE): a SKIP line, no chip limit is judged (chip.inc).
        cmp byte [chip],CHIP_NONE       ; no chip classified: no chip limit is judged (chip.inc)
        jne .mck
        SKIPL C_S3,'MCLK PLL (SR10/SR11) vs datasheet','no chip classified, MCLK not assessed'
        jmp .nok
.mck:   TB C_S3,'MCLK PLL (SR10/SR11) vs datasheet'
        call tdots
        RS 0x10
        mov [pn],al
        RS 0x11
        mov [pm],al
        mov al,[pn]
        and al,0x7F                     ; SR10 bit 7 is reserved, not an R bit (V2-PLL-3)
        mov ah,[pm]
        call pllcalc                    ; -> [vco],[fout] kHz
        PS 'MCLK '
        mov eax,[fout]
        call pkhz
        PS ' VCO '
        mov eax,[vco]
        call pkhz
        mov eax,[vcodsmin]
        cmp [vco],eax
        jb .f1                          ; VCO out of the hard range: FAIL
        mov eax,[mvcomax]
        cmp [vco],eax
        ja .f1
        jmp .c1
.f1:    FAILB 1
.c1:    test byte [pn],0x80             ; reserved bit set: WARN
        jz .c1b
        WARNB 1
.c1b:   test byte [pn],0x1F             ; WARN 01 for N below its documented range
        jnz .c1c
        WARNB 1
.c1c:   test byte [pm],0x7F             ; M below the data book range 1-127: WARN
        jnz .c2
        WARNB 1
.c2:    RC 0x36
        mov [tmpb],al
        PS ' CR36='
        mov al,[tmpb]
        call phex2
        call mclklim                    ; the chip's and memory type's maximum (MEM-1, V2-MEM-1)
        cmp [fout],eax
        jbe .ok
        mov eax,[fout]
        call mclkbrd                    ; inside a board policy (86C764X up to 70 MHz): INFO
        jc .brd
        WARNB 2                         ; above the data book maximum (MEM-1/V2-MEM-1): WARN,
        jmp .ok                         ; not FAIL - stock BIOSes and cards run a higher MCLK
.brd:   PS ' board max 70000'
        cmp word [fails],0              ; a FAIL or another WARN keeps its verdict
        jne .ok
        cmp word [warns],0
        jne .ok
        mov byte [infoflag],1
.ok:    call tend
.nok:   cmp byte [chip],CHIP_T64V2      ; SR1A exists on the Trio64V2 only
        je .s1a
        SKIPL C_S3,'SR1A bit 4 (FCTD) set at POST','SR1A is a Trio64V2 register'
        SKIPL C_S3,'PCI subsystem ID: ROM 40h, CR81-84','CR81-CR84 are Trio64V2 registers'
        jmp .x
.s1a:   call unlock
        TB C_S3,'SR1A bit 4 (FCTD) set at POST'
        call tdots
        RS 0x1A
        mov [tmpb],al
        PS 'SR1A='
        mov al,[tmpb]
        call phex2
        test byte [tmpb],0x10
        jnz .s1
        FAILB 1
.s1:    call tend
        call unlock
        TB C_S3,'PCI subsystem ID: ROM 40h, CR81-84'
        call tdots
        push es
        mov ax,0xC000
        mov es,ax
        mov eax,[es:0x40]
        pop es
        mov [subrom],eax
        mov si,subcr                    ; CR81-CR84 -> subcr, low byte first
        mov ah,0x81
.sc:    mov al,3
        push ax
        call readreg
        mov [si],al
        pop ax
        inc si
        inc ah
        cmp ah,0x85
        jb .sc
        mov ax,0xB10A                   ; PCI configuration dword 2Ch
        mov bx,[chipbx]
        mov di,0x2C
        int 0x1A
        mov [subpci],ecx
        RC 0x37
        mov [tmpb],al
        PS 'ROM '
        mov eax,[subrom]
        call phex8
        PS ' CR '
        mov eax,[subcr]
        call phex8
        PS ' PCI '
        mov eax,[subpci]
        call phex8
        PS ' CR37='
        mov al,[tmpb]
        call phex2
        test byte [tmpb],0x04
        jz .p1
        FAILB 1
.p1:    mov eax,[subrom]
        cmp eax,[subcr]
        je .p2
        FAILB 2
.p2:    cmp eax,[subpci]
        je .p3
        FAILB 4
.p3:    call tend
.x:     ret

; ---------------- memory above TotalMemory (the POST sizing) ----------------
; Does the card have more memory than the ROM found? The VRAM test (vram_test) stops at 4F00h's
; TotalMemory, so a ROM that sized a 2 MB card as 1 MB passed it (issue #331). In mode 101h this
; sets the next larger size in CR36 bits 7-5 (T32/64 7.1, CR36: 110b 1 MB, 100b 2 MB, 000b 4 MB;
; for 4 MB SRA bit 6 = 1, pin 50 RAS1, T32/64 SRA) and checks its last 64 KB page as POST does
; (spec A POST-16): pattern A to the last page, its complement B to the last page of the size found
; and to page 0, then all three read back, through the A0000h window with the page in CR6A (CR31
; bits 0 and 3). The last page still A and the others B: the memory is there, FAIL 1. Otherwise
; the page is absent or aliases, PASS. CR36, SRA, CR31 and CR6A are put back, the three pages
; zeroed, and mode 03h set. The larger size is tried where the data books give it: 2 MB above
; 1 MB on every chip but the Trio32 at 2 MB; 4 MB above 2 MB on a Trio64 with fast page memory
; (CR36 bits 3-2 = 11b, T64-MEM-3) and on a Trio64V+ or UV+ (POST-48); else a SKIP line. Expect
; PASS on our ROM (an observation: the chip shows its memory or does not).
memabove:
        cmp byte [novesa],1
        jne .v
        SKIPL C_S3,'Memory above TotalMemory (POST sizing)','no VESA BIOS (4F00)'
        ret
.v:     cmp byte [chip],CHIP_NONE
        jne .c
        SKIPL C_S3,'Memory above TotalMemory (POST sizing)','no chip classified'
        ret
.c:     call unlock
        mov ax,[banks]
        cmp ax,16
        jne .n2
        mov word [macode],0x1F80        ; 2 MB: CR36 code 100b, last page 31
        jmp .try
.n2:    cmp ax,32
        jne .none
        cmp byte [chip],CHIP_T64VP
        je .m4
        cmp byte [chip],CHIP_T64UVP
        je .m4
        cmp byte [chip],CHIP_T64
        jne .none
        RC 0x36
        and al,0x0C
        cmp al,0x0C                     ; fast page: 4 MB possible on a Trio64 (T64-MEM-3)
        jne .none
.m4:    mov word [macode],0x3F00        ; 4 MB: CR36 code 000b, last page 63
        jmp .try
.none:  SKIPL C_S3,'Memory above TotalMemory (POST sizing)','no larger size on this chip and memory'
        ret
.try:   TB C_S3,'Memory above TotalMemory (POST sizing)'
        call flush
        mov bx,0x101
        call setm
        cmp ax,0x004F
        je .set
        call tdots
        PS '4F02 101h failed'
        FAILB 2
        jmp .end
.set:   RC 0x36
        mov [ma36],al
        RC 0x31
        mov [ma31],al
        RC 0x6A
        mov [ma6a],al
        RS 0x0A
        mov [masra],al
        mov dx,0x3C4
        mov ah,[masra]
        cmp byte [macode],0             ; 4 MB: SRA bit 6 = 1 (pin 50 RAS1)
        jne .s36
        or ah,0x40
        mov al,0x0A
        out dx,ax
.s36:   mov dx,0x3D4
        mov ah,[ma36]
        and ah,0x1F
        or ah,[macode]
        mov al,0x36
        out dx,ax
        mov ah,[ma31]
        or ah,0x09                      ; enhanced mapping, the page from CR6A
        mov al,0x31
        out dx,ax
        push es
        mov ax,0xA000
        mov es,ax
        mov ah,[macode+1]               ; the last page: pattern A
        call .page
        mov dword [es:0],~0x5AA5C33C
        mov dword [es:4],~0x0FF0E11E
        mov ah,[macode+1]               ; the last page of the size found: pattern B
        inc ah
        shr ah,1
        dec ah
        call .page
        call .wb
        xor ah,ah                       ; page 0: pattern B
        call .page
        call .wb
        mov byte [maok],0
        mov ah,[macode+1]
        call .page
        cmp dword [es:0],~0x5AA5C33C
        jne .rd
        cmp dword [es:4],~0x0FF0E11E
        jne .rd
        mov ah,[macode+1]
        inc ah
        shr ah,1
        dec ah
        call .page
        call .isb
        jne .rd
        xor ah,ah
        call .page
        call .isb
        jne .rd
        mov byte [maok],1               ; the larger size holds
.rd:    mov ah,[macode+1]               ; zero the three pages
        call .page
        call .w0
        mov ah,[macode+1]
        inc ah
        shr ah,1
        dec ah
        call .page
        call .w0
        xor ah,ah
        call .page
        call .w0
        pop es
        mov dx,0x3D4                    ; put back CR36, CR6A, CR31, SRA
        mov al,0x36
        mov ah,[ma36]
        out dx,ax
        mov al,0x6A
        mov ah,[ma6a]
        out dx,ax
        mov al,0x31
        mov ah,[ma31]
        out dx,ax
        mov dx,0x3C4
        mov al,0x0A
        mov ah,[masra]
        out dx,ax
        call tdots
        movzx eax,word [banks]
        shl eax,6
        call pdec
        PS 'KB found, '
        movzx eax,word [banks]
        shl eax,7
        call pdec
        PS 'KB tried: '
        cmp byte [maok],1
        je .holds
        PS 'absent'
        jmp .end
.holds: PS 'holds'
        FAILB 1
.end:   mov ax,3
        int 0x10
        call unlock
        call tend
        ret
.page:  mov dx,0x3D4                    ; CR6A = AH
        mov al,0x6A
        out dx,ax
        ret
.wb:    mov dword [es:0],0x5AA5C33C
        mov dword [es:4],0x0FF0E11E
        ret
.w0:    mov dword [es:0],0
        mov dword [es:4],0
        ret
.isb:   cmp dword [es:0],0x5AA5C33C     ; ZF = 1: pattern B
        jne .r
        cmp dword [es:4],0x0FF0E11E
.r:     ret

; AL = SR12 (DCLK N and R) -> CF=1 when it holds a reserved R code: on the Trio64V2 ([r3bit]) bit 7 is
; the third R bit and only 100b (divide by 16) of the codes with bit 7 set is defined (Trio64V2
; datasheet section 3.6, V2-PLL-3). Keeps every register.

rcheck: cmp byte [r3bit],1
        jne .ok
        test al,0x80
        jz .ok
        test al,0x60
        jz .ok
        stc
        ret
.ok:    clc
        ret

; AL = N byte (SR10/SR12 style), AH = M byte -> [vco], [fout] in kHz

; PLL: f = 14.31818 MHz * (M+2) / ((N+2) * 2^R); R is 2 bits, plus bit 7 of the N byte on the Trio64V2.

pllcalc:
        push ebx
        push ecx
        push edx
        movzx ecx,al
        and cl,0x1F
        add ecx,2
        movzx ebx,ah
        and bl,0x7F
        add ebx,2
        mov dl,al
        shr dl,5
        and dl,3
        test al,0x80
        jz .r
        cmp byte [r3bit],1              ; bit 7 is R bit 2 on the Trio64V2 only
        jne .r
        or dl,4
.r:     mov [prr],dl
        mov eax,14318
        imul eax,ebx
        xor edx,edx
        div ecx
        mov [vco],eax
        mov cl,[prr]
        shr eax,cl
        mov [fout],eax
        pop edx
        pop ecx
        pop ebx
        ret

; The S3 lock registers as the card had them before the run (SR08, CR38, CR39): the tests unlock
; them, and restore_locks writes them back at the end so the card is left locked as it was. Putting
; them back as found is the project contract CONV-8, not a data-book rule; writing the old value
; relocks, as any value without the key does (T64-REG-1).
save_locks:
        RS 0x08
        mov [olock],al
        RC 0x38
        mov [olock+1],al
        RC 0x39
        mov [olock+2],al
        ret

restore_locks:                          ; CR39, CR38, then SR08 (T64-REG-1)
        push ax
        push dx
        call crtcport
        mov al,0x39
        mov ah,[olock+2]
        out dx,ax
        mov al,0x38
        mov ah,[olock+1]
        out dx,ax
        mov dx,0x3C4
        mov al,0x08
        mov ah,[olock]
        out dx,ax
        pop dx
        pop ax
        ret

; ---------------- planar scroll in the S3 mode 6Ah ----------------
; As VALIDATE's planar scroll (vtshared.inc plrun, the cases in its comment), in the S3 mode 6Ah
; (800x600x4, 100 bytes a line, 16-line characters, all in the first 64 KB of each plane): A AH=06h
; AL=1 full screen, colour 0Eh; B AH=07h AL=2 rows 3-20, columns 5-64, 05h; C AH=06h AL=0 rows 1-5,
; columns 2-3, 0Bh. Fail bits 1 A, 2 B, 4 C. One INFO-free line in category S3.
t_pl6a: VS 'D:TEST planar scroll 6Ah'
        call vnl
        call vflush
        mov si,plst6a
        mov dx,s_pl6a
        jmp plrun

; ======================================================================
; Known starting point: the S3 registers as found (INFO), then mode 03, a baseline of the S3
; registers in s3state and all of VRAM zeroed through the 64 KB window (fail bit 1: 4F02 101h failed).
; The 4F00h mode list is copied to mlist for the VESA groups.

setup:  call unlock
        TB C_S3,'Initial S3 state: '
        mov si,showlist
.l:     lodsw
        cmp ax,0xFFFF
        je .d
        push ax
        call pname
        mov al,'='
        call putc
        pop ax
        call readreg
        call phex2
        call sp1
        cmp byte [col],70
        jb .l
        PS 13,10,'      '
        jmp .l
.d:     mov byte [infoflag],1
        call tend
        TB C_S3,'Setup: S3 baseline, VRAM zeroed'
        call flush
        mov ax,3
        int 0x10
        call unlock
        mov si,s3state
        mov cx,S3STATEN
        mov di,basesnap
        call snap
        mov dword [vbeinfo],'VESA'
        mov ax,0x4F00
        mov di,vbeinfo
        int 0x10
        cmp ax,0x004F
        je .v
        mov byte [novesa],1             ; no VESA BIOS: no banked window, no memory size from 4F00
        mov word [banks],0
        mov word [mlist],0xFFFF
        mov ax,3
        int 0x10
        call unlock
        call tdots
        PS 'VRAM not zeroed: no VESA BIOS (4F00)'
        mov byte [infoflag],1
        call tend
        ret
.v:     mov ax,[vbeinfo+0x12]
        mov [banks],ax
        mov ax,[vbeinfo+4]
        mov [vbever],ax
        push ds                         ; the mode list (up to 127 modes)
        push es
        push ds
        pop es
        lds si,[vbeinfo+0x0E]
        mov di,mlist
        mov cx,127
.cp:    lodsw
        stosw
        cmp ax,0xFFFF
        je .cd
        loop .cp
        mov ax,0xFFFF
        stosw
.cd:    pop es
        pop ds
        call zero_vram
        jnc .z
        FAILB 1
.z:     mov ax,3
        int 0x10
        call unlock
        call tdots
        movzx eax,word [banks]
        shl eax,6
        call pdec
        PS 'KB zeroed'
        call tend
        ret

; Leave the card in a known state. Mode 03 must give the same S3 registers as the baseline from setup
; (WARN 01 if not, the differences are printed) with the S3 extensions off (vgaext, fail 4), then VRAM
; is zeroed again (fail 1) and mode 03 set.

cleanup:
        PS 13,10,'--- Final state ---',13,10
        TB C_S3,'Mode 03 after all tests vs baseline'
        call flush
        mov ax,3
        int 0x10
        call unlock
        call tdots
        mov si,s3state
        mov cx,S3STATEN
        mov di,snapA
        call snap
        mov si,s3state
        mov cx,S3STATEN
        mov bx,snapA
        mov di,basesnap
        mov dx,0
        call cmpsnap
        cmp byte [mm_n],0
        je .s
        PS 'leftover from the tests'
        WARNB 1
.s:     mov si,vgaext
        mov dx,4
        call extchk
        call tend
        TB C_S3,'Cleanup: VRAM zeroed, mode 03'
        call flush
        cmp byte [novesa],1
        je .nz
        call zero_vram
        jnc .z
        FAILB 1
.z:     mov ax,3
        int 0x10
        call tdots
        call tend
        ret
.nz:    mov ax,3
        int 0x10
        call tdots
        PS 'VRAM not zeroed: no VESA BIOS (4F00)'
        mov byte [infoflag],1
        call tend
        ret

; The /G tags and their bits (the header lists what each group holds); dw 0 ends the table.
grptab: dw G_POST,gt_post, G_CORE,gt_core, G_VGAMODES,gt_vgamodes
        dw G_VESAMODES,gt_vesamodes, G_VESAFN,gt_vesafn, G_BENCH,gt_bench, G_PASS2,gt_pass2
        dw G_764,gt_764, G_765,gt_765
        dw 0
gt_post db 'post',0
gt_core db 'core',0
gt_vgamodes db 'vgamodes',0
gt_vesamodes db 'vesamodes',0
gt_vesafn db 'vesafn',0
gt_bench db 'bench',0
gt_pass2 db 'pass2',0
gt_764  db '764',0
gt_765  db '765',0

; gskips: one SKIP line for each group /G leaves out. Keeps no registers.
gskips: test byte [groups],G_POST
        jnz .1
        SKIPL C_S3,'Group post: chip ID, POST state, memory size, MCLK, SR1A, subsystem ID','not selected (/G)'
.1:     test byte [groups],G_CORE
        jnz .2
        SKIPL C_S3,'Group core: engine fill, planar scroll 6Ah','not selected (/G)'
.2:     test byte [groups],G_VGAMODES
        jnz .3
        SKIPL C_S3,'Group vgamodes: S3 extensions off in the VGA modes','not selected (/G)'
.3:     test byte [groups],G_VESAMODES
        jnz .4
        SKIPL C_S3,'Group vesamodes: VESA modes vs the data books, S3 modes','not selected (/G)'
.4:     test byte [groups],G_VESAFN
        jnz .5
        SKIPL C_S3,'Group vesafn: VESA functions, S3 registers','not selected (/G)'
.5:     test byte [groups],G_BENCH
        jnz .6
        SKIPL C_S3,'Group bench: bench observations, S3 registers','not selected (/G)'
.6:     test byte [groups],G_PASS2
        jnz .7
        SKIPL C_S3,'Group pass2: S3 extensions off after a VESA mode','not selected (/G)'
.7:     test word [groups],G_764
        jnz .8
        SKIPL C_S3,'Group 764: the Trio64 display FIFO M','not selected (/G)'
.8:     test word [groups],G_765
        jnz .9
        SKIPL C_S3,'Group 765: the Trio64V+ display FIFO M, Streams Processor','not selected (/G)'
.9:     ret

; ======================================================================
; VGA modes: the S3 extensions off after the mode set (VALIDATE's fail 4 until issue #253). One line
; per vgaref.inc entry, per Mode X variant and for 80x50 text, in pass 1 (pass 1 of VALIDATE: from
; the state the last test left) and pass 2 (right after the VESA mode pvset chooses, as VALIDATE's
; pass 2). Fail bits:
;   4  an S3 extension is still on (vgaext: clock select, CR31, CR58, CR67, CR51, CR43, CR5D, CR5E,
;      CR69, SR15, SR18; which of these a mode set clears is the data books' register meaning, not a
;      per-mode choice of a BIOS)
;   80 pass 2: 4F02h refused the VESA mode set before, which 4F01h reported as supported (pvchk)
; Expect PASS for every line.

s3_vga_pass:
        mov word [vi],0
.l:     mov ax,[vi]
        cmp ax,VGAN
        jae .x
        imul si,ax,VENT
        add si,vgaref
        mov [ent],si
        mov byte [tcat],C_S3
        TBK 'Mode '
        mov si,[ent]
        mov al,[si]
        call phex2
        PS 'h'
        test byte [si+1],0x80
        jz .s1
        PS ' 350'
.s1:    cmp byte [pass],2
        jne .s2
        mov si,[vi]
        shl si,1
        mov ax,[prevesa+si]
        call pvset
.s2:    call flush
        call pvclr
        call vmset
        call pvchk
        call tdots
        mov si,vgaext
        mov dx,4
        call extchk
        mov si,[ent]
        test byte [si+1],0x80
        jz .e5
        mov ax,0x1202                   ; back to 400 scan lines for the following modes
        mov bl,0x30
        int 0x10
.e5:    call tend
        inc word [vi]
        jmp .l
.x:     mov si,mxtab                    ; the Mode X family
.mx:    cmp byte [si],0
        je .t
        mov [ent],si
        mov byte [tcat],C_S3
        call tbeginx
        mov si,[ent]
        call mxname
        call puts
        cmp byte [pass],2
        jne .m2
        mov ax,0x4101
        call pvset
.m2:    call flush
        call mxset
        call pvchk
        call tdots
        mov si,vgaext
        mov dx,4
        call extchk
        call tend
        mov si,[ent]
        call mxnext
        jmp .mx
.t:     TB C_S3,'Text 80x50 (AX=1112)'
        cmp byte [pass],2
        jne .t1
        PS ' (pass 2)'
.t1:    call flush
        mov ax,3
        int 0x10
        mov ax,0x1112
        xor bl,bl
        int 0x10
        call unlock
        call tdots
        mov si,vgaext
        mov dx,4
        call extchk
        call tend
        mov ax,3
        int 0x10
        ret

; ======================================================================
; The standard VESA modes on the Trio64V2: its BIOS lists 100h-107h and 110h-11Ah (VALIDATE's WARN 01
; on the V2 until issue #253; VBE itself requires no mode, VALIDATE reports a missing one as INFO).
; WARN 01 a mode missing from the 4F00h list, the line names it. A SKIP line on the other chips.

vesa_v2list:
        cmp byte [chip],CHIP_T64V2
        je .go
        SKIPL C_S3,'Standard modes listed (Trio64V2 rule)','a Trio64V2 rule'
        ret
.go:    TB C_S3,'Standard modes listed (Trio64V2 rule)'
        call tdots
        mov si,reqmodes
.rq:    lodsw
        cmp ax,0xFFFF
        je .rqd
        mov bx,ax
        push si
        mov si,mlist
.sr:    lodsw
        cmp ax,0xFFFF
        je .miss
        cmp ax,bx
        je .fnd
        jmp .sr
.miss:  mov ax,bx
        call phex4
        call sp1
        WARNB 1
.fnd:   pop si
        jmp .rq
.rqd:   call tend
        ret
reqmodes dw 0x100,0x101,0x102,0x103,0x104,0x105,0x106,0x107
        dw 0x110,0x111,0x112,0x113,0x114,0x115,0x116,0x117,0x118,0x119,0x11A,0xFFFF

; ======================================================================
; Every mode in the 4F00 list: s3_vesa_one (banked), then s3_vesa_lfb when 4F01 offers a linear
; buffer. What VALIDATE's 'VESA mmmm' line judged against the S3 registers until issue #253, with
; the same bits:
;   100 CRTC geometry (pitch, YRes, XRes) vs 4F01   200 datasheet colour mode / clock rules (dschk)
;   400 refresh vs CRTC/PLL prediction              800 memory mapping rules (mapchk)
;   1000 datasheet register rules (regchk)
; Warn bits: 1 refresh prediction off by a factor 2, 2 DCLK above datasheet maximum, 4 CR50 pixel
; length, 8 DCLK VCO below [vcomin] but inside the datasheet range (dschk), 80 register rule not yet
; confirmed on a card (regchk), 10 interlace on, 20 LFB on a planar mode, 40 a DMT timing whose
; horizontal sync or blank is not DMT's where the CRTC can give it (hpdmt; a WARN, since a stock
; BIOS may shorten them and monitors accept it; our ROM's 113h-117h before 0.1.20 had sync 31 for
; 32 and 116h/117h blank 63 for 64, #90). The line ends with the measured and predicted refresh, the
; DCLK, the line frequency, H and V totals (lineinfo) and for a graphics mode HS and HB, the sync and
; blank in character clocks, the expected value in brackets where it differs. The data book rules
; are judged in the graphics modes (text modes: the refresh prediction only). INFO for a mode 4F01h
; marks unsupported or that 4F02h refuses (VALIDATE's line fails that). Expect PASS (the current ROM
; does not offer 106h, whose DCLK is above the Trio64 maximum).
; The linear line: fail 800 and warn 20 of mapchk with the LFB mapped (mode | 4000h); INFO when
; 4F02h refuses it.

s3_vesa_modes:
        mov word [mi],0
.l:     mov si,[mi]
        shl si,1
        mov ax,[mlist+si]
        cmp ax,0xFFFF
        je .d
        mov [vm],ax
        mov byte [lfbmode],0
        call s3_vesa_one
        cmp byte [lfbav],0
        je .n
        mov byte [lfbmode],1
        call s3_vesa_lfb
.n:     inc word [mi]
        jmp .l
.d:     ret

s3_vesa_one:
        mov byte [lfbav],0
        mov ax,[vm]
        mov dl,0                        ; 'VESA mmmm'
        mov byte [tcat],C_S3
        call tbvesa
        call getinfo
        jnc .i1
        call tdots
        PS '4F01 failed'
        mov byte [infoflag],1
        jmp .end
.i1:    call presmode
        call flush
        call tdots
        test byte [mibuf],1
        jnz .sup
        PS 'not supported'
        mov byte [infoflag],1
        jmp .end
.sup:   test byte [mibuf],0x80
        jz .nl
        cmp dword [mibuf+0x28],0
        je .nl
        mov byte [lfbav],1
.nl:    mov byte [istext],0
        test byte [mibuf],0x10
        jnz .set
        mov byte [istext],1
.set:   mov bx,[vm]
        call setm
        cmp ax,0x004F
        je .s2
        PS 'mode set refused'
        mov byte [infoflag],1
        jmp .end
.s2:    call measure
        mov [hz],ax
        call predict
        mov [phz],ax
        call cmphz
        jnc .k4
        FAILB 0x400
.k4:    cmp byte [istext],1
        je .rep
        call dschk
.rep:   PS ' Hz '
        movzx eax,word [hz]
        call pdec10
        mov al,'/'
        call putc
        movzx eax,word [phz]
        call pdec10
        cmp byte [csel],3
        jne .rp
        PS ' DCLK '
        mov eax,[dclk]
        call pkhz
.rp:    mov ax,[mibuf+0x12]
        cmp byte [istext],1
        jne .rq
        xor ax,ax
.rq:    call lineinfo
        cmp byte [istext],1
        je .end
        call hpdmt                      ; HS and HB against DMT (WARN 40)
.end:   call tend
        ret

s3_vesa_lfb:
        mov ax,[vm]
        or ax,0x4000
        mov dl,' '                      ; 'VESA mmmm linear'
        mov byte [tcat],C_S3
        call tbvesa
        call flush
        call tdots
        mov bx,[vm]
        or bx,0x4000
        call setm
        cmp ax,0x004F
        je .ok
        PS 'mode set refused'
        mov byte [infoflag],1
        jmp .end
.ok:    call mapchk
.end:   call tend
        ret

; ======================================================================
; The VESA functions against the S3 registers, in 101h. Fail bits per line:
;   4F08 DAC 6 bit only     1 BL=00h BH=08h set 8 bits (status 004Fh, BH = 8), BL=01h reports
;                           other than 6 bits, or BL=00h BH=07h is accepted with BH other than 6:
;                           the DAC of the family is 6 bits (data books; VBE-80, VBE-81)
;                           warn 1 BL=00h BH=00h or 05h is refused or answers BH other than 6 (VBE-80
;                           should, a project design choice: VBE12 6.10 names no value below the
;                           lowest width; 4 of 30 vendor BIOSes refuse every BH, 3 all but BH = 6).
;                           The line shows AX of the BH = 8 set, BH of the get, then " 0>06 5>06
;                           7>06": each BH asked and the BH answered, FF when refused
;   4F06 1024 pitch         1 after 4F06h BL=00h CX=1024 the pitch of CR13, CR51 bits 5-4 (or CR43
;                           bit 2), in the unit of CR31 bit 3 (dwords, else words) is not 1024 bytes;
;                           INFO when 4F06h refuses (VALIDATE's line fails it)
;   4F07 start              1 after 4F07h BL=00h to (8, 100) and to the top line of the last full
;                           frame (from 1 MB up above 256 KB) CR0C/CR0D/CR69 bits 3-0 do not hold
;                           (y*640+x)/4 (dword units, CR31 bit 3; T32/64 CR69); INFO when refused
;   4F04 S3 registers       2 after 4F04h saves all (CX = 0Fh) in 101h with the start at line 40,
;                           mode 03h and the restore, the S3 registers of s3ext are not as before;
;                           INFO when the save or restore is refused (VALIDATE's line fails it)
; Then the VRAM test (unless /Q).

s3_vesa_func:
        TB C_S3,'4F08 DAC 6 bit only'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F08
        mov bx,0x0800
        int 0x10
        mov [tmpw],ax
        mov [tmpw2],bx
        mov ax,0x4F08
        mov bx,0x0001
        int 0x10
        mov [tmpw3],bx
        mov si,dacbh                    ; BH = 0, 5 and 7 (VBE-80): BH = 06h back, 0FFh if refused
.bh:    mov ax,0x4F08
        mov bh,[si]
        xor bl,bl
        push si
        int 0x10
        pop si
        cmp ax,0x004F
        je .bs
        mov bh,0xFF
.bs:    mov [si+3],bh
        inc si
        cmp si,dacbh+3
        jb .bh
        mov ax,0x4F08                   ; back to 6 bits
        mov bx,0x0600
        int 0x10
        mov ax,[tmpw]
        call phex4
        call sp1
        mov al,[tmpw3+1]
        call phex2
        mov si,dacbh
.bp:    call sp1                        ; " 0>06": BH asked > BH answered (FF refused)
        mov al,[si]
        add al,'0'
        call putc
        mov al,'>'
        call putc
        mov al,[si+3]
        call phex2
        inc si
        cmp si,dacbh+3
        jb .bp
        cmp byte [tmpw3+1],6
        jne .f8
        cmp word [tmpw],0x004F
        jne .b7
        cmp byte [tmpw2+1],8
        je .f8
.b7:    mov al,[dacbh+5]                ; BH = 7: 6, or refused as 8 may be
        cmp al,6
        je .b0
        cmp al,0xFF
        je .b0
.f8:    FAILB 1
.b0:    cmp word [dacbh+3],0x0606       ; BH = 0 and 5: 6 (should)
        je .r8
        WARNB 1
.r8:    call tend
        ; 4F06: the pitch in the CRTC
        TB C_S3,'4F06 1024 pitch in CR13/CR51/CR43'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F06
        xor bl,bl
        mov cx,1024
        int 0x10
        cmp ax,0x004F
        je .p1
        PS 'refused'
        mov byte [infoflag],1
        jmp .p3
.p1:    call rdall
        call pitchreg
        mov [tmpw],ax
        PS 'pitch '
        movzx eax,word [tmpw]
        call pdec
        cmp word [tmpw],1024
        je .p2
        FAILB 1
.p2:    mov ax,0x4F06
        xor bl,bl
        mov cx,640
        int 0x10
.p3:    call tend
        ; 4F07: the start in the CRTC
        TB C_S3,'4F07 start in CR0C/CR0D/CR69'
        call tdots
        mov bx,0x101
        call setm
        mov cx,8
        mov dx,100
        call startchk
        movzx eax,word [banks]          ; the top line of the last full frame (issue #102)
        shl eax,16
        xor edx,edx
        mov ecx,640
        div ecx
        sub eax,480
        cmp eax,410                     ; line 410: the first above 256 KB, CR69 (start bits 19-16,
        jge .s7                         ; T32/64 CR69) not 0 in dword units (CR31 bit 3)
        PS 'no line above 256K in memory '
        jmp .s8
.s7:    xor cx,cx
        mov dx,ax
        call startchk
.s8:    mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        xor dx,dx
        int 0x10
        call tend
        ; 4F04: the S3 registers back
        TB C_S3,'4F04 save/restore: S3 registers'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        mov dx,40
        int 0x10
        call unlock
        mov si,s3ext
        mov cx,S3EXTN
        mov di,snapA
        call snap
        mov dl,1
        mov cx,0x0F
        call st4f04
        jne .rr
        mov ax,3
        int 0x10
        mov dl,2
        mov cx,0x0F
        call st4f04
        jne .rr
        call unlock
        mov si,s3ext
        mov cx,S3EXTN
        mov di,snapB
        call snap
        mov si,s3ext
        mov cx,S3EXTN
        mov bx,snapB
        mov di,snapA
        mov dx,2
        call cmpsnap
        jmp .r5
.rr:    PS '4F04 refused'
        mov byte [infoflag],1
.r5:    call tend
        ; VRAM test
        cmp byte [quick],1
        jne .vt
        SKIPL C_S3,'VRAM test','option /Q'
        jmp .nv
.vt:    call vram_test
.nv:    mov ax,3
        int 0x10
        ret

; 4F07 to (x, y) in 101h: CR0C/CR0D/CR69 must hold (y*640+x)/4 (fail 1, the line names y).
; A refused call is INFO (VALIDATE's '4F07 start set/get' fails it).
startchk:                               ; CX=x DX=y in 101h, pitch 640
        mov [tmpw],cx
        mov [tmpw2],dx
        mov ax,0x4F07
        xor bx,bx
        int 0x10
        cmp ax,0x004F
        je .s
        PS 'refused '
        mov byte [infoflag],1
        ret
.s:     call unlock
        RC 0x0D
        movzx ebx,al
        RC 0x0C
        mov bh,al
        RC 0x69
        and eax,0x0F
        shl eax,16
        or ebx,eax
        shl ebx,2                       ; dword units (CR31.3)
        movzx eax,word [tmpw2]
        imul eax,eax,640
        movzx ecx,word [tmpw]
        add eax,ecx
        and eax,0xFFFFFFFC
        cmp eax,ebx
        jne .f
        ret
.f:     FAILB 1
        PS 'y='
        movzx eax,word [tmpw2]
        call pdec
        call sp1
        ret

; ======================================================================
; More VBE functions against the S3 registers:
;   VBE window B, std modes: S3 registers   in 101h (when 4F01h offers no window B): FAIL 2 4F05h BX
;                           = 0001h (set window B) moved the bank in CR6A bits 5-0, FAIL 8 the window
;                           function with BL = 1 moved it; each prints CR6A=after(before) (bits 7-6
;                           are reserved, T32/64 table A-17: 41h before and 81h after on the
;                           DSP-3364P, 764x_015, so they are not compared). In modes 03h and 13h each
;                           call of stdvbe (4F05h BH = 0 and 1, 4F06h BL = 0 and 1, 4F07h BL = 0 and
;                           1): FAIL 20h (03h) and 80h (13h) one changed CR31, CR35, CR51 or CR6A
;                           bits 5-0. The warn bits (a call not refused) and the standard registers
;                           are VALIDATE's line
;   4F10 DPMS sync control (SR0D)   INFO when 4F10h is not offered. For every state the capabilities
;                           offer: FAIL 2 the sync control in SR0D does not match (standby: HSYNC off,
;                           suspend: VSYNC off, off: both, Trio64V+ datasheet section 12.2 bits 5-4 and
;                           7-6); FAIL 4 back on: SR0D bits 7-4 not 0. The monitor sees the syncs stop
;   4F14 S3 OEM functions, DCLK VCO at every refresh rate (their blocks below)

s3_vesa_more:
        TB C_S3,'VBE window B, std modes: S3 registers'
        call tdots
        mov bx,0x101
        call setm
        mov ax,0x4F01
        mov cx,0x101
        mov di,palbuf2
        int 0x10
        test byte [palbuf2+3],1         ; 03h: WinBAttributes, bit 0 = window B supported
        jz .wb0
        PS 'window B offered '
        jmp .wb5
.wb0:   mov eax,[palbuf2+0x0C]          ; 0Ch: WinFuncPtr
        mov [winfn],eax
        mov ax,0x4F05                   ; window A at bank 1
        xor bx,bx
        mov dx,1
        int 0x10
        call unlock
        call rdbank
        mov [tmpw],ah                   ; CR6A with bank 1
        mov ax,0x4F05
        mov bx,0x0001                   ; set window B to bank 2
        mov dx,2
        int 0x10
        call unlock
        call rdbank
        cmp ah,[tmpw]
        je .wb3
        FAILB 2
        call wbcr6a
.wb3:   cmp dword [winfn],0
        je .wb5
        mov ax,0x4F05                   ; window A at bank 1 again, so bit 8 is the far call's alone
        xor bx,bx
        mov dx,1
        int 0x10
        call unlock
        call rdbank
        mov [tmpw],ah
        mov bx,0x0001
        mov dx,3
        call far [winfn]
        call unlock
        call rdbank
        cmp ah,[tmpw]
        je .wb5
        FAILB 8
        call wbcr6a
.wb5:   mov ax,0x0003
        mov dl,0x10
        call vbestd
        mov ax,0x0013
        mov dl,0x40
        call vbestd
        mov bx,0x101
        call setm
        call tend
        ; ---- 4F10: SR0D
        TB C_S3,'4F10 DPMS sync control (SR0D)'
        call tdots
        mov ax,0x4F10
        xor bl,bl
        xor di,di
        push es
        int 0x10
        pop es
        cmp ax,0x004F
        je .pm
        PS 'not offered'
        mov byte [infoflag],1
        jmp .pe
.pm:    mov [tmpw],bx
        PS 'states '
        mov al,[tmpw+1]
        call phex2
        mov cl,1                        ; states 1 standby, 2 suspend, 4 off
.ps:    test [tmpw+1],cl
        jz .pn
        push cx
        mov ax,0x4F10
        mov bh,cl
        mov bl,1
        int 0x10
        pop cx
        mov al,0x0D                     ; SR0D sync control, expected from the state
        call rdsrx
        mov al,ah
        and al,0x30
        setnz bl                        ; HSYNC forced
        mov al,ah
        and al,0xC0
        setnz bh                        ; VSYNC forced
        test cl,5
        setnz al
        cmp al,bl
        jne .pf2
        test cl,6
        setnz al
        cmp al,bh
        je .pn
.pf2:   FAILB 2
.pn:    shl cl,1
        cmp cl,8
        jb .ps
        mov ax,0x4F10                   ; on
        mov bx,0x0001
        int 0x10
        mov al,0x0D
        call rdsrx
        test ah,0xF0
        jz .pe
        FAILB 4
.pe:    mov bx,0x101
        call setm
        call tend
        call t4f14
        call tvco
        mov ax,3
        int 0x10
        ret

; rdbank: CR6A bits 5-0, the bank (CPU base address bits 19-14), into AH; bits 7-6 are reserved
; (T32/64 table A-17) and do not read back the same on the card: 41h before and 81h after the
; refused window B call on the DSP-3364P (764x_015), with the bank 01 in both. Kept: everything but AX.
rdbank: mov al,0x6A
        call rdcr
        and ah,0x3F
        ret

; wbcr6a: the detail of FAIL 2 and FAIL 8: ' CR6A=' the bank (bits 5-0) read after the window B call,
; then in brackets the one read before it. In: AH = after, [tmpw] = before. Kept: AX.
wbcr6a: push ax
        PS ' CR6A='
        mov al,ah
        call phex2
        PS '('
        mov al,[tmpw]
        call phex2
        PS ')'
        pop ax
        ret

; vbestd: the standard mode part of the window B line. Sets mode AX (AH=00h), then makes each call
; of stdvbe (vtshared.inc); a change of the S3 registers of stdcr (read before and after, unlocked)
; is fail bit DL x 2. In: AX = the mode, DL = the warn bit of VALIDATE's line. Out: [fails]. Kept: DL.
vbestd: int 0x10
        call unlock
        mov di,crsnap
        call rdstdcr
        mov si,stdvbe
.call:  mov ax,[si]
        or ax,ax
        jz .cmp
        mov bx,[si+2]
        mov cx,[si+4]
        push si
        push dx
        mov dx,1
        int 0x10
        pop dx
        pop si
        add si,6
        jmp .call
.cmp:   call unlock
        mov di,crsnap+STDCRN
        call rdstdcr
        mov si,crsnap
        mov di,crsnap+STDCRN
        mov cx,STDCRN
        push es
        push ds
        pop es
        repe cmpsb
        pop es
        je .ok
        xor ah,ah
        mov al,dl
        add ax,ax
        or [fails],ax
.ok:    ret

; rdstdcr: the CRTC registers of stdcr into DI (STDCRN bytes), CR6A as its bank bits 5-0. Kept: DX.
rdstdcr:
        mov si,stdcr
        mov cx,STDCRN
.r:     mov al,[si]
        call rdcr
        cmp byte [si],0x6A
        jne .k
        and ah,0x3F                     ; CR6A: the bank only, bits 7-6 are reserved (rdbank)
.k:     mov [di],ah
        inc si
        inc di
        dec cx
        jnz .r
        ret
stdcr:  db 0x31, 0x35, 0x51, 0x6A       ; the S3 registers a refused call must leave (vbestd)
STDCRN  equ $ - stdcr

; ======================================================================
; Bench observations in the S3 registers:
;   4F07 start near the end: CRTC   4F07h sets the start at three offsets at the top of the frame
;           buffer (the last full 640x480 frame, the last bank, the last dword) in 101h; CR0C/CR0D/CR69
;           must hold start/4 (dword units, CR31 bit 3): FAIL 2, the line names start and CR. INFO
;           when 4F07h refuses (VALIDATE's line fails it).
;   Planar 102h pages: CR6A bank    in 102h 4F05h selects the page in all four planes at once and
;           CR6A holds bank*4 (the window's plane page starts at bank x 16 KB): WARN 01 for a bank whose
;           CR6A (masked to bits 4-0, 5-0 with 4 MB; the reserved bits 7-6 read 1 on the card) is not
;           bank*4. With no page past 256 KB/plane (1 MB or less) a SKIP line. /V: D:PPG bank= CR6A=
;           for every bank and, after a warn, a register dump while 102h is still set.

s3_bench:
        PS 13,10,'--- Bench observations ---',13,10
        TB C_S3,'4F07 start near the end: CRTC'
        call tdots
        mov bx,0x101
        call setm
        movzx eax,word [banks]
        shl eax,16                       ; the end of memory in bytes
        mov edx,eax
        sub edx,640*480
        mov [wrapofs],edx
        mov edx,eax
        sub edx,0x10000
        mov [wrapofs+4],edx
        sub eax,4
        mov [wrapofs+8],eax
        mov byte [wrapi],0
.l:     movzx bx,byte [wrapi]
        shl bx,2
        mov eax,[wrapofs+bx]
        mov [wrapcur],eax
        xor edx,edx
        mov ecx,640
        div ecx                          ; EAX = y, EDX = x
        mov cx,dx
        mov dx,ax
        mov ax,0x4F07
        xor bx,bx
        int 0x10
        cmp ax,0x004F
        je .c
        PS 'refused '
        mov byte [infoflag],1
        jmp .nx
.c:     call unlock
        RC 0x0D                          ; CR0C/CR0D/CR69 must hold start/4
        movzx ebx,al
        RC 0x0C
        mov bh,al
        RC 0x69
        and eax,0x0F
        shl eax,16
        or ebx,eax
        mov eax,[wrapcur]
        shr eax,2
        cmp eax,ebx
        je .nx
        FAILB 2
        PS 'start '
        mov eax,[wrapcur]
        call phex8
        PS ' CR '
        mov eax,ebx
        call phex8
        call sp1
.nx:    inc byte [wrapi]
        cmp byte [wrapi],3
        jb .l
        mov ax,0x4F07
        xor bx,bx
        xor cx,cx
        xor dx,dx
        int 0x10
        call tend
        ; the planar pages in CR6A
        mov ax,[banks]
        shr ax,2                        ; the planar banks: one 64 KB window page per plane
        mov [ppbanks],ax
        cmp ax,5                        ; a page past 256 KB/plane needs more than 1 MB
        jae .go
        SKIPL C_S3,'Planar 102h pages: CR6A bank','no page past 256 KB/plane (4F00)'
        jmp .x
.go:    TB C_S3,'Planar 102h pages: CR6A bank'
        call tdots
        mov bx,0x102
        call setm
        mov byte [ppmask],0x1F         ; the CR6A bank field: 5 bits up to 2 MB, 6 with 4 MB
        cmp word [ppbanks],8
        jbe .pm
        mov byte [ppmask],0x3F
.pm:    mov dword [ppcr],0
        xor si,si
.r:     call setbank
        call unlock
        RC 0x6A
        VS 'D:PPG bank='
        push ax
        mov ax,si
        call vhex2
        VS ' CR6A='
        pop ax
        call vhex2
        call vnl
        and al,[ppmask]
        movzx eax,al
        mov bx,si
        shl bx,2
        movzx ebx,bx
        cmp eax,ebx
        je .n
        inc dword [ppcr]
.n:     inc si
        cmp si,[ppbanks]
        jb .r
        mov eax,[ppcr]
        or eax,eax
        jz .pr
        WARNB 1
        call pdec
        PS ' banks with CR6A not bank*4'
        call sp1
        call vregs                      ; /V: the registers while 102h is still set
.pr:    xor si,si
        call setbank
        call tend
.x:     mov ax,3
        int 0x10
        ret

; getvde: AX = vertical display end + 1 from CR12, CR07 bits 1/6 and CR5E bit 1 (dschk).
getvde: RC 0x12
        movzx bx,al
        RC 7
        test al,2
        jz .1
        or bh,1
.1:     test al,0x40
        jz .2
        or bh,2
.2:     RC 0x5E
        test al,2
        jz .3
        or bh,4
.3:     mov ax,bx
        inc ax
        ret

; ======================================================================
; S3 internal modes via AH=00 compared with the same mode set via 4F02

; S3 internal modes via INT 10h AH=00 (the BIOS's own numbers, used by S3 drivers in games) against
; the same mode set through 4F02. Only pairs a public source gives are tested: on the Trio64V2 VBE
; 1.2's mode 6Ah = VESA 102h; on the other chips 49h = 101h and 4Bh = 103h, the numbers Pinball
; Illusions' S3 driver sets 640x480 and 800x600 in 256 colours with (a black-box observation of the
; game, spec C S3M-2; RBIL table 00010 gives 49h 640x480 and 4Bh 800x600 for an S3 board). The rest
; of a BIOS's VESA->S3 map is vendor-specific (no public source defines it) and stays out of this
; tool. A BIOS may give 49h or 4Bh as a second number of its mode and return its own first number
; in AH=0Fh (S3M-5): then 4F03h must return the VESA number. No public source says a stock BIOS of
; these chips has the two numbers, so on them a fault is a WARN with the same bits (stock behaviour
; that is acceptable; our ROM has them, issue #280). On those chips 4F02h with BH = 0 (s3m4_one) and
; the S3 VBE numbers 0201h and 0203h (s3m7_one) follow.

svga_modes:
        mov byte [imwarn],0
        cmp byte [chip],CHIP_T64V2
        jne .s3m2
        mov word [vm],0x102
        mov byte [im],0x6A
        call svga_one
        ret
.s3m2:  mov byte [imwarn],1
        mov word [vm],0x101
        mov byte [im],0x49
        call svga_one
        mov word [vm],0x103
        mov byte [im],0x4B
        call svga_one
        mov word [vm],0x101             ; the same numbers through 4F02h with BH = 0 (S3M-4)
        mov byte [im],0x49
        call s3m4_one
        mov word [vm],0x103
        mov byte [im],0x4B
        call s3m4_one
        mov word [vm],0x101             ; the S3 VBE numbers 0201h and 0203h (S3M-7)
        mov word [s3n],0x201
        call s3m7_one
        mov word [vm],0x103
        mov word [s3n],0x203
        call s3m7_one
        ret

; s3m4_one: 4F02h with BX = the S3 number [im] (BH = 0) against INT 10h AH=00h with AL = [im], both
; from mode 03h. VBE 1.2 section 4: "regular VGA modes may be initialized through VESA BIOS function
; 02h, simply by placing the mode number in BL and clearing the upper byte (BH)", and "OEM-defined
; modes may be initialized in the same way" (spec C VBE-42, S3M-4: a must where the BIOS has the
; number). [vm] = the VESA mode of the number (S3M-2), for the 4F01h support check.
; Fail bits: 1 4F02h did not return AX = 004Fh, 2 registers (extlist) differ from the AH=00h set,
; 4 0040:0049h differs from the AH=00h set. INFO when 4F01h marks [vm] unsupported, or when AH=00h
; leaves mode 03h (the BIOS has no such number, and S3M-4 asks nothing then).

s3m4_one:
        TB C_S3,'4F02 00'
        mov al,[im]
        call phex2
        PS 'h = AH=00 '
        mov al,[im]
        call phex2
        PS 'h'
        call flush
        call getinfo
        jc .na
        test byte [mibuf],1
        jnz .ok
.na:    call tdots
        PS 'not supported'
        mov byte [infoflag],1
        jmp .end
.ok:    call tdots
        mov ax,0x0003                   ; from mode 03h: a set that changed nothing is seen
        int 0x10
        movzx ax,byte [im]
        int 0x10
        call bda49
        mov [imgot],al
        cmp al,0x03
        jne .set
        PS 'AH=00 number not offered'
        mov byte [infoflag],1
        jmp .end
.set:   call unlock
        mov si,extlist
        mov cx,EXTN
        mov di,snapA
        call snap
        mov ax,0x0003
        int 0x10
        mov ax,0x4F02
        movzx bx,byte [im]              ; BH = 0
        int 0x10
        cmp ax,0x004F
        je .a
        FAILB 1
.a:     call bda49
        cmp al,[imgot]
        je .b
        FAILB 4
.b:     call unlock
        mov si,extlist
        mov cx,EXTN
        mov di,snapB
        call snap
        mov si,extlist
        mov cx,EXTN
        mov bx,snapB                    ; actual: the 4F02h set
        mov di,snapA                    ; expected: the AH=00h set
        mov dx,2
        call cmpsnap
.end:   call tend
        ret

; s3m7_one: 4F02h and 4F01h with the S3 VBE number [s3n] (0201h, 0203h) against the VESA mode [vm]
; (0101h, 0103h). Spec C S3M-7 from RBIL table 00084 ("Values for S3 OEM video mode": 201h
; 640x480x256, 203h 800x600x256); the Windows 98 SE S3 driver asks for 8201h before 8101h (spec A
; CONV-3 (b)). A "should": a BIOS without the number (4F02h not 004Fh) is a WARN, a wrong set a FAIL.
; 4F03h afterwards must return the VESA number of the mode set (0101h, 0103h: S3M-7 as amended by
; decision S3-2XX-2, the answer to Q-2026-12-05-1, issue #369: the state after 0201h equals the
; state after 0101h and MODE-150 leaves no register to record the difference, so 4F03h follows
; VBE-48). The S3 number itself (0201h, 0203h, the rule before the amendment) is a WARN. The next
; number ([s3n] + 1: 0202h, 0204h) must be refused with nothing changed (S3M-7: every other number
; from 0200h to 02FFh gives 014Fh; VBE-30, VBE-41).
; Warn bits: 1 4F02h [s3n] did not return AX = 004Fh (the other bits but 20 are then not tested),
; 2 4F03h returned the S3 number [s3n], not the VESA number [vm] (S3M-7 before S3-2XX-2).
; Fail bits: 2 registers (extlist) or 0040:0049h differ from the 4F02h [vm] set, 4 4F01h [s3n] not
; 004Fh or its 256 bytes differ from 4F01h [vm]'s, 8 4F02h [s3n] with bit 15 not 004Fh or video
; memory not kept (a dword at offset 0 of window A, VBE-43), 10 4F03h neither [vm] nor [s3n],
; 20 4F02h or 4F01h with the next number returned 004Fh, or 4F03h or 0040:0049h changed after it.
; INFO when 4F01h marks [vm] unsupported.

s3m7_one:
        TB C_S3,'4F02 '
        mov ax,[s3n]
        call phex4
        PS 'h = VESA '
        mov ax,[vm]
        call phex4
        call flush
        call getinfo
        jc .na
        test byte [mibuf],1
        jnz .ok
.na:    call tdots
        PS 'not supported'
        mov byte [infoflag],1
        jmp .end
.ok:    call presmode
        call flush
        call tdots
        mov si,mibuf                    ; 4F01h [vm]: the block the S3 number must answer with
        mov di,mibref
        mov cx,128
        rep movsw
        mov ax,0x4F02
        mov bx,[vm]
        int 0x10
        call bda49
        mov [imgot],al
        call unlock
        mov si,extlist
        mov cx,EXTN
        mov di,snapA
        call snap
        mov ax,0x4F02
        mov bx,[s3n]
        int 0x10
        cmp ax,0x004F
        je .set
        WARNB 1
        jmp .next
.set:   call bda49                      ; fail 2: the same mode as [vm]
        cmp al,[imgot]
        je .a
        FAILB 2
.a:     call unlock
        mov si,extlist
        mov cx,EXTN
        mov di,snapB
        call snap
        mov si,extlist
        mov cx,EXTN
        mov bx,snapB                    ; actual: the [s3n] set
        mov di,snapA                    ; expected: the [vm] set
        mov dx,2
        call cmpsnap
        mov ax,0x4F03                   ; 4F03h: [vm] (S3M-7, S3-2XX-2), [s3n] warn 2, else fail 10
        int 0x10
        cmp ax,0x004F
        jne .f10
        and bh,0x7F
        cmp bx,[vm]
        je .info
        cmp bx,[s3n]
        jne .f10
        WARNB 2                         ; the S3 number: S3M-7 before S3-2XX-2
        jmp .info
.f10:   FAILB 0x10
.info:  mov di,mibuf                    ; fail 4: 4F01h [s3n] answers with [vm]'s block
        mov cx,128
        xor ax,ax
        rep stosw
        mov ax,0x4F01
        mov cx,[s3n]
        mov di,mibuf
        int 0x10
        cmp ax,0x004F
        jne .f4
        mov dword [vtag],'4F01'         ; /V: the block 4F01h [s3n] returned
        mov si,mibuf
        mov cx,256
        call vblk
        mov si,mibuf
        mov di,mibref
        mov cx,128
        repe cmpsw
        je .keep
.f4:    FAILB 4
.keep:  xor si,si                       ; fail 8: bit 15 keeps video memory (VBE-43)
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov dword [es:0],S3M7_MARK
        pop es
        mov ax,0x4F02
        mov bx,[s3n]
        or bh,0x80
        int 0x10
        cmp ax,0x004F
        jne .f8
        xor si,si
        call setbank
        push es
        mov ax,0xA000
        mov es,ax
        mov ecx,[es:0]
        pop es
        cmp ecx,S3M7_MARK
        je .next
        pushad                          ; /V: offset 0, written, read
        xor eax,eax
        mov ebx,S3M7_MARK
        call vmem
        popad
.f8:    FAILB 8
.next:  mov ax,0x4F03                   ; fail 20: the next number refused, nothing changed
        int 0x10
        mov [s3cur],bx
        call bda49
        mov [imgot],al
        mov bx,[s3n]
        inc bx
        mov ax,0x4F02
        int 0x10
        cmp ax,0x004F
        je .f20
        mov cx,[s3n]
        inc cx
        mov ax,0x4F01
        mov di,mibuf
        int 0x10
        cmp ax,0x004F
        je .f20
        mov ax,0x4F03
        int 0x10
        cmp bx,[s3cur]
        jne .f20
        call bda49
        cmp al,[imgot]
        je .end
.f20:   FAILB 0x20
.end:   call tend
        ret

S3M7_MARK equ 0x374D3353                ; 'S3M7': the dword the bit 15 set must keep

; bda49: AL = 0040:0049h, the current mode byte. Keeps every other register.
bda49:  push es
        push ax
        mov ax,0x40
        mov es,ax
        pop ax
        mov al,[es:0x49]
        pop es
        ret

; Fail bits: 1 AH=0Fh and 40:49 differ, or their number is neither the one set nor one whose 4F03h
; is the VESA number (S3M-5), 2 registers (extlist) differ from the 4F02 set, 4 first/last byte
; through the window wrong. INFO when 4F01 marks the mode unsupported. With imwarn (49h, 4Bh) the
; same bits are a WARN.

svga_one:
        TB C_S3,'AH=00 '
        mov al,[im]
        call phex2
        PS 'h = VESA '
        mov ax,[vm]
        call phex4
        call flush
        call getinfo
        jc .na
        test byte [mibuf],1
        jnz .ok
.na:    call tdots
        PS 'not supported'
        mov byte [infoflag],1
        jmp .end
.ok:    call presmode
        call flush
        call tdots
        movzx ax,byte [im]
        int 0x10
        call unlock
        mov ah,0x0F
        int 0x10
        and al,0x7F
        mov [imgot],al
        cmp al,[im]
        je .a
        mov ax,0x4F03                   ; another number: 49h or 4Bh as a second number (S3M-5)
        int 0x10
        cmp ax,0x004F
        jne .a1
        and bh,0x7F
        cmp bx,[vm]
        je .a
.a1:    FAILB 1
        mov bl,[imgot]
        mov bh,[im]
        mov ax,0x0007
        call mm_add
.a:     push es
        xor ax,ax
        mov es,ax
        mov al,[es:0x449]
        pop es
        and al,0x7F
        cmp al,[imgot]
        je .b
        FAILB 1
.b:     mov si,extlist
        mov cx,EXTN
        mov di,snapA
        call snap
        test byte [mibuf],0x10
        jz .s
        xor ebx,ebx
        call bankrw
        jc .mf
        call lastoff
        call bankrw
        jnc .s
.mf:    FAILB 4
.s:     mov ax,0x4F02
        mov bx,[vm]
        int 0x10
        call unlock
        mov si,extlist
        mov cx,EXTN
        mov di,snapB
        call snap
        mov si,extlist
        mov cx,EXTN
        mov bx,snapA
        mov di,snapB
        mov dx,2
        call cmpsnap
        cmp byte [imwarn],0
        je .end
        mov ax,[fails]                  ; 49h, 4Bh: a WARN (svga_modes)
        or [warns],al
        mov word [fails],0
.end:   call tend
        ret

; ======================================================================
; The display FIFO M (CR54) of every packed and direct colour VESA mode (issue #293): on the Trio64
; against the most the FIFO allows (the rule of #156), on the Trio64V+ against MODE-153's one value
; (issue #364). Groups 764 (on the Trio64) and 765 (on the Trio64V+): each is one SKIP line on another
; chip, as the units of M and the rules differ.
;   764: T32/64 7.4 and CR54: bits 7-3 = the 8-byte cycles other processes get, less one; bits
;        2-0 reserved. The FIFO is 16 positions of 4 bytes with 1 MB, 8 bytes with 2 or 4 MB, and
;        each cycle may take an entry cycle of up to 9 MCLKs ("6-9 MCLKs"), so the M + 1 cycles must
;        end within the time the FIFO lasts: (M + 1) x 9 <= B, B = FIFO bytes x MCLK / the bytes a
;        second the mode reads; the bound is floor(B / 9) - 1, at most 31.
;   765: db018 CR54 and 7.5: bits 2 and 7-3 are one 6-bit M (bit 2 the high bit), the MCLKs the LPB,
;        CPU and Graphics Engine may use; bits 1-0 swap the bytes of CPU accesses (big endian). MODE-153
;        (decision VP-FIFO-2) gives one CR54 in every mode, memory type and size, 30h: M = 6 MCLKs. It
;        follows no FIFO bound: on the V+ the streams FIFO thresholds of MM81EC keep the display from
;        running dry (V+ 7.5). Printed as 'want 6' where the 764 line has 'max'. db018 describes only
;        the LPB mode, and a tool may not read CR6F to tell (#267), so the LPB mode is taken.
; The bytes a second: the pixel clock (the predicted refresh, from the CRTC and clock registers, x
; the total pixels and lines, linecalc) x the bytes a pixel (BitsPerPixel rounded up to bytes). The
; memory size: 4F00h's TotalMemory (64 KB blocks), 1 MB or less the 4-byte FIFO. The MCLK: SR10/SR11
; (mclkrd). The entry cycle is the slowest the data book gives, not one measured (#157).
; Printed: M, its bound ('max', 764) or MODE-153's 6 ('want', 765), the FIFO, the memory, the bytes a
; second, the MCLK and N (CR60).
;   warn 01  764: M is above the bound: the FIFO may run empty while the CPU or the engine draws (on
;            the 764 cards: streaks under Windows 98, issue #156); a WARN, as the bound takes the
;            slowest entry cycle and the card's may be faster
;   warn 02  764: CR54 bits 2-0 (reserved) not 0 and stored: written back with them 0 (fifo_res),
;            CR54 reads them 0, so the mode set wrote them
;   warn 04  765: CR54 bits 7-2 not 30h (M not 6, MODE-153, a should rule; the BIOSes of both V+
;            boards leave 30h)
;   fail 02  765: CR54 bits 1-0 not 0: CPU accesses byte-swapped in a VESA mode on a PC
; INFO when 4F01h fails, the mode is not supported, 4F02h refuses it, or no refresh is predicted;
; INFO too on the Trio64 when CR54 bits 2-0 read set even after they were written 0, the chip shows
; them whatever the BIOS wrote (' chip sets bits 2-0' on the line; WARN 01 still comes first): the 2 MB
; Trio64 cards in 107h (issue #311), see fifo_res.
; The planar and text modes read through the VGA path, not this bound: one SKIP line for them.
; Expect PASS for every line on the current ROM, on either chip; on the 2 MB Trio64 cards 107h INFO.

s3_fifo:
        test word [groups],G_764
        jz .v
        cmp byte [chip],CHIP_T64
        je .t
        SKIPL C_S3,'Group 764: the Trio64 display FIFO M','not a Trio64 (chip)'
        jmp .v
.t:     mov byte [fifo5],0
        PS 13,10,'--- Display FIFO M (CR54): Trio64, 8-byte cycles less one (T32/64 7.4) ---',13,10
        call fifo_modes
.v:     test word [groups],G_765
        jz .r
        cmp byte [chip],CHIP_T64VP
        je .p
        SKIPL C_S3,'Group 765: the Trio64V+ display FIFO M, Streams Processor','not a Trio64V+ (chip)'
        jmp .r
.p:     mov byte [fifo5],1
        PS 13,10,'--- Display FIFO M (CR54): Trio64V+ in LPB mode, MCLKs (db018 7.5) ---',13,10
        call fifo_modes
        call s3_streams                 ; the Streams Processor registers (#314)
.r:     ret

fifo_modes:
        mov word [fi],0
        mov word [fskip],0
.l:     mov si,[fi]
        shl si,1
        mov ax,[mlist+si]
        cmp ax,0xFFFF
        je .d
        mov [vm],ax
        call getinfo
        jc .one                         ; 4F01h failed: the line says so
        test byte [mibuf],1
        jz .one
        test byte [mibuf],0x10          ; text
        jz .sk
        mov al,[mibuf+0x1B]
        cmp al,4                        ; packed pixel
        je .one
        cmp al,6                        ; direct colour
        je .one
.sk:    inc word [fskip]
        jmp .n
.one:   call fifo_one
.n:     inc word [fi]
        jmp .l
.d:     cmp word [fskip],0
        je .r
        SKIPL C_S3,'FIFO M of the planar and text modes','the VGA memory path, not this bound'
.r:     ret

fifo_one:
        mov ax,[vm]                     ; 'FIFO M mmmm'
        mov si,s_tbf+7
        mov cx,4
.h:     rol ax,4
        push ax
        and al,0x0F
        add al,'0'
        cmp al,'9'
        jbe .s
        add al,7
.s:     mov [si],al
        inc si
        pop ax
        loop .h
        mov byte [tcat],C_S3
        mov si,s_tbf
        call tbegins
        call getinfo
        jnc .i1
        call tdots
        PS '4F01 failed'
        jmp .info
.i1:    call presmode
        call flush
        call tdots
        test byte [mibuf],1
        jnz .sup
        PS 'not supported'
        jmp .info
.sup:   mov bx,[vm]
        call setm
        cmp ax,0x004F
        je .set
        PS 'mode set refused'
        jmp .info
.set:   call predict
        mov [phz],ax
        or ax,ax
        jnz .pr
        PS 'no refresh predicted'
        jmp .info
.pr:    mov ax,[mibuf+0x12]
        call linecalc
        RC 0x54
        mov [fcr54],al
        mov byte [fresc],0
        RC 0x60
        mov [fcr60],al
        call mclkrd
        mov [fmclk],eax
        movzx eax,word [phz]            ; the pixel clock (kHz) = Hz x 10 x H x V / 10000
        movzx ebx,word [li_h]
        mul ebx
        movzx ebx,word [li_v]
        mul ebx
        mov ebx,10000
        div ebx
        movzx ecx,byte [mibuf+0x19]     ; x the bytes a pixel -> kB/s
        add ecx,7
        shr ecx,3
        mul ecx
        mov [frate],eax
        mov dword [ffifo],128           ; the FIFO: 64 bytes with 1 MB (T32/64 7.4)
        cmp word [banks],16
        ja .f
        mov dword [ffifo],64
.f:     mov eax,[ffifo]                 ; B = FIFO x MCLK / rate (MCLKs)
        mul dword [fmclk]
        div dword [frate]
        mov [fb],eax
        movzx ebx,byte [fcr54]
        cmp byte [fifo5],1
        je .vp
        shr bx,3                        ; 764: M = bits 7-3, bound = B / 9 - 1, at most 31
        xor edx,edx
        mov ecx,9
        div ecx
        dec eax
        mov ecx,31
        test byte [fcr54],7
        jz .bd
        push eax
        call fifo_res
        pop eax
        jnc .chp
        WARNB 2
        jmp .bd
.chp:   mov byte [fresc],1              ; the chip shows them: INFO below
        jmp .bd
.vp:    mov ax,bx                       ; 765: M = bits 2, 7-3, CR54 = 30h (MODE-153)
        shr bx,3
        and ax,4
        shl ax,3
        or bx,ax
        movzx ebx,bx
        mov [fm],ebx
        mov dword [fbound],6            ; 'want 6'
        test byte [fcr54],3
        jz .vm
        FAILB 2
.vm:    mov al,[fcr54]
        and al,0xFC
        cmp al,0x30
        je .ok
        WARNB 4
        jmp .ok
.bd:    cmp eax,ecx                     ; signed: a negative bound fits no M
        jle .b1
        mov eax,ecx
.b1:    mov [fbound],eax
        movzx ebx,bx
        mov [fm],ebx
        cmp ebx,eax
        jle .ok
        WARNB 1
.ok:    PS 'M='
        mov eax,[fm]
        call pdec
        cmp byte [fifo5],1
        je .wnt
        PS ' max '
        jmp .bnd
.wnt:   PS ' want '
.bnd:   mov eax,[fbound]
        or eax,eax
        jns .bp
        mov al,'-'
        call putc
        neg eax
.bp:    call pdec
        call sp1
        mov eax,[ffifo]
        call pdec
        PS 'B FIFO '
        movzx eax,word [banks]
        shl eax,6
        call pdec
        PS 'KB '
        mov eax,[frate]                 ; MB/s with one decimal
        xor edx,edx
        mov ebx,100
        div ebx
        call pdec10
        PS 'MB/s MCLK '
        mov eax,[fmclk]
        call pkhz
        PS ' N='
        mov al,[fcr60]
        call phex2
        call fifovlog
        cmp byte [fresc],0
        je .end
        PS ' chip sets bits 2-0'
        cmp word [warns],0              ; WARN 01, M above the bound, is the line's verdict
        jne .end
.info:  mov byte [infoflag],1
.end:   call tend
        ret

; fifo_res: on the Trio64, CR54 bits 2-0 (reserved, T32/64 CR54) read set after the mode set. Did
; the mode set write them, or does the chip show them? CR54 is written again with them 0 and read:
; 0 now, they were stored, so the BIOS wrote them (WARN 02); still set, the chip shows them whatever
; is written (INFO). Seen on the 2 MB Trio64 cards (VI-941B, DSP-3364P) in 107h only (issue #311):
; the ROM writes CR54 = 30h once in that mode set (VGALOG /T), as in 112h, which reads back 30h;
; 107h reads 31h, also with 30h written after the mode set (S3TESTS /O CR54=30) and with SR18 bit 7
; (clock doubling) 0 or CR3A = 17h (3 refreshes a line, as 112h). Which state of 107h makes the
; chip show bit 0 is not known. CR54 is written back as found, so the mode is left as the BIOS set it.
; In: [fcr54] with bits 2-0 not 0, the S3 registers unlocked and the colour CRTC ports (setm, a
; graphics mode). Out: CF = 1 when the bits were stored, CF = 0 when the chip shows them;
; [fcr54w] = CR54 read after the write. Clobbers AX, DX.
fifo_res:
        mov dx,0x3D4
        mov al,0x54
        mov ah,[fcr54]
        and ah,0xF8
        out dx,ax
        inc dx
        in al,dx
        mov [fcr54w],al
        mov al,[fcr54]                  ; as found
        out dx,al
        test byte [fcr54w],7            ; clears CF
        jnz .r
        stc
.r:     ret

; /V: D:FIF mode= cr54= cr54w= cr60= phz= h= v= bpp= banks= mclk= rate= b= (rate in kB/s, b in
; MCLKs; cr54w= CR54 read again after fifo_res wrote it with bits 2-0 0, -- when not done)
fifovlog:
        cmp byte [vflag],1
        jne .r
        VS 'D:FIF mode='
        mov ax,[vm]
        call vhex4
        VS ' cr54='
        mov al,[fcr54]
        call vhex2
        VS ' cr54w='
        mov al,[fcr54w]
        cmp byte [fifo5],0              ; fifo_res ran: the Trio64, bits 2-0 set
        jne .nw
        test byte [fcr54],7
        jnz .w
.nw:    VS '--'
        jmp .c60
.w:     call vhex2
.c60:
        VS ' cr60='
        mov al,[fcr60]
        call vhex2
        VS ' phz='
        movzx eax,word [phz]
        call vdec
        VS ' h='
        movzx eax,word [li_h]
        call vdec
        VS ' v='
        movzx eax,word [li_v]
        call vdec
        VS ' bpp='
        movzx eax,byte [mibuf+0x19]
        call vdec
        VS ' banks='
        movzx eax,word [banks]
        call vdec
        VS ' mclk='
        mov eax,[fmclk]
        call vdec
        VS ' rate='
        mov eax,[frate]
        call vdec
        VS ' b='
        mov eax,[fb]
        call vdec
        call vnl
.r:     ret

s_tbf   db 'FIFO M 0000',0              ; fifo_one's name

; ======================================================================
; The Trio64V+ Streams Processor registers MM8180-MM81FC (group 765, after its FIFO M lines; issue
; #314), read through the new MMIO by INT 15h AH=87h copies (mmsread, src/tools/common/streams.inc,
; which says why not the Trio64-type window) in a mode with the enhanced functions on. Only read:
; nothing is written there. The rules: after POST MM81EC holds its power-on value 00003000h, all 24
; FIFO slots to the primary stream (POST-49; V+ 21), and MODE-153 has every mode set write that
; value back (since the cleanroom export of 12 December 2026); our ROM writes it at POST only, as a
; mode set's write locked Windows 98 on the STB (issue #372). A mode set writes none of the other
; 21 registers (MODE-162), and our ROM writes none of them, by POST or by a mode set (bios.md).
; The first
; line reads them in VESA mode 101h (4F02h 8101h), as the run before left them; each other line
; after one mode set of spmodes, against that first read. After a mode set below 100h (AH=00h) the
; read takes 4F02h 8101h too: in a VGA mode the enhanced functions are off, and on the STB
; Powergraph 64 a read in mode 03h hung the machine (streams.inc). Each register is compared in the
; fields the data book defines (spmask, V+ 21): bits it leaves reserved read 1 after a power-on but
; not always later (issue #314), so they are no evidence of a write. The mode lines judge only the
; fields with a power-on value (sppow): a register the book leaves undefined after a power-on
; (MM81C0-MM81C8, MM81D0-MM81D8, MM81F0-MM81FC, MM81CC bits 31-8, MM81DC bits 29-0) can change
; with no write: on the STB MM81C0 bit 4 read 0, 1 and 0 again over the seven reads of one run
; (765_016, issue #325). Those fields get one INFO line after the mode lines.
;   Streams as found, in 101h   warn 01  MM81EC (bits 18, 16-0) not 3000h, the power-on value POST
;                               leaves (POST-49) and MODE-153 has the 4F02h 8101h before the read
;                               write back (our ROM: POST only, #372); a WARN, as both are should
;                               rules and a driver's value may stay
;   Streams after mode xxh, Streams after 4F02 xxxxh
;                               fail 01  MM81EC changed (MODE-153)
;                               warn 02  another register with a power-on value changed: a mode set
;                                        writes none (MODE-162, a should rule; our ROM, bios.md)
;   Streams without a power-on value
;                               INFO     in how many of the mode lines' reads a field without a
;                                        power-on value differs from the first read, and the first
;                                        such change: the mode set before it, MM81xx=actual(first)
; Printed: MM81EC=actual(expected), and with warn 02 the first other register that changed and how
; many did. INFO when the mode set is refused or a copy fails (the INT 15h AH=87h status: no memory
; manager or system BIOS that copies from above 16 MB), or when every copy works but nothing answers
; at the new MMIO (MM81EC FFFFFFFFh, streams.inc, issue #316); after an INFO first line the mode
; lines are one SKIP line. /V: a D:SPR record per read. Expect PASS for every line on the current
; ROM, and the INFO line.
;   After the first line, from the same read, the LPB mode register MMFF00 (V+ 22; issue #424):
;   LPB as found, in 101h       warn 01  MMFF00 bit 0 = 1: the LPB on. POST-49 has it off after POST,
;                               its power-on value, which POST does not write ("Once enabled, the
;                               LPB is reset either by a system reset or via bit 4", V+ 22); a
;                               WARN, as a should rule, and whether a warm boot after a driver
;                               that turned it on resets it is open (spec A open question 16)
; Printed: MMFF00=actual. After an INFO first line it is a SKIP line too.

s3_streams:
        PS 13,10,'--- Streams Processor MM8180-MM81FC, LPB MMFF00: the POST values, kept by the mode sets (db018 21, 22) ---',13,10
        mov byte [tcat],C_S3
        TBK 'Streams as found, in 101h'
        mov word [spmode],0x8101
        call tdots
        call spread
        jc .i0
        xor bx,bx                       ; the reference for the mode lines
.c:     mov eax,[mmsbuf+bx]
        mov [spref+bx],eax
        add bx,4
        cmp bx,32*4
        jb .c
        mov eax,[mmsbuf+SP_EC]
        and eax,[spmask+SP_EC]
        mov ebx,0x3000
        cmp eax,ebx
        je .p0
        WARNB 1
.p0:    call spec
        call tend
        call sp_lpb
        mov word [spi],0
        mov word [spuc],0               ; for the INFO line: no read, no change yet
        mov word [spur],0
        mov byte [spufirst],0xFF
.l:     mov si,[spi]
        shl si,1
        mov ax,[spmodes+si]
        cmp ax,0xFFFF
        je .u
        mov [spmode],ax
        call sp_one
        inc word [spi]
        jmp .l
.u:     jmp sp_undef
.i0:    call spinfo
        call tend
        SKIPL C_S3,'LPB as found, in 101h','no first read (the line above)'
        SKIPL C_S3,'Streams after the mode sets','no first read (the line above)'
.r:     ret

; sp_lpb - the LPB line after the first Streams line (s3_streams): MMFF00 of the same read, WARN 01
; when bit 0 (the LPB on) is set.
sp_lpb: mov byte [tcat],C_S3
        TBK 'LPB as found, in 101h'
        call tdots
        test byte [mmslpb],1
        jz .p
        WARNB 1
.p:     PS 'MMFF00='
        mov eax,[mmslpb]
        call phex8
        jmp tend

; sp_one - the line of mode [spmode]: its name, the mode set and the read (spread), the compare
; with spref in the fields with a power-on value (sppow); a change in the others goes to spund.
sp_one: mov ax,[spmode]
        mov si,s_spa+19                 ; 'Streams after mode xxh'
        cmp ax,0x100
        jb .h
        mov si,s_spv+19                 ; 'Streams after 4F02 xxxxh'
        xchg al,ah
        call sphex
        xchg al,ah
.h:     call sphex
        mov si,s_spa
        cmp word [spmode],0x100
        jb .n
        mov si,s_spv
.n:     mov byte [tcat],C_S3
        call tbegins
        call tdots
        call spread
        jc .info
        mov byte [spfirst],0xFF
        mov word [spn],0
        inc word [spur]
        mov byte [spuchg],0
        xor bx,bx
.c:     mov eax,[mmsbuf+bx]
        xor eax,[spref+bx]
        and eax,[spmask+bx]             ; 0 for the dwords that are no register
        jz .nx
        test eax,[sppow+bx]             ; a field with a power-on value changed
        jz .u
        inc word [spn]
        cmp bx,SP_EC
        jne .o
        FAILB 1
        jmp .u
.o:     WARNB 2
        cmp byte [spfirst],0xFF
        jne .u
        mov [spfirst],bl
.u:     mov edx,[sppow+bx]              ; one without: for the INFO line
        not edx
        test eax,edx
        jz .nx
        call spund
.nx:    add bx,4
        cmp bx,32*4
        jb .c
        mov ebx,[spref+SP_EC]
        and ebx,[spmask+SP_EC]
        call spec
        cmp byte [spfirst],0xFF
        je .e
        PS ' MM81'
        movzx bx,byte [spfirst]
        lea ax,[bx+0x80]
        call phex2
        mov al,'='
        call putc
        mov eax,[mmsbuf+bx]
        and eax,[sppow+bx]
        call phex8
        mov al,'('
        call putc
        mov eax,[spref+bx]
        and eax,[sppow+bx]
        call phex8
        PS ') '
        movzx eax,word [spn]
        call pdec
        PS ' changed'
        jmp .e
.info:  call spinfo
.e:     call tend
        ret

; spund - in the read of sp_one a field without a power-on value changed in the register at BX (its
; offset in mmsbuf): the read counts once in [spuc]; the first such change of the run is kept for
; sp_undef (the mode set, the register, its value and the first read's in those fields). Keeps BX.
spund:  cmp byte [spuchg],0
        jne .f
        mov byte [spuchg],1
        inc word [spuc]
.f:     cmp byte [spufirst],0xFF
        jne .r
        mov [spufirst],bl
        mov ax,[spmode]
        mov [spumode],ax
        mov edx,[sppow+bx]
        not edx
        and edx,[spmask+bx]
        mov eax,[mmsbuf+bx]
        and eax,edx
        mov [spuact],eax
        mov eax,[spref+bx]
        and eax,edx
        mov [spuref],eax
.r:     ret

; sp_undef - the INFO line after the mode lines (s3_streams): in how many of their reads a field
; without a power-on value differed from the first read, and the first such change:
; 'n of m reads changed, first after mode xxh: MM81xx=actual(first)'.
sp_undef:
        mov byte [tcat],C_S3
        TBK 'Streams without a power-on value'
        call tdots
        movzx eax,word [spuc]
        call pdec
        PS ' of '
        movzx eax,word [spur]
        call pdec
        PS ' reads changed'
        cmp byte [spufirst],0xFF
        je .e
        PS ', first after '
        mov ax,[spumode]
        cmp ax,0x100
        jae .v
        PS 'mode '
        call phex2
        jmp .m
.v:     PS '4F02 '
        call phex4
.m:     PS 'h: MM81'
        movzx ax,byte [spufirst]
        add ax,0x80
        call phex2
        mov al,'='
        call putc
        mov eax,[spuact]
        call phex8
        mov al,'('
        call putc
        mov eax,[spuref]
        call phex8
        mov al,')'
        call putc
.e:     mov byte [infoflag],1
        jmp tend

; spread - the mode set of [spmode], then the copies (mmsread). Below 100h the mode is set by AH=00h
; and the read takes 4F02h 8101h (s3_streams says why). Out: CF clear, the registers in mmsbuf; or CF
; set, AL = 1 (4F02h refused) or 2 (a copy failed, [mmserr], or nothing answered, [mmsnone]). /V:
; D:SPR mode= err= v= (the 22 registers of mmstab, in its order; a register not read prints as
; --------) lpb= (MMFF00, -------- when not read).
spread: mov bx,[spmode]
        cmp bx,0x100
        jae .v
        mov ax,bx                       ; AH = 00h, AL = the mode
        int 0x10
        mov bx,0x8101
.v:     call setm
        cmp ax,0x004F
        jne .ref
        call mmsread
        pushf
        call splog
        popf
        mov al,2
        ret
.ref:   mov al,1
        stc
        ret

; spinfo - the detail of an INFO line from spread's AL. Sets [infoflag].
spinfo: cmp al,1
        jne .c
        PS 'mode set refused'
        jmp .r
.c:     cmp byte [mmsnone],0
        je .ce
        PS 'no answer at the new MMIO (MM81EC FFFFFFFFh)'
        jmp .r
.ce:    PS 'INT 15h AH=87h error '
        mov al,[mmserr]
        call phex2
.r:     mov byte [infoflag],1
        ret

; spec - print MM81EC=actual(EBX) in the fields of spmask.
spec:   PS 'MM81EC='
        mov eax,[mmsbuf+SP_EC]
        and eax,[spmask+SP_EC]
        call phex8
        mov al,'('
        call putc
        mov eax,ebx
        call phex8
        mov al,')'
        jmp putc

; sphex - AL as two hex digits at SI, SI past them.
sphex:  push ax
        shr al,4
        call .n
        pop ax
        push ax
        and al,0x0F
        call .n
        pop ax
        ret
.n:     add al,'0'
        cmp al,'9'
        jbe .s
        add al,7
.s:     mov [si],al
        inc si
        ret

; /V: D:SPR mode=xxxx err=xx v=<the 22 registers of mmstab> lpb=<MMFF00> after each read
splog:  cmp byte [vflag],1
        jne .r
        VS 'D:SPR mode='
        mov ax,[spmode]
        call vhex4
        VS ' err='
        mov al,[mmserr]
        call vhex2
        VS ' v='
        mov si,mmstab
.l:     lodsw
        or ax,ax
        jz .e
        sub ax,0x8180
        mov bx,ax
        shr bx,2
        call vsp
        cmp byte [mmshave+bx],0
        je .no
        mov bx,ax
        mov eax,[mmsbuf+bx]
        call vhex8
        jmp .l
.no:    VS '--------'
        jmp .l
.e:     VS ' lpb='
        cmp byte [mmslpbok],0
        je .nl
        mov eax,[mmslpb]
        call vhex8
        jmp .n
.nl:    VS '--------'
.n:     call vnl
.r:     ret

SP_EC   equ 0x81EC-0x8180               ; MM81EC in mmsbuf, spref and spmask
; the mode sets of the lines after the first: AH=00h below 100h, else 4F02h; FFFFh ends. 03h, 12h
; and 13h, the standard modes; 101h; 8111h and 8114h with bit 15 (memory kept), as a display driver
; calls them at a switch to full screen and back (Q-2026-12-06-1)
spmodes dw 0x0003,0x0012,0x0013,0x0101,0x8111,0x8114,0xFFFF
s_spa   db 'Streams after mode 00h',0
s_spv   db 'Streams after 4F02 0000h',0
align 4
; the fields the data book defines in each register (V+ 21), one dword per offset from MM8180; 0 for
; the dwords that are no register (V+ table A-6)
spmask  dd 0x77000000,0x17FFFFFF,0,0         ; 8180 PSFC PSIDF; 8184 KC, RGB CC, key low
        dd 0x77000FFF,0x00FFFFFF,0x07FF07FF,0 ; 8190 SFC SDIF, DDA; 8194 key high; 8198 K1, K2
        dd 0x07001C1C,0,0,0                   ; 81A0 compose mode, Kp, Ks
        dd 0,0,0,0
        dd 0x003FFFFF,0x003FFFFF,0x00000FFF,0x00000077 ; 81C0, 81C4 addresses; 81C8 stride; 81CC LST LSL LIS SBS PBS
        dd 0x003FFFFF,0x003FFFFF,0x00000FFF,0xDFF81FF8 ; 81D0, 81D4 addresses; 81D8 stride; 81DC OOC TSS, fetch
        dd 0x000007FF,0x000007FF,0x00000FFF,0x0005FFFF ; 81E0 K1, 81E4 K2, 81E8 DDA; 81EC EWS RP RL, FIFO
        dd 0x07FF07FF,0x07FF07FF,0x07FF07FF,0x07FF07FF ; 81F0-81FC the window starts and sizes
; the fields of spmask with a power-on value in the data book (V+ 21), which the mode lines judge:
; MM8180-MM81A0 and MM81E0-MM81EC whole, MM81CC bits 7-0 (xxxxxx00h) and MM81DC bits 31-30 (00b);
; 0 for the registers whose power-on value is undefined (MM81C0-MM81C8, MM81D0-MM81D8,
; MM81F0-MM81FC; the INFO line) and for the dwords that are no register
sppow   dd 0x77000000,0x17FFFFFF,0,0         ; 8180, 8184
        dd 0x77000FFF,0x00FFFFFF,0x07FF07FF,0 ; 8190, 8194, 8198
        dd 0x07001C1C,0,0,0                   ; 81A0
        dd 0,0,0,0
        dd 0,0,0,0x00000077                   ; 81CC LST LSL LIS SBS PBS
        dd 0,0,0,0xC0000000                   ; 81DC OOC (bit 31) and bit 30
        dd 0x000007FF,0x000007FF,0x00000FFF,0x0005FFFF ; 81E0 K1, 81E4 K2, 81E8 DDA; 81EC
        dd 0,0,0,0

; Printed after the refresh: line frequency in kHz, H = total pixels per line (the 'clock' value an
; LCD's manual adjustment wants) and V = total lines, from CR00/CR01/CR06/CR07/CR5D/CR5E.

lineinfo:                               ; AX = XRes for VESA graphics modes, 0 = VGA dot method
        call linecalc
        movzx eax,word [hz]             ; kHz*10 = Hz*10 * lines / 1000
        movzx ebx,word [li_v]
        imul eax,ebx
        xor edx,edx
        mov ebx,1000
        div ebx
        call sp1
        call pdec10
        PS 'kHz H'
        movzx eax,word [li_h]
        call pdec
        PS ' V'
        movzx eax,word [li_v]
        call pdec
        ret

; linecalc: lineinfo's totals without the print: AX = XRes (0 = the VGA dot method) -> [li_h] the
; total pixels a line, [li_v] the total lines. Keeps no registers but the segment registers.
linecalc:
        mov [li_x],ax
        RC 0x5D
        mov [li_5d],al
        RC 0
        movzx ecx,al
        test byte [li_5d],1
        jz .h1
        add ecx,256
.h1:    add ecx,5                       ; character clocks per line
        cmp word [li_x],0
        je .vga
        RC 1
        movzx ebx,al
        test byte [li_5d],2
        jz .h2
        add ebx,256
.h2:    inc ebx                         ; displayed character clocks
        movzx eax,word [li_x]
        imul eax,ecx
        xor edx,edx
        div ebx                         ; total pixels = XRes * total / displayed
        jmp .h
.vga:   RS 1
        mov bl,9
        test al,1
        jz .c9
        mov bl,8
.c9:    movzx ebx,bl
        imul ecx,ebx
        test al,8
        jz .c1
        shl ecx,1
.c1:    mov eax,ecx
.h:     mov [li_h],ax
        RC 6
        movzx ebx,al
        RC 7
        test al,1
        jz .v1
        add bx,0x100
.v1:    test al,0x20
        jz .v2
        add bx,0x200
.v2:    RC 0x5E
        test al,1
        jz .v3
        add bx,0x400
.v3:    add bx,2
        mov [li_v],bx
        ret

; After lineinfo in a VESA graphics mode: the horizontal sync and blank against VESA DMT (#90).
; Printed: HS = sync and HB = blank in character clocks, with the expected value in brackets when
; it differs (WARN 40 of vesa_one). The registers give the pulses: blank from CR02 (bit 8 in CR5D
; bit 2) to the first character clock after it whose low 6 bits equal End Horizontal Blank (CR03
; bits 4-0, CR05 bit 7 as bit 5), sync from CR04 (bit 8 in CR5D bit 4) to the first one whose low 5
; bits equal CR05 bits 4-0 (Ferraro 10.4.4 to 10.4.7; T32/64 CR5D), so at most 64 and 32
; character clocks. Pixels a character clock = XRes / the displayed character clocks (CR01, bit 8
; in CR5D bit 1); a mode where that does not divide is not judged. The timing is judged only when
; it is a DMT timing: XRes, YRes, the total pixels and lines (lineinfo) and, where DMT has more
; than one timing with those totals, the measured refresh within 1.5 Hz match a dmttab entry. Then
;   sync  = DMT's sync width, or 32 where that is longer (the most the 5-bit field gives);
;   blank = DMT's blank (the total less the active pixels: DMT has no border) ends at the line's
;           end, HT: accepted from HT - 2 to HT (a blank ending at HT - 1 shows a black strip on
;           the 764-P and 764X, so a BIOS may end it 2 early, issue #50), or exactly 64 where the
;           blank start is more than 64 character clocks before HT (the most the 6-bit field gives).
; With CR5D bit 3 or 5 set (the S3 extensions of the blank by 64 and the sync by 32 DCLKs) that
; pulse is not judged. Interlaced modes are not judged. With /V a D:HPL record.

hpdmt:  RC 0x42
        test al,0x20                    ; interlaced
        jnz .r
        movzx bx,byte [li_5d]
        RC 0
        movzx cx,al
        test bl,1
        jz .t1
        inc ch
.t1:    add cx,5
        mov [hp_ht],cx
        RC 1
        movzx cx,al
        test bl,2
        jz .t2
        inc ch
.t2:    inc cx                          ; displayed character clocks
        mov ax,[li_x]
        xor dx,dx
        div cx
        test dx,dx
        jnz .r                          ; XRes not a whole number of character clocks
        mov [hp_ppc],ax
        mov [hp_ha],cx
        RC 2
        movzx cx,al
        test bl,4
        jz .t3
        inc ch
.t3:    mov [hp_hbs],cx
        RC 4
        movzx cx,al
        test bl,0x10
        jz .t4
        inc ch
.t4:    mov [hp_hss],cx
        RC 5
        mov dl,al
        and al,0x1F                     ; sync = ((end - start - 1) and 1Fh) + 1
        sub al,[hp_hss]
        dec al
        and al,0x1F
        inc al
        mov [hp_hs],al
        RC 3
        and al,0x1F
        test dl,0x80
        jz .t5
        or al,0x20
.t5:    sub al,[hp_hbs]                 ; blank = ((end - start - 1) and 3Fh) + 1
        dec al
        and al,0x3F
        inc al
        mov [hp_hb],al
        ; the DMT timing
        mov si,dmttab
        mov byte [hp_dmt],0
.f:     mov ax,[si]
        test ax,ax
        jz .nod
        cmp ax,[li_x]
        jne .fn
        mov ax,[si+2]
        cmp ax,[mibuf+0x14]
        jne .fn
        mov ax,[si+6]
        cmp ax,[li_v]
        jne .fn
        mov ax,[hp_ht]
        mul word [hp_ppc]
        cmp ax,[si+4]
        jne .fn
        mov ax,[si+10]
        test ax,ax
        jz .got
        sub ax,[hz]
        jns .f1
        neg ax
.f1:    cmp ax,15
        jbe .got
.fn:    add si,12
        inc byte [hp_dmt]
        jmp .f
.nod:   mov byte [hp_dmt],0xFF
        mov byte [hp_es],0
        mov byte [hp_eb],0
        jmp .pr
.got:   mov ax,[si+8]                   ; DMT sync in character clocks, at most 32
        xor dx,dx
        div word [hp_ppc]
        cmp ax,32
        jbe .g1
        mov ax,32
.g1:    test byte [li_5d],0x20
        jz .g2
        xor ax,ax                       ; extended by CR5D bit 5: not judged
.g2:    mov [hp_es],al
        mov ax,[hp_ht]                  ; the blank: 64 when HT is further away, else its end
        sub ax,[hp_hbs]
        cmp ax,64
        jbe .g3
        mov al,64
        jmp .g4
.g3:    mov al,0xFE                     ; FEh: the end from HT - 2 to HT
.g4:    test byte [li_5d],0x08
        jz .g5
        xor al,al                       ; extended by CR5D bit 3: not judged
.g5:    mov [hp_eb],al
.pr:    PS ' HS'
        movzx eax,byte [hp_hs]
        call pdec
        mov al,[hp_es]
        test al,al
        jz .p1
        cmp al,[hp_hs]
        je .p1
        WARNB 0x40
        call .brk
.p1:    PS ' HB'
        movzx eax,byte [hp_hb]
        call pdec
        mov al,[hp_eb]
        test al,al
        jz .p3
        cmp al,0xFE
        je .p2
        cmp al,[hp_hb]
        je .p3
        WARNB 0x40
        call .brk
        jmp .p3
.p2:    movzx ax,byte [hp_hb]           ; blank end = start + width, from HT - 2 to HT
        add ax,[hp_hbs]
        mov dx,[hp_ht]
        cmp ax,dx
        ja .p2f
        add ax,2
        cmp ax,dx
        jae .p3
.p2f:   WARNB 0x40
        mov ax,[hp_ht]                  ; expected: the width that ends at HT - 2
        sub ax,[hp_hbs]
        sub ax,2
        call .brk
.p3:    VS 'D:HPL ppc='
        movzx eax,word [hp_ppc]
        call vdec
        VS ' ht='
        movzx eax,word [hp_ht]
        call vdec
        VS ' ha='
        movzx eax,word [hp_ha]
        call vdec
        VS ' hbs='
        movzx eax,word [hp_hbs]
        call vdec
        VS ' hbe='
        movzx eax,byte [hp_hb]
        add ax,[hp_hbs]
        call vdec
        VS ' hss='
        movzx eax,word [hp_hss]
        call vdec
        VS ' hse='
        movzx eax,byte [hp_hs]
        add ax,[hp_hss]
        call vdec
        VS ' dmt='
        mov al,[hp_dmt]
        call vhex2
        call vnl
.r:     ret
.brk:   push ax                         ; AL = the expected value, printed in brackets
        mov al,'('
        call putc
        pop ax
        movzx eax,al
        call pdec
        mov al,')'
        jmp putc

; VESA DMT 1.0 rev. 13 (standards/vesa/VESA-DMT-1.13.pdf) timings of the sizes a VBE mode has:
; active pixels, lines, total pixels, total lines, sync pixels, refresh in Hz x 10 (0 = the only
; timing with these totals, any rate)
%macro DMT 6
        dw %1,%2,%3,%4,%5,%6
%endmacro
dmttab: DMT  640, 350,  832, 445,  64, 0        ; 85 Hz
        DMT  640, 400,  832, 445,  64, 0        ; 85 Hz
        DMT  720, 400,  936, 446,  72, 0        ; 85 Hz
        DMT  640, 480,  800, 525,  96, 0        ; 60 Hz
        DMT  640, 480,  832, 520,  40, 0        ; 72 Hz
        DMT  640, 480,  840, 500,  64, 0        ; 75 Hz
        DMT  640, 480,  832, 509,  56, 0        ; 85 Hz
        DMT  800, 600, 1024, 625,  72, 0        ; 56 Hz
        DMT  800, 600, 1056, 628, 128, 0        ; 60 Hz
        DMT  800, 600, 1040, 666, 120, 0        ; 72 Hz
        DMT  800, 600, 1056, 625,  80, 0        ; 75 Hz
        DMT  800, 600, 1048, 631,  64, 0        ; 85 Hz
        DMT 1024, 768, 1344, 806, 136, 0        ; 60 Hz
        DMT 1024, 768, 1328, 806, 136, 0        ; 70 Hz
        DMT 1024, 768, 1312, 800,  96, 0        ; 75 Hz
        DMT 1024, 768, 1376, 808,  96, 0        ; 85 Hz
        DMT 1152, 864, 1600, 900, 128, 0        ; 75 Hz
        DMT 1280, 960, 1800,1000, 112, 0        ; 60 Hz
        DMT 1280, 960, 1728,1011, 160, 0        ; 85 Hz
        DMT 1280,1024, 1688,1066, 112, 600      ; 60 Hz
        DMT 1280,1024, 1688,1066, 144, 750      ; 75 Hz
        DMT 1280,1024, 1728,1072, 160, 0        ; 85 Hz
        DMT 1600,1200, 2160,1250, 192, 0        ; 60, 65, 70, 75 and 85 Hz: the same widths
        dw 0

; Datasheet checks of the registers the BIOS programmed for the current VESA mode:
; pitch (CR13 + CR51 bits 5-4 / CR43 bit 2, unit from CR31/CR14/CR17, a quarter of the CR31 bit 3
; dword unit in a planar mode, whose BytesPerScanLine counts one plane) = 4F01 BytesPerScanLine,
; vertical display end = YRes * character height, horizontal display end a multiple of XRes (fail 100);
; CR67 colour mode fits the bpp, packed 24 bpp needs SR0B 7xh, clock doubling (CR67 mode 1) needs
; SR18 bit 7 and SR15 bit 4 or 6 and nothing else may use SR18 bit 7, DCLK VCO in the datasheet range
; [vcodsmin]-[vcomax] (fail 200): 135-340 MHz on the Trio64V2 (section 3.6 raises the maximum, the
; minimum stays the Trio64V+ one; PLL-1, V2-PLL-1), 135-270 MHz on the Trio32/64/V+ (section 9.1), the
; PLL N and M values at least 1 (section 9.1, PLL-2, printed as 'PLL N=0' and 'PLL M=0'), clock
; doubling never with the Streams Processor active (CLK-4), packed 24 bpp (mode 12, CLK-2) either by
; CR67 = 0111b or by SRB bits 7-4 = 0111b with SRB bit 3 = 1 and CR67 = 0000b, and not on a Trio64
; (the Trio32/Trio64 book: Trio32 only) and, on the Trio64V2, no reserved R code
; in SR12 bits 7-5 (V2-PLL-3, printed as 'PLL R code'). A VCO inside the datasheet range but below
; [vcomin] is WARN 08; [vcomin] is the datasheet's 135 MHz on every chip (section 9.1 words the range as
; 'should'; the Trio64V2 book raises only the maximum, V2-PLL-2), so it does not occur. The MCLK check
; in post_tests uses 135 MHz to [mvcomax].

; DCLK above the chip's maximum is WARN 02 (CLK-1; packed 24 by either encoding counts as packed;
; Trio64V2: 95 MHz, 170 doubled, 75 packed 24, 50 at 32 bpp,
; 80 single clocked with the Streams Processor on (CR67 bits 3-2 = 11b, V2-CLK-2); Trio32/64/V+: 80,
; 135 doubled, 75 packed 24, 50 at 32 bpp); CR50 pixel length WARN 04; interlace WARN 10; then the
; register rules of regchk (FAIL 1000, WARN 80).

dschk:  call rdall
        ; CRTC pitch (CR13 + CR51 5-4, or CR43 bit 2) in the addressing unit (CR31.3 -> dwords;
        ; in a planar mode a dword is a byte of each plane, so 4F01 counts a quarter: issue #99)
        movzx ax,byte [q_r13]
        mov bl,[q_r51]
        shr bl,4
        and bl,3
        jz .p1
        mov ah,bl
        jmp .p2
.p1:    test byte [q_r43],4
        jz .p2
        mov ah,1
.p2:    mov cx,8
        test byte [q_r31],8
        jz .p4
        cmp byte [mibuf+0x1B],3         ; planar: 8 bytes of memory are 2 of each plane
        jne .p3
        mov cx,2
        jmp .p3
.p4:    test byte [q_r14],0x40
        jnz .p3
        mov cx,4
        test byte [q_r17],0x40
        jz .p3
        mov cx,2
.p3:    mul cx
        cmp ax,[mibuf+0x10]
        je .v
        FAILB 0x100
        mov [tmpw],ax
        PS 'pitch='
        movzx eax,word [tmpw]
        call pdec
        call sp1
.v:     ; vertical display end vs YRes (interlaced: one field shows half the lines)
        call getvde
        test byte [q_r42],0x20
        jz .v0
        shl ax,1
.v0:    mov [tmpw],ax
        mov al,[q_r09]
        and ax,0x1F
        inc ax
        test byte [q_r09],0x80
        jz .v1
        shl ax,1
.v1:    mul word [mibuf+0x14]
        cmp ax,[tmpw]
        je .h
        FAILB 0x100
        PS 'vde='
        movzx eax,word [tmpw]
        call pdec
        call sp1
.h:     ; horizontal display end must be a clean multiple of XRes
        movzx ax,byte [q_r01]
        test byte [q_r5d],2
        jz .h1
        inc ah
.h1:    inc ax
        shl ax,4                        ; *8 *2
        xor dx,dx
        div word [mibuf+0x12]
        or dx,dx
        jz .cm
        FAILB 0x100
        PS 'hde '
.cm:    ; CR67 colour mode vs BPP (datasheet table 8-1 / CR67 definition)
        mov al,[q_r67]
        shr al,4
        mov [cmode],al
        mov bl,[mibuf+0x19]
        mov bh,[mibuf+0x1B]
        cmp bh,3
        jne .c1
        mov si,cm_pl
        jmp .c9
.c1:    cmp bl,8
        jne .c2
        mov si,cm_8
        jmp .c9
.c2:    cmp bl,15
        je .c15
        cmp bl,16
        jne .c3
        cmp byte [mibuf+0x21],5
        je .c15
        mov si,cm_16
        jmp .c9
.c15:   mov si,cm_15
        jmp .c9
.c3:    mov si,cm_24
.c9:    lodsb
        cmp al,0xFF
        je .cbad
        cmp al,[cmode]
        je .cok
        jmp .c9
.cbad:  FAILB 0x200
        mov ax,0x6703
        mov bl,[q_r67]
        and bl,0xF0
        mov bh,0
        call mm_add
.cok:   mov byte [pk24],0               ; packed 24 bpp, mode 12 (CLK-2)
        cmp byte [cmode],7              ; CR67 0111b: mode 12 by the CR67 description
        je .pk
        cmp byte [mibuf+0x19],24
        jne .cok2
        cmp byte [cmode],0
        jne .cok2
        RS 0x0B                         ; mode 12 by section 8: SRB bits 7-4 = 0111b and bit 3 = 1
        mov [tmpb],al                   ; with CR67 bits 7-4 = 0000b
        and al,0xF8
        cmp al,0x78
        je .pk
        FAILB 0x200
        mov bl,[tmpb]
        and bl,0xF8
        mov bh,0x78
        mov ax,0x0B02
        call mm_add
.pk:    mov byte [pk24],1
        cmp byte [chip],CHIP_T64        ; the Trio32/Trio64 book: mode 12 "Trio32 only"
        jne .cok2
        FAILB 0x200
        PS 'packed 24 on a Trio64 '
.cok2:  ; clock doubling pairing (SR18_7, SR15 bit 4 or 6)
        mov al,[q_rs18]
        and al,0x80
        cmp byte [cmode],1
        jne .d1
        or al,al
        jz .dbad
        test byte [q_rs15],0x50
        jnz .d2
.dbad:  FAILB 0x200
        mov ax,0x1802
        mov bl,[q_rs18]
        mov bh,0x80
        call mm_add
        jmp .d2
.d1:    or al,al
        jnz .dbad
.d2:    cmp byte [cmode],1              ; no clock doubling with the Streams Processor active (CLK-4,
        jne .d3                         ; Trio64V+ SRB/CR67: chips with a Streams Processor)
        test byte [q_r67],0x0C
        jz .d3
        cmp byte [chip],CHIP_T32
        je .d3
        cmp byte [chip],CHIP_T64
        je .d3
        FAILB 0x200
        mov ax,0x6703
        mov bl,[q_r67]
        and bl,0x0C
        mov bh,0
        call mm_add
.d3:    ; PLL limits
        cmp byte [csel],3
        jne .mm
        mov al,[q_rs12]                 ; Trio64V2: reserved R code (V2-PLL-3)
        call rcheck
        jnc .rc
        FAILB 0x200
        PS 'PLL R code '
.rc:    test byte [q_rs12],0x1F         ; datasheet: N at least 1 (PLL-2)
        jnz .n0
        FAILB 0x200
        PS 'PLL N=0 '
.n0:    test byte [q_rs13],0x7F         ; and M at least 1 (PLL-2)
        jnz .n1
        FAILB 0x200
        PS 'PLL M=0 '
.n1:    mov eax,[vco]                   ; the datasheet VCO range (src/tools/common/chip.inc, PLL-1, V2-PLL-1)
        cmp eax,[vcodsmin]
        jb .vb
        cmp eax,[vcomax]
        ja .vb
        cmp eax,[vcomin]                ; below [vcomin] (135 MHz on every chip): WARN 08
        jae .lim
        WARNB 8
        jmp .vp
.vb:    FAILB 0x200
.vp:    PS 'VCO '
        mov eax,[vco]
        call pkhz
        call sp1
.lim:   mov eax,[dsingle]
        cmp byte [cmode],1
        jne .l1
        mov eax,[ddouble]
.l1:    cmp byte [pk24],1               ; either encoding of mode 12
        jne .l2
        mov eax,[dpack24]
.l2:    cmp byte [cmode],13
        jne .l3
        mov eax,[d32]
.l3:    mov bl,[q_r67]                  ; Streams Processor on (CR67 bits 3-2 = 11b) and single
        and bl,0x0C                     ; clocked: at most [dstream] (V2-CLK-2)
        cmp bl,0x0C
        jne .l4
        cmp byte [cmode],1
        je .l4
        cmp eax,[dstream]
        jbe .l4
        mov eax,[dstream]
.l4:    cmp [dclk],eax
        jbe .mm
        WARNB 2
.mm:    call mapchk
        ; CR50 GE pixel length and width (warn only)
        mov al,[q_r50]
        shr al,4
        and al,3
        mov bl,[mibuf+0x19]
        mov ah,0
        cmp bl,8
        jbe .g1
        mov ah,1
        cmp bl,16
        jbe .g1
        mov ah,3
        cmp bl,32
        je .g1
        jmp .g2
.g1:    cmp byte [mibuf+0x1B],3
        je .g2
        cmp al,ah
        je .g2
        WARNB 4
.g2:
.g3:    test byte [q_r42],0x20
        jz .g6
        WARNB 0x10
.g6:    call regchk
        ret

; Register rules after a VESA mode set (fact-base/s3/chip-rules.md), on [q_*] from rdall. Every chip:
;   FAIL 1000 SR15 bit 5 set ("This register must never be left set to 1", REG-1)
; Trio64V+, Trio64V2, Trio64UV+ (the chips with a Streams Processor):
;   FAIL 1000 CR66 bit 3 = 1 with bit 7 = 0: "illegal and causes a system hang" (Trio64UV+ update
;             ER010-B item 1, about the Trio64V+ data book, REG-2)
; Trio64UV+:
;   FAIL 1000 CR83 bits 1-0 = 11b: "illegal and causes on-screen noise" (ER010-B item 3, UV-REG-1)
;   WARN 80   with DAC power saving on (CR85 bit 3 = 0), CR86 bits 6-0 not at least 1 less than the
;             End Horizontal Blank value (UV+ CR86, UV-REG-2; the same rule as V2-REG-3 below)
; Trio64V2:
;   FAIL 1000 CR32 bit 3 set ("Reserved = 0. This bit should never be set to 1", V2-REG-2)
;   WARN 80   CR86 bit 7 = 0 (DAC power saving on) and CR86 bits 6-0 not at least 1 less than the End
;             Horizontal Blank value of CR5D bit 3, CR05 bit 7 and CR03 bits 4-0 (V2-REG-3; the
;             datasheet compares the two register values, so the test does too)
;   WARN 80   CR90 bit 7 = 1 (L1 fetch length on) and the 11-bit L1 value (CR90 bits 2-0, CR91) not
;             [(bytes of displayed pixels per line) / 8] - 1, from 4F01 XRes and BitsPerPixel; text
;             and planar modes are not judged (V2-REG-4)
; Report the CR86 and CR90 checks as warnings.

; The register rules regchk leaves out on this chip (registers of other chips), as one SKIP line.

rskips: cmp byte [chip],CHIP_NONE       ; no chip of the family: nothing is judged by chip anyway
        je .n
        cmp byte [chip],CHIP_T64VP
        jae .vp
        SKIPL C_S3,'VESA lines: rules of other chips','CR66 (V+ and later), CR83/CR86 (UV+), CR32/CR86/CR90 (V2)'
        ret
.vp:    cmp byte [chip],CHIP_T64VP
        jne .v2
        SKIPL C_S3,'VESA lines: rules of other chips','CR83/CR86 (Trio64UV+), CR32/CR86/CR90 (Trio64V2)'
        ret
.v2:    cmp byte [chip],CHIP_T64V2
        jne .uv
        SKIPL C_S3,'VESA lines: rules of other chips','CR83/CR86 (Trio64UV+ registers)'
        ret
.uv:    SKIPL C_S3,'VESA lines: rules of other chips','CR32/CR86/CR90 (Trio64V2 registers)'
.n:     ret

regchk: test byte [q_rs15],0x20          ; SR15 bit 5 left set (REG-1)
        jz .f1
        FAILB 0x1000
        mov ax,0x1502
        mov bl,[q_rs15]
        and bl,0x20
        mov bh,0
        call mm_add
.f1:    cmp byte [chip],CHIP_T64VP      ; Trio64V+ and later (chip IDs 3-5)
        jb .x
        mov al,[q_r66]                  ; CR66 bit 3 = 1 with bit 7 = 0 (REG-2)
        and al,0x88
        cmp al,0x08
        jne .f2
        FAILB 0x1000
        mov bl,al
        mov bh,0x88
        mov ax,0x6603
        call mm_add
.f2:    cmp byte [chip],CHIP_T64UVP
        jne .v2
        mov al,[q_r83]                  ; CR83 bits 1-0 = 11b (UV-REG-1)
        and al,3
        cmp al,3
        jne .u1
        FAILB 0x1000
        mov bl,al
        mov bh,0
        mov ax,0x8303
        call mm_add
.u1:    test byte [q_r85],0x08          ; DAC power saving on: the CR86 rule (UV-REG-2)
        jnz .x
        jmp .c86e
.v2:    cmp byte [chip],CHIP_T64V2
        jne .x
        test byte [q_r32],0x08
        jz .c86
        FAILB 0x1000
        mov ax,0x3203
        mov bl,[q_r32]
        and bl,0x08
        mov bh,0
        call mm_add
.c86:   test byte [q_r86],0x80
        jnz .c90
.c86e:  mov al,[q_r03]                  ; End Horizontal Blank, 7 bits
        and al,0x1F
        test byte [q_r05],0x80
        jz .e1
        or al,0x20
.e1:    test byte [q_r5d],0x08
        jz .e2
        or al,0x40
.e2:    mov bl,[q_r86]
        and bl,0x7F
        cmp bl,al
        jb .c90
        WARNB 0x80
        mov bh,al                       ; shown as expected: the End Horizontal Blank value
        mov ax,0x8603
        call mm_add
.c90:   cmp byte [chip],CHIP_T64V2      ; CR90/CR91 exist on the Trio64V2 only
        jne .x
        test byte [q_r90],0x80
        jz .x
        cmp byte [istext],1
        je .x
        cmp byte [mibuf+0x1B],3         ; planar
        je .x
        movzx eax,word [mibuf+0x12]     ; XRes * bytes per pixel / 8 - 1 (15 bpp counts 16)
        movzx edx,byte [mibuf+0x19]
        add edx,7
        and edx,0xF8
        imul eax,edx
        shr eax,6
        dec eax
        and eax,0x7FF
        movzx edx,byte [q_r90]
        and dl,7
        shl edx,8
        mov dl,[q_r91]
        cmp eax,edx
        je .x
        WARNB 0x80
        push ax
        mov bh,al
        mov bl,[q_r91]
        mov ax,0x9103
        call mm_add
        pop ax
        mov bh,ah
        mov bl,[q_r90]
        and bl,7
        mov ax,0x9003
        call mm_add
.x:     ret
cm_pl   db 0,0xFF
cm_8    db 0,1,0xFF
cm_15   db 3,0xFF
cm_16   db 5,0xFF
cm_24   db 13,7,0,0xFF

; CR31 / CR58 / CR59-5A against the datasheet rules for the mode in use

; Memory mapping rules: linear addressing (CR58 bit 4) needs enhanced mapping (CR31 bit 3); in a
; banked mode LA on is only allowed as a 64 KB linear window at A0000h (CR59/5A = 000Ah, the data
; book's 64 KB window size in CR58 bits 1-0) with CR31 bit 0; in an LFB mode the window is 2 MB or more and CR59/5A equals PhysBasePtr; plain banking
; above 64 KB needs CR31 bit 0. Fail bit 800; LFB offered on a planar mode is WARN 20.

mapchk: call rdall
        test byte [q_r58],0x10          ; linear addressing needs enhanced mapping first
        jz .a
        mov bl,[q_r31]
        test bl,8
        jnz .a
        cmp byte [mibuf+0x1B],3
        jne .f31
        WARNB 0x20                      ; BIOS offers LFB on a planar mode
        PS 'LFB on planar mode '
        jmp .a
.f31:   FAILB 0x800
        mov ax,0x3103
        mov bh,8
        call mm_add
.a:     test byte [q_r58],0x10
        jz .nola
        cmp byte [lfbmode],1
        je .lfb
        ; LA on in a banked mode: datasheet 64K window at A0000 with CR31 bit 0
        mov al,[q_r58]
        and al,3
        jnz .bb
        cmp word [q_r59],0x0A00           ; q_r59=00, q_r5a=0A
        jne .bb
        test byte [q_r31],1
        jnz .ok
.bb:    FAILB 0x800
        mov ax,0x5803
        mov bl,[q_r58]
        mov bh,0x10
        call mm_add
        ret
.lfb:   mov al,[q_r58]
        and al,3
        cmp al,2                        ; window >= 2 MB
        jb .lb
        movzx eax,byte [q_r59]
        shl eax,8
        mov al,[q_r5a]
        shl eax,16
        cmp eax,[mibuf+0x28]
        je .ok
.lb:    FAILB 0x800
        mov ax,0x5803
        mov bl,[q_r58]
        mov bh,0x12
        call mm_add
        ret
.nola:  cmp byte [lfbmode],1
        je .lb
        ; plain banking: more than 64K of window space needs CR31 bit 0
        movzx eax,word [mibuf+0x10]
        movzx edx,word [mibuf+0x14]
        imul eax,edx
        cmp eax,0x10000
        jbe .ok
        test byte [q_r31],1
        jnz .ok
        FAILB 0x800
.ok:    ret

rdall:  mov si,rdlist
.l:     lodsb
        cmp al,0xFF
        je .d
        mov ah,[si]
        inc si
        push ax
        call readreg
        pop bx
        mov di,[si]
        add si,2
        mov [di],al
        jmp .l
.d:     ret

rdlist: db 3,0x00
        dw q_r00
        db 3,0x01
        dw q_r01
        db 3,0x09
        dw q_r09
        db 3,0x13
        dw q_r13
        db 3,0x14
        dw q_r14
        db 3,0x17
        dw q_r17
        db 3,0x31
        dw q_r31
        db 3,0x34
        dw q_r34
        db 3,0x3B
        dw q_r3b
        db 3,0x42
        dw q_r42
        db 3,0x43
        dw q_r43
        db 3,0x50
        dw q_r50
        db 3,0x51
        dw q_r51
        db 3,0x58
        dw q_r58
        db 3,0x59
        dw q_r59
        db 3,0x5A
        dw q_r5a
        db 3,0x5D
        dw q_r5d
        db 3,0x67
        dw q_r67
        db 3,0x03
        dw q_r03
        db 3,0x05
        dw q_r05
        db 3,0x32
        dw q_r32
        db 3,0x66
        dw q_r66
        db 3,0x83
        dw q_r83
        db 3,0x85
        dw q_r85
        db 3,0x86
        dw q_r86
        db 3,0x90
        dw q_r90
        db 3,0x91
        dw q_r91
        db 2,0x12
        dw q_rs12
        db 2,0x13
        dw q_rs13
        db 2,0x15
        dw q_rs15
        db 2,0x18
        dw q_rs18
        db 0xFF

; Refresh predicted from the registers: clock (25.175 / 28.322 MHz or the DCLK PLL), SR01 dot clock
; divide and 8/9 dots, SR15 bit 4, horizontal and vertical totals incl. the S3 overflow bits, and the
; clocks per pixel of the colour mode (CR67, SR0B).

predict:                                ; -> AX = Hz*10 (0 = unknown), [csel], [dclk]
        mov ax,0x0000
        call readreg
        shr al,2
        and al,3
        mov [csel],al
        mov eax,25175
        cmp byte [csel],0
        je .c
        mov eax,28322
        cmp byte [csel],1
        je .c
        cmp byte [csel],3
        je .pll
        xor ax,ax
        ret
.pll:   RS 0x12
        mov [q_rs12],al
        mov bl,al
        RS 0x13
        mov ah,al
        mov al,bl
        call pllcalc
        mov eax,[fout]
.c:     mov [dclk],eax
        mov [tmpd],eax
        RS 1
        mov [tmpb],al
        test al,8
        jz .c1
        shr dword [tmpd],1
.c1:    cmp byte [csel],3
        jne .c2
        RS 0x15
        test al,0x10
        jz .c2
        shr dword [tmpd],1
.c2:    RC 0
        movzx ecx,al
        RC 0x5D
        test al,1
        jz .c3
        add ecx,256
.c3:    add ecx,5
        mov ebx,9
        test byte [tmpb],1
        jz .c4
        mov ebx,8
.c4:    imul ecx,ebx
        mov [tmpd2],ecx
        RC 6
        movzx ecx,al
        RC 7
        test al,1
        jz .v1
        add ecx,0x100
.v1:    test al,0x20
        jz .v2
        add ecx,0x200
.v2:    RC 0x5E
        test al,1
        jz .v3
        add ecx,0x400
.v3:    add ecx,2
        imul ecx,[tmpd2]
        mov eax,[tmpd]
        mov ebx,10000
        mul ebx
        div ecx
        cmp byte [csel],3
        jne .r
        push ax
        RC 0x67
        shr al,4
        mov bl,al
        RS 0x0B
        mov bh,al
        pop ax
        cmp bl,1
        je .x2
        cmp bl,3
        je .x2
        cmp bl,5
        je .x2
        or bl,bl
        jnz .r
        and bh,0xF0
        cmp bh,0x70
        jne .r
        shr ax,1
        ret
.x2:    shl ax,1
.r:     ret

; DCLK VCO at every refresh rate (the mode tests check it at the default rates only). For every mode
; of 4F00h (text too) and every rate its 4F14h BH=02h list gives: the rate set with 4F14h BH=00h, the
; mode with 4F02h, then SR12/SR13 read back. Fail bits:
;   1 VCO outside the datasheet range [vcodsmin]-[vcomax] (135-270 MHz, 135-340 MHz on the Trio64V2;
;     PLL-1, V2-PLL-1), 2 the refresh registers CR41, CR52, CR6B not as before afterwards (they are
;     written back directly), 4 PLL code outside the datasheet: N = 0 or M = 0 (PLL-2), or on the
;     Trio64V2 a reserved R code in SR12 bits 7-5 (only 100b of the codes with bit 7 set is defined,
;     V2-PLL-3)
; warn bits: 8 VCO inside the datasheet range but below [vcomin] ([vcomin] = [vcodsmin] = 135 MHz on
;   every chip, so never; the books word the range as 'should', PLL-1/V2-PLL-2)
; The first bad or warned rates are listed as mode@Hz.
;   INFO when the BIOS has no 4F14h (BL=00h returns AL other than 4Fh)
; The monitor sees every rate of every mode (up to 85 Hz at 1280x1024); an LCD may show out of range.

tvco:   TB C_S3,'DCLK VCO at every refresh rate'
        call tdots
        mov ax,0x4F14                   ; the rates come from 4F14h BH=2: INFO without 4F14h (the
        xor bx,bx                       ; default rates are checked with every VESA mode)
        int 0x10
        cmp al,0x4F
        je .go
        PS 'no 4F14 rate list'
        mov byte [infoflag],1
        jmp tend
.go:
        call unlock
        RC 0x41
        mov [r41],al
        RC 0x52
        mov [r52],al
        RC 0x6B
        mov [r6b],al
        mov di,palbuf2
        mov dword [di],'VBE2'
        mov ax,0x4F00
        int 0x10
        push ds                         ; the mode list to dsl
        lds si,[palbuf2+0x0E]
        push cs
        pop es
        mov di,dsl
        mov cx,120
.ml:    lodsw
        stosw
        cmp ax,0xFFFF
        je .mle
        loop .ml
        mov word [es:di],0xFFFF
.mle:   pop ds
        mov word [vi],0                 ; rates checked
        mov byte [tmpb],0               ; bad ones listed
        mov si,dsl
.m:     lodsw
        cmp ax,0xFFFF
        je .done
        mov [vm],ax
        push si
        mov cx,ax
        mov ax,0x4F01
        mov di,mibuf
        int 0x10
        cmp ax,0x004F
        jne .mn
        test byte [mibuf],0x01          ; supported (graphics and the 132-column text modes)
        jz .mn
        xor dx,dx
.r:     push dx
        mov ax,0x4F14                   ; BH=2: rate DX of the mode
        mov bx,0x0201
        mov cx,[vm]
        int 0x10
        mov [tmpw],di
        mov [tmpw2],dx
        pop dx
        cmp ax,0x004F
        jne .mn
        mov ax,0x4F14                   ; set it
        mov bx,0x0001
        mov cx,[vm]
        mov di,[tmpw]
        int 0x10
        mov ax,0x4F02
        mov bx,[vm]
        int 0x10
        cmp ax,0x004F
        jne .rn
        inc word [vi]
        mov dx,0x3CC
        in al,dx
        and al,0x0C
        cmp al,0x0C                     ; DCLK from the PLL (clock select 3)
        jne .rn
        mov al,0x12
        call rdsrx
        push ax
        mov al,0x13
        call rdsrx
        pop bx
        mov al,bh                       ; AL = SR12 (N, R), AH = SR13 (M)
        test al,0x1F                    ; N = 0 or M = 0 (PLL-2)
        jz .pc
        test ah,0x7F
        jz .pc
        call rcheck                     ; reserved R code (V2-PLL-3)
        jnc .r0
.pc:    FAILB 4
        jmp .lst
.r0:    call pllcalc
        mov eax,[vco]
        cmp eax,[vcodsmin]              ; outside the datasheet range: FAIL
        jb .bad
        cmp eax,[vcomax]
        ja .bad
        cmp eax,[vcomin]                ; inside it, below [vcomin]: WARN (never with 135 MHz)
        jae .rn
        WARNB 8
        jmp .lst
.bad:   FAILB 1
.lst:   cmp byte [tmpb],6
        jae .rn
        inc byte [tmpb]
        PS ' '
        mov ax,[vm]
        call phex4
        mov al,'@'
        call putc
        movzx eax,word [tmpw]
        call pdec
.rn:    mov dx,[tmpw2]
        or dx,dx
        jnz .r
.mn:    pop si
        jmp .m
.done:  call unlock                     ; the refresh registers back as found
        mov dx,0x3D4
        mov al,0x41
        mov ah,[r41]
        out dx,ax
        mov al,0x52
        mov ah,[r52]
        out dx,ax
        mov al,0x6B
        mov ah,[r6b]
        out dx,ax
        RC 0x41
        cmp al,[r41]
        jne .rf
        RC 0x52
        cmp al,[r52]
        jne .rf
        RC 0x6B
        cmp al,[r6b]
        je .re
.rf:    FAILB 2
.re:    mov ax,3
        int 0x10
        PS ' '
        movzx eax,word [vi]
        call pdec
        PS ' rates'
        call tend
        ret

; S3 OEM functions AX=4F14h (no S3 document at hand: each result is checked against an independent
; source, the PCI configuration, 4F00h, 4F01h and the refresh measured from the retrace).
;   INFO when BL=00h returns AL other than 4Fh (the BIOS has no 4F14h)
;   1 BL=00h query: AX=004Fh, DI = the PCI device ID, SI = video memory in 64 KB units as 4F00h says
;   2 BL=02h BH=02h mode list (DX = index, returns CX = mode, DX = next index, 0 after the last): the
;     modes of the 4F00h list that 4F01h marks as supported, in its order
;   4 BL=02h BH=03h for each of them: EDI = XRes << 16 | YRes and SI bits 7-0 = bits per pixel, as
;     4F01h (graphics modes)
;   8 BL=01h refresh for 101h, 103h, 105h, 107h (those 4F01h marks as supported: not 107h with 1 MB):
;     every rate of the BH=02h list (DX index, DI Hz) is accepted by BH=00h (CX mode, DI Hz) and read
;     back by BH=01h
;  10 the mode set after BH=00h runs at that rate: measured within 1.5 Hz (interlaced rates below
;     50 Hz: twice the rate, the field rate)
;  20 the rates read at the start written back: CR41, CR52 and CR6B as before the test
; The monitor sees every rate of these modes (up to 85 Hz, 1280x1024 at 43 Hz interlaced); an LCD may
; show out of range for a moment.

t4f14:  TB C_S3,'4F14 S3 OEM functions'
        call tdots
        mov ax,0x4F14
        xor bx,bx
        int 0x10
        cmp al,0x4F                     ; an extension: a BIOS without it (the Trio64V+ BIOS 1.03)
        je .q0                          ; is INFO
        PS 'not offered'
        mov byte [infoflag],1
        jmp tend
.q0:    cmp ax,0x004F
        jne .q1
        mov [tmpw],di
        mov [tmpw2],si
        push di
        mov ax,0xB102                   ; PCI BIOS: find 5333:DI, the device ID 4F14h reports
        mov cx,[tmpw]
        mov dx,0x5333
        xor si,si
        int 0x1A
        pop di
        jc .q1
        or ah,ah
        jnz .q1
        mov di,palbuf2                  ; 4F00h: memory and mode list
        mov dword [di],'VBE2'
        mov ax,0x4F00
        int 0x10
        mov ax,[palbuf2+0x12]
        cmp ax,[tmpw2]
        je .q2
.q1:    FAILB 1
.q2:    push ds                         ; copy the 4F00h mode list to dsl (up to 120 modes)
        lds si,[palbuf2+0x0E]
        push cs
        pop es
        mov di,dsl
        mov cx,120
.ml:    lodsw
        stosw
        cmp ax,0xFFFF
        je .mle
        loop .ml
        mov word [es:di],0xFFFF
.mle:   pop ds
        mov si,dsl                      ; BH=2 enumerates the same list, BH=3 matches 4F01h
        xor dx,dx
.en:    call oemskip                    ; SI past the modes 4F01h marks as not supported
        push si
        push dx
        mov ax,0x4F14
        mov bx,0x0202
        int 0x10
        pop bx                          ; BX = index asked
        pop si
        cmp ax,0x004F
        jne .enf
        cmp cx,[si]
        jne .enf
        add si,2
        push dx
        push si
        call oemres
        pop si
        pop dx
        jz .enn
        or word [fails],4
.enn:   or dx,dx
        jnz .en
        call oemskip
        cmp word [si],0xFFFF            ; the list ended where 4F00h's does
        je .rf
.enf:   FAILB 2
.rf:    call unlock                     ; refresh control
        RC 0x41
        mov [r41],al
        RC 0x52
        mov [r52],al
        RC 0x6B
        mov [r6b],al
        mov si,oemmodes
.rm:    lodsw
        or ax,ax
        jz .rr
        mov [vm],ax
        push si
        mov cx,ax                       ; a mode 4F01h marks as not supported (1 MB: 107h) is skipped:
        mov di,mibuf                    ; the BIOS refuses its rates, rightly
        mov ax,0x4F01
        int 0x10
        pop si
        test byte [mibuf],1
        jz .rm
        push si
        mov ax,0x4F14                   ; the rate in use, for the end
        mov bx,0x0101
        mov cx,[vm]
        int 0x10
        pop si
        mov [si-2+oemorig-oemmodes],di
        push si
        xor dx,dx
.rl:    push dx
        mov ax,0x4F14                   ; BH=2: rate DX
        mov bx,0x0201
        mov cx,[vm]
        int 0x10
        mov [tmpw],di                   ; Hz
        mov [tmpw2],dx                  ; next index
        pop dx
        cmp ax,0x004F
        jne .rf8
        mov ax,0x4F14                   ; BH=0: set it
        xor bh,bh
        mov bl,1
        mov cx,[vm]
        mov di,[tmpw]
        int 0x10
        cmp ax,0x004F
        jne .rf8
        mov ax,0x4F14                   ; BH=1: read it back
        mov bx,0x0101
        mov cx,[vm]
        int 0x10
        cmp di,[tmpw]
        jne .rf8
        mov ax,0x4F02
        mov bx,[vm]
        int 0x10
        call measure                    ; AX = Hz x 10
        mov bx,[tmpw]
        cmp bx,50
        jae .r1
        shl bx,1                        ; interlaced: field rate
.r1:    imul bx,bx,10
        sub ax,bx
        jns .r2
        neg ax
.r2:    cmp ax,15
        jbe .rn
        or word [fails],0x10
        PS ' '
        mov ax,[vm]
        call phex4
        mov al,'@'
        call putc
        movzx eax,word [tmpw]
        call pdec
        jmp .rn
.rf8:   or word [fails],8
.rn:    mov dx,[tmpw2]
        or dx,dx
        jnz .rl
        pop si
        jmp .rm
.rr:    mov si,oemmodes                 ; the rates of the start back
.rb:    lodsw
        or ax,ax
        jz .rc
        mov cx,ax
        mov di,[si-2+oemorig-oemmodes]
        push si
        mov ax,0x4F14
        mov bx,0x0001
        int 0x10
        pop si
        jmp .rb
.rc:    call unlock
        RC 0x41
        cmp al,[r41]
        jne .rf20
        RC 0x52
        cmp al,[r52]
        jne .rf20
        RC 0x6B
        cmp al,[r6b]
        je .re
.rf20:  FAILB 0x20
.re:    mov ax,3
        int 0x10
        call tend
        ret

; SI in dsl: skip the modes whose 4F01h ModeAttributes bit 0 is clear (not supported with this
; memory or monitor); keeps DX

oemskip:
        push dx
.l:     mov cx,[si]
        cmp cx,0xFFFF
        je .r
        mov di,mibuf
        mov ax,0x4F01
        int 0x10
        test byte [mibuf],1
        jnz .r
        add si,2
        jmp .l
.r:     pop dx
        ret

; CX = mode: 4F14h BL=02h BH=03h against 4F01h; ZF=1 when equal (or a text mode, not compared)

oemres: push cx
        mov di,mibuf
        mov ax,0x4F01
        int 0x10
        pop cx
        test byte [mibuf],0x10          ; text mode: XRes/YRes in characters, not compared
        jz .t
        mov ax,0x4F14
        mov bx,0x0302
        int 0x10
        cmp ax,0x004F
        jne .x
        mov eax,edi
        shr eax,16
        cmp ax,[mibuf+0x12]             ; XRes
        jne .x
        cmp di,[mibuf+0x14]             ; YRes
        jne .x
        mov ax,si
        cmp al,[mibuf+0x19]             ; BitsPerPixel
        ret
.t:     xor ax,ax
.x:     ret

oemmodes dw 0x101, 0x103, 0x105, 0x107, 0
oemorig  dw 0, 0, 0, 0
r41     db 0
r52     db 0
r6b     db 0
dsl     times 122 dw 0

; Sequencer register AL -> AH with SR08 = 06h (unlocks SR09-SR18), SR08 and the index put back

rdsrx:  push dx
        push bx
        mov bl,al
        mov dx,0x3C4
        in al,dx
        push ax
        mov al,0x08
        out dx,al
        inc dx
        in al,dx
        mov bh,al                       ; SR08 as found
        mov al,0x06
        out dx,al
        dec dx
        mov al,bl
        out dx,al
        inc dx
        in al,dx
        mov bl,al
        dec dx
        mov al,0x08
        mov ah,bh
        out dx,ax
        pop ax
        out dx,al
        mov ah,bl
        pop bx
        pop dx
        ret

pitchreg:                               ; from rdall values -> AX bytes per line
        movzx ax,byte [q_r13]
        mov bl,[q_r51]
        shr bl,4
        and bl,3
        jz .1
        mov ah,bl
        jmp .2
.1:     test byte [q_r43],4
        jz .2
        mov ah,1
.2:     mov cx,8
        test byte [q_r31],8
        jnz .3
        mov cx,4
.3:     mul cx
        ret

; All VRAM through the banks with two patterns (address XOR 5AA5C33Ch, then inverted), written fully
; before reading: catches MCLK too fast for the RAM and bank aliasing. Fail bit 1, the error count and
; the first bad address are printed. Expect 0 errors at the MCLK POST set (within the datasheet range
; for the memory type). /V: the first 16 mismatches (D:MEM) and per pattern a D:VRS summary (vrsum),
; which shows a bad data line as one bit in one byte lane.

vram_test:
        cmp word [banks],0              ; no VESA BIOS (4F00): no banked window to walk
        jne .go
        SKIPL C_S3,'VRAM all banks, 2 patterns (MCLK)','no VESA BIOS (4F00)'
        ret
.go:    mov bx,0x101
        call setm
        cmp ax,0x004F
        je .set
        SKIPL C_S3,'VRAM all banks, 2 patterns (MCLK)','4F02 101h failed'
        ret
.set:   TB C_S3,'VRAM all banks, 2 patterns (MCLK)'
        call tdots
        mov dword [vrerr],0
        mov dword [vpat],0
        call vrclr
.pat:   xor si,si                       ; write
.wb:    call setbank
        push es
        mov ax,0xA000
        mov es,ax
        xor di,di
        movzx ebx,si
        shl ebx,16
.w:     mov eax,ebx
        or ax,di
        xor eax,0x5AA5C33C
        xor eax,[vpat]
        mov [es:di],eax
        add di,4
        jnz .w
        pop es
        inc si
        cmp si,[banks]
        jb .wb
        xor si,si                       ; verify
.rb:    call setbank
        push es
        mov ax,0xA000
        mov es,ax
        xor di,di
        movzx ebx,si
        shl ebx,16
.r:     mov eax,ebx
        or ax,di
        xor eax,0x5AA5C33C
        xor eax,[vpat]
        cmp [es:di],eax
        je .n
        cmp dword [vrerr],16            ; /V: the first 16 mismatches
        jae .v1
        pushad
        mov ebx,eax
        mov ecx,[es:di]
        movzx eax,si
        shl eax,16
        mov ax,di
        call vmem
        popad
.v1:    pushad                          ; the wrong bits by dword and byte lane (vrsum)
        mov ecx,[es:di]
        xor ecx,eax
        mov bx,di
        and bx,4                        ; address bit 2: the lower or upper dword
        or [vrx+bx],ecx
        shl bx,2                        ; lane counters 0-3 or 4-7
        mov dx,4
.lc:    test cl,cl
        jz .ln
        inc dword [vrl+bx]
.ln:    add bx,4
        shr ecx,8
        dec dx
        jnz .lc
        popad
        cmp dword [vrerr],0
        jne .n2
        mov ecx,ebx
        or cx,di
        mov [vfirst],ecx
.n2:    inc dword [vrerr]
.n:     add di,4
        jnz .r
        pop es
        inc si
        cmp si,[banks]
        jb .rb
        call vrsum
        cmp dword [vpat],0
        jne .done
        mov dword [vpat],0xFFFFFFFF
        jmp .pat
.done:  movzx eax,word [banks]
        shl eax,6
        call pdec
        PS 'KB '
        cmp dword [vrerr],0
        je .ok
        FAILB 1
        mov eax,[vrerr]
        call pdec
        PS ' errors, first at '
        mov eax,[vfirst]
        shr eax,16
        call phex4
        mov eax,[vfirst]
        call phex4
.ok:    call tend
        ret

; /V: D:VRS, the VRAM test's summary of one pattern: its errors, the OR of the wrong bits of the
; upper:lower dword (address bit 2) and the errors per byte lane (address mod 8, decimal). Then the
; sums start again for the next pattern (vrclr).

vrsum:  pushad
        VS 'D:VRS pat='
        mov eax,[vpat]
        call vhex8
        VS ' err='
        mov eax,[vrerr]
        sub eax,[vre0]
        call vdec
        VS ' or='
        mov eax,[vrx+4]
        call vhex8
        VS ':'
        mov eax,[vrx]
        call vhex8
        VS ' lanes='
        xor si,si
.l:     or si,si
        jz .c
        call vsp
.c:     mov eax,[vrl+si]
        call vdec
        add si,4
        cmp si,32
        jb .l
        call vnl
        popad
vrclr:  push eax                        ; the sums to 0, the next pattern's errors start at [vrerr]
        push di
        push cx
        push es
        push ds
        pop es
        mov eax,[vrerr]
        mov [vre0],eax
        xor eax,eax
        mov di,vrx
        mov cx,2+8
        rep stosd
        pop es
        pop cx
        pop di
        pop eax
        ret

%include "toolbox.inc"

%include "vdebug.inc"
%include "chip.inc"
%include "streams.inc"
%include "vtshared.inc"
%include "vgaref.inc"

; ---- data ----
s_chip  db 'S3   Chip ID CR2D 2E 2F 30, PCI rev ...... $'
s_pci   db ', PCI $'
s_rev   db ' rev $'
s_na    db 'n/a$'
s_mclk  db 'S3   MCLK SR10 SR11 kHz/chip max ......... $'
s_khz   db ' kHz$'
s_mbrd  db ' board max 70000$'
s_edo   db 'S3   CR36 memory type (strapping) ........ $'
memnames dw s_m00,s_m01,s_m10,s_m11      ; CR36 bits 3-2: Trio64V+ and Trio64V2 (01b SGRAM on the V2/GX)
memn64  dw s_mrs,s_mrs,s_medo,s_m11      ; Trio32/Trio64
s_m00   db '1-cycle EDO$'
s_m01   db 'SGRAM$'
s_m10   db '2-cycle EDO$'
s_m11   db 'fast page$'
s_medo  db 'EDO$'
s_mrs   db 'reserved$'
s_pl6a  db 'S3   Planar scroll S3 6Ah AH=06h/07h .... $'
s_tinfo db '  INFO',13,10,'$'
s_efcol db 'S3   Engine fill: column, 4 KB apart ..... $'
s_efrow db 'S3   Engine fill: row, 128 KB in one ..... $'

s_badarg db 'S3TESTS ',VERSION,': bad argument. S3TESTS /H for help.',13,10,'$'
s_start db 'S3TESTS ',VERSION,': the test takes about 1 minute. The screen will change modes',13,10
        db 'constantly. Wait for the DOS prompt to come back.',13,10
        db 'Monitor: line frequencies up to 91 kHz (1280x1024 at 85 Hz in the 4F14 refresh test)',13,10
        db 'and 75 kHz (1600x1200 at 60 Hz). An LCD shows out of range and takes no harm; an old',13,10
        db 'fixed-frequency or low-end CRT can be damaged by a line frequency above its range:',13,10
        db 'do not use one.',13,10
        db 'Press any key to continue, Esc to cancel.',13,10
s_start_len equ $-s_start
s_help  db 'S3TESTS ',VERSION,' - S3 Trio64-family video BIOS tests against the chip data books',13,10
        db '  S3TESTS [/Q] [/V] [/S] [/G tag[,tag...]] [/O reg] > S3TESTS.LOG',13,10
        db '  /Q                  skip the 2 MB VRAM test',13,10
        db '  /S                  silent: no start notice and monitor warning, no key press',13,10
        db '  /V                  debug log in S3TESTS.DBG (BIOS calls, registers, timing)',13,10
        db '  /G tag[,tag...]     run only these test groups (default all): post core vgamodes',13,10
        db '                      vesamodes vesafn bench pass2 764 765',13,10
        db '  /O CR31+04          after every VESA and S3 mode set: SRxx, CRxx, GRxx or ARxx,',13,10
        db '                      =value writes it, +bits sets them, -bits clears them (hex;',13,10
        db '                      AR only =); up to 8, repeat /O. A bench switch, not a test.',13,10
        db '  /H, /?              this help',13,10
        db 'About 1 minute; a key starts it, Esc cancels. Exit code 0 = no FAIL, 1 = a FAIL,',13,10
        db '2 = a resident program hooks INT 10h (no test run).',13,10
        db 'The chip-free VGA and VESA checks are in VALIDATE.',13,10
        db 'Monitor: line frequencies up to 91 kHz (1280x1024 at 85 Hz in the 4F14 refresh test)',13,10
        db 'and 75 kHz (1600x1200 at 60 Hz). An LCD shows out of range and takes no harm; an old',13,10
        db 'fixed-frequency or low-end CRT can be damaged by a line frequency above its range:',13,10
        db 'do not use one.',13,10,'$'

; the S3 registers shown in the initial state line
showlist: db 2,0x10, 2,0x11, 2,0x12, 2,0x13, 2,0x15, 2,0x18, 2,0x1A
        db 3,0x31, 3,0x36, 3,0x3A, 3,0x42, 3,0x50, 3,0x51, 3,0x58, 3,0x59, 3,0x5A
        db 3,0x5D, 3,0x5E, 3,0x67, 3,0x69, 3,0x6A, 3,0x6D, 3,0x90, 3,0x91
        dw 0xFFFF
; the S3 registers compared between the start and the end (mode 03 both times; VALIDATE compares the
; standard ones). SR12/SR13 (DCLK PLL) are left out: mode 03 uses clock select 1 (28 MHz), so they
; only hold whatever the last VESA mode set
s3state: db 2,0x0A, 2,0x0B, 2,0x0D, 2,0x10, 2,0x11, 2,0x15, 2,0x18, 2,0x1A
        db 3,0x31, 3,0x32, 3,0x33, 3,0x35, 3,0x3A, 3,0x3C, 3,0x40, 3,0x42
        db 3,0x43, 3,0x50, 3,0x51, 3,0x53, 3,0x54, 3,0x58, 3,0x59, 3,0x5A, 3,0x5D
        db 3,0x5E, 3,0x60, 3,0x65, 3,0x66, 3,0x67, 3,0x69, 3,0x6A, 3,0x6B, 3,0x6C
        db 3,0x90
S3STATEN equ ($-s3state)/2

; S3 extensions that must be off in standard VGA modes: type,idx,mask,expected
vgaext: db 0,0,0x08,0x00                ; clock select 0/1 (25/28 MHz)
        db 3,0x31,0x08,0x00             ; enhanced mapping off
        db 3,0x58,0x10,0x00             ; linear addressing off
        db 3,0x67,0xFC,0x00             ; colour mode 0, streams off
        db 3,0x51,0x3F,0x00             ; extended start/pitch bits
        db 3,0x43,0x04,0x00
        db 3,0x5D,0xFF,0x00             ; horizontal overflow
        db 3,0x5E,0x57,0x00             ; vertical overflow
        db 3,0x69,0x0F,0x00             ; display start bits 19-16
        db 2,0x15,0x10,0x00             ; DCLK/2 off
        db 2,0x18,0x80,0x00             ; clock doubling off
        db 0xFF

; registers compared between AH=00 and 4F02 sets (svga_one): the standard ones and the S3 ones
extlist: db 0,0, 2,1, 2,2, 2,3, 2,4
%assign i 0
%rep 25
        db 3,i
%assign i i+1
%endrep
s3ext:  db 3,0x31, 3,0x3A, 3,0x3B, 3,0x3C, 3,0x42, 3,0x43, 3,0x50, 3,0x51
        db 3,0x54, 3,0x5D, 3,0x5E, 3,0x60, 3,0x67, 3,0x69, 3,0x90, 3,0x91
        db 2,0x12, 2,0x13, 2,0x15, 2,0x18
S3EXTN  equ ($-s3ext)/2                 ; the S3 part: the 4F04 round trip
        db 5,5, 5,6, 4,0x10
EXTN    equ ($-extlist)/2

align 4
wrapi   db 0                            ; the 4F07 wrap offset under test
align 4
wrapofs times 3 dd 0                    ; the 4F07 wrap start offsets
wrapcur dd 0                            ; the start under test
macode  dw 0                            ; memabove: CR36 bits 7-5 code (low), last page (high)
ma36    db 0                            ; memabove: CR36, CR31, CR6A, SRA as found
ma31    db 0
ma6a    db 0
masra   db 0
maok    db 0                            ; memabove: 1 = the larger size holds
ppbanks dw 0                            ; the planar bank count (window pages per plane)
ppmask  db 0                            ; the CR6A bank field mask (5 bits up to 2 MB, 6 with 4 MB)
ppcr    dd 0                            ; planar pages: banks with CR6A not bank*4
novesa  db 0                            ; 1: setup's 4F00 failed, no VESA BIOS
olock   db 0,0,0                        ; SR08, CR38, CR39 at start (save_locks)
mi      dw 0
im      db 0
imgot   db 0                            ; svga_one: the number AH=0Fh returned
imwarn  db 0                            ; svga_one: a fault is a WARN (49h, 4Bh)
s3n     dw 0                            ; s3m7_one: the S3 VBE number (0201h, 0203h)
s3cur   dw 0                            ; s3m7_one: 4F03h before the refused number
tmpb    db 0
tmpw    dw 0
tmpw2   dw 0
tmpw3   dw 0
dacbh   db 0,5,7,0,0,0                  ; s3_vesa_func: BH asked, then BH answered (0FFh refused)
istext  db 0
lfbav   db 0
lfbmode db 0
cmode   db 0
csel    db 0
pn      db 0
pm      db 0
prr     db 0
tmin    dd 0
mvco    dd 0                    ; MCLK PLL VCO, MCLK and its data book limit at POST (kHz)
mkhz    dd 0
mlim    dd 0
mbrd    db 0                    ; 1: the POST MCLK is above [mlim] inside a board policy (mclkbrd)
base    db 0                    ; CR59 at POST: the real LFB base (bits 31-24)
efmk    dd 0                    ; t_efill: the MCLK (kHz)
efel    dd 0                    ; PIT counts of the run so far
efcnt   dd 0,0,0,0,0,0          ; PIT counts of the 3 column and 3 row runs
eflast  dw 0                    ; the last PIT count read
efok    db 0                    ; 1: every run finished
efcr31  db 0                    ; CR31, CR40, CR50, SR01 as found
efcr40  db 0
efcr50  db 0
efsr01  db 0
align 4
tmpd    dd 0
tmpd2   dd 0
fi      dw 0                            ; fifo_modes: the index in mlist
fskip   dw 0                            ; the planar and text modes it leaves out (a count)
fifo5   db 0                            ; 1: the Trio64V+ rules (group 765)
spmode  dw 0                            ; s3_streams: the mode set of the line
spi     dw 0                            ; s3_streams: the index in spmodes
spn     dw 0                            ; sp_one: the registers that changed
spfirst db 0                            ; sp_one: the first one but MM81EC (its offset in mmsbuf), FFh none
spur    dw 0                            ; sp_undef: the mode lines' reads
spuc    dw 0                            ; sp_undef: those with a field without a power-on value changed
spumode dw 0                            ; sp_undef: the mode set before the first such change
spuchg  db 0                            ; spund: this read counted in spuc
spufirst db 0                           ; spund: the register of the first (offset in mmsbuf), FFh none
align 4
spuact  dd 0                            ; spund: its value and the first read's, in the fields
spuref  dd 0                            ; without a power-on value
spref   times 32 dd 0                   ; s3_streams: the first read
fcr54   db 0
fcr54w  db 0                            ; fifo_res: CR54 read after writing bits 2-0 0
fresc   db 0                            ; fifo_one: the chip shows CR54 bits 2-0 (fifo_res)
fcr60   db 0
fmclk   dd 0                            ; kHz
frate   dd 0                            ; kB/s the mode reads
ffifo   dd 0                            ; FIFO bytes
fb      dd 0                            ; the MCLKs the FIFO lasts
fbound  dd 0
fm      dd 0
li_x    dw 0
li_h    dw 0
li_v    dw 0
li_5d   db 0
hp_ht   dw 0                            ; hpdmt: HT, active, blank and sync start (character clocks)
hp_ha   dw 0
hp_hbs  dw 0
hp_hss  dw 0
hp_ppc  dw 0                            ; pixels a character clock
hp_hs   db 0                            ; sync and blank width
hp_hb   db 0
hp_es   db 0                            ; expected sync (0 = not judged)
hp_eb   db 0                            ; expected blank (0 = not judged, FEh = to end at HT - 2 to HT)
hp_dmt  db 0                            ; dmttab index, FFh none
vco     dd 0
fout    dd 0
dclk    dd 0
winfn   dd 0
vrerr    dd 0
vfirst  dd 0
vpat    dd 0
vre0    dd 0                            ; /V: [vrerr] at the start of this pattern
vrx     dd 0,0                          ; /V: OR of the wrong bits, lower and upper dword
vrl     times 8 dd 0                    ; /V: errors per byte lane (address mod 8)
subrom    dd 0
subcr     dd 0
subpci    dd 0
q_r00     db 0
q_r01     db 0
q_r09     db 0
q_r13     db 0
q_r14     db 0
q_r17     db 0
q_r31     db 0
q_r34     db 0
q_r3b     db 0
q_r42     db 0
q_r43     db 0
q_r50     db 0
q_r51     db 0
q_r58     db 0
q_r59     db 0
q_r5a     db 0
q_r5d     db 0
q_r67     db 0
q_r03     db 0
q_r05     db 0
q_r32     db 0
q_r86     db 0
q_r90     db 0
q_r91     db 0
q_rs12    db 0
q_rs13    db 0
q_r66     db 0
q_r83     db 0
q_r85     db 0
pk24      db 0
q_rs15    db 0
q_rs18    db 0
align 4
snapA   times 128 db 0
basesnap times 128 db 0
snapB   times 128 db 0
mibref  times 256 db 0                  ; s3m7_one: the 4F01h block of the VESA mode
palbuf2 times 1024 db 0
crsnap  times 2*STDCRN db 0               ; vbestd: stdcr before, then after
vbeinfo times 768 db 0
mlist   times 256 db 0
s_vname db 'S3TESTS.DBG',0
ovcnt   db 0                            ; /O: the number of overrides
ovhooked db 0                           ; /O: ovi10 is on INT 10h
ovdepth db 0                            ; /O: mode sets under way in ovi10 (only the outermost applies)
ovtab   times 8*4 db 0                  ; /O: kind letter, index, '=' '+' or '-', value
ov_crt  dw 0                            ; ovapply: the CRTC index port, 3D4h or 3B4h
ov_cri  db 0                            ; ovapply: the indexes and locks as found
ov_sri  db 0
ov_gri  db 0
ov_sr08 db 0
ov_cr38 db 0
ov_cr39 db 0
align 4
ovold10 dd 0                            ; /O: the INT 10h vector ovhook found

obuf:   ; the output buffer: last, so it can grow to the top of the segment
