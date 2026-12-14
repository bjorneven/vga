# What DOS games ask of the ROM: INT 10h in 86Box, 27 November 2026

The INT 10h calls of about 80 DOS games (90 recordings), logged with VGALOG on the clean ROM 0.1.29
(`reinVGA-0.1.29-8362ba97`) in 86Box, and what was found in them: which functions real programs
use, and whether any of them met a ROM fault. None did. Two follow-ups came out of it: the empty
ROM version field in VGALOG's files ([issue #170](https://github.com/reinvga/vga/issues/170),
pull request #171) and a question on VBE window B (Q-2026-11-27-3 in
[return/dirty-side-questions.md](../return/dirty-side-questions.md), pull request #172). The
recordings themselves are kept outside the repository, by the owner. A second run on 27 and 28
November 2026 added 406 recordings of shareware games from 1983 to 1992 ("Shareware games, 1983 to 1992" below);
it found one compatibility gap, the index the ROM keeps in 0040:008Ah. Popular demoscene
productions were run on 29 and 30 November 2026 ("Demoscene productions" below, issue #222);
they found one ROM bug, now fixed, and one missing feature.

## Setup

- 86Box: our fork (reinvga/86Box), run by the 86box-rein skill
  ([.claude/skills/86box-rein](../.claude/skills/86box-rein/)) from a worktree of main 5f5b137,
  whose ROM image equals the 0.1.29 build of main. Before each recording the skill's check and
  `verify` passed: C0000h-C7FFFh held the clean ROM and no other video ROM was in the ROM set.
- The machine: a scratch copy of the owner's VM `rein3_win98`: DFI K6BV3+ (VIA MVP3, Award BIOS),
  AMD K6-2 at 550 MHz, 64 MB, S3 Trio64 PCI with the clean ROM, `time_sync` off.
- The system: Windows 98 SE's MS-DOS 7.1, started with "Command prompt only": HIMEM,
  `EMM386 NOEMS`, CuteMouse 2.1b4, then `VGALOG /M` in AUTOEXEC.BAT (VGALOG 1.0.2-b5b8a5a4, and
  for the last 44 recordings the build of pull request #171). Each game was started from a fresh
  boot through the menu of the VM. Where a game offers graphics cards, each of CGA, EGA and VGA it
  offers was recorded.
- Input: keys sent through the automation socket, held 300 ms each; Theme Park was steered with
  the mouse, Indianapolis 500 played by the owner.

## Method

VGALOG /M keeps the last 1024 INT 10h calls (4096 with /XL) in a ring in memory, and counts the
text and pixel calls (AH=02h, 03h, 08h, 09h, 0Ah, 0Ch, 0Dh, 0Eh, 13h) without keeping them. The
ring was read from the guest's memory while the game ran, through the automation socket, and
written in the layout of a `VGALOG /D` file (the header of
[src/tools/vgalog/vgalog.asm](../src/tools/vgalog/vgalog.asm)). The calls of the boot are in the
recordings too.

## The games

| Game, choice | Calls | Modes set | Screen |
| --- | --- | --- | --- |
| 4D Sports Boxing, to its gym screen | 12 | 03h, 13h (AX=1012h) | right |
| Alley Cat | 8 | 04h | right, in play |
| The Ancient Art of War, CGA | 41 | 04h | right |
| The Ancient Art of War, EGA | 17 | 0Dh | right |
| BattleTech: The Crescent Hawk's Revenge, EGA | 3 | 02h, 0Dh | right |
| Blues Brothers, option 1 (EGA) | 8 | none | the game's RUNME exits at once |
| Blues Brothers, option 2 (VGA) | 8 | 0Eh, 0Dh | right |
| Blues Brothers, option 3 (the intro), no Sound Blaster | 12 | 13h, 03h, 13h | right |
| Captain Comic | 35 | 0Dh | right |
| CD-Man | 10 | 10h, 03h (350 lines, its own font) | right |
| Colonization, its intro | 1 | 13h | right |
| Commander Keen 1-5 | 15-29 | 0Dh | right |
| Conquests of Camelot (EGA) | 3 | 0Dh | right |
| Day of the Tentacle | 6 | 13h | right |
| Defender of the Crown, any other key (EGA) | 13 | 0Dh | right, to the "insert reel two" stop |
| Defender of the Crown, F1 (CGA) | 11 | 04h | right (palette 0, low intensity, as asked) |
| Descent 1.0 | 4 | 13h | right |
| Descent 1.0, `VGALOG /M /XL`, intro and a minute of the demo | 4 | 13h | right |
| Doom, Doom II (demo) | 3 | 03h, 13h | right |
| Double Dragon, 0 (CGA) and 2 (EGA), into play | 6 | 02h, 04h, 05h; with EGA 0Dh in play (the title is CGA for both) | right |
| Dragon's Lair II, into play | 5 | 01h, 03h, 0Dh | right |
| DuckTales | 401 | 0Dh (page flips, AH=05h) | right |
| Duke Nukem 3D | 3 | 03h, 13h | right |
| Egaroids | 948 | 10h (page flips, AH=05h) | right |
| Epic Pinball | 15 | 13h, 03h, 13h | right (the game makes 480 lines) |
| FastDoom, Doom and Doom II | 2 | 03h, 13h | right |
| Ghosts 'n Goblins | 1 | 0Dh | right |
| Golden Axe, 1 (EGA), 2 (CGA), 4 (VGA), to the player choice | 3-4 | 0Dh; 04h; 13h | right |
| Heretic, its title | 18 | 13h | right |
| HHM, Paratrooper, Sopwith, Zaxxon | 1-3 | 04h | right |
| Home Alone 2 | 9 | 13h | right |
| Home Alone, through HACRACK | 15 | 13h | right |
| The Incredible Machine | 10 | 12h | right; the game blanks below line 399 (below) |
| Indianapolis 500 again, `VGALOG /M /XL` loaded after the boot, played by the owner to the exit | 10 | the same calls: play adds none | right |
| Indianapolis 500, its crack intro | 3 | 0Dh | right |
| Indianapolis 500, played by the owner for about 3.5 minutes, to the exit | 14 | 0Dh, 03h, 0Dh (AX=1012h), 03h | right |
| Jones in the Fast Lane | 20 | 13h | the professor's face garbled: the game fails on CPUs faster than a 486 at 20 MHz (owner) |
| King's Quest (SCI, EGA) | 3 | 0Dh | right |
| King's Quest II, III (AGI) | 11, 36 | 0Dh (scrolls, AH=06h; text calls counted) | right |
| King's Quest IV | 3 | 0Dh | right, to its copy protection question; unanswered, the game goes back to mode 03h and quits |
| King's Quest IV, the 1988 release | 3 | 0Dh | right |
| King's Quest V, VI | 6, 3 | 13h (AX=1017h) | right |
| Lemmings, VGA | 18 | 03h, 0Dh, 90h | right |
| Lotus III | 2 | 13h | the game stops at once with a divide overflow: too fast a CPU, as far as can be told |
| Mario | 38 | 13h, 03h, 13h | right |
| Mario's Time Machine | 7 | 13h | right |
| Micro Machines 2, its intro | 2 | 13h | right |
| Micro Machines, to its code card question | 21 | 10h, 0Eh, 13h (AX=1000h, 1012h) | right |
| Moon | 0 | none: the game programs the card itself, the BIOS mode stays 03h | right |
| Out Run, 1 (CGA) and 3 (EGA/VGA), in play | 7, 6 | 04h; 0Dh (AX=1002h, 1130h) | right |
| Pakman | 13 | 02h, 03h, 04h | right |
| Pizza Connection | 9 | 13h | right |
| Police Quest III | 6 | 13h, 03h, 13h | right |
| Ports of Call | 143 | 13h (palette fades, AX=1012h) | right |
| Prince of Persia, its title | 3 | 13h | right |
| Railroad Tycoon, 1) VGA | 3 | 03h, 0Dh | black: the game fails to run (EGA too) |
| Railroad Tycoon, 5) CGA | 3 | 03h, 04h | right |
| Rise of the Triad (shareware 1.0), to its menu | 4 | 03h, 13h | right |
| Sam & Max Hit the Road | 3 | 13h | right, to its copy protection screen |
| The Secret of Monkey Island (EGA) | 2 | 0Dh | right |
| SimCity 2000, the first seconds | 52 | VBE 101h | right |
| SimCity 2000, the same run later (the ring holds the last 1024 of 1432 calls) | 1432 | none in the ring | right |
| Ski or Die | 5 | 0Dh | right |
| Space Quest I (VGA) | 6 | 13h, 03h, 13h | right |
| Space Quest II (AGI) | 8 | 0Dh | right |
| Space Quest III | 3 | 0Dh | right |
| Space Quest IV, V | 3 | 13h (AX=1017h) | right |
| Spacewar | 2 | 06h | right |
| Summer Games II | 16 | 04h | right |
| Theme Park, through its menus into a park | 11 | 13h, 03h, 13h | right |
| Transport Tycoon, Transport Tycoon Deluxe | 6 | VBE 101h | right |
| Warcraft, in play | 4 | 13h | right |
| Winter Games | 2 | 04h | right |

