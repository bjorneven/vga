# DRAM power-up initialization of the test cards' memory chips (extract)

The video memory chips fitted on the project's Trio64-family test cards, and what each manufacturer's
data sheet requires after power-on before the memory may be relied on. The V53C16256H has its own
extract, [`v53c16256h-power-up-and-refresh.md`](v53c16256h-power-up-and-refresh.md); it is repeated in
the summary only so that the table covers every fitted part.

ASCII paraphrase and quotations of the cited pages for the leak reviewer. Prefer the PDF on any
conflict. Every source is a public manufacturer data sheet; nothing here comes from a BIOS image.

## Summary

| Part | Organization, page mode | Pause after VCC | Then, before proper operation | Again after a gap without RAS | Refresh |
| --- | --- | --- | --- | --- | --- |
| Hitachi HM514260A/AL | 256K x 16, fast page | 100 µs | at least 8 RAS-only refresh or CBR refresh cycles (8 CBR with the internal refresh counter) | not stated | 512 cycles / 8 ms (L version 128 ms) |
| Mitsubishi M5M44260CJ | 256K x 16, fast page | 500 µs | at least 8 RAS-only refresh or CBR refresh cycles; RAS may be cycled during the pause | 8 cycles after more than 8.2 ms of RAS inactivity | 512 cycles / 8.2 ms (self refresh -S versions 128 ms) |
| Toshiba TC514256AP/AJ/AZ | 256K x 4, fast page | 200 µs | 8 RAS cycles (8 CBR cycles with the internal refresh counter) | not stated | 512 cycles / 8 ms |
| Mosel Vitelic V53C16256H | 256K x 16, fast page | 200 µs | at least 8 cycles of any kind that contain a RAS clock | 8 cycles after a gap without clocks longer than the refresh interval | 512 cycles / 8 ms |
| Mosel Vitelic V53C16258H | 256K x 16, EDO | 200 µs | at least 8 cycles of any kind that contain a RAS clock | 8 cycles after a gap without clocks longer than the refresh interval | 512 cycles / 8 ms |

CBR is CAS-before-RAS refresh. The longest pause any fitted part requires is the Mitsubishi
M5M44260CJ's 500 µs; a single power-up requirement that holds for every card must use at least that
figure and at least eight RAS-containing cycles that are also refresh cycles of a kind every sheet
accepts (RAS-only refresh or CBR refresh; CBR also satisfies the two sheets that name it for the
internal counter).

## Hitachi HM514260A/AL, HM51S4260A/AL series

Source: Hitachi, "HM514260A/AL, HM51S4260A/AL Series, 262,144-Word x 16-Bit Dynamic Random Access
Memory", Hitachi America data book pages 124 to 144,
[`datasheets/dram/HM514260A.PDF`](../../../../datasheets/dram/HM514260A.PDF). The PDF is a scan without
a text layer; the quotation below was transcribed from the rendered page.

- Features (page 124, PDF page 1): "512 Refresh Cycles ... 8 ms; 128 ms (L-Version)".
- AC characteristics (page 129, PDF page 6): tREF, Refresh Period, maximum 8 ms; Refresh Period
  (L-Version), maximum 128 ms, all speed grades.
- Note 14 (page 132, PDF page 9), referenced from the AC characteristics heading:

> An initial pause of 100 µs is required after power up followed by a minimum of eight
> initialization cycles (RAS only refresh cycle or CAS before RAS refresh cycle). If the internal
> refresh counter is used, a minimum of eight CAS before RAS refresh cycles is required.

Notes 25 to 27 (self-refresh entry and exit) apply only to the HM51S4260A/AL self-refresh versions
and say nothing about power-up.

## Mitsubishi M5M44260CJ,TP-5,-6,-7,-5S,-6S,-7S

Source: Mitsubishi LSIs, "M5M44260CJ,TP-5,-6,-7,-5S,-6S,-7S, Fast Page Mode 4194304-Bit
(262144-Word by 16-Bit) Dynamic RAM",
[`datasheets/dram/M5M44260CJ.PDF`](../../../../datasheets/dram/M5M44260CJ.PDF).

- Description and Features (page 1): "512 refresh cycles every 8.2ms (A0~A8)"; "512 refresh cycles
  every 128ms (A0~A8)", the latter applicable to the self refresh versions (-5S, -6S, -7S).
- Timing requirements (page 5): tREF, Refresh cycle time, maximum 8.2 ms (128 ms for the self
  refresh versions), all speed grades.
- Note 6 (page 4), referenced from the timing requirements heading ("see notes 6,13,14"):

> An initial pause of 500 µs is required after power-up followed by a minimum of eight
> initialization cycles (RAS-only refresh or CAS before RAS refresh cycles).
> Note the RAS may be cycled during the initial pause. And 8 initialization cycles are required
> after prolonged periods (greater than 8.2ms) of RAS inactivity before proper device operation is
> achieved.

