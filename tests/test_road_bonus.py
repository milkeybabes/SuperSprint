"""Paid Track 5, both point pictures, a missed pickup and finish gates."""
import os
import sys
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg
from road_bonus import RoadBonus
from track_updates import Selector

pg.init()
screen = pg.display.set_mode((1360, 896))
b = Board(sys.argv[1])
p = Cabinet(b)
p.boot(quick=True)
p.stations.begin(range(1), 0)
g = p.game
g.choose()
assert g.bonus is None
g.dial.snap(g.t.dial.index(4))
g.choose()
assert g.slot == 3 and g.bonus
for _ in range(g.sequence.ready + 550):
    p.advance()
assert g.bonus.position in b.road_bonus.sites[32:40]
p.render(screen)

# The first pickup in the video is the sixth site. Compare the fully
# expanded pictures by counting the red pixels, including the numerals.
assert b.road_bonus.sites[37] == (408 * 64, 184 * 64)
cars = [SimpleNamespace(car=i, x=0, y=0) for i in range(4)]
for kind, red, points in [(1, 121, 100), (2, 120, 150)]:
    item = RoadBonus(b, 4, Selector())
    draws = iter([kind - 1, 5])
    item.draw_number = lambda: next(draws)
    for tick in range(1, 551):
        item.step(cars, tick, True)
    assert item.kind == kind and item.pose == 6
    surface = pg.Surface((1024, 768))
    item.draw(surface)
    assert sum(surface.get_at((x*2, y*2))[:3] == (208, 0, 0)
               for x in range(408,424) for y in range(312,328)) == red
    cars[0].x, cars[0].y = item.position[0]-416, item.position[1]-616
    for tick in range(551, 556):
        item.step(cars, tick, True)
    assert item.position is None and item.points == [points, 0, 0, 0]
    cars[0].x = cars[0].y = 0
    print("Picture", 250-points, "credited", points)

item = RoadBonus(b, 4, Selector())
for tick in range(1, 945):
    item.step(cars, tick, True)
assert item.position is None and not any(item.points)
g.bonus.phase = 3
g.bonus.kind = 1
g.bonus.position = p.cars[0].x + 416, p.cars[0].y + 616
p.advance()
assert g.scores[0] == g.base[0] + 10 * (p.cars[0].progress - 2) + 100
p.cars[3].laps = 4
p.advance()
assert g.state == "finish"
gates = p.driver.track.gates
poses = set()
for _ in range(179):
    p.advance()
    poses.add(tuple(d.ref for d in gates.doors))
assert len(poses) > 1 and g.state == "finish"
p.advance()
assert g.state == "results"

# Recreate the order and lap times displayed on frame 3820.
from championship import Record, standings
records = [Record(progress=length, time=(t*length+14)//15, best=best) for length,t,best in
           [(12,165,158), (14,86,86), (13,88,88), (15,82,82)]]
rows = standings(g.t, 3, records)
assert [r.car for r in rows] == [3,1,2,0]
assert [tuple(n-10 for n in r.awards(101)) for r in rows] == [
    (1000,180,130), (500,140,90), (250,120,70), (0,0,0)]
pg.quit()
