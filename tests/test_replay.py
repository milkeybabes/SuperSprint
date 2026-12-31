"""Regression measurements from the Blue drive. No outcome is injected."""

import os
from pathlib import Path
import sys

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay
from play import Board, pg

pg.init()
pg.display.set_mode((1, 1))
board = Board(sys.argv[1])
samples = list(replay.controls())
assert len(samples) == 2254
# Change every frame label and check that the schedule still follows the inputs.
shifted = [(f - replay.START, wheel, pedal) for f, wheel, pedal in samples]
native, cabinet = replay.drive(board, shifted)
run = {i + replay.START: cars for i, cars in native.items()}
rows = replay.compare(samples, run)
assert len(rows) == 9016
assert cabinet.timing[1412-replay.START][-1] == "IRQ busy"
assert cabinet.timing[1300-replay.START][-1] == "Foreground busy"
assert sum(v[-1]=="Foreground busy" for v in cabinet.timing.values()) == 8
from race_clock import RaceClock
for seed in range(32):
    model = RaceClock(poll=seed)
    assert model.interrupt()
    model.finish_irq(True)
    assert model.interrupt() == (seed != 31)
model = RaceClock(score=0)
assert model.interrupt() and model.foreground()
model.finish_irq(False)
assert model.interrupt() and not model.foreground()
model.finish_irq(False)
assert model.interrupt() and model.pending == 2 and model.foreground()
model.finish_irq(False)
assert model.pending == 0 and model.score == 2
assert all(r[4:11] == r[11:18] for r in rows)
assert all(r[21] == r[22] for r in rows if r[1] == 0)
assert rows[-4][16] == 4
assert board.performance.grip[0][:3] == [256, 256, 88]
assert not hasattr(board, "omit_pair_pass")
baseline, _ = replay.drive(board, samples, every_pass=True)
control = replay.compare(samples, baseline)
assert next(r[:2] for r in control if r[4:11] != r[11:18]) == [1300, 2]
# Different wall hits now change the poll overlaps in the control itself.
assert control[-4][16] == 1
assert next(r[0] for r in control if r[1]==1 and r[4:11]!=r[11:18]) == 1413
assert sum(r[4:11] == r[11:18] for r in control) == 2410
print("Native timing matches all 9016 samples. Every-pass control diverges on Yellow.")
pg.quit()
