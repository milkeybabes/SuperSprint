"""Check object dispatch, difficulty, animation, contact, audio and a live grid."""
import os
import sys
from types import SimpleNamespace
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg
from hazards import Hazards
from track_updates import Selector
from item_tables import item_tables

pg.init()
screen = pg.display.set_mode((1360,896))
b = Board(sys.argv[1])
t = b.hazards.cones
assert t.types == (8,8,8,8,3)
assert t.limits == [(12,14),(10,12),(8,10),(5,7)]
for course in range(8):
    for col,(low,high) in enumerate(t.limits):
        for stage in range(16):
            for flag in (0,1):
                cones = t.place(course,col,stage,flag)
                count = 4 if stage >= high or (not flag and stage >= low) else 0
                assert len(cones) == count
                assert [c.pos for c in cones] == t.sites[course][:count]
                assert [c.number for c in cones] == list(range(27,27+count))
for item in item_tables(b):
    assert len(item["xs"]) == len(item["ys"]) == 8*item["count"]
    for course in range(8):
        for site in range(item["count"]):
            i = course*item["count"] + site
            x,y = item["xs"][i]<<8,(item["ys"][i]+item["bias"])<<8
            if item["name"] == "Traffic cones":
                assert (x,y) == t.sites[course][site]
            if item["name"] == "Red bonus":
                assert (x,y) == b.road_bonus.sites[i]
            if item["name"] == "Poppers":
                assert (x//64,512-y//64) == (b.gate_tables.pair[0x51a8+i]*4,384-b.gate_tables.pair[0x51c0+i]*4)
for cone in t.place(4,1,12,0):
    for tick in range(1,26):
        cone.animate(tick)
    assert cone.frame == 2
    x,y = cone.pos
    car = SimpleNamespace(x=x-416-700,y=y-616,speed=0x1403)
    assert not cone.contact(car)
    car.x += 1
    assert cone.contact(car) and car.speed == 0x500
    assert not cone.contact(car) and car.speed == 0x500
    poses = set()
    for tick in range(26,64):
        cone.animate(tick)
        if not cone.gone:
            poses.add(cone.frame)
    assert cone.gone and poses >= {3,4,5,6}
p = Cabinet(b)
p.boot(quick=True)
p.stations.begin(range(1),0)
g=p.game
g.choose()
assert not p.driver.track.hazards.cones
g.stage=12
g.start()
for _ in range(g.sequence.ready+32):
    p.advance()
h=p.driver.track.hazards
assert len(h.cones)==4
p.render(screen)
h.cones[0].pos=(p.cars[0].x+416,p.cars[0].y+616)
h.cone_phase=3
p.advance()
assert h.cones[0].broken and h.cone_hit==0
assert 0x69 in p.audio.pending
for _ in range(40):
    p.advance()
assert h.cones[0].gone
g.start()
assert all(not c.broken for c in p.driver.track.hazards.cones)
print("All cone sites, thresholds, impacts, animation, sound and grid reset passed.")
pg.quit()
