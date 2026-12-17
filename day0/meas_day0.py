#!/usr/bin/env python3
"""meas_day0.py -- the geometry of a VICE photograph, measured once.

For each border mode and each standard: the size of the photograph, where
the white 320 x 200 window of ruler.prg falls, and which raster line each
row of the photograph is, from the border stripes of lines.prg."""
import json, sys
import numpy as np
from PIL import Image

def rgb(png):
    return np.asarray(Image.open(png).convert("RGB")).astype(int)

def window(png):
    a = rgb(png)
    white = (a == a[a.shape[0] // 2, a.shape[1] // 2]).all(axis=2)
    ys, xs = np.where(white)
    return dict(w=a.shape[1], h=a.shape[0], x0=int(xs.min()), y0=int(ys.min()),
                x1=int(xs.max()), y1=int(ys.max()))

def palette(png, y=60):
    """the colour of the cell of every column 0-15, read in the window"""
    a = rgb(png)
    return ["%02X%02X%02X" % tuple(a[y, 32 + 8 * c + 4]) for c in range(16)]

def lines(png, pal, win_y0, top_line):
    """row -> raster line: the border's colour at the right edge is line AND 15;
    the window's first row is raster line `top_line`"""
    a = rgb(png)
    idx = {v: i for i, v in enumerate(pal)}
    rows = []
    for r in range(a.shape[0]):
        rows.append(idx.get("%02X%02X%02X" % tuple(a[r, -2]), -1))
    # the line of row r is top_line + (r - win_y0) if the stripes agree
    agree = sum(1 for r, v in enumerate(rows) if v == (top_line + r - win_y0) % 16)
    return rows, agree

out = {}
pal = palette("shots/palette.png")
out["palette_pepto_pal"] = pal
for std in ("", "_ntsc"):
    for b in ("normal", "full", "debug"):
        w = window(f"shots/ruler_{b}{std}.png")
        rows, agree = lines(f"shots/lines_{b}{std}.png", pal, w["y0"], 51)
        w["first_line"] = 51 - w["y0"]
        w["rows_agreeing"] = f"{agree} of {len(rows)}"
        out[f"{b}{std or '_pal'}"] = w
json.dump(out, open("meas_day0.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
