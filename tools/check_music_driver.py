"""Check complete ordered output and ownership with no CPU emulator or trace dump."""

from check_sound_rom import tables, reference, hashlib, Driver
from sequencer import CUES

HANDOVER = {80: 0x42, 115: 0x56, 145: 0x57, 180: 0x47}
MIXED = {
    4: 0x42,
    6: 0x43,
    52: 0x44,
    60: 0x56,
    80: 0x56,
    101: 0x57,
    120: 0x47,
    122: 0x54,
    165: 0x55,
    228: 0x42,
    245: 0x47,
}


def compare(rom, cmd, schedule, length):
    d = Driver(rom)
    d.command(cmd)
    digest = hashlib.sha256()
    count = 0
    for i in range(length):
        if i in schedule:
            d.command(schedule[i])
        writes = d.update()
        digest.update(repr((writes, d.owners())).encode())
        count += len(writes)
        if i + 1 == length or (i == 249 and schedule is HANDOVER):
            key = f"{cmd:#x}-{i+1}"
            if [count, digest.hexdigest()] != reference["FM"][key]:
                raise AssertionError(f"Driver output changed at checkpoint {key}")
    return count


def check(rom):
    for schedule, length in ((HANDOVER, 1250), (MIXED, 375)):
        total = sum(compare(rom, cmd, schedule, length) for cmd in CUES)
        print(
            f"{len(CUES)} commands x {length} updates. {total:,} ordered writes and owner checks passed."
        )


if __name__ == "__main__":
    check(tables().rom)
