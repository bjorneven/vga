#!/usr/bin/env python3
"""Run the clean ROM in 86Box on a scratch copy of the rein_1 VM.

    rein86.py prepare [board] [card]
                                 scratch VM in build/86box-vm/, then check; board: one of
                                 BOARDS (k6bv3p_a) instead of the VM's own (ninja); card: 765
                                 the Trio64V+ (default) or 764 the Trio64, by name too
                                 (trio64v+, trio64); every later command runs the scratch
                                 VM's card
    rein86.py check              no video ROM but the clean ROM in any path 86Box searches,
                                 nor in the VM's or the scratch VM's config
    rein86.py config [vm|scratch] the VM's (default) or scratch VM's config, summed up, checked
    rein86.py start              check, then launch 86Box held, automation on a UNIX socket
    rein86.py cmd <request...>   send one automation request, print the JSON reply
    rein86.py type <text>        type text on the US keyboard; \\n is Enter
    rein86.py verify             ROM at C0000h == first 32 KB of the clean ROM
    rein86.py int10              INT 10h information (vectors, BIOS data area video fields),
                                 only after check and verify: never with a vendor video ROM
    rein86.py disk ls [dir]      list a directory on C: of the scratch VM (a snapshot)
    rein86.py disk get <file>... copy files from C: of the scratch VM to the current dir
    rein86.py tools              build the tools (src/tools), copy them to C:\\TOOLS (86Box stopped)

Environment: BOX86 (the 86Box binary), REIN_VM (the VM to copy), REIN_CARD (prepare's card
when none is given: 764 or 765).
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, NoReturn

BIOS = Path(__file__).resolve().parents[3]
BOX86 = Path(os.environ.get("BOX86", BIOS.parent / "86Box/build/src/86Box"))  # reinvga/86Box
VM = Path(os.environ.get("REIN_VM",
                         Path.home() / ".local/share/86Box/Virtual Machines/rein_1"))
TOOLS = BIOS  # the tools are in this repository (src/tools); make tools builds them in build/
# make builds four images in build/video/rein: 86c764_m50.vbi and 86c764_m55.vbi for the Trio64,
# 86c765_m50.vbi and 86c765_m55.vbi (with VBE/DDC) for the Trio64V+, _m50 and _m55 the memory clock
# (50.11 and 54.89 MHz). REIN_SPEED picks the one 86Box gets (default m55, the images make check tests)
BUILT = BIOS / "build/video/rein"
SPEED = os.environ.get("REIN_SPEED", "m55")
ROMS = BIOS / "build/86box-roms"  # the ROM path given with -R: stage_roms copies the images into it
# the clean ROM's file name under a ROM path, by card: our fork's reinVGA Trio64 entry loads the
# first, its reinVGA Trio64V+ entry the second
CARD_ROMS = {"764": "video/rein/86c764.vbi", "765": "video/rein/86c765.vbi"}
DEFAULT_CARD = "765"  # the Trio64V+ (owner, 30 November 2026)
CARD_NAMES = {"764": "764", "trio64": "764", "765": "765", "trio64v+": "765",
              "trio64vplus": "765"}
OUT = BIOS / "build/86box-vm"  # the scratch VM, not an 86Box build
SCRATCH = OUT / "vm"
CFG = SCRATCH / "86box.cfg"
DISK = SCRATCH / "hdd.vhd"
SOCK = OUT / "automation.sock"
# The video cards allowed, with their BIOS choices: our fork's vid_s3.c entries that load the
# clean ROM; 86Box's default, Phoenix, and the others load vendor ROM files. prepare picks one, the
# Trio64V+ ("reinVGA Trio64V+") by default or the Trio64 ("reinVGA Trio64", the same clean ROM);
# the other commands take the card of the scratch VM (use_card in main).
# (86Box writes the card's section as "S3 Trio64 PCI #1", and reads it without the "#1" too)
CARDS = {
    "764": ("s3_trio64_pci", ("S3 Trio64 PCI #1", "bios", "rein_trio64_pci", "reinVGA Trio64")),
    "765": ("s3_trio64vplus_pci",
            ("S3 Trio64V+ PCI #1", "bios", "rein_trio64vplus_pci", "reinVGA Trio64V+")),
}
CARD, CARD_BIOS = CARDS[DEFAULT_CARD]
CARD_CODE = DEFAULT_CARD
CARD_ROM = CARD_ROMS[DEFAULT_CARD]
ROM = ROMS / CARD_ROM
HOSTS = {"ninja", "k6bv3p_a"}  # host boards checked to have no onboard video (86BOX-HOST, cleanroom-facts/s3/clean-room.md)
# Boards prepare can put in the scratch VM instead of the VM's own, with the [Machine] settings
# they need. k6bv3p_a, the DFI K6BV3+ (rev. A+): VIA Apollo MVP3, Award BIOS, the nearest to the
# owner's EPoX MVP3GM-2 test machine; checked 21 November 2026 in our fork's machine_table.c:
# vid_device NULL and no MACHINE_VIDEO flag. Its K6-2 needs the dynamic recompiler.
BOARDS = {"k6bv3p_a": {"cpu_family": "k6_2", "cpu_speed": "400000000", "cpu_multi": "4",
                       "cpu_use_dynarec": "1", "mem_size": "65536"}}
ROM_DIRS = ("video", "display")  # ROM set directories that may only hold the clean ROM

# Set-1 make codes on the US layout: (unshifted, shifted) characters per key.
KEYS = {0x02: "1!", 0x03: "2@", 0x04: "3#", 0x05: "4$", 0x06: "5%", 0x07: "6^", 0x08: "7&",
        0x09: "8*", 0x0A: "9(", 0x0B: "0)", 0x0C: "-_", 0x0D: "=+", 0x10: "qQ", 0x11: "wW",
        0x12: "eE", 0x13: "rR", 0x14: "tT", 0x15: "yY", 0x16: "uU", 0x17: "iI", 0x18: "oO",
        0x19: "pP", 0x1A: "[{", 0x1B: "]}", 0x1E: "aA", 0x1F: "sS", 0x20: "dD", 0x21: "fF",
        0x22: "gG", 0x23: "hH", 0x24: "jJ", 0x25: "kK", 0x26: "lL", 0x27: ";:", 0x28: "'\"",
        0x29: "`~", 0x2B: "\\|", 0x2C: "zZ", 0x2D: "xX", 0x2E: "cC", 0x2F: "vV", 0x30: "bB",
        0x31: "nN", 0x32: "mM", 0x33: ",<", 0x34: ".>", 0x35: "/?", 0x39: "  ", 0x1C: "\n\n"}
SHIFT = 0x2A
# Emulated time run after each key press and release. Without it the keys of a running machine
# arrive in real time, faster than a busy guest reads them: the BIOS keyboard buffer holds 15 keys,
# and the rest of a command line typed while the previous command still runs is lost (seen
# 24 November 2026 in FreeDOS: "edit c:\m6\t.txt" arrived as "edit c:\m6\t.tx"). 40 ms lost none; 33 ms (typing 20 % faster,
# owner, 27 November 2026) is the gap now.
TYPE_GAP_MS = 33


def die(msg: str) -> NoReturn:
    """Stop with the message on stderr (exit code 1)."""
    sys.exit(f"rein86: {msg}")


def card_code(name: str) -> str:
    """The card code (764, 765) of a card name prepare or REIN_CARD takes."""
    if name.lower() not in CARD_NAMES:
        die(f"card {name}: not one of {', '.join(CARD_NAMES)}")
    return CARD_NAMES[name.lower()]


def use_card(code: str) -> None:
    """Check, set up and run this card (764 or 765) from now on."""
    global CARD, CARD_BIOS, CARD_CODE, CARD_ROM, ROM
    CARD, CARD_BIOS = CARDS[code]
    CARD_CODE = code
    CARD_ROM = CARD_ROMS[code]
    ROM = ROMS / CARD_ROM


def scratch_card() -> str | None:
    """The card code of the scratch VM's gfxcard, if it is one of CARDS."""
    if not CFG.exists():
        return None
    gfx = read_cfg(CFG).get("Video", {}).get("gfxcard")
    return next((code for code, (card, _) in CARDS.items() if card == gfx), None)


