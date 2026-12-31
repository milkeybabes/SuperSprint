"""Diagnostic colours for the original motion-object pens."""

import pygame as pg
from drive import label, INK, GOLD, AQUA, DIM, WHITE, PAINT
from hazards import NAMES, test_box, signed

COLORS = ("#ffac72", "#8ce9c8", "#72cbff")
PENS = (
    {1: "#100f21", 3: "#0b0913", 5: "#766799", 8: "#100e18", 12: "#ccc2ff"},
    {1: "#4b878b", 9: "#82c2bb", 12: "#e6fff6"},
    {3: "#116190", 5: "#438db5", 6: "#84d8fc", 8: "#d6f3ff"},
    {3: "#f0f000", 4: "#f0a000"},
)


def screen(x, y):
    return ((signed(x) if x > 0xE000 else x) // 32, 1024 - y // 32)


def draw_object(road, tables, k, frame, pos):
    left, base = screen(*pos)
    for dx, dy, pen in tables.art[k][frame]:
        road.fill(PENS[k][pen], (left + dx * 2, base + dy * 2, 2, 2))


def draw_road(view, road):
    state = view.driver.track.hazards
    if not state:
        return
    for cone in state.cones:
        if cone.gone:
            continue
        left, base = screen(*cone.pos)
        table = state.table.cones
        for x, y, pen in table.art[cone.frame]:
            road.fill(table.pens[pen], (left + x * 2, base + y * 2, 2, 2))
        if view.hud and not cone.broken:
            x, y, r = test_box(0, cone.pos)
            cx, cy = screen(x + 1024, y + 1024)
            radius = round(r / 32)
            pg.draw.rect(road, GOLD, (cx-radius, cy-radius, 2*radius, 2*radius), 2)
    if view.hud and len(state.wind.trail) > 1:
        pts = [screen(*pos) for pos in state.wind.trail]
        pg.draw.lines(road, "#58968b", False, pts, 2)
    for k, pos, frame in state.objects():
        draw_object(road, state.table, k, frame, pos)
        if view.hud:
            x, y, r = test_box(k, pos)
            cx, cy = screen(x + 1024, y + 1024)
            radius = round(r / 32)
            pg.draw.rect(
                road, COLORS[k], (cx - radius, cy - radius, radius * 2, radius * 2), 2
            )
            tx, ty = max(2, min(923, cx - radius)), max(2, min(742, cy - radius - 23))
            road.fill(INK, (tx, ty, 87, 21))
            label(road, tx + 5, ty + 1, NAMES[k].upper(), 20, COLORS[k])


def panel(view, p):
    s = view.driver.track.hazards
    p.fill("#192936", (0, 171, 280, 413))
    if not s:
        label(p, 15, 194, "Hazards disabled", 24)
        return
    label(p, 16, 183, "TRACK HAZARDS", 22, GOLD)
    if s.cones:
        left = sum(not cone.broken for cone in s.cones)
        label(p, 169, 184, f"Cones {left}/{len(s.cones)}", 18, GOLD)
    label(p, 16, 213, f"Stage {s.stage}   /   Threshold column {s.column}", 20, DIM)
    entries = {k: (pos, f) for k, pos, f in s.objects()}
    for k, name in enumerate(NAMES):
        y = 247 + k * 40
        label(p, 16, y, name, 22, COLORS[k])
        msg = f"From stage {s.table.thresholds[k][s.column]}"
        if k in entries:
            msg = (
                f"Site {s.oil_site}    Art {s.oil_frame}"
                if k == 0
                else f"Frame {s.wind.frame}" if k == 1 else f"Site {s.water_site}"
            )
        elif s.enabled(k):
            msg = "Clock skipped"
        label(p, 123, y, msg, 20)
    label(
        p,
        16,
        368,
        f"Wind   {s.wind.vx:+d}, {s.wind.vy:+d}   /   {s.wind.count} of 63",
        20,
        AQUA,
    )
    label(p, 16, 396, "Water flags    " + "  ".join(str(int(a)) for a in s.latch), 20)
    label(
        p,
        16,
        426,
        "Testing car " + str(s.phase + 1) if s.last else "Ready",
        20,
        PAINT[s.phase],
    )
    label(p, 16, 459, "RECENT CONTACTS", 19, DIM)
    for j, (tick, car, k, result) in enumerate(reversed(s.events)):
        if j == 3:
            break
        label(
            p,
            16,
            486 + 24 * j,
            f"{tick}   C{car+1}  {NAMES[k]}  {result}",
            18,
            COLORS[k],
        )
    label(
        p,
        16,
        563,
        (
            "Recorded test inputs"
            if hasattr(view, "seek")
            else "F6   Oil site     F7   Water site"
        ),
        20,
        DIM,
    )
