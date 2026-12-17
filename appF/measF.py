#!/usr/bin/env python3
"""measF.py -- reads what the programs of appendix F left in the RAM, and
the KERNAL's tables, and writes measF.json.

    python3 measF.py          (after capF.py)

What it works out:

  * ready.bas: what PEEK gives for the VIC-II's 47 registers, and for the
    other addresses BASIC programs POKE, once RUN has started. Every
    register that keeps what is written must give the byte the KERNAL
    copied there at start-up (appendix A, measA.json) with its unused bits
    at 1; the ones that follow the beam are left out, as in appendix A;
  * recipes.bas: the 47 registers and the same addresses after each recipe.
    A recipe must change the bits genF.RECIPES says, to the value it says,
    and no other bit anywhere, apart from the bits that follow the beam;
    and the bits it names must not have held that value already, so that
    the test shows something;
  * ctrl.bas: what PRINT did with each of the 64 control codes, from two
    states: the colour, reverse, the character set, the case-switch lock,
    the cursor's row and column, quote mode, the inserts to come, the
    corner of the screen and seven letters round the cursor. Each code
    falls in one kind and one only, or the script stops; a colour code must
    store the colour at the place the KERNAL's table COLTAB ($E8DA) gives it;
  * ctrl.bas again: the screen code PRINT leaves for each of the other 192
    codes, plain and reversed: chapter 8's ranges (meas08.json), and the
    reversed one 128 more;
  * genF.FORMULAS, the BASIC that finds the screen, the characters, the
    bitmap, a sprite's shape and a pixel: evaluated for every value of
    $D018, every bank, every cell and every pixel, and compared with
    tools/vicmem.py, the model the photographs of every chapter agreed with;
  * the KERNAL's four keyboard tables (their addresses at $EB79): which keys
    give each control code. The names of the 64 keys are the keyboard's;
    every key with a sign of its own must give that sign unshifted, and the
    keys that move the cursor, clear, delete, insert and return must give
    the code whose kind this script measured.

Results in measF.json.
"""
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "appA"))
sys.path.insert(0, HERE)
import vicmem as VM             # noqa: E402
import measA as A               # noqa: E402
import genF as G                # noqa: E402

SHOTS = os.path.join(HERE, "shots")
KERNAL_BASE = 0xE000
KEY_TABLES = 0xEB79             # four pointers: unshifted, SHIFT, C=, CTRL
COLTAB = 0xE8DA                 # the colour codes, in the order of the colours
VERSION = 0xFF80                # the KERNAL's revision byte
MODS = ["", "SHIFT", "C=", "CTRL"]
# the keyboard's 64 keys in the order the KERNAL scans them: CIA 1's port A
# bit 0-7 (the row) times eight, plus port B bit 0-7
KEYS = ["DEL", "RETURN", "CRSR→", "F7", "F1", "F3", "F5", "CRSR↓",
        "3", "W", "A", "4", "Z", "S", "E", "SHIFT",
        "5", "R", "D", "6", "C", "F", "T", "X",
        "7", "Y", "G", "8", "B", "H", "U", "V",
        "9", "I", "J", "0", "M", "K", "O", "N",
        "+", "P", "L", "-", ".", ":", "@", ",",
        "£", "*", ";", "HOME", "SHIFT", "=", "↑", "/",
        "1", "←", "CTRL", "2", "SPACE", "C=", "Q", "RUN/STOP"]
SIGN = {"£": 92, "↑": 94, "←": 95, "SPACE": 32}
FLAGS = {"SHIFT": 1, "C=": 2, "CTRL": 4}       # what the modifier keys give
# the fields of a record of ctrl.bas
F_COLOUR, F_RVS, F_SET, F_LOCK, F_ROW, F_COL, F_QUOTE, F_INSERT = range(8)
F_CORNER = len(G.STATE)
F_LETTERS = F_CORNER + 1
BLANK = 32


def kernal():
    return VM.rom("kernal")


def k_at(rom, a, n=1):
    return list(rom[a - KERNAL_BASE:a - KERNAL_BASE + n])


def ram(name):
    return VM.ram(os.path.join(SHOTS, name + ".bin"))


# ---------------------------------------------------------------- READY
def kept(r):
    """the bits of register r that keep what is written"""
    if r in A.LIVE:
        return 0
    return 0xFF & ~A.FOLLOW.get(r, 0)


