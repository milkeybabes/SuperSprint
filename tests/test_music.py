"""Live sound-board controls. No audio written to disk."""

import os, sys

os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame as pg
from music_view import Player, Screen, RATE, CUES
from music_opm import pitch
from music_driver import glide, insert, chain

pg.mixer.pre_init(RATE, -16, 2, 512, allowedchanges=0)
pg.init()
assert abs(pitch(0x4A, 0) - 440) < 1e-6
panel = Screen()
p = Player(sys.argv[1], 0x28)
assert p.channel is not None
for cmd in CUES:
    p.action(cmd)
    block = p.run_block(125)
    assert len(block) == RATE * 2 and 0 < max(map(abs, block)) <= 30000
    panel.draw(p)
    p.action("pause")
    before = p.elapsed
    p.pump()
    assert p.elapsed == before
    p.action("pause")
p.action(0x28)
p.run_block(20)
p.action(("solo", 5))
assert p.mask == 223
p.action("engine")
p.run_block(10)
assert p.driver.owners()[5] == ((6, 1), (19, 50))
p.action("engine")
p.run_block(10)
assert p.driver.owners()[5] == ((6, 1),)
p.action("all")
for i in range(8):
    p.action(("mute", i))
assert not any(p.run_block(4))
m = bytearray(4096)
for i, priority in enumerate([12, 4, 12, 8]):
    m[0x348 + i] = priority * 4 + 1
    insert(m, 32, i)
assert list(chain(m, 0)) == [1, 3, 2] and m[0x348] == 0
for rate in (0, 1, 127, 255):
    for delta in (-1024, -1, 0, 1, 1024):
        m[0x588] = rate
        m[0x5A0] = delta & 255
        m[0x5B8] = delta >> 8 & 255
        glide(m, 0)
        got = int.from_bytes(bytes([m[0x5A0], m[0x5B8]]), "little", signed=True)
        assert abs(got) == max(0, abs(delta) - 2 * rate)
pg.quit()
print(
    "All 13 local requests, stereo buffers, pause, mute, solo, release, priority and glide checks passed."
)
