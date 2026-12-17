#!/usr/bin/env python3
"""measG.py -- everything appendix G says, measured: measG.json.

    python3 measG.py          (after genG.py, ACME and capG.py)

  * recoil: every file genG.py wrote, and the Koala file it began from,
    handed to RECOIL's recoil2png (setup/setup_build.sh builds it): the
    picture RECOIL draws against the one tools/formats.py's model draws,
    pixel by pixel. RECOIL's palette for the C64 is the book's own (pepto),
    so its PNG reads back as colour numbers like a photograph. An FLI comes
    back 296 pixels wide: RECOIL leaves out the three columns the chip
    spoils (chapter 34);
  * unread: in each format, the bytes that are no part filled with $FF:
    RECOIL must draw the same picture;
  * lengths: FLI Designer's file 191 bytes longer, AFLI-editor's one byte
    longer, and the book's own .fli as it is;
  * book: the Koala files of chapters 13 and 35 through RECOIL, against
    mcconv.py's decode; chapter 34's five FLI files, written as FLI
    Designer or AFLI-editor files, through RECOIL, against chapter 34's
    photographs;
  * viewers: capG.py's four photographs against vicmem's model of the
    memory the monitor saved, and against the file; the file in the RAM at
    its load address; how long LOAD took;
  * sources: formats.py against the Codebase64 wiki, the C64-Wiki and
    VICE's own two writers (listed.py; VICE's source from VICE_SRC or
    /opt/src/vice-3.10);
  * packing: the two packed formats against the book's two packers;
  * cli: formats.py run from the shell on four of its files, back to the
    files of chapters 13 and 34 and to colours.art, byte for byte;
  * tools: every tool's options, read from its own parser, and the options
    its docstring names.
"""
import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import formats as F             # noqa: E402
import vicmem as V              # noqa: E402
import meas as M                # noqa: E402
import mcconv as MC             # noqa: E402
import rle as RLE               # noqa: E402
import pack as PACK             # noqa: E402
import genG as G                # noqa: E402
import capG as C                # noqa: E402
import listed as LST            # noqa: E402

SHOTS = os.path.join(HERE, "shots")
BUG = 3 * 8                     # RECOIL's FLI leaves out the first three columns
STOP = re.compile(r"Stop on\s+exec ([0-9a-f]{4})\)\s+\d+/\$[0-9a-f]+,\s+\d+/\$[0-9a-f]+\s*\n"
                  r"\.C:[0-9a-f]{4}[^\n]*?\s(\d+)\s*\n")
TOOL_NAMES = ["mcconv", "fliconv", "rle", "pack", "glyphs", "sprites", "grey", "vicecap",
              "holdjoy", "formats"]
BOOK_KOALA = [os.path.join("ch13", n) for n in ("sunset.koa", "sunset_fixed.koa",
                                                "sunset_flat.koa", "landscape.koa")] + \
             [os.path.join("ch35", n) for n in ("dither.koa", "flicker_a.koa", "flicker_b.koa",
                                                "interlace_a.koa", "interlace_b.koa",
                                                "mixed.koa", "planet.koa")]
BOOK_FLI = ["fli", "afli", "flibug", "koala", "lines"]
PADDED = {"fd2": 17409, "afl": 16386}  # the lengths of Codebase64's load ranges


def recoil2png():
    for cand in (os.environ.get("RECOIL2PNG"), shutil.which("recoil2png")):
        if cand and os.path.exists(cand):
            return cand
    sys.exit("recoil2png not found: run setup/setup_build.sh, or set RECOIL2PNG")


def recoil(data, ext):
    """RECOIL's picture of the bytes, as colour numbers; None if it refuses"""
    with tempfile.TemporaryDirectory() as td:
        src, out = os.path.join(td, "in." + ext), os.path.join(td, "out.png")
        open(src, "wb").write(data)
        r = subprocess.run([recoil2png(), "-o", out, src], capture_output=True)
        if r.returncode or not os.path.exists(out):
            return None
        return V.shot(out)


def model(pic, hires_fli=False):
    a = F.colours(pic, hires_fli)
    return a[:, BUG:] if F.FORMATS[pic["format"]]["mode"] in ("fli", "afli") else a


def files():
    out = {name: open(os.path.join(HERE, name), "rb").read() for name in G.FILES}
    out["landscape.koa"] = open(G.KOALA, "rb").read()
    return out


def fmt_of(name):
    return F.by_extension(name)


def recoil_all():
    res = {}
    for name, data in files().items():
        fmt = fmt_of(name)
        pic = F.read(data, fmt)
        r = recoil(data, F.FORMATS[fmt]["ext"][0])
        m = model(pic)
        assert r is not None and r.shape == m.shape, name
        res[name] = {"format": fmt, "bytes": len(data), "width": r.shape[1],
                     "wrong": V.wrong(r, m)}
        assert res[name]["wrong"] == 0, name
    return res


