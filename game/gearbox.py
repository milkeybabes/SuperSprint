"""Experimental ratios. The shipped T-11 has no player gear selector."""

from dataclasses import dataclass

MODES = ("atari", "manual", "auto")
LOW_LIMIT, UP, DOWN = 20, 16, 11


@dataclass
class Gearbox:
    mode: str = "atari"
    high: bool = False

    @property
    def name(self):
        if self.mode == "atari":
            return "ATARI"
        return self.mode.upper() + (" HI" if self.high else " LO")

    def select(self, index):
        if self.mode == "auto":
            if index >= UP:
                self.high = True
            elif index <= DOWN:
                self.high = False

    def target(self, request):
        return request if self.mode == "atari" or self.high else min(LOW_LIMIT, request)

    def values(self, p, level, i):
        """Return the signed speed changes per scheduled update, in 8.8 units."""
        row = p.thrust[level]
        if self.mode == "atari":
            return row[i], p.brake[i]
        # Preserve each acceleration purchase by scaling from its own mid-band.
        band = row[14]
        if self.high:
            # Starting in high should feel sluggish. Retain the stock top end.
            if i < 6:
                push = band // 4
            elif i < 10:
                push = band // 2
            elif i < 14:
                push = 3 * band // 4
            elif i < 24:
                push = band
            else:
                push = row[i]
            return push, p.brake[i] * 3 // 4

        if i == 0:
            push = row[0]
        elif i < 6:
            push = band
        elif i < 14:
            push = 5 * band // 4
        elif i < 16:
            push = band
        elif i < LOW_LIMIT:
            push = band // 2
        else:
            push = 0
        return push, p.brake[i] * 3 // 2

    def limit(self, old, proposed):
        # Downshifting above the low ceiling must bleed speed over time.
        if self.mode != "atari" and not self.high and proposed > old:
            proposed = min(proposed, LOW_LIMIT << 8)
        return max(0, min(31 << 8, proposed))
