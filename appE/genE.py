#!/usr/bin/env python3
"""genE.py -- the sources of appendix E, "The 6510 in brief, with cycle counts".

    python3 genE.py

Then ACME, for each of the three programs:
    acme -f cbm -l cycles.lbl -o cycles.prg cycles.asm
    acme -f cbm -l bus.lbl -o bus.prg bus.asm
    acme -f cbm -l irq.lbl -o irq.prg irq.asm

One body of tests, tests.inc, in two programs: cycles.asm runs it with the
screen off, so that the VIC-II never takes the bus and every instruction
takes its own cycles; bus.asm runs it with the screen on, the KERNAL's 25
rows, so that a bad line falls on every eighth line of the picture.

199 tests: each of the manual's 151 opcodes (ops.py) in its addressing
mode; the 32 indexed forms again, across a page; and each of the eight
branches not taken, taken, and taken across a page. A test is a loop.
Every turn waits for the line before a bad line, then lets a fixed number
of cycles pass and runs the instruction once; each turn waits one cycle
less than the turn before, so that over the turns the bad line's first
cycle, the one in which the VIC-II pulls BA low, falls on each cycle of the
instruction in turn, and on the read of the next opcode. With the screen
off nothing falls: every turn is the same instruction, timed again.

VICE's CPU history (capE.py) gives the clock of every instruction: the
cycles an instruction took are the clock of the next one less its own. A
turn's wait is a slide of CMP #$C9 entered at any byte (chapter 22's
method): every byte later is one cycle less, and the turn's entry is kept
in the zero page, DVEC.

irq.asm runs the same tests (irq_tests(): all but BRK, and CLI, SEI, PLP
and RTI made to change I) with the screen off and a raster interrupt in
cycle 1 of the second line after each look, so that over the turns the
interrupt's line goes low on each cycle of each instruction in turn: the
instruction after which the processor takes it is in the CPU history too.
"""
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ops                      # noqa: E402

WIDTH = 82                      # no line of a source is wider: the book's listings
PROGRAMS = {"cycles": 0x0B, "bus": 0x1B}     # CTRL1: the screen off, and on
SLIDE = 48                      # bytes of CMP #$C9 in the slide
HOLD = 8                        # corr for a look as late as the first: 2-14 for any
MARGIN = 1                      # a turn more at each end than the lines need
FIRST_LINE, LAST_LINE = 0x32, 0xF2  # the lines before the first and the last bad line
STEP = 8                        # a bad line every eighth line
# the timed path, in cycles, after the read of RASTER that sees the line:
# BNE 2, LDX TA_LO 4, LDA DVEC 3, SEC 2, SBC corr,X 4, STA VEC 3, RTS 6,
# JSR delay 6, JMP (VEC) 5, the slide's last instruction 3 and its RTS 6;
# then the slide's bytes from VEC on, one a cycle, and the test's own setup
AFTER = 2 + 4 + 3 + 2 + 4 + 3 + 6 + 6 + 5 + 3 + 6
FALL = 12                       # BA goes low in this cycle of a bad line
LOOK = (1, 7)                   # the cycles of the line in which a look sees it
LINE = (63, 65)                 # the shortest and the longest line
# the bad line's program, and the interrupt's: irq.asm runs the tests with the
# screen off and a raster interrupt in cycle 1 of the second line after the
# look, so that the line goes low on each cycle of each instruction in turn
TESTS = dict(name="tests", slide=SLIDE, fall=FALL, lines=1, irq=False)
IRQ = dict(name="irq", slide=96, fall=1, lines=2, irq=True)
# the zero page and the scratch memory the instructions touch
DATA, BASE, PTRX, PTR, PTRC = 0xFB, 0xFA, 0xFC, 0xFD, 0xF7
NEXT, DVEC, VEC = 0xF9, 0x02, 0x03
BUF = 0xC000


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def operand(name, mode, variant):
    """the instruction as the test writes it"""
    n = name.lower()
    if mode in ("imp",):
        return n
    if mode == "acc":
        return n
    cross = variant == "cross"
    return n + " " + {
        "imm": "#$40", "zp": "DATA", "zpx": "BASE,x", "zpy": "BASE,y",
        "abs": "BUF", "absx": "BUF+$ff,x" if cross else "BUF,x",
        "absy": "BUF+$ff,y" if cross else "BUF,y",
        "indx": "(PTRX,x)", "indy": "(PTRC),y" if cross else "(PTR),y",
    }[mode]


