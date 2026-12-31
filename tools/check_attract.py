"""Compare a cold, no-input cabinet run against a read-only MAME log."""
import argparse
import csv
from collections import Counter
import os
from pathlib import Path
import sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))
from play import Board, Cabinet, pg


def snapshot(idle, age):
    view = idle.demo
    item = view.demo_track
    row = dict(slot=view.slot, course=idle.course, clock=(idle.drive_clock + age) & 255,
               hold=180 - idle.timer if idle.timer else 0,
               live=int(item.state in ("Live", "Contact")),
               queued=int(item.state == "Queued"),
               contact=item.winner + 1 if item.state == "Contact" else 0,
               site=item.site or 0)
    for n, car in enumerate(view.cars):
        # The screen callback sees the object origin before the planned step.
        x, y = car.origin or (car.x, car.y)
        car_row = dict(x=x, y=y, heading=car.heading, speed=car.speed,
                       expected=car.expected, progress=car.progress, laps=car.laps,
                       cell=car.pending_cell, partner=car.hit.partner,
                       spanners=item.held[n], route=car.route, close=car.hit.close)
        row.update({key + str(n): val for key, val in car_row.items()})
    return row


def check(board, path):
    cabinet = Cabinet(board)
    cabinet.boot()
    idle = cabinet.idle
    last = None
    counts = Counter()
    errors = Counter()
    first = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            frame = int(row["frame"])
            if last is not None:
                cabinet.advance()
            if last is None or frame != last + 1:
                if last is not None and idle.phase == 1:
                    raise ValueError(f"Unexpected gap or race length at frame {frame}")
                for _ in range(600):
                    if idle.phase == 1:
                        break
                    cabinet.advance()
                age = 0
            if idle.phase != 1:
                raise ValueError(f"Python race ended before frame {frame}")
            actual = snapshot(idle, age)
            track = int(row["course"]) + 1
            counts[track] += 1
            for key, value in actual.items():
                expected = int(row[key])
                if value != expected:
                    errors[track, key] += 1
                    first.setdefault((track, key), (frame, expected, value))
            age += 1
            last = frame
    if not counts:
        raise ValueError("No attract rows")
    for track, count in counts.items():
        print(f"Track {track}  {count} samples")
        for k, num in errors.items():
            if k[0] == track:
                print(f"  {k[1]}  {num} differences  first (frame, MAME, Python) {first[k]}")
    print(sum(counts.values()), "samples,", len(actual), "fields,", sum(errors.values()), "differences")
    return bool(errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--rom")
    args = parser.parse_args()
    pg.init()
    pg.display.set_mode((1, 1))
    try:
        sys.exit(check(Board(args.rom), args.csv))
    finally:
        pg.quit()
