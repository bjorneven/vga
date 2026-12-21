; s3-trio64/hooks.inc - the S3 Trio64 family's own capabilities and values: what differs between
; its chips, set by each profile (764.inc, 765.inc) and tested only by the family's code.
; Layer: S3 Trio64 family
;
; Capabilities (0 or 1; the family's code tests them with %if HAS_x, never %ifdef):
;   HAS_DDC_SERIAL   the DDC lines through the serial port MMFF20 (V+ 12.6, MMFF20; reached through
;                    V+ 15.3.1; vga/vbe/ddc.inc)
;   HAS_3C3_WAKE     3C3h = 01h after the unlock, whatever the chip answered (POST-46)
;   HAS_EDO1         CR36 bits 3-2 = 00b is 1-cycle EDO (POST-47)
;   HAS_4MB_EDO      4 MB tried with EDO memory too (POST-48)
;   HAS_STREAMS      the streams FIFO MM81EC = 00003000h (its power-on value) written once at
;                    POST, and in no mode set (POST-49, MODE-153; decision VP-FIFO-5, issue #372)
;   HAS_FIFO_M_MCLK  the display FIFO M in MCLKs, one value in every mode (MODE-153; vesaparm.py)
;   HAS_FC_LPB       SRD bits 1-0 = 11b after POST: the LPB feature connector on (V+ 12.5, SRD;
;                    POST-36e's Trio64V+ exception, decision SRD-LPB, issue #504)
;   HAS_CR66_ENH     a VGA mode set clears CR66 bit 0 (EN ENH) as well as 4AE8h bit 0 (MODE-163,
;                    VP-REG-1; s3-trio64/mode/s3regs.inc load_engine)
; Values:
;   CHIP_CR30, CHIP_CR2E, CHIP_CR2F_MASK, CHIP_CR2F_BITS   the chip's IDs (ext_chip_match)
;   VGA_CR54         CR54 in the VGA modes (s3-trio64/mode/s3regs.inc)

CAPABILITY HAS_DDC_SERIAL
CAPABILITY HAS_3C3_WAKE
CAPABILITY HAS_EDO1
CAPABILITY HAS_4MB_EDO
CAPABILITY HAS_STREAMS
CAPABILITY HAS_FIFO_M_MCLK
CAPABILITY HAS_FC_LPB
CAPABILITY HAS_CR66_ENH
VALUE CHIP_CR30
VALUE CHIP_CR2E
VALUE CHIP_CR2F_MASK
VALUE CHIP_CR2F_BITS
VALUE VGA_CR54
