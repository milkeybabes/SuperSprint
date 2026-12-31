"""The monitor is shared. The three control and score records are independent."""

import pygame as pg
from drive import View, label, INK, AQUA, GOLD, WHITE, DIM
from cabinet_view import PANEL
from stations import NAMES
from hazard_view import draw_object

CONTROLS = ("←  →    /    Up", "A  D    /    W", "J  L    /    I")
HEAD = {
    "select": "CHOOSE A TRACK",
    "race": "RACING",
    "finish": "FINISH",
    "results": "WINNER’S CIRCLE",
    "shop": "SPANNER SHOP",
    "payment": "PAYMENT",
    "continue": "CONTINUE OR ENTER INITIALS",
}


def status(m, i):
    if i in m.waiting:
        return "STANDBY"
    if i in m.offers:
        return "DECIDING"
    if i not in m.racing:
        return "COMPUTER"
    if m.g.state == "select" and i == m.selector:
        return "CHOOSING"
    if m.g.state in ("shop", "payment") and i == m.g.buyer:
        return "SHOPPING"
    if m.g.state == "continue":
        return "THROUGH"
    return "PLAYER"


def side(s, p):
    g = p.game
    m = g.seats
    s.fill(PANEL)
    if p.trace_sound:
        from sound_view import panel

        panel(s, p.audio)
        return
    label(s, 16, 18, "T-11    /    STATIONS", 25, GOLD)
    for i in range(3):
        y = 61 + i * 190
        col = p.colours[i]
        pg.draw.rect(s, INK, (10, y, 260, 178), border_radius=7)
        pg.draw.rect(s, col, (10, y, 4, 178))
        label(s, 23, y + 13, f"P{i+1}   {NAMES[i]}", 23, col)
        label(s, 151, y + 15, status(m, i), 18, WHITE)
        label(
            s,
            23,
            y + 45,
            f"DD0   {int(i in m.racing|m.waiting)}      DFC   {int(i in m.waiting)}     Cr   {m.credit(i)}",
            19,
            DIM,
        )
        if i in m.waiting:
            label(s, 23, y + 81, "Your seat is reserved.", 21, GOLD)
            label(s, 23, y + 110, "Drive from the next grid.", 21, WHITE)
        elif i not in m.racing:
            label(s, 23, y + 83, f"{i+5}   Credit       {i+1}   Start", 21, AQUA)
            label(s, 23, y + 111, "Join at the next start", 20, DIM)
        elif g.state == "select":
            label(s, 23, y + 80, "Wheel   /   Accelerator", 20, DIM)
            label(s, 23, y + 107, CONTROLS[i].replace("←  →", "Left  Right"), 24, AQUA)
        else:
            c = p.cars[i]
            h = c.player
            label(
                s,
                23,
                y + 75,
                f"Score   {g.scores[i]:05}     Spanners  {h.spanners}",
                21,
                WHITE,
            )
            label(
                s,
                23,
                y + 107,
                f"Lap  {min(4,c.laps+1)}/4     Speed  {c.speed/256:4.1f}",
                20,
                DIM,
            )
            for j, v in enumerate(h.tune):
                for z in range(5):
                    pg.draw.rect(
                        s,
                        col if z < v else "#364958",
                        (23 + 78 * j + z * 13, y + 144, 10, 8),
                    )
    label(s, 18, 646, "DD0   Occupied seat", 21, WHITE)
    label(s, 18, 675, "DFC   Waiting for the grid", 21, WHITE)
    label(s, 18, 714, "Upgrade bars", 18, GOLD)
    label(s, 18, 738, "Speed       Grip       Acceleration", 18, DIM)


