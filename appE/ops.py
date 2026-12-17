#!/usr/bin/env python3
"""ops.py -- appendix E: the 6510's 151 opcodes, as the manual gives them.

The manual is MOS Technology's "MCS6500 Microcomputer Family Programming
Manual" (1976): its list of instructions (appendix B) gives, for each of
the 56 instructions, the flags it changes and, for each addressing mode,
the opcode, the bytes and the cycles; its summary of single-cycle execution
(appendix A) gives what the processor does on the bus in each of those
cycles, a read or a write. The 6510 of the C64 is the 6502 with a port at
$00/$01: the same instructions, the same cycles.

This file is the manual and nothing else: measE.py compares what VICE's
seven C64s did with it, and stops at the first difference.

    OPS[opcode] = (instruction, mode, bytes, cycles)
    cycles      in the mode's ordinary case; READ_CROSS (the read crosses
                a page) adds one, and a branch adds one when it is taken
                and one more when it lands on another page
    PATTERN     the bus, cycle by cycle: R a read, W a write; the first is
                always the read of the opcode
"""

# the modes: how the manual writes the operand, and the bytes it takes
MODES = {
    "imp": ("", 1), "acc": ("A", 1), "imm": ("#nn", 2),
    "zp": ("nn", 2), "zpx": ("nn,X", 2), "zpy": ("nn,Y", 2),
    "abs": ("nnnn", 3), "absx": ("nnnn,X", 3), "absy": ("nnnn,Y", 3),
    "indx": ("(nn,X)", 2), "indy": ("(nn),Y", 2), "ind": ("(nnnn)", 3),
    "rel": ("label", 2),
}
MODE_NAMES = {
    "imp": "implied", "acc": "accumulator", "imm": "immediate",
    "zp": "zero page", "zpx": "zero page, X", "zpy": "zero page, Y",
    "abs": "absolute", "absx": "absolute, X", "absy": "absolute, Y",
    "indx": "indexed indirect", "indy": "indirect indexed", "ind": "indirect",
    "rel": "relative",
}

# the manual's appendix B, instruction by instruction: opcode, mode, cycles
TABLE = """
ADC 69 imm 2, 65 zp 3, 75 zpx 4, 6D abs 4, 7D absx 4, 79 absy 4, 61 indx 6, 71 indy 5
AND 29 imm 2, 25 zp 3, 35 zpx 4, 2D abs 4, 3D absx 4, 39 absy 4, 21 indx 6, 31 indy 5
ASL 0A acc 2, 06 zp 5, 16 zpx 6, 0E abs 6, 1E absx 7
BCC 90 rel 2
BCS B0 rel 2
BEQ F0 rel 2
BIT 24 zp 3, 2C abs 4
BMI 30 rel 2
BNE D0 rel 2
BPL 10 rel 2
BRK 00 imp 7
BVC 50 rel 2
BVS 70 rel 2
CLC 18 imp 2
CLD D8 imp 2
CLI 58 imp 2
CLV B8 imp 2
CMP C9 imm 2, C5 zp 3, D5 zpx 4, CD abs 4, DD absx 4, D9 absy 4, C1 indx 6, D1 indy 5
CPX E0 imm 2, E4 zp 3, EC abs 4
CPY C0 imm 2, C4 zp 3, CC abs 4
DEC C6 zp 5, D6 zpx 6, CE abs 6, DE absx 7
DEX CA imp 2
DEY 88 imp 2
EOR 49 imm 2, 45 zp 3, 55 zpx 4, 4D abs 4, 5D absx 4, 59 absy 4, 41 indx 6, 51 indy 5
INC E6 zp 5, F6 zpx 6, EE abs 6, FE absx 7
INX E8 imp 2
INY C8 imp 2
JMP 4C abs 3, 6C ind 5
JSR 20 abs 6
LDA A9 imm 2, A5 zp 3, B5 zpx 4, AD abs 4, BD absx 4, B9 absy 4, A1 indx 6, B1 indy 5
LDX A2 imm 2, A6 zp 3, B6 zpy 4, AE abs 4, BE absy 4
LDY A0 imm 2, A4 zp 3, B4 zpx 4, AC abs 4, BC absx 4
LSR 4A acc 2, 46 zp 5, 56 zpx 6, 4E abs 6, 5E absx 7
NOP EA imp 2
ORA 09 imm 2, 05 zp 3, 15 zpx 4, 0D abs 4, 1D absx 4, 19 absy 4, 01 indx 6, 11 indy 5
PHA 48 imp 3
PHP 08 imp 3
PLA 68 imp 4
PLP 28 imp 4
ROL 2A acc 2, 26 zp 5, 36 zpx 6, 2E abs 6, 3E absx 7
ROR 6A acc 2, 66 zp 5, 76 zpx 6, 6E abs 6, 7E absx 7
RTI 40 imp 6
RTS 60 imp 6
SBC E9 imm 2, E5 zp 3, F5 zpx 4, ED abs 4, FD absx 4, F9 absy 4, E1 indx 6, F1 indy 5
SEC 38 imp 2
SED F8 imp 2
SEI 78 imp 2
STA 85 zp 3, 95 zpx 4, 8D abs 4, 9D absx 5, 99 absy 5, 81 indx 6, 91 indy 6
STX 86 zp 3, 96 zpy 4, 8E abs 4
STY 84 zp 3, 94 zpx 4, 8C abs 4
TAX AA imp 2
TAY A8 imp 2
TSX BA imp 2
TXA 8A imp 2
TXS 9A imp 2
TYA 98 imp 2
"""