# a branch: the flag that decides it, and the setup that makes it go or not
BRANCH_SET = {
    "BCC": ("clc", "sec"), "BCS": ("sec", "clc"),
    "BEQ": ("lda #0", "lda #1"), "BNE": ("lda #1", "lda #0"),
    "BMI": ("lda #$80", "lda #0"), "BPL": ("lda #0", "lda #$80"),
    "BVC": ("clv", "bit vbit"), "BVS": ("bit vbit", "clv"),
}
SETUP_CYCLES = {"clc": 2, "sec": 2, "clv": 2, "lda #0": 2, "lda #1": 2,
                "lda #$80": 2, "bit vbit": 4, "jmp": 3, "ldx": 2}


def tests():
    """the 199 tests: (number, opcode, variant, cycles the manual gives)"""
    out = []
    for code in sorted(ops.OPS):
        name, mode, _b, cycles = ops.OPS[code]
        if name in ops.BRANCH:
            for v, extra in (("not", 0), ("taken", 1), ("far", 2)):
                out.append((code, v, cycles + extra))
        else:
            out.append((code, "", cycles))
            if mode in ("absx", "absy", "indy"):
                read = ops.kind(name, mode) == "read"
                out.append((code, "cross", cycles + (1 if read else 0)))
    return [(k + 1, c, v, n) for k, (c, v, n) in enumerate(out)]


def irq_tests():
    """the tests of irq.asm: every test of tests() but BRK, which the KERNAL's
    entry would take for an interrupt; and the four instructions that change
    I, made to change it: CLI and PLP and RTI from 1 to 0 ("clear"), SEI and
    PLP and RTI from 0 to 1 ("set")"""
    out = []
    for _num, code, variant, n in tests():
        name = ops.OPS[code][0]
        if name == "BRK":
            continue
        if name == "SEI":
            out.append((code, "set", n))
            continue
        out.append((code, variant, n))
        if name == "CLI":
            out.append((code, "clear", n))
        if name in ("PLP", "RTI"):
            out += [(code, "clear", n), (code, "set", n)]
    return [(k + 1, c, v, n) for k, (c, v, n) in enumerate(out)]


def describe(code, variant):
    name, mode, _b, _c = ops.OPS[code]
    if name in ops.BRANCH:
        what = f"{name.lower()}, " + {"not": "not taken", "taken": "taken",
                                      "far": "taken, to the next page"}[variant]
    elif name in ("JMP", "JSR"):
        what = name.lower() + (" (), through a vector" if mode == "ind"
                               else ", to the next instruction")
    else:
        what = operand(name, mode, variant)
        if variant == "cross":
            what += ", across a page"
        if variant in ("clear", "set"):
            what += ", I from 1 to 0" if variant == "clear" else ", I from 0 to 1"
    return f"${code:02X} {what}"


