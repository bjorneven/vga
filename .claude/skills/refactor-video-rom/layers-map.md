# Where today's ROM code goes

Reference for "Moving code into its layer" in [SKILL.md](SKILL.md); the rules are in
[src/rom/CLAUDE.md](../../../src/rom/CLAUDE.md). Each row is checked against the code when its
topic moves; "probably" marks a split not yet read closely. Remove this file when the move is done.

## Status

| Stage | State |
| --- | --- |
| first task of SKILL.md "Doing it" (GFX_PATTERN) | done (issue #307): the deepest stack 200 to 162 bytes, `STACK_LIMIT` 176 |
| 1. profiles | done (issue #307), checked by `make rom-compare`: free space 764 2425 bytes, 765 1547; a tenth block, `post_streams`, got `HAS_STREAMS`; `vplus_id` is `ext_chip_match` with the profile's IDs, built with `HAS_DDC_SERIAL` or `HAS_STREAMS`; the VGA modes' CR54 is the profile's `VGA_CR54` |
| 2. tools and contract | done (issue #307): `make rom-compare`, the four tool comments, the `Layer:` lines, `vga/hooks.inc` and `s3-trio64/hooks.inc` (the profiles checked against them by NASM and `chips.py`), `make layers` in `make check` and CI, `rom.image.layers` (the emulator: no extension register touched by generic code; `build.py --symbols`, src/emu/layercheck.py), the tests taking the image from its profile (`--rom-chip`, `testkit.rom_has`) and the suite group `765_on_764`; `gr_plain` moved to hw/regs.inc |
| 3a. moves: POST and the mode set | open |
| 3b. moves: text and graphics output | open |
| 3c. moves: VBE and DDC | open |

## The chip blocks (stage 1)

| Today | Becomes |
| --- | --- |
| `%ifdef CHIP_765` s3trio64.asm, includes vbe/ddc.inc | `%if HAS_DDC` in the main file |
| `%ifndef CHIP_765` vbe/vbe.inc, 4F15h "no DDC" | `%if HAS_DDC == 0` (later `vga/vbe/ddcnone.inc`) |
| `%ifdef CHIP_765` post/chip.inc, the 3C3h write | `%if HAS_3C3_WAKE` |
| `%ifdef CHIP_765` post/chip.inc, `vplus_id` | `ext_chip_match` with the profile's `CHIP_CR30`, `CHIP_CR2E`, `CHIP_CR2F_MASK`, `CHIP_CR2F_BITS`, under `%if HAS_DDC_SERIAL \|\| HAS_STREAMS` |
| `--chip 765` in build.py and vesaparm.py (`chip == '765'`) | the profile's values through `chips.py`; vesaparm.py's `generate` takes the FIFO unit |
| `%ifdef CHIP_765` post/signon.inc (twice), 1-cycle EDO and its string | `%if HAS_EDO1` |
| `%ifndef CHIP_765` post/memsize.inc, 4 MB tried on fast page only | `%if HAS_4MB_EDO == 0` |
| `%ifdef CHIP_765` post/s3state.inc, `post_streams`, and its call in s3trio64.asm | `%if HAS_STREAMS` (`post_streams` calls `ext_chip_match`) |
| `%ifdef CHIP_765` mode/s3regs.inc, the VGA modes' CR54 (30h on the V+, F8h) | the profile's `VGA_CR54` |

## The files (stage 3)

| Today | Generic (`vga/`) | Family (`s3-trio64/`) |
| --- | --- | --- |
| s3trio64.asm | `rom.asm`: `%include PROFILE`, the PCI header with the profile's IDs, the generic includes, `chip_code`, `chip_data`, the fonts; POST: `init_once`, `hook_int10`, `chip_post`, `post_bda`, mode 03h, `signon`, `chip_lock`, the hold | `family.inc`; the profiles `764.inc`, `765.inc` |
| int10.inc, hw/timer.inc, palette/, font/, text/, tables/, info/info.inc, info/prtsc.inc, state/hwstate.inc, mode/vgaregs.inc, mode/bda.inc, gfx/ but the VESA files | moved whole | |
| defs.inc | ports, BDA, caller frame, access macros | `defs.inc`: S3 ports and register names |
| hw/regs.inc | the access helpers, `pci_read` | `hw/ext.inc`: `ext_unlock` (`s3_unlock`), `chip_open`/`chip_close` (`s3_open_call`, `s3_open`, `s3_close`), `chip_std_unlock` (`s3_vga_writable`), `ext_wake` (`vga_enable`) |
| hw/engine.inc, post/memsize.inc, mode/s3regs.inc (`chip_mode_ext`), state/svga.inc (`chip_state_save`/`chip_state_restore`, `ext_list_*`) | | moved whole |
| post/chip.inc | | `chip_post` (CF = 1: not our device): the pause, `post_wake`, `post_dclk_pll`, `post_pci` (BX in; the profile's PCI IDs), `post_linear`, `post_engine_wait`, `post_mclk`, `mem_size`, `post_engine`, `post_ext_state`; `ext_chip_match` |
| post/s3state.inc | `post_bda` | the engine and S3 register steps; `chip_lock` (`post_lock`) |
| post/signon.inc | `signon`, the print routines | `chip_signon`: ID, revision, memory type, MCLK |
| mode/modeset.inc, mode/modes.inc, state/state.inc | moved, calling the hooks | |
| info/alt.inc | moved | `chip_video_enable` (the 46E8h write) |
| mode/clear.inc | `clear_buffer` | `mode/clear.inc`: `chip_clear_vram` (`engine_clear`, `engine_fill_cmd`) |
| gfx/vesa.inc | the functions | `chip_vesa_open`/`chip_vesa_close` (`vesa_begin`/`vesa_return`: CR6A, CR35, CR51, the unlock) |
| gfx/vesadraw.inc | colours, cells, pixel address | `chip_bank` (`vesa_bank`: CR6A, CR31), on a bank change only |
| gfx/vesascroll.inc | | `chip_vesa_scroll` |
| vbe/vbe.inc | dispatch, 4F00h-4F04h, the checks and arithmetic of 4F05h-4F07h, `vbe_geometry`, 4F08h with `DAC_BITS` | `chip_bank` for 4F05h (`window_ctl`); `chip_line_set`/`chip_line_get` for 4F06h (CR13, CR51 bits 5-4, CR43 bit 2; replaces `line_bytes`); `chip_start_set`/`chip_start_get` for 4F07h; `DAC_BITS` |
| vbe/vesaparm.inc (generated) | `vbe/vesamodes.inc`: rows of TM fields, number, ModeInfoBlock head, parameter entry, `VM_IMAGE` | `vbe/vesaregs.inc` in `chip_data`: `ext_modes`, a table in the same order with the CR and SR lists and the 1 MB FIFO byte, so no pointer and no byte more; `chip_mode_ext` gets the mode's index. vesaparm.py writes both from one list |
| vbe/ddc.inc | `vbe/ddc.inc` (`HAS_DDC`): `vbe_ddc`, `ddc_probe`, `edid_read`, the I2C routines | `765/ddcserial.inc` (`HAS_DDC_SERIAL`): `chip_ddc_open`/`chip_ddc_close` (`ddc_open`/`ddc_close`: CR38, CR39, CR53, SR08, SR0D, `ext_chip_match`, the MMFF20 window), `chip_ddc_set`/`chip_ddc_get` (the line routines) |
| build.py, vgaparm.py, vesaparm.py, gilfonts.py, FONTS.TXT | stay in src/rom, with the new `chips.py`; build.py writes the generated files to their new folders | |
| Makefile `ROM_INCS` (two folder levels today) | every `.inc` under src/rom, at any depth | |
| src/tools: s3tests.asm (two comments on `src/rom/mode/clear.inc`), validate.asm (`gfx/vesa.inc`, `gfx/vesascroll.inc`) | name the routine, not the file, in stage 2; no other tool change in the whole move | |
