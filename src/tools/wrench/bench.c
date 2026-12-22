/*
 * WRENCH.EXE: GDI and DirectDraw function, pixel, workload and
 * score tests for Windows 98 and 98 SE (dirty-side issue 455, VIDTEST).
 *
 * Usage: WRENCH.EXE [/G] [/D] [/V] [/B] [/P 1..10]
 * Output: wroutput\<chip>_<counter>.log beside the EXE; the folder is created
 * when missing and the counter increments per run and chip (chip from the PCI id).
 * The end-of-run dialog truncates a long log path to its tail; the log header
 * always carries the full path.
 *   /G     GDI tests only
 *   /D     DirectDraw tests only (ddraw.dll is still loaded at run time)
 *   /V     add owner-guided pictures and GLITCHES to the score line
 *   /B     record workload rates in BASE.TXT next to the EXE
 *   /P n   set repeatable steps to n passes, 1..10 (default 3)
 * No switches runs both groups. Without /B, BASE.TXT is loaded when present
 * and scores are geometric means of speed / baseline * 100. Without a
 * baseline the log says that raw median frames/s are reported. Copy a
 * card's BASE.TXT aside before recording another card's baseline.
 *
 * Repeat rule (owner decision, supersedes the 18 December 2026 single-pass
 * rule made for practical 86Box runs): repeatable timed steps run 3 times by
 * default, and /P selects 1 to 10 passes. The log reports the median rate
 * with the spread (max - min) / median and the individual passes, and the
 * score uses the median of the passes whose calls and pixel checks succeeded.
 * Single-shot steps (mode-set times, DG9 recovery, the YUY2 overlay Show, the
 * GG4 system palette switch and D5 pitch verification) keep one sample and say
 * so. DirectDraw detail timings repeat inside one mode setup, so the mode-set
 * sample is not repeated. Accumulating steps restore their destination setup
 * before each pass, outside the timed region. A failure counts once per
 * failing test, not once per pass. Use the same pass count for a baseline and
 * its comparison; old single-pass baselines are not comparable.
 *
 * Run order: log header; GDI function checks and workloads in 640x480x8,
 * 800x600x8, 800x600x16 and 1024x768x8; DG7 on a fresh normal-mode DD object;
 * exclusive-DD score modes, DG5 low resolution, DG9 recovery, the DD sweep and
 * D1-D5 details; then the GDI sweep and G1-G7 details after DD is released.
 * The saved desktop mode is restored and all objects are released at the end.
 * A back buffer in system memory is logged as SKIP, not timed as a card test.
 * The clock is checked between steps against the fifteen-minute budget. Blocking
 * driver calls cannot be interrupted; owner time in /V is excluded.
 *
 * Failure logging: every pixel comparison scans the whole frame, counts
 * the mismatching pixels and logs the first five with their full bytes,
 * tagged with the mode.  Screen readback and DirectDraw surface
 * comparisons are confirmed with one synced re-read (GdiFlush plus a
 * GetPixel sync before a GDI readback, a lock/unlock cycle before a
 * DirectDraw read): a mismatch that vanishes on the re-read is an
 * unstable readback, logged as REPORT and summarized before the score
 * line, not counted in ERRORS; only a persistent mismatch is an ERROR.
 * Failed blit comparisons add a focused probe (keyed blit: source pixel,
 * key, background and the expected skip/write; GDI overlap blit: the
 * mapped source pixel from screen and reference).  G1 screen->screen
 * copies what G1 mem->screen left on the screen: after a mem->screen
 * ERROR the screen is restored from the reference and read back first
 * (REPORT), or the screen->screen step is a SKIP when that restore does
 * not match, so one failed blit is not counted twice. Confirmed G1
 * screen->screen mismatches report the affected regions, a separate
 * source readback and a delayed readback (issue #539). The header names the
 * EXE by version (base plus short git hash), file size, CRC-32 and
 * build stamp.
 *

 * Correctness: GDI draws on the window and into a same-format DIB-section
 * reference, reads the window into another DIB and compares active bytes.
 * DirectDraw compares locked surfaces with CPU-computed packed frames,
 * including 8-bit indices and 16-bit masks. Fills, blits, ROPs and transfers
 * are exact; lines, ellipses and text are REPORT only. A mismatch counts once
 * per test. GG2 uses source-sized bottom-up staging. D5 compares pitched DirectDraw line
 * markers with GDI GetPixel. Refresh uses the median of the selected number
 * of measured vertical-blank intervals (3 by default); more than 1 Hz off the driver-reported rate
 * counts in ERRORS (owner decision, supersedes the single-sample guard
 * band). GetAvailableVidMem is checked against the initial driver total as
 * a pool-consistency REPORT, and the GetCaps total is compared with the
 * documented ground truth of the bench card table (PCI vendor:device:revision)
 * as a REPORT: dwVidMemTotal is documented to exclude the primary surface and
 * driver-private reservations, so only a probe above the fitted size counts
 * in ERRORS (dirty-side issue 488).
 *
 * Timing: a GDI measurement ends with GdiFlush and a known SetPixel/GetPixel
 * pair on both window and reference. The probe is palette index 77 in 8-bit
 * modes and full-intensity magenta otherwise, exactly representable in 5-5-5
 * and 5-6-5; low RGB values can quantize to black. DirectDraw ends at a Lock
 * of the target. Unlock and pixel comparison happen after the timestamp, so
 * verification is not included in the workload rate. Each repeatable timed
 * step runs the selected number of passes and reports the median; failed
 * calls and exact-pixel mismatches exclude that pass from the median and the
 * score.
 *
 * Workloads: GG1-GG5 and DG1-DG4, DG6-DG8 in score modes, plus scored
 * windowed DG7; DG5 low-resolution and DG9 recovery are ERRORS only.
 * Details include pattern brushes, overlapping blits, ROPs, all line octants,
 * blit-size sweeps, round trips, tiles, stretch, vsync fill, unaligned upload,
 * primary read/write MB/s, one and two back buffers and pitch agreement.
 * A generic YUY2 overlay frame is attempted once when the driver offers it;
 * a driver that refuses the surface at creation is a capability gap and prints
 * SKIP, not ERROR (dirty-side issue 470).
 *
 * /V pictures: Space or Enter advances, G records a glitch and optional note,
 * Esc ends the visual run. The test window stays WS_POPUP with no title bar;
 * progress is drawn on its surface. Nonempty titles hold for 750 ms with
 * messages pumped, charged to the budget, so they remain readable. Glitch-
 * dialog time is excluded from the budget and GLITCHES is printed only for
 * a /V run.
 *
 * Every log line is committed with FlushFileBuffers. The header retains the
 * Windows, msvcrt.dll and ddraw.dll versions, generic option-ROM size,
 * checksum, CRC-32 and printable sign-on runs, display devices, driver
 * registry data, PCI IDs, GDI/DirectDraw capabilities and mode lists.
 *
 * DAC port readback and CRTC flip-address port reads remain out of this build
 * pending the issue's leak-review rules. Clean-room crossing and pinning also
 * remain a separate leak review; this file must not be exported as cleared
 * merely because it builds.
 *
 * Requires msvcrt.dll 6.00.9782.0, checked from its version resource.
 * Build: make wrench (C11, mingw-lite 32_486-msvcrt_win98, i486 CPU gate
 * and import gate of gates.sh). See README.md.
 */
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#define DIRECTDRAW_VERSION 0x0500
#include <windows.h>
#include <ddraw.h>
#include <io.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define WIN_W 640
#define WIN_H 480
#define SP_PROGRESS_HOLD_MS 750

static HWND g_wnd;
static FILE *g_log;
static int g_errors;
/* Repeated-test machinery (owner decision, supersedes the 18 December 2026
 * single-pass rule of dirty-side issue 455): every repeatable timed step runs
 * g_sp_passes times (3 by default, /P selects 1..10), the log reports the
 * median rate and the spread (max - min) / median, and the score uses the
 * median of the passes whose calls and pixel checks succeeded. Inside a
 * repeated region an error or skip with the same text counts once (the issue
 * counts a failure once per failing test, not once per pass); outside one,
 * behaviour is unchanged. */
#define SP_DEFAULT_PASSES 3
#define SP_MAX_PASSES 10
static int g_sp_passes = SP_DEFAULT_PASSES;
static int g_sp_repeat, g_sp_pass;
static int sp_seen_new(const char *text);
static void sp_repeat_begin(void);
static void sp_repeat_end(void);
static void sp_count_error(const char *key);

static LARGE_INTEGER g_freq;

/* Command-line switches (dirty-side issue 455, "Packaging"): /G GDI only, /D DirectDraw
 * only, /V adds the visual pictures, /B records a baseline file, /P selects
 * the pass count. */
static int g_do_gdi = 1, g_do_dd = 1, g_visual = 0, g_baseline = 0;

static void pump(void); /* defined below */
static void sp_quit_check(void); /* defined below */

/*
 * Log a line and commit it to disk. fflush only reaches the OS cache;
 * FlushFileBuffers forces the write to the disk, so after a freeze or a
 * power cut the log still names the test that was running.
 */
static void out(const char *fmt, ...)
{
	va_list ap;
	sp_quit_check();
	va_start(ap, fmt);
	if (g_log) {
		vfprintf(g_log, fmt, ap);
		fflush(g_log);
		FlushFileBuffers((HANDLE)_get_osfhandle(_fileno(g_log)));
	}
	va_end(ap);
}

/*
 * On-screen progress indicator. The window is WS_POPUP (no title bar),
 * so the current section is drawn directly on the window surface with
 * TextOut between test sections, never inside a timed loop. A nonempty
 * title stays visible for 750 ms while messages are pumped, so it can be
 * read instead of looking like a frozen screen. The hold is charged to
 * the fifteen-minute budget and is skipped on every later pass of a repeated
 * step. Called with NULL to clear the line without a hold.
 */
static void progress(const char *text)
{
	HDC dc;
	RECT r = {0, 0, WIN_W, 20};

	if (!g_wnd)
		return;
	dc = GetDC(g_wnd);
	if (!dc)
		return;
	SetBkColor(dc, RGB(0, 0, 0));
	SetTextColor(dc, RGB(0, 255, 0));
	ExtTextOutA(dc, 4, 2, ETO_OPAQUE, &r, text ? text : "", text ? (int)strlen(text) : 0, NULL);
	GdiFlush();
	ReleaseDC(g_wnd, dc);
	pump();
	if (text && *text && !(g_sp_repeat && g_sp_pass > 0)) {
		DWORD started = GetTickCount();
		while ((DWORD)(GetTickCount() - started) < SP_PROGRESS_HOLD_MS) {
			Sleep(10);
			pump();
		}
	}
}

static void err(const char *what, long code)
{
	if (sp_seen_new(what))
		g_errors++;
	out("  ERROR: %s failed (0x%08lx)\n", what, (unsigned long)code);
}

static double now_ms(void)
{
	LARGE_INTEGER t;
	if (g_freq.QuadPart <= 0 || !QueryPerformanceCounter(&t))
		return 0;
	return (double)t.QuadPart * 1000.0 / (double)g_freq.QuadPart;
}

static void pump(void)
{
	MSG m;
	while (PeekMessageA(&m, NULL, 0, 0, PM_REMOVE)) {
		TranslateMessage(&m);
		DispatchMessageA(&m);
	}
	sp_quit_check();
}

/* Reads VS_FIXEDFILEINFO from a loaded module's version resource. */
static int module_version(HMODULE h, DWORD *ms, DWORD *ls)
{
	HRSRC r;
	HGLOBAL g;
	const DWORD *p;
	DWORD n, i;

	if (!h || !(r = FindResourceA(h, MAKEINTRESOURCEA(1), MAKEINTRESOURCEA(16))))
		return 0;
	if (!(g = LoadResource(h, r)) || !(p = LockResource(g)))
		return 0;
	n = SizeofResource(h, r) / 4;
	for (i = 0; i + 4 < n; i++)
		if (p[i] == 0xFEEF04BDu) {
			*ms = p[i + 2];
			*ls = p[i + 3];
			return 1;
		}
	return 0;
}

static void log_version(const char *name, HMODULE h)
{
	DWORD ms, ls;
	if (module_version(h, &ms, &ls))
		out("%-11s %lu.%02lu.%lu.%lu\n", name, (unsigned long)HIWORD(ms),
		    (unsigned long)LOWORD(ms), (unsigned long)HIWORD(ls),
		    (unsigned long)LOWORD(ls));
	else
		out("%-11s unknown\n", name);
}

/* ------------------------------------------------------------ card info */

/* A flag word's bits by name; bits without a name are given in hex. */
struct bitname {
	DWORD bit;
	const char *name;
};
#define NB(prefix, x) {prefix##x, #x}

static void log_bits(const char *label, DWORD v, const struct bitname *t, int n)
{
	char line[100];
	int i, len;
	DWORD rest = v;

	len = snprintf(line, sizeof line, "  %-12s", label);
	if (v == 0) {
		out("%s none\n", line);
		return;
	}
	for (i = 0; i < n; i++) {
		if (!(v & t[i].bit) || !(rest & t[i].bit))
			continue;
		rest &= ~t[i].bit;
		if (len + 1 + (int)strlen(t[i].name) > 96) {
			out("%s\n", line);
			len = snprintf(line, sizeof line, "  %-12s", "");
		}
		len += snprintf(line + len, sizeof line - (size_t)len, " %s", t[i].name);
	}
	if (rest)
		len += snprintf(line + len, sizeof line - (size_t)len, " other bits %08lx",
				(unsigned long)rest);
	out("%s\n", line);
}

static const struct bitname caps_names[] = {
	NB(DDCAPS_, 3D), NB(DDCAPS_, ALIGNBOUNDARYDEST), NB(DDCAPS_, ALIGNSIZEDEST),
	NB(DDCAPS_, ALIGNBOUNDARYSRC), NB(DDCAPS_, ALIGNSIZESRC), NB(DDCAPS_, ALIGNSTRIDE),
	NB(DDCAPS_, BLT), NB(DDCAPS_, BLTQUEUE), NB(DDCAPS_, BLTFOURCC), NB(DDCAPS_, BLTSTRETCH),
	NB(DDCAPS_, GDI), NB(DDCAPS_, OVERLAY), NB(DDCAPS_, OVERLAYCANTCLIP),
	NB(DDCAPS_, OVERLAYFOURCC), NB(DDCAPS_, OVERLAYSTRETCH), NB(DDCAPS_, PALETTE),
	NB(DDCAPS_, PALETTEVSYNC), NB(DDCAPS_, READSCANLINE), NB(DDCAPS_, STEREOVIEW),
	NB(DDCAPS_, VBI), NB(DDCAPS_, ZBLTS), NB(DDCAPS_, ZOVERLAYS), NB(DDCAPS_, COLORKEY),
	NB(DDCAPS_, ALPHA), NB(DDCAPS_, COLORKEYHWASSIST), NB(DDCAPS_, NOHARDWARE),
	NB(DDCAPS_, BLTCOLORFILL), NB(DDCAPS_, BANKSWITCHED), NB(DDCAPS_, BLTDEPTHFILL),
	NB(DDCAPS_, CANCLIP), NB(DDCAPS_, CANCLIPSTRETCHED), NB(DDCAPS_, CANBLTSYSMEM),
};
static const struct bitname caps2_names[] = {
	NB(DDCAPS2_, CERTIFIED), NB(DDCAPS2_, NO2DDURING3DSCENE), NB(DDCAPS2_, VIDEOPORT),
	NB(DDCAPS2_, AUTOFLIPOVERLAY), NB(DDCAPS2_, CANBOBINTERLEAVED),
	NB(DDCAPS2_, CANBOBNONINTERLEAVED), NB(DDCAPS2_, COLORCONTROLOVERLAY),
	NB(DDCAPS2_, COLORCONTROLPRIMARY), NB(DDCAPS2_, CANDROPZ16BIT),
	NB(DDCAPS2_, NONLOCALVIDMEM), NB(DDCAPS2_, NONLOCALVIDMEMCAPS),
	NB(DDCAPS2_, NOPAGELOCKREQUIRED), NB(DDCAPS2_, WIDESURFACES), NB(DDCAPS2_, CANFLIPODDEVEN),
	NB(DDCAPS2_, CANBOBHARDWARE), NB(DDCAPS2_, COPYFOURCC), NB(DDCAPS2_, PRIMARYGAMMA),
	NB(DDCAPS2_, CANRENDERWINDOWED), NB(DDCAPS2_, CANCALIBRATEGAMMA),
	NB(DDCAPS2_, FLIPINTERVAL), NB(DDCAPS2_, FLIPNOVSYNC),
};
static const struct bitname ckey_names[] = {
	NB(DDCKEYCAPS_, DESTBLT), NB(DDCKEYCAPS_, DESTBLTCLRSPACE), NB(DDCKEYCAPS_, DESTBLTCLRSPACEYUV),
	NB(DDCKEYCAPS_, DESTBLTYUV), NB(DDCKEYCAPS_, DESTOVERLAY), NB(DDCKEYCAPS_, DESTOVERLAYCLRSPACE),
	NB(DDCKEYCAPS_, DESTOVERLAYCLRSPACEYUV), NB(DDCKEYCAPS_, DESTOVERLAYONEACTIVE),
	NB(DDCKEYCAPS_, DESTOVERLAYYUV), NB(DDCKEYCAPS_, SRCBLT), NB(DDCKEYCAPS_, SRCBLTCLRSPACE),
	NB(DDCKEYCAPS_, SRCBLTCLRSPACEYUV), NB(DDCKEYCAPS_, SRCBLTYUV), NB(DDCKEYCAPS_, SRCOVERLAY),
	NB(DDCKEYCAPS_, SRCOVERLAYCLRSPACE), NB(DDCKEYCAPS_, SRCOVERLAYCLRSPACEYUV),
	NB(DDCKEYCAPS_, SRCOVERLAYONEACTIVE), NB(DDCKEYCAPS_, SRCOVERLAYYUV),
	NB(DDCKEYCAPS_, NOCOSTOVERLAY),
};
static const struct bitname fx_names[] = {
	NB(DDFXCAPS_, BLTARITHSTRETCHY), NB(DDFXCAPS_, BLTARITHSTRETCHYN),
	NB(DDFXCAPS_, BLTMIRRORLEFTRIGHT), NB(DDFXCAPS_, BLTMIRRORUPDOWN), NB(DDFXCAPS_, BLTROTATION),
	NB(DDFXCAPS_, BLTROTATION90), NB(DDFXCAPS_, BLTSHRINKX), NB(DDFXCAPS_, BLTSHRINKXN),
	NB(DDFXCAPS_, BLTSHRINKY), NB(DDFXCAPS_, BLTSHRINKYN), NB(DDFXCAPS_, BLTSTRETCHX),
	NB(DDFXCAPS_, BLTSTRETCHXN), NB(DDFXCAPS_, BLTSTRETCHY), NB(DDFXCAPS_, BLTSTRETCHYN),
	NB(DDFXCAPS_, OVERLAYARITHSTRETCHY), NB(DDFXCAPS_, OVERLAYARITHSTRETCHYN),
	NB(DDFXCAPS_, OVERLAYSHRINKX), NB(DDFXCAPS_, OVERLAYSHRINKXN), NB(DDFXCAPS_, OVERLAYSHRINKY),
	NB(DDFXCAPS_, OVERLAYSHRINKYN), NB(DDFXCAPS_, OVERLAYSTRETCHX), NB(DDFXCAPS_, OVERLAYSTRETCHXN),
	NB(DDFXCAPS_, OVERLAYSTRETCHY), NB(DDFXCAPS_, OVERLAYSTRETCHYN),
	NB(DDFXCAPS_, OVERLAYMIRRORLEFTRIGHT), NB(DDFXCAPS_, OVERLAYMIRRORUPDOWN),
};
static const struct bitname pal_names[] = {
	NB(DDPCAPS_, 4BIT), NB(DDPCAPS_, 8BITENTRIES), NB(DDPCAPS_, 8BIT), NB(DDPCAPS_, INITIALIZE),
	NB(DDPCAPS_, PRIMARYSURFACE), NB(DDPCAPS_, PRIMARYSURFACELEFT), NB(DDPCAPS_, ALLOW256),
	NB(DDPCAPS_, VSYNC), NB(DDPCAPS_, 1BIT), NB(DDPCAPS_, 2BIT),
};
static const struct bitname scaps_names[] = {
	NB(DDSCAPS_, ALPHA), NB(DDSCAPS_, BACKBUFFER), NB(DDSCAPS_, COMPLEX), NB(DDSCAPS_, FLIP),
	NB(DDSCAPS_, FRONTBUFFER), NB(DDSCAPS_, OFFSCREENPLAIN), NB(DDSCAPS_, OVERLAY),
	NB(DDSCAPS_, PALETTE), NB(DDSCAPS_, PRIMARYSURFACE), NB(DDSCAPS_, SYSTEMMEMORY),
	NB(DDSCAPS_, TEXTURE), NB(DDSCAPS_, 3DDEVICE), NB(DDSCAPS_, VIDEOMEMORY),
	NB(DDSCAPS_, VISIBLE), NB(DDSCAPS_, WRITEONLY), NB(DDSCAPS_, ZBUFFER), NB(DDSCAPS_, OWNDC),
	NB(DDSCAPS_, LIVEVIDEO), NB(DDSCAPS_, HWCODEC), NB(DDSCAPS_, MODEX), NB(DDSCAPS_, MIPMAP),
	NB(DDSCAPS_, ALLOCONLOAD), NB(DDSCAPS_, VIDEOPORT), NB(DDSCAPS_, LOCALVIDMEM),
	NB(DDSCAPS_, NONLOCALVIDMEM), NB(DDSCAPS_, STANDARDVGAMODE), NB(DDSCAPS_, OPTIMIZED),
};
static const struct bitname rc_names[] = {
	NB(RC_, BITBLT), NB(RC_, BANDING), NB(RC_, SCALING), NB(RC_, BITMAP64), NB(RC_, GDI20_OUTPUT),
	NB(RC_, DI_BITMAP), NB(RC_, PALETTE), NB(RC_, DIBTODEV), NB(RC_, BIGFONT), NB(RC_, STRETCHBLT),
	NB(RC_, FLOODFILL), NB(RC_, STRETCHDIB), NB(RC_, OP_DX_OUTPUT), NB(RC_, DEVBITS),
};
#define NBITS(t) ((int)(sizeof t / sizeof t[0]))

/* The DirectDraw hardware (HAL) capabilities by name, then the emulated (HEL) ones in short. */
static void log_dd_caps(const DDCAPS *c, const DDCAPS *hel)
{
	out("DirectDraw driver capabilities (HAL):\n");
	log_bits("caps", c->dwCaps, caps_names, NBITS(caps_names));
	log_bits("caps2", c->dwCaps2, caps2_names, NBITS(caps2_names));
	log_bits("colour keys", c->dwCKeyCaps, ckey_names, NBITS(ckey_names));
	log_bits("effects", c->dwFXCaps, fx_names, NBITS(fx_names));
	log_bits("palette", c->dwPalCaps, pal_names, NBITS(pal_names));
	log_bits("surfaces", c->ddsCaps.dwCaps, scaps_names, NBITS(scaps_names));
	out("  %-12s total %lu KB, free %lu KB\n", "video memory",
	    (unsigned long)(c->dwVidMemTotal / 1024), (unsigned long)(c->dwVidMemFree / 1024));
	out("  %-12s source boundary %lu size %lu, destination boundary %lu size %lu, stride %lu\n",
	    "alignment", (unsigned long)c->dwAlignBoundarySrc, (unsigned long)c->dwAlignSizeSrc,
	    (unsigned long)c->dwAlignBoundaryDest, (unsigned long)c->dwAlignSizeDest,
	    (unsigned long)c->dwAlignStrideAlign);
	out("  %-12s %lu visible at most, stretch %lu to %lu (1000 = 1x), %lu FourCC codes\n",
	    "overlays", (unsigned long)c->dwMaxVisibleOverlays, (unsigned long)c->dwMinOverlayStretch,
	    (unsigned long)c->dwMaxOverlayStretch, (unsigned long)c->dwNumFourCCCodes);
	out("DirectDraw emulation (HEL): caps %08lx, colour keys %08lx, effects %08lx\n",
	    (unsigned long)hel->dwCaps, (unsigned long)hel->dwCKeyCaps, (unsigned long)hel->dwFXCaps);
}

/* The FourCC codes (YUV and other non-RGB formats) the driver offers. */
static void log_fourcc(LPDIRECTDRAW dd)
{
	DWORD n = 0, i, codes[32];
	char line[100];
	int len;

	if (IDirectDraw_GetFourCCCodes(dd, &n, NULL) != DD_OK) {
		err("GetFourCCCodes", 0);
		return;
	}
	if (n == 0) {
		out("  %-12s none\n", "FourCC");
		return;
	}
	if (n > 32)
		n = 32;
	if (IDirectDraw_GetFourCCCodes(dd, &n, codes) != DD_OK) {
		err("GetFourCCCodes", 0);
		return;
	}
	len = snprintf(line, sizeof line, "  %-12s", "FourCC");
	for (i = 0; i < n && len < 90; i++) {
		char s[5];
		int k;
		for (k = 0; k < 4; k++) {
			char ch = (char)((codes[i] >> (8 * k)) & 0xFF);
			s[k] = ch >= 0x20 && ch < 0x7F ? ch : '?';
		}
		s[4] = 0;
		len += snprintf(line + len, sizeof line - (size_t)len, " %s", s);
	}
	out("%s\n", line);
}

/* The display mode as DirectDraw reports it: size, pitch and pixel format. */
static void log_display_mode(LPDIRECTDRAW dd)
{
	DDSURFACEDESC d;
	const DDPIXELFORMAT *pf = &d.ddpfPixelFormat;
	const char *fmt = "";

	memset(&d, 0, sizeof d);
	d.dwSize = sizeof d;
	if (IDirectDraw_GetDisplayMode(dd, &d) != DD_OK) {
		err("GetDisplayMode", 0);
		return;
	}
	if (pf->dwFlags & DDPF_PALETTEINDEXED8)
		fmt = ", 8-bit palette";
	else if (pf->dwRGBBitCount == 16 && pf->dwGBitMask == 0x07E0)
		fmt = ", 5-6-5";
	else if (pf->dwRGBBitCount == 16 && pf->dwGBitMask == 0x03E0)
		fmt = ", 5-5-5";
	out("  %-34s %lux%lux%lu, pitch %ld, masks R %06lx G %06lx B %06lx%s\n", "Display mode",
	    (unsigned long)d.dwWidth, (unsigned long)d.dwHeight, (unsigned long)pf->dwRGBBitCount,
	    (long)d.lPitch, (unsigned long)pf->dwRBitMask, (unsigned long)pf->dwGBitMask,
	    (unsigned long)pf->dwBBitMask, fmt);
}

#define SP_ALL_MODES 128
#define MAXMODES SP_ALL_MODES
static struct {
	DWORD w, h, bpp;
} g_modes[MAXMODES];
static int g_nmodes;

static HRESULT WINAPI mode_cb(LPDDSURFACEDESC d, LPVOID ctx)
{
	(void)ctx;
	if (g_nmodes < MAXMODES) {
		g_modes[g_nmodes].w = d->dwWidth;
		g_modes[g_nmodes].h = d->dwHeight;
		g_modes[g_nmodes].bpp = d->ddpfPixelFormat.dwRGBBitCount;
		g_nmodes++;
	}
	return DDENUMRET_OK;
}

static void log_dd_modes(LPDIRECTDRAW dd)
{
	int i, j, done[MAXMODES] = {0};
	char line[100];
	int len;

	g_nmodes = 0;
	if (IDirectDraw_EnumDisplayModes(dd, 0, NULL, NULL, mode_cb) != DD_OK) {
		err("EnumDisplayModes", 0);
		return;
	}
	out("DirectDraw display modes (%d):\n", g_nmodes);
	for (i = 0; i < g_nmodes; i++) {
		if (done[i])
			continue;
		len = snprintf(line, sizeof line, "  %4lux%-4lu", (unsigned long)g_modes[i].w,
			       (unsigned long)g_modes[i].h);
		for (j = i; j < g_nmodes; j++)
			if (!done[j] && g_modes[j].w == g_modes[i].w && g_modes[j].h == g_modes[i].h) {
				done[j] = 1;
				/* Keep every enumerated entry marked even when the line is
				 * full.  Cap snprintf's would-be length before another
				 * append so a refresh-variant list cannot underflow the
				 * remaining size or write past line. */
				if (len >= 0 && len < 90) {
					len += snprintf(line + len, sizeof line - (size_t)len, " %lu",
							(unsigned long)g_modes[j].bpp);
					if (len > (int)sizeof line - 1)
						len = (int)sizeof line - 1;
				}
			}
		out("%s bits per pixel\n", line);
	}
}

/* The desktop modes USER offers, with the refresh settings of each. */
static void log_gdi_modes(void)
{
	DEVMODEA dm;
	DWORD i;
	struct {
		DWORD w, h, bpp, hz[8];
		int nhz;
	} m[64];
	int n = 0, k, j;

	for (i = 0; i < 512; i++) {
		memset(&dm, 0, sizeof dm);
		dm.dmSize = sizeof dm;
		if (!EnumDisplaySettingsA(NULL, i, &dm))
			break;
		for (k = 0; k < n; k++)
			if (m[k].w == dm.dmPelsWidth && m[k].h == dm.dmPelsHeight &&
			    m[k].bpp == dm.dmBitsPerPel)
				break;
		if (k == n) {
			if (n == 64)
				continue;
			m[n].w = dm.dmPelsWidth;
			m[n].h = dm.dmPelsHeight;
			m[n].bpp = dm.dmBitsPerPel;
			m[n].nhz = 0;
			n++;
		}
		for (j = 0; j < m[k].nhz; j++)
			if (m[k].hz[j] == dm.dmDisplayFrequency)
				break;
		if (j == m[k].nhz && m[k].nhz < 8)
			m[k].hz[m[k].nhz++] = dm.dmDisplayFrequency;
	}
	out("Desktop modes (EnumDisplaySettings, %lu entries; refresh 0 or 1 = default):\n",
	    (unsigned long)i);
	for (k = 0; k < n; k++) {
		char line[100];
		int len = snprintf(line, sizeof line, "  %4lux%-4lux%-2lu refresh",
				   (unsigned long)m[k].w, (unsigned long)m[k].h, (unsigned long)m[k].bpp);
		for (j = 0; j < m[k].nhz; j++)
			if (len >= 0 && len < 90) {
				len += snprintf(line + len, sizeof line - (size_t)len, " %lu",
						(unsigned long)m[k].hz[j]);
				if (len > (int)sizeof line - 1)
					len = (int)sizeof line - 1;
			}
		out("%s\n", line);
	}
}

/* GDI's view of the device: colour resolution (the DAC), palette and raster caps. */
static void log_gdi_caps(HDC dc)
{
	out("  %-12s %d bits (%d per colour; 18 = a 6-bit DAC, meaningful in 8-bit modes)\n",
	    "COLORRES", GetDeviceCaps(dc, COLORRES), GetDeviceCaps(dc, COLORRES) / 3);
	out("  %-12s palette %d entries, %d reserved, NUMCOLORS %d, VREFRESH %d, BLTALIGNMENT %d\n",
	    "palette", GetDeviceCaps(dc, SIZEPALETTE), GetDeviceCaps(dc, NUMRESERVED),
	    GetDeviceCaps(dc, NUMCOLORS), GetDeviceCaps(dc, VREFRESH),
	    GetDeviceCaps(dc, BLTALIGNMENT));
	log_bits("RASTERCAPS", (DWORD)GetDeviceCaps(dc, RASTERCAPS), rc_names, NBITS(rc_names));
}

/* ---------------------------------------------------------- DirectDraw */

typedef HRESULT(WINAPI *DDCREATE)(GUID *, LPDIRECTDRAW *, IUnknown *);
static const GUID iid_dd2 = {0xB3A6F3E0, 0x2B43, 0x11CF, {0xA2, 0xDE, 0x00, 0xAA, 0x00, 0xB9, 0x33, 0x56}};

/* Logs whether DirectDraw put a surface in video or system memory. */
static void log_place(const char *name, LPDIRECTDRAWSURFACE s)
{
	DDSURFACEDESC d;
	const char *where = "unknown";
	memset(&d, 0, sizeof d);
	d.dwSize = sizeof d;
	if (IDirectDrawSurface_GetSurfaceDesc(s, &d) == DD_OK) {
		if (d.ddsCaps.dwCaps & DDSCAPS_VIDEOMEMORY)
			where = "video memory";
		else if (d.ddsCaps.dwCaps & DDSCAPS_SYSTEMMEMORY)
			where = "system memory";
	} else {
		err("GetSurfaceDesc", 0);
	}
	out("  %-34s %s\n", name, where);
}

/* ------------------------------------------------------------ video ROM */

static unsigned long crc32(const volatile BYTE *p, unsigned long n)
{
	unsigned long c = 0xFFFFFFFFul;
	int k;
	while (n--) {
		c ^= *p++;
		for (k = 0; k < 8; k++)
			c = (c >> 1) ^ (0xEDB88320ul & (0ul - (c & 1)));
	}
	return c ^ 0xFFFFFFFFul;
}

