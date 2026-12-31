import os, sys, tempfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame as pg
from play import Cabinet, Board
from records import Scores, Entry, encode, decode, factory

pg.init()
screen = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
assert factory(b)[:4] == bytes.fromhex("03e846d6")
assert decode(factory(b)[-4:]) == (710, "HI ")
assert encode(1000, "RWW") == factory(b)[:4]
e = Entry(955, 5)
for k in [-2, 1] * 6:
    e.step(k, 0, False)
assert e.choice == 0
e.step(-2, 0, False)
assert e.letter == "B" and e.left == 6
assert not e.step(1, 25, False) and e.letter == "A"
assert e.step(0, 26, False) == "letter"
assert e.step(0, 1, False) == None and not e.step(0, 63, False)
for _ in range(7):
    e.step(1, 0, False)
assert e.step(0, 0, True) == "erase" and e.name == "" and e.letter == "A"
# RGB checksums of the three MAME references at native resolution.
from zlib import crc32

p = Cabinet(b)
p.boot()
def picture():
    p.render(screen)
    return pg.transform.scale(screen.subsurface((20,64,1024,768)), (512,384))

def checksum(surface):
    return crc32(pg.image.tobytes(surface, "RGB"))

plain = picture()
p.key(pg.K_6)
single = picture()
for x in (0, 320):
    rect = (x, 0, 160, 32)
    assert checksum(single.subsurface(rect)) == checksum(plain.subsurface(rect))
assert checksum(single) != checksum(plain)
p.key(pg.K_5)
p.key(pg.K_7)
assert checksum(picture()) == 0xB119F153
for _ in range(127):
    p.advance()
assert checksum(picture()) == 0xB119F153
p.advance()
assert checksum(picture()) == 0xFA3EE561
for _ in range(5):
    p.idle.grid()
for _ in range(202):
    p.advance()
race = picture()
assert checksum(race.subsurface((0,0,512,32))) == 0xB4A5EDA7
assert checksum(race.subsurface((0,376,512,8))) == 0x8AFB40A3
p.key(pg.K_5)
assert p.idle.prompt_phase == 0 and p.stations.credit(0) == 2
assert checksum(picture().subsurface((0,0,512,32))) != 0xB4A5EDA7

p = Cabinet(b)
with tempfile.TemporaryDirectory() as root:
    path = Path(root) / "scores.bin"
    path.write_bytes(factory(b))
    p.boot(path)
    g = p.game
    assert g.book.rank(710) == 200 and g.book.rank(711) == 29 and g.book.rank(990) == 2
    for j in range(8):
        assert p.idle.phase == 3
        p.render(screen)
        for _ in range(240):
            p.advance()
        assert p.idle.phase == 5 and p.idle.visits == (j + 1) % 5
        p.render(screen)
        for _ in range(200):
            p.advance()
        demo = p.idle.demo
        assert demo.slot == g.t.slots[(j + 1) % 8] and all(
            c.laps == 2 and not c.player for c in demo.cars
        )
        p.render(screen)
        # Row 47 contains TRACK and the course digit only. A title prompt
        # here overwrites the last letter and the digit on every course.
        footer = pg.Rect(0, 752, 23 * 16, 16)
        expected = demo.road.subsurface(footer).copy()
        p.display.text(expected, 32, 0, "TRACK  " + str(p.idle.course + 1), p.display.ink(4))
        actual = screen.subsurface(footer.move(20, 64))
        assert pg.image.tobytes(actual, "RGB") == pg.image.tobytes(expected, "RGB")
        doors = demo.demo_track.gates.doors
        if demo.slot == 3:
            assert [d.closing for d in doors] == [False, True, True]
        if demo.slot in (4, 7):
            assert doors[0].closing
        if doors:
            pens = demo.demo_track.gates.t.door_pens
            assert [pens[i] for i in (3, 5, 11, 15)] == [
                (0,96,64), (192,0,0), (96,96,192), (0,0,0)]
        while p.idle.phase == 1:
            holding = p.idle.timer
            before = [d.timer for d in doors]
            p.advance()
            if holding > 1 and (demo.time + 180 - holding) % 257:
                for d, old in zip(doors, before):
                    assert d.timer == old + 1 or (old >= d.limit and d.timer == 0)
        print("Demo", demo.slot, demo.time, flush=True)
        assert demo.time < 61 * 211 and not p.audio.pending
    p.key(pg.K_1)
    assert g.state == "attract"
    p.key(pg.K_5)
    p.key(pg.K_1)
    assert list(p.audio.pending) == [0x25, 0x28] and g.state == "select"
    g.choose()
    g.base[0] = 9550
    p.cars[3].laps = 4
    p.cars[3].progress = 62
    p.advance()
    for _ in range(800):
        if g.state == "continue":
            break
        p.advance()
    assert g.entry and g.counter == 16
    score = g.scores[0] // 10
    p.render(screen)
    for _ in range(3):
        p.key(pg.K_RETURN)
        p.advance()
        p.advance()
    assert g.state == "attract" and (score, "AAA") in Scores(b, path).rows()
    assert list(p.audio.pending)[-4:] == [0x67] * 3 + [0x3E]
    saved = path.read_bytes()
    assert len(saved) == 120 and saved[:116] == factory(b)[:116]
    p.boot(path, trial=True)
    g.advance(0, 63)
    for _ in range(1400):
        p.advance()
    assert (
        g.state == "attract"
        and (955, "A  ") in g.book.rows()
        and path.read_bytes() == saved
    )
    p.boot(path, trial=True)
    p.key(pg.K_5)
    p.key(pg.K_RETURN)
    p.advance()
    assert g.state == "return" and g.entry is None
    for _ in range(60):
        p.advance()
    assert g.state == "race"
print("Attract and score checks passed.")
pg.quit()

# Check the complete 6502 reply stream against a reference capture, including ties.
import hashlib

digest = hashlib.sha256()
scores = Scores(b)
scores.data = factory(b)
for i in range(64):
    scores.submit(955 + i % 8, ("ABC", " A ", "XYZ", "DEF")[i % 4])
    digest.update(scores.data)
    for n, letters in scores.rows():
        digest.update(n.to_bytes(2, "big") + letters.encode("ascii"))
assert (
    digest.hexdigest()
    == "a82db506270c8ec871d0f0775464973f352f0e48833da78295b580f023dc241a"
)