def test(num, code, variant, n, cfg=TESTS):
    """the source of one test, and the range of its slide's entries"""
    name, mode, _b, _c = ops.OPS[code]
    irq = cfg["irq"]
    t = f"{num:03d}"
    pre, setup, form, tail, after = [], [], [], [], []
    pre.append(("ldy #1", "Y: 1, for nn,Y and (nn),Y"))
    # I for the instructions that change it: set before, or set in what they pull
    flip = {"clear": [("php", "P with I 0, to pull"), ("sei", "I: 1")],
            "set": [("sei", "P with I 1, to pull"), ("php", ""), ("cli", "I: 0")]}
    if name == "PLA":
        pre.append(("pha", "a byte to pull"))
    if name == "PLP":
        pre += flip[variant] if variant else [("php", "a byte to pull")]
    if name == "CLI" and variant == "clear":
        pre.append(("sei", "I: 1"))
    if name == "RTS":
        pre += [(f"lda #>n{t}-1", "where RTS goes: the address less one"),
                ("pha", ""), (f"lda #<n{t}-1", ""), ("pha", "")]
    if name == "RTI":
        to = f"r{t}" if variant == "set" else f"n{t}"
        pre += [(f"lda #>{to}", "where RTI goes, and P"),
                ("pha", ""), (f"lda #<{to}", ""), ("pha", "")]
        pre += flip[variant] if variant else [("php", "")]
    # X after the wait (which leaves the timer's count in it): 1, for nn,X and
    # (nn,X); for TXS, the stack pointer as it is
    setup.append(L("", "tsx", "X: the stack pointer, as it is") if name == "TXS"
                 else L("", "ldx #1", "X: 1"))
    cyc = SETUP_CYCLES["ldx"]
    if name in ops.BRANCH:
        go, stay = BRANCH_SET[name]
        s = stay if variant == "not" else go
        setup.append(L("", s, "the branch " + ("falls through" if variant == "not"
                                               else "is taken")))
        cyc += SETUP_CYCLES[s]
        if variant == "far":
            setup.append(L("", f"jmp f{t}", "to the end of the page"))
            setup.append(L("", "!align 255, 252, 0"))
            cyc += SETUP_CYCLES["jmp"]
            form.append(L(f"f{t}", f"{name.lower()} f{t}+4", "over two bytes, to $xx00"))
            form.append(L("", "!byte 0, 0"))
            after.append(L("", f'!if <n{t} != 0 {{ !error "test {num}: not on a new page" }}'))
        else:
            form.append(L(f"f{t}", f"{name.lower()} * + 2"))
    elif name == "JSR":
        form.append(L(f"f{t}", f"jsr s{t}"))
        tail += [L(f"s{t}", "pla", "the return address, thrown away"), L("", "pla")]
    elif name == "JMP":
        form.append(L(f"f{t}", f"jmp n{t}" if mode == "abs" else f"jmp (v{t})"))
    elif name == "BRK":
        form += [L(f"f{t}", "brk", "the KERNAL, CBINV, and back by RTI"),
                 L("", "!byte 0", "the byte BRK skips")]
    else:
        form.append(L(f"f{t}", operand(name, mode, variant)))
        if name == "PHA":
            tail.append(L("", "pla", "the stack as it was"))
        if name == "PHP":
            tail.append(L("", "plp", "the stack as it was"))
        if name == "SED":
            tail.append(L("", "cld", "no decimal mode for the tests after"))
        if name == "CLI" and not irq:
            tail.append(L("", "sei"))
    if variant == "set":
        tail.append(L(f"r{t}" if name == "RTI" else "", "cli", "I: 0 again"))
    # the turns: the bad line falls on cycle k of the instruction (the read of
    # the next opcode is k = n + 1) when DVEC = k - K, K = line + FALL - AFTER
    # - HOLD - c - SLIDE - setup, c the cycle of the first look (corr makes
    # every look as late as that one); every k from 2 to n + 1, for any line
    # and any c
    # (the interrupt: the line goes low on cycle k of the instruction, every k
    # from 0, the last cycle of the instruction before, to n)
    lines, slide = cfg["lines"], cfg["slide"]
    k_far = lines * LINE[1] + cfg["fall"] - AFTER - HOLD - LOOK[0] - slide - cyc
    k_near = lines * LINE[0] + cfg["fall"] - AFTER - HOLD - LOOK[1] - slide - cyc
    first = (0 if irq else 2) - k_far - MARGIN
    last = n + (0 if irq else 1) - k_near + MARGIN
    assert HOLD + 6 <= first and last - (HOLD - 6) <= slide + 2, (num, first, last)
    head = [f"; test {num}: {describe(code, variant)}"]
    body = [L(f"t{t}", f"lda #<slide+{first}", "the longest wait first"),
            L("", "sta DVEC"),
            ]
    body += [L(f"l{t}" if k == 0 else "", ins, c) for k, (ins, c) in enumerate(pre)]
    body += [L("", "jsr wait", "two lines before the interrupt" if irq
               else "the line before a bad line"),
             L("", "jsr delay", "the turn's cycles")]
    body += setup + form + tail
    body += [L(f"n{t}", "inc DVEC", "one cycle less next time"),
             L("", "lda DVEC"),
             L("", f"cmp #<slide+{last + 1}")]
    if variant == "far":
        body += [L("", f"beq x{t}"), L("", f"jmp l{t}"), L(f"x{t}", "jsr pass")]
    else:
        body += [L("", f"bne l{t}"), L("", "jsr pass")]
    return head + body + after, (first, last, cyc)


def source(ctrl, which):
    out = textwrap.wrap(f"{which}.asm -- appendix E: the 199 tests of tests.inc, "
                        + ("with the screen off: every instruction's own cycles"
                           if ctrl == 0x0B else
                           "with the screen on: a bad line on every eighth line, "
                           "falling on each cycle of each instruction"),
                        78, initial_indent="; ", subsequent_indent="; ")
    return out + ["!cpu 6510",
                  L("VIEW", f"= ${ctrl:02x}", "CTRL1: " + ("the screen off" if ctrl == 0x0B
                                                            else "the screen on, 25 rows")),
                  '!source "tests.inc"']