/*
 * Logs the video ROM at C000:0000. Windows 98 maps the system VM's first
 * megabyte at linear 0, so a Win32 program can read it; IsBadReadPtr
 * guards the read on systems that do not. Only the option ROM header of
 * the PC BIOS convention is used (55h AAh, then the size in 512-byte
 * blocks, all bytes summing to 0). The sign-on text is found without any
 * knowledge of a vendor's layout: the first runs of at least 16
 * printable characters in the first 4 KB.
 */
#define ROM_MIN_RUN 16
#define ROM_SCAN 4096
#define ROM_LINES 4
static void log_rom(void)
{
	const volatile BYTE *rom = (const volatile BYTE *)(UINT_PTR)0xC0000u;
	unsigned long size, i, start = 0, scan;
	unsigned sum = 0;
	int lines = 0, inrun = 0;

	if (IsBadReadPtr((const void *)rom, 512) || rom[0] != 0x55 || rom[1] != 0xAA) {
		out("Video ROM   not readable at C0000h\n");
		return;
	}
	size = rom[2] * 512ul;
	if (size == 0 || IsBadReadPtr((const void *)rom, size)) {
		out("Video ROM   header at C0000h, size %lu bytes not readable\n", size);
		return;
	}
	for (i = 0; i < size; i++)
		sum += rom[i];
	out("Video ROM   %lu KB at C0000h, checksum %s, CRC-32 %08lx\n", size / 1024,
	    (sum & 0xFF) == 0 ? "OK" : "BAD", crc32(rom, size));
	scan = size < ROM_SCAN ? size : ROM_SCAN;
	for (i = 0; i <= scan && lines < ROM_LINES; i++) {
		int pr = i < scan && rom[i] >= 0x20 && rom[i] < 0x7F;
		if (pr && !inrun) {
			start = i;
			inrun = 1;
		} else if (!pr && inrun) {
			inrun = 0;
			if (i - start >= ROM_MIN_RUN) {
				char buf[81];
				unsigned long n = i - start, j;
				if (n > 76)
					n = 76;
				for (j = 0; j < n; j++)
					buf[j] = (char)rom[start + j];
				buf[n] = 0;
				out("  %04lx  %s%s\n", start, buf, i - start > 76 ? "..." : "");
				lines++;
			}
		}
	}
	if (lines == 0)
		out("  no sign-on text found in the first %lu bytes\n", scan);
}

#ifndef BENCH_VERSION
#define BENCH_VERSION "0.9.0"
#endif

/* Identity of the running executable: its version (BENCH_VERSION, defined by
 * the Makefile as the base version plus the short git hash of HEAD, like the
 * DOS tools' TOOLVER), the file size, CRC-32 of the whole file and the
 * compile-time build stamp, so a log always names the exact EXE and source
 * that produced it. */
static void log_exe_identity(void)
{
	char path[MAX_PATH];
	DWORD n = GetModuleFileNameA(NULL, path, sizeof path), size, got = 0;
	HANDLE f;
	BYTE *buf;
	unsigned long crc = 0;
	const char *leaf;
	if (n == 0 || n >= sizeof path) {
		out("WRENCH.EXE    identity unavailable\n");
		return;
	}
	path[n] = 0;
	leaf = strrchr(path, '\\');
	leaf = leaf ? leaf + 1 : path;
	f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
			FILE_ATTRIBUTE_NORMAL, NULL);
	if (f == INVALID_HANDLE_VALUE) {
		out("%s    not readable for identity\n", leaf);
		return;
	}
	size = GetFileSize(f, NULL);
	buf = (BYTE *)malloc(size ? size : 1);
	if (buf) {
		while (got < size) {
			DWORD r = 0;
			if (!ReadFile(f, buf + got, size - got, &r, NULL) || r == 0)
				break;
			got += r;
		}
		if (got == size)
			crc = crc32(buf, size);
		free(buf);
	}
	CloseHandle(f);
	out("%s    version %s\n", leaf, BENCH_VERSION);
	out("%s    %lu bytes, CRC-32 %08lx, built %s %s%s\n",
	    leaf, (unsigned long)size, crc, __DATE__, __TIME__,
	    got == size ? "" : " (file read incomplete)");
}

/* --------------------------------------------------------- display driver */

/* advapi32.dll and version.dll are direct imports, checked by the import
 * gate against exports/advapi32-exports.txt and version-exports.txt. The
 * lists came from the copied Windows 98 SE VM (kernel32 4.10.2222). */
static LONG reg_open(HKEY k, LPCSTR name, DWORD options, REGSAM access, PHKEY out)
{
	return RegOpenKeyExA(k, name, options, access, out);
}
static LONG reg_query(HKEY k, LPCSTR name, LPDWORD reserved, LPDWORD type,
		      LPBYTE data, LPDWORD size)
{
	return RegQueryValueExA(k, name, reserved, type, data, size);
}
static LONG reg_enum(HKEY k, DWORD index, LPSTR name, DWORD size)
{
	return RegEnumKeyA(k, index, name, size);
}
static LONG reg_close(HKEY k)
{
	return RegCloseKey(k);
}
static DWORD ver_size(LPCSTR file, LPDWORD handle)
{
	return GetFileVersionInfoSizeA(file, handle);
}
static BOOL ver_get(LPCSTR file, DWORD handle, DWORD size, LPVOID data)
{
	return GetFileVersionInfoA(file, handle, size, data);
}
static BOOL ver_query(LPCVOID data, LPCSTR subblock, LPVOID *value, PUINT size)
{
	return VerQueryValueA(data, subblock, value, size);
}

/* A string value, or "" when it is missing. */
static void reg_str(HKEY k, const char *name, char *buf, DWORD size)
{
	DWORD type = 0, n = size - 1;
	buf[0] = 0;
	if (reg_query(k, name, NULL, &type, (BYTE *)buf, &n) == ERROR_SUCCESS && type == REG_SZ)
		buf[n < size ? n : size - 1] = 0;
	else
		buf[0] = 0;
}

static void reg_line(HKEY k, const char *name)
{
	char v[256];
	reg_str(k, name, v, sizeof v);
	if (v[0])
		out("    %-12s %s\n", name, v);
}

/* The file version of a driver file in the system folder. */
static void file_version(const char *file)
{
	char path[MAX_PATH];
	DWORD h = 0, n;
	static BYTE buf[8192];
	VS_FIXEDFILEINFO *fi;
	UINT len = 0;
	UINT dirlen = GetSystemDirectoryA(path, MAX_PATH);

	if (dirlen == 0 || dirlen + strlen(file) + 2 > MAX_PATH)
		return;
	strcat(path, "\\");
	strcat(path, file);
	if ((n = ver_size(path, &h)) == 0 || n > sizeof buf || !ver_get(path, 0, n, buf) ||
	    !ver_query(buf, "\\", (void **)&fi, &len) || len < sizeof *fi) {
		out("    %-12s %s, no version resource\n", "file", path);
		return;
	}
	out("    %-12s %s, version %u.%u.%u.%u\n", "file", path, HIWORD(fi->dwFileVersionMS),
	    LOWORD(fi->dwFileVersionMS), HIWORD(fi->dwFileVersionLS), LOWORD(fi->dwFileVersionLS));
}

/* Each comma-separated file name of a value, with its version. */
static void file_versions(HKEY k, const char *name)
{
	char v[256], *p, *q;
	reg_str(k, name, v, sizeof v);
	if (!v[0])
		return;
	out("    %-12s %s\n", name, v);
	for (p = v; *p; p = q) {
		while (*p == ' ' || *p == ',')
			p++;
		for (q = p; *q && *q != ','; q++)
			;
		if (*q)
			*q++ = 0;
		if (*p && *p != '*') /* *vdd names a built-in VxD, not a file */
			file_version(p);
	}
}

/*
 * Logs the display driver: the display devices USER reports, the current
 * desktop settings, the driver's registry entries under
 * HKLM\System\CurrentControlSet\Services\Class\Display\nnnn (description,
 * provider, date, version, the .drv and mini-VDD files with their file
 * versions, the refresh setting), and the PCI display devices under
 * HKLM\Enum\PCI (vendor, device, subsystem and revision IDs in the key name).
 */
static void log_driver(void)
{
	DISPLAY_DEVICEA dev;
	DEVMODEA dm;
	DWORD i, j, n;
	char name[128], inst[128], key[300], v[256];
	HKEY k, k2, k3;

	for (i = 0; i < 8; i++) {
		memset(&dev, 0, sizeof dev);
		dev.cb = sizeof dev;
		if (!EnumDisplayDevicesA(NULL, i, &dev, 0))
			break;
		out("Display     %s (%s)%s\n", dev.DeviceString, dev.DeviceName,
		    dev.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE ? ", primary" : "");
		if (dev.DeviceID[0])
			out("    %-12s %s\n", "ID", dev.DeviceID);
		if (dev.DeviceKey[0])
			out("    %-12s %s\n", "key", dev.DeviceKey);
	}
	if (i == 0)
		out("Display     EnumDisplayDevices gave no device\n");

	memset(&dm, 0, sizeof dm);
	dm.dmSize = sizeof dm;
	if (EnumDisplaySettingsA(NULL, ENUM_CURRENT_SETTINGS, &dm))
		out("Desktop     %lux%lux%lu, refresh setting %lu%s\n", (unsigned long)dm.dmPelsWidth,
		    (unsigned long)dm.dmPelsHeight, (unsigned long)dm.dmBitsPerPel,
		    (unsigned long)dm.dmDisplayFrequency,
		    dm.dmDisplayFrequency <= 1 ? " (the driver's default)" : " Hz");

	n = 0;
	for (i = 0; i < 16; i++) {
		snprintf(key, sizeof key, "System\\CurrentControlSet\\Services\\Class\\Display\\%04lu",
			 (unsigned long)i);
		if (reg_open(HKEY_LOCAL_MACHINE, key, 0, KEY_READ, &k) != ERROR_SUCCESS)
			continue;
		n++;
		reg_str(k, "DriverDesc", v, sizeof v);
		out("Driver      Display\\%04lu: %s\n", (unsigned long)i, v[0] ? v : "(no description)");
		reg_line(k, "ProviderName");
		reg_line(k, "DriverDate");
		reg_line(k, "Ver");
		reg_line(k, "InfPath");
		reg_line(k, "InfSection");
		if (reg_open(k, "DEFAULT", 0, KEY_READ, &k2) == ERROR_SUCCESS) {
			file_versions(k2, "drv");
			file_versions(k2, "minivdd");
			reg_line(k2, "RefreshRate");
			reg_line(k2, "Mode");
			reg_close(k2);
		}
		reg_close(k);
	}
	if (n == 0)
		out("Driver      no key under Services\\Class\\Display\n");

	if (reg_open(HKEY_LOCAL_MACHINE, "Enum\\PCI", 0, KEY_READ, &k) != ERROR_SUCCESS)
		return;
	for (i = 0; reg_enum(k, i, name, sizeof name) == ERROR_SUCCESS; i++) {
		if (reg_open(k, name, 0, KEY_READ, &k2) != ERROR_SUCCESS)
			continue;
		for (j = 0; reg_enum(k2, j, inst, sizeof inst) == ERROR_SUCCESS; j++) {
			if (reg_open(k2, inst, 0, KEY_READ, &k3) != ERROR_SUCCESS)
				continue;
			reg_str(k3, "Class", v, sizeof v);
			if (lstrcmpiA(v, "DISPLAY") == 0) {
				out("PCI         %s\\%s\n", name, inst);
				reg_line(k3, "DeviceDesc");
				reg_line(k3, "Mfg");
				reg_line(k3, "Driver");
			}
			reg_close(k3);
		}
		reg_close(k2);
	}
	reg_close(k);
}

/* ---------------------------------------------------- benchmark suite */
/*
 * Dirty-side issue 455 runner. Owner decision (supersedes the 18 December 2026
 * single-pass rule made for practical 86Box runs): every repeatable timed
 * step runs g_sp_passes times (3 by default, /P selects 1..10), the log
 * reports the median rate with the spread (max - min) / median and the
 * individual passes, and the score uses the median of the passes whose calls
 * and pixel checks succeeded. Single-shot steps (mode-set times, DG9
 * recovery, the YUY2 overlay Show, the GG4 system palette switch and D5 pitch
 * verification) keep one sample and say so. Pixel loops compare every pass's
 * frame; a failure counts once per failing test, not once per pass.
 */
#define SP_BUDGET_MS 900000.0
#define SP_MAX_SCORES 256
#define SP_MAX_BASELINES 256
#define SP_ID 16

typedef struct {
	int w, h, bpp, hz;
	unsigned source; /* 1 = GDI, 2 = DirectDraw, 4 = Mode X, 0 = score mode */
} SPMode;

/* Kept separate so a DirectDraw-only or Mode X entry can never reach GDI. */
static SPMode g_sp_gdi_modes[SP_ALL_MODES], g_sp_dd_modes[SP_ALL_MODES];
static int g_sp_ngdi, g_sp_ndd;

typedef struct {
	char group[4];
	int mode;
	char id[SP_ID];
	double rate;
} SPScore;

typedef struct {
	HDC dc;
	HBITMAP bmp, old;
	BYTE *bits;
	int w, h, bpp, stride;
	RGBQUAD pal[256]; /* realized system colors for an 8-bit DIB */
} SPDib;

typedef struct {
	HDC screen;
	SPDib ref, read, src, tmp;
	HPALETTE pal, oldpal;
	UINT old_syspal;
	int w, h, bpp, ok;
} SPGdi;

static const SPMode sp_score_modes[] = {
	{640, 480, 8, 0, 0}, {800, 600, 8, 0, 0},
	{800, 600, 16, 0, 0}, {1024, 768, 8, 0, 0}
};
#define SP_SCORE_MODES ((int)(sizeof sp_score_modes / sizeof sp_score_modes[0]))

static double g_sp_start, g_sp_visual_ms;
static int g_sp_stop, g_sp_glitches, g_sp_key;
static SPScore g_sp_scores[SP_MAX_SCORES], g_sp_baselines[SP_MAX_BASELINES];
static int g_sp_nscores, g_sp_nbaselines, g_sp_baseline_file;
static DEVMODEA g_sp_desktop;
static int g_sp_have_desktop;
static DWORD g_sp_card_vidmem, g_sp_card_caps;
static int g_sp_vidmem_warned;
static char g_sp_baseline_path[MAX_PATH];

static double sp_budget_elapsed(void)
{
	return now_ms() - g_sp_start - g_sp_visual_ms;
}

/* Quit keys: Esc or Alt+F4 ends WRENCH at once, in any test (owner request
 * of 20 December 2026). The test thread pumps messages only between
 * sections, so a watcher thread polls the keys; it only sets a flag. The
 * test thread acts on the flag at its next log line, budget check or message
 * pump, never inside a timed loop. The watcher never ends the process
 * itself: taking a thread out of a driver call can hang Windows 9x, so a
 * driver call that never returns still cannot be interrupted. */
static const char *volatile g_sp_quit_how;
static volatile LONG g_sp_quit_armed;
static int g_sp_dd_exclusive;

static void sp_quit_request(const char *how)
{
	if (g_sp_quit_armed && !g_sp_quit_how)
		g_sp_quit_how = how;
}

static DWORD WINAPI sp_quit_watch(LPVOID arg)
{
	(void)arg;
	/* Bit 0 means "pressed since the last call": drop a press made before
	 * WRENCH started. */
	GetAsyncKeyState(VK_ESCAPE);
	for (;;) {
		SHORT esc = GetAsyncKeyState(VK_ESCAPE);
		SHORT alt = GetAsyncKeyState(VK_MENU);
		SHORT f4 = GetAsyncKeyState(VK_F4);
		if (esc & 0x8001)
			sp_quit_request("Esc");
		else if ((alt & 0x8000) && (f4 & 0x8000))
			sp_quit_request("Alt+F4");
		Sleep(30);
	}
	return 0;
}

/* Restore the static desktop palette on quit after SYSPAL_NOSTATIC (dirty-side issue 496). */
static void sp_quit_palette(void)
{
	HDC dc = GetDC(NULL);
	if (!dc)
		return;
	if (GetDeviceCaps(dc, RASTERCAPS) & RC_PALETTE) {
		UINT prev = SetSystemPaletteUse(dc, SYSPAL_STATIC);
		SelectPalette(dc, (HPALETTE)GetStockObject(DEFAULT_PALETTE), FALSE);
		RealizePalette(dc);
		out("QUIT: system palette use set back to static, previous %u\n", (unsigned)prev);
	}
	ReleaseDC(NULL, dc);
	/* Windows redraw with the static colours; a hung window cannot hold
	 * the quit up for more than the timeout. */
	SendMessageTimeoutA(HWND_BROADCAST, WM_SYSCOLORCHANGE, 0, 0, SMTO_ABORTIFHUNG,
			    2000, NULL);
}

static void sp_quit_now(void)
{
	const char *how = g_sp_quit_how;
	/* Disarm first: out() below checks the flag again. */
	InterlockedExchange((LONG *)&g_sp_quit_armed, 0);
	out("\nQUIT: %s pressed %.1f s into the run; WRENCH stopped there and the "
	    "remaining tests did not run\n", how, (now_ms() - g_sp_start) / 1000.0);
	out("No score line and no baseline for a quit run; ERRORS so far %d\n", g_errors);
	/* An exclusive DirectDraw object gives its mode back when the process
	 * ends; a GDI test mode needs the registry mode set again. */
	if (!g_sp_dd_exclusive) {
		ChangeDisplaySettingsA(NULL, 0);
		sp_quit_palette();
	}
	if (g_log)
		fclose(g_log);
	g_log = NULL;
	ExitProcess(1);
}

static void sp_quit_check(void)
{
	if (g_sp_quit_armed && g_sp_quit_how)
		sp_quit_now();
}

static void sp_skip(const char *name, const char *why)
{
	char key[192];
	snprintf(key, sizeof key, "%s: %s", name, why);
	if (!sp_seen_new(key))
		return;
	out("  SKIP: %s: %s\n", name, why);
}

/* Check between test steps. A blocking driver call itself cannot be
 * interrupted, so the check runs between steps and scales the estimate by
 * the passes still to run inside a repeated region. */
static int sp_budget(const char *name, double estimate_ms)
{
	sp_quit_check();
	if (g_sp_repeat)
		estimate_ms *= (double)(g_sp_passes - g_sp_pass);
	if (g_sp_stop) {
		sp_skip(name, "the 15-minute budget was exhausted by an earlier test");
		return 0;
	}
	if (sp_budget_elapsed() + estimate_ms > SP_BUDGET_MS) {
		out("  SKIP: %s: estimated end %.1f s exceeds the 15-minute budget\n",
		    name, (sp_budget_elapsed() + estimate_ms) / 1000.0);
		g_sp_stop = 1;
		return 0;
	}
	return 1;
}

static int sp_bool(BOOL ok, const char *what)
{
	if (!ok)
		err(what, (long)GetLastError());
	return ok ? 1 : 0;
}

static int sp_hr(HRESULT hr, const char *what)
{
	if (hr != DD_OK)
		err(what, (long)hr);
	return hr == DD_OK ? 1 : 0;
}

static void sp_mode_text(const SPMode *m, char *buf, size_t n)
{
	snprintf(buf, n, "%dx%dx%d", m->w, m->h, m->bpp);
}

static int sp_same_mode(const SPMode *a, int w, int h, int bpp)
{
	return a->w == w && a->h == h && a->bpp == bpp;
}

static void sp_score_add(const char *group, int mode, const char *id, double rate)
{
	SPScore *s;
	if (rate <= 0)
		return;
	if (g_sp_nscores >= SP_MAX_SCORES) {
		out("  ERROR: score table full at %s %s\n", group, id);
		g_errors++;
		return;
	}
	s = &g_sp_scores[g_sp_nscores++];
	memset(s, 0, sizeof *s);
	snprintf(s->group, sizeof s->group, "%s", group);
	s->mode = mode;
	snprintf(s->id, sizeof s->id, "%s", id);
	s->rate = rate;
}

/* -------------------------------------------------- repeated-test results */
/* One collected timed step inside a repeated region. */
typedef struct {
	char group[4];
	SPMode mode;
	int mode_index;
	char id[32];
	double ms[SP_MAX_PASSES];
	double operations;
	char unit[12];
	int scored;
	int ok[SP_MAX_PASSES];
	int n;
} SPCollect;

static SPCollect g_sp_collect[64];
static int g_sp_ncollect;
static char g_sp_seen[128][160];
static int g_sp_nseen;

/* 1 when this text has not been seen yet in the current repeated region;
 * always 1 outside one, so single-shot behaviour is unchanged. */
static int sp_seen_new(const char *text)
{
	int i;
	if (!g_sp_repeat)
		return 1;
	for (i = 0; i < g_sp_nseen; i++)
		if (strcmp(g_sp_seen[i], text) == 0)
			return 0;
	if (g_sp_nseen < (int)(sizeof g_sp_seen / sizeof g_sp_seen[0])) {
		snprintf(g_sp_seen[g_sp_nseen], sizeof g_sp_seen[0], "%s", text);
		g_sp_nseen++;
	}
	return 1;
}

/* Count an error that does not go through err(): once per key inside a
 * repeated region, every time outside one. */
static void sp_count_error(const char *key)
{
	if (sp_seen_new(key))
		g_errors++;
}

static void sp_repeat_begin(void)
{
	g_sp_repeat = 1;
	g_sp_pass = 0;
	g_sp_nseen = 0;
	g_sp_ncollect = 0;
}

/* Median of n <= SP_MAX_PASSES values (insertion sort). For an even n,
 * average the two middle values. */
static double sp_median(const double *v, int n)
{
	double a[SP_MAX_PASSES];
	int i, j;
	for (i = 0; i < n; i++)
		a[i] = v[i];
	for (i = 1; i < n; i++) {
		double x = a[i];
		for (j = i; j > 0 && a[j - 1] > x; j--)
			a[j] = a[j - 1];
		a[j] = x;
	}
	return (n & 1) ? a[n / 2] : (a[n / 2 - 1] + a[n / 2]) / 2.0;
}

/* Flush one repeated region: log each collected step as its median rate
 * with the spread and the individual passes ("*" marks a pass excluded for
 * a failed call or an exact-pixel mismatch), and score the median of the
 * successful passes. */
static void sp_repeat_end(void)
{
	int i, j;
	g_sp_repeat = 0;
	for (i = 0; i < g_sp_ncollect; i++) {
		SPCollect *e = &g_sp_collect[i];
		double rates[SP_MAX_PASSES], ums[SP_MAX_PASSES], urates[SP_MAX_PASSES];
		double med_ms, med_rate, lo, hi;
		char mtext[32], passes[SP_MAX_PASSES * 64 + 1], spread[24];
		int nu = 0, nok = 0;
		if (e->n <= 0)
			continue;
		for (j = 0; j < e->n; j++) {
			double ms = e->ms[j] > 0 ? e->ms[j] : 0.001;
			rates[j] = e->operations * 1000.0 / ms;
			if (e->ok[j]) {
				ums[nu] = ms;
				urates[nu] = rates[j];
				nu++;
				nok++;
			}
		}
		if (nu == 0) {
			/* No successful pass: log the raw median, score nothing. */
			for (j = 0; j < e->n; j++) {
				ums[j] = e->ms[j] > 0 ? e->ms[j] : 0.001;
				urates[j] = rates[j];
			}
			nu = e->n;
		}
		med_ms = sp_median(ums, nu);
		med_rate = sp_median(urates, nu);
		lo = hi = urates[0];
		for (j = 1; j < nu; j++) {
			if (urates[j] < lo)
				lo = urates[j];
			if (urates[j] > hi)
				hi = urates[j];
		}
		if (nu > 1 && med_rate > 0)
			snprintf(spread, sizeof spread, "%.1f%%", 100.0 * (hi - lo) / med_rate);
		else
			snprintf(spread, sizeof spread, "n/a");
		passes[0] = '\0';
		for (j = 0; j < e->n; j++) {
			char one[64];
			snprintf(one, sizeof one, "%s%.3f%s", j ? "/" : "", e->ms[j],
				e->ok[j] ? "" : "*");
			if (strlen(passes) + strlen(one) + 1 < sizeof passes)
				strcat(passes, one);
		}
		sp_mode_text(&e->mode, mtext, sizeof mtext);
		out("  %-5s %-12s %-28s %9.3f ms %12.3f %s (median of %d, spread %s; passes %s ms%s)\n",
			    e->group, mtext, e->id, med_ms, med_rate, e->unit, e->n, spread, passes,
			    nok < e->n ? ", * = failed pass excluded" : "");
		if (e->scored && e->mode_index >= 0 && nok > 0 && med_rate > 0)
			sp_score_add(e->group, e->mode_index, e->id, med_rate);
	}
	g_sp_ncollect = 0;
}

/* One timed sample of a step. Outside a repeated region it logs a
 * single-sample line at once; inside one it collects the sample for
 * sp_repeat_end. unit is "frames/s" for game workloads and "ops/s" for a
 * diagnostic operation. mode_index is -1 for a low-resolution or sweep
 * mode, which never enters the score. ok is 0 when this pass had a failed
 * call or an exact-pixel mismatch; that pass is excluded from the median
 * and the score. */
static void sp_result_actual(const char *group, const SPMode *actual, int mode_index,
			     const char *id, double ms, double operations,
			     const char *unit, int scored, int ok)
{
	double rate;
	char mtext[32];
	if (ms <= 0)
		ms = 0.001;
	rate = operations * 1000.0 / ms;
	if (g_sp_repeat) {
		SPCollect *e = NULL;
		int i;
		for (i = 0; i < g_sp_ncollect; i++)
			if (g_sp_collect[i].mode_index == mode_index &&
				    g_sp_collect[i].mode.w == actual->w &&
				    g_sp_collect[i].mode.h == actual->h &&
				    g_sp_collect[i].mode.bpp == actual->bpp &&
				    strcmp(g_sp_collect[i].group, group) == 0 &&
				    strcmp(g_sp_collect[i].id, id) == 0) {
				e = &g_sp_collect[i];
				break;
			}
		if (!e) {
			if (g_sp_ncollect >= (int)(sizeof g_sp_collect / sizeof g_sp_collect[0])) {
				sp_count_error("collect table full");
				out("  ERROR: collect table full at %s %s\n", group, id);
				return;
			}
			e = &g_sp_collect[g_sp_ncollect++];
			memset(e, 0, sizeof *e);
			snprintf(e->group, sizeof e->group, "%s", group);
			e->mode = *actual;
			e->mode_index = mode_index;
			snprintf(e->id, sizeof e->id, "%s", id);
			e->operations = operations;
			snprintf(e->unit, sizeof e->unit, "%s", unit);
			e->scored = scored;
		}
		if (e->n < g_sp_passes) {
			e->ms[e->n] = ms;
			e->ok[e->n] = ok;
			e->n++;
		}
		return;
	}
	sp_mode_text(actual, mtext, sizeof mtext);
	out("  %-5s %-12s %-28s %9.3f ms %12.3f %s (single sample, spread n/a)\n",
		    group, mtext, id, ms, rate, unit);
	if (scored && ok && mode_index >= 0)
		sp_score_add(group, mode_index, id, rate);
}

/* Run one timed step for the selected pass count and report the median
 * (owner decision, supersedes the 18 December 2026 single-pass rule). */
#define SP_REPEAT(call) do { \
	int sp_p; \
	sp_repeat_begin(); \
	for (sp_p = 0; sp_p < g_sp_passes && !g_sp_stop; sp_p++) { \
		g_sp_pass = sp_p; \
		call; \
	} \
	sp_repeat_end(); \
} while (0)

/* A separated detail region still names its SKIP when an earlier step has
 * exhausted the budget; SP_REPEAT alone would run zero passes silently. */
#define SP_REPEAT_STEP(name, call) do { \
	if (g_sp_stop) \
		sp_skip(name, "the 15-minute budget was exhausted by an earlier test"); \
	else \
		SP_REPEAT(call); \
} while (0)

static double sp_geomean_range(const SPScore *v, int n, const char *group,
			       int use_baseline)
{
	double product_log = 0;
	int i, used = 0;
	for (i = 0; i < n; i++) {
		double ratio = v[i].rate;
		int j;
		if (strcmp(v[i].group, group) != 0)
			continue;
		if (use_baseline) {
			ratio = 0;
			for (j = 0; j < g_sp_nbaselines; j++)
				if (g_sp_baselines[j].mode == v[i].mode &&
				    strcmp(g_sp_baselines[j].group, group) == 0 &&
				    strcmp(g_sp_baselines[j].id, v[i].id) == 0) {
					if (g_sp_baselines[j].rate > 0)
						ratio = 100.0 * v[i].rate / g_sp_baselines[j].rate;
					break;
				}
			if (ratio <= 0) {
				out("  Score skip: no baseline for %s mode %d %s\n",
				    group, v[i].mode, v[i].id);
				continue;
			}
		}
		if (ratio > 0) {
			product_log += log(ratio);
			used++;
		}
	}
	return used ? exp(product_log / used) : 0;
}

/* Build a file name beside the EXE without assuming that the module path
 * fitted in MAX_PATH or that a leaf name will fit after replacing it. */
static int sp_exe_sibling_path(char *out, size_t out_size, const char *leaf)
{
	char path[MAX_PATH];
	DWORD n;
	char *slash;
	size_t dir, need;
	if (!out || !leaf || out_size == 0)
		return 0;
	out[0] = '\0';
	n = GetModuleFileNameA(NULL, path, sizeof path);
	if (n == 0 || n >= sizeof path)
		return 0;
	path[n] = '\0';
	slash = strrchr(path, '\\');
	dir = slash ? (size_t)(slash - path) + 1 : 0;
	need = dir + strlen(leaf) + 1;
	if (need > out_size)
		return 0;
	if (dir)
		memcpy(out, path, dir);
	memcpy(out + dir, leaf, strlen(leaf) + 1);
	return 1;
}

/* PCI identity of the primary display device (the first PCI display device
 * when none is flagged primary), parsed from its DeviceID string: vendor,
 * device, subsystem (0 when the string has none) and revision. id_text
 * receives the raw DeviceID string when given. */
static int sp_pci_ids(unsigned *ven, unsigned *device, unsigned long *subsys,
				      unsigned *rev, char *id_text, size_t id_size)
{
	DISPLAY_DEVICEA dev;
	DWORD i;
	int have = 0;
	const char *p;

	*ven = *device = *rev = 0;
	*subsys = 0;
	if (id_text && id_size)
		id_text[0] = '\0';
	for (i = 0; i < 8; i++) {
		unsigned v = 0, d = 0, r = 0;
		unsigned long s = 0;
		memset(&dev, 0, sizeof dev);
		dev.cb = sizeof dev;
		if (!EnumDisplayDevicesA(NULL, i, &dev, 0))
			break;
		if (strncmp(dev.DeviceID, "PCI\\", 4) != 0)
			continue;
		p = strstr(dev.DeviceID, "VEN_");
		if (p)
			sscanf(p + 4, "%4x", &v);
		p = strstr(dev.DeviceID, "DEV_");
		if (p)
			sscanf(p + 4, "%4x", &d);
		p = strstr(dev.DeviceID, "SUBSYS_");
		if (p)
			sscanf(p + 7, "%8lx", &s);
		p = strstr(dev.DeviceID, "REV_");
		if (p)
			sscanf(p + 4, "%2x", &r);
		if (!have || (dev.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE)) {
			*ven = v;
			*device = d;
			*subsys = s;
			*rev = r;
			if (id_text && id_size)
				snprintf(id_text, id_size, "%s", dev.DeviceID);
			have = 1;
		}
		if (dev.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE)
			break;
	}
	return have;
}

/* Chip code for the log file name, from the primary display device's PCI id
 * (the README "Chip codes" table): 8901 = 775 (785 shares it), 8814 = 767,
 * 8811 with revision bit 6 set (4xh/5xh) = 765, any other 8811 = 764 (the
 * 764X/764P/732 lump: CR2F and CR2E are not readable from Win32 and the
 * README allows 764 for 764x/764p). Unknown device = its 4-hex-digit id,
 * no PCI display device = "none". */
static void sp_chip_id(char *out, size_t out_size)
{
	unsigned ven, dev, rev;
	unsigned long subsys;

	if (!sp_pci_ids(&ven, &dev, &subsys, &rev, NULL, 0)) {
		snprintf(out, out_size, "none");
		return;
	}
	(void)ven;
	(void)subsys;
	if (dev == 0x8901)
		snprintf(out, out_size, "775");
	else if (dev == 0x8814)
		snprintf(out, out_size, "767");
	else if (dev == 0x8811 && (rev & 0x40))
		snprintf(out, out_size, "765");
	else if (dev == 0x8811)
		snprintf(out, out_size, "764");
	else
		snprintf(out, out_size, "%04x", dev);
}

