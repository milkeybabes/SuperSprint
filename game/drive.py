"""Live view of the Super Sprint computer driver. No emulator required."""

import argparse, base64, io, math
from pathlib import Path
import pygame as pg
from local_data import source_path
from atlas import car_sheet
from collision import advance, quarter_masks, shape_of
from driver import Board, Drone
from jump import spark_records

INK = "#101a24"
WHITE = "#eef4f7"
AQUA = "#84e2d6"
DIM = "#a2b9c9"
GOLD = "#ffc27d"
PAINT = ["#ffcb54", "#66dfff", "#ff7082", "#abff82"]
FONT = {}


def label(dst, x, y, msg, size=22, color=WHITE):
    if size not in FONT:
        FONT[size] = pg.font.Font(None, size)
    dst.blit(FONT[size].render(str(msg), True, color), (x, y))


def png(data):
    return pg.image.load(io.BytesIO(base64.b64decode(data))).convert()


def make_cars(b, humans=(0,), demo=False):
    from palette import object_pens, program

    if not hasattr(b, "car_art"):
        b.car_art = pg.image.load(
            io.BytesIO(base64.b64decode(car_sheet(b.chip)["image"]))
        )
        b.car_cache = {}
    pair = program(b.chip)
    sprites = {}
    for n in range(4):
        key = (n, n in humans, demo)
        if key not in b.car_cache:
            sheet = b.car_art.copy()
            sheet.set_palette(object_pens(pair, n, human=n in humans, demo=demo))
            sheet.set_colorkey(0)
            image = pg.transform.scale_by(sheet.convert_alpha(), 2)
            b.car_cache[key] = {
                (n, h, s): image.subsurface((64 * h, 64 * s, 64, 64))
                for h in range(32)
                for s in range(7)
            }
        sprites.update(b.car_cache[key])
    return sprites


