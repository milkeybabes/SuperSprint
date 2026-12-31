"""Single-player championship and practice controls. F2 inspects computer drivers."""

import argparse, math
from local_data import source_path, DataError
from track_updates import Selector, Updates, addresses
from collections import deque
from pathlib import Path
import pygame as pg
from drive import View, label, Board, INK, WHITE, AQUA, DIM, GOLD, PAINT
from handling import Human, control
from bench import run, standard_run, gear_trial
from gearbox import Gearbox, MODES
import gears_view
import hazard_view
from hazard_replay import steer, CONTACTS
from gates import Gates
from hazards import Hazards
from race_audio import Race, Shop

RED = "#ff8495"
BLUE = "#76c9ff"
NAMES = ("Top speed", "Traction", "Acceleration")


def arrow(dst, pos, angle, length, color, width=3):
    v = pg.Vector2(1, 0).rotate(-angle * 11.25)
    end = pg.Vector2(pos) + v * length
    pg.draw.line(dst, INK, pos, end, width + 3)
    pg.draw.line(dst, color, pos, end, width)
    pg.draw.polygon(
        dst, color, [end + v * 6, end + v.rotate(135) * 8, end + v.rotate(-135) * 8]
    )


def bar(dst, x, y, w, v, maximum, color):
    pg.draw.rect(dst, "#354958", (x, y, w, 8), border_radius=3)
    if v > 0:
        pg.draw.rect(
            dst, color, (x, y, int(w * min(1, v / maximum)), 8), border_radius=3
        )


def curves(dst, board, c):
    p = board.performance
    label(dst, 16, 438, "THRUST", 19, AQUA)
    label(dst, 96, 438, "LIFT-OFF", 19, RED)
    label(dst, 190, 438, "0 - 31", 19, DIM)
    pg.draw.line(dst, DIM, (16, 531), (264, 531))
    push, lift = zip(*(c.player.box.values(p, c.player.tune[2], i) for i in range(32)))
    for vals, col in [(push, AQUA), (lift, RED)]:
        points = [
            (16 + 8 * i, 531 - v / (27 if c.player.box.mode != "atari" else 19))
            for i, v in enumerate(vals)
        ]
        pg.draw.lines(dst, col, False, points, 2)
        pg.draw.circle(dst, col, points[c.speed >> 8], 4)
    pg.draw.line(
        dst, WHITE, (16 + 8 * (c.speed >> 8), 462), (16 + 8 * (c.speed >> 8), 576)
    )


