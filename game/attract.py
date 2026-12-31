"""Attract dispatcher, 8650..8766. Setup phases run at the screen boundary."""

import pygame as pg
from drive import View, label, INK, AQUA, GOLD, WHITE, DIM
from race_audio import Requests
from records import Scores
from cabinet_view import PANEL, LIGHT


class Attract:
    def __init__(self, p, path, quick=False, trial=False):
        self.p = p
        g = p.game
        g.book = Scores(p.b, None if trial else path)
        self.course = self.visits = 0
        self.prompt_phase = 0
        self.demo = None
        self.drive_clock = 0
        self.road_samples = [0] * 4
        self.wallets = [0] * 4
        self.directions = [True] * 3  # 85C2 seeds 0E62 once at boot.
        # 8570 seeds DC8 with 1000 units of ten points per station.
        self.last_scores = [10000] * 4
        self.trial = trial
        if trial:
            g.level = g.stage = 0
            g.scores[0] = 9550
            g.offer()
            p.audio.pending.clear()
            p.audio.history.clear()
            p.audio.send(0x3A, "Continue offer")
        elif not quick:
            p.audio = Requests()
            self.title()

    def page(self, phase, timer):
        self.phase, self.timer = phase, timer
        self.prompt_phase = 0
        self.p.game.state = "attract"
        self.p.game.confirm = False

    def title(self):
        self.page(3, 240)

    def scores(self):
        self.visits = (self.visits + 1) % 5
        self.table = self.p.game.book.rows()
        self.page(5, 200)

    def grid(self):
        self.course = (self.course + 1) % 8
        slot = self.p.game.t.slots[self.course]
        if self.demo is None:
            self.demo = View(self.p.b, slot, 3)
            self.demo.trails = False
            self.demo.colours = self.p.colours
            # View builds the four attract colours including the green drone.
            self.demo.demo_mode = True
        else:
            self.demo.reset(slot)
        # There is no human owner to supply the working terrain in a demo.
        # Build a fresh set of door timers and collision cells for this grid.
        from gates import Gates
        from track_updates import Updates

        self.demo.demo_track = Updates(gates=Gates(self.p.b, slot), held=self.wallets)
        self.demo.demo_track.gates.bind_directions(self.directions)
        # 8E42..8E76. 0514 runs across grids. 01B4 and 0E7F
        # restart, but the last four road addresses remain in 0E2E.
        self.demo.demo_track.gates.step(self.drive_clock)
        self.demo.race_clock_offset = self.drive_clock + 1
        for car in self.demo.cars:
            car.laps = 2
            car.cabinet_timing = True
            car.pending_cell = self.road_samples[car.car]
        from scoreboard import Scoreboard

        # C1C0 reads the last score rather than the demo car's progress.
        self.demo.stations = self.p.stations
        from types import SimpleNamespace

        self.demo_game = SimpleNamespace(
            p=self.demo, seats=None, scores=self.last_scores, course=self.course
        )
        from race_sequence import Sequence

        # 8998 skips the ready wait in the demonstration.
        self.sequence = Sequence(ready=0)
        self.demo_game.slot = self.demo.slot
        self.board = self.demo_game.board = Scoreboard(demo=True)
        self.board.update(self.demo_game, 0)
        self.page(1, 0)

    def advance(self):
        self.p.audio.tick += 1
        self.prompt_phase = (self.prompt_phase + 1) & 255
        if self.phase == 1:
            if self.timer:
                if self.timer == 1:
                    self.road_samples = [c.pending_cell for c in self.demo.cars]
                    self.drive_clock = (self.drive_clock + self.demo.time + 179) & 255
                    self.title()
                    return
                age = self.demo.time + 180 - self.timer
                tick = self.drive_clock + age
                if self.demo.demo_track.foreground_due(age):
                    self.demo.demo_track.gates.step(tick)
                for car in self.demo.cars:
                    car.finish_probe(self.p.b, self.demo.slot, tick, self.demo.demo_track)
                self.sequence.wave()
                self.board.update(self.demo_game, age)
                self.timer -= 1
            else:
                self.board.update(self.demo_game, self.demo.time)
                # 8B44 scans laps before D4D6 advances the checkpoint.
                done = any(c.laps == 4 for c in self.demo.cars)
                self.demo.advance()
                if self.demo.time >= 61 * 211:
                    self.demo.cars[3].laps = 4
                self.sequence.update(self.demo.cars, done)
                if done:
                    for car in self.demo.cars:
                        car.x, car.y = car.origin or (car.x, car.y)
                    self.timer = 179
        else:
            self.timer -= 1
            if not self.timer:
                if self.phase == 3:
                    self.scores()
                else:
                    self.grid()

    def draw_table(self, s, d):
        s.blit(d.background(24), (0, 0))
        d.message(s, 0x5F, LIGHT, True)
        for i, (units, name) in enumerate(self.table):
            x, y = (
                (392, 216 + 32 * i)
                if i < 3
                else (88 + 304 * ((i - 3) // 9), 448 + 32 * ((i - 3) % 9))
            )
            if i < 3:
                d.text(s, x, y, f"{i+1:2}  {units*10:6}  {name}", GOLD)
            else:
                d.text(
                    s, x, y, f"{i+1:2}  {units*10:6}  {name}", WHITE if i % 2 else AQUA
                )
        d.message(s, 0x66)

    def draw(self, out):
        p = self.p
        g = p.game
        d = p.display
        s = out.subsurface((20, 64, 1024, 768))
        out.fill(INK)
        if self.phase == 1:
            self.demo.render(out)
            self.demo_game.prompt_phase = self.prompt_phase
            self.sequence.draw(d, s, self.demo_game)
            out.fill(INK, (0, 0, 1360, 64))
            out.fill(INK, (0, 832, 1360, 64))
            name = "DEMO RACE"
            details = [
                ("COURSE  /  ROM SLOT", f"{self.course+1}   /   {self.demo.slot}"),
                ("RACE TICKS", self.demo.time),
            ]
            details += [
                (f"CAR {c.car+1}    /    LAPS", f"{c.laps}    /    4")
                for c in self.demo.cars
            ]
            hint = [
                "All four cars steer themselves.",
                "Each starts with two laps",
                "already on the counter.",
            ]
        elif self.phase == 3:
            name = "TITLE"
            s.blit(d.background(21), (0, 0))
            yellow = d.ink(2)
            s.blit(d.glyph(0x86, yellow), (640, 752))
            d.text(s, 656, 752, " 1986  ATARI GAMES", yellow)
            d.message(s, 0x60, yellow)
            details = [
                ("SCREEN  /  HEX", "15"),
                ("PALETTE PAGE", 2),
                ("PLAYFIELD", "512 × 384 pixels"),
                ("NEXT", "Scores" if self.visits != 4 else "Design team"),
            ]
            hint = [
                "The red car is part of the",
                "background. The small print",
                "uses separate characters.",
            ]
        elif self.visits:
            name = "RACING TEAM"
            self.draw_table(s, d)
            details = [
                ("SCREEN  /  HEX", "18"),
                ("VISIT", f"{self.visits} of 5"),
                ("LAST PLACE", self.table[-1][0] * 10),
                ("FIRST QUALIFYING SCORE", self.table[-1][0] * 10 + 10),
            ]
            hint = [
                "The 6502 stores 30 scores.",
                "It sorts a copy each time",
                "the T-11 asks for the list.",
            ]
        else:
            name = "DESIGN TEAM"
            s.fill("#090e24")
            for i in range(0x6C, 0x79):
                d.message(s, i, GOLD if i < 0x70 else WHITE, i < 0x70)
            details = [
                ("VISIT", "5 of 5"),
                ("TEXT INDEX  /  HEX", "6C – 78"),
                ("ROUTINE  /  HEX", "5FA6"),
            ]
            hint = [
                "Every fifth visit replaces",
                "the ranking table with the",
                "team behind the game.",
            ]
        if self.phase != 1:
            from scoreboard import station_prompt
            for seat in range(3):
                station_prompt(d, s, p.stations, seat, self.prompt_phase, d.ink(seat))
        label(out, 20, 16, "SUPER SPRINT", 38)
        label(out, 249, 23, "ATTRACT    /    " + name, 26, AQUA)
        label(
            out,
            790,
            23,
            (
                "PAUSED"
                if p.paused
                else "CREDITS   "
                + "   ".join(str(p.stations.credit(i)) for i in range(3))
            ),
            25,
            GOLD,
        )
        label(
            out,
            1070,
            23,
            (
                "PRESS START"
                if any(p.stations.credit(i) for i in range(3))
                else "INSERT COIN"
            ),
            25,
            GOLD,
        )
        side = out.subsurface((1060, 64, 280, 768))
        side.fill(PANEL)
        label(side, 18, 22, "T-11    /    0199", 25, GOLD)
        for i, (key, val) in enumerate(
            [("PHASE   /   TICKS LEFT", f'{self.phase}    /    {self.timer or "live"}')]
            + details
        ):
            label(side, 18, 78 + 74 * i, key, 19, DIM)
            label(side, 18, 100 + 74 * i, val, 26, WHITE)
        for i, line in enumerate(hint):
            label(side, 18, 612 + 22 * i, line, 20, AQUA)
        label(
            side,
            18,
            729,
            g.book.warning
            or ("Test • RAM only" if self.trial else "0198 = 1    /    demo muted"),
            19,
            GOLD,
        )
        if p.trace_sound:
            from sound_view import panel

            panel(side, p.audio)
        label(
            out,
            20,
            844,
            "5 / 6 / 7   Credit for blue / red / yellow      1 / 2 / 3   Start      F5   Pause      + / −   Speed      F11   Sound bus      Esc   Exit",
            23,
        )
        label(
            out,
            20,
            872,
            "The first driver chooses the circuit. At selection, use F6 to add red or F7 to add yellow.",
            20,
            DIM,
        )
