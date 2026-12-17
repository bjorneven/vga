# Part B, item 2: the mode set and the return to VGA (general rules)

The rules of part B that do not depend on the chip: the DMT and IBM timings of the modes, the mode
of milestones 1-4, the index registers and the return to a standard VGA mode. How the S3 Trio64
family programs a mode (the CRTC extensions, the clocks, the colour modes and the display FIFO) is
in [docs-s3/cleanroom/spec-b-modeset.md](../../s3/cleanroom/spec-b-modeset.md).

Split on 12 December 2026 into the general rules (`cleanroom-facts/common/`) and the S3 ones (`cleanroom-facts/s3/`). Every
rule keeps its ID and its wording, and every open question its number; a number missing here is
in the other file.

## Conventions

- **Format** as [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md): | ID | Rule | Source | Strength | Checked by |.
- **IDs.** `MODE-` followed by a number from 101 on. [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) already uses MODE-1 to
  MODE-13 for the standard mode definitions, and an ID is never reused, so this part starts at
  MODE-101. `MQ-n` are the open questions of this part.
- **Strength.** *must*: the data book says must, never or gives a hard limit, or a standard (DMT, IBM)
  fixes the value; a violation is a FAIL. *should*: the data book recommends it, or it is the choice
  this specification makes among valid ones; a WARN at most. *derived*: a formula of ours resting on
  the data book's description (the display FIFO M); a card run is the final check. *note*: information.
- **Sources.** T32/64 = S3 Trio32/Trio64 data book, March 1995 (section, table or register); rule IDs
  of [`cleanroom-facts/s3/chip-rules.md`](../../s3/chip-rules.md) (PLL-1, CLK-1, T64-MEM-1, ...); DMT = VESA Display Monitor Timing standard
  1.0 rev. 10 (the published timings below are industry figures), extracts
  [`primary-extracts/dmt-640x480-60hz.md`](primary-extracts/dmt-640x480-60hz.md),
  [`dmt-800x600-60hz.md`](primary-extracts/dmt-800x600-60hz.md),
  [`dmt-1024x768-60hz.md`](primary-extracts/dmt-1024x768-60hz.md) and
  [`dmt-1280x1024-60hz.md`](primary-extracts/dmt-1280x1024-60hz.md); IBM = the IBM VGA register values as
  [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) cites them (VGATEST); VGADOC = [`standards/thoegersen/`](../../../standards/thoegersen/) (S3.TXT, VGAREGS.TXT);
  VBE 1.2 = the VESA BIOS Extension 1.2.
- **Checked by.** VALIDATE lines run in the emulator and on the card: 'VBE VESA nnnn' (one line per
  mode; fail bits 10 refresh outside 56-90 Hz, 100 CRTC geometry vs 4F01, 200 data book colour mode and
  clock rules, 400 refresh vs the rate the registers predict, 800 memory mapping rules, 1000 data book
  register rules; WARN 02 DCLK above the data book maximum, 10 interlace, 40 default rate not DMT) and
  'Mode nnh' / 'Mode nnh after xxxx' (the VGA modes, from a clean state and after a VESA mode). S3ROM
  'VBE Mode nnnn' lines (status, measured refresh, line total). Emulator tests of [`src/emu/tests.py`](../../../src/emu/tests.py)
  (t_validate_vbe, t_validate_vga, t_validate_full, t_errors, t_windows, t_t64_patches) with
  `--chip 764`. "not checked" names the test that would.
- **ASCII only**, as every document of the project.

## Terms

- **Pixel clock**: the DMT (or IBM) clock of the timing, in MHz.
- **Timing** of a mode: pixel clock; horizontal active, front porch, sync width, back porch (pixels)
  and sync polarity; vertical active, front porch, sync width, back porch (lines) and polarity. Totals:
  Htotal = sum of the four horizontal values, Vtotal likewise.

## Mode table

The timing (DMT figures):

| Timing | Pixel clock | H active, front porch, sync, back porch (total) | H sync | V active, front porch, sync, back porch (total) | V sync | Line rate | Frame rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 640x480 60 Hz (DMT) | 25.175 MHz | 640, 16, 96, 48 (800) | negative | 480, 10, 2, 33 (525) | negative | 31.47 kHz | 59.94 Hz |

