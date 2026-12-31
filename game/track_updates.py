"""Per-race working words. The course ROM and the F2 study stay untouched."""

from dataclasses import dataclass, field

SPANNER = 0x64


def addresses(site):
    """$DE30. Return bank and both CPU addresses, in screen order."""
    x, y = site
    left = 0x2080 + 256 * y + 2 * x
    return (
        0x6000 if left >= 0x4000 else 0x4000,
        0x2000 + (left & 0x1FFF),
        0x2002 + (left & 0x1FFF),
    )


@dataclass
class Selector:
    cursor: int = 0
    clock: int = 0

    def draw(self, table):
        # $BE12 increments before reading. The limit is inclusive.
        self.cursor = (self.cursor + 1) % 17
        value = table[self.cursor]
        roll = (value + self.clock) & 15
        return self.cursor, value, self.clock, roll, roll & 7


@dataclass
class Updates:
    selector: Selector = field(default_factory=Selector)
    words: dict = field(default_factory=dict)
    state: str = "Waiting"
    site: int | None = None
    position: tuple | None = None
    trace: tuple | None = None
    winner: int | None = None
    probe: int | None = None
    flash: int = 0
    held: list = field(default_factory=lambda: [0] * 4)
    practice: bool = False
    lap_checked: int = 1
    seeking: bool = False
    reference: int | None = None
    pickups: int = 0
    hazards: object = None
    gates: object = None
    demo_age: int = 0

    def arm(self, b, slot, forced=None):
        if self.state != "Waiting":
            return
        if forced is None:
            self.trace = self.selector.draw(b.performance.sequence)
            self.site = self.trace[-1]
        else:
            self.site = forced
            self.practice = True
        index = b.tracks[slot]["index"]
        self.position = b.performance.places[index][self.site]
        self.state = "Queued"

    def write(self, value):
        x, y = self.position
        i = 64 * y + x
        self.words[i] = self.words[i + 1] = value

    def read(self, i, base, car, probe):
        if self.gates:
            base = self.gates.words.get(i, base)
        value = self.words.get(i, base)
        if value != SPANNER or i not in self.words:
            return value
        # $D2F4 runs before shape selection. Clear both even on one probe hit.
        self.winner = car
        self.probe = probe
        self.write(0)
        self.state = "Contact"
        self.flash = 16
        return 0

    @staticmethod
    def foreground_due(age):
        # One extra display interval after 256 scoreboard phases.
        # Driving runs in the IRQ even when foreground work is pending.
        return age == 0 or age % 257 != 0

    def begin(self, player, tick, cars=None, *, foreground=True):
        if self.gates and self.foreground_due(self.demo_age):
            self.gates.step(tick, foreground=foreground)
        # Approximate the slot of $DFF2 with the viewer's round-robin car clock.
        if self.flash and tick % 4 == 3:
            self.flash -= 1
        if self.state == "Contact" and tick % 4 == self.winner:
            car = self.winner
            recipient = cars[car].player if cars else player if car == 0 else None
            self.held[car] = min(
                7, (recipient.spanners if recipient else self.held[car]) + 1
            )
            if recipient:
                recipient.spanners = self.held[car]
                recipient.earned = (recipient.earned + 1) & 255
            self.pickups += 1
            self.state = "Collected"
        if self.state == "Queued":
            self.write(SPANNER)
            self.state = "Live"

    def finish_demo(self, b, slot, cars):
        # 9BD2 starts the demonstration at two. The transition to three
        # raises request 2 at 5C34, even when no players have joined.
        if self.state != "Waiting" or max(c.laps for c in cars) < 3:
            return
        # D984 defaults to Blue. With all four drivers computer controlled,
        # D998 finds no human to replace that selection. DF96 counts three
        # computer stations and skips the one-player BE12 random draw.
        self.reference = 0
        checkpoints = b.sound_map[0x7B56:0x7B5E]
        expected = cars[self.reference].expected
        if expected in checkpoints:
            self.site = checkpoints.index(expected)
            self.position = b.performance.places[b.tracks[slot]["index"]][self.site]
            self.state = "Queued"

    def finish(self, b, slot, cars):
        # 5BD8 and 5C1C trigger only once each. A live item blocks the next.
        humans = [c for c in cars[:3] if c.player]
        lap = max(c.laps for c in cars)
        if len(humans) < 2:
            if self.state == "Waiting" and lap >= 2:
                self.arm(b, slot)
        else:
            if lap > self.lap_checked and lap in (2, 3):
                self.lap_checked = lap
                if self.state in ("Waiting", "Collected"):
                    self.state = "Waiting"
                    self.seeking = True
            if self.seeking:
                # D97C keeps the first seat on equal totals. DFCE scans FB56.
                ref = min(humans, key=lambda c: c.player.earned)
                self.reference = ref.car
                gates = b.sound_map[0x7B56:0x7B5E]
                if ref.expected in gates:
                    self.arm(b, slot, gates.index(ref.expected))
                    self.practice = False
                    self.seeking = False
        self.selector.clock = (self.selector.clock + 1) & 255
