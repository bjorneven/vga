; s3-trio64/vbe/vesaregs.inc - the S3 registers of the VESA modes of vga/vbe/vesamodes.inc:
; ext_modes, one row per mode in the same order (EXT_*, s3-trio64/mode/s3regs.inc), and the CRTC
; and sequencer lists. Written by src/rom/vesaparm.py with vga/vbe/vesamodes.inc; do not edit.
; Layer: S3 Trio64 family
;
; Sources: spec B MODE-104 to MODE-137 and MODE-148, MODE-153 (each row names its rule), from
; the DMT and IBM timings of vga/vbe/vesamodes.inc (vesaparm.py's header).
; For a reader new to these registers: T32/64 9.1 (the PLL, SR12/SR13), 7.4 (the display FIFO,
; CR54 and CR60) and 11.4.2 with table 11-4 (an enhanced mode's registers in order).
;
; A row: its CRTC and its sequencer list (reg_table lists, vga/hw/regs.inc) and CR54 with 1 MB.
; The display FIFO M for an MCLK of 50.11 MHz (build.py --mclk writes this file for its MCLK).
;
; 100h: 640x400 pixels, 256 colours, packed; AH=00h 41h
;   timing IBM: 25.175 MHz, H 640/16/96/48 -, V 400/12/2/35 +
;   DCLK 25.057 MHz (M 40 N 1 R 3): 31.32 kHz, 69.76 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 256000 bytes (fits 1 MB), refresh 3 a line, FIFO M 27 (1 MB: 13)
; 101h: 640x480 pixels, 256 colours, packed; AH=00h 40h
;   timing DMT: 25.175 MHz, H 640/16/96/48 -, V 480/10/2/33 -
;   DCLK 25.057 MHz (M 40 N 1 R 3): 31.32 kHz, 59.66 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 307200 bytes (fits 1 MB), refresh 3 a line, FIFO M 27 (1 MB: 13)
; 102h: 800x600 pixels, 16 colours, 4 planes; AH=00h 6Ah
;   timing DMT: 40.000 MHz, H 800/40/128/88 +, V 600/1/4/23 +
;   DCLK 40.091 MHz (M 54 N 3 R 2): 37.96 kHz, 60.45 Hz; HT 132, active 100, sync 105-121, blank 100-130 character clocks
;   memory 240000 bytes (fits 1 MB), refresh 2 a line, FIFO M 31 (1 MB: 31)
; 103h: 800x600 pixels, 256 colours, packed; AH=00h 4Bh
;   timing DMT: 40.000 MHz, H 800/40/128/88 +, V 600/1/4/23 +
;   DCLK 40.091 MHz (M 54 N 3 R 2): 37.96 kHz, 60.45 Hz; HT 132, active 100, sync 105-121, blank 100-130 character clocks
;   memory 480000 bytes (fits 1 MB), refresh 2 a line, FIFO M 16 (1 MB: 7)
; 104h: 1024x768 pixels, 16 colours, 4 planes; AH=00h 43h
;   timing DMT: 65.000 MHz, H 1024/24/136/160 -, V 768/3/6/29 -
;   DCLK 65.148 MHz (M 89 N 3 R 2): 48.47 kHz, 60.14 Hz; HT 168, active 128, sync 131-148, blank 128-166 character clocks
;   memory 393216 bytes (fits 1 MB), refresh 2 a line, FIFO M 31 (1 MB: 31)
; 105h: 1024x768 pixels, 256 colours, packed; AH=00h 44h
;   timing DMT: 65.000 MHz, H 1024/24/136/160 -, V 768/3/6/29 -
;   DCLK 65.148 MHz (M 89 N 3 R 2): 48.47 kHz, 60.14 Hz; HT 168, active 128, sync 131-148, blank 128-166 character clocks
;   memory 786432 bytes (fits 1 MB), refresh 2 a line, FIFO M 9 (1 MB: 4)
; 107h: 1280x1024 pixels, 256 colours, packed; AH=00h 45h
;   timing DMT: 108.000 MHz, H 1280/48/112/248 +, V 1024/1/3/38 +
;   DCLK 108.409 MHz (M 104 N 5 R 1), / 2 by SR15 bit 4: 64.22 kHz, 60.25 Hz; HT 211, active 160, sync 166-180, blank 160-209 character clocks
;   memory 1310720 bytes (needs 2 MB), refresh 1 a line, FIFO M 5 (1 MB: 5)
; 108h: 80x60 chars, 8x8 cells, text; AH=00h 46h
;   timing DMT: 25.175 MHz, H 640/16/96/48 -, V 480/10/2/33 -
;   VGA clock 25.175 MHz: 31.47 kHz, 59.94 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 9600 bytes (fits 1 MB), refresh 3 a line, FIFO M 31 (1 MB: 31)
; 109h: 132x25 chars, 8x16 cells, text; AH=00h 47h
;   timing TEXT132: 39.268 MHz, H 1056/24/96/64 -, V 400/12/2/35 +
;   DCLK 39.375 MHz (M 31 N 1 R 2): 31.75 kHz, 70.72 Hz; HT 155, active 132, sync 135-147, blank 132-153 character clocks
;   memory 6600 bytes (fits 1 MB), refresh 3 a line, FIFO M 31 (1 MB: 31)
; 10Ah: 132x43 chars, 8x8 cells, text; AH=00h 48h
;   timing TEXT132: 39.268 MHz, H 1056/24/96/64 +, V 350/37/2/60 -
;   DCLK 39.375 MHz (M 31 N 1 R 2): 31.75 kHz, 70.72 Hz; HT 155, active 132, sync 135-147, blank 132-153 character clocks
;   memory 11352 bytes (fits 1 MB), refresh 3 a line, FIFO M 31 (1 MB: 31)
; 10Bh: 132x50 chars, 8x8 cells, text; AH=00h 56h
;   timing TEXT132: 39.268 MHz, H 1056/24/96/64 -, V 400/12/2/35 +
;   DCLK 39.375 MHz (M 31 N 1 R 2): 31.75 kHz, 70.72 Hz; HT 155, active 132, sync 135-147, blank 132-153 character clocks
;   memory 13200 bytes (fits 1 MB), refresh 3 a line, FIFO M 31 (1 MB: 31)
; 10Ch: 132x60 chars, 8x8 cells, text; AH=00h 4Ah
;   timing TEXT132: 39.268 MHz, H 1056/24/96/64 -, V 480/10/2/33 -
;   DCLK 39.375 MHz (M 31 N 1 R 2): 31.75 kHz, 60.48 Hz; HT 155, active 132, sync 135-147, blank 132-153 character clocks
;   memory 15840 bytes (fits 1 MB), refresh 3 a line, FIFO M 31 (1 MB: 31)
; 10Dh: 320x200 pixels, 15 bpp direct colour; AH=00h 42h
;   timing IBM 400 lines / 2: 12.588 MHz, H 320/8/48/24 -, V 400/12/2/35 +, double-scanned
;   DCLK 25.057 MHz (M 40 N 1 R 3), / 2 by SR15 bit 4: 31.32 kHz, 69.76 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 128000 bytes (fits 1 MB), refresh 3 a line, FIFO M 27 (1 MB: 13)
; 10Eh: 320x200 pixels, 16 bpp direct colour; AH=00h 4Ch
;   timing IBM 400 lines / 2: 12.588 MHz, H 320/8/48/24 -, V 400/12/2/35 +, double-scanned
;   DCLK 25.057 MHz (M 40 N 1 R 3), / 2 by SR15 bit 4: 31.32 kHz, 69.76 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 128000 bytes (fits 1 MB), refresh 3 a line, FIFO M 27 (1 MB: 13)
; 10Fh: 320x200 pixels, 32 bpp direct colour; AH=00h 4Dh
;   timing IBM 400 lines / 2: 12.588 MHz, H 320/8/48/24 -, V 400/12/2/35 +, double-scanned
;   DCLK 25.057 MHz (M 40 N 1 R 3), / 2 by SR15 bit 4: 31.32 kHz, 69.76 Hz; HT 50, active 40, sync 41-47, blank 40-48 character clocks
;   memory 256000 bytes (fits 1 MB), refresh 3 a line, FIFO M 13 (1 MB: 6)
; 110h: 640x480 pixels, 15 bpp direct colour; AH=00h 4Eh
;   timing DMT: 25.175 MHz, H 640/16/96/48 -, V 480/10/2/33 -
;   DCLK 25.057 MHz (M 40 N 1 R 3): 31.32 kHz, 59.66 Hz; HT 200, active 160, sync 164-188, blank 160-198 character clocks
;   memory 614400 bytes (fits 1 MB), refresh 3 a line, FIFO M 13 (1 MB: 6)
; 111h: 640x480 pixels, 16 bpp direct colour; AH=00h 4Fh
;   timing DMT: 25.175 MHz, H 640/16/96/48 -, V 480/10/2/33 -
;   DCLK 25.057 MHz (M 40 N 1 R 3): 31.32 kHz, 59.66 Hz; HT 200, active 160, sync 164-188, blank 160-198 character clocks
;   memory 614400 bytes (fits 1 MB), refresh 3 a line, FIFO M 13 (1 MB: 6)
; 112h: 640x480 pixels, 32 bpp direct colour; AH=00h 50h
;   timing DMT: 25.175 MHz, H 640/16/96/48 -, V 480/10/2/33 -
;   DCLK 25.057 MHz (M 40 N 1 R 3): 31.32 kHz, 59.66 Hz; HT 100, active 80, sync 82-94, blank 80-98 character clocks
;   memory 1228800 bytes (needs 2 MB), refresh 3 a line, FIFO M 6 (1 MB: 6)
; 113h: 800x600 pixels, 15 bpp direct colour; AH=00h 51h
;   timing DMT: 40.000 MHz, H 800/40/128/88 +, V 600/1/4/23 +
;   DCLK 40.091 MHz (M 54 N 3 R 2): 37.96 kHz, 60.45 Hz; HT 264, active 200, sync 210-242, blank 200-262 character clocks
;   memory 960000 bytes (fits 1 MB), refresh 2 a line, FIFO M 7 (1 MB: 3)
; 114h: 800x600 pixels, 16 bpp direct colour; AH=00h 52h
;   timing DMT: 40.000 MHz, H 800/40/128/88 +, V 600/1/4/23 +
;   DCLK 40.091 MHz (M 54 N 3 R 2): 37.96 kHz, 60.45 Hz; HT 264, active 200, sync 210-242, blank 200-262 character clocks
;   memory 960000 bytes (fits 1 MB), refresh 2 a line, FIFO M 7 (1 MB: 3)
; 115h: 800x600 pixels, 32 bpp direct colour; AH=00h 53h
;   timing DMT: 40.000 MHz, H 800/40/128/88 +, V 600/1/4/23 +
;   DCLK 40.091 MHz (M 54 N 3 R 2): 37.96 kHz, 60.45 Hz; HT 132, active 100, sync 105-121, blank 100-130 character clocks
;   memory 1920000 bytes (needs 2 MB), refresh 2 a line, FIFO M 3 (1 MB: 3)
; 116h: 1024x768 pixels, 15 bpp direct colour; AH=00h 54h
;   timing DMT: 65.000 MHz, H 1024/24/136/160 -, V 768/3/6/29 -
;   DCLK 65.148 MHz (M 89 N 3 R 2): 48.47 kHz, 60.14 Hz; HT 336, active 256, sync 262-294, blank 256-320 character clocks
;   memory 1572864 bytes (needs 2 MB), refresh 2 a line, FIFO M 4 (1 MB: 4)
;   blank limited to 64 character clocks (from 78)
;   sync limited to 32 character clocks (from 34)
; 117h: 1024x768 pixels, 16 bpp direct colour; AH=00h 55h
;   timing DMT: 65.000 MHz, H 1024/24/136/160 -, V 768/3/6/29 -
;   DCLK 65.148 MHz (M 89 N 3 R 2): 48.47 kHz, 60.14 Hz; HT 336, active 256, sync 262-294, blank 256-320 character clocks
;   memory 1572864 bytes (needs 2 MB), refresh 2 a line, FIFO M 4 (1 MB: 4)
;   blank limited to 64 character clocks (from 78)
;   sync limited to 32 character clocks (from 34)

ext_modes:
        dw vesa_cr_0, vesa_sr_0                 ; 100h
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (MODE-137; issue #156)
        dw vesa_cr_0, vesa_sr_0                 ; 101h
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (MODE-137; issue #156)
        dw vesa_cr_1, vesa_sr_1                 ; 102h
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_2, vesa_sr_2                 ; 103h
        db 0x38                 ; CR54 with 1 MB: FIFO M = 7 (MODE-137; issue #156)
        dw vesa_cr_1, vesa_sr_3                 ; 104h
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_3, vesa_sr_4                 ; 105h
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (MODE-137; issue #156)
        dw vesa_cr_4, vesa_sr_5                 ; 107h
        db 0x28                 ; CR54 with 1 MB: FIFO M = 5 (MODE-137; issue #156)
        dw vesa_cr_5, vesa_sr_6                 ; 108h
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_5, vesa_sr_7                 ; 109h
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_5, vesa_sr_7                 ; 10Ah
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_5, vesa_sr_7                 ; 10Bh
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_5, vesa_sr_7                 ; 10Ch
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (MODE-148)
        dw vesa_cr_6, vesa_sr_8                 ; 10Dh
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (MODE-137; issue #156)
        dw vesa_cr_7, vesa_sr_8                 ; 10Eh
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (MODE-137; issue #156)
        dw vesa_cr_8, vesa_sr_8                 ; 10Fh
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (MODE-137; issue #156)
        dw vesa_cr_9, vesa_sr_0                 ; 110h
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (MODE-137; issue #156)
        dw vesa_cr_10, vesa_sr_0                 ; 111h
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (MODE-137; issue #156)
        dw vesa_cr_11, vesa_sr_0                 ; 112h
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (MODE-137; issue #156)
        dw vesa_cr_12, vesa_sr_2                 ; 113h
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (MODE-137; issue #156)
        dw vesa_cr_13, vesa_sr_2                 ; 114h
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (MODE-137; issue #156)
        dw vesa_cr_14, vesa_sr_2                 ; 115h
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (MODE-137; issue #156)
        dw vesa_cr_15, vesa_sr_4                 ; 116h
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (MODE-137; issue #156)
        dw vesa_cr_16, vesa_sr_4                 ; 117h
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (MODE-137; issue #156)
%if $ - ext_modes != VESA_MODES * EXT_ROW
%error "ext_modes: one row of EXT_ROW bytes for each row of vesa_modes"
%endif
vesa_cr_0:                ; S3 CRTC registers of 100h, 101h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x40     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_sr_0:                ; S3 sequencer registers of 100h, 101h, 110h, 111h, 112h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x61     ; SR12: N = 1, R = 3 (MODE-119)
        db 0x13, 0xFF, 0x28     ; SR13: M = 40
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_1:                ; S3 CRTC registers of 102h, 104h
        db 0x31, 0xFF, 0x05     ; CR31: the bank in CR6A, IBM mapping, 16-bit path (#99, #186)
        db 0x32, 0x40, 0x00     ; CR32 bit 6 = 0: no wrap at 256 KB (MODE-129)
        db 0x3A, 0x20, 0x20     ; CR3A bit 5: high speed text font writing (T64-CLK-2)
        db 0xFF
vesa_sr_1:                ; S3 sequencer registers of 102h
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x36     ; SR13: M = 54
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_2:                ; S3 CRTC registers of 103h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x80     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x7A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x80     ; CR54: FIFO M = 16 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_sr_2:                ; S3 sequencer registers of 103h, 113h, 114h, 115h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x36     ; SR13: M = 54
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_sr_3:                ; S3 sequencer registers of 104h
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x59     ; SR13: M = 89
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_3:                ; S3 CRTC registers of 105h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x00     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x9E     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x48     ; CR54: FIFO M = 9 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_sr_4:                ; S3 sequencer registers of 105h, 116h, 117h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x59     ; SR13: M = 89
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_4:                ; S3 CRTC registers of 107h
        db 0x67, 0xFF, 0x10     ; CR67: colour mode 1 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0xC0     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x51     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xC9     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x15     ; CR3A: 8-bit path, 1 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x28     ; CR54: FIFO M = 5 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_sr_5:                ; S3 sequencer registers of 107h
        db 0x15, 0x51, 0x12     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 1 (MODE-121, MODE-122, CLK-7)
        db 0x18, 0x80, 0x80     ; SR18 bit 7: clock doubling, colour mode 8 (CLK-3)
        db 0x12, 0xFF, 0x25     ; SR12: N = 5, R = 1 (MODE-119)
        db 0x13, 0xFF, 0x68     ; SR13: M = 104
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_5:                ; S3 CRTC registers of 108h, 109h, 10Ah, 10Bh, 10Ch
        db 0xFF
vesa_sr_6:                ; S3 sequencer registers of 108h
        db 0xFF
vesa_sr_7:                ; S3 sequencer registers of 109h, 10Ah, 10Bh, 10Ch
        db 0x12, 0xFF, 0x41     ; SR12: N = 1, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x1F     ; SR13: M = 31
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_6:                ; S3 CRTC registers of 10Dh
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_sr_8:                ; S3 sequencer registers of 10Dh, 10Eh, 10Fh
        db 0x15, 0x51, 0x12     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 1 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x61     ; SR12: N = 1, R = 3 (MODE-119)
        db 0x13, 0xFF, 0x28     ; SR13: M = 40
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_cr_7:                ; S3 CRTC registers of 10Eh
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_8:                ; S3 CRTC registers of 10Fh
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x30     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x2C     ; CR3B: FIFO fetch start, CR02 + 4, not CR00 - 5 (issue #165)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_9:                ; S3 CRTC registers of 110h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x50     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xBE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_10:                ; S3 CRTC registers of 111h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x50     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xBE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_11:                ; S3 CRTC registers of 112h
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x70     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x30     ; CR54: FIFO M = 6 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_12:                ; S3 CRTC registers of 113h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x90     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x01     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xFE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x38     ; CR54: FIFO M = 7 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_13:                ; S3 CRTC registers of 114h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x90     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x01     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xFE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x38     ; CR54: FIFO M = 7 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_14:                ; S3 CRTC registers of 115h
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0xB0     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x7A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x18     ; CR54: FIFO M = 3 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_15:                ; S3 CRTC registers of 116h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x55     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x46     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x20     ; CR54: FIFO M = 4 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
vesa_cr_16:                ; S3 CRTC registers of 117h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x55     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x46     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x20     ; CR54: FIFO M = 4 with 2 or 4 MB (MODE-137; issue #156)
        db 0xFF
