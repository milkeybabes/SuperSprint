"""Present the cabinet picture or the full instrument panel."""
import pygame as pg

CABINET = pg.Rect(20, 64, 1024, 768)
PANEL = (1360, 896)


class Screen:
    def __init__(self, debug, fullscreen=None):
        self.debug = debug
        self.frame = pg.Surface(PANEL)
        self.cabinet = self.frame.subsurface(CABINET)
        self.fullscreen = bool(fullscreen)
        desktop = pg.display.get_desktop_sizes()[0]
        bounds = pg.Rect(0, 0, int(desktop[0] * .94), int(desktop[1] * .90))
        native = self.frame if debug else self.cabinet
        self.window_size = native.get_size()
        if not bounds.contains(native.get_rect()):
            self.window_size = native.get_rect().fit(bounds).size
        self.open()

    def open(self):
        if self.fullscreen:
            try:
                self.window = pg.display.set_mode((0, 0), pg.FULLSCREEN)
            except pg.error:
                self.fullscreen = False
        if not self.fullscreen:
            self.window = pg.display.set_mode(self.window_size, pg.RESIZABLE)
        pg.display.set_caption("Super Sprint · Debug" if self.debug else "Super Sprint")

    def toggle(self):
        if not self.fullscreen:
            self.window_size = self.window.get_size()
        self.fullscreen = not self.fullscreen
        self.open()

    def present(self, study=False):
        source = self.frame if self.debug or study else self.cabinet
        box = source.get_rect().fit(self.window.get_rect())
        self.window.fill((0, 0, 0))
        if box.size == source.get_size():
            self.window.blit(source, box)
        elif box.width and box.height:
            pg.transform.scale(source, box.size, self.window.subsurface(box))
        pg.display.flip()