def body(cfg=TESTS):
    irq = cfg["irq"]
    if irq:
        out = textwrap.wrap("irq.asm -- appendix E: when the 6510 takes an "
                            "interrupt. The tests of tests.inc with the screen "
                            "off, and a raster interrupt two lines after each "
                            "look, its line going low on each cycle of each "
                            "instruction in turn.", 78,
                            initial_indent="; ", subsequent_indent="; ")
        out += ["!cpu 6510", L("VIEW", "= $0b", "CTRL1: the screen off")]
    else:
        out = textwrap.wrap("tests.inc -- appendix E: every documented instruction "
                            "of the 6510, timed by VICE's CPU history, a turn for "
                            "each cycle a bad line can fall on. cycles.asm and "
                            "bus.asm set VIEW and take it in.", 78,
                            initial_indent="; ", subsequent_indent="; ")
    out += ['!source "vic.inc"', '!source "stub.inc"',
            L("TA_LO", "= $dc04", "CIA 1, timer A"),
            L("TA_HI", "= $dc05"),
            L("TA_CTRL", "= $dc0e"),
            L("HOLD", f"= {HOLD}", "corr when a look is as late as the first"),
            ] + ([L("CINV", "= $0314", "the KERNAL's vector for an interrupt")]
                 if irq else []) + [
            L("CBINV", "= $0316", "the KERNAL's vector for BRK"),
            L("IRQ_EXIT", "= $ea81", "the KERNAL's end of an interrupt:"),
            L("", "", "PLA TAY PLA TAX PLA RTI"),
            L("DATA", f"= ${DATA:02x}", "the zero page byte the tests use"),
            L("BASE", f"= ${BASE:02x}", "DATA less 1: nn,X and nn,Y with 1"),
            L("PTRX", f"= ${PTRX:02x}", "(PTRX,X) with 1: the pointer PTR"),
            L("PTR", f"= ${PTR:02x}", "a pointer to BUF"),
            L("PTRC", f"= ${PTRC:02x}", "a pointer to BUF + $ff"),
            L("NEXT", f"= ${NEXT:02x}", "the line before the next bad line"),
            L("DVEC", f"= ${DVEC:02x}", "the turn's place in the slide, before corr"),
            L("VEC", f"= ${VEC:02x}", "JMP (VEC): DVEC less corr, two bytes"),
            L("BUF", f"= ${BUF:04x}", "the memory the tests read and write"),
            L("FIRST", f"= ${FIRST_LINE:02x}", "the line before the first bad line"),
            L("LAST", f"= ${LAST_LINE:02x}", "...and before the last"),
            "",
            L("start", "sei"),
            L("", "cld"),
            L("", "lda #$7f", "no interrupt from CIA 1..."),
            L("", "sta CIA1ICR"),
            L("", "lda CIA1ICR"),
            L("", "lda #0", "...nor from the VIC-II; no sprites"),
            L("", "sta IMR"),
            L("", "sta SPENA"),
            L("", "lda #<IRQ_EXIT", "BRK: the KERNAL's entry, then its exit"),
            L("", "sta CBINV"),
            L("", "lda #>IRQ_EXIT"),
            L("", "sta CBINV+1"),
            L("", "lda #<BUF", "the pointers"),
            L("", "sta PTR"),
            L("", "lda #>BUF"),
            L("", "sta PTR+1"),
            L("", "lda #<BUF+$ff"),
            L("", "sta PTRC"),
            L("", "lda #>BUF+$ff"),
            L("", "sta PTRC+1"),
            L("", "lda #>slide"),
            L("", "sta VEC+1"),
            L("", "jsr detect", "dcyc: the cycles of a line (chapter 25)"),
            L("", "ldx dcyc", "CIA 1's timer A: a line long, so that"),
            L("", "dex", "its count tells the cycle of the line"),
            L("", "stx TA_LO"),
            L("", "lda #0"),
            L("", "sta TA_HI"),
            L("", "lda #%00010001", "load, start, continuous, count cycles"),
            L("", "sta TA_CTRL"),
            L("", "lda #VIEW"),
            L("", "sta CTRL1"),
            L("", "lda #LAST", "the first wait begins a new frame"),
            L("", "sta NEXT"),
            L("", "jsr wait", "one look at a line: X, the count then"),
            L("", "stx seen"),
            L("", f"lda #{HOLD}", "corr for a count of 0: HOLD - seen,"),
            L("", "sec", "modulo the line"),
            L("", "sbc seen"),
            L("", "bcs +"),
            L("", "adc dcyc"),
            L("+", "ldx #0", "corr,X: (X - seen + HOLD) modulo the line"),
            L("-", "sta corr,x"),
            L("", "clc"),
            L("", "adc #1"),
            L("", "cmp dcyc"),
            L("", "bcc +"),
            L("", "lda #0"),
            L("+", "inx"),
            L("", "cpx dcyc"),
            L("", "bne -")]
    if irq:
        out += [L("", "lda #<irq", "the interrupt: the KERNAL's entry, then irq"),
                L("", "sta CINV"),
                L("", "lda #>irq"),
                L("", "sta CINV+1"),
                L("", "lda #$0f", "the latch cleared, the raster's"),
                L("", "sta IRR", "interrupt on, and I: 0"),
                L("", "lda #1"),
                L("", "sta IMR"),
                L("", "cli")]
    out += [""]
    turns = {}
    for num, code, variant, n in (irq_tests() if irq else tests()):
        src, turns[num] = test(num, code, variant, n, cfg)
        out += src + [""]
    out += [L("done", "nop"),
            L("idle", "jmp idle"),
            "",
            "; wait: the line before the next bad line, NEXT, then back at once",
            L("wait", "lda NEXT"),
            L("", "clc"),
            L("", f"adc #{STEP}"),
            L("", "cmp #LAST+1"),
            L("", "bcc +"),
            L("-", "bit CTRL1", "past the last: wait for line 256..."),
            L("", "bpl -"),
            L("-", "bit CTRL1", "...and for line 0"),
            L("", "bmi -"),
            L("", "lda #FIRST"),
            L("+", "sta NEXT")]
    if irq:
        out += [L("", "clc", "the interrupt: two lines later"),
                L("", "adc #2"),
                L("", "sta RASTER"),
                L("", "lda NEXT")]
    out += [
            L("poll", "cmp RASTER", "read in the instruction's 4th cycle"),
            L("", "bne poll"),
            L("phase", "ldx TA_LO", "the cycle of the line, as the timer has it:"),
            L("", "lda DVEC", "a look that came c cycles later waits c"),
            L("", "sec", "cycles less in the slide"),
            L("", "sbc corr,x"),
            L("", "sta VEC"),
            L("back", "rts"),
            "",
            "; pass: the monitor stops here after each test",
            L("pass", "rts"),
            L("seen", "!byte 0", "the count the first look saw"),
            "",
            L("vbit", "!byte $40", "BIT vbit: V set"),
            ]
    if irq:
        out += ["",
                "; irq: after the KERNAL's entry; its exit gives back Y, X and A",
                L("irq", "lda #1", "the raster's interrupt acknowledged"),
                L("", "sta IRR"),
                L("", "jmp IRQ_EXIT"),
                L("irqend")]
    for num, code, variant, n in (irq_tests() if irq else tests()):
        if ops.OPS[code][0] == "JMP" and ops.OPS[code][1] == "ind":
            out.append(L(f"v{num:03d}", f"!word n{num:03d}", "JMP () goes through here"))
            out.append(L("", f'!if <v{num:03d} = $ff {{ !error "a vector across a page" }}'))
    out += ["",
            "; delay: JMP (VEC) into the slide; every byte later, one cycle less",
            L("", "!align 255, 0"),
            L("delay", "jmp (VEC)"),
            L("slide", f"!fill {cfg['slide']}, $c9", "CMP #$C9 ..."),
            L("", "!byte $c5, $ea", "CMP $EA, or CMP #$C5 and NOP"),
            L("slidend", "rts"),
            L("corr", "!fill 65, 0", "the cycles to take off, by the count"),
            L("", '!if >slide != >corr+64 { !error "the slide crosses a page" }'),
            L("", '!if * > BUF { !error "the program runs into BUF" }'),
            "",
            '!source "detect.inc"']
    return out, turns


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    shutil.copy(os.path.join(ROOT, "ch25", "detect.inc"), os.path.join(HERE, "detect.inc"))
    text, _turns = body()
    files = {"tests.inc": text}
    for which, ctrl in PROGRAMS.items():
        files[f"{which}.asm"] = source(ctrl, which)
    files["irq.asm"] = body(IRQ)[0]
    for f, lines in files.items():
        for line in lines:
            assert len(line) <= WIDTH, (f, line)
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write("\n".join(lines) + "\n")
    print(len(tests()), "tests,", len(irq_tests()), "for the interrupt")


if __name__ == "__main__":
    main()
