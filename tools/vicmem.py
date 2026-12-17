"""vicmem.py -- where the VIC-II looks, as a program: from the 64 KB of RAM,
the Color RAM and the registers, the picture the chip must draw.

Chapter 6 measures it. A program sets up its memory and its registers and
stops changing them; VICE's monitor saves the 64 KB of RAM (`bank ram`,
`save`), and VICE photographs the screen. This module draws, from the saved
RAM alone, the photograph VICE should take, pixel for pixel, so that the two
can be compared. What it knows of the chip:

  * the VIC-II sees 16 KB, the bank that bits 0-1 of $DD00 choose, inverted;
  * in banks 0 and 2 it sees the character ROM at $1000-$1FFF of the bank, in
    place of the RAM; everywhere else it sees RAM, never the BASIC or KERNAL
    ROM and never the I/O chips;
  * $D018 bits 4-7 are the screen, in steps of 1 KB; bits 1-3 the characters,
    in steps of 2 KB; in bitmap mode bit 3 alone, in steps of 8 KB;
  * the colours of text come from Color RAM, which no register moves;
  * a sprite's 63 bytes are at its pointer x 64, in the same bank; the
    pointers are the last eight bytes of the screen's kilobyte.

Chapter 10 adds the other modes (`display`): multicolour, where bit 3 of a
cell's Color RAM makes the cell multicolour and its bits go in pairs;
extended background, where bits 6-7 of the code choose one of four
backgrounds; and the three invalid modes, which draw black but still fetch,
so that the foreground still hides sprites behind it and still collides.
With ECM set, bits 9 and 10 of every graphics address are 0.

Chapter 14 puts the border in front of the sprites and adds NTSC; chapter
15 the multicolour sprites, whose bits go in pairs (`multicolour`), and
the expanded ones, which photo() already drew.

The ROMs are read from VICE's own installation, never copied into this
repository.
"""
import os
import shutil

import numpy as np

import grey
import meas as M


def rom_dir():
    """VICE's ROMs of the C64: beside the emulator, in share/vice/C64"""
    exe = os.environ.get("X64SC") or shutil.which("x64sc")
    if not exe:
        raise SystemExit("x64sc not found: the ROMs are read from VICE's installation")
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(exe))), "share", "vice", "C64")
    if not os.path.isdir(d):
        raise SystemExit(f"VICE's ROMs are not in {d}")
    return d


def rom(name):
    """chargen, basic or kernal: the ROMs VICE runs by default"""
    files = {"chargen": "chargen-901225-01.bin", "basic": "basic-901226-01.bin",
             "kernal": "kernal-901227-03.bin"}
    return open(os.path.join(rom_dir(), files[name]), "rb").read()


def ram(dump):
    """the 64 KB saved by the monitor's save command (two bytes of load
    address first)"""
    data = open(dump, "rb").read()
    assert len(data) == 65538 and data[:2] == b"\0\0", dump
    return data[2:]


def bank_of(dd00):
    """bits 0-1 of $DD00, inverted"""
    return 3 - (dd00 & 3)


def view(memory, bank, char_rom=True):
    """the 16 KB the VIC-II sees in a bank. char_rom=False leaves the
    character ROM out: the model without the one exception, to show that
    the photographs need it"""
    v = bytearray(memory[bank * 0x4000:(bank + 1) * 0x4000])
    if char_rom and bank in (0, 2):
        v[0x1000:0x2000] = rom("chargen")[:0x1000]
    return bytes(v)


def screen_base(d018):
    return (d018 >> 4) * 0x400


def char_base(d018):
    return (d018 & 0x0E) * 0x400


def bitmap_base(d018):
    return (d018 & 0x08) * 0x400


def _cells(img):
    """1,000 cells of 8 x 8 -> 200 rows of 320"""
    return img.reshape(25, 40, 8, 8).transpose(0, 2, 1, 3).reshape(200, 320)


def text(v, d018, colram, background, font_view=None):
    """text mode, 40 x 25 cells: 200 x 320 colour numbers. Cell n shows the
    character whose code is byte n of the screen: its 8 bytes, one a row,
    from the character set; a bit at 1 takes the cell's colour from Color
    RAM, a bit at 0 the background. font_view: the characters from another
    view of the bank than the screen (to test one exception at a time)"""
    mem = np.frombuffer(v, np.uint8)
    font = np.frombuffer(font_view or v, np.uint8)
    sb, cb = screen_base(d018), char_base(d018)
    codes = mem[sb:sb + 1000].astype(int)
    rows = font[cb + 8 * codes[:, None] + np.arange(8)[None, :]]
    bits = np.unpackbits(rows.reshape(-1)).reshape(1000, 8, 8).astype(bool)
    ink = (np.frombuffer(bytes(colram[:1000]), np.uint8) & 15)[:, None, None]
    return _cells(np.where(bits, ink, background).astype(np.uint8))


