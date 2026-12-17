"""The Workshop of chapter 36: the questions as printed, and the answers,
computed from ch36/meas36.json, gen36.py and the labels of the programs.
Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch36"))
import gen36 as G               # noqa: E402

COLOURS = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
           "orange", "brown", "light red", "dark grey", "grey", "light green",
           "light blue", "light grey"]
LDA_IMM = 0xA9


def num(n):
    return f"{n:,}"


def small(n):
    return ["none", "one", "two", "three", "four", "five", "six", "seven", "eight",
            "nine"][n] if n < 10 else str(n)


def listed(a):
    a = [str(x) for x in a]
    return a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1]


def unsafe(m):
    """the seeds whose channel 7 VICE drew unsafe"""
    return [s for s, r in sorted(m["bug"].items(), key=lambda x: int(x[0]))
            if not r["channel7_safe"]]


def safe(m):
    return [s for s, r in sorted(m["bug"].items(), key=lambda x: int(x[0]))
            if r["channel7_safe"]]


def handler_sizes():
    lines = G.bug_handler("vspsafe")
    code, end = G.firebreaks(lines, G.HANDLER)
    plain = sum(G.size(ins) for _l, ins, _c in lines)
    breaks = sum(1 for x in code if "a firebreak" in x)
    return plain, end - G.HANDLER, len(code) - len(lines), breaks


def groups(by_page):
    """the pages vspsafe.prg's run changed, by what the program keeps there"""
    tp = G.TEST_PLAIN >> 8
    out = {"test": 0, "kernal": 0, "stub": 0, "setup": 0, "tables": 0, "rom": 0}
    for p, n in by_page.items():
        p = int(p)
        if tp <= p < tp + G.TEST_PAGES:
            out["test"] += n
        elif p in (2, 3):
            out["kernal"] += n
        elif p == 8:
            out["stub"] += n
        elif G.CODE >> 8 <= p < G.HANDLER >> 8:
            out["setup"] += n
        elif G.HANDLER >> 8 < p <= 0x50:
            out["tables"] += n
        elif p >= 0xE0:
            out["rom"] += n
        else:
            raise ValueError(f"page ${p:02X} changed: what is there?")
    return out


QUESTIONS = [
    "vsp.prg's store of YSCROLL 7, printed in cycle {c48} of line 55, moved the "
    "screen {d48} columns. In which cycle must it come to move the screen 25 columns, "
    "and at which byte of the slide must the JMP aim?",
    "The slide is 39 bytes of $C9 and then $C5 and $EA. Why not a slide of NOPs, and "
    "how many cycles does the slide take from slide + {k}?",
    "In vsp133.prg, d = {d}. Which byte of the screen does column 0 of row 1 show, and "
    "which column 39 of row 24? Which {h} bytes of the screen are drawn nowhere?",
    "The three cells of $FF at the start of the late bad line took their colour, in "
    "VICE, from the byte after STX CTRL1, a NOP. What colour would they be if that "
    "byte were LDA #, and why does the book print them in grey anyway?",
    "crunch140.prg crunched {k} lines. In which line does row {k} start, and how many "
    "lines would rows 0-{k1} take on the screen as VICE starts it?",
    "In crunch196.prg all 24 lines are crunched. Which bytes does the row after row "
    "24 show, and from which byte of the screen does the row after that start?",
    "stretch128.prg's sprite 0 took {l0} lines. What is the most a sprite of 21 rows "
    "can take with heights 1-5, and does it fit in the gap?",
    "Each line of the gap writes $D017 twice: 0, then the bits. What would the "
    "sprites look like if each line wrote only the bits?",
    "The two stores of $D017 landed in cycles {lo}-{hi} of their lines. Where are the "
    "limits of that window, and why does it rule out a bad line in the gap?",
    "With seed {s} VICE drew the safe channels {ch}, and vspbug.prg ran its {f} "
    "frames without harm. Why, and what does it say about testing VSP on one machine?",
    "vspsafe.prg survived all eight seeds, but with seed {s}, {n} bytes changed. Where "
    "were they, and why did the program not mind?",
    "The firebreaks made vspsafe.asm's handler {b} bytes instead of {a}. Count the "
    "NOPs that are firebreaks and the others, and say what else in a VSP program "
    "must keep the rule.",
]


