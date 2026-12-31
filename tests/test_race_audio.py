"""Cross-check an uninterrupted session and a real slot-zero run."""

import os, sys, hashlib

os.environ["SDL_AUDIODRIVER"] = os.environ["SDL_VIDEODRIVER"] = "dummy"
from play import Board, PlayerView, pg, control
from music_driver import Driver
from sound_view import Output
from sound import SoundTables
from race_audio import Race, Shop, Mixer
from hazards import WATER, WIND, OIL

b = Board(sys.argv[1])
tables = SoundTables(b.chip)
driver = Driver(tables.rom)
# Pairs give request and number of subsequent 8 ms updates.
schedule = [
    (0x28, 160),
    (0x29, 10),
    (0x42, 2),
    (0x43, 23),
    (0x45, 18),
    (0x5E, 56),
    (0x59, 30),
    (0x5A, 40),
    (0x5B, 20),
    (0x47, 1),
    (0x56, 1),
    (0x54, 90),
    (0x57, 1),
    (0x42, 90),
    (0x55, 25),
    (5, 0),
    (0x2A, 800),
    (0x2B, 160),
    (0x3F, 100),
    (0x5C, 45),
]
digest = hashlib.sha256()
count = 0
for cmd, steps in schedule:
    driver.command(cmd)
    for _ in range(steps):
        writes = driver.update()
        count += len(writes)
        digest.update(repr((writes, driver.owners())).encode())
assert (
    count == 44549
    and digest.hexdigest()
    == "e81f4fbd7cf8687253926a44fa51975fc731a0a776999332b5c0f449fc3035b5"
)
print("Mixed 6502 reference matched. 44,549 writes over 1,672 updates.")
pg.mixer.pre_init(24000, -16, 2, 256)
pg.init()
screen = pg.display.set_mode((1360, 896))
p = PlayerView(b, 0)
out = Output(b)
p.key(pg.K_F11)
out.update(p, p, None)
assert out.channel and out.channel.get_busy()
a = p.audio
assert a.history[-1][1] == 0x28
timeline = {}
for tick in range(5000):
    control(p.cars[0], 0, 63 if tick < 220 else 0)
    p.advance()
    timeline[tick] = list(a.pending)
    a.pending.clear()
    if a.winner is not None:
        break
assert timeline[0][:3] == [0x29, 0x42, 0x43]
assert timeline[130][-4:] == [0x45, 0x47, 0x56, 0x54]
assert timeline[287][:2] == [0x57, 0x42] and 0x55 in timeline[333]
assert a.winner == 3 and timeline[tick][-2:] == [5, 0x2A]
for i in range(390):
    p.advance()
assert not a.pending
p.advance()
assert list(a.pending) == [0x2B]
p.render(screen)
p.reset(1)
assert p.audio.index == 1
for i in range(8):
    a = Race(b, 0, i)
    p.cars[0].laps = p.cars[1].laps = 4
    a.step(p.cars, 1)
    assert a.winner == 0 and list(a.pending)[-2:] == [5, 42 + 2 * i]
    for _ in range(451):
        a.results()
    assert a.pending[-1] == 43 + i * 2 and a.index == (i + 1) % 8
p.reset(1)
a = p.audio
u = p.driver.track
u.state = "Collected"
u.hazards.events.extend(
    [(2, 0, WATER, ""), (2, 0, WIND, ""), (2, 2, OIL, ""), (2, 1, OIL, "")]
)
a.step(p.cars, 2)
assert list(a.pending)[-4:] == [0x5B, 0x59, 0x5A, 0x5E]
out.update(p, p, None)
saved = a.mixer
p.key(pg.K_e)
p.driver.spanners = 3
p.key(pg.K_2)
for _ in range(90):
    p.shop_audio.advance()
assert list(p.shop_audio.pending) == [0x3F, 0x5C, 0x5C, 0x5C, 0x67]
out.update(p, p, None)
p.key(pg.K_e)
out.enabled = False
out.update(p, p, None)
assert a.mixer is saved and out.channel.get_volume() == 0
mix = Mixer(tables)
mix.send(0x28)
mix.send(0x61)
pcm = mix.render(10)
assert len(pcm) == 3840 and any(pcm) and mix.pair.seq.voices
mix.send(5)
assert not mix.pair.seq.voices and not any(mix.fm.owners())
pg.quit()
print(
    "Live controls, finish, all eight fades, shop, status panel and stereo output passed."
)