## Toshiba TC514256AP/AJ/AZ-70, -80, -10

Source: Toshiba, "TC514256AP/AJ/AZ, 262,144 Word x 4 Bit Dynamic RAM" (Tentative Data), data book
pages A-185 to A-201, [`datasheets/dram/TC514256AP.PDF`](../../../../datasheets/dram/TC514256AP.PDF).
The PDF is a scan without a text layer; the quotation below was transcribed from the rendered page.

- Features (page A-185, PDF page 1): "512 refresh cycles/8ms".
- AC characteristics (page A-189, PDF page 5): tREF, Refresh Period, maximum 8 ms, all speed grades.
- Note 6 (page A-190, PDF page 6), referenced from the AC characteristics heading:

> An initial pause of 200µs is required after power-up followed by 8 RAS cycles before proper
> device operation is achieved. In case of using internal refresh counter, a minimum of 8 CAS
> before RAS initialization cycles instead of 8 RAS cycles are required.

## Mosel Vitelic V53C16258H

Source: Mosel Vitelic, "V53C16258H, High Performance 256K x 16 EDO Page Mode CMOS Dynamic RAM,
Optional Self Refresh" (Preliminary), Rev. 3.8, November 1999,
[`datasheets/dram/V53C16258H.PDF`](../../../../datasheets/dram/V53C16258H.PDF).

- Features (page 1): "Refresh Interval: 512 cycles/8 ms".
- AC characteristics parameter 56 (page 7): tREF, Refresh Interval (512 Cycles), 8 ms, all speed
  grades, Note 17.
- Note 17 (page 7):

> An initial 200 µs pause and 8 RAS-containing cycles are required when exiting an extended period
> of bias without clocks. An extended period of time without clocks is defined as one that exceeds
> the specified Refresh Interval.

- Power-On (page 17):

> After application of the VCC supply, an initial pause of 200 µs is required followed by a minimum
> of 8 initialization cycles (any combination of cycles containing a RAS clock). Eight
> initialization cycles are required after extended periods of bias without clocks (greater than
> the Refresh Interval).
>
> During Power-On, the VCC current requirement of the V53C16258H is dependent on the input levels
> of RAS and CAS. If RAS is low during Power-On, the device will go into an active cycle and ICC
> will exhibit current transients. It is recommended that RAS and CAS track with VCC or be held at
> a valid VIH during Power-On to avoid current surges.

The text layer of this sheet carries the µ sign correctly (unlike the V53C16256H sheet, whose OCR
reads `200 ms`; see its extract).

## The controller: how the Trio64 refreshes

Source: S3, "Trio32/Trio64 Integrated Graphics Accelerators",
[`datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf`](../../../../datasheets/s3/pdf/358_357_86c732-86c764_trio32_64.pdf).

- Section 7.2, Display Memory Refresh (PDF page 46):

> The Trio32/Trio64 uses the standard CAS before RAS DRAM refresh method. The functional timing for
> this can be found in any standard DRAM data book.
>
> The number of refresh cycles performed per horizontal line is determined by bit 6 of CR11. If
> bit 2 of CR3A is set to 1, the number of refresh cycles per horizontal line is determined by the
> setting of bits 1-0 of CR3A. Refreshes are performed during the horizontal blanking period.

- CR11 bit 6, REF 3/5, Refresh Cycle Select (PDF page 143): 0 = three DRAM refresh cycles per
  horizontal line, 1 = five.
- CR3A bits 1-0, REF-CNT, Alternate Refresh Count Control (PDF page 176): refresh count 0, 1, 2 or 3,
  overriding CR11 bit 6 when CR3A bit 2 (ENB RFC) is 1. Power-on default of CR3A: 00h.

So the controller's refresh cycles are CAS-before-RAS cycles, issued only while the CRTC produces
horizontal blanking, at the programmed count per line; a count of 0 issues none.

## Notes for the specification

- The sheets differ in which cycles count. The two Vitelic sheets accept any cycle containing a RAS
  clock; the Hitachi and Mitsubishi sheets name RAS-only refresh or CBR refresh cycles; the Toshiba
  sheet says RAS cycles, and CBR cycles when the internal refresh counter is used. A sequence meant
  for every fitted part therefore uses refresh cycles, not ordinary reads or writes alone.
- Only the Mitsubishi sheet says RAS may be cycled during the pause; the others are silent on it.
- Only the Mitsubishi and Vitelic sheets repeat the eight cycles after a gap without RAS; the
  Hitachi and Toshiba sheets state the rule for power-up only.
- None of the DRAM sheets says how a memory controller produces the cycles; the Trio64 data book
  section above does. Initialization cycles are not memory-test results.
