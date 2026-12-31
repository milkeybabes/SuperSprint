"""Check cabinet transitions against the MAME 0.289 solo race.
Inject the finish edge so steering differences cannot shift the comparison.
"""
import sys
from play import Board, Cabinet, pg
pg.init()
screen = pg.display.set_mode((1360, 896))
p = Cabinet(Board(sys.argv[1]))
p.boot(quick=True)
g = p.game
g.dial.snap(g.t.dial.index(0))
g.choose()
assert g.course == 0 and p.audio.pending[-1] == 0x29
p.audio.pending.clear()
for frame in range(690, 786):
    p.advance()
    assert bool(p.audio.pending) == (frame == 785)
assert p.audio.pending[-1] == 0x42
p.cars[0].laps = 4
p.cars[0].progress = 62
p.audio.pending.clear()
p.advance()
assert list(p.audio.pending)[-2:] == [5, 0x2A]
for frame in range(3042, 3732):
    p.audio.pending.clear()
    p.advance()
    if frame in (3220, 3223, 3249, 3261, 3535, 3636, 3641, 3653, 3687):
        p.render(screen)
    if frame < 3637:
        assert g.passes == min(101, max(0, frame - 3272))
    elif frame == 3637:
        assert g.course == 2 and g.slot == 4 and g.sequence.ready == 94
    assert list(p.audio.pending) == {3535:[0x2B], 3731:[0x42]}.get(frame, [])
print("Solo selection, bonus sweep, fade and second start passed.")
