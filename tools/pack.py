#!/usr/bin/env python3
"""pack.py -- the book's packer (chapter 30): a program's bytes made
smaller, for a routine of fifty-odd bytes to unpack on the C64 itself.

    python3 pack.py IN.prg OUT.pak [--report]

The packed bytes are a list of pieces, read from the start; the unpacking
routine writes from the program's load address upward:

    $00-$7F n      n + 1 bytes follow, to be copied as they are (1-128)
    $80-$FE n lo hi
                   n - $80 + 3 bytes (3-129) copied from what is already
                   written, (lo + 256 hi) bytes back
    $FF            the end

A copy from what is already written is the whole trick: a run of zeros is
a byte, then a copy of itself one byte back; a second line of the same
colour is a copy of the first. The packer looks, at each place, for the
longest copy it can make (up to 129 bytes, from anywhere before), and
takes it if it is three bytes or more; else the byte goes into a run of
bytes as they are. Nothing is random: the same bytes give the same packed
bytes.

OUT.pak holds no load address: the program that unpacks it knows where the
bytes go. unpack() is the routine in Python, the same steps as the 6502's,
and the packer checks every file against it before writing.
"""
import argparse
import sys

MIN, MAX = 3, 129               # a copy's length
LIT = 128                       # bytes in a run as they are, at most
END = 0xFF
WINDOW = 0xFFFF                 # how far back a copy may come from


def pack(data):
    data = bytes(data)
    n = len(data)
    heads = {}                  # three bytes -> the places they start, newest last
    out, lit = bytearray(), bytearray()

    def flush():
        while lit:
            k = min(len(lit), LIT)
            out.append(k - 1)
            out.extend(lit[:k])
            del lit[:k]

    i = 0
    while i < n:
        best, where = 0, 0
        key = data[i:i + 3]
        if len(key) == 3:
            for j in reversed(heads.get(key, [])):
                if i - j > WINDOW:
                    break
                k = 0
                while k < MAX and i + k < n and data[j + k] == data[i + k]:
                    k += 1
                if k > best:
                    best, where = k, j
                    if k == MAX:
                        break
        if best >= MIN:
            flush()
            d = i - where
            out += bytes([0x80 + best - MIN, d & 0xFF, d >> 8])
            step = best
        else:
            lit.append(data[i])
            step = 1
        for p in range(i, i + step):
            if p + 3 <= n:
                heads.setdefault(data[p:p + 3], []).append(p)
        i += step
    flush()
    out.append(END)
    packed = bytes(out)
    assert unpack(packed) == data
    return packed


def unpack(packed):
    out, i = bytearray(), 0
    while True:
        t = packed[i]
        i += 1
        if t == END:
            return bytes(out)
        if t < 0x80:
            out += packed[i:i + t + 1]
            i += t + 1
        else:
            k = t - 0x80 + MIN
            d = packed[i] | packed[i + 1] << 8
            i += 2
            for _ in range(k):
                out.append(out[-d])


def counts(packed):
    """(runs as they are, their bytes, copies, their bytes)"""
    i, r, rb, c, cb = 0, 0, 0, 0, 0
    while packed[i] != END:
        t = packed[i]
        if t < 0x80:
            r, rb = r + 1, rb + t + 1
            i += t + 2
        else:
            c, cb = c + 1, cb + t - 0x80 + MIN
            i += 3
    return r, rb, c, cb


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("prg")
    ap.add_argument("pak")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    prg = open(a.prg, "rb").read()
    data = prg[2:]
    packed = pack(data)
    open(a.pak, "wb").write(packed)
    if a.report:
        r, rb, c, cb = counts(packed)
        print(f"{a.prg}: {len(data)} bytes from ${prg[0] | prg[1] << 8:04x}, packed "
              f"{len(packed)} ({100 * len(packed) / len(data):.0f}%): {r} runs as they are "
              f"({rb} bytes), {c} copies ({cb} bytes)")


if __name__ == "__main__":
    sys.exit(main())
