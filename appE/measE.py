#!/usr/bin/env python3
"""measE.py -- the measurements of appendix E, out of capE.py's runs.

    python3 measE.py        -> measE.json

What it does, machine by machine (the seven of tools/vicecap.py):

  * finds rho, the clock (modulo a line) at which RASTER shows a new line,
    from the program's looks at RASTER: each look that saw its line and the
    look before, 7 cycles earlier, that did not. It must be appendix B's
    rho for the same machine, found from other programs (measB.first_cycle);
  * checks CIA 1's timer A, a line long, against the monitor's clock: the
    count each turn read, plus the clock of the read, is the same modulo
    the line on every turn;
  * cycles.prg, the screen off: every instruction kept (the timed path, the
    instruction, what follows) took the cycles the manual gives (ops.py),
    with one more for a read across a page and for a branch taken, two for
    a branch taken to another page. Each test's instruction took the same
    cycles on every turn and on every machine;
  * bus.prg, the screen on: the same instructions, with BA low in cycles
    12-54 of every bad line (lines $30-$F7, line & 7 = YSCROLL = 3; no
    sprite): the processor stops on a read while BA is low, a write goes on.
    Applied to the manual's pattern of reads and writes (ops.pattern), the
    rule must give the clock of every next instruction. Then, test by test,
    the reads and writes out of the measurement alone: where BA fell (cycle
    k of the instruction) and the cycle the processor stopped on (the first
    read from k on) say that the cycles from k to that one are writes, and
    that one a read. Every cycle of every test, 2 to the read of the next
    opcode, must have been the one BA fell on in some turn, and the bus so
    found must be the manual's;
  * every turn of a test landed one cycle later than the turn before: corr
    took off what each look's lateness added;
  * flags: no instruction changed a flag the manual says it leaves alone;
  * irq.prg, the screen off and a raster interrupt in cycle 1 of the second
    line after each look: every instruction before the interrupt took its
    cycles, the interrupt's sequence took 7, and the processor took the
    interrupt after the first instruction that looked at the line after it
    had gone low, with I 0 (interrupts()); from $FF48 back to the program,
    the KERNAL's way in, the handler and the KERNAL's way out took the
    cycles the tables give them (kernal_path()). Test by test, the cycles of the
    instruction in which the line may go low for the interrupt to come
    after it ("after"), and those for which it came later ("later"); the
    seven machines together see every cycle, and never disagree.

Then, once: tools/sim6502.py's table against the manual's (every opcode it
has); chapter 8's three clears of the screen counted by sim6502 with the
screen off, which must be what chapter 8 measured less what the bad lines
took (clears()); the vectors (the KERNAL ROM's three at $FFFA-$FFFF, the RAM
vectors after start-up from chapter 6's saved RAM, the KERNAL's code BRK
and the tests went through), and the inventory of the book's sources:
every .asm assembled by ACME, as verify.py does, with a report, its macros
first written out where they are used (the program must come out byte for
byte the same), every line that became an instruction counted once, by its
opcode, with its folder. appE itself is left out.
"""
import collections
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
sys.path.insert(0, os.path.join(ROOT, "appB"))
sys.path.insert(0, HERE)
import vicmem as VM             # noqa: E402
import vicline as VL            # noqa: E402
import measB as MB              # noqa: E402
import ops                      # noqa: E402
import genE as G                # noqa: E402
import capE as C                # noqa: E402

MACHINES = C.MACHINES
YSCROLL = 3                     # the KERNAL's: 25 rows, a bad line where line & 7 = 3
COND = {"BCC": (0x01, 0), "BCS": (0x01, 1), "BEQ": (0x02, 1), "BNE": (0x02, 0),
        "BMI": (0x80, 1), "BPL": (0x80, 0), "BVC": (0x40, 0), "BVS": (0x40, 1)}
