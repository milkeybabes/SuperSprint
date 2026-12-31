"""Check five crossings, including partial coverage and coincident cars."""
import os
import sys
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg

pg.init()
pg.display.set_mode((1, 1))
out = pg.Surface((1360, 896))
p = Cabinet(Board(sys.argv[1]))
p.boot()
demo = p.idle
centres = {5: [(45, 18)], 6: [(24, 32), (39, 32)], 7: [(34, 20), (34, 27)]}
for _ in range(8):
    demo.grid()
    v = demo.demo
    gates = v.demo_track.gates
    slot = v.slot
    assert len(gates.doors) == {3: 3, 4: 1, 7: 1}.get(slot, 0)
    opened, closed, hidden = set(), set(), set()
    for n, (x, y) in enumerate(centres.get(slot, [])):
        pic = v.sprites[0, 0, 0]
        rect = pic.get_rect(center=(16*x+8, 16*y+8))
        c = v.cars[0]
        c.route = 1
        canvas = pg.Surface((1024, 768), pg.SRCALPHA)
        canvas.fill((31, 23, 38, 255))
        v.draw_car(canvas, c, pic, rect)
        top = pg.image.tobytes(canvas.subsurface(rect), "RGBA")
        assert pg.mask.from_surface(canvas.subsurface(rect)).count() > 0
        c.route = 2
        v.draw_car(canvas, c, v.sprites[1, 0, 0], rect)
        assert pg.image.tobytes(canvas.subsurface(rect), "RGBA") == top
        canvas.fill((0,0,0,0))
        v.draw_car(canvas, c, pic, rect)
        assert not pg.mask.from_surface(canvas.subsurface(rect)).count()
        c.route = 0
    item = v.demo_track
    seen = False
    for t in range(2200):
        demo.advance()
        if slot == 7 and t == 1:
            assert v.cars[2].speed > 0
        if not seen and item.state == "Live":
            seen = True
            assert item.reference == 0 and item.selector.cursor == 0
            if slot != 2:  # The recording ends early on Track 1.
                assert item.site == 0
            p.render(out)
            j = v.track["index"] * 8 + item.site
            x = p.b.performance.xsites[j] * 4
            y = 512 - (p.b.performance.ysites[j] + 31) * 4
            for dx, dy, pen in p.b.hazards.art[3][0]:
                rgb = out.get_at((20 + 2*(x+dx), 64 + 2*(y+dy)))[:3]
                assert rgb == (240, 240 if pen == 3 else 160, 0), (slot, dx, dy, rgb)
        if t % 100 == 0:
            p.render(out)
        for d in gates.doors:
            if d.open and not any(gates.values(d)):
                opened.add(d.n)
            if d.label == "Closed" and any(gates.values(d)):
                closed.add(d.n)
        for c in v.cars:
            if c.route != 2:
                continue
            px, py = c.display_position
            for n, (x, y) in enumerate(centres.get(slot, [])):
                if abs(px - 8*x - 4) < 30 and abs(py - 8*y - 4) < 27:
                    pic = v.sprites[c.car, c.drawn_heading, c.drawn_style]
                    rect = pic.get_rect(center=(2*px, 2*py))
                    canvas.fill((0,0,0,0),rect)
                    v.draw_car(canvas,c,pic,rect)
                    if not pg.mask.from_surface(canvas.subsurface(rect)).count():
                        hidden.add(n)
        if demo.timer:
            break
    print(slot, v.time, opened, closed, hidden, flush=True)
    assert seen
    while demo.phase == 1:
        demo.advance()
    if slot != 2:
        assert item.pickups == int(slot in (0, 1, 7))
    assert opened == closed == set(range(len(gates.doors)))
    assert hidden == set(range(len(centres.get(slot, []))))
    assert any(c.laps == 4 for c in v.cars)
pg.quit()
