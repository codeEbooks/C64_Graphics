#!/usr/bin/env python3
"""world31.py -- chapter 31's game, in Python: the map, the rules, and the
demonstration's joystick, frame by frame.

    python3 world31.py          prints the demonstration's route

gen31.py writes the game in assembly from the same constants; meas31.py
runs this model next to the photographs and checks that the machine's RAM
holds, after each pass of the main program, what the model holds: the
player, the camera, the enemies, the score, the energy, the gems, the map.
Nothing here is drawn on the screen: it is the arithmetic of the game.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch28"))
import gen28 as G28             # noqa: E402

SP = 0x20
CODE = G28.CODE                 # the tiles' glyphs: chapter 10's, $40-$52

# --------------------------------------------------------------------------- the map

# a mine of 32 x 16 tiles, two cells by two: 64 x 32 cells, a byte a cell. Five
# floors, the ground the last; the player stands on a floor, two tiles of room
# above it; ladders join the floors.
MAP = [
    # 0         1         2         3
    # 01234567890123456789012345678901
    "EEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEE",   # 0
    "E...*.........*.........*.....*E",   # 1
    "E.....$.....$.......$.....$....E",   # 2
    "E===H=========XX=====H=========E",   # 3
    "E...H..*.........*...H....*....E",   # 4
    "E.$.H......$....$....H...$...$.E",   # 5
    "E=========H=====XX=======H=====E",   # 6
    "E....*....H...*..........H..*..E",   # 7
    "E..$......H..$.....$.....H.$...E",   # 8
    "E..===H==========H=====BBB=====E",   # 9
    "E.....H.....*....H.......*.....E",   # 10
    "E.$...H..$....$..H...$.....$...E",   # 11
    "E============H======XX===H=====E",   # 12
    "E....*.......H.....*.....H...*.E",   # 13
    "E..$.....$...H...$...$...H..$..E",   # 14
    "EGGGGGGG~~GGGGGGGGGGGGGGGGGGGGGE",   # 15
]
TILES_W, TILES_H = 32, 16
COLS, ROWS = 2 * TILES_W, 2 * TILES_H           # 64 x 32 cells
WIDTH, HEIGHT = 8 * COLS, 8 * ROWS              # 512 x 256 pixels
assert len(MAP) == TILES_H and all(len(r) == TILES_W for r in MAP)
TILE = G28.TILE                 # chapter 28's tiles, the same letters


def cell(c, r):
    t = TILE[MAP[r // 2][c // 2]]
    return t[2][2 * (r % 2) + c % 2]


def map_bytes():
    return bytes(cell(c, r) for r in range(ROWS) for c in range(COLS))


GEM = [CODE["gem"] + k for k in range(4)]

# what a cell is to the player: a bit for each thing it can be
SOLID, FLOOR, LADDER, GEMBIT, HURT = 1, 2, 4, 8, 16
KIND = {CODE["brick"]: SOLID | FLOOR, CODE["grass"]: SOLID | FLOOR,
        CODE["earth"]: SOLID | FLOOR, CODE["surf"]: FLOOR | HURT,
        CODE["deep water"]: FLOOR | HURT, CODE["belt"]: FLOOR,
        CODE["fire"]: FLOOR | HURT, CODE["coals"]: SOLID | FLOOR,
        CODE["ladder"]: LADDER, CODE["ladder"] + 1: LADDER, CODE["girder"]: FLOOR}
for _g in GEM:
    KIND[_g] = GEMBIT


def kinds():
    return bytes(KIND.get(c, 0) for c in range(256))


# --------------------------------------------------------------------------- the player

# the sprite: 24 x 21; the figure fills columns 6-17. Its centre column is X + 12,
# its feet stand on the row Y + 21
CENTRE, FEET = 12, 21
LEFT_EDGE, RIGHT_EDGE = 5, 18                    # the columns tested before a step
HEAD = 16                                         # a wall is tested at FEET - 1 and FEET - 16
GEM_ROW = 8                                       # a gem is picked at FEET - 8
UP, DOWN, LEFTB, RIGHTB, FIRE = 1, 2, 4, 8, 16

# the camera: the world's pixel at the window's top left (X 31, line 55);
# 8 mx + 7 - XSCROLL across and 8 my + 7 - YSCROLL down (chapter 28)
CAMX_MAX = 8 * (COLS - 40) + 7                     # 199: mx at most 24
CAMY_MAX = 8 * (ROWS - 19) + 7                     # 111: my at most 13
# the dead zone: the camera moves when the player leaves it (pixels from the
# window's top left, the sprite's top left corner)
ZONE = dict(x=(120, 160), y=(48, 80))
LOCKED = dict(x=(140, 140), y=(64, 64))
SX_OFF, SY_OFF = 31, 54         # sprite X = world X - camera + 31; Y: + 54
CULL_Y = (34, 175)              # an enemy is drawn if its sprite's Y is in here...
CULL_X = (8, 334)               # ...and its X in here
ENERGY_MAX = 192                # 24 cells of the bar, eight steps each
SCORE_GEM = 10

PLAYER_START = (140, 75)        # on the second floor
FRAMES_WALK = 4                 # the walking legs change every four pixels

# player shapes: blocks; enemies' shapes: chapter 29's four
FIRST_BLOCK = 240
ENEMY_SHAPES = ["orb", "ring", "diamond", "star"]
PLAYER_SHAPES = ["right, legs together", "right, legs apart", "left, legs together",
                 "left, legs apart", "climbing, left hand up", "climbing, right hand up"]
PLAYER_BLOCK = FIRST_BLOCK + len(ENEMY_SHAPES)

# --------------------------------------------------------------------------- the enemies

# (axis, base X, base Y, range, start, direction): axis 0 walks across between
# base X and base X + range at Y base Y; axis 1 flies up and down
FLOOR_Y = {f: 16 * f - 21 for f in (3, 6, 9, 12, 15)}   # a sprite standing on floor f
ENEMIES = [
    (0, 24, FLOOR_Y[3], 120, 30, 1), (0, 280, FLOOR_Y[3], 160, 90, -1),
    (0, 360, FLOOR_Y[3], 100, 10, 1),
    (0, 100, FLOOR_Y[6], 90, 60, -1), (0, 200, FLOOR_Y[6], 140, 20, 1),
    (0, 300, FLOOR_Y[6], 80, 70, -1), (0, 420, FLOOR_Y[6], 60, 0, 1),
    (0, 40, FLOOR_Y[9], 130, 100, 1), (0, 190, FLOOR_Y[9], 120, 50, -1),
    (0, 330, FLOOR_Y[9], 140, 120, 1),
    (0, 60, FLOOR_Y[12], 110, 40, 1), (0, 250, FLOOR_Y[12], 170, 160, -1),
    (0, 120, FLOOR_Y[15], 200, 80, 1),
    (1, 84, 40, 120, 20, 1), (1, 236, 30, 150, 100, -1), (1, 380, 60, 130, 64, 1),
]
MORE = [
    (0, 150, FLOOR_Y[3], 90, 45, -1), (0, 30, FLOOR_Y[6], 50, 10, 1),
    (0, 260, FLOOR_Y[9], 50, 25, 1), (0, 400, FLOOR_Y[12], 80, 70, -1),
    (0, 330, FLOOR_Y[15], 140, 30, 1), (1, 60, 50, 140, 90, -1),
    (1, 300, 20, 160, 10, 1), (1, 460, 40, 140, 120, -1),
]
ENEMY_COLOURS = [7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 3]
GAP = 28                        # chapter 29: a sprite's next object at least this far below
SLOTS = 7                       # sprites 0-6 shared by the enemies; 7 the player's


_SHAPES = {}


def shape_pixels(block):
    """the set pixels of a block of shapes.bin, as (x, y)"""
    if not _SHAPES:
        data = open(os.path.join(HERE, "shapes.bin"), "rb").read()
        for k in range(len(data) // 64):
            px = set()
            for y in range(21):
                for x in range(24):
                    if data[64 * k + 3 * y + x // 8] >> (7 - x % 8) & 1:
                        px.add((x, y))
            _SHAPES[FIRST_BLOCK + k] = px
    return _SHAPES[block]


def touching(player, shown):
    """sprite 7 and a drawn enemy share a pixel: what sets bit 7 of $D01E"""
    pxs, pys, pshape = player
    mine = {(pxs + x, pys + y) for x, y in shape_pixels(pshape)}
    for _ob, sx, sy, block in shown:
        if abs(sx - pxs) < 24 and abs(sy - pys) < 21:
            if any((sx + x, sy + y) in mine for x, y in shape_pixels(block)):
                return 1
    return 0


def enemy_list(n):
    out = (ENEMIES + MORE)[:n]
    assert len(out) == n
    for axis, bx, by, rng, p, d in out:
        assert 0 < p < rng and d in (1, -1) or p == 0 and d == 1, (bx, by)
        if axis == 0:
            assert 0 <= bx and bx + rng + 24 <= WIDTH
        else:
            assert 0 <= by and by + rng + 21 <= HEIGHT
    return out


# --------------------------------------------------------------------------- the demonstration

# the joystick of the demonstration: (frames, what is held), one entry a pass of
# the main program. It walks the player round the mine: gems, a ladder down, a
# fire, a few enemies.
TAPE = [
    (6, 0), (12, RIGHTB), (48, DOWN), (114, RIGHTB), (48, DOWN), (40, LEFTB),
    (20, 0), (60, RIGHTB), (60, LEFTB),
]


def tape_inputs(tape=TAPE, n=400):
    out = []
    while len(out) < n:
        for frames, bits in tape:
            out += [bits] * frames
    return out[:n]


# --------------------------------------------------------------------------- the rules

class Game:
    """the state after each pass of the main program, as the C64 keeps it.
    variant: "game" (the whole screen), "locked" (no dead zone), "sink" (the
    floor read from the screen, as if it did not scroll); n: enemies"""

    def __init__(self, n=16, variant="game", player=True, scoring=True):
        self.map = bytearray(map_bytes())
        self.kind = kinds()
        self.n = n
        self.variant = variant
        self.player = player
        self.scoring = scoring
        self.order = list(range(n))
        self.history = []
        self.px, self.py = PLAYER_START
        self.face = 0
        self.climb = 0
        self.energy = ENERGY_MAX
        self.score = 0
        self.gems = 0
        self.en = [list(e) for e in enemy_list(n)]
        cx, cy = self.start_camera()
        self.mx, self.xs = cx // 8, 7 - cx % 8
        self.my, self.ys = cy // 8, 7 - cy % 8
        self.pdx = self.pdy = 0         # the move the next frame's interrupt makes
        self.wdx = self.wdy = 0         # the move after it, planned by this pass
        self.cdx = self.cdy = 0         # the coarse step the screen behind holds
        self.front = 0
        self.screens = None             # sink: the two screens, kept as the C64 keeps them
        self.passes = 0

    def start_camera(self):
        px, py = PLAYER_START
        cx = min(max(px - 140, 0), CAMX_MAX)
        cy = min(max(py - 64, 0), CAMY_MAX)
        return cx, cy

    # the camera now, and after the pending move
    def camx(self):
        return 8 * self.mx + 7 - self.xs

    def camy(self):
        return 8 * self.my + 7 - self.ys

    def cellat(self, x, y):
        return self.map[(y >> 3) * COLS + (x >> 3)]

    def cell_seen(self, x, y):
        """sink.asm: the cell read from the screen in front, its column and
        row worked out from the sprite's place as if XSCROLL were 0 and
        YSCROLL 3, the values after power-on"""
        X = x - self.camx() + 31
        line = y - self.camy() + 55
        c, r = (X - 24) >> 3, (line - 51) >> 3
        assert 0 <= c < 40 and 0 <= r < 19, (c, r)
        return self.screen_cell(self.front, c, r)

    def screen_cell(self, which, c, r):
        """the code in column c, row r of a screen: what the copies left there"""
        return self.screens[which][40 * r + c]

    def look(self, x, y):
        return self.kind[self.cell_seen(x, y) if self.variant == "sink" else self.cellat(x, y)]

    def step_player(self, joy):
        cx, feet = self.px + CENTRE, self.py + FEET
        fk = self.look(cx, feet)
        bk = self.look(cx, feet - 1)
        if joy & UP and bk & LADDER:
            self.py -= 1
            self.climb = 1
        elif joy & DOWN and fk & LADDER:
            self.py += 1
            self.climb = 1
        elif not fk & (FLOOR | LADDER):
            self.py += 1                    # nothing underfoot: a pixel down
            self.climb = 0
        else:
            self.climb = 0
            if joy & RIGHTB:
                self.face = 0
                x = self.px + RIGHT_EDGE
                if not (self.look(x, feet - 1) | self.look(x, feet - HEAD)) & SOLID:
                    self.px += 1
            elif joy & LEFTB:
                self.face = 1
                x = self.px + LEFT_EDGE
                if not (self.look(x, feet - 1) | self.look(x, feet - HEAD)) & SOLID:
                    self.px -= 1
        hurt = 1 if self.look(self.px + CENTRE, self.py + FEET) & HURT else 0
        # a gem: the cell at the player's middle
        gx, gy = self.px + CENTRE, self.py + FEET - GEM_ROW
        g = self.cellat(gx, gy)
        picked = None
        if self.kind[g] & GEMBIT:
            c0, r0 = (gx >> 3) & ~1, (gy >> 3) & ~1
            picked = (c0, r0)
            for dr in (0, 1):
                for dc in (0, 1):
                    self.map[(r0 + dr) * COLS + c0 + dc] = SP
            self.score += SCORE_GEM
            self.gems += 1
        return hurt, picked

    def shape(self):
        if self.climb:
            return PLAYER_BLOCK + 4 + ((self.py >> 2) & 1)
        return PLAYER_BLOCK + 2 * self.face + ((self.px >> 2) & 1)

    def plan_camera(self, ax, ay):
        zone = LOCKED if self.variant == "locked" else ZONE
        rx, ry = self.px - ax, self.py - ay
        wdx = 1 if rx > zone["x"][1] and ax < CAMX_MAX else -1 if rx < zone["x"][0] and ax > 0 else 0
        wdy = 1 if ry > zone["y"][1] and ay < CAMY_MAX else -1 if ry < zone["y"][0] and ay > 0 else 0
        return wdx, wdy

    def step_enemies(self):
        for e in self.en:
            axis, bx, by, rng, p, d = e
            p += d
            if p == 0 or p == rng:
                d = -d
            e[4], e[5] = p, d

    def enemy_xy(self, e):
        axis, bx, by, rng, p, d = e
        return (bx + p, by) if axis == 0 else (bx, by + p)

    def hits(self):
        for e in self.en:
            x, y = self.enemy_xy(e)
            if -15 <= x - self.px <= 15 and -18 <= y - self.py <= 18:
                return 1
        return 0

    def objects(self, ax, ay):
        """each enemy's sprite Y, X, or None if it is not drawn"""
        out = []
        for e in self.en:
            x, y = self.enemy_xy(e)
            sx, sy = x - ax + SX_OFF, y - ay + SY_OFF
            ok = CULL_X[0] <= sx <= CULL_X[1] and CULL_Y[0] <= sy <= CULL_Y[1]
            out.append((sy, sx) if ok else None)
        return out

    def frame_interrupt(self, ready=True):
        """line 251: if the pass is ready, the move planned a pass ago; the
        copy for the move just planned"""
        if not ready:
            return
        mdx, mdy = self.pdx, self.pdy
        self.pdx, self.pdy = self.wdx, self.wdy
        step = False
        if mdx == 1:
            self.xs -= 1
            if self.xs < 0:
                self.xs, self.mx, step = 7, self.mx + 1, True
        elif mdx == -1:
            self.xs += 1
            if self.xs > 7:
                self.xs, self.mx, step = 0, self.mx - 1, True
        if mdy == 1:
            self.ys -= 1
            if self.ys < 0:
                self.ys, self.my, step = 7, self.my + 1, True
        elif mdy == -1:
            self.ys += 1
            if self.ys > 7:
                self.ys, self.my, step = 0, self.my - 1, True
        if step:
            self.front ^= 1
        assert 0 <= self.mx <= COLS - 40 and 0 <= self.my <= ROWS - 19
        # ahead: the coarse step the next move makes, copied now
        cdx = cdy = 0
        if self.pdx == 1 and self.xs == 0:
            cdx = 1
        elif self.pdx == -1 and self.xs == 7:
            cdx = -1
        if self.pdy == 1 and self.ys == 0:
            cdy = 1
        elif self.pdy == -1 and self.ys == 7:
            cdy = -1
        self.cdx, self.cdy = cdx, cdy
        if self.screens is not None and (cdx or cdy):
            self.copy_behind()

    def fill_screens(self):
        """sink.asm keeps the two screens; the setup writes the front one"""
        self.screens = [bytearray(1000), bytearray(1000)]
        self.screens[1][:] = bytes([SP]) * 1000
        for r in range(19):
            for c in range(40):
                self.screens[0][40 * r + c] = self.map[(self.my + r) * COLS + self.mx + c]

    def copy_behind(self):
        nmx, nmy = self.mx + self.cdx, self.my + self.cdy
        f, b = self.screens[self.front], self.screens[self.front ^ 1]
        for r in range(19):
            for c in range(40):
                sr, sc = r + self.cdy, c + self.cdx
                if 0 <= sr < 19 and 0 <= sc < 40:
                    b[40 * r + c] = f[40 * sr + sc]
                else:
                    b[40 * r + c] = self.map[(nmy + r) * COLS + nmx + c]

    def unpick(self, picked):
        """a gem gone: its four cells cleared on the screen in front and in the
        one behind, where they are on them"""
        if self.screens is None:
            return
        c0, r0 = picked
        for which, (mx, my) in ((self.front, (self.mx, self.my)),
                                (self.front ^ 1, (self.mx + self.cdx, self.my + self.cdy))):
            for dr in (0, 1):
                for dc in (0, 1):
                    c, r = c0 + dc - mx, r0 + dr - my
                    if 0 <= c < 40 and 0 <= r < 19:
                        self.screens[which][40 * r + c] = SP

    def sort_and_choose(self, objy):
        """chapter 29's insertion sort of the order kept from the pass before,
        and the choice from the top: the objects that get a sprite"""
        order = self.order
        for x in range(1, len(order)):
            key = order[x]
            i = x
            while i > 0 and objy[order[i - 1]] > objy[key]:
                order[i] = order[i - 1]
                i -= 1
            order[i] = key
        chosen = []
        for ob in order:
            y = objy[ob]
            if y == 255:
                break
            if len(chosen) < SLOTS:
                chosen.append(ob)
                continue
            above = objy[chosen[-SLOTS]] + GAP      # its sprite free this far down
            if above < 256 and above <= y:
                chosen.append(ob)
        return chosen

    def player_sprite(self, ax, ay):
        return self.px - ax + SX_OFF, self.py - ay + SY_OFF, self.shape()

    def main_pass(self, joy):
        """one pass of the main program, after the frame's interrupt"""
        self.passes += 1
        ax, ay = self.camx() + self.pdx, self.camy() + self.pdy
        hurt = 0
        if self.player:
            hurt, picked = self.step_player(joy)
            if picked:
                self.unpick(picked)
            self.wdx, self.wdy = self.plan_camera(ax, ay)
        self.step_enemies()
        objs = self.objects(ax, ay)
        if not self.player or not self.scoring:
            hit = 0
        elif self.variant == "pixels":
            m = self.passes                 # the build of pass m - 2, as the chip drew it
            hit = touching(*self.history[m - 3]) if m >= 3 else 0
        else:
            hit = self.hits()
            if hit:                         # an enemy that near is always drawn
                assert any(objs[i] and -15 <= self.enemy_xy(e)[0] - self.px <= 15
                           for i, e in enumerate(self.en))
        if self.scoring:
            self.energy = max(0, self.energy - hurt - hit)
        objy = [o[0] if o else 255 for o in objs]
        chosen = self.sort_and_choose(objy) if self.n else []
        self.history.append((self.player_sprite(ax, ay),
                             [(ob, objs[ob][1], objs[ob][0], FIRST_BLOCK + ob % 4)
                              for ob in chosen]))
        return dict(ax=ax, ay=ay, hit=hit, hurt=hurt if self.scoring else 0,
                    nacc=len(chosen), drawn=sum(1 for o in objs if o),
                    chosen=list(chosen), order=list(self.order))


