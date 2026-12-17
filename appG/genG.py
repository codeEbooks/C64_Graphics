#!/usr/bin/env python3
"""genG.py -- the files and the sources of appendix G, "File formats and the
book's tools".

    python3 genG.py

Then ACME, for each viewer: acme -f cbm -l view_koala.lbl -o view_koala.prg
view_koala.asm (and ocp, art, dd).

The pictures, every one written by tools/formats.py from a file or a
memory the book already has:

    landscape.gg, landscape.ocp   chapter 12's landscape, the Koala file of
                                  chapter 13 (ch13/landscape.koa), packed
                                  and in Advanced Art Studio's format
    colours.art, colours.dd,      chapter 11's colours.prg, every ink on
    colours.jj                    every paper, from the memory the monitor
                                  saved (ch11/shots/colours.bin): the
                                  bitmap, the screen and the border
    fli.fd2, afli.afl             chapter 34's FLI and AFLI files in the
                                  formats of FLI Designer and AFLI-editor

pictures.d64 holds them all and the Koala file, made with c1541 (chapter 3).

The viewers, one for each format the C64 can show as it loads (the packed
ones would need an unpacker; the FLIs, chapter 34's player): each loads its
file with the KERNAL's LOAD to the file's own address, as LOAD"NAME",8,1
does, copies the screen bytes to a screen the VIC-II can read and the
colours to Color RAM if the file keeps them elsewhere, and shows it. Doodle
needs no copy: its file, at $5C00, is a screen and a bitmap where the chip
reads them in bank 1.
"""
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import formats as F             # noqa: E402
import vicmem as V              # noqa: E402

WIDTH = 82                      # no line of a source is wider: the book's listings
KOALA = os.path.join(ROOT, "ch13", "landscape.koa")
COLOURS = os.path.join(ROOT, "ch11", "shots", "colours")    # .bin, _vic.bin, _cia.bin
FLI = {"fli": os.path.join(ROOT, "ch34", "fli.fli"), "afli": os.path.join(ROOT, "ch34", "afli.fli")}
OCP_BORDER = 0                  # the landscape's border in chapter 13's photographs
DISK = "formats,ag"             # pictures.d64: its name and its id
# the files: name -> (format, what it is made from)
FILES = {"landscape.gg": ("gg", "koala"), "landscape.ocp": ("ocp", "koala"),
         "colours.art": ("art", "colours"), "colours.dd": ("dd", "colours"),
         "colours.jj": ("jj", "colours"), "fli.fd2": ("fd2", "fli"),
         "afli.afl": ("afl", "afli")}
ON_DISK = ["landscape.koa"] + list(FILES)
# the viewers: format -> the file they load
VIEWERS = {"koala": "landscape.koa", "ocp": "landscape.ocp", "art": "colours.art",
           "dd": "colours.dd"}
PROGRAMS = ["view_" + f for f in VIEWERS]
CTRL1_OFF, CTRL1_ON = 0x0B, 0x3B        # DEN off; BMM and DEN on
CTRL2 = {"multicolour": 0xD8, "hires": 0xC8}
SCREEN_AT = 0x0400              # where a screen is copied to: $0400 of the bank


def colours_picture():
    """chapter 11's colours.prg, from the RAM, the VIC-II and CIA 2 saved"""
    ram = V.ram(COLOURS + ".bin")
    vic = open(COLOURS + "_vic.bin", "rb").read()[2:]
    cia = open(COLOURS + "_cia.bin", "rb").read()[2:]
    base = V.bank_of(cia[0]) * 0x4000
    sb, bb = base + V.screen_base(vic[0x18]), base + V.bitmap_base(vic[0x18])
    assert vic[0x11] & 0x20 and not vic[0x16] & 0x10, "a hires bitmap"
    return {"format": "art", "bitmap": bytes(ram[bb:bb + 8000]),
            "screen": bytes(ram[sb:sb + 1000]), "border": vic[0x20] & 15}


