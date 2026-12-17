#!/usr/bin/env python3
"""formats.py -- the picture files of appendix G: the classic formats of the
C64's drawing programs, read and written, and where each part of a file
sits.

    python3 formats.py IN                    the parts of IN, where they load
    python3 formats.py IN OUT [--border N]   IN written again in OUT's format
    python3 formats.py IN --png OUT.png      IN as the chip shows it

Every format is known by its extension (FORMATS):

    koa kla   Koala Painter: multicolour bitmap, $6000
    gg        Koala Painter, packed
    ocp       Advanced OCP Art Studio: multicolour bitmap, $2000
    art aas   Art Studio: hires bitmap, $2000
    dd        Doodle: hires bitmap, $5C00
    jj        Doodle, packed
    fd2       FLI Designer: multicolour FLI, $3C00
    fli       the book's FLI file (chapter 34): FLI Designer and a background
    afl       AFLI-editor: hires FLI, $4000

A file is written again only in a format of its own kind: a multicolour
bitmap (koa, gg, ocp), a hires bitmap (art, dd, jj), an FLI (fd2, fli, afl).
What one format holds and the other does not is said, never guessed: a
border, the background, an FLI's Color RAM. --border gives the border of a
format that has one (ocp, art) when IN has none; without it, 0, black.

The two packed formats share one code (RECOIL's C64KoalaStream): a byte
$FE, then a byte and how many times it comes (1-255); any other byte stands
for itself. The packer writes a run for four equal bytes or more, and for
every $FE. Nothing is random: the same picture gives the same bytes.

--png draws the file in the book's palette, 320 x 200, as tools/vicmem.py's
model of the chip draws the bitmap modes; an FLI with each line's own
screen, line y showing screen y AND 7, every column. Chapter 34 tells what
the chip shows instead in the first three columns and in the last three
lines; --hires draws the book's .fli as a hires FLI (fliconv.py --hires).

The sources, in appendix G: RECOIL 7.0.1 (Piotr Fusik), which decodes all
of them; the Codebase64 wiki's list of C64 graphics files, for the load
addresses; VICE 3.10's own writers of Koala and Art Studio files.
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas as M                # noqa: E402
import vicmem as V              # noqa: E402

KINDS = {"multicolour": ("koala", "gg", "ocp"), "hires": ("art", "dd", "jj"),
         "fli": ("fd2", "fli", "afl")}

# each format: the program that made it, its extensions, the load address,
# the size with the load address (None: packed), what it shows, and its
# parts: name -> (offset after the load address, bytes). "screens" are
# eight of 1,000 bytes, 1,024 apart.
FORMATS = {
    "koala": dict(program="Koala Painter", ext=("koa", "kla"), load=0x6000, size=10003,
                  mode="multicolour", parts={"bitmap": (0, 8000), "screen": (8000, 1000),
                                             "colour": (9000, 1000),
                                             "background": (10000, 1)}),
    "gg": dict(program="Koala Painter, packed", ext=("gg",), load=0x6000, size=None,
               mode="multicolour", packs="koala"),
    "ocp": dict(program="Advanced OCP Art Studio", ext=("ocp",), load=0x2000, size=10018,
                mode="multicolour", parts={"bitmap": (0, 8000), "screen": (8000, 1000),
                                           "border": (9000, 1), "background": (9001, 1),
                                           "colour": (9016, 1000)}),
    "art": dict(program="Art Studio", ext=("art", "aas"), load=0x2000, size=9009,
                mode="hires", parts={"bitmap": (0, 8000), "screen": (8000, 1000),
                                     "border": (9000, 1)}),
    "dd": dict(program="Doodle", ext=("dd",), load=0x5C00, size=9218, mode="hires",
               parts={"screen": (0, 1000), "bitmap": (1024, 8000)}),
    "jj": dict(program="Doodle, packed", ext=("jj",), load=0x5C00, size=None,
               mode="hires", packs="dd", unpacked=9024),
    "fd2": dict(program="FLI Designer", ext=("fd2",), load=0x3C00, size=17218,
                mode="fli", parts={"colour": (0, 1000), "screens": (1024, 8 * 1024),
                                   "bitmap": (0x2400, 8000)}),
    "fli": dict(program="the book (chapter 34)", ext=("fli",), load=0x3C00, size=17219,
                mode="fli", parts={"colour": (0, 1000), "screens": (1024, 8 * 1024),
                                   "bitmap": (0x2400, 8000), "background": (0x4340, 1)}),
    "afl": dict(program="AFLI-editor", ext=("afl",), load=0x4000, size=16385,
                mode="afli", parts={"screens": (0, 8 * 1024), "bitmap": (0x2000, 8000)}),
}
SCREENS, STRIDE = 8, 1024       # an FLI's screens: eight, 1,024 bytes apart
ESCAPE = 0xFE                   # the packed formats: $FE, the byte, how many
RUN_MIN, RUN_MAX = 4, 255
SOURCES = {
    "recoil": "RECOIL 7.0.1, recoil.fu: https://recoil.sourceforge.net/",
    "codebase64": "https://codebase64.net/doku.php?id=base:c64_grafix_files_specs_list_v0.03",
    "c64wiki": "https://www.c64-wiki.com/wiki/Doodle",
    "vice": "VICE 3.10, src/gfxoutputdrv/koaladrv.c and artstudiodrv.c",
}
PARTS = ("bitmap", "screen", "screens", "colour", "background", "border")


def by_extension(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    for name, f in FORMATS.items():
        if ext in f["ext"]:
            return name
    sys.exit(f"{path}: no format has the extension .{ext}")


def kind_of(name):
    return next(k for k, names in KINDS.items() if name in names)


def layout(name):
    """the format's parts, a packed one's from the format it packs"""
    f = FORMATS[name]
    return FORMATS[f["packs"]]["parts"] if "packs" in f else f["parts"]


def body_size(name):
    f = FORMATS[name]
    if "packs" in f:
        return f.get("unpacked", FORMATS[f["packs"]]["size"] - 2)
    return f["size"] - 2


# ---- the packed formats


def pack(data):
    out, i, n = bytearray(), 0, len(data)
    while i < n:
        j = i
        while j < n and data[j] == data[i] and j - i < RUN_MAX:
            j += 1
        if j - i >= RUN_MIN or data[i] == ESCAPE:
            out += bytes([ESCAPE, data[i], j - i])
            i = j
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def unpack(packed, size):
    out, i = bytearray(), 0
    while len(out) < size:
        if packed[i] == ESCAPE:
            out += bytes([packed[i + 1]]) * packed[i + 2]
            i += 3
        else:
            out.append(packed[i])
            i += 1
    assert len(out) == size, "a run goes past the end"
    return bytes(out), i


# ---- reading and writing


def read(data, name):
    """a file's bytes -> the picture: {part: bytes or a number}, and 'format'"""
    f = FORMATS[name]
    assert data[0] == f["load"] & 255 and data[1] == f["load"] >> 8, (name, "load address")
    if "packs" in f:
        body, used = unpack(data[2:], body_size(name))
        assert used == len(data) - 2, (name, "bytes after the packed ones")
    else:
        assert len(data) == f["size"], (name, len(data))
        body = data[2:]
    pic = {"format": name}
    for part, (off, n) in layout(name).items():
        if part == "screens":
            pic[part] = [bytes(body[off + STRIDE * k: off + STRIDE * k + 1000])
                         for k in range(SCREENS)]
        elif n == 1:
            pic[part] = body[off] & 15
        else:
            pic[part] = bytes(body[off:off + n])
    return pic


