#!/usr/bin/env python3
"""cap32.py -- the performances, photographs and logs of chapter 32.

    python3 cap32.py [JOB...]

Every job is a program played as a person would play it, with
tools/perform.py: a joystick held and keys typed at chosen passes of the
editor's main loop. The performance is written here, pass by pass, by a
Player that plays it to the model (editor32.py) as it writes it, to know
when a held joystick has reached the end of a run of pixels; meas32.py then
holds what VICE did to what the model does with the same performance.

A job runs twice. The first run saves, at the start of every pass, the
editor's screen, Color RAM, the VIC-II's registers and the frames with
their settings (shots/JOB_dumps.bin.gz, its layout in shots/JOB.json), and
the clock of every pass and of the routines it calls, from the CPU's
history at each checkpoint (shots/JOB_trace.txt.gz: address, clock and
opcode of the instruction before the stop); its log is shots/JOB.log.gz.
At each marked pass it also saves the 16 KB of bank 0 the VIC-II sees and
the I/O at $D000-$DBFF (shots/JOB_MARK_ram.bin.gz, _io.bin.gz), from which
meas32.py paints the photograph again. A photograph is named by a mark, the pass at
whose start the editor shows what the photograph shows: the second run
stops at the end of the frame in which that pass starts, a frame drawn
entirely after the pass before it, which is always a quiet one (mark()
waits). Jobs with a disk start from a blank one, made with c1541, with
the files the job needs written to it; the disk after the first run is kept
(shots/JOB.d64).
"""
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import perform as P              # noqa: E402
import sprites as S              # noqa: E402
import vicecap as V              # noqa: E402
import editor32 as E             # noqa: E402
import gen32 as G                # noqa: E402

FRAME = V.FRAME["pal"]
SHOTS = os.path.join(HERE, "shots")
START = 4                       # passes left alone before the hands start
GAP = 2                         # passes from one key to the next
SPACE, RETURN = 0x20, G.RETURN
CRSR = {"up": 0x91, "down": 0x11, "left": 0x9D, "right": 0x1D}
F1, F3, F5, F7 = 0x85, 0x86, 0x87, 0x88
RUN_MIN = 4                     # a run of this many pixels, or more: the joystick
DRIVE = ("-drive8truedrive", "-drive8wobblefrequency", "0", "-drive8wobbleamplitude", "0")
REGIONS = [("screen", 0x0400, 0x07FF, "ram"), ("colour", 0xD800, 0xDBE7, "io"),
           ("vic", 0xD000, 0xD02E, "io"), ("zp", 0x02, 0x1E, "ram")]


def shape_bytes(path, label):
    """a hires sprite's 63 bytes from a chapter's shapes.txt"""
    _first, sprites = S.parse_text(open(os.path.join(ROOT, path)).read())
    return next(d for _b, name, d in sprites if name == label)


def mc_shape(path, label):
    """(63 bytes, own colour, [$D025, $D026]) of a multicolour sprite"""
    shared, _first, sprites = S.parse_mc_text(open(os.path.join(ROOT, path)).read())
    rec = next(r for r in sprites if r[1] == label)
    return rec[2], rec[3], shared


BALLOON = shape_bytes("ch14/shapes.txt", "balloon")
FISH, _FISH_TXT_COLOUR, _FISH_SHARED = mc_shape("ch15/shapes.txt", "fish")
FISH_MC0, FISH_OWN, FISH_MC1 = 0, 7, 1          # ch15's colours: gen15.FISH_*
WALK = [shape_bytes("ch16/shapes.txt", f"walk {k}") for k in range(8)]
SMILE = ["..####..", ".#....#.", "#.#..#.#", "#......#",
         "#.#..#.#", "#..##..#", ".#....#.", "..####.."]
SMILE_CHAR = 0                  # the set's first character, @ in the ROM