def bitmap(v, d018):
    """hires bitmap mode: cell n is bytes 8n to 8n + 7 of the bitmap, and
    byte n of the screen gives it two colours, the high four bits for the
    pixels at 1 and the low four for those at 0"""
    mem = np.frombuffer(v, np.uint8)
    sb, bb = screen_base(d018), bitmap_base(d018)
    colours = mem[sb:sb + 1000]
    bits = np.unpackbits(mem[bb:bb + 8000]).reshape(1000, 8, 8).astype(bool)
    return _cells(np.where(bits, (colours >> 4)[:, None, None],
                           (colours & 15)[:, None, None]).astype(np.uint8))


def sprite(v, d018, n):
    """sprite n's 21 rows of 24 pixels, from its pointer: True where a bit is 1"""
    block = v[screen_base(d018) + 0x3F8 + n]
    data = v[block * 64: block * 64 + 63]
    return np.array([[bool(data[3 * y + x // 8] & (0x80 >> (x % 8))) for x in range(24)]
                     for y in range(21)]), block


def _sprite_layer(sprites, w, h, x0, y0):
    """for every pixel of the photograph, the first sprite in the list that
    has a pixel there (-1 where none has), and that sprite's colour"""
    first = np.full((h, w), -1, int)
    colour = np.zeros((h, w), np.uint8)
    for k, (bits, x, y, c, wide, tall, *_rest) in reversed(list(enumerate(sprites))):
        cols = np.broadcast_to(np.asarray(c, np.uint8), bits.shape)   # one, or one a pixel
        if wide:
            bits, cols = bits.repeat(2, axis=1), cols.repeat(2, axis=1)
        if tall:
            bits, cols = bits.repeat(2, axis=0), cols.repeat(2, axis=0)
        px, py = x - M.WINDOW_X + x0, y + 1 - M.WINDOW_LINE + y0
        for (r, cc) in zip(*np.nonzero(bits)):
            if 0 <= py + r < h and 0 <= px + cc < w:
                first[py + r, px + cc] = k
                colour[py + r, px + cc] = cols[r, cc]
    return first, colour


def photo(window, border, sprites=(), foreground=None, standard="pal"):
    """the whole photograph with normal borders: the border colour round the
    window, then the sprites (sprite 0 in front of the others). sprites:
    (bits, X, Y, colour, wide, tall[, behind]), in the chip's coordinates; a
    sprite's top row is on the line after its Y; colour is one number, or
    one a pixel for a multicolour sprite (chapter 15). A sprite marked behind is
    hidden where the window's foreground is (chapter 10); the chip first
    picks the front sprite, then asks whether that one is behind. The border
    is in front of every sprite (chapter 14): a sprite shows only inside the
    window, 40 columns by 25 rows"""
    w, h, x0, y0 = M.GEOMETRY[standard, "normal"]
    out = np.full((h, w), border, np.uint8)
    out[y0:y0 + 200, x0:x0 + 320] = window
    first, colour = _sprite_layer(sprites, w, h, x0, y0)
    inside = np.zeros((h, w), bool)
    inside[y0:y0 + 200, x0:x0 + 320] = True
    show = (first >= 0) & inside
    if foreground is not None:
        fg = np.zeros((h, w), bool)
        fg[y0:y0 + 200, x0:x0 + 320] = foreground
        behind = np.array([len(s) > 6 and bool(s[6]) for s in sprites] + [False])
        show &= ~(behind[first] & fg)
    out[show] = colour[show]
    return out


def multicolour(bits, own, mc0, mc1):
    """a sprite's bits read in pairs (chapter 15): each pair two pixels wide,
    00 transparent, 01 $D025, 10 its own colour, 11 $D026 -> (the pixels it
    draws, their colours)"""
    pairs = (bits[:, 0::2].astype(int) * 2 + bits[:, 1::2]).repeat(2, axis=1)
    return pairs != 0, np.array([0, mc0, own, mc1], np.uint8)[pairs]


def sprites_of(v, vic):
    """the sprites the registers turn on, for photo(): from the pointers in
    the bank's view v and the VIC-II's 64 registers, $D000-$D03F; a sprite
    whose bit in $D01C is set is multicolour, with $D025 and $D026"""
    out = []
    for n in range(8):
        if vic[0x15] >> n & 1:
            bits, _block = sprite(v, vic[0x18], n)
            colour = vic[0x27 + n] & 15
            if vic[0x1C] >> n & 1:
                bits, colour = multicolour(bits, colour, vic[0x25] & 15, vic[0x26] & 15)
            out.append((bits, vic[2 * n] + 256 * (vic[0x10] >> n & 1), vic[2 * n + 1],
                        colour, vic[0x1D] >> n & 1, vic[0x17] >> n & 1,
                        vic[0x1B] >> n & 1))
        else:
            out.append((np.zeros((21, 24), bool), 0, 0, 0, 0, 0, 0))
    return out


def collisions(sprites, foreground):
    """$D01F as the model sees it: bit n for sprite n if any of its pixels
    lies on a pixel of the window's foreground"""
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    fg = np.zeros((h, w), bool)
    fg[y0:y0 + 200, x0:x0 + 320] = foreground
    out = 0
    for n, s in enumerate(sprites):
        first, _c = _sprite_layer([s], w, h, x0, y0)
        if ((first >= 0) & fg).any():
            out |= 1 << n
    return out


def display(v, colram, ctrl1, ctrl2, d018, colours, font_view=None):
    """any of the eight combinations of ECM, BMM and MCM, in the window:
    (200 x 320 colour numbers, 200 x 320 foreground). colours: $D021-$D024.
    Text: the glyph of each code from the set; bitmap: bytes 8n to 8n + 7.
    ECM sets bits 9 and 10 of each graphics address to 0, so a text cell
    shows glyph code AND $3F, and a bitmap cell n the bytes of cell n AND
    $33F. Multicolour takes the bits in pairs, two pixels wide; in text only
    in the cells whose Color RAM has bit 3 set. The foreground, which hides
    the sprites behind it and collides with them, is every bit at 1 of a
    hires cell and the pairs 10 and 11 of a multicolour one. With ECM and
    BMM or MCM the mode is invalid: everything black, foreground and all"""
    ecm, bmm, mcm = bool(ctrl1 & 0x40), bool(ctrl1 & 0x20), bool(ctrl2 & 0x10)
    mem = np.frombuffer(v, np.uint8)
    font = np.frombuffer(font_view or v, np.uint8)
    sb = screen_base(d018)
    codes = mem[sb:sb + 1000].astype(int)
    col = np.frombuffer(bytes(colram[:1000]), np.uint8).astype(int) & 15
    n = np.arange(1000)
    eight = np.arange(8)[None, :]
    if bmm:
        cell = n & (0x33F if ecm else 0x3FF)
        rows = mem[bitmap_base(d018) + 8 * cell[:, None] + eight]
    else:
        rows = font[char_base(d018) + 8 * (codes & (0x3F if ecm else 0xFF))[:, None] + eight]
    bits = np.unpackbits(rows.reshape(-1)).reshape(1000, 8, 8).astype(int)
    pairs = (bits[:, :, 0::2] * 2 + bits[:, :, 1::2]).repeat(2, axis=2)
    bg = [c & 15 for c in colours]
    k = lambda a: a[:, None, None]                    # noqa: E731
    if not bmm and not mcm:
        back = np.array(bg)[codes >> 6] if ecm else np.full(1000, bg[0])
        colour, fg = np.where(bits, k(col), k(back)), bits.astype(bool)
    elif not bmm:
        mc = k((col & 8) != 0)
        four = np.stack([np.full(1000, bg[0]), np.full(1000, bg[1]), np.full(1000, bg[2]),
                         col & 7], axis=1)
        colour = np.where(mc, np.take_along_axis(four[:, None, :].repeat(8, 1), pairs, 2),
                          np.where(bits, k(col & 7), bg[0]))
        fg = np.where(mc, pairs >= 2, bits.astype(bool))
    elif not mcm:
        colour, fg = np.where(bits, k(codes >> 4), k(codes & 15)), bits.astype(bool)
    else:
        four = np.stack([np.full(1000, bg[0]), codes >> 4, codes & 15, col], axis=1)
        colour = np.take_along_axis(four[:, None, :].repeat(8, 1), pairs, 2)
        fg = pairs >= 2
    if ecm and (bmm or mcm):
        colour = np.zeros_like(colour)
    return _cells(colour.astype(np.uint8)), _cells(fg)


def shot(png):
    """a photograph as colour numbers, rows of columns"""
    idx, w, h = grey.indices(png)
    return np.array(idx, np.uint8).reshape(h, w)


def window_of(a):
    """the 320 x 200 window of a whole photograph"""
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    return a[y0:y0 + 200, x0:x0 + 320]


def wrong(a, b):
    """how many pixels differ"""
    return int((a != b).sum())
