"""The cabinet must fill a 4:3 screen and never stretch on a widescreen."""
import os
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame as pg
from screen import Screen

pg.init()
for debug in (False, True):
    display = Screen(debug)
    assert not display.fullscreen
    display.toggle()
    assert display.fullscreen
    display.toggle()
    assert not display.fullscreen
    display.frame.fill("red")
    display.cabinet.fill("green")
    for size in ((1024, 768), (1920, 1080), (800, 600), (720, 1280)):
        display.window = pg.display.set_mode(size, pg.RESIZABLE)
        display.present()
        assert display.window.get_at(display.window.get_rect().center) == pg.Color("green")
        if debug:
            view = display.frame.get_rect().fit(display.window.get_rect())
            assert display.window.get_at(view.topleft) == pg.Color("red")
        else:
            w, h = size
            width, height = min(w, h*4//3), min(h, w*3//4)
            x, y = (w-width)//2, (h-height)//2
            for point in ((x, y), (x+width-1, y+height-1)):
                assert display.window.get_at(point) == pg.Color("green")
            if x or y:
                assert display.window.get_at((0, 0)) == pg.Color("black")
pg.quit()
print("Display crop, borders, scaling and toggles passed.")
