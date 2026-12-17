#!/usr/bin/env python3
"""meas06.py -- the measurements of chapter 6, "Where the VIC-II looks".

    python3 meas06.py            (after cap06.py)

Writes meas06.json. The part "versions" changes from computer to computer,
the rest must not. The model of the chapter is tools/vicmem.py: from the
64 KB of RAM that VICE's monitor saved, and the character ROM read from
VICE's installation, it draws the photograph each program should give, and
every photograph is compared with it pixel by pixel. The models of the
reports are below: the PLA's table for $01, and the port's bits for $DD00.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen06 as G                # noqa: E402
import cap06 as C                # noqa: E402
import meas as M                 # noqa: E402
import screen                    # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = re.compile(r"Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+\s*\n"
                  r"(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)


def png(name):
    return os.path.join(SHOTS, name + ".png")


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def report(name):
    return screen.read(png(name))


def hexat(row, col, n=2):
    return int(row[col:col + n], 16)


# --- 6.1 $DD00 ------------------------------------------------------------------
def bank():
    rows = report("bank")
    got = {key: hexat(rows[2 + 2 * i], G.VALUE_COL) for i, (key, _t) in enumerate(G.BANK_ROWS)}
    start = got["start"]
    # the model: bits 0-5 are outputs ($DD02 = %00111111) and read back what
    # was written; bits 6-7 are inputs, the serial bus's CLOCK IN and DATA IN
    outputs = got["dd02"]
    model = {"right1": (start & 0xFC) | 0b10, "right0": start | 0b11}
    assert outputs == 0x3F, outputs
    assert all(got[k] == v for k, v in model.items()), (got, model)
    assert got["wrong0"] & outputs == 0b11, got
    return {"values": got, "bank_at_start": V.bank_of(start),
            "outputs": f"{outputs:08b}", "start_bits": f"{start:08b}",
            "wrong_bits": f"{got['wrong0']:08b}",
            "inputs_changed": f"{(start ^ got['wrong0']) & ~outputs & 0xFF:08b}",
            "outputs_changed": f"{(start ^ got['wrong0']) & outputs & 0xFC:08b}"}


# --- the sweeps: clock of every step, then every photograph against the model ---
def steps(prog):
    """the clock of every step, from the log of the job NAME_again"""
    log = open(os.path.join(SHOTS, prog + "_again.log"), encoding="latin-1").read()
    at = C.address("step", prog)
    return [int(clock) for a, _line, _cyc, clock in STOP.findall(log) if a == at.zfill(4)]


def frame_ok(prog, k, clocks):
    """the photograph of step k is of frame N - 1: the step began before that
    frame and the next began after it"""
    f = C.sweep_frames(prog, k) - 1
    return clocks[k] < f * M.FRAME_PAL and clocks[k + 1] > (f + 1) * M.FRAME_PAL


def screens():
    ram = V.ram(os.path.join(SHOTS, "screens_again.bin"))
    colram = [G.INK] * 1024
    clocks = steps("screens")
    rom_view, ram_view = V.view(ram, 0), V.view(ram, 0, char_rom=False)
    out = []
    for k in range(16):
        shot = V.shot(png(f"screens_{k:02d}"))
        win = V.window_of(shot)
        d018 = k << 4 | 5
        model = V.photo(V.text(rom_view, d018, colram, G.PAPER), G.BORDER_GREY)
        fits = [j for j in range(16)
                if V.wrong(V.text(rom_view, j << 4 | 5, colram, G.PAPER), win) == 0]
        out.append({"step": k, "screen": f"${k * 0x400:04x}", "d018": f"${d018:02x}",
                    "frame": C.sweep_frames("screens", k) - 1,
                    "frame_ok": frame_ok("screens", k, clocks),
                    "wrong": V.wrong(model, shot), "fits": fits,
                    # the screen read from the RAM, the characters still from the ROM
                    "wrong_without_rom": V.wrong(V.text(ram_view, d018, colram, G.PAPER,
                                                        font_view=rom_view), win)})
    labels = {}
    for p in G.LABELLED:
        a = p * 256
        labels[f"${a:04x}"] = bytes(ram[a:a + 16]) == screen_codes(f"{G.LABEL}{p:02x}00 ")
    same = open(png("screens_00"), "rb").read() == open(png("screens_again"), "rb").read()
    return {"steps": out, "labels_in_ram": labels, "again_same": same,
            "step_clocks": clocks[:17]}


def screen_codes(text):
    """ACME's !scr: lower-case letters to 1-26, the rest as they are"""
    return bytes(ord(c) - 0x60 if "a" <= c <= "z" else ord(c) for c in text)