def rom_paths() -> list[Path]:
    """The ROM paths 86Box searches, in its order."""
    paths = [ROMS, SCRATCH / "roms", BOX86.resolve().parent / "roms"]
    home = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    paths += [Path(d) / "86Box/roms" for d in [home] + dirs.split(":") if d]
    return paths


def built(code: str, speed: str = SPEED) -> Path:
    """The image make built for a card and speed, build/video/rein/86c<code>_<speed>.vbi."""
    return BUILT / f"86c{code}_{speed}.vbi"


def stage_roms() -> None:
    """Copy the images of SPEED into ROMS under the names our fork's entries load (CARD_ROMS), and
    nothing else: the ROM path holds the clean ROM only (86BOX-HOST)."""
    shutil.rmtree(ROMS, ignore_errors=True)
    for code, rel in CARD_ROMS.items():
        if built(code).is_file():
            (ROMS / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(built(code), ROMS / rel)


def ours(path: str | Path) -> bool:
    """True if the file is one of the clean ROMs make built (86c76x_m50.vbi, 86c76x_m55.vbi), byte for byte."""
    try:
        data = Path(path).read_bytes()
        return any(built(c, sp).is_file() and data == built(c, sp).read_bytes()
                   for c in CARD_ROMS for sp in ("m50", "m55"))
    except OSError:
        return False


def video_dirs(path: str | Path) -> list[Path]:
    """Every directory named video or display under path, following links."""
    return [Path(root) / d for root, dirs, _ in os.walk(path, followlinks=True)
            for d in dirs if d.lower() in ROM_DIRS]


def files_under(d: str | Path) -> list[Path]:
    """Every file under d, following links."""
    return [Path(r) / f for r, _, fs in os.walk(d, followlinks=True) for f in fs]


def check_rom_set() -> None:
    """Fail unless the ROM set has no video ROM but the clean ROM (86BOX-HOST).

    Run before every command: no ROM path 86Box searches, but the clean ROM's tree, may have a
    video or display directory holding anything but the clean ROM."""
    exe_roms = BOX86.resolve().parent / "roms"
    bad = [] if exe_roms.is_dir() else [f"{exe_roms} missing: 86Box has no ROM set"]
    for p in rom_paths()[1:]:
        for d in video_dirs(p):
            bad += [f"{f}: not the clean ROM" for f in files_under(d) if not ours(f)]
    if bad:
        die("86BOX-HOST not met, the ROM set:\n  " + "\n  ".join(bad))


def read_cfg(path: str | Path) -> dict[str, dict[str, str]]:
    """86box.cfg as {section: {key: value}}."""
    cfg: dict[str, dict[str, str]] = {}
    sec = cfg.setdefault("", {})
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            sec = cfg.setdefault(line[1:-1], {})
        elif "=" in line and not line.startswith(("#", ";")):
            k, _, v = line.partition("=")
            sec[k.strip()] = v.strip()
    return cfg


def rom_keys(cfg: dict[str, dict[str, str]]) -> list[tuple[str, str, str]]:
    """(section, key, value) of every ROM file a device in the config loads (bios_fn...)."""
    return [(s, k, v) for s, kv in cfg.items() for k, v in kv.items()
            if k.startswith("bios_fn") or k.endswith("rom_fn")]


def check_cfg(path: str | Path, scratch: bool = False) -> None:
    """Fail if the config could load a video ROM that is not ours (86BOX-HOST)."""
    cfg = read_cfg(path)
    bad = []
    machine = cfg.get("Machine", {}).get("machine", "")
    if machine not in HOSTS:
        bad.append(f"machine = {machine}: not a host board checked to have no onboard video"
                   f" ({', '.join(sorted(HOSTS))})")
    video = cfg.get("Video", {})
    allowed = (CARD,) if scratch else ("none", CARD)
    gfx = video.get("gfxcard", "internal")  # 86Box's default is the board's own video
    if gfx not in allowed:
        bad.append(f"gfxcard = {gfx}: its ROM is not the clean ROM (allowed: {', '.join(allowed)})")
    bad += [f"{k} = {v}: a second video card" for k, v in video.items()
            if k.startswith("gfxcard_") and v != "none"]
    sec, key, want, name = CARD_BIOS
    choices = [cfg[s][key] for s in (sec, sec.removesuffix(" #1")) if key in cfg.get(s, {})]
    choice = " and ".join(choices) or "unset (the default, a vendor ROM)"
    if gfx == CARD and choice != want:
        bad.append(f"[{sec}] {key} = {choice}: not {want} (\"{name}\"), which loads {CARD_ROM}")
    for s, k, v in rom_keys(cfg):
        if v and not ours(v if Path(v).is_absolute() else Path(path).parent / v):
            bad.append(f"[{s}] {k} = {v}: not the clean ROM")
    if bad:
        die(f"86BOX-HOST not met in {path}:\n  " + "\n  ".join(bad))


def config(which: str) -> None:
    """Sum up a VM config: what runs, which ROMs and media it loads; then check it."""
    path = CFG if which == "scratch" else VM / "86box.cfg"
    cfg = read_cfg(path)
    m, v = cfg.get("Machine", {}), cfg.get("Video", {})
    print(f"{path}")
    print(f"  machine   {m.get('machine')}  cpu {m.get('cpu_family')} {m.get('cpu_speed')} Hz"
          f"  mem {m.get('mem_size')} KB  time_sync {m.get('time_sync', 'enabled')}")
    cards = "  ".join(f"{k} = {x}" for k, x in v.items() if k.startswith("gfxcard"))
    print(f"  video     {cards or 'gfxcard unset (internal)'}")
    for sec in (CARD_BIOS[0], CARD_BIOS[0].removesuffix(" #1")):
        if CARD_BIOS[1] in cfg.get(sec, {}):
            print(f"  video     [{sec}] {CARD_BIOS[1]} = {cfg[sec][CARD_BIOS[1]]}")
    for s, k, x in rom_keys(cfg):
        print(f"  rom       [{s}] {k} = {x}")
    for s in ("Hard disks", "Floppy and CD-ROM drives", "Network"):
        for k, x in cfg.get(s, {}).items():
            if k.endswith(("_fn", "image_path", "_card", "net_type")):
                print(f"  {k.split('_')[0]:9} {k} = {x}")
    check_cfg(path, scratch=which == "scratch")
    print("  config check: no video ROM but the clean ROM")


def check() -> None:
    """Fail unless the clean ROM is the only video ROM 86Box can find (86BOX-HOST)."""
    stage_roms()
    check_rom_set()
    bad = []
    for d in video_dirs(ROMS):
        files = sorted((Path(r) / f).relative_to(ROMS).as_posix()
                       for r, _, fs in os.walk(d, followlinks=True) for f in fs)
        if CARD_ROM not in files or not set(files) <= set(CARD_ROMS.values()) \
                or not all(ours(ROMS / f) for f in files):
            bad.append(f"{d}: {files}")
    if not ROM.is_file():
        bad.append(f"{ROM} missing: make vbios (it is copied from {built(CARD_CODE)})")
    if bad:
        die("86BOX-HOST not met:\n  " + "\n  ".join(bad))
    check_cfg(VM / "86box.cfg")
    if CFG.exists():
        check_cfg(CFG, scratch=True)
    print(f"check: no video ROMs in the ROM set ({(BOX86.resolve().parent / 'roms').resolve()});"
          " the clean ROM is the only video ROM in", ", ".join(map(str, rom_paths())))


def patch_cfg(text: str) -> str:
    """The scratch VM's config: our disk, the card of use_card with its reinVGA BIOS choice, no
    install media, no host clock."""
    drop = ("hdd_01_fn", "gfxcard", "time_sync", "fdd_01_fn", "fdd_01_image_history",
            "cdrom_01_image_path", "cdrom_01_image_history")
    sec, key, want = CARD_BIOS[:3]
    add = {"[Machine]": "time_sync = disabled", "[Video]": f"gfxcard = {CARD}",
           "[Hard disks]": f"hdd_01_fn = {DISK}", f"[{sec}]": f"{key} = {want}"}
    out: list[str] = []
    sections: set[str] = set()
    current = ""
    for line in text.splitlines():
        if line.strip().startswith("["):
            current = line.strip()
        k = line.split("=")[0].strip()
        if k.startswith(drop) or (current in (f"[{sec}]", f"[{sec.removesuffix(' #1')}]")
                                  and k == key):
            continue
        out.append(line)
        if line.strip() in add:
            sections.add(line.strip())
            out.append(add[line.strip()])
    for sec in add.keys() - sections:
        out += ["", sec, add[sec]]
    return "\n".join(out) + "\n"


def set_board(text: str, board: str) -> str:
    """The config with machine = board and the board's [Machine] settings of BOARDS."""
    want = {"machine": board, **BOARDS[board]}
    out: list[str] = []
    current = ""
    for line in text.splitlines():
        if line.strip().startswith("["):
            current = line.strip()
        if current == "[Machine]" and line.split("=")[0].strip() in want:
            continue
        out.append(line)
        if line.strip() == "[Machine]":
            out += [f"{k} = {v}" for k, v in want.items()]
    return "\n".join(out) + "\n"


def hdd_path(cfg_text: str) -> Path:
    """The VM's first hard disk image (hdd_01_fn)."""
    for line in cfg_text.splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "hdd_01_fn":
            return Path(v.strip())
    die("no hdd_01_fn in the VM's config")


def running() -> bool:
    """True if 86Box answers on the socket; a stale socket file is removed."""
    if not SOCK.exists():
        return False
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(SOCK))
        return True
    except OSError:
        SOCK.unlink()
        return False


