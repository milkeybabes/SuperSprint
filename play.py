"""Start the game or practice viewer from any working directory."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "game"))
if __name__ == "__main__":
    from play import main

    from local_data import DataError
    try:
        main()
    except DataError as exc:
        raise SystemExit(str(exc))
