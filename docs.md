# Documentation

Documentation and public information sources for the project: vendor data books, standards,
public reference texts, and the clean-room facts the BIOS and tools are written from.
[cleanroom.md](cleanroom.md) describes the clean-room distribution, [bios.md](bios.md) the ROM,
[tools.md](tools.md) the DOS tools and [features.md](features.md) what both do today.

## Directory structure

```
./
├── docs.md                      this file: contents and the catalogue of the reference texts
├── getting-started.md           the path for newcomers: emulator, ROM and tools, flashing, first test run
├── CONTRIBUTING.md              contributing by testing: profile a card with PROFILER, test the ROM
├── cleanroom.md                 the clean-room distribution's description of this repository
├── cleanroom-process.md         how the clean side, the dirty side and the leak reviewer work
├── milestones.md                where each milestone stands (pass conditions in fact-base/common/clean-room.md)
├── reinvga-banner.svg           the banner at the top of this file
├── fact-base/             the clean-room facts, split as the export splits them (12 December 2026)
│   ├── common/                  the general rules (the export's docs/)
│   │   ├── bios-rules.md        the BIOS rules (BDA-1, ...)
│   │   ├── clean-room.md        the clean-room process
│   │   └── cleanroom/
│   │       ├── allowlist.md     the files cleared for the distribution
│   │       ├── findings.md      the dirty side's check of our ROM
│   │       ├── freedos-1.4.md
│   │       ├── milestone-calls.md
│   │       ├── readings.md      the ranked information sources and reading order
│   │       ├── return-export.md the return export to the dirty side
│   │       ├── spec-a-post.md   specification A, the general rules: POST, conventions, option ROM
│   │       ├── spec-b-modeset.md  specification B, the general rules: mode set
│   │       ├── spec-c-vbe.md    specification C, the general rules: VBE 1.2
│   │       ├── spec-e-vbe2.md   specification E, the general rules: VBE 2.0 (a later milestone)
│   │       └── primary-extracts/  short extracts from the primary sources (standards, DRAM sheets)
│   └── s3/                      the rules of the S3 Trio64 family (the export's docs-s3/)
│       ├── 86c764-rom.md        the PoC option ROM notes (the export's docs/poc-rom.md)
│       ├── chip-rules.md        the chip rules
│       ├── cleanroom/
│       │   ├── spec-a-post.md   specification A, the S3 rules (each rule ID lives in one of the two halves)
│       │   ├── spec-b-modeset.md
│       │   ├── spec-c-vbe.md
│       │   ├── spec-e-vbe2.md
│       │   └── primary-extracts/  short extracts from the S3 data books
│       └── results/             the dirty side's bench logs of the boards with their own BIOSes
├── datasheets/
│   ├── dram/                    DRAM datasheets
│   └── s3/                      S3 graphics accelerator data books
│       ├── pdf/                 the original PDFs
│       └── markdown/            text conversions of the same documents (two of them as HTML)
├── docs/                        surveys: the INT 10h calls of DOS games and VESA programs;
│                                flashing.md: burning the ROM to a card's EEPROM
├── return/                      the questions to the dirty side and the return export
└── standards/                   standards and public reference texts (catalogue below)
    ├── vesa/                    VBE 1.2 (vbe12.txt) and VBE 2.0 (vbe20.pdf)
    ├── pci/                     the PCI Local Bus Specification 2.3 (pci23.pdf)
    ├── rbil-all/                Ralf Brown's Interrupt List, release 61
    ├── thoegersen/              VGADOC 4b by Finn Thøgersen, nine files
    └── VGATEST2.ZIP             an archived historical package from 1988, kept as-is
```

## Where to start

Read the catalogue below first, then
[`fact-base/common/cleanroom/readings.md`](fact-base/common/cleanroom/readings.md): the order
in which the clean room reads these sources, and the books that are not stored here. Standards and
data books come first, then the interrupt list and VGADOC.

## Third-party reference texts

This section is the catalogue of the copies in `standards/`. VGADOC sits under the VESA standards
and under Ralf Brown's Interrupt List.

### standards/thoegersen/