class PlayerView(View):
    def __init__(
        self,
        board,
        slot=0,
        level=3,
        cost=3,
        mode="atari",
        stage=5,
        column=1,
        clock=0,
        hud=False,
    ):
        self.stage, self.column, self.hud = stage, column, hud
        self.mode = mode
        self.trace_sound = False
        self.gate_hud = False
        self.gear_view = False
        self.selector = Selector(clock=clock)
        self.cost = cost
        self.tuning = [0, 0, 0]
        self.mouse = False
        self.pixels = 6
        self.trim = 0
        self.vectors = True
        self.sites = False
        self.wallet = self.points = 0
        self.shop = self.compare = False
        self.samples = deque(maxlen=360)
        super().__init__(board, slot, level)
        self.trails = False
        from drive import make_cars

        self.sprites = make_cars(board)

    @property
    def driver(self):
        return self.cars[0].player

    def reset(self, slot):
        if hasattr(self, "cars"):
            self.earned = self.driver.earned
            self.wallet = self.driver.spanners
            self.points = self.driver.bonus
        index = self.audio.index if hasattr(self, "audio") else 0
        if (
            hasattr(self, "audio")
            and self.audio.winner is not None
            and self.audio.age < self.audio.fade_at
        ):
            index = (index + 1) % 8
        self.audio = Race(self.b, self.level, index)
        super().reset(slot)
        c = self.cars[0]
        c.player = Human(
            angle=c.heading << 8,
            box=Gearbox(self.mode),
            tune=self.tuning,
            spanners=self.wallet,
            earned=getattr(self, "earned", self.wallet),
            cost=self.cost,
            bonus=self.points,
            track=Updates(self.selector),
        )
        if self.stage is not None:
            c.player.track.hazards = Hazards(
                self.b, self.slot, self.selector, self.stage, self.column
            )
        c.player.track.gates = Gates(self.b, self.slot, c.player.track.hazards)
        self.started = False
        self.paused = False
        self.preview = 0
        self.samples.clear()
        self.trim = self.pending = 0
        self.shop = self.compare = False

    def controls(self, keys):
        left = keys[pg.K_LEFT] or keys[pg.K_a]
        right = keys[pg.K_RIGHT] or keys[pg.K_d]
        wheel = (int(left) - int(right)) * (
            2 if keys[pg.K_LSHIFT] or keys[pg.K_RSHIFT] else 1
        )
        if self.mouse and not wheel:
            delta = math.trunc(self.pending / self.pixels)
            self.pending -= delta * self.pixels
            wheel = max(-2, min(2, -delta))
        pedal = self.trim
        if (
            keys[pg.K_UP]
            or keys[pg.K_w]
            or keys[pg.K_SPACE]
            or pg.mouse.get_pressed()[0]
        ):
            pedal = 63
        if keys[pg.K_LCTRL] or keys[pg.K_RCTRL]:
            pedal = 23
        if keys[pg.K_DOWN] or keys[pg.K_s]:
            pedal = self.trim = 0
        control(self.cars[0], wheel, pedal)

    def advance(self, force=False):
        if self.compare:
            self.frame = min(self.frame + 1, len(self.paths[0]) - 1)
            if self.frame == len(self.paths[0]) - 1:
                self.paused = True
            return
        if self.shop:
            return
        if self.audio.winner is not None:
            if self.audio.age < self.audio.fade_at + 100:
                self.audio.results()
            return
        if self.driver.pedal or force:
            self.started = True
        if not self.started:
            return
        self.driver.box.select(self.cars[0].speed >> 8)
        self.samples.append(
            (self.driver.wheel, self.driver.pedal, self.driver.box.high)
        )
        super().advance()
        self.audio.step(self.cars, self.time - 1)

    def benchmark(self, recorded):
        self.custom = recorded and bool(self.samples)
        if self.gear_view:
            trial = gear_trial(
                self.b, self.tuning, list(self.samples) if self.custom else None
            )
            self.paths, self.inputs = trial["paths"], trial["inputs"]
            self.frame = 0
            self.paused = False
            return
        samples = (
            [(w, p) for w, p, _ in self.samples] if self.custom else standard_run()
        )
        self.second = self.tuning[:] if any(self.tuning) else [5, 5, 5]
        self.paths = [run(self.b, t, samples) for t in ([0, 0, 0], self.second)]
        self.frame = 0
        self.paused = False

    def key(self, k):
        if k == pg.K_F11:
            self.trace_sound = not self.trace_sound
            return
        if self.shop:
            if k in (pg.K_e, pg.K_ESCAPE):
                self.shop = False
                self.paused = self.saved
            elif pg.K_1 <= k <= pg.K_4:
                ok = self.driver.purchase(k - pg.K_1)
                if ok:
                    self.shop_audio.purchase(self.cost)
                self.message = (
                    "Applied" if ok else "Insufficient spanners or level already at 5"
                )
            return
        if self.compare:
            if k in (pg.K_b, pg.K_y, pg.K_ESCAPE):
                self.compare = False
                self.paused = self.saved
            elif k in (pg.K_HOME, pg.K_END):
                self.paused = True
                self.frame = 0 if k == pg.K_HOME else len(self.paths[0]) - 1
            elif k in (pg.K_r, pg.K_v):
                self.benchmark(k == pg.K_v)
            elif k in (pg.K_PERIOD, pg.K_COMMA):
                self.paused = True
                self.frame = max(
                    0,
                    min(
                        len(self.paths[0]) - 1,
                        self.frame + (1 if k == pg.K_PERIOD else -1),
                    ),
                )
            elif k == pg.K_F5:
                self.paused = not self.paused
            return
        if k == pg.K_F9:
            self.gate_hud = not self.gate_hud
            self.hud = self.sites = False
        elif k == pg.K_F4:
            self.gate_hud = False
            self.hud = not self.hud
            self.sites = False
        elif k in (pg.K_F6, pg.K_F7) and self.driver.track.hazards:
            self.sites = False
            self.gate_hud = False
            self.hud = True
            h = self.driver.track.hazards
            if k == pg.K_F6 and h.enabled(0):
                h.oil_site = (h.oil_site + 1) % 8
            elif k == pg.K_F7 and h.enabled(2):
                h.water_site = 0 if h.water_site is None else (h.water_site + 1) % 4
                h.latch = [False] * 4
        elif k == pg.K_j:
            self.mode = MODES[(MODES.index(self.mode) + 1) % 3]
            self.driver.box = Gearbox(
                self.mode, self.mode == "manual" and self.cars[0].speed >= 16 * 256
            )
            self.driver.box.select(self.cars[0].speed >> 8)
        elif k == pg.K_h and self.mode == "manual":
            self.driver.box.high = not self.driver.box.high
        elif k in (pg.K_b, pg.K_y):
            self.gear_view = k == pg.K_y
            self.compare = True
            self.saved = self.paused
            self.benchmark(False)
        elif k == pg.K_e:
            self.saved = self.paused
            self.shop_audio = Shop(self.b)
            self.paused = self.shop = True
            self.message = "Choose one of the four options"
        elif k == pg.K_m:
            self.mouse = not self.mouse
            self.pending = 0
        elif k == pg.K_p:
            self.gate_hud = self.hud = False
            self.sites = not self.sites
        elif k == pg.K_n:
            self.gate_hud = self.hud = False
            self.sites = True
            self.preview = (self.preview + 1) % 8
        elif k == pg.K_i:
            self.gate_hud = self.hud = False
            self.sites = True
            self.driver.track.arm(self.b, self.slot, self.preview)

        elif k == pg.K_x:
            self.inspect = not self.inspect
        elif k == pg.K_TAB:
            self.vectors = not self.vectors
        elif k == pg.K_0:
            self.tuning[:] = [0] * 3
        elif pg.K_1 <= k <= pg.K_3:
            i = k - pg.K_1
            self.tuning[i] = (self.tuning[i] + 1) % 6
        elif k in (pg.K_LEFTBRACKET, pg.K_RIGHTBRACKET):
            self.reset(self.slot + (1 if k == pg.K_RIGHTBRACKET else -1))
        elif k == pg.K_F5:
            self.paused = not self.paused
        elif k == pg.K_PERIOD:
            self.paused = True
            self.advance(True)
        elif k in (pg.K_r, pg.K_g, pg.K_c, pg.K_t, pg.K_MINUS, pg.K_EQUALS, pg.K_PLUS):
            super().key(k)

    def panel(self, p):
        h = self.driver
        c = self.cars[0]
        p.fill("#1a2936")
        label(p, 16, 16, "01    /    HUMAN DRIVER", 24, PAINT[0])
        label(p, 16, 52, f"Lap  {c.laps+1}      Next check  {c.expected}", 23)
        label(p, 16, 86, "Pedal", 21, DIM)
        label(p, 188, 86, f"{h.pedal:02} / 63", 21, AQUA)
        bar(p, 16, 108, 248, h.pedal, 63, AQUA)
        label(p, 16, 130, f"Speed    {c.speed/256:05.2f}     Target   {c.target}", 22)
        bar(p, 16, 154, 248, c.speed, 31 * 256, GOLD)
        label(p, 16, 181, "WHEEL", 19, DIM)
        label(p, 123, 181, f"{h.wheel:+d}     Phase  {h.phase:+d}", 21)
        centre = (80, 279)
        pg.draw.circle(p, INK, centre, 61)
        for n in range(32):
            v = pg.Vector2(1, 0).rotate(-n * 11.25)
            pg.draw.line(
                p, DIM, centre + v * 55, centre + v * 59, 2 if n % 4 == 0 else 1
            )
        arrow(p, centre, h.angle / 256, 46, AQUA)
        arrow(p, centre, c.heading, 32, PAINT[0])
        label(p, 153, 225, f"Nose   {c.heading:02}", 22, PAINT[0])
        label(p, 153, 259, f"Path  {h.angle/256:.1f}", 21, AQUA)
        label(p, 153, 293, f"{h.slip(c):+.1f}°", 30, WHITE)
        label(p, 153, 322, "Skid angle", 18, DIM)
        label(p, 16, 361, f"Grip step     {h.grip*360/8192:.2f}°", 22)
        label(
            p,
            16,
            391,
            (
                "Spin"
                if h.spin
                else (
                    "Ramp"
                    if c.ramp
                    else (
                        "Wall response"
                        if c.hit.response
                        else "Sliding" if c.hit.slide is not None else "Normal steering"
                    )
                )
            ),
            21,
            DIM,
        )
        if self.hud:
            hazard_view.panel(self, p)
        elif self.sites:
            u = h.track
            n = u.site if u.site is not None else self.preview
            site = self.b.performance.places[self.track["index"]][n]
            bank, a, d = addresses(site)
            x, y = site
            i = y * 64 + x
            vals = [u.words.get(j, self.track["field"][j]) for j in (i, i + 1)]
            lines = [
                f"SITE {n}    /    {u.state.upper()}"
                + ("  TEST" if u.practice else ""),
                f"Column {x}   Row {y}   Bank ${bank:04X}",
                f"${a:04X}   ${d:04X}    /    ${vals[0]:04X}  ${vals[1]:04X}",
                (
                    "Awaiting lap 2"
                    if u.site is None
                    else (
                        "Forced practice site"
                        if u.practice
                        else f"(${u.trace[1]:02X} + ${u.trace[2]:02X}) & 7 = {n}"
                    )
                ),
                (
                    "N  Next site     I  Place test"
                    if u.site is None
                    else (
                        "Drive over either cell"
                        if u.winner is None
                        else f"Car {u.winner+1}     Probe {u.probe+1}"
                    )
                ),
                "P  Return to thrust curves",
            ]
            for j, line in enumerate(lines):
                label(
                    p,
                    16,
                    433 + j * 25,
                    line,
                    19,
                    GOLD if j == 0 else AQUA if j == 2 else DIM,
                )
        else:
            curves(p, self.b, c)
        label(p, 16, 596, f"SPANNERS   {h.spanners} / 7      E   SHOP", 20, GOLD)
        for i, a in enumerate(NAMES):
            y = 628 + i * 33
            label(p, 16, y, str(i + 1) + "   " + a, 21)
            for j in range(5):
                pg.draw.rect(
                    p,
                    AQUA if j < h.tune[i] else "#41566a",
                    (161 + j * 21, y + 2, 17, 11),
                    border_radius=2,
                )
        label(p, 16, 734, "1 - 3   Test levels      0   Stock", 20, DIM)

    def draw_comparison(self, out):
        out.fill(INK)
        label(out, 35, 28, "SAME INPUTS   /   TWO CARS", 36)
        label(
            out,
            35,
            74,
            (
                "Last drive on open ground"
                if self.custom
                else "Test run    /    Accelerate, turn left, unwind, release"
            ),
            25,
            DIM,
        )
        label(out, 1060, 35, f"Update   {self.frame+1} / {len(self.paths[0])}", 23)
        area = pg.Rect(34, 122, 1292, 530)
        pg.draw.rect(out, "#192936", area)
        points = self.paths[0] + self.paths[1]
        xs = [v[0] for v in points]
        ys = [v[1] for v in points]
        scale = min(
            8, 1160 / max(1, max(xs) - min(xs)), 410 / max(1, max(ys) - min(ys))
        )

        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

        def xy(v):
            return pg.Vector2(area.center) + pg.Vector2(v[0] - cx, v[1] - cy) * scale

        for i, path in enumerate(self.paths):
            color = [GOLD, AQUA][i]
            if self.frame:
                pg.draw.lines(
                    out, color, False, [xy(v) for v in path[: self.frame + 1]], 3
                )
            v = path[self.frame]
            pos = xy(v)
            pic = self.sprites[0 if i == 0 else 1, v[2], 0]
            out.blit(pic, pic.get_rect(center=pos))
            arrow(out, pos, v[3] / 256, 44, AQUA)
            arrow(out, pos, v[2], 31, GOLD)
            x = 45 + 655 * i
            label(
                out,
                x,
                684,
                (
                    "STOCK    0 / 0 / 0"
                    if not i
                    else "TUNED    " + " / ".join(map(str, self.second))
                ),
                27,
                color,
            )
            label(
                out,
                x,
                723,
                f"Speed  {v[4]/256:.2f}      Skid  {v[6]:+.1f}°      X  {v[0]:.1f}     Y  {v[1]:.1f}",
                23,
            )
        label(
            out,
            45,
            795,
            "No walls or rivals. Both runs start at rest and face right. Levels are speed, traction and acceleration.",
            23,
            DIM,
        )
        label(
            out,
            45,
            847,
            "B    Return       R    Test run       V    Last inputs       F5    Pause       , / .    Step",
            23,
        )

    def render(self, out):
        if self.compare:
            return (
                gears_view.draw(self, out)
                if self.gear_view
                else self.draw_comparison(out)
            )
        super().render(out)
        h = self.driver
        c = self.cars[0]
        out.fill(INK, (224, 0, 495, 62))
        label(out, 235, 25, "TRACKBALL" if self.mouse else "KEYBOARD", 23, AQUA)
        label(out, 390, 23, h.box.name, 25, GOLD)
        if self.mode != "atari":
            label(out, 390, 45, "EXPERIMENT", 16, AQUA)
        label(out, 545, 25, f"Hits {c.hit.crashes}   Bonus {10*h.bonus}", 19, DIM)
        instruments = out.subsurface((1060, 64, 280, 768))
        if self.trace_sound:
            from sound_view import panel

            panel(instruments, self.shop_audio if self.shop else self.audio)
        else:
            self.panel(instruments)
        road = out.subsurface((20, 64, 1024, 768))
        if self.sites:
            for n, (x, y) in enumerate(self.b.performance.places[self.track["index"]]):
                pos = (16 * x, 16 * y)
                pg.draw.rect(road, INK, (*pos, 32, 16))
                pg.draw.rect(road, AQUA, (*pos, 32, 16), 1)
                label(road, pos[0] + 12, pos[1] + 1, str(n), 18, AQUA)
                if n == (h.track.site if h.track.site is not None else self.preview):
                    pg.draw.rect(road, GOLD, (pos[0] - 3, pos[1] - 3, 38, 22), 2)
        u = h.track
        if u.state in ("Live", "Contact"):
            i = self.track["index"] * 8 + u.site
            perf = self.b.performance
            hazard_view.draw_object(
                road,
                self.b.hazards,
                3,
                0,
                (perf.xsites[i] << 8, (perf.ysites[i] + 31) << 8),
            )
        if u.flash and u.flash % 2:
            car = self.cars[u.winner]
            pg.draw.circle(road, GOLD, pg.Vector2(car.display_position) * 2, 30, 3)
        if u.flash:
            label(
                out,
                235,
                45,
                f"Spanner    Car {u.winner+1}   /   Probe {u.probe+1}",
                17,
                GOLD,
            )
        if self.vectors and not c.carried:
            pos = pg.Vector2(c.display_position) * 2
            arrow(road, pos, h.angle / 256, 74, AQUA)
            arrow(road, pos, c.heading, 49, PAINT[0])
        if self.hud and u.hazards and u.hazards.last:
            n = u.hazards.phase
            point = pg.Vector2(self.cars[n].display_position) * 2
            pg.draw.circle(road, INK, point, 7)
            pg.draw.circle(road, PAINT[n], point, 5)
        if self.gate_hud:
            import gate_view

            gate_view.panel(self, out.subsurface((1060, 64, 280, 768)), u.gates)
        if not self.started and not self.sites and not self.hud and not self.gate_hud:
            pg.draw.rect(road, INK, (210, 282, 604, 153), border_radius=10)
            label(road, 245, 308, "DRIVE THE BLUE CAR", 32, GOLD)
            label(
                road, 245, 351, "Up or Space to accelerate. Release to slow down.", 24
            )
            label(
                road,
                245,
                387,
                "Left / Right to turn. M for mouse or trackball.",
                23,
                AQUA,
            )
        if self.audio.winner is not None and not hasattr(self, "game"):
            pg.draw.rect(road, INK, (223, 314, 578, 125), border_radius=9)
            label(
                road,
                253,
                335,
                f"Car {self.audio.winner+1} wins   /   Four laps",
                35,
                GOLD,
            )
            label(
                road,
                253,
                384,
                "R   Race again      [ ]   Change circuit      F11   Sound bus",
                23,
                AQUA,
            )
        out.fill(INK, (0, 835, 1360, 61))
        label(
            out,
            20,
            844,
            "Left / Right   Steer      Shift   Fast turn      Up   Gas      Ctrl   Cruise      Down   Lift      M   Mouse      [ ]   Course      R   Restart      F5   Pause      .   Step      F11   Sound bus",
            21,
        )
        label(
            out,
            20,
            871,
            "J  Mode    H  Shift    Y  Gear test    B  Tuning    E  Shop    Tab  Vectors    G  Guide    C  Checks    T  Trail    P  Spanners    X  Probes    F4  Hazards   F8  Replay   F9  Gates   F12  Rescue   F1 Sound   F2 Study",
            18,
            DIM,
        )
        if self.shop:
            pg.draw.rect(road, INK, (187, 182, 650, 376), border_radius=12)
            label(road, 222, 215, "SPANNER SHOP", 35, GOLD)
            label(
                road,
                222,
                264,
                f"Available  {h.spanners}     Cost per choice  {h.cost}",
                24,
            )
            for n, a in enumerate((*NAMES, "Points")):
                value = f"Level   {h.tune[n]} / 5" if n < 3 else f"+{500*h.cost}"
                label(road, 222, 312 + n * 40, f"{n+1}     {a}", 24, AQUA)
                label(road, 637, 312 + n * 40, value, 24)
            label(road, 222, 483, self.message, 23, GOLD)
            label(road, 222, 519, "E    Return to driving", 21, DIM)


