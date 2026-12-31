"""A race-time T-11 scheduler at screen resolution, calibrated for solo play.

The byte operations and divisors come from the program. The two workloads
that cross a screen boundary are estimates, not measured instruction costs.
No access to input files, absolute frame numbers or car positions.
"""
from dataclasses import dataclass


@dataclass
class RaceClock:
    score: int = 1      # 0DE2, opening display pass already executed
    poll: int = 15      # low five bits of 01A5 at the grid, calibrated
    logic: int = 0      # 0514
    pending: int = 0    # 051A
    guarded: bool = False  # 0515 still set when next interrupt arrives
    drawing: bool = False
    completing: bool = False
    every_pass: bool = False

    def interrupt(self):
        # 8D68 happens even when 8E2C prevents nested driving.
        self.pending = (self.pending + 1) & 255
        if self.guarded:
            self.guarded = False
            self.complete_display()  # old handler returns, consume both wakes
            return False
        self.logic = (self.logic + 1) & 255
        self.poll = (self.poll + 1) & 31  # 8D08..8D14
        return True

    def foreground(self):
        """Reserve the pair pass before integration. Charge its display work later."""
        return not self.drawing

    def complete_display(self):
        # A8E8 calls C382 after 850E calls 5524. Only completed foreground
        # work advances 0DE2 (C9A8). A full refresh occupies one extra slot.
        if self.drawing:
            self.drawing = False
            self.completing = True
            return
        self.pending = 0  # 8536 clears the whole request byte
        if self.completing:
            self.score = (self.score + 1) & 255
            self.completing = False
        if self.score == 0 and not self.every_pass:
            self.drawing = True
        else:
            self.score = (self.score + 1) & 255

    def finish_irq(self, wall_request):
        # 8F9E..8FD4 sends 0B and waits for replies at BCEC. Model one
        # extra screen of work if a wall sound competes with that exchange.
        self.guarded = self.poll == 0 and wall_request
        if not self.guarded:
            self.complete_display()