Nine files from VGADOC 4b by Finn Thøgersen (1991-95), copied unmodified (CRLF line endings). The
author's original site:
[Finn Thøgersen's VGADOC](https://web.archive.org/web/20081217030257/http://home.worldonline.dk/finth/)
(archived at the Wayback Machine).
Its licence, README.1ST, is included unmodified as it requires: the
information may be used in any project, the collection or a subset may be redistributed free of
charge with README.1ST, and the source must be credited. It is a subset, so it is not distributed
under VGADOC's name.

| File | Contents | Use here |
| --- | --- | --- |
| README.1ST | Licence and contact | Required with every copy |
| INTRO.TXT | Introduction, notation, terms | How to read the others |
| VGABIOS.TXT | The standard INT 10h functions (AH=00h-1Ch), in Ralf Brown's style | Interface reference for the standard VGA functions, the AH=1Bh state table and AH=1Ch |
| VGAREGS.TXT | The VGA registers | Register meanings |
| EGAREGS.TXT, CGA.TXT | EGA and CGA registers | The EGA and CGA modes (00h-07h, 0Dh-10h) |
| VESA.TXT | VBE 1.0-2.0 and 4F10 (VBE/PM) | Quick reference; the VESA standards in `standards/vesa/` decide |
| S3.TXT | S3 chips up to the Trio32/Trio64: IDs, extended CR and SR registers, PLLs, S3 INT 10h functions and mode lists of S3 boards | Cross-check of the data books and of the S3 mode numbers |
| PCI.TXT | PCI configuration mechanisms and the PCI BIOS (INT 1Ah B1xxh) | What POST uses to find the card |

Left out: the other vendors' chips, the monitor list, external clock and RAMDAC chips, and the
WHATVGA programs. The `phatcode.exe` that came in the downloaded archive is not part of VGADOC.

### standards/rbil-all/

Ralf Brown's Interrupt List, release 61 (16 July 2000), copied unmodified. The official source and
new releases: [www.cs.cmu.edu/~ralf/files.html](https://www.cs.cmu.edu/~ralf/files.html). Not public domain:
its notice (in `INTERRUP.1ST`, kept intact) permits use and redistribution in any way, including
conversion to another format, provided Ralf Brown's name and addresses, the contributor credits
and the release information are preserved; the credit requirement is waived for excerpts
totaling less than 2000 lines, and corrections are asked to go to the maintainer rather than be
distributed as modified lists. Programs contributed by others in the distribution keep their
authors' rights.

Of use here: `MEMORY.LST` (the BIOS data area, tables M0024-M0027, cited by
[`fact-base/common/bios-rules.md`](fact-base/common/bios-rules.md) BDA-1, BDA-14 to BDA-17),
`INTERRUP.A` (INT 10h, including AH=12h BL=30h-35h), `GLOSSARY.LST`, `BIBLIO.LST`. The reading
order is [`fact-base/common/cleanroom/readings.md`](fact-base/common/cleanroom/readings.md)
row 9; the list outranks VGADOC and is outranked only by the standards and data books.

### PCI ID database (external, not stored here)

The PCI ID database (`pci.ids`) is not copied into this repository; it is read from the PCI ID
Project's own service. Project site: [pci-ids.ucw.cz](https://pci-ids.ucw.cz/); the file:
[github.com/pciutils/pciids/blob/master/pci.ids](https://github.com/pciutils/pciids/blob/master/pci.ids);
the S3 vendor list (5333h) is browsable at
[admin.pci-ids.ucw.cz/read/PC/5333](https://admin.pci-ids.ucw.cz/read/PC/5333).

Of use here, as read from version 2026.11.09 (fetched 10 November 2026): the PCI vendor and device
IDs and names of the Trio64 family and its relatives, under vendor `5333` "S3 Graphics Ltd." -
`8811` 86c764/765 [Trio32/64/64V+], `8812` 86cM65 [Aurora64V+], `8814` 86c767 [Trio 64UV+], `8901`
86c775/86c785 [Trio 64V2/DX or /GX], `8904` 86c365, 86c366 [Trio 3D], `8a13` 86c360 [Trio 3D/1X],
86c362, 86c368 [Trio 3D/2X]. These are cited as PCI-IDS by
[`fact-base/s3/chip-rules.md`](fact-base/s3/chip-rules.md) (AV-ID-1, T3D-ID-1,
T3D2X-ID-1 and the ID rows). The vendor:device IDs are hardware facts, not vendor-BIOS or
vendor-driver material, so the database is a public source for the clean side (owner decision,
10 November 2026); reading order
[`fact-base/common/cleanroom/readings.md`](fact-base/common/cleanroom/readings.md).
