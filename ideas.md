# Ideas

Maybe to implement. 


1. A DOS TSR that gives the full CGA behaviour where a program writes the CGA hardware directly
   (the CGA Compatibility Tester and CT.EXE 7.70 do, in their "direct write" screens). A VGA has
   no CGA mode control (3D8h) or colour select (3D9h) register, and CGA values written into the
   CRTC give another picture (an 8-line character height on the 400-line display fills only the
   top half). On a 386 or later under a memory manager that traps port accesses (JEMM386 with a
   JLOAD module, or QEMM's port trapping, as SBEMU uses them for the Sound Blaster), the TSR
   would translate the writes:
   - 3D9h: background, border, foreground and palette into the attribute registers, as the ROM's
     AH=0Bh does ([src/rom/vga/palette/cgapal.inc](src/rom/vga/palette/cgapal.inc));
   - 3D8h: blink into AR10 bit 3, video enable, and the 40/80-column and text/graphics switches
     as mode sets;
   - 3D4h/3D5h: the CGA timing values scaled to the VGA (character height and vertical registers
     doubled for 400 lines, the cursor shape).

   It cannot help with effects timed to a scan line (raster bars, per-frame row tricks: each
   trapped access costs many microseconds), CGA snow, composite artifact colours, or programs
   that run in real mode without the memory manager. MS EMM386, which the test VM loads, has as
   far as we know no port trapping for DOS programs. It would be a tool in
   [src/tools](src/tools/), apart from the ROM.
