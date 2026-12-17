"""The Workshop of chapter 10: the questions as printed, and the answers,
computed from ch10/meas10.json, gen10.py and tools/glyphs.py. Appendix H
prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch10"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen10 as G               # noqa: E402
import glyphs as GL             # noqa: E402

KEY = """shared 0 9 12
glyph $53 key colour 7
.##.
#..#
#..#
.##.
.#..
.##.
.#..
.##.
"""

QUESTIONS = [
    "In multicolour mode a cell's Color RAM holds 13. What kind of cell is it, and what "
    "do its four pairs show with the room's shared colours?",
    "A line of hires text on a multicolour screen should be light blue, colour 14. "
    "Can it be?",
    "Draw a key as a multicolour glyph for glyphs.py, in colour 7, and give its eight "
    "bytes.",
    "How many bytes do mctiles.txt's glyphs take, and at which addresses of a set at "
    "$3000 do they go?",
    "Why did mcroom.asm need no new tile routine, and how long did its draw take "
    "against chapter 9's room?",
    "A sprite behind the picture crosses one cell of grass. Through how many of the "
    "glyph's 64 pixels is it seen, and which of them set its bit in $D01F?",
    "In extended background mode, which code shows the letter C on $D023's "
    "background?",
    "How many glyphs can an ECM screen show, and what does set 2 give it?",
    "How long did menu.prg take to move the bar, and how many bytes of Color RAM did "
    "it write?",
    "Which of the five inv programs ran the loop fastest, and why?",
    "In inv_ecm_mcm.prg, which sprites touched the foreground, and why not the "
    "third?",
    "In which lines and cycles does hide.prg switch the mode, and why there?",
]


def answers(m):
    _s, _f, key = GL.parse_mc_text(KEY, "key")
    kb = GL.to_bytes(key)
    sh = m["cells"]["shared"]
    rt, room, menu, inv, hide = m["round_trip"], m["mcroom"], m["menu"], m["invalid"], m["hide"]
    first = G.SET + 8 * rt["first"]
    fastest = min(G.INV_MODES, key=lambda j: inv[j]["cycles"])
    on = inv["inv_text"]["cycles"]
    hits = inv["inv_ecm_mcm"]["hits"]
    touched = [n for n in range(3) if hits >> n & 1]
    grass = m["behind"]["glyphs"]["grass"]
    p = grass["pairs"]
    assert p[2] == 0                # the grass has no grey
    out = [
        f"A multicolour cell, since 13 has bit 3 set: 00 shows {sh[0]} ($D021), 01 "
        f"{sh[1]} ($D022), 10 {sh[2]} ($D023), and 11 shows 5, green: 13 − 8.",
        "No. 14 has bit 3 set, so the cells turn multicolour; a hires cell has only "
        "colours 0-7. The nearest is 6, blue, or a shared colour in a multicolour "
        "glyph drawn for it.",
        "For example " + " / ".join(f"`{r}`" for r in KEY.split("\n")[2:10]) + ", under the lines "
        "`shared 0 9 12` and `glyph $53 key colour 7`: the bytes "
        + ", ".join(f"${b:02X}" for b in kb) + ".",
        f"{rt['glyphs']} glyphs, {rt['bytes']} bytes, codes ${rt['first']:02X}-"
        f"${rt['first'] + rt['glyphs'] - 1:02X}: ${first:04X}-${first + rt['bytes'] - 1:04X}.",
        "The glyphs keep chapter 9's codes, so its tiles, map and routine serve as "
        "they are; only the glyphs and the colour tables changed. "
        f"{room['mcroom']['cycles']:,} cycles, against {room['ch09_room_cycles']:,}: "
        "the same code, with the bad lines falling elsewhere.",
        f"{grass['background']}: {p[0]} pixels of pair 00 and {p[1]} of pair 01, the "
        f"brown. The {p[3]} pixels in its own colour, {grass['colour']}, green, "
        "pair 11, hide it and set its bit; the grass has no pair 10.",
        "C is code 3; background 2 is bits 7-6 = 10: $80 + 3 = $83.",
        "64: the code's low six bits. Set 2's first 64 are @, the lower-case "
        "letters, signs and digits, so capitals are out of reach.",
        f"{menu['cycles']:,} cycles, for {menu['codes_rewritten']} codes; no byte of "
        "Color RAM.",
        f"{fastest}.prg, {inv[fastest]['cycles']:,} cycles against {on:,}: with DEN "
        "at 0 there are no bad lines. The three invalid modes cost what the text mode "
        f"costs; the {inv[fastest]['stolen']} cycles left are the sprites' DMA.",
        f"Sprites {' and '.join(map(str, touched))}: $D01F = %{hits:08b}. The third "
        "lies on reversed spaces, $A0, and with ECM the VIC-II fetches the glyph of "
        "$A0 AND $3F = $20, a space: nothing to touch.",
        f"Line {hide['blank']['lines'][0]}, cycle {hide['blank']['cycles'][0]}, and "
        f"line {hide['show']['lines'][0]}, cycle {hide['show']['cycles'][0]}: in the "
        "left border, before the window starts, on the empty last line of rows 9 and "
        "14, so no pixel of text is cut in two.",
    ]
    return [f"{k}. {a}" for k, a in enumerate(out, start=1)]