# what each instruction does, and the flags it changes (P: all of them,
# pulled from the stack; B I: BRK pushes P with B set, then sets I)
WHAT = {
    "ADC": ("adds memory and the carry to A", "N V Z C"),
    "AND": ("ANDs memory with A", "N Z"),
    "ASL": ("shifts left, bit 7 into C", "N Z C"),
    "BCC": ("branches if C is 0", ""),
    "BCS": ("branches if C is 1", ""),
    "BEQ": ("branches if Z is 1", ""),
    "BIT": ("tests memory against A", "N V Z"),
    "BMI": ("branches if N is 1", ""),
    "BNE": ("branches if Z is 0", ""),
    "BPL": ("branches if N is 0", ""),
    "BRK": ("interrupts itself", "B I"),
    "BVC": ("branches if V is 0", ""),
    "BVS": ("branches if V is 1", ""),
    "CLC": ("clears C", "C"),
    "CLD": ("clears D", "D"),
    "CLI": ("clears I: interrupts come", "I"),
    "CLV": ("clears V", "V"),
    "CMP": ("compares A with memory", "N Z C"),
    "CPX": ("compares X with memory", "N Z C"),
    "CPY": ("compares Y with memory", "N Z C"),
    "DEC": ("takes 1 from memory", "N Z"),
    "DEX": ("takes 1 from X", "N Z"),
    "DEY": ("takes 1 from Y", "N Z"),
    "EOR": ("exclusive-ORs memory with A", "N Z"),
    "INC": ("adds 1 to memory", "N Z"),
    "INX": ("adds 1 to X", "N Z"),
    "INY": ("adds 1 to Y", "N Z"),
    "JMP": ("jumps", ""),
    "JSR": ("calls a subroutine", ""),
    "LDA": ("loads A", "N Z"),
    "LDX": ("loads X", "N Z"),
    "LDY": ("loads Y", "N Z"),
    "LSR": ("shifts right, bit 0 into C", "N Z C"),
    "NOP": ("does nothing", ""),
    "ORA": ("ORs memory with A", "N Z"),
    "PHA": ("pushes A", ""),
    "PHP": ("pushes P", ""),
    "PLA": ("pulls A", "N Z"),
    "PLP": ("pulls P", "P"),
    "ROL": ("rotates left through C", "N Z C"),
    "ROR": ("rotates right through C", "N Z C"),
    "RTI": ("returns from an interrupt", "P"),
    "RTS": ("returns from a subroutine", ""),
    "SBC": ("subtracts memory and the borrow from A", "N V Z C"),
    "SEC": ("sets C", "C"),
    "SED": ("sets D", "D"),
    "SEI": ("sets I: no interrupt", "I"),
    "STA": ("stores A", ""),
    "STX": ("stores X", ""),
    "STY": ("stores Y", ""),
    "TAX": ("copies A to X", "N Z"),
    "TAY": ("copies A to Y", "N Z"),
    "TSX": ("copies S to X", "N Z"),
    "TXA": ("copies X to A", "N Z"),
    "TXS": ("copies X to S", ""),
    "TYA": ("copies Y to A", "N Z"),
}
FLAG_BITS = {"N": 0x80, "V": 0x40, "D": 0x08, "I": 0x04, "Z": 0x02, "C": 0x01}
P_BITS = 0xCF                   # the six flags a pull sets: NV-- DIZC

