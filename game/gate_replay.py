"""Export a live computer-car trace. The player stays on the grid."""

from driver import Drone
from gates import Gates, PENS, ROUTES
from hazards import Hazards
from handling import Human
from collision import advance


def recording(b):
    result = {}
    for slot in ROUTES:
        cars = [Drone.grid(b, slot, n) for n in range(4)]
        h = cars[0].player = Human(angle=cars[0].heading << 8)
        u = h.track
        u.hazards = Hazards(b, slot, u.selector, 7, 1)
        g = u.gates = Gates(b, slot, u.hazards)
        items = g.doors + g.posts
        frames = []
        events = []
        changes = []
        previous = None
        for tick in range(2301):
            advance(b, slot, cars, tick, 3)
            c = cars[1]
            frames.append(
                [
                    *c.position,
                    c.drawn_heading,
                    c.drawn_style,
                    c.expected,
                    c.progress,
                    *(d.timer for d in items),
                ]
            )
            state = [g.busy, [[d.label, d.ref, d.count, g.values(d)] for d in items]]
            if state != previous:
                changes.append([tick, *state])
                previous = state
            if 1 in g.last and g.last[1][0] == tick:
                events.append(g.last[1])
        result[slot] = dict(
            frames=frames,
            events=events,
            changes=changes,
            objects=[[d.x, d.y, d.cells, d.limit] for d in items],
            routes=list(ROUTES[slot].items()),
        )
    return dict(slots=result, pens=PENS, art=b.gate_tables.art)
