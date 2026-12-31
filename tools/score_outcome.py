"""Build chapter 97 from the solo controls and a single extra contact test."""
import sys, os, csv
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
import replay
from play import Board, pg

pg.init()
pg.display.set_mode((1,1))
board = Board(sys.argv[1] if len(sys.argv) > 1 else None)
controls = list(replay.controls())
base, original = replay.drive(board, controls)
assert original.timing[1300][3] == "Foreground busy"
other, alternate = replay.drive(board, controls, extra_check=1300)
assert all(base[f] == other[f] for f in base if f < 1300)
assert all(r[4:11] == r[11:18] for r in replay.compare(controls, base))
assert base[1300][2][2] == 1888 and other[1300][2][2] == 2048
assert next(f for f in base if base[f][0][0] != other[f][0][0]) == 1302
assert next(f for f in base if base[f][0][4]) == 1470
assert next(f for f in other if other[f][0][4]) == 1435
assert original.audio.winner == 0 and alternate.audio.winner is None
assert [base[3040][0][4], other[3040][0][4]] == [4, 1]
with (root/'docs'/'One_check.csv').open('w',newline='') as file:
    out=csv.writer(file)
    out.writerow(['frame','wheel','pedal','run','car','x','y','nose','speed','progress','laps','angle'])
    for f,w,p in controls:
        for key,run in [('original',base),('extra',other)]:
            for car,row in enumerate(run[f]):
                out.writerow([f,w,p,key,car,*row[0],*row[1:5],row[8]])
for run, cabinet in [(base,original),(other,alternate)]:
    print(cabinet.audio.winner, [r[4] for r in run[3040]], [f for f in run if f>787 and run[f][0][4]!=run[f-1][0][4]])
pg.quit()
