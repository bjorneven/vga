# IBM BIOS reference: the display combination code table and AH=1Ah (extract)

Source: IBM "Personal System/2 and Personal Computer BIOS Interface Technical Reference",
April 1987, the owner's copy (an epub text conversion of the scan, provided by the owner on
28 November 2026; OCR digit errors such as "O0H" for 00H corrected here). A scanned copy is at
the Internet Archive:
[archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663](https://archive.org/details/bitsavers_ibmpcps2PSTechnicalReferenceApr87_5816663).
Not in the repository. Kept for bios-rules TAB-22, BDA-18 and B1A01-1 (decision DCC-IBM): it is the
public source of the entry list of the display combination code table.

## The DCC table (Figure 3-21, "Secondary Save Pointer Data Area", pages 3-13 and 3-14)

Verbatim, DWord 2 of the secondary save pointer table:

> Display Combination Code (DCC) Table Pointer. Initialized to ROM DCC table. This value must
> exist. It points to a table described as follows:
> Number of Entries in Table (Byte); DCC Table Version Number (Byte); Maximum Display Type Code
> (Byte); Reserved (Byte)

followed by the entries, as printed (two display type bytes, then the entry number and its
meaning):

| Bytes | Entry | Meaning |
| --- | --- | --- |
| 00,00 | 0 | No Displays |
| 00,01 | 1 | MDPA |
| 00,02 | 2 | CGA |
| 02,01 | 3 | MDPA + CGA |
| 00,04 | 4 | EGA |
| 04,01 | 5 | EGA + MDPA |
| 00,05 | 6 | MEGA |
| 02,05 | 7 | MEGA + CGA |
| 00,06 | 8 | PGC |
| 01,06 | 9 | PGC + MDPA |
| 05,06 | 10 | PGC + MEGA |
| 00,08 | 11 | CVGA |
| 01,08 | 12 | CVGA + MDPA |
| 00,07 | 13 | MVGA |
| 02,07 | 14 | MVGA + CGA |
| 02,06 | 15 | MVGA + PGC |

> Abbreviation Meanings: MDPA = Monochrome Display and Printer Adapter; CGA = Color/Graphics
> Monitor Adapter; EGA = Enhanced Graphics Adapter; MEGA = EGA with monochrome display;
> PGC = Professional Graphics Controller; VGA = Video Graphics Array; MVGA = VGA based with
> monochrome display; CVGA = VGA based with color display

So the table holds 16 entries (0 to 15), and the VGA with a colour display and no second display
is entry 11 (0Bh), printed "00,08". The printed pair is the table's two bytes in the order they
are stored (the alternate display type, then the active one: CVGA + MDPA is "01,08", the active
VGA 08h with the MDPA 01h as alternate). The highest display type code in the list is 08h. The
figure gives the header fields by name only, not the version number.

## AH=1Ah (page 2-39)

Verbatim, for Personal System/2 products:

> (AH) = 1AH - Read/Write Display Combination Code
> (AL) = 00H - Read display combination code. On Return: (AL) = 1AH - Function supported;
> (BL) - Active display code; (BH) - Alternate display code
> (AL) = 01H - Write display combination code; (BL) - Active display code; (BH) - Alternate
> display code. On Return: (AL) = 1AH - Function supported
> Display Codes: 00H - No display; 01H - Monochrome with 5151 (monochrome); 02H - CGA with 5153/4
> (color); 03H - Reserved; 04H - EGA with 5153/4 (color); 05H - EGA with 5151 (monochrome);
> 06H - Professional Graphics System with 5175 (color); 07H - Personal System/2 products except
> Model 30 with analog monochrome; 08H - Personal System/2 products except Model 30 with analog
> color; 09H to 0AH - Reserved; 0BH - Personal System/2 Model 30 video with analog monochrome;
> 0CH - Personal System/2 Model 30 video with analog color; 0DH to FEH - Reserved; -1 - Unknown
> For all others no action is performed.

The book says nothing about a write with a combination that is not in the table.
