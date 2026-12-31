import sys
from driver import Board, Drone
from handling import Human
from sound import SoundTables, SoundBoard
from pokey_lab import listen, CASES
from pokey import STEP

b = Board(sys.argv[1])
t = SoundTables(b.chip)
runs = {}
for name in CASES:
    data, info = listen(t, name)
    rows = info["rows"]
    assert 200 < max(map(abs, data)) < 32767
    assert len(data) == len(rows) * STEP and rows[-1][8] == 120
    runs[name] = data, rows
    print(name, len(data), max(map(abs, data)))
a, r = runs["Skid"]
assert r[3][:9] == [61, 0, 61, 162, 118, 0, 118, 0, 6]
assert a != runs["Filter off"][0]
assert [x[:9] for x in r] == [x[:9] for x in runs["Filter off"][1]]
assert runs["Noise 46"][1][3][2] == 39 and runs["Short burst"][1][3][2] == 15
assert runs["Landing"][1][7][6:9] == [1, 135, 120]
s = SoundBoard(t)
s.send(0x61)
assert s.render(11) + s.render(933) + s.render(len(a) - 944) == a
c = Drone(0, 0, 0, 0, player=Human())
for speed, heading, flag in [
    (15, 2, False),
    (16, 3, True),
    (14, 4, True),
    (19, 0, False),
]:
    c.speed = speed << 8
    c.player.angle = 0
    c.heading = heading
    c.player.follow(c, b.performance)
    assert c.player.skid_request == flag
