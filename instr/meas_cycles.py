#!/usr/bin/env python3
"""meas_cycles.py -- read the instrument's photographs and set them beside
the model.

For each variant: the differences the C64 printed (screen.py reads them),
the start positions at which model_cycles.py predicts every one of them, and
what the differences add up to. Writes meas_cycles.json.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import screen
import gen_cycles as G
import model_cycles as MC


def readings(png):
    rows = screen.read(png)
    text = "".join(rows[2:18])
    assert "?" not in text, f"{png}: a cell that is not a digit"
    vals = [int(text[i:i + 2], 16) for i in range(0, len(text), 2)]
    assert len(vals) == G.SAMPLES - 1, (png, len(vals))
    return vals


def main():
    out = {}
    for name, mask in G.VARIANTS.items():
        d = readings(os.path.join(HERE, "shots", name + ".png"))
        fits = MC.fit(d, mask)
        stolen = [x - 63 for x in d]
        out[name] = dict(sprites=f"{mask:08b}", differences=d, fits=fits,
                         stolen_total=sum(stolen),
                         values=sorted(set(stolen)))
        print(f"{name:12s} sprites {mask:08b}: {len(d)} differences, "
              f"stolen {sum(stolen):5d}, values {sorted(set(stolen))}, "
              f"model fits at {len(fits)} start positions {fits[:6]}")
    # one start position for every variant: the code before the measurement
    # is the same in all of them, so the first reading falls at the same cycle
    starts = {tuple(v["fits"]) for v in out.values()}
    ok = len(starts) == 1 and len(next(iter(starts))) == 1
    start = next(iter(starts))[0] if ok else None
    print(f"one start position for all {len(out)} variants: {ok} ({start})")
    # the same model with other numbers: with the start fixed, how many of the
    # sprite variants does each still predict?
    alt = {}
    for label, kw, lead in (("Bauer's numbers", {}, 3),
                            ("BA low 2 cycles ahead", {}, 2),
                            ("BA low 4 cycles ahead", {}, 4),
                            ("bad line from cycle 14", dict(bad_from=14), 3),
                            ("bad line to cycle 55", dict(bad_to=55), 3),
                            ("sprite 0 at cycle 57", dict(sprite0=57), 3),
                            ("sprite 0 at cycle 59", dict(sprite0=59), 3),
                            ("sprite 3 at cycle 2", dict(sprite3=2), 3)):
        n = sum(MC.run(MC.ba_low(MC.bus_needed(int(v["sprites"], 2), **kw), lead),
                       start, G.SAMPLES) == v["differences"] for v in out.values())
        alt[label] = n
        print(f"  {label:24s} predicts {n} of {len(out)} variants exactly")
    out["_summary"] = dict(start=start, alternatives=alt)
    json.dump(out, open(os.path.join(HERE, "meas_cycles.json"), "w"), indent=1)
    sys.exit(0 if ok and alt["Bauer's numbers"] == len(G.VARIANTS) else 1)


if __name__ == "__main__":
    main()
