"""Cabinet T-11 menu and results logic. CPU addresses in comments are hex."""

from race_sequence import Sequence, HOLD
from dataclasses import dataclass
from struct import unpack_from

from handling import Human
from race_audio import Race


class Tables:
    def __init__(self, b):
        rom = b.sound_map
        self.dial = rom[0x7BD0:0x7BF0]
        self.slots = rom[0x7514:0x751C]
        self.next = rom[0x795C:0x7964]
        self.buy = rom[0x7C18]
        self.join = rom[0x7958]
        self.reset = unpack_from("<16H", rom, 0x798A)
        pair = bytearray(65536)
        pair[::2], pair[1::2] = b.chip[329], b.chip[325]
        # Bank 0C maps CPU 5F74 into the lower window at FF74.
        self.average = pair[0xFF74:0xFF7C]
        self.best = pair[0xFF7C:0xFF84]
        self.place = unpack_from("<4H", pair, 0xFF84)
        self.shop_count = pair[0x6C8E]  # 6C8C reads the byte under PC


class Dial:
    def __init__(self, heading):
        self.heading = heading
        self.driver = Human()

    def turn(self, delta):
        self.driver.wheel = delta
        self.driver.steer(self)

    def snap(self, heading):
        self.heading = heading & 31
        self.driver.phase = self.driver.old = 0


@dataclass
class Record:
    progress: int = 2
    laps: int = 0
    time: int = 0
    current: int = 0
    best: int = 0

    def update(self, car, clock):
        # 5C3C completes the lap before AC78 increments the timer.
        if self.laps != car.laps:
            if self.current and (not self.best or self.current < self.best):
                self.best = self.current
            self.current = 0
        self.laps = car.laps
        self.progress = car.progress
        self.time += clock
        self.current += clock