def demo(n=16, variant="game", passes=260, tape=TAPE, player=True, scoring=True):
    """the state after each pass, the first pass being pass 1"""
    g = Game(n, variant, player, scoring)
    if variant == "sink":
        g.fill_screens()
    joys = tape_inputs(tape, passes + 1)
    out = []
    for k in range(passes):
        if k:
            g.frame_interrupt()
        info = g.main_pass(joys[k])
        out.append(dict(ep=[e[4] for e in g.en], ed=[e[5] for e in g.en], map=bytes(g.map),
                        px=g.px, py=g.py, face=g.face, climb=g.climb, energy=g.energy,
                        score=g.score, gems=g.gems, mx=g.mx, my=g.my, xs=g.xs, ys=g.ys,
                        pdx=g.pdx, pdy=g.pdy, wdx=g.wdx, wdy=g.wdy, **info,
                        en=[tuple(e[4:]) for e in g.en], shape=g.shape()))
    return out


if __name__ == "__main__":
    for k, s in enumerate(demo()):
        if k % 10 == 0:
            print(k + 1, s["px"], s["py"], "cam", 8 * s["mx"] + 7 - s["xs"],
                  8 * s["my"] + 7 - s["ys"], "e", s["energy"], "sc", s["score"],
                  "hit", s["hit"], s["hurt"])