Not recorded: Krondor (the first part of its archive is missing), Wizball (its loader makes no
INT 10h call and hangs; it seems to want its floppy), FastDoom with Plutonia and TNT (skipped),
Descent in a VESA mode (version 1.0 has none).

## The functions used

3741 calls logged, 3333 of them kept (the ring holds the last 1024, or 4096 with /XL). Modes 01h,
02h, 03h, 04h, 05h, 06h, 0Dh, 0Eh, 10h, 12h, 13h and 90h (10h without the clear), VBE 101h; AH=01h,
05h, 06h, 0Bh, 0Fh; AX=1000h-1003h, 1012h, 1013h, 1017h; AX=1103h, 1110h, 1130h; AH=12h with BL =
10h, 30h, 36h; AH=1Ah; VBE 4F00h, 4F01h, 4F02h, 4F05h. Counted, not logged: AH=02h, 03h, 08h, 09h,
0Eh. No call came back with the carry flag set, and every VBE call but the window B ones answered
004Fh.

## Findings

- No ROM bug. Each picture that looked wrong was the game's doing:
  - Defender of the Crown in CGA is green and brown: the game asks for palette 0 at low intensity
    (AH=0Bh BH=01h BL=00h, then BH=00h BL=00h), and its stones use colour 1.
  - The Incredible Machine shows 640x448 or less in 86Box: the game writes CR15 = 8Fh after the
    mode set, so the vertical blank starts at line 399. The ROM's mode 12h sets CR15 = E7h
    (checked in the emulator).
  - Jones in the Fast Lane, Railroad Tycoon in VGA and EGA, Blues Brothers option 1: the games.
