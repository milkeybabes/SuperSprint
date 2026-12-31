"""Optional standalone import or repair. No pygame installation required."""
from pathlib import Path
import argparse
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "game"))
from local_data import DataError, import_archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = root / "assets/ssprint.zip"
    if not default.exists() and (root / "ssprint.zip").exists():
        default = root / "ssprint.zip"
    parser.add_argument("archive", type=Path, nargs="?", default=default)
    try:
        import_archive(parser.parse_args().archive)
    except (OSError, DataError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
