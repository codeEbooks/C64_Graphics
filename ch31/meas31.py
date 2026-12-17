#!/usr/bin/env python3
"""meas31.py -- chapter 31's photographs, built again and measured.

    python3 meas31.py           (after cap31.py)

The photographs are painted again with chapter 29's model (ch29/meas29.py:
chapter 28's rules for the text, Christian Bauer's for the sprites), from
the memory the monitor saved in the frame's interrupt before each one and
the stores it printed after it, and compared pixel by pixel; then chapter
29's rules are moved one at a time to show that each one is still needed.
One thing is added to the model: budget.asm puts the border's colour back
with LDA $D020 ... STA $D020, and a colour register reads back with its top
four bits set ($F0 + colour), so the stores to $D020-$D02E count their low
four bits only, as the chip does.

Then the game itself: world31.py runs the same game in Python, pass by
pass, and every photograph's RAM (the player, the camera, the moves, the
enemies, the order of the sort, the energy, the score, the map with its
gems) must be the same bytes as the model's after the passes the program
counted. The traces (shots/trace_NAME.log) time the pieces of the main
program and the frame's work over 250 frames and count the frames lost;
budget128's log gives the border's colours of one frame, piece by piece.

Results in meas31.json.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch29"))
sys.path.insert(0, HERE)
import cap31 as C                # noqa: E402
import gen31 as G                # noqa: E402
import world31 as W              # noqa: E402
import meas29 as M29             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
M29.C = C
M29.SHOTS = SHOTS
CYC, LINES = 63, 312
FRAME = CYC * LINES
EXIT = 7                        # the interrupt's own seven cycles, before its first label

_stores = M29.Machine.stores


def _colour_stores(self, t, u, regs):
    """a colour register keeps the low four bits of a store"""
    return [(clk, a, v & 15 if 0xD020 <= a <= 0xD02E else v)
            for clk, a, v in _stores(self, t, u, regs)]


M29.Machine.stores = _colour_stores


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


def prog_of(name):
    return C.JOBS[name][0]


def wrong(name, rules=None):
    return int((M29.paint(name, rules) != M29.shot(name)).sum())


# --------------------------------------------------------------------------- RAM and model

def ram_of(name):
    return open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]


def map_of(name):
    return open(os.path.join(SHOTS, name + "_map.bin"), "rb").read()[2:]


def signed(v):
    return (v + 128) % 256 - 128


def state_of(name):
    """what the photograph's RAM holds of the game"""
    ram, Z = ram_of(name), G.ZP
    out = {"passes": ram[Z["passes"]], "map": map_of(name), "mx": ram[Z["mx"]],
           "my": ram[Z["my"]], "xs": ram[Z["xs"]], "ys": ram[Z["ys"]]}
    if not G.PROGRAMS[prog_of(name)]["player"]:
        return out
    out.update(px=ram[Z["pxl"]] + 256 * ram[Z["pxh"]], py=ram[Z["py"]], face=ram[Z["face"]],
               climb=ram[Z["climb"]], energy=ram[Z["energy"]],
               score=ram[Z["score"]] + 256 * ram[Z["score"] + 1], gems=ram[Z["gems"]],
               mx=ram[Z["mx"]], my=ram[Z["my"]], xs=ram[Z["xs"]], ys=ram[Z["ys"]],
               pdx=signed(ram[Z["pdx"]]), pdy=signed(ram[Z["pdy"]]),
               wdx=signed(ram[Z["wdx"]]), wdy=signed(ram[Z["wdy"]]), hit=ram[Z["hit"]])
    n = G.PROGRAMS[prog_of(name)]["n"]
    if n:
        lab = C.labels(prog_of(name))
        out.update(ep=list(ram[lab["ep"]:lab["ep"] + n]),
                   ed=[signed(v) for v in ram[lab["ed"]:lab["ed"] + n]],
                   order=list(ram[lab["order"]:lab["order"] + n]),
                   nacc=ram[Z["nacc"]] // 8)
    return out


def tape_of(name):
    return [(255, W.RIGHTB)] if C.JOBS[name][3] == ("right",) else None


def agree(name):
    """the photograph's RAM against world31.py after the same passes"""
    got = state_of(name)
    passes = got["passes"]
    prog = prog_of(name)
    if not G.PROGRAMS[prog]["player"]:
        g = W.Game(0, "game", False, False)       # the camera the setup starts from
        same = got["map"] == W.map_bytes() and (got["mx"], got["my"], got["xs"], got["ys"]) \
            == (g.mx, g.my, g.xs, g.ys)
        return {"passes": passes, "lost": None, "same": same, "fields": ["map", "camera"]}
    s = G.model(prog, passes + 1, tape_of(name))[passes - 1]
    bad = [k for k in got if k != "passes" and got[k] != s[k]]
    return {"passes": passes, "lost": C.JOBS[name][1] - 1 - passes, "same": not bad,
            "bad": bad, "fields": sorted(k for k in got if k != "passes")}


# --------------------------------------------------------------------------- the traces

TSTOP = re.compile(r"\(Stop on\s+exec ([0-9a-f]{4})\)\s+\d+/\$[0-9a-f]+,\s+\d+/\$[0-9a-f]+"
                   r"\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)
PIECES = ["m_input", "m_camera0", "m_player", "m_camera", "m_enemies", "m_hits", "m_place",
          "m_damage", "m_isort", "m_chooseup", "m_build", "m_panel", "m_ready"]


def events(prog):
    inv = {a: t for t, a in C.trace_labels(prog)}
    log = open(os.path.join(SHOTS, f"trace_{prog}.log"), encoding="latin-1").read()
    return [(inv[int(a, 16)], int(clk)) for a, clk in TSTOP.findall(log) if int(a, 16) in inv]


def follows(ev, entry, ends, stop):
    """for each event `entry`: the clock of the first of `ends` after it,
    if it comes before any of `stop`"""
    out = []
    for i, (t, clk) in enumerate(ev):
        if t != entry:
            continue
        for u, c2 in ev[i + 1:]:
            if u in ends:
                out.append((clk, c2))
                break
            if u in stop:
                break
    return out


def trace(prog):
    """the frames, the passes, the frames lost, the worst end of a pass
    (cycles after the interrupt that started it), each piece of the main
    program with the interrupts that came inside it, the frame's interrupt
    up to its CLI, and the coarse steps with their copies"""
    ev = events(prog)
    irqs = [clk for t, clk in ev if t == "irq"]
    ready = [clk for t, clk in ev if t == "m_ready"]
    copies = follows(ev, "ahead", ("copied",), ("ahead", "irq"))
    head = follows(ev, "irq", ("copy",), ("irq",))
    out = {"frames": len(irqs), "passes": len(ready), "lost": None,
           "copies": len(copies), "copy_max": max((b - a for a, b in copies), default=0),
           "copy_min": min((b - a for a, b in copies), default=0),
           "head_max": max(b - a for a, b in head) + EXIT,
           "head_min": min(b - a for a, b in head) + EXIT}
    if not ready:
        return out
    out["lost"] = [k for k in range(1, len(irqs))
                   if not any(irqs[k - 1] < r < irqs[k] for r in ready)]
    pieces, ends = {}, []
    cur = start = None
    for t, clk in ev:
        if not t.startswith("m_"):
            continue
        if cur and cur[0] != "m_ready":
            pieces.setdefault(cur[0][2:], []).append(clk - cur[1])
        if t == "m_input":
            start = clk
        if t == "m_ready" and start is not None:
            k = max(i for i, q in enumerate(irqs) if q < start)
            ends.append(clk - irqs[k] + EXIT)
        cur = (t, clk)
    out.update(pieces={k: [min(v), max(v)] for k, v in pieces.items()},
               pass_end_max=max(ends[1:]), pass_end_min=min(ends[1:]))
    return out


def border_frames(prog="budget"):
    """budget.prg's trace: each whole frame (frame's interrupt to the next),
    the cycles the border shows each colour, by piece"""
    log = open(os.path.join(SHOTS, f"trace_{prog}.log"), encoding="latin-1").read()
    st = []
    for k, a, _ln, _c, _ins, ra, _rx, _ry, clk in M29.STOP.findall(log):
        if k == "store" and int(a, 16) == 0xD020:
            st.append((int(clk), int(ra, 16) & 15))
    irqs = [clk - EXIT for t, clk in events(prog) if t == "irq"]
    name = {v: k for k, v, _w in G.BUDGET}
    name[C.labels(prog)["BORDER_COLOUR"]] = "idle"
    frames = []
    for a, b in zip(irqs, irqs[1:]):
        before = [v for c, v in st if c < a]
        if not before:
            continue
        cyc = {k: 0 for k in name.values()}
        prev, colour = a, before[-1]
        for c, v in [x for x in st if a <= x[0] < b] + [(b, None)]:
            cyc[name[colour]] += c - prev
            prev, colour = c, v
        frames.append(cyc)
    return frames


# --------------------------------------------------------------------------- the budget

def budget(name):
    """the border's colours in the photograph's frame: cycles of each piece"""
    m = M29.Machine(name)
    t0 = m.t0
    st = sorted((clk, v & 15) for k, a, _l, _c, v, clk in M29.stops(name)
                if k == "store" and a == 0xD020 and t0 <= clk < t0 + FRAME)
    colour = {v: k for k, v, _w in G.BUDGET}
    colour[C.labels("budget")["BORDER_COLOUR"]] = "idle"
    out = {k: 0 for k in list(colour.values())}
    prev_clk, prev_v = t0, int(m.first[0xD020]) & 15
    for clk, v in st + [(t0 + FRAME, None)]:
        out[colour.get(prev_v, f"colour {prev_v}")] = out.get(
            colour.get(prev_v, f"colour {prev_v}"), 0) + clk - prev_clk
        prev_clk, prev_v = clk, v
    assert sum(out.values()) == FRAME
    return out


# --------------------------------------------------------------------------- the game

def game_runs():
    """the demonstration in each variant: 250 passes"""
    out = {}
    for prog in ("game", "more", "locked", "pixels", "sink"):
        d = G.model(prog, 250)
        out[prog] = {
            "hits": sum(s["hit"] for s in d), "hurts": sum(s["hurt"] for s in d),
            "energy": d[-1]["energy"], "score": d[-1]["score"], "gems": d[-1]["gems"],
            "moves": sum(1 for s in d if s["wdx"] or s["wdy"]),
            "steps": sum(1 for a, b in zip(d, d[1:]) if (a["mx"], a["my"]) != (b["mx"], b["my"])),
            "drawn_max": max(s["drawn"] for s in d),
            "unsprited_max": max(s["drawn"] - s["nacc"] for s in d),
            "unsprited_passes": sum(1 for s in d if s["drawn"] > s["nacc"]),
            "py": [s["py"] for s in d], "px": [s["px"] for s in d],
            "hit_passes": [i + 1 for i, s in enumerate(d) if s["hit"]]}
    g, p = out["game"], out["pixels"]
    out["pixels_vs_game"] = {
        "both": len(set(g["hit_passes"]) & set(p["hit_passes"])),
        "game_only": len(set(g["hit_passes"]) - set(p["hit_passes"])),
        "pixels_only": len(set(p["hit_passes"]) - set(g["hit_passes"]))}
    s = out["sink"]
    out["sink_vs_game"] = {
        "first": next((i + 1 for i, (a, b) in enumerate(zip(g["py"], s["py"])) if a != b), None),
        "dy": sorted(set(b - a for a, b in zip(g["py"], s["py"]))),
        "differ": sum(1 for a, b in zip(g["py"], s["py"]) if a != b)}
    for v in out.values():
        for k in ("py", "px", "hit_passes"):
            v.pop(k, None)
    return out


def memory():
    lab = C.labels("game")
    code = os.path.getsize(os.path.join(HERE, "game.prg")) - 2
    return {"map_bytes": len(W.map_bytes()), "tiles": len(W.TILE),
            "map_tiles": [len(W.MAP[0]), len(W.MAP)], "gems": G.TOTAL_GEMS,
            "code_from": lab["start"], "kinds": lab["kinds"], "list0": lab.get("list0"),
            "prg": code, "pieces": {k: lab[k] for k in ("input", "camera", "player",
                                                         "enemies", "place", "isort",
                                                         "chooseup", "build", "panel",
                                                         "panel_text")}}


# --------------------------------------------------------------------------- results

def results():
    res = {"versions": versions()}
    res["photos"] = {n: wrong(n) for n in C.JOBS}
    moved = {k: {n: wrong(n, v) for n in C.JOBS if G.PROGRAMS[prog_of(n)]["n"]}
             for k, v in M29.MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["agree"] = {n: agree(n) for n in C.JOBS}
    res["trace"] = {p: trace(p) for p in C.TRACE}
    res["budget"] = {n: budget(n) for n in C.JOBS if prog_of(n) == "budget"}
    fr = border_frames()
    keys = list(fr[0])
    res["border_frames"] = {"frames": len(fr),
                            "min": {k: min(f[k] for f in fr) for k in keys},
                            "max": {k: max(f[k] for f in fr) for k in keys},
                            "mean": {k: round(sum(f[k] for f in fr) / len(fr)) for k in keys},
                            "busy_max": max(FRAME - f["idle"] for f in fr),
                            "idle_min": min(f["idle"] for f in fr),
                            "copy_frames": sum(1 for f in fr if f["copy"] > 1000),
                            "idle_min_nocopy": min(f["idle"] for f in fr if f["copy"] <= 1000)}
    res["runs"] = game_runs()
    res["memory"] = memory()
    res["state"] = {n: {k: v for k, v in state_of(n).items() if k not in ("map", "order")}
                    for n in C.JOBS}
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas31.json"), "w") as f:
        json.dump(res, f, indent=1)
    bad = sum(res["photos"].values())
    print(f"{len(res['photos'])} photographs; pixels painted wrong: {bad}")
    assert bad == 0
    for k, v in res["moved"].items():
        print(f"  {k}: {v} wrong")
    for n, a in res["agree"].items():
        assert a["same"], (n, a)
    print("RAM and world31.py: the same in every photograph")
    for p, t in res["trace"].items():
        print(f"  {p}: {t['frames']} frames, {t['passes']} passes, lost {len(t['lost'] or [])}, "
              f"worst pass end {t.get('pass_end_max')}")


if __name__ == "__main__":
    if sys.argv[1:]:
        for nm in sys.argv[1:]:
            print(nm, wrong(nm))
    else:
        main()
