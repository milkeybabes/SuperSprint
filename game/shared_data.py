"""Build chapter 98 from completed runs. This code never runs during play."""
import csv
import json
from pathlib import Path


def shared_script():
    root = Path(__file__).resolve().parents[1]

    def rows(name):
        with (root / name).open() as file:
            return list(csv.DictReader(file))

    cars = rows("replay/native.csv")
    reference = {int(r["frame"]): r for r in rows("replay/SS_drive.csv")}
    clocks = rows("replay/native_clock.csv")
    audit = rows("docs/Clock_audit.csv")
    assert len(clocks) == len(audit) == 2254 and len(cars) == 9016
    data = []
    ticks = 0
    for i, (clock, ref) in enumerate(zip(clocks, audit)):
        frame = 787 + i
        assert int(clock["frame"]) == int(ref["frame"]) == frame
        ticks += clock["work"] != "IRQ busy"
        row = [ticks, int(clock["score"]), int(ref["mame_display"]), clock["work"]]
        for j in range(4):
            c = cars[4*i+j]
            assert int(c["frame"]) == frame and int(c["car"]) == j
            fields = ("x", "y", "heading", "speed", "progress", "laps", "angle")
            assert all(c["python_"+k] == reference[frame][k+str(j)] for k in fields)
            row.append([int(c["python_"+k]) for k in ("x", "y", "laps")])
        data.append(row)
    script = (root / "game/shared.js").read_text(encoding="utf8")
    return script.replace("SHARED_ROWS", json.dumps(data, separators=(",", ":")))