- Calls nobody answers, which the games pass by: AH=F4h and F5h (The Incredible Machine; the EGA
  register interface, which a driver such as EGA.SYS gives, not the BIOS), AH=E0h (Lemmings) and
  AH=12h BL=08h (Blues Brothers), not standard functions. The ROM leaves them as given.
- AH=0Bh BH=01h in mode 0Dh (Defender of the Crown, EGA) changes 0040:0066h only, as
  [src/rom/vga/palette/cgapal.inc](../src/rom/vga/palette/cgapal.inc) chooses; the game sets its colours
  with AX=1002h afterwards.
- SimCity 2000 pairs every window A bank change (4F05h BX = 0000h) with the same change for window
  B (BX = 0001h), which the ROM refuses with AX = 014Fh as VBE-32 and VBE-50 ask: 16 of the first
  32 4F05h calls, 512 of the last 1024. The game draws through window A. Question Q-2026-11-27-3 in
  [return/dirty-side-questions.md](../return/dirty-side-questions.md).
- Descent draws without the BIOS once in mode 13h: a minute of its demo with `/XL` added no call.
- Heretic looks for other makers' cards: AX=6F00h, AX=5F00h and AH=12h BL=80h, none a function of
  this ROM, which leaves them as given; Indianapolis 500's crack intro calls AH=12h with BL=00h,
  also not a function. Both go on with the standard VGA calls.