/* Ground truth for the video-memory size check (dirty-side issue 488, fixing the exact
 * equality of dirty-side PR 473). The probe is the GetCaps dwVidMemTotal the driver
 * reports, read through the Windows APIs already in the export lists: no port
 * I/O, no new imports. dwVidMemTotal is documented (Microsoft Learn, ddraw.h
 * DDCAPS) as the total display memory "minus memory reserved for the primary
 * surface and any private data structures reserved by the driver", so exact
 * equality with the fitted size is the wrong expectation: the probe is the
 * fitted size minus the desktop primary (480000 bytes at 800x600x8) minus
 * what the driver reserves for itself. The ground truth below is the fitted
 * size of each bench card, keyed by PCI vendor:device:revision. mb = 0 marks
 * an identity shared by bench cards with different fitted memory: no
 * ground-truth check is possible there and the log says so instead of
 * guessing. A probe below the fitted size is logged as a REPORT, since
 * reservations explain the difference and a smaller probe is
 * indistinguishable from a large private reservation (memory sizing stays
 * verified on the DOS side with VALIDATE); only a probe above the fitted size
 * counts in ERRORS, since no reservation explains it. */
typedef struct {
	unsigned ven, dev, rev;
	int mb;
	const char *cards;
} SPVidmemTruth;

static const SPVidmemTruth sp_vidmem_truth[] = {
	{0x5333, 0x8811, 0x40, 1, "STB Powergraph 64, 1 MB"},
	{0x5333, 0x8811, 0x54, 2, "Hercules Terminator 64, 2 MB"},
	{0x5333, 0x8901, 0x04, 1, "ST775C rev C, 1 MB EDO"},
	{0x5333, 0x8901, 0x06, 2, "Gainward GW503A, 2 MB EDO"},
	{0x5333, 0x8811, 0x00, 0, "VI-940 (1 MB), VI-941B (2 MB) and DSP-3364P (2 MB) all read PCI 8811 rev 00h"}
};

/* Compare the probed total with the ground truth for this PCI identity:
 * REPORT for a probe at or below the fitted size (the documented reservations
 * explain the difference), ERROR only for a probe above it (dirty-side issue 488). */
static void sp_vidmem_check(DWORD total)
{
	unsigned ven, dev, rev;
	unsigned long subsys;
	char id_text[128];
	size_t i;

	if (!sp_pci_ids(&ven, &dev, &subsys, &rev, id_text, sizeof id_text)) {
		out("  MEMORY: no PCI display device found; ground-truth size check skipped\n");
		return;
	}
	(void)subsys;
	for (i = 0; i < sizeof sp_vidmem_truth / sizeof sp_vidmem_truth[0]; i++) {
		const SPVidmemTruth *t = &sp_vidmem_truth[i];
		DWORD fitted;
		if (t->ven != ven || t->dev != dev || t->rev != rev)
			continue;
		if (t->mb == 0) {
			out("  MEMORY: PCI %04x:%04x:%02x is shared by cards with different fitted memory (%s); probed total %lu KB, no ground-truth check possible\n",
				    ven, dev, rev, t->cards, (unsigned long)(total / 1024));
			return;
		}
		fitted = (DWORD)t->mb * 1024u * 1024u;
		if (total > fitted) {
			g_errors++;
			out("  ERROR: probed video memory %lu KB exceeds the ground truth %d MB of the %s (PCI %04x:%04x:%02x, DeviceID %s); no reservation explains a probe above the fitted size\n",
				    (unsigned long)(total / 1024), t->mb, t->cards, ven, dev, rev, id_text);
		} else if (total == fitted) {
			out("  MEMORY: probed total %lu KB equals the ground truth %d MB of the %s (PCI %04x:%04x:%02x)\n",
				    (unsigned long)(total / 1024), t->mb, t->cards, ven, dev, rev);
		} else {
			out("  REPORT: probed total %lu KB against the ground truth %d MB of the %s (PCI %04x:%04x:%02x); the %lu byte difference covers the primary surface and driver-private reservations (documented dwVidMemTotal semantics), not counted\n",
				    (unsigned long)(total / 1024), t->mb, t->cards, ven, dev, rev,
				    (unsigned long)fitted - (unsigned long)total);
		}
		return;
	}
	out("  MEMORY: no ground-truth entry for PCI %04x:%04x:%02x (DeviceID %s); probed total %lu KB, no ground-truth check\n",
		    ven, dev, rev, id_text, (unsigned long)(total / 1024));
}

/* Log path: <EXE folder>\wroutput\<chip>_<counter>.log.  The folder is
 * created when missing; the counter is one plus the highest existing
 * counter for that chip, so runs accumulate instead of overwriting. */
static int sp_log_path(char *out, size_t out_size)
{
	char dir[MAX_PATH], chip[8], dir2[MAX_PATH], pattern[MAX_PATH * 2];
	WIN32_FIND_DATAA fd;
	HANDLE h;
	unsigned best = 0, num;
	int n;

	if (!sp_exe_sibling_path(dir, sizeof dir, ""))
		return 0;
	sp_chip_id(chip, sizeof chip);
	n = snprintf(dir2, sizeof dir2, "%swroutput", dir);
	if (n <= 0 || (size_t)n >= sizeof dir2)
		return 0;
	if (!CreateDirectoryA(dir2, NULL) && GetLastError() != ERROR_ALREADY_EXISTS)
		return 0;
	n = snprintf(pattern, sizeof pattern, "%s\\%s_*.log", dir2, chip);
	if (n <= 0 || (size_t)n >= sizeof pattern)
		return 0;
	h = FindFirstFileA(pattern, &fd);
	if (h != INVALID_HANDLE_VALUE) {
		do {
			if (sscanf(fd.cFileName + strlen(chip) + 1, "%u", &num) == 1 && num > best)
				best = num;
		} while (FindNextFileA(h, &fd));
		FindClose(h);
	}
	n = snprintf(out, out_size, "%s\\%s_%u.log", dir2, chip, best + 1);
	return n > 0 && (size_t)n < out_size;
}

/* Path as shown in the end-of-run dialog: the full path when it is at
 * most 48 characters, otherwise the tail cut at a backslash boundary
 * with "..." in front, so the wroutput folder and the file name stay
 * visible and the dialog stays narrow enough for 640x480. The full
 * path always stays in the log header line. */
static void sp_dialog_path(const char *path, char *out, size_t out_size)
{
	size_t len = strlen(path);
	const char *cut;

	if (len <= 48) {
		snprintf(out, out_size, "%s", path);
		return;
	}
	cut = path + len - 45;
	while (*cut && *cut != '\\')
		cut++;
	if (*cut != '\\')
		cut = strrchr(path, '\\');
	if (cut)
		snprintf(out, out_size, "...%s", cut);
	else
		snprintf(out, out_size, "%s", path);
}

static void sp_baseline_make_path(void)
{
	if (!sp_exe_sibling_path(g_sp_baseline_path, sizeof g_sp_baseline_path, "BASE.TXT")) {
		g_sp_baseline_path[0] = '\0';
		out("  ERROR: cannot construct the baseline path beside the EXE\n");
		g_errors++;
	}
}

/* Baseline format is deliberately plain text and contains no ROM bytes or
 * vendor sign-on data: SCORE group mode-id workload frames-per-second. */
static void sp_baseline_load(void)
{
	FILE *f;
	char group[4], id[SP_ID], line[160];
	int mode;
	double rate;
	sp_baseline_make_path();
	if (!g_sp_baseline_path[0])
		return;
	f = fopen(g_sp_baseline_path, "r");
	if (!f) {
		out("Baseline   %s not found; raw median-of-%d rates will be logged\n",
		    g_sp_baseline_path, g_sp_passes);
		return;
	}
	while (fgets(line, sizeof line, f)) {
		if (sscanf(line, "SCORE %3s %d %15s %lf", group, &mode, id, &rate) != 4)
			continue;
		if (mode < 0 || mode >= SP_SCORE_MODES || rate <= 0)
			continue;
		if (g_sp_nbaselines >= SP_MAX_BASELINES)
			break;
		memset(&g_sp_baselines[g_sp_nbaselines], 0, sizeof(SPScore));
		snprintf(g_sp_baselines[g_sp_nbaselines].group,
			 sizeof g_sp_baselines[g_sp_nbaselines].group, "%s", group);
		g_sp_baselines[g_sp_nbaselines].mode = mode;
		snprintf(g_sp_baselines[g_sp_nbaselines].id,
			 sizeof g_sp_baselines[g_sp_nbaselines].id, "%s", id);
		g_sp_baselines[g_sp_nbaselines].rate = rate;
		g_sp_nbaselines++;
	}
	fclose(f);
	g_sp_baseline_file = 1;
	out("Baseline   %s, %d records\n", g_sp_baseline_path, g_sp_nbaselines);
}

static void sp_baseline_save(void)
{
	FILE *f;
	int i;
	if (!g_baseline)
		return;
	sp_baseline_make_path();
	if (!g_sp_baseline_path[0])
		return;
	f = fopen(g_sp_baseline_path, "w");
	if (!f) {
		err("create baseline file", (long)GetLastError());
		return;
	}
	fprintf(f, "# w9xbench baseline; median-of-%d rate per workload (/P %d)\n",
		g_sp_passes, g_sp_passes);
	fprintf(f, "# SCORE group mode-index workload frames-per-second\n");
	for (i = 0; i < g_sp_nscores; i++)
		fprintf(f, "SCORE %s %d %s %.9f\n", g_sp_scores[i].group,
			g_sp_scores[i].mode, g_sp_scores[i].id, g_sp_scores[i].rate);
	fflush(f);
	FlushFileBuffers((HANDLE)_get_osfhandle(_fileno(f)));
	fclose(f);
	out("Baseline   recorded %d median-of-%d results in %s\n",
	    g_sp_nscores, g_sp_passes, g_sp_baseline_path);
	/* A recording run compares equal to itself, which also checks the
	 * score arithmetic without requiring a second run. */
	memcpy(g_sp_baselines, g_sp_scores, sizeof g_sp_scores);
	g_sp_nbaselines = g_sp_nscores;
	g_sp_baseline_file = 1;
}

static void sp_score_message(char *buf, size_t n)
{
	double gdi, dd;
	int normalized = g_sp_baseline_file && g_sp_nbaselines > 0;
	gdi = sp_geomean_range(g_sp_scores, g_sp_nscores, "GDI", normalized);
	dd = sp_geomean_range(g_sp_scores, g_sp_nscores, "DD", normalized);
	if (g_visual)
		snprintf(buf, n, "GDI %.2f  DDRAW %.2f  ERRORS %d  GLITCHES %d",
			 gdi, dd, g_errors, g_sp_glitches);
	else
		snprintf(buf, n, "GDI %.2f  DDRAW %.2f  ERRORS %d", gdi, dd, g_errors);
	out("\nScore (%s geometric mean): %s\n",
	    normalized ? "speed / baseline * 100" : "raw frames/s, no baseline", buf);
}

/* ---------------------------------------------------------- DIB helpers */

static void sp_dib_release(SPDib *d)
{
	if (d->dc) {
		if (d->old && d->old != HGDI_ERROR)
			SelectObject(d->dc, d->old);
		DeleteDC(d->dc);
	}
	if (d->bmp)
		DeleteObject(d->bmp);
	memset(d, 0, sizeof *d);
}

/* Colors that remain distinct after a 6-bit DAC truncates each channel.
 * The low six index bits drive red and the high two drive green, so no two
 * indices collapse to one RGB value.  Index 255 is explicitly white: this
 * keeps Windows' white system slot from collapsing onto index 254. */
static void sp_test_color(int i, BYTE *r, BYTE *g, BYTE *b)
{
	*r = (BYTE)((i & 0x3f) << 2);
	*g = (BYTE)(((i >> 6) & 3) << 6);
	*b = (BYTE)(((i >> 3) & 3) << 6);
	if (i == 255)
		*r = *g = *b = 255;
}

static int sp_dib_create(HDC screen, SPDib *d, int w, int h, int bpp)
{
	BYTE storage[sizeof(BITMAPINFOHEADER) + 12 + 256 * sizeof(RGBQUAD)];
	BITMAPINFO *bi = (BITMAPINFO *)storage;
	BITMAPINFOHEADER *bh = &bi->bmiHeader;
	DWORD *masks;
	int i;

	memset(d, 0, sizeof *d);
	memset(storage, 0, sizeof storage);
	bh->biSize = sizeof *bh;
	bh->biWidth = w;
	bh->biHeight = -h; /* top-down: bits and screen coordinates agree */
	bh->biPlanes = 1;
	bh->biBitCount = (WORD)(bpp == 15 ? 16 : bpp);
	if (bpp == 15 || bpp == 16) {
		bh->biCompression = BI_BITFIELDS;
		masks = (DWORD *)(storage + sizeof(BITMAPINFOHEADER));
		if (bpp == 16) {
			masks[0] = 0xF800; masks[1] = 0x07E0; masks[2] = 0x001F;
		} else {
			masks[0] = 0x7C00; masks[1] = 0x03E0; masks[2] = 0x001F;
		}
	} else {
		bh->biCompression = BI_RGB;
		if (bpp == 8) {
			PALETTEENTRY sys[256];
			RGBQUAD *pal = (RGBQUAD *)(storage + sizeof(BITMAPINFOHEADER));
			if (GetSystemPaletteEntries(screen, 0, 256, sys) != 256) {
				err("GetSystemPaletteEntries for DIB", (long)GetLastError());
				return 0;
			}
			for (i = 0; i < 256; i++) {
				d->pal[i].rgbRed = sys[i].peRed;
				d->pal[i].rgbGreen = sys[i].peGreen;
				d->pal[i].rgbBlue = sys[i].peBlue;
				pal[i] = d->pal[i];
			}
		}
	}
	d->dc = CreateCompatibleDC(screen);
	if (!d->dc) {
		err("CreateCompatibleDC for DIB", (long)GetLastError());
		return 0;
	}
	d->bmp = CreateDIBSection(screen, bi, DIB_RGB_COLORS, (void **)&d->bits, NULL, 0);
	if (!d->bmp || !d->bits) {
		err("CreateDIBSection", (long)GetLastError());
		sp_dib_release(d);
		return 0;
	}
	d->old = (HBITMAP)SelectObject(d->dc, d->bmp);
	if (!d->old || d->old == HGDI_ERROR) {
		err("SelectObject DIB", (long)GetLastError());
		sp_dib_release(d);
		return 0;
	}
	d->w = w; d->h = h; d->bpp = bpp;
	d->stride = ((w * (d->bpp == 15 ? 16 : d->bpp) + 31) / 32) * 4;
	return 1;
}

static int sp_dib_bytes(const SPDib *d)
{
	return (d->bpp == 15 ? 16 : d->bpp) / 8;
}

/* Compare active pixels only, never DIB padding. The first mismatch is
 * logged with coordinates and byte values; a test counts at most once. */
/* Failure logging: every comparison scans the whole frame, counts the
 * mismatching pixels and logs the first SP_MM_MAX with their full pixel
 * bytes, tagged with the current mode.  Screen readback and DirectDraw
 * surface comparisons are confirmed with one synced re-read: a mismatch
 * that vanishes on the re-read is an unstable readback (REPORT, not
 * counted in ERRORS); only a persistent mismatch is an ERROR.  The
 * g_sp_mm_* arrays hold the details of the last scan for the probes. */
#define SP_MM_MAX 5
static char g_sp_mode_tag[40] = "";
static int g_sp_mm_x = -1, g_sp_mm_y = -1;
static int g_sp_mm_px[SP_MM_MAX], g_sp_mm_py[SP_MM_MAX], g_sp_mm_pb[SP_MM_MAX];
static BYTE g_sp_mm_got[SP_MM_MAX][8], g_sp_mm_want[SP_MM_MAX][8];
static int g_sp_unstable;

/* Scan one surface against the CPU frame, active pixels only.  Returns
 * the number of mismatching pixels, records the first SP_MM_MAX of them
 * with full pixel bytes and the first coordinate in g_sp_mm_x/y.  Logs
 * nothing. */
static int sp_scan_pixels(const BYTE *surf, long surf_pitch,
			  const BYTE *frame, long frame_pitch,
			  int w, int h, int bytes)
{
	int x, y, b, n = 0, shown = 0;
	if (bytes > 8)
		bytes = 8;
	for (y = 0; y < h; y++) {
		const BYTE *got = surf + y * surf_pitch;
		const BYTE *want = frame + y * frame_pitch;
		for (x = 0; x < w; x++) {
			int diff = 0;
			for (b = 0; b < bytes; b++) {
				if (got[x * bytes + b] != want[x * bytes + b]) {
					diff = 1;
					break;
				}
			}
			if (!diff)
				continue;
			if (n == 0) {
				g_sp_mm_x = x;
				g_sp_mm_y = y;
			}
			if (shown < SP_MM_MAX) {
				g_sp_mm_px[shown] = x;
				g_sp_mm_py[shown] = y;
				g_sp_mm_pb[shown] = bytes;
				for (b = 0; b < bytes; b++) {
					g_sp_mm_got[shown][b] = got[x * bytes + b];
					g_sp_mm_want[shown][b] = want[x * bytes + b];
				}
				shown++;
			}
			n++;
		}
	}
	return n;
}

/* Log the details recorded by the last sp_scan_pixels call. */
static void sp_log_mm(const char *kind, const char *name, int total,
		      const char *note)
{
	int i, b;
	char tag[48];
	snprintf(tag, sizeof tag, "%s%s", g_sp_mode_tag,
		 g_sp_mode_tag[0] ? " " : "");
	out("  %s: %s%s: %d mismatching pixel(s)%s\n", kind, tag, name, total,
	    note ? note : "");
	for (i = 0; i < total && i < SP_MM_MAX; i++) {
		char got[8 * 2 + 1], want[8 * 2 + 1], t[4];
		got[0] = want[0] = 0;
		for (b = 0; b < g_sp_mm_pb[i]; b++) {
			snprintf(t, sizeof t, "%02x", g_sp_mm_got[i][b]);
			strcat(got, t);
			snprintf(t, sizeof t, "%02x", g_sp_mm_want[i][b]);
			strcat(want, t);
		}
		out("  %s: %s%s: pixel %d,%d: got %s want %s\n", kind, tag, name,
		    g_sp_mm_px[i], g_sp_mm_py[i], got, want);
	}
}

/* Compare active pixels only, never DIB padding.  The whole frame is
 * scanned; a test counts at most once in ERRORS. */
static int sp_dib_compare(const SPDib *got, const SPDib *want,
			  const char *name, int exact)
{
	int b = sp_dib_bytes(got), n;
	if (!got->bits || !want->bits || got->w != want->w || got->h != want->h ||
	    got->bpp != want->bpp) {
		out("  ERROR: %s: incomparable DIB formats\n", name);
		sp_count_error(name);
		return 0;
	}
	n = sp_scan_pixels(got->bits, got->stride, want->bits, want->stride,
			   got->w, got->h, b);
	if (n == 0) {
		out("  PIXELS: %s: %s\n", name,
		    exact ? "exact match" : "match (report-only test)");
		return 1;
	}
	if (exact) {
		sp_count_error(name);
		sp_log_mm("ERROR", name, n, NULL);
	} else {
		sp_log_mm("REPORT", name, n, " (not counted)");
	}
	return 0;
}

static HPALETTE sp_test_palette(int animation)
{
	BYTE storage[sizeof(LOGPALETTE) + 255 * sizeof(PALETTEENTRY)];
	LOGPALETTE *lp = (LOGPALETTE *)storage;
	int i;
	memset(storage, 0, sizeof storage);
	lp->palVersion = 0x300;
	lp->palNumEntries = 256;
	for (i = 0; i < 256; i++) {
		BYTE r, g, b;
		sp_test_color(i, &r, &g, &b);
		lp->palPalEntry[i].peRed = r;
		lp->palPalEntry[i].peGreen = g;
		lp->palPalEntry[i].peBlue = b;
		/* Only the temporary animation palette needs PC_RESERVED. */
		lp->palPalEntry[i].peFlags = animation ? (PC_RESERVED | PC_NOCOLLAPSE) : 0;
	}
	return CreatePalette(lp);
}

static int sp_gdi_begin(SPGdi *g, const SPMode *m)
{
	int ok = 1;
	memset(g, 0, sizeof *g);
	g->w = m->w; g->h = m->h; g->bpp = m->bpp;
	g->screen = GetDC(g_wnd);
	if (!g->screen) {
		err("GetDC", (long)GetLastError());
		return 0;
	}
	/* Realize identity indices before creating an 8-bit DIB: its color
	 * table is copied from the actual system palette. */
	if (m->bpp == 8) {
		g->pal = sp_test_palette(0);
		if (!sp_bool(g->pal != NULL, "CreatePalette")) {
			ok = 0;
		} else {
			g->old_syspal = SetSystemPaletteUse(g->screen, SYSPAL_NOSTATIC);
			if (g->old_syspal == SYSPAL_ERROR) {
				err("SetSystemPaletteUse SYSPAL_NOSTATIC", (long)GetLastError());
				ok = 0;
			} else {
				g->oldpal = SelectPalette(g->screen, g->pal, FALSE);
				if (!g->oldpal) {
					err("SelectPalette screen", (long)GetLastError());
					ok = 0;
				} else if (!sp_bool(RealizePalette(g->screen) != GDI_ERROR,
						    "RealizePalette screen")) {
					ok = 0;
				}
			}
		}
	}
	if (ok) {
		ok &= sp_dib_create(g->screen, &g->ref, m->w, m->h, m->bpp);
		ok &= sp_dib_create(g->screen, &g->read, m->w, m->h, m->bpp);
		ok &= sp_dib_create(g->screen, &g->src, m->w, m->h, m->bpp);
		ok &= sp_dib_create(g->screen, &g->tmp, m->w, m->h, m->bpp);
	}
	if (ok && m->bpp == 8) {
		SelectPalette(g->ref.dc, g->pal, FALSE); RealizePalette(g->ref.dc);
		SelectPalette(g->read.dc, g->pal, FALSE); RealizePalette(g->read.dc);
		SelectPalette(g->src.dc, g->pal, FALSE); RealizePalette(g->src.dc);
		SelectPalette(g->tmp.dc, g->pal, FALSE); RealizePalette(g->tmp.dc);
	}
	g->ok = ok;
	if (!ok) {
		sp_skip("GDI function check", "DIB or palette creation failed");
		/* g->ok is false; caller still calls sp_gdi_end for cleanup. */
	}
	return ok;
}

static void sp_gdi_end(SPGdi *g)
{
	/* DIB DCs still have the shared palette selected: destroy them first. */
	sp_dib_release(&g->tmp);
	sp_dib_release(&g->src);
	sp_dib_release(&g->read);
	sp_dib_release(&g->ref);
	if (g->pal) {
		if (g->screen && g->old_syspal != SYSPAL_ERROR) {
			SetSystemPaletteUse(g->screen, g->old_syspal);
			if (g->oldpal)
				SelectPalette(g->screen, g->oldpal, FALSE);
			RealizePalette(g->screen);
		}
		DeleteObject(g->pal);
	}
	if (g->screen)
		ReleaseDC(g_wnd, g->screen);
	memset(g, 0, sizeof *g);
}

static COLORREF sp_gdi_color(const SPGdi *g, int r, int gg, int b, int index)
{
	if (g->bpp == 8)
		return PALETTEINDEX(index);
	return RGB(r, gg, b);
}

/* Full-intensity magenta is represented exactly in 5-5-5, 5-6-5, 24 and
 * 32 bits.  Low values such as RGB(1,2,3) all round to zero in 5-6-5, so
 * they cannot be used as an exact GetPixel expectation.  The 8-bit form
 * remains palette index 77 and is checked against its realized RGB entry. */
static COLORREF sp_gdi_known_color(const SPGdi *g)
{
	return sp_gdi_color(g, 255, 0, 255, 77);
}

/* GetPixel may return either the requested PALETTEINDEX form or the realized
 * system RGB value, depending on the DC.  Read the actual system entry for
 * validation; the DIB color tables were copied from these same entries. */
static COLORREF sp_gdi_expected_rgb(const SPGdi *g, int index, COLORREF requested)
{
	PALETTEENTRY pe;
	if (g->bpp != 8)
		return requested;
	if (!g->screen || GetSystemPaletteEntries(g->screen, index, 1, &pe) != 1)
		return (COLORREF)-1;
	return RGB(pe.peRed, pe.peGreen, pe.peBlue);
}

static int sp_gdi_fill(SPGdi *g, COLORREF color)
{
	HBRUSH br = CreateSolidBrush(color);
	HGDIOBJ old[3];
	HDC dc[3];
	int i, ok = 1;
	if (!sp_bool(br != NULL, "CreateSolidBrush"))
		return 0;
	/* Never clear src or tmp here: callers prepare those independently. */
	dc[0] = g->screen; dc[1] = g->ref.dc; dc[2] = g->read.dc;
	for (i = 0; i < 3; i++) {
		old[i] = SelectObject(dc[i], br);
		ok &= sp_bool(PatBlt(dc[i], 0, 0, g->w, g->h, PATCOPY), "PatBlt reset");
	}
	for (i = 0; i < 3; i++)
		SelectObject(dc[i], old[i]);
	DeleteObject(br);
	return ok;
}

static int g_sp_last_gdi_readback_call_ok;

/* Read back the window and compare it with ref.  GdiFlush plus a
 * GetPixel sync precede every readback so pending drawing has reached
 * the screen.  An exact comparison that finds mismatches is confirmed
 * with one more synced re-read: a mismatch that vanishes is an unstable
 * readback (REPORT, not counted), a persistent one is an ERROR. */
static int sp_gdi_readback_vs(SPGdi *g, const char *name, int exact,
			      const SPDib *ref, int *confirmed_mismatch)
{
	int n1, n2, b;
	if (confirmed_mismatch)
		*confirmed_mismatch = 0;
	g_sp_last_gdi_readback_call_ok = 0;
	if (!g->read.bits || !ref->bits || g->read.w != ref->w ||
	    g->read.h != ref->h || g->read.bpp != ref->bpp) {
		sp_dib_compare(&g->read, ref, name, exact);
		return 0;
	}
	b = sp_dib_bytes(&g->read);
	if (!sp_bool(GdiFlush(), "GdiFlush screen readback"))
		return 0;
	(void)GetPixel(g->screen, 0, 0);
	if (!sp_bool(BitBlt(g->read.dc, 0, 0, g->w, g->h,
			    g->screen, 0, 0, SRCCOPY), "BitBlt screen readback"))
		return 0;
	g_sp_last_gdi_readback_call_ok = 1;
	n1 = sp_scan_pixels(g->read.bits, g->read.stride, ref->bits, ref->stride,
			    g->w, g->h, b);
	if (n1 == 0) {
		out("  PIXELS: %s: %s\n", name,
		    exact ? "exact match" : "match (report-only test)");
		return 1;
	}
	if (!exact) {
		sp_log_mm("REPORT", name, n1, " (not counted)");
		return 0;
	}
	sp_log_mm("REPORT", name, n1, " (first read, unconfirmed)");
	out("  REPORT: %s: confirming with a synced re-read\n", name);
	if (!sp_bool(GdiFlush(), "GdiFlush confirm readback"))
		return 0;
	(void)GetPixel(g->screen, 0, 0);
	if (!sp_bool(BitBlt(g->read.dc, 0, 0, g->w, g->h,
			    g->screen, 0, 0, SRCCOPY), "BitBlt confirm readback"))
		return 0;
	n2 = sp_scan_pixels(g->read.bits, g->read.stride, ref->bits, ref->stride,
			    g->w, g->h, b);
	if (n2 == 0) {
		g_sp_unstable++;
		out("  REPORT: %s: unstable readback, clean on re-read (not counted)\n",
		    name);
		out("  PIXELS: %s: exact match on confirming re-read\n", name);
		return 1;
	}
	out("  REPORT: %s: %d mismatching pixel(s) confirmed on re-read\n", name, n2);
	if (confirmed_mismatch)
		*confirmed_mismatch = 1;
	return sp_dib_compare(&g->read, ref, name, 1);
}

static int sp_gdi_readback(SPGdi *g, const char *name, int exact)
{
	return sp_gdi_readback_vs(g, name, exact, &g->ref, NULL);
}

/* After a failed exact readback, put the reference back on the screen so
 * a following step that copies from the screen tests its own blit and not
 * the earlier failure.  The restore is one full-window memory-to-screen
 * BitBlt, read back after the same GdiFlush plus GetPixel sync; nothing is
 * counted or logged here.  Returns 1 when the screen matches ref again. */
static int sp_gdi_restore_screen(SPGdi *g)
{
	if (!g->read.bits || !g->ref.bits)
		return 0;
	if (!BitBlt(g->screen, 0, 0, g->w, g->h, g->ref.dc, 0, 0, SRCCOPY) ||
	    !GdiFlush())
		return 0;
	(void)GetPixel(g->screen, 0, 0);
	if (!BitBlt(g->read.dc, 0, 0, g->w, g->h, g->screen, 0, 0, SRCCOPY))
		return 0;
	return sp_scan_pixels(g->read.bits, g->read.stride, g->ref.bits,
			      g->ref.stride, g->w, g->h,
			      sp_dib_bytes(&g->read)) == 0;
}

/* After a failed overlap blit comparison, log the first mismatching
 * destination pixel and its mapped source pixel, each from the screen
 * readback and from the reference.  If the source pixels already
 * differ, the source was wrong before this blit; if they agree, the
 * blit itself changed the pixel. */
static void sp_probe_overlap(SPGdi *g, int dx, int dy, int sx, int sy)
{
	int mx = g_sp_mm_x, my = g_sp_mm_y;
	int x = sx + (mx - dx), y = sy + (my - dy);
	int b = sp_dib_bytes(&g->read), k;
	char dg[8 * 2 + 1], dr[8 * 2 + 1], sg[8 * 2 + 1], sr[8 * 2 + 1], t[4];
	if (mx < 0 || my < 0 || mx >= g->w || my >= g->h ||
	    x < 0 || y < 0 || x >= g->w || y >= g->h)
		return;
	dg[0] = dr[0] = sg[0] = sr[0] = 0;
	for (k = 0; k < b && k < 8; k++) {
		snprintf(t, sizeof t, "%02x",
			 g->read.bits[my * g->read.stride + mx * b + k]);
		strcat(dg, t);
		snprintf(t, sizeof t, "%02x",
			 g->ref.bits[my * g->ref.stride + mx * b + k]);
		strcat(dr, t);
		snprintf(t, sizeof t, "%02x",
			 g->read.bits[y * g->read.stride + x * b + k]);
		strcat(sg, t);
		snprintf(t, sizeof t, "%02x",
			 g->ref.bits[y * g->ref.stride + x * b + k]);
		strcat(sr, t);
	}
	out("  REPORT: overlap probe: dest %d,%d screen %s ref %s; source %d,%d screen %s ref %s (%s)\n",
	    mx, my, dg, dr, x, y, sg, sr,
	    strcmp(sg, sr) ? "source already differs" : "source agrees, blit changed the pixel");
}

static void sp_gdi_pair_patblt(SPGdi *g, int x, int y, int w, int h, DWORD rop)
{
	sp_bool(PatBlt(g->screen, x, y, w, h, rop), "PatBlt screen");
	sp_bool(PatBlt(g->ref.dc, x, y, w, h, rop), "PatBlt reference");
}

static void sp_gdi_pair_bitblt(SPGdi *g, int dx, int dy, int w, int h,
			       int sx, int sy, DWORD rop, int screen_source)
{
	HDC a = screen_source ? g->screen : g->src.dc;
	HDC b = screen_source ? g->ref.dc : g->src.dc;
	sp_bool(BitBlt(g->screen, dx, dy, w, h, a, sx, sy, rop), "BitBlt screen");
	sp_bool(BitBlt(g->ref.dc, dx, dy, w, h, b, sx, sy, rop), "BitBlt reference");
}

static void sp_gdi_pair_line(SPGdi *g, int x0, int y0, int x1, int y1)
{
	sp_bool(MoveToEx(g->screen, x0, y0, NULL), "MoveToEx screen");
	sp_bool(LineTo(g->screen, x1, y1), "LineTo screen");
	sp_bool(MoveToEx(g->ref.dc, x0, y0, NULL), "MoveToEx reference");
	sp_bool(LineTo(g->ref.dc, x1, y1), "LineTo reference");
}

/* Fill a DIB with a deterministic byte pattern. This is one frame fill,
 * not a repeated workload. */
static void sp_dib_pattern(SPDib *d, unsigned seed)
{
	int x, y, rowbytes = d->w * sp_dib_bytes(d);
	for (y = 0; y < d->h; y++) {
		BYTE *row = d->bits + y * d->stride;
		for (x = 0; x < rowbytes; x++)
			row[x] = (BYTE)(x * 13 + y * 7 + seed + (x / 16) * (y / 16));
	}
}

