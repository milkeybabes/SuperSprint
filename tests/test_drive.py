"""Test real checkpoint sequences from the grid with no position corrections."""

import argparse
from driver import Drone, Board


def check(board, slot, level, n):
    c = Drone.grid(board, slot, n)
    for t in range(10000):
        expected = c.expected
        c.step(board, slot, t, level)
        x, y = c.position
        assert 0 <= x < 512 and 0 <= y < 384, (slot, level, n, t, x, y)
        if c.expected != expected:
            assert c.expected == expected % 15 + 1
            assert c.progress == 2 + 15 * c.laps + (c.expected - 2) % 15
        if c.laps == 4:
            return t + 1
    raise AssertionError((slot, level, n, c.laps, c.expected))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("rom", nargs="?", default="ssprint.zip")
    p.add_argument("--all", action="store_true")
    args = p.parse_args()
    b = Board(args.rom)
    for slot in range(8):
        runs = [
            check(b, slot, l, n)
            for l in (range(16) if args.all else [3])
            for n in range(4)
        ]
        print(
            f"Slot {slot}  {len(runs)} runs of four laps, {min(runs)} to {max(runs)} ticks",
            flush=True,
        )
