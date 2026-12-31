"""Moving track objects. Addresses in comments are T-11 CPU addresses."""

from dataclasses import dataclass
from struct import unpack_from
from hazards import sprite

# Diagnostic colours keyed by motion-object pen.
PENS = {
    1: "#182131",
    3: "#301e28",
    5: "#c95337",
    6: "#ffbd55",
    7: "#ffdf87",
    8: "#925044",
    9: "#df722f",
    11: "#f59348",
    12: "#ffecae",
    15: "#fff5d4",
}


def cell(address, second):
    row, byte = divmod(address - 0x2080, 256)
    return (row + 32 * second) * 64 + byte // 2


class Tables:
    def __init__(self, rom, pair, chips):
        self.rom, self.pair = rom, pair
        # Sliding doors use the unpatched fourth motion-object group.
        # The sprite decoder puts the first ROM's pair of bits at the low end.
        from palette import colour
        words = unpack_from("<16H", pair, 0x4528)
        self.door_pens = [tuple(colour(words[(k >> 2) | ((k & 3) << 2)]))
                          for k in range(16)]
        self.art = {
            ref: sprite(chips, pair, ref)
            for base, count in [(0x53DA, 14), (0x55E0, 8)]
            for ref in range(base, base + 2 * count, 2)
        }

    def word(self, address):
        return unpack_from("<H", self.rom, address - 0x8000)[0]

    def posts_enabled(self, h):
        if h is None:
            return False
        a, b, c = (self.rom[p + h.column] for p in (0x766A, 0x766E, 0x7672))
        return a <= h.stage < b or b <= h.stage < c and h.obstacle_flag or h.stage >= c


@dataclass
class Object:
    n: int
    x: int
    y: int
    cells: list
    limit: int
    codes: tuple
    ref: int
    timer: int = 0
    count: int = 0
    base: int = 0
    closing: bool = True
    state: int = 3

    def animate(self, base):
        # $A104 / $9F72. Selecting a new strip installs its first pose.
        self.count = self.count + 1 if self.base == base else 0
        self.base = base
        self.ref = base + 2 * self.count

    @property
    def open(self):
        return not self.closing and self.count == 6

    @property
    def label(self):
        if len(self.cells) == 1:
            return ("Rising", "Up", "Lowering", "Down")[self.state]
        if self.count == 6:
            return "Closed" if self.closing else "Open"
        return "Closing" if self.closing else "Opening"


# Next checkpoint -> (object index, computer increment, player increment).
ROUTES = {
    3: {3: (0, 3, 3), 7: (1, 2, 2), 10: (2, 3, 3)},
    4: {3: (0, 3, 3)},
    7: {10: (0, 2, 3)},
}


class Gates:
    def __init__(self, b, slot, h=None):
        self.slot = slot
        self.t = t = b.gate_tables
        self.field = b.tracks[slot]["field"]
        self.words = {}
        self.directions = None
        self.busy = 0
        self.last = {}
        self.doors = []
        self.posts = []
        # $9C24. Placement uses the slot, unlike the smaller objects.
        for n in range(len(ROUTES.get(slot, {}))):
            k = {4: 3, 7: 4}.get(slot, n)
            x = t.word(0xF6DE if slot == 7 else 0xF6D2 + 2 * n) // 64 + 48 * (slot == 4)
            y = 384 - t.word(0xF6E0 if slot == 7 else 0xF6D8 + 2 * n) // 64
            rows = [cell(t.word(p + 2 * k), n == 2) for p in (0xF872, 0xF87C)]
            self.doors.append(
                Object(
                    n,
                    x,
                    y,
                    [i + j for i in rows for j in range(6)],
                    t.word(0xF896 + 2 * n),
                    (t.rom[0x7886 + n], t.rom[0x788A + n]),
                    0x53DA,
                )
            )
        if t.posts_enabled(h):
            c = b.tracks[slot]["index"]
            for n in range(3):
                x = t.pair[0x51A8 + 3 * c + n] * 4
                y = 384 - t.pair[0x51C0 + 3 * c + n] * 4
                i = cell(t.word(0xFB66 + 8 * c + 2 * n), c in (4, 6))
                self.posts.append(
                    Object(n, x, y, [i], 32 * (n + 1), (t.rom[0x7B5E + c],), 0x55E0)
                )

    def values(self, d):
        return [self.words.get(i, self.field[i]) for i in d.cells]

    def bind_directions(self, directions):
        # 8944 clears timers. Only a cabinet boot reseeds 0E62.
        self.directions = directions
        for door in self.doors:
            door.closing = directions[door.n]

    def slide(self, d):
        # $B8AE. While another gate moves, the timer keeps counting.
        d.timer += 1
        if d.timer > d.limit and not self.busy:
            d.timer = d.count = 0
            d.closing = not d.closing
            if self.directions is not None:
                self.directions[d.n] = d.closing
            self.busy = d.n + 2
        if d.count >= 6:
            if self.busy == d.n + 2:
                self.busy = 0
            return
        phase = d.count if d.closing else 6 - d.count
        offset = self.t.word(0xF8B2 + 2 * phase)
        if offset == 0xB2:
            return
        j = {0: 0, 0x30: 1, 0x68: 2}[offset]
        for row, code in enumerate(d.codes):
            for col in (j, 5 - j):
                self.words[d.cells[row * 6 + col]] = code if d.closing else 0

    def step(self, tick, *, foreground=True):
        if foreground:
            self.advance_timers()
        self.animate(tick)

    def advance_timers(self):
        for d in self.doors:
            self.slide(d)
        # $E51E. A raised post may descend while others wait.
        for p in self.posts:
            if p.state in (1, 3):
                p.timer += 1
                if p.timer > p.limit and (
                    p.state == 1 or all(o.state >= 2 for o in self.posts)
                ):
                    p.state = (p.state + 1) & 3

    def animate(self, tick):
        # A962 dispatches BA14 even when C382 holds up B8AE.
        for d in self.doors:
            if tick & 7 == d.n and d.count < 6:
                d.animate(0x53DA if d.closing else 0x53E8)
        # $E444 / $E422. Commit the single terrain word on completion.
        for p in self.posts:
            if p.state in (0, 2) and tick & (7 if p.state == 0 else 3) == p.n:
                p.animate(0x55E0 if p.state == 0 else 0x55E8)
                if p.count > 2:
                    p.state += 1
                    p.count = p.timer = 0
                    self.words[p.cells[0]] = p.codes[0] if p.state == 1 else 0

    def checkpoint(self, car, tick):
        # Bank $0C, $5C98 / $5DF6. Called AFTER normal_checkpoint.
        g = car.expected
        route = ROUTES.get(self.slot, {}).get(g)
        if not route:
            if not car.player:
                car.gate(self.slot)
            return
        n, ai, human = route
        d = self.doors[n]
        if car.player:
            skip = human
        elif d.open:
            skip = ai
            car.held = None
        else:
            skip = 0
            car.gate(self.slot)
        car.expected += skip
        car.progress += skip
        self.last[car.car] = (tick, n, g, car.expected, d.label)
