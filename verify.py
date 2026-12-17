#!/usr/bin/env python3
"""verify.py -- the repository checks its own promise.

Every program the book prints is here as a source and as the bytes it
became. This script assembles every .asm with ACME in a temporary folder
and compares the result, byte for byte, with the program file beside the
source: the .prg, or, for a source with a .bin of the same name beside it
(day0/cover.asm, the four instructions on the front cover), the .bin,
assembled in ACME's plain format, with no load address. Every BASIC
program, a .bas (from chapter 4 on), it hands to petcat, and compares the
result with the _bas.prg beside it. Nothing in the repository is changed.

    python3 verify.py            every folder
    python3 verify.py ch02 ch03  only these

The folders: every chapter (chNN), every appendix (appX), day0 (the first
day of work on the book) and instr (the cycle instrument). What it needs:
acme, version 0.97 (chapter 3), and for the BASIC programs petcat, which
comes with VICE; where petcat is missing they are counted as skipped."""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def folders(only):
    for d in sorted(os.listdir(ROOT)):
        full = os.path.join(ROOT, d)
        if os.path.isdir(full) and (d.startswith(("ch", "app")) or d in ("day0", "instr")) \
                and (not only or d in only):
            yield d, full


def main():
    only = set(sys.argv[1:])
    acme, petcat = shutil.which("acme"), shutil.which("petcat")
    if not acme:
        sys.exit("acme not found: install ACME 0.97 (chapter 3)")
    same = diff = skipped = 0
    for name, full in folders(only):
        tmp = tempfile.mkdtemp(prefix="verify-")
        try:
            # vic.inc, stub.inc, and the data files a source takes in whole with
            # !binary: glyphs and bitmaps (.bin), pictures (.koa, .fli) and packed
            # ones (.rle), a song (.sid) and packed programs (.pak)
            for f in os.listdir(full):
                if f.endswith((".inc", ".bin", ".koa", ".fli", ".rle", ".sid", ".pak")):
                    shutil.copy(os.path.join(full, f), tmp)
            for f in sorted(os.listdir(full)):
                src = os.path.join(full, f)
                if f.endswith(".asm"):
                    kind = "bin" if os.path.exists(src[:-4] + ".bin") else "prg"
                    ref = src[:-4] + "." + kind
                    out = os.path.join(tmp, "out", f[:-4] + "." + kind)
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    shutil.copy(src, tmp)
                    r = subprocess.run([acme, "-f", "cbm" if kind == "prg" else "plain",
                                        "-o", out, f], cwd=tmp, capture_output=True, text=True)
                elif f.endswith(".bas"):
                    if not petcat:
                        skipped += 1
                        continue
                    ref = src[:-4] + "_bas.prg"
                    out = os.path.join(tmp, "out", f[:-4] + "_bas.prg")
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    r = subprocess.run([petcat, "-w2", "-o", out, "--", src],
                                       capture_output=True, text=True)
                else:
                    continue
                if r.returncode == 0 and os.path.exists(ref) and sha(ref) == sha(out):
                    same += 1
                else:
                    diff += 1
                    print(f"DIFFERENT  {name}/{f}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{same + diff} programs, {diff} different"
          + (f", {skipped} skipped (no petcat)" if skipped else ""))
    sys.exit(1 if diff else 0)


if __name__ == "__main__":
    main()
