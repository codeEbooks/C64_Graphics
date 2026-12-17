#!/usr/bin/env python3
"""capC.py -- looks.prg run on VICE's C64s, and every picture it shows
compared with what tools/vicmem.py says the chip must draw.

    python3 capC.py [MACHINE...]

The machines are tools/vicecap.py's: pal (6569), palold (6569R1), palnew
(8565), ntsc (6567R8), ntscold (6567R56A), ntscnew (8562) and paln (6572).
tools/perform.py stops the machine at `pass`, 1,024 times: the four banks,
and in each the 128 values of $D018 in text mode and the 128 in bitmap mode.
At the first stop it saves the 64 KB of RAM and the Color RAM through the
binary monitor (the program writes no RAM after that; at the last stop the
RAM is saved again and must be the same). At every stop it reads $D018,
$D011 and $DD00, and asks the monitor for the picture VICE has drawn (Display
Get): the whole frame, as colour numbers, of which the 320 x 200 window is
kept, found where the frame is not the border's colour. The frame is the
one before the stop, drawn whole with the value.

Each window is compared with vicmem's picture for every value of $D018 in
the same mode, from the RAM saved and the bank that $DD00 chose: the values
whose picture is the window, pixel for pixel, are the ones that fit. And
with vicmem's picture of the program's own value without the character
ROM, which banks 0 and 2 show at $1000-$1FFF: how many pixels that model
gets wrong. Only the counts go to shots/looks.json (1,024 pictures of
random bytes would not fit in the repository); the RAM's SHA-256 with them.
"""
import hashlib
import json
import os
import re
import struct
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import perform as P             # noqa: E402
import vicecap as V             # noqa: E402
import vicmem as VM             # noqa: E402
import genC as G                # noqa: E402

SHOTS = os.path.join(HERE, "shots")
MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
FRAMES = 4400                   # autostart after 20 s, the fill, 1,024 values
DISPLAY_GET = 0x84
VALUES = 256                    # X: 0-127 text, 128-255 bitmap
PASSES = 4 * VALUES
CTRL2 = 0xC8                    # $D016 as the KERNAL leaves it: no multicolour


def labels():
    out = {}
    for line in open(os.path.join(HERE, "looks.lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def value(x):
    """what the program writes for X: ($D011, $D018)"""
    return (G.BITMAP if x & 0x80 else G.TEXT), (x << 1) & 0xFE


def display(m):
    """the frame VICE has drawn, as rows of colour numbers. VICE 3.10 sends
    the buffer four bytes short (its response's length leaves out the four
    bytes of the buffer's own length, which it writes in front of it): the
    last four pixels of the frame, far below the window, are left at 0"""
    body = m.request(DISPLAY_GET, bytes([1, 0]))
    info = struct.unpack("<I", body[:4])[0]
    dw, dh, _ox, _oy, _iw, _ih, bpp = struct.unpack("<HHHHHHB", body[4:4 + info])
    assert bpp == 8
    data = body[4 + info + 4:]
    frame = np.zeros(dw * dh, np.uint8)
    frame[:len(data)] = np.frombuffer(data, np.uint8)
    return frame.reshape(dh, dw)


def window(frame):
    """the window: inside the border, where the frame is not the border's
    colour (the ink and the background are white and black, the border light
    grey; around the border VICE leaves what it does not draw black). The
    monitor's own offsets put it one row low"""
    border = frame == G.BORDER_COLOUR
    br, bc = np.nonzero(border.any(axis=1))[0], np.nonzero(border.any(axis=0))[0]
    box = frame[br[0]:br[-1] + 1, bc[0]:bc[-1] + 1]
    inside = box != G.BORDER_COLOUR
    rows, cols = np.nonzero(inside.any(axis=1))[0], np.nonzero(inside.any(axis=0))[0]
    y0, x0 = int(rows[0] + br[0]), int(cols[0] + bc[0])
    assert (rows[-1] - rows[0] + 1, cols[-1] - cols[0] + 1) == (200, 320), \
        (rows[[0, -1]], cols[[0, -1]])
    return frame[y0:y0 + 200, x0:x0 + 320], (x0, y0)


def ram64(m):
    """the 64 KB of RAM, in two halves: one request's length is 16 bits"""
    out = bytes(m.mem(0, 0x7FFF)) + bytes(m.mem(0x8000, 0xFFFF))
    assert len(out) == 0x10000
    return out


def models(ram, colram, bank, char_rom=True):
    """vicmem's window for every X, in this bank"""
    v = VM.view(ram, bank, char_rom)
    out = []
    for x in range(VALUES):
        ctrl1, d018 = value(x)
        out.append(VM.display(v, colram, ctrl1, CTRL2, d018, [0, 0, 0, 0])[0])
    return np.stack(out)


def run(machine):
    at = labels()["pass"]
    state = dict(ram=None, colram=None, models={}, passes=[], ram_after=None)

    def act(n, m):
        if n == 0:
            state["ram"] = ram64(m)
            state["colram"] = bytes(b & 15 for b in m.mem(0xD800, 0xDBE7, "io"))
        d018, ctrl1 = m.mem(0xD018, 0xD018, "io")[0], m.mem(0xD011, 0xD011, "io")[0]
        bank = VM.bank_of(m.mem(0xDD00, 0xDD00, "io")[0])
        x = n % VALUES
        want1, want18 = value(x)
        assert n // VALUES == bank, (n, bank)
        assert d018 == want18 | 1 and ctrl1 & 0x7F == want1 & 0x7F, (n, d018, ctrl1)
        if bank not in state["models"]:
            state["models"][bank] = models(state["ram"], state["colram"], bank)
        win, at = window(display(m))
        state.setdefault("at", at)
        assert at == state["at"], (n, at)
        mods = state["models"][bank]
        half = range(0, 128) if x < 128 else range(128, 256)
        fits = [k for k in half if np.array_equal(mods[k], win)]
        rom_off = models_one(state["ram"], state["colram"], bank, x)
        state["passes"].append([int((mods[x] != win).sum()), fits,
                                int((rom_off != win).sum())])
        if n == PASSES - 1:
            state["ram_after"] = ram64(m)
    tmp = tempfile.mkdtemp(prefix="capC-")
    png = os.path.join(tmp, f"looks_{machine}.png")
    P.run(os.path.join(HERE, "looks.prg"), png, FRAMES, at, act, standard=machine)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    assert len(state["passes"]) == PASSES, (machine, len(state["passes"]))
    assert state["ram_after"] == state["ram"], "the RAM changed"
    return dict(model=V.MODEL[machine], ram=hashlib.sha256(state["ram"]).hexdigest(),
                colram=sorted(set(state["colram"])), window=state["at"],
                passes=state["passes"])


def models_one(ram, colram, bank, x):
    """vicmem's window for X without the character ROM"""
    ctrl1, d018 = value(x)
    return VM.display(VM.view(ram, bank, False), colram, ctrl1, CTRL2, d018, [0, 0, 0, 0])[0]


def main(argv):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, "looks.json")
    res = json.load(open(path)) if os.path.exists(path) and argv else {}
    for machine in argv or MACHINES:
        res[machine] = run(machine)
        p = res[machine]["passes"]
        print(machine, sum(1 for w, _f, _r in p if w), "wrong",
              sum(1 for _w, f, _r in p if len(f) == 1), "unique")
    with open(path, "w") as fh:
        json.dump({k: res[k] for k in MACHINES if k in res}, fh, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1:])
