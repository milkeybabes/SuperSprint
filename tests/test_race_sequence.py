"""Cabinet boundaries. Synthetic lap edges isolate sequences from driving skill."""

import os, sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg
from race_sequence import GREEN, WHITE, CHECKER, flag_pixels, flag_origin
from collections import defaultdict

pg.init()
screen = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
for n in range(8):
    x, y = flag_origin(b.sound_map, n)
    assert 0 <= x <= 512 - 48 and 0 < y <= 384
for i in range(10):
    flags = [flag_pixels(b, k, i) for k in range(3)]
    assert all(
        [(x, y) for x, y, _ in pix] == [(x, y) for x, y, _ in flags[0]] for pix in flags
    )
    assert flags[0] != flags[1] != flags[2]

for n in range(8):
    p = Cabinet(b)
    p.boot(quick=True)
    g = p.game
    p.audio.index = n
    p.key(pg.K_1 + n)
    p.key(pg.K_RETURN)
    p.advance()
    seq = g.sequence
    assert seq.ready == 96 and seq.frame is None
    placed = [c.snapshot() for c in p.cars]
    assert p.audio.pending[-1] == 0x29
    p.audio.pending.clear()
    keys = defaultdict(int, {pg.K_UP: 1, pg.K_RIGHT: 1})
    p.render(screen)
    for j in range(96):
        if j in (6, 12, 18, 37, 43, 49, 51):
            p.render(screen)
        p.controls(keys)
        p.advance()
        assert not p.time and placed == [c.snapshot() for c in p.cars]
        assert list(p.audio.pending) == ([] if j < 95 else [0x42])
    assert seq.frame == 0 and seq.kind == GREEN
    p.render(screen)
    for j in range(197):
        p.controls(keys)
        p.advance()
        assert seq.advances == 1 + j // 4
    assert seq.frame is None and p.time == 197
    p.cars[1].laps = 3
    p.advance()
    assert seq.kind == WHITE and seq.frame == 0
    p.cars[2].laps = 3
    for _ in range(8):
        p.advance()
    assert seq.advances == 2
    p.cars[1].laps = p.cars[2].laps = 4
    p.cars[1].progress = p.cars[2].progress = 62
    p.audio.pending.clear()
    p.advance()
    assert g.state == "finish" and p.audio.winner == 1 and seq.kind == CHECKER
    assert list(p.audio.pending)[-2:] == [5, 0x2A + 2 * n]
    p.audio.pending.clear()
    stopped = [c.snapshot() for c in p.cars]
    for i in range(179):
        p.advance()
        assert g.state == "finish" and not p.audio.pending
        assert stopped == [c.snapshot() for c in p.cars]
    p.render(screen)
    p.advance()
    assert g.state == "results" and g.age == 180 and not g.passes
    for _ in range(52):
        p.advance()
    assert g.passes == 1
    for _ in range(100):
        p.advance()
    assert g.passes == 101
    while p.audio.age < p.audio.fade_at:
        p.advance()
    assert list(p.audio.pending) == [0x2B + 2 * n]
    assert p.audio.index == (n + 1) % 8
print(
    "All eight grids, ten pictures, 45 waits, flag latch, dead heat, 180 finish counts, tally and fade pairs passed."
)
