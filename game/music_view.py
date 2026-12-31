"""Interactive, local-only player for the supplied sound board."""

import pygame as pg
from array import array
from collections import deque
from music_driver import Driver, read_rom
from music_opm import OPM, RATE
from audio_device import needs_buffer, start_audio, submit
from sequencer import CUES

BG = "#10181f"
PANEL = "#1b2b37"
TEAL = "#8ee8de"
GOLD = "#ffbd77"
WHITE = "#e3ecee"
DIM = "#96adbd"


class Player:
    def __init__(self, path, cue):
        self.rom = read_rom(path)
        self.channel = (
            pg.mixer.Channel(0) if start_audio() else None
        )
        self.mute = 0
        self.solo = None
        self.reset(cue)

    def reset(self, cue):
        if self.channel:
            self.channel.stop()
        self.cue = cue
        self.driver = Driver(self.rom)
        self.chip = OPM()
        self.driver.command(cue)
        self.paused = self.engine = False
        self.history = [deque(maxlen=160) for _ in range(8)]
        self.elapsed = 0
        self.writes = 0

    def action(self, key):
        if key in CUES:
            self.reset(key)
        elif key in ("next", "prev"):
            self.reset(
                CUES[(CUES.index(self.cue) + (1 if key == "next" else -1)) % len(CUES)]
            )
        elif key == "restart":
            self.reset(self.cue)
        elif key == "pause":
            self.paused = not self.paused
            if self.channel:
                if self.paused:
                    self.channel.pause()
                else:
                    self.channel.unpause()
        elif key == "engine":
            self.engine = not self.engine
            self.driver.command(0x42 if self.engine else 0x47)
        elif key == "crash":
            self.driver.command(0x56)
        elif key == "all":
            self.solo = None
            self.mute = 0
        elif isinstance(key, tuple):
            name, i = key
            if name == "solo":
                self.solo = None if self.solo == i else i
            else:
                self.solo = None
                self.mute ^= 1 << i

    @property
    def mask(self):
        return self.mute if self.solo is None else 255 ^ (1 << self.solo)

    def run_block(self, n):
        samples = array("h")
        for _ in range(n):
            writes = self.driver.update()
            samples.extend(self.chip.render(writes, self.mask))
            self.writes += len(writes)
            self.elapsed += 1
            for i, c in enumerate(self.chip.channels):
                self.history[i].append(c.level)
        return samples

    def pump(self):
        if self.paused:
            return
        if self.channel and not needs_buffer(self.channel):
            return
        samples = self.run_block(6 if self.channel else 2)
        if self.channel:
            submit(self.channel, samples)