class Cabinet(PlayerView):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from championship import Championship
        from cabinet_view import Display

        self.vectors = False
        self.colours = ["#6abaff", "#ff7082", "#ffcb54", "#abff82"]
        self.game = Championship(self)
        self.display = Display(self.b)
        self.idle = None
        self.stations = None

    @property
    def driver(self):
        return next(c.player for c in self.cars if c.player)

    def controls(self, keys):
        if self.game.state == "attract":
            self.pending = 0
            return
        if self.game.seats:
            self.stations.poll(keys)
        else:
            super().controls(keys)

    def boot(self, path=None, quick=False, trial=False):
        from attract import Attract

        from stations import Stations

        self.stations = Stations(self)
        self.idle = Attract(self, path, quick, trial)

    def _race_frame(self, extra_check):
        """One screen opportunity, shared by every cabinet input source."""
        g = self.game
        clock = g.clock
        g.last_work = None
        if not clock.interrupt():
            # Object motion still commits while the previous handler returns.
            for car in self.cars:
                car.origin = car.x, car.y
            g.board.update(g, clock.score - 1)
            g.last_timing = (clock.logic, clock.score, clock.poll, "IRQ busy")
            return

        mode = "normal" if clock.foreground() else "skip"
        if extra_check:  # Chapter 97 control experiment only
            if mode != "skip":
                raise ValueError("Choose a sample with a missed foreground pass")
            mode = "blue-yellow"
        if g.seats:
            for i in g.seats.racing:
                control(self.cars[i], *g.seats.inputs[i])
        else:
            self.driver.box.select(self.cars[0].speed >> 8)
            self.samples.append((self.driver.wheel, self.driver.pedal, self.driver.box.high))

        humans = [i for i, car in enumerate(self.cars) if car.player]
        steering = any(self.cars[i].player.wheel for i in humans)
        walls = {i: self.cars[i].hit.walls for i in humans}
        progress = [car.progress for car in self.cars]
        View.advance(self, pair_mode=mode)
        if g.seats and self.time >= 61 * 211 and not any(c.laps == 4 for c in self.cars):
            self.cars[3].laps = 4
        self.audio.step(self.cars, self.time - 1)
        g.after_drive()
        phase = (clock.score + int(clock.completing)) & 255
        ran = clock.foreground()
        clock.finish_irq(any(self.cars[i].hit.walls != walls[i] for i in humans))
        visible = clock.score
        if ran and not clock.guarded:
            crossings = sum(car.progress != old for car, old in zip(self.cars, progress))
            display = g.score_work
            g.board.update(g, phase)
            display.update(phase, clock.logic, self.cars, steering, crossings,
                           scores=g.scores, humans=humans)
            if display.late:
                visible = phase
            g.last_work = (phase, display.fields, display.digits, display.loops,
                               display.cost, display.budget, int(display.late), crossings)
        work = ("Wall + poll" if clock.guarded else "Full redraw" if clock.drawing
                else "Foreground busy" if clock.pending else "Poll" if not clock.poll
                else "Drive")
        if visible != clock.score:
            work = "Coin prompt" if phase == 192 else "Score refresh"
        g.last_timing = (clock.logic, visible, clock.poll, work)

    def advance(self, force=False, *, extra_check=False):
        if self.game.state == "attract":
            self.idle.advance()
            return
        if self.game.state == "race" and self.game.sequence.ready:
            self.game.sequence.wait(self.game)
            return
        if self.game.state == "race":
            self._race_frame(extra_check)
        elif self.game.seats:
            self.stations.advance()
        else:
            self.game.advance(self.driver.wheel, self.driver.pedal)
            if self.idle and self.game.state == "over":
                self.idle.last_scores[0] = self.game.scores[0]
                self.idle.visits = 0
                self.idle.scores()

    def key(self, k):
        g = self.game
        if k in (
            pg.K_m,
            pg.K_F5,
            pg.K_F11,
            pg.K_MINUS,
            pg.K_PLUS,
            pg.K_EQUALS,
            pg.K_PERIOD,
        ):
            super().key(k)
        elif self.paused:
            return
        elif self.stations and self.stations.key(k):
            return
        elif g.state == "attract":
            return
        elif k in (pg.K_RETURN, pg.K_KP_ENTER):
            g.confirm = True
        elif g.state == "select" and pg.K_1 <= k <= pg.K_8:
            g.dial.snap(8 - 4 * (k - pg.K_1))
            g.course = g.t.dial[g.dial.heading]
        elif g.state == "continue" and k == pg.K_5:
            g.credits = min(99, g.credits + 1)
        elif g.state == "shop" and pg.K_1 <= k <= pg.K_4:
            g.dial.snap(4 + 8 * (k - pg.K_1))
        elif g.state == "race" and k in (
            pg.K_TAB,
            pg.K_g,
            pg.K_c,
            pg.K_t,
            pg.K_x,
            pg.K_F4,
            pg.K_F9,
            pg.K_p,
            pg.K_n,
        ):
            super().key(k)

    def render(self, out):
        self._cabinet_picture(out)
        g = self.game
        road = out.subsurface((20, 64, 1024, 768))
        if g.state == "race" and g.sequence.ready > 45:
            first = g.round == 1
            age = (96 if first else 94) - g.sequence.ready
            edges = (6, 12, 18, 37, 43, 49) if first else (4, 10, 16, 35, 41, 47)
        elif g.state == "results" and g.age < 221:
            age, edges = g.age, (182, 188, 194, 208, 214, 220)
        else:
            if g.state in ("select", "results", "finish", "payment"):
                self.previous_screen = road.copy()
            return
        # Approximate the measured three-step screen wipe with a pixel mask.
        import pygame as pg
        step = sum(age >= t for t in edges)
        if step < 3:
            if hasattr(self, "previous_screen"):
                road.blit(self.previous_screen, (0, 0))
            else:
                road.fill((31, 24, 37))
        if step == 3:
            road.fill((31, 24, 37))
        elif step in (1, 2, 4, 5):
            if not hasattr(self, "wipe_masks"):
                self.wipe_masks = {}
                for count in (1, 3):
                    tile = pg.Surface((4, 4), pg.SRCALPHA)
                    for x, y in [(0, 0), (2, 2), (0, 2)][:count]:
                        tile.fill((31, 24, 37), (x, y, 2, 2))
                    mask = pg.Surface(road.get_size(), pg.SRCALPHA)
                    mask.blit(tile, (0, 0))
                    for size in (4, 8, 16, 32, 64, 128, 256, 512):
                        mask.blit(mask, (size, 0), (0, 0, size, size))
                        mask.blit(mask, (0, size), (0, 0, 2*size, size))
                    self.wipe_masks[count] = mask
            road.blit(self.wipe_masks[1 if step in (1, 5) else 3], (0, 0))

    def _cabinet_picture(self, out):
        g = self.game
        if g.state == "attract":
            self.idle.draw(out)
            return
        if g.seats:
            from station_view import draw

            draw(out, self)
            return
        if g.state not in ("race", "finish"):
            self.display.draw(out, g)
            return
        super().render(out)
        g.sequence.draw(self.display, out.subsurface((20, 64, 1024, 768)), g)
        out.fill(INK, (225, 0, 827, 62))
        label(out, 230, 23, f"SPANNERS  {self.driver.spanners}", 23, AQUA)
        label(out, 855, 23, f"ROUND  {g.round}    {self.rates[self.rate]:g}x", 23, GOLD)
        if g.state == "finish":
            label(out, 480, 23, f"FINISH    {g.age+1} / 180", 23, WHITE)
        elif g.sequence.ready:
            label(out, 480, 23, "SETTING UP" if g.sequence.ready > 45 else f"GET READY    {g.sequence.ready}", 23, WHITE)
        if not (self.trace_sound or self.hud or self.gate_hud or self.sites):
            out.fill(INK, (1060, 655, 280, 35))
            label(
                out,
                1075,
                661,
                f"SPANNERS    {self.driver.spanners} / {self.cost}  to buy",
                20,
                GOLD,
            )
            out.fill(INK, (1060, 788, 280, 44))
            label(out, 1075, 798, "Upgrades carry to the next race", 19, DIM)
        out.fill(INK, (0, 835, 1360, 61))
        label(
            out,
            20,
            844,
            "Left / Right   Steer      Shift   Fast turn      Up   Gas      Ctrl   Cruise      Down   Lift      M   Trackball      F5   Pause      + / -   Simulation speed",
            22,
        )
        label(
            out,
            20,
            872,
            "6 then 2   Red joins next grid      7 then 3   Yellow joins      F1   Audio      F11   Bus      Tab   Vectors      G   Guidance      F4   Hazards      F9   Gates      Esc   Exit",
            19,
            DIM,
        )