def offers(s, p):
    g = p.game
    m = g.seats
    d = p.display
    s.blit(d.background(20), (0, 0))
    d.text(s, 384, 86, "CONTINUE", GOLD, True)
    for i in range(3):
        x = 22 + i * 330
        pg.draw.rect(s, INK, (x, 204, 317, 352), border_radius=8)
        col = p.colours[i]
        label(s, x + 18, 228, f"P{i+1}    {NAMES[i]}", 31, col)
        if i not in m.offers:
            label(s, x + 18, 299, status(m, i), 27, WHITE)
            continue
        o = m.offers[i]
        label(s, x + 229, 229, f"{o.count-1:02}", 30, GOLD)
        label(s, x + 18, 276, f"SCORE   {g.scores[i]:05}", 25, WHITE)
        if o.entry and not m.credit(i):
            e = o.entry
            label(s, x + 18, 322, f"RANK  {e.rank+1}    /    INITIALS", 23, AQUA)
            for k in range(3):
                left = x + 25 + k * 89
                if k < len(e.name):
                    d.text(s, left, 374, e.name[k], WHITE, True)
                elif k == len(e.name):
                    if e.choice == 26:
                        label(s, left, 374, "DEL", 30, GOLD)
                    else:
                        d.text(s, left, 374, e.letter, GOLD, True)
                pg.draw.line(s, col, (left - 4, 424), (left + 45, 424), 3)
            label(s, x + 18, 453, "Turn wheel, tap pedal to enter", 21, WHITE)
        label(
            s,
            x + 18,
            504,
            f"{i+1}   Continue" if m.credit(i) else f"{i+5} then {i+1}   Continue",
            23,
            GOLD,
        )


def draw(out, p):
    g = p.game
    m = g.seats
    out.fill(INK)
    road = out.subsurface((20, 64, 1024, 768))
    if g.state in ("race", "finish"):
        View.render(p, out)
        u = p.driver.track
        if u.state in ("Live", "Contact"):
            n = p.track["index"] * 8 + u.site
            perf = p.b.performance
            draw_object(
                road,
                p.b.hazards,
                3,
                0,
                (perf.xsites[n] << 8, (perf.ysites[n] + 31) << 8),
            )
        badges = sorted(m.racing) if getattr(p, "debug_panel", True) else ()
        for i in badges:
            c = p.cars[i]
            if not c.carried and c.route != 2:
                x, y = c.display_position
                x = max(0, min(982, x * 2 - 17))
                y = max(0, y * 2 - 47)
                pg.draw.rect(road, INK, (x, y, 35, 20), border_radius=4)
                label(road, x + 6, y + 2, f"P{i+1}", 19, p.colours[i])
        g.sequence.draw(p.display, road, g)
    elif g.state == "select":
        p.display.select(road, g)
    elif g.state == "results":
        p.display.results(road, g)
    elif g.state == "continue":
        offers(road, p)
    else:
        p.display.shop(road, g)
    out.fill(INK, (0, 0, 1360, 64))
    out.fill(INK, (0, 832, 1360, 64))
    label(out, 20, 17, "SUPER SPRINT", 37)
    label(out, 245, 22, HEAD[g.state], 26, AQUA)
    note = f"TRACK  {g.course+1}      ROUND  {g.round}"
    if g.state == "select":
        note = f"P{m.selector+1} selects    /    Track {g.course+1}"
    elif g.state in ("payment", "shop"):
        note = f"P{g.buyer+1} buys    /    {NAMES[g.buyer]}"
    label(out, 747, 22, note, 24, GOLD)
    label(
        out,
        1070,
        22,
        (
            "PAUSED"
            if p.paused
            else f"{len(m.racing)} DRIVING    /    {len(m.waiting)} WAITING"
        ),
        22,
        WHITE,
    )
    side(out.subsurface((1060, 64, 280, 768)), p)
    label(
        out,
        20,
        844,
        "P1    Left / Right + Up            P2    A / D + W            P3    J / L + I             F1   Sound     F5   Pause     F11   Bus     Esc   Exit",
        23,
    )
    helptext = {
        "select": "F3 / F6 / F7   Add blue / red / yellow      1–8   Course      Selecting pedal or Enter   Start",
        "shop": "Steer or press 1–4 to choose. Use the highlighted driver’s pedal or Enter to buy.",
        "continue": "Each driver has a separate timer. Left from A selects delete. Release the pedal after each letter.",
        "results": "Beat the first computer car to advance for free. The fourth car is always computer controlled.",
    }
    label(
        out,
        20,
        873,
        helptext.get(
            g.state,
            "5 / 6 / 7   Insert credit        1 / 2 / 3   Reserve a seat for the next grid        G   Guidance        C   Checkpoints",
        ),
        20,
        DIM,
    )