def unread():
    """the bytes of a format that are no part, filled with $FF"""
    res = {}
    for name, data in files().items():
        fmt = fmt_of(name)
        f = F.FORMATS[fmt]
        if "packs" in f:
            continue
        used = np.zeros(f["size"] - 2, bool)
        for part, (off, n) in F.layout(fmt).items():
            if part == "screens":
                for k in range(F.SCREENS):
                    used[off + F.STRIDE * k: off + F.STRIDE * k + 1000] = True
            else:
                used[off:off + n] = True
        body = np.frombuffer(data[2:], np.uint8).copy()
        assert (body[~used] == 0).all(), name          # formats.py writes zeros there
        body[~used] = 0xFF
        r = recoil(data[:2] + body.tobytes(), f["ext"][0])
        spans, k = [], 0
        idx = np.nonzero(~used)[0]
        while k < len(idx):
            j = k
            while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
                j += 1
            spans.append([int(idx[k]) + f["load"], int(idx[j]) + f["load"]])
            k = j + 1
        res[fmt] = {"unread": int((~used).sum()), "spans": spans,
                    "wrong": V.wrong(r, model(F.read(data, fmt)))}
        assert res[fmt]["wrong"] == 0, fmt
    return res


def lengths():
    res = {}
    for name in ("fli.fd2", "afli.afl"):
        data = open(os.path.join(HERE, name), "rb").read()
        fmt = fmt_of(name)
        longer = data + bytes(PADDED[fmt] - len(data))
        r = recoil(longer, fmt)
        res[fmt] = {"bytes": len(data), "longer": len(longer),
                    "refused": r is None,
                    "wrong": None if r is None else V.wrong(r, model(F.read(data, fmt)))}
    assert res["fd2"]["wrong"] == 0 and res["afl"]["refused"]
    book = open(os.path.join(ROOT, "ch34", "fli.fli"), "rb").read()
    r = recoil(book, "fli")
    m = model(F.read(book, "fli"))
    res["book_fli"] = {"bytes": len(book), "width": r.shape[1],
                       "wrong": V.wrong(r, m), "pixels": int(m.size)}
    r2 = recoil(book[:-1], "fli")
    res["book_fli_short"] = {"bytes": len(book) - 1, "wrong": V.wrong(r2, m)}
    assert res["book_fli"]["wrong"] > 0 and res["book_fli_short"]["wrong"] == 0
    return res


def book():
    res = {"koala": {}, "fli": {}}
    for rel in BOOK_KOALA:
        data = open(os.path.join(ROOT, rel), "rb").read()
        r = recoil(data, "koa")
        res["koala"][rel] = V.wrong(r, np.repeat(MC.decode(data), 2, axis=1))
        assert res["koala"][rel] == 0, rel
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    for n in BOOK_FLI:
        data = open(os.path.join(ROOT, "ch34", n + ".fli"), "rb").read()
        pic = F.read(data, "fli")
        fmt = "afl" if n == "afli" else "fd2"
        new, lost, _given = F.convert(pic, fmt)
        out = F.write(new)
        r = recoil(out, fmt)
        shot = V.shot(os.path.join(ROOT, "ch34", "shots", n + ".png"))
        a = shot[y0:y0 + 200, x0 + BUG:x0 + 320]
        bad = r != a
        rows = sorted({int(y) for y in np.nonzero(bad.any(1))[0]})
        # where they differ: pair 00 of a multicolour file (the background)?
        mine = model(pic, n == "afli")
        res["fli"][n] = {"format": fmt, "background": pic["background"], "lost": lost,
                         "wrong": int(bad.sum()), "rows": [rows[0], rows[-1]] if rows else [],
                         "rows_n": len(rows),
                         "background_pixels": int(((mine == pic["background"]) & bad).sum())}
    f = res["fli"]
    assert f["fli"]["wrong"] == f["afli"]["wrong"] == f["flibug"]["wrong"] == 0
    assert f["koala"]["wrong"] == f["koala"]["background_pixels"] > 0
    assert f["lines"]["rows"] == [197, 199] and f["lines"]["wrong"] > 0
    return res


