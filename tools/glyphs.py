#!/usr/bin/env python3
"""glyphs.py -- characters drawn in a text file or in a PNG, turned into the
bytes the VIC-II reads (chapter 9).

    python3 glyphs.py tiles.txt -o tiles.bin            the bytes
    python3 glyphs.py tiles.txt -o tiles.bin --png tiles.png --inc tiles.inc
    python3 glyphs.py tiles.png --first 0x40 -o tiles.bin
    python3 glyphs.py tiles.bin --first 0x40 --text     back to text

The text file. A line that starts with ; is a comment; empty lines are
skipped. A glyph is a line `glyph $40 name` and then eight rows of eight
characters, # for a bit at 1 and . for a bit at 0, the leftmost character
being bit 7:

    glyph $40 brick
    #######.
    ...

The codes must follow one another, with no gap and no repeat: the output
holds the glyphs in order, eight bytes each, exactly as the character set
holds them, so that it belongs at the set's address + 8 x the first code.

The PNG. Its width and height must be multiples of 8 and it may have two
colours; the darker one is a bit at 1. The glyphs are read from left to
right and from top to bottom, eight by eight pixels each; --first gives the
code of the first.

What it writes. -o the bytes (no load address: ACME takes them in with
!binary). --inc the same bytes as ACME's !byte lines, a glyph a line, with
its code and name in a comment: the other way to put them in a source.
--png a picture of the glyphs, one pixel a pixel, all in one row, black on
white: it opens in any drawing program and comes back in through the PNG
input, the same glyphs and no more. --text writes the text file again, to the screen.

Every mistake it finds is reported with the file and the line, and nothing
is written.

Multicolour glyphs (chapter 10). A text file that names, before its first
glyph, the three colours every glyph shares is a file of multicolour glyphs:

    shared 0 9 15
    glyph $40 brick colour 2
    ##b#
    ...

`shared` gives the background ($D021), then $D022 and $D023. A row is four
characters, one for each pair of bits, the leftmost being bits 7-6: . for
00, the background; a for 01, $D022; b for 10, $D023; # for 11, the glyph's
own colour, which `colour` gives, 0-7, because bit 3 of Color RAM is the one
that makes a cell multicolour. --png draws them in the C64's colours, each
pair two pixels wide, as the VIC-II shows them; a picture like that comes
back in with --shared, which names the three shared colours (by number, or
as a.b.c): every other colour in a glyph is its own, and it may have one.
--colours writes one byte a glyph, its colour + 8, for Color RAM.

    python3 glyphs.py mctiles.txt -o mctiles.bin --colours mctiles.col
    python3 glyphs.py room.png --first 0x40 --shared 0,9,15 --text
"""
import argparse
import re
import sys

from PIL import Image

GLYPH = re.compile(r"^glyph\s+\$([0-9a-fA-F]+)(?:\s+(\S.*))?$")


class GlyphError(Exception):
    pass


def parse_text(text, name="text"):
    """-> (first code, [(code, label, 8 bytes)])"""
    glyphs, errors, cur = [], [], None

    def close(line_no):
        if cur is not None and len(cur[2]) != 8:
            errors.append(f"{name}:{cur[3]}: glyph ${cur[0]:02x} has {len(cur[2])} rows, not 8")

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = GLYPH.match(line)
        if m:
            close(n)
            code = int(m.group(1), 16)
            if code > 255:
                errors.append(f"{name}:{n}: ${code:x} is not a code: the codes go from $00 to $ff")
            elif glyphs and code != glyphs[-1][0] + 1:
                errors.append(f"{name}:{n}: glyph ${code:02x} follows ${glyphs[-1][0]:02x}: "
                              "the codes must follow one another")
            cur = [code, m.group(2) or "", [], n]
            glyphs.append(cur)
            continue
        if cur is None:
            errors.append(f"{name}:{n}: a row before the first glyph line")
            continue
        if len(line) != 8:
            errors.append(f"{name}:{n}: a row of {len(line)} characters, not 8")
            continue
        bad = [c for c in line if c not in "#."]
        if bad:
            errors.append(f"{name}:{n}: '{bad[0]}' is neither # nor .")
            continue
        if len(cur[2]) == 8:
            errors.append(f"{name}:{n}: glyph ${cur[0]:02x} has a ninth row")
            continue
        cur[2].append(int(line.replace("#", "1").replace(".", "0"), 2))
    close(None)
    if not glyphs and not errors:
        errors.append(f"{name}: no glyph")
    if errors:                                      # in the order of the lines
        errors.sort(key=lambda e: int(e.split(":")[1]) if e.split(":")[1].isdigit() else 0)
        raise GlyphError("\n".join(errors))
    return glyphs[0][0], [(g[0], g[1], bytes(g[2])) for g in glyphs]


