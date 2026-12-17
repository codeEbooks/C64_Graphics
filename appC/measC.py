#!/usr/bin/env python3
"""measC.py -- appendix C: the numbers of the memory maps and of $D018.

    python3 measC.py

The new ones come from shots/looks.json (capC.py): on each of VICE's seven
C64s, 1,024 pictures of looks.prg, each compared with tools/vicmem.py's
picture for every value of $D018 in the same mode and bank. From them:

  * every picture is vicmem's for the program's own value, pixel for pixel
    (asserted, on every machine);
  * in text mode no other value draws it: a value names one screen and one
    set, and no two values the same pair (asserted, for all 128 values);
  * in bitmap mode exactly four values draw it, the four that differ only
    in bits 1 and 2: the bitmap takes bit 3 alone (asserted);
  * the character ROM: the pictures that vicmem gets wrong without it are
    exactly those of banks 0 and 2 whose screen, set or bitmap takes in
    $1000-$1FFF of the bank (asserted).

The old ones were measured by chapter 6 (the banks and $DD00, the 6510's
port, the sprites' blocks, the Color RAM, the three layouts) and are read
from ch06/meas06.json; the KERNAL's and BASIC's pointers after start-up
from the RAM chapter 6 saved (ch06/shots/*.bin), the same in every copy. Last, the
values of $D018 the book's programs load as numbers, from the repository's
sources: every STA to $D018 after an LDA # of a number, with the chapters
that do it. Everything goes to measC.json.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import vicmem as VM             # noqa: E402
import capC as C                # noqa: E402
import genC as G                # noqa: E402

ROM_FIRST, ROM_LAST = 0x1000, 0x1FFF    # where banks 0 and 2 show the ROM
TXTTAB, MEMSIZ = 0x2B, 0x37             # BASIC's zero page: the program's start,
                                        # the top of its memory
MEMSTR, HIBASE = 0x281, 0x288           # the KERNAL's: the bottom of memory, and
                                        # the screen's page
ROM_BANKS = (0, 2)


def load(rel):
    return json.load(open(os.path.join(ROOT, rel)))


def touches_rom(lo, hi):
    return lo <= ROM_LAST and hi >= ROM_FIRST


def needs_rom(bank, x):
    """does the picture of X in this bank take anything from $1000-$1FFF?"""
    if bank not in ROM_BANKS:
        return False
    ctrl1, d018 = C.value(x)
    s = VM.screen_base(d018)
    if touches_rom(s, s + 999):
        return True
    if ctrl1 & 0x20:
        b = VM.bitmap_base(d018)
        return touches_rom(b, b + 7999)
    c = VM.char_base(d018)
    return touches_rom(c, c + 0x7FF)


def bitmap_twins(x):
    """the X of the values that differ from X's only in bits 1-2 of $D018"""
    return sorted((x & ~0x03) | k for k in range(4))