class HazardReplay(PlayerView):
    """Dedicated replay. The live race is suspended while this view is active."""

    def __init__(self, b):
        super().__init__(b, slot=1, hud=True)
        self.rate = 0
        self.seek(0)

    def seek(self, index):
        self.at = index
        self.selector = Selector()
        self.reset(1)
        while self.time <= CONTACTS[index]:
            self.advance()
        self.paused = True

    def advance(self, force=False):
        if self.time > 640:
            self.paused = True
            return
        steer(self.cars[0], self.time)
        super().advance(force)
        if self.time - 1 in CONTACTS or self.time > 640:
            self.paused = True

    def key(self, k):
        if k in (pg.K_1, pg.K_2, pg.K_3):
            self.seek(k - pg.K_1)
        elif k == pg.K_r:
            self.selector = Selector()
            self.reset(1)
            while self.time < 449:
                self.advance()
        elif k in (pg.K_F5, pg.K_SPACE):
            self.paused = not self.paused
        elif k == pg.K_PERIOD:
            self.paused = True
            self.advance()
        elif k == pg.K_COMMA:
            stop = max(449, self.time - 1)
            self.selector = Selector()
            self.reset(1)
            while self.time < stop:
                self.advance()
            self.paused = True

    def render(self, out):
        super().render(out)
        out.fill(INK, (0, 0, 1360, 61))
        label(out, 20, 20, "HAZARD REPLAY    /    SLOT 1", 30)
        label(out, 430, 22, "Test driver     •     Pedal 23", 23, DIM)
        label(
            out,
            862,
            22,
            f"Tick {self.time-1}       "
            + ("Paused" if self.paused else "Quarter speed"),
            24,
            AQUA,
        )
        out.fill(INK, (0, 835, 1360, 61))
        label(
            out,
            20,
            845,
            "1   Water       2   Oil       3   Tornado       , / .   Step       Space   Run to contact       R   Replay       F8   Return to race",
            23,
        )
        label(
            out,
            20,
            874,
            "Boxes show where the centre of the car must be. Only the car marked with a dot was tested this tick.",
            20,
            DIM,
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--gears",
        nargs="?",
        choices=MODES,
        default="atari",
        const="manual",
        help="Atari original (default) or hypothetical manual and automatic gearboxes",
    )
    parser.add_argument("--hazard-stage", type=int, choices=range(16), default=5)
    parser.add_argument("--column", type=int, choices=range(4), default=1)
    parser.add_argument(
        "--clock", type=int, choices=range(256), default=0, metavar="BYTE"
    )
    parser.add_argument(
        "--sound-bus", action="store_true", help="Show live T-11 audio requests"
    )
    parser.add_argument(
        "--mute", action="store_true", help="Start with driving sounds off"
    )
    start = parser.add_mutually_exclusive_group()
    start.add_argument(
        "--players",
        type=int,
        choices=(1, 2, 3),
        help="Start at selection with this many local players",
    )
    start.add_argument(
        "--quick-start", action="store_true", help="Go directly to course selection"
    )
    start.add_argument(
        "--initials-test",
        action="store_true",
        help="Try the initials screen with 9550 points, without saving",
    )
    parser.add_argument("--no-hazards", action="store_true")
    parser.add_argument(
        "--rescue", action="store_true", help="Open the helicopter replay"
    )
    parser.add_argument("--inspect-gates", action="store_true")
    parser.add_argument("--inspect-hazards", action="store_true")
    parser.add_argument(
        "--practice", action="store_true", help="Start directly on a study circuit"
    )
    parser.add_argument("--slot", type=int, choices=range(8))
    parser.add_argument("--level", type=int, choices=range(16))
    parser.add_argument("--rom", type=Path, default=source_path())
    parser.add_argument("--cost", type=int, choices=(2, 3, 4, 5), default=3)
    parser.add_argument("--mouse", action="store_true")
    parser.add_argument(
        "--sensitivity", type=int, default=6, help="Mouse pixels per steering count"
    )
    parser.add_argument(
        "--music",
        nargs="?",
        const=0x28,
        type=lambda v: int(v, 16),
        help="Open the local sound board, optional hexadecimal command",
    )
    parser.add_argument("--raw-audio", action="store_true",
                        help="Use the previous hard-panned engine mix and skid levels")
    parser.add_argument("--debug", action="store_true", help="Show the full diagnostic panel")
    display = parser.add_mutually_exclusive_group()
    display.add_argument("--windowed", dest="fullscreen", action="store_false")
    display.add_argument("--fullscreen", dest="fullscreen", action="store_true")
    parser.set_defaults(fullscreen=None)
    args = parser.parse_args()
    if not args.rom.exists():
        parser.error("Put ssprint.zip in assets or use --rom PATH")
    if args.music is not None:
        from sequencer import CUES

        if args.music not in CUES:
            parser.error("Choose one of " + ", ".join(f"{n:02X}" for n in CUES))
        from music_view import run

        return run(args.rom, args.music)
    from sound_view import Output
    pg.mixer.pre_init(48000, -16, 2, 512, allowedchanges=0)
    pg.init()
    from screen import Screen

    practice = (
        args.practice
        or args.slot is not None
        or args.level is not None
        or args.inspect_gates
        or args.inspect_hazards
        or args.rescue
        or args.gears != "atari"
    )
    debug = args.debug or practice or args.sound_bus or args.initials_test
    display = Screen(debug, args.fullscreen)
    frame = display.frame
    board = Board(args.rom)
    args.slot = args.slot or 0
    if args.level is None:
        args.level = 3
    player = (PlayerView if practice else Cabinet)(
        board,
        args.slot,
        args.level,
        args.cost,
        args.gears,
        None if args.no_hazards else args.hazard_stage,
        args.column,
        args.clock,
        args.inspect_hazards,
    )
    if args.inspect_gates:
        player.key(pg.K_F9)
    player.debug_panel = debug
    player.trace_sound = args.sound_bus
    if not practice:
        player.boot(
            Path(__file__).resolve().parents[1] / "assets" / "scores.bin",
            args.quick_start or bool(args.players),
            args.initials_test,
        )
        if args.players and args.players > 1:
            player.stations.begin(range(args.players), 0)
    player.mouse = args.mouse
    player.pixels = max(1, args.sensitivity)
    study = View(board, args.slot, args.level)
    from rescue_view import Replay

    rescue = Replay(player) if args.rescue else None
    view = rescue or player
    audio = Output(board, args.mute, desktop=not args.raw_audio)
    if not audio.channel:
        print("Audio unavailable. Press F1 to retry or use launchers/sound_check.bat.")
    notice = 0 if audio.channel and audio.enabled else pg.time.get_ticks() + 6000
    shop_due = 0
    replay = None
    clock = pg.time.Clock()
    debt = 0
    while True:
        dt = min(0.1, clock.tick(60) / 1000)
        for ev in pg.event.get():
            if (
                ev.type == pg.QUIT
                or ev.type == pg.KEYDOWN
                and ev.key == pg.K_ESCAPE
                and view is not replay
                and view is not rescue
                and not (view is player and (player.shop or player.compare))
            ):
                pg.quit()
                return
            if ev.type == pg.WINDOWFOCUSLOST:
                view.paused = True
                player.pending = 0
            if ev.type == pg.KEYDOWN:
                if ev.key == pg.K_F10 or (
                    ev.key in (pg.K_RETURN, pg.K_KP_ENTER)
                    and getattr(ev, "mod", 0) & pg.KMOD_ALT
                ):
                    if not getattr(ev, "repeat", False):
                        display.toggle()
                    continue
                if ev.key == pg.K_F1:
                    if audio.channel is None:
                        audio.enabled = True
                        audio.connect()
                    else:
                        audio.enabled = not audio.enabled
                    notice = pg.time.get_ticks() + 1600
                    continue
                # Keep study views and their panel shortcuts out of normal play.
                if not debug and ev.key in (pg.K_F2, pg.K_F4, pg.K_F8, pg.K_F9,
                                            pg.K_F12, pg.K_F11):
                    continue
                if ev.key in (pg.K_F12, pg.K_F8, pg.K_F2, pg.K_ESCAPE):
                    audio.stop()
                if ev.key == pg.K_F12 or (view is rescue and ev.key == pg.K_ESCAPE):
                    if rescue is None:
                        rescue = Replay(player)
                    view = player if view is rescue else rescue
                    player.pending = debt = 0
                elif ev.key == pg.K_F8 or (view is replay and ev.key == pg.K_ESCAPE):
                    if replay is None:
                        replay = HazardReplay(board)
                    view = player if view is replay else replay
                    player.pending = 0
                    debt = 0
                elif ev.key == pg.K_F2:
                    view = study if view is player else player
                    player.pending = 0
                else:
                    if view is player and ev.key == pg.K_PERIOD:
                        player.controls(pg.key.get_pressed())
                    view.key(ev.key)
            if view is player and not (player.shop or player.compare):
                if ev.type == pg.MOUSEMOTION and player.mouse and not player.paused:
                    player.pending += ev.rel[0]
                if ev.type == pg.MOUSEWHEEL:
                    player.trim = max(0, min(63, player.trim + 3 * ev.y))
        capture = (
            view is player
            and player.mouse
            and not (player.paused or player.shop or player.compare)
        )
        if capture != pg.event.get_grab():
            pg.event.set_grab(capture)
        pg.mouse.set_visible(not capture and (not display.fullscreen or view is not player or view.paused))
        if not view.paused:
            debt += dt * (1073741820 / 17867063 if isinstance(view, Cabinet) else 60) * view.rates[view.rate]
            keys = pg.key.get_pressed()
            while debt >= 1 and not view.paused:
                if view is player and not player.compare:
                    player.controls(keys)
                view.advance()
                debt -= 1
        else:
            debt = 0
        if view is player and player.shop and pg.display.get_active():
            shop_due += dt * 60
            while shop_due >= 1:
                player.shop_audio.advance()
                shop_due -= 1
        else:
            shop_due = 0
        audio.update(view, player, rescue)
        view.render(frame)
        if pg.time.get_ticks() < notice:
            target = frame if debug or view is not player else display.cabinet
            x = (target.get_width() - 310) // 2
            pg.draw.rect(target, INK, (x, 12, 310, 46))
            label(
                target,
                x + 20,
                22,
                (
                    "No audio · F1 to retry"
                    if not audio.channel
                    else "Sound on" if audio.enabled else "Sound off"
                ),
                26,
                GOLD,
            )
        if view.paused and view is player and not debug:
            pg.draw.rect(display.cabinet, INK, (432, 356, 160, 56))
            label(display.cabinet, 466, 371, "PAUSED", 30, GOLD)
        display.present(study=view is not player)


if __name__ == "__main__":
    try:
        main()
    except DataError as exc:
        raise SystemExit(str(exc))
