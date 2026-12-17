"""The Workshop of chapter 15: the questions as printed, and the answers,
computed from ch15/meas15.json and gen15.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch15"))
import gen15 as G               # noqa: E402

NAME = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow", "orange",
        "brown", "light red", "dark grey", "grey", "light green", "light blue", "light grey"]
ROW = 8                         # question 1: the fish's row 8


QUESTIONS = [
    f"Row {ROW} of the fish is drawn as {{row}}. Which three bytes hold it?",
    "mcview.prg shows the fish's block twice, read in pairs and read in bits. How many "
    "pixels does each reading draw, and why are they not the same?",
    "The eighth fish of flock.prg is white, and its belly has gone. Why?",
    "How many stores give all eight fish a red outline, and to which register?",
    "The fish's first row of pixels is its row 4. Expanded both ways, at which X and "
    "on which line does it start, and how many pixels does the fish cover?",
    "Eight sprites expanded in X cost what eight plain ones do; expanded in Y they "
    "cost twice as much. Why the difference?",
    "In order.prg, how would you show disc 7 in front of disc 0, without changing "
    "their places on the screen?",
    "The planet of big.prg, in four sprites and in one expanded: which costs the "
    "processor more, and by about how much?",
    "A pixel with a colour other than $D021's can still count as background, and a "
    "sprite behind the picture shows over it. In which modes, and which pixels?",
    "In prio_text.prg sprite 1 is in front of the picture, yet the stripes show "
    "through it in the shape of the disc. Why? What would change if the disc were "
    "sprite 2 and the block sprite 1?",
    "In layers.prg the outline is sprite 0 and the body sprite 1. What would the "
    "figure lose if they were the other way round?",
    "The painter of broken.prg wants to keep the bricks red. Which pairs may draw "
    "them, so that the pillar hides the figure, and where does the red go?",
]


def questions(m):
    """the questions with the fish's row filled in"""
    q = list(QUESTIONS)
    q[0] = q[0].format(row=m["mcview"]["rows"][1])
    return q


def answers(m):
    mv, fl, ex, co, bg, ly, rm = (m[k] for k in ("mcview", "flock", "expand", "cost", "big",
                                                "layers", "room"))
    pt = m["prio_text"]
    row = mv["first_rows"][1]
    took = dict(zip(co["phases"], co["took"]))
    both = ex["sprites"][3]
    each = took["hires"] / 8
    each_tall = took["tall"] / 8
    pc = mv["pairs"]
    return [
        f"${row[0]:02X} ${row[1]:02X} ${row[2]:02X}: four pairs a byte, the leftmost in "
        "bits 7-6, and `.`, `a`, `#` and `b` are 00, 01, 10, 11.",
        f"In pairs {mv['pixels_pairs']}: {252 - pc[0]} pairs of the 252 are not 00, and "
        f"each is two pixels wide. In bits {mv['pixels_bits']}, one a bit at 1. A pair "
        "01 or 10 has one bit at 1 and draws two pixels; 11 has two and draws two; 00 "
        "draws none.",
        f"Its belly is the pair 11, $D026, white ({fl['mc1']}); its body is 10, its own "
        f"colour, white too. The two are one colour, {fl['own_pixels'][7]} pixels "
        f"against {fl['own_pixels'][0]} for the body alone of any other fish, and the "
        "line between them is gone. The other seven keep it.",
        "One: 2 into $D025. The outline is the pair 01 in every fish, and $D025 is the "
        "same register for all eight.",
        f"At X {both['left']}, the sprite's own X, and on line {both['top_line']}: the "
        f"sprite starts on line Y + 1 = {both['y'] + 1} as before, and its four empty rows "
        f"take eight lines, not four ({ex['sprites'][0]['top_line']} for the fish as "
        f"drawn). It covers {both['pixels']} pixels, four times "
        f"{ex['sprites'][0]['pixels']}, in a box {both['box'][0]} × {both['box'][1]}.",
        "X expansion only makes the chip shift the sprite's bits out at half the rate: "
        "the bytes read are the same 63, three a line for 21 lines. Y expansion makes "
        "it read each row on two lines in turn, so its DMA lasts 42 lines: "
        f"{took['tall']} cycles a frame for the eight, against {took['hires']}.",
        "You cannot: the order is fixed, the lower number in front. Swap the sprites "
        "instead: give sprite 0 disc 7's place and colour, and sprite 7 disc 0's.",
        f"The four sprites, about twice: four of 21 lines, about {4 * each:.0f} cycles a "
        f"frame by cost.prg's numbers ({each:.0f} a sprite), against one of 42 lines, "
        f"about {each_tall:.0f}. The expanded planet is cheaper and coarser: the two "
        f"differ in {bg['differ']} pixels.",
        "In four of the five. Multicolour text and multicolour bitmap: the pair 01, in "
        "$D022 or in the screen's high nibble. Hires bitmap: every 0 bit, in the "
        "screen's low nibble. ECM: every 0 bit on $D022, $D023 or $D024. Only standard "
        "text has one background colour. The chip goes by the bits, never by the "
        "colour.",
        f"The chip first picks the front sprite at a pixel, the disc, sprite 0, then asks "
        f"whether that sprite is behind the picture. It is, so where the disc lies on "
        f"foreground, {pt['hole']['disc_on_foreground']} pixels, the stripes show, though "
        "sprite 1 is in front. With the disc as sprite 2 the block would win every "
        "pixel they share: no hole, and no disc either.",
        f"The eyes and the mouth: {ly['outline_on_body']} pixels of the outline lie on "
        "the body, and with the body in front they would be hidden. The outline's edge, "
        "outside the body, would stay.",
        "Only 10 and 11 hide a sprite: the bricks in 11, the cell's own colour, red being "
        "2 and so allowed in Color RAM (0-7), or in 10 with red in $D023. pillar.prg "
        f"does the first, and hides all {rm['pillar']['figure_in_pillar']} of the "
        "figure's pixels that lie on the pillar.",
    ]