POINTER = {G.PTR: G.BUF, G.PTRC: G.BUF + 0xFF}   # the zero page's pointers, as start set them
VECTORS = {"NMI": 0xFFFA, "RESET": 0xFFFC, "IRQ": 0xFFFE}
RAM_VECTORS = {"CINV": 0x0314, "CBINV": 0x0316, "NMINV": 0x0318}


def memory(name="bus"):
    """the program as the machine holds it, and the KERNAL ROM"""
    mem = bytearray(65536)
    prg = open(os.path.join(HERE, f"{name}.prg"), "rb").read()
    if name == "bus":
        other = open(os.path.join(HERE, "cycles.prg"), "rb").read()
        assert len(prg) == len(other) and sum(a != b for a, b in zip(prg, other)) == 1, \
            "the two programs differ in more than LDA #VIEW"
    load = prg[0] | prg[1] << 8
    mem[load:load + len(prg) - 2] = prg[2:]
    mem[0xE000:] = VM.rom("kernal")
    return mem


MEM = memory()
IRQ_MEM = memory("irq")
SEQUENCE = 7                    # the processor's interrupt sequence, in cycles
I_BIT = 0x04


def bus(pc, p, x, y, mem=MEM):
    """the manual's pattern for the instruction at pc, with P, X and Y as it
    began: a page crossed by a read, a branch taken and where to"""
    MEM = mem                   # noqa: N806
    op = MEM[pc]
    name, mode, _b, _c = ops.OPS[op]
    extra = 0
    if name in ops.BRANCH:
        bit, val = COND[name]
        if bool(p & bit) == bool(val):
            off = MEM[pc + 1] - (256 if MEM[pc + 1] > 127 else 0)
            target = (pc + 2 + off) & 0xFFFF
            extra = 2 if (target ^ (pc + 2)) & 0xFF00 else 1
    elif mode in ops.READ_CROSS and ops.kind(name, mode) == "read":
        if mode == "indy":
            base, i = POINTER[MEM[pc + 1]], y
        else:
            base, i = MEM[pc + 1] | MEM[pc + 2] << 8, x if mode == "absx" else y
        extra = 1 if (base & 0xFF) + i > 0xFF else 0
    return ops.pattern(op, extra)


def parse(run):
    out = []
    for read, gap, count, back, win in run["turns"]:
        es, t = [], back
        for w in win.split():
            pc, dt, p, x, y = (int(v, 16) for v in w.split(":"))
            t += dt
            es.append((pc, t, p, x, y))
        out.append((read, gap, count, es))
    return out


def lines_waited(n):
    """the line each look waited for: the first look the first slot, then
    one slot of eight lines after another"""
    slots = (G.LAST_LINE - G.FIRST_LINE) // G.STEP + 1
    return [G.FIRST_LINE + G.STEP * (k % slots) for k in range(n)]