def convert(pic, name, border=None):
    """the picture with the parts of format `name`: (picture, what was lost,
    what was given). Only within a kind"""
    src = pic["format"]
    assert kind_of(src) == kind_of(name), (src, name, "not of one kind")
    want = layout(name)
    out, lost, given = {"format": name}, [], []
    for part in PARTS:
        if part in want and part in pic:
            out[part] = pic[part]
        elif part in pic:
            lost.append(part)
        elif part in want:
            n = want[part][1]
            if part == "screens":
                out[part] = [bytes(1000)] * SCREENS
            elif n == 1:
                out[part] = 0 if border is None or part != "border" else border
            else:
                out[part] = bytes(n)
            given.append(part)
    if border is not None and "border" in want and "border" in pic:
        out["border"] = border
    return out, lost, given


def write(pic, name=None):
    """the picture -> the file's bytes, in its own format or `name`'s; every
    byte that is no part zero"""
    name = name or pic["format"]
    f = FORMATS[name]
    body = bytearray(body_size(name))
    for part, (off, n) in layout(name).items():
        v = pic[part]
        if part == "screens":
            for k in range(SCREENS):
                body[off + STRIDE * k: off + STRIDE * k + 1000] = v[k]
        elif n == 1:
            body[off] = v
        else:
            assert len(v) == n, (part, len(v))
            body[off:off + n] = v
    load = bytes([f["load"] & 255, f["load"] >> 8])
    return load + (pack(bytes(body)) if "packs" in f else bytes(body))


