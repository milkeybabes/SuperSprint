"""Super Sprint jump controller. Y increases upwards, 64 units per pixel."""

from dataclasses import dataclass, field
import struct


class RampTables:
    def __init__(self, fixed):
        self.slope = struct.unpack_from("<8h", fixed, 0x7AFC)
        self.art = fixed[0x7B0C:0x7B14]
        self.drop = struct.unpack_from("<32h", fixed, 0x7B14)
        self.return_xy = {
            1: (0x7000, 0x4800),
            6: struct.unpack_from("<2H", fixed, 0x7892),
            7: struct.unpack_from("<2H", fixed, 0x788E),
        }
        self.left = fixed[0x7A5E:0x7A7E]
        self.right = fixed[0x7A3E:0x7A5E]
        self.offsets = list(struct.iter_unpack("<hh", fixed[0x7A1E:0x7A3E]))


@dataclass
class Spark:
    number: int
    kind: int
    x: int
    y: int
    frame: int = 0


@dataclass
class Flight:
    travel: int = 0  # $0C4E
    count: int = 0  # $0CA2
    component: int = 0  # $0C0E before axis swap
    vx: int = 0  # $0CF8
    vy: int = 0
    correction: int = 0
    delta: int = 0
    peak: int = 0
    landings: int = 0
    spark_pairs: int = 0
    failures: int = 0
    event: str = ""
    last: str = "Approach"
    sparks: list = field(default_factory=list)
    cap: int | None = None  # optional experiment, never set in an ordinary race

    def movement(self, b, heading, speed, player=None, *, cabinet=True):
        # AD6E..AD76 swaps the two products before DC5E reads 0C0E.
        # Isolated atlas recordings retain their original pre-swap experiment.
        k = heading & 7
        index = k if cabinet and heading & 8 else 8 - k
        self.component = ((b.power(speed, player) >> 4) * b.sine[index]) >> 4
        self.vx, self.vy = b.vector(heading, speed, player=player)

    def landing(self, b, c, others):
        # $DAFA–$DC4C. Two temporary objects, one per front probe.
        self.landings += 1
        self.event = self.last = "Touchdown"
        used = {s.number for car in others for s in car.flight.sparks}
        if len(used) >= 2:
            return
        self.spark_pairs += 1  # $DC3C, reached only after the allocation check
        for n, table in enumerate((b.ramps.left, b.ramps.right)):
            kind = table[c.heading]
            ox, oy = b.ramps.offsets[kind]
            px, py = b.probes[c.heading][2 * n : 2 * n + 2]
            number = next(i for i in range(4, 8) if i not in used)
            used.add(number)
            self.sparks.append(
                Spark(number, kind, c.x + self.vx + px - ox, c.y + self.vy + py - oy)
            )

    def update(self, b, c, slot, zone, previous, others):
        """$DA98. Return True when $DA3A transfers control to $B1CA."""
        self.delta = 0
        self.event = ""
        if zone == 0:
            if previous:
                c.ramp = False
            return False
        if zone in (1, 7):
            if not c.ramp:
                self.correction = self.peak = 0
                self.event = self.last = "Entry"
            c.ramp = True
            self.count = 0
            if previous == 6:
                self.landing(b, c, others)
        if not c.ramp:
            return False
        self.travel += self.component
        if self.travel >= 0x400:
            self.travel = 0
            direction = 1 if self.vx < 0 else -1
            if zone > 4:
                direction = -direction
            if zone != 4:
                self.delta = direction * b.ramps.slope[zone]
        if 3 <= zone <= 5:
            self.count += 1
            self.peak = max(self.peak, self.count)
            if self.count > 31:
                self.failures += 1
                self.event = self.last = "Missed jump"
                self.count = 0
                c.ramp = False
                return True
            self.delta -= b.ramps.drop[self.count]
        c.y += self.delta
        self.correction += self.delta
        c.style = b.ramps.art[zone]
        return False


def return_to_track(b, c, slot):
    """$B2EC–$B356 and $B486. Skip the separate helicopter presentation."""
    from collision import recover

    x, y = b.ramps.return_xy[slot]
    cell = (63 - (y >> 9)) * 64 + (x >> 9)
    guide = b.tracks[slot]["field"][3072 + cell]
    c.hit.safe = (x, y, guide & 31, None, 1 if slot == 7 else 0, 0, False)
    recover(c)
    c.hit.freeze = False
    c.hit.probes = ()
    c.cell = cell
    c.guide = guide
    c.style = 0
    c.flight.component = c.flight.vx = c.flight.vy = 0
    c.flight.cap = None


def spark_records(chip):
    """$85DA and $A57C. Decode the landing objects from bank 4."""
    bank = bytearray(8192)
    bank[::2], bank[1::2] = chip[329][0x5000:0x6000], chip[325][0x5000:0x6000]

    def word(a):
        return struct.unpack_from("<H", bank, a - 0x4000)[0]

    frames = {}
    for kind in range(8):
        start = word(0x52F2 + kind * 2)
        for frame in range(19):
            pos = word(start + frame * 2) - 0x4000
            x = bank[pos] & 127
            y = struct.unpack_from("b", bank, pos + 2)[0]
            pos += 3
            strips = []
            while True:
                desc = struct.unpack_from("<H", bank, pos)[0]
                pos += 2
                tile = desc & 2047
                height = 1 + ((desc >> 11) & 7)
                assert tile < 1024
                lo, hi = (113, 117) if tile < 512 else (112, 116)
                data = []
                for j in range(256 * height):
                    offset = (tile % 512) * 64 + j // 4
                    a, d = chip[lo][offset], chip[hi][offset]
                    shift = 3 - j % 4
                    ink = (
                        (a >> shift & 1)
                        | ((a >> (shift + 4) & 1) << 1)
                        | ((d >> shift & 1) << 2)
                        | ((d >> (shift + 4) & 1) << 3)
                    )
                    if ink:
                        col = 15 - j % 16 if desc & 0x4000 else j % 16
                        data.append((x + col, j // 16 - 16 * height - y, ink))
                strips.extend(data)
                x += 16
                if desc & 0x8000:
                    break
            frames[kind, frame] = strips
    return frames