class Player:
    """a performance, written pass by pass and played to the model as it is"""

    def __init__(self, cls=E.Editor, disk=None, extra=()):
        self.e = cls(disk, extra)
        self.perf, self.n, self.joy, self.marks = {}, 0, (), {}
        self.notes = []                         # (pass, what): for the book's counts

    def step(self, joy=None, key=None):
        if joy is not None:
            self.joy = tuple(joy)
        if joy is not None or key:
            self.perf[self.n] = (None if joy is None else list(joy), key)
        self.e.step(self.joy, key)
        self.n += 1

    def wait(self, k):
        for _ in range(k):
            self.step()

    def key(self, k, what=None):
        if what:
            self.notes.append((self.n, what))
        self.step(key=k)
        self.wait(GAP - 1)

    def type(self, text):
        for c in text.encode():
            self.key(c)

    def mark(self, name):
        """a photograph: the pass after two quiet ones"""
        self.wait(2)
        self.marks[name] = self.n

    def go_to(self, x, y):
        e = self.e
        while e.cy != y:
            self.key(CRSR["down" if e.cy < y else "up"], "move")
        while e.cx != x:
            self.key(CRSR["right" if e.cx < x else "left"], "move")

    def run_right(self, last):
        """fire and right held until the pixel at column `last` is painted"""
        self.notes.append((self.n, "run"))
        x0 = self.e.cx
        self.step(joy=("right", "fire"))
        while x0 != last:
            x0 = self.e.cx
            self.step()
        self.step(joy=())

    def pen(self, p):
        if self.e.pen != p:
            self.key(0x30 + p, "pen")

    def colour(self, f_key, index, value):
        while self.e.setup[index] != value:
            self.key(f_key, "colour")

    def draw(self, rows, width):
        """rows: for each row, the value of each pixel (a pair in multicolour);
        a run of one value, RUN_MIN long or more, with the joystick, the rest
        with SPACE and the cursor keys"""
        step = 2 if self.e.multi else 1
        for y, row in enumerate(rows):
            x = 0
            while x < width:
                v = row[x]
                if not v:
                    x += 1
                    continue
                end = x
                while end + 1 < width and row[end + 1] == v:
                    end += 1
                self.pen(v)
                self.go_to(x * step, y)
                if end - x + 1 >= RUN_MIN:
                    self.run_right(end * step)
                else:
                    for k in range(x, end + 1):
                        if k > x:
                            self.key(CRSR["right"], "move")
                        self.key(SPACE, "space")
                x = end + 1


