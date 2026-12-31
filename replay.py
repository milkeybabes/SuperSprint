"""Super Sprint, replay the supplied MAME 0.289 Blue drive and compare it.
The drive uses wheel and pedal samples with a native timing model. The original INP estimator is retained for study.
"""

import argparse
import csv
import os
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "replay"
sys.path.insert(0, str(ROOT / "game"))
START, LAST = 787, 3040
RATE = 1073741820 / 17867063


def inputs(path):
    raw = path.read_bytes()
    if (
        raw[:8] != b"MAMEINP\0"
        or raw[16:18] != bytes([3, 0])
        or raw[20:28] != b"ssprint\0"
    ):
        raise ValueError("Expected a Super Sprint INP v3 recording")
    stream = zlib.decompress(raw[64:])
    if len(stream) != 3796 * 190 or b"0.289" not in raw[:64]:
        raise ValueError("This decoder is specific to the supplied MAME 0.289 capture")

    def axis(i, offset):
        return struct.unpack_from("<i", stream, i * 190 + offset)[0]

    def dial(i):
        # Signed difference around the 24-bit wrap. AB5C..AB66 reverse Blue.
        return (axis(i - 1, 128) - axis(i, 128) + 0x800000) % 0x1000000 - 0x800000

    def adc(i):
        return max(0, min(63, round((axis(i, 24) + 65536) * 63 / 131072)))

    # The selection press provided a partial pedal excursion before the start.
    low, high = 0, max(16, max(adc(i) for i in range(5, 690, 6)))
    pedal = 0
    for f in range(START, LAST + 1):
        # Estimate sub-frame dial sampling from adjacent keyboard steps.
        # This is a capture-specific approximation, not a T-11 instruction.
        now, old = dial(f - 1), dial(f - 2)
        delta = now * (1 if now < 0 else 2) + old * (2 if old < 0 else 1)
        wheel = max(-2, min(2, round(delta / 20)))
        if (f - 788) % 6 == 0:
            value = adc(f - 3)
            # 9102..91DE and 9250. Initial decay phase fitted to this trace.
            decay = (f - 788) % 144 == 42
            low = min(value, low + decay)
            high = max(value, high - decay)
            pedal = min(63, 64 * (value - low) // max(1, high - low))
        yield f, wheel, pedal


def controls():
    """Labels are for the viewer only. The input has two columns."""
    with (DATA / "controls.csv").open() as file:
        for f, row in enumerate(csv.DictReader(file), START):
            yield f, int(row["wheel"]), int(row["pedal"])


def drive(board, samples, *, every_pass=False, extra_check=None):
    from play import Cabinet
    from handling import control
    from collision import travel_angle

    p = Cabinet(board)
    from play import pg
    p.boot()
    g = p.game
    for key in (pg.K_5, pg.K_1, pg.K_1, pg.K_RETURN):
        p.key(key)
    p.advance()
    if g.state != "race" or g.slot != 2:
        raise RuntimeError("Cabinet did not reach the recorded Track 1 grid")
    for _ in range(g.sequence.ready):
        p.advance()
    g.clock.every_pass = every_pass
    run = {}
    p.score_work = {}
    p.timing = {}
    for f, wheel, pedal in samples:
        control(p.cars[0], wheel, pedal)
        p.advance(extra_check=f == extra_check)
        p.timing[f] = g.last_timing
        if g.last_work is not None:
            p.score_work[f] = g.last_work
        run[f] = [
            (
                car.origin or (car.x, car.y),
                car.heading,
                car.speed,
                car.progress,
                car.laps,
                car.drawn_heading,
                car.drawn_style,
                car.hit.last,
                travel_angle(car),
                car.target,
            )
            for car in p.cars
        ]
    return run, p


def compare(samples, run, reference=True):
    ref = {}
    if reference:
        with (DATA / "SS_drive.csv").open() as file:
            ref = {int(r["frame"]): r for r in csv.DictReader(file)}
    rows = []
    for f, wheel, pedal in samples:
        for j, (
            origin,
            h,
            speed,
            progress,
            laps,
            pose,
            style,
            hit,
            angle,
            target,
        ) in enumerate(run[f]):
            r = ref[f] if reference else None
            logged = [
                int(r[k + str(j)])
                for k in ("x", "y", "heading", "speed", "progress", "laps", "angle")
            ] if reference else [""] * 7
            rows.append(
                [
                    f,
                    j,
                    wheel if not j else "",
                    pedal if not j else "",
                    *logged,
                    *origin,
                    h,
                    speed,
                    progress,
                    laps,
                    angle,
                    pose,
                    style,
                    hit,
                    int(r["target"]) if reference and not j else "",
                    target if not j else "",
                ]
            )
    return rows


COLUMNS = """frame car wheel pedal mame_x mame_y mame_heading mame_speed mame_progress
mame_laps mame_angle python_x python_y python_heading python_speed python_progress
python_laps python_angle drawn_heading style contact mame_target python_target""".split()


def point(r, k):
    return (r[k] + 1024) // 64, 512 - (r[k + 1] + 1024) // 64


def inspect_run(pg, p, rows, label="Standard"):
    screen = pg.display.set_mode((1024, 884))
    pg.display.set_caption("Blue  /  MAME input replay  /  " + label)
    font = pg.font.Font(None, 26)
    clock = pg.time.Clock()
    pos = 0.0
    playing = False
    jumps = {pg.K_1: 787, pg.K_2: 882, pg.K_3: 1054, pg.K_4: 1300, pg.K_5: 1470}
    while True:
        dt = min(0.1, clock.tick(90) / 1000)
        for e in pg.event.get():
            if e.type == pg.QUIT or e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE:
                return
            if e.type != pg.KEYDOWN:
                continue
            if e.key == pg.K_SPACE:
                if pos >= len(rows) // 4 - 1:
                    pos = 0
                playing = not playing
            if e.key in jumps or e.key in (pg.K_LEFT, pg.K_RIGHT):
                playing = False
                pos = (
                    jumps[e.key] - START
                    if e.key in jumps
                    else int(pos) + (1 if e.key == pg.K_RIGHT else -1)
                )
        pos = max(0, min(len(rows) // 4 - 1, pos + playing * dt * RATE))
        i = int(pos)
        r = rows[4 * i]
        screen.blit(p.road, (0, 0))
        for j in (3, 2, 1, 0):
            car = rows[4 * i + j]
            x, y = point(car, 11)
            screen.blit(
                p.sprites[j, car[18], min(6, car[19])], (2 * x - 32, 2 * y - 32)
            )
            for col, colour, radius in [(11, "orange", 21), (4, "cyan", 29)]:
                if car[col] == "":
                    continue
                path = [
                    (2 * x, 2 * y)
                    for x, y in (
                        point(t, col)
                        for t in rows[4 * max(0, i - 50) + j : 4 * i + j + 1 : 4]
                    )
                ]
                if len(path) > 1:
                    pg.draw.lines(screen, colour, False, path, 2)
                pg.draw.circle(screen, colour, path[-1], radius, 2 if not j else 1)
        logic, score, poll, job = p.timing[r[0]]
        screen.fill("#14232d", (0, 768, 1024, 116))
        for j, (color, line) in enumerate(
            [
                (
                    "white",
                    f"Frame {r[0]}   Wheel {r[2]:+d}   Pedal {r[3]}      Space play/pause    Arrows step    1–5 jump    Esc exit",
                ),
                (
                    "cyan",
                    f"MAME    Blue {point(r,4)}    Heading {r[6]}    Speed {r[7]}    Laps {r[9]}" if r[4] != "" else
                    f"Drive {logic:02X}    Display {score:02X}    Poll {poll:02X}    {job}",
                ),
                (
                    "orange",
                    f"Python   Blue {point(r,11)}    Heading {r[13]}    Speed {r[14]}    Laps {r[16]}    {r[20]}",
                ),
            ]
        ):
            screen.blit(font.render(line, True, color), (16, 780 + j * 32))
        pg.display.flip()


def main():
    from local_data import source_path
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--rom",
        type=Path,
        default=source_path(),
    )
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--compare", action="store_true",
                    help="Read MAME reference positions after simulation.")
    ap.add_argument("--every-pass", action="store_true",
                    help="Comparison run with one pair pass per driving update.")
    args = ap.parse_args()
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame as pg
    from play import Board

    pg.init()
    pg.display.set_mode((1, 1), pg.HIDDEN)
    from local_data import DataError
    try:
        board = Board(args.rom)
    except DataError as exc:
        ap.error(str(exc))
    samples = list(controls())
    label = "Every update" if args.every_pass else "Native timing model"
    print(label)
    run, p = drive(board, samples, every_pass=args.every_pass)
    rows = compare(samples, run, reference=args.compare)
    name = "every_pass_native" if args.every_pass else "native"
    with (DATA / (name + "_clock.csv")).open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["frame", "logic", "score", "poll", "work"])
        writer.writerows((f, *v) for f, v in p.timing.items())
    with (DATA / (name + "_score.csv")).open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow("frame phase fields digits loops cost budget late crossings".split())
        writer.writerows((f, *v) for f, v in p.score_work.items())
    print("Blue laps", rows[-4][16])
    if args.compare:
        name = "every_pass" if args.every_pass else "comparison"
        print(sum(r[4:11] == r[11:18] for r in rows), "of", len(rows),
              "car samples match all seven fields.")
        for car in range(4):
            first = next((r[0] for r in rows[car::4] if r[4:11] != r[11:18]), None)
            print("Car", car, "first difference", first)
    with (DATA / (name + ".csv")).open("w", newline="") as file:
        writer = csv.writer(file)
        def output(row):
            return row if args.compare else row[:4] + row[11:21] + row[22:]
        writer.writerow(output(COLUMNS))
        writer.writerows(output(row) for row in rows)
    if not args.headless:
        inspect_run(pg, p, rows, label)
    pg.quit()


if __name__ == "__main__":
    main()
