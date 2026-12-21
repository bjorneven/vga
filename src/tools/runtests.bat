@rem RUNTESTS.BAT - a test run with the tools of the clean-room distribution only: VALIDATE,
@rem S3TESTS, VBESHOW /R, VGASHOW /R, EGASHOW /R and CGASHOW /R, each with /V /S, under VGALOG /M
@rem /XL, with a VGAREGS snapshot before each tool and at the end. Files left in the current folder:
@rem VALIDATE.LOG, S3TESTS.LOG, VBESHOW.LOG, VGASHOW.LOG, EGASHOW.LOG, CGASHOW.LOG, the .DBG files,
@rem DDCREAD.LOG, S3_MCLK.LOG, PROFILE.TXT, VGAREGS.TXT, VGALOG1.BIN (VALIDATE), VGALOG2.BIN (VBESHOW), VGALOG3.BIN (VGASHOW), VGALOG4.BIN
@rem (EGASHOW), VGALOG5.BIN (CGASHOW), VGALOG6.BIN (S3TESTS) and VGALOG.BIN (after the tests). The
@rem numbers 1-3 match the project's full run (RUNALL.BAT on the dirty side), which writes
@rem VGALOG0.BIN for a tool that does not cross; EGASHOW and CGASHOW came later (25 November 2026)
@rem and take the next numbers, S3TESTS (split out of VALIDATE, issue #253, 2 December 2026) 6. It
@rem runs right after VALIDATE: the two together make the checks VALIDATE made alone before.
@rem DDCREAD (issue #282) runs last, outside VGALOG (it makes no BIOS call), into DDCREAD.LOG: the
@rem EDID a DDC2 monitor gives through MMFF20 on the Trio64V+ and V2; on a Trio64 it exits 1 and
@rem the run goes on.
@rem S3_MCLK runs next, report only (no switch: it changes nothing), into S3_MCLK.LOG: the chip,
@rem the memory size and type and the memory clock (SR10/SR11) as POST left it, so each run's
@rem archive says which MCLK the card ran at. It runs before VGALOG is loaded, so its VBE 4F00h
@rem call is not in VGALOG1.BIN; when it finds no chip it exits 1 and the run goes on.
@rem PROFILER /N runs before it, into PROFILE.TXT (issue #431): the board profile as key=value
@rem lines, with the label as the card name and no questions, the date, the chip, PCI and subsystem
@rem IDs, CR36/CR37/CR68, the memory, the MCLK and our ROM's CRC-32 and build line, so a program can
@rem tell from the archive alone which card and which ROM ran. Like S3_MCLK it runs before VGALOG.
@rem At the end they are packed with ZIP.EXE (Info-ZIP) into a new archive in RESULTS, one file to
@rem copy back, named by NEXTNAME.COM before the tests: the chip code read from the card and one
@rem more than the highest number already there for it (RESULTS\764P_001.ZIP, then 764P_002.ZIP),
@rem so an earlier run's archive is never overwritten. NEXTNAME writes the name to ZIPNAME.BAT.
@rem The names go to ZIPLIST.TXT first and one ZIP call packs them all (-@ reads the names from
@rem its input): Info-ZIP Zip 3.0 (FreeDOS's ZIP package) stops with "Zip file structure invalid"
@rem when a second call adds to the archive the first made (test machine run 764P_038 and DOSBox-X,
@rem 20 December 2026; Zip 2.32, used before, gave Invalid Opcode under FreeDOS),
@rem and the names of all files do not fit in one command line (127 characters).
@rem RUNTESTS label: the words after RUNTESTS name the card (for example RUNTESTS DSP-3364P 2MB 70MHz)
@rem and go to CARD.TXT, which is packed too. The label is optional: without it CARD.TXT says
@rem "no label" and the run goes on (the chip code in the archive's name and the logs still say
@rem which chip ran). RUNTESTS stops before any test when NEXTNAME finds no name (RESULTS holds
@rem the chip's 999).
@rem The gate, the first thing it runs (issue #502, as WRENCH's): NEXTNAME /R names nothing and ends
@rem with exit code 2 unless the video ROM at C000h is ours (the "Build reinVGA-" line of our
@rem sign-on), and then RUNTESTS stops: no test, no file, no RESULTS folder. The run is for our ROM.
@rem Echo stays on, so the screen shows each tool as it runs (VGALOG, VGAREGS, the tests, ZIP). The
@rem rest (the IF, CALL, GOTO and SET lines, the file shuffling) starts with @ and is not shown,
@rem and the messages are @echo lines, so each is printed once without its echo command.
@rem CARD.TXT is written behind a GOTO, not by two IF lines: COMMAND.COM opens the file of a
@rem redirection on an IF line even when the condition is false, so a second IF line emptied it
@rem (seen in FreeDOS in 86Box, 27 November 2026).
@nextname /R
@if errorlevel 2 goto notours
@if errorlevel 1 goto noname
@if not exist zipname.bat goto noname
@if not exist results\nul md results
@call zipname
@if "%1"=="" goto nolabel
@echo %1 %2 %3 %4 %5 %6 %7 %8 %9 > card.txt
@goto labelled
:nolabel
@echo no label > card.txt
:labelled
PROFILER /N %1 %2 %3 %4 %5 %6 %7 %8 %9 > PROFILE.TXT
S3_MCLK > S3_MCLK.LOG
vgalog /M /XL
@if exist vgaregs.txt del vgaregs.txt
vgaregs before tests
vgaregs before VALIDATE
VALIDATE /V /S > VALIDATE.LOG
vgalog /D
@if exist vgalog1.bin del vgalog1.bin
@if exist vgalog.bin ren vgalog.bin vgalog1.bin
vgalog /U
vgalog /M /XL
vgaregs before S3TESTS
S3TESTS /V /S > S3TESTS.LOG
vgalog /D
@if exist vgalog6.bin del vgalog6.bin
@if exist vgalog.bin ren vgalog.bin vgalog6.bin
vgalog /U
vgalog /M /XL
vgaregs before VBESHOW
VBESHOW /R /V /S > VBESHOW.LOG
vgalog /D
@if exist vgalog2.bin del vgalog2.bin
@if exist vgalog.bin ren vgalog.bin vgalog2.bin
vgalog /U
vgalog /M /XL
vgaregs before VGASHOW
VGASHOW /R /V /S > VGASHOW.LOG
vgalog /D
@if exist vgalog3.bin del vgalog3.bin
@if exist vgalog.bin ren vgalog.bin vgalog3.bin
vgalog /U
vgalog /M /XL
vgaregs before EGASHOW
EGASHOW /R /V /S > EGASHOW.LOG
vgalog /D
@if exist vgalog4.bin del vgalog4.bin
@if exist vgalog.bin ren vgalog.bin vgalog4.bin
vgalog /U
vgalog /M /XL
vgaregs before CGASHOW
CGASHOW /R /V /S > CGASHOW.LOG
vgalog /D
@if exist vgalog5.bin del vgalog5.bin
@if exist vgalog.bin ren vgalog.bin vgalog5.bin
vgalog /U
vgaregs before DDCREAD
DDCREAD > DDCREAD.LOG
vgalog /M /XL
vgaregs after tests
vgalog /D
vgalog /U
@echo validate.log> ziplist.txt
@echo s3tests.log>> ziplist.txt
@echo vbeshow.log>> ziplist.txt
@echo vgashow.log>> ziplist.txt
@echo egashow.log>> ziplist.txt
@echo cgashow.log>> ziplist.txt
@echo validate.dbg>> ziplist.txt
@echo s3tests.dbg>> ziplist.txt
@echo vbeshow.dbg>> ziplist.txt
@echo vgashow.dbg>> ziplist.txt
@echo egashow.dbg>> ziplist.txt
@echo cgashow.dbg>> ziplist.txt
@echo vgaregs.txt>> ziplist.txt
@echo vgalog.bin>> ziplist.txt
@echo vgalog1.bin>> ziplist.txt
@echo vgalog2.bin>> ziplist.txt
@echo vgalog3.bin>> ziplist.txt
@echo vgalog4.bin>> ziplist.txt
@echo vgalog5.bin>> ziplist.txt
@echo vgalog6.bin>> ziplist.txt
@echo ddcread.log>> ziplist.txt
@echo s3_mclk.log>> ziplist.txt
@echo profile.txt>> ziplist.txt
@echo card.txt>> ziplist.txt
zip -q -@ %ZIPNAME% < ziplist.txt
@echo RUNTESTS: the results are in %ZIPNAME%
@echo 
@goto end

:notours
@echo RUNTESTS: the video ROM is not the reinVGA ROM; the test run is only for it.
@echo No test was run.
@goto end

:noname
@echo RUNTESTS: NEXTNAME found no name for the results archive.
@echo No test was run.
:end
@set ZIPNAME=
