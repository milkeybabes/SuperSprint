"""T-11 requests on the simulation clock. All addresses here are CPU addresses."""

from collections import deque
from array import array
from music_driver import Driver
from music_opm import OPM
from pokey import Pair, START
from hazards import WATER


class Requests:
    def __init__(self):
        self.history = deque(maxlen=12)
        self.pending = deque(maxlen=512)
        self.tick = 0
        self.latest = {}

    def send(self, command, name):
        self.pending.append(command)
        # Keep long runs of identical throttle / skid writes out of the display.
        if command in (
            0x43,
            0x44,
            0x49,
            0x4A,
            0x4F,
            0x50,
            0x61,
            0x62,
            0x63,
            0x64,
            0x65,
            0x66,
        ):
            group = (command - 1) // 2
            if self.latest.get(group) == command:
                return
            self.latest[group] = command
        self.history.append((self.tick, command, name))


class Race(Requests):
    def __init__(self, b, level, index=0):
        super().__init__()
        self.index = index
        self.rom = b.sound_map
        self.engine = self.rom[0x751C]
        self.winner = None
        self.age = 0
        self.wall_counts = [0] * 4
        self.sparks = 0
        self.collected = 0
        self.rescues = {}
        # 04F4 already increments on the winning update. Two waits of five
        # and 101 tally steps precede the first wait at R2=0.
        self.fade_at = 179 + 5 + 5 + 101 + 1 + 160 - self.rom[0x7C00 + level]
        self.send(0x28, "Course selection")

    def results(self):
        self.tick += 1
        self.age += 1
        if self.age == self.fade_at:
            self.send(0x2B + 2 * self.index, "Results fade")
            self.index = (self.index + 1) % 8

    def step(self, cars, tick):
        self.tick = tick
        drivers = [c for c in cars if c.player]
        if not tick and getattr(self, "grid", True):
            self.send(0x29, "Leave selection")
            for c in drivers:
                self.send(self.rom[0x751C + 2 * c.car], "Engine on")
        for c in drivers:
            i = c.car
            human = c.player
            engine = self.rom[0x751C + 2 * i]
            if human.motor_request is not None:
                self.send(
                    engine + human.motor_request,
                    "Throttle" if human.motor_request == 1 else "Coasting",
                )
                human.motor_request = None
            if human.tyre_request is not None:
                self.send(
                    self.rom[0x7840 + i + 4 * human.tyre_request],
                    "Grip" if human.tyre_request else "Skid",
                )
                human.tyre_request = None
            if c.hit.walls != self.wall_counts[i]:
                self.wall_counts[i] = c.hit.walls
                self.send(engine + 3, "Wall contact")
        for car in cars:
            r = car.rescue
            if r is None:
                continue
            state = (r.start, r.released, r.retired)
            old = self.rescues.get(car.car)
            if state == old:
                continue
            self.rescues[car.car] = state
            if not old or old[0] != r.start:
                if car.player:
                    self.send(self.rom[0x751C + 2 * car.car] + 5, "Engine off")
                self.send(0x56, "Crash")
                self.send(0x54, "Rotor on")
            if r.released is not None and (not old or old[1] is None):
                self.send(0x57, "Release")
                if car.player:
                    self.send(self.rom[0x751C + 2 * car.car], "Engine back")
            if r.retired is not None:
                self.send(0x55, "Rotor fade")
        sparks = sum(x.flight.spark_pairs for x in cars)
        for _ in range(self.sparks, sparks):
            self.send(0x68, "Landing sparks")
        self.sparks = sparks
        # 8B44 precedes the 01B0 drain. A finish suppresses queued flags.
        for car in cars:
            if car.laps == 4:
                self.winner = car.car
                self.send(5, "Clear sound board")
                self.send(0x2A + 2 * self.index, "Finish music")
                return
        track = drivers[0].player.track
        flags = 0
        if track.pickups > self.collected or (
            not self.collected and track.state == "Collected"
        ):
            self.collected = max(1, track.pickups)
            flags |= 1
        if track.hazards:
            seat = track.hazards.cone_hit
            if seat is not None and cars[seat].player:
                flags |= int.from_bytes(self.rom[0x7BAC+2*seat:0x7BAE+2*seat], "little")
            for when, who, kind, _ in track.hazards.events:
                if when != tick:
                    continue
                if kind == WATER:
                    if cars[who].player:
                        flags |= int.from_bytes(
                            self.rom[0x7BA6 + 2 * who : 0x7BA8 + 2 * who], "little"
                        )
                else:
                    flags |= 4 << kind
        for bit, name in (
            (0, "Spanner"),
            (2, "Oil"),
            (3, "Tornado"),
            (8, "Water"),
            (9, "Water P2"),
            (10, "Water P3"),
            (11, "Cone"),
            (12, "Cone P2"),
            (13, "Cone P3"),
        ):
            if flags & (1 << bit):
                self.send(self.rom[0x7578 + bit], name)


