"""Super Sprint moving-object hazards, fixed ROM and banks 4 and 9."""

from dataclasses import dataclass, field
from collections import deque
import struct

OIL, WIND, WATER = range(3)
NAMES = ("Oil", "Tornado", "Water")
FRAMES = (
    (0x54D8, 0x54DA, 0x54DC, 0x54DE),
    (0x54E6, 0x54E8, 0x54EA, 0x54EC),
    (0x55F0,),
    (0x54FA,),
)


def signed(n):
    return ((n + 32768) & 65535) - 32768


def sprite(chips, pair, ref):
    """$A57C. A shared vertical offset or a signed offset per strip."""
    address = struct.unpack_from("<H", pair, ref + 0x6000)[0]
    i = address + 0x6000
    x, high, y = struct.unpack_from("<BBb", pair, i)
    assert not high
    shared = x & 128
    x &= 127
    i += 3 if shared else 2
    pixels = []
    while True:
        if not shared:
            y = struct.unpack_from("<b",pair,i)[0]
            i += 1
        desc = struct.unpack_from("<H", pair, i)[0]
        i += 2
        tile = desc & 2047
        height = 16 * (1 + ((desc >> 11) & 7))
        for j in range(height * 16):
            code = tile + j // 256
            low, upper = ((113, 117), (112, 116), (110, 115), (109, 114))[code // 512]
            offset = 64 * (code % 512) + (j % 256) // 4
            a, b = chips[low][offset], chips[upper][offset]
            s = 3 - j % 4
            pen = (
                (a >> s & 1)
                + 2 * (a >> (s + 4) & 1)
                + 4 * (b >> s & 1)
                + 8 * (b >> (s + 4) & 1)
            )
            if pen:
                col = 15 - j % 16 if desc & 0x4000 else j % 16
                pixels.append((x + col, j // 16 - height - y, pen))
        if desc & 0x8000:
            return pixels
        x += 16


class Tables:
    def __init__(self, fixed, pair, chips):
        self.dip = list(fixed[0x765A:0x765E])
        self.thresholds = [list(fixed[p : p + 4]) for p in (0x765E, 0x7662, 0x7666)]

        def sites(x, y, count):
            return [
                [
                    (pair[x + j] << 8, (pair[y + j] << 8) + 0x2000)
                    for j in range(course * count, (course + 1) * count)
                ]
                for course in range(8)
            ]

        from cones import ConeTables
        self.cones = ConeTables(fixed, pair, chips)
        self.oil = sites(0x4B48, 0x4B88, 8)
        self.water = sites(0x4C08, 0x4C28, 4)
        self.art = [[sprite(chips, pair, ref) for ref in group] for group in FRAMES]


@dataclass
class Tornado:
    x: int = 0
    y: int = 0x5000
    vx: int = 32
    vy: int = 0
    count: int = 0
    frame: int = 0
    rolls: tuple = ()
    trail: deque = field(default_factory=lambda: deque(maxlen=720))

    def move(self, phase, draw):
        # $E67C tests for six set low bits, then clears the counter.
        self.count += 1
        if self.count == 63:
            self.rolls = draw(), draw()
            self.vx = max(-40, min(40, self.vx + 2 * self.rolls[0] - 16))
            self.vy = max(-40, min(40, self.vy + 2 * self.rolls[1] - 14))
            self.count = 0
        # $E6D0 selects one unsigned test per pass. Keep even the empty
        # interval at $E6D4 as encoded in this revision.
        if phase == 0 and 0xF618 < self.x < 0x9C40:
            self.vx -= 8
        elif phase == 1 and 0xF618 < self.x < 0xFA00:
            self.vx += 8
        elif phase == 2 and 0x7FC0 < self.y < 0x9C40:
            self.vy -= 8
        elif phase == 3 and 0x1388 < self.y < 0x1770:
            self.vy += 8
        self.trail.append((self.x, self.y))
        self.x = (self.x + self.vx) & 65535
        self.y = (self.y + self.vy) & 65535


def test_box(kind, pos):
    # $DDCA subtracts car coordinates and both offsets before taking ABS.
    x, y = pos
    if kind == OIL:
        x -= 0x1A0
        y -= 0x268
    return x, y, 0x384 if kind == WATER else 0x2BC


def inside(kind, pos, car):
    x, y, r = test_box(kind, pos)
    return abs(signed(x - car.x)) < r and abs(signed(y - car.y)) < r


def spinning(car):
    return car.player.spin if car.player else car.spin_path is not None


def start_spin(car):
    # $E282 rotates the nose one step ahead of the integer travel heading.
    if car.player:
        heading = car.player.angle >> 8
        car.player.spin = True
    else:
        heading = car.heading
        car.spin_path = heading
    car.heading = (heading + 1) & 31


class Hazards:
    def __init__(self, b, slot, selector, stage=5, column=1):
        self.table = b.hazards
        self.selector = selector
        self.sequence = b.performance.sequence
        self.stage, self.column = stage, column
        self.course = b.tracks[slot]["index"]
        self.wind = Tornado()
        self.latch = [False] * 4
        self.events = deque(maxlen=12)
        self.phase = 0
        self.last = None
        self.obstacle_flag = self.draw() & 1  # $9F2E, used by other obstacles
        self.cones = self.table.cones.place(self.course, column, stage, self.obstacle_flag)
        self.cone_phase = 0
        self.cone_hit = None
        self.oil_site = self.draw() & 7  # $9CA4 even below the threshold
        self.oil_frame = self.draw() & 3 if self.enabled(OIL) else 0
        self.water_site = (
            self.draw() & 3 if self.enabled(WATER) and not selector.clock & 1 else None
        )

    def enabled(self, kind):
        return self.stage >= self.table.thresholds[kind][self.column]

    def draw(self):
        return self.selector.draw(self.sequence)[3]

    def objects(self):
        if self.enabled(OIL):
            yield OIL, self.table.oil[self.course][self.oil_site], self.oil_frame
        if self.enabled(WIND):
            yield WIND, (self.wind.x, self.wind.y), self.wind.frame
        if self.water_site is not None:
            yield WATER, self.table.water[self.course][self.water_site], 0

    def contact(self, k, pos, c, tick):
        if k == WATER:
            if not inside(k, pos, c):
                self.latch[c.car] = False
                return
            if self.latch[c.car]:
                return
            self.latch[c.car] = True
            before = c.speed
            c.speed >>= 1
            result = f"{before/256:.2f} to {c.speed/256:.2f}"
        else:
            if spinning(c) or (k == WIND and not c.player) or not inside(k, pos, c):
                return
            start_spin(c)
            result = "Spin"
        self.events.append((tick, c.car, k, result))

    def step(self, cars, tick, *, foreground=True):
        self.cone_hit = None
        if foreground:
            self.cone_phase = (self.cone_phase + 1) & 3  # 84C6, car at 04F5
        for cone in self.cones:
            cone.animate(tick)
            if foreground and cone.contact(cars[self.cone_phase]):
                self.cone_hit = self.cone_phase

        self.phase = tick & 3
        c = cars[self.phase]
        self.last = c.x, c.y
        if tick & 3 == 2 and self.enabled(WIND):
            self.wind.frame = (self.wind.frame + 1) % 4
        for kind, pos, _ in self.objects():
            if kind == WIND:
                if c.route == 2:  # $E674 bypasses the entire moving-object pass
                    continue
                self.wind.move(self.phase, self.draw)
            if not c.carried:
                self.contact(kind, pos, c, tick)