def hires_rows(data, rows, bpr):
    return [[data[bpr * r + k // 8] >> (7 - k % 8) & 1 for k in range(8 * bpr)]
            for r in range(rows)]


def pair_rows(data):
    return [[data[3 * r + k // 4] >> (6 - 2 * (k % 4)) & 3 for k in range(12)]
            for r in range(21)]


def prg(load, body):
    return bytes([load & 0xFF, load >> 8]) + bytes(body)


# --- the jobs ----------------------------------------------------------------------
def job_balloon():
    """chapter 14's balloon, drawn; M, the Where it breaks; saved twice"""
    p = Player()
    p.wait(START)
    p.draw(hires_rows(BALLOON, 21, 3), 24)
    assert bytes(p.e.frame(0)[:63]) == BALLOON
    p.mark("balloon")
    p.key(ord("M"), "mode")
    p.mark("break")
    p.key(ord("M"), "mode")
    p.mark("back")
    p.key(ord("S"), "save")
    p.type("BALLOON")
    p.mark("typed")
    p.key(RETURN, "save")
    p.mark("saved")
    p.key(ord("S"), "save")
    p.type("BALLOON")
    p.key(RETURN, "save")
    p.mark("exists")
    return dict(prg="editor", player=p, files={})


def job_fish():
    """chapter 15's fish, drawn in multicolour with its colours"""
    p = Player()
    p.wait(START)
    p.key(ord("M"), "mode")
    p.colour(F1, 2, FISH_OWN)
    p.colour(F3, 3, FISH_MC0)
    p.colour(F5, 4, FISH_MC1)
    p.draw(pair_rows(FISH), 12)
    assert bytes(p.e.frame(0)[:63]) == FISH
    p.mark("fish")
    return dict(prg="editor", player=p, files={})


def job_mirror():
    """variation 2: the fish turned round, right and wrong"""
    p = Player(extra=G.EXTRA_KEYS["mirror"])
    p.wait(START)
    p.key(ord("M"), "mode")
    p.colour(F1, 2, FISH_OWN)
    p.colour(F3, 3, FISH_MC0)
    p.colour(F5, 4, FISH_MC1)
    p.draw(pair_rows(FISH), 12)
    p.mark("fish")
    p.key(ord("X"), "mirror")
    p.mark("mirrored")
    p.key(ord("X"), "mirror")                   # back as it was...
    p.key(ord("M"), "mode")                     # ...then turned as hires bits
    p.key(ord("X"), "mirror")
    p.key(ord("M"), "mode")
    p.mark("wrong")
    return dict(prg="mirror", player=p, files={})


def walk_file():
    return prg(G.FRAMES, b"".join(w + b"\0" for w in WALK))


def job_walk():
    """chapter 16's eight poses, loaded from a file made elsewhere; animated"""
    disk = {b"WALK": walk_file()}
    p = Player(disk=disk)
    p.wait(START)
    p.key(ord("L"), "load")
    p.type("WALK")
    p.key(RETURN, "load")
    p.mark("loaded")
    p.key(ord("A"), "anim")
    for k in range(1, 9):
        while p.e.shown != k % 8:
            p.step()
        p.mark(f"pose{k % 8}")
    return dict(prg="editor", player=p, files={"walk": walk_file()})


def job_source():
    """variation 3: the eight poses written as ACME source"""
    disk = {b"WALK": walk_file()}
    p = Player(disk=disk, extra=G.EXTRA_KEYS["source"])
    p.wait(START)
    p.key(ord("L"), "load")
    p.type("WALK")
    p.key(RETURN, "load")
    p.key(ord("W"), "write")
    p.type("WALK.ASM")
    p.key(RETURN, "write")
    p.mark("written")
    return dict(prg="source", player=p, files={"walk": walk_file()})


def job_chars():
    """variation 1: the set's first character made a face; then multicolour"""
    p = Player(cls=E.CharEditor)
    p.wait(START)
    assert p.e.cur == SMILE_CHAR
    p.key(0x93, "clear")
    p.draw([[1 if ch == "#" else 0 for ch in row] for row in SMILE], 8)
    p.mark("chars")
    p.key(ord("M"), "mode")
    p.mark("charsmc")
    return dict(prg="chars", player=p, files={})


JOBS = {"balloon": job_balloon, "fish": job_fish, "mirror": job_mirror,
        "walk": job_walk, "source": job_source, "chars": job_chars}


def labels(name):
    out = {}
    for line in open(os.path.join(HERE, f"{name}.lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def checkpoints(name):
    """`pass` and the instructions after each of its JSRs, and `idle`"""
    lab = labels(name)
    after = [lab["pass"] + 3 * k for k in range(1, 4 if name == "chars" else 5)]
    return lab["pass"], after[:-1] + [lab["idle"]]


def disk_for(job, files, where):
    """a blank disk with the job's files, made with c1541"""
    d64 = os.path.join(where, f"{job}.d64")
    subprocess.run(["c1541", "-format", "sprites,32", "d64", d64], check=True,
                   stdout=subprocess.DEVNULL)
    for name, body in files.items():
        f = os.path.join(where, name + ".prg")
        open(f, "wb").write(body)
        subprocess.run(["c1541", "-attach", d64, "-write", f, name], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return d64


def play(job, spec, frames, png, dump):
    """one run: the log, the trace, and (dump) the regions at the start of
    every pass"""
    p = spec["player"]
    shape = G.CHAR if spec["prg"] == "chars" else G.SPRITE
    at, also = checkpoints(spec["prg"])
    tmp = tempfile.mkdtemp(prefix="cap32-")
    d64 = disk_for(job, spec["files"], tmp)
    regions = REGIONS + [("data", shape.base, shape.setup_end - 1, "ram")]
    records, trace, banks = [], [], {}
    marked = set(p.marks.values()) if dump else set()

    def act(n, m):
        if dump:
            records.append(b"".join(m.mem(a, b, bank) for _r, a, b, bank in regions))
        if n in marked:
            banks[n] = (m.mem(0x0000, 0x3FFF), m.mem(0xD000, 0xDBFF, "io"))
        j, k = p.perf.get(n, (None, None))
        if j is not None:
            m.joy(j)
        if k:
            m.key(k)
    log = P.run(os.path.join(HERE, spec["prg"] + ".prg"), png, frames, at, act,
                extra=("-8", d64) + DRIVE, also=also, trace=trace)
    if dump:
        shutil.copy(d64, os.path.join(SHOTS, f"{job}.d64"))
    shutil.rmtree(tmp, ignore_errors=True)
    return log, records, regions, trace, banks


def stops(trace, at):
    """the clock of each stop at `at`, in order: pass 0, 1, ..."""
    return [c for pc, c, _op in trace if pc == at]


def gz(name, data):
    """a file of shots, compressed, the same bytes every time"""
    with open(os.path.join(SHOTS, name), "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as fh:
            fh.write(data)


def run_job(job):
    spec = JOBS[job]()
    p = spec["player"]
    passes = p.n + 1                            # every pass, and the start of one more
    frames = 1100 + passes                      # autostart waits about 1,000 frames
    os.makedirs(SHOTS, exist_ok=True)
    while True:
        png = os.path.join(SHOTS, f"{job}_probe.png")
        log, records, regions, trace, banks = play(job, spec, frames, png, True)
        if len(records) >= passes:
            break
        frames += 2 * (passes - len(records)) + 400      # the disk took longer
    at, _also = checkpoints(spec["prg"])
    clocks = stops(trace, at)
    assert len(clocks) == len(records), (len(clocks), len(records))
    records = records[:passes]
    gz(f"{job}.log.gz", log.encode("latin-1"))
    os.remove(os.path.splitext(png)[0] + ".log")
    os.remove(png)
    gz(f"{job}_trace.txt.gz", "".join(f"{pc:04x} {c} {op:02x}\n"
                                      for pc, c, op in trace).encode())
    gz(f"{job}_dumps.bin.gz", b"".join(records))
    for mark, n in p.marks.items():
        gz(f"{job}_{mark}_ram.bin.gz", banks[n][0])
        gz(f"{job}_{mark}_io.bin.gz", banks[n][1])
    meta = dict(program=spec["prg"], passes=passes, frames=frames,
                regions=[[r, a, b, bank] for r, a, b, bank in regions],
                performance={str(k): v for k, v in sorted(p.perf.items())},
                marks=p.marks, notes=p.notes,
                photos={m: (clocks[n] // FRAME + 1) for m, n in p.marks.items()})
    for mark, n in p.marks.items():
        png = os.path.join(SHOTS, f"{job}_{mark}.png")
        _l, _r, _g, ptrace, _b = play(job, spec, meta["photos"][mark], png, False)
        assert stops(ptrace, at)[:n + 1] == clocks[:n + 1], mark
        os.remove(os.path.splitext(png)[0] + ".log")
    with open(os.path.join(SHOTS, f"{job}.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print(job, passes, "passes,", len(p.marks), "photographs")


def main(argv):
    for job in argv or JOBS:
        run_job(job)


if __name__ == "__main__":
    main(sys.argv[1:])
