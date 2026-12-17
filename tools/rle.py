#!/usr/bin/env python3
"""rle.py -- the book's run-length packer (chapter 13), and its unpacker in
Python; the unpacker in 6502 is unrle, in ch13/gen13.py.

    python3 rle.py pack IN OUT [--load ADDRESS] [--skip N]
    python3 rle.py unpack IN OUT [--skip N]

The packed stream is a row of blocks, each a control byte c and what it
says:

    c = $00-$7f    the next c + 1 bytes, as they are (1-128)
    c = $80-$fe    the next byte, c - $7e times (2-128)
    c = $ff        the end

pack() writes a run for three or more equal bytes and leaves shorter ones
among the bytes copied as they are. With --load the packed file begins with
a load address, as a PRG does; --skip leaves out the first N bytes of the
input (2: a Koala file's own load address).
"""
import argparse

END = 0xFF
RUN_MIN, LONGEST = 3, 128


def pack(data):
    out, lit, i, n = bytearray(), bytearray(), 0, len(data)

    def flush():
        nonlocal lit
        while lit:
            chunk, lit = lit[:LONGEST], lit[LONGEST:]
            out.append(len(chunk) - 1)
            out.extend(chunk)
    while i < n:
        j = i
        while j < n and data[j] == data[i] and j - i < LONGEST:
            j += 1
        if j - i >= RUN_MIN:
            flush()
            out += bytes([0x7E + (j - i), data[i]])
            i = j
        else:
            lit.append(data[i])
            i += 1
    flush()
    out.append(END)
    return bytes(out)


def blocks(packed):
    """the blocks of a stream: [(kind, length)], kind 'copy' or 'run'"""
    out, i = [], 0
    while packed[i] != END:
        c = packed[i]
        if c < 0x80:
            out.append(("copy", c + 1))
            i += c + 2
        else:
            out.append(("run", c - 0x7E))
            i += 2
    return out


def unpack(packed):
    out, i = bytearray(), 0
    while True:
        c = packed[i]
        i += 1
        if c == END:
            return bytes(out)
        if c < 0x80:
            out += packed[i:i + c + 1]
            i += c + 1
        else:
            out += bytes([packed[i]]) * (c - 0x7E)
            i += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("pack", "unpack"))
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--load", type=lambda s: int(s, 0))
    ap.add_argument("--skip", type=int, default=0)
    a = ap.parse_args()
    data = open(a.src, "rb").read()[a.skip:]
    if a.what == "pack":
        out = pack(data)
        assert unpack(out) == data
        if a.load is not None:
            out = bytes([a.load & 255, a.load >> 8]) + out
    else:
        out = unpack(data)
    open(a.dst, "wb").write(out)
    print(f"{a.src}: {len(data)} bytes -> {a.dst}: {len(out)} bytes")


if __name__ == "__main__":
    main()
