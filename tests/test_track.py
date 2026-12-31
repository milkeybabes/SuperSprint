"""Exercise real projected probes on both cells at all 64 sites."""

import sys
from driver import Board, Drone
from handling import Human
from collision import probe_wall, advance
from track_updates import Selector, addresses


def check_sites(b):
    rng = Selector()
    assert [rng.draw(b.performance.sequence)[-1] for _ in range(17)] == [
        7,
        3,
        2,
        2,
        4,
        6,
        5,
        1,
        6,
        5,
        3,
        4,
        0,
        1,
        7,
        4,
        0,
    ]
    for s, t in enumerate(b.tracks):
        saved = t["field"][:]
        for site in range(8):
            for offset in (0, 1):
                for owner in range(4):
                    c = Drone.grid(b, s, owner)
                    h = Human(spanners=7 if offset else 0)
                    u = h.track
                    u.arm(b, s, site)
                    u.begin(h, 0)
                    x, y = u.position
                    bank, left, right = addresses(u.position)
                    assert right - left == 2 and 0x2000 <= left < 0x4000
                    assert left + (bank - 0x4000) == 0x2080 + y * 256 + 2 * x
                    assert list(u.words.values()) == [100, 100]
                    dx, dy = b.probes[c.heading][:2]
                    probe_wall(
                        b,
                        s,
                        c,
                        (8 * (x + offset) + 4) * 64 - dx,
                        (511 - 8 * y - 4) * 64 - dy,
                        u,
                    )
                    assert u.state == "Contact" and u.winner == owner and u.probe == 0
                    assert list(u.words.values()) == [0, 0]
                    assert u.read(y * 64 + x, 0, 1, 1) == 0 and u.winner == owner
                    for k in range(1, 5):
                        u.begin(h, k)
                    assert u.state == "Collected" and h.spanners == (
                        7 if offset else int(owner == 0)
                    )
                    assert t["field"] == saved
        cars = [Drone.grid(b, s, n) for n in range(4)]
        h = cars[0].player = Human(angle=cars[0].heading << 8)
        advance(b, s, cars, 0, 3)
        assert h.track.state == "Waiting"
        cars[2].laps = 2
        advance(b, s, cars, 1, 3)
        assert h.track.state == "Queued" and h.track.site == 0
        advance(b, s, cars, 2, 3)
        assert h.track.state in ("Live", "Contact")
    print("Passed 512 site, cell and car cases plus eight lap triggers")


if __name__ == "__main__":
    check_sites(Board(sys.argv[1] if len(sys.argv) > 1 else "ssprint.zip"))
