# Part A: chip start-up at POST, conventions, and the option ROM (Trio64, 86C764X)

Behavior specification for the milestone 1-4 clean-room Trio64 BIOS, written from scratch. This part specifies POST, caller conventions and the option ROM for the ExpertColor DSP-3364P. Public hardware requirements and explicit project choices are distinguished below.

The target card is the ExpertColor DSP-3364P: S3 86C764X (Trio64, PCI 5333:8811), 2 MB fast page
memory, 64 KB EEPROM of which the board maps the upper half. The ROM must also work with 1 MB and
4 MB Trio64 boards and with EDO memory (1 or 2 MB).

Written 1 November 2026. Part B (the S3 mode set and the return to the VGA modes) and part C (VBE 1.2)
are separate parts of this specification; where a rule here depends on them it says so.
For milestone 7 the section "The Trio64V+ (86C765): milestone 7" gives the rules on a Trio64V+.

The rules of this part that do not depend on the chip (the BIOS data area and the vectors at POST,
the conventions every INT 10h call keeps, the PCI option ROM image) are in
[docs/cleanroom/spec-a-post.md](../../common/cleanroom/spec-a-post.md).

Split on 12 December 2026 into the general rules (`fact-base/common/`) and the S3 ones (`fact-base/s3/`). Every
rule keeps its ID and its wording, and every open question its number; a number missing here is
in the other file.

## Conventions

- **Terms.** *S3 registers*: CR2D-CR6C, SR08-SR18 and the enhanced command registers (x2E8h ports).
  *Locked*: SR08 holds no unlock key (00h), CR38 and CR39 hold no key (00h), CR40 bit 0 = 0, the
  power-on state (T32/64 section 15, 16: "read/write protected at power-up"). *Found*: the value a
  register or index held when the INT 10h call was entered. *The card*: the DSP-3364P. *Mode set*:
  INT 10h AH=00h or AX=4F02h.
- A register this part does not name is left to parts B and C; where both name one, the mode set
  rule of part B decides the value it has after a mode set, and this part decides only what POST must
  have done before.

