"""Run a race from course selection, then exercise ties, timers and shop edges."""

import os, sys, hashlib

os.environ["SDL_AUDIODRIVER"] = os.environ["SDL_VIDEODRIVER"] = "dummy"
from play import Board, Cabinet, pg
from championship import Record, standings
from music_driver import Driver, read_rom
from sound_view import Output

pg.mixer.pre_init(24000, -16, 2, 256)
pg.init()
s = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
p = Cabinet(b)
g = p.game
out = Output(b)
out.update(p, p, None)
driver = p.audio.mixer
p.render(s)
assert g.state == "select" and g.t.shop_count == 12
assert list(g.t.slots) == [2, 1, 4, 5, 3, 6, 0, 7]
assert [list(g.t.dial).count(j) for j in range(8)] == [4] * 8
assert list(g.t.place) == [1000, 500, 250, 0]
assert list(g.t.next) == [2, 4, 6, 0, 7, 1, 5, 3]
for i in range(8):
    p.key(pg.K_1 + i)
    assert g.course == i
for _ in range(100):
    g.advance(0, 63)
assert g.state == "select"
g.advance(0, 0)
g.advance(0, 31)
assert (g.state, p.slot, p.driver.spanners, p.stage, p.level) == ("race", 7, 3, 3, 1)
assert list(p.audio.pending) == [0x29]
for _ in range(g.sequence.ready):
    p.advance()
assert list(p.audio.pending) == [0x29, 0x42]
out.update(p, p, None)
assert p.audio.mixer is driver
for _ in range(9000):
    p.advance()
    if g.state == "finish":
        break
assert g.state == "finish" and g.rows[0].car != 0
for _ in range(180):
    p.advance()
assert g.state == "results" and g.passes == 0
p.render(s)
for _ in range(152):
    p.advance()
assert g.passes == 101 and g.scores[0] == 30
while g.state == "results":
    p.advance()
assert g.state == "continue" and p.audio.pending[-1] == 0x3A
p.render(s)
p.key(pg.K_5)
p.key(pg.K_RETURN)
p.advance()
assert g.state == "return" and p.audio.pending[-1] == 0x3B
for _ in range(60):
    p.advance()
assert g.state == "shop" and p.audio.pending[-1] == 0x3E and g.course == 3
p.render(s)
p.key(pg.K_4)
p.key(pg.K_RETURN)
p.advance()
assert g.state == "payment" and p.audio.pending[-1] == 0x3F
for i in range(1, 157):
    p.advance()
    assert p.driver.spanners == 3 - sum(i >= n for n in (64, 88, 112))
assert g.state == "race" and g.scores[0] == 1530 and p.audio.index == 1 and p.slot == 5
for _ in range(g.sequence.ready):
    p.advance()
assert list(p.audio.pending)[-4:] == [0x5C] * 3 + [0x42]
g.new_game()
for i in range(1035):
    g.advance(0, 63)
for _ in range(g.sequence.ready):
    p.advance()
assert g.state == "race" and list(p.audio.pending) == [40] + [103] * 5 + [41, 66]
records = [Record(progress=n, time=380, best=87) for n in [60, 60, 58, 60]]
rows = standings(g.t, 2, records)
assert [row.car for row in rows] == [0, 1, 3, 2]
assert rows[0].average == 95 and rows[0].awards(101) == (1010, 10, 10)
# Force a dead heat at the finishing checkpoint and run the full winner route.
p.cars[0].progress = p.cars[1].progress = 62
p.cars[0].laps = p.cars[1].laps = 4
p.driver.spanners = 7
p.advance()
assert g.rows[0].car == 0
for _ in range(p.audio.fade_at + 102):
    p.advance()
assert g.state == "shop" and g.course == 2 and g.level == 1
p.tuning[0] = 5
g.advance(0, 0)
g.advance(0, 63)
assert g.state == "shop"
for _ in range(538):
    g.advance(0, 0)
assert g.state == "payment" and g.item == 3
for _ in range(156):
    g.advance(0, 0)
assert g.state == "race" and p.driver.spanners == 4
for item in range(3):
    g.new_game()
    g.choose()
    p.driver.spanners = 3
    g.next_course(False)
    p.key(pg.K_1 + item)
    p.key(pg.K_RETURN)
    p.advance()
    for _ in range(156):
        p.advance()
    assert p.tuning[item] == 1 and p.driver.spanners == 0 and g.state == "race"
for _ in range(g.sequence.ready):
    p.advance()
p.cars[3].laps = 4
p.cars[3].progress = 62
p.advance()
for _ in range(p.audio.fade_at + 102 + 650):
    p.advance()
assert g.state == "over" and not any(p.tuning)
p.render(s)
p.key(pg.K_RETURN)
p.advance()
assert g.state == "select" and g.scores == [0] * 4
print(
    "Course selection, race, standings, continue, upgrades, timeouts and score checks passed."
)
# The digest covers the uninterrupted original sound CPU with fixed status inputs.
d = Driver(read_rom(sys.argv[1]))
h = hashlib.sha256()
count = 0
for c, n in [
    (0x28, 350),
    (0x29, 0),
    (0x42, 300),
    (5, 0),
    (0x2A, 815),
    (0x2B, 209),
    (0x3A, 320),
    (0x3B, 125),
    (0x3E, 138),
    (0x3F, 133),
    (0x5C, 50),
    (0x5C, 50),
    (0x5C, 92),
    (0x42, 250),
]:
    d.command(c)
    for _ in range(n):
        w = d.update()
        h.update(repr((w, d.owners())).encode())
        count += len(w)
assert (
    count == 67010
    and h.hexdigest()
    == "f6b36f7691bb73b054aa748d02afc9b101ce230c060353e087b89fe28d81f672"
)
print("67,010 Yamaha writes and 2,832 ownership snapshots passed.")
pg.quit()