## Mode list and memory

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-101 | In milestones 1-4 the sole settable packed VBE mode is 101h: 640x480x8, pitch 640, 307200 bytes; mode 100h is queryable but not settable (part C Q100). For the later milestones the settable modes are the ones the BIOS lists (part C VBE-10), each with its row of the mode table in "Later milestones"; 100h is then settable when listed | VBE 1.2; decisions Q100, VBE-LATER | must | emu t_errors; VALIDATE 'VBE VESA 0101' |

## Timing

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-104 | Mode 101h has one timing: DMT 640x480 at 60 Hz, total 800x525 (table above). No other refresh rate is selectable | DMT; AGENTS.md hard rules (VESA timings) | must | VALIDATE 'VBE VESA nnnn' WARN 40 (default rate not DMT) and fail 10; S3ROM 'VBE Mode nnnn' (measured refresh within 1.5 Hz, line total 800/1056/1344/1688) |

## Order of the programming

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-143 | This ROM preserves the sequencer, graphics-controller and CRTC index registers as the caller left them (project contract, CONV-9). Before each first access to the attribute controller, establish its index state by reading Input Status 1 (B00-9). No final attribute-controller flip-flop state is specified. | CONV-9/project decision and B00-9 | must | S3ROM 'VBE 4F05 regs, SR index' (4F05) |

## Return to a standard VGA mode (00h-13h)

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-144 | A mode set of 00h-13h (AH=00h, or 4F02 with a VGA mode number) after any packed mode produces exactly the registers, BIOS data and memory of the same mode set from a clean state (B00-22): the standard registers get IBM's values (B00-7) and every S3 register that a packed mode changes is reset to its VGA state (MODE-145 to MODE-149) | [`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) B00-7, B00-22; AGENTS.md (standard modes unchanged) | must | VALIDATE 'Mode nnh after xxxx' (pass 2, every line as in pass 1); VALIDATE 'Mode 03 after all tests vs baseline'; make 764-ref-compare |

## Later milestones (outside milestones 1-4)

| Timing | Pixel clock | H active, front porch, sync, back porch (total) | H sync | V active, front porch, sync, back porch (total) | V sync | Line rate | Frame rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 640x400 70 Hz (IBM) | 25.175 MHz | 640, 16, 96, 48 (800) | negative | 400, 12, 2, 35 (449) | positive | 31.47 kHz | 70.09 Hz |
| 640x480 60 Hz (DMT) | 25.175 MHz | 640, 16, 96, 48 (800) | negative | 480, 10, 2, 33 (525) | negative | 31.47 kHz | 59.94 Hz |
| 800x600 60 Hz (DMT) | 40.000 MHz | 800, 40, 128, 88 (1056) | positive | 600, 1, 4, 23 (628) | positive | 37.88 kHz | 60.32 Hz |
| 1024x768 60 Hz (DMT) | 65.000 MHz | 1024, 24, 136, 160 (1344) | negative | 768, 3, 6, 29 (806) | negative | 48.36 kHz | 60.00 Hz |
| 1280x1024 60 Hz (DMT) | 108.000 MHz | 1280, 48, 112, 248 (1688) | positive | 1024, 1, 3, 38 (1066) | positive | 63.98 kHz | 60.02 Hz |

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| MODE-104 (all modes) | Each offered mode has one timing, the one in the mode table: the DMT 60 Hz timing of its resolution (640x480, 800x600 with line total 1056, 1024x768, 1280x1024), and for 100h the IBM VGA 400-line timing at 70 Hz (25.175 MHz, 800 x 449), as the project's hard rule keeps 70 Hz for 640x400. No other refresh rate is selectable in the first version | DMT (extracts [`dmt-640x480-60hz.md`](primary-extracts/dmt-640x480-60hz.md), [`dmt-800x600-60hz.md`](primary-extracts/dmt-800x600-60hz.md), [`dmt-1024x768-60hz.md`](primary-extracts/dmt-1024x768-60hz.md), [`dmt-1280x1024-60hz.md`](primary-extracts/dmt-1280x1024-60hz.md): pixel clock, totals, porches, sync widths and polarities of the timing table); IBM ([`cleanroom-facts/common/bios-rules.md`](../bios-rules.md) MODE-11: 70 Hz at 400 lines); AGENTS.md hard rules (VESA timings, 70 Hz for 640x400) | must | VALIDATE 'VBE VESA nnnn' WARN 40 (default rate not DMT) and fail 10; S3ROM 'VBE Mode nnnn' (measured refresh within 1.5 Hz, line total 800/1056/1344/1688) |
