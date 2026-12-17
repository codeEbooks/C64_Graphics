"""The Workshop of chapter 8: the questions as printed, and the answers,
computed from ch08/meas08.json, gen08.py, the saved RAM and the character
ROM read from VICE's installation. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch08"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen08 as G               # noqa: E402

QUESTIONS = [
    "Which screen code shows the letter M, and which PETSCII code does PRINT send to "
    "CHROUT for it, in set 1?",
    "A program stores 65 in the first cell of the screen. What appears there in set 1, "
    "and what in set 2?",
    "Where are the cell at row 17, column 23, and its colour?",
    "The table rowlo serves the screen and Color RAM alike. Would it still serve if the "
    "screen moved to $3C00, and why?",
    "dec16 took 237 cycles to print 0 and 948 to print 65535. Where do the extra cycles "
    "go?",
    "How many times faster than STROUT was print, for the same line of text?",
    "The page loop of clear_pages.asm stores 1,024 times into each memory. Which cells "
    "get two stores?",
    "The unrolled clear is how many bytes longer than the page loop, and how many cycles "
    "does each extra byte save?",
    "How long does the KERNAL's clear take, in raster lines and in frames?",
    "Which codes does CHROUT obey even in quote mode, and what does scr give for them?",
    "The word Hello, typed with !pet, is written with AND #$3F in set 2. What does the "
    "screen show? And without the AND?",
    "title.prg uses 32 screen codes. How many of them would look different in set 2, "
    "and what happens to the mountains?",
]


def chargen():
    import vicmem as V
    return V.rom("chargen")


def answers(m):
    ch = chargen()
    cell = 17 * 40 + 23
    pr, cl = m["print"], m["clear"]
    span = {s["name"]: s["cycles"] for s in pr["spans"]}
    digits = sum(int(d) for d in "6553")                    # the subtractions of 65535
    per = (span["dec_5"] - span["dec_0"]) / digits
    faster = span["k_line"] / span["line"]
    extra = cl["unrolled"]["bytes"] - cl["pages"]["bytes"]
    saved = cl["pages"]["cycles_max"] - cl["unrolled"]["cycles_max"]
    k = cl["kernal"]
    title = m["title"]
    differ_codes = title["set2_differ"]
    assert m["petscii"]["differ"] == [0x0D, 0x14, 0x8D]
    import meas08
    pet = [0xC8, 0x45, 0x4C, 0x4C, 0x4F]                   # !pet "Hello"
    hello_and = "".join(meas08.as_set2(b & 0x3F) for b in pet)
    hello_raw = "".join(meas08.as_set2(b) for b in pet)
    assert (hello_and, hello_raw) == ("hello", "[H]ELLO")
    # set 1: code $41 is a shape, not a letter; set 2: the capital A
    assert ch[8 * 0x41:8 * 0x41 + 8] != ch[0x800 + 8 * 0x01:0x800 + 8 * 0x01 + 8]
    return [
        f"1. Screen code {ord('m') - 96} (${ord('m') - 96:02X}); PETSCII ${ord('M'):02X}, "
        f"{ord('M')}. scr subtracts $40 from codes $40-$5F.",
        "2. Code 65 is $41: in set 1 the spade of the graphics half, in set 2 the capital "
        "A. The byte is the same; the set decides.",
        f"3. Cell {cell} of 1,000: the screen at $0400 + {cell} = ${0x400 + cell:04X}, its "
        f"colour at ${0xD800 + cell:04X}.",
        "4. Yes. A screen starts on a kilobyte, so its low byte is $00, like Color RAM's: "
        "row r's low byte is 40 × r mod 256 for every screen. Only rowhi changes.",
        f"5. In the loop that subtracts a power of ten: 65535 has {digits} subtractions in "
        f"its first four digits (6 + 5 + 5 + 3), 0 none: about {per:.0f} cycles each.",
        f"6. {faster:.1f} times: {span['k_line']:,} cycles against {span['line']:,}. STROUT "
        "sends each character to CHROUT, which converts it, finds the cell, sets the "
        "colour and moves the cursor.",
        "7. Offsets $2E8-$2FF, cells 744-767: the third store reaches $2FF, the fourth "
        "starts at $2E8. Twenty-four cells, in each memory.",
        f"8. {extra:,} bytes longer, for {saved:,} cycles: "
        f"{saved / extra:.2f} of a cycle a byte.",
        f"9. {k['cycles_min']:,}-{k['cycles_max']:,} cycles: {k['lines_max']:.0f} raster "
        f"lines, {k['frames']:.2f} frames.",
        "10. $0D and $8D, the two RETURNs, and $14, DEL: the cell stays blank. scr gives "
        "$8D, $CD and $94: the reversed shapes the other control codes get.",
        f"11. With AND #$3F: {hello_and}, all small letters. Without it: {hello_raw}, "
        "the H reversed and the rest capitals.",
        f"12. {len(differ_codes)} of the 32: the twelve letters turn small, and the "
        "corners, the ball and the four triangles take other shapes. The mountains lose "
        "their slopes.",
    ]
