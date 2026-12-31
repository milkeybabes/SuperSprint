"""Race boundaries in T-11 update counts. Keeps render rate out of the clock."""

from dataclasses import dataclass
from struct import unpack_from
from hazards import sprite
from palette import object_pens, colour, program

READY = 45  # 89A8, BB2E
HOLD = 180  # 8C84..8C98
ADVANCES = 50  # B88C
FRAMES = 10  # 5384..5396 inclusive
GREEN, WHITE, CHECKER = range(3)


def flag_origin(rom, slot):
    # B7E2, B7E8. Object coordinates carry six fractional bits.
    x, y = (unpack_from("<H", rom, base + 2 * slot)[0] for base in (0x74F4, 0x7504))
    return x >> 6, 384 - (y >> 6)


def flag_pixels(b, kind, frame):
    pair = program(b.chip)
    pens = object_pens(pair, 0)
    # B7F8..B814. Raw sprite pens 15 and 11 reach 1000 and 1002.
    pens[15] = tuple(colour((0x0B0F, 0xFFFF, 0x000F)[kind]))
    pens[11] = tuple(colour(0x0B0F if kind == GREEN else 0xFFFF))
    return [(x, y, pens[k]) for x, y, k in sprite(b.chip, pair, 0x5384 + 2 * frame)]


@dataclass
class Sequence:
    phase: int = 0
    ready: int = READY
    kind: int = GREEN
    advances: int = 0
    final_lap: bool = False

    @property
    def frame(self):
        if self.ready or self.advances >= ADVANCES:
            return None
        return self.advances % FRAMES

    def wait(self, game):
        # 89A0..89EE. Leave-selection was sent before this wait. The sound
        # board runs throughout it, but no driver receives a throttle update.
        self.ready -= 1
        if not self.ready:
            audio = game.p.audio
            for i, c in enumerate(game.p.cars):
                if c.player:
                    audio.send(audio.rom[0x751C + 2 * i], f"Engine P{i+1}")

    def wave(self):
        # 8E4A increments the divider before B872 samples its two low bits.
        self.phase = (self.phase + 1) & 3
        if self.phase == 1 and self.advances < ADVANCES:
            self.advances += 1

    def drive(self, game):
        self.update(game.p.cars, game.p.audio.winner is not None)

    def update(self, cars, finished):
        self.wave()
        if finished:
            self.kind, self.advances = CHECKER, 0
            # 603E..6066 clears temporary movement state. A978 skips cars
            # in the finish hold, while other objects can still be drawn.
            for c in cars:
                c.route = 0
                c.ramp = False
                c.hit.response = c.hit.partner = 0
                c.hit.slide = None
        elif not self.final_lap and any(c.laps == 3 for c in cars):
            # 5C06..5C22 uses a single latch shared by all four cars.
            self.final_lap = True
            self.kind, self.advances = WHITE, 0

    def draw(self, display, s, game):
        if self.ready > READY:
            return
        if self.ready:
            display.message(s, 1, display.ink(4))
            display.text(s, 144, 752, str(game.course + 1), display.ink(4))
            display.message(s, 0x43, display.ink(4), True)
            return
        if self.frame is not None:
            key = ("race_flag", self.kind, self.frame)
            if key not in display.cache:
                import pygame as pg

                image = pg.Surface((48, 32), pg.SRCALPHA)
                for x, y, ink in flag_pixels(display.b, self.kind, self.frame):
                    image.set_at((x, 32 + y), ink)
                display.cache[key] = pg.transform.scale_by(image, 2)
            x, y = flag_origin(display.b.sound_map, game.slot)
            s.blit(display.cache[key], (2 * x, 2 * (y - 32)))
        game.board.draw(display, s, game)


def lesson(b):
    """Each teaching frame uses the same pen data as the live flag object."""
    return dict(
        origins=[flag_origin(b.sound_map, i) for i in range(8)],
        frames=[
            [
                [
                    [x, 32 + y, "#" + bytes(rgb).hex()]
                    for x, y, rgb in flag_pixels(b, k, f)
                ]
                for f in range(FRAMES)
            ]
            for k in range(3)
        ],
        engines=list(b.sound_map[0x751C:0x7522:2]),
    )