def prepare(board: str | None = None) -> None:
    """A fresh scratch VM from the VM's config, disk and CMOS, with the card of use_card, then the
    check. With a board of BOARDS, the scratch VM runs that board instead (its own CMOS: the VM's
    is for its board)."""
    if not ROM.is_file():
        die(f"{ROM} missing: make vbios")
    if running():
        die("86Box is running on the scratch VM: rein86.py cmd quit")
    shutil.rmtree(OUT, ignore_errors=True)
    text = (VM / "86box.cfg").read_text()
    SCRATCH.mkdir(parents=True)
    shutil.copyfile(hdd_path(text), DISK)
    if (VM / "nvr").is_dir() and board is None:
        shutil.copytree(VM / "nvr", SCRATCH / "nvr")
    if board is not None:
        text = set_board(text, board)
    CFG.write_text(patch_cfg(text))
    print(f"prepare: scratch VM {SCRATCH} (from {VM}), {CARD} with \"{CARD_BIOS[3]}\","
          f" the clean ROM {ROM} through -R {ROMS}")
    check()


def start() -> None:
    """Launch 86Box held on the scratch VM, with the automation socket."""
    check()
    if running():
        die("86Box is already running on the scratch VM")
    log = OUT / "86box.log"
    # --assume_copied_vm: the scratch VM is a copy of rein_1 (its uuid, in another folder), so
    # 86Box would stop at a "moved or copied?" dialog that a held, headless run cannot answer;
    # as a copy it gets a new uuid and MAC, so it never clashes with a running rein_1
    args = [str(BOX86), "--automation", f"unix:{SOCK}", "--automation-hold",
            "--automation-seed", "1", "--assume_copied_vm", "-R", str(ROMS), "-L", str(log),
            "-N", str(CFG)]
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if SOCK.exists():
            print("start:", " ".join(args))
            return
        time.sleep(0.1)
    die(f"no socket after 10 s; see {log}")