/* Fill a BITMAPINFO with exactly the format of an existing DIB section. */
static void sp_dib_info(BYTE *storage, const SPDib *d)
{
	BITMAPINFO *bi = (BITMAPINFO *)storage;
	memset(storage, 0, sizeof(BITMAPINFOHEADER) + 12 + 256 * sizeof(RGBQUAD));
	bi->bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
	bi->bmiHeader.biWidth = d->w;
	bi->bmiHeader.biHeight = -d->h; /* top-down: same layout as the section */
	bi->bmiHeader.biPlanes = 1;
	bi->bmiHeader.biBitCount = (WORD)(d->bpp == 15 ? 16 : d->bpp);
	if (d->bpp == 15 || d->bpp == 16) {
		DWORD *masks = (DWORD *)(storage + sizeof(BITMAPINFOHEADER));
		bi->bmiHeader.biCompression = BI_BITFIELDS;
		if (d->bpp == 16) {
			masks[0] = 0xF800; masks[1] = 0x07E0; masks[2] = 0x001F;
		} else {
			masks[0] = 0x7C00; masks[1] = 0x03E0; masks[2] = 0x001F;
		}
	} else if (d->bpp == 8) {
		RGBQUAD *pal = (RGBQUAD *)(storage + sizeof(BITMAPINFOHEADER));
		bi->bmiHeader.biCompression = BI_RGB;
		memcpy(pal, d->pal, sizeof d->pal);
	}
}

/* GetDIBits from a compatible bitmap needs an unselected bitmap and a
 * bottom-up destination on the old Win9x DIB path.  Stage into a real buffer,
 * then copy bottom-up rows into the top-down DIB reference; never subtract a
 * row from a pointer to manufacture a last-row address. */
static void sp_gdi_getdibits_check(SPGdi *g, BITMAPINFO *bi)
{
	HDC dc = NULL;
	HBITMAP bmp = NULL, old = NULL;
	HPALETTE oldpal = NULL;
	BYTE *stage = NULL;
	BITMAPINFOHEADER saved_header = bi->bmiHeader;
	size_t rowbytes = (size_t)g->src.w * sp_dib_bytes(&g->src);
	int y, ok, selected = 0, pal_selected = 0;

	dc = CreateCompatibleDC(g->screen);
	if (!dc) {
		err("CreateCompatibleDC GetDIBits", (long)GetLastError());
		goto done;
	}
	bmp = CreateCompatibleBitmap(g->screen, g->src.w, g->src.h);
	if (!bmp) {
		err("CreateCompatibleBitmap GetDIBits", (long)GetLastError());
		goto done;
	}
	stage = (BYTE *)malloc((size_t)g->tmp.stride * g->src.h);
	if (!stage) {
		err("allocate GetDIBits bottom-up staging", 0);
		goto done;
	}
	old = SelectObject(dc, bmp);
	if (!old || old == HGDI_ERROR) {
		err("SelectObject GetDIBits bitmap", (long)GetLastError());
		old = NULL;
		goto done;
	}
	selected = 1;
	if (g->pal) {
		oldpal = SelectPalette(dc, g->pal, FALSE);
		if (!oldpal) {
			err("SelectPalette GetDIBits", (long)GetLastError());
			goto done;
		}
		pal_selected = 1;
		sp_bool(RealizePalette(dc) != GDI_ERROR, "RealizePalette GetDIBits");
	}
	if (!sp_bool(BitBlt(dc, 0, 0, g->src.w, g->src.h,
			    g->src.dc, 0, 0, SRCCOPY), "BitBlt GetDIBits source"))
		goto done;
	/* GetDIBits requires the compatible bitmap to be unselected. */
	if (!sp_bool(SelectObject(dc, old) != NULL, "Restore GetDIBits bitmap"))
		goto done;
	selected = 0;
	bi->bmiHeader.biHeight = g->src.h; /* positive: bottom-up staging */
	ok = GetDIBits(dc, bmp, 0, g->src.h, stage, bi, DIB_RGB_COLORS);
	sp_bool(ok != 0, "GetDIBits");
	if (ok) {
		for (y = 0; y < g->src.h; y++)
			memcpy(g->tmp.bits + (size_t)y * g->tmp.stride,
			       stage + (size_t)(g->src.h - 1 - y) * g->tmp.stride,
			       rowbytes);
		sp_dib_compare(&g->tmp, &g->src, "GetDIBits pixels", 1);
	}
done:
	bi->bmiHeader = saved_header;
	if (dc && pal_selected)
		SelectPalette(dc, oldpal, FALSE);
	if (dc && selected && old)
		SelectObject(dc, old);
	if (bmp)
		DeleteObject(bmp);
	if (dc)
		DeleteDC(dc);
	free(stage);
}

/* ---------------------------------------------------- GDI function check */

static void sp_gdi_functions(const SPMode *m, int mode_index)
{
	SPGdi g;
	char name[96], mtext[32];
	HBRUSH brush, oldbrush;
	HPEN pen, oldpen;
	RECT r;
	int i, ok;
	static const DWORD rops[] = {
		SRCCOPY, SRCINVERT, SRCAND, SRCPAINT, PATINVERT, DSTINVERT, BLACKNESS, WHITENESS
	};
	(void)mode_index;
	sp_mode_text(m, mtext, sizeof mtext);
	snprintf(name, sizeof name, "GDI function check %s", mtext);
	if (!sp_budget(name, 1500))
		return;
	progress(name);
	out("\nGDI function check %s (one call per step)\n", mtext);
	if (!sp_gdi_begin(&g, m)) {
		sp_gdi_end(&g);
		return;
	}
	log_gdi_caps(g.screen);
#define SP_GDI_STEP(name, ms) do { \
	if (!sp_budget(name, ms)) { sp_gdi_end(&g); return; } \
} while (0)
	SP_GDI_STEP("GDI solid fills", 1000);

	/* Solid PatBlt and FillRect, exact against the software DIB. */
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	brush = CreateSolidBrush(sp_gdi_color(&g, 240, 15, 140, 37));
	oldbrush = SelectObject(g.screen, brush);
	SelectObject(g.ref.dc, brush);
	sp_gdi_pair_patblt(&g, 13, 17, m->w > 320 ? 320 : m->w - 13,
			   m->h > 240 ? 240 : m->h - 17, PATCOPY);
	sp_gdi_readback(&g, "PatBlt solid fill", 1);
	r.left = 21; r.top = 29; r.right = r.left + 160; r.bottom = r.top + 120;
	sp_bool(FillRect(g.screen, &r, brush), "FillRect screen");
	sp_bool(FillRect(g.ref.dc, &r, brush), "FillRect reference");
	sp_gdi_readback(&g, "FillRect", 1);
	SelectObject(g.screen, oldbrush);
	SelectObject(g.ref.dc, oldbrush);
	DeleteObject(brush);

	/* Memory to screen, screen to screen (overlap in both directions),
	 * and screen to memory. */
	SP_GDI_STEP("GDI BitBlt directions", 1500);
	sp_dib_pattern(&g.src, 3);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_gdi_pair_bitblt(&g, 0, 0, m->w, m->h, 0, 0, SRCCOPY, 0);
	sp_gdi_readback(&g, "BitBlt memory to screen", 1);
	sp_gdi_pair_bitblt(&g, 31, 27, m->w - 62, m->h - 54, 0, 0, SRCCOPY, 1);
	if (!sp_gdi_readback(&g, "BitBlt overlap down-right", 1))
		sp_probe_overlap(&g, 31, 27, 0, 0);
	sp_gdi_pair_bitblt(&g, 0, 0, m->w - 62, m->h - 54, 31, 27, SRCCOPY, 1);
	if (!sp_gdi_readback(&g, "BitBlt overlap up-left", 1))
		sp_probe_overlap(&g, 0, 0, 31, 27);
	sp_bool(BitBlt(g.tmp.dc, 0, 0, g.w, g.h, g.ref.dc, 0, 0, SRCCOPY),
		"BitBlt reference to memory");
	sp_gdi_readback_vs(&g, "BitBlt screen to memory pixels", 1, &g.tmp, NULL);

	/* ROP set, each as one separate test step. */
	for (i = 0; i < (int)(sizeof rops / sizeof rops[0]); i++) {
		SP_GDI_STEP("GDI ROP set", 800);
		sp_dib_pattern(&g.src, (unsigned)i + 11);
		sp_gdi_fill(&g, sp_gdi_color(&g, 80, 90, 100, 23));
		sp_gdi_pair_bitblt(&g, 0, 0, m->w < 256 ? m->w : 256,
				   m->h < 256 ? m->h : 256, 0, 0, rops[i], 0);
		snprintf(name, sizeof name, "BitBlt ROP %08lx", (unsigned long)rops[i]);
		sp_gdi_readback(&g, name, 1);
	}

	/* SetPixel/GetPixel and horizontal, vertical and all eight octants. */
	SP_GDI_STEP("GDI pixels and lines", 1000);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	{
		COLORREF c = sp_gdi_known_color(&g), a, b;
		COLORREF expected = sp_gdi_expected_rgb(&g, 77, c);
		if (expected == (COLORREF)-1)
			err("GetSystemPaletteEntries SetPixel check", (long)GetLastError());
		sp_bool(SetPixel(g.screen, 5, 7, c) != (COLORREF)-1, "SetPixel screen");
		sp_bool(SetPixel(g.ref.dc, 5, 7, c) != (COLORREF)-1, "SetPixel reference");
		a = GetPixel(g.screen, 5, 7); b = GetPixel(g.ref.dc, 5, 7);
		if (a == (COLORREF)-1 || b == (COLORREF)-1 ||
		    (expected != (COLORREF)-1 &&
		     ((a != c && a != expected) || (b != c && b != expected)))) {
			g_errors++;
			out("  ERROR: SetPixel/GetPixel got %06lx and %06lx, requested %06lx, expected RGB %06lx\n",
			    (unsigned long)a, (unsigned long)b, (unsigned long)c,
			    (unsigned long)expected);
		} else {
			out("  PIXELS: SetPixel/GetPixel exact match\n");
		}
	}
	pen = CreatePen(PS_SOLID, 1, sp_gdi_color(&g, 255, 255, 255, 201));
	oldpen = SelectObject(g.screen, pen);
	SelectObject(g.ref.dc, pen);
	sp_gdi_pair_line(&g, 0, 40, m->w - 1, 40);
	sp_gdi_pair_line(&g, 40, 0, 40, m->h - 1);
	sp_gdi_readback(&g, "horizontal and vertical lines", 0);
	for (i = 0; i < 8; i++) {
		int x = 60 + (i & 3) * 70, y = 60 + (i >> 2) * 70;
		static const int dx[8] = {80, 80, 80, 0, -80, -80, -80, 0};
		static const int dy[8] = {0, 40, 80, 80, 80, 40, 0, -80};
		sp_gdi_pair_line(&g, x, y, x + dx[i], y + dy[i]);
	}
	sp_gdi_readback(&g, "lines in eight octants", 0);
	SelectObject(g.screen, oldpen);
	SelectObject(g.ref.dc, oldpen);
	DeleteObject(pen);

	/* Rectangle exact; Ellipse and text report only. */
	SP_GDI_STEP("GDI shapes and text", 1000);
	brush = CreateSolidBrush(sp_gdi_color(&g, 10, 180, 30, 44));
	pen = CreatePen(PS_SOLID, 1, sp_gdi_color(&g, 250, 240, 20, 45));
	oldbrush = SelectObject(g.screen, brush); SelectObject(g.ref.dc, brush);
	oldpen = SelectObject(g.screen, pen); SelectObject(g.ref.dc, pen);
	/* The preceding line checks are REPORT only and may legitimately leave
	 * different endpoint pixels.  Start Rectangle from a clean shared frame
	 * so those known differences are not charged to this exact test. */
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_bool(Rectangle(g.screen, 70, 70, 220, 180), "Rectangle screen");
	sp_bool(Rectangle(g.ref.dc, 70, 70, 220, 180), "Rectangle reference");
	sp_gdi_readback(&g, "Rectangle", 1);
	sp_bool(Ellipse(g.screen, 240, 70, 390, 180), "Ellipse screen");
	sp_bool(Ellipse(g.ref.dc, 240, 70, 390, 180), "Ellipse reference");
	sp_gdi_readback(&g, "Ellipse", 0);
	SetBkMode(g.screen, TRANSPARENT); SetBkMode(g.ref.dc, TRANSPARENT);
	SetTextColor(g.screen, sp_gdi_color(&g, 255, 255, 255, 210));
	SetTextColor(g.ref.dc, sp_gdi_color(&g, 255, 255, 255, 210));
	sp_bool(TextOutA(g.screen, 20, 220, "GDI TextOut 0123456789",
			 (int)strlen("GDI TextOut 0123456789")), "TextOut screen");
	sp_bool(TextOutA(g.ref.dc, 20, 220, "GDI TextOut 0123456789",
			 (int)strlen("GDI TextOut 0123456789")), "TextOut reference");
	sp_gdi_readback(&g, "TextOut", 0);
	r.left = 20; r.top = 250; r.right = 400; r.bottom = 280;
	sp_bool(ExtTextOutA(g.screen, 20, 250, ETO_CLIPPED, &r,
			    "ExtTextOut ABCDEFG", (int)strlen("ExtTextOut ABCDEFG"), NULL),
		"ExtTextOut screen");
	sp_bool(ExtTextOutA(g.ref.dc, 20, 250, ETO_CLIPPED, &r,
			    "ExtTextOut ABCDEFG", (int)strlen("ExtTextOut ABCDEFG"), NULL),
		"ExtTextOut reference");
	sp_gdi_readback(&g, "ExtTextOut", 0);
	SelectObject(g.screen, oldbrush); SelectObject(g.ref.dc, oldbrush);
	SelectObject(g.screen, oldpen); SelectObject(g.ref.dc, oldpen);
	DeleteObject(brush); DeleteObject(pen);

	/* Host-to-screen transfers and GetDIBits. The same source and
	 * parameters go to the screen and the independent DIB reference. */
	SP_GDI_STEP("GDI DIB transfers", 1800);
	sp_dib_pattern(&g.src, 91);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_bool(StretchBlt(g.screen, 0, 0, m->w, m->h, g.src.dc,
			   0, 0, m->w / 2, m->h / 2, SRCCOPY), "StretchBlt screen");
	sp_bool(StretchBlt(g.ref.dc, 0, 0, m->w, m->h, g.src.dc,
			   0, 0, m->w / 2, m->h / 2, SRCCOPY), "StretchBlt reference");
	sp_gdi_readback(&g, "StretchBlt", 1);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	{
		BITMAPINFO *bi;
		BYTE storage[sizeof(BITMAPINFOHEADER) + 12 + 256 * sizeof(RGBQUAD)];
		sp_dib_info(storage, &g.src);
		bi = (BITMAPINFO *)storage;
		ok = SetDIBitsToDevice(g.screen, 0, 0, m->w < 256 ? m->w : 256,
				       m->h < 256 ? m->h : 256, 0, 0, 0, g.src.h,
				       g.src.bits, bi, DIB_RGB_COLORS);
		sp_bool(ok != 0, "SetDIBitsToDevice screen");
		ok = SetDIBitsToDevice(g.ref.dc, 0, 0, m->w < 256 ? m->w : 256,
				       m->h < 256 ? m->h : 256, 0, 0, 0, g.src.h,
				       g.src.bits, bi, DIB_RGB_COLORS);
		sp_bool(ok != 0, "SetDIBitsToDevice reference");
		sp_gdi_readback(&g, "SetDIBitsToDevice", 1);
		ok = StretchDIBits(g.screen, 0, 0, m->w, m->h, 0, 0,
				   g.src.w, g.src.h, g.src.bits, bi, DIB_RGB_COLORS, SRCCOPY);
		sp_bool(ok != 0, "StretchDIBits screen");
		ok = StretchDIBits(g.ref.dc, 0, 0, m->w, m->h, 0, 0,
				   g.src.w, g.src.h, g.src.bits, bi, DIB_RGB_COLORS, SRCCOPY);
		sp_bool(ok != 0, "StretchDIBits reference");
		sp_gdi_readback(&g, "StretchDIBits", 1);
		sp_gdi_getdibits_check(&g, bi);
	}

	/* Palette calls are optional outside 8-bit modes. */
	SP_GDI_STEP("GDI palette calls", 500);
	if (m->bpp == 8) {
		HPALETTE p = sp_test_palette(1), old;
		PALETTEENTRY pe[256];
		if (sp_bool(p != NULL, "CreatePalette function check")) {
			old = SelectPalette(g.screen, p, FALSE);
			sp_bool(RealizePalette(g.screen) != GDI_ERROR, "RealizePalette");
			/* AnimatePalette needs initialized entries; make a real
			 * one-call check with the current palette entries. */
			if (sp_bool(GetPaletteEntries(p, 0, 256, pe) != 0, "GetPaletteEntries")) {
				for (i = 0; i < 256; i++)
					pe[i].peFlags = PC_RESERVED | PC_NOCOLLAPSE;
				pe[0].peRed ^= 1;
				sp_bool(AnimatePalette(p, 0, 256, pe), "AnimatePalette");
			}
			SelectPalette(g.screen, old, FALSE);
			RealizePalette(g.screen);
			DeleteObject(p);
		}
	} else {
		sp_skip("GDI palette animation", "not an 8-bit mode");
	}
	sp_gdi_end(&g);
#undef SP_GDI_STEP
}

/* ------------------------------------------- DirectDraw suite */

typedef struct {
	HMODULE lib;
	LPDIRECTDRAW dd;
	LPDIRECTDRAW2 dd2;
	LPDIRECTDRAWSURFACE prim, back, video, system;
	LPDIRECTDRAWPALETTE pal;
	LPDIRECTDRAWCLIPPER clipper;
	SPMode mode;
	int rowbytes, bytes;
	DWORD rmask, gmask, bmask;
	BYTE *expected;
	int back_video;
	int exclusive;
} SPDD;

static int g_sp_last_compare_lock_ok;

static void sp_visual_dd(SPDD *d);
static void sp_dd_overlay(SPDD *d);

static unsigned sp_mask_shift(DWORD mask)
{
	unsigned s = 0;
	if (!mask)
		return 0;
	while (!(mask & 1)) {
		mask >>= 1;
		s++;
	}
	return s;
}

static DWORD sp_pack_component(unsigned value, DWORD mask)
{
	unsigned shift, maximum;
	if (!mask)
		return 0;
	shift = sp_mask_shift(mask);
	maximum = mask >> shift;
	return ((((value * maximum + 127) / 255) & maximum) << shift) & mask;
}

static DWORD sp_pack(const SPDD *d, unsigned r, unsigned g, unsigned b, unsigned index)
{
	if (d->mode.bpp == 8)
		return index & 0xff;
	return sp_pack_component(r, d->rmask) | sp_pack_component(g, d->gmask) |
		sp_pack_component(b, d->bmask);
}

static DWORD sp_get_packed(const BYTE *p, int bytes)
{
	if (bytes == 1)
		return p[0];
	if (bytes == 2)
		return (DWORD)p[0] | ((DWORD)p[1] << 8);
	if (bytes == 3)
		return (DWORD)p[0] | ((DWORD)p[1] << 8) | ((DWORD)p[2] << 16);
	return (DWORD)p[0] | ((DWORD)p[1] << 8) | ((DWORD)p[2] << 16) |
		((DWORD)p[3] << 24);
}

static void sp_put_packed(BYTE *p, int bytes, DWORD v)
{
	int i;
	for (i = 0; i < bytes; i++)
		p[i] = (BYTE)(v >> (8 * i));
}

static DWORD sp_pattern_pixel(const SPDD *d, int x, int y, unsigned seed)
{
	unsigned r = (unsigned)(x * 3 + y * 5 + seed) & 255;
	unsigned g = (unsigned)(x * 7 + y * 2 + seed * 3) & 255;
	unsigned b = (unsigned)(x + y * 11 + seed * 7) & 255;
	unsigned index = (unsigned)(x / 8 + y / 8 + seed) & 255;
	/* Zero is the sprite colour key in every pixel format. */
	if ((seed & 0x100) && !((x / 16 + y / 16) & 1))
		return sp_pack(d, 0, 0, 0, 0);
	return sp_pack(d, r, g, b, index);
}

static void sp_expected_solid(SPDD *d, DWORD pixel)
{
	int x, y;
	for (y = 0; y < d->mode.h; y++)
		for (x = 0; x < d->mode.w; x++)
			sp_put_packed(d->expected + y * d->rowbytes + x * d->bytes,
				      d->bytes, pixel);
}

static void sp_expected_pattern(SPDD *d, unsigned seed)
{
	int x, y;
	for (y = 0; y < d->mode.h; y++)
		for (x = 0; x < d->mode.w; x++)
			sp_put_packed(d->expected + y * d->rowbytes + x * d->bytes, d->bytes,
				      sp_pattern_pixel(d, x, y, seed));
}

static void sp_expected_sprite(SPDD *d, int dx, int dy, int size, unsigned seed,
			       int keyed)
{
	int x, y;
	for (y = 0; y < size; y++) {
		if (dy + y < 0 || dy + y >= d->mode.h)
			continue;
		for (x = 0; x < size; x++) {
			DWORD p;
			if (dx + x < 0 || dx + x >= d->mode.w)
				continue;
			p = sp_pattern_pixel(d, x, y, seed);
			if (keyed && p == sp_pack(d, 0, 0, 0, 0))
				continue;
			sp_put_packed(d->expected + (dy + y) * d->rowbytes +
				      (dx + x) * d->bytes, d->bytes, p);
		}
	}
}

static void sp_dd_frames_release(SPDD *d)
{
	if (d->system) IDirectDrawSurface_Release(d->system);
	if (d->video) IDirectDrawSurface_Release(d->video);
	if (d->back) IDirectDrawSurface_Release(d->back);
	if (d->prim) IDirectDrawSurface_Release(d->prim);
	if (d->pal) IDirectDrawPalette_Release(d->pal);
	if (d->clipper) IDirectDrawClipper_Release(d->clipper);
	d->system = NULL; d->video = NULL; d->back = NULL; d->prim = NULL;
	d->pal = NULL; d->clipper = NULL;
	d->back_video = 0;
	if (d->expected) free(d->expected);
	d->expected = NULL;
}

static int sp_dd_set_mode(SPDD *d, const SPMode *m)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	double t0, elapsed;
	char name[80], mtext[32];
	sp_mode_text(m, mtext, sizeof mtext);
	snprintf(g_sp_mode_tag, sizeof g_sp_mode_tag, "%s", mtext);
	snprintf(name, sizeof name, "DirectDraw SetDisplayMode %s", mtext);
	if (!sp_budget(name, 1500))
		return 0;
	progress(name);
	t0 = now_ms();
	hr = IDirectDraw_SetDisplayMode(d->dd, m->w, m->h, m->bpp);
	elapsed = now_ms() - t0;
	out("  MODE SET: %s %.3f ms\n", mtext, elapsed);
	if (!sp_hr(hr, "SetDisplayMode"))
		return 0;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDraw_GetDisplayMode(d->dd, &desc);
	if (!sp_hr(hr, "GetDisplayMode after SetDisplayMode"))
		return 0;
	if ((int)desc.dwWidth != m->w || (int)desc.dwHeight != m->h ||
	    (int)desc.ddpfPixelFormat.dwRGBBitCount != m->bpp) {
		sp_count_error("DD mode readback");
		out("  ERROR: GetDisplayMode returned %lux%lux%lu, want %s\n",
		    (unsigned long)desc.dwWidth, (unsigned long)desc.dwHeight,
		    (unsigned long)desc.ddpfPixelFormat.dwRGBBitCount, mtext);
		return 0;
	}
	if ((m->source & 4u) && !(desc.ddsCaps.dwCaps & DDSCAPS_MODEX))
		out("  REPORT: Mode X was requested through DDSCL_ALLOWMODEX, but GetDisplayMode did not confirm DDSCAPS_MODEX\n");
	if (m->bpp == 16 && desc.ddpfPixelFormat.dwGBitMask != 0x07e0 &&
	    desc.ddpfPixelFormat.dwGBitMask != 0x03e0) {
		sp_count_error("DD 16-bit green mask");
		out("  ERROR: 16-bit green mask %08lx is neither 5-6-5 nor 5-5-5\n",
		    (unsigned long)desc.ddpfPixelFormat.dwGBitMask);
	}
	d->mode = *m;
	d->bytes = (m->bpp + 7) / 8;
	d->rowbytes = m->w * d->bytes;
	d->rmask = desc.ddpfPixelFormat.dwRBitMask;
	d->gmask = desc.ddpfPixelFormat.dwGBitMask;
	d->bmask = desc.ddpfPixelFormat.dwBBitMask;
	d->expected = (BYTE *)malloc((size_t)d->rowbytes * m->h);
	if (!d->expected) {
		err("allocate CPU reference frame", 0);
		return 0;
	}
	return 1;
}

static LPDIRECTDRAWSURFACE sp_dd_make_surface(SPDD *d, int w, int h, DWORD where)
{
	DDSURFACEDESC desc;
	LPDIRECTDRAWSURFACE s = NULL;
	HRESULT hr;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	desc.dwFlags = DDSD_CAPS | DDSD_WIDTH | DDSD_HEIGHT;
	desc.ddsCaps.dwCaps = DDSCAPS_OFFSCREENPLAIN | where;
	desc.dwWidth = w; desc.dwHeight = h;
	hr = IDirectDraw_CreateSurface(d->dd, &desc, &s, NULL);
	if (hr != DD_OK)
		return NULL;
	return s;
}

static int sp_dd_create_frames(SPDD *d, int back_buffers)
{
	DDSURFACEDESC desc;
	DDSCAPS caps;
	HRESULT hr;
	if (!sp_budget("DD create surfaces", 1500))
		return 0;
	d->back_video = 0;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	desc.dwFlags = DDSD_CAPS | DDSD_BACKBUFFERCOUNT;
	desc.ddsCaps.dwCaps = DDSCAPS_PRIMARYSURFACE | DDSCAPS_FLIP | DDSCAPS_COMPLEX;
	desc.dwBackBufferCount = back_buffers;
	hr = IDirectDraw_CreateSurface(d->dd, &desc, &d->prim, NULL);
	if (!sp_hr(hr, "CreateSurface primary/flipping chain"))
		return 0;
	memset(&caps, 0, sizeof caps);
	caps.dwCaps = DDSCAPS_BACKBUFFER;
	hr = IDirectDrawSurface_GetAttachedSurface(d->prim, &caps, &d->back);
	if (!sp_hr(hr, "GetAttachedSurface back buffer"))
		return 0;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	if (IDirectDrawSurface_GetSurfaceDesc(d->back, &desc) == DD_OK)
		d->back_video = (desc.ddsCaps.dwCaps & DDSCAPS_VIDEOMEMORY) != 0;
	log_place("SP primary", d->prim);
	log_place("SP back buffer", d->back);
	out("  PLACEMENT: back buffer %s\n", d->back_video ? "video memory" : "system memory");
	d->video = sp_dd_make_surface(d, 256, 256, DDSCAPS_VIDEOMEMORY);
	if (!d->video)
		out("  SKIP: video-memory offscreen surface unavailable\n");
	d->system = sp_dd_make_surface(d, d->mode.w, d->mode.h, DDSCAPS_SYSTEMMEMORY);
	if (!d->system)
		out("  SKIP: system-memory frame surface unavailable\n");
	return 1;
}

/* Lock, write or read one complete frame, and unlock. The pitch check is
 * repeated here because every workload uses this path. */
static int sp_dd_write_surface(LPDIRECTDRAWSURFACE s, const SPDD *d,
			       const BYTE *frame, int w, int h, int rowbytes,
			       const char *name)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	int y;
	if (!s || !frame || !d || w <= 0 || h <= 0 || rowbytes != w * d->bytes) {
		sp_count_error(name);
		out("  ERROR: %s: invalid CPU frame geometry\n", name);
		return 0;
	}
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, name))
		return 0;
	if (desc.lPitch < rowbytes) {
		sp_count_error(name);
		out("  ERROR: %s: lPitch %ld < row bytes %d\n", name,
		    (long)desc.lPitch, rowbytes);
		IDirectDrawSurface_Unlock(s, NULL);
		return 0;
	}
	for (y = 0; y < h; y++)
		memcpy((BYTE *)desc.lpSurface + y * desc.lPitch,
		       frame + y * rowbytes, (size_t)rowbytes);
	hr = IDirectDrawSurface_Unlock(s, NULL);
	return sp_hr(hr, "Unlock after CPU write");
}

static int sp_dd_compare_surface(LPDIRECTDRAWSURFACE s, const SPDD *d,
				 const BYTE *frame, int w, int h, int rowbytes,
				 const char *name, int exact)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	int n1, n2;
	g_sp_last_compare_lock_ok = 0;
	if (!s || !frame || !d || w <= 0 || h <= 0 || rowbytes != w * d->bytes) {
		sp_count_error(name);
		out("  ERROR: %s: invalid CPU frame geometry\n", name);
		return 0;
	}
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	/* A lock/unlock cycle before the read forces blits still queued on
	 * the hardware to complete, so the readback cannot catch a blit
	 * mid-flight. */
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (SUCCEEDED(hr))
		IDirectDrawSurface_Unlock(s, NULL);
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, name))
		return 0;
	if (desc.lPitch < rowbytes) {
		sp_count_error(name);
		out("  ERROR: %s: lPitch %ld < row bytes %d\n", name,
		    (long)desc.lPitch, rowbytes);
		IDirectDrawSurface_Unlock(s, NULL);
		return 0;
	}
	g_sp_last_compare_lock_ok = 1;
	n1 = sp_scan_pixels((const BYTE *)desc.lpSurface, desc.lPitch, frame,
			    rowbytes, w, h, d->bytes);
	IDirectDrawSurface_Unlock(s, NULL);
	if (n1 == 0) {
		out("  PIXELS: %s: %s\n", name,
		    exact ? "exact match" : "match (report-only test)");
		return 1;
	}
	if (!exact) {
		sp_log_mm("REPORT", name, n1, " (not counted)");
		return 0;
	}
	sp_log_mm("REPORT", name, n1, " (first read, unconfirmed)");
	out("  REPORT: %s: confirming with a re-read\n", name);
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, name))
		return 0;
	if (desc.lPitch < rowbytes) {
		sp_count_error(name);
		out("  ERROR: %s: lPitch %ld < row bytes %d on re-read\n", name,
		    (long)desc.lPitch, rowbytes);
		IDirectDrawSurface_Unlock(s, NULL);
		return 0;
	}
	n2 = sp_scan_pixels((const BYTE *)desc.lpSurface, desc.lPitch, frame,
			    rowbytes, w, h, d->bytes);
	IDirectDrawSurface_Unlock(s, NULL);
	if (n2 == 0) {
		g_sp_unstable++;
		out("  REPORT: %s: unstable readback, clean on re-read (not counted)\n",
		    name);
		out("  PIXELS: %s: exact match on confirming re-read\n", name);
		return 1;
	}
	sp_count_error(name);
	out("  REPORT: %s: %d mismatching pixel(s) confirmed on re-read\n", name, n2);
	sp_log_mm("ERROR", name, n2, " (confirmed on re-read)");
	return 0;
}

/* After a failed source colour-key blit comparison, log everything that
 * decides the expected pixel at the first mismatch: the source pixel,
 * the key, the background fill and whether the reference expected a
 * skip (transparent) or a write. */
static void sp_probe_keyed(SPDD *d, int dx, int dy, unsigned seed)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	int sx = g_sp_mm_x - dx, sy = g_sp_mm_y - dy, b = d->bytes;
	DWORD srcv = 0, keyv = sp_pack(d, 0, 0, 0, 0);
	DWORD bgv = sp_pack(d, 0, 0, 0, 9), pat;
	if (!d->video || sx < 0 || sy < 0 || sx >= 256 || sy >= 256)
		return;
	pat = sp_pattern_pixel(d, sx, sy, seed);
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(d->video, NULL, &desc, DDLOCK_WAIT, NULL);
	if (SUCCEEDED(hr)) {
		if (desc.lPitch >= (long)((sx + 1) * b))
			srcv = sp_get_packed((const BYTE *)desc.lpSurface +
					     sy * desc.lPitch + sx * b, b);
		IDirectDrawSurface_Unlock(d->video, NULL);
	}
	out("  REPORT: keyed probe at %d,%d (source %d,%d): source %0*lx key %0*lx background %0*lx pattern %0*lx, expected %s\n",
	    g_sp_mm_x, g_sp_mm_y, sx, sy, b * 2, (unsigned long)srcv,
	    b * 2, (unsigned long)keyv, b * 2, (unsigned long)bgv,
	    b * 2, (unsigned long)pat,
	    pat == keyv ? "skip (transparent), background stays" : "write pattern pixel");
}

static int sp_dd_write_pattern_surface(LPDIRECTDRAWSURFACE s, SPDD *d,
				       int w, int h, unsigned seed)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	int x, y;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, "Lock pattern surface"))
		return 0;
	if (desc.lPitch < w * d->bytes) {
		sp_count_error("pattern surface lPitch");
		out("  ERROR: pattern surface lPitch %ld < %d\n",
		    (long)desc.lPitch, w * d->bytes);
		IDirectDrawSurface_Unlock(s, NULL);
		return 0;
	}
	for (y = 0; y < h; y++)
		for (x = 0; x < w; x++)
			sp_put_packed((BYTE *)desc.lpSurface + y * desc.lPitch + x * d->bytes,
				      d->bytes, sp_pattern_pixel(d, x, y, seed));
	return sp_hr(IDirectDrawSurface_Unlock(s, NULL), "Unlock pattern surface");
}