def fonts():
    ram = V.ram(os.path.join(SHOTS, "fonts_again.bin"))
    colram = [G.INK] * 1024
    clocks = steps("fonts")
    rom_view, ram_view = V.view(ram, 0), V.view(ram, 0, char_rom=False)
    made = G.font_transform(V.rom("chargen")[:2048])
    out = []

    def draw(view, ctrl1, d018):
        return V.text(view, d018, colram, G.PAPER) if not ctrl1 & 0x20 else V.bitmap(view, d018)

    for k, (ctrl1, d018) in enumerate(G.FONT_STEPS):
        shot = V.shot(png(f"fonts_{k:02d}"))
        win = V.window_of(shot)
        model = V.photo(draw(rom_view, ctrl1, d018), G.BORDER_GREY)
        fits = [j for j, (c, m) in enumerate(G.FONT_STEPS) if V.wrong(draw(rom_view, c, m), win) == 0]
        base = V.bitmap_base(d018) if ctrl1 & 0x20 else V.char_base(d018)
        out.append({"step": k, "mode": "bitmap" if ctrl1 & 0x20 else "text",
                    "at": f"${base:04x}", "d018": f"${d018:02x}",
                    "frame_ok": frame_ok("fonts", k, clocks),
                    "wrong": V.wrong(model, shot), "fits": fits,
                    "wrong_without_rom": V.wrong(draw(ram_view, ctrl1, d018), win)})
    return {"steps": out, "fonts_in_ram_as_made": bytes(ram[0x2000:0x4000]) == made,
            "again_same": open(png("fonts_00"), "rb").read() == open(png("fonts_again"), "rb").read()}


# --- 6.5 $01 ------------------------------------------------------------------------
def pla(bits, addr):
    """what the processor sees, by the PLA's table: LORAM bit 0, HIRAM bit 1,
    CHAREN bit 2"""
    loram, hiram, charen = bits & 1, bits >> 1 & 1, bits >> 2 & 1
    if addr == 0xA000:
        return "BASIC" if loram and hiram else "RAM"
    if addr == 0xE000:
        return "KERNAL" if hiram else "RAM"
    if not (loram or hiram):
        return "RAM"
    return "I/O" if charen else "CHAR"


def port():
    rows = report("port")
    first = {0xA000: V.rom("basic")[0], 0xD000: V.rom("chargen")[0], 0xE000: V.rom("kernal")[0]}
    out = []
    for v in range(8):
        r = rows[4 + 2 * v]
        got = [hexat(r, c) for c in G.PORT_COLS]
        assert got[0] == 0x30 | v, r
        seen = {}
        for addr, byte in zip(G.PORT_ADDRS, got[1:]):
            what = [w for w, b in (("RAM", G.MARK[addr]),
                                   ("I/O", G.SP0X_VALUE if addr == 0xD000 else None),
                                   ({0xA000: "BASIC", 0xD000: "CHAR", 0xE000: "KERNAL"}[addr],
                                    first[addr])) if b == byte]
            assert len(what) == 1, (v, addr, byte)
            seen[f"${addr:04x}"] = what[0]
        model = {f"${a:04x}": pla(v, a) for a in G.PORT_ADDRS}
        out.append({"value": f"${0x30 | v:02x}", "bits": f"{v:03b}", "read": [f"{b:02x}" for b in got[1:]],
                    "sees": seen, "model": model, "agree": seen == model})
    last = rows[21]
    return {"rows": out, "ddr": f"{hexat(last, G.VALUE_COL):02x}",
            "port": f"{hexat(last, G.VALUE_COL + 3):02x}",
            "rom_first_bytes": {f"${a:04x}": f"{b:02x}" for a, b in first.items()}}