# ---- what the chip shows


def colours(pic, hires_fli=False):
    """the picture as colour numbers, 200 x 320. Bitmaps through vicmem's
    model of the chip: a bank with the screen at $0400 and the bitmap at
    $2000, as a program would put them"""
    mode = FORMATS[pic["format"]]["mode"]
    if mode in ("multicolour", "hires"):
        v = bytearray(0x4000)
        v[0x0400:0x0400 + 1000] = pic["screen"]
        v[0x2000:0x2000 + 8000] = pic["bitmap"]
        mc = mode == "multicolour"
        col = list(pic["colour"]) if mc else [0] * 1000
        bg = pic.get("background", 0)
        win, _fg = V.display(bytes(v), col, 0x3B, 0xD8 if mc else 0xC8, 0x18,
                             [bg, 0, 0, 0])
        return win
    hires = mode == "afli" or hires_fli
    out = np.zeros((200, 320), np.uint8)
    bitmap = np.frombuffer(pic["bitmap"], np.uint8)
    bg = pic.get("background", 0)
    col = np.frombuffer(pic.get("colour", bytes(1000)), np.uint8) & 15
    for y in range(200):
        n = 40 * (y // 8) + np.arange(40)
        sb = np.frombuffer(pic["screens"][y & 7], np.uint8)[n].astype(int)
        bits = np.unpackbits(bitmap[8 * n + (y & 7)].reshape(40, 1), axis=1).astype(int)
        if hires:
            c = np.where(bits, (sb >> 4)[:, None], (sb & 15)[:, None])
        else:
            pairs = (bits[:, 0::2] * 2 + bits[:, 1::2]).repeat(2, axis=1)
            four = np.stack([np.full(40, bg), sb >> 4, sb & 15, col[n]], axis=1)
            c = np.take_along_axis(four, pairs, 1)
        out[y] = c.reshape(320)
    return out


def png(pic, path, hires_fli=False):
    from PIL import Image
    rgb = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in M.PALETTE], np.uint8)
    Image.fromarray(rgb[colours(pic, hires_fli)]).save(path)


def describe(name):
    """the parts of a format, as lines: part, addresses, bytes"""
    f = FORMATS[name]
    lines = [f"{name}: {f['program']}, loads at ${f['load']:04X}"
             + (f", {f['size']:,} bytes" if f["size"] else ", packed")]
    for part, (off, n) in sorted(layout(name).items(), key=lambda p: p[1][0]):
        a = f["load"] + off
        size = 8000 if part == "screens" else n
        last = a + (STRIDE * (SCREENS - 1) + 1000 if part == "screens" else n) - 1
        span = f"${a:04X}" if n == 1 else f"${a:04X}-${last:04X}"
        lines.append(f"  {part:<11}{span:<13}{size:>6,}" + (" (8 x 1,000, 1,024 apart)"
                                                             if part == "screens" else ""))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description="the C64 picture formats of appendix G")
    ap.add_argument("source", help="a picture file, known by its extension")
    ap.add_argument("out", nargs="?", help="the same picture in another format")
    ap.add_argument("--border", type=int, help="the border, for a format that has one")
    ap.add_argument("--png", help="the picture as the chip shows it, 320 x 200")
    ap.add_argument("--hires", action="store_true", help="the book's .fli is a hires FLI")
    a = ap.parse_args(argv)
    name = by_extension(a.source)
    pic = read(open(a.source, "rb").read(), name)
    if a.png:
        png(pic, a.png, a.hires)
    if a.out:
        other = by_extension(a.out)
        new, lost, given = convert(pic, other, a.border)
        data = write(new)
        assert read(data, other) == new
        open(a.out, "wb").write(data)
        print(f"{a.out}: {len(data):,} bytes"
              + (f"; not kept: {', '.join(lost)}" if lost else "")
              + (f"; given: {', '.join(given)}" if given else ""))
    if not a.out and not a.png:
        print("\n".join(describe(name)))


if __name__ == "__main__":
    main()
