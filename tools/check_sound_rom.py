"""Compare the FM engine with recorded 6502 test fingerprints."""

from pathlib import Path
import hashlib, json, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "game"))
from local_data import source_path
from music_driver import Driver, read_rom
from sound import SoundTables, Motor

reference = json.loads(Path(__file__).with_name("sound_checks.json").read_text())


def tables():
    rom = read_rom(sys.argv[1] if len(sys.argv) > 1 else source_path())
    return SoundTables({419: rom[0x8000:0xC000], 420: rom[0xC000:]})


def trace(t):
    driver = Driver(t.rom)
    ram = driver.m
    cmd = driver.command
    h = hashlib.sha256()
    writes = []
    cmd(0x42)
    motor = Motor(t)
    motor.command = 0x43
    prior = (0, 0)

    count = 0
    for i in range(2200):
        if i >= 16 and i % 4 == 0:
            cmd(0x43 if i < 1450 else 0x44)
        if i % 2:
            writes.extend(driver.update())
        if i < 2:
            continue
        # First allocated voice uses slot 23. Compare only changed pitch states.
        state = ram[0x19], ram[0x528 + 23] * 64 + (ram[0x3A8 + 23] >> 2)
        if state != prior:
            if i >= 1450:
                motor.command = 0x44
            motor.update()
            assert state == (motor.band, motor.bend), (i, state, motor.band, motor.bend)
            h.update(repr(state).encode())
            prior = state
            count += 1
    assert h.hexdigest() == reference["engine"]
    assert count == 125
    assert (8, 0x7D) in writes
    print(
        "125/125 engine range and pitch changes match the 6502. Timing and waveform are separate checks."
    )
    for command, trigger in [(0x47, 5), (0x56, 0x7A), (0x54, 0x79), (0x57, 2)]:
        writes.clear()
        cmd(command)
        for _ in range(3):
            writes.extend(driver.update())
        assert (8, trigger) in writes
        print(f"Command ${command:02X} produced YM key control ${trigger:02X}")


if __name__ == "__main__":
    trace(tables())
