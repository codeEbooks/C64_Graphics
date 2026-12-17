"""The Workshop of chapter 9: the questions as printed, and the answers,
computed from ch09/meas09.json, gen09.py, tools/glyphs.py and the character
ROM read from VICE's installation. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch09"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen09 as G               # noqa: E402
import glyphs as GL             # noqa: E402

ARROW = """glyph $5c arrow
....#...
....##..
#######.
########
#######.
....##..
....#...
........
"""

QUESTIONS = [
    "The letter A is code 1 of set 1. Where are its eight bytes in the ROM, and where "
    "in a copy of the set at $3000?",
    "Which value of $D018 shows the screen at $0400 with the characters at $2800?",
    "How many cycles a byte did copyrom and copyfast take, and where do copyrom's "
    "extra cycles go?",
    "Draw an arrow pointing right as a glyph for glyphs.py, and give its eight bytes.",
    "Which codes does tiles.txt fill, how long is tiles.bin, and at which addresses of "
    "a set at $3000 do its bytes go?",
    "How many bytes does the room take as cells, as tiles and as blocks of tiles, map "
    "and tables together?",
    "How many 2 × 2 tiles fit in 40 × 24 cells, and how many 4 × 4 blocks?",
    "When anim.prg changes the waterfall's eight bytes, how many cells change, and how "
    "many bytes of the screen does it write?",
    "anim.prg's step took at most how many raster lines, and what part of a frame?",
    "Which shift costs ball a the most, and how many cycles does b's table save there?",
    "How many bytes would b's table take for eight different balls of 8 × 8, and for "
    "one ball 16 pixels wide?",
    "broken.prg was interrupted after how many bytes, and why did the copy never go "
    "on?",
]


def answers(m):
    first, arrow = GL.parse_text(ARROW, "arrow")
    ab = GL.to_bytes(arrow)
    cp = m["copy"]
    per1 = cp["copy1"]["cycles"] / 2048
    per2 = cp["copy2"]["cycles"] / 2048
    mem = m["rooms"]["memory"]
    an, mv, br = m["anim"], m["mover"], m["broken"]
    worst = max(mv["a_by_shift"], key=lambda s: max(mv["a_by_shift"][s]))
    a_max = max(mv["a_by_shift"][worst])
    t0 = G.SET + 8 * G.TILES_FIRST
    n = len(G.TILES_GLYPHS)
    d018 = 0x10 | (0x2800 // 0x800) << 1
    return [
        "1. Code × 8 from the start of the set: $D008-$D00F in the ROM, $3008-$300F in "
        "the copy.",
        f"2. ${d018:02X}: the screen's kilobyte, 1, in bits 4-7, and $2800 / $800 = 5 in "
        "bits 1-3.",
        f"3. copyrom {per1:.1f} cycles a byte, copyfast {per2:.1f}. copyrom's loop is "
        "LDA (zp),Y 5, STA (zp),Y 6, INY 2, BNE 3: 16 cycles; copyfast's is LDA abs,X 4 "
        "and STA abs,X 5, with INX and BNE shared by eight bytes. The rest is the bad "
        f"lines: {cp['copy1']['stolen']:,} and {cp['copy2']['stolen']:,} cycles.",
        "4. For example " + " / ".join(f"`{r}`" for r in ARROW.split("\n")[1:9]) + ", under a line "
        "`glyph $5C arrow`: the bytes " + ", ".join(f"${b:02X}" for b in ab) + ".",
        f"5. ${G.TILES_FIRST:02X}-${G.TILES_FIRST + n - 1:02X}, {n} codes; {8 * n} "
        f"bytes; ${t0:04X}-${t0 + 8 * n - 1:04X}.",
        f"6. As cells {mem['cells']['total']:,} bytes (960 codes and 960 colours); as "
        f"tiles {mem['tiles']['total']}; as blocks of tiles {mem['blocks_of_tiles']['total']}.",
        "7. 20 × 12 = 240 tiles; 10 × 6 = 60 blocks.",
        f"8. {an['cells']['fall']} cells change; it writes no byte of the screen, only "
        "the eight of the glyph.",
        f"9. {an['step']['max']} cycles: {an['step']['max'] / 63:.1f} lines, "
        f"{100 * an['step']['max'] / 19656:.1f}% of the frame.",
        f"10. Shift {worst}: {a_max:,} cycles, against at most {mv['b']['max']} for b, "
        f"{a_max - mv['b']['max']:,} saved, for {mv['table_bytes']} bytes of table.",
        "11. 8 × 128 = 1,024 bytes. A ball 16 pixels wide spans three cells: 8 shifts × "
        "3 glyphs × 8 bytes = 192 bytes.",
        f"12. {br['bytes_copied']} bytes, {br['glyphs_whole']} whole glyphs. The KERNAL's "
        "handler reads $DC0D to tell the CIA the interrupt was seen, but with the "
        "I/O out it reads the character ROM: the CIA keeps asking, and after RTI the "
        f"next interrupt starts at once. The handler runs every {br['handler_min']:,}-"
        f"{br['handler_max']:,} cycles, and the copy never gets another instruction.",
    ]
