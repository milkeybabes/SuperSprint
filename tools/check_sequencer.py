"""Run the new exercise on both the compact study and the full FM driver."""

from check_sound_rom import tables, reference, hashlib, Driver
from sequencer import allocation, tracks, exercise, STYLES, TEMPOS


def compare(t, style, tempo):
    d = Driver(t.rom)
    ram = d.m
    for index, ch, _ in allocation(t, 0x28):
        a, parts = exercise(ch, style, tempo)
        for p, data in parts.items():
            ram[p : p + len(data)] = data
        p = 0x9E0F + 2 * index
        ram[p : p + 2] = a.to_bytes(2, "little")
    d.command(0x28)
    voices = tracks(t, style, tempo)
    h = hashlib.sha256()
    count = 0
    for frame in range(500):
        w = d.update()
        for v in voices:
            v.tick()
        assert w == [pair for v in voices for pair in v.writes], (style, tempo, frame)
        h.update(repr(w).encode())
        count += len(w)
        if all(v.done for v in voices):
            assert h.hexdigest() == reference["study"][str((style, tempo))]
            return count
    raise RuntimeError("Unterminated exercise")


if __name__ == "__main__":
    t = tables()
    print(
        sum(compare(t, s, b) for s in STYLES for b in TEMPOS), "ordered writes matched"
    )