@dataclass
class Result:
    car: int
    rank: int
    average: int
    best: int
    limits: tuple

    def awards(self, passes):
        # 653C, 6596 and 65E8 all branch on strictly LESS. The first pass
        # compares against zero, so even a zero target earns one score unit.
        return tuple(min(passes, v // 10 + 1) * 10 for v in self.limits)


def standings(t, slot, records, humans=(0,)):
    # 6254. A tied human replaces the current candidate. A tied drone cannot.
    left = list(range(4))
    order = []
    while left:
        leader = left[0]
        for j in left:
            if records[j].progress > records[leader].progress or (
                records[j].progress == records[leader].progress and j in humans
            ):
                leader = j
        order.append(leader)
        left.remove(leader)
    result = []
    first = records[0].best
    for car, row in enumerate(records):
        rank = order.index(car)
        avg = row.time * 15 // row.progress
        # 6408 compares the absolute word 0CC8 for every car.
        if first > avg:
            row.best = avg
            if car == 0:
                first = avg
        limits = (
            t.place[rank],
            max(0, t.average[slot] - avg) * 10 if avg else 0,
            max(0, t.best[slot] - row.best) * 10 if row.best else 0,
        )
        result.append(Result(car, rank, avg, row.best, limits))
    return sorted(result, key=lambda r: r.rank)


class Championship:
    """Common selection, scoring and purchase loop for one to three drivers."""

    def __init__(self, p):
        self.p = p
        self.t = Tables(p.b)
        self.hazards = p.stage is not None
        self.credits = 0
        self.seats = None
        self.buyer = 0
        self.book = None
        self.new_game()

    def new_game(self):
        p = self.p
        self.entry = None
        self.state = "select"
        self.dial = Dial(7)
        self.counter = 23
        self.timer = 45
        self.armed = False
        self.round = 1
        self.scores = [0] * 4
        self.saved_level = 0
        self.continued = False
        self.course = 0
        self.history = []
        p.trim = p.pending = 0
        p.tuning[:] = [0] * 3
        p.driver.spanners = p.driver.bonus = 0
        p.audio = Race(p.b, 0)
        self.confirm = False
        self.age = 0

    @property
    def slot(self):
        return self.t.slots[self.course]

    @property
    def choice(self):
        return self.dial.heading >> 3

    @property
    def price(self):
        return self.p.cost

    def choose(self):
        # 6AA8..6AF6. Course, ROM slot and cabinet setting are distinct.
        self.course = self.t.dial[self.dial.heading]
        self.stage = self.course >> 1
        self.level = self.course >> 2
        self.p.driver.earned = self.stage
        self.p.driver.spanners = self.stage
        self.p.audio.send(0x29, "Leave selection")
        self.start()

    def start(self):
        p = self.p
        old = p.audio
        if self.seats:
            self.seats.prepare()
        p.stage = self.stage if self.hazards else None
        p.level = self.level
        p.reset(self.slot)
        if getattr(p, "idle", None):
            p.cars[0].player.track.gates.bind_directions(p.idle.directions)
        p.race_clock_offset = 1
        for car in p.cars:
            car.cabinet_timing = True
        # Retain voices and every unconsumed message across a screen change.
        a = p.audio
        a.pending = old.pending
        a.history = old.history
        a.index = old.index
        if hasattr(old, "mixer"):
            a.mixer = old.mixer
        a.grid = False
        # Measured screen change and scheduler overhead in the MAME capture.
        # Keep the level-dependent ROM wait and practice mode independent.
        a.fade_at += 43
        a.tick = 0
        if self.seats:
            self.seats.grid()
        self.sequence = Sequence(
            phase=self.sequence.phase if hasattr(self, "sequence") else 0,
            ready=96 if self.round == 1 else 94,
        )
        from drive import make_cars

        p.sprites = make_cars(p.b, self.seats.racing if self.seats else (0,))
        p.started = True
        self.records = [Record() for _ in range(4)]
        self.base = self.scores[:]
        from road_bonus import RoadBonus
        self.bonus = RoadBonus(p.b, self.course, p.driver.track.selector) if p.stage else None
        from scoreboard import Scoreboard

        from race_clock import RaceClock
        from score_work import ScoreWork

        self.clock = RaceClock()
        self.score_work = ScoreWork()
        self.last_timing = (0, 1, 15, "Grid")
        self.last_work = None
        self.board = Scoreboard()
        self.board.update(self, 0)
        self.state = "race"
        self.p.trim = 0
        self.age = 0
        self.confirm = False

    def after_drive(self):
        p = self.p
        if self.bonus:
            self.bonus.step(p.cars, p.time, self.clock.foreground(), self.sequence.frame is not None)
        for j, c in enumerate(p.cars):
            self.records[j].update(c, int(p.time % 6 == 0))
            self.scores[j] = self.base[j] + 10 * (c.progress - 2)
            if self.bonus:
                self.scores[j] += self.bonus.points[j]
        self.sequence.drive(self)
        if p.audio.winner is None:
            return
        self.state = "finish"
        self.finish_tick = p.time
        self.age = 0
        self.rows = standings(
            self.t, self.slot, self.records, self.seats.racing if self.seats else (0,)
        )
        self.totals = self.scores[:]
        self.passes = 0
        self.confirm = False

    def result_tick(self):
        p = self.p
        p.audio.results()
        if self.age < HOLD:
            # A978 holds the cars, but the gates still run until the podium.
            if self.clock.interrupt():
                self.finish_tick += 1
                p.driver.track.gates.step(self.finish_tick, foreground=self.clock.foreground())
                self.clock.finish_irq(False)
            self.sequence.wave()
            self.board.update(self, self.clock.score - 1)
        if self.age >= HOLD:
            self.state = "results"
        self.passes = max(0, min(101, self.age - 231))
        for row in self.rows:
            self.scores[row.car] = self.totals[row.car] + sum(row.awards(self.passes))
        if self.age < p.audio.fade_at + 102:
            return
        self.history.append((self.slot, self.rows, self.scores[:]))
        self.confirm = False
        self.age = 0
        if self.seats:
            self.seats.classify()
        elif self.rows[0].car == 0:
            self.next_course(False)
        else:
            # 6760 compares against the best computer rank, not last place.
            self.offer()

    def offer(self):
        from records import Entry

        self.state = "continue"
        self.counter, self.timer = 12, 50
        self.entry = None
        if self.book is not None and not self.credits:
            score = self.scores[0] // 10
            rank = self.book.rank(score)
            self.counter = 10
            if rank * 5 < 400:
                self.entry = Entry(score, rank)
                self.counter = 16
        self.p.audio.send(0x3A, "Continue offer")

    def next_course(self, used_credit):
        # CE20 and CF90. A continue reduces difficulty and inhibits its increment.
        if used_credit:
            branch = self.t.reset[self.level]
            self.level = {0: 0, 6: 1, 14: 2}.get(branch, max(0, self.level - 3))
            self.stage = min(self.stage, 3)
        elif (
            self.seats.restore_level
            if self.seats
            else self.continued and self.records[0].progress < 10
        ):
            self.level = self.saved_level
        else:
            self.level = min(15, self.level + 1)
            self.saved_level = self.level
        self.stage = min(15, self.stage + 1)
        self.continued = used_credit
        self.course = self.t.next[self.course]
        self.round += 1
        self.confirm = False
        self.age = 0
        if self.seats:
            self.seats.open_shops()
        elif self.p.driver.spanners >= self.price:
            self.state = "shop"
            self.dial = Dial(4)
            self.counter = self.t.shop_count
            self.timer = 45
            self.armed = False
        else:
            self.start()

    def buy(self):
        h = self.p.cars[self.buyer].player
        k = self.choice
        if k < 3 and h.tune[k] >= 5:
            if self.counter:
                return
            k = 3
        if h.spanners < self.price:
            return
        self.item = k
        if k < 3:
            h.tune[k] += 1
        self.p.audio.send(self.p.b.sound_map[0x7C18 + self.buyer], "Upgrade")
        self.state = "payment"
        self.age = 0
        self.paid = 0

    def advance(self, wheel, pedal):
        p = self.p
        self.age += 1
        a = p.audio
        if self.state in ("finish", "results"):
            self.result_tick()
            return
        a.tick += 1
        confirm = self.confirm
        self.confirm = False
        if self.state == "select":
            self.dial.turn(wheel)
            self.course = self.t.dial[self.dial.heading]
            if pedal < 10:
                self.armed = True
            self.timer -= 1
            if not self.timer:
                self.timer = 45
                self.counter -= 1
                if self.counter < 5:
                    a.send(0x67, "Selection pip")
            if not self.counter or confirm or self.armed and pedal >= 31:
                self.choose()
        elif self.state == "shop":
            self.dial.turn(wheel)
            if pedal < 31:
                self.armed = True
            if confirm or self.armed and pedal >= 31:
                self.armed = False
                self.buy()
                if self.state == "payment":
                    return
            self.timer -= 1
            if not self.timer:
                self.timer = 45
                self.counter -= 1
                a.send(0x67, "Shop pip")
                if not self.counter:
                    self.buy()
        elif self.state == "payment":
            # 6EEC..6F42. One extra display pass after the final deduction.
            if self.age >= 64 and (self.age - 40) % 24 == 0 and self.paid < self.price:
                self.paid += 1
                p.cars[self.buyer].player.spanners -= 1
                a.send(0x5C, "Spend spanner")
                if self.item == 3:
                    self.scores[self.buyer] += 500
            if self.age >= 40 + 24 * (self.price + 1) + 20:
                if self.seats:
                    self.seats.shop_or_grid()
                else:
                    self.start()
        elif self.state == "continue":
            done = False
            if self.entry and not self.credits:
                event = self.entry.step(wheel, pedal, confirm)
                if event:
                    a.send(0x67, "Initials key")
                    if event != "erase":
                        self.counter += 7
                    done = event == "done"
            self.timer -= 1
            if not self.timer:
                self.timer = 60
                self.counter -= 1
            if confirm and self.credits:
                self.credits -= 1
                a.send(self.t.join, "Player joins")
                self.entry = None
                self.state = "return"
                self.age = 0
            elif done or self.counter <= 1:
                if self.entry:
                    self.book.submit(self.entry.score, self.entry.name)
                    self.entry = None
                a.send(0x3E, "End offer")
                self.state = "over"
                self.age = 0
                p.driver.spanners = 0
                p.tuning[:] = [0] * 3
        elif self.state == "return" and self.age >= 60:
            a.send(0x3E, "End offer")
            self.next_course(True)
        elif self.state == "over" and confirm:
            self.new_game()
