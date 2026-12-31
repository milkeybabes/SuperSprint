"""Render the supplied MAME poses. Store only RGB digests of the references."""

import os, sys, hashlib

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
from play import Board, Cabinet, pg

pg.init()
s = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
p = Cabinet(b)
p.boot(quick=True)
g = p.game


def digest(y=0, height=384):
    p.render(s)
    rect = (20, 64 + 2 * y, 1024, height * 2)
    native = pg.transform.scale(s.subsurface(rect), (512, height))
    return hashlib.sha256(pg.image.tobytes(native, "RGB")).hexdigest()


g.dial.snap(11)
g.course = g.t.dial[11]
assert digest() == "dbe5574fc77627589af1ddf34ae3e522d2724c0a07c64f926de54b8389908151"
for seat in range(3):
    for h in range(32):
        p.display.wheel(s, seat, h)
g.dial.snap(8)
g.choose()
# The captured race is past the opening flag.
for _ in range(g.sequence.ready):
    p.advance()
g.sequence.advances = 50
# Position the four cars in the reference frame. Exclude both score strips.
for c, (heading, x, y) in zip(
    p.cars, [(21, 288, 48), (25, 53, 185), (24, 66, 234), (29, 85, 288)]
):
    c.x = x * 64
    c.y = (480 - y) * 64
    c.drawn_heading = heading
    c.drawn_style = 0
assert (
    digest(40, 320)
    == "bdf8fb2c0d68026fa57f9ad9c9e0013995987fc4fc1e9374bb08e8f645d54e60"
)
# The same MAME capture, including every alpha-layer pixel.
g.scores[3] = 40
g.board.update(g, 192)
assert digest() == "0f0a5f3470913d881cc5c8bc73f74b0a018d6b98a8f46df8a1ac06cd0fe98539"
assert list(g.board.rows(g)) == ["car", "coin", "coin", "drone"]
g.board.update(g, 255)
assert list(g.board.rows(g))[1] == "coin"
g.board.update(g, 256)
assert list(g.board.rows(g))[1] == "drone"
g.scores[0] = 1250
p.cars[0].laps = 2
g.board.update(g, 272)
assert g.board.blank == 0 and g.board.numbers[0] == (0, 0)
g.board.update(g, 288)
assert g.board.blank is None and g.board.numbers[0] == (1250, 2)
p.key(pg.K_6)
assert list(g.board.rows(g))[1] == "start"
p.render(s)
p.key(pg.K_2)
assert list(g.board.rows(g))[1] == "waiting"
p.render(s)
g.board.update(g, 384)
assert list(g.board.rows(g))[1] == "credit"
p.render(s)
print("Full race capture, score latch, leader flash, coin and join messages passed.")
for slot in range(8):
    p.reset(slot)
    assert p.road.get_size() == p.foreground.get_size() == (1024, 768)
print("Selector and race RGB digests, 96 wheel renders and eight road layers passed.")