# --- 6.4 Color RAM --------------------------------------------------------------------
def colour():
    rows = report("colour")
    errors = hexat(rows[2], G.VALUE_COL, 4)
    tables = []
    for n in range(3):
        counts = [hexat(rows[6 + 5 * n + k // 8], 5 * (k % 8), 4) for k in range(16)]
        assert sum(counts) == G.READS, counts
        tables.append(counts)
    expect = [v >> 4 for v in G.IDLE_VALUES]
    return {"places": 1024, "wrong_reads": errors, "of": 2048,
            "screen_off": [{"filled": f"${v:02x}", "counts": t, "all_as_model": t[v >> 4] == G.READS}
                           for v, t in zip(G.IDLE_VALUES, tables)],
            "screen_on": {str(i): c for i, c in enumerate(tables[2]) if c},
            "expect_off": expect}


# --- Where it breaks --------------------------------------------------------------------
def sprite_photo(view, d018, n, x, y, colour, wide, tall):
    bits, block = V.sprite(view, d018, n)
    return (bits, x, y, colour, wide, tall), block


def sprites():
    out = {}
    for name, at in G.SPRITE_AT.items():
        ram = V.ram(os.path.join(SHOTS, name + ".bin"))
        shot = V.shot(png(name))
        res = {}
        # the text behind the sprite always from the ROM's characters; the
        # sprite's 63 bytes from the bank with the ROM, or as if it were RAM
        window = V.text(V.view(ram, 0), 0x15, [G.INK] * 1024, G.PAPER)
        for label, rom in (("model", True), ("without_rom", False)):
            view = V.view(ram, 0, char_rom=rom)
            spr, block = sprite_photo(view, 0x15, 0, *G.SPRITE_XY, G.INK, True, True)
            res[label] = V.wrong(V.photo(window, G.BORDER_GREY, [spr]), shot)
        shape_in_ram = bytes(ram[at:at + 63]) == bytes(G.sprite_bytes(G.ROCKET))
        rom_bits = V.rom("chargen")[at - 0x1000:at - 0x1000 + 63] if at < 0x2000 else None
        out[name] = {"at": f"${at:04x}", "block": at // 64, "wrong": res["model"],
                     "wrong_without_rom": res["without_rom"], "shape_in_ram": shape_in_ram,
                     "shown": "the character ROM" if rom_bits else "the shape",
                     "pixels_on": int(V.sprite(V.view(ram, 0), 0x15, 0)[0].sum())}
    return out


# --- 6.6 the layouts ------------------------------------------------------------------------
def regions(m):
    """the places of a layout, as (name, first, last) in the 64 KB"""
    r = [("screen", m["screen"], m["screen"] + 999), ("pointers", m["screen"] + 0x3F8, m["screen"] + 0x3FF),
         ("sprite 0", m["sprites"], m["sprites"] + 62)]
    if m["chars"] is not None:
        r.append(("characters", m["chars"], m["chars"] + 0x7FF))
    if m["bitmap"] is not None:
        r.append(("bitmap", m["bitmap"], m["bitmap"] + 7999))
    return r


def layouts():
    out = {}
    for name, m in G.MAPS.items():
        ram = V.ram(os.path.join(SHOTS, name + ".bin"))
        shot = V.shot(png(name))
        view = V.view(ram, m["bank"])
        d018 = G.d018(m)
        level = None
        if m["chars"] is not None:
            codes, cols = G.scene()
            window = V.text(view, d018, cols, m["background"])
            # the level the program copied to the screen, still at $1000, where
            # the VIC-II of bank 0 sees the character ROM instead
            level = bytes(ram[m["level"]:m["level"] + 1000]) == bytes(codes)
        else:
            window = V.bitmap(view, d018)
        spr, block = sprite_photo(view, d018, 0, *m["sprite_xy"], m["sprite_colour"], False, False)
        wrong = V.wrong(V.photo(window, m["border"], [spr]), shot)
        base = m["bank"] * 0x4000
        reg = regions(m)
        inside = all(base <= a and b < base + 0x4000 for _n, a, b in reg)
        shadow = m["bank"] in (0, 2) and any(a < base + 0x2000 and b >= base + 0x1000 for _n, a, b in reg)
        overlaps = [(n1, n2) for i, (n1, a1, b1) in enumerate(reg) for n2, a2, b2 in reg[i + 1:]
                    if a1 <= b2 and a2 <= b1 and {n1, n2} != {"screen", "pointers"}]
        out[name] = {"bank": m["bank"], "d018": f"${d018:02x}", "block": block, "wrong": wrong,
                     "inside_bank": inside, "in_rom_shadow": shadow, "overlaps": overlaps,
                     "level_in_ram": level,
                     "regions": [(n, f"${a:04x}", f"${b:04x}") for n, a, b in reg]}
        assert wrong == 0 and inside and not shadow and not overlaps, out[name]
    return out


def main():
    out = {"versions": versions(), "bank": bank(), "screens": screens(), "fonts": fonts(),
           "port": port(), "colour": colour(), "sprites": sprites(), "layouts": layouts()}
    for s in out["screens"]["steps"] + out["fonts"]["steps"]:
        assert s["wrong"] == 0 and s["fits"] == [s["step"]] and s["frame_ok"], s
    assert all(out["screens"]["labels_in_ram"].values())
    assert out["fonts"]["fonts_in_ram_as_made"]
    assert all(r["agree"] for r in out["port"]["rows"])
    assert out["colour"]["wrong_reads"] == 0
    assert all(t["all_as_model"] for t in out["colour"]["screen_off"])
    assert all(s["wrong"] == 0 for s in out["sprites"].values())
    with open(os.path.join(HERE, "meas06.json"), "w") as f:
        json.dump(out, f, indent=1, default=int)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions", "screens", "fonts")},
                     indent=1, default=int)[:3000])
    for s in out["screens"]["steps"]:
        print("screen", s["screen"], s["wrong"], s["fits"], s["wrong_without_rom"])
    for s in out["fonts"]["steps"]:
        print("font", s["mode"], s["at"], s["wrong"], s["fits"], s["wrong_without_rom"])


if __name__ == "__main__":
    main()
