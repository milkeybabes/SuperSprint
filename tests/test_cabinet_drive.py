"""Run the regular cabinet without importing the replay driver or viewer."""
import csv
import os
from pathlib import Path
import sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
from play import Board, Cabinet, pg
from handling import control
from collision import travel_angle

root = Path(__file__).resolve().parents[1]
pg.init()
screen = pg.display.set_mode((1360, 896))
board = Board(sys.argv[1])
p = Cabinet(board)
p.boot()
g = p.game
assert g.state == "attract"
for key in (pg.K_5, pg.K_1, pg.K_1, pg.K_RETURN):
    p.key(key)
p.advance()
assert (g.state, g.course, g.slot, g.sequence.ready) == ("race", 0, 2, 96)
for _ in range(96):
    p.advance()
assert p.time == 0

history = []
inputs = {}
with (root / "replay/controls.csv").open() as file:
    for f, row in enumerate(csv.DictReader(file), 787):
        inputs[f] = int(row["wheel"]), int(row["pedal"])
        control(p.cars[0], *inputs[f])
        p.advance()
        cars = [(*c.origin, c.heading, c.speed, c.progress, c.laps, travel_angle(c))
                for c in p.cars]
        history.append((f, cars, p.cars[0].target, g.last_timing, p.time))
        if f in (1299, 1300, 1301, 1411, 1412, 1413, 3040):
            p.render(screen)
assert len(history) == 2254 and p.time == 2253
assert g.state == "finish" and p.audio.winner == 0
assert [c.laps for c in p.cars] == [4, 3, 3, 3]
for _ in range(400):
    if g.state == "results":
        break
    p.advance()
assert g.state == "results" and g.rows[0].car == 0
p.render(screen)

# Reference files are opened only after the Winner's Circle.
def records(path):
    with (root / path).open() as file:
        return {int(r["frame"]): r for r in csv.DictReader(file)}

drive = records("replay/SS_drive.csv")
original = records("replay/reference.csv")
audit = records("docs/Clock_audit.csv")
fields = ("x", "y", "heading", "speed", "progress", "laps", "angle")
late = []
for f, cars, target, timing, tick in history:
    assert inputs[f] == (int(drive[f]["steer"]), int(drive[f]["calibrated"]))
    assert timing[0] == int(original[f]["counter_0514"])
    assert target == int(original[f]["target0"])
    for i, car in enumerate(cars):
        # The first Lua capture read recovery coordinates. The second
        # capture of the same INP also reads the moving object origins.
        for axis in "xy":
            assert original[f][axis + "_raw" + str(i)] == drive[f]["saved_" + axis + str(i)]
        assert car[2:6] == tuple(int(original[f][k + str(i)]) for k in
                                 ("heading", "speed_raw", "progress", "laps")), (f, i)
        expected = tuple(int(drive[f][key + str(i)]) for key in fields)
        assert car == expected, (f, i, car, expected)
    assert target == int(drive[f]["target"])
    assert timing[0] == int(audit[f]["mame_drive"])
    if timing[1] != int(audit[f]["mame_display"]):
        late.append(f)
    if f in (1236, 1299, 1300, 1301, 1411, 1412, 1413, 3040):
        print(f, tick, timing, cars[0][:2])
assert late == [1236, 1429, 1558, 2522, 2564, 2779, 3036], late
print("9016 car records and 2254 targets match. Display differences", late)

for n in (2, 3):
    cabinet = Cabinet(board)
    cabinet.boot(quick=True)
    game = cabinet.game
    cabinet.stations.begin(range(n), 0)
    game.choose()
    for _ in range(game.sequence.ready):
        cabinet.advance()
    jobs = []
    for _ in range(258):
        cabinet.advance()
        jobs.append(game.last_timing[-1])
    assert jobs.count("Foreground busy") == 1
    assert cabinet.time == 258 and game.clock.logic == 2
    assert sum(bool(c.player) for c in cabinet.cars) == n
    prior = game.clock
    if n == 2:
        cabinet.stations.join(2)
        assert 2 in cabinet.stations.waiting and prior is game.clock
    game.start()
    assert game.clock is not prior and game.clock.logic == 0 and game.clock.score == 1
print("Two and three stations share one clock per grid.")
pg.quit()
