#!/usr/bin/env python3
"""meas32.py -- chapter 32's performances held to the model, its photographs
built again, and what the chapter prints.

    python3 meas32.py           (after cap32.py)

  * The model (editor32.py) plays each job's performance, pass by pass, and
    at the start of every pass its screen, Color RAM, the VIC-II's
    registers it sets, and the frames with their settings are held to what
    VICE's memory held there: every byte, every pass.
  * Each photograph is painted again from the bank and the I/O saved at its
    pass (tools/vicmem.py: the text, the sprites, the border) and compared
    with it pixel by pixel. The character editor's set is painted with the
    characters and the mode its interrupt gives the rows of the set, the
    rest with the editor's own.
  * The budget: the clock of every pass and of the routines it calls,
    from the CPU's history at each checkpoint, by what the hands did in it.
  * The files the jobs left on their disks, read with c1541: the sprite file
    byte for byte, the source assembled with ACME.

Results in meas32.json.
"""
import gzip
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import cap32 as C                # noqa: E402
import editor32 as E             # noqa: E402
import gen32 as G                # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = C.SHOTS
FRAME = C.FRAME
# the instruction before a checkpoint, and its cycles: the stop's clock is its
# start plus these (the BEQ of the wait, not taken; an RTS; an RTI)
AFTER = {0xF0: 2, 0x60: 6, 0x40: 6}


def gunzip(name):
    with gzip.open(os.path.join(SHOTS, name), "rb") as fh:
        return fh.read()


def meta(job):
    return json.load(open(os.path.join(SHOTS, f"{job}.json")))


def performance(m):
    return {int(k): (None if j is None else tuple(j), key)
            for k, (j, key) in m["performance"].items()}


def records(job, m):
    sizes = [(name, b - a + 1) for name, a, b, _bank in m["regions"]]
    size = sum(s for _n, s in sizes)
    raw = gunzip(f"{job}_dumps.bin.gz")
    assert len(raw) == size * m["passes"], job
    out = []
    for n in range(m["passes"]):
        rec, at = {}, n * size
        for name, s in sizes:
            rec[name] = raw[at:at + s]
            at += s
        out.append(rec)
    return out


def model_class(m):
    return E.CharEditor if m["program"] == "chars" else E.Editor


def extra_keys(m):
    return {"mirror": G.EXTRA_KEYS["mirror"],
            "source": G.EXTRA_KEYS["source"]}.get(m["program"], ())


def differences(rec, e):
    """what VICE held at the start of a pass, against the model there"""
    codes, cols, vic = e.screen()
    out = []
    for i in list(range(1000)) + [0x3F8, 0x3F9, 0x3FA][:3 if e.shape.kind == "sprite" else 2]:
        if rec["screen"][i] != codes[i]:
            out.append(("screen", i))
    for i in range(1000):
        if rec["colour"][i] & 15 != cols[i]:
            out.append(("colour", i))
    for r, v in vic.items():
        got = rec["vic"][r]
        got &= 15 if r >= 0x20 else 0xFE if r == 0x18 else 0x3F if r == 0x16 else 0xFF
        if got != v:
            out.append(("vic", r))
    if bytes(rec["data"]) != e.memory():
        out.append(("data", None))
    return out


def hold(job, m, recs):
    """the model through every pass of the job: the passes where it differs"""
    perf = performance(m)
    e = model_class(m)(m.get("disk") and None, extra_keys(m))
    if job in ("walk", "source"):
        e.disk = {b"WALK": C.walk_file()}
    joy, bad = (), []
    for n in range(m["passes"]):
        if n:                                   # pass 0 has not drawn the panel yet
            d = differences(recs[n], e)
            if d:
                bad.append((n, d[:5]))
        j, k = perf.get(n, (None, None))
        if j is not None:
            joy = j
        e.step(joy, k)
    return e, bad


