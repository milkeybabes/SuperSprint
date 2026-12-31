"""Render effects and scope data from the same Python mixer used in practice."""

import base64, io, wave, sys
from array import array
from sound import SoundTables, SoundBoard, RATE
from driver import Drone
from handling import Human, control


def wav(data):
    bio = io.BytesIO()
    with wave.open(bio, "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        if sys.byteorder == "big":
            data = data[:]
            data.byteswap()
        f.writeframes(data.tobytes())
    return bio.getvalue()


def example(b, kind):
    synth = SoundBoard(SoundTables(b.chip))
    car = Drone(0, 0, 0, 0, player=Human())
    rows = []
    data = array("h")
    if kind == "Engine":
        schedule = {0: [0x42], 459: [0x47]}
        end = 480
    elif kind == "Crash":
        schedule = {0: [0x56], 78: [0x57]}
        end = 90
    elif kind == "Helicopter":
        schedule = {0: [0x54], 192: [0x55]}
        end = 255
    else:
        # Match the slot 0 approach at 60 ticks/s, with a straight run to impact.
        schedule = {
            0: [0x42],
            130: [0x47, 0x56, 0x54],
            287: [0x57, 0x42],
            333: [0x55],
            388: [0x47],
        }
        end = 405
    last = []
    for t in range(end):
        if t in schedule:
            last = schedule[t]
            for k in last:
                synth.send(k)
        driving = synth.engine is not None
        if driving:
            control(car, 0, 63 if t < (349 if kind == "Engine" else 130) else 0)
            car.player.update(car, b.performance, t, 0)
            cmd = 0x43 if car.speed and car.player.accel_latch else 0x44
            synth.send(cmd)
            if t not in schedule:
                last = [cmd]
        else:
            car.speed = 0
        block = synth.render(RATE // 60)
        data.extend(block)
        motor = synth.motor
        rows.append(
            [
                car.speed >> 8,
                round(motor.hz, 2) if driving else 0,
                motor.band if driving else -1,
                motor.bend if driving else 0,
                last,
                max(map(abs, block)),
            ]
        )
    for i in range(240):
        data[-1 - i] = int(data[-1 - i] * i / 240)
    return data, rows


def recording(b):
    result = {}
    for name in ("Engine", "Crash", "Helicopter", "Recovery"):
        data, rows = example(b, name)
        result[name] = dict(rows=rows, audio=base64.b64encode(wav(data)).decode())
    return result