def book_values():
    """value -> chapters: every LDA #n followed within three lines by STA
    MEMPTR or STA $D018, in the sources of the chapters and appendices"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "*", "*.asm"))):
        d = os.path.basename(os.path.dirname(f))
        if not d.startswith("ch"):
            continue
        lines = open(f, errors="replace").read().splitlines()
        for i, line in enumerate(lines):
            if not re.match(r"\s*(?:\S+\s+)?sta\s+(MEMPTR|\$d018)\s*(;|$)", line, re.I):
                continue
            for j in range(i - 1, max(i - 4, -1), -1):
                k = re.match(r"\s*(?:\S+\s+)?lda\s+#(\$[0-9a-fA-F]+|%[01]+|\d+)\s*(;|$)",
                             lines[j])
                if k:
                    v = k.group(1)
                    v = int(v[1:], 16) if v[0] == "$" else int(v[1:], 2) if v[0] == "%" \
                        else int(v)
                    out.setdefault(v, set()).add(int(d[2:]))
                    break
    return {f"{v:02x}": sorted(c) for v, c in sorted(out.items())}


def main():
    looks = json.load(open(os.path.join(HERE, "shots", "looks.json")))
    assert list(looks) == C.MACHINES, list(looks)
    rom = {}
    for machine, r in looks.items():
        p = r["passes"]
        assert len(p) == C.PASSES and r["colram"] == [G.INK]
        for n, (wrong, fits, without) in enumerate(p):
            bank, x = divmod(n, C.VALUES)
            assert wrong == 0, (machine, n)
            assert fits == ([x] if x < 128 else bitmap_twins(x)), (machine, n, fits)
            assert (without > 0) == needs_rom(bank, x), (machine, n, without)
            if without:
                rom.setdefault(bank, set()).add(x)
    pictures = len(looks) * C.PASSES
    # the table: row s (the screen), column c (the set); bitmap: column b
    text = [[(s << 4) | (c << 1) for c in range(8)] for s in range(16)]
    bitmap = [[(s << 4) | (b << 3) for b in range(2)] for s in range(16)]
    for s in range(16):
        for c in range(8):
            v = text[s][c]
            assert VM.screen_base(v) == s * 0x400 and VM.char_base(v) == c * 0x800
        for b in range(2):
            assert VM.bitmap_base(bitmap[s][b]) == b * 0x2000
    # the KERNAL's and BASIC's pointers after start-up, from chapter 6's saved RAM
    starts = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "ch06", "shots", "*.bin"))):
        ram = VM.ram(f)
        word = lambda a: ram[a] | ram[a + 1] << 8     # noqa: E731
        starts[os.path.basename(f)] = dict(txttab=word(TXTTAB), memstr=word(MEMSTR),
                                           memsiz=word(MEMSIZ), hibase=ram[HIBASE])
    kernal = list(starts.values())[0]
    assert starts and all(v == kernal for v in starts.values()), starts
    vic = {}
    for line in open(os.path.join(ROOT, "vic.inc")):
        k = re.match(r"(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if k:
            vic[k.group(1)] = int(k.group(2), 16)
    io = dict(vic=vic["VIC"], colram=vic["COLRAM"], cia1=vic["CIA1PRA"], cia2=vic["CIA2PRA"])
    rom_text = sorted({x for b in rom.values() for x in b if x < 128})
    rom_bitmap = sorted({x for b in rom.values() for x in b if x >= 128})
    assert set(rom) == set(ROM_BANKS) and all(rom[b] == rom[ROM_BANKS[0]] for b in rom)
    m06 = load("ch06/meas06.json")
    # where the processor finds the ROMs and the I/O: chapter 6 read the first
    # byte of each at these addresses; the sizes are those of VICE's ROM files
    first = {k: int(a[1:], 16) for k, a in (("basic", "$a000"), ("chargen", "$d000"),
                                            ("kernal", "$e000"))}
    roms = {k: [a, a + len(VM.rom(k)) - 1] for k, a in first.items()}
    for k, a in first.items():
        assert f"{VM.rom(k)[0]:02x}" == m06["port"]["rom_first_bytes"][f"${a:04x}"]
    out = dict(
        machines={k: dict(model=v["model"], window=v["window"], ram=v["ram"])
                  for k, v in looks.items()},
        pictures=pictures, per_machine=C.PASSES,
        text=text, bitmap=bitmap,
        rom_banks=list(ROM_BANKS), rom_text=[(x << 1) & 0xFE for x in rom_text],
        rom_bitmap=sorted({(x << 1) & 0xFE for x in rom_bitmap}),
        bank_bits=G.BANK_BITS, roms=roms, kernal=kernal, dumps=len(starts), io=io,
        bank=m06["bank"], port=m06["port"], layouts=m06["layouts"],
        sprites=m06["sprites"],
        colour={k: m06["colour"][k] for k in ("places", "wrong_reads", "of")},
        screens=len(m06["screens"]["steps"]), fonts=len(m06["fonts"]["steps"]),
        book=book_values())
    with open(os.path.join(HERE, "measC.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print(pictures, "pictures,", len(out["rom_text"]), "text values and",
          len(out["rom_bitmap"]), "bitmap values need the ROM in banks 0 and 2;",
          len(out["book"]), "values in the book's sources")


if __name__ == "__main__":
    main()