def find_rho(looks, cpl, lines):
    left = set(range(cpl))
    for (read, gap), line in looks:
        left = {r for r in left
                if ((read - r) // cpl) % lines == line
                and (not gap or ((read - gap - r) // cpl) % lines == line - 1)}
    assert len(left) == 1, left
    return left.pop()


class Beam:
    """where the beam is at a clock, and whether BA is low"""

    def __init__(self, rho, cpl, lines, screen):
        self.rho, self.cpl, self.lines, self.screen = rho, cpl, lines, screen

    def line(self, c):
        return ((c - self.rho) // self.cpl) % self.lines

    def cycle(self, c):
        return (c - self.rho) % self.cpl + 1

    def ba(self, c):
        if not self.screen:
            return False
        line = self.line(c)
        return (VL.BAD_FIRST <= line <= VL.BAD_LAST and line & 7 == YSCROLL
                and VL.BA_WINDOW[0] <= self.cycle(c) <= VL.BA_WINDOW[-1])


def run_model(pattern, t0, beam):
    """the clock of the next opcode's read: a read waits while BA is low"""
    t = t0
    for ch in pattern[1:]:
        t += 1
        if ch == "R":
            while beam.ba(t):
                t += 1
    t += 1
    while beam.ba(t):
        t += 1
    return t


def measure(machine, runs, info, rho_b):
    cpl, lines = info["cycles"], info["lines"]
    forms = {C_LAB[f"f{num:03d}"]: num for num, *_ in TESTS}
    out = dict(chip=info["chip"])
    rhos = set()
    for name in G.PROGRAMS:
        T = parse(runs[name])
        first = runs[name]["first"]
        looks = [(first[0], first[1])] + [(t[0], t[1]) for t in T]
        rho = find_rho(zip(looks, lines_waited(len(looks))), cpl, lines)
        rhos.add(rho)
        counts = {(first[2] + first[0]) % cpl} | {(t[2] + t[0]) % cpl for t in T}
        assert len(counts) == 1, (machine, name, counts)
        beam = Beam(rho, cpl, lines, name == "bus")
        checked, flags_seen = 0, collections.Counter()
        took = collections.defaultdict(set)
        known = collections.defaultdict(dict)
        fell = collections.defaultdict(set)
        lost = collections.Counter()
        lost_by = collections.defaultdict(set)
        lost_at = collections.defaultdict(lambda: collections.defaultdict(set))
        offsets = collections.defaultdict(set)
        dvec = collections.Counter()
        for read, gap, count, es in T:
            num = forms[next(pc for pc, *_r in es if pc in forms)]
            if name == "cycles":
                # the slide's RTS from the line's start, one cycle earlier a turn
                offsets[num].add(es[0][1] - read + beam.cycle(read) - 1 + dvec[num])
            dvec[num] += 1
            for (pc, t0, p, x, y), nxt in zip(es, es[1:]):
                pat = bus(pc, p, x, y)
                assert run_model(pat, t0, beam) == nxt[1], (machine, name, hex(pc), pat)
                checked += 1
                changed = (p ^ nxt[2]) & ops.P_BITS
                op_name = ops.OPS[MEM[pc]][0]
                assert changed & ~ops.flags(op_name) == 0, (machine, hex(pc), op_name, changed)
                for f, bit in ops.FLAG_BITS.items():
                    if changed & bit:
                        flags_seen[op_name + f] += 1
                if pc not in forms:
                    continue
                num = forms[pc]
                n = len(pat)
                d = nxt[1] - t0
                if name == "cycles":
                    took[num].add(d)
                    continue
                fall = next((c for c in range(t0 + 1, t0 + n + 1) if beam.ba(c)), None)
                if fall is None:
                    continue
                k = fall - t0 + 1
                resume = fall
                while beam.ba(resume):
                    resume += 1
                j = n + 1 + resume - nxt[1]
                assert k <= j <= n + 1, (machine, num, k, j)
                for q in range(k, j):
                    known[num][q] = "W"
                known[num][j] = "R"
                fell[num].add(k)
                lost[d - n] += 1
                lost_by[num].add(d - n)
                lost_at[num][k].add(d - n)
        res = dict(rho=rho, checked=checked, turns=len(T))
        if name == "cycles":
            res["took"] = {num: sorted(v) for num, v in took.items()}
            for num, code, variant, n in TESTS:
                assert took[num] == {n}, (machine, num, took[num], n)
                assert len(offsets[num]) == 1, (machine, num, offsets[num])
        else:
            res["lost"] = dict(sorted(lost.items()))
            res["lost_by"] = {num: sorted(v) for num, v in lost_by.items()}
            for num, at in lost_at.items():         # one count for each cycle
                assert all(len(v) == 1 for v in at.values()), (machine, num, dict(at))
            res["lost_at"] = {num: {k: v.pop() for k, v in sorted(at.items())}
                              for num, at in lost_at.items()}
            res["bus"] = {}
            for num, code, variant, n in TESTS:
                assert fell[num] >= set(range(2, n + 2)), (machine, num, sorted(fell[num]))
                found = "R" + "".join(known[num][q] for q in range(2, n + 1))
                name_, mode, _b, cyc = ops.OPS[code]
                assert found == ops.pattern(code, n - cyc), (machine, num, found)
                assert known[num][n + 1] == "R"
                res["bus"][num] = found
        res["flags"] = dict(sorted(flags_seen.items()))
        out[name] = res
    assert rhos == {rho_b}, (machine, rhos, rho_b)
    out["rho"] = rho_b
    return out


# ------------------------------------------------------------------ the interrupt

def last_k(pat, name):
    """the last cycle of an instruction (counted from 1, its opcode's read)
    in which the interrupt's line may go low for the processor to take the
    interrupt after it: the last but one; for a branch taken to the same
    page, the first"""
    if name in ops.BRANCH and len(pat) == 3:
        return 1
    return len(pat) - 1


def walk(mem, pc, last):
    """the cycles of the instructions from pc to the one last(op, pc) picks,
    as the tables give them, a BEQ taken (the KERNAL's, for B 0)"""
    cycles = 0
    while True:
        op = mem[pc]
        name, _mode, size, c = ops.OPS[op]
        if name == "BEQ":
            target = pc + 2 + mem[pc + 1] - (256 if mem[pc + 1] > 127 else 0)
            cycles += c + (2 if (target ^ (pc + 2)) & 0xFF00 else 1)
            pc = target
            continue
        cycles += c
        if last(op, pc):
            return cycles
        pc += size


def word(mem, a):
    return mem[a] | mem[a + 1] << 8


def kernal_path():
    """the KERNAL's way in, from $FF48 to JMP ($0314); irq.asm's handler; the
    KERNAL's way out, from $EA81 to RTI"""
    lab = C.labels("irq")
    m = IRQ_MEM
    return dict(entry=walk(m, C.KERNAL_IRQ, lambda op, pc: op == 0x6C
                           and word(m, pc + 1) == 0x0314),
                handler=walk(m, lab["irq"], lambda op, pc: op == 0x4C),
                exit=walk(m, 0xEA81, lambda op, pc: ops.OPS[op][0] == "RTI"))


def interrupts(machine, run, info, rho):
    """irq.prg: the line goes low in cycle 1 of the second line after each
    look. Every instruction before the interrupt took its cycles; the
    interrupt came after the first instruction whose last cycle to look at
    the line (last_k) came at or after the line went low, with I 0 then: I
    as it began for every instruction but RTI, I as RTI pulled it for RTI;
    and its sequence took SEQUENCE cycles"""
    cpl, lines = info["cycles"], info["lines"]
    lab = C.labels("irq")
    tests = G.irq_tests()
    forms = {lab[f"f{num:03d}"]: (num, variant) for num, _c, variant, _n in tests}
    T = parse(run)
    first = run["first"]
    looks = [(first[0], first[1])] + [(t[0], t[1]) for t in T]
    assert find_rho(zip(looks, lines_waited(len(looks))), cpl, lines) == rho
    after, later = collections.defaultdict(set), collections.defaultdict(set)
    latency = collections.defaultdict(set)
    checked = 0
    path = sum(kernal_path().values())
    for read, _gap, _count, es in T:
        low = read - (read - rho) % cpl + 2 * cpl          # cycle 1, two lines on
        fi = next(i for i, e in enumerate(es) if e[0] in forms)
        num, variant = forms[es[fi][0]]
        ii = next(i for i, e in enumerate(es) if e[0] == C.KERNAL_IRQ)
        took = None
        for j, (pc, t, p, x, y) in enumerate(es[:ii]):
            pat = bus(pc, p, x, y, IRQ_MEM)
            name = ops.OPS[IRQ_MEM[pc]][0]
            assert es[j + 1][1] - t == len(pat) + (SEQUENCE if j == ii - 1 else 0), \
                (machine, num, hex(pc))
            checked += 1
            i_flag = (variant == "set") if name == "RTI" else bool(p & I_BIT)
            if took is None and low - t + 1 <= last_k(pat, name) and not i_flag:
                took = j
        assert took == ii - 1, (machine, num, took, ii - 1)
        # from $FF48 to the next instruction of the program: the KERNAL's
        # way in, the handler and the way out, as the tables give them
        assert es[ii + 1][1] - es[ii][1] == path, (machine, num)
        if ii - 1 >= fi:
            k = low - es[fi][1] + 1
            (after if ii - 1 == fi else later)[num].add(k)
            if ii - 1 == fi:
                latency[num].add(es[ii][1] - SEQUENCE - low)
    return dict(turns=len(T), checked=checked,
                after={n: sorted(v) for n, v in after.items()},
                later={n: sorted(v) for n, v in later.items()},
                latency={n: sorted(v) for n, v in latency.items()})


# ------------------------------------------------------------------ in practice

CLEARS = ["bytes", "pages", "unrolled"]     # chapter 8's clear_*.asm, timed there


def sim_table():
    """tools/sim6502.py's own table against the manual's: every opcode it
    has, its name, its bytes, and its reads and writes (D, the read of the
    data, is a read; X, the read a page crossing adds)"""
    import sim6502 as S
    for code, (name, mode) in S.OPS.items():
        assert ops.OPS[code][0] == name, hex(code)
        if mode == "rel":
            continue
        size, pat = S.FIXED[mode] if mode in S.FIXED else S.MODES[mode]
        assert size == ops.OPS[code][2], hex(code)
        base = pat.replace("X", "").replace("D", "R")
        assert base == ops.pattern(code), (hex(code), pat)
        if "X" in pat:
            assert pat.replace("X", "R").replace("D", "R") == ops.pattern(code, 1)
    return len(S.OPS)


def clears():
    """chapter 8's three clears that VICE timed from `go` to `back` with the
    screen on: sim6502 with the screen off, so with the tables' cycles alone;
    what chapter 8 measured, less what its model said the bad lines took,
    must be that on every run"""
    import sim6502 as S
    m08 = json.load(open(os.path.join(ROOT, "ch08", "meas08.json")))["clear"]
    out = {}
    for name in CLEARS:
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(td, "s"), "-o",
                            os.path.join(td, "p"), f"clear_{name}.asm"],
                           cwd=os.path.join(ROOT, "ch08"), check=True)
            lab = {}
            for line in open(os.path.join(td, "s")):
                k, _, v = line.partition("=")
                if v:
                    lab[k.strip()] = int(v.split(";")[0].strip().lstrip("$"), 16)
            m = S.Machine(os.path.join(td, "p"))
        m.vic[0x11] = 0x0B          # the screen off: no bad line
        m.pc, m.t = lab["go"], 0
        while m.pc != lab["back"]:
            m.step()
        got = m08[name]
        stolen = got["stolen"]
        assert m.t + min(stolen) == got["cycles_min"] and \
            m.t + max(stolen) == got["cycles_max"], (name, m.t, got)
        out[name] = dict(tables=m.t, measured=[got["cycles_min"], got["cycles_max"]],
                         stolen=[min(stolen), max(stolen)])
    return out


# ------------------------------------------------------------------ the inventory

def macros_of(files):
    """every !macro of a folder: name -> (file, params, [(line number, text)])"""
    found = {}
    for f, lines in files.items():
        k = 0
        while k < len(lines):
            m = re.match(r"\s*!macro\s+(\w+)\s*([^{]*)\{", lines[k])
            if m:
                params = [p.strip() for p in m.group(2).split(",") if p.strip()]
                body, k = [], k + 1
                while not re.match(r"\s*\}", lines[k]):
                    body.append((k + 1, lines[k]))
                    k += 1
                found[m.group(1)] = (f, params, body)
            k += 1
    return found


def written_out(files, macros):
    """each file with its macros' bodies where they are used and nothing where
    they are defined; and, for every line, the file and line it came from"""
    out, calls = {}, 0
    for f, lines in files.items():
        new, origin, k = [], [], 0
        while k < len(lines):
            line = lines[k]
            if re.match(r"\s*!macro\s", line):
                while not re.match(r"\s*\}", lines[k]):
                    k += 1
                k += 1
                continue
            code = line.split(";")[0]
            # a use: +name args, alone on its line (after a label, perhaps), or
            # the whole of a block: !for ... { +name args }
            m = re.match(r"^(\S*)(\s+)\+(\w+)\s*(.*)$", code) or \
                re.match(r"^()()\+(\w+)\s*(.*)$", code)
            block = re.match(r"^(.*\{)\s*\+(\w+)\s*([^}]*)\}\s*$", code)
            if block and block.group(2) in macros:
                m, end = block, "}"
                label, name, args = m.group(1), m.group(2), m.group(3)
            elif m and m.group(3) in macros:
                end = None
                label, name, args = m.group(1), m.group(3), m.group(4)
            else:
                m = None
            if m:
                mf, params, body = macros[name]
                values = [a.strip() for a in args.split(",")] if args.strip() else []
                assert len(values) == len(params), (f, k, name)
                calls += 1
                if label:
                    new.append(label)
                    origin.append((f, k + 1))
                given = dict(zip(params, values))
                for num, text in body:
                    # a parameter becomes its value; any other .name is the
                    # macro's own label, one for each use
                    text = re.sub(r"(?<![\w.])\.\w+",
                                  lambda t: given.get(t.group(0), f"{t.group(0)}_m{calls}"),
                                  text)
                    new.append(text)
                    origin.append((mf, num))
                if end:
                    new.append(end)
                    origin.append((f, k + 1))
            else:
                new.append(line)
                origin.append((f, k + 1))
            k += 1
        out[f] = (new, origin)
    return out


def report_lines(report, origins):
    """the lines of ACME's report that made bytes: (file, line, first byte, text)"""
    out, current = [], None
    for line in report.splitlines():
        m = re.match(r"; \*+ Source: (.+)$", line)
        if m:
            current = m.group(1).strip()
            continue
        m = re.match(r"^\s*(\d+)  ([0-9a-f]{4}) ([0-9a-f]{2})", line)
        if m and current:
            num = int(m.group(1))
            src = origins[current][num - 1]
            out.append((src[0], src[1], int(m.group(3), 16), line[32:]))
    return out


MNEMONICS = {v[0] for v in ops.OPS.values()}


def instruction(text):
    """the mnemonic of a source line, or None"""
    tokens = text.split(";")[0].split()
    for t in tokens[:2]:
        if t.upper() in MNEMONICS and (t == tokens[0] or not tokens[0].upper() in MNEMONICS):
            return t.upper()
    return None


def inventory():
    acme = shutil.which("acme")
    uses = collections.defaultdict(set)      # opcode -> {(folder, file, line)}
    sources = 0
    # the folders with assembly sources (appendix F's programs are all BASIC)
    folders = [d for d in sorted(os.listdir(ROOT))
               if os.path.isdir(os.path.join(ROOT, d)) and d != "appE"
               and (d.startswith(("ch", "app")) or d in ("day0", "instr"))
               and any(f.endswith(".asm") for f in os.listdir(os.path.join(ROOT, d)))]
    for d in folders:
        full = os.path.join(ROOT, d)
        names = sorted(f for f in os.listdir(full) if f.endswith((".asm", ".inc")))
        files = {f: open(os.path.join(full, f), encoding="latin-1").read().split("\n")
                 for f in names}
        for f in names:
            if not f.endswith(".asm"):
                continue
            # the files this program takes in, and the macros they define
            seen, todo = [], [f]
            while todo:
                g = todo.pop()
                if g in seen or g not in files:
                    continue
                seen.append(g)
                todo += re.findall(r'^\s*!source\s+"([^"]+)"', "\n".join(files[g]), re.M)
            mine = {g: files[g] for g in seen}
            out = written_out(mine, macros_of(mine))
            origins = {g: o for g, (_l, o) in out.items()}
            tmp = tempfile.mkdtemp(prefix="measE-")
            try:
                for g in os.listdir(full):
                    if g.endswith((".bin", ".koa", ".fli", ".rle", ".sid", ".pak")):
                        shutil.copy(os.path.join(full, g), tmp)
                for g, (lines, _o) in out.items():
                    with open(os.path.join(tmp, g), "w", encoding="latin-1") as fh:
                        fh.write("\n".join(lines))
                kind = "bin" if os.path.exists(os.path.join(full, f[:-4] + ".bin")) else "prg"
                r = subprocess.run([acme, "-f", "cbm" if kind == "prg" else "plain",
                                    "-r", "report.txt", "-o", "out." + kind, f],
                                   cwd=tmp, capture_output=True, text=True)
                assert r.returncode == 0, (d, f, r.stdout, r.stderr)
                ref = open(os.path.join(full, f[:-4] + "." + kind), "rb").read()
                assert open(os.path.join(tmp, "out." + kind), "rb").read() == ref, (d, f)
                sources += 1
                rep = open(os.path.join(tmp, "report.txt"), encoding="latin-1").read()
                for src, num, byte, text in report_lines(rep, origins):
                    name = instruction(text)
                    if name:
                        assert byte in ops.OPS and ops.OPS[byte][0] == name, (d, src, num, text)
                        uses[byte].add((d, src, num))
            finally:
                shutil.rmtree(tmp)
    return uses, sources, folders


def main():
    runs = json.load(open(os.path.join(HERE, "shots", "tests.json")))
    infos = json.load(open(os.path.join(ROOT, "appB", "measB.json")))["machines"]
    sled = json.load(open(os.path.join(ROOT, "appB", "shots", "sled.json")))
    global C_LAB, TESTS
    C_LAB, TESTS = C.labels("bus"), G.tests()
    other = C.labels("cycles")
    assert {k for k in C_LAB if C_LAB[k] != other.get(k)} == {"VIEW"}
    res = dict(machines={})
    for machine in MACHINES:
        info = infos[machine]
        rho_b = {MB.first_cycle(sled[machine][p]["reads"], info["cycles"], info["lines"])[0]
                 for p in MB.G.PROGRAMS}
        assert len(rho_b) == 1
        res["machines"][machine] = measure(machine, runs[machine], info, rho_b.pop())
        m = res["machines"][machine]
        print(machine, m["chip"], "rho", m["rho"], "checked", m["cycles"]["checked"],
              m["bus"]["checked"], "lost", m["bus"]["lost"])
    # the same on every machine
    first = res["machines"][MACHINES[0]]
    for machine in MACHINES[1:]:
        assert res["machines"][machine]["cycles"]["took"] == first["cycles"]["took"]
        assert res["machines"][machine]["bus"]["bus"] == first["bus"]["bus"]
        assert res["machines"][machine]["bus"]["lost_by"] == first["bus"]["lost_by"]
        assert res["machines"][machine]["bus"]["lost_at"] == first["bus"]["lost_at"]
    # the interrupt
    irqs = json.load(open(os.path.join(HERE, "shots", "irq.json")))
    got = {}
    for machine in MACHINES:
        got[machine] = interrupts(machine, irqs[machine]["irq"], infos[machine],
                                  res["machines"][machine]["rho"])
        print(machine, "interrupt: turns", got[machine]["turns"], "checked",
              got[machine]["checked"])
    # the machines see the line go low on different cycles of an instruction
    # (their lines are 63, 64 and 65 cycles long); together they see them all,
    # and no cycle is one machine's "after" and another's "later"

    def union(key, num):
        return sorted(set().union(*(set(v[key].get(num, [])) for v in got.values())))
    tests = []
    for num, code, variant, n in G.irq_tests():
        t = dict(num=num, code=code, variant=variant, cycles=n,
                 after=union("after", num), later=union("later", num),
                 latency=union("latency", num))
        assert not set(t["after"]) & set(t["later"]), (num, t)
        tests.append(t)
    res["irq"] = dict(
        sequence=SEQUENCE, **kernal_path(),
        turns=sum(v["turns"] for v in got.values()),
        checked=sum(v["checked"] for v in got.values()),
        tests=tests)
    # the tests, the manual, and what was measured
    res["tests"] = [dict(num=num, code=code, variant=variant, cycles=n,
                         bus=first["bus"]["bus"][num], lost=first["bus"]["lost_by"][num],
                         lost_at=first["bus"]["lost_at"][num])
                    for num, code, variant, n in TESTS]
    res["turns"] = sum(m[p]["turns"] for m in res["machines"].values() for p in G.PROGRAMS)
    res["checked"] = sum(m[p]["checked"] for m in res["machines"].values() for p in G.PROGRAMS)
    lost = collections.Counter()
    for m in res["machines"].values():
        lost.update({int(k): v for k, v in m["bus"]["lost"].items()})
    res["lost"] = dict(sorted(lost.items()))
    # the vectors
    kernal = VM.rom("kernal")
    word = lambda mem, a: mem[a] | mem[a + 1] << 8      # noqa: E731
    res["vectors"] = {k: word(kernal, a - 0xE000) for k, a in VECTORS.items()}
    rams = {}
    for f in sorted(os.listdir(os.path.join(ROOT, "ch06", "shots"))):
        if f.endswith(".bin"):
            ram = VM.ram(os.path.join(ROOT, "ch06", "shots", f))
            rams[f] = {k: word(ram, a) for k, a in RAM_VECTORS.items()}
    assert rams and all(v == list(rams.values())[0] for v in rams.values())
    res["ram_vectors"] = list(rams.values())[0]
    entry = res["vectors"]["IRQ"]
    res["irq_entry"] = kernal[entry - 0xE000:entry - 0xE000 + 19].hex()
    res["irq_exit"] = kernal[0xEA81 - 0xE000:0xEA81 - 0xE000 + 6].hex()
    assert res["irq_exit"] == "68a868aa6840"         # PLA TAY PLA TAX PLA RTI
    reset = res["vectors"]["RESET"]
    res["reset_code"] = kernal[reset - 0xE000:reset - 0xE000 + 5].hex()
    assert res["reset_code"] == "a2ff789ad8"         # LDX #$FF SEI TXS CLD
    # in practice: sim6502's table, and chapter 8's clears
    res["sim6502"] = sim_table()
    res["clears"] = clears()
    print("sim6502:", res["sim6502"], "opcodes; clears", res["clears"])
    # the inventory
    uses, sources, folders = inventory()
    res["inventory"] = dict(
        sources=sources, folders=len(folders),
        opcodes={f"{c:02X}": [len(v), len({d for d, _f, _n in v})] for c, v in sorted(uses.items())},
        mnemonics={})
    by_name = collections.defaultdict(set)
    for c, v in uses.items():
        by_name[ops.OPS[c][0]] |= v
    res["inventory"]["mnemonics"] = {n: [len(v), len({d for d, _f, _n in v})]
                                     for n, v in sorted(by_name.items())}
    print("inventory:", sources, "sources,", len(uses), "forms,", len(by_name), "instructions")
    with open(os.path.join(HERE, "measE.json"), "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
        fh.write("\n")


if __name__ == "__main__":
    main()
