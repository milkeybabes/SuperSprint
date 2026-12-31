"""$B1CA crash, $B574 explosion and $B62A helicopter, in 1/64 pixels."""

from dataclasses import dataclass
from struct import unpack_from
from hazards import sprite

DIRECTION = ("Up", "Down", "Left", "Right")
PENS = {
    1: "#121c2c",
    2: "#622829",
    4: "#c5351a",
    5: "#ed5b24",
    6: "#253146",
    7: "#ff8130",
    8: "#596c7c",
    9: "#90a3ae",
    11: "#ffb448",
    12: "#c8dddd",
    13: "#f6ffff",
    15: "#fff6ba",
}


class RescueTables:
    def __init__(self, fixed, pair, chips):
        self.velocity = list(
            zip(unpack_from("<4h", fixed, 0x7852), unpack_from("<4h", fixed, 0x7862))
        )
        self.rotor = unpack_from("<4H", pair, 0xB32A)
        self.art = {}
        for base in self.rotor:
            for j in range(4):
                ref = base + 2 * j
                self.art[ref] = sprite(chips, pair, ref)
            assert unpack_from("<H", pair, 0x6008 + base)[0] == 0x8000 | base
        for ref in range(0x5332, 0x5382, 2):
            self.art[ref] = sprite(chips, pair, ref)


def approach(x, y):
    # $B370 uses signed BLE, then $B37C and $B38E use unsigned BCC.
    x, y = x & 0xFFFF, y & 0xFFFF
    if 0x5800 < x < 0x8000:
        return 3
    if x < 0x2800:
        return 2
    return int(y < 0x5000)


def screen(x, y):
    # Extend the hardware coordinates across the nearest screen edge.
    return ((x + 0x4000) % 65536 - 0x4000) // 64, 512 - (
        (y + 0x1000) % 65536 - 0x1000
    ) // 64


@dataclass
class Rescue:
    start: int
    reason: str
    origin: tuple
    target: tuple
    direction: int
    hx: int
    hy: int
    cx: int
    cy: int
    heading: int
    mask: int
    relative: int
    rotor: int = -1
    blast: int = 0
    released: int | None = None
    retired: int | None = None

    @property
    def carried(self):
        return self.released is None

    @property
    def phase(self):
        if self.retired is not None:
            return "Complete"
        return "Carried" if self.carried else "Fly-out"

    @property
    def destination(self):
        x, y = screen(*self.target)
        return x + 16, y - 16

    def objects(self, table):
        if self.blast < 40:
            x, y = self.origin
            # $B5BC corrects the narrower smoke artwork once at count 13.
            yield (0x5332 + 2 * self.blast, x - 16 * (self.blast < 13), y)
        if self.retired is None:
            yield (
                table.rotor[self.direction] + 2 * (max(self.rotor, 0) % 4),
                *screen(self.hx, self.hy),
            )

    def crossed(self):
        # $F8A4 dispatch. Test the car origin, not the rotor centre.
        x, y = self.target
        return (self.cy > y, self.cy < y, self.cx < x, self.cx > x)[self.direction]

    def advance(self, b, c, tick):
        # The smoke and rotor have independent scheduling selectors.
        if self.blast < 40 and tick % 4 == c.car:
            self.blast += 1
        if self.retired is not None:
            return
        dx, dy = b.rescue.velocity[self.direction]
        selected = tick % 2 == (23 + c.car) % 2
        if selected:
            self.rotor += 1
            if self.carried and self.crossed():
                self.released = tick
                self.hand_back(c)
            if self.rotor > 100:
                self.retired = tick
                return
        self.hx += dx
        self.hy += dy
        if self.carried:
            self.cx += dx
            self.cy += dy
            c.x, c.y = self.cx, self.cy

    def hand_back(self, c):
        # $B6CE writes the projected position. The carried sprite already
        # crossed the target. Retain its actual position for integration.
        c.x, c.y = self.cx, self.cy
        c.heading = c.drawn_heading = self.heading
        c.speed = 0
        c.hit.freeze = False
        c.hit.last = "Released"
        c.hit.mask = c.hit.response = c.hit.close = 0
        c.hit.clear_pair()
        if c.player:
            c.player.angle = c.heading << 8
            c.player.spin = False


def begin(b, slot, c, cars, tick, reason):
    """$B1CA. Create two motion objects and suspend the car's controller."""
    h = c.hit
    x, y = c.x, c.y
    d = approach(x, y)
    forced = reason != "Wall" or c.ramp and slot in b.ramps.return_xy
    tx, ty = b.ramps.return_xy[slot] if forced else h.safe[:2]
    # $D27A and $B486 sample the saved origin, before adding sprite offsets.
    i = (63 - (ty >> 9)) * 64 + (tx >> 9)
    guide = b.tracks[slot]["field"][3072 + i]
    heading = guide & 31
    if d < 2:
        hx, hy = tx - 0x380, (-0x800 if d == 0 else 0x7000) + 0x2000
        cx, cy = tx, hy + 0x180
    else:
        hx, hy = 0x8800 if d == 2 else -0x800, ty - 0x180
        cx, cy = hx + 0x540, ty
    c.rescue = Rescue(
        tick,
        reason,
        screen(x, y),
        (tx, ty),
        d,
        hx,
        hy,
        cx,
        cy,
        heading,
        h.mask,
        h.relative,
    )
    for other in cars:
        other.flight.sparks.clear()
        if other.hit.partner == (1 << c.car):
            other.hit.clear_pair()
    c.trail.clear()
    c.held = c.spin_path = None
    c.route = 1 if forced and slot == 7 else h.safe[4] if not forced else 0
    c.zone = 0
    c.ramp = False
    c.speed = c.style = c.drawn_style = 0
    c.x, c.y = cx, cy
    c.heading = c.drawn_heading = heading
    c.cell, c.guide = i, guide
    if c.player:
        c.player.angle = heading << 8
        c.player.spin = False
        c.player.change = 0
    f = c.flight
    f.cap = None
    f.component = f.vx = f.vy = f.count = 0
    h.crashes += 1
    h.last = reason + " / helicopter"
    h.mask = h.response = h.age = h.delay = h.distance = h.close = 0
    h.triple = False
    h.probes = ()
    h.clear_pair()
    h.freeze = True
    h.safe = (tx, ty, heading, None, c.route, 0, False)
    if forced:
        h.recent = h.safe