def ready(ma):
    mem = ram("ready")
    regs = list(mem[G.OUT:G.OUT + G.REGS])
    other = list(mem[G.OUT + G.SNAP:G.OUT + G.SNAP + len(G.OTHER)])
    rom = kernal()
    rev = k_at(rom, VERSION)[0]
    table = ma["kernal"][f"{rev:02d}"]["bytes"]
    unused = ma["unused"]
    checked = 0
    for r in range(G.REGS):
        mask = kept(r)
        assert regs[r] & mask == (table[r] | unused[r]) & mask, (r, regs[r], table[r])
        checked += mask != 0
    return {"registers": regs, "other": dict(zip(map(str, G.OTHER), other)),
            "kernal": rev, "checked": checked,
            "unused": unused[:G.REGS], "written": table}


# ---------------------------------------------------------------- recipes
def recipes():
    mem = ram("recipes")
    places = [G.VIC + i for i in range(G.REGS)] + G.OTHER
    snaps = [list(mem[G.OUT + G.SNAP * k:G.OUT + G.SNAP * k + len(places)])
             for k in range(len(G.RECIPES) + 1)]
    mask = {a: kept(a - G.VIC) if a < G.VIC + G.REGS else 0xFF for a in places}
    out = []
    for k, (what, basic, effects) in enumerate(G.RECIPES):
        before = dict(zip(places, snaps[k]))
        after = dict(zip(places, snaps[k + 1]))
        named = {}
        for a, m, v in effects:
            named[a] = named.get(a, 0) | m
            assert after[a] & m == v, (what, a, after[a], m, v)
            assert before[a] & m != v, f"{what}: {a} held {before[a]} already"
        for a in places:
            changed = (before[a] ^ after[a]) & mask[a]
            assert changed & ~named.get(a, 0) == 0, (what, a, before[a], after[a])
        out.append({"what": what, "basic": basic,
                    "peek": [[a, before[a], after[a]] for a, _m, _v in effects]})
    return {"recipes": out, "start": dict(zip(map(str, places), snaps[0])),
            "end": dict(zip(map(str, places), snaps[-1]))}


# ---------------------------------------------------------------- PRINT
def records(mem):
    """per pass: the 64 records, then the one with nothing printed"""
    return [[list(mem[G.OUT + G.PASS * m + G.REC * n:G.OUT + G.PASS * m + G.REC * (n + 1)])
             for n in range(len(G.CTRL) + 1)] for m in range(len(G.START))]


def letters(rec):
    return rec[F_LETTERS:F_LETTERS + G.FILL]


def kind_of(recs, bases):
    """the one kind the two passes of a code show"""
    kinds = []
    pairs = list(zip(recs, bases))
    others = range(G.REC)

    def only(fields):
        return all(r[i] == b[i] for r, b in pairs for i in others if i not in fields)

    cur = G.BEFORE                                  # the cursor's letter
    if all(r == b for r, b in pairs):
        kinds.append(("nothing",))
    if only({F_COLOUR}) and len({r[F_COLOUR] for r, _b in pairs}) == 1 \
            and recs[0][F_COLOUR] < 16:
        kinds.append(("colour", recs[0][F_COLOUR]))
    for field, name in ((F_RVS, "reverse"), (F_SET, "set"), (F_LOCK, "lock")):
        if only({field}) and len({r[field] for r, _b in pairs}) == 1 \
                and any(r[field] != b[field] for r, b in pairs):
            kinds.append((name, recs[0][field]))
    moves = {(r[F_ROW] - b[F_ROW], r[F_COL] - b[F_COL]) for r, b in pairs}
    if only({F_ROW, F_COL}) and len(moves) == 1 and (0, 0) not in moves:
        if all(r[F_ROW] == 0 and r[F_COL] == 0 for r in recs):
            kinds.append(("home",))
        else:
            kinds.append(("move",) + moves.pop())
    if only({F_ROW, F_COL, F_CORNER} | set(range(F_LETTERS, F_LETTERS + G.FILL))) \
            and all(r[F_ROW] == 0 and r[F_COL] == 0 and r[F_CORNER] == BLANK
                    and set(letters(r)) == {BLANK} for r in recs):
        kinds.append(("clear",))
    if only({F_ROW, F_COL, F_RVS}) and all(r[F_ROW] == b[F_ROW] + 1 and r[F_COL] == 0
                                           and r[F_RVS] == 0 for r, b in pairs) \
            and any(b[F_RVS] != 0 for _r, b in pairs):
        kinds.append(("return",))
    lets = set(range(F_LETTERS, F_LETTERS + G.FILL))
    if only({F_COL} | lets) and all(
            r[F_COL] == b[F_COL] - 1
            and letters(r) == letters(b)[:cur - 1] + letters(b)[cur:] + [BLANK]
            for r, b in pairs):
        kinds.append(("delete",))
    if only({F_INSERT} | lets) and all(
            r[F_INSERT] == b[F_INSERT] + 1
            and letters(r) == letters(b)[:cur] + [BLANK] + letters(b)[cur:-1]
            for r, b in pairs):
        kinds.append(("insert",))
    assert len(kinds) == 1, kinds
    return kinds[0]


