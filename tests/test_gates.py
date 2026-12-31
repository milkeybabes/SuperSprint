"""Timing boundaries, terrain probe, route dispatch and live traces."""

import sys
from driver import Board, Drone
from track_updates import Updates, Selector
from gates import Gates
from hazards import Hazards
from handling import Human
from gate_replay import recording
from collision import probe_wall

b = Board(sys.argv[1])
for slot, count in enumerate([0, 0, 0, 3, 1, 0, 0, 1]):
    assert len(Gates(b, slot).doors) == count
    for stage in range(16):
        for clock in (0, 1):
            h = Hazards(b, slot, Selector(clock=clock), stage, 1)
            g = Gates(b, slot, h)
            assert bool(g.posts) == (
                7 <= stage < 10 or stage >= 12 or stage >= 10 and bool(h.obstacle_flag)
            )
            if stage == 7:
                for t in range(300):
                    g.step(t)
                    assert sum(p.state < 2 for p in g.posts) <= 1
                    if t == 56:
                        assert g.posts[0].state == 1 and g.values(g.posts[0])[0]
                    if t == 104:
                        assert g.values(g.posts[0]) == [0]
                assert all(0 <= i < 3072 for i in g.words)
g = Gates(b, 3)
u = Updates(gates=g)
c = Drone.grid(b, 3, 1)


def hit():
    x, y = b.probes[c.heading][:2]
    return probe_wall(b, 3, c, 165 * 64 - x, (511 - 106) * 64 - y, u) & 1


a, mid, last = g.doors
for tick in range(361):
    g.step(tick)
    if tick == 60:
        assert hit() and g.values(mid) == [0x33] * 6 + [8] * 6
        assert g.values(last) == [9] * 6 + [15] * 6
    if tick in (136, 137, 145, 153, 176):
        assert (
            sum(map(bool, g.values(a)))
            == {136: 12, 137: 8, 145: 4, 153: 0, 176: 0}[tick]
        )
        assert a.open == (tick == 176)
    if tick == 153:
        assert not hit()
    if tick == 255:
        assert g.busy == 3 and a.open
    if tick == 360:
        assert not a.open and hit()
for slot, cp, n, ai, human in [
    (3, 3, 0, 6, 6),
    (3, 7, 1, 9, 9),
    (3, 10, 2, 13, 13),
    (4, 3, 0, 6, 6),
    (7, 10, 0, 12, 13),
]:
    for player in (None, Human()):
        for closing, frame in [(True, 6), (False, 5), (False, 6)]:
            g = Gates(b, slot)
            d = g.doors[n]
            d.closing, d.count = closing, frame
            c = Drone(1, 0, 0, 0, expected=cp, player=player)
            g.checkpoint(c, 0)
            assert c.expected == (human if player else ai if d.open else cp)
            assert c.progress == 2 + c.expected - cp
for s, r in recording(b)["slots"].items():
    assert any(e[2] == e[3] for e in r["events"]) and any(
        e[2] != e[3] for e in r["events"]
    )
    assert r["frames"][-1][5] >= 17
print("Gates, posts, route choices, live wall probes and three course traces passed.")
