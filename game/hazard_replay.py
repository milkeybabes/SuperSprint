"""Reproducible approach on slot 1. The fixture supplies controls only."""

from driver import Drone
from handling import Human, control
from hazards import Hazards
from collision import advance

CONTACTS = (496, 531, 592)


def steer(c, tick):
    delta = ((c.guide & 31) - c.heading + 16) % 32 - 16 if tick else 0
    control(c, delta, 23)


def recording(b):
    cars = [Drone.grid(b, 1, n) for n in range(4)]
    c = cars[0]
    h = c.player = Human(angle=c.heading << 8)
    s = h.track.hazards = Hazards(b, 1, h.track.selector)
    frames = []
    for t in range(641):
        steer(c, t)
        advance(b, 1, cars, t, 3)
        if t < 448:
            continue
        rows = []
        for a in cars:
            motion = (
                h.angle / 256
                if a.player
                else a.heading if a.spin_path is None else a.spin_path
            )
            rows.append(
                [
                    *a.position,
                    a.drawn_heading,
                    a.drawn_style,
                    a.heading,
                    motion,
                    a.speed,
                    int(s.latch[a.car]),
                ]
            )
        frames.append(
            dict(
                t=t,
                objects=list(s.objects()),
                cars=rows,
                velocity=[s.wind.vx, s.wind.vy],
                age=s.wind.count,
            )
        )
    return dict(
        frames=frames,
        art=b.hazards.art,
        events=list(s.events),
        limits=b.hazards.thresholds,
    )
