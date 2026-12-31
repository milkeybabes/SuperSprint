"""Compare the native POKEY player with captured 6502 reference checks."""

from check_sound_rom import tables, reference, hashlib
from pokey import Sequencer, START


def compare(t, cmd, stop=None):
    s = Sequencer(t)
    h = hashlib.sha256()
    count = 0
    for i in range(410):
        if i == 0 or i == stop:
            n = cmd if not i else cmd + 1
            s.send(n)
        bank, regs = s.tick()
        h.update(regs)
        count += 1
        if (
            i > 3
            and not s.voices
            and not any(any(v[1:8:2]) for v in s.reg)
            and all(v[8] == 120 for v in s.reg)
        ):
            break
    assert h.hexdigest() == reference["POKEY"][str((cmd, stop))]
    return count


if __name__ == "__main__":
    t = tables()
    counts = [compare(t, n) for n in START] + [
        compare(t, n, 48) for n in (0x61, 0x63, 0x65)
    ]
    assert min(counts) > 0 and sum(counts) == 1714, counts
    print("1,714 POKEY snapshots matched across 11 starts and 3 early stops.")
