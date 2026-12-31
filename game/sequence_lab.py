"""FM timing lab. Render only the newly authored chord exercise."""

from array import array
import base64
from math import exp
from sound import Voice, SoundTables, RATE, IRQ
from sequencer import CUES, STYLES, TEMPOS, allocation, tracks
from listening import wav

SAMPLES = RATE * 2 // IRQ


def render(t, style, tempo):
    lanes = tracks(t, style, tempo)
    playing = {}
    tails = []
    rows = []
    data = array("h")
    for frame in range(512):
        for lane in lanes:
            lane.tick()
            for reg, value in lane.writes:
                if reg != 8:
                    continue
                ch = lane.ch
                if ch in playing:
                    old = playing.pop(ch)
                    old.release = exp(-1 / (RATE * 0.022))
                    tails.append(old)
                if value & 0x78:
                    hz = 440 * 2 ** ((lane.pitch - 58) / 12)
                    playing[ch] = Voice(lane.patch, hz, 0.22, "study")
        out = [0.0] * SAMPLES
        for v in [*playing.values(), *tails]:
            v.mix(out, 0, SAMPLES)
        tails = [v for v in tails if v.level > 0.0001]
        block = [round(v * 29000) for v in out]
        data.extend(block)
        lane = lanes[-1]
        rows.append(
            dict(
                due=lane.due,
                gate=lane.gate,
                pc=lane.pc,
                read=lane.events,
                writes=lane.writes,
                held=lane.held,
                depth=len(lane.stack),
                repeat=lane.loops[-1][1] if lane.loops else 0,
                peak=max(map(abs, block)),
                count=sum(len(v.writes) for v in lanes),
                done=lane.done,
            )
        )
        if lane.done and not tails:
            break
    else:
        raise ValueError("Unterminated timing study")
    return data, rows


def recording(board):
    t = SoundTables(board.chip)
    routes = {f"${cmd:02X}": allocation(t, cmd) for cmd in CUES}
    clips = {}
    for style in STYLES:
        for tempo in TEMPOS:
            data, rows = render(t, style, tempo)
            clips[style + str(tempo)] = dict(
                rows=rows, audio=base64.b64encode(wav(data)).decode("ascii")
            )
    return dict(routes=routes, clips=clips)


def sampler(board):
    t = SoundTables(board.chip)
    samples = array("h")
    for style in STYLES:
        samples.extend(render(t, style, 96)[0])
        samples.extend(array("h", [0]) * 4800)
    return wav(samples)
