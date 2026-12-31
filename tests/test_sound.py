from driver import Board
from sound import Motor, SoundTables, SoundBoard, RATE
from listening import example
import sys

b = Board(sys.argv[1])
t = SoundTables(b.chip)
assert [t.script(c) for c in (0x42, 0x54, 0x56)] == [0xA1E3, 0xA8ED, 0xA82F]
assert [p[0] for p in (t.engine, t.rotor, t.crash)] == [0xFA, 0xFB, 0xDB]
m = Motor(t)
m.command = 0x43
for i in range(2000):
    m.update()
    if i in (0, 1, 2, 51, 72):
        assert m.bend == {0: 52, 1: 104, 2: 155, 51: 896, 72: 768}[i]
assert m.bend == 35 * 64 + 63 and m.band == 2
m.command = 0x44
for i in range(200):
    m.update()
assert (m.band, m.bend) == (0, 0)
for kind in ("Engine", "Crash", "Helicopter", "Recovery"):
    data, rows = example(b, kind)
    assert len(data) == len(rows) * RATE // 60
    assert 4000 < max(map(abs, data)) < 32767
    if kind == "Engine":
        assert [r[0] for r in (rows[129], rows[212])] == [31, 31]
        assert rows[129][2:4] == [1, 896] and rows[212][2:4] == [2, 768]
    if kind == "Recovery":
        assert (
            rows[130][4] == [0x47, 0x56, 0x54]
            and rows[287][4] == [0x57, 0x42]
            and rows[333][4] == [0x55]
        )
s = SoundBoard(t)
for cmd in (0x42, 0x47, 0x54, 0x56, 0x57, 0x55):
    s.send(cmd)
s.render(RATE * 2)
assert not s.effects and not s.engine
print(
    "Sound programs, pitch limits, two pitch drops, command timing and four unclipped PCM renders passed."
)
