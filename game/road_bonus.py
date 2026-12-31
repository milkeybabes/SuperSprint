"""The red roadside points object, E05A and E104. Score units below are points."""
from hazards import sprite, inside, OIL


class BonusTables:
    def __init__(self, pair, chips):
        # E224 and E232 use bank 0C. Y includes the 128-line playfield bias.
        self.sites = [(x << 8, (y + 32) << 8) for x, y in
                      zip(pair[0xFEBC:0xFEFC], pair[0xFEFC:0xFF3C])]
        self.art = {ref: sprite(chips, pair, ref)
                    for ref in range(0x549A, 0x54D8, 2) if not 0x54BA <= ref < 0x54C4}


class RoadBonus:
    def __init__(self, board, course, selector):
        self.tables = board.road_bonus
        self.course = course
        self.selector = selector
        self.sequence = board.performance.sequence
        self.timer = self.phase = self.kind = self.pose = 0
        self.position = None
        self.removing = False
        self.points = [0] * 4

    def draw_number(self):
        return self.selector.draw(self.sequence)[-1]

    def step(self, cars, tick, foreground, waving=False):
        if foreground:
            # 84C6 rotates 04F5 independently of the IRQ divider 0518.
            self.phase = (self.phase + 1) & 3
            if self.position is None:
                self.timer += 1
                if self.timer == 500:
                    self.kind = 1 + (self.draw_number() & 1)
                    site = 8 * self.course + self.draw_number()
                    self.position = self.tables.sites[site]
                    self.pose = 0
                return
            if not waving:
                self.timer += 1
            # E0B6 uses the same DDCA offsets and radius as an oil patch.
            car = cars[self.phase]
            if not self.removing and inside(OIL, self.position, car):
                # E0D6..E0E6 adds 5 * kind + 5 in tens. The pictures
                # at 549A and 54AA actually read 150 and 100 respectively.
                self.points[car.car] += 50 * (self.kind + 1)
                self.timer = 351
                self.position = None
                return
        if self.position is None:
            return
        if 350 < self.timer < 500:
            if self.removing and self.pose >= 4:
                self.position = None
                self.removing = False
            elif tick & 7 == 7:
                self.pose = self.pose + 1 if self.removing else 0
                self.removing = True
        elif self.timer > 500 and tick & 7 == 7:
            self.pose += 1
            if self.pose == 6:
                self.timer = 0

    def draw(self, road):
        if self.position is None:
            return
        from hazard_view import screen
        x, y = screen(*self.position)
        ref = (0x54BA + 10 * self.kind if self.removing else 0x548A + 16 * self.kind)
        pens = {1: 0x908080, 6: 0xF0F0F0, 7: 0xD00000, 8: 0x706060,
                9: 0xC0C0B0, 11: 0xF0F0F0, 12: 0x504060}
        for dx, dy, pen in self.tables.art[ref + 2 * self.pose]:
            road.fill(pens[pen], (x + dx * 2, y + dy * 2, 2, 2))
