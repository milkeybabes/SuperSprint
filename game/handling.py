"""Human path, $B054. State belongs to each car, ROM tables to the board."""

from dataclasses import dataclass, field
import struct
from track_updates import Updates
from gearbox import Gearbox


class Performance:
    def __init__(self, fixed, pair):
        # $821E. Increasing an upgrade switches a pointer, not a multiplier.
        def words(a, n):
            return struct.unpack_from("<" + str(n) + "H", fixed, a - 0x8000)

        self.sequence = list(fixed[0x78C6:0x78D7])
        self.xsites = list(pair[0x4AC8:0x4B08])
        self.ysites = list(pair[0x4B08:0x4B48])
        self.pedal = list(fixed[0x77FC:0x783C])
        self.velocity = [
            list(struct.unpack_from("<32H", pair, p)) for p in words(0xF56C, 6)
        ]
        # 82BE uses a word read at a byte-indexed address. T-11 aligns
        # the address down, then 82C8 retains only the shifted low byte.
        self.grip = [
            [pair[(p + i) & ~1] * 4 for i in range(32)] for p in words(0xF560, 6)
        ]
        self.thrust = [[x * 8 for x in pair[p : p + 32]] for p in words(0xF554, 6)]
        self.brake = [x * 4 for x in struct.unpack_from("<32h", pair, 0x4FA8)]
        self.costs = list(fixed[0x754C:0x7550])
        self.gates = list(fixed[0x7B56:0x7B5E])
        # $DEA2, $A750, $DE30. Two adjacent cells at the upper row of the object.
        self.places = [
            [
                (
                    pair[0x4AC8 + 8 * i + j] // 2,
                    63 - ((pair[0x4B08 + 8 * i + j] + 31) // 2) - 1,
                )
                for j in range(8)
            ]
            for i in range(8)
        ]


@dataclass
class Human:
    box: Gearbox = field(default_factory=Gearbox)
    angle: int = 0  # $0D08, eight fractional bits
    phase: int = 0  # $0D78
    old: int = 0  # $0D80
    negative: bool = False
    wheel: int = 0
    pedal: int = 0
    tune: list = field(default_factory=lambda: [0, 0, 0])
    motor_request: int | None = None
    tyre_request: int | None = None
    skid_request: bool = False
    spin: bool = False
    grip: int = 0
    accel_latch: bool = False  # $0BE6 bit 1, retained at equality
    change: int = 0
    spanners: int = 0
    earned: int = 0  # 01A0. Paying in the shop leaves this count intact.
    bonus: int = 0
    cost: int = 3
    track: Updates = field(default_factory=Updates)

    def purchase(self, choice):
        # $6ED6, $6F22. Option 3 converts each spent spanner into 50 stored units (500 display points).
        if self.spanners < self.cost or choice not in range(4):
            return False
        if choice < 3:
            if self.tune[choice] >= 5:
                return False
            self.tune[choice] += 1
        else:
            self.bonus += 50 * self.cost
        self.spanners -= self.cost
        return True

    def steer(self, c):
        """$AE0A. Signed spinner increment, residual phase and sign crossings."""
        delta = max(-2, min(2, self.wheel))
        if not delta:
            return
        if self.angle >> 8 == c.heading:
            self.negative = delta < 0
        self.phase += delta
        while self.phase < -4:
            c.heading = (c.heading - 1) & 31
            self.phase += 2
        while self.phase > 4:
            c.heading = (c.heading + 1) & 31
            self.phase -= 2
        if self.phase >= 2:
            self.phase -= 5
        if self.phase < -2:
            self.phase += 5
        if self.old < 0 <= self.phase and delta > 0:
            c.heading = (c.heading + 1) & 31
        elif self.old >= 0 > self.phase and delta < 0:
            c.heading = (c.heading - 1) & 31
        self.old = self.phase

    def accelerate(self, c, tables):
        """$AB94. Equality retains the fraction, releasing the pedal slows the car."""
        i = c.speed >> 8
        thrust, lift = self.box.values(tables, self.tune[2], i)
        if i < c.target:
            self.accel_latch = True
            self.change = thrust
        elif i > c.target:
            self.accel_latch = False
            self.change = lift
        else:
            self.change = 0
        c.speed = self.box.limit(c.speed, c.speed + self.change)

        self.motor_request = 1 if c.speed and self.accel_latch else 2

    def follow(self, c, tables):
        """$AF1E. Resolve the seam before applying the direction latch."""
        nose = c.heading
        travel = self.angle >> 8
        i = c.speed >> 8
        # 82BE uses a word read at a byte-indexed address. T-11 aligns
        # the address down, then 82C8 retains only the shifted low byte.
        self.grip = tables.grip[self.tune[1]][i] + (64 if i and c.style else 0)
        # $AF72 / $AFF2. Equality releases even at high speed.
        if nose == travel:
            self.tyre_request = 1
            self.skid_request = False
            return
        if i > 15:
            self.tyre_request = 0
            self.skid_request = True
        if abs(nose - travel) > 16:
            if nose > 16:
                travel += 32
            else:
                nose += 32
        if self.negative:
            if 0 < nose - travel < 9:
                self.negative = False
        elif 0 < travel - nose < 9:
            self.negative = True
        self.angle += -self.grip if self.negative else self.grip
        # $AFDA changes only the high byte, even on a step larger than 256.
        if self.angle >= 0x2000:
            self.angle &= 255
        elif self.angle < 0:
            self.angle = 0x1F00 | (self.angle & 255)

    def update(self, c, tables, tick, zone):
        # $B054 order. A forced slide inhibits steering but still allows throttle.
        blocked = c.route == 3 or c.ramp and 3 <= zone <= 5
        h = c.hit
        self.box.select(c.speed >> 8)
        c.target = self.box.target(tables.pedal[self.pedal])
        self.change = 0
        if not self.spin and not h.response:
            if not blocked:
                if not h.partner and h.slide is None:
                    self.steer(c)
                if tick % 4 == c.car:
                    self.accelerate(c, tables)
            self.follow(c, tables)

    def slip(self, c):
        return (((c.heading << 8) - self.angle + 4096) % 8192 - 4096) * 360 / 8192


def control(c, wheel, pedal):
    c.player.wheel = max(-2, min(2, int(wheel)))
    c.player.pedal = max(0, min(63, int(pedal)))


def exercise(tick):
    """Repeatable open-ground run. Same samples for both setups."""
    return (
        1 if 54 <= tick < 94 else -1 if 126 <= tick < 156 else 0,
        63 if tick < 148 else 0,
    )
