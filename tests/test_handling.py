"""Checks against known table entries, hand-worked inputs and a full race lap."""

import sys
from itertools import product
from bench import run, standard_run
from driver import Board, Drone
from collision import advance
from handling import Human, control


def check_inputs(p):
    c = Drone(0, 0, 0, 0, player=Human())
    h = c.player
    control(c, 1, 64)
    for n, phase in enumerate([1, 2, -2, -1, 0]):
        h.steer(c)
        assert (c.heading, h.phase) == (int(n == 4), phase)
    assert h.pedal == 63
    c.heading = 0
    control(c, -99, -1)
    assert (h.wheel, h.pedal) == (-2, 0)
    h.steer(c)
    assert c.heading == 31
    c.speed = 31 << 8
    h.follow(c, p)
    assert h.angle == 8192 - 80
    h.angle = 0
    c.style = 1
    h.follow(c, p)
    assert h.angle == 8192 - 144
    assert p.pedal[23] == 20 and p.pedal.index(31) == 58
    assert [row[31] for row in p.velocity] == [992, 1116, 1147, 1178, 1209, 1240]
    c = Drone(0, 0, 0, 0, player=Human())
    h = c.player
    control(c, 0, 63)
    for t in range(4):
        h.update(c, p, t, 0)
        assert c.speed == 768
    c.speed = 0x1466
    control(c, 0, 23)
    h.update(c, p, 4, 0)
    assert c.speed == 0x1466
    control(c, 0, 0)
    h.update(c, p, 8, 0)
    assert c.speed == 0x1466 - 384
    c.ramp = True
    control(c, -1, 63)
    h.update(c, p, 12, 4)
    assert (c.heading, c.speed) == (0, 0x1466 - 384)


def check_shop(b):
    assert b.performance.costs == [3, 2, 4, 5]
    for price in b.performance.costs:
        for j in range(4):
            h = Human(cost=price, spanners=price - 1)
            assert not h.purchase(j)
            h.spanners += 1
            assert h.purchase(j) and h.spanners == 0
            if j == 3:
                assert h.bonus == 50 * price
            else:
                assert h.tune[j] == 1
                h.tune[j] = 5
                h.spanners = price
                assert not h.purchase(j) and h.spanners == price
    from test_track import check_sites

    check_sites(b)


def check_lap(b):
    # Test fixture only. A simple driver generates wheel counts from the road.
    # Replay the recorded counts without consulting the map for steering.
    inputs = []
    for record in (True, False):
        cars = [Drone.grid(b, 2, i) for i in range(4)]
        c = cars[0]
        c.player = Human(angle=c.heading << 8)
        for tick in range(1500):
            if record:
                delta = ((c.guide & 31) - c.heading + 16) % 32 - 16 if tick else 0
                inputs.append((max(-2, min(2, delta)), 23))
            control(c, *inputs[tick])
            advance(b, 2, cars, tick, 3)
            if c.laps:
                break
        assert c.laps == 1 and len(inputs) == tick + 1
        if record:
            finish = c.position
        assert c.position == finish
    print("Slot 2 lap and input replay", len(inputs), "ticks", finish)


if __name__ == "__main__":
    b = Board(sys.argv[1] if len(sys.argv) > 1 else "ssprint.zip")
    check_inputs(b.performance)
    check_shop(b)
    for tune in product(range(6), repeat=3):
        path = run(b, tune, standard_run())
        assert all(0 <= v[3] < 8192 and 0 <= v[4] <= 0x1F00 for v in path)
        if tune == (0, 0, 0):
            assert path[93][:3] == [112.75, -58.875, 8]
        if tune == (5, 0, 0):
            assert path[93][:3] == [144.25, -73.375, 8]
    print("Input, grip, shop and 216 tuning combinations passed")
    check_lap(b)
