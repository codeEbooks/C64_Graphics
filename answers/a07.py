"""The Workshop of chapter 7: the questions as printed, and the answers,
computed from ch07/meas07.json. Appendix H prints the answers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch07"))
import meas as M
import gen07 as G

QUESTIONS = [
    "POKE 53281,30 sets the background. Which colour is it, and why?",
    "On a 6569, which colour prints as the same grey as 12 grey?",
    "How many greys can a picture show on a 6569R1, and which four colours make "
    "up its darkest level above black?",
    "Put 2 red, 5 green, 7 yellow and 14 light blue in order, darkest first.",
    "A sky goes 6, 14, 3, 1 from the top down. What greys does it print as, "
    "and does it ever step back?",
    "Colours 0 to 15 in the order of their numbers: how many times does the "
    "grey fall, and where is the largest fall?",
    "Why do alternate lines of 4 purple and 8 orange print as one flat grey?",
    "Of the seven pairs, which keeps least of its colour when a PAL television "
    "mixes it, and how much is left?",
    "How long does a multicolour pixel last on a PAL machine?",
    "Alternate hires dots make a square wave. Of what frequency, and can PAL's "
    "luminance and its colour each carry it?",
    "How many grey steps apart are 1 white on 7 yellow, and is that more or "
    "less than the C64's own 14 on 6?",
    "In pic.prg, which two boundaries vanish in grey, and what share of all the "
    "boundaries between two colours are they?",
]


def answers(m=None):
    if m is None:
        m = json.load(open(os.path.join(HERE, "..", "ch07", "meas07.json")))
    g = M.GREY
    r1 = m["chips"]["palold"]
    order = sorted([2, 5, 7, 14], key=lambda c: g[c])
    bad = m["ramp_bad"]
    fall = max(range(15), key=lambda k: bad["grey"][k] - bad["grey"][k + 1])
    least = min((t for t in m["tv_mix"][:7] if t["kept"] is not None and t["angle"] is not None),
                key=lambda t: t["kept"])
    px = m["pixel"]
    t = {(x["fg"], x["bg"]): x["contrast"] for x in m["text"]}
    pic = m["pic"]
    return [
        f"1. 30 is ${30:02X}; only the low four bits count, ${30 & 15:X}: "
        f"{30 & 15} {G.NAMES[30 & 15]}.",
        f"2. 14 light blue: both are {g[12]} on the 6569.",
        f"3. {r1['levels']}; " + ", ".join(f"{c} {G.NAMES[c]}" for c in r1["groups"][1]) + ".",
        "4. " + ", ".join(f"{c} {G.NAMES[c]} ({g[c]})" for c in order) + ".",
        "5. " + ", ".join(str(g[c]) for c in (6, 14, 3, 1)) + ": it never steps back.",
        f"6. {bad['down']} times; the largest is from {bad['order'][fall]} "
        f"{G.NAMES[bad['order'][fall]]} to {bad['order'][fall + 1]} "
        f"{G.NAMES[bad['order'][fall + 1]]}, {bad['worst_drop']} steps.",
        f"7. They have the same luminance, {g[4]} on the 6569, and grey is "
        "luminance alone.",
        f"8. {least['a']} {G.NAMES[least['a']]} and {least['b']} {G.NAMES[least['b']]}: "
        f"their hues are {least['angle']:.0f} degrees apart, and {least['kept']:.0%} of "
        "the colour is left.",
        f"9. 2 / {px['dot_clock_hz']:,} s = {px['multi_ns']} ns.",
        f"10. {px['alternate_dots_mhz']} MHz: under the luminance's {px['luma_mhz']} MHz, "
        f"far above the colour's {px['chroma_mhz']} MHz.",
        f"11. {t[(1, 7)]} steps, against {t[(14, 6)]}: a little more.",
        f"12. 7 yellow against 13 light green ({pic['lost']['7-13']}) and 6 blue against "
        f"9 brown ({pic['lost']['6-9']}): {pic['edges_lost']:,} of {pic['edges']:,}, "
        f"{pic['edges_lost'] / pic['edges']:.1%}.",
    ]


if __name__ == "__main__":
    for a in answers():
        print(a)
