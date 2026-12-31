"""Race alpha layer. Coordinates below count 8-pixel character cells."""

from dataclasses import dataclass, field
from palette import colour


@dataclass
class Scoreboard:
    # C382..C9AC. The original leaves the numbers in character RAM between
    # refreshes. Capture values on simulation ticks even when drawing is skipped.
    numbers: list = field(default_factory=lambda: [(0, 0)] * 4)
    phase: int = 0
    demo: bool = False
    blank: int | None = None

    def update(self, game, tick):
        self.phase = tick & 255
        # C4D0..C55E compares progress strictly, so the first tied car wins.
        # Messages 26..29 erase the score field for half a refresh period.
        if self.phase & 31 == 16:
            lead = max(range(4), key=lambda i: game.p.cars[i].progress)
            self.blank = lead if game.p.cars[lead].player or self.phase < 128 else None
        if self.phase & 31:
            return
        self.blank = None
        for seat, car in enumerate(game.p.cars):
            # DC0 stores tens. C17A clears at 65000 and 80D2 multiplies by ten.
            tens = game.scores[seat] // 10
            self.numbers[seat] = (10 * tens if 0 <= tens < 65000 else 0, car.laps)

    def rows(self, game):
        m = game.seats
        racing = set() if self.demo else (m.racing if m else {0})
        for seat in range(4):
            if seat == 3 and self.demo:
                return
            if seat in racing:
                yield "car"
            elif seat == 3:
                yield "drone"
            elif m and seat in m.waiting:
                yield "credit" if self.phase >= 128 else "waiting"
            elif game.p.stations and game.p.stations.credit(seat):
                yield "credit" if self.phase >= 128 else "start"
            elif self.phase >= 192:
                yield "coin"
            else:
                yield "drone"

    def draw(self, display, s, game):
        rom = display.b.sound_map
        display.message(s, 1, display.ink(4))
        display.text(s, 9 * 16, 47 * 16, str(game.course + 1), display.ink(4))
        if self.demo:
            # 83FC adds six outside the title. 66 centres the price.
            display.message(s, 0x66, display.ink(4))
        for i, kind in enumerate(self.rows(game)):
            ink = race_ink(display, i)
            if kind == "credit" or (self.demo and kind == "start"):
                phase = getattr(game, "prompt_phase", self.phase) if self.demo else self.phase
                station_prompt(display, s, game.p.stations, i, phase, ink)
                continue
            if kind in ("coin", "start", "waiting"):
                # C058 moves the wide prompt one character left.
                a, b = {"coin": (9, 11), "start": (10, 12), "waiting": (13, 14)}[kind]
                x = rom[0x78FA + i] - 1
                display.message(s, a, ink, True, at=(x, 0))
                display.message(s, b, ink, True, at=(x + (kind == "waiting"), 2))
                continue
            if i == 3:
                display.message(s, 0x24, ink)
                display.message(s, 0x25, ink)
            else:
                display.message(s, (0x19 if kind == "car" else 0x21) + i, ink)
            y, x = rom[0x7902 + 2 * i : 0x7904 + 2 * i]
            score, laps = self.numbers[i]
            if i != self.blank:
                number(display, s, x, y, score, ink)
            number(display, s, rom[0x78FE + i], y, laps, ink)


def station_prompt(display, s, stations, seat, phase, ink):
    # A93E and C3B0 share C28A/C2D2. C02C starts one cell
    # farther right than C058 to centre the shorter word PRESS.
    credits = stations.credit(seat)
    if not credits:
        return
    rom = display.b.sound_map
    x = rom[0x78FA + seat]
    if phase < 128:
        display.message(s, 2, ink, True, at=(x, 0))
        display.message(s, 3, ink, True, at=(x, 2))
    else:
        display.message(s, 15, ink, True, at=(x - 1, 1))
        number(display, s, rom[0x790A + seat], 1, min(9, credits), ink)


def race_ink(display, seat):
    # BF6C..BFB6 patches the bright and intermediate pens on racing pages.
    ink = display.ink(seat)
    if seat == 3:
        return ink
    pair = ((0x00D8, 0x00DF), (0xD008, 0xD00F), (0x990C, 0xFF0C))[seat]
    return ink[:2] + tuple(tuple(colour(v)) for v in pair)


def number(display, s, x, y, value, ink):
    # 99C0..9B18 skips leading zeroes, with the units digit always drawn.
    # 98DC expands one digit to four consecutive 8 x 8 glyphs.
    for ch in f"{value:,}":
        if ch == ",":
            s.blit(display.glyph(0x7D, ink), (16 * x, 16 * (y + 1)))
            x += 1
        else:
            base = 1 + 4 * int(ch)
            for j in range(4):
                s.blit(
                    display.glyph(base + j, ink), (16 * (x + j % 2), 16 * (y + j // 2))
                )
            x += 2
