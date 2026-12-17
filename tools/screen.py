"""screen.py -- reading a photograph of the C64's text screen.

A program with numbers to report prints them on the screen, and VICE
photographs the screen when it stops. To read the numbers back, the program
also prints a key: on its first row, every character it uses, in an order
this module knows. The module cuts the 320 x 200 window into 25 rows of 40
cells of 8 x 8 pixels, learns each character of the key from the photograph
itself, and reads every other cell by finding the identical cell in the key.
VICE draws a character the same way every time, pixel for pixel, so a cell
either matches a character of the key exactly or is not read at all: it
comes back as '?', never as a guess.

    import screen
    rows = screen.read("shots/cycles_none.png")
"""
import numpy as np
from PIL import Image
import meas as M

KEY = "0123456789ABCDEF "                  # row 0: the hexadecimal digits, then a space


def cells(png):
    """the window as 25 x 40 cells of 8 x 8 booleans: True where the pixel is
    not the background colour (the commonest colour of the window)"""
    im = np.asarray(Image.open(png).convert("RGB")).astype(int)
    assert im.shape[:2] in ((M.SHOT_H, M.SHOT_W), (M.SHOT_H_NTSC, M.SHOT_W)), im.shape
    y0 = M.WINDOW_Y0 if im.shape[0] == M.SHOT_H else M.WINDOW_Y0_NTSC   # PAL or NTSC
    win = im[y0: y0 + M.WINDOW_H, M.WINDOW_X0: M.WINDOW_X0 + M.WINDOW_W]
    colours, counts = np.unique(win.reshape(-1, 3), axis=0, return_counts=True)
    ink = (win != colours[counts.argmax()]).any(axis=2)
    return ink.reshape(25, 8, 40, 8).transpose(0, 2, 1, 3)


def read(png, key=KEY, key_row=0):
    """the 25 rows of the screen as text, trailing spaces removed"""
    c = cells(png)
    glyph = {}
    for i, ch in enumerate(key):
        g = c[key_row, i].tobytes()
        assert g not in glyph, f"two characters of the key look the same: {ch}"
        glyph[g] = ch
    return ["".join(glyph.get(c[r, k].tobytes(), "?") for k in range(40)).rstrip()
            for r in range(25)]


if __name__ == "__main__":
    import sys
    for n, row in enumerate(read(sys.argv[1])):
        print(f"{n:2d} |{row}")