def sources_of():
    koala = F.read(open(KOALA, "rb").read(), "koala")
    return {"koala": koala, "colours": colours_picture(),
            **{k: F.read(open(p, "rb").read(), "fli") for k, p in FLI.items()}}


def data():
    """every file: name -> bytes"""
    src = sources_of()
    out = {}
    for name, (fmt, base) in FILES.items():
        pic, _lost, _given = F.convert(src[base], fmt,
                                       OCP_BORDER if fmt == "ocp" else None)
        out[name] = F.write(pic)
    return out


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def plan(fmt):
    """where a viewer finds each part and where the VIC-II reads it"""
    f = F.FORMATS[fmt]
    parts, load = F.layout(fmt), f["load"]
    at = {p: load + off for p, (off, _n) in parts.items()}
    bank = at["bitmap"] // 0x4000
    assert at["bitmap"] % 0x2000 == 0, "the bitmap starts at $0000 or $2000 of a bank"
    screen = at["screen"]
    shadow = bank in (0, 2) and 0x1000 <= screen % 0x4000 < 0x2000
    if screen % 0x400 or screen // 0x4000 != bank or shadow:
        screen = bank * 0x4000 + SCREEN_AT          # copied
    d018 = (screen % 0x4000 // 0x400) << 4 | (at["bitmap"] % 0x4000 // 0x400 & 8)
    return dict(at=at, bank=bank, screen=screen, d018=d018, mode=f["mode"],
                copy=screen != at["screen"], name=VIEWERS[fmt])


def viewer(fmt):
    p = plan(fmt)
    f, at, mc = F.FORMATS[fmt], p["at"], p["mode"] == "multicolour"
    disk = p["name"].upper()
    words = (f"{disk}, a file of {f['program']}, from the disk pictures.d64 with the "
             f"KERNAL's LOAD to its own address, ${f['load']:04x}, and shown: ")
    if p["copy"]:
        words += (f"the screen bytes copied to ${p['screen']:04x}"
                  + (" and the colours to Color RAM" if mc else "") + ", ")
    else:
        words += "the screen and the bitmap where the file put them, "
    words += (f"bank {p['bank']}, the {p['mode']} bitmap. The monitor saves the memory "
              "at `done` and after")
    out = textwrap.wrap(f"view_{fmt}.asm -- appendix G: {words}", WIDTH - 2,
                        initial_indent="; ", subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    names = {"bitmap": "BITMAP", "screen": "FSCREEN", "colour": "FCOLOUR",
             "background": "FBACK", "border": "FBORDER"}
    what = {"bitmap": "the bitmap", "screen": "the screen bytes",
            "colour": "the colours for Color RAM", "background": "the background",
            "border": "the border"}
    for part in sorted(at, key=at.get):
        out.append(L(f"{names[part]:<7} = ${at[part]:04x}", "", "in the file: " + what[part]))
    if p["copy"]:
        out.append(L(f"VSCREEN = ${p['screen']:04x}", "", f"the screen the VIC-II reads, bank {p['bank']}"))
    out += [L("SETLFS  = $ffba", "", "the KERNAL: file, device, secondary address"),
            L("SETNAM  = $ffbd", "", "the file's name: A its length, X/Y where it is"),
            L("LOAD    = $ffd5", "", "A = 0: load; carry set on an error, code in A"),
            L("start", "sei", "no interrupts from the processor's side..."),
            L("", "lda #$7f", "...nor from the CIAs"),
            L("", "sta CIA1ICR"), L("", "sta $dd0d"),
            L("", "lda CIA1ICR", "forget any that were waiting"),
            L("", "lda $dd0d"),
            L("", "lda #0", "no sprites"), L("", "sta SPENA"),
            L("", f"lda #${CTRL1_OFF:02x}", "the screen off while the file loads"),
            L("", "sta CTRL1"),
            L("", f"lda #{len(disk)}", f'"{disk}"'),
            L("", "ldx #<name"), L("", "ldy #>name"), L("", "jsr SETNAM"),
            L("", "lda #1", "file 1..."), L("", "ldx #8", "...drive 8..."),
            L("", "ldy #1", "...to the address in the file"), L("", "jsr SETLFS"),
            L("load", "lda #0", "load, not verify"), L("", "jsr LOAD"),
            L("load_end", "bcs fail")]
    if p["copy"]:
        out.append(L("copy", "ldx #0", "1,000 screen bytes" + (" and 1,000 colours" if mc else "")))
        first = True
        out.append("cploop  lda FSCREEN,x")
        for k, off in enumerate((0, 0x100, 0x200, 0x2E8)):
            src = f"FSCREEN+${off:x}" if off else "FSCREEN"
            dst = f"VSCREEN+${off:x}" if off else "VSCREEN"
            if not first:
                out.append(L("", f"lda {src},x"))
            first = False
            out.append(L("", f"sta {dst},x"))
            if mc:
                c = f"FCOLOUR+${off:x}" if off else "FCOLOUR"
                d = f"COLRAM+${off:x}" if off else "COLRAM"
                out += [L("", f"lda {c},x"), L("", f"sta {d},x")]
        out += [L("", "inx"), L("", "bne cploop")]
        out.append(L("copy_end", "lda FBACK" if mc else "nop",
                     "the background" if mc else ""))
        if mc:
            out.append(L("", "sta BACKGROUND"))
    elif mc:
        out += [L("", "lda FBACK", "the background"), L("", "sta BACKGROUND")]
    if "border" in at:
        out += [L("", "lda FBORDER", "the border, from the file"), L("", "sta BORDER")]
    else:
        out += [L("", "lda #0", "the border: black, the file has none"), L("", "sta BORDER")]
    bits = 3 - p["bank"]
    out += [L("", "lda CIA2PRA"), L("", "and #%11111100"),
            L("", f"ora #%{bits:08b}", f"bank {p['bank']}: ${p['bank'] * 0x4000:04x}-"
              f"${p['bank'] * 0x4000 + 0x3FFF:04x}"),
            L("", "sta CIA2PRA"),
            L("", f"lda #${p['d018']:02x}", f"the screen at ${p['screen']:04x}, the bitmap at "
              f"${at['bitmap']:04x}"),
            L("", "sta MEMPTR"),
            L("", f"lda #${CTRL2[p['mode']]:02x}", "MCM on" if mc else "MCM off"),
            L("", "sta CTRL2"),
            L("", f"lda #${CTRL1_ON:02x}", "BMM and DEN on"), L("", "sta CTRL1"),
            L("done", "nop", "the monitor saves the RAM here..."),
            L("done_io", "nop", "...looks at the I/O..."),
            L("done_col", "nop", "...saves Color RAM..."),
            L("done_vic", "nop", "...the VIC-II's registers..."),
            L("done_cia", "nop", "...and CIA 2's ports: the bank"),
            L("hang", "jmp hang", "the picture stays on the screen"),
            L("fail", "sta $02", "an error: its code in $02"),
            L("", "jmp hang"),
            L("name", f'!text "{disk}"')]
    return "\n".join(out) + "\n"


def sources():
    out = {}
    for fmt in VIEWERS:
        text = viewer(fmt)
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (fmt, long[:3])
        out[f"view_{fmt}.asm"] = text
    return out


def make_disk():
    """pictures.d64 with c1541, which comes with VICE (chapter 3)"""
    c1541 = shutil.which("c1541")
    if not c1541:
        print("c1541 not found: pictures.d64 not made")
        return
    d64 = os.path.join(HERE, "pictures.d64")
    if os.path.exists(d64):
        os.remove(d64)
    cmd = [c1541, "-format", DISK, "d64", d64]
    for name in ON_DISK:
        path = KOALA if name == "landscape.koa" else os.path.join(HERE, name)
        cmd += ["-write", path, name]
    subprocess.run(cmd, check=True, capture_output=True)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, b in data().items():
        open(os.path.join(HERE, name), "wb").write(b)
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as fh:
            fh.write(text)
    make_disk()
    print(len(FILES), "files,", len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
