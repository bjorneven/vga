# The clean-room distribution: the allowlisted tools, and the VBIOS, PCI option ROM, built from
# src/rom/ with NASM and run in the emulator.
#   make tools NASM=/path/to/nasm-3.02
#   make vbios   (build/video/rein/86c764_m50.vbi, _m55 and _m60, 86c765_m50.vbi, _m55 and _m60
#                 with the Trio64's PCI IDs, 5333:8811, which the Trio64V+ shares (POST-43): the 32 KB
#                 image twice in the 64 KB file, so a board may map either half, ROM-4; 86c765 is the
#                 one for the Trio64V+ cards, with VBE/DDC, build.py --chip 765; _m50, _m55 and
#                 _m60 the memory clock, 50.11, 54.89 and 59.96 MHz, build.py --speed)
#   make vbios VENDOR=0x10B7 DEVICE=0x9055   (the same for another card's IDs)
#   make bench-roms   (build/bench/rom/<board>.vbi, one for each bench board profile bench/boards/<board>.prf
#                      with a chip that has an image: build.py --board)
#   make profile-rom PROFILE=<file> [MCLK=<MHz>] [OVERCLOCK=1] [HARDCODE_CR68=1 | CR68_TIMING=<N>] [SRA7=on|off]
#                      (build/profile/rom/<file>.vbi, a ROM for one card from its PROFILER profile: its
#                      chip, its MCLK or MCLK=; HARDCODE_CR68=1, off by default, writes CR68 bits 3-2 = 00b;
#                      CR68_TIMING=<N>, a hex nibble, CR68 bits 3-0 = N (POST-18, decision CR68-BOARD);
#                      SRA7=off turns SRA bit 7 off, for a card with glitches, issue #467)
#   make vbios-test   (build the ROMs, then run the emulator tests in src/emu/rom_test.py: 86c764_m55.vbi
#                      with the Trio64 model, 86c765_m55.vbi with the Trio64V+ model)
#   make typecheck   (mypy on our Python code, then src/funclen.py: no function over 120 lines;
#                     python-conventions.md; needs pip install .[typecheck])
#   make check   (build the tools and the _m55 ROMs, then run the emulator suite on them as CI does,
#                 src/emu/suite.py with tests.py -t clean: every test with 86c764_m55.vbi on the Trio64
#                 model, the tests that depend on the chip again on the Trio64V+ model with 86c765_m55.vbi (the 765
#                 group), and the tests of the ROM's code on that image (765_rom, 765_tools); ROM=<image> and ROM765=<image> run it on other images, CHIP=764x another
#                 Trio64 model for the other tests)
#   make layers   (src/rom/layers.py: the ROM source against its layer rules, src/rom/CLAUDE.md
#                 "Layers"; make check and CI run it)
#   make rom-compare BASE=<git ref>   (a refactor: are this tree's ROMs the same as BASE's? byte for
#                 byte, else every INT 10h call of src/emu/romcompare.py side by side in the emulator)
#   make coverage   (the share of each _m55 image's code the emulator suite executes, the code from
#                 the image's NASM listing; fails under COVER_MIN, 90; build/coverage/, CI.md)
#   make clean   (empty build/, so the next make rebuilds the tools and the ROM)
#   make return-export DIR=../out [ROMDIR=folder] [CARDLOGS=folder] [QUESTIONS=file]
#                (the return export to the dirty side, return/return_export.py: every *.vbi in
#                 ROMDIR, by default the two _m50 ROMs, 86c764_m50.vbi and 86c765_m50.vbi, built
#                 first and copied to build/return-export-roms (owner, 15 December 2026); the questions file
#                 is return/dirty-side-questions.md unless QUESTIONS names another; ALLOW_MODIFIED=1
#                 makes a trial export of a modified tree, not to be handed over)
#   make fonts   (fetch Gil's FNTCOL16 fonts into build/fonts/ and build the 9x14 and 9x16
#                 alternate tables; FONTZIP=path uses a local copy of the archive; the download is
#                 kept in the download cache cache/ and used again while its SHA-256 is the pinned one)
# NASM 3.02 is needed (nasm 3.01 assembles "jmp near" as a short jump and shifts the ROM header).
# the bundled NASM 3.02 (nasm/, or unpacked from the tarball if that is here) if present, else nasm
# from PATH; the tarball is not in git (the ci_files release asset)
NASM_TGZ ?= nasm-3.02-linux-x86_64.tgz
NASM_SHA256 ?= 000d9032d2cdd225cd92b884e3e3352fae2f2d3af0157c1de8c4a0a33d7a6952
NASM_LOCAL = nasm/nasm-3.02/nasm
NASM ?= $(if $(wildcard $(NASM_LOCAL) $(NASM_TGZ)),$(NASM_LOCAL),nasm)
# a NASM path with a slash is made absolute: the VALIDATE and S3TESTS rules run in their own folders
NASMBIN := $(if $(findstring /,$(NASM)),$(abspath $(NASM)),$(NASM))
COMMON = src/tools/common
INCS = $(wildcard $(COMMON)/*.inc $(COMMON)/*.mac)
# VALIDATE's and S3TESTS's shared test routines and the IBM tables (src/tools/validate)
VTINCS = src/tools/validate/vtshared.inc src/tools/validate/vgaref.inc
# the tools this distribution can build: each needs all of its source and includes, and a file held
# by a leak review is not in the distribution (MANIFEST.txt), so neither is a tool that needs it
TOOLS = build/VALIDATE.COM build/S3TESTS.COM build/VBESHOW.COM build/VGASHOW.COM build/EGASHOW.COM build/CGASHOW.COM build/DACDUMP.COM build/VGALOG.COM build/VGAREGS.COM build/VGAREGSW.EXE build/NEXTNAME.COM build/DDCREAD.COM build/S3_MCLK.COM build/S3ALIAS.COM build/PROFILER.COM build/WRSOAK.COM build/RUNTESTS.BAT build/ZIP.EXE
# six images: each chip's at three memory clocks (build.py MCLK_SPEEDS), 50.11 MHz (_m50), 54.89 MHz
# (_m55) and 59.96 MHz (_m60); make check, vbios-test and CI test the _m55 images (owner, 15 December
# 2026)
VBIOS764 = build/video/rein/86c764_m55.vbi
VBIOS765 = build/video/rein/86c765_m55.vbi
VBIOS = build/video/rein/86c764_m50.vbi $(VBIOS764) build/video/rein/86c764_m60.vbi \
        build/video/rein/86c765_m50.vbi $(VBIOS765) build/video/rein/86c765_m60.vbi
# the ROM source: the main file and the .inc files it includes, at any depth under src/rom (the
# layer folders vga/ and s3-trio64/, their topic folders, the chip folders)
ROM_INCS = $(shell find src/rom -name '*.inc')
# build.py, chips.py (it reads the profiles) and what it writes vga/vbe/vesamodes.inc with for the
# build's MCLK (the display FIFO M, MODE-137)
ROM_GEN = src/rom/build.py src/rom/chips.py src/rom/vesaparm.py src/rom/vgaparm.py src/tools/validate/vgaref.inc
# PAD (the file size in KB, the image in every 32 KB block) is not a prerequisite of $(VBIOS):
# after changing it, make clean first
PAD ?= 64
# make check: the emulator processes at a time (suite.py --at-once), and the chip the emulator
# models outside the chip groups (tests.py --chip)
JOBS ?= $(shell nproc 2>/dev/null || echo 1)
CHIP ?= 764p
FONTS = build/fonts/VGA-ROM.F08 build/fonts/VGA-ROM.F14 build/fonts/VGA-ROM.F16 \
        build/fonts/ROM8X16.BIN build/fonts/ALT9X14.BIN build/fonts/ALT9X16.BIN
NOTICE = build/COPYLEFT.TXT build/FONTS.TXT
# the commit the sign-on names (build.py): the last commit that changed src/rom, not HEAD, so a
# commit elsewhere leaves the image as it was (issue #34); build/sha.txt changes when it does, so a
# new src/rom commit or a change in src/rom builds the ROM again
SHA := $(shell git log -1 --format=%H -- src/rom 2>/dev/null | cut -c1-8)$(shell git diff --quiet HEAD -- src/rom 2>/dev/null || echo +)
# the same for the tools (version.inc: VERSION-GITSHA on their first line), "+" when src/tools has
# changes not committed; build/toolsha.txt builds them again when it changes. VERSION=x overrides
# the base version of version.inc
TOOLSHA := $(shell git rev-parse --short=8 HEAD 2>/dev/null)$(shell git diff --quiet HEAD -- src/tools 2>/dev/null || echo +)
TOOLDEFS = $(if $(TOOLSHA),-DGITSHA="'$(TOOLSHA)'") $(if $(VERSION),-DVERSION="'$(VERSION)'")

all: tools build/TOOLS.ZIP vbios $(NOTICE)

# the bundled NASM 3.02: unpacked from the tarball once its SHA-256 matches
$(NASM_LOCAL): $(NASM_TGZ)
	echo "$(NASM_SHA256)  $(NASM_TGZ)" | sha256sum -c
	tar xzf $(NASM_TGZ) $@
	touch $@

# the tools and the ROM need NASM 3.02 (tools.md); the assembler is checked before the first one is built
nasm-check: $(if $(filter $(NASM_LOCAL),$(NASM)),$(NASM_LOCAL))
	@"$(NASMBIN)" -v | grep -q 'version 3\.02' || \
	  { echo "NASM 3.02 needed, $(NASM) is: $$("$(NASMBIN)" -v)" >&2; exit 1; }

$(TOOLS) $(VBIOS): | nasm-check

build:
	mkdir -p build

# VALIDATE (the chip-free VGA and VESA tests) and S3TESTS (the S3 Trio64-family tests, issue #253)
build/VALIDATE.COM: src/tools/validate/validate.asm $(VTINCS) $(INCS) build/toolsha.txt | build
	cd src/tools/validate && "$(NASMBIN)" -f bin $(TOOLDEFS) -i../common/ -o ../../../$@ validate.asm

build/S3TESTS.COM: src/tools/s3tests/s3tests.asm $(VTINCS) $(INCS) build/toolsha.txt | build
	cd src/tools/s3tests && "$(NASMBIN)" -f bin $(TOOLDEFS) -i../common/ -i../validate/ -o ../../../$@ s3tests.asm

build/VBESHOW.COM: src/tools/vbeshow/vbeshow.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# the standard mode viewers: one body (common/stdshow.inc), each tool its modes and scan lines
build/VGASHOW.COM: src/tools/vgashow/vgashow.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

build/EGASHOW.COM: src/tools/egashow/egashow.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

build/CGASHOW.COM: src/tools/cgashow/cgashow.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

build/DACDUMP.COM: src/tools/dacdump/dacdump.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# VGALOG, the INT 10h logger
build/VGALOG.COM: src/tools/vgalog/vgalog.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# VGAREGS (DOS) and VGAREGSW (Windows 9x console), the register snapshot
build/VGAREGS.COM: src/tools/vgaregs/vgaregs.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

build/VGAREGSW.EXE: src/tools/vgaregs/vgaregsw.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# NEXTNAME, the name of RUNTESTS.BAT's next results archive (RESULTS\<chip>_<nnn>.ZIP)
build/NEXTNAME.COM: src/tools/nextname/nextname.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# DDCREAD, the EDID through the serial port register MMFF20 without a BIOS call (issue #282)
build/DDCREAD.COM: src/tools/ddcread/ddcread.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# S3_MCLK, shows, sets (/S) or tests (/T) the memory clock (SR10/SR11), with the memory size and
# type (issue #413, ported from the cleanroom export 89e28ec as MCLK); RUNTESTS.BAT runs the report
build/S3_MCLK.COM: src/tools/s3_mclk/s3_mclk.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# S3ALIAS, a TSR for Pinball Illusions' S3 driver: INT 10h AH=00h 49h and 4Bh set through VBE 4F02h
# 101h and 103h (spec C S3M-2; issue #502, ported from the cleanroom export 9e824e4); not run by RUNTESTS.BAT
build/S3ALIAS.COM: src/tools/s3alias/s3alias.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# PROFILER, the board profile as key=value lines (chip, PCI IDs, CR36/CR37/CR68, memory, MCLK, video
# ROM; issue #413): PROFILER > CARD.TXT; RUNTESTS.BAT runs PROFILER /N <label> > PROFILE.TXT (#431)
build/PROFILER.COM: src/tools/profiler/profiler.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# WRSOAK, the soak test of CPU writes to video memory (13h, Mode X, 12h; issue #467): WRSOAK > SOAK.LOG
build/WRSOAK.COM: src/tools/wrsoak/wrsoak.asm $(INCS) build/toolsha.txt | build
	"$(NASMBIN)" -f bin $(TOOLDEFS) -i$(COMMON)/ -o $@ $<

# RUNTESTS.BAT, the test run (PROFILER /N and the S3_MCLK report, then VALIDATE, S3TESTS, VBESHOW /R, VGASHOW /R, EGASHOW /R
# and CGASHOW /R under VGALOG, VGAREGS snapshots): copied next to the tools
build/RUNTESTS.BAT: src/tools/runtests.bat | build
	cp $< $@

# ZIP.EXE (Info-ZIP for DOS): RUNTESTS.BAT packs its results into RESULTS\<chip>_<nnn>.ZIP with it
build/ZIP.EXE: src/tools/ZIP.EXE | build
	cp $< $@

# WRENCH.EXE, the GDI and DirectDraw test for Windows 98 SE (src/tools/wrench/README.md; issue #502,
# ported from the cleanroom export 9e824e4, where it is src/w9xbench): C11, cross-compiled with the
# pinned mingw-lite toolchain (i486, msvcrt.dll), which the first build installs into $(WRENCH_TC)
# from the download cache cache/ (the 103 MB archive, SHA-256 checked, downloaded only when the cache
# has no good copy; WRENCH_TC=dir names another copy). The EXE must pass the CPU and import
# gates of gates.sh, or it is not kept. Not in TOOLS: make check and make coverage need no toolchain;
# make (all) and TOOLS.ZIP build it. Its version is the tools' (version.inc) with the same SHA.
#   make wrench           build/bench/wrench/WRENCH.EXE
#   make wrench-toolchain only the toolchain
WRENCH_SRC = src/tools/wrench
WRENCH_TC ?= cache/mingw-lite-16.2.0-r1
WRENCH_GCC = $(WRENCH_TC)/bin/i686-w64-mingw32-gcc
WRENCH_CROSS = $(abspath $(WRENCH_TC))/bin/i686-w64-mingw32-
WRENCH_VERSION = $(shell sed -n "s/^%define VERSION '\(.*\)'.*/\1/p" $(COMMON)/version.inc)$(if $(TOOLSHA),-$(TOOLSHA))
WRENCH_CFLAGS = -std=c11 -O2 -Wall -Wextra -pedantic -mwindows -DBENCH_VERSION=\"$(WRENCH_VERSION)\"
WRENCH_LDLIBS = -lm -ladvapi32 -lversion
WRENCH_DIR = build/bench/wrench
WRENCH = $(WRENCH_DIR)/WRENCH.EXE

$(WRENCH_GCC): $(WRENCH_SRC)/toolchain.sh
	@if [ -x "$@" ]; then touch "$@"; else bash $(WRENCH_SRC)/toolchain.sh "$(WRENCH_TC)" cache; fi

wrench-toolchain: $(WRENCH_GCC)

$(WRENCH_DIR):
	mkdir -p $@

$(WRENCH_DIR)/wrench-rc.o: $(WRENCH_SRC)/wrench.rc $(WRENCH_SRC)/wrench.ico | $(WRENCH_GCC) $(WRENCH_DIR)
	"$(WRENCH_CROSS)windres" -I $(WRENCH_SRC) -O coff -o $@ $<

$(WRENCH): $(WRENCH_SRC)/bench.c $(WRENCH_DIR)/wrench-rc.o $(WRENCH_SRC)/gates.sh $(wildcard $(WRENCH_SRC)/exports/*.txt) build/toolsha.txt | $(WRENCH_GCC) $(WRENCH_DIR)
	"$(WRENCH_CROSS)gcc" $(WRENCH_CFLAGS) -o $@.part $< $(WRENCH_DIR)/wrench-rc.o $(WRENCH_LDLIBS)
	bash $(WRENCH_SRC)/gates.sh "$(WRENCH_CROSS)objdump" $@.part $(WRENCH_SRC)/exports
	mv $@.part $@

wrench: $(WRENCH)

tools: $(TOOLS)

# the tools in one flat archive, to copy to the DOS machine
build/TOOLS.ZIP: $(TOOLS) $(WRENCH)
	rm -f $@
	zip -j -q $@ $^

build/sha.txt: FORCE | build
	@echo '$(SHA)' | cmp -s - $@ || echo '$(SHA)' > $@

build/toolsha.txt: FORCE | build
	@echo '$(TOOLSHA)' | cmp -s - $@ || echo '$(TOOLSHA)' > $@

# the ROM goes where 86Box finds it with -R build: build/video/rein/ is its place in a ROM set
build/video/rein:
	mkdir -p $@

# the ROM fonts: Gil's FNTCOL16 from its public origin, checked against the allowlist hashes,
# and the 9-dot alternate tables built from them
# (one rule for all of them, a grouped target)
$(FONTS) build/fonts/COPYLEFT.TXT &: src/rom/gilfonts.py | build
	python3 src/rom/gilfonts.py -o build/fonts $(if $(FONTZIP),--zip "$(FONTZIP)")

fonts: $(FONTS)

# Gil's notice ships next to the ROM, with FONTS.TXT: which glyphs are his, unmodified, and that
# the narrowed 8x16 glyphs and the 9x14 alternates are our modification
build/COPYLEFT.TXT: build/fonts/COPYLEFT.TXT
	cp $< $@

build/FONTS.TXT: src/rom/FONTS.TXT | build
	cp $< $@

# the VBIOS, PCI option ROM: the 32 KB image in every 32 KB block of PAD KB (ROM-4), named
# 86c<chip>_<speed>.vbi: the chip (build.py --chip, 764 or 765) and the memory clock in MHz rounded
# to a whole number after an m (build.py --speed, m50, m55 or m60); VENDOR/DEVICE = another card's IDs (the images
# have the Trio64's, 5333:8811, which the Trio64V+ shares, POST-43). Each build's NASM listing and
# map go to build/listing/86c<chip>_<speed>.lst and .map, for make coverage.
build/video/rein/86c%.vbi build/listing/86c%.lst: src/rom/vga/rom.asm $(ROM_INCS) $(ROM_GEN) $(FONTS) build/sha.txt | build/video/rein
	python3 src/rom/build.py --nasm "$(NASMBIN)" --fonts build/fonts -o build/video/rein/86c$*.vbi --chip $(word 1,$(subst _, ,$*)) --speed $(word 2,$(subst _, ,$*)) --pad $(PAD) $(if $(VENDOR),--vendor $(VENDOR)) $(if $(DEVICE),--device $(DEVICE)) \
	  --listing build/listing/86c$*.lst --map build/listing/86c$*.map

vbios: $(VBIOS) $(NOTICE)

# the bench boards' images: one build/bench/rom/<board>.vbi for each bench/boards/<board>.prf whose
# chip has an image (764P, 764X: the 764 image; 765), built from its profile by build.py --board: the
# chip, the MCLK (build.mclk) and, with build.s3.trio64.hardcode_cr68=1 (only the ECS VI-941B, whose strapping
# pins float), the CR68 write: POST writes CR68 bits 3-2 = 00b (POST-18, issue #435); with
# build.s3.trio64.cr68_timing=N, CR68 bits 3-0 = N (decision CR68-BOARD, issue #505). A profile of a
# chip with no image is skipped.
BENCH_CHIPS = $(patsubst src/rom/s3-trio64/%.inc,%,$(wildcard src/rom/s3-trio64/[0-9]*.inc))
BENCH_PRF = $(shell grep -l -E '^chip=($(subst $(eval) ,|,$(strip $(BENCH_CHIPS))))[A-Z]*$$' bench/boards/*.prf)
BENCH_ROMS = $(patsubst bench/boards/%.prf,build/bench/rom/%.vbi,$(BENCH_PRF))

build/bench/rom:
	mkdir -p $@

build/bench/rom/%.vbi: bench/boards/%.prf src/rom/vga/rom.asm $(ROM_INCS) $(ROM_GEN) $(FONTS) build/sha.txt | build/bench/rom nasm-check
	python3 src/rom/build.py --nasm "$(NASMBIN)" --fonts build/fonts -o $@ --board $< --pad $(PAD)

bench-roms: $(BENCH_ROMS)

# a ROM for one card from its PROFILER profile (bios.md, "A ROM for your card"):
# make profile-rom PROFILE=STB.TXT [MCLK=54.9] [OVERCLOCK=1] [HARDCODE_CR68=1 | CR68_TIMING=<N>] builds
# build/profile/rom/<name>.vbi (the file's name, lower case) with the profile's chip and its MCLK, or
# MCLK= or the file's build.mclk= (one of them needed with a profile taken with the card's own BIOS;
# OVERCLOCK=1 or build.overclock=1 above 60 MHz);
# HARDCODE_CR68=1, or build.s3.trio64.hardcode_cr68=1 in the profile (off by default), has POST write CR68 bits
# 3-2 = 00b, for a board whose strapping pins float (build.py --hardcode-cr68; the profile's s3.trio64.cr68 line
# is the strap as read and never turns it on); CR68_TIMING=<N>, or build.s3.trio64.cr68_timing=<N> in the
# profile (off by default), has POST write CR68 bits 3-0 = N, a hex nibble chosen within the DRAM's data
# sheet at the MCLK (build.py --cr68-timing; POST-18, decision CR68-BOARD, issue #505); SRA7=on or off, or build.s3.trio64.sra7= in the profile, sets SRA
# bit 7 (2-MCLK CPU writes) on or off in place of the default (on at every MCLK): off for a card with glitches above 55 MHz (build.py
# --sra7, issue #467)
profile-rom: $(ROM_GEN) $(FONTS) build/sha.txt | nasm-check
	$(if $(PROFILE),,$(error give the profile: make profile-rom PROFILE=<file> [HARDCODE_CR68=1]))
	python3 src/rom/build.py --nasm "$(NASMBIN)" --fonts build/fonts \
	  -o build/profile/rom/$(shell basename "$(PROFILE)" | sed 's/\.[^.]*$$//' | tr A-Z a-z).vbi \
	  --board "$(PROFILE)" --pad $(PAD) $(if $(MCLK),--mclk $(MCLK)) $(if $(filter 1,$(OVERCLOCK)),--overclock) \
	  $(if $(filter 1,$(HARDCODE_CR68)),--hardcode-cr68) $(if $(CR68_TIMING),--cr68-timing $(CR68_TIMING)) \
	  $(if $(SRA7),--sra7 $(SRA7))

# the ROM version a.b.c (src/rom/build.py VERSION): c up by one, once in each pull request that
# changes src/rom; a and b are set by hand
rom-bump:
	python3 src/rom/build.py --bump

layers:
	python3 src/rom/layers.py

# make rom-compare BASE=<git ref>: is the ROM of the working tree the same as BASE's? Both images of
# each, built with one build number and this tree's VERSION, byte for byte, else side by side in the
# emulator on every model of the chip (src/emu/romcompare.py; AGENTS.md, "Verifying a change")
rom-compare: fonts | nasm-check
	python3 src/emu/romcompare.py --base "$(BASE)" --nasm "$(NASMBIN)"

vbios-test: $(VBIOS)
	python3 src/emu/rom_test.py $(VBIOS764)
	python3 src/emu/rom_test.py $(VBIOS765) --chip 765

# the return export (fact-base/common/cleanroom/return-export.md): the ROMs (every *.vbi in
# ROMDIR; without ROMDIR, build/video/rein with the six images, built here first), their build record,
# the emulator test output, the card logs and the questions, checked and packed into $(DIR).zip;
# VENDOR/DEVICE/PAD as the images were built with them, so that the export can build them again (the
# chip and the memory clock come from each image's name)
QUESTIONS ?= return/dirty-side-questions.md
# the images the return export carries by default: the _m50 ones (owner, 15 December 2026)
RETURN_VBIOS = build/video/rein/86c764_m50.vbi build/video/rein/86c765_m50.vbi
RETURN_ROMDIR = build/return-export-roms
return-export: $(FONTS) $(if $(ROMDIR),,$(RETURN_VBIOS)) | nasm-check
	@test -n "$(DIR)" || { echo "return-export: set DIR=<folder>"; exit 2; }
	$(if $(ROMDIR),,rm -rf $(RETURN_ROMDIR) && mkdir -p $(RETURN_ROMDIR) && cp $(RETURN_VBIOS) $(RETURN_ROMDIR)/)
	python3 return/return_export.py --dir "$(DIR)" --romdir "$(or $(ROMDIR),$(RETURN_ROMDIR))" --questions "$(QUESTIONS)" \
	  --nasm "$(NASMBIN)" --fonts build/fonts --pad $(PAD) \
	  $(if $(CARDLOGS),--cardlogs "$(CARDLOGS)") $(if $(ALLOW_MODIFIED),--allow-modified) \
	  $(if $(VENDOR),--vendor $(VENDOR)) $(if $(DEVICE),--device $(DEVICE))

return-export-test:
	python3 -m unittest return/test_return_export.py

# the Python conventions (python-conventions.md): every signature typed, checked by mypy with the
# settings in pyproject.toml [tool.mypy]; no function or method longer than 120 lines
typecheck:
	python3 -m mypy
	python3 src/funclen.py

# the emulator suite: every test of src/emu/tests.py tagged clean, on the ROM built here or ROM=<image>,
# split by src/emu/suite.py as CI runs it (the VALIDATE groups and the slow tests in processes of their
# own; the 765 groups on the Trio64V+ model, the 764 group on the Trio64, suite.py CHIP_GROUPS), each
# process's output and logs in src/emu/logs/; a test or check listed in tests.py EXPECTED_FAIL reports
# XFAIL, so only a new failure fails (exit code 1); first, the generated tables must be what their
# generators write from the public sources
check: tools $(if $(ROM),,$(VBIOS764)) $(if $(ROM765),,$(VBIOS765)) | nasm-check
	python3 src/rom/layers.py
	python3 src/tools/validate/vgaref.py --check
	python3 src/rom/vgaparm.py --check
	python3 src/rom/vesaparm.py --check
	python3 src/emu/suite.py --out src/emu/logs --at-once $(JOBS) --rom765 "$(or $(ROM765),$(VBIOS765))" \
	  -- --nasm "$(NASMBIN)" --rom "$(or $(ROM),$(VBIOS764))" --build build -t clean --chip $(CHIP)

# the ROM's test coverage, the requirement of AGENTS.md (at least COVER_MIN %, 90, of the code of
# each image make check tests, 86c764_m55.vbi and 86c765_m55.vbi): the suite of make check with
# suite.py --coverage (each process records the ROM bytes its tests execute on its own image), then
# src/emu/codemap.py with the code from each image's NASM listing (issue #394). The outputs, the
# coverage files and the code no test executes (86c<chip>_m55.txt) go to build/coverage/. The
# coverage workflow (.github/workflows/coverage.yml, started by hand) runs this.
COVER_MIN ?= 90
coverage: tools $(VBIOS764) $(VBIOS765) | nasm-check
	rm -rf build/coverage && mkdir -p build/coverage
	python3 src/emu/suite.py --out build/coverage/logs --at-once $(JOBS) --coverage build/coverage --rom765 "$(VBIOS765)" \
	  -- --nasm "$(NASMBIN)" --rom "$(VBIOS764)" --build build -t clean --chip $(CHIP) > build/coverage/suite.txt \
	  || { tail -n 3 build/coverage/suite.txt; exit 1; }
	@fail=0; for rom in $(VBIOS764) $(VBIOS765); do b=$$(basename $$rom .vbi); \
	  python3 src/emu/codemap.py --rom $$rom --cover build/coverage/$$b.cov --listing build/listing/$$b.lst \
	    --map build/listing/$$b.map --list --fail-under $(COVER_MIN) > build/coverage/$$b.txt || fail=1; \
	  grep -v '^[0-9A-F]\{4\}-' build/coverage/$$b.txt; done; exit $$fail

# empty build/ (the tools, the ROM and everything else in it);
# without this, a stale build/video/rein/86c764_m50.vbi or another image makes "make all" say "Nothing to be done" forever
clean:
	rm -rf build

FORCE:

.PHONY: wrench wrench-toolchain bench-roms profile-rom coverage all tools nasm-check clean FORCE fonts return-export return-export-test typecheck layers rom-bump rom-compare vbios vbios-test check
