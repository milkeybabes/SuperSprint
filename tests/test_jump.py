"""Regression tests for ROM tables, ramp states and complete four-driver runs."""

from driver import Drone, Board
from collision import advance
from jump import spark_records, return_to_track
import sys


def boundaries(b):
    t = b.ramps
    assert list(t.art) == [0, 2, 2, 2, 0, 5, 5, 5]
    assert t.slope == (0, 64, 0, 0, 0, 0, 0, 64)
    assert len(spark_records(b.chip)) == 8 * 19
    c = Drone.grid(b, 1, 0)
    j = c.flight
    j.update(b, c, 1, 4, 0, [c])
    assert not c.ramp and not j.count
    j.vx = -128
    j.component = 1023
    j.update(b, c, 1, 1, 0, [c])
    assert c.ramp and j.travel == 1023 and j.delta == 0
    j.component = 2
    j.update(b, c, 1, 1, 1, [c])
    assert j.delta == 64 and j.travel == 0
    j.component = 1024
    j.update(b, c, 1, 7, 2, [c])
    assert j.delta == -64
    j.vx = 128
    j.update(b, c, 1, 7, 7, [c])
    assert j.delta == 64
    j.update(b, c, 1, 1, 7, [c])
    assert j.delta == -64
    j.update(b, c, 1, 0, 1, [c])
    assert not c.ramp
    for slot in [1, 6]:
        c = Drone.grid(b, slot, 0)
        j = c.flight
        j.update(b, c, slot, 1, 0, [c])
        start = c.y
        for n in range(1, 32):
            assert not j.update(b, c, slot, 4, 4, [c])
            assert j.count == n and j.delta == -(
                16 if n <= 7 else 32 if n <= 17 else 64 if n <= 25 else 128
            )
        assert start - c.y == 1712
        assert j.update(b, c, slot, 4, 4, [c])
        return_to_track(b, c, slot)
        assert (c.x, c.y) == t.return_xy[slot] and c.speed == 0 and c.hit.crashes == 1
    print("Table, slope direction, threshold, latch and recovery checks passed.")


def run(b, cap):
    cars = [Drone.grid(b, 1, n) for n in range(4)]
    c = cars[3]
    f = c.flight
    f.cap = cap
    events = []
    for tick in range(1100):
        advance(b, 1, cars, tick, 3)
        if c.ramp:
            assert c.style == b.ramps.art[c.zone]
        if f.event in ("Missed jump", "Touchdown"):
            events.append((tick, f.peak, len(f.sparks)))
        if cap is None and tick in (177, 178, 179):
            assert c.style == 0 and c.drawn_style == (0 if tick == 179 else 2)
        if cap is None and tick == 220:
            assert cars[0].flight.landings == 1 and not cars[0].flight.sparks
        if c.laps:
            break
    assert c.laps == 1
    assert (
        events[0]
        == {None: (191, 16, 2), 8: (208, 32, 0), 9: (208, 32, 0), 10: (211, 28, 2)}[cap]
    )
    assert f.landings == 1 and f.failures == int(cap in (8, 9))
    print("Speed limit", cap, "events (tick, peak, sparks)", events)


if __name__ == "__main__":
    board = Board(sys.argv[1] if len(sys.argv) > 1 else "ssprint.zip")
    boundaries(board)
    for limit in (None, 8, 9, 10):
        run(board, limit)