def parse_png(path, first):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w % 8 or h % 8:
        raise GlyphError(f"{path}: {w} x {h} pixels: not multiples of 8")
    colours = sorted(set(img.getdata()), key=lambda c: 299 * c[0] + 587 * c[1] + 114 * c[2])
    if len(colours) > 2:
        raise GlyphError(f"{path}: {len(colours)} colours: a glyph has two")
    ink = colours[0] if len(colours) == 2 else None
    px = img.load()
    glyphs = []
    for gy in range(h // 8):
        for gx in range(w // 8):
            code = first + len(glyphs)
            if code > 255:
                raise GlyphError(f"{path}: more glyphs than codes after ${first:02x}")
            rows = bytes(sum(0x80 >> x for x in range(8) if px[8 * gx + x, 8 * gy + y] == ink)
                         for y in range(8))
            glyphs.append((code, "", rows))
    return first, glyphs


def parse_bin(path, first):
    data = open(path, "rb").read()
    if len(data) % 8:
        raise GlyphError(f"{path}: {len(data)} bytes: not a multiple of 8")
    return first, [(first + i, "", data[8 * i:8 * i + 8]) for i in range(len(data) // 8)]


def to_bytes(glyphs):
    return b"".join(g[2] for g in glyphs)


def to_text(glyphs):
    out = []
    for code, label, rows in glyphs:
        out.append(f"glyph ${code:02x}" + (f" {label}" if label else ""))
        out += [f"{r:08b}".replace("1", "#").replace("0", ".") for r in rows]
        out.append("")
    return "\n".join(out)


def to_inc(glyphs, source):
    out = [f"; made by tools/glyphs.py from {source}: eight bytes a glyph"]
    for code, label, rows in glyphs:
        out.append("!byte " + ", ".join(f"${r:02x}" for r in rows)
                   + f"   ; ${code:02x}" + (f" {label}" if label else ""))
    return "\n".join(out) + "\n"


def to_png(glyphs, path, per_row=None):
    n = len(glyphs)
    per_row = per_row or n
    cols = min(n, per_row)
    rows = (n + per_row - 1) // per_row
    img = Image.new("RGB", (8 * cols, 8 * rows), (255, 255, 255))
    px = img.load()
    for i, (_c, _l, data) in enumerate(glyphs):
        gx, gy = i % per_row, i // per_row
        for y in range(8):
            for x in range(8):
                if data[y] & (0x80 >> x):
                    px[8 * gx + x, 8 * gy + y] = (0, 0, 0)
    img.save(path)


# ---- multicolour -------------------------------------------------------------
SHARED = re.compile(r"^shared\s+(\d+)\s+(\d+)\s+(\d+)$")
MC_GLYPH = re.compile(r"^glyph\s+\$([0-9a-fA-F]+)(?:\s+(\S.*?))??(?:\s+colour\s+(\d+))?$")
PAIR = {".": 0, "a": 1, "b": 2, "#": 3}


def is_multicolour(text):
    """a `shared` line before the first glyph"""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("glyph"):
            return False
        if line.startswith("shared"):
            return True
    return False


def parse_mc_text(text, name="text"):
    """-> (shared (3 colours), first code, [(code, label, 8 bytes, colour)])"""
    glyphs, errors, cur, shared = [], [], None, None

    def close():
        if cur is not None:
            if len(cur[2]) != 8:
                errors.append(f"{name}:{cur[4]}: glyph ${cur[0]:02x} has {len(cur[2])} rows, not 8")
            if cur[3] is None:
                errors.append(f"{name}:{cur[4]}: glyph ${cur[0]:02x} has no colour: "
                              "a multicolour glyph needs one, 0-7")

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = SHARED.match(line)
        if m:
            cs = [int(c) for c in m.groups()]
            if glyphs or shared:
                errors.append(f"{name}:{n}: the shared colours come once, before the glyphs")
            elif max(cs) > 15:
                errors.append(f"{name}:{n}: {max(cs)} is not a colour: they go from 0 to 15")
            shared = cs
            continue
        m = MC_GLYPH.match(line)
        if m:
            close()
            code = int(m.group(1), 16)
            colour = None if m.group(3) is None else int(m.group(3))
            if code > 255:
                errors.append(f"{name}:{n}: ${code:x} is not a code: the codes go from $00 to $ff")
            elif glyphs and code != glyphs[-1][0] + 1:
                errors.append(f"{name}:{n}: glyph ${code:02x} follows ${glyphs[-1][0]:02x}: "
                              "the codes must follow one another")
            if colour is not None and colour > 7:
                errors.append(f"{name}:{n}: colour {colour} is not 0-7: in Color RAM, 8 and up "
                              "is bit 3, the multicolour bit")
                colour = colour & 7
            cur = [code, m.group(2) or "", [], colour, n]
            glyphs.append(cur)
            continue
        if cur is None:
            errors.append(f"{name}:{n}: a row before the first glyph line")
            continue
        if len(line) != 4:
            errors.append(f"{name}:{n}: a row of {len(line)} characters, not 4: "
                          "a multicolour row is four pairs")
            continue
        bad = [c for c in line if c not in PAIR]
        if bad:
            errors.append(f"{name}:{n}: '{bad[0]}' is none of . a b #")
            continue
        if len(cur[2]) == 8:
            errors.append(f"{name}:{n}: glyph ${cur[0]:02x} has a ninth row")
            continue
        cur[2].append(sum(PAIR[c] << (6 - 2 * i) for i, c in enumerate(line)))
    close()
    if not glyphs and not errors:
        errors.append(f"{name}: no glyph")
    if errors:
        errors.sort(key=lambda e: int(e.split(":")[1]) if e.split(":")[1].isdigit() else 0)
        raise GlyphError("\n".join(errors))
    return shared, glyphs[0][0], [(g[0], g[1], bytes(g[2]), g[3]) for g in glyphs]


def _palette():
    import meas
    return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in meas.PALETTE]


def parse_mc_png(path, first, shared):
    """a picture in the C64's colours, a glyph every 8 x 8 pixels, each pair
    two pixels wide -> the glyphs and the colour of each"""
    rgb = _palette()
    index = {c: i for i, c in enumerate(rgb)}
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w % 8 or h % 8:
        raise GlyphError(f"{path}: {w} x {h} pixels: not multiples of 8")
    px = img.load()
    errors, glyphs = [], []
    for gy in range(h // 8):
        for gx in range(w // 8):
            code = first + len(glyphs)
            if code > 255:
                raise GlyphError(f"{path}: more glyphs than codes after ${first:02x}")
            rows, own = [], []
            for y in range(8):
                row = 0
                for x in range(0, 8, 2):
                    X, Y = 8 * gx + x, 8 * gy + y
                    left, right = px[X, Y], px[X + 1, Y]
                    for xx, c in ((X, left), (X + 1, right)):
                        if c not in index:
                            errors.append(f"{path}: pixel ({xx}, {Y}) is #{c[0]:02x}{c[1]:02x}"
                                          f"{c[2]:02x}, not a colour of the C64")
                    if left != right:
                        errors.append(f"{path}: pixels ({X}, {Y}) and ({X + 1}, {Y}) differ: "
                                      "a multicolour pixel is two wide")
                        continue
                    c = index.get(left)
                    if c is None:
                        continue
                    if c in shared:
                        pair = shared.index(c)
                    else:
                        pair = 3
                        if c not in own:
                            own.append(c)
                    row |= pair << (6 - x)
                rows.append(row)
            if len(own) > 1:
                errors.append(f"{path}: glyph ${code:02x} has {len(own)} colours of its own, "
                              f"{', '.join(map(str, own))}: it may have one")
            elif own and own[0] > 7:
                errors.append(f"{path}: glyph ${code:02x} uses colour {own[0]}, which is not "
                              "shared and not 0-7")
            glyphs.append((code, "", bytes(rows), own[0] if own else 0))
    if errors:
        seen = []
        for e in errors:                            # once each, in the order found
            if e not in seen:
                seen.append(e)
        raise GlyphError("\n".join(seen))
    return shared, first, glyphs


def mc_to_text(shared, glyphs):
    out = [f"shared {shared[0]} {shared[1]} {shared[2]}", ""]
    chars = ".ab#"
    for code, label, rows, colour in glyphs:
        out.append(f"glyph ${code:02x}" + (f" {label}" if label else "") + f" colour {colour}")
        out += ["".join(chars[(r >> (6 - 2 * i)) & 3] for i in range(4)) for r in rows]
        out.append("")
    return "\n".join(out)


def mc_to_inc(glyphs, source):
    out = [f"; made by tools/glyphs.py from {source}: eight bytes a glyph, multicolour"]
    for code, label, rows, colour in glyphs:
        out.append("!byte " + ", ".join(f"${r:02x}" for r in rows)
                   + f"   ; ${code:02x}" + (f" {label}," if label else "") + f" colour {colour}")
    return "\n".join(out) + "\n"


def mc_to_colours(glyphs):
    """one byte a glyph for Color RAM: its colour, with bit 3 set"""
    return bytes(8 + g[3] for g in glyphs)


def mc_to_png(shared, glyphs, path, per_row=None):
    rgb = _palette()
    n = len(glyphs)
    per_row = per_row or n
    cols, rows_ = min(n, per_row), (n + per_row - 1) // per_row
    img = Image.new("RGB", (8 * cols, 8 * rows_), rgb[shared[0]])
    px = img.load()
    for i, (_c, _l, data, colour) in enumerate(glyphs):
        gx, gy = i % per_row, i // per_row
        four = [shared[0], shared[1], shared[2], colour]
        for y in range(8):
            for x in range(8):
                px[8 * gx + x, 8 * gy + y] = rgb[four[(data[y] >> (6 - (x & 6))) & 3]]
    img.save(path)


def load_mc(path, first=None, shared=None):
    """-> (shared, first, glyphs with colours)"""
    if path.endswith(".txt"):
        return parse_mc_text(open(path).read(), path)
    if first is None:
        raise GlyphError(f"{path}: give the first code with --first")
    if shared is None:
        raise GlyphError(f"{path}: give the three shared colours with --shared")
    return parse_mc_png(path, first, shared)


def load(path, first=None):
    if path.endswith(".txt"):
        return parse_text(open(path).read(), path)
    if first is None:
        raise GlyphError(f"{path}: give the first code with --first")
    if path.endswith(".png"):
        return parse_png(path, first)
    return parse_bin(path, first)


def main(argv=None):
    ap = argparse.ArgumentParser(description="glyphs drawn as text or PNG -> the set's bytes")
    ap.add_argument("source", help=".txt, .png or .bin")
    ap.add_argument("--first", type=lambda s: int(s, 0), help="the first code (PNG and .bin)")
    ap.add_argument("-o", dest="out", help="the bytes")
    ap.add_argument("--inc", help="the bytes as ACME !byte lines")
    ap.add_argument("--png", help="a picture of the glyphs")
    ap.add_argument("--text", action="store_true", help="write the text file to the screen")
    ap.add_argument("--shared", help="multicolour: the three shared colours, e.g. 0,9,15")
    ap.add_argument("--colours", help="multicolour: a byte a glyph for Color RAM")
    a = ap.parse_args(argv)
    mc = a.shared is not None or (a.source.endswith(".txt") and is_multicolour(open(a.source).read()))
    if mc:
        return main_mc(a)
    try:
        first, glyphs = load(a.source, a.first)
    except GlyphError as e:
        print(e, file=sys.stderr)
        return 1
    if a.out:
        open(a.out, "wb").write(to_bytes(glyphs))
    if a.inc:
        open(a.inc, "w").write(to_inc(glyphs, a.source))
    if a.png:
        to_png(glyphs, a.png)
    if a.text:
        sys.stdout.write(to_text(glyphs))
    if not (a.out or a.inc or a.png or a.text):
        print(f"{a.source}: {len(glyphs)} glyphs, ${first:02x}-${first + len(glyphs) - 1:02x}, "
              f"{8 * len(glyphs)} bytes")
    return 0


def main_mc(a):
    shared = None if a.shared is None else [int(c) for c in re.split(r"[,.]", a.shared)]
    try:
        shared, first, glyphs = load_mc(a.source, a.first, shared)
    except GlyphError as e:
        print(e, file=sys.stderr)
        return 1
    if a.out:
        open(a.out, "wb").write(to_bytes(glyphs))
    if a.colours:
        open(a.colours, "wb").write(mc_to_colours(glyphs))
    if a.inc:
        open(a.inc, "w").write(mc_to_inc(glyphs, a.source))
    if a.png:
        mc_to_png(shared, glyphs, a.png)
    if a.text:
        sys.stdout.write(mc_to_text(shared, glyphs))
    if not (a.out or a.colours or a.inc or a.png or a.text):
        print(f"{a.source}: {len(glyphs)} multicolour glyphs, ${first:02x}-"
              f"${first + len(glyphs) - 1:02x}, {8 * len(glyphs)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
