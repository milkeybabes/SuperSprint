"""Inspect the collision words separately from the motion-object picture."""

import pygame as pg
from drive import label, INK, GOLD, AQUA, WHITE, DIM, PAINT
from gates import PENS, ROUTES
from collision import shape_of, quarter_masks


def patch(view, g):
    masks = quarter_masks()
    for i, value in g.words.items():
        x, y = i % 64 * 16, i // 64 * 16
        view.walls.fill((0, 0, 0, 0), (x, y, 16, 16))
        for q in range(4):
            if masks[shape_of(value)] & 1 << q:
                view.walls.fill(
                    (255, 95, 90, 125), (x + 8 * (q % 2), y + 8 * (q // 2), 8, 8)
                )


def draw(view, road, g):
    for d in g.doors + g.posts:
        pens = g.t.door_pens if len(d.cells) > 1 else PENS
        for x, y, pen in g.t.art[d.ref]:
            road.fill(pens[pen], ((d.x + x) * 2, (d.y + y) * 2, 2, 2))
        if getattr(view, "gate_hud", False):
            i = d.cells[0]
            wide = len(d.cells) > 1
            x, y = i % 64 * 16, i // 64 * 16
            color = GOLD if any(g.values(d)) else AQUA
            pg.draw.rect(
                road, color, (x - 2, y - 2, 100 if wide else 20, 36 if wide else 20), 2
            )
            if wide:
                pg.draw.rect(road, INK, (x - 2, y - 27, 100, 25))
                label(road, x + 4, y - 23, f"{chr(65+d.n)}   {d.label}", 19, color)


def panel(view, p, g):
    p.fill("#1b2834")

    def line(y, msg, color=WHITE, size=21):
        label(p, 14, y, msg, size, color)

    line(15, "F9    /    MOVING GATES", GOLD, 24)
    line(49, "Each square covers 8 x 8 pixels.", DIM)
    line(72, "Aqua 00 means clear road.", DIM)
    for n, d in enumerate(g.doors):
        y = 113 + n * 113
        cp = list(ROUTES[g.slot])[n]
        line(
            y,
            f"{chr(65+n)}    {d.label}    ·    {d.count}/6     Check {cp}",
            AQUA if d.open else GOLD,
            21,
        )
        line(y + 26, f"Timer  {d.timer} / {d.limit}    Art  ${d.ref:04X}", DIM)
        for j, value in enumerate(g.values(d)):
            x = 14 + 39 * (j % 6)
            top = y + 51 + 23 * (j // 6)
            p.fill("#623f33" if value else "#195255", (x, top, 36, 21))
            label(p, x + 9, top + 4, f"{value:02X}", 18)
    if not g.doors:
        line(127, "No sliding gate on this track.")
        line(158, "Use [ ] to try slots 3, 4 or 7.", AQUA)
    line(463, "RISING POSTS", GOLD)
    if g.posts:
        for n, d in enumerate(g.posts):
            line(
                489 + n * 22,
                f"{n+1}    {d.label:<10}    ${g.values(d)[0]:02X}    {d.timer}/{d.limit}",
                AQUA,
                19,
            )
    else:
        line(492, "Inactive at this race setting.", DIM)
    line(569, "LAST CHECKPOINT CHANGE", GOLD)
    for n in range(4):
        if n in g.last:
            t, j, a, b, state = g.last[n]
            line(
                596 + n * 23,
                f"Car {n+1}    {chr(65+j)}   {state}    {a} > {b}",
                PAINT[n],
                20,
            )
    if not g.last:
        line(598, "Waiting for a junction", DIM)
    line(700, "Computer cars wait for frame 6", DIM, 19)
    line(721, "before choosing the shortcut.", DIM, 19)
    line(743, "F5 pause      . step      X probes", AQUA, 19)
