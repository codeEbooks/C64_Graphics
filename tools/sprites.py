#!/usr/bin/env python3
"""sprites.py -- sprites drawn in a text file or in a PNG, turned into the
bytes the VIC-II reads (chapter 14).

    python3 sprites.py shapes.txt -o shapes.bin             the bytes
    python3 sprites.py shapes.txt -o shapes.bin --png shapes.png --inc shapes.inc
    python3 sprites.py shapes.png --first 192 -o shapes.bin
    python3 sprites.py shapes.bin --first 192 --text        back to text

The text file. A line that starts with ; is a comment; empty lines are
skipped. A sprite is a line `sprite 192 name` and then 21 rows of 24
characters, # for a bit at 1 and . for a bit at 0, the leftmost character
being bit 7 of the row's first byte:

    sprite 192 balloon
    .........######.........
    ...

The number is the sprite's block: the value its pointer holds, the block
being 64 bytes of the VIC-II's bank (192 is $3000 in bank 0). The blocks
must follow one another, with no gap and no repeat: the output holds the
sprites in order, 64 bytes each, 63 of shape and one left at 0, so that it
belongs at the bank's address + 64 x the first block.

The PNG. Its width must be a multiple of 24 and its height of 21, and it may
have two colours; the darker one is a bit at 1. The sprites are read from
left to right and from top to bottom, 24 by 21 pixels each; --first gives
the block of the first.

What it writes. -o the bytes (no load address: ACME takes them in with
!binary). --inc the same bytes as ACME's !byte lines, three a line, each
line a row of the sprite with the row drawn in its comment. --png a picture
of the sprites, one pixel a pixel, all in one row, black on white: it opens
in any drawing program and comes back in through the PNG input. --text
writes the text file again, to the screen.

Every mistake it finds is reported with the file and the line, and nothing
is written.

Multicolour sprites (chapter 15). A text file that names, before its first
sprite, the two colours every multicolour sprite shares is a file of
multicolour sprites:

    shared 0 1
    sprite 200 fish colour 2
    ....aaaa....
    ...

`shared` gives $D025 and $D026. A multicolour row is twelve characters, one
for each pair of bits, the leftmost being bits 7-6 of the row's first byte:
. for 00, transparent; a for 01, $D025; # for 10, the sprite's own colour,
$D027 + n; b for 11, $D026. The letters mean what they mean in glyphs.py,
a and b the first and second shared colours and # the own one; only the
bits differ, because the chip gives a sprite's own colour to 10 and a
glyph's to 11. `colour`, 0-15, is the own colour, used only for the PNG. A
sprite of the same file whose rows are 24 characters of # and . is a hires
one, as above: a hires outline laid over a multicolour body belongs with
it. --png draws them all in the C64's colours, the pairs two pixels wide,
on a transparent ground; a picture like that comes back in with --shared,
which names the two shared colours (as 0,1) and reads every sprite of the
picture as multicolour: each may have one colour besides the shared two.
With a .bin, --shared reads the bytes as multicolour sprites.

    python3 sprites.py fish.txt -o fish.bin --png fish.png
    python3 sprites.py fish.png --first 200 --shared 0,1 --text
"""
import argparse
import os
import re
import sys

from PIL import Image

W, H = 24, 21                   # a sprite's pixels
ROW = W // 8                    # three bytes a row
SIZE = ROW * H                  # 63 bytes of shape...
BLOCK = 64                      # ...in a block of 64
SPRITE = re.compile(r"^sprite\s+(\$[0-9a-fA-F]+|\d+)(?:\s+(\S.*))?$")


class SpriteError(Exception):
    pass


def number(s):
    return int(s[1:], 16) if s.startswith("$") else int(s)


