from pathlib import Path
import os, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "game"))
from local_data import source_path
from atlas import main

if __name__ == "__main__":
    args = [str(Path(p).resolve()) for p in sys.argv[1:]]
    sys.argv[1:] = args or [str(source_path())]
    os.chdir(root / "docs")
    main()