static int sp_dd_flip_compare(SPDD *d, const char *name, int exact)
{
	HRESULT hr = IDirectDrawSurface_Flip(d->prim, NULL, DDFLIP_WAIT);
	if (!sp_hr(hr, "Flip"))
		return 0;
	/* The lock is both the DirectDraw timing sync and the readback. */
	return sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
				     d->rowbytes, name, exact);
}

/* Stop a timed DirectDraw operation after the required Lock, then unlock.
 * The caller performs its pixel comparison afterwards, outside the timing. */
static int sp_dd_timed_lock(LPDIRECTDRAWSURFACE s, double started, double *elapsed,
			    const char *name)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	*elapsed = now_ms() - started; /* comparison and Unlock are not timed */
	if (!sp_hr(hr, name))
		return 0;
	return sp_hr(IDirectDrawSurface_Unlock(s, NULL), "Unlock timed sync");
}

static int sp_dd_flip_sync(SPDD *d, double started, double *elapsed)
{
	HRESULT hr = IDirectDrawSurface_Flip(d->prim, NULL, DDFLIP_WAIT);
	if (!sp_hr(hr, "Flip timed workload"))
		return 0;
	return sp_dd_timed_lock(d->prim, started, elapsed, "Lock timed Flip sync");
}

static void sp_dd_palette(SPDD *d)
{
	PALETTEENTRY pe[256], got[256];
	int i;
	HRESULT hr;
	if (d->mode.bpp != 8) {
		sp_skip("DirectDraw palette", "not an 8-bit mode");
		return;
	}
	for (i = 0; i < 256; i++) {
		pe[i].peRed = (BYTE)i;
		pe[i].peGreen = (BYTE)(255 - i);
		pe[i].peBlue = (BYTE)(i * 7);
		pe[i].peFlags = PC_NOCOLLAPSE;
	}
	hr = IDirectDraw_CreatePalette(d->dd, DDPCAPS_8BIT | DDPCAPS_ALLOW256,
				       pe, &d->pal, NULL);
	if (!sp_hr(hr, "CreatePalette"))
		return;
	sp_hr(IDirectDrawSurface_SetPalette(d->prim, d->pal), "SetPalette primary");
	memset(got, 0, sizeof got);
	if (sp_hr(IDirectDrawPalette_GetEntries(d->pal, 0, 0, 256, got), "GetEntries")) {
		/* peFlags is a caller hint and may be returned differently. */
		for (i = 0; i < 256; i++)
			if (pe[i].peRed != got[i].peRed || pe[i].peGreen != got[i].peGreen ||
			    pe[i].peBlue != got[i].peBlue)
				break;
		if (i < 256) {
			g_errors++;
			out("  ERROR: palette GetEntries differs at index %d from SetEntries data\n", i);
		} else {
			out("  PIXELS: palette SetEntries/GetEntries exact RGB match\n");
		}
	}
	pe[0].peRed ^= 1;
	sp_hr(IDirectDrawPalette_SetEntries(d->pal, 0, 0, 256, pe), "SetEntries");
}

/* Median of the selected number of vertical-blank intervals, strict 1 Hz
 * rule. The budget estimate scales from the default three-pass sample. */
static int sp_dd_refresh_memory(SPDD *d)
{
	DWORD reported = 0, total = 0, freem = 0, scan = 0;
	HRESULT hr;
	double measured = 0;
	DDSCAPS caps;
	BOOL in_blank = FALSE;
	if (!sp_budget("DD refresh and memory",
		       2500.0 * g_sp_passes / SP_DEFAULT_PASSES))
		return 0;
	hr = IDirectDraw_GetMonitorFrequency(d->dd, &reported);
	if (hr == DD_OK)
		out("  REFRESH: driver reports %lu Hz\n", (unsigned long)reported);
	else
		out("  REFRESH: driver frequency unavailable (0x%08lx)\n", (unsigned long)hr);
	log_display_mode(d->dd);
	hr = IDirectDraw_WaitForVerticalBlank(d->dd, DDWAITVB_BLOCKBEGIN, NULL);
	if (sp_hr(hr, "WaitForVerticalBlank initial")) {
		/* Median of g_sp_passes vertical-blank intervals (owner decision):
		 * the median rejects single-interval jitter, so the issue's strict
		 * rule applies - more than 1 Hz off the driver-reported rate counts
		 * in ERRORS. A failed wait counts once per mode, not once per
		 * interval. */
		double good[SP_MAX_PASSES];
		int i, n = 0, wait_err = 0;
		for (i = 0; i < g_sp_passes; i++) {
			double t1 = now_ms(), dt;
			hr = IDirectDraw_WaitForVerticalBlank(d->dd, DDWAITVB_BLOCKBEGIN, NULL);
			dt = now_ms() - t1;
			if (hr == DD_OK && dt > 0) {
				good[n++] = dt;
			} else if (!wait_err) {
				wait_err = 1;
				sp_hr(hr, "WaitForVerticalBlank measured");
			}
		}
		if (n > 0) {
			double med = sp_median(good, n);
			measured = 1000.0 / med;
			out("  REFRESH: %d interval(s), median %.3f ms, %.2f Hz\n", n, med, measured);
			if (d->mode.hz > 1) {
				out("  REPORT: GDI refresh variant %d Hz is not selectable through IDirectDraw SetDisplayMode; equality check skipped\n",
					    d->mode.hz);
			} else if (reported > 1) {
				double difference = fabs(measured - (double)reported);
				if (difference > 1.0) {
					g_errors++;
					out("  ERROR: refresh %.2f Hz differs from driver %lu Hz by %.2f Hz, beyond 1 Hz\n",
						    measured, (unsigned long)reported, difference);
				} else {
					out("  REFRESH: within 1 Hz of the driver-reported %lu Hz\n",
						    (unsigned long)reported);
				}
			}
		}
	}
	hr = IDirectDraw_GetScanLine(d->dd, &scan);
	if (hr == DD_OK)
		out("  SCANLINE: %lu (one sample)\n", (unsigned long)scan);
	else if (hr == DDERR_UNSUPPORTED || hr == DDERR_VERTICALBLANKINPROGRESS)
		out("  SCANLINE: not available in this sample (0x%08lx)\n", (unsigned long)hr);
	else
		err("GetScanLine", (long)hr);
	hr = IDirectDraw_GetVerticalBlankStatus(d->dd, &in_blank);
	if (hr == DD_OK)
		out("  VBLANK: GetVerticalBlankStatus reports %s (one sample)\n",
		    in_blank ? "in vertical blank" : "in active display");
	else if (hr == DDERR_UNSUPPORTED)
		sp_skip("GetVerticalBlankStatus", "not offered by this driver");
	else
		err("GetVerticalBlankStatus", (long)hr);
	if (d->dd2) {
		memset(&caps, 0, sizeof caps);
		caps.dwCaps = DDSCAPS_VIDEOMEMORY;
		hr = IDirectDraw2_GetAvailableVidMem(d->dd2, &caps, &total, &freem);
		if (sp_hr(hr, "GetAvailableVidMem")) {
			out("  MEMORY: total %lu KB, free %lu KB\n",
			    (unsigned long)(total / 1024), (unsigned long)(freem / 1024));
			if (g_sp_card_vidmem && total != g_sp_card_vidmem && !g_sp_vidmem_warned) {
				g_sp_vidmem_warned = 1;
				out("  REPORT: GetAvailableVidMem total %lu differs from GetCaps total %lu; memory pools can differ (the ground-truth comparison runs on the GetCaps total at DirectDraw init)\n",
				    (unsigned long)total, (unsigned long)g_sp_card_vidmem);
			}
		}
	}
	return 1;
}

static int sp_dd_fill_back(SPDD *d, DWORD pixel, const char *name)
{
	DDBLTFX fx;
	memset(&fx, 0, sizeof fx);
	fx.dwSize = sizeof fx;
	fx.dwFillColor = pixel;
	return sp_hr(IDirectDrawSurface_Blt(d->back, NULL, NULL, NULL,
					    DDBLT_COLORFILL | DDBLT_WAIT, &fx), name);
}

static void sp_dd_basic(SPDD *d)
{
	DDCOLORKEY key;
	RECT src = {0, 0, 256, 256}, dst = {17, 19, 17 + 256, 19 + 256};
	HDC dc = NULL;
	HRESULT hr;
#define SP_DD_BASIC_STEP(name, ms) do { if (!sp_budget(name, ms)) return; } while (0)
	SP_DD_BASIC_STEP("DD basic Lock/CPU", 1200);
	progress("DD basic Lock/CPU readback...");
	sp_expected_pattern(d, 5);
	if (sp_dd_write_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				d->rowbytes, "Lock/Unlock CPU frame write"))
		sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				      d->rowbytes, "Lock/Unlock CPU frame readback", 1);

	SP_DD_BASIC_STEP("DD basic COLORFILL", 1000);
	progress("DD basic COLORFILL...");
	sp_expected_solid(d, sp_pack(d, 12, 34, 56, 42));
	if (sp_dd_fill_back(d, sp_pack(d, 12, 34, 56, 42), "Blt COLORFILL"))
		sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				      d->rowbytes, "COLORFILL pixels", 1);

	if (!d->video) {
		sp_skip("DD video Blt/BltFast", "no video-memory offscreen surface");
	} else if (d->mode.w < 273 || d->mode.h < 275) {
		sp_skip("DD video Blt/BltFast at 17,19", "mode is smaller than 273x275");
	} else {
		sp_dd_write_pattern_surface(d->video, d, 256, 256, 0x105);
		SP_DD_BASIC_STEP("DD basic BltFast video", 1000);
		progress("DD basic BltFast video...");
		sp_expected_solid(d, sp_pack(d, 0, 0, 0, 9));
		if (sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 9), "BltFast background fill")) {
			sp_expected_sprite(d, 17, 19, 256, 0x105, 0);
			if (sp_hr(IDirectDrawSurface_BltFast(d->back, 17, 19, d->video, &src,
							    DDBLTFAST_NOCOLORKEY | DDBLTFAST_WAIT),
				  "BltFast video to video"))
				sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
						      d->rowbytes, "BltFast video pixels", 1);
		}
		key.dwColorSpaceLowValue = key.dwColorSpaceHighValue = sp_pack(d, 0, 0, 0, 0);
		SP_DD_BASIC_STEP("DD basic BltFast keyed", 1000);
		if (sp_hr(IDirectDrawSurface_SetColorKey(d->video, DDCKEY_SRCBLT, &key),
			  "SetColorKey source")) {
			sp_expected_solid(d, sp_pack(d, 0, 0, 0, 9));
			if (sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 9), "keyed background fill")) {
				sp_expected_sprite(d, 17, 19, 256, 0x105, 1);
				if (sp_hr(IDirectDrawSurface_BltFast(d->back, 17, 19, d->video, &src,
								    DDBLTFAST_SRCCOLORKEY | DDBLTFAST_WAIT),
					  "BltFast source colour key"))
					if (!sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
							      d->rowbytes, "BltFast colour-key pixels", 1))
						sp_probe_keyed(d, 17, 19, 0x105);
			}
		}
		SP_DD_BASIC_STEP("DD basic Blt copy", 1000);
		sp_expected_solid(d, sp_pack(d, 0, 0, 0, 3));
		if (sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 3), "Blt copy background fill")) {
			sp_expected_sprite(d, 17, 19, 256, 0x105, 0);
			if (sp_hr(IDirectDrawSurface_Blt(d->back, &dst, d->video, &src,
							 DDBLT_WAIT, NULL), "Blt copy"))
				sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
						      d->rowbytes, "Blt copy pixels", 1);
		}
		SP_DD_BASIC_STEP("DD basic Blt stretch", 1000);
		if (d->mode.w >= 401 && d->mode.h >= 403) {
			RECT stretch_src = {0, 0, 192, 192};
			int x, y;
			dst.right = 17 + 384; dst.bottom = 19 + 384;
			sp_expected_solid(d, sp_pack(d, 0, 0, 0, 3));
			if (sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 3), "Blt stretch background fill")) {
				/* Exact 2x in both axes: no implementation-defined filtering. */
				for (y = 0; y < 384; y++)
					for (x = 0; x < 384; x++)
						sp_put_packed(d->expected + (19 + y) * d->rowbytes +
							      (17 + x) * d->bytes, d->bytes,
							      sp_pattern_pixel(d, x / 2, y / 2, 0x105));
				if (sp_hr(IDirectDrawSurface_Blt(d->back, &dst, d->video, &stretch_src,
								 DDBLT_WAIT, NULL), "Blt stretch 2x"))
					sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
							      d->rowbytes, "Blt stretch 2x pixels", 1);
			}
		} else {
			sp_skip("Blt stretch 2x 384x384", "mode is smaller than the destination rectangle");
		}
	}
	if (d->system && !(g_sp_card_caps & DDCAPS_CANBLTSYSMEM)) {
		sp_skip("BltFast system to video", "driver caps lack DDCAPS_CANBLTSYSMEM");
	} else if (d->system) {
		BYTE *source;
		SP_DD_BASIC_STEP("DD basic system BltFast", 1200);
		source = (BYTE *)malloc((size_t)d->rowbytes * d->mode.h);
		if (source) {
			sp_expected_pattern(d, 0x77);
			memcpy(source, d->expected, (size_t)d->rowbytes * d->mode.h);
			sp_dd_write_surface(d->system, d, source, d->mode.w, d->mode.h,
					    d->rowbytes, "Lock system frame source");
			if (sp_hr(IDirectDrawSurface_BltFast(d->back, 0, 0, d->system, NULL,
							    DDBLTFAST_NOCOLORKEY | DDBLTFAST_WAIT),
				  "BltFast system to video"))
				sp_dd_compare_surface(d->back, d, source, d->mode.w, d->mode.h,
						      d->rowbytes, "BltFast system pixels", 1);
			free(source);
		} else {
			err("allocate system-frame reference", 0);
		}
	}

	SP_DD_BASIC_STEP("DD basic GetDC/TextOut", 800);
	progress("DD basic GetDC/TextOut...");
	hr = IDirectDrawSurface_GetDC(d->back, &dc);
	if (sp_hr(hr, "Surface GetDC")) {
		SetBkMode(dc, TRANSPARENT);
		SetTextColor(dc, RGB(255, 255, 255));
		sp_bool(TextOutA(dc, 8, 8, "DirectDraw GetDC",
				 (int)strlen("DirectDraw GetDC")), "TextOut on surface DC");
		sp_hr(IDirectDrawSurface_ReleaseDC(d->back, dc), "Surface ReleaseDC");
		out("  REPORT: surface text pixels are report-only (font rounding)\n");
	}
	SP_DD_BASIC_STEP("DD basic IsLost/Clipper", 800);
	hr = IDirectDrawSurface_IsLost(d->back);
	if (hr == DDERR_SURFACELOST) {
		out("  SURFACE: back buffer lost; Restore called once\n");
		sp_hr(IDirectDrawSurface_Restore(d->back), "Restore lost back buffer");
	} else if (hr != DD_OK) {
		err("IsLost", (long)hr);
	} else {
		out("  SURFACE: IsLost reports not lost\n");
	}
	hr = IDirectDraw_CreateClipper(d->dd, 0, &d->clipper, NULL);
	if (hr == DD_OK) {
		sp_hr(IDirectDrawClipper_SetHWnd(d->clipper, 0, g_wnd), "Clipper SetHWnd");
		hr = IDirectDrawSurface_SetClipper(d->prim, d->clipper);
		if (hr == DDERR_UNSUPPORTED)
			sp_skip("primary clipper", "driver does not support it");
		else
			sp_hr(hr, "SetClipper primary");
	} else if (hr == DDERR_UNSUPPORTED) {
		sp_skip("IDirectDrawClipper", "not offered by this driver");
	} else {
		err("CreateClipper", (long)hr);
	}
	SP_DD_BASIC_STEP("DD basic palette", 800);
	sp_dd_palette(d);
	SP_DD_BASIC_STEP("DD basic Flip", 1200);
	progress("DD basic Flip...");
	sp_expected_pattern(d, 0x31);
	sp_dd_write_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
			    d->rowbytes, "Lock before Flip");
	sp_dd_flip_compare(d, "Flip frame pixels", 1);
#undef SP_DD_BASIC_STEP
}

/* --------------------------------------------------------- game workloads */

static void sp_dg1(SPDD *d, int mode_index, int scored)
{
	double t0, ms = 0;
	int ok = 0;
	if (!sp_budget("DG1", 1200)) return;
	progress("DG1 software frame + Flip...");
	sp_expected_pattern(d, 0x11);
	t0 = now_ms();
	if (sp_dd_write_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				d->rowbytes, "DG1 Lock write") &&
	    sp_dd_flip_sync(d, t0, &ms))
		ok = sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
					   d->rowbytes, "DG1 last frame", 1);
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", &d->mode, mode_index, "DG1", ms, 1, "frames/s", scored, ok);
}

static void sp_dg2(SPDD *d, int mode_index, int scored)
{
	double t0, ms = 0;
	int ok = 0;
	if (!d->system) { sp_skip("DG2", "no system-memory frame surface"); return; }
	if (!(g_sp_card_caps & DDCAPS_CANBLTSYSMEM)) {
		sp_skip("DG2", "driver caps lack DDCAPS_CANBLTSYSMEM");
		return;
	}
	if (!sp_budget("DG2", 1200)) return;
	progress("DG2 system frame + BltFast + Flip...");
	sp_expected_pattern(d, 0x22);
	t0 = now_ms();
	if (sp_dd_write_surface(d->system, d, d->expected, d->mode.w, d->mode.h,
				d->rowbytes, "DG2 system frame write") &&
	    sp_hr(IDirectDrawSurface_BltFast(d->back, 0, 0, d->system, NULL,
					     DDBLTFAST_NOCOLORKEY | DDBLTFAST_WAIT),
		  "DG2 BltFast") && sp_dd_flip_sync(d, t0, &ms))
		ok = sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
					   d->rowbytes, "DG2 last frame", 1);
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", &d->mode, mode_index, "DG2", ms, 1, "frames/s", scored, ok);
}

static void sp_dg3(SPDD *d, int mode_index, int scored)
{
	DDBLTFX fx;
	DDCOLORKEY key;
	RECT src = {0, 0, 32, 32};
	double t0, ms = 0;
	int i, ok = 0, calls_ok = 1;
	if (!d->video) { sp_skip("DG3", "no video-memory sprite surface"); return; }
	if (!sp_budget("DG3", 1200)) return;
	progress("DG3 colour-key sprites + Flip...");
	/* Use the first 32x32 corner of the 256x256 patterned sprite. */
	sp_dd_write_pattern_surface(d->video, d, 256, 256, 0x133);
	key.dwColorSpaceLowValue = key.dwColorSpaceHighValue = sp_pack(d, 0, 0, 0, 0);
	sp_hr(IDirectDrawSurface_SetColorKey(d->video, DDCKEY_SRCBLT, &key), "DG3 SetColorKey");
	sp_expected_solid(d, sp_pack(d, 20, 30, 40, 17));
	for (i = 0; i < 12; i++)
		sp_expected_sprite(d, 13 + (i % 4) * 47, 17 + (i / 4) * 53, 32, 0x133, 1);
	memset(&fx, 0, sizeof fx); fx.dwSize = sizeof fx;
	fx.dwFillColor = sp_pack(d, 20, 30, 40, 17);
	t0 = now_ms();
	if (sp_hr(IDirectDrawSurface_Blt(d->back, NULL, NULL, NULL,
					 DDBLT_COLORFILL | DDBLT_WAIT, &fx), "DG3 COLORFILL")) {
		for (i = 0; i < 12; i++)
			if (!sp_hr(IDirectDrawSurface_BltFast(d->back, 13 + (i % 4) * 47,
							      17 + (i / 4) * 53, d->video, &src,
							      DDBLTFAST_SRCCOLORKEY | DDBLTFAST_WAIT),
				    "DG3 sprite BltFast"))
				calls_ok = 0;
		if (calls_ok && sp_dd_flip_sync(d, t0, &ms))
			ok = sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
						   d->rowbytes, "DG3 last frame", 1);
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", &d->mode, mode_index, "DG3", ms, 1, "frames/s", scored, ok);
}

static void sp_dg4(SPDD *d, int mode_index, int scored)
{
	PALETTEENTRY pe[256], got[256];
	double t0, ms = 0;
	int i, ok = 1;
	HRESULT hr;
	if (d->mode.bpp != 8) { sp_skip("DG4", "palette fade is 8-bit only"); return; }
	if (!d->pal) { sp_skip("DG4", "no DirectDraw palette"); return; }
	if (!sp_budget("DG4", 1200)) return;
	progress("DG4 palette fade...");
	for (i = 0; i < 256; i++) {
		pe[i].peRed = (BYTE)i; pe[i].peGreen = (BYTE)(i * 3);
		pe[i].peBlue = (BYTE)(255 - i); pe[i].peFlags = PC_NOCOLLAPSE;
	}
	t0 = now_ms();
	if (!sp_hr(IDirectDraw_WaitForVerticalBlank(d->dd, DDWAITVB_BLOCKBEGIN, NULL),
		   "DG4 WaitForVerticalBlank"))
		ok = 0;
	hr = IDirectDrawPalette_SetEntries(d->pal, 0, 0, 256, pe);
	if (!sp_hr(hr, "DG4 SetEntries"))
		ok = 0;
	if (ok)
		sp_dd_timed_lock(d->prim, t0, &ms, "DG4 timing Lock");
	if (ms <= 0)
		ms = now_ms() - t0; /* before GetEntries verification */
	if (hr == DD_OK) {
		hr = IDirectDrawPalette_GetEntries(d->pal, 0, 0, 256, got);
		if (!sp_hr(hr, "DG4 GetEntries")) {
			ok = 0;
		} else {
			for (i = 0; i < 256; i++)
				if (pe[i].peRed != got[i].peRed || pe[i].peGreen != got[i].peGreen ||
				    pe[i].peBlue != got[i].peBlue)
					break;
			if (i < 256) {
				sp_count_error("DG4 palette GetEntries");
				ok = 0;
				out("  ERROR: DG4 palette GetEntries differs at index %d\n", i);
			}
		}
	}
	out("  REPORT: DG4 DAC pixels are report-only; port readback awaits leak review\n");
	sp_result_actual("DD", &d->mode, mode_index, "DG4", ms, 1, "frames/s", scored, ok);
}

static void sp_dg6(SPDD *d, int mode_index, int scored)
{
	LPDIRECTDRAWSURFACE small = NULL;
	BYTE *source = NULL, *scaled = NULL;
	RECT src = {0, 0, 320, 240}, dst = {0, 0, d->mode.w, d->mode.h};
	double t0, ms = 0;
	int x, y, ok = 0, exact, sw = 320, sh = 240, srow = sw * d->bytes;
	if (!(g_sp_card_caps & DDCAPS_CANBLTSYSMEM)) {
		sp_skip("DG6", "driver caps lack DDCAPS_CANBLTSYSMEM");
		return;
	}
	if (!sp_budget("DG6", 1500)) return;
	progress("DG6 stretched 320x240 frame...");
	small = sp_dd_make_surface(d, sw, sh, DDSCAPS_SYSTEMMEMORY);
	source = (BYTE *)malloc((size_t)srow * sh);
	scaled = (BYTE *)malloc((size_t)d->rowbytes * d->mode.h);
	if (!small || !source || !scaled) {
		err("DG6 allocate 320x240 frame", 0);
		goto done;
	}
	for (y = 0; y < sh; y++)
		for (x = 0; x < sw; x++)
			sp_put_packed(source + y * srow + x * d->bytes, d->bytes,
				      sp_pattern_pixel(d, x, y, 0x66));
	for (y = 0; y < d->mode.h; y++)
		for (x = 0; x < d->mode.w; x++)
			sp_put_packed(scaled + y * d->rowbytes + x * d->bytes, d->bytes,
				      sp_get_packed(source + (y * sh / d->mode.h) * srow +
						    (x * sw / d->mode.w) * d->bytes, d->bytes));
	memcpy(d->expected, scaled, (size_t)d->rowbytes * d->mode.h);
	exact = (d->mode.w >= sw ? d->mode.w % sw == 0 : sw % d->mode.w == 0) &&
		(d->mode.h >= sh ? d->mode.h % sh == 0 : sh % d->mode.h == 0);
	if (!exact)
		out("  REPORT: DG6 uses a non-integer stretch ratio; pixel differences are not counted\n");
	t0 = now_ms();
	if (sp_dd_write_surface(small, d, source, sw, sh, srow, "DG6 Lock source") &&
	    sp_hr(IDirectDrawSurface_Blt(d->back, &dst, small, &src, DDBLT_WAIT, NULL),
		  "DG6 stretch Blt") && sp_dd_flip_sync(d, t0, &ms)) {
		int matched = sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
						    d->rowbytes, "DG6 last frame", exact);
		ok = g_sp_last_compare_lock_ok && (!exact || matched);
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", &d->mode, mode_index, "DG6", ms, 1, "frames/s", scored, ok);
done:
	if (small) IDirectDrawSurface_Release(small);
	free(source); free(scaled);
}

static void sp_dg8(SPDD *d, int mode_index, int scored)
{
	HDC dc = NULL;
	double t0, ms = 0;
	int ok = 0;
	if (!sp_budget("DG8", 1200)) return;
	progress("DG8 surface GetDC text + Flip...");
	sp_expected_pattern(d, 0x88);
	sp_dd_write_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
			    d->rowbytes, "DG8 background write");
	t0 = now_ms();
	if (sp_hr(IDirectDrawSurface_GetDC(d->back, &dc), "DG8 GetDC")) {
		int calls = 1;
		SetBkMode(dc, TRANSPARENT);
		SetTextColor(dc, RGB(255, 255, 255));
		if (!sp_bool(TextOutA(dc, 12, 12, "DG8 heads-up display 0123456789",
				      (int)strlen("DG8 heads-up display 0123456789")), "DG8 TextOut"))
			calls = 0;
		if (!sp_hr(IDirectDrawSurface_ReleaseDC(d->back, dc), "DG8 ReleaseDC"))
			calls = 0;
		if (calls && sp_dd_flip_sync(d, t0, &ms)) {
			/* Text differences are report-only; a failed Lock is not. */
			sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
					      d->rowbytes, "DG8 last frame (text report-only)", 0);
			ok = g_sp_last_compare_lock_ok;
		}
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", &d->mode, mode_index, "DG8", ms, 1, "frames/s", scored, ok);
}

static void sp_dd_workloads(SPDD *d, int mode_index, int scored)
{
	/* A system-memory back buffer makes Flip a copy, not a card test.
	 * This is a logged skip, not a ROM error (dirty-side issue 455, 1 MB cards). */
	if (!d->back_video) {
		sp_skip("DG1-DG4, DG6 and DG8", "back buffer is in system memory");
		return;
	}
	SP_REPEAT(sp_dg1(d, mode_index, scored));
	SP_REPEAT(sp_dg2(d, mode_index, scored));
	SP_REPEAT(sp_dg3(d, mode_index, scored));
	SP_REPEAT(sp_dg4(d, mode_index, scored));
	SP_REPEAT(sp_dg6(d, mode_index, scored));
	SP_REPEAT(sp_dg8(d, mode_index, scored));
}

static void sp_dd_mode(SPDD *d, const SPMode *m, int mode_index,
		       int functions, int workloads, int scored)
{
	char mtext[32];
	sp_mode_text(m, mtext, sizeof mtext);
	out("\nDirectDraw mode %s\n", mtext);
	sp_dd_frames_release(d);
	if (!sp_dd_set_mode(d, m))
		goto done;
	if (!sp_dd_refresh_memory(d))
		goto done;
	if (!sp_dd_create_frames(d, 1))
		goto done;
	if (functions) {
		sp_dd_basic(d);
		sp_dd_overlay(d);
		if (g_visual)
			sp_visual_dd(d);
	}
	if (workloads)
		sp_dd_workloads(d, mode_index, scored);
done:
	sp_dd_frames_release(d);
}

/* --------------------------------------------- GDI workloads and details */

/* Timing sync on both the driver and its reference, so the known pixel does
 * not itself become a mismatch. This is one SetPixel/GetPixel pair. */
static int sp_gdi_sync_pair(SPGdi *g)
{
	COLORREF c = sp_gdi_known_color(g), got, want;
	COLORREF expected = sp_gdi_expected_rgb(g, 77, c);
	int ok = 1;
	if (expected == (COLORREF)-1) {
		err("GetSystemPaletteEntries timing sync", (long)GetLastError());
		ok = 0;
	}
	if (!sp_bool(GdiFlush(), "GdiFlush timing sync")) ok = 0;
	if (SetPixel(g->screen, 0, 0, c) == (COLORREF)-1) {
		err("SetPixel timing sync screen", (long)GetLastError()); ok = 0;
	}
	if (SetPixel(g->ref.dc, 0, 0, c) == (COLORREF)-1) {
		err("SetPixel timing sync reference", (long)GetLastError()); ok = 0;
	}
	if (!sp_bool(GdiFlush(), "GdiFlush timing readback")) ok = 0;
	got = GetPixel(g->screen, 0, 0);
	want = GetPixel(g->ref.dc, 0, 0);
	if (got == (COLORREF)-1 || want == (COLORREF)-1 ||
	    (expected != (COLORREF)-1 &&
	     ((got != c && got != expected) || (want != c && want != expected)))) {
		sp_count_error("gdi timing sync readback");
		ok = 0;
		out("  ERROR: timed readback got %06lx, reference %06lx, requested %06lx, expected RGB %06lx\n",
		    (unsigned long)got, (unsigned long)want, (unsigned long)c,
		    (unsigned long)expected);
	}
	return ok;
}

static void sp_gg1(SPGdi *g, const SPMode *m, int mode_index, int scored)
{
	double t0, ms;
	int refok, scrok, syncok, ok;
	if (!sp_budget("GG1", 800)) return;
	progress("GG1 DIB frame BitBlt...");
	sp_dib_pattern(&g->src, 0x41);
	sp_gdi_fill(g, sp_gdi_color(g, 0, 0, 0, 0));
	refok = sp_bool(BitBlt(g->ref.dc, 0, 0, m->w, m->h, g->src.dc, 0, 0, SRCCOPY),
			"GG1 reference BitBlt");
	t0 = now_ms();
	scrok = sp_bool(BitBlt(g->screen, 0, 0, m->w, m->h, g->src.dc, 0, 0, SRCCOPY),
			"GG1 BitBlt");
	syncok = sp_gdi_sync_pair(g);
	ms = now_ms() - t0;
	ok = sp_gdi_readback(g, "GG1 last frame", 1);
	sp_result_actual("GDI", m, mode_index, "GG1", ms, 1, "frames/s",
			 scored, refok && scrok && syncok && ok);
}

static void sp_gg2(SPGdi *g, const SPMode *m, int mode_index, int scored)
{
	BYTE storage[sizeof(BITMAPINFOHEADER) + 12 + 256 * sizeof(RGBQUAD)];
	BITMAPINFO *bi = (BITMAPINFO *)storage;
	BYTE *stage;
	double t0, ms;
	size_t stage_stride, rowbytes;
	int sw = m->w < 320 ? m->w : 320, sh = m->h < 240 ? m->h : 240;
	int exact = (m->w % sw == 0 && m->h % sh == 0);
	int refok, scrok, syncok, ok, y;
	if (!sp_budget("GG2", 800)) return;
	progress("GG2 stretched DIB frame...");
	sp_dib_info(storage, &g->src);
	sp_dib_pattern(&g->src, 0x42);
	/* Stage the source bottom-up and preserve the reference's logical row order. */
	stage_stride = ((size_t)sw * (g->src.bpp == 15 ? 16 : g->src.bpp) + 31) / 32 * 4;
	rowbytes = (size_t)sw * sp_dib_bytes(&g->src);
	stage = (BYTE *)calloc((size_t)sh, stage_stride);
	if (!stage) {
		err("GG2 allocate source-sized DIB", 0);
		return;
	}
	for (y = 0; y < sh; y++)
		memcpy(stage + (size_t)(sh - 1 - y) * stage_stride,
		       g->src.bits + (size_t)y * g->src.stride, rowbytes);
	bi->bmiHeader.biWidth = sw;
	bi->bmiHeader.biHeight = sh; /* positive: bottom-up staging */
	if (!exact)
		out("  REPORT: GG2 uses a non-integer stretch ratio; pixel differences are not counted\n");
	sp_gdi_fill(g, sp_gdi_color(g, 0, 0, 0, 0));
	/* The DIB-section StretchBlt is the software reference; the window
	 * uses StretchDIBits. Both entry points therefore affect the compared
	 * frame, while only the driver call is timed. */
	refok = sp_bool(StretchBlt(g->ref.dc, 0, 0, m->w, m->h, g->src.dc,
				   0, 0, sw, sh, SRCCOPY), "GG2 reference StretchBlt");
	t0 = now_ms();
	scrok = sp_bool(StretchDIBits(g->screen, 0, 0, m->w, m->h, 0, 0, sw, sh,
				      stage, bi, DIB_RGB_COLORS, SRCCOPY) != 0,
			"GG2 StretchDIBits");
	syncok = sp_gdi_sync_pair(g);
	ms = now_ms() - t0;
	ok = sp_gdi_readback(g, "GG2 last frame", exact);
	free(stage);
	sp_result_actual("GDI", m, mode_index, "GG2", ms, 1, "frames/s",
			 scored, refok && scrok && syncok && g_sp_last_gdi_readback_call_ok &&
			 (exact ? ok : 1));
}