- Double Dragon draws its title in CGA mode 04h whatever card is chosen, and switches to mode 0Dh
  when play starts with EGA chosen.
- VGALOG left the ROM version field of its files empty with our ROM, which has no "Vers" text in
  its first 256 bytes: issue #170, fixed by pull request #171, whose build made the last 44
  recordings.

## Shareware games, 1983 to 1992

The owner's shareware collection, one numbered folder per game in each year's folder, copied to
`C:\SHAREWARE` (in DOS without long names `C:\SHAREW~1`). Recorded: the first 20 folders of each year,
and for 1990, 1991 and 1992 the first 100; 406 recordings. Setup as above, with these differences:

- The CPU at 100 MHz instead of 550 MHz (the owner's choice, to cut the games' speed faults).
- No choices made by hand: each game was started from a fresh boot with the command its folder
  suggests, then given Enter, Space and Enter. Games 1 to 20 ran 19 s, games 21 to 100 30 s, with a
  screenshot after each key. Many games stop at their first question or exit on a key, so the
  recordings hold mostly the start of each game.
- Not recorded: folders with only an installer (20, all in 1990 to 1992), only BASIC source (Square,
  Carlson's Icosahedron) or no program (Chinese Checkers 2.1).

| Year | Recordings | Calls logged | Modes set |
| --- | --- | --- | --- |
| 1983 | 8 | 1060 | 02h, 03h |
| 1984 | 20 | 24496 | 01h-04h, 06h |
| 1985 | 20 | 4603 | 00h-07h |
| 1986 | 19 | 2584 | 01h-05h, 10h |
| 1987 | 20 | 5755 | 01h, 02h, 04h-06h, 10h |
| 1988 | 20 | 1701 | 01h, 02h, 0Dh, 10h, 12h |
| 1989 | 20 | 703 | 01h-04h, 0Dh, 10h, 12h, 13h |
| 1990 | 97 | 3784571 | 01h-04h, 0Dh, 0Eh, 10h, 12h, 13h |
| 1991 | 93 | 923588 | 01h-04h, 0Dh, 10h, 12h, 13h |
| 1992 | 89 | 8237 | 01h-04h, 0Dh, 0Eh, 10h, 12h, 13h, 8Eh |

4757288 calls logged in all, 37876 of them kept. Most of the count is a few games that call one
function in a loop: Crossword Creator 4.20 asks AH=0Fh about 2 million times in 30 s, Loyd sets the
cursor shape (AH=01h), Cipher cycles colours with AX=1010h, Dueling Starships (1984) sets the CGA
palette (AH=0Bh) 22056 times. The functions: the modes above (8Eh: 0Eh without the clear); AH=01h,
05h, 06h, 07h, 0Bh, 0Fh; AX=1000h-1003h, 1010h, 1012h, 1013h, 1015h, 1017h; AX=1100h, 1104h, 1111h,
1112h, 1122h-1124h, 1130h; AH=12h with BL = 10h, 30h, 31h, 33h, 36h; AH=1Ah, 1Bh, AX=1C00h; VBE 4F00h
and 4F03h (both answered 004Fh). Counted, not logged: AH=02h, 03h, 08h, 09h, 0Ah, 0Dh, 0Eh, 13h. No
call came back with the carry flag set.

Findings:

- Fallout! (1991, twice, and 1992) stops with "A Color VGA or MCGA video card is required to run
  FallOut". It calls AX=1A00h, which answers BX = 0008h (VGA, colour display), but then reads
  0040:008Ah itself and wants at least 7 there (its code, unpacked from its LZEXE 0.91 file:
  `call` to a routine doing `mov ax,1A00h / int 10h / mov al,[0040:008Ah]`, then `cmp ax,7 / jnl`).
  The ROM of these recordings (0.1.29) kept 00h there: its DCC table had one entry, VGA with a colour display, at index 0
  ([src/rom/vga/tables/tables.inc](../src/rom/vga/tables/tables.inc), `post_bda` in
  [src/rom/s3-trio64/post/s3state.inc](../src/rom/s3-trio64/post/s3state.inc)). RBIL's tables M0039 and M0040, our
  sources, give the table's layout but not where in it an entry sits, so the one-entry table met
  them; a program that reads the index directly expects a longer table with the VGA entry further
  down. A compatibility gap: [issue #176](https://github.com/reinvga/vga/issues/176); the entries
  and their order are asked in Q-2026-11-28-1 (pull request #177). The answer (TAB-22, BDA-18,
  decision DCC-IBM) gives IBM's 16-entry table with the VGA colour entry at 0Bh; ROM 0.7.2 has it,
  and leaves 0Bh in 0040:008Ah after POST: in 86Box both the 1991 and the 1992 Fallout! reach
  their level menu (28 November 2026).
- No other ROM fault. The pictures that looked wrong, or the games that stopped, were the games:
  - Googol Math Games 3.3: "Division by zero in module MENU at address 04CD:0351". The routine it
    calls counts the loops of a delay for 18 timer ticks and divides 500 times the count by 100;
    above 13107 loops a second the quotient no longer fits 16 bits. Googol 2.1 runs.
  - Animated Memory Game (GRASP runtime): the screen stays black. The BIOS data area is overwritten
    from 0040:0000h (the COM port words read FC00h, the columns and the rows 0, the timer tick stops
    at 3F00h) before its last calls, so its AH=0Fh honestly returns columns 0 and mode 0. Animated
    Math and Animated Shapes, the same runtime with the same INT 10h calls, run.
  - Speed or file faults: IBM PC Conference Chess (divide overflow), Arctic Adventure (runtime error
    200), Battle Ground's BG.COM (a garbled title, then "Too many files"), Corewar (wants its
    COREWAR.CFG), Dr. Sleeptite (drive A), 3D Ball Blaster (wants 1936 KB of XMS), Caves of Thor
    (stays at its "Loading" screen), several "File not found" from BASIC runtimes.
  - No INT 10h call at all: MS-Trek, Disk Crash and Econland-2001 (they write to the screen
    themselves), Galactix 1.0B (it wants its INSTALL run), Dr. Sleeptite and 3D Ball Blaster (above),
    and Crystal Ball, where the archive tool ARCE.EXE was started instead of the game.
- Calls nobody answers, passed by unchanged: AH=F4h and F5h (the EGA register interface of a driver
  such as EGA.SYS; 31 games), AH=EFh (74 games; in RBIL a call of MSHERC.COM, the Hercules graphics
  driver of Microsoft's compilers) and AH=EEh, AH=70h, 6Fh and 5Fh (other makers' card probes, the
  GRASP runtime and Gamblers & Money Grubbers), AH=51h (Battle Ground). None is a function of this
  ROM.

## Demoscene productions

Eleven popular DOS demos and intros, run in two batches with every INT 10h call logged by VGALOG
(`/M` or `/M /XL`). Full notes are in [issue #222](https://github.com/reinvga/vga/issues/222). The
demos are black boxes: only their INT 10h calls and their screens were looked at.

- Setup, run 1 (29 November 2026): ROM 0.8.3-4214524a (main bc4aa6d), our 86Box fork with the S3
  Trio64 PCI and the "reinVGA Trio64" BIOS choice, a scratch copy of the rein_1 VM (MS-DOS 7.1).
  TUBE and PULS ran on the i420EX board (iDX4-100); Heaven Seven and Second Reality ran on the DFI
  K6BV3+ (K6-2/400), because Heaven Seven needs MMX.
- Setup, run 2 (30 November 2026): ROM 0.8.4-90fea1f2 (main eaed33b), the same card on the DFI
  K6BV3+, without EMM386 (Stash refuses v86 mode) and with a PS/2 mouse and CTMOUSE. VGALOG's
  ring was read from guest memory after each demo, so a demo that does not exit still gives its
  log.
- After every boot, C0000h was checked to hold the clean ROM. "No sound" was chosen in every
  setup.

| Demo | INT 10h calls | Result |
| --- | --- | --- |
| TUBE (baze, 256 bytes, 2001) | mode 13h only | right |
| PULS (Rrrola, 256 bytes, 2009) | mode 13h only | right; leaves 13h on at exit (its design) |
| Memories (HellMood, 256 bytes, 2020) | AH=0Fh, mode 13h | right; leaves 13h on at exit (its design) |
| Second Reality (Future Crew, 1993) | AX=1A00h, AH=0Fh, AX=1130h, modes 13h, 0Dh, 0Eh, 03h | full run, every part right, back to DOS |
| FastTracker 2.09 (Triton, 1998) | AX=1A00h, AH=0Fh, AX=1130h, mode 13h, then its own registers | its own 640x400 interface and the mouse right |
| Stash (The Black Lotus, 1997) | 4F00h, 4F01h 100h-10Eh, 4F02h 10Eh, about 25,000 4F05h (window A, banks 0 and 1 a frame), mode 03h at the end | full run, every part right, back to the prompt with its end text |
| State of Mind (Bomb, 1998) | 4F00h, 4F0Ah (not in VBE 1.2, answered 0100h; it goes on), 4F01h 100h-117h, 4F02h 10Eh, no 4F05h (it banks through the window function, as far as the calls show), 4F02h BX = 0003h at the end | every part right; at the end the screen stayed in 10Eh: bug #223, fixed in ROM 0.8.5 |
| Heaven Seven, DOS build (Exceed, 2000) | 4F00h, 4F01h for every listed mode, no 4F02h | stops with "VESA error": no linear frame buffer mode (#224) |
| Kkowboy (Blasphemy, 1999) | 4F00h, 4F01h 100h-117h, no 4F02h | stops with "no suitable modes available" (#224) |
| Moral Hard Candy (Blasphemy, 1999) | as Kkowboy | stops with "no suitable video modes available" (#224) |
| Area 5150 (CRTC and Hornet, 2022) | AH=0Fh only, then its own CRTC writes | garbage picture, as expected: it needs an IBM PC with a real CGA at 4.77 MHz |

Findings:

- **One ROM bug, [issue #223](https://github.com/reinvga/vga/issues/223):** 4F02h refused the
  standard VGA modes (BX = 0003h), which VBE 1.2 allows. State of Mind sets mode 3 that way when
  it ends, so DOS came back in 10Eh. Fixed in ROM 0.8.5 (pull request #227).
- **One missing feature, [issue #224](https://github.com/reinvga/vga/issues/224):** Heaven Seven,
  Kkowboy and Moral Hard Candy find no usable mode in our VBE 1.2 list. Under UniVBE 6.7 (a
  diagnostic only), Heaven Seven sets a 640x480 mode and the two Blasphemy demos set 512x384 at 32
  bits a pixel, all through the linear frame buffer (4F02h bit 14), and then run. The ROM offers VBE
  1.2 with banked modes only, by design; VBE 2.0 is asked as Q-2026-11-29-1.
- **No BIOS text or pixel output in a VESA mode:** Stash and State of Mind draw 10Eh themselves
  ([vesa-survey.md](vesa-survey.md)).
- **Card:** the demos have been run in 86Box only, not on a card.
