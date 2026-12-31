"""C382 solo race display work. The sampling budget is empirical.

This module has no frame number, reference rows or recorded durations.
Only the observed 0DE2 byte is deferred. The foreground still took the
wake and ran its pair pass before starting the display work.
"""
from dataclasses import dataclass, field


def digit_work(value):
    """9A74..9B18. The units digit is the remainder, never subtracted."""
    digits, loops = 1, 0
    for place in (10**n for n in range(9, 0, -1)):
        count = 0
        while value >= place:
            value -= place
            count += 1
        loops += count
        if count or digits > 1:
            digits += 1
    return digits, loops


@dataclass
class ScoreWork:
    cached: list = field(default_factory=lambda: [-1] * 4)
    fields: str = ""
    digits: int = 0
    loops: int = 0
    cost: int = 0
    budget: int = 0
    late: bool = False

    def update(self, phase, logic, cars, steering=False, checkpoints=0, *, scores=None, humans=(0,)):
        self.fields = ""
        self.digits = self.loops = self.cost = self.budget = 0
        self.late = False
        tens = [v // 10 for v in scores] if scores is not None else [c.progress - 2 for c in cars]
        if phase & 31 == 16:
            # C4D0..C558. Strict comparison leaves ties with the first car.
            leader = tens.index(max(tens))
            if leader in humans or phase < 128:
                self.cached[leader] = 1
        if phase & 31:
            return

        for seat, value in enumerate(tens):
            # C56A..C5BA skips unoccupied stations during the coin prompt.
            # C990..C9A2 handles Green separately, even during that prompt.
            if seat < 3 and seat not in humans and phase >= 192:
                continue
            if self.cached[seat] == value:  # C1B0 skips BOTH number calls
                continue
            self.cached[seat] = value
            self.fields += "BRYG"[seat]
            for number in (value * 10, cars[seat].laps):
                digits, loops = digit_work(number)
                self.digits += digits
                self.loops += loops

        # Estimated relative work, not CPU cycles. C17A sets up two numeric
        # conversions, 98DC writes four tiles per glyph, and 9A7A..9A90
        # repeats a nine-instruction path for each successful subtraction.
        self.cost = 400 * len(self.fields) + 30 * self.digits + 9 * self.loops
        # AE4E branches around the turn path for a stationary wheel.
        # A progress change also consumes work during the driving update.
        self.cost += 60 * (int(steering) + checkpoints)
        # D3CC..D3E4: the human runs every tick. Odd parity also tests two
        # drones, even parity only one. Budgets fitted to the solo capture.
        self.budget = 1750 if logic & 1 else 2420
        self.late = (phase == 192 and len(humans) < 3) or (phase != 0 and self.cost >= self.budget)
