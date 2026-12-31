"""T-11 wall and pair response for the four active computer cars."""

from dataclasses import dataclass
from itertools import combinations
import struct


def shape_of(raw):
    return 16 if raw == 0x33 else raw & 15


def solid(shape, x, y):
    """$D33A, X right and Y up. Each argument is the local pixel 0..7."""
    right = x >= 4
    top = y >= 4
    return (
        False,
        True,
        not right and top,
        right and not top,
        not right,
        right,
        right and top,
        not right and not top,
        top,
        not top,
        not right or top,
        right or not top,
        not right or not top,
        right or top,
        True,
        True,
        True,
    )[shape]


def quarter_masks():
    # One bit per quadrant in display order TL, TR, BL, BR.
    return [
        sum(
            1 << j
            for j, (x, y) in enumerate(((0, 7), (7, 7), (0, 0), (7, 0)))
            if solid(s, x, y)
        )
        for s in range(17)
    ]


class Tables:
    def __init__(self, fixed, pair):
        self.fall = struct.unpack_from("<32h", fixed, 0x7B14)
        self.landing = struct.unpack_from("<2H", fixed, 0x788E)
        self.ramp = fixed[0x7A82:0x7A86]
        self.duration = fixed[0x79AE:0x79CE]
        self.angle = fixed[0x79DE:0x7A1E]
        self.push_x = struct.unpack_from("<17h", pair, 0x7100)
        self.push_y = struct.unpack_from("<17h", pair, 0x7122)
        self.axis = pair[0x7144:0x7155]
        self.bounce = pair[0x7156:0x7178]
        self.turn = pair[0x7178:0x719A]
        self.reverse = struct.unpack_from("<17H", pair, 0xE000)
        self.turn_ticks = pair[0xE024:0xE035]


@dataclass
class Contact:
    fall_time: int = 0
    mask: int = 0
    probes: tuple = ()
    triple: bool = False
    response: int = 0
    relative: int = 0
    age: int = 0
    delay: int = 0
    partner: int = 0
    partner_age: int = 0
    slide: int | None = None
    slide_age: int = 0
    close: int = 0
    freeze: bool = False
    walls: int = 0
    bumps: int = 0
    crashes: int = 0
    last: str = "Clear"
    safe: tuple = ()
    recent: tuple = ()
    distance: int = 0

    def clear_pair(self):
        self.partner = self.partner_age = self.slide_age = 0
        self.slide = None