def parse_text(text, name="text"):
    """-> (first block, [(block, label, 63 bytes)])"""
    sprites, errors, cur = [], [], None

    def close():
        if cur is not None and len(cur[2]) != H:
            errors.append(f"{name}:{cur[3]}: sprite {cur[0]} has {len(cur[2])} rows, not {H}")

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = SPRITE.match(line)
        if m:
            close()
            block = number(m.group(1))
            if block > 255:
                errors.append(f"{name}:{n}: {block} is not a block: a pointer holds 0-255")
            elif sprites and block != sprites[-1][0] + 1:
                errors.append(f"{name}:{n}: sprite {block} follows {sprites[-1][0]}: "
                              "the blocks must follow one another")
            cur = [block, m.group(2) or "", [], n]
            sprites.append(cur)
            continue
        if cur is None:
            errors.append(f"{name}:{n}: a row before the first sprite line")
            continue
        if len(line) != W:
            errors.append(f"{name}:{n}: a row of {len(line)} characters, not {W}")
            continue
        bad = [c for c in line if c not in "#."]
        if bad:
            errors.append(f"{name}:{n}: '{bad[0]}' is neither # nor .")
            continue
        if len(cur[2]) == H:
            errors.append(f"{name}:{n}: sprite {cur[0]} has a row too many")
            continue
        cur[2].append(int(line.replace("#", "1").replace(".", "0"), 2))
    close()
    if not sprites and not errors:
        errors.append(f"{name}: no sprite")
    if errors:                                      # in the order of the lines
        errors.sort(key=lambda e: int(e.split(":")[1]) if e.split(":")[1].isdigit() else 0)
        raise SpriteError("\n".join(errors))
    return sprites[0][0], [(s[0], s[1], b"".join(r.to_bytes(ROW, "big") for r in s[2]))
                           for s in sprites]