class Screen:
    def __init__(self):
        self.canvas = pg.Surface((1160, 776))
        self.fonts = {
            n: pg.font.SysFont("consolas,dejavusansmono,monospace", n)
            for n in (15, 17, 19, 28)
        }
        self.buttons = []

    def text(self, x, y, s, size=17, colour=WHITE):
        self.canvas.blit(self.fonts[size].render(s, True, colour), (x, y))

    def button(self, x, y, w, name, key, selected=False):
        r = pg.Rect(x, y, w, 34)
        self.buttons.append((r, key))
        pg.draw.rect(
            self.canvas, "#314556" if not selected else GOLD, r, border_radius=5
        )
        label = self.fonts[17].render(name, True, BG if selected else WHITE)
        self.canvas.blit(label, label.get_rect(center=r.center))

    def draw(self, p):
        self.buttons = []
        self.canvas.fill(BG)
        self.text(22, 14, "SUPER SPRINT  /  YM2151", 28)
        self.text(
            555,
            22,
            f"COMMAND ${p.cue:02X}     {p.elapsed*.008:7.2f} s     {p.writes:8d} writes",
            17,
            TEAL,
        )
        for i, v in enumerate(CUES):
            self.button(22 + i * 86, 62, 78, f"${v:02X}", v, p.cue == v)
        self.button(22, 109, 144, "Resume" if p.paused else "Pause", "pause", p.paused)
        self.button(178, 109, 145, "Restart", "restart")
        self.button(
            335, 109, 200, "Engine ON" if p.engine else "Engine OFF", "engine", p.engine
        )
        self.button(547, 109, 149, "Crash", "crash")
        self.button(708, 109, 142, "Hear all", "all")
        self.text(
            881,
            116,
            "Stereo" if p.channel else "Audio unavailable",
            17,
            TEAL if p.channel else GOLD,
        )
        for x, name in [
            (28, "YM"),
            (86, "KEY"),
            (156, "LEVEL / 1.28 s"),
            (505, "ALG"),
            (570, "FINE"),
            (647, "PRIORITY   low to high"),
        ]:
            self.text(x, 165, name, 15, DIM)
        for i, (voice, owners) in enumerate(zip(p.chip.channels, p.driver.owners())):
            y = 192 + 55 * i
            pg.draw.rect(self.canvas, PANEL, (22, y, 1115, 51), border_radius=4)
            colour = DIM if p.mask & (1 << i) else TEAL
            self.text(34, y + 14, str(i), 19, colour)
            self.text(85, y + 15, "ON" if voice.key else "--", 17, colour)
            for j, level in enumerate(reversed(p.history[i])):
                height = min(41, round(level * 30))
                if height:
                    pg.draw.line(
                        self.canvas,
                        colour,
                        (475 - 2 * j, y + 45),
                        (475 - 2 * j, y + 45 - height),
                    )
            self.text(514, y + 15, str(p.chip.r[32 + i] & 7))
            self.text(568, y + 15, f"{p.chip.r[48+i]>>2:2d}/64")
            chain = " > ".join(
                f"{effect:02X}/{priority}" for effect, priority in owners
            )
            self.text(
                647, y + 15, chain[-24:] or "--", 17, GOLD if len(owners) > 1 else WHITE
            )
            self.button(
                960,
                y + 8,
                76,
                "Mute",
                ("mute", i),
                bool(p.mute & 1 << i) and p.solo is None,
            )
            self.button(1044, y + 8, 82, "Solo", ("solo", i), p.solo == i)
        r = p.chip.r
        self.text(
            24,
            645,
            f'LFO   {["Saw","Square","Triangle","Noise"][r[27]&3]}   Rate ${r[24]:02X}    Pitch depth {p.chip.pm:3d}    Amplitude depth {p.chip.am:3d}',
            17,
            TEAL,
        )
        pg.draw.rect(self.canvas, PANEL, (938, 649, 185, 14))
        pg.draw.circle(self.canvas, GOLD, (1030 + round(86 * p.chip.lfo), 656), 6)
        self.text(
            24,
            680,
            "Each pair shows effect ID / priority. The highest priority controls the output. Meters are before mute.",
            17,
        )
        self.text(
            24,
            710,
            "Try $28, solo YM 5 and toggle the engine. Watch the original track stay in the list.",
            17,
            GOLD,
        )
        self.text(
            24,
            743,
            "Left / Right   command     Space   pause     R   restart     E   engine     C   crash     Esc   close",
            15,
            DIM,
        )
        return self.canvas


def run(path, cue):
    pg.mixer.pre_init(48000, -16, 2, 512, allowedchanges=0)
    pg.init()
    window = pg.display.set_mode((1160, 776), pg.RESIZABLE)
    pg.display.set_caption("Super Sprint / Sound board")
    screen = Screen()
    player = Player(path, cue)
    keys = {
        pg.K_LEFT: "prev",
        pg.K_RIGHT: "next",
        pg.K_r: "restart",
        pg.K_SPACE: "pause",
        pg.K_e: "engine",
        pg.K_c: "crash",
    }
    clock = pg.time.Clock()
    rect = window.get_rect()
    try:
        while True:
            for ev in pg.event.get():
                if (
                    ev.type == pg.QUIT
                    or ev.type == pg.KEYDOWN
                    and ev.key == pg.K_ESCAPE
                ):
                    return
                if ev.type == pg.KEYDOWN and ev.key in keys:
                    player.action(keys[ev.key])
                if (
                    ev.type == pg.MOUSEBUTTONDOWN
                    and ev.button == 1
                    and rect.collidepoint(ev.pos)
                ):
                    point = (
                        (ev.pos[0] - rect.x) * 1160 / rect.w,
                        (ev.pos[1] - rect.y) * 776 / rect.h,
                    )
                    for button, key in screen.buttons:
                        if button.collidepoint(point):
                            player.action(key)
                            break
            player.pump()
            surface = screen.draw(player)
            rect = surface.get_rect().fit(window.get_rect())
            window.fill(BG)
            window.blit(
                (
                    surface
                    if rect.size == surface.get_size()
                    else pg.transform.smoothscale(surface, rect.size)
                ),
                rect,
            )
            pg.display.flip()
            clock.tick(60)
    finally:
        pg.quit()
