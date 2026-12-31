"""Pack the results of tools/score_outcome.py for the offline chapter."""
import csv
import json
from pathlib import Path


def outcome_script():
    folder = Path(__file__).resolve().parent
    frames = []
    with (folder.parent / "docs/One_check.csv").open() as file:
        for i, row in enumerate(csv.DictReader(file)):
            assert int(row["frame"]) == 787 + i // 8
            assert int(row["car"]) == i % 4
            assert row["run"] == ("original" if i % 8 < 4 else "extra")
            if i % 8 == 0:
                frames.append([int(row["wheel"]), int(row["pedal"])])
            frames[-1].append([int(row[k]) for k in
                               ("x", "y", "nose", "speed", "progress", "laps")])
    assert len(frames) == 2254 and len(frames[-1]) == 10
    template = (folder / "outcome.js").read_text(encoding="utf8")
    return template.replace("OUTCOME_DATA", json.dumps(frames, separators=(",", ":")))
