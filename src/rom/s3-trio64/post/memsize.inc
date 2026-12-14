; s3-trio64/post/memsize.inc - the POST step that powers up the DRAM and finds how much memory the card
; has (POST-41, POST-14 to POST-17; T32/64 section 7). The order of all the steps is in
; s3-trio64/post/chip.inc.
; Layer: S3 Trio64 family
;
; For a reader new to the chip: T32/64 7.1 and table 7-1 (the memory configurations and the bus
; width by size), CR36 (the size code and the strapped memory type), SRA bit 6 (pin 50).
;
; Routines: mem_size, dram_init, mem_try.

; ---------------------------------------------------------------------------
; mem_size: the DRAM power-up and the memory size (POST-41, POST-14 to POST-17; T32/64 section 7).
;
; Power-up: the DRAM data sheets ask for a pause after power-on, then eight initialisation cycles
; before the memory is relied on (POST-41; primary extracts dram-power-up-initialization.md and
; v53c16256h-power-up-and-refresh.md). The pause, at least 2 ms, is chip_post's
; (s3-trio64/post/chip.inc), before the first access to the chip. The eight cycles are dram_init's:
; CAS-before-RAS refresh cycles, the kind every fitted sheet accepts (POST-41's qualifying
; sequence, decision A-1; issue #388).

; Size: 4 MB is tried, then 2 MB, then 1 MB (mem_try; POST-15). If none holds, the 1 MB code
; stays (decision A-5b), and the ROM stays installed with no report of its own, also when less
; than 1 MB holds (POST-62, decision A-5c). On a Trio64 4 MB is fast page memory only
; (T64-MEM-3): with EDO (CR36 bit 2 = 0) the 86c764.vbi image does not try it. A Trio64V+ takes 4 MB of EDO memory as well
; (POST-48, VP-MEM-4), so the 86c765.vbi image (HAS_4MB_EDO) tries 4 MB with either type and does
; not read CR36 for it. For it pin 50 must be RAS1, the upper 2 MB, so SRA bit
; 6 = 1 while it is tried, and 0 again if it does not hold; on a 2 MB board pin 50 is an output
; enable (POST-17; T32/64 7.1, SRA). When 4 MB is not tried, bit 6 is cleared too: a warm boot
; may find it set, and after POST it is 1 only when 4 MB was found (POST-17). The 4 MB candidate
; was left out until 23 November 2026 (issue #44).
;
; How the memory is reached: memory on (MISC bit 1), chain 4 with all planes written, a 64 KB
; window at A0000h, and the S3 "enhanced" mapping (CR31 bit 3) with the 64 KB page in CR6A
; (CR31 bit 0) so any page of the card's memory can be put in the window (T32/64 CR31, CR6A).
; While CR6A bits 5-0 are 0 the chip takes the page from the old bank fields instead, CR35 bits
; 3-0 and CR51 bits 3-2 (T32/64 CR6A; VBE-53, VBE-55), and a warm boot can find a program's bank
; there: page 0 would be another page, and a size whose last page it is would fail (issue #355).
; So those fields are cleared first; post_s3_state clears the whole registers later (POST-36k,
; POST-36q).
; CR31 and CR6A are 00h again afterwards; CR36 bits 4-0 (the strapped memory type) are kept.
; Clobbers: EAX, BX, CX, DX, SI, DI, ES.
; ---------------------------------------------------------------------------
mem_size:
        call dram_init          ; POST-41; MISC bit 1 = 1 from there: the CPU reaches video memory
        SET_SR 0x02, 0x0F       ; all planes
        SET_SR 0x04, 0x0E       ; chain 4, extended memory, no odd/even
        mov si, gr_plain        ; plain writes to a 64 KB window at A0000h
        call gr_table
        call ext_old_bank_off   ; the old bank fields 0, so CR6A = 00h is page 0 (#355)
        SET_CR 0x31, 0x09       ; enhanced mapping, the page from CR6A
        SET_CR 0x6A, 0x00       ; page 0
        mov ax, 0xA000
        mov es, ax
%if HAS_4MB_EDO == 0
        mov al, 0x36            ; fast page (CR36 bit 2 = 1, POST-14)?
        call cr_get
        test ah, 0x04
        jz .edo                 ; EDO: no 4 MB on a Trio64 (T64-MEM-3)
%endif
        MOD_SR 0x0A, 0x00, 0x40 ; SRA bit 6 = 1: pin 50 is RAS1 (POST-17)
        mov ax, 0x3F00          ; 4 MB: CR36 code 000b, last page 63
        call mem_try
        jnc .found
.edo:   MOD_SR 0x0A, 0x40, 0x00 ; not 4 MB, or not tried: SRA bit 6 = 0 (POST-17)
        mov ax, 0x1F80          ; 2 MB: CR36 code 100b, last page 31
        call mem_try
        jnc .found
        mov ax, 0x0FC0          ; 1 MB: code 110b, last page 15; kept even if it fails (A-5b)
        call mem_try
.found: SET_CR 0x31, 0x00       ; back to the POST values
        SET_CR 0x6A, 0x00
        ret

; dram_init: the DRAM initialisation cycles of POST-41 (decision A-1): at least eight
; CAS-before-RAS refresh cycles after the power-up pause. The chip makes them itself during
; horizontal blanking, a set number per line: CR11 bit 6 = 0 three, 1 five; CR3A bits 1-0
; instead when CR3A bit 2 = 1, where 0 makes none (T32/64 7.2 "Display Memory Refresh", CR11,
; CR3A). So the CRTC has to run first: the CRTC registers have no power-on values (T32/64 CR00
; and on), and a warm boot may leave any timing or a refresh count of 0. Mode 03h's entry of the
; parameter table (400 lines, TAB-15) gives MISC, the sequencer and CR00-CR18, with CR11 bit 6 = 0
; and CR17 bit 7 = 1 (the timing runs), and CR3A bit 2 = 0 makes CR11's three count. Then the
; wait is ceil(8 / 3) = 3 complete horizontal blanking periods, read on input status 1 bit 0
; (1 while blanking; Ferraro 10.2.4): bit 0 = 0, 1, 0, three times. A vertical blank seen as one
; long period holds more lines, so it counts low, on the safe side. Each phase ends after 65536
; reads (CONV-5): a CRTC that does not run, a dead DCLK PLL (issue #182), ends the wait and POST
; goes on.
; The mode set at the end of POST loads these registers again (POST-34). The S3 registers are
; open (post_wake, POST-3). Clobbers: AX, BX, CX, DX, SI, DI, ES.
DRAM_BLANKS equ 3               ; ceil(8 / 3): eight refresh cycles at three a line (POST-41)
dram_init:
        push cs
        pop es
        mov si, vgaparm + 0x18 * PT_ENTRY_SIZE  ; mode 03h at 400 lines (TAB-15)
        call load_seq_misc      ; MISC 67h: the CRTC at 3D4h, memory on
        call load_crtc          ; CR11 bit 6 = 0: three refresh cycles a line
        MOD_CR 0x3A, 0x04, 0x00 ; CR3A bit 2 = 0: CR11 bit 6 sets the count (T32/64 CR3A)
        call crtc_port
        add dx, CRTC_TO_STATUS1
        xor bx, bx              ; BL = the bit 0 awaited: 0 first, out of blanking
        mov cx, 2 * DRAM_BLANKS + 1
.phase: xor di, di              ; at most 65536 reads a phase (CONV-5)
.read:  in al, dx
        and al, 0x01
        cmp al, bl
        je .next
        dec di
        jnz .read
        ret                     ; the CRTC does not run: give up
.next:  xor bl, 0x01
        loop .phase
        ret

; mem_try: does the candidate size hold? In: AL = its CR36 bits 7-5 code, AH = its last 64 KB
; page; ES = A000h. Out: CF = 0 if it holds. Clobbers: EAX, BX, CX.
; The test is POST-16's: distinct patterns of at least 8 bytes (both 32-bit halves of the 64-bit
; memory word) at the last page and page 0, read back unchanged, with no wrap. Pattern A goes to
; the last page first, then pattern B (its complement) to the middle page (the last page of the
; next smaller size) and to page 0; then all three are read back. The
; order matters on a card with less memory: a page that is not there may echo what the data bus
; last carried, which is B, not A; and a last page that wraps onto the middle page or page 0 has
; been overwritten with B. Either way the last page no longer reads A.
MEM_PATTERN_LO equ 0x5AA5C33C
MEM_PATTERN_HI equ 0x0FF0E11E

mem_try:
        mov cx, ax              ; CL = the code, CH = the last page
        mov ax, 0xE036          ; CR36 bits 7-5 = the code, bits 4-0 kept
        mov bl, cl
        call cr_mod
        mov ah, ch              ; the last page: pattern A
        call .page
        mov dword [es:0], ~MEM_PATTERN_LO
        mov dword [es:4], ~MEM_PATTERN_HI
        mov ah, ch              ; the middle page, (last + 1) / 2 - 1: pattern B
        inc ah
        shr ah, 1
        dec ah
        mov cl, ah              ; CL = the middle page from here on
        call .page
        call .write_b
        xor ah, ah              ; page 0: pattern B
        call .page
        call .write_b
        mov ah, ch              ; the last page must still hold A
        call .page
        cmp dword [es:0], ~MEM_PATTERN_LO
        jne .no
        cmp dword [es:4], ~MEM_PATTERN_HI
        jne .no
        mov ah, cl              ; the middle page and page 0 must still hold B
        call .page
        call .is_b
        jne .no
        xor ah, ah
        call .page
        call .is_b
        jne .no
        clc
        ret
.no:    stc
        ret
.page:  mov al, 0x6A            ; CR6A = AH: the page in the A0000h window
        jmp cr_set
.write_b:
        mov dword [es:0], MEM_PATTERN_LO
        mov dword [es:4], MEM_PATTERN_HI
        ret
.is_b:  cmp dword [es:0], MEM_PATTERN_LO        ; ZF = 1: pattern B in the window
        jne .ret
        cmp dword [es:4], MEM_PATTERN_HI
.ret:   ret