# --- the photographs -------------------------------------------------------------
def paint(job, mark, m):
    ram = gunzip(f"{job}_{mark}_ram.bin.gz")
    io = gunzip(f"{job}_{mark}_io.bin.gz")
    v = V.view(ram, 0)
    vic = io[:64]
    colram = io[0x800:0x800 + 1000]
    colours = list(io[0x21:0x25])
    window, fg = V.display(v, colram, io[0x11], io[0x16], io[0x18], colours)
    if m["program"] == "chars":
        # the set's rows: the characters and the mode the interrupt at the
        # top of the set writes (EDIT_MEMPTR, and ctrl2 from zero page)
        ctrl2 = ram[G.C_ZP[0][1]]
        w2, f2 = V.display(v, colram, io[0x11], ctrl2, G.EDIT_MEMPTR, colours)
        top, bottom = 8 * G.PV_ROW, 8 * (G.PV_ROW + 256 // G.PV_WIDE)
        window[top:bottom], fg[top:bottom] = w2[top:bottom], f2[top:bottom]
    return V.photo(window, io[0x20] & 15, V.sprites_of(v, vic), fg)


def photographs(job, m):
    out = {}
    for mark in m["marks"]:
        shot = V.shot(os.path.join(SHOTS, f"{job}_{mark}.png"))
        out[mark] = V.wrong(paint(job, mark, m), shot)
    return out


# --- the budget ------------------------------------------------------------------
def trace(job):
    out = []
    for line in gunzip(f"{job}_trace.txt.gz").decode().splitlines():
        pc, clock, op = line.split()
        op = int(op, 16)
        assert op in AFTER, (job, line)
        out.append((int(pc, 16), int(clock) + AFTER[op]))
    return out


def passes_of(job, m):
    """for each pass: its clock, and the cycles of each routine it calls"""
    at, also = C.checkpoints(m["program"])
    t = trace(job)
    out, cur = [], None
    for pc, clock in t:
        if pc == at:
            cur = [clock]
            out.append(cur)
        elif cur is not None:
            cur.append(clock)
    names = ["joy", "key", "animate", "show"] if m["program"] != "chars" else \
        ["joy", "key", "show"]
    res = []
    for k, p in enumerate(out):
        if len(p) != len(names) + 1:
            continue                            # the last, cut by the limit
        parts = {nm: p[i + 1] - p[i] for i, nm in enumerate(names)}
        nxt = out[k + 1][0] if k + 1 < len(out) else None
        res.append(dict(clock=p[0], cycles=p[-1] - p[0], parts=parts,
                        frames=None if nxt is None else (nxt - p[0] + FRAME // 2) // FRAME))
    return res


KINDS = {0x20: "space", 0x4D: "mode", 0x85: "colour", 0x86: "colour", 0x87: "colour",
         0x88: "colour", 0x91: "move", 0x11: "move", 0x9D: "move", 0x1D: "move",
         0x2C: "frame", 0x2E: "frame", 0x2B: "add", 0x2D: "drop", 0x41: "anim",
         0x93: "clear", 0x58: "mirror", 0x30: "pen", 0x31: "pen", 0x32: "pen",
         0x33: "pen"}


def classify(job, m):
    """each pass, by what happened in it: the key typed, or the joystick"""
    perf = performance(m)
    e = model_class(m)(None, extra_keys(m))
    if job in ("walk", "source"):
        e.disk = {b"WALK": C.walk_file()}
    joy, out = (), []
    for n in range(m["passes"]):
        j, k = perf.get(n, (None, None))
        if j is not None:
            joy = j
        mode, cx, cy = e.mode, e.cx, e.cy
        e.step(joy, k)
        if k and mode:
            kind = {G.RETURN: {0x53: "save", 0x4C: "load", 0x57: "write"}[mode]}.get(
                k, "name")
        elif k:
            kind = KINDS.get(k, {0x53: "prompt", 0x4C: "prompt", 0x57: "prompt"}.get(k))
        elif "fire" in joy:
            kind = "fire, moved" if (e.cx, e.cy) != (cx, cy) else "fire"
        elif joy:
            kind = "joystick"
        else:
            kind = "animated" if e.anim else "nothing"
        out.append(kind)
    return out


def budget(jobs):
    """the cycles of a pass, by kind, over every job of the editor itself"""
    by = {}
    for job in jobs:
        m = meta(job)
        kinds = classify(job, m)
        for k, p in enumerate(passes_of(job, m)[:m["passes"]]):
            by.setdefault(kinds[k], []).append(p)
    out = {}
    for kind, ps in by.items():
        cyc = [p["cycles"] for p in ps]
        out[kind] = dict(count=len(ps), least=min(cyc), most=max(cyc),
                         frames=max(p["frames"] or 1 for p in ps),
                         parts_most={nm: max(p["parts"][nm] for p in ps)
                                     for nm in ps[0]["parts"]})
    return out


# --- the disks -------------------------------------------------------------------
def read_file(job, name, kind="prg"):
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "f")
        spec = name if kind == "prg" else f"{name},s"
        subprocess.run(["c1541", "-attach", os.path.join(SHOTS, f"{job}.d64"), "-read",
                        spec, out], check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        return open(out, "rb").read()


def directory(job):
    r = subprocess.run(["c1541", "-attach", os.path.join(SHOTS, f"{job}.d64"), "-list"],
                       capture_output=True, text=True, check=True)
    out = {}
    for line in r.stdout.splitlines():
        parts = line.split('"')
        if len(parts) == 3 and parts[0].strip().isdigit() and parts[2].split():
            out[parts[1]] = (int(parts[0]), parts[2].split()[0])
    return out


def assemble(source):
    """ACME, from the file as the drive gave it: PETSCII, lines ended by 13"""
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "walk.asm")
        open(src, "wb").write(source)
        top = os.path.join(tmp, "top.asm")
        open(top, "w").write(f'* = ${G.FRAMES:04x}\n!source "walk.asm"\n')
        out = os.path.join(tmp, "walk.bin")
        subprocess.run(["acme", "-f", "plain", "-o", out, top], check=True, cwd=tmp)
        return open(out, "rb").read()


def main():
    res = {"jobs": {}}
    finals = {}
    for job in C.JOBS:
        m = meta(job)
        recs = records(job, m)
        e, bad = hold(job, m, recs)
        finals[job] = e
        res["jobs"][job] = dict(program=m["program"], passes=m["passes"],
                                frames=m["frames"], held=m["passes"] - 1,
                                differ=len(bad), first=bad[:3],
                                photographs=photographs(job, m),
                                notes={w: sum(1 for _n, x in m["notes"] if x == w)
                                       for w in sorted({x for _n, x in m["notes"]})},
                                marks=m["marks"],
                                log=[(w, nm.decode(), msg) for w, nm, msg in e.log])
        print(job, m["passes"], "passes,", len(bad), "differ;", res["jobs"][job]["photographs"])
    res["budget"] = budget(["balloon", "fish", "walk", "source"])
    # the shapes drawn are the chapters' own
    bal, fish = records("balloon", meta("balloon")), records("fish", meta("fish"))
    res["balloon_is_ch14"] = bytes(bal[meta("balloon")["marks"]["balloon"]]["data"][:63]) \
        == C.BALLOON
    res["fish_is_ch15"] = bytes(fish[meta("fish")["marks"]["fish"]]["data"][:63]) == C.FISH
    # the files
    saved = read_file("balloon", "balloon")
    res["balloon_file"] = dict(bytes=len(saved), blocks=directory("balloon")["balloon"][0],
                               same=saved == finals["balloon"].disk[b"BALLOON"],
                               load=saved[0] | saved[1] << 8)
    src = read_file("source", "walk.asm", "seq")
    built = assemble(src)
    walk = C.walk_file()[2:]
    res["source_file"] = dict(bytes=len(src), lines=src.count(b"\r"),
                              blocks=directory("source")["walk.asm"][0],
                              same=src == finals["source"].disk[b"WALK.ASM"],
                              assembled=len(built), equal=built == walk,
                              head=src[:700].decode("latin-1").split("\r")[:9])
    res["walk_file"] = dict(bytes=len(C.walk_file()))
    with open(os.path.join(HERE, "meas32.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("balloon_is_ch14", "fish_is_ch15",
                                          "balloon_file")}, indent=1))
    print(json.dumps(res["budget"], indent=1))


if __name__ == "__main__":
    main()