def request(line: str) -> Any:
    """Send one automation request line; the JSON reply."""
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(str(SOCK))
        s.sendall(line.encode() + b"\n")
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(1 << 20)
            if not chunk:
                break
            buf += chunk
    return json.loads(buf)


def type_text(text: str) -> None:
    """Type the text as key presses on the US layout (\\n is Enter), TYPE_GAP_MS of emulated time
    after each press and each release, so the guest reads every key (SKILL.md "Typing speed")."""
    for ch in text.replace("\\n", "\n"):
        code = next((c for c, k in KEYS.items() if ch in k), None)
        if code is None:
            die(f"no key for {ch!r}")
        codes = [SHIFT, code] if ch == KEYS[code][1] and ch != KEYS[code][0] else [code]
        for line in (f"key down {' '.join(map(hex, codes))}",
                     f"key up {' '.join(map(hex, reversed(codes)))}"):
            for req in (line, f"step {TYPE_GAP_MS}"):
                r = request(req)
                if not r.get("ok"):
                    die(f"{req}: {r}")


def verify() -> None:
    """Fail unless C0000h-C7FFFh holds the clean ROM's first 32 KB."""
    want = ROM.read_bytes()[:0x8000]
    r = request("memr 0xC0000 32768")  # the length in decimal: memr reads it with atoi
    if not r.get("ok"):
        die(f"memr: {r}")
    got = bytes.fromhex(r["data"])
    if got != want:
        n = next(i for i in range(len(want)) if got[i] != want[i])
        die(f"C0000h differs from the clean ROM at offset {n:#x}")
    print("verify: C0000h-C7FFFh is the clean ROM")


