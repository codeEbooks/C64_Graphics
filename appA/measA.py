#!/usr/bin/env python3
"""measA.py -- the numbers of appendix A, from shots/readback.json, the
KERNAL's ROMs and the book's sources.

    python3 measA.py

What it works out:

  * for every one of the 64 places, on each of the seven chips: what it held
    when the program started, and what it gave back written with $00 and
    with $FF; which bits read 1 whatever is written (the unused bits); and
    that the seven chips agree, apart from the registers that follow the
    beam;
  * the table the KERNAL copies into $D000-$D02E at start-up, found in each
    of the three KERNALs VICE carries (the loop LDX #$2F / LDA table-1,X /
    STA $CFFF,X), and that every register that keeps what is written holds
    the table's byte with its unused bits at 1;
  * the 16 copies and the 17 empty places;
  * the Color RAM's upper nybble: the upper nybble of the byte at $3FFF;
  * which chapters' programs name each register (assembly: the names of
    vic.inc or a $D0xx address; BASIC: 53248 + n, or V+n after V=53248).

Results in measA.json.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import genA as G                # noqa: E402
import capA as C                # noqa: E402
import vicecap as V             # noqa: E402

# The KERNAL each of VICE's machines starts with (VICE 3.10, src/c64/c64model.c:
# C64_KERNAL_REV1, 2, 3 are the ROMs 901227-01, -02 and -03)
KERNAL = {"pal": "03", "palold": "02", "palnew": "03", "ntsc": "03",
          "ntscold": "01", "ntscnew": "03", "paln": "03"}
CHIP = {"pal": "6569", "palold": "6569R1", "palnew": "8565", "ntsc": "6567R8",
        "ntscold": "6567R56A", "ntscnew": "8562", "paln": "6572"}
# Registers whose value is the chip's, not the program's: the beam, the light
# pen, the collisions
LIVE = {0x12, 0x13, 0x14, 0x1E, 0x1F}
FOLLOW = {0x11: 0x80, 0x12: 0xFF, 0x19: 0x8F}   # bits that change by themselves
LINES = {"pal": 312, "palold": 312, "palnew": 312, "ntsc": 263, "ntscold": 262,
         "ntscnew": 263, "paln": 312}

# The bits, as the map of appendix A prints them; "—" where the chip has no
# bit, which measA.py checks against the reads
S8 = [f"S{n}" for n in range(7, -1, -1)]
BITS = {}
for _n in range(8):
    BITS[2 * _n] = [f"X{b}" for b in range(7, -1, -1)]
    BITS[2 * _n + 1] = [f"Y{b}" for b in range(7, -1, -1)]
BITS[0x10] = S8
BITS[0x11] = ["RST8", "ECM", "BMM", "DEN", "RSEL", "Y2", "Y1", "Y0"]
BITS[0x12] = [f"R{b}" for b in range(7, -1, -1)]
BITS[0x13] = [f"L{b}" for b in range(8, 0, -1)]
BITS[0x14] = [f"L{b}" for b in range(7, -1, -1)]
BITS[0x15] = S8
BITS[0x16] = ["—", "—", "RES", "MCM", "CSEL", "X2", "X1", "X0"]
BITS[0x17] = S8
BITS[0x18] = ["VM13", "VM12", "VM11", "VM10", "CB13", "CB12", "CB11", "—"]
BITS[0x19] = ["IRQ", "—", "—", "—", "LP", "MMC", "MBC", "RST"]
BITS[0x1A] = ["—", "—", "—", "—", "LP", "MMC", "MBC", "RST"]
for _r in (0x1B, 0x1C, 0x1D, 0x1E, 0x1F):
    BITS[_r] = S8
for _r in range(0x20, 0x2F):
    BITS[_r] = ["—", "—", "—", "—", "C3", "C2", "C1", "C0"]


def names():
    """vic.inc: name -> address"""
    out = {}
    for line in open(os.path.join(ROOT, "vic.inc")):
        m = re.match(r"(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def decode(machine, res):
    b = bytes.fromhex(res[machine]["bytes"])
    return {n: list(b[G.OFFSET[n] - G.RESULT:G.OFFSET[n] - G.RESULT + s])
            for n, s, _w in G.LAYOUT}


def kernal_table(rev):
    """the bytes the KERNAL copies to $D000-$D02E, and where"""
    rom = os.path.join(os.path.dirname(os.path.realpath(V.vice())), "..", "share",
                       "vice", "C64", f"kernal-901227-{rev}.bin")
    k = open(rom, "rb").read()
    m = re.search(rb"\xa2\x2f\xbd(..)\x9d\xff\xcf\xca\xd0", k, re.S)
    table = (m.group(1)[0] | m.group(1)[1] << 8) + 1
    o = table - 0xE000
    # SHIFT+RUN/STOP: LDX #9 / SEI / STX $C6 / LDA text-1,X / STA $0276,X
    r = re.search(rb"\xa2\x09\x78\x86\xc6\xbd(..)\x9d\x76\x02", k, re.S)
    text = (r.group(1)[0] | r.group(1)[1] << 8) + 1
    o2 = text - 0xE000
    return dict(loop=0xE000 + m.start(), table=table,
                bytes=list(k[o:o + G.REGISTERS]),
                runstop=0xE000 + r.start(), text=text,
                typed=k[o2:o2 + 9].decode("latin-1"))


def unused(d):
    """bits that read 1 after $00 and after $FF: the bits the chip has not"""
    return [0 if r in LIVE else d["read0"][r] & d["readff"][r] for r in range(G.PLACES)]


def usage():
    """chapter -> registers its programs name"""
    nm = names()
    regs_of = {}
    for name, a in nm.items():
        if 0xD000 <= a < 0xD02F and name != "VIC":
            regs_of[name] = a - 0xD000
    used = {}
    for d in sorted(os.listdir(ROOT)):
        m = re.fullmatch(r"ch(\d\d)", d)
        if not m:
            continue
        ch = int(m.group(1))
        got = set()
        folder = os.path.join(ROOT, d)
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            if f in ("vic.inc", "stub.inc") or not f.endswith((".asm", ".inc", ".bas")):
                continue
            text = open(p, encoding="latin-1").read()
            if f.endswith(".bas"):
                for n in re.findall(r"\b(532\d\d)\b", text):
                    if 53248 <= int(n) < 53248 + G.REGISTERS:
                        got.add(int(n) - 53248)
                if re.search(r"\bv=53248\b", text, re.I):
                    got.update(int(n) for n in re.findall(r"\bv\+(\d+)", text, re.I))
                    if re.search(r"poke\s*v,", text, re.I):
                        got.add(0)
                if re.search(r"\b56576\b", text):
                    got.add("DD00")
                continue
            code = "\n".join(ln.split(";")[0] for ln in text.splitlines())
            for name, r in regs_of.items():
                if re.search(rf"\b{name}\b", code):
                    got.add(r)
            for h in re.findall(r"\$[dD]0([0-3][0-9a-fA-F])\b", code):
                r = int(h, 16)
                if r < G.REGISTERS:
                    got.add(r)
            if re.search(r"\bCIA2PRA\b|\$[dD][dD]00\b", code):
                got.add("DD00")
            if re.search(r"\bCOLRAM\b|\$[dD][89aAbB][0-9a-fA-F]{2}\b", code):
                got.add("COLRAM")
            if re.search(r"(?:sta|lda|stx|sty|ldx|ldy|inc|dec)\s+\$01\b", code, re.I):
                got.add("01")
        used[ch] = got
    return used


GROUPS = [("SP0X, SP0Y", list(range(0x00, 0x10))), ("MSIGX", [0x10]),
          ("CTRL1", [0x11]), ("RASTER", [0x12]), ("LPX, LPY", [0x13, 0x14]),
          ("SPENA", [0x15]), ("CTRL2", [0x16]), ("SPEXPY", [0x17]),
          ("MEMPTR", [0x18]), ("IRR", [0x19]), ("IMR", [0x1A]), ("SPPRIO", [0x1B]),
          ("SPMC", [0x1C]), ("SPEXPX", [0x1D]), ("SSCOLL", [0x1E]), ("SBCOLL", [0x1F]),
          ("BORDER", [0x20]), ("BACKGROUND", [0x21]), ("BG1-BG3", [0x22, 0x23, 0x24]),
          ("SPMC0, SPMC1", [0x25, 0x26]), ("SP0COL", list(range(0x27, 0x2F))),
          ("CIA2PRA", ["DD00"]), ("$01", ["01"]), ("COLRAM", ["COLRAM"])]


def main():
    res = json.load(open(os.path.join(C.SHOTS, "readback.json")))
    out = {"machines": {}}
    d = {m: decode(m, res) for m in C.MACHINES}
    ref = d["pal"]
    un = unused(ref)
    # the map's dashes are the bits that read 1 whatever is written
    for r in range(G.REGISTERS):
        dash = sum(1 << (7 - i) for i, b in enumerate(BITS[r]) if b == "—")
        assert dash == un[r], (hex(r), hex(dash), hex(un[r]))
    assert all(ref["read0"][r] == 0xFF and ref["readff"][r] == 0xFF
               for r in range(G.REGISTERS, G.PLACES))
    static = [r for r in range(G.REGISTERS) if r not in LIVE and r not in FOLLOW]
    assert all(ref["read0"][r] == un[r] and ref["readff"][r] == 0xFF for r in static)
    tables = {rev: kernal_table(rev) for rev in sorted(set(KERNAL.values()))}
    for t in tables.values():           # the table's last byte is the text's first
        assert t["text"] == t["table"] + G.REGISTERS - 1
        assert t["bytes"][-1] == ord(t["typed"][0])
    for m in C.MACHINES:
        dm = d[m]
        t = tables[KERNAL[m]]["bytes"]
        for r in static:
            assert dm["boot"][r] == t[r] | un[r], (m, hex(r))
        # the chips differ only where the beam is
        same = [r for r in range(G.PLACES) if r not in FOLLOW
                and all(dm[k][r] == ref[k][r] for k in ("boot", "read0", "readff"))]
        assert len(same) == G.PLACES - len(FOLLOW), (m, set(range(G.PLACES)) - set(same))
        for k in ("ports", "copies", "back", "empty", "colour"):
            assert dm[k] == ref[k], (m, k)
        for r, mask in FOLLOW.items():
            for k in ("boot", "read0", "readff"):
                assert dm[k][r] & ~mask & 0xFF == ref[k][r] & ~mask & 0xFF, (m, k, hex(r))
        compare = t[0x12] | (t[0x11] & 0x80) << 1
        latch = dm["boot"][0x19] & 1
        assert latch == (compare < LINES[m]), (m, compare, latch)
        out["machines"][m] = dict(model=res[m]["model"], chip=CHIP[m], kernal=KERNAL[m],
                                  lines=LINES[m], compare=compare, latch=latch,
                                  boot=dm["boot"], read0=dm["read0"], readff=dm["readff"],
                                  line_boot=dm["boot"][0x12] | (dm["boot"][0x11] & 0x80) << 1)
    # where the seven differ: bit by bit, over all three reads
    out["differ"] = {h: 0 for h in ("11", "12", "19")}
    for m in C.MACHINES:
        for k in ("boot", "read0", "readff"):
            for r in FOLLOW:
                out["differ"][f"{r:02X}"] |= d[m][k][r] ^ ref[k][r]
    out["unused"] = un
    out["static"] = static
    out["kernal"] = tables
    out["ports"] = dict(zip(["00", "01", "DD00", "DD02"], ref["ports"]))
    out["copies"], out["back"], out["empty"] = ref["copies"], ref["back"], ref["empty"]
    assert out["copies"] == [0xF0 | k for k in range(G.COPIES)]
    assert out["back"] == [0xF0 | (15 - k) for k in range(G.COPIES)]
    assert out["empty"] == [0xFF] * G.COPIES
    col = ref["colour"]
    assert all(c >> 4 == g >> 4 and c & 15 == n & 15
               for c, g, n in zip(col, G.GHOSTS, G.NYBBLES))
    out["colour"] = [dict(ghost=g, written=n, read=c)
                     for c, g, n in zip(col, G.GHOSTS, G.NYBBLES)]
    used = usage()
    out["usage"] = []
    for label, regs in GROUPS:
        chs = sorted(ch for ch, got in used.items() if any(r in got for r in regs))
        out["usage"].append(dict(label=label, regs=[r if isinstance(r, str) else r
                                                    for r in regs], chapters=chs))
    out["chapters"] = sorted(used)
    with open(os.path.join(HERE, "measA.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    for u in out["usage"]:
        print(f"{u['label']:<14} {len(u['chapters']):2d} {u['chapters']}")
    print({m: (v["kernal"], v["compare"], v["latch"], v["line_boot"])
           for m, v in out["machines"].items()})


if __name__ == "__main__":
    main()
