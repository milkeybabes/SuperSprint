"""Side-by-side telemetry for an identical set of control samples."""

import pygame as pg
from drive import label, INK, WHITE, GOLD, AQUA, DIM
from gearbox import Gearbox

COLORS = (GOLD, AQUA, "#ff8fa2")
NAMES = ("ATARI", "MANUAL", "AUTO")


def plot(surface, rect, lines, maximum, markers):
    x, y, w, h = rect
    for j in range(5):
        yy = y + h - h * j / 4
        pg.draw.line(surface, "#354654", (x, yy), (x + w, yy))
        label(surface, x - 42, yy - 8, f"{maximum*j/4:g}", 17, DIM)
    for values, color, index in zip(lines, COLORS, markers):
        pts = [
            (x + i * w / max(1, len(values) - 1), y + h * (1 - v / maximum))
            for i, v in enumerate(values)
        ]
        if len(pts) > 1:
            pg.draw.lines(surface, color, False, pts, 3)
        pg.draw.circle(surface, INK, pts[index], 7)
        pg.draw.circle(surface, color, pts[index], 5)


def draw(v, out):
    out.fill(INK)
    t = v.frame
    rows = [path[t] for path in v.paths]
    wheel, pedal = v.inputs[t]
    label(out, 34, 22, "GEARBOX EXPERIMENT", 35)
    label(
        out,
        565,
        29,
        ("Recorded controls" if v.custom else "Launch, bend, lift, accelerate")
        + f"     •     Step {t+1} / {len(v.inputs)}     Wheel {wheel:+d}    Pedal {pedal}",
        23,
        DIM,
    )
    points = sum(v.paths, [])
    xs, ys = zip(*(p[:2] for p in points))
    scale = min(10, 540 / max(1, max(xs) - min(xs)), 380 / max(1, max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def xy(r):
        return (340 + (r[0] - cx) * scale, 327 + (r[1] - cy) * scale)

    for rect in [(30, 78, 620, 492), (670, 78, 660, 240), (670, 334, 660, 236)]:
        pg.draw.rect(out, "#192936", rect, border_radius=9)
    label(
        out,
        51,
        97,
        "Open ground     /     equal upgrades  " + " · ".join(map(str, v.tuning)),
        23,
    )
    label(out, 696, 96, "Speed index over time", 23)
    label(out, 996, 96, "Rings mark gear changes", 20, DIM)
    label(out, 696, 352, "Thrust per update    /    speed index 0 to 31", 23)
    plot(
        out,
        (724, 140, 578, 148),
        [[a[4] / 256 for a in path] for path in v.paths],
        32,
        [t] * 3,
    )
    cursor = 724 + t * 578 / max(1, len(v.inputs) - 1)
    pg.draw.line(out, DIM, (cursor, 132), (cursor, 295))
    boxes = (Gearbox(), Gearbox("manual"), Gearbox("manual", True))
    lines = [
        [box.values(v.b.performance, v.tuning[2], j)[0] / 256 for j in range(32)]
        for box in boxes
    ]
    plot(
        out,
        (724, 398, 578, 126),
        lines,
        max(4, max(map(max, lines))),
        [rows[0][4] >> 8] * 3,
    )
    for j, name in enumerate(("Atari", "Low", "High")):
        label(out, 735 + j * 174, 540, name, 20, COLORS[j])
    for i, (path, r, color) in enumerate(zip(v.paths, rows, COLORS)):
        if t:
            pg.draw.lines(out, color, False, [xy(a) for a in path[: t + 1]], 3)
        shifts = [j for j in range(1, len(path)) if path[j][7] != path[j - 1][7]]
        for j in shifts:
            pg.draw.circle(
                out,
                color,
                (724 + j * 578 / (len(path) - 1), 288 - 148 * path[j][4] / 8192),
                8,
                2,
            )
        pos = xy(r)
        pic = v.sprites[i, r[2], 0]
        out.blit(pic, pic.get_rect(center=pos))
        x = 30 + i * 439
        pg.draw.rect(out, "#192936", (x, 590, 422, 156), border_radius=8)
        gear = ["LOW", "HIGH", "STOCK"][r[7]]
        label(out, x + 19, 609, f"{NAMES[i]}    /    {gear}", 27, color)
        label(
            out,
            x + 19,
            650,
            f"Speed {r[4]/256:05.2f}     Target {r[5]}     Slip {r[6]:+.1f}°",
            22,
        )
        label(
            out,
            x + 19,
            696,
            f"X {r[0]:.1f}    Y {r[1]:.1f}     Shifts {sum(j<=t for j in shifts)}",
            21,
            DIM,
        )
    label(
        out,
        35,
        772,
        (
            "Manual follows the recorded lever."
            if v.custom
            else "Manual shifts at scripted times."
        ),
        23,
        AQUA,
    )
    label(
        out,
        402,
        772,
        "Auto selects high at 16 and returns to low below 12. All cars start from rest.",
        22,
        DIM,
    )
    label(out, 35, 806, "The original arcade game had no high/low shift. Manual and Auto are hypothetical additions to this simulation.", 22, GOLD)
    label(
        out,
        35,
        847,
        "Y   Return      R   Standard run      V   Recent controls      F5   Pause      , / .   Step      Home / End   First / last",
        23,
    )
