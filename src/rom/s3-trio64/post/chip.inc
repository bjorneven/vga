; s3-trio64/post/chip.inc - the power-on self test (POST) of the chip: chip_post, the steps init
; (vga/rom.asm) runs before the BIOS data and mode 03h, and the first of them, which bring the
; chip up.
; Layer: S3 Trio64 family
;
; Steps, in the order chip_post calls them: an order that meets POST-40's preconditions (each step
; needs the ones before it; POST-40 prescribes no total order; T32/64 section 11, "Software
; Setup", gives the chip's own start-up order):
;   (first the power-up pause, at least 2 ms, below; POST-41)
;   post_wake      wake the chip up and open its registers         (POST-2, POST-3, POST-35,
;                  POST-46)
;   post_dclk_pll  restart the pixel clock PLL                      (project choice, issue #182;
;                  departs from POST-28)
;   post_pci       turn on the card's PCI I/O and memory decoding  (POST-1, POST-9)
;   post_linear    linear addressing off                            (POST-11, POST-13)
;   post_engine_wait  wait for a running engine command (warm boot) (project choice)
;   post_mmio_off  memory-mapped I/O off (warm boot, issue #330)    (POST-40, POST-31, POST-36r)
;                  the last two: s3-trio64/post/s3state.inc
;   post_mclk      program the memory clock, then a pause           (POST-21 to POST-27, POST-29)
;   mem_size       DRAM power-up, find the memory size              (POST-41, POST-14 to POST-17)
;                  s3-trio64/post/memsize.inc
;   post_engine    reset the graphics engine, one command, then close (POST-30 to POST-33, POST-63)
;                  its registers (engine_close, s3-trio64/hw/engine.inc)
;   post_s3_state  the S3 registers after POST                      (POST-36)
;   post_streams   the Trio64V+ streams FIFO (HAS_STREAMS)          (POST-49, MODE-153; decision
;                  VP-FIFO-5, issue #372)
;   post_fc_lpb    the Trio64V+ LPB feature connector on (HAS_FC_LPB) (POST-36e, decision SRD-LPB,
;                  issue #504)
;                  the last four: s3-trio64/post/s3state.inc
; Then init fills the BIOS data (post_bda, POST-37), sets mode 03h and signs on
; (vga/post/signon.inc, with chip_signon_name and chip_signon below); chip_lock
; (s3-trio64/post/s3state.inc) locks the S3 registers again (POST-8) before init leaves the index
; registers on standard registers (CONV-14).
;
; A newcomer's map: what a video BIOS must do at POST is not one standard but the sum of
; several. PCI 2.3 section 6.3 says how the system BIOS finds and calls the ROM; the chip's data
; book says how to bring the chip up (T32/64 section 11; memory section 7; clocks section 9);
; the IBM BIOS Interface Technical Reference and RBIL say which BIOS data and vectors a VGA BIOS
; must leave behind (Ferraro 9.3 for an overview). Spec A (fact-base/common/cleanroom/
; spec-a-post.md, the general rules, and fact-base/s3/cleanroom/spec-a-post.md, the S3 ones)
; collects all of them as rules with their sources.

; ---------------------------------------------------------------------------
; chip_post: the chip's POST steps, in the order above. In: BX = the card's PCI address (bus in
; BH, device/function in BL, as the system BIOS passed it in AX), DS = CS. The steps go on when the
; device there is not ours (post_pci, POST-1). Clobbers: EAX, EBX, ECX, EDX, SI, DI, ES.
;
; The power-up pause: at least 2 ms, measured on the PIT, before the first access to the chip,
; so the DRAM and the chip are ready after power-on. The DRAM sheets of the boards ask for at
; most 500 us after VCC before the memory is relied on (POST-41: 100 us HM514260A, 200 us
; TC514256AP and the Vitelic parts, 500 us M5M44260CJ), and the ROM must make sure of it itself
; rather than count on the system BIOS's time before the call. The 2 ms is the owner's choice
; (28 November 2026): four times the DRAM's longest, and room for the chip, the Trio64V+ above
; all, to come up after reset; neither data book gives a time for that. 4800 counts of channel
; 0 last at least 2 ms whether it counts by 1 or by 2 (pit_delay, vga/hw/timer.inc). Every call
; waits: it costs 2 to 4 ms and no flag is needed to skip it.
; ---------------------------------------------------------------------------
POWER_UP_PAUSE equ 4800         ; PIT counts: at least 2 ms in mode 2 or 3 (2386 PIT clocks)

chip_post:
        push bx                 ; the PCI address, for post_pci
        mov cx, POWER_UP_PAUSE
        call pit_delay          ; POST-41: the power-up pause
        call post_wake          ; POST-2, POST-3, POST-35
        call post_dclk_pll      ; project choice: restart the pixel clock PLL (#182)
        pop bx
        call post_pci           ; POST-1, POST-9; CF = 1: not our device
        call post_linear        ; POST-11, POST-13; CF from post_pci
        call post_engine_wait   ; project choice: a warm boot's engine command ends first
        call post_mmio_off      ; POST-40, POST-31, POST-36r: A0000h is video memory (#330)
        call post_mclk          ; POST-21 to POST-27, POST-29
        call mem_size           ; POST-41, POST-14 to POST-17
        call post_engine        ; POST-30 to POST-33, POST-63
        call post_s3_state      ; POST-36
%if HAS_STREAMS
        call post_streams       ; MM81EC = 00003000h, at POST only (POST-49, VP-FIFO-5)
%endif
%if HAS_FC_LPB
        call post_fc_lpb        ; SRD bits 1-0 = 11b (POST-36e, decision SRD-LPB)
%endif
        ret

; ---------------------------------------------------------------------------
; post_wake: wake the chip, unlock the S3 registers, make the VGA registers writable.
; The wake-up sequence is the data book's (POST-2; T32/64 11.1 "Chip Wakeup", 14.6): setup mode,
; "respond" in the setup option register, then operational mode with the decoders on
; (chip_video_on, which also wakes a board whose setup register is 3C3h, issue #58).
; A Trio64V+ wakes by 3C3h = 01h (video subsystem enabled; V+ 13.1, its book has no setup mode),
; and POST-46 asks for 3C3h bit 0 = 1 after POST on it whatever the sequencer answered before, so
; an image whose profile has HAS_3C3_WAKE (86c765.vbi) always writes it after the unlock. The
; others (86c764.vbi) write it only from chip_video_on when the chip does not answer: 3C3h may reach a second VGA card (spec A
; open question 3).
; Clobbers: AX, BL, DX.
; ---------------------------------------------------------------------------
post_wake:
        mov dx, S3_SUBSYS_ENABLE
        mov al, 0x10            ; setup mode
        out dx, al
        mov dx, S3_SETUP_OPTION
        mov al, 0x01            ; the chip responds
        out dx, al
        call chip_video_on         ; operational mode, address decoders on
        call ext_unlock          ; POST-3
%if HAS_3C3_WAKE
        mov dx, VGA_ENABLE
        mov al, 0x01            ; video subsystem enabled (POST-46)
        out dx, al
%endif
        call chip_std_unlock    ; POST-35
        ret

; ---------------------------------------------------------------------------
; ext_chip_match: ZF = 1 when the chip is the profile's: CR30 = CHIP_CR30, CR2E = CHIP_CR2E and
; CR2F's CHIP_CR2F_MASK bits = CHIP_CR2F_BITS. For the Trio64V+ (765.inc, POST-44) CR30 = E1h and
; CR2E = 11h, as on a Trio64, and CR2F bit 6 = 1 (a Trio64 reads 0; every CR2F with bit 6 set is
; a Trio64V+, the two boards read 41h and 54h). The image may boot on another chip of the family,
; which shares its PCI IDs (POST-43), so a chip-only feature asks first and acts as if its
; capability were 0 when the chip is not the profile's (src/rom/CLAUDE.md, "Layers"): 4F15h
; (vga/vbe/ddc.inc), post_streams and post_fc_lpb (s3-trio64/post/s3state.inc). CR38 = 48h is enough. POST does not ask: the
; Trio64V+ rows of spec A are built into the 86c765.vbi image (its profile's HAS_x), which never
; reads CR6F for LPB mode either (on both of our V+ boards a CR6F read leaves CR38 = CR39 = 10h
; until the next POST, issue #267). Only in an image with a capability that asks (HAS_DDC_SERIAL,
; HAS_STREAMS, HAS_FC_LPB). Clobbers: AX.
; ---------------------------------------------------------------------------
%if HAS_DDC_SERIAL || HAS_STREAMS || HAS_FC_LPB
ext_chip_match:
        mov al, 0x30
        call cr_get
        cmp ah, CHIP_CR30
        jne .done
        mov al, 0x2E
        call cr_get
        cmp ah, CHIP_CR2E
        jne .done
        mov al, 0x2F
        call cr_get
        and ah, CHIP_CR2F_MASK
        cmp ah, CHIP_CR2F_BITS
.done:  ret
%endif

; ---------------------------------------------------------------------------
; post_pci: if the device at the PCI address the system BIOS passed in AX is ours (the profile's
; PCI_VENDOR and PCI_DEVICE, 5333h and 8811h; PCI-IDS), set its command register bits 0 and 1
; (I/O and memory space decoding) and keep every other bit (POST-1, POST-9; PCI 2.3 6.2.2 "Device Control"). If another device
; is there, or none (FFFFFFFFh), the PCI side is left as found and the base address is unknown:
; CF = 1 tells post_linear to leave CR5A as found too (POST-1). Only the low 16-bit command word
; is written: the status word above it has write-1-to-clear bits that must not be touched (PCI
; 2.3 6.2.3).
; In: BX = the PCI address (bus in BH, device/function in BL). Out: CF = 1 if it is not our
; device. Clobbers: EAX, CL, DX.
; ---------------------------------------------------------------------------
post_pci:
        xor cl, cl
        call pci_read           ; register 00h: vendor (bits 15-0), device (31-16)
        cmp eax, PCI_DEVICE << 16 | PCI_VENDOR
        stc
        jne .done               ; not ours: CF = 1
        mov cl, 0x04
        call pci_read           ; register 04h: command (bits 15-0), status (31-16)
        mov dx, ax
        and dx, 0x0003
        cmp dx, 0x0003
        je .done                ; already on (CF = 0)
        or ax, 0x0003           ; CF = 0
        mov dx, PCI_CONFIG_DATA
        out dx, ax              ; the command word alone
.done:  ret

; ---------------------------------------------------------------------------
; post_linear: CR5A bits 6-0 = 0 (bit 7 mirrors BAR0 bit 23 and is kept; CR59 is not written);
; CR58 bits 7, 4, 3 = 0: no linear addressing, the strapped RAS timing, no VL-Bus delay
; (POST-11, POST-13; T32/64 CR58, CR59, CR5A). Bit 7 = 0, no shortened RAS precharge, is a must of
; POST-18 as changed by decision CR68-BOARD (20 December 2026, the answer to Q-2026-12-17-2; MEM-2). With CF = 1 from post_pci (AX did not address
; our device) the base is unknown and CR5A stays as found (POST-1).
; A board build also writes CR68's DRAM timing, the per-board build input of POST-18 (decision
; CR68-BOARD; T32/64 CR68 and table 5-2; issues #435, #505), for a board whose strapping pins float or
; give a timing its memory does not meet at the MCLK POST loads: build.py --hardcode-cr68 BITS or a
; profile's build.s3.trio64.hardcode_cr68=BITS writes bits 3-0 = BITS (RAS precharge bit 3, RAS low
; time bit 2, CAS/OE stretch and WE delay bits 1-0), chosen within the DRAM's data sheet at that MCLK;
; 0000, the slowest timing, where the dirty side gave no value for the board (the ECS VI-941B).
; build.py passes it as BOARD_CR68 (make bench-roms, make profile-rom). By read-modify-write: bits
; 7-4 (monitor information, memory data bus size, T64-MEM-6) and CR37 keep the strapping, as POST-18
; must. It comes before post_mclk and mem_size, so the memory runs the MCLK POST loads with it
; (POST-23) and is sized with it; no mode set writes CR68 (MODE-150). Without the define nothing
; writes CR68. Clobbers: AX, BL.
; ---------------------------------------------------------------------------
post_linear:
        jc .cr58
        MOD_CR 0x5A, 0x7F, 0x00
.cr58:  MOD_CR 0x58, 0x98, 0x00
%ifdef BOARD_CR68
        MOD_CR 0x68, 0x0F, BOARD_CR68   ; POST-18, CR68-BOARD: bits 3-0 a board input
%endif
        ret

; ---------------------------------------------------------------------------
; post_mclk: the memory clock (MCLK), loaded at every POST (POST-21 to POST-27; T32/64 9.1 "Clock
; Synthesis", 9.2 "Clock Reprogramming", SR10, SR11, SR15).
; MCLK = 14.31818 MHz x (M + 2) / ((N + 2) x 2^R) (PLL-1). The MCLK is a build input (POST-23):
; build.py --mclk (make MCLK=, 50 to 60 MHz) computes the nearest PLL setting and passes it as
; MCLK_SR10/MCLK_SR11. The default of both images, 41h/28h (N = 1, R = 2, M = 40), gives 50.11 MHz,
; POST-23's default input of 50 MHz (decision MCLK-50, 15 December 2026, the answer to
; Q-2026-12-13-2; before it decision MCLK-55's 54.89 MHz): at 54.89 MHz the 1 MB boards of both
; chips streaked in windowed video and video playback (issue #378 and the owner decisions of 13
; December 2026). It is under the data book's 60 MHz maximum and below the 55-57 MHz range that no
; build loads (POST-23, decision MCLK-SKIP: the data book asks for SR15 bit 7 there with SRA bit 7
; and linear addressing, T64-MEM-4); above 60 MHz is an overclock, built only with --overclock
; (POST-22, decision MCLK-RANGE).
;   1. a fixed VGA pixel clock is selected first (MISC bit 3 = 0: 25.175 or 28.322 MHz), so
;      the pixel clock stays above half the PCI clock while the MCLK changes (POST-26);
;   2. SR15 = 02h (POST-25);
;   3. SR12, SR13 = a valid pixel clock, 61h/28h (25.057 MHz, the MODE-119 values of 101h), not
;      loaded now: MISC selects a fixed clock. With SR15 bit 1 = 1 any later MISC write with clock
;      select 11b loads SR12/SR13 into the DCLK PLL (T64-PLL-1, POST-24). The cards read 00h/00h
;      there after our POST (every card run with our ROM before issue #320), an invalid setting
;      (N = 0, PLL-2; a VCO of about 14 MHz), and the Hercules Terminator 64's PLL stopped on it
;      when a mode set wrote MISC before SR12 and SR13 slowly enough (single-stepped by VGALOG
;      /T), and started only at the next POST (issue #320, as #182). The mode set now writes them
;      before MISC (MODE-121, load_dclk in s3-trio64/mode/s3regs.inc); these values keep any other
;      MISC write safe, a program's or the 4F04h restore's (project choice: POST-36f does not need
;      them in mode 03h);
;   4. SR10, SR11 = the PLL values (POST-23);
;   5. SR15 bit 0 written 1, then 0, loads them (POST-24);
;   6. a pause of MCLK_PAUSE, 600 counts of PIT channel 0: at least 250 us, 500 us when channel 0
;      counts by 1 (pit_delay, vga/hw/timer.inc), before the memory test uses the new clock (POST-29).
; The pause is a project choice (owner, 28 November 2026, issue #182), our margin: no book gives a
; settling time, and open question 6 of spec A found no wait needed (on the 764-P VI-940), so POST-29
; leaves any wait to us as long as it does not use the BIOS timer tick (CONV-6; pit_delay reads the
; PIT). Nobody has measured one on a Trio64V+. ROMs before 0.7.4 had the same 600 counts at the start of mem_size.
; Clobbers: AX, BX, CX, DX, DI.
; ---------------------------------------------------------------------------
MCLK_PAUSE equ 600              ; PIT counts: at least 250 us in mode 3, 500 us in mode 2
DCLK_POST_SR12 equ 0x61         ; SR12: N = 1, R = 3 (step 3)
DCLK_POST_SR13 equ 0x28         ; SR13: M = 40: 25.057 MHz, VCO 200.5 MHz (MODE-119, PLL-1)
%ifndef MCLK_SR10
%define MCLK_SR10 0x41          ; 50.11 MHz (POST-23, the build.py default)
%define MCLK_SR11 0x28
%endif
%ifndef MCLK_SRA
%define MCLK_SRA 0x80           ; SRA bit 7, 2-MCLK CPU writes at every MCLK (T64-MEM-4; POST-20
                                ;   and POST-36c, decision SRA7-ALL; build.py
                                ;   SRA7_DEFAULT; POST writes it, post_sr in s3-trio64/post/s3state.inc)
%endif
post_mclk:
        mov dx, MISC_READ
        in al, dx
        and al, 0xF7            ; MISC bit 3 = 0
        mov dx, MISC_WRITE
        out dx, al
        MOD_SR 0x15, 0xFD, 0x02 ; SR15: bit 1 = 1, every other bit 0
        SET_SR 0x12, DCLK_POST_SR12 ; a valid pixel clock in SR12/SR13, not loaded (step 3)
        SET_SR 0x13, DCLK_POST_SR13
        SET_SR 0x10, MCLK_SR10  ; N bits 4-0, R bits 6-5
        SET_SR 0x11, MCLK_SR11  ; M bits 6-0
        MOD_SR 0x15, 0x00, 0x01 ; load the new values ...
        MOD_SR 0x15, 0x01, 0x00 ; ... and back to 0
        mov cx, MCLK_PAUSE
        jmp pit_delay

; ---------------------------------------------------------------------------
; post_dclk_pll: restart the pixel clock (DCLK) PLL: power it down (SR14 bit 0 = 1) for at least
; 10 ms, power it up again and wait at least 10 ms for it to run (T32/64 SR14, V+ SR14: DPLL PD,
; "used for S3 test purposes only"). Project choice (owner, 29 November 2026, issue #182), on
; every chip: no data book asks for it or gives a PLL start-up rule. This departs from POST-28
; (should: "POST does not use SR14 bits 0-4 ... to time or reset the PLLs").
; The fault: on the Hercules Terminator 64 (Trio64V+) the DCLK PLL does not run after some
; power-ons. Then the CRTC, the attribute palette and the RAMDAC's look-up table, which run on
; DCLK, stand still (a black picture with sync), while the registers, video memory and the
; graphics engine, on MCLK, work. Loading a new frequency (SR12, SR13, SR15) does not start it; a
; power-down and power-up does.
; How we found it, from the data books and bench tests on the card with our own ROM only:
;   1. Our ROM's own logs (VALIDATE, VGAREGS) on good and black boots: every register a program
;      reads holds the same value on both, apart from those that change between good boots too
;      (SR16, SR17, CR46-CR4F, CR6D, CR6E), so no register value was missing.
;   2. Data books (V+, Aurora64V+, Trio64UV+, T32/64): only RESET resets the state machines (V+ 5);
;      the clock reprogramming rules (V+ 9.2) POST already keeps; the test and power-down bits of
;      the clock synthesizer and the RAMDAC (V+ SR14, SR18) are the only other controls.
;   3. Test ROMs of ours that ruled causes out: a 2 ms wait on a settled pixel clock before the
;      first palette writes (0.7.5), and the DAC mask written before them (the chip wakeup order,
;      V+ 13.1): still black.
;   4. The first VALIDATE log of a black boot (card run 765_007): 3DAh never changes (0.0 Hz in
;      every mode), AR00-AR0F read 00h, the DAC reads 3Fh and takes no write. Everything that
;      stood still runs on DCLK, which pointed at the DCLK PLL and its power-down bit.
;   5. That bit typed in DEBUG on a black boot: SR14 = 01h, then 00h;
;      3DAh started to change, and MODE CO80 gave the picture.
;   6. A test ROM with this routine: the picture on 10 of 10 cold boots on the Hercules board (card
;      run 765_008), and the usual results on the ECS VI-940 (86C764-P, 1 MB, 764p_013).
; The pauses have a margin over what worked by hand (two DEBUG runs apart); the books give no PLL
; lock time. Init calls it right after post_wake opens the registers, before the MCLK load and
; every other step. The other SR14 bits stay as found (00h at power-on, POST-36g).
; Clobbers: AX, BX, CX, DX, SI, DI.
; ---------------------------------------------------------------------------
PLL_PAUSE equ 4800              ; PIT counts: at least 2 ms in mode 3, 4 ms in mode 2 (pit_delay)
PLL_PAUSES equ 5                ; 5 pauses: at least 10 ms
post_dclk_pll:
        MOD_SR 0x14, 0x00, 0x01 ; DCLK PLL powered down
        call .wait
        MOD_SR 0x14, 0x01, 0x00 ; DCLK PLL powered
.wait:  mov si, PLL_PAUSES
.next:  mov cx, PLL_PAUSE
        call pit_delay
        dec si
        jnz .next
        ret