static int sp_gg3_draw(SPGdi *g, HDC dc)
{
	int i, ok = 1;
	for (i = 0; i < 12; i++) {
		int x = 11 + (i % 4) * 47, y = 13 + (i / 4) * 53;
		if (!sp_bool(BitBlt(dc, x, y, 32, 32, g->tmp.dc, 0, 0, SRCAND),
			     "GG3 mask SRCAND"))
			ok = 0;
		if (!sp_bool(BitBlt(dc, x, y, 32, 32, g->src.dc, 0, 0, SRCPAINT),
			     "GG3 sprite SRCPAINT"))
			ok = 0;
	}
	return ok;
}

static void sp_gg3(SPGdi *g, const SPMode *m, int mode_index, int scored)
{
	double t0, ms;
	int x, y, prep = 1, refok, scrok, syncok, ok;
	HBRUSH br;
	HGDIOBJ old;
	if (!sp_budget("GG3", 800)) return;
	progress("GG3 masked sprites...");
	/* One 32x32 sprite and its mask, prepared with 8x8 blocks. */
	br = CreateSolidBrush(sp_gdi_color(g, 255, 255, 255, 255));
	if (!sp_bool(br != NULL, "GG3 mask brush")) return;
	old = SelectObject(g->tmp.dc, br);
	if (!sp_bool(PatBlt(g->tmp.dc, 0, 0, 32, 32, BLACKNESS), "GG3 mask clear")) prep = 0;
	for (y = 0; y < 4; y++)
		for (x = 0; x < 4; x++)
			if ((x + y) & 1)
				if (!sp_bool(PatBlt(g->tmp.dc, x * 8, y * 8, 8, 8, PATCOPY),
					     "GG3 mask block")) prep = 0;
	SelectObject(g->tmp.dc, old);
	DeleteObject(br);
	br = CreateSolidBrush(sp_gdi_color(g, 220, 40, 80, 91));
	if (!sp_bool(br != NULL, "GG3 sprite brush")) return;
	old = SelectObject(g->src.dc, br);
	if (!sp_bool(PatBlt(g->src.dc, 0, 0, 32, 32, PATCOPY), "GG3 sprite fill")) prep = 0;
	SelectObject(g->src.dc, old);
	DeleteObject(br);
	if (!sp_gdi_fill(g, sp_gdi_color(g, 25, 60, 90, 13))) prep = 0;
	refok = sp_gg3_draw(g, g->ref.dc);
	t0 = now_ms();
	scrok = sp_gg3_draw(g, g->screen);
	syncok = sp_gdi_sync_pair(g);
	ms = now_ms() - t0;
	ok = sp_gdi_readback(g, "GG3 last frame", 1);
	sp_result_actual("GDI", m, mode_index, "GG3", ms, 1, "frames/s",
			 scored, prep && refok && scrok && syncok && ok);
}

static void sp_gg4(SPGdi *g, const SPMode *m, int mode_index, int scored)
{
	PALETTEENTRY pe[256], got[256];
	HPALETTE anim, oldanim;
	double t0 = 0, ms = 0;
	int i, ok = 1, started = 0;
	UINT previous;
	if (m->bpp != 8) { sp_skip("GG4", "palette animation is 8-bit only"); return; }
	if (!g->pal) { sp_skip("GG4", "no logical palette"); return; }
	if (!sp_budget("GG4", 800)) return;
	progress("GG4 palette animation...");
	/* PC_RESERVED entries are for animation and are not realized like the
	 * ordinary comparison palette.  Keep the two palettes separate. */
	anim = sp_test_palette(1);
	if (!sp_bool(anim != NULL, "GG4 CreatePalette animation"))
		return;
	oldanim = SelectPalette(g->screen, anim, FALSE);
	if (!oldanim) {
		err("GG4 SelectPalette animation", (long)GetLastError());
		DeleteObject(anim);
		return;
	}
	if (!sp_bool(RealizePalette(g->screen) != GDI_ERROR, "GG4 realize animation palette"))
		ok = 0;
	if (ok && !sp_bool(GetPaletteEntries(anim, 0, 256, pe) != 0, "GG4 GetPaletteEntries"))
		ok = 0;
	if (ok) {
		for (i = 0; i < 256; i++) {
			pe[i].peRed = (BYTE)(pe[i].peRed ^ 0x55);
			pe[i].peGreen = (BYTE)(255 - pe[i].peGreen);
			pe[i].peFlags = PC_RESERVED | PC_NOCOLLAPSE;
		}
		t0 = now_ms();
		started = 1;
		if (!sp_bool(AnimatePalette(anim, 0, 256, pe), "GG4 AnimatePalette")) ok = 0;
		if (!sp_bool(RealizePalette(g->screen) != GDI_ERROR, "GG4 RealizePalette")) ok = 0;
		previous = SetSystemPaletteUse(g->screen, SYSPAL_NOSTATIC);
		if (!sp_bool(RealizePalette(g->screen) != GDI_ERROR, "GG4 realize after palette mode")) ok = 0;
		ms = now_ms() - t0;
		/* FlushFileBuffers in out() must not inflate the scored interval. */
		out("  GG4: SetSystemPaletteUse previous mode %u\n", (unsigned)previous);
		/* GetPaletteEntries verifies the logical animation entries.  DAC
		 * pixels remain report-only because port reads are deferred. */
		if (!sp_bool(GetPaletteEntries(anim, 0, 256, got) != 0, "GG4 palette readback")) {
			ok = 0;
		} else {
			for (i = 0; i < 256; i++)
				if (pe[i].peRed != got[i].peRed || pe[i].peGreen != got[i].peGreen ||
				    pe[i].peBlue != got[i].peBlue) {
					sp_count_error("GG4 palette readback");
					ok = 0;
					out("  ERROR: GG4 palette readback differs at index %d\n", i);
					break;
				}
		}
	}
	out("  REPORT: GG4 DAC pixels are report-only; no port reads in this build\n");
	/* Restore the ordinary comparison palette before any later drawing. */
	SelectPalette(g->screen, oldanim, FALSE);
	RealizePalette(g->screen);
	DeleteObject(anim);
	if (started)
		sp_result_actual("GDI", m, mode_index, "GG4", ms, 1, "frames/s", scored, ok);
	else
		out("  REPORT: GG4 was not timed because animation setup failed\n");
}

static int sp_gg5_text(SPGdi *g, HDC dc)
{
	RECT r = {20, 200, 500, 260};
	int ok = 1;
	if (!SetBkMode(dc, TRANSPARENT)) {
		err("GG5 SetBkMode", (long)GetLastError()); ok = 0;
	}
	if (SetTextColor(dc, sp_gdi_color(g, 255, 255, 255, 221)) == (COLORREF)-1) {
		err("GG5 SetTextColor", (long)GetLastError()); ok = 0;
	}
	if (!sp_bool(TextOutA(dc, 20, 180, "GG5 heads-up display: 0123456789",
			      (int)strlen("GG5 heads-up display: 0123456789")), "GG5 TextOut"))
		ok = 0;
	if (!sp_bool(DrawTextA(dc, "GG5 DrawText HUD", -1, &r,
			       DT_SINGLELINE | DT_NOPREFIX), "GG5 DrawText"))
		ok = 0;
	return ok;
}

static void sp_gg5(SPGdi *g, const SPMode *m, int mode_index, int scored)
{
	double t0, ms;
	int prep, refok, scrok, syncok;
	if (!sp_budget("GG5", 800)) return;
	progress("GG5 HUD text...");
	prep = sp_gdi_fill(g, sp_gdi_color(g, 0, 0, 0, 0));
	refok = sp_gg5_text(g, g->ref.dc);
	t0 = now_ms();
	scrok = sp_gg5_text(g, g->screen);
	syncok = sp_gdi_sync_pair(g);
	ms = now_ms() - t0;
	sp_gdi_readback(g, "GG5 last frame (text report-only)", 0);
	sp_result_actual("GDI", m, mode_index, "GG5", ms, 1, "frames/s",
			 scored, prep && refok && scrok && syncok && g_sp_last_gdi_readback_call_ok);
}

static void sp_gdi_workloads(const SPMode *m, int mode_index, int scored)
{
	SPGdi g;
	out("\nGDI game workloads %dx%dx%d (median of %d for repeatable steps)\n",
	    m->w, m->h, m->bpp, g_sp_passes);
	if (!sp_gdi_begin(&g, m)) {
		sp_gdi_end(&g);
		return;
	}
	SP_REPEAT(sp_gg1(&g, m, mode_index, scored));
	SP_REPEAT(sp_gg2(&g, m, mode_index, scored));
	SP_REPEAT(sp_gg3(&g, m, mode_index, scored));
	SP_REPEAT(sp_gg5(&g, m, mode_index, scored));
	/* Animation changes the realized system colors and the system palette
	 * mode. A repeated median is not meaningful for that behavioral switch.
	 * Run it once, last, before sp_gdi_end restores the desktop palette. */
	sp_gg4(&g, m, mode_index, scored);
	sp_gdi_end(&g);
}

static void sp_detail_result(const SPMode *m, const char *id, double ms)
{
	sp_result_actual("GDI", m, -1, id, ms, 1, "ops/s", 0, 1);
}

/* Compare with the frame after the copy, including the changed overlap.
 * Scan only visible pixels so the DIB clips the destination at the edges. */
static void sp_gdi_copy_regions(const SPGdi *g, const char *name,
				const char *stage, int w, int h, int dx, int dy)
{
	int x, y, b = sp_dib_bytes(&g->read);
	int source = 0, destination = 0, overlap = 0, outside = 0;
	for (y = 0; y < g->h; y++) {
		const BYTE *got = g->read.bits + y * g->read.stride;
		const BYTE *want = g->ref.bits + y * g->ref.stride;
		for (x = 0; x < g->w; x++) {
			int in_source = x < w && y < h;
			int in_destination = x >= dx && x < dx + w && y >= dy && y < dy + h;
			if (memcmp(got + x * b, want + x * b, b) == 0)
				continue;
			if (in_source && in_destination)
				overlap++;
			else if (in_source)
				source++;
			else if (in_destination)
				destination++;
			else
				outside++;
		}
	}
	out("  REPORT: %s %s: %s mismatches: source-only %d, destination-only %d, overlap %d, outside %d\n",
	    g_sp_mode_tag, name, stage, source, destination, overlap, outside);
}

/* Do not draw to the screen or count another error during these probes. */
static int sp_gdi_copy_readback(SPGdi *g, int w, int h)
{
	if (!GdiFlush())
		return 0;
	(void)GetPixel(g->screen, 0, 0);
	return BitBlt(g->read.dc, 0, 0, w, h, g->screen, 0, 0, SRCCOPY) &&
	       GdiFlush();
}

static void sp_gdi_copy_diagnostics(SPGdi *g, const char *name,
				    int w, int h, int dx, int dy)
{
	sp_gdi_copy_regions(g, name, "confirmed", w, h, dx, dy);
	if (sp_gdi_copy_readback(g, w, h)) {
		int n = sp_scan_pixels(g->read.bits, g->read.stride, g->ref.bits,
				       g->ref.stride, w, h, sp_dib_bytes(&g->read));
		out("  REPORT: %s %s: separate source readback (including overlap): %d mismatching pixel(s)\n",
		    g_sp_mode_tag, name, n);
	} else {
		out("  REPORT: %s %s: separate source readback failed\n", g_sp_mode_tag, name);
	}
	Sleep(50);
	if (sp_gdi_copy_readback(g, g->w, g->h))
		sp_gdi_copy_regions(g, name, "after 50 ms", w, h, dx, dy);
	else
		out("  REPORT: %s %s: readback after 50 ms failed\n", g_sp_mode_tag, name);
}

static void sp_gdi_details(const SPMode *m)
{
	SPGdi g;
	static const int widths[] = {1, 2, 4, 8, 16, 32, 64, 128, 256, 0};
	int i;
	char id[64];
	if (!sp_budget("GDI detail tests", 5000)) return;
	out("\nGDI detail tests %dx%dx%d (median of %d calls per step)\n",
	    m->w, m->h, m->bpp, g_sp_passes);
	if (!sp_gdi_begin(&g, m)) {
		sp_gdi_end(&g);
		return;
	}
	sp_dib_pattern(&g.src, 0x71);
	/* G1: blit size sweep, memory-to-screen and screen-to-screen.  The
	 * screen-to-screen blit copies what mem->screen left on the screen, so
	 * after a mem->screen mismatch the screen is restored from the
	 * reference first; one failed blit then counts once, not twice.  If
	 * the restore does not read back exactly, screen->screen is a SKIP. */
	for (i = 0; i < (int)(sizeof widths / sizeof widths[0]); i++) {
		int w = widths[i] ? widths[i] : m->w;
		int h = widths[i] ? widths[i] : m->h;
		int mem_ok, confirmed_mismatch;
		const int dx = 9, dy = 7;
		double t0, ms;
		if (w > m->w) w = m->w;
		if (h > m->h) h = m->h;
		sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
		BitBlt(g.ref.dc, 0, 0, w, h, g.src.dc, 0, 0, SRCCOPY);
		t0 = now_ms();
		sp_bool(BitBlt(g.screen, 0, 0, w, h, g.src.dc, 0, 0, SRCCOPY),
			"G1 memory-to-screen BitBlt");
		sp_gdi_sync_pair(&g);
		ms = now_ms() - t0;
		snprintf(id, sizeof id, "G1 mem->screen %dx%d", w, h);
		mem_ok = sp_gdi_readback(&g, id, 1);
		sp_detail_result(m, id, ms);
		snprintf(id, sizeof id, "G1 screen->screen %dx%d", w, h);
		if (!mem_ok) {
			if (!sp_gdi_restore_screen(&g)) {
				sp_skip(id, "screen not restored after the mem->screen mismatch");
				continue;
			}
			out("  REPORT: %s: screen restored from the reference after the mem->screen mismatch\n",
			    id);
		}
		BitBlt(g.ref.dc, dx, dy, w, h, g.ref.dc, 0, 0, SRCCOPY);
		t0 = now_ms();
		sp_bool(BitBlt(g.screen, dx, dy, w, h, g.screen, 0, 0, SRCCOPY),
			"G1 screen-to-screen BitBlt");
		sp_gdi_sync_pair(&g);
		ms = now_ms() - t0;
		sp_gdi_readback_vs(&g, id, 1, &g.ref, &confirmed_mismatch);
		sp_detail_result(m, id, ms);
		if (confirmed_mismatch)
			sp_gdi_copy_diagnostics(&g, id, w, h, dx, dy);
	}
	/* G2: fixed box sizes, one fill and one blit at each size. */
	for (i = 0; i < 3; i++) {
		int size = i == 0 ? 64 : (i == 1 ? 256 : 0);
		int w = size ? size : m->w, h = size ? size : m->h;
		double t0, ms;
		HBRUSH br = CreateSolidBrush(sp_gdi_color(&g, 30, 200, 90, 62));
		HGDIOBJ old = SelectObject(g.screen, br);
		SelectObject(g.ref.dc, br);
		sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
		PatBlt(g.ref.dc, 0, 0, w, h, PATCOPY);
		t0 = now_ms();
		sp_bool(PatBlt(g.screen, 0, 0, w, h, PATCOPY), "G2 PatBlt");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		SelectObject(g.screen, old); SelectObject(g.ref.dc, old); DeleteObject(br);
		snprintf(id, sizeof id, "G2 PatBlt %dx%d", w, h);
		sp_gdi_readback(&g, id, 1); sp_detail_result(m, id, ms);
		BitBlt(g.ref.dc, 0, 0, w, h, g.src.dc, 0, 0, SRCCOPY);
		t0 = now_ms();
		sp_bool(BitBlt(g.screen, 0, 0, w, h, g.src.dc, 0, 0, SRCCOPY), "G2 BitBlt");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		snprintf(id, sizeof id, "G2 BitBlt %dx%d", w, h);
		sp_gdi_readback(&g, id, 1); sp_detail_result(m, id, ms);
	}
	/* G3: one SetPixel with a new colour and an exact GetPixel readback. */
	{
		double t0, ms;
		COLORREF c = sp_gdi_color(&g, 12, 34, 56, 78), got;
		sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
		SetPixel(g.ref.dc, 3, 4, c);
		t0 = now_ms(); /* full-screen setup is outside the measurement */
		SetPixel(g.screen, 3, 4, c);
		got = GetPixel(g.screen, 3, 4);
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		if (got == (COLORREF)-1) err("G3 GetPixel", 0);
		sp_gdi_readback(&g, "G3 SetPixel/GetPixel", 1);
		sp_detail_result(m, "G3 SetPixel new colour", ms);
	}
	/* G4: Rectangle and FillRect, each with a newly created brush. */
	for (i = 0; i < 2; i++) {
		double t0, ms;
		HBRUSH br = CreateSolidBrush(sp_gdi_color(&g, 200 - i * 80, 20, 30, 80 + i));
		HGDIOBJ old = SelectObject(g.screen, br);
		RECT r = {30, 30, 190, 150};
		SelectObject(g.ref.dc, br);
		sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
		if (i == 0) Rectangle(g.ref.dc, 30, 30, 190, 150);
		else FillRect(g.ref.dc, &r, br);
		t0 = now_ms();
		if (i == 0) sp_bool(Rectangle(g.screen, 30, 30, 190, 150), "G4 Rectangle");
		else sp_bool(FillRect(g.screen, &r, br), "G4 FillRect");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		SelectObject(g.screen, old); SelectObject(g.ref.dc, old); DeleteObject(br);
		sp_gdi_readback(&g, i == 0 ? "G4 Rectangle new brush" : "G4 FillRect new brush", 1);
		sp_detail_result(m, i == 0 ? "G4 Rectangle new brush" : "G4 FillRect new brush", ms);
	}
	/* G5/G6 are report-only because drivers may round spans and lines. */
	{
		double t0, ms;
		HBRUSH br = CreateSolidBrush(sp_gdi_color(&g, 20, 40, 220, 101));
		HGDIOBJ old = SelectObject(g.screen, br);
		SelectObject(g.ref.dc, br);
		Ellipse(g.ref.dc, 50, 50, 250, 190);
		t0 = now_ms(); sp_bool(Ellipse(g.screen, 50, 50, 250, 190), "G5 Ellipse");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		SelectObject(g.screen, old); SelectObject(g.ref.dc, old); DeleteObject(br);
		sp_gdi_readback(&g, "G5 filled ellipse", 0); sp_detail_result(m, "G5 filled ellipse", ms);
	}
	{
		double t0, ms;
		HPEN pen = CreatePen(PS_SOLID, 1, sp_gdi_color(&g, 255, 120, 0, 102));
		HGDIOBJ old = SelectObject(g.screen, pen);
		SelectObject(g.ref.dc, pen);
		sp_gdi_pair_line(&g, 17, 19, m->w - 23, m->h - 29);
		sp_bool(LineTo(g.ref.dc, 31, m->h - 37), "G6 reference LineTo");
		t0 = now_ms(); sp_bool(LineTo(g.screen, 31, m->h - 37), "G6 random LineTo");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		SelectObject(g.screen, old); SelectObject(g.ref.dc, old); DeleteObject(pen);
		sp_gdi_readback(&g, "G6 random line new pen", 0);
		sp_detail_result(m, "G6 random line new pen", ms);
	}
	/* G7: screen -> memory -> screen round trip, exact at both ends. */
	{
		double t0, ms;
		sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
		BitBlt(g.screen, 0, 0, m->w, m->h, g.src.dc, 0, 0, SRCCOPY);
		BitBlt(g.ref.dc, 0, 0, m->w, m->h, g.src.dc, 0, 0, SRCCOPY);
		GdiFlush();
		sp_bool(BitBlt(g.tmp.dc, 0, 0, m->w, m->h, g.screen, 0, 0, SRCCOPY),
			"G7 screen to memory");
		sp_bool(BitBlt(g.read.dc, 0, 0, m->w, m->h, g.ref.dc, 0, 0, SRCCOPY),
			"G7 reference to memory");
		sp_dib_compare(&g.tmp, &g.read, "G7 screen-to-memory pixels", 1);
		BitBlt(g.ref.dc, 0, 0, m->w, m->h, g.read.dc, 0, 0, SRCCOPY);
		t0 = now_ms();
		sp_bool(BitBlt(g.screen, 0, 0, m->w, m->h, g.tmp.dc, 0, 0, SRCCOPY),
			"G7 memory to screen");
		sp_gdi_sync_pair(&g); ms = now_ms() - t0;
		sp_gdi_readback(&g, "G7 copy round trip", 1);
		sp_detail_result(m, "G7 copy round trip", ms);
	}
	/* An 8x8 pattern brush, one exact fill. */
	{
		WORD bits[8] = {0xaa00, 0x5500, 0xaa00, 0x5500, 0xaa00, 0x5500, 0xaa00, 0x5500};
		HBITMAP bmp = CreateBitmap(8, 8, 1, 1, bits);
		HBRUSH br = bmp ? CreatePatternBrush(bmp) : NULL;
		HGDIOBJ old;
		double t0, ms;
		if (sp_bool(br != NULL, "GDI 8x8 CreatePatternBrush")) {
			old = SelectObject(g.screen, br); SelectObject(g.ref.dc, br);
			sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
			PatBlt(g.ref.dc, 0, 0, m->w, m->h, PATCOPY);
			t0 = now_ms(); sp_bool(PatBlt(g.screen, 0, 0, m->w, m->h, PATCOPY),
					       "8x8 pattern PatBlt");
			sp_gdi_sync_pair(&g); ms = now_ms() - t0;
			SelectObject(g.screen, old); SelectObject(g.ref.dc, old);
			sp_gdi_readback(&g, "8x8 pattern brush", 1);
			sp_detail_result(m, "8x8 pattern brush", ms);
		}
		if (br) DeleteObject(br);
		if (bmp) DeleteObject(bmp);
	}
	sp_gdi_end(&g);
}

/* ------------------------------------- remaining DD workloads and details */

static int sp_gdi_set_mode(const SPMode *m); /* defined by the run organizer */
static void sp_visual_dd(SPDD *d);           /* defined with visual mode */
static int g_sp_modex_offered;
static int g_sp_modex_refused;

static int sp_dd_current_mode(SPDD *d, const SPMode *m)
{
	DDSURFACEDESC desc;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	if (!sp_hr(IDirectDraw_GetDisplayMode(d->dd, &desc), "GetDisplayMode windowed"))
		return 0;
	if ((int)desc.dwWidth != m->w || (int)desc.dwHeight != m->h ||
	    (int)desc.ddpfPixelFormat.dwRGBBitCount != m->bpp) {
		g_errors++;
		out("  ERROR: windowed DirectDraw mode does not match GDI mode\n");
		return 0;
	}
	d->mode = *m;
	d->bytes = (m->bpp + 7) / 8;
	d->rowbytes = m->w * d->bytes;
	d->rmask = desc.ddpfPixelFormat.dwRBitMask;
	d->gmask = desc.ddpfPixelFormat.dwGBitMask;
	d->bmask = desc.ddpfPixelFormat.dwBBitMask;
	d->expected = (BYTE *)malloc((size_t)d->rowbytes * m->h);
	if (!d->expected) {
		err("allocate windowed CPU reference", 0);
		return 0;
	}
	return 1;
}

/* DG7 runs on a fresh DDSCL_NORMAL object: GDI selects the mode, a clipper
 * is attached to the primary, and one offscreen frame is blitted through it.
 * An exclusive DirectDraw object must never be transitioned to NORMAL. */
static void sp_dg7_windowed(SPDD *d, const SPMode *m, int mode_index, int scored)
{
	DDSURFACEDESC desc;
	RECT src = {0, 0, m->w, m->h}, dst = {0, 0, m->w, m->h};
	double t0 = 0, ms = 0;
	int ok = 0;
	HRESULT hr;
	if (!sp_budget("DG7", 1800)) return;
	progress("DG7 windowed clipper Blt...");
	if (d->exclusive) {
		sp_count_error("DG7 cooperative level");
		out("  ERROR: DG7 requires a fresh normal-mode DirectDraw object\n");
		return;
	}
	sp_dd_frames_release(d);
	if (!sp_gdi_set_mode(m) || !sp_dd_current_mode(d, m))
		goto done;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	desc.dwFlags = DDSD_CAPS;
	desc.ddsCaps.dwCaps = DDSCAPS_PRIMARYSURFACE;
	if (!sp_hr(IDirectDraw_CreateSurface(d->dd, &desc, &d->prim, NULL),
		   "DG7 CreateSurface primary"))
		goto done;
	d->back = sp_dd_make_surface(d, m->w, m->h, DDSCAPS_VIDEOMEMORY);
	if (!d->back) {
		sp_skip("DG7", "no video-memory windowed back buffer");
		goto done;
	}
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	if (!sp_hr(IDirectDrawSurface_GetSurfaceDesc(d->back, &desc),
		   "DG7 GetSurfaceDesc back buffer"))
		goto done;
	d->back_video = (desc.ddsCaps.dwCaps & DDSCAPS_VIDEOMEMORY) != 0;
	log_place("DG7 back buffer", d->back);
	if (!d->back_video) {
		sp_skip("DG7", "windowed back buffer fell back to system memory");
		goto done;
	}
	hr = IDirectDraw_CreateClipper(d->dd, 0, &d->clipper, NULL);
	if (hr == DDERR_UNSUPPORTED) {
		sp_skip("DG7", "driver has no IDirectDrawClipper");
		goto done;
	}
	if (!sp_hr(hr, "DG7 CreateClipper"))
		goto done;
	if (!sp_hr(IDirectDrawClipper_SetHWnd(d->clipper, 0, g_wnd), "DG7 SetHWnd") ||
	    !sp_hr(IDirectDrawSurface_SetClipper(d->prim, d->clipper), "DG7 SetClipper"))
		goto done;
	sp_expected_pattern(d, 0x77);
	/* The CPU frame is setup, not part of the windowed Blt measurement.
	 * The first timestamp also gives a setup failure a defined fallback. */
	t0 = now_ms();
	if (sp_dd_write_surface(d->back, d, d->expected, m->w, m->h, d->rowbytes,
				"DG7 back buffer write")) {
		t0 = now_ms();
		if (sp_hr(IDirectDrawSurface_Blt(d->prim, &dst, d->back, &src,
						 DDBLT_WAIT, NULL), "DG7 windowed Blt") &&
		    sp_dd_timed_lock(d->prim, t0, &ms, "DG7 timing Lock"))
			ok = sp_dd_compare_surface(d->prim, d, d->expected, m->w, m->h,
						   d->rowbytes, "DG7 last frame", 1);
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_result_actual("DD", m, mode_index, "DG7", ms, 1, "frames/s", scored, ok);
done:
	sp_dd_frames_release(d);
}

static int sp_dg9_loss_state(LPDIRECTDRAWSURFACE s, const char *name, int *lost)
{
	HRESULT hr;
	*lost = 0;
	if (!s)
		return 1;
	hr = IDirectDrawSurface_IsLost(s);
	if (hr == DDERR_SURFACELOST) {
		*lost = 1;
		return 1;
	}
	if (hr != DD_OK) {
		err(name, (long)hr);
		return 0;
	}
	return 1;
}

/* DG9 drives the same loss/recovery path as Alt-Tab without requiring an
 * unattended run to send a real desktop Alt-Tab key sequence. The owner can
 * perform the literal Alt-Tab picture in /V. */
static void sp_dg9(SPDD *d, int mode_index)
{
	SPMode m = d->mode;
	DDSURFACEDESC desc;
	HRESULT hr;
	double t0 = 0, ms = 0;
	int ok = 1, primary_lost = 0, back_lost = 0, attempted = 0;
	if (!sp_budget("DG9", 2500)) return;
	progress("DG9 activation loss and Restore...");
	out("  DG9: one hide/show activation cycle, then desktop/test mode switch\n");
	/* Do not use minimize here: on Win9x it can leave the popup hidden or
	 * change the desktop without giving a deterministic activation loss. */
	ShowWindow(g_wnd, SW_HIDE);
	pump();
	Sleep(50);
	ShowWindow(g_wnd, SW_SHOW);
	pump();
	if (!sp_hr(IDirectDraw_RestoreDisplayMode(d->dd), "DG9 RestoreDisplayMode"))
		ok = 0;
	if (!sp_hr(IDirectDraw_SetDisplayMode(d->dd, m.w, m.h, m.bpp),
		   "DG9 return SetDisplayMode"))
		ok = 0;
	/* SetDisplayMode returning DD_OK is not enough: verify the mode before
	 * reusing the geometry and masks captured for the old mode. */
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDraw_GetDisplayMode(d->dd, &desc);
	if (!sp_hr(hr, "DG9 GetDisplayMode after return")) {
		ok = 0;
	} else if ((int)desc.dwWidth != m.w || (int)desc.dwHeight != m.h ||
		   (int)desc.ddpfPixelFormat.dwRGBBitCount != m.bpp) {
		g_errors++;
		out("  ERROR: DG9 returned to %lux%lux%lu, want %dx%dx%d\n",
		    (unsigned long)desc.dwWidth, (unsigned long)desc.dwHeight,
		    (unsigned long)desc.ddpfPixelFormat.dwRGBBitCount, m.w, m.h, m.bpp);
		ok = 0;
	} else {
		d->rmask = desc.ddpfPixelFormat.dwRBitMask;
		d->gmask = desc.ddpfPixelFormat.dwGBitMask;
		d->bmask = desc.ddpfPixelFormat.dwBBitMask;
	}
	if (!sp_dg9_loss_state(d->prim, "DG9 IsLost primary", &primary_lost))
		ok = 0;
	if (!sp_dg9_loss_state(d->back, "DG9 IsLost back buffer", &back_lost))
		ok = 0;
	if (primary_lost || back_lost) {
		LPDIRECTDRAWSURFACE restore = d->prim ? d->prim : d->back;
		/* Restore on a chain member restores its implicit surfaces.  Do not
		 * issue a second Restore on the implicit back buffer. */
		out("  DG9: surface loss seen; one Restore on the %s\n",
		    d->prim ? "primary (including implicit back buffers)" : "back buffer");
		if (!sp_hr(IDirectDrawSurface_Restore(restore), "DG9 Restore chain"))
			ok = 0;
		primary_lost = back_lost = 0;
		if (!sp_dg9_loss_state(d->prim, "DG9 IsLost primary after Restore", &primary_lost))
			ok = 0;
		if (!sp_dg9_loss_state(d->back, "DG9 IsLost back after Restore", &back_lost))
			ok = 0;
		if (primary_lost || back_lost) {
			g_errors++;
			out("  ERROR: DG9 surface remained lost after Restore (primary %d, back %d)\n",
			    primary_lost, back_lost);
			ok = 0;
		}
	} else {
		out("  REPORT: DG9 saw no lost surface; the Restore path was not exercised\n");
	}
	if (ok) {
		/* CPU reference generation and the upload are setup.  Only the
		 * recovery Flip and its synchronization Lock are timed. */
		sp_expected_pattern(d, 0x99);
		if (!sp_dd_write_surface(d->back, d, d->expected, m.w, m.h, d->rowbytes,
					 "DG9 draw after Restore")) {
			ok = 0;
		} else {
			t0 = now_ms();
			attempted = 1;
			if (sp_dd_flip_sync(d, t0, &ms))
				ok = sp_dd_compare_surface(d->prim, d, d->expected, m.w, m.h,
							   d->rowbytes, "DG9 frame after Restore", 1);
			else
				ok = 0;
		}
	}
	if (attempted) {
		if (ms <= 0)
			ms = now_ms() - t0;
		sp_result_actual("DD", &m, mode_index, "DG9", ms, 1, "frames/s", 0, 1);
	} else {
		out("  REPORT: DG9 recovery frame was not timed because recovery did not complete\n");
	}
	if (!ok)
		out("  REPORT: DG9 recovery frame was not completed successfully\n");
}

static int sp_dd_mode_listed(int w, int h, int bpp)
{
	int i;
	/* g_sp_ndd is filled by sp_collect_dd_cb before DG5.  Do not use the
	 * logging list here: it deliberately combines Mode X and ordinary modes. */
	for (i = 0; i < g_sp_ndd; i++)
		if (g_sp_dd_modes[i].w == w && g_sp_dd_modes[i].h == h &&
		    g_sp_dd_modes[i].bpp == bpp && !(g_sp_dd_modes[i].source & 4u))
			return 1;
	return 0;
}

/* DG5: one DG1 and one DG3 frame in each low-resolution mode. Mode X needs
 * both an enumerated 320x240x8 Mode X mode and DDSCL_ALLOWMODEX acceptance. */
static void sp_dd_lowres(SPDD *d)
{
	static const SPMode modes[] = {{320, 200, 8, 0, 2}, {320, 240, 8, 0, 6}};
	int i;
	for (i = 0; i < 2; i++) {
		const SPMode *m = &modes[i];
		char name[40];
		snprintf(name, sizeof name, "DG5 %dx%dx%d%s", m->w, m->h, m->bpp,
			 i ? " Mode X" : "");
		if (!sp_budget(name, 3000))
			continue;
		if (i == 1 && g_sp_modex_refused) {
			sp_skip(name, "DDSCL_ALLOWMODEX was refused; plain exclusive mode is active");
			continue;
		}
		if (i == 1 && !g_sp_modex_offered) {
			sp_skip(name, "driver did not enumerate 320x240x8 DDSCAPS_MODEX");
			continue;
		}
		if (i == 0 && !sp_dd_mode_listed(m->w, m->h, m->bpp)) {
			sp_skip(name, "mode not offered by EnumDisplayModes");
			continue;
		}
		sp_dd_frames_release(d);
		if (!sp_dd_set_mode(d, m) || !sp_dd_create_frames(d, 1)) {
			sp_dd_frames_release(d);
			continue;
		}
		if (!d->back_video) {
			sp_skip(name, "back buffer is in system memory");
		} else {
			SP_REPEAT(sp_dg1(d, -1, 0));
			SP_REPEAT(sp_dg3(d, -1, 0));
		}
		if (g_visual)
			sp_visual_dd(d);
		sp_dd_frames_release(d);
	}
}

static void sp_dd_detail_result(SPDD *d, const char *id, double ms)
{
	sp_result_actual("DD", &d->mode, -1, id, ms, 1, "ops/s", 0, 1);
}

static void sp_expected_stretch_region(SPDD *d, int dx, int dy, int dw, int dh,
				       int sw, int sh, unsigned seed)
{
	int x, y;
	for (y = 0; y < dh; y++) {
		if (dy + y < 0 || dy + y >= d->mode.h) continue;
		for (x = 0; x < dw; x++) {
			if (dx + x < 0 || dx + x >= d->mode.w) continue;
			sp_put_packed(d->expected + (dy + y) * d->rowbytes +
				      (dx + x) * d->bytes, d->bytes,
				      sp_pattern_pixel(d, x * sw / dw, y * sh / dh, seed));
		}
	}
}

static void sp_d1_tiles(SPDD *d)
{
	RECT src = {0, 0, 64, 64};
	double t0, ms = 0;
	int x, y;
	if (!d->video) { sp_skip("D1", "no video-memory tile surface"); return; }
	if (!sp_budget("D1", 1200)) return;
	progress("D1 64x64 tile fill...");
	sp_dd_write_pattern_surface(d->video, d, 256, 256, 0x151);
	sp_expected_solid(d, sp_pack(d, 0, 0, 0, 1));
	for (y = 0; y < d->mode.h; y += 64)
		for (x = 0; x < d->mode.w; x += 64)
			sp_expected_sprite(d, x, y, 64, 0x151, 0);
	if (!sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 1), "D1 background fill"))
		return;
	t0 = now_ms();
	for (y = 0; y < d->mode.h; y += 64)
		for (x = 0; x < d->mode.w; x += 64) {
			/* BltFast does not clip: the last row/column gets a smaller source. */
			src.right = (d->mode.w - x < 64) ? d->mode.w - x : 64;
			src.bottom = (d->mode.h - y < 64) ? d->mode.h - y : 64;
			sp_hr(IDirectDrawSurface_BltFast(d->back, x, y, d->video, &src,
							DDBLTFAST_NOCOLORKEY | DDBLTFAST_WAIT),
			      "D1 tile BltFast");
		}
	sp_dd_timed_lock(d->back, t0, &ms, "D1 timing Lock");
	sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
			      d->rowbytes, "D1 last frame", 1);
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_dd_detail_result(d, "D1 tile fill", ms);
}

