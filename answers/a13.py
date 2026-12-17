"""The Workshop of chapter 13: the questions as printed, and the answers,
computed from ch13/meas13.json, gen13.py and the converter. Appendix H
prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch13"))
import gen13 as G               # noqa: E402
import mcconv as MC             # noqa: E402

FRAME = 19656                   # cycles in a PAL frame
CLOCK = 985248                  # cycles in a PAL second
NAME = MC.NAMES
RUN_BYTE, COPY_BYTE = 19, 32    # unrle's loops, counted from the listing: urrep, urcopy


def words(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

QUESTIONS = [
    "A Koala file loads at $6000. Where are its screen bytes, its Color RAM and its "
    "background, and why must two of them be copied before the picture can be seen?",
    "The converter averages every two pixels of a picture 320 across. How many pairs of "
    "sunset.png are two different colours, and what happens to an edge on an odd column?",
    "The converter tried all sixteen backgrounds for the dithered sunset. Why does red "
    "leave fewer cells over the limit than black, in a picture full of black?",
    "Pixel by pixel the flat picture is nearer to the input than the dithered one. Why "
    "does the book keep the dithered one?",
    "In the cell at row 5, column 16 the converter turned three dark grey pixels red. Why "
    "red, and what did the fix change?",
    "fade.prg turns blue black after one step and yellow after five. How would you "
    "make every colour reach black on the fifth step, and what tables would it take?",
    "show turns DEN on without waiting for the lower border. Why does the first frame "
    "of the picture still come out whole?",
    "unrle writes a byte of a run in 19 cycles and a byte copied as it is in 32. Where "
    "do the numbers come from, and why is the measured average between them?",
    "The flat sunset packs to 17 percent of its size, the dithered one to 69. Why?",
    "How long did the drive take to load SUNSET, and how long would the landscape have "
    "taken as a Koala file instead of packed?",
    "Which colour sets the number of steps of the fade, and which colours reach black "
    "after the first step?",
    "broken.prg was photographed in the middle of its load. How many bytes of the file "
    "had arrived, how many rows of cells is that, and why are its colours wrong?",
]


def answers(m):
    cv, sv, fx = m["converter"], m["sunset"], m["fixed"]
    cp, rl, fd, dk, br = m["compression"], m["rle"], m["fade"], m["disk"], m["broken"]
    ff = m["first_frames"]
    tried = cv["tried"]
    o = next(x for x in cv["over_list"] if x["row"] == 5 and x["column"] == 16)
    dist = {c: round(MC.APART[11, c] ** 0.5, 1) for c in (0, 2)}
    steps = {int(c): n for c, n in fd["steps_to_black"].items()}
    first = sorted(c for c, n in steps.items() if n == 1)
    longest = max(steps.values())
    assert len(o["own"]) == 4
    top = [c for c, n in steps.items() if n == longest]
    p = br["p"][0]
    l1 = dk["load1"]
    return [
        f"At ${G.KSCREEN:04X}, ${G.KCOLOUR:04X} and ${G.KBACK:04X}: the file is 8,000 "
        "bytes of bitmap, then 1,000 screen bytes, 1,000 of Color RAM and one byte of "
        "background. Color RAM is not memory the file can load into: it is at $D800 and "
        "nowhere else, so its 1,000 bytes must be copied there. The screen bytes must "
        "start on a multiple of 1,024 for $D018 to point at them; $7F40 is not one, so "
        "they go to $4400. The background goes to $D021.",
        f"{cv['pairs_unlike']:,} pairs of 32,000. An edge that falls between the two "
        "pixels of a pair becomes a wide pixel of the average of both colours, which is "
        "often neither: a bird's wing against the sky came out dark grey.",
        f"Only the crowded cells count, those with four colours or more: "
        f"{cv['crowded']} of them, and red is in {cv['crowded_holding']['2']}, black in "
        f"{cv['crowded_holding']['0']}. They are the cells of the horizon's glow and "
        f"of the sand's dither. With red, {tried['2'][0]} cells are over the limit, with "
        f"black {tried['0'][0]}. The background is the colour the crowded cells share, "
        "not the commonest colour of the picture.",
        f"Mean distance to the input, pixel by pixel: flat {cv['flat']['distance_final']}, "
        f"dithered {cv['dithered']['distance_final']}. Averaged over blocks of 4 × 4 wide "
        f"pixels, as the eye sees them from a little way off: flat "
        f"{cv['flat']['blocks']}, dithered {cv['dithered']['blocks']}. The dither is "
        "wrong pixel by pixel and right on average; the flat picture is right pixel by "
        "pixel and wrong in bands.",
        f"The cell had four colours of its own and kept "
        f"{words(NAME[k] for k in o['kept'])}. Dark grey is nearer to red "
        f"({dist[2]}) than to black ({dist[0]}) in RGB, and red was the background, "
        "always free. The fix turned the dark grey pixels black first: the bird keeps "
        "its wing and the cell has three colours of its own.",
        "Hold each colour back until its ramp has as many steps left as the fade: "
        f"at level k a colour that needs n steps is moved max(0, k − ({G.STEPS} − n)) "
        "steps. Each level is then a table of its own, sixteen entries for Color RAM "
        f"and the background and 256 for the screen bytes, {G.STEPS} of each, applied "
        "to the picture's own colours, which the Koala file still holds at $7F40 and "
        "$8328, not to the screen's, which have already moved.",
        f"The VIC-II reads DEN once a frame, in line $30. The store came in line "
        f"{sv['on_at'][1]} of frame {sv['on_at'][0]}, before line $30: that frame was "
        "the picture from top to bottom, as its photograph shows; after line $30 the "
        "whole frame would have been border, and the picture would have waited one more.",
        f"From the listing: a byte of a run is sta (dst),y 6, inc dst 5, bne 3, dex 2, "
        f"bne 3: {RUN_BYTE}. A byte copied adds lda (src),y 5, inc src 5 and bne 3: "
        f"{COPY_BYTE}. Every block also reads its control byte. The fixed sunset has "
        f"{cp['sunset_fixed']['run_bytes']:,} bytes in runs and "
        f"{cp['sunset_fixed']['copy_bytes']:,} copied: {rl['per_byte']} cycles a byte.",
        f"A run needs three equal bytes in a row. The flat picture has bands of one "
        f"colour, rows of equal bytes in the bitmap: {cp['flat']['run_bytes']:,} of its "
        f"10,001 bytes are in runs. The dither changes the byte every line of a cell: "
        f"{cp['sunset_fixed']['run_bytes']:,}.",
        f"{l1['seconds']} seconds for {l1['blocks']} blocks, {l1['bytes_per_second']} "
        f"bytes a second. The landscape packed is {dk['load2']['blocks']} blocks: "
        f"{dk['load2']['seconds']} seconds and {dk['unpack']['seconds']} to unpack; as "
        f"a Koala file it would be {dk['landscape_unpacked_blocks']} blocks, about "
        f"{dk['landscape_unpacked_estimate']} seconds.",
        f"{' and '.join(NAME[c] for c in top).capitalize()}: {longest} steps, down the "
        f"warm ramp. After one step "
        f"{words(NAME[c] for c in first)} are black: the sky's blue is gone at once.",
        f"{p:,} bytes: {p // 320} rows of cells and {p % 320} bytes of the next. The "
        "bitmap is right; the screen bytes are still those at $4400 from before, and "
        f"Color RAM is {br['colour_ram'][0]}, light blue, as BASIC left it: the colours "
        "are copied only after the load.",
    ]
