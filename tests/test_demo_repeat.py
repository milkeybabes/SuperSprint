"""Check two continuous attract cycles across two fresh cabinet starts."""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg


def run(board):
    cabinet = Cabinet(board)
    cabinet.boot()
    idle = cabinet.idle
    for _ in range(16):
        while idle.phase != 1:
            cabinet.advance()
        frames = []
        while idle.phase == 1:
            cabinet.advance()
            frames.append(tuple(
                (c.x, c.y, c.speed, c.heading, c.progress, c.laps, c.route)
                for c in idle.demo.cars
            ))
            assert len(frames) < 15000, idle.course
        yield idle.course + 1, frames


pg.init()
pg.display.set_mode((1, 1))
first = list(run(Board(sys.argv[1])))
assert [n for n, _ in first] == [2, 3, 4, 5, 6, 7, 8, 1] * 2
for index, (course, frames) in enumerate(run(Board(sys.argv[1]))):
    # The clock carries over. Compare corresponding grids across boots.
    n, expected = first[index]
    assert course == n and len(frames) == len(expected), (course, len(frames), len(expected))
    for tick, (a, b) in enumerate(zip(frames, expected)):
        assert a == b, (course, tick, a, b)
print("Tour lengths", [len(t) for _, t in first])
print("Corresponding tours across fresh cabinet starts agree across", sum(len(t) for _, t in first), "updates.")
pg.quit()
