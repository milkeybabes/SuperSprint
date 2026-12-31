"""Motion-object overlays and the independent F12 replay."""

import pygame as pg
from drive import label, INK, WHITE, AQUA, GOLD, DIM, PAINT, png
from recovery import PENS
from gates import PENS as DOOR_PENS
from rescue_trace import run

RED = "#ff8979"


def paint(road, art, items, pens=PENS):
    for ref, x, y in items:
        for u, v, pen in art[ref]:
            road.fill(pens[pen], (2 * (x + u), 2 * (y + v), 2, 2))


def marker(road, point, col, r):
    x, y = [2 * j for j in point]
    pg.draw.circle(road, col, (x, y), r, 2)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        pg.draw.line(
            road, col, (x + r * dx, y + r * dy), (x + (r + 8) * dx, y + (r + 8) * dy), 2
        )


def live(view, road):
    for c in view.cars:
        r = c.rescue
        if r and r.retired is None:
            paint(road, view.b.rescue.art, r.objects(view.b.rescue))
            if c.car == 0 and r.carried:
                marker(road, r.destination, AQUA, 22)
                pg.draw.rect(road, INK, (337, 10, 350, 36), border_radius=6)
                label(road, 355, 19, "HELICOPTER    /    Controls suspended", 22, GOLD)


class Replay:
    rates = (0.25, 0.5, 1)
    rate = 1

    def __init__(self, player):
        self.b, self.sprites = player.b, player.sprites
        self.choose(0)

    def choose(self, n):
        self.case = run(self.b, n)
        self.n = n
        self.road = pg.transform.scale_by(
            png(self.b.tracks[self.case["slot"]]["pic"]), 2
        )
        self.seek(self.case["start"] + 46)

    def seek(self, tick):
        frames = self.case["frames"]
        self.i = min(len(frames) - 1, max(0, tick - frames[0]["t"]))
        self.paused = True

    def advance(self):
        self.i = min(len(self.case["frames"]) - 1, self.i + 1)
        if self.i == len(self.case["frames"]) - 1:
            self.paused = True

    def key(self, k):
        a = self.case
        if pg.K_1 <= k <= pg.K_5:
            self.choose(k - pg.K_1)
        elif k in (pg.K_SPACE, pg.K_F5):
            if self.i == len(a["frames"]) - 1:
                self.i = 0
            self.paused = not self.paused
        elif k in (pg.K_PERIOD, pg.K_COMMA):
            self.seek(a["frames"][self.i]["t"] + (1 if k == pg.K_PERIOD else -1))
        elif k == pg.K_r:
            self.i, self.paused = 0, False
        elif k == pg.K_HOME:
            self.seek(a["start"])
        elif k == pg.K_END:
            self.seek(a["release"])
        elif k in (pg.K_MINUS, pg.K_EQUALS):
            self.rate = max(0, min(2, self.rate + (1 if k == pg.K_EQUALS else -1)))

    def render(self, out):
        a = self.case
        f = a["frames"][self.i]
        t = f["t"]
        out.fill(INK)
        label(out, 20, 17, "HELICOPTER    /    RECOVERY", 35, WHITE)
        label(
            out,
            465,
            22,
            f"{self.n+1}    {a['title']}     /     Slot {a['slot']}     /     Car {a['car']+1}",
            24,
            GOLD,
        )
        label(
            out,
            1070,
            23,
            f"{'PAUSED' if self.paused else 'PLAYING'}    {self.rates[self.rate]:g}x    Tick {t}",
            21,
            AQUA,
        )
        road = out.subsurface((20, 64, 1024, 768))
        road.blit(self.road, (0, 0))
        paint(road, self.b.gate_tables.art, f["doors"], DOOR_PENS)
        x, y, h, s = f["pose"]
        pic = self.sprites[a["car"], h, s]
        road.blit(pic, pic.get_rect(center=(2 * x, 2 * y)))
        paint(road, self.b.rescue.art, f["items"])
        marker(road, a["origin"], RED, 32)
        marker(road, a["target"], AQUA, 21)
        p = out.subsurface((1060, 64, 280, 768))
        p.fill("#1b2935")

        def row(y, msg, col=WHITE, size=22):
            label(p, 14, y, msg, size, col)

        row(16, "CAR STATE", GOLD)
        row(46, f["state"].upper(), AQUA, 32)
        row(92, "Impact   /   " + a["reason"], RED)
        row(122, "Drop point   " + str(a["target"]), AQUA)
        row(149, "Heading   " + str(a["heading"]) + " of 32", DIM)
        row(191, "TWO OBJECTS", GOLD)
        row(225, f"Blast    {8+a['car']}     {max(0,f['blast'])} / 40")
        row(254, f"Rotor    {23+a['car']}   {max(0,f['rotor'])} / 101")
        row(285, f"{a['direction']}     3 pixels per tick", DIM)
        row(335, "FLIGHT LOG", GOLD)
        for j, (key, name) in enumerate(
            [
                ("start", "Impact"),
                ("release", "Controls return"),
                ("end", "Rotor removed"),
            ]
        ):
            row(370 + 31 * j, f"{a[key]:03}      {name}", AQUA if t >= a[key] else DIM)
        row(497, "WHAT TO WATCH", GOLD)
        import textwrap

        explanation = {
            "Approach": "The car is still driving. Red marks the coming crash. Aqua marks the return point.",
            "Carried": "The smoke stays behind. The helicopter and car move together until the car crosses the aqua target.",
            "Fly-out": "The car can steer again. The helicopter keeps going until its own counter expires.",
            "Complete": "The helicopter has left the object list. Its car has already returned to the race.",
        }[f["state"]]
        for j, line in enumerate(textwrap.wrap(explanation, 29)):
            row(530 + 23 * j, line, WHITE, 20)
        for j, line in enumerate(textwrap.wrap(a["note"], 32)):
            row(674 + 22 * j, line, DIM, 19)
        pg.draw.rect(out, "#425566", (20, 837, 1320, 4))
        pg.draw.rect(out, AQUA, (20, 837, 1320 * self.i // (len(a["frames"]) - 1), 4))
        label(
            out,
            20,
            849,
            "1   Straight      2   Jump      3   Opposite side      4   Upper wall      5   Bridge fall             Home   Impact       End   Release",
            22,
        )
        label(
            out,
            20,
            874,
            "Space   Play / pause       R   Replay       , / .   Step       - / +   Speed       F12   Return to practice",
            20,
            AQUA,
        )
