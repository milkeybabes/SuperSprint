"""Three local driving stations. T-11 addresses in this file are hexadecimal."""

from dataclasses import dataclass
import pygame as pg
from championship import Dial
from handling import Human, control
from records import Entry

NAMES = ("BLUE", "RED", "YELLOW")
KEYS = (
    (pg.K_LEFT, pg.K_RIGHT, pg.K_UP),
    (pg.K_a, pg.K_d, pg.K_w),
    (pg.K_j, pg.K_l, pg.K_i),
)


@dataclass
class Offer:
    timer: int = 50
    count: int = 12
    entry: Entry | None = None


class Stations:
    def __init__(self, p):
        self.p = p
        self.g = p.game
        self.coins = [0] * 3
        self.reset()

    def reset(self):
        self.inputs = [(0, 0)] * 3
        self.pulses = set()
        self.racing = set()
        self.waiting = set()
        self.offers = {}
        self.selector = 0
        self.g.buyer = 0
        self.p.selected = 0
        self.g.seats = None
        self.used = False
        self.restore_level = False
        self.new_grid = False

    def credit(self, i):
        return self.g.credits if i == 0 else self.coins[i]

    def change(self, i, n):
        if i == 0:
            self.g.credits += n
        else:
            self.coins[i] += n

    def coin(self, i):
        if self.credit(i) < 99:
            self.change(i, 1)
            if self.g.state == "attract":
                self.p.idle.prompt_phase = 0  # 900C restarts the prompt on a coin.
            self.p.audio.send(self.p.b.sound_map[0x7954 + i], f"Credit P{i+1}")

    def begin(self, drivers, selector):
        # 844C scans all three switches. 67D8 keeps one course selector.
        self.reset()
        self.selector = selector
        self.racing = set(drivers)
        self.g.seats = self
        self.p.idle.visits = 0
        self.g.state = "select"
        self.g.confirm = False
        self.p.trim = self.p.pending = 0

    def join(self, i):
        g = self.g
        if i in self.racing or i in self.waiting:
            return
        if g.state == "select":
            self.racing.add(i)
        else:
            # C9D2 and C9F8 mark DD0 and DFC. Only 9F44 assigns car types.
            self.waiting.add(i)
        self.change(i, -1)

    def key(self, k):
        g = self.g
        if g.state == "attract":
            if pg.K_5 <= k <= pg.K_7:
                self.coin(k - pg.K_5)
                return True
            if pg.K_1 <= k <= pg.K_3 or k in (pg.K_RETURN, pg.K_KP_ENTER):
                i = k - pg.K_1 if k <= pg.K_3 and k >= pg.K_1 else 0
                if self.credit(i):
                    self.change(i, -1)
                    # Carry any still-playing coin effect across the selection boundary.
                    if self.p.cars[0].player is None:
                        self.p.cars[0].player = Human()
                    old = self.p.audio
                    g.new_game()
                    a = self.p.audio
                    a.pending.extendleft(reversed(old.pending))
                    a.history.extendleft(reversed(old.history))
                    if hasattr(old, "mixer"):
                        a.mixer = old.mixer
                    if i:
                        self.begin([i], i)
                return True
            return False
        if g.state == "select" and k in (pg.K_F3, pg.K_F6, pg.K_F7):
            i = (pg.K_F3, pg.K_F6, pg.K_F7).index(k)
            if i in (self.racing if g.seats else {0}):
                return True
            if not self.credit(i):
                self.coin(i)
            k = pg.K_1 + i
        if (
            g.state
            in ("race", "continue", "results", "finish", "shop", "payment", "return")
            and pg.K_5 <= k <= pg.K_7
        ):
            self.coin(k - pg.K_5)
            return True
        if pg.K_1 <= k <= pg.K_3:
            i = k - pg.K_1
            occupied = self.racing if g.seats else {0}
            if (
                self.credit(i)
                and i not in occupied
                and i not in self.waiting
                and g.state in ("select", "race", "continue", "shop", "payment")
            ):
                if not g.seats:
                    # Promote the existing solo session without touching its physics.
                    self.racing = {0}
                    g.seats = self
                    if g.state == "continue":
                        self.offers = {0: Offer(g.timer, g.counter, g.entry)}
                    if g.state in ("shop", "payment"):
                        self.queue = []
                self.join(i)
                return True
            if g.seats and g.state == "continue":
                self.pulses.add(i)
                return True
            if not g.seats and g.state == "continue" and i == 0:
                g.confirm = True
                return True
        if g.seats and k in (pg.K_RETURN, pg.K_KP_ENTER) and g.state == "continue":
            self.pulses.add(0)
            return True
        return False

    def poll(self, keys):
        p = self.p
        for i, (left, right, gas) in enumerate(KEYS):
            wheel = int(keys[left]) - int(keys[right])
            pedal = 63 if keys[gas] else 0
            if i == 0:
                if keys[pg.K_LSHIFT] or keys[pg.K_RSHIFT]:
                    wheel *= 2
                if p.mouse and not wheel:
                    delta = int(p.pending / p.pixels)
                    p.pending -= delta * p.pixels
                    wheel = max(-2, min(2, -delta))
                if keys[pg.K_SPACE] or pg.mouse.get_pressed()[0]:
                    pedal = 63
                pedal = pedal or p.trim
                if keys[pg.K_LCTRL] or keys[pg.K_RCTRL]:
                    pedal = 23
                if keys[pg.K_DOWN]:
                    pedal = p.trim = 0
            self.inputs[i] = (wheel, pedal)

    def prepare(self):
        self.previous = [c.player for c in self.p.cars]
        g = self.g
        if self.waiting:
            # 887E..88CE only override nonzero difficulty selectors.
            if g.stage:
                g.stage = g.course >> 1
            if g.level:
                g.level = g.course >> 2

    def grid(self):
        p, g = self.p, self.g
        shared = p.cars[0].player.track
        first = g.state == "select"
        self.new_grid = bool(self.waiting)

        for i, c in enumerate(p.cars[:3]):
            if i not in self.racing | self.waiting:
                c.player = None
                continue
            if first or i in self.waiting:
                tune, wallet = [0, 0, 0], g.course >> 1
                earned = wallet
                g.scores[i] = 0
            else:
                h = self.previous[i]
                tune, wallet = h.tune, h.spanners
                earned = h.earned
            c.player = Human(
                angle=c.heading << 8,
                tune=tune,
                spanners=wallet,
                earned=earned,
                cost=p.cost,
                track=shared,
            )

        self.racing.update(self.waiting)
        self.waiting.clear()
        p.selected = min(self.racing)
        p.tuning = p.driver.tune
        p.level = g.level
        self.pulses.clear()
        self.used = False

    def classify(self):
        # 6296..62AC identifies the best drone even when that seat is reserved.
        g = self.g
        self.cut = next(r.rank for r in g.rows if r.car not in self.racing)
        self.restore_level = (self.new_grid or g.continued) and any(
            g.records[i].progress < 10 for i in self.racing
        )
        self.offers = {}
        for i in sorted(self.racing):
            if next(r.rank for r in g.rows if r.car == i) <= self.cut:
                continue
            offer = Offer()
            if not self.credit(i):
                score = g.scores[i] // 10
                rank = g.book.rank(score)
                offer.count = 10
                if rank < 30:
                    offer.entry = Entry(score, rank)
                    offer.count = 16
            self.offers[i] = offer
        if self.offers:
            g.state = "continue"
            self.p.audio.send(0x3A, "Continue offer")
        else:
            self.resolve()

    def respond(self):
        g = self.g
        a = self.p.audio
        a.tick += 1
        for i, o in list(self.offers.items()):
            done = False
            if self.credit(i) and i in self.pulses:
                self.change(i, -1)
                a.send(self.p.b.sound_map[0x7958 + i], f"Continue P{i+1}")
                self.used = True
                del self.offers[i]
                continue
            if o.entry and not self.credit(i):
                event = o.entry.step(*self.inputs[i], i in self.pulses)
                if event:
                    a.send(0x67, "Initials key")
                    if event != "erase":
                        o.count += 7
                    done = event == "done"
            o.timer -= 1
            if not o.timer:
                o.timer = 60
                o.count -= 1
            if done or o.count <= 1:
                if o.entry:
                    g.book.submit(o.entry.score, o.entry.name)
                if self.p.idle:
                    self.p.idle.last_scores[i] = g.scores[i]
                self.racing.remove(i)
                h = self.p.cars[i].player
                h.spanners = 0
                h.tune[:] = [0] * 3
                del self.offers[i]
        self.pulses.clear()
        if not self.offers:
            a.send(0x3E, "End offer")
            self.resolve()

    def resolve(self):
        if self.racing or self.waiting:
            self.g.next_course(self.used)
        else:
            self.reset()
            self.p.idle.visits = 0
            self.p.idle.scores()

    def open_shops(self):
        # 6BCE..6BE4, 6F50. One visit per eligible station, in cabinet order.
        self.queue = [
            i
            for i in sorted(self.racing)
            if self.p.cars[i].player.spanners >= self.g.price
        ]
        self.shop_or_grid()

    def shop_or_grid(self):
        g = self.g
        if not self.queue:
            g.start()
            return
        g.buyer = self.queue.pop(0)
        g.dial = Dial(4)
        g.counter, g.timer = g.t.shop_count, 45
        g.armed = g.confirm = False
        g.age = 0
        g.state = "shop"

    def advance(self):
        p, g = self.p, self.g
        if g.state == "race":
            p.advance()
        elif g.state == "continue":
            self.respond()
        else:
            owner = self.selector if g.state == "select" else g.buyer
            g.advance(*self.inputs[owner])