# the kind of an instruction that takes memory: it reads it, writes it, or
# reads it and writes it back (read-modify-write)
WRITE = {"STA", "STX", "STY"}
RMW = {"ASL", "LSR", "ROL", "ROR", "INC", "DEC"}
BRANCH = {"BCC", "BCS", "BEQ", "BMI", "BNE", "BPL", "BVC", "BVS"}
READ_CROSS = {"absx", "absy", "indy"}     # a read here crossing a page: one more cycle

# the manual's appendix A: the bus, cycle by cycle, for each mode and kind
PATTERN = {
    ("imm", "read"): "RR", ("imp", ""): "RR", ("acc", "rmw"): "RR",
    ("zp", "read"): "RRR", ("zp", "write"): "RRW", ("zp", "rmw"): "RRRWW",
    ("zpx", "read"): "RRRR", ("zpx", "write"): "RRRW", ("zpx", "rmw"): "RRRRWW",
    ("zpy", "read"): "RRRR", ("zpy", "write"): "RRRW",
    ("abs", "read"): "RRRR", ("abs", "write"): "RRRW", ("abs", "rmw"): "RRRRWW",
    ("absx", "read"): "RRRR", ("absx", "write"): "RRRRW", ("absx", "rmw"): "RRRRRWW",
    ("absy", "read"): "RRRR", ("absy", "write"): "RRRRW",
    ("indx", "read"): "RRRRRR", ("indx", "write"): "RRRRRW",
    ("indy", "read"): "RRRRR", ("indy", "write"): "RRRRRW",
    ("rel", ""): "RR",
    ("JMP", "abs"): "RRR", ("JMP", "ind"): "RRRRR", ("JSR", "abs"): "RRRWWR",
    ("RTS", "imp"): "RRRRRR", ("RTI", "imp"): "RRRRRR", ("BRK", "imp"): "RRWWWRR",
    ("PHA", "imp"): "RRW", ("PHP", "imp"): "RRW", ("PLA", "imp"): "RRRR",
    ("PLP", "imp"): "RRRR",
}
SPECIAL = {"JMP", "JSR", "RTS", "RTI", "BRK", "PHA", "PHP", "PLA", "PLP"}

OPS = {}
for row in TABLE.strip().splitlines():
    name, rest = row.split(" ", 1)
    for item in rest.split(", "):
        code, mode, cycles = item.split()
        OPS[int(code, 16)] = (name, mode, MODES[mode][1], int(cycles))


def kind(name, mode):
    """read, write, rmw, or '' for an instruction that takes no memory"""
    if mode in ("imp", "rel"):
        return ""
    if name in WRITE:
        return "write"
    if name in RMW:
        return "rmw"
    return "read"


def pattern(code, extra=0):
    """the manual's bus for an opcode; `extra` more cycles (a page crossed,
    a branch taken) are reads, put before the last"""
    name, mode, _b, cycles = OPS[code]
    p = PATTERN[(name, mode)] if name in SPECIAL else PATTERN[(mode, kind(name, mode))]
    assert len(p) == cycles, (name, mode)
    return p[:-1] + "R" * extra + p[-1] if extra else p


def flags(name):
    """the bits of P the instruction may change"""
    f = WHAT[name][1]
    if f == "P":
        return P_BITS
    return sum(FLAG_BITS.get(x, 0) for x in f.split())


assert len(OPS) == 151 and len({v[0] for v in OPS.values()}) == 56 == len(WHAT)
for _c in OPS:
    pattern(_c)
