"""Exercise a paid grid with gates, which the solo Track 1 recording lacks."""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg

pg.init()
pg.display.set_mode((1360, 896))
cab = Cabinet(Board(sys.argv[1]))
cab.boot(quick=True)
game = cab.game
cab.stations.begin(range(1), 0)
game.choose()


def grid(course):
    game.course = course - 1
    game.start()
    for _ in range(game.sequence.ready):
        cab.advance()
    return cab.cars[0].player.track.gates


gates = grid(3)
door = gates.doors[0]
assert door.closing
door.timer = door.limit
cab.advance()
assert not door.closing
assert not grid(4).doors
gates = grid(5)
assert [d.closing for d in gates.doors] == [False, True, True]
assert all(d.timer == 0 for d in gates.doors)
for _ in range(258):
    before = [d.timer for d in gates.doors]
    cab.advance()
    if game.last_timing[-1] == "Foreground busy":
        assert before == [d.timer for d in gates.doors]
        assert cab.time == 257
        break
else:
    raise AssertionError("Did not reach the scoreboard redraw")
cab.advance()
assert before != [d.timer for d in gates.doors]
print("Paid grids retain gate direction and suspend timers during redraw.")
pg.quit()
