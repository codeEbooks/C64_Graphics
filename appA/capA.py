#!/usr/bin/env python3
"""capA.py -- readback.prg run on each of VICE's seven C64s.

    python3 capA.py [MACHINE...]

The machines are tools/vicecap.py's: pal (the C64, 6569, the book's
reference), palold (the first C64s, 6569R1), palnew (the C64C, 8565), ntsc
(6567R8), ntscold (6567R56A), ntscnew (8562) and paln (the Drean C64, 6572).
The program is started as every program of the book is, and tools/perform.py
stops the machine once, when it reaches `done`, reads the bytes it left at
RESULT through the binary monitor, and lets it go on to the cycle limit. The
bytes, and the clock at which the program reached `done`, go to
shots/readback.json; the photograph and VICE's log are not kept, because
the program draws nothing.
"""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import perform as P             # noqa: E402
import vicecap as V             # noqa: E402
import genA as G                # noqa: E402

SHOTS = os.path.join(HERE, "shots")
MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
FRAMES = 1400                   # autostart waits 20 s: 1,200 NTSC frames


def labels():
    out = {}
    for line in open(os.path.join(HERE, "readback.lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def run(machine):
    at = labels()["done"]
    got, trace = [], []

    def act(n, m):
        got.append(m.mem(G.RESULT, G.RESULT_END - 1))
    tmp = tempfile.mkdtemp(prefix="capA-")
    png = os.path.join(tmp, f"readback_{machine}.png")
    P.run(os.path.join(HERE, "readback.prg"), png, FRAMES, at, act, standard=machine,
          trace=trace)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    assert len(got) == 1, (machine, len(got))
    clock = [c for pc, c, _op in trace if pc == at]
    return dict(model=V.MODEL[machine], bytes=got[0].hex(), done=clock[0])


def main(argv):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, "readback.json")
    res = json.load(open(path)) if os.path.exists(path) and argv else {}
    for machine in argv or MACHINES:
        res[machine] = run(machine)
        print(machine, res[machine]["done"])
    with open(path, "w") as fh:
        json.dump({k: res[k] for k in MACHINES if k in res}, fh, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