def int10() -> None:
    """INT 10h information from the running VM: allowed only while the clean ROM is the video ROM.

    Reading INT 10h information with a vendor video ROM loaded is not allowed (clean room,
    86BOX-HOST): so the checks run again, the running machine's card must be ours, and C0000h
    must hold the clean ROM, before anything is read."""
    check()
    r = request("info")
    video = json.dumps(r.get("video", r.get("gfxcard", "")))
    if not r.get("ok") or CARD not in video:
        die(f"the running machine's video card is not {CARD}: {video}; nothing read")
    verify()
    ivt = bytes.fromhex(request("memr 0 1024")["data"])
    bda = bytes.fromhex(request("memr 0x400 256")["data"])

    def w(b: bytes, o: int) -> int:
        """The little-endian word at offset o of b."""
        return int.from_bytes(b[o:o + 2], "little")

    for n, what in ((0x10, "video"), (0x1F, "8x8 font, upper half"), (0x43, "graphics font"),
                    (0x6D, "video (VGA BIOS)")):
        seg, off = w(ivt, n * 4 + 2), w(ivt, n * 4)
        where = "the clean ROM" if 0xC000 <= seg < 0xC800 else "not the clean ROM"
        print(f"INT {n:02X}h  {seg:04X}:{off:04X}  {what}, {where}")
    print(f"40:10 equipment     {w(bda, 0x10):04X}  (bits 5-4: initial video mode)")
    print(f"40:49 mode          {bda[0x49]:02X}")
    print(f"40:4A columns       {w(bda, 0x4A)}")
    print(f"40:4C page size     {w(bda, 0x4C):04X}")
    print(f"40:4E page start    {w(bda, 0x4E):04X}")
    print(f"40:50 cursor pos    " + " ".join(f"{bda[0x51 + 2 * i]},{bda[0x50 + 2 * i]}"
                                          for i in range(8)) + "  (row,col per page)")
    print(f"40:60 cursor shape  {w(bda, 0x60):04X}")
    print(f"40:62 active page   {bda[0x62]}")
    print(f"40:63 CRTC base     {w(bda, 0x63):04X}")
    print(f"40:65 mode control  {bda[0x65]:02X}   40:66 palette {bda[0x66]:02X}")
    print(f"40:84 rows - 1      {bda[0x84]}   40:85 char height {w(bda, 0x85)}")
    print(f"40:87 EGA/VGA       {bda[0x87]:02X} {bda[0x88]:02X} {bda[0x89]:02X} {bda[0x8A]:02X}")
    print(f"40:A8 save pointer  {w(bda, 0xAA):04X}:{w(bda, 0xA8):04X}")