def control():
    mem = ram("ctrl")
    recs = records(mem)
    bases = [p[-1] for p in recs]
    # the two states, as the program set them
    for m, start in enumerate(G.START):
        b = bases[m]
        assert b[F_COLOUR] == G.START_COLOUR and b[F_ROW] == G.ROW and b[F_COL] == G.COL
        assert b[F_QUOTE] == 0 and b[F_INSERT] == 0
        assert letters(b) == list(range(1, G.FILL + 1))
    assert [b[F_RVS] for b in bases] == [0, 18] and [b[F_LOCK] for b in bases] == [0, 128]
    codes = {}
    for n, p in enumerate(G.CTRL):
        codes[p] = kind_of([recs[m][n] for m in range(len(G.START))], bases)
    sets = {b[F_SET] for b in bases}
    return codes, {"bases": bases, "sets": sorted(sets),
                   "letters_delete": letters(recs[0][G.CTRL.index(next(
                       p for p in G.CTRL if codes[p] == ("delete",)))]),
                   "letters_insert": letters(recs[0][G.CTRL.index(next(
                       p for p in G.CTRL if codes[p] == ("insert",)))])}


def printable(m08):
    mem = ram("ctrl")
    plain = list(mem[G.PRINTED:G.PRINTED + 256])
    rev = list(mem[G.PRINTED + 256:G.PRINTED + 512])
    codes = [p for p in range(32, 256) if not 128 <= p < 160]
    ranges = []
    seen = set()
    for r in m08["petscii"]["ranges"]:
        if r["last"] < 32 or 128 <= r["first"] < 160:
            continue
        for p in range(r["first"], r["last"] + 1):
            assert plain[p] == r["to_first"] + p - r["first"], (p, plain[p])
            assert rev[p] == plain[p] + 128, (p, rev[p])
            seen.add(p)
        ranges.append([r["first"], r["last"], r["to_first"], r["to_last"]])
    assert seen == set(codes)
    return {"ranges": ranges, "count": len(codes)}


# ---------------------------------------------------------------- formulas
def basic(expr, **names):
    """a BASIC expression of genF.FORMULAS, worked out as BASIC would: AND on
    whole numbers, ^ the power; "name=" in front is the variable it sets"""
    if "=" in expr.split("(")[0]:
        expr = expr.split("=", 1)[1]
    py = expr.replace(" and ", " & ").replace("^", "**")
    return eval(py, {"__builtins__": {}}, names)


def formulas():
    f = dict(G.FORMULAS)
    names = [w for w, _e in G.FORMULAS]
    bank, screen, chars, bitmap, cell, colour, shape, byte, bit, mbyte, mbits = names
    n = 0
    for dd00 in range(256):
        assert basic(f[bank], peek=lambda a, v=dd00: v) == VM.bank_of(dd00)
        n += 1
    for b in range(4):
        for d in range(256):
            peek = (lambda a, v=d: v)
            assert basic(f[screen], b=b, peek=peek) == 0x4000 * b + VM.screen_base(d)
            assert basic(f[chars], b=b, peek=peek) == 0x4000 * b + VM.char_base(d)
            assert basic(f[bitmap], b=b, peek=peek) == 0x4000 * b + VM.bitmap_base(d)
            n += 3
    # a cell and its colour: the order vicmem lays the 1,000 cells out
    order = VM._cells(np.repeat(np.repeat(np.arange(1000)[:, None, None], 8, 1), 8, 2))
    r, c = np.meshgrid(np.arange(25), np.arange(40), indexing="ij")
    assert (basic(f[cell], s=0, r=r, c=c) == order[::8, ::8]).all()
    assert (basic(f[colour], r=r, c=c) - G.COLRAM == order[::8, ::8]).all()
    n += 2 * order[::8, ::8].size
    # a sprite's shape: the pointer vicmem reads, in a memory of random bytes
    rnd = random.Random(G.OUT)
    mem = bytes(rnd.randrange(256) for _ in range(0x10000))
    for b in range(4):
        v = VM.view(mem, b, char_rom=False)
        for d in range(0, 256, 16):
            s = 0x4000 * b + VM.screen_base(d)
            for k in range(8):
                block = VM.sprite(v, d, k)[1]
                assert basic(f[shape], b=b, s=s, n=k, peek=lambda a: mem[a]) \
                    == 0x4000 * b + 64 * block
                n += 1
    # a pixel: the byte and the bit vicmem.bitmap takes it from
    where = VM._cells(np.repeat(np.arange(8000).reshape(1000, 8)[:, :, None], 8, 2))
    col = VM._cells(np.tile(np.arange(8), (1000, 8, 1)))
    y, x = np.meshgrid(np.arange(200), np.arange(320), indexing="ij")
    assert (basic(f[byte], m=0, x=x, y=y) == where).all()
    assert (basic(f[bit], x=x) == 128 >> col).all()
    xm = x[:, ::2] // 2                             # multicolour: 160 across
    assert (basic(f[mbyte], m=0, x=xm, y=y[:, ::2]) == where[:, ::2]).all()
    assert (basic(f[mbits], k=1, x=xm) == 128 >> col[:, 1::2]).all()
    assert (basic(f[mbits], k=3, x=xm) == (128 >> col[:, ::2]) + (128 >> col[:, 1::2])).all()
    n += 2 * where.size + 3 * where[:, ::2].size
    return {"checked": n}