static void sp_d2_stretch(SPDD *d)
{
	static const int sizes[][2] = {{64, 64}, {128, 128}, {256, 256}, {0, 0}};
	RECT src = {0, 0, 256, 256};
	int i;
	if (!d->video) { sp_skip("D2", "no video-memory stretch source"); return; }
	sp_dd_write_pattern_surface(d->video, d, 256, 256, 0x152);
	for (i = 0; i < 4; i++) {
		int w = sizes[i][0] ? sizes[i][0] : d->mode.w;
		int h = sizes[i][1] ? sizes[i][1] : d->mode.h;
		RECT dst = {0, 0, w, h};
		double t0, ms = 0;
		int exact;
		char id[48];
		if (w > d->mode.w) w = d->mode.w;
		if (h > d->mode.h) h = d->mode.h;
		dst.right = w; dst.bottom = h;
		exact = (w >= 256 ? w % 256 == 0 : 256 % w == 0) &&
			(h >= 256 ? h % 256 == 0 : 256 % h == 0);
		if (!exact)
			out("  REPORT: D2 %dx%d has a non-integer sampling ratio; differences are not counted\n",
			    w, h);
		if (!sp_budget("D2", 1000)) return;
		sp_expected_solid(d, sp_pack(d, 0, 0, 0, 2));
		sp_expected_stretch_region(d, 0, 0, w, h, 256, 256, 0x152);
		if (!sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 2), "D2 background fill"))
			return;
		t0 = now_ms();
		if (sp_hr(IDirectDrawSurface_Blt(d->back, &dst, d->video, &src,
						 DDBLT_WAIT, NULL), "D2 stretch Blt")) {
			sp_dd_timed_lock(d->back, t0, &ms, "D2 timing Lock");
			sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
					      d->rowbytes, "D2 stretch pixels", exact);
		}
		if (ms <= 0)
			ms = now_ms() - t0;
		snprintf(id, sizeof id, "D2 stretch %dx%d", w, h);
		sp_dd_detail_result(d, id, ms);
	}
}

static void sp_d3_vsync_fill(SPDD *d)
{
	DDBLTFX fx;
	DWORD hz = 0;
	double t0, ms = 0;
	if (!sp_budget("D3", 1500)) return;
	progress("D3 COLORFILL at vertical blank...");
	sp_expected_solid(d, sp_pack(d, 90, 80, 70, 63));
	memset(&fx, 0, sizeof fx); fx.dwSize = sizeof fx;
	fx.dwFillColor = sp_pack(d, 90, 80, 70, 63);
	t0 = now_ms();
	sp_hr(IDirectDraw_WaitForVerticalBlank(d->dd, DDWAITVB_BLOCKBEGIN, NULL),
	      "D3 WaitForVerticalBlank");
	sp_hr(IDirectDrawSurface_Blt(d->back, NULL, NULL, NULL,
				     DDBLT_COLORFILL | DDBLT_WAIT, &fx), "D3 COLORFILL");
	sp_dd_timed_lock(d->back, t0, &ms, "D3 timing Lock");
	sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
			      d->rowbytes, "D3 fill pixels", 1);
	if (ms <= 0)
		ms = now_ms() - t0;
	if (IDirectDraw_GetMonitorFrequency(d->dd, &hz) == DD_OK && hz > 1)
		out("  D3: one pass %.3f ms; refresh frame %.3f ms at %lu Hz (single sample, no frame-count average)\n",
		    ms, 1000.0 / hz, (unsigned long)hz);
	sp_dd_detail_result(d, "D3 vsync COLORFILL", ms);
}

static void sp_d4_upload(SPDD *d)
{
	BYTE *source;
	RECT src;
	double t0, ms = 0;
	int x, y, w = d->mode.w - 7, h = d->mode.h - 11, srow = d->rowbytes;
	if (!d->system) { sp_skip("D4", "no system-memory upload surface"); return; }
	if (!(g_sp_card_caps & DDCAPS_CANBLTSYSMEM)) {
		sp_skip("D4", "driver caps lack DDCAPS_CANBLTSYSMEM");
		return;
	}
	if (!sp_budget("D4", 1200)) return;
	progress("D4 unaligned scrolling upload...");
	source = (BYTE *)malloc((size_t)srow * d->mode.h);
	if (!source) { err("D4 allocate source", 0); return; }
	for (y = 0; y < d->mode.h; y++)
		for (x = 0; x < d->mode.w; x++)
			sp_put_packed(source + y * srow + x * d->bytes, d->bytes,
				      sp_pattern_pixel(d, x, y, 0x154));
	sp_dd_write_surface(d->system, d, source, d->mode.w, d->mode.h, srow,
			    "D4 system source write");
	sp_expected_solid(d, sp_pack(d, 0, 0, 0, 6));
	for (y = 0; y < h; y++)
		for (x = 0; x < w; x++)
			sp_put_packed(d->expected + (y + 11) * d->rowbytes +
				      (x + 7) * d->bytes, d->bytes,
				      sp_get_packed(source + (y + 5) * srow +
						    (x + 3) * d->bytes, d->bytes));
	src.left = 3; src.top = 5; src.right = 3 + w; src.bottom = 5 + h;
	if (!sp_dd_fill_back(d, sp_pack(d, 0, 0, 0, 6), "D4 background fill")) {
		free(source);
		return;
	}
	t0 = now_ms();
	if (sp_hr(IDirectDrawSurface_BltFast(d->back, 7, 11, d->system, &src,
						DDBLTFAST_NOCOLORKEY | DDBLTFAST_WAIT),
		  "D4 scrolling BltFast")) {
		sp_dd_timed_lock(d->back, t0, &ms, "D4 timing Lock");
		sp_dd_compare_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				      d->rowbytes, "D4 upload pixels", 1);
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	free(source);
	sp_dd_detail_result(d, "D4 scrolling upload", ms);
}

static unsigned sp_unpack_component(DWORD pixel, DWORD mask)
{
	unsigned shift, maximum, value;
	if (!mask) return 0;
	shift = sp_mask_shift(mask);
	maximum = mask >> shift;
	value = (pixel & mask) >> shift;
	/* GDI expands 5/6-bit channels by bit replication, not rounded scaling. */
	if (maximum == 31)
		return (value << 3) | (value >> 2);
	if (maximum == 63)
		return (value << 2) | (value >> 4);
	if (maximum == 255)
		return value;
	return (value * 255 + maximum / 2) / maximum;
}

static COLORREF sp_dd_marker_color(SPDD *d, DWORD pixel)
{
	if (d->mode.bpp == 8 && d->pal) {
		PALETTEENTRY pe;
		if (IDirectDrawPalette_GetEntries(d->pal, 0, pixel & 0xff, 1, &pe) == DD_OK)
			return RGB(pe.peRed, pe.peGreen, pe.peBlue);
	}
	return RGB(sp_unpack_component(pixel, d->rmask),
		   sp_unpack_component(pixel, d->gmask),
		   sp_unpack_component(pixel, d->bmask));
}

static DWORD sp_dd_marker_pixel(SPDD *d, int y)
{
	static const BYTE colors[7][3] = {
		{255, 0, 0}, {0, 255, 0}, {0, 0, 255}, {255, 255, 0},
		{0, 255, 255}, {255, 0, 255}, {255, 255, 255}
	};
	const BYTE *c;
	if (d->mode.bpp == 8)
		return (DWORD)(y & 0xff);
	/* Full-intensity channels have an unambiguous COLORREF expansion in
	 * 15/16/24/32-bit modes.  Low-bit rounding is not a pitch test. */
	c = colors[y % 7];
	return sp_pack(d, c[0], c[1], c[2], y & 0xff);
}

/* D5: markers are written at DirectDraw's pitched line addresses, then read
 * through GDI at y = 0..height-1. Any pitch disagreement moves a marker. */
static void sp_d5_pitch(SPDD *d)
{
	DDSURFACEDESC desc;
	HDC dc = NULL;
	HRESULT hr;
	int y, bad = 0;
	double t0, ms, verify;
	if (!sp_budget("D5", 1500)) return;
	progress("D5 DirectDraw/GDI pitch agreement...");
	if (d->mode.bpp == 8 && !d->pal)
		sp_dd_palette(d);
	memset(&desc, 0, sizeof desc); desc.dwSize = sizeof desc;
	t0 = now_ms();
	hr = IDirectDrawSurface_Lock(d->prim, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, "D5 Lock primary"))
		return;
	if (desc.lPitch < d->rowbytes) {
		sp_count_error("D5 primary lPitch");
		out("  ERROR: D5 primary lPitch %ld < %d\n", (long)desc.lPitch, d->rowbytes);
		IDirectDrawSurface_Unlock(d->prim, NULL);
		return;
	}
	for (y = 0; y < d->mode.h; y++) {
		DWORD pixel = sp_dd_marker_pixel(d, y);
		sp_put_packed((BYTE *)desc.lpSurface + y * desc.lPitch, d->bytes, pixel);
	}
	sp_hr(IDirectDrawSurface_Unlock(d->prim, NULL), "D5 Unlock primary");
	ms = now_ms() - t0; /* marker write ends before logging and GDI verification */
	out("  D5: primary lPitch %ld, row bytes %d, masks R %06lx G %06lx B %06lx\n",
	    (long)desc.lPitch, d->rowbytes, (unsigned long)d->rmask,
	    (unsigned long)d->gmask, (unsigned long)d->bmask);
	hr = IDirectDrawSurface_GetDC(d->prim, &dc);
	if (!sp_hr(hr, "D5 primary GetDC"))
		return;
	for (y = 0; y < d->mode.h; y++) {
		DWORD pixel = sp_dd_marker_pixel(d, y);
		COLORREF want = sp_dd_marker_color(d, pixel), got = GetPixel(dc, 0, y);
		if (got != want) {
			sp_count_error("D5 pitch marker");
			out("  ERROR: D5 pitch marker line %d: GDI got %06lx want %06lx\n",
			    y, (unsigned long)got, (unsigned long)want);
			bad = 1;
			break;
		}
	}
	sp_hr(IDirectDrawSurface_ReleaseDC(d->prim, dc), "D5 ReleaseDC");
	if (!bad)
		out("  PIXELS: D5 all %d line markers agree with GDI GetPixel\n", d->mode.h);
	verify = now_ms() - t0 - ms;
	out("  D5: GDI verification took %.3f ms (outside marker-write timing)\n", verify);
	sp_dd_detail_result(d, "D5 marker write", ms);
}

static int sp_dd_read_timed(LPDIRECTDRAWSURFACE s, const SPDD *d, BYTE *frame,
			    double started, double *elapsed, const char *name)
{
	DDSURFACEDESC desc;
	HRESULT hr;
	int y;
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	hr = IDirectDrawSurface_Lock(s, NULL, &desc, DDLOCK_WAIT, NULL);
	if (!sp_hr(hr, name))
		return 0;
	if (desc.lPitch < d->rowbytes) {
		sp_count_error(name);
		out("  ERROR: %s: lPitch %ld < %d\n", name, (long)desc.lPitch, d->rowbytes);
		IDirectDrawSurface_Unlock(s, NULL);
		return 0;
	}
	for (y = 0; y < d->mode.h; y++)
		memcpy(frame + y * d->rowbytes, (BYTE *)desc.lpSurface + y * desc.lPitch,
		       (size_t)d->rowbytes);
	*elapsed = now_ms() - started; /* Unlock and comparison are not timed */
	return sp_hr(IDirectDrawSurface_Unlock(s, NULL), "Unlock timed read");
}

static int sp_cpu_frame_compare(const SPDD *d, const BYTE *got, const BYTE *want,
				const char *name)
{
	int x, y;
	for (y = 0; y < d->mode.h; y++)
		for (x = 0; x < d->rowbytes; x++)
			if (got[y * d->rowbytes + x] != want[y * d->rowbytes + x]) {
				sp_count_error(name);
				out("  ERROR: %s: mismatch at %d,%d byte %d: got %02x want %02x\n",
				    name, x / d->bytes, y, x % d->bytes,
				    got[y * d->rowbytes + x], want[y * d->rowbytes + x]);
				return 0;
			}
	out("  PIXELS: %s: exact match\n", name);
	return 1;
}

static void sp_dd_primary_lock(SPDD *d)
{
	BYTE *read;
	double t0, write_ms = 0, read_ms = 0;
	if (!sp_budget("DD primary Lock", 1200)) return;
	progress("DD primary Lock CPU write/read...");
	read = (BYTE *)malloc((size_t)d->rowbytes * d->mode.h);
	if (!read) {
		err("allocate primary readback frame", 0);
		return;
	}
	sp_expected_pattern(d, 0x161);
	t0 = now_ms();
	if (sp_dd_write_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
				d->rowbytes, "primary Lock CPU write") &&
	    sp_dd_timed_lock(d->prim, t0, &write_ms, "primary write timing Lock"))
		sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
				      d->rowbytes, "primary Lock CPU write readback", 1);
	if (write_ms <= 0)
		write_ms = now_ms() - t0;
	t0 = now_ms();
	if (sp_dd_read_timed(d->prim, d, read, t0, &read_ms, "primary Lock CPU read"))
		sp_cpu_frame_compare(d, read, d->expected, "primary Lock CPU read pixels");
	if (read_ms <= 0)
		read_ms = now_ms() - t0;
	out("  PRIMARY LOCK: write %.1f MB/s, read %.1f MB/s (this pass; the median follows in the result lines)\n",
	    d->rowbytes * d->mode.h / (write_ms > 0 ? write_ms : 0.001) / 1000.0,
	    d->rowbytes * d->mode.h / (read_ms > 0 ? read_ms : 0.001) / 1000.0);
	sp_dd_detail_result(d, "primary Lock CPU write", write_ms);
	sp_dd_detail_result(d, "primary Lock CPU read", read_ms);
	free(read);
}

static void sp_dd_flip_two(SPDD *d)
{
	double t0, ms = 0;
	if (!sp_budget("Flip two back buffers", 1500)) return;
	progress("Flip with two back buffers...");
	sp_dd_frames_release(d);
	d->expected = (BYTE *)malloc((size_t)d->rowbytes * d->mode.h);
	if (!d->expected) { err("allocate two-back-buffer reference", 0); return; }
	if (!sp_dd_create_frames(d, 2))
		goto done;
	sp_expected_pattern(d, 0x162);
	t0 = now_ms();
	if (sp_dd_write_surface(d->back, d, d->expected, d->mode.w, d->mode.h,
				d->rowbytes, "two-back-buffer write") &&
	    sp_dd_flip_sync(d, t0, &ms))
		sp_dd_compare_surface(d->prim, d, d->expected, d->mode.w, d->mode.h,
				      d->rowbytes, "two-back-buffer Flip frame", 1);
	if (ms <= 0)
		ms = now_ms() - t0;
	sp_dd_detail_result(d, "Flip two back buffers", ms);
done:
	sp_dd_frames_release(d);
}

static void sp_dd_details(SPDD *d, const SPMode *m)
{
	out("\nDirectDraw detail tests %dx%dx%d (median of %d for repeatable steps)\n",
	    m->w, m->h, m->bpp, g_sp_passes);
	sp_dd_frames_release(d);
	if (!sp_dd_set_mode(d, m) || !sp_dd_create_frames(d, 1))
		goto done;
	/* Repeat each timed step inside one mode setup. Besides keeping the
	 * mode-set sample single-shot, this counts an identical error text once
	 * per failing step rather than once across the whole detail suite. */
	SP_REPEAT_STEP("DD primary Lock", sp_dd_primary_lock(d));
	if (!d->back_video) {
		sp_skip("D1-D4", "back buffer is in system memory");
		sp_skip("two-back-buffer Flip", "back buffer is in system memory");
	} else {
		SP_REPEAT_STEP("D1", sp_d1_tiles(d));
		SP_REPEAT_STEP("D2", sp_d2_stretch(d));
		SP_REPEAT_STEP("D3", sp_d3_vsync_fill(d));
		SP_REPEAT_STEP("D4", sp_d4_upload(d));
	}
	/* D5 needs only the primary and remains valid on a 1 MB card. Pitch
	 * verification is behavioral, not a repeatable rate measurement. */
	sp_d5_pitch(d);
	if (d->back_video)
		SP_REPEAT_STEP("two-back-buffer Flip", sp_dd_flip_two(d));
done:
	sp_dd_frames_release(d);
}

/* One generic YUY2 overlay frame. No chip-specific register or ROM knowledge. */
static void sp_visual_wait(const char *picture, const SPMode *m);
static int g_sp_overlay_done;

static void sp_dd_overlay(SPDD *d)
{
	DWORD count = 0, codes[64], i, fourcc = 0;
	DDSURFACEDESC desc;
	LPDIRECTDRAWSURFACE overlay = NULL;
	RECT src = {0, 0, 320, 240}, dst = {10, 10, 330, 250};
	BYTE *expected = NULL;
	HRESULT hr;
	double t0 = 0, ms = 0;
	int x, y, bad = 0, show_started = 0, shown = 0, hidden = 0;
	if (g_sp_overlay_done)
		return;
	g_sp_overlay_done = 1;
	if (!sp_budget("YUY2 overlay", 1500))
		return;
	if (!(g_sp_card_caps & DDCAPS_OVERLAY)) {
		sp_skip("YUY2 overlay", "GetCaps reports no DDCAPS_OVERLAY support");
		return;
	}
	if (d->mode.w < 330 || d->mode.h < 250) {
		sp_skip("YUY2 overlay", "mode is smaller than the 320x240 destination at 10,10");
		return;
	}
	hr = IDirectDraw_GetFourCCCodes(d->dd, &count, NULL);
	if (hr != DD_OK || count == 0) {
		sp_skip("YUY2 overlay", "driver offers no FourCC formats");
		return;
	}
	if (count > 64)
		count = 64;
	if (!sp_hr(IDirectDraw_GetFourCCCodes(d->dd, &count, codes), "GetFourCCCodes overlay"))
		return;
	for (i = 0; i < count; i++)
		if (codes[i] == MAKEFOURCC('Y', 'U', 'Y', '2')) {
			fourcc = codes[i];
			break;
		}
	if (!fourcc) {
		sp_skip("YUY2 overlay", "YUY2 is not in the driver's FourCC list");
		return;
	}
	/* Creation and all overlay locks are setup/verification, never part of
	 * the displayed-frame measurement. */
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	desc.dwFlags = DDSD_CAPS | DDSD_WIDTH | DDSD_HEIGHT | DDSD_PIXELFORMAT;
	desc.ddsCaps.dwCaps = DDSCAPS_OVERLAY;
	desc.dwWidth = 320; desc.dwHeight = 240;
	desc.ddpfPixelFormat.dwSize = sizeof(DDPIXELFORMAT);
	desc.ddpfPixelFormat.dwFlags = DDPF_FOURCC;
	desc.ddpfPixelFormat.dwFourCC = fourcc;
	progress("YUY2 overlay setup and readback...");
	hr = IDirectDraw_CreateSurface(d->dd, &desc, &overlay, NULL);
	/* A driver can advertise overlays and still refuse the surface.
	 * That is a capability gap, so it is a SKIP, not a test failure
	 * (dirty-side issue 470: a driver that offers overlays can still refuse the
	 * surface with DDERR_NOOVERLAYHW, 0x88760104). DDERR_UNSUPPORTED is
	 * E_NOTIMPL, not a DirectDraw-facility code, so the refusal
	 * arrives as DDERR_NOOVERLAYHW and friends. Real failures
	 * (out of memory, lost device) stay errors. */
	if (hr == DDERR_UNSUPPORTED || hr == DDERR_NOOVERLAYHW ||
	    hr == DDERR_INVALIDPIXELFORMAT || hr == DDERR_UNSUPPORTEDFORMAT ||
	    hr == DDERR_NOTAOVERLAYSURFACE || hr == DDERR_INVALIDSURFACETYPE) {
		char why[96];
		snprintf(why, sizeof why, "driver refuses the overlay surface (0x%08lx), capability gap",
			 (unsigned long)hr);
		sp_skip("YUY2 overlay", why);
		return;
	}
	if (!sp_hr(hr, "CreateSurface YUY2 overlay"))
		return;
	expected = (BYTE *)malloc(640 * 240);
	if (!expected) {
		err("allocate YUY2 reference", 0);
		goto done;
	}
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	if (!sp_hr(IDirectDrawSurface_Lock(overlay, NULL, &desc, DDLOCK_WAIT, NULL),
		   "Lock YUY2 overlay for CPU write"))
		goto done;
	if (desc.lPitch < 640 || !desc.lpSurface) {
		g_errors++;
		out("  ERROR: YUY2 overlay write lPitch %ld or surface pointer is invalid\n",
		    (long)desc.lPitch);
		IDirectDrawSurface_Unlock(overlay, NULL);
		goto done;
	}
	/* One packed YUY2 frame: Y0 U Y1 V for each horizontal pair. */
	for (y = 0; y < 240; y++) {
		BYTE *row = (BYTE *)desc.lpSurface + y * desc.lPitch;
		BYTE *want = expected + y * 640;
		for (x = 0; x < 320; x += 2) {
			BYTE y0 = (BYTE)(x + y * 3), u = (BYTE)(64 + (x / 2) * 3);
			BYTE y1 = (BYTE)(x + 1 + y * 3), v = (BYTE)(192 - (y / 2));
			row[x * 2] = want[x * 2] = y0;
			row[x * 2 + 1] = want[x * 2 + 1] = u;
			row[x * 2 + 2] = want[x * 2 + 2] = y1;
			row[x * 2 + 3] = want[x * 2 + 3] = v;
		}
	}
	if (!sp_hr(IDirectDrawSurface_Unlock(overlay, NULL), "Unlock YUY2 write"))
		goto done;

	/* Read the packed frame back while it is still hidden.  In particular,
	 * never lock an overlay surface after DDOVER_SHOW. */
	memset(&desc, 0, sizeof desc);
	desc.dwSize = sizeof desc;
	if (!sp_hr(IDirectDrawSurface_Lock(overlay, NULL, &desc, DDLOCK_WAIT, NULL),
		   "Lock YUY2 overlay for hidden readback"))
		goto done;
	if (desc.lPitch < 640 || !desc.lpSurface) {
		g_errors++;
		out("  ERROR: YUY2 overlay readback lPitch %ld or surface pointer is invalid\n",
		    (long)desc.lPitch);
		IDirectDrawSurface_Unlock(overlay, NULL);
		goto done;
	}
	for (y = 0; y < 240 && !bad; y++) {
		const BYTE *got = (BYTE *)desc.lpSurface + y * desc.lPitch;
		const BYTE *want = expected + y * 640;
		for (x = 0; x < 640; x++)
			if (got[x] != want[x]) {
				g_errors++;
				out("  ERROR: YUY2 mismatch at byte %d line %d: got %02x want %02x\n",
				    x, y, got[x], want[x]);
				bad = 1;
				break;
			}
	}
	if (!sp_hr(IDirectDrawSurface_Unlock(overlay, NULL), "Unlock YUY2 hidden readback"))
		goto done;
	if (bad)
		goto done;
	out("  PIXELS: YUY2 overlay packed frame exact match before Show\n");

	/* Only Show and the primary-surface synchronization Lock are timed.
	 * Position readback, visual owner time, Hide and Release are outside. */
	progress("YUY2 overlay Show plus primary Lock...");
	t0 = now_ms();
	show_started = 1;
	if (sp_hr(IDirectDrawSurface_UpdateOverlay(overlay, &src, d->prim, &dst,
						    DDOVER_SHOW, NULL), "UpdateOverlay show")) {
		shown = 1;
		if (!sp_dd_timed_lock(d->prim, t0, &ms, "YUY2 primary timing Lock"))
			out("  REPORT: YUY2 primary synchronization Lock failed; timing is not a completed frame\n");
	}
	if (ms <= 0)
		ms = now_ms() - t0;
	if (shown) {
		LONG ox = -1, oy = -1;
		if (sp_hr(IDirectDrawSurface_GetOverlayPosition(overlay, &ox, &oy),
			  "GetOverlayPosition") && (ox != dst.left || oy != dst.top)) {
			g_errors++;
			out("  ERROR: overlay position %ld,%ld, want %ld,%ld\n",
			    (long)ox, (long)oy, (long)dst.left, (long)dst.top);
		}
	}
	if (g_visual && shown)
		sp_visual_wait("YUY2 overlay colour and luma pattern", &d->mode);
	if (shown && !hidden) {
		if (sp_hr(IDirectDrawSurface_UpdateOverlay(overlay, &src, d->prim, &dst,
							    DDOVER_HIDE, NULL), "UpdateOverlay hide"))
			hidden = 1;
	}
	sp_result_actual("DD", &d->mode, -1, "YUY2 overlay", ms, 1, "frames/s", 0, 1);
done:
	free(expected);
	if (overlay) {
		/* Hide before Release on every path that attempted Show.  No overlay
		 * Lock occurs in this cleanup path. */
		if (show_started && !hidden)
			IDirectDrawSurface_UpdateOverlay(overlay, &src, d->prim, &dst,
							 DDOVER_HIDE, NULL);
		IDirectDrawSurface_Release(overlay);
	}
	if (!show_started)
		sp_skip("YUY2 overlay timing", "setup or hidden readback did not complete");
}

/* --------------------------------------------------------- visual mode /V */

static HWND g_sp_note_edit;
static int g_sp_note_done, g_sp_note_cancel;
static char g_sp_note[160];

static LRESULT CALLBACK sp_note_proc(HWND w, UINT msg, WPARAM wp, LPARAM lp)
{
	if (msg == WM_COMMAND && LOWORD(wp) == 1) {
		GetWindowTextA(g_sp_note_edit, g_sp_note, sizeof g_sp_note);
		g_sp_note_done = 1;
		DestroyWindow(w);
		return 0;
	}
	if ((msg == WM_COMMAND && LOWORD(wp) == 2) || msg == WM_CLOSE) {
		g_sp_note_cancel = 1;
		g_sp_note_done = 1;
		DestroyWindow(w);
		return 0;
	}
	return DefWindowProcA(w, msg, wp, lp);
}

/* A small program-created dialog avoids a resource compiler and a .rc file. */
static void sp_glitch_dialog(const char *picture, const SPMode *m)
{
	HINSTANCE inst = GetModuleHandleA(NULL);
	WNDCLASSA wc;
	HWND dlg, ok, cancel;
	char mtext[32], title[128];
	sp_mode_text(m, mtext, sizeof mtext);
	memset(&wc, 0, sizeof wc);
	if (!GetClassInfoA(inst, "W9XGLITCH", &wc)) {
		wc.lpfnWndProc = sp_note_proc;
		wc.hInstance = inst;
		wc.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
		wc.lpszClassName = "W9XGLITCH";
		RegisterClassA(&wc);
	}
	g_sp_note_done = g_sp_note_cancel = 0;
	g_sp_note[0] = 0;
	snprintf(title, sizeof title, "Glitch: %s %s", picture, mtext);
	dlg = CreateWindowExA(WS_EX_TOPMOST | WS_EX_DLGMODALFRAME, "W9XGLITCH", title,
			      WS_POPUP | WS_CAPTION | WS_VISIBLE,
			      120, 120, 430, 150, g_wnd, NULL, inst, NULL);
	if (!dlg) {
		out("  GLITCH: %s %s (note dialog could not be created)\n", picture, mtext);
		return;
	}
	CreateWindowExA(0, "STATIC", "Short note (OK or Cancel):",
			WS_CHILD | WS_VISIBLE, 12, 12, 390, 20, dlg, NULL, inst, NULL);
	g_sp_note_edit = CreateWindowExA(WS_EX_CLIENTEDGE, "EDIT", "",
					 WS_CHILD | WS_VISIBLE | ES_AUTOHSCROLL,
					 12, 38, 396, 24, dlg, NULL, inst, NULL);
	ok = CreateWindowExA(0, "BUTTON", "OK", WS_CHILD | WS_VISIBLE | BS_DEFPUSHBUTTON,
			     250, 78, 75, 28, dlg, (HMENU)(UINT_PTR)1, inst, NULL);
	cancel = CreateWindowExA(0, "BUTTON", "Cancel", WS_CHILD | WS_VISIBLE,
				 335, 78, 75, 28, dlg, (HMENU)(UINT_PTR)2, inst, NULL);
	if (!g_sp_note_edit || !ok || !cancel) {
		out("  GLITCH: note controls could not be created for %s %s\n", picture, mtext);
		DestroyWindow(dlg);
		return;
	}
	SetForegroundWindow(dlg);
	SetFocus(g_sp_note_edit);
	while (!g_sp_note_done) {
		pump();
		Sleep(10);
	}
	pump();
	out("  GLITCH: picture %s, mode %s, time %.1f s, note \"%s\"%s\n",
	    picture, mtext, sp_budget_elapsed() / 1000.0,
	    g_sp_note_cancel ? "" : g_sp_note, g_sp_note_cancel ? " (cancelled)" : "");
}

