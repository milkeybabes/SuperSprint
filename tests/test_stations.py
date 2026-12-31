"""Tests use the ROM selected by tools/run_tests.py. No scores are saved."""

import os, sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from collections import defaultdict
from itertools import combinations
from play import Board, Cabinet, pg
from championship import standings, Record
from sound import SoundTables
from race_audio import Mixer

pg.init()
screen = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
p = Cabinet(b)
p.boot()
m = p.stations
g = p.game


def press(*keys):
    for key in keys:
        p.key(key)


def tick(n=1):
    for _ in range(n):
        p.advance()


def drive(keys):
    p.controls(defaultdict(int, {key: 1 for key in keys}))
    p.advance()


def force_result(progress):
    tick(g.sequence.ready)
    for c, v in zip(p.cars, progress):
        c.progress = v
        c.expected = 99
        c.laps = 4 if v == 62 else 3
    tick()
    assert g.state == "finish"
    tick(220)
    assert g.state == "results"
    p.render(screen)
    while g.state == "results":
        tick()
    p.render(screen)


# A human replaces a tied candidate, so the last human in scan order wins.
for size in (1, 2, 3):
    for humans in combinations(range(3), size):
        rows = standings(g.t, 0, [Record(progress=62) for _ in range(4)], humans)
        assert [r.car for r in rows] == list(reversed(humans)) + [
            i for i in range(4) if i not in humans
        ]
assert list(b.sound_map[0x7954:0x7957]) == [37, 39, 38]
assert list(b.sound_map[0x7B56:0x7B5E]) == [1, 3, 5, 7, 9, 10, 12, 13]
# The solo driver is still on the road while a second player reserves a seat.
press(pg.K_5, pg.K_1, pg.K_1, pg.K_RETURN)
tick(100)
drone = p.cars[1]
pos = drone.position
press(pg.K_6, pg.K_2)
assert (
    m.waiting == {1}
    and m.racing == {0}
    and drone.player is None
    and pos == drone.position
)
p.render(screen)
tick(30)
assert drone.position != pos
force_result([61, 62, 59, 54])
assert set(m.offers) == {0}
tick(550)
assert g.state == "race" and m.racing == {1} and not m.waiting
assert not p.cars[0].player and p.cars[1].player and not g.scores[1]
tick(g.sequence.ready)
drive([pg.K_w, pg.K_a])
p.render(screen)
assert p.cars[1].player.pedal == 63 and p.cars[1].player.wheel == 1
force_result([62, 56, 52, 58])
tick(550)
assert g.state == "attract"
drive([])
# Red selects the circuit, and all three pedals and wheels are independent.
press(pg.K_6, pg.K_2, pg.K_F3, pg.K_F7, pg.K_8)
assert m.racing == {0, 1, 2} and m.selector == 1
drive([])
drive([pg.K_UP, pg.K_i])
assert g.state == "select"
drive([pg.K_w])
tick(g.sequence.ready)
assert g.state == "race" and list(p.audio.pending)[-3:] == [0x42, 0x4E, 0x48]
drive([pg.K_UP, pg.K_d, pg.K_j, pg.K_i])
h = [c.player for c in p.cars[:3]]
assert [(a.wheel, a.pedal) for a in h] == [(0, 63), (-1, 0), (1, 63)]
assert h[0].track is h[1].track is h[2].track
assert len(set(id(a.tune) for a in h)) == 3
assert [a.spanners for a in h] == [3, 3, 3]
u = h[0].track
p.cars[3].laps = 2
h[2].earned = 1
p.cars[2].expected = 2
u.finish(b, p.slot, p.cars)
assert u.seeking and u.reference == 2 and u.state == "Waiting"
p.cars[2].expected = 10
u.finish(b, p.slot, p.cars)
assert u.state == "Queued" and u.site == 5
u.begin(h[0], 0, p.cars)
u.read(next(iter(u.words)), 0, 1, 2)
u.begin(h[0], 1, p.cars)
assert [a.spanners for a in h] == [3, 4, 3] and h[1].earned == 4
p.cars[3].laps = 3
p.cars[2].expected = 7
u.finish(b, p.slot, p.cars)
assert u.state == "Queued" and u.site == 3
# Two people beat the green car. Only yellow needs a paid continue.
force_result([62, 60, 56, 59])
assert set(m.offers) == {2}
press(pg.K_7, pg.K_3)
tick()
before = g.scores[:]
m.inputs = [(0, 0)] * 3
for i, k in enumerate((pg.K_1, pg.K_4, pg.K_2)):
    assert g.state == "shop" and g.buyer == i
    p.render(screen)
    press(k, pg.K_RETURN)
    tick()
    assert p.audio.pending[-1] == [0x3F, 0x41, 0x40][i]
    tick(156)
assert g.state == "race" and [c.player.spanners for c in p.cars[:3]] == [0, 1, 0]
assert [c.player.tune for c in p.cars[:3]] == [[1, 0, 0], [0, 0, 0], [0, 1, 0]]
assert g.scores[1] == before[1] + 1500 and g.scores[0] == before[0]
assert [c.player.earned for c in p.cars[:3]] == [3, 4, 1]
# Three separate responses. Red continues while blue and yellow enter names.
g.base[:3] = [12000, 13000, 14000]
force_result([52, 53, 54, 62])
assert len(m.offers) == 3
press(pg.K_6, pg.K_2)
tick()
for _ in range(7):
    drive([pg.K_l])
for _ in range(3):
    drive([pg.K_UP, pg.K_i])
    drive([])
assert g.state == "race" and m.racing == {1}
assert {"AAA", "BBB"} <= {name for score, name in g.book.rows()}
press(pg.K_F11)
p.render(screen)
press(pg.K_F11)
for i, engine in enumerate((0x42, 0x4E, 0x48)):
    mix = Mixer(SoundTables(b.chip))
    for code in [
        engine,
        engine + 1,
        engine + 2,
        engine + 3,
        engine + 5,
        0x61 + 2 * (0, 2, 1)[i],
    ]:
        mix.send(code)
        assert len(mix.render(3))
print(
    "Multiplayer join, exit, tie, steering, spanners, shops, initials and sound passed."
)
if "--all" in sys.argv:
    for n in (2, 3):
        for j in range(8):
            g.new_game()
            m.begin(range(n), 0)
            press(pg.K_1 + j, pg.K_RETURN)
            tick()
            for t in range(61 * 211 - 2):
                if g.state != "race":
                    break
                m.inputs = [
                    ((t // (35 + 9 * i)) % 3 - 1, 45 + i * 8 if t % 400 < 300 else 0)
                    for i in range(3)
                ]
                tick()
            assert g.state == "finish" and max(c.progress for c in p.cars) >= 60, (
                n,
                j,
                t,
            )
            print(n, "drivers, course", j + 1, "finished at", p.time, flush=True)
pg.quit()
