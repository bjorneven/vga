# Ferraro Table 9.6: Control Register Initial Values: VGA (extract)

Source: Richard F. Ferraro, "Programmer's Guide to the EGA, VGA, and Super VGA
Cards", 3rd edition (1994, ISBN 0-201-62490-7), section 9.3 "Reading BIOS
Tables from Memory", Table 9.6, printed pages 303-305, from the owner-supplied
full text of 8 November 2026 ([readings.md](../readings.md) row 10; a readable
copy is at the Internet Archive). The book is copyrighted; this extract
reproduces the table for project use, as the other Ferraro citations do. The
prose that introduces the table ends: "All register values are listed in hex."

Verification of the transcription (22 November 2026): the rows were read from
the OCR'd full text and compared cell by cell with page images of pages 303,
304 and 305 supplied by the owner; every cell agrees. The table has 64 rows
(4 general, 5 sequencer, 25 CRTC, 9 graphics controller, 21 attribute
controller) of 15 values, one per mode, in the printed column order 00h-07h,
0Dh-13h. FF is printed where the book gives no value (mode 07h's and mode
0Fh's CRTC columns, general register 3 of 07h and 0Fh).

Values are hex, as printed.

### General Registers

Index 0 is the miscellaneous output register (written at 3C2h), 1 feature control, 2 input
status 0, 3 input status 1 (the names are ours, from Ferraro 10.2).

| Index | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 0D | 0E | 0F | 10 | 11 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 63 | 63 | 63 | 63 | 63 | 63 | 63 | A6 | 63 | 63 | A2 | A3 | E3 | E3 | 63 |
| 1 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 2 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 | 70 |
| 3 | 04 | 04 | 05 | 05 | 04 | 04 | 05 | FF | 04 | 04 | FF | 04 | 04 | 04 | 04 |

### Sequence Registers

| Index | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 0D | 0E | 0F | 10 | 11 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 | 03 |
| 1 | 09 | 09 | 01 | 01 | 09 | 09 | 01 | 00 | 09 | 01 | 01 | 01 | 01 | 01 | 01 |
| 2 | 03 | 03 | 03 | 03 | 03 | 03 | 01 | 03 | 0F | 0F | 0F | 0F | 0F | 0F | 0F |
| 3 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 4 | 02 | 02 | 02 | 02 | 02 | 02 | 06 | 02 | 06 | 06 | 06 | 06 | 06 | 06 | 0E |

### CRTC Registers

| Index | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 0D | 0E | 0F | 10 | 11 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 2D | 2D | 5F | 5F | 2D | 2D | 5F | FF | 2D | 5F | FF | 5F | 5F | 5F | 5F |
| 1 | 27 | 27 | 4F | 4F | 27 | 27 | 4F | FF | 27 | 4F | FF | 4F | 4F | 4F | 4F |
| 2 | 28 | 28 | 50 | 50 | 28 | 28 | 50 | FF | 28 | 50 | FF | 50 | 50 | 50 | 50 |
| 3 | 90 | 90 | 82 | 82 | 90 | 90 | 82 | FF | 90 | 82 | FF | 82 | 82 | 82 | 82 |
| 4 | 2B | 2B | 55 | 55 | 2B | 2B | 54 | FF | 2B | 54 | FF | 54 | 54 | 54 | 24 |
| 5 | A0 | A0 | 81 | 81 | 80 | 80 | 80 | FF | 80 | 80 | FF | 80 | 80 | 80 | 80 |
| 6 | BF | BF | BF | BF | BF | BF | BF | FF | BF | BF | FF | BF | 0B | 0B | BF |
| 7 | 1F | 1F | 1F | 1F | 1F | 1F | 1F | FF | 1F | 1F | FF | 1F | 3E | 3E | 1F |
| 8 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| 9 | C7 | C7 | C7 | C7 | C1 | C1 | C1 | FF | C0 | C0 | FF | 40 | 40 | 40 | 41 |
| A | 06 | 06 | 06 | 06 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| B | 07 | 07 | 07 | 07 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| C | 00 | 00 | 00 | 00 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| D | 00 | 00 | 00 | 00 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| E | 00 | 00 | 00 | 00 | 00 | 00 | 00 | FF | 00 | 00 | FF | 00 | 00 | 00 | 00 |
| F | 31 | 31 | 59 | 59 | 31 | 31 | 59 | FF | 31 | 59 | FF | 59 | 59 | 59 | 31 |
| 10 | 9C | 9C | 9C | 9C | 9C | 9C | 9C | FF | 9C | 9C | FF | 83 | EA | EA | 9C |
| 11 | 8E | 8E | 8E | 8E | 8E | 8E | 8E | FF | 8E | 8E | FF | 85 | 8C | 8C | 8E |
| 12 | 8F | 8F | 8F | 8F | 8F | 8F | 8F | FF | 8F | 8F | FF | 5D | DF | DF | 8F |
| 13 | 14 | 14 | 28 | 28 | 14 | 14 | 28 | FF | 14 | 28 | FF | 28 | 28 | 28 | 28 |
| 14 | 1F | 1F | 1F | 1F | 00 | 00 | 00 | FF | 00 | 00 | FF | 0F | 00 | 00 | 40 |
| 15 | 96 | 96 | 96 | 96 | 96 | 96 | 96 | FF | 96 | 96 | FF | 63 | E7 | E7 | 96 |
| 16 | B9 | B9 | B9 | B9 | B9 | B9 | B9 | FF | B9 | B9 | FF | BA | 04 | 04 | B9 |
| 17 | A3 | A3 | A3 | A3 | A2 | A2 | C2 | FF | E3 | E3 | FF | E3 | C3 | E3 | A3 |
| 18 | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF |

### Graphics Controller Registers

| Index | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 0D | 0E | 0F | 10 | 11 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 1 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 2 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 3 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 4 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 5 | 10 | 10 | 10 | 10 | 30 | 30 | 00 | 10 | 10 | 00 | 00 | 10 | 00 | 00 | 40 |
| 6 | 0E | 0E | 0E | 0E | 0F | 0F | 0D | 0A | 05 | 05 | 05 | 05 | 05 | 05 | 05 |
| 7 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 0F | 05 | 00 | 05 | 0F | 0F |
| 8 | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF | FF |

### Attribute Controller Registers

| Index | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 0D | 0E | 0F | 10 | 11 | 12 | 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 1 | 01 | 01 | 01 | 01 | 13 | 13 | 17 | 08 | 01 | 01 | 08 | 01 | 3F | 01 | 01 |
| 2 | 02 | 02 | 02 | 02 | 15 | 15 | 17 | 08 | 02 | 02 | 00 | 02 | 3F | 02 | 02 |
| 3 | 03 | 03 | 03 | 03 | 17 | 17 | 17 | 08 | 03 | 03 | 00 | 03 | 3F | 03 | 03 |
| 4 | 04 | 04 | 04 | 04 | 02 | 02 | 17 | 08 | 04 | 04 | 18 | 04 | 3F | 04 | 04 |
| 5 | 05 | 05 | 05 | 05 | 04 | 04 | 17 | 08 | 05 | 05 | 18 | 05 | 3F | 05 | 05 |
| 6 | 06 | 06 | 06 | 06 | 06 | 06 | 17 | 08 | 06 | 06 | 00 | 14 | 3F | 14 | 06 |
| 7 | 07 | 07 | 07 | 07 | 07 | 07 | 17 | 08 | 07 | 07 | 00 | 07 | 3F | 07 | 07 |
| 8 | 10 | 10 | 10 | 10 | 10 | 10 | 17 | 10 | 10 | 10 | 00 | 38 | 3F | 38 | 08 |
| 9 | 11 | 11 | 11 | 11 | 11 | 11 | 17 | 18 | 11 | 11 | 08 | 39 | 3F | 39 | 09 |
| A | 12 | 12 | 12 | 12 | 12 | 12 | 17 | 18 | 12 | 12 | 00 | 3A | 3F | 3A | 0A |
| B | 13 | 13 | 13 | 13 | 13 | 13 | 17 | 18 | 13 | 13 | 00 | 3B | 3F | 3B | 0B |
| C | 14 | 14 | 14 | 14 | 14 | 14 | 17 | 18 | 14 | 14 | 00 | 3C | 3F | 3C | 0C |
| D | 15 | 15 | 15 | 15 | 15 | 15 | 17 | 18 | 15 | 15 | 18 | 3D | 3F | 3D | 0D |
| E | 16 | 16 | 16 | 16 | 16 | 16 | 17 | 18 | 16 | 16 | 00 | 3E | 3F | 3E | 0E |
| F | 17 | 17 | 17 | 17 | 17 | 17 | 17 | 18 | 17 | 17 | 00 | 3F | 3F | 3F | 0F |
| 10 | 08 | 08 | 08 | 08 | 01 | 01 | 01 | 0E | 01 | 01 | 0B | 01 | 01 | 01 | 41 |
| 11 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 12 | 0F | 0F | 0F | 0F | 03 | 03 | 01 | 0F | 0F | 0F | 05 | 0F | 0F | 0F | 0F |
| 13 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |
| 14 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 | 00 |

## What the table shows, and where it differs (notes, not the book's)

- The text-mode columns 00h-03h are the 200-line forms: MISC 63h, CR09 = C7h
  (8-line cell, double scan), SR01 = 09h/01h (8-dot), AR10 = 08h, and the CGA
  palette in AR00-0Fh (06h, 10h-17h). The 350- and 400-line text forms a VGA
  BIOS sets by default are not in the table.
- Mode 07h's column gives MISC A6h and the sequencer, graphics and attribute
  registers, but no CRTC values.
- Checked against the clean ROM's parameter table (src/rom/vgaparm.inc) on
  22 November 2026: every sequencer, graphics and attribute value and MISC
  agree for modes 00h-06h, 0Eh, 0Fh, 12h and 13h. They differ in GR05 of
  modes 0Dh and 10h (table: 10h, which selects odd/even in a planar mode;
  vgaparm.inc: 00h), GR07 of mode 11h (table: 05h; vgaparm.inc: 00h) and AR13
  of mode 07h (table: 00h; vgaparm.inc: 08h, T32/64 AR13) (src/rom/vgaparm.py
  OVERRIDES, NINE_DOT_PAN). The question which values are IBM's is open
  ([return/dirty-side-questions.md](../../../../return/dirty-side-questions.md), Q-2026-11-22-2).
