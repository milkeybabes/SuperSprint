"""Boundary tests plus whole-field races. Run python test_contacts.py --all."""

import argparse
from driver import Board, Drone
from collision import (
    advance,
    classify,
    fall_step,
    pair,
    probe_wall,
    quarter_masks,
    shape_of,
    solid,
    wall_motion,
)


def boundaries(b):
    # Occupancy derived from the branch destinations at $FAA0, TL first.
    expected = [0, 15, 1, 8, 5, 10, 2, 4, 3, 12, 7, 14, 13, 11, 15, 15, 15]
    assert quarter_masks() == expected and shape_of(0x33) == 16
    for shape, mask in enumerate(expected):
        for y in range(8):
            for x in range(8):
                bit = (x // 4) + 2 * (1 - y // 4)
                assert solid(shape, x, y) == bool(mask & (1 << bit))
    for col, row, route in [(41, 18, 1), (45, 23, 2)]:
        c = Drone(0, col * 512 - 1536, (63 - row) * 512 - 1280, 0)
        assert probe_wall(b, 5, c, c.x, c.y) & 1
        c.route = route
        assert not probe_wall(b, 5, c, c.x, c.y) & 1
    for gap, result in [(447, "close"), (448, "bump"), (767, "bump"), (768, None)]:
        a, d = Drone(0, 0, 0, 0, 0x1300), Drone(1, gap, gap, 0, 0x1400)
        assert pair(b, a, d) == result
        if result == "close":
            assert d.speed == 0x980 and a.hit.close == 2 and d.hit.close == 1
            d.x = 767
            assert pair(b, a, d) is None and a.hit.close
            d.x = 768
            pair(b, a, d)
            assert not a.hit.close and not d.hit.close
    a, d = Drone(0, 0, 0, 8, 3680), Drone(2, 400, 752, 8, 3168)
    a.route = 1
    assert pair(b, a, d) is None
    a.route = 0
    assert pair(b, a, d) == "bump" and d.speed == 2376 and d.hit.freeze
    t = b.contact
    assert classify(t, 4, 15, 16, 4048)[:3] == (0, 16, 2048)
    for angle, mask, kind in [(17, 1, 2), (17, 2, 3), (24, 1, 4), (2, 1, 5), (6, 1, 4)]:
        assert classify(t, mask, 1, (angle + t.axis[1]) & 31, 0x1000)[0] == kind
    assert classify(t, 1, 1, (8 + t.axis[1]) & 31, 0x1F00)[0] == 7
    for k, turn in [(2, 27), (3, 5), (5, 29)]:
        c = Drone(0, 0, 0, 0)
        c.hit.response = k
        c.hit.relative = 2
        for _ in range(8):
            wall_motion(b, c)
        assert c.heading == turn and not c.hit.response
    c = Drone.grid(b, 7, 0)
    c.hit.response = 4
    for step in range(1, 17):
        assert wall_motion(b, c) == 16 and c.speed == t.reverse[step]
    wall_motion(b, c)
    assert c.hit.response == 0
    c.route = 3
    for _ in range(17):
        fall_step(b, c)
    assert (c.x, c.y) == t.landing and c.hit.crashes == 1 and c.route == 1
    print("Shape, filter, distance, angle, turn, reverse and recovery checks passed.")


def race(b, slot, level):
    cars = [Drone.grid(b, slot, n) for n in range(4)]
    for tick in range(11000):
        prev = [c.expected for c in cars]
        advance(b, slot, cars, tick, level)
        for c, g in zip(cars, prev):
            assert c.expected in (g, 1 + g % 15)
            assert c.progress == 2 + 15 * c.laps + (c.expected - 2) % 15
            x, y = c.position
            assert 0 <= x < 512 and 0 <= y < 384, (slot, level, c.car, tick, x, y)
        if level == 3 and slot == 7 and tick == 204:
            assert cars[2].hit.mask == 4 and cars[2].speed == 0x800
        if level == 3 and slot == 0 and tick == 164:
            assert cars[2].speed == 0x948 and cars[2].hit.bumps == 1
        if min(c.laps for c in cars) >= 4:
            return tick + 1
    raise AssertionError((slot, level, [c.laps for c in cars]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("rom", nargs="?", default="ssprint.zip")
    p.add_argument("--all", action="store_true")
    args = p.parse_args()
    board = Board(args.rom)
    boundaries(board)
    for slot in range(8):
        times = [race(board, slot, i) for i in (range(16) if args.all else [3])]
        print(
            f"Slot {slot}   {len(times)} races   {min(times)} to {max(times)} ticks",
            flush=True,
        )
