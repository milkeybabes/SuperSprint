"""Direct register cases, motion records and a four-car slot 1 trace."""

from driver import Board, Drone
from handling import Human
from track_updates import Selector
from hazards import Hazards, Tornado, OIL, WATER, WIND, test_box as box, inside
from hazard_replay import recording
import sys


def check(b):
    t = b.hazards
    assert t.dip == [1, 0, 2, 3]
    assert t.thresholds == [[3, 2, 1, 0], [4, 3, 2, 1], [6, 5, 3, 1]]
    assert [len(f) for f in t.art] == [4, 4, 1, 1]
    for slot in range(8):
        for col in range(4):
            for stage in range(16):
                for clock in [0, 1]:
                    h = Hazards(b, slot, Selector(clock=clock), stage, col)
                    kinds = [k for k, _, _ in h.objects()]
                    assert kinds == [
                        k
                        for k in range(3)
                        if stage >= t.thresholds[k][col] and not (k == WATER and clock)
                    ]
    h = Hazards(b, 1, Selector())
    cars = [Drone.grid(b, 1, i) for i in range(4)]
    car = cars[0]
    car.player = Human(angle=31 * 256 + 100)
    for k, pos, _ in h.objects():
        x, y, r = box(k, pos)
        for sign in (-1, 1):
            car.x, car.y = x + sign * (r - 1), y + sign * (r - 1)
            assert inside(k, pos, car)
            car.x = x + sign * r
            assert not inside(k, pos, car)
            car.x, car.y = x, y + sign * r
            assert not inside(k, pos, car)
        car.x, car.y = x, y
        rival = cars[1]
        rival.x, rival.y = x, y
        if k == WATER:
            car.speed = 0x1403
            for j in range(4):
                h.contact(k, pos, car, j)
            assert car.speed == 0xA01 and h.latch[0]
            car.x += r
            h.contact(k, pos, car, 4)
            assert not h.latch[0]
            car.x = x
            h.contact(k, pos, car, 8)
            assert car.speed == 0x500
        else:
            car.player.spin = False
            h.contact(k, pos, car, 1)
            assert (
                car.player.spin
                and car.heading == 0
                and car.player.angle == 31 * 256 + 100
            )
            rival.spin_path = None
            h.contact(k, pos, rival, 2)
            assert (rival.spin_path is None) == (k == WIND)
    wind = Tornado()
    for j in range(62):
        wind.move(j % 4, lambda: 15)
    assert wind.vx == 32 and wind.count == 62
    wind.move(2, lambda: 15)
    assert (wind.vx, wind.vy, wind.count) == (40, 16, 0)
    h = Hazards(b, 1, Selector())
    cars[0].route = 2
    h.step(cars, 0)
    assert h.wind.x == 0 and h.wind.count == 0
    trace = recording(b)
    assert [a[:3] for a in trace["events"] if a[0] >= 448] == [
        (496, 0, 2),
        (531, 3, 0),
        (561, 1, 0),
        (578, 2, 0),
        (592, 0, 1),
    ]
    f = trace["frames"]
    assert f[496 - 448]["cars"][0][6] == 0xA10
    print("Passed 1,024 placement cases, boundary, spin, water, wind and replay checks")


if __name__ == "__main__":
    check(Board(sys.argv[1] if len(sys.argv) > 1 else "ssprint.zip"))
