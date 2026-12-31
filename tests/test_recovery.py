"""Native crash cases. Check scheduler boundaries separately from rendering."""

import sys
from driver import Board, Drone
from recovery import approach, begin
from rescue_trace import recording
from handling import Human, control
from collision import advance

b = Board(sys.argv[1])
assert b.rescue.velocity == [(0, 192), (0, -192), (-192, 0), (192, 0)]
assert b.rescue.rotor == (0x5302, 0x530C, 0x5316, 0x5320)
assert len(b.rescue.art) == 56
assert [approach(x, 0x5000) for x in [0x27FF, 0x2800, 0x5800, 0x5801]] == [2, 0, 0, 3]
assert approach(0x4000, 0x4FFF) == 1
traces = recording(b)["cases"]
for r, expected in zip(
    traces,
    [(130, 287, 333), (208, 308, 412), (245, 411, 449), (5, 119, 209), (16, 139, 219)],
):
    assert (r["start"], r["release"], r["end"]) == expected
    f = {s["t"]: s for s in r["frames"]}
    t, u, e = expected
    assert f[t - 1]["state"] == "Approach"
    assert f[t]["state"] == "Carried" and f[t]["items"][0][0] == 0x5332
    assert f[u]["state"] == "Fly-out" and f[u]["speed"] == 0
    assert f[e]["state"] == "Complete" and not f[e]["items"]
    assert f[e]["rotor"] == 101
    assert all((k & 1) == ((23 + r["car"]) & 1) for k in (u, e))
    assert {v["blast"] for v in f.values()} == set(range(-1, 41))
    x0 = f[t]["items"][0][1]
    assert all(
        v["items"][0][1] == x0 + 16 * (v["blast"] >= 13)
        for v in f.values()
        if 0 <= v["blast"] < 40
    )
    axis = int(not r["delta"][0])
    delta = r["delta"][axis]

    def offset(tick):
        return (f[tick]["coordinate"][axis] - r["words"][axis]) * (
            1 if delta > 0 else -1
        )

    # Samples are taken after movement. The previous comparison used u - 3.
    assert offset(u - 3) <= 0 and 0 < offset(u) <= 384
    assert all(f[k]["speed"] == 0 for k in range(t, u))
    assert {
        v["items"][-1][0] for v in f.values() if v["state"] in ("Carried", "Fly-out")
    } == {
        b.rescue.rotor[b.rescue.velocity.index(tuple(r["delta"]))] + 2 * j
        for j in range(4)
    }
assert traces[0]["mask"] == 3 and traces[0]["angle"] == 8
assert traces[1]["target"] == (464, 208)
assert traces[4]["target"] == (304, 276)
# Two simultaneous rescues. A held pedal must have no effect before handoff.
for slot in [1, 6, 7]:
    cars = [Drone.grid(b, slot, i) for i in range(4)]
    c = cars[0]
    c.player = Human()
    for car in cars[:2]:
        car.hit.safe = car.hit.recent = car.snapshot()
        begin(b, slot, car, cars, 0, "Missed jump" if slot != 7 else "Bridge fall")
        assert car.rescue.target == b.ramps.return_xy[slot]
    for t in range(1, 220):
        control(c, 2, 63)
        advance(b, slot, cars, t, 3)
        if c.carried:
            assert not c.speed and c.heading == c.rescue.heading
        if c.rescue.released is not None and t > c.rescue.released + 5:
            break
    assert c.speed > 0 and cars[1].rescue.released is not None
print(
    "Passed five rescue traces, four directions, sprite loops, handoff, simultaneous recoveries and input lock."
)