MTOOLS_ENV = dict(os.environ, MTOOLS_SKIP_CHECK="1")


def to_raw(vhd: str | Path, raw: str | Path) -> str:
    """The VHD as a raw image; returns the mtools image spec of its first partition."""
    subprocess.run(["qemu-img", "convert", "-f", "vpc", "-O", "raw", vhd, raw], check=True)
    mbr = Path(raw).open("rb").read(512)
    lba = struct.unpack_from("<I", mbr, 446 + 8)[0]
    return f"{raw}@@{lba * 512}"


def vhd_footer(data: bytes, geometry: bytes) -> bytes:
    """A VHD footer with the given CHS geometry bytes and its checksum recomputed."""
    f = bytearray(data)
    f[0x38:0x3C] = geometry
    f[0x40:0x44] = bytes(4)
    f[0x40:0x44] = struct.pack(">I", ~sum(f) & 0xFFFFFFFF)
    return bytes(f)


def to_vhd(raw: str | Path, vhd: str | Path, like: str | Path) -> None:
    """A dynamic VHD of the raw image, with the geometry of `like` (qemu-img writes its own)."""
    subprocess.run(["qemu-img", "convert", "-f", "raw", "-O", "vpc",
                    "-o", "subformat=dynamic,force_size=on", raw, vhd], check=True)
    geometry = Path(like).read_bytes()[-512:][0x38:0x3C]
    with open(vhd, "r+b") as f:
        for off in (0, f.seek(-512, os.SEEK_END)):  # dynamic: footer copy at the start too
            f.seek(off)
            footer = vhd_footer(f.read(512), geometry)
            f.seek(off)
            f.write(footer)


