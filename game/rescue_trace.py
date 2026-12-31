"""Control recordings for the offline atlas and F12. No renderer required."""

from driver import Drone
from collision import advance
from handling import Human, control
from gates import Gates
from recovery import DIRECTION, PENS, screen

CASES = [
    (0, 0, "End of the straight", "Full pedal from the grid. No steering."),
    (1, 3, "Short jump", "Car 4 has its speed index capped at 8 over the jump."),
    (2, 0, "Opposite approach", "Full pedal from the grid on slot 2."),
    (
        0,
        0,
        "Upper wall",
        "Test start on the upper road, heading north at speed index 31.",
    ),
    (7, 0, "Bridge fall", "Test start in the falling state on the slot 7 bridge."),
]


def run(b, index):
    slot, n, title, note = CASES[index]
    cars = [Drone.grid(b, slot, j) for j in range(4)]
    c = cars[n]
    if index == 1:
        c.flight.cap = 8
    if index == 3:
        c.x, c.y, c.heading, c.speed = 294 * 64, 436 * 64, 8, 0x1F00
    if index == 4:
        c.x, c.y, c.heading, c.route = 224 * 64, 328 * 64, 0, 3
    h = cars[0].player = Human(angle=cars[0].heading << 8)
    g = h.track.gates = Gates(b, slot)
    frames = []
    for t in range(600):
        control(cars[0], 0, 63 if index in (0, 2, 3) and not c.rescue else 0)
        advance(b, slot, cars, t, 3)
        r = c.rescue
        items = list(r.objects(b.rescue)) if r else []
        state = r.phase if r else "Approach"
        frames.append(
            dict(
                t=t,
                pose=[*c.position, c.drawn_heading, c.drawn_style],
                speed=c.speed >> 8,
                items=items,
                doors=[[d.ref, d.x, d.y] for d in g.doors],
                state=state,
                blast=r.blast if r else -1,
                rotor=r.rotor if r else -1,
                coordinate=[c.x, c.y],
                safe=screen(*c.hit.safe[:2]),
                recent=screen(*c.hit.recent[:2]),
            )
        )
        if r and r.retired and t >= r.retired + 8:
            break
    if not r or not r.retired or not r.released:
        raise ValueError(title)
    return dict(
        slot=slot,
        car=n,
        title=title,
        note=note,
        reason=r.reason,
        start=r.start,
        release=r.released,
        end=r.retired,
        heading=r.heading,
        mask=r.mask,
        angle=r.relative,
        origin=[r.origin[0] + 16, r.origin[1] - 16],
        target=r.destination,
        words=r.target,
        direction=DIRECTION[r.direction],
        delta=b.rescue.velocity[r.direction],
        frames=frames[max(0, r.start - 30) :],
    )


def recording(b):
    return dict(
        cases=[run(b, i) for i in range(len(CASES))], art=b.rescue.art, pens=PENS
    )