## Identification, wake-up and register access

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-1 | The system BIOS calls the ROM's initialisation entry (offset 0003h) with a far call and AX = the card's PCI address (AH = bus, AL = device number in bits 7-3 and function in bits 2-0). POST takes the card's configuration space from AX and reads vendor 5333h and device 8811h at configuration offsets 00h and 02h there; it does not scan the bus for other devices. If AX does not address a 5333h:8811h device, POST still initialises the VGA part but treats the PCI base as unknown (CR59/CR5A left as found) | PCI 2.3 6.3.3.1; T32/64 19 (Vendor ID, Device ID); VGADOC PCI.TXT (INT 1Ah B109h, B10Ah); Project initialization policy (the invalid-address fallback); strength by owner decision POST-SHOULD (`decisions-milestones-1-4.md`) | should | not checked: the emulator's POST stub (`Machine.post`) passes no AX; a test that calls the entry with AX = 0048h (bus 0, device 9, the model's PCI BIOS address) and logs the configuration reads would check it |
| POST-2 | Wake-up before any other access to the chip: write 10h to 46E8h (setup mode), 01h to 102h (the chip responds: power-on value of 102h is 00h, "does not respond"), 08h to 46E8h (address decoders on, operational mode). With CR65 bit 2 = 1 the setup port is 3C3h instead of 46E8h (see open question 3) | T32/64 11.1 (wake-up program), 14.6 (102h, 46E8h), CR65 bit 2 | must | not checked: an emulator test that logs the port writes of POST before the first 3C4h/3D4h access |
| POST-3 | Unlock before the first access to an S3 register: CR38 = 48h (pattern 01xx10xxb) opens CR30-CR3F; CR39 = A5h (pattern 101xxxxxb; A5h also opens writes to CR36 bits 7-2, CR37 and CR68) opens CR40-CR6C; SR08 = 06h (xxxx0110b) opens SR09-SR18; CR40 bit 0 = 1, by read-modify-write, opens the enhanced command registers (x2E8h ports). While SR8 holds no key, a write to SR09 and above has no effect (REG-4) | T64-REG-1, REG-4; T32/64 11.2.1, 11.2.3, CR38, CR39, SR8, CR40 | must | not checked (reads of an S3 register before the unlock would show in an emulator write log) |
| POST-4 | Change CR40 bit 0 by read-modify-write, preserving bits 7-1 as found, as T32/64 section 11.2.2 requires. The documented reset value is 30h; reserved-field encodings are hardware descriptions, not permission to overwrite the preserved bits. | T32/64 11.2.2 ("a read-modify-write cycle must be used ... to prevent overwriting of any changes made to bits 7-1"), CR40 | must | not checked |
| POST-5 | Identification after CR38 is unlocked: CR30 bits 7-4 = Eh, then CR2D = 88h, CR2E = 11h for a Trio64 (10h for a Trio32), CR2F = the revision (= PCI revision, configuration 08h). CR2D-CR30 are read-only; POST never writes them | T64-ID-1; T32/64 11.3, CR2D, CR2E, CR2F, CR30, 19 (Device ID: "the type of chip used is determined from the CR2E register") | must | S3ROM 'S3 Chip ID CR2D 2E 2F 30, PCI rev' (INFO, prints the values) |
| POST-6 | The target is the Trio64, identified by the public CR2E/CR30 definitions in T64-ID-1. For milestone 7 the Trio64V+ is a target as well (POST-43, identified by POST-44); behaviour on a Trio32 remains outside the target policy. The clean ROM does not need to distinguish 86C764 from 86C764X by a driver's identification table. | T64-ID-1; milestone target decision; VP-A3 (Q-2026-11-25-3) | note | S3ROM 'S3 Chip ID ...' (INFO) |
| POST-7 | Bus: CR36 bits 1-0 (read-only strapping) = 10b on a PCI card. The ROM supports PCI only; on a VL-Bus strapping (01b) there is no PCI base (see open question 2) | T32/64 5.1 table 5-2, CR36 | note | not checked |
| POST-8 | After POST the chip is locked: SR08 = 00h, CR38 = 00h, CR39 = 00h, CR40 bit 0 = 0. CR40 bit 0 is cleared only when the graphics engine is idle (9AE8h bit 9 = 0); a relock value must change at least one significant bit of the key (00h does) | T64-REG-1; T32/64 11.2.2, section 15 and 16 introductions (power-on: protected) | should | not checked: an emulator test reading SR08, CR38, CR39 and CR40 after `m.post()` |

## PCI configuration and the linear base

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-9 | PCI Command register (configuration 04h): the chip answers I/O only with bit 0 = 1 and memory only with bit 1 = 1. The system BIOS sets both before it runs a VGA ROM; POST reads them and, if either is 0, sets both, keeping every other bit (bit 5, DAC snooping, stays as the system BIOS set it) | T64-PCI-1; T32/64 19 (Command); VGADOC PCI.TXT (offset 04h); Project initialization policy (the recovery write) | should | not checked |
| POST-10 | Base Address 0 (configuration 10h): a memory BAR, 8 MB aligned, bits 31-23 writable, bits 3-0 hardwired 0 (memory, anywhere in 32 bits, not prefetchable). The system BIOS assigns it; POST never writes it | T32/64 19 (Base Address 0); Project initialization policy (no BAR assignment) | must | not checked |
| POST-11 | CR59 bits 7-0 and CR5A bit 7 are the same storage as BAR0 bits 31-23: a write to either changes both. After POST: CR59 = BAR0 bits 31-24, CR5A bit 7 = BAR0 bit 23, and CR5A bits 6-0 = 0, so that CR59/CR5A, read as bits 31-16 of an address, equal the BAR0 base for every window size of CR58 bits 1-0. POST writes CR5A by read-modify-write that keeps bit 7; it writes CR59 only with the value it already holds (or not at all) | T64-REG-2; T32/64 CR59-CR5A ("writes to CR59 and CR5A should be read-modify-writes that do not change bits 31-23"), 19 (Base Address 0), 13.1 | must | emu t_windows (CR59/CR5A after the driver's banked 4F02 equal their value after POST); not checked against BAR0 directly: a test comparing CR59/CR5A after POST with the model's E0000000h |
| POST-12 | When BAR0 reads 00000000h (no base assigned), CR59/CR5A stay 0000h and no linear window is used; nothing else in POST changes | T32/64 19 (power-on default 0000 0000h) | note | not checked |
| POST-13 | CR58 after POST: bit 4 = 0 (linear addressing off, so A0000h-BFFFFh is the VGA memory), bit 7 = 0 (RAS precharge and low time as the CR68 strapping sets them), bit 3 = 0 (VL-Bus only), bits 1-0 free (the window size has no effect while bit 4 = 0). 4AE8h bit 4, which is ORed with CR58 bit 4, is 0 (POST-31) | T32/64 CR58, 13.1, 4AE8h bit 4 | must (bits 4, 7), note (bits 1-0) | not checked |

## Memory: size, type and the strapped timings

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-14 | Memory type: CR36 bits 3-2 come from the board strapping: 10b EDO, 11b fast page; 00b and 01b are reserved on the Trio64. POST reads them and never writes them; every CR36 write is a read-modify-write that keeps bits 4-0 | T64-MEM-5; T32/64 5.1 table 5-2, CR36; project rule (AGENTS.md: the ROM never writes CR36 bits 3-2) | must | S3ROM 'S3 CR36 memory type (strapping)' (INFO) |
| POST-15 | Determine installed memory at POST and encode CR36 bits 7-5 as 110b for 1 MB, 100b for 2 MB, 000b for 4 MB, preserving bits 4-0. A 4 MB result is permitted only for Trio64 fast-page memory. Do not infer installed size from the reset size straps alone. POST-16 specifies a sufficient observable test condition; test ordering is the clean implementation's choice. If no candidate holds, POST writes the 1 MB code and continues: an explicit project fallback, not a verified-capacity claim (decision A-5b); mode 03h text needs 256 KB, and VBE 4F00 TotalMemory then reports what the fallback encoded | T32/64 5.1 ("the S3 BIOS determines this value directly"), CR36, 7.1; T64-MEM-3, T64-MEM-5; decision A-5b (project fallback) | must | not checked: the model returns the strapped size whatever is written to CR36 and does not model missing memory; a model whose video memory ends at the fitted size (reads beyond it float, the bus width follows CR36) would check it. Indirectly: VBE 4F00 TotalMemory (part C) under `make emu-test` with `--vram 1, 2, 4` |
| POST-16 | A candidate holds when, with its code in CR36 bits 7-5 (which also sets the memory bus width: 32 bits for 1 MB, 64 bits for 2 and 4 MB, T32/64 7.1), distinct test patterns written to the last 64 KB page of the candidate size and to the first page read back unchanged, and the write to the last page did not change the first (no wrap). Each pattern covers at least 8 consecutive bytes, so both 32-bit halves of the 64-bit memory word are tested. The pages can be reached through the 64 KB window at A0000h with Enhanced mode memory mapping (CR31 bit 3 = 1) and the 64 KB page number in CR6A bits 5-0 (CR31 bit 0 = 1); after the test CR31 and CR6A are back to their POST values (POST-36) and the video memory content is undefined until the mode set of POST-34 clears it | T32/64 7.1, 13.1, CR31 bits 0 and 3, CR6A | should | not checked (as POST-15) |
| POST-17 | 4 MB test: SRA bit 6 = 1 (pin 50 = RAS1, selecting the upper 2 MB) before the 4 MB candidate is tested, and back to 0 before the 2 MB candidate if 4 MB does not hold: on a 2 MB board pin 50 drives the output enable of the second megabyte (OE1 with EDO; with fast page and SRA bit 6 = 0 a copy of OE0). With EDO (CR36 bit 2 = 0) SRA bit 6 is never set (no function there, and 4 MB is fast page only). After POST: SRA bit 6 = 1 exactly when 4 MB was found | T64-MEM-3; T32/64 7.1, SRA bit 6, figures 7-2 and 7-3; strength by owner decision POST-SHOULD (`decisions-milestones-1-4.md`) | should | not checked (as POST-15) |
| POST-62 | When no candidate of POST-15 holds, the ROM stays installed as when one holds: INT 10h, 1Fh and 43h hooked, the size byte unchanged (ROM-6). It reports the failure nowhere: no sign-on line of its own and no beep; the sign-on (POST-39), 4F00h TotalMemory and the mode sets are as with 1 MB, the code POST-15 writes. The same holds when some memory holds but less than 1 MB | PCI 2.3 6.3.3.1.2 (a ROM may take itself out through the size byte; for the VGA device that would leave the machine without INT 10h and a console); black-box observation (ten vendor BIOSes for the Trio64 family with a video memory that keeps nothing stay installed, never turn the speaker on and show no error; nine write the 1 MB code and report TotalMemory = 16); project design choice (less than 1 MB: no board the project knows has it); decision A-5c (A-5b stands) | should | not checked: the model does not model missing memory (POST-15) |
| POST-18 | CR37 (strapped) is never written, and neither are CR68 bits 7-4 (monitor information bits 6-4, memory data bus size bit 7): the board's strapping stands for them. CR68 bits 3-0 (RAS precharge bit 3, RAS low time bit 2, CAS/OE stretch and WE delay bits 1-0) may be written by POST with a value the CR68 description and table 5-2 define, as a per-board build input, for a board whose strapping gives a timing its memory does not meet at the MCLK POST loads (POST-23); the value is chosen within the DRAM's data sheet at that MCLK, and a mode set does not write it again (MODE-150). Without the input, POST leaves CR68 as strapped, the common case. CR58 bit 7 = 0 after POST (no shortened RAS precharge, MEM-2) | T32/64 5.1 table 5-2, CR37, CR68, CR58, 7.3 (memory timing); MEM-2; T64-MEM-6 (bits 1-0 are CR68's; the earlier CR6B reading was an OCR error, 20 December 2026); **black-box observation** (emulator, 15 December 2026, 17 BIOSes of Trio64 boards from several makers: 13 never write CR68, so a program reads the strapping; 4 write CR68 at POST with one fixed value each, 3 of them again in every mode set, whatever the strapped value, the memory type and the memory size were; all 17 leave CR58 bit 7 = 0 after POST and every mode set; a BIOS for the 86C764-P writes all eight bits of CR68 at POST); **project design choice** (decisions CR68-MAY, 15 December 2026, and CR68-BOARD, 20 December 2026, `decisions-milestones-1-4.md`; Q-2026-12-14-3, Q-2026-12-17-2) | must (CR37; CR68 bits 7-4; CR58 bit 7), note (CR68 bits 3-0) | not checked: an emulator write log over POST and every call (no write to CR37, none to CR68 bits 7-4, CR68 bits 3-0 only with the build input) |
| POST-19 | The size found is reported to software only through VBE 4F00 TotalMemory (number of 64 KB blocks; part C) and CR36 bits 7-5. The BIOS data area keeps the VGA value: 0040:0087h bits 6-5 = 11b (256 KB, BDA-14), and AH=12h BL=10h returns BL = 03h (B12.10-2). No public source defines an S3 field in the BIOS data area for the size | BDA-14, B12.10-2; VBE 1.2 (4F00 TotalMemory); T32/64 CR36 | must | VALIDATE 'AH=12 BL=10 EGA info'; part C's 4F00 check |
| POST-41 | DRAM power-up: before video memory is relied on after a cold start (the memory test of POST-16 and any write that must read back), satisfy the power-up requirements of every DRAM part fitted on the supported cards, so that one ROM serves them all. The fitted parts' sheets require an initial pause after VCC of 100 µs (HM514260A), 200 µs (TC514256AP, V53C16256H, V53C16258H) and 500 µs (M5M44260CJ); the ROM uses the longest, **at least 500 µs** after VCC. The ROM must establish that this pause has elapsed before relying on DRAM. After the pause, at least eight initialization cycles are required. The sheets differ in which cycles qualify (any RAS-containing cycle: V53C16256H, V53C16258H; RAS-only or CAS-before-RAS refresh cycles: HM514260A, M5M44260CJ; RAS cycles, or CAS-before-RAS cycles when the internal refresh counter is used: TC514256AP); the cycle kind every sheet accepts is the **CAS-before-RAS refresh cycle**. The ROM's qualifying sequence (project choice, decision A-1): at least eight CAS-before-RAS refresh cycles issued after the 500 µs pause and before the first write whose result is relied on. The Trio64 performs DRAM refresh as CAS-before-RAS cycles during horizontal blanking, a programmed number per horizontal line (CR11 bit 6: three or five; or CR3A bits 1-0 when CR3A bit 2 is 1, where a count of 0 gives no refresh); so with the CRTC producing horizontal timing and a non-zero refresh count, waiting for at least ceil(8 / count) complete horizontal blanking periods after the pause gives the eight cycles. The same eight cycles are required again after any period longer than 8 ms in which the controller issued no refresh (the shortest such period any fitted sheet names: the 8 ms refresh interval of the Vitelic sheets; the M5M44260CJ names 8.2 ms; the HM514260A and TC514256AP state the rule for power-up only). Initialization cycles are not memory-test results. Ordinary aperture reads or writes are not the qualifying sequence: only the Vitelic sheets accept them | Power-up pause and initialization cycles of each fitted DRAM: [`primary-extracts/dram-power-up-initialization.md`](../../common/cleanroom/primary-extracts/dram-power-up-initialization.md) (HM514260A Note 14; M5M44260CJ Note 6; TC514256AP Note 6; V53C16258H Power-On and Note 17) and [`primary-extracts/v53c16256h-power-up-and-refresh.md`](../../common/cleanroom/primary-extracts/v53c16256h-power-up-and-refresh.md); the controller's refresh: T32/64 section 7.2, CR11 bit 6, CR3A bits 2-0 (same extract); `decisions-milestones-1-4.md` POST-41, A-1 | must | not checked: the emulator does not model DRAM initialisation; on the card, a cold boot with the clean ROM followed by VALIDATE's VRAM test |
| POST-20 | SRA bits 5-0 after POST: bit 5 = 0 (PD bus tri-stated when idle, the power-on value, "reduces power consumption"), bits 4-0 = 0 (no secondary memory controller). SRA bit 7 (2-MCLK CPU writes) = 1 at every MCLK the build loads (owner decision SRA7-ALL, 18 December 2026; open questions 5 and 17); SR15 bit 7 = 0 (POST-25) | T32/64 SRA, 7.5; owner decision SRA7-ALL | should | not checked |

## Memory clock

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-21 | MCLK = 14.31818 MHz x (M + 2) / ((N + 2) x 2^R), with M = SR11 bits 6-0 (1-127), N = SR10 bits 4-0 (1-31), R = SR10 bits 6-5 (0-3); SR10 bit 7 and SR11 bit 7 are reserved and written 0. The VCO, 14.31818 MHz x (M + 2) / (N + 2), lies in 135-270 MHz | PLL-1, PLL-2; T32/64 9.1, SR10, SR11 | must | VALIDATE 'MCLK PLL (SR10/SR11) vs datasheet' (fail 1 VCO or N = 0 or M = 0, WARN 1 SR10 bit 7); S3ROM 'S3 MCLK SR10 SR11 kHz/chip max' |
| POST-22 | MCLK range: the data book gives the MCLK cycle time as 16.67 ns minimum and 100 ns maximum on the Trio32, Trio64 and Trio64V+ (MEM-1), so the MCLK lies in 10 to 60 MHz there, with every memory type; the Trio64V+ feature list's 50 MHz for 1-cycle EDO DRAMs is not taken as the limit, the timing table is (decision MCLK-RANGE). The Trio64V2/DX range is by memory type (POST-56). Every valid PLL setting gives more than 10 MHz (PLL-1: VCO at least 135 MHz, R at most 3, so at least 16.9 MHz), so in practice only the maximum binds. The default clean build runs 50.11 MHz (POST-23), within the range of every chip. A build input above the maximum is an overclock: only with an explicit overclock flag, never by default (project/board policy, T64-MEM-7: the DSP-3364P's own BIOS runs 69.80 MHz). Do not word any clock above the range as a data book rating | MEM-1; PLL-1; T64-MEM-7 (project/board policy); project design choice (decision MCLK-RANGE, `decisions-milestones-1-4.md`); AGENTS.md MCLK option | must | VALIDATE 'MCLK PLL (SR10/SR11) vs datasheet' (WARN 02 above the maximum for the chip and memory type); S3ROM 'S3 MCLK SR10 SR11 kHz/chip max' |
| POST-23 | The MCLK is a build input in MHz. Required: the MCLK POST loads lies in the data book range of the chip and the strapped memory type (POST-22, POST-56) and outside 55 to 57 MHz; no particular clock within that range is required (project design choice, decision MCLK-RANGE of 16 December 2026, Q-2026-12-15-2). The build refuses an input outside the range, unless the overclock flag of POST-22 is given for one above it. The default input is 50 MHz on every chip, which by the rule below gives 50.11 MHz (a project design choice, owner decision MCLK-50 of 15 December 2026 (Q-2026-12-13-2), open question 4, in place of decision MCLK-55 of 2 December 2026 (54.9 MHz); black-box observation: five of seven Trio64V+ BIOSes, the two project boards' own among them, load 50.11 MHz with 1 and with 2 MB, while 17 Trio64 BIOSes load 51.90 to 69.80 MHz; at 54.89 MHz the 1 MB project boards of both chips showed streaks in windowed video under Windows 98 SE, at 50.11 MHz none (the clean side's card runs, 13 December 2026)). No MCLK from 55 to 57 MHz is ever loaded: the build refuses an input in that range (project design choice, owner decision MCLK-SKIP of 4 December 2026, open question 17). POST loads the PLL setting whose frequency is nearest to the input among those within POST-21, not above the maximum of POST-22 or POST-56 (without the overclock flag) and not from 55 to 57 MHz; among settings with the same frequency, the smallest N, then the smallest R. By this rule 50 MHz gives 50.11 MHz (SR10 = 41h, SR11 = 28h), 60 MHz gives 59.96 MHz (SR10 = 42h, SR11 = 41h, VCO 239.8 MHz), 69.8 MHz gives 69.80 MHz (SR10 = 22h, SR11 = 25h, VCO 139.6 MHz), 70 MHz gives 70.00 MHz (SR10 = 27h, SR11 = 56h, VCO 140.0 MHz); 55 MHz is refused (55.04 MHz, SR10 = 46h, SR11 = 79h, lies in the skipped range). The build may compute the setting and store it; POST need not compute | PLL-1, PLL-2; POST-22 policy; T64-MEM-4 (the skipped range); project design choice (decisions MCLK-RANGE, MCLK-50 and MCLK-SKIP, `decisions-milestones-1-4.md`) | must (the range; no MCLK from 55 to 57 MHz), should (the rest) | S3ROM 'S3 MCLK SR10 SR11 kHz/chip max' (prints the kHz); a build test comparing the stored setting with this rule |
| POST-24 | Loading: SR10 and SR11 are written, then the new MCLK is loaded either by SR15 bit 0 (write 1, then 0; the load follows after a short, variable delay, and only the MCLK is loaded) or by SR15 bit 5 (write 1, then 0; MCLK and DCLK load at once). Neither bit is ever left at 1. Bit 5 also loads the DCLK from SR12/SR13 when MISC (3C2h) bits 3-2 = 11b, so POST uses it only while MISC bits 3-2 select a fixed VGA clock (00b or 01b), or uses bit 0. Every SR15 write is a read-modify-write that changes only the bit named | T64-PLL-1, REG-1; T32/64 9.2, SR15 bits 0 and 5 ("This register must never be left set to 1"; bit 0 "should be cleared to 0 after loading to prevent repeated loading") | must | not checked: an emulator test reading SR15 after POST (bits 0 and 5 = 0) |
| POST-25 | SR15 after POST: bit 1 = 1 (DCLK load enable: without it the VGA clocks of MISC bits 3-2 = 00b and 01b are not loaded after power-up), bits 0 and 5 = 0, bits 4 and 6 = 0 (no DCLK halving or inversion in the VGA modes, SR15 bits 4 and 6 = DCLK/2 and DCLK INV, 14-15; part B sets bit 4 for clock doubling, CLK-3/CLK-7), bit 7 = 0 (no 2-MCLK linear writes; rejected on the Trio64V2 card, AGENTS.md), bits 3-2 = 0 (pin 147 is STWR, pin 148 outputs VCLK): SR15 = 02h | REG-3; T32/64 9.2, SR15 bits 1, 4, 6, 2, 3 (14-15; bit 1 "should be programmed to 1 at power-up to allow loading of the VGA DCLK value and then left at this setting"); project rule (SR15 bit 7) | must (bits 0, 1, 5), should (others) | not checked (as POST-24) |
| POST-26 | The PLL registers are written while the DCLK is at least half the PCI clock: POST writes SR10/SR11 with a VGA clock selected (25.175 or 28.322 MHz, above 16.7 MHz for a 33 MHz PCI clock) | CLK-6 | should | not checked |
| POST-27 | The MCLK is loaded at every POST, cold or warm: after power-up the chip runs 45 MHz (T64-CLK-1), and after a warm boot the clock that earlier software left | T64-CLK-1, T64-PLL-1 ("after power-up, all MCLK frequency changes must be made by re-programming SR10 and SR11") | must | S3ROM and VALIDATE MCLK lines (read after POST) |
| POST-28 | SR14 (PLL power-down, external clock select, clock synthesizer counters), SR16 and SR17 are S3 test registers. After POST SR14 = 00h (both PLLs powered, internal MCLK and DCLK); POST does not use SR14 bits 0-4, SR16 or SR17 to time or reset the PLLs | T32/64 SR14 ("used for S3 test purposes only"), SR16, SR17 ("reserved for S3 testing") | should | not checked |
| POST-29 | No settling time after an MCLK load is given in the data book. Video memory is not accessed (memory test, mode set clear) until the new MCLK has had time to settle; open question 6 (answered 15 November 2026 on the VI-940) found no settling wait needed, so a wait is the clean side's own choice, and any wait must not depend on the BIOS timer tick (CONV-6) | T32/64 9.2 ("delayed for a short but variable period of time"); open question 6 | should | not checked |

## Enhanced registers and the graphics engine at POST

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-30 | Graphics engine reset, with CR40 bit 0 = 1: write 42E8h with bits 15-14 = 10b (reset), then with bits 15-14 = 01b (engine enabled). In both writes bits 11-8 = 0 (vertical sync, engine busy and FIFO interrupts disabled) and bits 3-0 = 1 (clear their status). Project readiness constraint: the MCLK of POST-24 is loaded first (the engine runs on the MCLK) | T32/64 18 (Subsystem Control 42E8h: GE-RST 00 no change, 01 enabled, 10 reset), 9.2 | should | not checked: an emulator test that logs the 42E8h writes |
| POST-31 | 4AE8h = 0000h after POST: enhanced functions off (bit 0 = 0, VGA and planar modes), linear addressing (bit 4) and MMIO (bit 5) through this register off | T32/64 11.1 (wake-up writes 0 to 4AE8h), 18 (Advanced Function Control) | must | not checked |
| POST-32 | BEE8h index D and index E are written before the first graphics engine command, by POST or by whichever call first issues one: index D = D000h (source and destination in the first MB unless E says otherwise), index E = E000h (base address bits 0, RSF 0, clipping inside, fast read/modify/write, colour compare off, 16-bit command registers). These are the T32/64 power-on values, but a warm boot leaves what the last program wrote | T32/64 18 (BEE8h index D power-on D000h, index E power-on E000h); project warm-start policy | should | emu t_engine_init (runs on the Trio64V+, Trio64UV+ and Trio64V2 models only; with `--chip 764` not run: to extend) |
| POST-33 | If the ROM issues graphics engine commands (at POST or in a mode set clear), every command written to 9AE8h has bit 0 = 1, and before the ROM relocks CR40 bit 0, enables linear addressing or returns from the call, it waits until 9AE8h bit 9 = 0 (engine idle). The waits must end on a chip that never reports idle within a bounded time (error return, no hang) | T64-ENG-1, T64-REG-1, T64-REG-2; T32/64 9AE8h | must | not checked: the model counts engine commands (`ge_cmds`) but reads 9AE8h as FFFFh (busy), so a ROM that waits without a bound hangs there |
| POST-63 | On the Trio64V+, Trio64UV+ and Trio64V2, POST issues one graphics engine command after the engine reset (POST-30) and the BEE8h index D and E writes (POST-32), and waits as POST-33 asks: their power-on values are undefined and a written value reaches the engine only with a command issued after the write (ENG-6, the update ER010-B item 4: "two step method"; ENG-1 states only the first step). Any command does it; which one is a project design choice, for example a rectangle fill with draw off (9AE8h bit 4 = 0, bit 0 = 1, T64-ENG-1), which by the CMD register description writes no pixel. ER010-B asks software to do this before the engine is used without naming which software; doing it in POST is a project design choice, because a later call cannot be relied on to issue a command: the Windows 98 S3 display driver sets its modes with 4F02h BX bit 15 = 1 (no clear), so a mode-set clear (part B MODE-151) does not run under it (black-box observation: its BIOS calls traced with VGALOG). ENG-6 gives what the missing command did on a Trio64V+ board reading CR2F = 54h. Added 20 December 2026 | ENG-6, ENG-1 (UV+ ER010-B item 4); POST-30, POST-32, POST-33; T64-ENG-1; project design choice (the command in POST); black-box observations | must | emu t_engine_two_step (Trio64V+, Trio64UV+ and Trio64V2 models: a command after the last engine reset and the last BEE8h index D or E write, and a GP_STAT read after it) |
| POST-64 | The waits of POST-33 should end only when 9AE8h reads bit 9 = 0 and bit 10 = 1 (idle, all FIFO slots empty), not on bit 9 alone, so that a command written but not yet started does not end them (ENG-5). The bound of POST-33 applies. Added 20 December 2026 | ENG-5; V+ 9AE8h (GP_STAT, read); POST-33 | should | not checked: the model reads 9AE8h as 0400h at every read (t_gp_stat), never bits 10-9 = 00b, so a wait on bit 9 alone passes there as well; a card run, or a model that reads a command as queued before it runs, would tell them apart |
| POST-35 | Before POST (or any later call) writes a standard VGA register it clears the S3 write locks a warm boot may leave set: CR33 bit 4 = 0 (RAMDAC writes allowed), CR33 bit 6 = 0 (palette and border registers writable), CR35 bits 5-4 = 0 (horizontal and vertical timing registers writable), CR33 bit 1 = 0 (CR07 bits 1 and 6 protected by CR11 bit 7 as on a VGA) | T32/64 11.2.3 table 11-1, CR33, CR35 | must | not checked: an emulator test that sets these bits, calls AH=00h 03h and compares the registers with IBM's (as t_vga_registers does) |

### State of the S3 registers after POST (mode 03h)

POST-36 collects what POST leaves in each S3 register. "Part B" means the VGA mode set of part B
writes the register in every VGA mode and decides its value; the value given is what that mode set
must produce for mode 03h from the data book, and POST must at least not leave a value that breaks it.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-36 | After POST the S3 registers hold the values of the rows POST-36a to POST-36z below | T32/64 sections 14-18 (register descriptions and power-on values) | as each row | not checked as a whole: an emulator test reading every row after `m.post()` |
| POST-36a | SR08 = 00h, CR38 = 00h, CR39 = 00h, CR40 bit 0 = 0 (POST-8) | T64-REG-1 | should | as POST-8 |
| POST-36b | SR09 = 00h (bit 7: MMIO-only off) | T32/64 SR9 | should | not checked |
| POST-36c | SRA: bit 6 per POST-17, bit 5 and bits 4-0 = 0, bit 7 = 1 (POST-20) | T32/64 SRA | as POST-17, POST-20 | not checked |
| POST-36d | SRB = 00h (internal dot clock, no VAFC clock, no feature connector colour mode) | T32/64 SRB | should | not checked |
| POST-36e | SRD = 00h: bits 7-4 = 0 (HSYNC and VSYNC normal; a warm boot after a DPMS off state would otherwise leave the monitor dark), bit 0 = 0 (feature connector off; enabling it forces the 32-bit PD bus of a 1 MB configuration). Exception, Trio64V+ in LPB mode (CR6F bit 0 = 0): bits 1-0 may be 11b after POST (owner decision SRD-LPB, 20 December 2026), since V+ 12.5 gives the 32-bit PD bus restriction for the Trio64-compatible connector only; mode sets keep them (MODE-150), and 4F15h clears them for its transfer (VBE-131). While SRD bit 1 = 1, DDC through MMFF20 outside 4F15h may fail (open question 21) | T32/64 10.2, SRD, 7.1; V+ 12.5, SRD; owner decision SRD-LPB; open question 21 (black-box observation) | must | not checked: an emulator test that sets SRD = F0h, reruns POST, reads SRD |
| POST-36f | SR10/SR11 the MCLK of POST-23; SR12/SR13 not needed in mode 03h (MISC bits 3-2 select the fixed 28.322 MHz clock) | POST-21 to POST-24; T32/64 9.2, SR12, SR13 | as POST-21 to POST-24 | VALIDATE and S3ROM MCLK lines |
| POST-36g | SR14 = 00h (POST-28); SR15 = 02h (POST-25) | T32/64 SR14, SR15 | as POST-25, POST-28 | not checked |
| POST-36h | SR18 = 00h: bit 7 = 0 (clock doubling off, needed only with CR67 colour mode 0001b), bit 5 = 0 (RAMDAC powered), bits 4-0 = 0 (test functions off); bit 6 (LUT write cycle, power-on 0 = 2 DCLKs) see open question 7 | T32/64 SR18, CLK-3 | should (bit 5: must) | not checked |
| POST-36i | CR31 (part B): bit 3 = 0 (IBM VGA memory mapping), bits 5-4 = 0 (display start bits 17-16), bit 1 = 0, bit 6 = 0 (high speed text font fetch is "only required for DCLK rates greater than 40 MHz"; mode 03h runs 28.322 MHz); bits 0 and 2 are part B's | T32/64 CR31; T64-CLK-2 | must (bit 3), should (others) | VALIDATE 'Mode 03h' (the VGA picture and memory test depend on bit 3) |
| POST-36j | CR32 (part B): bit 4 = 0 (interrupt generation off); bit 6 (wrap at 256 KB) is part B's; reserved bits 0 | T32/64 CR32 | must (bit 4) | not checked |
| POST-36k | CR33 = 00h and CR35 = 00h (POST-35; bit 3 of CR33 = 0 lets the VGA halve VCLK in its 4-bit modes; CR35 bits 3-0, the old bank bits, 0) | T32/64 CR33, CR35, 9.3 | must (POST-35 bits), should (others) | as POST-35 |
| POST-36l | CR34 (part B): bit 4 = 0 in the VGA modes (CR3B not used), bits 2-0 = 0 (PCI master aborts and retries handled during RAMDAC cycles, the power-on behaviour) | T32/64 CR34 | should | not checked |
| POST-36m | CR3A (part B): bit 7 = 0 (PCI read bursts on; setting it needs CR66 bit 7 = 1 first, T64-PCI-1), bit 5 = 0 (DCLK below 40 MHz, T64-CLK-2), bit 4 = 0 (attribute controller in the 4-bit path of the VGA modes), bit 3 = 0 (top of memory access off); bits 2-0 (alternate refresh count) open question 8 | T32/64 CR3A, 7.2; T64-PCI-1, T64-CLK-2 | must (bit 7 order), should (others) | not checked |
| POST-36n | CR40 = 30h if found as the power-on value: bits 7-6 = 0, bit 5 = 1, bit 4 kept, bit 0 = 0 (POST-4, POST-8) | T32/64 CR40 | must (bit 0, bits 7-6 not set), should (others) | not checked |
| POST-36o | CR42 bit 5 = 0 (non-interlaced; CR3C unused); CR43 = 00h (bit 7: no horizontal counter doubling, bit 2: no old CR13 extension) (part B) | T32/64 CR42, CR43 | should | not checked |
| POST-36p | CR45 = 00h: hardware cursor off (bit 0 = 0), bit 4 = 0. CR46-CR4F (cursor position, colours, pattern address) are not written: not used while the hardware cursor is disabled; CR46/47 have a documented 0000h reset value and CR48-CR4F are documented undefined | T32/64 CR45, 11.4.3 | must (bit 0) | not checked |
| POST-36q | CR50 = 00h, CR51 = 00h (engine screen width and pixel length at the power-on values; no CR13 or start address extension bits in the VGA modes, part B) | T32/64 CR50, CR51 | should | not checked |
| POST-36r | CR53 = 00h: bit 4 = 0 (MMIO off; with MMIO on, A8000h-AFFFFh would address the enhanced registers instead of VGA memory), bit 0 = 0 (write per bit off), bit 6 = 0 (no nibble swap) | T32/64 CR53, 13.3 | must (bit 4), should (others) | not checked |
| POST-36s | CR54, CR60 (display FIFO M and N) and CR3B, CR5D, CR5E, CR67: part B. CR67 bits 7-4 = 0000b (colour mode 0) in mode 03h | T32/64 CR54, CR60, CR67; T64-MEM-1 | as part B | part B |
| POST-36t | CR55 = 00h: bit 2 = 0 (a read of 3C8h returns the RAMDAC, not the General Input Port), bit 7 = 0 (VCLK output driven), bit 4 = 0 (MS-Windows cursor format) | T32/64 CR55, 10.3 | must (bit 2), should (others) | not checked |
| POST-36u | CR56 = 00h, CR57 = 00h, CR63 = 00h (no remote or genlock operation; sync outputs as at power-on) | T32/64 CR56, CR57, CR63, 10.6 | should | not checked |
| POST-36v | CR58 per POST-13; CR59/CR5A per POST-11 | T32/64 CR58-CR5A | as POST-11, POST-13 | as POST-11 |
| POST-36w | CR5C (General Output Port): the board's value, a build input (open question 9). The register is user definable and drives the external latch of GD7-0 when written | T32/64 CR5C, 10.4 | note | not checked |
| POST-36x | CR65 = 00h (bit 2 = 0: the setup port is 46E8h); CR66: bit 6 = 0 (pixel address bus driven), bit 7 = 0 (PCI disconnects off; if the ROM ever sets CR3A bit 7, CR66 bit 7 = 1 first), bits 5-0 reserved 0 | T32/64 CR65, CR66; T64-PCI-1 | must (CR66 bit 6), should (others) | not checked |
| POST-36y | CR69 = 00h and CR6A = 00h after the memory test: a non-zero CR69 replaces the display start bits 19-16 of CR31/CR51, a non-zero CR6A the CPU bank bits (part B and C use them in the S3 modes) | T32/64 CR69, CR6A | must | not checked |
| POST-36z | CR36 bits 7-5 per POST-15; CR36 bits 4-0, CR37, CR68: not written (POST-14, POST-18); CR41, CR52, CR6B, CR6C: see CONV-10; CR6D and above: never written (CONV-11) | as named | as named | not checked |

### BIOS data area, vectors and the sign-on at POST

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-39 | POST shows the sign-on on the screen (decision M1-SIGNON, 18 November 2026): an ASCII string in the ROM (ROM-8) identifying the chip (the CR2E/CR30 values of POST-5), the memory size found (POST-15, CR36 bits 7-5), the memory configuration (CR36 bits 3-2 strapping, POST-14: EDO or fast page), and the ROM's version (ROM-8). After it the screen is left as POST-34 sets it (mode 03h, cleared, cursor at row 0 column 0) or the sign-on text stays where the system BIOS continues to write | ROM-8; decision M1-SIGNON | should | not checked: a card boot log of the sign-on text |

### Order constraints at POST

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-40 | Observe the hardware preconditions named by the affected rules: wake the device before accesses requiring it; unlock protected registers before accessing them; determine identity/configuration before applying chip-dependent limits; complete qualified DRAM initialization and clock readiness before relying on memory; establish usable addressing before memory accesses; enable enhanced-register access before its use; wait for engine idle before clearing CR40 bit 0. Leave the required final POST/mode 03h state and lock state before returning. Independent operations have no prescribed total order. | T32/64 sections 9.2, 11.1, 11.2, 13.1; POST-41's reviewed DRAM requirements; project final-state contract | must | not checked: an emulator write log over POST |

## The Trio64V+ (86C765): milestone 7

Milestone 7 runs one ROM on the 86C764, the 86C765 and the 86C775 ([`fact-base/common/clean-room.md`](../../common/clean-room.md)
"Scope"; decision M7-DDC). This section gives the Trio64V+ form of the rules above. "V+" cites the S3
Trio64V+ Integrated Graphics/Video Accelerator data book, DB018-A, July 1995, by section or register
(as T32/64 is cited). A rule of this part that no row below names holds on a Trio64V+ as written. The
86C775 rows are in the next section.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-43 | Target for milestone 7: one ROM image for the Trio64 (86C764, 86C764X) and the Trio64V+ (86C765) on PCI. Both answer to PCI vendor 5333h and device 8811h, so the system BIOS runs the same image on either (ROM-2). The Trio32 (86C732) stays outside the target | V+ 23 (Device ID: "the same value for all Trio family products"); ROM-2; milestone scope; project design choice (decision VP-A3, `decisions-milestones-1-4.md`, Q-2026-11-25-3) | must | not checked: the emulator's Trio64V+ model (`--chip 765`) runs POST and INT 10h |
| POST-44 | Identification of a Trio64V+, after CR38 is unlocked (POST-3): CR30 = E1h and CR2E = 11h, as for a Trio64 (POST-5), then CR2F bit 6 = 1. Every CR2F value with bit 6 set is a Trio64V+, whatever its other bits: the data book's own test masks bit 6 alone and says the value "may be different than the 4xH shown". A Trio64 reads bit 6 = 0. CR2F need not equal the PCI revision ID (configuration 08h). Then CR6F bit 0 (strapped, never written) decides: 0 = LPB mode, where the rows of this section apply; 1 = Trio64-compatible mode, where the chip takes the Trio64 rows (VP-SYS-1) and POST uses no LPB-mode function (SR1C, MMFF00, MM81EC, the serial port). The sign-on (POST-39) names a Trio64V+ as such | V+ 13.3, CR2F, CR30 ("Should use CR2D, CR2E and CR2F for chip ID information"), CR6F, table 5-1; VP-ID-1, VP-SYS-1; black-box observations: the project's two Trio64V+ boards read CR2F = 54h on one, and CR2F = 41h with PCI revision 40h on the other, and both strap CR6F bit 0 = 0 | must | not checked: emu `--chip 765` sign-on with CR2F = 40h, 41h and 54h |
| POST-45 | Unchanged on a Trio64V+, by the V+ data book's text for the same registers: the PCI configuration and the linear base (POST-1, POST-9 to POST-13); the unlock and relock (POST-3, POST-4, POST-8; CR39 = A5h also opens CR6F on the V+); the strapped registers, never written (POST-18, and CR6F likewise); the memory test (POST-16, POST-41); the memory clock (POST-21 to POST-29: the same PLL formula and ranges, the same power-up clocks, the same SR15 load paths; VP-CLK-1); the graphics engine (POST-30 to POST-33; CR66 bit 1 is a second engine reset on the V+); the end of POST and the BIOS data (POST-34, POST-35, POST-37 to POST-40, POST-42); and POST-36, except the rows POST-50 gives in their V+ form. The MCLK limits of POST-22 hold: MEM-1's 60 MHz is the V+ limit as well, and the range is POST-22's 10 to 60 MHz with every memory type; the V+ feature list's 50 MHz for 1-cycle EDO DRAMs (VP-MEM-3) is not the limit (decision MCLK-RANGE). POST-23's default input of 50 MHz is within it; the PLL setting nearest to it is 50.11 MHz. BAR0: the V+ prose maps its upper 6 bits (31-26) to CR59 bits 7-2, its field list names bits 31-23; POST-11 copies the BAR as the system BIOS assigned it, which gives the same CR59/CR5A under either reading | V+ 9.1, 9.2, 13.2, 15, 19, 23, CR39, CR66; MEM-1, PLL-1, PLL-2, REG-1, REG-4, ENG-1, VP-MEM-3, VP-CLK-1 | as each rule | as each rule; emu `--chip 765` |
| POST-46 | Wake-up on a Trio64V+: the V+ data book has no setup-mode sequence (46E8h, 102h); its wake-up program writes 3C3h = 01h (Video Subsystem Enable: bit 0 = 1, VGA display enabled; power-on 00h, display disabled), then programs the CRTC and writes the DAC mask 3C6h = FFh. After POST on a Trio64V+ 3C3h bit 0 = 1, written by POST whatever the sequencer answered before. A ROM that cannot tell the chips apart before the write (the identification of POST-44 needs the unlock) may write 3C3h = 01h on either chip: after a reset a Trio64 has CR65 bit 2 = 0, so 3C3h is not its setup port (T32/64 CR65; open question 3). Whether a Trio64V+ answers at 3C4h/3C5h and 3D4h/3D5h before 3C3h bit 0 = 1 is open question 15 | V+ 13.1, 3C3h; T32/64 CR65; project design choice (the write on either chip) | must (3C3h bit 0 = 1 after POST on a Trio64V+) | not checked: read 3C3h after POST in emu `--chip 765` and on the cards |
| POST-47 | Memory type on a Trio64V+: CR36 bits 3-2 = 00b 1-cycle EDO, 10b 2-cycle EDO, 11b fast page, 01b reserved (VP-MEM-3), where the Trio64 reserves 00b (POST-14). POST reads the bits by the chip and never writes them, and the sign-on (POST-39) names 00b "1-cycle EDO" and 10b "EDO" on a Trio64V+. With 1-cycle EDO, CPU accesses through the linear window use 2-cycle EDO by themselves (VP-MEM-1) | V+ table 5-1, CR36, 7.4; VP-MEM-1, VP-MEM-3; black-box observation: both project Trio64V+ boards strap 00b (2 MB) | must | not checked: emu `--chip 765` sign-on with CR36 bits 3-2 = 00b |
| POST-48 | Memory size on a Trio64V+: POST-15 to POST-17 hold, except that 4 MB is allowed with EDO as well as with fast page memory on PCI: SRA bit 6 = 1 (pin 50 = RAS1) before the 4 MB candidate with either memory type, 0 for 1 and 2 MB; after POST SRA bit 6 = 1 exactly when 4 MB was found. With 4 MB the Trio64-compatible feature connector is never enabled (SRD bit 0 = 0, POST-36e) | V+ 7.1, SRA bit 6, table 5-1; VP-MEM-4 | should (as POST-17) | not checked |
| POST-49 | The Trio64V+ registers the Trio64 does not have, after POST: CR67 bits 3-2 = 00b (Streams Processor off), with bits 7-4 = 0000b (POST-36s), so CR67 = 00h in mode 03h. The LPB off (MMFF00 bit 0 = 0): its power-on value, which POST does not write; whether a warm boot resets it is open question 16. MM81EC = 00003000h (all 24 slots to the primary stream, threshold 12, VP-MEM-5), its power-on value, written by POST once, so that a warm boot does not keep an allocation a display driver left: one 32-bit write at A000:81ECh through the Trio64-type window (CR53 = 10h, part C VBE-111 (a)) with CR40 bit 0 = 1, then CR53 = 00h (POST-50); MM81EC is never read through that window. No mode set writes it (part B MODE-153). SR1C bits 1-0: the board's value, a build input like CR5C (POST-36w; power-on 00b, effective only in LPB mode; open question 15). SR19-SR1B: the V+ book names the extended sequencer registers SR9-SR1C but describes none of these three, so POST never writes them (CONV-10) | V+ CR67, 22 (MMFF00: power-on 00000000h; "Once enabled, the LPB is reset either by a system reset or via bit 4"), 21 (MM81EC), SR1C, 13.2.3, 15.3.1 (the window); VP-MEM-5; MM81EC written at POST: **project design choice** (decision VP-FIFO-5, `decisions-milestones-1-4.md`, 15 December 2026; Q-2026-12-12-2), backed by the **black-box observation** of open question 16 (four Trio64V+ BIOSes, the project boards' own among them, write MM81EC at POST; the values the two boards read after POST with their own BIOSes; decision MM81EC-OBS, 16 December 2026: the power-on value stays) | must (CR67), should (MMFF00, MM81EC), note (SR1C) | not checked |
| POST-50 | POST-36 rows in their Trio64V+ form. (a) CR53 = 00h: on PCI the V+ powers up with bits 4-3 = 01b (the relocatable memory-mapped I/O in the linear address space, which also takes the 64 KB linear window away, V+ CR58 bits 1-0); POST clears bits 4-3, so bit 4 = 0 (POST-36r) alone is not enough; bit 0 is reserved on the V+. (b) CR58 bit 4 = 0 (POST-13): on PCI the V+ powers up with linear addressing on, which hides A0000h-AFFFFh, so POST writes the bit 0. (c) CR54 bit 2 = 0 with bits 7-3 as POST-36s and part B give them: the V+ M has 6 bits, bit 2 the high one (VP-MEM-5). (d) CR65 bits 4-3 = 00b (no BLANK delay; 10b is for colour mode 12 only); bits 2-0 are reserved on the V+ (no setup port bit), never written, and may read as any value. (e) CR66 bit 3 = 0 as well as bits 6 and 7 (POST-36x); bit 3 = 1 with bit 7 = 0 hangs the system (REG-2), so a ROM that uses bit 3 sets bit 7 first and clears it last. (f) SR15 bits 3 and 2 = 0, within POST-36g's 02h. (g) SRD bit 1 = 0, within POST-36e's 00h (Trio64-type feature connector select, effective only with the LPB off). (h) SR18 as POST-36h: bit 5 = 0 (RAMDAC powered), bit 6 open question 7 and a candidate of open question 15 | V+ CR53, CR58, CR54, CR65, CR66, SR15, SRD, SR18; REG-2; VP-MEM-5 | must ((a) bits 4-3, (b), (e) order), should (others) | not checked: read the rows after POST in emu `--chip 765` |
| POST-61 | The other Streams Processor registers on a Trio64V+ in LPB mode, MM8180-MM81E8 and MM81F0-MM81FC (MM81EC and MMFF00 are POST-49's): POST writes none of them. After a power-on a program reads the power-on values V+ section 21 gives (00000000h in MM8180-MM81A0 and MM81E0-MM81E8, MM81CC bits 7-0 = 00h, MM81DC bits 31-30 = 00b, so with bit 31 = 0 none of MM81DC's fields has an effect) and any value in the registers and bits section 21 gives as undefined; after a warm boot what the chip's reset leaves (open question 16). While CR67 bits 3-2 = 00b (POST-49) none of them acts on the picture (part B MODE-162) | V+ 21 (power-on values), 10 (the streams and their windows), CR67; POST-49; **black-box observation** (a Trio64V+ BIOS run in the emulator writes none of them at POST, 8 December 2026; what it writes to MM81EC and MMFF00 is in open question 16); **project design choice** (not written, as POST-49 has it for MMFF00); Q-2026-12-06-1 | should | not checked: MM8180-MM81FC read through the new MMIO after a power-on and after a warm boot (the clean side's method of Q-2026-12-07-1) |