def parse_png(path, first):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w % W or h % H:
        raise SpriteError(f"{path}: {w} x {h} pixels: not multiples of {W} and {H}")
    colours = sorted((c for _n, c in img.getcolors(w * h)),
                     key=lambda c: 299 * c[0] + 587 * c[1] + 114 * c[2])
    if len(colours) > 2:
        raise SpriteError(f"{path}: {len(colours)} colours: a sprite here has two")
    ink = colours[0] if len(colours) == 2 else None
    px = img.load()
    sprites = []
    for sy in range(h // H):
        for sx in range(w // W):
            block = first + len(sprites)
            if block > 255:
                raise SpriteError(f"{path}: more sprites than blocks after {first}")
            rows = [sum(1 << (W - 1 - x) for x in range(W) if px[W * sx + x, H * sy + y] == ink)
                    for y in range(H)]
            sprites.append((block, "", b"".join(r.to_bytes(ROW, "big") for r in rows)))
    return first, sprites


def parse_bin(path, first):
    data = open(path, "rb").read()
    if len(data) % BLOCK:
        raise SpriteError(f"{path}: {len(data)} bytes: not a multiple of {BLOCK}")
    return first, [(first + i, "", data[BLOCK * i:BLOCK * i + SIZE])
                   for i in range(len(data) // BLOCK)]


def rows_of(data):
    """the 21 rows of a sprite as strings of # and ."""
    return [f"{int.from_bytes(data[ROW * y:ROW * y + ROW], 'big'):024b}"
            .replace("1", "#").replace("0", ".") for y in range(H)]


def to_bytes(sprites):
    return b"".join(s[2] + bytes(BLOCK - SIZE) for s in sprites)


def to_text(sprites):
    out = []
    for block, label, data in sprites:
        out.append(f"sprite {block}" + (f" {label}" if label else ""))
        out += rows_of(data)
        out.append("")
    return "\n".join(out)


def to_inc(sprites, source):
    out = [f"; made by tools/sprites.py from {source}: 64 bytes a sprite, three a row"]
    for block, label, data in sprites:
        out.append(f"; sprite {block}" + (f" {label}" if label else "")
                   + f", block {block}: ${64 * block:04x} in its bank")
        for y, r in enumerate(rows_of(data)):
            out.append("!byte " + ", ".join(f"${b:02x}" for b in data[ROW * y:ROW * y + ROW])
                       + f"   ; {r}")
        out.append("!byte $00              ; the 64th byte, never read")
    return "\n".join(out) + "\n"


def to_png(sprites, path):
    img = Image.new("RGB", (W * len(sprites), H), (255, 255, 255))
    px = img.load()
    for i, (_b, _l, data) in enumerate(sprites):
        for y, r in enumerate(rows_of(data)):
            for x, c in enumerate(r):
                if c == "#":
                    px[W * i + x, y] = (0, 0, 0)
    img.save(path)


# ---- multicolour (chapter 15) ----------------------------------------------
# a multicolour file's sprites: (block, label, 63 bytes, colour or None, multicolour?)
SHARED = re.compile(r"^shared\s+(\d+)\s+(\d+)$")
MC_SPRITE = re.compile(r"^sprite\s+(\$[0-9a-fA-F]+|\d+)(?:\s+(\S.*?))??(?:\s+colour\s+(\d+))?$")
PAIR = {".": 0, "a": 1, "#": 2, "b": 3}
CHARS = ".a#b"
MC_W = W // 2                   # twelve pairs a row


def is_multicolour(text):
    """a `shared` line before the first sprite"""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("sprite"):
            return False
        if line.startswith("shared"):
            return True
    return False


def parse_mc_text(text, name="text"):
    """-> (shared [$D025, $D026], first block, sprites with colours)"""
    sprites, errors, cur, shared = [], [], None, None

    def close():
        if cur is not None and len(cur[2]) != H:
            errors.append(f"{name}:{cur[5]}: sprite {cur[0]} has {len(cur[2])} rows, not {H}")

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = SHARED.match(line)
        if m:
            cs = [int(c) for c in m.groups()]
            if sprites or shared:
                errors.append(f"{name}:{n}: the shared colours come once, before the sprites")
            elif max(cs) > 15:
                errors.append(f"{name}:{n}: {max(cs)} is not a colour: they go from 0 to 15")
            shared = cs
            continue
        m = MC_SPRITE.match(line)
        if m:
            close()
            block = number(m.group(1))
            colour = None if m.group(3) is None else int(m.group(3))
            if block > 255:
                errors.append(f"{name}:{n}: {block} is not a block: a pointer holds 0-255")
            elif sprites and block != sprites[-1][0] + 1:
                errors.append(f"{name}:{n}: sprite {block} follows {sprites[-1][0]}: "
                              "the blocks must follow one another")
            if colour is not None and colour > 15:
                errors.append(f"{name}:{n}: colour {colour} is not a colour: 0-15")
                colour &= 15
            cur = [block, m.group(2) or "", [], colour, None, n]
            sprites.append(cur)
            continue
        if cur is None:
            errors.append(f"{name}:{n}: a row before the first sprite line")
            continue
        if len(line) not in (W, MC_W):
            errors.append(f"{name}:{n}: a row of {len(line)} characters: {MC_W} for a "
                          f"multicolour sprite, {W} for a hires one")
            continue
        mcrow = len(line) == MC_W
        if cur[4] is None:
            cur[4] = mcrow
        elif cur[4] != mcrow:
            errors.append(f"{name}:{n}: a row of {len(line)} characters in a sprite whose "
                          f"rows are {MC_W if cur[4] else W}")
            continue
        allowed = PAIR if mcrow else "#."
        bad = [c for c in line if c not in allowed]
        if bad:
            errors.append(f"{name}:{n}: '{bad[0]}' is none of "
                          + (". a # b" if mcrow else "# ."))
            continue
        if len(cur[2]) == H:
            errors.append(f"{name}:{n}: sprite {cur[0]} has a row too many")
            continue
        if mcrow:
            cur[2].append(sum(PAIR[c] << (2 * (MC_W - 1 - i)) for i, c in enumerate(line)))
        else:
            cur[2].append(int(line.replace("#", "1").replace(".", "0"), 2))
    close()
    if shared is None and not errors:
        errors.append(f"{name}: no shared colours")
    if not sprites and not errors:
        errors.append(f"{name}: no sprite")
    if errors:
        errors.sort(key=lambda e: int(e.split(":")[1]) if e.split(":")[1].isdigit() else 0)
        raise SpriteError("\n".join(errors))
    return shared, sprites[0][0], [
        (s[0], s[1], b"".join(r.to_bytes(ROW, "big") for r in s[2]), s[3], bool(s[4]))
        for s in sprites]


def mc_rows_of(data):
    """the 21 rows of a multicolour sprite as strings of . a # b"""
    return ["".join(CHARS[int.from_bytes(data[ROW * y:ROW * y + ROW], "big")
                          >> (2 * (MC_W - 1 - i)) & 3] for i in range(MC_W)) for y in range(H)]


def pixels(sprite, shared):
    """24 x 21 colour numbers of a sprite as the chip shows it, None where
    it is transparent"""
    _b, _l, data, colour, mc = sprite
    if mc:
        four = [None, shared[0], colour, shared[1]]
        return [[four[PAIR[c]] for c in r for _twice in (0, 1)] for r in mc_rows_of(data)]
    ink = 0 if colour is None else colour
    return [[ink if c == "#" else None for c in r] for r in rows_of(data)]


def to_mc_text(shared, sprites):
    out = [f"shared {shared[0]} {shared[1]}", ""]
    for block, label, data, colour, mc in sprites:
        out.append(f"sprite {block}" + (f" {label}" if label else "")
                   + ("" if colour is None else f" colour {colour}"))
        out += mc_rows_of(data) if mc else rows_of(data)
        out.append("")
    return "\n".join(out)


def to_mc_inc(sprites, source):
    out = [f"; made by tools/sprites.py from {source}: 64 bytes a sprite, three a row"]
    for block, label, data, _colour, mc in sprites:
        out.append(f"; sprite {block}" + (f" {label}" if label else "")
                   + (", multicolour" if mc else ", hires")
                   + f", block {block}: ${64 * block:04x} in its bank")
        rows = mc_rows_of(data) if mc else rows_of(data)
        for y, r in enumerate(rows):
            out.append("!byte " + ", ".join(f"${b:02x}" for b in data[ROW * y:ROW * y + ROW])
                       + f"   ; {r}")
        out.append("!byte $00              ; the 64th byte, never read")
    return "\n".join(out) + "\n"


def _palette():
    import meas
    return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in meas.PALETTE]


def to_mc_png(shared, sprites, path):
    for s in sprites:
        if s[4] and s[3] is None:
            raise SpriteError(f"{path}: sprite {s[0]} has no colour: the picture needs one")
    rgb = _palette()
    img = Image.new("RGBA", (W * len(sprites), H), (0, 0, 0, 0))
    px = img.load()
    for i, s in enumerate(sprites):
        for y, row in enumerate(pixels(s, shared)):
            for x, c in enumerate(row):
                if c is not None:
                    px[W * i + x, y] = rgb[c] + (255,)
    img.save(path)


def parse_mc_png(path, first, shared):
    """a picture in the C64's colours on a transparent ground, a sprite every
    24 x 21 pixels, each pair two pixels wide -> multicolour sprites"""
    rgb = _palette()
    index = {c: i for i, c in enumerate(rgb)}
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    if w % W or h % H:
        raise SpriteError(f"{path}: {w} x {h} pixels: not multiples of {W} and {H}")
    px = img.load()
    errors, sprites = [], []

    def colour_at(x, y):
        r, g, b, a = px[x, y]
        if a < 128:
            return None
        c = index.get((r, g, b))
        if c is None:
            errors.append(f"{path}: pixel ({x}, {y}) is #{r:02x}{g:02x}{b:02x}, "
                          "not a colour of the C64")
            return None
        return c

    for sy in range(h // H):
        for sx in range(w // W):
            block = first + len(sprites)
            if block > 255:
                raise SpriteError(f"{path}: more sprites than blocks after {first}")
            rows, own = [], []
            for y in range(H):
                row = 0
                for p in range(MC_W):
                    X, Y = W * sx + 2 * p, H * sy + y
                    left, right = colour_at(X, Y), colour_at(X + 1, Y)
                    if left != right:
                        errors.append(f"{path}: pixels ({X}, {Y}) and ({X + 1}, {Y}) differ: "
                                      "a multicolour pixel is two wide")
                        continue
                    if left is None:
                        pair = 0
                    elif left == shared[0]:
                        pair = 1
                    elif left == shared[1]:
                        pair = 3
                    else:
                        pair = 2
                        if left not in own:
                            own.append(left)
                    row |= pair << (2 * (MC_W - 1 - p))
                rows.append(row)
            if len(own) > 1:
                errors.append(f"{path}: sprite {block} has {len(own)} colours of its own, "
                              f"{', '.join(map(str, own))}: it may have one")
            sprites.append((block, "", b"".join(r.to_bytes(ROW, "big") for r in rows),
                            own[0] if own else None, True))
    if errors:
        seen = []
        for e in errors:                            # once each, in the order found
            if e not in seen:
                seen.append(e)
        raise SpriteError("\n".join(seen))
    return shared, first, sprites


def shared_arg(s):
    cs = [int(c) for c in s.split(",")]
    if len(cs) != 2 or max(cs) > 15 or min(cs) < 0:
        raise argparse.ArgumentTypeError(f"{s}: two colours, 0-15, as 0,1")
    return cs


def load_mc(path, first=None, shared=None):
    """-> (shared, first, sprites with colours) for a multicolour source, or
    None for a hires one"""
    if path.endswith(".txt"):
        text = open(path).read()
        return parse_mc_text(text, path) if is_multicolour(text) else None
    if shared is None:
        return None
    if first is None:
        raise SpriteError(f"{path}: give the first block with --first")
    if path.endswith(".png"):
        return parse_mc_png(path, first, shared)
    _f, sp = parse_bin(path, first)
    return shared, first, [(b, l, d, None, True) for b, l, d in sp]


def load(path, first=None):
    if path.endswith(".txt"):
        return parse_text(open(path).read(), path)
    if first is None:
        raise SpriteError(f"{path}: give the first block with --first")
    if path.endswith(".png"):
        return parse_png(path, first)
    return parse_bin(path, first)


def main(argv=None):
    ap = argparse.ArgumentParser(description="sprites drawn as text or PNG -> the bytes")
    ap.add_argument("source", help=".txt, .png or .bin")
    ap.add_argument("--first", type=lambda s: int(s, 0), help="the first block (PNG and .bin)")
    ap.add_argument("-o", dest="out", help="the bytes")
    ap.add_argument("--inc", help="the bytes as ACME !byte lines")
    ap.add_argument("--png", help="a picture of the sprites")
    ap.add_argument("--text", action="store_true", help="write the text file to the screen")
    ap.add_argument("--shared", type=shared_arg,
                    help="multicolour: $D025 and $D026, as 0,1 (PNG and .bin)")
    a = ap.parse_args(argv)
    try:
        mc = load_mc(a.source, a.first, a.shared)
        if mc:
            shared, first, sprites = mc
            if a.png:                               # before anything is written
                to_mc_png(shared, sprites, a.png + ".tmp.png")
        else:
            first, sprites = load(a.source, a.first)
    except SpriteError as e:
        print(e, file=sys.stderr)
        return 1
    if a.out:
        open(a.out, "wb").write(to_bytes(sprites))
    if a.inc:
        open(a.inc, "w").write(to_mc_inc(sprites, a.source) if mc else to_inc(sprites, a.source))
    if a.png:
        if mc:
            os.replace(a.png + ".tmp.png", a.png)
        else:
            to_png(sprites, a.png)
    if a.text:
        sys.stdout.write(to_mc_text(shared, sprites) if mc else to_text(sprites))
    if not (a.out or a.inc or a.png or a.text):
        print(f"{a.source}: {len(sprites)} sprites, blocks {first}-{first + len(sprites) - 1}, "
              f"{BLOCK * len(sprites)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
