import sys
from driver import Board
from sound import SoundTables
from sequencer import STYLES, TEMPOS, CUES, allocation
from sequence_lab import render, SAMPLES

b = Board(sys.argv[1])
t = SoundTables(b.chip)
assert [i[1] for i in allocation(t, 0x28)] == [2, 3, 4, 5, 0, 1, 6, 7]
for c in CUES:
    a = allocation(t, c)
    assert len(set(i[1] for i in a)) == len(a) and all(0 <= i[1] < 8 for i in a)
total = 0
for style in STYLES:
    for tempo in TEMPOS:
        samples, rows = render(t, style, tempo)
        assert (
            len(samples) == len(rows) * SAMPLES and 800 < max(map(abs, samples)) < 32767
        )
        active = [r for r in rows if r["read"]]
        assert len(active) == 5 and active[-1]["done"]
        assert active[0]["read"] == [0x4000, 0x4003, 0x4005, 0x4007, 0x4020]
        assert active[2]["read"] == [0x4024, 0x400A, 0x4007, 0x4020]
        assert sum((8, 0x78) in r["writes"] for r in rows) == (
            2 if style == "Joined" else 4
        )
        total += sum(r["count"] for r in rows)
        print(
            style,
            tempo,
            [i for i, r in enumerate(rows) if r["read"]],
            next(i for i, r in enumerate(rows) if not r["held"]),
        )
assert total == 29012
