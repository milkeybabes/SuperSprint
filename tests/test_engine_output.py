"""Measure both outputs through the real cabinet and pygame's PCM buffer."""
import os
import sys
from array import array

os.environ["SDL_AUDIODRIVER"] = os.environ["SDL_VIDEODRIVER"] = "dummy"
from play import pg, Board, Cabinet, control
from race_audio import Mixer
from sound import RATE, SoundTables
from sound_view import Output

pg.mixer.pre_init(RATE, -16, 2, 256, allowedchanges=0)
pg.init()
pg.display.set_mode((1, 1))
b = Board(sys.argv[1])
tables = SoundTables(b.chip)


def peaks(samples):
    return tuple(max(map(abs, samples[i::2])) for i in (0, 1))


for cmd in (0x42, 0x48, 0x4E):
    raw, desktop = Mixer(tables), Mixer(tables, desktop=True)
    for mix in (raw, desktop):
        mix.send(cmd)
        mix.send(cmd + 1)
    before, after = raw.render(50), desktop.render(50)
    assert min(peaks(after)) > 3500
    assert raw.fm.m == desktop.fm.m
    if cmd != 0x4E:
        assert min(peaks(before)) == 0
    print(f"Engine {cmd:02X} L/R peaks {peaks(before)} -> {peaks(after)}")

for cmd in (0x45, 0x54, 0x56, 0x59, 0x5A, 0x5B, 0x5E, 0x61, 0x63, 0x65, 0x68):
    raw, desktop = Mixer(tables), Mixer(tables, desktop=True)
    for mix in (raw, desktop):
        mix.send(cmd)
    old, new = raw.render(60), desktop.render(60)
    assert min(peaks(new)) > 0
    if cmd in (0x61, 0x63, 0x65):
        assert min(peaks(new)) > 1.9 * min(peaks(old))
    else:
        assert new == old, hex(cmd)

p = Cabinet(b)
p.boot()
out = Output(b)
assert out.channel
for key in (pg.K_5, pg.K_1, pg.K_1, pg.K_RETURN):
    p.key(key)
p.advance()
for _ in range(p.game.sequence.ready):
    p.advance()
assert p.audio.pending[-1] == 0x42
codes = set()
keys = []
for i in range(150):
    control(p.cars[0], 0, 63 if i < 80 else 0)
    p.advance()
    codes.update(p.audio.pending)
    # Clock one 24 ms buffer at a time without relying on host scheduling.
    if i % 3 != 2:
        out.channel.stop()
        out.update(p, p, None)
        current = out.channel.get_sound()
        assert current is not None
        if i in (60, 120):
            assert min(peaks(array("h", current.get_raw()))) > 2000
    keys.append(p.audio.mixer.opm.r[45])
assert {0x43, 0x44} <= codes and keys[10] < keys[79] and keys[139] < keys[79]
print("Cabinet pedal, rising and falling pitch, stereo PCM and effects passed.")
pg.quit()
