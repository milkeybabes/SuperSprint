"""Menu backgrounds, original text characters and the explanatory side panel."""

import pygame as pg
from drive import label, INK, AQUA, WHITE, DIM, GOLD
from cabinet_art import bitmap

PANEL = "#1b2b37"
BLUE = "#82caff"
LIGHT = "#fff1bd"
NAMES = ("HIGHER TOP SPEED", "SUPER TRACTION", "TURBO ACCELERATION", "INCREASE SCORE")
TITLES = {
    "select": "Choose a track",
    "results": "Winner’s Circle",
    "shop": "Spanner shop",
    "payment": "Applying upgrade",
    "continue": "Continue",
    "return": "Next race",
    "over": "Game over",
}


from alpha_text import AlphaText


class Display(AlphaText):
    def __init__(self, b):
        self.b = b
        self.cache = {}
        self.font = {}
        self.pair = bytearray(65536)
        self.pair[::2], self.pair[1::2] = b.chip[329], b.chip[325]

    def background(self, page, ranks=None, highlight=None, humans=(0,)):
        key = page, ranks, highlight, humans
        if key not in self.cache:
            raw = bitmap(
                self.b, page, ranking=ranks, highlight=highlight, humans=humans
            )
            pic = pg.image.frombytes(raw, (512, 384), "RGB")
            self.cache[key] = pg.transform.scale_by(pic, 2)
        return self.cache[key]

    def glyph(self, k, colour):
        key = k, colour
        if key not in self.font:
            pic = pg.Surface((16, 16), pg.SRCALPHA)
            data = self.b.chip[118][k * 16 : k * 16 + 16]
            for i, v in enumerate(data):
                for j in range(4):
                    pen = (v >> (3 - j) & 1) + 2 * (v >> (7 - j) & 1)
                    if pen:
                        pg.draw.rect(
                            pic,
                            (
                                colour
                                if isinstance(colour, tuple) and len(colour) == 4
                                else (None, "#101420", "#66839c", colour)
                            )[pen],
                            ((i % 2 * 4 + j) * 2, i // 2 * 2, 2, 2),
                        )
            self.font[key] = pic
        return self.font[key]

    def wheel(self, s, seat, heading):
        from palette import wheel_pixels

        key = ("wheel", seat, heading)
        if key not in self.cache:
            img = pg.Surface((80, 80), pg.SRCALPHA)
            for x, y, col in wheel_pixels(
                self.b.chip, self.pair, self.b.sound_map, seat, heading
            ):
                img.set_at((x - 216, y - 168), col)
            self.cache[key] = pg.transform.scale_by(img, 2)
        s.blit(self.cache[key], (432, 336))

    def select(self, s, g):
        hl = g.course if g.age % 8 < 4 else None
        s.blit(self.background(22, highlight=hl), (0, 0))
        seat = g.seats.selector if g.seats else 0
        for i in (g.seats.racing if g.seats else [0]):
            x = 16 * self.b.sound_map[0x78FA + i]
            self.text(s, x, 0, " PREPARE ", self.ink(i), True)
            self.text(s, x, 48, " TO RACE ", self.ink(i), True)
        for n in (0x34 + seat, 0x39, 0x3A):
            self.message(s, n, self.ink(seat))
        for j in range(2):
            self.message(s, 0x3B + (g.course & 6) + j, self.ink(5))
        self.wheel(s, seat, g.dial.heading)
        if g.counter < 5:
            self.text(s, 500, 365, str(g.counter), GOLD)

    def results(self, s, g):
        from podium import draw_results

        draw_results(self,s,g)

    def shop(self, s, g):
        s.blit(self.background(19), (0, 0))
        h = g.p.cars[g.buyer].player
        self.message(s, 0x4B + g.buyer, g.p.colours[g.buyer], True)
        self.message(s, 0x4E, WHITE, True)
        k = g.item if g.state == "payment" else g.choice
        for i, (x, y) in enumerate(((536, 223), (53, 223), (53, 432), (536, 432))):
            active = k == i
            full = i < 3 and h.tune[i] >= 5
            rect = pg.Rect(x, y, 430, 191)
            pg.draw.rect(
                s,
                GOLD if active else "#5b5474",
                rect,
                5 if active else 2,
                border_radius=8,
            )
            for m in range(2):
                self.message(
                    s,
                    (0x52, 0x50, 0x54, 0x56)[i] + m,
                    DIM if full else GOLD if active else WHITE,
                    True,
                )
            label(s, x + 13, y + 12, i + 1, 24, GOLD)
            if i < 3:
                for z in range(5):
                    pg.draw.rect(
                        s,
                        AQUA if z < h.tune[i] else "#58466a",
                        (x + 47 + z * 66, y + 157, 56, 10),
                    )
            else:
                label(s, x + 95, y + 147, f"{g.price*500} DISPLAY POINTS", 22, AQUA)
        self.wheel(s, g.buyer, g.dial.heading)
        self.text(
            s,
            130,
            683,
            f"WRENCHES  {h.spanners}     COST  {g.price}     TIMER  {g.counter:02}",
            LIGHT,
        )

    def offer(self, s, g):
        s.blit(self.background(20), (0, 0))
        self.text(
            s, 290, 100, "GAME OVER" if g.state == "over" else "CONTINUE", GOLD, True
        )
        if g.state == "continue":
            if g.entry and not g.credits:
                e = g.entry
                pg.draw.rect(s, PANEL, (258, 267, 508, 175), border_radius=12)
                self.text(
                    s, 312, 224, f"RANK {e.rank+1:02}    SCORE {g.scores[0]:05}", LIGHT
                )
                self.text(s, 288, 284, "ENTER INITIALS", AQUA, True)
                for i in range(3):
                    x = 400 + i * 96
                    if i < len(e.name):
                        self.text(s, x, 372, e.name[i], WHITE, True)
                    elif i == len(e.name):
                        if e.choice == 26:
                            label(s, x - 12, 372, "DEL", 34, GOLD)
                        else:
                            self.text(s, x, 372, e.letter, GOLD, True)
                    pg.draw.line(
                        s,
                        GOLD if i == len(e.name) else DIM,
                        (x - 5, 418),
                        (x + 38, 418),
                        3,
                    )
                self.text(s, 312, 504, "OR PRESS 5 TO CONTINUE")
            else:
                self.text(s, 225, 235, "PRESS 5 FOR CREDIT   ENTER TO RACE")
            self.text(
                s,
                348,
                699,
                f"CREDITS {g.credits:02}   TIME {max(0,g.counter-1):02}",
                LIGHT,
            )
        elif g.state == "over":
            self.text(s, 344, 230, f"FINAL SCORE  {g.scores[0]:05}", LIGHT)
            self.text(s, 298, 699, "ENTER TO CHOOSE A NEW TRACK")
        else:
            self.text(s, 365, 690, "GET READY", LIGHT, True)

    def side(self, s, g):
        s.fill(PANEL)
        if g.p.trace_sound:
            from sound_view import panel

            panel(s, g.p.audio)
            return

        def row(y, title, value):
            label(s, 18, y, title, 19, DIM)
            label(s, 18, y + 23, value, 27, WHITE)

        label(s, 18, 22, "T-11   /   CABINET", 24, GOLD)
        if g.state == "select":
            row(
                81,
                "WHEEL HEADING   /   32",
                f"{g.dial.heading:02}    {g.dial.heading*11.25:g} degrees",
            )
            row(159, "COURSE   /   ROM SLOT", f"{g.course+1}    /    {g.slot}")
            row(
                237,
                "DIFFICULTY",
                ("Easy", "Medium", "Hard", "Very hard")[g.course // 2],
            )
            row(315, "STARTING SPANNERS", g.course // 2)
            row(393, "HAZARD PROGRESS", g.course // 2 if g.hazards else "Disabled")
            row(471, "RIVAL SETTING", g.course // 4)
            row(549, "SELECTION COUNT", g.counter)
            note = "Four wheel headings select each circuit. Try pointing the car straight up, then turn one sector clockwise."
        elif g.state == "results":
            row(74, "YOUR SCORE", f"{g.scores[0]:05}")
            for j, r in enumerate(g.rows):
                y = 153 + j * 90
                label(
                    s,
                    18,
                    y,
                    f"{j+1}   " + ("YOU" if not r.car else "DRONE " + str(r.car + 1)),
                    22,
                    GOLD if not r.car else AQUA,
                )
                label(
                    s,
                    18,
                    y + 26,
                    f"Progress {g.records[r.car].progress}     Laps {g.records[r.car].laps}",
                    19,
                )
                label(
                    s,
                    18,
                    y + 48,
                    f"Avg {r.average/10:.1f} s      Best "
                    + (f"{r.best/10:.1f} s" if r.best else "—"),
                    19,
                    DIM,
                )
            row(535, "TALLY PASSES", f"{g.passes} / 101")
            note = "Progress decides the order. Each tally includes zero. The score gets ten more than each counter shows."
        else:
            row(84, "RACE", g.round)
            row(164, "SCORE", g.scores[0])
            row(244, "SPANNERS", g.p.driver.spanners)
            if g.state in ("shop", "payment"):
                row(324, "NEXT COURSE", g.course + 1)
                row(404, "CHOICE", NAMES[g.choice if g.state == "shop" else g.item])
                row(484, "HEADING", g.dial.heading)
                note = "One purchase per visit. Each deduction adds 500 points if you choose score. Full upgrades cannot be bought again."
            else:
                if not g.entry or g.credits:
                    row(324, "CREDITS", g.credits)
                note = "The highest placed computer car sets the cut. Beat it to go through without a credit."
        if g.entry and not g.credits:
            row(324, "LEFT  /  RIGHT", f"{g.entry.left}   /   {g.entry.right}")
            row(404, "LETTER CODE  /  HEX", f"{65+g.entry.choice:02X}")
            row(484, "SCORE IN TENS", g.entry.score)
            note = "Seven wheel samples move one letter. Turn left from A for delete. Release the pedal fully between letters."
        lines = [""]
        for word in note.split():
            if len(lines[-1]) + len(word) > 29:
                lines.append("")
            lines[-1] = (lines[-1] + " " + word).strip()
        for i, l in enumerate(lines):
            label(s, 18, 621 + 22 * i, l, 20, AQUA)

    def draw(self, out, g):
        out.fill(INK)
        label(out, 20, 16, "SUPER SPRINT", 38)
        label(out, 250, 23, TITLES[g.state].upper(), 26, AQUA)
        label(
            out,
            850,
            23,
            (
                "PAUSED"
                if g.p.paused
                else f"ROUND  {g.round:02}   {g.p.rates[g.p.rate]:g}x"
            ),
            24,
            GOLD,
        )
        label(out, 1070, 23, "PLAYER 1   /   BLUE", 24, BLUE)
        s = out.subsurface((20, 64, 1024, 768))
        if g.state == "select":
            self.select(s, g)
        elif g.state == "results":
            self.results(s, g)
        elif g.state in ("shop", "payment"):
            self.shop(s, g)
        else:
            self.offer(s, g)
        self.side(out.subsurface((1060, 64, 280, 768)), g)
        helptext = {
            "select": "Left / Right   Turn wheel       1–8   Pick course       Up or Enter   Start race       M   Trackball",
            "results": "The totals count up automatically. First place advances to the next course.",
            "shop": "Left / Right   Turn wheel       1–4   Pick item       Up or Enter   Buy",
            "payment": "Watch each spanner leave the bank before the next race.",
            "continue": "5   Insert credit       Enter   Continue",
            "over": "Enter   New game",
            "return": "Credit accepted",
        }
        if g.state == "select":
            helptext["select"] = (
                "1–8   Course      Left / Right   Wheel      Enter   Race      F6   Add red      F7   Add yellow"
            )
        if g.entry and not g.credits:
            helptext["continue"] = (
                "Left / Right   Choose letter       Up or Enter   Accept       Left from A   Find DEL       5   Credit for continue"
            )
        label(out, 20, 844, helptext[g.state], 23)
        label(
            out,
            20,
            872,
            "F1   Sound      F5   Pause      F11   Sound bus      Esc   Exit",
            19,
            DIM,
        )