def questions(m):
    q = list(QUESTIONS)
    v48 = m["vsp"]["vsp48"]
    q[0] = q[0].format(c48=v48["store"][0][0], d48=v48["d"])
    q[1] = q[1].format(k=G.SLIDE_N - 6)
    v = m["vsp"]["vsp133"]
    q[2] = q[2].format(d=v["d"], h=len(v["hidden"]))
    c = m["crunch"]["crunch140"]
    q[4] = q[4].format(k=c["k"], k1=c["k"] - 1)
    st = m["stretch"]["stretch128"]["sprites"]
    q[6] = q[6].format(l0=st["0"]["lines"])
    lo, hi = cycles_d017(m)
    q[8] = q[8].format(lo=lo, hi=hi)
    s = safe(m)[0]
    r = m["bug"][s]
    q[9] = q[9].format(s=s, ch=listed(list(r["safe_channels"])),
                       f=r["vspbug"]["frames_run"])
    s = unsafe(m)[0]
    q[10] = q[10].format(s=s, n=m["bug"][s]["vspsafe"]["changed"])
    a, b, _added, _br = handler_sizes()
    q[11] = q[11].format(a=a, b=b)
    return q


def cycles_d017(m):
    cs = [v["d017_cycles"] for v in m["stretch"].values()]
    return min(c[0] for c in cs), max(c[1] for c in cs)


