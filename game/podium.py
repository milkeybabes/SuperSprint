"""Winner's Circle. Addresses in comments use T-11 hexadecimal."""

from struct import unpack_from
import pygame as pg
from hazards import sprite
from palette import colour
from scoreboard import race_ink, number


def word(data, addr):
    return unpack_from("<H", data, addr)[0]


def objects(d, s, g, humans):
    # CB82..CC32 samples BE12. Use the local finish tick for 0185 and a
    # fresh table cursor because the Python cabinet has no global IRQ clock.
    rom = d.b.sound_map
    pair = d.pair
    phase = g.p.time + 180
    elapsed = max(0, g.age - 332)

    def sample(n):
        return (rom[0x78C6 + (n + 1) % 17] + phase) & 3

    # CABC selects page 3. CB34 changes two pens to match the winning car.
    winner = g.rows[0].car
    words = list(unpack_from("<16H", pair, 0x4648))
    base = 0x4A48 if winner in humans else 0x4A68
    words[2], words[3] = unpack_from("<HH", pair, base + 8 * winner)

    def draw(index, ref):
        key = ("crowd", ref, base, winner)
        if key not in d.cache:
            pixels = sprite(d.b.chip, pair, ref)
            pic = pg.Surface((128, 128), pg.SRCALPHA)
            for x, y, k in pixels:
                pic.set_at(
                    (x, 128 + y), tuple(colour(words[(k >> 2) | ((k & 3) << 2)]))
                )
            d.cache[key] = pg.transform.scale_by(pic, 2)
        x, y = unpack_from("<HH", pair, 0x5478 + index * 4)
        s.blit(d.cache[key], (2 * (x >> 6), 2 * (384 - (y >> 6) - 128)))

    fourth = g.rows[3].car in humans
    if fourth:
        kind = sample(0)
        address = word(pair, 0xB5CA + 2 * kind)
        steps = max(0, elapsed - 1) // rom[0x7C36 + kind]
        # 9FCE follows a tagged loop for 0 and 1. 66C2 stops the other two.
        if kind < 2:
            steps %= (11, 7)[kind]
        else:
            steps = min(30, steps)
        draw(12, address + 2 * steps)
    for i in range(16):
        delay = 3 + sample(i + int(fourth))
        draw(13 + i, 0x5514 + 2 * ((elapsed // delay) % 4))


def draw_results(d, s, g):
    rom = d.b.sound_map
    humans = tuple(sorted(g.seats.racing)) if g.seats else (0,)
    s.blit(d.background(23, tuple(r.car for r in g.rows), humans=humans), (0, 0))
    objects(d, s, g, humans)
    black = d.ink(7)

    def glyphs(x, y, first, length=1):
        for i in range(length):
            s.blit(d.glyph(first + i, black), ((x + i) * 16, y * 16))

    for r in g.rows:
        # 6308..6324 writes the place in the colour of the car.
        d.message(s, 0x46 + r.rank, race_ink(d, r.car))
        x = word(rom, 0x7970 + 2 * r.rank)
        y = word(rom, 0x7978 + 2 * r.rank)
        glyphs(x + 10, y, 0xCA, 3)
        for line, value in ((3, r.average), (5, r.best)):
            # 6068 prints seconds, character FF, tenths, then the two suffix tiles.
            secs, tenth = divmod(value, 10)
            d.text(s, (x - 5) * 16, (y + line) * 16, str(secs).rjust(10), black)
            col = x + 5
            glyphs(col, y + line, 0xFF)
            d.text(s, (col + 1) * 16, (y + line) * 16, str(tenth), black)
            glyphs(col + 2, y + line, 0xC8, 2)
        glyphs(x - 6, y + 3, 0x187, 8)
        glyphs(x - 6, y + 5, 0x190, 6)
        if g.passes:
            for j, v in enumerate(r.awards(g.passes)):
                d.text(
                    s, (x + 3) * 16, (y + 1 + 2 * j) * 16, str(v - 10).rjust(10), black
                )
    if g.age >= 227:
        for seat in range(3):
            ink = race_ink(d, seat)
            if seat in humans:
                d.message(s, 0x19 + seat, ink)
                number(d, s, rom[0x7903 + 2 * seat], 2, g.scores[seat], ink)
                number(d, s, rom[0x78FE + seat], 2, g.records[seat].laps, ink)
            else:
                col = rom[0x78FA + seat] - 1
                for j in range(2):
                    d.message(s, 9 + 2 * j, ink, True, at=(col, 2 * j))
