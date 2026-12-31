"""Run from the extracted project without installing it as a package."""

from pathlib import Path
import os, sys, subprocess

root = Path(__file__).resolve().parents[1]
env = dict(os.environ, PYTHONPATH=str(root / "game"))
args = sys.argv[1:]
sys.path.insert(0, str(root / "game"))
from local_data import source_path, load_data
rom = source_path()
tests = sorted((root / "tests").glob("test_*.py"))
if args and args[0].startswith("test_"):
    tests = [root / "tests" / Path(args.pop(0)).name]
if args and args[0] != "--all":
    rom = Path(args.pop(0)).resolve()
if rom.suffix.lower() == ".zip":
    load_data(rom)
    rom = source_path()
for test in tests:
    options = args if test.stem in ("test_contacts", "test_drive", "test_stations") else []
    subprocess.run([sys.executable, str(test), str(rom), *options], env=env, check=True)