def tools() -> None:
    """Build the tools of this repository and copy the programs to C:\\TOOLS on the scratch disk."""
    if running():
        die("86Box is running on the scratch VM: rein86.py cmd quit first")
    subprocess.run(["make", "-C", TOOLS, "tools"], check=True)
    files = sorted(f for f in (TOOLS / "build").iterdir()
                   if f.suffix.upper() in (".COM", ".EXE", ".BAT"))
    with tempfile.TemporaryDirectory() as t:
        raw, new = Path(t) / "disk.raw", Path(t) / "disk.vhd"
        img = to_raw(DISK, raw)
        subprocess.run(["mmd", "-D", "s", "-i", img, "::/TOOLS"], env=MTOOLS_ENV,
                       stderr=subprocess.DEVNULL)  # fails if it exists: fine
        subprocess.run(["mcopy", "-o", "-m", "-i", img] + [str(f) for f in files]
                       + ["::/TOOLS/"], env=MTOOLS_ENV, check=True)
        to_vhd(raw, new, DISK)
        shutil.copyfile(new, DISK)
    print(f"tools: {', '.join(f.name for f in files)} -> C:\\TOOLS", flush=True)
    disk(["ls", "/TOOLS"])


def disk(args: list[str]) -> None:
    """Read from a snapshot of the scratch disk; 86Box may be writing to it."""
    with tempfile.TemporaryDirectory() as t:
        snap, raw = Path(t) / "snap.vhd", Path(t) / "snap.raw"
        shutil.copyfile(DISK, snap)
        img = to_raw(snap, raw)
        env = MTOOLS_ENV
        if args[0] == "ls":
            d = args[1] if len(args) > 1 else "/"
            subprocess.run(["mdir", "-i", img, "::" + d], env=env, check=True)
        elif args[0] == "get":
            subprocess.run(["mcopy", "-n", "-m", "-i", img] + ["::" + f for f in args[1:]]
                           + ["."], env=env, check=True)
        else:
            die("disk ls [dir] | disk get <file>...")


def main(argv: list[str]) -> None:
    """Run one rein86.py command (see the docstring at the top)."""
    if not argv:
        die(__doc__)
    # only our fork in the rein directory, or a worktree of it: never a system 86Box
    exe, rein = BOX86.resolve(), BIOS.parent.resolve()
    tree = exe.relative_to(rein).parts[0] if exe.is_relative_to(rein) else ""
    if not (tree == "86Box" or tree.startswith("86Box-")):
        die(f"{exe}: not our 86Box fork; use {rein}/86Box (or a worktree {rein}/86Box-<branch>),"
            " never a system 86Box")
    if not BOX86.is_file():
        die(f"{BOX86} missing: build our 86Box fork (SKILL.md \"86Box: our fork\")")
    cmd, rest = argv[0], argv[1:]
    if cmd == "prepare":  # the card asked for; the old scratch VM is replaced, so not checked
        boards = [a for a in rest if a in BOARDS]
        cards = [card_code(a) for a in rest if a not in BOARDS]
        if len(boards) > 1 or len(cards) > 1:
            die(f"prepare [board] [card]: board one of {', '.join(sorted(BOARDS))},"
                f" card one of {', '.join(CARD_NAMES)}")
        use_card(cards[0] if cards else card_code(os.environ.get("REIN_CARD", DEFAULT_CARD)))
    else:  # the scratch VM's card
        use_card(scratch_card() or card_code(os.environ.get("REIN_CARD", DEFAULT_CARD)))
    check_rom_set()  # always, before anything else
    check_cfg(VM / "86box.cfg")
    if CFG.exists() and cmd != "prepare":
        check_cfg(CFG, scratch=True)
    if cmd == "prepare":
        prepare(boards[0] if boards else None)
    elif cmd == "check":
        check()
    elif cmd == "config":
        config(rest[0] if rest else "vm")
    elif cmd == "start":
        start()
    elif cmd == "cmd":
        print(json.dumps(request(" ".join(rest))))
    elif cmd == "type":
        type_text(" ".join(rest))
    elif cmd == "verify":
        verify()
    elif cmd == "int10":
        int10()
    elif cmd == "disk":
        disk(rest or ["ls"])
    elif cmd == "tools":
        tools()
    else:
        die(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