static void sp_visual_wait(const char *picture, const SPMode *m)
{
	double started = now_ms();
	int done = 0;
	char mtext[32];
	sp_mode_text(m, mtext, sizeof mtext);
	out("  VISUAL: %s [%s]\n", picture, mtext);
	out("    Space/Enter = next, G = mark glitch and note, Esc or Alt+F4 = quit WRENCH\n");
	SetForegroundWindow(g_wnd);
	SetFocus(g_wnd);
	g_sp_key = 0;
	while (!done) {
		int key;
		pump();
		key = g_sp_key;
		g_sp_key = 0;
		if (key == 'G' || key == 'g') {
			g_sp_glitches++;
			sp_glitch_dialog(picture, m);
		} else if (key == VK_SPACE || key == VK_RETURN) {
			done = 1;
		}
		if (!done)
			Sleep(10);
	}
	/* Owner thinking and dialog time is not charged to the test budget. */
	g_sp_visual_ms += now_ms() - started;
}

static void sp_visual_edge(HDC dc, int w, int h)
{
	HPEN pen = CreatePen(PS_SOLID, 1, RGB(255, 255, 255));
	HGDIOBJ old = SelectObject(dc, pen);
	MoveToEx(dc, 0, 0, NULL); LineTo(dc, w - 1, 0);
	LineTo(dc, w - 1, h - 1); LineTo(dc, 0, h - 1); LineTo(dc, 0, 0);
	MoveToEx(dc, 0, 0, NULL); LineTo(dc, 24, 0); MoveToEx(dc, 0, 0, NULL);
	LineTo(dc, 0, 24); MoveToEx(dc, w - 1, 0, NULL); LineTo(dc, w - 25, 0);
	MoveToEx(dc, w - 1, 0, NULL); LineTo(dc, w - 1, 24);
	MoveToEx(dc, 0, h - 1, NULL); LineTo(dc, 24, h - 1);
	MoveToEx(dc, 0, h - 1, NULL); LineTo(dc, 0, h - 25);
	MoveToEx(dc, w - 1, h - 1, NULL); LineTo(dc, w - 25, h - 1);
	MoveToEx(dc, w - 1, h - 1, NULL); LineTo(dc, w - 1, h - 25);
	SelectObject(dc, old); DeleteObject(pen);
}

static void sp_visual_grid(HDC dc, int w, int h)
{
	HPEN pen = CreatePen(PS_SOLID, 1, RGB(0, 255, 0));
	HGDIOBJ old = SelectObject(dc, pen);
	int x, y;
	for (x = 0; x < w; x += 16) {
		MoveToEx(dc, x, 0, NULL); LineTo(dc, x, h - 1);
	}
	for (y = 0; y < h; y += 16) {
		MoveToEx(dc, 0, y, NULL); LineTo(dc, w - 1, y);
	}
	SelectObject(dc, old); DeleteObject(pen);
}

static void sp_visual_bars(SPGdi *g)
{
	int i;
	for (i = 0; i < 16; i++) {
		HBRUSH br = CreateSolidBrush(sp_gdi_color(g, i * 17, 255 - i * 17,
							 (i * 37) & 255, i * 17));
		RECT r = {i * g->w / 16, 0, (i + 1) * g->w / 16, g->h * 3 / 4};
		FillRect(g->screen, &r, br);
		DeleteObject(br);
	}
	for (i = 0; i < 32; i++) {
		HBRUSH br = CreateSolidBrush(sp_gdi_color(g, i * 8, i * 8, i * 8, i * 8));
		RECT r = {i * g->w / 32, g->h * 3 / 4, (i + 1) * g->w / 32, g->h};
		FillRect(g->screen, &r, br);
		DeleteObject(br);
	}
}

static void sp_visual_text(HDC dc, int w, int h)
{
	static const int fonts[] = {DEFAULT_GUI_FONT, ANSI_FIXED_FONT, SYSTEM_FONT};
	int i;
	SetBkMode(dc, TRANSPARENT);
	SetTextColor(dc, RGB(255, 255, 255));
	for (i = 0; i < 3; i++) {
		HGDIOBJ font = GetStockObject(fonts[i]);
		HGDIOBJ old = SelectObject(dc, font);
		TextOutA(dc, 20, 20 + i * 40, "Visual text: sharp glyphs 0123456789 ABCDEFG",
			 (int)strlen("Visual text: sharp glyphs 0123456789 ABCDEFG"));
		SelectObject(dc, old);
	}
	(void)w; (void)h;
}

static void sp_visual_gdi(const SPMode *m)
{
	SPGdi g;
	out("\nVisual GDI pictures %dx%dx%d\n", m->w, m->h, m->bpp);
	if (!sp_gdi_begin(&g, m)) {
		sp_gdi_end(&g);
		return;
	}
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_visual_edge(g.screen, m->w, m->h);
	sp_visual_wait("1-pixel edge frame and corner markers", m);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_visual_grid(g.screen, m->w, m->h);
	sp_visual_wait("1-pixel grid every 16 pixels", m);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_visual_bars(&g);
	sp_visual_wait("colour bars and grey ramp", m);
	sp_gdi_fill(&g, sp_gdi_color(&g, 0, 0, 0, 0));
	sp_visual_text(g.screen, m->w, m->h);
	sp_visual_wait("text in three stock fonts", m);
	sp_gdi_end(&g);
}

static void sp_visual_dd_picture(SPDD *d, int kind)
{
	HDC dc = NULL;
	const char *name;
	if (!sp_hr(IDirectDrawSurface_GetDC(d->back, &dc), "visual surface GetDC"))
		return;
	PatBlt(dc, 0, 0, d->mode.w, d->mode.h, BLACKNESS);
	if (kind == 0) {
		name = "DirectDraw edge frame";
		sp_visual_edge(dc, d->mode.w, d->mode.h);
	} else if (kind == 1) {
		name = "DirectDraw 16-pixel grid";
		sp_visual_grid(dc, d->mode.w, d->mode.h);
	} else if (kind == 2) {
		int i;
		name = "DirectDraw colour bars and grey ramp";
		for (i = 0; i < 16; i++) {
			HBRUSH br = CreateSolidBrush(RGB(i * 17, 255 - i * 17, (i * 37) & 255));
			RECT r = {i * d->mode.w / 16, 0, (i + 1) * d->mode.w / 16,
				  d->mode.h * 3 / 4};
			FillRect(dc, &r, br);
			DeleteObject(br);
		}
		for (i = 0; i < 32; i++) {
			HBRUSH br = CreateSolidBrush(RGB(i * 8, i * 8, i * 8));
			RECT r = {i * d->mode.w / 32, d->mode.h * 3 / 4,
				  (i + 1) * d->mode.w / 32, d->mode.h};
			FillRect(dc, &r, br);
			DeleteObject(br);
		}
	} else {
		name = "DirectDraw surface text";
		sp_visual_text(dc, d->mode.w, d->mode.h);
	}
	sp_hr(IDirectDrawSurface_ReleaseDC(d->back, dc), "visual surface ReleaseDC");
	sp_hr(IDirectDrawSurface_Flip(d->prim, NULL, DDFLIP_WAIT), "visual Flip");
	sp_visual_wait(name, &d->mode);
}

static void sp_visual_dd(SPDD *d)
{
	int i;
	if (d->mode.bpp == 8 && !d->pal)
		sp_dd_palette(d);
	out("\nVisual DirectDraw pictures %dx%dx%d\n",
	    d->mode.w, d->mode.h, d->mode.bpp);
	for (i = 0; i < 4; i++)
		sp_visual_dd_picture(d, i);
	sp_dg3(d, -1, 0);
	sp_visual_wait("single-frame colour-key sprites on a pattern", &d->mode);
	if (d->mode.bpp == 8) {
		sp_dg4(d, -1, 0);
		sp_visual_wait("single palette-fade step (DAC port readback not included)", &d->mode);
	}
	sp_visual_wait("owner Alt-Tab: desktop must be correct after returning", &d->mode);
}

/* --------------------------------------------------------- run organizer */

static int sp_is_score_mode(const SPMode *m)
{
	int i;
	for (i = 0; i < SP_SCORE_MODES; i++)
		if (sp_same_mode(&sp_score_modes[i], m->w, m->h, m->bpp))
			return 1;
	return 0;
}

static void sp_add_mode(SPMode *list, int *count, const SPMode *m)
{
	int i;
	if (m->w <= 0 || m->h <= 0 || (m->bpp != 8 && m->bpp != 15 &&
	    m->bpp != 16 && m->bpp != 24 && m->bpp != 32))
		return;
	for (i = 0; i < *count; i++) {
		const SPMode *old = &list[i];
		int oldhz = old->hz <= 1 ? 0 : old->hz;
		int newhz = m->hz <= 1 ? 0 : m->hz;
		/* Mode X and ordinary DirectDraw modes are distinct even when
		 * their dimensions and depth agree. */
		if (old->w == m->w && old->h == m->h && old->bpp == m->bpp &&
		    oldhz == newhz && (old->source & 4u) == (m->source & 4u))
			return;
	}
	if (*count >= SP_ALL_MODES) {
		out("  SKIP: mode list full at %dx%dx%d refresh %d source %u\n",
		    m->w, m->h, m->bpp, m->hz, m->source);
		return;
	}
	list[(*count)++] = *m;
}

static HRESULT WINAPI sp_collect_dd_cb(LPDDSURFACEDESC desc, LPVOID ctx)
{
	SPMode m;
	(void)ctx;
	memset(&m, 0, sizeof m);
	m.w = desc->dwWidth; m.h = desc->dwHeight;
	m.bpp = desc->ddpfPixelFormat.dwRGBBitCount; m.hz = 0;
	m.source = (desc->ddsCaps.dwCaps & DDSCAPS_MODEX) ? 6u : 2u;
	sp_add_mode(g_sp_dd_modes, &g_sp_ndd, &m);
	if (m.w == 320 && m.h == 240 && m.bpp == 8 &&
	    (desc->ddsCaps.dwCaps & DDSCAPS_MODEX))
		g_sp_modex_offered = 1;
	return DDENUMRET_OK;
}

static void sp_collect_gdi_modes(void)
{
	DEVMODEA dm;
	DWORD i;
	for (i = 0; i < 512; i++) {
		SPMode m;
		memset(&m, 0, sizeof m);
		memset(&dm, 0, sizeof dm);
		dm.dmSize = sizeof dm;
		if (!EnumDisplaySettingsA(NULL, i, &dm))
			break;
		m.w = dm.dmPelsWidth; m.h = dm.dmPelsHeight;
		m.bpp = dm.dmBitsPerPel; m.hz = dm.dmDisplayFrequency;
		m.source = 1;
		sp_add_mode(g_sp_gdi_modes, &g_sp_ngdi, &m);
	}
}

static int sp_gdi_set_mode(const SPMode *m)
{
	DEVMODEA dm;
	LONG rc;
	double t0, ms;
	HDC dc;
	char mtext[32], name[64];
	sp_mode_text(m, mtext, sizeof mtext);
	snprintf(g_sp_mode_tag, sizeof g_sp_mode_tag, "%s", mtext);
	snprintf(name, sizeof name, "GDI ChangeDisplaySettings %s", mtext);
	if (!sp_budget(name, 1200))
		return 0;
	memset(&dm, 0, sizeof dm);
	dm.dmSize = sizeof dm;
	dm.dmPelsWidth = m->w; dm.dmPelsHeight = m->h;
	dm.dmBitsPerPel = m->bpp;
	dm.dmFields = DM_PELSWIDTH | DM_PELSHEIGHT | DM_BITSPERPEL;
	if (m->hz > 1) {
		dm.dmDisplayFrequency = m->hz;
		dm.dmFields |= DM_DISPLAYFREQUENCY;
	}
	progress(name);
	t0 = now_ms();
	rc = ChangeDisplaySettingsA(&dm, CDS_FULLSCREEN);
	ms = now_ms() - t0;
	out("  MODE SET: GDI %s refresh %d, %.3f ms, result %ld\n",
	    mtext, m->hz, ms, (long)rc);
	if (rc != DISP_CHANGE_SUCCESSFUL) {
		err("ChangeDisplaySettings", (long)rc);
		return 0;
	}
	SetWindowPos(g_wnd, HWND_TOPMOST, 0, 0, m->w, m->h, SWP_SHOWWINDOW);
	dc = GetDC(g_wnd);
	if (!dc) {
		err("GetDC after ChangeDisplaySettings", (long)GetLastError());
		return 0;
	}
	{
		int actual_bpp = GetDeviceCaps(dc, BITSPIXEL) * GetDeviceCaps(dc, PLANES);
		if (GetDeviceCaps(dc, HORZRES) != m->w || GetDeviceCaps(dc, VERTRES) != m->h ||
		    (actual_bpp != m->bpp && !(m->bpp == 15 && actual_bpp == 16))) {
			sp_count_error("GDI mode readback");
			out("  ERROR: GDI mode readback is %dx%dx%d, want %s\n",
			    GetDeviceCaps(dc, HORZRES), GetDeviceCaps(dc, VERTRES), actual_bpp, mtext);
			ReleaseDC(g_wnd, dc);
			return 0;
		}
	}
	ReleaseDC(g_wnd, dc);
	return 1;
}

static int sp_dd_exclusive(SPDD *d)
{
	HRESULT hr;
	if (d->exclusive)
		return 1;
	hr = IDirectDraw_SetCooperativeLevel(d->dd, g_wnd,
					     DDSCL_EXCLUSIVE | DDSCL_FULLSCREEN | DDSCL_ALLOWMODEX);
	if (hr != DD_OK) {
		/* A driver without Mode X can still run every other test. */
		HRESULT plain = IDirectDraw_SetCooperativeLevel(d->dd, g_wnd,
							 DDSCL_EXCLUSIVE | DDSCL_FULLSCREEN);
		if (plain == DD_OK) {
			d->exclusive = 1;
			g_sp_dd_exclusive = 1;
			g_sp_modex_refused = 1;
			out("  MODE X: DDSCL_ALLOWMODEX refused; Mode X tests will be skipped\n");
			return 1;
		}
		err("SetCooperativeLevel exclusive", (long)hr);
		return 0;
	}
	d->exclusive = 1;
	g_sp_dd_exclusive = 1;
	return 1;
}

static int sp_dd_init_normal(SPDD *d)
{
	DDCREATE create;
	HRESULT hr;
	memset(d, 0, sizeof *d);
	d->lib = LoadLibraryA("ddraw.dll");
	if (!d->lib || !(create = (DDCREATE)(void (*)(void))GetProcAddress(d->lib, "DirectDrawCreate"))) {
		out("DirectDraw not available for DG7; windowed tests skipped\n");
		return 0;
	}
	hr = create(NULL, &d->dd, NULL);
	if (!sp_hr(hr, "DirectDrawCreate for DG7"))
		return 0;
	/* This is a new object, so NORMAL is its initial cooperative level,
	 * not a transition from an exclusive object. */
	hr = IDirectDraw_SetCooperativeLevel(d->dd, g_wnd, DDSCL_NORMAL);
	if (!sp_hr(hr, "SetCooperativeLevel normal for DG7"))
		return 0;
	d->exclusive = 0;
	return 1;
}

static int sp_dd_init(SPDD *d)
{
	DDCREATE create;
	DDCAPS hal, hel;
	HRESULT hr;
	memset(d, 0, sizeof *d);
	d->lib = LoadLibraryA("ddraw.dll");
	log_version("ddraw.dll", d->lib);
	if (!d->lib || !(create = (DDCREATE)(void (*)(void))GetProcAddress(d->lib, "DirectDrawCreate"))) {
		out("DirectDraw not available, DirectDraw tests skipped\n");
		return 0;
	}
	hr = create(NULL, &d->dd, NULL);
	if (!sp_hr(hr, "DirectDrawCreate"))
		return 0;
	memset(&hal, 0, sizeof hal); memset(&hel, 0, sizeof hel);
	hal.dwSize = hel.dwSize = sizeof hal;
	if (sp_hr(IDirectDraw_GetCaps(d->dd, &hal, &hel), "GetCaps")) {
		g_sp_card_vidmem = hal.dwVidMemTotal;
		g_sp_card_caps = hal.dwCaps;
		sp_vidmem_check(hal.dwVidMemTotal);
		log_dd_caps(&hal, &hel);
		log_fourcc(d->dd);
	}
	if (IDirectDraw_QueryInterface(d->dd, &iid_dd2, (void **)&d->dd2) != DD_OK) {
		d->dd2 = NULL;
		out("IDirectDraw2 not available; GetAvailableVidMem checks skipped\n");
	}
	g_sp_modex_offered = 0;
	g_sp_modex_refused = 0;
	g_sp_ndd = 0;
	if (!sp_dd_exclusive(d))
		return 0;
	log_dd_modes(d->dd); /* diagnostic list; DG5 uses g_sp_dd_modes below */
	/* GDI modes were collected before any DirectDraw object existed.  Do
	 * not enumerate or change GDI modes again while this object is exclusive. */
	if (!sp_hr(IDirectDraw_EnumDisplayModes(d->dd, 0, NULL, NULL, sp_collect_dd_cb),
		   "EnumDisplayModes collect"))
		return 0;
	out("Mode sweep collected %d GDI and %d DirectDraw entries\n",
	    g_sp_ngdi, g_sp_ndd);
	return 1;
}

static void sp_dd_shutdown(SPDD *d)
{
	sp_dd_frames_release(d);
	/* RestoreDisplayMode is valid for the exclusive object.  Releasing a
	 * normal object needs no cooperative-level transition at all. */
	if (d->dd && d->exclusive) {
		IDirectDraw_RestoreDisplayMode(d->dd);
		g_sp_dd_exclusive = 0;
	}
	if (d->dd2) IDirectDraw2_Release(d->dd2);
	if (d->dd) IDirectDraw_Release(d->dd);
	if (d->lib) FreeLibrary(d->lib);
	d->dd2 = NULL; d->dd = NULL; d->lib = NULL; d->exclusive = 0;
}

static void sp_restore_desktop(void)
{
	LONG rc;
	if (!g_sp_have_desktop)
		return;
	rc = ChangeDisplaySettingsA(&g_sp_desktop, CDS_FULLSCREEN);
	if (rc != DISP_CHANGE_SUCCESSFUL)
		err("restore desktop ChangeDisplaySettings", (long)rc);
	SetWindowPos(g_wnd, HWND_TOPMOST, 0, 0,
		     g_sp_desktop.dmPelsWidth, g_sp_desktop.dmPelsHeight, SWP_SHOWWINDOW);
}

static int sp_dd_lowres_covered(const SPMode *m)
{
	return (m->w == 320 && m->h == 200 && m->bpp == 8 && !(m->source & 4u)) ||
	       (m->w == 320 && m->h == 240 && m->bpp == 8 && (m->source & 4u));
}

static void sp_run_all(void)
{
	SPDD d, windowed;
	int have_dd = 0, i, j;
	memset(&d, 0, sizeof d);
	memset(&windowed, 0, sizeof windowed);
	memset(&g_sp_desktop, 0, sizeof g_sp_desktop);
	g_sp_desktop.dmSize = sizeof g_sp_desktop;
	g_sp_have_desktop = EnumDisplaySettingsA(NULL, ENUM_CURRENT_SETTINGS, &g_sp_desktop);
	if (!g_sp_have_desktop)
		out("  WARNING: current desktop mode could not be saved\n");
	if (!g_sp_start)
		g_sp_start = now_ms();
	g_sp_nscores = 0;
	g_sp_stop = 0;
	g_sp_overlay_done = 0;
	g_sp_ngdi = 0;
	g_sp_ndd = 0;
	g_sp_modex_offered = 0;
	g_sp_modex_refused = 0;
	/* This is the only GDI enumeration.  It happens before any DD object. */
	sp_collect_gdi_modes();
	log_gdi_modes();

	if (!g_do_dd)
		out("  MEMORY: ground-truth video-memory check needs DirectDraw; skipped in a /G run\n");
	/* GDI score work runs before any DirectDraw object is made exclusive. */
	for (i = 0; i < SP_SCORE_MODES; i++) {
		const SPMode *m = &sp_score_modes[i];
		if (g_do_gdi && sp_gdi_set_mode(m)) {
			sp_gdi_functions(m, i);
			if (g_visual)
				sp_visual_gdi(m);
			sp_gdi_workloads(m, i, 1);
		}
	}

	/* DG7 needs GDI mode changes and a clipper, so it gets a fresh object
	 * whose cooperative level is NORMAL from creation. */
	if (g_do_dd) {
		if (sp_dd_init_normal(&windowed)) {
			for (i = 0; i < SP_SCORE_MODES; i++)
				SP_REPEAT(sp_dg7_windowed(&windowed, &sp_score_modes[i], i, 1));
		}
		sp_dd_shutdown(&windowed);
		sp_restore_desktop();
	}

	/* All remaining DirectDraw work uses one exclusive object.  No GDI
	 * ChangeDisplaySettings call is made until this object is released. */
	if (g_do_dd)
		have_dd = sp_dd_init(&d);
	if (have_dd) {
		for (i = 0; i < SP_SCORE_MODES; i++)
			sp_dd_mode(&d, &sp_score_modes[i], i, 1, 1, 1);
		sp_dd_lowres(&d);
		sp_dd_frames_release(&d);
		if (sp_dd_set_mode(&d, &sp_score_modes[0]) && sp_dd_create_frames(&d, 1))
			sp_dg9(&d, 0);
		sp_dd_frames_release(&d);
		/* DirectDraw has no refresh argument in SetDisplayMode.  Test each
		 * DD entry once; GDI refresh variants are handled after shutdown. */
		for (j = 0; j < g_sp_ndd; j++) {
			const SPMode *m = &g_sp_dd_modes[j];
			char name[64];
			if (!(m->source & 4u) && sp_is_score_mode(m))
				continue; /* already run in the scored DD phase */
			snprintf(name, sizeof name, "DirectDraw sweep %dx%dx%d%s",
				 m->w, m->h, m->bpp, (m->source & 4u) ? " Mode X" : "");
			if ((m->source & 4u) && g_sp_modex_refused) {
				sp_skip(name, "DDSCL_ALLOWMODEX was refused");
				continue;
			}
			if (sp_dd_lowres_covered(m)) {
				out("  SWEEP: %s already covered by DG5\n", name);
				continue;
			}
			out("\nDirectDraw mode sweep entry %d/%d: %dx%dx%d%s\n", j + 1,
			    g_sp_ndd, m->w, m->h, m->bpp, (m->source & 4u) ? " Mode X" : "");
			sp_dd_mode(&d, m, -1, 1, 0, 0);
		}
		for (i = 0; i < SP_SCORE_MODES; i++)
			sp_dd_details(&d, &sp_score_modes[i]);
	}
	sp_dd_shutdown(&d);

	/* GDI sweep and diagnostics run only after exclusive DirectDraw has
	 * been released, so ChangeDisplaySettings cannot invalidate its surfaces. */
	if (g_do_gdi) {
		for (j = 0; j < g_sp_ngdi; j++) {
			const SPMode *m = &g_sp_gdi_modes[j];
			if (sp_is_score_mode(m) && m->hz <= 1)
				continue; /* the unsuffixed score mode already ran */
			out("\nGDI mode sweep entry %d/%d: %dx%dx%d refresh %d\n", j + 1,
			    g_sp_ngdi, m->w, m->h, m->bpp, m->hz);
			if (sp_gdi_set_mode(m))
				sp_gdi_functions(m, -1);
		}
		for (i = 0; i < SP_SCORE_MODES; i++) {
			const SPMode *m = &sp_score_modes[i];
			if (sp_gdi_set_mode(m))
				SP_REPEAT(sp_gdi_details(m));
		}
	}
	sp_restore_desktop();
	out("\nRun time: %.1f s charged to the budget, %.1f s owner visual time excluded\n",
	    sp_budget_elapsed() / 1000.0, g_sp_visual_ms / 1000.0);
	out("Unstable readbacks (clean on re-read, not counted in ERRORS): %d\n",
		g_sp_unstable);
}

/* ----------------------------------------------------------------- main */

static LRESULT CALLBACK wndproc(HWND w, UINT m, WPARAM wp, LPARAM lp)
{
	if (m == WM_SETCURSOR) {
		SetCursor(NULL);
		return TRUE;
	}
	if (m == WM_KEYDOWN) {
		if (wp == VK_ESCAPE)
			sp_quit_request("Esc");
		else
			g_sp_key = (int)wp;
		return 0;
	}
	if (m == WM_CLOSE) {
		/* Alt+F4 arrives here when messages are pumped. */
		sp_quit_request("Alt+F4");
		return 0;
	}
	return DefWindowProcA(w, m, wp, lp);
}

/*
 * The safeguard of decision WR-3: WRENCH runs only with our own ROM, never
 * with a card's stock ROM. Before any test runs and before the log names any
 * ROM text, WinMain asks rom_is_ours(), and stops with a message and no log
 * when it says no. Our ROM is recognised by what we put into it and nothing
 * else: the option ROM header (55h AAh, the size in 512-byte blocks) and the
 * build line of its sign-on, "Build reinVGA-<version>-<sha>", anywhere in the
 * image (src/rom/vga/post/signon.inc; the DOS tools' common/romid.inc reads
 * it the same way for PROFILER's rom.ours). Nothing about any other ROM is
 * needed: whatever is not recognised as ours is refused. Issue #502.
 */
static int rom_is_ours(void)
{
	static const char tag[] = "Build reinVGA-";
	const volatile BYTE *rom = (const volatile BYTE *)(UINT_PTR)0xC0000u;
	unsigned long size, i, j, n = sizeof tag - 1;

	if (IsBadReadPtr((const void *)rom, 512) || rom[0] != 0x55 || rom[1] != 0xAA)
		return 0;
	size = rom[2] * 512ul;
	if (size < n || IsBadReadPtr((const void *)rom, size))
		return 0;
	for (i = 0; i + n <= size; i++) {
		for (j = 0; j < n && rom[i + j] == (BYTE)tag[j]; j++)
			;
		if (j == n)
			return 1;
	}
	return 0;
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE prev, LPSTR cmd, int show)
{
	char path[MAX_PATH], msg[512];
	DWORD ms, ls;
	WNDCLASSA wc = {
		.lpfnWndProc = wndproc,
		.hInstance = inst,
		.hIcon = LoadIconA(inst, MAKEINTRESOURCEA(1)), /* wrench.rc */
		.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH),
		.lpszClassName = "W9XBENCH",
	};
	OSVERSIONINFOA os = {.dwOSVersionInfoSize = sizeof os};
	char *p;
	int group_seen = 0;
	(void)prev;
	(void)show;

	/* Command-line switches: /G GDI only, /D DirectDraw only, /V visual,
	 * /B baseline, /P pass count (1..10, default 3). */
	for (p = cmd; *p; p++) {
		if ((*p == '/' || *p == '-') && p[1]) {
			switch (p[1] | 0x20) {
			case 'g':
				if (!group_seen) { g_do_gdi = g_do_dd = 0; group_seen = 1; }
				g_do_gdi = 1; p++; break;
			case 'd':
				if (!group_seen) { g_do_gdi = g_do_dd = 0; group_seen = 1; }
				g_do_dd = 1; p++; break;
			case 'v': g_visual = 1; p++; break;
			case 'b': g_baseline = 1; p++; break;
			case 'p': {
				char *arg = p + 2, *end;
				long value;
				while (*arg == ' ' || *arg == '\t')
					arg++;
				if (*arg == '=') {
					arg++;
					while (*arg == ' ' || *arg == '\t')
						arg++;
				}
				value = strtol(arg, &end, 10);
				if (end == arg || value < 1 || value > SP_MAX_PASSES ||
				    (*end && *end != ' ' && *end != '\t')) {
					MessageBoxA(NULL, "Invalid /P pass count. Use /P 1..10 (default 3).\n"
							  "Examples: /P 1, /P5, /P=10.",
						    "WRENCH", MB_OK | MB_ICONSTOP);
					return 1;
				}
				g_sp_passes = (int)value;
				p = end - 1;
				break;
			}
			}
		}
	}
	if (!g_do_gdi && !g_do_dd)
		g_do_gdi = g_do_dd = 1;

	if (!rom_is_ours()) {
		MessageBoxA(NULL, "WRENCH runs only with the reinVGA video ROM, and the ROM at C0000h\n"
				  "is not one: no test was run and no log was written (decision WR-3).",
			    "WRENCH", MB_OK | MB_ICONSTOP);
		return 1;
	}

	if (!module_version(GetModuleHandleA("msvcrt.dll"), &ms, &ls) ||
	    ms < 0x00060000u || (ms == 0x00060000u && ls < (9782u << 16))) {
		MessageBoxA(NULL, "WRENCH needs msvcrt.dll 6.00.9782.0 or newer.\n"
				  "Install the Visual C++ 6.0 SP6 vcredist.exe and reboot.",
			    "WRENCH", MB_OK | MB_ICONSTOP);
		return 1;
	}

	if (!sp_log_path(path, sizeof path)) {
		MessageBoxA(NULL, "Cannot construct the wroutput log path", "WRENCH",
			    MB_OK | MB_ICONSTOP);
		return 1;
	}
	g_log = fopen(path, "w");
	if (!g_log) {
		MessageBoxA(NULL, "Cannot create the log file in wroutput", "WRENCH",
			    MB_OK | MB_ICONSTOP);
		return 1;
	}
	if (!QueryPerformanceFrequency(&g_freq) || g_freq.QuadPart <= 0) {
		MessageBoxA(NULL, "QueryPerformanceFrequency is unavailable", "WRENCH",
			    MB_OK | MB_ICONSTOP);
		if (g_log)
			fclose(g_log);
		return 1;
	}
	g_sp_start = now_ms();
	g_sp_visual_ms = 0;

	GetVersionExA(&os);
	out("WRENCH, GDI and DirectDraw function, workload and score tests\n");
	out("Log         %s\n", path);
	log_exe_identity();
	out("Repeat rule: median of %d pass%s per repeatable timed step "
	    "(default 3, /P 1..10); spread (max-min)/median logged\n",
	    g_sp_passes, g_sp_passes == 1 ? "" : "es");
	out("Switches    GDI %s, DirectDraw %s, visual %s, baseline %s, passes %d\n",
	    g_do_gdi ? "on" : "off", g_do_dd ? "on" : "off",
	    g_visual ? "on" : "off", g_baseline ? "on" : "off", g_sp_passes);
	out("Windows     %lu.%lu.%lu %s\n", (unsigned long)os.dwMajorVersion,
	    (unsigned long)os.dwMinorVersion, (unsigned long)LOWORD(os.dwBuildNumber),
	    os.szCSDVersion);
	log_version("msvcrt.dll", GetModuleHandleA("msvcrt.dll"));
	{
		/* Whether a run is the first after a boot (dirty-side issue 487). GetTickCount
		 * wraps after 49.7 days. */
		SYSTEMTIME st;
		DWORD up = GetTickCount() / 1000u;
		GetLocalTime(&st);
		out("Started     %04u-%02u-%02u %02u:%02u:%02u local, Windows up %lu:%02lu:%02lu\n",
		    st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond,
		    (unsigned long)(up / 3600u), (unsigned long)(up / 60u % 60u),
		    (unsigned long)(up % 60u));
	}
	log_rom();
	log_driver();
	out("Timer       %lu Hz\n", (unsigned long)g_freq.LowPart);

	RegisterClassA(&wc);
	g_wnd = CreateWindowExA(WS_EX_TOPMOST, "W9XBENCH", "WRENCH", WS_POPUP | WS_VISIBLE,
				0, 0, WIN_W, WIN_H, NULL, NULL, inst, NULL);
	if (!g_wnd) {
		MessageBoxA(NULL, "CreateWindowEx failed", "WRENCH", MB_OK | MB_ICONSTOP);
		return 1;
	}
	UpdateWindow(g_wnd);
	{
		DWORD tid;
		HANDLE t = CreateThread(NULL, 0, sp_quit_watch, NULL, 0, &tid);
		if (t) {
			CloseHandle(t);
			out("Quit keys   Esc or Alt+F4 stops the run at once; the log keeps every finished test\n");
		} else {
			out("Quit keys   watcher thread failed (%lu); Esc and Alt+F4 act only between sections\n",
			    (unsigned long)GetLastError());
		}
		InterlockedExchange((LONG *)&g_sp_quit_armed, 1);
	}
	pump();
	Sleep(500);

	if (!g_baseline)
		sp_baseline_load();
	progress("Benchmark suite...");
	sp_run_all();
	/* The run is complete: the baseline, score and dialog are not cut short. */
	InterlockedExchange((LONG *)&g_sp_quit_armed, 0);
	progress(NULL);
	sp_baseline_save();
	sp_score_message(msg, sizeof msg);
	if (g_log)
		fclose(g_log);
	DestroyWindow(g_wnd);
	{
		char shown[MAX_PATH];
		size_t used;

		sp_dialog_path(path, shown, sizeof shown);
		used = strlen(msg);
		snprintf(msg + used, sizeof msg - used, "\n\nDetails are in %s", shown);
	}
	MessageBoxA(NULL, msg, "WRENCH", MB_OK | MB_ICONINFORMATION);
	return g_errors ? 1 : 0;
}