## The Trio64V2/DX (86C775): milestone 7

The third chip of milestone 7 ([`fact-base/common/clean-room.md`](../../common/clean-room.md) "Scope"; decision M7-DDC).
"V2" cites the S3 Trio64V2/DX & GX Graphics/Video Accelerators data book, preliminary, April 1997,
by section, register or table (extracts
[`primary-extracts/trio64v2-changes-for-the-bios.md`](primary-extracts/trio64v2-changes-for-the-bios.md)
and [`primary-extracts/trio64v2-3.8-pci-subsystem-id.md`](primary-extracts/trio64v2-3.8-pci-subsystem-id.md)).
The V2 book describes only what differs from the Trio64V+ (V2 1.5), so a register or rule it does not
change keeps its Trio64V+ description (chip-rules "Inheritance"), and a row of this part holds on a
Trio64V2/DX in its Trio64V+ form (the section above) unless a row below changes it. The Trio64V2/GX
(86C785, SGRAM) is outside the target.

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| POST-51 | Target: the Trio64V2/DX (86C775) on PCI gets a ROM image of its own, built next to the image for the Trio64 and the Trio64V+ (ROM-11). The Trio64V2/DX answers to PCI vendor 5333h and device 8901h, not 8811h, so the system BIOS runs that image only on a Trio64V2 (ROM-2, ROM-11). In it POST-1 holds with device 8901h in place of 8811h: AX addressing a 5333h:8901h device gives the PCI base, any other the VGA-only fallback of POST-1. The Trio64V2/GX (86C785: CR6F bit 0 = 1, SGRAM with CR36 bits 3-2 = 01b, its own pinout) answers to the same 5333h:8901h but is not a target: the image need not support it, and it never writes CR88 (valid only on the GX, V2 4.2) or CR6F | V2 4.1 (PCI index 02h = 8901h, CR6F bit 0), 4.2 (CR88); V2-ID-1; PCI 2.3 6.3.1.2, 6.3.3 (the system BIOS matches the image by vendor and device ID); project design choice (owner, Q-2026-11-29-2: an image of its own, the GX left out) | must | not checked: the emulator's Trio64V2 model (`--chip 775`, PCI 8901h) runs POST and INT 10h of an image whose PCI data structure carries 8901h |
| POST-52 | Identification of a Trio64V2/DX, after CR38 is unlocked (POST-3): CR30 = E1h (not redefined by V2 4.1, so the Trio64V+ value), then CR2D = 89h and CR2E = 01h, CR2F = the revision, any value (it "varies with stepping", like the PCI revision ID at configuration 08h), and CR6F bit 0 = 0 (DX). CR2D and CR2E decide before CR2F: a Trio64V2 is told from a Trio64V+ by CR2D/CR2E, not by CR2F bit 6 (POST-44), which may be set on either. CR2D-CR30 are read-only; POST never writes them. The Trio64V2 has no Trio64-compatible mode (V2 1.4), so POST-44's CR6F bit 0 test does not apply: on the Trio64V2 that bit tells the DX from the GX. The sign-on (POST-39) names a Trio64V2/DX as such | V2 4.1 (CR2D, CR2E, CR2F, CR6F bit 0, PCI index 08h), 1.4 ("Trio64-compatible mode" not supported); V2-ID-1; V+ CR30; black-box observations: the project's two Trio64V2/DX boards read PCI revision 06h (Gainward GW503A) and 04h with CR2F = 04h (ST775C rev C) | must | not checked: emu `--chip 775` sign-on (the model reads CR2D-CR30 = 89h 01h 06h E1h) |
| POST-53 | PCI subsystem IDs. At power-on CR37 bit 2 = 1: the chip then answers a read of configuration 2Ch-2Fh (subsystem vendor ID low and high byte, subsystem ID low and high byte) with the image bytes at offsets 40h-43h (C000:0040-0043, ROM-13), byte for byte, before the ROM has run. When POST finds CR37 bit 2 = 1, it copies bytes 40h-43h of its own image to CR81-CR84 in that order (40h to CR81 ... 43h to CR84) and then clears CR37 bit 2, by read-modify-write that keeps every other bit of CR37 (CR39 = A5h opens CR37 and CR81-CR84, POST-3). From then on configuration 2Ch-2Fh read CR81-CR84. When POST finds CR37 bit 2 = 0 it leaves CR81-CR84 as found: either a warm boot (a soft reset does not change CR37 bit 2, so CR81-CR84 still hold the copy of the cold boot) or a board strapped with PD10 low at reset, whose system BIOS loads CR81-CR84 itself. So after POST, cold or warm, a program reads at 2Ch-2Fh and in CR81-CR84 the same four values, those of bytes 40h-43h on an add-in card. CR37 bit 2 is the only bit of CR37 POST writes (POST-18 otherwise holds). What the four bytes hold is ROM-13 and open question 18 | V2 3.8, 4.1 (CR37 bit 2), 4.2 (CR81-CR84), PCI Configuration Space Subsystem ID (page 4-15); V2-PCI-1; PCI 2.3 6.2.4 (values "must be loaded and valid prior to the system BIOS ... accessing the PCI Configuration Space"; extract [`primary-extracts/pci-2.3-section-6.2.4-subsystem-ids.md`](../../common/cleanroom/primary-extracts/pci-2.3-section-6.2.4-subsystem-ids.md)); project design choice (leave CR81-CR84 when bit 2 is found 0) | should | VALIDATE POST "PCI subsystem ID" (fail 1 CR37 bit 2, 2 CR81-84, 4 PCI 2Ch); the model powers up CR37 bit 2 = 1 and mirrors CR81-CR84 at 2Ch |
| POST-54 | Memory type on a Trio64V2/DX: CR36 bits 3-2 (strapped, never written) = 00b 1-cycle EDO, 10b 2-cycle EDO, 11b fast page; 01b is SGRAM, a GX configuration outside the target (POST-51). CR36 bits 1-0 are hardwired to PCI and bit 4 is reserved (no VL-Bus), so POST-7's VL-Bus case does not arise. The sign-on names 00b "1-cycle EDO", 10b "EDO" and 11b "fast page". With 1-cycle EDO, CR87 bit 1 (1-cycle linear addressing) stays 0: "the memory must be capable of supporting this mode", and on the project's card it is rejected (POST-60) | V2 4.1 (CR36 bits 1-0, 3-2, 4), 3.5, 4.2 (CR87); V2-MEM-2, V2-MEM-4; black-box observation: both project Trio64V2/DX boards strap 00b (1-cycle EDO); project rule (AGENTS.md "Rejected on this card": CR87 bit 1) | must | not checked: emu `--chip 775` sign-on with CR36 bits 3-2 = 00b, 10b, 11b |
| POST-55 | Memory size on a Trio64V2/DX: 1 MB or 2 MB. POST-15 and POST-16 hold with two candidates, 2 MB (CR36 bits 7-5 = 100b) and then 1 MB (110b); the 4 MB code 000b is never tried or written. V2 4.1 makes CR69 bit 3 and CR6A bit 5 reserved, "2 MByte maximum memory": the display start (CR69 bits 2-0) and the 64 KB page number of the memory test (CR6A bits 4-0, 32 pages) reach 2 MB only. SRA bit 6 = 0 throughout (pin 50 is not RAS1: VP-MEM-4, "should always be used with 1- or 2-MByte memory configurations"), so POST-17's 4 MB step and POST-48 do not apply. The feature list's "1-, 2-, or 4-MByte frame buffer" disagrees ("Sources disagree, gaps"; open question 20) | V2 4.1 (CR69 bit 3, CR6A bit 5), feature list (page 1-2); VP-MEM-4; T64-MEM-5 (the size codes, not redefined by V2 4.1); black-box observation: the project's GW503A carries 2 MB and the ST775C 1 MB | should (as POST-15) | not checked: `make emu-test` runs `--chip 775` also with `--vram 4`, which this row does not support; a model whose memory ends at 1 or 2 MB would check it |
| POST-56 | MCLK on a Trio64V2/DX: POST-21 and POST-23 to POST-29 hold (the MCLK PLL keeps the 135-270 MHz VCO of PLL-1 and SR10 bit 7 stays reserved, V2-PLL-1, V2-PLL-3; the power-on clocks and load paths are the Trio64V+'s, VP-CLK-1). In place of POST-22's 60 MHz the limit is by memory type (V2 3.1.2, table 5-7): 60 MHz (16.67 ns) with 1-cycle EDO, 66 MHz (15 ns) with fast page; for 2-cycle EDO the book gives no figure, and POST takes 60 MHz, the lower one (project design choice). The minimum is 10 MHz (100 ns) with every type, as on the other chips (POST-22). The default build input of POST-23, 50 MHz (50.11 MHz), is within every one of these ranges. An optional build input up to the limit of the strapped type is allowed; T64-MEM-7's 70 MHz is a DSP-3364P policy and does not apply; above the limit only with POST-22's explicit overclock flag | V2 3.1, 3.1.2, table 5-7; V2-MEM-1, V2-PLL-1, V2-PLL-3, VP-CLK-1; POST-22, POST-23; project design choice (2-cycle EDO at 60 MHz) | must (the limit by type), should (2-cycle EDO choice) | VALIDATE 'MCLK PLL (SR10/SR11) vs datasheet' (fail 2 against V2-MEM-1 by CR36 bits 3-2) |
| POST-57 | Rows that hold on a Trio64V2/DX as their Trio64V+ form gives them (V2 4.1 and 4.2 do not change the registers they use): POST-45 (the PCI configuration and linear base, unlock and relock, the memory test, the engine reset, the end of POST and the BIOS data), POST-46 (the wake-up writes 3C3h = 01h; after POST 3C3h bit 0 = 1), POST-49 (CR67 bits 3-2 = 00b, Streams Processor off; MMFF00 at its power-on value, not written; MM81EC = 00003000h, written once; SR1C bits 1-0 a board input, the VL-Bus choices gone), POST-25 (SR15 = 02h, bit 7 = 0) and POST-36 with the V2 forms of POST-58 to POST-60. Rows that change: POST-44 (POST-52), POST-47 (POST-54), POST-48 (POST-55), POST-22 (POST-56), POST-18 for CR37 bit 2 (POST-53), and the CR40/CR66 timing (POST-59) | V2 1.5, 4.1, 4.2; chip-rules "Inheritance" | as each rule | emu `--chip 775` |
| POST-58 | The Trio64V2 registers a BIOS must set at POST: SR1A bit 4 (FCTD) = 1, which the book says "must be set to 1 by the BIOS upon reset", at every POST, cold or warm; SR1A bit 5 (BLANK pedestal) = 0 (project rule: blank pedestal off; also the power-on value); SR1A bits 3-0 (PLL gain adjustment, "used for S3 testing") = 0 and bits 7-6 reserved 0: SR1A = 10h after POST. SR1A is an extended sequencer register, so the write is made with SR08 = 06h (REG-4). Not written at POST and left at their power-on value 00h: SR1B (RAMDAC output current, S3 testing), CR23 (must be 00h before CR26 is written; the mode set of POST-34 writes CR26 = 00h, part B MODE-156), CR72, CR80 (8 mA PD drive), CR85, CR88 (GX only) | V2 4.2 (SR1A "Note: This bit must be set to 1 by the BIOS upon reset", SR1B, CR23, CR26, CR72, CR80, CR85, CR88); V2-REG-1, V2-REG-5, REG-4; project rule (AGENTS.md: SR1A bit 5 = 0) | must (SR1A bit 4), should (others) | VALIDATE POST "SR1A bit 4" (fail 1); not checked: SR1A = 10h after `m.post()` in emu `--chip 775` |
| POST-59 | On a Trio64V2, CR40 bit 0 and CR66 bit 0 (the same bit as 4AE8h bit 0, V+ CR66) are changed only during screen off (SR01 bit 5 = 1, which "may take up to 3 HSYNCs to take effect", so the change waits at least 3 horizontal lines after the SR01 write) or during the vertical retrace. This holds for every change POST makes (the unlock of POST-3 and POST-4, the engine reset of POST-30, 4AE8h of POST-31, the relock of POST-8) and for every INT 10h call that changes or restores them (CONV-8); the waits are bounded as CONV-5 and CONV-6 ask | V2 4.1 (CR40 bit 0, CR66 bit 0, SR1); V2-REG-6; V+ CR66 bit 0 ("a duplicate of 4AE8_0"); CONV-5, CONV-6 | must | emulator `775_writes` (CR40/CR66 bit 0 changes with the screen on outside the retrace) |
| POST-60 | POST-36 rows in their Trio64V2/DX form. POST-50 (a), (b), (d), (e), (f) and (h) hold as written (V2 4.1 changes CR53 bits 4-3 only for the VL-Bus, and CR58 bit 3 is now reserved). (c) CR54: the M bits are part B's V2 form (MODE-155: bit 2 is the lsb of M). (g) SRD bit 1 has no function on the V2; SRD = 00h as POST-36e. SRA bits 4-0 are the LPB N parameter (effective only with the LPB on); POST-20's 0 is kept. CR32 bit 3 = 0 ("should never be set to 1", V2-REG-2), within POST-36j. CR86 = 80h (bit 7 = 1: RAMDAC power saving off), written at POST: with bit 7 = 0 bits 6-0 "must be at least 1 less than the End Horizontal Blank value", which no single value meets in every mode (part B MODE-158) (project design choice). CR87 = 00h (bit 1 = 0, POST-54). CR90 = 00h and CR92 = 00h (L1 and L2 off, their power-on values), written at POST, since a warm boot after a driver may leave them on for another mode (project design choice; the book ties them to the secondary video window, V2 3.2.5) | V2 4.1 (SRA, SRD, CR32, CR53, CR54, CR58), 4.2 (CR86, CR87, CR90, CR92), 3.2.5; V2-REG-2, V2-REG-3, V2-REG-4, V2-MEM-4; project design choice (CR86, CR90, CR92) | must (CR32 bit 3, CR87 bit 1, (a), (b), (e) order), should (others) | not checked: read the rows after POST in emu `--chip 775` |

## Conventions other software relies on

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| CONV-1 | After POST and a banked mode set, CR59/CR5A retain the PCI linear base established by POST-11; CR58 bit 4 remains clear for the banked mode. A later user of the linear aperture must see the established PCI base. Milestone 11's 64 KB linear window at A0000h (part C VBE-85 to VBE-90) is the one exception, while it is in use | T32/64 CR59-CR5A, CR58; part C VBE-85, VBE-89, VBE-90 (milestone 11) | must | not checked: read CR59/CR5A/CR58 after POST and after 4F02h 101h |
| CONV-2 | After POST and a banked mode set, CR59/CR5A retain the PCI linear base established by POST-11; CR58 bit 4 remains clear for the banked mode (same contract as CONV-1). The ROM does not enable linear addressing by itself in a banked mode, except for milestone 11's 64 KB linear window at A0000h (part C VBE-85 to VBE-90) | T64-REG-2; T32/64 CR58, CR59-CR5A; part C VBE-85 (milestone 11) | must | not checked: as CONV-1 |
| CONV-3 | What the Windows 98 SE S3 Trio32/64 display driver (milestone 10: the driver Plug and Play installs from the Windows 98 SE CD, at 800x600 in 256 colours) needs from the BIOS, as far as a program sees it from outside: (a) it sets its modes through INT 10h AX=4F02h, with BX bit 15 set (video memory kept), and works with the mode, its DMT timing and the register state that parts B and C give for that mode (VBE-41, VBE-43 to VBE-45; part B MODE-104 (all modes)); it keeps the display FIFO value CR54 that the mode set wrote (part B MODE-137 (all modes)); (b) before 8101h it asks for 8201h, and with that number refused it goes on with 8101h (part C S3M-7, open question 17); (c) after the mode set it programs the chip itself: on the desktop it had changed, among other registers, the CRTC timing, the DCLK (SR12/SR13), the colour mode (CR67), the linear window (CR58), memory-mapped I/O (CR53), the hardware cursor (CR45-CR4F) and the graphics engine (part B MODE-152), so it relies on no BIOS value of those registers beyond the mode set's; (d) it leaves the PCI base in CR59/CR5A and the memory clock as POST set them (CONV-1, CONV-12). The state it leaves is CONV-15's, the functions it is not given CONV-16's | **black-box observation**: the driver's calls (the clean side's 86Box trace, part C S3M-7) and the registers it changed on the desktop (part B MODE-152, owner decision DRV-1, bench run #391 on the 86C764X with 2 MB; MODE-137 (all modes)); [`fact-base/common/clean-room.md`](../../common/clean-room.md) milestone list, item 10 (decision M10-S3DRV); register meanings: T32/64 CR45, CR53, CR58, CR67, VGADOC S3.TXT (CR53, CR58) | must (the 4F02h contract it uses), note (the driver's behaviour) | not checked: the milestone 10 pass run ([`fact-base/common/clean-room.md`](../../common/clean-room.md) item 10); VGAREGSW snapshots on the desktop |
| CONV-15 | The mode set after the driver: "Restart in MS-DOS mode" and Shut Down each end in an INT 10h mode set (AH=00h with a VGA mode, or 4F02h with a VESA mode) made while the S3 registers and the graphics engine hold the driver's values. That mode set gives what it gives after POST (part B MODE-144 to MODE-149, MODE-152): it writes CR45 bits 0 and 4 = 0 (hardware cursor off) and CR53 = 00h (memory-mapped I/O off), besides the rows MODE-145 to MODE-149 name. Seen from outside: with CR53 left as the driver set it the text after "Restart in MS-DOS mode" was unreadable, with CR45 left the cursor showed in 101h (MODE-152). The reason in the register descriptions: CR53 bit 4 puts the memory-mapped I/O registers at A0000h-A7FFFh, over the CPU's window into video memory | part B MODE-144, MODE-152, MQ-17 (Windows draws its shutdown picture after an INT 10h mode set); owner decision DRV-1 (bench run #391); **black-box observation** (the two faults); T32/64 CR45, CR53; VGADOC S3.TXT CR53 ("the 32K MMIO area at A0000h -A7FFFh") | must (CR45 bit 0, CR53 bit 4) | not checked: VGAREGS snapshots before and after a Windows session (MODE-152) |
| CONV-16 | The BIOS offers the S3 driver nothing beyond VBE 1.2 and the S3 numbers 201h and 203h of part C S3M-7: 4F14h is not offered (CONV-13, part C VBE-3), 4F10h is offered as VBE/PM 1.0 (part C VBE-92 and VBE-133 to VBE-136, owner decision VBE-PM), and 4F15h answers as part C VBE-84. No ROM content beyond the standard tables and the VBE blocks is promised to it; whether the driver reads the video ROM outside INT 10h is open question 11 | **project design choice** ([`fact-base/common/clean-room.md`](../../common/clean-room.md) "The parts of the clean ROM", scope of the first version: VBE 1.2, no 4F15h; owner decisions VBE-LATER, S3-2XX, DDC-NONE, VBE-PM (4F10h offered since 12 December 2026)) | should | VALIDATE '4F14 S3 OEM functions' (INFO 'not offered'); VALIDATE '4F10 power management (DPMS)' (the version and the states, part C VBE-92) |
| CONV-8 | S3 lock state (project-chosen contract, not a data-book guarantee): every INT 10h call returns with SR08, CR38, CR39 and CR40 bit 0 as it found them (a call that needs S3 registers unlocks them itself and restores the found values before it returns). A call that writes an extended sequencer register (SR09+) re-unlocks SR8 = 06h around that write and restores the found lock value after it, because a write while locked is dropped (REG-4) POST leaves them locked (POST-8). Hardware unlock preconditions remain T64-REG-1 | project rule (AGENTS.md: "new code unlocks itself and leaves the lock as found"); T64-REG-1; `decisions-milestones-1-4.md` | must | S3ROM 'VBE 4F05 regs, SR index, CR6A, planar, LFB' (fail 2: SR08 after 4F05); not checked for CR38, CR39, CR40 and other calls |
| CONV-10 | Use no undocumented BIOS-state encoding as a compatibility requirement. A clean implementation may choose and document its own state storage where the public register descriptions permit it. Do not write registers or bits whose hardware function is unresolved. CR6B is reserved for the BIOS, with no hardware function; the CR68 fields once read as CR6B are CR68's (T64-MEM-6, POST-18) | T32/64 CR41, CR52, CR6B, CR6C; T64-MEM-6 | note (free), should (do not write unresolved hardware fields) | not checked |
| CONV-11 | CR6D and every CRTC index from 6Dh up are not Trio64 registers: no state is kept there. The Trio64 decodes CRTC index bits 6-0 only (on the card CR80-CRFF read back as CR00-CR7F), so the ROM never writes a CRTC index of 80h or above (it would change CR00-CR7F) | T32/64 register list (ends at CR6C); chip-rules "Datasheet errors and gaps" (CRTC index aliasing, read on the card) | must | not checked: the emulator models the aliasing (`Machine._ci`); a write log check for indexes 6Dh-FFh |
| CONV-12 | The memory clock POST loads (POST-21 to POST-24; the default build's 50.11 MHz, POST-23, owner decision MCLK-50 of 15 December 2026) is the memory clock on the Windows 98 SE desktop with the S3 Trio32/64 display driver (milestone 10). No INT 10h call changes SR10/SR11 after POST (part B MODE-150), and the driver leaves them too: they are not among the registers it changed on the desktop (part B MODE-152). So the display FIFO value of each mode, which part B computes from the POST MCLK (MODE-136, MODE-137 (all modes)) and which the driver keeps (MODE-137 (all modes)), and the memory bandwidth on the desktop follow the POST MCLK; a build with another MCLK (POST-22, POST-23) changes them together | POST-21 to POST-23 (**project design choice**, decision MCLK-50); part B MODE-150; **black-box observation**: SR10/SR11 not changed by the driver (part B MODE-152, owner decision DRV-1, bench run #391); MODE-137 (all modes) (the driver keeps CR54) | must (the BIOS leaves the MCLK as POST set it), note (the driver) | not checked: VGAREGSW on the desktop, SR10/SR11 against the values after POST |
| CONV-13 | Milestones 1-4 do not implement 4F14h; unsupported VBE functions follow the reviewed general return rule in part C | part C general VBE return rules; `decisions-milestones-1-4.md` | note | not checked: 4F14h returns the unsupported status and changes nothing |

## The option ROM image

| ID | Rule | Source | Strength | Checked by |
| --- | --- | --- | --- | --- |
| ROM-2 | PCI data structure, DWORD aligned, inside the image: signature "PCIR"; vendor ID 5333h; device ID 8811h (the chip's: the system BIOS matches the ROM to the device by these, T32/64 19); reserved field at PCIR offset 08h = 0000h (formerly the VPD pointer in older revisions); structure length 0018h; structure revision 00h (PCI 2.3 section 6.3.1.2); class code bytes 00h (programming interface), 00h (sub-class), 03h (base class), the chip's hardwired class 030000h; image length 0040h (32 KB, equal to header byte 02h); revision level of the code: the ROM's own, free; code type 00h (x86, PC-AT compatible); indicator 80h (last image); reserved 0000h. The Trio64V2/DX image carries device ID 8901h instead (ROM-11) | PCI 2.3 6.3.1.2; T32/64 19 (Vendor ID 5333h, Device ID 8811h, Class Code 030000h) | must | not checked: read the PCI data structure through header offset 18h and validate the public fields |
| ROM-4 | The EEPROM image is 64 KB: the 32 KB image twice, at 0000h-7FFFh and 8000h-FFFFh, byte for byte the same (the Trio64V2/DX image likewise, ROM-12). The chip decodes a 64 KB ROM range (PCI ROM base register at 30h), and a board may map either half of a 64 KB part to it: the DSP-3364P maps the upper half (with zeros there the card stayed dark at POST, #78) | T32/64 10.1.4 ("relocatable 64-KByte video BIOS address range"), 19 (BIOS ROM Base Address); project rule (AGENTS.md: "the 64 KB images ... carry the 32 KB twice"); issue #78 (card observation) | must | not checked: a build test comparing the two halves |
| ROM-11 | The Trio64V2/DX image (POST-51): a separate image, built from the same source as the image for the Trio64 and the Trio64V+. Its PCI data structure is that of ROM-2 with device ID 8901h: one data structure, holding one vendor ID and one device ID (5333h, 8901h), class code 030000h (not redefined by the V2 book), image length 0040h, indicator 80h. The header, checksum, padding and size rules ROM-1, ROM-3 and ROM-5 to ROM-10 hold for it as written | PCI 2.3 6.3.1.2 (one Vendor Identification and one Device Identification field), 6.3.3 (the system BIOS searches for the image whose vendor and device ID match the device); V2 4.1 (PCI index 02h = 8901h); V+ 23 (class code); project design choice (owner, Q-2026-11-29-2: an image of its own) | must | not checked: a build test of the 775 image's PCI data structure |
| ROM-12 | The Trio64V2/DX EEPROM image is 64 KB: the 32 KB image of ROM-11 twice, at 0000h-7FFFh and 8000h-FFFFh, byte for byte the same, as ROM-4 asks for the other image; a Trio64V2 board too may map either half of a 64 KB part to the chip's 64 KB ROM range | ROM-4; V+ 10.1 (the relocatable 64 KB BIOS range, not redefined by V2); project rule (AGENTS.md: "the 64 KB images ... carry the 32 KB twice") | must | not checked: a build test comparing the two halves |
| ROM-13 | In the Trio64V2/DX image, bytes 40h-43h are data, not code: the subsystem vendor ID (40h low byte, 41h high byte) and the subsystem ID (42h low, 43h high) that the chip returns at configuration 2Ch-2Fh before the ROM has run, and that POST copies to CR81-CR84 (POST-53). They lie inside the 32 KB image and so are covered by its checksum (ROM-1), in both halves (ROM-12). The data book ("can be tailored by each vendor") and PCI 2.3 ("Values for the Subsystem ID are vendor specific") leave the values open; by owner decision SUBSYS-1 (open question 18) they are the chip's own IDs: 40h-43h = 33h 53h 01h 89h, subsystem vendor ID 5333h and subsystem ID 8901h | V2 3.8; PCI 2.3 6.2.4, footnote 44; POST-53; owner decision SUBSYS-1 (`decisions-milestones-1-4.md`) | must (data at 40h-43h, the values) | not checked: a build test reading bytes 40h-43h of both halves |
| ROM-14 | The first 320 bytes of the image, counted from its first byte, name no maker of display boards and no board product: no board maker's name and no card model name. The chip maker and the chip may appear there (ROM-10). Reason: the Windows 98 SE S3 Trio32/64 display driver of milestone 10 (CONV-3) searches these bytes for card maker and board names when Windows starts, and on a match sets the card up for that maker's boards instead of its generic setup (open question 11) | **project design choice** (decision DRV-NAMES in `decisions-milestones-1-4.md`, 12 December 2026); **black-box observation**: a read trace of the ROM window in 86Box while Windows 98 SE starts with that driver, 12 December 2026 | should | not checked: a build check that searches the first 320 bytes of the built image |

## Open questions

1. **[Deferred by scope - other chips]** **Other chips with 5333:8811.** On a Trio32 (CR2E = 10h) or a Trio64V+ (CR2F bit 6 = 1), should
   POST refuse the S3 functions (VGA only), run with that chip's limits (Trio32: 2 MB, 60 MHz MCLK, no
   4 MB candidate; Trio64V+: its own register set), or run as on a Trio64? The data books allow one
   BIOS for the Trio32 and Trio64 ("This allows the same BIOS to be used with either chip"), but this
   ROM is tested on a Trio64 only.
2. **[Deferred by scope - VL-Bus]** **VL-Bus strapping.** CR36 bits 1-0 = 01b: no PCI BAR; T32/64 6.2 puts the linear base in CR59-5A
   alone. Out of scope for a PCI card ROM; should POST then leave CR59/CR5A untouched and offer no
   linear base?
3. **[Answered - card/bench on the V1-940, 15 November 2026]** (#200 A1) **Setup port after a warm boot.** If a program left CR65 bit 2 = 1, the wake-up port is 3C3h, not
   46E8h, but CR65 can only be read after the unlock, which needs the chip awake. Does a warm boot
   reset CR65 (the data book defines only the power-on reset), and should POST also write the
   wake-up sequence to 3C3h? On a PCI system with another VGA card, 46E8h and 3C3h writes may reach
   that card too. Answered: a warm boot resets CR65 to 00h on the 86C764-P (04h before Ctrl-Alt-Del); POST never writes CR65, so the 00h is the chip's own reset and the 46E8h wake-up suffices. Whether POST should also write 3C3h for multi-card systems stays an open design choice (not measured).
4. **[Answered: 50.11 MHz]** **Default MCLK of the build.** Answered by the owner on 15 December 2026: 50.11 MHz, the build input
   50 MHz, on every chip (POST-23, decision MCLK-50, Q-2026-12-13-2: windowed video streaked at 54.89 MHz on the 1 MB boards).
   Before it 54.89 MHz, the build input 54.9 MHz (decision MCLK-55 of 2 December 2026: more memory bandwidth than 50.11 MHz, and below 55 MHz, so that the data book's
   55-57 MHz clause of open question 5 does not arise; from 1 November 2026 it was 50.11 MHz, before that
   59.96 MHz, the data book's 60 MHz, MEM-1). 59.96 MHz and 69.80 MHz (the
   card's stock clock, T64-MEM-7) stay available through the build input. Since 16 December 2026
   (decision MCLK-RANGE) 50 MHz is the default only: what is required is a clock in the chip's data
   book range for its memory type (POST-22, POST-56), outside 55 to 57 MHz; 69.80 MHz is above the
   Trio64 range and needs the overclock flag.
   Black-box observation, the answer to Q-2026-12-15-2 (decision MCLK-OBS, 15 December 2026): the
   memory clock each project board runs after POST with its own BIOS, read on the cards (SR10/SR11,
   the same in every boot): ExpertColor DSP-3364P (86C764X, 2 MB fast page) 69.80 MHz; ECS VI-940
   (86C764-P, 1 MB fast page) 55.48 MHz; ECS VI-941B (86C764-P, 2 MB fast page) 59.96 MHz; STB
   Powergraph 64 and Hercules Terminator 64 (86C765, 1-cycle EDO) 50.11 MHz each; Gainward GW503A
   (86C775, 2 MB 1-cycle EDO) 50.11 MHz; ST775C rev C (86C775, 1 MB 1-cycle EDO) 59.96 MHz. In the emulator the clock did not vary with memory size
   (1, 2 or 4 MB), CR68, CR58, chip revision or a warm boot. Only memory type (CR36 bits 3-2)
   changed the clock, and only in three of the seven BIOSes. The VIDSPEED card logs of the seven
   boards (return-export.md RX-28) were made at the clocks read on the cards.
5. **[Answered - card/bench on the V1-940, 15 November 2026]** (#200 B1) **SRA bit 7 (2-MCLK CPU writes).** The data book says it "improves performance for systems using
   an MCLK less than 57 MHz" and asks for SR15 bit 7 between 55 and 57 MHz with linear addressing. Is
   it allowed above 57 MHz (59.96 or 69.8 MHz through the build input; the default, 50.11 MHz until 2 December 2026 and 54.89 MHz since,
   is below 55 MHz), or must it be 0 there? Needs a VRAM test on the card at each clock. Answered: allowed and not needed above 57 MHz on the V1-940 - S3COMPAT /S /V at 50.11, 59.96 and 69.8 MHz with SRA bit 7 clear and set all pass the VRAM test (131 PASS / 0 FAIL each), so the 2-MCLK write cycle is not required up to 69.8 MHz.
6. **[Answered - card/bench on the V1-940, 15 November 2026]** (#200 B2) **PLL settling time.** How long after an MCLK load (SR15 bit 0 or bit 5) may video memory be
   accessed? The data book gives none. A card test: load, then run S3COMPAT's VRAM test at once. Answered: no settling wait is needed - memory is reliable immediately after the PLL load (S3COMPAT VRAM test 131 PASS / 0 FAIL with /D 0 at 59.96 MHz and at 69.8 MHz, and all delays 0-50 ms identical).
7. **[Answered - card/bench on the V1-940, 15 November 2026]** (#200 A2) **SR18 bit 6 (LUT write cycle).** Power-on 0 (2 DCLKs per palette write). Does a 1-DCLK cycle
   matter for any program (fast palette loads), and is it safe at the VGA clocks? No data book
   guidance. Answered: safe at the VGA clocks on the V1-940 - the S3COMPAT /U stress in 101h (64x256 DAC writes with SR18 bit 6 clear and set, VRAM pattern verified after each burst) gives 0 errors both ways.
8. **[Answered - decision B-3: keep IBM's default, CR3A bit 2 = 0, CR11 bit 6 = 0, 3 cycles per line; see MODE-147]** **Refresh in the VGA modes (CR3A bits 2-0).** With CR3A bit 2 = 0 the VGA's CR11 bit 6 sets 3 or
   5 refresh cycles per line; with bit 2 = 1, CR3A bits 1-0 set the count (the data book's 1024x768
   example uses 1 per line). The data book gives no requirement; the DRAMs need their refresh period
   (cycles per line x line rate >= rows / refresh period of the parts fitted). Which setting at POST
   and in the VGA modes?
9. **[Open observation - card/bench (board input); moved to the bench measurements, #293]** (#200 A3) **CR5C (General Output Port).** Its bits are "user definable" and drive an external latch whose
   wiring is the board maker's (on S3's design the DDC lines; the card's GOP wiring is still open). Which value must POST write on the DSP-3364P, or should it not
   write CR5C at all? A card configuration input ([`fact-base/common/clean-room.md`](../../common/clean-room.md) item 7); the value must come
   from the board, measured or documented. Moved to the bench measurements, #293 (part 2), 15 November 2026: the board measurement needs a multimeter at the GOP pins.
10. **[Answered - owner decision M1-SIGNON, 18 November 2026]** **Sign-on on the screen.** POST prints the sign-on
    string identifying the chip, the memory size, the memory configuration (the CR36 bits 3-2 type) and the ROM
    version (POST-39). No standard requires it; it is a project choice. No wait for the monitor is added.
11. **[Answered - black-box observation, 86Box, 12 December 2026; decisions DRV-NAMES and DRV-LIST]** **Reads of the video ROM by the S3 driver.** Yes, in two places, and neither during a mode set or a switch of a DOS box to full screen and back. (a) When Windows starts, the driver's virtual device searches the first 320 bytes of the image for card maker and board names, and takes a card-specific setup when it finds one (ROM-14). (b) The first time the display driver checks whether a mode number is offered, it calls 4F00h, copies 200 bytes from VideoModePtr whatever the list's length, and takes the words up to the second FFFFh in the copy as the list (part C VBE-132). The other reads of the ROM window while Windows starts are Windows' own: the PCI bus enumerator reads the option ROM header and the PCI data structure (PCI 2.3 6.3.1), a memory manager reads the whole image once, and while INT 10h runs in virtual-8086 mode the system reads the opcode of each port instruction it traps. Observed with a vendor BIOS for the Trio64 and with the clean ROM 0.9.15, the same readers with both: the clean ROM 0.9.15 had no such name in those bytes and one FFFFh after its list (12 December 2026; since decision DRV-LIST part C VBE-132 asks for a second FFFFh). CONV-16 stands.
12. **[Answered - black-box card/bench survey on the V1-940, 15 November 2026]** (#200 D1) **Programs that rely on the S3 registers staying unlocked.** In the surveyed program set, S3 register access was locked in the snapshots before and after the tools, and no surveyed program required an unlocked return state. This observation supports the project caller-preservation contract in CONV-8; it does not prescribe replacement values for SR08, CR38, CR39 or CR40. Other programs remain a compatibility question.

<!-- -->

14. **[Project choice, informed by data book behaviour]** **Memory test patterns.** Is there a data book or DRAM reason to prefer particular patterns (for
    example 55h/AAh and their complements) or to test more than one location per page, given the
    page-mode and bus-width behaviour of 1 MB boards strapped for a 64-bit bus?
15. **[Answered - owner, 11 December 2026: no dirty-side answer; a regression in this ROM to find by
    bisecting; milestone 7]** (Q-2026-11-25-4, part 5) **The
    picture after POST on a Trio64V+ strapped for LPB mode.** A Trio64V+ board strapped for LPB mode
    (CR6F bit 0 = 0, VP-SYS-1) gave sync but a black picture after POST, where the same board, cable
    and monitor show a picture with the board's own BIOS. Which state a program must read after POST
    for the picture to show is not known yet. The data book describes four candidates.
    - **3C3h bit 0 (VGA display enable).** Power-on 00h; bit 0 = 0 is "VGA display disabled". The data
      book's wake-up program writes 3C3h = 01h, then programs the CRTC and writes the DAC mask
      3C6h = FFh. Whether a Trio64V+ also answers at 3C4h/3C5h and 3D4h/3D5h while 3C3h bit 0 is
      still 0 is not stated, so a sequencer that answers after the 46E8h wake-up does not show that
      3C3h bit 0 is 1 (V+ 13.1, 3C3h).
    - **SR1C bits 1-0 with CR5C bits 1-0 (pins 151 and 190).** On PCI, SR1C bits 1-0 = 00b (power-on)
      make pin 151 ENFEAT and pin 190 STWR; 10b and 11b make them GOP0 and GOP1, statically driven
      from CR5C bits 0 and 1 (V+ SR1C, 12.4, table 3-1 GOP[1:0]). A board may wire these pins to its
      own logic; the value it needs is a board input, as in open question 9. Black-box observation:
      on the project's two Trio64V+ boards (both strapped for LPB mode), SR1C reads 02h after POST
      with the board's own BIOS, and on the board with the black picture CR5C reads 03h (bench
      issue #403, 28 November 2026).
    - **SR18 bit 6 (LUT write cycle).** Power-on 0, 2 DCLKs per palette write; 1 selects 1 DCLK (V+
      SR18). It changes the timing of palette writes only. On the Trio64 it is safe either way
      (open question 7).
    - **SRD bits 1-0 (feature connector).** Power-on 00h. Bit 0 = 1 drives ENFEAT (pin 151) low, bit
      1 selects the LPB feature connector instead of the Trio64-type one (V+ SRD, 12.5); POST-36e
      asks for 00h.
    **Bench results (issue #403, 28 November 2026; the owner closed the bench work there).** Black-box
    observations of the clean ROM 0.7.0 (return export 9e) on that board, read with DOS DEBUG and the
    project's VGAREGS after POST in mode 03h. They narrow the question; they do not answer it.
    - The black picture comes at some cold boots and not at others, with the same ROM and the same
      board; once at a cold boot the machine locked up with the black picture. With the board's own
      BIOS the owner has never had a black boot.
    - On a black boot the monitor shows a lit black screen (no "no signal" message): sync and timing
      reach it.
    - On a black boot and a good boot, every sequencer, CRTC, graphics controller, S3 extended and
      PCI register a program reads holds the same value, except registers whose reads change from
      boot to boot on good boots too (SR16, SR17, CR45-CR4F, CR6D). 3C3h reads 01h on both.
    - On both, video memory holds the DOS prompt (attribute 07h) and font plane 2 holds the glyphs
      (cells 00h, 30h, 41h checked); AR10-AR14 read 0Ch, 00h, 0Fh, 08h, 00h.
    - The difference: on a good boot AR00-AR0F read the mode 03h values (00h-05h, 14h, 07h,
      38h-3Fh; IBM VGA) and DAC entries 00h-3Fh read the mode 03h colours. On a black boot AR00-AR0F
      read 00h, every DAC read gives 3Fh, and a mode set (MODE CO80) changes neither and leaves the
      screen black. With all sixteen attribute entries at 00h every character maps to one DAC
      entry, which fits a lit black screen.
    - On a black boot the DAC takes no entry: after the write index is set to 07h and three data
      bytes are written to 3C9h, the write index still reads 07h (the data book's 3C8h description
      has it move on once the third byte is written). 3C7h reads 00h. After CR38 = 48h and CR33 =
      08h, reads of entries 0 and 7 both return the last three bytes written instead of 3Fh, and the
      write index still does not move on. CR33 reads 00h on black boots (neither the RAMDAC write
      lock, bit 4, nor the palette lock, bit 6, is set).
    - None of these, written after POST on a black boot, brought the picture back or made the DAC
      take an entry: 3C3h = 01h; SR18 = 40h; SR18 = 20h then 00h (RAMDAC power-down and back);
      CR33 = 08h (VCLK is the inverted DCLK); SRD = 03h; and, all together, the values the board's
      own BIOS leaves in the sequencer and S3 extended registers after POST. So the fault does not look like a missing register value after POST; it sets in during
      POST, and only another cold boot clears it.
    - A caveat the bench could not remove: a second VGA card (a Trio64 board) was in the same machine
      during these runs, and at some boots that card answered the VGA ports instead. Whether the
      black boots also come with the Hercules board alone is not known.
    What is left for the clean side: which part of POST, run before or while the palettes are first
    loaded, leaves the attribute palette and the DAC look-up table unable to take writes at some
    cold boots on this board. The data book's power-up and initialisation conditions for the
    RAMDAC, the clock synthesizer and the attribute controller are the places to look; a run with
    the Hercules board as the only VGA card would settle the caveat.
    **Answer (owner, 11 December 2026).** There is no dirty-side answer to give. The board's own BIOS
    never shows the black boot, and neither the vendor BIOSes nor their behaviour indicate what the
    fault is. It sounds like a regression in this ROM, which the clean side can find by bisecting its
    own ROM builds on this board: a series of cold boots per build, best with the Hercules board as the
    only VGA card, which also settles the caveat above.
16. **[Answered in part - the clean side's card observation (Q-2026-12-07-1) and black-box observations
    (emulator, 8 and 9 December 2026); open observation - card/bench; milestone 7]** (Q-2026-11-25-4,
    Q-2026-12-06-1) **The LPB and streams registers after a warm boot.** MMFF00 (LPB enable, bit 0) and MM81EC (streams FIFO allocation and
    thresholds) power up as 00000000h and 00003000h, and "Once enabled, the LPB is reset either by a
    system reset or via bit 4" (V+ 22). POST-49 has POST leave both at their power-on values without
    writing them. Not known: whether a warm boot (Ctrl-Alt-Del, or a restart from Windows after a
    driver used the LPB or the secondary stream) returns them to those values. Observable: both
    registers read after such a warm boot, before and after POST. Answered in part: after a reset that
    followed a driver session with the secondary stream on, the streams registers with a power-on value
    in V+ section 21, MM81EC among them, read that value and the others kept the driver's values; after
    a power-on they read the same values every time (the clean side's card observation with a ROM that
    writes none of them, Q-2026-12-07-1). So with POST-49 MM81EC reads 00003000h after a warm boot as
    well. Still open: MMFF00 after a warm boot. In the emulator four Trio64V+ BIOSes, including those of the two project boards, wrote MM81EC and no other Streams Processor register at POST (8, 9 and 11 December 2026). All set bit 15. Bits 16 and 18 varied. Examples of final MM81EC writes are 0000B000h and 00058000h. Three BIOSes wrote zero to MMFF00 and one left it untouched. The STB Powergraph 64 has 1 MB by the owner's choice since 9 December 2026. By the MM81EC description (VP-MEM-5, VP-MEM-6)
    0000B000h is the power-on 00003000h with bit 15 = 1, the RAS low time override (2.5 MCLKs in place
    of CR68 bit 2's 3.5 or 4.5); 00058000h gives all 24 slots to the primary stream with both
    thresholds 0, and sets bit 15, bit 16 (RAS precharge 1.5 MCLKs in place of CR68 bit 3's 2.5 or
    3.5) and bit 18 (EWS, 1-cycle EDO timing for LPB cycles). V+ 10.4 places the primary threshold two
    bits higher (bits 16-12) and the secondary one bit higher (bits 10-6), which reads the same value
    as primary threshold 24, the whole FIFO, and secondary threshold 0. The overrides must stay
    within the memory's data sheet; POST-49 keeps the power-on value (decision MM81EC-OBS, 16 December
    2026: the project ROM sets none of bits 15 to 18). Black-box observation (16 December 2026): read
    through the new MMIO (CR53 bits 4-3 = 01b, CR58 bit 4 = 1, CR40 bit 0 = 1, as in the clean side's
    reads of Q-2026-12-07-1) after POST with each board's own BIOS, the same after a cold and after a
    warm boot, MM81EC and MMFF00 read 0000B000h and 00000000h on the Hercules Terminator 64, 0FF1B000h
    and 00000000h on the STB Powergraph 64 (1 MB), and 0000B000h and 10000000h on both Trio64V2/DX
    boards (V2 4.1 redefines MM81EC; for the record only). None of these reads stopped the PC. On the
    STB Powergraph 64, with the screen off (SR01 bit 5 = 1), MM81EC was written with 00000000h,
    00003000h, 00018000h and the value read before, and read back after each: bits 27-20 read 1
    whatever was written, every other bit read what was written. So its own BIOS leaves 0001B000h in
    the bits that hold: the power-on 00003000h with bits 15 and 16 set. The emulator has that BIOS
    leave 00018000h (bits 13-12 = 0, both thresholds 0) with 1 MB of 1-cycle EDO; the card keeps the
    power-on threshold bits. Why is not settled. On the Hercules Terminator 64 the card value is the
    one the emulator gives. Black-box observation (12 December 2026): read through the
    Trio64-type window instead (CR53 = 10h, mode 03h, after POST with the boards' own BIOSes), a dword
    read of MM81EC at A000:81ECh stopped the PC on the STB Powergraph 64 (no keyboard; a hard reset was
    needed), and the Hercules Terminator 64 stopped in the same step, at that read or at MMFF00. V+
    15.3.1 places these registers in that window at CR53 bits 4-3 = 10b (decision MMIO-OLD), and for
    the Enhanced registers there it gives 16-bit reads and writes and 32-bit writes only, no 32-bit
    reads. It gives no access width for the LPB and Streams Processor registers there, and BEE8H
    index E bit 9, which it names for the 32-bit writes, "applies to programmed I/O accesses only and
    is a don't care for MMIO accesses" (page 20-19). The BIOSes above write MM81EC there at POST;
    part B MODE-153 has the mode set write it there too, never read it (decision VP-FIFO-4). Not
    checked: whether that write takes effect on the boards. Observable: MM81EC read through the new
    MMIO after such a mode set.
17. **[Answered - open question 5 with a black-box observation (emulator model of the 86C764-P and of the Trio64V+, 1 and 2 MB, 24 stock BIOS images of Trio64 and Trio64V+ boards, the boards' own BIOSes among them, 2 December 2026)]** (Q-2026-12-01-4) **SRA bit 7 at 57 MHz and above.** Allowed, as open question 5 records from the VRAM tests at 59.96 and 69.8 MHz on the V1-940. Most of the stock images that load an MCLK of 57 MHz or more leave SRA bit 7 = 1 after POST and after every mode set (03h, 12h, 13h, 100h-117h), and none of the 24 sets SR15 bit 7. Whether a BIOS should set it above 57 MHz is a project design choice (POST-20). The data book's clause for 55-57 MHz (SR15 bit 7 with SRA bit 7 when linear addressing is used, T64-MEM-4, VP-MEM-2) is not settled by these observations. It does not arise with the default MCLK, 54.89 MHz (decision MCLK-55, POST-23); for a build input from 55 to 57 MHz it is answered by the owner: the build skips that range (decision MCLK-SKIP, POST-23), so the clause never arises. Black-box observation (4 December 2026): at 55.93 MHz with SRA bit 7 = 1, SR15 bit 7 = 1 gave video memory errors through the banked window on the 86C764X and the 86C764-P, SR15 bit 7 = 0 passed.

    (Q-2026-12-18-1 and Q-2026-12-17-3 points 1-4, 20 December 2026, decisions SRA-OBS and
    SRA7-ALL) **Black-box observations.** After POST in mode 03h on the DSP-3364P, VI-941B
    and VI-940 with their own BIOSes (#456 M1), SRA bit 7 was set and SR15 bit 7 was clear.
    CR68 differed between boards. See question 4 for the clocks. In the emulator (Trio64,
    2 MB fast page) the same two bits held after POST and in 13h, unchained 13h, 12h, 03h,
    101h, 111h, 114h and 117h. CR58 and CR68 kept their POST values. CR60 differed between
    the VGA and VESA modes. In 114h CR54 read 98h (M = 19) on all three at their
    respective clocks.
    POST-20 sets SRA bit 7 at every MCLK, independent of write path, chip, memory type
    and size. The clean side's WRSOAK runs found no wrong byte at 69.80 and 59.96 MHz,
    cold and warm. Points 5 and 6 of Q-2026-12-17-3 remain open here.
18. **[Answered - owner decision SUBSYS-1, 4 December 2026; milestone 7]** Answer: the chip's own IDs,
    5333h:8901h (ROM-13). A black-box observation supports it: both of the project's Trio64V2/DX
    boards, from two makers (the GW503A and the ST775C rev C), show 5333h:8901h at configuration
    2Ch-2Fh with their makers' BIOSes (the dword at 2Ch reads 89015333h, 4 December 2026), so that
    value is what Windows 98 SE meets on them; Windows 98 SE ran on the card with it (open question 19). The project needs no vendor ID
    of its own for it, and the build has no input for the IDs. The question as asked:
    (Q-2026-11-29-2, part 2) **The subsystem IDs of the
    Trio64V2/DX image (ROM-13).** Bytes 40h-43h become, through the chip, the subsystem vendor ID and
    subsystem ID every program reads at configuration 2Ch-2Fh (POST-53). PCI 2.3 6.2.4 says
    subsystem vendor IDs "can be obtained from the PCI SIG and are used to identify the vendor of the
    add-in card", and that the subsystem ID is vendor specific; the V2 book leaves the bytes to the
    card vendor. The project has no vendor ID of its own. Choices: zero in both fields; the chip's own IDs
    (5333h:8901h; PCI 2.3 footnote 44: the same value in both fields when one company "builds both
    the silicon and the add-in card"); the card maker's IDs for each board, as a build input.
19. **[Answered in part - black-box observation; the rest deferred by scope]** With 5333h:8901h at
    configuration 2Ch-2Fh, Windows 98 SE's device installation recognises the card by that vendor,
    device and subsystem ID and installs its own display driver for the Trio64V2/DX automatically,
    with no driver disk (owner, 4 December 2026), and Windows 98 SE runs on the card, its display
    included. Whether a program behaves differently with another value
    (zero in both fields, or another maker's IDs) is not observed; after decision SUBSYS-1 no milestone needs
    it. The question as asked: (Q-2026-11-29-2, part 2) **Does any program
    depend on the subsystem IDs of a Trio64V2/DX?** Whether a display driver, a system BIOS or an
    operating system's device installation (Windows 98 SE's, for milestones 9 and 10) reads 2Ch-2Fh
    and behaves differently by the value is not known. Observable: the device the operating system
    installs and the driver it picks with the values of open question 18, on the GW503A.
20. **[Open observation - card/bench; milestone 7]** **4 MB on a Trio64V2/DX.** V2 4.1 reserves CR69
    bit 3 and CR6A bit 5 ("2 MByte maximum memory"), while the feature list says "Supports 1-, 2-, or
    4-MByte frame buffer (4 MBytes only with fast page/EDO DRAMs)" and 1.4 "the same DRAM options as
    the Trio64V+". POST-55 follows 4.1. A 4 MB Trio64V2/DX board, if one exists, would show which
    holds: CR6A bit 5 and CR69 bit 3 written and read back, and memory beyond 2 MB through the
    window. The project has no such board.
    **Black-box observation** (emulator, Trio64V2 model, 11 December 2026): With 4 MB in the model, two vendor BIOSes for the Trio64V2/DX report TotalMemory = 64 in 4F00h. They set VESA modes that need more than 2 MB and mark them as supported in 4F01h. The
    model decodes CR6A bit 5 as the Trio64V+ does, so this shows only that these BIOSes allow for 4 MB
    on the chip, not that the chip addresses it; that still needs a 4 MB board. Whether CR6A bit 5 and
    CR69 bit 3 keep a written 1 can be read on the project's two Trio64V2/DX boards (2 MB and 1 MB).
    Black-box observation (12 December 2026): on both boards (PCI revisions 06h and 04h, with their
    makers' BIOSes, in mode 03h) CR6A reads 80h after 00h is written and A0h after 20h, and CR69 80h
    after 00h and 88h after 08h; bit 7 of both reads 1 whatever is written. So CR6A bit 5 and CR69 bit
    3 hold a written value on these revisions; whether the chip addresses memory above 2 MB still
    needs a 4 MB board.
21. **[Answered in part - black-box observation; the rest open, card/bench]** (Q-2026-12-13-3) **The feature connector on the
    Trio64V+ boards.** (c) After POST and after AH=00h 03h, 12h, 13h and 4F02h 0101h (dot clock at or below 37.5 MHz)
    and 0103h, 0105h, 0111h, 0114h, 0117h (above it), with 1 and 2 MB, seven Trio64V+ BIOSes leave SRD bits 1-0 the same
    in every mode: 11b in five of them, the STB Powergraph 64's own BIOS among them, and 10b in two, the Hercules
    Terminator 64's own among them (emulator, 15 December 2026). The STB board shows its picture on the VGA connector
    with its own BIOS. POST-36e (SRD = 00h after POST) stands. Open: (a) whether each board routes the pins of V+
    table 12-3 to a connector and pulls EVIDEO, ESYNC and EVCLK up there; (b) whether SRD bits 1-0 = 11b with SR1C
    bits 1-0 = 00b, MMFF00 bit 0 = 0 and CR67 bits 3-2 = 00b is enough for the connector to carry the mode's video
    signal; (d) the 32-bit PD bus restriction with the LPB connector on 2 MB. No milestone needs the feature connector.

    (Q-2026-12-17-1, 20 December 2026; decision SRD-LPB) **SRD and DDC, black-box observation
    (emulator, the eight Trio64V+ BIOS images of the project, 1 and 2 MB, CR2F 41h and 54h).** SRD
    bits 1-0 read 11b in five images and 10b in three after POST and after 03h, 4F02h 101h, 111h and
    114h. In all eight images SRD bits 1-0 were clear during the MMFF20 transfer for 4F15h
    (BL = 00h or 01h) and had their entry value on return. With the
    clean side's card runs of 17 December 2026 (with SRD bit 1 = 1 SCL stayed high on both boards and
    no device answered), this is why VBE-131 clears the bits for the transfer. POST-36e now allows 11b
    on the Trio64V+ in LPB mode. Still open: (a), (b) and (d) above; they need the boards and a device
    on the connector.
22. **[Answered - black-box observation (decision STRAP-OBS, 16 December 2026)]** (Q-2026-12-15-1)
    **The strapped registers after POST with each board's own BIOS.** Black-box observations in
    mode 03h on the seven project boards, 3, 4, 12 and 16 December 2026. On the Trio64V+ and
    Trio64V2/DX boards the warm and cold readings agreed. The comparisons with varied inputs
    are emulator tests of 15 December. See open question 4 for the clocks.

    - CR36 bits 7-5 reflect the memory size found. Bits 4-0 kept the strapped values in the
      emulator. Bit 4 floats on the DSP-3364P with either ROM.
    - CR37 on the Trio64 tracked the straps. Readings varied between boots on the DSP-3364P
      and both VI-94x boards. On the two Trio64V+ boards the result did not track the straps.
    - On the GW503A, CR37 bit 2 was clear and PCI configuration 2Ch-2Fh read the subsystem IDs
      from CR81-CR84 (POST-53). On the ST775C bit 2 was set and the IDs came from the ROM.
      Both paths gave 5333h:8901h. CR81-CR84 on the ST775C remain unsettled. Three readers
      on 16 December agreed on zero across cold and warm boots. One earlier snapshot gave
      89015333h, as did the emulator. Do not infer the register contents from the PCI read.
    - CR68 tracked the straps on the DSP-3364P, VI-941B and both Trio64V+ boards. Some bits
      floated on the VI-941B. The VI-940 result was fixed. On both Trio64V2/DX boards bits
      3-2 were clear and the other bits tracked the straps in the emulator.
    - CR58 bit 7 is programmed. The two Trio64V+ cards disagreed. Do not treat it as a strap.
    - CR6B on the Trio64 and Trio64V+ cards read like CR59 and differed from the emulator
      write. On the Trio64V2/DX the emulator showed a write on only one of the two boards.
    - CR6F read 1Eh on both Trio64V+ and both Trio64V2/DX cards (bit 0 clear, LPB mode).
      The Trio64V2/DX card readings differed from the emulator write.
    - Apart from the size field and the retained strap bits, varying CR2F, memory size or
      type or running POST again made no difference in the emulator.
23. **[Open observation - card/bench, once the board is at hand; milestone 12]** **Support for the Trio64UV+ (86C767).** The UV+ book
    describes only what differs from the Trio64V+ (chip-rules "Inheritance"), and the chip has its own
    device ID, 8814h. What would POST need to support it? (a) Does it need different POST code from
    the Trio64V+, or only a different PCI data structure (device ID 8814h, as ROM-11 does for the
    Trio64V2/DX)? The UV+ book adds unified memory: a frame buffer of 0.5 to 2 MB taken from the top of
    system memory, CR36 bits 7-5 with a new size encoding and no 4 MB, arbitration and mode registers
    CR81-CR83, the system BIOS sizing and claiming the frame buffer, and a 66.67 MHz MCLK (chip-rules
    UV-SYS-1 to UV-SYS-6, UV-MEM-1, MEM-1). (b) Which Trio64V+ features does it add, and which does it
    remove or change, as seen by a program (memory sizes, MCLK range, the LPB and the feature connector,
    the streams processor, DDC)? (c) Must POST leave the memory size, the arbitration and the operating
    mode as the system BIOS set them, and what does POST observe on a board in UMA mode compared with
    one in test mode (CR82 bits 1-0 = 11b, a standalone Trio64V+)? Milestone 12 does not prescribe the
    mode: the board is run as it comes (decision M12-PASS). In scope since 18 December 2026
    (milestone 12, decision M12-CHIPS); a Trio64UV+ board with a socketed video ROM is available.
24. **[Open observation - card/bench, once the board is at hand; milestone 13]** **Support for the Aurora64V+ (86CM65).** A Trio64V+-class
    part with its own device ID, 8812h (AV section 23; PCI-IDS 5333:8812). The same questions as for
    the Trio64UV+ in question 23: (a) does it need different POST code from the Trio64V+, or only a
    PCI data structure with device ID 8812h; (b) which Trio64V+ features does it add (the AV book's
    dual display, the flat panel interface and its power management) and which does it remove or
    change, as seen by a program; (c) what must POST set up so that the CRT shows the picture, and
    which of that is a board input, as the GOP wiring is in open question 9? Milestone 13 is judged on
    the CRT; the flat panel is optional (decision M12-CRT). In scope since 18 December 2026
    (milestone 13, decision M13-AURORA); an Aurora64V+ board with a socketed video ROM is available.
Classified by the owner: every question below is labelled [Answered], [Project choice], [Open decision (owner)] or [Open observation - card/bench], or [Deferred by scope]. None blocks the clean side: it may write correct code with each question so labelled.

## Sources disagree, gaps

- **Trio64V2 memory size.** V2 4.1 makes CR69 bit 3 and CR6A bit 5 reserved, "2 MByte maximum
  memory"; the V2 feature list allows 4 MB with fast page or EDO DRAMs. POST-55 follows 4.1 (open
  question 20).
- **Trio64V2 SR1.** V2 4.1 lists "SR1 4" for the 3-HSYNC delay of the screen off, while its CR40 and
  CR66 rows name the screen-off bit SR1_5; bit 5 is the screen-off bit (T32/64 SR1). POST-59 reads
  bit 5.
- **Trio64V2 subsystem copy.** V2 3.8 step 4 says the BIOS copies C0040-C0043 to "CR81-CR83"; the
  table above it and the four bytes give CR81-CR84 (POST-53).

- **CR68, not CR6B (no disagreement).** The project's text copy of T32/64 read "bit 7 of CR6B" in
  sections 6.2 and 7.1 and "bits 1-0 of CR6B" in table 4-9 note 3. The printed pages read CR68 in all
  four places (checked against the page images, 20 December 2026): the text was an OCR error. The
  book places the bus size (bit 7) and the CAS/OE stretch (bits 1-0) in CR68 throughout, and CR6B is
  "reserved for use by the S3 BIOS" ([`fact-base/s3/chip-rules.md`](../chip-rules.md) T64-MEM-6). POST writes CR68 bits 3-0
  only as a per-board build input (POST-18) and never writes CR6B (CONV-10).
- **CR36 bits 7-5: strapped or written.** T32/64 5.1 says the S3 BIOS determines it and writes it,
  and that boards for an S3 BIOS need not strap PD7-5. POST-15 follows the data book. Bits 3-2 (type)
  are never written, as [`fact-base/common/clean-room.md`](../../common/clean-room.md) "The parts of the clean ROM" (item 1) and AGENTS.md say.
- **Power-on DCLK.** T32/64 9.2 says 25.125 MHz, the SR12 description 25.175 MHz (chip-rules
  "Datasheet errors"); POST does not depend on the difference.
- **SR15 bit 1.** REG-3 is cited from the Trio64V+ book; the Trio32/Trio64 book's SR15 description
  has the same sentence, so the rule is a Trio64 rule too.

## Emulator limits for these rules

The Trio64 model ([`src/emu/vgaemu.py`](../../../src/emu/vgaemu.py), `--chip 764`) starts every register at 00h (not the data
book's power-on values: CR40 is 00h there, not 30h), answers CR2D-CR30 and CR36 with fixed values
whatever is written (CR36: the strapped type and the `--vram` size), keeps BAR0 in CR59/CR5A, does not
model missing video memory, bus width, refresh or the PLLs (an MCLK load has no effect), executes no
graphics engine command and reads 9AE8h as an idle engine with an empty FIFO (0400h: bit 10 = 1, bit
9 = 0, the FIFO status bits 0; T32/64 GP_STAT; #382), and starts POST without AX = bus/device/function.
Rules about memory sizing, PLL loading and the engine can be checked there only as register writes,
not as effects.

## Tests to add (traceability)

- An emulator POST state test for `--chip 764`: after `m.post()`, every row of POST-36, SR15 bits
  0, 1, 5 (POST-24, POST-25), the lock (POST-8), CR59/CR5A against BAR0 (POST-11), CR58 bit 4 = 0
  (POST-13), 4AE8h = 0 (POST-31), no write to CR37, CR68, CR6B, CR6D-CRFF or to CR36 bits 4-0 (POST-14,
  POST-18, CONV-10, CONV-11), and the order of POST-40 from a write log.
- The POST stub passing AX = 0048h (POST-1) and a frozen tick during POST (CONV-6).
- An extension of `t_engine_init` to `--chip 764` (POST-32).
- A lock and index test over every INT 10h function, entered locked and unlocked with unusual
  3C4h/3CEh/3D4h indexes (CONV-8, CONV-9).
- A model with real memory sizes (POST-15 to POST-17).

## Missing documents

- The S3 Video BIOS and Utilities OEM Guide that T32/64 11.4 refers to (the coding of CR41/CR52 and
  the monitor information bits of CR37/CR68 in S3's BIOS). Confirmed 18 November 2026 (decision
  M1-OEMGUIDE): it is not needed for milestones 1-4 (CONV-10: the ROM does not code CR41/CR52) and is
  not expected to be received; revisit only if a later milestone wants those encodings.
