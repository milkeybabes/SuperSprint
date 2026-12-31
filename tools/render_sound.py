"""Usage: python tools/render_sound.py [path/to/ssprint.zip] [output directory]"""

from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "game"))
from local_data import source_path
from driver import Board
from listening import example, wav

if __name__ == "__main__":
    b = Board(Path(sys.argv[1]) if len(sys.argv) > 1 else source_path())
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "effects"
    folder.mkdir(exist_ok=True, parents=True)
    for name in ("Engine", "Crash", "Helicopter", "Recovery"):
        dest = folder / (name + ".wav")
        dest.write_bytes(wav(example(b, name)[0]))
        print(dest)
    from pokey_lab import sampler

    dest = folder / "Super_Sprint_POKEY.wav"
    dest.write_bytes(sampler(b))
    print(dest)
    from sequence_lab import sampler as timing_sample

    dest = folder / "Super_Sprint_Sequencer.wav"
    dest.write_bytes(timing_sample(b))
    print(dest)