def answers(m):
    v48 = m["vsp"]["vsp48"]
    v = m["vsp"]["vsp133"]
    d = v["d"]
    hid = v["hidden"]
    low = [x for x in hid if x < 40]
    high = [x for x in hid if x >= 40]
    c140 = m["crunch"]["crunch140"]
    k = c140["k"]
    c196 = m["crunch"]["crunch196"]
    st = m["stretch"]["stretch128"]["sprites"]
    longest = 21 * max(G.WAVE)
    first = G.SPR_Y + 1
    lo, hi = cycles_d017(m)
    s_safe = safe(m)[0]
    rs = m["bug"][s_safe]
    s_un = unsafe(m)[0]
    e = m["bug"][s_un]["vspsafe"]
    g = groups(e["by_page"])
    a, b, added, br = handler_sizes()
    dead = [(s, m["bug"][s]["vspbug"]) for s in unsafe(m)]
    jam = [(s, x["jam"]) for s, x in dead if x["jam"]]
    out = [
        f"In cycle {G.FIRST_CYCLE} + 25 = {G.FIRST_CYCLE + 25}: the store printed in "
        f"cycle {G.FIRST_CYCLE} + d moves the screen d columns, as cycle "
        f"{v48['store'][0][0]} moved it {v48['d']}. The slide's entry is slide + "
        f"{G.SLIDE_N} - d, slide + {G.SLIDE_N - 25}: from there it takes 25 + 3 = 28 "
        "cycles to reach STX. That is what aimv writes into the JMP for pixels "
        "200-207.",
        "A NOP is two cycles: a slide of NOPs can only be entered two cycles apart. "
        "$C9 is CMP # and also the operand of the CMP # before it, so the slide can be "
        "entered at any byte and runs in pairs either way; the last two bytes, $C5 "
        "and $EA, make the difference: entered at an even distance from them the "
        "processor meets CMP $EA, three cycles, at an odd one CMP #$C5 and NOP, four. "
        f"Entering at slide + {G.SLIDE_N - 6} is d = 6: three CMP #$C9 and CMP $EA, "
        "2 + 2 + 2 + 3 = 9 cycles, d + 3.",
        f"After line 55 VCBASE is 40 - d = {40 - d}, and each row starts {d} bytes "
        f"early: row r, column c shows byte 40r - {d} + c. Column 0 of row 1 shows "
        f"byte {40 - d}, row 0's column {40 - d}; column 39 of row 24 shows byte "
        f"{960 - d + 39}. Bytes {listed(low)} are read as $FF in the late bad line, "
        f"and bytes {high[0]}-{high[-1]}, the last {len(high)} of row 24, would need a "
        "26th row: no byte is copied, so the screen's end falls off.",
        f"LDA # is ${LDA_IMM:02X}: the low four bits, {LDA_IMM & 15}, are "
        f"{COLOURS[LDA_IMM & 15]}, against $EA's {COLOURS[0xEA & 15]}. In those three "
        "cycles the chip has asked for the bus but the processor still has it: the "
        "chip reads whatever the bus holds, and VICE gives it $FF for the code and, "
        "for the colour, the low bits of the byte the processor is reading. The book "
        "prints every photograph in the greys of the 6569, "
        "and a real machine may put something else on the bus: the rule is only that "
        "those three cells are not the screen's.",
        f"Row {k} starts in line 55 + {k} = {c140['first_bad_line']}. Lines 55-"
        f"{54 + k} each take a row away and show only a line of it, the last of its "
        f"glyphs the chip fetched before. On the plain screen rows 0-{k - 1} take {8 * k} lines, 55-"
        f"{54 + 8 * k}: the crunch scrolls the screen up {8 * k - k} lines without "
        "moving a byte.",
        "VC passes 1,000: the row after row 24 starts at VC 1,000 and shows the 24 "
        "bytes after the screen, $07E8-$07FF (crunch.asm writes 24 MORE BYTES in the "
        "first; the last eight are the sprites' pointers), then VC, ten bits, comes "
        "round to 0 and the same row goes on with bytes 0-15. The row after that "
        "starts at VC 1,040 - 1,024 = 16: row 0's column 16, and the screen is "
        f"shown again 16 columns to the left. In the photograph {c196['rows_shown']} "
        "rows are drawn, from row 24.",
        f"Every row {max(G.WAVE)} lines, 21 rows: {longest} lines, from line {first} to line "
        f"{first + longest - 1}. Row 5 starts in line {G.ST_ROW5}, after the gap: it "
        f"fits, with {G.ST_ROW5 - first - longest} lines to spare. In the photograph "
        f"the sprites took {m['stretch']['stretch128']['lines'][0]}-"
        f"{m['stretch']['stretch128']['lines'][1]} lines.",
        "Writing 0 sets each sprite's flip-flop (Bauer's first rule). With only the "
        "bits, a sprite whose bit stays set would have its flip-flop inverted in every "
        "line: the row would advance one line and stay the next, every row two lines "
        "high, the ordinary Y expansion; and a row of three lines would depend on the "
        "state the line before left. The first write makes every line start from the "
        "same state, so that a set bit means exactly one more line of the row.",
        f"After cycle 16, when the chip has used the flip-flop for this line's "
        "MCBASE, and before cycle 55, when it inverts it for the line after: Bauer's "
        f"rules. The stores landed in {lo}-{hi}. In a bad line the processor stops "
        "from cycle 12, at its first read, to cycle 54: the whole window is the "
        "chip's. So the gap is FLD's, 112 lines without a bad line.",
        f"VICE's channel is the bits of YSCROLL that the late store changes: 0 to 7 "
        f"is channel 7. With seed {s_safe} it is among the safe ones, "
        f"{listed(list(rs['safe_channels']))}: in VICE's model a safe channel never "
        "corrupts. A real machine has its own safe and unsafe cases, and they change "
        "with the board, the chip and the warmth. A program that ran on one machine, "
        f"or with one seed, proves nothing: vspbug.prg died with {small(len(dead))} of "
        "the eight seeds.",
        f"All {e['changed']} at addresses ending in 7 or F. Of them, {e['plain']} were in the "
        f"plain test pages, $8000-$8FFF, {e['plain_pages']} of 16 pages hit, and "
        f"none in the safe ones. The rest: {g['kernal']} in pages $02-$03, the "
        f"KERNAL's, switched off; {g['setup']} in the setup code at $4000; "
        f"{g['tables']} in the copies of the screen and Color RAM, read once; "
        f"{g['stub']} in the BASIC line; {g['rom']} in page $FD, RAM no one uses. "
        "The pages the program reads in every frame, the handler, the zero page, the "
        "stack, the screen, the letters and page $FF, hold the same value at every "
        "fragile byte.",
        f"There are {added} NOPs, {br} of them firebreaks at an address ending in 7 or F; the "
        f"other {added - br} fill in before an instruction that would otherwise have "
        "a fragile byte inside it. Everything the chip may read or the program needs "
        "again must keep the rule: zero page and stack, the vectors in page $FF, "
        "tables, the screen (five blank columns), the character set (an empty last "
        "line in every glyph), sprites, and any music or data.",
    ]
    return out