class View:
    def __init__(self, b, slot, level):
        self.b = b
        self.sprites = make_cars(b, (), True)
        self.effects = spark_records(b.chip)
        self.selected = 0
        self.level = level
        self.paused = self.arrows = self.gates = self.solo = False
        self.trails = True
        self.inspect = False
        self.rate = 2
        self.rates = [0.25, 0.5, 1, 2, 4]
        self.reset(slot)

    def reset(self, slot):
        self.jump_view = False
        self.demo_track = None
        self.experiment = None
        self.slot = slot % 8
        self.track = self.b.tracks[self.slot]
        self.cars = [Drone.grid(self.b, self.slot, n) for n in range(4)]
        self.time = 0
        # Keep the index until we have extracted the priority bit. Two
        # visually identical black pens can be on opposite sides of a car.
        indexed = pg.image.load(io.BytesIO(base64.b64decode(self.track["pic"])))
        self.road = pg.transform.scale_by(indexed.convert(), 2)
        mask = indexed.copy()
        mask.set_palette([(255, 255, 255) if n & 8 else (0, 0, 0) for n in range(64)])
        front = indexed.convert_alpha()
        cover = pg.mask.from_threshold(mask.convert(), (255, 255, 255), (1, 1, 1, 255))
        self.foreground = pg.transform.scale_by(
            cover.to_surface(setsurface=front, unsetcolor=(0, 0, 0, 0)), 2
        )
        self.field = pg.Surface(self.road.get_size(), pg.SRCALPHA)
        f = self.track["field"]
        self.walls = pg.Surface(self.road.get_size(), pg.SRCALPHA)
        masks = quarter_masks()
        for i in range(3072):
            mask = masks[shape_of(f[i])]
            for q in range(4):
                if mask & (1 << q):
                    pg.draw.rect(
                        self.walls,
                        (255, 95, 90, 95),
                        (
                            16 * (i % 64) + 8 * (q % 2),
                            16 * (i // 64) + 8 * (q // 2),
                            8,
                            8,
                        ),
                    )
            if f[i] & 15:
                continue
            angle = (f[i + 3072] & 31) * math.pi / 16
            p = pg.Vector2(16 * (i % 64) + 8, 16 * (i // 64) + 8)
            u = pg.Vector2(math.cos(angle), -math.sin(angle))
            for v in [-4 * u, u.rotate(90) * 2, u.rotate(-90) * 2]:
                pg.draw.line(self.field, (127, 246, 228, 145), p + v, p + 4 * u)

    def advance(self, *, pair_mode="normal"):
        # 8E4A increments 0514 before extracting the low bits at 8E64.
        # Practice and the isolated studies retain their own zero-based clock.
        tick = self.time + getattr(self, "race_clock_offset", 0)
        advance(self.b, self.slot, self.cars, tick, self.level,
                pair_mode=pair_mode, demo_track=self.demo_track)
        self.time += 1
        if self.experiment == "Cap 8" and self.cars[3].flight.count == 31:
            self.paused = True
            self.experiment = "Step to see failure"
        if self.experiment and self.cars[3].flight.event in (
            "Touchdown",
            "Missed jump",
        ):
            self.paused = True
            self.experiment = None

    def key(self, k):
        if k in (pg.K_LEFT, pg.K_RIGHT):
            self.reset(self.slot + (1 if k == pg.K_RIGHT else -1))
        elif k in (pg.K_UP, pg.K_DOWN):
            self.level = (self.level + (1 if k == pg.K_UP else -1)) % 16
            self.reset(self.slot)
        elif k in (pg.K_j, pg.K_k):
            self.level = 3
            self.reset(1)
            self.selected = 3
            self.jump_view = self.solo = True
            self.arrows = self.inspect = self.gates = self.paused = False
            self.rate = 0
            self.experiment = "Normal" if k == pg.K_j else "Cap 8"
            if k == pg.K_k:
                self.cars[3].flight.cap = 8
            for _ in range(140):
                self.advance()
        elif k == pg.K_h:
            self.jump_view = not self.jump_view
            self.inspect = False
        elif k in (pg.K_w, pg.K_p):
            wall = k == pg.K_w
            self.level = 3
            self.reset(7 if wall else 0)
            self.paused = self.inspect = True
            self.arrows = self.gates = self.solo = False
            self.selected = 2
            for _ in range(205 if wall else 165):
                self.advance()
        elif k == pg.K_r:
            self.reset(self.slot)
        elif pg.K_1 <= k <= pg.K_4:
            self.selected = k - pg.K_1
        elif k == pg.K_PERIOD:
            self.paused = True
            self.advance()
        elif k in (pg.K_MINUS, pg.K_EQUALS, pg.K_PLUS):
            self.rate = min(4, max(0, self.rate + (-1 if k == pg.K_MINUS else 1)))
        else:
            option = {
                pg.K_SPACE: "paused",
                pg.K_g: "arrows",
                pg.K_x: "inspect",
                pg.K_c: "gates",
                pg.K_t: "trails",
                pg.K_s: "solo",
            }.get(k)
            if k == pg.K_x:
                self.jump_view = False
            if option:
                setattr(self, option, not getattr(self, option))

    def jump_detail(self, road, c):
        x, y = c.position
        f = c.flight
        # Show the original track and the selected pose at integer magnification.
        area = pg.Rect(2 * x - 116, 2 * y - 49, 232, 98).clamp(road.get_rect())
        zoom = pg.transform.scale_by(road.subsurface(area), 2)
        top = 438 if y < 204 else 16
        pg.draw.rect(road, INK, (14, top, 996, 315), border_radius=12)
        label(
            road,
            31,
            top + 17,
            "JUMP   /   " + (self.experiment or f.last).upper(),
            25,
            GOLD,
        )
        label(road, 368, top + 18, "4x  TRACK", 20, DIM)
        road.blit(zoom, (31, top + 51))
        label(
            road,
            522,
            top + 18,
            "CAR ARTWORK    /    HEADING " + str(c.drawn_heading),
            22,
            AQUA,
        )
        for n, style in enumerate((2, 0, 5)):
            left = 522 + 155 * n
            active = c.drawn_style == style
            pg.draw.rect(road, "#233747", (left, top + 50, 144, 124), border_radius=6)
            if active:
                pg.draw.rect(road, GOLD, (left, top + 50, 144, 124), 2, border_radius=6)
            pic = pg.transform.scale_by(self.sprites[c.car, c.drawn_heading, style], 2)
            road.blit(pic, pic.get_rect(center=(left + 72, top + 102)))
            label(
                road,
                left + 36,
                top + 148,
                "SET  " + str(style),
                21,
                GOLD if active else DIM,
            )
        value = f.peak if f.last in ("Touchdown", "Missed jump") else f.count
        label(road, 522, top + 193, f"TIME OVER GAP     {value} / 32", 22, WHITE)
        for n in range(32):
            pg.draw.rect(
                road,
                ("#ff8177" if n == 31 else AQUA) if n < value else "#344859",
                (522 + 14 * n, top + 224, 11, 19),
            )
        label(
            road,
            31,
            top + 270,
            "Zone "
            + str(c.zone)
            + "     /     "
            + ("Ramp flag set" if c.ramp else "Ramp flag clear"),
            22,
            AQUA,
        )
        label(
            road,
            522,
            top + 270,
            f"Y correction    {f.correction/64:+.2f} px   (up positive)",
            21,
            DIM,
        )

    def draw_car(self, road, car, pic, rect):
        # DD48 / DD60 select different priorities at B5E8. Route 1 crosses
        # above the deck. Route 2 keeps the normal playfield pen-8 mask.
        # Clip just this sprite so a lower car cannot erase one on top.
        if car.route in (1, 3) or car.ramp or car.carried or self.inspect or self.arrows:
            road.blit(pic, rect)
            return
        visible = pic.copy()
        area = rect.clip(road.get_rect())
        if area:
            visible.blit(self.foreground, (area.x - rect.x, area.y - rect.y),
                         area, special_flags=pg.BLEND_RGBA_SUB)
        road.blit(visible, rect)

    def render(self, out):
        out.fill(INK)
        label(out, 20, 20, "SUPER SPRINT", 38)
        label(out, 236, 26, "COMPUTER DRIVERS    /    T-11", 23, AQUA)
        label(
            out,
            730,
            23,
            f"SLOT  {self.slot}       SETTING  {self.level:02}       {self.rates[self.rate]:g}x",
            25,
            GOLD,
        )
        label(
            out,
            1075,
            24,
            ("PAUSED" if self.paused else "RUNNING")
            + f"     /     {self.time:06} ticks",
            23,
            AQUA,
        )
        road = out.subsurface((20, 64, 1024, 768))
        road.blit(self.road, (0, 0))
        moving = next((c.player.track.gates for c in self.cars if c.player), None)
        if self.demo_track is not None:
            moving = self.demo_track.gates
        if moving:
            import gate_view

            if self.inspect:
                gate_view.patch(self, moving)
        if self.inspect:
            road.blit(self.walls, (0, 0))
        if self.arrows:
            road.blit(self.field, (0, 0))
        car = self.cars[self.selected]
        if self.gates:
            for i, v in enumerate(self.track["race"]):
                if v >> 4 == car.expected:
                    pg.draw.rect(road, GOLD, (32 * (i % 32), 32 * (i // 32), 32, 32), 2)
        if any(c.player for c in self.cars):
            from hazard_view import draw_road

            draw_road(self, road)
        bonus = getattr(getattr(self, "game", None), "bonus", None)
        if bonus:
            bonus.draw(road)
        if self.demo_track is not None and self.demo_track.state == "Live":
            from hazard_view import draw_object

            site = self.track["index"] * 8 + self.demo_track.site
            perf = self.b.performance
            draw_object(road, self.b.hazards, 3, 0,
                        (perf.xsites[site] << 8, (perf.ysites[site] + 31) << 8))
        if moving:
            gate_view.draw(self, road, moving)
        for c in sorted(self.cars, key=lambda d: d == car):
            if self.solo and c != car:
                continue
            col = getattr(self, "colours", PAINT)[c.car]
            if self.trails and len(c.trail) > 1:
                pg.draw.lines(road, col, False, [(x * 2, y * 2) for x, y in c.trail], 2)
            x, y = c.display_position
            pos = x * 2, y * 2
            pic = self.sprites[
                c.car, c.drawn_heading, c.drawn_style if c.drawn_style < 7 else 0
            ]
            if (
                c == car
                and not c.carried
                and (not hasattr(self, "game") or self.inspect or self.arrows)
                and not getattr(self, "demo_mode", False)
            ):
                pg.draw.circle(road, WHITE, pos, 25, 2)
                if self.arrows or self.paused:
                    pg.draw.rect(
                        road, col, (c.cell % 64 * 16, c.cell // 64 * 16, 16, 16), 2
                    )
            rect = pic.get_rect(center=pos)
            self.draw_car(road, c, pic, rect)
        for c in self.cars:
            if self.solo and c != car:
                continue
            for s in c.flight.sparks:
                for ox, oy, pen in self.effects[s.kind, s.frame]:
                    px = s.x // 64 + ox
                    py = 512 - s.y // 64 + oy
                    pg.draw.rect(
                        road,
                        (255, 115 + pen * 9, 50 + pen * 12),
                        (px * 2, py * 2, 2, 2),
                    )
        if any(c.rescue for c in self.cars):
            from rescue_view import live

            live(self, road)
        if self.jump_view:
            self.jump_detail(road, car)
        if self.inspect and not car.carried:
            x, y = car.display_position
            pg.draw.rect(road, GOLD, (2 * x - 24, 2 * y - 24, 48, 48), 1)
            pg.draw.rect(road, AQUA, (2 * x - 14, 2 * y - 14, 28, 28), 1)
            for px, py, shape, hit, ignored in car.hit.probes:
                pg.draw.circle(road, INK, (px * 2, py * 2), 6)
                pg.draw.circle(
                    road,
                    GOLD if ignored and hit else "#ff575b" if hit else AQUA,
                    (px * 2, py * 2),
                    4,
                )
            # Place a magnified copy on the opposite side of the track.
            area = pg.Rect(2 * x - 58, 2 * y - 46, 116, 92).clamp(road.get_rect())
            zoom = pg.transform.scale_by(road.subsurface(area), 3)
            left = 18 if x > 256 else 634
            pg.draw.rect(road, INK, (left, 18, 372, 366), border_radius=10)
            label(road, left + 12, 29, "PROBES   /   3x", 22, AQUA)
            label(road, left + 194, 29, car.hit.last, 21, GOLD)
            road.blit(zoom, (left + 12, 54))
            label(
                road,
                left + 12,
                340,
                "Cyan   clear      Red   hit      Gold   filtered",
                20,
            )
            label(
                road, left + 12, 360, "Boxes mark 7 and 12 pixels from centre", 19, DIM
            )
        panel = out.subsurface((1060, 64, 280, 768))
        panel.fill("#1a2936")
        label(panel, 16, 16, "CAR          LAPS       NEXT       SPEED", 19, DIM)
        for n, c in enumerate(self.cars):
            y = 48 + n * 42
            if n == self.selected:
                pg.draw.rect(panel, "#304657", (8, y - 5, 264, 36), border_radius=5)
            for x, v in zip(
                [21, 103, 169, 231], [n + 1, c.laps, c.expected, c.speed >> 8]
            ):
                label(panel, x, y + 3, v, 24, PAINT[n])
        c = car
        y, x = divmod(c.cell, 64)
        raw = self.track["race"][y // 2 * 32 + x // 2]
        label(
            panel,
            16,
            237,
            f"DRIVER  {c.car+1}    /    "
            + ("HOLD" if c.held is not None else "RAMP" if c.ramp else "FOLLOW"),
            26,
            PAINT[c.car],
        )
        rows = [
            ("Probe cell", f"{x}, {y}"),
            ("Guide byte", f"${c.guide:02X}"),
            ("Road heading", c.guide & 31),
            ("Car heading", c.heading),
            ("Zone / route", f"{c.zone} / {c.route}"),
            ("Car set", c.style),
            ("Race byte", f"${raw:02X}"),
            ("Speed target", c.target),
            ("Speed (8.8)", f"${c.speed:04X}"),
            ("Progress", c.progress),
        ]
        if self.inspect:
            h = c.hit
            rows = [
                ("Mask", f"{h.mask:03b}"),
                *[
                    (
                        "Probe " + str(i + 1),
                        f"${p[2]:02X} "
                        + ("skip" if p[3] and p[4] else "hit" if p[3] else "open"),
                    )
                    for i, p in enumerate(h.probes)
                ],
                ("Response", h.response),
                ("Wall starts", h.walls),
                ("Bumps", h.bumps),
                ("Close bits", f"{h.close:04b}"),
                ("Speed (8.8)", f"${c.speed:04X}"),
                ("Route", c.route),
            ]
        if self.jump_view:
            j = c.flight
            rows = [
                ("Last event", j.last),
                ("Zone", c.zone),
                ("Road / car", f"{c.guide&31} / {c.heading}"),
                ("Set / drawn", f"{c.style} / {c.drawn_style}"),
                ("Speed index", c.speed >> 8),
                ("Travel", f"${j.travel:04X}"),
                ("Gap counter", f"{j.count} / 32"),
                ("Peak count", j.peak),
                ("Landings", j.landings),
                ("Misses", j.failures),
            ]
        for i, (a, v) in enumerate(rows):
            label(panel, 16, 282 + i * 31, a, 22, DIM)
            label(panel, 155 if self.jump_view else 193, 282 + i * 31, v, 22, WHITE)
        for i, (a, v) in enumerate(
            [
                ("G    Guidance", self.arrows),
                ("C    Next checkpoint", self.gates),
                ("T    Trails", self.trails),
                ("S    Solo view", self.solo),
            ]
        ):
            label(panel, 16, 620 + i * 35, a, 22)
            label(
                panel, 224, 620 + i * 35, "ON" if v else "OFF", 21, AQUA if v else DIM
            )
        label(
            out,
            20,
            853,
            "J   Jump     K   Slow jump     H   Detail     X   Probes     W/P   Contacts     Arrows   Track / setting     1-4   Car     Space   Pause     .   Step     -/+   Rate     R   Reset     Esc   Exit",
            22,
            DIM,
        )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--slot", type=int, choices=range(8), default=5)
    p.add_argument("--level", type=int, choices=range(16), default=3)
    p.add_argument(
        "--rom", default=source_path()
    )
    args = p.parse_args()
    if not Path(args.rom).exists():
        p.error("Place ssprint.zip in assets or use --rom PATH")
    pg.init()
    screen = pg.display.set_mode((1360, 896), pg.RESIZABLE)
    pg.display.set_caption("Super Sprint  /  T-11 driver study")
    frame = pg.Surface((1360, 896))
    view = View(Board(args.rom), args.slot, args.level)
    clock = pg.time.Clock()
    debt = 0
    while True:
        dt = min(0.1, clock.tick(60) / 1000)
        box = frame.get_rect().fit(screen.get_rect())
        for ev in pg.event.get():
            if ev.type == pg.QUIT or ev.type == pg.KEYDOWN and ev.key == pg.K_ESCAPE:
                pg.quit()
                return
            if ev.type == pg.KEYDOWN:
                view.key(ev.key)
            if ev.type == pg.MOUSEBUTTONDOWN and box.collidepoint(ev.pos):
                x = (ev.pos[0] - box.x) * 1360 / box.w
                y = (ev.pos[1] - box.y) * 896 / box.h
                if x >= 1060 and 107 <= y < 275:
                    view.selected = int((y - 107) // 42)
                elif 20 <= x < 1044 and 64 <= y < 832:
                    pos = pg.Vector2(x - 20, y - 64) / 2
                    view.selected = min(
                        view.cars, key=lambda c: pos.distance_to(c.position)
                    ).car
        if not view.paused:
            debt += dt * 60 * view.rates[view.rate]
            while debt >= 1 and not view.paused:
                view.advance()
                debt -= 1
        if view.paused:
            debt = 0
        view.render(frame)
        screen.fill(INK)
        screen.blit(pg.transform.scale(frame, box.size), box)
        pg.display.flip()


if __name__ == "__main__":
    main()