class Mixer:
    """One FM allocator for all requests. Two POKEYs feed both outputs."""

    def __init__(self, tables, desktop=False):
        self.desktop = desktop
        self.engine_ids = {tables.rom[0x9B99 + cmd] for cmd in (0x42, 0x48, 0x4E)}
        self.tables = tables
        self.fm = Driver(tables.rom)
        self.opm = OPM()
        self.pair = Pair(tables)

    def send(self, n):
        if n == 5:
            self.pair = Pair(self.tables)
        if n in START or n in (0x62, 0x64, 0x66):
            self.pair.seq.send(n)
        else:
            self.fm.command(n)

    def render(self, blocks):
        samples = array("h")
        for _ in range(blocks):
            writes = self.fm.update()
            # The final entry owns the voice. A borrowed channel must switch
            # back to its ordinary mix as soon as the effect changes.
            engines = 0
            if self.desktop:
                for ch, owners in enumerate(self.fm.owners()):
                    if owners and owners[-1][0] in self.engine_ids:
                        engines |= 1 << ch
            stereo = self.opm.render(writes, engines=engines)
            mono = [0.0] * (len(stereo) // 2)
            self.pair.mix(mono, boost_skids=self.desktop)
            for i, sample in enumerate(mono):
                v = int(sample * 28500)
                for ch in (2 * i, 2 * i + 1):
                    samples.append(max(-32768, min(32767, stereo[ch] + v)))
        return samples


class Shop(Requests):
    """The practice shop is entered manually. R4 is the player, not the item."""

    def __init__(self, b):
        super().__init__()
        self.cue = b.sound_map[0x7C18]
        self.due = deque()

    def purchase(self, cost):
        self.send(self.cue, "Upgrade")
        for i in range(cost):
            self.due.append(self.tick + 24 * (i + 1))

    def advance(self):
        self.tick += 1
        if self.tick in self.due:
            self.send(0x5C, "Spend spanner")
            self.due.remove(self.tick)
        if self.tick <= 540 and not self.tick % 45 and not self.due:
            self.send(0x67, "Countdown")


def recording(b):
    """Collect requests from a repeatable slot 0 drive, without rendering audio."""
    from collision import advance
    from driver import Drone
    from gates import Gates
    from handling import Human, control
    from hazards import Hazards

    cars = [Drone.grid(b, 0, i) for i in range(4)]
    h = cars[0].player = Human(angle=cars[0].heading << 8)
    h.track.hazards = Hazards(b, 0, h.track.selector)
    h.track.gates = Gates(b, 0, h.track.hazards)
    a = Race(b, 3)
    rows = []
    for tick in range(6000):
        control(cars[0], 0, 63 if tick < 220 else 0)
        advance(b, 0, cars, tick, 3)
        a.step(cars, tick)
        rows.extend(row for row in a.history if row[0] == tick)
        a.pending.clear()
        if a.winner is not None:
            break
    assert a.winner is not None
    for _ in range(a.fade_at):
        a.results()
    rows.append(a.history[-1])
    return dict(rows=rows, winner=a.winner, delay=list(b.sound_map[0x7C00:0x7C10]))
