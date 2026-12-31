"""Check the optional gearbox with your own ssprint.zip. No display required."""

import sys
from itertools import product
from driver import Board, Drone
from handling import Human, control
from bench import gear_trial, run
from gearbox import Gearbox
from collision import advance


def check_ratio(p):
    for level in range(6):
        orig, lo, hi = Gearbox(), Gearbox("manual"), Gearbox("manual", True)
        for i in range(32):
            assert orig.values(p, level, i) == (p.thrust[level][i], p.brake[i])
            assert (
                lo.values(p, level, i)[1]
                <= orig.values(p, level, i)[1]
                <= hi.values(p, level, i)[1]
            )
        assert lo.values(p, level, 13)[0] > hi.values(p, level, 13)[0]
        assert lo.values(p, level, 16)[0] < hi.values(p, level, 16)[0]
        assert lo.limit(19 * 256, 21 * 256) == 20 * 256
        assert lo.target(31) == 20 and hi.target(31) == 31
    box = Gearbox("auto")
    for speed, high in [(15, False), (16, True), (12, True), (11, False), (13, False)]:
        box.select(speed)
        assert box.high == high
    car = Drone(0, 0, 0, 0, speed=31 * 256, player=Human(box=lo))
    control(car, 0, 63)
    car.player.update(car, p, 0, 0)
    assert 20 * 256 < car.speed < 31 * 256


def check_replays(b):
    early, late, very = [gear_trial(b, shift_tick=t) for t in (20, 60, 92)]
    for j in (0, 2):
        assert early["paths"][j] == late["paths"][j] == very["paths"][j]
    assert early["paths"][1] != late["paths"][1]
    assert very["paths"][1][53][4] == 20 * 256
    assert late["paths"][1][110][4] > 20 * 256
    assert [r[:7] for r in late["paths"][0]] == run(b, (0, 0, 0), late["inputs"])
    for tune in product(range(6), repeat=3):
        trial = gear_trial(b, tune)
        for path in trial["paths"]:
            assert all(0 <= a[4] <= 31 * 256 for a in path)
        assert {a[7] for a in trial["paths"][2]} == {0, 1}


def tracks(b):
    for slot, mode in product(range(8), ["atari", "manual", "auto"]):
        cars = [Drone.grid(b, slot, i) for i in range(4)]
        c = cars[0]
        c.player = Human(angle=c.heading << 8, box=Gearbox(mode))
        for t in range(1000):
            if mode == "manual":
                c.player.box.high = t % 150 > 52
            control(c, 1 if t % 180 > 80 else 0, 63 if t % 150 < 110 else 0)
            advance(b, slot, cars, t, 3)
            assert 0 <= c.speed <= 31 * 256


if __name__ == "__main__":
    board = Board(sys.argv[1] if len(sys.argv) > 1 else "ssprint.zip")
    check_ratio(board.performance)
    check_replays(board)
    tracks(board)
    print(
        "Passed ratios, 216 tuning sets, three shift schedules and 24 track smoke tests"
    )