def probe_wall(b, slot, c, x, y, updates=None):
    """$D2B6 and $D444. Read the course with any live terrain edits."""
    t = b.tracks[slot]
    results = []
    mask = 0
    offsets = b.probes[c.heading]
    for n in range(3):
        px = x + offsets[2 * n]
        py = y + offsets[2 * n + 1]
        col, row = px >> 9, 63 - (py >> 9)
        raw = t["field"][row * 64 + col] if 0 <= col < 64 and 0 <= row < 48 else 1
        if updates and 0 <= col < 64 and 0 <= row < 48:
            raw = updates.read(row * 64 + col, raw, c.car, n)
        shape = shape_of(raw)
        hit = solid(shape, (px >> 6) & 7, (py >> 6) & 7)
        ignored = (
            c.ramp
            and shape in b.contact.ramp
            or c.route == 3
            or c.route in (1, 2)
            and shape in t["filters"][c.route - 1]
        )
        if hit and not ignored:
            mask |= 1 << n
        results.append((px // 64, 511 - py // 64, shape, hit, ignored))
    c.hit.probes = tuple(results)
    c.hit.mask = mask
    return mask


def classify(t, mask, shape, heading, speed):
    """$72BA–$744A. Return response, relative angle, new speed and push."""
    angle = (heading - t.axis[shape]) & 31
    index = speed >> 8
    speed = (speed >> 2) * 2
    if mask == 4 and speed <= 0x800:
        return 0, angle, 0x800, 0, 0
    sign = 1 if angle <= 16 else -1
    if angle > 16:
        if 21 <= angle <= 27:
            kind = 4
        elif mask in (1, 5):
            kind = 2
        elif mask in (2, 6):
            kind = 3
        else:
            kind = 2 if angle < 24 else 3
    else:
        j = angle * 2
        if t.bounce[j] <= index <= t.bounce[j + 1]:
            kind = 4
        elif t.turn[j] <= index <= t.turn[j + 1]:
            kind = 5
        else:
            kind = 7
    return kind, angle, speed, sign * t.push_x[shape], sign * t.push_y[shape]


def edge_zone(b, c):
    """$D038. Both front offsets use the current origin rather than prediction."""
    f = b.tracks[7]["field"]
    for j in (0, 2):
        x, y = b.probes[c.heading][j : j + 2]
        col, row = (c.x + x) >> 9, 63 - ((c.y + y) >> 9)
        if 0 <= col < 64 and 0 <= row < 48 and f[3072 + row * 64 + col] >> 5 == 3:
            return True
    return False


def fall_step(b, c):
    """Slot 7, $DD14 and $DA3A. The retrieval itself is abbreviated."""
    h = c.hit
    c.zone = 4
    c.ramp = True
    h.fall_time = max(15, h.fall_time) + 1
    if h.fall_time > 31:
        h.fall_time = 0
        h.safe = (*b.contact.landing, c.heading, None, 1, 0, False)
        recover(c)
    else:
        c.y -= b.contact.fall[h.fall_time]


def start_wall(b, c):
    h = c.hit
    mask = h.mask
    if mask == 7:
        if h.triple:
            h.triple = False
            h.response = 7
            return
        h.triple = True
        mask = 5 if c.player and c.player.negative else 6
        h.mask = mask
    if not mask or h.response:
        return
    if c.cabinet_timing and c.player and c.player.spin:
        c.player.spin = False
        c.heading = c.player.angle >> 8
    h.walls += 1
    h.clear_pair()
    h.freeze = True
    shape = next(p[2] for p in h.probes if p[3] and not p[4])
    h.response, h.relative, c.speed, dx, dy = classify(
        b.contact, mask, shape, c.player.angle >> 8 if c.player else c.heading, c.speed
    )
    c.x += dx
    c.y += dy
    h.age = 0  # 408C..409E. B180 leaves the 0C86 counter intact.
    if not c.cabinet_timing:  # Keep the original isolated contact demonstration.
        h.delay = 0
    h.last = f"Wall {mask:03b} / {h.response}"
    if not h.response:
        h.freeze = False


def recover(c):
    # F2 fixed-map baseline only. Live practice enters recovery.begin.
    h = c.hit
    c.x, c.y, c.heading, c.held, c.route, c.zone, c.ramp = h.safe
    c.speed = 0
    if c.player:
        c.player.angle = c.heading << 8
        c.player.spin = False
    c.trail.clear()
    c.spin_path = None
    h.crashes += 1
    h.last = "Retrieval"
    h.mask = h.response = h.age = h.delay = h.distance = 0
    h.recent = h.safe
    h.clear_pair()
    h.freeze = True
    c.cell = max(0, min(47, c.position[1] // 8)) * 64 + max(
        0, min(63, c.position[0] // 8)
    )


def wall_motion(b, c):
    """Bank $0C $4036, $B180. Sprite heading and movement can differ."""
    h = c.hit
    k = h.response
    if k == 7:
        recover(c)
        return c.heading
    if k == 4:
        if h.age == 16:
            h.response = 0
            return c.heading
        h.age += 1
        c.speed = b.contact.reverse[h.age]
        return (c.heading + 16) & 31
    c.speed = max(c.speed, 0x800)
    steps = 5 if k in (2, 3) else b.contact.turn_ticks[h.relative]
    direction = -1 if k == 2 or k == 5 and h.relative < 6 else 1
    if h.age < steps:
        h.age += 1
        c.heading = (c.heading + direction) & 31
        return (c.heading + direction * (steps - h.age)) & 31
    if h.mask == 4:
        c.speed = 0x800
    else:
        h.delay += 1
        if h.delay > 1:
            h.response = 0
    return c.heading


def fold(angle):
    """$5382–$53C2. Distance to the nearest horizontal axis."""
    return min(angle % 16, 16 - angle % 16)


def travel_angle(car):
    """0D08 holds a full word even when the drone sprite faces heading zero."""
    return car.player.angle if car.player else (car.heading << 8) | car.angle_fraction


def pair(b, a, d):
    """$515E, arguments in increasing car order. Use positions integrated by the preceding step."""
    if a.carried or d.carried:
        return
    ha, hd = a.hit, d.hit
    if any(c.spin_path is not None or c.player and c.player.spin for c in (a, d)):
        return
    ah = a.player.angle >> 8 if a.player else a.heading
    dh = d.player.angle >> 8 if d.player else d.heading
    if (
        a.ramp
        or d.ramp
        or ha.response
        or hd.response
        or a.route != d.route
        or a.held is not None
        or d.held is not None
    ):
        return
    dx = abs(a.x + a.blocked_step[0] - d.x - d.blocked_step[0])
    dy = abs(a.y + a.blocked_step[1] - d.y - d.blocked_step[1])
    if max(dx, dy) < 0x1C0:
        ha.close |= 1 << d.car
        hd.close |= 1 << a.car
        ha.clear_pair()
        hd.clear_pair()
        if not (a.player or d.player):
            d.speed = a.speed >> 1
        ha.last = hd.last = "Close" if a.player or d.player else "Close / half"
        return "close"
    if max(dx, dy) >= 0x300:
        ha.close &= ~(1 << d.car)
        hd.close &= ~(1 << a.car)
        return
    if ha.close or hd.close:
        return
    if 7 < abs(ah - dh) < 25:
        for c in (a, d):
            if c.player:
                c.heading = ((c.player.angle >> 8) + 1) & 31
                c.player.spin = True
                c.hit.last = "Spin"
        return
    offset = b.contact.angle[(dx >> 7) + (dy >> 4)]
    u, v = (ah + offset) & 31, (dh + offset) & 31
    f, g = fold(u), fold(v)
    first = f > g if max(f, g) < 5 else f <= g
    loser, other = (a, d) if first else (d, a)
    h = loser.hit
    if h.partner:
        return
    # $541C. The chosen car loses one quarter and misses a movement update.
    loser.speed = 3 * (loser.speed >> 2)
    h.freeze = True
    other.hit.freeze = False
    h.partner = 1 << other.car
    h.bumps += 1
    h.last = "Bump / car " + str(other.car + 1)
    if abs(u - v) < 5:
        p = travel_angle(other)
        q = travel_angle(loser)
        other.hit.slide = q >> 8
        base = p
        if abs(p - q) > 0x1C0:
            if p > 0x400:
                q += 0x800
            else:
                p += 0x800
        adjusted = (base + (256 if p >= q else -256)) & 8191
        loser.heading = adjusted >> 8
        if loser.player:
            loser.player.angle = adjusted
        else:
            loser.angle_fraction = adjusted & 255
        other.speed = max(0x800, other.speed)
        loser.speed = max(0x800, loser.speed)
    return "bump"


def pair_pass(b, cars):
    # $5524. Order matters when a car participates twice.
    for a, d in combinations(cars, 2):
        pair(b, a, d)
    for c in cars:
        h = c.hit
        limit = b.contact.duration[c.speed >> 8]
        if h.slide is not None:
            h.slide_age += 1
            if h.slide_age >= limit:
                h.slide = None
                h.slide_age = 0
        if h.partner:
            h.partner_age += 1
            if h.partner_age >= limit:
                h.partner = h.partner_age = 0


def advance(b, slot, cars, tick, level, *, pair_mode="normal", demo_track=None):
    # $84DC. Use simulation ticks as the local equivalent of the start counter.
    owner = next((c.player for c in cars if c.player), None)
    if demo_track is not None:
        demo_track.demo_age += 1
        demo_track.begin(None, tick, cars)
    if owner:
        owner.track.begin(owner, tick, cars, foreground=pair_mode == "normal")
        from atlas import pace_mode

        pace = pace_mode(
            [0 if c.player else 5 for c in cars], [c.progress for c in cars]
        )
        for car in cars:
            car.pace = pace
    timed = cars[0].cabinet_timing
    if tick > 150 and not timed:
        pair_pass(b, cars)
    for c in cars:
        c.step(b, slot, tick, level, contacts=True, others=cars, updates=demo_track)
        c.refresh_pose(tick)
    # 51CA..5214 compare both projected positions after velocity is known.
    age = demo_track.demo_age if demo_track is not None else tick
    available = demo_track is None or demo_track.foreground_due(age)
    if timed and age > 150 and pair_mode == "normal" and available:
        pair_pass(b, cars)
    elif timed and age > 150 and pair_mode == "blue-yellow":
        # One Blue-Yellow test only. Do not advance the six-pair timers.
        pair(b, cars[0], cars[2])
    if owner:
        track = owner.track
        if track.hazards:
            track.hazards.step(cars, tick, foreground=pair_mode == "normal")
        track.finish(b, slot, cars)
    elif demo_track is not None:
        demo_track.finish_demo(b, slot, cars)
    for c in cars:
        for effect in c.flight.sparks:
            if effect.number % 2 == tick % 2:
                effect.frame += 1
        c.flight.sparks[:] = [s for s in c.flight.sparks if s.frame <= 18]