# ---------------------------------------------------------------- the keys
def key_tables():
    rom = kernal()
    ptrs = [k_at(rom, KEY_TABLES + 2 * i)[0] | k_at(rom, KEY_TABLES + 2 * i + 1)[0] << 8
            for i in range(len(MODS))]
    tables = [k_at(rom, p, len(KEYS) + 1) for p in ptrs]
    for t in tables:
        assert t[-1] == 0xFF                       # the end of each table
    plain = tables[0]
    for i, name in enumerate(KEYS):
        if name in FLAGS:
            for t in tables[:3]:                   # CTRL's table has none
                assert t[i] == FLAGS[name], (name, t[i])
        elif name in SIGN:
            assert plain[i] == SIGN[name], name
        elif len(name) == 1:
            assert plain[i] == ord(name), (name, plain[i])
    return ptrs, tables


def keys_of(tables, code):
    return [[MODS[t], KEYS[i]] for t in range(len(MODS)) for i in range(len(KEYS))
            if tables[t][i] == code and KEYS[i] not in FLAGS]


def check_named_keys(tables, codes):
    """the names of the keys that move and edit, against what PRINT did"""
    plain, shifted = tables[0], tables[1]
    at = KEYS.index
    want = [(plain[at("DEL")], ("delete",)), (shifted[at("DEL")], ("insert",)),
            (plain[at("RETURN")], ("return",)), (shifted[at("RETURN")], ("return",)),
            (plain[at("HOME")], ("home",)), (shifted[at("HOME")], ("clear",)),
            (plain[at("CRSR→")], ("move", 0, 1)), (shifted[at("CRSR→")], ("move", 0, -1)),
            (plain[at("CRSR↓")], ("move", 1, 0)), (shifted[at("CRSR↓")], ("move", -1, 0)),
            (plain[at("RUN/STOP")], ("nothing",))]
    for k in ("F1", "F3", "F5", "F7"):
        want += [(plain[at(k)], ("nothing",)), (shifted[at(k)], ("nothing",))]
    for code, kind in want:
        assert codes[code] == kind, (code, codes[code], kind)
    return len(want)


def main():
    ma = json.load(open(os.path.join(ROOT, "appA", "measA.json")))
    m08 = json.load(open(os.path.join(ROOT, "ch08", "meas08.json")))
    rom = kernal()
    out = {"ready": ready(ma), "recipes": recipes()}
    codes, extra = control()
    ptrs, tables = key_tables()
    named = check_named_keys(tables, codes)
    coltab = k_at(rom, COLTAB, 16)
    colours = {c: p for p, k in codes.items() if k[0] == "colour" for c in [k[1]]}
    assert sorted(colours) == list(range(16)) and len(colours) == 16
    assert [colours[c] for c in range(16)] == coltab, (colours, coltab)
    out["control"] = {
        "codes": {str(p): {"kind": list(k), "keys": keys_of(tables, p)}
                  for p, k in codes.items()},
        "coltab": coltab, "key_tables": ptrs, "named_keys": named, **extra}
    out["printable"] = printable(m08)
    out["formulas"] = formulas()
    kinds = {}
    for k in codes.values():
        kinds[k[0]] = kinds.get(k[0], 0) + 1
    out["control"]["kinds"] = kinds
    with open(os.path.join(HERE, "measF.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("READY:", out["ready"]["checked"], "registers as the KERNAL left them;",
          len(G.RECIPES), "recipes, each its bits only;", kinds,
          "; keys checked", named, "; printable", out["printable"]["count"],
          "; formulas", out["formulas"]["checked"], "values")


if __name__ == "__main__":
    main()
