"""meas.py -- the numbers of the capture chain, measured once on day 0 and
kept in one place. Every measuring script imports them from here.

Measured by day0/meas_day0.py (day0/meas_day0.json)."""

# the machine
CLOCK_PAL = 985248              # cycles per second, PAL C64
CLOCK_NTSC = 1022727            # cycles per second, NTSC C64
LINES_PAL, CYCLES_PER_LINE_PAL = 312, 63
LINES_NTSC, CYCLES_PER_LINE_NTSC = 263, 65
FRAME_PAL = LINES_PAL * CYCLES_PER_LINE_PAL          # 19656 cycles
FRAME_NTSC = LINES_NTSC * CYCLES_PER_LINE_NTSC       # 17095 cycles

# the photograph (VICE 3.10, -exitscreenshot), normal borders
SHOT_W, SHOT_H = 384, 272       # 1 pixel = 1 C64 pixel, 1 row = 1 raster line
WINDOW_X0, WINDOW_Y0 = 32, 35   # the top-left pixel of the 320 x 200 window
WINDOW_W, WINDOW_H = 320, 200
SHOT_H_NTSC = 247               # on an NTSC machine
WINDOW_Y0_NTSC = 23
FIRST_LINE_PAL = 16             # raster line of row 0, normal borders
FIRST_LINE_NTSC = 28
# debug borders: the whole frame
DEBUG_PAL = (504, 312, 136, 51)     # width, height, window x0, window y0
DEBUG_NTSC = (520, 263, 136, 31)
DEBUG_FIRST_LINE_PAL, DEBUG_FIRST_LINE_NTSC = 0, 20

# the palette: VICE's pepto-pal.vpl, colour controls at 1000
PALETTE = ["000000", "FFFFFF", "68372B", "70A4B2", "6F3D86", "588D43", "352879",
           "B8C76F", "6F4F25", "433900", "9A6759", "444444", "6C6C6C", "9AD284",
           "6C5EB5", "959595"]


def window_pixel(x, y):
    """C64 pixel (x, y) of the display window -> pixel of the capture"""
    return WINDOW_X0 + x, WINDOW_Y0 + y


# every photograph, by standard and border mode: its width and height, and
# where the window's top-left pixel is (day 0, measured again in chapter 3)
GEOMETRY = {("pal", "normal"): (384, 272, 32, 35), ("pal", "full"): (408, 293, 48, 43),
            ("pal", "debug"): (504, 312, 136, 51), ("ntsc", "normal"): (384, 247, 32, 23),
            ("ntsc", "full"): (424, 253, 56, 29), ("ntsc", "debug"): (520, 263, 136, 31)}
WINDOW_X, WINDOW_LINE = 24, 51      # the window's top-left pixel: sprite X 24, line 51


def chip_xy(col, row, standard="pal", borders="normal"):
    """a pixel of a photograph -> the chip's own coordinates: the X a sprite
    needs to put its left pixel in that column, and the raster line of that
    row. A sprite's top row is on the line after its Y (chapter 3, where.prg).
    An NTSC debug photograph starts at line 20 and holds the end of one frame
    and the start of the next: hence the modulo."""
    w, h, x0, y0 = GEOMETRY[standard, borders]
    lines = LINES_PAL if standard == "pal" else LINES_NTSC
    return col - x0 + WINDOW_X, (row - y0 + WINDOW_LINE) % lines

# the same sixteen colours on a monochrome monitor: VICE's own model of the
# 6569 (-VICIIintpal) with the saturation at 0. Measured in chapter 7
# (ch07/meas07.py, the photographs bars_int_pal_grey and the five others);
# tools/grey.py prints the book's photographs with them.
GREY = [0x00, 0xFF, 0x4E, 0xA4, 0x5D, 0x80, 0x3D, 0xC3,
        0x5D, 0x3D, 0x80, 0x4E, 0x76, 0xC3, 0x76, 0xA4]
