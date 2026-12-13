; vbe/vesaparm.inc - the VESA modes of this ROM (VBE12 4): the mode list, one row per mode, the
; ModeInfoBlock heads, the parameter table entries and the S3 register lists. Written by
; src/rom/vesaparm.py from DMT and IBM timings by spec B's rules (its header says which rule
; gives which value); do not edit: change the script and run it again.
; Layer: mixed (the S3 register lists go to the family in the move into layers)
;
; A row (VM_*, modes.inc): bytes 0-7 a std_modes row (TM_*), then the VESA number, the
; ModeInfoBlock head, the parameter table entry, the CRTC and sequencer lists, and the bytes
; of one image (all planes; 0 in a text mode, whose pages are in the head).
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

; The list ends in FFFFh (VBE-25), and a second FFFFh follows at once (VBE-132, decision DRV-LIST): the
; Windows 98 SE S3 Trio32/64 display driver copies 200 bytes from VideoModePtr and takes the words
; between the first and the second FFFFh as its mode list (issue #367).
vesa_mode_list:
        dw 0x0100, 0x0101, 0x0102, 0x0103, 0x0104, 0x0105, 0x0107, 0x0108, 0x0109, 0x010A, 0x010B, 0x010C, 0x010D, 0x010E, 0x010F, 0x0110, 0x0111, 0x0112, 0x0113, 0x0114, 0x0115, 0x0116, 0x0117, VBE_LIST_END, VBE_LIST_END

vesa_modes:
        db 0x41, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL256 | ST_400 | ST_PAGES1
        dw 0x0100, vesa_info_0, vesa_parms_0, vesa_cr_0, vesa_sr_0
        dd 256000
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (issue #156)
        db 0x40, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL256 | ST_480 | ST_PAGES1
        dw 0x0101, vesa_info_1, vesa_parms_1, vesa_cr_0, vesa_sr_0
        dd 307200
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (issue #156)
        db 0x6A, 0, 0, 0, 0x1E, 0x3F, TM_PLANAR | TM_VESA | TM_OUTPUT, ST_COL16 | ST_480 | ST_PAGES1
        dw 0x0102, vesa_info_2, vesa_parms_2, vesa_cr_1, vesa_sr_1
        dd 240000
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x4B, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL256 | ST_480 | ST_PAGES1
        dw 0x0103, vesa_info_3, vesa_parms_3, vesa_cr_2, vesa_sr_2
        dd 480000
        db 0x38                 ; CR54 with 1 MB: FIFO M = 7 (issue #156)
        db 0x43, 0, 0, 0, 0x1E, 0x3F, TM_PLANAR | TM_VESA, ST_COL16 | ST_480 | ST_PAGES1
        dw 0x0104, vesa_info_4, vesa_parms_4, vesa_cr_1, vesa_sr_3
        dd 393216
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x44, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL256 | ST_480 | ST_PAGES1
        dw 0x0105, vesa_info_5, vesa_parms_5, vesa_cr_3, vesa_sr_4
        dd 786432
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (issue #156)
        db 0x45, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL256 | ST_480 | ST_PAGES1
        dw 0x0107, vesa_info_6, vesa_parms_6, vesa_cr_4, vesa_sr_5
        dd 1310720
        db 0x28                 ; CR54 with 1 MB: FIFO M = 5 (issue #156)
        db 0x46, 0, 0, 0, 0x29, 0x30, TM_VESA, ST_COL16 | ST_480 | ST_PAGES2
        dw 0x0108, vesa_info_7, vesa_parms_7, vesa_cr_5, vesa_sr_6
        dd 0
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x47, 0, 0, 0, 0x29, 0x30, TM_VESA, ST_COL16 | ST_400 | ST_PAGES4
        dw 0x0109, vesa_info_8, vesa_parms_8, vesa_cr_5, vesa_sr_7
        dd 0
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x48, 0, 0, 0, 0x29, 0x30, TM_VESA, ST_COL16 | ST_350 | ST_PAGES2
        dw 0x010A, vesa_info_9, vesa_parms_9, vesa_cr_5, vesa_sr_7
        dd 0
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x56, 0, 0, 0, 0x29, 0x30, TM_VESA, ST_COL16 | ST_400 | ST_PAGES2
        dw 0x010B, vesa_info_10, vesa_parms_10, vesa_cr_5, vesa_sr_7
        dd 0
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x4A, 0, 0, 0, 0x29, 0x30, TM_VESA, ST_COL16 | ST_480 | ST_PAGES2
        dw 0x010C, vesa_info_11, vesa_parms_11, vesa_cr_5, vesa_sr_7
        dd 0
        db 0xF8                 ; CR54 with 1 MB: FIFO M = 31 (issue #156)
        db 0x42, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL32K | ST_400 | ST_PAGES1
        dw 0x010D, vesa_info_12, vesa_parms_12, vesa_cr_6, vesa_sr_8
        dd 128000
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (issue #156)
        db 0x4C, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_400 | ST_PAGES1
        dw 0x010E, vesa_info_13, vesa_parms_12, vesa_cr_7, vesa_sr_8
        dd 128000
        db 0x68                 ; CR54 with 1 MB: FIFO M = 13 (issue #156)
        db 0x4D, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_400 | ST_PAGES1
        dw 0x010F, vesa_info_14, vesa_parms_13, vesa_cr_8, vesa_sr_8
        dd 256000
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (issue #156)
        db 0x4E, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL32K | ST_480 | ST_PAGES1
        dw 0x0110, vesa_info_15, vesa_parms_14, vesa_cr_9, vesa_sr_0
        dd 614400
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (issue #156)
        db 0x4F, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_480 | ST_PAGES1
        dw 0x0111, vesa_info_16, vesa_parms_14, vesa_cr_10, vesa_sr_0
        dd 614400
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (issue #156)
        db 0x50, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_480 | ST_PAGES1
        dw 0x0112, vesa_info_17, vesa_parms_15, vesa_cr_11, vesa_sr_0
        dd 1228800
        db 0x30                 ; CR54 with 1 MB: FIFO M = 6 (issue #156)
        db 0x51, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL32K | ST_480 | ST_PAGES1
        dw 0x0113, vesa_info_18, vesa_parms_16, vesa_cr_12, vesa_sr_2
        dd 960000
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (issue #156)
        db 0x52, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_480 | ST_PAGES1
        dw 0x0114, vesa_info_19, vesa_parms_16, vesa_cr_13, vesa_sr_2
        dd 960000
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (issue #156)
        db 0x53, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_480 | ST_PAGES1
        dw 0x0115, vesa_info_20, vesa_parms_17, vesa_cr_14, vesa_sr_2
        dd 1920000
        db 0x18                 ; CR54 with 1 MB: FIFO M = 3 (issue #156)
        db 0x54, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_COL32K | ST_480 | ST_PAGES1
        dw 0x0116, vesa_info_21, vesa_parms_18, vesa_cr_15, vesa_sr_4
        dd 1572864
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (issue #156)
        db 0x55, 0, 0, 0, 0x1E, 0x3F, TM_256 | TM_VESA | TM_BANKED, ST_MONO | ST_480 | ST_PAGES1
        dw 0x0117, vesa_info_22, vesa_parms_18, vesa_cr_16, vesa_sr_4
        dd 1572864
        db 0x20                 ; CR54 with 1 MB: FIFO M = 4 (issue #156)
VESA_MODES equ ($ - vesa_modes) / VM_ROW
%if ($ - vesa_modes) % VM_ROW
%error "vesa_modes: rows of VM_ROW bytes"
%endif
vesa_info_0:                ; ModeInfoBlock 00h-27h of 100h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 640, 640, 400
        db 8, 16, 1, 8, 1, 0x04, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_0:                ; parameter table entry of 100h
        db 0x50,0x18,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0x6F,0x5F,0x4F,0x50,0x82,0x52,0x9E
        db 0xBF,0x1F,0x00,0x40,0x00,0x00,0x00,0x00,0x00,0x00,0x9C,0x8E,0x8F,0x50,0x00,0x8F
        db 0xBF,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_0:                ; S3 CRTC registers of 100h, 101h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x40     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_sr_0:                ; S3 sequencer registers of 100h, 101h, 110h, 111h, 112h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x61     ; SR12: N = 1, R = 3 (MODE-119)
        db 0x13, 0xFF, 0x28     ; SR13: M = 40
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_1:                ; ModeInfoBlock 00h-27h of 101h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 640, 640, 480
        db 8, 16, 1, 8, 1, 0x04, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_1:                ; parameter table entry of 101h
        db 0x50,0x1D,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0xEF,0x5F,0x4F,0x50,0x82,0x52,0x9E
        db 0x0B,0x3E,0x00,0x40,0x00,0x00,0x00,0x00,0x00,0x00,0xEA,0x8C,0xDF,0x50,0x00,0xDF
        db 0x0B,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_info_2:                ; ModeInfoBlock 00h-27h of 102h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 100, 800, 600
        db 8, 16, 4, 4, 1, 0x03, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_2:                ; parameter table entry of 102h
        db 0x64,0x24,0x10,0x00,0x00,0x01,0x0F,0x00,0x06,0x2F,0x7F,0x63,0x64,0x82,0x69,0x19
        db 0x72,0xF0,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x59,0x8D,0x57,0x32,0x00,0x57
        db 0x72,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x01,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x05,0x0F,0xFF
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
vesa_info_3:                ; ModeInfoBlock 00h-27h of 103h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 800, 800, 600
        db 8, 16, 1, 8, 1, 0x04, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_3:                ; parameter table entry of 103h
        db 0x64,0x24,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0x2F,0x7F,0x63,0x64,0x82,0x69,0x19
        db 0x72,0xF0,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x59,0x8D,0x57,0x64,0x00,0x57
        db 0x72,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_2:                ; S3 CRTC registers of 103h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x80     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x7A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x80     ; CR54: FIFO M = 16 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_sr_2:                ; S3 sequencer registers of 103h, 113h, 114h, 115h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x36     ; SR13: M = 54
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_4:                ; ModeInfoBlock 00h-27h of 104h
        dw 0x001B
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 128, 1024, 768
        db 8, 16, 4, 4, 1, 0x03, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_4:                ; parameter table entry of 104h
        db 0x80,0x2F,0x10,0x00,0x00,0x01,0x0F,0x00,0x06,0xEF,0xA3,0x7F,0x80,0x86,0x83,0x94
        db 0x24,0xF5,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x03,0x89,0xFF,0x40,0x00,0xFF
        db 0x24,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x01,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x05,0x0F,0xFF
vesa_sr_3:                ; S3 sequencer registers of 104h
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x59     ; SR13: M = 89
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_5:                ; ModeInfoBlock 00h-27h of 105h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1024, 1024, 768
        db 8, 16, 1, 8, 1, 0x04, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_5:                ; parameter table entry of 105h
        db 0x80,0x2F,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0xEF,0xA3,0x7F,0x80,0x86,0x83,0x94
        db 0x24,0xF5,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x03,0x89,0xFF,0x80,0x00,0xFF
        db 0x24,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_3:                ; S3 CRTC registers of 105h
        db 0x67, 0xFF, 0x00     ; CR67: colour mode 0 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x00     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x9E     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x48     ; CR54: FIFO M = 9 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_sr_4:                ; S3 sequencer registers of 105h, 116h, 117h
        db 0x15, 0x51, 0x02     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 0 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x43     ; SR12: N = 3, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x59     ; SR13: M = 89
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_6:                ; ModeInfoBlock 00h-27h of 107h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1280, 1280, 1024
        db 8, 16, 1, 8, 1, 0x04, 0, 0, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_6:                ; parameter table entry of 107h
        db 0xA0,0x3F,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0x2F,0xCE,0x9F,0xA0,0x91,0xA6,0x14
        db 0x28,0x5A,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x01,0x84,0xFF,0xA0,0x00,0xFF
        db 0x28,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_4:                ; S3 CRTC registers of 107h
        db 0x67, 0xFF, 0x10     ; CR67: colour mode 1 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0xC0     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x51     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xC9     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x15     ; CR3A: 8-bit path, 1 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x28     ; CR54: FIFO M = 5 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_sr_5:                ; S3 sequencer registers of 107h
        db 0x15, 0x51, 0x12     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 1 (MODE-121, MODE-122, CLK-7)
        db 0x18, 0x80, 0x80     ; SR18 bit 7: clock doubling, colour mode 8 (CLK-3)
        db 0x12, 0xFF, 0x25     ; SR12: N = 5, R = 1 (MODE-119)
        db 0x13, 0xFF, 0x68     ; SR13: M = 104
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_7:                ; ModeInfoBlock 00h-27h of 108h
        dw 0x000F
        db 0x06, 0x00
        dw 32, 32
        dw 0xB800, 0x0000
        dw 0, 0
        dw 160, 80, 60
        db 8, 8, 1, 4, 1, 0x00, 0, 2, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_7:                ; parameter table entry of 108h
        db 0x50,0x3B,0x08,0x00,0x26,0x01,0x03,0x00,0x02,0xE3,0x5F,0x4F,0x50,0x82,0x52,0x9E
        db 0x0B,0x3E,0x00,0x47,0x06,0x07,0x00,0x00,0x00,0x00,0xEA,0x8C,0xDF,0x28,0x1F,0xDF
        db 0x0B,0xA3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x08,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x10,0x0E,0x00,0xFF
vesa_cr_5:                ; S3 CRTC registers of 108h, 109h, 10Ah, 10Bh, 10Ch
        db 0xFF
vesa_sr_6:                ; S3 sequencer registers of 108h
        db 0xFF
vesa_info_8:                ; ModeInfoBlock 00h-27h of 109h
        dw 0x000F
        db 0x06, 0x00
        dw 32, 32
        dw 0xB800, 0x0000
        dw 0, 0
        dw 264, 132, 25
        db 8, 16, 1, 4, 1, 0x00, 0, 3, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_8:                ; parameter table entry of 109h
        db 0x84,0x18,0x10,0x00,0x1A,0x01,0x03,0x00,0x02,0x6F,0x96,0x83,0x84,0x99,0x87,0x13
        db 0xBF,0x1F,0x00,0x4F,0x0D,0x0E,0x00,0x00,0x00,0x00,0x9C,0x8E,0x8F,0x42,0x1F,0x8F
        db 0xBF,0xA3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x08,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x10,0x0E,0x00,0xFF
vesa_sr_7:                ; S3 sequencer registers of 109h, 10Ah, 10Bh, 10Ch
        db 0x12, 0xFF, 0x41     ; SR12: N = 1, R = 2 (MODE-119)
        db 0x13, 0xFF, 0x1F     ; SR13: M = 31
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_9:                ; ModeInfoBlock 00h-27h of 10Ah
        dw 0x000F
        db 0x06, 0x00
        dw 32, 32
        dw 0xB800, 0x0000
        dw 0, 0
        dw 264, 132, 43
        db 8, 8, 1, 4, 1, 0x00, 0, 1, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_9:                ; parameter table entry of 10Ah
        db 0x84,0x2A,0x08,0x00,0x2D,0x01,0x03,0x00,0x02,0xAF,0x96,0x83,0x84,0x99,0x87,0x13
        db 0xBF,0x1F,0x00,0x47,0x06,0x07,0x00,0x00,0x00,0x00,0x83,0x85,0x5D,0x42,0x1F,0x5D
        db 0xBF,0xA3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x08,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x10,0x0E,0x00,0xFF
vesa_info_10:                ; ModeInfoBlock 00h-27h of 10Bh
        dw 0x000F
        db 0x06, 0x00
        dw 32, 32
        dw 0xB800, 0x0000
        dw 0, 0
        dw 264, 132, 50
        db 8, 8, 1, 4, 1, 0x00, 0, 1, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_10:                ; parameter table entry of 10Bh
        db 0x84,0x31,0x08,0x00,0x34,0x01,0x03,0x00,0x02,0x6F,0x96,0x83,0x84,0x99,0x87,0x13
        db 0xBF,0x1F,0x00,0x47,0x06,0x07,0x00,0x00,0x00,0x00,0x9C,0x8E,0x8F,0x42,0x1F,0x8F
        db 0xBF,0xA3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x08,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x10,0x0E,0x00,0xFF
vesa_info_11:                ; ModeInfoBlock 00h-27h of 10Ch
        dw 0x000F
        db 0x06, 0x00
        dw 32, 32
        dw 0xB800, 0x0000
        dw 0, 0
        dw 264, 132, 60
        db 8, 8, 1, 4, 1, 0x00, 0, 1, 1
        db 0, 0, 0, 0, 0, 0, 0, 0, 0
vesa_parms_11:                ; parameter table entry of 10Ch
        db 0x84,0x3B,0x08,0x00,0x3E,0x01,0x03,0x00,0x02,0xEF,0x96,0x83,0x84,0x99,0x87,0x13
        db 0x0B,0x3E,0x00,0x47,0x06,0x07,0x00,0x00,0x00,0x00,0xEA,0x8C,0xDF,0x42,0x1F,0xDF
        db 0x0B,0xA3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x14,0x07,0x38,0x39,0x3A,0x3B,0x3C
        db 0x3D,0x3E,0x3F,0x08,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x10,0x0E,0x00,0xFF
vesa_info_12:                ; ModeInfoBlock 00h-27h of 10Dh
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 640, 320, 200
        db 8, 8, 1, 15, 1, 0x06, 0, 0, 1
        db 5, 10, 5, 5, 5, 0, 1, 15, 0
vesa_parms_12:                ; parameter table entry of 10Dh, 10Eh
        db 0x28,0x18,0x08,0x00,0x00,0x01,0x0F,0x00,0x0E,0x6F,0x5F,0x4F,0x50,0x82,0x52,0x9E
        db 0xBF,0x1F,0x00,0xC0,0x00,0x00,0x00,0x00,0x00,0x00,0x9C,0x8E,0x8F,0x50,0x00,0x8F
        db 0xBF,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_6:                ; S3 CRTC registers of 10Dh
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_sr_8:                ; S3 sequencer registers of 10Dh, 10Eh, 10Fh
        db 0x15, 0x51, 0x12     ; SR15: bits 6, 0 = 0, bit 1 = 1, bit 4 = 1 (MODE-121, MODE-122, CLK-7)
        db 0x12, 0xFF, 0x61     ; SR12: N = 1, R = 3 (MODE-119)
        db 0x13, 0xFF, 0x28     ; SR13: M = 40
        db 0x15, 0x00, 0x20     ; load at once: SR15 bit 5 = 1 ...
        db 0x15, 0x20, 0x00     ; ... and 0 again, never left 1 (MODE-121, REG-1)
        db 0xFF
vesa_info_13:                ; ModeInfoBlock 00h-27h of 10Eh
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 640, 320, 200
        db 8, 8, 1, 16, 1, 0x06, 0, 0, 1
        db 5, 11, 6, 5, 5, 0, 0, 0, 0
vesa_cr_7:                ; S3 CRTC registers of 10Eh
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0xD8     ; CR54: FIFO M = 27 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_14:                ; ModeInfoBlock 00h-27h of 10Fh
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1280, 320, 200
        db 8, 8, 1, 32, 1, 0x06, 0, 0, 1
        db 8, 16, 8, 8, 8, 0, 8, 24, 0
vesa_parms_13:                ; parameter table entry of 10Fh
        db 0x28,0x18,0x08,0x00,0x00,0x01,0x0F,0x00,0x0E,0x6F,0x2D,0x27,0x28,0x90,0x29,0x8F
        db 0xBF,0x1F,0x00,0xC0,0x00,0x00,0x00,0x00,0x00,0x00,0x9C,0x8E,0x8F,0xA0,0x00,0x8F
        db 0xBF,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_8:                ; S3 CRTC registers of 10Fh
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x30     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x2C     ; CR3B: FIFO fetch start, CR02 + 4, not CR00 - 5 (issue #165)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_15:                ; ModeInfoBlock 00h-27h of 110h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1280, 640, 480
        db 8, 16, 1, 15, 1, 0x06, 0, 0, 1
        db 5, 10, 5, 5, 5, 0, 1, 15, 0
vesa_parms_14:                ; parameter table entry of 110h, 111h
        db 0x50,0x1D,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0xEF,0xC3,0x9F,0xA0,0x86,0xA4,0x1C
        db 0x0B,0x3E,0x00,0x40,0x00,0x00,0x00,0x00,0x00,0x00,0xEA,0x8C,0xDF,0xA0,0x00,0xDF
        db 0x0B,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_9:                ; S3 CRTC registers of 110h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x50     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xBE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_16:                ; ModeInfoBlock 00h-27h of 111h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1280, 640, 480
        db 8, 16, 1, 16, 1, 0x06, 0, 0, 1
        db 5, 11, 6, 5, 5, 0, 0, 0, 0
vesa_cr_10:                ; S3 CRTC registers of 111h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x50     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xBE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x68     ; CR54: FIFO M = 13 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_17:                ; ModeInfoBlock 00h-27h of 112h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 2560, 640, 480
        db 8, 16, 1, 32, 1, 0x06, 0, 0, 1
        db 8, 16, 8, 8, 8, 0, 8, 24, 0
vesa_parms_15:                ; parameter table entry of 112h
        db 0x50,0x1D,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0xEF,0x5F,0x4F,0x50,0x82,0x52,0x9E
        db 0x0B,0x3E,0x00,0x40,0x00,0x00,0x00,0x00,0x00,0x00,0xEA,0x8C,0xDF,0x40,0x00,0xDF
        db 0x0B,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_11:                ; S3 CRTC registers of 112h
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x70     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x5A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x17     ; CR3A: 8-bit path, 3 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x30     ; CR54: FIFO M = 6 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_18:                ; ModeInfoBlock 00h-27h of 113h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1600, 800, 600
        db 8, 16, 1, 15, 1, 0x06, 0, 0, 1
        db 5, 10, 5, 5, 5, 0, 1, 15, 0
vesa_parms_16:                ; parameter table entry of 113h, 114h
        db 0x64,0x24,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0x2F,0x03,0xC7,0xC8,0x86,0xD2,0x12
        db 0x72,0xF0,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x59,0x8D,0x57,0xC8,0x00,0x57
        db 0x72,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_12:                ; S3 CRTC registers of 113h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x90     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x01     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xFE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x38     ; CR54: FIFO M = 7 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_19:                ; ModeInfoBlock 00h-27h of 114h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 1600, 800, 600
        db 8, 16, 1, 16, 1, 0x06, 0, 0, 1
        db 5, 11, 6, 5, 5, 0, 0, 0, 0
vesa_cr_13:                ; S3 CRTC registers of 114h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x00     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x90     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x01     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0xFE     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x38     ; CR54: FIFO M = 7 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_20:                ; ModeInfoBlock 00h-27h of 115h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 3200, 800, 600
        db 8, 16, 1, 32, 1, 0x06, 0, 0, 1
        db 8, 16, 8, 8, 8, 0, 8, 24, 0
vesa_parms_17:                ; parameter table entry of 115h
        db 0x64,0x24,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0x2F,0x7F,0x63,0x64,0x82,0x69,0x19
        db 0x72,0xF0,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x59,0x8D,0x57,0x90,0x00,0x57
        db 0x72,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_14:                ; S3 CRTC registers of 115h
        db 0x67, 0xFF, 0xD0     ; CR67: colour mode 13 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0xB0     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x00     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x7A     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x18     ; CR54: FIFO M = 3 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_21:                ; ModeInfoBlock 00h-27h of 116h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 2048, 1024, 768
        db 8, 16, 1, 15, 1, 0x06, 0, 0, 1
        db 5, 10, 5, 5, 5, 0, 1, 15, 0
vesa_parms_18:                ; parameter table entry of 116h, 117h
        db 0x80,0x2F,0x10,0x00,0x00,0x01,0x0F,0x00,0x0E,0xEF,0x4B,0xFF,0x00,0x80,0x06,0x06
        db 0x24,0xF5,0x00,0x60,0x00,0x00,0x00,0x00,0x00,0x00,0x03,0x89,0xFF,0x00,0x00,0xFF
        db 0x24,0xE3,0xFF,0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B,0x0C
        db 0x0D,0x0E,0x0F,0x41,0x00,0x0F,0x00,0x00,0x00,0x00,0x00,0x00,0x40,0x05,0x0F,0xFF
vesa_cr_15:                ; S3 CRTC registers of 116h
        db 0x67, 0xFF, 0x30     ; CR67: colour mode 3 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x55     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x46     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x20     ; CR54: FIFO M = 4 with 2 or 4 MB (issue #156)
        db 0xFF
vesa_info_22:                ; ModeInfoBlock 00h-27h of 117h
        dw 0x001F
        db 0x07, 0x00
        dw 64, 64
        dw 0xA000, 0x0000
        dw vbe_window_far, ROMSEG
        dw 2048, 1024, 768
        db 8, 16, 1, 16, 1, 0x06, 0, 0, 1
        db 5, 11, 6, 5, 5, 0, 0, 0, 0
vesa_cr_16:                ; S3 CRTC registers of 117h
        db 0x67, 0xFF, 0x50     ; CR67: colour mode 5 (MODE-124, T32/64 table 8-1)
        db 0x51, 0xFF, 0x10     ; CR51: pitch bits 9-8, display start and bank 0 (MODE-125, MODE-128)
        db 0x50, 0xFF, 0x10     ; CR50: engine width and pixel length (MODE-126)
        db 0x5D, 0xFF, 0x55     ; CR5D: horizontal bits 8 (MODE-111, MODE-118)
        db 0x5E, 0xFF, 0x40     ; CR5E: vertical bits 10 (MODE-115, MODE-116)
        db 0x3B, 0xFF, 0x46     ; CR3B: FIFO fetch start, CR00 - 5 (MODE-134)
        db 0x3A, 0xBF, 0x16     ; CR3A: 8-bit path, 2 refreshes a line (MODE-130)
        db 0x54, 0xFF, 0x20     ; CR54: FIFO M = 4 with 2 or 4 MB (issue #156)
        db 0xFF
