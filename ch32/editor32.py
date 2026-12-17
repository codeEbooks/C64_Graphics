#!/usr/bin/env python3
"""editor32.py -- chapter 32's editor in Python, pass by pass.

Editor.step(joy, key) is one pass of editor.asm's main loop: the joystick
(the names of the lines held), then the key the KERNAL's buffer gives (a
PETSCII code, or None), then the animation; screen() is what the pass
leaves in the screen's kilobyte, Color RAM and the VIC-II's registers. The
disk is a dictionary of files, name to bytes, and the drive's messages are
the ones its command channel gives. The tables (keys, glyphs, colours,
places on the screen) are gen32's, the same the program is assembled from.

cap32.py plays the same performance to the program in VICE and saves its
memory; meas32.py holds the two to each other, byte for byte.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen32 as G               # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import vicmem                   # noqa: E402

BITS = {"up": 1, "down": 2, "left": 4, "right": 8, "fire": 16}
OK = "00, OK,00,00"
EXISTS = "63, FILE EXISTS,00,00"
NOT_FOUND = "62, FILE NOT FOUND,00,00"
KEYS = {k: r for k, r, _w in G.KEYS}


class Editor:
    shape = G.SPRITE

    def __init__(self, disk=None, extra=()):
        self.data = self.fresh_data()
        self.setup = [G.DEFAULTS[k] for k in G.SETTINGS]
        self.cx = self.cy = self.cur = self.anim = self.shown = 0
        self.jlast = self.jwait = 0
        self.mode = 0
        self.name = []
        self.pen = 1
        self.atick = 1
        self.msg = G.scr(self.shape.help.ljust(40))
        self.disk = dict(disk or {})
        self.seq = set()                # the names of the sequential files
        self.keys = {k: r for k, r, _w in self.shape.keys}
        for k, r, _w in extra:
            self.keys[k] = r
        self.log = []                   # what each pass did, for the book

    def fresh_data(self):
        return bytearray(64 * G.NFRAMES)

    # --- the settings, by name
    @property
    def count(self):
        return self.setup[0]

    @property
    def multi(self):
        return self.setup[1]

    def frame(self, n=None):
        n = self.cur if n is None else n
        size = self.shape.size
        return self.data[size * n:size * n + size]

    def put_frame(self, f):
        size = self.shape.size
        self.data[size * self.cur:size * self.cur + size] = f

    # --- one pass
    def step(self, joy=(), key=None):
        if not self.mode:
            jnow = sum(BITS[n] for n in joy)
            if jnow & 16:
                self.paint()
            d = jnow & 15
            if d == 0:
                self.jlast = 0
            elif d != self.jlast:
                self.jlast = d
                self.jwait = G.DELAY
                self.move(d)
            else:
                self.jwait = (self.jwait - 1) & 0xFF
                if self.jwait == 0:
                    self.jwait = G.RATE
                    self.move(d)
        if key:
            if self.mode:
                self.typing(key)
            elif key in self.keys:
                getattr(self, self.keys[key])(key)
        if self.anim:
            self.atick = (self.atick - 1) & 0xFF
            if self.atick == 0:
                self.atick = G.SPEED
                self.shown += 1
                if self.shown >= self.count:
                    self.shown = 0

    def move(self, d):
        step = 2 if self.multi else 1
        if d & 1 and self.cy > 0:
            self.cy -= 1
        if d & 2 and self.cy < self.shape.rows - 1:
            self.cy += 1
        if d & 4 and self.cx >= step:
            self.cx -= step
        if d & 8 and self.cx + step < self.shape.cols:
            self.cx += step

    def paint(self, _key=None):
        i = self.shape.size * self.cur + self.shape.bpr * self.cy + self.cx // 8
        b = self.cx & 7
        if not self.multi:
            mask = 0x80 >> b
            self.data[i] = self.data[i] | mask if self.pen else self.data[i] & ~mask & 0xFF
        else:
            k = b // 2
            self.data[i] = (self.data[i] & ~(3 << (6 - 2 * k)) & 0xFF) | (self.pen << (6 - 2 * k))

    # --- the keys
    def k_up(self, _k):
        self.move(1)

    def k_down(self, _k):
        self.move(2)

    def k_left(self, _k):
        self.move(4)

    def k_right(self, _k):
        self.move(8)

    def k_pen(self, k):
        p = k - 0x30
        if self.multi or p < 2:
            self.pen = p

    def k_mode(self, _k):
        self.setup[1] ^= 1
        if self.multi:
            self.cx &= 0xFE
        elif self.pen >= 2:
            self.pen = 1

    def _colour(self, i):
        self.setup[i] = (self.setup[i] + 1) & 15

    def k_f1(self, _k):
        self._colour(2)

    def k_f3(self, _k):
        self._colour(3)

    def k_f5(self, _k):
        self._colour(4)

    def k_f7(self, _k):
        self._colour(5)

    def k_next(self, _k):
        self.cur = self.cur + 1 if self.cur + 1 < self.count else 0

    def k_prev(self, _k):
        self.cur = self.cur - 1 if self.cur > 0 else self.count - 1

    def k_add(self, _k):
        if self.count >= G.NFRAMES:
            return
        n = self.count
        self.data[64 * n:64 * n + 64] = self.frame()
        self.cur = n
        self.setup[0] += 1

    def k_drop(self, _k):
        if self.count < 2:
            return
        self.setup[0] -= 1
        self.shown = 0
        if self.cur >= self.count:
            self.cur = self.count - 1

    def k_anim(self, _k):
        self.anim ^= 1
        self.atick = G.SPEED
        self.shown = self.cur

    def k_clear(self, _k):
        self.put_frame(bytes(self.shape.size))

    def k_save(self, _k):
        self.mode, self.name = 0x53, []
        self.prompt()

    def k_load(self, _k):
        self.mode, self.name = 0x4C, []
        self.prompt()

    def k_mirror(self, _k):
        f = self.frame()
        for r in range(G.ROWS):
            bits = f[3 * r] << 16 | f[3 * r + 1] << 8 | f[3 * r + 2]
            w = 2 if self.multi else 1
            cells = [(bits >> (24 - w * (i + 1))) & ((1 << w) - 1) for i in range(24 // w)]
            out = 0
            for c in reversed(cells):
                out = out << w | c
            f[3 * r:3 * r + 3] = out.to_bytes(3, "big")
        self.put_frame(f)

    def k_write(self, _k):
        self.mode, self.name = 0x57, []
        self.prompt()

    # --- a name, and the disk
    def typing(self, k):
        if k == G.RETURN:
            what, self.mode = self.mode, 0
            {0x53: self.save, 0x4C: self.load, 0x57: self.write}[what]()
        elif k == G.STOP:
            self.mode = 0
            self.msg = G.scr(self.shape.help.ljust(40))
        elif k == G.DEL:
            if self.name:
                self.name.pop()
                self.prompt()
        elif 0x20 <= k < 0x60 and len(self.name) < G.NAME_MAX:
            self.name.append(k)
            self.prompt()

    def prompt(self):
        text = G.scr(G.PROMPT[chr(self.mode)])
        text += [G.petscii_to_screen(c) for c in self.name] + [G.SWATCH]
        self.msg = text + [0x20] * (40 - len(text))

    def status(self, message):
        text = [G.petscii_to_screen(ord(c)) for c in message][:40]
        self.msg = text + [0x20] * (40 - len(text))

    def file_bytes(self):
        base = self.shape.base
        return bytes([base & 0xFF, base >> 8]) + bytes(self.data) + bytes(self.setup)

    def source_text(self):
        """what W writes: PETSCII, which for these characters is ASCII"""
        texts = {label: text.encode() for label, text in G.WTEXTS}
        out = b""
        for n in range(self.count):
            out += texts["wt_frame"] + bytes([0x31 + n]) + b"\r"
            f = self.frame(n)
            for r in range(G.ROWS):
                out += texts["wt_byte"] + b",".join(
                    b"%" + bytes(0x23 if b >> (7 - i) & 1 else 0x2E for i in range(8))
                    for b in f[3 * r:3 * r + 3]) + b"\r"
            out += texts["wt_pad"]
        return out

    def write(self):
        name = bytes(self.name)
        if name in self.disk:
            self.status(EXISTS)
        else:
            self.disk[name] = self.source_text()
            self.seq.add(name)
            self.status(OK)
        self.log.append(("write", name, self.msg_text()))

    def save(self):
        name = bytes(self.name)
        if name in self.disk:
            self.status(EXISTS)
        else:
            self.disk[name] = self.file_bytes()
            self.status(OK)
        self.log.append(("save", name, self.msg_text()))

    def load(self):
        name = bytes(self.name)
        if name not in self.disk:
            self.status(NOT_FOUND)
            self.log.append(("load", name, self.msg_text()))
            return
        body = self.disk[name][2:]
        mem = bytearray(self.data) + bytearray(self.setup)
        mem[:len(body)] = body
        self.data[:] = mem[:len(self.data)]
        self.setup = list(mem[len(self.data):len(self.data) + len(self.setup)])
        end = G.FRAMES + len(body)
        self.status(OK)
        if end < G.SETUP_END:
            self.setup[0] = ((end - G.FRAMES + 63) // 64) & 0xFF
        c = self.setup[0]
        self.setup[0] = 1 if c == 0 else min(c, G.NFRAMES)
        self.setup[1] &= 1
        if self.multi:
            self.cx &= 0xFE
        self.cur = self.anim = self.shown = 0
        if not self.multi and self.pen >= 2:
            self.pen = 1
        self.log.append(("load", name, self.msg_text()))

    def msg_text(self):
        return "".join(chr(c + 0x40) if 1 <= c <= 26 else chr(c) for c in self.msg).rstrip()

    # --- what the pass leaves on the screen
    def pcol(self):
        return [G.DOT_COLOUR, self.setup[3], self.setup[2], self.setup[4]]

    def common_screen(self):
        """the box, the labels, the grid, the panel's fields that both editors
        have, the message line: (1024 screen codes, 1000 colours)"""
        s = self.shape
        codes = [0x20] * 1024
        cols = [G.TEXT_COLOUR] * 1000
        put = lambda r, c, v: codes.__setitem__(40 * r + c, v)          # noqa: E731
        top, bottom = G.BOX_ROW, G.GRID_ROW + s.rows
        for c in range(1, s.cols + 1):
            put(top, G.BOX_COL + c, G.BOX["h"])
            put(bottom, G.BOX_COL + c, G.BOX["h"])
        put(top, G.BOX_COL, G.BOX["tl"])
        put(top, G.BOX_COL + s.cols + 1, G.BOX["tr"])
        put(bottom, G.BOX_COL, G.BOX["bl"])
        put(bottom, G.BOX_COL + s.cols + 1, G.BOX["br"])
        for r in range(s.rows):
            put(G.GRID_ROW + r, G.BOX_COL, G.BOX["v"])
            put(G.GRID_ROW + r, G.BOX_COL + s.cols + 1, G.BOX["v"])
        for row, col, text in s.labels:
            for i, v in enumerate(G.scr(text)):
                put(row, col + i, v)
        for r in range(4):
            put(7 + r, s.swatch_col, G.SWATCH)
            cols[40 * (7 + r) + s.swatch_col] = self.setup[2 + r]
        # the grid
        f, pc = self.frame(), self.pcol()
        for r in range(s.rows):
            for x in range(s.cols):
                at = 40 * (G.GRID_ROW + r) + G.GRID_COL + x
                byte = f[s.bpr * r + x // 8]
                if not self.multi:
                    bit = byte >> (7 - x % 8) & 1
                    codes[at] = G.G["full"] if bit else G.G["dot"]
                    cols[at] = pc[2] if bit else pc[0]
                else:
                    k = (x % 8) // 2
                    v = byte >> (6 - 2 * k) & 3
                    codes[at] = (G.PAIR_LEFT if x % 2 == 0 else G.PAIR_RIGHT)[v]
                    cols[at] = pc[v]
        # the panel
        F = s.fields
        for i, v in enumerate(G.scr(G.MODE_TEXT[self.multi])):
            put(F["mode"][0], F["mode"][1] + i, v)
        put(*F["pen"], 0x30 | self.pen)
        x = self.cx >> 1 if self.multi else self.cx
        for (r, c), v in ((F["x"], x), (F["y"], self.cy)):
            put(r, c, 0x30 + v // 10)
            put(r, c + 1, 0x30 + v % 10)
        for i, v in enumerate(self.msg):
            put(G.MSG_ROW, i, v)
        return codes, cols

    def screen(self):
        """(1024 bytes of the screen's kilobyte, 1000 colours, {register: value})"""
        codes, cols = self.common_screen()
        put = lambda r, c, v: codes.__setitem__(40 * r + c, v)          # noqa: E731
        F = G.FIELDS
        put(*F["frame"], 0x30 | (self.cur + 1))
        put(*F["count"], 0x30 | self.count)
        for i, v in enumerate(G.scr(G.ANIM_TEXT[self.anim])):
            put(F["anim"][0], F["anim"][1] + i, v)
        # the sprite pointers: the cursor, then the previews
        shown = self.shown if self.anim else self.cur
        codes[0x3F8:0x3FB] = [G.CURSOR_BLOCK, G.BLOCK0 + shown, G.BLOCK0 + shown]
        vic = {0x00: G.GRID_X + 8 * self.cx, 0x01: G.GRID_Y + 8 * self.cy,
               0x02: G.PREVIEW[0], 0x03: G.PREVIEW[1],
               0x04: G.BIG[0] & 0xFF, 0x05: G.BIG[1], 0x10: (G.BIG[0] >> 8) << 2,
               0x15: 0b111, 0x17: 0b100, 0x1B: 0,
               0x1C: 0b110 if self.multi else 0,
               0x1D: 0b100 | (1 if self.multi else 0),
               0x20: G.BORDER_COLOUR, 0x21: self.setup[5],
               0x25: self.setup[3], 0x26: self.setup[4],
               0x27: G.CURSOR_COLOUR, 0x28: self.setup[2], 0x29: self.setup[2],
               0x18: G.MEMPTR_VALUE}
        return bytes(codes), cols, vic

    def memory(self):
        """the frames and SETUP as the program keeps them"""
        return bytes(self.data) + bytes(self.setup)


class CharEditor(Editor):
    """variation 1: the same editor, a character's 8 x 8 pixels and the set"""
    shape = G.CHAR

    def __init__(self, disk=None, extra=()):
        super().__init__(disk, extra)
        self.ctrl2 = 0x08

    def fresh_data(self):
        return bytearray(vicmem.rom("chargen")[:256 * 8])

    def k_next(self, _k):
        self.cur = (self.cur + 1) & 0xFF

    def k_prev(self, _k):
        self.cur = (self.cur - 1) & 0xFF

    def k_below(self, _k):
        self.cur = (self.cur + G.PV_WIDE) & 0xFF

    def k_above(self, _k):
        self.cur = (self.cur - G.PV_WIDE) & 0xFF

    def load(self):
        name = bytes(self.name)
        if name not in self.disk:
            self.status(NOT_FOUND)
            self.log.append(("load", name, self.msg_text()))
            return
        body = self.disk[name][2:]
        mem = bytearray(self.data) + bytearray(self.setup)
        mem[:len(body)] = body
        self.data[:] = mem[:len(self.data)]
        self.setup = list(mem[len(self.data):len(self.data) + len(self.setup)])
        self.status(OK)
        self.setup[1] &= 1
        if self.multi:
            self.cx &= 0xFE
        elif self.pen >= 2:
            self.pen = 1
        self.log.append(("load", name, self.msg_text()))

    def pcol(self):
        c = self.setup[2]
        if self.multi:
            return [G.DOT_COLOUR, self.setup[3], self.setup[4], c & 7]
        return [G.DOT_COLOUR, self.setup[3], c, c]

    def set_colour(self):
        """the Color RAM of the set on the screen"""
        return (self.setup[2] & 7) | 8 if self.multi else self.setup[2]

    def screen(self):
        codes, cols = self.common_screen()
        put = lambda r, c, v: codes.__setitem__(40 * r + c, v)          # noqa: E731
        F = self.shape.fields
        hexd = G.scr("0123456789ABCDEF")
        put(*F["char"], hexd[self.cur >> 4])
        put(F["char"][0], F["char"][1] + 1, hexd[self.cur & 15])
        for n in range(256):
            at = 40 * (G.PV_ROW + n // G.PV_WIDE) + G.PV_COL + n % G.PV_WIDE
            codes[at] = n
            cols[at] = self.set_colour()
        codes[0x3F8:0x3FA] = [G.CURSOR_BLOCK, G.CURSOR_BLOCK]
        mx = 24 + 8 * (G.PV_COL + self.cur % G.PV_WIDE)
        vic = {0x00: G.GRID_X + 8 * self.cx, 0x01: G.GRID_Y + 8 * self.cy,
               0x02: mx & 0xFF, 0x03: 50 + 8 * (G.PV_ROW + self.cur // G.PV_WIDE),
               0x10: (mx >> 8) << 1, 0x15: 0b11, 0x17: 0, 0x1B: 0,
               0x1D: 1 if self.multi else 0,
               0x20: G.BORDER_COLOUR, 0x21: self.setup[5],
               0x22: self.setup[3], 0x23: self.setup[4],
               0x27: G.CURSOR_COLOUR, 0x28: G.CURSOR_COLOUR,
               0x18: G.MEMPTR_VALUE, 0x16: 0x08}
        return bytes(codes), cols, vic


def play(performance, passes, disk=None, extra=(), cls=Editor):
    """the editor after `passes` passes of a performance: {pass: (joy, key)}"""
    e = cls(disk, extra)
    joy = ()
    for n in range(passes):
        j, k = performance.get(n, (None, None))
        if j is not None:
            joy = j
        e.step(joy, k)
    return e
