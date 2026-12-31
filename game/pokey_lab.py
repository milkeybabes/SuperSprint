"""Generate the atlas data with the practice synthesiser."""

import base64
from array import array
from sound import SoundTables, SoundBoard
from pokey import STEP
from listening import wav

CASES = {
    "Skid": (0x61, 410),
    "Filter off": (0x61, 410),
    "Noise 46": (0x46, 64),
    "Short burst": (0x69, 64),
    "Landing": (0x68, 112),
    "Countdown": (0x67, 40),
}


def listen(t, name):
    cmd, n = CASES[name]
    b = SoundBoard(t)
    b.pokey.bypass = name == "Filter off"
    b.send(cmd)
    s = b.pokey.seq
    scripts = [f"${v.address:04X}" for i, v in s.voices.items() if i < 4]
    data = array("h")
    rows = []
    for tick in range(n):
        block = b.render(STEP)
        data.extend(block)
        rows.append([*s.reg[0], min(block), max(block)])
    return data, dict(cmd=f"${cmd:02X}", scripts=scripts, rows=rows)


def recording(board):
    t = SoundTables(board.chip)
    result = {}
    for name in CASES:
        data, item = listen(t, name)
        item["audio"] = base64.b64encode(wav(data)).decode("ascii")
        result[name] = item
    return result


def sampler(board):
    t = SoundTables(board.chip)
    data = array("h")
    for name in CASES:
        part, _ = listen(t, name)
        data.extend(part)
        data.extend(array("h", [0]) * 7200)
    return wav(data)