def viewers():
    res = {}
    for fmt, name in G.VIEWERS.items():
        job = "view_" + fmt
        ram = V.ram(os.path.join(SHOTS, job + ".bin"))
        col = [b & 15 for b in open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()[2:]]
        vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()[2:]
        cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()[2:]
        win, _fg = V.display(V.view(ram, V.bank_of(cia[0])), col, vic[0x11], vic[0x16],
                             vic[0x18], vic[0x21:0x25])
        a = V.shot(os.path.join(SHOTS, job + ".png"))
        data = files()[name]
        pic = F.read(data, fmt)
        load = F.FORMATS[fmt]["load"]
        lab = C.labels(job)
        log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
        stops = {}
        for adr, clock in STOP.findall(log):
            stops.setdefault(int(adr, 16), int(clock))
        cycles = stops[lab["load_end"]] - stops[lab["load"]]
        p = G.plan(fmt)
        res[fmt] = {"file": name, "bytes": len(data), "border": vic[0x20] & 15,
                    "photo_vs_memory": V.wrong(V.photo(win, vic[0x20] & 15), a),
                    "photo_vs_file": V.wrong(V.photo(F.colours(pic), pic.get("border", 0)), a),
                    "in_ram": ram[load:load + len(data) - 2] == data[2:],
                    "copy": p["copy"], "bank": p["bank"], "d018": vic[0x18],
                    "load_cycles": cycles,
                    "bytes_per_second": round((len(data) - 2) * M.CLOCK_PAL / cycles),
                    "done_frame": stops[lab["done"]] // M.FRAME_PAL}
        r = res[fmt]
        assert r["photo_vs_memory"] == r["photo_vs_file"] == 0 and r["in_ram"], fmt
    return res


def blocks():
    """the d64's directory: blocks of each file"""
    c1541 = shutil.which("c1541")
    out = subprocess.run([c1541, "-attach", os.path.join(HERE, "pictures.d64"), "-list"],
                         capture_output=True, text=True).stdout
    return {m.group(2): int(m.group(1)) for m in re.finditer(r'^(\d+)\s+"([^"]+)"\s+prg', out, re.M)}


def vice_src():
    for cand in (os.environ.get("VICE_SRC"), "/opt/src/vice-3.10"):
        if cand and os.path.isdir(cand):
            return cand
    sys.exit("VICE's source not found: run setup/setup_build.sh, or set VICE_SRC")


def vice_writers():
    d = os.path.join(vice_src(), "src", "gfxoutputdrv")
    res = {}
    for fmt, src, names in (("koala", "koaladrv.c", {"BITMAP_OFFSET": "bitmap",
                                                      "SCREENRAM_OFFSET": "screen",
                                                      "VIDEORAM_OFFSET": "colour",
                                                      "BGCOLOR_OFFSET": "background"}),
                            ("art", "artstudiodrv.c", {"BITMAP_OFFSET": "bitmap",
                                                        "VIDEORAM_OFFSET": "screen"})):
        text = open(os.path.join(d, src), encoding="latin-1").read()
        defs = {k: eval(v, {}) for k, v in re.findall(          # noqa: S307
            r"#define\s+(\w+)\s+([0-9xa-fA-F+ ]+?)\s*$", text, re.M)}
        size = next(v for k, v in defs.items() if k.endswith("_SIZE"))
        lo, hi = re.findall(r"filebuffer\[0\] = (0x[0-9a-f]+);\s*filebuffer\[1\] = (0x[0-9a-f]+);",
                            text)[0]
        load = int(lo, 16) | int(hi, 16) << 8
        parts = {names[k]: defs[k] - 2 for k in names}
        f = F.FORMATS[fmt]
        agree = (size == f["size"] and load == f["load"]
                 and all(F.layout(fmt)[p][0] == off for p, off in parts.items()))
        res[fmt] = {"file": src, "size": size, "load": load, "parts": parts, "agree": agree}
        assert agree, fmt
    return res


def sources():
    res = {"codebase64": {}, "c64wiki": {}}
    for fmt, (title, parts) in LST.CODEBASE64.items():
        f = F.FORMATS[fmt]
        ours = {"load": (f["load"], f["load"] + f["size"] - 3)}
        for part, (off, n) in F.layout(fmt).items():
            end = off + (F.STRIDE * (F.SCREENS - 1) + 1000 if part == "screens" else n) - 1
            ours[part] = (f["load"] + off, f["load"] + end)
        rows = []
        for name, (a, b) in parts.items():
            part = "load" if name == "load" else LST.PART[name]
            oa, ob = ours[part]
            rows.append({"name": name, "listed": [a, b], "ours": [oa, ob],
                         "agree": (a, b) == (oa, ob)})
        res["codebase64"][fmt] = {"title": title, "rows": rows}
    bl = blocks()
    for fmt, w in LST.C64WIKI.items():
        name = next(n for n in G.FILES if fmt_of(n) == fmt)
        f = F.FORMATS[fmt]
        lay = F.layout(fmt)
        res["c64wiki"][fmt] = {
            "screen": w["Screen-RAM"] == (f["load"] + lay["screen"][0],
                                          f["load"] + lay["screen"][0] + 999),
            "bitmap": w["Bitmap"] == (f["load"] + lay["bitmap"][0],
                                      f["load"] + lay["bitmap"][0] + 7999),
            "bytes": w["bytes"] == f["size"] - 2, "blocks": w["blocks"] == bl[name]}
        assert all(res["c64wiki"][fmt].values())
    res["blocks"] = bl
    return res


def packing():
    res = {}
    for name in ("landscape.gg", "colours.jj"):
        data = open(os.path.join(HERE, name), "rb").read()
        fmt = fmt_of(name)
        body = F.unpack(data[2:], F.body_size(fmt))[0]
        r = RLE.pack(body)
        p = PACK.pack(body)
        assert RLE.unpack(r) == body and PACK.unpack(p) == body
        runs = len(re.findall(rb"\xfe", data[2:]))
        res[name] = {"unpacked": len(body), "packed": len(data) - 2, "rle": len(r),
                     "pack": len(p), "escapes": runs}
    return res


def cli():
    """formats.py from the shell, back to the files the book began from"""
    border = str(G.colours_picture()["border"])
    cases = [("landscape.ocp", "koa", [], G.KOALA),
             ("colours.jj", "art", ["--border", border], os.path.join(HERE, "colours.art")),
             ("fli.fd2", "fli", [], G.FLI["fli"]), ("afli.afl", "fli", [], G.FLI["afli"])]
    res = []
    with tempfile.TemporaryDirectory() as td:
        for src, ext, extra, want in cases:
            out = os.path.join(td, "out." + ext)
            r = subprocess.run([sys.executable, os.path.join(TOOLS, "formats.py"),
                                os.path.join(HERE, src), out] + extra,
                               capture_output=True, text=True)
            same = r.returncode == 0 and open(out, "rb").read() == open(want, "rb").read()
            res.append({"from": src, "to": ext, "options": extra,
                        "same_as": os.path.relpath(want, ROOT), "same": same})
    assert all(c["same"] for c in res)
    return res


class Got(Exception):
    pass


def parser_of(name):
    """the tool's parser, as main() builds it: parse_args stops it"""
    mod = importlib.import_module(name)
    keep, argv = argparse.ArgumentParser.parse_args, sys.argv

    def grab(self, *a, **k):
        raise Got(self)
    argparse.ArgumentParser.parse_args = grab
    sys.argv = [name + ".py"]
    try:
        mod.main()
    except Got as g:
        return mod, g.args[0]
    finally:
        argparse.ArgumentParser.parse_args, sys.argv = keep, argv
    raise AssertionError(name + ": main() never parsed its arguments")


def options():
    res = {}
    for name in TOOL_NAMES:
        mod, p = parser_of(name)
        opts = []
        for a in p._actions:
            if isinstance(a, argparse._HelpAction):
                continue
            opts.append({"names": a.option_strings or [a.dest],
                         "positional": not a.option_strings,
                         "flag": isinstance(a, argparse._StoreTrueAction),
                         "optional": a.nargs == "?",
                         "default": a.default if not isinstance(a.default, bool) else None,
                         "choices": list(a.choices) if a.choices else None,
                         "metavar": a.dest})
        named = set(re.findall(r"(?<![\w-])(--[a-z][\w-]*|-[a-z])(?![\w-])", mod.__doc__))
        have = {s for o in opts for s in o["names"] if s.startswith("-")}
        res[name] = {"options": opts, "doc_only": sorted(named - have),
                     "parser_only": sorted(have - named),
                     "first": mod.__doc__.strip().splitlines()[0]}
        assert named == have, (name, named ^ have)
    return res


def inventory():
    """every .py of tools/, with or without options"""
    out = {}
    for f in sorted(os.listdir(TOOLS)):
        if f.endswith(".py"):
            text = open(os.path.join(TOOLS, f)).read()
            out[f[:-3]] = {"argparse": "argparse" in text, "main": "__main__" in text}
    assert {n for n, v in out.items() if v["argparse"]} == set(TOOL_NAMES)
    return out


def main():
    out = {"recoil": recoil_all(), "unread": unread(), "lengths": lengths(),
           "book": book(), "viewers": viewers(), "vice": vice_writers(),
           "sources": sources(), "packing": packing(), "cli": cli(), "options": options(),
           "inventory": inventory(),
           "versions": {"recoil": subprocess.run([recoil2png(), "--version"],
                                                 capture_output=True, text=True).stdout.strip()}}
    with open(os.path.join(HERE, "measG.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print("measG.json:", len(out["recoil"]), "files through RECOIL,",
          len(out["options"]), "tools")


if __name__ == "__main__":
    main()
