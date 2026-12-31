"""Traffic cones. Object 1B is the first of five coordinate records."""
from dataclasses import dataclass
from struct import unpack_from


class ConeTables:
    def __init__(self, rom, pair, chips):
        from hazards import sprite
        from palette import colour

        # 9D8E/9D9A add the absolute object number to the course offset.
        self.sites = [
            [(pair[0x51D8 + i] << 8, (pair[0x5200 + i] + 32) << 8)
             for i in range(course * 5, course * 5 + 5)]
            for course in range(8)
        ]
        self.types = tuple(rom[0x7696 + 27:0x7696 + 32])
        self.limits = [(rom[0x766E + j], rom[0x7672 + j]) for j in range(4)]
        self.art = [sprite(chips, pair, ref) for ref in range(0x55D2, 0x55E0, 2)]
        # Same pen bit order as the gates. The palette is an approximation.
        words = unpack_from("<16H", pair, 0x44C8 + 13 * 32)
        self.pens = [tuple(colour(words[(k >> 2) | ((k & 3) << 2)])) for k in range(16)]

    def place(self, course, column, stage, flag):
        # 9D40 shares the draw at 9F2E with the retracting posts.
        first, both = self.limits[column]
        if stage < first or (stage < both and flag):
            return []
        return [Cone(27 + j, pos) for j, pos in enumerate(self.sites[course])
                if self.types[j] == 8]


@dataclass
class Cone:
    number: int
    pos: tuple
    frame: int = 0
    broken: bool = False
    gone: bool = False
    strip: int = -1

    def animate(self, tick):
        # E39C and A104. A strip change installs its first picture.
        if self.gone:
            return
        if self.frame == 6:
            self.gone = True
        elif tick & 7 == self.number & 3:
            start = 3 if self.broken else 0
            if self.strip != start:
                self.strip = self.frame = start
            elif self.broken or self.frame < 2:
                self.frame += 1

    def contact(self, car):
        # DDCA uses the same strict box and offsets as the oil patch.
        from hazards import inside, OIL
        if self.broken or not inside(OIL, self.pos, car):
            return False
        car.speed >>= 2  # E5EA, E5EC. Two arithmetic shifts of a positive word.
        self.broken = True
        return True
